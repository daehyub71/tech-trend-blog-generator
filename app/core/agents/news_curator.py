"""Agent 2: NewsCurator — 수집된 뉴스를 큐레이션한다.

키워드 기반 카테고리 분류 + LLM 보조 분류 + 중복 탐지 + 상위 선별.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import yaml

from app.core.services.llm_service import generate_json
from app.core.states.blog_state import BlogGeneratorState

logger = logging.getLogger(__name__)

CATEGORIES_PATH = Path(__file__).parent.parent.parent.parent / "config" / "categories.yaml"
PROMPT_PATH = Path(__file__).parent.parent.parent.parent / "prompts" / "curator.txt"


def _load_categories() -> dict:
    with open(CATEGORIES_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f).get("categories", {})


def _classify_by_keywords(title: str, summary: str, categories: dict) -> str:
    """키워드 매칭으로 카테고리를 분류한다."""
    text = f"{title} {summary}".lower()
    scores = {}
    for cat_key, cat_info in categories.items():
        score = sum(1 for kw in cat_info.get("keywords", []) if kw.lower() in text)
        if score > 0:
            scores[cat_key] = score

    if scores:
        return max(scores, key=scores.get)
    return ""


def _calculate_selection_score(item: dict, source_counts: dict) -> float:
    """선별 점수를 계산한다 (점수 + 소스 다양성)."""
    base_score = item.get("score", 0)

    # 소스 다양성 보너스 (적게 선택된 소스에 가산점)
    source = item.get("source", "")
    count = source_counts.get(source, 0)
    diversity_bonus = max(0, 5 - count) * 2

    # 한글 뉴스 보너스
    lang_bonus = 3 if item.get("language") == "ko" else 0

    return base_score + diversity_bonus + lang_bonus


async def news_curator_node(state: BlogGeneratorState) -> dict:
    """NewsCurator 에이전트 노드."""
    raw_news = state.get("raw_news", [])
    errors = list(state.get("errors", []))

    if not raw_news:
        errors.append("[NewsCurator] 큐레이션할 뉴스가 없음")
        return {"curated_news": [], "errors": errors, "current_step": "news_curator"}

    logger.info(f"큐레이션 시작: {len(raw_news)}건")

    # 1. 키워드 기반 카테고리 분류
    categories = _load_categories()
    for item in raw_news:
        if not item.get("category"):
            item["category"] = _classify_by_keywords(
                item.get("title", ""),
                item.get("summary", ""),
                categories,
            )

    # 2. LLM 보조 분류 + 한국어 요약 (선택 뉴스에 대해)
    try:
        prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

        # 뉴스 목록을 텍스트로 변환 (LLM 입력)
        news_text_parts = []
        for i, item in enumerate(raw_news):
            news_text_parts.append(
                f"[{i}] [{item.get('source', '')}] {item.get('title', '')} "
                f"| {item.get('summary', '')[:100]} "
                f"(score={item.get('score', 0)}, lang={item.get('language', 'en')})"
            )
        news_text = "\n".join(news_text_parts)
        prompt = prompt_template.replace("{news_list}", news_text)

        llm_result = await generate_json(prompt, temperature=0.3)

        # LLM 결과 반영
        if isinstance(llm_result, list):
            for entry in llm_result:
                idx = entry.get("index", -1)
                if 0 <= idx < len(raw_news):
                    if entry.get("category"):
                        raw_news[idx]["category"] = entry["category"]
                    if entry.get("summary_ko"):
                        raw_news[idx]["summary_ko"] = entry["summary_ko"]
                    raw_news[idx]["importance"] = entry.get("importance", 5)
                    raw_news[idx]["llm_selected"] = entry.get("selected", False)

            logger.info(f"LLM 분류 완료: {len(llm_result)}건 처리")
        else:
            logger.warning(f"LLM 응답 형식 불일치: {type(llm_result)}")

    except Exception as e:
        logger.warning(f"LLM 큐레이션 실패 (키워드 기반으로 대체): {e}")
        errors.append(f"[NewsCurator] LLM 큐레이션 실패: {e}")
        # LLM 실패 시 키워드 기반으로만 진행
        for item in raw_news:
            item["importance"] = item.get("score", 0) / 10
            item["llm_selected"] = True

    # 3. 점수 기반 선별 (15~20건)
    source_counts: dict[str, int] = {}
    scored_items = []

    for item in raw_news:
        sel_score = _calculate_selection_score(item, source_counts)
        # LLM이 선별한 경우 가산점
        if item.get("llm_selected"):
            sel_score += item.get("importance", 5) * 3
        scored_items.append((sel_score, item))

    scored_items.sort(key=lambda x: x[0], reverse=True)

    curated = []
    for score, item in scored_items:
        if len(curated) >= 20:
            break
        source = item.get("source", "")
        # 같은 소스에서 최대 5건
        if source_counts.get(source, 0) >= 5:
            continue
        source_counts[source] = source_counts.get(source, 0) + 1
        curated.append(item)

    # 최소 15건 보장 (부족하면 추가)
    if len(curated) < 15:
        remaining = [item for _, item in scored_items if item not in curated]
        curated.extend(remaining[: 15 - len(curated)])

    logger.info(f"큐레이션 완료: {len(raw_news)}건 → {len(curated)}건 선별")

    return {
        "curated_news": curated,
        "current_step": "news_curator",
        "errors": errors,
    }
