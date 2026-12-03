"""BGE-Reranker 交叉编码重排客户端"""

from __future__ import annotations

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import BizException, ErrorCode


class Reranker:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    async def rerank(self, query: str, documents: list[str], top_n: int = 5) -> list[dict]:
        """返回 [{"index": 原始下标, "score": 相关性分数}]，按分数降序"""
        if not documents:
            return []
        if not self.settings.rerank_api_key:
            raise BizException(
                ErrorCode.RERANK_ERROR,
                "未配置 RERANK_API_KEY，请在 .env 中填写后重启服务",
            )

        url = f"{self.settings.rerank_base_url.rstrip('/')}/rerank"
        headers = {"Authorization": f"Bearer {self.settings.rerank_api_key}"}
        payload = {
            "model": self.settings.rerank_model,
            "query": query,
            "documents": documents,
            "top_n": min(top_n, len(documents)),
            "return_documents": False,
        }

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise BizException(
                ErrorCode.RERANK_ERROR, f"重排请求失败: {exc}"
            ) from exc

        if resp.status_code != 200:
            raise BizException(
                ErrorCode.RERANK_ERROR,
                f"重排失败: HTTP {resp.status_code} {resp.text[:200]}",
            )

        results = resp.json().get("results", [])
        return [
            {"index": item.get("index", 0), "score": float(item.get("relevance_score", 0.0))}
            for item in sorted(results, key=lambda item: item.get("index", 0))
        ]
