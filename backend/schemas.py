from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class BrandRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    brand_name: str = Field(min_length=1, max_length=100)
    industry: str = Field(min_length=1, max_length=150)
    brand_description: str = Field(min_length=1, max_length=1000)
    target_audience: str = Field(min_length=1, max_length=300)
    marketing_goal: Literal['신규 고객 유입', '브랜드 인지도 향상', '제품 홍보', '매출 증가']
    channel: Literal['Instagram', 'X', 'YouTube Shorts', 'Blog']


class Source(BaseModel):
    source_id: str
    keyword: str
    title: str
    summary: str
    url: HttpUrl
    source: str
    published_at: Optional[datetime]
    collected_at: datetime


class Selection(BaseModel):
    source_id: str
    suitable: bool
    sensitive: bool
    relevance: str
    reason: str
    strategy: str
    content_format: str
    content_idea: str
    caption: str
    hashtags: list[str]


class AgentOutput(BaseModel):
    recommendations: list[Selection]


class Recommendation(BaseModel):
    evidence: Source
    relevance: str
    reason: str
    strategy: str
    content_format: str
    content_idea: str
    caption: str
    hashtags: list[str]


class RecommendResponse(BaseModel):
    recommendations: list[Recommendation]
    message: str
    warnings: list[str]
    collected_count: int
