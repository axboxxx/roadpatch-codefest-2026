# RoadPatch

**A replayable evidence gate for deciding whether a computer-vision claim deserves a larger local test.**

![RoadPatch overview: a reproducible evidence gate for road-damage model claims](./assets/roadpatch-project-overview.png)

## The problem

A model may perform well in one country, dataset or operating condition.

A public authority still has to decide whether that evidence is relevant locally.

Headline accuracy is not enough.

Reviewers need to know:

- what was tested;
- where the data came from;
- which rules were applied;
- what remains uncertain;
- what should be tested next.

## What RoadPatch does

RoadPatch treats model claims as evidence packages that must be inspected.

It applies pinned evidence and decision rules.

It then produces a reviewable, non-authoritative Decision Card.

The Decision Card does not approve deployment.

It answers a narrower question:

**Does the preserved evidence justify a larger local replication study?**

## Current proof

The frozen Scope-A release includes:

- explicit evidence and decision rules;
- two retained regional cases;
- a deterministic Decision Card for the frozen inputs;
- a 44-file public verifier;
- 56 unit tests;
- a clean public release inventory;
- a prepared NVIDIA experiment path.

The exact 305,415-byte release archive was replayed in a separate Ubuntu 24.04.3 x86_64 Docker environment with CPython 3.12.13.

The public verifier passed twice.

All 56 tests passed.

The resulting Decision Card was byte-identical to the prior macOS ARM result.

Decision Card SHA-256:

```text
051a597ac6e0c7ed0ec5a3fda4e08b1415ea10136c4935b8501c33383d31c9f3
```

Release archive SHA-256:

```text
de52cd619e3f8f072920f542c04c615912242db24e54beba1bf7779cd52cb945
```

## What Scope A does not do

Scope A runs no model inference.

It does not train or fine-tune a model.

It does not choose a supplier.

It does not approve procurement.

It does not certify safety or deployment.

It does not prioritise road repairs.

The current proof is an artifact-bound evidence gate.

## Codefest target

During Codefest, the team aims to run the prepared NVIDIA TAO RT-DETR evaluation path on a real NVIDIA GPU.

The experiment will preserve:

- model identity;
- data and holdout identity;
- configuration;
- GPU and software environment;
- logs;
- predictions;
- evaluation metrics;
- validation results.

RoadPatch will pass those preserved outputs through the same evidence gate.

Success means another reviewer can see exactly what ran, challenge the evidence and decide whether a larger local study is justified.

## Why NVIDIA

NVIDIA infrastructure provides the missing execution layer.

TAO RT-DETR offers a credible path from a prepared model configuration to real GPU evaluation.

The value is not only that a model runs.

The value is that the complete path from model execution to evidence review can be preserved and inspected.

## Longer-term direction

RoadPatch starts with road-damage computer vision.

The longer-term opportunity is a portable evidence protocol for location-sensitive AI.

Possible future users include:

- suppliers preparing evidence for buyers;
- public authorities reviewing external claims;
- engineering and assurance teams comparing model evidence.

Possible future development includes:

- multi-run comparison;
- multi-region comparison;
- support for more than one detector;
- a common evidence package across suppliers.

These are future hypotheses, not current product claims.

RoadPatch is not intended to replace formal standards, engineering judgement or public procurement controls.

## Reproduce the frozen release

From the extracted Scope-A release:

```sh
python3 tools/verify_public_release.py .
python3 -m roadpatch_core retained --locality all
python3 -m unittest discover -s tests
```

Standard Python execution may create disposable `__pycache__` directories and `.pyc` files.

Use `PYTHONDONTWRITEBYTECODE=1` for a cleaner workspace, or reproduce from a fresh extraction.

The prepared NVIDIA pack contains `/workspace/roadpatch` checkout assumptions.

Those paths are environment-specific placeholders for the future GPU experiment and were not exercised in the CPU-only Scope-A replay.

## Release structure

```text
scope-a/       Frozen, inspectable Scope-A source and artifacts
release/       Exact tested archive and checksum manifest
TEAM.md        Team background and expected Codefest roles
VERIFICATION.md Cross-environment replay record
LICENSE        RoadPatch application-code licence
THIRD_PARTY_NOTICES.md Third-party model, data and tool notices
```

## Licence boundary

RoadPatch application code is released under its stated repository licence.

Third-party models, datasets and tools remain under their own terms.

No RoadPatch licence statement overrides a third-party licence.

## Team

RoadPatch combines operating judgement, AI and GPU architecture, and public-sector security expertise.

See [`TEAM.md`](TEAM.md).
