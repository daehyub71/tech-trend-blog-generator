"""Google Trends 수집기."""

from __future__ import annotations

import logging

from app.collectors.base import BaseCollector, load_source_config
from app.db.models import NewsItem

logger = logging.getLogger(__name__)


class GoogleTrendsCollector(BaseCollector):
    """Google Trends 키워드 트렌드 수집기."""

    source_name = "google_trends"

    def __init__(self, config: dict | None = None):
        super().__init__(config or load_source_config("google_trends"))

    async def collect(self, days: int = 7) -> list[NewsItem]:
        keywords = self.config.get("keywords", ["AI", "LLM", "GPT"])
        geo = self.config.get("geo", "KR")

        try:
            from pytrends.request import TrendReq

            pytrends = TrendReq(hl="ko", tz=540)  # KST = UTC+9 = 540분
        except Exception as e:
            logger.error(f"pytrends 초기화 실패: {e}")
            return []

        items = []

        # 키워드 트렌드 (최대 5개씩 조회)
        for i in range(0, len(keywords), 5):
            batch = keywords[i : i + 5]
            try:
                pytrends.build_payload(batch, cat=0, timeframe=f"now {days}-d", geo=geo)
                interest = pytrends.interest_over_time()

                if not interest.empty:
                    for kw in batch:
                        if kw in interest.columns:
                            avg_interest = float(interest[kw].mean())
                            max_interest = float(interest[kw].max())
                            item = self._to_news_item(
                                title=f"Google Trends: '{kw}' 검색 트렌드",
                                url=f"https://trends.google.com/trends/explore?q={kw}&geo={geo}",
                                summary=f"평균 관심도: {avg_interest:.1f}, 최대 관심도: {max_interest:.0f}",
                                score=avg_interest,
                                tags=[kw],
                                language="ko",
                                extra={
                                    "keyword": kw,
                                    "avg_interest": avg_interest,
                                    "max_interest": max_interest,
                                    "geo": geo,
                                },
                            )
                            items.append(item)
            except Exception as e:
                logger.warning(f"Google Trends '{batch}' 조회 실패: {e}")
                continue

        # 관련 인기 검색어
        try:
            pytrends.build_payload(keywords[:5], cat=0, timeframe=f"now {days}-d", geo=geo)
            related = pytrends.related_queries()

            for kw, queries in related.items():
                if queries and queries.get("rising") is not None:
                    rising_df = queries["rising"]
                    for _, row in rising_df.head(5).iterrows():
                        query = row.get("query", "")
                        value = float(row.get("value", 0))
                        item = self._to_news_item(
                            title=f"급상승 검색어: '{query}' (관련: {kw})",
                            url=f"https://trends.google.com/trends/explore?q={query}&geo={geo}",
                            summary=f"급상승률: {value}%",
                            score=value,
                            tags=[kw, query],
                            language="ko",
                            extra={
                                "type": "rising_query",
                                "related_keyword": kw,
                                "query": query,
                                "rise_percentage": value,
                            },
                        )
                        items.append(item)
        except Exception as e:
            logger.warning(f"Google Trends 관련 검색어 조회 실패: {e}")

        logger.info(f"Google Trends: {len(items)}건 수집 완료")
        return items
