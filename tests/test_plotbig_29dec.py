"""RULES 42 (29 Dec 2026, the film the pipeline made alone): its writer spent eight scenes on small things, because the plot's order still spoke of a small stage, a list of props, a fixed cast and everyday wishes, while its readers threw out small everyday tricks. A painted and told film's plot is ordered with the law it is judged by, and nothing in it is small."""
import json
import pytest
from whatifs import comicwrite as CW, telling as TL
from tests.test_comicwrite import spine as make_spine

STAGE = ("jointed people", "WHAT WE CAN SHOW", "THE CAST:", "the camera stands still", "everyday wish")


def cells(setting, painted):
    setting("COMIC_DRAWER", "stage"); setting("TELLING_ON", "TRUE"); setting("PAINTED_ON", "TRUE" if painted else "FALSE"); setting("POWER_LAW_ON", "TRUE")


def ordered(tmp_path, spine, idea, step):
    seen = {}
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step="", **kw):
        seen.setdefault(step, system); return json.dumps(spine)
    purse = CW.Purse("T42", spent=lambda ep: 0.0, keep=0.0, stop=9999.0); book = CW.Book("T42", work=str(tmp_path))
    if step == "spine": CW.spine_step(idea, purse, ask, book)
    else: CW.mend_step(spine, ["scene 3: raise it"], purse, ask, book)
    return seen[step]


@pytest.mark.parametrize("step", ["spine", "mend"])
def test_a_painted_films_plot_is_ordered_big_and_by_the_law_it_is_judged_by(tmp_path, setting, step):
    cells(setting, True); setting("PROMISE_ON", "FALSE"); d = make_spine(); d["people"][1]["name"] = "Ilse"; d["power"] = True      # a free name: the painter knows no cast
    s = ordered(tmp_path, d, {"title": "What If the Sea Obeyed You?", "wish": "the sea obeys"}, step)
    assert not [w for w in STAGE if w in s]
    assert TL.law() in s and CW.plot_law().strip() in s and CW.power_law().strip() in s
    if step == "spine": assert "at a size nobody has ever seen" in s and "never a household chore" in s


def test_a_plain_painted_film_reads_no_power_law_and_an_unsaid_one_reads_it_with_an_if(setting):
    cells(setting, True)
    assert CW.power_law().strip() not in CW._plot_system("X", power=False) and "IF THE WISH IS A POWER" in CW._plot_system("X", power=None) and "IF THE WISH IS A POWER" not in CW._plot_system("X", power=True)


def test_the_words_of_a_painted_film_are_divided_without_our_stage(setting):
    cells(setting, True); s = CW._system("X")
    assert not [w for w in STAGE if w in s] and CW.law().strip()[:80] in s


def test_a_film_of_our_own_stage_is_ordered_as_before(tmp_path, setting):
    cells(setting, False)
    assert CW._plot_system("X", power=True) == CW._system("X", power=True) and "THE CAST:" in CW._plot_system("X")
    with pytest.raises(ValueError, match="not of the cast"): CW._in_cast("Ilse")


def test_the_teller_of_a_painted_film_tells_the_plot_its_readers_followed(setting):
    d = make_spine(); d["scenes"][3]["what"] = "The whole sea stands up beside her."
    cells(setting, True); told = TL._brief({"title": "t", "wish": "w"}, d)
    assert "WHAT HAPPENS" in told and "The whole sea stands up" in told and '"what"' not in told and '"has"' not in told
    cells(setting, False); assert "WHAT HAPPENS" not in TL._brief({"title": "t", "wish": "w"}, d)


def test_every_small_sentence_of_the_order_is_really_replaced():
    assert all(CW.SPINE.count(old) == 1 for old, _new in CW.PLOT_WORDS) and "everyday" not in CW.plot_step(CW.SPINE)


# ------------------------------------------------------------------ RULES 44: no fault of form throws a plot away
def _no_clash(d): d["scenes"][7].pop("clash", None)
def _no_seconds(d): d["scenes"][2]["s"] = 70
def _no_join(d): d["scenes"][4]["join"] = "THEN"
def _same_has(d): d["scenes"][5]["has"] = dict(d["scenes"][4]["has"])
def _no_reasons(d): d.pop("reasons")
def _odd_voice(d): d["people"][1]["voice"] = "TROLL"
def _late_way(d): d["ways_out"][0]["at"] = 80
def _one_carry(d): d["carries"] = d["carries"][:1]
def _no_carrier(d): d["carrier"] = ""
def _odd_loss(d): d["gives_up"]["kind"] = "a ship"
def _five_people(d): d["people"] += [dict(d["people"][1], name="a"), dict(d["people"][1], name="b"), dict(d["people"][1], name="c")]
FORM = [_no_clash, _no_seconds, _no_join, _same_has, _no_reasons, _odd_voice, _late_way, _one_carry, _no_carrier, _odd_loss, _five_people]


@pytest.mark.parametrize("spoil", FORM, ids=lambda f: f.__name__)
def test_a_fault_of_form_never_asks_the_plot_anew(tmp_path, setting, spoil):
    cells(setting, True); setting("PROMISE_ON", "FALSE"); d = make_spine(); d["power"] = True; spoil(d); asked = []
    what = [s["what"] for s in d["scenes"]]
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step="", **kw): asked.append(step); return json.dumps(d)
    out = CW.spine_step({"title": "What If the Sea Obeyed You?", "wish": "the sea obeys"}, CW.Purse("T44", spent=lambda ep: 0.0, keep=0.0, stop=9999.0), ask, CW.Book("T44", work=str(tmp_path)))
    assert asked == ["spine"] and [s["what"] for s in out["scenes"]] == what and CW.tell(out)
    assert all(p.get("voice") in CW.VOICE_KEYS for p in out["people"] if "voice" in p) and out["carrier"]


def _nothing_happens(d): d["scenes"][3]["what"] = " "
def _no_rule(d): d["rule"] = ""
def _alone(d): d["people"] = d["people"][:1]
def _four_scenes(d): d["scenes"] = d["scenes"][:4]


# 2 Jan 2027 (STOPS row 24): one named person is a note, no new ask (tests/test_stops_2jan.py)
@pytest.mark.parametrize("spoil", [_nothing_happens, _no_rule, _four_scenes], ids=lambda f: f.__name__)
def test_what_cannot_be_told_is_still_asked_anew(setting, spoil):
    cells(setting, True); d = make_spine(); spoil(d)
    with pytest.raises(ValueError): CW.read_plot(d)


def test_a_loss_given_back_goes_to_the_one_mend_and_buys_none_alone(setting):
    cells(setting, True); d = make_spine(); g = d["gives_up"]; hero = d["people"][0]["name"]
    d["scenes"][-1]["has"] = {hero: g["what"]}
    out = CW.read_plot(d)
    assert any("gives him back" in x for x in out["count_notes"])


def test_a_film_of_our_own_stage_is_read_as_strictly_as_before(setting):
    cells(setting, False); d = make_spine(); _no_clash(d)
    with pytest.raises(ValueError, match="clash"): CW._read_new_plot(d)


def test_a_fault_of_form_in_a_line_never_asks_an_act_anew(setting):
    cells(setting, True)
    got = TL._read_divided({"lines": [{"say": "One.", "place": "deck", "joke": 99, "who": "Ilse"}, {"say": " "}, {"say": "Two.", "place": "", "seen": "word " * (CW.SEEN_MOST + 9)}], "chapters": [{"name": "a", "line": 2}, {"name": ""}]})
    assert [l["say"] for l in got["lines"]] == ["One.", "Two."] and got["lines"][0]["joke"] == 0 and got["lines"][1]["place"] == "deck" and len(got["lines"][1]["seen"].split()) == CW.SEEN_MOST
    assert got["chapters"] == [{"name": "a", "line": 1}]
    with pytest.raises((ValueError, KeyError)): TL._read_divided({"lines": []})


# ------------------------------------------------------------------ RULES 45: the mend gives what changes, so its reply is never cut off
def mended(tmp_path, d, reply, name="m"):
    return CW.mend_step(d, ["scene 3: raise it"], CW.Purse("T45", spent=lambda ep: 0.0, keep=0.0, stop=9999.0), lambda *a, **k: json.dumps(reply), CW.Book("T45", work=str(tmp_path / name)))


def test_the_mend_of_a_painted_plot_is_laid_on_scene_by_scene(tmp_path, setting):
    cells(setting, True); d = make_spine(); d["power"] = True; was = [s["what"] for s in d["scenes"]]
    out = mended(tmp_path, d, {"scenes": [dict(d["scenes"][2], what="The whole sea stands up.", n=3)], "bill": "his name"})
    assert out["scenes"][2]["what"] == "The whole sea stands up." and "n" not in out["scenes"][2] and [s["what"] for i, s in enumerate(out["scenes"]) if i != 2] == [w for i, w in enumerate(was) if i != 2]
    assert out["bill"] == "his name" and out["rule"] == d["rule"] and [s["what"] for s in d["scenes"]] == was
    whole = dict(d, scenes=[dict(s, what="New. " + s["what"]) for s in d["scenes"]])
    assert mended(tmp_path, d, whole, "w")["scenes"][0]["what"].startswith("New. ")
    with pytest.raises(CW.Held): mended(tmp_path, d, {"scenes": []}, "n")


def test_a_mend_that_changes_half_the_scenes_fits_its_reply(setting):
    cells(setting, True); d = make_spine(); system = CW._plot_system(CW.PLOT_MEND, power=True); prompt = json.dumps(d)
    room = CW.sized(CW.ROLE["mend"][0], CW.STEP_INR["mend"], system, prompt)
    assert room > 22800 / 3.5 / 2, "half of the longest plot we have seen"


# ------------------------------------------------------------------ RULES 46: no number throws a mended plot away; the teller hears what is open
def test_what_the_readers_still_ask_goes_to_the_teller(setting):
    cells(setting, True); d = make_spine(); n = len(d["scenes"])
    two = [{"next": "who she is", "leave": 3, "nonsense": [2, n], "pulse": [5] * n}, {"next": "", "leave": 0, "nonsense": [n], "pulse": [5] * n}]
    got = CW.stumbled(d, two); last = " ".join(d["scenes"][-1]["what"].split()[:14])
    assert got[0].endswith("who she is") and "would have left" in got[1] and len(got) == 3 and last in got[2]
    told = TL._brief({"title": "t", "wish": "w"}, dict(d, open=got)); assert "STUMBLED" in told and "who she is" in told
    assert "STUMBLED" not in TL._brief({"title": "t", "wish": "w"}, d)


@pytest.mark.parametrize("painted", [True, False])
def test_a_mended_plot_with_a_low_number_is_told_in_a_painted_film_and_held_on_our_stage(tmp_path, setting, monkeypatch, painted):
    cells(setting, painted); d = make_spine(); d["power"] = True; n = len(d["scenes"]); heard = []
    low = {"retell": "r", "rule": d["rule"], "loss": d["gives_up"]["what"], "leave": 0, "next": "why", "back": False, "pulse": [6] * n, "want": [], "nonsense": [], "aura": []}
    monkeypatch.setattr(CW, "best", lambda what, *a, **k: dict(d)); monkeypatch.setattr(CW, "guess_on", lambda: False)
    monkeypatch.setattr(CW, "strangers_step", lambda *a, **k: [dict(low), dict(low)]); monkeypatch.setattr(CW, "mend_step", lambda s, *a, **k: dict(s)); monkeypatch.setattr(CW, "second_plot", lambda *a, **k: None)
    class Told(Exception): pass
    def tell(idea, spine, *a, **k): heard.append(spine); raise Told
    monkeypatch.setattr(TL, "first", lambda *a, **k: "")      # a paper begun before 30 Dec, plot first: RULES 83 tells a new one before its plot
    monkeypatch.setattr(TL, "tell", tell)
    go = lambda: CW.write({"title": "t", "wish": "w"}, "T46", ask=lambda *a, **k: "", spent=lambda ep: 0.0, keep=0.0, stop=9999.0, work=str(tmp_path))
    if painted:
        with pytest.raises(Told): go()
        assert heard[0]["open"] == ["A reader had to know: why"] * 2
    else:
        with pytest.raises(CW.Held, match="does not stand"): go()


# ------------------------------------------------------------------ RULES 47: a telling that is too long is told again shorter, whole
@pytest.mark.parametrize("second, taken", [(1450, True), (2100, False), (300, False)])
def test_a_telling_too_long_is_told_again_with_whole_deeds_left_out(tmp_path, setting, second, taken):
    cells(setting, True); words = lambda n, w: " ".join([w] * (n - 1) + [w + "."]); asked = []; said = [words(2037, "one"), words(second, "two")]
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        asked.append((step, prompt))
        if step == "telling": return json.dumps({"telling": said.pop(0)})
        if step == "telling_reader": return json.dumps({"stop": "", "why": "", "know": "more"})
        return json.dumps({"old": "nowhere", "new": ""})
    go = lambda: TL.tell({"title": "t", "wish": "w"}, make_spine(), CW.Purse("T47", spent=lambda ep: 0.0, keep=0.0, stop=9999.0), ask, CW.Book("T47", work=str(tmp_path)))
    if taken: got = go(); assert got.startswith("two") and len(got.split()) == second
    else:      # RULES 49: no voice of the film can say it: held before one is bought
        with pytest.raises(CW.Held, match="before any voice"): go()
    assert [s for s, _p in asked][:2] == ["telling", "telling"] and "leave out one or two whole deeds" in asked[1][1] and "one one" in asked[1][1]


def test_a_reader_with_nothing_left_to_know_leaves_the_teller_no_question():
    two = [{"next": "Nothing is left that I must know; before, it was whether he comes home."}, {"next": "Nothing in the story says why the lamp burns under water."}, {"next": "Why the lamp burns."}]
    assert CW.stumbled(make_spine(), two) == ["A reader had to know: Nothing in the story says why the lamp burns under water.", "A reader had to know: Why the lamp burns."]
    assert CW.stumbled(make_spine(), [{"next": x} for x in ("Nothing.", "nothing", "Nothing more", "None", "No open questions")]) == []
