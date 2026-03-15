"""Tech Trend Blog Generator - 메인 대시보드."""

from __future__ import annotations

import sys
from pathlib import Path

# 프로젝트 루트를 path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

from app.db.database import get_all_news, get_blog_posts, get_news_stats, init_db

st.set_page_config(
    page_title="Tech Trend Blog Generator",
    page_icon="T",
    layout="wide",
)

# DB 초기화
init_db()

st.title("Tech Trend Blog Generator")
st.caption("IT/AI 뉴스를 수집하고, dayhyub 스타일 블로그 글을 자동 생성합니다.")

# ── 수집 현황 ──
st.header("수집 현황")

try:
    stats = get_news_stats()
    total = stats.get("total", 0)

    col1, col2, col3 = st.columns(3)
    col1.metric("총 뉴스", f"{total}건")
    col2.metric("소스 수", f"{len(stats.get('by_source', {}))}개")
    col3.metric("카테고리 수", f"{len(stats.get('by_category', {}))}개")

    if stats.get("by_source"):
        st.subheader("소스별 수집 현황")
        source_data = stats["by_source"]
        st.bar_chart(source_data)

    if stats.get("by_category"):
        st.subheader("카테고리별 분포")
        cat_data = stats["by_category"]
        # 빈 카테고리 제거
        cat_data = {k: v for k, v in cat_data.items() if k}
        if cat_data:
            st.bar_chart(cat_data)

except Exception as e:
    st.info(f"아직 수집된 뉴스가 없습니다. '트렌드 수집' 페이지에서 수집을 시작하세요.")

# ── 최근 블로그 글 ──
st.header("최근 생성된 블로그 글")

try:
    posts = get_blog_posts(limit=5)
    if posts:
        for post in posts:
            with st.expander(f"{post.title} ({post.date_range_start} ~ {post.date_range_end})"):
                st.markdown(post.content_markdown[:500] + "..." if len(post.content_markdown) > 500 else post.content_markdown)
                if post.hashtags:
                    st.caption(" ".join(post.hashtags))
    else:
        st.info("아직 생성된 블로그 글이 없습니다. '블로그 생성' 페이지에서 글을 생성하세요.")
except Exception:
    st.info("블로그 글을 불러올 수 없습니다.")

# ── 최근 뉴스 ──
st.header("최근 수집된 뉴스")

try:
    recent = get_all_news(limit=10)
    if recent:
        for item in recent:
            cols = st.columns([3, 1, 1])
            cols[0].write(f"**{item.title}**")
            cols[1].caption(item.source)
            if item.url:
                cols[2].link_button("원문", item.url)
    else:
        st.info("수집된 뉴스가 없습니다.")
except Exception:
    st.info("뉴스를 불러올 수 없습니다.")
