"""블로그 미리보기 컴포넌트."""

from __future__ import annotations

import streamlit as st


def render_blog_preview(title: str, markdown: str, html: str = "", hashtags: list[str] = None):
    """블로그 글 미리보기를 렌더링한다."""
    tab_md, tab_html, tab_edit = st.tabs(["마크다운 미리보기", "HTML 미리보기", "편집"])

    with tab_md:
        st.markdown(markdown)

    with tab_html:
        if html:
            st.components.v1.html(
                f"<div style='font-family: sans-serif; padding: 20px; line-height: 1.8;'>{html}</div>",
                height=600,
                scrolling=True,
            )
        else:
            st.info("HTML이 생성되지 않았습니다.")

    with tab_edit:
        edited = st.text_area(
            "블로그 글 편집",
            value=markdown,
            height=500,
            key="blog_editor",
        )
        if edited != markdown:
            st.session_state["edited_blog"] = edited
            st.success("편집 내용이 저장되었습니다.")

    # 해시태그
    if hashtags:
        st.subheader("해시태그")
        st.write(" ".join(hashtags))

    # HTML 복사 버튼
    if html:
        st.subheader("네이버 블로그에 붙여넣기")
        st.code(html, language="html")
        st.caption("위 HTML 코드를 복사하여 네이버 블로그 HTML 모드에 붙여넣으세요.")
