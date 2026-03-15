"""GitHub Trending 수집기."""

from __future__ import annotations

import logging
import re

from bs4 import BeautifulSoup

from app.collectors.base import BaseCollector, load_source_config
from app.db.models import NewsItem

logger = logging.getLogger(__name__)


class GitHubTrendingCollector(BaseCollector):
    """GitHub Trending 페이지 스크래핑 수집기."""

    source_name = "github_trending"

    def __init__(self, config: dict | None = None):
        super().__init__(config or load_source_config("github_trending"))

    async def collect(self, days: int = 7) -> list[NewsItem]:
        since = self.config.get("since", "weekly")
        max_items = self.config.get("max_items", 25)
        url = f"https://github.com/trending?since={since}"

        try:
            resp = await self.client.get(url)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
        except Exception as e:
            logger.error(f"GitHub Trending 페이지 스크래핑 실패: {e}")
            return []

        items = []
        articles = soup.select("article.Box-row")

        for article in articles[:max_items]:
            try:
                item = self._parse_article(article)
                if item:
                    items.append(item)
            except Exception as e:
                logger.warning(f"GitHub 레포 파싱 실패: {e}")
                continue

        logger.info(f"GitHub Trending: {len(items)}건 수집 완료")
        return items

    def _parse_article(self, article) -> NewsItem | None:
        # 레포명
        h2 = article.select_one("h2 a")
        if not h2:
            return None
        repo_path = h2.get("href", "").strip("/")
        if not repo_path:
            return None
        repo_name = repo_path.split("/")[-1] if "/" in repo_path else repo_path

        # 설명
        p = article.select_one("p")
        description = p.get_text(strip=True) if p else ""

        # 언어
        lang_span = article.select_one("[itemprop='programmingLanguage']")
        language = lang_span.get_text(strip=True) if lang_span else ""

        # 스타 수
        stars = 0
        star_links = article.select("a.Link--muted")
        for link in star_links:
            href = link.get("href", "")
            if "/stargazers" in href:
                star_text = link.get_text(strip=True).replace(",", "")
                try:
                    stars = int(star_text)
                except ValueError:
                    pass
                break

        # 기간 내 스타 증가
        period_stars = 0
        span_stars = article.select_one("span.d-inline-block.float-sm-right")
        if span_stars:
            match = re.search(r"([\d,]+)\s+stars", span_stars.get_text())
            if match:
                period_stars = int(match.group(1).replace(",", ""))

        return self._to_news_item(
            title=f"{repo_path}: {description}" if description else repo_path,
            url=f"https://github.com/{repo_path}",
            summary=description,
            score=float(period_stars or stars),
            tags=[language] if language else [],
            language="en",
            extra={
                "repo": repo_path,
                "repo_name": repo_name,
                "programming_language": language,
                "total_stars": stars,
                "period_stars": period_stars,
            },
        )
