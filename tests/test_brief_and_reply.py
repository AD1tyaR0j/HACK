"""Tests for template brief, checklist, max-7 questions, and client-reply diff."""

from app.engine.pipeline import apply_client_reply_sync


def test_client_reply_upgrades_unclear_and_missing_fields_with_before_after_diff() -> None:
    original = "Build a modern website quickly"
    reply = (
        "1. Home, Services, About, Contact\n"
        "2. Contact form and appointment booking, no login needed\n"
        "3. Target launch date is June 10, 2026\n"
        "4. Maya will sign off\n"
        "5. We have the logo and photos ready, need help writing text\n"
        "6. stripe.com and linear.app\n"
        "7. Budget: $3,000"
    )

    diff = apply_client_reply_sync(original_text=original, reply_text=reply)

    assert diff.resolved_count == 7
    assert diff.still_open_count == 3  # platform_tech, hosting_domain, revisions

    after_fields = {bf.field: bf for bf in diff.after.brief_fields}
    assert after_fields["project_type"].display_value == "Website"
    assert "Home" in after_fields["pages"].display_value
    assert "Contact form" in after_fields["features"].display_value
    assert "User login: not required" in after_fields["features"].display_value
    assert after_fields["deadline"].display_value == "June 10, 2026"
    assert after_fields["definition_of_done"].display_value == "Maya will sign off"
    assert "Client supplies" in after_fields["content_assets"].display_value
    assert "Provider supplies" in after_fields["content_assets"].display_value
    assert "stripe.com" in after_fields["design_direction"].display_value
    assert after_fields["budget"].display_value == "$3,000"

    # Unanswered fields stay To be confirmed
    assert after_fields["platform_tech"].display_value == "To be confirmed"
    assert after_fields["hosting_domain"].display_value == "To be confirmed"
    assert after_fields["revisions"].display_value == "To be confirmed"

    # Questions drop from 7 down to the remaining 3
    assert len(diff.after.questions) == 3
    assert [q.field for q in diff.after.questions] == [
        "platform_tech",
        "hosting_domain",
        "revisions",
    ]

    # Verify every reply quote exists verbatim inside reply_text
    for item in diff.after.items:
        if item.source == "reply" and item.status != "missing":
            assert item.start is not None and item.end is not None
            assert reply[item.start : item.end] == item.quote

    # Checklist confirmed_scope contains no unconfirmed items
    confirmed_chk = [c for c in diff.after.checklist if c.section == "confirmed_scope"]
    confirm_chk = [c for c in diff.after.checklist if c.section == "confirm_with_client"]
    assert len(confirmed_chk) >= 7
    assert len(confirm_chk) == 3
