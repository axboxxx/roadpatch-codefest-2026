<!-- SPDX-License-Identifier: Apache-2.0 -->

# RoadPatch frozen public-release inventory

**Candidate date:** 24 July 2026  
**Release route:** Detector-neutral Route B candidate  
**Publication status:** Built candidate; not yet publicly hosted or submitted

## Owner authorisation boundary

The owner authorised the files explicitly listed as original RoadPatch works in
this frozen inventory for release under the Apache License, Version 2.0, solely
to the extent that the owner owns or controls the applicable rights.

The authorisation covers original detector-neutral RoadPatch source code and
original project documentation in this inventory. It does not cover
Ultralytics code or documentation, YOLO or fine-tuned weights, AGPL-dependent
research scripts, raw images, third-party materials, dataset-derived materials
retaining separate licence obligations, or any file authored or co-authored by
another human unless that contributor separately approves.

## Exact machine-readable inventory

`release/public-release-files.txt` is the sole source allowlist. The release
builder copies every listed path and no unlisted path, then creates
`PUBLIC_RELEASE_LOCK.json` inside the candidate with each file's byte count and
SHA-256. The separately reported ZIP SHA-256 is the external pin; a lock edited
together with its files is not an independent signature.

## Original RoadPatch works under Apache-2.0

Subject to the owner authorisation boundary above, these listed file groups are
classified as original RoadPatch works:

- `README.md`, `NOTICE`, `THIRD_PARTY_NOTICES.md`, and this inventory;
- `roadpatch_core/*.py`;
- `tools/build_neutral_evidence.py` and
  `tools/verify_public_release.py`;
- `demo/build_demo.py`, `demo/README.md`, and the generated offline HTML;
- the illustrative JSON scenarios under `demo/evidence/` and
  `examples/detector-neutral/`;
- `examples/detector-neutral/README.md`;
- the seven public tests listed in the machine-readable inventory;
- the proposed, not-yet-run files under `nvidia/`;
- `release/public-release-files.txt`.

`LICENSE` is the unmodified official Apache License, Version 2.0 text. It is
included as the applicable licence text, not claimed as an original RoadPatch
work.

## Dataset-derived files with separate obligations

These files contain facts or metadata derived from CC BY 4.0 datasets. The
Apache licence applies only to original RoadPatch expression and code; it does
not remove or replace the source attribution and licence obligations:

- all JSON files under `evidence/retained/poland/`;
- all JSON files under `evidence/retained/morocco/`;
- `examples/detector-neutral/poland-retained-evidence.json`;
- `examples/detector-neutral/morocco-retained-evidence.json`;
- `artifacts/public-release/decision-cards.json`;
- the dataset-derived values embedded in `demo/output/index.html`.

Every source report/manifest embeds its dataset title, creator, version, DOI,
licence link, and change notice. `THIRD_PARTY_NOTICES.md` repeats the
attribution at release level. No source image or annotation is distributed.

## Generated files

- `demo/output/index.html` is a deterministic build from the listed demo source
  and evidence.
- `examples/detector-neutral/*-retained-evidence.json` are deterministic builds
  from the listed retained reports/manifests.
- `artifacts/public-release/decision-cards.json` is a deterministic build from
  the official retained-evidence pipeline.
- `PUBLIC_RELEASE_LOCK.json` is generated only inside the built candidate and
  therefore is not a source-allowlist entry.

## Exact exclusions

The candidate excludes every path not listed in
`release/public-release-files.txt`, including:

- all `src/` detector-training, evaluation, and research scripts;
- all Ultralytics code/documentation and downloaded packages;
- `yolo11n.pt`, all `.pt`, `.pth`, `.onnx`, TensorRT engine/plan files, and all
  other model weights;
- `data/`, raw images, annotations, converted labels, and source archives;
- `runs/`, research reports, plots, visual-audit media, and video media;
- virtual environments, caches, bytecode, local configuration, and private
  paths;
- internal strategy, application, market, review, release-decision, and owner
  records not expressly listed;
- the internal public-evidence preparation script, whose inputs include
  excluded raw research artifacts;
- files authored or co-authored by another human unless separately approved.

## Remaining human gates

This inventory closes only the technical file boundary. Team eligibility,
other-human contributor confirmation if any is later identified, public
hosting, external link checks, communications approval, and the final portal
decision remain open human gates. No release verifier can supply those
decisions.
