"""수집기 단위 테스트."""

import pytest

from app.collectors import COLLECTOR_REGISTRY, get_all_collectors, get_collector
from app.collectors.base import BaseCollector, load_source_config
from app.db.models import NewsItem


# ── 레지스트리 테스트 ──


def test_registry_has_all_sources():
    expected = {"hackernews", "geeknews", "github_trending", "huggingface", "techcrunch", "yozm", "google_trends"}
    assert set(COLLECTOR_REGISTRY.keys()) == expected


def test_get_collector_returns_instance():
    for key in COLLECTOR_REGISTRY:
        collector = get_collector(key)
        assert isinstance(collector, BaseCollector)
        assert collector.source_name == key


def test_get_collector_invalid_source():
    with pytest.raises(ValueError, match="알 수 없는 소스"):
        get_collector("invalid_source")


def test_get_all_collectors():
    collectors = get_all_collectors()
    assert len(collectors) == len(COLLECTOR_REGISTRY)
    for key, collector in collectors.items():
        assert isinstance(collector, BaseCollector)


# ── NewsItem 모델 테스트 ──


def test_news_item_creation():
    item = NewsItem(source="test", title="Test Title")
    assert item.source == "test"
    assert item.title == "Test Title"
    assert item.url == ""
    assert item.tags == []
    assert item.language == "en"


def test_news_item_with_all_fields():
    item = NewsItem(
        source="hackernews",
        title="AI breakthrough",
        url="https://example.com",
        summary="A summary",
        category="ai_model",
        score=150.0,
        tags=["AI", "ML"],
        language="en",
        extra={"hn_id": 12345},
    )
    assert item.score == 150.0
    assert item.extra["hn_id"] == 12345


# ── Config 로드 테스트 ──


def test_load_source_config():
    config = load_source_config("hackernews")
    assert config.get("name") == "Hacker News"
    assert config.get("enabled") is True


def test_load_source_config_includes_defaults():
    config = load_source_config("hackernews")
    assert "request_timeout" in config or "retry_count" in config


# ── BaseCollector 공통 메서드 테스트 ──


def test_to_news_item():
    collector = get_collector("hackernews")
    item = collector._to_news_item(
        title="Test",
        url="https://example.com",
        score=42.0,
    )
    assert isinstance(item, NewsItem)
    assert item.source == "hackernews"
    assert item.title == "Test"
    assert item.score == 42.0


def test_parse_datetime_from_timestamp():
    dt = BaseCollector.parse_datetime(1700000000)
    assert dt.year >= 2023


def test_parse_datetime_from_string():
    dt = BaseCollector.parse_datetime("2024-01-15", fmt="%Y-%m-%d")
    assert dt.year == 2024
    assert dt.month == 1


# ── 개별 수집기 실제 수집 테스트 (네트워크 필요) ──


@pytest.mark.asyncio
async def test_hackernews_collector():
    collector = get_collector("hackernews")
    try:
        items = await collector.collect(days=7)
        assert isinstance(items, list)
        if items:
            assert isinstance(items[0], NewsItem)
            assert items[0].source == "hackernews"
            assert items[0].title
    finally:
        await collector.close()


@pytest.mark.asyncio
async def test_geeknews_collector():
    collector = get_collector("geeknews")
    try:
        items = await collector.collect(days=7)
        assert isinstance(items, list)
        if items:
            assert items[0].source == "geeknews"
            assert items[0].language == "ko"
    finally:
        await collector.close()


@pytest.mark.asyncio
async def test_github_trending_collector():
    collector = get_collector("github_trending")
    try:
        items = await collector.collect(days=7)
        assert isinstance(items, list)
        if items:
            assert items[0].source == "github_trending"
            assert "github.com" in items[0].url
    finally:
        await collector.close()


@pytest.mark.asyncio
async def test_huggingface_collector():
    collector = get_collector("huggingface")
    try:
        items = await collector.collect(days=7)
        assert isinstance(items, list)
        if items:
            assert items[0].source == "huggingface"
            assert "huggingface.co" in items[0].url
    finally:
        await collector.close()


@pytest.mark.asyncio
async def test_techcrunch_collector():
    collector = get_collector("techcrunch")
    try:
        items = await collector.collect(days=7)
        assert isinstance(items, list)
        if items:
            assert items[0].source == "techcrunch"
    finally:
        await collector.close()


@pytest.mark.asyncio
async def test_yozm_collector():
    collector = get_collector("yozm")
    try:
        items = await collector.collect(days=7)
        assert isinstance(items, list)
        if items:
            assert items[0].source == "yozm"
            assert items[0].language == "ko"
    finally:
        await collector.close()


@pytest.mark.asyncio
async def test_google_trends_collector():
    collector = get_collector("google_trends")
    try:
        items = await collector.collect(days=7)
        assert isinstance(items, list)
        # Google Trends는 429 에러가 발생할 수 있으므로 빈 리스트도 허용
    finally:
        await collector.close()
