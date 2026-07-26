#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify the exact proposed NVIDIA Day-1 starting weight."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


METADATA = Path(__file__).with_name("candidate-model.json")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("weight", type=Path)
    arguments = parser.parse_args(argv)
    try:
        metadata = json.loads(METADATA.read_bytes())
        expected = metadata["sha256"]
        observed = hashlib.sha256(arguments.weight.read_bytes()).hexdigest()
    except (OSError, KeyError, json.JSONDecodeError) as error:
        print(f"candidate-weight verification failed: {error}", file=sys.stderr)
        return 1
    if observed != expected:
        print(
            f"candidate-weight digest mismatch: expected {expected}, "
            f"observed {observed}",
            file=sys.stderr,
        )
        return 1
    print(
        f"verified {metadata['ngc_model']}:{metadata['version']} "
        f"sha256={observed}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
