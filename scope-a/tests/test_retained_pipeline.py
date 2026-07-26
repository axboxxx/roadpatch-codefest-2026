# SPDX-License-Identifier: Apache-2.0
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from roadpatch_core import __main__ as command
from roadpatch_core import pipeline
from tools import build_neutral_evidence as builder


EXPECTED_METRICS = {
    "Poland": {
        "baseline": {"map50": 0.027886, "D40_ap50": 0.012152},
        "calibrated": {"map50": 0.192427, "D40_ap50": 0.337372},
    },
    "Morocco": {
        "baseline": {"map50": 0.071017, "D40_ap50": 0.0},
        "calibrated": {"map50": 0.654185, "D40_ap50": 0.609665},
    },
}


class RetainedPipelineTests(unittest.TestCase):
    def test_builder_to_core_emits_two_non_binding_cards(self) -> None:
        cards = pipeline.build_decision_cards()
        self.assertEqual([card["locality"] for card in cards], ["Poland", "Morocco"])
        for card in cards:
            self.assertEqual(card["metrics"], EXPECTED_METRICS[card["locality"]])
            self.assertEqual(
                card["state"], "MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED"
            )
            self.assertFalse(card["deployment_authority"])
            self.assertTrue(card["taxonomy_compatible"])
            self.assertFalse(card["audit"]["leakage_detected"])

    def test_decision_card_metrics_round_trip_from_retained_reports(self) -> None:
        cards = {
            card["locality"].lower(): card
            for card in pipeline.build_decision_cards()
        }
        for spec in builder.SPECS:
            with self.subTest(locality=spec.key):
                baseline = builder._load_json_object(spec.baseline_report)
                calibrated = builder._load_json_object(spec.calibrated_report)
                self.assertEqual(
                    cards[spec.key]["metrics"],
                    {
                        "baseline": builder._metric_set(
                            baseline, spec.baseline_report
                        ),
                        "calibrated": builder._metric_set(
                            calibrated, spec.calibrated_report
                        ),
                    },
                )

    def test_every_source_artifact_digest_matches_exact_shipped_bytes(self) -> None:
        for card in pipeline.build_decision_cards():
            for artifact in card["source_artifacts"]:
                with self.subTest(locality=card["locality"], path=artifact["path"]):
                    raw = (builder.PROJECT_ROOT / artifact["path"]).read_bytes()
                    self.assertEqual(
                        artifact["sha256"], hashlib.sha256(raw).hexdigest()
                    )

    def test_public_evidence_contains_no_private_absolute_path(self) -> None:
        private_user_prefix = ("/" + "Users/").encode("utf-8")
        for spec in builder.SPECS:
            for path in {
                spec.baseline_report,
                spec.calibrated_report,
                spec.holdout_manifest,
                spec.audit_manifest,
            }:
                with self.subTest(path=path):
                    self.assertNotIn(private_user_prefix, path.read_bytes())

    def test_official_cli_writes_decision_card(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "cards.json"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                exit_code = command.main(
                    ["retained", "--locality", "morocco", "--output", str(output)]
                )
            self.assertEqual(exit_code, 0)
            self.assertIn("sha256=", stdout.getvalue())
            cards = json.loads(output.read_bytes())["decision_cards"]
            self.assertEqual(len(cards), 1)
            self.assertEqual(cards[0]["locality"], "Morocco")
            self.assertFalse(cards[0]["deployment_authority"])

    def test_core_alone_requires_explicit_debug_command(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            exit_code = command.main(
                ["examples/detector-neutral/morocco-retained-evidence.json"]
            )
        self.assertEqual(exit_code, 2)
        self.assertIn("unknown command", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
