from app.engine.models import Status
from app.engine.pipeline import update


def status(resp, slot):
    return next(s.status for s in resp.after.slots if s.slot == slot)


def test_reply_resolves_hedged_feature():
    u = update("Website with a contact form, maybe a blog.", "Yes, we need the blog too.", [])
    feats = {i.value.lower(): i.status for i in u.after.items if i.slot == "features"}
    assert feats["blog"] == Status.confirmed
    assert "to confirm" not in u.after.brief_markdown


def test_reply_excludes_feature():
    u = update("Website with a contact form, maybe a blog.", "No blog for now.", [])
    blog = [i for i in u.after.items if i.value.lower() == "blog"]
    assert len(blog) == 1 and blog[0].excluded


def test_reply_replaces_deadline():
    u = update("Launch by 15 March 2027.", "Change of plan: launch by 20 March 2027.", [])
    vals = [i.value for i in u.after.items if i.slot == "deadline"]
    assert vals == ["20 March 2027"]


def test_hedged_reply_stays_unclear():
    u = update("Build a modern website quickly", "Probably in 2 weeks or so.", [])
    assert status(u, "deadline") == Status.unclear


def test_numbered_answer_maps_to_question_slot():
    from app.engine.pipeline import review
    r = review("Build a modern website quickly")
    n_pages = next(n for n, q in enumerate(r.questions, 1) if q.slot == "pages")
    u = update(r.original, f"{n_pages}. Home, Services, Contact", r.questions)
    pages = [i for i in u.after.items if i.slot == "pages"]
    assert pages and pages[0].value == "Home, Services, Contact" and pages[0].status == Status.confirmed


def test_numbered_answer_does_not_override_rules():
    from app.engine.pipeline import review
    r = review("Build a modern website quickly")
    n_pages = next(n for n, q in enumerate(r.questions, 1) if q.slot == "pages")
    u = update(r.original, f"{n_pages}. Contact form and booking", r.questions)
    assert not [i for i in u.after.items if i.slot == "pages"]
    assert {i.value.lower() for i in u.after.items if i.slot == "features"} == {"contact form", "booking"}
