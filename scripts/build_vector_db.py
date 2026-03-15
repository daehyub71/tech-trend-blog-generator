"""벡터DB 빌드 스크립트.

수집된 뉴스를 SQLite에서 읽어 임베딩 후 FAISS 인덱스를 생성한다.

Usage:
    # Ollama 실행 필요 (ollama serve)
    python scripts/build_vector_db.py

    # 특정 기간만 빌드
    python scripts/build_vector_db.py --start 2026-03-08 --end 2026-03-15

    # JSON 파일에서 직접 빌드 (DB 없이)
    python scripts/build_vector_db.py --from-json data/collected/2026/03/2026-03-15.json
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.services.embedding_service import embed_batch_sync
from app.core.services.rag_service import VectorStore
from app.db.database import get_all_news, get_news_by_date_range, init_db, save_news_items
from app.db.models import NewsItem

KST = timezone(timedelta(hours=9))
logger = logging.getLogger(__name__)


def load_news_from_json(json_path: str) -> list[NewsItem]:
    """JSON 파일에서 뉴스 아이템을 로드한다."""
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    items = []
    for raw in data.get("items", []):
        item = NewsItem(
            source=raw["source"],
            title=raw["title"],
            url=raw.get("url", ""),
            summary=raw.get("summary", ""),
            category=raw.get("category", ""),
            score=raw.get("score", 0.0),
            published_at=datetime.fromisoformat(raw["published_at"]),
            collected_at=datetime.fromisoformat(raw["collected_at"]),
            tags=raw.get("tags", []),
            language=raw.get("language", "en"),
            extra=raw.get("extra", {}),
        )
        items.append(item)
    return items


def build(items: list[NewsItem], batch_size: int = 32):
    """뉴스 아이템으로 벡터DB를 빌드한다."""
    if not items:
        print("빌드할 뉴스가 없습니다.")
        return

    print(f"임베딩 시작: {len(items)}건 (batch_size={batch_size})")

    # 임베딩할 텍스트 생성 (제목 + 요약)
    texts = []
    metadata_list = []
    for item in items:
        text = item.title
        if item.summary:
            text += f" | {item.summary[:200]}"
        texts.append(text)
        metadata_list.append({
            "source": item.source,
            "title": item.title,
            "url": item.url,
            "summary": item.summary[:300],
            "category": item.category,
            "score": item.score,
            "language": item.language,
            "published_at": item.published_at.isoformat(),
            "tags": item.tags[:5],
        })

    # 배치 임베딩
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        print(f"  임베딩 중... [{i + 1}~{min(i + batch_size, len(texts))}/{len(texts)}]")
        embeddings = embed_batch_sync(batch)
        all_embeddings.extend(embeddings)

    # FAISS 인덱스 빌드 및 저장
    store = VectorStore()
    store.build_index(all_embeddings, metadata_list)
    store.save()

    # 중복 탐지
    duplicates = store.find_duplicates(threshold=0.85)
    if duplicates:
        print(f"\n유사/중복 기사 {len(duplicates)}쌍 발견:")
        for a, b, sim in duplicates[:10]:
            print(f"  [{sim:.3f}] {metadata_list[a]['title'][:40]}")
            print(f"        ↔ {metadata_list[b]['title'][:40]}")
        if len(duplicates) > 10:
            print(f"  ... 외 {len(duplicates) - 10}쌍")

    print(f"\n벡터DB 빌드 완료: {store.index.ntotal}개 벡터")


def main():
    parser = argparse.ArgumentParser(description="벡터DB 빌드")
    parser.add_argument("--start", help="시작 날짜 (YYYY-MM-DD)")
    parser.add_argument("--end", help="종료 날짜 (YYYY-MM-DD)")
    parser.add_argument("--from-json", help="JSON 파일에서 직접 로드")
    parser.add_argument("--batch-size", type=int, default=32, help="임베딩 배치 크기")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    if args.from_json:
        print(f"JSON 파일에서 로드: {args.from_json}")
        items = load_news_from_json(args.from_json)
        # DB에도 저장
        init_db()
        saved = save_news_items(items)
        print(f"  DB 저장: {saved}건 (중복 제외)")
    elif args.start and args.end:
        print(f"DB에서 로드: {args.start} ~ {args.end}")
        items = get_news_by_date_range(args.start, args.end)
    else:
        print("DB에서 전체 로드")
        init_db()
        items = get_all_news(limit=1000)

    print(f"로드 완료: {len(items)}건")
    build(items, batch_size=args.batch_size)


if __name__ == "__main__":
    main()
