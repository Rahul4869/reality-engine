"""v12 PK1 (alarms that close themselves) and PK2 (the long-video publish hour learned from the channel's own first-24-hour counts), U3 patch PK1-PK4 + MS1,
row TYPE-PK-A. Every test passes its own clock (T0 / FIXED / a patched now_utc): no test reads today's date. PK_SHIFT_DAYS moves every clock (the self-check)."""
import datetime as dt, os
import pytest
from whatifs import core, notify as NT, growth as GR, manage as MG, episode as EP, wa as WA, dash as DASH, publish as PUB
from whatifs.org import runner as RUN

UTC = dt.timezone.utc
SHIFT = dt.timedelta(days=int(os.environ.get("PK_SHIFT_DAYS", "0")))
T0 = dt.datetime(2026, 12, 2, 12, 0, tzinfo=UTC) + SHIFT            # a Wednesday
FIXED = dt.datetime(2026, 12, 1, tzinfo=UTC) + SHIFT
H = dt.timedelta(hours=1)
D = dt.timedelta(days=1)
_N = [0]


def _on(setting): setting("TWO_SCREENS_ON", "TRUE")


def _plant(kind, key, at, status="OPEN", channel="", answered="", answer=""):
    _N[0] += 1
    row = {"id": f"PK{_N[0]:04d}", "created": core.iso(at), "tier": "now", "kind": kind, "episode_id": "", "text": f"planted {kind} {_N[0]}", "buttons": "[]",
           "default_action": "", "expires_at": "", "status": status, "answered_at": answered, "answer": answer, "channel": channel, "delivered_at": "",
           "dedupe_key": key, "urgent": "TRUE", "count": 1, "last_at": core.iso(at), "last_text": ""}
    core.store().append("Owner_Actions", [row]); return row["id"]


def _row(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
def _open(key_start): return [r for r in core.store().rows("Owner_Actions") if r["status"] == "OPEN" and str(r["dedupe_key"]).startswith(key_start)]
def _all(key_start): return [r for r in core.store().rows("Owner_Actions") if str(r["dedupe_key"]).startswith(key_start)]


def _clock(monkeypatch, box):
    for m in (NT, EP, MG): monkeypatch.setattr(m, "now_utc", lambda: box[0])
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)


def _go(monkeypatch, box, ok, k, fix=False):
    """Run the real starter `episode.produce` with the health check answering `ok`; it stops at the first paid step (nothing is made)."""
    box[0] = T0 + dt.timedelta(minutes=k)
    monkeypatch.setattr(EP.PF, "check", lambda *a, **kw: (ok, "" if ok else "a key is missing"))
    def _stop(): raise RuntimeError("PK test: stop at the first paid step")
    monkeypatch.setattr(EP, "fal_allowed", _stop)
    try: return EP.produce(f"2026-12-{10 + k:02d}T15:00:00Z", fix=fix)
    except Exception: return None


# ------------------------------------------------------------------ PK1
def test_pk1_watchdog_alive_closes_the_alarm(setting):
    _on(setting); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    a = _plant("org_watchdog", "org_watchdog|2026-12-01", T0 - D); other = _plant("kids_flag", "kids_flag|x", T0 - D)
    assert RUN.daily_check(now=T0)["told"] is False and _row(a)["status"] == "OPEN"             # the watchdog never ran: nothing to say, nothing closed
    setting("ORG_WATCHDOG_AT", core.iso(T0 - 2 * H)); assert RUN.daily_check(now=T0)["told"] is False
    r = _row(a); assert r["status"] == "ANSWERED" and r["channel"] == "self" and r["answer"].startswith("closed by itself") and r["answered_at"] == core.iso(T0)
    assert _row(other)["status"] == "OPEN"                                                       # nothing else closes
    b = _plant("org_watchdog", "org_watchdog|2026-12-02", T0); setting("ORG_ON", "FALSE"); RUN.daily_check(now=T0); assert _row(b)["status"] == "OPEN"


def test_pk1_preflight_alarm_closes_only_after_an_episode_started(monkeypatch, setting):
    _on(setting); box = [T0]; _clock(monkeypatch, box)
    _go(monkeypatch, box, False, 0); (a,) = _open("pipeline_stop|preflight|"); assert a["status"] == "OPEN" and S_day() == T0.strftime("%Y-%m-%d")
    core.store().append("Episodes", [{"episode_id": "EP" + (T0 + dt.timedelta(minutes=1)).strftime("%Y%m%d%H%M"), "status": "FAILED", "notes": "planted", "updated": core.iso(T0)}])
    r = _go(monkeypatch, box, True, 1); assert r and r.get("skipped") == "same_minute" and _row(a["id"])["status"] == "OPEN"      # a green check alone closes nothing
    _go(monkeypatch, box, True, 2, fix=True); assert _row(a["id"])["status"] == "OPEN"          # F4: a fix run never ran the check
    setting("PREFLIGHT_ON", "FALSE"); _go(monkeypatch, box, True, 3); assert _row(a["id"])["status"] == "OPEN"      # F4: no check ran
    setting("PREFLIGHT_ON", "TRUE"); _go(monkeypatch, box, True, 4); r = _row(a["id"])
    assert r["status"] == "ANSWERED" and r["channel"] == "self" and "health check is green" in r["answer"] and core.S("PREFLIGHT_MAIL_DAY") == ""


@pytest.mark.parametrize("status", ["UPLOADED", "SCHEDULED", "LIVE", "LIVE1"])
def test_pk1_fails_alarm_closes_after_a_good_episode(monkeypatch, setting, status):
    _on(setting); box = [T0]; _clock(monkeypatch, box); _three_failed()
    MG.failure_watch(); (a,) = _open("pipeline_stop|fails"); assert a["status"] == "OPEN"
    core.store().append("Episodes", [{"episode_id": "EPGOOD", "status": "VOICING", "updated": core.iso(T0 + H)}])
    MG.failure_watch(); assert _row(a["id"])["status"] == "OPEN"                                 # F5: an episode still in progress is no proof
    core.store().update("Episodes", "episode_id", "EPGOOD", {"status": status}); MG.failure_watch()
    r = _row(a["id"]); assert r["status"] == "ANSWERED" and r["channel"] == "self" and "episode was made" in r["answer"] and core.S("FAIL_MAIL_AT") == ""


def _three_failed():
    core.store().append("Episodes", [{"episode_id": f"EPF{i}", "status": "FAILED", "notes": f"planted {i}", "updated": core.iso(T0 - D)} for i in range(3)])


def S_day(): return core.S("PREFLIGHT_MAIL_DAY")


def test_pk1_an_alarm_fired_after_the_good_episode_stays(monkeypatch, setting):
    _on(setting); box = [T0]; _clock(monkeypatch, box); _three_failed()
    core.store().append("Episodes", [{"episode_id": "EPGOOD", "status": "UPLOADED", "updated": core.iso(T0 + H)}])
    late = _plant("pipeline_stop", "pipeline_stop|fails", T0 + 2 * H); early = _plant("pipeline_stop", "pipeline_stop|fails2", T0)
    MG.failure_watch(); assert _row(late)["status"] == "OPEN" and _row(early)["status"] == "ANSWERED"      # fired after the proof of recovery: it stays


_OTHER = [k for k in NT.ALARM_KINDS if k not in ("org_watchdog", "pipeline_stop")]      # the card lists exactly these two; a kind added to SELF_CLOSE later must be ruled here


@pytest.mark.parametrize("kind", _OTHER + ["pipeline_stop|other"])
def test_pk1_never_closes_any_other_alarm(monkeypatch, setting, kind):
    _on(setting); k = kind.split("|")[0]; prefix = kind if "|" in kind else kind + "|"
    a = _plant(k, kind if "|" in kind else kind + "|x", T0 - D)
    assert NT.cleared(prefix, "x", now=T0) == 0 and _row(a)["status"] == "OPEN"
    if "|" not in kind:
        monkeypatch.setattr(NT, "SELF_CLOSE_KEYS", tuple(NT.SELF_CLOSE_KEYS) + (prefix,))      # even if a key were listed, the kind list alone refuses
        assert NT.cleared(prefix, "x", now=T0) == 0 and _row(a)["status"] == "OPEN"


def test_pk1_shown_closed_by_itself_on_both_screens_and_in_the_digest_for_48_hours(monkeypatch, setting):
    _on(setting); box = []; monkeypatch.setattr(PUB, "email", lambda s, h, kind="essential": box.append(h) or True)
    a = _plant("org_watchdog", "org_watchdog|2026-12-02", T0 - D); assert NT.cleared("org_watchdog|", "the watchdog ran again", now=T0) == 1
    r = _row(a); assert NT.closed_label(r) == "closed by itself: the watchdog ran again"
    ids = lambda t: [x["id"] for x in NT.group_rows("decided", t)]
    assert a in ids(T0 + H) and a in ids(T0 + 47 * H) and a not in ids(T0 + 49 * H)
    assert "(closed by itself: the watchdog ran again)" in WA.group_text("decided", now=T0 + H)
    d = [x for x in DASH._decided_two(T0 + H) if x["id"] == a]; assert d and d[0]["default_label"] == "closed by itself: the watchdog ran again" and d[0]["verbs"] == {}
    assert not [x for x in DASH._decided_two(T0 + 49 * H) if x["id"] == a]
    assert NT.digest(now=T0 + 3 * H, force=True) and "Closed by itself: " in box[-1] and "the watchdog ran again" in box[-1]


def test_pk1_the_digest_shows_every_self_close_since_the_last_digest(monkeypatch, setting):
    _on(setting); box = []; monkeypatch.setattr(PUB, "email", lambda s, h, kind="essential": box.append(h) or True)
    old = _plant("org_watchdog", "org_watchdog|a", T0 - 5 * D, status="ANSWERED", channel="self", answered=core.iso(T0 - 5 * D), answer="closed by itself: OLDONE")
    wed = _plant("org_watchdog", "org_watchdog|b", T0 - D); assert NT.cleared("org_watchdog|b", "x", now=T0) == 0      # a key that is not a listed prefix: refused
    assert NT.cleared("org_watchdog|", "WEDNESDAY", now=T0) == 1
    setting("DIGEST_SENT_AT", (T0 - 3 * D).astimezone(NT.IST).isoformat())                       # the previous digest, written as the digest writes it (IST isoformat)
    assert NT.digest(now=T0 + 3 * D, force=True) and "WEDNESDAY" in box[-1] and "OLDONE" not in box[-1]      # closed Wednesday, digest Saturday
    assert NT.digest(now=T0 + 4 * D, force=True) and "WEDNESDAY" not in box[-1]                  # shown once: the next digest is after it
    assert [x["id"] for x in NT.self_closed(T0 + D)] == [old, wed]


def test_pk1_switch_off_changes_nothing(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "FALSE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE"); box = []
    monkeypatch.setattr(PUB, "email", lambda s, h, kind="essential": box.append(h) or True)
    a = _plant("org_watchdog", "org_watchdog|2026-12-02", T0 - D); setting("ORG_WATCHDOG_AT", core.iso(T0 - H))
    assert NT.cleared("org_watchdog|", "x", now=T0) == 0 and RUN.daily_check(now=T0)["told"] is False and _row(a)["status"] == "OPEN"
    _plant("org_watchdog", "org_watchdog|z", T0, status="ANSWERED", channel="self", answered=core.iso(T0), answer="closed by itself: x")
    assert NT.digest(now=T0 + H, force=True) and "Closed by itself" not in box[-1]


def test_pk1_a_refire_after_a_self_close_is_a_new_alarm(monkeypatch, setting):
    _on(setting); box = [T0]; _clock(monkeypatch, box)
    _go(monkeypatch, box, False, 0); (a,) = _open("pipeline_stop|preflight|")                    # the real detector: today's health-check alarm
    _go(monkeypatch, box, True, 1); assert _row(a["id"])["status"] == "ANSWERED" and not _open("pipeline_stop|preflight|")      # an episode started: it closed itself
    _go(monkeypatch, box, False, 2); (b,) = _open("pipeline_stop|preflight|")                     # the same day, a new failure: a NEW alarm, told at once
    assert b["id"] != a["id"] and str(b["count"]) == "1" and len(_all("pipeline_stop|preflight|")) == 2
    _three_failed(); box[0] = T0 + 3 * H; MG.failure_watch(); (c,) = _open("pipeline_stop|fails")      # the real detector: three failed tries
    core.store().append("Episodes", [{"episode_id": "EPGOOD", "status": "UPLOADED", "updated": core.iso(T0 + 4 * H)}]); box[0] = T0 + 5 * H; MG.failure_watch()
    assert _row(c["id"])["status"] == "ANSWERED" and not _open("pipeline_stop|fails")
    core.store().append("Episodes", [{"episode_id": f"EPG{i}", "status": "FAILED", "notes": "again", "updated": core.iso(T0 + 6 * H)} for i in range(3)])
    box[0] = T0 + 7 * H; MG.failure_watch(); (e,) = _open("pipeline_stop|fails")                  # inside the 3 days: told again at once
    assert e["id"] != c["id"] and len(_all("pipeline_stop|fails")) == 2


# ------------------------------------------------------------------ PK2
def _put(hour, n, v24, start=dt.date(2026, 3, 7), mm=0, kind="long", jitter=True):
    out = []
    for i in range(n):
        day = start + dt.timedelta(days=7 * i); _N[0] += 1
        slot = dt.datetime(day.year, day.month, day.day, hour, mm, tzinfo=MG.ET) + dt.timedelta(minutes=MG._jitter(day) if jitter else 0)
        out.append({"yt_id": f"Y{_N[0]:05d}", "video_key": f"V{_N[0]:05d}", "kind": kind, "published": core.iso(slot.astimezone(UTC)), "v24": str(10 * (v24(i) if callable(v24) else v24)), "v48": "", "updated": ""})      # TINY NUMBERS (23 Dec 2026): ten times each figure - an hour is learned from films with 300 views and more
    core.store().append("Monitor48", out)


def _hours(slots, mm=0): return {(t.astimezone(MG.ET) - dt.timedelta(minutes=MG._jitter(t.astimezone(MG.ET).date()) + mm) + dt.timedelta(minutes=30)).hour for t in slots}


def _win():                 # 20 long videos: the 11:00 hour (6 videos) gets 150 against the 10:00 hour's 100
    _put(10, 14, 100); _put(11, 6, 150)


def test_pk2_under_20_videos_keeps_ten():
    base = MG.next_slots(8, FIXED); _put(10, 14, 100); _put(11, 5, 900)                          # 19 rows
    assert len(MG._hour_rows(0)) == 19 and GR.best_hour(MG._hour_rows(0), 10) == 10 and MG.next_slots(8, FIXED) == base and _hours(base) == {10}


def test_pk2_moves_one_hour_only(setting):
    _put(10, 12, 100); _put(11, 5, 130); _put(12, 6, 1000)                                        # 12:00 is far better, but two hours away
    assert GR.best_hour(MG._hour_rows(0), 10) == 11 and MG._learn_hour(T0) == 11 and core.S("PUBLISH_HOUR_LEARNED") == "11"
    assert _hours(MG.next_slots(8, FIXED)) <= {11, 10, 12} and MG._learned_hour() == 11


def test_pk2_moves_once_a_week(setting):
    _win(); setting("PUBLISH_HOUR_MOVED_AT", core.iso(T0 - 6 * D))
    assert MG._learn_hour(T0) == 10 and core.S("PUBLISH_HOUR_LEARNED") == ""                    # 6 days: no write
    setting("PUBLISH_HOUR_MOVED_AT", core.iso(T0 - 7 * D))
    assert MG._learn_hour(T0) == 11 and core.S("PUBLISH_HOUR_LEARNED") == "11" and core.S("PUBLISH_HOUR_MOVED_AT") == core.iso(T0)      # 7: write
    assert MG._learn_hour(T0 + D) == 11 and core.S("PUBLISH_HOUR_MOVED_AT") == core.iso(T0)


def test_pk2_stays_inside_the_window(setting):
    setting("PUBLISH_HOUR_ET", "21:00"); _put(21, 14, 100); _put(22, 6, 500)
    assert GR.best_hour(MG._hour_rows(0), 21) == 21                                              # 22:00 is outside 07:00-21:00 whatever it earns
    days = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(60)]
    top, low = [{"hour": 21, "at": T0, "v24": 1.0}] * 20, [{"hour": 7, "at": T0, "v24": 1.0}] * 20      # the trial too: never 22 from 21, never 6 from 7
    assert {GR.trial_hour(d, top, 21) for d in days} <= {20, 21} and {GR.trial_hour(d, low, 7) for d in days} <= {7, 8}
    assert GR.best_hour([{"hour": 6, "at": T0 - D, "v24": 1000.0}] * 6 + [{"hour": 7, "at": T0 - D, "v24": 10.0}] * 14, 7) == 7
    assert _hours(MG.next_slots(8, FIXED)) <= {20, 21}


def test_pk2_bad_cell_falls_back_to_his_setting(setting):
    base = MG.next_slots(8, FIXED)
    for bad in ("x", "25", "", "6", "22"):
        setting("PUBLISH_HOUR_LEARNED", bad); assert MG._learned_hour() is None and MG.next_slots(8, FIXED) == base
    setting("PUBLISH_HOUR_LEARNED", "11"); assert MG._learned_hour() == 11 and _hours(MG.next_slots(8, FIXED)) == {11}


def test_pk2_only_long_videos_count(setting):
    _put(10, 14, 100, kind="short"); _put(11, 6, 900, kind="short")
    assert MG._hour_rows(0) == [] and MG._learn_hour(T0) == 10 and core.S("PUBLISH_HOUR_MOVED_AT") == ""
    _put(10, 20, 100); assert len(MG._hour_rows(0)) == 20 and GR.best_hour(MG._hour_rows(0), 10) == 10 and MG._learn_hour(T0) == 10


def test_pk2_trial_is_one_in_three_seeded_and_one_hour():
    _put(10, 20, 100); rows = MG._hour_rows(0); days = [dt.date(2026, 4, 1) + dt.timedelta(days=i) for i in range(60)]
    t1 = [d for d in days if GR.trial_hour(d, rows, 10) != 10]; t2 = [d for d in days if GR.trial_hour(d, rows, 10) != 10]
    assert 15 <= len(t1) <= 25 and t1 == t2 and all(abs(GR.trial_hour(d, rows, 10) - 10) == 1 for d in t1)
    assert all(GR.trial_hour(d, rows[:19], 10) == 10 for d in days)                               # under 20 videos: never a trial


def test_pk2_his_cell_is_never_written(setting):
    setting("PUBLISH_HOUR_ET", "10:30"); _put(10, 14, 100, mm=30); _put(11, 6, 150, mm=30)
    assert MG._learn_hour(T0) == 11 and core.S("PUBLISH_HOUR_ET") == "10:30" and core.S("PUBLISH_HOUR_LEARNED") == "11"      # his minutes are kept
    assert {t.astimezone(MG.ET).minute // 5 for t in MG.next_slots(8, FIXED)} and _hours(MG.next_slots(8, FIXED), 30) == {11}


def test_pk2_jitter_never_moves_the_hour(setting):
    _put(10, 20, 100)                                                                            # published at 10:00 +/- that day's jitter (up to 90 minutes)
    assert [r["hour"] for r in MG._hour_rows(0)] == [10] * 20 and GR.best_hour(MG._hour_rows(0), 10) == 10
    assert len({MG._jitter(dt.date(2026, 3, 7) + dt.timedelta(days=7 * i)) for i in range(20)}) > 3      # the jitter really varies


def test_pk2_only_the_shared_period_is_compared(setting):
    _put(10, 8, 50, start=dt.date(2026, 1, 3)); _put(10, 7, 200, start=dt.date(2026, 6, 6)); _put(11, 6, 200, start=dt.date(2026, 6, 6))
    assert len(MG._hour_rows(0)) == 21 and GR.best_hour(MG._hour_rows(0), 10) == 10             # equal medians over the shared period: no move


# ------------------------------------------------------------------ CR-PKMS (scratch): reader TG 1-4, 6, 7, 12 and SF 1, 5
def test_cr_tg1_gain_under_ten_percent_keeps_the_hour():
    rows = [{"hour": 10, "at": T0, "v24": 100.0}] * 15
    assert GR.best_hour(rows + [{"hour": 11, "at": T0, "v24": 105.0}] * 5, 10) == 10 and GR.best_hour(rows + [{"hour": 11, "at": T0, "v24": 120.0}] * 5, 10) == 11


def test_cr_tg2_neighbour_or_shared_period_under_five_videos_is_not_compared():
    assert GR.best_hour([{"hour": 10, "at": T0, "v24": 100.0}] * 19 + [{"hour": 11, "at": T0, "v24": 900.0}], 10) == 10
    assert GR.best_hour([{"hour": 10, "at": T0 - 100 * D, "v24": 100.0}] * 16 + [{"hour": 10, "at": T0, "v24": 100.0}] * 4 + [{"hour": 11, "at": T0, "v24": 900.0}] * 5, 10) == 10


def test_cr_tg3_the_trial_stops_for_a_neighbour_with_five_videos():
    days = [dt.date(2026, 4, 1) + dt.timedelta(days=i) for i in range(60)]; rows = [{"hour": 10, "at": T0, "v24": 1.0}] * 15 + [{"hour": 11, "at": T0, "v24": 1.0}] * 5
    assert {GR.trial_hour(d, rows, 10) for d in days} == {9, 10} and {GR.trial_hour(d, rows + [{"hour": 9, "at": T0, "v24": 1.0}] * 5, 10) for d in days} == {10}


def test_cr_tg4_next_slots_takes_the_trial_hour():
    _put(10, 20, 100); rows = MG._hour_rows(0); slots = [MG.next_slots(1, FIXED + 7 * w * D)[0] for w in range(20)]
    want = [GR.trial_hour(t.astimezone(MG.ET).date(), rows, 10) for t in slots]
    assert [_hours([t]).pop() for t in slots] == want and set(want) != {10}


def test_cr_tg6_exactly_ten_percent_moves_the_hour():
    assert GR.best_hour([{"hour": 10, "at": T0, "v24": 100.0}] * 15 + [{"hour": 11, "at": T0, "v24": 110.0}] * 5, 10) == 11


def test_cr_tg7_his_minutes_are_kept(setting):
    setting("PUBLISH_HOUR_ET", "10:30"); _put(10, 14, 100, mm=30); _put(11, 6, 150, mm=30)
    assert MG._learn_hour(T0) == 11
    assert all(26 <= (t.astimezone(MG.ET) - dt.timedelta(minutes=MG._jitter(t.astimezone(MG.ET).date()))).minute <= 30 for t in MG.next_slots(8, FIXED))


def test_cr_tg12_nothing_closed_keeps_the_mail_stamps(monkeypatch, setting):
    _on(setting); box = [T0]; _clock(monkeypatch, box); day = T0.strftime("%Y-%m-%d"); setting("PREFLIGHT_MAIL_DAY", day); _go(monkeypatch, box, True, 4)
    assert core.S("PREFLIGHT_MAIL_DAY") == day
    core.store().append("Episodes", [{"episode_id": "EPGOOD", "status": "UPLOADED", "updated": core.iso(T0)}]); setting("FAIL_MAIL_AT", core.iso(T0 - D)); MG.failure_watch()
    assert core.S("FAIL_MAIL_AT") == core.iso(T0 - D)


def test_cr_sf1_a_failing_weekly_step_never_drops_the_card_or_the_hour(monkeypatch, setting):
    from whatifs import orchestra as OR, steward as STWD
    sun = dt.datetime(2026, 12, 6, 12, 0, tzinfo=UTC); monkeypatch.setattr(MG, "now_utc", lambda: sun)
    monkeypatch.setattr(OR, "heavy_allowed", lambda *a, **k: True)
    def boom(*a, **k): raise RuntimeError("CR test: an earlier weekly step failed")
    monkeypatch.setattr(STWD, "watch", boom); calls = []
    monkeypatch.setattr(STWD, "scout_card", lambda now=None: calls.append("card"))
    monkeypatch.setattr(MG, "_learn_hour", lambda now=None: calls.append("hour"))
    try: MG.learn()
    except Exception: pass
    assert calls == ["card", "hour"], calls


def test_cr_sf5_an_unreadable_digest_stamp_is_logged(monkeypatch, setting):
    _on(setting); box = [T0]; _clock(monkeypatch, box); setting("DIGEST_SENT_AT", "last tuesday")
    n = len(core._logbuf); NT.digest(T0, force=True)
    assert any("DIGEST_SENT_AT not read" in x["message"] for x in core._logbuf[n:]), core._logbuf[n:]
