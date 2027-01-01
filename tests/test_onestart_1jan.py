"""ONE START FOR A FILM AND ITS SHORTS (1 Jan 2027, whatifs/onestart.py; cell ONE_START_ON, FALSE as it ships). The machine is a stand-in with its own count; its client, its rows, the order of a film's clips and a Short's own
day are the real ones. No key, no network, no paid call; everybody here is invented."""
import copy, json, os, sys, time, types

import cv2, numpy as np, pytest

from tests.test_alive_asks_1jan import moving      # noqa: F401 - a fixture
from tests.test_free_film import WAIT, _gone, film as far      # noqa: F401 - a fixture
from tests.test_free_takes import _clip, free      # noqa: F401 - a fixture
from tests.test_freemotion import KEYS, _starts, cloud      # noqa: F401 - a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - a fixture
import whatifs
from whatifs import cloud_motion as CM, comicfilm as CF, core, flowplan as FP, freemotion as FM, onestart as ONE, paintalive as PA, paintcut as PC, scenecut as SC, setfilm as SF, shorts2 as SH

START, EACH = 0.30, 0.05      # dollars: a start, a clip


class Kill(BaseException): pass


class Up:
    """FM._Up without a client: one machine, every clip USD 0.05, every start USD 0.30; what it is told to do stands in the class."""
    starts, lots, leaves, kill, one = 0, [], None, None, None
    def __init__(self, what, wait): self.d = os.path.join(FM.WORK, "up"); os.makedirs(self.d, exist_ok=True); self.wait, self.count, self.n, self.live, self.early = wait, 0.0, 0, False, None; Up.one = self
    def up(self): return self.live
    def usd(self): return self.count
    def close(self): self.live = False
    def ask(self, order, allow, limit):
        if Up.kill == self.n: raise Kill
        if not self.live: self.live = True; self.count += START; Up.starts += 1
        at = os.path.join(self.d, str(self.n)); os.makedirs(at, exist_ok=True); takes = []; Up.lots.append([j["words"] for j in order["jobs"]])
        for j in order["jobs"]:
            with open(os.path.join(at, f"t{j['i']}_0.mp4"), "w") as f: f.write(json.dumps([j["w"], j["h"], j["n"]]))
            self.count += EACH; takes.append({"i": j["i"], "take": 0, "fault": "", "from": None, "err": "", "s": 1.0})
            with open(os.path.join(self.d, "report.json"), "w") as f: json.dump({"n": self.n, "takes": takes}, f)
            self.early(os.path.join(self.d, "report.json"), at, self.n)
            if not self.live and len(takes) < len(order["jobs"]): return {"takes": takes, "closed": True, "why": "left"}, True, at
        assert self.count <= allow + 1e-6, "an order never costs more than its row said"
        if Up.leaves == self.n: self.live = False
        self.n += 1; return {"takes": takes, "closed": True, "why": "", "load_s": 50.0}, True, at


def rows(): return [(r["ep"], r["state"], round(float(r["usd"]), 2)) for r in core.store().rows(FM.TAB)]


@pytest.fixture
def world(moving, monkeypatch, setting, tmp_path):      # noqa: F811
    """go(no) -> what its order brought: a film of 30 scenes, at whose machine the scenes in `no` are refused the first time; w.day(k) = the own day of its k-th Short."""
    for k, x in {"ONE_START_ON": "TRUE", "MOVERS": "modal", "PAINT_ALIVE_USD": "5.5", "SCENE_SHORTS": "2"}.items(): setting(k, x)
    for k in FM.KEYS: monkeypatch.setenv(k, "x")
    p, s, wd = moving([shot(n) for n in range(1, 31)]); Up.starts, Up.lots, Up.leaves, Up.kill = 0, [], None, None; kept, state, painted = {}, {"made": [], "now": None, "plan": [], "no": ""}, []; monkeypatch.setattr(FM, "WORK", str(tmp_path / "work"))
    def store(q, what, d, names, note=None): kept[q["id"], what] = ({n: open(os.path.join(d, n), "rb").read() for n in names}, json.dumps(note or {}))
    def back(q, d, only=""):
        for n, b in kept[q["id"], only][0].items(): os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True); open(os.path.join(d, n), "wb").write(b)
    def cut(script, voice, c, folder=None): return [dict(FP.marked({"w": 1080, "h": 1920, "fps": 30, "secs": x["secs"], "layers": [{"pic": "wide.png", "near": 0, "fields": [], "size": 1.0}], "cam": {"push": [1, 1]}, "shut": [[0, 0]]}, x), at=k) for k, x in enumerate(script["painted"]["shots"]) if c["i"] <= k <= c["j"]]
    def short(lid, script, sp, ups, src, lost, keep, fits, **_k):
        painted.append(sp["ep"]); assert fits(5.0)
        for x in ups:
            f = f"fields/up{x['at']}.png"; x["layers"][0]["pic"] = f; cv2.imwrite(os.path.join(src, f), np.full((160, 90, 3), 30 + x["at"], np.uint8)); sp["flow_up"]["fields"][str(x["at"])] = f
        keep(); return ups, []
    picks = [{"i": 3, "j": 8, "scene": 1, "t0": 20.0, "t1": 49.0}, {"i": 15, "j": 20, "scene": 2, "t0": 80.0, "t1": 109.0}]
    for a, b, c in ((FM, "_Up", Up), (FM, "_py", lambda: "py"), (FM, "_shape", lambda path, what: tuple(json.load(open(path)))), (SF, "_store", store), (SF, "_back", back), (SF, "_rows", lambda q: {w: {"json": n, "short_id": "x"} for (i, w), (_f, n) in kept.items() if i == q["id"]}),
                    (SC, "_state", lambda lid: copy.deepcopy(state)), (SC, "_keep", lambda lid, st, now=None: state.update(copy.deepcopy(st))), (SC, "on", lambda: True), (SC, "room", lambda now, lid="": 2), (SC, "limit", lambda: 2), (FP, "short_inr", lambda: 20.0), (SC, "pick_scenes", lambda *a, **k: copy.deepcopy(picks)), (SC, "look_pick", lambda sc, v, c, lid, **k: c), (SC, "painted_cut", cut),
                    (PC, "report", lambda *a, **k: []), (FP, "short", short), (SH, "_budget_ok", lambda *a, **k: (True, "")), (PA, "short_usd", lambda n=1: 5.0), (PA, "by_machine", lambda: False), (CM, "WHOLE_USD_MOST", 50.0)): monkeypatch.setattr(a, b, c)
    monkeypatch.setattr(SC, "carried", lambda lid, now=None: True, raising=False); monkeypatch.setitem(sys.modules, "whatifs.monday", types.SimpleNamespace(second_ok=lambda: True)); monkeypatch.setattr(whatifs, "monday", sys.modules["whatifs.monday"], raising=False)
    class w: pass
    w.p, w.s, w.wd, w.state, w.painted, w.kept, w.looks = p, s, wd, state, painted, kept, []
    def go(no=(), cut_all=False):
        seen = set(); of = {"v" + __import__("hashlib").sha256(r[1].encode()).hexdigest()[:10]: k + 1 for k, r in enumerate(PA.wanted(s["painted"]))}
        def look(part, ep, ask=None, good=None):
            w.looks.append((ep, len(part), Up.one.live if Up.one else None)); out = {}
            for (key, n), *_pics in part: ok = not (cut_all or of.get(key) in no and key not in seen); seen.add(key); out[key, n] = ok; good is None or ok or good.setdefault("why", {}).update({(key, n): "somebody vanishes"})
            return out
        monkeypatch.setattr(PA, "look", look); return ONE.held(p, s, {"units": []}, wd, lambda: PA.order(p, s, wd))
    def day(k):
        c = ONE.still(s, {"units": []}, state["plan"])[k]; d = str(tmp_path / f"day{k}"); os.makedirs(d); sp = dict(copy.deepcopy(c), ep=f"SH2027010{k}", tries=1); ups = cut(s, None, c)
        for x in ups: x["layers"][0]["pic"] = f"fields/up{x['at']}.png"; os.makedirs(os.path.join(d, "fields"), exist_ok=True); cv2.imwrite(os.path.join(d, x["layers"][0]["pic"]), np.full((160, 90, 3), 30 + x["at"], np.uint8))
        return PA.phone(sp, ups, s, d, lambda: None, lambda inr: True, film=p["id"])
    w.go, w.day = go, day; yield w
    ONE.NOW.clear(); ONE.LIE.clear()


def test_the_film_its_two_shorts_and_its_refused_scenes_are_one_start(world):
    known = world.go(no=(20, 25)); assert Up.starts == 1 and [len(x) for x in Up.lots] == [30, 6, 6, 2] and len(known["views"]) == 30
    assert world.painted == ["LOOKT-up1", "LOOKT-up2"] and [c["early"]["clips"] for c in world.state["plan"]] == [6, 6] and world.p["one_up"] == 2 and ONE.short_left_inr(world.p) == 0
    assert not Up.one.live and not ONE.NOW


def test_the_months_count_is_the_machines(world):
    world.go(no=(20, 25)); got = rows(); assert [x[:2] for x in got] == [("LOOKT", "closed"), ("LOOKT-up1", "closed"), ("LOOKT-up2", "closed"), ("LOOKT", "closed")] and [x[2] for x in got] == [1.8, .3, .3, .1]
    assert sum(x[2] for x in got) == pytest.approx(Up.one.count) and FM.used_usd() == pytest.approx(Up.one.count)


def test_a_short_moves_on_its_own_day_by_the_clips_made_with_its_film(world, monkeypatch):
    world.go(); n = Up.starts; monkeypatch.setattr(FM, "takes", lambda *a, **k: pytest.fail("no machine is asked")); monkeypatch.setattr(PA, "short_usd", lambda k=1: 0.0)
    assert world.day(0) == 1.0 and world.day(1) == 1.0 and Up.starts == n      # and this though the month has no dollar left for a Short


def test_the_films_own_last_looks_come_before_a_second_short(world, monkeypatch):
    most = lambda: ONE._most(world.p, core.now_utc()); back = ONE._back(world.p); assert back > 0; asked = []
    left = lambda inr: monkeypatch.setattr(CF, "_fits", lambda p, need, *a, **k: asked.append(need) or need <= inr + 1e-9)
    left(40.0 + back); assert most() == 2; left(40.0 + back - 1); assert most() == 1 and asked[-1] == 40.0 + back      # both Shorts would fit the stop only if its own last looks were forgotten
    left(999.0); monkeypatch.setattr(sys.modules["whatifs.monday"], "second_ok", lambda: False); assert most() == 1
    monkeypatch.delattr(SC, "carried"); assert most() == 1      # nobody can say it: the first alone


def test_while_the_films_share_the_machine_only_the_first_short_goes_with_its_film(world, monkeypatch):
    monkeypatch.setattr(SC, "carried", lambda lid, now=None: False); monkeypatch.setattr(SC, "look_pick", lambda sc, v, c, lid, limit=2, **k: c[:limit])
    world.go(); assert Up.starts == 1 and [len(x) for x in Up.lots] == [30, 6] and world.painted == ["LOOKT-up1"] and len(world.state["plan"]) == 1      # a second one waits for strangers who watch: it may never be made


def test_the_chooser_sees_the_paintings_where_it_can_look(world, monkeypatch):
    seen = []; script = {"painted": {"shots": [{"t0": 5.0 * n, "t1": 5.0 * n + 4.5, "layers": [{"place": f"s{n}"}]} for n in range(1, 31)], "fields": {f"s{n}": {"pic": f"fields/s{n}.png"} for n in range(1, 31)}}}; c = [{"t0": 20.0, "t1": 49.0}, {"t0": 80.0, "t1": 109.0}]
    got = ONE._boards(lambda a, boards=None: 0, script, c, world.wd)["boards"]; assert len(got) == 2 and all(cv2.imread(x).shape == (288, 1536, 3) for x in got) and ONE._boards(lambda a: 0, script, c, world.wd) == {} and ONE._boards(lambda a, boards=None: 0, {}, c, world.wd) == {}


def test_what_a_painted_short_writes_on_its_films_row_is_far_from_the_cells_end(tmp_path, monkeypatch, setting):
    from tests.test_flowplan_30dec import answer, film
    from whatifs import paintfilm as PF
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt)); script = PF.prepare(p, script, v, wd); S_ = script["painted"]["shots"]; keeps = []; sp = {"ep": "FLOWFILM-up1", "flow_up": {"fields": {}, "tried": {}}}
    ups = [{"w": 1080, "h": 1920, "fps": 30, "secs": x["secs"], "at": k, "layers": [{"pic": "wide.png"}], "cam": {"push": [1, 1]}} for k, x in enumerate(S_[:8])]
    FP.short("FLOWFILM", script, sp, ups, wd, [], lambda: keeps.append(len(json.dumps(sp["flow_up"]))), lambda inr: True); print("LETTERS", max(keeps), "for", len(ups), "scenes"); assert sp["flow_up"]["fields"] and 2 * max(keeps) < ONE.ROW_MOST / 2


def test_a_no_at_the_first_twelve_paints_no_short(world):
    world.go(cut_all=True); assert not world.painted and not world.state["plan"] and "one_up" not in world.p and all(r[0] == "LOOKT" for r in rows())


def test_a_painting_that_comes_too_late_leaves_the_short_its_own_start(world, monkeypatch):
    real = FP.short
    def slow(*a, **k): Up.leaves = 0; return real(*a, **k)      # the film's order is over and the wait as well before the painting is there
    monkeypatch.setattr(FP, "short", slow); known = world.go(); assert len(known["views"]) == 30 and Up.starts == 1 and [len(x) for x in Up.lots] == [30] and all(r[1] == "closed" for r in rows())
    c = world.state["plan"][0]; assert c["flow_up"]["fields"] and not ONE.waiting(dict(c, ep="SHX")) and ONE.door("SHX") is FM.takes      # its paintings are kept, its clips it asks for itself


def test_a_job_killed_between_two_orders_leaves_nothing_twice(world):
    def killed(self): raise Kill      # the job dies while the first Short's order is at the machine
    world_join = ONE._One.join; ONE._One.join = lambda self: killed(self) if self.thread else world_join(self)
    try:
        with pytest.raises(Kill): world.go(no=(20,))
    finally: ONE._One.join = world_join
    assert not Up.one.live and not ONE.NOW and [x[:2] for x in rows()] == [("LOOKT", "closed"), ("LOOKT-up1", "open"), ("LOOKT-up2", "open")]      # the film's row at its count, the others at their most until the meter tells
    assert ("LOOKT", "alive") in world.kept and len(json.loads(world.kept["LOOKT", "alive"][1])["alive"]["views"]) >= 12 and not any(c["early"].get("clips") for c in world.state["plan"])


@pytest.mark.parametrize("no", [(), (20, 25)])
def test_the_machine_dies_after_the_film_and_the_film_goes_on(world, monkeypatch, no):
    Up.leaves = 0; cold = []
    def takes(what, jobs, ep, film=None, watch=None):
        cold.append((ep, len(jobs))); out = {}
        for j in jobs: out[j["key"]] = [os.path.join(world.wd, j["key"] + "_cold.mp4")]; open(out[j["key"]][0], "w").write("x")
        return out
    monkeypatch.setattr(FM, "takes", takes); known = world.go(no=no); assert len(known["views"]) == 30 and cold == ([("LOOKT", 2)] if no else [])      # the refused ones by a start of their own, as before; never a start for a Short from here
    assert rows() == [("LOOKT", "closed", 1.8)] and not any(c["early"].get("clips") for c in world.state["plan"])


def test_switched_off_nothing_is_another_than_before(world, setting, monkeypatch):
    """Not one byte: the same function makes the clips, with the same words in the same order, and no row, no Short and no mark of this module comes up."""
    assert core.DEFAULTS["ONE_START_ON"][0] == "FALSE"; setting("ONE_START_ON", "FALSE"); asked = []
    def takes(what, jobs, ep, film=None, watch=None): asked.append((what, ep, film, [dict(j) for j in jobs])); return {}
    monkeypatch.setattr(FM, "takes", takes); assert ONE.door("LOOKT") is takes; go = lambda: 7; assert ONE.held({"id": "X"}, {}, {}, "", go) == 7 and not ONE.NOW
    known = world.go(); q, s2 = {"id": "LOOKT", "flags": {}}, world.s; plain = PA.order(q, s2, world.wd, take=takes); assert len(asked) == 2 and asked[0] == asked[1] and json.dumps(known, sort_keys=True) == json.dumps(plain, sort_keys=True)
    plan = [{"scene": 1}]; assert ONE.still({}, {}, plan) is plan and not ONE.waiting({}) and ONE.lies({"ep": "S"}) == 0 and ONE.short_left_inr({}) == FP.short_inr() and not rows() and not world.painted and "one_up" not in world.p


def test_what_was_chosen_with_the_film_is_dropped_or_painted_anew_when_the_film_changed(world):
    world.go(); v = {"units": []}; plan = world.state["plan"]; assert [bool(c.get("early")) for c in ONE.still(world.s, v, plan)] == [True, True]
    world.s["painted"]["shots"][4]["flow"]["place"] = "a cellar"; got = ONE.still(world.s, v, plan); assert [bool(c.get("early")) for c in got] == [False, True] and "flow_up" not in got[0] and got[0]["scene"] == 1
    assert ONE.still(world.s, {"units": [{"line": 3, "words": [{"s": 1, "e": 2}]}]}, plan)[0]["scene"] == 2      # its voice was spoken anew: that cut is no more


# ------------------------------------------------------------------ with the real client beside a stand-in of the rented machine
def test_the_real_client_keeps_one_machine_for_three_orders(free, monkeypatch, tmp_path):      # noqa: F811
    free.on(meter=1.0); one = ONE._One({"id": "SHF"}, {}, {}, str(tmp_path)); one.full = True; go = lambda *k: one.takes("clip", [_clip(tmp_path, x, tries=1, looked=True) for x in k], "SHF", film=5.0)
    assert sorted(go("a", "b")) == ["a", "b"]; assert one.up(), {k: x for k, x in one.u._r("report.json").items() if k != "takes"}; o = one.open([_clip(tmp_path, "c", tries=1, looked=True)], "SHF-up1", 2.0, 2.0, False); one.run(o); assert sorted(one.shut(o)) == ["c"] and sorted(go("d")) == ["d"]; d = one.u.d; one.end()
    assert len(_starts(free)) == 1 and not one.up() and not os.path.isdir(d); got = core.store().rows(FM.TAB); assert [r["ep"] for r in got] == ["SHF", "SHF-up1", "SHF"] and all(r["state"] == "closed" and float(r["usd"]) <= float(r["usd_most"]) for r in got)
    assert sum(float(r["usd"]) for r in got) == pytest.approx(one.u.usd(), abs=.002)
