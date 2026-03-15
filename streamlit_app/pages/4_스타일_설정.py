"""페이지 4: 스타일 설정."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import yaml
import streamlit as st

STYLE_PATH = Path(__file__).parent.parent.parent / "config" / "blog_style.yaml"

st.set_page_config(page_title="스타일 설정", page_icon="T", layout="wide")
st.title("블로그 스타일 설정")


def load_style() -> dict:
    with open(STYLE_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_style(style: dict):
    with open(STYLE_PATH, "w", encoding="utf-8") as f:
        yaml.dump(style, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


style = load_style()

# ── 톤 설정 ──
st.header("톤 설정")

col1, col2 = st.columns(2)

with col1:
    formality = st.selectbox(
        "격식 수준",
        ["formal", "mixed", "casual"],
        index=["formal", "mixed", "casual"].index(style.get("tone", {}).get("formality", "mixed")),
    )
    ending_style = st.selectbox(
        "문체",
        ["요체", "합쇼체", "해체"],
        index=["요체", "합쇼체", "해체"].index(style.get("tone", {}).get("ending_style", "요체")),
    )

with col2:
    humor_level = st.selectbox(
        "유머 수준",
        ["none", "low", "medium", "high"],
        index=["none", "low", "medium", "high"].index(style.get("tone", {}).get("humor_level", "low")),
    )
    enthusiasm = st.checkbox(
        "기술 열정 표현 사용",
        value=style.get("tone", {}).get("enthusiasm", True),
    )

# ── 포맷팅 설정 ──
st.header("포맷팅 설정")

col3, col4 = st.columns(2)

with col3:
    use_emoji = st.checkbox("이모지 사용", value=style.get("formatting", {}).get("use_emoji", False))
    use_hashtag = st.checkbox(
        "인라인 해시태그",
        value=style.get("formatting", {}).get("use_hashtag_inline", True),
    )

with col4:
    use_bold = st.checkbox("소제목 굵게", value=style.get("formatting", {}).get("use_bold", True))
    use_headers = st.checkbox("대분류 헤더", value=style.get("formatting", {}).get("use_headers", True))

# ── 구조 설정 ──
st.header("구조 설정")

title_pattern = st.text_input(
    "제목 패턴",
    value=style.get("structure", {}).get("title_pattern", ""),
)

intro_style = st.selectbox(
    "도입부 스타일",
    ["greeting", "summary", "question"],
    index=["greeting", "summary", "question"].index(
        style.get("structure", {}).get("intro_style", "greeting")
    ),
)

conclusion_style = st.selectbox(
    "마무리 스타일",
    ["reflection_and_preview", "summary_only", "call_to_action"],
    index=["reflection_and_preview", "summary_only", "call_to_action"].index(
        style.get("structure", {}).get("conclusion_style", "reflection_and_preview")
    ),
)

# ── SEO 설정 ──
st.header("SEO 설정")

col5, col6 = st.columns(2)

with col5:
    hashtag_count = st.slider(
        "해시태그 수",
        min_value=5,
        max_value=20,
        value=style.get("seo", {}).get("hashtag_count", 10),
    )

with col6:
    hashtag_style = st.selectbox(
        "해시태그 언어",
        ["korean", "english", "mixed"],
        index=["korean", "english", "mixed"].index(
            style.get("seo", {}).get("hashtag_style", "korean")
        ),
    )

# ── 저장 ──
st.divider()

if st.button("설정 저장", type="primary", use_container_width=True):
    style["tone"]["formality"] = formality
    style["tone"]["ending_style"] = ending_style
    style["tone"]["humor_level"] = humor_level
    style["tone"]["enthusiasm"] = enthusiasm

    style["formatting"]["use_emoji"] = use_emoji
    style["formatting"]["use_hashtag_inline"] = use_hashtag
    style["formatting"]["use_bold"] = use_bold
    style["formatting"]["use_headers"] = use_headers

    style["structure"]["title_pattern"] = title_pattern
    style["structure"]["intro_style"] = intro_style
    style["structure"]["conclusion_style"] = conclusion_style

    style["seo"]["hashtag_count"] = hashtag_count
    style["seo"]["hashtag_style"] = hashtag_style

    save_style(style)
    st.success("스타일 설정이 저장되었습니다!")

# ── 현재 설정 미리보기 ──
with st.expander("현재 설정 YAML 보기"):
    st.code(yaml.dump(style, allow_unicode=True, default_flow_style=False, sort_keys=False), language="yaml")
