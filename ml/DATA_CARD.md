# Data card: donated-item photos

**4,000 photo crops, 8 classes, 500 per class, plus 150 extra training photos of cans.** Built by `src/build_dataset.py`; the exact photos are listed in `results/dataset_manifest.csv`.

## Source and license

- Photos and boxes come from the training part of [Open Images V7](https://storage.googleapis.com/openimages/web/index.html) by Google.
- Google licenses the box annotations under CC BY 4.0 and lists the photos as CC BY 2.0. Every photo used here is listed as CC BY 2.0.
- The photos are not in this repository. The manifest credits each one with its photographer's Flickr profile, license and original page.

## Classes

| Class | Open Images labels | Train | Val | Test |
| --- | --- | --- | --- | --- |
| book | Book | 350 | 75 | 75 |
| bottle | Bottle | 350 | 75 | 75 |
| clothing | Dress, Jacket, Coat, Shirt, Jeans, Trousers, Shorts, Skirt | 350 | 75 | 75 |
| electronics | Mobile phone, Laptop, Tablet computer, Camera, Headphones | 350 | 75 | 75 |
| food | Food, Snack, Fast food, Fruit, Vegetable, Bread, Tin can | 350 | 75 | 75 |
| footwear | Footwear, Boot, High heels, Sandal | 350 | 75 | 75 |
| furniture | Chair, Couch, Table, Coffee table, Chest of drawers, Nightstand | 350 | 75 | 75 |
| toy | Toy, Teddy bear, Doll | 350 | 75 | 75 |

## How photos were chosen

A box is used only if it:

- is not marked as a group, a drawing, an inside view, cut off or partly hidden;
- is at least 15% of the photo on each side, and at least 64 pixels;
- comes from a photo with no person or face box;
- is not more than 30% covered by a smaller object of another class.

Each photo is used once, and each photographer gives at most 5 crops per class. Labels inside a class take turns, so rare ones (nightstand) are not crowded out by common ones (chair). Crops are square with 10% extra context, so tall items such as bottles are not cut by the 224x224 model input.

## Split

The split is by **photographer**, not just by photo. While checking crops, two different photos of the same shirt turned up. A split by photo could put one in train and one in test, and the test score would be too high. `tests/test_no_leakage.py` checks that no photo and no photographer is in two splits.

## Extra training photos

The first ResNet-50 called 3 of the 11 drink cans in validation a bottle. 150 more "Tin can" photos were added for training only, in `data/extra/food`. They come from photographers who are not in validation or test, and the 4,000 base photos did not change, so results before and after can be compared.

## Problems found by looking at the crops

| Found | What was done |
| --- | --- |
| "Water bottle" and "Packaged goods" are not Open Images box labels | Used Bottle, Snack and Tin can |
| The general "Clothing" label is mostly people, hands, bags and cartoons | Dropped it for eight specific garment labels |
| "Table" is often a full dinner scene | Added the 30% overlap rule |
| Several photos of one item by the same person | Split by photographer |

Still present:

- Many clothing and footwear crops show the item being worn, because people without a face or person box pass the filter. Donated clothes are usually folded or hanging.
- Most bottles are wine or beer, and "Tin can" is mostly drink cans rather than canned food.
- Some furniture crops show a cluttered room.
- Open Images comes from Flickr, so it leans toward attractive photos of items in good condition. Item condition is not labeled.
