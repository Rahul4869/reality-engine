"""DUET JOB 54 (22 Dec 2026): Short mends. 1. A Short kept only because a look could not run is really asked again at a later tick, past
LOOK_MAX_VOID (which keeps its meaning while the Short is first made). 2. The first SHORTS_REVIEW_FIRST_N Shorts under his eye wait SHORT_EYE_WAIT_H
like the rest (was 72 hours). 3. One faulty picture no longer loses the whole Short: the director's words written anew, else the neighbouring
picture that passed in another framing - never for the opening scene or the scene the Short is about; neither open = held, its place owed.
4. A later look on a machine with no ffmpeg counts no try. No keys, no network: fake mode; every model call is driven by the test."""
import datetime as dt
import json
import os
import shutil

import cv2
import numpy as np
import pytest

from tests import test_stage1b as S1B
from tests.test_pr14_short_pictures import film, on
from tests.test_third_margin import _striped
from whatifs import contract as CON, core, makeup as MU, media as MD, models as M, shorts2 as SH
from whatifs.org import look as LOOK
from whatifs.org.runner import Out

FINE = {"shows": True, "clean": True, "why": "fine"}
DIRTY = {"shows": True, "clean": False, "why": "a hand with six fingers", "show": "the hand relaxed and natural, resting on the warm crystal"}
ANEW = "a wide calm view of white crystal beams in a warm cave"


# ------------------------------------------------------------------ item 1: a look void twice is asked again later
def _row(sid, ep, status):
    """One Look_Log session row whose verdict (look.verdict) computes to `status` (pass / fail / void)."""
    keys = [k for k, _q, _l in LOOK.RUBRIC]
    if status == "void": return {"ts": core.iso(), "session_id": sid, "episode_id": ep, "kind": "short", "status": "not counted: no answer", "fix": "", "bar": 50}
    yes = "yes" if status == "pass" else "no"
    return {"ts": core.iso(), "session_id": sid, "episode_id": ep, "sha": "x", "kind": "short", "role": LOOK.ROLE, "model": "fake",
            "items": json.dumps({"A": "N", "B": "Z", "C": "R1"}), "asked": json.dumps({"N": keys, "Z": keys, "R1": keys}), "names": json.dumps({"R1": "his sheet"}),
            "answers": json.dumps({"A": {k: yes for k in keys}, "B": {k: "no" for k in keys}, "C": {k: "yes" for k in keys}}), "bar": 50, "fix": "", "status": "counted", "view": ""}


def _look_kept(monkeypatch, setting, sid, said=(), voids=2):
    """A made Short kept by the release rule ONLY because the look bar could not run (its short_look row N/A, `voids` void sessions on Look_Log from
    its making); the stranger passed. `said` = what each later look session answers (pass / fail / void), in order. Returns the sessions asked."""
    S1B._kept_short(monkeypatch, setting, sid, odd={"short_stranger": (CON.PASS, "A stranger who saw only the film: ok")}, status="HELD (short_look)")
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": "short_file", "feature": "short_look", "status": CON.NA, "evidence": "void by its canary", "promise": ""}])
    core.store().append(LOOK.LOG, [_row(f"L-old-{n}", sid, "void") for n in range(voids)])
    monkeypatch.setattr(LOOK, "on", lambda: True)
    monkeypatch.setattr(LOOK, "kit", lambda out: ([{"pics": ["r.png"], "name": "his sheet", "keys": []}], ""))
    monkeypatch.setattr(LOOK, "pictures", lambda src, base, n=None: ["a.png", "b.png"])
    monkeypatch.setattr(LOOK, "canary_pics", lambda out, base: [])
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    said = list(said); asked = []
    def session(sid_, sha, pics, kind, refs, canary, episode, fix="", view=""):
        st = said.pop(0) if said else "void"; asked.append(st); row = _row(sid_, episode, st)
        core.store().append(LOOK.LOG, [row]); return dict(LOOK.again([row]), session=sid_, sha=sha, row=row, fix=fix, view=view)
    monkeypatch.setattr(LOOK, "session", session)
    return asked


def _tick(n): return core.now_utc() + dt.timedelta(hours=SH.RELOOK_GAP_H * n + 0.1)


def test_item1_two_voids_then_a_pass_is_released(monkeypatch, setting):
    """BROKEN (main ad9bcee1): after LOOK_MAX_VOID void sessions at its making, look.run set the Short aside 'not judged again' - the later look
    (shorts2.relook) asked nobody and the Short was kept for ever."""
    sid = "SH209912220901"; asked = _look_kept(monkeypatch, setting, sid, said=["pass"])
    assert SH.relook() == [sid] and asked == ["pass"], asked                                              # really asked, through its session
    assert S1B._status(sid) == "AWAITING_APPROVAL" and S1B._steps(sid)["relook"]["tries"] == 1, (S1B._status(sid), S1B._steps(sid))


def test_item1_two_voids_then_a_fail_is_kept_and_never_asked_again(monkeypatch, setting):
    sid = "SH209912220902"; asked = _look_kept(monkeypatch, setting, sid, said=["fail"])
    assert SH.relook() == [] and asked == ["fail"] and S1B._status(sid).startswith("HELD ("), (asked, S1B._status(sid))
    for n in range(1, SH.RELOOK_TRIES + 1): SH.relook(now=_tick(n))
    assert asked == ["fail"] and S1B._status(sid).startswith("HELD ("), (asked, S1B._status(sid))        # the fail stands from the log: no new session


def test_item1_three_later_voids_are_kept_with_no_fourth_ask(monkeypatch, setting):
    sid = "SH209912220903"; asked = _look_kept(monkeypatch, setting, sid, said=["void"] * 5)
    for n in range(SH.RELOOK_TRIES + 2): SH.relook(now=_tick(n))
    assert asked == ["void"] * SH.RELOOK_TRIES and S1B._steps(sid)["relook"]["tries"] == SH.RELOOK_TRIES, (asked, S1B._steps(sid))
    assert S1B._status(sid) == "HELD (short_look)"                                                         # nothing passes without a look that ran


def test_item1_no_money_is_not_asked_and_spends_no_try(monkeypatch, setting):
    sid = "SH209912220904"; asked = _look_kept(monkeypatch, setting, sid, said=["pass"])
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (False, "Rs 0 left"))
    assert SH.relook() == [] and asked == [] and S1B._steps(sid) == {} and S1B._status(sid) == "HELD (short_look)"


def test_item1_a_look_bar_switched_off_releases_nothing(monkeypatch, setting):
    """Nothing passes without a look that ran: with the look bar off at the later tick the Short is not looked at (no try) and stays kept."""
    sid = "SH209912220905"; asked = _look_kept(monkeypatch, setting, sid, said=["pass"])
    monkeypatch.setattr(LOOK, "on", lambda: False)
    assert SH.relook() == [] and asked == [] and S1B._steps(sid) == {} and S1B._status(sid) == "HELD (short_look)"


def test_item1_look_max_void_still_binds_the_making(monkeypatch, setting):
    sid = "SH209912220906"; asked = _look_kept(monkeypatch, setting, sid, said=["pass"])
    out = LOOK.run(None, sid, "x.mp4", "w", "short")                                                       # the making's own call: again=False
    assert asked == [] and out.output["status"] == "void" and out.output["why"].endswith("(not judged again)"), out.output


# ------------------------------------------------------------------ item 2: the first Shorts wait SHORT_EYE_WAIT_H like the rest
def _card(monkeypatch, setting, sid, reviewed=0, eye="TRUE"):
    from tests.test_roles_o import _eye, _hours
    _SH, _SP, _p, c = _eye(monkeypatch, setting, sid, reviewed=reviewed, eye=eye)
    assert len(c) == 1, c
    return c[0], _hours(c[0])


def test_item2_the_first_card_says_short_eye_wait_h(monkeypatch, setting):
    """BROKEN (main ad9bcee1): shorts2._route passed None for the first SHORTS_REVIEW_FIRST_N, so specials._await_review used 72 hours."""
    c, h = _card(monkeypatch, setting, "SH209912220910", reviewed=0)
    w = SH.S("SHORT_EYE_WAIT_H", float)
    assert abs(h - w) < 0.05 and f"If you do nothing for {w:g} hours" in c["text"], (h, c["text"])
    setting("SHORT_EYE_WAIT_H", "30"); c, h = _card(monkeypatch, setting, "SH209912220911", reviewed=0)
    assert abs(h - 30) < 0.05 and "If you do nothing for 30 hours" in c["text"], (h, c["text"])         # the cell, not a number of the code's own


def test_item2_the_others_are_unchanged(monkeypatch, setting):
    c, h = _card(monkeypatch, setting, "SH209912220912", reviewed=5); assert abs(h - 24) < 0.05, h       # past the first ones: 24, as before
    c, h = _card(monkeypatch, setting, "BRK209912220913", reviewed=0); assert abs(h - 3) < 0.05, h       # a winner's follow-up: SHORT_EYE_FOLLOW_H, as before
    c, h = _card(monkeypatch, setting, "BRK209912220914", reviewed=5); assert abs(h - 3) < 0.05, h
    c, h = _card(monkeypatch, setting, "SH209912220915", reviewed=0, eye="FALSE")                          # his Approve card (eye off): 72 hours, as before
    assert abs(h - 72) < 0.05 and json.loads(c["buttons"])[0][0] == "Approve", c
    from tests.test_v12_owner import _short8, _GATES8, _SC8
    from tests.test_roles_o import _acts, _hours
    SH8, _SP, sid, _p = _short8(monkeypatch, setting, on="FALSE", sid="SH209912220916")                  # TWO_SCREENS_ON FALSE
    setting("SHORT_EYE_ON", "TRUE"); setting("RELEASE_SHEET_ON", "TRUE")
    SH8._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_GATES8); c = [r for r in _acts() if r.get("episode_id") == sid][0]; h = _hours(c)
    assert c["kind"] == "special_review" and c["default_action"] == "not posted" and abs(h - 72) < 0.05, (c, h)      # TWO_SCREENS_ON FALSE: as before


# ------------------------------------------------------------------ item 3: one faulty picture no longer loses the whole Short
def _make(tmp_path, monkeypatch, setting, ep, bad, anew=ANEW, door=True, whole=True):
    """A fake Short of format S1 made with the picture eye on. bad(i, n, made) -> True when the n-th look of shot i finds it faulty. The writer's
    new picture for a faulty one is `anew` (None = it writes nothing). door False = the money door refuses the other road (a) only.
    Returns (events, made shots, plan, record or the exception). Events: ('still', i, seed, words), ('eye', i), ('anew', said), ('clip', i)."""
    on(setting); setting("SHORT_PICTURE_MEND_ON", "TRUE")
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd); v = SH.voice(sc, ep, wd); pl = SH.plan(sc, v["timeline"], "S1")
    made = [s for s in pl["shots"] if s.get("src") == "picture" or not s["i"]]
    ev, seen, last = [], {}, {}; real, anim, ask = MD.still, MD.animate, M.ask
    def idx(path): return int(os.path.basename(str(path))[1:-4])
    def still(prompt, path, ep_, seed=None, w=None, h=None, **k):
        ev.append(("still", idx(path), seed, prompt)); last["i"] = idx(path); real(prompt, path, ep_, seed=seed, w=w, h=h, **k)
        if idx(path) == 0: cv2.imwrite(path, _striped(h, w, SH.first_floor({"luma_min": 70}) + 3))      # frame 1 bright enough for its floor
        else: cv2.imwrite(path, np.random.default_rng(len(ev)).integers(30, 220, (h, w, 3), dtype=np.uint8))      # each picture its own pixels
        return path, None
    def animate(*a, **k): ev.append(("clip", idx(a[1]))); return anim(*a, **k)
    def eye(system, prompt, images, episode=None):
        if "pictures made for ONE short vertical video" in prompt: return {"answers": {k: "yes" for k in SH.stills_asked()}, "remake": []}
        i = last["i"]; seen[i] = seen.get(i, 0) + 1; ev.append(("eye", i))
        return DIRTY if bad(i, seen[i], made) else FINE
    def writer(role, system, prompt, *a, **k):
        if system != SH.PICTURE_ANEW: return ask(role, system, prompt, *a, **k)
        ev.append(("anew", prompt)); return {"picture": anew} if anew else {}
    monkeypatch.setattr(MD, "still", still); monkeypatch.setattr(MD, "animate", animate); monkeypatch.setattr(M, "ask_vision", eye); monkeypatch.setattr(M, "ask", writer)
    if not door:
        realdoor = SH._budget_ok
        monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (False, "Rs 0 left") if abs(est - _road_inr()) < 1e-6 else realdoor(est, now))
    try: return ev, made, pl, SH.make(sc, v, pl, ep, wd)
    except Exception as e: return ev, made, pl, e


def _road_inr():
    sw, sh = SH._still_size(); u = SH.S("USD_INR", float)
    per_in, per_out = M._flash_cells()      # the price of the day, as the code counts it (Google's doubled from 1 January 2027)
    return round(SH.S("SHORT_VARIANT_EST_INR", float) + MD.still_usd(sw, sh) * u + (per_in + per_out) * 4000 / 1e6 * u, 2)


def _later(made):
    """A later scene (not the opening, not the scene the Short is about) whose picture's clip is bought, with its neighbour before it."""
    return next(s for s in made if s["i"] and s.get("type") == "kling" and not SH._the_point(film(), s) and any(x["i"] == s["i"] - 1 for x in made))


def _of(ev, kind, i): return [e for e in ev if e[0] == kind and e[1] == i]


def test_item3_the_new_picture_passes_and_the_short_is_made(tmp_path, monkeypatch, setting):
    """BROKEN (main ad9bcee1): still faulty after its re-makes and its last simpler try, one picture raised PictureHeld and the whole Short was lost."""
    ep = "SHJ54A"; k = {}
    def bad(i, n, made): k.setdefault("i", _later(made)["i"]); return i == k["i"] and n <= 1 + SH.PICTURE_FIX_TRIES + SH.PICTURE_LAST_TRIES
    ev, made, pl, m = _make(tmp_path, monkeypatch, setting, ep, bad)
    assert isinstance(m, dict) and os.path.exists(m["path"]), m                                            # made, not lost
    i = k["i"]; st = _of(ev, "still", i)
    assert st[-1][2] == f"{ep}|{i}|anew" and ANEW in st[-1][3] and len(_of(ev, "eye", i)) == 1 + SH.PICTURE_FIX_TRIES + SH.PICTURE_LAST_TRIES + 1, ev      # written anew, made once, looked at once
    assert [e for e in ev if e[0] == "anew"] and "six fingers" not in [e for e in ev if e[0] == "anew"][0][1]      # the eye's fault never reaches the writer
    assert len(_of(ev, "clip", i)) == 1 and ev.index(_of(ev, "clip", i)[0]) > ev.index(st[-1]), ev      # its clip bought on the new picture


def test_item3_the_new_picture_fails_and_its_neighbour_is_shown_again_in_another_framing(tmp_path, monkeypatch, setting):
    ep = "SHJ54B"; k = {}
    def bad(i, n, made): k.setdefault("i", _later(made)["i"]); return i == k["i"]
    ev, made, pl, m = _make(tmp_path, monkeypatch, setting, ep, bad)
    assert isinstance(m, dict) and os.path.exists(m["path"]), m
    i = k["i"]; wd = str(tmp_path / "w")
    assert len(_of(ev, "eye", i)) == 1 + SH.PICTURE_FIX_TRIES + SH.PICTURE_LAST_TRIES + 1, ev              # the new picture was looked at once, and failed
    mine, nb = cv2.imread(os.path.join(wd, f"f{i}.png")), cv2.imread(os.path.join(wd, f"f{i - 1}.png"))
    want = cv2.imread(SH._reframe(os.path.join(wd, f"f{i - 1}.png"), str(tmp_path / "want.png"), mine.shape[1], mine.shape[0]))
    assert mine.shape == nb.shape and not np.array_equal(mine, nb) and np.array_equal(mine, want)          # the neighbour, seen closer: shown twice, two framings
    assert _of(ev, "still", i)[-1][2] == f"{ep}|{i}|anew" and len(_of(ev, "clip", i)) == 1, ev           # the failed picture never reaches the film


@pytest.mark.parametrize("which", ["opening", "point"])
def test_item3_the_opening_scene_or_the_point_is_held_and_its_place_owed(tmp_path, monkeypatch, setting, which):
    ep = "SHJ54C" + which[0].upper(); k = {}
    def pick(made): return 0 if which == "opening" else next(s["i"] for s in made if s["i"] and SH._the_point(film(), s) and any(x["i"] == s["i"] - 1 for x in made))
    def bad(i, n, made): k.setdefault("i", pick(made)); return i == k["i"]
    ev, made, pl, err = _make(tmp_path, monkeypatch, setting, ep, bad)
    assert isinstance(err, SH.PictureHeld) and "held before its clip was bought" in str(err), err
    i = k["i"]; assert _of(ev, "still", i)[-1][2] == f"{ep}|{i}|anew" and not _of(ev, "clip", i), ev      # written anew once, then held: no neighbour stands in


def test_item3_a_held_short_is_owed_by_the_month(monkeypatch, setting):
    """Neither road open: held as today - on record FAILED (picture ...), not made, counted as a lost place the month makes up (makeup.short_lost)."""
    from tests.test_m6_picture_stop import NOW, _short
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "LEGACY", True)          # the public door is not what is tested here: as in the held-Short test this one extends (tests/test_m6_picture_stop.py)
    _short(monkeypatch, setting); sid = "SH202612160622"; asks = []
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: DIRTY)                                            # every picture faulty, the opening's too
    real = M.ask
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, *a, **k: (asks.append(1), {"picture": ANEW})[1] if system == SH.PICTURE_ANEW else real(role, system, prompt, *a, **k))
    SH.run(force=True, now=NOW, episode_id=sid)
    row = [r for r in core.store().rows("Specials") if r.get("id") == sid]
    assert len(row) == 1 and str(row[0].get("status") or "").startswith("FAILED (picture") and not str(row[0].get("made") or "").strip(), row
    assert asks == [1] and MU.short_lost(NOW.strftime("%Y-%m")) == 1, (asks, MU.short_lost(NOW.strftime("%Y-%m")))      # tried once anew; its place is owed


@pytest.mark.parametrize("which", ["neighbour", "opening"])
def test_item3_no_money_buys_nothing_for_the_other_road(tmp_path, monkeypatch, setting, which):
    ep = "SHJ54D" + which[0].upper(); k = {}
    def bad(i, n, made): k.setdefault("i", _later(made)["i"] if which == "neighbour" else 0); return i == k["i"]
    ev, made, pl, m = _make(tmp_path, monkeypatch, setting, ep, bad, door=False)
    i = k["i"]
    assert not [e for e in ev if e[0] == "anew"] and not [e for e in ev if e[0] == "still" and str(e[2]).endswith("|anew")], ev      # nothing written, nothing bought
    if which == "neighbour": assert isinstance(m, dict) and len(_of(ev, "eye", i)) == 1 + SH.PICTURE_FIX_TRIES + SH.PICTURE_LAST_TRIES, (m, ev)      # the free road: its neighbour, seen closer
    else: assert isinstance(m, SH.PictureHeld), m


# ------------------------------------------------------------------ item 4: a later look on a machine that cannot look burns no try
def test_item4_no_ffmpeg_counts_no_try_and_asks_nothing(monkeypatch, setting):
    """BROKEN (main ad9bcee1): relook ran in the tick, which has no ffmpeg, and counted its try before the look."""
    sid = "SH209912220920"; calls = S1B._kept_short(monkeypatch, setting, sid); lines = []; real = SH.log
    monkeypatch.setattr(shutil, "which", lambda name, *a, **k: None if name == "ffmpeg" else "/usr/bin/" + name)
    monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append(str(m)), real(m, *a, **k))[1])
    assert SH.relook() == [] and calls == [] and S1B._steps(sid) == {} and S1B._status(sid) == "HELD (short_stranger)"
    assert len([x for x in lines if "no ffmpeg" in x]) == 1 and len(lines) == 1, lines
