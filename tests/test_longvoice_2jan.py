"""A PAID VOICE IS NEVER HELD FOR A FEW SECONDS (2 Jan 2027): over the film's length its pauses give way first; what is still longer is a film up to 750 s while its money reaches. Offline, made-up stories only."""
import copy, json, os
import pytest
from tests.test_comicfilm import NOW, bought_drawings, road      # noqa: F401  the offline road of a comic film
from whatifs import comicfilm as CF


def length(sec, tmp_path, **kw):
    p = {"id": "SCLONG", "title": "T", "step": "voice", "plan": {}, "retold": 1, **kw}; CF._length(p, {"seconds": float(sec)}, str(tmp_path)); return p


def test_700_seconds_go_on_and_the_film_is_made(road, monkeypatch):
    from tests import test_comicfilm as T
    monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0)); monkeypatch.setattr(T, "LINE_S", 70.0); monkeypatch.setattr(CF, "_quicker", lambda p, v, wd, over: v); monkeypatch.setattr(CF, "_longer_fits", lambda p, sec: sec == 700.0)
    r = CF.run(NOW); assert r["ok"] and sum(c[0] == "script" for c in road.calls) == 1, r


def test_750_is_the_last_second_and_751_is_held_as_today(tmp_path, monkeypatch):
    monkeypatch.setattr(CF, "_longer_fits", lambda p, sec: True)
    length(700, tmp_path); length(750, tmp_path)
    with pytest.raises(CF.GiveWay, match="751 s long"): length(751, tmp_path)


def test_700_is_held_where_its_price_does_not_fit_under_the_stop(tmp_path, monkeypatch):
    monkeypatch.setattr(CF, "_had", lambda fid: 300.0); monkeypatch.setattr(CF, "_painted_counting", lambda p: True); seen = []
    monkeypatch.setattr(CF, "_painter_rest", lambda p, sec, eye=True, gate=False: seen.append((p["seconds"], sec, eye, gate)) or 200.0)
    monkeypatch.setattr(CF, "stop", lambda p, after="": 500.0); length(700, tmp_path); assert seen == [(700.0, 700.0, False, True)]
    monkeypatch.setattr(CF, "stop", lambda p, after="": 499.0)
    with pytest.raises(CF.GiveWay): length(700, tmp_path)


def test_no_stop_is_raised_and_a_price_that_cannot_be_read_holds(tmp_path, monkeypatch):
    def broken(*a, **k): raise RuntimeError("no price")
    monkeypatch.setattr(CF, "stop", broken)
    with pytest.raises(CF.GiveWay): length(700, tmp_path)


def test_640_and_690_are_as_before_and_ask_no_price(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(CF, "_longer_fits", lambda *a: pytest.fail("no price is asked"))
    p = length(640, tmp_path); assert p == {"id": "SCLONG", "title": "T", "step": "voice", "plan": {}, "retold": 1} and capsys.readouterr().out == ""
    length(690, tmp_path); assert "a little outside 440 to 660: it goes on" in capsys.readouterr().out


@pytest.mark.parametrize("sec,held", [(640, False), (700, False), (751, False), (760, True)])
def test_the_finished_film_s_check_lets_through_what_went_on(monkeypatch, sec, held):
    from whatifs import comiccheck as CC, qc as QC, setjudge as SJ
    class Enough(Exception): pass
    def stop(path): raise Enough
    monkeypatch.setattr(QC, "check_video", lambda path, s, **k: (True, {"duration": (True, float(sec)), "has_video": (True, CC.SIZE), "no_long_black": (True, ""), "has_audio": (True, "")})); said = []
    monkeypatch.setattr(CC, "_at", lambda t, what: said.append(what) or what); monkeypatch.setattr(SJ, "bars", stop)
    with pytest.raises(Enough): CC.code_faults("film.mp4", {"rows": [], "clock": {}, "seconds": float(sec), "drawer": "painted"})
    assert any(x.startswith("length:") for x in said) == held
