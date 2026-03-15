"""CLI 뉴스 수집 스크립트.

Usage:
    # 전체 소스에서 7일간 수집 (콘솔 출력만)
    python scripts/collect_news.py

    # 특정 소스만 수집
    python scripts/collect_news.py --source hackernews --source geeknews

    # 기간 변경
    python scripts/collect_news.py --days 3

    # JSON 파일로 저장 (GitHub Actions 용)
    python scripts/collect_news.py --days 1 --save

    # 상세 로그
    python scripts/collect_news.py --verbose
"""

import argparse
import asyncio
import json
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml

from app.collectors import COLLECTOR_REGISTRY, get_collector
from app.db.models import NewsItem

KST = timezone(timedelta(hours=9))


async def collect_from_source(source_key: str, days: int) -> list[NewsItem]:
    """단일 소스에서 수집한다."""
    collector = get_collector(source_key)
    try:
        items = await collector.collect(days=days)
        return items
    except Exception as e:
        logging.error(f"[{source_key}] 수집 실패: {e}")
        return []
    finally:
        await collector.close()


async def collect_all(sources: list[str], days: int) -> dict[str, list[NewsItem]]:
    """여러 소스에서 병렬 수집한다."""
    tasks = {src: collect_from_source(src, days) for src in sources}
    results = {}
    for src, task in tasks.items():
        results[src] = await task
    return results


def get_enabled_sources() -> list[str]:
    """sources.yaml에서 활성화된 소스 목록을 반환한다."""
    config_path = Path(__file__).parent.parent / "config" / "sources.yaml"
    with open(config_path, encoding="utf-8") as f:
        config = yaml.safe_load(f)

    enabled = []
    for key, src in config.get("sources", {}).items():
        if src.get("enabled", True) and key in COLLECTOR_REGISTRY:
            enabled.append(key)
    return enabled


def save_results(results: dict[str, list[NewsItem]], date_str: str):
    """수집 결과를 날짜별 JSON 파일로 저장한다.

    파일 구조:
        data/collected/2026/03/2026-03-15.json

    기존 파일이 있으면 중복 URL을 제거한 뒤 병합한다.
    """
    project_root = Path(__file__).parent.parent
    # 날짜에서 연/월 추출
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    save_dir = project_root / "data" / "collected" / f"{dt.year}" / f"{dt.month:02d}"
    save_dir.mkdir(parents=True, exist_ok=True)

    save_path = save_dir / f"{date_str}.json"

    # 기존 데이터 로드 (있으면)
    existing_items = []
    existing_urls = set()
    if save_path.exists():
        with open(save_path, encoding="utf-8") as f:
            existing_data = json.load(f)
            existing_items = existing_data.get("items", [])
            existing_urls = {item["url"] for item in existing_items if item.get("url")}

    # 새 데이터 변환 (중복 URL 제거)
    new_items = []
    for src, items in results.items():
        for item in items:
            if item.url and item.url in existing_urls:
                continue
            existing_urls.add(item.url)
            new_items.append({
                "source": item.source,
                "title": item.title,
                "url": item.url,
                "summary": item.summary,
                "category": item.category,
                "score": item.score,
                "published_at": item.published_at.isoformat(),
                "collected_at": item.collected_at.isoformat(),
                "tags": item.tags,
                "language": item.language,
                "extra": item.extra,
            })

    all_items = existing_items + new_items

    # 저장
    output = {
        "date": date_str,
        "collected_at": datetime.now(KST).isoformat(),
        "total_count": len(all_items),
        "new_count": len(new_items),
        "sources": {src: len(items) for src, items in results.items()},
        "items": all_items,
    }

    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n저장 완료: {save_path}")
    print(f"  신규: {len(new_items)}건, 기존: {len(existing_items)}건, 합계: {len(all_items)}건")
    return save_path


def main():
    parser = argparse.ArgumentParser(description="IT/AI 뉴스 수집기")
    parser.add_argument(
        "--source",
        action="append",
        help=f"수집할 소스 (복수 가능). 선택지: {list(COLLECTOR_REGISTRY.keys())}",
    )
    parser.add_argument("--days", type=int, default=7, help="수집 기간 (일, 기본: 7)")
    parser.add_argument("--save", action="store_true", help="수집 결과를 JSON 파일로 저장")
    parser.add_argument("--verbose", "-v", action="store_true", help="상세 로그 출력")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    sources = args.source or get_enabled_sources()
    invalid = [s for s in sources if s not in COLLECTOR_REGISTRY]
    if invalid:
        print(f"알 수 없는 소스: {invalid}")
        print(f"사용 가능한 소스: {list(COLLECTOR_REGISTRY.keys())}")
        sys.exit(1)

    print(f"수집 시작: {sources} (최근 {args.days}일)")
    print("-" * 60)

    results = asyncio.run(collect_all(sources, args.days))

    total = 0
    print(f"\n{'소스':<20} {'수집 건수':>10}")
    print("=" * 35)
    for src, items in results.items():
        count = len(items)
        total += count
        print(f"{src:<20} {count:>10}건")

        if args.verbose and items:
            for item in items[:3]:
                print(f"  - {item.title[:60]}...")
            if len(items) > 3:
                print(f"  ... 외 {len(items) - 3}건")

    print("=" * 35)
    print(f"{'합계':<20} {total:>10}건")

    # --save 옵션: JSON 파일로 저장
    if args.save:
        today = datetime.now(KST).strftime("%Y-%m-%d")
        save_results(results, today)


if __name__ == "__main__":
    main()
