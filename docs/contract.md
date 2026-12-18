# Assembly recipe and observation contract

The JSON recipe defines version and a mapping of variants to slot arrays. Each slot has a unique slot_id, roi in [x,y,width,height] pixel coordinates, component (expected class string or null for required empty), angle (degrees), angle_tolerance and min_confidence. Slots cannot overlap and their rectangles must have positive size. Angles use circular distance.

An observation has inspection_id, part_id, variant, evidence_ref and detections. Each detection has a unique detection_id, component, bbox, confidence (0–1) and angle (degrees or null). A detection is assigned if its whole bounding box is inside a single slot. Crossing boundaries/out-of-recipe detections are reported for review; multiple detections in one slot also require review. The optional uncertain_slots array names slots whose image evidence is ambiguous.

Known high-confidence wrong component, missing required component, unexpected component and orientation outside tolerance produce REJECT. Missing orientation, low-confidence, ambiguous evidence, unknown component and unassigned detection produce REVIEW unless a definite reject is already present. Invalid recipes or unknown variants stop evaluation.

## Local image baseline

The manifest array has inspection_id, part_id, variant, image_path (relative to manifest directory). The templates array has component, angle and image_path relative to its own manifest. For each recipe ROI, compare exact-sized grayscale templates using zero-mean normalized cross-correlation. A low-variance patch counts as empty only when its mean is close to the calibrated empty-background mean; other nearly featureless images are uncertain.

The detector JSON policy specifies min_similarity, min_margin, empty_variance, empty_mean and empty_tolerance. A recognized orientation requires a distinct component/angle match with both score and margin thresholds. Similarity values are heuristic scores, rather than calibrated probabilities. The baseline only searches declared slots and therefore cannot detect stray parts elsewhere in the frame. External detectors supply full-image detections when that matters. Pixel-based checks use fixed capture geometry and do not train a generalized object detector.

Output JSON includes recipe/observation digests and every inspection result. Detection exports also retain image and template hashes. Exit 0 = all pass (demo command always succeeds when execution succeeds), 1 = at least one review or reject, 2 = input/runtime error. The generated scenarios are illustrative; production deployment requires independent representative samples and measured decision timing.
