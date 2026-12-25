"""Compare trained models on validation and name the best one. Never looks at test.

  python src/compare.py
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    args = parser.parse_args(argv)

    models = [json.loads(p.read_text()) for p in args.results.glob("val_metrics_*.json")]
    if not models:
        raise SystemExit("No validation results yet. Run evaluate.py --split val first.")
    # On equal accuracy, prefer the smaller model.
    models.sort(key=lambda m: (-m["accuracy"], m["parameters_millions"]))
    rows = [{k: m[k] for k in ("name", "arch", "accuracy", "macro_f1", "parameters_millions")} for m in models]
    best = rows[0]["name"]
    (args.results / "model_comparison.json").write_text(json.dumps({"best": best, "validation": rows}, indent=2) + "\n")
    for r in rows:
        print(f"{r['name']:20} accuracy {r['accuracy']:.2%}  macro F1 {r['macro_f1']:.3f}  {r['parameters_millions']}M")
    print(f"best on validation: {best}")
    return best


if __name__ == "__main__":
    main()
