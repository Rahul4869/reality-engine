"""A PASSAGE THE VOICE'S SELLER WILL NOT SAY (1 Jan 2027, whatifs/flagged.py). On 1 January the first film made alone stood still at its first passage: the seller's content checker refused the words, named both fields, and the
program read it as a refusal of the voice (12 hours of waiting, then another voice). Invented words only; the seller is eleven's own offline stand-in: no key, no network, no money."""
import copy, json, os, types
import pytest
from whatifs import comicfilm as CF, core, eleven as EL, flagged as FG, models as M, storyshort as ST, storyvoice as SV, voice as V

MSG = "The content could not be processed because it contained material flagged by a content checker."
BODY = json.dumps({"detail": [{"loc": ["body", f], "msg": MSG, "type": "content_policy_violation", "input": {"text": "the zorble hums " * 40}} for f in ("voice", "text")]})


def no():
    e = RuntimeError(f"fal result 422: {BODY[:300]}"); e.body = BODY; return e

@pytest.fixture
def seller(monkeypatch, setting):
    """Refuses every request that says "zorble"; .bad may be changed by a test."""
    monkeypatch.setenv("FAL_KEY", "made-up"); EL._GONE.clear(); real = EL._call; s = types.SimpleNamespace(asked=[], sent=0, bad=lambda t: "zorble" in t.lower())
    def call(mid, args, usd=0.0):
        s.asked.append(dict(args))
        if s.bad(args["text"]): raise no()
        return real(mid, args)
    monkeypatch.setattr(EL, "_call", call); return s

@pytest.fixture
def writer(monkeypatch):
    """The story's writer: .say(line, try) gives a line anew; .calls keeps what was asked."""
    w = types.SimpleNamespace(calls=[], say=lambda t, n: t.replace("zorble", "lantern").replace("Zorble", "Lantern"))
    def ask(role, system, prompt, **kw):
        w.calls.append((role, prompt, kw)); mine = prompt.split("THE PASSAGE\n")[1].split("\n\n")[0].splitlines()
        return {"lines": [w.say(x.split(". ", 1)[1], len(w.calls)) for x in mine]}
    monkeypatch.setattr(M, "ask", ask); monkeypatch.setattr("whatifs.governor.extras_allowed", lambda *a, **k: (True, "")); return w

LINES = ["The zorble stood in your kitchen.", "It knew your name.", "Nobody else could see it.", "So you opened the door."]
def story(lines=LINES, who=""): return CF._story([{"say": x, "who": who} for x in lines])
def said(v): return [u["text"] for u in v["timeline"]["units"]]


def test_the_checkers_answer_is_a_refusal_of_words_and_any_other_is_not():
    assert FG.names(no()) and FG.names(RuntimeError("fal result 422: content_policy_violation")) and FG.names(RuntimeError("fal submit 400: blocked by our content policy"))
    for s in ("fal result 422: voice not found", 'fal result 422: {"detail": [{"loc": ["body", "text"], "msg": "String should have at most 5000 characters"}]}', "fal result 500: flagged", "fal submit 401: no such key"): assert not FG.names(RuntimeError(s)), s
    far = RuntimeError("fal result 422: " + "x" * 280); far.body = json.dumps({"detail": [{"loc": ["body", "text"], "input": "y" * 900, "msg": MSG, "type": "content_policy_violation"}]}); assert FG.names(far)      # its reason stands behind our own words

def test_the_sender_keeps_the_whole_answer(monkeypatch):
    from whatifs import media as MD
    monkeypatch.setattr(MD, "FH", lambda: {}); monkeypatch.setattr(MD.requests, "post", lambda *a, **k: types.SimpleNamespace(status_code=422, text=BODY))
    with pytest.raises(RuntimeError) as x: MD.fal_run("made/up", {})
    assert x.value.body == BODY and MSG in FG.answer(x.value) and "zorble" not in FG.answer(x.value)

def test_refused_words_are_no_word_against_the_voice(seller, setting, monkeypatch):
    lines = []; monkeypatch.setattr(EL, "log", lambda t, *a: lines.append(t))
    with pytest.raises(EL.ElevenFlagged): EL.speak("The zorble hums.", "Darian", EL.model_id("v4"), 1, "FX1|short", only=True)
    assert len(seller.asked) == 1 and not core.S("SHORT_VOICE_OUT") and not EL._GONE.get("Darian")      # asked once, nothing waited for, no other voice
    assert not [r for r in core.store().rows("Owner_Actions") if "voice_refused" in str(r.get("dedupe_key"))]
    assert any(MSG in t for t in lines) and not any("zorble" in t for t in lines)      # the whole answer, without our words
    assert issubclass(EL.ElevenFlagged, EL.ElevenFailed)

def test_a_refused_request_counts_against_no_bound(seller):
    p = EL.Purse(spent=0.0); p.cap = 1
    with pytest.raises(EL.ElevenFlagged): EL.speak("The zorble hums.", "Darian", EL.model_id("v4"), 1, "FX1b", purse=p, only=True)
    assert p.sent == 0 and p.booked == 0.0 and not p.stop.is_set()

def test_a_girls_own_voice_is_not_lost_to_refused_words(seller):
    kid = next(iter(EL.KIDS))
    with pytest.raises(EL.ElevenFlagged): EL.speak("The zorble hums.", kid, EL.model_id("v4"), 1, "FX1c", only="figure")
    assert len(seller.asked) == 1 and not EL._GONE.get(kid)

def test_the_passage_is_told_anew_by_its_writer_and_spoken_by_the_same_voice(seller, writer, tmp_path):
    st = story(); v = SV.speak(dict(st, first=True), "FX2", str(tmp_path))
    assert said(v) == ["The lantern stood in your kitchen."] + LINES[1:] == [b["lines"][0]["say"] for b in st["beats"]]      # the captions and the story say what is spoken
    assert {a["voice"] for a in seller.asked} == {EL._voice_id(SV.voices(st)["NARRATOR"])} and v["timeline"]["eleven_notes"] == []
    role, prompt, kw = writer.calls[0]; assert len(writer.calls) == 1 and role == "story_writer" and kw["most_inr"] == FG.MOST_INR and FG.FIRST in prompt and prompt.count("\n4. ") == 1
    assert len([a for a in seller.asked if "zorble" in a["text"].lower()]) == 1      # the same words are never sent twice

def test_twice_told_anew_then_in_halves_and_only_the_refused_line_changes(seller, writer, tmp_path):
    writer.say = lambda t, n: t.replace("stood", f"stood {n}") if n < 3 else "Something was there."
    st = story(); v = SV.speak(st, "FX3", str(tmp_path))
    assert said(v) == ["Something was there."] + LINES[1:] and len(writer.calls) == 3      # two rewrites of the whole, one plain line
    assert "REFUSED TOO" in writer.calls[1][1] and FG.PLAIN in writer.calls[2][1] and "\n2. " not in writer.calls[2][1].split("THE PASSAGE")[1]

def test_no_writer_and_no_money_and_the_film_still_goes_on(seller, writer, tmp_path, monkeypatch):
    seller.bad = lambda t: "killed" in t.lower(); st = story(["He came home late.", "The storm killed the lights.", "You waited."])
    v = SV.speak(dict(st, room=lambda n: False), "FX4", str(tmp_path)); assert said(v) == ["He came home late.", "The storm stopped the lights.", "You waited."] and not writer.calls
    monkeypatch.setattr(M, "ask", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no Opus today")))
    st = story(["He came home late.", "The zorble was there.", "You waited."]); seller.bad = lambda t: "zorble" in t
    assert said(SV.speak(st, "FX5", str(tmp_path / "b"))) == ["He came home late.", FG.LAST[0], "You waited."]

def test_a_seller_that_refuses_everything_is_waited_for_as_any_silent_one(seller, writer, tmp_path):
    seller.bad = lambda t: True
    with pytest.raises(V.NewVoiceOnce): SV.speak(story(), "FX6", str(tmp_path))
    assert len(writer.calls) <= 2 + len(LINES) and not core.S("SHORT_VOICE_OUT")

def test_a_second_take_of_paid_words_is_never_told_anew(seller, writer, tmp_path):
    with pytest.raises(V.NewVoiceOnce): SV.speak(dict(story(), as_is=True), "FX7", str(tmp_path))
    assert not writer.calls and len(seller.asked) == 1

def test_a_writers_answer_in_another_form_is_not_used(monkeypatch):
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda *a, **k: (True, "")); give = lambda x: monkeypatch.setattr(M, "ask", lambda *a, **k: x)
    was = ["The zorble came, and", "it sat down."]
    for bad in ({"lines": ["One."]}, {"lines": ["", "it sat."]}, {"lines": list(was)}, {"lines": ["a " * 60, "it sat."]}, "no", {}): give(bad); assert FG.anew(was, "NARRATOR", "FX8") is None, bad
    give({"lines": ['"A lantern [sighs] came, and.', "it sat down"]}); assert FG.anew(was, "NARRATOR", "FX8") == ["A lantern came, and", "it sat down."]      # each line keeps its own end

def test_a_half_ends_where_a_sentence_ends():
    assert FG.halves([4, 5, 6, 7], ["One,", "two,", "three.", "Four."]) == ([4, 5, 6], [7]) and FG.halves([1, 2], ["One,", "two."]) == ([1], [2])

def test_the_kept_voice_of_a_short_brings_its_new_words_back(seller, writer, tmp_path):
    v = SV.speak(story(), "FX9", str(tmp_path)); assert SV.keep(v, str(tmp_path)); n = len(seller.asked)
    for st in (story(), story(said(v))): w = SV.speak(st, "FX9", str(tmp_path)); assert w.get("kept") and len(seller.asked) == n and [b["lines"][0]["say"] for b in st["beats"]] == said(v)      # the job that died before its story was kept, and the one after

def test_the_script_and_its_telling_say_what_is_spoken():
    lines = [{"say": x, "who": ""} for x in LINES]; script = {"lines": copy.deepcopy(lines), "paper": {"telling": " ".join(LINES)}, "rows": [{"line": 0, "word": 5, "wants": LINES[0]}, {"line": 1, "word": 0, "wants": "a door"}]}; old = copy.deepcopy(script); p = {"id": "FX10"}
    FG.lay(p, script["lines"], script["paper"], {0: "Something stood there."})
    assert script["lines"][0]["say"] == "Something stood there." and script["paper"]["telling"] == " ".join(["Something stood there."] + LINES[1:])
    assert [l["say"] for l in FG.as_cut(p, script["lines"])] == LINES      # the pieces that are paid stay as they were cut
    p = json.loads(json.dumps(p)); assert FG.again(p, old) and old["lines"] == script["lines"] and old["paper"] == script["paper"] and old["rows"][0] == {"line": 0, "word": 2, "wants": "Something stood there."} and old["rows"][1]["wants"] == "a door"
    assert not FG.again(p, old); other = {"lines": [{"say": "Another line."}]}; assert not FG.again(p, other) and other["lines"][0]["say"] == "Another line."      # a paper made anew since keeps its own words

def test_one_note_a_month_names_the_kinds_and_never_the_words_and_the_writers_read_it(seller, writer, tmp_path):
    from whatifs import comicwrite as CW
    FG.learn("The storm killed the zorble and its son."); FG.learn("You will bleed."); rows = [r for r in core.store().rows("Lessons") if str(r["evidence"]).startswith(FG.EVIDENCE)]
    assert len(rows) == 1 and "killing (1)" in rows[0]["lesson"] and "wounds and blood (1)" in rows[0]["lesson"] and "a child in danger (1)" in rows[0]["lesson"] and "a threat to the viewer (1)" in rows[0]["lesson"] and "zorble" not in rows[0]["lesson"]
    FG.learn("He killed the light."); rows = [r for r in core.store().rows("Lessons") if str(r["evidence"]).startswith(FG.EVIDENCE)]; assert len(rows) == 1 and "killing (2)" in rows[0]["lesson"] and rows[0]["lesson"] in CW.learned()

def test_a_long_film_goes_on_with_its_next_passage_and_the_next_job_keeps_what_is_paid(seller, writer, tmp_path, monkeypatch):
    """The walk of 1 January: the first voice piece is refused. The same job speaks it anew and goes on; a job that reads the older script says the same words, buys nothing again and cuts no piece anew."""
    import shutil
    writer.say = lambda t, n: t.replace("The zorble stood in your kitchen all night long", "It waited")
    lines = [{"say": x, "who": ""} for x in ["The zorble stood in your kitchen all night long."] + LINES[1:]]; script = {"lines": copy.deepcopy(lines), "paper": {"telling": " ".join(l["say"] for l in lines)}}; older = copy.deepcopy(script); stored = []
    monkeypatch.setattr(CF, "pieces", lambda ls, *a: [[0, 1], [2, 3]] if len(ls[0]["say"].split()) > 4 else [[0, 1, 2, 3]]); monkeypatch.setattr(CF, "_fits", lambda *a: True)
    for n in ("_sent", "_back_in", "_pays", "_keep", "_away"): monkeypatch.setattr(CF, n, lambda *a, **k: None)
    monkeypatch.setattr(CF.SF, "_clock", lambda *a, **k: None); monkeypatch.setattr(CF.SF, "_store", lambda p, name, *a, **k: stored.append(name))
    p = {"id": "SCFLAG", "title": "t", "flags": {}}; wd = tmp_path / "wd"; wd.mkdir(); v = CF.speak(p, script["lines"], str(wd), paper=script["paper"])
    want = ["It waited."] + LINES[1:]; heard = lambda v: [" ".join(w["w"] for w in u["words"]) for u in v["units"]]
    assert stored == ["voice0", "voice1"] and [l["say"] for l in script["lines"]] == want == heard(v) and script["paper"]["telling"] == " ".join(want) and len({a["voice"] for a in seller.asked}) == 1 and not core.S("SHORT_VOICE_OUT")
    n, calls = len(seller.asked), len(writer.calls); p = json.loads(json.dumps(p)); os.remove(wd / "voice.wav"); shutil.rmtree(wd / "voice_0")
    assert FG.again(p, older); w = CF.speak(p, older["lines"], str(wd), paper=older["paper"]); assert heard(w) == want and len(seller.asked) == n and len(writer.calls) == calls and older == script

def test_a_figures_talk_is_told_anew_in_its_own_voice_with_what_is_said_around_it(seller, writer, tmp_path):
    """The second refusal of that evening was a figure's line: seven passages were spoken, the eighth not."""
    lines = [{"say": "He came back at noon.", "who": ""}, {"say": "Did you bring the zorble?", "who": "Bram"}, {"say": "I left it outside.", "who": "Ada"}, {"say": "Then we wait.", "who": "Bram"}]
    people = [{"name": "Bram", "sex": "he"}, {"name": "Ada", "sex": "she"}]; st = CF._story(lines, people); cast = SV.voices(st); v = SV.speak(st, "FX11", str(tmp_path))
    assert said(v) == [lines[0]["say"], "Did you bring the lantern?", lines[2]["say"], lines[3]["say"]] and v["timeline"]["eleven_voices"] == {k.upper(): x for k, x in cast.items()} and not core.S("SHORT_VOICE_OUT")
    prompt = writer.calls[0][1]; assert len(writer.calls) == 1 and "WHO SPEAKS: Bram" in prompt and "Ada: I left it outside." in prompt and "(your line 1)" in prompt and "NARRATOR: He came back at noon." in prompt
    bad = [a for a in seller.asked if "zorble" in a["text"]]; assert len(bad) == 1 and {a["voice"] for a in seller.asked} == {EL._voice_id(x) for x in cast.values()}

def test_an_own_short_takes_the_same_road_inside_its_own_money_and_its_later_visit_says_the_same(seller, writer, tmp_path, monkeypatch):
    from whatifs import ownshort as OWN
    for n in ("_sent", "_back_in", "_away"): monkeypatch.setattr(CF, n, lambda *a, **k: None)
    monkeypatch.setattr(CF.SF, "_clock", lambda *a, **k: None); monkeypatch.setattr(CF.SF, "_store", lambda *a, **k: None); monkeypatch.setattr(OWN, "_pays", lambda *a, **k: None)
    room = []; monkeypatch.setattr(OWN, "fits", lambda ep, inr: room.append((ep, inr)) or True); monkeypatch.setattr(CF, "_fits", lambda *a: pytest.fail("the film's money was asked"))
    p, kept = {"ep": "OSFLAG"}, []; fresh = lambda: {"lines": [{"say": x, "who": ""} for x in LINES], "rows": [], "paper": {"people": []}}; film = lambda: {"id": "OSFLAG", "title": "t", "flags": {}, "step": "own"}
    one = fresh(); OWN._spoken(p, film(), one, str(tmp_path), None, lambda: kept.append(1))
    want = ["The lantern stood in your kitchen."] + LINES[1:]; assert [l["say"] for l in one["lines"]] == want and p["reworded"] and kept == [1] and room and {ep for ep, _n in room} == {"OSFLAG"}
    n, calls = len(seller.asked), len(writer.calls); p = json.loads(json.dumps(p)); two = fresh(); OWN._spoken(p, film(), two, str(tmp_path), None, lambda: None)
    assert [l["say"] for l in two["lines"]] == want and len(seller.asked) == n and len(writer.calls) == calls and not CF.papers()

def test_a_film_that_was_told_anew_once_is_no_film_with_softened_words():
    """p["retold"] = 1 means the whole film had a second telling (comicfilm._length); the softened words have a name of their own (p["reworded"])."""
    p = {"id": "FX12", "retold": 1}; script = {"lines": [{"say": x} for x in LINES], "rows": [{"line": 0, "word": 2, "wants": LINES[0]}]}; was = copy.deepcopy(script)
    assert not FG.again(p, script) and script == was and FG.as_cut(p, script["lines"]) == was["lines"] and p == {"id": "FX12", "retold": 1}
    FG.lay(p, script["lines"], None, {1: "It knew you."}); assert p["retold"] == 1 and p["reworded"] == {"1": {"was": LINES[1], "say": "It knew you."}}

def test_a_film_with_a_softened_passage_is_not_seen_as_told_anew(monkeypatch, tmp_path):
    """Else it would give way at its next trouble and lose its great scenes (comicfilm.second_telling, comicfilm._length, paintalive.order)."""
    import inspect
    from whatifs import paintalive as PA
    p = {"id": "FX13", "plan": {}}; FG.lay(p, [{"say": x} for x in LINES], None, {0: "Something stood there."}); assert p["reworded"] and not p.get("retold") and not p.get("second_telling") and not CF.second_telling(p)
    assert "reworded" not in inspect.getsource(PA)      # the great scenes fall for a second telling alone
    monkeypatch.setattr(CF, "length_of", lambda p: (100.0, 200.0)); monkeypatch.setattr(CF, "_retell_fits", lambda p: True); monkeypatch.setattr(CF.SF, "_rows", lambda p: {}); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    with pytest.raises(CF.Waits): CF._length(p, {"seconds": 20.0}, str(tmp_path))      # its voice far off the length: it still has its one second telling before it
    assert p["retold"] == 1
