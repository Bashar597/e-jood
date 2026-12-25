import numpy as np
import pytest
from PIL import Image

CLASSES = ["blue", "green", "red"]


@pytest.fixture(scope="session")
def tiny_data(tmp_path_factory):
    """A dataset of plainly colored pictures, laid out like ml/data."""
    root = tmp_path_factory.mktemp("data")
    rng = np.random.default_rng(0)
    for split, count in (("train", 8), ("val", 4), ("test", 4)):
        for channel, name in ((2, "blue"), (1, "green"), (0, "red")):
            folder = root / split / name
            folder.mkdir(parents=True)
            for n in range(count):
                pixels = rng.integers(0, 60, (80, 100, 3), dtype=np.uint8)
                pixels[..., channel] += 180
                Image.fromarray(pixels).save(folder / f"{n}.jpg")
    return root


@pytest.fixture(scope="session")
def checkpoint(tmp_path_factory):
    """An untrained but valid checkpoint."""
    import torch
    from models import build_model, save_checkpoint
    torch.manual_seed(0)
    path = tmp_path_factory.mktemp("run") / "best.pt"
    model = build_model("efficientnet_b0", len(CLASSES), pretrained=False)
    save_checkpoint(path, model, "efficientnet_b0", CLASSES, val_accuracy=0.5)
    return path
