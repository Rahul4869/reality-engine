"""JOB 58 (22 Dec 2026): FREE_MOTION_ON ships TRUE, but nothing of it runs before its one real proof passed (FREE_MOTION_PROOF); its own US dollar stop
holds; no line of the client reaches a public log. Fake mode, made-up keys, stand-in client, no network, no money."""
import glob, json, os, subprocess, sys
import pytest
from whatifs import core, freemotion as FM
from tests.test_freemotion import FAKES, KEYS, WORKSPACE, _every_road, _heard, _rows, _starts, cloud      # noqa: F401 - fixture


def _armed(cloud):
    """The two keys and the stand-in client are there, so a machine COULD start - but the switch and the proof are left as they ship."""
    for k, v in KEYS.items(): cloud.mp.setenv(k, v)
    cloud.mp.setattr(FM, "_py", lambda: sys.executable); real = FM._env
    cloud.mp.setattr(FM, "_env", lambda: dict(real(), PYTHONPATH=FAKES, FAKE_MODAL=json.dumps(cloud.cfg), FAKE_MODAL_LOG=cloud.log, FREE_MOTION_WEIGHTS=str(cloud.tmp)))


# ------------------------------------------------------------------ 2. the switch
def test_the_switch_ships_off_and_nothing_runs_before_a_passed_proof(cloud, monkeypatch, tmp_path):
    assert core.DEFAULTS["FREE_MOTION_ON"][0] == "FALSE" and core.DEFAULTS["FREE_MOTION_PROOF"][0] == ""
    assert core.S("FREE_MOTION_ON", bool) and not FM.on()                                               # TRUE (conftest.OLD_ROADS), and no pass: off
    _armed(cloud); jobs = cloud.jobs("the wind", "the dust")
    def no(*a, **k): raise AssertionError("reached before a passed proof")
    for p in ("", "2026-12-23T10:00:00Z fail USD 0.60 busy", "pass"):                                    # no proof, a failed one, a word that is no proof's line
        cloud.setting("FREE_MOTION_PROOF", p)
        roads = ("_ask", "_run", "_child", "_env", "_py", "_rows", "_limit_s"); was = {n: getattr(FM, n) for n in roads}; popen = FM.subprocess.Popen
        try:
            for name in roads: setattr(FM, name, no)                                                 # every road to a key, a machine or the count
            FM.subprocess.Popen = no
            assert not FM.on() and FM.clips("SHJ58A", jobs, str(tmp_path)) == {} and FM.freed_inr() == 0 and FM.line() == ""
        finally:
            FM.subprocess.Popen = popen
            for name, f in was.items(): setattr(FM, name, f)
    assert _starts(cloud) == [] and _rows() == []                                                        # no machine, no row on its count


# ------------------------------------------------------------------ 3. the money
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
