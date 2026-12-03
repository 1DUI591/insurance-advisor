"""文档管理路由"""

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db_session
from app.core.response import ok
from app.schemas.document import DocumentOut
from app.services.document_service import DocumentService
from app.services.ingest_service import run_ingest

router = APIRouter(prefix="/api/documents", tags=["文档管理"])


@router.post("")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    insurance_type: str = Form(...),
    product_name: str = Form(""),
    clause_no: str = Form(""),
    clause_version: str = Form(""),
    effective_date: str = Form(""),
    is_active: bool = Form(True),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    service = DocumentService(session)
    document = await service.create_document(
        file=file,
        insurance_type=insurance_type,
        product_name=product_name,
        clause_no=clause_no,
        clause_version=clause_version,
        effective_date=effective_date,
        is_active=is_active,
    )
    # 响应返回后异步执行解析/切块/向量化
    background_tasks.add_task(run_ingest, document.id)
    return ok(DocumentOut.model_validate(document).model_dump(mode="json"))


@router.get("")
async def list_documents(session: AsyncSession = Depends(get_db_session)) -> dict:
    service = DocumentService(session)
    documents = await service.list_documents()
    return ok([DocumentOut.model_validate(item).model_dump(mode="json") for item in documents])


@router.delete("/{document_id}")
async def delete_document(
    document_id: int, session: AsyncSession = Depends(get_db_session)
) -> dict:
    service = DocumentService(session)
    await service.delete_document(document_id)
    return ok({"id": document_id})
