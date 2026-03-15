"""임베딩 서비스 (Ollama / HuggingFace 듀얼 백엔드).

로컬 개발: Ollama bge-m3 (기본)
GitHub Actions: HuggingFace Inference API (EMBEDDING_BACKEND=huggingface)
"""

from __future__ import annotations

import logging
import os

import httpx

logger = logging.getLogger(__name__)

# ── 백엔드 설정 ──
EMBEDDING_BACKEND = os.getenv("EMBEDDING_BACKEND", "ollama")  # ollama | huggingface

# Ollama 설정
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "bge-m3")

# HuggingFace 설정
HF_API_TOKEN = os.getenv("HF_API_TOKEN", "")
HF_EMBED_MODEL = os.getenv("HF_EMBED_MODEL", "BAAI/bge-m3")
HF_API_URL = "https://api-inference.huggingface.co/pipeline/feature-extraction"


# ── Ollama 백엔드 ──


def _ollama_embed_sync(texts: list[str]) -> list[list[float]]:
    with httpx.Client(timeout=120) as client:
        resp = client.post(
            f"{OLLAMA_BASE_URL}/api/embed",
            json={"model": OLLAMA_EMBED_MODEL, "input": texts},
        )
        resp.raise_for_status()
        return resp.json().get("embeddings", [])


async def _ollama_embed_async(texts: list[str]) -> list[list[float]]:
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"{OLLAMA_BASE_URL}/api/embed",
            json={"model": OLLAMA_EMBED_MODEL, "input": texts},
        )
        resp.raise_for_status()
        return resp.json().get("embeddings", [])


# ── HuggingFace 백엔드 ──


def _hf_embed_sync(texts: list[str]) -> list[list[float]]:
    """HuggingFace Inference API로 임베딩한다.

    무료 tier: rate limit 있지만 주 175건 규모에서 충분.
    """
    headers = {}
    if HF_API_TOKEN:
        headers["Authorization"] = f"Bearer {HF_API_TOKEN}"

    url = f"{HF_API_URL}/{HF_EMBED_MODEL}"

    with httpx.Client(timeout=120) as client:
        resp = client.post(url, json={"inputs": texts}, headers=headers)
        resp.raise_for_status()
        embeddings = resp.json()

        # HF API 응답: [[float, ...], ...] (텍스트당 벡터)
        # 일부 모델은 토큰별 벡터를 반환 → mean pooling 필요
        if embeddings and isinstance(embeddings[0], list):
            if isinstance(embeddings[0][0], list):
                # 토큰별 벡터 → mean pooling
                import numpy as np

                pooled = []
                for token_vecs in embeddings:
                    arr = np.array(token_vecs, dtype=np.float32)
                    pooled.append(arr.mean(axis=0).tolist())
                return pooled
            return embeddings
        raise ValueError(f"예상치 못한 HF 임베딩 응답 형식: {type(embeddings)}")


async def _hf_embed_async(texts: list[str]) -> list[list[float]]:
    headers = {}
    if HF_API_TOKEN:
        headers["Authorization"] = f"Bearer {HF_API_TOKEN}"

    url = f"{HF_API_URL}/{HF_EMBED_MODEL}"

    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(url, json={"inputs": texts}, headers=headers)
        resp.raise_for_status()
        embeddings = resp.json()

        if embeddings and isinstance(embeddings[0], list):
            if isinstance(embeddings[0][0], list):
                import numpy as np

                pooled = []
                for token_vecs in embeddings:
                    arr = np.array(token_vecs, dtype=np.float32)
                    pooled.append(arr.mean(axis=0).tolist())
                return pooled
            return embeddings
        raise ValueError(f"예상치 못한 HF 임베딩 응답 형식: {type(embeddings)}")


# ── 통합 인터페이스 ──


def _get_backend() -> str:
    backend = EMBEDDING_BACKEND.lower()
    if backend not in ("ollama", "huggingface"):
        logger.warning(f"알 수 없는 백엔드 '{backend}', ollama로 대체")
        return "ollama"
    return backend


async def embed_text(text: str, model: str | None = None) -> list[float]:
    """단일 텍스트를 임베딩한다."""
    result = await embed_batch([text], model)
    return result[0]


async def embed_batch(texts: list[str], model: str | None = None) -> list[list[float]]:
    """여러 텍스트를 배치 임베딩한다."""
    backend = _get_backend()
    logger.info(f"임베딩 백엔드: {backend}, {len(texts)}건")

    if backend == "huggingface":
        return await _hf_embed_async(texts)
    return await _ollama_embed_async(texts)


def embed_text_sync(text: str, model: str | None = None) -> list[float]:
    """동기 방식 단일 텍스트 임베딩."""
    result = embed_batch_sync([text], model)
    return result[0]


def embed_batch_sync(texts: list[str], model: str | None = None) -> list[list[float]]:
    """동기 방식 배치 임베딩."""
    backend = _get_backend()
    logger.info(f"임베딩 백엔드: {backend}, {len(texts)}건")

    if backend == "huggingface":
        return _hf_embed_sync(texts)
    return _ollama_embed_sync(texts)
