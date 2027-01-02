"""PAINTED PEOPLE WHO ACT (2 Jan 2027, whatifs/acting.py): the director's acts, the action pages, their money, the played scene, the phone's version and our own Short. No key, no network, no machine; everybody here is invented."""
import json, os

import cv2, numpy as np, pytest

from tests import test_flowplan_30dec as W
from whatifs import acting as AC, actpage as AP, core, flowplan as FP, ownmove as OM, paintalive as PA, paintbuy as PB, paintfilm as PF, paintpage as PG, tellkind as TK

NORA = {"name": "Nora", "called": "the tall woman in the red coat", "look": "about thirty, tall, long black hair", "clothes": "a long closed red felt coat, grey trousers, black boots"}


@pytest.fixture
def ours(setting, monkeypatch):
    setting("MOVERS", "own"); setting("ACTING_ON", "TRUE"); setting("ACT_PAGES_MOST", "8")


def page(action, bad=0):
    """A page as the painter sends it: the guide's own bodies in red on white, 16:9, the first `bad` of them missing."""
    g = cv2.imread(AP.guide(action)); cut = AP._cut_cells(g, [4, 2]); out = np.full((1024, 2048, 3), 255, np.uint8)
    for i, (_rgba, m) in enumerate(cut):
        if i >= bad: y, x = i // 4 * 512, i % 4 * 512; out[y:y + 512, x:x + 512][m > 0] = (40, 40, 190)
    return cv2.copyMakeBorder(out, 64, 64, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))


def act(r, does="slip_fall", who="Nora", **more): w = r["words"].split(); return {"who": who, "does": does, "on": w[1], "until": w[-1], "looks": "right", "at": "right", "size": "whole", **more}


def director(acts, asked=None):
    def ask(role, prompt, step="", system="", **k):
        if asked is not None: asked.append(system)
        d = W.answer(prompt); rows = {x["n"]: x for x in (json.loads(q) for q in prompt[prompt.rindex("\nSCENES\n") + 8:].splitlines() if q.startswith("{"))}
        for s in d["scenes"]:
            s["who"] = ["Nora"]; s["first"] = f"Nora stands wide at the great wheel. Scene {s['n']}."; s["goes"] = s["goes"][:1]
            if a := acts(rows[s["n"]]): s["acts"] = a; s["empty"] = f"The bare wheel room, its wet floor free. Scene {s['n']}."
        return d
    return ask


def film(tmp_path, monkeypatch, setting, acts, bad=lambda n, action: 0, asked=None, lines=None):
    """W.film with a painter who paints action pages too; bad(n, action) = how many drawings of its n-th action page are missing."""
    p, script, v, wd, bought = W.film(tmp_path, monkeypatch, setting, director(acts, asked), lines=lines or W.LINES * 4)
    from whatifs import comicfilm as CF, sellers as SL
    monkeypatch.setattr(CF, "SECONDS", (10.0, 900.0)); plain = SL.buy; pages = []
    def buy(kind, text, ep, path, refs=(), **k):
        out = plain(kind, text, ep, path, refs=refs, **k)
        if "guide page" in text:
            action = next(os.path.basename(r)[6:-4] for r in map(str, refs) if os.path.basename(r).startswith("guide_")); pages.append((action, kind, [os.path.basename(str(r)) for r in refs], text)); cv2.imwrite(path, page(action, bad(len(pages), action)))
        return out
    monkeypatch.setattr(SL, "buy", buy); return p, script, v, wd, bought, pages


# ------------------------------------------------------------------ the director
def test_the_director_is_asked_for_acts_only_where_people_act(tmp_path, monkeypatch, setting, ours):
    said = []; p, script, v, wd, _b, _p = film(tmp_path, monkeypatch, setting, lambda r: [], asked=said); PF.prepare(p, script, v, wd)
    assert any("ACTING. Our painted people really move" in s for s in said) and all(a in said[0] for a in AC.library())
    told = AC.say(); assert "(to us)" in told and told.index("SEEN HALF") > told.index("SEEN WHOLE") and len(told) < 4200


def read(acts, secs=6.0, spoken=None, who=("Nora",)):
    s = {"n": 1, "t0": 10.0, "t1": 10.0 + secs, "secs": secs}; spoken = spoken or [("He", 0.0), ("ran", .5), ("over", 1.2), ("the", 1.6), ("ice", 2.4), ("and", 3.0), ("fell", 3.4), ("down", 4.0)]; spoken = [(w, 10.0 + t) for w, t in spoken]
    return AC.read({"acts": acts, "empty": "The ice."}, s, spoken, list(who), {"nora": ["Nora"], "tim": ["Tim"]}, FP._second)


def test_an_act_lies_on_the_film_clock_and_what_is_unknown_falls_away(ours):
    got = read([{"who": "Nora", "does": "run", "on": "ran"}, {"who": "Nora", "does": "slip fall", "on": "fell", "until": "down", "looks": "left"}, {"who": "Nora", "does": "fly"}, {"who": "Nobody", "does": "run"}])
    assert [(a["does"], a["looks"]) for a in got["acts"]] == [("run", "right"), ("slip_fall", "left")] and abs(got["acts"][1]["t0"] - 13.4) < .3 and got["empty"] == "The ice."
    assert read([{"who": "Nora", "does": "stands", "why": "she only listens"}]) == {} and read("nonsense") == {}


def test_nobody_is_small_unless_the_scene_says_why_and_a_run_alone_is_no_scene(ours):
    size = lambda **k: read([{"who": "Nora", "does": "throw", "on": "ran", **k}])["acts"][0]["size"]
    assert size(size="far") == "whole" and size(size="near") == "near" and size(small="lost in snow") == "small" and AC.SIZES["whole"] >= AC.NEAR > AC.SIZES["small"]
    assert read([{"who": "Nora", "does": "run", "on": "He"}]) == {} and read([{"who": "Nora", "does": "run", "on": "He"}], secs=3.0)["acts"]
    assert [a["does"] for a in read([{"who": "Nora", "does": "run", "on": "He"}, {"who": "Nora", "does": "point", "on": "fell"}, {"who": "Nora", "does": "slip_fall", "on": "fell"}])["acts"]] == ["run", "slip_fall"]      # whole and half are not one body


def test_the_times_are_never_equal_and_the_hit_stands_longest(ours):
    for k, e in AC.library().items():
        hold, hit = AC.times(k, e); assert len(hold) == 8 and min(hold) >= 1 and (hit is None or hold[hit] == max(hold) == 12)
    assert AC.times("run", AC.library()["run"])[0] == [3, 2, 2, 3, 3, 2, 2, 3] and AC.times("slap_table", AC.library()["slap_table"])[0][3:6] == [9, 2, 12]
    a, track, hit = AC._track("run", AC.library()["run"], [True] * 8, 0, 2, 180, 30, until=3.0); assert a + len(track) == 90 and len(track) == 2 * 20 and hit is None      # two rounds, and they end where the fall begins
    a, track, hit = AC._track("slip_fall", AC.library()["slip_fall"], [True] * 7 + [False], 1.0, 3, 180, 30); assert a == 30 and hit == 44 and track[-1][0] == 6      # a bad drawing: its neighbour stands


# ------------------------------------------------------------------ the pages and their money
def test_one_page_serves_three_scenes_and_their_places_are_painted_empty(tmp_path, monkeypatch, setting, ours):
    p, script, v, wd, bought, pages = film(tmp_path, monkeypatch, setting, lambda r: [act(r)] if r["n"] in (2, 4, 6) else []); got = PF.prepare(p, script, v, wd); painted = got["painted"]
    assert len(pages) == 1 and pages[0][:2] == ("slip_fall", "pic_google_wide2k") and pages[0][2][0] == "guide_slip_fall.png" and len(pages[0][2]) == 2
    text = pages[0][3]; assert "carries and wears exactly this, in all eight, nothing else: a long closed red felt coat" in text and TK.PERSON in text and "bare grey bodies" in text
    played = {s["n"] for s in painted["flow"]["scenes"] if s.get("stage")}; assert played == {2, 4, 6}
    fields = {f["name"]: f for sh in painted["sheets"] for f in sh["fields"]}; assert "Scene 2" in fields[FP.field(2)]["text"] and "stands wide" not in fields[FP.field(2)]["text"] and "stands wide" in fields[FP.field(3)]["text"]
    order = next(b["text"] for b in bought if "The bare wheel room" in b["text"]); assert "Not in it: the tall woman in the red coat" in order
    shots = painted["shots"]; assert all(shots[n - 1]["flow"]["stage"][0]["page"].endswith(".png") for n in played) and "stage" not in shots[0]["flow"]
    n = len(bought); assert PF.prepare(p, got, v, wd) and len(bought) == n      # nothing is bought twice


def test_a_bad_page_is_mended_once_then_the_scene_is_painted_as_before(tmp_path, monkeypatch, setting, ours):
    one = lambda r: [act(r)] if r["n"] == 2 else []
    p, script, v, wd, _b, pages = film(tmp_path, monkeypatch, setting, one, bad=lambda n, a: 4 if n == 1 else 2); got = PF.prepare(p, script, v, wd); assert len(pages) == 2 and got["painted"]["flow"]["scenes"][1].get("stage")      # six good drawings are enough


def test_a_page_that_stays_bad_gives_the_scene_its_people_back(tmp_path, monkeypatch, setting, ours):
    p, script, v, wd, bought, pages = film(tmp_path, monkeypatch, setting, lambda r: [act(r)] if r["n"] == 2 else [], bad=lambda n, a: 5); got = PF.prepare(p, script, v, wd); painted = got["painted"]
    assert len(pages) == 2 and not painted["flow"]["scenes"][1].get("stage") and len(painted["shots"]) == len(painted["flow"]["scenes"])
    f = next(f for sh in painted["sheets"] for f in sh["fields"] if f["name"] == FP.field(2)); assert "stands wide" in f["text"] and "plays" not in f and not any("The bare wheel room" in b["text"] for b in bought)


def test_no_more_orders_than_without_acting(ours, setting):
    for secs in (300, 525, 700):
        n = round(secs / FP.lengths()[1]); two = FP.second_poses(secs); k = AC.most(n, secs, two, 99); setting("ACTING_ON", "FALSE"); old = round(secs / FP.lengths()[1]); before = -(-(old + min(FP.second_poses(secs), old // 2)) // PG.per()); setting("ACTING_ON", "TRUE")
        assert 0 < k <= 8 and -(-(n + two) // PG.per()) + k <= before + 1, (secs, k)
    assert AC.most(70, 525, 10, 0) == 0; setting("ACT_PAGES_MOST", "0"); assert AC.most(70, 525, 10, 9) == 0


def test_the_film_stop_gives_up_the_pages_never_the_film(tmp_path, monkeypatch, setting, ours):
    from whatifs import comicfilm as CF
    p, script, v, wd, bought, pages = film(tmp_path, monkeypatch, setting, lambda r: [act(r)] if r["n"] == 2 else []); real = PB.buy_sheet
    def buy(fid, sheet, *a, **k):
        if sheet.get("flow") == "act": return None
        return real(fid, sheet, *a, **k)
    monkeypatch.setattr(PB, "buy_sheet", buy); got = PF.prepare(p, script, v, wd); assert not pages and len(got["painted"]["shots"]) == len(got["painted"]["flow"]["scenes"]) and not any(s.get("stage") for s in got["painted"]["flow"]["scenes"])


def test_off_is_the_film_of_before(tmp_path, monkeypatch, setting):
    setting("MOVERS", "own"); setting("ACTING_ON", "FALSE"); said = []; p, script, v, wd, bought, pages = film(tmp_path, monkeypatch, setting, lambda r: [act(r)], asked=said); got = PF.prepare(p, script, v, wd)
    assert not pages and not any("ACTING." in s for s in said) and not any(k in s for s in got["painted"]["flow"]["scenes"] for k in ("acts", "plays", "stage", "empty")) and FP.lengths() == (4.0, 5.6, 6.5, 7.0)


# ------------------------------------------------------------------ the played scene
def plan(tmp_path, acts, secs=4.0, place=None):
    wd = str(tmp_path); cv2.imwrite(os.path.join(wd, "place.png"), place if place is not None else np.full((540, 960, 3), (150, 170, 160), np.uint8))
    for a in acts: a["page"] = f"{a['does']}.png"; cv2.imwrite(os.path.join(wd, "raw.png"), page(a["does"])); AC.page_of(os.path.join(wd, "raw.png"), os.path.join(wd, a["page"]))
    return {"pic": "place.png", "act": acts, "secs": secs, "shots": [], "recipe": "act"}, wd


def red(f): m = (f[:, :, 2].astype(int) - f[:, :, 1] > 60); ys, xs = np.where(m); return (0, 0, 0, 0) if len(ys) < 50 else (xs.min(), ys.min(), xs.max(), ys.max())


@pytest.mark.parametrize("w,h", [(640, 360), (360, 640)])
def test_a_run_comes_in_and_falls_near_us_wide_and_upright(tmp_path, ours, w, h):
    P, wd = plan(tmp_path, [{"who": "Nora", "does": "run", "t0": 0, "t1": 2, "looks": "right", "at": "middle", "size": "whole"}, {"who": "Nora", "does": "slip_fall", "t0": 1.6, "t1": 3, "looks": "right", "at": "middle", "size": "whole"}]); rep = {}; F = list(AC.frames(P, wd, w, h, 30, rep))
    assert len(F) == 120 and all(f.shape == (h, w, 3) for f in F) and rep["marks"] == [{"t": 2.07, "kind": "fall"}]
    a, b, c = red(F[2]), red(F[46]), red(F[110]); assert a == (0, 0, 0, 0) and .55 * h < b[3] - b[1] < .95 * h and c[3] - c[1] < .5 * (b[3] - b[1]) and c[0] > 0 and c[2] < w      # from outside; near us; then down, and in the picture
    still = np.abs(F[100].astype(int) - F[101]).mean(); assert still < 3      # after the fall only the camera moves


def test_a_half_figure_fills_the_height_and_looks_left_when_told(tmp_path, ours):
    P, wd = plan(tmp_path, [{"who": "Nora", "does": "slap_table", "t0": .5, "t1": 2, "looks": "left", "at": "middle", "size": "whole"}], 3.0); rep = {}; F = list(AC.frames(P, wd, 640, 360, 30, rep)); a = red(F[40]); assert a[3] >= 356 and a[3] - a[1] > .8 * 360 and rep["marks"][0]["kind"] == "blow"
    P["act"][0]["looks"] = "right"; b = red(list(AC.frames(P, wd, 640, 360, 30))[40]); assert b[2] - 320 > 320 - b[0] and 320 - a[0] > a[2] - 320


def test_the_machines_draw_it_and_a_page_painted_anew_is_drawn_anew(tmp_path, ours):
    P, wd = plan(tmp_path, [{"who": "Nora", "does": "slap_table", "t0": .2, "t1": 1.4, "looks": "right", "at": "middle", "size": "whole"}], 1.6); out = str(tmp_path / "o.mp4"); rep = AC.draw(P, wd, out, 320, 180, 24); assert os.path.getsize(out) > 1000 and rep["marks"]
    q = cv2.VideoCapture(out); assert abs(q.get(cv2.CAP_PROP_FRAME_COUNT) - 1.6 * 24) <= 1
    jobs = lambda: [{"key": "k1", "first": os.path.join(wd, "place.png"), "secs": 1.6, "tall": False, "scene": {}, "act": [{**P["act"][0], "page": os.path.join(wd, "slap_table.png")}]}]; one = OM.sign(jobs()[0]); open(os.path.join(wd, "slap_table.png"), "ab").write(b"x"); assert OM.sign(jobs()[0]) != one
    got = OM.planned(jobs(), str(tmp_path / "d")) if OM.planned.__code__.co_argcount < 3 else OM.planned(jobs(), {}, str(tmp_path / "d")); got = list(got.values())[0]; assert got["recipe"] == "act" and os.path.isfile(tmp_path / "d" / got["act"][0]["page"]) and not got["shots"]


def test_a_view_of_a_played_scene_carries_its_acts_wide_and_upright(tmp_path, monkeypatch, setting, ours):
    p, script, v, wd, _b, _p = film(tmp_path, monkeypatch, setting, lambda r: [act(r)] if r["n"] == 2 else []); got = PF.prepare(p, script, v, wd); painted = got["painted"]; shot = painted["shots"][1]
    j = AC.job(shot, {"secs": shot["secs"]}, wd, painted["fields"]); assert j["first"].endswith(os.path.basename(painted["fields"][FP.field(2)]["pic"])) and 0 <= j["act"][0]["t0"] < shot["secs"] and os.path.isfile(j["act"][0]["page"]) and AC.job(painted["shots"][0], {"secs": 5}, wd, painted["fields"]) is None
    ups = [{"at": k} for k in range(len(painted["shots"]))]; assert FP._played(ups, painted["shots"]) == {1} and 1 not in [i for i, _P, _s in FP._tall_scenes(ups, painted["shots"])] if hasattr(FP, "_tall_scenes") else True      # its Short paints nothing anew for it


def test_the_library_is_whole_and_every_action_has_its_page(ours):
    lib = AC.library(); assert len(lib) >= 24 and all(os.path.isfile(AP.guide(k)) and len(e["hold"]) == len(e["travel"]) == 8 for k, e in lib.items())
    cut, wrong = AC.drawings(cv2.imread(AP.guide("run")), "run"); assert all(c is not None for c in cut) and not any(wrong)


def test_one_look_in_every_order_and_no_real_face(ours):
    for t in (TK.LOOK, TK.LOOK_LOVE): assert "no skin texture" in t and "Every face, near or far, is drawn in this same hand" in t and "painted colour and light" not in t
    from whatifs import loudcover as LC, paintplan as PP
    assert TK.DRAWN in LC.OURS and "no skin texture" in PP.PAINT_STYLE and core.DEFAULTS["ACT_PAGES_MOST"][0] == "8"
