import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

import api
import export_onnx


@pytest.fixture(scope="module")
def client(checkpoint, tiny_data, tmp_path_factory):
    out = tmp_path_factory.mktemp("api")
    export_onnx.main(["--model", str(checkpoint), "--data", str(tiny_data), "--out", str(out), "--results", str(out)])
    return TestClient(api.create_app(out / "classifier.onnx"))


def picture(size=(300, 200)):
    buffer = io.BytesIO()
    Image.new("RGB", size, "red").save(buffer, "JPEG")
    return buffer.getvalue()


def test_predict_returns_the_best_classes(client):
    reply = client.post("/predict", files={"photo": ("a.jpg", picture(), "image/jpeg")})
    assert reply.status_code == 200
    top = reply.json()["predictions"]
    assert len(top) == 3
    assert set(top[0]) == {"category", "probability"}
    assert top[0]["probability"] >= top[1]["probability"]


def test_rejects_a_file_that_is_not_a_photo(client):
    reply = client.post("/predict", files={"photo": ("a.jpg", b"<?php echo 1;", "image/jpeg")})
    assert reply.status_code == 400


def test_rejects_a_file_that_is_too_large(client, monkeypatch):
    monkeypatch.setattr(api, "MAX_BYTES", 100)
    reply = client.post("/predict", files={"photo": ("a.jpg", picture(), "image/jpeg")})
    assert reply.status_code == 413
