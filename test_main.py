import unittest
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys

from main import analyze

FIXTURE = json.loads((Path(__file__).parent / "examples" / "demo.json").read_text())


class ReviewTests(unittest.TestCase):
    def test_bad_handoff_does_not_change_owner(self):
        result = analyze(FIXTURE)
        self.assertEqual(result["cases"]["I1"], {"owner": "Jaya", "state": "triage"})
        self.assertEqual([i["codes"] for i in result["issues"]], [["next_action_missing"], ["owner_mismatch"]])

    def test_valid_handoff_then_containment(self):
        data = deepcopy(FIXTURE)
        data["actions"][2]["next_action"] = "Review endpoint owner note"
        self.assertEqual(analyze(data)["cases"]["I1"], {"owner": "Ravi", "state": "contain"})
        self.assertEqual(analyze(data)["accepted"], 4)

    def test_missing_and_unknown_evidence_are_distinct(self):
        data = deepcopy(FIXTURE)
        data["actions"][1]["evidence"] = ["NO"]
        data["actions"][2]["evidence"] = []
        issues = analyze(data)["issues"]
        self.assertIn("evidence_unknown", issues[0]["codes"])
        self.assertIn("evidence_missing", issues[1]["codes"])

    def test_rejects_unrecognized_action(self):
        data = deepcopy(FIXTURE)
        data["actions"][0]["kind"] = "rewrite"
        with self.assertRaisesRegex(ValueError, "unknown action"):
            analyze(data)

    def test_cli_fixture(self):
        result = subprocess.run([sys.executable, "main.py", "examples/demo.json"], check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout), analyze(FIXTURE))
