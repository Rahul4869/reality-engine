"""THE STORY'S OWN LENGTH, AND NO TWO ALIKE IN A ROW (2 Jan 2027, rows 66 and 87). Offline, made-up stories only."""
import datetime as dt, re
import pytest
from whatifs import comicfilm as CF, comicidea as CI, comicwrite as CW, samestory as SAME, setplan as SPL, storymix as MX, telling as TL, tellkind as TK
from tests import test_listener_1jan as L
from tests.test_mix_2jan import Ask

NOW = dt.datetime(2026, 12, 1, 9, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def _on(setting):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON", "JUDGED_ON"): setting(k, "TRUE")
    setting("OPENINGS_ON", "FALSE")


def film(n, short_id="made", **kw): SPL._row(CF.PAPER, f"F{n}", NOW + dt.timedelta(days=n), short_id=short_id, json=SPL._js({"id": f"F{n}", "title": f"What If You Met Clock {n}", "opened": f"Bell {n} rang.", "ended": f"Bell {n} slept.", "teller": f"keeper {n}", "told_words": 1500, **kw}))
def order(tmp_path, kind="MYSTERY", name="N1", **kw):
    ask = Ask({}, **kw); L.told(tmp_path, ask, name, dict(L.IDEA, tell_kind=kind)); return ask


def test_three_bands_and_every_kind_has_its_order_of_them():
    assert {k: v for k, v in TL.BANDS.items()} == {"short": (1100, 1350), "middle": (1450, 1650), "long": (1750, 2000)} and set(TL.BAND_OF_KIND) == set(TK.blocks()) and all(sorted(v) == sorted(TL.BANDS) for v in TL.BAND_OF_KIND.values())
    assert {v[0] for v in TL.BAND_OF_KIND.values()} == set(TL.BANDS)


def test_a_band_is_ordered_only_as_far_as_the_films_length_carries_it():
    for name in TL.BANDS:
        lo, hi, aim = TL.length(name); assert TL.least_words() <= lo < hi <= TL.ceiling() and lo <= aim <= hi, name
    assert TL.length("middle") == (1450, 1650, 1550)
    lo, hi, aim = TL.length("short"); assert hi == aim == 1350 and lo == -(-TL.least_words() // 10) * 10, "its floor is cut off: aimed at its upper edge, so that it is never told twice for a few words"
    lo, hi, aim = TL.length("long"); assert lo == aim == 1750 and hi == TL.ceiling() // 10 * 10


def test_the_kind_chooses_and_never_the_last_films_length_again():
    assert [TL.band({"tell_kind": k}, "NEW") for k in ("UNCANNY", "MYSTERY", "DETECTIVE")] == ["short", "middle", "long"] and TL.band({}, "NEW") == "middle"
    film(0, told_words=1560); assert TL.band({"tell_kind": "MYSTERY"}, "NEW") != "middle" and TL.band({"tell_kind": "DETECTIVE"}, "NEW") == "long" and TL.band({"tell_kind": "MYSTERY"}, "F0") == "middle"
    film(1, told_words=None, seconds=650.0); assert TL.band({"tell_kind": "DETECTIVE"}, "NEW") == "middle", "an older film is known by its voice's seconds"
    film(2, short_id="refused: no", told_words=1500); assert TL.band({"tell_kind": "DETECTIVE"}, "NEW") == "middle", "what was never filmed does not count"
    assert TL.band({"tell_kind": "DETECTIVE", "length_note": "Your last telling ran 700 s"}, "NEW") == "middle", "a story told again for its length is aimed at the safe middle"


def test_the_one_call_is_ordered_at_its_band_and_a_later_visit_keeps_it(tmp_path):
    ask = order(tmp_path, "UNCANNY"); system = ask.of("telling")["system"]; lo, hi, aim = TL.length("short"); assert f"it runs {lo} to {hi} words" in system and f"Aim at about {aim} words." in system
    film(0, told_words=1300); again = Ask(); L.told(tmp_path, again, "N1", dict(L.IDEA, tell_kind="UNCANNY")); assert again.log == []
    assert "Aim at about 1550 words." in order(tmp_path, "MYSTERY", "N2").of("telling")["system"]


def test_a_story_told_anew_keeps_the_length_it_has():
    seen = []; told = " ".join(["word"] * 1800); TL.anew(dict(L.IDEA, tell_kind="LOVE"), told, "line", CW.Purse("E", lambda ep: 0.0, 0, 1e9), lambda role, prompt, system="", **k: seen.append(system) or {"telling": told}); assert "it runs 1750 to" in seen[0]


def test_five_openings_endings_and_tellers_stand_in_one_block(tmp_path, setting):
    for n in range(7): film(n, mix={"feeling": "dread", "truth": "none", "used": "none", "humour": "dry", "ends": "a turn", "differs": "x", "n": n})
    film(7, short_id="refused: no")
    for on in ("TRUE", "FALSE"):
        setting("MIX_ON", on); said = order(tmp_path, name=f"B{on}").of("telling"); p = said["prompt"]; assert re.findall(r'Told by (keeper \d)\. It began: "Bell \d rang\." It ended: "Bell \d slept\."', p) == [f"keeper {n}" for n in (6, 5, 4, 3, 2)], on
        assert p.count("Bell 6 rang") == 1 and "which began" not in p and "Bell 7" not in p and ("dread | none" in p) == (on == "TRUE") and '"teller": "' in said["system"]


def test_an_older_film_without_an_ending_on_its_row_gives_it_from_its_idea_or_says_nothing():
    film(0, ended=None, teller=None, idea="I0"); film(1, ended=None, teller=None); SPL._row(CI.IDEA, "I0", NOW, json=SPL._js({"id": "I0", "title": "t", "told": "Bell 0 rang. The rope was warm."}))
    said = MX.said("NEW"); assert 'It began: "Bell 0 rang." It ended: "The rope was warm."' in said and said.count("It ended") == 1 and "Told by" not in said


def test_who_told_it_how_it_ended_and_its_words_stay_on_the_films_row(tmp_path):
    ask = Ask({}, extra={"teller": "a  ferry man who owes him"}); text, book = L.told(tmp_path, ask, "T1"); got = TL.row_of({"telling": text, **MX.on_paper(book, text, "T1")}); assert got == {"ended": TL._cut(TL._sentences(text)[-1], TL.OPENED_KEPT), "told_words": len(text.split()), "teller": "a ferry man who owes him"}
    assert TL.row_of({}) == {} == TL.row_of(None)


def test_the_mend_of_a_long_story_makes_it_no_shorter_than_its_band():
    assert "the film holds at most 1840" in TL._room("word " * 1800) and "at most 40 words longer" in TL._room("word " * 1800) and f"at most {TL.too_long_words()}." in TL._room("word " * 1600)


def test_every_written_film_lays_them_on_its_row():
    import inspect
    from whatifs import handfilm as HF
    assert 'p.update(TL.row_of(w.get("paper")))' in inspect.getsource(CF) and '"ended": lines[-1]["say"]' in inspect.getsource(HF)
