<!-- SPDX-License-Identifier: Apache-2.0 -->

# Public Wrapper Inventory

This document classifies the top-level RoadPatch repository wrapper.

**This file is not the Scope-A locked-file allowlist.** The frozen candidate is
governed by
[`scope-a/PUBLIC_RELEASE_INVENTORY.md`](scope-a/PUBLIC_RELEASE_INVENTORY.md)
and the exact release archive is independently pinned by its published
SHA-256.

## Nobody Is Limited authorisation boundary

Nobody Is Limited authorised the original RoadPatch wrapper files identified
below for release under the Apache License, Version 2.0, solely to the extent
that Nobody Is Limited owns or controls the applicable rights.

This authorisation does not apply to raw datasets, annotations, model weights,
third-party software, licence texts, dataset-derived material retaining
separate obligations, or any material owned or controlled by another person.

## Nobody Is Limited-controlled wrapper works

Subject to the authorisation boundary above:

- `README.md`
- `TEAM.md`
- `VERIFICATION.md`
- `.gitignore`
- `NOTICE`
- `PUBLIC_RELEASE_INVENTORY.md`
- `THIRD_PARTY_NOTICES.md` as a Nobody Is Limited-controlled wrapper document
  containing third-party names, licence facts, links, and attributions that
  remain subject to their underlying rights
- `assets/roadpatch-project-overview.png`, generated specifically for RoadPatch
  using an AI image-generation tool; no third-party icon pack, template, or
  supplied visual asset was intentionally used

The infographic is included under Apache-2.0 only to the extent that applicable
rights are owned or controlled by Nobody Is Limited. No claim is made about
complete knowledge of the image-generation model's training sources.

## Standard licence text

`LICENSE` is the unmodified Apache License, Version 2.0 text. It is included as
the applicable licence text and is not claimed as original RoadPatch content.

## Frozen Scope A

Everything under `scope-a/` remains governed by:

- `scope-a/PUBLIC_RELEASE_INVENTORY.md`
- `scope-a/PUBLIC_RELEASE_LOCK.json`
- `scope-a/NOTICE`
- `scope-a/THIRD_PARTY_NOTICES.md`
- `scope-a/LICENSE`

The wrapper does not expand or replace that boundary.

## Exact release assets

The `release/` directory contains:

- `RoadPatch-public-candidate-clean.zip`
- `SHA256SUMS-candidate.txt`

The verified ZIP identity is:

```text
Bytes: 305415
SHA-256:
de52cd619e3f8f072920f542c04c615912242db24e54beba1bf7779cd52cb945
```

The verified release tag is:

<https://github.com/axboxxx/roadpatch-codefest-2026/releases/tag/scope-a-v0.1>

Editing the wrapper does not change the frozen archive, its checksum manifest,
or the release tag.

## Third-party and derived material

Dataset titles, creator names, model and toolkit references, licence names,
links, and factual attributions remain subject to their underlying rights and
terms.

The Apache-2.0 licence for Nobody Is Limited-controlled wrapper expression does
not:

- relicense CoCGRCDD or Pavdistress material;
- relicense NVIDIA models, checkpoints, toolkit material, or documentation;
- cover excluded raw images, annotations, weights, packages, or earlier
  research paths;
- override the more specific notices and inventory inside `scope-a/`.

See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
