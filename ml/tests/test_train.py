import json

import torch

import train
from models import build_model, load_checkpoint, set_backbone_trainable


def test_new_head_has_one_output_per_class():
    for arch in ("resnet50", "efficientnet_b0"):
        model = build_model(arch, 8, pretrained=False).eval()
        assert model(torch.zeros(1, 3, 224, 224)).shape == (1, 8)


def test_frozen_stage_changes_only_the_head(tiny_data):
    model = build_model("efficientnet_b0", 3, pretrained=False)
    before = {k: v.clone() for k, v in model.state_dict().items()}
    set_backbone_trainable(model, False)
    loader = train.make_loader(tiny_data / "train", training=True, batch_size=8, workers=0)
    train.train_epoch(model, loader, train.make_optimizer(model, 1e-3), "cpu", frozen=True)
    changed = {k for k, v in model.state_dict().items() if not torch.equal(v, before[k])}
    assert changed == {"classifier.1.weight", "classifier.1.bias"}


def test_training_saves_the_best_epoch_and_a_log(tiny_data, tmp_path):
    train.main(["--data", str(tiny_data), "--arch", "efficientnet_b0", "--no-pretrained", "--head-epochs", "1",
                "--finetune-epochs", "1", "--batch-size", "8", "--workers", "0", "--device", "cpu",
                "--runs", str(tmp_path / "runs"), "--results", str(tmp_path / "results")])
    log = json.loads((tmp_path / "results" / "train_log_efficientnet_b0.json").read_text())
    assert [e["stage"] for e in log["epochs"]] == ["head", "finetune"]
    model, meta = load_checkpoint(tmp_path / "runs" / "efficientnet_b0" / "best.pt")
    assert meta["classes"] == ["blue", "green", "red"]
    assert meta["val_accuracy"] == max(e["val_accuracy"] for e in log["epochs"])


def test_extra_photos_join_training_with_the_right_labels(tiny_data, tmp_path):
    import shutil
    shutil.copytree(tiny_data / "val" / "red", tmp_path / "extra" / "red")
    loader = train.make_loader(tiny_data / "train", training=True, batch_size=100, workers=0, extra=tmp_path / "extra")
    _, labels = next(iter(loader))
    assert labels.bincount().tolist() == [8, 8, 12]


def test_a_named_run_does_not_overwrite_the_plain_one(tiny_data, tmp_path):
    train.main(["--data", str(tiny_data), "--arch", "efficientnet_b0", "--name", "second", "--no-pretrained",
                "--head-epochs", "1", "--finetune-epochs", "0", "--workers", "0", "--device", "cpu",
                "--runs", str(tmp_path), "--results", str(tmp_path)])
    assert load_checkpoint(tmp_path / "second" / "best.pt")[1]["name"] == "second"
    assert (tmp_path / "train_log_second.json").exists()
