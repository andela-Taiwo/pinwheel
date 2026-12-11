# Plan

Pinwheel is built in sessions, each with a clear success test. Later sessions build on
earlier ones, and no layer starts until the one below passes its gates.

## How correctness is proven

- **`packaging` is the referee** for versions, specifiers, markers and requirement strings.
  A seeded generator writes strings from the grammar, valid and invalid, and Pinwheel must
  give the same answer: the same normal form, the same order, the same match, the same
  refusal.
- **uv and pip are the referees for resolution.** A seeded generator builds package indexes
  of made-up packages on the local disk (no network, no real packages), with version ranges,
  extras, markers, pre-releases and deliberate conflicts. `uv pip compile` and
  `pip install --dry-run --report` resolve the same requirements against the same index.
  Pinwheel must choose the same versions, or agree that no solution exists. Where the two
  referees disagree with each other, the case is recorded and decided in writing.
- **An independent checker** reads a lockfile, the index and the requirements, and confirms
  every requirement and marker is satisfied, without importing the resolver.
- **Planted bugs.** Deliberately broken parsers and resolvers that the checks must catch.

Every claim is stated with its bounds: "the same versions as uv 0.9 on N generated indexes of
this shape", never "compatible".

## The numbers

- **Versions and specifiers:** zero differences from `packaging` on 100,000 generated strings.
- **Markers and requirements:** zero differences from `packaging` on 100,000 generated
  strings, evaluated in 50 generated environments.
- **Resolution:** the same versions as uv on 10,000 generated indexes, and the same "no
  solution" verdict on every unsatisfiable one, with an explanation that names the conflict.
- **Speed:** a generated index of 2,000 packages with 50,000 versions resolved within a
  stated budget, with benchmarks that fail the build on regression.
- **Teeth:** at least 12 planted bugs, each caught:
  1. pre-releases sorted after the final release;
  2. a dev release of a pre-release sorted wrongly (`1.0a1.dev1` before `1.0a1`);
  3. trailing zeros making `1.0` and `1.0.0` different;
  4. local versions ignored when ordering;
  5. `<1.0` allowing `1.0rc1`;
  6. `>1.0` allowing `1.0.post1`;
  7. `~=1.4.5` allowing `1.5.0`;
  8. names not normalised, so `Foo_Bar` and `foo-bar` are different packages;
  9. a marker comparing versions as strings (`python_version < "3.10"` false on 3.9);
  10. pre-releases chosen when none were asked for and a final release fits;
  11. backtracking that gives up when an older version of an earlier choice would work;
  12. an extra's dependencies left out of the lock.

## Sessions

| # | Session | Success |
|---|---|---|
| 1 | Versions and specifiers complete: wildcards, `~=`, `===`, pre-release handling in sets, and name normalisation | Zero differences on 100,000 generated strings; bugs 1 to 8 caught |
| 2 | Markers and requirements: PEP 508 parsing, extras, marker evaluation in an environment | Zero differences on 100,000 strings in 50 environments; bug 9 caught |
| 3 | The index: the simple repository format read from a local folder, the generated index builder, and the uv and pip referees | Both referees run on every generated index; the builder makes every feature it claims to |
| 4 | Resolution: newest versions first, backtracking, pre-release rules, and explanations of conflicts | The same versions as uv on 10,000 indexes; bugs 10 and 11 caught |
| 5 | The lockfile: writing, reading and checking it, extras and markers included, and the independent checker | Every lock passes the checker; bug 12 caught |
| 6 | The command line: `lock`, `why`, `check`, `tree`, readable errors | The same choices through the command as through the library |
| 7 | Scale: the 2,000-package index, profiling and benchmarks | Within budget; benchmarks fail the build on regression |

## Out of scope

Building or installing packages, downloading from PyPI or any network index, source
distributions, and editable installs. The hours go to resolving exactly.
