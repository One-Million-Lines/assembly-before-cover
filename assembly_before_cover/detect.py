"""Fixed-camera, recipe ROI template baseline on aligned grayscale assemblies."""

from __future__ import annotations

import math
from pathlib import Path
from statistics import pvariance

from .common import digest, number, read_json, write_json
from .images import GrayImage, read_image
from .verify import load_recipe


def similarity(a: bytes, b: bytes) -> float:
    if len(a) != len(b):
        raise ValueError("template and ROI sizes differ")
    ma = sum(a) / len(a)
    mb = sum(b) / len(b)
    av = [v - ma for v in a]
    bv = [v - mb for v in b]
    denominator = math.sqrt(sum(v * v for v in av) * sum(v * v for v in bv))
    return sum(x * y for x, y in zip(av, bv)) / denominator if denominator else -1


def detect(
    image: GrayImage, recipe: dict, variant: str, templates: list[dict], policy: dict
) -> tuple[list[dict], list[str]]:
    slots = load_recipe(recipe, variant)
    minimum = number(policy["min_similarity"], "min_similarity", 0, 1)
    margin = number(policy["min_margin"], "min_margin", 0, 1)
    empty_variance = number(policy["empty_variance"], "empty_variance")
    empty_mean = number(policy["empty_mean"], "empty_mean", 0, 255)
    empty_tolerance = number(policy["empty_tolerance"], "empty_tolerance", 0, 255)
    observations = []
    uncertain = []
    for slot in slots:
        box = slot["roi"]
        if any(not isinstance(v, int) or isinstance(v, bool) for v in box):
            raise ValueError("image ROIs need integer pixel coordinates")
        crop = image.crop(*box)
        if pvariance(crop.pixels) <= empty_variance:
            if abs(sum(crop.pixels) / len(crop.pixels) - empty_mean) > empty_tolerance:
                uncertain.append(slot["slot_id"])
            continue
        candidates = []
        for t in templates:
            template = t["image"]
            if (template.width, template.height) != (crop.width, crop.height):
                continue
            candidates.append((similarity(crop.pixels, template.pixels), t))
        candidates.sort(key=lambda item: item[0], reverse=True)
        if not candidates:
            uncertain.append(slot["slot_id"])
            continue
        score, best = candidates[0]
        # Compare with the strongest alternative component/orientation hypothesis.
        alternative = next(
            (
                s
                for s, t in candidates[1:]
                if (t["component"], t["angle"]) != (best["component"], best["angle"])
            ),
            -1,
        )
        if score < minimum or score - alternative < margin:
            uncertain.append(slot["slot_id"])
            continue
        observations.append(
            {
                "detection_id": slot["slot_id"] + "-template",
                "component": best["component"],
                "bbox": box,
                "angle": best["angle"],
                "confidence": max(0, min(1, score)),
                "matcher_margin": score - alternative,
            }
        )
    return observations, uncertain


def detect_manifest(
    manifest: Path,
    recipe_path: Path,
    templates_path: Path,
    policy_path: Path,
    output: Path,
) -> list:
    recipe, policy = read_json(recipe_path), read_json(policy_path)
    templates = []
    for row in read_json(templates_path):
        path = templates_path.parent / row["image_path"]
        templates.append({**row, "image": read_image(path), "sha256": digest(path)})
    result = []
    for row in read_json(manifest):
        path = manifest.parent / row["image_path"]
        detections, uncertain = detect(
            read_image(path), recipe, row["variant"], templates, policy
        )
        result.append(
            {
                **row,
                "evidence_ref": row["image_path"],
                "image_sha256": digest(path),
                "template_sha256": {t["image_path"]: t["sha256"] for t in templates},
                "detector_policy_sha256": digest(policy_path),
                "detections": detections,
                "uncertain_slots": uncertain,
            }
        )
    write_json(output, result)
    return result
