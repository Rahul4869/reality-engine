"""K33 e: the look for the deed paints a sheet again once, across jobs, and a film at most a third of its scene sheets, the great scenes first. See docs/CURRENT/SYSTEM.md."""
import collections, os, re
from whatifs import comicfilm as CF, flowplan as FP, paintbuy as PB, paintfilm as PF, sellers as SL
from tests.test_flowplan_30dec import LINES, answer, film
from tests.test_k30_faces import painted, sheets_of      # noqa: F401 (painted is a fixture)
import pytest


@pytest.fixture(autouse=True)
def as_before(setting): setting("PAINT_MEND_PAGE", "FALSE")      # 1 Jan 2027: these tests pin the second painting of a whole page; the one mending page has its own (tests/test_paintpage_1jan.py)


class Killed(BaseException):
    """A job stopped from outside: nothing in the program catches it."""


def misses(prompt):
    """A look that finds everything right but the deed of the first field, on every painting it is shown."""
    out = {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4}
    if 'Also answer "deed"' in prompt: out.update(deed=[False, True, True, True], missing=["his feet stand on the deck", "", "", ""])
    return out


def ask(role, prompt, step="", **k): return answer(prompt)


def scene_sheets(script): return [s for s in script["painted"]["sheets"] if s["flow"] == "wide"]


def paintings(bought):
    """How often each scene sheet was painted: {sheet id: paintings}."""
    return collections.Counter(m[1] for b in bought if (m := re.fullmatch(r"paint_flowfilm_(flow_\d+)\.png", b["file"])))


def great(script):
    big = {s["n"] for s in script["painted"]["flow"]["scenes"] if any(script["lines"][i - 1].get(k) for i in s["lines"] for k in ("climax", "strike"))}
    return [s["id"] for s in scene_sheets(script) if any(f["name"] in {FP.field(n) for n in big} for f in s["fields"])]


def long_film(tmp_path, monkeypatch, setting, marks=()):
    made = film(tmp_path, monkeypatch, setting, ask, lines=LINES * 3, looks=misses)
    for i, mark in marks: made[1]["lines"][i][mark] = True
    return made


def test_a_film_paints_a_third_of_its_scene_sheets_again_the_great_ones_first(tmp_path, monkeypatch, setting):
    p, script, v, wd, bought = long_film(tmp_path, monkeypatch, setting, marks=((31, "climax"), (34, "strike")))
    got = PF.prepare(p, script, v, wd); sheets = scene_sheets(got); again = [s for s, k in paintings(bought).items() if k > 1]
    most = len(sheets) // 3; big = great(got)
    assert len(sheets) >= 6 and 1 <= len(big) <= most and all(i > "flow_02" for i in big), (len(sheets), big)      # the great ones come late in the film: the earlier ones must not use up their share
    assert max(paintings(bought).values()) == 2 and len(again) == most and set(big) <= set(again), (again, big, most)
    assert all(s.get("ready") and len(s["fields"]) == 4 for s in sheets) and sum(x == "deed" for x in p["painted_twice"].values()) == most      # nothing is thrown away; the count stands on the film's paper


def test_under_two_great_marks_or_none_the_share_goes_in_the_films_order(tmp_path, monkeypatch, setting):
    p, script, v, wd, bought = long_film(tmp_path, monkeypatch, setting)
    got = PF.prepare(p, script, v, wd); sheets = scene_sheets(got); again = sorted(s for s, k in paintings(bought).items() if k > 1)
    assert again == [s["id"] for s in sheets][:len(sheets) // 3] and all(s.get("ready") for s in sheets), again


def test_half_price_orders_over_many_jobs_stay_inside_the_share(tmp_path, monkeypatch, setting):
    p, script, v, wd, bought = long_film(tmp_path, monkeypatch, setting, marks=((34, "strike"),))
    setting("PICTURE_HALF_PRICE_ON", "TRUE"); ordered, draw = {}, SL.buy
    def later(kind, text, ep, path, name="", refs=(), slot="", p=None, before_full=None, **k):
        if slot not in ordered:
            ordered[slot] = text; raise SL.PictureLater(slot)
        draw(kind, text, ep, path, refs=refs)
    monkeypatch.setattr(SL, "picture_later", later); monkeypatch.setattr(SL, "picture_later_on", lambda *a, **k: True)
    monkeypatch.setattr(SL, "pic_later_active", lambda *a, **k: True); monkeypatch.setattr(SL, "pic_known", lambda slot: slot in ordered); monkeypatch.setattr(SL, "pic_declined", lambda slot: False)
    for _job in range(12):
        try: got = PF.prepare(p, script, v, wd); break
        except SL.PictureLater: pass
    sheets = scene_sheets(got); second = sorted(s.split("|")[2] for s in ordered if s.endswith("|1") and "cast" not in s)
    assert second and len(second) == len(sheets) // 3 and set(great(got)) <= set(second) and all(s.get("ready") for s in sheets), (second, len(sheets))


# ------------------------------------------------------------------ one sheet, many jobs
def one_sheet(tmp_path, fid, job, p, looks, pictures, buy_dies=0):
    """One job over one scene sheet on a machine of its own: looks = what each look answers in turn (None = the job is killed there)."""
    import numpy as np
    from PIL import Image
    def buy(kind, text, ep, path, refs=()):
        pictures.append(None)
        if len(pictures) == buy_dies: raise Killed()
        a = np.random.default_rng(len(pictures)).integers(40, 215, (27, 48, 3), np.uint8); Image.fromarray(a).resize((1376, 768), Image.BICUBIC).save(path); pictures[-1] = open(path, "rb").read()
    def look(system, prompt, images, **k):
        deed = looks.pop(0)
        if deed is None: raise Killed()
        return {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4, "deed": deed, "missing": ["" if x else "his feet stand on the deck" for x in deed]}
    wide = sheets_of("")[1]
    return PB.sheet_ready(fid, dict(wide, text=FP.order(wide)), str(tmp_path / job), buy=buy, pays=lambda need: True, look=look, paper=p)


def test_a_job_killed_over_the_second_paintings_look_never_buys_a_third(tmp_path, monkeypatch, painted):
    monkeypatch.setattr(PB, "_images", lambda f: []); p, pictures = {"id": "DEEDKILL"}, []
    try: one_sheet(tmp_path, "DEEDKILL", "one", p, [[True, False, True, True], None], pictures)
    except Killed: pass
    rec = one_sheet(tmp_path, "DEEDKILL", "two", p, [[False, False, True, True]], pictures)
    assert len(pictures) == 2 and rec["ready"] and open(rec["sheet_file"], "rb").read() == pictures[0], (len(pictures), rec["fault"])      # the better of the two, and the film goes on


def test_a_job_killed_over_the_second_purchase_keeps_the_first_painting(tmp_path, monkeypatch, setting):
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask, looks=misses); draw = SL.buy
    def dies(kind, text, ep, path, refs=(), **k):
        if os.path.basename(path) == "paint_flowfilm_flow_01.png" and paintings(bought)["flow_01"] == 1: raise Killed()
        draw(kind, text, ep, path, refs=refs)
    monkeypatch.setattr(SL, "buy", dies)
    try: PF.prepare(p, script, v, wd)
    except Killed: pass
    assert p["out"] == "paint-flow_01"
    monkeypatch.setattr(SL, "buy", draw); got = PF.prepare(p, script, v, wd); first = scene_sheets(got)[0]
    assert first["id"] == "flow_01" and first.get("ready") and paintings(bought)["flow_01"] == 1 and "flow_01" not in (p.get("painted_lost") or []), (first.get("fault"), paintings(bought), p.get("painted_lost"))


def test_a_second_painting_that_was_never_billed_is_not_counted(tmp_path, monkeypatch, painted):
    monkeypatch.setattr(PB, "_images", lambda f: []); p, pictures = {"id": "DEEDDOWN", "deed_most": 1, "deed_first": []}, []
    import numpy as np
    from PIL import Image
    def buy(kind, text, ep, path, refs=()):
        pictures.append(1)
        if len(pictures) > 1: raise RuntimeError("the seller is down - nothing billed")
        Image.fromarray(np.random.default_rng(1).integers(40, 215, (27, 48, 3), np.uint8)).resize((1376, 768), Image.BICUBIC).save(path)
    wide = sheets_of("")[1]
    rec = PB.sheet_ready("DEEDDOWN", dict(wide, text=FP.order(wide)), str(tmp_path / "w"), buy=buy, pays=lambda need: True, look=lambda *a, **k: misses('Also answer "deed"'), paper=p)
    assert rec["ready"] and not p.get("painted_twice"), (rec["fault"], p)


def test_an_upright_sheet_of_the_short_is_painted_again_once_over_all_its_tries(tmp_path, monkeypatch, setting):
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd); S_ = script["painted"]["shots"]; n = len(bought)
    from whatifs import models as M
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: {"ok": False, "fault": "a hand is broken", "faces": [[[.5, .4]]] * 4, "wrong": [True] * 4})
    ups = lambda: [{"w": 1080, "h": 1920, "fps": 30, "secs": S_[1]["secs"], "at": 1, "trim": {"skip": 0.0, "whole": S_[1]["secs"]}, "layers": [{"pic": "wide.png"}]}]
    short = {"ep": "SHTWICE"}
    for _job in range(3): FP.short("FLOWFILM", script, short, ups(), wd, [], lambda: 0, lambda inr: True)
    assert len(bought) == n + 2, [b["file"] for b in bought[n:]]


# ------------------------------------------------------------------ f: the same work in another place
def test_the_director_is_told_that_the_same_work_elsewhere_is_another_person():
    people = next(l for l in FP.ORDER.splitlines() if l.startswith("PEOPLE."))
    assert ("Whoever does the same work in another place is another person: the captain of a second ship, the guard of the next gate has his own name, face and clothes." in people) and "A stranger tells any two of them apart" in people
