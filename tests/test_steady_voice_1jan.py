"""A TRIED SECOND VOICE MODEL (1 Jan 2027): the seller ends the model that speaks the films; after two refusals an hour apart the next film is spoken whole by the second model with the same narrator. Fake seller, nothing is bought."""
import datetime as dt, json, os
import pytest, time_machine
from whatifs import comicfilm as CF, core, eleven as EL, filmmodels as FMD, looks as LK, notify as NT, scout as SC, setfilm as SF
from tests.test_lasting_voices_22dec import ID

T0 = dt.datetime(2027, 1, 3, 6, tzinfo=dt.timezone.utc); M = dt.timedelta(minutes=1)
V4, TURBO = EL.TTS["v4"], EL.TTS["turbo"]
GONE = "fal submit 404: {\"detail\":\"Application 'eleven-v4' not found\"}"
LINES = [{"say": "The bridge fell at noon.", "who": ""}, {"say": "Nobody ran.", "who": ""}, {"say": "Then the river stood up.", "who": ""}]
def at(m): return time_machine.travel(T0 + m * M, tick=False)
def cards(kind=None): return [r for r in core.store().rows("Owner_Actions") if kind in (None, r["kind"])]


@pytest.fixture
def fal(monkeypatch, setting):
    """fal as a fake: {no: {model: what it answers}, seen: [(model, voice)]}."""
    monkeypatch.setenv("FAL_KEY", "made-up"); setting("TTS_CACHE_ON", "FALSE"); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000"); setting("VOICE_SECOND", "voice_el_turbo")
    b = {"no": {}, "seen": [], "after": 10 ** 6}; real = EL._fake; EL._GONE.clear()
    def fake(mid, args):
        if "/tts/" not in mid: return real(mid, args)
        b["seen"].append((mid, args["voice"]))
        if mid in b["no"] and len(b["seen"]) > b.get("from", 0): raise RuntimeError(b["no"][mid])
        return real(mid, args)
    monkeypatch.setattr(EL, "_fake", fake); return b

@pytest.fixture
def film(monkeypatch, tmp_path):
    """The film road's own voice step with its real story voice; the money stop, his Drive and the paper's row are fakes. One piece a line."""
    for m, n in ((CF, "_pays"), (CF, "_keep"), (CF, "_sent"), (CF, "_back_in"), (SF, "_store"), (SF, "_clock")): monkeypatch.setattr(m, n, lambda *a, **k: None)
    monkeypatch.setattr(CF, "pieces", lambda ls, *a: [[i] for i in range(len(ls))]); told = []; monkeypatch.setattr(CF, "_away", lambda *a, **k: told.append(a[1]))
    def make(m, fid="SC1", p=None):
        p = p if p is not None else {"id": fid, "title": "t", "flags": {}}; EL._GONE.clear(); wd = tmp_path / fid; wd.mkdir(exist_ok=True)
        with at(m):
            try: CF.speak(p, LINES, str(wd)); return p, "spoken"
            except CF.Waits as e: return p, str(e)
    return make

def models(b): return [m for m, _v in b["seen"]]
def one(mid="v4", text="A line of it."): return EL.speak(text, "Darian", EL.TTS[mid], 1, episode="SH1|short", only=True)
def refuse(b, m, says=GONE, mid="v4"):
    b["no"] = {EL.TTS[mid]: says}; EL._GONE.clear()
    with at(m), pytest.raises(EL.ElevenFailed): one(mid)


# ------------------------------------------------------------------ the film
def test_two_refusals_an_hour_apart_and_the_next_film_speaks_with_the_second_model_and_the_same_narrator(fal, film):
    fal["no"] = {V4: GONE}
    p, said = film(0); assert said != "spoken" and film(20, p=p)[1] != "spoken" and not p.get("voice_gone") and not cards()      # twenty minutes later is one fault still
    assert film(65, p=p)[1] != "spoken"; (c,) = cards(); assert c["kind"] == "text_model_new" and "second" in c["text"] and "same narrator" in c["text"] and "coding assistant" not in c["text"]
    fal["seen"].clear(); assert film(90, p=p)[1] == "spoken" and set(fal["seen"]) == {(TURBO, ID["Darian"])} and p["voice_model"] == "voice_el_turbo" and not core.S("SHORT_VOICE_OUT")
    fal["seen"].clear(); q, said = film(60 * 24, "SC2"); assert said == "spoken" and set(models(fal)) == {TURBO} and core.S("SHORT_VOICE_D") == "voice_el_v4|Darian" and len(cards()) == 1

def test_no_film_ever_has_two_voices_what_was_half_spoken_is_spoken_again_whole(fal, film, tmp_path, monkeypatch):
    dropped = []; monkeypatch.setattr(CF.SPL, "_row", lambda kind, id_, **k: dropped.append((id_, k.get("short_id")))); monkeypatch.setattr(SF, "_rows", lambda p: {"script": {}, "voice0": {}, "voice1": {}})
    fal["no"], fal["from"] = {V4: GONE}, 1; p, said = film(0); assert said != "spoken" and (tmp_path / "SC1" / "voice0.json").exists()      # the first piece is paid, then the model ends
    film(61, p=p); fal["seen"].clear(); assert film(75, p=p)[1] == "spoken"
    assert models(fal) == [TURBO] * 3 and dropped == [("SC1|voice0", ""), ("SC1|voice1", "")]

def test_a_film_whose_voices_are_all_paid_keeps_them(fal, film):
    p, said = film(0); assert said == "spoken" and p["voice_model"] == "voice_el_v4"; refuse(fal, 100); refuse(fal, 170); fal["seen"].clear(); assert film(200, p=p)[1] == "spoken" and not fal["seen"] and p["voice_model"] == "voice_el_v4"

def test_a_film_begun_on_the_second_model_stays_on_it_when_the_first_is_back(fal, film):
    refuse(fal, 0); refuse(fal, 61); fal["no"], fal["from"] = {TURBO: "fal submit 503: busy"}, len(fal["seen"]) + 1
    p, said = film(80); assert said != "spoken" and p["voice_model"] == "voice_el_turbo"; assert FMD.voice_back("voice_el_v4"); fal["no"] = {}; fal["seen"].clear()
    assert film(90, p=p)[1] == "spoken" and set(models(fal)) == {TURBO}; fal["seen"].clear(); assert film(95, "SC2")[1] == "spoken" and set(models(fal)) == {V4}


# ------------------------------------------------------------------ what is no end
@pytest.mark.parametrize("says", ["fal submit 429: too many requests", "fal submit 503: upstream", "fal submit 402: exhausted balance", "fal submit 403: User is locked. Reason: Exhausted balance", "connection reset",
                                  "fal result 422: {'loc': ['body', 'voice'], 'msg': 'the voice was not found'}", "fal submit 404: voice not found"])
def test_a_busy_seller_an_empty_purse_and_a_refused_voice_are_no_end(fal, says):
    for m in (0, 61, 200): refuse(fal, m, says)
    assert FMD.voice_kind("voice_el_v4") == "voice_el_v4" and not core.S("VOICE_REFUSED") and not cards("text_model_new")

def test_one_single_404_changes_nothing_and_a_word_spoken_between_two_forgets_the_first(fal):
    refuse(fal, 0); assert LK.voice_now() == ("voice_el_v4", "Darian"); fal["no"] = {}
    with at(30): one(text="Another line.")
    refuse(fal, 70); assert LK.voice_now() == ("voice_el_v4", "Darian") and not cards()
    refuse(fal, 70 + 60 * 49); assert LK.voice_now()[0] == "voice_el_v4"      # two days later is a first one again
    refuse(fal, 70 + 60 * 50 + 1); assert LK.voice_now() == ("voice_el_turbo", "Darian")

def test_with_the_cell_empty_everything_is_as_before(fal, film, setting):
    setting("VOICE_SECOND", ""); fal["no"] = {V4: GONE}; p = None
    for m in (0, 61): p, said = film(m, p=p); assert said != "spoken"
    assert p["voice_gone"] and LK.voice_now()[0] == "voice_el_v4" and [c["kind"] for c in cards()] == ["model_dead"] and "Darian" in core.S("SHORT_VOICE_OUT") and TURBO not in models(fal)
    setting("VOICE_SECOND", "voice_el_turbo"); assert LK.voice_now()[0] == "voice_el_turbo"      # named later: what was seen counts at once

@pytest.mark.parametrize("cell", ["voice_google", "turbo2", "voice_el_v4", "pic_google"])
def test_a_second_that_no_engine_of_the_film_road_speaks_or_that_is_the_first_is_none(fal, setting, cell):
    setting("VOICE_SECOND", cell); refuse(fal, 0); refuse(fal, 61); assert LK.voice_now()[0] == "voice_el_v4"

def test_when_both_models_are_gone_he_gets_the_old_card(fal, film):
    refuse(fal, 0); refuse(fal, 61); refuse(fal, 62, mid="turbo"); refuse(fal, 130, mid="turbo"); assert LK.voice_now()[0] == "voice_el_v4"
    fal["no"] = {V4: GONE, TURBO: GONE}; p, _s = film(140); assert p["voice_gone"] and cards("model_dead")

def test_an_unreadable_memory_is_an_empty_one(fal, setting):
    for bad in ("{", "[]", "7", '{"voice_el_v4": "x"}', '{"voice_el_v4": ["a", "b"]}'): setting("VOICE_REFUSED", bad); assert LK.voice_now()[0] == "voice_el_v4"
    refuse(fal, 0); refuse(fal, 61); assert LK.voice_now()[0] == "voice_el_turbo"


# ------------------------------------------------------------------ the weekly look, and the Shorts
def test_the_weekly_look_brings_the_first_model_back_and_says_what_happens_the_day_it_stops(fal, monkeypatch):
    said = {}; monkeypatch.setattr(SC, "fal_status", lambda ids: {i: said.get(i, "active") for i in ids}); said[V4] = "deprecated"; SC.makers_week(cat=[]); SC.makers_week(cat=[])
    (c,) = cards(); assert c["kind"] == "text_model_new" and "by itself" in c["text"] and LK.voice_now()[0] == "voice_el_v4"
    refuse(fal, 0); refuse(fal, 61); assert LK.voice_now()[0] == "voice_el_turbo"; SC.makers_week(cat=[]); assert LK.voice_now()[0] == "voice_el_turbo" and not cards("model_dead")
    said.clear(); SC.makers_week(cat=[]); assert LK.voice_now()[0] == "voice_el_v4" and not core.S("VOICE_REFUSED")

def test_a_voice_already_paid_for_is_never_bought_again_by_the_second_model(fal, tmp_path):
    from whatifs import storyvoice as SV
    st = CF._story(LINES); wd = str(tmp_path / "s"); v = SV.speak(st, "SH9", wd); SV.keep(v, wd)
    assert all(os.path.exists(os.path.join(wd, n)) for n in SV.KEPT)
    refuse(fal, 0); refuse(fal, 61); fal["seen"].clear(); assert SV.speak(st, "SH9", wd)["key"] == v["key"] and not fal["seen"]

def test_the_table_of_models_names_the_second(): assert "VOICE_SECOND" in FMD.row_of("voice")["names"]
