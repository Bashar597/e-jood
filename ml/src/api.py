"""Small web service around the classifier, used by the e-Jood donate form.

  uvicorn api:app --app-dir src --host 127.0.0.1 --port 8000

POST a photo to /predict in a field named "photo". Set EJOOD_MODEL to use another
model file.
"""
import io
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from PIL import Image

from predict import Classifier

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 10 * 1024 * 1024


def create_app(model_path):
    app = FastAPI(title="e-Jood item classifier")
    classifier = Classifier(model_path)

    @app.post("/predict")
    def predict(photo: UploadFile):
        content = photo.file.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise HTTPException(413, "The photo is larger than 10 MB.")
        try:
            top = classifier.top(Image.open(io.BytesIO(content)))
        except (OSError, Image.DecompressionBombError):
            raise HTTPException(400, "This file is not a photo we can read.") from None
        return {"predictions": [{"category": name, "probability": round(score, 4)} for name, score in top]}

    return app


def __getattr__(name):
    # Load the model when a server asks for "app", not when tests import this file.
    if name == "app":
        return create_app(os.environ.get("EJOOD_MODEL", ROOT / "runs" / "export" / "classifier.onnx"))
    raise AttributeError(name)
