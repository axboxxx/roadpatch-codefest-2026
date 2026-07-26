# RoadPatch Scope-A Cross-Environment Reproducibility

This record applies only to the exact frozen Scope-A release. It does not
verify the mutable top-level wrapper, any NVIDIA runtime, or general platform
support.

## Exact tested artifact

- Verified release:
  <https://github.com/axboxxx/roadpatch-codefest-2026/releases/tag/scope-a-v0.1>
- Archive: `RoadPatch-public-candidate-clean.zip`
- Archive size: `305415` bytes
- Archive SHA-256:
  `de52cd619e3f8f072920f542c04c615912242db24e54beba1bf7779cd52cb945`
- Generated Decision Card output SHA-256:
  `051a597ac6e0c7ed0ec5a3fda4e08b1415ea10136c4935b8501c33383d31c9f3`

The generated output is one JSON file,
`artifacts/public-release/decision-cards.json`, containing Poland and Morocco
cards. The byte-identity statement applies to that whole file; it does not mean
that the two locality cards contain identical values.

The sibling checksum manifest has 45 entries:

- 44 authorised Scope-A files;
- `PUBLIC_RELEASE_LOCK.json`, which records those 44 files.

The verifier therefore reports 44 locked files.

## Recorded Ubuntu environment

- Ubuntu 24.04.3 LTS
- Linux x86_64
- Docker
- CPython 3.12.13
- 8.0 vCPU cgroup limit
- 14.0 GiB RAM cgroup limit
- CPU-only; no NVIDIA GPU

The earlier matching run used macOS on Apple ARM. These are two recorded
environments, not a general cross-platform support claim.

## Result

**Verdict: PASS WITH DOCUMENTATION DEVIATION**

- Archive size and SHA-256 matched.
- All 45 checksum-manifest entries matched.
- Public verifier: PASS twice.
- Locked files: 44.
- Public tests: 56/56 PASS.
- Generated Decision Card output: byte-identical across the recorded Ubuntu
  and macOS environments.
- Relative links and case-sensitive paths passed.
- C.UTF-8 and explicit C locale tests passed.

## Documentation deviation

Standard Python execution generated disposable `__pycache__` directories and
`.pyc` files. No source file, lock, manifest, retained report, or generated
Decision Card output was modified.

Set `PYTHONDONTWRITEBYTECODE=1` or use a fresh extraction when a pollution-free
workspace is required.

The NVIDIA commands contain `/workspace/roadpatch` checkout assumptions. Those
paths are proposed environment placeholders. The NVIDIA pack was not executed
in this CPU-only replay.

## Claim boundary

This result demonstrates reproduction of this exact frozen archive in the
recorded Ubuntu environment and a byte match with the recorded macOS output.

**It is artifact-bound evidence, not truth-bound evidence.**

The checks cover shipped reports, manifests, declared taxonomy, declared
overlap, extracted metrics, file identities, and deterministic output. They do
not independently:

- re-hash source images that are not distributed;
- verify raw-image or annotation correctness;
- rerun the original image inference;
- establish that the original evaluator or report producer was truthful;
- validate model accuracy;
- establish general Linux, GPU, or cross-platform support;
- establish production, customer, procurement, deployment, or safety
  suitability.

## NVIDIA status

No NVIDIA GPU, CUDA, cuDNN, TensorRT, training, inference, speedup, scaling, or
cost result was produced by this verification.

The frozen Scope-A candidate contains only a technical-smoke starter: a
recorded candidate-model specification, an unexecuted configuration, a starter
export script covered by synthetic tests, proposed commands, and a defined
output contract. See
[`scope-a/nvidia/README.md`](scope-a/nvidia/README.md).
