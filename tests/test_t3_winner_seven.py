"""Desk P2, 22 Dec 2026, mend 1 (his item 640: a winner is followed by one Short a day for 7 days). Two faults on main: the month's count of 5
stopped a winner after 1 + 5 Shorts, and a push order the money door refused was due again on every tick - run() stopped there with "budget", so the
planned Shorts waited behind it until the winner was 7 days old. Fake mode; money and clock planted."""
import datetime as dt
import pytest
from whatifs import core, governor as G, ladder as LAD, makeup as MU, push as PU, shorts2 as SH


def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
FOUND = T("2027-01-08 12:00")


@pytest.fixture
def box(monkeypatch, setting):
    b = {"now": FOUND, "pays": 99, "asked": []}
    for m in (G, PU, MU): monkeypatch.setattr(m, "now_utc", lambda: b["now"])
    setting("PUSH_ON", "TRUE")
    def door(est, kind="growth"):
        b["asked"].append((est, kind)); n = sum(1 for r in SH._rows() if str(r["id"]).startswith("PSH"))
        return (True, "paid") if n < b["pays"] else (False, "the month's money (planted)")
    monkeypatch.setattr(G, "extras_allowed", door)
    return b


def winner(key="SHW", found=FOUND, premise="a winner"):
    st = core.store()
    st.append("Specials", [{"ts": iso(found - dt.timedelta(hours=9)), "id": key, "kind": "short", "format": "S2", "premise": premise, "title": f"What If {premise}?", "status": "POSTED"}])
    st.append(LAD.QUEUE, [{"ts": iso(found), "video_key": key, "status": "DONE", "plan": "1 follow-up Short", "done": f"BRK{key}"}])
    st.append("Specials", [{"ts": iso(found), "id": f"BRK{key}", "kind": "short", "format": "S2", "premise": premise, "status": "POSTED"}])


def walk(box, days, step_h):
    """The clock's ticks, `step_h` hours apart: each due order is made. Returns the hours after the find at which one was made."""
    out = []; h = 0.0
    while h < days * 24:
        box["now"] = FOUND + dt.timedelta(hours=h); q = PU.order_due(box["now"])
        if q:
            out.append(h); core.store().append("Specials", [{"ts": iso(box["now"]), "id": f"PSH{h:05.1f}", "kind": "short", "format": q["format"], "premise": "a winner", "status": "POSTED"}])
        h += step_h
    return out


@pytest.mark.parametrize("step_h", [0.5, 6.5])
def test_one_winner_gets_its_seven_daily_shorts(box, step_h):
    winner(); made = walk(box, 9, step_h)
    assert len(made) == 6, made                                                      # with the follow-up of the first day: seven in seven days
    assert all(b - a >= 24 for a, b in zip([0.0] + made, made)), made               # never two within a day


def test_a_second_winner_shares_the_months_count(box):
    winner(); walk(box, 7, 0.5)
    winner("SHX", T("2027-01-20 12:00"), "another"); n = 0
    for d in range(1, 7):
        box["now"] = T("2027-01-20 12:30") + dt.timedelta(days=d)
        if PU.order_due(box["now"]): n += 1; core.store().append("Specials", [{"ts": iso(box["now"]), "id": f"PSHX{d}", "kind": "short", "format": "S2", "premise": "another", "status": "POSTED"}])
    assert n == 1                                                                    # its own first follow-up and the one the count of 7 has left


def told(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("push|winner_fit|")]


def test_the_count_that_fits_is_made_and_said_once(box):
    winner(); box["pays"] = 2; made = walk(box, 7, 6.5)
    assert len(made) == 2 and all(k == "push" for _, k in box["asked"])
    rows = told(); assert len(rows) == 1, rows
    assert "3 of its 7 daily follow-up Shorts" in rows[0]["text"] and "a winner" in rows[0]["text"] and rows[0]["buttons"] == "[]"


def test_an_order_the_money_refuses_never_stands_before_the_planned_shorts(box, monkeypatch):
    winner(); box["pays"] = 0; box["now"] = FOUND + dt.timedelta(hours=25)
    assert PU.order_due(box["now"]) is None
    for cad in (True, False):
        monkeypatch.setattr(SH, "cadence", lambda now, skip_wait=False: (cad, ""))
        assert SH.due(box["now"]) is cad                                            # the cadence alone decides


# ------------------------------------------------------------------ the desk's follow-up rule (BEAT_SHEET_22DEC row 12): the same format, a NEW SUBJECT each time, the first within 24 hours of the hit
@pytest.mark.parametrize("title", ["Your bath is BOILING", ""])
def test_every_follow_up_is_told_the_same_frame_with_a_new_subject(monkeypatch, title):
    prem = "What if your bath boiled?"; won = title or prem; st = core.store()
    st.append("Specials", [{"ts": iso(FOUND), "id": "SHW", "kind": "short", "format": "D", "premise": prem, "title": title, "script": "Your bath is boiling.", "status": "POSTED"},
                           {"ts": iso(FOUND), "id": "BRK1", "kind": "short", "format": "D", "premise": prem, "title": "Your pillow is BOILING", "status": "POSTED"}])
    from whatifs import models; seen = []
    def stop(calls, *a, **k): seen.extend(c["prompt"] for c in calls); raise RuntimeError("the brief is read, no writer is called")
    monkeypatch.setattr(models, "ask_many", stop)
    for q in ({"video_key": "SHW"}, {"video_key": "SHW", "push": True, "format": "D"}):           # the first follow-up and a daily one
        seen.clear(); topic = SH.pick_topic(q, FOUND)
        with pytest.raises(RuntimeError): SH.write(topic, "D", "shock", "PSHX", [])
        assert f"titled '{won}'. Keep its TITLE FRAME" in seen[0] and "with a NEW SUBJECT" in seen[0] and "Your pillow is BOILING" in seen[0]
        assert "the same premise from a new side" not in seen[0]


def test_the_first_follow_up_keeps_the_winners_format(monkeypatch, setting):
    from whatifs import formats as FMT, publicdoor as DOOR
    for k, v in (("S1", "50"), ("S2", "50"), ("S3", "0"), ("A", "0"), ("B", "0"), ("C", "0"), ("D", "0")): setting("SHORT_SHARE_" + k, v)
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "due", lambda *a, **k: True); monkeypatch.setattr(FMT, "short_pick", lambda *a, **k: "S1")
    got = []
    def door(fmt, *a, **k): got.append(fmt); raise RuntimeError("the format is read, nothing is made")
    monkeypatch.setattr(SH, "hook_for", door)
    for won, want in (("S2", "S2"), ("S3", "S1")):                                              # a format that is switched off since is not brought back
        core.store().replace("Specials", [{"ts": iso(FOUND), "id": "SHW", "kind": "short", "format": won, "premise": "a winner", "title": "T", "status": "POSTED"}])
        monkeypatch.setattr(SH, "order_due", lambda now=None: {"video_key": "SHW", "plan": ""})
        with pytest.raises(RuntimeError): SH.run(publish=False, now=FOUND)
        assert got.pop() == want


def test_the_first_is_due_within_24_hours_whatever_the_cell_says_and_is_tried_as_long_as_before(setting):
    setting("FOLLOWUP_WITHIN_H", "48"); core.store().append("Specials", [{"ts": iso(FOUND), "id": "SHW", "kind": "short", "format": "S2", "premise": "a winner", "title": "T", "status": "POSTED"}])
    q = LAD.order_followup("SHW", "yt", 9000, 1000, 24, FOUND)
    assert q["due"] == iso(FOUND + dt.timedelta(hours=24)) and SH.order_due(FOUND)["video_key"] == "SHW"      # and it can be made at once
    assert LAD.watch(FOUND + dt.timedelta(hours=25)) == ["SHW"]                       # late after a day
    assert LAD.watch(FOUND + dt.timedelta(hours=95)) == [] and LAD.watch(FOUND + dt.timedelta(hours=97)) == ["SHW"]      # given up only when it was before: twice the cell


def test_a_full_week_never_makes_the_first_one_wait(box, setting):
    core.store().append("Specials", [{"ts": iso(FOUND - dt.timedelta(hours=12 * (i + 1))), "id": f"SH{i}", "kind": "short", "format": "S2", "premise": f"p{i}", "title": f"T{i}", "status": "POSTED", "made": iso(FOUND)} for i in range(10)])
    LAD.order_followup("SH1", "yt", 9000, 1000, 24, FOUND)
    assert SH.order_due(FOUND) is None and PU.order_due(FOUND)["video_key"] == "SH1"       # ten Shorts in seven days hold the ladder's own order; the push's goes at once


def test_what_he_reads_is_true_and_his_stop_ends_the_daily_ones_too(box):
    core.store().append("Specials", [{"ts": iso(FOUND), "id": "SHW", "kind": "short", "format": "S2", "premise": "a winner", "title": "T", "status": "POSTED"}])
    LAD.order_followup("SHW", "yt", 9000, 1000, 24, FOUND)
    text = next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "breakout")["text"]
    assert "in the same format with a new subject" in text and "within 24 hours" in text and "one a day for 7 days" in text and "on its topic" not in text
    from whatifs import breakout as BRK
    assert PU.order_due(FOUND + dt.timedelta(hours=1)); BRK._answer({}, "BREAKOUT NO SHW")
    assert PU.order_due(FOUND + dt.timedelta(hours=1)) is None and SH.order_due(FOUND + dt.timedelta(hours=1)) is None


# ------------------------------------------------------------------ one owner of a hit at a time (ONE_OWNER_OF_A_HIT, 22 Dec)
def day(d, h=1): return FOUND + dt.timedelta(days=d, hours=h)


def test_his_stop_after_the_first_follow_up_ends_every_road(box):
    winner(); assert PU.order_due(day(1))["video_key"] == "SHW"                       # the first is made, the order is DONE: a daily one is due
    from whatifs import breakout as BRK
    BRK._answer({}, "BREAKOUT NO SHW")                                                # his Stop is a row of its own now; the old DONE row stays
    assert [q["status"] for q in core.store().rows(LAD.QUEUE)] == ["DONE", "DECLINED"]
    for d in range(1, 7): assert PU.order_due(day(d)) is None and SH.order_due(day(d)) is None, d
    winner("SHX", FOUND + dt.timedelta(hours=3), "another"); assert PU.order_due(day(2))["video_key"] == "SHX"      # another hit keeps its own


def test_an_order_of_more_than_one_short_is_the_ladders_alone(box):
    winner(); core.store().update(LAD.QUEUE, "video_key", "SHW", {"plan": "5 follow-up Shorts", "left": 4, "status": "ORDERED"})
    for d in range(1, 7): assert PU.order_due(day(d)) is None, d
    assert SH.order_due(day(1))["video_key"] == "SHW"                                 # its one road is still there


def test_an_order_of_one_is_followed_as_before_the_ladder_first_then_the_push(box):
    core.store().append("Specials", [{"ts": iso(FOUND), "id": "SHW", "kind": "short", "format": "S2", "premise": "a winner", "title": "T", "status": "POSTED"}])
    LAD.order_followup("SHW", "yt", 9000, 1000, 24, FOUND); LAD.order_tried("SHW", "a try", FOUND - dt.timedelta(hours=9))
    assert SH.order_due(FOUND)["video_key"] == "SHW"                                  # the first: the ladder's
    core.store().append("Specials", [{"ts": iso(FOUND), "id": "BRK1", "kind": "short", "format": "S2", "premise": "a winner", "status": "POSTED"}]); LAD.order_done("SHW", "BRK1", FOUND)
    assert SH.order_due(day(1)) is None and PU.order_due(FOUND + dt.timedelta(hours=5)) is None and PU.order_due(day(1))["video_key"] == "SHW"      # then one a day: the push's


def test_the_stop_button_stays_as_long_as_the_daily_ones_run(box, setting):
    from whatifs import notify as NT
    core.store().append("Specials", [{"ts": iso(FOUND), "id": k, "kind": "short", "format": "S2", "premise": k, "title": k, "status": "POSTED"} for k in ("SHW", "SHV")])
    def card(k): return next(r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"breakout|yt{k}")
    def open_h(k): return round((core.parse_iso(card(k)["expires_at"]) - core.parse_iso(card(k)["created"])).total_seconds() / 3600)
    LAD.order_followup("SHW", "ytSHW", 9000, 1000, 24, FOUND)
    assert open_h("SHW") == 9 * 24 and "on any of those days" in card("SHW")["text"] and "BREAKOUT NO SHW" in card("SHW")["buttons"]
    setting("PUSH_ON", "FALSE"); LAD.order_followup("SHV", "ytSHV", 9000, 1000, 24, FOUND)
    assert open_h("SHV") == 9 * 24 and "on any of those days" in card("SHV")["text"]      # the hit join (22 Dec, BY DESIGN; was one follow-up only, 24 h): push on or off, the planned Shorts of its 7 days (2 more to catch up) tell its follow-ups


def test_a_hits_card_promises_no_short_while_the_scene_lock_is_shut(box, setting):
    """23 Dec 2026, where request 62 meets group 2: no Short of any kind is paid before he felt a scene, and the card of a hit said "being made within 24 hours. Nothing to do"."""
    core.store().append("Specials", [{"ts": iso(FOUND), "id": k, "kind": "short", "format": "S2", "premise": k, "title": k, "status": "POSTED"} for k in ("SHW", "SHV")])
    def card(k): return next(r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"breakout|yt{k}")
    setting("SCENE_FELT_OK", "FALSE"); assert LAD.order_followup("SHW", "ytSHW", 9000, 1000, 24, FOUND)["status"] == "ORDERED"
    c = card("SHW"); assert "being made" not in c["text"] and "Nothing to do" not in c["text"] and "SCENE_FELT_OK" in c["text"] and "BREAKOUT NO SHW" in c["buttons"] and c["default_action"] != "the follow-up is made", c
    setting("SCENE_FELT_OK", "TRUE"); LAD.order_followup("SHV", "ytSHV", 9000, 1000, 24, FOUND); c = card("SHV")
    assert "is being made within" in c["text"] and "Nothing to do" in c["text"] and "SCENE_FELT_OK" not in c["text"] and c["default_action"] == "the follow-up is made", c
