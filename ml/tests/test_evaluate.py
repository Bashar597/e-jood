import json

import pytest

import compare
import evaluate


def test_metrics_on_a_known_example():
    m = evaluate.compute_metrics([0, 0, 1, 1], [0, 1, 1, 1], ["a", "b"])
    assert m["accuracy"] == 0.75
    assert m["per_class"]["a"] == {"precision": 1.0, "recall": 0.5, "f1": pytest.approx(0.6667, abs=1e-4), "count": 2}
    assert m["confusion_matrix"] == [[1, 1], [0, 2]]


def test_mistakes_are_counted_per_open_images_label():
    label_of = {"a": "Tin can", "b": "Tin can", "c": "Bread"}
    assert evaluate.mistakes_by_label(["a", "b", "c"], [0, 0, 0], [1, 0, 0], label_of) == {
        "Bread": [0, 1], "Tin can": [1, 2]}


def run(tiny_data, checkpoint, out, *extra):
    evaluate.main(["--data", str(tiny_data), "--model", str(checkpoint), "--results", str(out),
                   "--device", "cpu", "--workers", "0", *extra])


def test_validation_writes_metrics_matrix_and_mistakes(tiny_data, checkpoint, tmp_path):
    run(tiny_data, checkpoint, tmp_path, "--split", "val")
    metrics = json.loads((tmp_path / "val_metrics_efficientnet_b0.json").read_text())
    assert metrics["count"] == 12
    assert metrics["mistakes_by_label"] == {}  # the made-up photos are not in the manifest
    assert (tmp_path / "val_confusion_matrix_efficientnet_b0.png").exists()
    assert (tmp_path / "errors_efficientnet_b0.jpg").exists()


def test_test_set_can_only_be_used_once(tiny_data, checkpoint, tmp_path):
    run(tiny_data, checkpoint, tmp_path, "--split", "test")
    assert (tmp_path / "test_metrics.json").exists()
    with pytest.raises(SystemExit, match="already"):
        run(tiny_data, checkpoint, tmp_path, "--split", "test")


def test_compare_ranks_models_by_validation_accuracy(tmp_path):
    for arch, accuracy in (("resnet50", 0.8), ("efficientnet_b0", 0.9)):
        (tmp_path / f"val_metrics_{arch}.json").write_text(json.dumps(
            {"name": arch, "arch": arch, "accuracy": accuracy, "macro_f1": accuracy, "parameters_millions": 1.0}))
    assert compare.main(["--results", str(tmp_path)]) == "efficientnet_b0"
    assert json.loads((tmp_path / "model_comparison.json").read_text())["best"] == "efficientnet_b0"
