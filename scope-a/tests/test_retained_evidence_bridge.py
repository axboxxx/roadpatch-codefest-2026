# SPDX-License-Identifier: Apache-2.0
import hashlib
import unittest
from unittest.mock import patch

from roadpatch_core import (
    MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED,
    evaluate_bytes,
)
from tools import build_neutral_evidence as bridge


EXPECTED_METRICS = {
    "poland": {
        "baseline": {"map50": 0.027886, "D40_ap50": 0.012152},
        "calibrated": {"map50": 0.192427, "D40_ap50": 0.337372},
    },
    "morocco": {
        "baseline": {"map50": 0.071017, "D40_ap50": 0.0},
        "calibrated": {"map50": 0.654185, "D40_ap50": 0.609665},
    },
}

EXPECTED_MANIFEST_DIGESTS = {
    "poland": "3bed65eb3310b031a68c08e5654158dba5baf73f96ff95e09b5b7ddeda5c0c47",
    "morocco": "4d6457474a9bb5912a59e596c449cca0d9563cde4df5470c3eb37405f763f9f7",
}


class RetainedEvidenceBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.documents = bridge.build_documents()
        cls.specs = {spec.key: spec for spec in bridge.SPECS}

    def test_exact_source_metrics(self) -> None:
        for key, expected in EXPECTED_METRICS.items():
            with self.subTest(key=key):
                self.assertEqual(self.documents[key]["metrics"], expected)

    def test_zero_overlap_facts_retain_their_sources(self) -> None:
        poland_audit = self.documents["poland"]["audit"]
        self.assertEqual(poland_audit["byte_overlap_count"], 0)
        self.assertEqual(poland_audit["source_group_overlap_count"], 0)
        self.assertFalse(poland_audit["leakage_detected"])
        poland_record_sources = [
            source
            for source in poland_audit["evidence_sources"]
            if "observed_intersection_count" in source
        ]
        self.assertEqual(len(poland_record_sources), 6)
        self.assertTrue(
            all(
                source["observed_intersection_count"] == 0
                for source in poland_record_sources
            )
        )
        self.assertTrue(
            all("/records" in source["left"]["json_pointer"]
                and "/records" in source["right"]["json_pointer"]
                for source in poland_record_sources)
        )

        morocco_audit = self.documents["morocco"]["audit"]
        self.assertEqual(morocco_audit["byte_overlap_count"], 0)
        self.assertEqual(morocco_audit["source_group_overlap_count"], 0)
        self.assertFalse(morocco_audit["leakage_detected"])
        observed_by_pointer = {
            source["json_pointer"]: source["observed"]
            for source in morocco_audit["evidence_sources"]
            if "json_pointer" in source
        }
        self.assertEqual(observed_by_pointer["/integrity/unique_selected_hashes"], 480)
        self.assertEqual(observed_by_pointer["/integrity/selected_records"], 480)
        self.assertEqual(observed_by_pointer["/unique_image_hashes"], 869)
        self.assertEqual(observed_by_pointer["/image_count"], 869)
        self.assertEqual(observed_by_pointer["/integrity/train_val_group_overlap"], 0)
        self.assertEqual(observed_by_pointer["/integrity/train_test_group_overlap"], 0)
        self.assertEqual(observed_by_pointer["/integrity/val_test_group_overlap"], 0)
        morocco_record_sources = [
            source
            for source in morocco_audit["evidence_sources"]
            if "observed_intersection_count" in source
        ]
        self.assertEqual(
            [source["observed_intersection_count"] for source in morocco_record_sources],
            [0, 0],
        )
        self.assertIn("/records", morocco_record_sources[0]["left"]["json_pointer"])
        self.assertIn("/records", morocco_record_sources[0]["right"]["json_pointer"])

    def test_exact_locked_manifest_digests(self) -> None:
        for key, expected_digest in EXPECTED_MANIFEST_DIGESTS.items():
            with self.subTest(key=key):
                spec = self.specs[key]
                self.assertEqual(
                    hashlib.sha256(spec.holdout_manifest.read_bytes()).hexdigest(),
                    expected_digest,
                )
                self.assertEqual(
                    self.documents[key]["frozen_holdout"]["sha256"],
                    expected_digest,
                )

    def test_taxonomy_audit_is_sourced_from_retained_json(self) -> None:
        expected = {
            "poland": {
                "classes": ["D00", "D10", "D20", "D40"],
                "holdout": (
                    "evidence/retained/poland/"
                    "split-manifest.json#/category_mapping"
                ),
            },
            "morocco": {
                "classes": ["D00", "D10", "D40"],
                "holdout": (
                    "evidence/retained/morocco/"
                    "holdout-manifest.json#/mapping"
                ),
            },
        }
        for key, expected_values in expected.items():
            with self.subTest(key=key):
                taxonomy = self.documents[key]["taxonomy_audit"]
                self.assertEqual(
                    taxonomy["common_classes"],
                    expected_values["classes"],
                )
                self.assertEqual(
                    taxonomy["holdout_taxonomy_id"],
                    expected_values["holdout"],
                )
                self.assertTrue(taxonomy["compatible"])
                self.assertIn("#/per_class", taxonomy["baseline_taxonomy_id"])
                self.assertIn("#/per_class", taxonomy["calibrated_taxonomy_id"])
                self.assertTrue(taxonomy["mapping_provenance"])

    def test_missing_integrity_fact_fails_instead_of_assuming_zero(self) -> None:
        with patch.object(bridge, "_load_json_object", return_value={}):
            with self.assertRaisesRegex(ValueError, "missing required field"):
                bridge._poland_audit(self.specs["poland"])

    def test_cross_set_hash_injection_is_detected_from_records(self) -> None:
        spec = self.specs["morocco"]
        split_manifest = bridge._load_json_object(spec.audit_manifest)
        holdout_manifest = bridge._load_json_object(spec.holdout_manifest)
        injected_hash = split_manifest["records"][0]["sha256"]
        holdout_manifest["records"][0]["image_sha256"] = injected_hash
        audit = bridge._morocco_audit(spec, split_manifest, holdout_manifest)
        self.assertEqual(audit["byte_overlap_count"], 1)
        self.assertTrue(audit["leakage_detected"])

    def test_morocco_holdout_must_be_declared_and_recorded_as_test(self) -> None:
        spec = self.specs["morocco"]
        split_manifest = bridge._load_json_object(spec.audit_manifest)
        for mutation, expected in (
            (
                lambda document: document.__setitem__("source_split", "train"),
                "source_split must be test",
            ),
            (
                lambda document: document["records"][0].__setitem__("split", "val"),
                "split must be one of test",
            ),
        ):
            with self.subTest(expected=expected):
                holdout_manifest = bridge._load_json_object(spec.holdout_manifest)
                mutation(holdout_manifest)
                with self.assertRaisesRegex(ValueError, expected):
                    bridge._morocco_audit(
                        spec, split_manifest, holdout_manifest
                    )

    def test_within_calibration_duplicate_fails_when_unique_count_is_decremented(
        self,
    ) -> None:
        spec = self.specs["morocco"]
        split_manifest = bridge._load_json_object(spec.audit_manifest)
        holdout_manifest = bridge._load_json_object(spec.holdout_manifest)
        train_record = next(
            record for record in split_manifest["records"] if record["split"] == "train"
        )
        validation_record = next(
            record for record in split_manifest["records"] if record["split"] == "val"
        )
        validation_record["sha256"] = train_record["sha256"]
        split_manifest["integrity"]["unique_selected_hashes"] -= 1
        with self.assertRaisesRegex(
            ValueError, "calibration records contain within-set byte duplication"
        ):
            bridge._morocco_audit(spec, split_manifest, holdout_manifest)

    def test_within_holdout_duplicate_fails_when_unique_count_is_decremented(
        self,
    ) -> None:
        spec = self.specs["morocco"]
        split_manifest = bridge._load_json_object(spec.audit_manifest)
        holdout_manifest = bridge._load_json_object(spec.holdout_manifest)
        holdout_manifest["records"][1]["image_sha256"] = holdout_manifest["records"][0][
            "image_sha256"
        ]
        holdout_manifest["unique_image_hashes"] -= 1
        with self.assertRaisesRegex(
            ValueError, "holdout records contain within-set byte duplication"
        ):
            bridge._morocco_audit(spec, split_manifest, holdout_manifest)

    def test_cross_set_group_injection_fails_summary_cross_check(self) -> None:
        spec = self.specs["morocco"]
        split_manifest = bridge._load_json_object(spec.audit_manifest)
        holdout_manifest = bridge._load_json_object(spec.holdout_manifest)
        injected_group = split_manifest["records"][0]["group_id"]
        holdout_manifest["records"][0]["filename"] = (
            f"{injected_group}_jpg.rf.injected.jpg"
        )
        with self.assertRaisesRegex(ValueError, "group-overlap summaries disagree"):
            bridge._morocco_audit(spec, split_manifest, holdout_manifest)

    def test_semantic_mapping_swap_is_incompatible(self) -> None:
        spec = self.specs["morocco"]
        baseline = bridge._load_json_object(spec.baseline_report)
        calibrated = bridge._load_json_object(spec.calibrated_report)
        holdout = bridge._load_json_object(spec.holdout_manifest)
        audit = bridge._load_json_object(spec.audit_manifest)
        mapping = holdout["mapping"]
        mapping["longitudinal_crack"], mapping["transverse_crack"] = (
            mapping["transverse_crack"],
            mapping["longitudinal_crack"],
        )
        taxonomy = bridge._taxonomy_audit(
            spec, baseline, calibrated, holdout, audit
        )
        self.assertFalse(taxonomy["compatible"])

    def test_huge_metric_integer_fails_cleanly(self) -> None:
        spec = self.specs["poland"]
        report = bridge._load_json_object(spec.baseline_report)
        report["aggregate"]["map50"] = 10**400
        with self.assertRaisesRegex(ValueError, "must be a metric from 0 to 1"):
            bridge._metric_set(report, spec.baseline_report)

    def test_malformed_record_hashes_fail_clearly(self) -> None:
        spec = self.specs["poland"]
        malformed_values = (
            "A" * 64,
            "a" * 63,
            "a" * 65,
            "g" * 64,
            "",
            None,
        )
        for malformed in malformed_values:
            with self.subTest(value=malformed):
                manifest = bridge._load_json_object(spec.audit_manifest)
                manifest["records"][0]["sha256"] = malformed
                with self.assertRaisesRegex(
                    ValueError,
                    "must be exactly 64 lowercase hexadecimal characters",
                ):
                    bridge._poland_audit(spec, manifest)

    def test_malformed_holdout_image_hash_fails_clearly(self) -> None:
        spec = self.specs["morocco"]
        split_manifest = bridge._load_json_object(spec.audit_manifest)
        holdout_manifest = bridge._load_json_object(spec.holdout_manifest)
        holdout_manifest["records"][0]["image_sha256"] = "not-a-sha256"
        with self.assertRaisesRegex(
            ValueError,
            "must be exactly 64 lowercase hexadecimal characters",
        ):
            bridge._morocco_audit(spec, split_manifest, holdout_manifest)

    def test_canonical_output_is_byte_deterministic(self) -> None:
        rebuilt = bridge.build_documents()
        for key, document in self.documents.items():
            with self.subTest(key=key):
                first = bridge.canonical_json_bytes(document)
                second = bridge.canonical_json_bytes(rebuilt[key])
                self.assertEqual(first, second)
                self.assertEqual(self.specs[key].output.read_bytes(), first)

    def test_retained_evidence_emits_measured_uplift_state(self) -> None:
        for key, spec in self.specs.items():
            with self.subTest(key=key):
                result = evaluate_bytes(spec.output.read_bytes())
                self.assertEqual(
                    result["state"],
                    MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED,
                )
                self.assertFalse(result["deployment_authority"])
                self.assertEqual(
                    result["limitations"],
                    self.documents[key]["limitations"],
                )


if __name__ == "__main__":
    unittest.main()
