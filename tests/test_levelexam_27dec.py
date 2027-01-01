"""27 Dec 2026: THE LEVEL EXAM tests (whatifs/levelexam.py and minimal seams in models.py / core.py). Plain ASCII, WI_FAKE=1, no network, no external files."""
from __future__ import annotations

import base64
import datetime as dt
import io
import json

import pytest
from PIL import Image

from whatifs import core, governor as G, levelexam as LE, models as M, notify as NT


def _good_reader_caller(good_count: int, usd: float = 0.01):
    """Returns a fake reader caller that answers good_count of 8 pairs correctly and charges usd per call."""
    calls = []

    def call(exam_role, cand, system, prompt, images=None):
        idx = sum(1 for c in calls if c["model"] == cand["model"])
        calls.append({"role": exam_role, "model": cand["model"], "effort": cand["effort"], "idx": idx})
        pair = LE.READER_PAIRS[idx % len(LE.READER_PAIRS)]
        want = pair["good_slot"]
        wrong = "B" if want == "A" else "A"
        pick = want if idx < good_count else wrong
        return json.dumps({"better": pick, "why": "checked"}), usd

    return call, calls


def _own_right(prompt):
    """1 Jan 2027: the ten pairs on our own painting, all seen (their own tests: tests/test_watchers_1jan.py)."""
    bad = next(p["bad"] for p in LE.OWN_PAIRS if LE.own_prompt(p)[1] == prompt); return json.dumps({x: "broken" if x == bad else "fine" for x in "AB"})


def _good_judge_caller(good_count: int, usd: float = 0.01):
    """Returns a fake judge caller that checks two valid PNG images and answers good_count of 8 pairs right."""
    calls = []

    def call(exam_role, cand, system, prompt, images=None):
        assert images and len(images) == 2
        if prompt.startswith("OWN PAINTING"): return _own_right(prompt), usd
        for mime, b64 in images:
            assert mime == "image/png"
            im = Image.open(io.BytesIO(base64.b64decode(b64)))
            assert im.size == (320, 180)
        idx = sum(1 for c in calls if c["model"] == cand["model"])
        calls.append({"role": exam_role, "model": cand["model"], "idx": idx})
        pair = LE.JUDGE_PAIRS[idx % len(LE.JUDGE_PAIRS)]
        want = pair["good_slot"]
        wrong = "B" if want == "A" else "A"
        pick = want if idx < good_count else wrong
        return json.dumps({"better": pick, "fault": "checked"}), usd

    return call, calls


def _sample_writer_paper(good: bool = True) -> dict:
    """A compact paper exercised against whatifs/filmlaws.py directly."""
    if not good:
        return {"lines": [{"say": "Nothing happens here.", "who": "narrator", "place": "room"}]}
    lines = [
        {"say": "What if every clock ran backwards?", "who": "narrator", "place": "station", "in_picture": ["Mira", "Guard"], "to_hero": "Guard", "opening": "impossible", "loss": 9},
        {"say": "The station clock ticks back as coffee rises.", "who": "Mira", "place": "station", "in_picture": ["Mira", "Guard"], "opening": "proof", "find": "iron key"},
        {"say": "Can Mira save her sister before eight?", "who": "narrator", "place": "platform", "in_picture": ["Mira"], "opening": "question"},
        {"say": "She grabs the iron key and runs.", "who": "Mira", "place": "street", "in_picture": ["Mira"], "decides": True, "paid_from": "iron key", "climax": True, "answer": True, "story_end": True},
        {"say": "Would you hold the key or let go?", "who": "narrator", "place": "street", "in_picture": ["Mira"]},
    ]
    return {"lines": lines}


def test_defaults_and_exam_suites_have_at_least_eight_pairs_and_pil_images():
    assert core.DEFAULTS["LEVEL_EXAM_ON"][0] == "TRUE"
    assert core.DEFAULTS["LEVEL_EXAM_INR"][0] == "40"
    assert LE.on() is True and LE.cap_inr() == 40.0
    assert len(LE.READER_PAIRS) >= 8
    assert len(LE.JUDGE_PAIRS) >= 8
    assert sum(1 for p in LE.READER_PAIRS if p["good_slot"] == "A") >= 3
    assert sum(1 for p in LE.READER_PAIRS if p["good_slot"] == "B") >= 3
    for p in LE.JUDGE_PAIRS:
        gb, bb = LE.draw_judge_pair(p["id"])
        assert gb != bb and len(gb) > 200 and len(bb) > 200
        g_img = Image.open(io.BytesIO(gb))
        b_img = Image.open(io.BytesIO(bb))
        assert g_img.size == (320, 180) and b_img.size == (320, 180)
    s_good, f_good = LE.score_writer_reply(_sample_writer_paper(True), kind="long")
    s_bad, f_bad = LE.score_writer_reply(_sample_writer_paper(False), kind="long")
    assert s_good > s_bad and len(f_bad) > len(f_good)


def test_worse_new_version_stays_out():
    cur = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-4", "effort": "high"}
    cand = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-5", "effort": "high"}
    scores = {"clmodel-sonnet-4": 7, "clmodel-sonnet-5": 4}
    counts = {}

    def caller(exam_role, c, system, prompt, images=None):
        idx = counts.get(c["model"], 0)
        counts[c["model"]] = idx + 1
        pair = LE.READER_PAIRS[idx]
        pick = pair["good_slot"] if idx < scores[c["model"]] else ("B" if pair["good_slot"] == "A" else "A")
        return json.dumps({"better": pick, "why": "ok"}), 0.005

    res = LE.examine("story_reader", cur, cand, caller=caller)
    assert res["decision"] == "keep" and res["passed"] is False
    assert res["winner"]["model"] == "clmodel-sonnet-4"
    assert res["score"] == 4 and res["cur_score"] == 7


def test_better_new_version_goes_in_and_equal_score_also_goes_in():
    cur = {"provider": "g", "slot": "gem_pro", "model": "gmodel-2.5-pro", "effort": ""}
    cand_better = {"provider": "g", "slot": "gem_pro", "model": "gmodel-3.0-pro", "effort": ""}
    cand_equal = {"provider": "g", "slot": "gem_pro", "model": "gmodel-3.1-pro", "effort": ""}
    scores = {"gmodel-2.5-pro": 6, "gmodel-3.0-pro": 8, "gmodel-3.1-pro": 6}
    counts = {}

    def caller(exam_role, c, system, prompt, images=None):
        assert images and len(images) == 2
        if prompt.startswith("OWN PAINTING"): return _own_right(prompt), 0.005
        idx = counts.get(c["model"], 0)
        counts[c["model"]] = idx + 1
        pair = LE.JUDGE_PAIRS[idx]
        pick = pair["good_slot"] if idx < scores[c["model"]] else ("B" if pair["good_slot"] == "A" else "A")
        return json.dumps({"better": pick, "fault": "ok"}), 0.005

    r1 = LE.examine("film_judge", cur, cand_better, caller=caller)
    assert r1["decision"] == "promote" and r1["passed"] is True
    assert r1["winner"]["model"] == "gmodel-3.0-pro"
    assert r1["score"] == 8 and r1["cur_score"] == 6

    r2 = LE.examine("film_judge", cur, cand_equal, caller=caller)
    assert r2["decision"] == "promote" and r2["passed"] is True
    assert r2["winner"]["model"] == "gmodel-3.1-pro"


def test_vanished_model_is_replaced_by_next_vendor_that_passes():
    gone_r = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-gone", "effort": "high"}
    weak_r = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-weak", "effort": "high"}
    pass_g = {"provider": "g", "slot": "gem_pro", "model": "gmodel-3.0-pro", "effort": ""}
    scores = {"clmodel-sonnet-weak": 3, "gmodel-3.0-pro": 7}
    counts = {}

    def r_caller(exam_role, c, system, prompt, images=None):
        idx = counts.get(c["model"], 0)
        counts[c["model"]] = idx + 1
        pair = LE.READER_PAIRS[idx]
        pick = pair["good_slot"] if idx < scores[c["model"]] else ("B" if pair["good_slot"] == "A" else "A")
        return json.dumps({"better": pick, "why": "ok"}), 0.005

    res = LE.replace_vanished("story_reader", gone_r, [weak_r, pass_g], caller=r_caller)
    assert res["decision"] == "promote" and res["passed"] is True
    assert res["winner"]["provider"] == "g" and res["winner"]["model"] == "gmodel-3.0-pro"
    ch = M.chain_for("story_reader")
    assert ch[0] == ("g", "gem_pro")


def test_same_candidate_is_not_examined_twice():
    cur = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-4", "effort": "high"}
    cand = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-5", "effort": "high"}
    caller, calls = _good_reader_caller(8, usd=0.005)

    r1 = LE.examine("story_reader", cur, cand, caller=caller)
    n1 = len(calls)
    assert r1["examined"] is True and r1["passed"] is True and n1 == 16

    r2 = LE.examine("story_reader", cur, cand, caller=caller)
    assert r2["cached"] is True and r2["examined"] is False and r2["passed"] is True
    assert len(calls) == n1


def test_money_stop_holds_and_exam_cost_is_booked(setting):
    setting("LEVEL_EXAM_INR", "40")
    setting("USD_INR", "100")
    cur = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-4", "effort": "high"}
    cand = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-5", "effort": "high"}
    caller, calls = _good_reader_caller(8, usd=0.10)

    before_spend = core.month_spend()
    res = LE.examine("story_reader", cur, cand, caller=caller)
    core.flush_costs()
    after_spend = core.month_spend()

    assert res["decision"] == "keep" and res["reason"] == "budget_stop"
    assert res["winner"]["model"] == "clmodel-sonnet-4"
    assert len(calls) == 4
    assert round(after_spend - before_spend, 2) == 40.0
    cost_rows = [r for r in core.store().rows("Cost_Log") if r.get("item") == "level_exam"]
    assert len(cost_rows) == 4 and sum(float(r["inr"]) for r in cost_rows) == 40.0


def test_no_room_or_begun_film_money_means_no_exam(monkeypatch):
    cur = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-4", "effort": "high"}
    cand = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-5", "effort": "high"}
    caller, calls = _good_reader_caller(8, usd=0.005)

    monkeypatch.setattr(G, "monthly_cap_reached", lambda **k: False)
    monkeypatch.setattr(G, "film_room_inr", lambda **k: 10.0)
    r1 = LE.examine("story_reader", cur, cand, caller=caller)
    assert r1["decision"] == "keep" and r1["reason"] == "no_room" and r1["winner"]["model"] == "clmodel-sonnet-4"
    assert len(calls) == 0

    monkeypatch.setattr(G, "monthly_cap_reached", lambda **k: True)
    r2 = LE.examine("story_reader", cur, cand, caller=caller)
    assert r2["decision"] == "keep" and r2["reason"] == "no_room" and r2["winner"]["model"] == "clmodel-sonnet-4"
    assert len(calls) == 0


def test_broken_exam_changes_nothing():
    cur = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-4", "effort": "high"}
    cand = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-5", "effort": "high"}

    def boom(*a, **k):
        raise RuntimeError("exam provider exploded")

    res = LE.examine("story_reader", cur, cand, caller=boom)
    assert res["decision"] == "keep" and res["reason"] == "exam_error"
    assert res["winner"]["model"] == "clmodel-sonnet-4"

    old = {"sonnet": {"role": "sonnet", "provider": "anthropic", "model": "clmodel-sonnet-4"}}
    chosen = {"sonnet": "clmodel-sonnet-5"}
    gated = LE.gate_models(old, chosen, caller=boom)
    assert gated["sonnet"] == "clmodel-sonnet-4"


def test_room_before_effort_when_answer_is_cut(monkeypatch, setting):
    setting("EFFORT_OVERRIDES", "")
    setting("EFFORT_CREATIVE", "high")
    setting("LEVEL_EXAM_ON", "TRUE")
    seen = []

    def fake_claude(role, system, prompt, mt, temp, search, ep=None, eff="", fanout=False, task="", **k):
        think = M.think_cap(task, eff)
        room = min(M.OUT_CEILING, int(mt) + think)
        seen.append((eff, mt, room))
        if room < 60000:
            raise M.Truncated(f"cut at {room}")
        return '{"ok": true}'

    monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(M, "_claude", fake_claude)
    monkeypatch.setattr(M, "model", lambda r: "clmodel-opus-5")
    monkeypatch.setattr(G, "monthly_cap_reached", lambda **k: False)
    monkeypatch.setattr(G, "claude_allowed", lambda: True)
    monkeypatch.setattr(G, "opus_allowed", lambda: True)
    monkeypatch.setattr(M.time, "sleep", lambda s: None)

    out = M.ask("story_writer", "sys", "prompt", max_tokens=16000)
    assert out == {"ok": True}
    assert [e for e, _, _ in seen] == ["high", "high"]
    assert [r for _, _, r in seen] == [32000, 64000]      # once, with room enough: each cut answer is paid
    assert M.effort_for("story_writer", "creative") == "high"

    seen.clear()

    def always_cut_high(role, system, prompt, mt, temp, search, ep=None, eff="", fanout=False, task="", **k):
        think = M.think_cap(task, eff)
        room = min(M.OUT_CEILING, int(mt) + think)
        seen.append((eff, room))
        if eff == "high":
            raise M.Truncated(f"cut at {room}")
        return '{"ok": true}'

    monkeypatch.setattr(M, "_claude", always_cut_high)
    setting("EFFORT_CUT", "")      # K37: the first part taught the role its room; this part begins without that lesson
    assert M.ask("story_writer", "sys", "prompt", max_tokens=16000) == {"ok": True}
    assert seen[0] == ("high", 32000) and any(e == "high" and r == 64000 for e, r in seen) and seen[-1][0] == "medium"
    assert M.ask("story_writer", "sys", "prompt", max_tokens=16000) == {"ok": True}
    assert M.effort_for("story_writer", "creative") == "medium"


def test_effort_comes_back_after_one_day_by_itself(setting):
    setting("EFFORT_OVERRIDES", "")
    setting("EFFORT_CREATIVE", "high")
    setting("LEVEL_EXAM_ON", "TRUE")
    day0 = dt.datetime(2026, 12, 27, 10, 0, tzinfo=dt.timezone.utc)

    M._cut("story_writer", "high", now=day0)      # K37: an answer was cut with the largest room: lower for one day, not seven
    assert M.effort_for("story_writer", "creative", now=day0 + dt.timedelta(hours=1)) == "medium"
    assert M.effort_for("story_writer", "creative", now=day0 + dt.timedelta(hours=23)) == "medium"
    assert M.effort_for("story_writer", "creative", now=day0 + dt.timedelta(days=1)) == "high"


def test_owner_is_told_once_and_not_every_day(monkeypatch, setting):
    setting("EFFORT_OVERRIDES", "")
    setting("EFFORT_CREATIVE", "high")
    sent = []
    monkeypatch.setattr(NT, "send", lambda kind, text, **k: (sent.append((kind, text, k.get("dedupe_key"))), "A1")[1])

    cur = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-4", "effort": "high"}
    cand = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-5", "effort": "high"}
    caller, _ = _good_reader_caller(8, usd=0.005)
    d1 = dt.datetime(2026, 12, 27, 9, 0, tzinfo=dt.timezone.utc)
    d2 = dt.datetime(2026, 12, 28, 9, 0, tzinfo=dt.timezone.utc)
    d3 = dt.datetime(2026, 12, 29, 9, 0, tzinfo=dt.timezone.utc)

    LE.examine("story_reader", cur, cand, caller=caller, now=d1)
    LE.examine("story_reader", cur, cand, caller=caller, now=d2)
    LE.examine("story_reader", cur, cand, caller=caller, now=d3)
    exam_notices = [x for x in sent if "clmodel-sonnet-5" in x[1]]
    assert len(exam_notices) == 1

    LE.tell_effort_lowered("story_writer", "high", "medium")
    LE.tell_effort_lowered("story_writer", "high", "medium")
    eff_notices = [x for x in sent if "effort was lowered" in x[1]]
    assert len(eff_notices) == 1


def test_switch_off_skips_exam(setting):
    setting("LEVEL_EXAM_ON", "FALSE")
    cur = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-4", "effort": "high"}
    cand = {"provider": "c", "slot": "sonnet", "model": "clmodel-sonnet-5", "effort": "high"}
    caller, calls = _good_reader_caller(0, usd=0.005)
    res = LE.examine("story_reader", cur, cand, caller=caller)
    assert res["decision"] == "skip" and res["reason"] == "exam_off" and len(calls) == 0


def test_more_room_is_asked_for_only_when_the_films_stop_holds_the_cut_answer_and_the_new_one(monkeypatch, setting):
    from whatifs import comicwrite as CW, models as M
    setting("LEVEL_EXAM_ON", "TRUE"); asked = []
    def ask(role, prompt, **k): asked.append((M.ROOM_GATE(20000), M.ROOM_GATE(10 ** 7))); return {"ok": 1}
    step = next(iter(CW.STEP_INR))
    assert CW.Purse("EPROOM", spent=lambda ep: 0.0, keep=0.0, stop=5000.0).call(ask, step, "s", "p") == {"ok": 1}
    assert asked == [(True, False)] and M.ROOM_GATE is None      # nobody else's calls are guarded by this film's stop


def test_a_model_that_is_gone_is_followed_by_its_own_successor_when_no_money_is_left_for_an_exam(monkeypatch, setting):
    from whatifs import levelexam as LE
    setting("LEVEL_EXAM_ON", "TRUE"); monkeypatch.setattr(LE, "free_room_inr", lambda now=None: 0.0)
    slot = next(s for s in LE.SLOT_TO_ROLE)
    got = LE.gate_models({slot: {"model": "old-1"}}, {slot: "new-2"}, dead=(slot,))
    assert got[slot] == "new-2"
    assert LE.gate_models({slot: {"model": "old-1"}}, {slot: "new-2"})[slot] == "old-1"      # not gone and not examined: the old one stays
