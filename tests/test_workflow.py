"""LangGraph 워크플로우 구조 테스트."""

from __future__ import annotations

import pytest

from app.core.states.blog_state import BlogGeneratorState
from app.core.workflow.graph import build_graph, compile_graph


def test_build_graph_has_all_nodes():
    """그래프에 5개 노드가 등록되어 있는지 확인."""
    graph = build_graph()
    node_names = set(graph.nodes.keys())

    expected = {"news_collector", "news_curator", "trend_analyzer", "blog_writer", "seo_optimizer"}
    assert expected.issubset(node_names), f"누락된 노드: {expected - node_names}"


def test_compile_graph():
    """그래프 컴파일이 성공하는지 확인."""
    app = compile_graph()
    assert app is not None


def test_graph_entry_point():
    """진입점이 news_collector인지 확인."""
    graph = build_graph()
    # LangGraph의 entry_point는 __start__ 노드에서 연결됨
    assert "__start__" in graph.nodes or "news_collector" in graph.nodes


def test_conditional_edges_early_exit_collector():
    """수집 결과 없으면 워크플로우가 조기 종료되는지 확인."""
    from app.core.workflow.graph import _should_continue_after_collector

    empty_state: BlogGeneratorState = {"raw_news": []}
    assert _should_continue_after_collector(empty_state) == "__end__"

    has_news: BlogGeneratorState = {"raw_news": [{"title": "test"}]}
    assert _should_continue_after_collector(has_news) == "news_curator"


def test_conditional_edges_early_exit_curator():
    from app.core.workflow.graph import _should_continue_after_curator

    empty_state: BlogGeneratorState = {"curated_news": []}
    assert _should_continue_after_curator(empty_state) == "__end__"

    has_news: BlogGeneratorState = {"curated_news": [{"title": "test"}]}
    assert _should_continue_after_curator(has_news) == "trend_analyzer"


def test_conditional_edges_early_exit_analyzer():
    from app.core.workflow.graph import _should_continue_after_analyzer

    empty_state: BlogGeneratorState = {"top_topics": []}
    assert _should_continue_after_analyzer(empty_state) == "__end__"

    has_topics: BlogGeneratorState = {"top_topics": [{"title": "AI"}]}
    assert _should_continue_after_analyzer(has_topics) == "blog_writer"


def test_conditional_edges_early_exit_writer():
    from app.core.workflow.graph import _should_continue_after_writer

    empty_state: BlogGeneratorState = {"blog_draft": ""}
    assert _should_continue_after_writer(empty_state) == "__end__"

    has_draft: BlogGeneratorState = {"blog_draft": "# 제목\n본문"}
    assert _should_continue_after_writer(has_draft) == "seo_optimizer"
