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
    model_config = ConfigDict(extra="forbid", strict=True)
    source_id: str = Field(description="실제 제공된 source_id를 그대로 반환. 번역하거나 변경하지 않음.")
    suitable: bool = Field(description="브랜드와 직접 관련이 충분한지 여부.")
    sensitive: bool = Field(description="마케팅에 부적절하거나 민감한 주제인지 여부.")
    relevance: str = Field(description="브랜드와의 관련성을 자연스러운 한국어로 설명. 영어 문장 금지.")
    reason: str = Field(description="제한된 RSS 제목·설명에서 확인한 선정 이유를 한국어로 작성. 기사 전문을 읽었다고 주장하지 않음.")
    strategy: str = Field(description="실행 가능한 전략을 한국어로 작성. 미확정 제품·가격·할인·예약 기능은 존재하는 사실이 아닌 검토할 제안으로 명시.")
    content_format: str = Field(description="선택 채널에 적합한 콘텐츠 형식을 한국어로 작성. Instagram Reels 등 통용되는 형식·플랫폼 이름은 허용.")
    content_idea: str = Field(description="콘텐츠 아이디어를 한국어로 작성. 미확정 사항은 제안으로 명시하고 플랫폼 기능을 지어내지 않음.")
    caption: str = Field(description="자연스러운 한국어 게시 문구. 브랜드 입력에 명시된 실제 정보만 확정 사실로 사용. 제공되지 않은 제품·가격·혜택·예약을 이미 존재한다고 단정하지 않음. 미확정 정보가 많으면 구체적 혜택 없는 일반 브랜드 홍보 문구로 작성. 필요한 미확정 정보는 [판매 확정 제품명], [확정 할인율] 같은 수정 가능한 대괄호 자리표시자로 작성. 영어 문장 금지.")
    hashtags: list[str] = Field(description="실제 게시할 한국어 중심 해시태그 목록. 각 항목에 #을 한 번 붙이고 중복 제거. 브랜드명·SNS 등 고유명사와 통용 영문 용어만 예외로 허용.")


class AgentOutput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    recommendations: list[Selection] = Field(description="관련성 있는 추천 최대 3개. 사용자 노출 생성 텍스트는 모두 자연스러운 한국어. 적합한 근거가 없으면 빈 배열.")


class Recommendation(BaseModel):
    evidence: Source
    relevance: str
    reason: str
    strategy: str
    content_format: str
    content_idea: str
    caption: str
    hashtags: list[str]

    caption_status: Literal['original', 'replaced', 'unavailable'] = 'original'
    caption_notice: Optional[str] = None


class RecommendResponse(BaseModel):
    recommendations: list[Recommendation]
    message: str
    warnings: list[str]
    collected_count: int
