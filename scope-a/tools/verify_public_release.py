#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify a frozen RoadPatch public candidate without network access."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


LOCK_NAME = "PUBLIC_RELEASE_LOCK.json"
APACHE_LICENSE_SHA256 = (
    "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
)
FORBIDDEN_SUFFIXES = {
    ".pt",
    ".pth",
    ".onnx",
    ".engine",
    ".plan",
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".zip",
    ".tar",
    ".gz",
}
PRODUCT_PYTHON_PREFIXES = (
    "roadpatch_core/",
    "tools/build_neutral_evidence.py",
    "demo/build_demo.py",
)
FORBIDDEN_PRODUCT_IMPORTS = {
    "PIL",
    "cv2",
    "numpy",
    "requests",
    "socket",
    "torch",
    "torchvision",
    "ultralytics",
    "urllib",
}
PRIVATE_USER_PREFIX = bytes((47, 85, 115, 101, 114, 115, 47))
PRIVATE_FILE_PREFIX = b"file:" + b"///" + PRIVATE_USER_PREFIX.lstrip(b"/")


class VerificationError(RuntimeError):
    pass


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _relative_files(root: Path) -> set[str]:
    files: set[str] = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise VerificationError(
                f"candidate contains a symbolic link: {path.relative_to(root)}"
            )
        if path.is_file():
            relative = path.relative_to(root).as_posix()
            if "__pycache__" in path.parts or path.suffix == ".pyc":
                raise VerificationError(f"candidate contains cache output: {relative}")
            files.add(relative)
    return files


def _load_lock(root: Path) -> dict[str, Any]:
    try:
        lock = json.loads((root / LOCK_NAME).read_bytes())
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise VerificationError(f"cannot read {LOCK_NAME}: {error}") from error
    if not isinstance(lock, dict) or lock.get("schema_version") != 1:
        raise VerificationError("release lock schema_version must be 1")
    entries = lock.get("files")
    if not isinstance(entries, list) or not entries:
        raise VerificationError("release lock must contain a non-empty files array")
    return lock


def _verify_inventory(root: Path, lock: dict[str, Any]) -> list[dict[str, Any]]:
    entries = lock["files"]
    paths: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise VerificationError("release lock file entry must be an object")
        relative = entry.get("path")
        if not isinstance(relative, str) or not relative or relative.startswith("/"):
            raise VerificationError("release lock path must be relative and non-empty")
        path = Path(relative)
        if ".." in path.parts or path.as_posix() != relative:
            raise VerificationError(f"release lock path is not canonical: {relative}")
        paths.append(relative)
    if len(paths) != len(set(paths)):
        raise VerificationError("release lock contains duplicate paths")
    actual = _relative_files(root)
    expected = set(paths) | {LOCK_NAME}
    if actual != expected:
        missing = sorted(expected - actual)
        unexpected = sorted(actual - expected)
        raise VerificationError(
            f"candidate file-set mismatch; missing={missing}, unexpected={unexpected}"
        )
    for entry in entries:
        path = root / entry["path"]
        raw = path.read_bytes()
        observed = hashlib.sha256(raw).hexdigest()
        if entry.get("sha256") != observed or entry.get("bytes") != len(raw):
            raise VerificationError(f"release lock mismatch: {entry['path']}")
    return entries


def _verify_content_boundary(root: Path, entries: list[dict[str, Any]]) -> None:
    if _digest(root / "LICENSE") != APACHE_LICENSE_SHA256:
        raise VerificationError("LICENSE is not the pinned Apache-2.0 text")
    required = {
        "LICENSE",
        "NOTICE",
        "THIRD_PARTY_NOTICES.md",
        "PUBLIC_RELEASE_INVENTORY.md",
        "README.md",
    }
    paths = {entry["path"] for entry in entries}
    if not required.issubset(paths):
        raise VerificationError("candidate is missing a required release document")

    for entry in entries:
        relative = entry["path"]
        path = root / relative
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            raise VerificationError(f"forbidden binary/media type shipped: {relative}")
        raw = path.read_bytes()
        if PRIVATE_USER_PREFIX in raw or PRIVATE_FILE_PREFIX in raw:
            raise VerificationError(f"private absolute path shipped: {relative}")

    for relative in paths:
        if not relative.endswith(".py") or not relative.startswith(
            PRODUCT_PYTHON_PREFIXES
        ):
            continue
        tree = ast.parse((root / relative).read_text(encoding="utf-8"), relative)
        imports: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name.split(".", 1)[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module.split(".", 1)[0])
        forbidden = sorted(imports & FORBIDDEN_PRODUCT_IMPORTS)
        if forbidden:
            raise VerificationError(
                f"product runtime imports forbidden dependency in {relative}: "
                f"{forbidden}"
            )


def _verify_attribution(root: Path) -> None:
    for locality, expected_doi in (
        ("poland", "10.17632/snyyfknw56.1"),
        ("morocco", "10.5281/zenodo.18208073"),
    ):
        paths = sorted((root / f"evidence/retained/{locality}").glob("*.json"))
        if not paths:
            raise VerificationError(f"no retained evidence for {locality}")
        for path in paths:
            document = json.loads(path.read_bytes())
            attribution = document.get("source_attribution")
            if not isinstance(attribution, dict):
                raise VerificationError(
                    f"source attribution missing: {path.relative_to(root)}"
                )
            if attribution.get("doi") != expected_doi:
                raise VerificationError(
                    f"source DOI mismatch: {path.relative_to(root)}"
                )
            if attribution.get("license_url") != (
                "https://creativecommons.org/licenses/by/4.0/"
            ):
                raise VerificationError(
                    f"source licence link mismatch: {path.relative_to(root)}"
                )
            if not attribution.get("changes"):
                raise VerificationError(
                    f"modification notice missing: {path.relative_to(root)}"
                )


def _run_tests(root: Path) -> str:
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    completed = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=root,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise VerificationError(
            "public test suite failed:\n" + completed.stdout + completed.stderr
        )
    return (completed.stdout + completed.stderr).strip()


def _verify_outputs(root: Path) -> dict[str, str]:
    previous_dont_write_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root))
    try:
        from demo.build_demo import build_html
        from roadpatch_core import pipeline

        cards = {"decision_cards": pipeline.build_decision_cards("all")}
        cards_raw = pipeline.canonical_json_bytes(cards)
        saved_cards = root / "artifacts/public-release/decision-cards.json"
        if saved_cards.read_bytes() != cards_raw:
            raise VerificationError("saved Decision Cards are not an exact rebuild")
        if any(card["deployment_authority"] is not False for card in cards["decision_cards"]):
            raise VerificationError("a Decision Card claims deployment authority")
        demo_raw = build_html()
        saved_demo = root / "demo/output/index.html"
        if saved_demo.read_bytes() != demo_raw:
            raise VerificationError("saved demo is not an exact rebuild")
        return {
            "decision_cards_sha256": hashlib.sha256(cards_raw).hexdigest(),
            "demo_sha256": hashlib.sha256(demo_raw).hexdigest(),
        }
    finally:
        if sys.path and sys.path[0] == str(root):
            sys.path.pop(0)
        sys.dont_write_bytecode = previous_dont_write_bytecode


def verify_candidate(root: Path) -> dict[str, Any]:
    root = root.resolve()
    lock = _load_lock(root)
    entries = _verify_inventory(root, lock)
    _verify_content_boundary(root, entries)
    _verify_attribution(root)
    test_output = _run_tests(root)
    outputs = _verify_outputs(root)
    return {
        "status": "PASS",
        "candidate_root": root.name,
        "file_count_excluding_lock": len(entries),
        "lock_sha256": _digest(root / LOCK_NAME),
        "test_output": test_output,
        **outputs,
        "claim_boundary": (
            "This verifies the frozen file set, exact bytes, public tests, "
            "dataset attributions, and deterministic artifact-bound outputs. "
            "It does not prove source reports, labels, declared record hashes, "
            "model inference, ownership, or operational fitness are correct."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", nargs="?", default=".", type=Path)
    arguments = parser.parse_args(argv)
    try:
        summary = verify_candidate(arguments.candidate)
    except (OSError, ValueError, SyntaxError, VerificationError) as error:
        print(f"public release verification failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
