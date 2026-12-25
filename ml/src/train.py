"""Fine-tune a pretrained model in two stages.

Stage 1 trains only the new last layer. It starts out random, and its large early
errors would damage the pretrained features if everything were trained at once.
Stage 2 trains all layers with a 10x smaller learning rate.

  python src/train.py --arch resnet50
  python src/train.py --arch resnet50 --extra data/extra --name resnet50_more_cans
"""
import argparse
import json
import time
from pathlib import Path

import torch
from torch import nn

from dataset import make_loader
from models import ARCHS, build_model, head_of, save_checkpoint, set_backbone_trainable

ROOT = Path(__file__).resolve().parents[1]


def make_optimizer(model, lr):
    return torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=0.01)


def train_epoch(model, loader, optimizer, device, frozen=False, scheduler=None, scaler=None):
    model.train()
    if frozen:
        # Keep the frozen layers' batch-norm averages fixed too, not just their weights.
        model.eval()
        head_of(model).train()
    loss_fn = nn.CrossEntropyLoss()
    device_type = torch.device(device).type
    loss_sum = correct = seen = 0
    for images, labels in loader:
        images, labels = images.to(device), labels.to(device)
        with torch.autocast(device_type, dtype=torch.float16, enabled=scaler is not None):
            logits = model(images)
            loss = loss_fn(logits, labels)
        optimizer.zero_grad()
        if scaler:
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        else:
            loss.backward()
            optimizer.step()
        if scheduler:
            scheduler.step()
        loss_sum += loss.item() * len(labels)
        correct += (logits.argmax(1) == labels).sum().item()
        seen += len(labels)
    return loss_sum / seen, correct / seen


@torch.inference_mode()
def accuracy(model, loader, device):
    model.eval()
    hits = [(model(x.to(device)).argmax(1).cpu() == y) for x, y in loader]
    return torch.cat(hits).float().mean().item()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--arch", choices=ARCHS, default="resnet50")
    parser.add_argument("--name", help="name of this run, by default the model name")
    parser.add_argument("--extra", type=Path, help="folder with more training photos")
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--runs", type=Path, default=ROOT / "runs", help="where checkpoints go")
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--head-epochs", type=int, default=3)
    parser.add_argument("--finetune-epochs", type=int, default=10)
    parser.add_argument("--lr", type=float, default=1e-3, help="stage 1 rate; stage 2 uses a tenth of it")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--no-pretrained", dest="pretrained", action="store_false")
    args = parser.parse_args(argv)

    name = args.name or args.arch
    torch.manual_seed(args.seed)
    train_loader = make_loader(args.data / "train", True, args.batch_size, args.workers, args.extra)
    val_loader = make_loader(args.data / "val", False, args.batch_size, args.workers)
    classes = val_loader.dataset.classes
    model = build_model(args.arch, len(classes), args.pretrained).to(args.device)
    scaler = torch.amp.GradScaler() if torch.device(args.device).type == "cuda" else None

    checkpoint = args.runs / name / "best.pt"
    epochs, best = [], -1.0
    stages = [("head", args.head_epochs, args.lr), ("finetune", args.finetune_epochs, args.lr / 10)]
    for stage, count, lr in stages:
        set_backbone_trainable(model, stage == "finetune")
        optimizer = make_optimizer(model, lr)
        scheduler = None
        if stage == "finetune" and count:
            scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, count * len(train_loader))
        for _ in range(count):
            start = time.time()
            loss, train_acc = train_epoch(model, train_loader, optimizer, args.device,
                                          stage == "head", scheduler, scaler)
            val_acc = accuracy(model, val_loader, args.device)
            epochs.append({"epoch": len(epochs) + 1, "stage": stage, "train_loss": round(loss, 4),
                           "train_accuracy": round(train_acc, 4), "val_accuracy": round(val_acc, 4),
                           "seconds": round(time.time() - start, 1)})
            print(epochs[-1], flush=True)
            if val_acc > best:
                best = val_acc
                save_checkpoint(checkpoint, model, args.arch, classes, round(val_acc, 4), name)

    settings = {k: v for k, v in vars(args).items() if k not in ("data", "runs", "results", "extra")}
    settings["training_photos"] = len(train_loader.dataset)
    args.results.mkdir(parents=True, exist_ok=True)
    log = {"settings": settings, "torch": torch.__version__, "best_val_accuracy": round(best, 4), "epochs": epochs}
    (args.results / f"train_log_{name}.json").write_text(json.dumps(log, indent=2) + "\n")
    print(f"best validation accuracy {best:.2%}, saved to {checkpoint}")


if __name__ == "__main__":
    main()
