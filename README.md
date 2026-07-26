# RoadPatch

**Test locally before you scale.**

RoadPatch is a replayable evidence gate for locality-sensitive computer-vision
claims. It is designed to help a public-sector evaluator or road-inspection
supplier ask whether preserved evidence supports a larger local replication
study. It does not approve deployment, procurement, safety, or road-repair
priorities.

![RoadPatch overview: current evidence gate, Codefest experiment, and conditional future](./assets/roadpatch-project-overview.png)

*The `CODEFEST` band describes proposed work, not a completed GPU result.*

## Project overview video

Watch the short RoadPatch project overview:

[RoadPatch — Test locally before you scale](https://youtu.be/0_6M8VcuckU)

## The decision

A model that performs well in one country may behave differently on other
roads, weather, cameras, labels, or operating conditions. A reviewer therefore
needs more than a headline score.

RoadPatch asks:

> **Does this preserved evidence support a larger local replication study?**

It treats the claim as an evidence package, applies pinned rules, and emits
non-authoritative Decision Card output. A named human evaluator retains every
decision about funding, procurement, deployment, safety, and operations.

A practical human reading of the three states is:

- `EVIDENCE_INVALID_OR_INSUFFICIENT` — correct the evidence package before
  interpreting it;
- `NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN` — this evidence does not support
  advancing the transfer claim;
- `MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED` — this evidence supports
  considering a replicated local study.

## What is built now

The frozen Scope-A release replays retained Poland and Morocco evidence. It:

- binds shipped reports and manifests by SHA-256;
- extracts aggregate mAP50 and available D40 AP50;
- checks declared taxonomy compatibility;
- recomputes declared byte and source-group overlap from shipped JSON;
- records limitations and keeps `deployment_authority: false`;
- generates one JSON output file containing Poland and Morocco cards.

The exact 305,415-byte archive has 44 authorised locked files. Its sibling
checksum manifest has 45 entries because it also includes
`PUBLIC_RELEASE_LOCK.json`.

The public verifier passed twice and all 56 tests passed in an Ubuntu 24.04.3
x86_64 Docker environment. The generated Decision Card output matched
byte-for-byte with the prior macOS Apple ARM result.

```text
Decision Card output SHA-256:
051a597ac6e0c7ed0ec5a3fda4e08b1415ea10136c4935b8501c33383d31c9f3

Release archive SHA-256:
de52cd619e3f8f072920f542c04c615912242db24e54beba1bf7779cd52cb945
```

## The load-bearing boundary

**This is artifact-bound evidence, not truth-bound evidence.**

RoadPatch checks what the shipped reports and manifests support. It does not
independently recompute model accuracy from raw images or predictions, prove
that labels are correct, or establish that the original evaluator and report
producer were truthful.

The value is a fixed, inspectable way to challenge what the shipped artifacts
say was tested, where the declared evidence came from, whether the declared
split is internally consistent, and what that evidence does—and does not—
justify next.

## Why the problem is credible

Only three external findings are used to frame the opportunity:

1. Research benchmarks show that computer-vision performance can change across
   geography and operating conditions.
2. Among 67 responding English councils that were paying external AI suppliers
   or procuring AI tools, 58% rated understanding how to evaluate solutions as
   a great or moderate barrier. The LGA cautions that the survey is a snapshot
   of respondents, not representative of all English councils. This is context,
   not RoadPatch customer validation.
3. England's PAS 2161 regime is an adjacent example of representative trials,
   defined accuracy and repeatability criteria, and a formal approval process.
   It may also be a substitute; it does not validate RoadPatch or prove demand
   for another layer.

## What exists for NVIDIA today

The repository contains a bounded NVIDIA TAO RT-DETR technical-smoke starter:

- a recorded candidate-model specification;
- an unexecuted one-GPU smoke configuration;
- a starter export script covered by synthetic tests;
- proposed export, checksum, train, and evaluate commands;
- a defined RoadPatch output contract.

It does **not** contain a downloaded or selected road-damage checkpoint, a real
source-image export, a GPU run, a tested TAO-output adapter, or an end-to-end
GPU-to-Decision-Card path.

## Codefest experiment

If selected, the team aims to use NVIDIA GPU infrastructure and mentor support
to:

1. select and licence-check one technically compatible open road-damage model;
2. record model, data, holdout, configuration, GPU, and software identities;
3. run a bounded evaluation and preserve logs, predictions, and metrics;
4. observe the real TAO output schema and implement the missing adapter;
5. test repeated runs under declared output and metric tolerances;
6. pass the resulting evidence through the same non-authoritative gate.

The proposed Codefest experiment is intended to fail closed. It would stop if
provenance, split, taxonomy, checkpoint, event eligibility, toolkit, or dataset
terms failed review. If no suitable licence-cleared and technically compatible
road-damage model can be selected, RoadPatch will make no road-damage
performance claim. A plumbing-only smoke test may still be recorded explicitly
as such.

No GPU speedup, accuracy improvement, training time, cost saving, TensorRT
result, multi-node result, or customer outcome is claimed today.

## Why this team

RoadPatch combines senior commercial and product judgement, AI/GPU and data
platform architecture, and public-sector, telecom, and cybersecurity
evaluation. The current artifact should not be read as a joint three-person
build; the complementary roles describe how the team aims to complete and
challenge the proposed Codefest experiment. See [`TEAM.md`](TEAM.md).

## Longer-term hypothesis

If the Codefest experiment validates the approach, RoadPatch could evolve into
a portable evidence protocol for locality-sensitive model claims across
suppliers, regions, and operating conditions. Possible future uses include
normalising supplier evidence and preserving provenance between model
documentation and a larger assurance process.

There is no customer, buyer, paid pilot, or confirmed institutional partner
today. RoadPatch is not another road-inspection platform and is not intended to
replace PAS 2161, engineering judgement, formal approval, or procurement
controls.

## Reproduce the frozen release

From the repository root:

```sh
cd scope-a
python3 tools/verify_public_release.py .
python3 tools/verify_public_release.py .
python3 -m roadpatch_core retained --locality all
python3 -m unittest discover -s tests
```

Standard Python execution may create disposable `__pycache__` directories and
`.pyc` files. Set `PYTHONDONTWRITEBYTECODE=1` or use a fresh extraction for a
cleaner workspace.

The NVIDIA commands contain `/workspace/roadpatch` placeholders. They were not
exercised in the CPU-only Scope-A replay.

## Release and licence boundary

- [`scope-a/`](scope-a/) contains the frozen, inspectable candidate and is
  governed by its own release inventory.
- [`release/`](release/) contains the exact tested ZIP and checksum manifest.
- [`VERIFICATION.md`](VERIFICATION.md) records the bounded Ubuntu replay.
- [`PUBLIC_RELEASE_INVENTORY.md`](PUBLIC_RELEASE_INVENTORY.md) classifies the
  top-level wrapper; it is not the Scope-A locked-file allowlist.
- Apache-2.0 applies only to RoadPatch works owned or controlled by Nobody Is
  Limited and identified by the applicable inventory. Dataset, model, toolkit,
  and other third-party rights remain separate.

Verified release:
<https://github.com/axboxxx/roadpatch-codefest-2026/releases/tag/scope-a-v0.1>

## Primary sources

- [WILDS: A Benchmark of in-the-Wild Distribution Shifts](https://arxiv.org/abs/2012.07421)
- [GeoNet: Benchmarking Unsupervised Adaptation Across Geographies](https://openaccess.thecvf.com/content/CVPR2023/html/Kalluri_GeoNet_Benchmarking_Unsupervised_Adaptation_Across_Geographies_CVPR_2023_paper.html)
- [LGA State of the Sector: Artificial Intelligence — 2025 update](https://www.local.gov.uk/publications/state-sector-artificial-intelligence)
- [DfT road-condition monitoring standard — PAS 2161](https://www.gov.uk/government/publications/road-condition-monitoring-standard-pas-2161)
- [RoadPatch team](TEAM.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
