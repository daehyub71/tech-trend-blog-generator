# CLAUDE.md - Tech Trend Blog Generator

## Project Overview

LangGraph 5-agent pipeline that collects IT/AI news from 7 sources and generates Naver blog posts using local Ollama (Llama 3.1).

## Quick Commands

```bash
# Activate venv
source venv/bin/activate

# Run Streamlit UI
streamlit run streamlit_app/main.py

# Run FastAPI backend
uvicorn app.main:app --reload --port 8000

# Run tests (88 total)
pytest tests/ -v

# CLI: Collect news
python scripts/collect_news.py --days 7

# CLI: Build vector DB
python scripts/build_vector_db.py

# CLI: Analyze blog style
python scripts/analyze_blog_style.py --file sample.txt
```

## Architecture

5-agent LangGraph pipeline: `NewsCollector → NewsCurator → TrendAnalyzer → BlogWriter → SEOOptimizer`

- **LLM**: Ollama Llama 3.1:8b (local, free)
- **Embeddings**: Ollama BGE-M3 (local) or HuggingFace Inference API (GitHub Actions)
- **Vector DB**: FAISS (cosine similarity)
- **Database**: SQLite (news_items, blog_posts, trend_reports)
- **Frontend**: Streamlit 4-page app
- **Backend**: FastAPI + APScheduler
- **CI/CD**: GitHub Actions daily cron (KST 08:00)

## Key Directories

- `app/core/agents/` — 5 LangGraph agent nodes
- `app/collectors/` — 7 news source collectors
- `app/publishers/` — File export (MD + HTML) and clipboard
- `prompts/` — LLM prompt templates (writer, curator, analyzer, seo)
- `config/` — blog_style.yaml, categories.yaml, sources.yaml
- `data/blog_output/` — Generated blog files (git-ignored)

## Testing

```bash
pytest tests/ -v  # 88 tests, all passing
```

Test files: test_collectors (18), test_database (10), test_embedding_service (8), test_agents (22), test_workflow (7), test_quality_checker (9), test_publishers (10), test_scheduler (1), test_api (4)

## Environment

- Python 3.9+
- Ollama must be running (`ollama serve`)
- Models: `llama3.1:8b`, `bge-m3`
