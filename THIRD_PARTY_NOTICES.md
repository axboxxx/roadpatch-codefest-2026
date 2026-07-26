# RoadPatch Public Wrapper — Third-Party Notices

This document applies to the top-level public wrapper. It records third-party
references and rights boundaries without changing their underlying terms.

The frozen Scope-A candidate has its own detailed notices:

[scope-a/THIRD_PARTY_NOTICES.md](scope-a/THIRD_PARTY_NOTICES.md)

## Road-damage datasets

### CoCG Road Condition - Detection Dataset (CoCGRCDD)

- Creator: Paweł Tomiło
- Institution: Politechnika Lubelska
- Version: 1
- DOI: `10.17632/snyyfknw56.1`
- Source: <https://data.mendeley.com/datasets/snyyfknw56/1>
- Source licence: Creative Commons Attribution 4.0 International

### Pavdistress

- Title: Pavdistress: A Dataset of Selected Images for the Detection and
  Recognition of Asphalt Pavement Distress Using Deep Learning
- Creator: Youssef Aouni (data collector)
- Contributor: Omar El Ogri (data manager)
- Institution: Mohamed I University
- Version: v1
- DOI: `10.5281/zenodo.18208073`
- Source: <https://zenodo.org/records/18208073>
- Source licence: Creative Commons Attribution 4.0 International

The public wrapper and frozen Scope-A candidate distribute no CoCGRCDD or
Pavdistress source images or annotations. Scope A contains derived reports,
manifests, metrics, identifiers, hashes, mappings, and audit facts with the
attribution and modification details recorded in its own notices.

Apache-2.0 applies only to RoadPatch expression and code owned or controlled by
Nobody Is Limited. It does not remove or replace the dataset attribution and
licence obligations.

## NVIDIA references

The frozen Scope-A starter records a proposed NVIDIA TAO RT-DETR candidate:

- NGC model: `nvidia/tao/rtdetr_2d_warehouse`
- Version: `trainable_rn50_v1.0.2`
- Expected weight: `rtdetr_warehouse_v1.0.2.pth`
- Governing checkpoint terms recorded by the model card: NVIDIA Open Model
  License
- Model-card source:
  <https://catalog.ngc.nvidia.com/orgs/nvidia/tao/models/rtdetr_2d_warehouse/-/version-history>

The weight is not redistributed and was not downloaded or executed in the
public candidate. It is warehouse-domain, not a current road-damage result.
Road-domain suitability, technical compatibility, event eligibility, and all
applicable terms remain gates for any future experiment.

NVIDIA TAO Toolkit, CUDA, cuDNN, TensorRT, NVIDIA documentation, and related
packages or services retain their own licences and terms. They are referenced
but not redistributed by the wrapper.

## Research and public-sector references

The README links to research papers and public-sector publications as factual
sources. Links, titles, quoted facts, standards, and organisation names remain
subject to their original publishers' rights.

These references do not imply endorsement, partnership, approval, customer
validation or sponsorship by any cited organisation.

## Infographic

`assets/roadpatch-project-overview.png` was generated specifically for
RoadPatch using an AI image-generation tool. No third-party icon pack,
template, or supplied visual asset was intentionally used.

The image is included under Apache-2.0 only to the extent that applicable
rights are owned or controlled by Nobody Is Limited. No claim is made about
complete knowledge of the image-generation model's training sources.

## Explicit exclusions

The public wrapper does not distribute:

- CoCGRCDD, Pavdistress, RDD2022, or Italy Road Damage Dataset source images or
  annotations;
- Ultralytics source code, documentation, or packages;
- YOLO, NVIDIA, or fine-tuned model weights;
- `.pt`, `.pth`, `.onnx`, TensorRT engine, or plan files;
- CUDA, cuDNN, TensorRT, TAO Toolkit, or other downloaded third-party packages;
- internal research repositories, raw test images, or private operational
  records.

References to excluded material do not place it under the RoadPatch
Apache-2.0 licence.
