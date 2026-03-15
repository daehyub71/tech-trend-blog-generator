"""Ollama LLM 호출 서비스."""

from __future__ import annotations

import json
import logging
import os
import re

import httpx

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "llama3.1:8b")


async def generate(
    prompt: str,
    system_message: str = "",
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> str:
    """Ollama LLM으로 텍스트를 생성한다."""
    model = model or OLLAMA_LLM_MODEL

    messages = []
    if system_message:
        messages.append({"role": "system", "content": system_message})
    messages.append({"role": "user", "content": prompt})

    async with httpx.AsyncClient(timeout=300) as client:
        resp = await client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            },
        )
        resp.raise_for_status()
        data = resp.json()
        content = data.get("message", {}).get("content", "")
        logger.info(f"LLM 생성 완료: {len(content)}자 (model={model})")
        return content


def generate_sync(
    prompt: str,
    system_message: str = "",
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> str:
    """동기 방식 LLM 텍스트 생성."""
    model = model or OLLAMA_LLM_MODEL

    messages = []
    if system_message:
        messages.append({"role": "system", "content": system_message})
    messages.append({"role": "user", "content": prompt})

    with httpx.Client(timeout=300) as client:
        resp = client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            },
        )
        resp.raise_for_status()
        data = resp.json()
        content = data.get("message", {}).get("content", "")
        logger.info(f"LLM 생성 완료: {len(content)}자 (model={model})")
        return content


async def generate_json(
    prompt: str,
    system_message: str = "",
    model: str | None = None,
    temperature: float = 0.3,
) -> dict | list:
    """LLM으로 JSON 구조화된 응답을 생성한다.

    프롬프트에 JSON 출력을 명시하고, 응답에서 JSON을 추출한다.
    """
    raw = await generate(
        prompt=prompt,
        system_message=system_message,
        model=model,
        temperature=temperature,
    )
    return _extract_json(raw)


def generate_json_sync(
    prompt: str,
    system_message: str = "",
    model: str | None = None,
    temperature: float = 0.3,
) -> dict | list:
    """동기 방식 JSON 응답 생성."""
    raw = generate_sync(
        prompt=prompt,
        system_message=system_message,
        model=model,
        temperature=temperature,
    )
    return _extract_json(raw)


def _extract_json(text: str) -> dict | list:
    """텍스트에서 JSON 블록을 추출한다."""
    # ```json ... ``` 블록 추출 시도
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if match:
        text = match.group(1).strip()

    # 직접 파싱 시도
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # { 또는 [ 로 시작하는 부분 추출
    for start_char, end_char in [("{", "}"), ("[", "]")]:
        start = text.find(start_char)
        end = text.rfind(end_char)
        if start >= 0 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                continue

    logger.warning(f"JSON 추출 실패: {text[:200]}")
    return {}
