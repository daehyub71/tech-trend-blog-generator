"""뉴스 수집기 베이스 클래스."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone

import httpx
import yaml

from app.db.models import NewsItem

logger = logging.getLogger(__name__)

KST = timezone(timedelta(hours=9))


class BaseCollector(ABC):
    """모든 뉴스 수집기의 베이스 클래스."""

    source_name: str = ""

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.client = httpx.AsyncClient(
            timeout=self.config.get("request_timeout", 30),
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            },
        )

    async def close(self):
        await self.client.aclose()

    @abstractmethod
    async def collect(self, days: int = 7) -> list[NewsItem]:
        """지정된 기간 동안의 뉴스를 수집한다.

        Args:
            days: 수집할 기간 (일 수, 기본 7일)

        Returns:
            수집된 뉴스 아이템 리스트
        """
        ...

    def _cutoff_date(self, days: int) -> datetime:
        """수집 기준 날짜를 반환한다."""
        return datetime.now(KST) - timedelta(days=days)

    def _to_news_item(
        self,
        title: str,
        url: str = "",
        summary: str = "",
        score: float = 0.0,
        published_at: datetime | None = None,
        tags: list[str] | None = None,
        language: str = "en",
        extra: dict | None = None,
    ) -> NewsItem:
        """공통 필드로 NewsItem을 생성한다."""
        return NewsItem(
            source=self.source_name,
            title=title,
            url=url,
            summary=summary,
            score=score,
            published_at=published_at or datetime.now(KST),
            collected_at=datetime.now(KST),
            tags=tags or [],
            language=language,
            extra=extra or {},
        )

    @staticmethod
    def parse_datetime(value, fmt: str | None = None) -> datetime:
        """다양한 형식의 날짜를 파싱한다."""
        if isinstance(value, datetime):
            return value
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value, tz=KST)
        if isinstance(value, str) and fmt:
            return datetime.strptime(value, fmt).replace(tzinfo=KST)
        return datetime.now(KST)


def load_source_config(source_key: str) -> dict:
    """sources.yaml에서 특정 소스 설정을 로드한다."""
    import pathlib

    config_path = pathlib.Path(__file__).parent.parent.parent / "config" / "sources.yaml"
    with open(config_path, encoding="utf-8") as f:
        all_config = yaml.safe_load(f)

    source_config = all_config.get("sources", {}).get(source_key, {})
    defaults = all_config.get("defaults", {})
    return {**defaults, **source_config}
