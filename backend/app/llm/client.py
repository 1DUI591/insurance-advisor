"""对话模型客户端封装（OpenAI 兼容接口，模型与端点来自 .env）"""

from langchain_openai import ChatOpenAI

from app.core.config import get_settings


def get_llm(
    temperature: float = 0.2,
    streaming: bool = False,
    max_tokens: int | None = None,
) -> ChatOpenAI:
    settings = get_settings()
    # 优先使用低延迟模型；LLM_FAST_MODEL 留空时回退到 LLM_MODEL
    model = settings.llm_fast_model or settings.llm_model
    # 未配置 Key 时使用占位符，保证应用可启动；实际调用会失败并走降级/报错路径
    api_key = settings.llm_api_key or "sk-not-configured"
    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url=settings.llm_base_url,
        temperature=temperature,
        streaming=streaming,
        max_tokens=max_tokens,
        timeout=30,
        max_retries=0,
    )
