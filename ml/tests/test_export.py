import numpy as np
import onnx
import onnxruntime as ort
import pytest

import export_onnx


@pytest.fixture(scope="module")
def exported(checkpoint, tiny_data, tmp_path_factory):
    out = tmp_path_factory.mktemp("export")
    report = export_onnx.main(["--model", str(checkpoint), "--data", str(tiny_data), "--out", str(out),
                               "--results", str(out)])
    return out, report


def test_onnx_matches_pytorch(exported):
    _, report = exported
    assert report["fp32_max_difference"] < 1e-3
    assert report["fp16_max_difference"] < 5e-2


def test_onnx_accepts_any_batch_size_and_carries_class_names(exported):
    out, _ = exported
    session = ort.InferenceSession(out / "classifier.onnx", providers=["CPUExecutionProvider"])
    for batch in (1, 5):
        assert session.run(None, {"images": np.zeros((batch, 3, 224, 224), np.float32)})[0].shape == (batch, 3)
    assert session.get_modelmeta().custom_metadata_map["classes"] == "blue,green,red"


def test_fp16_model_really_stores_16_bit_weights_behind_a_32_bit_interface(exported):
    out, _ = exported
    model = onnx.load(out / "classifier_fp16.onnx")
    big = [t for t in model.graph.initializer if np.prod(t.dims) > 1000]
    assert big and all(t.data_type == onnx.TensorProto.FLOAT16 for t in big)
    ends = [model.graph.input[0], model.graph.output[0]]
    assert all(v.type.tensor_type.elem_type == onnx.TensorProto.FLOAT for v in ends)
    assert not (out / "classifier_fp16.onnx.data").exists()


def test_predict_returns_ranked_classes(exported, tiny_data):
    from predict import Classifier
    top = Classifier(exported[0] / "classifier.onnx").top(tiny_data / "val" / "red" / "0.jpg", 3)
    assert {name for name, _ in top} == {"blue", "green", "red"}
    scores = [s for _, s in top]
    assert scores == sorted(scores, reverse=True) and sum(scores) == pytest.approx(1, abs=1e-5)
