"""
Preview, issue and download LCJFIP letters (#5284, #5285, #5286).

The three letters share this path. A request names the letter type, the
analyst's values (Ref, letter date, amounts) and, for a disbursement letter,
the applications in its table. Everything else is read from the applications:
contact, airline, address and application period from the application the
letter is addressed to, and each table row from its own application.

Rules that make a request wrong, rather than incomplete, are refused with a
422 (an application that is not approved, of the wrong incentive type, from
another organization or another application period). Values that are only
missing show as placeholders in the preview and block issuing.
"""

from typing import List, Optional, Sequence, Tuple

from fastapi import Depends, HTTPException, status

from lcfs.db.models.lcjfip import (
    LCJFIPApplication,
    LCJFIPApplicationStatusEnum,
    LCJFIPIncentiveTypeEnum,
    LCJFIPLetter,
    LCJFIPLetterApplication,
)
from lcfs.settings import settings
from lcfs.web.api.lcjfip.letters import content
from lcfs.web.api.lcjfip.letters.content import (
    DEFINITIONS,
    ApplicationFacts,
    LetterDefinition,
    MergeResult,
)
from lcfs.web.api.lcjfip.letters.render import render_html, render_pdf
from lcfs.web.api.lcjfip.letters.schema import (
    LCJFIPLetterLineInputSchema,
    LCJFIPLetterPreviewSchema,
    LCJFIPLetterRequestSchema,
    LCJFIPLetterSchema,
)
from lcfs.web.api.lcjfip.repo import LCJFIPRepository
from lcfs.web.api.lcjfip.schema import application_number
from lcfs.web.core.decorators import service_handler
from lcfs.web.exception.exceptions import ValidationErrorException

NOT_APPROVED = "Letters can only be generated for approved applications."
LETTER_NOT_FOUND = "LCJFIP letter not found."


def _error(field: str, message: str) -> ValidationErrorException:
    return ValidationErrorException(
        {"errors": [{"fields": [field], "message": message}]}
    )


def _incentive_type(application: LCJFIPApplication):
    option = application.incentive_option
    return option.incentive_type if option else None


def application_facts(
    application: LCJFIPApplication, award_letter_date=None
) -> ApplicationFacts:
    """The values an application contributes to a letter, read from it alone."""
    organization = application.organization
    contact = application.contact_user
    portal_org_name, portal_org_applicable = content.portal_org(application)
    return ApplicationFacts(
        application_number=application_number(application.lcjfip_application_id),
        incentive_type=_incentive_type(application),
        airline_name=organization.name if organization else None,
        contact_name=(
            content.full_name(contact.first_name, contact.last_name)
            if contact
            else None
        ),
        address_lines=content.address_lines(
            organization.org_address if organization else None
        ),
        application_period=(
            application.application_period.description
            if application.application_period
            else None
        ),
        portal_org_name=portal_org_name,
        portal_org_applicable=portal_org_applicable,
        award_letter_date=award_letter_date,
    )


def to_letter_schema(letter: LCJFIPLetter) -> LCJFIPLetterSchema:
    return LCJFIPLetterSchema(
        lcjfip_letter_id=letter.lcjfip_letter_id,
        letter_type=letter.letter_type,
        title=DEFINITIONS[letter.letter_type].title,
        reference=letter.reference,
        letter_date=letter.letter_date,
        application_numbers=[
            application_number(line.lcjfip_application_id) for line in letter.lines
        ],
        template_version=letter.template_version,
        issued_by=letter.create_user,
        issued_date=letter.create_date,
    )


class LCJFIPLetterService:
    def __init__(self, repo: LCJFIPRepository = Depends()) -> None:
        self.repo = repo

    # ------------------------------------------------------------------
    # Building a letter
    # ------------------------------------------------------------------

    def _check_application(
        self,
        definition: LetterDefinition,
        application: LCJFIPApplication,
        addressee: LCJFIPApplication,
    ) -> None:
        number = application_number(application.lcjfip_application_id)
        if application.status.status != LCJFIPApplicationStatusEnum.Approved.value:
            raise _error("lines", f"{number}: {NOT_APPROVED}")
        if (
            definition.incentive_type is not None
            and _incentive_type(application) != definition.incentive_type
        ):
            raise _error(
                "letterType",
                f"{number} is not a {definition.incentive_type.value.lower()} "
                f"incentive application, so it cannot be in a {definition.title}.",
            )
        if application is addressee:
            return
        # A letter goes to one organization: it must not show another
        # organization's applications.
        if application.organization_id != addressee.organization_id:
            raise _error(
                "lines",
                f"{number} belongs to another organization than the letter's recipient.",
            )
        # "[Application Period]" is one value per letter.
        if application.application_period_id != addressee.application_period_id:
            raise _error("lines", f"{number} is from another application period.")

    async def _lines(
        self,
        definition: LetterDefinition,
        addressee: LCJFIPApplication,
        lines: Sequence[LCJFIPLetterLineInputSchema],
    ) -> List[Tuple[LCJFIPApplication, Optional[object]]]:
        addressee_id = addressee.lcjfip_application_id
        if not lines:
            lines = [LCJFIPLetterLineInputSchema(lcjfip_application_id=addressee_id)]

        ids = [line.lcjfip_application_id for line in lines]
        if len(set(ids)) != len(ids):
            raise _error("lines", "An application can only appear once in a letter.")
        if addressee_id not in ids:
            raise _error(
                "lines", "The letter must include the application it is generated from."
            )
        if not definition.disbursement and len(ids) != 1:
            raise _error("lines", "An award letter covers exactly one application.")

        resolved = []
        for line in lines:
            if line.lcjfip_application_id == addressee_id:
                application = addressee
            else:
                application = await self.repo.get_by_id(line.lcjfip_application_id)
                if application is None or (
                    application.status.status == LCJFIPApplicationStatusEnum.Draft.value
                ):
                    raise _error(
                        "lines",
                        f"{application_number(line.lcjfip_application_id)} was not found.",
                    )
            self._check_application(definition, application, addressee)
            amount = line.amount
            if (
                amount is not None
                and _incentive_type(application) == LCJFIPIncentiveTypeEnum.Credit
                and amount != amount.to_integral_value()
            ):
                raise _error(
                    "lines",
                    f"{application_number(application.lcjfip_application_id)}: "
                    "credits are whole numbers.",
                )
            resolved.append((application, amount))
        return resolved

    async def _build(
        self, application: LCJFIPApplication, request: LCJFIPLetterRequestSchema
    ) -> Tuple[LetterDefinition, MergeResult, list]:
        definition = DEFINITIONS[request.letter_type]
        if application.status.status != LCJFIPApplicationStatusEnum.Approved.value:
            raise _error("letterType", NOT_APPROVED)
        lines = await self._lines(definition, application, request.lines)
        award_dates = (
            await self.repo.get_award_letter_dates(
                [app.lcjfip_application_id for app, _ in lines]
            )
            if definition.disbursement
            else {}
        )
        facts = {
            app.lcjfip_application_id: application_facts(
                app, award_dates.get(app.lcjfip_application_id)
            )
            for app, _ in lines
        }
        merge = content.build_merge_data(
            definition,
            reference=request.reference,
            letter_date=request.letter_date,
            addressee=facts[application.lcjfip_application_id],
            lines=[(facts[app.lcjfip_application_id], amount) for app, amount in lines],
            signatory=content.Signatory(
                name=settings.lcjfip_letter_signatory_name,
                title=settings.lcjfip_letter_signatory_title,
            ),
        )
        return definition, merge, lines

    # ------------------------------------------------------------------
    # API
    # ------------------------------------------------------------------

    @service_handler
    async def preview(
        self, application: LCJFIPApplication, request: LCJFIPLetterRequestSchema
    ) -> LCJFIPLetterPreviewSchema:
        """The letter as it would be issued. Stores nothing."""
        definition, merge, _ = await self._build(application, request)
        return LCJFIPLetterPreviewSchema(
            html=render_html(definition, merge.data),
            missing_fields=merge.missing_fields,
            can_issue=not merge.missing_fields,
        )

    @service_handler
    async def issue(
        self, application: LCJFIPApplication, request: LCJFIPLetterRequestSchema
    ) -> LCJFIPLetterSchema:
        """Record the letter with a snapshot of its values."""
        definition, merge, lines = await self._build(application, request)
        if merge.missing_fields:
            raise ValidationErrorException(
                {
                    "errors": [
                        {
                            "fields": ["letter"],
                            "message": "The letter still has unresolved fields: "
                            + ", ".join(merge.missing_fields)
                            + ".",
                        }
                    ],
                    "missingFields": merge.missing_fields,
                }
            )
        letter = LCJFIPLetter(
            letter_type=definition.letter_type,
            lcjfip_application_id=application.lcjfip_application_id,
            reference=request.reference,
            letter_date=request.letter_date,
            template_version=content.TEMPLATE_VERSION,
            merge_data=merge.data,
            lines=[
                LCJFIPLetterApplication(
                    lcjfip_application_id=app.lcjfip_application_id,
                    amount=amount,
                    display_order=order,
                )
                for order, (app, amount) in enumerate(lines)
            ],
        )
        await self.repo.add(letter)
        return to_letter_schema(letter)

    @service_handler
    async def list_letters(
        self, application: LCJFIPApplication
    ) -> List[LCJFIPLetterSchema]:
        return [
            to_letter_schema(letter)
            for letter in await self.repo.get_letters_for_application(
                application.lcjfip_application_id
            )
        ]

    async def get_letter(self, letter_id: int) -> LCJFIPLetter:
        letter = await self.repo.get_letter(letter_id)
        if letter is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=LETTER_NOT_FOUND
            )
        return letter

    async def letter_pdf(self, letter: LCJFIPLetter) -> Tuple[bytes, str]:
        """The issued letter as a PDF, from its stored snapshot."""
        definition = DEFINITIONS[letter.letter_type]
        pdf = await render_pdf(definition, letter.merge_data)
        number = application_number(letter.lcjfip_application_id)
        filename = (
            f"{definition.filename}-{number}-{letter.letter_date.isoformat()}.pdf"
        )
        return pdf, filename
