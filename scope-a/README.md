<!-- SPDX-License-Identifier: Apache-2.0 -->

# RoadPatch

## Test locally before you scale.

**RoadPatch tests whether an open road-damage detector has enough local
evidence to justify further evaluation in a new region.**

It is for a public-sector AI evaluation lead or road-inspection supplier
deciding whether a cross-region model claim deserves a larger local study.
RoadPatch is not a detector, repair-priority system, procurement rule, safety
certificate, or deployment authority.

## What is running now, and what is not

| Status | Applies to |
|---|---|
| **Running now** | this retained-evidence path: binds shipped Poland/Morocco reports and manifests by SHA-256, extracts mAP50 and D40 AP50, checks taxonomy compatibility, recomputes declared overlap, emits a non-binding Decision Card. 56 public tests pass (see "Run the official retained-evidence path"). |
| **Prepared, not executed** | the NVIDIA Day-1 pack (`nvidia/README.md`): a pinned checkpoint, licence terms, and a bounded technical-smoke starter. No NVIDIA GPU run or performance result is claimed. |
| **Codefest target** | evaluate a separately licence-cleared open detector on NVIDIA GPU infrastructure under this same protocol (see "Why an AI/GPU Codefest"). |
| **Future scope** | general detector/locality ingestion, multi-seed replication, procurement validation. Not part of this candidate. |

**This candidate executes no model inference and trains no model weights;**
its runtime is the Python standard library. Open models are not hidden
dependencies of this path — they are the systems whose cross-region transfer
claims RoadPatch is designed to evaluate.

## The gap

A road-damage detector can score well where it was trained and fail when roads,
cameras, weather, or label definitions change. A local fine-tuning result can
also look artificially strong when duplicate or near-related source frames
cross the training/test boundary.

RoadPatch turns this into a bounded, replayable evidence test:

```text
retained reports + record manifests
            |
            v
metric extraction -> taxonomy check -> byte/group overlap audit
            |
            v
      non-binding Decision Card
```

The public path extracts retained metrics, validates compatible class mappings,
and recomputes declared record intersections from shipped JSON artifacts. It
then emits one of three descriptive machine states:

1. `NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN`
2. `MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED`
3. `EVIDENCE_INVALID_OR_INSUFFICIENT`

Every Decision Card contains `deployment_authority: false`.

## Why this is a product instead of a one-off Codex answer

Codex or another capable AI agent can analyse a supplied case. RoadPatch adds a
fixed, inspectable gate around that analysis: exact artifact hashes, one
taxonomy policy, deterministic overlap checks, reproducible machine states, and
a permanently false deployment-authority field. The same candidate can be
replayed by a reviewer without trusting a prior conversation or allowing an
agent to silently change the rules. AI can help prepare or explain the
evidence; RoadPatch owns the narrow, deterministic verification contract.

## What is proved now

The current single-seed research prototype retained the same directional
pattern on two disjoint eligible-region datasets:

| Locked local holdout | Foreign baseline mAP50 | Local-calibrated mAP50 | D40 baseline AP50 | D40 calibrated AP50 |
|---|---:|---:|---:|---:|
| Poland | 0.027886 | 0.192427 | 0.012152 | 0.337372 |
| Morocco | 0.071017 | 0.654185 | 0.000000 | 0.609665 |

The public candidate does not rerun model inference. It binds each Decision
Card to exact shipped reports and manifests by SHA-256, extracts the retained
metrics, validates taxonomy mappings, and recomputes overlap from the hashes
and group identifiers declared in those manifests.

This is **artifact-bound evidence, not truth-bound evidence**. It proves that
the shipped artifacts are internally consistent with the emitted card. It does
not prove that the original evaluator, labels, report producer, or declared
hashes were correct. Raw image bytes are excluded and are not independently
rehashed by the public candidate.

**Training status, in three parts:**

1. **This candidate:** training time is *not applicable*. It evaluates
   preserved artifacts and trains no model weights.
2. **Origin of the retained evidence:** it came from more than one earlier
   YOLO11n research run, not a single one. The baseline reports record a
   **China-only** reference checkpoint; the calibrated reports record
   **China+Poland** and **China+Morocco** checkpoints. Those checkpoints are
   excluded from this release. Training hardware and exact wall-clock training
   time are not recorded in this candidate and are therefore not claimed.
3. **GPU training:** none has been executed for this candidate.

## Run the official retained-evidence path

RoadPatch uses only the Python standard library at runtime. From the project
root.

**Step 0 for a downloaded release:** compare the ZIP SHA-256 with the digest
published by the release owner, extract it into a clean directory, and run the
verifier twice before trusting the official output:

```sh
python3 tools/verify_public_release.py .
python3 tools/verify_public_release.py .
```

The verifier is deliberately separate from the Decision Card CLI. A modified
but well-formed artifact can produce a different card; the verifier is the
gate that checks the extracted file set and bytes against the frozen lock.

Then run the official product entry point:

```sh
python3 -m roadpatch_core retained --locality all
```

Write the Decision Cards to a file:

```sh
python3 -m roadpatch_core retained \
  --locality all \
  --output artifacts/public-release/decision-cards.json
```

Rebuild the deterministic retained-evidence documents and offline demo:

```sh
python3 tools/build_neutral_evidence.py
python3 demo/build_demo.py
```

Run the tests:

```sh
python3 -m unittest discover -s tests
```

The core-alone JSON interpreter is intentionally a developer path:

```sh
python3 -m roadpatch_core debug-evidence EVIDENCE.json
```

It must not be presented as the official artifact-bound product path because
it can only validate assertions already present in the supplied JSON.

## Why an AI/GPU Codefest

The current release is an evidence harness around retained detector results.
The proposed NVIDIA work is the next experiment, not a completed claim. The
concrete pinned configuration, exporter, command sequence, validation contract,
and kill criteria are in the
[`NVIDIA bounded Day-1 experiment pack`](./nvidia/README.md):

- reproduce the result across multiple seeds or folds;
- evaluate a separately licence-cleared open detector on the same local
  protocol;
- use NVIDIA GPUs to make repeated training and evaluation practical;
- measure CUDA/cuDNN training and TensorRT inference performance;
- preserve per-locality and per-class failures instead of hiding them in one
  aggregate score.

No NVIDIA speedup, GPU result, multi-node scaling, production value, customer
adoption, time saving, or cost saving is currently claimed.

## Release and data boundary

Original RoadPatch files explicitly listed in
[`PUBLIC_RELEASE_INVENTORY.md`](./PUBLIC_RELEASE_INVENTORY.md) are authorised
for Apache-2.0 release only to the extent their rights are owned or controlled
by the authorising owner. Dataset-derived rights remain separate.

The candidate includes:

- the detector-neutral core and official retained-evidence pipeline;
- sanitised Poland and Morocco reports/manifests;
- deterministic evidence examples and Decision Cards;
- public tests and an offline three-state demo;
- exact licence, notice, attribution, and release-inventory records.

It excludes Ultralytics code/documentation, YOLO weights, AGPL-dependent
research scripts, raw images, annotations, downloaded packages, and all
unlisted files. See [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md).

## Human decision remains

RoadPatch reports what one bounded experiment supports. A named human or public
authority still owns the choice of thresholds, further testing, procurement,
engineering inspection, or deployment. Team eligibility, public hosting,
external link checks, and final portal submission remain separate human gates.
