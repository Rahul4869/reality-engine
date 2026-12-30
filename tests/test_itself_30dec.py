"""RULES 60 (30 Dec 2026): each picture of a figure sheet is held against what this being always has, in the one look the sheet gets anyway; a picture in which it is not itself is not used."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pytest
from whatifs import core, paintbuy as PB
from test_moments_29dec import ANA_FIG, ANA_LOOK, _grid_figure, _one_points, _sheet, clean_paint  # noqa: F401

HAS = ["a bald head", "a red coat", "a black belt", "a scar on the left cheek"]


def go(tmp_path, monkeypatch, lacks, ep, expects=HAS):
    core.set_setting("PAINTED_ON", "TRUE"); asked = []; bought = []
    def look(system, prompt, images, episode=None, **kw):
        asked.append(prompt); return {"fields": [_one_points() for _ in images], "same": True, "called": "a tall woman", **({"lacks": lacks} if lacks is not None else {})}
    def buy(kind, text, episode, path, *a, **k):
        bought.append(text); return _grid_figure(path)
    sheet = _sheet("fig_ana", "figure", "ana", ANA_LOOK, ANA_FIG, layout="grid", text="ANA ORDER", expects=list(expects))
    try: rec = PB.sheet_ready(ep, sheet, str(tmp_path / "w"), buy=buy, pays=lambda n: True, look=look)
    finally: core.set_setting("PAINTED_ON", "FALSE")
    return rec, sheet, asked, bought


def test_one_picture_with_hair_is_left_out_and_nothing_is_bought_again(tmp_path, monkeypatch):
    rec, sheet, asked, bought = go(tmp_path, monkeypatch, [[], [1], [], []], "SCSELF1")
    assert rec["ready"] and len(bought) == 1 and len(asked) == 1 and "1) a bald head" in asked[0]
    names = [f["name"] for f in rec["fields"]]
    assert names == [ANA_FIG[0], ANA_FIG[2], ANA_FIG[3]] == [f["name"] for f in sheet["fields"]] and len(rec["points"]) == 3 and "_lacks" not in sheet


def test_all_right_or_no_answer_changes_nothing(tmp_path, monkeypatch):
    for i, lacks in enumerate(([[], [], [], []], None, [[1]], "x", [[], ["a"], [9], [True]])):
        rec, sheet, _a, bought = go(tmp_path / str(i), monkeypatch, lacks, f"SCSELF2{i}")
        assert rec["ready"] and len(rec["fields"]) == 4 == len(sheet["fields"]) and len(bought) == 1


def test_most_pictures_wrong_is_a_fault_said_to_the_painter_once(tmp_path, monkeypatch):
    rec, sheet, asked, bought = go(tmp_path, monkeypatch, [[1], [1], [1, 2], []], "SCSELF3")
    assert len(bought) == 2 and "a bald head" in bought[1] and "not itself" in bought[1] and rec["ready"] and len(rec["fields"]) == 4
