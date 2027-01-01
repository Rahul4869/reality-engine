"""PRICES ON THEIR DAY (24 Dec 2026): Google's Flash and its voice cost twice as much from 1 January 2027, and a seller on fal may change a price on any day (12 January is planted here). With a moved clock: the
day before, midnight in India (still the old day of the books), midnight UTC and the day after, asked of the estimate before a film, the booking after a call, the month's plan and count, and his page.
Offline: no key, nothing is bought. A real fault stays here as xfail(strict): it turns red the day it is mended, and then the mark goes."""
import json
import pytest, time_machine
from whatifs import storyrun as STR, core, costguard as CG, dash as DS, governor as G, manage as MG, models as M, scout as SC, shorts2 as SH, tts_gemini as TG
from tests.test_years_24dec import live      # noqa: F401 - fixture


@pytest.fixture(autouse=True)
def _asked_again(setting): setting("REPEAT_JUDGES_ON", "TRUE")      # V1 (29 Dec 2026): the one list is counted here with the repeating judges on

BEFORE, INDIA, LAST, UTC, AFTER = "2026-12-31T12:00:00Z", "2026-12-31T18:30:00Z", "2026-12-31T23:59:59Z", "2027-01-01T00:00:00Z", "2027-01-02T12:00:00Z"
DAYS = [(BEFORE, 1), (INDIA, 1), (LAST, 1), (UTC, 2), (AFTER, 2)]      # (the moment, how many times December's price): Google names the day and no hour; the books are UTC, so India's first hours of January are still December's
FLASH = "gem" + "ini-3.8-flash"
ONLY_D = (("FREE_MOTION_ON", "FALSE"), ("SHORT_SHARE_D", "100"), ("SHORT_SHARE_A", "0"), ("SHORT_SHARE_B", "0"), ("SHORT_SHARE_C", "0"), ("SHORT_SHARE_S1", "0"), ("SHORT_SHARE_S2", "0"), ("SHORT_SHARE_S3", "0"), ("BUDGET_FLOOR_INR", "13250"), ("BUDGET_CEILING_INR", "13250"))

def at(s): return time_machine.travel(core.parse_iso(s), tick=False)

@pytest.fixture
def books(live, setting):
    """His running pipeline on the story road, January's money, the price rows and the dated duties in as his daily job and his setup put them in."""
    from whatifs.org import duties as DUT
    for k, v in ONLY_D + (("DRIFT_ON", "TRUE"), ("DUTIES_ON", "TRUE"), ("STORY_FRAMES_ON", "TRUE"), ("STORY_MARKS_ON", "TRUE")): setting(k, v)
    with at("2026-12-28T06:00:00Z"): MG.n3_price_rows(core.store()); DUT.seed(core.store())

def month(s):
    """The month as a job of its own reads it at that moment: (the story Short's lines by their key, the split)."""
    with at(s): G._SHARE.clear(); G._YMEMO.clear(); return {x["key"]: x for x in CG.lines("short", fmt="D")}, G.split()

def rows(ep): core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]

class _R:
    status_code, text = 200, ""
    def __init__(self, j): self.j = j
    def json(self): return self.j

def flash_call(monkeypatch, s, ep, tin, tout):
    """One look by Flash at that moment, answered by a planted wire: the rupees booked for it."""
    monkeypatch.setattr(M, "model", lambda role: FLASH); reply = {"modelVersion": FLASH, "candidates": [{"content": {"parts": [{"text": "ok"}]}, "finishReason": "STOP"}], "usageMetadata": {"promptTokenCount": tin, "candidatesTokenCount": tout}}
    monkeypatch.setattr(M.requests, "post", lambda url, **k: _R(reply))
    with at(s): assert M._gemini("gem_flash", "s", "p", 4000, 0.1, False, False, episode=ep) == "ok"; r, = rows(ep)
    assert r["item"] == "gemini_flash" and r["basis"] == "measured"; return float(r["inr"])


# ------------------------------------------------------------------ 1 January: Google
@pytest.mark.parametrize("s,x", DAYS)
def test_every_reader_of_googles_price_steps_at_the_same_moment(books, s, x):
    from whatifs import drift as DR
    want = (0.75 * x, 3.75 * x)
    with at(s): assert M._flash_cells() == want == M._gem_prices("gem_flash", FLASH)[:2] == DR._usd_m("gem_flash", FLASH) and (TG.price_in(), TG.price_out()) == (0.5 * x, 9.0 * x)

@pytest.mark.parametrize("s,x", DAYS)
def test_a_the_estimate_before_a_film_steps_with_the_day(books, s, x):
    """Every line of a story Short that Google's Flash or voice makes; every other line stays as it is."""
    dec, _ = month(BEFORE); now, _ = month(s); step = {"film_marks", "four_frames", "voice", "story_looks", "leave_look"}; assert step < set(now) == set(dec)
    with at(BEFORE): look = STR.look_inr()
    for k in now: assert now[k]["inr"] == pytest.approx(dec[k]["inr"] * (x if k in step else 1) + (look * (x - 1) if k == "cover" else 0), abs=0.02), k      # its cover: a picture, and one look at it by Flash
    with at(s): assert SH.est_inr("D") == pytest.approx(sum(v["inr"] for v in now.values()), abs=0.06)      # what is said before anything is paid

def test_a_the_looks_at_its_pictures_are_planned_at_no_less_than_they_are_billed(books, monkeypatch):
    billed = flash_call(monkeypatch, AFTER, "SHLOOK", 6010, 3536)      # the mean of 33 looks on the bill of the first painted film (30 Dec 2026); 300 tokens out were planned until then
    assert month(AFTER)[0]["story_looks"]["unit_inr"] >= billed

def test_a_the_looks_are_planned_high_enough_until_the_last_second_of_december(books, monkeypatch):
    assert month(LAST)[0]["story_looks"]["unit_inr"] >= flash_call(monkeypatch, LAST, "SHLOOK", 6010, 3536)

@pytest.mark.parametrize("s,x", DAYS)
def test_b_a_call_is_booked_at_the_price_of_its_own_moment(books, monkeypatch, s, x):
    u = core.S("USD_INR", float); assert flash_call(monkeypatch, s, "SHBOOK", 100000, 20000) == pytest.approx((0.075 + 0.075) * x * u, abs=0.01)
    with at(s): TG.synth([("A", "The rain stood still above the street and nobody dared to breathe. " * 8, "")], {"A": "Kore"}, episode="SHVOICE"); r, = rows("SHVOICE")
    assert r["item"] == "gemini_tts" and float(r["inr"]) >= int(r["units"]) * 9.0 * x / 1e6 * u - 0.01 and float(r["inr"]) == pytest.approx(int(r["units"]) * 9.0 * x / 1e6 * u, rel=0.1, abs=0.02)

@pytest.mark.parametrize("s,x", DAYS)
def test_c_the_months_plan_counts_a_short_at_the_price_of_the_day(books, s, x):
    dec = month(BEFORE)[1]; lines, sp = month(s); assert sp["short_inr"] == pytest.approx(sum(v["inr"] for v in lines.values()), abs=0.2)
    if x == 1: assert (sp["short_inr"], sp["long_inr"], sp["more"]) == (dec["short_inr"], dec["long_inr"], dec["more"])
    else: assert sp["short_inr"] > dec["short_inr"] + 5 and sp["long_inr"] == dec["long_inr"] and sp["more"] < dec["more"]      # while stories run a long film counts at its own stop, one sum in every month (governor.long_price)

def test_c_the_count_of_films_falls_by_the_price_alone(books, setting):
    """The same day of January with and without the step: the money, the days left and the films made are the same, so only the price moves the count."""
    real = month(AFTER)[1]; setting("PRICE_GEM_FLASH_OUT_2027", "150"); setting("PRICE_GEM_FLASH_IN_2027", "30"); dear = month(AFTER)[1]
    assert dear["room_inr"] == real["room_inr"] and dear["reserve_inr"] == real["reserve_inr"] and dear["short_inr"] > real["short_inr"] and dear["more"] < real["more"]

@pytest.mark.parametrize("s,x", DAYS)
def test_d_his_page_shows_the_figure_of_the_day(books, s, x):
    sp = month(s)[1]
    with at(s): cost = DS._videos()["cost"]
    assert (cost["short_inr"], cost["long_inr"]) == (sp["short_inr"], sp["long_inr"]) and (cost["short_inr"] > month(BEFORE)[1]["short_inr"] + 5) == (x == 2)

@pytest.mark.parametrize("paused", ["FALSE", "TRUE"])
def test_the_ticks_write_the_two_older_cells_on_the_day_and_nobody_is_asked(books, setting, paused):
    """The looks of the older Shorts read the two cells themselves (costguard.hook_call_inr, shorts2): the first tick of the UTC day moves them, before that tick starts a Short, in a pause too."""
    setting("PAUSED", paused); cells = lambda: (core.S("PRICE_GEM_FLASH_IN", float), core.S("PRICE_GEM_FLASH_OUT", float))
    with at(INDIA): MG.tick(); assert cells() == (0.75, 3.75); old = CG.hook_call_inr("look")
    with at(UTC): MG.tick(); assert cells() == (1.5, 7.5) == M._flash_cells() and CG.hook_call_inr("look") == pytest.approx(2 * old, abs=0.001)
    assert not [r for r in core.store().rows("Owner_Actions") if r["kind"] == "duty" and "Google's price page" in r["text"]]


# ------------------------------------------------------------------ 12 January: a seller on fal. No row of the code and no note names that price: what is proven is that the pipeline finds a new listing by itself, on its day
HEYGEN, TURBO, VOICE = "heygen/heygen-video/image-to-video", "minimax/h3-max-turbo/image-to-video", "elevenlabs/tts/eleven-v4"
FAL = [("2027-01-11T12:00:00Z", 1), ("2027-01-11T18:30:00Z", 1), ("2027-01-12T00:00:00Z", 1.5), ("2027-01-13T12:00:00Z", 1.5)]

@pytest.fixture
def fal(books, monkeypatch):
    """fal's list, dearer by half from 12 January 00:00 UTC, and read by the pipeline's own daily look from the 10th to the moment asked."""
    base = {HEYGEN: (0.035, "second"), TURBO: (0.05, "second"), VOICE: (0.08, "1000 characters")}
    monkeypatch.setattr(SC, "fal_prices", lambda ids: {i: {"endpoint_id": i, "unit_price": base[i][0] * (1.5 if core.iso() >= "2027-01-12" else 1), "unit": base[i][1], "currency": "USD"} for i in ids}); monkeypatch.setenv("FAL_KEY", "made-up")
    def to(s):
        for d in (t for t in ("2027-01-10T00:00:00Z", "2027-01-11T00:00:00Z", "2027-01-12T00:00:00Z", "2027-01-13T00:00:00Z") if t <= s):
            with at(d): SC.prices()
        with at(s): SC.prices()
    return to

@pytest.mark.parametrize("s,x", FAL)
def test_a_new_price_on_fals_list_is_in_the_estimate_the_booking_the_count_and_his_page(fal, monkeypatch, tmp_path, s, x):
    from whatifs import eleven as EL, sellers as SL
    from tests.test_s1d_sellers import _answer, _paid_road, _png
    fal("2027-01-10T12:00:00Z"); was, sp0 = month("2027-01-10T12:00:00Z"); fal(s); now, sp = month(s); u = core.S("USD_INR", float)
    assert now["hero_clips"]["inr"] == pytest.approx(was["hero_clips"]["inr"] * x, rel=1e-3) and now["voice"]["item"] == "eleven_tts" and now["voice"]["inr"] == pytest.approx(was["voice"]["inr"] * x, rel=1e-2)
    start = str(tmp_path / "f.png"); open(start, "wb").write(_png()); _paid_road(monkeypatch, _answer("paid", usd=0.175, data=b"clip"))
    with at(s): SL.buy("clip_heygen_768_5s", "she runs", "SHF1", str(tmp_path / "c.mp4"), start=start); assert EL.usd_1k(VOICE) == pytest.approx(0.08 * x); cost = DS._videos()["cost"]
    assert float(rows("SHF1")[0]["inr"]) == pytest.approx(0.175 * x * u, abs=0.01) and cost["short_inr"] == sp["short_inr"]
    assert (sp["short_inr"] > sp0["short_inr"] + 50 and sp["more"] < sp0["more"]) if x > 1 else sp["short_inr"] == sp0["short_inr"]

@pytest.mark.parametrize("kind", ["pic_google", "clip_omni_720_3s"])
def test_a_price_of_googles_makers_is_not_on_fals_list(fal, kind):
    """fal's list says nothing of them: a picture of Google's follows Google's own page, read once a week (googleprices; tests/test_watch_25dec.py)."""
    from whatifs import samplekinds as SK, sellers as SL
    fal("2027-01-13T12:00:00Z")
    with at("2027-01-13T12:00:00Z"): assert SL._today(kind) == 1.0 and SL.usd(kind) == SK.KINDS[kind]["bound"]
