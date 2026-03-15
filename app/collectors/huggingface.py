"""HuggingFace 트렌딩 모델/스페이스 수집기."""

from __future__ import annotations

import logging

from app.collectors.base import BaseCollector, load_source_config
from app.db.models import NewsItem

logger = logging.getLogger(__name__)


class HuggingFaceCollector(BaseCollector):
    """HuggingFace Hub 트렌딩 모델 및 Spaces 수집기."""

    source_name = "huggingface"

    def __init__(self, config: dict | None = None):
        super().__init__(config or load_source_config("huggingface"))

    async def collect(self, days: int = 7) -> list[NewsItem]:
        items = []

        models = await self._collect_trending_models()
        items.extend(models)

        spaces = await self._collect_trending_spaces()
        items.extend(spaces)

        logger.info(f"HuggingFace: {len(items)}건 수집 완료 (모델 {len(models)}, 스페이스 {len(spaces)})")
        return items

    async def _collect_trending_models(self) -> list[NewsItem]:
        max_models = self.config.get("max_models", 15)

        try:
            from huggingface_hub import list_models

            models = list(list_models(sort="trendingScore", limit=max_models))
        except Exception as e:
            logger.error(f"HuggingFace 트렌딩 모델 조회 실패: {e}")
            return []

        items = []
        for model in models:
            model_id = model.id or ""
            item = self._to_news_item(
                title=f"[Model] {model_id}",
                url=f"https://huggingface.co/{model_id}",
                summary=getattr(model, "pipeline_tag", "") or "",
                score=float(getattr(model, "likes", 0) or 0),
                tags=list(getattr(model, "tags", []) or [])[:5],
                language="en",
                extra={
                    "type": "model",
                    "model_id": model_id,
                    "pipeline_tag": getattr(model, "pipeline_tag", ""),
                    "likes": getattr(model, "likes", 0),
                    "downloads": getattr(model, "downloads", 0),
                },
            )
            items.append(item)
        return items

    async def _collect_trending_spaces(self) -> list[NewsItem]:
        max_spaces = self.config.get("max_spaces", 10)

        try:
            from huggingface_hub import list_spaces

            spaces = list(list_spaces(sort="trendingScore", limit=max_spaces))
        except Exception as e:
            logger.error(f"HuggingFace 트렌딩 스페이스 조회 실패: {e}")
            return []

        items = []
        for space in spaces:
            space_id = space.id or ""
            item = self._to_news_item(
                title=f"[Space] {space_id}",
                url=f"https://huggingface.co/spaces/{space_id}",
                summary=getattr(space, "sdk", "") or "",
                score=float(getattr(space, "likes", 0) or 0),
                tags=[],
                language="en",
                extra={
                    "type": "space",
                    "space_id": space_id,
                    "sdk": getattr(space, "sdk", ""),
                    "likes": getattr(space, "likes", 0),
                },
            )
            items.append(item)
        return items
