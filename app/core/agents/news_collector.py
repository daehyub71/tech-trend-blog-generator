"""Agent 1: NewsCollector — 7개 소스에서 뉴스를 병렬 수집한다."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from app.collectors import COLLECTOR_REGISTRY, get_collector
from app.core.states.blog_state import BlogGeneratorState
from app.db.database import init_db, save_news_items

logger = logging.getLogger(__name__)
KST = timezone(timedelta(hours=9))


async def collect_from_source(source_key: str, days: int = 7) -> list[dict]:
    """단일 소스에서 뉴스를 수집한다."""
    try:
        collector = get_collector(source_key)
        items = await collector.collect(days=days)
        logger.info(f"[{source_key}] {len(items)}건 수집")
        return [item.dict() for item in items]
    except Exception as e:
        logger.error(f"[{source_key}] 수집 실패: {e}")
        return []


async def news_collector_node(state: BlogGeneratorState) -> dict:
    """NewsCollector 에이전트 노드.

    모든 소스에서 뉴스를 병렬 수집하고 DB에 저장한다.
    """
    date_start = state.get("date_range_start", "")
    date_end = state.get("date_range_end", "")

    # 기간 계산
    if date_start and date_end:
        start_dt = datetime.strptime(date_start, "%Y-%m-%d")
        end_dt = datetime.strptime(date_end, "%Y-%m-%d")
        days = max((end_dt - start_dt).days, 1)
    else:
        days = 7
        now = datetime.now(KST)
        date_end = now.strftime("%Y-%m-%d")
        date_start = (now - timedelta(days=days)).strftime("%Y-%m-%d")

    logger.info(f"뉴스 수집 시작: {date_start} ~ {date_end} ({days}일)")

    # 병렬 수집
    tasks = [collect_from_source(key, days) for key in COLLECTOR_REGISTRY]
    results = await asyncio.gather(*tasks)

    # 결과 취합
    raw_news = []
    collection_summary = {}
    errors = list(state.get("errors", []))

    for source_key, items in zip(COLLECTOR_REGISTRY, results):
        collection_summary[source_key] = len(items)
        raw_news.extend(items)
        if not items:
            errors.append(f"[NewsCollector] {source_key} 수집 결과 없음")

    # DB 저장
    try:
        init_db()
        from app.db.models import NewsItem

        news_items = [NewsItem(**item) for item in raw_news]
        saved = save_news_items(news_items)
        logger.info(f"DB 저장: {saved}건 (중복 제외)")
    except Exception as e:
        logger.error(f"DB 저장 실패: {e}")
        errors.append(f"[NewsCollector] DB 저장 실패: {e}")

    logger.info(f"수집 완료: 총 {len(raw_news)}건 ({len(collection_summary)}개 소스)")

    return {
        "raw_news": raw_news,
        "collection_summary": collection_summary,
        "date_range_start": date_start,
        "date_range_end": date_end,
        "current_step": "news_collector",
        "errors": errors,
    }
