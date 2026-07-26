# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from nvidia.export_coco_from_roadpatch import export_dataset
from nvidia.validate_fixed_holdout_report import validate_report


JPEG_3_BY_2 = bytes.fromhex(
    "ffd8"
    "ffc00011"
    "0800020003"
    "03"
    "011100"
    "021100"
    "031100"
    "ffd9"
)


class NvidiaDayOneTests(unittest.TestCase):
    def _fixture(self, root: Path, digest: str | None = None) -> Path:
        image = root / "images/train/example.jpg"
        label = root / "labels/train/example.txt"
        image.parent.mkdir(parents=True)
        label.parent.mkdir(parents=True)
        image.write_bytes(JPEG_3_BY_2)
        label.write_text("3 0.5 0.5 0.5 0.5\n", encoding="utf-8")
        manifest = root / "manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "records": [
                        {
                            "split": "train",
                            "image": "images/train/example.jpg",
                            "label": "labels/train/example.txt",
                            "sha256": digest
                            or hashlib.sha256(JPEG_3_BY_2).hexdigest(),
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        return manifest

    def test_manifest_locked_export_emits_tao_coco(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            manifest = self._fixture(root)
            output = Path(directory) / "output"
            summary = export_dataset([manifest], root, output)
            self.assertEqual(summary["splits"]["train"]["images"], 1)
            self.assertEqual(summary["splits"]["train"]["annotations"], 1)
            coco = json.loads(
                (output / "annotations/instances_train.json").read_bytes()
            )
            self.assertEqual(
                [category["name"] for category in coco["categories"]],
                ["D00", "D10", "D20", "D40"],
            )
            self.assertEqual(coco["images"][0]["width"], 3)
            self.assertEqual(coco["images"][0]["height"], 2)
            self.assertEqual(coco["annotations"][0]["category_id"], 4)
            self.assertEqual(coco["annotations"][0]["bbox"], [0.75, 0.5, 1.5, 1.0])

    def test_export_rejects_manifest_image_digest_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            manifest = self._fixture(root, "0" * 64)
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                export_dataset([manifest], root, Path(directory) / "output")

    def test_export_requires_manifest_image_digest(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            manifest = self._fixture(root)
            document = json.loads(manifest.read_bytes())
            del document["records"][0]["sha256"]
            manifest.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must contain an image SHA-256"):
                export_dataset([manifest], root, Path(directory) / "output")

    def test_export_rejects_absolute_image_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            manifest = self._fixture(root)
            document = json.loads(manifest.read_bytes())
            document["records"][0]["image"] = str(
                root / "images/train/example.jpg"
            )
            manifest.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "canonical and relative"):
                export_dataset([manifest], root, Path(directory) / "output")

    def test_export_rejects_label_path_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            manifest = self._fixture(root)
            document = json.loads(manifest.read_bytes())
            document["records"][0]["label"] = "../outside.txt"
            manifest.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "canonical and relative"):
                export_dataset([manifest], root, Path(directory) / "output")

    def test_export_rejects_image_symlink_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            manifest = self._fixture(root)
            outside = Path(directory) / "outside.jpg"
            outside.write_bytes(JPEG_3_BY_2)
            image = root / "images/train/example.jpg"
            image.unlink()
            image.symlink_to(outside)
            document = json.loads(manifest.read_bytes())
            document["records"][0]["sha256"] = hashlib.sha256(
                JPEG_3_BY_2
            ).hexdigest()
            manifest.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "escapes dataset root"):
                export_dataset([manifest], root, Path(directory) / "output")

    def test_fixed_holdout_contract_rejects_missing_class(self) -> None:
        report = {
            "aggregate": {"map50": 0.5},
            "per_class": {
                "D00": {"ap50": 0.2},
                "D10": {"ap50": 0.3},
                "D40": {"ap50": 0.4},
            },
        }
        self.assertEqual(
            validate_report(report, ("D00", "D10", "D40")),
            [],
        )
        self.assertIn(
            "per_class keys must match exactly: D00, D10, D20, D40",
            validate_report(report, ("D00", "D10", "D20", "D40")),
        )

    def test_commands_are_bounded_to_a_small_technical_smoke(self) -> None:
        root = Path(__file__).resolve().parents[1]
        commands = (root / "nvidia/commands.sh").read_text(encoding="utf-8")
        spec = (root / "nvidia/rtdetr_6_25_11_smoke.yaml").read_text(
            encoding="utf-8"
        )
        readme = (root / "nvidia/README.md").read_text(encoding="utf-8")
        self.assertEqual(commands.count("--limit-per-split 8"), 4)
        self.assertIn("STOP after this technical smoke", commands)
        self.assertNotIn("trtexec", commands)
        self.assertNotIn("morocco-calibration/images/train", spec)
        self.assertIn("not a scientifically meaningful", readme)
        self.assertIn("not yet a complete executable", readme)


if __name__ == "__main__":
    unittest.main()
