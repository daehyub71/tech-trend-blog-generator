"""페이지 1: 트렌드 수집."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st

from app.collectors import COLLECTOR_REGISTRY, get_collector
from app.db.database import get_all_news, init_db, save_news_items
from app.db.models import NewsItem
from streamlit_app.components.news_card import (
    CATEGORY_LABELS,
    SOURCE_LABELS,
    render_news_table,
)

KST = timezone(timedelta(hours=9))

st.set_page_config(page_title="트렌드 수집", page_icon="T", layout="wide")
st.title("트렌드 수집")

init_db()

# ── 수집 설정 ──
st.header("수집 설정")

col1, col2 = st.columns(2)

with col1:
    now = datetime.now(KST)
    end_date = st.date_input("종료일", value=now.date())
    start_date = st.date_input("시작일", value=(now - timedelta(days=7)).date())
    days = max((end_date - start_date).days, 1)
    st.caption(f"수집 기간: {days}일")

with col2:
    st.subheader("소스 선택")
    selected_sources = {}
    for key in COLLECTOR_REGISTRY:
        label = SOURCE_LABELS.get(key, key)
        selected_sources[key] = st.checkbox(label, value=True, key=f"src_{key}")

active_sources = [k for k, v in selected_sources.items() if v]

# ── 수집 실행 ──
if st.button("수집 시작", type="primary", use_container_width=True):
    if not active_sources:
        st.warning("최소 1개 소스를 선택하세요.")
    else:
        progress = st.progress(0, text="수집 준비 중...")
        results = {}
        total_items = []

        async def collect_source(key: str):
            try:
                collector = get_collector(key)
                items = await collector.collect(days=days)
                return key, items
            except Exception as e:
                return key, []

        async def collect_all():
            tasks = [collect_source(k) for k in active_sources]
            return await asyncio.gather(*tasks)

        all_results = asyncio.run(collect_all())

        for i, (key, items) in enumerate(all_results):
            label = SOURCE_LABELS.get(key, key)
            results[key] = len(items)
            for item in items:
                total_items.append(item.dict())
            progress.progress(
                (i + 1) / len(active_sources),
                text=f"{label}: {len(items)}건 수집 완료",
            )

        progress.progress(1.0, text="수집 완료!")

        # DB 저장
        news_items = [NewsItem(**item) for item in total_items]
        saved = save_news_items(news_items)

        # 결과 표시
        st.success(f"총 {len(total_items)}건 수집, {saved}건 DB 저장 (중복 제외)")

        st.subheader("소스별 수집 결과")
        st.bar_chart(results)

        # 세션에 저장
        st.session_state["collected_news"] = total_items
        st.session_state["collection_results"] = results

# ── 수집된 뉴스 목록 ──
st.divider()
st.header("수집된 뉴스 목록")

# 필터
col_f1, col_f2 = st.columns(2)
with col_f1:
    filter_source = st.selectbox(
        "소스 필터",
        ["전체"] + [SOURCE_LABELS.get(k, k) for k in COLLECTOR_REGISTRY],
    )
with col_f2:
    filter_cat = st.selectbox(
        "카테고리 필터",
        ["전체"] + list(CATEGORY_LABELS.values()),
    )

# DB에서 뉴스 조회
news = get_all_news(limit=200)
items_dicts = [item.dict() for item in news]

# 필터 적용
if filter_source != "전체":
    source_key = next(
        (k for k, v in SOURCE_LABELS.items() if v == filter_source), None
    )
    if source_key:
        items_dicts = [n for n in items_dicts if n.get("source") == source_key]

if filter_cat != "전체":
    cat_key = next(
        (k for k, v in CATEGORY_LABELS.items() if v == filter_cat), None
    )
    if cat_key:
        items_dicts = [n for n in items_dicts if n.get("category") == cat_key]

st.caption(f"총 {len(items_dicts)}건")
render_news_table(items_dicts[:50])
