from datetime import datetime, timezone
from types import SimpleNamespace

from fastapi import Depends, HTTPException
from starlette.concurrency import run_in_threadpool
from io import UnsupportedOperation
import os
import re
import uuid
from typing import List, Optional, Union

import structlog

from lcfs.utils.constants import (
    ALLOWED_MIME_TYPES,
    ALLOWED_FILE_TYPES,
    MACRO_ENABLED_FILE_TYPES,
    MACRO_ENABLED_MIME_TYPES,
    MACRO_UPLOAD_PARENT_TYPES,
)
from lcfs.db.models.admin_adjustment.AdminAdjustment import (
    admin_adjustment_document_association,
)
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    InitiativeAgreement,
    initiative_agreement_document_association,
)
from lcfs.db.models.initiative_agreement.DesignatedAction import (
    DesignatedAction,
    designated_action_document_association,
)
from lcfs.db.models.initiative_agreement.DaEocSubmission import (
    da_eoc_submission_document_association,
)
from lcfs.db.models.initiative_agreement.DaEocInformationRequest import (
    da_eoc_information_request_document_association,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import IDIR_GENERAL_ACCESS_ROLES
from lcfs.web.api.admin_adjustment.services import AdminAdjustmentServices
from lcfs.web.api.compliance_report.repo import ComplianceReportRepository
from lcfs.web.api.initiative_agreement.repo import InitiativeAgreementRepository
from lcfs.web.api.initiative_agreement.workflow import is_hidden_from
from lcfs.web.api.internal_comment.repo import InternalCommentRepository
from lcfs.web.api.fuel_supply.repo import FuelSupplyRepository
from sqlalchemy import select, delete, update, and_, func
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncSession
from lcfs.services.s3.dependency import get_s3_client
from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.compliance import ComplianceReport
from lcfs.db.models.compliance.ComplianceReport import (
    compliance_report_document_association,
)
from lcfs.db.models.ci_application.CIApplication import (
    CI_DOC_CATEGORIES,
    CI_DOC_CATEGORY_SUPPORTING,
    CIApplication,
    ci_application_document_association,
)
from lcfs.db.models.document import Document
from lcfs.db.models.document.Document import DocumentScanStatusEnum
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.comment.InternalComment import (
    InternalComment,
    internal_comment_document_association,
)
from lcfs.db.models.comment.PenaltyLogInternalComment import PenaltyLogInternalComment
from lcfs.db.models.comment.DesignatedActionInternalComment import (
    DesignatedActionInternalComment,
)
from lcfs.services.comment_permissions import can_manage_penalty_comment
from lcfs.db.models.comment.LCJFIPApplicationInternalComment import (
    LCJFIPApplicationInternalComment,
)
from lcfs.db.models.lcjfip.LCJFIPApplication import (
    LCJFIPApplication,
    lcjfip_application_document_association,
)
from lcfs.db.models.lcjfip.LCJFIPApplicationStatus import (
    LCJFIPApplicationStatus,
    LCJFIPApplicationStatusEnum,
)
from lcfs.db.models.comment.CIApplicationInternalComment import (
    CIApplicationInternalComment,
)
from lcfs.db.models.comment.ComplianceReportInternalComment import (
    ComplianceReportInternalComment,
)
from lcfs.services.clamav.client import ClamAVService
from lcfs.services.file_inspection import (
    FileRejectedException,
    analyze_workbook_macros,
    inspect_upload,
)
from lcfs.settings import settings
from lcfs.web.api.initiative_agreement.services import InitiativeAgreementServices
from lcfs.web.api.charging_site.repo import ChargingSiteRepository
from lcfs.db.models.compliance.ChargingSite import charging_site_document_association
from lcfs.db.models.fuel.FuelProductionFacility import (
    FuelProductionFacility,
    fuel_production_facility_document_association,
)
from lcfs.web.core.decorators import repo_handler
from lcfs.web.exception.exceptions import DataNotFoundException, ServiceException
from botocore.exceptions import ClientError

logger = structlog.get_logger(__name__)

BUCKET_NAME = settings.s3_bucket
MAX_FILE_SIZE_MB = 50
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024  # Convert MB to bytes

DOCUMENT_RENAME_ENABLED_PARENT_TYPES = {"ci_application"}

DOCUMENT_PARENT_ASSOCIATIONS = {
    "compliance_report": (
        compliance_report_document_association,
        "compliance_report_id",
    ),
    "administrativeAdjustment": (
        admin_adjustment_document_association,
        "admin_adjustment_id",
    ),
    "initiativeAgreement": (
        initiative_agreement_document_association,
        "initiative_agreement_id",
    ),
    "designatedAction": (
        designated_action_document_association,
        "designated_action_id",
    ),
    "daEocSubmission": (
        da_eoc_submission_document_association,
        "da_eoc_submission_id",
    ),
    # Files a proponent added answering a request for additional
    # information on one EOC (#5545). Not a route parent: counted here so a
    # file a submitted request still holds is never removed for good.
    "daEocInformationRequest": (
        da_eoc_information_request_document_association,
        "da_eoc_information_request_id",
    ),
    "charging_site": (
        charging_site_document_association,
        "charging_site_id",
    ),
    "ci_application": (
        ci_application_document_association,
        "ci_application_id",
    ),
    "fuel_production_facility": (
        fuel_production_facility_document_association,
        "fuel_production_facility_id",
    ),
    "internal_comment": (
        internal_comment_document_association,
        "internal_comment_id",
    ),
    "lcjfip_application": (
        lcjfip_application_document_association,
        "lcjfip_application_id",
    ),
}

_INVALID_DISPLAY_NAME_CHARS_RE = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_TRAILING_EXTENSION_RE = re.compile(r"\.[A-Za-z0-9]{1,10}$")
MAX_DISPLAY_NAME_LENGTH = 255


def _normalize_display_name(requested_name: str, original_file_name: str) -> str:
    requested_name = (requested_name or "").strip()
    if not requested_name:
        raise HTTPException(status_code=400, detail="Display name cannot be empty.")
    if _INVALID_DISPLAY_NAME_CHARS_RE.search(requested_name):
        raise HTTPException(
            status_code=400,
            detail='Display name contains invalid characters (\\ / : * ? " < > |).',
        )

    _, original_ext = os.path.splitext(original_file_name)
    if original_ext and not requested_name.lower().endswith(original_ext.lower()):
        if _TRAILING_EXTENSION_RE.search(requested_name):
            requested_name = _TRAILING_EXTENSION_RE.sub(original_ext, requested_name)
        else:
            requested_name = f"{requested_name}{original_ext}"

    if len(requested_name) > MAX_DISPLAY_NAME_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Display name must be {MAX_DISPLAY_NAME_LENGTH} characters or fewer.",
        )

    return requested_name


def _upload_types(parent_type: str) -> tuple[list[str], str, list[str]]:
    """Allowed MIME types, their description, and the types that may carry macros."""
    if settings.feature_macro_uploads and parent_type in MACRO_UPLOAD_PARENT_TYPES:
        return (
            ALLOWED_MIME_TYPES + MACRO_ENABLED_MIME_TYPES,
            f"{ALLOWED_FILE_TYPES}, {MACRO_ENABLED_FILE_TYPES}",
            MACRO_ENABLED_MIME_TYPES,
        )
    return ALLOWED_MIME_TYPES, ALLOWED_FILE_TYPES, []


class DocumentService:
    def __init__(
        self,
        db: AsyncSession = Depends(get_async_db_session, scope="function"),
        clamav_service: ClamAVService = Depends(),
        s3_client=Depends(get_s3_client),
        compliance_report_repo: ComplianceReportRepository = Depends(),
        fuel_supply_repo: FuelSupplyRepository = Depends(),
        admin_adjustment_service: AdminAdjustmentServices = Depends(),
        initiative_agreement_service: InitiativeAgreementServices = Depends(),
        charging_site_repo: ChargingSiteRepository = Depends(),
        initiative_agreement_repo: InitiativeAgreementRepository = Depends(),
    ):
        self.initiative_agreement_service = initiative_agreement_service
        self.initiative_agreement_repo = initiative_agreement_repo
        self.admin_adjustment_service = admin_adjustment_service
        self.db = db
        self.clamav_service = clamav_service
        self.s3_client = s3_client
        self.compliance_report_repo = compliance_report_repo
        self.fuel_supply_repo = fuel_supply_repo
        self.charging_site_repo = charging_site_repo

    @repo_handler
    async def upload_file(
        self,
        file,
        parent_id: int,
        parent_type,
        user=None,
        document_category: str | None = None,
        replace_document_id: int | None = None,
    ):
        if parent_type == "compliance_report":
            await self._verify_compliance_report_access(parent_id, user)
        elif parent_type == "administrativeAdjustment":
            await self._verify_administrative_adjustment_access(parent_id, user)
        elif parent_type == "initiativeAgreement":
            await self._verify_initiative_agreement_access(parent_id, user)
        elif parent_type == "designatedAction":
            await self._verify_designated_action_access(parent_id, user)
        elif parent_type == "charging_site":
            await self._verify_charging_site_access(parent_id, user)
        elif parent_type == "internal_comment":
            await self.verify_internal_comment_access(parent_id, user, write=True)
        elif parent_type == "ci_application":
            # Access checks for CI application uploads live in the
            # ci_application validation layer; the views.py wrapper invokes
            # them before delegating here.
            if document_category and document_category not in CI_DOC_CATEGORIES:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid document_category '{document_category}'.",
                )
        elif parent_type == "fuel_production_facility":
            facility = await self.db.scalar(
                select(FuelProductionFacility)
                .where(FuelProductionFacility.fuel_production_facility_id == parent_id)
                .with_for_update()
            )
            if not facility:
                raise DataNotFoundException("Fuel production facility not found.")
            if replace_document_id is not None:
                existing_document_ids = list(
                    (
                        await self.db.scalars(
                            select(
                                fuel_production_facility_document_association.c.document_id
                            )
                            .join(
                                Document,
                                Document.document_id
                                == fuel_production_facility_document_association.c.document_id,
                            )
                            .where(
                                fuel_production_facility_document_association.c.fuel_production_facility_id
                                == parent_id,
                                Document.deleted_date.is_(None),
                            )
                        )
                    ).all()
                )
                if existing_document_ids != [replace_document_id]:
                    raise HTTPException(
                        status_code=409,
                        detail="The facility document changed. Refresh and try again.",
                    )
            elif await self.db.scalar(
                select(func.count())
                .select_from(fuel_production_facility_document_association)
                .join(
                    Document,
                    Document.document_id
                    == fuel_production_facility_document_association.c.document_id,
                )
                .where(
                    fuel_production_facility_document_association.c.fuel_production_facility_id
                    == parent_id,
                    Document.deleted_date.is_(None),
                )
            ):
                raise HTTPException(
                    status_code=409,
                    detail="A facility document already exists. Replace the current document.",
                )
        else:
            raise ServiceException(f"Unknown parent type {parent_type} in upload_file")

        if (
            replace_document_id is not None
            and parent_type != "fuel_production_facility"
        ):
            raise HTTPException(
                status_code=400,
                detail="Document replacement is only supported for facility documents.",
            )

        file_id = uuid.uuid4()
        file_key = f"{settings.s3_docs_path}/{parent_type}/{parent_id}/{file_id}"

        allowed_types, allowed_description, macro_types = _upload_types(parent_type)

        # Validate MIME type. Browsers send it lower-cased
        # (application/vnd.ms-excel.sheet.macroenabled.12).
        claimed_type = (file.content_type or "").lower()
        if claimed_type not in {t.lower() for t in allowed_types}:
            raise HTTPException(
                status_code=400,
                detail=f"File type '{file.content_type or 'unknown'}' is not allowed. Please upload files of the following types: {allowed_description}",
            )

        # Scan file size
        file_size = os.fstat(file.file.fileno()).st_size

        if file_size > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=400,
                detail=f"File size exceeds the maximum limit of {MAX_FILE_SIZE_MB} MB.",
            )

        # Check what the file really is; the browser's Content-Type is only a claim
        file.file.seek(0)
        data = file.file.read()
        detected = await run_in_threadpool(
            inspect_upload,
            data,
            file.filename,
            allowed_types,
            allowed_description,
            macro_types,
        )

        if settings.clamav_enabled:
            await self.clamav_service.scan_file_async(file)

        scan_status = DocumentScanStatusEnum.clean
        scan_findings = None
        reviewed_by = reviewed_date = None
        if detected.has_macros:
            report = await run_in_threadpool(analyze_workbook_macros, data, detected)
            if report.block_reason:
                raise FileRejectedException(report.block_reason)
            scan_findings = report.findings
            if user is not None and RoleEnum.GOVERNMENT in user.role_names:
                # IDIR staff are trusted with their own uploads
                scan_status = DocumentScanStatusEnum.approved
                reviewed_by = user.keycloak_username
                reviewed_date = datetime.now(timezone.utc)
            else:
                scan_status = DocumentScanStatusEnum.pending_approval

        # Upload file to S3
        file.file.seek(0)
        try:
            # boto3 blocks, so keep it off the event loop
            await run_in_threadpool(
                self.s3_client.upload_fileobj,
                Fileobj=file.file,
                Bucket=BUCKET_NAME,
                Key=file_key,
                ExtraArgs={"ContentType": detected.mime_type},
            )
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")
            if error_code != "XAmzContentSHA256Mismatch":
                raise
            # Some S3-compatible stores struggle with signed streaming uploads.
            file.file.seek(0)
            file_bytes = file.file.read()
            await run_in_threadpool(
                self.s3_client.put_object,
                Body=file_bytes,
                Bucket=BUCKET_NAME,
                Key=file_key,
                ContentType=detected.mime_type,
            )
        except Exception as exc:
            raise ServiceException(f"Error uploading file to S3: {exc}")
        finally:
            try:
                file.file.seek(0)
            except (ValueError, AttributeError, UnsupportedOperation):
                # Starlette's UploadFile may close the underlying SpooledTemporaryFile once streaming ends.
                pass

        document = Document(
            file_key=file_key,
            file_name=file.filename,
            file_size=file_size,
            mime_type=detected.mime_type,
            scan_status=scan_status,
            scan_findings=scan_findings,
            scan_reviewed_by=reviewed_by,
            scan_reviewed_date=reviewed_date,
        )
        if user is not None:
            document.create_user = user.keycloak_username

        if parent_type == "compliance_report":
            compliance_report = await self.db.get(ComplianceReport, parent_id)
            if not compliance_report:
                raise Exception("Compliance report not found")

            self.db.add(document)
            await self.db.flush()

            # Insert the association
            stmt = compliance_report_document_association.insert().values(
                compliance_report_id=compliance_report.compliance_report_id,
                document_id=document.document_id,
            )
            await self.db.execute(stmt)
        elif parent_type == "administrativeAdjustment":
            admin_adjustment = await self.admin_adjustment_service.get_admin_adjustment(
                parent_id
            )
            if not admin_adjustment:
                raise Exception("Administrative Adjustment not found")

            self.db.add(document)
            await self.db.flush()

            # Insert the association
            stmt = admin_adjustment_document_association.insert().values(
                admin_adjustment_id=admin_adjustment.admin_adjustment_id,
                document_id=document.document_id,
            )
            await self.db.execute(stmt)
        elif parent_type == "initiativeAgreement":
            # Read through the repository, not the legacy response schema:
            # agreement-management records carry no award-era
            # compliance_units or current_status, both of which that schema
            # requires, so validating one here rejected the upload.
            initiative_agreement = (
                await self.initiative_agreement_repo.get_initiative_agreement_by_id(
                    parent_id
                )
            )
            if not initiative_agreement:
                raise Exception("Initiative Agreement not found")

            self.db.add(document)
            await self.db.flush()

            # Insert the association
            stmt = initiative_agreement_document_association.insert().values(
                initiative_agreement_id=initiative_agreement.initiative_agreement_id,
                document_id=document.document_id,
            )
            await self.db.execute(stmt)
        elif parent_type == "designatedAction":
            action = await self.db.get(DesignatedAction, parent_id)
            if not action:
                raise Exception("Designated action not found")

            self.db.add(document)
            await self.db.flush()

            stmt = designated_action_document_association.insert().values(
                designated_action_id=action.designated_action_id,
                document_id=document.document_id,
            )
            await self.db.execute(stmt)
        elif parent_type == "charging_site":
            charging_site = await self.charging_site_repo.get_charging_site_by_id(
                parent_id
            )
            if not charging_site:
                raise Exception("Charging Site not found")

            self.db.add(document)
            await self.db.flush()

            # Insert the association
            stmt = charging_site_document_association.insert().values(
                charging_site_id=charging_site.charging_site_id,
                document_id=document.document_id,
            )
            await self.db.execute(stmt)
        elif parent_type == "ci_application":
            ci_application = await self.db.get(CIApplication, parent_id)
            if not ci_application:
                raise Exception("CI application not found")

            self.db.add(document)
            await self.db.flush()

            stmt = ci_application_document_association.insert().values(
                ci_application_id=ci_application.ci_application_id,
                document_id=document.document_id,
                document_category=document_category or CI_DOC_CATEGORY_SUPPORTING,
            )
            await self.db.execute(stmt)
        elif parent_type == "fuel_production_facility":
            self.db.add(document)
            await self.db.flush()
            stmt = fuel_production_facility_document_association.insert().values(
                fuel_production_facility_id=parent_id,
                document_id=document.document_id,
            )
            await self.db.execute(stmt)
            if replace_document_id is not None:
                replaced_document = await self.db.get(Document, replace_document_id)
                if (
                    replaced_document is None
                    or replaced_document.deleted_date is not None
                ):
                    raise HTTPException(
                        status_code=409,
                        detail="The facility document changed. Refresh and try again.",
                    )
                replaced_document.deleted_date = datetime.now(timezone.utc)
                replaced_document.deleted_by = user.keycloak_username
                replaced_document.deleted_group_uuid = None
                replaced_document.update_user = user.keycloak_username
        elif parent_type == "internal_comment":
            internal_comment = await self.db.get(InternalComment, parent_id)
            if not internal_comment:
                raise Exception("Internal comment not found")

            self.db.add(document)
            await self.db.flush()

            # Insert the association
            stmt = internal_comment_document_association.insert().values(
                internal_comment_id=internal_comment.internal_comment_id,
                document_id=document.document_id,
            )
            await self.db.execute(stmt)
        else:
            raise ServiceException(f"Invalid Type {parent_type}")

        await self.db.flush()
        await self.db.refresh(document)

        return document

    async def _verify_compliance_report_access(self, parent_id, user):
        compliance_report = (
            await self.compliance_report_repo.get_compliance_report_by_id(parent_id)
        )

        if not compliance_report:
            raise HTTPException(status_code=404, detail="Compliance report not found")

        # Check if the user is a supplier and the compliance report status is different from Draft
        if (
            RoleEnum.SUPPLIER in user.role_names
            and compliance_report.current_status.status
            != ComplianceReportStatusEnum.Draft
        ):
            raise HTTPException(
                status_code=400,
                detail="Suppliers can only upload files when the compliance report status is Draft",
            )

    async def _verify_administrative_adjustment_access(self, parent_id, user):
        admin_adjustment = await self.admin_adjustment_service.get_admin_adjustment(
            parent_id
        )
        if not admin_adjustment:
            raise HTTPException(
                status_code=404, detail="Administrative Adjustment not found"
            )

        # Check if Government User
        if RoleEnum.GOVERNMENT in user.role_names:
            return
        raise HTTPException(
            status_code=400,
            detail="Only Government Staff can upload files to Administrative Adjustments.",
        )

    async def _verify_initiative_agreement_access(self, parent_id, user):
        # Repository, not the legacy schema — see the note in upload_file.
        initiative_agreement = (
            await self.initiative_agreement_repo.get_initiative_agreement_by_id(
                parent_id
            )
        )
        if not initiative_agreement:
            raise HTTPException(
                status_code=404, detail="Initiative Agreement not found"
            )

        # Check if Government User
        if RoleEnum.GOVERNMENT in user.role_names:
            return
        raise HTTPException(
            status_code=400,
            detail="Only Government Staff can upload files to Initiative Agreements.",
        )

    async def _verify_designated_action_access(self, parent_id, user):
        action = await self.db.get(DesignatedAction, parent_id)
        if not action:
            raise HTTPException(status_code=404, detail="Designated action not found")
        if RoleEnum.GOVERNMENT in user.role_names:
            return
        # Portal proponents and signers upload evidence for their own DA.
        # The view applies the EOC submission lock before storage is written.
        if any(
            role in user.role_names
            for role in (RoleEnum.IA_PROPONENT, RoleEnum.IA_SIGNER)
        ):
            agreement = await self.db.get(
                InitiativeAgreement, action.initiative_agreement_id
            )
            org_id = getattr(
                getattr(user, "organization", None), "organization_id", None
            )
            if (
                agreement
                and org_id is not None
                and agreement.to_organization_id == org_id
            ):
                return
        raise HTTPException(status_code=403, detail="Forbidden designated action")

    async def get_designated_action_agreement_id(self, designated_action_id: int):
        """Resolve an action's agreement for parent-access checks."""
        agreement_id = (
            await self.db.execute(
                select(DesignatedAction.initiative_agreement_id).where(
                    DesignatedAction.designated_action_id == designated_action_id
                )
            )
        ).scalar_one_or_none()
        if agreement_id is None:
            raise HTTPException(status_code=404, detail="Designated action not found")
        return agreement_id

    async def _verify_charging_site_access(self, parent_id, user):
        charging_site = await self.charging_site_repo.get_charging_site_by_id(parent_id)
        if not charging_site:
            raise HTTPException(status_code=404, detail="Charging Site not found")

        # Analysts can upload files to charging sites
        if (
            RoleEnum.ANALYST in user.role_names
            or RoleEnum.GOVERNMENT in user.role_names
        ):
            return
        if user.organization.organization_id == charging_site.organization_id:
            return
        raise HTTPException(
            status_code=400,
            detail="Only Analysts and Government Staff and related Organization users can upload files to Charging Sites.",
        )

    async def _get_readable_comment_organization_ids(
        self, internal_comment_id: int
    ) -> set[int]:
        """
        Organizations owning the entities a comment hangs off, restricted to
        the entity types a non-government caller may read.

        Resolve compliance reports, CI applications, LCJFIP applications and
        designated actions: the threads InternalCommentService exposes to a
        non-government caller. DA comments additionally require an IA role
        below. A comment on any other entity — or on none — resolves to an
        empty set and is refused.

        The organization is derived live from the association tables rather than
        read from ``internal_comment.organization_id``: that column is a
        nullable denormalization, so authorizing off it would deny access to
        attachments on older comments whose value was never backfilled.
        """
        report_orgs = (
            select(ComplianceReport.organization_id)
            .join(
                ComplianceReportInternalComment,
                ComplianceReportInternalComment.compliance_report_id
                == ComplianceReport.compliance_report_id,
            )
            .where(
                ComplianceReportInternalComment.internal_comment_id
                == internal_comment_id
            )
        )
        application_orgs = (
            select(CIApplication.organization_id)
            .join(
                CIApplicationInternalComment,
                CIApplicationInternalComment.ci_application_id
                == CIApplication.ci_application_id,
            )
            .where(
                CIApplicationInternalComment.internal_comment_id == internal_comment_id
            )
        )
        action_orgs = (
            select(InitiativeAgreement.to_organization_id)
            .join(
                DesignatedAction,
                DesignatedAction.initiative_agreement_id
                == InitiativeAgreement.initiative_agreement_id,
            )
            .join(
                DesignatedActionInternalComment,
                DesignatedActionInternalComment.designated_action_id
                == DesignatedAction.designated_action_id,
            )
            .where(
                DesignatedActionInternalComment.internal_comment_id
                == internal_comment_id
            )
        )
        lcjfip_orgs = (
            select(LCJFIPApplication.organization_id)
            .join(
                LCJFIPApplicationInternalComment,
                LCJFIPApplicationInternalComment.lcjfip_application_id
                == LCJFIPApplication.lcjfip_application_id,
            )
            .where(
                LCJFIPApplicationInternalComment.internal_comment_id
                == internal_comment_id
            )
        )
        result = await self.db.execute(
            report_orgs.union(application_orgs, lcjfip_orgs, action_orgs)
        )
        return {row[0] for row in result.all() if row[0] is not None}

    async def _is_comment_on_draft_lcjfip_application(
        self, internal_comment_id: int
    ) -> bool:
        """True when the comment belongs to an LCJFIP application still in Draft."""
        stmt = (
            select(LCJFIPApplicationInternalComment.internal_comment_id)
            .join(
                LCJFIPApplication,
                LCJFIPApplication.lcjfip_application_id
                == LCJFIPApplicationInternalComment.lcjfip_application_id,
            )
            .join(
                LCJFIPApplicationStatus,
                LCJFIPApplicationStatus.lcjfip_application_status_id
                == LCJFIPApplication.status_id,
            )
            .where(
                LCJFIPApplicationInternalComment.internal_comment_id
                == internal_comment_id,
                LCJFIPApplicationStatus.status
                == LCJFIPApplicationStatusEnum.Draft.value,
            )
        )
        return (await self.db.execute(stmt)).scalar_one_or_none() is not None

    async def _get_internal_comment_entity(self, parent_id):
        return await InternalCommentRepository(db=self.db).get_comment_entity(parent_id)

    async def verify_internal_comment_access(self, parent_id, user, write=False):
        """Authorise attachment access for an internal comment.

        Attachment visibility follows the comment itself ("match comment
        permissions"):

        * write (add/remove attachment): the comment's author; government
          administrators may also manage penalty log comment attachments.
        * read (list/download): government staff see everything; everyone else
          only Public comments, on a compliance report or CI application
          belonging to their own organization.

        A comment on a draft agreement, or on one of its designated actions,
        reads as missing outside government (#5553), like its thread, and so
        do its attachments. A comment on a Draft LCJFIP application, which is
        still the applicant's own, reads as missing to government (#5532).
        """
        comment = await self.db.get(InternalComment, parent_id)
        if not comment:
            raise HTTPException(status_code=404, detail="Internal comment not found")
        comment_repo = InternalCommentRepository(db=self.db)
        agreement = await comment_repo.get_parent_initiative_agreement_of_comment(
            parent_id
        )
        entity = await self._get_internal_comment_entity(parent_id)
        if entity is None:
            raise HTTPException(status_code=403, detail="Forbidden comment")
        from lcfs.web.api.internal_comment.schema import EntityTypeEnum
        from lcfs.web.api.internal_comment.services import InternalCommentService

        try:
            entity_type = EntityTypeEnum(entity[0])
        except ValueError as exc:
            raise HTTPException(status_code=403, detail="Forbidden comment") from exc
        if (
            entity_type
            in (EntityTypeEnum.INITIATIVE_AGREEMENT, EntityTypeEnum.DESIGNATED_ACTION)
            and agreement is None
        ):
            raise HTTPException(status_code=404, detail="Internal comment not found")
        comment_access = InternalCommentService(
            request=SimpleNamespace(user=user),
            repo=comment_repo,
            notification_service=None,
        )
        # Use the same feature-role policy as thread reads and mutations.
        comment_access._require_comment_entity_role(entity_type, agreement, write=write)
        from lcfs.web.api.initiative_agreement.workflow import (
            is_legacy_award_hidden_from_portal,
        )

        if agreement is not None and is_legacy_award_hidden_from_portal(
            agreement, user
        ):
            raise HTTPException(status_code=404, detail="Internal comment not found")
        if agreement is not None and is_hidden_from(agreement, user):
            raise HTTPException(status_code=404, detail="Internal comment not found")

        role_names = user.role_names
        is_general_idir = any(role in role_names for role in IDIR_GENERAL_ACCESS_ROLES)
        ia_staff = any(
            role in role_names for role in (RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER)
        )
        ia_only = ia_staff and not is_general_idir
        entity_type = getattr(entity[0], "value", entity[0])
        ia_comment_types = {
            "initiativeAgreement",
            "designatedAction",
            "lcjfipApplication",
        }
        if ia_only and entity_type not in ia_comment_types:
            raise HTTPException(status_code=403, detail="Forbidden comment")
        is_government = (
            is_general_idir
            or (RoleEnum.GOVERNMENT in role_names and not ia_only)
            or (ia_only and entity_type in ia_comment_types)
        )
        if is_government and await self._is_comment_on_draft_lcjfip_application(
            parent_id
        ):
            raise HTTPException(status_code=404, detail="Internal comment not found")
        if not is_government and agreement is not None:
            if entity and entity[0].value == "designatedAction":
                org_id = getattr(
                    getattr(user, "organization", None), "organization_id", None
                )
                visibility = getattr(comment.visibility, "value", comment.visibility)
                if (
                    not any(
                        role in user.role_names
                        for role in (RoleEnum.IA_PROPONENT, RoleEnum.IA_SIGNER)
                    )
                    or org_id is None
                    or org_id != agreement.to_organization_id
                    or visibility != "Public"
                ):
                    raise HTTPException(status_code=403, detail="Forbidden comment")

        if write:
            is_penalty_log = (
                await self.db.execute(
                    select(PenaltyLogInternalComment.internal_comment_id).where(
                        PenaltyLogInternalComment.internal_comment_id == parent_id
                    )
                )
            ).scalar_one_or_none() is not None
            can_write = (
                can_manage_penalty_comment(user, comment)
                if is_penalty_log
                else comment.create_user == user.keycloak_username
            )
            if not can_write:
                raise HTTPException(
                    status_code=403,
                    detail="You do not have permission to modify this comment's attachments.",
                )
        elif not is_government:
            visibility = (
                str(comment.visibility) if comment.visibility is not None else None
            )
            forbidden = HTTPException(
                status_code=403,
                detail="You do not have access to this comment's attachments.",
            )
            if visibility != "Public":
                raise forbidden
            # Visibility alone is not an organization scope, so the same
            # entity-type and ownership rules the comment read path applies
            # are applied here.
            user_organization_id = getattr(user, "organization_id", None)
            if user_organization_id is None:
                user_organization_id = getattr(
                    getattr(user, "organization", None), "organization_id", None
                )
            readable_organization_ids = (
                await self._get_readable_comment_organization_ids(parent_id)
            )
            if (
                user_organization_id is None
                or user_organization_id not in readable_organization_ids
            ):
                raise forbidden

        return comment

    async def _get_document_for_parent(
        self,
        document_id: int,
        parent_id: int,
        parent_type: str,
        include_deleted: bool = False,
    ) -> Document:
        association_info = DOCUMENT_PARENT_ASSOCIATIONS.get(parent_type)
        if not association_info:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported parent_type: {parent_type}",
            )

        association_table, parent_column = association_info
        filters = [
            Document.document_id == document_id,
            getattr(association_table.c, parent_column) == parent_id,
        ]
        if not include_deleted:
            filters.append(Document.deleted_date.is_(None))

        result = await self.db.execute(
            select(Document)
            .join(
                association_table,
                association_table.c.document_id == Document.document_id,
            )
            .where(*filters)
        )
        document = result.scalar_one_or_none()
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        return document

    @repo_handler
    async def rename_file(
        self,
        document_id: int,
        parent_id: int,
        parent_type: str,
        display_name: str,
    ):
        if parent_type not in DOCUMENT_RENAME_ENABLED_PARENT_TYPES:
            raise HTTPException(
                status_code=403,
                detail=f"Renaming documents is not enabled for '{parent_type}'.",
            )

        document = await self._get_document_for_parent(
            document_id,
            parent_id,
            parent_type,
        )
        new_display_name = _normalize_display_name(display_name, document.file_name)

        siblings = await self.get_by_id_and_type(parent_id, parent_type)
        for sibling in siblings:
            if sibling.document_id == document_id:
                continue
            existing_name = sibling.display_name or sibling.file_name
            if existing_name.lower() == new_display_name.lower():
                raise HTTPException(
                    status_code=400,
                    detail="A file with this name already exists.",
                )

        document.display_name = new_display_name
        await self.db.flush()
        await self.db.refresh(document)
        return document

    @repo_handler
    async def review_scan(
        self,
        document_id: int,
        parent_id: int,
        parent_type: str,
        approve: bool,
        user,
    ) -> Document:
        """Approve or reject a macro-enabled workbook that is waiting for review."""
        document = next(
            (
                doc
                for doc in (
                    row[0] if isinstance(row, (tuple, Row)) else row
                    for row in await self.get_by_id_and_type(parent_id, parent_type)
                )
                if doc.document_id == document_id
            ),
            None,
        )
        if document is None:
            raise DataNotFoundException(
                f"Document {document_id} does not belong to {parent_type} {parent_id}"
            )
        # Lock the row and reload it, so when two decisions arrive together
        # only the first still finds the file waiting
        document = (
            await self.db.execute(
                select(Document)
                .where(Document.document_id == document.document_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        ).scalar_one()
        if document.scan_status != DocumentScanStatusEnum.pending_approval:
            raise HTTPException(
                status_code=400, detail="This file isn't waiting for approval."
            )

        document.scan_status = (
            DocumentScanStatusEnum.approved
            if approve
            else DocumentScanStatusEnum.rejected
        )
        document.scan_reviewed_by = user.keycloak_username
        document.scan_reviewed_date = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(document)
        return document

    @repo_handler
    async def isolate_charging_site_document(
        self, document: Document, parent_id: int
    ) -> Document:
        """Give a shared version's attachment independent metadata and storage."""
        link_count = 0
        for table, _ in DOCUMENT_PARENT_ASSOCIATIONS.values():
            link_count += await self.db.scalar(
                select(func.count())
                .select_from(table)
                .where(table.c.document_id == document.document_id)
            )
        if link_count <= 1:
            return document

        file_key = f"{settings.s3_docs_path}/charging_site/{parent_id}/{uuid.uuid4()}"
        await run_in_threadpool(
            self.s3_client.copy_object,
            Bucket=BUCKET_NAME,
            Key=file_key,
            CopySource={"Bucket": BUCKET_NAME, "Key": document.file_key},
        )
        isolated = Document(
            **{
                column.key: getattr(document, column.key)
                for column in Document.__table__.columns
                if not column.primary_key and column.key != "file_key"
            },
            file_key=file_key,
        )
        self.db.add(isolated)
        await self.db.flush()
        await self.db.execute(
            update(charging_site_document_association)
            .where(
                charging_site_document_association.c.charging_site_id == parent_id,
                charging_site_document_association.c.document_id
                == document.document_id,
            )
            .values(document_id=isolated.document_id)
        )
        return isolated

    @repo_handler
    async def delete_file(
        self,
        document_id: int,
        parent_id: int,
        parent_type: str,
        require_physical_delete: bool = False,
        defer_storage_delete: bool = False,
        include_deleted: bool = False,
    ) -> Union[bool, Optional[str]]:
        """Remove *parent_id*'s link to the document, and the document itself
        when that was its last link. Returns whether the file was physically
        deleted. With *require_physical_delete*, a document still linked
        elsewhere is left untouched and ``False`` is returned instead.

        With *defer_storage_delete* the S3 object is left in place and its key
        is returned instead (``None`` when the file was not physically
        deleted), so the caller can remove it once the database change has
        been committed (see ``delete_storage_objects``).

        Use *include_deleted* when removing a parent and all its attachments,
        including files already in its bin.
        """
        # The caller was authorized for the parent, so the document must hang
        # off that parent; one linked elsewhere reads as missing.
        document = await self._get_document_for_parent(
            document_id,
            parent_id,
            parent_type,
            include_deleted=require_physical_delete or include_deleted,
        )
        association_table, parent_column = DOCUMENT_PARENT_ASSOCIATIONS[parent_type]

        # Count the document's links across every parent type, not just this
        # one, before deciding this is the last.
        link_count = 0
        for table, _ in DOCUMENT_PARENT_ASSOCIATIONS.values():
            link_count += await self.db.scalar(
                select(func.count())
                .select_from(table)
                .where(table.c.document_id == document_id)
            )
        has_other_links = link_count > 1

        if has_other_links and require_physical_delete:
            return None if defer_storage_delete else False

        file_key = None
        if not has_other_links:
            file_key = document.file_key
            if not defer_storage_delete:
                # Delete the file from S3
                self.s3_client.delete_object(Bucket=BUCKET_NAME, Key=file_key)

            # Delete the entry from the database
            await self.db.delete(document)
            await self.db.flush()
        else:
            await self.db.execute(
                delete(association_table).where(
                    and_(
                        parent_id == getattr(association_table.c, parent_column),
                        document_id == association_table.c.document_id,
                    )
                )
            )
        if defer_storage_delete:
            return file_key
        return not has_other_links

    def delete_storage_objects(self, file_keys: List[str]) -> None:
        """Remove S3 objects after their documents were deleted and committed.

        A failure leaves an orphaned object, which is safer than a retained
        record that points to a file that is gone, so it is logged, not raised.
        """
        for file_key in file_keys:
            try:
                self.s3_client.delete_object(Bucket=BUCKET_NAME, Key=file_key)
            except Exception:
                logger.error(
                    "Failed to delete S3 object", file_key=file_key, exc_info=True
                )

    @repo_handler
    async def get_by_id_and_type(self, parent_id: int, parent_type="compliance_report"):
        association_info = DOCUMENT_PARENT_ASSOCIATIONS.get(parent_type)

        if not association_info:
            raise ServiceException(f"Invalid Type for loading Documents {parent_type}")

        association_table, column_name = association_info

        # Construct the SQL statement dynamically
        if parent_type == "compliance_report":
            parent_ids = (
                await self.compliance_report_repo.get_related_compliance_report_ids(
                    parent_id
                )
            )
            stmt = (
                select(Document)
                .join(association_table)
                .where(
                    getattr(association_table.c, column_name).in_(parent_ids),
                    # Soft-deleted documents live in the bin, not the list.
                    # Inert for parents that cannot delete softly.
                    Document.deleted_date.is_(None),
                )
                .distinct(Document.document_id)
            )
            result = await self.db.execute(stmt)
            return result.scalars().all()

        if parent_type == "ci_application":
            # Project the join's document_category alongside Document so the
            # API response can carry the Step 3 bucket without a separate
            # endpoint.
            stmt = (
                select(Document, association_table.c.document_category)
                .join(
                    association_table,
                    association_table.c.document_id == Document.document_id,
                )
                .where(
                    getattr(association_table.c, column_name) == parent_id,
                    Document.deleted_date.is_(None),
                )
            )
            result = await self.db.execute(stmt)
            documents = []
            for document, category in result.all():
                # Pydantic's from_attributes reads attribute names verbatim,
                # so stamp the join column onto the Document row.
                document.document_category = category
                documents.append(document)
            return documents

        stmt = (
            select(Document)
            .join(association_table)
            .where(
                getattr(association_table.c, column_name) == parent_id,
                Document.deleted_date.is_(None),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_uploading_organization_codes(self, usernames):
        """Map uploader usernames to their organization's code.

        Government (IDIR) users carry no organization, so they are absent
        from the result and their uploads render as government files.
        """
        if not usernames:
            return {}
        stmt = (
            select(UserProfile.keycloak_username, Organization.organization_code)
            .join(
                Organization,
                UserProfile.organization_id == Organization.organization_id,
            )
            .where(UserProfile.keycloak_username.in_(usernames))
        )
        result = await self.db.execute(stmt)
        return {username: code for username, code in result.all()}

    @repo_handler
    async def get_object(self, document_id: int):
        document = await self.db.get_one(Document, document_id)

        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        try:
            response = self.s3_client.get_object(
                Bucket=BUCKET_NAME, Key=document.file_key
            )
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")
            if error_code in ("NoSuchKey", "404"):
                raise HTTPException(
                    status_code=404,
                    detail="The file for this document could not be found in storage.",
                )
            raise
        return response, document

    async def get_object_for_parent(
        self, document_id: int, parent_id: int, parent_type: str
    ):
        """
        Fetch a document only when it belongs to the given parent.

        Callers validate the user's access to *parent_id*; without this check
        that validation is meaningless, because a caller who legitimately
        reaches one parent could stream any document id in the system.
        """
        documents = await self.get_by_id_and_type(parent_id, parent_type)
        # ci_application projects (Document, document_category) rows.
        document_ids = {
            (row[0] if isinstance(row, (tuple, Row)) else row).document_id
            for row in documents
        }

        if document_id not in document_ids:
            raise DataNotFoundException(
                f"Document {document_id} does not belong to {parent_type} {parent_id}"
            )

        return await self.get_object(document_id)

    async def copy_documents(self, copy_from_id: int, copy_to_id: int):
        documents = await self.db.execute(
            select(compliance_report_document_association).where(
                copy_from_id
                == compliance_report_document_association.c.compliance_report_id
            )
        )

        for document in documents.all():
            stmt = compliance_report_document_association.insert().values(
                compliance_report_id=copy_to_id,
                document_id=document.document_id,
            )
            await self.db.execute(stmt)
