from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, List, Optional, Union

from pydantic import Field, PlainSerializer, field_validator

from lcfs.web.api.base import BaseSchema, PaginationResponseSchema


class InitiativeAgreementStatusSchema(BaseSchema):
    initiative_agreement_status_id: int
    status: str

    class Config:
        from_attributes = True


class HistoryUserSchema(BaseSchema):
    first_name: str
    last_name: str

    class Config:
        from_attributes = True


class OrganizationSchema(BaseSchema):
    organization_id: int
    name: str

    class Config:
        from_attributes = True


class AgreementOrganizationAddressSchema(BaseSchema):
    """
    Every field is optional: organization address rows carry gaps, and the
    agreement detail card must render what exists rather than 500.
    """

    name: Optional[str] = None
    street_address: Optional[str] = None
    address_other: Optional[str] = None
    city: Optional[str] = None
    province_state: Optional[str] = None
    country: Optional[str] = None
    postalCode_zipCode: Optional[str] = None

    class Config:
        from_attributes = True


class AgreementOrganizationSchema(BaseSchema):
    """
    Organization detail for the agreement header card. Kept separate from the
    lean OrganizationSchema used by the grid and by the legacy award flow,
    whose queries do not eager-load the address.
    """

    organization_id: int
    name: str
    organization_code: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    org_address: Optional[AgreementOrganizationAddressSchema] = None

    class Config:
        from_attributes = True


class InitiativeAgreementHistorySchema(BaseSchema):
    create_date: datetime
    initiative_agreement_status: InitiativeAgreementStatusSchema
    user_profile: HistoryUserSchema
    display_name: Optional[str] = None

    class Config:
        from_attributes = True


class InitiativeAgreementBaseSchema(BaseSchema):
    compliance_units: int
    current_status: InitiativeAgreementStatusSchema
    transaction_effective_date: Optional[date] = None
    to_organization_id: int
    gov_comment: Optional[str] = None
    internal_comment: Optional[str] = None

    @field_validator("compliance_units")
    def validate_compliance_units(cls, v):
        if v <= 0:
            raise ValueError("compliance_units must be positive")
        return v

    class Config:
        from_attributes = True


class InitiativeAgreementSchema(InitiativeAgreementBaseSchema):
    initiative_agreement_id: int
    to_organization: OrganizationSchema
    history: Optional[List[InitiativeAgreementHistorySchema]]
    returned: Optional[bool] = False
    create_date: datetime

    @field_validator("compliance_units")
    def validate_compliance_units(cls, v):
        # Responses allow zero-credit approvals; manual writes require positive units.
        if v < 0:
            raise ValueError("compliance_units cannot be negative")
        return v


class InitiativeAgreementCreateSchema(InitiativeAgreementBaseSchema):
    current_status: str


class InitiativeAgreementUpdateSchema(InitiativeAgreementBaseSchema):
    initiative_agreement_id: int
    current_status: str


class CreateInitiativeAgreementHistorySchema(BaseSchema):
    initiative_agreement_id: int
    initiative_agreement_status_id: int
    user_profile_id: int
    display_name: str


# ---------------------------------------------------------------------------
# Agreement management (Initiative Agreements module)
# ---------------------------------------------------------------------------


class DesignatedActionStatusSchema(BaseSchema):
    # None when an organization reads an internal review step as Submitted
    # (#5754): the id would name the step.
    designated_action_status_id: Optional[int] = None
    status: str
    # Drives the workflow progress stepper on the action detail page.
    display_order: Optional[int] = None

    class Config:
        from_attributes = True


class AssignedAnalystSchema(BaseSchema):
    user_profile_id: int
    first_name: Optional[str] = None
    last_name: Optional[str] = None

    class Config:
        from_attributes = True


class LastCommentSchema(BaseSchema):
    """
    Newest comment visible to the caller, for the grid's avatar column.

    ``comment`` is plain text, not the stored rich text: it is rendered as a
    tooltip, and the grid has no need for markup.
    """

    full_name: str
    comment: str
    create_date: datetime

    class Config:
        from_attributes = True


class DesignatedActionSchema(BaseSchema):
    designated_action_id: int
    action_number: int
    name: str
    description: Optional[str] = None
    specified_date: Optional[date] = None
    completed_date: Optional[date] = None
    determination_date: Optional[date] = None
    credit_allocation: int
    recommended_credits: Optional[int] = None
    determination: Optional[str] = None
    current_status: DesignatedActionStatusSchema
    assigned_analyst: Optional[AssignedAnalystSchema] = None
    transaction_id: Optional[int] = None
    update_date: Optional[datetime] = None
    # Newest comment visible to the caller; populated by the grid endpoint
    # only. DA comments arrive with #4900 — the column exists first.
    last_comment: Optional[LastCommentSchema] = None
    # How the record stands in an open change order (added, edited or
    # removed), for IDIR readers; None outside a change order (#5555).
    change_order_state: Optional[str] = None
    # The latest non-Draft DA/EOC submission's status, where review now runs
    # (#5755), and its internal sub-status (#5757). An organization reads
    # the status through organization_submission_status and never gets a
    # sub-status. None before anything is submitted.
    submission_status: Optional[str] = None
    submission_sub_status: Optional[str] = None
    # Whether the analyst recommended the submission, while a decision on it
    # is pending (#5017). A submission that was not recommended can be
    # returned or rejected but not approved. Never sent to an organization.
    submission_recommended: Optional[bool] = None

    class Config:
        from_attributes = True


class DesignatedActionDocumentTargetSchema(BaseSchema):
    designated_action_id: int
    action_number: int


class EvidenceRequirementSchema(BaseSchema):
    evidence_requirement_id: int
    designated_action_id: int
    requirement_number: int
    # Nullable: requirements from before titles existed show their
    # description as the heading until one is saved.
    title: Optional[str] = None
    description: str
    evidence_type: Optional[str] = None
    is_active: bool = True
    analyst_review: Optional[str] = None
    review_outcome: Optional[str] = None
    review_notes: Optional[str] = None
    missing_information: Optional[str] = None
    reviewed_by: Optional[AssignedAnalystSchema] = None
    reviewed_date: Optional[datetime] = None
    # How the record stands in an open change order (added, edited or
    # removed), for IDIR readers; None outside a change order (#5555).
    change_order_state: Optional[str] = None

    class Config:
        from_attributes = True


class EvidenceRequirementCreateSchema(BaseSchema):
    title: str
    description: str
    evidence_type: Optional[str] = None
    requirement_number: Optional[int] = None


class EvidenceRequirementUpdateSchema(BaseSchema):
    title: Optional[str] = None
    description: Optional[str] = None
    evidence_type: Optional[str] = None
    requirement_number: Optional[int] = None
    analyst_review: Optional[str] = None
    review_notes: Optional[str] = None
    missing_information: Optional[str] = None
    # Absent leaves the outcome untouched; explicit null clears it back to
    # unreviewed, which is how the UI unchecks both boxes.
    review_outcome: Optional[str] = None
    clear_review_outcome: bool = False


class SubmissionReviewSchema(BaseSchema):
    """A review step on the latest DA/EOC submission (#5755)."""

    action: str
    comment: Optional[str] = None
    recommended_credits: Optional[int] = None


class RecommendedCreditsSchema(BaseSchema):
    recommended_credits: Optional[int] = None


class DesignatedActionHistorySchema(BaseSchema):
    designated_action_history_id: int
    event: str
    display_name: Optional[str] = None
    actor_username: Optional[str] = None
    create_date: Optional[datetime] = None
    status: Optional[DesignatedActionStatusSchema] = None
    # Free-form event payload. Its keys are data rather than schema fields,
    # so they stay exactly as stored — snake_case — while the surrounding
    # response is camelCase. Readers of the snapshot must expect that.
    snapshot: Optional[dict] = None

    class Config:
        from_attributes = True


class DesignatedActionCreateSchema(BaseSchema):
    name: str
    description: Optional[str] = None
    credit_allocation: Optional[int] = None
    specified_date: Optional[date] = None


class DesignatedActionUpdateSchema(BaseSchema):
    name: Optional[str] = None
    description: Optional[str] = None
    credit_allocation: Optional[int] = None
    specified_date: Optional[date] = None
    # Distinguishes "clear the date" from "leave it alone", which a bare
    # null cannot.
    clear_specified_date: bool = False


class DesignatedActionProfileSchema(DesignatedActionSchema):
    initiative_agreement_id: int
    ia_code: Optional[str] = None
    # Whether this caller may ask the organization to revise the evidence as a
    # whole right now (#5516).
    can_request_information: bool = False
    # The open change order's number, for IDIR, while the agreement is in a
    # change order draft (#5555).
    change_order_number: Optional[int] = None
    # Current-version sibling ids in action_number order, for the detail
    # page's previous/next navigation.
    sibling_action_ids: List[int] = []
    # Whether the agreement's package can be edited directly (#5554): a
    # Draft or a change order draft (#5555). The page reads this rather than
    # repeating the lifecycle rule, so the two cannot disagree. Defaults
    # closed.
    package_editable: bool = False
    # Whether this caller's role may edit the package in the agreement's
    # lifecycle status (#5552): analysts and managers, and the Director only
    # in a Draft or a change order draft (#5555). The page reads this rather
    # than guessing from roles, and offers edits only when package_editable
    # says the package is open too; ensure_package_editable enforces both.
    can_edit_package: bool = False
    # The agreement's lifecycle status, which the read-only notice names.
    agreement_lifecycle_status: Optional[str] = None
    # Whether review, assessments, credits and assignment are open on this
    # action (#5753): only while the package is Underway.
    # ensure_open_to_da_activity enforces it.
    da_activity_open: bool = False
    # The latest non-Draft submission and the review actions this caller may
    # take on it now (#5755). Derived from SUBMISSION_TRANSITIONS, so the
    # page and the API cannot disagree.
    submission_id: Optional[int] = None
    submission_actions: List[str] = []


class DesignatedActionsListSchema(BaseSchema):
    pagination: PaginationResponseSchema
    designated_actions: List[DesignatedActionSchema]


class DesignatedActionListItemSchema(DesignatedActionSchema):
    """A row of the module-wide Designated actions tab (#5078).

    Carries which agreement the action belongs to, for the ID column
    (DA{n}-IA{agreement}) and for navigating to the action's page, and the
    agreement's code and organization for their own columns (#5203).
    """

    initiative_agreement_id: int
    ia_code: Optional[str] = None
    # An agreement can be saved before its organization is known (#5186).
    organization: Optional[OrganizationSchema] = None
    # Whether the analyst can be assigned from the grid (#5753).
    da_activity_open: bool = False


class AllDesignatedActionsListSchema(BaseSchema):
    pagination: PaginationResponseSchema
    designated_actions: List[DesignatedActionListItemSchema]


class AnalystAssignmentSchema(BaseSchema):
    assigned_analyst_id: Optional[int] = None


class IAAnalystSchema(BaseSchema):
    user_profile_id: int
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    initials: Optional[str] = None
    full_name: Optional[str] = None

    @classmethod
    def model_validate(cls, user):
        if user is None:
            return None
        first_name = getattr(user, "first_name", "") or ""
        last_name = getattr(user, "last_name", "") or ""
        initials = f"{first_name[:1]}{last_name[:1]}".upper() or None
        full_name = " ".join(p for p in (first_name, last_name) if p) or None
        return cls(
            user_profile_id=user.user_profile_id,
            first_name=first_name or None,
            last_name=last_name or None,
            initials=initials,
            full_name=full_name,
        )


class InitiativeAgreementLifecycleStatusSchema(BaseSchema):
    initiative_agreement_lifecycle_status_id: int
    status: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


class InitiativeAgreementListItemSchema(BaseSchema):
    initiative_agreement_id: int
    ia_code: Optional[str] = None
    title: Optional[str] = None
    contact_name: Optional[str] = None
    entry_date: Optional[date] = None
    agreement_start_date: Optional[date] = None
    agreement_end_date: Optional[date] = None
    total_credits_allocated: int
    total_credits_issued: int
    update_date: datetime
    lifecycle_status: Optional[InitiativeAgreementLifecycleStatusSchema] = None
    # Optional: an agreement can be saved before its organization is known
    # (#5186).
    organization: Optional[OrganizationSchema] = None
    last_comment: Optional[LastCommentSchema] = None
    # Calculated from the designated actions by the grid endpoint only; the
    # profile endpoint leaves them unset.
    total_credits: Optional[int] = None
    awarded_credits: Optional[int] = None

    class Config:
        from_attributes = True


class InitiativeAgreementsListSchema(BaseSchema):
    pagination: PaginationResponseSchema
    initiative_agreements: List[InitiativeAgreementListItemSchema]


class InitiativeAgreementProfileSchema(InitiativeAgreementListItemSchema):
    # Overrides the grid's lean organization payload with the detail card's.
    organization: Optional[AgreementOrganizationSchema] = None
    project_description: Optional[str] = None
    project_location: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    create_date: datetime
    designated_actions: List[DesignatedActionSchema] = []
    # See DesignatedActionProfileSchema.package_editable and
    # can_edit_package.
    package_editable: bool = False
    can_edit_package: bool = False
    # IDIR only, and only during a change order (#5555): whether the
    # agreement's own details are edited in it, the open change order, and
    # the change-order actions this caller can take.
    change_order_state: Optional[str] = None
    change_order: Optional["ChangeOrderSchema"] = None
    change_order_actions: List[str] = []
    # How this caller can close the package: complete, cancel (#5758).
    package_actions: List[str] = []


class CancelAgreementSchema(BaseSchema):
    """Canceling a package (#5758). The service requires the reason, so a
    blank one and a missing one get the same message."""

    reason: Optional[str] = None


class AgreementCreateSchema(BaseSchema):
    """A new agreement-management record, entered by government.

    Only the organization (an IA holder) and the agreement code are
    required; the rest is filled in as the agreement takes shape.
    """

    organization_id: int
    ia_code: str
    title: Optional[str] = None
    project_description: Optional[str] = None
    project_location: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    agreement_start_date: Optional[date] = None
    agreement_end_date: Optional[date] = None


class AgreementUpdateSchema(BaseSchema):
    """Partial update: only fields present in the request are applied.

    organization_id fills in an organization the agreement was saved
    without (#5186); once set, it cannot be changed or cleared."""

    organization_id: Optional[int] = None
    ia_code: Optional[str] = Field(None, max_length=50)
    title: Optional[str] = Field(None, max_length=500)
    project_description: Optional[str] = None
    project_location: Optional[str] = None
    contact_name: Optional[str] = Field(None, max_length=500)
    contact_email: Optional[str] = Field(None, max_length=255)
    contact_phone: Optional[str] = Field(None, max_length=50)
    agreement_start_date: Optional[date] = None
    agreement_end_date: Optional[date] = None


class EOCRequirementResponseSchema(BaseSchema):
    summary_of_work_completed: str = ""
    how_evidence_meets_agreement_requirements: str = ""
    exceptions_limitations_and_context: str = ""


class EOCRequirementSchema(BaseSchema):
    id: Union[int, str]
    requirement_number: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None


class EOCApplicantSchema(BaseSchema):
    name: Optional[str] = None
    title: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class EOCOrganizationDetailsSchema(BaseSchema):
    address: Optional[AgreementOrganizationAddressSchema] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class EOCSaveSchema(BaseSchema):
    summary_of_work_completed: str = ""
    how_evidence_meets_agreement_requirements: str = ""
    exceptions_limitations_and_context: str = ""
    evidence_responses: dict[str, EOCRequirementResponseSchema] = Field(
        default_factory=dict
    )
    declaration_accepted: bool = False


class EOCRevisionRequestSchema(BaseSchema):
    event_type: str
    requested_at: Optional[datetime] = None
    message: str


class EOCInformationRequestCreateSchema(BaseSchema):
    """IDIR's request for more on one EOC (#5545). Absent text means the
    EOC's saved Missing information field."""

    missing_information: Optional[str] = Field(default=None, max_length=100_000)


class EOCInformationRequestResponseSchema(BaseSchema):
    """The proponent's answer to one request: the EOC's three fields."""

    summary_of_work_completed: str = Field(default="", max_length=100_000)
    how_evidence_meets_agreement_requirements: str = Field(
        default="", max_length=100_000
    )
    exceptions_limitations_and_context: str = Field(default="", max_length=100_000)


class EOCInformationRequestDocumentSchema(BaseSchema):
    document_id: int
    file_name: str
    display_name: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    can_change: bool = False


class EOCInformationRequestSchema(BaseSchema):
    id: int
    submission_id: int
    evidence_requirement_id: int
    requirement_number: Optional[int] = None
    requirement_title: Optional[str] = None
    status: str
    missing_information: str
    requested_at: Optional[datetime] = None
    # IDIR names are shown to government users only.
    requested_by: Optional[str] = None
    # The proponent's working copy is not shown to government until submitted.
    response: Optional[EOCRequirementResponseSchema] = None
    submitted_at: Optional[datetime] = None
    submitted_by: Optional[str] = None
    documents: List[EOCInformationRequestDocumentSchema] = Field(default_factory=list)
    can_edit: bool = False
    can_submit: bool = False


class EOCSchema(BaseSchema):
    submissions: List[dict] = Field(default_factory=list)
    can_edit: bool = False
    # Whether the comments on this action take new ones: not once the package
    # is Completed or Canceled (#5758).
    comments_open: bool = True
    revision_request: Optional[EOCRevisionRequestSchema] = None
    applicant: Optional[EOCApplicantSchema] = None
    organization_details: Optional[EOCOrganizationDetailsSchema] = None
    sibling_action_ids: List[int] = Field(default_factory=list)
    da_status: str
    initiative_agreement_id: int
    ia_code: Optional[str] = None
    action_number: int
    name: str
    designated_action_id: int
    status: str
    content: dict[str, str] = Field(default_factory=dict)
    submitted_at: Optional[datetime] = None
    submitted_by_user_id: Optional[int] = None
    organization_name: Optional[str] = None
    requirements: List[EOCRequirementSchema] = Field(default_factory=list)
    evidence_responses: dict[str, EOCRequirementResponseSchema] = Field(
        default_factory=dict
    )
    # Per-EOC requests for additional information (#5545): every cycle on
    # the latest submission, and the cycles of each submission by its ID.
    information_request_available: bool = False
    information_requests: List[EOCInformationRequestSchema] = Field(
        default_factory=list
    )
    submission_information_requests: dict[str, List[EOCInformationRequestSchema]] = (
        Field(default_factory=dict)
    )
    # The latest submission's internal sub-status, for government only
    # (#5757).
    sub_status: Optional[str] = None


# Quill markup is verbose; this still leaves room well beyond the seven or
# eight paragraphs a long note runs to.
NOTE_TEXT_MAX_LENGTH = 100_000
NOTE_NUMBER_MAX = 999_999

# Numbers are decimal so a note can slot between two others (1.1), but they
# are shown and entered as plain numbers, not strings.
NoteNumber = Annotated[
    Decimal,
    Field(gt=0, le=NOTE_NUMBER_MAX, decimal_places=2),
]
NoteNumberOut = Annotated[Decimal, PlainSerializer(float, return_type=float)]


class InitiativeAgreementNoteSchema(BaseSchema):
    initiative_agreement_note_id: int
    initiative_agreement_id: int
    note_number: NoteNumberOut
    note_text: str
    last_edited_by: Optional[AssignedAnalystSchema] = None
    last_edited_date: Optional[datetime] = None
    # How the record stands in an open change order (added, edited or
    # removed), for IDIR readers; None outside a change order (#5555).
    change_order_state: Optional[str] = None


class InitiativeAgreementNoteCreateSchema(BaseSchema):
    # Absent means "the next number in sequence".
    note_number: Optional[NoteNumber] = None
    note_text: str = Field(..., max_length=NOTE_TEXT_MAX_LENGTH)


class InitiativeAgreementNoteUpdateSchema(BaseSchema):
    note_number: NoteNumber
    note_text: str = Field(..., max_length=NOTE_TEXT_MAX_LENGTH)


class ChangeOrderSchema(BaseSchema):
    """A change order against an agreement package (#5555)."""

    initiative_agreement_change_order_id: int
    initiative_agreement_id: int
    change_order_number: int
    status: str
    origin: str
    started_by_display_name: Optional[str] = None
    create_date: Optional[datetime] = None
    # The effective date the Director entered, and when it was recorded.
    accepted_date: Optional[date] = None
    accepted_at: Optional[datetime] = None
    accepted_by_display_name: Optional[str] = None
    discarded_at: Optional[datetime] = None
    discarded_by_display_name: Optional[str] = None


class LifecycleHistorySchema(BaseSchema):
    """One status change of an agreement package, for IDIR (#5759)."""

    initiative_agreement_lifecycle_history_id: int
    # None on the first entry: nothing earlier was recorded.
    from_status: Optional[str] = None
    to_status: str
    # None when the system made the change.
    display_name: Optional[str] = None
    create_date: Optional[datetime] = None
    # The change order that was started, accepted or discarded, if any.
    change_order_number: Optional[int] = None
    reason: Optional[str] = None


class ChangeOrderAcceptSchema(BaseSchema):
    # The change order's effective date. It may be earlier than the day the
    # Director records the acceptance, but not later.
    accepted_date: date


class RecordVersionSchema(BaseSchema):
    """One version of an agreement, note, designated action or evidence
    requirement, for IDIR's version history (#5555)."""

    version: int
    action_type: str
    change_order_number: Optional[int] = None
    change_order_status: Optional[str] = None
    accepted_date: Optional[date] = None
    accepted_at: Optional[datetime] = None
    accepted_by_display_name: Optional[str] = None
    create_date: Optional[datetime] = None
    # The versioned fields, keyed by their camelCase API names.
    values: dict
    # The version the organization sees now, and the one waiting on an
    # open change order.
    is_current: bool = False
    is_pending: bool = False


InitiativeAgreementProfileSchema.model_rebuild()
