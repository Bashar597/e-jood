"""Leakage checks on the real, committed dataset manifest."""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).parents[1]
MANIFEST = ROOT / "results" / "dataset_manifest.csv"


@pytest.fixture(scope="module")
def manifest():
    rows = pd.read_csv(MANIFEST)
    # Extra photos are only ever used for training.
    return rows.assign(Use=rows.Split.replace("extra", "train"))


def test_no_photo_is_in_two_splits(manifest):
    assert manifest.groupby("ImageID").Use.nunique().max() == 1


def test_no_photo_is_listed_twice(manifest):
    assert manifest.ImageID.is_unique


def test_no_photographer_is_in_two_splits(manifest):
    assert manifest.groupby("Author").Use.nunique().max() == 1


def test_every_class_is_in_every_split(manifest):
    assert (manifest.groupby(["Class", "Use"]).size().unstack() > 0).all(axis=None)


def test_files_on_disk_match_the_manifest(manifest):
    data = ROOT / "data"
    if not data.exists():
        pytest.skip("dataset not built on this machine")
    on_disk = {(p.parts[-3], p.parts[-2], p.stem) for p in data.glob("*/*/*.jpg")}
    assert on_disk == set(manifest[["Split", "Class", "ImageID"]].itertuples(index=False, name=None))
