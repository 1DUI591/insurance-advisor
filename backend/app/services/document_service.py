"""文档业务逻辑：上传校验、落盘、删除"""

from __future__ import annotations

import asyncio
import uuid
from datetime import date
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import PROJECT_ROOT
from app.core.exceptions import BizException, ErrorCode
from app.models.document import Document, DocumentStatus
from app.models.document_status import InsuranceType
from app.rag.loader import SUPPORTED_FILE_TYPES
from app.rag.store import VectorStore
from app.repositories.document_repo import DocumentRepository
from app.repositories.parent_chunk_repo import ParentChunkRepository

UPLOAD_DIR = PROJECT_ROOT / "backend" / "data" / "uploads"
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB


def _fix_multipart_text(value: str) -> str:
    """修复 multipart 中文乱码：UTF-8/GBK 字节被按 latin-1 解码

    - 浏览器 FormData：UTF-8 字节
    - Windows Git Bash curl：命令行参数按系统 GBK 编码发送
    已正确解码的中文无法再按 latin-1 编码，原样返回。
    """
    if not value:
        return value
    try:
        raw = value.encode("latin-1")
    except UnicodeEncodeError:
        return value
    for encoding in ("utf-8", "gbk"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return value


class DocumentService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = DocumentRepository(session)
        self.parent_repo = ParentChunkRepository(session)

    async def create_document(
        self,
        file: UploadFile,
        insurance_type: str,
        product_name: str = "",
        clause_no: str = "",
        clause_version: str = "",
        effective_date: str = "",
        is_active: bool = True,
    ) -> Document:
        filename = _fix_multipart_text(file.filename or "unnamed")
        product_name = _fix_multipart_text(product_name)
        clause_no = _fix_multipart_text(clause_no)
        clause_version = _fix_multipart_text(clause_version)
        file_type = Path(filename).suffix.lower().lstrip(".")
        if file_type not in SUPPORTED_FILE_TYPES:
            raise BizException(ErrorCode.INVALID_FILE_TYPE, "仅支持 PDF / DOCX / PPTX 文件")
        if insurance_type not in InsuranceType.ALL:
            raise BizException(ErrorCode.VALIDATION_ERROR, "险种不合法")

        parsed_date: date | None = None
        if effective_date.strip():
            try:
                parsed_date = date.fromisoformat(effective_date.strip())
            except ValueError as exc:
                raise BizException(
                    ErrorCode.VALIDATION_ERROR, "生效日期格式应为 YYYY-MM-DD"
                ) from exc

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        stored_path = UPLOAD_DIR / f"{uuid.uuid4().hex}.{file_type}"

        size = 0
        with stored_path.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_FILE_SIZE:
                    output.close()
                    stored_path.unlink(missing_ok=True)
                    raise BizException(ErrorCode.FILE_TOO_LARGE, "文件大小超过 20MB 限制")
                output.write(chunk)

        if size == 0:
            stored_path.unlink(missing_ok=True)
            raise BizException(ErrorCode.VALIDATION_ERROR, "上传文件为空")

        document = Document(
            filename=filename,
            stored_path=str(stored_path),
            file_type=file_type,
            insurance_type=insurance_type,
            product_name=product_name.strip(),
            clause_no=clause_no.strip(),
            clause_version=clause_version.strip(),
            effective_date=parsed_date,
            is_active=is_active,
            status=DocumentStatus.PENDING,
        )
        return await self.repo.create(document)

    async def list_documents(self) -> list[Document]:
        return await self.repo.list_all()

    async def delete_document(self, document_id: int) -> None:
        document = await self.repo.get(document_id)
        if document is None:
            raise BizException(ErrorCode.NOT_FOUND, "文档不存在", status_code=404)

        # 先清理向量，避免业务记录删除后向量残留无法定位
        await asyncio.to_thread(VectorStore().delete_by_document, document_id)
        await self.parent_repo.delete_by_document(document_id)
        Path(document.stored_path).unlink(missing_ok=True)
        await self.repo.delete(document)
