# SPDX-License-Identifier: Apache-2.0
"""Validate neutral experiment evidence and describe its measured outcome."""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any


EVIDENCE_INVALID_OR_INSUFFICIENT = "EVIDENCE_INVALID_OR_INSUFFICIENT"
NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN = "NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN"
MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED = "MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED"


def _is_nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_metric(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return 0 <= value <= 1
    if isinstance(value, float):
        return math.isfinite(value) and 0.0 <= value <= 1.0
    return False


def _is_sha256(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _required_object(
    parent: dict[str, Any], key: str, path: str, errors: list[str]
) -> dict[str, Any]:
    value = parent.get(key)
    if not isinstance(value, dict):
        errors.append(f"{path}.{key} must be an object")
        return {}
    return value


def _required_string(
    parent: dict[str, Any], key: str, path: str, errors: list[str]
) -> None:
    if not _is_nonempty_string(parent.get(key)):
        errors.append(f"{path}.{key} must be a non-empty string")


def _validate_metric_set(metrics: dict[str, Any], path: str, errors: list[str]) -> None:
    if not _is_metric(metrics.get("map50")):
        errors.append(f"{path}.map50 must be a finite number from 0 to 1")
    if "D40_ap50" in metrics and not _is_metric(metrics["D40_ap50"]):
        errors.append(f"{path}.D40_ap50 must be a finite number from 0 to 1")


def validate_evidence(evidence: Any) -> list[str]:
    """Return deterministic trust-boundary errors for neutral evidence."""
    if not isinstance(evidence, dict):
        return ["$ must be a JSON object"]

    errors: list[str] = []
    _required_string(evidence, "experiment_id", "$", errors)
    _required_string(evidence, "locality", "$", errors)

    holdout = _required_object(evidence, "frozen_holdout", "$", errors)
    _required_string(holdout, "identity", "$.frozen_holdout", errors)
    holdout_hash = holdout.get("sha256")
    if not _is_sha256(holdout_hash):
        errors.append("$.frozen_holdout.sha256 must be 64 lowercase hexadecimal characters")

    provenance = _required_object(evidence, "provenance", "$", errors)
    _required_string(provenance, "detector", "$.provenance", errors)
    _required_string(provenance, "evidence", "$.provenance", errors)

    taxonomy = _required_object(evidence, "taxonomy_audit", "$", errors)
    taxonomy_ids = ("baseline_taxonomy_id", "calibrated_taxonomy_id",
                    "holdout_taxonomy_id", "mapping_provenance")
    for key in taxonomy_ids:
        _required_string(taxonomy, key, "$.taxonomy_audit", errors)
    common_classes = taxonomy.get("common_classes")
    if not (
        isinstance(common_classes, list)
        and bool(common_classes)
        and all(_is_nonempty_string(item) for item in common_classes)
    ):
        errors.append("$.taxonomy_audit.common_classes must be a non-empty "
                      "ordered list of class strings")
    if not isinstance(taxonomy.get("compatible"), bool):
        errors.append("$.taxonomy_audit.compatible must be a boolean")

    metrics = _required_object(evidence, "metrics", "$", errors)
    baseline = _required_object(metrics, "baseline", "$.metrics", errors)
    calibrated = _required_object(metrics, "calibrated", "$.metrics", errors)
    _validate_metric_set(baseline, "$.metrics.baseline", errors)
    _validate_metric_set(calibrated, "$.metrics.calibrated", errors)
    baseline_has_d40 = "D40_ap50" in baseline
    calibrated_has_d40 = "D40_ap50" in calibrated
    if baseline_has_d40 != calibrated_has_d40:
        errors.append("$.metrics D40_ap50 must be present in both metric sets or neither")

    audit = _required_object(evidence, "audit", "$", errors)
    for key in ("byte_overlap_count", "source_group_overlap_count"):
        value = audit.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            errors.append(f"$.audit.{key} must be a non-negative integer")
    if not isinstance(audit.get("leakage_detected"), bool):
        errors.append("$.audit.leakage_detected must be a boolean")

    limitations = evidence.get("limitations")
    if not (isinstance(limitations, list) and bool(limitations)
            and all(_is_nonempty_string(item) for item in limitations)):
        errors.append("$.limitations must be a non-empty list of strings")
    return errors


def _copied_limitations(evidence: Any) -> list[str]:
    if not isinstance(evidence, dict):
        return []
    value = evidence.get("limitations")
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return list(value)
    return []


def _evaluate_evidence(evidence: Any, input_sha256: str) -> dict[str, Any]:
    """Return one non-binding descriptive state and supporting reasons."""
    errors = validate_evidence(evidence)
    limitations = _copied_limitations(evidence)
    if errors:
        return {
            "state": EVIDENCE_INVALID_OR_INSUFFICIENT,
            "reasons": errors,
            "input_sha256": input_sha256,
            "deployment_authority": False,
            "limitations": limitations,
        }

    taxonomy = evidence["taxonomy_audit"]
    if not taxonomy["compatible"]:
        return {
            "state": EVIDENCE_INVALID_OR_INSUFFICIENT,
            "reasons": ["the supplied taxonomy audit declares the evidence incompatible"],
            "input_sha256": input_sha256,
            "deployment_authority": False,
            "limitations": limitations,
        }

    audit = evidence["audit"]
    leakage_reasons: list[str] = []
    if audit["leakage_detected"]:
        leakage_reasons.append("the supplied audit marks leakage as detected")
    if audit["byte_overlap_count"] > 0:
        leakage_reasons.append("byte overlap count is greater than zero")
    if audit["source_group_overlap_count"] > 0:
        leakage_reasons.append("source-group overlap count is greater than zero")
    if leakage_reasons:
        state = EVIDENCE_INVALID_OR_INSUFFICIENT
        reasons = leakage_reasons
    else:
        baseline = evidence["metrics"]["baseline"]
        calibrated = evidence["metrics"]["calibrated"]
        aggregate_uplift = calibrated["map50"] > baseline["map50"]
        d40_regression = (
            "D40_ap50" in baseline
            and calibrated["D40_ap50"] < baseline["D40_ap50"]
        )
        if aggregate_uplift and not d40_regression:
            state = MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED
            reasons = ["calibrated map50 is strictly greater than baseline map50"]
            if "D40_ap50" in baseline:
                reasons.append("available D40 evidence does not regress")
            else:
                reasons.append("D40 metrics were not supplied; "
                               "this comparison is aggregate-only")
            reasons.append("the observation describes this run and requires replication")
        else:
            state = NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN
            reasons = []
            if not aggregate_uplift:
                reasons.append("calibrated map50 is not strictly greater than baseline map50")
            if d40_regression:
                reasons.append("calibrated D40_ap50 is lower than baseline D40_ap50")

    return {
        "state": state,
        "reasons": reasons,
        "input_sha256": input_sha256,
        "deployment_authority": False,
        "limitations": limitations,
    }


def evaluate_bytes(raw: bytes) -> dict[str, Any]:
    """Parse and evaluate exact input bytes while preserving their digest."""
    digest = hashlib.sha256(raw).hexdigest()
    try:
        evidence = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        return {
            "state": EVIDENCE_INVALID_OR_INSUFFICIENT,
            "reasons": [f"input is not valid UTF-8 JSON: {error}"],
            "input_sha256": digest,
            "deployment_authority": False,
            "limitations": [],
        }
    return _evaluate_evidence(evidence, digest)


def main(argv: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) != 1:
        print("usage: python3 -m roadpatch_core EVIDENCE.json", file=sys.stderr)
        return 2
    try:
        raw = Path(arguments[0]).read_bytes()
    except OSError as error:
        print(f"cannot read evidence: {error}", file=sys.stderr)
        return 2
    print(json.dumps(evaluate_bytes(raw), indent=2, sort_keys=True))
    return 0
