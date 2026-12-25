"""PR 0 (desk, 22 Dec 2026): THE FILM JUDGE RUNS WHERE A FILM CAN BE MEASURED. The judge reads the finished file with ffmpeg before its first look, and it
was asked by the tick alone, whose machine (ubuntu-slim) has none: every Short ended void and was lost after 14 days, none could ever go public.
Now the job that made the Short judges it before it ends; a film that still waits gets one job with ffmpeg from the tick; a machine without ffmpeg
counts no try and no day. The last tests read the workflow files: no job reaches a call of ffmpeg on a machine without it. Fake mode, no keys, no network."""
import datetime as dt, json, os, sys
import pytest, yaml
from whatifs import core, publicdoor as PD, manage as MG, cli, shorts2 as SH
from tests import ffmpeg_reach as FR
from tests.s1j_kit import make_film
from tests.test_s1d_joins import YES, _looks, _made
from tests.test_s1d_look import calibrated

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = lambda n: dt.timedelta(hours=n)


_FILM = []          # made once a process: a test file asks for no `tmp_path_factory` (test_v12_floor holds every file to what the proof's serial runner gives)

@pytest.fixture(scope="module")
def film():
    if not _FILM:
        import pathlib
        from tests.conftest import _TMP
        d = pathlib.Path(_TMP) / "judge_here"; d.mkdir(parents=True, exist_ok=True); _FILM.append(make_film(d / "good.mp4", 60, shot=1.6, size="360x640"))      # the full size at the tests' third: 1080 x 1920 (release.fit, 23 Dec 2026: a smaller copy is not sent)
    return _FILM[0]


def _no_ffmpeg(monkeypatch, tmp_path):
    """The tick's machine: no ffmpeg and no ffprobe anywhere on the PATH (a real call fails as it fails there)."""
    import shutil
    d = tmp_path / "empty_path"; d.mkdir(exist_ok=True); monkeypatch.setenv("PATH", str(d))
    assert shutil.which("ffmpeg") is None and shutil.which("ffprobe") is None


def _tries(sid):
    from whatifs import filmjudge as FJ
    return len(PD._rows(sid, FJ.TRIED))


def _sent(monkeypatch):
    from whatifs import builds as BLD
    out = []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs=None, **k: out.append((wf, dict(inputs or {}))) or True)
    return out


def _cli(monkeypatch, capsys, *args):
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", *args]); cli.main()
    return capsys.readouterr().out.strip().splitlines()[-1]


# ------------------------------------------------------------------ the first road: the job that made it
def test_the_making_job_judges_the_short_it_made(monkeypatch, capsys, film):
    from whatifs import release as REL
    calibrated("D"); seen = _looks(monkeypatch, [YES])
    monkeypatch.setattr(SH, "run", lambda **k: _made("SHJH1", film, status="AWAITING_APPROVAL") or {"ok": True, "id": "SHJH1", "status": "AWAITING_APPROVAL"})
    monkeypatch.setenv("SHORT_T0", str(int(__import__("time").time()) - 20 * 60))                    # 20 of the job's 60 minutes are gone
    out = json.loads(_cli(monkeypatch, capsys, "special", "--kind", "short"))
    assert out["id"] == "SHJH1" and PD.verdict("SHJH1") == ("pass", REL.sha(film)) and len(seen) == 2          # judged before the job ended, for this very cut
    assert core._cost_buf == [] and core._logbuf == []                                              # what the looks cost and said is on the Sheet: this branch ends the job by itself


def test_too_little_time_leaves_it_for_a_later_job_and_counts_nothing(monkeypatch, capsys, film):
    from whatifs import judgejob as JJ
    calibrated("D"); seen = _looks(monkeypatch, [YES])
    monkeypatch.setattr(SH, "run", lambda **k: _made("SHJH2", film, status="AWAITING_APPROVAL") or {"ok": True, "id": "SHJH2"})
    monkeypatch.setenv("SHORT_T0", str(int(__import__("time").time()) - (SH.SHORT_JOB_MIN - JJ.LEFT_MIN + 1) * 60))
    _cli(monkeypatch, capsys, "special", "--kind", "short")
    assert seen == [] and PD.verdict("SHJH2")[0] == "void" and _tries("SHJH2") == 0 and PD.waited_h("SHJH2") == 0.0 and JJ.open_films() == ["SHJH2"]


def test_a_judge_that_breaks_never_loses_the_short(monkeypatch, capsys):
    monkeypatch.setattr(SH, "run", lambda **k: {"ok": True, "id": "SHJH3"})
    monkeypatch.setattr(PD, "sweep", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the Sheet did not answer")))
    assert json.loads(_cli(monkeypatch, capsys, "special", "--kind", "short"))["id"] == "SHJH3"


# ------------------------------------------------------------------ a machine without ffmpeg burns nothing
def test_a_machine_without_ffmpeg_burns_no_try_and_no_day(monkeypatch, tmp_path, film):
    from whatifs import judgejob as JJ
    calibrated("D"); seen = _looks(monkeypatch, [YES]); _made("SHJH4", film); _no_ffmpeg(monkeypatch, tmp_path)
    t0 = core.now_utc()
    for d in range(0, 20): assert JJ.tick(now=t0 + H(24 * d)) == {"judged": [], "lost": []}, d         # 20 days of ticks on that machine (it was lost on day 14)
    row = [r for r in core.store().rows("Specials") if r["id"] == "SHJH4"][0]
    assert row["status"] == PD.NO_VERDICT and PD.waited_h("SHJH4") == 0.0 and _tries("SHJH4") == 0 and seen == []


def test_the_tick_itself_asks_through_that_door(monkeypatch, tmp_path, film):
    calibrated("D"); _made("SHJH5", film); _sent(monkeypatch); _no_ffmpeg(monkeypatch, tmp_path)
    PD._keep("SWEEP", PD.WAITED, {"at": core.iso(core.now_utc() - H(24 * 15))})                    # the last sweep was 15 days ago: one counted tick would lose it
    MG.tick()
    assert [r["status"] for r in core.store().rows("Specials") if r["id"] == "SHJH5"] == [PD.NO_VERDICT] and PD.waited_h("SHJH5") == 0.0


def test_a_film_no_look_can_settle_still_has_its_end(monkeypatch, tmp_path, film):
    """What must not change: a film whose paid tries are used up (or whose stills answer is void) is looked at by nobody - its days count on every tick, and
    after CARD_OLD_DAYS of them it is lost and its place owed, as before."""
    from whatifs import filmjudge as FJ, judgejob as JJ
    calibrated("D"); _made("SHJH6", film); _made("SHJH7", film); _no_ffmpeg(monkeypatch, tmp_path); t0 = core.now_utc()
    for _ in range(FJ.LIVE_TRIES): PD._put("SHJH6", FJ.TRIED, "void", {"why": "unread"})
    PD.record_stills("SHJH7", "void", {"why": "the look was switched off"})
    assert JJ.open_films() == []
    JJ.tick(now=t0); out = JJ.tick(now=t0 + H(24 * 14))
    assert sorted(out["lost"]) == ["SHJH6", "SHJH7"]


# ------------------------------------------------------------------ the second road: the tick starts one job that has ffmpeg
def test_the_tick_starts_one_job_for_a_film_that_waits(monkeypatch, tmp_path, film, setting):
    from whatifs import judgejob as JJ
    calibrated("D"); _made("SHJH8", film, status="AWAITING_APPROVAL"); sent = _sent(monkeypatch); _no_ffmpeg(monkeypatch, tmp_path); t0 = core.now_utc()
    setting("SHORTS_TRACK_ON", "FALSE"); setting("CASEFILES_ON", "FALSE"); setting("COMPILATION_ON", "FALSE")
    setting("PAUSED", "TRUE"); MG.tick(); assert sent == []                                          # never while paused
    setting("PAUSED", "FALSE"); MG.tick(); assert sent == [("special.yml", {"kind": "judge"})]        # one job, of the workflow whose machine has ffmpeg
    MG.tick(); assert len(sent) == 1                                                                # not again within the hour
    monkeypatch.setattr(MG, "_gh", lambda path: {"workflow_runs": [{"status": "completed"}, {"status": "in_progress"}]})
    assert JJ.start(t0 + H(2)) is False and len(sent) == 1                                          # never two at a time: a run of that workflow is alive (a Short in the making judges it itself)
    monkeypatch.setattr(MG, "_gh", lambda path: {"workflow_runs": [{"status": "completed"}]})
    setting("SHORTS_LAST_DISPATCH", core.iso(t0 + H(2) - dt.timedelta(minutes=10))); assert JJ.start(t0 + H(2)) is False      # a Short was started minutes ago: GitHub's list may not name it yet
    setting("SHORTS_LAST_DISPATCH", ""); assert JJ.start(t0 + H(2)) is True and len(sent) == 2
    PD._put("SHJH8", __import__("whatifs.filmjudge", fromlist=["TRIED"]).TRIED, "void", {"why": "transport"})      # a paid look failed on the way: an outage of an hour or two never spends the film's three tries
    assert JJ.start(t0 + H(4)) is False and JJ.start(t0 + H(2) + H(JJ.TRY_GAP_H)) is True
    for k in range(3, 40): JJ.start(t0 + H(24 * k))
    assert len(sent) == JJ.STARTS and JJ.open_films() == []                                         # bounded: then its days count on the tick (the door's own end)


def test_google_being_away_for_weeks_never_gives_a_finished_film_up(monkeypatch, film):
    """24 Dec 2026 (Codex): Google's 503, or his empty Google balance (429), three times ended a finished film's judging for ever, and 14 days later the film was lost. A look nobody read
    and nobody billed is no try; the film is asked about once a day until Google is back. A look that was read and paid is kept for the next try: its money stays bounded."""
    from whatifs import filmjudge as FJ, judgejob as JJ
    calibrated("D"); _made("SHJH20", film); sent = _sent(monkeypatch); t0 = core.now_utc(); up = []
    monkeypatch.setattr(MG, "_gh", lambda path: {"workflow_runs": [{"status": "completed"}]})
    def look(src, seconds=FJ.SECONDS, episode=None):
        if up and up.pop(0): return dict(YES)
        FJ._VOID["why"] = "transport"; return None
    monkeypatch.setattr(FJ, "look", look)
    for d in range(20):
        monkeypatch.setattr(JJ, "can_look", lambda: False); assert JJ.start(t0 + H(25 * d)) is True, d           # the tick's machine: one job a day
        monkeypatch.setattr(JJ, "can_look", lambda: True); assert JJ.here() == {"judged": [], "lost": []}, d      # that job finds Google away
    assert len(sent) == 20 and _tries("SHJH20") == 0 and JJ.open_films() == ["SHJH20"]
    up[:] = [True, False]; JJ.here(); assert _tries("SHJH20") == 0 and len(PD._rows("SHJH20", FJ.SEEN)) == 1      # one look was read and paid: it is kept and never paid again, so it is no try (it was one: three such halves gave two films of a practice life up, 25 Dec 2026)
    up[:] = [True]; assert JJ.here()["judged"] == ["SHJH20"] and PD.verdict("SHJH20")[0] == "pass"


def test_a_refused_start_is_not_counted_and_a_judged_film_starts_nothing(monkeypatch, tmp_path, film):
    from whatifs import builds as BLD, judgejob as JJ
    calibrated("D"); _made("SHJH9", film); _no_ffmpeg(monkeypatch, tmp_path)
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: False); assert JJ.start() is False and JJ.open_films() == ["SHJH9"] and not PD._rows("SHJH9", JJ.ASKED)
    sent = _sent(monkeypatch); PD.record("SHJH9", "pass", {}, "x"); assert JJ.start() is False and sent == []


def test_a_machine_with_ffmpeg_starts_no_second_job(monkeypatch, film):
    from whatifs import judgejob as JJ
    calibrated("D"); _made("SHJH10", film); sent = _sent(monkeypatch)
    assert JJ.can_look() and JJ.start() is False and sent == []


def test_the_judge_job_judges_every_waiting_short_and_makes_nothing(monkeypatch, capsys, film):
    calibrated("D"); seen = _looks(monkeypatch, [YES]); _made("SHJH11", film); _made("SHJH12", film)
    monkeypatch.setattr(SH, "run", lambda **k: pytest.fail("the judge's job makes no Short"))
    assert json.loads(_cli(monkeypatch, capsys, "special", "--kind", "judge"))["judged"] == ["SHJH11", "SHJH12"]
    assert PD.verdict("SHJH11")[0] == PD.verdict("SHJH12")[0] == "pass" and len(seen) == 4 and core._cost_buf == []


# ------------------------------------------------------------------ the whole road
def test_the_whole_road_from_the_made_short_to_the_publish_call(monkeypatch, tmp_path, capsys, film, setting):
    """The real making run hands the Short over (its card, 24 hours); the same job judges it; the tick - with NO ffmpeg - lets his silence run out and
    reaches YouTube's upload for that very cut. With no verdict the same tick sends nothing."""
    from whatifs import publish as PUB, launch as LA
    calibrated("D"); _looks(monkeypatch, [YES]); up = []
    setting("TWO_SCREENS_ON", "TRUE"); setting("SHORT_EYE_ON", "TRUE"); setting("SHORTS_REVIEW_FIRST_N", "0"); setting("SHORTS_TRACK_ON", "FALSE")
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); _sent(monkeypatch); real = PUB.yt_upload
    monkeypatch.setattr(PUB, "yt_upload", lambda path, *a, **k: up.append((k.get("short"), __import__("whatifs.release", fromlist=["sha"]).sha(path))) or real(path, *a, **k))
    def made(sid):
        _made(sid, film, status="MADE"); row = next(r for r in core.store().rows("Specials") if r["id"] == sid)
        core.store().update("Specials", "id", sid, {"title": "What if the wind stopped for a day?", "premise": "What if the wind stopped?", "ts": core.iso(), "made": core.iso()})      # THE CALENDAR (22 Dec 2026): made at this very moment, never on a fixed day - a Short older than 14 days is not posted by his silence
        if sid == "SHJHN": core.store().update("Specials", "id", sid, {"script": "The rain stops too."})      # another film: the same one under two ids goes out once (release._twin, 24 Dec 2026)
        row = dict(row, title="What if the wind stopped for a day?")
        for stage in ("short", "short_file"): core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": stage, "feature": "short_shape", "status": "PASS", "evidence": "", "promise": ""}])
        return SH._route(row, row["title"], ["The wind stops."], None, None, 9, core.now_utc())      # the hand-over of a fully checked Short (shorts2._hand_over)
    monkeypatch.setattr(SH, "run", lambda **k: dict(made("SHJHR"), ok=True, id="SHJHR"))
    _cli(monkeypatch, capsys, "special", "--kind", "short"); assert PD.verdict("SHJHR")[0] == "pass"
    made("SHJHN")                                                                                   # its twin, never judged
    _no_ffmpeg(monkeypatch, tmp_path); MG.tick(); assert up == []                                    # his 24 hours still run: nothing goes out
    for r in core.store().rows("Owner_Actions"):
        if r.get("kind") == "special_ready": core.store().update("Owner_Actions", "id", r["id"], {"expires_at": core.iso(core.now_utc() - H(1))})
    MG.tick()
    rows = {r["id"]: r for r in core.store().rows("Specials")}
    assert len(up) == 1 and up[0] == (True, rows["SHJHR"]["sha"]) and rows["SHJHR"]["status"] == "POSTED" and rows["SHJHR"]["yt_id"], (up, rows["SHJHR"])
    assert rows["SHJHN"]["status"] == PD.NO_VERDICT and not rows["SHJHN"].get("yt_id")


def test_with_the_hd_gate_on_the_tick_opens_the_private_short_from_the_stored_verdict(monkeypatch, tmp_path, film, setting):
    """HD_GATE_ON is TRUE on his Sheet (22 Dec; FALSE in code): a passed Short goes up PRIVATE and hdgate.go_public opens it from the tick, asking the door
    again (R4). That question is answered by the two rows on record - the judge's verdict and the digest of the cut that went up - with no film at hand,
    no look and no ffmpeg; and it is a real question: while the newest verdict is a fail the Short stays private."""
    from whatifs import filmjudge as FJ, hdgate as HG, launch as LA, publish as PUB, release as REL
    calibrated("D"); setting("HD_GATE_ON", "TRUE"); setting("SHORTS_TRACK_ON", "FALSE"); monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); _sent(monkeypatch)
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"sd": True})                                   # YouTube does not show it in HD yet
    _made("SHJHD", film, status="MADE"); core.store().update("Specials", "id", "SHJHD", {"title": "What if the wind stopped for a day?", "checks": "pass"})
    cut = REL.sha(film); PD.record("SHJHD", "pass", {}, cut); _no_ffmpeg(monkeypatch, tmp_path)
    REL.approved("SHJHD"); MG.tick()
    vid = next(r for r in core.store().rows("Specials") if r["id"] == "SHJHD")["yt_id"]
    assert vid and PUB.yt_read(vid)["privacy"] == "private" and HG.row(vid)["state"] == HG.WAITING and PD.sent_digest("SHJHD") == cut
    real = HG.go_public
    def bare(*a, **k):                                                                              # the opening itself: the film is not there, nobody looks, nothing is measured
        m = pytest.MonkeyPatch()
        try:
            for mod, name in ((REL, "master"), (REL, "sha"), (FJ, "film_verdict"), (FJ, "measures")):
                m.setattr(mod, name, lambda *_a, _n=name, **_k: pytest.fail(f"the opening of a private Short asked for {_n}"))
            return real(*a, **k)
        finally: m.undo()
    monkeypatch.setattr(HG, "go_public", bare)
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {})                                             # now it does
    PD.record("SHJHD", "fail", {}, cut); MG.tick(); assert PUB.yt_read(vid)["privacy"] == "private" and HG.row(vid)["state"] == HG.WAITING
    PD.record("SHJHD", "pass", {}, cut); MG.tick(); assert PUB.yt_read(vid)["privacy"] == "public" and HG.row(vid)["state"] == HG.PUBLIC


# ------------------------------------------------------------------ the test that would have caught it: no job reaches ffmpeg on a machine without it
def test_every_job_that_shells_out_to_ffmpeg_installs_it():
    """Every job of every workflow file whose steps hold no ffmpeg: from its own command, every function it can reach that calls ffmpeg or ffprobe, by the
    code itself (tests/ffmpeg_reach.py). Only what stands in GUARDED (asks for ffmpeg first) and in KNOWN (told, with its writer) may be reached."""
    bad = FR.without_ffmpeg(ROOT, cut=set(FR.GUARDED) | set(FR.KNOWN))
    assert bad == {}, json.dumps(bad, indent=1)


def test_the_two_lists_hold_only_what_is_really_reached():
    """A line whose fault was mended must leave the list: each KNOWN place is still reached by a job without ffmpeg and still calls it; each guard asks first."""
    reach = FR.without_ffmpeg(ROOT, cut=set(), roots=True); hit = {f for fs in reach.values() for f in fs}
    assert set(FR.KNOWN) <= hit, set(FR.KNOWN) - hit
    for f in FR.GUARDED: assert "can_look()" in FR.source(ROOT, f), f


def test_the_jobs_that_ask_the_judge_have_ffmpeg():
    """Typed, not derived: the job that makes a Short, the judge's own job (the same one) and the proving run install it in a step of their own."""
    for wf, job, words in (("special.yml", "special", "whatifs.cli special --kind"), ("calibrate.yml", "calibrate", "whatifs.filmjudge calibrate")):
        j = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", wf), encoding="utf-8"))["jobs"][job]
        assert FR.has_ffmpeg(j) and words in json.dumps(j["steps"]), (wf, job)
    from whatifs import judgejob as JJ
    job = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "special.yml"), encoding="utf-8"))["jobs"]["special"]
    assert job["timeout-minutes"] == SH.SHORT_JOB_MIN and JJ.KIND in cli.SPECIAL_KINDS and job["concurrency"]["cancel-in-progress"] is False
