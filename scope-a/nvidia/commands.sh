#!/usr/bin/env sh
# SPDX-License-Identifier: Apache-2.0
# Proposed Day-1 commands. They require accepted NVIDIA terms, TAO 6.25.11,
# an NVIDIA GPU environment, source datasets, and the pinned candidate weight.
set -eu

python3 nvidia/export_coco_from_roadpatch.py \
  --manifest data/cocgrcdd-poland-locality-gate-gap30/split-manifest.json \
  --dataset-root data/cocgrcdd-poland-locality-gate-gap30 \
  --output nvidia/work/coco/poland \
  --limit-per-split 8

python3 nvidia/export_coco_from_roadpatch.py \
  --manifest data/morocco-calibration-poc/split-manifest.json \
  --dataset-root data/morocco-calibration-poc \
  --output nvidia/work/coco/morocco-calibration \
  --limit-per-split 8

python3 nvidia/export_coco_from_roadpatch.py \
  --manifest data/morocco-overlap-blind-gate/manifest.json \
  --dataset-root data/morocco-overlap-blind-gate \
  --output nvidia/work/coco/morocco-holdout \
  --limit-per-split 8

python3 nvidia/export_coco_from_roadpatch.py \
  --manifest data/italy-pothole-blind-gate/manifest.json \
  --dataset-root data/italy-pothole-blind-gate \
  --output nvidia/work/coco/italy \
  --limit-per-split 8

python3 nvidia/verify_candidate_weight.py \
  /workspace/roadpatch/models/rtdetr_warehouse_v1.0.2.pth

tao model rtdetr train \
  -e nvidia/rtdetr_6_25_11_smoke.yaml

tao model rtdetr evaluate \
  -e nvidia/rtdetr_6_25_11_smoke.yaml \
  evaluate.checkpoint=/workspace/roadpatch/results/rtdetr-smoke/model_epoch_001.pth

# STOP after this technical smoke. Do not call this a RoadPatch comparison.
# A full run first requires the cleared foreign road baseline, separate
# Poland/Morocco adaptation configs, a tested TAO-output adapter, comparable
# fixed-holdout reports, RoadPatch card rebuild, and retained-candidate gate
# documented in nvidia/README.md.
