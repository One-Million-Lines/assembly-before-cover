# Assembly Before Cover

[![Tests](https://github.com/One-Million-Lines/assembly-before-cover/actions/workflows/ci.yml/badge.svg)](https://github.com/One-Million-Lines/assembly-before-cover/actions)

Industrial vision · recipe-driven assembly verification · MIT · Python 3.10+

Check visible assembly steps before installing an enclosure or cover that conceals components. Compare detected component type, location and orientation with a versioned product recipe.

Product variants may require different parts. The same empty fixture slot can be correct on one variant and a defect on another. The recipe explicitly lists required components and required empty slots.

## Quick start

```bash
python -m assembly_before_cover demo --out output/demo
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

Open `output/demo/index.html` to inspect six generated controller assemblies. Two pass. Four fail for missing, reversed, wrong or unexpected components.

| Correct assembly | Missing clip | Reversed connector |
| --- | --- | --- |
| ![Correct standard variant](docs/standard-ok.png) | ![Missing retaining clip](docs/missing-clip.png) | ![Reversed connector](docs/reversed.png) |

[Example report](docs/example-report.html) · [Recipe and detection contract](docs/contract.md) · [Related projects](docs/portfolio.md)

The demo runs actual grayscale normalized-correlation matching against separate well-defined templates, across fixed image regions. It writes the reference templates, held-out generated images, raw observation JSON and a report.

## Use your own observations

```bash
python -m assembly_before_cover verify --recipe output/demo/recipe.json --observations output/demo/observations.json --out output/verify
```

An external object detector may produce the same observation schema, including component classes, bounding boxes, confidence and orientation. The verification step matches each bounding box to a nonoverlapping slot and applies the selected variant recipe.

For the built-in constrained detector, provide aligned images and template images of equal ROI size. Install `python -m pip install '.[images]'` for common image formats.

```bash
assembly-before-cover detect --manifest output/demo/manifest.json --recipe output/demo/recipe.json --templates output/demo/templates.json --policy output/demo/detector-policy.json --out output/detections.json
assembly-before-cover verify --recipe output/demo/recipe.json --observations output/detections.json --out output/verify
```

```mermaid
flowchart LR
  A[Pre-cover capture] --> B[Component detections]
  R[Variant recipe] --> C[Slot and orientation checks]
  B --> C
  C --> D[Pass, review or reject]
```

The reference matcher assumes controlled image positioning, background, size, lighting and known orientation templates. Low similarity or ambiguous matching is represented as review. Unknown or overlapping detections do not silently pass. Validate image acquisition and camera health, e.g. with [Camera Shift Check](https://github.com/One-Million-Lines/camera-shift-check). The demo is an offline verification example, not a production machine control system.

## Open control-enclosure image set

| Correct standard | Missing relay | Reversed connector | Fused variant |
| --- | --- | --- | --- |
| ![Correct standard](examples/synthetic_images/correct-standard.png) | ![Missing relay](examples/synthetic_images/missing-relay.png) | ![Reversed connector](examples/synthetic_images/reversed-connector.png) | ![Fused variant](examples/synthetic_images/correct-fused.png) |

Six controller enclosure captures and six component orientation templates provide fixed image regions with known recipes. The test matches actual PNGs, checking correct variant occupancy, missing and extra parts, incorrect component classes and a 180-degree connector reversal. This is controlled-geometry template matching.

All images are deterministic, procedurally generated test fixtures with explicit expected results. They do not represent photographs of customer equipment. The images, manifest and generation script are committed to the repository.

```bash
python -m pip install -r requirements-test.txt
python -m assembly_before_cover detect --manifest examples/synthetic_images/manifest.json --recipe examples/synthetic_images/recipe.json --templates examples/synthetic_images/templates.json --policy examples/synthetic_images/policy.json --out output/enclosure-observations.json
python -m assembly_before_cover verify --recipe examples/synthetic_images/recipe.json --observations output/enclosure-observations.json --out output/enclosure-report
python -m unittest discover -s tests -v
```

The source generator can be run with `python -m examples.generate_synthetic_images` from the repository root. Existing committed fixtures can be tested without regenerating them. See the manifest under `examples/synthetic_images/` for sample-level context and expected results.

## License

MIT. The assembly images and templates are procedurally generated. See [LICENSE](LICENSE).
