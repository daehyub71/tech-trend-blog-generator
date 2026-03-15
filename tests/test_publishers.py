"""파일 내보내기 및 클립보드 테스트."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from app.publishers.clipboard import (
    copy_hashtags_to_clipboard,
    copy_html_to_clipboard,
    copy_to_clipboard,
)
from app.publishers.file_exporter import (
    _sanitize_dirname,
    export_blog,
    list_exported_blogs,
)


# ── file_exporter 테스트 ──


def test_sanitize_dirname():
    assert _sanitize_dirname("GPT-5 발표!") == "GPT-5_발표"
    assert _sanitize_dirname("   공백 많은   제목   ") == "공백_많은_제목"
    assert len(_sanitize_dirname("a" * 100)) <= 60


def test_export_blog_creates_files(tmp_path):
    result = export_blog(
        title="테스트 블로그",
        markdown="# 테스트\n\n본문입니다.",
        html="<div>HTML 내용</div>",
        hashtags=["#AI", "#테스트"],
        seo_metadata={"keywords": ["AI"]},
        date_range_start="2026-03-08",
        date_range_end="2026-03-15",
        output_dir=tmp_path,
    )

    assert result.exists()
    assert (result / "blog.md").exists()
    assert (result / "blog.html").exists()
    assert (result / "naver_paste.html").exists()
    assert (result / "metadata.json").exists()
    assert (result / "hashtags.txt").exists()

    # 마크다운 내용 확인
    md_content = (result / "blog.md").read_text(encoding="utf-8")
    assert "# 테스트" in md_content

    # HTML 파일은 전체 문서
    html_content = (result / "blog.html").read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in html_content
    assert "<div>HTML 내용</div>" in html_content

    # 네이버 붙여넣기용은 body만
    naver_content = (result / "naver_paste.html").read_text(encoding="utf-8")
    assert naver_content == "<div>HTML 내용</div>"

    # 메타데이터 확인
    with open(result / "metadata.json", encoding="utf-8") as f:
        meta = json.load(f)
    assert meta["title"] == "테스트 블로그"
    assert "#AI" in meta["hashtags"]

    # 해시태그 파일 확인
    tags_text = (result / "hashtags.txt").read_text(encoding="utf-8")
    assert "#AI" in tags_text


def test_export_blog_without_html(tmp_path):
    result = export_blog(
        title="마크다운만",
        markdown="# 제목\n\n본문",
        output_dir=tmp_path,
    )

    assert (result / "blog.md").exists()
    assert not (result / "blog.html").exists()
    assert not (result / "naver_paste.html").exists()


def test_list_exported_blogs(tmp_path):
    # 빈 디렉토리
    assert list_exported_blogs(tmp_path) == []

    # 블로그 내보내기
    export_blog(
        title="목록 테스트",
        markdown="내용",
        output_dir=tmp_path,
    )

    blogs = list_exported_blogs(tmp_path)
    assert len(blogs) == 1
    assert blogs[0]["title"] == "목록 테스트"


def test_list_exported_blogs_nonexistent():
    assert list_exported_blogs(Path("/nonexistent/path")) == []


# ── clipboard 테스트 ──


def test_copy_to_clipboard_success():
    import sys
    from unittest.mock import MagicMock

    mock_pyperclip = MagicMock()
    with patch.dict(sys.modules, {"pyperclip": mock_pyperclip}):
        result = copy_to_clipboard("테스트 텍스트")
        assert result is True
        mock_pyperclip.copy.assert_called_once_with("테스트 텍스트")


def test_copy_to_clipboard_no_pyperclip():
    import builtins
    import sys

    # pyperclip 모듈을 sys.modules에서 제거하고 import 실패 유도
    original_import = builtins.__import__
    sys.modules.pop("pyperclip", None)

    def mock_import(name, *args, **kwargs):
        if name == "pyperclip":
            raise ImportError("pyperclip not installed")
        return original_import(name, *args, **kwargs)

    with patch.object(builtins, "__import__", side_effect=mock_import):
        result = copy_to_clipboard("텍스트")
        assert result is False


def test_copy_html_to_clipboard():
    import sys
    from unittest.mock import MagicMock

    mock_pyperclip = MagicMock()
    with patch.dict(sys.modules, {"pyperclip": mock_pyperclip}):
        assert copy_html_to_clipboard("<div>HTML</div>") is True


def test_copy_hashtags_to_clipboard():
    import sys
    from unittest.mock import MagicMock

    mock_pyperclip = MagicMock()
    with patch.dict(sys.modules, {"pyperclip": mock_pyperclip}):
        result = copy_hashtags_to_clipboard(["#AI", "#테스트"])
        assert result is True
        mock_pyperclip.copy.assert_called_once_with("#AI #테스트")
