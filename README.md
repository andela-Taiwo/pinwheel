# Pinwheel

A Python dependency resolver and lockfile tool, written from scratch. Point it at a
`pyproject.toml` and it works out one exact version of every package you need, writes a
lockfile, and can tell you why each version was chosen:

```bash
pinwheel lock                 # pyproject.toml -> pinwheel.lock
pinwheel why urllib3          # the chain of requirements that put this version here
pinwheel check                # does the environment match the lock?
```

> **Status: foundation only.** The project layout, tooling, PEP 440 versions (parsing,
> normalising and ordering) and version specifiers (`==`, `!=`, `<`, `<=`, `>`, `>=`) exist
> and are tested against the `packaging` library. Wildcards, `~=`, markers, requirements, the
> package index, the resolver and the lockfile are not built yet. See [the plan](docs/PLAN.md).

## What it will do

- **Read requirements** the way pip does: names normalised, extras, version specifiers and
  environment markers (`python_version`, `sys_platform`, and the rest).
- **Read a package index** in the simple repository format, from a local folder or file URL.
- **Resolve** with backtracking: the newest versions that satisfy everything, pre-releases
  only when asked for, and a clear explanation when nothing can.
- **Lock** to a readable file with exact versions and hashes, and check an environment
  against it.
- **Explain** every choice and every conflict.

## How it is proven

- **`packaging` is the referee for versions, specifiers and markers.** Generated strings go
  to both, and the answers must match.
- **uv and pip are the referees for resolution.** Generated package indexes, made-up packages
  on the local disk only, are resolved by Pinwheel and by `uv pip compile`, and the two must
  pick the same versions, or both prove no solution exists.
- **An independent checker** confirms that a lockfile satisfies every requirement and marker,
  without importing the resolver.
- **Planted bugs.** Deliberately broken resolvers that the checks must catch.

## What exists today

| Module | What it does |
|---|---|
| `pinwheel.version` | PEP 440 versions: every accepted spelling, normalised to the canonical form, and ordered exactly as `packaging` orders them (epochs, pre, post, dev and local segments) |
| `pinwheel.specifier` | Version specifiers and sets with `==`, `!=`, `<`, `<=`, `>`, `>=`, including PEP 440's special rules for local versions and for pre and post-releases of the boundary version |

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12.

```bash
make setup   # install locked dependencies
make check   # lint, format check, type check and tests
make help    # list every target
```

## Layout

```
src/pinwheel/  # the tool
tests/         # unit tests and the comparisons with packaging
docs/PLAN.md   # what is being built, in order, and the numbers it is held to
docs/adr/      # architecture decision records
```

## Licence

MIT. See [LICENSE](LICENSE).
