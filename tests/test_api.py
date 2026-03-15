"""FastAPI API 테스트."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with patch("app.main.start_scheduler"):
        from app.main import app

        return TestClient(app)


def test_health_check(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["version"] == "1.0.0"


def test_list_blogs_empty(client):
    with patch("app.api.routes.list_exported_blogs", return_value=[]):
        response = client.get("/api/blogs")
    assert response.status_code == 200
    assert response.json() == []


def test_collect_news(client):
    mock_result = {
        "raw_news": [
            {"source": "hackernews", "title": "Test"},
            {"source": "hackernews", "title": "Test2"},
            {"source": "techcrunch", "title": "Test3"},
        ],
        "errors": [],
    }

    with patch("app.core.agents.news_collector.news_collector_node", new_callable=AsyncMock, return_value=mock_result):
        response = client.post("/api/collect", json={
            "date_range_start": "2026-03-08",
            "date_range_end": "2026-03-15",
        })

    assert response.status_code == 200
    data = response.json()
    assert data["news_count"] == 3


def test_generate_blog(client):
    mock_result = {
        "blog_title": "[AI 주간 동향] 테스트",
        "blog_draft": "# 테스트 블로그",
        "blog_html": "<div>HTML</div>",
        "hashtags": ["#AI"],
        "seo_metadata": {"export_dir": "/tmp/test"},
        "errors": [],
    }

    with patch("app.core.workflow.graph.run_workflow", new_callable=AsyncMock, return_value=mock_result):
        response = client.post("/api/generate", json={
            "date_range_start": "2026-03-08",
            "date_range_end": "2026-03-15",
        })

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "[AI 주간 동향] 테스트"
    assert len(data["hashtags"]) > 0
