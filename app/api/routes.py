"""FastAPI 라우트."""

from __future__ import annotations

import logging
from collections import Counter

from fastapi import APIRouter

from app.api.schemas import (
    BlogResponse,
    CollectRequest,
    CollectResponse,
    ExportedBlog,
    GenerateRequest,
    HealthResponse,
)
from app.publishers.file_exporter import list_exported_blogs

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """헬스 체크."""
    return HealthResponse()


@router.post("/collect", response_model=CollectResponse)
async def collect_news(req: CollectRequest):
    """뉴스 수집 API."""
    from app.core.agents.news_collector import news_collector_node

    state = {
        "date_range_start": req.date_range_start,
        "date_range_end": req.date_range_end,
        "errors": [],
    }

    result = await news_collector_node(state)
    raw_news = result.get("raw_news", [])

    source_counts = dict(Counter(n.get("source", "unknown") for n in raw_news))

    return CollectResponse(
        news_count=len(raw_news),
        sources=source_counts,
        errors=result.get("errors", []),
    )


@router.post("/generate", response_model=BlogResponse)
async def generate_blog(req: GenerateRequest):
    """블로그 생성 API (전체 워크플로우)."""
    from app.core.workflow.graph import run_workflow

    result = await run_workflow(
        date_range_start=req.date_range_start,
        date_range_end=req.date_range_end,
        focus_categories=req.focus_categories,
    )

    return BlogResponse(
        title=result.get("blog_title", ""),
        markdown=result.get("blog_draft", ""),
        html=result.get("blog_html", ""),
        hashtags=result.get("hashtags", []),
        seo_metadata=result.get("seo_metadata", {}),
        errors=result.get("errors", []),
        export_dir=result.get("seo_metadata", {}).get("export_dir", ""),
    )


@router.get("/blogs", response_model=list[ExportedBlog])
async def list_blogs():
    """내보낸 블로그 목록."""
    blogs = list_exported_blogs()
    return [
        ExportedBlog(
            title=b.get("title", ""),
            generated_at=b.get("generated_at", ""),
            hashtags=b.get("hashtags", []),
            dir=b.get("dir", ""),
        )
        for b in blogs
    ]
