"""THE MIX (2 Jan 2027, whatifs/storymix.py): the story's one call is shown what our last films were made of, answers its own mix and plans its reels; who comes after reads it; no call is added. Offline, made-up stories only."""
import datetime as dt, json
import pytest
from whatifs import breath as BR, comicfilm as CF, comicidea as CI, comicwrite as CW, core, longlearn as LL, loudcover as LC, models as M, musicmade as MM, onestart as ONE, paintplan as PP, scenecut as SC, setplan as SPL, storymix as MX, storyvoice as SV, telling as TL, tellkind as TK
from tests import test_listener_1jan as L
from tests.test_sceneshort_27dec import _rich_film

NOW = dt.datetime(2026, 12, 1, 9, 0, tzinfo=dt.timezone.utc)
MIX = {"feeling": "unease", "truth": "nobody thanks the one who stayed", "used": "ice sings before it breaks", "humour": "Dry", "ends": "a deed: he leaves the key", "differs": "no chase"}
REELS = [{"first": "He walks on and she sees the kettle at 10.", "last": "He walks on and she sees the kettle at 19.", "story": "a kettle gives him away", "close": "The kettle kept quiet for once.", "end_kind": "laugh"}]
PAPER = {"tell_kind": "MYSTERY", "title": "What If Your Kettle Sang?", "mix": dict(MIX, humour="dry", n=0)}


@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON", "JUDGED_ON", "PIECE_MARKS_ON", "MIX_ON"): setting(k, "TRUE")
    setting("OPENINGS_ON", "FALSE"); monkeypatch.setattr(TL, "shortest_words", lambda *a: 1400); monkeypatch.setattr(TL, "least_words", lambda: 1200); monkeypatch.setattr(TL, "too_long_words", lambda *a: 1650)


class Ask(L.Ask):
    """extra = what the writer answers beside the story."""
    def __init__(self, *reads, extra=None, **kw): super().__init__(*reads, **kw); self.extra = extra or {}
    def __call__(self, role, prompt, system="", step="", **kw):
        got = super().__call__(role, prompt, system=system, step=step, **kw); return dict(got, **self.extra) if step == "telling" else got


def films(n, **kw):
    for k in range(n):
        d = {"id": f"F{k}", "title": f"What If You Met Clock {k}", "opened": "It rang.", "plan": {"opening": "sound", "ending": "gift"}, "mix": {"feeling": f"dread{k}", "truth": "none", "used": "none", "humour": "warm", "ends": "a turn", "differs": "x", "n": k}, **kw}
        SPL._row(CF.PAPER, f"F{k}", NOW + dt.timedelta(days=k), short_id="made", json=SPL._js(d))

def told(tmp_path, ask, name="M1"): return L.told(tmp_path, ask, name)
def order(ask): c = ask.of("telling"); return c["system"] + "\n" + c["prompt"]


# ------------------------------------------------------------------ 1. the one call
def test_the_order_carries_eight_lines_and_both_fields_and_asks_nothing_more(tmp_path, setting):
    films(10); ask = Ask({}, extra={"mix": MIX, "reels": REELS}); got, _b = told(tmp_path, ask); said = order(ask)
    assert got == L.STORY and ask.steps() == ["telling", "telling_reader"], "no call is added"
    assert said.count("it opened on a sound") == MX.LAST == 8 and "dread9 | none | none | warm | a turn" in said and "dread1 |" not in said
    assert '"mix": {' in said and '"reels": [' in said and said.index('"mix": {') < said.index('"telling": "') < said.index('"reels": [') and "never all three the same" in said and "(dread9, sound, a turn) (dread8, sound, a turn)" in said
    assert "no lesson is wanted" in said and "NEVER MADE" not in said and "VIEWERS:" not in said, "no figure, no claim"
    setting("MIX_ON", "FALSE"); off = Ask({}); told(tmp_path, off, "M2"); assert off.steps() == ask.steps() and not any(w in order(off) for w in ('"mix"', '"reels"', "THE MIX", "dread9"))


def test_off_is_letter_for_letter_the_order_without_this_file(tmp_path, setting, monkeypatch):      # who told the newest films and how they began and ended is no part of the mix: it stands also while the cell is off (test_storylength_2jan)
    setting("MIX_ON", "FALSE"); a = Ask({}); told(tmp_path, a, "A")
    monkeypatch.setattr(MX, "asked", lambda o: o); monkeypatch.setattr(MX, "said", lambda *x: ""); b = Ask({}); told(tmp_path, b, "B"); assert a.log == b.log


def test_every_fifth_film_tries_a_mix_never_made():
    films(4); assert "NEVER MADE (first feeling/humour/ending made already: dread3/warm/turn; dread2/warm/turn" in MX.said("NEW") and "NEVER MADE" not in MX.said("F2") and MX.number("F2") == 2
    films(5); assert "NEVER MADE" not in MX.said("NEW")


def test_viewers_stand_beside_a_mix_only_where_enough_of_them_were_counted():
    films(4)
    for k, c in enumerate(({"s": 90, "views": 1200, "shares": 12, "ret30": 62.0}, {"few": 40, "ret30": 90.0}, {"s": 60, "views": 900, "shares": 3, "ret30": 31.0})):
        core.store().append("Specials", [{"ts": core.iso(NOW), "id": f"F{k}", "kind": "setfilm", "format": "comic", "title": "t", "yt_id": f"y{k}", "stranger": json.dumps({"curve": {"7": c}})}])
    said = MX.said("NEW"); assert "VIEWERS: 1,200 views; 62 of 100 still there at 0:30; most left at 1:30; 12 shares" in said and said.count("VIEWERS:") == 2 and "90 of" not in said
    assert LL._mixes(NOW) == [], "two films are no lesson"
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "F3", "kind": "setfilm", "format": "comic", "title": "t", "yt_id": "y3", "stranger": json.dumps({"curve": {"7": {"s": 60, "views": 900, "ret30": 45.0}}})}])
    line = LL._mixes(NOW)[0]; assert "to 0:30 (62 of 100): dread0" in line and "the fewest (31): dread2" in line and LL.HINT in line and line in LL.lines(8)


# ------------------------------------------------------------------ 2. and 3. the answer, and a broken one
def test_the_answer_is_kept_for_the_paper_and_a_second_visit_asks_nothing(tmp_path):
    films(2); ask = Ask({}, extra={"mix": MIX, "reels": REELS}); text, book = told(tmp_path, ask); got = MX.on_paper(book, text, "M1")
    assert got["mix"] == dict(MIX, humour="dry", n=2) and got["reels"] == REELS
    again = Ask(); assert told(tmp_path, again)[0] == text and again.log == [] and MX.on_paper(book, text, "M1") == got


@pytest.mark.parametrize("extra", [{}, {"mix": None, "reels": None}, {"mix": "scary", "reels": "three"}, {"mix": [1], "reels": [3, {}, {"first": "x"}]}, {"mix": {"feeling": "none"}, "reels": {"a": 1}}])
def test_a_missing_or_broken_answer_stops_and_repeats_nothing(tmp_path, extra, monkeypatch):
    seen = []; monkeypatch.setattr(MX, "log", lambda t, *a: seen.append(t)); ask = Ask({}, extra=extra); text, book = told(tmp_path, ask)
    assert text == L.STORY and ask.steps() == ["telling", "telling_reader"] and MX.on_paper(book, text, "M1") == {} and len([x for x in seen if "gave no readable" in x]) == 1


def test_none_is_a_full_answer_and_one_line_with_bars_is_read_too():
    got = MX.read({"mix": "dread | none | None. | funny | a question: who knocked | slower", "reels": REELS})["mix"]
    assert got == {"feeling": "dread", "truth": "none", "used": "none", "humour": "none", "ends": "a question: who knocked", "differs": "slower"} and "never spoken" not in MX.note({"mix": got})


def test_the_whole_writing_puts_it_on_the_paper(tmp_path):
    from tests.test_comicwrite import IDEA, Writer
    films(1); text = L.STORY
    class W(Writer):
        def __call__(self, role, prompt, **kw):
            if kw["step"] == "telling": self.log.append(("telling", role, prompt)); return {"telling": text, "mix": MIX, "reels": REELS}
            if kw["step"] == "telling_reader": return dict(L.FINE, stretches=L.rows())
            if kw["step"] == "words": return {"lines": [{"say": s, "who": "", "place": "kitchen", "seen": "He stands at the kettle."} for s in TL._sentences(prompt.split("THE WORDS OF THIS ACT\n")[1].split("\n\n")[0])], "chapters": [{"name": "Tea", "line": 0}]}
            return super().__call__(role, prompt, **kw)
    w = W(); got = CW.write(dict(IDEA, tell_kind="MYSTERY"), "W1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "w"))[0]; assert got["telling"] == text and got["mix"]["feeling"] == "unease" and got["reels"] == REELS


# ------------------------------------------------------------------ 4. who comes after
def test_the_painter_the_acting_the_director_and_the_sound_read_it(setting):
    sheet = lambda: {"id": "a", "kind": "moment", "of": "", "look": "", "text": "t", "fields": []}
    on = TK.on_sheets([sheet()], PAPER)[0]["film_light"]; assert "the film's first feeling is unease" in on and on.startswith(TK.line(PAPER, "LIGHT").rstrip(" .")[:30])
    for w in ("LIGHT", "FEELS", "SOUND"): assert "first feeling is unease" in TK.craft(PAPER, w)["kind"]
    note = TK.note(PAPER); assert "first feeling: unease; humour: dry; it ends on: a deed" in note and "never spoken: nobody thanks" in note
    setting("MIX_ON", "FALSE"); bare = {k: v for k, v in PAPER.items() if k != "mix"}
    assert TK.on_sheets([sheet()], PAPER) == TK.on_sheets([sheet()], bare) and TK.craft(PAPER, "LIGHT") == TK.craft(bare, "LIGHT") and TK.note(PAPER) == TK.note(bare) and not any(f(PAPER) for f in (MX.front, MX.music, MX.feeling, MX.note, MX.voice))


def test_the_narrators_light_passages_take_its_humour():
    items = [{"say": "He opened the door and nobody was there to see him do it", "tone": ""}] * 2
    assert MX.voice(PAPER) == {"humour": "dry"} and MX.voice({"mix": dict(MIX, humour="none")}) == {} and "dry" in BR.head(items, "LOVE", True, humour="dry") and "gently amused" in BR.head(items, "LOVE", True)
    import inspect; assert 'st["humour"]' in inspect.getsource(SV._units) and inspect.getsource(CF.speak).count("**hum") == 5      # three for the film, two for its reels' closing lines


def test_the_composer_reads_it_in_his_one_question(monkeypatch):
    asked = []; script = {"paper": PAPER, "lines": [{"say": "It rang."}]}; p = {"id": "C1", "music": {}}
    from whatifs import governor as G
    monkeypatch.setattr(CF, "_fits", lambda *a, **k: True); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(CF, "look_kept", lambda k: None); monkeypatch.setattr(CF, "keep_look", lambda *a: None); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(MM, "_looks_most_inr", lambda p: 0.0)
    clock = {"words": [{"w": "rang", "t0": 0.0, "t1": 2.0}], "lines": [{"first": 0, "last": 0, "who": "NAR"}]}
    monkeypatch.setattr(MM, "read_paper", lambda *a: {"ok": 1}); MM.compose(p, script, clock, 60.0, ask=lambda role, prompt, *a: asked.append(prompt) or {"x": 1})
    assert len(asked) == 1 and "ITS FIRST FEELING: unease. ITS HUMOUR: dry. IT ENDS ON: a deed" in asked[0]


def test_the_cover_and_the_titles_read_the_feeling_and_never_the_end(monkeypatch):
    asked = []
    def ask(role, system, prompt, **k): asked.append(prompt); raise RuntimeError("enough")
    monkeypatch.setattr(M, "ask", ask); monkeypatch.setattr(LC, "_call_failed", lambda p: None)
    try: LC.ideas({"id": "C1", "title": "What If Your Kettle Sang?"}, {"paper": PAPER, "lines": [{"say": "It rang.", "seen": "a kettle"}]})
    except RuntimeError: pass
    titles = []; CI.more_titles("What If Your Kettle Sang?", "It rang.", "", lambda role, prompt, **k: titles.append(prompt) or '{"titles": []}', mix=MX.front(PAPER))
    for said in (asked[0], titles[0]): assert "THE FILM'S FIRST FEELING: unease; its humour: dry." in said and "leaves the key" not in said


# ------------------------------------------------------------------ 5. the reels before the choice
def _reeled(n=0):
    script, voice = _rich_film(); say = lambda k: script["lines"][k]["say"]; script["paper"] = dict(script.get("paper") or {}, mix=dict(MIX, humour="dry", n=n), reels=[dict(REELS[0], first=say(2), last=say(8)), dict(REELS[0], first="Words that the mend took out.", last=say(20))]); return script, voice


def test_planned_reels_are_cut_first_in_every_second_film_without_a_call():
    script, voice = _reeled(); no = lambda *a, **k: pytest.fail("a call was paid"); got = SC.marks_of(script, voice, "X", ask=no)
    assert [(m["first"], m["last"], m["by"], m["close"]) for m in got] == [(2, 8, "reel", REELS[0]["close"])]
    c = SC.pick_scenes(script, voice, n=3, learned=[], marks=got); assert [(x["i"], x["j"], x["about"]["piece"]) for x in c] == [(2, 8, "reel")]


def test_the_other_half_a_film_without_reels_and_the_cell_off_choose_as_today(setting):
    script, voice = _reeled(n=1); assert MX.marks(script, voice) == [] and MX.marks(*_rich_film()) == []
    script, voice = _reeled(); script["paper"]["reels"] = script["paper"]["reels"][1:]; assert MX.marks(script, voice) == [], "a stretch told otherwise since is no reel"
    script, voice = _reeled(); setting("MIX_ON", "FALSE"); assert MX.marks(script, voice) == []


def test_the_short_that_is_painted_with_its_film_takes_them_too(monkeypatch):
    script, voice = _reeled(); one = ONE._One.__new__(ONE._One); one.p, one.script, one.v, one.wd = {"id": "S1", "title": "t"}, script, voice, "x"; took = []
    from whatifs import paintalive as PA
    monkeypatch.setattr(ONE, "_most", lambda *a: 1); monkeypatch.setattr(PA, "short_usd", lambda: 99.0); monkeypatch.setattr(ONE, "_boards", lambda *a: {}); monkeypatch.setattr(ONE, "_sign", lambda *a: "s")
    monkeypatch.setattr(SC, "look_pick", lambda s, v, cands, *a, **k: took.extend(cands) or cands[:1]); got = one._choose(); assert [(c["i"], c["j"]) for c in took] == [(2, 8)] == [(c["i"], c["j"]) for c in got] and SC._state("S1")["marks"][0]["by"] == "reel"


def test_it_ships_on():
    assert core.DEFAULTS["MIX_ON"][0] == "TRUE"
