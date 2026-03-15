"""SQLite 데이터베이스 관리."""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.db.models import BlogPost, NewsItem, TrendReport

logger = logging.getLogger(__name__)

KST = timezone(timedelta(hours=9))

DEFAULT_DB_PATH = Path(__file__).parent.parent.parent / "data" / "database" / "news.db"


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """SQLite 연결을 반환한다."""
    path = db_path or DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(db_path: Path | None = None):
    """테이블을 생성한다."""
    conn = get_connection(db_path)
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS news_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                url TEXT DEFAULT '',
                summary TEXT DEFAULT '',
                category TEXT DEFAULT '',
                score REAL DEFAULT 0.0,
                published_at TEXT NOT NULL,
                collected_at TEXT NOT NULL,
                tags TEXT DEFAULT '[]',
                language TEXT DEFAULT 'en',
                extra TEXT DEFAULT '{}',
                UNIQUE(source, url)
            );

            CREATE INDEX IF NOT EXISTS idx_news_source ON news_items(source);
            CREATE INDEX IF NOT EXISTS idx_news_published ON news_items(published_at);
            CREATE INDEX IF NOT EXISTS idx_news_category ON news_items(category);

            CREATE TABLE IF NOT EXISTS blog_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content_markdown TEXT NOT NULL,
                content_html TEXT DEFAULT '',
                hashtags TEXT DEFAULT '[]',
                date_range_start TEXT DEFAULT '',
                date_range_end TEXT DEFAULT '',
                generated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS trend_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date_range_start TEXT NOT NULL,
                date_range_end TEXT NOT NULL,
                top_topics TEXT DEFAULT '[]',
                keyword_frequencies TEXT DEFAULT '{}',
                category_distribution TEXT DEFAULT '{}',
                generated_at TEXT NOT NULL
            );
        """)
        conn.commit()
        logger.info("데이터베이스 초기화 완료")
    finally:
        conn.close()


# ── NewsItem CRUD ──


def save_news_items(items: list[NewsItem], db_path: Path | None = None) -> int:
    """뉴스 아이템을 벌크 저장한다. 중복 URL은 스킵. 저장된 건수를 반환."""
    conn = get_connection(db_path)
    saved = 0
    try:
        for item in items:
            try:
                conn.execute(
                    """INSERT OR IGNORE INTO news_items
                       (source, title, url, summary, category, score,
                        published_at, collected_at, tags, language, extra)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        item.source,
                        item.title,
                        item.url,
                        item.summary,
                        item.category,
                        item.score,
                        item.published_at.isoformat(),
                        item.collected_at.isoformat(),
                        json.dumps(item.tags, ensure_ascii=False),
                        item.language,
                        json.dumps(item.extra, ensure_ascii=False),
                    ),
                )
                if conn.total_changes:
                    saved += 1
            except sqlite3.IntegrityError:
                continue
        conn.commit()
        logger.info(f"뉴스 {saved}/{len(items)}건 저장 완료")
    finally:
        conn.close()
    return saved


def _row_to_news_item(row: sqlite3.Row) -> NewsItem:
    """DB Row를 NewsItem으로 변환한다."""
    return NewsItem(
        source=row["source"],
        title=row["title"],
        url=row["url"],
        summary=row["summary"],
        category=row["category"],
        score=row["score"],
        published_at=datetime.fromisoformat(row["published_at"]),
        collected_at=datetime.fromisoformat(row["collected_at"]),
        tags=json.loads(row["tags"]),
        language=row["language"],
        extra=json.loads(row["extra"]),
    )


def get_news_by_date_range(
    start: str, end: str, db_path: Path | None = None
) -> list[NewsItem]:
    """기간별 뉴스를 조회한다. start/end는 'YYYY-MM-DD' 형식."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """SELECT * FROM news_items
               WHERE published_at >= ? AND published_at < ?
               ORDER BY score DESC, published_at DESC""",
            (f"{start}T00:00:00", f"{end}T23:59:59"),
        ).fetchall()
        return [_row_to_news_item(r) for r in rows]
    finally:
        conn.close()


def get_news_by_category(
    category: str, limit: int = 50, db_path: Path | None = None
) -> list[NewsItem]:
    """카테고리별 뉴스를 조회한다."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """SELECT * FROM news_items
               WHERE category = ?
               ORDER BY score DESC, published_at DESC
               LIMIT ?""",
            (category, limit),
        ).fetchall()
        return [_row_to_news_item(r) for r in rows]
    finally:
        conn.close()


def get_news_by_source(
    source: str, limit: int = 50, db_path: Path | None = None
) -> list[NewsItem]:
    """소스별 뉴스를 조회한다."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """SELECT * FROM news_items
               WHERE source = ?
               ORDER BY score DESC, published_at DESC
               LIMIT ?""",
            (source, limit),
        ).fetchall()
        return [_row_to_news_item(r) for r in rows]
    finally:
        conn.close()


def get_all_news(limit: int = 200, db_path: Path | None = None) -> list[NewsItem]:
    """전체 뉴스를 조회한다."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """SELECT * FROM news_items
               ORDER BY published_at DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
        return [_row_to_news_item(r) for r in rows]
    finally:
        conn.close()


def get_news_stats(db_path: Path | None = None) -> dict:
    """뉴스 통계를 반환한다."""
    conn = get_connection(db_path)
    try:
        total = conn.execute("SELECT COUNT(*) FROM news_items").fetchone()[0]
        by_source = dict(
            conn.execute(
                "SELECT source, COUNT(*) FROM news_items GROUP BY source"
            ).fetchall()
        )
        by_category = dict(
            conn.execute(
                "SELECT category, COUNT(*) FROM news_items GROUP BY category"
            ).fetchall()
        )
        by_language = dict(
            conn.execute(
                "SELECT language, COUNT(*) FROM news_items GROUP BY language"
            ).fetchall()
        )
        return {
            "total": total,
            "by_source": by_source,
            "by_category": by_category,
            "by_language": by_language,
        }
    finally:
        conn.close()


# ── BlogPost CRUD ──


def save_blog_post(post: BlogPost, db_path: Path | None = None) -> int:
    """블로그 글을 저장하고 ID를 반환한다."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            """INSERT INTO blog_posts
               (title, content_markdown, content_html, hashtags,
                date_range_start, date_range_end, generated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                post.title,
                post.content_markdown,
                post.content_html,
                json.dumps(post.hashtags, ensure_ascii=False),
                post.date_range_start,
                post.date_range_end,
                post.generated_at.isoformat(),
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_blog_posts(limit: int = 10, db_path: Path | None = None) -> list[BlogPost]:
    """블로그 글 목록을 조회한다."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM blog_posts ORDER BY generated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            BlogPost(
                title=r["title"],
                content_markdown=r["content_markdown"],
                content_html=r["content_html"],
                hashtags=json.loads(r["hashtags"]),
                date_range_start=r["date_range_start"],
                date_range_end=r["date_range_end"],
                generated_at=datetime.fromisoformat(r["generated_at"]),
            )
            for r in rows
        ]
    finally:
        conn.close()
