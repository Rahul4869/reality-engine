"""STAGE 1 - A WHOLE form-D Short, offline: the real run (shorts2.run) takes one premise from the writer to a made file - the script gate, the
voice, the paced plan, every picture and every clip through the sellers' door, the finished file's gate - and the month counts it. This is the
proof the stage's switch (STAGE1_FORM_D_ON) waits for: form D can be made whole. Fake mode, no keys, no network."""
import json
from whatifs import core, formats as FMT, governor as G, looks as LK, sellers as SL, shortab as AB, shorts2 as SH
from tests.test_s1d_clips import _d_run
from tests.test_s1d_look import _rows


def test_a_whole_form_d_short_is_made_offline(monkeypatch, tmp_path, setting):
    _d_run(monkeypatch, tmp_path, setting)
    door = SL.buy; bought = []; plans = []; share = []; planner = SH.plan
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        bought.append({"kind": kind, "refs": len(list(refs)), "start": bool(start)}); return door(kind, text, ep, path, start=start, refs=refs, voice=voice, seed=seed)
    def plan(*a, **k): share.append(G.d_clip_s()); plans.append(planner(*a, **k)); return plans[-1]
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(SH, "plan", plan)
    from whatifs import filmjudge as FJ; from tests.s1j_kit import GOOD
    monkeypatch.setattr(FJ, "measures", lambda path, script="": dict(GOOD))      # MOVED BY DESK B1b: the stand-in pictures are plain (ffmpeg sees 3.28 cuts per 10 s in a third, the judge's gate wants 3.5) - the judge's free gates are asked in run() now; their own tests: tests/test_b1b_second_look.py
    before = SH.made_this_month()
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHDWHOLE")
    assert r["ok"] and r["status"] == "MADE" and r["format"] == "D" and r["file"], r
    lo, hi = FMT.short_len("D"); assert lo <= float(r["sec"]) <= hi, r["sec"]                       # the form's own length
    row = [x for x in core.store().rows("Specials") if x.get("id") == "SHDWHOLE"][-1]
    assert SH._made(row) and SH.made_this_month() == before + 1                                     # the month counts it once
    # the plan the Short was made of keeps the form's pace (D6), and is the one plan of the run
    assert len(plans) == 1 and AB.pace_report(plans[0], "D")["in_pace"], AB.pace_report(plans[0], "D")
    # every picture and every clip came through the sellers' door, in the kinds the cells name (D5, D7)
    pics = [b for b in bought if b["kind"].startswith("pic_")]; clips = [b for b in bought if b["kind"].startswith("clip_")]
    assert pics and clips and len(pics) + len(clips) == len(bought), bought
    assert {b["kind"] for b in pics} <= {"pic_google", LK.plain_kind()} and {b["kind"] for b in clips} == {LK.clip_kind()}, bought
    assert [b for b in pics if b["refs"]] and all(b["refs"] <= 1 for b in pics)                     # the figure's sheet rides with a figure shot, and only it
    assert all(b["start"] for b in clips) and not any(b["start"] for b in pics)                     # a clip starts on its own picture
    # form D's OWN rule (P1: core.py's SHORT_OPEN_S and SHORT_OPEN_FLOOR, shortab.plan): every shot that starts in the opening is a clip, never fewer than the floor's; a clip AFTER the
    # opening only inside the seconds the month gives this form (governor.d_clip_s). THE CALENDAR (22 Dec 2026): it was held against the older forms' seconds, which a short month cuts to 10.
    shot = [x for x in plans[0]["shots"] if float(x.get("buy") or 0) > 0]; late = [x for x in shot if x["start"] >= core.S("SHORT_OPEN_S", float) - 1e-6]
    assert len(clips) == len(shot) >= core.S("SHORT_OPEN_FLOOR", int) and (not late or len(clips) * LK.clip_s() <= share[0] + 1e-6), (len(clips), [x["start"] for x in shot], share)
    # nothing was paid without its line in the one cost model, and nothing above its line
    rows = _rows("SHDWHOLE"); paid = [x for x in rows if x["item"] in ("image", "hero_clip")]
    assert len(paid) == len(bought) and sum(float(x["units"]) for x in paid if x["item"] == "hero_clip") == len(clips) * LK.clip_s()
    summary = [x for x in rows if x["item"] == "cost_lines_summary"]; assert len(summary) == 1
    said = json.loads(str(summary[0]["role"]).split(": ", 1)[1]); assert said["unlisted"] == [] and said["over"] == [], said
