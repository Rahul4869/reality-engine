"""Regression tests for THE ONE COUNT (ideas and story, commit 69602b3a)."""
import datetime as dt
import json

from whatifs import comicidea as CI
from whatifs import comicwrite as CW
from whatifs import core
from whatifs import filmlaws as FL
from whatifs import storyclear as SCL
from whatifs import topickinds as TK
from whatifs import worlds as W


def test_resting_from_rests_weakest_third_not_first_third():
    films = [
        ("power", 900000, dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)),
        ("power", 850000, dt.datetime(2027, 1, 5, tzinfo=dt.timezone.utc)),
        ("power", 800000, dt.datetime(2027, 1, 10, tzinfo=dt.timezone.utc)),
        ("school", 500000, dt.datetime(2027, 1, 12, tzinfo=dt.timezone.utc)),
        ("school", 450000, dt.datetime(2027, 1, 14, tzinfo=dt.timezone.utc)),
        ("school", 400000, dt.datetime(2027, 1, 16, tzinfo=dt.timezone.utc)),
        ("crime", 100, dt.datetime(2027, 1, 18, tzinfo=dt.timezone.utc)),
        ("crime", 200, dt.datetime(2027, 1, 20, tzinfo=dt.timezone.utc)),
        ("crime", 300, dt.datetime(2027, 1, 22, tzinfo=dt.timezone.utc)),
    ]
    rested = W._resting_from(films, dt.datetime(2027, 1, 25, tzinfo=dt.timezone.utc))
    assert list(rested.keys()) == ["crime"], rested


def test_take_fallback_uses_most_recent_occurrence_of_each_world():
    # taken is newest-first: power at 0 (most recent) and 3 (oldest); crime at 1; school at 2
    taken = [{"world": "power"}, {"world": "crime"}, {"world": "school"}, {"world": "power"}]
    waiting = [{"world": "power", "title": "P"}, {"world": "school", "title": "S"}, {"world": "crime", "title": "C"}]
    picked = W.take(waiting, taken)
    assert picked["world"] == "school", picked


def test_advance_worlds_requires_two_consecutive_months_with_same_verdict():
    st = {"month": "2027-01", "world_said": {"power": "take"}, "world_standings": {"power": "take"}}
    TK._advance_worlds(st, {"power": "avoid"}, {}, "2027-02", dt.datetime(2027, 2, 15, tzinfo=dt.timezone.utc))
    assert st["world_standings"]["power"] == "take", st["world_standings"]
    # Second consecutive month saying avoid DOES flip it (caller _advance updates state['month'])
    st["month"] = "2027-02"
    TK._advance_worlds(st, {"power": "avoid"}, {}, "2027-03", dt.datetime(2027, 3, 15, tzinfo=dt.timezone.utc))
    assert st["world_standings"]["power"] == "avoid", st["world_standings"]


def test_field_lines_ignores_stop_words_like_what_if_you():
    got = CI._field_lines(
        [{"title": "What If You Could Breathe Underwater", "wish": "to swim deep"}],
        market=[
            {"title": "What If You Never Slept Again", "views": 500000},
            {"title": "What If You Became A Dog", "views": 800000},
            {"title": "What If You Owned The Moon", "views": 1000000},
        ],
    )
    assert got == [], got


def test_comicidea_retitle_fallback_keeps_pitch(setting):
    setting("WORLDS_ON", "TRUE")
    setting("CLICK_RULES_ON", "TRUE")
    idea = {
        "title": "What If You Stopped Every Earthquake With A Single Bell Today",
        "wish": "to protect the whole city from earthquakes",
        "engine": "hunt", "palette": "warm", "opening": "chase", "ending": "twist",
        "world": "power", "form": "power", "power": True,
        "rule": "one ring stops a quake", "catch": "your hands freeze for an hour",
        "stakes": "your town collapses at dawn", "from": 1,
    }
    def fake_ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        if step == "ideas":
            return json.dumps({"ideas": [idea]})
        if step == "titles":
            return json.dumps({"titles": []})
        return "{}"
    stand, _out = CI.make([{"wish": "to protect the whole city"}], fake_ask)
    assert len(stand) == 1
    assert stand[0].get("pitch"), stand[0]
    assert "one ring stops a quake" in stand[0]["pitch"]


def test_filmlaws_marks_keeps_touch_and_calm_through_read_line():
    assert "touch" in FL.MARKS and "calm" in FL.MARKS
    assert '"touch"' in CW.LINE_FORM and '"calm"' in CW.LINE_FORM
    line = CW.read_line({"say": "This morning the bus left.", "place": "street", "touch": 1, "calm": True})
    assert line.get("touch") == 1 and line.get("calm") is True, line


def test_explains_before_deed_is_case_insensitive():
    assert FL._explains_before_deed({"say": "The rule is simple: touch freezes."}) is True
    assert FL._explains_before_deed({"say": "What happened before was a storm."}) is True
    assert FL._explains_before_deed({"say": "He is Tom, the baker."}) is False


def test_storyclear_ask_matches_sheet_grid():
    assert SCL.ACROSS == 3 and SCL.DOWN == 2
    assert "three beside each other and two below" in SCL.ASK
    assert "three below" not in SCL.ASK


def test_mend_step_passes_title_to_read_spine_for_desc_hook(tmp_path, setting):
    setting("COMIC_DRAWER", "cutout")
    setting("NEXT_FILM_ON", "TRUE")
    from tests.test_comicwrite import spine as base_spine
    sp = base_spine()
    title = "The Singing Kettle"
    bad_sp = dict(sp, title=title, desc_hook=[
        "In this town " + title + " changes every single morning when someone lies out loud.",
        "If he loses his shop tonight then his sister has nowhere left to sleep in winter.",
    ])
    good_sp = dict(sp, title=title, desc_hook=[
        "Every lie in the morning bakery makes a metal pot scream louder across the whole street.",
        "If he loses his shop tonight then his sister has nowhere left to sleep in winter.",
    ])
    calls = []
    def fake_ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        calls.append(1)
        return json.dumps(bad_sp if len(calls) == 1 else good_sp)
    book = CW.Book("T_MEND_TITLE", work=str(tmp_path))
    purse = CW.Purse("T_MEND_TITLE", spent=lambda ep: 0.0, keep=0.0, stop=9999.0)
    out = CW.mend_step(dict(sp, title=title), ["fix rule"], purse, fake_ask, book)
    assert len(calls) == 1 and not out.get("desc_hook"), "a sentence that repeats the title is left out, and the mend is not bought twice for it (RULES 41)"
    out = CW.mend_step(dict(sp, title=title, desc_hook=good_sp["desc_hook"]), ["fix rule"], purse, lambda *a, **k: json.dumps(bad_sp), CW.Book("T_MEND_TITLE2", work=str(tmp_path / "two")))
    assert out["desc_hook"] == good_sp["desc_hook"], "the plot's own two sentences stand"
