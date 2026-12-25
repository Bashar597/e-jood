"""Export a checkpoint to ONNX and check it gives the same answers as PyTorch.

Writes two files with the same 32-bit input and output:
  classifier.onnx       32-bit weights, for ONNX Runtime and the demo
  classifier_fp16.onnx  16-bit weights, the input for the TensorRT build

TensorRT 11 no longer converts a model to FP16 by itself (the old --fp16 switch is
gone); it follows the number types stored in the ONNX file.

  python src/export_onnx.py --model runs/resnet50/best.pt
"""
import argparse
import copy
import json
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
import torch
from torch import nn

from dataset import make_loader
from models import load_checkpoint

ROOT = Path(__file__).resolve().parents[1]


class HalfPrecision(nn.Module):
    """Runs a model in FP16 while callers keep passing and getting 32-bit numbers."""

    def __init__(self, model):
        super().__init__()
        self.model = copy.deepcopy(model).half()

    def forward(self, images):
        return self.model(images.half()).float()


def export(model, path, classes):
    batch = torch.export.Dim("batch", min=1, max=1024)
    torch.onnx.export(model, (torch.zeros(2, 3, 224, 224),), path, dynamo=True, external_data=False,
                      input_names=["images"], output_names=["logits"], dynamic_shapes=({0: batch},),
                      opset_version=18, verbose=False)
    exported = onnx.load(path)
    onnx.helper.set_model_props(exported, {"classes": ",".join(classes)})
    onnx.checker.check_model(exported)
    onnx.save(exported, path)


def onnx_logits(path, images):
    session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    return session.run(None, {"images": images.numpy()})[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--out", type=Path, default=ROOT / "runs" / "export")
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--images", type=int, default=32, help="validation photos used for the check")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    args.results.mkdir(parents=True, exist_ok=True)

    model, meta = load_checkpoint(args.model)
    data = make_loader(args.data / "val", False).dataset
    picks = np.linspace(0, len(data) - 1, min(args.images, len(data))).astype(int)
    images = torch.stack([data[i][0] for i in picks])
    with torch.inference_mode():
        expected = model(images).numpy()

    report = {"arch": meta["arch"], "photos_checked": len(images)}
    for name, module, file in (("fp32", model, "classifier.onnx"),
                               ("fp16", HalfPrecision(model).eval(), "classifier_fp16.onnx")):
        export(module, args.out / file, meta["classes"])
        actual = onnx_logits(args.out / file, images)
        report[f"{name}_max_difference"] = float(np.abs(actual - expected).max())
        report[f"{name}_same_prediction"] = float((actual.argmax(1) == expected.argmax(1)).mean())
    (args.results / "onnx_check.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if report["fp32_max_difference"] > 1e-3:
        raise SystemExit("The ONNX model does not match PyTorch closely enough.")
    return report


if __name__ == "__main__":
    main()
