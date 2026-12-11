"""PEP 440 versions: parsing every accepted spelling, the canonical form, and ordering.

A version is

    [N!]N(.N)*[{a|b|rc}N][.postN][.devN][+local]

and many other spellings normalise to it: a leading "v", any case, "alpha", "beta", "c",
"pre" and "preview" for the pre-release kinds, "-", "_" or "." (or nothing) as separators,
"rev" or "r" for post, an implicit post release written "-N", and missing numbers meaning 0.

Ordering follows PEP 440: release segments compare as numbers with trailing zeros ignored;
a dev release of anything sorts before it; pre-releases sort before the final release, and
post-releases after; a local version sorts after the same public version, with its parts
compared numbers above words.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import total_ordering

_PRE_NAMES = {
    "a": "a",
    "alpha": "a",
    "b": "b",
    "beta": "b",
    "rc": "rc",
    "c": "rc",
    "pre": "rc",
    "preview": "rc",
}

_PATTERN = re.compile(
    r"""
    ^\s*v?
    (?:(?P<epoch>[0-9]+)!)?
    (?P<release>[0-9]+(?:\.[0-9]+)*)
    (?:[-_.]?(?P<pre_l>alpha|a|beta|b|preview|pre|c|rc)[-_.]?(?P<pre_n>[0-9]+)?)?
    (?:-(?P<post_n1>[0-9]+)|[-_.]?(?P<post_l>post|rev|r)[-_.]?(?P<post_n2>[0-9]+)?)?
    (?:[-_.]?(?P<dev_l>dev)[-_.]?(?P<dev_n>[0-9]+)?)?
    (?:\+(?P<local>[a-z0-9]+(?:[-_.][a-z0-9]+)*))?
    \s*$
    """,
    re.VERBOSE | re.IGNORECASE,
)


class InvalidVersion(ValueError):
    """The text is not a PEP 440 version."""


def _local_key(part: str) -> tuple[int, int | str]:
    # Numbers sort above words; words compare as lower-case text.
    return (1, int(part)) if part.isdigit() else (0, part)


@total_ordering
@dataclass(frozen=True, eq=False)
class Version:
    epoch: int
    release: tuple[int, ...]
    pre: tuple[str, int] | None
    post: int | None
    dev: int | None
    local: tuple[str, ...] | None

    @classmethod
    def parse(cls, text: str) -> Version:
        m = _PATTERN.match(text)
        if m is None:
            raise InvalidVersion(f"{text!r} is not a valid version")
        pre = None
        if m["pre_l"]:
            pre = (_PRE_NAMES[m["pre_l"].lower()], int(m["pre_n"] or 0))
        post = None
        if m["post_n1"]:
            post = int(m["post_n1"])
        elif m["post_l"]:
            post = int(m["post_n2"] or 0)
        local = None
        if m["local"]:
            local = tuple(
                str(int(p)) if p.isdigit() else p for p in re.split(r"[-_.]", m["local"].lower())
            )
        return cls(
            epoch=int(m["epoch"] or 0),
            release=tuple(int(n) for n in m["release"].split(".")),
            pre=pre,
            post=post,
            dev=int(m["dev_n"] or 0) if m["dev_l"] else None,
            local=local,
        )

    def __str__(self) -> str:
        out = f"{self.epoch}!" if self.epoch else ""
        out += ".".join(str(n) for n in self.release)
        if self.pre is not None:
            out += f"{self.pre[0]}{self.pre[1]}"
        if self.post is not None:
            out += f".post{self.post}"
        if self.dev is not None:
            out += f".dev{self.dev}"
        if self.local is not None:
            out += "+" + ".".join(self.local)
        return out

    @property
    def public(self) -> Version:
        """The same version without its local part."""
        return Version(self.epoch, self.release, self.pre, self.post, self.dev, None)

    @property
    def base(self) -> Version:
        """Only the epoch and release: no pre, post, dev or local part."""
        return Version(self.epoch, self.release, None, None, None, None)

    @property
    def is_prerelease(self) -> bool:
        return self.pre is not None or self.dev is not None

    @property
    def is_postrelease(self) -> bool:
        return self.post is not None

    def _key(self) -> tuple[object, ...]:
        release = list(self.release)
        while len(release) > 1 and release[-1] == 0:
            release.pop()
        # A dev release with no pre or post part sorts before every pre-release of it.
        if self.pre is None and self.post is None and self.dev is not None:
            pre: tuple[int, str, int] = (-1, "", 0)
        elif self.pre is None:
            pre = (1, "", 0)
        else:
            pre = (0, self.pre[0], self.pre[1])
        post = (-1, 0) if self.post is None else (0, self.post)
        dev = (1, 0) if self.dev is None else (0, self.dev)
        local: tuple[tuple[int, int | str], ...] | tuple[tuple[int]] = (
            ((-1,),) if self.local is None else tuple(_local_key(p) for p in self.local)
        )
        return (self.epoch, tuple(release), pre, post, dev, local)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self._key() == other._key()

    def __lt__(self, other: Version) -> bool:
        return self._key() < other._key()

    def __hash__(self) -> int:
        return hash(self._key())
