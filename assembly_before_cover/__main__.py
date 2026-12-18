import argparse
import sys
from pathlib import Path

from .demo import demo
from .detect import detect_manifest
from .verify import evaluate


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify components before closing an assembly."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("verify")
    run.add_argument("--recipe", type=Path, required=True)
    run.add_argument("--observations", type=Path, required=True)
    run.add_argument("--out", type=Path, required=True)
    detector = sub.add_parser("detect")
    detector.add_argument("--manifest", type=Path, required=True)
    detector.add_argument("--recipe", type=Path, required=True)
    detector.add_argument("--templates", type=Path, required=True)
    detector.add_argument("--policy", type=Path, required=True)
    detector.add_argument("--out", type=Path, required=True)
    example = sub.add_parser("demo")
    example.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "demo":
            print(demo(args.out)["counts"])
            return 0
        if args.command == "detect":
            detect_manifest(
                args.manifest, args.recipe, args.templates, args.policy, args.out
            )
            print(f"Observation export: {args.out}")
            return 0
        result = evaluate(args.recipe, args.observations, args.out)
        print(result["counts"])
        return 1 if result["counts"]["REJECT"] or result["counts"]["REVIEW"] else 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"assembly-before-cover: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
