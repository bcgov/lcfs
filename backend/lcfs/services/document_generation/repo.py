from typing import Optional

from fastapi import Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.document import (
    Document,
    GeneratedDocument,
    GeneratedDocumentFile,
    GeneratedDocumentStatusEnum,
)
from lcfs.web.core.decorators import repo_handler


class GeneratedDocumentRepository:
    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    @repo_handler
    async def get_by_id(
        self, generated_document_id: int, *, for_update: bool = False
    ) -> Optional[GeneratedDocument]:
        query = select(GeneratedDocument).where(
            GeneratedDocument.generated_document_id == generated_document_id
        )
        if for_update:
            query = query.with_for_update()
        return await self.db.scalar(query)

    @repo_handler
    async def get_current(
        self,
        document_type: str,
        parent_type: str,
        parent_id: int,
        *,
        for_update: bool = False,
    ) -> Optional[GeneratedDocument]:
        query = select(GeneratedDocument).where(
            GeneratedDocument.document_type == document_type,
            GeneratedDocument.parent_type == parent_type,
            GeneratedDocument.parent_id == parent_id,
            GeneratedDocument.status == GeneratedDocumentStatusEnum.current,
        )
        if for_update:
            query = query.with_for_update()
        return await self.db.scalar(query)

    @repo_handler
    async def latest_version(
        self, document_type: str, parent_type: str, parent_id: int
    ) -> int:
        version = await self.db.scalar(
            select(func.max(GeneratedDocument.version)).where(
                GeneratedDocument.document_type == document_type,
                GeneratedDocument.parent_type == parent_type,
                GeneratedDocument.parent_id == parent_id,
            )
        )
        return version or 0

    @repo_handler
    async def add(self, generated: GeneratedDocument) -> GeneratedDocument:
        self.db.add(generated)
        await self.db.flush()
        # Load server defaults (create_date is the issue time on the document).
        await self.db.refresh(generated)
        return generated

    @repo_handler
    async def flush(self) -> None:
        await self.db.flush()

    @repo_handler
    async def get_file(
        self, generated_document_id: int, output_format: str
    ) -> Optional[GeneratedDocumentFile]:
        return await self.db.scalar(
            select(GeneratedDocumentFile).where(
                GeneratedDocumentFile.generated_document_id == generated_document_id,
                GeneratedDocumentFile.output_format == output_format,
            )
        )

    @repo_handler
    async def add_file(
        self, document: Document, stored: GeneratedDocumentFile
    ) -> GeneratedDocumentFile:
        self.db.add(document)
        await self.db.flush()
        stored.document_id = document.document_id
        self.db.add(stored)
        await self.db.flush()
        return stored

    @repo_handler
    async def get_document(self, document_id: int) -> Optional[Document]:
        return await self.db.get(Document, document_id)
