"""PAINTED PEOPLE WHO ACT (2 Jan 2027, whatifs/acting.py): the director's acts, the action pages, their money, the played scene, the phone's version and our own Short. No key, no network, no machine; everybody here is invented."""
import json, os

import cv2, numpy as np, pytest

from tests import test_flowplan_30dec as W
from whatifs import acting as AC, actpage as AP, core, flowplan as FP, ownmove as OM, paintalive as PA, paintbuy as PB, paintfilm as PF, paintpage as PG, tellkind as TK

NORA = {"name": "Nora", "called": "the tall woman in the red coat", "look": "about thirty, tall, long black hair", "clothes": "a long closed red felt coat, grey trousers, black boots"}


@pytest.fixture
def ours(setting, monkeypatch):
    setting("MOVERS", "own"); setting("ACTING_ON", "TRUE"); setting("ACT_PAGES_MOST", "16")


def page(action, bad=0):
    """A page as the painter sends it: the guide's own bodies in red on white, 16:9, the first `bad` of them missing."""
    g = cv2.imread(AP.guide(action)); cut = AP._cut_cells(g, [4, 2]); out = np.full((1024, 2048, 3), 255, np.uint8)
    for i, (_rgba, m) in enumerate(cut):
        if i >= bad: y, x = i // 4 * 512, i % 4 * 512; out[y:y + 512, x:x + 512][m > 0] = (40, 40, 190)
    return cv2.copyMakeBorder(out, 64, 64, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))


FROM, TO = "She stands drawn back low, both hands behind her shoulder", "Both hands have struck the wheel, arms straight, the head down between them"


def words_page(bad=0, ground=(90, 125, 80)):
    """A page from words: eight red bodies on green, not quite on a grid, the first `bad` of them missing."""
    g = cv2.imread(AP.guide("slip_fall")); cut = AP._cut_cells(g, [4, 2]); out = np.full((1152, 2048, 3), ground, np.uint8)
    for i, (_rgba, m) in enumerate(cut):
        if i >= bad: y, x = i // 4 * 560 + 20 + 7 * (i % 3), i % 4 * 512 - (i % 2) * 6 + 6; out[y:y + 512, x:x + 500][m[:, :500] > 0] = (40, 40, 190)
    return out


def beats(r, who="Nora", how="strong", **more): w = r["words"].split(); return {"who": who, "how": how, "goes": "to us", "at": "middle", "from": FROM, "to": TO, "on": w[len(w) // 2], "like": "none", **more}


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
        elif "eight drawings in two rows" in text:
            pages.append(("own", kind, [os.path.basename(str(r)) for r in refs], text)); cv2.imwrite(path, words_page(bad(len(pages), "own")))
        return out
    monkeypatch.setattr(SL, "buy", buy); return p, script, v, wd, bought, pages


# ------------------------------------------------------------------ the director
def test_the_director_is_asked_for_acts_only_where_people_act(tmp_path, monkeypatch, setting, ours):
    said = []; p, script, v, wd, _b, _p = film(tmp_path, monkeypatch, setting, lambda r: [], asked=said); PF.prepare(p, script, v, wd)
    assert any("ACTING. Our painted people really act" in s and "FACTS. Nothing in the film may contradict itself" in s for s in said) and "slap_table" in said[0]
    told = AC.say(); assert "straight at us" in told and told.index("NEAR:") > told.index("STRONG:") and len(told) < 4200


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
    a, track, hit = AC._track("slip_fall", AC.library()["slip_fall"], [True] * 7 + [False], 1.0, 3, 180, 30); assert a == 30 and hit == 38 and track[-1][0] == 6      # a bad drawing: its neighbour stands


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
        assert 0 < k <= 16 and -(-(n + two) // PG.per()) + k <= before + AC.MORE + 1, (secs, k)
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
    assert len(F) == 120 and all(f.shape == (h, w, 3) for f in F) and rep["marks"][0]["kind"] == "fall" and 1.7 < rep["marks"][0]["t"] < 2.3
    a, b, c = red(F[2]), red(F[46]), red(F[110]); assert a == (0, 0, 0, 0) and .4 * h < b[3] - b[1] < .95 * h and c[3] - c[1] < .5 * (b[3] - b[1]) and c[0] > 0 and c[2] < w      # from outside; near us; then down, and in the picture
    still = np.abs(F[100].astype(int) - F[101]).mean(); assert still < 3      # after the fall only the camera moves


def test_a_half_figure_fills_the_height_and_looks_left_when_told(tmp_path, ours):
    P, wd = plan(tmp_path, [{"who": "Nora", "does": "slap_table", "t0": .5, "t1": 2, "looks": "left", "at": "middle", "size": "whole"}], 3.0); rep = {}; F = list(AC.frames(P, wd, 640, 360, 30, rep)); a = red(F[40]); assert a[3] >= 340 and a[3] - a[1] > .65 * 360 and rep["marks"][0]["kind"] == "blow"
    P["act"][0]["looks"] = "right"; b = red(list(AC.frames(P, wd, 640, 360, 30))[40]); assert b[2] - 320 > 320 - b[0] and 320 - a[0] > a[2] - 320


def test_a_played_scene_that_did_not_fit_together_is_shown_near(tmp_path, ours):
    P, wd = plan(tmp_path, [{"who": "Nora", "does": "slip_fall", "t0": .4, "t1": 2, "looks": "right", "at": "middle", "size": "whole"}], 2.5); far = red(list(AC.frames(P, wd, 640, 360, 30))[3]); near = red(list(AC.frames({**P, "near": True}, wd, 640, 360, 30))[3]); assert near[3] - near[1] > 1.2 * (far[3] - far[1]) or near[3] >= 358
    assert near[0] < 320 < near[2] and near[1] < 200


def test_the_machines_draw_it_and_a_page_painted_anew_is_drawn_anew(tmp_path, ours):
    P, wd = plan(tmp_path, [{"who": "Nora", "does": "slap_table", "t0": .2, "t1": 2.4, "looks": "right", "at": "middle", "size": "whole"}], 2.6); out = str(tmp_path / "o.mp4"); rep = AC.draw(P, wd, out, 320, 180, 24); assert os.path.getsize(out) > 1000 and rep["marks"]
    q = cv2.VideoCapture(out); assert abs(q.get(cv2.CAP_PROP_FRAME_COUNT) - 2.6 * 24) <= 1
    jobs = lambda: [{"key": "k1", "first": os.path.join(wd, "place.png"), "secs": 1.6, "tall": False, "scene": {}, "act": [{**P["act"][0], "page": os.path.join(wd, "slap_table.png")}]}]; one = OM.sign(jobs()[0]); open(os.path.join(wd, "slap_table.png"), "ab").write(b"x"); assert OM.sign(jobs()[0]) != one
    os.makedirs(tmp_path / "d", exist_ok=True); got = OM.planned(jobs(), str(tmp_path / "d")); got = list(got.values())[0]; assert got["recipe"] == "act" and os.path.isfile(tmp_path / "d" / got["act"][0]["page"]) and not got["shots"]


def test_a_view_of_a_played_scene_carries_its_acts_wide_and_upright(tmp_path, monkeypatch, setting, ours):
    p, script, v, wd, _b, _p = film(tmp_path, monkeypatch, setting, lambda r: [act(r)] if r["n"] == 2 else []); got = PF.prepare(p, script, v, wd); painted = got["painted"]; shot = painted["shots"][1]
    j = AC.job(shot, {"secs": shot["secs"]}, wd, painted["fields"]); assert j["first"].endswith(os.path.basename(painted["fields"][FP.field(2)]["pic"])) and 0 <= j["act"][0]["t0"] < shot["secs"] and os.path.isfile(j["act"][0]["page"]) and AC.job(painted["shots"][0], {"secs": 5}, wd, painted["fields"]) is None
    ups = [{"at": k} for k in range(len(painted["shots"]))]; assert FP._played(ups, painted["shots"]) == {1}       # its Short paints nothing anew for it


def test_a_reel_begins_with_its_strongest_act_and_adds_nothing(monkeypatch):
    from whatifs import paintalive as PAL, paintcut as PC, scenecut as SC
    monkeypatch.setattr(AC, "on", lambda: True); act_ = lambda t, **m: {"who": "Nora", "does": "own", "how": "strong", "goes": "us", "t0": t - 1, "t1": t + 2, "beats": [{"do": "x", "t": t}], **m}
    shots = [{"n": k + 1, "t0": 6.0 * k, "t1": 6.0 * k + 6, "secs": 6.0, "flow": {"stage": s} if s else {}} for k, s in enumerate([[], [act_(9.0, how="near")], [act_(15.0)], [act_(21.0, turn=True)], [act_(40.0)]])]; plans = [{"layers": [{"flow": str(k)}], "secs": 6.0} for k in range(5)]
    monkeypatch.setattr("whatifs.paintfilm.shot_times", lambda *a: [(s["t0"], s["t1"]) for s in shots]); monkeypatch.setattr(PC, "_entries", lambda p, k: [p[k]]); monkeypatch.setattr(PC, "upright", lambda p, s, f, a, b, folder=None: [{**p[a], "at": a}]); monkeypatch.setattr(PAL, "upright", lambda u, s: u); monkeypatch.setattr(SC, "pieces", lambda v, c: [(c["t0"], c["t1"], c["t1"] - c["t0"])])
    script = {"painted": {"shots": shots, "plans": plans, "fields": {}}}; c = {"t0": 0.0, "t1": 24.0}; out = SC.painted_cut(script, {}, c); assert [x["at"] for x in out] == [3, 0, 1, 2, 3] and abs(sum(x["secs"] for x in out) - 24) < .05      # as long as its sound
    assert abs(out[0]["trim"]["skip"] - 2.25) < .01 and out[0]["secs"] == 1.2 and "at" not in out[0]["trim"] and PAL.name_of(out[0]) != PAL.name_of(out[4]) and abs(out[1]["trim"]["skip"] - 1.2) < .05      # no mouth over other words; a clip of its own
    assert [x["at"] for x in SC.painted_cut(script, {}, {"t0": 0.0, "t1": 11.9})] == [0, 1]      # nobody acts strongly in it: as it is cut; and never an act it does not tell
    monkeypatch.setattr(AC, "on", lambda: False); assert [x["at"] for x in SC.painted_cut(script, {}, c)] == [0, 1, 2, 3]


# ------------------------------------------------------------------ an act in the director's own words: one movement in eight even steps
def test_one_movement_lies_on_its_word(ours):
    spoken = [("a", 0.0), ("low", .5), ("strikes", 2.6), ("down", 3.4), ("looks", 4.6)]
    a = read([beats({"words": "strikes"}, then={"to": "Her head comes up", "on": "looks"})], spoken=spoken)["acts"][0]; assert a["does"] == "own" and a["goes"] == "us" and a["from"] == FROM and [round(b["t"] - 10, 2) for b in a["beats"]] == [2.6, 4.6]
    b = read([beats({"words": "low"}, how="near", back="down")], spoken=spoken)["acts"][0]; c = read([beats({"words": "low"}, how="strong", back="down")], spoken=spoken)["acts"][0]; assert b["goes"] == "stays" and "back" not in b and round(c["back"] - 10, 2) == 3.4 and "back" not in a      # the last face of a scene stays (11:02)
    assert read([{"who": "Nora", "how": "near", "from": FROM}]) == {} and read([beats({"words": "low"}, who="Tim")]) == {}


def test_a_page_from_words_has_no_guide_and_the_scene_is_played(tmp_path, monkeypatch, setting, ours):
    p, script, v, wd, bought, pages = film(tmp_path, monkeypatch, setting, lambda r: [beats(r)] if r["n"] in (2, 5) else []); got = PF.prepare(p, script, v, wd); painted = got["painted"]; text = pages[0][3]
    assert [x[0] for x in pages] == ["own"] and len(pages[0][2]) == 1 and "guide" not in text and FROM in text and TO in text and AC.EVEN in text and "ALONE" in text and "No piece of ground" in text and len(text) < 2200      # the same movement in the same clothes: one page
    a, b = (painted["shots"][k]["flow"]["stage"][0] for k in (1, 4)); assert a["does"] == "own" and a["page"].endswith(".png") and b["page"] == a["page"] and b["beats"] != a["beats"]


def test_the_mend_is_the_short_form_and_the_last_way_the_recorded_guide(tmp_path, monkeypatch, setting, ours):
    p, script, v, wd, bought, pages = film(tmp_path, monkeypatch, setting, lambda r: [beats(r, like="slap_table")] if r["n"] == 2 else [], bad=lambda n, a: 6 if a == "own" else 0); got = PF.prepare(p, script, v, wd); s = got["painted"]["flow"]["scenes"][1]
    assert [x[0] for x in pages] == ["own", "own", "slap_table"] and len(pages[1][3]) < .6 * len(pages[0][3]) and AC.EVEN in pages[1][3] and s.get("stage") and s["stage"][0]["like"] == "slap_table"
    j = AC.job(got["painted"]["shots"][1], {"secs": 5.0}, wd, got["painted"]["fields"]); a = AC._as_painted(j["act"][0], wd); assert a["does"] == "slap_table" and "beats" not in a


def test_played_scenes_in_one_place_share_its_empty_painting(ours):
    s = lambda n, place, plays=("act_01",), who=("Nora",): {"n": n, "place": place, "who": list(who), "acts": [{"who": "Nora"}], "plays": list(plays)}
    own = [s(1, "the hall"), s(2, "the hall"), {**s(3, "the hall"), "plays": []}, s(4, "the yard"), s(5, "the hall", who=("Nora", "Tim")), s(6, "the hall")]; laid = AC.shared(own)
    assert [x["n"] for x in laid] == [1, 3, 4, 5] and [own[1]["floor"], own[1]["part"], own[5]["floor"], own[5]["part"]] == [1, 3, 1, 3]      # the part he stands in: the middle
    own = [{**s(1, "the hall"), "cam": "from the front"}, {**s(2, "the hall"), "cam": "from the left side"}, {**s(3, "the hall"), "cam": "from the front", "acts": [{"who": "Nora", "at": "left"}]}]; assert [x["n"] for x in AC.shared(own)] == [1, 2] and own[2]["part"] == 1      # another camera is another painting


def test_a_near_page_is_played_again_where_the_feeling_is_the_same(ours):
    a = {"who": "Nora", "does": "own", "how": "near", "t0": 0, "t1": 6, "at": "left", "from": FROM, "beats": [{"do": TO, "t": 2.0}]}
    S = [{"n": 1, "who": ["Nora"], "t0": 0, "t1": 6, "secs": 6, "acts": [a]}, {"n": 9, "who": ["Nora"], "t0": 60, "t1": 63, "secs": 3, "acts": [{"who": "Nora", "does": "own", "how": "near", "again": 1, "at": "", "t0": 60, "t1": 63}]}, {"n": 10, "who": ["Nora"], "t0": 63, "t1": 66, "secs": 3, "acts": [{"who": "Nora", "does": "own", "how": "near", "again": 7, "at": "", "t0": 63, "t1": 66}]}]
    AC.followed(S); assert S[1]["acts"][0]["beats"][0]["t"] == 61.0 and "acts" not in S[2]


@pytest.mark.parametrize("w,h", [(640, 360), (360, 640)])
def test_the_blow_lands_on_its_word_and_whoever_comes_at_us_grows(tmp_path, ours, w, h):
    wd = str(tmp_path); cv2.imwrite(os.path.join(wd, "place.png"), np.full((540, 960, 3), (150, 170, 160), np.uint8)); cv2.imwrite(os.path.join(wd, "own.png"), words_page())
    a = {"who": "Nora", "does": "own", "how": "strong", "goes": "us", "at": "middle", "looks": "right", "size": "whole", "page": "own.png", "t0": 0, "t1": 6, "from": FROM, "beats": [{"do": TO, "t": 2.0}]}
    seen, far, hit = AC._own_track(a, [True] * 8, 180, 30); runs = [seen.count(k) for k in range(1, 7)]; assert hit in (59, 60) and seen[40] == 0 and seen[62] == 7 and seen[-1] == 7 and set(runs) <= {2, 3} and seen == sorted(seen)      # twelve drawings a second, even, and it lands on its word
    rep = {}; F = list(AC.frames({"pic": "place.png", "act": [a], "secs": 6.0, "shots": [], "recipe": "act"}, wd, w, h, 30, rep)); assert len(F) == 180
    first, near = red(F[5]), red(F[175]); assert first[3] < .9 * h and first[0] > 0 and first[1] > 0 and near[2] - near[0] > 1.2 * (first[2] - first[0])
    two = {**a, "how": "near", "goes": "stays", "beats": [{"do": TO, "t": 1.0}, {"do": TO, "t": 3.0}]}; seen, _f, hit = AC._own_track(two, [True] * 8, 180, 30); assert hit is None and seen[29] == 0 and seen[60] == 3 and seen[100] == 7
    home = {**a, "how": "near", "goes": "stays", "back": 4.0}; seen, _f, _h = AC._own_track(home, [True] * 8, 180, 30); assert seen[110] == 7 and seen[170] == 0
    run = {**a, "loop": "run", "beats": [{"do": "run", "t": 0}]}; seen, far, _h = AC._own_track(run, [True] * 8, 90, 30); assert [seen.count(k) for k in range(8)] == [seen.count(0)] * 8 or max(abs(seen.count(k) - 90 / 8) for k in range(8)) < 3; assert max(seen) == 7 and far[-1] == 1.0 and seen[30] == 14 % 8      # fourteen drawings a second


@pytest.mark.parametrize("goes,sign", [("left", -1), ("right", 1)])
def test_a_run_to_a_side_is_in_the_picture_from_first_to_last_and_goes_that_way(tmp_path, ours, goes, sign):
    wd = str(tmp_path); cv2.imwrite(os.path.join(wd, "place.png"), np.full((540, 960, 3), (150, 170, 160), np.uint8)); cv2.imwrite(os.path.join(wd, "own.png"), words_page())
    a = {"who": "Nora", "does": "own", "how": "strong", "goes": goes, "at": "middle", "looks": goes, "size": "whole", "page": "own.png", "t0": 0, "t1": 4, "loop": "run", "beats": [{"do": "run", "t": 0}]}
    F = list(AC.frames({"pic": "place.png", "act": [a], "secs": 4.0, "shots": [], "recipe": "act"}, wd, 640, 360, 30)); q = [red(F[k]) for k in (2, 60, 117)]; mid = [(x[0] + x[2]) / 2 for x in q]
    assert all(x[0] >= 0 and x[2] < 640 and x[2] - x[0] > 30 for x in q) and sign * (mid[1] - mid[0]) > 75 and sign * (mid[2] - mid[1]) > 75 and q[2][3] > q[0][3] + 20      # out of the depth, and across; the camera goes along, so a part of his way is seen in the ground


def test_the_library_is_whole_and_every_action_has_its_page(ours):
    lib = AC.library(); assert len(lib) >= 24 and all(os.path.isfile(AP.guide(k)) and len(e["hold"]) == len(e["travel"]) == 8 for k, e in lib.items())
    cut, wrong = AC.drawings(cv2.imread(AP.guide("run")), "run"); assert all(c is not None for c in cut) and not any(wrong)


def test_one_look_in_every_order_and_no_real_face(ours):
    for t in (TK.LOOK, TK.LOOK_LOVE): assert "no skin texture" in t and "Every face, near or far, is drawn in this same hand" in t and "painted colour and light" not in t
    from whatifs import loudcover as LC, paintplan as PP
    assert TK.DRAWN in LC.OURS and "no skin texture" in PP.PAINT_STYLE and core.DEFAULTS["ACT_PAGES_MOST"][0] == "16"


def test_a_person_painted_with_ground_under_him_is_refused():
    from whatifs import inkpage as IP
    page = np.full((1024, 2048, 3), (80, 130, 80), np.uint8)
    for k in range(8):
        x, y = k % 4 * 512 + 256, k // 4 * 512; cv2.rectangle(page, (x - 50, y + 80), (x + 50, y + 440), (30, 30, 200), -1)
        if k == 2: cv2.rectangle(page, (x - 120, y + 425), (x + 120, y + 440), (240, 240, 240), -1)
    cut, wrong = IP.drawings(page); assert [c is None for c in cut] == [False, False, True] + [False] * 5 and "ground" in wrong[2]


def test_an_own_short_has_its_acts_its_facts_and_room_for_the_whole_order(tmp_path, monkeypatch, setting):
    """The own Short's one director's order: with the words for acts and facts it is longer than the letters it was allowed, and the scenes themselves fell off its end."""
    from tests import test_k92 as K
    from whatifs import comicfilm as CF, comicwrite as CW, ownshort as OWN, sellers as SL
    desk = K.world(tmp_path, monkeypatch, setting); [setting(k, x) for k, x in {"ACTING_ON": "TRUE", "MOVERS": "own", "ACT_PAGES_MOST": "16", "OWN_MOVE_ON": "TRUE"}.items()]; assert AC.on(); door, real, seen, flows = CW._door, OWN._asked, {}, []
    def told(role, prompt, *a, **k):
        got = door(role, prompt, *a, **k)
        if k.get("step") != OWN.DIRECT_STEP: return got
        d = json.loads(got) if isinstance(got, str) else got
        for q, s in enumerate(d["scenes"]):
            s.update(cam="from the front", at={s["who"][0]: ["far left" if q == 1 else "middle", "standing", "", "us"]}, place="a wide hall")
            if not q: s["facts"] = {"is": "a wide hall", "size": "thirty metres", "left": "a grey wall", "right": "tall windows", "far": "a door", "hour": "dusk", "light": "the windows"}
            if q == 1: s["acts"] = [{"who": s["who"][0], "goes": "right", "from": "standing, arm drawn back", "to": "the arm swings round and he is struck back", "like": "slip_fall"}]; s["empty"] = "The bare wide hall."
        return json.dumps(d)
    def asked(ep, ask, step, role, system, prompt, most): seen[step] = (len(system) + len(prompt), most[0]); return real(ep, ask, step, role, system, prompt, most)
    short = AC.for_short; monkeypatch.setattr(AC, "for_short", lambda ep, flow, pages, *a: (flows.append(flow), short(ep, flow, pages, *a))[1])
    buy = SL.buy
    def painted(kind, text, ep, path, refs=(), **k):
        got = buy(kind, text, ep, path, refs, **k)
        if "_act_" in os.path.basename(path): cv2.imwrite(path, words_page())
        return got
    monkeypatch.setattr(SL, "buy", painted); monkeypatch.setattr(CW, "_door", told); monkeypatch.setattr(OWN, "_asked", asked); out = K.visit(); scenes = flows[0]["scenes"]
    assert seen[OWN.DIRECT_STEP][0] <= seen[OWN.DIRECT_STEP][1] and seen[OWN.DIRECT_STEP][0] > OWN.DIRECT_MOST[0] and "waits" in out, (seen, out)
    assert [s["at"]["Lead"]["spot"] for s in scenes][:3] == ["middle", "middle", "right"] and scenes[1]["acts"] and scenes[1].get("cam") == "from the front" and "dusk" in scenes[4]["place_said"]      # set right by code: the acts stay
    played = [j for j in desk.jobs if j.get("act")]; assert len(played) == 1 and played[0]["tall"] and len([b for b in desk.bought if "_act_" in b["file"]]) == 1, [sorted(j) for j in desk.jobs]
    assert any("people who act" in w for w, _x in OWN.price_lines()) and CF._spent(out["id"]) <= OWN.stop_inr()


def test_the_films_director_has_room_for_facts_and_acts_and_the_price_says_so(setting):
    from whatifs import comicwrite as CW, filmfacts as F, paintplan as PP, scenedirector as SD
    setting("MOVERS", "own"); setting("ACTING_ON", "TRUE"); system = "x" * (FP.ORDER_MOST + len(F.say()) + len(AC.say())); room = CW.sized(PP.PAINT_ROLE, PP.shots_inr(), system, "y" * 16000); on = SD.part_inr(True, 32)
    assert room > 1.5 * (700 + 32 * (230 + 90)), room      # one that is cut off is asked, and paid, a second time
    setting("ACTING_ON", "FALSE"); assert PP.shots_inr() == PP.SHOTS_INR and SD.part_inr(True, 32) < on


@pytest.mark.parametrize("w,h", [(640, 360), (360, 640)])
def test_the_camera_goes_along_with_a_runner_and_the_near_ground_passes_faster(tmp_path, ours, w, h):
    wd = str(tmp_path); pic = np.full((540, 960, 3), (150, 170, 160), np.uint8); pic[:, 470:490] = (30, 30, 30); cv2.imwrite(os.path.join(wd, "place.png"), pic); cv2.imwrite(os.path.join(wd, "own.png"), words_page())
    a = {"who": "Nora", "does": "own", "how": "strong", "goes": "right", "at": "middle", "looks": "right", "size": "small", "page": "own.png", "t0": 0, "t1": 4, "loop": "run", "beats": [{"do": "run", "t": 0}]}
    F = list(AC.frames({"pic": "place.png", "act": [a], "secs": 4.0, "shots": [], "recipe": "act"}, wd, w, h, 30)); post = lambda im, y: np.nonzero(im[y].mean(1) < .6 * np.median(im[y].mean(1)))[0].mean()
    far, near = [post(F[k], 8) for k in (3, 116)], [post(F[k], h - 2) for k in (3, 116)]; assert far[1] < far[0] - 8 and near[0] - near[1] > 1.25 * (far[0] - far[1]) and F[60][h - 2].mean() < .8 * F[60][8].mean()


def test_what_breaks_flies_falls_and_stays_and_a_fall_raises_dust(tmp_path, ours):
    wd = str(tmp_path); cv2.imwrite(os.path.join(wd, "place.png"), np.full((540, 960, 3), (150, 170, 160), np.uint8)); cv2.imwrite(os.path.join(wd, "own.png"), words_page())
    def film(do): return list(AC.frames({"pic": "place.png", "act": [{"who": "Nora", "does": "own", "how": "strong", "goes": "stays", "at": "middle", "looks": "right", "size": "whole", "page": "own.png", "t0": 0, "t1": 4, "from": FROM, "beats": [{"do": do, "t": 1.5}]}], "secs": 4.0, "shots": [], "recipe": "act"}, wd, 640, 360, 30))
    calm, broke, fell = film("The fist stands before his face"), film("The fist smashes the window"), film("He falls on his back"); differ = lambda a, b, k: int((np.abs(a[k].astype(int) - b[k]).max(2) > 12).sum())
    assert not differ(broke, calm, 30) and not differ(fell, calm, 30) and differ(broke, calm, 50) > 150 and differ(fell, calm, 50) > 150      # nothing flies before it lands
    assert differ(broke, calm, 75) > 60 and not differ(fell, calm, 90) and not differ(broke, broke, 75)      # the pieces lie, the dust is gone


def test_whoever_calls_in_a_scene_is_painted_there_so_that_the_mouth_moves_on_the_call(ours):
    S = [{"n": k, "t0": 5.0 * k, "t1": 5.0 * k + 5, "secs": 5.0, "who": ["Nora"], "acts": [{"who": "Nora"}]} for k in (1, 2, 3)]; AC.callers(S, {"calls": [{"who": "nora", "t0": 11.0, "t1": 12.0}, {"who": "Tom", "t0": 16.0, "t1": 17.0}]})
    assert ["acts" in s for s in S] == [True, False, True]; AC.callers(S, None); assert "acts" in S[0]


def test_whoever_is_painted_beside_the_one_who_acts_leans_his_head_each_at_another_moment(tmp_path, ours):
    wd = str(tmp_path); rnd = np.random.default_rng(1); cv2.imwrite(os.path.join(wd, "place.png"), cv2.GaussianBlur(rnd.integers(90, 200, (540, 960, 3)).astype(np.uint8), (0, 0), 2)); cv2.imwrite(os.path.join(wd, "own.png"), words_page())
    a = {"who": "Nora", "does": "own", "how": "strong", "goes": "stays", "at": "middle", "looks": "right", "size": "small", "page": "own.png", "t0": 0, "t1": 6, "from": FROM, "beats": [{"do": TO, "t": 2.0}]}; P = {"pic": "place.png", "act": [a], "secs": 6.0, "shots": [], "recipe": "act"}
    F, G = (list(AC.frames({**P, "heads": h}, wd, 640, 360, 30)) for h in ([{"at": [.15, .4], "r": .08}, {"at": [.85, .4], "r": .08}], [])); moved = lambda k, a, b: int(np.abs(F[k][:200, a:b].astype(int) - G[k][:200, a:b]).max()) > 12
    assert not moved(10, 0, 200) and moved(30, 0, 200) and not moved(30, 440, 640) and moved(75, 440, 640) and not any(moved(k, 210, 430) for k in (30, 75)); assert AC.LEAN_EVERY < 3


def test_the_same_act_again_within_fifteen_seconds_plays_only_its_end_and_the_last_face_stays(ours):
    a = {"who": "N", "does": "own", "how": "near", "beats": [{"do": TO, "t": 1.0}]}; seen, _f, _h = AC._own_track({**a, "tail": True}, [True] * 8, 120, 30); assert set(seen) == {5, 6, 7} and seen[-1] == 7
    def scene(n, t): return {"n": n, "t0": t, "acts": [{**a, "t0": t, "t1": t + 4}]}
    from whatifs import flowplan as FP
    P = {"flow": {"scenes": [scene(1, 0.0), scene(2, 9.0), scene(3, 60.0)]}, "sheets": [{"ready": True, "fields": [{"name": FP.field(n), "plays": ["k"]} for n in (1, 2, 3)]}], "fields": {**{FP.field(n): {"pic": "p.png"} for n in (1, 2, 3)}, "k": {"pic": "a.png"}}}; AC.staged(P)
    assert ["tail" in s["stage"][0] for s in P["flow"]["scenes"]] == [False, True, False]


def test_who_lands_touches_the_ground_and_a_scrap_beside_him_is_no_part_of_him(ours):
    from whatifs import inkpage as IP
    im = words_page(); H, W = im.shape[:2]; im2 = im.copy(); im2[H // 2 - 60:H // 2 - 48, 30:42] = (235, 235, 235); assert (IP.drawings(im2)[0][0][:, :, 3] > 127).sum() == (IP.drawings(im)[0][0][:, :, 3] > 127).sum()
    c = np.zeros((400, 400, 4), np.uint8); c[100:355, 150:250] = 255; assert abs(AC._low(AC._touching(c))[1]) < .004; c[300:, :, 3] = 0; assert AC._low(AC._touching(c))[1] > .1      # who leaps stays in the air


def test_a_whole_film_from_the_directors_answer_to_the_played_scenes(tmp_path, monkeypatch, setting):
    """One walk: the facts are compared before a picture is paid, all findings go in one list into the one reading, what he leaves is set right by code, the pages are bought once and the scenes are played."""
    from tests import test_flowplan_30dec as TF
    from whatifs import flowplan as FP, paintfilm as PF, sellers as SL, supervisor as SUP
    asked = []
    def ask(role, prompt, step="", **k):
        asked.append((step, prompt))
        if step == SUP.STEP: return {"scenes": []}
        d = TF.answer(prompt); name = d["people"][0]["name"]
        for q, s in enumerate(d["scenes"]):
            s.update(place="a wide hall", cam="from the front", view="whole bodies, from low down", who=[name], at={name: ["far left" if q == 1 else "middle", "standing", "", "us"]} if q < 2 else {})
            if not q: s["facts"] = {"is": "a wide hall", "size": "thirty metres", "left": "a grey wall", "right": "tall windows", "far": "a door", "near": "the floor", "hour": "noon", "light": "the windows"}
            if q in (1, 3): s["acts"] = [{"who": name, "how": "strong", "goes": "stays", "from": "standing, the arm drawn back", "to": "the arm swings round", "like": "none"}]
        return d
    p, script, v, wd, bought = TF.film(tmp_path, monkeypatch, setting, ask); [setting(k, x) for k, x in {"ACTING_ON": "TRUE", "MOVERS": "own", "OWN_MOVE_ON": "TRUE", "SCRIPT_SUPERVISOR_ON": "TRUE"}.items()]; assert AC.on() and SUP.on(); buy = SL.buy
    def painted(kind, text, ep, path, refs=(), **k):
        got = buy(kind, text, ep, path, refs, **k)
        if "act_" in os.path.basename(path): cv2.imwrite(path, words_page())
        return got
    monkeypatch.setattr(SL, "buy", painted); PF.prepare(p, script, v, wd); read = [x for s, x in asked if s == SUP.STEP]; flow = FP.of(script); acts = [sh for sh in script["painted"]["sheets"] if sh.get("flow") == "act"]
    assert len(read) == 1 and any("far left" in x and "scene 1" in x for x in read[0].splitlines()), [s for s, _x in asked]
    assert len({v["spot"] for s in flow["scenes"] for v in (s.get("at") or {}).values()}) == 1, [s.get("at") for s in flow["scenes"]]
    assert acts and all(sh["ready"] for sh in acts) and [s["n"] for s in flow["scenes"] if s.get("stage")] and len([b for b in bought if "act_" in os.path.basename(b.get("file") or b.get("path") or "")]) in (0, len(acts))
    n = len(asked), len(bought); PF.prepare(p, script, v, wd); assert (len(asked), len(bought)) == n      # nothing is asked or bought twice


def test_while_the_first_page_waits_to_be_looked_at_only_its_own_action_pages_are_bought(setting):
    from whatifs import paintfilm as PF
    act = lambda k, **x: {"id": f"act_{k:02d}", "flow": "act", **x}; page = lambda k, *plays: {"id": f"flow_{k:02d}", "flow": "wide", **({"plays": list(plays)} if plays else {})}
    film = [{"id": "cast_1", "flow": "cast"}, act(1), act(2), act(3, ready=True), act(4), page(1, "act_01"), page(2, "act_01", "act_02", "act_03"), page(3, "act_04")]
    setting("PAINT_HOLD_FIRST", "TRUE"); assert PF._behind_first({"id": "F"}, film) == {"flow_02", "flow_03", "act_02", "act_04"} and PF._behind_first({"id": "F"}, film, ["act_04"]) == {"flow_02", "flow_03", "act_02"}
    assert PF._behind_first({"id": "F"}, film[:2] + [page(1, "act_01")]) == set(); setting("PAINT_HOLD_FIRST", "FALSE"); assert PF._behind_first({"id": "F"}, film) == set()
