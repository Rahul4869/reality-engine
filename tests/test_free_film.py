"""FELTM (23 Dec 2026, FILM_AGENT_BUILD): one film asks its machines several times. The machines here outlive their client, as rented ones do, and are told nothing when it is gone: only their own code ends
them. Each one writes the time into a file while it lives, so "it is gone" is seen, not believed. Modal's client and the models are stand-ins (tests/fake_modal); no key, no network, no money."""
import glob, inspect, json, os, subprocess, sys, textwrap, time
import pytest
from whatifs import cloud_motion as CM, cloud_pictures as CP, core, freemotion as FM, shorts2 as SH
from tests.test_freemotion import FAKES, KEYS, ROOT, WORKSPACE, _heard, _rows, _starts, _still, cloud      # noqa: F401 - fixture
from tests.test_free_takes import _clip, _edit, _scene, free                                             # noqa: F401 - fixture

WAIT = 2


@pytest.fixture
def film(free, monkeypatch, tmp_path):
    """(its machines, a maker of films with so many dollars left): the wait is two seconds, no proof and no switch is asked for, there is no Sheet."""
    monkeypatch.setattr(FM, "WAIT_S", {"scene": WAIT, "edit": WAIT, "clip": WAIT}); monkeypatch.setattr(FM, "SEEN", {}); made = []; on = free.on
    def with_meter(**cfg): return on(**dict({"meter": 1.0}, **cfg))
    def make(left=4.0): f = FM.Film("SHFILM", str(tmp_path / f"wd{len(made)}"), left); made.append(f); return f
    monkeypatch.setattr(FM, "store", lambda: 1 / 0); free.on = with_meter; yield free, make      # a film's job may have no Sheet
    for f in made: f.close()


def _alive(c, last=0.6):
    """How many machines wrote the time within the last moments."""
    n = 0
    for p in glob.glob(c.log + ".*.alive"):
        try: n += time.time() - os.path.getmtime(p) < last
        except OSError: pass
    return n
def _gone(c, within, last=0.6):
    t = time.time()
    while time.time() - t < within:
        if not _alive(c, last): return round(time.time() - t, 1)
        time.sleep(0.1)
    pytest.fail(f"a machine is still up after {within} s")


# ------------------------------------------------------------------ FIRST: none stays up
def test_the_machine_goes_when_the_film_ends(film, monkeypatch):
    """At once, not when its wait is over."""
    c, make = film; c.on(); monkeypatch.setattr(FM, "WAIT_S", dict(FM.WAIT_S, scene=60)); f = make(); assert f.pictures([_scene("a", n=1)])["ok"] and _alive(c) == 1; time.sleep(0.3)      # a moment of waiting, or a quick PC counts nothing
    r = f.close(); assert r["ok"] and r["usd"] > 0 and r["files"] == []; _gone(c, 2)


def test_the_machine_goes_when_nobody_asks(film):
    c, make = film; c.on(); f = make(); f.pictures([_scene("a", n=1)]); assert _alive(c) == 1; _gone(c, WAIT + 3); assert not f.m["scene"].up()      # the client's clock


JOB = """
import json, os, sys, time
sys.path.insert(0, {root!r}); os.environ["WI_FAKE"] = "1"
from whatifs import core, freemotion as FM
core.DEFAULTS["FREE_MOTION_ON"] = ("TRUE", "")      # the job of its own reads what ships, and the free machines ship switched off (24 Dec 2026)
env = json.loads({env!r}); FM._env = lambda: env; FM._py = lambda: sys.executable; os.environ.update({keys!r}); FM.WAIT_S = dict(scene={wait}, edit={wait}, clip={wait})
f = FM.Film("SHCRASH", {wd!r}, 4.0); r = f.pictures([{job!r}]); print("HAVE", r["ok"], flush=True)
{then}
"""
def _crash(c, tmp_path, then, words="the man on the ice"):
    c.on(); src = textwrap.dedent(JOB).format(root=str(ROOT), env=json.dumps({**{k: v for k, v in os.environ.items() if k in ("SYSTEMROOT", "TEMP", "TMP")}, **FM._env()}), keys=KEYS, wait=WAIT, wd=str(tmp_path / "crash"), job=_scene("a", words, n=1), then=then)
    p = subprocess.Popen([sys.executable, "-c", src], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=str(ROOT)); return p

def test_the_machine_goes_when_the_job_is_killed(film, tmp_path):
    c, _m = film; p = _crash(c, tmp_path, "time.sleep(60)"); out = ""
    while "HAVE" not in out: out = p.stdout.readline(); assert out or p.poll() is None
    assert "True" in out and _alive(c) == 1; p.kill(); p.wait(); _gone(c, WAIT + CM.SPARE + 3)


def test_the_machine_ends_itself_when_job_and_client_are_both_killed(film):
    """Nobody is left to close anything: the client is killed too, and Modal's own end of an idle machine never comes here."""
    c, make = film; c.on(); f = make(); f.pictures([_scene("a", n=1)]); f.m["scene"].p.kill(); f.m["scene"].p.wait(); assert _alive(c) == 1; time.sleep(1.0); assert _alive(c) == 1      # it does not know
    assert _gone(c, WAIT + CM.SPARE + 3) >= 0; r = f.close(); assert r["usd"] > 0      # what it can have cost is owed


def test_no_machine_waits_past_the_films_stop(film, monkeypatch):
    """A minute to wait, but the film's money is gone after a few seconds of it: the client closes the machine; with the client killed, the machine ends itself."""
    c, make = film; c.on(); u = CP.MODELS["scene"]["usd_s"]; monkeypatch.setattr(FM, "WAIT_S", dict(FM.WAIT_S, scene=60)); real = FM._Up.ask
    def tight(up, order, allow, limit): allow = min(allow, up.usd() + 12 * u) if up.up() else allow; return real(up, dict(order, allow=allow), allow, limit)
    monkeypatch.setattr(FM._Up, "ask", tight)
    for killed in (False, True):
        f = make(); assert f.pictures([_scene("a", n=1)])["ok"]; p = f.m["scene"].p; r = f.pictures([_scene("b", n=1)]); assert r["ok"] and "warm" in r["note"], r; assert _alive(c, 2.0) == 1
        if killed: p.kill(); p.wait()
        assert _gone(c, 12 + (CM.TAIL + 3 if killed else 3)) < 30; f.close(); _gone(c, 12, 2.0)      # a slow machine writes its time late: the next round starts when the last one is surely gone


def test_a_film_without_money_starts_nothing(film):
    c, make = film; c.on(); r = make(0.15).pictures([_scene("a", n=1)]); assert not r["ok"] and "money" in r["note"] and _starts(c) == []


# ------------------------------------------------------------------ one start, several asks
@pytest.fixture
def long(film, monkeypatch): monkeypatch.setattr(FM, "WAIT_S", dict(scene=20, edit=20, clip=20)); return film      # for the tests where a slow PC must not outlast the wait


def test_a_warm_ask_is_priced_without_a_start(long, monkeypatch, tmp_path):
    """The last asks of a film are small: what a new start costs is not asked of them, and a new one is not started on so little."""
    c, make = long; c.on(); monkeypatch.setattr(FM, "WAIT_S", dict(FM.WAIT_S, scene=300)); left = [4.0]; f = make(lambda: left[0]); f.pictures([_scene("a", n=1)]); left[0] = 0.05 + f.usd() - f.told + 0.02; r = f.pictures([_scene("b", n=1)]); assert r["ok"] and "warm" in r["note"], r
    r = f.edit([_edit("a", [_still(tmp_path / "s.png")], n=1)]); assert not r["ok"] and "money" in r["note"] and len(_starts(c)) == 1


def test_a_second_ask_finds_the_machine_warm_and_pays_no_load(long):
    c, make = long; c.on(); f = make(); a = f.pictures([_scene("a"), _scene("b")]); time.sleep(1.0); b = f.pictures([_scene("c"), _scene("d")])
    assert a["ok"] and b["ok"] and len(a["files"]) == len(b["files"]) == 4, (a, b)
    assert len(set(a["files"] + b["files"])) == 4 * 2 and all(os.path.isfile(x) and x.startswith(f.wd) for x in a["files"] + b["files"])
    m = _starts(c); assert len(m) == 1 and m[0]["max_containers"] == 1 and m[0]["window"] == 20 + 2 * CM.SPARE and "loaded" in a["note"] and "warm" in b["note"]
    u = CP.MODELS["scene"]["usd_s"]; assert a["usd"] > (CM.START_S + CM.TAIL) * u > b["usd"] >= 1.0 * u                                                 # the start on the first; the second of waiting on the second
    z = f.close(); assert f.usd() == pytest.approx(a["usd"] + b["usd"] + z["usd"], abs=2e-3)      # nothing of the count is told to nobody, nothing twice


def test_edits_and_clips_stay_warm_as_well(long, tmp_path):
    c, make = long; c.on(); f = make(); s = _still(tmp_path / "s.png")
    e = [f.edit([_edit("a", [s], n=1)]), f.pictures([_edit("a", [s], n=1)])]; k = [f.clips([_clip(tmp_path, "0", tries=1), _clip(tmp_path, "1", after="0", tries=1)]) for _ in (0, 1)]
    assert all(r["ok"] for r in e + k), (e, k); assert sorted(x["name"] for x in _starts(c)) == ["edits_it", "takes_it"] and all("warm" in r["note"] for r in (e[1], k[1])) and len(k[1]["files"]) == 2


def test_after_the_wait_a_new_one_is_started_and_the_wait_is_owed(film):
    c, make = film; c.on(); f = make(); f.pictures([_scene("a", n=1)]); time.sleep(WAIT + 2.5); b = f.pictures([_scene("b", n=1)])
    assert b["ok"] and len(_starts(c)) == 2 and "loaded" in b["note"] and "waited for nothing" in b["note"]


def test_a_machine_taken_away_between_two_asks_is_replaced_and_both_are_counted(long):
    c, make = long; c.on(reaped=True); f = make(); a = f.pictures([_scene("a", n=1)]); b = f.pictures([_scene("b", n=1)]); u = CP.MODELS["scene"]["usd_s"]
    assert b["ok"] and "loaded" in b["note"] and len(_starts(c)) == 2 and b["usd"] > (CM.START_S + CM.TAIL) * u and a["usd"] > (CM.START_S + CM.TAIL) * u


def test_all_machines_together_stay_inside_what_is_left(long, monkeypatch, tmp_path):
    c, make = long; c.on(); left = [4.0]; f = make(lambda: left[0]); asked = []; real = FM._Up.ask
    def ask(u, order, allow, limit): asked.append((allow - u.told) + sum(o.most() - o.told for o in f.m.values() if o is not u)); return real(u, order, allow, limit)
    monkeypatch.setattr(FM._Up, "ask", ask)
    for r in (lambda: f.pictures([_scene("a", n=1)]), lambda: f.edit([_edit("a", [_still(tmp_path / "s.png")], n=1)]), lambda: f.clips([_clip(tmp_path, "0", tries=1)])):
        if len(asked) == 2: left[0] = CM.takes_s([dict(_clip(tmp_path, "0", tries=1), i=0, n=CM.grid(2.0))], False) * CM.RATE * 1.1 + sum(o.most() - o.told for o in f.m.values()) + 0.02      # for the last one it is just enough, the others' waits with it
        x = r(); assert x["ok"], x; assert asked[-1] <= left[0] + 1e-6; left[0] -= x["usd"]
    left[0] = 0.02; assert not f.clips([_clip(tmp_path, "0", tries=1)])["ok"] and len(asked) == 3 and _alive(c) == 3      # nothing is left: no order goes out, not even to a warm one


# ------------------------------------------------------------------ the seam
def test_a_bad_order_is_answered_not_raised_and_costs_nothing(film, monkeypatch, tmp_path):
    c, make = film; c.on(); f = make()
    for r in (f.pictures(None), f.pictures([]), f.pictures(["a"]), f.pictures([{"words": "no key"}]), f.pictures([_scene("a", w="wide")]), f.edit([_edit("a", [])]), f.edit([_edit("a", [str(tmp_path / "none.png")])]),
              f.clips([_clip(tmp_path, "0", w=500)]), f.clips([_clip(tmp_path, "1", after="9")]), f.pictures([_scene("a"), _scene("b", "")])):
        assert set(r) == {"ok", "usd", "files", "note"} and r["ok"] is False and r["usd"] == 0 and r["files"] == [] and 0 < len(r["note"]) <= 300, r
    assert _starts(c) == []; monkeypatch.setattr(FM, "_order", lambda *a: 1 / 0); assert "ZeroDivisionError" in f.pictures([_scene("a")])["note"]


def test_what_breaks_over_there_is_said_with_what_it_cost(film):
    c, make = film; c.on(); f = make(); r = f.pictures([_scene("a", "BADSCENE", 1), _scene("b", "BADSCENE too", 1), _scene("c", n=1)]); assert not r["ok"] and r["usd"] > 0 and "broke" in r["note"]; _gone(c, 3)
    r = f.pictures([_scene("a", "FLATSCENE", 1), _scene("c", n=1)]); assert r["ok"] and len(r["files"]) == 1 and "a:flat" in r["note"]
    c.on(refuse="ResourceExhaustedError"); f.close(); r = f.pictures([_scene("a")]); assert not r["ok"] and "credit" in r["note"] and r["usd"] < 0.06


def test_the_accounts_meter_is_the_months_stop_where_there_is_no_sheet(film):
    c, make = film; c.on(meter=FM.stop_usd() - 0.01); r = make().pictures([_scene("a")]); assert not r["ok"] and "credit" in r["note"] and _starts(c) == []
    c.on(meter=1.0); c.cfg.pop("meter"); r = make().pictures([_scene("a")]); assert not r["ok"] and "meter" in r["note"] and _starts(c) == []      # it cannot be read: nothing is started


def test_with_a_tab_the_months_count_stands_and_every_ask_is_booked(film, monkeypatch):
    """The maker's job of FILM_AGENT holds rows that were given to it: the month's count so far, and what it books itself is carried to the job that has the Sheet."""
    c, make = film; monkeypatch.setattr(FM, "store", core.store); c.on(); c.cfg.pop("meter"); f = make(); f.ep = "SHBOOKED"; FM.book("BEFORE", 1.0)
    a = f.pictures([_scene("a", n=1)]); time.sleep(0.3); b = f.pictures([_scene("b", n=1)]); time.sleep(0.3); z = f.close(); r = [x for x in _rows() if x["ep"] == "SHBOOKED"]      # each wait long enough to cost something at four decimals
    assert a["ok"] and b["ok"] and len(r) == 3 and len({x["run"] for x in r}) == 3      # the meter cannot be read, the count can
    assert sum(float(x["usd"]) for x in r) == pytest.approx(f.usd(), abs=1e-3) and [int(x["asked"]) for x in r] == [1, 1, 0] and all(x["state"] == "closed" for x in r)
    FM.book("OTHER", FM.stop_usd() - FM.used_usd() - 0.01); n = len(_starts(c)); q = make().pictures([_scene("c", n=1)]); assert not q["ok"] and "money" in q["note"] and len(_starts(c)) == n


def test_his_switch_shuts_them(film, setting):
    c, make = film; c.on(); setting("FREE_MOTION_ON", "FALSE"); r = make().pictures([_scene("a", n=1)]); assert not r["ok"] and "switched off" in r["note"] and _starts(c) == []


def test_the_makers_job_is_the_seams(film):
    c, _m = film; c.on(); job = type("Job", (), {"wd": str(_m().wd), "left_usd": 4.0, "topic": "ice"})(); f = FM.film(job); assert FM.film(job) is f and f.pictures([_scene("a", n=1)])["ok"]; job.left_usd = 0.0
    assert not FM.film(job).pictures([_scene("b", n=1)])["ok"]; assert f.close()["ok"]


# ------------------------------------------------------------------ the shelf
def test_every_take_lies_on_the_films_shelf_and_another_job_fetches_it(film, tmp_path):
    told = tmp_path / "printed.txt"
    c, make = film; real = FM._env; FM._env, was = (lambda: dict(real(), FREE_MOTION_SHELF=c.log + ".shelf")), FM._env
    try:
        with _heard(told): c.on(); f = make(); r = f.pictures([_scene("a"), _scene("b", "FLATSCENE", 1)]); core.flush_log()
        got = FM.fetch(f.run, str(tmp_path / "got")); assert [os.path.basename(x) for x in got] == ["scene1_a_s1.jpg", "scene1_a_s2.jpg", "scene1_b_s1_flat.jpg"]
        with open(got[0], "rb") as x, open(r["files"][0], "rb") as y: assert x.read() == y.read()
        p = tmp_path / "film.txt"; p.write_text("the film"); assert FM.lay(f.run, [str(p)]) == 1 and len(FM.fetch(f.run, str(tmp_path / "again"))) == 4 and FM.fetch("another-run", str(tmp_path / "none")) == []
    finally: FM._env = was
    out = told.read_text() + r["note"]; assert WORKSPACE not in out and "modal.com" not in out and "the man on the ice" not in out and not any(v in out for v in KEYS.values())


# ------------------------------------------------------------------ the two guards of a clip
def test_no_clip_without_its_word_check_and_its_look(film, monkeypatch, tmp_path, setting):
    import whatifs; monkeypatch.setitem(sys.modules, "whatifs.filmtools", None); monkeypatch.delattr(whatifs, "filmtools", raising=False)      # the join (23 Dec 2026): a tree without the agent's tools
    c, make = film; c.on(); f = make(); looks = []; says = {"r": {"ok": False, "shows": True, "clean": False, "why": "a third hand", "show": ""}}
    monkeypatch.setattr(SH, "_picture_eye", lambda img, say, pic, ep, *a: looks.append(img) or says["r"]); setting("SHORT_PICTURE_MEND_ON", "FALSE"); setting("SHORT_STILLS_LOOK_ON", "FALSE")      # the pipeline's switches of the look do not reach it
    r = f.clips([_clip(tmp_path, "0", "he is torn apart, blood and gore everywhere")]); assert not r["ok"] and "words" in r["note"] and looks == []      # the words first: no look is paid for them
    r = f.clips([_clip(tmp_path, "0")]); assert not r["ok"] and "third hand" in r["note"] and len(looks) == 1
    for bad in (None, SH.PICTURE_SLOW): says["r"] = bad; r = f.clips([_clip(tmp_path, "1")]); assert not r["ok"] and "no answer" in r["note"]
    assert _starts(c) == []
    says["r"] = {"ok": False, "shows": False, "clean": True, "why": "no wind yet", "show": ""}; n = len(looks); assert f.clips([_clip(tmp_path, "2", tries=1)])["ok"] and f.clips([_clip(tmp_path, "2", tries=1)])["ok"] and len(looks) == n + 1 and not f.clips([_clip(tmp_path, "2", shows="a man in the wind")])["ok"]      # "shows" counts when it is said what it should show
    says["r"] = {"ok": False, "shows": True, "clean": False, "why": "melted", "show": ""}; assert not f.clips([_clip(tmp_path, "3", first=_clip(tmp_path, "2")["first"], last=_still(tmp_path / "l.png", 9))])["ok"]      # the last picture too


def test_a_film_with_the_agents_tools_asks_their_look(film, monkeypatch, tmp_path):
    """filmtools.seen (part K): the agent's job has no key for the picture eye; its own look keeps its answers beside the film. An answer that is a reason, or a look that breaks, is a no."""
    c, make = film; c.on(); f = make(); asked = []; says = [""]
    def seen(job, r, path): asked.append((job.wd, job.ep)); return says[0] if isinstance(says[0], str) else 1 / 0
    import whatifs; stub = type("T", (), {"seen": staticmethod(seen)}); monkeypatch.setattr(whatifs, "filmtools", stub, raising=False)
    monkeypatch.setitem(sys.modules, "whatifs.filmtools", stub); monkeypatch.setattr(SH, "_picture_eye", lambda *a: pytest.fail("not this one"))
    says[0] = "it shows a wound"; r = f.clips([_clip(tmp_path, "0")]); assert not r["ok"] and "a wound" in r["note"] and asked == [(f.wd, f.ep)]
    says[0] = None; r = f.clips([_clip(tmp_path, "0")]); assert not r["ok"] and r["usd"] == 0 and _starts(c) == []; says[0] = ""; assert f.clips([_clip(tmp_path, "0", tries=1)])["ok"]


def test_the_shorts_own_road_has_the_same_two_guards(free, monkeypatch, tmp_path):
    free.on(); monkeypatch.setattr(FM, "SEEN", {}); monkeypatch.setattr(SH, "_picture_eye", lambda *a: None); assert FM.clips([_clip(tmp_path, "0")], "SHG1") == {} and _starts(free) == [] and _rows() == []
    names = set(inspect.signature(FM.Film.clips).parameters) | set(inspect.signature(FM.Film.__init__).parameters) | set(inspect.signature(FM.clips).parameters); assert names == {"self", "jobs", "ep", "wd", "left"}      # no word of a caller switches them off


def test_the_wait_is_the_cells_or_the_load_it_saves(setting):
    assert FM._wait_s("scene") <= CP.MODELS["scene"]["load_s"] and FM._wait_s("edit") <= CP.MODELS["edit"]["load_s"] and FM._wait_s("clip") <= CM.TAKES_LOAD_S      # longer costs more than a new start


def test_the_second_job_books_the_film():
    FM.book("SHBOOK", 1.234, 9, 8); r = [x for x in _rows() if x["ep"] == "SHBOOK"]; assert len(r) == 1 and float(r[0]["usd"]) == 1.234 and FM.used_usd() >= 1.234
