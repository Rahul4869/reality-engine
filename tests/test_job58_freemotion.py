"""JOB 58 (22 Dec 2026): free motion joined into batch 2. FREE_MOTION_ON ships TRUE, but nothing of it runs before its one real proof passed
(FREE_MOTION_PROOF); with a pass the free clips come first and each shot that does not come home (busy, credit used up, a bad clip) is bought from
today's maker inside the month's money; the month's plan is batch 2's while there is no proof; the free clips' US dollars never enter the rupee
total and their own stop holds; no line of the client reaches a public log. Fake mode, made-up keys, stand-in client, no network, no money."""
import glob, json, os, subprocess, sys
import pytest
from whatifs import clips as CLM, costguard as CG, core, freemotion as FM, governor as G, looks as LK, sellers as SL, shorts2 as SH
from tests import test_s1d_look as LT
from tests.test_freemotion import FAKES, KEYS, WORKSPACE, Cloud, _backup, _every_road, _heard, _rows, _starts, _still, cloud      # noqa: F401 - fixture
from tests.test_p1_share import month      # noqa: F401 - fixture: his Sheet of 18 December, form D alone, long videos shut


def _armed(cloud):
    """The two keys and the stand-in client are there, so a machine COULD start - but the switch and the proof are left as they ship."""
    for k, v in KEYS.items(): cloud.mp.setenv(k, v)
    cloud.mp.setattr(FM, "_py", lambda: sys.executable); real = FM._env
    cloud.mp.setattr(FM, "_env", lambda: dict(real(), PYTHONPATH=FAKES, FAKE_MODAL=json.dumps(cloud.cfg), FAKE_MODAL_LOG=cloud.log, FREE_MOTION_WEIGHTS=str(cloud.tmp)))


# ------------------------------------------------------------------ 2. the switch
def test_the_switch_ships_true_and_nothing_runs_before_a_passed_proof(cloud, monkeypatch, tmp_path):
    assert core.DEFAULTS["FREE_MOTION_ON"][0] == "TRUE" and core.DEFAULTS["FREE_MOTION_PROOF"][0] == ""
    assert core.S("FREE_MOTION_ON", bool) and not FM.on()                                               # TRUE, and no pass: off
    _armed(cloud); jobs = cloud.jobs("the wind", "the dust")
    def no(*a, **k): raise AssertionError("reached before a passed proof")
    for p in ("", "2026-12-23T10:00:00Z fail USD 0.60 busy", "pass"):                                    # no proof, a failed one, a word that is no proof's line
        cloud.setting("FREE_MOTION_PROOF", p)
        roads = ("_ask", "_run", "_child", "_env", "_py", "_rows", "_limit_s"); was = {n: getattr(FM, n) for n in roads}; popen = FM.subprocess.Popen
        try:
            for name in roads: setattr(FM, name, no)                                                 # every road to a key, a machine or the count
            FM.subprocess.Popen = no
            assert not FM.on() and FM.clips("SHJ58A", jobs, str(tmp_path)) == {} and FM.freed_inr() == 0 and FM.line() == ""
            shot = {"i": 0, "picture": "the man on an empty road", "start": 0.0, "src": "picture", "type": "kling"}
            assert SH._free_clips([shot], {0: {"img": jobs[0]["img"]}}, (), "SHJ58A", str(tmp_path)) == {}
        finally:
            FM.subprocess.Popen = popen
            for name, f in was.items(): setattr(FM, name, f)
    assert _starts(cloud) == [] and _rows() == []                                                        # no machine, no row on its count


def test_true_and_no_pass_is_todays_maker_for_every_shot(cloud, monkeypatch, setting, tmp_path):
    _armed(cloud); free, bought, want = _backup(cloud, monkeypatch, setting, tmp_path, "SHJ58B")         # the whole make() of a form-D Short, cells as they ship
    assert free == [] and bought == want and want and _starts(cloud) == [] and _rows() == []
    assert {c["kind"] for c in LT.CLIPS} == {LK.clip_kind()} == {"clip_heygen_768_5s"}                   # today's maker: HeyGen, through the sellers' door


@pytest.mark.parametrize("road", ["busy", "credit", "bad"])
def test_with_a_pass_free_clips_come_first_and_each_miss_is_bought_inside_the_month(cloud, monkeypatch, setting, tmp_path, road):
    cfg = {"busy": {"busy": True}, "credit": {}, "bad": {"dead_from": 1}}[road]
    cloud.on(**cfg); monkeypatch.setattr(FM, "BUSY_S", 1 if road == "busy" else 300)      # a slow PC needs more than a second to start the stand-in
    if road == "credit":                                                                                 # this month's free credit is used up already
        core.store().append("Free_Motion", [{"run": "R0", "month": FM.month(), "ep": "R0", "state": "closed", "usd": FM.stop_usd(), "freed_inr": 0}])
    free, bought, want = _backup(cloud, monkeypatch, setting, tmp_path, f"SHJ58C{road}")                 # _backup: every shot of the Short has its clip - the film is never lost
    if road == "bad": assert free == want[:1] and bought == want[1:] and bought                          # the first came home; every later one stood still twice: bought
    else: assert free == [] and bought == want
    if road == "credit": assert _starts(cloud) == [] and [r["run"] for r in _rows()] == ["R0"]          # no machine was asked for at all
    assert {c["kind"] for c in LT.CLIPS} == {"clip_heygen_768_5s"} and len(LT.CLIPS) == len(bought)      # each one through sellers.buy, whose money door comes first


def test_a_shot_that_did_not_come_home_is_bought_only_through_the_months_door(cloud, monkeypatch, tmp_path):
    from whatifs import samplekinds as SK
    img = _still(tmp_path / "f0.png"); asked = []
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda kind: asked.append(kind) or (False, "monthly budget cap reached"))
    monkeypatch.setattr(SK, "call", lambda *a, **k: pytest.fail("a seller was asked past a shut door"))
    with pytest.raises(RuntimeError, match="monthly budget cap"): LK.clip(img, "the wind", str(tmp_path / "c0.mp4"), "SHJ58I", str(tmp_path / "sheet.png"))
    assert asked == ["clip_heygen_768_5s"]
    cloud.on(); got = FM.clips("SHJ58I", cloud.jobs("the wind"), str(tmp_path)); assert sorted(got) == [0]; asked.clear()
    LK.clip(cloud.jobs("x")[0]["img"], "the wind", str(tmp_path / "c1.mp4"), "SHJ58I", str(tmp_path / "sheet.png"), free=got[0])
    assert asked == [] and os.path.isfile(tmp_path / "c1.mp4")                                           # a free clip that came home whole asks no money at all


def test_a_free_clip_in_the_wrong_shape_is_bought_from_todays_maker(cloud, monkeypatch, tmp_path):
    img = _still(tmp_path / "f0.png"); bad = tmp_path / "free0.mp4"; bad.write_bytes(b"not a clip"); bought = []
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: bought.append(kind) or open(path, "wb").close())
    monkeypatch.setattr(CLM, "shape_ok", lambda p, i: (p != str(bad), "shape"))
    LK.clip(img, "the wind", str(tmp_path / "c0.mp4"), "SHJ58D", str(tmp_path / "sheet.png"), free=str(bad))
    assert bought == ["clip_heygen_768_5s"]


# ------------------------------------------------------------------ 3. the money
def _plan(month):
    """The month's plan as batch 2 reads it: caps, limits, the room, Shorts a month, clips a Short, the price of a Short, its cost lines."""
    month.fresh(); now = month.now
    return {"cap": G.cap_inr(), "remaining": round(G.remaining_inr(), 2), "room": round(G.production_room_inr(), 2), "monthly_cap": G.monthly_cap_reached(),
            "shorts": G.push_shorts(12, now), "clips": G.motion_clips(now), "share": G.motion_share(now)["clips"], "est": round(SH.est_inr("D"), 2),
            "lines": round(CG.total(CG.lines("short", fmt="D")), 2), "need": round(G.month_need_inr(now=now), 2)}


# Batch 2's own figures for this Sheet and day (desk/batch2-now-22dec be5691f4, measured there with this very _plan before the join; JOB 58 report)
BATCH2 = {"cap": 9260.0, "clips": 3, "est": 342.4, "lines": 342.42, "monthly_cap": False, "need": 15720, "remaining": 5836.0, "room": 4026.0, "share": 3, "shorts": 23}


def test_without_a_proof_the_months_plan_is_batch_2s(month, setting):
    month.at("2027-01-15 08:00"); est = SH.est_inr("D"); month.made(10, inr=est)
    setting("FREE_MOTION_ON", "FALSE"); off = _plan(month)
    setting("FREE_MOTION_ON", "TRUE")
    core.store().append("Free_Motion", [{"run": f"R{n}", "month": "2027-01", "ep": f"R{n}", "state": "closed", "usd": 0.7, "freed_inr": 120.0} for n in range(4)])
    for proof in ("", "2027-01-02T10:00:00Z fail USD 0.40 busy"):                                       # TRUE as it ships, rows on its count, no pass
        setting("FREE_MOTION_PROOF", proof); assert _plan(month) == off, proof
    assert off == BATCH2


def test_with_a_pass_the_free_usd_never_enter_the_rupee_total(cloud, tmp_path):
    cloud.on(); spent = G.own_spend_inr(); left = G.remaining_inr(); cost = len(core.store().rows("Cost_Log"))
    got = FM.clips("SHJ58E", cloud.jobs("the wind", "the dust"), str(tmp_path)); assert sorted(got) == [0, 1]
    for i, f in got.items(): LK.clip(_still(tmp_path / f"s{i}.png", i), "the wind", str(tmp_path / f"c{i}.mp4"), "SHJ58E", str(tmp_path / "sheet.png"), free=f)
    core.flush_log(); rows = [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == "SHJ58E"]
    assert len(rows) == 2 and all(r["provider"] == "modal" and float(r["inr"]) == 0 for r in rows), rows      # booked at Rs 0
    assert float(_rows()[0]["usd"]) > 0 and G.own_spend_inr() == pytest.approx(spent, abs=0.001) and G.remaining_inr() == pytest.approx(left, abs=0.001)
    assert len(core.store().rows("Cost_Log")) == cost + 2


def test_with_a_pass_its_own_usd_stop_holds(cloud, monkeypatch, tmp_path):
    cloud.on(); cloud.setting("FREE_MOTION_USD_MONTH", "500"); assert FM.stop_usd() == FM.CREDIT_USD == 30.0      # no cell lifts it over the free credit
    cloud.setting("FREE_MOTION_USD_MONTH", "18"); assert FM.stop_usd() == 18.0
    core.store().append("Free_Motion", [{"run": "R1", "month": FM.month(), "ep": "R1", "state": "closed", "usd": 17.95, "freed_inr": 0}])
    assert FM.clips("SHJ58F", cloud.jobs("the wind"), str(tmp_path)) == {} and _starts(cloud) == []    # what is left cannot hold one run: no start
    core.store().update("Free_Motion", "run", "R1", {"usd": 16.0})
    assert sorted(FM.clips("SHJ58G", cloud.jobs("the wind"), str(tmp_path))) == [0]
    r = [x for x in _rows() if x["run"] == "SHJ58G"][0]; assert float(r["usd_most"]) <= 18.0 - 16.0 + 1e-9 and FM.used_usd() <= 18.0


# ------------------------------------------------------------------ 4. nothing private in a public log
@pytest.mark.parametrize("cfg", [{}, {"broken": True}, {"start_error": "AuthError"}, {"refuse": "ResourceExhaustedError"}, {"start_error": "Error"}, {"hang": True}])
def test_no_line_of_the_client_reaches_the_workflows_log_also_when_it_fails(cloud, monkeypatch, tmp_path, cfg):
    monkeypatch.chdir(tmp_path); told = tmp_path / "printed.txt"; cloud.on(**cfg)
    monkeypatch.setattr(FM, "_limit_s", lambda: 4.0 if cfg.get("hang") else 1200.0)
    if cfg.get("hang"): monkeypatch.setattr(FM, "_need_s", lambda jobs: 0.0); monkeypatch.setattr(FM, "_most_usd", lambda jobs, room: 1.0)
    with _heard(told):
        subprocess.run([sys.executable, "-c", "print('a child is heard')"])
        FM.clips("SHJ58H", cloud.jobs("the wind", "CRASHCLIP"), str(tmp_path)); core.flush_log()
    out = told.read_text(); page = json.dumps(core.store().d, default=str)
    files = "".join(open(p, errors="ignore").read() for p in glob.glob(os.path.join(os.environ["WI_WORK"], "**", "*"), recursive=True) if os.path.isfile(p))
    assert "a child is heard" in out and "free motion" in out.lower()                                     # what is printed IS heard here
    for bad in (WORKSPACE, "modal.com/", "View run at", *KEYS.values()):
        assert bad not in out and bad not in page and bad not in files, (bad, cfg)


def test_every_road_of_the_proof_too(cloud, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path); told = tmp_path / "printed.txt"
    with _heard(told): _every_road(cloud, monkeypatch, tmp_path)
    out = told.read_text() + json.dumps(core.store().d, default=str)
    for bad in (WORKSPACE, "modal.com/", *KEYS.values()): assert bad not in out, bad
