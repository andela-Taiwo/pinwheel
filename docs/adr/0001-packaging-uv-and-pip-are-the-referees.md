# 0001: packaging, uv and pip are the referees

## Status

Accepted

## Context

Python versioning is full of rules people get almost right: `1.0rc1` comes before `1.0`,
`1.0.dev1` before `1.0a1`, `1.0` equals `1.0.0`, `<1.0` excludes `1.0rc1`, `>1.0` excludes
`1.0.post1`. A resolver built on almost-right rules produces a lockfile that installs, and
then installs the wrong thing. Resolution itself is a search problem where a resolver that
gives up too early reports "no solution" for a requirement set that has one.

## Decision

- The `packaging` library is the referee for versions, specifiers, markers and requirement
  strings. It is a test dependency only; Pinwheel never imports it.
- uv and pip are the referees for resolution, run by the tests against generated package
  indexes on the local disk. The packages are made up; nothing is downloaded.
- Every comparison is generated from a fixed seed, and every difference is shrunk to a
  minimal case and kept as a test.
- When uv and pip disagree with each other, the case is recorded, and which behaviour
  Pinwheel follows is decided and written down.

## Consequences

- Every rule can be checked against the tools Python developers already rely on.
- Results are tied to the referee versions, recorded with each claim.
- A rule all three share and get wrong cannot be caught by comparison; the independent lock
  checker and planted bugs cover part of that gap.
