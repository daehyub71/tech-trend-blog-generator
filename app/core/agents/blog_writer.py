"""Agent 4: BlogWriter — dayhyub 스타일 블로그 글을 생성한다."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from app.core.services.llm_service import generate
from app.core.states.blog_state import BlogGeneratorState

logger = logging.getLogger(__name__)

STYLE_PATH = Path(__file__).parent.parent.parent.parent / "config" / "blog_style.yaml"
PROMPT_PATH = Path(__file__).parent.parent.parent.parent / "prompts" / "writer.txt"
KST = timezone(timedelta(hours=9))


def _load_blog_style() -> dict:
    with open(STYLE_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _calculate_week_number(date_str: str) -> tuple[int, int, int]:
    """날짜에서 연/월/주차를 계산한다."""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    year = dt.year
    month = dt.month
    # 해당 월의 주차 (1일 기준)
    week = (dt.day - 1) // 7 + 1
    return year, month, week


def _build_fewshot_text(style: dict) -> str:
    """blog_style.yaml의 sample_posts에서 Few-shot 예시 텍스트를 생성한다."""
    samples = style.get("sample_posts", [])
    if not samples:
        return ""

    parts = ["## 참고: 실제 블로그 글 샘플\n"]
    for i, sample in enumerate(samples[:2], 1):
        parts.append(f"### 샘플 {i}")
        if sample.get("title"):
            parts.append(f"제목: {sample['title']}")
        if sample.get("intro"):
            parts.append(f"도입부: {sample['intro']}")
        if sample.get("sections"):
            parts.append("섹션: " + " / ".join(sample["sections"]))
        if sample.get("conclusion"):
            parts.append(f"마무리: {sample['conclusion']}")
        if sample.get("hashtags"):
            parts.append("해시태그: " + " ".join(sample["hashtags"]))
        parts.append("")

    return "\n".join(parts)


def _build_topics_text(topics: list[dict], curated_news: list[dict]) -> str:
    """토픽과 뉴스를 프롬프트용 텍스트로 변환한다."""
    parts = []
    for topic in topics:
        parts.append(f"\n### {topic.get('title', '토픽')}")
        parts.append(f"요약: {topic.get('summary', '')}")

        indices = topic.get("news_indices", [])
        for idx in indices:
            if 0 <= idx < len(curated_news):
                item = curated_news[idx]
                source = item.get("source", "")
                title = item.get("title", "")
                summary = item.get("summary_ko", "") or item.get("summary", "")
                parts.append(f"- [{source}] {title}")
                if summary:
                    parts.append(f"  {summary[:500]}")

    return "\n".join(parts)


async def blog_writer_node(state: BlogGeneratorState) -> dict:
    """BlogWriter 에이전트 노드."""
    curated_news = state.get("curated_news", [])
    top_topics = state.get("top_topics", [])
    trend_analysis = state.get("trend_analysis", {})
    date_start = state.get("date_range_start", "")
    date_end = state.get("date_range_end", "")
    errors = list(state.get("errors", []))

    if not curated_news:
        errors.append("[BlogWriter] 작성할 뉴스가 없음")
        return {
            "blog_title": "",
            "blog_draft": "",
            "blog_sections": [],
            "current_step": "blog_writer",
            "errors": errors,
        }

    logger.info(f"블로그 글 작성 시작: {len(curated_news)}건 뉴스, {len(top_topics)}개 토픽")

    # 1. 스타일 로드
    style = _load_blog_style()

    # 2. 날짜 정보
    end_date = date_end or datetime.now(KST).strftime("%Y-%m-%d")
    year, month, week = _calculate_week_number(end_date)

    # 3. 제목 키워드
    title_keywords = trend_analysis.get("title_keywords", [])
    if not title_keywords and top_topics:
        title_keywords = [t.get("title", "")[:10] for t in top_topics[:3]]

    # 4. 프롬프트 생성
    prompt_template = PROMPT_PATH.read_text(encoding="utf-8")
    topics_text = _build_topics_text(top_topics, curated_news)
    fewshot_text = _build_fewshot_text(style)

    prompt = prompt_template.replace(
        "{date_range_start}", date_start
    ).replace(
        "{date_range_end}", end_date
    ).replace(
        "{topics_and_news}", topics_text
    ).replace(
        "{title_keywords}", ", ".join(title_keywords[:3]) if title_keywords else "AI, 기술, 트렌드"
    )

    # Few-shot 샘플 주입
    if fewshot_text:
        prompt += f"\n\n{fewshot_text}"

    # 5. LLM 생성
    try:
        system_msg = (
            "당신은 IT/AI 전문 블로거 dayhyub입니다. "
            "뉴스를 독자에게 이야기하듯 친절하게 설명하는 스타일로 글을 씁니다. "
            "요체(~합니다, ~인데요)를 사용하고, 이모지는 절대 쓰지 않으며, "
            "본문에 #해시태그를 인라인으로 삽입합니다. "
            "각 뉴스 항목을 불릿 리스트로 나열하지 말고, "
            "맥락과 의미를 담아 3~5문장 이상의 서술형 문단으로 충분히 설명하세요. "
            "전체 분량은 3000~4000자입니다."
        )
        blog_draft = await generate(
            prompt=prompt,
            system_message=system_msg,
            temperature=0.7,
            max_tokens=6000,
        )
        logger.info(f"블로그 글 생성 완료: {len(blog_draft)}자")

    except Exception as e:
        logger.error(f"LLM 블로그 생성 실패: {e}")
        errors.append(f"[BlogWriter] LLM 생성 실패: {e}")
        blog_draft = ""

    # 6. 제목 추출
    blog_title = ""
    for line in blog_draft.split("\n"):
        line = line.strip()
        if line.startswith("# "):
            blog_title = line[2:].strip()
            break

    if not blog_title:
        kw1 = title_keywords[0] if len(title_keywords) > 0 else "AI"
        kw2 = title_keywords[1] if len(title_keywords) > 1 else "기술"
        kw3 = title_keywords[2] if len(title_keywords) > 2 else "트렌드"
        blog_title = f"[AI 주간 동향] {year}년 {month}월 {week}주차: {kw1}, {kw2}, 그리고 {kw3}"

    # 7. 섹션 목록 추출
    blog_sections = []
    for line in blog_draft.split("\n"):
        line = line.strip()
        if line.startswith("## "):
            blog_sections.append(line[3:].strip())

    return {
        "blog_title": blog_title,
        "blog_draft": blog_draft,
        "blog_sections": blog_sections,
        "current_step": "blog_writer",
        "errors": errors,
    }
