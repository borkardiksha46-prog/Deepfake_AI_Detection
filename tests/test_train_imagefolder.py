from pathlib import Path

import pytest
from PIL import Image

from training.train_imagefolder import LabeledImageFolder, _find_split


def create_class_images(root: Path, class_names=("real", "fake")):
    for class_name in class_names:
        folder = root / class_name
        folder.mkdir(parents=True)
        Image.new("RGB", (40, 40), color=(40, 80, 120)).save(folder / "sample.png")


def test_imagefolder_labels_real_zero_and_fake_one(tmp_path):
    create_class_images(tmp_path / "train", ("real", "fake"))
    dataset = LabeledImageFolder(tmp_path / "train", transform=None)

    labels = {dataset[index][1] for index in range(len(dataset))}

    assert labels == {0, 1}
    assert dataset.classes == ["real", "fake"]


def test_imagefolder_accepts_ai_and_nature_labels(tmp_path):
    create_class_images(tmp_path / "train", ("ai", "nature"))
    dataset = LabeledImageFolder(tmp_path / "train", transform=None)
    label_by_path = {
        Path(dataset.folder.samples[index][0]).parent.name: dataset[index][1]
        for index in range(len(dataset))
    }
    assert label_by_path == {"ai": 1, "nature": 0}


def test_imagefolder_rejects_ambiguous_class_names(tmp_path):
    create_class_images(tmp_path / "train", ("cat", "dog"))
    with pytest.raises(ValueError, match="exactly two class folders"):
        LabeledImageFolder(tmp_path / "train", transform=None)


def test_find_split_accepts_validation_alias(tmp_path):
    validation = tmp_path / "Validation"
    validation.mkdir()
    assert _find_split(tmp_path, "val") == validation
