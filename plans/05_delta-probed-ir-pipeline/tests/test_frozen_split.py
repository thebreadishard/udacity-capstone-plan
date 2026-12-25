"""A frozen split's folder (TASKS 448): what `frozen_split.load` reads and what it refuses."""
import hashlib
import sys
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLAN / "modules" / "05_support_predictor" / "m05"))
import frozen_split as FS  # noqa: E402


def folder(tmp_path: Path, **files: str) -> Path:
    for name, text in files.items():
        (tmp_path / f"{name}.txt").write_text(text, encoding="utf-8")
    return tmp_path


def good(tmp_path: Path) -> Path:
    return folder(tmp_path, split_training_x="# the training molecules\nA_1\nA_2\n\nB_3\n", split_validation_x="A_4\n",
                  split_test_new_x="A_5\nA_6\n", split_test_size_x="T_7\n")


def test_a_folder_is_read_in_file_order_with_its_checksums(tmp_path):
    split = FS.load(good(tmp_path))
    assert split.training == ("A_1", "A_2", "B_3") and split.validation == ("A_4",)
    assert split.tests == {"split_test_new_x": ("A_5", "A_6"), "split_test_size_x": ("T_7",)}
    assert set(split.sha256) == {"split_training_x.txt", "split_validation_x.txt", "split_test_new_x.txt", "split_test_size_x.txt"}
    assert split.sha256["split_validation_x.txt"] == hashlib.sha256(b"A_4\n").hexdigest()      # of the ids, not of the line endings
    assert split.sha256["split_training_x.txt"] == hashlib.sha256(b"A_1\nA_2\nB_3\n").hexdigest()   # comments and blank lines apart


def test_an_id_in_two_files_is_refused(tmp_path):
    good(tmp_path)
    (tmp_path / "split_test_size_x.txt").write_text("T_7\nA_2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="A_2 is in training and in split_test_size_x"):
        FS.load(tmp_path)


def test_a_validation_id_in_training_is_refused(tmp_path):
    good(tmp_path)
    (tmp_path / "split_validation_x.txt").write_text("A_1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="A_1 is in training and in validation"):
        FS.load(tmp_path)


@pytest.mark.parametrize(("missing", "message"), [("split_training_x", "0 files match split_training"),
                                                  ("split_validation_x", "0 files match split_validation")])
def test_a_missing_training_or_validation_file_is_refused(tmp_path, missing, message):
    good(tmp_path)
    (tmp_path / f"{missing}.txt").unlink()
    with pytest.raises(ValueError, match=message):
        FS.load(tmp_path)


def test_a_second_training_file_is_refused(tmp_path):
    folder(good(tmp_path), split_training_y="A_9\n")
    with pytest.raises(ValueError, match="2 files match split_training"):
        FS.load(tmp_path)


def test_a_folder_without_a_test_file_is_refused(tmp_path):
    folder(tmp_path, split_training_x="A_1\n", split_validation_x="A_4\n")
    with pytest.raises(ValueError, match="a split without a test set is not one"):
        FS.load(tmp_path)


def test_an_empty_file_and_a_repeated_id_are_refused(tmp_path):
    good(tmp_path)
    (tmp_path / "split_validation_x.txt").write_text("# nothing\n\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no ids"):
        FS.load(tmp_path)
    (tmp_path / "split_validation_x.txt").write_text("A_4\nA_4\n", encoding="utf-8")
    with pytest.raises(ValueError, match="ids listed twice"):
        FS.load(tmp_path)


def test_a_missing_folder_is_refused(tmp_path):
    with pytest.raises(ValueError, match="no such split folder"):
        FS.load(tmp_path / "nowhere")


def test_the_registered_split_of_20_december_loads_and_matches_its_registration():
    split = FS.load(PLAN / "modules" / "05_support_predictor" / "corpus" / "split_2026-12-20")
    assert (len(split.training), len(split.validation)) == (1098, 150)
    assert {name: len(ids) for name, ids in split.tests.items()} == {
        "split_test_known_ring_2026-12-20": 167, "split_test_new_ring_2026-12-20": 261, "split_test_size_2026-12-20": 51}
    registered = {"split_training_2026-12-20.txt": "911bbb0323c3299df33af33b33a31ffe793fbfea9ce69a4c6a3efe3485e803aa",
                  "split_validation_2026-12-20.txt": "f37c2b86ce583145fe8bb223501860c2b776aada7229dee65e463165b280e50e",
                  "split_test_new_ring_2026-12-20.txt": "a820807fc212e84b94c824e709b3e65df12d8dedee5d71f85223cefe937511fe",
                  "split_test_known_ring_2026-12-20.txt": "6fe00834902c19c8bf485c39c09da7570f9a8eab1bc358ec18e38ae92cefd289",
                  "split_test_size_2026-12-20.txt": "d1f32ea3ca9d4a4195596cdf359d186d78d5ebe34f51ca5e07394d0911f3ddf7"}
    assert split.sha256 == registered          # PreRegistration_2026-12-20_Definitive_Split.md, amendments 1, 4 and 5


def test_a_line_that_is_more_than_an_id_is_refused(tmp_path):
    good(tmp_path)
    (tmp_path / "split_validation_x.txt").write_text("A_4  # the parent\n", encoding="utf-8")
    with pytest.raises(ValueError, match="lines that are more than one id"):
        FS.load(tmp_path)
    (tmp_path / "split_validation_x.txt").write_text("A_4 A_8\n", encoding="utf-8")
    with pytest.raises(ValueError, match="lines that are more than one id"):
        FS.load(tmp_path)


def test_a_byte_order_mark_is_not_part_of_the_first_id(tmp_path):
    good(tmp_path)
    (tmp_path / "split_validation_x.txt").write_text("A_4\n", encoding="utf-8-sig")
    assert FS.load(tmp_path).validation == ("A_4",)
