"""임베딩 서비스 듀얼 백엔드 테스트."""

from __future__ import annotations

import os
from unittest.mock import patch, MagicMock

import pytest


# ── 백엔드 선택 ──


def test_get_backend_default():
    from app.core.services.embedding_service import _get_backend

    with patch.dict(os.environ, {"EMBEDDING_BACKEND": "ollama"}):
        # 모듈 변수를 직접 패치
        with patch("app.core.services.embedding_service.EMBEDDING_BACKEND", "ollama"):
            assert _get_backend() == "ollama"


def test_get_backend_huggingface():
    from app.core.services.embedding_service import _get_backend

    with patch("app.core.services.embedding_service.EMBEDDING_BACKEND", "huggingface"):
        assert _get_backend() == "huggingface"


def test_get_backend_unknown_falls_back():
    from app.core.services.embedding_service import _get_backend

    with patch("app.core.services.embedding_service.EMBEDDING_BACKEND", "invalid"):
        assert _get_backend() == "ollama"


# ── HuggingFace 백엔드 (mock) ──


def test_hf_embed_sync_flat_response():
    """HF API가 [[float, ...], ...] 형태로 응답하는 경우."""
    from app.core.services.embedding_service import _hf_embed_sync

    mock_response = MagicMock()
    mock_response.json.return_value = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
    mock_response.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    mock_client.post.return_value = mock_response

    with patch("httpx.Client", return_value=mock_client):
        result = _hf_embed_sync(["hello", "world"])

    assert len(result) == 2
    assert result[0] == [0.1, 0.2, 0.3]


def test_hf_embed_sync_token_level_response():
    """HF API가 토큰별 벡터 [[[float, ...], ...], ...] 형태로 응답하는 경우 → mean pooling."""
    from app.core.services.embedding_service import _hf_embed_sync

    # 2 texts, each with 3 tokens, dim=2
    mock_response = MagicMock()
    mock_response.json.return_value = [
        [[1.0, 0.0], [0.0, 1.0], [0.0, 0.0]],  # mean → [0.333, 0.333]
        [[2.0, 2.0], [0.0, 0.0]],  # mean → [1.0, 1.0]
    ]
    mock_response.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    mock_client.post.return_value = mock_response

    with patch("httpx.Client", return_value=mock_client):
        result = _hf_embed_sync(["text1", "text2"])

    assert len(result) == 2
    # 첫 번째: mean of [1,0], [0,1], [0,0] = [0.333, 0.333]
    assert abs(result[0][0] - 1 / 3) < 0.01
    # 두 번째: mean of [2,2], [0,0] = [1.0, 1.0]
    assert abs(result[1][0] - 1.0) < 0.01


# ── 통합 인터페이스 (sync) ──


def test_embed_batch_sync_uses_ollama_by_default():
    from app.core.services import embedding_service

    with patch.object(embedding_service, "EMBEDDING_BACKEND", "ollama"):
        with patch.object(embedding_service, "_ollama_embed_sync", return_value=[[0.1, 0.2]]) as mock:
            result = embedding_service.embed_batch_sync(["test"])
            mock.assert_called_once_with(["test"])
            assert result == [[0.1, 0.2]]


def test_embed_batch_sync_uses_hf_when_configured():
    from app.core.services import embedding_service

    with patch.object(embedding_service, "EMBEDDING_BACKEND", "huggingface"):
        with patch.object(embedding_service, "_hf_embed_sync", return_value=[[0.3, 0.4]]) as mock:
            result = embedding_service.embed_batch_sync(["test"])
            mock.assert_called_once_with(["test"])
            assert result == [[0.3, 0.4]]


def test_embed_text_sync_returns_single_vector():
    from app.core.services import embedding_service

    with patch.object(embedding_service, "EMBEDDING_BACKEND", "ollama"):
        with patch.object(embedding_service, "_ollama_embed_sync", return_value=[[0.5, 0.6]]):
            result = embedding_service.embed_text_sync("hello")
            assert result == [0.5, 0.6]
