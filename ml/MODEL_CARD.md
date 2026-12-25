# Model card: donated-item classifier

ResNet-50 pretrained on ImageNet, fine-tuned to sort a photo of one item into 8 categories: book, bottle, clothing, electronics, food, footwear, furniture or toy.

**95.3% accuracy on 600 test photos** (572 correct), measured once, after the model was chosen. With this many photos, the 95% confidence interval is 93.3% to 96.8%.

## Test results by category

| Category | Precision | Recall |
| --- | --- | --- |
| book | 0.97 | 0.96 |
| bottle | 0.99 | 0.97 |
| clothing | 0.96 | 0.95 |
| electronics | 0.94 | 0.96 |
| food | 0.95 | 0.96 |
| footwear | 0.93 | 0.91 |
| furniture | 0.95 | 0.97 |
| toy | 0.95 | 0.95 |

Each category has 75 test photos. Footwear is the weakest: 7 of its 75 photos went to five other categories, so there is no single confusion behind it.

![Confusion matrix on the test set](results/confusion_matrix.png)

## Training

| Setting | Value |
| --- | --- |
| Photos | 2,800, plus 150 extra photos of cans |
| Stage 1 | New last layer only, 3 epochs, learning rate 0.001 |
| Stage 2 | All layers, 10 epochs, learning rate 0.0001 falling to 0 (cosine) |
| Optimizer | AdamW, weight decay 0.01, batch size 64 |
| Augmentation | Random crop to 224x224, horizontal flip, color changes |
| Checkpoint | The epoch with the best validation accuracy (epoch 4) |
| Hardware | Tesla T4 in Google Colab, about 25 seconds per epoch |

## How the model was chosen

All choices used the 600 validation photos, never the test photos.

| Model | Parameters | Validation accuracy | Cans wrong |
| --- | --- | --- | --- |
| EfficientNet-B0 | 4.0M | 96.7% | 1 of 11 |
| ResNet-50 | 23.5M | 97.7% | 3 of 11 |
| **ResNet-50 with 150 more can photos** | 23.5M | **98.0%** | 1 of 11 |

The first ResNet-50 made 14 mistakes on validation. The clearest pattern was drink cans called bottles, so more can photos were added to training. That fixed two of the three. The overall gain, 12 mistakes instead of 14, is small enough to be chance.

Validation accuracy is higher than test accuracy partly because the best epoch and model were picked on validation. The test number is the one to quote.

## Speed

Median time per batch on a Tesla T4, 200 timed runs after 20 warm-up runs. Images were already on the GPU, so loading and resizing photos is not included.

| Engine | Batch 1 | Batch 8 | Batch 32 | Images per second at batch 32 | Test accuracy |
| --- | --- | --- | --- | --- | --- |
| PyTorch FP32 | 6.47 ms | 30.41 ms | 107.47 ms | 297 | 95.3% |
| PyTorch FP16 | 7.63 ms | 13.01 ms | 45.16 ms | 709 | 95.3% |
| ONNX Runtime CUDA (FP32) | 5.16 ms | 31.76 ms | 105.98 ms | 301 | 95.3% |
| **TensorRT FP16** | **1.73 ms** | **5.04 ms** | **19.70 ms** | **1,624** | **95.3%** |

TensorRT FP16 is 3.7x faster than PyTorch FP32 at batch 1 and 5.5x at batch 32. Part of that comes from FP16 itself: against PyTorch FP16 it is 4.4x and 2.3x faster. Versions are in `results/bench_environment.json`.

## Limitations

- It always answers with one of the 8 categories, even for something else.
- It expects one item per photo. An open book on a large table was called furniture.
- It does not judge the item's condition.
- It learned from Flickr photos. Photos taken by donors at home may give lower accuracy; this has not been measured.
- Most bottles in the data are wine or beer, most cans are drinks, and many clothes are being worn.
