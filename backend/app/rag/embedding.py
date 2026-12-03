"""BGE-M3 稠密向量化客户端（OpenAI 兼容 /embeddings 接口）"""

from __future__ import annotations

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import BizException, ErrorCode


class EmbeddingClient:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    async def embed_texts(self, texts: list[str], batch_size: int = 16) -> list[list[float]]:
        if not texts:
            return []

        vectors: list[list[float]] = []
        async with httpx.AsyncClient(timeout=60) as client:
            for start in range(0, len(texts), batch_size):
                vectors.extend(await self._embed_batch(client, texts[start : start + batch_size]))
        return vectors

    async def embed_query(self, text: str) -> list[float]:
        vectors = await self.embed_texts([text])
        if not vectors:
            raise BizException(ErrorCode.EMBEDDING_ERROR, "向量化结果为空")
        return vectors[0]

    async def _embed_batch(self, client: httpx.AsyncClient, texts: list[str]) -> list[list[float]]:
        if not self.settings.embedding_api_key:
            raise BizException(
                ErrorCode.EMBEDDING_ERROR,
                "未配置 EMBEDDING_API_KEY，请在 .env 中填写后重启服务",
            )
        url = f"{self.settings.embedding_base_url.rstrip('/')}/embeddings"
        headers = {"Authorization": f"Bearer {self.settings.embedding_api_key}"}
        payload = {
            "model": self.settings.embedding_model,
            "input": texts,
            "encoding_format": "float",
        }

        try:
            resp = await client.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise BizException(
                ErrorCode.EMBEDDING_ERROR, f"向量化请求失败: {exc}"
            ) from exc

        if resp.status_code != 200:
            raise BizException(
                ErrorCode.EMBEDDING_ERROR,
                f"向量化失败: HTTP {resp.status_code} {resp.text[:200]}",
            )

        data = resp.json()
        items = sorted(data.get("data", []), key=lambda item: item.get("index", 0))
        return [item["embedding"] for item in items]
