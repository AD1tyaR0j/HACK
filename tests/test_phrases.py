"""Tests for Step 2 exact-offset phrase splitting."""

from app.engine.phrases import split_into_phrases


def test_phrases_preserve_exact_offsets_multiline_and_bullets() -> None:
    text = (
        "Hi team,\n"
        "- Build a website with Home, About, Contact.\n"
        "1. Launch by June 15, 2026; budget is $3,500.\n"
        "Reference: stripe.com and e.g. linear.app."
    )
    phrases = split_into_phrases(text)

    assert len(phrases) == 5
    for p in phrases:
        assert text[p.start : p.end] == p.text
        assert not p.text.startswith(("-", "1.", " "))

    assert phrases[0].text == "Hi team,"
    assert phrases[1].text == "Build a website with Home, About, Contact."
    assert phrases[2].text == "Launch by June 15, 2026"
    assert phrases[3].text == "budget is $3,500."
    assert phrases[4].text == "Reference: stripe.com and e.g. linear.app."


def test_phrases_do_not_split_decimals_or_abbreviations() -> None:
    text = "Budget is $3.5k approx. Next.js site like linear.app!"
    phrases = split_into_phrases(text)
    for p in phrases:
        assert text[p.start : p.end] == p.text
    assert len(phrases) == 2
    assert phrases[0].text == "Budget is $3.5k approx."
    assert phrases[1].text == "Next.js site like linear.app!"
