# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
import unittest

import roadpatch_core
from roadpatch_core import (
    EVIDENCE_INVALID_OR_INSUFFICIENT,
    MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED,
    NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN,
    evaluate_bytes,
)


def evidence() -> dict:
    return {
        "experiment_id": "experiment-1",
        "frozen_holdout": {
            "identity": "holdout-1",
            "sha256": "a" * 64,
        },
        "locality": "Locality A",
        "provenance": {
            "detector": "opaque detector reference",
            "evidence": "opaque evidence reference",
        },
        "taxonomy_audit": {
            "baseline_taxonomy_id": "baseline-taxonomy",
            "calibrated_taxonomy_id": "calibrated-taxonomy",
            "holdout_taxonomy_id": "holdout-taxonomy",
            "common_classes": ["D00", "D10", "D40"],
            "compatible": True,
            "mapping_provenance": "mapping reference",
        },
        "metrics": {
            "baseline": {"map50": 0.1, "D40_ap50": 0.2},
            "calibrated": {"map50": 0.3, "D40_ap50": 0.2},
        },
        "audit": {
            "byte_overlap_count": 0,
            "source_group_overlap_count": 0,
            "leakage_detected": False,
        },
        "limitations": ["Single run.", "Replication is required."],
    }


def evaluate(item: dict) -> dict:
    """Evaluate test evidence through the exact-byte public API."""
    return evaluate_bytes(json.dumps(item).encode("utf-8"))


class SubmissionCoreTests(unittest.TestCase):
    def test_measured_uplift_is_non_binding(self) -> None:
        result = evaluate(evidence())
        self.assertEqual(
            result["state"], MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED
        )
        self.assertEqual(
            result["reasons"],
            [
                "calibrated map50 is strictly greater than baseline map50",
                "available D40 evidence does not regress",
                "the observation describes this run and requires replication",
            ],
        )
        self.assertFalse(result["deployment_authority"])
        self.assertEqual(result["limitations"], evidence()["limitations"])

    def test_no_aggregate_uplift(self) -> None:
        item = evidence()
        item["metrics"]["calibrated"]["map50"] = 0.1
        result = evaluate(item)
        self.assertEqual(result["state"], NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN)
        self.assertEqual(
            result["reasons"],
            ["calibrated map50 is not strictly greater than baseline map50"],
        )

    def test_d40_regression_prevents_uplift_state(self) -> None:
        item = evidence()
        item["metrics"]["calibrated"]["D40_ap50"] = 0.19
        result = evaluate(item)
        self.assertEqual(result["state"], NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN)
        self.assertEqual(
            result["reasons"],
            ["calibrated D40_ap50 is lower than baseline D40_ap50"],
        )

    def test_d40_can_be_unavailable(self) -> None:
        item = evidence()
        del item["metrics"]["baseline"]["D40_ap50"]
        del item["metrics"]["calibrated"]["D40_ap50"]
        result = evaluate(item)
        self.assertEqual(
            result["state"], MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED
        )
        self.assertIn(
            "D40 metrics were not supplied; this comparison is aggregate-only",
            result["reasons"],
        )
        self.assertNotIn(
            "available D40 evidence does not regress", result["reasons"]
        )

    def test_leakage_makes_evidence_insufficient(self) -> None:
        item = evidence()
        item["audit"]["source_group_overlap_count"] = 2
        result = evaluate(item)
        self.assertEqual(result["state"], EVIDENCE_INVALID_OR_INSUFFICIENT)

    def test_missing_required_field_is_clear(self) -> None:
        item = evidence()
        del item["frozen_holdout"]["identity"]
        result = evaluate(item)
        self.assertEqual(result["state"], EVIDENCE_INVALID_OR_INSUFFICIENT)
        self.assertIn(
            "$.frozen_holdout.identity must be a non-empty string",
            result["reasons"],
        )

    def test_exact_input_bytes_are_hashed(self) -> None:
        raw = json.dumps(evidence()).encode("utf-8")
        result = evaluate_bytes(raw)
        self.assertEqual(result["input_sha256"], hashlib.sha256(raw).hexdigest())

    def test_invalid_json_is_described(self) -> None:
        result = evaluate_bytes(b"{")
        self.assertEqual(result["state"], EVIDENCE_INVALID_OR_INSUFFICIENT)
        self.assertIn("not valid UTF-8 JSON", result["reasons"][0])

    def test_huge_integer_is_invalid_without_exception(self) -> None:
        item = evidence()
        item["metrics"]["baseline"]["map50"] = 10**400
        result = evaluate(item)
        self.assertEqual(result["state"], EVIDENCE_INVALID_OR_INSUFFICIENT)
        self.assertIn(
            "$.metrics.baseline.map50 must be a finite number from 0 to 1",
            result["reasons"],
        )

    def test_incompatible_taxonomy_is_invalid(self) -> None:
        item = evidence()
        item["taxonomy_audit"]["compatible"] = False
        result = evaluate(item)
        self.assertEqual(result["state"], EVIDENCE_INVALID_OR_INSUFFICIENT)
        self.assertEqual(
            result,
            {
                "state": EVIDENCE_INVALID_OR_INSUFFICIENT,
                "reasons": [
                    "the supplied taxonomy audit declares the evidence incompatible"
                ],
                "input_sha256": hashlib.sha256(
                    json.dumps(item).encode("utf-8")
                ).hexdigest(),
                "deployment_authority": False,
                "limitations": item["limitations"],
            },
        )

    def test_missing_taxonomy_is_invalid(self) -> None:
        item = evidence()
        del item["taxonomy_audit"]
        result = evaluate(item)
        self.assertEqual(result["state"], EVIDENCE_INVALID_OR_INSUFFICIENT)
        self.assertIn("$.taxonomy_audit must be an object", result["reasons"])

    def test_public_package_does_not_expose_direct_evidence_evaluation(self) -> None:
        self.assertFalse(hasattr(roadpatch_core, "evaluate_evidence"))


if __name__ == "__main__":
    unittest.main()
