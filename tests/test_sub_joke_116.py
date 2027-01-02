"""Job 116 B: the ask is a joke of the story's own rule and it pays off at the end; a film made from a viewer's comment names who asked; somebody of an earlier film comes back. Offline, made-up stories only."""
import pytest
from whatifs import comicwrite as CW

JOKE = "Subscribe. I already drew you doing it."
ASK = "Subscribe. Draw it yourself."


def test_the_writer_is_asked_for_two_lines_the_joke_and_its_answer():
    t = CW.SUB_ASK
    assert '"sub_joke"' in t and '"sub_ask"' in t and "12 and 40 per cent" in t and "impossible rule" in t and "hero" in t and "answers" in t
    assert "never please, like or share" in t


@pytest.mark.parametrize("joke", ["Please subscribe, the pencil is waiting", "Like and subscribe for the pencil", "Subscribe", "", None, {"a": 1}, ASK])
def test_both_lines_go_through_the_same_bans_and_a_bad_joke_is_simply_not_written(joke):
    assert CW.sub_lines({"sub_joke": joke, "sub_ask": ASK}) == ("", ASK)


def test_a_good_pair_stands_and_either_one_may_be_missing():
    assert CW.sub_lines({"sub_joke": f" {JOKE} ", "sub_ask": ASK}) == (JOKE, ASK)
    assert CW.sub_lines({"sub_joke": JOKE}) == (JOKE, "") and CW.sub_lines({}) == ("", "") and CW.sub_lines(None) == ("", "")


def test_a_mend_that_forgets_the_two_lines_keeps_the_spines_and_asks_nothing_again(monkeypatch):
    calls = []
    monkeypatch.setattr(CW, "ask_read", lambda *a, **k: calls.append(a) or {"title": "t", "scenes": []})
    book = type("B", (), {"get": lambda self, key, purse, fn: fn()})()
    out = CW.mend_step({"title": "t", "scenes": [], "sub_joke": JOKE, "sub_ask": ASK}, ["a note"], None, None, book)
    assert out["sub_joke"] == JOKE and out["sub_ask"] == ASK and len(calls) == 1


from whatifs import paintfilm as PF


def long_film(marks=None, n=10, secs=10, plan_letters=None):
    """A made-up film of n lines of secs seconds each, one shot a line; marks = {line: {mark: value}}."""
    lines = [{"say": f"line {i} of the pencil", "who": "hero", **(marks or {}).get(i, {})} for i in range(n)]
    plans = [{"layers": [], "secs": secs, **({"letters": plan_letters[i]} if plan_letters and i in plan_letters else {})} for i in range(n)]
    return {"paper": {"sub_joke": JOKE, "sub_ask": ASK}, "lines": lines, "painted": {"plans": plans, "shots": [{"t0": i * secs, "t1": (i + 1) * secs} for i in range(n)]}}


def jokes(got):
    fps = got[0]["fps"]
    return [(g["shot_from"] / fps + (g["plan"].get("span") or [0])[0] + q["t0"], g["shot_from"] / fps + (g["plan"].get("span") or [0])[0] + q["t1"], q) for g in got for q in g["plan"].get("letters") or [] if q["text"] == JOKE and q.get("ink") == [244, 244, 244]]


def test_the_joke_stands_large_for_a_moment_on_the_first_joke_line_between_12_and_40_per_cent(setting):
    got = PF.segments(long_film({0: {"joke": 2}, 2: {"joke": 3}, 3: {"pay": "pencil"}}))
    (a, b, q), = jokes(got)
    assert a == pytest.approx(30 - PF.SUB_JOKE_S, abs=0.05) and b == pytest.approx(30, abs=0.05) and 20 <= a and b <= 40
    ask = next(x for g in got for x in g["plan"].get("letters") or [] if x["text"] == ASK and x.get("ink") == [244, 244, 244])
    tall = lambda x: x["quad"][3][1] - x["quad"][0][1]; wide = lambda x: x["quad"][1][0] - x["quad"][0][0]
    assert 1.7 <= tall(q) / tall(ask) <= 2.3 and 1.7 <= wide(q) / wide(ask) <= 2.3
    assert sum(g["frames"] for g in got) == sum(g["frames"] for g in PF.segments(long_film()))      # it costs the film no second


@pytest.mark.parametrize("marks", [{0: {"joke": 2}, 5: {"joke": 2}}, {2: {"joke": 2, "climax": True}}, {2: {"joke": 2, "moment": {"word": ""}}}, {2: {"joke": 2, "big": True}}, {2: {"pay": "pencil", "calm": True}}, {2: {"joke": 1, "say": ""}}, {}])
def test_never_before_second_20_nor_after_40_per_cent_nor_over_a_climax_a_big_moment_or_a_silence(marks, setting):
    got = PF.segments(long_film(marks)); assert jokes(got) == []
    assert any(x["text"] == ASK for g in got for x in g["plan"].get("letters") or [])      # the last ask stands as before


def test_a_blocked_first_joke_gives_the_next_one_in_the_window_and_other_letters_block_too(setting):
    (a, _b, _q), = jokes(PF.segments(long_film({2: {"joke": 2, "climax": True}, 3: {"paid_from": "pencil"}})))
    assert a == pytest.approx(40 - PF.SUB_JOKE_S, abs=0.05)
    note = {"text": "A NOTE", "quad": [[.1, .1], [.5, .1], [.5, .2], [.1, .2]], "t0": 0, "t1": 1e9}
    assert jokes(PF.segments(long_film({2: {"more": "the rest"}}, plan_letters={2: [note]}))) == []


def test_the_cells_switch_it_off_and_a_missing_joke_is_simply_not_written(setting):
    setting("SUB_JOKE_ON", "FALSE"); got = PF.segments(long_film({2: {"joke": 2}})); assert jokes(got) == [] and any(x["text"] == ASK for g in got for x in g["plan"].get("letters") or [])
    setting("SUB_JOKE_ON", "TRUE"); s = long_film({2: {"joke": 2}}); s["paper"]["sub_joke"] = "Please like and subscribe"; assert jokes(PF.segments(s)) == []
    setting("SMALL_WRITING_ON", "FALSE"); assert not any(g["plan"].get("letters") for g in PF.segments(long_film({2: {"joke": 2}})))


from whatifs import comicidea as CI


@pytest.mark.parametrize("by, name", [("@pencil_fan", "PENCIL_FAN"), ("doodle.42", "DOODLE.42"), ("a-b_c.d", "A-B_C.D"), ("Some Person", ""), ("@" + "x" * 25, ""), ("x" + "@y.com", ""), ("www.site", ""),
                                      ("tel5550123456", ""), ("caf\u00e9", ""), ("", ""), (None, ""), ("@", "")])
def test_only_a_clean_public_handle_is_named_else_a_viewer(by, name):
    assert CI.viewer_name(by) == name
    assert CI.idea_line(by) == (f"THIS ONE WAS {name}'S IDEA.\nWhat is yours?" if name else "THIS ONE WAS A VIEWER'S IDEA.\nWhat is yours?")
    assert CI.idea_line(None, False) == ""


def test_the_name_goes_from_the_wish_to_the_idea_row_and_the_paper_row_never_from_the_model():
    from tests.test_provenwish_28dec import asker, idea
    wishes = [{"wish": "what if the kettle hummed back", "from_comment": {"said": "what if the kettle hummed back", "by": "@pencil_fan"}, "state": "waiting"}, "to be heard by everyone"]
    ask = asker({"ideas": [idea("What If You Hummed To Every Kettle For Years", "to notice the kettle", **{"from": 1, "asked_by": "MODEL"}), idea("What If You Waved At Every Bus For Years", "to notice the bus", **{"from": 2, "asked_by": "MODEL"})]})
    stand, out = CI.make(wishes, ask)
    by = {i["title"]: i for i in stand}
    assert by["What If You Hummed To Every Kettle For Years"]["asked_by"] == "PENCIL_FAN" and "asked_by" not in by["What If You Waved At Every Bus For Years"], out
    CI.file_ideas(stand)
    rows = {r["title"]: __import__("json").loads(r["json"]) for r in __import__("whatifs.core", fromlist=["x"]).store().rows("Stories") if r.get("kind") == CI.IDEA}
    assert rows["What If You Hummed To Every Kettle For Years"]["asked_by"] == "PENCIL_FAN"
    from whatifs import comicfilm as CF
    import datetime as dt
    now = dt.datetime(2027, 1, 1, 9, tzinfo=dt.timezone.utc)
    d = rows["What If You Hummed To Every Kettle For Years"]; p = CF._paper([({"id": "CI1"}, d)], now)
    assert p["plan"]["asked_by"] == "PENCIL_FAN" and "asked_by" not in CF._paper([({"id": "CI2"}, rows["What If You Waved At Every Bus For Years"])], now)["plan"]


def test_the_end_card_and_the_description_say_whose_idea_it_was(setting):
    s = long_film(); s["plan"] = {"asked_by": "PENCIL_FAN"}; got = PF.segments(s); fps = got[0]["fps"]
    card = [(g["shot_from"] / fps + (g["plan"].get("span") or [0])[0] + q["t0"], g["shot_from"] / fps + (g["plan"].get("span") or [0])[0] + q["t1"]) for g in got for q in g["plan"].get("letters") or [] if q["text"] == "THIS ONE WAS PENCIL_FAN'S IDEA.\nWhat is yours?" and q.get("ink") == [244, 244, 244]]
    assert card and card[0][1] - card[0][0] == pytest.approx(PF.IDEA_CARD_S, abs=0.05) and PF.IDEA_CARD_S == 2.5 and card[0][1] <= 100 + 1e-6
    s["plan"] = {"asked_by": ""}; assert any(q["text"].startswith("THIS ONE WAS A VIEWER'S IDEA.") for g in PF.segments(s) for q in g["plan"].get("letters") or [])
    s.pop("plan"); assert not any("IDEA." in q["text"] for g in PF.segments(s) for q in g["plan"].get("letters") or [])
    from whatifs import comicfilm as CF
    words = {"description": "A story.\n\ntags", "tags": []}; rec = {"id": "CFX", "title": "T", "chapters": [(0, "begin")]}
    assert "THIS ONE WAS PENCIL_FAN'S IDEA. What is yours?" in CF.describe(dict(rec, asked_by="PENCIL_FAN"), "", words)
    assert "IDEA." not in CF.describe(rec, "", words)
    setting("WHO_ASKED_ON", "FALSE"); assert "IDEA." not in CF.describe(dict(rec, asked_by="PENCIL_FAN"), "", words)
    s["plan"] = {"asked_by": "PENCIL_FAN"}; assert not any("IDEA." in q["text"] for g in PF.segments(s) for q in g["plan"].get("letters") or [])


from whatifs import filmlaws as FL

FIND = {"what": "key", "where_line": 2, "first_comment": "Did you find the key?"}
WHO = "the small grey cat of the kite film, still chasing the paper kite"


@pytest.mark.parametrize("who, word", [(WHO, "cat"), ("robot: a tiny robot waving goodbye from a rooftop", "robot"), ("a tiny robot, still waving goodbye", "robot")])
def test_the_one_hidden_thing_becomes_the_figure_that_comes_back_and_the_first_comment_asks_where(who, word):
    lines = [{"say": "the door is shut"}, {"say": "he knocks"}, {"say": "it opens"}]
    got = FL.came_back(FIND, lines, who)
    assert got["what"] == word and got["where_line"] == 2 and got["figure"] == who.split(": ", 1)[-1] and got["first_comment"] == FL.CAME_BACK_ASK and "Where" in FL.CAME_BACK_ASK
    assert not FL._hidden_thing(type("F", (), {"p": {"find": [got]}, "i": staticmethod(lambda x: x), "T": [(0, 1), (1, 2), (2, 3)], "end": 30, "kind": "long", "lines": lines, "at": staticmethod(lambda i: f"line {i}")})())      # still ONE thing by L7


@pytest.mark.parametrize("who, lines, find", [("", [{"say": "x"}], FIND), (WHO, [{"say": "the cat sleeps"}], FIND), (WHO, [{"say": "x"}], {}), ("   ", [{"say": "x"}], FIND), (WHO, [{"say": "x"}], {"what": "key"})])
def test_empty_cell_a_spoken_word_or_no_hidden_line_is_exactly_today(who, lines, find):
    assert FL.came_back(find, lines, who) == find


def test_every_second_film_while_the_cell_is_filled(setting, monkeypatch):
    films = []; monkeypatch.setattr(CI, "newest", lambda kind: [({"id": f"CF{i}"}, {}) for i in films] if kind == CI.REC else [])
    setting("COMES_BACK", WHO)
    seen = []
    for n in range(5): seen.append(CW.comes_back_now()); films.append(n)
    assert seen == ["", WHO, "", WHO, ""]
    setting("COMES_BACK", ""); assert CW.comes_back_now() == ""
    import inspect; assert "comes_back_now()" in inspect.getsource(CW.write) and "FL.came_back(" in inspect.getsource(CW.write)


def test_the_painter_paints_the_figure_not_the_word():
    from whatifs import flowplan as FP
    scenes = [{"n": 1, "lines": [1, 2, 3], "place": "a kitchen"}]; sheets = [{"fields": [{"name": FP.field(1)}]}]
    assert FP.hide({"find": dict(FIND, what="cat", figure=WHO)}, scenes, sheets) == 1 and sheets[0]["fields"][0]["hidden"] == WHO
    sheets = [{"fields": [{"name": FP.field(1)}]}]; assert FP.hide({"find": FIND}, scenes, sheets) == 1 and sheets[0]["fields"][0]["hidden"] == "key"


def test_the_first_comment_of_a_film_whose_figure_came_back_asks_where_it_was_seen_whoever_s_turn(monkeypatch, setting):
    from whatifs import ladder as LAD
    dare = {"claim": "The kettle knew all along.", "ask": "Who told the kettle first?", "a": "the cat", "b": "the clock", "for": "it purred", "against": "it ticked"}
    rec = {"title": "t", "hidden": FL.CAME_BACK_ASK, "dare": dare, "ask": "what would you hum?"}
    monkeypatch.setattr(CI, "newest", lambda kind: [({"id": "SC1"}, rec)] if kind == CI.REC else [])
    for turn in LAD.TURNS:
        told = []; assert LAD._long_question({"id": "SC1", "title": "t"}, turn=turn, told=told).endswith(FL.CAME_BACK_ASK) and told == ["hidden"]
    rec["hidden"] = "Did you find the key?"; told = []; LAD._long_question({"id": "SC1", "title": "t"}, turn="wish", told=told); assert told != ["hidden"] or not LAD._deal(rec)
