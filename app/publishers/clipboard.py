"""클립보드 복사 기능."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def copy_to_clipboard(text: str) -> bool:
    """텍스트를 클립보드에 복사한다."""
    try:
        import pyperclip

        pyperclip.copy(text)
        logger.info(f"클립보드 복사 완료: {len(text)}자")
        return True
    except ImportError:
        logger.warning("pyperclip 미설치 — pip install pyperclip")
        return False
    except Exception as e:
        logger.error(f"클립보드 복사 실패: {e}")
        return False


def copy_html_to_clipboard(html: str) -> bool:
    """HTML을 클립보드에 복사한다."""
    return copy_to_clipboard(html)


def copy_hashtags_to_clipboard(hashtags: list[str]) -> bool:
    """해시태그를 클립보드에 복사한다."""
    return copy_to_clipboard(" ".join(hashtags))
