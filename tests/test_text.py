from app.engine.text import find_quote, segment


def test_find_quote_exact():
    t = "We need a contact form."
    s, e = find_quote(t, "contact form")
    assert t[s:e] == "contact form"


def test_find_quote_case_whitespace_smart_quotes():
    t = "Our   “Premium”\nplan  isn’t needed"
    s, e = find_quote(t, '"premium" plan isn\'t NEEDED')
    assert t[s:e] == "“Premium”\nplan  isn’t needed"


def test_find_quote_rejects_invented():
    assert find_quote("Build a modern website quickly", "budget of $5,000") is None
    assert find_quote("Build a website", "") is None


def test_segment_offsets_are_exact():
    t = "Hi there.\n- 5 pages\n- Contact form; no login"
    for c in segment(t):
        assert t[c.start:c.end] == c.text
    assert [c.text for c in segment(t)] == ["Hi there", "5 pages", "Contact form", "no login"]


def test_segment_keeps_rs_abbreviation():
    assert [c.text for c in segment("Budget is Rs. 40,000 total.")] == ["Budget is Rs. 40,000 total"]
