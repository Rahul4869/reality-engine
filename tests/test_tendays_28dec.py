"""The first ten days after the start: four faults found by playing them (28 Dec 2026). Offline, WI_FAKE=1."""
import copy, datetime as dt, json, os, re, subprocess

import pytest
from whatifs import core, publicdoor as DOOR, scenecut as SC, setfilm as SF, silence as SIL

NOW = dt.datetime(2026, 12, 28, 9, 0, tzinfo=dt.timezone.utc)
LID = "TD20261227090000"


def _long():
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=1)), "id": LID, "kind": "setfilm", "format": "comic",
                                      "title": "What if your kettle could fly?", "yt_id": "vidTD12345678", "status": "POSTED"}])


def _painted_film(tmp_path, monkeypatch, setting, keep_fields):
    from tests import test_paintcut_28dec as TPC
    from whatifs import paintcut as PC, paintplan as PP, publish as PUB, shorts2 as SH
    folder = str(tmp_path / "fields")
    fields, ppfiles = TPC.paint_set(folder)
    names = ("place_wide", "keeper_stand")
    fields = {k: fields[k] for k in names}; ppfiles = {k: ppfiles[k] for k in names}
    shot = {"n": 1, "lines": [0], "start": 0.0, "seconds": 500.0, "secs": 500.0, "words": "keeper", "size": "whole",
            "layers": [{"place": "place_wide"}, {"alive": "keeper_stand", "size": "whole", "at": "centre"}], "camera": "push"}
    plan = PP.plan(shot, ppfiles)
    script, voice = TPC._row_film()
    script["painted"] = {"sheets": [{"id": "s1", "ready": True, "fields": [{"name": n} for n in names]}],
                         "fields": fields, "shots": [shot], "plans": [plan]}
    wd = str(tmp_path / "long"); os.makedirs(wd)
    for name, val in (("script.json", script), ("voice.json", voice)):
        with open(os.path.join(wd, name), "w", encoding="utf-8", newline="\n") as f: json.dump(val, f)
    open(os.path.join(wd, "film.mp4"), "wb").close()
    open(os.path.join(wd, "comic.json"), "w", encoding="utf-8").write("{}")
    p = {"id": LID}
    SF._store(p, "script", wd, ["script.json"]); SF._store(p, "voice", wd, ["voice.json"])
    SF._store(p, "film", wd, ["film.mp4", "comic.json"])
    if keep_fields:
        SF._store(p, "paint-s1", folder, ["place_wide.png", "keeper.png"])
    _long()
    setting("SCENE_ON", "TRUE"); setting("PAINTED_ON", "TRUE")
    monkeypatch.setattr(SC, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    monkeypatch.setattr(SC, "hook_words", lambda *a, **k: {"hook": "A keeper stands", "title": "A keeper stands now", "words_by": "wish"})
    monkeypatch.setattr(SC, "_finish", lambda *a, **k: {"ok": True, "id": "SH1"})
    return TPC, folder


def test_a_painted_scene_fetches_the_field_picture_from_its_paint_row(tmp_path, monkeypatch, setting):
    from whatifs import paintcut as PC, paintlive as PL
    TPC, folder = _painted_film(tmp_path, monkeypatch, setting, keep_fields=True)
    seen = []
    monkeypatch.setattr(PC, "draw", lambda ups, folder_, wd, out: seen.extend(ups) or open(out, "wb").close() or out)
    got = SC.run(LID, NOW)
    assert got["ok"] and seen
    plan = seen[0]
    assert plan["layers"] and any(str(L.get("pic") or "").endswith("keeper.png") for L in plan["layers"] if isinstance(L, dict))
    src = os.path.join(str(tmp_path / "work"), f"{LID}_scene", "film")
    frame = TPC._frame(plan, src)
    TPC._blob(frame, TPC.SKIN, tol=45)


def test_a_painted_scene_with_no_picture_raises_and_counts_the_try(tmp_path, monkeypatch, setting):
    from whatifs import paintcut as PC
    _painted_film(tmp_path, monkeypatch, setting, keep_fields=False)
    monkeypatch.setattr(PC, "draw", lambda *a, **k: pytest.fail("nothing may be drawn without its painted pictures"))
    got = SC.run(LID, NOW)
    assert not got["ok"] and "shot 1" in got["why"] and ("place_wide" in got["why"] or "keeper_stand" in got["why"])
    st = SC._state(LID)
    assert st["now"] and st["now"]["tries"] == 1
    assert not os.path.exists(os.path.join(str(tmp_path / "work"), f"{LID}_scene", "silent.mp4"))


def test_an_empty_claude_credit_does_not_stop_a_scene_short(monkeypatch):
    from whatifs import shorts2 as SH, unwatched as UNW
    asked = []
    monkeypatch.setattr(UNW, "claude_waits", lambda now=None: asked.append(1) or "Claude's credit is used up and no written story lies ready")
    monkeypatch.setattr(SH, "hand_full", lambda *a, **k: "")
    monkeypatch.setattr(DOOR, "felt_lock", lambda: "")
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (False, "the film judge is not ready"))
    ok, why = DOOR.may_start("short")
    assert not ok and "Claude's credit is used up" in why and len(asked) == 1
    asked.clear()
    ok, why = DOOR.may_start("short", scene=True)
    assert not ok and "film judge is not ready" in why and asked == []


def test_an_empty_google_balance_still_refuses_a_scene_short(monkeypatch):
    from whatifs import shorts2 as SH, unwatched as UNW
    monkeypatch.setattr(UNW, "claude_waits", lambda now=None: "")
    monkeypatch.setattr(SH, "hand_full", lambda *a, **k: "")
    monkeypatch.setattr(DOOR, "felt_lock", lambda: "")
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, ""))
    monkeypatch.setattr(DOOR, "google_short", lambda form=None: "no new Short is started. Google's balance does not hold one (its count)")
    monkeypatch.setattr(DOOR, "_google_counts", lambda form: (0.0, 100.0))
    ok, why = DOOR.may_start("short", scene=True)
    assert not ok and "Google" in why


def test_three_open_papers_three_sentences():
    def paper(p): core.store().replace("Stories", [{"id": p.get("id", "P1"), "kind": "comicfilm", "short_id": "", "json": json.dumps(p)}])
    paper({"step": "script", "jobs": 2})
    assert SIL.long_reason(NOW) == "one is being made and has not got through (step script, 2 jobs so far)"
    paper({"step": "writing", "jobs": 1})
    assert SIL.long_reason(NOW) == "the next film is written and waits for its turn"
    paper({"step": "script", "jobs": 3, "away": {"painted": core.iso(NOW)}})
    assert SIL.long_reason(NOW) == "one is waiting for its painted pictures"
    paper({"step": "script", "jobs": 3, "pic_since": core.iso(NOW)})
    assert SIL.long_reason(NOW) == "one is waiting for its painted pictures"
    paper({"step": "script", "jobs": 3, "after": core.iso(NOW)})      # a rest for money or for Claude's order says no pictures
    assert SIL.long_reason(NOW) == "one is being made and has not got through (step script, 3 jobs so far)"


def test_the_sets_job_is_one_of_the_film_steps():
    src = open(os.path.join(os.path.dirname(core.__file__), "manage.py"), encoding="utf-8").read()
    m = re.search(r'log\(f"([^"{]+): \{scrub\(x\)\}"', src[src.index("from whatifs import setfilm as SF; SF.start()"):])
    assert m and m.group(1) == "the sets' job was not started"
    assert m.group(1) in SIL.FILM_STEPS
