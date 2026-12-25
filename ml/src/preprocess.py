"""Turn a photo into model input. Shared by evaluation, prediction and the web app.

Uses only NumPy and Pillow, so those do not need PyTorch. demo/classify.js repeats these
steps in JavaScript: change both together.
"""
import numpy as np
from PIL import Image, ImageOps

MEAN = (0.485, 0.456, 0.406)  # ImageNet statistics, which the pretrained models expect
STD = (0.229, 0.224, 0.225)
RESIZE = 256
SIZE = 224


def preprocess(image):
    """Resize the short side to 256, take the center 224x224, normalize. Returns CHW float32."""
    image = ImageOps.exif_transpose(image).convert("RGB")
    width, height = image.size
    short = min(width, height)
    width, height = int(RESIZE * width / short), int(RESIZE * height / short)
    image = image.resize((width, height), Image.Resampling.BILINEAR)
    left, top = round((width - SIZE) / 2), round((height - SIZE) / 2)
    image = image.crop((left, top, left + SIZE, top + SIZE))
    pixels = np.asarray(image, dtype=np.float32) / 255
    pixels = (pixels - np.array(MEAN, np.float32)) / np.array(STD, np.float32)
    return pixels.transpose(2, 0, 1)
