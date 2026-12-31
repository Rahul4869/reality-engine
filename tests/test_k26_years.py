"""JOB K26, the years alone: what is cleaned up, bought, held back and told. Offline, made-up films only."""
import contextlib
import datetime as dt, json, os, zipfile
import pytest
from whatifs import core


def _made(fid, what, tmp_path, now, members=("x.bin",)):
    """One kept step of a film: its archive in the stand-in Drive and its row."""
    from whatifs import publish as PUB, setfilm as SF, setplan as SPL
    z = str(tmp_path / "a.zip")
    with zipfile.ZipFile(z, "w") as f:
        for m in members: f.writestr(m, "made up " + m)
    drive = PUB.drive_upload(z, f"{fid}_{what}.zip")[0]
    SPL._row(SF.MADE, f"{fid}|{what}", now, ts=core.iso(now - dt.timedelta(days=90)), short_id=drive, json="{}")


def _by_name(name, tmp_path):
    from whatifs import publish as PUB
    f = tmp_path / name; f.write_bytes(b"made up"); PUB.drive_upload(str(f), name)


def _there(name):
    from whatifs import publish as PUB
    return os.path.exists(os.path.join(PUB._fake_drive(), name))


def _film(fid, status, now, age=90):
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "status": status, "ts": core.iso(now - dt.timedelta(days=age)), "yt_id": "vid" + fid}])


@contextlib.contextmanager
def _patched():
    """What is set in here is undone at its end (the proof's serial runner gives `monkeypatch` no `context`: tests/test_v12_floor.py)."""
    m = pytest.MonkeyPatch()
    try: yield m
    finally: m.undo()


# 1 -------------------------------------------------------------- old picture files
@pytest.mark.parametrize("status", ["HELD", "MADE", "SENDING"])
def test_a_film_that_is_not_posted_keeps_every_picture(status, tmp_path):
    from whatifs import setfilm as SF
    now = core.now_utc(); _film("YRA", status, now)
    for what in ("paint-flow_01", "pscene000", "pic-p1"): _made("YRA", what, tmp_path, now)
    assert SF.sweep_old(now) == 0 and all(_there(f"YRA_{w}.zip") for w in ("paint-flow_01", "pscene000", "pic-p1"))


def test_only_raw_pictures_go_and_the_film_still_comes_back(tmp_path):
    from whatifs import paintbuy as PB, setfilm as SF
    now = core.now_utc(); _film("YRB", "POSTED", now)
    plain, cast = PB.sheet_name("YRB", "flow_01"), PB.sheet_name("YRB", "flow_cast_1")
    cut, people = PB.field_name("YRB", "flow_01", "s001"), PB.field_name("YRB", "flow_cast_1", "bo")
    _made("YRB", "paint-flow_01", tmp_path, now, (plain, "fields/" + cut)); _made("YRB", "paint-flow_cast_1", tmp_path, now, (cast, "fields/" + people))
    _by_name(plain, tmp_path); _by_name(cast, tmp_path); _by_name(people, tmp_path)      # one cut field was never kept by its name
    kept = ("film", "voice", "script", "rec", "covers", "alive", "write")
    for what in ("pscene000", "pic-p1") + kept: _made("YRB", what, tmp_path, now)
    SF.sweep_old(now)
    assert not any(_there(f"YRB_{w}.zip") for w in ("paint-flow_01", "paint-flow_cast_1", "pscene000", "pic-p1"))
    assert all(_there(f"YRB_{w}.zip") for w in kept)
    assert _there(cut) and _there(people) and _there(cast) and not _there(plain)      # a Short of any age reads the cut fields and the people's sheet by name
    wd = tmp_path / "back"; wd.mkdir()
    assert set(SF._back({"id": "YRB"}, str(wd))) == set(kept)


def test_one_job_takes_few_files_and_a_drive_error_stops_nothing(tmp_path, monkeypatch):
    from whatifs import publish as PUB, setfilm as SF
    now = core.now_utc(); _film("YRC", "POSTED", now); real = PUB.drive_delete
    for k in range(SF.SWEPT_MOST + 5): _made("YRC", f"pscene{k:03d}", tmp_path, now)
    def delete(f):
        if f == "YRC_pscene000.zip": raise RuntimeError("Drive 503")
        return real(f)
    monkeypatch.setattr(PUB, "drive_delete", delete)
    assert SF.sweep_old(now) == SF.SWEPT_MOST and _there("YRC_pscene000.zip")
    assert SF.sweep_old(now) == 4


# 2 -------------------------------------------------------------- one law buys scenes for a short machine month
def test_only_the_count_the_money_carries_buys_scenes(tmp_path, monkeypatch, setting):
    from tests.test_flowplan_30dec import _bought
    from whatifs import freemotion as FM, governor as G, paintalive as PA
    p, script, wd, buys, jobs, take, look = _bought(tmp_path, monkeypatch, setting, 1e4)
    monkeypatch.setattr(G, "long_first", lambda: True); monkeypatch.setattr(G, "long_kept", lambda now=None, left=None, pace=True: 1 if pace else 30)      # the calendar allows 30, the money carries one
    monkeypatch.setattr(PA, "month_usd_left", lambda: (10.0, 10.0)); monkeypatch.setattr(FM, "credit_left", lambda: 10.0); monkeypatch.setattr(PA, "extra_great", lambda n: 0)
    known = PA.order(p, script, wd, take, look, room=9.0)
    assert len(buys) == 3 and known["great"] == 3      # the film's great moments and nothing beside them


@pytest.mark.parametrize("carried, said", [(2, False), (6, True)])
def test_the_machines_month_is_told_by_the_films_the_money_carries(carried, said, monkeypatch, setting):
    from whatifs import facts as FA, flowplan as FP, governor as G
    cards = []; setting("PAINTED_ON", "TRUE")
    monkeypatch.setattr(FA, "_say", lambda key, text: cards.append(text)); monkeypatch.setattr(FA, "_modal", lambda: (True, 30.0, 40.0))
    monkeypatch.setattr(FP, "on", lambda: True); monkeypatch.setattr(FP, "usual_usd", lambda *a: 4.0); monkeypatch.setattr(G, "long_kept", lambda now=None, left=None, pace=True: carried if pace else 30)
    FA._modal_month(core.now_utc())
    assert bool(cards) is said
    if said: assert "6 films" in cards[0] and "bought" in cards[0] and "30" not in cards[0] and "waits" not in cards[0]


# 3 -------------------------------------------------------------- what is kept for films to come holds their machine money
def test_every_sum_keeps_the_machines_money_of_the_films_to_come(setting, monkeypatch):
    from whatifs import governor as G, paintalive as PA, replan as RP, shorts2 as SH, unwatched as UNW
    from whatifs.org import finance as FIN
    monkeypatch.setattr(G, "long_first", lambda: True); monkeypatch.setattr(G, "long_kept", lambda *a, **k: 2); monkeypatch.setattr(G, "long_price", lambda *a: 500.0)
    monkeypatch.setattr(G, "long_keep_inr", lambda n: n * 500.0 + 2000.0); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 10000.0)
    setting("MONTH_RESERVE_INR", "0"); setting("REPLAN_FLOOR_INR", "0"); setting("REPLAN_LASTWEEK_FLOOR_INR", "0")
    assert RP.free_inr(core.now_utc()) == 7000.0
    monkeypatch.setattr(G, "motion_on", lambda: True); monkeypatch.setattr(FIN, "google_credit_inr", lambda now=None: 0.0); monkeypatch.setattr(FIN, "google_cover", lambda now=None: 0.0)
    assert G.motion_share()["free_inr"] == 7000.0
    monkeypatch.setattr(FIN, "google_credit_inr", lambda now=None: 5000.0); monkeypatch.setattr(G, "google_parts", lambda: (0.0, 0.0)); monkeypatch.setattr(G, "_shorts_owed", lambda *a, **k: 0); monkeypatch.setattr(SH, "made_this_month", lambda now=None: 0)
    monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(PA, "month_usd_left", lambda: (0.0, 0.0))
    assert UNW._ultra_left(core.now_utc()) == pytest.approx(5000.0 - PA.bought_inr(2 * (PA.FILM_USD + PA.SHORT_USD)))      # the scenes to be bought are Google's


# 4 -------------------------------------------------------------- a finished film's upload never waits for minutes
@pytest.mark.parametrize("says, starts", [("send", True), ("file", True), ("film", False)])
def test_a_finished_comic_film_goes_up_without_minutes(says, starts, setting, monkeypatch):
    from whatifs import builds as BLD, comicfilm as CF, machine_time as MT, publicdoor as DOOR, setfilm as SF
    setting("COMIC_ON", "TRUE"); setting("REPO_VISIBILITY", "private"); setting("SET_LAST_DISPATCH", "")
    monkeypatch.setattr(CF, "due", lambda *a, **k: says); monkeypatch.setattr(DOOR, "youtube_refuses", lambda: "")
    monkeypatch.setattr(MT, "room", lambda *a, **k: (False, "no minutes")); monkeypatch.setattr(MT, "held", lambda *a, **k: None); monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: True)
    assert SF.start(core.now_utc()) is starts


# 5 -------------------------------------------------------------- the backups are found when their tab is lost
def test_restore_finds_the_backup_files_in_drive_when_the_tab_is_lost(tmp_path, monkeypatch, setting):
    from whatifs import caretaker as CT, publish as PUB
    monkeypatch.setenv("WI_WORK", str(tmp_path)); setting("SHEET_BACKUP_ON", "TRUE")
    name = CT.backup(core.now_utc()); PUB.drive_upload(str(tmp_path / name), name)
    got = CT.restore(st=core.LocalStore(str(tmp_path / "empty.json")))      # a Sheet with no tab left
    assert got["ok"] and got["backup"] == name, got["lines"]


# 6 -------------------------------------------------------------- failing backups are one card until one succeeds
def _cards(kind):
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


def _seen():
    for r in core.store().rows("Owner_Actions"): core.store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED"})


def test_a_failing_backup_is_one_card_until_one_succeeds(tmp_path, monkeypatch, setting):
    from whatifs import caretaker as CT, notify as NT
    sent = []; real = NT.send
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: sent.append(kind) or real(kind, text, *a, **k))
    monkeypatch.setenv("WI_WORK", str(tmp_path)); setting("SHEET_BACKUP_ON", "TRUE"); now = core.now_utc(); st = core.store(); rows = st.rows
    def unreadable(tab):
        if tab == "Lifetime": raise RuntimeError("that tab cannot be read")
        return rows(tab)
    def fail(days):
        with _patched() as m:
            m.setattr(st, "rows", unreadable)
            with pytest.raises(RuntimeError): CT.backup(now + dt.timedelta(days=days))
    fail(-21); assert sent == ["pipeline_stop"]      # an unreadable tab is told too
    _seen(); fail(-14); assert sent == ["pipeline_stop"]      # "Seen" brings no second card
    CT.backup(now + dt.timedelta(seconds=2))
    monkeypatch.setattr(core, "now_utc", lambda: now + dt.timedelta(days=7)); monkeypatch.setattr(NT, "now_utc", lambda: now + dt.timedelta(days=7))
    fail(7); assert sent == ["pipeline_stop"] * 2


def test_failed_proofs_are_one_card_until_one_is_whole(tmp_path, monkeypatch, setting):
    from whatifs import caretaker as CT, notify as NT
    sent = []
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: sent.append(k.get("dedupe_key")) or "id")
    monkeypatch.setenv("WI_WORK", str(tmp_path)); setting("BACKUP_PROOF_ON", "TRUE"); setting("BACKUP_PROVEN", "")
    for week in (1, 2):
        core.store().append("Backups", [{"ts": core.iso(), "name": f"reality_engine_backup_2026-W0{week}.zip", "file": "x", "counts": "{}"}])
        assert CT.backup_proof(core.now_utc()) == "not whole"
    assert sent == ["backup_bad|proof"]


# 7 -------------------------------------------------------------- the right secret is named
def test_a_dead_drive_key_names_its_own_secret(monkeypatch):
    from whatifs import notify as NT, preflight as PF
    said = []
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: said.append(text)); monkeypatch.setattr(NT, "out_of_band", lambda kind, text, *a, **k: said.append(text)); monkeypatch.setattr(NT, "by_github", lambda *a, **k: None)
    monkeypatch.setenv("G_REFRESH_DRIVE", "made-up")
    e = core.GoogleSignInDead("Google Drive sign-in failed (400): invalid_grant"); e.kind = "drive"
    PF.signin_dead(e)
    assert len(said) == 1 and "G_REFRESH_DRIVE" in said[0] and "Drive" in said[0] and "secret G_REFRESH." not in said[0] and "no Sheet" not in said[0]


# 8 -------------------------------------------------------------- the job's own token is one rule
def test_a_refused_github_key_is_told_where_the_job_has_only_gh_token(monkeypatch):
    import requests, types
    from whatifs import builds as BD, notify as NT
    said = []; monkeypatch.setattr(BD, "_EXPIRED", [False])
    monkeypatch.setenv("GH_MERGE_TOKEN", "his"); monkeypatch.setenv("GH_TOKEN", "own"); monkeypatch.delenv("GH_ACTIONS_TOKEN", raising=False)
    monkeypatch.setattr(requests, "get", lambda *a, **k: types.SimpleNamespace(status_code=401)); monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: said.append(text))
    BD._his_key()
    assert BD._EXPIRED[0] and len(said) == 1 and "GH_MERGE_TOKEN" in said[0]
