# e-Jood item classifier

Recognizes 8 kinds of donated items from a photo: book, bottle, clothing, electronics, food, footwear, furniture and toy.

A model pretrained on ImageNet is fine-tuned in PyTorch on photos from Open Images V7, then exported to ONNX and compiled with NVIDIA TensorRT. The final model gets **95.3% on the test set** and runs **3.7x faster in TensorRT** than in PyTorch on a T4. See [MODEL_CARD.md](MODEL_CARD.md) for results and [DATA_CARD.md](DATA_CARD.md) for the data.

## Run it

**On a GPU:** open `notebooks/colab_run.ipynb` in Google Colab, choose a T4 GPU and run all cells.

**Step by step**, from this folder:

```bash
pip install -r requirements.txt
python src/build_dataset.py                                      # download the photos in the manifest
python src/train.py --arch resnet50 --extra data/extra --name resnet50_more_cans
python src/evaluate.py --model runs/resnet50_more_cans/best.pt   # validation metrics and mistakes
python src/compare.py                                            # best model on validation
python src/export_onnx.py --model runs/resnet50_more_cans/best.pt
python src/predict.py photo.jpg

# NVIDIA GPU only
python src/gpu_deps.py
python src/build_trt.py
python src/benchmark.py --model runs/resnet50_more_cans/best.pt

# once, for the final model (delete results/test_metrics.json first if you are reproducing it)
python src/evaluate.py --model runs/resnet50_more_cans/best.pt --split test
```

`python -m pytest` runs the tests. They need no GPU; the TensorRT build and run are only exercised on one.

## Files

| Path | What it does |
| --- | --- |
| `configs/classes.yaml` | The 8 classes, their Open Images labels and the photo selection rules |
| `src/build_dataset.py` | Chooses, downloads and crops photos; splits them by photographer |
| `src/preprocess.py` | Photo to model input, shared by evaluation and prediction. `demo/classify.js` repeats it for the browser |
| `src/dataset.py`, `src/models.py` | Data loaders, augmentation, pretrained models, checkpoints |
| `src/train.py` | Two-stage fine-tuning |
| `src/evaluate.py`, `src/compare.py` | Per-class metrics, confusion matrix, mistakes, model choice |
| `src/export_onnx.py` | ONNX export in FP32 and FP16, checked against PyTorch |
| `src/build_trt.py`, `src/runners.py`, `src/benchmark.py` | TensorRT engine and speed comparison |
| `src/api.py` | Web service that the PHP donate form calls |
| `results/` | Metrics, charts and the dataset manifest |
