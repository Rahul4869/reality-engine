"""MENDS 22 Dec 2026, point 8 (RULINGS R5; recheck 17): ONE WEEKLY LINE OF QUALITY - in the weekly mail and on his page: the week's Shorts out, the best
one, its views at 48 hours beside our usual, and one thing the pipeline changed because of them (or that nothing was). No new message."""
import datetime as dt
from whatifs import core, dash as DS, digests as DG, publish as PUB

NOW = dt.datetime(2027, 1, 17, 6, 0, tzinfo=dt.timezone.utc)      # a Sunday
AT = lambda d: core.iso(NOW - dt.timedelta(days=d))


def _seed(rows):
    for i, (days, v48, title) in enumerate(rows):
        core.store().append("Specials", [{"ts": AT(days), "id": f"SHW{i}", "kind": "short", "yt_id": f"y{i}", "status": "POSTED", "title": title}])
        core.store().append("Monitor48", [{"yt_id": f"y{i}", "video_key": f"SHW{i}", "kind": "short", "published": AT(days), "v48": v48}])

WEEK = [(20, 700, "Old one"), (18, 900, "Old two"), (16, 1100, "Old three"), (14, 800, "Old four"), (12, 1000, "Old five"),
        (6, 950, "What if the wind stopped"), (4, 2140, "Sixty seconds before a tornado"), (1, "", "Too young to be read")]


def test_the_line_says_out_best_usual_and_the_one_thing_that_changed():
    _seed(WEEK); core.store().append("Breakout_Queue", [{"ts": AT(2), "video_key": "SHW6", "status": "ORDERED", "plan": "1 follow-up Short", "left": 1}])
    assert DG.week_line(NOW) == ('Shorts this week: 3 out. Best: "Sixty seconds before a tornado", 2,140 views at 48 hours (our usual: 900). '
                                 "Changed because of these views: a second Short on it is ordered.")
    core.store().update("Breakout_Queue", "video_key", "SHW6", {"status": "DONE"}); assert DG.week_line(NOW).endswith("a second Short on it was made.")


def test_nothing_changed_is_said_as_it_is_and_a_change_of_topics_is_named(setting, monkeypatch):
    _seed(WEEK); assert DG.week_line(NOW).endswith("Changed because of these views: nothing.")
    from whatifs import coldstart as CS
    monkeypatch.setattr(CS, "mode", lambda: "topic"); assert DG.week_line(NOW).endswith("the next topics come from what wins on small what-if channels.")
    for k in ("S1", "S2", "S3", "A", "B", "C", "D"): setting("SHORT_SHARE_" + k, "100" if k == "D" else "0")
    monkeypatch.setattr(CS, "mode", lambda: "pace"); assert DG.week_line(NOW).endswith("these views: nothing.")          # form D keeps its judge's pace: no change is claimed
    setting("SHORT_SHARE_D", "0"); setting("SHORT_SHARE_A", "100"); assert DG.week_line(NOW).endswith("move and speak a little faster.")


def test_no_reading_no_usual_and_no_short_are_never_dressed_up():
    assert DG.week_line(NOW) == ""                                                                    # nothing out, nothing read: no line
    _seed([(1, "", "Young")]); assert DG.week_line(NOW) == "Shorts this week: 1 out; no 48-hour views yet."
    _seed([]); core.store().append("Specials", [{"ts": AT(5), "id": "SHX", "kind": "short", "yt_id": "yx", "status": "POSTED", "title": "Alone"}, {"ts": AT(5), "id": "SHH", "kind": "short", "yt_id": "", "status": "HELD"}])
    core.store().append("Monitor48", [{"yt_id": "yx", "video_key": "SHX", "kind": "short", "published": AT(5), "v48": 40}])
    assert "2 out" in DG.week_line(NOW) and "40 views at 48 hours (too few Shorts yet for a usual)" in DG.week_line(NOW)


def test_it_is_in_the_weekly_message_and_mail_and_on_his_page_and_not_in_the_morning_one(setting, monkeypatch):
    _seed(WEEK); line = DG.week_line(NOW); assert line and line in DG.head("weekly", NOW).split("\n") and line not in DG.head("daily", NOW)
    t = DG.head("weekly", NOW); assert len(t.splitlines()) <= 8 and len(t) <= 700
    setting("TWO_SCREENS_ON", "TRUE"); mails = []; monkeypatch.setattr(PUB, "email", lambda s, b, *a, **k: mails.append(b) or True)
    DG.send("weekly", now=NOW); assert len(mails) == 1 and "Sixty seconds before a tornado" in mails[0]        # the same one mail
    monkeypatch.setattr(DS, "now_utc", lambda: NOW); assert DS._videos()["week"] == line
    page = open("mission_control/mission_control.html", encoding="utf-8").read(); assert "${esc(v.week)}" in page


def test_the_alarms_stay_first_and_a_broken_reading_never_stops_the_message(monkeypatch):
    from whatifs import notify as NT
    _seed(WEEK); real = NT.open_rows; al = [{"id": f"A{i}", "kind": "job_failed", "text": f"Alarm number {i} " + "x" * 90, "created": core.iso(NOW)} for i in range(6)]
    monkeypatch.setattr(NT, "open_rows", lambda *a, **k: al); monkeypatch.setattr(NT, "klass", lambda k: NT.ALARM if k == "job_failed" else ""); monkeypatch.setattr(NT, "stale", lambda *a, **k: False)
    t = DG.head("weekly", NOW); assert t.count("ALARM open") >= 5 and "Shorts this week" not in t and len(t) <= 700
    monkeypatch.setattr(NT, "open_rows", real); monkeypatch.setattr(DG, "store", lambda: 1 / 0); assert DG.week_line(NOW) == ""
