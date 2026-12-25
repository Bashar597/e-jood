"""Pretrained models with a new last layer for our classes, plus checkpoint files."""
from pathlib import Path

import torch
from torch import nn
from torchvision import models as tv

ARCHS = {
    "resnet50": (tv.resnet50, tv.ResNet50_Weights.IMAGENET1K_V2),
    "efficientnet_b0": (tv.efficientnet_b0, tv.EfficientNet_B0_Weights.IMAGENET1K_V1),
}


def head_of(model):
    return model.fc if hasattr(model, "fc") else model.classifier


def build_model(arch, num_classes, pretrained=True):
    make, weights = ARCHS[arch]
    model = make(weights=weights if pretrained else None)
    if arch == "resnet50":
        model.fc = nn.Linear(model.fc.in_features, num_classes)
    else:
        model.classifier[1] = nn.Linear(model.classifier[1].in_features, num_classes)
    return model


def set_backbone_trainable(model, trainable):
    """Freeze or unfreeze everything except the new last layer."""
    for p in model.parameters():
        p.requires_grad = trainable
    for p in head_of(model).parameters():
        p.requires_grad = True


def save_checkpoint(path, model, arch, classes, val_accuracy, name=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"arch": arch, "name": name or arch, "classes": list(classes), "val_accuracy": val_accuracy,
                "state_dict": model.state_dict()}, path)


def load_checkpoint(path, device="cpu"):
    """Returns the model in eval mode and its details (arch, name, classes, val_accuracy)."""
    saved = torch.load(path, map_location=device, weights_only=True)
    model = build_model(saved["arch"], len(saved["classes"]), pretrained=False)
    model.load_state_dict(saved.pop("state_dict"))
    saved.setdefault("name", saved["arch"])
    return model.to(device).eval(), saved
