<!-- SPDX-License-Identifier: Apache-2.0 -->

# RoadPatch NVIDIA bounded Day-1 experiment pack

**Status: frozen contract and technical-smoke starter; no NVIDIA run or
performance result is claimed. This is not yet a complete executable
cross-locality experiment.**

## Planned experiment

Evaluate two open detectors under the same artifact-bound RoadPatch protocol:

- full compatible-class evaluation in Poland;
- full compatible-class evaluation in Morocco;
- compatible D40-only transfer test in Italy;
- TensorRT benchmarking of only the retained candidate.

Detector A is the earlier reference detector whose retained reports are already
consumed by RoadPatch. Its code, training path, and weights remain outside this
candidate and are not being presented as licence-cleared. Detector B is the
proposed NVIDIA TAO RT-DETR path pinned in `candidate-model.json`.

The pinned checkpoint is warehouse-domain and has no road-damage head. A
randomly reset road-class head is not a scientifically meaningful “foreign
baseline.” A full RoadPatch comparison therefore also requires a
licence-cleared foreign road-damage training baseline under the same frozen
protocol. That baseline and the TAO-output-to-RoadPatch adapter do not exist in
this candidate and must not be implied by the smoke commands.

## Pinned NVIDIA input

- Model: `nvidia/tao/rtdetr_2d_warehouse`
- Version: `trainable_rn50_v1.0.2`
- Weight: `rtdetr_warehouse_v1.0.2.pth`
- Published SHA-256:
  `745f42d0378f915f27c00baca86d788de995475af990aac370340c235bee6377`
- Model-card terms: NVIDIA Open Model License
- Required TAO version recorded by the model card: `>=6.25.11`

This is a warehouse-domain starting checkpoint, not a road-damage result. Its
head-reset behaviour, road-domain suitability, download terms, and event
eligibility must pass the licence and smoke gates before a full run.

## Exact data format

TAO RT-DETR expects image directories plus COCO annotation JSON. The
standard-library `export_coco_from_roadpatch.py`:

- selects only records named by frozen RoadPatch manifests;
- verifies each available image SHA-256 before export;
- converts the existing YOLO boxes to COCO boxes;
- preserves D00/D10/D20/D40 class IDs;
- writes a source-manifest digest ledger.

Use `--limit-per-split 8` for an export smoke test. Omit it for the planned
full export. Morocco calibration and holdout manifests use separate prepared
roots and are exported separately, preventing an accidental cross-root file
substitution. Source images are intentionally absent from the public
candidate, so the commands run only in the controlled evidence workspace.

## Execution

`rtdetr_6_25_11_smoke.yaml` fixes one GPU, one node, one epoch, seed
`20260724`, FP32, 640 × 640 input, four classes, a pinned weight path, and a
small Poland-only head-reset smoke. `commands.sh` exports eight records per
split from each prepared root, verifies the starting weight, and records only
that Poland technical smoke. It intentionally does not pretend to execute the
full Poland/Morocco/Italy experiment.

This pack deliberately pins the TAO 6.25.11 Launcher syntax required by the
selected model version. If mentors require a different TAO execution surface,
the configuration values and evidence contract stay fixed while the command
transport changes and is recorded.

## RoadPatch output contract

Each detector/locality evaluation must produce a JSON report containing:

- `aggregate.map50`;
- one `per_class.<class>.ap50` entry for every compatible class;
- a separate frozen split manifest with record hashes and group IDs;
- model/config/data identities and claim limitations.

Run `validate_fixed_holdout_report.py` before passing a report into the
RoadPatch retained-evidence builder. The public RoadPatch core never infers a
missing class or silently converts Italy into a four-class benchmark.

The current pack validates an already normalised report contract; it does not
yet convert TAO evaluator output into that contract. The first GPU run must
record the actual TAO output schema and either implement and test that adapter
or stop the branch.

## Technical-smoke success criteria

The current bounded smoke succeeds only if:

1. the data export preserves exact class semantics and manifest-selected
   records;
2. the candidate weight passes checksum and licence review;
3. TAO resets, trains, and evaluates a four-class Poland smoke without hidden
   class remapping; and
4. the exact evaluator output schema and limitations are preserved.

## Gates before the full experiment

The planned cross-locality experiment starts only after:

1. a licence-cleared foreign road-damage baseline is defined for RT-DETR;
2. Poland and Morocco have separate, leakage-free local adaptation runs;
3. a tested TAO-output adapter emits the fixed RoadPatch report contract;
4. both detectors emit comparable Poland and Morocco evidence bundles;
5. Italy remains a D40-only transfer test;
6. RoadPatch rebuilds cards from the new reports/manifests; and
7. only a retained candidate proceeds to a fully recorded TensorRT benchmark.

## Kill criteria

Stop the NVIDIA branch if any is true:

- model, toolkit, weight, output-weight, dataset, or event terms fail review;
- the RT-DETR head cannot be reset while preserving D00/D10/D20/D40 semantics;
- exported record hashes or counts disagree with the frozen manifests;
- the evaluator cannot emit per-class AP50 under the same protocol;
- any calibration/test byte or source group overlaps;
- Italy results are aggregated as if Italy had the full Poland/Morocco
  taxonomy;
- TensorRT changes output semantics or cannot reproduce the retained
  candidate within a predeclared numeric tolerance.

## Primary sources

- TAO 6.25.11 RT-DETR:
  <https://docs.nvidia.com/tao/tao-toolkit/6.25.11/text/cv_finetuning/pytorch/object_detection/rt_detr.html>
- NVIDIA RT-DETR model versions:
  <https://catalog.ngc.nvidia.com/orgs/nvidia/tao/models/rtdetr_2d_warehouse/-/version-history>
- TensorRT `trtexec` benchmarking:
  <https://docs.nvidia.com/deeplearning/tensorrt/10.x.x/performance/benchmarking.html>
- TAO terms overview:
  <https://developer.nvidia.com/tao-toolkit>
