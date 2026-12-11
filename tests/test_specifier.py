"""Specifiers, checked against the packaging library on hand-picked and generated cases."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from packaging.specifiers import InvalidSpecifier as TheirInvalid
from packaging.specifiers import SpecifierSet as TheirSet
from packaging.version import Version as TheirVersion

from pinwheel.specifier import InvalidSpecifier, SpecifierSet, UnsupportedSpecifier
from pinwheel.version import Version
from tests.test_version import version_texts

SETTINGS = settings(max_examples=2000, deadline=None, derandomize=True)


@pytest.mark.parametrize(
    ("spec", "version", "expected"),
    [
        ("==1.0", "1.0.0", True),
        ("==1.0", "1.0+ubuntu1", True),
        ("==1.0+a", "1.0", False),
        ("!=1.0", "1.0+x", False),
        ("<1.0", "1.0rc1", False),
        ("<1.0", "1.0.dev0", False),
        ("<1.0", "0.9rc1", True),
        ("<1.0rc2", "1.0rc1", True),
        (">1.0", "1.0.post1", False),
        (">1.0", "1.0+local", False),
        (">1.0", "1.1.post1", True),
        (">1.0.post1", "1.0.post2", True),
        ("<=1.0", "1.0+local", True),
        (">=1.0", "1.0+local", True),
        (">=1.0, <2", "1.5", True),
        (">=1.0, !=1.5", "1.5.0", False),
        ("", "7", True),
    ],
)
def test_pep_440_rules_by_hand(spec: str, version: str, expected: bool) -> None:
    ours = SpecifierSet.parse(spec).contains(Version.parse(version), prereleases=True)
    theirs = TheirSet(spec).contains(TheirVersion(version), prereleases=True)
    assert ours == theirs == expected


def test_pre_releases_are_excluded_unless_asked_for() -> None:
    spec = SpecifierSet.parse(">=1.0")
    assert not spec.contains(Version.parse("2.0b1"))
    assert spec.contains(Version.parse("2.0b1"), prereleases=True)


@pytest.mark.parametrize("text", ["<1.0+local", ">=1.0+x", "=1.0", "1.0", ">= 1..0", "<>1.0"])
def test_non_specifiers_are_refused(text: str) -> None:
    with pytest.raises(InvalidSpecifier):
        SpecifierSet.parse(text)
    with pytest.raises(TheirInvalid):
        TheirSet(text)


@pytest.mark.parametrize("text", ["==1.*", "~=1.4", "===foo"])
def test_valid_specifiers_not_yet_supported_are_named(text: str) -> None:
    with pytest.raises(UnsupportedSpecifier):
        SpecifierSet.parse(text)
    TheirSet(text)  # valid to the referee


operators = st.sampled_from(["==", "!=", "<", "<=", ">", ">="])


@st.composite
def specifier_texts(draw: st.DrawFn) -> str:
    parts = []
    for _ in range(draw(st.integers(1, 3))):
        op = draw(operators)
        version = draw(version_texts())
        if op not in ("==", "!=") and draw(st.integers(0, 4)) > 0:
            version = version.split("+")[0]  # mostly valid, sometimes a refused local
        parts.append(op + draw(st.sampled_from(["", " "])) + version)
    return ",".join(parts)


@SETTINGS
@given(specifier_texts(), version_texts(), st.booleans())
def test_generated_specifiers_match_packaging(spec: str, version: str, pre: bool) -> None:
    try:
        theirs_set = TheirSet(spec)
        their_version = TheirVersion(version)
    except Exception:
        return
    try:
        ours_set = SpecifierSet.parse(spec)
    except InvalidSpecifier:
        pytest.fail(f"refused {spec!r}, which packaging accepts")
    ours = ours_set.contains(Version.parse(version), prereleases=pre)
    assert ours == theirs_set.contains(their_version, prereleases=pre), (spec, version, pre)


@SETTINGS
@given(specifier_texts())
def test_generated_specifiers_are_accepted_exactly_when_packaging_accepts_them(spec: str) -> None:
    try:
        TheirSet(spec)
        theirs_ok = True
    except TheirInvalid:
        theirs_ok = False
    try:
        SpecifierSet.parse(spec)
        ours_ok = True
    except InvalidSpecifier:
        ours_ok = False
    assert ours_ok == theirs_ok, spec


@st.composite
def near_misses(draw: st.DrawFn) -> tuple[str, str]:
    """A specifier and a candidate built from the same release, where the special rules bite."""
    op = draw(operators)
    release = ".".join(draw(st.lists(st.integers(0, 3).map(str), min_size=1, max_size=3)))
    spec_version = release + draw(st.sampled_from(["", "rc1", ".post1", ".dev0", ".0"]))
    if op in ("==", "!=") and draw(st.booleans()):
        spec_version += "+abc"
    candidate = release + draw(st.sampled_from(["", ".0", "a1", "rc1"]))
    candidate += draw(st.sampled_from(["", "", ".post1", ".post2"]))
    candidate += draw(st.sampled_from(["", "", ".dev0"]))
    candidate += draw(st.sampled_from(["", "", "+abc", "+5"]))
    return op + spec_version, candidate


@SETTINGS
@given(near_misses(), st.booleans())
def test_candidates_near_the_boundary_match_packaging(case: tuple[str, str], pre: bool) -> None:
    spec, version = case
    ours = SpecifierSet.parse(spec).contains(Version.parse(version), prereleases=pre)
    theirs = TheirSet(spec).contains(TheirVersion(version), prereleases=pre)
    assert ours == theirs, (spec, version, pre)
