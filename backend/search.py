"""
Core search logic: fetch, rerank, and generate answer.
"""
import os
import asyncio
from typing import List, Dict, Optional
from urllib.parse import quote
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
import numpy as np
from model2vec import StaticModel
from openai import OpenAI

# 构建本地模型路径（相对于当前文件的位置）
MODEL_PATH = Path(__file__).parent.parent / "models" / "potion-base-8M"

# 全局加载 Model2Vec 模型（只加载一次）
_model = None


def get_model():
    """获取或初始化 Model2Vec 模型（懒加载）."""
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"本地模型未找到，请确保模型文件放置在 {MODEL_PATH} 目录下")
        try:
            print(f"正在从本地路径加载 Model2Vec 模型: {MODEL_PATH}")
            _model = StaticModel.from_pretrained(str(MODEL_PATH))
            print("Model2Vec 模型加载完成")
        except Exception as e:
            print(f"加载 Model2Vec 模型失败: {e}")
            raise
    return _model


async def fetch_bing_results(query: str, fetch_count: int) -> List[Dict]:
    """
    从 Bing 搜索引擎抓取搜索结果.

    Args:
        query: 搜索查询字符串
        fetch_count: 需要抓取的结果数量

    Returns:
        包含标题、链接、摘要的字典列表
    """
    url = f"https://www.bing.com/search?q={quote(query)}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }

    results = []
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url, headers=headers, follow_redirects=True)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Bing 搜索结果通常在 li.b_algo 中
            search_items = soup.select("li.b_algo")

            for item in search_items[:fetch_count]:
                try:
                    # 提取标题和链接
                    title_elem = item.select_one("h2 a")
                    if not title_elem:
                        continue

                    title = title_elem.get_text(strip=True)
                    link = title_elem.get("href", "")

                    # 提取摘要
                    snippet_elem = item.select_one("p, .b_caption p, .b_algoSlug")
                    snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""

                    if title and link:
                        results.append({
                            "title": title,
                            "link": link,
                            "snippet": snippet
                        })
                except Exception as e:
                    print(f"解析搜索结果项失败: {e}")
                    continue

            # 控制请求频率
            await asyncio.sleep(1)

    except httpx.HTTPError as e:
        print(f"HTTP 请求错误: {e}")
    except Exception as e:
        print(f"抓取 Bing 结果时发生错误: {e}")

    print(f"成功抓取 {len(results)} 条搜索结果")
    return results


def rerank_results(query: str, results: List[Dict], top_k: int) -> List[Dict]:
    """
    使用 Model2Vec 对搜索结果进行语义重排序.

    Args:
        query: 用户查询
        results: 搜索结果列表
        top_k: 返回的前 k 个结果

    Returns:
        重排序后的前 top_k 个结果
    """
    if not results:
        return []

    model = get_model()

    # 获取查询和摘要的向量
    snippets = [r.get("snippet", "") for r in results]
    all_texts = [query] + snippets

    # 编码为向量
    embeddings = model.encode(all_texts)

    # 计算查询与每个摘要的相似度（点积）
    query_embedding = embeddings[0]
    snippet_embeddings = embeddings[1:]

    # 计算点积相似度
    similarities = np.dot(snippet_embeddings, query_embedding)

    # 按相似度排序
    sorted_indices = np.argsort(similarities)[::-1]

    # 返回前 top_k 个结果
    reranked = [results[i] for i in sorted_indices[:top_k]]

    print(f"重排序完成，返回前 {len(reranked)} 条结果")
    return reranked


def generate_answer(
    query: str,
    contexts: List[Dict],
    history: List[Dict],
    base_url: str,
    api_key: Optional[str],
    model_name: str,
    temperature: float,
    max_tokens: int = 2048
) -> str:
    """
    使用 LLM 生成综合性答案.

    Args:
        query: 用户查询
        contexts: 重排序后的上下文（搜索结果）
        history: 对话历史
        base_url: OpenAI 兼容 API 的基础 URL
        api_key: API 密钥
        model_name: 模型名称
        temperature: 生成温度
        max_tokens: 最大生成令牌数

    Returns:
        生成的答案文本
    """
    # 处理空 API Key
    if not api_key or api_key.strip() == "":
        api_key = "ollama"

    # 初始化 OpenAI 客户端
    client = OpenAI(
        base_url=base_url,
        api_key=api_key
    )

    # 构建上下文
    context_text = ""
    for i, ctx in enumerate(contexts, 1):
        context_text += f"[{i}] 标题: {ctx.get('title', 'N/A')}\n"
        context_text += f"    摘要: {ctx.get('snippet', 'N/A')}\n"
        context_text += f"    链接: {ctx.get('link', 'N/A')}\n\n"

    # 构建 system prompt
    system_prompt = """你是一个智能搜索助手。请根据提供的搜索结果，为用户的问题生成一个综合性、准确的回答。

要求：
1. 回答应该综合多个来源的信息，不要只依赖单一来源
2. 在回答中使用 [1][2] 等标记引用对应的来源
3. 如果搜索结果不足以回答问题，请诚实说明
4. 回答应该清晰、有条理
5. 如果有思考过程，请用 <think>...</think> 标签包裹，然后在后面给出最终回答"""

    # 构建用户消息
    user_message = f"""请根据以下搜索结果回答问题。

搜索结果：
{context_text}

用户问题：{query}

请给出综合性回答，并在适当位置标注来源引用（如 [1][2]）。"""

    # 构建消息列表
    messages = [{"role": "system", "content": system_prompt}]

    # 添加对话历史
    for msg in history:
        messages.append({
            "role": msg.get("role", "user"),
            "content": msg.get("content", "")
        })

    # 添加当前问题
    messages.append({"role": "user", "content": user_message})

    try:
        print(f"正在调用 LLM ({model_name}) 生成答案...")
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )

        answer = response.choices[0].message.content
        print("答案生成完成")
        return answer

    except Exception as e:
        print(f"LLM 调用失败: {e}")
        raise Exception(f"生成答案时发生错误: {str(e)}")
