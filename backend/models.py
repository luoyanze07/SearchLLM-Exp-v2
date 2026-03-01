"""
Pydantic models for API request and response.
"""
from pydantic import BaseModel
from typing import List, Optional


class SearchRequest(BaseModel):
    """Search request model."""
    query: str
    history: List[dict] = []          # 对话历史
    fetch_count: int = 10
    rerank_top_k: int = 5
    openai_base_url: str = "http://localhost:11434/v1"
    openai_api_key: Optional[str] = None
    model_name: str                    # 必填，前端保证非空
    temperature: float = 0.7
    max_tokens: Optional[int] = 2048   # 最大生成令牌数


class SourceItem(BaseModel):
    """Source item model."""
    title: str
    url: str


class SearchResponse(BaseModel):
    """Search response model."""
    answer: str
    sources: List[SourceItem]
