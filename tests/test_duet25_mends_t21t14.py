"""JOB 25 PART D, a second reading of T21 (76befa4) and T14 (d0dec05). Runs against branch mends-18dec (8054dba).
Every test here FAILS on 8054dba as it is; each proves one fault the two mends left. Offline only (WI_FAKE, the local fake Sheet)."""
import base64, datetime as dt, importlib, json, os
import pytest
from whatifs import core, shorts2 as SH, ladder as LAD, publish as PUB, notify as NT, brain as BR, machine_time as MT, dash as DS

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 16, 6, 0, tzinfo=UTC)          # a Wednesday (as tests/test_m_keep_after_make.py)
T20 = dt.datetime(2026, 12, 20, 12, 0, tzinfo=UTC)          # 12 days left in the month (as tests/test_m12_machine_mails.py)


# ------------------------------------------------------------------ T21: one real offline Short (set-up of tests/test_m_keep_after_make.py)
def _shipped_cells(setting):
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])

def _short(monkeypatch, setting):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    _shipped_cells(setting); setting("SHORTS_REVIEW_FIRST_N", "0")
    core.store().append("Premise_Bench", [{"bench_id": "B0", "premise": "What if the Moon left tonight?", "headline": "What if the Moon left tonight?",
                                           "family": "", "ptype": "collective", "status": "READY", "claude_score": 9, "gemini_score": 9, "combined": 9,
                                           "added": core.iso()}])

def _once(fn):
    """The call raises ONCE, as a Sheet hiccup does, and works after."""
    state = {"n": 0}
    def f(*a, **k):
        state["n"] += 1
        if state["n"] == 1: raise RuntimeError("the Sheet hiccuped")
        return fn(*a, **k)
    return f

def _row(sid): return [x for x in core.store().rows("Specials") if x.get("id") == sid]


def test_a_sheet_hiccup_on_the_count_after_the_forecast_still_writes_the_paid_short_failed(monkeypatch, setting):
    """A one-off Sheet read error right after the forecast (the count of reviewed Shorts) still writes the paid Short FAILED, so it is never posted and the cadence pays for another."""
    _short(monkeypatch, setting); sid = "SH202612160611"
    armed = {"on": False}; real_fc = BR.forecast; real_rows = SH._rows
    def fc(*a, **k): armed["on"] = True; return real_fc(*a, **k)
    def rows():
        if armed["on"]: armed["on"] = False; raise RuntimeError("the Sheet hiccuped")
        return real_rows()
    monkeypatch.setattr(BR, "forecast", fc); monkeypatch.setattr(SH, "_rows", rows)
    r = SH.run(force=True, now=NOW, episode_id=sid)
    row = _row(sid)
    assert len(row) == 1, row
    assert not str(row[0].get("status") or "").startswith("FAILED") and SH._made(row[0]), (r, row[0].get("status"), row[0].get("made"))


def test_a_short_whose_ladder_step_failed_once_is_never_on_the_ladder(monkeypatch, setting):
    """A Short whose ladder row failed to write once is made, handed over and goes public, but never gets a ladder row, so its topic can never earn a long video and nobody is told."""
    _short(monkeypatch, setting); sid = "SH202612160612"
    monkeypatch.setattr(LAD, "enter", _once(LAD.enter))
    SH.run(force=True, now=NOW, episode_id=sid)
    row = _row(sid); assert len(row) == 1 and SH._made(row[0]), row
    LAD.went_public(sid, "yt" + sid, NOW + dt.timedelta(hours=2))          # the release door's call when the Short goes public (release.py:618)
    LAD.read(NOW + dt.timedelta(days=1))                                     # the ladder's own daily pass
    assert LAD.row(sid), [r.get("id") for r in LAD.rows()]


def test_a_brain_tag_that_failed_once_is_rewritten_with_the_wrong_format_and_hook(monkeypatch, setting):
    """A Short whose brain tag failed once is tagged later by the learning job as format ENSEMBLE with hook unknown, so the learning core counts it in the wrong arm."""
    _short(monkeypatch, setting); sid = "SH202612160613"
    monkeypatch.setattr(BR, "tag", _once(BR.tag))
    SH.run(force=True, now=NOW, episode_id=sid)
    row = _row(sid); assert len(row) == 1 and SH._made(row[0]), row
    fmt, hook = str(row[0].get("format") or ""), str(row[0].get("hook") or "")
    assert fmt and hook, row[0]
    if not row[0].get("yt_id"): core.store().update("Specials", "id", sid, {"yt_id": "yt" + sid, "ts": core.iso(NOW)})      # it went public
    BR.ingest_shorts(NOW + dt.timedelta(days=4))                             # the learning job tags every Short that has no features yet
    vf = [x for x in core.store().rows("Video_Features") if x.get("video_key") == sid]
    assert len(vf) == 1, vf
    assert (vf[0].get("lead"), vf[0].get("hook")) == (fmt.upper(), hook), (vf[0].get("lead"), vf[0].get("hook"), fmt, hook)


# ------------------------------------------------------------------ T14: the machine-time messages (set-up of tests/test_m12_machine_mails.py)
def _plant(setting, now, used, days=None):
    setting("MACHINE_TIME_STATE", json.dumps({"m": now.strftime("%Y-%m"), "day": now.date().isoformat(), "done": {}, "usd": {"base": used, "prod": 0.0, "test": 0.0},
                                              "days": days or {}, "live": 0.0, "avg": {"produce": [], "short": [], "checks": []},
                                              "at": core.iso(now - dt.timedelta(hours=1)), "behind": False, "err": "", "last": {}}))

def _screens(monkeypatch, setting, now):
    setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    monkeypatch.setattr(MT, "now_utc", lambda: now); monkeypatch.setattr(DS, "now_utc", lambda: now)

def _key(k): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == k]

def _tap(monkeypatch, obj):
    """One tap of the page as the Worker forwards it (the relay's encryption, as tests/test_v12_owner.py _dash_action does it; a test key)."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64encode(bytes(range(32))).decode(); monkeypatch.setenv("WA_RELAY_KEY", key); n = os.urandom(12)
    c = AESGCM(base64.b64decode(key)).encrypt(n, json.dumps(obj).encode(), None)
    return json.dumps({"c": base64.b64encode(c).decode(), "n": base64.b64encode(n).decode()})


def test_a_told_raise_that_hits_a_sheet_hiccup_is_counted_twice_when_he_taps_again(monkeypatch, setting):
    """When the withdrawal after "I raised it" hits a Sheet hiccup, his page says not done and to tap again although the raise was already counted, so his second tap counts USD 8 as 16."""
    _screens(monkeypatch, setting, T20); setting("MACHINE_LIMIT_USD", "33"); setting("MACHINE_WARN_SENT", "2026-12:base")
    real_set = DS.set_setting; hit = {"n": 0}
    def flaky(key, val, *a, **k):
        if key == "MACHINE_WARN_SENT" and not hit["n"]: hit["n"] += 1; raise RuntimeError("the Sheet hiccuped")
        return real_set(key, val, *a, **k)
    monkeypatch.setattr(DS, "set_setting", flaky)
    DS.handle_action(_tap(monkeypatch, {"id": "d-1", "verb": "FUNDED|github|8", "ts": 1, "src": "dash"}))
    acks = core.store().rows("Dash_Acks"); first = [a for a in acks if a.get("id") == "d-1"] or acks
    if "tap it again" in str(first[-1].get("note") or "").lower():          # he does what his page says
        DS.handle_action(_tap(monkeypatch, {"id": "d-2", "verb": "FUNDED|github|8", "ts": 2, "src": "dash"}))
    assert core.S("MACHINE_LIMIT_USD", float) == 41.0, (core.S("MACHINE_LIMIT_USD"), [(a.get("verb"), a.get("ok"), a.get("note")) for a in acks])


def test_a_told_raise_leaves_the_held_alarm_and_the_pace_card_open(monkeypatch, setting):
    """After he taps "I raised it" for GitHub, the "Held for machine time" alarm, the held Short's card and "runs out on 27 Dec" stay open and his page still reads Held, though none is true any more."""
    _screens(monkeypatch, setting, T20)
    day = {"base": 0.3, "prod": 0.5, "test": 0.2}
    _plant(setting, T20, 5.0, {"2026-12-17": day, "2026-12-18": day, "2026-12-19": day}); assert MT.watch(T20) == ["2026-12:pace"]      # 7.00 left at 1.00 a day: 27 Dec
    MT.held("produce", "USD 0.50 of machine time is left this month")      # MOVED BY BATTLE A5: a Short is never held for machine time; the long video still is
    assert _key("pipeline_stop|machine|2026-12")[0]["status"] == "OPEN" and _key("machine_time|2026-12|held|produce")[0]["status"] == "OPEN"
    assert DS.funded("github", "8")[0] and core.S("MACHINE_LIMIT_USD", float) == 20.0                  # 15.00 left at 1.00 a day: past 1 Jan
    assert MT.reading(T20)["wall"] is None and MT.room("produce", T20)[0]                              # nothing runs out, the long video has room
    MT.watch(T20)
    still = {k: _key(k)[0]["status"] for k in ("pipeline_stop|machine|2026-12", "machine_time|2026-12|held|produce", "machine_time|2026-12|pace")}
    assert still == {k: "ANSWERED" for k in still} and MT.reading(T20)["tag"] != "Held", (still, MT.reading(T20)["tag"])
