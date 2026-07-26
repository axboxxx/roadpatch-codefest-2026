# SPDX-License-Identifier: Apache-2.0
import html
import json
import unittest

from demo.build_demo import SCENARIOS, STATE_PRESENTATION, build_html
from roadpatch_core import evaluate_bytes


class DemoTests(unittest.TestCase):
    def test_state_interpretations_do_not_encode_actions(self):
        rendered = build_html().decode("utf-8")
        self.assertNotIn("Plain-English next action", rendered)
        self.assertNotIn("Measured uplift — repeat the test", rendered)
        self.assertNotIn("Stop the current reuse claim", rendered)
        self.assertNotIn("Fix the overlap", rendered)
        self.assertIn("Plain-language interpretation", rendered)

        forbidden_commands = (
            "stop ",
            "scale ",
            "deploy",
            "procure",
            "accept",
            "reject",
            "start ",
        )
        for presentation in STATE_PRESENTATION.values():
            self.assertNotIn("next_action", presentation)
            interpretation = presentation["interpretation"]
            self.assertIn(interpretation, rendered)
            for command in forbidden_commands:
                self.assertNotIn(command, interpretation.lower())

    def test_core_reasons_and_morocco_d40_are_rendered(self):
        rendered = build_html().decode("utf-8")
        self.assertIn("Official artifact-bound retained pipeline", rendered)
        self.assertEqual(rendered.count("Actual retained Morocco evidence"), 2)
        self.assertEqual(rendered.count("Illustrative core-path scenario"), 4)
        self.assertEqual(SCENARIOS[0].retained_locality, "morocco")
        self.assertTrue(
            all(spec.retained_locality is None for spec in SCENARIOS[1:])
        )
        self.assertEqual(
            [spec.key for spec in SCENARIOS],
            ["measured", "no-uplift", "leakage"],
        )
        panels = {}
        for spec in SCENARIOS:
            start = rendered.index(f'id="panel-{spec.key}"')
            panels[spec.key] = html.unescape(
                rendered[start : rendered.index("</section>", start)]
            )

        for spec in SCENARIOS:
            result = evaluate_bytes(spec.evidence_path.read_bytes())
            for reason in result["reasons"]:
                self.assertIn(reason, panels[spec.key])

        morocco = json.loads(SCENARIOS[0].evidence_path.read_bytes())
        for phase in ("baseline", "calibrated"):
            value = morocco["metrics"][phase]["D40_ap50"]
            self.assertIn(
                f'<span class="metric-value">{value:.6f}</span>',
                panels["measured"],
            )


if __name__ == "__main__":
    unittest.main()
