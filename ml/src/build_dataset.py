"""Build the donated-item photo dataset from Open Images V7.

Two ways to run it:

  python src/build_dataset.py                 rebuild exactly the committed dataset
                                              (results/dataset_manifest.csv), a few minutes
  python src/build_dataset.py --reselect      choose photos again from the full annotation
                                              files (about a 3 GB download)

Crops are written to data/<split>/<class>/<image_id>.jpg.
"""
import argparse
import io
import shutil
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://storage.googleapis.com/openimages"
LABELS_URL = f"{BASE_URL}/v7/oidv7-class-descriptions-boxable.csv"
BOXES_URL = f"{BASE_URL}/v6/oidv6-train-annotations-bbox.csv"
INFO_URL = f"{BASE_URL}/2018_04/train/train-images-boxable-with-rotation.csv"
IMAGE_URL = "https://open-images-dataset.s3.amazonaws.com/train/{}.jpg"

COORDS = ["XMin", "XMax", "YMin", "YMax"]
FLAGS = ["IsOccluded", "IsTruncated", "IsGroupOf", "IsDepiction", "IsInside"]
MANIFEST_COLUMNS = ["Split", "Class", "Label", "ImageID", *COORDS, "Author", "License", "OriginalLandingURL"]


def load_config(path=ROOT / "configs" / "classes.yaml"):
    return yaml.safe_load(Path(path).read_text())


# ---------- choosing which boxes to use ----------

def covered_by_other_class(candidates, boxes, limit):
    """True for each candidate box that a smaller object of another class mostly covers.

    A dinner table hidden under plates is a bad "furniture" photo. A book lying on a
    table is still a good "book" photo, so bigger objects around the item are ignored.
    """
    pairs = candidates[["BoxID", "ImageID", "Class", *COORDS]].merge(
        boxes[["ImageID", "Class", *COORDS]].dropna(subset="Class"), on="ImageID", suffixes=("", "_o"))
    pairs = pairs[pairs.Class != pairs.Class_o]
    width = np.minimum(pairs.XMax, pairs.XMax_o) - np.maximum(pairs.XMin, pairs.XMin_o)
    height = np.minimum(pairs.YMax, pairs.YMax_o) - np.maximum(pairs.YMin, pairs.YMin_o)
    area = (pairs.XMax - pairs.XMin) * (pairs.YMax - pairs.YMin)
    other = (pairs.XMax_o - pairs.XMin_o) * (pairs.YMax_o - pairs.YMin_o)
    bad = (width.clip(lower=0) * height.clip(lower=0) > limit * area) & (other < area)
    return candidates.BoxID.isin(pairs.BoxID[bad])


def find_candidates(boxes, info, config):
    """All clean boxes, shuffled: at most one per photo and a few per photographer."""
    rules = config["selection"]
    class_of = {label: cls for cls, labels in config["classes"].items() for label in labels}
    boxes = boxes.assign(Class=boxes.Label.map(class_of), BoxID=range(len(boxes)))

    with_people = boxes.ImageID[boxes.Label.isin(config["person_labels"])].unique()
    big_enough = ((boxes.XMax - boxes.XMin) >= rules["min_side"]) & ((boxes.YMax - boxes.YMin) >= rules["min_side"])
    unflagged = (boxes[FLAGS] == 0).all(axis=1)
    picks = boxes[boxes.Class.notna() & big_enough & unflagged & ~boxes.ImageID.isin(with_people)]
    picks = picks[~covered_by_other_class(picks, boxes, rules["max_other_overlap"])]

    picks = picks.merge(info, on="ImageID")
    picks = picks[picks.Rotation.fillna(0) == 0]
    picks = picks.sort_values("BoxID").sample(frac=1, random_state=rules["seed"])

    # A photo that fits two classes goes to the class with fewer photos to choose from.
    supply = picks.groupby("Class").ImageID.nunique()
    picks = picks.assign(Supply=picks.Class.map(supply)).sort_values("Supply", kind="stable")
    picks = picks.drop_duplicates("ImageID")
    picks = picks[picks.groupby(["Class", "Author"]).cumcount() < rules["max_per_author"]]
    return picks.drop(columns=["BoxID", "Supply"])


def pick_balanced(pool, rules):
    """The same number of boxes for every class, taking its labels in turn.

    Turns keep common labels from crowding out rare ones.
    """
    picks = pool.assign(Turn=pool.groupby(["Class", "Label"]).cumcount())
    picks = picks.sort_values(["Class", "Turn"], kind="stable")
    picks = picks[picks.groupby("Class").cumcount() < rules["per_class"]]
    return picks.drop(columns="Turn").reset_index(drop=True)


def assign_splits(picks, fractions, seed):
    """Split by photographer, so near-identical shots cannot land on both sides.

    Photographers with the most crops are placed first. Each goes to the split that is
    furthest below its target for the classes that photographer contributes to.
    """
    names = list(fractions)
    target = np.outer(np.array([fractions[n] for n in names]), picks.groupby("Class").size())
    filled = np.zeros_like(target)
    per_author = pd.crosstab(picks.Author, picks.Class)
    per_author = per_author.sample(frac=1, random_state=seed)
    per_author = per_author.iloc[np.argsort(-per_author.sum(axis=1).to_numpy(), kind="stable")]

    chosen = {}
    for author, counts in zip(per_author.index, per_author.to_numpy()):
        shortfall = ((target - filled) / target) @ counts
        best = int(shortfall.argmax())
        filled[best] += counts
        chosen[author] = names[best]
    return picks.assign(Split=picks.Author.map(chosen))


def pick_extra(pool, base, config):
    """More training photos for labels the first model got wrong. Validation and test stay as they are."""
    held_out = base.Author[base.Split != "train"]
    free = pool[~pool.ImageID.isin(base.ImageID) & ~pool.Author.isin(held_out)]
    extra = [free[free.Label == label].head(count) for label, count in config.get("extra_train", {}).items()]
    return pd.concat([free.head(0), *extra]).assign(Split="extra")


# ---------- reading the annotation files ----------

def download(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        print(f"downloading {url}", flush=True)
        partial = path.with_name(path.name + ".part")
        with urllib.request.urlopen(url) as src, open(partial, "wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 22)
        partial.rename(path)
    return path


def read_annotations(cache, config):
    names = pd.read_csv(download(LABELS_URL, cache / "labels.csv"))
    names.columns = ["LabelName", "Label"]
    wanted = {label for labels in config["classes"].values() for label in labels} | set(config["person_labels"])
    missing = wanted - set(names.Label)
    if missing:
        raise ValueError(f"not Open Images box labels: {sorted(missing)}")
    label_of = names[names.Label.isin(wanted)].set_index("LabelName").Label

    parts = []
    columns = ["ImageID", "LabelName", *COORDS, *FLAGS]
    for chunk in pd.read_csv(download(BOXES_URL, cache / "boxes.csv"), usecols=columns, chunksize=2_000_000):
        chunk = chunk[chunk.LabelName.isin(label_of.index)]
        parts.append(chunk.assign(Label=chunk.LabelName.map(label_of)).drop(columns="LabelName"))
    boxes = pd.concat(parts, ignore_index=True)

    columns = ["ImageID", "AuthorProfileURL", "License", "OriginalLandingURL", "Rotation"]
    info = pd.read_csv(download(INFO_URL, cache / "info.csv"), usecols=columns)
    return boxes, info.rename(columns={"AuthorProfileURL": "Author"})


# ---------- downloading photos and cropping ----------

def crop_item(image, box, padding):
    """Square crop around the box with some context, kept inside the photo."""
    width, height = image.size
    x0, x1, y0, y1 = box
    side = max((x1 - x0) * width, (y1 - y0) * height) * (1 + 2 * padding)
    edges = []
    for low, high, size in ((x0, x1, width), (y0, y1, height)):
        length = min(round(side), size)
        start = round((low + high) / 2 * size - length / 2)
        start = min(max(start, 0), size - length)
        edges.append((start, start + length))
    (left, right), (top, bottom) = edges
    return image.crop((left, top, right, bottom))


def fetch_image(image_id, attempts=4):
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(IMAGE_URL.format(image_id), timeout=60) as reply:
                return Image.open(io.BytesIO(reply.read())).convert("RGB")
        except OSError:
            if attempt == attempts - 1:
                raise
            time.sleep(2 ** attempt)


def process_row(row, data_dir, rules, fetch=fetch_image):
    """Save one crop. Returns False when the box turns out to be too few pixels."""
    path = Path(data_dir) / row["Split"] / row["Class"] / f"{row['ImageID']}.jpg"
    if path.exists():
        return True
    image = fetch(row["ImageID"])
    box = [row[c] for c in COORDS]
    if min((box[1] - box[0]) * image.width, (box[3] - box[2]) * image.height) < rules["min_pixels"]:
        return False
    crop = crop_item(image, box, rules["padding"])
    crop.thumbnail((512, 512))
    path.parent.mkdir(parents=True, exist_ok=True)
    crop.save(path, quality=92)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--manifest", type=Path, default=ROOT / "results" / "dataset_manifest.csv")
    parser.add_argument("--cache", type=Path, default=ROOT / "data_cache")
    parser.add_argument("--reselect", action="store_true", help="choose photos again and rewrite the manifest")
    parser.add_argument("--workers", type=int, default=32)
    args = parser.parse_args()
    config = load_config()
    rules = config["selection"]

    if args.reselect:
        boxes, info = read_annotations(args.cache, config)
        pool = find_candidates(boxes, info, config)
        rows = assign_splits(pick_balanced(pool, rules), rules["split"], rules["seed"])
        rows = pd.concat([rows, pick_extra(pool, rows, config)], ignore_index=True)
        shutil.rmtree(args.data, ignore_errors=True)
    else:
        rows = pd.read_csv(args.manifest)

    with ThreadPoolExecutor(args.workers) as pool:
        kept = list(pool.map(lambda r: process_row(r, args.data, rules), rows.to_dict("records")))
    if args.reselect:
        rows = rows[kept].sort_values(["Class", "Split", "ImageID"])
        rows[MANIFEST_COLUMNS].to_csv(args.manifest, index=False)
    print(rows.groupby(["Class", "Split"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
