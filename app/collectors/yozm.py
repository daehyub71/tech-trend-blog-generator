"""요즘IT RSS 수집기."""

from __future__ import annotations

import logging
from datetime import datetime
from time import mktime

import feedparser

from app.collectors.base import BaseCollector, KST, load_source_config
from app.db.models import NewsItem

logger = logging.getLogger(__name__)


class YozmCollector(BaseCollector):
    """요즘IT (yozm.wishket.com) RSS 수집기."""

    source_name = "yozm"

    def __init__(self, config: dict | None = None):
        super().__init__(config or load_source_config("yozm"))

    async def collect(self, days: int = 7) -> list[NewsItem]:
        cutoff = self._cutoff_date(days)
        feed_url = self.config.get("feed_url", "https://yozm.wishket.com/magazine/feed/")
        max_items = self.config.get("max_items", 20)

        try:
            resp = await self.client.get(feed_url)
            resp.raise_for_status()
            feed = feedparser.parse(resp.text)
        except Exception as e:
            logger.error(f"요즘IT RSS 파싱 실패: {e}")
            return []

        items = []
        for entry in feed.entries[:max_items]:
            pub_date = self._parse_feed_date(entry)
            if pub_date.timestamp() < cutoff.timestamp():
                continue

            summary = entry.get("summary", entry.get("description", ""))
            if "<" in summary:
                from bs4 import BeautifulSoup

                summary = BeautifulSoup(summary, "html.parser").get_text(strip=True)
            if len(summary) > 500:
                summary = summary[:500] + "..."

            item = self._to_news_item(
                title=entry.get("title", ""),
                url=entry.get("link", ""),
                summary=summary,
                score=0.0,
                published_at=pub_date,
                tags=self._extract_tags(entry),
                language="ko",
            )
            items.append(item)

        logger.info(f"요즘IT: {len(items)}건 수집 완료")
        return items

    @staticmethod
    def _parse_feed_date(entry) -> datetime:
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            return datetime.fromtimestamp(mktime(entry.published_parsed), tz=KST)
        return datetime.now(KST)

    @staticmethod
    def _extract_tags(entry) -> list[str]:
        tags = []
        if hasattr(entry, "tags"):
            for tag in entry.tags:
                term = tag.get("term", "")
                if term:
                    tags.append(term)
        return tags
