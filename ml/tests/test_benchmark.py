import time

import pandas as pd
import pytest
import torch

import benchmark
import gpu_deps
from runners import onnx_runner, pytorch_runner


def test_summary_of_known_times():
    s = benchmark.summarize([10.0] * 98 + [100.0] * 2, batch=4)
    assert s["p50_ms"] == 10 and s["p95_ms"] == 10
    assert s["images_per_second"] == pytest.approx(4 * 100 / 1.18, rel=1e-3)


def test_timer_measures_real_work_and_skips_warmup():
    calls = []

    def slow(_):
        calls.append(1)
        time.sleep(0.05 if len(calls) <= 2 else 0.005)

    times = benchmark.time_runner(slow, torch.zeros(1), warmup=2, repeats=5)
    assert len(times) == 5 and len(calls) == 7
    assert all(4 < t < 40 for t in times)


def test_every_runner_gives_the_same_answer(checkpoint, tiny_data, tmp_path):
    import export_onnx
    export_onnx.main(["--model", str(checkpoint), "--data", str(tiny_data), "--out", str(tmp_path),
                      "--results", str(tmp_path)])
    x = torch.randn(2, 3, 224, 224)
    expected = pytorch_runner(checkpoint, "cpu")(x)
    actual = onnx_runner(tmp_path / "classifier.onnx", "cpu", 3)(x)
    assert torch.allclose(expected, actual, atol=1e-3)


def test_engine_accuracy_counts_every_photo(tiny_data):
    perfect = lambda x: torch.stack([x[:, 2].mean((1, 2)), x[:, 1].mean((1, 2)), x[:, 0].mean((1, 2))], 1)
    assert benchmark.engine_accuracy(perfect, tiny_data / "val", "cpu", batch_size=5, workers=0) == 1.0


def test_speedup_is_relative_to_pytorch_fp32():
    table = pd.DataFrame([
        {"engine": "PyTorch FP32", "batch": 1, "p50_ms": 8.0},
        {"engine": "TensorRT FP16", "batch": 1, "p50_ms": 2.0},
    ])
    assert benchmark.add_speedup(table).speedup.tolist() == [1.0, 4.0]


@pytest.mark.parametrize("cuda, ort", [("12.8", "onnxruntime-gpu==1.26.*"), ("13.0", "onnxruntime-gpu>=1.27")])
def test_gpu_packages_follow_the_installed_cuda(cuda, ort):
    assert ort in gpu_deps.packages(cuda)
