"""Agent 3: TrendAnalyzer — 큐레이션된 뉴스에서 핵심 토픽을 도출한다."""

from __future__ import annotations

import logging
import re
from collections import Counter
from pathlib import Path

from app.core.services.llm_service import generate_json
from app.core.states.blog_state import BlogGeneratorState

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent.parent.parent.parent / "prompts" / "analyzer.txt"

# 불용어 (키워드 빈도 분석에서 제외)
STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "can", "shall", "to", "of", "in", "for",
    "on", "with", "at", "by", "from", "as", "into", "through", "during",
    "and", "but", "or", "nor", "not", "so", "yet", "both", "either",
    "it", "its", "this", "that", "these", "those", "my", "your", "his",
    "her", "our", "their", "what", "which", "who", "whom", "how", "when",
    "where", "why", "all", "each", "every", "no", "any", "few", "more",
    "new", "also", "just", "than", "very", "about", "up", "out", "if",
    "after", "before", "while", "such", "only", "over", "same",
}


def _extract_keywords(items: list[dict], top_n: int = 30) -> dict[str, int]:
    """뉴스 제목+요약에서 키워드 빈도를 추출한다."""
    counter: Counter = Counter()

    for item in items:
        text = f"{item.get('title', '')} {item.get('summary', '')}"
        # 영문 단어 + 한글 단어 추출
        words = re.findall(r"[A-Za-z][A-Za-z0-9.+-]+|[가-힣]{2,}", text)
        for word in words:
            lower = word.lower()
            if lower not in STOPWORDS and len(lower) >= 2:
                counter[word] += 1

    return dict(counter.most_common(top_n))


async def trend_analyzer_node(state: BlogGeneratorState) -> dict:
    """TrendAnalyzer 에이전트 노드."""
    curated_news = state.get("curated_news", [])
    errors = list(state.get("errors", []))

    if not curated_news:
        errors.append("[TrendAnalyzer] 분석할 뉴스가 없음")
        return {
            "trend_analysis": {},
            "top_topics": [],
            "keyword_frequencies": {},
            "current_step": "trend_analyzer",
            "errors": errors,
        }

    logger.info(f"트렌드 분석 시작: {len(curated_news)}건")

    # 1. 키워드 빈도 분석
    keyword_frequencies = _extract_keywords(curated_news)
    logger.info(f"키워드 추출: {len(keyword_frequencies)}개")

    # 2. LLM 토픽 분석
    try:
        prompt_template = PROMPT_PATH.read_text(encoding="utf-8")

        news_text_parts = []
        for i, item in enumerate(curated_news):
            cat = item.get("category", "")
            news_text_parts.append(
                f"[{i}] [{item.get('source', '')}] [{cat}] {item.get('title', '')} "
                f"| {item.get('summary', '')[:150]}"
            )
        curated_text = "\n".join(news_text_parts)
        prompt = prompt_template.replace("{curated_news}", curated_text)

        trend_analysis = await generate_json(prompt, temperature=0.4)

        if isinstance(trend_analysis, dict):
            top_topics = trend_analysis.get("topics", [])
            logger.info(f"LLM 토픽 분석 완료: {len(top_topics)}개 토픽")
        else:
            top_topics = []
            logger.warning(f"LLM 응답 형식 불일치: {type(trend_analysis)}")
            trend_analysis = {}

    except Exception as e:
        logger.warning(f"LLM 트렌드 분석 실패 (카테고리 기반으로 대체): {e}")
        errors.append(f"[TrendAnalyzer] LLM 분석 실패: {e}")

        # Fallback: 카테고리 기반 토픽 생성
        trend_analysis = {}
        top_topics = _fallback_topics(curated_news)

    return {
        "trend_analysis": trend_analysis,
        "top_topics": top_topics,
        "keyword_frequencies": keyword_frequencies,
        "current_step": "trend_analyzer",
        "errors": errors,
    }


def _fallback_topics(news: list[dict]) -> list[dict]:
    """LLM 실패 시 카테고리 기반으로 토픽을 생성한다."""
    from pathlib import Path

    import yaml

    categories_path = Path(__file__).parent.parent.parent.parent / "config" / "categories.yaml"
    with open(categories_path, encoding="utf-8") as f:
        categories = yaml.safe_load(f).get("categories", {})

    # 카테고리별 뉴스 그룹핑
    by_category: dict[str, list[int]] = {}
    for i, item in enumerate(news):
        cat = item.get("category", "uncategorized")
        by_category.setdefault(cat, []).append(i)

    topics = []
    for cat_key, indices in sorted(by_category.items(), key=lambda x: -len(x[1])):
        if not indices:
            continue
        cat_info = categories.get(cat_key, {})
        topics.append({
            "id": f"topic_{cat_key}",
            "title": cat_info.get("display", cat_key),
            "summary": f"{cat_info.get('name', cat_key)} 관련 뉴스 {len(indices)}건",
            "news_indices": indices,
            "keywords": cat_info.get("keywords", [])[:5],
        })

    return topics[:5]
