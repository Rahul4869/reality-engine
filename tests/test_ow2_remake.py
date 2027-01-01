"""Row 2 of the open rows (23 Dec 2026): a film a judge refuses is made again, once. Refused for its pace: cut again from the pictures and clips already paid (Rs 0 for
makers). Refused beside the top Shorts: its topic comes back once, with the judge's own reason in the writer's order. A second no is held: one line in the weekly
mail, no card. Offline (WI_FAKE=1), answers stubbed."""
import datetime as dt, json, os

import pytest

from whatifs import core, digests as DG, filmjudge as FJ, formats as FMT, notify as NT, publicdoor as PD, shortab as AB, shorts2 as SH
from tests.s1j_kit import GOOD
from tests.test_b1b_second_look import OK, _run

SLOW = dict(GOOD, median_shot_s=2.3, third_rate_per_10s=[3.0, 3.1, 3.2])
NOW = dt.datetime(2026, 12, 23, 6, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def _no_slate(monkeypatch): monkeypatch.setattr(SH, "launch_slate", lambda path=None: [])      # the launch topics go first and have their own rule (tests/test_slate_back_22dec.py)


def _measured(monkeypatch, *ms):
    n = []; monkeypatch.setattr(FJ, "measures", lambda path, script="": (n.append(path), dict(ms[min(len(n), len(ms)) - 1]))[1]); return n


def _row(sid): return next(r for r in core.store().rows("Specials") if r.get("id") == sid)


# ---- (a) REFUSED BY A CODE GATE: CUT AGAIN FROM WHAT IS PAID ------------------------------------------------------------------------------------------
def test_a_film_cut_too_slowly_is_cut_again_from_its_paid_clips_and_judged_again(monkeypatch, tmp_path, setting):
    n = _measured(monkeypatch, SLOW, GOOD); makes = []; real = SH.make
    monkeypatch.setattr(SH, "make", lambda sc, v, pl, ep, wd, **k: (makes.append([dict(s) for s in pl["shots"]]), real(sc, v, pl, ep, wd, **k))[1])
    sid = "SH202612230901"; _r, row, _n, sent, clips, _a = _run(monkeypatch, tmp_path, setting, sid, OK)
    bought = [s for s in makes[0] if s["type"] == "kling" and s["src"] not in ("same", "loop")]
    assert len(makes) == 2 and len(clips) == len(bought), (len(makes), len(clips), len(bought))              # no clip and no picture bought a second time
    assert len(makes[1]) > len(makes[0]) and makes[1][-1]["end"] == makes[0][-1]["end"], (len(makes[0]), len(makes[1]))      # more cuts, the same length
    assert len(n) == 2 and "film_pace" not in row["status"] and not [k for k, _t, _d in sent if k == "special_held"], (n, row["status"], sent)
    assert json.loads(row["steps"])["remake"] == "cut", row["steps"]


def test_a_second_no_is_held_with_one_line_in_the_weekly_mail_and_no_card(monkeypatch, tmp_path, setting):
    n = _measured(monkeypatch, SLOW); sid = "SH202612231001"; _r, row, _n, sent, _c, _a = _run(monkeypatch, tmp_path, setting, sid, OK)
    assert len(n) == 2 and row["status"] == "FILE_HELD (film_pace)", (n, row["status"])                     # one remake, never a second one
    assert not [k for k, _t, _d in sent if k == "special_held"], sent
    says = DG.own_lines(NOW + dt.timedelta(days=2)); assert len([x for x in says if "refused twice" in x]) == 1 and row["title"] in " ".join(says), says
    assert not [x for x in DG.own_lines(NOW + dt.timedelta(days=9)) if not x.startswith("Decided, and switched off")]      # the month's first weekly mail names the switches that stand off (1 Jan 2027, decided.off_line)
    assert not [x for x in DG.own_lines(NOW + dt.timedelta(days=9)) if "refused twice" in x]                                                      # said once: the week after it is gone


def test_the_weekly_mail_carries_the_line(monkeypatch, setting):
    from whatifs import publish as PUB, wa as WA
    sent = []; monkeypatch.setattr(PUB, "email", lambda subj, body, *a, **k: sent.append(body) or True); monkeypatch.setattr(WA, "push", lambda *a, **k: "")
    monkeypatch.setattr(DG, "own_lines", lambda now=None: ["Two films were refused twice."]); DG._send_new("weekly", NOW)
    assert "Two films were refused twice." in sent[0]
    DG._send_new("daily", NOW); assert "Two films were refused twice." not in sent[1]


def test_what_a_new_cut_cannot_mend_is_not_cut_again(monkeypatch, tmp_path, setting):
    """A film too short, a voice too fast, a fade: no cut mends it. It is held as before, with its card: nothing was made twice."""
    n = _measured(monkeypatch, dict(SLOW, length_s=40.2)); _r, row, _n, sent, _c, _a = _run(monkeypatch, tmp_path, setting, "SH202612231101", OK)
    assert len(n) == 1 and row["status"] == "FILE_HELD (film_pace)" and [k for k, _t, _d in sent if k == "special_held"], (n, sent)


def test_the_switch_off_is_the_road_of_before(monkeypatch, tmp_path, setting):
    setting("SHORT_REMAKE_ON", "FALSE"); n = _measured(monkeypatch, SLOW); _r, row, _n, sent, _c, _a = _run(monkeypatch, tmp_path, setting, "SH202612231201", OK)
    assert len(n) == 1 and row["status"] == "FILE_HELD (film_pace)" and [k for k, _t, _d in sent if k == "special_held"], (n, sent)


def _plan(total=48.0, scenes=12):
    L = (total - 2.0) / scenes
    sh = [{"i": k, "beat": k, "scene": k, "type": "kling" if k % 2 == 0 else "still", "src": "picture", "start": round(k * L, 2), "end": round((k + 1) * L, 2), "picture": f"a wall {k}", "said": f"the wall {k} falls",
           "move": "push", "buy": 5 if k % 2 == 0 else 0, "slow": 1.0, "figure": False} for k in range(scenes)]
    sh.append({"i": scenes, "beat": scenes - 1, "scene": scenes - 1, "type": "kling", "src": "loop", "loop": True, "start": sh[-1]["end"], "end": total, "picture": "a wall 0", "said": "", "buy": 0, "slow": 1.0})
    return sh


def test_the_new_cut_keeps_every_scene_and_only_moves_the_cuts():
    from whatifs import remake as RM
    base = _plan(scenes=11); old = {"shots": AB.views(base, step=2.2), "seconds": 48.0, "format": "D"}
    assert [(s["start"], s["end"], s["picture"]) for s in RM.scenes(old["shots"])] == [(s["start"], s["end"], s["picture"]) for s in base]
    more = RM.cut(old, "its usual shot 2.1 s (1.3 to 1.9)"); fewer = RM.cut(old, "its usual shot 1.1 s (1.3 to 1.9)")
    assert len(more) > len(old["shots"]) and (fewer is None or len(fewer) < len(old["shots"])), (len(more), fewer and len(fewer))
    assert not AB.pace_report(dict(old, shots=more), "D")["problems"] and [s["i"] for s in more] == list(range(len(more)))
    assert RM.cut(old, "its length 40.2 s (45 to 75); its usual shot 2.3 s (1.3 to 1.9)") is None and RM.cut(old, "it ends in a fade to dark") is None


# ---- (b) REFUSED BY THE STILLS ANSWER: tests/test_b1b_second_look.py holds it (only the named pictures again, once, looked at again, before a clip is paid) ----

# ---- (c) REFUSED BESIDE THE TOP SHORTS: THE TOPIC COMES BACK ONCE, WITH THE REASON ----------------------------------------------------------------------
def _refused(sid, premise, why="the choice: 1 of 6 looks took ours, a top Short opens on the danger itself", ts=None, **kw):
    core.store().append("Specials", [dict({"ts": core.iso(ts or NOW - dt.timedelta(days=1)), "id": sid, "kind": "short", "format": "D", "title": "The wall", "premise": premise, "script": "The wall falls.\nYou run.",
                                          "hook": "statement", "made": core.iso(ts or NOW - dt.timedelta(days=1)), "status": "FILE_HELD (film_verdict)"}, **kw)])
    PD.record(sid, "fail", {"why": why}, "d" * 64, "v")


def _bench(*prem):
    core.store().append("Premise_Bench", [{"bench_id": f"PB{k}", "premise": p, "status": "READY", "score": 9 - k, "ts": core.iso(NOW)} for k, p in enumerate(prem)])


def test_the_topic_comes_back_once_with_the_judges_own_reason(setting):
    _bench("What if a bridge fell?"); _refused("SHREF1", "What if a wall fell on you?")
    t = SH.pick_topic(None, NOW, "D"); assert t["premise"] == "What if a wall fell on you?" and t["again_of"] == "SHREF1" and "a top Short opens on the danger itself" in t["refused"], t
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHREF2", "kind": "short", "format": "D", "premise": "What if a wall fell on you?", "status": "MADE", "made": core.iso(NOW), "script": "x", "hook": "statement"}])
    assert SH.pick_topic(None, NOW, "D")["premise"] == "What if a bridge fell?"                              # its second film is made: never a third


def test_a_second_no_of_the_same_topic_does_not_bring_it_back_and_is_one_weekly_line(setting):
    _bench("What if a bridge fell?"); _refused("SHREF1", "What if a wall fell on you?"); _refused("SHREF2", "What if a wall fell on you?", ts=NOW - dt.timedelta(hours=5))
    assert SH.pick_topic(None, NOW, "D")["premise"] == "What if a bridge fell?"
    assert len([x for x in DG.own_lines(NOW) if "refused twice" in x]) == 1


def test_no_other_film_comes_back(setting):
    """A launch topic has its own rule, a winner's follow-up its own order, his own no is his; an old film stays old."""
    _bench("What if a bridge fell?"); _refused("SHA", "What if A?", slate="S1"); _refused("SHB", "What if B?", follow_of="SHX"); _refused("SHC", "What if C?", status="HELD (his word)")
    _refused("SHD", "What if D?", ts=NOW - dt.timedelta(days=40)); assert SH.pick_topic(None, NOW, "D")["premise"] == "What if a bridge fell?"
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHF", "kind": "short", "format": "D", "premise": "What if F?", "made": core.iso(NOW), "status": "FILE_HELD (short_sound)"}])
    assert SH.pick_topic(None, NOW, "D")["premise"] == "What if a bridge fell?"                              # its file's own fault, not the judge's no
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHG", "kind": "short", "format": "D", "premise": "What if G?", "made": core.iso(NOW), "status": "FILE_HELD (film_pace)"}])
    assert SH.pick_topic(None, NOW, "D")["premise"] == "What if G?"                                          # ... the judge's own gate, and no cut mended it
    setting("SHORT_REMAKE_ON", "FALSE"); _refused("SHE", "What if E?"); assert SH.pick_topic(None, NOW, "D")["premise"] == "What if a bridge fell?"


def test_the_writer_reads_the_reason_and_the_refused_film_is_no_earlier_short(monkeypatch, tmp_path, setting):
    from whatifs import models as M
    from tests.test_s1d_clips import _d_run
    _refused("SHREF1", "What if a tornado crossed your road?"); said = []; hist = []; pick = SH.pick_topic; _d_run(monkeypatch, tmp_path, setting); monkeypatch.setattr(SH, "pick_topic", pick)
    many = M.ask_many; monkeypatch.setattr(M, "ask_many", lambda calls, *a, **k: (said.extend(c["prompt"] for c in calls if c.get("role") == "short_writer"), many(calls, *a, **k))[1])
    w = SH.write; monkeypatch.setattr(SH, "write", lambda topic, fmt, hook, ep, h, **k: (hist.append(list(h)), w(topic, fmt, hook, ep, h, **k))[1])
    SH.run(force=True, publish=False, now=NOW, episode_id="SH202612231301")
    assert said and all("The first film of this topic was refused because: the choice: 1 of 6 looks took ours" in p for p in said), said[:1]
    assert hist and not [h for h in hist[0] if h["id"] == "SHREF1"], hist
