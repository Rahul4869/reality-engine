"""K80: no two films run the same way (whatifs/samestory.py). Offline, made-up stories only."""
import copy, datetime as dt, json

import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, longcold as LC, samestory as SAME, scenecut as SC, setplan as SPL

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def _on(setting):
    setting("SAME_STORY_ON", "TRUE"); setting("COMIC_DRAWER", "cutout")      # the made-up plots are of the flat drawings, as test_comicwrite's


def story(**kw):
    d = {"title": "What If Your Boots Walked Alone", "against": "the miller who owns the river", "want": "to keep his father's orchard", "place": "a windmill above the orchard",
         "wrong": "the orchard gate is sealed at night", "turn": "he burns his own deed to free the water", "price": "he never owns land again", "end": "the miller waters the trees for him",
         "kind": "DANGER", "opening": "thing"}
    d.update(kw); return d


def own(i):
    """A story that shares no word with another's."""
    w = [chr(97 + i) * 3 + t for t in ("ax", "bo", "cu", "de", "fi", "go", "hu")]
    return {"title": f"Film {i}", "against": f"{w[0]} keeper", "want": f"{w[1]} lantern", "place": f"{w[2]} harbour", "wrong": f"{w[3]} flood", "turn": f"{w[4]} bargain",
            "price": f"{w[5]} memory", "end": f"{w[6]} feast", "kind": ("DANGER", "LOVE", "TIME", "MIND", "RISE")[i % 5], "opening": ("thing", "person", "sound", "chase")[i % 4]}


def test_the_shape_is_read_from_what_the_plot_step_writes():
    got = SAME.shape({"title": "T", "plan": {"opening": "chase", "tell_kind": "love"}, "paper": {"want": "a  quiet tea", "choice": {"instead": "he tells the truth"}, "bill": "his voice",
                      "gives_up": {"what": "the bakery"}, "last": "a warm stove", "run": {"against": "a sister", "place": "a kitchen", "wrong": "the kettle sings", "turn": "he stops lying", "end": "they drink"}}})
    assert [got[k] for k in SAME.FIELDS] == ["a sister", "a quiet tea", "a kitchen", "the kettle sings", "he stops lying", "the bakery", "they drink", "LOVE", "chase"]


def test_an_old_record_without_the_new_field_does_not_break():
    got = SAME.shape({"paper": {"want": "a quiet tea", "choice": {"instead": "he tells the truth"}, "bill": "his voice", "last": "a warm stove", "uses": [{"place": "shop"}, {"place": "park"}, {"place": "shop"}]}})
    assert (got["turn"], got["price"], got["end"], got["place"], got["against"]) == ("he tells the truth", "his voice", "a warm stove", "shop", "")
    for junk in (None, {}, {"paper": None}, {"run": "x", "gives_up": "y", "choice": 3, "uses": "z"}):
        assert set(SAME.FIELDS) <= set(SAME.shape(junk)) and SAME.beside(SAME.shape(junk), [got]) == []


def test_two_films_with_the_same_turn_price_and_ending_in_other_places_are_named():
    a = story(); b = story(title="What If Rain Obeyed You", against="a queen of salt", want="to find her lost choir", place="a ship under ice", wrong="the bells ring backwards", kind="LOVE", opening="sound")
    said = SAME.beside(b, [own(3), a])
    assert len(said) == 1 and "'What If Your Boots Walked Alone'" in said[0] and all(SAME.SAID[k] in said[0] for k in ("turn", "price", "end")) and SAME.SAID["place"] not in said[0]


def test_the_ending_and_two_fields_or_five_in_all_are_alike_and_less_is_not():
    a = story(id="A")
    assert SAME.too_like(dict(own(1), end=a["end"], turn=a["turn"]), a) == []
    assert SAME.too_like(dict(a, end="quite another close", turn="nothing shared here", price="zzz qqq", against="a lone heron", want="sweet plums"), a) == []      # place, wrong, kind, opening: four
    assert len(SAME.too_like(dict(a, end="quite another close", turn="nothing shared here", price="zzz qqq", against="a lone heron"), a)) == 5


def test_twenty_different_ones_pass():
    films = [own(i) for i in range(20)]
    for i, f in enumerate(films): assert SAME.beside(f, films[i + 1:]) == [], f


def test_a_kind_never_three_in_a_row_nor_over_a_third_of_the_last_twelve():
    k = lambda i, kind: dict(own(i), kind=kind)
    assert "third time in a row" in SAME.beside(k(9, "LOVE"), [k(1, "LOVE"), k(2, "LOVE")])[0]
    assert SAME.beside(k(9, "LOVE"), [k(1, "LOVE"), k(2, "TIME"), k(3, "LOVE")]) == []
    last = [k(i, "LOVE" if i % 3 == 0 else f"K{i}") for i in range(11)]      # four of eleven
    assert "more than a third" in SAME.beside(k(12, "LOVE"), last)[0]
    assert SAME.beside(k(12, "LOVE"), last[:9]) == []


def test_a_sister_on_purpose_shares_the_wish_and_never_the_ending_or_the_place():
    a = story(id="A")
    other = dict(own(1), id="B", sister_of="A", want=a["want"], kind=a["kind"])
    assert SAME.too_like(other, a) == []
    assert SAME.too_like(dict(other, place=a["place"]), a) and SAME.too_like(dict(other, end=a["end"]), a)
    assert SAME.too_like(dict(own(1), place=a["place"]), a) == []      # no sister: a place alone is nothing
    part = dict(a, id="C", part_of="A", end="quite another close")
    assert SAME.too_like(part, a) == []


# ------------------------------------------------------------------ the films there are, and the real paths
def put(fid, shape, step="done", ts=NOW, **kw):
    d = dict({"id": fid, "title": shape.get("title"), "step": step, "begun": core.iso(ts), "shape": shape}, **kw)
    SPL._row(CF.PAPER, fid, ts, short_id="made" if step == "done" else "", json=SPL._js(d)); return d


def test_production_goes_on_when_every_waiting_paper_is_alike_and_the_least_alike_goes():
    put("F1", story())
    same_all = {"id": "P1", "title": "one", "shape": story()}
    less = {"id": "P2", "title": "two", "shape": dict(story(), against="a lone heron", want="sweet plums", place="a salt mine", wrong="snow")}
    assert [p["id"] for p in SAME.order_papers([same_all, less])] == ["P2", "P1"]
    assert [p["id"] for p in SAME.order_papers([same_all, {"id": "P3", "title": "new", "shape": own(2)}, less])] == ["P3", "P2", "P1"]
    assert [p["id"] for p in SAME.order_papers([dict(same_all, first=True), less])] == ["P1", "P2"]      # what was put first on purpose stays


def test_twins_never_follow_each_other_while_another_is_ready_also_when_the_desk_gave_them():
    """2 Jan 2027, help desk 5: until today a story that came told kept its place unlooked, so two that run alike could follow each other."""
    for i in ("I1", "I2"): SPL._row(CF.IDEA, i, NOW, json=SPL._js({"id": i, "title": i, "told": "A boy had one night."}))
    wait = [{"id": "P1", "idea": "I1", "title": "one", "shape": story(), "told": "x"}, {"id": "P2", "idea": "I2", "title": "its twin", "shape": story(title="What If Your Shoes Left You"), "told": "x"},
            {"id": "P3", "title": "three", "shape": own(2)}, {"id": "P4", "title": "four", "shape": own(3)}]
    went = []
    for k in range(4):
        p = SAME.order_papers(wait)[0]; wait.remove(p); went.append(p["id"]); put("F" + p["id"], p["shape"], ts=NOW + dt.timedelta(days=k))      # begun: the next is set beside it
    assert went == ["P1", "P3", "P4", "P2"]      # the twin waits behind all others, and none is lost


def test_the_line_of_waiting_papers_goes_through_it(monkeypatch):
    seen = []; monkeypatch.setattr(SAME, "order_papers", lambda ps: seen.append(len(ps)) or list(ps)[::-1])
    assert [p["id"] for p in CF._far_first([{"id": "a"}, {"id": "b"}])] == ["b", "a"] and seen == [2]


def test_the_next_waiting_idea_is_one_that_would_not_run_alike():
    put("F1", story(), ts=NOW); put("F2", dict(own(1), kind="DANGER"), ts=NOW + dt.timedelta(days=1))
    a = ({"id": "I1"}, {"title": "a", "tell_kind": "DANGER"}); b = ({"id": "I2"}, {"title": "b", "tell_kind": "LOVE"}); c = ({"id": "I3"}, {"title": "c", "tell_kind": "DANGER"})
    assert LC.pick_idea([a, b, c], "") == b
    assert LC.pick_idea([a, c], "") == a      # every waiting idea is alike: one goes all the same


def painted(**kw):
    """A plot as the plot step writes it, that runs like story()."""
    from tests.test_comicwrite import spine
    d = spine(); d["run"] = {k: story()[k] for k in ("against", "place", "wrong", "turn", "end")}; d["want"] = story()["want"]; d.update(kw); return d


def test_the_plot_step_is_asked_for_the_field_in_its_own_call_and_an_alike_plot_gets_one_mend(tmp_path):
    from tests.test_comicwrite import IDEA, Writer, steps
    put("F1", story())
    asked = []

    class Spy(Writer):
        def __call__(self, role, prompt, **kw):
            asked.append((kw["step"], kw.get("system") or "", prompt)); return super().__call__(role, prompt, **kw)
    w = Spy(spine=lambda p: painted(), mend=lambda p: painted(run={"against": "a salt queen", "place": "a ship", "wrong": "bells", "turn": "she sings", "end": "the ice breaks"}))
    got = CW.write(IDEA, "E1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w).count("spine") == 1 and steps(w).count("mend") == 1 and '"run"' in next(s for n, s, _p in asked if n == "spine")
    mend = next(p for n, _s, p in asked if n == "mend")
    assert "another place, another turn, another end than in 'What If Your Boots Walked Alone'" in mend and got[0]["run"]["place"] == "a ship"
    before = len(w.log); CW.write(IDEA, "E1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert len(w.log) == before      # a second visit asks and pays nothing


def test_still_alike_after_the_one_mend_it_goes_on_and_a_new_plot_gets_none(tmp_path):
    from tests.test_comicwrite import IDEA, Writer, steps
    put("F1", story())
    w = Writer(spine=lambda p: painted(), mend=lambda p: painted()); got = CW.write(IDEA, "E2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "a"))
    assert got[1] and steps(w).count("mend") == 1
    new = painted(want="a blue kite", run={"against": "a salt queen", "place": "a ship", "wrong": "bells", "turn": "she sings", "end": "the ice breaks"})
    w = Writer(spine=lambda p: new); CW.write(IDEA, "E3", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "b"))
    assert "mend" not in steps(w)


TOLD = "A boy had one night. " * 12


def test_a_told_story_that_runs_alike_is_told_anew_once_and_its_plot_read_again(tmp_path, monkeypatch):
    from tests.test_comicwrite import IDEA, steps
    from whatifs import telling as TL
    from tests.test_comicwrite import Writer
    put("F1", story())
    monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0)
    new = ("A girl sailed away. " * 12).strip()
    plot = painted(run={"against": "a salt queen", "place": "a ship", "wrong": "bells", "turn": "she sings", "end": "the ice breaks"})
    plots = [painted(), plot]
    w = Writer(spine=lambda p: plots.pop(0), telling={"telling": new})
    monkeypatch.setattr(TL, "first", lambda idea, lost, purse, ask, book: TOLD)
    divided = []
    monkeypatch.setattr(TL, "paper", lambda text, spine, purse, ask, book: divided.append(text) or (TL.fit(text, [{"say": s, "who": "", "place": "river", "seen": "water"} for s in ("A girl sailed.",)]), []))
    got = CW.write(dict(IDEA, tell_kind="DANGER"), "E4", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w) == ["spine", "telling", "spine"] and divided == [new] and got[0]["telling"] == new and got[0]["run"]["place"] == "a ship"
    CW.write(dict(IDEA, tell_kind="DANGER"), "E4", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert steps(w) == ["spine", "telling", "spine"] and divided == [new, new]      # the kept words and plot: asked once


def test_without_money_for_a_new_telling_the_first_story_stands(tmp_path, monkeypatch):
    from whatifs import telling as TL
    put("F1", story())

    def no(*a, **k): raise CW.Held("money: no room")
    monkeypatch.setattr(TL, "anew", no)
    book = CW.Book("E5", str(tmp_path)); purse = CW.Purse("E5", spent=lambda ep: 0.0, keep=0, stop=1e9)
    assert SAME.told_anew({"title": "x", "told_now": TOLD}, painted(), TOLD, purse, None, book) == (TOLD, painted())


def test_a_part_two_and_a_story_already_spoken_are_not_told_anew(tmp_path):
    put("F1", story()); purse = CW.Purse("E6", spent=lambda ep: 0.0, keep=0, stop=1e9)
    for n, idea in enumerate(({"title": "x", "goes_on": "F1"}, {"title": "x", "as_is": True})):
        assert SAME.line(idea, painted(), purse, CW.Book("E6", str(tmp_path / str(n)))) == ""


def test_the_film_paper_keeps_how_it_runs_and_the_next_ones_are_set_beside_it():
    p = {"title": "What If", "plan": {"opening": "thing", "tell_kind": "DANGER"}}
    SAME.keep(p, {"paper": painted()})
    assert p["shape"]["place"] == story()["place"] and p["shape"]["kind"] == "DANGER"
    import inspect
    assert "SAME.keep(p, w)" in inspect.getsource(CF)


def test_a_film_made_before_has_its_plot_read_from_its_record_once(monkeypatch):
    SPL._row(CF.PAPER, "OLD", NOW, short_id="made", json=SPL._js({"id": "OLD", "title": "Old", "step": "done", "plan": {}}))
    got = []; monkeypatch.setattr(CF, "paper_of", lambda fid: got.append(fid) or {"paper": {"last": "a warm stove", "bill": "his voice"}})
    for _n in (0, 1): assert SAME.history(drive=True)[0]["end"] == "a warm stove"
    assert got == ["OLD"]


def test_the_proof_and_the_weekly_mail_say_it():
    from whatifs import digests as DG, proof as PR
    put("F1", story(), ts=NOW); put("F2", own(1), ts=NOW + dt.timedelta(days=1)); put("F3", dict(own(2), place=story()["place"]), ts=NOW + dt.timedelta(days=2))
    said = SAME.proof_lines("F3")
    assert any(l.startswith("How this film runs, where it plays:") for l in said) and said[-1].startswith("The nearest earlier film is 'What If Your Boots Walked Alone':")
    assert SAME.week_lines() == ["3 films, 3 kinds of story, nearest pair: 'Film 2' and 'What If Your Boots Walked Alone'"] and SAME.week_lines()[0] in DG.own_lines(NOW)
    import inspect
    assert "SAME.proof_lines(pid)" in inspect.getsource(PR.make)


# ------------------------------------------------------------------ the Shorts of one film
def test_the_shorts_of_one_film_open_on_different_words():
    from tests.test_scenecut_26dec import film
    script, voice = film(places=lambda i: "kitchen" if i < 10 else "garden" if i < 20 else "roof", n=30, ask=None)
    for i in (1, 10, 20): script["lines"][i]["say"] = f"Number {i} opens the piece."
    at = SC.times(voice)
    three = [{"i": i, "j": i + 7, "pre": True, "w": 0, "seconds": round(at[i + 7][1] - at[i][0] + at[0][1] - at[0][0] + SC.WHATIF_PAUSE, 2)} for i in (1, 10, 20)]
    got = SAME.openings(script, voice, three)
    assert [c["pre"] for c in got] == [True, False, False] and len({SAME._opens(script, c) for c in got}) == 3
    assert got[1]["seconds"] == pytest.approx(three[1]["seconds"] - (at[0][1] - at[0][0]) - SC.WHATIF_PAUSE, abs=0.01)
    assert [c["pre"] for c in SAME.openings(script, voice, three[1:], [got[0]])] == [False, False]
    short = [dict(three[0]), dict(three[1], seconds=SC.SHORT_S[0] + 1)]      # too short without the line: made all the same, and last
    assert [c["i"] for c in SAME.openings(script, voice, [short[0], short[1], three[2]])] == [1, 20, 10]


def test_the_road_of_a_second_short_drops_the_what_if_line(monkeypatch, setting, tmp_path):
    from tests import test_scenecut_26dec as T
    drawn = T.road.__wrapped__(monkeypatch, setting, tmp_path)
    T._long(); T._kept(tmp_path, *T.film())
    SC._keep(T.LID, {"made": [{"ep": "SHa", "scene": 9, "kept": {"i": 1, "j": 8, "pre": True, "w": 0}}], "now": None, "no": ""}, NOW)
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=2)), "id": "SHa", "kind": "short", "yt_id": "vidshort111", "views_7d": "2000", "status": "POSTED"}])
    got = SC.run(T.LID, T.NOW)
    assert got["ok"], got
    kept = SC._state(T.LID)["made"][-1]["kept"]
    assert kept["pre"] is False and drawn and drawn[0]["shots"][0]["row"] == kept["i"]


def test_switched_off_nothing_is_compared(setting):
    setting("SAME_STORY_ON", "FALSE"); put("F1", story()); put("F2", story())
    assert SAME.order_ideas([1, 2]) == [1, 2] and SAME.week_lines() == [] and SAME.proof_lines("F1") == [] and SAME.openings({}, {}, [{"i": 1}, {"i": 1}]) == [{"i": 1}, {"i": 1}]


def test_a_story_of_three_months_ago_does_not_come_again_and_a_kind_or_a_place_of_then_may():
    """At 20 to 25 films a month the last 20 were under one month (1 Jan 2027)."""
    me = story(premise="your boots walk alone through the town"); between = [own(i % 26) for i in range(70)]
    told = story(id="OLD", premise="your boots walk alone through the town", place="a lighthouse", wrong="a storm at sea", against="a tax man", want="a quiet house", kind="WONDER", opening="person")
    assert SAME._alike(me, between + [dict(told, id="OLD")]) and not SAME._alike(me, between + [own(i % 26) for i in range(60)] + [dict(told, id="OLD")])      # 120 films, no further
    other = dict(own(3), kind=me["kind"], opening=me["opening"], place=me["place"], premise=me["premise"], id="OTHER")
    assert not SAME._alike(me, between + [other])      # the same promise with another turn and another end: after three months it may
