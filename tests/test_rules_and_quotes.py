"""Tests for deterministic extraction across all 11 fields, negations, hedges, and quote checks."""

from app.engine.fields import ALL_FIELD_KEYS
from app.engine.pipeline import analyze_request_sync


def test_ps_example_exact_behaviour() -> None:
    text = "Build a modern website quickly"
    res = analyze_request_sync(text)

    by_field = {fs.field: fs for fs in res.field_summaries}

    assert by_field["project_type"].overall_status == "confirmed"
    assert by_field["project_type"].items[0].value == "Website"

    assert by_field["design_direction"].overall_status == "unclear"
    assert by_field["design_direction"].items[0].quote == "modern"

    assert by_field["deadline"].overall_status == "unclear"
    assert by_field["deadline"].items[0].quote == "quickly"

    for missing_field in (
        "pages",
        "features",
        "definition_of_done",
        "content_assets",
        "budget",
        "platform_tech",
        "hosting_domain",
        "revisions",
    ):
        assert by_field[missing_field].overall_status == "missing"

    # Every confirmed/unclear item must match verbatim in original text
    for item in res.items:
        if item.status != "missing":
            assert item.start is not None and item.end is not None
            assert text[item.start : item.end] == item.quote

    # Check brief never guesses unconfirmed fields
    brief_map = {bf.field: bf for bf in res.brief_fields}
    assert brief_map["project_type"].display_value == "Website"
    assert brief_map["pages"].display_value == "To be confirmed"
    assert brief_map["deadline"].display_value.startswith("To be confirmed")
    assert '"quickly"' in brief_map["deadline"].display_value
    assert brief_map["design_direction"].display_value.startswith("To be confirmed")
    assert '"modern"' in brief_map["design_direction"].display_value

    # Max 7 prioritized questions matching spec priority order
    assert len(res.questions) == 7
    assert [q.field for q in res.questions] == [
        "pages",
        "features",
        "deadline",
        "definition_of_done",
        "content_assets",
        "design_direction",
        "budget",
    ]
    assert '"quickly"' in res.questions[2].question
    assert '"modern"' in res.questions[5].question


def test_all_11_fields_and_out_of_scope_negations() -> None:
    text = (
        "Build an online store on Shopify with Home, Shop, Product, About, and Contact pages. "
        "Needs Stripe payments and contact form, no login needed, maybe add a blog. "
        "Launch by October 15, 2026. Sarah (Marketing Director) will give final approval. "
        "We will provide logo and photos, need help writing text. "
        "Budget is $4,500. Brand colors are #1E3A8A and #F59E0B, style should feel modern. "
        "We already own our domain on Cloudflare. Includes 2 rounds of revisions."
    )
    res = analyze_request_sync(text)
    by_field = {fs.field: fs for fs in res.field_summaries}

    assert len(res.field_summaries) == 11
    assert {fs.field for fs in res.field_summaries} == set(ALL_FIELD_KEYS)

    assert by_field["project_type"].overall_status == "confirmed"
    assert by_field["platform_tech"].overall_status == "confirmed"
    assert any(it.value == "Shopify" for it in by_field["platform_tech"].items)

    assert by_field["pages"].overall_status == "confirmed"
    assert "Home" in by_field["pages"].items[0].value

    # Features has confirmed Stripe & Contact form, confirmed out-of-scope Login, and unclear Blog
    assert by_field["features"].overall_status == "partial"
    feat_statuses = {(it.value, it.status) for it in by_field["features"].items}
    assert ("User login: not required", "confirmed_out_of_scope") in feat_statuses
    assert ("User login / accounts", "confirmed") not in feat_statuses
    assert ("Blog", "unclear") in feat_statuses
    assert any(it.status == "confirmed" and "Payments" in it.value for it in by_field["features"].items)
    assert any(it.status == "confirmed" and "Contact form" in it.value for it in by_field["features"].items)

    assert by_field["deadline"].overall_status == "confirmed"
    assert by_field["definition_of_done"].overall_status == "confirmed"
    assert by_field["content_assets"].overall_status == "confirmed"
    assert by_field["budget"].overall_status == "confirmed"
    assert by_field["hosting_domain"].overall_status == "confirmed"
    assert by_field["revisions"].overall_status == "confirmed"
    assert by_field["design_direction"].overall_status == "partial"

    assert res.grounding.percent_traced == 100.0
    assert "User login: not required" in res.out_of_scope

    for item in res.items:
        if item.status != "missing":
            assert item.start is not None and item.end is not None
            assert text[item.start : item.end] == item.quote


def test_hedges_relative_dates_and_vague_terms_never_mark_confirmed() -> None:
    text = (
        "Maybe build a website or mobile app. "
        "Around 5 pages, ideally by next Friday or ASAP. "
        "Budget around $2,000, keep it cheap and simple."
    )
    res = analyze_request_sync(text)
    by_field = {fs.field: fs for fs in res.field_summaries}

    assert by_field["project_type"].overall_status == "unclear"
    assert by_field["pages"].overall_status == "unclear"
    assert by_field["deadline"].overall_status == "unclear"
    assert by_field["budget"].overall_status == "unclear"
    assert res.grounding.total_confirmed == 0
    assert all(bf.to_be_confirmed for bf in res.brief_fields)
