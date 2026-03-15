"""뉴스 수집기 레지스트리."""

from __future__ import annotations

from app.collectors.base import BaseCollector
from app.collectors.geeknews import GeekNewsCollector
from app.collectors.github_trending import GitHubTrendingCollector
from app.collectors.google_trends import GoogleTrendsCollector
from app.collectors.hackernews import HackerNewsCollector
from app.collectors.huggingface import HuggingFaceCollector
from app.collectors.techcrunch import TechCrunchCollector
from app.collectors.yozm import YozmCollector

# 소스 키 → 수집기 클래스 매핑
COLLECTOR_REGISTRY: dict[str, type[BaseCollector]] = {
    "hackernews": HackerNewsCollector,
    "geeknews": GeekNewsCollector,
    "github_trending": GitHubTrendingCollector,
    "huggingface": HuggingFaceCollector,
    "techcrunch": TechCrunchCollector,
    "yozm": YozmCollector,
    "google_trends": GoogleTrendsCollector,
}


def get_collector(source_key: str) -> BaseCollector:
    """소스 키로 수집기 인스턴스를 생성한다."""
    cls = COLLECTOR_REGISTRY.get(source_key)
    if cls is None:
        raise ValueError(f"알 수 없는 소스: {source_key}. 사용 가능: {list(COLLECTOR_REGISTRY.keys())}")
    return cls()


def get_all_collectors() -> dict[str, BaseCollector]:
    """모든 수집기 인스턴스를 반환한다."""
    return {key: cls() for key, cls in COLLECTOR_REGISTRY.items()}
