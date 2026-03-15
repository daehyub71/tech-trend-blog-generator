"""GeekNews (news.hada.io) 웹 스크래핑 수집기."""

from __future__ import annotations

import logging
import re
from datetime import datetime

from bs4 import BeautifulSoup

from app.collectors.base import BaseCollector, KST, load_source_config
from app.db.models import NewsItem

logger = logging.getLogger(__name__)


class GeekNewsCollector(BaseCollector):
    """GeekNews 메인 페이지 스크래핑 수집기.

    RSS 피드가 403으로 차단되어 메인 페이지에서 직접 수집한다.
    """

    source_name = "geeknews"

    def __init__(self, config: dict | None = None):
        super().__init__(config or load_source_config("geeknews"))

    async def collect(self, days: int = 7) -> list[NewsItem]:
        max_items = self.config.get("max_items", 30)
        items = []

        # 여러 페이지 수집 (페이지당 ~20개)
        pages_to_fetch = (max_items // 20) + 1
        for page in range(1, pages_to_fetch + 1):
            page_items = await self._collect_page(page)
            items.extend(page_items)
            if len(items) >= max_items:
                break

        items = items[:max_items]
        logger.info(f"GeekNews: {len(items)}건 수집 완료")
        return items

    async def _collect_page(self, page: int) -> list[NewsItem]:
        url = "https://news.hada.io/" if page == 1 else f"https://news.hada.io/?page={page}"

        try:
            resp = await self.client.get(url)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
        except Exception as e:
            logger.error(f"GeekNews 페이지 {page} 스크래핑 실패: {e}")
            return []

        items = []
        rows = soup.select("div.topic_row")

        for row in rows:
            try:
                item = self._parse_topic_row(row)
                if item:
                    items.append(item)
            except Exception as e:
                logger.warning(f"GeekNews 토픽 파싱 실패: {e}")
                continue

        return items

    def _parse_topic_row(self, row) -> NewsItem | None:
        # 제목 + 외부 링크
        title_div = row.select_one("div.topictitle")
        if not title_div:
            return None

        title_link = title_div.select_one("a")
        if not title_link:
            return None

        title = title_link.get_text(strip=True)
        url = title_link.get("href", "")

        # 요약 (topicdesc)
        desc_div = row.select_one("div.topicdesc")
        summary = ""
        if desc_div:
            # 첫 번째 a 태그의 텍스트가 요약
            desc_link = desc_div.select_one("a")
            if desc_link:
                summary = desc_link.get_text(strip=True)
            else:
                summary = desc_div.get_text(strip=True)
        # 마크다운 링크 형식 정리
        summary = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", summary)
        if len(summary) > 500:
            summary = summary[:500] + "..."

        # 포인트 (votenum)
        score = 0.0
        vote_div = row.select_one("div.votenum")
        if vote_div:
            try:
                score = float(vote_div.get_text(strip=True))
            except ValueError:
                pass

        # 메타 정보 (topicinfo: 작성자, 시간, 댓글)
        info_div = row.select_one("div.topicinfo")
        time_text = ""
        comments = 0
        if info_div:
            info_text = info_div.get_text(strip=True)
            # 댓글 수 추출
            comment_match = re.search(r"댓글\s*(\d+)", info_text)
            if comment_match:
                comments = int(comment_match.group(1))
            # 시간 텍스트 추출 (e.g. "2시간전", "1일전")
            time_match = re.search(r"(\d+)(시간|일|분)전", info_text)
            if time_match:
                time_text = time_match.group(0)

        # topic ID 추출
        topic_id = ""
        if info_div:
            topic_link = info_div.select_one("a[href*='topic?id=']")
            if topic_link:
                href = topic_link.get("href", "")
                id_match = re.search(r"id=(\d+)", href)
                if id_match:
                    topic_id = id_match.group(1)

        hada_url = f"https://news.hada.io/topic?id={topic_id}" if topic_id else url

        return self._to_news_item(
            title=title,
            url=url,
            summary=summary,
            score=score,
            tags=[],
            language="ko",
            extra={
                "hada_url": hada_url,
                "topic_id": topic_id,
                "comments": comments,
                "time_text": time_text,
            },
        )
