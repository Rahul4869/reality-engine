"""K92: the Short with a story of its own is moved by our own program, as a film's phone version: no clip, no machine. Offline; the K64 file's stand-ins, the sellers, the drawing machines and the look are fakes."""
import json, os, shutil

import cv2, numpy as np, pytest
from tests.test_k64_31dec import NOW, setup  # noqa: F401
from tests.test_ownfilm_2jan import READS
from whatifs import builds as BLD, comicfilm as CF, core, governor as G, models as M, ownfilm as OF, ownmove as OM, ownshort as OWN, paintalive as PA, scenecut as SC


def never(what): return lambda *a, **k: pytest.fail(f"{what} was asked")


def _draw(desk, d, names):
    """A drawing machine's fake: the painting itself, moving, for the scene's seconds; `desk.bare` = so many come out as a camera over a still painting."""
    for n in names:
        plan = json.load(open(os.path.join(d, n + ".json"), encoding="utf-8")); bare = desk.bare > 0; desk.bare -= bare; desk.drawn.append(n)
        im = cv2.resize(cv2.imread(os.path.join(d, plan["pic"])), (360, 640)); q = cv2.VideoWriter(os.path.join(d, n + ".mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24, (360, 640))
        for f in range(round((float(plan["secs"]) + .1) * 24)): q.write(np.roll(im, 4 * f, axis=1))
        q.release(); cv2.imwrite(os.path.join(d, n + ".jpg"), np.zeros((20, 160, 3), np.uint8)); yield n, {"marks": [], **({"bare": True} if bare else {})}


def world(tmp_path, monkeypatch, setting, mover="own"):
    """-> the K64 world with 'own', and a desk: the six drawing machines of ownmove.yml, which bring nothing until `desk.home` is set."""
    bought = setup(tmp_path, monkeypatch, setting)
    for k, x in {"OWN_SHORTS_MOVER": mover, "OWN_MOVE_ON": "TRUE", "LOOK_FIRST_ON": "TRUE"}.items(): setting(k, x)      # as shipped
    desk = type("Desk", (), {})(); desk.bought = bought; desk.home, desk.bare, desk.started, desk.drawn, desk.looks, desk.jobs = False, 0, [], [], [], []
    def draw(d, names): yield from _draw(desk, d, names)
    def dispatch(workflow, inputs, ref="main"):
        desk.started.append((workflow, dict(inputs)))
        if desk.home:
            for k in range(OM.MACHINES): OM.part(inputs["film"], k, draw=draw)      # the workflow's own step, its matrix of six
        return True
    seller = M.ask_vision
    def vision(system, prompt, pics, **k):      # K97: one look a page says what is wrong with it and where everything is
        if "SCENES\n" in prompt: desk.looks.append(k.get("episode")); return {**READS(prompt, pics), "broken": False, "dangerous": False}
        return seller(system, prompt, pics, **k)
    monkeypatch.setattr(M, "ask_vision", vision)
    real = OM.planned
    monkeypatch.setattr(BLD, "dispatch", dispatch); monkeypatch.setattr(OM, "missing", lambda: []); monkeypatch.setattr(OM, "wait_most", lambda: 0); monkeypatch.setattr(OM, "HERE_MOST", 0)
    monkeypatch.setattr(PA, "_ask_one", never("a second look at the paintings")); monkeypatch.setattr(OM, "planned", lambda jobs, *a: desk.jobs.extend(jobs) or real(jobs, *a))
    for mod, name in ((PA, "phone"), (PA, "month_usd_left"), (OWN, "heygen_move"), (OWN, "prove"), (OWN, "_heygen_usd")): monkeypatch.setattr(mod, name, never(name))
    return desk


def visit(): return OWN.run(NOW, rehearse=True, vision=lambda *a, **k: {"weak": [], "broken": False, "dangerous": False})
def paid(ep, item): return sum(1 for r in core.store().rows("Cost_Log") if str(r.get("episode_id", "")).split("|")[0] == ep and r.get("item") == item)
def new_machine(ep): shutil.rmtree(os.path.join(OWN.WORK, "ownshort", ep))      # a later job starts with an empty disk


def test_the_whole_road_two_visits_the_drawing_not_home_at_the_first(tmp_path, monkeypatch, setting):
    desk = world(tmp_path, monkeypatch, setting)
    first = visit(); ep = first["id"]
    assert not first["ok"] and "moves" in first["waits"] and not first.get("path")
    assert OWN.state()["now"]["tries"] == 0 and not OWN.state()["made"]      # waiting is no try of it
    assert desk.started == [("ownmove.yml", {"film": ep})] and desk.jobs and all(j["tall"] and j["scene"]["words"] for j in desk.jobs)      # its voice goes with every scene
    sheets, voices, looks = len(desk.bought), paid(ep, "voice"), len(desk.looks)
    assert sheets and voices and looks
    new_machine(ep); desk.home = True
    for k in range(OM.MACHINES): OM.part(ep, k, draw=lambda d, names: _draw(desk, d, names))
    out = visit()
    assert out.get("path") and os.path.isfile(out["path"]), out
    assert (len(desk.bought), paid(ep, "voice"), len(desk.looks)) == (sheets, voices, looks)      # nothing painted, spoken or looked at twice
    assert out["ok"] and not OWN.state()["made"][-1].get("failed") and CF._spent(ep) <= OWN.stop_inr() + 1e-6
    assert not any("heygen" in str(b["kind"]) or "clip" in str(b["kind"]) for b in desk.bought)
    assert CF.current() is None and not CF.papers()      # it is no film: nothing of it stands among the films' papers


def test_a_broken_drawing_is_drawn_again_never_painted_again(tmp_path, monkeypatch, setting):
    desk = world(tmp_path, monkeypatch, setting); desk.home, desk.bare = True, 1
    first = visit(); ep = first["id"]
    assert "waits" in first and not first.get("path") and OWN.state()["now"]["tries"] == 0
    sheets, scenes, before = len(desk.bought), len(set(desk.drawn)), list(desk.drawn)
    new_machine(ep); out = visit()
    assert out.get("path"), out
    assert len(desk.bought) == sheets and len(desk.drawn) == len(before) + 1 and scenes == len(before)      # one scene drawn anew


def test_the_price_counts_no_clip_and_asks_no_seller_or_machine(monkeypatch, setting):
    for name in ("by_machine", "month_usd_left", "month_inr", "looks_inr"): monkeypatch.setattr(PA, name, never(name))
    monkeypatch.setattr(OWN, "_heygen_usd", never("HeyGen's price"))
    lines = OWN.price_lines()
    assert len(lines) == 8 and not any(w for w, _x in lines if "clip" in w or "machine" in w or "HeyGen" in w)
    assert OWN.price_inr() == pytest.approx(sum(x for _w, x in lines), abs=.02) and OWN.stop_inr() == pytest.approx(1.4 * OWN.price_inr(), abs=.01)
    assert OWN._films_still_need(NOW)[1] == 0.0


@pytest.mark.parametrize("cell, means", [("", "own"), ("own", "own"), ("  OWN ", "own"), ("anything", "own"), ("heygen", "heygen"), ("machine", "machine")])
def test_the_cell_empty_or_unknown_means_own(setting, cell, means):
    setting("OWN_SHORTS_MOVER", cell); assert OWN.mover() == means


def test_it_ships_own_and_an_older_sheet_is_moved_once():
    from whatifs import cellmoves as CM
    assert core.DEFAULTS["OWN_SHORTS_MOVER"][0] == "own" and "heygen" in CM.OLD_STANDARDS["OWN_SHORTS_MOVER"]
    assert core.DEFAULTS["OWN_SHORTS_ON"][0] == "FALSE" and core.DEFAULTS["OWN_SHORTS_INR_MONTH"][0] == "0"


def test_an_own_short_is_begun_only_when_no_film_and_no_films_short_waits(monkeypatch, setting):
    for k, x in {"STORY_ON": "TRUE", "COMIC_ON": "TRUE", "OWN_SHORTS_INR_MONTH": "100000"}.items(): setting(k, x)
    for name in ("current", "_owed"): monkeypatch.setattr(CF, name, lambda: None)
    monkeypatch.setattr(CF, "due", lambda now=None, hand=False: ""); monkeypatch.setattr(SC, "due", lambda now=None, but=(): "")
    assert OWN.films_first(NOW) == ""
    for mod, name, value, says in ((CF, "due", "film", "long film"), (CF, "due", "send", "long film"), (CF, "current", {"id": "SC1"}, "long film"), (CF, "_owed", ({}, {}), "long film"), (SC, "due", "SC1", "film's Short")):
        m = pytest.MonkeyPatch(); m.setattr(mod, name, lambda *a, **k: value)
        try: ok, why = OWN.may_begin(NOW)
        finally: m.undo()
        assert not ok and says in why, (name, why)


def test_films_and_their_shorts_are_as_before_whatever_the_own_mover_says(setting, monkeypatch):
    """The own Short's cell touches no film: the month's plan, a film's Short's price and its phone road answer the same."""
    from whatifs import flowplan as FP
    for k, x in {"STORY_ON": "TRUE", "COMIC_ON": "TRUE"}.items(): setting(k, x)
    seen = []
    monkeypatch.setattr(OF, "phone", lambda p, ups, script, wd, keep, fits, v=None, ask=None, **k: seen.append((p["ep"], v)) or 1.0); monkeypatch.setattr(PA, "_alone", lambda: True); monkeypatch.setattr(PA, "on", lambda: True)
    def films():
        PA.phone({"ep": "SHORT1"}, [], {}, "", lambda: None, lambda inr: True, voice="v")
        return (G.comic_month(NOW), G.long_price(), CF.week_most(NOW), FP.short_inr(), G.film_short_inr(), SC.limit())
    got = []
    for mover in ("heygen", "machine", "own"):
        setting("OWN_SHORTS_MOVER", mover); got.append(films())
    assert got[0] == got[1] == got[2] and seen == [("SHORT1", "v")] * 3
    CF._keep({"id": "OS1", "step": "own"}); CF._keep({"id": "SC1", "step": "speaking"})
    assert [d["id"] for _r, d in CF.papers()] == ["SC1"]      # a film's paper is kept as before; an own Short leaves none
