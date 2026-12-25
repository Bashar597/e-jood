"""Loaders for the photo folders made by build_dataset.py."""
import torch
from torch.utils.data import ConcatDataset, DataLoader
from torchvision import transforms as T
from torchvision.datasets import ImageFolder

from preprocess import MEAN, SIZE, STD, preprocess

# Random changes, so the model cannot memorize the training photos.
TRAIN_TRANSFORM = T.Compose([
    T.RandomResizedCrop(SIZE, scale=(0.5, 1.0)),
    T.RandomHorizontalFlip(),
    T.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
    T.ToTensor(),
    T.Normalize(MEAN, STD),
])


def eval_transform(image):
    return torch.from_numpy(preprocess(image))


class ExtraPhotos(ImageFolder):
    """More photos for some of the classes, numbered the same way as the main set."""

    def __init__(self, folder, transform, class_to_idx):
        self.main_classes = class_to_idx
        super().__init__(folder, transform, allow_empty=True)

    def find_classes(self, directory):
        return list(self.main_classes), self.main_classes


def make_loader(folder, training, batch_size=64, workers=2, extra=None):
    transform = TRAIN_TRANSFORM if training else eval_transform
    data = ImageFolder(folder, transform)
    if extra:
        data = ConcatDataset([data, ExtraPhotos(extra, transform, data.class_to_idx)])
    return DataLoader(data, batch_size, shuffle=training, num_workers=workers,
                      pin_memory=torch.cuda.is_available())
