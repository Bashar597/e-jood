"""Time the same model in PyTorch, ONNX Runtime and TensorRT. Needs an NVIDIA GPU.

For each engine and batch size: 20 warm-up runs, then 200 timed runs.

  python src/benchmark.py --model runs/resnet50/best.pt
"""
import argparse
import json
import platform
import subprocess
import time
from importlib.metadata import version
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import torch

from dataset import make_loader
from models import load_checkpoint
from runners import onnx_runner, pytorch_runner, tensorrt_runner

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "PyTorch FP32"


def wait_for_gpu():
    """GPU work runs in the background; without this the timer would stop too early."""
    if torch.cuda.is_available():
        torch.cuda.synchronize()


def time_runner(run, images, warmup=20, repeats=200):
    for _ in range(warmup):
        run(images)
    wait_for_gpu()
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        run(images)
        wait_for_gpu()
        times.append((time.perf_counter() - start) * 1000)
    return times


def summarize(times_ms, batch):
    return {"p50_ms": round(float(np.percentile(times_ms, 50)), 3),
            "p95_ms": round(float(np.percentile(times_ms, 95)), 3),
            "images_per_second": round(batch * len(times_ms) * 1000 / sum(times_ms), 1)}


def add_speedup(table):
    base = table[table.engine == BASELINE].set_index("batch").p50_ms
    return table.assign(speedup=(table.batch.map(base) / table.p50_ms).round(2))


def engine_accuracy(run, folder, device, batch_size=32, workers=2):
    hits = [(run(x.to(device)).argmax(1).cpu() == y) for x, y in make_loader(folder, False, batch_size, workers)]
    return round(torch.cat(hits).float().mean().item(), 4)


def save_chart(table, title, path):
    batches = sorted(table.batch.unique())
    engines = list(dict.fromkeys(table.engine))[::-1]
    fig, axes = plt.subplots(1, len(batches), figsize=(11, 2.9), sharey=True)
    for ax, batch in zip(np.atleast_1d(axes), batches):
        speeds = table[table.batch == batch].set_index("engine").images_per_second.reindex(engines)
        colors = ["#2a78d6" if e.startswith("TensorRT") else "#b9b8b3" for e in engines]
        ax.barh(engines, speeds, height=0.55, color=colors)
        for row, speed in enumerate(speeds):
            ax.text(speed + speeds.max() * 0.02, row, f"{speed:,.0f}", va="center", fontsize=9, color="#333333")
        ax.set_xlim(0, speeds.max() * 1.22)
        ax.set_title(f"Batch of {batch}", fontsize=10, loc="left", color="#333333")
        ax.set_xticks([])
        ax.tick_params(length=0, labelcolor="#333333")
        ax.spines[["top", "right", "bottom"]].set_visible(False)
        ax.spines["left"].set_color("#cccccc")
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, color="#111111")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def environment():
    query = ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"]
    gpu, driver = subprocess.check_output(query, text=True).splitlines()[0].split(", ")
    return {"gpu": gpu, "driver": driver, "cuda": torch.version.cuda, "python": platform.python_version(),
            "torch": torch.__version__, "onnxruntime-gpu": version("onnxruntime-gpu"),
            "tensorrt": version("tensorrt-cu12")}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--export", type=Path, default=ROOT / "runs" / "export")
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--split", choices=["val", "test"], default="val", help="photos for the accuracy check")
    parser.add_argument("--accuracy-only", action="store_true")
    parser.add_argument("--batches", type=int, nargs="+", default=[1, 8, 32])
    args = parser.parse_args()
    if not torch.cuda.is_available():
        raise SystemExit("The benchmark needs an NVIDIA GPU.")
    if args.split == "test" and not (args.results / "test_metrics.json").exists():
        raise SystemExit("Run evaluate.py --split test first, once the final model is chosen.")

    meta = load_checkpoint(args.model)[1]
    count = len(meta["classes"])
    runners = {
        BASELINE: pytorch_runner(args.model, "cuda"),
        "PyTorch FP16": pytorch_runner(args.model, "cuda", half=True),
        "ONNX Runtime CUDA": onnx_runner(args.export / "classifier.onnx", "cuda", count),
        "TensorRT FP16": tensorrt_runner(args.export / "classifier_fp16.engine", count),
    }

    accuracy = {name: engine_accuracy(run, args.data / args.split, "cuda") for name, run in runners.items()}
    report = {"name": meta["name"], "arch": meta["arch"], "split": args.split, "accuracy": accuracy}
    (args.results / f"engine_accuracy_{args.split}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if args.accuracy_only:
        return

    env = {"arch": meta["arch"], **environment()}
    rows = []
    for batch in args.batches:
        images = torch.randn(batch, 3, 224, 224, device="cuda")
        for name, run in runners.items():
            rows.append({"engine": name, "batch": batch, **summarize(time_runner(run, images), batch)})
            print(rows[-1], flush=True)
    table = add_speedup(pd.DataFrame(rows))
    table.to_csv(args.results / "bench.csv", index=False)
    (args.results / "bench_environment.json").write_text(json.dumps(env, indent=2) + "\n")
    save_chart(table, f"{meta['arch']} on {env['gpu']}: images per second, higher is better",
               args.results / "bench.png")
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
