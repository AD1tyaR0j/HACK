"""Canonical 11 brief fields, priority tiers, and question templates."""

from __future__ import annotations

from dataclasses import dataclass

from app.models import FieldKey


@dataclass(frozen=True)
class FieldSpec:
    """Metadata and priority definition for one of the 11 fixed brief fields."""

    key: FieldKey
    label: str
    brief_label: str
    priority: int
    tier: str
    why_it_matters: str
    missing_question: str
    unclear_question_prefix: str
    checklist_confirm_text: str


FIELD_SPECS: tuple[FieldSpec, ...] = (
    FieldSpec(
        key="project_type",
        label="Project type",
        brief_label="Project type",
        priority=1,
        tier="Scope",
        why_it_matters="Website vs app vs store changes everything",
        missing_question="What type of product do you need built (e.g., marketing website, online store, or web/mobile app)?",
        unclear_question_prefix="Can you confirm the exact type of project you need?",
        checklist_confirm_text="Confirm exact project type (website, app, or store)",
    ),
    FieldSpec(
        key="pages",
        label="Pages / screens",
        brief_label="Pages",
        priority=2,
        tier="Scope",
        why_it_matters="Defines the scope",
        missing_question="Which pages do you need on the website?",
        unclear_question_prefix="Can you confirm the exact list of pages or screens needed?",
        checklist_confirm_text="Confirm the exact list of pages or screens",
    ),
    FieldSpec(
        key="features",
        label="Features",
        brief_label="Features",
        priority=3,
        tier="Scope",
        why_it_matters="Forms, login, payments, booking, etc.",
        missing_question="What must the project be able to do (contact form, booking, payments, login…)?",
        unclear_question_prefix="Which specific features are must-haves vs optional?",
        checklist_confirm_text="Confirm required features and functionality",
    ),
    FieldSpec(
        key="deadline",
        label="Deadline",
        brief_label="Deadline",
        priority=4,
        tier="Deadline",
        why_it_matters='An actual date, not "soon"',
        missing_question="What is the exact target date you need this live by?",
        unclear_question_prefix="What is the exact date you need it live by?",
        checklist_confirm_text="Confirm target launch date (calendar date)",
    ),
    FieldSpec(
        key="definition_of_done",
        label="Definition of done / approver",
        brief_label="Approver & done criteria",
        priority=5,
        tier="Scope & Sign-off",
        why_it_matters='Who says "finished"',
        missing_question='Who will approve the final version, and what counts as "done"?',
        unclear_question_prefix='Who has final sign-off authority, and what counts as "done"?',
        checklist_confirm_text="Confirm final approver and acceptance criteria",
    ),
    FieldSpec(
        key="content_assets",
        label="Content & assets",
        brief_label="Content provided by",
        priority=6,
        tier="Content",
        why_it_matters="Who writes text and provides images/logo",
        missing_question="Who will provide the text, images and logo?",
        unclear_question_prefix="Who will write the copy and supply the logo and images?",
        checklist_confirm_text="Confirm who provides copy, images, and logo",
    ),
    FieldSpec(
        key="design_direction",
        label="Design direction",
        brief_label="Design",
        priority=7,
        tier="Design & Nice-to-haves",
        why_it_matters="References, brand colours",
        missing_question="Can you share 2–3 reference websites you like, plus any brand colours or logo?",
        unclear_question_prefix="Can you share 2–3 websites you like?",
        checklist_confirm_text="Confirm design references, brand colours, and visual direction",
    ),
    FieldSpec(
        key="budget",
        label="Budget",
        brief_label="Budget",
        priority=8,
        tier="Scope & Budget",
        why_it_matters="Needed to scope realistically",
        missing_question="What is your budget range?",
        unclear_question_prefix="Can you confirm a firm budget range for this project?",
        checklist_confirm_text="Confirm budget amount or range",
    ),
    FieldSpec(
        key="platform_tech",
        label="Platform / tech",
        brief_label="Platform / tech",
        priority=9,
        tier="Tech & Nice-to-haves",
        why_it_matters="WordPress, Shopify, custom, mobile",
        missing_question="Do you have a preferred platform or tech stack (e.g. WordPress, Shopify, Webflow, custom)?",
        unclear_question_prefix="Which platform or tech stack should we commit to?",
        checklist_confirm_text="Confirm target platform or tech stack",
    ),
    FieldSpec(
        key="hosting_domain",
        label="Hosting & domain",
        brief_label="Hosting & domain",
        priority=10,
        tier="Ops & Nice-to-haves",
        why_it_matters="Who owns and pays for them",
        missing_question="Do you already own a domain and hosting account, or should setup be included?",
        unclear_question_prefix="Who owns and pays for the domain and hosting setup?",
        checklist_confirm_text="Confirm domain ownership and hosting setup",
    ),
    FieldSpec(
        key="revisions",
        label="Revisions",
        brief_label="Revisions",
        priority=11,
        tier="Terms & Nice-to-haves",
        why_it_matters="How many rounds are included",
        missing_question="How many rounds of revisions do you expect to be included?",
        unclear_question_prefix="How many revision rounds should we lock into the scope?",
        checklist_confirm_text="Confirm number of included revision rounds",
    ),
)

FIELD_MAP: dict[FieldKey, FieldSpec] = {spec.key: spec for spec in FIELD_SPECS}
ALL_FIELD_KEYS: tuple[FieldKey, ...] = tuple(spec.key for spec in FIELD_SPECS)
MAX_QUESTIONS = 7
