"""페이지 3: 블로그 생성."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st

from app.db.database import get_blog_posts, init_db
from streamlit_app.components.blog_preview import render_blog_preview

KST = timezone(timedelta(hours=9))

st.set_page_config(page_title="블로그 생성", page_icon="T", layout="wide")
st.title("블로그 생성")

init_db()

# ── 생성 설정 ──
st.header("블로그 글 생성")

col1, col2 = st.columns(2)
with col1:
    now = datetime.now(KST)
    end_date = st.date_input("종료일", value=now.date(), key="gen_end")
    start_date = st.date_input("시작일", value=(now - timedelta(days=7)).date(), key="gen_start")

with col2:
    st.subheader("생성 옵션")
    skip_collect = st.checkbox("수집 건너뛰기 (DB의 기존 뉴스 사용)", value=True)
    st.caption("체크하면 이미 수집된 뉴스로 바로 블로그를 생성합니다.")

# ── 생성 실행 ──
if st.button("블로그 글 생성", type="primary", use_container_width=True):
    date_start = start_date.strftime("%Y-%m-%d")
    date_end = end_date.strftime("%Y-%m-%d")

    if skip_collect:
        # DB 뉴스를 사용하여 curator부터 실행
        from app.core.agents.blog_writer import blog_writer_node
        from app.core.agents.news_curator import news_curator_node
        from app.core.agents.seo_optimizer import seo_optimizer_node
        from app.core.agents.trend_analyzer import trend_analyzer_node
        from app.db.database import get_news_by_date_range

        steps = [
            ("뉴스 로드", None),
            ("큐레이션", news_curator_node),
            ("트렌드 분석", trend_analyzer_node),
            ("블로그 작성", blog_writer_node),
            ("SEO 최적화", seo_optimizer_node),
        ]

        progress = st.progress(0, text="뉴스 로드 중...")
        state = {"date_range_start": date_start, "date_range_end": date_end, "errors": []}

        # Step 1: 뉴스 로드
        news = get_news_by_date_range(date_start, date_end)
        if not news:
            from app.db.database import get_all_news
            news = get_all_news(limit=200)

        if not news:
            st.error("수집된 뉴스가 없습니다. '트렌드 수집' 페이지에서 먼저 수집하세요.")
            st.stop()

        state["raw_news"] = [item.dict() for item in news]
        progress.progress(0.2, text=f"뉴스 {len(news)}건 로드 완료")

        # Steps 2-5
        for i, (step_name, node_fn) in enumerate(steps[1:], start=1):
            progress.progress(i / len(steps), text=f"{step_name} 중...")
            try:
                result = asyncio.run(node_fn(state))
                state.update(result)
            except Exception as e:
                st.error(f"{step_name} 실패: {e}")
                state.setdefault("errors", []).append(f"{step_name}: {e}")

        progress.progress(1.0, text="생성 완료!")

        # 결과 저장
        st.session_state["generated_state"] = state

    else:
        # 전체 워크플로우 실행 (수집 포함)
        from app.core.workflow.graph import run_workflow

        with st.spinner("전체 워크플로우 실행 중... (수집 → 큐레이션 → 분석 → 작성 → SEO)"):
            try:
                state = asyncio.run(
                    run_workflow(
                        date_range_start=start_date.strftime("%Y-%m-%d"),
                        date_range_end=end_date.strftime("%Y-%m-%d"),
                    )
                )
                st.session_state["generated_state"] = state
                st.success("블로그 글 생성 완료!")
            except Exception as e:
                st.error(f"워크플로우 실행 실패: {e}")

# ── 생성 결과 표시 ──
state = st.session_state.get("generated_state")

if state and state.get("blog_draft"):
    st.divider()
    st.header("생성된 블로그 글")

    render_blog_preview(
        title=state.get("blog_title", ""),
        markdown=state.get("blog_draft", ""),
        html=state.get("blog_html", ""),
        hashtags=state.get("hashtags", []),
    )

    # 에러 표시
    errors = state.get("errors", [])
    if errors:
        with st.expander(f"경고 ({len(errors)}건)"):
            for err in errors:
                st.warning(err)

# ── 이전 생성 글 히스토리 ──
st.divider()
st.header("이전 생성 글")

posts = get_blog_posts(limit=10)
if posts:
    for post in posts:
        with st.expander(f"{post.title} ({post.date_range_start} ~ {post.date_range_end})"):
            tab1, tab2 = st.tabs(["마크다운", "HTML"])
            with tab1:
                st.markdown(post.content_markdown)
            with tab2:
                if post.content_html:
                    st.code(post.content_html, language="html")
            if post.hashtags:
                st.caption(" ".join(post.hashtags))
else:
    st.info("이전에 생성된 블로그 글이 없습니다.")
