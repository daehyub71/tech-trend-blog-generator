"""Hacker News API 수집기."""

from __future__ import annotations

import asyncio
import logging

from app.collectors.base import BaseCollector, load_source_config
from app.db.models import NewsItem

logger = logging.getLogger(__name__)

HN_API_BASE = "https://hacker-news.firebaseio.com/v0"


class HackerNewsCollector(BaseCollector):
    """Hacker News Top/Best 스토리 수집기."""

    source_name = "hackernews"

    def __init__(self, config: dict | None = None):
        super().__init__(config or load_source_config("hackernews"))

    async def collect(self, days: int = 7) -> list[NewsItem]:
        cutoff = self._cutoff_date(days)
        max_items = self.config.get("max_items", 50)

        try:
            resp = await self.client.get(f"{HN_API_BASE}/topstories.json")
            resp.raise_for_status()
            story_ids = resp.json()[:max_items]
        except Exception as e:
            logger.error(f"HackerNews 스토리 목록 조회 실패: {e}")
            return []

        tasks = [self._fetch_item(sid) for sid in story_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        items = []
        for result in results:
            if isinstance(result, Exception):
                continue
            if result is None:
                continue
            pub_date = self.parse_datetime(result.get("time", 0))
            if pub_date.timestamp() < cutoff.timestamp():
                continue
            if result.get("type") != "story":
                continue

            item = self._to_news_item(
                title=result.get("title", ""),
                url=result.get("url", f"https://news.ycombinator.com/item?id={result['id']}"),
                summary="",
                score=float(result.get("score", 0)),
                published_at=pub_date,
                tags=[],
                language="en",
                extra={
                    "hn_id": result.get("id"),
                    "comments": result.get("descendants", 0),
                },
            )
            items.append(item)

        logger.info(f"HackerNews: {len(items)}건 수집 완료")
        return items

    async def _fetch_item(self, item_id: int) -> dict | None:
        try:
            resp = await self.client.get(f"{HN_API_BASE}/item/{item_id}.json")
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.warning(f"HN item {item_id} 조회 실패: {e}")
            return None
