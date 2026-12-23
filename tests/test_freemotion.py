"""FREE MOTION (22 Dec 2026): an open model on Modal's monthly free credit makes a form-D Short's clips, all in one call on one machine, and today's
maker makes every shot it does not bring home. The child process, the machine's own meter and the checks are the real ones; only Modal's client and the
model are stand-ins (tests/fake_modal), and the stand-in prints his workspace's name wherever the real client could. No key, no network, no money."""
import base64, contextlib, datetime as dt, glob, json, os, re, subprocess, sys, time
import numpy as np, pytest, yaml
from PIL import Image
from whatifs import cloud_motion as CM, core, dash as DS, freemotion as FM, governor as G, looks as LK, sellers as SL, shorts2 as SH
from tests import test_s1d_look as LT
from tests.test_p1_share import month as january          # his Sheet of 18 December, form D alone, long videos shut

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKES = os.path.join(ROOT, "tests", "fake_modal")
WORKSPACE = "his-private-workspace"
KEYS = {"MODAL_TOKEN_ID": "ak-made-up-for-tests", "MODAL_TOKEN_SECRET": "as-made-up-for-tests"}


def _still(path, seed=0):
    rng = np.random.default_rng(seed); a = rng.integers(40, 200, (32, 18, 3), dtype=np.uint8)
    Image.fromarray(a).resize((288, 512), Image.BICUBIC).save(path); return str(path)


def _rows(): return core.store().rows("Free_Motion")
def _starts(cloud): return [json.loads(x) for x in open(cloud.log)] if os.path.exists(cloud.log) else []


class Cloud:
    """The switch on, the proof passed, the two keys and the stand-in where the real client would be."""
    def __init__(self, setting, mp, tmp): self.setting, self.mp, self.tmp, self.log, self.cfg = setting, mp, tmp, str(tmp / "machines.jsonl"), {}
    def on(self, **cfg):
        self.cfg = cfg; self.setting("FREE_MOTION_ON", "TRUE"); self.setting("FREE_MOTION_PROOF", "2026-12-23T10:00:00Z pass USD 0.60")
        for k, v in KEYS.items(): self.mp.setenv(k, v)
        self.mp.setattr(FM, "_py", lambda: sys.executable); real = FM._env
        self.mp.setattr(FM, "_env", lambda: dict(real(), PYTHONPATH=FAKES, FAKE_MODAL=json.dumps(self.cfg), FAKE_MODAL_LOG=self.log, FREE_MOTION_WEIGHTS=str(self.tmp)))
        return self
    def jobs(self, *words, start=0.0):
        return [{"i": n, "img": _still(self.tmp / f"f{n}.png", n), "text": w, "start": start + 3.0 * n, "secs": 5.0, "seed": 7 + n} for n, w in enumerate(words)]


@pytest.fixture
def cloud(setting, monkeypatch, tmp_path):
    for k in KEYS: monkeypatch.delenv(k, raising=False)
    monkeypatch.delenv("SHORT_T0", raising=False)
    return Cloud(setting, monkeypatch, tmp_path)


# ------------------------------------------------------------------ chosen
def test_every_clip_of_a_short_comes_home_from_one_machine(cloud, tmp_path):
    cloud.on(); got = FM.clips("SHFM1", cloud.jobs("the wind blows", "the dust rolls", "the man runs"), str(tmp_path))
    assert sorted(got) == [0, 1, 2]
    for i, p in got.items(): assert os.path.isfile(p) and FM.read(p)[1:] == (480, 832, 125)
    m = _starts(cloud); assert [x["name"] for x in m] == ["film_it"] and m[0]["gpu"] == "B200" and not m[0]["retries"] and m[0]["max_containers"] == 1
    r = _rows(); assert len(r) == 1 and r[0]["run"] == "SHFM1" and r[0]["state"] == "closed" and int(r[0]["asked"]) == int(r[0]["used"]) == 3
    assert 0 < float(r[0]["usd"]) < float(r[0]["usd_most"]) <= 1.5
    assert m[0]["timeout"] <= float(r[0]["usd_most"]) / CM.RATE                                       # Modal's own time-out is set from the money


def test_the_live_make_takes_them_and_buys_nothing(cloud, monkeypatch, setting, tmp_path):
    setting("SHORT_PICTURE_MEND_ON", "FALSE"); cloud.on(); ep = "SHFM2"
    _b, shots, _s, err = LT._make(tmp_path, monkeypatch, setting, ep); assert err is None, err
    paid = [s for s in shots if s.get("type") == "kling" and s.get("src") == "picture"]
    assert len(paid) >= 1 and LT.CLIPS == [] and len(_starts(cloud)) == 1                                # not one bought, one machine
    for s in paid: assert FM.read(str(tmp_path / ep / f"c{s['i']}.mp4"))[1:] == (480, 832, 125)
    rows = [r for r in LT._rows(ep) if r["item"] == "hero_clip"]
    assert len(rows) == len(paid) and {r["provider"] for r in rows} == {"modal"} and all(float(r["inr"]) == 0 for r in rows)      # Rs 0, each on record


def test_the_shots_are_the_same_with_the_switch_on_and_off(cloud, monkeypatch, setting, tmp_path):
    setting("SHORT_PICTURE_MEND_ON", "FALSE"); (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()      # one id: the offline voice's speed hangs on it
    _b, off, _s, err = LT._make(tmp_path / "a", monkeypatch, setting, "SHFM3"); assert err is None
    bought = list(LT.CLIPS); assert bought and not os.path.exists(cloud.log) and _rows() == []              # off, as shipped: no process, no row, today's maker
    cloud.on(refuse="AuthError"); _b, on, _s, err = LT._make(tmp_path / "b", monkeypatch, setting, "SHFM3"); assert err is None
    assert len(_starts(cloud)) == 0 and len(_rows()) == 1 and on == off                                      # asked, refused - and the same shots, words and order ...
    assert [(c["kind"], c["text"], c["i"], c["seed"]) for c in LT.CLIPS] == [(c["kind"], c["text"], c["i"], c["seed"]) for c in bought]      # ... bought word for word as with the switch off


# ------------------------------------------------------------------ the money
def test_the_stop_is_asked_before_a_machine_starts(cloud, tmp_path):
    cloud.on(); jobs = cloud.jobs("the wind blows"); mk = FM.month()
    core.store().append("Free_Motion", [{"run": "SHOLD", "month": mk, "ep": "SHOLD", "state": "closed", "usd_most": 1.5, "usd": 17.9}])
    assert FM.clips("SHFM4", jobs, str(tmp_path)) == {} and _starts(cloud) == [] and len(_rows()) == 1
    cloud.setting("FREE_MOTION_USD_MONTH", "40"); assert FM.stop_usd() == 30.0                               # a cell can never take it past the credit itself
    core.store().append("Free_Motion", [{"run": "SHOLD2", "month": mk, "ep": "SHOLD2", "state": "closed", "usd_most": 12, "usd": 12}])
    assert FM.clips("SHFM4B", jobs, str(tmp_path)) == {} and _starts(cloud) == []


def test_a_crashed_job_leaves_its_most_on_the_count(cloud, monkeypatch, tmp_path):
    cloud.on(); jobs = cloud.jobs("the wind blows")
    class Cancelled(BaseException): pass
    seen = []
    def die(*a, **k): seen.extend(_rows()); raise Cancelled()
    monkeypatch.setattr(FM, "_child", die)
    with pytest.raises(Cancelled): FM.clips("SHFM5", jobs, str(tmp_path))
    assert len(seen) == 1 and seen[0]["state"] == "open" and float(seen[0]["usd"]) == float(seen[0]["usd_most"]) > 0      # written BEFORE the machine, at its most
    assert FM.used_usd() == float(seen[0]["usd_most"])                                                    # the job is gone: the count stays high


def test_a_count_that_cannot_be_written_or_read_starts_nothing(cloud, monkeypatch, tmp_path):
    cloud.on(); jobs = cloud.jobs("the wind blows"); st = core.store(); real = type(st).append
    monkeypatch.setattr(type(st), "append", lambda self, tab, rows: (_ for _ in ()).throw(RuntimeError("quota")) if tab == "Free_Motion" else real(self, tab, rows))
    assert FM.clips("SHFM6", jobs, str(tmp_path)) == {} and _starts(cloud) == []
    monkeypatch.undo(); cloud.on(); core.store().append("Free_Motion", [{"run": "X", "month": FM.month(), "ep": "X", "state": "open", "usd_most": "", "usd": "?"}])
    assert FM.used_usd() == CM.USD_RUN_MOST                                                                # a row nobody can read counts as the dearest run


def test_a_sheet_that_refuses_the_closing_costs_no_clip(cloud, monkeypatch, tmp_path):
    cloud.on(); st = core.store(); real = type(st).update
    monkeypatch.setattr(type(st), "update", lambda self, tab, *a: (_ for _ in ()).throw(RuntimeError("Sheets busy after retries")) if tab == "Free_Motion" else real(self, tab, *a))
    assert list(FM.clips("SHFM6B", cloud.jobs("the wind blows"), str(tmp_path))) == [0]; r = _rows()[0]; assert r["state"] == "open" and r["usd"] == r["usd_most"]      # the clip is home, the count stays high


def test_the_machine_stops_itself_at_the_runs_most(cloud, monkeypatch, tmp_path):
    cloud.on(); monkeypatch.setattr(FM, "_need_s", lambda jobs: 0.0); left = (CM.BOOT + CM.TAIL + 4.5) * CM.RATE      # about four seconds of work are paid for
    monkeypatch.setattr(FM, "_most_usd", lambda jobs, room: left)
    t = time.time(); got = FM.clips("SHFM7", cloud.jobs("SLOWCLIP a", "SLOWCLIP b", "SLOWCLIP c", "SLOWCLIP d"), str(tmp_path)); r = _rows()[0]      # our own clock closes it ...
    assert len(got) <= 1 and time.time() - t < 25 and r["why"] == "stop" and left * 0.9 < float(r["usd"]) < left * 1.2, (got, r)
    code = "import json, sys, cloud_motion as C; C.GEN = {k: 0 for k in C.GEN}; C.LOAD_S = 0\nfor x in C.film(json.load(open(sys.argv[1]))): pass"      # ... and with no clock of ours at all the machine ends itself
    still = tmp_path / "s.png"; _still(still); Image.open(still).resize((480, 832)).save(still)
    job = {"i": 0, "png": base64.b64encode(still.read_bytes()).decode(), "text": "SLOWCLIP", "w": 480, "h": 832, "secs": 5, "seed": 1}
    t = time.time(); told = tmp_path / "in.json"; told.write_text(json.dumps({"jobs": [job], "allow": (CM.BOOT + 1.5) * CM.RATE, "until": t + 60, "drop": 3}))
    e = subprocess.run([sys.executable, "-c", code, str(told)],
                                       env=dict(os.environ, PYTHONPATH=FAKES + os.pathsep + os.path.join(ROOT, "whatifs")), capture_output=True, text=True)
    assert e.returncode == 9 and time.time() - t < 6, e.stderr[-500:]


def test_a_machine_started_again_after_its_time_does_nothing(cloud, tmp_path):
    x = list(CM.film({"jobs": [], "allow": 1.0, "until": time.time() - 1, "drop": 3})); assert x[-1] == {"end": "stop"} and "loaded" not in str(x)      # nobody at home any more


def test_a_second_start_by_modal_ends_the_run(cloud, tmp_path):
    cloud.on(restart_after=3); got = FM.clips("SHFM8", cloud.jobs("the wind", "the dust", "the rain"), str(tmp_path))
    assert list(got) == [0] and _rows()[0]["why"] == "restart" and float(_rows()[0]["usd"]) >= 2 * CM.BOOT * CM.RATE      # both starts are on the count


def test_one_start_a_short(cloud, tmp_path):
    cloud.on(); jobs = cloud.jobs("the wind blows"); assert FM.clips("SHFM9", jobs, str(tmp_path))
    assert FM.clips("SHFM9", jobs, str(tmp_path)) == {} and len(_starts(cloud)) == 1 and len(_rows()) == 1


def test_the_freed_money_stays_out_of_the_plan(cloud, tmp_path):
    cloud.on(); before = G.production_room_inr(); left = G.remaining_inr()
    assert FM.clips("SHFM10", cloud.jobs("the wind", "the dust"), str(tmp_path))
    inr = 2 * LK.clip_usd() * core.S("USD_INR", float)
    assert FM.freed_inr() == pytest.approx(inr, abs=0.02) and G.remaining_inr() == left and G.production_room_inr() == pytest.approx(before - inr, abs=0.02)
    cloud.setting("FREE_MOTION_ON", "FALSE"); assert FM.freed_inr() == 0 and G.production_room_inr() == pytest.approx(before, abs=0.02)


def test_januarys_shares_stay_as_they_are(january, setting, monkeypatch):
    setting("MONTH_CAP_OVERRIDES", "2027-01=13250"); t = january.at("2027-01-15 08:00"); monkeypatch.setattr(FM, "now_utc", lambda: t); est = SH.est_inr("D")
    january.made(10, inr=est); january.fresh(); k, room = G.motion_clips(), G.production_room_inr(); assert 3 < k < 12      # ten Shorts bought whole
    inr = 6 * LK.clip_usd() * core.S("USD_INR", float); core.store().d["Specials"], core.store().d["Cost_Log"] = [], []; january.made(10, inr=est - inr)
    january.fresh(); assert G.motion_clips() > k                                                          # the same ten with six free clips each: today's share would buy more by itself
    setting("FREE_MOTION_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass USD 1")
    core.store().append("Free_Motion", [{"run": f"R{n}", "month": "2027-01", "ep": f"R{n}", "state": "closed", "usd": 0.7, "freed_inr": round(inr, 2)} for n in range(10)])
    january.fresh(); assert G.motion_clips() == k and G.production_room_inr() == pytest.approx(room, abs=0.5)      # kept out: every share as it was


def test_a_rehearsal_never_reaches_the_real_machine(cloud, monkeypatch, tmp_path):
    home = tmp_path / "home"; (home / "modal-client" / "bin").mkdir(parents=True); (home / "modal-client" / "bin" / "python").write_text("x"); monkeypatch.setenv("HOME", str(home))
    assert core.FAKE and FM._py() == ""; monkeypatch.setattr(FM, "FAKE", False); assert FM._py().endswith("/modal-client/bin/python")


def test_the_months_sum():
    at = lambda sharp: FM.month_usd(23, 1170 / 23, sharp)
    assert at(0) == pytest.approx(18.5, abs=0.1) and 20 < at(15.6) < 22                                       # FREE_MOTION_RESULT.md's January; the sharp opening stays under the brief's line
    assert FM.month_usd(23, 31.2, 0) < 18 < at(15.6) and core.DEFAULTS["FREE_MOTION_SHARP_S"][0] == "0"          # ... but not under the stop: it ships off


def test_the_sharp_opening_is_its_own_cell(cloud):
    j = cloud.jobs("a", "b", "c", "d", "e"); assert {FM._size(x) for x in j} == {(480, 832)}
    cloud.setting("FREE_MOTION_SHARP_S", "9"); assert [FM._size(x) for x in j] == [(720, 1280)] * 3 + [(480, 832)] * 2


# ------------------------------------------------------------------ the backup
def _backup(cloud, monkeypatch, setting, tmp_path, ep):
    """The whole make() of a form-D Short: (the free shots' indexes, the bought shots' indexes, every paid shot's)."""
    setting("SHORT_PICTURE_MEND_ON", "FALSE"); _b, shots, _s, err = LT._make(tmp_path, monkeypatch, setting, ep); assert err is None, err
    want = [s["i"] for s in shots if s.get("type") == "kling" and s.get("src") == "picture"]
    for i in want: assert os.path.isfile(str(tmp_path / ep / f"c{i}.mp4"))                                # whatever happened, the Short has every clip
    bought = [c["i"] for c in LT.CLIPS]; return [i for i in want if i not in bought], bought, want


@pytest.mark.parametrize("cfg, why", [({"refuse": "AuthError"}, "refused"), ({"refuse": "ResourceExhaustedError"}, "credit"), ({"start_error": "AuthError"}, "refused"),
                                      ({"start_error": "Error"}, "crash")])
def test_modal_says_no(cloud, tmp_path, cfg, why):
    cloud.on(**cfg); assert FM.clips("SHFM11", cloud.jobs("a", "b"), str(tmp_path)) == {}; r = _rows()[0]
    assert r["why"] == why and r["state"] == "closed" and float(r["usd"]) < 0.1                              # nothing ran: a few seconds' count, not the run's most


def test_nothing_of_it_can_fail_a_short(cloud, monkeypatch, tmp_path):
    cloud.on(); shot = {"i": 0, "picture": "the man on an empty road", "start": 0.0, "src": "picture", "type": "kling"}; own = {0: {"img": _still(tmp_path / "f0.png")}}
    assert list(SH._free_clips([shot], own, (), "SHFM11D", str(tmp_path))) == [0] and SH._free_clips([shot], own, {0}, "SHFM11E", str(tmp_path)) == {}      # a picture nobody read gets no clip, free or not
    monkeypatch.setattr(FM, "clips", lambda *a, **k: 1 / 0); assert SH._free_clips([shot], own, (), "SHFM11F", str(tmp_path)) == {}


def test_a_client_that_does_not_start_costs_nothing(cloud, tmp_path):
    cloud.on(broken=True); assert FM.clips("SHFM11C", cloud.jobs("a"), str(tmp_path)) == {}; r = _rows()[0]
    assert r["why"] == "crash" and r["state"] == "closed" and float(r["usd"]) == 0                            # it never came to asking for a machine


def test_todays_maker_makes_every_shot_that_did_not_come_home(cloud, monkeypatch, setting, tmp_path):
    cloud.on(dead_from=2); free, bought, want = _backup(cloud, monkeypatch, setting, tmp_path, "SHFM11B")      # the third shot and every one after it stand still, twice
    assert free == want[:2] and bought == want[2:] and bought, (free, bought, want)
    rows = [(r["provider"], float(r["units"])) for r in LT._rows("SHFM11B") if r["item"] == "hero_clip"]; assert [p for p, _u in rows].count("modal") == 2 and len(rows) == len(want)


def test_no_key_no_client(cloud, monkeypatch, setting, tmp_path):
    cloud.on(); monkeypatch.delenv("MODAL_TOKEN_SECRET"); free, bought, want = _backup(cloud, monkeypatch, setting, tmp_path, "SHFM12")
    assert free == [] and bought == want and _starts(cloud) == [] and _rows() == []
    monkeypatch.setenv("MODAL_TOKEN_SECRET", "as-made-up-for-tests"); monkeypatch.setattr(FM, "_py", lambda: "")
    assert FM.clips("SHFM12B", cloud.jobs("a"), str(tmp_path)) == {} and _rows() == []


def test_a_busy_machine_is_not_waited_for(cloud, monkeypatch, tmp_path):
    assert FM.BUSY_S <= 300 and FM.LIMIT_MIN == 20; cloud.on(busy=True); monkeypatch.setattr(FM, "BUSY_S", 2); t = time.time()
    assert FM.clips("SHFM13", cloud.jobs("a", "b"), str(tmp_path)) == {} and time.time() - t < 10
    r = _rows()[0]; assert r["why"] == "busy" and float(r["usd"]) >= 2 * CM.RATE                            # the wait itself is counted: a machine may have been starting


def test_our_own_clock_closes_a_run_at_its_most(cloud, monkeypatch, tmp_path):
    cloud.on(busy=True); monkeypatch.setattr(FM, "_most_usd", lambda jobs, room: (CM.TAIL + 3) * CM.RATE); t = time.time()      # no machine answers, so no machine counts: only we do
    assert FM.clips("SHFM13B", cloud.jobs("a"), str(tmp_path)) == {} and time.time() - t < 12 and _rows()[0]["why"] == "stop"


def test_a_client_that_hangs_is_killed_at_the_limit(cloud, monkeypatch, tmp_path):
    cloud.on(hang=True); monkeypatch.setattr(FM, "_limit_s", lambda: 4.0); monkeypatch.setattr(FM, "_need_s", lambda jobs: 0.0); monkeypatch.setattr(FM, "_most_usd", lambda jobs, room: 1.0); t = time.time()
    assert FM.clips("SHFM14", cloud.jobs("a"), str(tmp_path)) == {} and time.time() - t < 12
    r = _rows()[0]; assert r["why"] == "time" and r["usd"] == r["usd_most"]                                 # nobody knows what ran: its most stays


def test_never_past_20_minutes_nor_the_jobs_own_clock(cloud, monkeypatch, tmp_path):
    cloud.on(); assert FM._limit_s() == 20 * 60                                                          # no job clock (a laptop)
    left = lambda m: monkeypatch.setenv("SHORT_T0", str(time.time() - (SH.SHORT_JOB_MIN - m) * 60))
    left(55); assert FM._limit_s() == 20 * 60
    left(32); assert abs(FM._limit_s() - (32 - SH.MAKE_MIN) * 60) < 2                                      # what today's maker needs after it is kept
    left(23); assert FM.clips("SHFM15", cloud.jobs("a"), str(tmp_path)) == {} and _starts(cloud) == [] and _rows() == []


def test_a_clip_dead_twice_goes_to_todays_maker(cloud, tmp_path):
    cloud.on(); got = FM.clips("SHFM16", cloud.jobs("the wind", "DEADCLIP", "ONCEDEAD", "DARKCLIP", "SHORTCLIP"), str(tmp_path))
    assert sorted(got) == [0, 2] and len(_starts(cloud)) == 1                                             # tried again on the same machine, never a second start
    r = _rows()[0]; assert (int(r["asked"]), int(r["used"])) == (5, 2) and r["why"] == "1:frozen 3:dark 4:short"


def test_a_crash_in_the_middle_keeps_what_came_home(cloud, tmp_path):
    cloud.on(); got = FM.clips("SHFM17", cloud.jobs("the wind", "the dust", "CRASHCLIP", "the rain"), str(tmp_path))
    assert sorted(got) == [0, 1]; r = _rows()[0]; assert r["why"] == "crash" and r["state"] == "closed" and int(r["used"]) == 2


def test_a_fault_seen_only_at_home_goes_to_todays_maker(cloud, monkeypatch, tmp_path):
    cloud.on(); real = CM.fault; monkeypatch.setattr(CM, "fault", lambda *a, **k: "dark")                      # the machine passed it, our own look does not
    assert FM.clips("SHFM18", cloud.jobs("the wind"), str(tmp_path)) == {} and _rows()[0]["why"] == "0:dark"
    f = np.full((10, 8, 8, 3), 90, np.uint8); f[5:, :4] = 150; f[:, 0] = 10; s = f[0].copy()
    assert real(f, s, 10, 3) == "" and real(f, s, 12, 3) == "short" and real(f[:1].repeat(10, 0), s, 10, 3) == "frozen" and real(f * 0, s, 10, 3) == "flat"
    assert real(f, s + 40, 10, 3) == "dark"


def test_missing_weights_are_fetched_without_a_gpu(cloud, tmp_path):
    cloud.on(no_weights=True); got = FM.clips("SHFM19", cloud.jobs("the wind"), str(tmp_path))
    m = _starts(cloud); assert [x["name"] for x in m] == ["fetch_weights", "film_it"] and m[0]["gpu"] is None and list(got) == [0]


def test_a_broken_model_is_not_paid_for_to_the_end(cloud, monkeypatch, tmp_path):
    cloud.on(); jobs = cloud.jobs("a", "b", "c")
    Image.new("RGB", (288, 512), (90, 90, 90)).save(jobs[0]["img"])                                         # one even grey: what comes out is flat
    assert FM.clips("SHFM20", jobs, str(tmp_path)) == {} and _rows()[0]["why"] == "flat"


# ------------------------------------------------------------------ the public logs
@contextlib.contextmanager
def _heard(path):
    """Everything this process and its children print, on both channels, goes into one file (what GitHub's public log would hold)."""
    was = sys.stdout, sys.stderr; keep = os.dup(1), os.dup(2); f = open(path, "a", buffering=1); os.dup2(f.fileno(), 1); os.dup2(f.fileno(), 2); sys.stdout = sys.stderr = f
    try: yield
    finally: sys.stdout, sys.stderr = was; [os.dup2(k, n) for k, n in zip(keep, (1, 2))]; [os.close(k) for k in keep]; f.close()


def test_his_workspace_and_his_keys_reach_no_log(cloud, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path); told = tmp_path / "printed.txt"
    with _heard(told): subprocess.run([sys.executable, "-c", "print('a child is heard')"]); _every_road(cloud, monkeypatch, tmp_path)
    out = told.read_text(); page = json.dumps(core.store().d, default=str); left = "".join(open(p, errors="ignore").read() for p in glob.glob(str(tmp_path / "**" / "*.json"), recursive=True))
    assert "free motion" in out.lower() and "a child is heard" in out                                     # the pipeline's own words are there, and nobody's print is missed
    for bad in (WORKSPACE, "modal.com/", *KEYS.values()):
        assert bad not in out and bad not in page and bad not in left, bad


def _every_road(cloud, monkeypatch, tmp_path):
    for n, cfg in enumerate(({}, {"refuse": "AuthError"}, {"start_error": "Error"}, {"restart_after": 3}, {"busy": True})):
        cloud.on(**cfg); monkeypatch.setattr(FM, "BUSY_S", 1); FM.clips(f"SHFM21{n}", cloud.jobs("the wind", "CRASHCLIP"), str(tmp_path))
    with pytest.raises(SystemExit): FM.main(["proof"])
    core.flush_log()


def test_the_child_gets_the_two_keys_and_no_other(cloud, monkeypatch, tmp_path):
    for k in ("ANTHROPIC_KEY", "FAL_KEY", "G_REFRESH", "GH_TOKEN", "SHEET_ID"): monkeypatch.setenv(k, "made-up-" + k)
    cloud.on(); FM.clips("SHFM22", cloud.jobs("a"), str(tmp_path)); names = set(_starts(cloud)[0]["env"])
    assert set(KEYS) <= names and not [k for k in names if k in core._SECRET_ENVS and k not in KEYS] and set(KEYS) <= set(core._SECRET_ENVS)


def test_the_clouds_file_knows_nothing_of_ours():
    src = open(CM.__file__, encoding="utf-8").read()
    assert not re.search(r"^\s*(from|import) whatifs", src, flags=re.M) and "enable_output" not in src and "detach" not in src and "print(" not in src


# ------------------------------------------------------------------ the switch and the proof
def test_the_switch_ships_off_and_needs_a_passed_proof(cloud, tmp_path):
    assert core.DEFAULTS["FREE_MOTION_ON"][0] == "TRUE" and core.DEFAULTS["FREE_MOTION_USD_MONTH"][0] == "25" and not FM.on()      # JOB 58: ships TRUE BY DESIGN (was FALSE); off all the same without a passed proof
    cloud.on(); assert FM.on()
    for p in ("", "2026-12-23T10:00:00Z fail USD 0.60 busy"): cloud.setting("FREE_MOTION_PROOF", p); assert not FM.on()
    assert FM.clips("SHFM23", cloud.jobs("a"), str(tmp_path)) == {} and _starts(cloud) == []


def test_the_proof_writes_pass_or_fail_and_the_usd(cloud, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path); cloud.on(); cloud.setting("FREE_MOTION_ON", "FALSE"); cloud.setting("FREE_MOTION_PROOF", "")
    with pytest.raises(SystemExit) as e: FM.main(["proof"])
    p = core.S("FREE_MOTION_PROOF"); r = _rows()[-1]; assert e.value.code == 0 and " pass USD " in p and r["ep"] == "proof" and int(r["used"]) == int(r["asked"]) == 3 == len(os.listdir("out/free_motion"))
    assert float(r["usd_most"]) <= 1.50 == FM.PROOF_USD and not core.S("FREE_MOTION_ON", bool)                  # it proves; it switches nothing on
    cloud.cfg = {"refuse": "AuthError"}
    with pytest.raises(SystemExit) as e: FM.main(["proof"])
    assert e.value.code == 1 and " fail USD " in core.S("FREE_MOTION_PROOF") and core.S("FREE_MOTION_PROOF").endswith("refused")
    for name, _w in FM.PROOF_STILLS: assert os.path.isfile(os.path.join(ROOT, "whatifs", *name.split("/")))


def test_the_workflows_name_the_keys_and_start_nothing_by_themselves():
    f = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "free_motion.yml"), encoding="utf-8")); on = f.get("on", f.get(True))
    assert list(on) == ["workflow_dispatch"] and f["permissions"] == {"contents": "read"}
    sp = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "special.yml"), encoding="utf-8"))["jobs"]["special"]["steps"]
    for steps, cmd in ((f["jobs"]["proof"]["steps"], "whatifs.freemotion proof"), (sp, "whatifs.cli special")):
        run = [s for s in steps if cmd in str(s.get("run"))]; assert len(run) == 1
        for k in KEYS: assert run[0]["env"][k] == "${{ secrets.%s }}" % k
        assert not [s for s in steps if s is not run[0] and any("secrets." + k + " }}" in str(s) for k in KEYS)]      # on that one step only
        pip = [s for s in steps if "modal==" in str(s.get("run"))]; assert len(pip) == 1 and f"modal=={FM.CLIENT}" in pip[0]["run"] and "modal-client" in pip[0]["run"]
    assert [s for s in sp if "modal==" in str(s.get("run"))][0]["continue-on-error"] is True                    # a client that cannot be installed never stops a Short


# ------------------------------------------------------------------ its own trouble
def test_its_trouble_is_one_line_a_month_and_leaves_when_it_is_over(cloud, monkeypatch, tmp_path):
    now = dt.datetime(2027, 1, 5, 12, tzinfo=dt.timezone.utc); monkeypatch.setattr(FM, "now_utc", lambda: now); cloud.setting("SHORT_SHEET_FILE", "filed"); assert FM.line() == ""
    cloud.on(refuse="AuthError"); FM.clips("SHFM24", cloud.jobs("a"), str(tmp_path)); one = FM.line()
    assert one and "\n" not in one and DS._videos()["figure"].endswith(one) and not [w for w in ("Modal", "USD", "AuthError", "refused", "GPU") if w in one], one
    cloud.cfg = {"start_error": "Error"}; FM.clips("SHFM25", cloud.jobs("a"), str(tmp_path)); assert FM.line() == one              # another trouble: still the one line
    cloud.cfg = {}; assert FM.clips("SHFM26", cloud.jobs("a"), str(tmp_path)) and FM.line() == "" and not DS._videos()["figure"]           # over: gone
    cloud.cfg = {"refuse": "AuthError"}; FM.clips("SHFM27", cloud.jobs("a"), str(tmp_path)); assert FM.line() == ""                    # the month has had its line
    now = dt.datetime(2027, 2, 2, 12, tzinfo=dt.timezone.utc); FM.clips("SHFM28", cloud.jobs("a"), str(tmp_path)); assert FM.line()
    cloud.setting("FREE_MOTION_ON", "FALSE"); assert FM.line() == ""


def test_a_used_up_month_says_when_it_starts_again(cloud, monkeypatch, tmp_path):
    now = dt.datetime(2027, 1, 28, 12, tzinfo=dt.timezone.utc); monkeypatch.setattr(FM, "now_utc", lambda: now); cloud.on()
    core.store().append("Free_Motion", [{"run": "O", "month": "2027-01", "ep": "O", "state": "closed", "usd_most": 1, "usd": 18}])
    assert FM.clips("SHFM29", cloud.jobs("a"), str(tmp_path)) == {} and "1 February" in FM.line()
    now = dt.datetime(2027, 2, 1, 0, 5, tzinfo=dt.timezone.utc); assert FM.line() == "" and FM.used_usd() == 0                    # a new month, a new count
