#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build canonical detector-neutral evidence from retained JSON artifacts."""

from __future__ import annotations

import hashlib
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class EvidenceSpec:
    key: str
    locality: str
    baseline_report: Path
    calibrated_report: Path
    holdout_manifest: Path
    audit_manifest: Path
    output: Path


SPECS = (
    EvidenceSpec(
        key="poland",
        locality="Poland",
        baseline_report=PROJECT_ROOT
        / "evidence/retained/poland/baseline-report.json",
        calibrated_report=PROJECT_ROOT
        / "evidence/retained/poland/calibrated-report.json",
        holdout_manifest=PROJECT_ROOT
        / "evidence/retained/poland/split-manifest.json",
        audit_manifest=PROJECT_ROOT
        / "evidence/retained/poland/split-manifest.json",
        output=PROJECT_ROOT
        / "examples/detector-neutral/poland-retained-evidence.json",
    ),
    EvidenceSpec(
        key="morocco",
        locality="Morocco",
        baseline_report=PROJECT_ROOT
        / "evidence/retained/morocco/baseline-report.json",
        calibrated_report=PROJECT_ROOT
        / "evidence/retained/morocco/calibrated-report.json",
        holdout_manifest=PROJECT_ROOT
        / "evidence/retained/morocco/holdout-manifest.json",
        audit_manifest=PROJECT_ROOT
        / "evidence/retained/morocco/calibration-manifest.json",
        output=PROJECT_ROOT
        / "examples/detector-neutral/morocco-retained-evidence.json",
    ),
)


LIMITATIONS = [
    "Single-seed point estimates; replication is required.",
    "Metrics are machine-generated values extracted from retained JSON reports.",
    (
        "RoadPatch checks internal consistency and artifact identity within the "
        "shipped evidence pack; it does not establish that the original evaluator, "
        "labels, or report producer were truthful or correct."
    ),
    (
        "Split overlap is recomputed from hashes declared in shipped manifests; "
        "the original image bytes are not re-hashed by the public candidate."
    ),
    (
        "No second-machine image inference was performed; image-level correctness "
        "is not independently reverified."
    ),
    "No operational acceptance threshold or deployment decision is encoded.",
    "No NVIDIA benchmark has been run.",
]

EXPECTED_TAXONOMIES = {
    "poland": {
        "classes": ["D00", "D10", "D20", "D40"],
        "holdout_mapping": {
            "C01": "D00",
            "C02": "D10",
            "C03": "D20",
            "C04": "D40",
        },
    },
    "morocco": {
        "classes": ["D00", "D10", "D40"],
        "calibration_mapping": {
            "source_1_longitudinal": "D00",
            "source_4_transverse": "D10",
            "source_2_pothole": "D40",
        },
        "holdout_mapping": {
            "longitudinal_crack": "D00",
            "transverse_crack": "D10",
            "pothole": "D40",
        },
    },
}


def _relative(path: Path) -> str:
    return path.relative_to(PROJECT_ROOT).as_posix()


def _load_json_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_bytes())
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"cannot read retained JSON {_relative(path)}: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"retained JSON {_relative(path)} must be an object")
    return value


def _required_value(
    document: dict[str, Any], keys: tuple[str, ...], source: Path
) -> Any:
    value: Any = document
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            pointer = "/" + "/".join(keys)
            raise ValueError(f"missing required field {_relative(source)}#{pointer}")
        value = value[key]
    return value


def _required_boolean(
    document: dict[str, Any], keys: tuple[str, ...], source: Path
) -> bool:
    value = _required_value(document, keys, source)
    if not isinstance(value, bool):
        pointer = "/" + "/".join(keys)
        raise ValueError(f"{_relative(source)}#{pointer} must be a boolean")
    return value


def _required_nonnegative_integer(
    document: dict[str, Any], keys: tuple[str, ...], source: Path
) -> int:
    value = _required_value(document, keys, source)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        pointer = "/" + "/".join(keys)
        raise ValueError(f"{_relative(source)}#{pointer} must be a non-negative integer")
    return value


def _required_metric(
    document: dict[str, Any], keys: tuple[str, ...], source: Path
) -> float:
    value = _required_value(document, keys, source)
    if isinstance(value, bool):
        valid = False
    elif isinstance(value, int):
        valid = 0 <= value <= 1
    elif isinstance(value, float):
        valid = math.isfinite(value) and 0.0 <= value <= 1.0
    else:
        valid = False
    if not valid:
        pointer = "/" + "/".join(keys)
        raise ValueError(f"{_relative(source)}#{pointer} must be a metric from 0 to 1")
    return float(value)


def _metric_set(report: dict[str, Any], path: Path) -> dict[str, float]:
    return {
        "map50": _required_metric(report, ("aggregate", "map50"), path),
        "D40_ap50": _required_metric(report, ("per_class", "D40", "ap50"), path),
    }


def _report_classes(report: dict[str, Any], path: Path) -> list[str]:
    per_class = _required_value(report, ("per_class",), path)
    if not (
        isinstance(per_class, dict)
        and per_class
        and all(isinstance(key, str) and key.strip() for key in per_class)
    ):
        raise ValueError(f"{_relative(path)}#/per_class must be a non-empty object")
    return list(per_class)


def _required_mapping(
    manifest: dict[str, Any], path: Path, keys: tuple[str, ...]
) -> dict[str, str]:
    mapping = _required_value(manifest, keys, path)
    if not (
        isinstance(mapping, dict)
        and mapping
        and all(
            isinstance(key, str)
            and key.strip()
            and isinstance(value, str)
            and value.strip()
            for key, value in mapping.items()
        )
    ):
        pointer = "/" + "/".join(keys)
        raise ValueError(
            f"{_relative(path)}#{pointer} must map non-empty source strings "
            "to non-empty target strings"
        )
    return dict(mapping)


def _taxonomy_audit(
    spec: EvidenceSpec,
    baseline_report: dict[str, Any],
    calibrated_report: dict[str, Any],
    holdout_manifest: dict[str, Any],
    audit_manifest: dict[str, Any],
) -> dict[str, Any]:
    baseline_classes = _report_classes(baseline_report, spec.baseline_report)
    calibrated_classes = _report_classes(calibrated_report, spec.calibrated_report)
    expected = EXPECTED_TAXONOMIES[spec.key]
    expected_classes = expected["classes"]
    if spec.key == "poland":
        holdout_keys = ("category_mapping",)
        holdout_mapping = _required_mapping(
            holdout_manifest, spec.holdout_manifest, holdout_keys
        )
        mapping_compatible = holdout_mapping == expected["holdout_mapping"]
        mapping_sources = [
            f"{_relative(spec.holdout_manifest)}#/category_mapping"
        ]
    else:
        holdout_keys = ("mapping",)
        holdout_mapping = _required_mapping(
            holdout_manifest, spec.holdout_manifest, holdout_keys
        )
        calibration_mapping = _required_mapping(
            audit_manifest, spec.audit_manifest, ("mapping",)
        )
        mapping_sources = [
            f"{_relative(spec.audit_manifest)}#/mapping",
            f"{_relative(spec.holdout_manifest)}#/mapping",
        ]
        mapping_compatible = (
            calibration_mapping == expected["calibration_mapping"]
            and holdout_mapping == expected["holdout_mapping"]
        )

    report_classes_compatible = (
        len(baseline_classes) == len(expected_classes)
        and set(baseline_classes) == set(expected_classes)
        and len(calibrated_classes) == len(expected_classes)
        and set(calibrated_classes) == set(expected_classes)
    )
    compatible = (
        mapping_compatible
        and report_classes_compatible
    )
    return {
        "baseline_taxonomy_id": (
            f"{_relative(spec.baseline_report)}#/per_class"
        ),
        "calibrated_taxonomy_id": (
            f"{_relative(spec.calibrated_report)}#/per_class"
        ),
        "holdout_taxonomy_id": (
            f"{_relative(spec.holdout_manifest)}#/"
            f"{'/'.join(holdout_keys)}"
        ),
        "common_classes": list(expected_classes),
        "compatible": compatible,
        "mapping_provenance": "; ".join(mapping_sources),
    }


def _source(
    path: Path, json_pointer: str, observed: bool | int
) -> dict[str, str | bool | int]:
    return {
        "path": _relative(path),
        "json_pointer": json_pointer,
        "observed": observed,
    }


def _artifact_identity(path: Path, role: str) -> dict[str, str]:
    return {
        "role": role,
        "path": _relative(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def _intersection_source(
    left_path: Path,
    left_pointer: str,
    right_path: Path,
    right_pointer: str,
    observed_count: int,
) -> dict[str, Any]:
    return {
        "left": {"path": _relative(left_path), "json_pointer": left_pointer},
        "right": {"path": _relative(right_path), "json_pointer": right_pointer},
        "observed_intersection_count": observed_count,
    }


def _required_records(document: dict[str, Any], source: Path) -> list[dict[str, Any]]:
    records = _required_value(document, ("records",), source)
    if not isinstance(records, list) or not records or not all(
        isinstance(record, dict) for record in records
    ):
        raise ValueError(f"{_relative(source)}#/records must be a non-empty array of objects")
    return records


def _records_by_split(
    document: dict[str, Any], source: Path, expected_splits: tuple[str, ...]
) -> dict[str, list[dict[str, Any]]]:
    buckets = {split: [] for split in expected_splits}
    for index, record in enumerate(_required_records(document, source)):
        split = record.get("split")
        if split not in buckets:
            raise ValueError(
                f"{_relative(source)}#/records/{index}/split must be one of "
                f"{', '.join(expected_splits)}"
            )
        buckets[split].append(record)
    if any(not records for records in buckets.values()):
        raise ValueError(f"{_relative(source)}#/records must cover every declared split")
    return buckets


def _record_strings(
    records: list[dict[str, Any]], field: str, source: Path
) -> list[str]:
    values: list[str] = []
    for index, record in enumerate(records):
        value = record.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"{_relative(source)}#/records/{index}/{field} "
                "must be a non-empty string"
            )
        values.append(value)
    return values


def _record_hashes(
    records: list[dict[str, Any]], field: str, source: Path
) -> list[str]:
    values: list[str] = []
    for index, record in enumerate(records):
        value = record.get(field)
        if not (
            isinstance(value, str)
            and len(value) == 64
            and all(character in "0123456789abcdef" for character in value)
        ):
            raise ValueError(
                f"{_relative(source)}#/records/{index}/{field} must be exactly "
                "64 lowercase hexadecimal characters"
            )
        values.append(value)
    return values


def _morocco_group_id(filename: str) -> str:
    name = Path(filename).stem
    if "_jpg.rf." in name:
        return name.split("_jpg.rf.", 1)[0]
    if ".rf." in name:
        return name.split(".rf.", 1)[0]
    return name


def _poland_audit(
    spec: EvidenceSpec, manifest: dict[str, Any] | None = None
) -> dict[str, Any]:
    manifest = manifest if manifest is not None else _load_json_object(spec.audit_manifest)
    split_records = _records_by_split(
        manifest, spec.audit_manifest, ("train", "val", "test")
    )
    hash_sets = {
        split: set(_record_hashes(records, "sha256", spec.audit_manifest))
        for split, records in split_records.items()
    }
    group_sets = {
        split: set(_record_strings(records, "group_id", spec.audit_manifest))
        for split, records in split_records.items()
    }
    pairs = (("train", "val"), ("train", "test"), ("val", "test"))
    hash_intersections = {
        pair: hash_sets[pair[0]].intersection(hash_sets[pair[1]]) for pair in pairs
    }
    group_intersections = {
        pair: group_sets[pair[0]].intersection(group_sets[pair[1]]) for pair in pairs
    }
    byte_overlap_count = len(set().union(*hash_intersections.values()))
    source_group_overlap_count = len(set().union(*group_intersections.values()))

    hashes_unique = _required_boolean(
        manifest, ("integrity", "selected_hashes_unique"), spec.audit_manifest
    )
    groups_disjoint = _required_boolean(
        manifest, ("integrity", "temporal_groups_disjoint"), spec.audit_manifest
    )
    record_count = sum(len(records) for records in split_records.values())
    observed_hashes_unique = len(set().union(*hash_sets.values())) == record_count
    observed_groups_disjoint = source_group_overlap_count == 0
    if hashes_unique != observed_hashes_unique:
        raise ValueError(
            "Poland selected_hashes_unique summary disagrees with record-level hashes"
        )
    if groups_disjoint != observed_groups_disjoint:
        raise ValueError(
            "Poland temporal_groups_disjoint summary disagrees with record-level groups"
        )
    evidence_sources: list[dict[str, Any]] = [
        _source(
            spec.audit_manifest,
            "/integrity/selected_hashes_unique",
            hashes_unique,
        ),
        _source(
            spec.audit_manifest,
            "/integrity/temporal_groups_disjoint",
            groups_disjoint,
        ),
    ]
    for left, right in pairs:
        evidence_sources.append(
            _intersection_source(
                spec.audit_manifest,
                f"/records[split={left}]/sha256",
                spec.audit_manifest,
                f"/records[split={right}]/sha256",
                len(hash_intersections[(left, right)]),
            )
        )
        evidence_sources.append(
            _intersection_source(
                spec.audit_manifest,
                f"/records[split={left}]/group_id",
                spec.audit_manifest,
                f"/records[split={right}]/group_id",
                len(group_intersections[(left, right)]),
            )
        )
    return {
        "byte_overlap_count": byte_overlap_count,
        "source_group_overlap_count": source_group_overlap_count,
        "leakage_detected": (
            byte_overlap_count > 0 or source_group_overlap_count > 0
        ),
        "evidence_sources": evidence_sources,
    }


def _morocco_audit(
    spec: EvidenceSpec,
    split_manifest: dict[str, Any] | None = None,
    holdout_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    split_manifest = (
        split_manifest
        if split_manifest is not None
        else _load_json_object(spec.audit_manifest)
    )
    holdout_manifest = (
        holdout_manifest
        if holdout_manifest is not None
        else _load_json_object(spec.holdout_manifest)
    )
    split_records = _records_by_split(
        split_manifest, spec.audit_manifest, ("train", "val")
    )
    calibration_records = split_records["train"] + split_records["val"]
    if holdout_manifest.get("source_split") != "test":
        raise ValueError(
            f"{_relative(spec.holdout_manifest)}#/source_split must be test"
        )
    holdout_records_data = _records_by_split(
        holdout_manifest, spec.holdout_manifest, ("test",)
    )["test"]
    calibration_hashes = set(
        _record_hashes(calibration_records, "sha256", spec.audit_manifest)
    )
    holdout_hashes = set(
        _record_hashes(
            holdout_records_data, "image_sha256", spec.holdout_manifest
        )
    )
    hash_intersection = calibration_hashes.intersection(holdout_hashes)

    train_groups = set(
        _record_strings(split_records["train"], "group_id", spec.audit_manifest)
    )
    val_groups = set(
        _record_strings(split_records["val"], "group_id", spec.audit_manifest)
    )
    holdout_groups = {
        _morocco_group_id(filename)
        for filename in _record_strings(
            holdout_records_data, "filename", spec.holdout_manifest
        )
    }
    group_intersections = {
        "train_val_group_overlap": train_groups.intersection(val_groups),
        "train_test_group_overlap": train_groups.intersection(holdout_groups),
        "val_test_group_overlap": val_groups.intersection(holdout_groups),
    }
    source_group_overlap_count = len(set().union(*group_intersections.values()))

    selected_unique = _required_nonnegative_integer(
        split_manifest,
        ("integrity", "unique_selected_hashes"),
        spec.audit_manifest,
    )
    selected_records = _required_nonnegative_integer(
        split_manifest, ("integrity", "selected_records"), spec.audit_manifest
    )
    holdout_unique = _required_nonnegative_integer(
        holdout_manifest, ("unique_image_hashes",), spec.holdout_manifest
    )
    holdout_records = _required_nonnegative_integer(
        holdout_manifest, ("image_count",), spec.holdout_manifest
    )
    if len(calibration_hashes) != len(calibration_records):
        raise ValueError(
            "Morocco calibration records contain within-set byte duplication"
        )
    if len(holdout_hashes) != len(holdout_records_data):
        raise ValueError(
            "Morocco holdout records contain within-set byte duplication"
        )
    if (
        selected_records != len(calibration_records)
        or selected_unique != len(calibration_hashes)
    ):
        raise ValueError(
            "Morocco calibration hash summaries disagree with record-level facts"
        )
    if (
        holdout_records != len(holdout_records_data)
        or holdout_unique != len(holdout_hashes)
    ):
        raise ValueError(
            "Morocco holdout hash summaries disagree with record-level facts"
        )

    group_counts = {
        field: _required_nonnegative_integer(
            split_manifest, ("integrity", field), spec.audit_manifest
        )
        for field in group_intersections
    }
    observed_group_counts = {
        field: len(values) for field, values in group_intersections.items()
    }
    if group_counts != observed_group_counts:
        raise ValueError(
            "Morocco group-overlap summaries disagree with record-level intersections"
        )

    evidence_sources: list[dict[str, Any]] = [
        _source(
            spec.audit_manifest,
            "/integrity/unique_selected_hashes",
            selected_unique,
        ),
        _source(
            spec.audit_manifest,
            "/integrity/selected_records",
            selected_records,
        ),
        _source(
            spec.holdout_manifest,
            "/unique_image_hashes",
            holdout_unique,
        ),
        _source(spec.holdout_manifest, "/image_count", holdout_records),
        _intersection_source(
            spec.audit_manifest,
            "/records[split=train|val]/sha256",
            spec.holdout_manifest,
            "/records/image_sha256",
            len(hash_intersection),
        ),
        _intersection_source(
            spec.audit_manifest,
            "/records[split=train|val]/group_id",
            spec.holdout_manifest,
            "/records/filename (normalized group ID)",
            len(train_groups.union(val_groups).intersection(holdout_groups)),
        ),
    ]
    evidence_sources.extend(
        _source(
            spec.audit_manifest,
            f"/integrity/{field}",
            group_counts[field],
        )
        for field in group_intersections
    )
    return {
        "byte_overlap_count": len(hash_intersection),
        "source_group_overlap_count": source_group_overlap_count,
        "leakage_detected": (
            bool(hash_intersection) or source_group_overlap_count > 0
        ),
        "evidence_sources": evidence_sources,
    }


def build_evidence(spec: EvidenceSpec) -> dict[str, Any]:
    """Build one neutral evidence object or fail on an absent required fact."""
    holdout_bytes = spec.holdout_manifest.read_bytes()
    baseline_report = _load_json_object(spec.baseline_report)
    calibrated_report = _load_json_object(spec.calibrated_report)
    holdout_manifest = _load_json_object(spec.holdout_manifest)
    audit_manifest = (
        holdout_manifest
        if spec.audit_manifest == spec.holdout_manifest
        else _load_json_object(spec.audit_manifest)
    )
    audit = (
        _poland_audit(spec, audit_manifest)
        if spec.key == "poland"
        else _morocco_audit(spec, audit_manifest, holdout_manifest)
    )
    baseline_path = _relative(spec.baseline_report)
    calibrated_path = _relative(spec.calibrated_report)
    audit_path = _relative(spec.audit_manifest)
    holdout_path = _relative(spec.holdout_manifest)
    source_artifacts = [
        _artifact_identity(spec.baseline_report, "baseline_metric_report"),
        _artifact_identity(spec.calibrated_report, "calibrated_metric_report"),
        _artifact_identity(spec.holdout_manifest, "locked_holdout_manifest"),
    ]
    if spec.audit_manifest != spec.holdout_manifest:
        source_artifacts.append(
            _artifact_identity(spec.audit_manifest, "integrity_manifest")
        )
    source_attribution = _required_value(
        holdout_manifest, ("source_attribution",), spec.holdout_manifest
    )
    if not isinstance(source_attribution, dict):
        raise ValueError(
            f"{holdout_path}#/source_attribution must be an object"
        )
    for key in ("title", "creator", "doi", "license", "license_url", "changes"):
        if key not in source_attribution:
            raise ValueError(
                f"{holdout_path}#/source_attribution/{key} is required"
            )

    return {
        "schema_version": 1,
        "experiment_id": f"roadpatch-retained-{spec.key}-locality-proof-v1",
        "locality": spec.locality,
        "frozen_holdout": {
            "identity": f"exact retained manifest bytes: {holdout_path}",
            "path": holdout_path,
            "sha256": hashlib.sha256(holdout_bytes).hexdigest(),
        },
        "provenance": {
            "detector": (
                f"detector references retained in {baseline_path}#/weights and "
                f"{calibrated_path}#/weights"
            ),
            "evidence": (
                f"metrics: {baseline_path}, {calibrated_path}; integrity: "
                f"{audit_path}; locked holdout: {holdout_path}"
            ),
        },
        "source_paths": {
            "baseline_metric_report": baseline_path,
            "calibrated_metric_report": calibrated_path,
            "integrity_manifest": audit_path,
            "locked_holdout_manifest": holdout_path,
        },
        "source_artifacts": source_artifacts,
        "taxonomy_audit": _taxonomy_audit(
            spec,
            baseline_report,
            calibrated_report,
            holdout_manifest,
            audit_manifest,
        ),
        "metrics": {
            "baseline": _metric_set(baseline_report, spec.baseline_report),
            "calibrated": _metric_set(calibrated_report, spec.calibrated_report),
        },
        "audit": audit,
        "limitations": list(LIMITATIONS),
    }


def build_documents() -> dict[str, dict[str, Any]]:
    """Build all retained-evidence documents before writing either output."""
    return {spec.key: build_evidence(spec) for spec in SPECS}


def canonical_json_bytes(document: dict[str, Any]) -> bytes:
    """Encode stable, human-readable canonical bytes with a final newline."""
    return (
        json.dumps(document, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def write_documents(documents: dict[str, dict[str, Any]]) -> None:
    for spec in SPECS:
        payload = canonical_json_bytes(documents[spec.key])
        spec.output.write_bytes(payload)
        print(
            f"wrote {_relative(spec.output)} "
            f"sha256={hashlib.sha256(payload).hexdigest()}"
        )


def main(argv: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    if arguments:
        print("usage: python3 tools/build_neutral_evidence.py", file=sys.stderr)
        return 2
    try:
        write_documents(build_documents())
    except (OSError, ValueError) as error:
        print(f"neutral evidence build failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
