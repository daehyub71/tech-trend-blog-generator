# Tech Trend Blog Generator - 상세 태스크 체크리스트

## Phase 1: 프로젝트 셋업 + 데이터 수집기 구현 (2일) ✅ 완료

### 1-1. 프로젝트 초기화
- [x] 프로젝트 디렉토리 구조 생성 (`app/`, `config/`, `scripts/`, `data/`, `prompts/`, `tests/`, `streamlit_app/`)
- [x] Python 가상환경 생성 (`python -m venv venv`)
- [x] `requirements.txt` 작성 (langchain, langgraph, fastapi, streamlit, faiss-cpu, feedparser, beautifulsoup4, httpx, pytrends, huggingface_hub, apscheduler)
- [x] `.env.example` 작성 (Ollama, 네이버 API 설정)
- [x] `.env` 파일 생성 및 Ollama 설정
- [x] `.gitignore` 작성 (venv, .env, data/database/, data/vector_db/, __pycache__)
- [x] `config/sources.yaml` 작성 (7개 수집 소스 정의)
- [x] `config/categories.yaml` 작성 (IT, AI, DevOps, Frontend, Backend 등 카테고리 정의)
- [x] `config/blog_style.yaml` 작성 (dayhyub 블로그 스타일 분석 결과 반영)

### 1-2. 수집기 베이스 클래스
- [x] `app/collectors/base.py` - `BaseCollector` 추상 클래스 구현
  - [x] `collect()` 추상 메서드 정의
  - [x] `parse_date()` 공통 날짜 파싱
  - [x] `to_news_item()` → `NewsItem` 변환 메서드
  - [x] 에러 핸들링 및 로깅 공통 처리

### 1-3. 개별 수집기 구현 (7개)
- [x] `app/collectors/hackernews.py` - Hacker News API 수집기
  - [x] Firebase API (`/v0/topstories.json`) 호출
  - [x] 상위 50개 스토리 상세 정보 조회 (`/v0/item/{id}.json`)
  - [x] score, title, url, time 파싱
- [x] `app/collectors/geeknews.py` - GeekNews 웹 스크래핑 수집기 (RSS 403 차단으로 변경)
  - [x] BeautifulSoup으로 메인 페이지 스크래핑 (`div.topic_row` 파싱)
  - [x] 한글 제목/요약 추출
- [x] `app/collectors/github_trending.py` - GitHub Trending 수집기
  - [x] GitHub Trending 페이지 스크래핑 (BeautifulSoup)
  - [x] 레포명, 설명, 언어, 스타 수 추출
  - [x] 기간 필터 (daily/weekly)
- [x] `app/collectors/huggingface.py` - HuggingFace 트렌딩 수집기
  - [x] `huggingface_hub` API로 트렌딩 모델 조회
  - [x] `list_models(sort="trendingScore")` 상위 15개 (API 변경 반영)
  - [x] 트렌딩 Spaces 조회
- [x] `app/collectors/techcrunch.py` - TechCrunch RSS 수집기
  - [x] AI 카테고리 RSS 파싱
  - [x] 제목, 요약, 발행일 추출
- [x] `app/collectors/yozm.py` - 요즘IT RSS 수집기
  - [x] RSS 파싱 (`https://yozm.wishket.com/magazine/feed/`)
  - [x] 국내 IT 아티클 제목/요약 추출
- [x] `app/collectors/google_trends.py` - Google Trends 수집기
  - [x] `pytrends`로 IT/AI 관련 키워드 트렌드 조회
  - [x] 주간 인기 검색어 추출
  - [x] 관련 토픽/쿼리 수집
- [x] `app/collectors/__init__.py` - 수집기 레지스트리 (전체 수집기 import)

### 1-4. 수집 스크립트
- [x] `scripts/collect_news.py` - CLI 수동 수집 스크립트
  - [x] `--source` 옵션 (개별/전체 소스 선택)
  - [x] `--days` 옵션 (수집 기간, 기본 7일)
  - [x] `--save` 옵션 (JSON 파일 저장, GitHub Actions 용)
  - [x] 수집 결과 요약 출력 (소스별 건수)

### 1-5. GitHub Actions 자동 수집
- [x] `.github/workflows/daily-collect.yml` - 매일 오전 8시 KST 자동 수집
  - [x] cron 스케줄 (UTC 23:00 = KST 08:00)
  - [x] workflow_dispatch 수동 실행 지원
  - [x] 수집 후 `data/collected/` 자동 커밋
  - [x] HuggingFace Inference API로 벡터DB 빌드 (EMBEDDING_BACKEND=huggingface)
  - [x] `data/vector_db/`, `data/database/` 자동 커밋

### 1-6. 수집기 테스트
- [x] `tests/test_collectors.py` - 각 수집기 단위 테스트 (18개 전부 통과)
  - [x] 각 소스별 수집 성공 확인
  - [x] `NewsItem` 스키마 검증
  - [x] 날짜 범위 필터 검증

---

## Phase 2: SQLite DB + FAISS 벡터DB 구축 (1일) ✅ 완료

### 2-1. 데이터 모델 및 DB
- [x] `app/db/models.py` - Pydantic 모델 정의
  - [x] `NewsItem` 모델 (source, title, url, summary, category, score, published_at, collected_at, tags, language)
  - [x] `BlogPost` 모델 (title, content, html, hashtags, generated_at)
  - [x] `TrendReport` 모델 (date_range, topics, analysis)
- [x] `app/db/database.py` - SQLite 연결 및 CRUD
  - [x] `init_db()` - 테이블 생성 (news_items, blog_posts, trend_reports)
  - [x] `save_news_items()` - 뉴스 벌크 저장 (중복 URL 스킵)
  - [x] `get_news_by_date_range()` - 기간별 뉴스 조회
  - [x] `get_news_by_category()` - 카테고리별 조회
  - [x] `save_blog_post()` / `get_blog_posts()` - 블로그 글 저장/조회
  - [x] `get_news_by_source()` - 소스별 조회
  - [x] `get_news_stats()` - 뉴스 통계 (소스별/카테고리별/언어별)

### 2-2. 임베딩 및 벡터DB
- [x] `app/core/services/embedding_service.py` - 듀얼 백엔드 임베딩 (Ollama + HuggingFace)
  - [x] `embed_text(text)` / `embed_text_sync()` → 벡터 반환
  - [x] `embed_batch(texts)` / `embed_batch_sync()` → 벡터 배치 반환
  - [x] `EMBEDDING_BACKEND` 환경변수로 백엔드 전환 (ollama/huggingface)
  - [x] HuggingFace Inference API 지원 (토큰별 벡터 mean pooling 포함)
- [x] `app/core/services/rag_service.py` - FAISS 벡터 검색 (VectorStore 클래스)
  - [x] `build_index(embeddings, metadata)` → FAISS 인덱스 빌드
  - [x] `search(query_embedding, top_k)` → 유사 뉴스 검색
  - [x] `find_duplicates(threshold)` → 중복 기사 탐지
  - [x] `save()` / `load()` → 인덱스 파일 저장/로드
- [x] `scripts/build_vector_db.py` - 벡터DB 빌드 스크립트
  - [x] SQLite 또는 JSON에서 뉴스 로드 → 임베딩 → FAISS 인덱스 저장
  - [x] `--from-json` 옵션 (JSON 파일 직접 빌드)
  - [x] `data/vector_db/faiss.index` + `metadata.json` 출력
  - [x] 중복 기사 자동 탐지 리포트

### 2-3. DB 테스트
- [x] `tests/test_database.py` - DB CRUD + 벡터 검색 통합 테스트 (10개 전부 통과)
  - [x] init_db, save/get news, 중복 URL 스킵, 기간/소스별 조회, 통계
  - [x] BlogPost 저장/조회
  - [x] VectorStore 빌드/검색/중복탐지/저장&로드

---

## Phase 3: LangGraph 5-Agent 워크플로우 구현 (3일) ✅ 완료

### 3-1. State 및 공통 서비스
- [x] `app/core/states/blog_state.py` - `BlogGeneratorState(TypedDict)` 정의
  - [x] date_range, blog_style, focus_categories (입력)
  - [x] raw_news, curated_news (수집)
  - [x] trend_analysis, top_topics (분석)
  - [x] blog_draft, blog_html, seo_metadata (생성)
  - [x] current_step, errors (상태)
- [x] `app/core/services/llm_service.py` - Ollama LLM 호출 서비스
  - [x] `generate(prompt, system_message)` → 텍스트 반환
  - [x] `generate_json(prompt)` → 구조화된 JSON 응답 반환 (코드블록/혼합텍스트 자동 추출)
  - [x] 타임아웃 설정 (300초)

### 3-2. Agent 1: NewsCollector
- [x] `app/core/agents/news_collector.py`
  - [x] COLLECTOR_REGISTRY에서 전체 소스 로드
  - [x] 각 수집기 병렬 실행 (`asyncio.gather`)
  - [x] 수집 결과 SQLite 저장 + `raw_news` State 업데이트
  - [x] 수집 실패 소스 에러 로깅 (전체 중단 방지)

### 3-3. Agent 2: NewsCurator
- [x] `app/core/agents/news_curator.py`
  - [x] 키워드 기반 카테고리 자동 분류 (7개 카테고리)
  - [x] LLM 보조 분류 + 영어 기사 한국어 요약 생성
  - [x] 점수 기반 상위 15~20건 선별 (score + 소스 다양성 가중치 + 한국어 보너스)
  - [x] LLM 실패 시 키워드 기반 fallback
  - [x] `curated_news` State 업데이트
- [x] `prompts/curator.txt` - 큐레이션 프롬프트 작성

### 3-4. Agent 3: TrendAnalyzer
- [x] `app/core/agents/trend_analyzer.py`
  - [x] 키워드 빈도 분석 (정규식 기반, 불용어 제거)
  - [x] LLM으로 토픽 클러스터링 (3~5개 핵심 토픽 도출)
  - [x] 토픽별 제목 + 요약 + 관련 기사 목록 생성
  - [x] LLM 실패 시 카테고리 기반 fallback 토픽 생성
  - [x] `trend_analysis`, `top_topics`, `keyword_frequencies` State 업데이트
- [x] `prompts/analyzer.txt` - 트렌드 분석 프롬프트 작성

### 3-5. Agent 4: BlogWriter
- [x] `app/core/agents/blog_writer.py`
  - [x] `blog_style.yaml` 로드하여 톤/형식 설정
  - [x] Few-shot 프롬프트: 샘플 블로그 글 참조 (writer.txt에 인라인)
  - [x] 제목 생성: `[AI 주간 동향] YYYY년 M월 N주차: 키워드1, 키워드2, 그리고 키워드3`
  - [x] 도입부 생성: 인사 + 주간 핵심 요약
  - [x] 본문 생성: 토픽별 섹션 (대분류 → 회사별 소제목 → 특징/성과/의미)
  - [x] 인라인 해시태그 삽입 (#회사명, #기술명)
  - [x] 마무리 생성: 감상 + 다음 주 예고
  - [x] `blog_title`, `blog_draft`, `blog_sections` State 업데이트
- [x] `prompts/writer.txt` - 블로그 작성 프롬프트 작성 (dayhyub 스타일 반영)

### 3-6. Agent 5: SEOOptimizer
- [x] `app/core/agents/seo_optimizer.py`
  - [x] LLM으로 네이버 SEO 키워드 추출 + 해시태그 생성 (10개, 한글 위주)
  - [x] 마크다운 → 네이버 블로그 HTML 변환 (LLM + fallback 기본 변환)
  - [x] 섹션 구분자 삽입, 소제목 볼드 처리, 인라인 해시태그 강조
  - [x] 해시태그 footer 자동 추가
  - [x] `blog_html`, `hashtags`, `seo_metadata` State 업데이트 + DB 저장
- [x] `prompts/seo.txt` - SEO 최적화 프롬프트 작성

### 3-7. 워크플로우 조립
- [x] `app/core/workflow/graph.py` - LangGraph 그래프 정의
  - [x] 5개 노드 등록 (collector → curator → analyzer → writer → seo)
  - [x] 조건부 에지 (각 단계 결과 없으면 조기 종료)
  - [x] `compile()` 및 `run_workflow()` 실행 함수

### 3-8. 워크플로우 테스트
- [x] `tests/test_agents.py` - 각 에이전트 단위 테스트 (22개 통과)
  - [x] LLM 서비스 JSON 추출 (5개)
  - [x] NewsCurator 키워드 분류/점수 (2개)
  - [x] TrendAnalyzer 키워드 추출/fallback (2개)
  - [x] BlogWriter 주차 계산/토픽 텍스트 (2개)
  - [x] SEOOptimizer HTML 변환/해시태그 (3개)
  - [x] 에이전트 노드 통합 테스트 - mock LLM (8개)
- [x] `tests/test_workflow.py` - 워크플로우 구조 테스트 (7개 통과)
  - [x] 그래프 노드 등록, 컴파일, 진입점 확인
  - [x] 조건부 에지 조기 종료 검증 (4개 분기점)

---

## Phase 4: Streamlit UI (2일) ✅ 완료

### 4-1. 메인 앱 및 공통
- [x] `streamlit_app/main.py` - 메인 페이지 (대시보드)
  - [x] 수집 현황 요약 (소스별/카테고리별 건수, 차트)
  - [x] 최근 생성된 블로그 글 목록 (expandable)
  - [x] 최근 수집된 뉴스 목록 (원문 링크 포함)
- [x] `streamlit_app/components/news_card.py` - 뉴스 카드/테이블 컴포넌트
  - [x] 제목, 출처, 점수, 카테고리, 언어 표시
  - [x] `render_news_card()` 카드 형태, `render_news_table()` 테이블 형태
  - [x] 원문 링크 버튼

### 4-2. 페이지 1: 트렌드 수집
- [x] `streamlit_app/pages/1_트렌드_수집.py`
  - [x] 수집 기간 선택 (date_input, 기본 최근 7일)
  - [x] 소스별 체크박스 (7개 소스 활성/비활성)
  - [x] "수집 시작" 버튼 → asyncio 병렬 수집 + 프로그레스 바
  - [x] 수집 결과 차트 (소스별 건수)
  - [x] 수집된 뉴스 목록 (필터: 소스, 카테고리)

### 4-3. 페이지 2: 트렌드 분석
- [x] `streamlit_app/pages/2_트렌드_분석.py`
  - [x] 키워드 빈도 차트 (bar chart, 상위 20개)
  - [x] 카테고리별 뉴스 분포 (bar chart + 비율 표시)
  - [x] 토픽 클러스터 시각화 (LLM 분석 or fallback 카테고리 기반)
  - [x] 토픽별 관련 뉴스 목록 (expandable + 테이블)

### 4-4. 페이지 3: 블로그 생성
- [x] `streamlit_app/pages/3_블로그_생성.py`
  - [x] "블로그 글 생성" 버튼 → 에이전트 순차 실행 (수집 건너뛰기 옵션)
  - [x] 생성 진행 상태 표시 (5단계 프로그레스 바)
  - [x] 생성된 글 미리보기 (마크다운/HTML/편집 탭)
  - [x] 인라인 편집 기능 (`st.text_area`)
  - [x] HTML 코드 복사 영역 (네이버 블로그 붙여넣기용)
  - [x] 이전 생성 글 히스토리 조회 (마크다운/HTML 탭)
- [x] `streamlit_app/components/blog_preview.py` - 블로그 미리보기 컴포넌트
  - [x] 마크다운/HTML/편집 3탭 구성
  - [x] 해시태그 표시 + HTML 코드 블록

### 4-5. 페이지 4: 스타일 설정
- [x] `streamlit_app/pages/4_스타일_설정.py`
  - [x] 톤 설정 (formality, ending_style, humor_level, enthusiasm)
  - [x] 포맷팅 설정 (emoji, hashtag_inline, bold, headers)
  - [x] 구조 설정 (제목 패턴, 도입부/마무리 스타일)
  - [x] SEO 설정 (해시태그 수, 언어 스타일)
  - [x] "저장" 버튼 → `blog_style.yaml` 업데이트
  - [x] 현재 설정 YAML 미리보기

---

## Phase 5: 블로그 스타일 학습 + SEO 최적화 (1일) ✅ 완료

### 5-1. 스타일 학습
- [x] `scripts/analyze_blog_style.py` - 블로그 스타일 분석 스크립트
  - [x] 입력: 파일 / 클립보드 / 대화형 입력
  - [x] LLM으로 톤, 형식, 구조, SEO, 샘플 분석
  - [x] 분석 결과 → `blog_style.yaml` 자동 병합 저장
- [x] BlogWriter 프롬프트에 Few-shot 샘플 반영
  - [x] `_build_fewshot_text()` — sample_posts에서 예시 텍스트 생성 후 프롬프트 주입
  - [x] 테스트 검증 완료

### 5-2. SEO 최적화 고도화
- [x] 네이버 블로그 HTML 포맷 최적화 (`_md_to_html_naver()`)
  - [x] `<div>` 기반 단락 (네이버 에디터 호환)
  - [x] `<span style="font-size:">` + `<strong>` 제목/소제목 처리
  - [x] 인라인 해시태그 `<strong>` 강조
  - [x] 섹션 구분선 삽입 (`──────────────────`)
  - [x] 링크 `target="_blank"` 추가
- [x] 해시태그 전략 (프롬프트에 명시)
  - [x] 메인 키워드 5개 + 롱테일 키워드 5개 조합
  - [x] 한글 위주, 영어 대문자 유지

### 5-3. 프롬프트 튜닝
- [x] `prompts/writer.txt` - 상세 스타일 규칙 8개 항목, 본문 예시 2개, 출력 지시 강화
- [x] `prompts/seo.txt` - 네이버 에디터 호환 HTML 변환 규칙 상세화, 해시태그 예시 추가
- [x] `app/core/services/quality_checker.py` - 생성 품질 체크리스트 (11개 항목)
  - [x] 제목 패턴, 키워드 3개, 도입부 인사, 섹션 구분, 인라인 해시태그
  - [x] 소제목 굵게, 마무리 섹션, 이모지 미사용, 분량, 해시태그 수, HTML 존재
  - [x] 점수 산출 (0~100점)
- [x] `tests/test_quality_checker.py` - 품질 체크 테스트 (9개 통과)

---

## Phase 6: 파일 내보내기 + API + 테스트 + 마무리 (1일) ✅ 완료

### 6-1. 발행 기능 (파일 내보내기 방식)
- [x] `app/publishers/file_exporter.py` - 블로그 글 파일 내보내기
  - [x] MD + HTML (전체 문서 + 네이버 붙여넣기용) + metadata.json + hashtags.txt 저장
  - [x] 출력 디렉토리: `data/blog_output/YYYY-MM-DD_제목/`
  - [x] `export_blog()` — 자동 내보내기
  - [x] `list_exported_blogs()` — 내보낸 블로그 목록 조회
- [x] `app/publishers/clipboard.py` - 클립보드 복사 기능
  - [x] `copy_to_clipboard()` / `copy_html_to_clipboard()` / `copy_hashtags_to_clipboard()`
  - [x] pyperclip 미설치 시 graceful fallback
- [x] SEO 최적화 노드에 파일 내보내기 자동 통합
  - [x] 블로그 생성 완료 시 자동으로 파일 저장

> **참고**: 네이버 블로그 API는 글쓰기를 지원하지 않으므로, 파일 내보내기 → 수동 검토 → 붙여넣기 방식으로 변경

### 6-2. 자동 수집 스케줄링
- [x] `app/scheduler.py` - APScheduler 기반 자동 수집
  - [x] 매일 KST 08:00 자동 뉴스 수집 (`CronTrigger`)
  - [x] `create_scheduler()` / `start_scheduler()` 함수
  - [x] FastAPI 시작 시 자동 스케줄러 등록

### 6-3. FastAPI 백엔드
- [x] `app/main.py` - FastAPI 앱 생성 (스케줄러 자동 시작)
- [x] `app/api/schemas.py` - 요청/응답 Pydantic 스키마
- [x] `app/api/routes.py` - REST API 엔드포인트
  - [x] `GET /api/health` - 헬스 체크
  - [x] `POST /api/collect` - 수집 실행
  - [x] `POST /api/generate` - 블로그 글 생성 (전체 워크플로우)
  - [x] `GET /api/blogs` - 내보낸 블로그 목록

### 6-4. 통합 테스트 및 마무리
- [x] `tests/test_publishers.py` - 파일 내보내기 + 클립보드 테스트 (10개 통과)
- [x] `tests/test_scheduler.py` - 스케줄러 테스트 (1개 통과)
- [x] `tests/test_api.py` - FastAPI API 테스트 (4개 통과)
- [x] 전체 테스트 통과: **88개 테스트 전부 통과** ✅
