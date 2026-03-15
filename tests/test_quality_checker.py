"""블로그 품질 체크리스트 테스트."""

from __future__ import annotations

from app.core.services.quality_checker import check_blog_quality


GOOD_BLOG = """# [AI 주간 동향] 2026년 3월 3주차: GPT-5, 제미나이, 그리고 앤스로픽

안녕하세요! 이번 주는 AI 업계에 굵직한 뉴스들이 많았습니다. #오픈AI, #구글, #앤스로픽 등 빅테크 기업들이 경쟁하듯 발표를 이어갔는데요.

## 모델 전쟁: 더 빠르거나, 더 똑똑하거나

**오픈AI: 'GPT-5' 전격 공개**
#오픈AI가 GPT-5를 발표했습니다. 추론 속도가 전작 대비 무려 40% 향상되었는데요.
- **특징**: 멀티모달 추론 강화
- **성과**: MMLU 벤치마크 92.1점
- **의미**: 에이전트 구현이 한층 가까워졌습니다

**구글: '제미나이 3 딥 씽크'**
#구글이 #제미나이 3 딥 씽크를 선보였습니다.
- **특징**: 강화된 추론 체인
- **성과**: GSM8K 역대 최고
- **의미**: 수학 문제 해결 능력 향상

## 하드웨어와 비용 혁신

**엔비디아: 'B300' 차세대 GPU**
#엔비디아가 B300 GPU를 발표했습니다. AI 추론 성능이 크게 향상되었는데요.
- **특징**: HBM4 메모리 탑재
- **성과**: 전작 대비 2배 추론 처리량
- **의미**: 비용 효율적인 AI 인프라 구축이 가능해졌습니다

## 마무리

이번 주는 모델과 하드웨어 모두 폭발적으로 성장한 한 주였습니다. 다음 주에는 또 어떤 놀라운 소식이 기다리고 있을까요?
"""


def test_good_blog_scores_high():
    result = check_blog_quality(
        title="[AI 주간 동향] 2026년 3월 3주차: GPT-5, 제미나이, 그리고 앤스로픽",
        markdown=GOOD_BLOG,
        html="<div>HTML content here with enough length to pass the check</div>" * 10,
        hashtags=["#오픈AI", "#구글", "#앤스로픽", "#GPT5", "#제미나이", "#AI트렌드", "#엔비디아", "#GPU", "#AI주간동향", "#빅테크"],
    )
    assert result["score"] >= 80
    assert result["passed"] >= 9


def test_bad_title_detected():
    result = check_blog_quality(
        title="그냥 블로그 글",
        markdown=GOOD_BLOG,
    )
    title_check = next(c for c in result["checks"] if c["name"] == "제목 패턴")
    assert title_check["passed"] is False


def test_missing_greeting_detected():
    no_greeting = GOOD_BLOG.replace("안녕하세요", "지난 주")
    result = check_blog_quality(
        title="[AI 주간 동향] 2026년 3월 3주차: A, B, 그리고 C",
        markdown=no_greeting,
    )
    greeting_check = next(c for c in result["checks"] if c["name"] == "도입부 인사")
    assert greeting_check["passed"] is False


def test_emoji_detected():
    with_emoji = GOOD_BLOG + "\n이건 좋은 뉴스입니다! 🎉"
    result = check_blog_quality(
        title="[AI 주간 동향] 2026년 3월 3주차: A, B, 그리고 C",
        markdown=with_emoji,
    )
    emoji_check = next(c for c in result["checks"] if c["name"] == "이모지 미사용")
    assert emoji_check["passed"] is False


def test_short_blog_detected():
    result = check_blog_quality(
        title="[AI 주간 동향] 2026년 3월 3주차: A, B, 그리고 C",
        markdown="짧은 글",
    )
    length_check = next(c for c in result["checks"] if c["name"] == "분량 적정")
    assert length_check["passed"] is False


def test_fewshot_builder():
    from app.core.agents.blog_writer import _build_fewshot_text

    style = {
        "sample_posts": [
            {
                "title": "[AI 주간 동향] 테스트",
                "intro": "안녕하세요!",
                "sections": ["섹션1", "섹션2"],
                "conclusion": "마무리입니다.",
                "hashtags": ["#AI", "#테스트"],
            }
        ]
    }
    text = _build_fewshot_text(style)
    assert "샘플 1" in text
    assert "[AI 주간 동향] 테스트" in text


def test_fewshot_empty():
    from app.core.agents.blog_writer import _build_fewshot_text

    assert _build_fewshot_text({}) == ""
    assert _build_fewshot_text({"sample_posts": []}) == ""


def test_naver_html_conversion():
    from app.core.agents.seo_optimizer import _md_to_html_naver

    md = "# 제목\n\n## 섹션\n\n**굵게** 텍스트\n\n- 항목1\n- 항목2"
    html = _md_to_html_naver(md)
    # 네이버 스타일: div 기반
    assert "<div" in html
    assert "<strong>" in html
    assert "• 항목1" in html
    # 구분선
    assert "──────" in html


def test_naver_html_section_divider():
    from app.core.agents.seo_optimizer import _md_to_html_naver

    md = "## 첫 번째 섹션\n\n본문입니다.\n\n## 두 번째 섹션\n\n내용입니다."
    html = _md_to_html_naver(md)
    # 구분선이 섹션마다 삽입되는지 확인
    assert html.count("──────") >= 2
