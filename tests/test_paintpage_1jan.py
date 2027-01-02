"""SIX PICTURES ON A PAINTED PAGE AND ONE MENDING PAGE A FILM (1 Jan 2027; whatifs/paintpage.py). No key, no network: the painter, the eye and everybody in the pictures are invented."""
import os, re

import pytest

from tests.test_flowplan_30dec import LINES, answer, film
from whatifs import comicfilm as CF, core, flowplan as FP, paintbuy as PB, paintfilm as PF, paintpage as PG, samplekinds as SK, sellers as SL


def ask(role, prompt, step="", **k): return answer(prompt)


class Eye:
    """Looks at each page: bad = {words of a picture's order: "wrong" or "deed"}; a picture is judged by the field it stands in. seen = how many pictures each look had."""
    def __init__(self, bad=()): self.bad, self.seen, self.page = bad if callable(bad) else lambda page, k, n: dict(bad).get((page, k)), [], None
    def __call__(self, prompt):
        n = int(m[1]) if (m := re.search(r"The (\d+) (?:pictures|fields) are the fields", prompt)) else 4; self.seen.append(n)
        how = [self.bad(self.page, k, n) for k in range(n)]
        return {"ok": True, "fault": "somebody else stands there" if "wrong" in how else "", "faces": [[[.5, .4]]] * n, "wrong": [x == "wrong" for x in how], "deed": [x != "deed" for x in how], "missing": ["his feet stand on the deck" if x == "deed" else "" for x in how]}


@pytest.fixture
def made(tmp_path, monkeypatch, setting):
    def go(bad=(), said="", lines=LINES * 3, kind=PB.FINE_KIND, down=(), **cells):
        eye = Eye(bad); p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask, lines=lines, looks=eye); setting("PAINT_SHEET_KIND", kind); setting("PAINT_PAGE_SAID", said)
        for k, x in cells.items(): setting(k, x)
        from whatifs import paintletters as LT, setfilm as SF
        monkeypatch.setattr(PB, "_enlarge", lambda *a, **k: None); monkeypatch.setattr(LT, "clean_sheet", lambda *a, **k: False); monkeypatch.setattr(PF, "_dump", lambda *a, **k: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)      # writing big pictures took nine tenths of the test
        draw = SL.buy
        def buy(kind, text, ep, path, **k):
            eye.page = re.sub(r"^paint_flowfilm_|\.png$", "", os.path.basename(path))
            if kind in down: raise RuntimeError("the seller is down")
            return draw(kind, text, ep, path, **k)
        monkeypatch.setattr(SL, "buy", buy); go.again = lambda: PF.prepare(p, script, v, wd); got = PF.prepare(p, script, v, wd); return p, got["painted"], bought, eye
    return go


pages = lambda painted, pre="flow_0": [s for s in painted["sheets"] if s["id"].startswith(("flow_0", "flow_1", "flow_2")) and s["flow"] == "wide"]
kinds = lambda bought: [b["kind"] for b in bought]


# ------------------------------------------------------------------ the trial inside a film
def test_the_first_film_tries_one_page_of_six_after_its_first_minute_and_goes_on_with_six(made):
    p, painted, bought, eye = made(); P = pages(painted); first = [s for s in P if s["layout"] == "grid" and not s.get("trial")]; at = next(k for k, s in enumerate(P) if s.get("trial"))
    opens = {FP.field(s["n"]) for s in painted["flow"]["scenes"] if s["t0"] < 60}
    assert at and all(s["layout"] == "grid" for s in P[:at]) and opens <= {f["name"] for s in P[:at] for f in s["fields"]}      # its first minute is painted as ever
    assert P[at]["layout"] == "page6" and len(P[at]["fields"]) == 6 and all(s.get("ready") for s in P) and not any(s.get("waits") for s in P)
    assert core.S("PAINT_PAGE_SAID", str).startswith("6 yes FLOWFILM") and PG.per() == 6 and len(painted["fields"]) >= len(painted["flow"]["scenes"]) and first
    assert kinds(bought)[1:3] == ["pic_gpt_wide_4x"] * 2 and "pic_gpt_wide_6" in kinds(bought)      # its first two pages at the finer level


def test_nothing_behind_the_trial_page_is_bought_before_its_answer(made, monkeypatch):
    order = []; real = PG.settle; monkeypatch.setattr(PG, "settle", lambda p, s: (order.append(("settle", [x["id"] for x in s["painted"]["sheets"] if x.get("waits") and "ready" in x])), real(p, s))[1])
    made(lines=LINES * 4); assert order[0] == ("settle", []) and len(order) >= 2


@pytest.mark.parametrize("bad, goes", [(1, True), (2, False)])
def test_a_trial_page_with_more_than_one_wrong_picture_leaves_this_film_and_the_next_with_four(made, bad, goes):
    p, painted, bought, _eye = made(trial_only(bad), lines=LINES * 4)
    P = pages(painted); later = [s for s in P if int(s["id"][5:]) > int(next(s for s in P if s.get("trial"))["id"][5:])]
    assert core.S("PAINT_PAGE_SAID", str).startswith("6 yes" if goes else "6 no") and all(s.get("ready") for s in P) and later and ({s["layout"] for s in later} == {"grid"}) is not goes
    names = [f["name"] for s in P for f in s["fields"]]; assert len(names) == len(set(names)) and len([b for b in bought if "mend" in b["file"]]) == 1      # laid anew in fours nothing is lost and nothing twice


def trial_only(bad):
    """Wrong pictures on whichever page of six is looked at first."""
    six = []
    def how(page, k, n):
        if n == 6 and not six: six.append(page)
        return "wrong" if page in six and k < bad else None
    return how


def test_a_later_film_lies_on_six_from_its_first_page_and_a_no_means_four(made):
    _p, painted, bought, _eye = made(said="6 yes SC1 2027-01-05"); P = pages(painted); assert P[0]["layout"] == "page6" and not any(s.get("trial") or s.get("waits") for s in P) and kinds(bought)[1:3] == ["pic_gpt_wide_6x"] * 2
    assert "one picture of six equal fields, three above and three below" in bought[1]["text"] and "field 5 (bottom middle)" in bought[1]["text"] and all(len(b["text"]) <= 8000 for b in bought)


def test_after_a_no_every_page_has_four(made):
    _p, painted, _b, _eye = made(said="6 no SC1 2027-01-05"); assert {s["layout"] for s in pages(painted)} == {"grid"}


@pytest.mark.parametrize("cells", [{"PAINT_PAGE": "4"}, {"kind": PB.KIND}, {"PAINT_PAGE": "7"}])
def test_the_way_back_and_the_other_painter_have_four_on_a_page(made, cells):
    _p, painted, _b, _eye = made(said="6 yes SC1 2027-01-05", **cells); assert {s["layout"] for s in pages(painted)} == {"grid"}


# ------------------------------------------------------------------ the painter of the large page is down
def test_a_large_page_that_is_not_delivered_is_ordered_in_fours(made):
    p, painted, bought, _eye = made(said="6 yes SC1 2027-01-05", down=("pic_gpt_wide_6", "pic_gpt_wide_6x")); P = pages(painted)
    assert {s["layout"] for s in P} == {"grid"} and all(s.get("ready") for s in P) and {FP.field(s["n"]) for s in painted["flow"]["scenes"]} <= set(painted["fields"])


# ------------------------------------------------------------------ the one mending page
def test_wrong_pictures_are_painted_once_more_together_and_no_page_twice(made):
    p, painted, bought, _eye = made({("flow_02", 1): "wrong", ("flow_01", 3): "deed", ("flow_03", 0): "deed"}, said="6 yes SC1 2027-01-05")
    mend, = [s for s in painted["sheets"] if s.get("mends")]; files = [b["file"] for b in bought]; assert len(files) == len(set(files)) and files[-1] == "paint_flowfilm_mend_01.png" and mend["ready"] and mend["layout"] == "grid"      # three pictures: a page of four
    text = bought[-1]["text"]; assert text.count("In the last painting this was wrong") == 4 and "his feet stand on the deck" in text and "somebody else stands there" in text
    made_ = {f["name"] for f in mend["fields"] if not f["name"].endswith(("_b", FP.THEN))}; assert len(made_) == 3 and all("mend_01" in painted["fields"][n]["pic"] for n in made_)      # and they stand in the film
    assert not p.get("painted_twice") and painted["mended"] == 3


def test_a_mended_picture_that_misses_its_deed_again_leaves_the_first_one(made):
    _p, painted, _b, _eye = made({("flow_01", 3): "deed", ("mend_01", 0): "deed"}, said="6 yes SC1 2027-01-05"); name = pages(painted)[0]["fields"][3]["name"]
    assert "flow_01" in painted["fields"][name]["pic"]


def test_more_wrong_pictures_than_a_page_holds_mend_the_first_minute_and_what_is_gone_first(made):
    bad = {(f"flow_{k:02d}", j): "wrong" if j else "deed" for k in range(1, 5) for j in range(2)}; _p, painted, bought, _eye = made(bad, said="6 yes SC1 2027-01-05", lines=LINES * 3)
    mend, *more = [s for s in painted["sheets"] if s.get("mends")]; assert len(mend["fields"]) == 6 and mend["layout"] == "page6" and painted["mended"] >= 7 and len(more) == (painted["mended"] >= 8)      # 2 Jan 2027: two or more that are left over get a page of their own
    first = {f["name"] for s in pages(painted)[:2] for f in s["fields"]}; assert len([b for b in bought if "mend" in b["file"]]) == 1 + len(more) and first


def test_a_film_without_a_wrong_picture_has_no_mending_page(made): assert not [b for b in made(said="6 yes SC1 2027-01-05")[2] if "mend" in b["file"]]


def test_without_its_cell_a_page_is_painted_again_as_before(made):
    p, _painted, bought, _eye = made({("flow_01", 0): "deed"}, said="6 yes SC1 2027-01-05", PAINT_MEND_PAGE="FALSE"); assert [b["file"] for b in bought].count("paint_flowfilm_flow_01.png") == 2 and p["painted_twice"]


def test_a_film_begun_before_this_change_is_finished_as_it_was_laid(made, setting):
    """Half of its pages are home, the rest was never asked: they stay pages of four and nothing that is paid is asked for again."""
    p, painted, bought, _eye = made(PAINT_PAGE="4", PAINT_MEND_PAGE="FALSE", PAINT_LEVEL_FIRST="high"); P = pages(painted); left = [s["id"] for s in P[-2:]]; painted.pop("mended", None); p.pop("painted_twice", None)
    for s in P[-2:]:
        for f in s["fields"]: painted["fields"].pop(f["name"], None)
        s.pop("ready")
    del bought[:]; setting("PAINT_PAGE", "6"); setting("PAINT_PAGE_SAID", "6 yes SC1 2027-01-05"); setting("PAINT_MEND_PAGE", "TRUE"); setting("PAINT_LEVEL_FIRST", "xhigh"); painted = made.again()["painted"]
    assert [s["id"] for s in pages(painted)] == [s["id"] for s in P] and all(s["ready"] and s["layout"] == "grid" for s in pages(painted)) and {b["kind"] for b in bought} <= {PB.FINE_KIND} and all(any(x in b["file"] for x in left) for b in bought)


# ------------------------------------------------------------------ the money
def test_a_film_of_six_costs_less_and_each_page_asks_its_own_price(setting):
    setting("PAINT_SHEETS_MAX", core.DEFAULTS["PAINT_SHEETS_MAX"][0]); setting("PAINT_SHEET_KIND", PB.FINE_KIND); setting("PAINT_PAGE_SAID", "6 yes SC1 2027-01-05"); six = FP.pages_inr(108)
    setting("PAINT_PAGE", "4"); four = FP.pages_inr(108); setting("PAINT_MEND_PAGE", "FALSE"); setting("PAINT_LEVEL_FIRST", "high"); before = FP.pages_inr(108); assert before - six > 95 and six < four < before
    assert PB.kind_of({"layout": "page6"}) == "pic_gpt_wide_6" and PB.kind_of({"layout": "page6", "level": "xhigh"}) == "pic_gpt_wide_6x" and PB.kind_of({"layout": "grid", "level": "xhigh"}) == "pic_gpt_wide_4x" and PB.kind_of({"layout": "grid"}) == PB.FINE_KIND == PB.kind_of(None)
    for k in ("pic_gpt_wide_4x", "pic_gpt_wide_6", "pic_gpt_wide_6x", "pic_gpt_wide_9"):
        body = SK.BODY[k]("words", None, [(b"x", "image/png")], None, 1, None); w, h = body["image_size"]["width"], body["image_size"]["height"]
        assert w % 16 == h % 16 == 0 and w <= 3840 and w * h <= 8294400 and w <= 3 * h and SK.KINDS[k]["model"] == SK.KINDS[PB.FINE_KIND]["model"] and SK.text_most(k) >= SK.text_most(PB.FINE_KIND)
    a, b = SK.BODY["pic_gpt_wide_6"]("w", None, [], None, 1, None)["image_size"], SK.BODY[PB.FINE_KIND]("w", None, [], None, 1, None)["image_size"]; assert SK.text_most("pic_gpt_wide_6") / 6 == SK.text_most(PB.FINE_KIND) / 4; assert (a["width"] / 3, a["height"] / 2) == (b["width"] / 2, b["height"] / 2)      # each picture exactly as large as today


# ------------------------------------------------------------------ 1 Jan 2027: no person stands in the trial's road
@pytest.mark.parametrize("word, n", [("6 no SC1 2026-12-20T05:00:00Z", 6), ("6 no SC1 {today}", 4), ("6 yes SC1 2026-12-20T05:00:00Z", 6)])
def test_a_no_is_asked_again_by_itself_after_a_week_and_a_yes_stands(setting, monkeypatch, word, n):
    """Nobody has to empty the cell: a week after a no the next film tries one page again."""
    setting("PAINT_SHEET_KIND", PB.FINE_KIND); setting("PAINT_PAGE_SAID", word.replace("{today}", core.iso(core.now_utc()))); scenes = [{"n": k, "t0": 5.0 * k} for k in range(40)]
    monkeypatch.setattr(FP, "scene_sheets", lambda s, people, power=None, pages=(), after=0, second=None: [{"of": k} for k in pages]); pages = PG.lay(scenes, []); trial = [s for s in pages if s.get("trial")]; assert bool(trial) is (word.startswith("6 no") and n == 6) and PG.per() == (6 if "yes" in word else 4)


@pytest.mark.parametrize("said, layout", [("6 yes SC1 {today}", "page6"), ("6 no SC1 {today}", "grid")])
def test_a_film_directed_before_the_trial_is_laid_by_its_answer_when_its_painting_begins(made, setting, monkeypatch, said, layout):
    """Films are directed far ahead: each was laid as the one that tries the larger page, and each would have tried it anew."""
    real = FP.begin
    def begin(p, script, *a, **k):
        out = real(p, script, *a, **k)
        if not script["painted"].get("page_laid"): assert any(s.get("trial") for s in script["painted"]["sheets"]); setting("PAINT_PAGE_SAID", said.replace("{today}", core.iso(core.now_utc())))
        return out
    monkeypatch.setattr(FP, "begin", begin); _p, painted, bought, _eye = made(lines=LINES * 4); P = pages(painted)
    assert P and P[0]["layout"] == layout and not any(s.get("trial") or s.get("waits") for s in P) and all(s.get("ready") for s in P) and core.S("PAINT_PAGE_SAID", str).split()[2] == "SC1"
    names = [f["name"] for s in P for f in s["fields"] if not f["name"].endswith(("_b", FP.THEN))]; assert sorted(names) == sorted({FP.field(s["n"]) for s in painted["flow"]["scenes"]} & set(names)) and len(bought) == len({b["file"] for b in bought})


def test_one_bad_trial_page_does_not_take_back_a_yes(setting):
    """Two films try at once: the later page's fault goes to its mending page, the yes stands (a whole film that is bad still takes it back: mend)."""
    setting("PAINT_SHEET_KIND", PB.FINE_KIND); setting("PAINT_PAGE_SAID", word := "6 yes SC1 " + core.iso(core.now_utc())); sheet = {"id": "flow_04", "layout": "page6", "trial": 6, "ready": True, "mend": [{"name": "a", "lost": True}, {"name": "b", "lost": True}], "fields": []}
    assert PG.settle({"id": "SC2"}, {"painted": {"sheets": [sheet]}}) is False and core.S("PAINT_PAGE_SAID", str) == word and sheet["judged"]
