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
    """Both roads go through models._gemini: the file INLINE with the question (as models.ask_video sends it) and LOW asked by the third member of `video`, the
    address with ("low") exactly as ask_sheet does; both carry 1,000 + 8,000 tokens (finding 2: the house's room for a Pro look, stranger.THINK - a room of
    2,000 was cut, paid and read as could not look). The strong role is asked on both."""
    got = {}
    monkeypatch.setattr(FJ, "FAKE", False)
    monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s, j, **k: got.setdefault("file" if "parts" in k else "addr", (role, mt, k)) and "{}")
    FJ.look(make_film(tmp_path / "o.mp4", 6, shot=2)); FJ.look(FJ.address("abcdefghijk"))
    role, mt, k = got["file"]; assert role == FJ.LOOK_ROLE and mt == 1000 and k["think"] == 8000 and k["video"] == (None, 0, "low")
    assert k["parts"][0]["inlineData"]["mimeType"] == "video/mp4" and k["parts"][1] == {"text": FJ.QUESTION}
    role, mt, k = got["addr"]; assert role == FJ.LOOK_ROLE and mt == 1000 and k["think"] == 8000 and k["video"] == (FJ.address("abcdefghijk"), FJ.SECONDS, "low")
    src = open(M.__file__, encoding="utf-8").read()
    assert 'if video and len(video) > 2 and video[2] == "low": body["generationConfig"]["mediaResolution"] = "MEDIA_RESOLUTION_LOW"' in src      # a pin: _gemini turns "low" into LOW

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
    f = tmp_path / "x.mp4"; f.write_bytes(b"0"); monkeypatch.setattr(FJ, "FAKE", False)
    def boom(*a, **k): raise RuntimeError("no answer from https://files.example.com/d/abc123")
    monkeypatch.setattr(M, "_gemini", boom)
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

def test_a_look_that_made_no_call_never_reads_an_older_calls_price(tmp_path, monkeypatch):
    """Finding 4: a look that made no call (refused before it, or failed before Google answered) costs Rs 0 - never the price of the look before it."""
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "FAKE", False, raising=False)
    monkeypatch.setattr(M, "ask_video", lambda *a, **k: None)          # ask_video's own roads that make no call: the cap reached, a file too large
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Gemini 503: down")))
    f = make_film(tmp_path / "o.mp4", 6, shot=2)
    M._note_call("gemini", FJ.LOOK_ROLE, "pro-x", usd=0.05); assert FJ._spent_inr() > 0
    assert FJ.look(f) is None and FJ._spent_inr() == 0.0
    M._note_call("gemini", FJ.LOOK_ROLE, "pro-x", usd=0.05)
    assert FJ.look(FJ.address("abcdefghijk")) is None and FJ._spent_inr() == 0.0

def test_a_failed_look_on_either_road_prints_no_word_of_googles_answer(tmp_path, monkeypatch, capsys):
    """Finding 19 (R5): the repository is public. Google's own error text goes to the private run log only; the public line says a look was void, with a short code."""
    from whatifs import core
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "FAKE", False, raising=False)
    said = 'Gemini 429: {"error": {"message": "Quota exceeded for project 4242 on gemini-x"}}'
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: (_ for _ in ()).throw(RuntimeError(said)))
    f = make_film(tmp_path / "o.mp4", 6, shot=2)
    assert FJ.look(f) is None and FJ.look(FJ.address("abcdefghijk")) is None
    out = capsys.readouterr().out
    assert "Quota" not in out and "4242" not in out and "gemini-x" not in out and out.count("void (transport)") == 2, out
    assert sum(1 for r in core._logbuf if "4242" in r["message"]) == 2

def test_a_look_that_timed_out_or_lost_its_line_is_marked_apart_from_a_429(monkeypatch):
    """Fault A (R2): a timeout, or a connection dropped after the request was sent, may still be billed by Google - its void code is 'lost'; Google's 429 or
    5xx is an answer, not a bill - 'transport'; any other failure - 'error'."""
    import requests
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "FAKE", False, raising=False)
    for e, code in ((requests.exceptions.ReadTimeout(), "lost"), (requests.exceptions.ConnectionError(), "lost"), (RuntimeError("Gemini 429: x"), "transport"),
                    (RuntimeError("Gemini 503: x"), "transport"), (RuntimeError("Gemini 400: x"), "error")):
        monkeypatch.setattr(M, "_gemini", lambda *a, _e=e, **k: (_ for _ in ()).throw(_e))
        assert FJ.look(FJ.address("abcdefghijk")) is None and FJ._VOID["why"] == code, (e, FJ._VOID)
