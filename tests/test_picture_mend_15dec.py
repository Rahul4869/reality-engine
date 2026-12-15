"""PICTURE MEND 15 Dec (the owner, 15 Dec 2026: "making cheap things and trying to make them pass high QC"). The Short of 15 Dec was made, every
clip paid, and then the gate of its FINISHED film held it: "3 scenes do not show what the voice says (at most 1); the first scene shows a deformed
face or hand or garbled text". A Short's pictures were never looked at when they were made. Now each picture is looked at as it is made
(shorts2._picture_eye: does it show the scene's words; is it free of a deformed face or hand and of garbled text) and a faulty one is made again on
the spot, at most PICTURE_FIX_TRIES times, BEFORE its moving clip is bought; SHORT_PICTURE_MEND_ON FALSE or a shut money door = today's make().
No keys, no network: fake mode; the eye (models.ask_vision) is driven by each test."""
import os

import cv2
import pytest

from tests.test_pr14_short_pictures import film, on
from tests.test_third_margin import _striped
from whatifs import core, media as MD, models as M, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

FINE = {"shows": True, "clean": True, "why": "fine"}
DIRTY = {"shows": True, "clean": False, "why": "a hand with six fingers"}
OFF = {"shows": False, "clean": True, "why": "a beach, not the cave"}
CLEAN_WORDS = " No text, no letters, no signs. Faces and hands natural and simple, or out of frame."


class Stop(Exception):
    """Raised where make() draws its captions: the pictures and clips are all made by then (the finished file is not needed by most cases)."""


def _make(tmp_path, monkeypatch, setting, ep, answer=None, cell="TRUE", dark=False, whole=False, door=None):
    """A fake Short of format S1 (one made picture a sight) made to the end of its pictures and clips (whole: to its file). Returns (events, made
    shots, log lines, record). Events in order: ('still', i, seed, prompt, tail, mark), ('eye', i, mark), ('clip', i) - i = the shot's index."""
    on(setting); setting("SHORT_PICTURE_MEND_ON", cell)
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd); v = SH.voice(sc, ep, wd); pl = SH.plan(sc, v["timeline"], "S1")
    made = [s for s in pl["shots"] if s.get("src") == "picture" or not s["i"]]
    ev, seen = [], {}; real, anim = MD.still, MD.animate
    def mark(): return getattr(core.COST_MARK, "name", "")
    def idx(path): return int(os.path.basename(str(path))[1:-4])
    def still(prompt, path, ep_, seed=None, w=None, h=None, **k):
        ev.append(("still", idx(path), seed, prompt, k.get("tail"), mark())); real(prompt, path, ep_, seed=seed, w=w, h=h, **k)
        if seed == f"{ep}|0": cv2.imwrite(path, _striped(h, w, 40 if dark else 70 + SEAT.FIRST_MARGIN + 3))      # frame 1: dark (its light remake) or clear
        return path, None
    def animate(*a, **k): ev.append(("clip", idx(a[1]))); return anim(*a, **k)
    def eye(system, prompt, images, episode=None):
        i = next(s["i"] for s in made if f'show: "{" ".join(str(s["picture"]).split())}"' in prompt)
        seen[i] = seen.get(i, 0) + 1; ev.append(("eye", i, mark())); core.cost("vision", "google", 1, 0.001, episode, role="gem_flash")      # what a real look writes
        r = answer(i, seen[i], made) if answer else FINE
        if isinstance(r, Exception): raise r
        return r
    monkeypatch.setattr(MD, "still", still); monkeypatch.setattr(MD, "animate", animate); monkeypatch.setattr(M, "ask_vision", eye)
    if door is not None: monkeypatch.setattr(SH, "_budget_ok", lambda est: door)
    lines = []; real_log = SH.log
    monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append((a[0] if a else k.get("level", "INFO"), str(m))), real_log(m, *a, **k))[1])
    if whole: return ev, made, lines, SH.make(sc, v, pl, ep, wd)
    stop = lambda *a, **k: (_ for _ in ()).throw(Stop())
    monkeypatch.setattr(SH, "_ass", stop); monkeypatch.setattr(AB, "ass", stop)
    with pytest.raises(Stop): SH.make(sc, v, pl, ep, wd)
    return ev, made, lines, None


def _kling(made): return next(s for s in made if s["i"] and s.get("type") == "kling")      # a later scene whose clip is bought from its picture


def _of(ev, kind, i): return [n for n, e in enumerate(ev) if e[0] == kind and e[1] == i]


def test_a_a_picture_the_eye_finds_not_clean_is_made_again_with_a_new_seed_and_the_faults_words_before_its_clip_is_bought(tmp_path, monkeypatch, setting):
    """BROKEN (15 Dec): no picture was looked at as it was made - a deformed hand went on to its paid clip and the whole film was held at the end."""
    ep = "SHPMA"
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: DIRTY if (i == _kling(mk)["i"] and n == 1) else FINE)
    k = _kling(made)["i"]
    st = [ev[n] for n in _of(ev, "still", k)]; clip = _of(ev, "clip", k); eyes = _of(ev, "eye", k)
    assert [e[2] for e in st] == [f"{ep}|{k}", f"{ep}|{k}|eye1"] and st[1][3] == st[0][3] + CLEAN_WORDS, st      # 2 pictures; the fault's words at the END
    assert len(clip) == 1 and max(_of(ev, "still", k)) < clip[0] and len(eyes) == 2 and eyes[1] < clip[0], ev      # both pictures and both looks BEFORE its clip
    assert _of(ev, "still", k)[1] < eyes[1]                                                                     # the second look sees the re-made picture
    assert sum(1 for e in ev if e[0] == "eye") == len(made) + 1 and sum(1 for e in ev if e[0] == "still") == len(made) + 1, ev
    assert ("INFO", f"Short {ep}: picture {k + 1} made again (a hand with six fingers) - 1 of 2") in lines, lines
    assert ("INFO", f"Short {ep}: {len(made)} pictures looked at as made, 1 made again, 0 still faulty") in lines, lines


def test_b_not_shows_adds_the_show_exactly_words_with_the_scenes_own_picture_text(tmp_path, monkeypatch, setting):
    ep = "SHPMB"; k = {"i": 1}
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: OFF if (i == k["i"] and n == 1) else FINE)
    assert any(x["i"] == 1 for x in made)
    s = next(x for x in made if x["i"] == k["i"]); pic = " ".join(str(s["picture"]).split()).rstrip(". ")
    st = [ev[n] for n in _of(ev, "still", k["i"])]
    assert [e[2] for e in st] == [f"{ep}|{k['i']}", f"{ep}|{k['i']}|eye1"] and st[1][3] == st[0][3] + f" Show exactly this, clearly, as the main subject: {pic}.", st


def test_c_never_more_than_two_remakes_then_the_clip_is_still_bought_a_warn_is_logged_and_the_short_is_made(tmp_path, monkeypatch, setting):
    ep = "SHPMC"; k = {}
    def answer(i, n, mk):
        k["i"] = _kling(mk)["i"]
        return {"shows": False, "clean": False, "why": "garbled letters on a sign"} if i == k["i"] else FINE
    ev, made, lines, m = _make(tmp_path, monkeypatch, setting, ep, answer=answer, whole=True)
    i = k["i"]; st = [ev[n] for n in _of(ev, "still", i)]
    assert [e[2] for e in st] == [f"{ep}|{i}", f"{ep}|{i}|eye1", f"{ep}|{i}|eye2"] and len(_of(ev, "eye", i)) == 3, st      # 2 re-makes at most, 3 looks
    pic = " ".join(str(next(x for x in made if x["i"] == i)["picture"]).split()).rstrip(". ")
    assert st[2][3] == st[0][3] + f" Show exactly this, clearly, as the main subject: {pic}." + CLEAN_WORDS                     # both faults: both words, in that order
    assert len(_of(ev, "clip", i)) == 1 and _of(ev, "clip", i)[0] > _of(ev, "still", i)[2]                                       # its clip is still bought, after them
    warn = [l for lv, l in lines if lv == "WARN" and f"picture {i + 1}" in l]
    assert len(warn) == 1 and "garbled letters on a sign" in warn[0], lines
    assert m and os.path.exists(m["path"]) and m["pictures"] == len(made) + 2, m                                               # made, not held; every picture counted
    assert ("INFO", f"Short {ep}: {len(made)} pictures looked at as made, 1 made again, 1 still faulty") in lines, lines


@pytest.mark.parametrize("how", ["raises", "unreadable", "none"])
def test_d_an_eye_that_could_not_look_keeps_the_picture_and_the_make_goes_on(tmp_path, monkeypatch, setting, how):
    ep = "SHPMD"
    bad = {"raises": RuntimeError("timed out"), "unreadable": {"frames": []}, "none": None}[how]
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: bad)
    assert sum(1 for e in ev if e[0] == "eye") == len(made) and [e[2] for e in ev if e[0] == "still"] == [f"{ep}|{s['i']}" for s in made], ev      # looked once each, nothing made again
    assert ("INFO", f"Short {ep}: {len(made)} pictures looked at as made, 0 made again, 0 still faulty") in lines, lines


@pytest.mark.parametrize("why", ["cell", "door"])
def test_e_f_the_cell_false_or_the_money_door_shut_is_todays_make_call_for_call(tmp_path, monkeypatch, setting, why):
    """(e) SHORT_PICTURE_MEND_ON FALSE and (f) the money door shut: the eye is never called and MD.still is called exactly as on 20d5565 (this test
    passes on that commit too: one picture per made shot, seed <ep>|<i>)."""
    ep = "SHPME"
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: DIRTY, cell="FALSE" if why == "cell" else "TRUE",
                               door=(False, "Rs 0 left after this") if why == "door" else None)
    assert not [e for e in ev if e[0] == "eye"] and [e[2] for e in ev if e[0] == "still"] == [f"{ep}|{s['i']}" for s in made], ev
    assert not [l for _, l in lines if " pictures looked at as made, " in l or "made again (" in l], lines
    assert len([l for lv, l in lines if lv == "WARN" and "the month's money refused the look" in l]) == (why == "door"), lines      # the shut door said once


def test_g_the_first_picture_is_looked_at_after_its_light_remake_and_its_own_remake_keeps_its_light_words(tmp_path, monkeypatch, setting):
    ep = "SHPMG"
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: OFF if (i == 0 and n == 1) else FINE, dark=True)
    st = [ev[n] for n in _of(ev, "still", 0)]; eyes = _of(ev, "eye", 0)
    assert [e[2] for e in st] == [f"{ep}|0", f"{ep}|0|light", f"{ep}|0|eye1"], st
    assert _of(ev, "still", 0)[1] < eyes[0] < _of(ev, "still", 0)[2] < eyes[1] < _of(ev, "clip", 0)[0], ev      # the eye sees frame 1 AFTER its light remake
    assert st[2][3].startswith(st[1][3]) and SH.FIRST_LIGHT in st[2][3] and "Show exactly this" in st[2][3], st      # the light words kept, the fault's after
    assert st[2][4] == st[1][4] == SH._f1l().get("tail") and st[2][4], st                                            # and its own light tail (F1L)


def test_h_each_look_and_each_remade_picture_is_counted_under_short_picture_mend(tmp_path, monkeypatch, setting):
    ep = "SHPMH"; k = {}
    def answer(i, n, mk):
        k["i"] = _kling(mk)["i"]
        return DIRTY if (i == k["i"] and n == 1) else FINE
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=answer)
    assert SH.PICTURE_MEND == "short_picture_mend"
    assert all(e[2] == "short_picture_mend" for e in ev if e[0] == "eye"), ev
    assert [e[2] for e in ev if e[0] == "still" and e[5]] == [f"{ep}|{k['i']}|eye1"] and all(e[5] == "short_picture_mend" for e in ev if e[0] == "still" and e[5]), ev
    core.flush_costs(); roles = [str(r.get("role") or "") for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]
    assert roles.count("short_picture_mend:gem_flash") == len(made) + 1 and roles.count("short_picture_mend:image") == 1, roles
