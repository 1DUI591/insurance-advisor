"""Milvus 向量库封装：按险种分 Collection、BM25 稀疏 + 稠密双路混合检索（RRF）"""

from __future__ import annotations

import logging
from typing import Any

from pymilvus import (
    AnnSearchRequest,
    DataType,
    Function,
    FunctionType,
    MilvusClient,
    RRFRanker,
)

from app.core.config import get_settings
from app.models.document_status import InsuranceType

logger = logging.getLogger(__name__)

# 险种 -> Collection 映射
INSURANCE_COLLECTIONS: dict[str, str] = {
    InsuranceType.LIFE: "insurance_life",
    InsuranceType.CRITICAL: "insurance_critical",
    InsuranceType.MEDICAL: "insurance_medical",
    InsuranceType.ACCIDENT: "insurance_accident",
}

CONTENT_MAX_LENGTH = 8000
OUTPUT_FIELDS = [
    "parent_chunk_id",
    "document_id",
    "chunk_index",
    "content",
    "product_name",
    "clause_no",
    "clause_version",
    "effective_date",
    "is_active",
]


class VectorStore:
    """同步 Milvus 客户端封装；异步上下文由调用方用 asyncio.to_thread 包装"""

    def __init__(self, host: str | None = None, port: int | None = None):
        settings = get_settings()
        host = host or settings.milvus_host
        port = port or settings.milvus_port
        self._uri = f"http://{host}:{port}"
        self._dim = settings.embedding_dim
        self._client: MilvusClient | None = None

    @property
    def client(self) -> MilvusClient:
        if self._client is None:
            self._client = MilvusClient(uri=self._uri)
        return self._client

    def ensure_collections(self) -> None:
        """启动时校验/创建四个险种 Collection（含稠密与 BM25 稀疏索引）"""
        for collection in INSURANCE_COLLECTIONS.values():
            if self.client.has_collection(collection):
                continue
            self._create_collection(collection)
            logger.info("已创建 Milvus Collection: %s", collection)

    def _create_collection(self, collection: str) -> None:
        schema = self.client.create_schema(auto_id=False, enable_dynamic_field=False)
        schema.add_field(field_name="id", datatype=DataType.VARCHAR, is_primary=True, max_length=64)
        schema.add_field(field_name="parent_chunk_id", datatype=DataType.INT64)
        schema.add_field(field_name="document_id", datatype=DataType.INT64)
        schema.add_field(field_name="chunk_index", datatype=DataType.INT64)
        # BM25 Function 要求输入字段开启分词器；中文条款使用 chinese 分词
        schema.add_field(
            field_name="content",
            datatype=DataType.VARCHAR,
            max_length=CONTENT_MAX_LENGTH,
            enable_analyzer=True,
            analyzer_params={"type": "chinese"},
        )
        schema.add_field(field_name="dense_vector", datatype=DataType.FLOAT_VECTOR, dim=self._dim)
        schema.add_field(field_name="sparse_vector", datatype=DataType.SPARSE_FLOAT_VECTOR)
        schema.add_field(field_name="product_name", datatype=DataType.VARCHAR, max_length=255)
        schema.add_field(field_name="clause_no", datatype=DataType.VARCHAR, max_length=64)
        schema.add_field(field_name="clause_version", datatype=DataType.VARCHAR, max_length=64)
        schema.add_field(field_name="effective_date", datatype=DataType.VARCHAR, max_length=32)
        schema.add_field(field_name="is_active", datatype=DataType.BOOL)
        schema.add_field(field_name="created_at", datatype=DataType.VARCHAR, max_length=64)

        # BM25 稀疏向量由 Milvus 服务端根据 content 生成，无需本地模型
        schema.add_function(
            Function(
                name="content_bm25",
                function_type=FunctionType.BM25,
                input_field_names=["content"],
                output_field_names=["sparse_vector"],
            )
        )

        index_params = self.client.prepare_index_params()
        index_params.add_index(
            field_name="dense_vector",
            index_type="HNSW",
            metric_type="COSINE",
            params={"M": 16, "efConstruction": 200},
        )
        index_params.add_index(
            field_name="sparse_vector",
            index_type="SPARSE_INVERTED_INDEX",
            metric_type="BM25",
        )

        self.client.create_collection(
            collection_name=collection,
            schema=schema,
            index_params=index_params,
        )

    def insert_children(self, insurance_type: str, rows: list[dict[str, Any]]) -> None:
        """写入子块（dense_vector 由外部提供，sparse_vector 由 Milvus 生成）"""
        if not rows:
            return
        collection = INSURANCE_COLLECTIONS[insurance_type]
        self.ensure_collections()
        self.client.insert(collection_name=collection, data=rows)

    def delete_by_document(self, document_id: int) -> None:
        """删除文档在所有 Collection 中的子块"""
        for collection in INSURANCE_COLLECTIONS.values():
            if not self.client.has_collection(collection):
                continue
            self.client.delete(
                collection_name=collection, filter=f"document_id == {document_id}"
            )

    def hybrid_search(
        self,
        insurance_types: list[str],
        dense_vector: list[float],
        query_text: str,
        top_k: int = 10,
        active_only: bool = True,
    ) -> list[dict[str, Any]]:
        """稠密 + BM25 稀疏双路检索，RRF 融合；跨险种检索时合并后按分数排序"""
        expr = "is_active == true" if active_only else None
        merged: list[dict[str, Any]] = []

        for insurance_type in insurance_types:
            collection = INSURANCE_COLLECTIONS.get(insurance_type)
            if not collection or not self.client.has_collection(collection):
                continue

            dense_request = AnnSearchRequest(
                data=[dense_vector],
                anns_field="dense_vector",
                param={"metric_type": "COSINE"},
                limit=top_k,
                expr=expr,
            )
            sparse_request = AnnSearchRequest(
                data=[query_text],
                anns_field="sparse_vector",
                param={"metric_type": "BM25"},
                limit=top_k,
                expr=expr,
            )

            try:
                results = self.client.hybrid_search(
                    collection_name=collection,
                    reqs=[dense_request, sparse_request],
                    ranker=RRFRanker(60),
                    limit=top_k,
                    output_fields=OUTPUT_FIELDS,
                )
            except Exception:
                logger.warning("Collection %s 混合检索失败", collection, exc_info=True)
                continue

            if not results:
                continue
            for hit in results[0]:
                entity = hit.get("entity") or {}
                merged.append(
                    {
                        "collection": collection,
                        "child_id": hit.get("id"),
                        "score": float(hit.get("distance", 0.0)),
                        "parent_chunk_id": entity.get("parent_chunk_id"),
                        "document_id": entity.get("document_id"),
                        "chunk_index": entity.get("chunk_index"),
                        "content": entity.get("content", ""),
                        "product_name": entity.get("product_name", ""),
                        "clause_no": entity.get("clause_no", ""),
                        "clause_version": entity.get("clause_version", ""),
                        "effective_date": entity.get("effective_date", ""),
                        "is_active": entity.get("is_active", True),
                    }
                )

        merged.sort(key=lambda item: item["score"], reverse=True)
        return merged[:top_k]
