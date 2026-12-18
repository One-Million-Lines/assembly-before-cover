"""Generate an open industrial control enclosure, recipes and component templates."""

import json
import random
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent / "synthetic_images"
N = 112
SLOTS = {"J1": [65, 104, N, N], "K1": [223, 104, N, N], "F1": [381, 104, N, N]}
TYPES = ("connector", "relay", "fuse")


def tile(kind, angle=0, seed=0):
    rng = random.Random(seed)
    image = Image.new("RGB", (N, N), (38, 47, 45))
    d = ImageDraw.Draw(image)
    if kind == "connector":
        d.rounded_rectangle(
            (19, 23, 92, 85), radius=8, fill=(18, 20, 22), outline=(10, 13, 15), width=3
        )
        d.rounded_rectangle(
            (16, 17, 88, 77),
            radius=6,
            fill=(175, 178, 161),
            outline=(221, 225, 208),
            width=3,
        )
        d.rectangle((20, 25, 32, 47), fill=(63, 72, 61))
        d.rectangle((32, 20, 42, 32), fill=(104, 109, 96))
        for y in (34, 55):
            for x in (43, 61, 79):
                d.ellipse(
                    (x - 5, y - 5, x + 5, y + 5),
                    fill=(41, 46, 39),
                    outline=(108, 112, 100),
                    width=2,
                )
        d.rectangle((48, 75, 79, 87), fill=(211, 163, 56), outline=(98, 83, 36))
    elif kind == "relay":
        d.rounded_rectangle(
            (20, 15, 92, 95), radius=5, fill=(20, 22, 25), outline=(8, 10, 11), width=4
        )
        d.rounded_rectangle(
            (15, 12, 87, 86),
            radius=4,
            fill=(45, 86, 126),
            outline=(92, 139, 181),
            width=2,
        )
        d.rectangle((26, 24, 78, 46), fill=(221, 225, 211))
        d.rectangle((30, 51, 75, 55), fill=(119, 158, 184))
        d.rectangle((29, 64, 52, 67), fill=(126, 174, 190))
        for x in (26, 43, 60, 77):
            d.rectangle((x, 89, x + 5, 100), fill=(173, 171, 153))
    elif kind == "fuse":
        d.rounded_rectangle(
            (21, 31, 92, 82),
            radius=10,
            fill=(28, 30, 30),
            outline=(11, 12, 13),
            width=2,
        )
        d.rounded_rectangle(
            (20, 25, 86, 76),
            radius=10,
            fill=(225, 146, 29),
            outline=(248, 185, 76),
            width=3,
        )
        d.rectangle((27, 42, 41, 56), fill=(221, 210, 186))
        d.rectangle((73, 39, 89, 59), fill=(190, 186, 166))
        d.rectangle((44, 32, 64, 40), fill=(133, 76, 25))
    if angle == 180:
        image = image.transpose(Image.Transpose.ROTATE_180)
    # Independent low-amplitude capture noise in each template/observation.
    pixels = []
    raw = image.tobytes()
    for i in range(0, len(raw), 3):
        noise = rng.randrange(-2, 3)
        pixels.append(tuple(max(0, min(255, v + noise)) for v in raw[i : i + 3]))
    image.putdata(pixels)
    return image


def enclosure(parts, seed):
    image = Image.new("RGB", (560, 340), (41, 47, 51))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle(
        (18, 18, 542, 322),
        radius=14,
        fill=(111, 118, 120),
        outline=(187, 192, 191),
        width=4,
    )
    d.rounded_rectangle(
        (30, 30, 530, 310), radius=9, fill=(22, 33, 32), outline=(53, 65, 62), width=4
    )
    d.rectangle((47, 84, 513, 247), fill=(38, 47, 45), outline=(80, 97, 88), width=2)
    for x in range(52, 510, 8):
        d.line((x, 91, x, 96), fill=(141, 145, 132), width=1)
    for x, y in ((43, 45), (517, 45), (43, 293), (517, 293)):
        d.ellipse(
            (x - 8, y - 8, x + 8, y + 8),
            fill=(167, 173, 168),
            outline=(57, 66, 65),
            width=2,
        )
        d.line((x - 4, y, x + 4, y), fill=(64, 69, 67), width=2)
    # Cable channels and wire bundles outside the tested component ROIs.
    for j, color in enumerate(
        ((145, 47, 37), (36, 76, 122), (196, 160, 43), (26, 28, 29))
    ):
        d.line(
            (57, 57 + j * 5, 174, 57 + j * 5, 196, 74 + j * 5, 481, 74 + j * 5),
            fill=color,
            width=4,
        )
        d.line(
            (61, 266 + j * 5, 481, 266 + j * 5, 504, 245 + j * 5), fill=color, width=4
        )
    for slot, (x, y, w, h) in SLOTS.items():
        d.rectangle(
            (x - 3, y - 3, x + w + 2, y + h + 2), outline=(122, 139, 125), width=2
        )
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=(38, 47, 45))
        if slot in parts:
            image.paste(tile(*parts[slot], seed=seed), (x, y))
    return image


def generate():
    ROOT.mkdir(parents=True, exist_ok=True)
    templates = []
    for name in TYPES:
        for angle in (0, 180):
            filename = f"template-{name}-{angle}.png"
            tile(name, angle, seed=9).save(ROOT / filename)
            templates.append(
                {"component": name, "angle": angle, "image_path": filename}
            )

    def slots(variant):
        return [
            {
                "slot_id": slot,
                "roi": roi,
                "component": {
                    "J1": "connector",
                    "K1": "relay",
                    "F1": "fuse" if variant == "fused" else None,
                }[slot],
                "angle": 0,
                "angle_tolerance": 10,
                "min_confidence": 0.8,
            }
            for slot, roi in SLOTS.items()
        ]

    recipe = {
        "version": "enclosure-fixture-v2",
        "variants": {"standard": slots("standard"), "fused": slots("fused")},
    }
    cases = [
        (
            "correct-standard",
            "standard",
            {"J1": ("connector", 0), "K1": ("relay", 0)},
            "PASS",
        ),
        ("missing-relay", "standard", {"J1": ("connector", 0)}, "REJECT"),
        (
            "reversed-connector",
            "standard",
            {"J1": ("connector", 180), "K1": ("relay", 0)},
            "REJECT",
        ),
        ("wrong-part", "standard", {"J1": ("fuse", 0), "K1": ("relay", 0)}, "REJECT"),
        (
            "unexpected-fuse",
            "standard",
            {"J1": ("connector", 0), "K1": ("relay", 0), "F1": ("fuse", 0)},
            "REJECT",
        ),
        (
            "correct-fused",
            "fused",
            {"J1": ("connector", 0), "K1": ("relay", 0), "F1": ("fuse", 0)},
            "PASS",
        ),
    ]
    manifest = []
    for i, (name, variant, parts, decision) in enumerate(cases):
        filename = name + ".png"
        enclosure(parts, 100 + i).save(ROOT / filename)
        manifest.append(
            {
                "inspection_id": name,
                "part_id": "ENC-" + name,
                "variant": variant,
                "image_path": filename,
                "expected_decision": decision,
            }
        )
    for name, data in (
        ("manifest", manifest),
        ("templates", templates),
        ("recipe", recipe),
        (
            "policy",
            {
                "min_similarity": 0.8,
                "min_margin": 0.07,
                "empty_variance": 6,
                "empty_mean": 44,
                "empty_tolerance": 10,
            },
        ),
    ):
        (ROOT / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    generate()
