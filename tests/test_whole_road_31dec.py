"""31 Dec 2026: a painted film was walked from its scenes to its end before its third start. Each of these stopped it or threw its clips away. No key, no network, no machine."""
import json, os, sys
import pytest
from whatifs import comicfilm as CF, core, freemotion as FM, paintalive as PA, setfilm as SF
sys.path.insert(0, os.path.dirname(__file__))
from test_paintalive_30dec import _eye, _film, _took


def _flow(s):
    for n in (1, 2): s["painted"]["plans"][n]["layers"][0]["flow"] = f"told{n}"
    return s


def test_a_flowing_scene_without_a_clip_is_no_frozen_picture(tmp_path):
    from whatifs import paintlive as PL
    import numpy as np
    s = _flow(_film(tmp_path)); P = s["painted"]["plans"]; name = PA.name_of(P[1])
    PA.lay(P, {"views": {name: {"pic": "fields/v.mp4", "still": "fields/v.png", "secs": 2.0, "head": 0}}})
    assert P[1]["cam"]["push"] == [1, 1] and P[2]["cam"]["push"][1] > 1 and P[0]["cam"]["push"] == [1, 1]      # the clip moves by itself; the painting is neared; no other film changes
    assert PA.name_of(P[1]) == name      # its clip is still found
    PA.lay(P, {}); assert P[1]["cam"]["push"][1] > 1      # its clip is lost: it does not freeze either
    once = json.dumps(P); PA.lay(P, {}); assert json.dumps(P) == once


@pytest.mark.parametrize("paused", (True, False))
def test_a_film_started_by_hand_in_a_pause_may_be_drawn_by_the_machines(monkeypatch, paused):
    from whatifs import governor as G, manage as MG
    p = {"id": "SC1", "title": "t", "step": "scenes", "seconds": 60.0, "pictures_left": 0, "hand": not paused}
    monkeypatch.setattr(MG, "paused", lambda: paused); monkeypatch.setattr(CF, "current", lambda: p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [p] if y]); monkeypatch.setattr(CF, "_keep", lambda q, now=None: None); monkeypatch.setattr(CF, "rest_inr", lambda *a: 0.0)
    monkeypatch.setattr(G, "film_holds", lambda *a: True); monkeypatch.setattr(G, "film_over", lambda *a: None); monkeypatch.setattr(CF, "_waited_out", lambda *a: None); seen = []
    def make(q, wd, now, *a): seen.append(bool(q.get("hand"))); raise CF.Waits("its pictures are being drawn")
    monkeypatch.setattr(CF, "make", make); monkeypatch.setattr(SF, "_BY_HAND", {1})
    CF._film(core.now_utc(), True)
    assert seen == [True]      # K46b join: begun by hand it stays so (JOB K30 D: no later job sends it public)
    from whatifs import stagejob as SJ
    assert SJ._practice(p) is paused      # once the pause is lifted it is no practice any more: such a start would be refused


def test_the_clips_of_yesterday_are_shown_when_there_is_no_money_for_a_new_look(tmp_path, monkeypatch):
    from whatifs import paintfilm as PF
    kept = {}; monkeypatch.setattr(PF, "_dump", lambda p, s, wd: None); monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.update(json=json.dumps(note))); monkeypatch.setattr(SF, "_rows", lambda p: {"alive": kept} if kept else {})
    monkeypatch.setattr(SF, "_back", lambda *a: None); monkeypatch.setattr(SF, "_clock", lambda m: None); monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None); monkeypatch.setattr(FM, "credit_left", lambda: 20.0)
    s, p = _film(tmp_path), {"id": "F", "title": "t"}
    half = lambda what, jobs, ep, film=None: {k: v for k, v in _took(tmp_path)(what, jobs, ep, film=film).items() if k in [j["key"] for j in jobs[:2] if not j.get("seed")]}
    monkeypatch.setattr(PA, "_again_standing", lambda p, script, wd, take, ask, known: known)      # K46b join: without K37's second ask of the same day, which would bring the rest here
    with pytest.raises(CF.Waits): PA.step(p, s, {}, str(tmp_path), take=half, ask=_eye())
    def no(*a, **k): raise CF.Held("money: no room")
    monkeypatch.setattr(CF, "_pays", no); p["still"] = True
    PA.step(p, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0, ask=_eye())
    assert PA.share(s["painted"]["plans"], s["painted"]["alive"]) > 0 and "no room" in s["painted"]["alive"]["why"]


def test_past_the_free_credit_the_machine_leaves_the_films_check_and_its_short_their_money(tmp_path, monkeypatch, setting):
    from whatifs import flowplan as FP
    s = _flow(_film(tmp_path)); asked = []
    monkeypatch.setattr(PA, "_purse", lambda room, fits: (fits(100.0), 0.0)[1]); monkeypatch.setattr(CF, "_fits", lambda p, inr, after: asked.append(inr) or False); monkeypatch.setattr(FM, "credit_left", lambda: 20.0); monkeypatch.setattr(FP, "short_inr", lambda *a: 39.0)
    PA.order({"id": "F"}, s, str(tmp_path), take=lambda *a, **k: {}, ask=_eye()); assert asked[0] == pytest.approx(139.0 + PA._last_looks_inr(None))      # ... and K37 keeps what the check and the door may ask past their usual price


def test_the_first_films_own_paper_is_begun_by_a_hand_start(monkeypatch, setting):
    """Its paper lies ready, told by the present law, and was started by hand before ("hand"); COMIC_ON is FALSE: a hand start films it."""
    from whatifs import setplan as SPL, telling as TL
    for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON"): setting(k, "TRUE")
    setting("COMIC_ON", "FALSE"); now = core.now_utc()
    paper = {"id": "SCFIRST", "idea": "", "title": "The First Film", "step": "ready", "jobs": 0, "plan": {"title": "The First Film"}, "hand": True, "told_by": TL.mark()}
    SPL._row(CF.PAPER, "SCFIRST", now, short_id="", json=SPL._js(paper))
    monkeypatch.setattr(CF, "room", lambda at: True); seen = []
    def make(p, wd, at): seen.append((p["id"], p["step"], p.get("private"))); raise CF.Waits("its voices are being spoken: goes on from here")
    monkeypatch.setattr(CF, "make", make)
    got = CF._film(now, True)
    assert seen == [("SCFIRST", "voice", True)] and got.get("waits") and CF.current()["id"] == "SCFIRST"
