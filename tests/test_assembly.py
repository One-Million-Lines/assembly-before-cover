import tempfile
import unittest
from pathlib import Path

from assembly_before_cover.common import read_json
from assembly_before_cover.demo import demo
from assembly_before_cover.verify import angle_delta, load_recipe, verify


class AssemblyTests(unittest.TestCase):
    def test_pixel_demo(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            result = demo(root)
            self.assertEqual(result["counts"], {"PASS": 2, "REJECT": 4, "REVIEW": 0})
            reasons = [
                s["reason"]
                for r in result["inspections"]
                for s in r["slots"]
                if s["state"] == "REJECT"
            ]
            self.assertEqual(
                set(reasons),
                {
                    "required component missing",
                    "incorrect orientation",
                    "incorrect component",
                    "unexpected component",
                },
            )
            self.assertTrue((root / "index.html").exists())

    def test_low_confidence_and_unassigned(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            demo(root)
            recipe = read_json(root / "recipe.json")
            observation = read_json(root / "observations.json")[0]
            observation["detections"][0]["confidence"] = 0.2
            self.assertEqual(verify(recipe, observation)["decision"], "REVIEW")
            observation["detections"][0]["confidence"] = 0.9
            observation["detections"].append(
                {
                    "detection_id": "stray",
                    "component": "clip",
                    "bbox": [0, 0, 4, 4],
                    "confidence": 0.99,
                    "angle": 0,
                }
            )
            self.assertEqual(verify(recipe, observation)["decision"], "REVIEW")

    def test_recipe_and_angle(self):
        self.assertEqual(angle_delta(359, 1), 2)
        settings = {
            "version": "v1",
            "variants": {
                "standard": [
                    {"slot_id": "A", "roi": [0, 0, 8, 8]},
                    {"slot_id": "B", "roi": [4, 4, 8, 8]},
                ]
            },
        }
        with self.assertRaisesRegex(ValueError, "overlap"):
            load_recipe(settings, "standard")


if __name__ == "__main__":
    unittest.main()
