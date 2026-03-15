"""데이터 모델 정의."""

from datetime import datetime

from pydantic import BaseModel, Field


class NewsItem(BaseModel):
    """수집된 뉴스 아이템."""

    source: str  # hackernews, geeknews, github, huggingface, techcrunch, yozm, google_trends
    title: str
    url: str = ""
    summary: str = ""
    category: str = ""  # ai_model, ai_agent, hardware, dev_tools, cloud, business, research
    score: float = 0.0  # 인기도/관심도 점수
    published_at: datetime = Field(default_factory=datetime.now)
    collected_at: datetime = Field(default_factory=datetime.now)
    tags: list[str] = Field(default_factory=list)
    language: str = "en"  # ko, en
    extra: dict = Field(default_factory=dict)  # 소스별 추가 데이터


class BlogPost(BaseModel):
    """생성된 블로그 글."""

    title: str
    content_markdown: str
    content_html: str = ""
    hashtags: list[str] = Field(default_factory=list)
    date_range_start: str = ""
    date_range_end: str = ""
    generated_at: datetime = Field(default_factory=datetime.now)


class TrendReport(BaseModel):
    """트렌드 분석 리포트."""

    date_range_start: str
    date_range_end: str
    top_topics: list[dict] = Field(default_factory=list)
    keyword_frequencies: dict = Field(default_factory=dict)
    category_distribution: dict = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=datetime.now)
