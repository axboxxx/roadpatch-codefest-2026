#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export manifest-locked RoadPatch YOLO data as TAO-compatible COCO data."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any


DEFAULT_CLASSES = ("D00", "D10", "D20", "D40")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_manifest(path: Path) -> dict[str, Any]:
    document = json.loads(path.read_bytes())
    if not isinstance(document, dict) or not isinstance(document.get("records"), list):
        raise ValueError(f"{path} must contain a records array")
    return document


def _jpeg_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as stream:
        if stream.read(2) != b"\xff\xd8":
            raise ValueError(f"{path} is not a JPEG image")
        while True:
            marker_start = stream.read(1)
            if not marker_start:
                break
            if marker_start != b"\xff":
                continue
            marker = stream.read(1)
            while marker == b"\xff":
                marker = stream.read(1)
            if marker in {b"\xd8", b"\xd9"}:
                continue
            length_raw = stream.read(2)
            if len(length_raw) != 2:
                break
            length = struct.unpack(">H", length_raw)[0]
            if marker and marker[0] in {
                0xC0,
                0xC1,
                0xC2,
                0xC3,
                0xC5,
                0xC6,
                0xC7,
                0xC9,
                0xCA,
                0xCB,
                0xCD,
                0xCE,
                0xCF,
            }:
                payload = stream.read(length - 2)
                if len(payload) < 5:
                    break
                height, width = struct.unpack(">HH", payload[1:5])
                return width, height
            stream.seek(length - 2, 1)
    raise ValueError(f"cannot read JPEG dimensions from {path}")


def _rooted_path(dataset_root: Path, value: str, field: str) -> Path:
    relative = Path(value)
    if (
        relative.is_absolute()
        or ".." in relative.parts
        or relative.as_posix() != value
    ):
        raise ValueError(f"manifest {field} path must be canonical and relative")
    resolved_root = dataset_root.resolve()
    resolved = (resolved_root / relative).resolve()
    if resolved != resolved_root and resolved_root not in resolved.parents:
        raise ValueError(f"manifest {field} path escapes dataset root")
    return resolved


def _record_paths(
    record: dict[str, Any], dataset_root: Path
) -> tuple[str, Path, Path]:
    split = record.get("split")
    if split not in {"train", "val", "test"}:
        raise ValueError("each manifest record split must be train, val, or test")
    if isinstance(record.get("image"), str):
        image_value = record["image"]
    elif isinstance(record.get("filename"), str):
        filename = Path(record["filename"])
        if filename.name != record["filename"] or filename.name in {"", ".", ".."}:
            raise ValueError("manifest filename must be one relative file name")
        image_value = f"images/{split}/{record['filename']}"
    else:
        raise ValueError("each manifest record must identify image or filename")
    image_path = _rooted_path(dataset_root, image_value, "image")
    if isinstance(record.get("label"), str):
        label_value = record["label"]
    else:
        label_value = f"labels/{split}/{image_path.stem}.txt"
    label_path = _rooted_path(dataset_root, label_value, "label")
    return split, image_path, label_path


def _expected_hash(record: dict[str, Any]) -> str:
    value = record.get("sha256", record.get("image_sha256"))
    if value is None:
        raise ValueError("each manifest record must contain an image SHA-256")
    if not (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    ):
        raise ValueError("manifest image digest must be lowercase SHA-256")
    return value


def _annotations(
    label_path: Path,
    image_id: int,
    width: int,
    height: int,
    class_count: int,
    first_annotation_id: int,
) -> list[dict[str, Any]]:
    annotations: list[dict[str, Any]] = []
    if not label_path.exists():
        raise ValueError(f"missing label file {label_path}")
    for line_number, line in enumerate(
        label_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 5:
            raise ValueError(
                f"{label_path}:{line_number} must contain five YOLO fields"
            )
        try:
            class_id = int(fields[0])
            center_x, center_y, box_width, box_height = map(float, fields[1:])
        except ValueError as error:
            raise ValueError(
                f"{label_path}:{line_number} contains a non-numeric field"
            ) from error
        values = (center_x, center_y, box_width, box_height)
        if not 0 <= class_id < class_count:
            raise ValueError(f"{label_path}:{line_number} class is out of range")
        if not all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in values):
            raise ValueError(
                f"{label_path}:{line_number} coordinates must be finite values "
                "from 0 to 1"
            )
        if box_width <= 0.0 or box_height <= 0.0:
            raise ValueError(f"{label_path}:{line_number} box must have positive area")
        x = (center_x - box_width / 2.0) * width
        y = (center_y - box_height / 2.0) * height
        pixel_width = box_width * width
        pixel_height = box_height * height
        tolerance = 0.01
        if (
            x < -tolerance
            or y < -tolerance
            or x + pixel_width > width + tolerance
        ):
            raise ValueError(f"{label_path}:{line_number} box exceeds image width")
        if y + pixel_height > height + tolerance:
            raise ValueError(f"{label_path}:{line_number} box exceeds image height")
        clipped_x = max(0.0, x)
        clipped_y = max(0.0, y)
        clipped_right = min(float(width), x + pixel_width)
        clipped_bottom = min(float(height), y + pixel_height)
        coordinate_clipped = (
            clipped_x != x
            or clipped_y != y
            or clipped_right != x + pixel_width
            or clipped_bottom != y + pixel_height
        )
        pixel_width = clipped_right - clipped_x
        pixel_height = clipped_bottom - clipped_y
        annotations.append(
            {
                "id": first_annotation_id + len(annotations),
                "image_id": image_id,
                "category_id": class_id + 1,
                "bbox": [clipped_x, clipped_y, pixel_width, pixel_height],
                "area": pixel_width * pixel_height,
                "iscrowd": 0,
                "roadpatch_coordinate_clipped": coordinate_clipped,
            }
        )
    return annotations


def export_dataset(
    manifests: list[Path],
    dataset_root: Path,
    output_root: Path,
    classes: tuple[str, ...] = DEFAULT_CLASSES,
    limit_per_split: int | None = None,
) -> dict[str, Any]:
    if output_root.exists():
        raise ValueError(f"output already exists: {output_root}")
    if len(set(classes)) != len(classes) or any(not name for name in classes):
        raise ValueError("class names must be unique and non-empty")

    records: list[tuple[Path, dict[str, Any]]] = []
    manifest_digests: list[dict[str, str]] = []
    for manifest_path in manifests:
        manifest = _load_manifest(manifest_path)
        manifest_digests.append(
            {"path": str(manifest_path), "sha256": _sha256(manifest_path)}
        )
        records.extend((manifest_path, record) for record in manifest["records"])

    selected: dict[str, list[tuple[Path, dict[str, Any]]]] = {
        "train": [],
        "val": [],
        "test": [],
    }
    for manifest_path, record in records:
        split, _, _ = _record_paths(record, dataset_root)
        if limit_per_split is None or len(selected[split]) < limit_per_split:
            selected[split].append((manifest_path, record))

    temporary_parent = output_root.parent
    temporary_parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=f".{output_root.name}-", dir=temporary_parent
    ) as directory:
        temporary_root = Path(directory) / output_root.name
        categories = [
            {"id": index + 1, "name": name, "supercategory": "road_damage"}
            for index, name in enumerate(classes)
        ]
        summary: dict[str, Any] = {
            "schema_version": 1,
            "format": "COCO object detection for NVIDIA TAO RT-DETR",
            "classes": list(classes),
            "source_manifests": manifest_digests,
            "splits": {},
        }
        image_id = 1
        annotation_id = 1
        for split, split_records in selected.items():
            if not split_records:
                continue
            images: list[dict[str, Any]] = []
            annotations: list[dict[str, Any]] = []
            image_output = temporary_root / "images" / split
            image_output.mkdir(parents=True, exist_ok=True)
            seen_names: set[str] = set()
            for _, record in split_records:
                _, image_path, label_path = _record_paths(record, dataset_root)
                if not image_path.is_file():
                    raise ValueError(f"missing image file {image_path}")
                expected_hash = _expected_hash(record)
                observed_hash = _sha256(image_path)
                if observed_hash != expected_hash:
                    raise ValueError(f"manifest digest mismatch for {image_path}")
                if image_path.name in seen_names:
                    raise ValueError(
                        f"duplicate destination filename in {split}: {image_path.name}"
                    )
                seen_names.add(image_path.name)
                if isinstance(record.get("width"), int) and isinstance(
                    record.get("height"), int
                ):
                    width, height = record["width"], record["height"]
                else:
                    width, height = _jpeg_size(image_path)
                if width <= 0 or height <= 0:
                    raise ValueError(f"invalid image dimensions for {image_path}")
                image_annotations = _annotations(
                    label_path,
                    image_id,
                    width,
                    height,
                    len(classes),
                    annotation_id,
                )
                shutil.copy2(image_path, image_output / image_path.name)
                images.append(
                    {
                        "id": image_id,
                        "file_name": image_path.name,
                        "width": width,
                        "height": height,
                        "roadpatch_source_sha256": observed_hash,
                    }
                )
                annotations.extend(image_annotations)
                annotation_id += len(image_annotations)
                image_id += 1

            annotation_output = temporary_root / "annotations"
            annotation_output.mkdir(parents=True, exist_ok=True)
            payload = {
                "info": {
                    "description": (
                        "RoadPatch manifest-locked export for NVIDIA TAO "
                        "RT-DETR; source attribution remains in the source "
                        "manifest and RoadPatch third-party notices."
                    ),
                    "version": "1",
                },
                "licenses": [],
                "categories": categories,
                "images": images,
                "annotations": annotations,
            }
            annotation_path = annotation_output / f"instances_{split}.json"
            annotation_path.write_text(
                json.dumps(payload, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            summary["splits"][split] = {
                "images": len(images),
                "annotations": len(annotations),
                "annotation_file": (
                    f"annotations/instances_{split}.json"
                ),
            }

        (temporary_root / "roadpatch-export.json").write_text(
            json.dumps(summary, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        temporary_root.replace(output_root)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", action="append", required=True, type=Path)
    parser.add_argument("--dataset-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--classes",
        default=",".join(DEFAULT_CLASSES),
        help="comma-separated class names in YOLO index order",
    )
    parser.add_argument("--limit-per-split", type=int)
    arguments = parser.parse_args(argv)
    classes = tuple(item.strip() for item in arguments.classes.split(","))
    if arguments.limit_per_split is not None and arguments.limit_per_split < 1:
        parser.error("--limit-per-split must be positive")
    try:
        summary = export_dataset(
            arguments.manifest,
            arguments.dataset_root,
            arguments.output,
            classes,
            arguments.limit_per_split,
        )
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"RoadPatch COCO export failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
