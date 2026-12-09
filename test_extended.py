import json
from pathlib import Path
import subprocess
import sys
import unittest

from main import analyze as engine

ROOT = Path(__file__).resolve().parent


class ExtendedTests(unittest.TestCase):
    def test_review_behavior_through_cli(self):
        name = "examples/extended.json"
        payload = json.loads((ROOT / name).read_text())
        process = subprocess.run(
            [sys.executable, "main.py", name], cwd=ROOT,
            check=True, capture_output=True, text=True,
        )
        result = json.loads(process.stdout)
        self.assertEqual(result, engine(payload))
        r = result["trail"]
        self.assertEqual([x["accepted"] for x in r], [True, True, False, True, False])
        self.assertEqual(result["issues"][0]["codes"], ["evidence_not_yet_captured"])
        self.assertIn("stale_expected_state", result["issues"][-1]["codes"])
        self.assertEqual(r[-1]["before"], r[-1]["after"])
