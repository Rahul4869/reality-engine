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
    assert 'if video and len(video) > 2 and video[2] in MEDIA_ROADS: body["generationConfig"]["mediaResolution"] = MEDIA_ROADS[video[2]]' in src and M.MEDIA_ROADS["low"] == "MEDIA_RESOLUTION_LOW"      # a pin: _gemini turns "low" into LOW (JOB 51: through MEDIA_ROADS, which also holds "high"; tests/test_job51_high_detail.py sends it)

def test_an_unreadable_film_is_void_never_pass(monkeypatch):
    monkeypatch.setattr(FJ, "FAKE", False)
    for bad in (None, {}, {"score": "x", "opening_act": "yes"}, {"score": 11, "opening_act": "yes"}, {"score": 5, "opening_act": "maybe"}, "text"):
        monkeypatch.setattr(M, "_gemini", lambda *a, **k: __import__("json").dumps(bad) if bad is not None else (_ for _ in ()).throw(RuntimeError("down")))
        assert FJ.look(FJ.address("abcdefghijk")) is None
    assert FJ.planted_flag("text", {}, None) is False and FJ.clean_passed([None, None]) is False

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

# ---- JOB 31 F1: the judge reads Gemini's real answers (the first paid run answered every call and 32 of 68 were refused by _clean) ----------------------
_YN = ("same_figure", "explaining", "captions_ok", "look_ok", "ends_clean", "design_changes")

def test_an_answer_with_its_reason_after_the_word_is_read():
    """The model copies the question's form and writes its reason after the word: the FIRST WORD is the answer. An echo of the form's own choices
    ("yes|partly|no ...") is no answer; a word the form does not know stays unread."""
    for said, want in (("Yes (a hand reaches into the frame)", 1.0), ("partly - the first cut comes late", 0.5), ("No.", 0.0), ('"Yes"', 1.0), ("**partly**", 0.5), ("NO, nothing happens", 0.0)):
        a = FJ._clean(dict(GOOD, opening_act=said)); assert a is not None and a["opening"] == want, (said, a)
    a = FJ._clean(dict(GOOD, same_figure="Yes (the same woman in every shot)", explaining="No.", captions_ok="no - they sit over the middle", look_ok="Yes, clean",
                       ends_clean="yes (on its last line)", design_changes="No (one style throughout)"))
    assert [a[k] for k in _YN] == [True, False, False, True, True, False], a
    assert FJ._clean(dict(GOOD, same_figure="None (no figure at all)"))["same_figure"] is None          # none = no figure: no answer, never a yes
    for echo in ("yes|partly|no (in the first 3 seconds does something happen)", "yes/no", "maybe (hard to say)", "", "not really", "yesterday"):
        assert FJ._clean(dict(GOOD, opening_act=echo)) is None, echo                                    # the opening refuses the whole answer, as before
        assert FJ._clean(dict(GOOD, look_ok=echo))["look_ok"] is None, echo                             # a yes/no field is no answer, never True

def test_a_one_item_list_is_read():
    a = FJ._clean([dict(GOOD, opening_act="partly (slow start)")]); assert a is not None and a["opening"] == 0.5 and a["score"] == 7 and a["look_ok"] is True, a
    for bad in ([], [GOOD, GOOD], [[GOOD]], ["yes"], [None], [dict(GOOD, score=11)]): assert FJ._clean(bad) is None, bad          # two answers, or none, are not one

def test_a_score_written_as_text_is_read():
    for said, want in (("7", 7.0), ("7.5", 7.5), ("7/10", 7.0), ("7 out of 10", 7.0), (" 7 / 10 ", 7.0), ("7.5/10", 7.5), ("7 Out Of 10.", 7.0), ("0", 0.0), ("10/10", 10.0), (7, 7.0), (7.5, 7.5)):
        a = FJ._clean(dict(GOOD, score=said)); assert a is not None and a["score"] == want, (said, a)
    for bad in ("11", "11/10", "-1", "10.5", "7/5", "70/100", "7 out of 5", "seven", "", "7 or 8", "7-8", "about 7", "nan", "inf", None, True, [7], 11, -0.5):
        assert FJ._clean(dict(GOOD, score=bad)) is None, bad                                            # a number outside 0-10, or not ONE number of ten, still refuses

# ---- JOB 31 F2: what an unread answer held was never kept, so its cause was not seen ---------------------------------------------------------------------
def test_an_unread_answer_leaves_its_shape_in_the_private_line_and_not_in_the_public_one(monkeypatch, capsys):
    """An answer _clean refuses leaves its SHAPE - its type, its keys, the first 12 characters of each value, scrubbed - in the line log() keeps private (the
    Run_Log tab). The line a workflow prints (public=) carries the void's short code and not one key, type or character of the answer."""
    from whatifs import core
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "FAKE", False, raising=False); monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE})
    monkeypatch.setenv("WA_RELAY_KEY", "zq" * 8)          # a value scrub() knows as a secret: it never reaches the line, not even its first 12 characters
    said = {"opening_act": "maybe so, the hand reaches for the glass slowly", "score": "eight of them all", "why": "zq" * 8, "look_ok": True, "extra": {"deep": "nested words here"}}
    def private(): return [r["message"] for r in core._logbuf if "a look was void (unread)" in r["message"]]
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: __import__("json").dumps(said))
    assert FJ.look(FJ.address("abcdefghijk")) is None and FJ._VOID["why"] == "unread"
    out = capsys.readouterr().out; line = private()[-1]
    assert "void (unread)" in out and not [w for w in ("opening_act", "look_ok", "extra", "maybe", "eight", "nested", "dict", "str", "shape", "zq") if w in out], out
    assert "its shape: dict{" in line and "opening_act: str 'maybe so, th'" in line and "score: str 'eight of the'" in line and "look_ok: bool 'true'" in line, line
    assert "extra: dict '{\"deep\": \"ne'" in line and "why: str '***'" in line, line
    assert "the hand" not in line and "them all" not in line and "words here" not in line and "zq" not in line, line          # never more than 12 characters of a value
    for raw, want in (([said, said], "its shape: list of 2: dict{"), ("just some words about the film", "its shape: str 'just some wo'"), ([], "its shape: list of 0"), (7, "its shape: int '7'")):
        monkeypatch.setattr(M, "_gemini", lambda *a, _r=raw, **k: __import__("json").dumps(_r))
        assert FJ.look(FJ.address("abcdefghijk")) is None and want in private()[-1], (raw, private()[-1])
    out = capsys.readouterr().out; assert "list" not in out and "just some" not in out and "shape" not in out, out
    big = {f"key{i}": "x" * 500 for i in range(200)}; monkeypatch.setattr(M, "_gemini", lambda *a, **k: __import__("json").dumps(big))
    assert FJ.look(FJ.address("abcdefghijk")) is None and len(private()[-1]) < 1400 and "200 keys" in private()[-1], private()[-1][-200:]          # the whole line fits the run log's row
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: __import__("json").dumps(GOOD)); n = len(private())
    assert FJ.look(FJ.address("abcdefghijk"))["score"] == 7 and len(private()) == n                                # an answer that IS read leaves nothing of itself

# ---- JOB 31 F4: Google's 403 on the address road (2 looks of the first paid run: PERMISSION_DENIED) ------------------------------------------------------
def test_a_403_on_the_address_road_is_void_denied(tmp_path, monkeypatch, capsys):
    """Google refusing to read a public address (403) is its own void code, 'denied': not a failure on the way (never 'transport': never tried again), not our
    fault of reading. A 403 on the FILE road, and any other 4xx, stay 'error'. The public line carries the code and no word of Google's answer."""
    from whatifs import core
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "FAKE", False, raising=False); f = make_film(tmp_path / "o.mp4", 6, shot=2)
    said = 'Gemini 403: {"error": {"code": 403, "message": "The caller does not have permission", "status": "PERMISSION_DENIED"}}'
    for src, text, code in ((FJ.address("abcdefghijk"), said, "denied"), (f, said, "error"), (FJ.address("abcdefghijk"), "Gemini 400: bad request", "error"),
                            (FJ.address("abcdefghijk"), "Gemini 4031: x", "error"), (FJ.address("abcdefghijk"), "Gemini 404: no such video", "error"),
                            (FJ.address("abcdefghijk"), "Gemini 429: slow down", "transport")):
        monkeypatch.setattr(M, "_gemini", lambda *a, _t=text, **k: (_ for _ in ()).throw(RuntimeError(_t)))
        assert FJ.look(src) is None and FJ._VOID["why"] == code, (src, text, FJ._VOID)
        assert not FJ._transport(RuntimeError(text)) or code == "transport"
    out = capsys.readouterr().out
    assert out.count("void (denied)") == 1 and "PERMISSION" not in out and "permission" not in out, out
    assert any("void (denied)" in r["message"] and "PERMISSION_DENIED" in r["message"] for r in core._logbuf)          # Google's own words: the private run log

# ---- JOB 32 W2: a void look names its film and its road (two looks of the second paid run were 'denied' and which film it was had to be worked out) ---------
def test_a_void_look_names_its_film_and_its_road_in_the_private_line(tmp_path, monkeypatch, capsys):
    """Whatever made a look void, its private line says WHICH film (the id of the address, or the file's own name: our film's id, a plant's number and kind),
    by WHICH road ('address' or 'file') and its code. The public line stays as it was: the code alone."""
    from whatifs import core, governor as G
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "FAKE", False, raising=False); monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE})
    ours = make_film(tmp_path / "SH202612150001.mp4", 6, shot=2); plant = make_film(tmp_path / "plant4_slate.mp4", 6, shot=2); addr = FJ.address("abcdefghijk")
    boom = lambda text: (lambda *a, **k: (_ for _ in ()).throw(RuntimeError(text))); says = lambda v: (lambda *a, **k: __import__("json").dumps(v))
    private = lambda: [r["message"] for r in core._logbuf if "a look was void" in r["message"]]
    for src, google, want in ((addr, boom("Gemini 403: PERMISSION_DENIED"), "film judge: a look was void (denied) by address abcdefghijk: Gemini 403: PERMISSION_DENIED"),
                              (ours, boom("Gemini 503: down"), "film judge: a look was void (transport) by file SH202612150001: Gemini 503: down"),
                              (plant, says({"score": "good"}), "film judge: a look was void (unread) by file plant4_slate: the answer cannot be read; its shape: dict{score: str 'good'}"),
                              (addr, says([1, 2]), "film judge: a look was void (unread) by address abcdefghijk: the answer cannot be read; its shape: list of 2: int '1'; int '2'")):
        monkeypatch.setattr(M, "_gemini", google); assert FJ.look(src) is None and private()[-1] == want, private()[-1]
    monkeypatch.setattr(M, "_gemini", says(GOOD)); monkeypatch.setattr(M, "last_call", lambda: {"role": "gem_flash"})
    assert FJ.look(ours) is None and private()[-1].startswith("film judge: a look was void (weak) by file SH202612150001: "), private()[-1]
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: True)
    assert FJ.look(addr) is None and private()[-1].startswith("film judge: a look was void (cap) by address abcdefghijk: "), private()[-1]
    out = [l.split("film judge: ")[1] for l in capsys.readouterr().out.splitlines() if "film judge: " in l]
    assert out == [f"a look failed - void ({c}); the reason is in the run log" for c in ("denied", "transport", "unread", "unread", "weak", "cap")], out          # as it was: no film, no road

def test_the_captions_question_passes_big_captions_and_faults_words_that_are_wrong_garbled_or_hard_to_read():
    """JOB 35 P3 (proving run 3: captions_ok flipped between the passes on 4 of 7 tops): the old question faulted words over the middle of the picture - where
    the top Shorts put their captions. The new one says large captions across the middle are normal; the fault is words that are wrong, garbled or hard to read
    on a phone; and a film with no words is a yes. The question is part of the judge's version."""
    q = FJ.QUESTION; part = q[q.index('"captions_ok"'):q.index('"look_ok"')]
    assert "clear of the middle" not in q and part.startswith('"captions_ok": "yes|no (')
    for w in ("misspelled", "garbled", "hard to read", "phone", "across the middle", "normal", "yes when there are no words"): assert w in part, (w, part)
    assert q.count('"captions_ok"') == 1 and len(q) < 1400

# ---- JOB 35 P2: the pair look - TWO films in one request, one answer -----------------------------------------------------------------------------
def test_a_pair_look_shows_two_films_in_one_request_and_keeps_one_word(tmp_path, monkeypatch):
    """One request carries both films in full - a file of ours inline, a film of theirs by its public address (its first SECONDS seconds: the whole film) - each
    named FIRST or SECOND, at LOW resolution, to the strong role, with the one question of a stranger choosing which Short to watch to the end. The answer
    kept is one word, first or second, and 120 characters of its reason; nothing else."""
    got = []; monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE})
    monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s, j, **k: got.append((role, system, prompt, mt, k)) or '{"better": "Second - its opening pulls harder", "why": "' + "w" * 300 + '", "more": "x"}')
    f = make_film(tmp_path / "o.mp4", 6, shot=2); a = FJ.pair_look(f, FJ.address("abcdefghijk"))
    assert a == {"better": "second", "why": "w" * 120}, a
    role, system, prompt, mt, k = got[0]; parts = k["parts"]
    assert role == FJ.LOOK_ROLE and system == FJ.SYSTEM and mt == FJ.ANSWER_TOK and k["think"] == FJ.THINK_TOK and k["video"] == (None, 0, "low")
    assert [sorted(x) for x in parts] == [["text"], ["inlineData"], ["text"], ["fileData", "videoMetadata"], ["text"]], [sorted(x) for x in parts]
    assert parts[0] == {"text": "FIRST film:"} and parts[2] == {"text": "SECOND film:"} and parts[4] == {"text": FJ.PAIR_QUESTION} and parts[1]["inlineData"]["mimeType"] == "video/mp4"
    assert parts[3] == {"fileData": {"fileUri": FJ.address("abcdefghijk")}, "videoMetadata": {"startOffset": "0s", "endOffset": f"{FJ.SECONDS}s"}}
    FJ.pair_look(FJ.address("abcdefghijk"), FJ.address("lmnopqrstuv")); parts = got[1][4]["parts"]          # two addresses in one request (Google: up to 10 videos a request from the 2.5 models on)
    assert [sorted(x) for x in parts] == [["text"], ["fileData", "videoMetadata"], ["text"], ["fileData", "videoMetadata"], ["text"]] and parts[1]["fileData"]["fileUri"].endswith("abcdefghijk")
    q = FJ.PAIR_QUESTION
    assert '{"better": "first|second", "why": "<one short sentence>"}' in q and "stranger" in q and "to the end" in q and "FIRST" in q and "SECOND" in q and "score" not in q

def test_a_pair_look_that_cannot_be_read_is_void_never_a_choice(tmp_path, monkeypatch, capsys):
    """Void, with the same short codes as a look: an answer that is not 'first' or 'second' (the form's own list written back, a third word, nothing), a call
    that failed, an answer by a weaker model. The private line names both films and their roads; the line anyone can read names neither."""
    from whatifs import core
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE}); f = make_film(tmp_path / "SH202612150000.mp4", 6, shot=2); adr = FJ.address("abcdefghijk")
    for bad in ({"better": "first|second"}, {"better": "both"}, {"why": "x"}, {}, "text", [{"better": "first"}, {"better": "second"}]):
        monkeypatch.setattr(M, "_gemini", lambda *a, **k: __import__("json").dumps(bad)); assert FJ.pair_look(f, adr) is None and FJ._VOID["why"] == "unread", bad
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: __import__("json").dumps([{"better": "FIRST."}])); assert FJ.pair_look(f, adr) == {"better": "first", "why": ""}
    monkeypatch.setattr(M, "last_call", lambda: {"role": "gem_flash"}); assert FJ.pair_look(f, adr) is None and FJ._VOID["why"] == "weak"
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Gemini 403: no")))
    assert FJ.pair_look(adr, f) is None and FJ._VOID["why"] == "denied"
    out = capsys.readouterr().out; logged = [r["message"] for r in core._logbuf]
    assert any("by address abcdefghijk beside file SH202612150000" in m for m in logged) and "abcdefghijk" not in out and "SH2026" not in out and "film judge: a look failed - void (denied)" in out, out
    monkeypatch.setattr(FJ, "FAKE", True)          # offline: a steady stand-in that reads no position - the same film is chosen in both orders
    one, two = FJ.pair_look(f, adr), FJ.pair_look(adr, f); assert (one["better"], two["better"]) == ("second", "first") and FJ.pair_look(adr, FJ.address("lmnopqrstuv"))["better"] != FJ.pair_look(FJ.address("lmnopqrstuv"), adr)["better"]


def test_the_design_question_asks_whether_a_thing_seen_twice_is_redrawn_between_shots():
    """JUDGE FIX (19 Dec, run 50481554834, M4 0/1): asked 'does the drawing style change between shots', the judge said 'no' of the changed-design top
    (-zkLyHzl030, photo-real throughout, its spacecraft redrawn from shot to shot) while once saying its figure was not the same. The question now asks of
    any thing seen in more than one shot - a vehicle, a machine, an animal, a person - whether it looks different from one shot to the next; the art style
    stays in it. The other fields' words are untouched."""
    q = FJ.QUESTION; d = q[q.index('"design_changes"'):]; d = d[:d.index('", ') + 1]
    assert "drawing style change between shots" not in d and "in more than one shot" in d and "look different from one shot to the next" in d, d
    assert all(w in d for w in ("vehicle", "machine", "animal", "person", "shape", "colours", "art style")), d
    assert '"same_figure": "yes|no|none (is ONE main figure drawn the same way in every shot; none = no figure)"' in q and '"ends_clean": "yes|no (does it end on its story, not on a fade or a closing slate)"' in q
