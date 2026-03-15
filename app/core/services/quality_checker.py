"""블로그 글 품질 체크리스트 검증."""

from __future__ import annotations

import re


def check_blog_quality(
    title: str,
    markdown: str,
    html: str = "",
    hashtags: list[str] = None,
) -> dict:
    """생성된 블로그 글의 품질을 검증한다.

    Returns:
        {"score": 0~100, "checks": [{"name": str, "passed": bool, "detail": str}]}
    """
    checks = []
    hashtags = hashtags or []

    # 1. 제목 패턴
    title_pattern = bool(re.match(r"\[AI 주간 동향\].*\d{4}년.*\d+월.*\d+주차", title))
    checks.append({
        "name": "제목 패턴",
        "passed": title_pattern,
        "detail": f"'{title[:50]}' — [AI 주간 동향] 패턴 {'일치' if title_pattern else '불일치'}",
    })

    # 2. 제목 키워드 3개
    title_has_keywords = title.count(",") >= 1 and "그리고" in title
    checks.append({
        "name": "제목 키워드 3개",
        "passed": title_has_keywords,
        "detail": f"'키워드1, 키워드2, 그리고 키워드3' 형태 {'포함' if title_has_keywords else '미포함'}",
    })

    # 3. 도입부 인사
    has_greeting = "안녕하세요" in markdown[:200]
    checks.append({
        "name": "도입부 인사",
        "passed": has_greeting,
        "detail": f"도입부 '안녕하세요' {'포함' if has_greeting else '미포함'}",
    })

    # 4. 섹션 존재 (## 헤더)
    sections = re.findall(r"^## .+", markdown, re.MULTILINE)
    has_sections = len(sections) >= 2
    checks.append({
        "name": "섹션 구분",
        "passed": has_sections,
        "detail": f"## 섹션 {len(sections)}개 발견 (최소 2개 필요)",
    })

    # 5. 인라인 해시태그
    inline_hashtags = re.findall(r"(?<!\w)#[가-힣A-Za-z0-9_]+", markdown)
    has_inline_hashtags = len(inline_hashtags) >= 3
    checks.append({
        "name": "인라인 해시태그",
        "passed": has_inline_hashtags,
        "detail": f"본문 내 해시태그 {len(inline_hashtags)}개 발견 (최소 3개 필요)",
    })

    # 6. 소제목 (** 굵은 글씨)
    bold_subtitles = re.findall(r"\*\*.+?\*\*", markdown)
    has_subtitles = len(bold_subtitles) >= 2
    checks.append({
        "name": "소제목 굵게",
        "passed": has_subtitles,
        "detail": f"굵은 소제목 {len(bold_subtitles)}개 발견 (최소 2개 필요)",
    })

    # 7. 마무리 섹션
    has_conclusion = "## 마무리" in markdown or "마무리" in sections[-1] if sections else False
    checks.append({
        "name": "마무리 섹션",
        "passed": has_conclusion,
        "detail": f"마무리 섹션 {'존재' if has_conclusion else '미존재'}",
    })

    # 8. 이모지 없음
    emoji_pattern = re.compile(
        "[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF\U00002702-\U000027B0\U0001F900-\U0001F9FF"
        "\U0001FA00-\U0001FA6F\U0001FA70-\U0001FAFF\U00002600-\U000026FF]"
    )
    emojis_found = emoji_pattern.findall(markdown)
    no_emoji = len(emojis_found) == 0
    checks.append({
        "name": "이모지 미사용",
        "passed": no_emoji,
        "detail": f"이모지 {len(emojis_found)}개 {'발견' if emojis_found else '(없음 — 정상)'}",
    })

    # 9. 분량 (3000~4000자)
    char_count = len(markdown)
    good_length = 2500 <= char_count <= 5000  # 약간의 여유
    checks.append({
        "name": "분량 적정",
        "passed": good_length,
        "detail": f"{char_count}자 (권장 3000~4000자)",
    })

    # 10. 해시태그 수 (8~12개)
    good_hashtag_count = 5 <= len(hashtags) <= 15
    checks.append({
        "name": "해시태그 수",
        "passed": good_hashtag_count,
        "detail": f"{len(hashtags)}개 (권장 8~12개)",
    })

    # 11. HTML 존재
    has_html = bool(html and len(html) > 100)
    checks.append({
        "name": "HTML 변환",
        "passed": has_html,
        "detail": f"HTML {'생성됨 ({len(html)}자)' if has_html else '없음'}",
    })

    # 점수 계산
    passed = sum(1 for c in checks if c["passed"])
    score = int(passed / len(checks) * 100)

    return {
        "score": score,
        "passed": passed,
        "total": len(checks),
        "checks": checks,
    }
