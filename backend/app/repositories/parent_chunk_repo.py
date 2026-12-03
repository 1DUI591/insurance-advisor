"""父块数据访问"""

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.parent_chunk import ParentChunk
from app.rag.splitter import ParentChunk as ParentChunkData


class ParentChunkRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def bulk_create(
        self, document_id: int, chunks: list[ParentChunkData]
    ) -> list[ParentChunk]:
        items = [
            ParentChunk(
                document_id=document_id,
                chunk_index=chunk.index,
                heading=chunk.heading,
                content=chunk.content,
            )
            for chunk in chunks
        ]
        self.session.add_all(items)
        await self.session.flush()
        await self.session.commit()
        return items

    async def get_by_ids(self, ids: list[int]) -> dict[int, ParentChunk]:
        if not ids:
            return {}
        result = await self.session.execute(select(ParentChunk).where(ParentChunk.id.in_(ids)))
        return {item.id: item for item in result.scalars().all()}

    async def delete_by_document(self, document_id: int) -> None:
        await self.session.execute(
            delete(ParentChunk).where(ParentChunk.document_id == document_id)
        )
        await self.session.commit()
