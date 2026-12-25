"""Measure a trained model, class by class.

  python src/evaluate.py --model runs/resnet50/best.pt --split val

Use validation as often as you like. The test split is for the final model only, so
this script refuses to run it a second time.
"""
import argparse
import json
from pathlib import Path

import matplotlib
import pandas as pd
import torch
from PIL import Image, ImageDraw
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, confusion_matrix

from dataset import make_loader
from models import load_checkpoint

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def compute_metrics(labels, predictions, classes):
    ids = list(range(len(classes)))
    report = classification_report(labels, predictions, labels=ids, target_names=classes,
                                   output_dict=True, zero_division=0)
    per_class = {c: {"precision": round(report[c]["precision"], 4), "recall": round(report[c]["recall"], 4),
                     "f1": round(report[c]["f1-score"], 4), "count": int(report[c]["support"])} for c in classes}
    hits = sum(int(a == b) for a, b in zip(labels, predictions))
    return {"accuracy": round(hits / len(labels), 4), "macro_f1": round(report["macro avg"]["f1-score"], 4),
            "count": len(labels), "per_class": per_class,
            "confusion_matrix": confusion_matrix(labels, predictions, labels=ids).tolist()}


def mistakes_by_label(photo_ids, labels, predictions, label_of):
    """Mistakes and photo count per Open Images label, for example {"Tin can": [3, 11]}."""
    counts = {}
    for photo, a, b in zip(photo_ids, labels, predictions):
        if photo in label_of:
            entry = counts.setdefault(label_of[photo], [0, 0])
            entry[0] += int(a != b)
            entry[1] += 1
    return dict(sorted(counts.items()))


@torch.inference_mode()
def predict(model, loader, device):
    outputs = [model(images.to(device)).softmax(1).cpu() for images, _ in loader]
    confidence, predictions = torch.cat(outputs).max(1)
    return predictions.tolist(), confidence.tolist()


def save_confusion_matrix(metrics, classes, title, path):
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    matrix = torch.tensor(metrics["confusion_matrix"]).numpy()
    ConfusionMatrixDisplay(matrix, display_labels=classes).plot(ax=ax, cmap="Blues", colorbar=False,
                                                                xticks_rotation=45)
    ax.set_title(title)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def save_mistakes(samples, labels, predictions, confidence, classes, path, limit=20):
    """Picture of the most confident mistakes, for reading patterns by eye."""
    wrong = [i for i, (a, b) in enumerate(zip(labels, predictions)) if a != b]
    wrong = sorted(wrong, key=lambda i: -confidence[i])[:limit]
    if not wrong:
        return
    tile, columns = 220, 5
    rows = -(-len(wrong) // columns)
    sheet = Image.new("RGB", (columns * tile, rows * (tile + 34)), "white")
    draw = ImageDraw.Draw(sheet)
    for n, i in enumerate(wrong):
        x, y = n % columns * tile, n // columns * (tile + 34)
        photo = Image.open(samples[i][0]).convert("RGB")
        photo.thumbnail((tile - 6, tile - 6))
        sheet.paste(photo, (x, y + 34))
        draw.text((x + 2, y + 2), f"true: {classes[labels[i]]}", fill="green")
        draw.text((x + 2, y + 16), f"said: {classes[predictions[i]]} ({confidence[i]:.0%})", fill="red")
    sheet.save(path, quality=88)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", type=Path, required=True, help="a best.pt checkpoint")
    parser.add_argument("--split", choices=["val", "test"], default="val")
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args(argv)

    test_file = args.results / "test_metrics.json"
    if args.split == "test" and test_file.exists():
        raise SystemExit(f"The test set was already used: see {test_file}. Choosing a model after seeing test "
                         "results would make the number dishonest.")

    model, meta = load_checkpoint(args.model, args.device)
    loader = make_loader(args.data / args.split, False, args.batch_size, args.workers)
    classes = meta["classes"]
    if loader.dataset.classes != classes:
        raise SystemExit(f"Model classes {classes} do not match the data folders {loader.dataset.classes}")
    labels = loader.dataset.targets
    predictions, confidence = predict(model, loader, args.device)

    metrics = {"name": meta["name"], "arch": meta["arch"], "split": args.split,
               "parameters_millions": round(sum(p.numel() for p in model.parameters()) / 1e6, 1),
               **compute_metrics(labels, predictions, classes)}
    manifest = pd.read_csv(ROOT / "results" / "dataset_manifest.csv").set_index("ImageID").Label
    photo_ids = [Path(path).stem for path, _ in loader.dataset.samples]
    metrics["mistakes_by_label"] = mistakes_by_label(photo_ids, labels, predictions, manifest.to_dict())
    args.results.mkdir(parents=True, exist_ok=True)
    final = args.split == "test"
    metrics_file = test_file if final else args.results / f"val_metrics_{meta['name']}.json"
    metrics_file.write_text(json.dumps(metrics, indent=2) + "\n")
    chart = "confusion_matrix.png" if final else f"val_confusion_matrix_{meta['name']}.png"
    save_confusion_matrix(metrics, classes, f"{meta['name']}, {args.split} set, {metrics['accuracy']:.1%} accuracy",
                          args.results / chart)
    if not final:
        save_mistakes(loader.dataset.samples, labels, predictions, confidence, classes,
                      args.results / f"errors_{meta['name']}.jpg")

    print(f"{meta['name']} on {args.split}: accuracy {metrics['accuracy']:.2%}, {metrics['count']} photos")
    for name, m in metrics["per_class"].items():
        print(f"  {name:12} precision {m['precision']:.2f}  recall {m['recall']:.2f}")


if __name__ == "__main__":
    main()
