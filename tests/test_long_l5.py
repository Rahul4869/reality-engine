"""LONG L5 (COMPANY_AUDIT_L G2): before each paid or long stage the time left in the produce job is compared with the stage's bound; a stage that
cannot finish is not started - the checkpoint is saved, the try is RESUMING (not FAILED, its try not used, never a dead try of the launch pair), and
the next tick resumes it on the existing resume road without buying anything again. Fake mode, no keys, no network."""
import datetime as dt, os, shutil, time, yaml
from whatifs import core, checkpoint as CK, episode as EP, manage as MG, media as M
from whatifs.org import salvo as SAL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_a_clock_near_the_limit_before_the_clips_stops_cleanly_and_the_resume_buys_nothing_again(monkeypatch, setting):
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import publish as PUB, room as ROOM
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    fz = dt.datetime(2026, 11, 4, 3, 15, 7, tzinfo=dt.timezone.utc); monkeypatch.setattr(EP, "now_utc", lambda: fz)
    slot = (fz + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ"); ep = "EP" + fz.strftime("%Y%m%d%H%M")
    setting("PRODUCE_JOB_MIN", "320"); setting("PRODUCE_STAGE_MIN", "assets=0,clip=30,finish=0")
    monkeypatch.setenv("PRODUCE_T0", str(time.time() - 300 * 60))                                  # 20 minutes left: the pictures fit, a paid clip does not
    bought = {"still": 0, "clip": 0}; real_still, real_anim = M.still, M.animate
    monkeypatch.setattr(M, "still", lambda *a, **k: (bought.__setitem__("still", bought["still"] + 1), real_still(*a, **k))[1])
    monkeypatch.setattr(M, "animate", lambda *a, **k: (bought.__setitem__("clip", bought["clip"] + 1), real_anim(*a, **k))[1])
    try:
        r1 = EP.produce(slot); row = next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)
        assert r1.get("skipped") == "resume" and row["status"] == "RESUMING" and "stops=1" in row["notes"] and CK.attempts(row) == 0, (r1, row)
        assert bought["clip"] == 0 and bought["still"] > 0 and CK.has(row), bought                     # the pictures were bought and saved; no clip was started
        assert not SAL._dead(row, "flagship", core.store(), core.now_utc()) and EP._resumable(slot)["episode_id"] == ep      # never a dead try; the next tick resumes it
        assert sum(CK.attempts(e) for e in core.store().rows("Episodes") if e.get("slot_et") == slot and e.get("status") == "FAILED") == 0      # the slot keeps its two tries
        n_still = bought["still"]; monkeypatch.setenv("PRODUCE_T0", str(time.time()))                 # the next tick: a fresh job
        monkeypatch.setattr(ROOM, "run_room", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the AI writing was paid for again")))
        r2 = EP.produce(slot)
    finally: shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)
    row = next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)
    assert r2["ok"] and row["status"] == "SCHEDULED" and CK.attempts(row) == 1, (r2, row)
    assert bought["still"] == n_still and bought["clip"] > 0, bought                                  # not one picture bought again


def test_the_clock_has_its_margin_inside_the_jobs_limit_and_starts_with_the_job():
    job = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "pipeline.yml"), encoding="utf-8"))["jobs"]["produce"]
    assert core.S("PRODUCE_JOB_MIN", float) + 10 <= job["timeout-minutes"], (core.S("PRODUCE_JOB_MIN"), job["timeout-minutes"])
    assert "PRODUCE_T0=$(date +%s)" in job["steps"][0]["run"] and "GITHUB_ENV" in job["steps"][0]["run"]
    assert all(EP.stage_min(s) > 0 for s in ("assets", "clip", "finish"))


def test_without_a_job_clock_nothing_is_stopped_and_a_twice_stopped_try_is_never_stopped_again(monkeypatch, setting):
    monkeypatch.delenv("PRODUCE_T0", raising=False); assert EP.time_left_min() is None and EP.fits("finish")
    monkeypatch.setenv("PRODUCE_T0", str(time.time() - 330 * 60)); assert not EP.fits("finish")
    monkeypatch.setitem(EP.CLOCK, "stops", 2); assert EP.fits("finish")                             # no loop of resumes: the old limit decides as before


def test_a_clean_stop_whose_slot_passed_takes_the_failed_trys_road(monkeypatch):
    """Never RESUMING for ever: 6 hours after its slot a clean stop is a failed try (its count, its stops and its checkpoint kept) - adopted by the next
    slot (L2), or, for a film of the launch pair, the pair's own road (its checkpoint cleared, a dead try)."""
    monkeypatch.setattr(MG, "audit_gate", lambda eps: (False, "stop here"))
    now = core.now_utc(); t = lambda h: (now + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Episodes", [{"episode_id": "EPR1", "slot_et": t(-7), "status": "RESUMING", "notes": "stopped by the job clock: x | stops=1 | attempts=0", "updated": t(-8)},
                                     {"episode_id": "EPR2", "slot_et": t(20), "status": "RESUMING", "notes": "stopped by the job clock: x | stops=1 | attempts=0", "updated": t(-1)}])
    MG._produce_slot(core.store().rows("Episodes")); by = {e["episode_id"]: e for e in core.store().rows("Episodes")}
    assert by["EPR1"]["status"] == "FAILED" and "stops=1" in by["EPR1"]["notes"] and CK.attempts(by["EPR1"]) == 0, by["EPR1"]
    assert by["EPR2"]["status"] == "RESUMING"                                                       # its slot is ahead: the next tick resumes it
