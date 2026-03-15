"""FastAPI 애플리케이션 진입점."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from app.api.routes import router
from app.scheduler import start_scheduler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Tech Trend Blog Generator",
    description="AI 기술 트렌드 뉴스를 수집하여 네이버 블로그 글을 자동 생성합니다.",
    version="1.0.0",
)

app.include_router(router, prefix="/api")


@app.on_event("startup")
async def startup_event():
    """앱 시작 시 스케줄러를 실행한다."""
    try:
        start_scheduler()
        logger.info("스케줄러 시작 완료")
    except Exception as e:
        logger.warning(f"스케줄러 시작 실패 (앱은 정상 동작): {e}")
