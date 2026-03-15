# Tech Trend Blog Generator

> [English README](README.md)

7개 소스에서 IT/AI 뉴스를 자동 수집하고, LangGraph 5-에이전트 파이프라인으로 네이버 블로그 글을 생성하는 시스템입니다. 로컬 Ollama (Llama 3.1)로 구동되어 유료 API가 필요 없습니다.

## 주요 기능

- **7개 뉴스 소스**: Hacker News, GeekNews, GitHub Trending, HuggingFace, TechCrunch, 요즘IT, Google Trends
- **LangGraph 5-에이전트 파이프라인**: 수집 → 큐레이션 → 분석 → 글 작성 → SEO 최적화
- **100% 로컬 LLM**: Ollama (Llama 3.1 + BGE-M3), 유료 API 불필요
- **네이버 블로그 최적화**: 네이버 에디터 호환 HTML 출력
- **Streamlit 대시보드**: 수집, 분석, 생성, 스타일 설정 4페이지 UI
- **자동 수집**: GitHub Actions 매일 수집 (KST 08:00) + APScheduler
- **품질 체크**: 11개 항목 자동 체크리스트 (0~100점)
- **88개 테스트**: 전체 모듈 테스트 커버리지

## 아키텍처

```
┌─────────────┐    ┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌──────────────┐
│  뉴스 수집   │───>│  뉴스 큐레이션│───>│  트렌드 분석  │───>│  블로그 작성  │───>│  SEO 최적화   │
│  (7개 소스)  │    │  (15~20건)   │    │  (3~5개 토픽) │    │  (dayhyub)  │    │  (네이버 HTML)│
└─────────────┘    └─────────────┘    └──────────────┘    └─────────────┘    └──────────────┘
                                                                                     │
                                                                                     ▼
                                                                               파일 내보내기
                                                                              (MD + HTML)
```

## 빠른 시작

### 사전 요구사항

- Python 3.9+
- [Ollama](https://ollama.ai/) 설치

### 1. 프로젝트 설정

```bash
git clone https://github.com/daehyub71/tech-trend-blog-generator.git
cd tech-trend-blog-generator

python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Ollama 시작

```bash
# 별도 터미널에서
ollama serve
ollama pull llama3.1:8b
ollama pull bge-m3
```

### 3. 환경 설정

```bash
cp .env.example .env
# 기본값으로 로컬 Ollama 사용 가능
```

### 4. Streamlit 대시보드 실행

```bash
streamlit run streamlit_app/main.py
```

http://localhost:8501 에서 4개 페이지 사용:
1. **트렌드 수집** - 소스 선택 후 뉴스 수집
2. **트렌드 분석** - 키워드 빈도, 토픽 클러스터 확인
3. **블로그 생성** - 전체 파이프라인으로 블로그 글 생성
4. **스타일 설정** - 톤, 포맷, SEO 설정 커스터마이즈

### 5. (선택) FastAPI 백엔드 실행

```bash
uvicorn app.main:app --reload --port 8000
```

API 엔드포인트:
- `GET /api/health` - 헬스 체크
- `POST /api/collect` - 뉴스 수집
- `POST /api/generate` - 블로그 생성 (전체 파이프라인)
- `GET /api/blogs` - 내보낸 블로그 목록

## 프로젝트 구조

```
tech-trend-blog-generator/
├── app/
│   ├── main.py                  # FastAPI 진입점
│   ├── scheduler.py             # APScheduler (매일 KST 08:00)
│   ├── api/                     # REST API (라우트, 스키마)
│   ├── collectors/              # 7개 뉴스 수집기
│   ├── core/
│   │   ├── agents/              # 5개 LangGraph 에이전트
│   │   ├── services/            # LLM, 임베딩, RAG, 품질 체크
│   │   ├── states/              # BlogGeneratorState
│   │   └── workflow/            # LangGraph 그래프 정의
│   ├── db/                      # SQLite 모델 & CRUD
│   └── publishers/              # 파일 내보내기 & 클립보드
├── config/                      # YAML 설정 (스타일, 카테고리, 소스)
├── prompts/                     # LLM 프롬프트 템플릿
├── scripts/                     # CLI 도구 (수집, 벡터DB 빌드, 스타일 분석)
├── streamlit_app/               # Streamlit UI (4페이지)
├── tests/                       # 88개 테스트
└── data/
    ├── blog_output/             # 내보낸 블로그 파일 (MD + HTML)
    ├── collected/               # 수집된 뉴스 JSON
    ├── database/                # SQLite (git 제외)
    └── vector_db/               # FAISS 인덱스 (git 제외)
```

## 블로그 출력

생성된 블로그는 `data/blog_output/YYYY-MM-DD_제목/`에 저장됩니다:

| 파일 | 용도 |
|------|------|
| `blog.md` | 마크다운 원본 |
| `blog.html` | 전체 HTML (브라우저 미리보기) |
| `naver_paste.html` | 네이버 블로그 붙여넣기용 HTML (body만) |
| `metadata.json` | 제목, 해시태그, SEO 메타데이터 |
| `hashtags.txt` | 해시태그 복사용 |

### 사용 흐름

1. Streamlit 또는 API로 블로그 생성
2. `data/blog_output/` 폴더에서 파일 검토
3. `naver_paste.html` 내용을 네이버 블로그 에디터에 붙여넣기
4. 발행

## GitHub Actions 자동 수집

매일 KST 08:00 (UTC 23:00)에 자동 뉴스 수집:

```yaml
# .github/workflows/daily-collect.yml
on:
  schedule:
    - cron: '0 23 * * *'  # KST 08:00
  workflow_dispatch:         # 수동 실행
```

수집 데이터는 자동으로 커밋됩니다.

## 테스트

```bash
# 전체 88개 테스트 실행
pytest tests/ -v

# 커버리지 포함
pytest tests/ --cov=app --cov-report=html
```

## 설정

### 블로그 스타일 (`config/blog_style.yaml`)

톤, 포맷, 구조, SEO 설정을 커스터마이즈할 수 있습니다. Streamlit "스타일 설정" 페이지 또는 CLI 스크립트 사용:

```bash
python scripts/analyze_blog_style.py --file 블로그_샘플.txt
```

### 카테고리 (`config/categories.yaml`)

7개 카테고리: AI 모델, AI 에이전트, 하드웨어, 개발 도구, 클라우드, 비즈니스, 연구

### 환경 변수

| 변수명 | 필수 | 기본값 | 설명 |
|--------|------|--------|------|
| `OLLAMA_BASE_URL` | O | `http://localhost:11434` | Ollama 서버 URL |
| `OLLAMA_LLM_MODEL` | O | `llama3.1:8b` | LLM 모델명 |
| `OLLAMA_EMBED_MODEL` | O | `bge-m3` | 임베딩 모델명 |
| `EMBEDDING_BACKEND` | X | `ollama` | `ollama` 또는 `huggingface` |
| `HF_API_TOKEN` | X | - | HuggingFace 토큰 (GitHub Actions용) |

## 라이선스

MIT
