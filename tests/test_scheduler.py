"""스케줄러 테스트."""

from __future__ import annotations

from app.scheduler import create_scheduler


def test_create_scheduler():
    scheduler = create_scheduler()
    jobs = scheduler.get_jobs()
    assert len(jobs) == 1
    assert jobs[0].id == "daily_news_collection"
    assert jobs[0].name == "매일 뉴스 수집"
