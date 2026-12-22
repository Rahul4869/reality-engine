"""FORM E "THE COUNTED EVENT" (22 Dec 2026) - A WHOLE Short of the second form, offline: the real run (shorts2.run) takes one premise from the writer to a made file through every gate -
every picture after the first bought with the first as its reference, every scene a whole clip, the counter burned in from the first frame, and every rupee on a line of the cost model."""
import json, os
import pytest
from whatifs import core, contract as CON, formats as FMT, looks as LK, sellers as SL, shortab as AB, shorts2 as SH
from tests.test_s1d_clips import _d_run
from tests.test_s1d_look import _rows, calibrated


@pytest.fixture
def e_run(monkeypatch, tmp_path, setting):
    """The shares as the turn of the second form finds them (coldstart.form_turn moves the pick, never a share): form D has all, form E 0, its own judge ready; no sheet of a figure is filed."""
    _d_run(monkeypatch, tmp_path, setting); setting("SHORT_SHEET_FILE", ""); setting("SHORT_SHARE_D", "100"); setting("SHORT_SHARE_E", "0"); calibrated("E")
    monkeypatch.setattr(FMT, "short_pick", lambda ep, hist=(), premise=None: "E"); monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "What if the Moon fell into the sea?", "follow_of": "", "family": "F09_space"})
    return setting


def test_a_whole_form_e_short_is_made_offline(e_run, monkeypatch):
    door = SL.buy; bought = []; plans = []; planner = SH.plan; gates = {}; run_ = CON.run
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None):
        bought.append({"kind": kind, "text": text, "refs": [os.path.basename(str(r)) for r in refs], "start": os.path.basename(str(start or "")), "path": os.path.basename(path)}); return door(kind, text, ep, path, start=start, refs=refs, voice=voice, seed=seed)
    def plan(*a, **k): plans.append(planner(*a, **k)); return plans[-1]
    def gate(stage, ctx, ep, *a, **k): gates[stage] = run_(stage, ctx, ep, *a, **k); return gates[stage]
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(SH, "plan", plan); monkeypatch.setattr(CON, "run", gate)
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHEWHOLE")
    assert r["ok"] and r["status"] == "MADE" and r["format"] == "E" and r["file"], (r, {k: v["failed"] for k, v in gates.items()})
    lo, hi = FMT.short_len("E"); assert lo <= float(r["sec"]) <= hi
    assert gates["short"]["ok"] and gates["short_file"]["ok"], (gates["short"]["failed"], gates["short_file"]["failed"])
    pics = [b for b in bought if b["kind"].startswith("pic_")]; clips = [b for b in bought if b["kind"].startswith("clip_")]; told = plans[-1]["shots"][:-1]
    assert {b["kind"] for b in pics} == {"pic_google"} and [b["refs"] for b in pics if b["path"] == "f0.png"] == [[]] and all(b["refs"] == ["f0.png"] for b in pics if b["path"] != "f0.png")
    assert len(clips) == len(told) == len(plans[-1]["scenes"]) + 1 and all(c["start"] == f"f{i}.png" for i, c in enumerate(clips))
    assert all("No people anywhere." in b["text"] and "One place in one light" in b["text"] for b in pics) and all("the same place and the same light" in c["text"] for c in clips)
    rows = _rows("SHEWHOLE"); paid = [x for x in rows if x["item"] in ("image", "hero_clip")]; assert len(paid) == len(bought)
    said = json.loads(str([x for x in rows if x["item"] == "cost_lines_summary"][-1]["role"]).split(": ", 1)[1]); assert said["unlisted"] == [] and said["over"] == [], said


def test_form_e_is_not_started_while_its_own_judge_is_not_proven(e_run):
    """The door asks the judge of the Short's OWN form: form D's proof opens nothing for form E."""
    from whatifs import publicdoor as PD
    calibrated("D"); PD._put("JUDGE-E", PD.CALIBRATED, "fail", {"form": "E", "version": "x"})
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHENOJ"); assert r["skipped"] == "judge_void" and _rows("SHENOJ") == [], r
