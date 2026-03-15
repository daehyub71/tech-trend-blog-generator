"""페이지 2: 트렌드 분석."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st

from app.core.agents.trend_analyzer import _extract_keywords, _fallback_topics
from app.db.database import get_all_news, get_news_stats, init_db
from streamlit_app.components.news_card import CATEGORY_LABELS, render_news_table

st.set_page_config(page_title="트렌드 분석", page_icon="T", layout="wide")
st.title("트렌드 분석")

init_db()

# 뉴스 로드
news = get_all_news(limit=500)
if not news:
    st.info("분석할 뉴스가 없습니다. '트렌드 수집' 페이지에서 먼저 뉴스를 수집하세요.")
    st.stop()

news_dicts = [item.dict() for item in news]
st.caption(f"총 {len(news_dicts)}건의 뉴스를 분석합니다.")

# ── 키워드 빈도 ──
st.header("키워드 빈도 분석")

keywords = _extract_keywords(news_dicts, top_n=20)
if keywords:
    st.bar_chart(keywords)
else:
    st.info("키워드를 추출할 수 없습니다.")

# ── 카테고리별 분포 ──
st.header("카테고리별 뉴스 분포")

stats = get_news_stats()
cat_dist = stats.get("by_category", {})
# 빈 카테고리 제거 후 한글 레이블로 변환
cat_display = {}
for k, v in cat_dist.items():
    if k:
        label = CATEGORY_LABELS.get(k, k)
        cat_display[label] = v
    else:
        cat_display["미분류"] = v

if cat_display:
    col1, col2 = st.columns(2)
    with col1:
        st.bar_chart(cat_display)
    with col2:
        total = sum(cat_display.values())
        for cat, count in sorted(cat_display.items(), key=lambda x: -x[1]):
            pct = count / total * 100 if total > 0 else 0
            st.write(f"**{cat}**: {count}건 ({pct:.1f}%)")

# ── 토픽 클러스터 ──
st.header("토픽 클러스터")

if st.button("토픽 분석 실행 (LLM)", type="primary"):
    with st.spinner("LLM으로 토픽을 분석 중..."):
        try:
            from app.core.agents.trend_analyzer import trend_analyzer_node

            state = {"curated_news": news_dicts[:30], "errors": []}
            result = asyncio.run(trend_analyzer_node(state))
            topics = result.get("top_topics", [])
            st.session_state["analyzed_topics"] = topics
        except Exception as e:
            st.warning(f"LLM 분석 실패: {e}")
            st.info("카테고리 기반 fallback 분석을 사용합니다.")
            topics = _fallback_topics(news_dicts[:30])
            st.session_state["analyzed_topics"] = topics
else:
    # Fallback: 카테고리 기반 토픽
    if "analyzed_topics" not in st.session_state:
        st.session_state["analyzed_topics"] = _fallback_topics(news_dicts[:30])

topics = st.session_state.get("analyzed_topics", [])

if topics:
    for topic in topics:
        with st.expander(f"{topic.get('title', '토픽')}", expanded=True):
            st.write(topic.get("summary", ""))

            if topic.get("keywords"):
                st.caption("키워드: " + ", ".join(topic["keywords"][:8]))

            # 관련 뉴스
            indices = topic.get("news_indices", [])
            related = []
            for idx in indices:
                if 0 <= idx < len(news_dicts):
                    related.append(news_dicts[idx])
            if related:
                render_news_table(related[:5])
else:
    st.info("토픽 분석 결과가 없습니다.")
