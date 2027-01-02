"""1 Jan 2027: the narrator tells with uneven weight. Offline: the stand-in voice, made-up lines only."""
import copy, json, os
import numpy as np
import pytest
import soundfile as sf
from whatifs import breath as BR, comicfilm as CF, core, eleven as EL, storyvoice as SV, tellkind as TK
from types import SimpleNamespace as NS
from tests import test_k30_mends as K30
from tests import test_k43d_31dec as K43
from tests import test_phonevoice_1jan as PV
from tests import test_telling_29dec as T1
from tests.test_telling_29dec import line, quiet_between, requests      # noqa: F401  (a fixture)

_on = T1._on
SET = "The old clock in the hall had told the wrong hour for as long as he could remember."


@pytest.fixture(autouse=True)
def _uneven(_on, setting): setting("NARRATOR_UNEVEN_ON", "TRUE"); setting("NARRATOR_PLAIN_ON", "FALSE")      # 2 Jan 2027: the marks, as the cell still brings them back


def item(say, tone="", **kw): return dict({"say": say, "tone": tone}, **kw)


def mine(requests): return [r["text"] for r in requests if r["voice"] == EL._voice_id("Darian")]


def told(lines, tmp_path, name="v", **kw):
    wd = str(tmp_path / name); os.makedirs(wd, exist_ok=True)
    return SV.speak(dict(CF._story(lines, (), {"Tom": "HE"}), **kw), f"SCT{name}", wd)


def test_it_ships_switched_on(): assert core.DEFAULTS["NARRATOR_UNEVEN_ON"][0] == "TRUE"


def test_the_setup_runs_light_and_its_short_last_sentence_lands_dry_after_a_stop(tmp_path, requests):
    v = told([line(SET), line("Tonight it was right.")], tmp_path, power="DANGER")
    assert mine(requests) == [f"[quick and light, matter-of-fact] {SET} [quiet and dry] Tonight it was right."]
    assert [u.get("lands") for u in v["timeline"]["units"]] == [None, True]
    assert [w["w"] for u in v["timeline"]["units"] for w in u["words"]] == (SET + " Tonight it was right.").split(), "no mark comes into the captions"


def test_the_film_begins_as_one_person_who_tells_a_friend_and_only_its_first_passage(tmp_path, requests):
    told([line(SET), line("Who is it?", "Tom"), line(SET)], tmp_path, power="POWER", first=True)
    a, b = mine(requests); assert a.startswith("[telling a friend, quick and light, quietly cocky] ") and b.startswith("[quick and light, quietly cocky] ")
    requests.clear(); told([line(SET)], tmp_path, "w", power="POWER"); assert "friend" not in mine(requests)[0]


def test_what_a_passage_does_says_how_it_begins():
    for items, head in (([item(SET)], "[quick and light, hopeful]"), ([item(SET, "stunned")], "[slower, stunned]"), ([item(SET, "amused")], "[quick and light, hopeful, amused]"), ([item(SET, blow=True)], "[quiet and dry]"),
                        ([item("He came.")], "[quiet dry]"), ([item("he said.")], "[quick light]"), ([item("Who came?")], "[quick light]"), ([item("He ran.", "with dread")], "[quiet dry]")):
        assert BR.head(items, "TIME") == head, items


def heads(texts): return [t[:t.index("]") + 1] for t in texts]


def test_no_mark_stands_twice_running_and_it_comes_back_after_another():
    L = [x for _ in range(4) for x in (line(SET), line("Who is it?", "Tom"))]; marks = [u.mark for u, _s in SV._units(dict(CF._story(L, (), {"Tom": "HE"}), power="POWER")) if u.speaker == SV.ST.NARRATOR]
    assert marks == ["[quick and light, quietly cocky]", "[plain and easy, quietly cocky]"] * 2
    for m in ("[quick and light, curious]", "[quick light]", "[stunned quick light]", "[slower, stunned]", "[quiet and dry]", "[quiet dry]"): assert BR.fresh(m, (m,)) != m and BR.fresh(m, ("[x]", m)) != m and BR.fresh(m, ()) == m and "[]" not in BR.fresh(m, (m,))


@pytest.mark.parametrize("kind", ["", *TK.MARKS, "POWER"])
def test_through_a_whole_film_and_over_its_pieces_no_head_follows_itself(tmp_path, requests, road, monkeypatch, kind):
    monkeypatch.setattr(CF, "VOICE_S", 9.0); L = [dict(line(SET), tone=t) if i % 2 == 0 else line(say, "Tom") for i, (t, say) in enumerate(zip(["", "", "", "", "stunned", "", "stunned", "", "", "", "", ""], ["x", "No.", "x", "Yes.", "x", "No.", "x", "Why?", "x", "No.", "x", "No."]))]
    L += [line("He came."), line("Who?", "Tom"), line("He ran."), line("No.", "Tom"), line("he said."), line("No.", "Tom"), line("he said.")]
    wd = str(tmp_path / "f"); os.makedirs(wd); CF.speak({"id": "LONG2", "title": "t", "plan": {}, "swagger": kind}, L, wd, [{"name": "Tom", "voice": "HE"}])
    assert len([f for f in os.listdir(wd) if f.endswith(".json") and f[5:-5].isdigit()]) > 2
    got = heads(mine(requests)); assert len(got) == 10 and all(a != b for a, b in zip(got, got[1:])), got


def test_no_kind_teases():
    import re
    for pair in TK.COLOURS.values(): assert not re.search(r"relish|teas|build|reveal|dramatic|suspens", " ".join(pair))
    assert not re.search(r"relish|teas|build|reveal|dramatic|suspens", " ".join((BR.LANDED, BR.LIGHT, BR.SLOWER, BR.FRIEND, *(b for _a, b in BR.AGAIN))))


def test_every_kind_has_its_own_colour_and_none_drags():
    assert set(TK.COLOURS) - {""} == set(TK.MARKS) | {"POWER"} and len({a for a, _b in TK.COLOURS.values()}) == len(TK.COLOURS)
    said = {w for pair in TK.COLOURS.values() for p in pair for w in p.replace("-", " ").split()}
    assert not said & {"low", "warm", "close", "soft", "breathy", "whispers", "weary", "sighs", "loud", "shouting"}
    assert BR.head([item(SET)], True) == "[quick and light, quietly cocky]" and BR.head([item(SET)], None) == "[quick and light, bright]" and BR.head([], "WISH")


def test_at_most_two_marks_stand_in_a_passage_and_the_landing_comes_before_a_turn(tmp_path, requests):
    L = [line(SET, tone="amused"), line("He had never once set it in all those years.", tone="afraid"), line("Nobody had."), line("Every evening at seven his father would stand here and look up at it.", tone="stunned"), line("It had stopped.")]
    told(L, tmp_path); t = mine(requests); assert len(t) == 1 and t[0].count("[") == 2 and t[0].endswith("[quiet and dry] It had stopped.")
    marks, _j = BR.weighed([item(SET), item(SET, "stunned")], ["", "[stunned]"]); assert marks == ["", "[stunned]"], "no landing: the turn of feeling stays"


def test_after_a_landing_at_the_head_the_light_manner_comes_back():
    items = [item("The door was open.", blow=True), item(SET), item("He counted the stairs, as he always did.")]
    assert BR.lands(items) == 0 and BR.weighed(items, [""] * 3)[0] == ["", "[quick and light]", ""]
    assert BR.weighed([item("The door was open.", blow=True), item("He ran.")], ["", ""])[0] == ["", ""]


def test_what_the_paper_strikes_lands_first_then_the_last_then_the_shortest():
    short = item("It was late."); struck = item("It had all stopped now.", blow=True)
    assert BR.lands([item(SET), struck, item(SET), short]) == 1 and BR.lands([item(SET), item("It was very late now."), item(SET), short]) == 3
    assert BR.lands([item(SET), item("It was very late now."), item(SET), short, item(SET)]) == 3
    for no in ([item(SET), item("Was it late?")], [item(SET, goes_on=True), short], [item("He came home at last."), short], [item(SET), item(SET)]): assert BR.lands(no) is None, no


def test_a_list_is_no_landing_and_the_last_sentence_may_be_a_little_longer():
    rows = [item(SET), item("The bank did not."), item("The rain did not."), item("And then it all went on as it had before, for three long days and nights."), item("It went out."), item("It came back."), item("It went out."), item("It came back.")]
    assert BR.lands(rows) is None and BR.lands(rows[:1] + [item("It only stayed out when she blew with him.")]) == 1 and BR.lands(rows[:1] + [item("It only stayed out when she blew with him."), item(SET)]) is None
    assert BR.lands([item(SET), item("It only ever stayed out when she blew at it with him.")]) is None


def test_two_short_sentences_that_begin_alike_run_on_and_the_words_shown_stay(tmp_path, requests):
    L = [line("He tried it with the key."), line("He tried it with a knife."), line("He tried it with his bare hands."), line("The clock in the hall did not seem to care about that at all.")]
    v = told(L, tmp_path); assert "with the key, He tried it with a knife. He tried it" in mine(requests)[0]
    assert [u["text"] for u in v["timeline"]["units"]] == [l["say"] for l in L] and v["timeline"]["units"][0]["words"][-1]["w"] == "key."


def test_the_stop_before_a_landing_may_be_longer_and_never_grows():
    sr = 24000; say = lambda s: .2 * np.sin(2 * np.pi * 150 * np.arange(int(s * sr)) / sr)
    for gap, kept in ((.8, .5), (.4, .4), (.1, .1)):
        x = np.concatenate([say(1), np.zeros(int(gap * sr)), say(1)]); ws = [("one.", 0, 1), ("two.", 1 + gap, 2 + gap)]
        y, w, c = BR.tighten(x, sr, ws, [0, 1 + gap / 2], rests=[0]); assert w[1][1] - w[0][2] == pytest.approx(kept, abs=.03) and len(y) == pytest.approx((2 + kept) * sr, abs=.03 * sr)
        y, w, _c = BR.tighten(x, sr, ws, [0]); assert w[1][1] - w[0][2] == pytest.approx(min(gap, .2), abs=.03)


@pytest.mark.parametrize("amp", [.05, .16, .2, .3])
def test_a_landing_lies_two_to_four_db_lower_however_it_was_spoken(amp):
    x, units, lines = K43._takes(levels=((.2, .2, amp),), tilts=(1.0,)); units[2]["lands"] = True; y = BR.one_voice(x, units, lines, K43.R)
    down = K43._db(K43._spoken(y, units[:2])) - K43._db(K43._spoken(y, [units[2]])); assert 1.6 <= down <= 4.4


def test_a_landing_that_is_a_take_of_its_own_lies_lower_too():
    x, units, lines = K43._takes(levels=(.2, .2, .2, .2)[:3], tilts=(1.0,) * 3); units[1]["lands"] = True; y = BR.one_voice(x, units, lines, K43.R)
    assert K43._db(K43._spoken(y, [units[0]])) - K43._db(K43._spoken(y, [units[1]])) == pytest.approx(2.0, abs=.4)


@pytest.fixture
def road(monkeypatch):
    from whatifs import setfilm as SF
    for m, n in ((CF, "_pays"), (CF, "_sent"), (SF, "_store"), (SF, "_clock"), (CF, "_back_in")): monkeypatch.setattr(m, n, lambda *a, **k: None)


FILM = [line(SET), line("Tonight it was right.", hold=1.0), line("Not tonight.", "Tom"), line(SET), line("Nobody came.")]


def film(tmp_path, p=None):
    wd = str(tmp_path / "f"); os.makedirs(wd, exist_ok=True); p = {"id": "LONG1", "title": "t", "plan": {}, "swagger": "DANGER"} if p is None else p
    return p, wd, CF.speak(p, copy.deepcopy(FILM), wd, [{"name": "Tom", "voice": "HE"}])


def test_the_whole_road_of_a_long_film(tmp_path, requests, road, monkeypatch):
    monkeypatch.setattr(CF, "VOICE_S", 9.0); p, wd, v = film(tmp_path); t = mine(requests)
    assert p["uneven"] == 1 and t[0].startswith("[telling a friend, ") and sum("friend" in x for x in t) == 1 and any(x.endswith("[quiet and dry] Nobody came.") or x == "[quiet dry] Nobody came." for x in t)
    assert [i for i, u in enumerate(v["units"]) if u.get("lands")], "the joined film knows its landings"
    assert " ".join(w["w"] for w in v["clock"]["words"]) == " ".join(l["say"] for l in FILM)


def test_a_film_half_paid_goes_on_in_the_reading_it_began_in_and_buys_nothing_twice(tmp_path, requests, road, setting, monkeypatch):
    monkeypatch.setattr(CF, "VOICE_S", 9.0); setting("NARRATOR_UNEVEN_ON", "FALSE"); p, wd, _v = film(tmp_path); first = len(requests); pieces = sorted(f for f in os.listdir(wd) if f.startswith("voice") and f.endswith(".json") and f[5:-5].isdigit()); assert len(pieces) > 1
    old = mine(requests); requests.clear(); setting("NARRATOR_UNEVEN_ON", "TRUE"); p.pop("uneven")      # a film of before: its record knows nothing of the reading
    film(tmp_path, p); assert not requests, "all of it lies there: nothing is asked for"
    for e in ("json", "wav"): os.remove(os.path.join(wd, pieces[-1][:-4] + e))
    film(tmp_path, p); assert 0 < len(requests) < first and all(x in old for x in mine(requests)) and "dry" not in " ".join(mine(requests))


def test_a_film_begun_in_the_new_reading_stays_in_it_when_the_cell_is_turned_back(tmp_path, requests, road, setting, monkeypatch):
    monkeypatch.setattr(CF, "VOICE_S", 9.0); p, wd, _v = film(tmp_path); new = mine(requests); requests.clear(); setting("NARRATOR_UNEVEN_ON", "FALSE")
    last = sorted(f for f in os.listdir(wd) if f.startswith("voice") and f.endswith(".json") and f[5:-5].isdigit())[-1]
    for e in ("json", "wav"): os.remove(os.path.join(wd, last[:-4] + e))
    film(tmp_path, p); assert mine(requests) and all(x in new for x in mine(requests))


def test_a_shorts_voice_that_is_paid_is_taken_as_it_lies(tmp_path, requests, setting):
    setting("NARRATOR_UNEVEN_ON", "FALSE"); st = CF._story([line(SET), line("Nobody came.")], (), {}); wd = str(tmp_path / "s"); os.makedirs(wd)
    v = SV.speak(copy.deepcopy(st), "S1", wd); assert SV.keep(v, wd); requests.clear(); setting("NARRATOR_UNEVEN_ON", "TRUE")
    again = SV.speak(dict(copy.deepcopy(st), first=True), "S1", wd); assert again.get("kept") is True and not requests


def test_a_short_begins_as_to_a_friend():
    import inspect
    from whatifs import storyrun
    assert "first=True), ep, wd)" in inspect.getsource(storyrun)


def test_the_old_way_back_is_one_cell(tmp_path, requests, setting):
    setting("NARRATOR_UNEVEN_ON", "FALSE"); v = told([line(SET), line("Nobody came.")], tmp_path, first=True)
    assert mine(requests) == [f"{T1.BASE} {SET} Nobody came."] and not any(u.get("lands") for u in v["timeline"]["units"])


def test_the_new_reading_costs_no_more_than_a_few_letters():
    st = CF._story(FILM * 6, (), {"Tom": "HE"}); n = lambda on: sum(len(EL.say(u)) + 1 for u, _s in SV._units(dict(st, uneven=on, power="DANGER")))
    passages = len({u.take for u, _s in SV._units(dict(st, uneven=True)) if u.speaker == SV.ST.NARRATOR})
    assert passages > 6 and n(True) - n(False) <= 24 * passages      # a second mark and a little longer first one; a real film of 270 lines came out 1 in 100 cheaper


def _taken(gap, lands=True, extra=False):
    """A passage of two lines with a pause of `gap` seconds between them, as the seller's pieces; extra = the first take also says three words nobody wrote, and a new one comes."""
    first, second = K30._voice(1.4, (.1, 1.0)), K30._voice(.8 + gap - .4, (gap - .4, gap + .3))
    be = K30.Be([first, second], [K30._w(("one", .1, .5), ("two.", .5, 1.0)), K30._w(("three.", gap - .4, gap + .3))])
    return be, [NS(passage=0, mark="", text="One two.", direction="", lands=False), NS(passage=0, mark="", text="Three.", direction="", lands=lands)]


def _pause(be, units):
    _r, _x, words, _c = SV._passages(be, units); w = words[0]; return w[2][1] - w[1][2]


def test_the_stop_before_a_landing_stays_on_the_whole_road():
    assert _pause(*_taken(1.0)) == pytest.approx(BR.LAND_REST_S, abs=.05) and _pause(*_taken(1.0, lands=False)) <= .25


def test_the_stop_stands_before_the_landing_in_the_take_that_stays_not_in_the_one_refused(monkeypatch):
    be, units = _taken(1.0); real = SV._said_once
    def once(b, u, run, take, ep):      # a second take with fewer words is heard, and the first one stays
        kept = dict(b.words); got = real(b, u, run, take, ep); b.words[0] = b.words[0][:1]; take(); b.words.update(kept); return got
    monkeypatch.setattr(SV, "_said_once", once); assert _pause(be, units) == pytest.approx(BR.LAND_REST_S, abs=.05)


def test_only_sentences_that_begin_alike_run_on():
    L = [item("He tried the key twice."), item("She tried the old knife."), item("The clock in the hall did not seem to care about any of it at all.")]
    assert BR.weighed(L, ["", "", ""])[1] == set()
    L[1] = item("He tried the old knife."); assert BR.weighed(L, ["", "", ""])[1] == {0}


def test_his_landings_make_nobody_else_softer():
    low = PV._voice(2) * 10 ** (-4 / 20); parts = [("NARRATOR", "", PV._voice(2)), ("NARRATOR", "", low), ("GIRL", "", PV._voice(2, f=230)), ("NARRATOR", "", low)]
    x, u, L = PV._film(parts); plain = PV._film([p for p in parts if p[2] is not low]); girl = lambda y, q: SV._speaking_db(PV._of(y, q)); want = girl(BR.other_voices(*plain, PV.R), plain[1][1])
    for i in (1, 3): u[i]["lands"] = True
    assert girl(BR.other_voices(x, u, L, PV.R), u[2]) == pytest.approx(want, abs=.3)
    x, u, L = PV._film([("NARRATOR", "", PV._voice(2)), ("NARRATOR", "", low), ("GIANT", "", PV._voice(2, f=70, dull=5.0))]); u[1]["lands"] = True; y = BR.other_voices(x, u, L, PV.R)
    assert BR._over_350(PV._of(x, u[0]), PV.R) - BR._over_350(PV._of(y, u[2]), PV.R) <= 6.3      # the thin voice is lifted beside his plain line, not beside his landing


def test_the_heros_great_word_stands_as_high_as_before_his_landings():
    low = PV._voice(2) * 10 ** (-4 / 20); parts = [("NARRATOR", "", PV._voice(2)), ("NARRATOR", "", low), ("NARRATOR", "", low), ("YOU", "", PV._voice(1))]
    x, u, _L = PV._film(parts); u[1]["lands"] = u[2]["lands"] = True; y = BR.great_words(x, u, {3}, PV.R); assert PV._all(PV._of(y, u[3])) - PV._all(PV._of(x, u[0])) == pytest.approx(BR.GREAT_WORD_DB, abs=.6)
