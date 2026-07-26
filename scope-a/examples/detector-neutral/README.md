<!-- SPDX-License-Identifier: Apache-2.0 -->

# Detector-neutral evidence examples

The core accepts one UTF-8 JSON object. The positive and leakage examples in
this directory are the format reference.

Required fields:

- `experiment_id`: non-empty experiment identifier.
- `frozen_holdout.identity`: non-empty identity for the retained holdout.
- `frozen_holdout.sha256`: 64-character lowercase SHA-256 digest.
- `locality`: non-empty target-locality description.
- `provenance.detector`: opaque detector provenance string.
- `provenance.evidence`: opaque evidence provenance string.
- `taxonomy_audit.baseline_taxonomy_id`,
  `taxonomy_audit.calibrated_taxonomy_id`, and
  `taxonomy_audit.holdout_taxonomy_id`: non-empty taxonomy identifiers.
- `taxonomy_audit.common_classes`: explicit, ordered, non-empty list of common
  class strings.
- `taxonomy_audit.compatible`: explicit boolean supplied by the evidence
  producer; compatibility is never inferred.
- `taxonomy_audit.mapping_provenance`: non-empty mapping/provenance string.
- `metrics.baseline.map50` and `metrics.calibrated.map50`: finite values from
  zero to one.
- `metrics.*.D40_ap50`: optional finite values from zero to one; provide both
  baseline and calibrated values or omit both.
- `audit.byte_overlap_count` and `audit.source_group_overlap_count`:
  non-negative integers.
- `audit.leakage_detected`: boolean result supplied by the evidence producer.
- `limitations`: non-empty list of strings describing run limitations.

The core validates this trust-boundary input and hashes the exact input bytes.
It does not inspect a detector or dataset. A missing or incompatible taxonomy
audit, a leakage flag, or a positive overlap count makes evidence insufficient.
Otherwise, a strictly higher calibrated `map50`, with no D40 regression when
both D40 values are supplied, describes a measured uplift that still requires
replication. All other valid comparisons describe no measured local uplift in
that run.

Run the official artifact-bound retained path from the project root:

```text
python3 -m roadpatch_core retained --locality all
```

To exercise the core interpreter with an illustrative developer-supplied
document, use the explicitly named debug path:

```text
python3 -m roadpatch_core debug-evidence examples/detector-neutral/measured-uplift.json
```

The emitted state is experiment metadata only. `deployment_authority` is always
`false`. Core-alone validates supplied assertions; only the retained path
extracts metrics and recomputes declared record intersections from the shipped
reports and manifests.
