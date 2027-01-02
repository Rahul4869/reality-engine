"""2 Jan 2027: THE PLAIN READING. The narrator of every story film and story Short is given no mark of feeling, at no head and nowhere inside, at the voice's full stability; where he joins sentences and where he rests stays; a film whose voice is begun keeps its reading to the end; one cell brings the marks back. Offline: the stand-in voice, made-up lines only."""
import pytest
from whatifs import breath as BR, comicfilm as CF, core, storyvoice as SV, tellkind as TK
from tests.test_telling_29dec import _on, line, requests      # noqa: F401  (fixtures)
from tests.test_uneven_1jan import SET, mine, told
from tests.test_voiceear_1jan import film, named, paper      # noqa: F401  (film is a fixture)

L = [line(SET, tone="amused"), line("He had never once set it in all those years.", tone="afraid"), line("Every evening at seven his father would stand here and look up at it.", tone="stunned"), line("It had stopped.")]


@pytest.fixture(autouse=True)
def _plain(_on, setting): setting("NARRATOR_UNEVEN_ON", "TRUE"); setting("NARRATOR_PLAIN_ON", "TRUE")


def test_it_ships_switched_on(): assert core.DEFAULTS["NARRATOR_PLAIN_ON"][0] == "TRUE" and BR.PLAIN_STABILITY == 1.0


@pytest.mark.parametrize("kind", ["", *TK.MARKS, "POWER"])
def test_no_kind_of_film_gives_him_a_mark(tmp_path, requests, kind):
    told(L, tmp_path, power=kind, first=True); t = mine(requests); assert len(t) == 1 and "[" not in t[0], t
    assert [r["stability"] for r in requests] == [1.0]


def test_his_joins_and_his_rests_stay(tmp_path, requests, setting):
    a = told(L, tmp_path); plain = mine(requests); requests.clear(); setting("NARRATOR_PLAIN_ON", "FALSE"); b = told(L, tmp_path, "w"); marked = mine(requests)
    import re
    assert re.sub(r"\[[^\]]*\] ?", "", marked[0]) == plain[0] and "[" in marked[0] and {r["stability"] for r in requests} == {BR.STABILITY}
    assert [u.get("lands") for u in a["timeline"]["units"]] == [u.get("lands") for u in b["timeline"]["units"]]


def test_who_is_no_narrator_keeps_his_own_tone(tmp_path, requests):
    told([line(SET), line("Who is it?", "Tom", tone="afraid"), line(SET)], tmp_path); assert len(mine(requests)) == 2 and not any("[" in t for t in mine(requests))
    units = [u for u, _s in SV._units(dict(CF._story([line("Who is it?", "Tom", tone="afraid")], (), {"Tom": "HE"})))]; assert units[0].mark


@pytest.mark.parametrize("plain", [0, 1])
def test_a_film_keeps_the_reading_its_voice_began_in(film, monkeypatch, setting, plain):
    setting("NARRATOR_PLAIN_ON", "TRUE" if plain else "FALSE"); said, real = [], SV.speak
    def speak(st, *a, **k): said.append(st.get("plain")); setting("NARRATOR_PLAIN_ON", "FALSE" if plain else "TRUE"); return real(st, *a, **k)
    monkeypatch.setattr(SV, "speak", speak); film(p := paper(), named()); assert set(said) == {bool(plain)} and p["plain"] == plain and len(said) > 1


def test_a_film_with_a_piece_paid_before_this_stays_with_its_marks(film, tmp_path, setting):
    p = paper("OLD1"); setting("NARRATOR_PLAIN_ON", "FALSE"); film(p, {"passages": []}); p.pop("plain"); n = len(film.sent); (tmp_path / "OLD1" / "voice1.json").unlink(missing_ok=True); setting("NARRATOR_PLAIN_ON", "TRUE")
    film(p, {"passages": []}); assert "plain" not in p and all("[" in t[0] for t in film.sent[n:])
