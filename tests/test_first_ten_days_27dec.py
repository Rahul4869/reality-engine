"""Tests for the 7 findings (>=90% certainty, <15 lines mend) from first_ten_days.md.
Each test is verified RED on untouched 35e07e4df6b7b9fae5607d4e2d95aa3250da38d3 and GREEN after mending."""
import datetime as dt
import json
import pytest

from whatifs import (
    builds as BLD,
    comicfilm as CF,
    core,
    facts as FCT,
    governor as G,
    publicdoor as DOOR,
    quietday as QD,
    scenecut as SC,
    setfilm as SF,
    setplan as SPL,
    stagejob as SJ,
)

NOW = dt.datetime(2026, 12, 31, 10, 0, tzinfo=dt.timezone.utc)
JAN1 = dt.datetime(2027, 1, 1, 9, 41, tzinfo=dt.timezone.utc)


def _set(key, val):
    core.set_setting(key, str(val))


def test_f1_publicdoor_sweep_judges_comic_film_when_shorts_judge_unready(monkeypatch):
    """Finding 1: comicfilm uses comiccheck.verdict (not Shorts' filmjudge), so sweep() must not stall forever when judge_ready() is False."""
    fid = "SC202612310001"
    core.store().append("Specials", [{
        "id": fid, "kind": CF.KIND, "format": CF.FORMAT, "title": "What If You Found A Map",
        "status": DOOR.NO_VERDICT, "file": "drive:f1", "ts": core.iso(NOW), "sec": 600, "yt_id": "",
    }])
    called = []
    monkeypatch.setattr(DOOR, "judge_ready", lambda *a, **k: (False, "no stills proof"))
    monkeypatch.setattr(DOOR, "waiting", lambda now=None: [(fid, CF.KIND, "drive:f1")])
    monkeypatch.setattr(DOOR, "_judge", lambda: (lambda ep, kind, path: (called.append((ep, kind)), ("pass", {"digest": "abc", "version": "1"}))[1]))
    out = DOOR.sweep(NOW, only=fid)
    assert fid in out["judged"] and called == [(fid, CF.KIND)]


def test_f2_stagejob_resets_draws_after_again_redraw(monkeypatch, tmp_path):
    """Finding 2: _again() increments p['again'] (not p['rounds']); stagejob must reset draws/drawing instead of raising Held."""
    rows = [{"line": 0, "word": 0, "kind": "scene", "place": "kitchen"}]
    clock = {"words": [{"w": "hi", "t0": 0.0, "t1": 2.0}], "lines": [{"first": 0, "last": 0, "who": ""}]}
    script, v = {"rows": rows, "drawer": "stage"}, {"clock": clock, "seconds": 2.0}
    p = {"id": "SC2", "step": "scenes", "rounds": 0, "again": 1, "draw_round": 0, "draws": 3, "drawing": core.iso(NOW - dt.timedelta(minutes=5))}
    sent = []
    monkeypatch.setattr(SF, "_rows", lambda _p: {})
    monkeypatch.setattr(SJ, "_keep", lambda _p: None)
    monkeypatch.setattr(BLD, "dispatch", lambda w, i, ref="main": sent.append((w, i)) or True)
    from whatifs import machine_time as MT
    monkeypatch.setattr(MT, "repo_public", lambda: True)
    with pytest.raises(SF.Waits, match="drawn"):
        SJ.scenes(p, script, v, str(tmp_path), NOW)
    assert p["draws"] == 1 and sent == [("stage.yml", {"film": "SC2", "road": "machines"})]


def test_f3_scenecut_marks_done_when_no_second_scene_exists(monkeypatch, tmp_path):
    """Finding 3: when 1 Short is already made and choose() finds no 2nd scene, st['no'] must be non-empty so due() does not loop every 2h."""
    lid = "SC202612310003"
    core.store().append("Specials", [{
        "id": lid, "kind": CF.KIND, "format": CF.FORMAT, "title": "What If You Kept A Secret",
        "status": "POSTED", "yt_id": "yt3", "ts": core.iso(NOW - dt.timedelta(hours=5)), "sec": 600,
    }])
    SC._keep(lid, {"made": [{"ep": "SH1", "scene": 0, "at": core.iso(NOW - dt.timedelta(hours=3))}], "now": None, "no": ""}, NOW)
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "yt_status", lambda _y: "public")
    def fake_back(_film, dst, what):
        import os
        os.makedirs(dst, exist_ok=True)
        if what == "script":
            open(os.path.join(dst, "script.json"), "w").write(json.dumps({"drawer": "stage", "rows": [], "lines": []}))
        elif what == "voice":
            open(os.path.join(dst, "voice.json"), "w").write(json.dumps({"clock": {"words": [], "lines": []}, "units": []}))      # a voice always carries its units
        return {what: {}}
    monkeypatch.setattr(SF, "_back", fake_back)
    monkeypatch.setattr(SC, "choose", lambda *_a, **_k: None)
    monkeypatch.setattr(SC, "WORK", str(tmp_path))
    _set("SCENE_ON", "TRUE")
    res = SC._run(lid, NOW)
    assert res["ok"] is False
    assert SC._state(lid)["no"] != ""
    assert SC.due(NOW) == ""


def test_f4_scenecut_due_ignores_scheduled_not_yet_public_long_film(monkeypatch):
    """Finding 4: a long film uploaded with a future publish_at (status POSTED) must not trigger scenecut.due() before its public hour."""
    lid = "SC202612310004"
    future = NOW + dt.timedelta(hours=30)
    core.store().append("Specials", [{
        "id": lid, "kind": CF.KIND, "format": CF.FORMAT, "title": "What If You Saw Tomorrow",
        "status": "POSTED", "yt_id": "yt4", "ts": core.iso(NOW), "sec": 600,
    }])
    CF._try(lid, {"n": 0, "at": core.iso(future)}, NOW)
    _set("SCENE_ON", "TRUE")
    assert SC.due(NOW) == ""
    assert SC.due(future + dt.timedelta(minutes=5)) == lid


def test_f5_comicfilm_resume_holds_only_remaining_steps_not_full_film(monkeypatch):
    """Finding 5: resuming a film whose script/voice/pictures are already done must hold rest_inr(p, after), not rest_inr(p, '')."""
    p = {
        "id": "SC202612310005", "title": "What If You Never Slept", "step": "scenes",
        "seconds": 600.0, "pictures_all": 6, "pictures_left": 0, "jobs": 1,
    }
    held_amounts = []
    monkeypatch.setattr(CF, "current", lambda: p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [p] if y])
    monkeypatch.setattr(CF, "_keep", lambda *_a, **_k: None)
    monkeypatch.setattr(G, "film_holds", lambda ep, inr: (held_amounts.append(inr), False)[1])
    monkeypatch.setattr(G, "film_over", lambda: None)
    res = CF._film(NOW, private=False)
    assert res["ok"] is False and held_amounts
    assert held_amounts[0] < CF.rest_inr(p, "")
    assert held_amounts[0] == pytest.approx(CF.rest_inr(p, "pictures"), rel=1e-6)


def test_f6_quietday_alive_recognizes_due_comic_film_and_scenecut(monkeypatch):
    """Finding 6: with COMIC_ON=TRUE, SCENE_ON=TRUE, STORY_3D_ON=FALSE, quietday._alive() must stay awake when comicfilm or scenecut is due."""
    _set("COMIC_ON", "TRUE")
    _set("SCENE_ON", "TRUE")
    _set("STORY_3D_ON", "FALSE")
    from whatifs import publicdoor as PD, shorts2 as SH2
    monkeypatch.setattr(PD, "may_start", lambda *a, **k: (False, "off"))
    monkeypatch.setattr(SH2, "due", lambda *a, **k: False)
    monkeypatch.setattr(CF, "due", lambda now=None: "film")
    monkeypatch.setattr(SC, "due", lambda now=None: "")
    assert QD._alive(NOW) != ""
    monkeypatch.setattr(CF, "due", lambda now=None: "")
    monkeypatch.setattr(SC, "due", lambda now=None: "SC202612310006")
    assert QD._alive(NOW) != ""


def test_f7_facts_jan1_line_does_not_freeze_after_single_film(monkeypatch):
    """Finding 7: on 1 Jan 2027 (day 1 of 31), spending Rs 530 (1 film + morning jobs) must not trip FACTS_OVER and freeze comicfilm.room()."""
    _set("COMIC_ON", "TRUE")
    _set("BUDGET_FLOOR_INR", "13250")
    _set("BUDGET_CEILING_INR", "13250")
    monkeypatch.setattr(G, "cap_inr", lambda: 13250.0)
    monkeypatch.setattr(G, "own_spend_inr", lambda now=None: 530.0)
    monkeypatch.setattr(G, "costs_unread", lambda: False)
    FCT._money(JAN1)
    assert not FCT.held(JAN1)
