# SPDX-License-Identifier: Apache-2.0
import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from roadpatch_core import EVIDENCE_INVALID_OR_INSUFFICIENT
from roadpatch_core import evaluate_bytes
from roadpatch_core.core import main


class SubmissionCliTests(unittest.TestCase):
    def test_cli_evaluates_exact_file_bytes(self) -> None:
        raw = b"{"
        with tempfile.TemporaryDirectory() as directory:
            evidence_path = Path(directory) / "evidence.json"
            evidence_path.write_bytes(raw)
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                exit_code = main([str(evidence_path)])

        result = json.loads(stdout.getvalue())
        self.assertEqual(exit_code, 0)
        self.assertEqual(result["state"], EVIDENCE_INVALID_OR_INSUFFICIENT)
        self.assertEqual(result["input_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertIs(result["deployment_authority"], False)
        self.assertEqual(
            stdout.getvalue(),
            json.dumps(evaluate_bytes(raw), indent=2, sort_keys=True) + "\n",
        )

    def test_cli_uses_process_arguments_when_argv_is_omitted(self) -> None:
        raw = b"{"
        with tempfile.TemporaryDirectory() as directory:
            evidence_path = Path(directory) / "evidence.json"
            evidence_path.write_bytes(raw)
            stdout = io.StringIO()
            with (
                mock.patch("sys.argv", ["roadpatch_core", str(evidence_path)]),
                contextlib.redirect_stdout(stdout),
            ):
                exit_code = main()
        self.assertEqual(exit_code, 0)
        self.assertEqual(
            json.loads(stdout.getvalue())["input_sha256"],
            hashlib.sha256(raw).hexdigest(),
        )

    def test_cli_rejects_missing_argument(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            exit_code = main([])
        self.assertEqual(exit_code, 2)
        self.assertEqual(
            stderr.getvalue(),
            "usage: python3 -m roadpatch_core EVIDENCE.json\n",
        )

    def test_cli_rejects_extra_argument(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            exit_code = main(["one.json", "two.json"])
        self.assertEqual(exit_code, 2)
        self.assertEqual(
            stderr.getvalue(),
            "usage: python3 -m roadpatch_core EVIDENCE.json\n",
        )

    def test_cli_reports_unreadable_file_without_stdout(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            exit_code = main(["does-not-exist.json"])
        self.assertEqual(exit_code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("cannot read evidence:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
