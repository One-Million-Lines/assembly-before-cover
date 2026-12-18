"""Detect components from open-control-enclosure PNG captures."""

import json
import tempfile
import unittest
from pathlib import Path

from assembly_before_cover.detect import detect_manifest
from assembly_before_cover.verify import evaluate

ROOT = Path(__file__).resolve().parents[1] / "examples/synthetic_images"


class EnclosureImageTests(unittest.TestCase):
    def test_recipes_from_actual_captures(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            observations = root / "observations.json"
            detect_manifest(
                ROOT / "manifest.json",
                ROOT / "recipe.json",
                ROOT / "templates.json",
                ROOT / "policy.json",
                observations,
            )
            result = evaluate(ROOT / "recipe.json", observations, root / "report")
            expected = {
                r["inspection_id"]: r["expected_decision"]
                for r in json.loads((ROOT / "manifest.json").read_text())
            }
            self.assertEqual(
                {r["inspection_id"]: r["decision"] for r in result["inspections"]},
                expected,
            )
            reversal = next(
                r
                for r in result["inspections"]
                if r["inspection_id"] == "reversed-connector"
            )
            self.assertEqual(reversal["slots"][0]["reason"], "incorrect orientation")


if __name__ == "__main__":
    unittest.main()
