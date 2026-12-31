"""K37 (1): an answer cut at its limit gets more room at the same effort first; the effort goes down only when the largest room was cut too, for one day, and never for the steps a film is made from. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import json

import pytest

from whatifs import core, comicwrite as CW, models as M, paintplan as PP

NOW = dt.datetime(2026, 12, 31, 3, 0, tzinfo=dt.timezone.utc)
KEPT = ("telling", "telling_mend", "paint_sheets", "paint_shots", "master_acting")


@pytest.fixture
def claude(monkeypatch, setting):
    """A stand-in for Claude: an answer is whole only with `need` tokens of room, or at an effort in `whole`. -> (the calls paid: (effort, room, words), what it needs)"""
    paid, want = [], {"need": 60000, "whole": ()}
    def say(r, system, prompt, mt, temp, search, ep=None, eff="", fanout=False, task="", **k):
        room = min(M.OUT_CEILING, int(mt) + M.think_cap(task, eff)); paid.append((eff, room, str(prompt)))
        if room < want["need"] and eff not in want["whole"]: raise M.Truncated(f"cut at {room}")
        return '{"ok": true}'
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_claude", say); monkeypatch.setattr(M, "model", lambda r: "clmodel-" + r)
    monkeypatch.setattr("whatifs.governor.monthly_cap_reached", lambda **k: False); monkeypatch.setattr("whatifs.governor.claude_allowed", lambda *a, **k: True)
    monkeypatch.setattr("whatifs.governor.opus_allowed", lambda *a, **k: True); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    setting("EFFORT_OVERRIDES", ""); setting("EFFORT_JUDGE", "high"); setting("EFFORT_CREATIVE", "high"); setting("LEVEL_EXAM_ON", "TRUE")
    return paid, want


def _ask(role="story_reader", step="", mt=4000):
    if step:
        with M.cost_as(step): return M.ask(role, "s", "p", max_tokens=mt)
    return M.ask(role, "s", "p", max_tokens=mt)


def _rooms(paid): return [r for _e, r, _p in paid]
def _efforts(paid): return [e for e, _r, _p in paid]


def test_a_cut_answer_gets_more_room_at_the_same_effort_up_to_the_ceiling(claude):
    paid, want = claude; want["need"] = M.OUT_CEILING
    assert _ask() == {"ok": True}
    assert set(_efforts(paid)) == {"high"} and _rooms(paid) == sorted(set(_rooms(paid))) and _rooms(paid)[-1] == M.OUT_CEILING, _rooms(paid)
    assert all(M.TIGHT_NOTE not in p for _e, _r, p in paid)      # nobody is told to think shorter while there is room
    assert M.effort_for("story_reader", "judge") == "high"


def test_the_role_then_starts_with_that_room(claude):
    paid, want = claude; want["need"] = 30000
    _ask(); whole = _rooms(paid)[-1]; del paid[:]
    _ask(); assert _rooms(paid) == [whole] and _efforts(paid) == ["high"]


def test_the_effort_goes_down_only_when_the_largest_room_was_cut_and_for_one_day(claude):
    paid, want = claude; want.update(need=10 ** 9, whole=("medium",))
    assert _ask() == {"ok": True}
    assert _efforts(paid)[-1] == "medium" and set(_efforts(paid)[:-1]) == {"high"} and _rooms(paid)[-2] == M.OUT_CEILING, list(zip(_efforts(paid), _rooms(paid)))
    at = core.now_utc()
    assert M.effort_for("story_reader", "judge", now=at + dt.timedelta(hours=23)) == "medium"
    assert M.effort_for("story_reader", "judge", now=at + dt.timedelta(hours=25)) == "high"      # one day, not seven


@pytest.mark.parametrize("step", KEPT)
def test_never_lower_for_the_steps_a_film_is_made_from(claude, step):
    paid, want = claude; want["need"] = 10 ** 9
    with pytest.raises(RuntimeError): _ask(step=step)
    assert set(_efforts(paid)) == {"high"} and _rooms(paid)[-1] == M.OUT_CEILING, (step, list(zip(_efforts(paid), _rooms(paid))))
    core.set_setting("EFFORT_CUT", json.dumps({"story_reader": {"low": {"high": core.iso()}}}))      # another step of the same role was lowered today
    assert M.effort_for("story_reader", "judge") == "medium"
    with M.cost_as(step): assert M.effort_for("story_reader", "judge") == "high"


def test_the_thumbnails_idea_is_asked_at_its_full_effort(monkeypatch):
    from whatifs import loudcover as LC
    heard = []
    monkeypatch.setattr(M, "ask", lambda *a, **k: heard.append(M.keeps_effort()) or {"ideas": []})
    LC.ideas({"id": "EPK37", "title": "What If You Could Fly"}, {"title": "What If You Could Fly", "lines": [{"say": "I flew.", "seen": "a man flies"}]})
    assert heard == [True] and not M.keeps_effort()


@pytest.mark.parametrize("old", [{"high": {"n": 2, "at": "2026-12-25T10:00:00Z"}}, {"high": 2}, {"high": 1, "room": 2}])
def test_an_entry_of_the_old_form_means_room_not_less_effort(claude, old):
    paid, want = claude; want["need"] = 30000
    core.set_setting("EFFORT_CUT", json.dumps({"story_reader": old}))
    assert M.effort_for("story_reader", "judge", now=NOW) == "high"
    assert _ask() == {"ok": True} and len(paid) == 1 and _rooms(paid)[0] >= 30000 and _efforts(paid) == ["high"], list(zip(_efforts(paid), _rooms(paid)))


def test_money_that_holds_no_more_room_lowers_nothing_and_asks_no_larger(claude, monkeypatch):
    paid, want = claude; want["need"] = 10 ** 9
    monkeypatch.setattr(M, "ROOM_GATE", lambda out: out <= 20000)
    with pytest.raises(RuntimeError): _ask(mt=4000)
    assert max(_rooms(paid)) <= 20000 and set(_efforts(paid)) == {"high"}, list(zip(_efforts(paid), _rooms(paid)))
    assert M.effort_for("story_reader", "judge") == "high"


def test_the_exam_switch_off_does_not_bring_the_lower_effort_back(claude, setting):
    paid, want = claude; want["need"] = 30000; setting("LEVEL_EXAM_ON", "FALSE")
    assert _ask() == {"ok": True} and set(_efforts(paid)) == {"high"} and _rooms(paid)[-1] >= 30000


def test_the_painted_planners_direct_call_stands_under_the_films_money_stop(monkeypatch):
    seen = []
    def ask(role, prompt, **k): seen.append(M.ROOM_GATE); return {"ok": 1}
    purse = CW.Purse("EPK37P", spent=lambda ep: 0.0, keep=0.0, stop=300.0)
    PP._PaintPurse(purse).call(ask, PP.SHOTS_STEP, "s", "p")
    assert seen[0] is not None and seen[0](1000) and not seen[0](10 ** 7) and M.ROOM_GATE is None


def test_an_order_at_half_price_starts_with_the_roles_room_too(claude, monkeypatch, setting):
    setting("BATCH_ON", "TRUE"); monkeypatch.setattr("whatifs.governor.fits", lambda *a, **k: True)
    core.set_setting("EFFORT_CUT", json.dumps({"story_writer": {"wide": 48000}}))
    group = []
    with pytest.raises(M.BatchLater): M.ask_batch("story_writer", "sys", "words", max_tokens=6000, later=True, slot="k37|a", group=group)
    assert group[0]["body"]["max_tokens"] == 48000 and group[0]["key"].endswith("k37|a")
