"""2 January 2027, what a film costs (the price list's changes 1 to 8): the same film for less, and nothing bought twice. No stop, cap or limit moves here."""
import datetime as dt

import pytest

from tests.test_ahead_1jan import *      # noqa: F401,F403
from tests.test_ahead_1jan import H, NOW, line, paper, step
from tests import test_supershort_1jan as TS, test_k52_31dec as TK
from whatifs import comicfilm as CF, core, falbill as FB, flowplan as FP, models as M, paintbuy as PB, realprice as RP, scenedirector as SD, sellers as SL, supervisor as SUP

D = dt.timedelta(days=1)


# 2. a page none of whose pictures is wrong is never painted again whole
@pytest.fixture
def no_files(monkeypatch): monkeypatch.setattr(PB, "_images", lambda files: [("image/png", "AA")] * len(files))

def _look(**said):
    return lambda *a, **k: {"ok": False, "fault": "picture 2 lacks its deed", "faces": [], "eyes": [], "shape": [], **said}

def _page(**x): return {"id": "flow_01", "flow": "wide", "beings": ["Nora"], "fields": [{"name": f"flow_{k}", "shows": "she lifts the gate"} for k in range(1, 5)], **x}

def test_a_page_whose_pictures_can_all_be_used_is_kept_and_its_missing_deeds_go_to_the_mending_page(setting, no_files):
    setting("PAINTED_ON", "TRUE"); setting("PAINT_MEND_PAGE", "TRUE"); files = list("abcd"); s = _page()
    assert PB._check_moment(files, s, _look(wrong=[False] * 4), "x") == (True, "") and not s.get("_wrong")
    s = _page(); assert PB._check_moment(files, s, _look(wrong=[True, True, True, False]), "x")[0] is False      # fewer than two can be used: the page is painted once more
    s = _page(); assert PB._check_moment(files, s, _look(wrong=[True, False, False, True]), "x")[0] is True and s["_wrong"] == [0, 3]
    assert PB._check_moment(files, _page(), _look(), "x")[0] is False                                         # a look that did not say which is no pass
    assert PB._check_moment(files, _page(flow="cast", id="cast_1"), _look(wrong=[False] * 4), "x")[0] is False      # the people's page is not mended by pictures
    setting("PAINT_MEND_PAGE", "FALSE"); assert PB._check_moment(files, _page(), _look(wrong=[False] * 4), "x")[0] is False


# 3. papers of an older telling hold no place in the stock
def test_old_papers_do_not_fill_the_stock(month, setting, monkeypatch):
    for k in range(3): paper(f"P{k}", when=NOW - 5 * D + k * H)
    monkeypatch.setattr(CF, "stock_most", lambda now: 3); assert CF._full(NOW)
    monkeypatch.setattr(CF, "old_paper", lambda p: "older" if p["id"] == "P0" else ""); assert not CF._full(NOW)
    paper("P3", when=NOW - D); assert CF._full(NOW)


# 4. nobody waits for a film of the line: its looks have time for the half price
def test_the_looks_of_a_film_made_ahead_keep_asking_at_half_price(monkeypatch, no_files):
    monkeypatch.setattr("whatifs.shorts2.time_left_min", lambda: None); monkeypatch.setattr(M, "_slot_h", lambda ep: None); clock = [0.0]; monkeypatch.setattr(M, "_flex_now", lambda: clock[0])
    M._REFUSED.clear(); CF._LINED["SCA"] = ["directed", "painted", NOW]
    try:
        ahead, now_ = [M._flex_wait("SCA") for _ in range(6)], [M._flex_wait("SCB") for _ in range(6)]
        assert all(ahead) and set(now_) == {M.FLEX_FILM_S}; clock[0] += M.FLEX_FILM_S; assert M._flex_wait("SCA") and not M._flex_wait("SCB")      # waits side by side count once, by the clock (b0c1cf77)
        for who, rest in (("SCA", 5), ("SCB", 30)):
            M._REFUSED.clear(); M._flex_normal(("flex", "k1"), True, who); M._flex_normal(("flex", "k2"), True, who)
            clock[0] += rest * 60 - 1; assert not M._flex_open(("flex", "k3")); clock[0] += 2; assert M._flex_open(("flex", "k3"))
    finally: CF._LINED.clear(); M._REFUSED.clear()


# 5. painted ahead: only the next films, the others directed
def test_of_a_long_line_only_the_next_films_are_painted(quick, setting, monkeypatch):
    from whatifs.org import finance as FIN
    def make(p, wd, now, have=None):
        for part in CF.LINE_STEPS[1:]:
            if CF.LINE_STEPS.index(CF._LINED[p["id"]][0]) < CF.LINE_STEPS.index(part): CF._enough(p, part)
        raise AssertionError("it went on")
    monkeypatch.setattr(CF, "make", make)
    for k in range(6): paper(f"P{k}", when=NOW - 5 * D + k * H)
    for cell, v in (("COMIC_LINE_NEXT", "0"), ("COMIC_LINE_CREDIT", "6"), ("COMIC_LINE", "2"), ("COMIC_PAINT_AHEAD_ON", "TRUE")): setting(cell, v)
    monkeypatch.setattr(FIN, "wide_open", lambda *a: True)
    assert len(line(NOW, 9)) == 6 and [step(f"P{k}") for k in range(6)] == ["painted"] * 2 + ["directed"] * 4 and CF._line_next(NOW) is None
    CF._close(next(d for d in CF._line() if d["id"] == "P0"), "made: P0", NOW); assert CF._line_next(NOW)["id"] == "P2"      # one is made: the next one moves up and is painted
    setting("COMIC_PAINT_AHEAD_ON", "FALSE"); assert CF._line_goal({"id": "P1"}) == "directed"


# 6. the plan goes by what Google really charged, the money doors by the bound
def _google(n, usd, basis="", model="gemini-nano-banana-3"):
    was = len(core.store().rows("Cost_Log"))      # each row later than the one before, as the books have them
    for k in range(n): core.store().append("Cost_Log", [{"ts": core.iso(NOW - dt.timedelta(hours=90 - was - k)), "episode_id": "T", "item": "image", "provider": "google", "model": model, "units": 1, "usd": usd, "inr": round(usd * 118.7, 2), "basis": basis}])

def test_googles_page_is_planned_at_its_last_bills_and_held_at_its_bound(setting, monkeypatch):
    monkeypatch.setattr(RP, "_now", lambda: NOW); setting("PAINT_SHEET_KIND", "pic_google_wide2k"); bound = SL.usd("pic_google_wide2k"); RP.CACHE.clear(); door = FP.pages_inr(100)
    _google(5, .08); RP.CACHE.clear(); assert FB.share() == pytest.approx(.0632 / bound, rel=.01)      # five pages tell nothing yet: the mean of 30 December stands
    _google(20, .07); _google(9, .034); _google(3, .0316, "measured_batch"); _google(2, .09, "unsettled"); RP.CACHE.clear()
    assert FB.share() == pytest.approx((17 * .07 + 3 * .0632) / 20 / bound, rel=.01) and FP.pages_inr(100) == door > FP.pages_inr(100, 1.0, True)      # small pictures and unread orders do not count; half orders say the whole price
    setting("PAINT_SHEET_KIND", "pic_gpt_wide"); assert FB._google_share() is None


def test_so_many_looks_at_half_price_as_the_bills_say(setting, monkeypatch, no_files):
    monkeypatch.setattr(RP, "_now", lambda: NOW); setting("FLEX_LOOKS_ON", "TRUE")
    def film(f, half, whole):
        for k in range(half + whole): core.store().append("Cost_Log", [{"ts": core.iso(NOW - dt.timedelta(hours=9)), "episode_id": f, "item": "gemini_flash", "provider": "google", "units": 1, "usd": .01, "inr": 1.2, "role": "paint_look:vision", "basis": "measured_flex" if k < half else "measured"}])
    film("F1", 1, 9); film("F2", 5, 5); RP.CACHE.clear(); assert M.flex_takes() == M.FLEX_TAKES
    film("F3", 9, 1); RP.CACHE.clear(); assert M.flex_takes() == pytest.approx(.5) and M.look_share() == pytest.approx(.75)


def test_a_look_at_a_page_books_itself_under_its_name(monkeypatch, no_files):
    names = []; monkeypatch.setattr(M, "ask_vision", lambda *a, **k: names.append(M.COST_AS.name) or {}); PB._ask(None, "s", "p", [], "E"); assert names == ["paint_look"]


# 7. one hand directs the whole film
def test_the_strong_director_takes_all_three_parts_of_a_usual_film(setting):
    setting("SCENE_DIRECTOR_ROLE", SD.STRONG); assert SD.MORE_MOST_INR == 90.0 and SD.THINK_USUAL == {True: 22400, False: 30400}
    assert len(SD._asks(96, 32)) == 3 and SD.strong_asks(96, 32) == 3 and SD.part_inr(True, 8) < SD.part_inr(True, 32) / 2      # the few scenes of a mend think less


# 8. the supervisor reads all scenes before a picture is paid
def test_ahead_of_its_turn_the_same_rupees_hold_twice_the_answer(monkeypatch):
    prompt = "x" * 96 * 1250; most = SUP.MOST_INR - SUP.LATER_INR; room = lambda: M.room_within("g", "gem_flash", SUP.order(), prompt, most, letters=SUP.LETTERS); whole = room()
    with M.half_only(): half = room()
    assert SUP.LETTERS == 4 and half > 8000 and half > 2 * whole and room() == whole


@pytest.mark.parametrize("refused", [False, True])
def test_it_is_asked_at_half_price_or_not_at_all_and_a_no_costs_nothing(monkeypatch, setting, refused):
    setting("FLEX_LOOKS_ON", "TRUE"); seen = []; monkeypatch.setattr(M, "last_call", lambda: {"usd": .05})
    def ask(role, prompt, **k):
        half = getattr(M._CALL, "half", None); seen.append((half is not None, k["max_tokens"], k["most_inr"]))
        if half is not None and refused: half.refused = True; raise RuntimeError("no half price now")
        return {"mends": [], "seen": [1, 96]}
    prompt = "x" * 96 * 1250; room = SUP.answer_room(SUP.order(), prompt, 96); CF._LINED["SCA"] = ["voiced", "directed", NOW]
    try: said, paid = SUP._first(ask, {"id": "SCA"}, SUP.order(), prompt, room, 96)
    finally: CF._LINED.clear()
    assert said["seen"] == [1, 96] and paid <= 11.0 and [s[0] for s in seen] == ([True, False] if refused else [True]) and all(s[2] == 11.0 for s in seen) and seen[0][1] >= room
    seen.clear(); SUP._first(ask, {"id": "SCB"}, SUP.order(), prompt, room, 96); assert seen == [(False, room, 11.0)]      # at its turn: as ever


def test_half_price_or_not_at_all_sends_nothing_at_the_full_price(monkeypatch, setting):
    setting("FLEX_LOOKS_ON", "FALSE"); monkeypatch.setattr(M, "_learn_door", lambda: None); monkeypatch.setattr(M.requests, "post", lambda *a, **k: (_ for _ in ()).throw(AssertionError("it was sent")))
    with M.half_only() as h:
        with pytest.raises(M.FlexRefused): M._gemini("gem_flash", "s", "p", 100, .2, False, True, episode="E")
    assert h.refused


# 10. more than one mending page
from tests.test_paintpage_1jan import made      # noqa: E402,F401

@pytest.mark.parametrize("bad, pages_, fields", [(3, 1, 3), (5, 1, 4), (10, 3, 10), (15, 3, 12)])
def test_up_to_three_mending_pages_and_none_for_a_single_picture(made, bad, pages_, fields):
    """Ten of its pictures miss their deed: three pages of four, what opens the film on the first."""
    from tests.test_ahead_1jan import NOW as _n      # noqa: F401
    from tests.test_paintpage_1jan import LINES
    left = [bad]
    def wrong(page, k, n):
        if not str(page).startswith("flow_0") or left[0] <= 0: return None
        left[0] -= 1; return "deed"
    _p, painted, bought, _eye = made(wrong, lines=LINES * 4, PAINT_PAGE="4"); M_ = [s for s in painted["sheets"] if s.get("mends")]
    told = [f["name"] for s in M_ for f in s["fields"] if f.get("again") and not f["name"].endswith(("_b", FP.THEN))]
    assert len(M_) == pages_ and [s["id"] for s in M_] == [f"mend_0{k}" for k in range(1, pages_ + 1)] and len(set(told)) == fields and all(s["ready"] for s in M_), (told, painted["mended"])
    at = {FP.field(s["n"]): s["n"] for s in painted["flow"]["scenes"]}; assert all(at[x] < at[y] for x in told[:4] for y in told[4:])


def test_the_look_counts_a_deed_as_missing_only_for_the_deed(monkeypatch, setting, no_files):
    setting("PAINTED_ON", "TRUE"); asked = []; PB._check_moment(list("abcd"), _page(), lambda s, p, *a, **k: asked.append(p) or {"ok": True, "wrong": [False] * 4}, "x")
    assert "never a colour or a small thing" in asked[0]
