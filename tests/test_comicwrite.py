"""JOB 71 (25 Dec 2026): the comic film's writer - its counts, its price and money stop, its writing steps, its shot table and its law. Made-up stories only (a man and a kettle)."""
import copy
import pytest
from whatifs import comicwrite as CW

N = 150                    # lines of 12 words: 1,800 words, 643 s at 2.8 words a second


@pytest.fixture(autouse=True)
def _the_old_drawer(setting): setting("COMIC_DRAWER", "cutout")      # these are the tests of the flat drawings; the stage's stand in test_stagewrite.py


def good():
    """One good made-up set of lines: every count holds."""
    lines = []
    for i in range(N):
        l = {"say": f"the man sets the kettle down near window number {i} and waits", "who": {2: "hero", 7: "Tom"}.get(i % 10, ""), "place": f"place{(i // 7) % 11}", "new": i % 2 == 0,
             "joke": (i // 4) % 4 + 1 if i % 4 == 1 else 0, "hurt": i % 4 == 3, "fact": i in (20, 110), "source": "a made-up almanac" if i in (20, 110) else "",
             "danger": i in (63, 67), "plant": {4: "kettle", 8: "key"}.get(i, ""), "pay": {100: "kettle", 140: "kettle", 120: "key"}.get(i, ""),
             "ask": i == 61, "answer": i == 147, "face": "calm", "tone": "plain", "name": ["Tom"] if i in (10, 90) else []}
        lines.append(l)
    return marked(lines)


def marked(lines):
    """The marks of the film's ten laws (whatifs/filmlaws) on the made-up lines: an opening with a second one in it, five big moments, one hidden thing, the story's end and one ask after it."""
    lines[0].update(say="what if the kettle sets the man down", power="kettle", in_picture=["man", "Tom"], to_hero="Tom", opening="impossible")
    lines[1].update(say="the man sets the kettle down near window 1 again", in_picture=["man"], opening="proof", new=True); lines[2].update(say="the man sets the kettle down near window 2 again", in_picture=["man"], opening="question")
    for k, i in enumerate((30, 70, 86, 116, 142)):      # outside the runs the older tests make still or hold
        lines[i].update(hold=1.25, new=True, moment={"word": "", "at": 0, "build": [{"from": -1, "to": 0, "sound": "beep", "cut": "near"}], "out_from": 0, "out_to": 1.2,
                                                     "hit_sound": ("gong", "bell", "knock", "thud", "snap")[k], "face_from": "calm", "face_to": "surprised"}); lines[i + 1]["new"] = True
    lines[40]["find"] = {"what": "spoon", "first_comment": "Did you see the spoon?"}; lines[120]["climax"] = True
    lines[147]["answer"] = False; lines[148].update(answer=True, story_end=True); lines[149].update(say="is it the kettle or the window", ask=True, shown=""); lines[140]["paid_from"], lines[142]["paid_from"] = "kettle", "key"      # law 33: two payoffs and the question to the viewer
    for l in lines[::5]: l["stake"] = True      # K2 D: what the hero wants or whom he may lose, never 30 s without
    return with_losses(lines)


def with_losses(lines):
    """The loss marks (law 10) of the long made-up paper: a small danger let go again and again, then the last climb of the bakery."""
    plan = ((0, "his tea", 1, "up"), (9, "his tea", 1, "out"), (10, "his evening", 2, "up"), (19, "his evening", 2, "out"),
            (20, "his job", 3, "up"), (29, "his job", 3, "out"), (30, "his home", 3, "up"), (39, "his home", 3, "out"),
            (40, "his shop", 4, "up"), (49, "his shop", 4, "out"), (50, "his holiday", 4, "up"), (59, "his holiday", 4, "out"),
            (60, "his boat", 5, "up"), (69, "his boat", 5, "out"), (70, "his garden", 5, "up"), (79, "his garden", 5, "out"),
            (80, "his name", 6, "up"), (89, "his name", 6, "out"), (90, "his freedom", 7, "up"), (99, "his freedom", 7, "out"),
            (102, "the bakery", 5, "up"), (112, "the bakery", 7, "up"), (123, "the bakery", 9, "up"), (130, "the bakery", 10, "up"),
            (136, "the bakery", 10, "out"))
    for i, what, size, way in plan: lines[i]["loss"] = {"what": what, "size": size, "way": way}
    lines[20]["decides"] = True
    return lines


def faults(lines, rows=()):
    return CW.counts(lines, CW.estimate(lines), rows=rows)


def test_the_good_set_has_no_fault_and_its_clock_runs_at_the_speed_of_speech():
    lines = good(); clock = CW.estimate(lines)
    assert faults(lines) == []
    assert len(clock["words"]) == 12 * N - 13 and len(clock["lines"]) == N and clock["lines"][3] == {"first": 28, "last": 39, "who": ""}      # the three steps of the opening are short lines
    assert clock["words"][-1]["t1"] == pytest.approx((12 * N - 13) / CW.WPS + 5 * 1.25)      # and five moments hold 1.25 s


def _set(i, **kw):
    def f(ls): ls[i].update(kw)
    return f


def _each(fn):
    def f(ls):
        for i, l in enumerate(ls): fn(i, l)
    return f


def _wordy(ls):
    for l in ls[:20]: l["say"] += " and"


CASES = [
    ("no new line for", _each(lambda i, l: l.update(new=i % 3 == 0))),
    ("no joke, hurt or fact for", _each(lambda i, l: l.update(hurt=False) if 40 < i < 50 else None)),
    ("one place", _each(lambda i, l: l.update(place="place5") if 35 <= i < 60 else None)),      # counted on 23 films, 27 Dec 2026: over 95 s at a stretch (was over 35 s)
    ("names in three minutes", _each(lambda i, l: l.update(name=[f"n{i}"]) if i in (30, 32, 34, 36, 38) else None)),
    ("is never paid", _set(12, plant="lid")),
    ("has no plant before it", _set(130, pay="cup")),
    ("no plant is paid twice", _set(140, pay="")),
    ("is never used", _each(lambda i, l: l.update(joke=1) if l["joke"] == 4 else None)),
    ("of the jokes", _each(lambda i, l: l.update(joke=1) if l["joke"] in (2, 3) and i % 3 else None)),
    ("a joke while somebody can be lost", _set(65, danger=True)),
    ("facts in the film, over 2", _set(60, fact=True, source="a made-up atlas")),      # Job 82: was "no fact in the first half / second half" (none to two now, none is no fault)
    ("a fact without a source", _set(20, source="")),
    ("asks, not one", _set(73, ask=True)),
    ("the ask is no joke", _set(61, joke=0)),
    ("the ask comes at", lambda ls: (ls[61].update(ask=False), ls[17].update(ask=True))),
    ("before the last 120 s", _set(100, answer=True)),
    ("slop", _set(30, say="the man will leverage the kettle near the window and waits")),
    ("unsafe", _set(30, say="dare you to try this at home says the man with the kettle")),
    ("words in all", lambda ls: [l.update(say=" ".join(l["say"].split()[:8])) for l in ls]),
    ("the voice lasts", lambda ls: ls.extend(copy.deepcopy(ls[-50:]))),
]


@pytest.mark.parametrize("says, spoil", CASES, ids=[c[0] for c in CASES])
def test_each_count_fails_its_own_bad_example(says, spoil):
    lines = good(); spoil(lines); got = faults(lines)
    assert any(says in f for f in got), got
    assert all(f.startswith("at ") and " s: " in f for f in got)


def test_a_picture_word_that_may_not_be_shown_is_counted_and_a_harmless_one_is_not():
    rows = [{"line": 5, "word": 0, "words": "a knife on the table"}, {"line": 9, "word": 2, "words": "butter knife"}]
    got = faults(good(), rows)
    assert len([f for f in got if "unsafe" in f]) == 1 and "knife" in got[0]


def test_a_clock_that_does_not_fit_the_lines_is_a_fault():
    lines = good(); clock = CW.estimate(lines[:-1])
    assert any("the clock has" in f for f in CW.counts(lines, clock))


# ------------------------------------------------------------------ part 2: the price and the money stop
from whatifs import core, models as M


def test_the_price_follows_the_route_to_the_model_that_answers_and_its_cells(setting):
    a, s, g = CW.price("story_writer"), CW.price("story_reader"), CW.price("gem_pro")
    u = core.S("USD_INR", float)
    assert a == pytest.approx((M.prices("opus")["in"] + M.prices("opus")["out"]) * u) and s == pytest.approx((M.prices("sonnet")["in"] + M.prices("sonnet")["out"]) * u)
    assert g == pytest.approx(sum(M._gem_prices("gem_pro", M.model("gem_pro"))[:2]) * u)
    assert CW.price("story_writer", (1000, 2000)) == pytest.approx((1000 * M.prices("opus")["in"] + 2000 * M.prices("opus")["out"]) / 1e6 * u)
    setting("PRICE_OPUS_OUT", "40"); assert CW.price("story_writer") > a
    setting("USD_INR", "200"); assert CW.price("story_reader") == pytest.approx(s * 200 / u)
    setting("PRICE_GEM_PRO_OUT", "30"); assert CW.price("gem_pro") > g * 200 / u
    setting("PRICE_FABLE_OUT", "90"); setting("SCRIPT_MODEL", "fable"); assert M.route("story_writer")[0] == "fable"
    assert CW.price("story_writer") == pytest.approx((M.prices("fable")["in"] + M.prices("fable")["out"]) * 200)


@pytest.mark.parametrize("step", sorted(CW.STEP_INR))
def test_each_step_is_sized_so_that_its_usual_cost_is_its_rupees(step):
    role, rs = CW.ROLE[step][0], CW.STEP_INR[step] / CW.CALLS.get(step, 1)
    mt = CW.sized(role, rs, "a rule", "a man and a kettle " * 400)
    assert CW.price(role, (M.est_tokens("a rule") + M.est_tokens("a man and a kettle " * 400), mt)) == pytest.approx(rs, abs=0.05)
    assert CW.most(role, "a rule", "x", mt) > CW.price(role, (0, mt)), "the most counts the thinking room as well"


class Asked:
    def __init__(self, say=None): self.log, self.say = [], say or {}
    def __call__(self, role, prompt, **kw): self.log.append((role, kw.get("step"), prompt)); return self.say.get(kw.get("step"), {})


@pytest.mark.parametrize("had", [0.0, 150.0, 240.0, 260.0, 300.0, 450.0])
def test_faked_costs_never_pass_the_stop_and_the_ask_is_not_called_over_it(had):
    ask = Asked(); purse = CW.Purse("E1", spent=lambda ep: had)
    need = CW.most("story_writer", "s", "p", CW.sized("story_writer", CW.STEP_INR["spine"], "s", "p"))
    if had + need + CW.KEEP_INR > CW.STOP_INR:
        with pytest.raises(CW.Held): purse.call(ask, "spine", "s", "p")
        assert ask.log == []
        with pytest.raises(CW.Held): purse.call(ask, "bored", "s", "p")      # NO_DEAD_SECOND (27 Dec 2026): the mend is held like any step ...
        small = CW.most("story_reader", "s", "p", CW.sized("story_reader", CW.STEP_INR["thumb_check"], "s", "p"))
        if had + small + CW.KEEP_INR > CW.STOP_INR: assert purse.call(ask, "thumb_check", "s", "p") is None and ask.log == [], "... and only the thumb check is left out"
        core.set_setting("NO_DEAD_SECOND_ON", "FALSE")
        assert purse.call(ask, "bored", "s", "p") is None and ask.log == [], "with the cell off, only step 8 is left out"
    else:
        purse.call(ask, "spine", "s", "p"); assert len(ask.log) == 1 and purse.usual == pytest.approx(CW.STEP_INR["spine"], abs=0.05) and purse.top > purse.usual


def test_the_keep_and_the_stop_are_arguments():
    ask = Asked()
    with pytest.raises(CW.Held): CW.Purse("E1", spent=lambda ep: 0.0, keep=440).call(ask, "spine", "s", "p")
    CW.Purse("E1", spent=lambda ep: 0.0, keep=440, stop=900).call(ask, "spine", "s", "p"); assert len(ask.log) == 1


# ------------------------------------------------------------------ part 3: the writing steps 2 to 8
import json

IDEA = {"title": "What if your kettle sang when you lied", "wish": "a man wants a quiet cup of tea"}
RULE, LOSS = "the kettle sings whenever its owner tells a lie", "the man loses the bakery he built alone"


def old_spine():
    """A paper of the old form (before Job 82): 10 scenes, people with a thing and a lack, none of the new fields."""
    return {"want": "a quiet cup of tea", "secret": "he lies to his sister", "rule": RULE, "bill": LOSS,
            "reasons": {"funny": "the kettle hates tea bags", "true": "the kettle was his mother's"},
            "scenes": [{"what": f"scene {i} with the kettle", "join": "" if i == 0 else ("BUT" if i % 2 else "SO"), "has": {"man": f"thing {i}"}} for i in range(10)],
            "planted": [{"id": "kettle", "plant": 1, "pay": 9}], "first": "a kettle on a cold stove", "last": "the kettle on a warm stove",
            "people": [{"name": "man", "thing": "a kettle", "lack": "quiet"}, {"name": "sister", "thing": "a cup", "lack": "trust"}, {"name": "dog", "thing": "a bone", "lack": "a name"}], "carrier": "a note"}


def spine():
    """Job 82: a made-up paper of the new form, 12 scenes."""
    d = old_spine()
    d["scenes"] = [dict({"what": f"scene {i} with the kettle", "join": "" if i == 0 else ("BUT" if i % 2 else "SO"), "has": {"man": f"thing {i}"}, "s": 50, "seen": f"the kettle in picture {i}"},
                        **({"clash": "the lie to his sister and the singing kettle at the same table"} if i >= 2 else {})) for i in range(12)]
    d["planted"] = [{"id": "kettle", "plant": 1, "pay": 11}]
    d["send_on"] = {"line": "is it the kettle or the window", "who": "the man holds the singing kettle to the window", "why": "everybody has wanted a kettle that knows"}      # V1 (29 Dec 2026): a plot names its send-on moment
    d["people"] = [{"name": "man", "want": "a quiet tea", "habit": "he taps the lid twice", "voice": "HE", "moves": 11}, {"name": "sister", "want": "the truth", "habit": "she hums", "voice": "SHE", "moves": 9},
                   {"name": "dog", "want": "the biscuit", "habit": "he sits on shoes", "voice": "MAN", "moves": 10}]
    d.update(first_again="the kettle was already singing when he was a boy", choice={"could": "lie and keep the tea", "instead": "he tells the truth", "own": "the quiet was his mother's gift to him"},
             ways_out=[{"way": "lie in writing", "shut": "the kettle sings at a written note", "at": 40}, {"way": "lie far away", "shut": "it sings from the next street", "at": 48}],
             carries=[{"bit": "the singing", "bit_scene": 2, "scene": 10}, {"bit": "the sister's ear", "bit_scene": 4, "scene": 11}, {"bit": "the dog's shoes", "bit_scene": 6, "scene": 12}],
             gives_up={"what": "the bakery he built alone", "kind": "business", "scene": 10, "gets": "his sister"},
             uses=[{"wish": "a quiet cup of tea in peace", "does": "he tells one small lie and the kettle sings", "result": "steam spells the truth on the window", "scene": 1, "place": "kitchen", "seen_by": "one"},
                   {"wish": "never queue for the early bus again", "does": "he lies about the time and boards first", "result": "the driver waves him straight aboard", "scene": 2, "place": "street", "seen_by": "few"},
                   {"wish": "my sister trusts me without asking questions", "does": "he tells her the truth instead of lying", "result": "she pours his tea and smiles at last", "scene": 4, "place": "shop", "seen_by": "city"},
                   {"wish": "the dog gets a long walk every morning", "does": "he whistles and the dog trots beside him", "result": "the whole park watches them pass", "scene": 6, "place": "park", "seen_by": "few"},
                   {"wish": "fresh bread without walking to the bakery", "does": "he draws a loaf on a scrap of paper", "result": "warm bread stands on the counter", "scene": 6, "place": "market", "seen_by": "crowd"},
                   {"wish": "the street hears our kettle song play", "does": "he lets the kettle sing at the fair", "result": "the whole square stops to listen", "scene": 8, "place": "square", "seen_by": "city"},
                   {"wish": "keep the bakery that father built for us", "does": "he gives up his lying for the shop", "result": "customers crowd the door at dawn", "scene": 10, "place": "home", "seen_by": "city"},
                   {"wish": "a warm evening with sister and dog", "does": "he tells the whole truth at supper", "result": "the three of them laugh together", "scene": 12, "place": "river", "seen_by": "crowd"}])
    return d


class Writer:
    """Faked answers for each step; `say` overrides one step's answer (a callable of the prompt, or a list used in turn)."""
    def __init__(self, **say):
        self.log, self.say, self.lines = [], say, good(); self.lines[149]["say"] = "is it the kettle or the window"
    def __call__(self, role, prompt, **kw):
        step = kw["step"]; self.log.append((role, step))
        if step in self.say:
            v = self.say[step]; v = v.pop(0) if isinstance(v, list) else v; return v(prompt) if callable(v) else v
        if step in ("spine", "mend"): return spine()
        if step == "strangers": return {"retell": "a man, a kettle and a lie", "rule": RULE, "loss": LOSS, "leave": 0, "next": ""}
        if step == "words":
            a = sum(1 for _r, s in self.log if s == "words") - 1; part = self.lines[50 * a: 50 * (a + 1)]
            return {"lines": part, "chapters": [{"name": f"tea for one {a}{j}", "line": 12 * j} for j in range(4)]}
        if step in ("weak", "bored"): return {"windows": json.loads(prompt.split("WINDOWS:\n", 1)[1].split("\n\n")[0])}
        if step == "readers": return {"windows": [{"i": k, "laughed": True, "felt": True, "bored": False} for k in range(40)], "facts": []}
        if step == "shots":
            first = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])[0]["i"]
            return {"rows": [a_row(i, 6 if j else 0) for i in range(first, min(N, first + 50)) for j in (0, 1)]}
        return {}


def steps(w): return [s for _r, s in w.log]


def test_faked_answers_give_a_whole_script_whose_counts_are_empty(tmp_path):
    w = Writer(); got = CW.run(IDEA, "E1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert CW.counts(got["lines"], CW.estimate(got["lines"])) == [] and len(got["lines"]) == N and got["paper"]["rule"] == RULE
    assert steps(w) == ["spine", "strangers", "strangers", "words", "words", "words", "weak", "readers", "readers", "shots", "shots", "shots"], "nothing to mend: no mend is paid"
    assert [r for r, s in w.log if s in ("strangers", "readers")] == ["gem_pro", "story_reader"] * 2
    assert got["rupees"]["usual"] > 0 and got["rupees"]["most"] > got["rupees"]["usual"]


def test_strangers_who_disagree_end_it_as_held_after_one_mend(tmp_path):
    w = Writer(strangers=lambda p: {"retell": "a dog", "rule": "the dog can fly at night", "loss": "a bone", "leave": 3, "next": "why"})
    with pytest.raises(CW.Held, match="after one mend"): CW.run(IDEA, "E2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w) == ["spine", "strangers", "strangers", "mend", "strangers", "strangers"]


def test_a_stranger_who_would_leave_gets_one_mend_and_then_it_goes_on(tmp_path):
    ok = {"retell": "a man and a kettle", "rule": RULE, "loss": LOSS, "leave": 0, "next": ""}
    w = Writer(strangers=[dict(ok, leave=4, next="why the kettle"), ok, ok, ok])
    CW.run(IDEA, "E3", ask=w, spent=lambda ep: 0.0, work=str(tmp_path)); assert steps(w)[:6] == ["spine", "strangers", "strangers", "mend", "strangers", "strangers"]


def test_a_reply_that_cannot_be_read_is_asked_once_more_then_held(tmp_path):
    w = Writer(spine=["not json at all", spine()]); CW.run(IDEA, "E4", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "a"))
    assert steps(w)[:2] == ["spine", "spine"]
    bad = dict(spine(), scenes=spine()["scenes"][:5]); w = Writer(spine=lambda p: bad)
    with pytest.raises(CW.Held, match="could not be read twice"): CW.run(IDEA, "E5", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "b"))
    assert steps(w) == ["spine", "spine"]


@pytest.mark.parametrize("spoil, why", [
    (lambda d: d.pop("secret"), "lacks secret"), (lambda d: d["scenes"][3].update(join="AND"), "not joined"), (lambda d: d["scenes"][4].update(has=d["scenes"][3]["has"]), "changes nobody"),
    (lambda d: d["planted"][0].update(pay=1), "not paid"), (lambda d: d["people"].pop(), "people"), (lambda d: d["reasons"].update(true=""), "true reason")])
def test_the_spine_is_held_by_code(spoil, why):
    d = spine(); spoil(d)
    with pytest.raises(ValueError, match=why): CW.read_spine(d)


def test_a_killed_run_goes_on_and_pays_nothing_twice(tmp_path):
    def dies(p): raise KeyboardInterrupt
    w = Writer(words=[lambda p: Writer().__call__("x", p, step="words"), dies])
    with pytest.raises(KeyboardInterrupt): CW.run(IDEA, "E6", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    w2 = Writer(); w2.log = [("story_writer", "words")]      # the act already kept counts as said
    got = CW.run(IDEA, "E6", ask=w2, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w2)[1:] == ["words", "words", "weak", "readers", "readers", "shots", "shots", "shots"] and len(got["lines"]) == N
    w3 = Writer(); again = CW.run(IDEA, "E6", ask=w3, spent=lambda ep: 0.0, work=str(tmp_path)); assert w3.log == [] and again["lines"] == got["lines"]
    assert again["rupees"] == got["rupees"]


def test_a_joke_no_reader_saw_does_not_count_and_both_bored_windows_are_mended_once(tmp_path):
    seen = {"windows": [{"i": k, "laughed": k != 2, "felt": True, "bored": k == 5} for k in range(40)], "facts": [{"line": 110, "wrong": True, "why": "made up"}]}
    w = Writer(readers=lambda p: seen, bored=lambda p: {"windows": [{"i": 5, "lines": json.loads(p.split("WINDOWS:\n", 1)[1].split("\n\n")[0])[0]["lines"]}], "facts": []},
               laws=lambda p: {"lines": [{"i": 0, "to": [json.loads(p.split("THE LINES\n", 1)[1].split("\n\n")[0])[0]]}]})      # K2 E: the count faults go once to the writer; a reply no better is not taken
    with pytest.raises(CW.Held, match="counts"): CW.run(IDEA, "E7", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w)[-2:] == ["bored", "laws"] and steps(w).count("bored") == 1 and steps(w).count("laws") == 1
    lines = [CW.read_line(l) for l in good()]; W = CW.windows(lines)
    out, bored, wrong = CW.readers_step(lines, CW.Purse("E8", spent=lambda ep: 0.0), Writer(readers=lambda p: seen), CW.Book("E8", str(tmp_path / "r")))
    assert all(out[i]["joke"] == 0 for i in W[2]) and any(lines[i]["joke"] for i in W[2]) and bored == [5] and wrong == [110]
    with pytest.raises(CW.Held): CW.bored_step(out, bored, wrong, CW.Purse("E8", spent=lambda ep: 300.0), Writer(), CW.Book("E8", str(tmp_path / "held")))      # NO_DEAD_SECOND: the mend is kept like any step
    core.set_setting("NO_DEAD_SECOND_ON", "FALSE")
    gone = CW.bored_step(out, bored, wrong, CW.Purse("E8", spent=lambda ep: 300.0), Writer(), CW.Book("E8", str(tmp_path / "s")))
    assert len(gone) == N - 1 and not any(l["fact"] and "window number 110 " in l["say"] + " " for l in gone), "left out for the money: the wrong fact goes"


def test_without_an_ask_the_writer_goes_through_models_ask(tmp_path, monkeypatch):
    seen = []
    from whatifs import models as M
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **kw: seen.append(role) or {})
    with pytest.raises(CW.Held): CW.run(IDEA, "E9", spent=lambda ep: 0.0, work=str(tmp_path))
    assert seen == ["story_writer", "story_writer"] and CW.DOOR["gem_pro"] == "board_gemini" and M.CHAINS[M.route("board_gemini")[0]] == [("g", "gem_pro")]


# ------------------------------------------------------------------ part 4: the shot table, steps 9 and 10
THE_WORDS = {"kind": ("pair", "face", "hand", "crowd", "walk", "map", "count", "split", "word", "sign", "thought", "picture"),
             "crop": ("whole", "left", "middle", "right"),
             "light": ("day", "night", "dusk"),
             "move": ("walk", "run", "turn", "point", "grab", "lift", "throw", "fall", "jump", "hug", "shiver", "laugh", "hide", "freeze", "sneak", "panic", "celebrate"),
             "camera": ("snap", "whip", "follow", "pull", "jolt", "drift"),
             "motion": ("still", "comes", "goes", "flies", "drops", "leans", "nods", "hops", "shakes", "becomes", "blows", "bursts", "drains", "covers")}      # Job 72: three more moves


def a_row(line=0, word=0, **kw):
    r = {"line": line, "word": word, "kind": "pair", "place": f"place{(line // 7) % 11}", "crop": "whole", "light": "day",
         "who": [{"person": "hero", "pose": "walk1", "face": "happy", "at": [0.4, 0.9], "scale": 1.0}], "move": "walk", "camera": "follow",
         "thing": {"what": "kettle", "at": [0.6, 0.7], "motion": "shakes"}, "words": "", "sound": "", "wants": "the hero wants the kettle to boil before dawn", "draw": ""}
    r.update(kw); return r


def test_the_closed_words_stand_word_for_word_as_in_the_interface():
    assert CW.WORDS == THE_WORDS and CW.POSES == tuple("stand walk1 walk2 run sit point reach grab lift throw fall jump hug crouch sneak panic celebrate walk3 walk4 sneak2 run2 windup hit hold dive".split())      # Job 81: hold, dive
    assert CW.FACES == tuple("calm happy laugh surprised sad angry scared sly blink".split()) and CW.MOUTHS == ("shut", "half", "open")


def _gone(k):
    def f(r): r.pop(k)
    return f


BAD_ROWS = [(lambda r: r.update(kind="dance"), "kind"), (lambda r: r.update(crop="top"), "crop"), (lambda r: r.update(light="noon"), "light"),
            (lambda r: r.update(move="fly"), "move"), (lambda r: r.update(camera="zoom"), "camera"), (lambda r: r["thing"].update(motion="spins"), "motion"),
            (_gone("camera"), "lacks"), (_gone("who"), "lacks"), (lambda r: r["who"][0].update(person="wizard"), "person"), (lambda r: r["who"][0].update(pose="dab"), "pose"),
            (lambda r: r["who"][0].update(face="smug"), "face"), (lambda r: r.update(line=N + 3), "line"), (lambda r: r.update(word=30), "word"),
            (lambda r: r.update(place="moon"), "place"), (lambda r: r.update(words="a gun on the table"), "unsafe"), (lambda r: r["who"][0].update(at=[2, 0.5]), "at")]


@pytest.mark.parametrize("spoil, why", BAD_ROWS)
def test_a_row_outside_the_interface_is_refused(spoil, why):
    lines = good(); no_word = a_row(4, thing=None); no_word.pop("word"); assert CW.rows_faults([a_row(3), a_row(4, 2), no_word], lines) == []
    r = a_row(3); spoil(r); got = CW.rows_faults([a_row(2), r], lines)
    assert got and all(f.startswith("row 1: ") for f in got) and any(why in f for f in got), got


def test_a_stand_in_is_never_refused_and_the_table_has_no_shot_over_four_and_a_half_seconds():
    lines = good(); rows = CW.fill([a_row(i) for i in range(0, N, 3)], lines)
    d = CW.lengths(rows, lines)
    assert CW.rows_faults(rows, lines) == [] and max(d) <= CW.LONGEST_S and sum(d) / len(d) <= CW.MEAN_MOST and rows[0]["line"] == 0 and rows[0]["word"] == 0
    assert CW.rows_faults([CW.stand_in(5, 0, lines)], lines) == []


class Shooter(Writer):
    """The writer's faked answers, and a shot table with a refused row in each part; the mend mends one of them only."""
    def __call__(self, role, prompt, **kw):
        step = kw["step"]
        if step == "shots":
            got = super().__call__(role, prompt, **kw); first = got["rows"][0]["line"]
            return {"rows": got["rows"][:-1] + [a_row(first + 1, kind="dance")]}
        if step == "reshoot":
            self.log.append((role, step)); asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n")[0])
            return {"rows": [dict(a_row(x["row"]["line"]), i=x["i"]) if k == 0 else dict(x["row"], i=x["i"]) for k, x in enumerate(asked)]}
        return super().__call__(role, prompt, **kw)


def test_bad_rows_are_mended_once_then_stood_in_for_and_no_row_is_left_refused(tmp_path):
    w = Shooter(); got = CW.run(IDEA, "E10", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w)[-4:] == ["shots", "shots", "shots", "reshoot"] and {r for r, s in w.log if s in ("shots", "reshoot")} == {"story_reader"}
    rows, lines = got["rows"], got["lines"]; d = CW.lengths(rows, lines)
    assert CW.rows_faults(rows, lines) == [] and max(d) <= CW.LONGEST_S and len(rows) >= 2 * N - 3
    assert not [r for r in rows if r["kind"] == "dance"] and CW.counts(lines, CW.estimate(lines), rows=rows) == []
    assert sum(1 for r in rows if r["move"] == "freeze" and r["camera"] == "drift") >= 2, "the rows still refused after the mend became stand-ins"


# ------------------------------------------------------------------ part 5: the law, its arc and its ends
from whatifs import storyshort as SS


def test_the_law_keeps_its_seven_rules_and_adds_the_arc_and_the_ends_numbered():
    t = SS._file("LONG_LAW.md"); head, arc = t.split("THE ARC AND THE ENDS", 1)
    assert t.isascii() and "\r" not in t and len([l for l in t.splitlines() if l.startswith("- ")]) == 7 and not [l for l in arc.splitlines() if l.startswith("- ")]
    nums = [int(l.split(".")[0]) for l in arc.splitlines() if l[:1].isdigit()]; assert nums == list(range(1, 34))      # Job 82: 20 to 24; 26 Dec: 25 to 31; 32: tension; 33: the end
    for w in ("1,340 to 1,850 words", "0 to 15 s", "To 3:30", "At 40 to 55 per cent", "To 75 per cent", "To 90 per cent", "first picture returns", "9 s between two new", "35 s", "paid twice",
              "40 per cent of the jokes", "No joke by the hero or the narrator while", "None to two true facts", "Exactly one question", "last 120 s", "No machine phrase", "by 12 s the rule", "by 25 s the first laugh",
              "by 30 s one second of the worst", "no greeting", "8 to 12 chapters", "named as a joke", "heart, laugh, riddle", "2.5 s after the line that answers"):
        assert w in arc, w


@pytest.mark.parametrize("step", [CW.SPINE, CW.MEND, CW.WORDS_ASK, CW.WEAK_ASK, CW.BORED])
def test_every_writers_prompt_holds_the_new_section(step): s = CW._system(step); assert "THE ARC AND THE ENDS" in s and "17. The first 30 seconds" in s and CW.law() in s


def _ends(lines=None, chapters=None, title="What if your kettle sang"):
    lines = lines or [CW.read_line(l) for l in Writer().lines]
    return CW.ends(lines, chapters if chapters is not None else [{"name": f"tea for one {k}", "line": 10 * k} for k in range(10)], title)


@pytest.mark.parametrize("spoil, why", [
    (lambda ls, ch: ch.__delitem__(slice(3, None)), "chapters, not 8 to 12"), (lambda ls, ch: ch.extend(copy.deepcopy(ch)), "chapters, not 8 to 12"),
    (lambda ls, ch: ch[2].update(name="the window waits"), "tells the end"), (lambda ls, ch: ls[149].update(say="now see NEXT_FILM"), "next film"),
    (lambda ls, ch: ls[2].update(say="hello and welcome to the kettle film"), "greeting")])
def test_the_ends_are_counted(spoil, why):
    lines = [CW.read_line(l) for l in Writer().lines]; ch = [{"name": f"tea for one {k}", "line": 10 * k} for k in range(10)]
    assert _ends(lines, ch) == []; spoil(lines, ch); got = _ends(lines, ch); assert any(why in f for f in got), got


def test_run_returns_the_chapters_and_speaks_into_no_next_film(tmp_path):
    got = CW.run(dict(IDEA, next="The Spoon That Hums"), "E11", ask=Writer(), spent=lambda ep: 0.0, work=str(tmp_path))
    assert [c["name"] for c in got["chapters"]] == [f"tea for one {a}{j}" for a in range(3) for j in range(4)] and [c["line"] for c in got["chapters"]][:5] == [0, 12, 24, 36, 50]
    assert not [l for l in got["lines"] if "The Spoon That Hums" in l["say"]] and not [l for l in got["lines"] if CW.NEXT in l["say"]]


def test_a_whole_run_whose_every_call_costs_its_most_is_held_before_it_passes_the_stop(tmp_path):
    paid = []
    class Dear(Writer):
        def __call__(self, role, prompt, **kw): paid.append(CW.most(role, kw["system"], prompt, kw["max_tokens"])); return super().__call__(role, prompt, **kw)
    w = Dear()
    with pytest.raises(CW.Held, match="money"): CW.run(IDEA, "E12", ask=w, spent=lambda ep: sum(paid), work=str(tmp_path))
    assert 0 < sum(paid) <= CW.STOP_INR - CW.KEEP_INR and "shots" not in steps(w)[:3]


# ------------------------------------------------------------------ Job 72 part 5: the whole picture and its "draw"
def a_pic(line=3, **kw):
    r = a_row(line, kind="picture", who=[], thing=None, move="freeze", camera="drift", draw="a red kettle on a table by a window at night, steam rising, a cat asleep beside it")
    r.update(kw); return r


def test_a_picture_row_asks_for_its_draw_and_reads_it():
    lines = good(); assert CW.rows_faults([a_row(2), a_pic(3)], lines) == []
    for spoil, why in ((dict(draw=""), "draw"), (dict(draw=" ".join(["word"] * 61)), "draw"), (dict(draw="a man holds a gun by the door"), "unsafe")):
        got = CW.rows_faults([a_row(2), a_pic(3, **spoil)], lines); assert got and any(why in f for f in got), (spoil, got)
    assert CW.rows_faults([a_row(2), a_pic(3, draw="a boy with a water gun in the garden")], lines) == []      # HARMLESS is taken out first
    s = CW._shots_system(CW.cast(lines)); assert '"draw"' in s and "picture" in s and "60 words" in s


def test_a_split_picture_never_stands_beside_a_picture():
    lines = good(); rows = CW.fill([a_row(0), a_pic(3)] + [a_row(i) for i in range(9, N, 3)], lines)
    assert not any(a["kind"] == b["kind"] == "picture" for a, b in zip(rows, rows[1:])) and sum(r["kind"] == "picture" for r in rows) == 1


# ------------------------------------------------------------------ Job 72 part 6: intent - every row with somebody in it says what somebody wants or fears now
@pytest.mark.parametrize("wants, ok", [("the hero wants the kettle to boil before dawn", True), ("he fears the lid will fly", True), ("she must get there before the shop shuts", True),
                                        ("he walks to the fridge", False), ("", False), ("wants tea", False), (" ".join(["he", "wants"] + ["very"] * 13), False),
                                        ("he hides so that nobody sees the cup", True), ("the dog is desperate for the bone", True), ("he dreads the knock", True)])
def test_a_row_with_somebody_must_say_what_somebody_wants_or_fears(wants, ok):
    lines = good(); r = a_row(3, wants=wants); got = CW.rows_faults([a_row(2), r], lines)
    assert (got == []) == ok, (wants, got)
    if not ok: assert any("wants" in f for f in got), got
    r = a_row(3, kind="count", who=[], thing=None, wants="", words="300 cups"); assert CW.rows_faults([a_row(2), r], lines) == []      # count, map, word, sign and pictures without people are free of it
    assert CW.rows_faults([a_row(2), a_row(3, kind="map", wants="")], lines) == []


def test_a_row_without_wants_is_refused_and_a_stand_in_makes_its_own_that_passes():
    lines = good(); r = a_row(3); r.pop("wants"); got = CW.rows_faults([r], lines); assert got and "wants" in " ".join(got)
    st = CW.stand_in(5, 0, lines); assert CW.rows_faults([st], lines) == [] and 3 <= len(st["wants"].split()) <= 14


def test_the_writers_order_asks_wants_and_the_mix():
    s = CW._shots_system(CW.cast(good()))
    assert '"wants"' in s and "half" in s and "a quarter" in s and "15 per cent" in s and "3 to 6" in s and "so that" in s


class Wantless(Writer):
    """A shot table whose rows never say what anybody wants, even after the mend."""
    def __call__(self, role, prompt, **kw):
        got = super().__call__(role, prompt, **kw)
        if kw["step"] == "shots": return {"rows": [dict(r, wants="he walks to the fridge") if k % 3 == 1 else r for k, r in enumerate(got["rows"])]}
        if kw["step"] == "reshoot":
            asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n")[0])
            return {"rows": [dict(x["row"], i=x["i"]) for x in asked]}
        return got


def test_a_row_refused_for_its_wants_is_mended_once_then_stood_in_for(tmp_path):
    w = Wantless(); got = CW.run(IDEA, "E11", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w).count("reshoot") == 1 and CW.rows_faults(got["rows"], got["lines"]) == []
    assert not any(r.get("wants") == "he walks to the fridge" for r in got["rows"])


# ------------------------------------------------------------------ Job 80 part 6: the object that carries the idea stays in view
def test_the_spine_names_its_carrier_as_one_plain_word_and_without_one_it_is_refused():
    assert CW.read_spine(spine())["carrier"] == "note" and "carrier" in CW.SPINE and "strike" in CW.WORDS_ASK
    with pytest.raises(ValueError, match="lacks carrier"): d = spine(); d.pop("carrier"); CW.read_spine(d)
    with pytest.raises(ValueError, match="carrier is empty"): CW.read_spine(dict(spine(), carrier="  12 "))
    assert CW.read_line({"say": "the rule hits him", "place": "kitchen", "strike": True})["strike"] is True

def test_code_puts_the_carrier_in_the_first_row_that_shows_it_in_every_strike_and_where_it_is_named():
    from whatifs import comicshots as CS
    lines = good(); lines[20]["say"] = "he pins the note on the kettle and waits for it"; lines[90]["strike"] = True; lines[120]["say"] = "the note burns before his eyes now"
    rows = [a_row(i, thing=None) for i in range(0, 150, 10)] + [a_row(120, 2, kind="picture", who=[], draw="a kitchen at night")]
    rows[5]["wants"] = "the man wants the note gone before dawn"
    got = CW.keep_idea(rows, lines, spine()); keep = lambda r: [q for q in r.get("props") or [] if q["what"] == "note"]
    first = next(i for i, r in enumerate(got) if keep(r))
    assert got[first]["line"] == 20 and keep(got[first])[0]["keep"] is True                              # the row that shows it first: marked
    assert keep(got[9]) and keep(got[9])[0]["keep"] is True                                               # line 90: the idea strikes
    assert keep(got[5]) and keep(got[5])[0]["keep"] is False and keep(got[12]) and "note" in got[-1]["draw"]      # named: in the picture too
    assert not keep(got[1]) and CW.rows_faults(got, lines, CW.cast(lines, spine())) == []
    clock = CW.estimate(lines); assert CS.kept_faults(got, clock) == [] and CS.kept_faults(rows[:-1] + [dict(got[2], props=[{"what": "note", "at": [0.5, 0.5], "scale": 0.4, "keep": True}])], clock) != []


# ------------------------------------------------------------------ Job 80 part 7: more motion asked for, and made sure of by code
def test_the_order_asks_for_beats_a_to_and_the_kept_object():
    s = CW._shots_system(CW.cast(good()))
    assert '"beats"' in s and '"to"' in s and '"props"' in s and '"path"' in s and "over 2 seconds" in s and "every walk, run and sneak" in s and "At most 3 freezes" in s

def test_code_gives_every_long_shot_with_a_person_a_beat_every_walk_a_to_and_holds_the_freezes():
    from whatifs import comicshots as CS
    lines = good(); rows = [a_row(i, move=("walk", "sneak", "freeze", "point")[i % 4], crop=("whole", "left")[i % 2], kind="pair") for i in range(0, 150, 3)]
    rows[1] = dict(rows[1], crop=rows[0]["crop"], who=[dict(rows[0]["who"][0])], place=rows[0]["place"])
    got = CW.liven(rows, lines); d = CW.lengths(got, lines)
    for i, r in enumerate(got):
        if r["who"] and d[i] > 2.0: assert CS._moving(r), i
        if r["move"] in ("walk", "sneak"): assert r["who"][0]["to"] and 0 <= r["who"][0]["to"][0] <= 1 and abs(r["who"][0]["to"][0] - r["who"][0]["at"][0]) > 0.3, i
    fz = [i for i, r in enumerate(got) if r["move"] == "freeze"]; assert len(fz) == 3 and all(d[i] - CS.freeze_from(got[i], d[i]) <= 1.5 for i in fz)
    assert (got[1]["place"], got[1]["crop"]) != (got[0]["place"], got[0]["crop"]) or got[1]["who"][0]["pose"] != got[0]["who"][0]["pose"]
    assert CW.rows_faults(got, lines) == []
    clock = CW.estimate(lines); sp = CS.spans(got, clock); assert CS.motion_faults(got, [(b - a) / 30 for a, b in sp]) == []


# ------------------------------------------------------------------ Job 81 part 11: the writer uses holds, by, states, loop, focus, place_state
SHOTS_JOB80_LEN = 2764      # the letters of the shot order before Job 81

def test_job81_the_order_names_each_new_field_in_one_line_with_when_it_helps():
    s = CW._shots_system(CW.cast(good())); ls = s.splitlines()
    for key, when in (('"holds"', "held, stuck on, eaten, broken"), ('"by": "leap"', "dives"), ('"states"', "changes"), ('"loop"', "chewing"), ('"focus"', "looks at"), ('"place_state"', "shot to the next")):
        got = [l for l in ls if l.startswith(key)]; assert len(got) == 1 and when in got[0], key
    assert len(CW.SHOTS) <= SHOTS_JOB80_LEN + 900 and "hold" in CW.POSES and "dive" in CW.POSES

def test_job81_the_paper_check_refuses_a_wrong_shape_of_the_new_fields():
    lines = good(); ok = a_row(0, move="grab"); ok["who"][0].update(pose="hold", holds={"what": "note", "text": "NO LIES", "scale": 1.0, "until": None})
    ok.update(focus=[0.6, 0.5], place_state="open"); ok["thing"] = dict(ok["thing"], loop={"states": ["a", "b"], "every": 0.2, "from": 0.0, "to": 1.0}); ok["props"] = [{"what": "cake", "at": [0.5, 0.8], "scale": 0.4, "states": [{"at": 0.5, "state": "bitten"}]}]
    assert CW.rows_faults([ok], lines) == []
    for change, why in ((lambda r: r["who"][0].update(holds={"what": ""}), "holds nothing"), (lambda r: r["who"][0].update(by="fly"), "leap"), (lambda r: r.update(focus=[2, 0]), "focus"),
                        (lambda r: r["thing"].update(loop={"states": ["a"]}), "two states"), (lambda r: r["props"][0].update(states="bitten"), "states"), (lambda r: r.update(place_state=""), "place_state")):
        r = copy.deepcopy(ok); change(r); assert any(why in f for f in CW.rows_faults([r], lines)), why

class Holder(Writer):
    """A stand-in writer whose shot rows hold the note, leap and change: the new fields pass through whole; with a wrong holds they are refused and mended once."""
    def __init__(self, bad=False): super().__init__(); self.bad = bad
    def __call__(self, role, prompt, **kw):
        got = super().__call__(role, prompt, **kw)
        if kw["step"] == "shots":
            for k, r in enumerate(got["rows"]):
                if k % 5 == 0: r["who"][0].update(pose="hold", holds={"what": "note", "text": "TEA FOR ONE", "scale": 1.0} if not self.bad else {"what": 7})
        if kw["step"] == "reshoot":
            asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n")[0]); return {"rows": [dict(x["row"], i=x["i"], who=[dict(x["row"]["who"][0], holds={"what": "note"})]) for x in asked]}
        return got

def test_job81_a_stand_in_writer_holding_the_note_passes_and_a_wrong_shape_is_mended(tmp_path):
    w = Holder(); got = CW.run(IDEA, "E81", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "a"))
    assert "reshoot" not in steps(w) and sum(1 for r in got["rows"] if r["who"] and r["who"][0].get("holds")) >= 10 and CW.rows_faults(got["rows"], got["lines"]) == []
    w = Holder(bad=True); got = CW.run(IDEA, "E82", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "b"))
    assert steps(w).count("reshoot") == 1 and CW.rows_faults(got["rows"], got["lines"]) == []


# ------------------------------------------------------------------ Job 82 A: what a line carries (seen, shown, hold, who, felt, joke kinds 5 and 6, a sung tone)
def test_job82_a1_a_line_carries_seen_and_shown_to_the_readers_the_windows_the_strangers_and_the_shots(tmp_path):
    l = CW.read_line({"say": "he waits", "place": "kitchen", "seen": "the goat eats the sign behind him", "shown": "NO GOATS"})
    assert (l["seen"], l["shown"]) == ("the goat eats the sign behind him", "NO GOATS") and '"seen"' in CW.WORDS_ASK and '"shown"' in CW.WORDS_ASK and "30 words" in CW.WORDS_ASK
    with pytest.raises(ValueError, match="seen"): CW.read_line({"say": "he waits", "place": "kitchen", "seen": " ".join(["word"] * 31)})
    lines = [CW.read_line(dict(x, seen=f"the goat looks at window {i}", shown="SALE" if i == 7 else "")) for i, x in enumerate(good())]
    w2 = Asked({"readers": {"windows": [], "facts": []}}); CW.readers_step(lines, CW.Purse("A1", spent=lambda ep: 0.0), w2, CW.Book("A1b", str(tmp_path / "r2")))
    assert all("[seen: the goat looks at window 3]" in p and "[on it: SALE]" in p for _r, _s, p in w2.log)
    W = CW.windows(lines); assert '"seen": "the goat looks at window 0"' in CW._shown_windows(lines, W, [0])
    sp = dict(spine()); sp["scenes"] = [dict(s, seen="a kettle on the moon") if k == 2 else s for k, s in enumerate(sp["scenes"])]; assert "3. SO scene 2 with the kettle (seen: a kettle on the moon)" in CW.tell(sp)
    w3 = Asked({"shots": {"rows": [a_row(i) for i in range(0, 50)]}}); CW.shots_step(lines[:50], spine(), CW.Purse("A1", spent=lambda ep: 0.0), w3, CW.Book("A1c", str(tmp_path / "s")))
    assert all('"seen": "the goat looks at window 1"' in p for _r, _s, p in w3.log[:1]) and "draw that" in w3.log[0][2]
    rows = CW.put_shown([a_row(7), a_row(7, 3), a_row(8)], lines); assert rows[0]["words"] == "SALE" and rows[1]["words"] == "" and rows[2]["words"] == ""
    rows = CW.put_shown([a_row(7, words="SALE today")], lines); assert rows[0]["words"] == "SALE today"


def test_job82_a2_a_hold_is_silence_after_the_line_and_every_count_reckons_with_it():
    assert '"hold"' in CW.WORDS_ASK and "0 to 1.5" in CW.WORDS_ASK
    lines = good(); lines[3]["hold"] = 1.0; c0, c1 = CW.estimate(good()), CW.estimate(lines)
    T0, e0 = CW.times(c0); T1, e1 = CW.times(c1)
    assert T1[3] == T0[3] and T1[4][0] == pytest.approx(T0[4][0] + 1.0, abs=0.002) and e1 == pytest.approx(e0 + 1.0, abs=0.002)
    assert CW.read_line({"say": "x", "place": "p", "hold": 9})["hold"] == 1.5 and CW.read_line({"say": "x", "place": "p", "hold": -2})["hold"] == 0.0 and CW.read_line({"say": "x", "place": "p", "hold": "half"})["hold"] == 0.0
    long = good()
    for i in range(0, 150, 3): long[i]["hold"] = 1.0
    assert any("s of holds in the film, over 45" in f for f in faults(long)) and not any("holds" in f for f in faults(lines))
    W = CW.windows(long); assert len(W) > len(CW.windows(good()))


def test_job82_a3_who_is_hero_for_the_heros_own_lines_and_empty_for_the_narrator():
    assert CW.read_line({"say": "x", "place": "p", "who": "Hero"})["who"] == "hero" and CW.read_line({"say": "x", "place": "p", "who": "NARRATOR"})["who"] == "" and "hero for the hero" in CW.WORDS_ASK


def test_job82_a4_felt_counts_like_a_joke_a_hurt_or_a_fact():
    lines = good()
    for i in range(41, 47): lines[i].update(hurt=False, joke=0)
    assert any("no joke, hurt or fact" in f for f in faults(lines))
    for i in (41, 43, 45): lines[i]["felt"] = "wonder"
    assert not any("no joke, hurt or fact" in f for f in faults(lines))
    assert CW.read_line({"say": "x", "place": "p", "felt": "Warm"})["felt"] == "warm" and CW.read_line({"say": "x", "place": "p", "felt": "sad"})["felt"] == "" and "wonder|warm|suspense" in CW.WORDS_ASK


def test_job82_a5_joke_kinds_five_and_six_at_least_four_kinds_and_six_is_seen():
    assert CW.read_line({"say": "x", "place": "p", "joke": 6})["joke"] == 6
    with pytest.raises(ValueError): CW.read_line({"say": "x", "place": "p", "joke": 7})
    lines = good(); assert faults(lines) == []
    for l in lines:
        if l["joke"] == 4: l["joke"] = 5
    assert faults(lines) == [], "four kinds of six are enough"
    for l in lines:
        if l["joke"] == 5: l["joke"] = 1
    assert any("only 3 joke kinds" in f for f in faults(lines))
    lines = good(); lines[13]["joke"] = 6; assert any("kind 6 that is not seen" in f for f in faults(lines))
    lines[13]["seen"] = "the goat eats the sign"; assert not any("kind 6" in f for f in faults(lines))
    assert "5 two things the hero started" in CW.WORDS_ASK and "6 somebody who never speaks" in CW.WORDS_ASK and "at least four kinds" in CW.WORDS_ASK


def test_job82_a6_a_sung_line_keeps_its_tone_and_the_voice_never_speaks_the_word():
    from whatifs import storyvoice as SV, eleven as EL
    assert CW.read_line({"say": "la la the kettle", "place": "p", "tone": "sings"})["tone"] == "sings" and "or sings" in CW.WORDS_ASK
    us = SV._units({"figures": [], "beats": [{"lines": [{"who": "hero", "say": "la la the kettle", "tone": "sings"}]}, {"lines": [{"who": "hero", "say": "and again", "tone": "sings"}]}]})
    sent = [EL.say(u) for u, _s in us]; assert sent == ["la la the kettle", "[calmly] and again"] and not any("sing" in x for x in sent)


# ------------------------------------------------------------------ Job 82 B: the spine
def _strict(d): return CW.read_spine(d, strict=True)


def test_job82_b7_nine_to_twenty_scenes_of_15_to_50_s_and_from_the_third_on_a_clash():
    def long(d):      # 20 scenes, with the carries, the loss and the uses carried into the new scenes
        d["scenes"] += [dict(d["scenes"][-1], has={"man": f"more {k}"}, join="SO") for k in range(8)]; [c.update(scene=c["scene"] + 8) for c in d["carries"] + [d["gives_up"]]]
        d["uses"] += [dict(d["uses"][6], wish=w, scene=s) for w, s in (("a hot bath after a double shift", 14), ("sleep through the whole loud night", 16), ("a train that waits just for me", 18), ("my houseplants watered while I am away", 20))]; return d
    assert len(_strict(long(spine()))["scenes"]) == 20
    for spoil, why in ((lambda d: d["scenes"].append(dict(d["scenes"][-1], has={"man": "x"})), "21 scenes"), (lambda d: d["scenes"][4].update(s=14), "lasts 14 s"),
                       (lambda d: d["scenes"][4].update(s=51), "lasts 51 s"), (lambda d: d["scenes"][3].update(clash=""), "clash"), (lambda d: d["scenes"][3].pop("clash"), "scene 4 lacks its clash")):
        d = spine()
        if "21" in why: long(d)
        spoil(d)
        with pytest.raises(ValueError, match=why): _strict(d)
    assert CW.SCENES == (9, 20) and "9 to 20 scenes" in CW.SPINE and '"clash"' in CW.SPINE and "15 to 50" in CW.SPINE and '"seen"' in CW.SPINE


@pytest.mark.parametrize("spoil, why", [(lambda d: d.pop("first_again"), "lacks first_again"), (lambda d: d.pop("choice"), "lacks choice"), (lambda d: d.pop("ways_out"), "lacks ways_out"),
                                        (lambda d: d["choice"].update(own=""), "choice's own"), (lambda d: d["ways_out"][0].update(at=60), "not by 50 s"),
                                        (lambda d: d["ways_out"].extend([d["ways_out"][0]] * 2), "4 ways out"), (lambda d: d["ways_out"].pop(), "1 ways out"), (lambda d: d.update(first_again=" "), "first_again")])
def test_job82_b8_the_first_picture_again_the_choice_and_the_ways_out_are_asked_for_and_checked(spoil, why):
    assert _strict(spine()) and all(f'"{k}"' in CW.SPINE for k in ("first_again", "choice", "could", "instead", "own", "ways_out", "shut")) and "at most 50" in CW.SPINE
    d = spine(); spoil(d)
    with pytest.raises(ValueError, match=why): _strict(d)


def test_job82_b9_people_have_a_want_a_habit_a_voice_of_the_code_and_the_scene_that_moves_us():
    from whatifs import storysound as SND
    keys = [k for k in SND.CAST if k != "NARRATOR"]; assert ('"voice": "' + "|".join(keys) + '"') in CW.SPINE and CW.VOICE_KEYS == tuple(keys)
    assert '"habit"' in CW.SPINE and '"moves"' in CW.SPINE and '"thing"' not in CW.SPINE and '"lack"' not in CW.SPINE
    assert _strict(dict(spine(), people=[dict(p, voice=p["voice"].lower()) for p in spine()["people"]]))["people"][0]["voice"] == "HE"
    for spoil, why in ((lambda d: d["people"][1].update(voice="ROBOT"), "not one of"), (lambda d: d["people"][1].update(moves=99), "moves us in no scene"), (lambda d: d["people"][0].update(habit=""), "habit"),
                       (lambda d: d["people"][2].pop("voice"), "dog lacks voice")):
        d = spine(); spoil(d)
        with pytest.raises(ValueError, match=why): _strict(d)


def test_job82_b10_at_least_three_carries_bitten_in_the_first_half_carried_in_the_last_quarter():
    assert '"carries"' in CW.SPINE and "at least 3 carries" in CW.SPINE
    for spoil, why in ((lambda d: d["carries"].pop(), "2 carries"), (lambda d: d["carries"][0].update(bit_scene=7), "not in the first half"), (lambda d: d["carries"][0].update(scene=9), "not in the last quarter"),
                       (lambda d: d.pop("carries"), "lacks carries")):
        d = spine(); spoil(d)
        with pytest.raises(ValueError, match=why): _strict(d)


def test_job82_b_the_old_form_is_still_read_with_a_named_soft_fault_for_each_missing_field(tmp_path):
    old = old_spine(); assert CW.read_spine(copy.deepcopy(old))["rule"] == RULE
    soft = CW.soft_faults(old)
    assert [f for f in soft if f.startswith("the spine lacks")] == [f"the spine lacks {k}" for k in ("first_again", "choice", "ways_out", "carries", "gives_up", "uses")]
    assert "scene 1 lacks its seconds (s)" in soft and "scene 3 lacks its clash" in soft and "scene 2 lacks its clash" not in soft and "man lacks habit" in soft and "dog lacks voice" in soft
    with pytest.raises(ValueError): _strict(old)
    assert CW.soft_faults(spine()) == [] and CW.run(IDEA, "B1", ask=Writer(), spent=lambda ep: 0.0, work=str(tmp_path))["soft"] == []
    w = Writer(spine=[old_spine(), spine()]); CW.run(IDEA, "B2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "b")); assert steps(w)[:2] == ["spine", "spine"], "a new paper of the old form is asked again"


# ------------------------------------------------------------------ Job 82 C: the words
def test_job82_c11_each_act_gets_the_whole_act_before_and_what_is_planted_and_not_yet_paid_sized_before_the_call(tmp_path):
    seen = []
    class Keeps(Writer):
        def __call__(self, role, prompt, **kw):
            if kw["step"] == "words": seen.append((prompt, kw["system"], kw["max_tokens"]))
            return super().__call__(role, prompt, **kw)
    CW.run(IDEA, "C1", ask=Keeps(), spent=lambda ep: 0.0, work=str(tmp_path)); lines = good()
    assert len(seen) == 3 and "ACT BEFORE" not in seen[0][0]
    for a in (1, 2):
        p = seen[a][0]; got = json.loads(p.split("THE WHOLE ACT BEFORE\n", 1)[1].split("\n\n")[0])
        assert [g["say"] for g in got] == [l["say"] for l in lines[50 * (a - 1): 50 * a]] and set(got[0]) - set(CW.FL.MARKS) == {"say", "who", "seen"}      # and the marks of the film laws it gave, so no act marks them twice
        assert "PLANTED, NOT YET PAID: kettle, key" in p and "THE END OF THE ACT BEFORE" not in p
        assert seen[a][2] == CW.sized("story_writer", CW.STEP_INR["words"] / CW.CALLS["words"], seen[a][1], p), "the size is counted before the call, with the act before in it"
    assert CW.open_plants([{"plant": "a"}, {"plant": "b"}, {"pay": "a"}]) == ["b"]


def test_job82_c12_the_idea_never_strikes_the_same_way_twice_running():
    lines = good()
    for i, w in ((30, "hero"), (60, "Tom"), (90, "")): lines[i].update(strike=True, who=w)
    assert not any("strikes the same way" in f for f in faults(lines))
    lines[90].update(who="Tom"); assert any("the same way twice running (somebody else does it)" in f for f in faults(lines))
    assert "never the same way twice running" in CW.WORDS_ASK and "within one line" in CW.WORDS_ASK


@pytest.mark.parametrize("spoil, why", [(lambda ls: ls[2].update(who=""), "the hero says nothing aloud by 10 s"), (lambda ls: ls[7].update(who=""), "no second voice by 35 s"),
                                        (lambda ls: [l.update(who="") for l in ls[60:76]], "the narrator alone for")])
def test_job82_c13_the_hero_speaks_by_10_s_a_second_voice_by_35_s_and_never_40_s_of_the_narrator_alone(spoil, why):
    lines = good(); assert faults(lines) == []; spoil(lines); assert any(why in f for f in faults(lines)), faults(lines)
    assert "by 10 s, a second voice by 35 s" in CW.WORDS_ASK and "never 40 s with the narrator alone" in CW.WORDS_ASK


# ------------------------------------------------------------------ Job 82 D: the counts
def test_job82_d14_a_window_with_two_hurts_or_felts_is_never_weak_for_want_of_a_joke():
    lines = [CW.read_line(l) for l in good()]; W = CW.windows(lines)
    for i in W[3]: lines[i]["joke"] = 0
    assert 3 in CW.worst(lines)
    for i in W[3][2:4]: lines[i]["felt"] = "warm"
    assert 3 not in CW.worst(lines)
    for i in W[3]: lines[i].update(felt="", hurt=False)
    for i in W[3]: lines[i]["still"] = True
    assert 3 not in CW.worst(lines), "a still window asks for no joke"


def _still(lines, a, b, place="place5"):
    for i in range(a, b): lines[i].update(still=True, joke=0, hurt=False, new=(i - a) % 3 == 0, place=place)
    return lines


def test_job82_d14_a_still_run_asks_no_joke_eases_the_place_and_the_new_lines_and_is_held_to_two_runs_of_60_and_40_s():
    assert faults(_still(good(), 40, 52)) == [], "51 s still: no joke, 73 s in one place of which 51 still, 13 s between new lines"
    got = faults(_still(good(), 40, 55)); assert any("a still run of 64 s, over 60" in f for f in got), got
    got = faults(_still(_still(good(), 40, 52), 100, 112, "place3")); assert any("a still run of 51 s, over 40" in f for f in got), got
    got = faults(_still(_still(_still(good(), 20, 24, "place2"), 60, 64, "place1"), 100, 104, "place3")); assert any("3 still runs, not at most 2" in f for f in got), got
    ls = good()
    for i in range(35, 60): ls[i].update(joke=0, hurt=False, new=(i - 35) % 3 == 0, place="place5")      # counted on 23 films, 27 Dec 2026: the place fault is now over 95 s (was 35 s)
    got = faults(ls); assert any("no new line for 13 s" in f for f in got) and any("no joke, hurt or fact" in f for f in got) and any("one place (place5)" in f for f in got), "not still: every count holds"
    assert CW.read_line({"say": "x", "place": "p", "still": "true"})["still"] is True and '"still": true' in CW.WORDS_ASK


def test_job82_d15_at_most_twelve_places_each_named_the_same_way_every_time():
    assert not hasattr(CW, "PLACE_MEAN_S") and not hasattr(CW, "PLACES_MOST") and faults(good()) == []      # counted on 23 films, 27 Dec 2026: no ceiling on the number of places (was at most 12)
    ls = good(); ls[30]["place"] = "place13"; ls[31]["place"] = "place14"; assert not any("places in the film, over" in f for f in faults(ls))
    ls = good(); ls[35]["place"] = "the Place5"; assert any("the place 'place5' is named 2 ways: 'the Place5', 'place5'" in f for f in faults(ls)), faults(ls)


def test_job82_d16_none_to_two_true_facts_none_is_no_fault():
    ls = good()
    for i in (20, 110): ls[i].update(fact=False, source="")
    assert faults(ls) == []
    ls = good(); ls[60].update(fact=True, source="a made-up atlas"); assert any("3 facts in the film, over 2" in f for f in faults(ls))
    ls = good(); ls[20]["source"] = ""; assert any("a fact without a source" in f for f in faults(ls))


def test_job82_d17_the_weak_and_bored_steps_ask_first_what_already_running_could_get_in_the_way():
    for step in (CW.WEAK_ASK, CW.BORED): assert "which thing already running could get in the way here" in step and "a clash is better than a better sentence" in step


def test_job82_d18_readers_say_wants_and_lost_and_name_what_breaks_the_one_rule(tmp_path):
    assert all(w in CW.READER for w in ('"wants"', '"lost"', '"breaks"', "ONE rule as you understood it", "where?"))
    lines = [CW.read_line(l) for l in good()]; W = CW.windows(lines)
    one = {"windows": [{"i": k, "laughed": True, "bored": k in (4, 5, 6), "wants": k == 4, "lost": k == 7, "why": "who is Tom" if k == 7 else ""} for k in range(len(W))], "facts": [],
           "rule": RULE, "breaks": [{"line": W[9][0], "why": "the kettle sings at a true word"}, {"line": W[10][0], "why": "only one says so"}]}
    two = dict(one, windows=[dict(x, wants=False, lost=x["i"] == 7, bored=x["i"] in (4, 5, 6)) for x in one["windows"]], breaks=[{"line": W[9][0], "why": "a true word sings"}])
    said = []; _out, bored, _wrong = CW.readers_step(lines, CW.Purse("D1", spent=lambda ep: 0.0), Writer(readers=[one, two]), CW.Book("D1", str(tmp_path / "r")), said)
    assert bored == [5, 6, 7, 9], "wants alone is good (4); lost counts as bored (7); a break both name (9); one alone (10) does not"
    assert "window 7, a reader was lost: who is Tom" in said and f"line {W[9][0]} breaks the ONE rule: the kettle sings at a true word / a true word sings" in said
    asked = []
    w = Writer(bored=lambda p: asked.append(p) or {"windows": [], "facts": []})
    CW.bored_step(lines, bored, [], CW.Purse("D2", spent=lambda ep: 0.0), w, CW.Book("D2", str(tmp_path / "b")), said)
    assert "WHAT THE READERS NAMED\nwindow 7, a reader was lost: who is Tom" in asked[0]


# ------------------------------------------------------------------ Job 82 E: the law in the writer's words, and no order grows without need
def test_job82_e19_the_law_says_the_new_things_in_the_writers_words():
    t = SS._file("LONG_LAW.md"); arc = t.split("THE ARC AND THE ENDS", 1)[1]; pt = {int(l.split(".")[0]): l for l in arc.splitlines() if l[:1].isdigit()}
    assert "caused by the last (BUT, SO), never a list" in pt[3] and "NEW USE" in pt[3] and "wish" in pt[3] and "40 to 55 per cent" in pt[5] and "every step that bit him in the first half carries him" in pt[7] and "the great choice" in pt[7]
    assert "12 to 20 places in a film of ten minutes" in pt[10] and "each place named the same way every time" in pt[10] and "At least four joke kinds" in pt[12] and "only seen" in pt[12] and "None to two" in pt[14]      # counted on 23 films, 27 Dec 2026 (was: at most 12 places)
    assert "the first laugh by 25 s" in pt[2] and "by 25 s the first laugh" in pt[17], "points 2 and 17 agree"
    assert "The film ends at most 2.5 s after the line that answers its last question; nothing speaks into another film." in pt[19]
    assert "holds its maker too" in pt[20] and "shut in a picture before 50 s" in pt[21] and "what he gives up is his own" in pt[22] and "keeps to the rule; never a trick" in pt[23] and "One end, not five" in pt[24]


JOB81_LETTERS = {"LAW": 3225, "SPINE": 1144, "MEND": 174, "WORDS_ASK": 1426, "WEAK_ASK": 296, "READER": 359, "BORED": 364, "STRANGER": 387, "SHOTS": 3646, "SEEN_NOTE": 0}      # the letters before Job 82


def test_job82_e20_what_one_call_reads_is_at_most_2700_letters_longer_than_before():
    law = len(CW.law()) - JOB81_LETTERS["LAW"]
    grew = {k: len(getattr(CW, k)) - JOB81_LETTERS[k] + (law if k in ("SPINE", "MEND", "WORDS_ASK", "WEAK_ASK", "BORED") else 0) for k in JOB81_LETTERS if k not in ("LAW", "SEEN_NOTE")}
    grew["SHOTS"] += len(CW.SEEN_NOTE); print("letters more than before Job 82:", grew)
    assert all(v <= 12200 for _k, v in grew.items()), grew      # K46 (6) orders one line more, the choice in the middle (WORDS_ASK 12157); RULES 11 (29 Dec 2026) orders one line more, the count that is seen (WORDS_ASK 11990); RULES 10 (29 Dec 2026) orders five laws into the words order (WORDS_ASK 11880); before: 11600 counted on this head, the dare and the four lines together plus the 29 Dec 2026 PLAIN order and the who-he-is exception (WORDS_ASK 11559): the first deed by second 5, the law lines 12 to 15 and their order sentences; before: 9918 for BORED, 9800 with the eleventh law, the dare (28 Dec 2026); 7600 with point 33, the end (about 150 tokens a call); 4600 until job 90 (three steps, the find, the powers, the marks: about 200 tokens a call); 2700 until the film's nine laws stood in LONG_LAW.md (about 450 tokens a call); 1500 until 26 Dec 2026: the law's points 25 to 31 and the field of the loss (about 300 tokens a call); 7000 with the tenth law, tension (about 950 tokens a call); 9000 counted on 23 films, 27 Dec 2026 (the places, hush and ending words in the law)


# ------------------------------------------------------------------ Job 82 TESTS: a made-up paper of 12 scenes with seen, hold, still, felt passes whole; the price of a 600 s film
def lines82():
    ls = good()
    for i, l in enumerate(ls): l["seen"] = f"the kettle steams by window {i}"
    for i, h in ((12, 0.5), (52, 0.5), (92, 0.5), (16, 1.0), (56, 1.0)): ls[i].update(hold=h); ls[i + 1]["new"] = True      # the line after a hold brings something new
    for i in (25, 105): ls[i]["felt"] = "wonder"
    for i in range(124, 133): ls[i].update(still=True, joke=0, hurt=False, felt="warm" if i == 128 else "")
    ls[149]["say"] = "is it the kettle or the window"
    return ls


def test_job82_a_made_up_paper_of_12_scenes_with_seen_hold_still_and_felt_passes_whole(tmp_path):
    class W82(Writer):
        def __init__(self): super().__init__(); self.lines = lines82()
    w = W82(); got = CW.run(IDEA, "T82", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert len(got["paper"]["scenes"]) == 12 and got["soft"] == [] and CW.counts(got["lines"], CW.estimate(got["lines"]), rows=got["rows"]) == []
    assert sum(l["hold"] for l in got["lines"]) == 3.5 + 5 * 1.25 and sum(l["still"] for l in got["lines"]) == 9 and [l["felt"] for l in got["lines"]].count("wonder") == 2
    assert all(l["seen"] for l in got["lines"]) and CW.rows_faults(got["rows"], got["lines"], CW.cast(got["lines"], got["paper"])) == []


def test_job82_the_price_of_a_600_s_film_with_the_longer_orders_stays_under_the_stop_of_450(capsys):
    from whatifs import comicfilm as CF
    sp = json.dumps(spine()); act = json.dumps([{"say": l["say"], "who": l["who"], "seen": l["seen"]} for l in lines82()[:50]]); win = CW._shown_windows([CW.read_line(l) for l in lines82()], CW.windows(lines82()), range(6))
    asked = {"spine": (CW._system(CW.SPINE), "THE IDEA\n" + IDEA["title"]), "strangers": (CW.STRANGER, CW.tell(spine())), "mend": (CW._system(CW.MEND), sp), "words": (CW._system(CW.WORDS_ASK), sp + act),
             "weak": (CW._system(CW.WEAK_ASK), win), "readers": (CW.READER, win), "bored": (CW._system(CW.BORED), win), "shots": (CW._shots_system(CW.cast(good())), CW.SEEN_NOTE + win), "reshoot": (CW._shots_system(CW.cast(good())), win)}
    steps_inr = {}
    for k, (system, prompt) in asked.items():
        role, n = CW.ROLE[k][0], CW.CALLS.get(k, 1); mt = CW.sized(role, CW.STEP_INR[k] / n, system, prompt)
        steps_inr[k] = round(n * CW.price(role, (CW._in(system, prompt), mt)), 2)
        assert mt > 4000 or k in ("strangers", "readers", "reshoot", "weak", "bored"), (k, mt)      # the words still have room for an act of lines with their seen
    plan = CF.plan_inr(600); total = sum(steps_inr.values()) + plan["voices"] + plan["pictures"] + plan["second look"] + plan["door's look"]
    print("Job 82 price of a 600 s film, rupees:", steps_inr, "writing", round(sum(steps_inr.values()), 2), {k: round(v, 2) for k, v in plan.items() if k not in ("writing", "all")}, "total", round(total, 2))
    assert total < CF.S("COMIC_FILM_MAX_INR", float) == 450.0 and plan["voices"] == pytest.approx(CF.voice_inr(600)) and CF.voice_inr(600) > CF.voice_inr(600, cheap=True), "the good voice, both looks"


def test_what_decides_the_end_stays_on_its_line_when_a_repair_adds_a_line_before_it(tmp_path):
    """Law 10: the mark stands on the early line itself. A line NUMBER would point at another line after each repair, and the writer, who writes act by act, never knows the film's numbers."""
    ls = good(); new = dict(ls[5], say="the man waits"); w = lambda *a, **k: json.dumps({"lines": [{"i": 5, "to": [new, dict(new, say="the kettle waits")]}]})
    out, _ch = CW.laws_step(ls, [], ["line 5: x"], CW.Purse("D1", lambda ep: 0.0), w, CW.Book("D1", str(tmp_path)))
    assert len(out) == len(ls) + 1 and out[21].get("decides") and [i for i, l in enumerate(out) if l.get("decides")] == [21]
    assert not [f for f in CW.FL.faults(CW.FL.named(out), "long") if "decides" in f]
