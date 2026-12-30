"""THE WORDS ON A SHORT (27 Dec 2026): a scene Short's hook and title come from ONE small call of the film's
writer (the comicwrite road: purse + ask_read retry + fake), picked by code law, else the film's wish shortened.
Offline, WI_FAKE=1, fake writers only, no net."""
import json
import os

import pytest

from whatifs import clickrules as CK, comicfilm as CF, core, fakes as FAKES, governor as G, models as M, scenecut as SC
from tests.test_sceneshort_27dec import _rich_film

LID = "SC20261225090000"
LONG = "What if every lie turned into a brick?"
WISH = "every lie you told drops a brick on your boss"
GOOD = "YOUR LIE DROPS A REAL BRICK"
GOOD2 = "EVERY LIE DROPS A BRICK"
GOOD_TITLE = "Bricks fell on his boss's shoes"
CTX = {"wish": WISH, "seen": "hero jumps as a red brick drops on the kitchen table",
       "short_text": "A red brick drops straight out of his pocket onto the table! Two more bricks smash the chair.",
       "persons": ("hero", "nina"), "title": GOOD_TITLE, "recent": ("YOUR TEA TURNS INTO GOLD",)}


def _film():
    script, voice = _rich_film()
    script["wish"] = WISH
    script["title"] = LONG
    c = SC.pick_scenes(script, voice, n=3)[0]
    return script, voice, c


def _fake(reply):
    calls = []

    def ask(role, prompt, **kw):
        calls.append({"role": role, "prompt": prompt, **kw})
        return reply() if callable(reply) else reply

    return ask, calls


def _rich(monkeypatch):
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))


# ------------------------------------------------------------------ the law, pure
def test_good_hook_passes_and_each_broken_law_fails():
    assert SC.hook_faults(GOOD, **CTX) == []
    cases = [
        ("WATCH THIS HAPPEN", {}, "stock"),
        ("ONE IMPOSSIBLE MOMENT", {}, "stock"),
        ("YOUR LIE DROPS A REAL BRICK NOW TODAY", {}, "words"),
        ("BRICKS FALL ON THE DESK NOW", {}, "person"),
        ("YOUR BRICK IS ON THE TABLE", {}, "deed"),
        ("YOUR ELEPHANT FLIES OVER PARIS", {}, "names"),
        ("WHO POURS YOUR TEA?", {"seen": "the cat pours your tea at the kitchen table", "persons": ("cat",)}, "question"),
        ("YOUR LIE DROPS A REAL BRICK", {"title": "Your lie drops a real brick"}, "title"),
        ("YOUR LIE DROPS A REAL BRICK", {"recent": (GOOD,)}, "recent"),
        ("YOUR KETTLE MOVES ACROSS", {"wish": "your kettle moves across the room",
                                      "outside_text": "Then your kettle moves across the room quietly.", "seen": "a kettle sits still"}, "quote"),
    ]
    for hook, over, word in cases:
        faults = SC.hook_faults(hook, **{**CTX, **over})
        assert faults and any(word in f for f in faults), (hook, faults)


def test_a_question_the_picture_does_not_answer_is_no_fault():
    faults = SC.hook_faults("WHO CATCHES YOUR FALLING BRICK?", wish="your falling brick drops on the boss",
                            seen="a cat pours tea in the kitchen", short_text="the cat pours tea",
                            persons=("cat",), title="Tea time at the kitchen table", recent=())
    assert not any("question" in f for f in faults), faults


# ------------------------------------------------------------------ one writer call, prompt, pick
def test_one_writer_call_gets_wish_lines_and_first_two_seconds(monkeypatch):
    _rich(monkeypatch)
    script, voice, c = _film()
    seen = SC._seen_people(script, voice, c)[0]
    assert seen and ("hero" in seen.lower() or "nina" in seen.lower())
    ask, calls = _fake({"hooks": ["WATCH THIS HAPPEN", GOOD, GOOD2],
                        "titles": ["x" * 61, GOOD_TITLE, "Another brick story for the boss"]})
    got = SC.hook_words(script, voice, c, LID, long_title=LONG, ask=ask)
    assert len(calls) == 1 and calls[0]["role"] == "story_writer" and calls[0]["episode"] == LID and calls[0].get("step") == "hookwords"
    assert WISH in calls[0]["prompt"] and seen in calls[0]["prompt"]
    for k in range(c["i"], c["j"] + 1):
        assert script["lines"][k]["say"] in calls[0]["prompt"]
    assert got["hook"] == GOOD and got["title"] == GOOD_TITLE and got["words_by"] == "writer"
    assert len(got["title"]) <= 60 and got["title"] != LONG
    assert set(got["hook"].lower().split()) != set(got["title"].lower().split())


def test_the_comicwrite_retry_habit_one_more_try_on_an_unreadable_reply(monkeypatch):
    _rich(monkeypatch)
    script, voice, c = _film()
    replies = [{"ok": True}, {"hooks": [GOOD, GOOD2, GOOD], "titles": [GOOD_TITLE, GOOD_TITLE, GOOD_TITLE]}]
    ask, calls = _fake(lambda: replies.pop(0))
    got = SC.hook_words(script, voice, c, LID, long_title=LONG, ask=ask)
    assert len(calls) == 2 and "COULD NOT BE USED" in calls[1]["prompt"]
    assert got["hook"] == GOOD and got["words_by"] == "writer"


def test_default_road_is_the_writers_own_fake_key(monkeypatch):
    _rich(monkeypatch)
    script, voice, c = _film()
    seen_keys = []

    def fake_ask(role, system, prompt, **kw):
        seen_keys.append((role, kw.get("fake_key"), kw.get("episode")))
        return {"hooks": [GOOD, GOOD2, GOOD], "titles": [GOOD_TITLE, GOOD_TITLE, GOOD_TITLE]}

    monkeypatch.setattr(M, "ask", fake_ask)
    got = SC.hook_words(script, voice, c, LID, long_title=LONG)
    assert seen_keys == [("story_writer", "comic_hookwords", LID)]
    assert got["hook"] == GOOD


def test_the_offline_fake_writer_answers_three_each_and_one_passes_the_law():
    prompt = ("THE FILM'S WISH (one line): " + WISH + "\nTHE SHORT'S LINES:\nRed brick drops on the table.\n"
              "SEEN IN ITS FIRST TWO SECONDS: hero jumps as a red brick drops on the table\n")
    d = json.loads(FAKES.fake_reply("comic_hookwords", prompt))
    assert len(d["hooks"]) == 3 and len(d["titles"]) == 3 and all(len(t) <= 60 for t in d["titles"])
    assert any(SC.hook_faults(h, **CTX) == [] for h in d["hooks"]), d["hooks"]


# ------------------------------------------------------------------ fallback: the wish, never stock
def _away(monkeypatch):
    _rich(monkeypatch)
    script, voice, c = _film()
    script["wish"] = "nobody could move a single muscle in the room"
    return script, voice, c


def test_writer_away_falls_back_to_the_wish_shortened(monkeypatch):
    script, voice, c = _away(monkeypatch)
    ask, calls = _fake(lambda: (_ for _ in ()).throw(RuntimeError("seller is away right now")))
    got = SC.hook_words(script, voice, c, LID, long_title=LONG, ask=ask)
    assert calls and got["words_by"] == "wish"
    assert got["hook"] == "NOBODY COULD MOVE A SINGLE MUSCLE"
    assert 2 <= len(got["hook"].split()) <= 6 and len(got["title"]) <= 60 and got["title"] != LONG


def test_all_three_breaking_the_law_falls_back_to_the_wish(monkeypatch):
    script, voice, c = _away(monkeypatch)
    ask, _calls = _fake({"hooks": ["WATCH THIS HAPPEN", "ONE IMPOSSIBLE MOMENT", "WHAT IS THIS?"],
                         "titles": [LONG, "y" * 61, LONG]})
    got = SC.hook_words(script, voice, c, LID, long_title=LONG, ask=ask)
    assert got["words_by"] == "wish" and got["hook"] == "NOBODY COULD MOVE A SINGLE MUSCLE"
    assert len(got["title"]) <= 60 and got["title"] != LONG and "(one moment)" not in got["title"].lower()


def test_no_money_in_the_films_purse_and_no_month_room_mean_no_call(monkeypatch):
    script, voice, c = _away(monkeypatch)
    ask, calls = _fake({"hooks": [GOOD], "titles": [GOOD_TITLE]})
    monkeypatch.setattr(CF, "_had", lambda fid: 10 ** 9)
    got = SC.hook_words(script, voice, c, LID, long_title=LONG, ask=ask)
    assert calls == [] and got["words_by"] == "wish"
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "the month is spent"))
    got = SC.hook_words(script, voice, c, LID, long_title=LONG, ask=ask)
    assert calls == [] and got["words_by"] == "wish"


def test_the_switch_off_means_the_wish_and_no_call(setting, monkeypatch):
    _rich(monkeypatch)
    setting("SCENE_HOOKWORDS_ON", "FALSE")
    script, voice, c = _film()
    ask, calls = _fake({"hooks": [GOOD], "titles": [GOOD_TITLE]})
    got = SC.hook_words(script, voice, c, LID, long_title=LONG, ask=ask)
    assert calls == [] and got["words_by"] == "wish" and got["hook"] == "EVERY LIE YOU TOLD DROPS"
    assert "SCENE_HOOKWORDS_ON" in core.DEFAULTS


# ------------------------------------------------------------------ last ten hooks
def test_a_recent_hook_is_passed_over_and_only_the_last_ten_are_kept(monkeypatch):
    _rich(monkeypatch)
    script, voice, c = _film()
    ask, _calls = _fake({"hooks": [GOOD, GOOD2, GOOD], "titles": [GOOD_TITLE, GOOD_TITLE, GOOD_TITLE]})
    got = SC.hook_words(script, voice, c, LID, long_title=LONG, ask=ask, recent=(GOOD,))
    assert got["hook"] == GOOD2
    made = [{"ep": f"SH{i}", "about": {"hook": f"HOOK NUMBER {i} WORDS HERE"}} for i in range(12)]
    core.store().append("Stories", [{"ts": core.iso(core.now_utc()), "id": LID, "kind": SC.KIND, "json": json.dumps({"made": made})}])
    recent = SC.recent_hooks()
    assert len(recent) == 10 and set(recent) == {f"HOOK NUMBER {i} WORDS HERE" for i in range(2, 12)}


# ------------------------------------------------------------------ stock gone, first frame
def test_no_stock_words_left_in_the_code():
    src = open(os.path.join(os.path.dirname(__file__), "..", "whatifs", "scenecut.py"), encoding="utf-8").read().upper()
    for stock in ("WATCH THIS HAPPEN", "ONE IMPOSSIBLE MOMENT", "(ONE MOMENT)"):
        assert stock not in src, stock
    script, voice, c = _film()
    hook = SC._premise_hook(script, script["lines"], c["i"], c["j"], 0)
    assert hook and hook not in ("WATCH THIS HAPPEN", "ONE IMPOSSIBLE MOMENT")
    assert "(one moment)" not in SC._clean_title("", LONG, "").lower()
    assert "(one moment)" not in SC.title_of(LONG, {"question": ""}).lower()


def test_the_same_hook_stands_big_in_the_safe_middle(tmp_path):
    png = str(tmp_path / "hook.png")
    text, box = SC.hook_overlay(GOOD, png)
    assert text == GOOD and os.path.isfile(png)
    assert CK.upright_faults(SC.SIZE, [("the hook", box)]) == []
    assert box[0] >= SC.RIGHT and box[2] <= SC.SIZE[0] - SC.RIGHT
    assert box[1] >= CK.UPRIGHT_BAND[0] and box[3] <= CK.UPRIGHT_BAND[1]
    assert box[3] - box[1] >= 64 and box[2] - box[0] >= 320      # readable on a phone, not a caption whisper
    assert SC.HOOK_S == 2.5
