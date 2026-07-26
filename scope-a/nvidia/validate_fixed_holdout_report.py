#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate the minimum report contract consumed by RoadPatch."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any


def validate_report(document: Any, expected_classes: tuple[str, ...]) -> list[str]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return ["report must be a JSON object"]
    aggregate = document.get("aggregate")
    per_class = document.get("per_class")
    if not isinstance(aggregate, dict):
        errors.append("aggregate must be an object")
    else:
        value = aggregate.get("map50")
        if not (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and 0 <= value <= 1
        ):
            errors.append("aggregate.map50 must be a finite metric from 0 to 1")
    if not isinstance(per_class, dict):
        errors.append("per_class must be an object")
    elif set(per_class) != set(expected_classes):
        errors.append(
            "per_class keys must match exactly: " + ", ".join(expected_classes)
        )
    else:
        for class_name in expected_classes:
            entry = per_class[class_name]
            value = entry.get("ap50") if isinstance(entry, dict) else None
            if not (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
                and 0 <= value <= 1
            ):
                errors.append(
                    f"per_class.{class_name}.ap50 must be a finite metric "
                    "from 0 to 1"
                )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report", type=Path)
    parser.add_argument(
        "--classes",
        required=True,
        help="comma-separated expected class names",
    )
    arguments = parser.parse_args(argv)
    expected = tuple(item.strip() for item in arguments.classes.split(","))
    try:
        document = json.loads(arguments.report.read_bytes())
        errors = validate_report(document, expected)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"report validation failed: {error}", file=sys.stderr)
        return 1
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print(f"valid RoadPatch fixed-holdout report: {arguments.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
