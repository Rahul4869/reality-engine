"""A PAGE IS NOT PAINTED AGAIN FOR A MISSING PROP (2 Jan 2027). The first real film bought seven whole pages again, each because its look said no over a pose or a prop, while its list of wrong pictures named none.
What is missing goes to the film's one mending page. No key, no network: the painter and the eye are invented."""
import pytest

from tests.test_k30_faces import deed_run
from tests.test_paintpage_1jan import made, pages      # noqa: F401 (made is a fixture)
from whatifs import core, paintbuy as PB, paintpage as PG

T, F = True, False
# (what the look said, which pictures of four show their deed, what is missing): the seven, as the film's log has them, without the names
SEVEN = [("Fields 2, 5 and 6 miss key actions or positions.", [T, F, T, T], "gloves do not pull cloth ends apart"),
         ("Fields 1, 2, and 4 miss the required actions.", [F, F, T, F], "positions swapped; helmet not raised; no belt"),
         ("requested poses and actions are wrong in all four fields; background soldiers have noses", [F, F, F, F], "radio not held to lips"),
         ("Fields 2-4 miss key actions and props (radio at mouth, dumpster, steel boat).", [T, F, F, F], "kneeling behind kerb, radio at mouth"),
         ("Missing the orange and required poses/expressions across all four fields.", [F, F, F, F], "orange, black ice, sly narrowed eyes"),
         ("None of the four fields show the described scenes or objects.", [F, F, F, F], "large drop with street inside, face in shadow"),
         ("fields 1 and 3 miss the scripted action; field 2 crowd has noses", [F, T, F, T], "circle, dumpster, cloud, lunging reach")]


@pytest.fixture
def painted(setting): [setting(k, "TRUE") for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "FIRST_GO_ON", "WORLDS_ON", "POWER_LAW_ON", "PAINT_MEND_PAGE", "SCENE_RULES_ON")]


def said(fault, deed, what="", **k): return {"ok": False, "fault": fault, "wrong": [False] * 4, "deed": deed, "missing": ["" if x else what for x in deed], **k}


@pytest.mark.parametrize("k", range(7))
def test_each_of_the_seven_buys_nothing_again_and_stands_on_the_mending_page(tmp_path, monkeypatch, painted, k):
    fault, deed, what = SEVEN[k]; rec, orders, _a, _p = deed_run(tmp_path, monkeypatch, painted, [said(fault, deed, what)], name=f"SEVEN{k}")
    assert rec["ready"] and len(orders) == 1 and len(rec["fields"]) == 4, rec["fault"]
    assert len(rec["mend"]) == deed.count(False) and all(what in m["why"] and not m["lost"] for m in rec["mend"])


def test_a_page_with_three_of_four_broken_is_painted_again(tmp_path, monkeypatch, painted):
    bad = said("faces are broken", [T] * 4, wrong=[T, T, T, F]); rec, orders, _a, _p = deed_run(tmp_path, monkeypatch, painted, [bad, {}], name="THREE"); assert rec["ready"] and len(orders) == 2


def test_two_of_four_broken_go_to_the_mending_page(tmp_path, monkeypatch, painted):
    rec, orders, _a, _p = deed_run(tmp_path, monkeypatch, painted, [said("two faces are broken", [T] * 4, wrong=[T, F, T, F])], name="TWO")
    assert rec["ready"] and len(orders) == 1 and len(rec["fields"]) == 2 and [m["lost"] for m in rec["mend"]] == [True, True]


@pytest.mark.parametrize("more", [{"misread": ["child", "", "", ""]}, {"kids": [T, T, T, T]}])
def test_a_childs_face_is_never_waved_through(tmp_path, monkeypatch, painted, more):
    rec, orders, _a, _p = deed_run(tmp_path, monkeypatch, painted, [said(SEVEN[1][0], [T] * 4, **more), {}], name="CHILD" + next(iter(more)))
    assert len(orders) == 2 or (len(rec["fields"]) < 4 and any(m["lost"] for m in rec["mend"]))


@pytest.mark.parametrize("fault, orders_, left", [("a hand is broken", 1, 4), ("field 2 has an extra hand under the helmet", 1, 3), ("Ann is missing in field 3", 1, 3), ("fields 1 to 3 show melted faces", 2, 4)])
def test_what_its_words_call_broken_or_gone_counts_though_the_list_names_none(tmp_path, monkeypatch, painted, fault, orders_, left):
    """"a hand is broken" names no picture while the list says every one can be used: the page stays (804a93c4, a page is painted again only when its pictures cannot be used)."""
    rec, orders, _a, _p = deed_run(tmp_path, monkeypatch, painted, [said(fault, [T] * 4), {}], name="W" + str(len(fault))); assert rec["ready"] and (len(orders), len(rec["fields"])) == (orders_, left), rec["fault"]


@pytest.mark.parametrize("text, yes", [("Ann is missing in field 3", T), ("no Ann", T), ("without Bea", T), ("Ann missing", T), ("Ann is not holding the lever", F), ("missing Ann's belt", F), ("Ann misses the orange", F), ("Ann not raised on the steps", F), ("the lever is missing", F)])
def test_who_is_gone_is_told_from_what_is_not_done(text, yes): assert PB._missing_who(text, ["Ann", "Bea"]) is yes


def test_a_trial_page_of_six_without_a_wrong_picture_is_a_yes(made, monkeypatch):
    """Every second picture of it lacks a part of its deed and the look says no: the page's size is not the fault."""
    six = []
    def how(page, k, n):
        if n == 6 and not six: six.append(page)
        return "deed" if page in six and k % 2 else None
    real = PB._parsed
    def no(a):
        a = real(a)
        if isinstance(a, dict) and len(a.get("deed") or ()) == 6 and False in a["deed"]: a = {**a, "ok": False, "fault": "Fields 2, 4 and 6 miss key actions or positions."}
        return a
    monkeypatch.setattr(PB, "_parsed", no); p, painted, bought, _eye = made(how); t = next(s for s in pages(painted) if s.get("trial"))
    assert six and t["ready"] and core.S("PAINT_PAGE_SAID", str).startswith("6 yes") and not p.get("painted_twice") and len([b for b in bought if "mend" in b["file"]]) == 1


def test_missing_deeds_never_take_later_films_back_to_four(setting, monkeypatch):
    setting("PAINT_SHEET_KIND", PB.FINE_KIND); setting("PAINT_MEND_PAGE", "TRUE"); word = "6 yes SC1 " + core.iso(core.now_utc())
    for lost, kept in ((False, True), (True, False)):
        setting("PAINT_PAGE_SAID", word); S_ = [{"id": f"flow_0{i}", "layout": "page6", "ready": True, "fields": [{"name": f"x{i}{k}"} for k in range(6)], "mend": [{"name": f"y{i}{k}", "lost": lost} for k in range(4)]} for i in (1, 2, 3)]
        PG.mend({"id": "SC2"}, {"painted": {"sheets": S_, "flow": {"scenes": [], "people": []}}}); assert (core.S("PAINT_PAGE_SAID", str) == word) is kept
