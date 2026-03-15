"""블로그 스타일 분석 스크립트.

기존 블로그 글 텍스트를 붙여넣으면 LLM으로 톤/형식/구조를 분석하여
blog_style.yaml을 자동 생성한다.

Usage:
    # 파일에서 분석
    python scripts/analyze_blog_style.py --file sample_post.txt

    # 클립보드에서 분석
    python scripts/analyze_blog_style.py --clipboard

    # 대화형 입력
    python scripts/analyze_blog_style.py
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.services.llm_service import generate_json_sync

logger = logging.getLogger(__name__)

STYLE_PATH = Path(__file__).parent.parent / "config" / "blog_style.yaml"

ANALYZE_PROMPT = """당신은 블로그 스타일 분석 전문가입니다. 아래 블로그 글을 분석하여 스타일 프로필을 JSON으로 출력하세요.

## 분석 항목

1. **톤 (tone)**:
   - formality: "formal" | "mixed" | "casual"
   - person: "first" | "third" (1인칭/3인칭)
   - ending_style: "요체" | "합쇼체" | "해체"
   - humor_level: "none" | "low" | "medium" | "high"
   - enthusiasm: true/false (기술에 대한 열정 표현)

2. **포맷팅 (formatting)**:
   - use_emoji: true/false
   - use_hashtag_inline: true/false (본문 내 #해시태그)
   - use_bold: true/false
   - use_headers: true/false
   - paragraph_length: "short" | "medium" | "long"

3. **구조 (structure)**:
   - title_pattern: 제목 패턴 (변수 포함)
   - intro_style: "greeting" | "summary" | "question"
   - body_organization: "category_then_company" | "chronological" | "importance"
   - conclusion_style: "reflection_and_preview" | "summary_only" | "call_to_action"

4. **SEO (seo)**:
   - hashtag_count: 숫자
   - hashtag_style: "korean" | "english" | "mixed"
   - hashtag_placement: "inline_and_footer" | "footer_only" | "inline_only"

5. **샘플 (sample)**:
   - title: 글 제목
   - intro: 도입부 첫 2~3문장
   - sections: 본문 섹션 제목 목록
   - conclusion: 마무리 1~2문장
   - hashtags: 발견된 해시태그 목록

## 블로그 글

{blog_text}

## 출력 형식 (JSON)

```json
{{
  "tone": {{...}},
  "formatting": {{...}},
  "structure": {{...}},
  "seo": {{...}},
  "sample": {{...}}
}}
```

JSON만 출력하세요."""


def analyze_text(text: str) -> dict:
    """블로그 글 텍스트를 분석하여 스타일 프로필을 반환한다."""
    prompt = ANALYZE_PROMPT.replace("{blog_text}", text[:3000])
    result = generate_json_sync(prompt, temperature=0.3)
    return result


def update_style_yaml(analysis: dict):
    """분석 결과를 blog_style.yaml에 반영한다."""
    # 기존 스타일 로드
    if STYLE_PATH.exists():
        with open(STYLE_PATH, encoding="utf-8") as f:
            style = yaml.safe_load(f) or {}
    else:
        style = {}

    # 분석 결과 병합
    if "tone" in analysis:
        style.setdefault("tone", {}).update(analysis["tone"])
    if "formatting" in analysis:
        style.setdefault("formatting", {}).update(analysis["formatting"])
    if "structure" in analysis:
        style.setdefault("structure", {}).update(analysis["structure"])
    if "seo" in analysis:
        style.setdefault("seo", {}).update(analysis["seo"])

    # 샘플 추가
    if "sample" in analysis:
        samples = style.setdefault("sample_posts", [])
        # 중복 방지: 같은 제목이 없으면 추가
        titles = {s.get("title", "") for s in samples}
        sample = analysis["sample"]
        if sample.get("title") and sample["title"] not in titles:
            samples.append(sample)

    # 저장
    STYLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(STYLE_PATH, "w", encoding="utf-8") as f:
        yaml.dump(style, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    return style


def main():
    parser = argparse.ArgumentParser(description="블로그 스타일 분석")
    parser.add_argument("--file", help="분석할 블로그 글 파일")
    parser.add_argument("--clipboard", action="store_true", help="클립보드에서 읽기")
    parser.add_argument("--no-save", action="store_true", help="yaml 저장 안 함 (분석만)")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # 텍스트 입력
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
        print(f"파일에서 로드: {args.file} ({len(text)}자)")
    elif args.clipboard:
        try:
            import pyperclip

            text = pyperclip.paste()
            print(f"클립보드에서 로드: {len(text)}자")
        except ImportError:
            print("pyperclip 설치 필요: pip install pyperclip")
            sys.exit(1)
    else:
        print("블로그 글 텍스트를 붙여넣으세요 (빈 줄 2번으로 종료):")
        lines = []
        empty_count = 0
        while True:
            try:
                line = input()
                if line == "":
                    empty_count += 1
                    if empty_count >= 2:
                        break
                else:
                    empty_count = 0
                lines.append(line)
            except EOFError:
                break
        text = "\n".join(lines)
        print(f"입력 완료: {len(text)}자")

    if len(text.strip()) < 100:
        print("텍스트가 너무 짧습니다 (최소 100자).")
        sys.exit(1)

    # 분석
    print("\nLLM으로 스타일 분석 중...")
    analysis = analyze_text(text)

    if not analysis:
        print("분석 실패: LLM 응답을 파싱할 수 없습니다.")
        sys.exit(1)

    # 결과 출력
    print("\n=== 분석 결과 ===")
    print(json.dumps(analysis, ensure_ascii=False, indent=2))

    # yaml 저장
    if not args.no_save:
        style = update_style_yaml(analysis)
        print(f"\nblog_style.yaml 업데이트 완료: {STYLE_PATH}")
    else:
        print("\n(--no-save 옵션으로 저장하지 않음)")


if __name__ == "__main__":
    main()
