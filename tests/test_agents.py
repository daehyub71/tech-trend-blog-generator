"""에이전트 단위 테스트."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest

KST = timezone(timedelta(hours=9))


# ── LLM 서비스 테스트 ──


def test_extract_json_from_code_block():
    from app.core.services.llm_service import _extract_json

    text = '```json\n{"key": "value"}\n```'
    result = _extract_json(text)
    assert result == {"key": "value"}


def test_extract_json_from_raw():
    from app.core.services.llm_service import _extract_json

    text = '{"key": 123}'
    result = _extract_json(text)
    assert result == {"key": 123}


def test_extract_json_from_mixed_text():
    from app.core.services.llm_service import _extract_json

    text = 'Here is the result:\n{"items": [1, 2, 3]}\nDone.'
    result = _extract_json(text)
    assert result == {"items": [1, 2, 3]}


def test_extract_json_array():
    from app.core.services.llm_service import _extract_json

    text = '[{"a": 1}, {"a": 2}]'
    result = _extract_json(text)
    assert isinstance(result, list)
    assert len(result) == 2


def test_extract_json_invalid():
    from app.core.services.llm_service import _extract_json

    result = _extract_json("not json at all")
    assert result == {}


# ── NewsCurator 키워드 분류 ──


def test_classify_by_keywords():
    from app.core.agents.news_curator import _classify_by_keywords

    categories = {
        "ai_model": {"keywords": ["GPT", "Claude", "LLM"]},
        "hardware": {"keywords": ["GPU", "NVIDIA", "chip"]},
        "dev_tools": {"keywords": ["Copilot", "IDE", "code"]},
    }

    assert _classify_by_keywords("GPT-5 breaks records", "", categories) == "ai_model"
    assert _classify_by_keywords("NVIDIA launches new GPU", "", categories) == "hardware"
    assert _classify_by_keywords("Random news", "", categories) == ""


def test_selection_score():
    from app.core.agents.news_curator import _calculate_selection_score

    item = {"score": 100, "source": "hackernews", "language": "ko"}
    source_counts = {"hackernews": 0}
    score = _calculate_selection_score(item, source_counts)
    assert score > 100  # base + diversity + korean bonus

    item_en = {"score": 100, "source": "hackernews", "language": "en"}
    score_en = _calculate_selection_score(item_en, source_counts)
    assert score > score_en  # 한국어 뉴스가 더 높은 점수


# ── TrendAnalyzer 키워드 추출 ──


def test_extract_keywords():
    from app.core.agents.trend_analyzer import _extract_keywords

    items = [
        {"title": "GPT-5 released by OpenAI", "summary": "New GPT model"},
        {"title": "GPT-5 benchmark results", "summary": "GPT scores high"},
        {"title": "NVIDIA new chip announced", "summary": "Blackwell GPU"},
    ]
    kw = _extract_keywords(items, top_n=5)
    assert "GPT" in kw or "GPT-5" in kw
    assert kw.get("GPT-5", 0) >= 2 or kw.get("GPT", 0) >= 2


def test_fallback_topics():
    from app.core.agents.trend_analyzer import _fallback_topics

    news = [
        {"category": "ai_model", "title": "A", "summary": ""},
        {"category": "ai_model", "title": "B", "summary": ""},
        {"category": "hardware", "title": "C", "summary": ""},
    ]
    topics = _fallback_topics(news)
    assert len(topics) >= 2
    assert topics[0]["id"].startswith("topic_")


# ── BlogWriter 유틸 ──


def test_calculate_week_number():
    from app.core.agents.blog_writer import _calculate_week_number

    year, month, week = _calculate_week_number("2026-03-15")
    assert year == 2026
    assert month == 3
    assert week == 3  # 15일 = 3주차


def test_build_topics_text():
    from app.core.agents.blog_writer import _build_topics_text

    topics = [{"title": "AI 모델", "summary": "요약", "news_indices": [0]}]
    news = [{"source": "hn", "title": "GPT-5", "summary": "New model"}]
    text = _build_topics_text(topics, news)
    assert "AI 모델" in text
    assert "GPT-5" in text


# ── SEOOptimizer HTML 변환 ──


def test_md_to_html_basic():
    from app.core.agents.seo_optimizer import _md_to_html_basic

    md = "# 제목\n\n## 섹션1\n\n**굵게** 텍스트\n\n- 항목1\n- 항목2"
    html = _md_to_html_basic(md)
    assert "<strong>제목</strong>" in html
    assert "<strong>섹션1</strong>" in html
    assert "• 항목1" in html


def test_inline_format():
    from app.core.agents.seo_optimizer import _inline_format

    text = "**굵은** 글씨와 #오픈AI 해시태그"
    result = _inline_format(text)
    assert "<strong>굵은</strong>" in result
    assert "<strong>#오픈AI</strong>" in result


def test_extract_hashtags():
    from app.core.agents.seo_optimizer import _extract_hashtags_from_text

    text = "#오픈AI가 #GPT5를 발표했습니다. #AI트렌드 관련"
    tags = _extract_hashtags_from_text(text)
    assert "#오픈AI" in tags or "#오픈AI가" in tags
    assert len(tags) >= 2


# ── 에이전트 노드 통합 (mock LLM) ──


@pytest.mark.asyncio
async def test_curator_node_with_empty_news():
    from app.core.agents.news_curator import news_curator_node

    state = {"raw_news": [], "errors": []}
    result = await news_curator_node(state)
    assert result["curated_news"] == []
    assert any("없음" in e for e in result["errors"])


@pytest.mark.asyncio
async def test_curator_node_keyword_fallback():
    """LLM 실패 시 키워드 기반으로 큐레이션한다."""
    from app.core.agents.news_curator import news_curator_node

    news = []
    for i in range(25):
        news.append({
            "source": "hackernews" if i % 2 == 0 else "techcrunch",
            "title": f"GPT-{i} new model release",
            "summary": "AI model news",
            "url": f"https://example.com/{i}",
            "score": 100 - i,
            "language": "en",
            "category": "",
        })

    state = {"raw_news": news, "errors": []}

    with patch("app.core.agents.news_curator.generate_json", side_effect=Exception("LLM unavailable")):
        result = await news_curator_node(state)

    assert 15 <= len(result["curated_news"]) <= 20
    # 카테고리가 할당되었는지 확인
    categories = [n.get("category") for n in result["curated_news"]]
    assert any(c == "ai_model" for c in categories)


@pytest.mark.asyncio
async def test_analyzer_node_with_empty_news():
    from app.core.agents.trend_analyzer import trend_analyzer_node

    state = {"curated_news": [], "errors": []}
    result = await trend_analyzer_node(state)
    assert result["top_topics"] == []


@pytest.mark.asyncio
async def test_analyzer_node_fallback():
    """LLM 실패 시 카테고리 기반 토픽을 생성한다."""
    from app.core.agents.trend_analyzer import trend_analyzer_node

    news = [
        {"category": "ai_model", "title": "GPT-5", "summary": "new model", "source": "hn"},
        {"category": "ai_model", "title": "Claude-4", "summary": "Anthropic", "source": "tc"},
        {"category": "hardware", "title": "NVIDIA H200", "summary": "GPU", "source": "hn"},
    ]
    state = {"curated_news": news, "errors": []}

    with patch("app.core.agents.trend_analyzer.generate_json", side_effect=Exception("LLM unavailable")):
        result = await trend_analyzer_node(state)

    assert len(result["top_topics"]) >= 2
    assert len(result["keyword_frequencies"]) > 0


@pytest.mark.asyncio
async def test_writer_node_with_empty_news():
    from app.core.agents.blog_writer import blog_writer_node

    state = {"curated_news": [], "top_topics": [], "errors": []}
    result = await blog_writer_node(state)
    assert result["blog_draft"] == ""


@pytest.mark.asyncio
async def test_writer_node_generates_blog():
    """BlogWriter가 LLM으로 블로그 글을 생성한다."""
    from app.core.agents.blog_writer import blog_writer_node

    mock_blog = """# [AI 주간 동향] 2026년 3월 3주차: GPT-5, 하드웨어, 그리고 오픈소스

안녕하세요! 이번 주 AI 동향입니다.

## 모델 전쟁

**오픈AI: 'GPT-5' 출시**
#오픈AI가 GPT-5를 발표했습니다.

## 마무리

다음 주에도 기대해주세요!
"""

    state = {
        "curated_news": [{"source": "hn", "title": "GPT-5", "summary": "new"}],
        "top_topics": [{"title": "모델 전쟁", "summary": "요약", "news_indices": [0]}],
        "trend_analysis": {"title_keywords": ["GPT-5", "하드웨어", "오픈소스"]},
        "date_range_start": "2026-03-08",
        "date_range_end": "2026-03-15",
        "errors": [],
    }

    with patch("app.core.agents.blog_writer.generate", new_callable=AsyncMock, return_value=mock_blog):
        result = await blog_writer_node(state)

    assert "[AI 주간 동향]" in result["blog_title"]
    assert len(result["blog_draft"]) > 0
    assert "모델 전쟁" in result["blog_sections"]


@pytest.mark.asyncio
async def test_seo_node_with_empty_draft():
    from app.core.agents.seo_optimizer import seo_optimizer_node

    state = {"blog_draft": "", "errors": []}
    result = await seo_optimizer_node(state)
    assert result["blog_html"] == ""


@pytest.mark.asyncio
async def test_seo_node_basic_conversion():
    """LLM 실패 시 기본 HTML 변환이 작동한다."""
    from app.core.agents.seo_optimizer import seo_optimizer_node

    md = "# 테스트 제목\n\n## 섹션\n\n#오픈AI 관련 뉴스입니다.\n\n- 항목1"

    state = {
        "blog_draft": md,
        "blog_title": "테스트 제목",
        "date_range_start": "2026-03-08",
        "date_range_end": "2026-03-15",
        "errors": [],
    }

    with patch("app.core.agents.seo_optimizer.generate_json", side_effect=Exception("LLM unavailable")):
        with patch("app.core.agents.seo_optimizer.save_blog_post", return_value=1):
            result = await seo_optimizer_node(state)

    assert len(result["blog_html"]) > 0
    assert "<strong>" in result["blog_html"]
    assert len(result["hashtags"]) > 0
    assert "#오픈AI" in result["hashtags"]
