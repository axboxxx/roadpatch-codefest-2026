<!-- SPDX-License-Identifier: Apache-2.0 -->

# RoadPatch offline three-state demo

This one-page English demo explains the three descriptive RoadPatch evidence states
for a non-technical reviewer. The measured scenario uses the retained Morocco
evidence. The no-uplift and leakage scenarios are clearly labelled illustrative
inputs that exercise the other two core paths.

## Build

From the RoadPatch project root, run:

```text
python3 demo/build_demo.py
```

The command runs the measured Morocco scenario through the official
builder-to-core retained pipeline, runs the two illustrative scenarios through
the developer core, and writes:

```text
demo/output/index.html
```

Open that file in a browser. It is a single offline page with embedded styling,
interaction, evidence values, and core-generated results. No package installation or
internet connection is required.

## Interaction

- Select any scenario card to change the visible result.
- Use Tab to reach the scenario cards.
- When a scenario card has focus, use the arrow keys, Home, or End to move between
  scenarios.
- Expand “What this result does not establish” to read the core-returned limitations.

JavaScript only changes which already-rendered panel is visible. It does not calculate
or choose an evidence state.

## Evidence boundary

- Scenario 1 reads
  `examples/detector-neutral/morocco-retained-evidence.json`.
- Scenario 2 reads `demo/evidence/no-measured-uplift.json`.
- Scenario 3 reads `demo/evidence/leakage-invalid.json`.
- Scenario 1 is rebuilt from the shipped reports/manifests through
  `roadpatch_core.pipeline`; its saved evidence digest must match.
- Scenarios 2 and 3 use `roadpatch_core.evaluate_bytes` as explicit
  illustrative developer paths.
- Every `deployment_authority` value is embedded from a core result and remains
  `false`.
- Rebuilding uses no timestamp or random value, so identical inputs produce identical
  HTML bytes.

The retained result is a single-seed, machine-generated measurement. The demo does not
establish image-level correctness, operational thresholds, public impact, NVIDIA
performance, external reviewer evidence, or licensing status. This is not deployment
approval.
