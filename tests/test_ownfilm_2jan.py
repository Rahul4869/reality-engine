"""OUR OWN MOVEMENT MAKES EVERY FILM (the owner, 1 January 2027; whatifs/ownmove.py, ownfilm.py, lookfirst.places, movers.whole). No key, no network, no machine; everybody here is invented."""
import json, os, types

import cv2, numpy as np, pytest

from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - flowing is a fixture
from whatifs import comicfilm as CF, core, freemotion as FM, lookfirst as LF, movers as MV, ownfilm as OF, ownmove as OM, paintalive as PA, paintfilm as PF, setfilm as SF


class Store:
    """The film's rows and archives, in a folder."""
    def __init__(self, at): self.at, self.rows, self.lost = at, {}, set()
    def store(self, p, what, wd, names, note=None):
        self.rows[what] = {"id": f"{p['id']}|{what}", "short_id": "x", "json": json.dumps(note or {})}
        for n in names:
            to = os.path.join(self.at, what, n); os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(os.path.join(wd, n), "rb") as a, open(to, "wb") as b: b.write(a.read())
    def back(self, p, wd, only=""):
        for d, _x, N in os.walk(os.path.join(self.at, only)):
            for n in N:
                to = os.path.join(wd, os.path.relpath(os.path.join(d, n), os.path.join(self.at, only))); os.makedirs(os.path.dirname(to), exist_ok=True)
                with open(os.path.join(d, n), "rb") as a, open(to, "wb") as b: b.write(a.read())
        return {only: json.loads((self.rows.get(only) or {}).get("json") or "{}")}


def clip(path, secs, kind="lives", up=False, rate=24):
    """A little film of `secs` seconds: lives, stands, black, or jumps in its middle."""
    w, h = (90, 160) if up else (160, 90); q = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), rate, (w, h)); rs = np.random.RandomState(3); im = cv2.GaussianBlur(rs.randint(40, 200, (h, w + 400, 3), np.uint8), (0, 0), 3); n = round(secs * rate)
    for k in range(n):
        f = im[:, :w] if kind == "stands" else np.zeros((h, w, 3), np.uint8) if kind == "black" else im[:, k:k + w]
        q.write(np.ascontiguousarray(np.minimum(f.astype(int) * 2, 255).astype(np.uint8) if kind == "jumps" and k >= n // 2 else f))
    q.release(); return path


@pytest.fixture
def film(flowing, quiet, setting, monkeypatch, tmp_path):      # noqa: F811
    """make(scenes) -> (paper, script, folder, desk): desk.machines = how many scenes the machines bring at each start (None = all); desk.reader answers the look at the paintings."""
    for k, x in {"MOVERS": "own", "OWN_MOVE_ON": "TRUE", "PAINT_GREAT_CLIPS": "2"}.items(): setting(k, x)
    st = Store(str(tmp_path / "drive")); monkeypatch.setattr(SF, "_store", st.store); monkeypatch.setattr(SF, "_back", st.back); monkeypatch.setattr(SF, "_rows", lambda p: dict(st.rows))
    monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); monkeypatch.setattr(PA, "read", lambda path, pics=4, ours=False: ("", 4.58, 0.0, [np.zeros((9, 16, 3), np.uint8)] * pics))
    never = lambda *a, **k: pytest.fail("something bought was asked"); monkeypatch.setattr(FM, "takes", never); monkeypatch.setattr(PA, "great", never); monkeypatch.setattr(PA, "look", never)
    desk = types.SimpleNamespace(store=st, starts=0, machines=[], drawn=[], questions=[], reader=lambda prompt, pics: {"rows": []}, glance=lambda: {"broken": []})
    def ask(system, prompt, pics, ep):
        desk.questions.append((system, len(pics))); return desk.glance() if system == OM.GLANCE_SYSTEM else desk.reader(prompt, pics)
    def draw(d, names):
        for n in names:
            desk.drawn.append(n); open(os.path.join(d, n + ".mp4"), "wb").write(b"clip"); cv2.imwrite(os.path.join(d, n + ".jpg"), np.zeros((20, 160, 3), np.uint8)); yield n, {"marks": [{"t": 1.5, "kind": "blow"}]}
    def start():
        desk.starts += 1; wd = desk.wd; names = json.loads(st.rows["own_ask"]["json"])["names"]; most = desk.machines.pop(0) if desk.machines else None
        OM._kept({"id": "LOOKT"}, wd, draw(os.path.join(wd, "own"), [n for n in names if n not in st.rows][:most])); return True
    t = [0.0]; monkeypatch.setattr(OM, "HERE_MOST", 2)
    desk.how = {"ask": ask, "start": start, "draw": draw, "sleep": lambda s: t.__setitem__(0, t[0] + s)}; monkeypatch.setattr(OM, "wait_most", lambda: 0)
    def make(n=8): p, s, wd = flowing([shot(k) for k in range(1, n + 1)]); desk.wd = wd; return p, s, wd, desk
    return make


HEAD = {"who": "Nora", "at": [.3, .4], "r": .08, "mouth": None}
READS = lambda prompt, pics: {"items": [{"ok": True, "heads": [HEAD], "recipe": "stare", "second": "quiet_talk"} for _k in pics]}


# ------------------------------------------------------------------ nothing bought, nothing held
def test_every_scene_moves_and_nothing_is_bought_or_judged_clip_by_clip(film, quiet):
    p, s, wd, desk = film(13); desk.reader = READS
    assert OF.step(p, s, None, wd, **desk.how) and len(s["painted"]["alive"]["views"]) == 13 and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0
    assert desk.starts == 1 and [q[0] for q in desk.questions] == [LF.OWN_SYSTEM] * 3 + [OM.GLANCE_SYSTEM]      # five paintings a question, and one look at the whole film
    assert not CF.stays_private(p) and not p.get("still") and not quiet and all(c["by"] == "own" and c["contact"] == 1.5 for c in s["painted"]["alive"]["views"].values())
    assert not OF.step(p, s, None, wd, **desk.how) and desk.starts == 1      # asked once


def test_our_own_alone_reserves_no_money_and_waits_for_no_machine(film, setting, monkeypatch):
    film(); monkeypatch.setattr(PA, "ready", lambda: True); monkeypatch.setattr(FM, "used_usd", lambda *a: 999.0); monkeypatch.setattr(FM, "stop_usd", lambda: 0.0)
    assert MV.whole() and PA.great_most() == 0 and PA.month_inr(25, 50) == PA.moving_inr() == PA.share_inr(25) == PA.bought_inr(100.0) == 0.0 and PA.stop_holds(25, 480.0) and PA.affordable() and not PA._closed() and PA.shorts_move(25) > 50 and PA.short_usd() >= PA.SHORT_USD and MV.able(None) == []
    setting("OWN_MOVE_ON", "FALSE"); assert not MV.whole() and MV.list_() == [MV.MODAL] and not PA.affordable()      # the switch is the way back to the machine
    setting("OWN_MOVE_ON", "TRUE"); setting("MOVERS", "modal,own"); assert not MV.whole()


def test_it_ships_so():
    import importlib.util
    spec = importlib.util.spec_from_file_location("core_as_shipped", core.__file__); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.DEFAULTS["MOVERS"][0] == "own" and m.DEFAULTS["OWN_MOVE_ON"][0] == "TRUE"


def test_the_film_step_and_the_short_go_this_road(film, monkeypatch):
    p, s, wd, desk = film(); went = []; monkeypatch.setattr(PA, "FAKE", False); monkeypatch.setattr(OF, "step", lambda *a, **k: went.append("film") or True); monkeypatch.setattr(OF, "phone", lambda *a, **k: went.append("short") or 1.0)
    assert PA.step(p, s, None, wd) and PA.phone({"ep": "SH1"}, [], s, wd, lambda: None, lambda inr: True, film="LOOKT", voice={}) == 1.0 and went == ["film", "short"]


# ------------------------------------------------------------------ the set comes home in one visit or the next
def test_what_is_not_home_is_found_by_the_next_visit_and_the_last_one_draws_it_itself(film):
    p, s, wd, desk = film(); desk.machines = [3, 0, 0]; desk.reader = READS
    for left in (5, 5):
        with pytest.raises(CF.Waits, match=f"{left} of its 8 scenes are still being drawn"): OF.step(p, s, None, wd, **desk.how)
        assert p["after"] and not isinstance(s["painted"].get("alive"), dict)
    assert OF.step(p, s, None, wd, **desk.how) and len(s["painted"]["alive"]["views"]) == 8 and len(desk.drawn) == len(set(desk.drawn)) == 8      # nothing is drawn twice
    assert sum(q[0] == LF.OWN_SYSTEM for q in desk.questions) == 2      # and nobody is asked twice where anything is


def test_machines_that_do_not_start_hold_no_film(film):
    p, s, wd, desk = film(2); how = {**desk.how, "start": lambda: False}
    assert OF.step(p, s, None, wd, **how) and len(s["painted"]["alive"]["views"]) == 2


def test_a_film_locked_for_want_of_bought_clips_is_open_again(film):
    p, s, wd, desk = film(2); p.update(still=True, still_by="clips", still_sign="x", alive_held={"why": "x"})
    OF.step(p, s, None, wd, **desk.how); assert not p.get("still") and not p.get("alive_held")


def test_a_scene_told_anew_gets_a_clip_and_the_others_keep_theirs(film):
    p, s, wd, desk = film(4); OF.step(p, s, None, wd, **desk.how); had = list(desk.drawn)
    cv2.imwrite(os.path.join(wd, "fields", "anew.png"), np.full((90, 160, 3), 77, np.uint8)); x = PA.bare(s["painted"]["plans"][1]); x["layers"][0]["pic"] = "fields/anew.png"; s["painted"]["plans"][1] = x; desk.machines = [0]
    assert OF.step(p, s, None, wd, **desk.how) and p["alive_mended"] and len(desk.drawn) == len(had) + 1 and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0


# ------------------------------------------------------------------ the look: no answer fails no painting
@pytest.mark.parametrize("reader", [lambda *a: None, lambda *a: "no", lambda *a: {"items": "?"}, lambda *a: {"items": [{"id": 99}, {"id": "x"}, 7, None]}, lambda *a: 1 / 0])
def test_an_answer_nobody_can_read_fails_no_painting(film, reader):
    p, s, wd, desk = film(5); desk.reader = reader; OF.step(p, s, None, wd, **desk.how)
    assert len(s["painted"]["alive"]["views"]) == 5 and sum(q[0] == LF.OWN_SYSTEM for q in desk.questions) == 1


def test_where_the_film_has_no_room_for_the_look_it_moves_all_the_same(film, flowing):      # noqa: F811
    p, s, wd, desk = film(5); flowing.purse[0] = 0.0; OF.step(p, s, None, wd, **desk.how); assert len(s["painted"]["alive"]["views"]) == 5 and not desk.questions


def test_the_reader_hears_the_words_with_their_seconds(film):
    p, s, wd, desk = film(2); v = {"units": [{"line": 0, "who": "NARRATOR", "words": [{"w": "Turn", "s": 5.5, "e": 5.8}]}, {"line": 1, "who": "Nora", "words": [{"w": "now", "s": 6.0, "e": 6.4}, {"w": "late", "s": 9.9, "e": 10.1}]}]}
    got = OF.scene_of(s, v, 0, s["painted"]["plans"][0]); assert got["words"] == [{"w": "Turn", "t": .5, "e": .8, "who": ""}, {"w": "now", "t": 1.0, "e": 1.4, "who": "Nora"}] and got["said"] == "Turn now" and got["does"]


def test_one_look_at_the_whole_film_and_what_it_names_is_told_plainly_once(film):
    p, s, wd, desk = film(13); desk.glance = lambda: {"broken": [{"row": 2, "why": "a face is torn"}, {"row": 77}]}; OF.step(p, s, None, wd, **desk.how)
    assert len(desk.drawn) == 14 and len(s["painted"]["alive"]["views"]) == 13 and sum(q[0] == OM.GLANCE_SYSTEM for q in desk.questions) == 1
    p, s, wd, desk = film(13); desk.glance = lambda: 1 / 0; desk.store.rows.clear(); p["id"] = "LOOKT"; OF.step(p, s, None, wd, **desk.how); assert len(s["painted"]["alive"]["views"]) == 13


# ------------------------------------------------------------------ the judge of a clip is code, and its no is a plainer telling
def test_what_code_sees_in_a_clip(tmp_path):
    plan = {"secs": 3.0, "shots": [{"at": 0.0}]}; f = lambda kind: clip(str(tmp_path / f"{kind}.mp4"), 3.0, kind)
    assert OM.check(f("lives"), plan) == "" and OM.check(f("stands"), plan) == "it stands still" and OM.check(f("black"), plan) == "it is black" and OM.check(f("jumps"), plan) == "it jumps" and OM.check(f("lives"), {**plan, "secs": 9.0}) == "it is too short" and OM.check("nowhere.mp4", plan) == "nothing was drawn"
    assert OM.check(f("jumps"), {"secs": 3.0, "shots": [{"at": 0.0}, {"at": 1.5}]}) == ""      # a cut that is meant


@pytest.mark.parametrize("bad", ["first", "both"])
def test_a_no_is_a_plainer_telling_of_the_same_painting_never_an_order(tmp_path, bad):
    d = str(tmp_path); cv2.imwrite(d + "/p_1.jpg", cv2.GaussianBlur(np.random.RandomState(1).randint(0, 255, (180, 320, 3), np.uint8), (0, 0), 4)); told = []
    def draw(plan, folder, out, w, h, fps): told.append(plan.get("recipe")); clip(out, plan["secs"], "stands" if bad == "both" or len(told) == 1 else "lives"); return {"marks": [{"t": 1, "kind": "blow"}]}
    with open(d + "/own_a.json", "w") as f: json.dump({"scene": "a", "pic": "p_1.jpg", "secs": 2.0, "tall": False, "recipe": "stare", "shots": [{"at": 0.0}]}, f)
    rep = OM.one(d, "own_a", draw=draw); assert len(told) == 2 and told[1] != "stare" and rep["plain"] == "it stands still" and os.path.getsize(d + "/own_a.mp4") and os.path.getsize(d + "/own_a.jpg")
    if bad == "both": assert OM.check(d + "/own_a.mp4", {"secs": 2.0, "shots": [{"at": 0.0}, {"at": 1.0}]}) == ""      # the barest telling still moves


# ------------------------------------------------------------------ the Short
def test_the_short_is_staged_upright_by_the_same_program(film, monkeypatch):
    p, s, wd, desk = film(6); ups = []; seen = []; real = OM.planned; monkeypatch.setattr(OM, "planned", lambda jobs, d, *a: seen.extend(jobs) or real(jobs, d, *a))
    for k in (2, 3): x = PA.bare(s["painted"]["plans"][k]); x.update(w=1080, h=1920, at=k); ups.append(x)
    sh = {"ep": "LOOKT", "tries": 1}; desk.store.rows.clear(); got = OF.phone(sh, ups, s, wd, lambda: None, lambda inr: True, None, **desk.how)
    assert got == 1.0 and all(j["tall"] and j["scene"]["does"] for j in seen) and all(x["layers"][0]["film"] for x in ups)


H_ = lambda who, x, r=.05: {"who": who, "at": [x, .4], "r": r, "mouth": None}


def _sees(ww, cuts, h): return any(x <= h["at"][0] - h["r"] + 1e-6 and h["at"][0] + h["r"] <= x + ww + 1e-6 for x, _s in cuts)


def test_a_wide_painting_on_the_phone_loses_nobody_and_the_deed_lands_in_the_last_look():
    ww = 9 / 16 * 940 / 1672; far = [H_("king", .25, .068), H_("lady", .7)]; eye = {"heads": far, "does": [{"who": "king", "how": "raise", "hand": [.3, .6, .02], "joint": [.27, .5]}], "land": "stay"}
    got = OF._cuts(eye, ww, 4.5, {"words": [{"w": "stay,", "t": 3.0}]}); assert len(got) == 2 and all(_sees(ww, got, h) for h in far) and sum(s for _x, s in got) == pytest.approx(4.5) and got[0][0] > got[1][0] and got[0][1] == pytest.approx(2.25)
    early = OF._cuts(eye, ww, 4.5, {"words": [{"w": "stay", "t": .4}]}); assert early[0][0] < early[1][0]      # the deed first, and the other one answers it
    near = [H_("a", .5), H_("b", .62)]; got = OF._cuts({"heads": near}, ww, 4.5); assert len(got) == 1 and all(_sees(ww, got, h) for h in near)      # who fits together stays together
    edge = [H_("a", .97, .02)]; got = OF._cuts({"heads": edge}, ww, 4.5); assert _sees(ww, got, edge[0]) and got[0][0] <= 1 - ww + 1e-9
    assert len(OF._cuts({"heads": [H_("a", .1), H_("b", .5), H_("c", .9)]}, ww, 2.9)) == 2 and len(OF._cuts(None, ww, 4.5)) == 1      # no look under LOOK_S; nothing read: one look
    got = OF._cuts({"heads": [H_("a", .5, .1), H_("b", .66, .03)], "does": [{"who": "a", "how": "hold", "hand": None}]}, ww, 1.5); assert len(got) == 1 and all(_sees(ww, got, h) or h["at"][0] - h["r"] >= got[0][0] + ww for h in (H_("a", .5, .1), H_("b", .66, .03)))      # no head stands half in

    looks_right = {**H_("a", .5), "mouth": [.54, .45, .01]}; assert OF._cuts({"heads": [looks_right]}, ww, 2.0)[0][0] > OF._cuts({"heads": [H_("a", .5)]}, ww, 2.0)[0][0] + .02      # air before the face


def test_no_glow_of_ours_lies_on_a_face_where_no_light_was_seen():
    p = lambda: {"heads": [{"at": [.5, .4], "r": .1}], "shots": [{"fx": [{"k": "glow", "at": [.5, .42]}, {"k": "glow", "at": [.8, .4]}, {"k": "fall"}]}]}
    a, b = p(), p(); OM.unlit(a); OM.unlit(b, [[.5, .42, .03]]); assert [e.get("at") for e in a["shots"][0]["fx"]] == [[.8, .4], None] and len(b["shots"][0]["fx"]) == 3


def test_a_wall_beside_a_moving_head_stays_straight(tmp_path):
    im = np.full((540, 960, 3), 200, np.uint8); cv2.rectangle(im, (330, 60), (380, 420), (40, 40, 90), -1); f = str(tmp_path / "a.png"); cv2.imwrite(f, im); L = OM.lines(f); assert L and all(abs(q[0] - q[2]) < .01 or abs(q[1] - q[3]) < .01 for q in L)
    act = lambda: {"k": "turn", "head": [.5, .4, .1], "at": [.5, .4], "pin": [.5, .6], "r": [.19, .19], "core": .62, "deg": 6.0, "w": ["swing", .3, 0]}
    p = {"heads": [{"at": [.5, .4], "r": .1}], "shots": [{"cam": [[0, .5, .45, 1.6, 0], [1, .5, .45, 1.7, 0]], "acts": [act()]}]}; OM.steady(p, L); a = p["shots"][0]["acts"][0]; assert p["steadied"] == 1 and a["r"][0] < .15 and a["core"] * a["r"][0] >= .099 and 6.0 * OM.STILLEST - .01 <= a["deg"] <= 6.0
    p["shots"][0]["acts"] = [act()]; OM.steady(p, []); assert p["shots"][0]["acts"] == [act()] and not p["steadied"]


def test_the_short_reads_the_whole_wide_painting_and_joins_its_looks(film, monkeypatch):
    p, s, wd, desk = film(6); seen = []; real = OM.planned; monkeypatch.setattr(OM, "planned", lambda jobs, d, *a: seen.extend(jobs) or real(jobs, d, *a)); shown = []; monkeypatch.setattr(LF, "_shown", lambda f: shown.append(cv2.imread(f).shape) or b"x")
    L = s["painted"]["plans"][2]["layers"][0]; cv2.imwrite(os.path.join(wd, L["pic"]), np.full((180, 320, 3), 90, np.uint8)); s["painted"]["shots"][2]["hits"] = []
    eye = {"ok": True, "heads": [H_("Nora", .2), H_("Theo", .8)], "recipe": "stare", "second": "quiet_talk", "lights": [[.8, .1, .05]], "water": [[.5, .9, .5, .05]], "does": [{"who": "Theo", "how": "hold", "hand": [.85, .6, .02], "joint": [.82, .5]}]}
    desk.reader = lambda prompt, pics: {"items": [eye]}; joined = []; monkeypatch.setattr(OF, "_joined", lambda parts, got, wd_, key: joined.append([q["secs"] for q in parts]) or got[parts[0]["key"]][0])
    from whatifs import paintcut as PC
    ups = PA.upright(PC.upright(s["painted"]["plans"], s["painted"]["shots"], s["painted"].get("fields") or {}, 2, 3, folder=wd), s)
    desk.store.rows.clear(); assert OF.phone({"ep": "LOOKT", "tries": 1}, ups, s, wd, lambda: None, lambda inr: True, None, **desk.how) == 1.0
    assert shown == [(180, 320, 3)] and [[h["who"] for h in j["eye"]["heads"]] for j in seen] == [["Nora"], ["Theo"]] and joined == [[j["secs"] for j in seen]] and sum(joined[0]) == pytest.approx(ups[0]["secs"], abs=.01)
    assert all(cv2.imread(j["first"]).shape == (180, 101, 3) and abs(j["eye"]["heads"][0]["at"][0] - .5) < .12 and j["eye"]["heads"][0]["r"] == pytest.approx(.05 * 320 / 101.25, abs=.002) for j in seen) and seen[1]["eye"]["does"][0]["hand"] and not seen[0]["eye"]["does"]


def test_the_looks_of_one_scene_are_one_clip_of_its_length(tmp_path):
    d = str(tmp_path); os.makedirs(d + "/own"); got = {k: [clip(f"{d}/{k}.mp4", 1.08 + n, up=True)] for n, k in enumerate("ab")}; out = OF._joined([{"key": "a", "secs": 1.0}, {"key": "b", "secs": 2.0}], got, d, "v"); c = cv2.VideoCapture(out)
    assert abs(c.get(cv2.CAP_PROP_FRAME_COUNT) - 74) <= 1 and c.get(cv2.CAP_PROP_FRAME_HEIGHT) == 160 and OF._joined([{"key": "a", "secs": 1.0}, {"key": "z", "secs": 1.0}], got, d, "v") == ""
    assert OF._later({"t": 1.0, "kind": "blow"}, 2.0)["t"] == 3.0 and OF._later([.5, []], 2.0) == [2.5, []]


# ------------------------------------------------------------------ what film one's desk saw most: mended in the plan, never a stop
def told_shot(z=1.0, acts=(), secs=2.0, r=.05): return {"secs": secs, "heads": [{"at": [.5, .4], "r": r}], "shots": [{"at": 0.0, "cam": [[0, .5, .45, z, 0], [1, .5, .45, z, 0]], "acts": [dict(a) for a in acts]}]}


def test_in_every_shot_a_body_acts_and_rain_hides_nothing():
    s = OM.mended(told_shot(acts=[{"k": "wave", "at": [.2, .9]}]), 2752)["shots"][0]; assert [a["k"] for a in s["acts"]] == ["wave", "size"] and s["acts"][1]["at"][1] > .45      # the body breathes, the head does not bob
    p = told_shot(acts=[{"k": "turn", "head": [.5, .4, .05], "deg": 3}]); assert OM.mended(p, 2752)["mended"] == 0
    p = told_shot(); p["heads"] = []; assert OM.mended(p, 2752)["mended"] == 0      # nobody there: nobody is made to act


def test_only_a_face_comes_nearer_than_the_painting_bears_and_not_for_long():
    near = lambda **k: OM.mended(told_shot(z=4.0, **k), 1672)["shots"][0]["cam"][0][3]
    assert near(r=.02) == pytest.approx(1672 * 3.2 / 1920, abs=.01) and near(r=.03, secs=2.0) == 4.0 and near(r=.03, secs=3.0) < 3


def test_a_big_face_stands_nearly_still():
    acts = [{"k": "turn", "head": [.5, .4, .1], "at": [.5, .4], "deg": -9}, {"k": "pull", "at": [.5, .42]}, {"k": "pull", "at": [.8, .8]}]
    s = OM.mended(told_shot(z=2.0, r=.1, acts=acts), 2752)["shots"][0]; assert [(a["k"], a.get("deg")) for a in s["acts"]] == [("turn", -6.0), ("pull", None)] and s["acts"][1]["at"] == [.8, .8]
    assert OM.mended({"secs": 2, "shots": [{"cam": [["x"]]}, 7]}, 2752)["mended"] == 0      # what it cannot read it leaves


def test_no_letter_of_ours_lies_on_a_face_that_our_movement_put_there():
    from whatifs import wordplace as WP
    p = told_shot(z=2.0, r=.1); F = OM.faces(p); assert F[0][0] == 0 and F[0][1][0][0] < .5 < F[0][1][0][2] and F[0][1][0][1] < .4 < F[0][1][0][3]
    empty = np.full((180, 320, 3), 90, np.uint8); word = lambda: {"text": "NOW", "t0": .2, "t1": 1.4, "free": True, "ink": [0, 0, 255]}
    def lies(film):
        plan = {"fps": 30, "secs": 2.0, "layers": [{"film": film}], "letters": [word()]}; WP.settle(plan, lambda n: empty); (x0, y0), (x1, y1) = plan["letters"][0]["quad"][0], plan["letters"][0]["quad"][2]
        return any(x0 < b[2] and x1 > b[0] and y0 < b[3] and y1 > b[1] for _t, B in F for b in B)
    there = {"own": True, "faces": [[t, [[.0, .0, 1.0, .5]]] for t, _b in F]}; F = there["faces"]; assert not lies(there) and lies({"own": True, "faces": []})


def test_a_shot_in_which_nobody_acts_is_found_behind_rain_and_camera_and_helped(tmp_path):
    cv2.imwrite(str(tmp_path / "p.jpg"), np.full((180, 320, 3), 90, np.uint8)); asked = []
    def draw(plan, folder, out, w, h, fps):
        asked.append(plan); deep = max([a["s"] for a in plan["shots"][0]["acts"] if a["k"] == "size"] or [0]); clip(out, plan["secs"], "jumps" if deep > .05 else "stands", rate=fps); return {}
    p = {**told_shot(acts=[{"k": "turn", "head": [.5, .4, .05], "deg": .1}, {"k": "wave", "at": [.5, .9]}]), "scene": "a", "pic": "p.jpg"}; p["shots"][0].update(fx=[{"k": "rain"}], rumble=[[0, 1, .1]])
    got = OM.stirs(p, str(tmp_path), draw); s = asked[0]["shots"][0]; assert got[0] < OM.STIR and not s["fx"] and not s["rumble"] and s["cam"][0][1:4] == s["cam"][1][1:4] and [a["k"] for a in s["acts"]] == ["turn"]
    assert OM.livelier(p, got) == 1 and OM.stirs(p, str(tmp_path), draw)[0] > OM.STIR and p["shots"][0]["fx"] and not [n for n in os.listdir(tmp_path) if n.startswith("stir_")]
    assert OM.livelier({**p, "heads": []}, [0.0]) == 0 and OM.livelier(p, [99.0]) == 0 and OM.stirs(p, "nowhere", draw) == []      # nobody there, or enough: nothing is changed


def test_the_camera_over_our_own_clip_stands():
    from whatifs import facewhole as FW
    plan = {"secs": 2.0, "cam": {"push": [1, 1]}, "layers": [{"film": {"own": True}}]}; assert FW.settle(plan, [None])["cam"] == {"push": [1, 1]}


# ------------------------------------------------------------------ a film of still pictures is no finished film
@pytest.fixture
def cards(monkeypatch):
    from whatifs import notify as NT
    out = {}; monkeypatch.setattr(NT, "send", lambda kind, text, **k: out.__setitem__(k["dedupe_key"], text)); monkeypatch.setattr(NT, "close_key", lambda key, why: out.pop(key, None)); return out


def _broken(desk, which):
    """The machines' program breaks at these drawings (counted from 1): only the barest telling comes home."""
    real = desk.how["draw"]; n = [0]
    def draw(d, names):
        for name, rep in real(d, names): n[0] += 1; yield name, {**rep, **({"bare": True, "plain": "it broke"} if which(n[0]) else {})}
    def start():
        desk.starts += 1; names = json.loads(desk.store.rows["own_ask"]["json"])["names"]; OM._kept({"id": "LOOKT"}, desk.wd, draw(os.path.join(desk.wd, "own"), [x for x in names if x not in desk.store.rows])); return True
    return {**desk.how, "draw": draw, "start": start}


def test_where_our_program_breaks_everywhere_the_film_is_held_told_and_tried_again_until_it_moves(film, cards):
    p, s, wd, desk = film(12); how = _broken(desk, lambda n: n <= 24)
    for k in (1, 2):
        with pytest.raises(CF.Waits, match="could not be made of moving scenes: 12 of its 12"): OF.step(p, s, None, wd, **how)
        assert p["after"] and p["own_torn"] == k and not isinstance(s["painted"].get("alive"), dict) and "could not be made of moving scenes: 12 of its 12" in cards["pipeline_stop|torn|LOOKT"] and len(desk.drawn) == 12 * k
    assert OF.step(p, s, None, wd, **how) and len(s["painted"]["alive"]["views"]) == 12 and not cards and "own_torn" not in p and "own_again" not in p and len(desk.drawn) == 36


def test_one_bare_scene_of_thirty_holds_no_film_and_two_of_twelve_do(film, cards):
    p, s, wd, desk = film(30); assert OF.step(p, s, None, wd, **_broken(desk, lambda n: n == 7)) and not cards and sum(bool(c.get("bare")) for c in s["painted"]["alive"]["views"].values()) == 1
    assert not OF._torn({"views": {"a": {"bare": True}}, "lacks": 0}, 10) and OF._torn({"views": {"a": {"bare": True}}, "lacks": 1}, 12) and OF._torn({"views": {}, "lacks": 4}, 30)      # a scene without any clip stands as still


def test_only_the_broken_scenes_are_drawn_again(film, cards):
    p, s, wd, desk = film(12); how = _broken(desk, lambda n: n in (2, 5, 9))
    with pytest.raises(CF.Waits, match="3 of its 12"): OF.step(p, s, None, wd, **how)
    assert OF.step(p, s, None, wd, **how) and len(desk.drawn) == 15


def test_a_file_of_the_drawing_that_cannot_be_had_makes_the_film_wait_six_hours_then_it_goes_without(film, cards, monkeypatch):
    import datetime as dt
    p, s, wd, desk = film(4); gone = ["own_depth.onnx"]; asked = []; real = OM.make; monkeypatch.setattr(OM, "make", lambda *a, **k: asked.append(k.get("without")) or real(*a, **k))
    for _ in range(2):
        with pytest.raises(CF.Waits, match="own_depth.onnx .* nothing is drawn"): OF.step(p, s, None, wd, files=lambda: gone, **desk.how)
        assert p["after"] and not desk.drawn and not cards and not asked
    p["own_files_since"] = core.iso(core.now_utc() - dt.timedelta(hours=6, minutes=1)); assert OF.step(p, s, None, wd, files=lambda: gone, **desk.how) and len(desk.drawn) == 4 and asked == [gone]
    assert "own_depth.onnx" in cards["pipeline_stop|files|LOOKT"] and "LOOKT" not in cards.get("pipeline_stop|torn|LOOKT", "") and json.loads(desk.store.rows["own_ask"]["json"])["without"] == gone
    p, s, wd, desk = film(4); desk.store.rows.clear(); assert OF.step(p, s, None, wd, files=lambda: [], **desk.how) and "own_files_since" not in p


def test_a_machine_without_a_file_draws_nothing_unless_the_film_may_go_without(film, monkeypatch):
    from whatifs import stagejob as SJ
    p, s, wd, desk = film(2); desk.machines = [0]; monkeypatch.setattr(OM, "HERE_MOST", 0)
    with pytest.raises(CF.Waits): OF.step(p, s, None, wd, **desk.how)
    monkeypatch.setattr(SJ, "_film", lambda f, n: (p, "")); monkeypatch.setattr(OM, "missing", lambda: ["own_esr.pth"]); monkeypatch.setattr(OM, "drawn", desk.how["draw"]); got = [OM.part("LOOKT", k) for k in range(2)]
    assert [g["ok"] for g in got] == [False, False] and not desk.drawn
    row = desk.store.rows["own_ask"]; row["json"] = json.dumps({**json.loads(row["json"]), "without": ["own_esr.pth"]}); assert all(OM.part("LOOKT", k)["ok"] for k in range(2)) and len(desk.drawn) == 2


def test_a_short_of_still_pictures_waits_and_is_drawn_again(film, cards):
    p, s, wd, desk = film(6); up = lambda: [{**PA.bare(s["painted"]["plans"][k]), "w": 1080, "h": 1920, "at": k} for k in (2, 3)]; sh = {"ep": "LOOKT", "tries": 1}; desk.store.rows.clear(); how = _broken(desk, lambda n: n <= 2)
    assert OF.phone(sh, up(), s, wd, lambda: None, lambda inr: True, None, **how) < PA.MOVING_LEAST; sh["tries"] = 2; assert OF.phone(sh, up(), s, wd, lambda: None, lambda inr: True, None, **how) == 1.0 and len(desk.drawn) == 4
    assert OF.phone({"ep": "LOOKT"}, up(), s, wd, lambda: None, lambda inr: True, None, files=lambda: ["own_depth.onnx"], **how) == 0.0 and len(desk.drawn) == 4


def test_a_film_whose_scenes_never_move_does_not_stop_the_channel_for_good(film, cards):
    """Each try stores its drawings under new names: counted as something new, the film would wait for ever and no other be begun."""
    import datetime as dt
    p, s, wd, desk = film(12); how = _broken(desk, lambda n: True); now = core.now_utc()
    for k in range(3):
        with pytest.raises(CF.Waits): OF.step(p, s, None, wd, **how)
        assert CF._dry(p, now + dt.timedelta(days=k)) is False
    with pytest.raises(CF.Waits): OF.step(p, s, None, wd, **how)
    assert CF._dry(p, now + dt.timedelta(days=core.WAIT_D, minutes=5)) is True


def test_after_one_day_the_film_steps_aside_and_is_drawn_again_once_a_day(film, cards, monkeypatch):
    """Help desk 5, 1 Jan 2027: redrawing costs nothing; at twenty films a month six days would be four films."""
    import datetime as dt
    p, s, wd, desk = film(12); how = _broken(desk, lambda n: True); now = core.now_utc(); aside = []; real = CF._lay_aside
    with pytest.raises(CF.Waits) as x: OF.step(p, s, None, wd, **how)
    why = str(x.value); monkeypatch.setattr(CF, "_lay_aside", lambda q, w, n, **k: aside.append(q["id"]) or {"ok": False})
    assert CF._waited_out(p, why, now + dt.timedelta(hours=23)) is None and not aside
    assert CF._waited_out(p, "the money of the month is used up", now + dt.timedelta(hours=25)) is None and not aside      # another wait keeps its own days
    assert CF._waited_out(p, why, now + dt.timedelta(hours=25)) and aside == ["LOOKT"]
    monkeypatch.setattr(CF, "_lay_aside", real); monkeypatch.setattr(CF, "_close", lambda *a, **k: None); monkeypatch.setattr(CF, "_row_told", lambda q: None); assert CF._lay_aside(p, why, now)["ok"] is False
    assert list(cards) == ["comic_torn|LOOKT"] and "once a day" in cards["comic_torn|LOOKT"]
    monkeypatch.setattr(CF, "papers", lambda: [({}, p)]); noon = dt.datetime(2027, 1, 10, 12, tzinfo=dt.timezone.utc); d = {"kept": "LOOKT", "laid": core.iso(noon)}
    assert not CF._its_turn_again(d, noon + dt.timedelta(hours=20)) and CF._its_turn_again(d, noon + dt.timedelta(hours=25))
    assert OF.step(p, s, None, wd, **desk.how) and "own_torn" not in p and "own_torn_since" not in p
