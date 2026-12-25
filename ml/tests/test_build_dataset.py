import pandas as pd
import pytest
from PIL import Image

import build_dataset as bd

CFG = {
    "classes": {"book": ["Book"], "furniture": ["Chair", "Table"]},
    "person_labels": ["Person"],
    "selection": {
        "per_class": 4, "max_per_author": 2, "min_side": 0.15, "min_pixels": 64,
        "max_other_overlap": 0.3, "padding": 0.1, "seed": 0,
        "split": {"train": 0.7, "val": 0.15, "test": 0.15},
    },
}


def box(image, label, x=(0.2, 0.8), y=(0.2, 0.8), **flags):
    row = dict(ImageID=image, Label=label, XMin=x[0], XMax=x[1], YMin=y[0], YMax=y[1],
               IsOccluded=0, IsTruncated=0, IsGroupOf=0, IsDepiction=0, IsInside=0)
    return row | flags


def select(rows, authors=None, cfg=CFG):
    boxes = pd.DataFrame(rows)
    ids = boxes.ImageID.unique()
    info = pd.DataFrame({
        "ImageID": ids,
        "Author": [(authors or {}).get(i, f"author-{i}") for i in ids],
        "Rotation": 0.0,
    })
    return bd.pick_balanced(bd.find_candidates(boxes, info, cfg), cfg["selection"])


def test_keeps_a_clean_box_and_names_its_class():
    out = select([box("a", "Table")])
    assert out[["ImageID", "Class"]].values.tolist() == [["a", "furniture"]]


@pytest.mark.parametrize("flag", ["IsGroupOf", "IsDepiction", "IsInside", "IsTruncated", "IsOccluded"])
def test_skips_flagged_boxes(flag):
    assert select([box("a", "Book", **{flag: 1})]).empty


def test_skips_tiny_boxes():
    assert select([box("a", "Book", x=(0.2, 0.3))]).empty


def test_skips_photos_with_people():
    assert select([box("a", "Book"), box("a", "Person", x=(0.0, 0.1))]).empty


def test_skips_box_mostly_covered_by_another_class():
    rows = [box("a", "Table"), box("a", "Book", x=(0.2, 0.7), y=(0.2, 0.7), IsOccluded=1)]
    assert select(rows).empty


def test_keeps_small_item_lying_on_a_bigger_one():
    rows = [box("a", "Book", x=(0.4, 0.6), y=(0.4, 0.6)), box("a", "Table", x=(0, 1), y=(0, 1), IsOccluded=1)]
    assert select(rows).Class.tolist() == ["book"]


def test_skips_photos_that_need_rotating():
    boxes = pd.DataFrame([box("a", "Book")])
    info = pd.DataFrame({"ImageID": ["a"], "Author": ["x"], "Rotation": [90.0]})
    assert bd.find_candidates(boxes, info, CFG).empty


def test_uses_each_photo_once():
    out = select([box("a", "Book"), box("a", "Book", x=(0.1, 0.5)), box("a", "Chair", x=(0.82, 0.99))])
    assert len(out) == 1


def test_limits_crops_per_author_and_per_class():
    out = select([box(f"i{n}", "Book") for n in range(9)], {f"i{n}": "same" for n in range(5)})
    assert len(out) == 4
    assert (out.Author == "same").sum() <= 2


def test_mixes_labels_evenly_inside_a_class():
    out = select([box(f"c{n}", "Chair") for n in range(40)] + [box(f"t{n}", "Table") for n in range(3)])
    assert out.Label.value_counts().to_dict() == {"Chair": 2, "Table": 2}


def test_selection_is_repeatable():
    rows = [box(f"i{n}", "Book") for n in range(30)]
    assert select(rows).ImageID.tolist() == select(rows).ImageID.tolist()


def split_input():
    return pd.DataFrame({
        "ImageID": [f"i{n}" for n in range(400)],
        "Author": [f"p{n % 150}" for n in range(400)],
        "Class": ["book" if n % 2 else "furniture" for n in range(400)],
    })


def test_split_never_shares_an_author():
    out = bd.assign_splits(split_input(), {"train": 0.7, "val": 0.15, "test": 0.15}, seed=1)
    assert out.groupby("Author").Split.nunique().max() == 1


def test_split_sizes_are_close_to_the_target_in_every_class():
    out = bd.assign_splits(split_input(), {"train": 0.7, "val": 0.15, "test": 0.15}, seed=1)
    counts = out.groupby(["Class", "Split"]).size()
    for cls in ("book", "furniture"):
        assert abs(counts[cls, "train"] - 140) <= 4
        assert abs(counts[cls, "val"] - 30) <= 4
        assert abs(counts[cls, "test"] - 30) <= 4


def test_crop_is_square_when_the_photo_has_room():
    crop = bd.crop_item(Image.new("RGB", (1000, 800)), (0.45, 0.55, 0.25, 0.75), padding=0.1)
    assert crop.size == (480, 480)


def test_crop_shifts_to_stay_inside_the_photo():
    crop = bd.crop_item(Image.new("RGB", (1000, 800)), (0.0, 0.1, 0.0, 0.5), padding=0.1)
    assert crop.size == (480, 480)


def test_crop_never_exceeds_the_photo():
    crop = bd.crop_item(Image.new("RGB", (1000, 400)), (0.0, 1.0, 0.0, 1.0), padding=0.1)
    assert crop.size == (1000, 400)


def test_process_row_saves_crop_and_rejects_small_boxes(tmp_path):
    row = dict(ImageID="a", Class="book", Split="train", XMin=0.2, XMax=0.8, YMin=0.2, YMax=0.8)
    assert bd.process_row(row, tmp_path, CFG["selection"], fetch=lambda _: Image.new("RGB", (500, 500)))
    assert (tmp_path / "train" / "book" / "a.jpg").exists()
    assert not bd.process_row(row | {"ImageID": "b"}, tmp_path, CFG["selection"],
                              fetch=lambda _: Image.new("RGB", (90, 90)))
    assert not (tmp_path / "train" / "book" / "b.jpg").exists()


def test_extra_training_photos_avoid_used_photos_and_held_out_photographers():
    cfg = CFG | {"extra_train": {"Table": 3}}
    boxes = pd.DataFrame([box(f"t{n}", "Table") for n in range(12)])
    info = pd.DataFrame({"ImageID": boxes.ImageID, "Author": [f"p{n % 6}" for n in range(12)], "Rotation": 0.0})
    pool = bd.find_candidates(boxes, info, cfg)
    base = bd.pick_balanced(pool, cfg["selection"])
    base["Split"] = ["train", "train", "val", "test"]
    extra = bd.pick_extra(pool, base, cfg)
    held_out = set(base.Author[base.Split != "train"])
    assert len(extra) == 3 and set(extra.Split) == {"extra"}
    assert not set(extra.ImageID) & set(base.ImageID)
    assert not set(extra.Author) & held_out
