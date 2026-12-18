"""JOB 28 J3: one question, both roads, low resolution, 3,000 output tokens, nothing kept but numbers and a short reason."""
import os
from whatifs import filmjudge as FJ, models as M
from tests.s1j_kit import make_film

GOOD = {"opening_act": "yes", "same_figure": "yes", "explaining": "yes", "captions_ok": "yes", "look_ok": "yes", "ends_clean": "yes", "design_changes": "no", "score": 7, "why": "clear"}

def test_ours_and_theirs_get_the_same_question(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(M, "FAKE", False, raising=False)
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE})      # the world says who answered: the strong model
    monkeypatch.setattr(M, "ask_video", lambda system, prompt, src, **k: seen.append((system, prompt, "file", k)) or GOOD)
    monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s, j, **k: seen.append((system, prompt, "addr", k)) or __import__("json").dumps(GOOD))
    f = make_film(tmp_path / "o.mp4", 6, shot=2)
    assert FJ.look(f)["score"] == 7 and FJ.look(FJ.address("abcdefghijk"))["score"] == 7
    assert seen[0][:2] == seen[1][:2] == (FJ.SYSTEM, FJ.QUESTION)

def test_both_roads_ask_low_resolution_and_cap_the_answer(tmp_path, monkeypatch):
    """The file road goes through models.ask_video (its inline part asks LOW itself); the address road passes ("low") exactly as ask_sheet does; both carry 1,000 + 2,000 tokens."""
    got = {}
    monkeypatch.setattr(FJ, "FAKE", False)
    monkeypatch.setattr(M, "ask_video", lambda system, prompt, src, **k: got.setdefault("file", k) and GOOD)
    monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s, j, **k: got.setdefault("addr", (mt, k)) and "{}")
    FJ.look(make_film(tmp_path / "o.mp4", 6, shot=2)); FJ.look(FJ.address("abcdefghijk"))
    assert got["file"]["max_tokens"] == 1000 and got["file"]["think"] == 2000 and got["file"]["role"] == FJ.LOOK_ROLE
    mt, k = got["addr"]; assert mt == 1000 and k["think"] == 2000 and k["video"][2] == "low"
    src = open(M.__file__, encoding="utf-8").read()
    assert 'video=(None, 0, "low")' in src      # the inline road of models.ask_video asks LOW (a pin: the file road has no argument of its own)

def test_an_unreadable_film_is_void_never_pass(monkeypatch):
    monkeypatch.setattr(FJ, "FAKE", False)
    for bad in (None, {}, {"score": "x", "opening_act": "yes"}, {"score": 11, "opening_act": "yes"}, {"score": 5, "opening_act": "maybe"}, "text"):
        monkeypatch.setattr(M, "_gemini", lambda *a, **k: __import__("json").dumps(bad) if bad is not None else (_ for _ in ()).throw(RuntimeError("down")))
        assert FJ.look(FJ.address("abcdefghijk")) is None
    assert FJ.planted_flag("text", {}, None) is False and FJ.clean_passed({"fade": False}, None) is False

def test_nothing_of_theirs_but_numbers_and_a_short_why_is_kept(monkeypatch):
    long = dict(GOOD, why="x" * 400, extra_field="their words", title="a title")
    a = FJ._clean(long)
    assert len(a["why"]) <= 120 and set(a) == {"opening", "score", "why", "same_figure", "explaining", "captions_ok", "look_ok", "ends_clean", "design_changes"}
    assert FJ._clean(dict(GOOD, same_figure="none"))["same_figure"] is None

def test_a_failed_look_prints_nothing_of_the_error_where_anyone_can_read_it(monkeypatch, capsys, tmp_path):
    """The repository is public: the line a workflow prints is content-free; the error's own text stays in the private run log."""
    from whatifs import models as M, core
    f = tmp_path / "x.mp4"; f.write_bytes(b"0")
    def boom(*a, **k): raise RuntimeError("no answer from https://files.example.com/d/abc123")
    monkeypatch.setattr(M, "ask_video", boom)
    assert FJ.look(str(f)) is None
    out = capsys.readouterr().out
    assert "film judge: a look failed" in out and "example.com" not in out and "abc123" not in out, out
    assert any("abc123" in r["message"] for r in core._logbuf)

def test_a_look_answered_by_a_weaker_model_is_void(tmp_path, monkeypatch):
    """models._gemini falls to the cheap model when the strong one is missing: a taste call a cheap model made is never counted (models.last_call says who answered)."""
    monkeypatch.setattr(FJ, "FAKE", False); f = make_film(tmp_path / "o.mp4", 6, shot=2)
    monkeypatch.setattr(M, "ask_video", lambda system, prompt, src, **k: GOOD)
    monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s, j, **k: __import__("json").dumps(GOOD))
    monkeypatch.setattr(M, "last_call", lambda: {"role": "gem_flash", "usd": 0.01})
    assert FJ.look(f) is None and FJ.look(FJ.address("abcdefghijk")) is None
    monkeypatch.setattr(M, "last_call", lambda: {})
    assert FJ.look(f) is None                                                      # nobody on record = nobody strong
    monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE, "usd": 0.01})
    assert FJ.look(f)["score"] == 7 and FJ.look(FJ.address("abcdefghijk"))["score"] == 7
