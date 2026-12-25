"""Collect the files for the Hugging Face Space into demo/space/ (not committed).

The demo is a static page that runs the model in the visitor's browser. To halve the
download, the weights are stored as 16-bit numbers and turned back into 32-bit when
the model loads.

  python demo/build_space.py --model ml/runs/export/classifier.onnx
  python -m http.server --directory demo/space
"""
import argparse
import csv
import io
import json
import shutil
import urllib.request
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper
from PIL import Image

HERE = Path(__file__).resolve().parent
MANIFEST = HERE.parent / "ml" / "results" / "dataset_manifest.csv"
IMAGE_URL = "https://open-images-dataset.s3.amazonaws.com/train/{}.jpg"
# Validation photos: never trained on, and not part of the final test
EXAMPLES = {"sandals": "224feeee3d446597", "camera": "063372eeac05f123", "cabinet": "2fee5c03b082cbf9"}
CARD = """---
title: e-Jood Item Classifier
emoji: 📦
colorFrom: blue
colorTo: indigo
sdk: static
pinned: false
short_description: Sorts a photo of a donated item into 8 categories
---

Sorts a photo of a donated item into one of 8 categories. The model runs in the browser.
Code, results and limits: https://github.com/Bashar597/e-jood
"""


def store_as_16_bit(model):
    """Keep the large weights as FP16, each followed by a cast back to FP32."""
    graph = model.graph
    casts = []
    for weight in graph.initializer:
        if weight.data_type != TensorProto.FLOAT or np.prod(weight.dims) < 1024:
            continue
        name = weight.name
        half = numpy_helper.from_array(numpy_helper.to_array(weight).astype(np.float16), name + "_16bit")
        weight.CopyFrom(half)
        casts.append(helper.make_node("Cast", [half.name], [name], to=TensorProto.FLOAT))
    nodes = casts + list(graph.node)
    del graph.node[:]
    graph.node.extend(nodes)
    onnx.checker.check_model(model)
    return model


def add_examples(space):
    with open(MANIFEST, newline="") as file:
        rows = {row["ImageID"]: row for row in csv.DictReader(file)}
    examples = []
    for name, image_id in EXAMPLES.items():
        with urllib.request.urlopen(IMAGE_URL.format(image_id)) as response:
            photo = Image.open(io.BytesIO(response.read())).convert("RGB")
        photo.thumbnail((640, 640))
        photo.save(space / f"{name}.jpg", quality=88)
        row = rows[image_id]
        examples.append({"file": f"{name}.jpg", "name": name, "source": row["OriginalLandingURL"],
                         "author": row["Author"].rstrip("/").split("/")[-1]})
    return examples


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", type=Path, required=True)
    args = parser.parse_args()
    space = HERE / "space"
    space.mkdir(exist_ok=True)
    for file in ("index.html", "classify.js"):
        shutil.copy(HERE / file, space)
    model = onnx.load(args.model)
    classes = next(prop.value for prop in model.metadata_props if prop.key == "classes").split(",")
    onnx.save(store_as_16_bit(model), space / "classifier.onnx")
    info = {"classes": classes, "model_bytes": (space / "classifier.onnx").stat().st_size,
            "examples": add_examples(space)}
    (space / "info.json").write_text(json.dumps(info, indent=2))
    (space / "README.md").write_text(CARD, encoding="utf-8")
    print(f"Space files are in {space}")


if __name__ == "__main__":
    main()
