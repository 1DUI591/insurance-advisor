"""文档数据访问"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document


class DocumentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, document: Document) -> Document:
        self.session.add(document)
        await self.session.commit()
        await self.session.refresh(document)
        return document

    async def get(self, document_id: int) -> Document | None:
        return await self.session.get(Document, document_id)

    async def list_all(self) -> list[Document]:
        result = await self.session.execute(select(Document).order_by(Document.id.desc()))
        return list(result.scalars().all())

    async def update_status(
        self, document_id: int, status: str, error_message: str | None = None
    ) -> None:
        document = await self.session.get(Document, document_id)
        if document is None:
            return
        document.status = status
        if error_message is not None:
            document.error_message = error_message
        await self.session.commit()

    async def mark_done(self, document_id: int, parent_chunk_count: int) -> None:
        document = await self.session.get(Document, document_id)
        if document is None:
            return
        document.status = "done"
        document.parent_chunk_count = parent_chunk_count
        document.error_message = None
        await self.session.commit()

    async def update_metadata(self, document_id: int, **fields) -> None:
        document = await self.session.get(Document, document_id)
        if document is None:
            return
        for key, value in fields.items():
            if value is not None and hasattr(document, key):
                setattr(document, key, value)
        await self.session.commit()

    async def delete(self, document: Document) -> None:
        await self.session.delete(document)
        await self.session.commit()
