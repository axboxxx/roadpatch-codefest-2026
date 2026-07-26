#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the offline RoadPatch three-state demonstration."""

from __future__ import annotations

import hashlib
import html
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from roadpatch_core import (  # noqa: E402
    EVIDENCE_INVALID_OR_INSUFFICIENT,
    MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED,
    NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN,
    evaluate_bytes,
)
from roadpatch_core import pipeline  # noqa: E402


@dataclass(frozen=True)
class ScenarioSpec:
    key: str
    title: str
    evidence_path: Path
    evidence_kind: str
    expected_state: str
    retained_locality: str | None = None


SCENARIOS = (
    ScenarioSpec(
        key="measured",
        title="Local calibration changed this run",
        evidence_path=PROJECT_ROOT
        / "examples/detector-neutral/morocco-retained-evidence.json",
        evidence_kind="Actual retained Morocco evidence",
        expected_state=MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED,
        retained_locality="morocco",
    ),
    ScenarioSpec(
        key="no-uplift",
        title="Local calibration did not change the result",
        evidence_path=PROJECT_ROOT / "demo/evidence/no-measured-uplift.json",
        evidence_kind="Illustrative core-path scenario",
        expected_state=NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN,
    ),
    ScenarioSpec(
        key="leakage",
        title="The evidence has overlap",
        evidence_path=PROJECT_ROOT / "demo/evidence/leakage-invalid.json",
        evidence_kind="Illustrative core-path scenario",
        expected_state=EVIDENCE_INVALID_OR_INSUFFICIENT,
    ),
)


STATE_PRESENTATION = {
    MEASURED_LOCAL_UPLIFT_REPLICATION_REQUIRED: {
        "label": "Measured local uplift — replication required",
        "tone": "measured",
        "interpretation": (
            "This run measured higher local mAP50 without D40 regression. "
            "The finding is limited to this evidence and still requires "
            "replication and human review."
        ),
    },
    NO_MEASURED_LOCAL_UPLIFT_IN_THIS_RUN: {
        "label": "No measured local uplift in this run",
        "tone": "no-uplift",
        "interpretation": (
            "This run did not measure higher local mAP50. It does not establish "
            "that local adaptation can improve this detector, and any conclusion "
            "remains for human review."
        ),
    },
    EVIDENCE_INVALID_OR_INSUFFICIENT: {
        "label": "Evidence invalid or insufficient",
        "tone": "invalid",
        "interpretation": (
            "This evidence contains overlap, so this run does not support a "
            "valid metric comparison. No operational conclusion can be drawn, "
            "and human review remains required."
        ),
    },
}


HTML_TEMPLATE = """<!doctype html>
<!-- SPDX-License-Identifier: Apache-2.0 -->
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>RoadPatch — Locality Evidence Demo</title>
  <style>
    :root {
      --ink: #102a43;
      --muted: #486581;
      --paper: #f4f7f9;
      --surface: #ffffff;
      --navy: #082f49;
      --blue: #0369a1;
      --blue-soft: #e0f2fe;
      --amber: #9a6700;
      --amber-soft: #fff7d6;
      --red: #b42318;
      --red-soft: #fff1f0;
      --green: #146c43;
      --green-soft: #e7f6ed;
      --border: #bcccdc;
      --focus: #ffbf47;
      --shadow: 0 12px 32px rgba(16, 42, 67, 0.12);
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      color: var(--ink);
      background: var(--paper);
      font-family: Arial, Helvetica, sans-serif;
      line-height: 1.5;
    }

    .boundary {
      position: sticky;
      top: 0;
      z-index: 10;
      padding: 0.72rem 1rem;
      color: #ffffff;
      background: var(--red);
      border-bottom: 3px solid #7a180f;
      font-weight: 800;
      text-align: center;
      letter-spacing: 0.01em;
    }

    .hero {
      padding: 3.5rem 1.25rem 2.25rem;
      color: #ffffff;
      background:
        radial-gradient(circle at 88% 18%, rgba(56, 189, 248, 0.24), transparent 24rem),
        var(--navy);
    }

    .hero-inner,
    main {
      width: min(1120px, 100%);
      margin: 0 auto;
    }

    .eyebrow {
      margin: 0 0 0.5rem;
      color: #bae6fd;
      font-size: 0.82rem;
      font-weight: 800;
      letter-spacing: 0.14em;
      text-transform: uppercase;
    }

    h1 {
      max-width: 820px;
      margin: 0;
      font-size: clamp(2.15rem, 6vw, 4.7rem);
      line-height: 0.98;
      letter-spacing: -0.045em;
    }

    .tagline {
      margin: 1rem 0 1.5rem;
      color: #7dd3fc;
      font-size: clamp(1.2rem, 3vw, 1.75rem);
      font-weight: 800;
    }

    .problem {
      max-width: 790px;
      margin: 0;
      font-size: clamp(1rem, 2vw, 1.22rem);
    }

    .target-user {
      display: inline-block;
      max-width: 820px;
      margin-top: 1.25rem;
      padding: 0.7rem 0.9rem;
      color: #e0f2fe;
      border: 1px solid rgba(186, 230, 253, 0.55);
      border-radius: 0.5rem;
      background: rgba(7, 89, 133, 0.42);
    }

    main {
      padding: 2.2rem 1.25rem 4rem;
    }

    .section-heading {
      margin: 0 0 0.35rem;
      font-size: clamp(1.5rem, 4vw, 2.15rem);
      line-height: 1.15;
    }

    .section-intro {
      max-width: 720px;
      margin: 0 0 1.25rem;
      color: var(--muted);
    }

    .scenario-tabs {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 0.8rem;
      margin-bottom: 1rem;
    }

    .scenario-tab {
      min-height: 9.5rem;
      padding: 1rem;
      color: var(--ink);
      border: 2px solid var(--border);
      border-radius: 0.75rem;
      background: var(--surface);
      box-shadow: 0 2px 8px rgba(16, 42, 67, 0.05);
      cursor: pointer;
      font: inherit;
      text-align: left;
    }

    .scenario-tab:hover {
      border-color: var(--blue);
    }

    .scenario-tab[aria-selected="true"] {
      border-color: var(--blue);
      background: var(--blue-soft);
      box-shadow: 0 0 0 2px var(--blue);
    }

    .scenario-tab:focus-visible,
    summary:focus-visible {
      outline: 4px solid var(--focus);
      outline-offset: 3px;
    }

    .tab-number {
      display: block;
      margin-bottom: 0.65rem;
      color: var(--blue);
      font-size: 0.78rem;
      font-weight: 800;
      letter-spacing: 0.12em;
      text-transform: uppercase;
    }

    .tab-title {
      display: block;
      font-size: 1.03rem;
      font-weight: 800;
      line-height: 1.25;
    }

    .tab-evidence {
      display: block;
      margin-top: 0.5rem;
      color: var(--muted);
      font-size: 0.82rem;
      font-weight: 700;
    }

    .tab-result {
      display: block;
      margin-top: 0.6rem;
      color: var(--muted);
      font-size: 0.88rem;
      font-weight: 700;
    }

    .scenario-panel {
      overflow: hidden;
      border: 1px solid var(--border);
      border-radius: 0.9rem;
      background: var(--surface);
      box-shadow: var(--shadow);
    }

    .scenario-panel[hidden] {
      display: none;
    }

    .panel-heading {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 1rem;
      padding: 1.4rem;
      border-bottom: 1px solid var(--border);
    }

    .panel-heading h3 {
      margin: 0.2rem 0 0;
      font-size: clamp(1.3rem, 3vw, 1.75rem);
      line-height: 1.2;
    }

    .evidence-kind {
      margin: 0;
      color: var(--muted);
      font-size: 0.82rem;
      font-weight: 800;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .state-chip {
      flex: 0 0 auto;
      max-width: 18rem;
      padding: 0.5rem 0.75rem;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 800;
      text-align: center;
    }

    .state-chip.measured {
      color: var(--green);
      background: var(--green-soft);
    }

    .state-chip.no-uplift {
      color: var(--amber);
      background: var(--amber-soft);
    }

    .state-chip.invalid {
      color: var(--red);
      background: var(--red-soft);
    }

    .panel-grid {
      display: grid;
      grid-template-columns: minmax(0, 1.25fr) minmax(16rem, 0.75fr);
      gap: 1.2rem;
      padding: 1.4rem;
    }

    .metrics,
    .decision {
      min-width: 0;
    }

    .locality {
      margin: 0 0 1rem;
      font-size: 1rem;
    }

    .locality strong {
      display: block;
      color: var(--muted);
      font-size: 0.78rem;
      letter-spacing: 0.1em;
      text-transform: uppercase;
    }

    .metric-help {
      margin: -0.35rem 0 1rem;
      color: var(--muted);
      font-size: 0.88rem;
    }

    .metric-row {
      display: grid;
      grid-template-columns: 8rem 1fr 4.7rem;
      align-items: center;
      gap: 0.75rem;
      margin: 0.8rem 0;
    }

    .metric-name {
      font-weight: 800;
    }

    .metric-track {
      height: 0.85rem;
      overflow: hidden;
      border-radius: 999px;
      background: #d9e2ec;
    }

    .metric-fill {
      display: block;
      width: var(--bar);
      height: 100%;
      border-radius: inherit;
      background: var(--blue);
    }

    .metric-value {
      font-variant-numeric: tabular-nums;
      font-weight: 800;
      text-align: right;
    }

    .audit-box,
    .decision-box {
      margin-top: 1.15rem;
      padding: 1rem;
      border-left: 5px solid var(--blue);
      background: #f0f4f8;
    }

    .audit-box.invalid {
      border-left-color: var(--red);
      background: var(--red-soft);
    }

    .box-label {
      display: block;
      margin-bottom: 0.2rem;
      color: var(--muted);
      font-size: 0.76rem;
      font-weight: 800;
      letter-spacing: 0.1em;
      text-transform: uppercase;
    }

    .decision-box {
      margin-top: 0;
      border-left-color: var(--green);
      background: var(--green-soft);
    }

    .decision-box.invalid {
      border-left-color: var(--red);
      background: var(--red-soft);
    }

    .decision-box.no-uplift {
      border-left-color: var(--amber);
      background: var(--amber-soft);
    }

    .decision-box p {
      margin: 0;
      font-size: 1.05rem;
      font-weight: 750;
    }

    .core-facts {
      margin: 1rem 0 0;
      padding: 0;
      list-style: none;
    }

    .core-facts li {
      padding: 0.62rem 0;
      border-bottom: 1px solid #d9e2ec;
    }

    .core-facts .core-reasons {
      margin: 0.35rem 0 0;
      padding-left: 1.25rem;
    }

    .core-facts .core-reasons li {
      padding: 0.15rem 0;
      border-bottom: 0;
    }

    code {
      overflow-wrap: anywhere;
      color: #243b53;
      font-family: "Courier New", Courier, monospace;
      font-size: 0.82rem;
      font-weight: 700;
    }

    details {
      margin: 0 1.4rem 1.4rem;
      padding: 0.85rem 1rem;
      border: 1px solid var(--border);
      border-radius: 0.55rem;
      background: #fbfdff;
    }

    summary {
      cursor: pointer;
      font-weight: 800;
    }

    details ul {
      margin-bottom: 0;
      padding-left: 1.25rem;
    }

    .source-note {
      margin: 0 1.4rem 1.4rem;
      color: var(--muted);
      font-size: 0.82rem;
    }

    footer {
      padding: 1.25rem;
      color: #d9e2ec;
      background: var(--navy);
      text-align: center;
    }

    @media (max-width: 780px) {
      .scenario-tabs,
      .panel-grid {
        grid-template-columns: 1fr;
      }

      .scenario-tab {
        min-height: 0;
      }

      .panel-heading {
        flex-direction: column;
      }

      .state-chip {
        max-width: none;
      }
    }

    @media (max-width: 480px) {
      .hero {
        padding-top: 2.5rem;
      }

      .metric-row {
        grid-template-columns: 1fr auto;
      }

      .metric-track {
        grid-column: 1 / -1;
        grid-row: 2;
      }
    }
  </style>
</head>
<body>
  <div class="boundary" role="note">This is not deployment approval</div>
  <header class="hero">
    <div class="hero-inner">
      <p class="eyebrow">RoadPatch locality evidence test</p>
      <h1>RoadPatch</h1>
      <p class="tagline">Test locally before you scale.</p>
      <p class="problem">A road-damage model can look strong in one place and fail on different roads, cameras, or labels. RoadPatch checks the local evidence before a team spends more on adaptation.</p>
      <p class="target-user"><strong>For:</strong> public-sector AI evaluation leads and road-inspection suppliers deciding whether a larger local evaluation is worth commissioning.</p>
    </div>
  </header>

  <main>
    <h2 class="section-heading">Three outcomes, one bounded decision</h2>
    <p class="section-intro">Choose a scenario to see what the retained metrics and integrity audit allow the reviewer to say next.</p>
    <div class="scenario-tabs" role="tablist" aria-label="RoadPatch evidence scenarios">
__SCENARIO_BUTTONS__
    </div>
__SCENARIO_PANELS__
  </main>

  <footer>RoadPatch reports experiment evidence for a named human decision.</footer>
  <script>
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    const panels = Array.from(document.querySelectorAll('[role="tabpanel"]'));

    function activateTab(nextTab) {
      tabs.forEach((tab) => {
        const selected = tab === nextTab;
        tab.setAttribute('aria-selected', String(selected));
        tab.tabIndex = selected ? 0 : -1;
        const panel = panels.find((item) => item.id === tab.getAttribute('aria-controls'));
        if (panel) panel.hidden = !selected;
      });
    }

    tabs.forEach((tab, index) => {
      tab.addEventListener('click', () => activateTab(tab));
      tab.addEventListener('keydown', (event) => {
        let nextIndex = index;
        if (event.key === 'ArrowRight' || event.key === 'ArrowDown') {
          nextIndex = (index + 1) % tabs.length;
        } else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') {
          nextIndex = (index - 1 + tabs.length) % tabs.length;
        } else if (event.key === 'Home') {
          nextIndex = 0;
        } else if (event.key === 'End') {
          nextIndex = tabs.length - 1;
        } else {
          return;
        }
        event.preventDefault();
        activateTab(tabs[nextIndex]);
        tabs[nextIndex].focus();
      });
    });
  </script>
</body>
</html>
"""


def _relative(path: Path) -> str:
    return path.relative_to(PROJECT_ROOT).as_posix()


def _escape(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _metric(evidence: dict[str, Any], phase: str, name: str) -> float:
    value = evidence["metrics"][phase][name]
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{phase} {name} must be numeric")
    return float(value)


def _audit_summary(evidence: dict[str, Any]) -> tuple[str, str]:
    audit = evidence["audit"]
    byte_overlap = audit["byte_overlap_count"]
    group_overlap = audit["source_group_overlap_count"]
    leakage = audit["leakage_detected"]
    if leakage or byte_overlap or group_overlap:
        label = "Overlap reported in the supplied audit"
        tone = "invalid"
    else:
        label = "No overlap reported in the supplied audit"
        tone = ""
    detail = (
        f"Byte overlap: {byte_overlap}; source-group overlap: {group_overlap}; "
        f"leakage flag: {str(leakage).lower()}."
    )
    return label, f"{tone}|{detail}"


def _load_scenario(spec: ScenarioSpec) -> dict[str, Any]:
    raw = spec.evidence_path.read_bytes()
    if spec.retained_locality:
        cards = pipeline.build_decision_cards(spec.retained_locality)
        if len(cards) != 1:
            raise ValueError(
                f"retained pipeline emitted {len(cards)} cards for "
                f"{spec.retained_locality}"
            )
        card = cards[0]
        evidence_digest = hashlib.sha256(raw).hexdigest()
        if card["evidence_sha256"] != evidence_digest:
            raise ValueError(
                f"{_relative(spec.evidence_path)} does not match the retained "
                "pipeline evidence digest"
            )
        result = {
            "state": card["state"],
            "reasons": card["reasons"],
            "input_sha256": card["evidence_sha256"],
            "deployment_authority": card["deployment_authority"],
            "limitations": card["limitations"],
        }
        execution_path = "Official artifact-bound retained pipeline"
    else:
        result = evaluate_bytes(raw)
        execution_path = "Illustrative developer core path"
    if result.get("state") != spec.expected_state:
        raise ValueError(
            f"{_relative(spec.evidence_path)} emitted {result.get('state')}, "
            f"expected {spec.expected_state}"
        )
    if result.get("deployment_authority") is not False:
        raise ValueError(
            f"{_relative(spec.evidence_path)} did not retain the non-authority boundary"
        )
    evidence = json.loads(raw)
    if not isinstance(evidence, dict):
        raise ValueError(f"{_relative(spec.evidence_path)} must contain a JSON object")
    return {
        "spec": spec,
        "evidence": evidence,
        "result": result,
        "execution_path": execution_path,
    }


def _render_button(item: dict[str, Any], index: int) -> str:
    spec: ScenarioSpec = item["spec"]
    presentation = STATE_PRESENTATION[item["result"]["state"]]
    selected = index == 0
    return f"""      <button
        class="scenario-tab"
        id="tab-{_escape(spec.key)}"
        type="button"
        role="tab"
        aria-controls="panel-{_escape(spec.key)}"
        aria-selected="{str(selected).lower()}"
        tabindex="{0 if selected else -1}">
        <span class="tab-number">Scenario {index + 1}</span>
        <span class="tab-title">{_escape(spec.title)}</span>
        <span class="tab-evidence">{_escape(spec.evidence_kind)}</span>
        <span class="tab-result">{_escape(presentation["label"])}</span>
      </button>"""


def _render_panel(item: dict[str, Any], index: int) -> str:
    spec: ScenarioSpec = item["spec"]
    evidence = item["evidence"]
    result = item["result"]
    presentation = STATE_PRESENTATION[result["state"]]
    baseline = _metric(evidence, "baseline", "map50")
    calibrated = _metric(evidence, "calibrated", "map50")
    baseline_d40 = _metric(evidence, "baseline", "D40_ap50")
    calibrated_d40 = _metric(evidence, "calibrated", "D40_ap50")
    audit_label, audit_data = _audit_summary(evidence)
    audit_tone, audit_detail = audit_data.split("|", 1)
    reasons = "\n".join(
        f"                <li>{_escape(reason)}</li>" for reason in result["reasons"]
    )
    limitations = "\n".join(
        f"          <li>{_escape(limitation)}</li>"
        for limitation in result["limitations"]
    )
    hidden = "" if index == 0 else " hidden"
    authority = str(result["deployment_authority"]).lower()
    return f"""    <section
      class="scenario-panel"
      id="panel-{_escape(spec.key)}"
      role="tabpanel"
      aria-labelledby="tab-{_escape(spec.key)}"{hidden}>
      <div class="panel-heading">
        <div>
          <p class="evidence-kind">{_escape(spec.evidence_kind)}</p>
          <h3>{_escape(spec.title)}</h3>
        </div>
        <span class="state-chip {_escape(presentation["tone"])}">{_escape(presentation["label"])}</span>
      </div>
      <div class="panel-grid">
        <div class="metrics">
          <p class="locality"><strong>Locality</strong>{_escape(evidence["locality"])}</p>
          <p class="metric-help">mAP50 is a 0-to-1 test score for how well the model finds the listed damage types. D40 AP50 is the same kind of score for potholes only. Higher is better; neither score proves operational safety.</p>
          <div class="metric-row">
            <span class="metric-name">Baseline mAP50</span>
            <span class="metric-track" aria-hidden="true"><span class="metric-fill" style="--bar: {baseline * 100:.4f}%"></span></span>
            <span class="metric-value">{baseline:.6f}</span>
          </div>
          <div class="metric-row">
            <span class="metric-name">Calibrated mAP50</span>
            <span class="metric-track" aria-hidden="true"><span class="metric-fill" style="--bar: {calibrated * 100:.4f}%"></span></span>
            <span class="metric-value">{calibrated:.6f}</span>
          </div>
          <div class="metric-row">
            <span class="metric-name">Baseline D40 AP50</span>
            <span class="metric-track" aria-hidden="true"><span class="metric-fill" style="--bar: {baseline_d40 * 100:.4f}%"></span></span>
            <span class="metric-value">{baseline_d40:.6f}</span>
          </div>
          <div class="metric-row">
            <span class="metric-name">Calibrated D40 AP50</span>
            <span class="metric-track" aria-hidden="true"><span class="metric-fill" style="--bar: {calibrated_d40 * 100:.4f}%"></span></span>
            <span class="metric-value">{calibrated_d40:.6f}</span>
          </div>
          <div class="audit-box {_escape(audit_tone)}">
            <span class="box-label">Audit status</span>
            <strong>{_escape(audit_label)}</strong><br>
            <span>{_escape(audit_detail)}</span>
          </div>
        </div>
        <aside class="decision">
          <div class="decision-box {_escape(presentation["tone"])}">
            <span class="box-label">Plain-language interpretation</span>
            <p>{_escape(presentation["interpretation"])}</p>
          </div>
          <ul class="core-facts">
            <li>
              <span class="box-label">Why the core returned this state</span>
              <ul class="core-reasons">
{reasons}
              </ul>
            </li>
            <li><span class="box-label">Core-generated state</span><code>{_escape(result["state"])}</code></li>
            <li><span class="box-label">Authority field</span><code>deployment_authority: {authority}</code></li>
            <li><span class="box-label">Exact input digest</span><code>{_escape(result["input_sha256"])}</code></li>
          </ul>
        </aside>
      </div>
      <details>
        <summary>What this result does not establish</summary>
        <ul>
{limitations}
        </ul>
      </details>
      <p class="source-note"><strong>Evidence input:</strong> <code>{_escape(_relative(spec.evidence_path))}</code></p>
      <p class="source-note"><strong>Execution path:</strong> {_escape(item["execution_path"])}</p>
    </section>"""


def build_html() -> bytes:
    scenarios = [_load_scenario(spec) for spec in SCENARIOS]
    buttons = "\n".join(
        _render_button(item, index) for index, item in enumerate(scenarios)
    )
    panels = "\n".join(
        _render_panel(item, index) for index, item in enumerate(scenarios)
    )
    rendered = HTML_TEMPLATE.replace("__SCENARIO_BUTTONS__", buttons).replace(
        "__SCENARIO_PANELS__", panels
    )
    return rendered.encode("utf-8")


def main() -> int:
    output_path = PROJECT_ROOT / "demo/output/index.html"
    try:
        payload = build_html()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(payload)
    except (KeyError, OSError, TypeError, ValueError, json.JSONDecodeError) as error:
        print(f"demo build failed: {error}", file=sys.stderr)
        return 1
    print(
        f"wrote {_relative(output_path)} "
        f"sha256={hashlib.sha256(payload).hexdigest()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
