"""PICTURE MEND 15 Dec (the owner, 15 Dec 2026: "making cheap things and trying to make them pass high QC"). The Short of 15 Dec was made, every
clip paid, and then the gate of its FINISHED film held it: "3 scenes do not show what the voice says (at most 1); the first scene shows a deformed
face or hand or garbled text". A Short's pictures were never looked at when they were made. Now each picture is looked at as it is made
(shorts2._picture_eye: does it show the scene's words; is it free of a deformed face or hand and of garbled text) and a faulty one is made again on
the spot, at most PICTURE_FIX_TRIES times, BEFORE its moving clip is bought; SHORT_PICTURE_MEND_ON FALSE or a shut money door = today's make().
No keys, no network: fake mode; the eye (models.ask_vision) is driven by each test."""
import os
import threading
import time

import cv2
import pytest

from tests.test_pr14_short_pictures import film, on
from tests.test_third_margin import _striped
from whatifs import core, media as MD, models as M, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

FINE = {"shows": True, "clean": True, "why": "fine"}
DIRTY = {"shows": True, "clean": False, "why": "a hand with six fingers", "show": "the hand relaxed and natural, resting on the warm crystal"}
OFF = {"shows": False, "clean": True, "why": "a beach, not the cave", "show": "the hot cave of giant white crystal beams, steam rising"}
CLEAN_WORDS = " No text, no letters, no signs. Faces and hands natural and simple, or out of frame."
SIMPLE_WORDS = " Keep it simple: one figure at most, its hands out of the frame, plain surfaces without lettering."      # STAGE 1B item 3: the last try's words


class Stop(Exception):
    """Raised where make() draws its captions: the pictures and clips are all made by then (the finished file is not needed by most cases)."""


def _make(tmp_path, monkeypatch, setting, ep, answer=None, cell="TRUE", dark=False, whole=False, door=None, ends=None):
    """A fake Short of format S1 (one made picture a sight) made to the end of its pictures and clips (whole: to its file). Returns (events, made
    shots, log lines, record). Events in order: ('still', i, seed, prompt, tail, mark), ('eye', i, mark), ('clip', i) - i = the shot's index. ends = what make() must raise instead of reaching its captions (MEND 2)."""
    on(setting); setting("SHORT_PICTURE_MEND_ON", cell)
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd); v = SH.voice(sc, ep, wd); pl = SH.plan(sc, v["timeline"], "S1")
    made = [s for s in pl["shots"] if s.get("src") == "picture" or not s["i"]]
    ev, seen = [], {}; real, anim = MD.still, MD.animate
    def mark(): return getattr(core.COST_MARK, "name", "")
    def idx(path): return int(os.path.basename(str(path))[1:-4])
    def still(prompt, path, ep_, seed=None, w=None, h=None, **k):
        ev.append(("still", idx(path), seed, prompt, k.get("tail"), mark())); real(prompt, path, ep_, seed=seed, w=w, h=h, **k)
        if seed == f"{ep}|0": cv2.imwrite(path, _striped(h, w, 40 if dark else SH.first_floor({"luma_min": 70}) + 3))      # frame 1: dark (its light remake) or clear - over the floor the film judge's gate sets (STAGE 1B J3: 78, was 73)
        return path, None
    def animate(*a, **k): ev.append(("clip", idx(a[1]))); return anim(*a, **k)
    def eye(system, prompt, images, episode=None):
        if "pictures made for ONE short vertical video" in prompt: return {"answers": {k: "yes" for k in SH.stills_asked()}, "remake": []}      # STAGE 1B J4/J5: the one look over all of them (its own tests: tests/test_stage1b.py) - one set here
        i = next(s["i"] for s in made if f'show: "{" ".join(str(s["picture"]).split())}"' in prompt)
        seen[i] = seen.get(i, 0) + 1; ev.append(("eye", i, mark())); core.cost("vision", "google", 1, 0.001, episode, role="gem_flash")      # what a real look writes
        r = answer(i, seen[i], made) if answer else FINE
        if isinstance(r, Exception): raise r
        return r
    monkeypatch.setattr(MD, "still", still); monkeypatch.setattr(MD, "animate", animate); monkeypatch.setattr(M, "ask_vision", eye)
    if door is not None: monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: door)      # desk A3: the stand-in takes the run's day
    lines = []; real_log = SH.log
    monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append((a[0] if a else k.get("level", "INFO"), str(m))), real_log(m, *a, **k))[1])
    if whole: return ev, made, lines, SH.make(sc, v, pl, ep, wd)
    stop = lambda *a, **k: (_ for _ in ()).throw(Stop())
    monkeypatch.setattr(SH, "_ass", stop); monkeypatch.setattr(AB, "ass", stop)
    with pytest.raises(ends or Stop): SH.make(sc, v, pl, ep, wd)
    return ev, made, lines, None


def _kling(made): return next(s for s in made if s["i"] and s.get("type") == "kling")      # a later scene whose clip is bought from its picture


def _of(ev, kind, i): return [n for n, e in enumerate(ev) if e[0] == kind and e[1] == i]


def test_a_a_picture_the_eye_finds_not_clean_is_made_again_with_a_new_seed_and_the_faults_words_before_its_clip_is_bought(tmp_path, monkeypatch, setting):
    """BROKEN (15 Dec): no picture was looked at as it was made - a deformed hand went on to its paid clip and the whole film was held at the end."""
    ep = "SHPMA"
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: DIRTY if (i == _kling(mk)["i"] and n == 1) else FINE)
    k = _kling(made)["i"]
    st = [ev[n] for n in _of(ev, "still", k)]; clip = _of(ev, "clip", k); eyes = _of(ev, "eye", k)
    assert [e[2] for e in st] == [f"{ep}|{k}", f"{ep}|{k}|eye1"] and st[1][3] == st[0][3] + CLEAN_WORDS + f" {DIRTY['show']}.", st      # 2 pictures; the fault's words, then what to show, at the END (STAGE 1B item 3)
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
    assert [e[2] for e in st] == [f"{ep}|{k['i']}", f"{ep}|{k['i']}|eye1"] and st[1][3] == st[0][3] + f" Show exactly this, clearly, as the main subject: {pic}. {OFF['show']}.", st


def test_c_never_more_than_two_remakes_then_the_short_stops_before_that_pictures_clip(tmp_path, monkeypatch, setting):
    """T7 (F13, job 26): still faulty after its 2 re-makes, the picture stops the Short before its clip is bought (before: the clip was bought on it).
    STAGE 1B item 3 (F11 change 5): before it stops, ONE last try in simpler words (one figure, no hands, no lettering) - then the hold."""
    ep = "SHPMC"; k = {}; looks = []
    monkeypatch.setattr(SH, "_picture_road", lambda *a, **kw: {"ok": False, "bought": 0, "road": ""})      # JOB 54 item 3: both other roads shut - the hold as before (the roads: tests/test_job54_short_mends.py)
    def answer(i, n, mk):
        k["i"] = _kling(mk)["i"]; looks.append(i)
        return {"shows": False, "clean": False, "why": "garbled letters on a sign"} if i == k["i"] else FINE
    with pytest.raises(SH.PictureHeld) as held: ev, *_ = _make(tmp_path, monkeypatch, setting, ep, answer=answer, whole=True)
    assert looks.count(k["i"]) == 4, looks                                                                                     # 2 re-makes and the last simple one, 4 looks
    i = k["i"]; assert f"picture {i + 1} still faulty after 2 re-makes and a last simpler one (garbled letters on a sign): held before its clip was bought" == str(held.value)
    assert not os.path.exists(str(tmp_path / "w" / f"c{i}.mp4"))                                                               # its clip is never bought


def test_c2_the_last_simple_try_that_passes_the_eye_saves_the_picture(tmp_path, monkeypatch, setting):
    ep = "SHPMC2"
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: DIRTY if (i == _kling(mk)["i"] and n <= 3) else FINE)
    k = _kling(made)["i"]; st = [ev[n] for n in _of(ev, "still", k)]
    assert [e[2] for e in st] == [f"{ep}|{k}", f"{ep}|{k}|eye1", f"{ep}|{k}|eye2", f"{ep}|{k}|eye3"], st                        # 2 re-makes, then the last one
    assert SIMPLE_WORDS in st[3][3] and SIMPLE_WORDS not in st[1][3] + st[2][3] and st[3][3].endswith(f"{SIMPLE_WORDS} {DIRTY['show']}."), st[3][3]
    assert len(_of(ev, "clip", k)) == 1 and max(_of(ev, "eye", k)) < _of(ev, "clip", k)[0], ev                                   # it passed: its clip is bought


def test_c3_the_eyes_why_never_reaches_a_picture_only_its_show_and_a_show_that_names_the_fault_is_dropped(tmp_path, monkeypatch, setting):
    """STAGE 1B item 3: the why names the fault ("a hand with six fingers"): pasted into an image prompt it draws the fault again (image makers follow nouns,
    not negations). A re-made picture carries the fixed words and the eye's positive "show" - never the why; a show that speaks of the fault is dropped."""
    ep = "SHPMC3"; bad = dict(DIRTY, show="the same hand without the sixth finger")
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: (DIRTY if i == _kling(mk)["i"] else bad if i == 0 else FINE) if n == 1 else FINE)
    k = _kling(made)["i"]; words = [e[3] for e in ev if e[0] == "still"]
    assert not any("six fingers" in w or "sixth finger" in w for w in words), words
    assert [e[3] for n, e in enumerate(ev) if e[0] == "still" and e[1] == k][1].endswith(CLEAN_WORDS + f" {DIRTY['show']}."), words      # its show, last
    assert [e[3] for e in ev if e[0] == "still" and e[1] == 0][-1].endswith(CLEAN_WORDS), words                                          # a fault's show: the fixed words alone
    assert SH._show("a hand with six fingers, not five") == "" and SH._show("") == "" and SH._show("one calm figure in warm light") == "one calm figure in warm light"
    assert "show" in SH.PICTURE_EYE and "never the fault" in SH.PICTURE_EYE                                                               # the eye is asked for it


@pytest.mark.parametrize("how", ["raises", "unreadable", "none"])
def test_d_an_eye_that_could_not_look_keeps_the_picture_and_the_make_goes_on(tmp_path, monkeypatch, setting, how):
    ep = "SHPMD"
    bad = {"raises": RuntimeError("timed out"), "unreadable": {"frames": []}, "none": None}[how]
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: bad)
    assert sum(1 for e in ev if e[0] == "eye") == 2 * len(made) and [e[2] for e in ev if e[0] == "still"] == [f"{ep}|{s['i']}" for s in made], ev      # T7 (F12): looked at twice each, nothing made again
    assert not [s["i"] for s in made if _of(ev, "clip", s["i"])], ev                                                          # T7 (DH): never read - a still moved by code, no clip bought
    assert ("INFO", f"Short {ep}: {len(made)} pictures looked at as made, 0 made again, 0 still faulty") in lines, lines


@pytest.mark.parametrize("why", ["cell", "door"])
def test_e_f_the_cell_false_or_the_money_door_shut_is_todays_make_call_for_call(tmp_path, monkeypatch, setting, why):
    """(e) SHORT_PICTURE_MEND_ON FALSE and (f) the money door shut: the eye is never called and MD.still is called exactly as on 20d5565 (this test
    passes on that commit too: one picture per made shot, seed <ep>|<i>). MOVED BY MEND 2: a month that pays not even the one look over all the pictures,
    without which the film judge passes no Short, now buys no clip either."""
    ep = "SHPME"
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: DIRTY, cell="FALSE" if why == "cell" else "TRUE",
                               door=(False, "Rs 0 left after this") if why == "door" else None, ends=SH.StillsHeld if why == "door" else None)
    assert bool([e for e in ev if e[0] == "clip"]) == (why == "cell"), ev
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


# ------------------------------------------------------------------ PICTURE CLOCK 15 Dec: the picture eye never costs the Short's job its clock
def _clock(monkeypatch, left):
    """The Short's job clock as make() reads it (shorts2.time_left_min): `left` minutes, None = no clock. Returns the count of its reads."""
    n = {"reads": 0}
    def tl(): n["reads"] += 1; return left
    monkeypatch.setattr(SH, "time_left_min", tl); return n


def test_i_a_look_slower_than_picture_look_s_keeps_its_picture_closes_the_eye_and_the_short_is_made(tmp_path, monkeypatch, setting):
    """BROKEN (15 Dec, found by reading 1e7dd8e): one look (models.ask_vision: three tries of up to 600 s each and a sleep) could hang about 30 minutes
    AFTER earlier clips were paid, and GitHub cuts the Short's job at 60: the money spent and the Short lost. Now a look is waited on PICTURE_LOOK_S at most."""
    ep = "SHPMI"; slow = []
    monkeypatch.setattr(SH, "PICTURE_LOOK_S", 0.2, raising=False)
    def answer(i, n, mk):
        if i == 0 and n == 1: slow.append(threading.current_thread()); time.sleep(1.5); return DIRTY      # a faulty answer, too late to count
        return FINE
    try: ev, made, lines, m = _make(tmp_path, monkeypatch, setting, ep, answer=answer, whole=True)
    finally:
        for t in slow:
            if t is not threading.current_thread(): t.join(5)
    assert len(made) > 1 and [e for e in ev if e[0] == "eye"] == [("eye", 0, "short_picture_mend")], ev      # the slow look alone (its row marked); no later picture looked at
    assert [e[2] for e in ev if e[0] == "still"] == [f"{ep}|{s['i']}" for s in made], ev                       # its picture kept as made: no re-make paid
    warn = [l for lv, l in lines if lv == "WARN" and "picture eye" in l]
    assert warn == [f"Short {ep}: the picture eye did not answer in 0.2 s - the remaining pictures are kept as made; the make goes on"], lines
    assert m and os.path.exists(m["path"]) and m["pictures"] == len(made), m                                   # made, not held
    assert ("INFO", f"Short {ep}: 0 pictures looked at as made, 0 made again, 0 still faulty; then the eye was closed (no answer in 0.2 s) and the rest kept as made") in lines, lines


def test_j_under_picture_eye_left_min_of_the_jobs_clock_no_picture_is_looked_at_and_the_short_stops_before_its_clips(tmp_path, monkeypatch, setting):
    """BROKEN (15 Dec): make() read the job's clock once (MAKE_MIN) and then looked at every picture, whatever the job still had. MOVED BY MEND 2: the make
    went on to a film the judge can never pass (no look over all its pictures fits either); now it stops here, its place owed."""
    ep = "SHPMJ"; _clock(monkeypatch, 24)
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: DIRTY, ends=SH.StillsHeld)
    assert not [e for e in ev if e[0] == "eye"] and [e[2] for e in ev if e[0] == "still"] == [f"{ep}|{s['i']}" for s in made], ev      # no look, no re-make
    assert not [e for e in ev if e[0] == "clip"], ev                                                                                   # T7 (DH): no clip bought on a picture nobody read - and none on any other
    warn = [l for lv, l in lines if lv == "WARN" and "picture eye" in l]
    assert warn == [f"Short {ep}: 24 minutes of the job are left (the picture eye needs 25) - the remaining pictures are kept as made; the make goes on"], lines
    from whatifs import publicdoor as PD
    a, e = PD.stills_answer(ep); assert a == "void" and e["why"].startswith("the job's clock"), (a, e)                                 # why it stopped, on its record


@pytest.mark.parametrize("left", [40, None])
def test_k_with_time_to_spare_or_no_job_clock_the_pictures_are_looked_at_as_before_the_clock_read_before_each_look(tmp_path, monkeypatch, setting, left):
    ep = "SHPMK"; reads = _clock(monkeypatch, left)
    ev, made, lines, _ = _make(tmp_path, monkeypatch, setting, ep, answer=lambda i, n, mk: DIRTY if (i == _kling(mk)["i"] and n == 1) else FINE)
    k = _kling(made)["i"]; looks = sum(1 for e in ev if e[0] == "eye")
    assert looks == len(made) + 1 and [e[2] for e in ev if e[0] == "still" and e[1] == k] == [f"{ep}|{k}", f"{ep}|{k}|eye1"], ev
    assert reads["reads"] == looks + 1, (reads, looks)                                                         # the job's clock read before EACH look - and once more before the one look over all of them (STAGE 1B J4/J5)
    assert not [l for lv, l in lines if lv == "WARN" and "picture eye" in l], lines
    assert ("INFO", f"Short {ep}: {len(made)} pictures looked at as made, 1 made again, 0 still faulty") in lines, lines


def test_l_the_picture_clock_pins():
    assert SH.PICTURE_EYE_LEFT_MIN > SH.MAKE_MIN and SH.PICTURE_EYE_LEFT_MIN == SH.MAKE_MIN + 5 and 0 < SH.PICTURE_LOOK_S <= 60
    assert SH.PICTURE_LOOK_S / 60 < SH.PICTURE_EYE_LEFT_MIN - SH.MAKE_MIN      # one look at its bound stays inside the eye's margin over MAKE_MIN
