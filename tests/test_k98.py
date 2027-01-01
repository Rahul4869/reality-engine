"""K98: four painted cover styles by the story's kind, and titles in several forms. Offline, WI_FAKE=1."""
import json, re
import pytest
from whatifs import core
from tests.test_paintedcover_27dec import buy_stub, clock, fake_drawer, good, lines, look_stub, painted_image, script

RED, IVORY, ROSE, LIME, CRIMSON = (255, 59, 48), (255, 247, 232), (255, 77, 109), (217, 255, 63), (200, 30, 30)


# ------------------------------------------------------------------ (a) the measure
@pytest.mark.parametrize("ink,strip,outline", [(RED, None, (10, 10, 10)), (IVORY, None, (10, 10, 10)), (ROSE, None, (10, 10, 10)), (LIME, None, (10, 10, 10)), ((255, 255, 255), CRIMSON, None)])
@pytest.mark.parametrize("size,aspect", [((1280, 720), "16:9"), ((720, 1280), "9:16")])
def test_a_cover_without_yellow_passes(tmp_path, ink, strip, outline, size, aspect):
    from whatifs import clickrules as CK
    f = painted_image(str(tmp_path / "c.png"), size=size, ink=ink, strip=strip, outline=outline)
    faults, facts = CK.painted_measure(f, aspect, "ONE SECOND")
    assert faults == [] and facts["letters_px"] >= 12


def test_a_flat_grey_cover_tiny_words_and_faint_words_do_not_pass(tmp_path):
    from PIL import Image
    from whatifs import clickrules as CK
    grey = str(tmp_path / "grey.png"); Image.new("RGB", (1280, 720), (128, 128, 128)).save(grey)
    assert [c for c, _ in CK.painted_measure(grey, "16:9", "ONE SECOND")[0]] == ["letters"]
    tiny = painted_image(str(tmp_path / "tiny.png"), big=False)      # the big faces and their white eyes are no letters
    assert [c for c, _ in CK.painted_measure(tiny, "16:9", "ONE SECOND")[0]] == ["letters"]
    faint = painted_image(str(tmp_path / "faint.png"), ink=IVORY, outline=None)
    assert [c for c, _ in CK.painted_measure(faint, "16:9", "ONE SECOND")[0]] == ["contrast"]
    wrong = painted_image(str(tmp_path / "wrong.png"), size=(1000, 1000))
    assert "shape" in [c for c, _ in CK.painted_measure(wrong, "16:9", "ONE SECOND")[0]]


def test_the_look_names_words_on_a_face_under_the_clock_unread_and_a_child():
    from whatifs import clickrules as CK
    o = good("a"); fine = {"people": "yes", "clothes": "yes", "sides": "yes", "words": "ONE SECOND", "only_words": "yes", "readable": "yes", "on_face": "no", "corner": "no", "hands": "yes", "feelings": "yes", "child": "no", "mark": "no"}
    import whatifs.clickrules as mod
    real = mod.painted_measure
    mod.painted_measure = lambda *a, **k: ([], {})
    try:
        assert CK.painted_faults("d", "p", o, "F", said=fine) == []
        for key, value in (("readable", "no"), ("on_face", "yes"), ("corner", "yes"), ("child", "yes"), ("feelings", "no"), ("hands", "no"), ("mark", "yes")):
            assert [c for c, _ in CK.painted_faults("d", "p", o, "F", said=dict(fine, **{key: value}))] == [key]
    finally: mod.painted_measure = real
    for key in ("readable", "on_face", "corner", "child", "one strong feeling"): assert key in CK.PAINTED_LOOK_Q


# ------------------------------------------------------------------ (b) ten films
KINDS = ("DANGER", "DANGER", "LOVE", "POWER", "NATURE", "WISH", "RISE", "", "MIND", "MIND")


def test_ten_films_of_mixed_kinds_never_wear_one_style_twice_running(tmp_path, monkeypatch):
    from whatifs import clickrules as CK, models as M, sellers as SL
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f: json.dump({"clock": clock(lines())}, f)
    bought = []
    monkeypatch.setattr(SL, "buy", buy_stub(bought)); monkeypatch.setattr(M, "ask_vision", look_stub([]))
    shown = []
    for n, kind in enumerate(KINDS):
        s = script(); s["paper"]["tell_kind"] = kind; had = len(bought)
        CK.covers({"id": f"K{n}", "title": "What If You Could Stop The Kettle"}, s, str(tmp_path), 2, fake_drawer([]))
        row = CK.row(f"K{n}"); a, b = row["styles"]["a"], row["styles"]["b"]
        assert a != b and row["covers"]["a"]["style"] == a and row["covers"]["b"]["style"] == b
        assert [t["text"][:150] for t in bought[had:]] == [CK.paint_words(good(k), s, "16:9", style=st)[:150] for k, st in (("a", a), ("b", b))]
        shown.append(a)
    assert all(x != y for x, y in zip(shown, shown[1:])), shown
    assert shown[:4] == ["blade", "tension", "twist", "scale"], shown      # DANGER again takes the next one; so does LOVE after that; POWER has its own


def test_the_style_of_the_film_before_is_the_cover_on_show_and_a_job_gone_on_keeps_its_own():
    from whatifs import clickrules as CK
    paper = {"tell_kind": "DANGER"}; order = {"a": good("a"), "b": good("b")}
    first = CK.film_styles("A1", paper, order)
    assert first == CK.film_styles("A1", paper, order) and first == {"a": "blade", "b": "tension"}
    CK.note("A1", changes=[{"to": "B"}])
    assert CK.film_styles("A2", {"tell_kind": "LOVE"}, order)["a"] == "twist"      # the film before now shows B (tension)
    CK.note("A2", shelf={"swapped": True}); b = CK.row("A2")["styles"]["b"]      # the shelf put its second cover up first
    want = next(kind for kind, style in CK.KIND_TEMPLATE.items() if style == b)
    assert CK.film_styles("A3", {"tell_kind": want}, order)["a"] != b


def test_a_place_and_people_in_other_letters_do_not_stop_the_order():
    from whatifs import clickrules as CK
    s = script(); s["lines"][0].update(place="\u0915\u092e\u0930\u093e", seen="a {door} opens"); s["paper"]["place"] = ""
    text = CK.paint_words(good("a"), s, "16:9", style="blade")
    assert "the room" in text and "a (door) opens" in text and "{" not in text and text.isascii()


def test_the_tables_are_the_desks():
    from whatifs import clickrules as CK, tellkind as TK
    assert set(CK.KIND_TEMPLATE) == set(TK.blocks()) and set(CK.KIND_TEMPLATE.values()) == set(CK.COVER_TEMPLATES) == {"scale", "blade", "tension", "twist"}


# ------------------------------------------------------------------ (c) the titles
TITLES = {"what-if": "What If You Could Stop The Kettle", "confession": "I Sold Your Kettle To A Stranger", "two beats": "Your Kettle Stopped. The Town Answered.", "number": "Your Kettle Has 9 Minutes Left"}


@pytest.mark.parametrize("form,title", list(TITLES.items()))
def test_a_title_in_each_form_passes(form, title):
    from whatifs import clickrules as CK
    assert CK.title_form(title) == form and CK.title_faults(title) == []


def test_youre_in_the_title_where_the_teller_speaks_and_the_old_rules_stay():
    from whatifs import clickrules as CK
    assert CK.title_faults("The Kettle Stopped. The Town Answered.") == []      # nobody speaks to the viewer here
    for title in ("What If A Kettle Flew", "I Waited 9 Years. The Kettle Never Boiled."): assert "it does not speak to YOU" in CK.title_faults(title)
    assert any("forms" in f and "What If" in f for f in CK.title_faults("The Kettle That Flew"))
    assert any("characters" in f for f in CK.title_faults("Your Kettle " + "Waved At Every Bus " * 4 + "9"))
    assert any("no twice" in f for f in CK.title_faults("I Never Told You Nobody Came"))
    assert any("cover" in f for f in CK.title_faults("I Sold Your Kettle", words="KETTLE GONE"))


@pytest.mark.parametrize("form,title", list(TITLES.items()))
def test_a_third_of_one_form_in_five_is_asked_anew(setting, form, title):
    from whatifs import clickrules as CK
    setting("TITLE_FORM_QUOTA_ON", "TRUE")
    other = next(t for f, t in TITLES.items() if f != form)
    for n, t in enumerate((title.replace("Kettle", "Lamp"), other, title.replace("Kettle", "Door"), other)): CK.note(f"T{n}", title=CK.title_features(t))
    faults = CK.title_faults(title)
    assert len(faults) == 1 and "another form" in faults[0]
    assert CK.title_faults(next(t for f, t in TITLES.items() if CK.title_form(t) not in (form, CK.title_form(other)))) == []


def test_only_the_last_films_count_old_rows_count_as_what_if_and_the_count_ships_off(setting):
    from whatifs import clickrules as CK
    CK.note("O1", title={"what_if": True}); CK.note("O2", title={"what_if": True})
    assert core.DEFAULTS["TITLE_FORM_QUOTA_ON"][0] == "FALSE" and CK.title_faults(TITLES["what-if"]) == []
    setting("TITLE_FORM_QUOTA_ON", "TRUE")
    assert any("another form" in f for f in CK.title_faults(TITLES["what-if"]))
    for n in range(3): CK.note(f"N{n}", title=CK.title_features(TITLES["number"]))
    assert CK.title_faults(TITLES["what-if"]) == []      # both old what-ifs are now further back than the last four
    assert CK.title_faults(TITLES["confession"], recent=["confession", "number"]) == []


# ------------------------------------------------------------------ (d) no child as a main face
PEOPLE = [{"name": "hero"}, {"name": "milo", "child": True}, {"name": "grubb"}]


def child_script(people=PEOPLE):
    s = script(); s["paper"]["people"] = [dict(p) for p in people]
    return s


def test_a_child_gives_the_main_face_to_a_grown_up_of_the_story():
    from whatifs import clickrules as CK
    ls = lines(); cast = {"hero", "dog", "milo", "grubb"}
    order, wrong = CK.mend_order({"a": dict(good("a"), other="milo"), "b": dict(good("b"), hero="milo")}, ls, clock(ls), cast, "", "clock", CK.children_of({"people": PEOPLE}))
    for k in "ab": assert "milo" not in (order[k]["hero"], order[k]["other"]) and order[k]["hero"] != order[k]["other"]
    assert sum("a child was a main face" in w for w in wrong) == 2
    order, _ = CK.mend_order({"a": good("a"), "b": good("b")}, ls, clock(ls), {"hero", "grubb"}, "", "clock", {"hero"})      # a young hero and one grown-up: the grown-up stands first
    assert order["a"]["hero"] == "grubb" and order["a"]["other"] == "hero"


def test_where_the_only_other_person_is_a_child_no_style_makes_it_a_main_face():
    from whatifs import clickrules as CK
    people = [{"name": "hero"}, {"name": "milo", "look": "a small boy in a red cap"}]; s = child_script(people); o = dict(good("a"), other="milo")
    for style in CK.STYLES:
        text = CK.paint_words(o, s, "16:9", style=style)
        assert "milo is a child: small and behind, never a main face." in text
        assert "face of milo" not in text and "colossal milo" not in text and "grown-up faces (milo" not in text and "milo right" not in text
    for n, kind in enumerate(("DANGER", "LOVE", "POWER", "WISH", "MIND", "TIME")):
        got = CK.film_styles(f"C{n}", {"tell_kind": kind, "people": people}, {"a": o, "b": o}, CK.children_of({"people": people}))
        assert set(got.values()) <= set(CK.CHILD_SAFE) and got["a"] != got["b"]


def test_a_young_hero_is_never_the_hero_of_the_order_to_the_painter():
    from whatifs import clickrules as CK
    s = script(); s["paper"]["hero_kind"] = {"age": "teen"}
    text = CK.paint_words(good("a"), s, "16:9", style="twist")
    assert "adult grubb in foreground left" in text and "hero is a child" in text


# ------------------------------------------------------------------ (e) every style's order
@pytest.mark.parametrize("style", ("scale", "blade", "tension", "twist"))
@pytest.mark.parametrize("k", "ab")
def test_the_order_of_each_style_holds_the_films_words_people_deed_and_place(style, k):
    from whatifs import clickrules as CK
    s = script(); o = good(k); i = o["line"]
    for aspect in ("16:9", "9:16"):
        text = CK.paint_words(o, s, aspect, "a hand has six fingers", style)
        w = " / ".join(CK._note_lines(o["words"]))
        for want in (aspect, w, "hero", "grubb", s["lines"][i]["seen"], s["lines"][i]["place"], "a hand has six fingers"): assert want in text, want
        assert not re.search(r"[{}]", text) and text.isascii() and len(text) <= 2400
        assert text.startswith(CK.COVER_TEMPLATES[style].split("{ratio}")[0])
    one = CK.paint_words(dict(o, words="STOP"), s, "16:9", "", style)
    assert "STOP" in one and " / " not in one and "{" not in one
