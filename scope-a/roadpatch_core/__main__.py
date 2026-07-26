# SPDX-License-Identifier: Apache-2.0
"""Command-line entry points for RoadPatch and its developer evidence core."""

from __future__ import annotations

import sys

from . import core


def main(argv: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    if not arguments:
        print(
            "usage: python3 -m roadpatch_core "
            "{retained|debug-evidence} [arguments]",
            file=sys.stderr,
        )
        return 2
    command, *rest = arguments
    if command == "retained":
        from . import pipeline

        return pipeline.main(rest)
    if command == "debug-evidence":
        return core.main(rest)
    print(
        f"unknown command {command!r}; expected retained or debug-evidence",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
