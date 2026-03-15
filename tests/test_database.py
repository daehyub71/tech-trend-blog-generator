"""SQLite DB 및 벡터 검색 테스트."""

from __future__ import annotations

import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.db.database import (
    get_all_news,
    get_news_by_date_range,
    get_news_by_source,
    get_news_stats,
    init_db,
    save_blog_post,
    get_blog_posts,
    save_news_items,
)
from app.db.models import BlogPost, NewsItem

KST = timezone(timedelta(hours=9))


@pytest.fixture
def tmp_db():
    """임시 DB 파일을 생성한다."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        init_db(db_path)
        yield db_path


def _make_item(source="test", title="Test", url="https://example.com", **kwargs) -> NewsItem:
    defaults = {
        "source": source,
        "title": title,
        "url": url,
        "summary": "summary",
        "score": 10.0,
        "published_at": datetime.now(KST),
        "collected_at": datetime.now(KST),
        "language": "en",
    }
    defaults.update(kwargs)
    return NewsItem(**defaults)


# ── init_db ──


def test_init_db(tmp_db):
    """DB 초기화 성공."""
    import sqlite3

    conn = sqlite3.connect(str(tmp_db))
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    table_names = {t[0] for t in tables}
    assert "news_items" in table_names
    assert "blog_posts" in table_names
    assert "trend_reports" in table_names
    conn.close()


# ── save / get news ──


def test_save_and_get_news(tmp_db):
    items = [
        _make_item(source="hackernews", title="HN1", url="https://hn.com/1"),
        _make_item(source="hackernews", title="HN2", url="https://hn.com/2"),
        _make_item(source="geeknews", title="GN1", url="https://gn.com/1"),
    ]
    saved = save_news_items(items, tmp_db)
    assert saved >= 2  # 최소 2건 이상 저장

    all_items = get_all_news(limit=100, db_path=tmp_db)
    assert len(all_items) == 3


def test_save_duplicate_url_skipped(tmp_db):
    item1 = _make_item(title="Original", url="https://dup.com/1")
    item2 = _make_item(title="Duplicate", url="https://dup.com/1")
    save_news_items([item1], tmp_db)
    save_news_items([item2], tmp_db)

    all_items = get_all_news(limit=100, db_path=tmp_db)
    assert len(all_items) == 1
    assert all_items[0].title == "Original"


def test_get_news_by_source(tmp_db):
    items = [
        _make_item(source="hackernews", title="HN", url="https://hn.com/1"),
        _make_item(source="techcrunch", title="TC", url="https://tc.com/1"),
    ]
    save_news_items(items, tmp_db)

    hn = get_news_by_source("hackernews", db_path=tmp_db)
    assert len(hn) == 1
    assert hn[0].source == "hackernews"


def test_get_news_by_date_range(tmp_db):
    now = datetime.now(KST)
    items = [
        _make_item(title="Today", url="https://a.com/1", published_at=now),
        _make_item(
            title="Old",
            url="https://a.com/2",
            published_at=now - timedelta(days=10),
        ),
    ]
    save_news_items(items, tmp_db)

    start = (now - timedelta(days=3)).strftime("%Y-%m-%d")
    end = now.strftime("%Y-%m-%d")
    recent = get_news_by_date_range(start, end, db_path=tmp_db)
    assert len(recent) == 1
    assert recent[0].title == "Today"


def test_get_news_stats(tmp_db):
    items = [
        _make_item(source="hn", title="A", url="https://a.com/1", language="en"),
        _make_item(source="hn", title="B", url="https://a.com/2", language="en"),
        _make_item(source="gn", title="C", url="https://a.com/3", language="ko"),
    ]
    save_news_items(items, tmp_db)

    stats = get_news_stats(tmp_db)
    assert stats["total"] == 3
    assert stats["by_source"]["hn"] == 2
    assert stats["by_language"]["ko"] == 1


# ── BlogPost CRUD ──


def test_save_and_get_blog_post(tmp_db):
    post = BlogPost(
        title="[AI 주간 동향] 테스트",
        content_markdown="# 테스트\n본문입니다.",
        content_html="<h1>테스트</h1><p>본문입니다.</p>",
        hashtags=["#AI", "#테스트"],
        date_range_start="2026-03-08",
        date_range_end="2026-03-15",
    )
    post_id = save_blog_post(post, tmp_db)
    assert post_id > 0

    posts = get_blog_posts(limit=10, db_path=tmp_db)
    assert len(posts) == 1
    assert posts[0].title == "[AI 주간 동향] 테스트"
    assert "#AI" in posts[0].hashtags


# ── VectorStore 테스트 (FAISS, 임베딩 불필요) ──


def test_vector_store_build_and_search():
    import numpy as np
    from app.core.services.rag_service import VectorStore

    store = VectorStore()

    # 가짜 임베딩 (dim=4)
    embeddings = [
        [1.0, 0.0, 0.0, 0.0],
        [0.9, 0.1, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.9, 0.1],
    ]
    metadata = [
        {"title": "AI News 1", "source": "hn"},
        {"title": "AI News 2", "source": "hn"},
        {"title": "Cloud News 1", "source": "tc"},
        {"title": "Cloud News 2", "source": "tc"},
    ]

    store.build_index(embeddings, metadata)
    assert store.index.ntotal == 4

    # 유사 검색
    results = store.search([1.0, 0.0, 0.0, 0.0], top_k=2)
    assert len(results) == 2
    assert results[0]["metadata"]["title"] in ("AI News 1", "AI News 2")


def test_vector_store_find_duplicates():
    from app.core.services.rag_service import VectorStore

    store = VectorStore()

    # 거의 동일한 벡터 2개 + 다른 벡터 1개
    embeddings = [
        [1.0, 0.0, 0.0],
        [0.99, 0.01, 0.0],
        [0.0, 0.0, 1.0],
    ]
    metadata = [
        {"title": "Dup A"},
        {"title": "Dup B"},
        {"title": "Different"},
    ]

    store.build_index(embeddings, metadata)
    dups = store.find_duplicates(threshold=0.9)
    assert len(dups) >= 1
    # 첫 번째 쌍이 0,1 이어야 함
    assert dups[0][0] == 0 and dups[0][1] == 1


def test_vector_store_save_and_load():
    import tempfile
    from app.core.services.rag_service import VectorStore

    with tempfile.TemporaryDirectory() as tmpdir:
        db_dir = Path(tmpdir)

        # 빌드 & 저장
        store = VectorStore(db_dir=db_dir)
        store.build_index(
            [[1.0, 0.0], [0.0, 1.0]],
            [{"title": "A"}, {"title": "B"}],
        )
        store.save()

        # 새 인스턴스에서 로드
        store2 = VectorStore(db_dir=db_dir)
        loaded = store2.load()
        assert loaded is True
        assert store2.index.ntotal == 2
        assert len(store2.metadata) == 2

        # 검색
        results = store2.search([1.0, 0.0], top_k=1)
        assert results[0]["metadata"]["title"] == "A"
