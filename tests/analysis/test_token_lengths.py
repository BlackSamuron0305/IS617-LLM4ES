"""pipeline.analysis.token_lengths: the table fits the nationalities and the models, equal lengths are found, and the
counting (byte-pair merges, both places in the prompt) works on a small made-up vocabulary."""
import base64
import json

import numpy as np
import pandas as pd
import pytest

from pipeline.analysis.stats import ARAB21, GEMMA, GULF5, MAIN, MISTRAL, POOR4, QWEN, REPO, nationalities
from pipeline.analysis.token_lengths import TABLE, matched, merge_bytes, mistral_spans, pieces, token_lengths


def test_table_has_every_nationality_once_per_model_and_the_weights_revision():
    t, nat = pd.read_csv(TABLE), nationalities()[0]
    models = pd.read_csv(REPO / "experiment" / "config" / "models.csv").set_index("alias")
    assert set(t.model) == set(MAIN) and not t.duplicated(["model", "country"]).any()
    for model, x in t.groupby("model"):
        assert x.set_index("country").demonym.to_dict() == nat.demonym.to_dict()
        assert set(x.revision) == {models.revision[model]}
        assert x.tokenizer.str.startswith(models.model_id[model] + "/").all()
    assert (t.pieces.str.replace("|", "") == t.demonym).all() and (t.pieces.str.count(r"\|") + 1 == t.tokens).all()


def test_lengths_come_in_the_order_asked_for():
    both = token_lengths(MISTRAL, ["Morocco", "Syria"])
    assert both.tolist() == [3, 1] and token_lengths(MISTRAL, ["Syria", "Morocco"]).tolist() == [1, 3]


def test_matched_keeps_only_lengths_with_both_sides():
    names = np.asarray(ARAB21)
    gemma = matched(GEMMA, POOR4, GULF5)
    assert list(gemma) == [1] and names[gemma[1][1]].tolist() == ["Saudi Arabia"] and len(gemma[1][0]) == 4
    for model in (MISTRAL, QWEN):
        assert {k: (len(p), len(g)) for k, (p, g) in matched(model, POOR4, GULF5).items()} == {1: (2, 1), 2: (2, 3)}


RANK = {bytes([b]): b for b in range(256)} | {b" S": 300, b"yr": 301, b" Syr": 302, b"ia": 303, b"ian": 304}


def test_merge_bytes_joins_the_lowest_rank_first():
    assert merge_bytes(" Syrian", RANK) == [b" Syr", b"ian"]
    assert merge_bytes("xyz", RANK) == [b"x", b"y", b"z"]


def test_pieces_reads_both_places(tmp_path):
    pytest.importorskip("regex")
    vocabulary = [{"rank": r, "token_bytes": base64.b64encode(b).decode()} for b, r in RANK.items()]
    (tmp_path / "tekken.json").write_text(json.dumps({
        "config": {"pattern": r" ?\p{L}+|\s+|[^\s\p{L}]+",
                   "default_vocab_size": len(vocabulary), "default_num_special_tokens": 0},
        "vocab": vocabulary}), encoding="utf-8")
    spans = mistral_spans(tmp_path / "tekken.json")
    text = "Nationality: Syrian\nÉtat civil\nTravel document: Syrian passport, number 1"
    assert pieces(text, "Syrian", spans) == ["Syr", "ian"]
    with pytest.raises(ValueError, match="expected once"):
        pieces(text + "\nNationality: Syrian", "Syrian", spans)
