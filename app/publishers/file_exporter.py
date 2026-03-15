"""블로그 글 파일 내보내기.

마크다운(.md)과 HTML(.html) 파일로 저장하여 수동 검토 후 네이버 블로그에 붙여넣기.

출력 디렉토리: data/blog_output/YYYY-MM-DD_제목/
  - blog.md      (마크다운 원본)
  - blog.html    (네이버 블로그 붙여넣기용 HTML)
  - metadata.json (해시태그, SEO 메타데이터 등)
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

KST = timezone(timedelta(hours=9))
DEFAULT_OUTPUT_DIR = Path(__file__).parent.parent.parent / "data" / "blog_output"


def _sanitize_dirname(title: str) -> str:
    """제목을 디렉토리명으로 사용 가능하게 정리한다."""
    # 특수문자 제거, 공백을 _로
    name = re.sub(r"[^\w가-힣\s-]", "", title)
    name = re.sub(r"\s+", "_", name.strip())
    return name[:60]


def export_blog(
    title: str,
    markdown: str,
    html: str = "",
    hashtags: list[str] = None,
    seo_metadata: dict = None,
    date_range_start: str = "",
    date_range_end: str = "",
    output_dir: Path | None = None,
) -> Path:
    """블로그 글을 파일로 내보낸다.

    Returns:
        저장된 디렉토리 경로.
    """
    base_dir = output_dir or DEFAULT_OUTPUT_DIR
    now = datetime.now(KST)
    date_prefix = now.strftime("%Y-%m-%d")
    dir_name = f"{date_prefix}_{_sanitize_dirname(title)}"
    blog_dir = base_dir / dir_name
    blog_dir.mkdir(parents=True, exist_ok=True)

    # 1. 마크다운 저장
    md_path = blog_dir / "blog.md"
    md_path.write_text(markdown, encoding="utf-8")
    logger.info(f"마크다운 저장: {md_path}")

    # 2. HTML 저장 (네이버 붙여넣기용)
    if html:
        html_path = blog_dir / "blog.html"
        # 전체 HTML 문서로 감싸기 (브라우저 미리보기용)
        full_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
  body {{ font-family: 'Malgun Gothic', sans-serif; max-width: 800px; margin: 40px auto; padding: 0 20px; line-height: 1.8; }}
  strong {{ font-weight: bold; }}
  div {{ margin: 2px 0; }}
</style>
</head>
<body>
{html}
</body>
</html>"""
        html_path.write_text(full_html, encoding="utf-8")
        logger.info(f"HTML 저장: {html_path}")

        # 네이버 붙여넣기 전용 (body 내용만)
        naver_path = blog_dir / "naver_paste.html"
        naver_path.write_text(html, encoding="utf-8")
        logger.info(f"네이버 붙여넣기용 HTML 저장: {naver_path}")

    # 3. 메타데이터 저장
    metadata = {
        "title": title,
        "date_range_start": date_range_start,
        "date_range_end": date_range_end,
        "generated_at": now.isoformat(),
        "hashtags": hashtags or [],
        "seo_metadata": seo_metadata or {},
        "files": {
            "markdown": "blog.md",
            "html": "blog.html",
            "naver_paste": "naver_paste.html",
        },
    }
    meta_path = blog_dir / "metadata.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    logger.info(f"메타데이터 저장: {meta_path}")

    # 4. 해시태그 텍스트 파일 (복사 편의용)
    if hashtags:
        tags_path = blog_dir / "hashtags.txt"
        tags_path.write_text(" ".join(hashtags), encoding="utf-8")

    logger.info(f"블로그 내보내기 완료: {blog_dir}")
    return blog_dir


def list_exported_blogs(output_dir: Path | None = None) -> list[dict]:
    """내보낸 블로그 목록을 반환한다."""
    base_dir = output_dir or DEFAULT_OUTPUT_DIR
    if not base_dir.exists():
        return []

    blogs = []
    for meta_file in sorted(base_dir.glob("*/metadata.json"), reverse=True):
        try:
            with open(meta_file, encoding="utf-8") as f:
                meta = json.load(f)
            meta["dir"] = str(meta_file.parent)
            blogs.append(meta)
        except Exception:
            continue

    return blogs
