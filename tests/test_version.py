"""Versions, checked against the packaging library on hand-picked and generated strings."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from packaging.version import InvalidVersion as TheirInvalid
from packaging.version import Version as TheirVersion

from pinwheel.version import InvalidVersion, Version

SETTINGS = settings(max_examples=2000, deadline=None, derandomize=True)


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("1.0", "1.0"),
        ("v1.0", "1.0"),
        ("1.0.0", "1.0.0"),
        ("01.002", "1.2"),
        ("1!2.0", "1!2.0"),
        ("0!1.0", "1.0"),
        ("1.0alpha", "1.0a0"),
        ("1.0-beta.2", "1.0b2"),
        ("1.0c1", "1.0rc1"),
        ("1.0.preview_3", "1.0rc3"),
        ("1.0-1", "1.0.post1"),
        ("1.0rev", "1.0.post0"),
        ("1.0_r2", "1.0.post2"),
        ("1.0.dev", "1.0.dev0"),
        ("1.0a1.post2.dev3", "1.0a1.post2.dev3"),
        ("1.0+Ubuntu-1_01", "1.0+ubuntu.1.1"),
        ("  1.0  ", "1.0"),
    ],
)
def test_spellings_normalise_to_the_canonical_form(text: str, canonical: str) -> None:
    assert str(Version.parse(text)) == canonical
    assert canonical == str(TheirVersion(text))


@pytest.mark.parametrize("text", ["", "1.", ".1", "1..0", "1.0+", "1.0+a..b", "1.0 x", "a1.0"])
def test_non_versions_are_refused(text: str) -> None:
    with pytest.raises(InvalidVersion):
        Version.parse(text)
    with pytest.raises(TheirInvalid):
        TheirVersion(text)


def test_the_order_pep_440_gives() -> None:
    texts = [
        "1.0.dev0",
        "1.0a1.dev1",
        "1.0a1",
        "1.0a1.post1",
        "1.0b2",
        "1.0rc1",
        "1.0",
        "1.0+abc",
        "1.0+abc.5",
        "1.0+5",
        "1.0.post1.dev1",
        "1.0.post1",
        "1.1",
        "1!0.1",
    ]
    versions = [Version.parse(t) for t in texts]
    assert versions == sorted(versions)
    assert Version.parse("1.0") == Version.parse("1.0.0")
    assert Version.parse("1.0") != Version.parse("1.0+local")


# Generated version strings: canonical parts in every accepted spelling, and some junk.
numbers = st.integers(0, 12).map(str) | st.just("007")
separators = st.sampled_from(["", ".", "-", "_"])
pre_names = st.sampled_from(["a", "alpha", "b", "beta", "rc", "c", "pre", "preview", "A", "RC"])
post_names = st.sampled_from(["post", "rev", "r", "POST"])
local_parts = st.sampled_from(["abc", "1", "01", "x2", "ubuntu", "7"])


@st.composite
def version_texts(draw: st.DrawFn) -> str:
    text = draw(st.sampled_from(["", "", "v"]))
    if draw(st.booleans()):
        text += draw(numbers) + "!"
    text += ".".join(draw(st.lists(numbers, min_size=1, max_size=4)))
    if draw(st.booleans()):
        text += draw(separators) + draw(pre_names)
        if draw(st.booleans()):
            text += draw(separators) + draw(numbers)
    if draw(st.booleans()):
        if draw(st.booleans()):
            text += "-" + draw(numbers)
        else:
            text += draw(separators) + draw(post_names)
            if draw(st.booleans()):
                text += draw(separators) + draw(numbers)
    if draw(st.booleans()):
        text += draw(separators) + "dev"
        if draw(st.booleans()):
            text += draw(separators) + draw(numbers)
    if draw(st.booleans()):
        parts = draw(st.lists(local_parts, min_size=1, max_size=3))
        text += "+" + draw(separators.filter(bool)).join(parts)
    if draw(st.integers(0, 9)) == 0:
        text += draw(st.sampled_from([".", "+", "-", "x", "..1", "!"]))
    return text


def _ours(text: str) -> Version | None:
    try:
        return Version.parse(text)
    except InvalidVersion:
        return None


def _theirs(text: str) -> TheirVersion | None:
    try:
        return TheirVersion(text)
    except TheirInvalid:
        return None


@SETTINGS
@given(version_texts())
def test_generated_versions_parse_and_normalise_as_packaging_does(text: str) -> None:
    ours, theirs = _ours(text), _theirs(text)
    assert (ours is None) == (theirs is None), text
    if ours is not None:
        assert str(ours) == str(theirs)


@SETTINGS
@given(version_texts(), version_texts())
def test_generated_versions_order_as_packaging_orders_them(a: str, b: str) -> None:
    ours_a, ours_b, theirs_a, theirs_b = _ours(a), _ours(b), _theirs(a), _theirs(b)
    if ours_a is None or ours_b is None or theirs_a is None or theirs_b is None:
        return
    assert (ours_a < ours_b) == (theirs_a < theirs_b), (a, b)
    assert (ours_a == ours_b) == (theirs_a == theirs_b), (a, b)
    assert (hash(ours_a) == hash(ours_b)) or ours_a != ours_b
