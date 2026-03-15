"""Agent 5: SEOOptimizer — 블로그 글을 네이버 SEO에 최적화한다."""

from __future__ import annotations

import logging
import re
from pathlib import Path

from app.core.services.llm_service import generate_json
from app.core.states.blog_state import BlogGeneratorState
from app.db.database import save_blog_post
from app.db.models import BlogPost
from app.publishers.file_exporter import export_blog

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent.parent.parent.parent / "prompts" / "seo.txt"


def _md_to_html_naver(markdown: str) -> str:
    """마크다운을 네이버 블로그 에디터 호환 HTML로 변환한다.

    네이버 블로그 특성:
    - <div> 기반 단락 (p 태그보다 안정적)
    - <strong> 으로 굵게 처리
    - <br> 줄바꿈
    - 섹션 구분: 빈 div + 구분선
    - 해시태그는 <strong> 으로 강조
    """
    lines = markdown.split("\n")
    html_parts = []
    in_list = False

    for line in lines:
        stripped = line.strip()

        if not stripped:
            if in_list:
                in_list = False
            html_parts.append('<div><br></div>')
            continue

        # # 제목 (H1) → 네이버 블로그 제목 스타일
        if stripped.startswith("# ") and not stripped.startswith("## "):
            title = _inline_format(stripped[2:].strip())
            html_parts.append(
                f'<div style="text-align: center;">'
                f'<span style="font-size: 20pt;"><strong>{title}</strong></span>'
                f'</div>'
            )
            html_parts.append('<div><br></div>')
            continue

        # ## 섹션 (H2) → 구분선 + 섹션 제목
        if stripped.startswith("## "):
            section = _inline_format(stripped[3:].strip())
            html_parts.append('<div><br></div>')
            html_parts.append(
                '<div style="text-align: center;">'
                '<span style="color: #999;">──────────────────</span>'
                '</div>'
            )
            html_parts.append('<div><br></div>')
            html_parts.append(
                f'<div><span style="font-size: 14pt;"><strong>{section}</strong></span></div>'
            )
            html_parts.append('<div><br></div>')
            continue

        # ### 소제목 (H3) → 굵은 소제목
        if stripped.startswith("### "):
            subsection = _inline_format(stripped[4:].strip())
            html_parts.append(f'<div><strong>{subsection}</strong></div>')
            continue

        # - 목록 → 불릿
        if stripped.startswith("- "):
            item = _inline_format(stripped[2:].strip())
            html_parts.append(f'<div>&nbsp;&nbsp;• {item}</div>')
            in_list = True
            continue

        # 일반 단락
        formatted = _inline_format(stripped)
        html_parts.append(f'<div>{formatted}</div>')

    return "\n".join(html_parts)


# 하위 호환: 기존 이름도 유지
_md_to_html_basic = _md_to_html_naver


def _inline_format(text: str) -> str:
    """인라인 마크다운 포맷을 HTML로 변환한다."""
    # **굵게** → <strong>
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    # #해시태그 → <strong>#해시태그</strong>
    text = re.sub(r"(?<!\w)(#[가-힣A-Za-z0-9_]+)", r"<strong>\1</strong>", text)
    # [텍스트](URL) → <a href="URL" target="_blank">텍스트</a>
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2" target="_blank">\1</a>', text)
    return text


def _extract_hashtags_from_text(text: str) -> list[str]:
    """텍스트에서 #해시태그를 추출한다."""
    return list(set(re.findall(r"#[가-힣A-Za-z0-9_]+", text)))


async def seo_optimizer_node(state: BlogGeneratorState) -> dict:
    """SEOOptimizer 에이전트 노드."""
    blog_draft = state.get("blog_draft", "")
    blog_title = state.get("blog_title", "")
    date_start = state.get("date_range_start", "")
    date_end = state.get("date_range_end", "")
    errors = list(state.get("errors", []))

    if not blog_draft:
        errors.append("[SEOOptimizer] 최적화할 블로그 글이 없음")
        return {
            "blog_html": "",
            "hashtags": [],
            "seo_metadata": {},
            "current_step": "seo_optimizer",
            "errors": errors,
        }

    logger.info("SEO 최적화 시작")

    # 1. LLM으로 SEO 최적화 시도
    blog_html = ""
    hashtags = []
    seo_metadata = {}

    try:
        prompt_template = PROMPT_PATH.read_text(encoding="utf-8")
        prompt = prompt_template.replace("{blog_markdown}", blog_draft)

        result = await generate_json(prompt, temperature=0.3)

        if isinstance(result, dict):
            hashtags = result.get("hashtags", [])
            seo_metadata["keywords"] = result.get("seo_keywords", [])
            blog_html = result.get("html", "")
            logger.info(f"LLM SEO 최적화 완료: {len(hashtags)}개 해시태그")
    except Exception as e:
        logger.warning(f"LLM SEO 최적화 실패 (기본 변환으로 대체): {e}")
        errors.append(f"[SEOOptimizer] LLM 실패: {e}")

    # 2. Fallback: 네이버 호환 HTML 변환
    if not blog_html:
        blog_html = _md_to_html_naver(blog_draft)

    if not hashtags:
        hashtags = _extract_hashtags_from_text(blog_draft)[:10]

    # 3. 해시태그 footer 추가
    if hashtags:
        footer = "<br><br>" + " ".join(hashtags)
        blog_html += footer

    seo_metadata["hashtag_count"] = len(hashtags)
    seo_metadata["html_length"] = len(blog_html)
    seo_metadata["markdown_length"] = len(blog_draft)

    # 4. DB에 블로그 글 저장
    try:
        post = BlogPost(
            title=blog_title,
            content_markdown=blog_draft,
            content_html=blog_html,
            hashtags=hashtags,
            date_range_start=date_start,
            date_range_end=date_end,
        )
        post_id = save_blog_post(post)
        seo_metadata["post_id"] = post_id
        logger.info(f"블로그 글 DB 저장 완료: ID={post_id}")
    except Exception as e:
        logger.error(f"블로그 글 DB 저장 실패: {e}")
        errors.append(f"[SEOOptimizer] DB 저장 실패: {e}")

    # 5. 파일 내보내기
    try:
        export_dir = export_blog(
            title=blog_title,
            markdown=blog_draft,
            html=blog_html,
            hashtags=hashtags,
            seo_metadata=seo_metadata,
            date_range_start=date_start,
            date_range_end=date_end,
        )
        seo_metadata["export_dir"] = str(export_dir)
        logger.info(f"블로그 파일 내보내기 완료: {export_dir}")
    except Exception as e:
        logger.error(f"블로그 파일 내보내기 실패: {e}")
        errors.append(f"[SEOOptimizer] 파일 내보내기 실패: {e}")

    logger.info(f"SEO 최적화 완료: HTML {len(blog_html)}자, 해시태그 {len(hashtags)}개")

    return {
        "blog_html": blog_html,
        "hashtags": hashtags,
        "seo_metadata": seo_metadata,
        "current_step": "seo_optimizer",
        "errors": errors,
    }
