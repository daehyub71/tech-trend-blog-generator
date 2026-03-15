"""뉴스 카드 컴포넌트."""

from __future__ import annotations

import streamlit as st

# 카테고리 표시명 매핑
CATEGORY_LABELS = {
    "ai_model": "AI 모델",
    "ai_agent": "AI 에이전트",
    "hardware": "하드웨어",
    "dev_tools": "개발 도구",
    "cloud": "클라우드",
    "business": "비즈니스",
    "research": "연구",
}

SOURCE_LABELS = {
    "hackernews": "Hacker News",
    "geeknews": "GeekNews",
    "github_trending": "GitHub",
    "huggingface": "HuggingFace",
    "techcrunch": "TechCrunch",
    "yozm": "요즘IT",
    "google_trends": "Google Trends",
}


def render_news_card(item: dict):
    """뉴스 아이템을 카드 형태로 렌더링한다."""
    title = item.get("title", "제목 없음")
    source = item.get("source", "")
    category = item.get("category", "")
    score = item.get("score", 0)
    url = item.get("url", "")
    summary = item.get("summary", "")
    language = item.get("language", "en")

    source_label = SOURCE_LABELS.get(source, source)
    cat_label = CATEGORY_LABELS.get(category, category or "미분류")

    with st.container():
        cols = st.columns([4, 1, 1, 1])
        cols[0].markdown(f"**{title}**")
        cols[1].caption(source_label)
        cols[2].caption(cat_label)
        cols[3].caption(f"{'KR' if language == 'ko' else 'EN'} | {score:.0f}점")

        if summary:
            st.caption(summary[:150] + ("..." if len(summary) > 150 else ""))

        if url:
            st.link_button("원문 보기", url, use_container_width=False)

        st.divider()


def render_news_table(items: list[dict]):
    """뉴스 아이템 목록을 테이블로 렌더링한다."""
    if not items:
        st.info("표시할 뉴스가 없습니다.")
        return

    rows = []
    for item in items:
        rows.append({
            "제목": item.get("title", ""),
            "소스": SOURCE_LABELS.get(item.get("source", ""), item.get("source", "")),
            "카테고리": CATEGORY_LABELS.get(item.get("category", ""), item.get("category", "")),
            "점수": item.get("score", 0),
            "언어": "KR" if item.get("language") == "ko" else "EN",
            "원문": item.get("url", ""),
        })

    st.dataframe(
        rows,
        use_container_width=True,
        column_config={
            "원문": st.column_config.LinkColumn("원문", display_text="보기"),
        },
    )
