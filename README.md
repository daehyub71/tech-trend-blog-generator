# Tech Trend Blog Generator

> [Korean README (한국어)](README_KO.md)

An AI-powered system that automatically collects IT/AI news from 7 sources and generates Naver blog posts using a LangGraph 5-agent pipeline running on local Ollama (Llama 3.1).

## Features

- **7 News Sources**: Hacker News, GeekNews, GitHub Trending, HuggingFace, TechCrunch, YozM IT, Google Trends
- **LangGraph 5-Agent Pipeline**: Collector → Curator → Analyzer → BlogWriter → SEOOptimizer
- **100% Local LLM**: Ollama (Llama 3.1 + BGE-M3), no paid API required
- **Naver Blog Optimized**: HTML output compatible with Naver blog editor
- **Streamlit Dashboard**: 4-page UI for collection, analysis, generation, and style settings
- **Auto Collection**: GitHub Actions daily cron (KST 08:00) + APScheduler
- **Quality Checker**: 11-point automated checklist scoring 0-100
- **88 Tests**: Full test coverage across all modules

## Architecture

```
┌─────────────┐    ┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌──────────────┐
│   News      │───>│   News      │───>│   Trend      │───>│   Blog      │───>│   SEO        │
│  Collector  │    │  Curator    │    │  Analyzer    │    │  Writer     │    │  Optimizer   │
│ (7 sources) │    │ (15-20 pick)│    │ (3-5 topics) │    │ (dayhyub)   │    │ (Naver HTML) │
└─────────────┘    └─────────────┘    └──────────────┘    └─────────────┘    └──────────────┘
     ▲                                                                              │
     │                                                                              ▼
  Hacker News     LLM + keyword        LLM + keyword        Ollama              File Export
  GeekNews        classification       clustering           Llama 3.1           (MD + HTML)
  GitHub                                                                         + clipboard
  HuggingFace                          FAISS vector
  TechCrunch                           search
  YozM IT
  Google Trends
```

## Quick Start

### Prerequisites

- Python 3.9+
- [Ollama](https://ollama.ai/) installed and running

### 1. Clone & Setup

```bash
git clone https://github.com/daehyub71/tech-trend-blog-generator.git
cd tech-trend-blog-generator

python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start Ollama

```bash
# In a separate terminal
ollama serve
ollama pull llama3.1:8b
ollama pull bge-m3
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env if needed (defaults work for local Ollama)
```

### 4. Run Streamlit Dashboard

```bash
streamlit run streamlit_app/main.py
```

Open http://localhost:8501 and use the 4 pages:
1. **Trend Collection** - Collect news from selected sources
2. **Trend Analysis** - View keyword frequencies and topic clusters
3. **Blog Generation** - Generate blog posts with full pipeline
4. **Style Settings** - Customize blog tone, formatting, and SEO

### 5. (Optional) Run FastAPI Backend

```bash
uvicorn app.main:app --reload --port 8000
```

API endpoints:
- `GET /api/health` - Health check
- `POST /api/collect` - Collect news
- `POST /api/generate` - Generate blog (full pipeline)
- `GET /api/blogs` - List exported blogs

## Project Structure

```
tech-trend-blog-generator/
├── app/
│   ├── main.py                  # FastAPI entry point
│   ├── scheduler.py             # APScheduler (daily 8AM KST)
│   ├── api/                     # REST API (routes, schemas)
│   ├── collectors/              # 7 news collectors
│   ├── core/
│   │   ├── agents/              # 5 LangGraph agents
│   │   ├── services/            # LLM, embedding, RAG, quality
│   │   ├── states/              # BlogGeneratorState
│   │   └── workflow/            # LangGraph graph definition
│   ├── db/                      # SQLite models & CRUD
│   └── publishers/              # File export & clipboard
├── config/                      # YAML configs (style, categories, sources)
├── prompts/                     # LLM prompt templates
├── scripts/                     # CLI tools (collect, build vector DB, analyze style)
├── streamlit_app/               # Streamlit UI (4 pages)
├── tests/                       # 88 tests
├── data/
│   ├── blog_output/             # Exported blog files (MD + HTML)
│   ├── collected/               # Raw news JSON archives
│   ├── database/                # SQLite (git-ignored)
│   └── vector_db/               # FAISS index (git-ignored)
└── .github/workflows/           # GitHub Actions daily collection
```

## Blog Output

Generated blogs are saved to `data/blog_output/YYYY-MM-DD_title/`:

| File | Purpose |
|------|---------|
| `blog.md` | Markdown source |
| `blog.html` | Full HTML (browser preview) |
| `naver_paste.html` | Body-only HTML for Naver blog paste |
| `metadata.json` | Title, hashtags, SEO metadata |
| `hashtags.txt` | Hashtags for easy copy |

### Workflow

1. Generate blog via Streamlit or API
2. Review files in `data/blog_output/`
3. Copy `naver_paste.html` content into Naver blog editor
4. Publish

## GitHub Actions

Daily automatic news collection at KST 08:00 (UTC 23:00):

```yaml
# .github/workflows/daily-collect.yml
on:
  schedule:
    - cron: '0 23 * * *'  # KST 08:00
  workflow_dispatch:         # Manual trigger
```

Collected data is auto-committed to the repository.

## Testing

```bash
# Run all 88 tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=app --cov-report=html
```

## Configuration

### Blog Style (`config/blog_style.yaml`)

Customize tone, formatting, structure, and SEO settings. You can also use the Streamlit "Style Settings" page or the style analyzer script:

```bash
python scripts/analyze_blog_style.py --file your_blog_sample.txt
```

### Categories (`config/categories.yaml`)

7 categories: AI Model, AI Agent, Hardware, Dev Tools, Cloud, Business, Research

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OLLAMA_BASE_URL` | Yes | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_LLM_MODEL` | Yes | `llama3.1:8b` | LLM model name |
| `OLLAMA_EMBED_MODEL` | Yes | `bge-m3` | Embedding model name |
| `EMBEDDING_BACKEND` | No | `ollama` | `ollama` or `huggingface` |
| `HF_API_TOKEN` | No | - | HuggingFace token (for GitHub Actions) |

## License

MIT
