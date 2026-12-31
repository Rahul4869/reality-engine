"""K37 (5): every part made by a worse way stands on the film's record in one plain line, the weekly card names it, and the better way is tried once more before the film goes public. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import json

import pytest

from whatifs import core, comicfilm as CF, digests as DG, paintalive as PA, paintfilm as PF, paintplan as PP, setplan as SPL, worse as W

NOW = dt.datetime(2026, 12, 31, 3, 0, tzinfo=dt.timezone.utc)


def _view(secs=3.0, moving=True, **more):
    x = {"secs": secs, "layers": [{"pic": "a.png", "film": {"pic": "c.mp4"}}] if moving else [{"pic": "a.png"}, {"pic": "tom.png"}]}
    return dict(x, **more)


def _script(plans, safe=(), sheets=(), alive=None, **paper):
    return {"drawer": "painted", "paper": dict(tell_kind="POWER", **paper), "lines": [], "painted": {"plans": plans, "safe": list(safe), "sheets": list(sheets), "fields": {}, "shots": [{}] * len(plans), "alive": alive if alive is not None else {"pics": {}, "views": {}}}}


def _p(**more): return dict({"id": "SCK37R", "title": "The Kettle That Flew", "idea": "idea-kettle", "plan": {}}, **more)


def test_one_plain_line_a_kind_with_its_scenes(setting):
    setting("PAINTED_ON", "TRUE")
    script = _script([[_view()], [_view(moving=False)], [_view()], [_view(moving=False)]], safe=[2])
    assert W.lines(_p(), script) == ["scenes 2 and 4: only a camera move", "scene 3: a simple stand-in picture, the planned one could not be drawn"]


def test_what_was_made_as_planned_leaves_no_line(setting):
    setting("PAINTED_ON", "TRUE")
    assert W.lines(_p(), _script([[_view()], [_view()]])) == []


def test_the_painter_the_voice_the_music_the_looks_and_the_money_are_named(setting):
    setting("PAINTED_ON", "TRUE")
    sheets = [{"id": "tom", "ready": True, "unlooked": True}, {"id": "yard", "ready": False, "fault": "it was not usable"}]
    p = _p(painted_by={"tom": "pic_google_wide2k"}, voice_notes=["the voice Adam was refused: Bill speaks"], flags={"nosecond": True}, left_out=["third loud cover"])
    got = " | ".join(W.lines(p, _script([[_view()]], sheets=sheets), sounds=[[0.0, "music: EPIC tune"], [9.0, "music: EPIC old hero"]]))
    for want in ("1 painted page by the second painter", "1 painted page could not be painted", "1 painted page that nobody looked at", "another voice speaks", "made by code", "nobody of ours looked", "left out for the money: third loud cover"):
        assert want in got, (want, got)
    assert got.isascii()


def test_the_weekly_card_names_it_in_plain_words(setting):
    SPL._row(CF.PAPER, "SCK37R", NOW - dt.timedelta(days=1), short_id="made: SCK37R", json=SPL._js(_p(worse=["scenes 2 and 4: only a camera move"], closed=core.iso(NOW - dt.timedelta(days=1)))))
    head = DG.head("weekly", NOW)
    assert "The Kettle That Flew" in head and "only a camera move" in head, head
    assert any("scenes 2 and 4: only a camera move" in x for x in DG.own_lines(NOW))
    assert "camera move" not in DG.head("daily", NOW)


def test_a_film_of_last_month_is_not_named_again():
    SPL._row(CF.PAPER, "SCK37OLDW", NOW - dt.timedelta(days=40), short_id="made: x", json=SPL._js(_p(id="SCK37OLDW", worse=["scene 1: only a camera move"], closed=core.iso(NOW - dt.timedelta(days=40)))))
    assert W.week_line(NOW) == ""


def test_a_stand_in_that_answered_is_on_the_films_record(monkeypatch, setting):
    from whatifs import models as M
    M.STOOD.clear()
    def claude(*a, **k): raise RuntimeError("Claude 529 overloaded")
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_claude", claude); monkeypatch.setattr(M, "_gemini", lambda *a, **k: '{"ok": 1}'); monkeypatch.setattr(M, "model", lambda r: "m-" + r)
    monkeypatch.setattr("whatifs.governor.monthly_cap_reached", lambda **k: False); monkeypatch.setattr("whatifs.governor.claude_allowed", lambda *a, **k: True); monkeypatch.setattr("whatifs.governor.opus_allowed", lambda *a, **k: True); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    with M.cost_as("paint_shots"): assert M.ask("story_reader", "s", "p", episode="SCK37R") == {"ok": 1}
    p = _p(); W.take(p)
    assert any("a backup writer answered: the scene plan" in x for x in W.lines(p, _script([[_view()]]))), p


# ------------------------------------------------------------------ tried once more
def test_standing_pictures_are_asked_for_once_more_before_the_film_is_drawn(monkeypatch, setting, tmp_path):
    setting("PAINTED_ON", "TRUE"); setting("PAINT_ALIVE_ON", "TRUE")
    asks = []
    def order(p, script, wd, take=None, ask=None, had=None, **k):
        asks.append(sorted((had or {}).get("pics") or {}))
        return {"pics": dict((had or {}).get("pics") or {}, **{"b.png": {"pic": "fields/alive_b.mp4", "secs": 5.0, "head": 0}}), "views": {}, "asked": 1, "why": ""} if had is not None else {"pics": {"a.png": {"pic": "fields/alive_a.mp4", "secs": 5.0, "head": 0}}, "views": {}, "asked": 2, "why": ""}
    monkeypatch.setattr(PA, "order", order); monkeypatch.setattr(PA, "standing", lambda *a, **k: []); monkeypatch.setattr(PA, "share", lambda plans, known: 0.95 if "b.png" not in (known.get("pics") or {}) else 1.0)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); monkeypatch.setattr(PF, "_dump", lambda *a, **k: None)
    plans = [{"secs": 3.0, "layers": [{"pic": "a.png"}]}, {"secs": 3.0, "layers": [{"pic": "b.png"}]}]
    script = {"lines": [], "painted": {"plans": plans}}; p = _p()
    PA.step(p, script, {"seconds": 6.0}, str(tmp_path), take=object())
    assert asks == [[], ["a.png"]] and "b.png" in script["painted"]["alive"]["pics"] and p["alive_again"]
    script["painted"]["alive"].pop("said", None); PA.step(p, script, {"seconds": 6.0}, str(tmp_path), take=object())
    assert len(asks) == 2      # once, never twice


def test_a_stand_in_shot_is_asked_for_once_more_and_a_good_one_replaces_it(monkeypatch):
    shots = [{"n": k + 1, "t0": 40.0 + k, "t1": 41.0 + k} for k in range(30)]; asks = []
    monkeypatch.setattr(PP, "shots_missing", lambda paper, sheets, shots_list, missing, *a, **k: asks.append(list(missing)) or {7: {"n": 8, "new": True, "t0": 47.0, "t1": 48.0}})
    monkeypatch.setattr(PF, "_dump", lambda *a, **k: None); monkeypatch.setattr(PF, "_ask_purse", lambda p: None); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(CF, "_sent", lambda *a, **k: None); monkeypatch.setattr(CF, "_back_in", lambda *a, **k: None)
    script = {"painted": {"shots": shots, "safe": [7, 20]}}; p = _p()
    PF._safe_again(p, script, "", [], [], None, None, None); PF._safe_again(p, script, "", [], [], None, None, None)
    assert asks == [[7, 20]] and script["painted"]["safe"] == [20] and script["painted"]["shots"][7]["new"] and script["painted"]["shots"][6] == {"n": 7, "t0": 46.0, "t1": 47.0}      # what is good stays


def test_a_page_that_could_not_be_painted_is_ordered_once_more(monkeypatch):
    from whatifs import paintbuy as PB
    asks = []
    monkeypatch.setattr(PB, "sheet_ready", lambda fid, sheet, wd=None, **k: asks.append(sheet["id"]) or {"ready": True, "fields": [{"name": "y1", "file": "y.png", "ok": True}], "points": None})
    monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(CF, "_sent", lambda *a, **k: None); monkeypatch.setattr(CF, "_back_in", lambda *a, **k: None); keep = lambda sh, rec: sh.update(ready=rec["ready"])
    said = "the painted sheet x was not bought: the seller or the money stop said no."
    sheets = [{"id": "tom", "ready": True}, {"id": "yard", "ready": False, "fault": said, "text": "a yard"}, {"id": "cause", "ready": False, "fault": "money stop: left out", "text": "x"},
              {"id": "painted", "ready": False, "fault": "the 4 fields do not show the same being.", "text": "y"}, {"id": "had2", "ready": False, "fault": said, "text": "z"}]
    p = _p(cause_sheet_left="cause", painted_twice={"had2|abc": "fault"})      # a refused painting has had its second (K33 e)
    PF._sheets_again(p, sheets, "", keep, cause="cause"); PF._sheets_again(p, sheets, "", keep, cause="cause")
    assert asks == ["yard"] and sheets[1]["ready"] and not sheets[2]["ready"]


def test_a_field_that_could_not_be_enlarged_is_tried_once_more_and_counted(monkeypatch, tmp_path):
    from whatifs import paintbuy as PB, storylarge as LG
    tries = []
    def larger(a, b): tries.append(a); raise RuntimeError("the enlarger broke")
    monkeypatch.setattr(LG, "on", lambda: True); monkeypatch.setattr(LG, "larger", larger)
    f = tmp_path / "x.png"; f.write_bytes(b"x"); PB.SMALL.clear()
    assert PB._enlarge(str(f), "SCK37R") == str(f) and len(tries) == 2 and PB.SMALL["SCK37R"] == {"x.png"}


def test_a_loud_thumbnail_that_failed_is_tried_once_more(monkeypatch, setting, tmp_path):
    from whatifs import loudcover as LC
    setting("PAINTED_ON", "TRUE"); setting("LOUD_COVER_ON", "TRUE")
    tries = []
    def make(p, script, wd, ref=None):
        tries.append(1)
        if len(tries) == 1: raise RuntimeError("the painter did not answer")
        return ["a", "b"]
    one = tmp_path / "1.jpg"; one.write_bytes(b"x"); two = tmp_path / "2.jpg"; two.write_bytes(b"x")
    monkeypatch.setattr(LC, "make", make); monkeypatch.setattr(LC, "pick", lambda c, *a, **k: [str(one), str(two)] if c else []); monkeypatch.setattr(PF, "_main_face_ref", lambda *a: None)
    p = _p(); assert PF.covers(p, {"painted": {}}, str(tmp_path)) == [str(one), str(two)] and len(tries) == 2 and not p.get("cover_stills")
