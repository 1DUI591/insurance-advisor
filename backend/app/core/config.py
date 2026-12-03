"""应用配置：全部从 .env 读取，模型名与端点不在代码中写死"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# config.py -> core -> app -> backend -> insurance-advisor
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "保险顾问"
    debug: bool = False

    # PostgreSQL
    database_url: str = (
        "postgresql+asyncpg://insurance:insurance123@localhost:5433/insurance_advisor"
    )

    # Milvus
    milvus_host: str = "localhost"
    milvus_port: int = 19530

    # MinerU 文档解析服务（自建服务无需 Key；配置后以 Bearer 方式携带）
    mineru_api_url: str = "http://localhost:8000"
    mineru_api_key: str = ""

    # 对话模型（OpenAI 兼容）
    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    # 低延迟模型：用于意图/槽位/生成等实时链路（推理型模型会显著增加响应时间）
    # 留空则回退到 LLM_MODEL
    llm_fast_model: str = "deepseek-chat"

    # 向量模型（BGE-M3）
    embedding_base_url: str = "https://api.siliconflow.cn/v1"
    embedding_api_key: str = ""
    embedding_model: str = "BAAI/bge-m3"
    embedding_dim: int = 1024

    # 重排模型（BGE-Reranker）
    rerank_base_url: str = "https://api.siliconflow.cn/v1"
    rerank_api_key: str = ""
    rerank_model: str = "BAAI/bge-reranker-v2-m3"

    # MCP 外部工具（JSON 数组字符串，如 [{"name":..., "url":...}]）
    mcp_servers_json: str = "[]"

    # 认证（本地开发默认密钥，生产环境请通过 AUTH_SECRET 覆盖）
    auth_secret: str = "insurance-advisor-dev-secret-change-me"
    token_expire_minutes: int = 60 * 24 * 7

    # 检索参数（阈值需与 Reranker 模型的分数量级匹配）
    retriever_top_k: int = 10
    rerank_top_n: int = 5
    relevance_threshold: float = 0.1

    # 切块参数
    chunk_size: int = 400
    chunk_overlap: int = 80


@lru_cache
def get_settings() -> Settings:
    return Settings()
