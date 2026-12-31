"""C2 (desk, 22 Dec): NO MONEY ON A FILM NO JUDGE CAN PASS. The film judge is proven on Shorts only (filmjudge.film_verdict answers void for every other
kind) and a film without its pass never goes public - so from the day the Shorts judge passes, a long video would be made, paid for and taken private.
publicdoor.may_start answers no for a kind outside publicdoor.JUDGED_KINDS before anything is bought, the owner is told once, the Shorts go on, and the
list is tied here to what film_verdict really does. Fake mode, no keys, no network."""
import datetime as dt, glob, json, os, re, sys
import pytest
from whatifs import core, publicdoor as DOOR, filmjudge as FJ, manage as MG, cli, shorts2 as SH2, spinoff as SPO, episode as EP, launch as LA, preprod as PP, preview as PV
from tests.test_m_judge_ready import Paid, _paid, _plant_cli, _ready, _tick_dispatch, _void_lines

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "judgevoid|long"
LONGS = ("long", "compilation", "casefiles")


def _long_lines(): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == KEY]


def _asked_kinds():
    """Every kind a paid start of the code asks for."""
    out = set()
    for p in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True):
        out |= set(re.findall(r'\.may_start\("(\w+)"', open(p, encoding="utf-8").read()))
    return out


# ------------------------------------------------------------------ with a passed Shorts judge a long video does not start, nothing is bought
def test_no_long_video_starts_on_the_shorts_judges_pass(monkeypatch, capsys):
    _ready(); assert DOOR.judge_ready()[0] is True                                # the Shorts judge has passed
    ran = _plant_cli(monkeypatch); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "produce", "2026-12-26T15:00:00Z"])
    cli.main()
    assert ran == [] and json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {"ok": False, "skipped": "judge_void"}


def test_the_production_itself_stops_before_its_first_step(monkeypatch):
    _ready(); _paid(monkeypatch, LA, "due_check")                                 # the first step after the question
    r = EP.produce((core.now_utc() + dt.timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    assert r["ok"] is False and r["skipped"] == "judge_void" and "'long'" in r["why"] and "no proven film judge" in r["why"], r
    assert core.store().rows("Episodes") == [] and core.store().rows("Cost_Log") == []


def test_the_tick_offers_no_slot(monkeypatch):
    _ready(); monkeypatch.setattr(MG, "audit_gate", lambda eps: (True, ""))
    asked = []; monkeypatch.setattr(MG.G, "can_start_episode", lambda: asked.append(1) or (False, "count"))
    assert MG._produce_slot([]) is None and asked == [] and core.store().rows("Episodes") == []


def test_no_compilation_and_no_case_files_film_is_bought(monkeypatch):
    from whatifs import contract as CON
    _ready(); _paid(monkeypatch, SPO, "pick_cases"); _paid(monkeypatch, CON, "_channel_lock")
    for r in (SPO.run(force=True), SPO.compile_month(force=True)):
        assert r["ok"] is False and r["why"].startswith("not made: no proven film judge"), r


def test_the_early_writing_of_a_long_video_is_not_bought(monkeypatch):
    """preprod.yml runs every hour and pays the writers' room for the next long video: it asks the same question, his --force included."""
    ran = []; monkeypatch.setattr(PV, "run", lambda mode="preview": ran.append(mode) or {"ok": True})
    monkeypatch.setattr(PP, "due", lambda now=None: core.now_utc() + dt.timedelta(hours=40))
    _ready()
    assert PP.run(check_only=True) == "no" and PP.run()["due"] is False and PP.run(force=True)["due"] is False and ran == []
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short", "long"))                   # guard: long videos open, the early writing runs as before
    assert PP.run(check_only=True) == "yes" and PP.run()["ok"] is True and ran == ["preprod"]


# ------------------------------------------------------------------ the owner's one line
def test_he_is_told_once_over_many_ticks_and_the_line_closes_when_long_opens(monkeypatch, setting):
    _tick_dispatch(monkeypatch, setting); monkeypatch.setattr(MG, "audit_gate", lambda eps: (True, "")); setting("PAUSED", "FALSE"); setting("VOICE", "C")
    _ready()
    asked = []; real = DOOR.may_start; monkeypatch.setattr(DOOR, "may_start", lambda kind, *a, **k: asked.append(kind) or real(kind, *a, **k))
    for _ in range(4): MG.tick()
    assert asked.count("long") == 4 and asked.count("compilation") == 4, asked      # every tick asked; one line was written
    rows = _long_lines()
    assert len(rows) == 1 and rows[0]["status"] in ("OPEN", "QUEUED") and rows[0]["text"].startswith("Long videos"), rows
    assert "does not stop the Shorts" in rows[0]["text"] and "\n" not in rows[0]["text"] and rows[0]["buttons"] == "[]"
    assert _void_lines() == []                                                    # "nothing is made" is not said: Shorts are made
    core.store().update("Owner_Actions", "id", rows[0]["id"], {"status": "EXPIRED"})      # it left his screens by itself after its days: never said a second time
    MG.tick(); assert len(_long_lines()) == 1
    core.store().update("Owner_Actions", "id", rows[0]["id"], {"status": "OPEN"})
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short", "long"))                   # the long-video judge is built: the one change
    assert DOOR.may_start("long")[0] is True and _long_lines()[0]["status"] == "ANSWERED"


def test_while_no_judge_is_ready_the_old_line_alone_is_said():
    assert DOOR.may_start("long") == (False, "the film judge is not calibrated yet")
    assert len(_void_lines()) == 1 and _long_lines() == []


def test_the_wait_is_never_told_as_production_stopped(monkeypatch, setting):
    """memos.stall pushes "No long video was made in 7 days ... tries again at every run" once a slot passed with none made: untrue while long videos wait."""
    from whatifs.org import memos as M
    _ready(); setting("PAUSED", "FALSE"); now = dt.datetime(2027, 1, 12, 12, tzinfo=dt.timezone.utc)
    core.store().append("Episodes", [{"episode_id": "EPOLD", "status": "LIVE", "yt_id": "v", "slot_et": "2026-11-10T15:00:00Z", "updated": "2026-11-12T00:00:00Z", "uploaded_at": "2026-11-09T00:00:00Z"}])
    assert DOOR.may_start("long")[0] is False and M.stall(now=now) == ""
    core.store().update("Owner_Actions", "id", _long_lines()[0]["id"], {"status": "EXPIRED"}); assert M.stall(now=now) == ""      # his line has left his screens: still no alarm
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short", "long")); assert M.stall(now=now) != ""      # guard: long videos open and none is made: the alarm is as before


# ------------------------------------------------------------------ a Short is as it was
def test_a_short_still_starts(monkeypatch, setting):
    sent = _tick_dispatch(monkeypatch, setting); setting("PAUSED", "FALSE"); _ready(); MG.tick()
    assert [i.get("kind") for wf, i in sent if wf == "special.yml"] == ["short"], sent      # the tick starts the Short, and neither of the two long films
    _paid(monkeypatch, LA, "due_check")
    with pytest.raises(Paid): SH2.run(force=True)


@pytest.mark.parametrize("form", [None, "D", "Z"])
def test_the_answer_for_a_short_is_the_shorts_judges_own(form):
    _ready(); n = len(core.store().rows("Owner_Actions"))
    assert DOOR.may_start("short", form=form) == DOOR.judge_ready(form)
    assert _long_lines() == [] and len(core.store().rows("Owner_Actions")) == n + (form == "Z")      # Z has no proven judge: its own line, as before


# ------------------------------------------------------------------ the list is what the judge really does
def test_the_list_is_tied_to_the_film_judge():
    _ready(); shut = FJ.film_verdict("NOFILM", "no such kind")                     # what the judge answers for a kind it cannot judge
    assert shut[0] == "void"
    kinds = _asked_kinds(); assert set(LONGS) | {"short"} <= kinds, kinds
    for k in sorted(kinds | set(DOOR.JUDGED_KINDS)):
        status, ev = FJ.film_verdict("NOFILM", k)
        if k in DOOR.JUDGED_KINDS: assert ev["why"] != shut[1]["why"], f"{k} is in publicdoor.JUDGED_KINDS but film_verdict refuses it for its kind: it would be paid for and never go public"
        else: assert (status, ev["why"]) == ("void", shut[1]["why"]), f"film_verdict judges {k} now: open it in publicdoor.JUDGED_KINDS"
    assert FJ.film_verdict("NOFILM", "short")[1]["why"] == "no Short of this id is on record"
    assert DOOR.may_start("short")[0] is True
    for k in LONGS:
        ok, why = DOOR.may_start(k); assert ok is False and f"'{k}'" in why, (k, why)


@pytest.mark.parametrize("kind", ["compilation", "casefiles"])
def test_a_compilation_or_case_files_film_has_no_road_to_a_pass(monkeypatch, tmp_path, kind):
    """Why the two are stopped too: their one upload asks the door the minute the film is made (no verdict can be on record yet), and the sweep that judges
    waiting films never lists them - so the film is held for ever, its cost spent."""
    _ready(); film = tmp_path / "f.mp4"; film.write_bytes(b"film"); ups = []
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: ups.append(a) or "vid")
    rec = SPO._publish_long(str(film), "t", "d", "CMX1")
    assert rec["status"] == DOOR.NO_VERDICT and ups == [], rec
    core.store().append("Specials", [{"id": "CMX1", "kind": kind, "status": rec["status"], "ts": core.iso()}])
    judged = []; monkeypatch.setattr(DOOR, "_judge", lambda: (lambda fid, k, path: judged.append(fid) or ("pass", {"digest": "d"})))
    assert DOOR.waiting() == [] and DOOR.sweep()["judged"] == [] and judged == [] and DOOR.verdict("CMX1") == ("void", "")
