# Cross-Environment Reproducibility

The exact frozen Scope-A release archive was replayed in a separate cloud execution environment.

## Tested artifact

- Archive size: `305415` bytes
- Archive SHA-256: `de52cd619e3f8f072920f542c04c615912242db24e54beba1bf7779cd52cb945`
- Decision Card SHA-256: `051a597ac6e0c7ed0ec5a3fda4e08b1415ea10136c4935b8501c33383d31c9f3`

The sibling checksum manifest contains 45 entries:

- 44 authorised Scope-A files;
- `PUBLIC_RELEASE_LOCK.json`.

The verifier reports 44 locked files because the lock file describes the authorised set rather than being a member of that set.

## Environment

- Ubuntu 24.04.3 LTS
- Linux x86_64
- Docker
- CPython 3.12.13
- 8.0 vCPU cgroup limit
- 14.0 GiB RAM cgroup limit
- CPU-only; no NVIDIA GPU

## Result

Verdict: PASS WITH DOCUMENTATION DEVIATION

- Archive size and SHA-256 matched.
- All 45 checksum-manifest entries matched.
- Public verifier: PASS twice.
- Locked files: 44.
- Unit tests: 56/56 PASS.
- Decision Card: byte-identical across two cloud runs.
- Decision Card SHA matched the prior macOS ARM result.
- Relative links and case-sensitive paths passed.
- C.UTF-8 and explicit C locale tests passed.

## Deviations

Standard Python execution generated disposable `__pycache__` directories and `.pyc` files.

No source file, lock, manifest or retained evidence artifact was modified.

The prepared NVIDIA pack contains `/workspace/roadpatch` checkout assumptions.

That pack was not executed and no GPU result is claimed.

## Claim boundary

This result demonstrates reproduction of this exact frozen archive in this exact Ubuntu 24.04.3 x86_64 Docker environment.

It does not establish:

- general Linux support;
- GPU support;
- production deployment;
- model accuracy;
- customer validation;
- procurement suitability;
- general cross-platform determinism.
