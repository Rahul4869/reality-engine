"""K26, the words: each kind's plot is ordered in its own words, the teller's order does not contradict itself and names one length."""
import json
import pytest
from whatifs import comicwrite as CW, tellkind as TK
from tests.test_comicwrite import spine as make_spine

POWER_TALK = ("of the power", "the power's own", "6 to 12 uses", "\"uses\"", "A use, made up", "more people", "crowd or a city", "god's", "mountain under", "IF THE WISH IS A POWER", "THE LAW OF A POWER", "\"foe\"", "should win")


def cells(setting):
    for k, v in (("COMIC_DRAWER", "stage"), ("TELLING_ON", "TRUE"), ("PAINTED_ON", "TRUE"), ("POWER_LAW_ON", "TRUE"), ("TELL_KINDS_ON", "TRUE"), ("PROMISE_ON", "FALSE")): setting(k, v)


def ordered(tmp_path, kind, step="spine", film=False):
    seen = {}; d = make_spine(); d["people"][1]["name"] = "Ilse"
    d.pop("uses", None)      # the mend is shown the plot itself: one of another kind holds no uses
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step="", **kw):
        seen.setdefault(step, system + "\n" + prompt); return json.dumps(d)
    tmp = tmp_path / f"{kind or 'none'}{step}"; tmp.mkdir()
    purse = CW.Purse("T42", spent=lambda ep: 0.0, keep=0.0, stop=9999.0); book = CW.Book("T42", work=str(tmp))
    idea = {"title": "What If the Sea Obeyed You?", "wish": "the sea obeys"}
    if kind and film: purse.film = {"tell_kind": kind}
    elif kind: idea["tell_kind"] = kind
    if step == "spine": CW.spine_step(idea, purse, ask, book)
    else: CW.mend_step(dict(d, **({"tell_kind": kind} if kind else {})), ["scene 3: raise it"], purse, ask, book)
    return seen[step]


@pytest.mark.parametrize("kind", ["LOVE", "MYSTERY", "TIME", "UNCANNY"])
@pytest.mark.parametrize("step", ["spine", "mend"])
def test_another_kinds_plot_is_ordered_in_its_own_words_and_shorter(tmp_path, setting, kind, step):
    cells(setting); s = ordered(tmp_path, kind, step)
    assert not [w for w in POWER_TALK if w in s]
    block = TK.blocks()[kind]
    assert block.split("FEELS ")[1].split(".")[0] in s and f"FOR THIS KIND, {kind}:" in s and "HOLD: " in s and "THE ONE VIEWER. " in s
    assert len(s) < len(ordered(tmp_path, "", step))


def test_the_kind_the_teller_named_reaches_the_plot_writer(tmp_path, setting):
    cells(setting); s = ordered(tmp_path, "LOVE", film=True)
    assert "FOR THIS KIND, LOVE:" in s and "6 to 12 uses" not in s


@pytest.mark.parametrize("kind", ["", "POWER", "WISH"])
def test_a_power_film_and_a_film_without_a_kind_keep_the_power_plots_order(tmp_path, setting, kind):
    cells(setting); s = ordered(tmp_path, kind)
    assert "6 to 12 uses" in s and "the ONE rule of the power" in s and ("FOR THIS KIND" in s) is bool(kind) and "crowd or a city" in s and CW.plot_law().strip() in s


@pytest.mark.parametrize("kind", ["LOVE", "POWER"])
def test_the_promise_of_another_kind_asks_for_no_foe_and_reads_the_answer(setting, kind):
    cells(setting); seen = []
    moment = {("against" if kind == "LOVE" else "foe"): "her father", "act": "he stays", "breaks": "the silence", "seen_by": "her", "kind": "fear", "size": "person"}
    def ring(step, system, prompt, read, role):
        seen.append(system)
        return read({"promise": "p", "too_small": [], "nonsense": [], "moments": [moment]}) if step == "promise" else read({"picks": [{"n": 1, "want": "yes", "pulse": 9}]})
    got = CW._promise_make("t", "w", ring, film={"tell_kind": kind})
    assert got["moments"][0]["foe"] == "her father"
    assert ("\"foe\"" in seen[0]) == (kind == "POWER")
    if kind == "LOVE": assert len(seen[0]) < len(CW.PROMISE_ASK)


def test_the_tellers_order_does_not_contradict_itself():
    from whatifs import direction as DIR, telling as TL
    plot, law, kinds, direction = CW.plot_law(), TL.law(), TK._text(), " ".join(DIR.text().split())
    assert "\"You\" is a grown" not in TK.HE_IS_IN_IT["he_story"] and "\"you\" or \"I\"" in TK.HE_IS_IN_IT["he_story"] and "known by what he does there" in law
    assert "exception" not in kinds and "it never bends" in plot
    assert "sure of every word" not in law and "does not know either" in kinds
    assert "without a word" not in plot and "as two words" in direction
    assert "out of the rule itself" in plot and "out of the power" not in plot
    assert "sudden force" not in TK.GROWN_UP["movement"] and "restraint, then release" in TK.GROWN_UP["movement"]
    assert "Tonight it comes to a head: what you love can be lost for good." in direction


def told(tmp_path, setting, *lengths, more=None):
    """(the telling asks the teller got, the text that went on) for tellings of so many words, one after another."""
    from whatifs import telling as TL
    setting("TELLING_ON", "TRUE"); asks = []
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step="", **kw):
        if step != "telling": return json.dumps({"stop": "", "why": "", "know": "", "clear": True, "stay": True})
        asks.append(prompt); n = lengths[min(len(asks), len(lengths)) - 1]
        if n is None: raise CW.Held("no room for it")
        return json.dumps({"telling": " ".join(["He goes on."] * (n // 3))})
    purse = CW.Purse("K26", spent=lambda ep: 0.0, keep=0, stop=1e9); book = CW.Book("K26", str(tmp_path / "k26"))
    if more: more(book, purse)
    return asks, TL.tell({"title": "Title One", "wish": "one", "rule": "one"}, {}, purse, ask, book)


@pytest.mark.parametrize("first", [900, 1950])      # since K83 a long telling is told again only past the film's full length (telling.ceiling, 1,847 words here), no longer past the aim
def test_a_telling_told_again_hears_one_length_only(tmp_path, setting, first):
    import re
    from whatifs import telling as TL
    asks, _ = told(tmp_path, setting, first, 1500)
    said = asks[1].split("YOUR TELLING")[1].split("THE TELLING\n")[0]
    assert re.findall(r"\d{3,}", said) == [str(n) for n in TL.aim("K26")], said      # 2 Jan 2027: each story has a length of its own (telling.aim), the same in every call


def test_the_lesson_of_a_length_names_no_count(setting):
    import re
    from whatifs import firsttry as FT, telling as TL
    setting("FIRST_GO_ON", "TRUE")
    FT.refused("telling", "too short: 900 words, and the film needs 1411 or more", "E1"); FT.refused("telling", "too long: 1800 words, and the film's length holds 1663", "E2")
    said = FT.taught("telling")
    assert "too short" in said and "too long" in said and not re.findall(r"\d{3,}", said), said
    long = "He goes on. " * (TL.ceiling() // 3 + 1)      # K83: past the film's full length, not past the aim
    assert not re.findall(r"\d{4}.*\d{4}.*\d{4}", TL._bad(long)) and str(TL.shortest_words()) in TL._bad(long) and TL._bad("He goes on. " * 600) == ""


@pytest.mark.parametrize("third", [1500, 900, None])
def test_a_telling_under_480_s_after_one_retelling_is_told_longer_once_more_and_never_held(tmp_path, setting, third):
    from whatifs import telling as TL
    asks, text = told(tmp_path, setting, 900, 1320, third)      # K83: short of the aim but long enough for a film (telling.least_words) is a note, never a third call
    assert TL.least_words() <= 1320 < TL.shortest_words() and len(asks) == 2 and len(text.split()) == 1320


def test_a_telling_still_too_short_for_a_film_is_told_longer_once_and_then_held_before_any_voice(tmp_path, setting):
    asks = []
    with pytest.raises(CW.Held, match="held before any voice is bought"):      # K83: one longer telling is asked; still under telling.least_words, the film waits before a voice is paid
        told_into(asks, tmp_path, setting, 900, 1200, 1500)
    assert len(asks) == 2


def told_into(asks, tmp_path, setting, *lengths):
    """told(), keeping its asks where a Held leaves them."""
    import whatifs.telling as TL
    setting("TELLING_ON", "TRUE")
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step="", **kw):
        if step != "telling": return json.dumps({"stop": "", "why": "", "know": "", "clear": True, "stay": True})
        asks.append(prompt); return json.dumps({"telling": " ".join(["He goes on."] * (lengths[min(len(asks), len(lengths)) - 1] // 3))})
    purse = CW.Purse("K26", spent=lambda ep: 0.0, keep=0, stop=1e9); book = CW.Book("K26", str(tmp_path / "k26"))
    return TL.tell({"title": "Title One", "wish": "one", "rule": "one"}, {}, purse, ask, book)


def test_the_yardsticks_lines_stand_behind_what_holds(monkeypatch):
    from whatifs import firsttry as FT, lessons as LS, longlearn as LL, marketeye as ME, yardstick as YS
    monkeypatch.setattr(LS, "writer_lines", lambda **k: [f"book {i}" for i in range(20)]); monkeypatch.setattr(ME, "writer_lines", lambda *a: [])
    monkeypatch.setattr(LL, "lines", lambda n=8: [f"long {i}" for i in range(8)]); monkeypatch.setattr(YS, "book_lines", lambda: ["yard one", "yard two"]); monkeypatch.setattr(FT, "lessons", lambda: "first try")
    said = CW.learned().splitlines()
    assert said[1] == "first try" and "yard one" not in said and len(said) == 13      # K18's second pass: what holds stands before the yardstick's two lines
    monkeypatch.setattr(LS, "writer_lines", lambda **k: ["book 0"]); short = CW.learned().splitlines()
    assert "yard one" in short and short.index("book 0") < short.index("yard one")


def test_a_written_paper_keeps_its_first_sentence_on_the_films_row(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CW, "run", lambda *a, **k: {"lines": [{"say": "The sea stood up."}], "paper": {}})
    monkeypatch.setattr(CF.SF, "_store", lambda *a, **k: None); monkeypatch.setattr(CF.SF, "_clock", lambda *a, **k: None); monkeypatch.setattr(CF, "_two_plots", lambda p: (1, 1))
    p = {"id": "SCk26", "idea": "CIk", "title": "A Made-Up One", "plan": {}, "flags": {}}
    try: CF._write(p, str(tmp_path), {})
    except Exception: pass      # what comes after the writing is not looked at here
    assert p.get("opened") == "The sea stood up."


def test_words_already_divided_are_never_told_again_from_the_plot(tmp_path, setting):
    from whatifs import telling as TL
    setting("TELLING_ON", "TRUE")
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step="", **kw):
        return "no json"
    for divided in (False, True):
        purse = CW.Purse("K26", spent=lambda ep: 0.0, keep=0, stop=1e9); book = CW.Book("K26", str(tmp_path / str(divided)))
        if divided: book.get("told_act1", purse, lambda: {"lines": []})
        assert TL.tell({"title": "T", "wish": "w"}, make_spine(), purse, ask, book) == ""
        assert book.has("telling_again") is (not divided)      # not divided: once more from the plot; divided: never


@pytest.mark.parametrize("advice", [False, True])
def test_a_listener_whose_clear_has_lost_its_force_lays_no_story_aside(tmp_path, setting, monkeypatch, advice):
    from whatifs import badrule as BR, telling as TL
    setting("TELLING_ON", "TRUE"); monkeypatch.setattr(BR, "advice", lambda q: advice and q == "listener:clear")
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step="", **kw):
        if step == "telling": return json.dumps({"telling": " ".join(["He goes on."] * 500)})
        return json.dumps({"stop": "", "why": "lost", "know": "", "clear": False, "stay": True} if step == "telling_reader" else {"old": "", "new": ""})
    purse = CW.Purse("K26", spent=lambda ep: 0.0, keep=0, stop=1e9); run = lambda: TL.tell({"title": "T", "wish": "w"}, {}, purse, ask, CW.Book("K26", str(tmp_path / "b")))
    if advice: assert run()
    else:
        with pytest.raises(CW.Held, match="does not hold its listener"): run()
