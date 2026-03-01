"""
FastAPI application for SearchLLM-Exp.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging
import httpx

from .models import SearchRequest, SearchResponse, SourceItem
from .search import fetch_bing_results, rerank_results, generate_answer

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="SearchLLM-Exp",
    description="实验性 LLM 搜索工具 API",
    version="1.0.0"
)

# 配置 CORS（允许前端访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """健康检查端点."""
    return {"status": "ok", "message": "SearchLLM-Exp API is running"}


@app.get("/models/default")
async def get_default_model():
    """
    查询本地 Ollama 服务，返回第一个可用的模型名称。
    若失败或无模型，返回空字符串。
    """
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get("http://localhost:11434/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                if data.get("models") and len(data["models"]) > 0:
                    return {"model_name": data["models"][0]["name"]}
    except Exception:
        pass
    return {"model_name": ""}


@app.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """
    搜索端点：执行搜索、重排序、生成答案的完整流程.

    Args:
        request: 搜索请求，包含查询、历史、配置等

    Returns:
        SearchResponse: 包含答案和来源链接
    """
    try:
        logger.info(f"收到搜索请求: {request.query}")

        # 1. 抓取 Bing 搜索结果
        logger.info(f"正在抓取 {request.fetch_count} 条搜索结果...")
        results = await fetch_bing_results(request.query, request.fetch_count)

        if not results:
            logger.warning("未获取到搜索结果")
            return SearchResponse(
                answer="抱歉，未能获取到相关搜索结果。请尝试更换关键词或稍后重试。",
                sources=[]
            )

        # 2. 语义重排序
        logger.info(f"正在重排序，保留前 {request.rerank_top_k} 条...")
        reranked = rerank_results(request.query, results, request.rerank_top_k)

        if not reranked:
            logger.warning("重排序后无结果")
            return SearchResponse(
                answer="抱歉，未能找到与您查询相关的内容。",
                sources=[]
            )

        # 3. 生成答案
        logger.info("正在生成答案...")
        answer = generate_answer(
            query=request.query,
            contexts=reranked,
            history=request.history,
            base_url=request.openai_base_url,
            api_key=request.openai_api_key,
            model_name=request.model_name,
            temperature=request.temperature,
            max_tokens=request.max_tokens
        )

        # 4. 提取来源链接（包含标题和 URL）
        sources = [
            SourceItem(title=r['title'], url=r['link'])
            for r in reranked
        ]

        logger.info("搜索完成")
        return SearchResponse(answer=answer, sources=sources)

    except Exception as e:
        logger.error(f"搜索过程中发生错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
