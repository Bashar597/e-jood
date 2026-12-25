import numpy as np
from PIL import Image
from torchvision import transforms as T

from preprocess import MEAN, STD, preprocess


def test_matches_the_standard_imagenet_transform():
    rng = np.random.default_rng(0)
    image = Image.fromarray(rng.integers(0, 255, (300, 471, 3), dtype=np.uint8))
    expected = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(), T.Normalize(MEAN, STD)])(image)
    np.testing.assert_allclose(preprocess(image), expected.numpy(), atol=1e-5)


def test_accepts_transparent_and_gray_pictures():
    for mode in ("RGBA", "L", "P"):
        out = preprocess(Image.new(mode, (50, 90)))
        assert out.shape == (3, 224, 224) and out.dtype == np.float32


def test_applies_phone_rotation():
    image = Image.new("RGB", (300, 300), "black")
    image.paste("white", (0, 0, 300, 150))
    exif = Image.Exif()
    exif[0x0112] = 6  # stored sideways, shown turned 90 degrees clockwise
    import io
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", exif=exif)
    out = preprocess(Image.open(buffer))
    assert out[0, 112, 200] > out[0, 112, 20]
