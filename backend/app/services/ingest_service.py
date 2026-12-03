"""父子块知识库入库流水线：解析 → 切块 → 子块向量化入 Milvus、父块入 PostgreSQL"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from pathlib import Path

from app.core.config import get_settings
from app.models.base import async_session_factory
from app.models.document_status import DocumentStatus
from app.rag.embedding import EmbeddingClient
from app.rag.ids import new_child_id
from app.rag.loader import parse_document
from app.rag.splitter import extract_metadata, split_document
from app.rag.store import CONTENT_MAX_LENGTH, VectorStore
from app.repositories.document_repo import DocumentRepository
from app.repositories.parent_chunk_repo import ParentChunkRepository

logger = logging.getLogger(__name__)


async def run_ingest(document_id: int) -> None:
    """后台任务：独立数据库会话执行完整入库流程"""
    async with async_session_factory() as session:
        repo = DocumentRepository(session)
        document = await repo.get(document_id)
        if document is None:
            return

        try:
            settings = get_settings()

            # 1. 解析
            await repo.update_status(document_id, DocumentStatus.PARSING)
            markdown = await parse_document(Path(document.stored_path), document.file_type)
            if not markdown.strip():
                raise ValueError("解析结果为空")

            # 2. 元数据补全（上传表单优先，解析结果兜底）
            await repo.update_status(document_id, DocumentStatus.CHUNKING)
            extracted = extract_metadata(markdown)
            await repo.update_metadata(
                document_id,
                product_name=document.product_name or extracted["product_name"],
                clause_no=document.clause_no or extracted["clause_no"],
                clause_version=document.clause_version or extracted["clause_version"],
                effective_date=document.effective_date or extracted["effective_date"],
            )

            # 3. 结构感知切分：父块入 PG，子块待向量化
            parents = split_document(markdown, settings.chunk_size, settings.chunk_overlap)
            if not parents:
                raise ValueError("切块结果为空")
            parent_rows = await ParentChunkRepository(session).bulk_create(document_id, parents)

            # 4. 子块向量化并写入 Milvus
            await repo.update_status(document_id, DocumentStatus.EMBEDDING)
            child_refs: list[tuple[int, int, str]] = []
            for parent_row, parent in zip(parent_rows, parents, strict=True):
                for child_index, child_text in enumerate(parent.children):
                    child_refs.append((parent_row.id, child_index, child_text))
            if not child_refs:
                raise ValueError("子块为空")

            embedder = EmbeddingClient(settings)
            vectors = await embedder.embed_texts([text for _, _, text in child_refs])

            document = await repo.get(document_id)
            effective_date = (
                document.effective_date.isoformat() if document.effective_date else ""
            )
            created_at = datetime.now().isoformat(timespec="seconds")
            rows = [
                {
                    "id": new_child_id(),
                    "parent_chunk_id": parent_id,
                    "document_id": document_id,
                    "chunk_index": child_index,
                    "content": text[:CONTENT_MAX_LENGTH],
                    "dense_vector": vector,
                    "product_name": (document.product_name or "")[:255],
                    "clause_no": (document.clause_no or "")[:64],
                    "clause_version": (document.clause_version or "")[:64],
                    "effective_date": effective_date,
                    "is_active": document.is_active,
                    "created_at": created_at,
                }
                for (parent_id, child_index, text), vector in zip(
                    child_refs, vectors, strict=True
                )
            ]

            vector_store = VectorStore()
            await asyncio.to_thread(vector_store.ensure_collections)
            for start in range(0, len(rows), 100):
                await asyncio.to_thread(
                    vector_store.insert_children,
                    document.insurance_type,
                    rows[start : start + 100],
                )

            await repo.mark_done(document_id, len(parents))
            logger.info(
                "文档 %s 入库完成：父块 %s，子块 %s", document_id, len(parents), len(rows)
            )
        except Exception as exc:
            logger.exception("文档 %s 入库失败", document_id)
            await repo.update_status(document_id, DocumentStatus.FAILED, str(exc)[:1000])
