"""T14 (F44, F73; M12 of plan 18 Dec v3.1): the machine-time messages. The pipeline cannot read GitHub's budget: it counts with MACHINE_LIMIT_USD,
moved by his Budget +5 / -5 taps or by the dashboard's "I raised it" for GitHub with any figure (dash.funded). Before, the held, pace, base and
over mails told him to tap Budget +5 USD once for each USD 5 (a raise of 8 cannot be told so), the "nearly used" alarm did not say which limit it
rests on, and a raise he told left that alarm open and its tag set. Every count is planted as the tick leaves it; no network."""
import datetime as dt, json
from whatifs import core, machine_time as MT, notify as NT, publish as PUB, dash as DS

T20 = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone.utc)                # 12 days left
T25 = dt.datetime(2026, 12, 25, 12, 0, tzinfo=dt.timezone.utc)                # 7 days left: the clock keeps 7 x 0.25 + 0.30 = 2.05

def _plant(setting, now, used, days=None):
    """A fresh count as the tick leaves it (tests/test_pr10_machine_time.py _plant): `used` USD this month; `days` = whole days before `now`."""
    setting("MACHINE_TIME_STATE", json.dumps({"m": now.strftime("%Y-%m"), "day": now.date().isoformat(), "done": {}, "usd": {"base": used, "prod": 0.0, "test": 0.0},
                                              "days": days or {}, "live": 0.0, "avg": {"produce": [], "short": [], "checks": []},
                                              "at": core.iso(now - dt.timedelta(hours=1)), "behind": False, "err": "", "last": {}}))

def _mails(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); got = []
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": got.append((subj, html)) or True)
    return got

def _key(k): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == k]

def test_no_machine_mail_tells_him_to_tap_plus_five_for_a_raise(monkeypatch, setting):
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): this mail is one of the pipeline's own matters now and is not sent (notify.OWN_BY: machine_time); its words are kept true for the day the rule is off
    setting("MESSAGES_FEW_ON", "FALSE")      # 1 Jan 2027 (item 1882): under the law of few messages three of the five stand on the dashboard alone
    got = _mails(monkeypatch, setting)
    day = {"base": 0.3, "prod": 0.5, "test": 0.2}
    _plant(setting, T20, 5.0, {"2026-12-17": day, "2026-12-18": day, "2026-12-19": day}); assert MT.watch(T20) == ["2026-12:pace"]      # 1.00 a day: 7.00 lasts to 27 Dec
    _plant(setting, T20, 13.0); assert "2026-12:over" in MT.watch(T20)                               # more used than the 12 counted with
    setting("MACHINE_LIMIT_USD", "33"); _plant(setting, T25, 32.0); assert "2026-12:base" in MT.watch(T25)
    MT.held("produce", "USD 0.50 of machine time is left this month")
    subjects = [s for s, _ in got]
    for want in ("runs out on", "More machine time is used", "Machine time is nearly used", "Held for machine time", "is held for machine time"):
        assert [s for s in subjects if want in s], (want, subjects)
    told = [(s, h) for s, h in got if not s.startswith("Machine time: ")]                           # every mail but the percentages (which carry no pay line)
    assert len(told) == 5, subjects
    for s, h in told:
        assert "I raised it" in h and "once for each USD 5" not in h and "Tap Budget +5 USD until" not in h, (s, h)
    assert MT.BUTTONS == [("Budget +5 USD", "RAISE5"), ("Budget -5 USD", "LOWER5")]                 # the two taps stay (tests/test_pr10_machine_time.py:120)

def test_the_nearly_used_alarm_names_the_limit_it_rests_on(monkeypatch, setting):
    got = _mails(monkeypatch, setting)
    setting("MACHINE_LIMIT_USD", "33"); _plant(setting, T25, 32.0); assert "2026-12:base" in MT.watch(T25)
    base = [h for s, h in got if s == "Machine time is nearly used"]
    assert len(base) == 1 and "counts with USD 33" in base[0] and "cannot read GitHub's budget" in base[0], base
    assert "every job stops on about 29 Dec" in base[0], base                                       # 1.00 / 0.25 = 4 days from the 25th, as before

def test_a_told_raise_withdraws_the_nearly_used_alarm(monkeypatch, setting):
    _mails(monkeypatch, setting); monkeypatch.setattr(DS, "now_utc", lambda: T25)
    setting("MACHINE_LIMIT_USD", "33")
    _plant(setting, T25, 32.0); assert "2026-12:base" in MT.watch(T25)                              # 1.00 left of 33: the alarm
    _plant(setting, T25, 34.0); assert MT.watch(T25) == ["2026-12:over"]                            # then more used than the 33 counted with
    assert _key("pipeline_stop|machine_base|2026-12")[0]["status"] == "OPEN" and _key("machine_time|2026-12|over")[0]["status"] == "OPEN"
    assert DS.funded("github", "8")[0] and core.S("MACHINE_LIMIT_USD", float) == 41.0             # he raised GitHub's budget by 8 and told it
    sent = str(core.S("MACHINE_WARN_SENT")).split(",")
    assert "2026-12:base" not in sent and "2026-12:over" not in sent and "2026-12:50" in sent, sent  # this month's two tags dropped; the percentages stay
    for k in ("pipeline_stop|machine_base|2026-12", "machine_time|2026-12|over"):
        r = _key(k); assert len(r) == 1 and r[0]["status"] == "ANSWERED" and "41" in r[0]["answer"], r
    assert MT.watch(T25) == []                                                                      # 7.00 left of 41, the clock needs 2.05: nothing is true to tell
