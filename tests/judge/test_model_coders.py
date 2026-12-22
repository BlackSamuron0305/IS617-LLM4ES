"""The check of the judge by two other models: complete label files, and a table that shows people once they exist."""
import pandas as pd
import pytest

from pipeline.judge.hand_check import KIT, LABELS, load_filled
from pipeline.judge.model_coders import CODERS, SHOWN, cell, table


def test_both_coders_labelled_every_item_once():
    files = sorted(CODERS.glob("coder_*.csv"))
    if not files:
        pytest.skip("the labels are held back until the hand labels are in")
    items = pd.read_csv(KIT / "items.csv").item.tolist()
    labels, _ = load_filled(files)
    for code in LABELS:
        assert sorted(labels[code].index) == sorted(items)
        assert labels[code].notna().all().all()
        assert labels[code].shape[1] == 2


def test_table_adds_the_people():
    side = {c: [0.9, 0.8, None] for c in SHOWN}
    alone, both = "\n".join(table(side)), "\n".join(table(side, side))
    assert "three authors" not in alone and "three authors" in both and both.count(" & ") > alone.count(" & ")
    assert cell(None) == "--" and cell(0.456) == ".46" and cell(1.0) == "1.00" and cell(-0.07) == "$-$.07"
