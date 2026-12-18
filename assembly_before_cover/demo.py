"""Generate recipe variants, localized templates and held-out assembly captures."""

import random
from pathlib import Path

from .common import write_json
from .detect import detect_manifest
from .images import GrayImage, write_pgm, write_png
from .verify import evaluate

N = 24
SLOTS = [("J1", [8, 8, N, N]), ("CLIP", [40, 8, N, N]), ("OPTION", [72, 8, N, N])]
POLICY = {
    "min_similarity": 0.8,
    "min_margin": 0.07,
    "empty_variance": 6,
    "empty_mean": 45,
    "empty_tolerance": 12,
}


def component(name: str, angle: int, seed: int = 0) -> GrayImage:
    randomizer = random.Random(seed)

    def intensity(x, y):
        if angle == 180:
            x, y = N - 1 - x, N - 1 - y
        if name == "connector":
            return (
                190 if (4 <= x < 20 and 5 <= y < 18) and not (x < 10 and y < 9) else 45
            )
        if name == "clip":
            return (
                205
                if (5 <= x < 10 and 4 <= y < 20) or (5 <= x < 19 and 15 <= y < 20)
                else 45
            )
        if name == "wrong":
            return 210 if (x - 12) ** 2 + (y - 12) ** 2 < 49 else 45
        return 45

    return GrayImage(
        N,
        N,
        bytes(
            max(0, min(255, intensity(x, y) + randomizer.randint(-2, 2)))
            for y in range(N)
            for x in range(N)
        ),
    )


def board(parts: dict, seed: int) -> GrayImage:
    w, h = 104, 40
    pix = bytearray([45] * (w * h))
    for slot, (x, y, _, _) in SLOTS:
        if slot not in parts:
            continue
        image = component(*parts[slot], seed=seed)
        for yy in range(N):
            pix[(y + yy) * w + x : (y + yy) * w + x + N] = image.pixels[
                yy * N : (yy + 1) * N
            ]
    return GrayImage(w, h, bytes(pix))


def demo(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    templates = []
    for name in ("connector", "clip", "wrong"):
        for angle in (0, 180):
            filename = f"template-{name}-{angle}.pgm"
            write_pgm(output / filename, component(name, angle))
            templates.append(
                {"component": name, "angle": angle, "image_path": filename}
            )
    write_json(output / "templates.json", templates)
    write_json(output / "detector-policy.json", POLICY)

    def slots(variant):
        return [
            {
                "slot_id": slot,
                "roi": roi,
                "component": "connector"
                if slot == "J1"
                else "clip"
                if slot == "CLIP" or variant == "plus"
                else None,
                "angle": 0,
                "angle_tolerance": 15,
                "min_confidence": 0.8,
            }
            for slot, roi in SLOTS
        ]

    recipe = {
        "version": "controller-v1",
        "variants": {"standard": slots("standard"), "plus": slots("plus")},
    }
    write_json(output / "recipe.json", recipe)
    fixtures = [
        ("standard-ok", "standard", {"J1": ("connector", 0), "CLIP": ("clip", 0)}),
        ("missing-clip", "standard", {"J1": ("connector", 0)}),
        ("reversed", "standard", {"J1": ("connector", 180), "CLIP": ("clip", 0)}),
        (
            "plus-ok",
            "plus",
            {"J1": ("connector", 0), "CLIP": ("clip", 0), "OPTION": ("clip", 0)},
        ),
        ("wrong-component", "standard", {"J1": ("clip", 0), "CLIP": ("clip", 0)}),
        (
            "extra-option",
            "standard",
            {"J1": ("connector", 0), "CLIP": ("clip", 0), "OPTION": ("clip", 0)},
        ),
    ]
    manifest = []
    for i, (name, variant, parts) in enumerate(fixtures):
        image = board(parts, seed=100 + i)
        filename = name + ".pgm"
        write_pgm(output / filename, image)
        write_png(output / (name + ".png"), image)
        manifest.append(
            {
                "inspection_id": f"ASM-{i + 1:03}",
                "part_id": f"CTRL-{i + 1:03}",
                "variant": variant,
                "image_path": filename,
            }
        )
    write_json(output / "manifest.json", manifest)
    detect_manifest(
        output / "manifest.json",
        output / "recipe.json",
        output / "templates.json",
        output / "detector-policy.json",
        output / "observations.json",
    )
    return evaluate(output / "recipe.json", output / "observations.json", output)
