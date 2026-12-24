"""Board Q2 (24 Dec 2026): the picture model of the stories for years. A newer one draws the same two test scenes as the one in use; only one without a grave fault, in our look, with our people and at a price that stands on Google's
own page that day draws our films, from the next film on. An ended one with no pass: the films wait and he gets one line. Offline: Google, its pages, the eyes and Drive are planted; no key, no money."""
import datetime as dt, json, os
import pytest
from PIL import Image
from whatifs import core, drift as DR, governor as G, looks as LK, models as M, newpicture as NP, samplekinds as SK, sellers as SL, storypics as SP
from tests.test_m0_kinds import _no_network_and_test_keys      # noqa: F401 - fixture: no real connection, keys of the tests
from tests.test_story_pics import _pic, bad, fine

U = dt.timezone.utc; D = dt.timedelta(days=1); NOW = dt.datetime(2027, 1, 12, 6, tzinfo=U)
OLD, NEW, NEXT = "gemini-nano-banana-3", "gemini-nano-banana-4", "gemini-nano-banana-2.1"
PRICES = f"""Gemini Developer API pricing
Nano Banana 4
{NEW}
Standard
Output price | $0.0201 per 0.5K image, $0.0302 per 1K image, $0.0504 per 2K image
Batch
Output price | $0.0151 per 1K image
Nano Banana 4 Lite
{NEW}-lite
Output price | $0.0111 per 1K image
{OLD}
Output price | $0.0336 per 1K image
{NEXT}
Output price | $0.0336 per 1K image"""
ENDS = "Model | Release date | Shutdown date | Recommended replacement\n{} | August 20, 2026 | {} | " + NEW + "\ngemini-2.5-flash-image | October 2, 2025 | October 2, 2026 | " + OLD


@pytest.fixture(autouse=True)
def _our_people(monkeypatch):
    """The people as they ship (tests/conftest.py gives the older tests the two of an earlier day)."""
    from whatifs import storyshort as ST
    monkeypatch.setattr(ST, "cast", lambda: json.loads(ST._file(os.path.join("cast", "cast.json")))["figures"])

@pytest.fixture
def google(monkeypatch, setting):
    """The world: Google serves `serves` and lists `lists`; ask(model) is how its picture comes out (a list of looks), same(last picture is grey) what the eyes side by side say."""
    class World:
        serves, lists, faults, page, ends = {OLD, NEW, NEXT}, [NEW, NEW + "-lite", "gemini-nano-banana-5-preview", OLD, NEXT], {}, PRICES, ""
        same = {"same_look": True, "same_people": True, "why": ""}; grey = {"same_look": False, "same_people": False, "why": "grey"}; may = (True, "")
        def __init__(self): self.drew, self.looks, self.sides, self.read, self.now = [], [], [], [], NOW
        def day(self, n=0): self.now = NOW + n * D; return NP.daily(self.now)
        def film(self, ep="SH1", path=None, **k): return SL.buy("pic_google", "a shoe", ep, path or os.path.join(core.WORK, f"{ep}.png"), **k)
    w = World(); monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(NP, "FAKE", False); monkeypatch.setattr(SL, "door", lambda kind: (True, "")); setting("DRIFT_ON", "TRUE"); setting("STORY_ON", "TRUE")
    import io
    def call(kind, text, refs=(), model=None, **k):
        if model not in w.serves: return {"state": "failed", "usd": 0.0, "data": None, "model": model, "why": "Google refused the request (404)"}
        w.drew.append(model); b = io.BytesIO(); Image.new("RGB", (72, 128), (200, 120, 60)).save(b, "PNG"); return {"state": "paid", "usd": 0.04, "data": b.getvalue(), "extra": None, "model": model, "why": ""}
    def look(system, prompt, images, episode=None, roles=None):
        if "The last picture shows the scenes" in prompt: w.sides.append(prompt); return w.grey if len(w.sides) % 2 else w.same
        w.looks.append(w.drew[-1]); line = w.faults.get(w.drew[-1]); return line.pop(0) if line else fine()
    monkeypatch.setattr(SK, "call", call); monkeypatch.setattr(M, "ask_vision", look); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: w.may); monkeypatch.setattr(NP, "now_utc", lambda: w.now)
    def names(http): w.read.append("list"); return [{"name": "models/" + m, "supportedGenerationMethods": ["generateContent"]} for m in w.lists]
    monkeypatch.setattr(SK, "_google_list", names)
    def page(url): w.read.append(url); return w.ends if "deprecations" in url else w.page
    monkeypatch.setattr(DR, "_fetch_page", page); return w

def told(): return [r["text"] for r in core.store().rows("Owner_Actions") if r["kind"] == "model_switch"]
def booked(ep=None): return [(r["model"], round(float(r["inr"]) / core.S("USD_INR", float), 4)) for r in core.store().rows("Cost_Log") if r["item"] == "image" and (ep is None or r["episode_id"] == ep)]


# ------------------------------------------------------------------ once a month, beside the one in use
def test_a_newer_model_that_passes_draws_from_the_next_film_on_at_its_own_price_and_he_is_told_once(google):
    google.film("SH0"); assert google.day() == "picture" and NP.maker() == NEW
    assert google.drew == [OLD, OLD, OLD, NEW, NEW] and len(google.sides) == 2      # the film, the two scenes by the one in use, the same two by the newer one
    google.film("SH1"); assert google.drew[-1] == NEW and booked("SH1") == [(NEW, round(0.04 * 0.0302 / 0.0336, 4))] and SL.usd("pic_google") == pytest.approx(0.06 * 0.0302 / 0.0336) and LK.plan_usd() == pytest.approx(0.0503 * 0.0302 / 0.0336)
    t, = told(); assert NEW in t and "USD 0.0302 a picture (before: USD 0.0336)" in t and "Nothing for you to do" in t and "next one" in t
    n = len(google.drew); assert [google.day(i) for i in (1, 8, 25)] == ["", "", ""] and len(google.drew) == n and len(told()) == 1      # nothing newer is there any more

def test_it_is_tried_once_a_month_and_again_the_next_one(google):
    google.faults = {NEW: [bad("hand")] * 9}; assert google.day() == "" and google.drew == [OLD, OLD, NEW, NEW, NEW, NEW] and NP.maker() == OLD      # two tries a scene, as in a film
    n = len(google.drew); google.day(1); google.day(18); assert len(google.drew) == n and not told()
    google.faults = {}; assert google.day(21) == "picture" and google.drew[n:] == [NEW, NEW]      # 2 February: the scenes of the one in use were kept, they are not paid for twice

@pytest.mark.parametrize("same, why", [({"same_look": False, "same_people": True, "why": "flat and cold"}, "it is not our look (flat and cold)"), ({"same_look": True, "same_people": False, "why": "the girl has straight hair"}, "our people look like others (the girl has straight hair)")])
def test_a_good_picture_that_is_not_our_look_or_not_our_people_is_no_pass(google, same, why):
    google.same = same; assert google.day() == "" and NP.maker() == OLD and not told(); google.film(); assert google.drew[-1] == OLD
    assert why in [r["why"] for r in core.store().rows("Model_Changes") if r["to"] == NEW][-1]

def test_the_eyes_compare_with_the_sheets_and_with_the_scenes_of_the_model_in_use(google, monkeypatch):
    seen = []; real = M.ask_vision; monkeypatch.setattr(M, "ask_vision", lambda s, p, ims, **k: seen.append((p, len(ims))) or real(s, p, ims, **k)); google.day()
    side = [(p, n) for p, n in seen if "The last picture shows the scenes" in p]; assert [n for _p, n in side] == [4, 4] and all("Pictures 1 to 2 are the sheets of our people. Picture 3 shows two scenes as they look in our films." in p for p, _n in side)
    assert all("sheet of how its people look" in p for p, _n in seen if "The last picture" not in p)      # and each picture is looked at beside its sheet, as in a film

def test_a_judge_who_takes_flat_grey_pictures_for_our_look_decides_nothing(google):
    google.grey = google.same; assert google.day() == "" and NP.maker() == OLD and not told(); n = len(google.drew)
    assert google.day(1) == "" and google.day(2) == "" and google.day(3) == "" and google.day(9) == ""; assert len(google.drew) == n + 4      # no answer is no miss: three days in a row, then next month

@pytest.mark.parametrize("page, why", [(PRICES.replace("$0.0302", "$0.0672"), "it costs USD 0.0672 a picture, the one in use USD 0.0336"), (PRICES.replace(NEW + "\nStandard", "another-model\nStandard").replace("Nano Banana 4\n", ""), "its price does not stand"), ("", "its price does not stand")])
def test_dearer_or_without_a_price_on_googles_page_it_is_not_even_drawn(google, monkeypatch, page, why):
    google.page = page; monkeypatch.setattr(M, "ask", lambda *a, **k: {"usd": 0.0302, "url": NP.PRICE_PAGES[0]}); assert google.day() == "" and NEW not in google.drew and NP.maker() == OLD
    assert why in [r["why"] for r in core.store().rows("Model_Changes") if r["to"] == NEW][-1]

def test_without_room_in_the_month_nothing_is_drawn_and_it_is_asked_again_the_next_day(google):
    google.may = (False, "paused to protect production"); assert google.day() == "" and google.drew == []; google.may = (True, ""); assert google.day(1) == "picture"

def test_with_nothing_newer_the_scenes_of_the_one_in_use_are_kept_once_for_the_day_it_ends(google):
    google.lists = [OLD, NEXT]; google.day(); google.day(1); google.day(25); assert google.drew == [OLD, OLD] and NP._cell()["page"] and not told()


# ------------------------------------------------------------------ the price is the one that stands there that day
def test_the_price_is_read_from_the_models_own_section_of_the_page():
    read = lambda t, m=NEW: NP._price_on(t, m)
    assert read(PRICES) == 0.0302 and read(PRICES, OLD) == 0.0336 and read(PRICES, NEW + "-lite") == 0.0111
    assert read(f"{NEW}\nOutput price\nText $3.00\n1K (1024x1024): $0.0402\n2K: $0.0602") == 0.0402 and read("Nano Banana 4 Lite\n$0.01 per 1K image\nNano Banana 4\n$0.03 per 1K image") == 0.03
    assert read(f"{NEW}\nno price yet\n{OLD}\n$0.0336 per 1K image") is None and read(f"{NEW}-pro\n$0.0336 per 1K image") is None

def test_a_page_in_another_form_needs_the_number_itself_in_the_models_own_section(google, monkeypatch):
    google.page = f"{NEW}\nOne picture, 1024 x 1024 | 0.0302 USD\n{OLD}\nOne picture | 0.0336 USD"; said = {"usd": 0.0302, "url": NP.PRICE_PAGES[0]}; monkeypatch.setattr(M, "ask", lambda *a, **k: said); assert NP.listed(NEW) == 0.0302
    said["usd"] = 0.0336; assert NP.listed(NEW) is None                      # another model's number
    said.update(usd=0.0302, url="https://prices.example/x"); assert NP.listed(NEW) is None


# ------------------------------------------------------------------ the end is announced, or it is there
@pytest.mark.parametrize("text, end", [(ENDS.format(OLD, "March 1, 2027"), dt.date(2027, 3, 1)), (ENDS.format(OLD, "2027-03-01"), dt.date(2027, 3, 1)), (ENDS.format(OLD, "No shutdown date announced"), None), (ENDS.format("another-model", "March 1, 2027"), None), ("", None)])
def test_the_day_of_the_end_is_read_from_the_models_own_row(text, end): assert NP._end_on(text, OLD, NOW.date()) == end

def test_an_announced_end_brings_a_try_every_week_and_the_one_after_the_newest_too(google):
    google.ends = ENDS.format(OLD, "March 1, 2027"); google.faults = {NEW: [bad("hand")] * 9}
    assert google.day() == "" and google.drew[-1] == NEW; assert google.day(3) == ""; n = len(google.drew)
    assert google.day(7) == "picture" and NP.maker() == NEXT and google.drew[n:] == [NEXT, NEXT]; t, = told(); assert f"Google ends {OLD}, which draws our pictures, on 01 Mar 2027. {NEXT} drew" in t

def test_when_google_ended_it_the_next_one_must_pass_first_and_the_film_goes_on_with_it(google):
    google.serves = {NEW, NEXT}; google.film("SH1"); google.film("SH1", os.path.join(core.WORK, "b.png")); assert google.drew == [NEW] * 4 and [m for m, _u in booked("SH1")] == [NEW] * 2 and google.read.count("list") == 1
    t, = told(); assert f"Google ended {OLD}" in t and "Nothing for you to do" in t and "Picture 3" not in google.sides[-1]      # no scenes of the ended one were kept: the sheets alone

def test_an_ended_one_without_a_pass_leaves_the_films_waiting_with_one_line_and_the_next_is_tried_the_next_day(google):
    google.serves = {NEW, NEXT}; google.faults = {NEW: [bad("face")] * 9}
    for _ in range(3):
        with pytest.raises(SL.NoMaker): google.film("SH1")
    assert google.drew == [NEW] * 4 and not booked("SH1"); t, = told(); assert "waits" in t and OLD in t and NEW in t and "Nothing for you to do" in t
    google.now += D; google.film("SH1"); assert NP.maker() == NEXT and [m for m, _u in booked("SH1")] == [NEXT] and len(told()) == 2

def test_one_stray_not_found_is_no_end(google):
    google.serves = {NEXT}; google.lists = [OLD]; pytest.raises(SL.NoMaker, google.film); assert NP._cell()["gone"] == OLD
    google.serves = {OLD}; google.film(); assert "gone" not in NP._cell() and NP.maker() == OLD

def test_all_the_pictures_of_a_film_that_ask_at_once_make_one_try(google):
    from concurrent.futures import ThreadPoolExecutor
    google.serves = {NEW}
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda i: google.film("SH1", os.path.join(core.WORK, f"t{i}.png")), range(6)))
    assert google.read.count("list") == 1 and len(booked("SH1")) == 6 and len(booked("drift")) == 2 and len(told()) == 1


# ------------------------------------------------------------------ one model a film
def test_a_film_keeps_the_model_it_began_with_and_the_next_one_has_the_new(google, tmp_path, monkeypatch):
    monkeypatch.setattr(SP, "_FILM", {}); a = SP.StandIn("SHA", str(tmp_path)); a.sheets([{"id": "X", "words": "a man", "who": "a man"}]); assert google.day() == "picture"
    a.sheets([{"id": "Y", "words": "a woman", "who": "a woman"}]); SP.StandIn("SHB", str(tmp_path)).sheets([{"id": "X", "words": "a man", "who": "a man"}])
    assert [m for m, _u in booked("SHA")] == [OLD, OLD] and [m for m, _u in booked("SHB")] == [NEW]

def test_a_film_that_was_stopped_goes_on_with_the_model_of_its_first_try(google, tmp_path, monkeypatch):
    monkeypatch.setattr(SP, "_FILM", {}); assert google.day() == "picture"; (tmp_path / SP.BACK).write_text(json.dumps({"pictures": {}, "clips": {}, "by": "", "anew": False, "pic": OLD}))
    SP.StandIn("SHA", str(tmp_path)).sheets([{"id": "X", "words": "a man", "who": "a man"}]); assert booked("SHA")[0][0] == OLD

def test_a_film_that_needs_a_bought_picture_waits_and_is_no_failed_film(google, tmp_path, monkeypatch):
    from whatifs import shorts2 as SH
    monkeypatch.setattr(SP, "_FILM", {}); google.serves = set()
    with pytest.raises(SP.Held, match=SH.WAITS): SP.StandIn("SHA", str(tmp_path)).sheets([{"id": "X", "words": "a man", "who": "a man"}])


# ------------------------------------------------------------------ what it rests on
def test_the_two_scenes_are_told_as_the_pictures_of_a_film_and_show_our_people(tmp_path):
    st = NP.scenes(); assert [f["id"] for f in st["figures"]] == ["YOU", "MAYA", "LILY", "BISCUIT"]; pages = NP._pages(st, str(tmp_path)); assert set(pages) == {1, 2}
    for k in pages: w = SP.picture_words(st, k, short=True); assert "Warm stylised 3D" in w and w.isascii() and len(LK.plain(w)) <= SK.text_most("pic_google")

def test_the_daily_job_asks_for_it_and_never_in_his_pause(google, setting):
    from whatifs import turns as T
    setting("PAUSED", "TRUE"); T.daily(NOW); assert google.read == [] and google.drew == []
    setting("PAUSED", "FALSE"); assert "picture" in T.daily(NOW) and NP.maker() == NEW

def test_a_newer_clip_model_of_the_older_road_never_takes_over_by_itself(): assert core.DEFAULTS["MODEL_AUTO_UPGRADE_ON"][0] == "FALSE"
