# SPDX-License-Identifier: Apache-2.0
import copy
import hashlib
import inspect
import itertools
import json
import unittest

import roadpatch_core
from roadpatch_core import (
    EVIDENCE_INVALID_OR_INSUFFICIENT,
    MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED,
    NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN,
    evaluate_bytes,
)


RESULT_KEYS = {
    "state",
    "reasons",
    "input_sha256",
    "deployment_authority",
    "limitations",
}


def evidence() -> dict:
    return {
        "experiment_id": "property-check-1",
        "frozen_holdout": {
            "identity": "frozen-holdout-1",
            "sha256": "a" * 64,
        },
        "locality": "Test locality",
        "provenance": {
            "detector": "detector reference",
            "evidence": "evidence reference",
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
            "baseline": {"map50": 0.4, "D40_ap50": 0.3},
            "calibrated": {"map50": 0.5, "D40_ap50": 0.3},
        },
        "audit": {
            "byte_overlap_count": 0,
            "source_group_overlap_count": 0,
            "leakage_detected": False,
        },
        "limitations": ["Bounded test evidence.", "Replication is required."],
    }


def evaluate(item: object) -> dict:
    return evaluate_bytes(json.dumps(item).encode("utf-8"))


def set_path(item: dict, path: tuple[str, ...], value: object) -> None:
    parent = item
    for key in path[:-1]:
        parent = parent[key]
    parent[path[-1]] = value


def delete_path(item: dict, path: tuple[str, ...]) -> None:
    parent = item
    for key in path[:-1]:
        parent = parent[key]
    del parent[path[-1]]


class SubmissionPropertyTests(unittest.TestCase):
    def test_policy_truth_table(self) -> None:
        aggregate_cases = {
            "lower": 0.39,
            "equal": 0.4,
            "strictly-higher": 0.400001,
        }
        d40_cases = {
            "omitted": None,
            "higher": (0.3, 0.300001),
            "equal": (0.3, 0.3),
            "regression": (0.3, 0.299999),
        }
        leakage_cases = tuple(itertools.product((False, True), repeat=3))

        for aggregate_name, calibrated_map50 in aggregate_cases.items():
            for d40_name, d40_pair in d40_cases.items():
                for leakage_flag, byte_overlap, source_overlap in leakage_cases:
                    with self.subTest(
                        aggregate=aggregate_name,
                        d40=d40_name,
                        leakage_flag=leakage_flag,
                        byte_overlap=byte_overlap,
                        source_overlap=source_overlap,
                    ):
                        item = evidence()
                        item["metrics"]["calibrated"]["map50"] = calibrated_map50
                        if d40_pair is None:
                            del item["metrics"]["baseline"]["D40_ap50"]
                            del item["metrics"]["calibrated"]["D40_ap50"]
                        else:
                            baseline_d40, calibrated_d40 = d40_pair
                            item["metrics"]["baseline"]["D40_ap50"] = baseline_d40
                            item["metrics"]["calibrated"]["D40_ap50"] = calibrated_d40
                        item["audit"] = {
                            "leakage_detected": leakage_flag,
                            "byte_overlap_count": int(byte_overlap),
                            "source_group_overlap_count": int(source_overlap),
                        }

                        result = evaluate(item)
                        if any((leakage_flag, byte_overlap, source_overlap)):
                            expected = EVIDENCE_INVALID_OR_INSUFFICIENT
                        elif (
                            aggregate_name == "strictly-higher"
                            and d40_name != "regression"
                        ):
                            expected = MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED
                        else:
                            expected = NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN
                        self.assertEqual(result["state"], expected)

    def test_result_invariants_for_valid_and_malformed_bytes(self) -> None:
        inputs = (
            json.dumps(evidence()).encode("utf-8"),
            b"{",
            b"\xff",
            b"[]",
            b'"not an evidence object"',
            b"null",
        )
        for raw in inputs:
            with self.subTest(raw=raw):
                result = evaluate_bytes(raw)
                self.assertEqual(set(result), RESULT_KEYS)
                json.dumps(result, allow_nan=False)
                self.assertIs(result["deployment_authority"], False)
                self.assertEqual(
                    result["input_sha256"],
                    hashlib.sha256(raw).hexdigest(),
                )

    def test_metric_boundaries_and_types(self) -> None:
        metric_paths = (
            ("metrics", "baseline", "map50"),
            ("metrics", "calibrated", "map50"),
            ("metrics", "baseline", "D40_ap50"),
            ("metrics", "calibrated", "D40_ap50"),
        )
        valid_values = (0, 1, 0.0, 1.0, 0.000001, 0.999999)
        invalid_values = (
            False,
            True,
            2,
            -0.000001,
            1.000001,
            "0.5",
            None,
            float("nan"),
            float("inf"),
            float("-inf"),
        )

        for path in metric_paths:
            reason = f"$.{'.'.join(path)} must be a finite number from 0 to 1"
            for value in valid_values:
                with self.subTest(path=path, value=value, valid=True):
                    item = evidence()
                    set_path(item, path, value)
                    self.assertNotEqual(
                        evaluate(item)["state"],
                        EVIDENCE_INVALID_OR_INSUFFICIENT,
                    )
            for value in invalid_values:
                with self.subTest(path=path, value=value, valid=False):
                    item = evidence()
                    set_path(item, path, value)
                    result = evaluate(item)
                    self.assertEqual(
                        result["state"],
                        EVIDENCE_INVALID_OR_INSUFFICIENT,
                    )
                    self.assertIn(reason, result["reasons"])

    def test_each_leakage_signal_and_combinations_report_their_reasons(self) -> None:
        expected_reasons = {
            "leakage_detected": "the supplied audit marks leakage as detected",
            "byte_overlap_count": "byte overlap count is greater than zero",
            "source_group_overlap_count":
                "source-group overlap count is greater than zero",
        }
        names = tuple(expected_reasons)
        for enabled in itertools.product((False, True), repeat=len(names)):
            if not any(enabled):
                continue
            with self.subTest(enabled=enabled):
                item = evidence()
                for name, is_enabled in zip(names, enabled):
                    item["audit"][name] = (
                        is_enabled if name == "leakage_detected"
                        else int(is_enabled)
                    )
                result = evaluate(item)
                self.assertEqual(
                    result["state"],
                    EVIDENCE_INVALID_OR_INSUFFICIENT,
                )
                for name, is_enabled in zip(names, enabled):
                    if is_enabled:
                        self.assertIn(
                            expected_reasons[name],
                            result["reasons"],
                        )

    def test_semantically_equal_json_keeps_state_not_byte_digest(self) -> None:
        item = evidence()
        compact = json.dumps(
            item,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        spaced = json.dumps(item, sort_keys=False, indent=2).encode("utf-8")

        compact_result = evaluate_bytes(compact)
        spaced_result = evaluate_bytes(spaced)

        self.assertEqual(compact_result["state"], spaced_result["state"])
        self.assertEqual(compact_result["reasons"], spaced_result["reasons"])
        self.assertNotEqual(
            compact_result["input_sha256"],
            spaced_result["input_sha256"],
        )

    def test_required_field_and_type_mutations_fail_with_relevant_reason(self) -> None:
        missing_cases = (
            (("experiment_id",), "$.experiment_id must be a non-empty string"),
            (("locality",), "$.locality must be a non-empty string"),
            (("frozen_holdout",), "$.frozen_holdout must be an object"),
            (
                ("frozen_holdout", "identity"),
                "$.frozen_holdout.identity must be a non-empty string",
            ),
            (
                ("frozen_holdout", "sha256"),
                "$.frozen_holdout.sha256 must be 64 lowercase hexadecimal characters",
            ),
            (("provenance",), "$.provenance must be an object"),
            (
                ("provenance", "detector"),
                "$.provenance.detector must be a non-empty string",
            ),
            (
                ("provenance", "evidence"),
                "$.provenance.evidence must be a non-empty string",
            ),
            (("taxonomy_audit",), "$.taxonomy_audit must be an object"),
            (
                ("taxonomy_audit", "baseline_taxonomy_id"),
                "$.taxonomy_audit.baseline_taxonomy_id must be a non-empty string",
            ),
            (
                ("taxonomy_audit", "calibrated_taxonomy_id"),
                "$.taxonomy_audit.calibrated_taxonomy_id must be a non-empty string",
            ),
            (
                ("taxonomy_audit", "holdout_taxonomy_id"),
                "$.taxonomy_audit.holdout_taxonomy_id must be a non-empty string",
            ),
            (
                ("taxonomy_audit", "mapping_provenance"),
                "$.taxonomy_audit.mapping_provenance must be a non-empty string",
            ),
            (
                ("taxonomy_audit", "common_classes"),
                "$.taxonomy_audit.common_classes must be a non-empty ordered list "
                "of class strings",
            ),
            (
                ("taxonomy_audit", "compatible"),
                "$.taxonomy_audit.compatible must be a boolean",
            ),
            (("metrics",), "$.metrics must be an object"),
            (("metrics", "baseline"), "$.metrics.baseline must be an object"),
            (("metrics", "calibrated"), "$.metrics.calibrated must be an object"),
            (
                ("metrics", "baseline", "map50"),
                "$.metrics.baseline.map50 must be a finite number from 0 to 1",
            ),
            (
                ("metrics", "calibrated", "map50"),
                "$.metrics.calibrated.map50 must be a finite number from 0 to 1",
            ),
            (("audit",), "$.audit must be an object"),
            (
                ("audit", "byte_overlap_count"),
                "$.audit.byte_overlap_count must be a non-negative integer",
            ),
            (
                ("audit", "source_group_overlap_count"),
                "$.audit.source_group_overlap_count must be a non-negative integer",
            ),
            (
                ("audit", "leakage_detected"),
                "$.audit.leakage_detected must be a boolean",
            ),
            (
                ("limitations",),
                "$.limitations must be a non-empty list of strings",
            ),
        )
        for path, reason in missing_cases:
            with self.subTest(path=path, mutation="missing"):
                item = copy.deepcopy(evidence())
                delete_path(item, path)
                result = evaluate(item)
                self.assertEqual(
                    result["state"],
                    EVIDENCE_INVALID_OR_INSUFFICIENT,
                )
                self.assertIn(reason, result["reasons"])

        cases = (
            (("experiment_id",), None, "$.experiment_id must be a non-empty string"),
            (("locality",), 7, "$.locality must be a non-empty string"),
            (("frozen_holdout",), [], "$.frozen_holdout must be an object"),
            (
                ("frozen_holdout", "identity"),
                None,
                "$.frozen_holdout.identity must be a non-empty string",
            ),
            (
                ("frozen_holdout", "sha256"),
                "A" * 64,
                "$.frozen_holdout.sha256 must be 64 lowercase hexadecimal characters",
            ),
            (
                ("frozen_holdout", "sha256"),
                "X" * 64,
                "$.frozen_holdout.sha256 must be 64 lowercase hexadecimal characters",
            ),
            (("provenance",), None, "$.provenance must be an object"),
            (
                ("provenance", "detector"),
                1,
                "$.provenance.detector must be a non-empty string",
            ),
            (
                ("provenance", "evidence"),
                "",
                "$.provenance.evidence must be a non-empty string",
            ),
            (("taxonomy_audit",), [], "$.taxonomy_audit must be an object"),
            (
                ("taxonomy_audit", "baseline_taxonomy_id"),
                None,
                "$.taxonomy_audit.baseline_taxonomy_id must be a non-empty string",
            ),
            (
                ("taxonomy_audit", "calibrated_taxonomy_id"),
                1,
                "$.taxonomy_audit.calibrated_taxonomy_id must be a non-empty string",
            ),
            (
                ("taxonomy_audit", "holdout_taxonomy_id"),
                "",
                "$.taxonomy_audit.holdout_taxonomy_id must be a non-empty string",
            ),
            (
                ("taxonomy_audit", "mapping_provenance"),
                [],
                "$.taxonomy_audit.mapping_provenance must be a non-empty string",
            ),
            (
                ("taxonomy_audit", "common_classes"),
                [],
                "$.taxonomy_audit.common_classes must be a non-empty ordered list "
                "of class strings",
            ),
            (
                ("taxonomy_audit", "compatible"),
                "true",
                "$.taxonomy_audit.compatible must be a boolean",
            ),
            (("metrics",), None, "$.metrics must be an object"),
            (("metrics", "baseline"), [], "$.metrics.baseline must be an object"),
            (("metrics", "calibrated"), None, "$.metrics.calibrated must be an object"),
            (
                ("metrics", "baseline", "map50"),
                None,
                "$.metrics.baseline.map50 must be a finite number from 0 to 1",
            ),
            (
                ("metrics", "calibrated", "map50"),
                None,
                "$.metrics.calibrated.map50 must be a finite number from 0 to 1",
            ),
            (("audit",), [], "$.audit must be an object"),
            (
                ("audit", "byte_overlap_count"),
                True,
                "$.audit.byte_overlap_count must be a non-negative integer",
            ),
            (
                ("audit", "source_group_overlap_count"),
                -1,
                "$.audit.source_group_overlap_count must be a non-negative integer",
            ),
            (
                ("audit", "leakage_detected"),
                1,
                "$.audit.leakage_detected must be a boolean",
            ),
            (
                ("limitations",),
                [],
                "$.limitations must be a non-empty list of strings",
            ),
        )
        for path, value, reason in cases:
            with self.subTest(path=path, value=value):
                item = copy.deepcopy(evidence())
                set_path(item, path, value)
                result = evaluate(item)
                self.assertEqual(
                    result["state"],
                    EVIDENCE_INVALID_OR_INSUFFICIENT,
                )
                self.assertIn(reason, result["reasons"])

        for d40_path in (
            ("metrics", "baseline", "D40_ap50"),
            ("metrics", "calibrated", "D40_ap50"),
        ):
            with self.subTest(missing=d40_path):
                item = evidence()
                delete_path(item, d40_path)
                result = evaluate(item)
                self.assertEqual(
                    result["state"],
                    EVIDENCE_INVALID_OR_INSUFFICIENT,
                )
                self.assertIn(
                    "$.metrics D40_ap50 must be present in both metric sets or neither",
                    result["reasons"],
                )

        for scalar in ([], "not an object", None):
            with self.subTest(scalar=scalar):
                result = evaluate(scalar)
                self.assertEqual(result["reasons"], ["$ must be a JSON object"])

    def test_public_api_has_no_caller_supplied_digest_path(self) -> None:
        self.assertEqual(
            tuple(inspect.signature(evaluate_bytes).parameters),
            ("raw",),
        )
        self.assertEqual(
            roadpatch_core.__all__,
            [
                "EVIDENCE_INVALID_OR_INSUFFICIENT",
                "MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED",
                "NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN",
                "evaluate_bytes",
            ],
        )
        with self.assertRaises(TypeError):
            evaluate_bytes(b"{}", input_sha256="0" * 64)


if __name__ == "__main__":
    unittest.main()
