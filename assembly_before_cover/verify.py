"""Match detected components to a versioned, variant-specific assembly recipe."""

from __future__ import annotations

from pathlib import Path

from .common import digest, metric, number, read_json, report, table, write_json


def rect(raw: list) -> tuple[float, float, float, float]:
    if not isinstance(raw, list) or len(raw) != 4:
        raise ValueError("rectangle requires [x,y,width,height]")
    x, y, w, h = [number(v, "rectangle coordinate") for v in raw]
    if w == 0 or h == 0:
        raise ValueError("rectangle size must be positive")
    return x, y, w, h


def overlap(a, b):
    return min(a[0] + a[2], b[0] + b[2]) > max(a[0], b[0]) and min(
        a[1] + a[3], b[1] + b[3]
    ) > max(a[1], b[1])


def contains(slot, box):
    # Half-open boundaries and explicit box containment avoid ambiguous centers.
    return (
        slot[0] <= box[0]
        and slot[1] <= box[1]
        and box[0] + box[2] <= slot[0] + slot[2]
        and box[1] + box[3] <= slot[1] + slot[3]
    )


def angle_delta(a, b):
    return abs((a - b + 180) % 360 - 180)


def load_recipe(data: dict, variant: str) -> list[dict]:
    if not data.get("version") or variant not in data["variants"]:
        raise ValueError("unknown recipe version or variant")
    slots = []
    for row in data["variants"][variant]:
        if not row.get("slot_id") or row["slot_id"] in {s["slot_id"] for s in slots}:
            raise ValueError("empty or duplicate slot ID")
        box = rect(row["roi"])
        if any(overlap(box, s["box"]) for s in slots):
            raise ValueError("recipe slots overlap")
        expected = row.get("component")
        if expected is not None and (not isinstance(expected, str) or not expected):
            raise ValueError("invalid component")
        slots.append(
            {
                **row,
                "box": box,
                "angle": number(row.get("angle", 0), "angle", 0, 360),
                "angle_tolerance": number(
                    row.get("angle_tolerance", 10), "angle_tolerance", 0, 180
                ),
                "min_confidence": number(
                    row.get("min_confidence", 0.8), "min_confidence", 0, 1
                ),
            }
        )
    if not slots:
        raise ValueError("recipe contains no slots")
    return slots


def verify(recipe: dict, observation: dict) -> dict:
    variant = observation["variant"]
    slots = load_recipe(recipe, variant)
    uncertain_slots = observation.get("uncertain_slots", [])
    if not isinstance(uncertain_slots, list) or set(uncertain_slots) - {
        s["slot_id"] for s in slots
    }:
        raise ValueError("uncertain_slots contains unknown recipe slots")
    detections = []
    seen = set()
    for item in observation["detections"]:
        key = item["detection_id"]
        if not key or key in seen:
            raise ValueError("empty or duplicate detection ID")
        seen.add(key)
        if not isinstance(item.get("component"), str) or not item["component"]:
            raise ValueError("invalid detected component")
        angle = (
            None
            if item.get("angle") is None
            else number(item["angle"], "angle", 0, 360)
        )
        detections.append(
            {
                **item,
                "box": rect(item["bbox"]),
                "confidence": number(item["confidence"], "confidence", 0, 1),
                "angle": angle,
            }
        )
    assigned = set()
    results = []
    for slot in slots:
        matches = [d for d in detections if contains(slot["box"], d["box"])]
        assigned.update(d["detection_id"] for d in matches)
        expected = slot.get("component")
        uncertain = slot["slot_id"] in uncertain_slots
        if uncertain:
            state = "REVIEW"
            reason = "visual evidence uncertain"
        elif len(matches) > 1:
            state = "REVIEW"
            reason = "multiple detections within slot"
        elif not matches:
            state = "PASS" if expected is None else "REJECT"
            reason = (
                "empty as required"
                if expected is None
                else "required component missing"
            )
        else:
            d = matches[0]
            if d["confidence"] < slot["min_confidence"]:
                state = "REVIEW"
                reason = "low detection confidence"
            elif d["component"] == "unknown":
                state = "REVIEW"
                reason = "unrecognized component"
            elif d["component"] != expected:
                state = "REJECT"
                reason = (
                    "unexpected component"
                    if expected is None
                    else "incorrect component"
                )
            elif d["angle"] is None:
                state = "REVIEW"
                reason = "orientation unavailable"
            elif angle_delta(d["angle"], slot["angle"]) > slot["angle_tolerance"]:
                state = "REJECT"
                reason = "incorrect orientation"
            else:
                state = "PASS"
                reason = "matches recipe"
        results.append(
            {
                "slot_id": slot["slot_id"],
                "expected": expected,
                "roi": slot["roi"],
                "state": state,
                "reason": reason,
                "detections": [
                    {k: v for k, v in d.items() if k != "box"} for d in matches
                ],
            }
        )
    outside = [
        d["detection_id"] for d in detections if d["detection_id"] not in assigned
    ]
    states = [r["state"] for r in results]
    decision = (
        "REJECT"
        if "REJECT" in states
        else "REVIEW"
        if "REVIEW" in states or outside
        else "PASS"
    )
    return {
        "inspection_id": observation["inspection_id"],
        "part_id": observation["part_id"],
        "variant": variant,
        "recipe_version": recipe["version"],
        "evidence_ref": observation.get("evidence_ref", ""),
        "decision": decision,
        "slots": results,
        "unassigned_detections": outside,
    }


def evaluate(recipe_path: Path, observations_path: Path, output: Path) -> dict:
    recipe = read_json(recipe_path)
    results = []
    seen = set()
    for observation in read_json(observations_path):
        key = observation["inspection_id"]
        if not key or key in seen:
            raise ValueError("empty or duplicate inspection ID")
        seen.add(key)
        results.append(verify(recipe, observation))
    if not results:
        raise ValueError("no assembly observations")
    counts = {
        d: sum(r["decision"] == d for r in results)
        for d in ("PASS", "REJECT", "REVIEW")
    }
    result = {
        "schema_version": 1,
        "inputs": {
            "recipe": digest(recipe_path),
            "observations": digest(observations_path),
        },
        "counts": counts,
        "inspections": results,
    }
    write_json(output / "assembly.json", result)
    body = (
        '<div class="metrics">'
        + "".join(metric(d, n) for d, n in counts.items())
        + "</div>"
    )
    body += "<h2>Inspection results</h2>" + table(
        ["ID", "Part", "Variant", "Decision", "Unassigned detections"],
        [
            [
                r["inspection_id"],
                r["part_id"],
                r["variant"],
                r["decision"],
                ", ".join(r["unassigned_detections"]),
            ]
            for r in results
        ],
    )
    body += "<h2>Slot-level evidence</h2>" + table(
        ["Inspection", "Slot", "Expected", "Observed", "Decision", "Reason"],
        [
            [
                r["inspection_id"],
                s["slot_id"],
                s["expected"] or "empty",
                ", ".join(d["component"] for d in s["detections"]) or "empty",
                s["state"],
                s["reason"],
            ]
            for r in results
            for s in r["slots"]
        ],
    )
    report(
        output / "index.html",
        "Assembly Before Cover",
        "Assembly completeness review",
        f"Recipe {recipe['version']} · stage-specific component checks",
        body,
    )
    return result
