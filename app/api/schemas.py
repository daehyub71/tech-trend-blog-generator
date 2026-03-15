"""API 요청/응답 스키마."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CollectRequest(BaseModel):
    """뉴스 수집 요청."""

    date_range_start: str = Field("", description="수집 시작일 (YYYY-MM-DD)")
    date_range_end: str = Field("", description="수집 종료일 (YYYY-MM-DD)")
    sources: list[str] = Field(default_factory=list, description="수집 소스 목록 (빈 값이면 전체)")


class GenerateRequest(BaseModel):
    """블로그 생성 요청."""

    date_range_start: str = Field("", description="수집 시작일")
    date_range_end: str = Field("", description="수집 종료일")
    focus_categories: list[str] = Field(default_factory=list, description="집중 카테고리")
    skip_collect: bool = Field(False, description="수집 건너뛰기 (기존 데이터 사용)")


class BlogResponse(BaseModel):
    """블로그 생성 결과."""

    title: str = ""
    markdown: str = ""
    html: str = ""
    hashtags: list[str] = []
    seo_metadata: dict = {}
    errors: list[str] = []
    export_dir: str = ""


class CollectResponse(BaseModel):
    """뉴스 수집 결과."""

    news_count: int = 0
    sources: dict[str, int] = {}
    errors: list[str] = []


class ExportedBlog(BaseModel):
    """내보낸 블로그 정보."""

    title: str = ""
    generated_at: str = ""
    hashtags: list[str] = []
    dir: str = ""


class HealthResponse(BaseModel):
    """헬스 체크 응답."""

    status: str = "ok"
    version: str = "1.0.0"
