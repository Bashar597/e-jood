# e-Jood — Donation Matching Platform

A full-stack web platform that connects donors, volunteers, and charitable
organizations to route donated goods to the families who need them.

> Student project, built 2022–2023. AI item classifier added in December 2026.

## AI item classifier

Take a photo of a donated item and the classifier says what it is: a book, bottle, clothing, electronics, food, footwear, furniture or toy. The donate form uses it to suggest the item type.

**[Try the live demo](https://huggingface.co/spaces/bashar597/ejood-classifier)**. It runs in your browser, so your photo stays on your device.

[![The demo sorts sandals, a camera and a cabinet](demo/demo.gif)](https://huggingface.co/spaces/bashar597/ejood-classifier)

<sub>Photos by [afeitar](https://www.flickr.com/photos/afeitar/7765892800), [huzu1959](https://www.flickr.com/photos/huzu1959/7990170442) and [12020006@N05](https://www.flickr.com/photos/12020006@N05/8358750237/), CC BY 2.0.</sub>

- **95.3% accuracy** on 600 test photos the model had never seen, from photographers who are not in the training data
- **3.7x faster with NVIDIA TensorRT** on a T4 GPU: 1.7 ms per photo instead of 6.5 ms in PyTorch, with the same accuracy
- ResNet-50 fine-tuned in PyTorch on 2,950 photos from Open Images V7

![Images per second for PyTorch, ONNX Runtime and TensorRT](ml/results/bench.png)

| Engine (Tesla T4) | One photo | Batch of 32 | Speedup, one photo | Speedup, batch of 32 |
| --- | --- | --- | --- | --- |
| PyTorch FP32 | 6.47 ms | 107.47 ms | 1.0x | 1.0x |
| PyTorch FP16 | 7.63 ms | 45.16 ms | 0.85x | 2.4x |
| ONNX Runtime CUDA | 5.16 ms | 105.98 ms | 1.25x | 1.0x |
| **TensorRT FP16** | **1.73 ms** | **19.70 ms** | **3.7x** | **5.5x** |

<details>
<summary>Confusion matrix on the test set</summary>

![Confusion matrix](ml/results/confusion_matrix.png)

</details>

**Limits:** it expects one item per photo, always answers with one of the 8 categories, and does not judge the item's condition.

**Reproduce it:** run [the Colab notebook](ml/notebooks/colab_run.ipynb) on a free T4 GPU, or follow [ml/README.md](ml/README.md). Details are in the [model card](ml/MODEL_CARD.md) and [data card](ml/DATA_CARD.md).

**Data credit:** photos and labels from [Open Images V7](https://storage.googleapis.com/openimages/web/index.html). Photos are listed as CC BY 2.0 and annotations as CC BY 4.0. Each photographer is credited in the [dataset manifest](ml/results/dataset_manifest.csv).

## What it does

A complete donation workflow in one web application:

- **Donors** — register and list the items they want to give.
- **Volunteers** — sign up, receive tasks, and mark them complete.
- **Organizations** — receive and manage incoming donations.
- **Item tracking** — follow each donated item from offer to delivery.
- **Dashboards** — live, at-a-glance views of donors, volunteers, organizations, and items.

## Tech stack

| Layer         | Technology                                            |
|---------------|-------------------------------------------------------|
| Backend       | PHP (procedural) + MySQL                              |
| Frontend      | HTML, CSS, JavaScript, Bootstrap (Bootslander template) |
| AI classifier | PyTorch, ONNX, TensorRT, FastAPI, ONNX Runtime Web    |
| Notifications | SMS gateway integration for task updates             |

## The idea behind it

What makes e-Jood more than another CRUD app is the idea at its center: using AI to
automatically classify donated items by type and condition, so charities spend far
less time sorting by hand. The payoff is simple but meaningful — a faster pipeline
from "donation received" to "family helped."

The first prototype used Python and PictoBlox. The classifier above now recognizes the type of item. Condition is not supported yet.

## Project structure

```
*.php        Server-side logic (accounts, donors, volunteers, items, tasks)
assets/      Bootstrap template CSS, JS, images, and vendor libraries
forms/       Contact form handler
ml/          AI item classifier: data, training, evaluation, TensorRT benchmark
demo/        Web demo of the classifier, runs in the browser
```

## Running it

1. Create a MySQL database called `ejood` and import your schema. Passwords are stored as hashes, so the password column needs room for them:
   `ALTER TABLE login MODIFY password VARCHAR(255) NOT NULL;`
   Accounts from before this change keep working: their password is hashed the next time they log in.
2. Replace the placeholder `your_db_password` in the PHP files with your own database password.
3. (Optional) set real SMS gateway credentials where used for task notifications.
4. Serve the folder with a PHP-enabled web server (XAMPP, Apache, etc.).
5. (Optional) to get item type suggestions on the donate form, export the model (see [ml/README.md](ml/README.md)) and start the classifier from the `ml` folder:
   `uvicorn api:app --app-dir src --host 127.0.0.1 --port 8000`
