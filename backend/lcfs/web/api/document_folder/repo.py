from typing import Dict, List, Optional, Sequence, Set, Tuple

from fastapi import Depends
from sqlalchemy import Column, Table, delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.admin_adjustment.AdminAdjustment import (
    AdminAdjustment,
    admin_adjustment_document_association,
)
from lcfs.db.models.ci_application.CIApplication import (
    CIApplication,
    ci_application_document_association,
)
from lcfs.db.models.comment.InternalComment import (
    InternalComment,
    internal_comment_document_association,
)
from lcfs.db.models.compliance.ChargingSite import (
    ChargingSite,
    charging_site_document_association,
)
from lcfs.db.models.compliance.ComplianceReport import (
    ComplianceReport,
    compliance_report_document_association,
)
from lcfs.db.models.document import Document, DocumentFolder, DocumentFolderItem
from lcfs.db.models.fuel.FuelProductionFacility import (
    FuelProductionFacility,
    fuel_production_facility_document_association,
)
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.initiative_agreement.DesignatedAction import (
    DesignatedAction,
    designated_action_document_association,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    InitiativeAgreement,
    initiative_agreement_document_association,
)
from lcfs.web.core.decorators import repo_handler
from lcfs.web.exception.exceptions import DataNotFoundException

# How each bin-enabled parent links to its documents.
BIN_PARENT_ASSOCIATIONS: Dict[str, Tuple[Table, str]] = {
    "compliance_report": (
        compliance_report_document_association,
        "compliance_report_id",
    ),
    "administrativeAdjustment": (
        admin_adjustment_document_association,
        "admin_adjustment_id",
    ),
    "designatedAction": (
        designated_action_document_association,
        "designated_action_id",
    ),
    "initiativeAgreement": (
        initiative_agreement_document_association,
        "initiative_agreement_id",
    ),
    "charging_site": (charging_site_document_association, "charging_site_id"),
    "ci_application": (ci_application_document_association, "ci_application_id"),
    "fuel_production_facility": (
        fuel_production_facility_document_association,
        "fuel_production_facility_id",
    ),
    "internal_comment": (
        internal_comment_document_association,
        "internal_comment_id",
    ),
}


# The row each parent type locks to serialize bin mutations.
BIN_PARENT_ROWS: Dict[str, Tuple[type, Column, str]] = {
    "compliance_report": (
        ComplianceReport,
        ComplianceReport.compliance_report_id,
        "Compliance report",
    ),
    "administrativeAdjustment": (
        AdminAdjustment,
        AdminAdjustment.admin_adjustment_id,
        "Administrative adjustment",
    ),
    "designatedAction": (
        DesignatedAction,
        DesignatedAction.designated_action_id,
        "Designated action",
    ),
    "initiativeAgreement": (
        InitiativeAgreement,
        InitiativeAgreement.initiative_agreement_id,
        "Initiative agreement",
    ),
    "charging_site": (
        ChargingSite,
        ChargingSite.charging_site_id,
        "Charging site",
    ),
    "ci_application": (
        CIApplication,
        CIApplication.ci_application_id,
        "CI application",
    ),
    "fuel_production_facility": (
        FuelProductionFacility,
        FuelProductionFacility.fuel_production_facility_id,
        "Fuel production facility",
    ),
    "internal_comment": (
        InternalComment,
        InternalComment.internal_comment_id,
        "Internal comment",
    ),
}


def _association(parent_type: str) -> Tuple[Table, Column]:
    table, column_name = BIN_PARENT_ASSOCIATIONS[parent_type]
    return table, table.c[column_name]


class DocumentFolderRepository:
    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    @repo_handler
    async def lock_parent(self, parent_type: str, parent_id: int) -> None:
        """Serialize folder mutations until the shared request transaction ends."""
        model, key, label = BIN_PARENT_ROWS[parent_type]
        result = await self.db.execute(
            select(key).where(key == parent_id).with_for_update(of=model)
        )
        if result.scalar_one_or_none() is None:
            raise DataNotFoundException(f"{label} {parent_id} not found")

    @repo_handler
    async def facility_has_active_document(self, facility_id: int) -> bool:
        association = fuel_production_facility_document_association
        result = await self.db.scalar(
            select(func.count())
            .select_from(association)
            .join(Document, Document.document_id == association.c.document_id)
            .where(
                association.c.fuel_production_facility_id == facility_id,
                Document.deleted_date.is_(None),
            )
        )
        return result > 0

    @repo_handler
    async def get_folders(
        self, parent_type: str, parent_id: int
    ) -> List[DocumentFolder]:
        result = await self.db.execute(
            select(DocumentFolder)
            .where(
                DocumentFolder.parent_type == parent_type,
                DocumentFolder.parent_id == parent_id,
                DocumentFolder.deleted_date.is_(None),
            )
            .order_by(DocumentFolder.sort_order, DocumentFolder.name)
        )
        return list(result.scalars().all())

    @repo_handler
    async def get_folder(self, folder_id: int) -> Optional[DocumentFolder]:
        return await self.db.get(DocumentFolder, folder_id)

    @repo_handler
    async def add_folder(self, folder: DocumentFolder) -> DocumentFolder:
        self.db.add(folder)
        await self.db.flush()
        await self.db.refresh(folder)
        return folder

    @repo_handler
    async def delete_folders(self, folder_ids: Sequence[int]) -> None:
        if not folder_ids:
            return
        await self.db.execute(
            delete(DocumentFolder).where(DocumentFolder.folder_id.in_(folder_ids))
        )
        await self.db.flush()

    @repo_handler
    async def get_parent_documents(
        self, parent_type: str, parent_id: int
    ) -> List[Document]:
        """Live documents associated with the parent."""
        table, parent_column = _association(parent_type)
        result = await self.db.execute(
            select(Document)
            .join(table, table.c.document_id == Document.document_id)
            .where(parent_column == parent_id, Document.deleted_date.is_(None))
            .order_by(Document.file_name)
        )
        return list(result.scalars().all())

    @repo_handler
    async def get_deleted_documents(
        self,
        parent_type: str,
        parent_id: int,
        username: str,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Document], int]:
        """The current user's bin for one parent, newest deletion first.

        Paginated from the start because the bin may grow beyond what the
        panel should fetch in one request.
        """
        table, parent_column = _association(parent_type)
        base = (
            select(Document)
            .join(table, table.c.document_id == Document.document_id)
            .where(
                parent_column == parent_id,
                Document.deleted_date.isnot(None),
                # Keycloak usernames include their identity-provider suffix,
                # so only the exact actor account can see an item.
                (Document.create_user == username) | (Document.deleted_by == username),
            )
        )
        total = (
            await self.db.execute(
                select(func.count()).select_from(
                    base.with_only_columns(Document.document_id).subquery()
                )
            )
        ).scalar_one()
        result = await self.db.execute(
            base.order_by(desc(Document.deleted_date)).limit(limit).offset(offset)
        )
        return list(result.scalars().all()), total

    @repo_handler
    async def get_document_for_parent(
        self,
        parent_type: str,
        document_id: int,
        parent_id: int,
        *,
        for_update: bool = False,
    ) -> Optional[Document]:
        """A document, but only if it belongs to this parent."""
        table, parent_column = _association(parent_type)
        query = (
            select(Document)
            .join(table, table.c.document_id == Document.document_id)
            .where(Document.document_id == document_id, parent_column == parent_id)
            .execution_options(populate_existing=True)
        )
        if for_update:
            query = query.with_for_update(of=Document)
        result = await self.db.execute(query)
        return result.scalars().first()

    @repo_handler
    async def get_placement(self, document_id: int) -> Optional[DocumentFolderItem]:
        result = await self.db.execute(
            select(DocumentFolderItem).where(
                DocumentFolderItem.document_id == document_id
            )
        )
        return result.scalars().first()

    @repo_handler
    async def get_user_display_names(self, usernames) -> Dict[str, str]:
        """Resolve usernames to names for display in the bin."""
        names = [u for u in set(usernames) if u]
        if not names:
            return {}
        result = await self.db.execute(
            select(
                UserProfile.keycloak_username,
                UserProfile.first_name,
                UserProfile.last_name,
            ).where(UserProfile.keycloak_username.in_(names))
        )
        resolved = {}
        for username, first_name, last_name in result.all():
            full = " ".join(p for p in (first_name, last_name) if p).strip()
            resolved[username] = full or None
        return resolved

    @repo_handler
    async def get_associated_document_ids(
        self, parent_type: str, parent_id: int
    ) -> Set[int]:
        table, parent_column = _association(parent_type)
        result = await self.db.execute(
            select(table.c.document_id).where(parent_column == parent_id)
        )
        return set(result.scalars().all())

    @repo_handler
    async def get_placements(self, folder_ids: Sequence[int]) -> Dict[int, int]:
        """document_id -> folder_id for the given folders."""
        if not folder_ids:
            return {}
        result = await self.db.execute(
            select(DocumentFolderItem.document_id, DocumentFolderItem.folder_id).where(
                DocumentFolderItem.folder_id.in_(folder_ids)
            )
        )
        return {document_id: folder_id for document_id, folder_id in result.all()}

    @repo_handler
    async def set_placements(
        self, document_ids: Sequence[int], folder_id: Optional[int]
    ) -> None:
        """Place documents in a folder, or at the root when folder_id is None."""
        if not document_ids:
            return
        await self.db.execute(
            delete(DocumentFolderItem).where(
                DocumentFolderItem.document_id.in_(document_ids)
            )
        )
        if folder_id is not None:
            for document_id in document_ids:
                self.db.add(
                    DocumentFolderItem(document_id=document_id, folder_id=folder_id)
                )
        await self.db.flush()

    @repo_handler
    async def reparent_contents(
        self, folder_id: int, new_parent_folder_id: Optional[int]
    ) -> None:
        """Move a folder's direct children and items up to its parent."""
        result = await self.db.execute(
            select(DocumentFolder).where(DocumentFolder.parent_folder_id == folder_id)
        )
        for child in result.scalars().all():
            child.parent_folder_id = new_parent_folder_id

        items = (
            (
                await self.db.execute(
                    select(DocumentFolderItem).where(
                        DocumentFolderItem.folder_id == folder_id
                    )
                )
            )
            .scalars()
            .all()
        )
        for item in items:
            if new_parent_folder_id is None:
                await self.db.delete(item)
            else:
                item.folder_id = new_parent_folder_id
        await self.db.flush()

    @repo_handler
    async def get_all_folders_including_deleted(
        self, parent_type: str, parent_id: int
    ) -> List[DocumentFolder]:
        """Every folder for a parent, bin included.

        Restoring needs the deleted rows, and walking a restored folder's
        ancestors needs the live ones, so both come back together.
        """
        result = await self.db.execute(
            select(DocumentFolder)
            .where(
                DocumentFolder.parent_type == parent_type,
                DocumentFolder.parent_id == parent_id,
            )
            .order_by(DocumentFolder.sort_order, DocumentFolder.name)
        )
        return list(result.scalars().all())

    @repo_handler
    async def get_documents_in_folders(
        self, folder_ids: Sequence[int]
    ) -> List[Document]:
        """All documents placed in any of these folders, including binned files."""
        if not folder_ids:
            return []
        result = await self.db.execute(
            select(Document)
            .join(
                DocumentFolderItem,
                DocumentFolderItem.document_id == Document.document_id,
            )
            .where(
                DocumentFolderItem.folder_id.in_(folder_ids),
            )
        )
        return list(result.scalars().all())

    @repo_handler
    async def get_deleted_documents_in_folders(
        self, folder_ids: Sequence[int], group_uuid: str
    ) -> List[Document]:
        """Binned documents that went down with one delete of these folders."""
        if not folder_ids:
            return []
        result = await self.db.execute(
            select(Document)
            .join(
                DocumentFolderItem,
                DocumentFolderItem.document_id == Document.document_id,
            )
            .where(
                DocumentFolderItem.folder_id.in_(folder_ids),
                Document.deleted_date.isnot(None),
                Document.deleted_group_uuid == group_uuid,
            )
        )
        return list(result.scalars().all())

    @repo_handler
    async def get_uploading_organization_codes(self, usernames) -> Dict[str, str]:
        """Map uploader usernames to their organization's code.

        Government (IDIR) users carry no organization, so they are absent
        from the result and their uploads render without a code.
        """
        wanted = {u for u in usernames if u}
        if not wanted:
            return {}
        result = await self.db.execute(
            select(UserProfile.keycloak_username, Organization.organization_code)
            .join(
                Organization,
                UserProfile.organization_id == Organization.organization_id,
            )
            .where(UserProfile.keycloak_username.in_(wanted))
        )
        return {username: code for username, code in result.all()}
