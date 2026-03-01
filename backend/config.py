"""
Configuration settings for SearchLLM-Exp backend.
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# API 配置
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# 默认 OpenAI 配置
DEFAULT_OPENAI_BASE_URL = os.getenv("DEFAULT_OPENAI_BASE_URL", "http://localhost:11434/v1")
DEFAULT_OPENAI_API_KEY = os.getenv("DEFAULT_OPENAI_API_KEY", "")
DEFAULT_MODEL_NAME = os.getenv("DEFAULT_MODEL_NAME", "gpt-3.5-turbo")

# 搜索配置
DEFAULT_FETCH_COUNT = int(os.getenv("DEFAULT_FETCH_COUNT", "10"))
DEFAULT_RERANK_TOP_K = int(os.getenv("DEFAULT_RERANK_TOP_K", "5"))

# Model2Vec 配置
MODEL2VEC_MODEL = os.getenv("MODEL2VEC_MODEL", "minishlab/potion-base-8M")
HF_ENDPOINT = os.getenv("HF_ENDPOINT", "https://hf-mirror.com")
