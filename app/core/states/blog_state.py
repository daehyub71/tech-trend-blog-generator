"""블로그 생성 워크플로우 State 정의."""

from __future__ import annotations

from typing import TypedDict


class BlogGeneratorState(TypedDict, total=False):
    """LangGraph 워크플로우 전체 상태.

    5개 에이전트가 순차적으로 이 State를 업데이트한다.
    """

    # ── 입력 (사용자 설정) ──
    date_range_start: str  # YYYY-MM-DD
    date_range_end: str
    focus_categories: list[str]  # 빈 리스트면 전체
    blog_style: dict  # blog_style.yaml 내용

    # ── Agent 1: NewsCollector 출력 ──
    raw_news: list[dict]  # 수집된 전체 뉴스 (NewsItem.dict())
    collection_summary: dict  # 소스별 수집 건수

    # ── Agent 2: NewsCurator 출력 ──
    curated_news: list[dict]  # 큐레이션 완료된 뉴스 (15~20건)
    duplicate_pairs: list[tuple[int, int, float]]  # 중복 쌍

    # ── Agent 3: TrendAnalyzer 출력 ──
    trend_analysis: dict  # 트렌드 분석 결과
    top_topics: list[dict]  # 핵심 토픽 3~5개
    keyword_frequencies: dict[str, int]  # 키워드 빈도

    # ── Agent 4: BlogWriter 출력 ──
    blog_title: str
    blog_draft: str  # 마크다운 본문
    blog_sections: list[str]  # 섹션 제목 목록

    # ── Agent 5: SEOOptimizer 출력 ──
    blog_html: str  # 네이버 블로그용 HTML
    hashtags: list[str]  # 해시태그 목록
    seo_metadata: dict  # SEO 메타데이터

    # ── 상태 관리 ──
    current_step: str  # 현재 실행 중인 에이전트
    errors: list[str]  # 에러 메시지
