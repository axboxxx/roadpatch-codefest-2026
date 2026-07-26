# RoadPatch third-party notices

This file applies to the frozen public RoadPatch candidate. It identifies
material with rights or attribution obligations that are separate from the
Apache License, Version 2.0 covering original RoadPatch works.

## CoCG Road Condition - Detection Dataset (CoCGRCDD)

- Creator: Paweł Tomiło
- Institution: Politechnika Lubelska
- Version: 1
- Published: 1 October 2024
- DOI: `10.17632/snyyfknw56.1`
- Source: <https://data.mendeley.com/datasets/snyyfknw56/1>
- Source licence: Creative Commons Attribution 4.0 International
- Licence text: <https://creativecommons.org/licenses/by/4.0/>

RoadPatch distributes no CoCGRCDD source images or annotations. The public
candidate includes derived Poland JSON reports and a split manifest containing
dataset identifiers, selected filenames or group identifiers, hashes, class
mapping, split assignments, metrics, and audit facts.

Changes: RoadPatch selected and grouped records, mapped compatible source
classes to the D00/D10/D20/D40 evaluation taxonomy, generated evaluation and
audit facts, converted the result to deterministic JSON, and removed private
local paths and checkpoint paths from the public copy.

Files carrying this attribution:

- `evidence/retained/poland/baseline-report.json`
- `evidence/retained/poland/calibrated-report.json`
- `evidence/retained/poland/split-manifest.json`
- `examples/detector-neutral/poland-retained-evidence.json`

## Pavdistress

- Title: Pavdistress: A Dataset of Selected Images for the Detection and
  Recognition of Asphalt Pavement Distress Using Deep Learning
- Creator: Youssef Aouni (data collector)
- Contributor: Omar El Ogri (data manager)
- Institution: Mohamed I University
- Version: v1
- Published: 10 January 2026
- DOI: `10.5281/zenodo.18208073`
- Source: <https://zenodo.org/records/18208073>
- Source licence: Creative Commons Attribution 4.0 International
- Licence text: <https://creativecommons.org/licenses/by/4.0/>

RoadPatch distributes no Pavdistress source images or annotations. The public
candidate includes derived Morocco JSON reports and manifests containing
dataset identifiers, selected filenames or group identifiers, hashes, class
mapping, split assignments, metrics, and audit facts.

Changes: RoadPatch selected and grouped records, retained edge-crack and
road-marking examples as negative context, mapped compatible source classes to
the D00/D10/D40 evaluation taxonomy, generated evaluation and audit facts,
converted the result to deterministic JSON, and removed private local paths
and checkpoint paths from the public copy.

Files carrying this attribution:

- `evidence/retained/morocco/baseline-report.json`
- `evidence/retained/morocco/calibrated-report.json`
- `evidence/retained/morocco/calibration-manifest.json`
- `evidence/retained/morocco/holdout-manifest.json`
- `examples/detector-neutral/morocco-retained-evidence.json`

## Explicitly not included

The public candidate does not distribute:

- Ultralytics source code or documentation;
- YOLO pretrained or fine-tuned weights;
- Ultralytics-dependent training or evaluation scripts;
- RDD2022, Italy Road Damage Dataset, CoCGRCDD, or Pavdistress source images
  or annotations;
- virtual environments or downloaded third-party packages.

References to an excluded component, dataset, model, or earlier experiment do
not place that material under the RoadPatch Apache-2.0 licence.
