"""Version specifiers: `==`, `!=`, `<`, `<=`, `>`, `>=`, and comma-separated sets of them.

PEP 440's rules beyond plain comparison:

- `==V` and `!=V` ignore a candidate's local part when V has none, so `==1.0` matches
  `1.0+ubuntu1`.
- `<=V` and `>=V` compare the candidate without its local part.
- `<V` does not match a pre-release of V itself unless V is a pre-release: `<1.0` excludes
  `1.0rc1` (and `1.0.dev0`) but matches `0.9rc1`.
- `>V` does not match a post-release of V itself unless V is a post-release, nor a local
  version of V: `>1.0` excludes `1.0.post1` and `1.0+local`.
- Local versions may only be written after `==` and `!=`.

Whether pre-releases are wanted at all is the caller's decision (`prereleases=`), as in the
packaging library; with `prereleases=True` only the rules above apply. Wildcards (`==1.*`),
`~=` and `===` are refused as not supported yet.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from pinwheel.version import InvalidVersion, Version

_SPEC = re.compile(r"^\s*(?P<op>===|~=|==|!=|<=|>=|<|>)\s*(?P<version>[^\s,;]*)\s*$")


class InvalidSpecifier(ValueError):
    """The text is not a version specifier."""


class UnsupportedSpecifier(InvalidSpecifier):
    """A valid specifier that this version of Pinwheel cannot evaluate yet."""


@dataclass(frozen=True)
class Specifier:
    operator: str
    version: Version

    @classmethod
    def parse(cls, text: str) -> Specifier:
        m = _SPEC.match(text)
        if m is None:
            raise InvalidSpecifier(f"{text!r} is not a version specifier")
        op, written = m["op"], m["version"]
        if op in ("~=", "==="):
            raise UnsupportedSpecifier(f"{op} is not supported yet ({text!r})")
        if written.endswith(".*"):
            raise UnsupportedSpecifier(f"wildcards are not supported yet ({text!r})")
        try:
            version = Version.parse(written)
        except InvalidVersion as exc:
            raise InvalidSpecifier(f"{text!r}: {exc}") from exc
        if version.local is not None and op not in ("==", "!="):
            raise InvalidSpecifier(f"{text!r}: a local version is only allowed after == or !=")
        return cls(op, version)

    def __str__(self) -> str:
        return f"{self.operator}{self.version}"

    def contains(self, candidate: Version, prereleases: bool = False) -> bool:
        if candidate.is_prerelease and not prereleases:
            return False
        spec = self.version
        if self.operator == "==":
            return self._equal(candidate)
        if self.operator == "!=":
            return not self._equal(candidate)
        if self.operator == "<=":
            return candidate.public <= spec
        if self.operator == ">=":
            return candidate.public >= spec
        if self.operator == "<":
            if not candidate < spec:
                return False
            return not (
                not spec.is_prerelease and candidate.is_prerelease and candidate.base == spec.base
            )
        if self.operator == ">":
            if not candidate > spec:
                return False
            if not spec.is_postrelease and candidate.is_postrelease and candidate.base == spec.base:
                return False
            return not (candidate.local is not None and candidate.base == spec.base)
        raise AssertionError(f"unknown operator {self.operator}")  # pragma: no cover

    def _equal(self, candidate: Version) -> bool:
        if self.version.local is None:
            candidate = candidate.public
        return candidate == self.version


@dataclass(frozen=True)
class SpecifierSet:
    specifiers: tuple[Specifier, ...]

    @classmethod
    def parse(cls, text: str) -> SpecifierSet:
        """A comma-separated set; empty text means any version."""
        parts = [p for p in text.split(",")]
        if text.strip() == "":
            return cls(())
        return cls(tuple(Specifier.parse(p) for p in parts))

    def contains(self, candidate: Version, prereleases: bool = False) -> bool:
        if candidate.is_prerelease and not prereleases:
            return False
        return all(s.contains(candidate, prereleases=prereleases) for s in self.specifiers)
