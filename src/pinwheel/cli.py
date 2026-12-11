"""The pinwheel command. Only reports its version until the first session adds commands."""

import sys

from pinwheel import __version__


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args in (["--version"], ["-V"]):
        print(f"pinwheel {__version__}")
        return 0
    print(f"pinwheel {__version__}: no commands yet (see docs/PLAN.md)", file=sys.stderr)
    return 2
