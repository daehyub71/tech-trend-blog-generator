"""APScheduler 기반 자동 뉴스 수집 스케줄러.

매일 KST 08:00에 뉴스 수집을 자동 실행한다.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

logger = logging.getLogger(__name__)

KST = timezone(timedelta(hours=9))


async def _collect_news_job() -> None:
    """뉴스 수집 작업."""
    from app.core.agents.news_collector import news_collector_node

    now = datetime.now(KST)
    end = now.strftime("%Y-%m-%d")
    start = (now - timedelta(days=7)).strftime("%Y-%m-%d")

    logger.info(f"[스케줄러] 뉴스 수집 시작: {start} ~ {end}")

    state = {
        "date_range_start": start,
        "date_range_end": end,
        "errors": [],
    }

    try:
        result = await news_collector_node(state)
        news_count = len(result.get("raw_news", []))
        errors = result.get("errors", [])
        logger.info(f"[스케줄러] 수집 완료: {news_count}건")
        if errors:
            logger.warning(f"[스케줄러] 수집 경고 {len(errors)}건: {errors}")
    except Exception as e:
        logger.error(f"[스케줄러] 수집 실패: {e}")


def create_scheduler() -> AsyncIOScheduler:
    """스케줄러를 생성한다.

    매일 KST 08:00 (UTC 23:00)에 뉴스 수집을 실행한다.
    """
    scheduler = AsyncIOScheduler(timezone=KST)

    scheduler.add_job(
        _collect_news_job,
        trigger=CronTrigger(hour=8, minute=0, timezone=KST),
        id="daily_news_collection",
        name="매일 뉴스 수집",
        replace_existing=True,
    )

    logger.info("[스케줄러] 매일 KST 08:00 뉴스 수집 등록")
    return scheduler


def start_scheduler() -> AsyncIOScheduler:
    """스케줄러를 시작한다."""
    scheduler = create_scheduler()
    scheduler.start()
    logger.info("[스케줄러] 시작됨")
    return scheduler
