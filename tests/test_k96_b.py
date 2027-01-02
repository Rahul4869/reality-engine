"""K96 points 2 and 5: one cut field of a first painting never buys a second sheet; a dark painting two scenes share is lightened once. No key, no network: the painter and the eye are invented."""
import collections, copy, os, shutil

import numpy as np
import pytest
from PIL import Image

from tests.test_flowplan_30dec import answer, film
from whatifs import flowplan as FP, ownshort as OS, paintbuy as PB, paintfilm as PF, sellers as SL

PEOPLE = [{"name": n, "called": f"the tall one {n}", "look": "tall, black hair", "clothes": "a long closed red coat"} for n in ("Ann", "Bob", "Cid", "Dee")]
SCENES = [{"n": n, "place": "the wheel room", "view": "whole bodies, from the left side", "who": ["Ann"], "first": f"Ann leans on the wheel. Scene {n}."} for n in (1, 2, 3, 4)]


def blacken(path, field, layout):
    """One field of a painting is nearly black: the cut refuses it."""
    cols, rows = PB.LAYOUTS[layout]; a = np.array(Image.open(path).convert("RGB")); h, w = a.shape[0] // rows, a.shape[1] // cols
    a[(field // cols) * h:(field // cols + 1) * h, (field % cols) * w:(field % cols + 1) * w] = 0; Image.fromarray(a).save(path)


def noise(path, seed):
    Image.fromarray(np.random.default_rng(seed).integers(40, 215, (27, 48, 3), np.uint8)).resize((1376, 768), Image.BICUBIC).save(path)


def figures(path, seed):
    """Four figures on a green ground; the head of the first runs out of the top of its field."""
    yy, xx = np.mgrid[0:768, 0:1376]; a = np.zeros((768, 1376, 3), np.uint8); a[:] = (0, 255, 0)
    for k in range(4):
        cx, cy = 344 + 688 * (k % 2), 192 + 384 * (k // 2) - (170 if k == 0 else 0)
        a[((xx - cx) / 110.0) ** 2 + ((yy - cy) / 140.0) ** 2 <= 1] = (120, 70, 60)
    Image.fromarray(a).save(path)


def sheet_of(which):
    if which == "figure":
        return {"id": "fig_ann", "kind": "figure", "ground": "green", "layout": "grid", "of": "Ann", "text": "Ann four times", "fields": [{"name": n} for n in ("front", "three", "side", "back")]}
    got = FP.cast_sheets(PEOPLE)[0] if which == "cast" else FP.scene_sheets(SCENES, PEOPLE, tall=which == "upright", **({} if which == "cast" else {"pre": "up_" if which == "upright" else "flow_"}))[0]
    return dict(got, text=FP.order(got))


@pytest.mark.parametrize("which", ["upright", "cast", "wide_no_mend_page", "figure"])
def test_one_cut_field_of_a_first_painting_costs_one_sheet_not_two(which, tmp_path, monkeypatch, setting):
    setting("PAINT_MEND_PAGE", "FALSE"); monkeypatch.setattr(PB, "_enlarge", lambda *a, **k: None); paid = []; fid = f"K96{which}".upper().replace("_", ""); sheet = sheet_of(which.split("_")[0]); names = [f["name"] for f in sheet["fields"]]
    def buy(kind, text, ep, path, refs=()):
        paid.append(kind)
        if which == "figure": figures(path, len(paid))
        else:
            noise(path, len(paid))
            if len(paid) == 1: blacken(path, 0, sheet["layout"])
    look = lambda *a, **k: {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 3, "wrong": [False] * 3}
    go = lambda job: PB.sheet_ready(fid, dict(sheet), str(tmp_path / job), buy=buy, pays=lambda need: True, look=look, paper={"id": fid})
    rec = go("one")
    assert len(paid) == 1, f"sheets paid: {len(paid)}"
    assert rec["ready"] and [f["name"] for f in rec["fields"]] == names[1:] and rec["cut"] == names[:1] and all(os.path.isfile(f["file"]) for f in rec["fields"]), rec["fault"]      # (a) the good ones are kept
    again = go("two"); assert len(paid) == 1 and [f["name"] for f in again["fields"]] == names[1:]      # a job killed after the purchase, on another machine: nothing is bought again


def test_two_cut_fields_are_still_painted_again_and_that_one_is_cut_with_all_its_fields(tmp_path, setting):
    setting("PAINT_MEND_PAGE", "FALSE"); paid = []; sheet = sheet_of("upright")
    def buy(kind, text, ep, path, refs=()):
        paid.append(kind); noise(path, len(paid))
        if len(paid) == 1: blacken(path, 0, "row"); blacken(path, 1, "row")
    rec = PB.sheet_ready("K96TWO", sheet, str(tmp_path), buy=buy, pays=lambda need: True, look=lambda *a, **k: {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4})
    assert len(paid) == 2 and len(rec["fields"]) == 4 and "cut" not in rec


def test_a_second_painting_for_the_eye_after_a_cut_field_is_cut_by_all_its_places(tmp_path, monkeypatch, setting):
    """The eye refuses what is left: the second painting has four pictures again, each under its own name."""
    setting("PAINT_MEND_PAGE", "FALSE"); paid = []; sheet = sheet_of("upright"); names = [f["name"] for f in sheet["fields"]]; said = [{"ok": False, "fault": "somebody else stands there"}, {"ok": True, "fault": ""}]
    def buy(kind, text, ep, path, refs=()):
        paid.append(kind); noise(path, len(paid))
        if len(paid) == 1: blacken(path, 1, "row")
    rec = PB.sheet_ready("K96EYE", sheet, str(tmp_path), buy=buy, pays=lambda need: True, look=lambda *a, **k: dict(said.pop(0)))
    assert len(paid) == 2 and rec["ready"] and [f["name"] for f in rec["fields"]] == names and "cut" not in rec


# ------------------------------------------------------------------ the wide film, its real road (paintfilm.prepare)
def long_film(tmp_path, monkeypatch, setting, cut, deed=None):
    """cut = (page, field) is nearly black in that page's first painting; deed = a page on which the eye misses the first picture's deed."""
    page = [""]; done = set(); monkeypatch.setattr(FP, "strongest", lambda scenes: [])      # the spare fields of a page show second choices here, not the deeds one beat later
    def look(prompt):
        n = 3 if cut[0] == page[0] else 4; out = {"ok": True, "fault": "", "faces": [[[.5, .4]]] * n, "wrong": [False] * n}
        if page[0] == deed and 'Also answer "deed"' in prompt: out.update(deed=[False] + [True] * (n - 1), missing=["his feet stand on the deck"] + [""] * (n - 1))
        return out
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt), looks=look); draw = SL.buy
    def buy(kind, text, ep, path, **k):
        draw(kind, text, ep, path, **k); page[0] = os.path.basename(path)[len("paint_flowfilm_"):-4]
        if page[0] == cut[0] and page[0] not in done: done.add(page[0]); blacken(path, cut[1], "grid")
    monkeypatch.setattr(SL, "buy", buy); painted = PF.prepare(p, script, v, wd)["painted"]; n = len(bought); PF.prepare(p, script, v, wd); assert len(bought) == n      # a second visit buys nothing
    return painted, bought


def pages_paid(bought): return collections.Counter(b["file"][len("paint_flowfilm_"):-4] for b in bought)


def shot_of(painted, n): return next(s["layers"][0]["place"] for s in painted["shots"] if s["n"] == n)


def test_a_cut_picture_with_a_second_view_of_its_scene_takes_it(tmp_path, monkeypatch, setting):
    painted, bought = long_film(tmp_path, monkeypatch, setting, ("flow_04", 0))      # (b): flow_s013 is cut, flow_s013_b is its other view
    assert set(pages_paid(bought).values()) == {1} and "mend_01" not in pages_paid(bought), pages_paid(bought)
    assert shot_of(painted, 13) == "flow_s013_b"


def test_no_page_is_bought_for_a_cut_picture_alone(tmp_path, monkeypatch, setting):
    painted, bought = long_film(tmp_path, monkeypatch, setting, ("flow_01", 1))
    assert len(bought) == 5 and "mend_01" not in pages_paid(bought), pages_paid(bought)
    assert shot_of(painted, 2) in ("flow_s001", "flow_s003") and len(painted["shots"]) == 14      # it begins from the nearest painting, no hold


def test_a_cut_picture_joins_the_mending_page_that_is_ordered_anyway(tmp_path, monkeypatch, setting):
    painted, bought = long_film(tmp_path, monkeypatch, setting, ("flow_01", 1), deed="flow_02")      # (c)
    mend = next(s for s in painted["sheets"] if s.get("mends")); names = [f["name"] for f in mend["fields"]]
    assert pages_paid(bought)["mend_01"] == 1 and pages_paid(bought)["flow_01"] == 1 and {"flow_s002", "flow_s005"} <= set(names), names
    assert shot_of(painted, 2) == "flow_s002"


def test_the_films_first_picture_alone_is_bought_by_itself(tmp_path, monkeypatch, setting):
    painted, bought = long_film(tmp_path, monkeypatch, setting, ("flow_01", 0))      # (d)
    mend = next(s for s in painted["sheets"] if s.get("mends")); names = [f["name"] for f in mend["fields"]]
    assert pages_paid(bought)["flow_01"] == 1 and len(bought) == 6 and names and all(n.startswith("flow_s001") for n in names), names
    assert shot_of(painted, 1) == "flow_s001"


# ------------------------------------------------------------------ the Short's upright pages, its real road (flowplan.short)
def upright(tmp_path, monkeypatch, setting, lent=(), refused=False):
    """The Short's first four scenes; the first picture of its upright page is nearly black; refused = the eye refuses the second; lent = wide views that are only borrowed."""
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt)); PF.prepare(p, script, v, wd); S_ = script["painted"]["shots"]; n = len(bought); draw = SL.buy
    for k in lent: S_[k]["flow"]["lent"] = S_[k + 1]["n"]
    def buy(kind, text, ep, path, **k):
        draw(kind, text, ep, path, **k)
        if os.path.basename(path).endswith("_up_01.png") and not any(b["file"].endswith("_up_01.png") for b in bought[n:-1]): blacken(path, 0, "row")
    monkeypatch.setattr(SL, "buy", buy)
    from whatifs import models as M
    def see(system, prompt, images, **k):
        m = 3 if len(bought) == n + 1 else 4
        return {"ok": True, "fault": "", "faces": [[[.5, .4]]] * m, "wrong": [refused and len(bought) == n + 1 and i == 0 for i in range(m)]}
    monkeypatch.setattr(M, "ask_vision", see)
    ups = lambda: [{"w": 1080, "h": 1920, "fps": 30, "secs": S_[k]["secs"], "at": k, "trim": {"skip": 0.0, "whole": S_[k]["secs"]}, "layers": [{"pic": "wide.png"}]} for k in range(4)]
    short = {"ep": "SHCUT"}; got, _lost = FP.short("FLOWFILM", script, short, ups(), wd, [], lambda: 0, lambda inr: True); first = [b["file"] for b in bought[n:]]
    FP.short("FLOWFILM", script, short, ups(), wd, [], lambda: 0, lambda inr: True); assert [b["file"] for b in bought[n:]] == first      # another try of the same Short buys nothing
    return got, first, bought[n:]


def test_a_short_keeps_the_wide_view_for_its_cut_picture_and_buys_one_page(tmp_path, monkeypatch, setting):
    got, paid, _b = upright(tmp_path, monkeypatch, setting)      # (a) and (b)
    assert paid == ["paint_shcut_up_01.png"], paid
    assert got[0]["layers"][0]["pic"] == "wide.png" and all(x["layers"][0]["pic"] != "wide.png" for x in got[1:])


def test_a_short_puts_its_cut_picture_on_the_page_it_orders_anyway(tmp_path, monkeypatch, setting):
    _got, paid, bought = upright(tmp_path, monkeypatch, setting, lent=(0,), refused=True)      # (c): one picture refused by the eye, one cut with only a borrowed wide view
    assert paid == ["paint_shcut_up_01.png", "paint_shcut_up_again.png"] and "Scene 1." in bought[1]["text"] and "Scene 2." in bought[1]["text"], paid


@pytest.mark.parametrize("k, pages", [(0, 2), (1, 1)])
def test_a_short_buys_its_first_picture_alone_only_when_there_is_no_other_view(k, pages, tmp_path, monkeypatch, setting):
    got, paid, bought = upright(tmp_path, monkeypatch, setting, lent=(k,))      # (d); k=1: a borrowed view elsewhere changes nothing, the first has its own
    assert len(paid) == pages, paid
    if pages == 2: assert "Scene 1." in bought[1]["text"] and "Scene 2." not in bought[1]["text"] and got[0]["layers"][0]["pic"] != "wide.png"


# ------------------------------------------------------------------ a Short of its own (ownshort.paint)
def test_a_short_of_its_own_buys_no_picture_again_for_a_cut_one(tmp_path, monkeypatch, setting):
    for field in (0, 1):      # K97: its page is painted again only when it is broken or dangerous; what its field cut off is used as it is
        p, script, v, wd, bought = film(tmp_path / str(field), monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt)); PF.prepare(p, script, v, wd); n = len(bought); draw = SL.buy; hit = []
        def buy(kind, text, ep, path, refs=()):
            draw(kind, text, ep, path, refs=refs)
            if not hit: hit.append(1); blacken(path, field, "row6")
        from whatifs import models as M
        monkeypatch.setattr(OS, "fits", lambda *a: True); monkeypatch.setattr(M, "ask_vision", lambda *a, **k: {"ok": True, "fault": ""})
        st = {}; one = dict(script, painted={"flow": script["painted"]["flow"]}); ep = f"OWNCUT{field}"
        fields = OS.paint(ep, one, str(tmp_path / str(field) / "own"), st, lambda: None, buy=buy); paid = [b["file"] for b in bought[n:]]
        usual = len(one["painted"]["sheets"])
        assert hit and len(paid) == usual and {"flow_s001", "flow_s002"} <= set(fields), (paid, sorted(fields))
        OS.paint(ep, one, str(tmp_path / str(field) / "own2"), st, lambda: None, buy=buy); assert len(bought) == n + len(paid)


# ------------------------------------------------------------------ point 5: a dark painting two scenes share
def test_a_dark_painting_two_scenes_share_is_lightened_once_also_by_a_later_job(tmp_path, monkeypatch, setting):
    from tests import test_madegood_30dec as MG
    dark = {"weak": [{"n": n, "why": "too dark to read on a phone", "shows": ""} for n in (1, 3)], "strongest": 5}
    p, script, v, wd, _bought = MG.flowing(tmp_path, monkeypatch, setting, MG.Eye(answer=dark)); painted = script["painted"]
    first, third = (next(s for s in painted["shots"] if s["n"] == n) for n in (1, 3)); name = first["layers"][0]["place"]; third["layers"] = [{"place": name}]; third["flow"]["lent"] = 1; PF._dump(p, script, wd)
    rel = painted["fields"][name]["pic"]; once = np.array(Image.open(os.path.join(wd, rel)).point([round(255 * (i / 255.0) ** 0.75) for i in range(256)] * 3 + list(range(256))))
    before, job = copy.deepcopy(script), copy.deepcopy({k: x for k, x in p.items() if not k.startswith("early")})
    asked = []; real = MG.EL()._lift; monkeypatch.setattr(MG.EL(), "_lift", lambda *a: asked.append(a[3]) or real(*a))
    MG.EL().step(p, script, v, wd); assert asked == [name, name]
    assert np.array_equal(np.array(Image.open(os.path.join(wd, rel))), once), "lightened more than once"
    other = str(tmp_path / "other"); shutil.copytree(wd, other); os.remove(os.path.join(other, rel))      # another machine, another job: the file comes from the store with its mark
    MG.EL().step(job, before, v, other); assert asked == [name] * 4
    assert np.array_equal(np.array(Image.open(os.path.join(other, rel))), once), "lightened again by a later job"
