# SPDX-License-Identifier: Apache-2.0
"""Build artifact-bound retained evidence and emit non-binding Decision Cards."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from roadpatch_core.core import evaluate_bytes
from tools import build_neutral_evidence as builder


def _card(spec: builder.EvidenceSpec) -> dict[str, Any]:
    evidence = builder.build_evidence(spec)
    evidence_raw = builder.canonical_json_bytes(evidence)
    decision = evaluate_bytes(evidence_raw)
    return {
        "schema_version": 1,
        "product": "RoadPatch",
        "category": "Locality Evaluation System for Open Road-Damage Models",
        "locality": evidence["locality"],
        "source_artifacts": evidence["source_artifacts"],
        "evidence_sha256": hashlib.sha256(evidence_raw).hexdigest(),
        "metrics": evidence["metrics"],
        "audit": {
            "byte_overlap_count": evidence["audit"]["byte_overlap_count"],
            "source_group_overlap_count": evidence["audit"][
                "source_group_overlap_count"
            ],
            "leakage_detected": evidence["audit"]["leakage_detected"],
        },
        "taxonomy_compatible": evidence["taxonomy_audit"]["compatible"],
        "state": decision["state"],
        "reasons": decision["reasons"],
        "deployment_authority": decision["deployment_authority"],
        "limitations": decision["limitations"],
    }


def build_decision_cards(locality: str = "all") -> list[dict[str, Any]]:
    specs = (
        builder.SPECS
        if locality == "all"
        else tuple(spec for spec in builder.SPECS if spec.key == locality)
    )
    if not specs:
        raise ValueError(f"unknown retained locality: {locality}")
    return [_card(spec) for spec in specs]


def canonical_json_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="roadpatch retained",
        description=(
            "Build retained evidence from shipped reports and manifests, then "
            "emit non-binding Decision Cards."
        ),
    )
    parser.add_argument(
        "--locality",
        choices=("all", "poland", "morocco"),
        default="all",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write JSON to this path instead of standard output",
    )
    arguments = parser.parse_args(argv)
    try:
        payload = canonical_json_bytes(
            {"decision_cards": build_decision_cards(arguments.locality)}
        )
        if arguments.output:
            arguments.output.parent.mkdir(parents=True, exist_ok=True)
            arguments.output.write_bytes(payload)
            print(
                f"wrote {arguments.output} "
                f"sha256={hashlib.sha256(payload).hexdigest()}"
            )
        else:
            sys.stdout.buffer.write(payload)
    except (OSError, ValueError) as error:
        print(f"RoadPatch retained evaluation failed: {error}", file=sys.stderr)
        return 1
    return 0
