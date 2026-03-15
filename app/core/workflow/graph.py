"""LangGraph 블로그 생성 워크플로우.

5개 에이전트를 순차 실행하는 그래프:
NewsCollector → NewsCurator → TrendAnalyzer → BlogWriter → SEOOptimizer
"""

from __future__ import annotations

import logging

from langgraph.graph import END, StateGraph

from app.core.agents.blog_writer import blog_writer_node
from app.core.agents.news_collector import news_collector_node
from app.core.agents.news_curator import news_curator_node
from app.core.agents.seo_optimizer import seo_optimizer_node
from app.core.agents.trend_analyzer import trend_analyzer_node
from app.core.states.blog_state import BlogGeneratorState

logger = logging.getLogger(__name__)


def _should_continue_after_collector(state: BlogGeneratorState) -> str:
    """수집 후 뉴스가 있으면 큐레이션, 없으면 종료."""
    if state.get("raw_news"):
        return "news_curator"
    logger.warning("수집된 뉴스 없음 — 워크플로우 종료")
    return END


def _should_continue_after_curator(state: BlogGeneratorState) -> str:
    """큐레이션 후 뉴스가 있으면 분석, 없으면 종료."""
    if state.get("curated_news"):
        return "trend_analyzer"
    logger.warning("큐레이션된 뉴스 없음 — 워크플로우 종료")
    return END


def _should_continue_after_analyzer(state: BlogGeneratorState) -> str:
    """분석 후 토픽이 있으면 글 작성, 없으면 종료."""
    if state.get("top_topics"):
        return "blog_writer"
    logger.warning("도출된 토픽 없음 — 워크플로우 종료")
    return END


def _should_continue_after_writer(state: BlogGeneratorState) -> str:
    """글 작성 후 초안이 있으면 SEO 최적화, 없으면 종료."""
    if state.get("blog_draft"):
        return "seo_optimizer"
    logger.warning("블로그 초안 없음 — 워크플로우 종료")
    return END


def build_graph() -> StateGraph:
    """블로그 생성 워크플로우 그래프를 빌드한다."""
    graph = StateGraph(BlogGeneratorState)

    # 노드 등록
    graph.add_node("news_collector", news_collector_node)
    graph.add_node("news_curator", news_curator_node)
    graph.add_node("trend_analyzer", trend_analyzer_node)
    graph.add_node("blog_writer", blog_writer_node)
    graph.add_node("seo_optimizer", seo_optimizer_node)

    # 진입점
    graph.set_entry_point("news_collector")

    # 조건부 에지 (각 단계에서 결과가 없으면 조기 종료)
    graph.add_conditional_edges("news_collector", _should_continue_after_collector)
    graph.add_conditional_edges("news_curator", _should_continue_after_curator)
    graph.add_conditional_edges("trend_analyzer", _should_continue_after_analyzer)
    graph.add_conditional_edges("blog_writer", _should_continue_after_writer)

    # SEO 최적화 후 종료
    graph.add_edge("seo_optimizer", END)

    return graph


def compile_graph():
    """컴파일된 워크플로우를 반환한다."""
    graph = build_graph()
    return graph.compile()


async def run_workflow(
    date_range_start: str = "",
    date_range_end: str = "",
    focus_categories: list[str] | None = None,
) -> BlogGeneratorState:
    """워크플로우를 실행하고 최종 State를 반환한다."""
    app = compile_graph()

    initial_state: BlogGeneratorState = {
        "date_range_start": date_range_start,
        "date_range_end": date_range_end,
        "focus_categories": focus_categories or [],
        "errors": [],
    }

    logger.info(f"워크플로우 시작: {date_range_start} ~ {date_range_end}")

    result = await app.ainvoke(initial_state)

    errors = result.get("errors", [])
    if errors:
        logger.warning(f"워크플로우 완료 (경고 {len(errors)}건): {errors}")
    else:
        logger.info("워크플로우 정상 완료")

    return result
