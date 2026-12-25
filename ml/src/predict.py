"""Classify one photo with the ONNX model. Needs only onnxruntime, NumPy and Pillow.

  python src/predict.py photo.jpg
"""
import argparse
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image

from preprocess import preprocess

ROOT = Path(__file__).resolve().parents[1]


class Classifier:
    def __init__(self, model_path):
        self.session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        self.classes = self.session.get_modelmeta().custom_metadata_map["classes"].split(",")

    def top(self, image, count=3):
        """The most likely classes, best first, as (name, probability) pairs."""
        if not isinstance(image, Image.Image):
            image = Image.open(image)
        logits = self.session.run(None, {"images": preprocess(image)[None]})[0][0]
        scores = np.exp(logits - logits.max())
        scores /= scores.sum()
        return [(self.classes[i], float(scores[i])) for i in scores.argsort()[::-1][:count]]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("photo", type=Path)
    parser.add_argument("--model", type=Path, default=ROOT / "runs" / "export" / "classifier.onnx")
    args = parser.parse_args()
    for name, score in Classifier(args.model).top(args.photo):
        print(f"{name:12} {score:.1%}")


if __name__ == "__main__":
    main()
