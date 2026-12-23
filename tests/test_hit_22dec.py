"""The hit path (the desk's ruling C5 of 22 Dec 2026, live on the day of the first public Short): 20,000 public views order the follow-up by themselves,
the follow-up's subject is a judged premise of the bench, one hit has one owner, and no share of a Short form can stop all Shorts."""
import datetime as dt, json
import pytest, time_machine
from tests.test_v12_ladder import NOW, _monitored, _quiet, _short
from whatifs import core, breakout as BRK, ladder as LAD, notify as NT, publish as PUB, push as PU, shorts2 as SH

@pytest.fixture(autouse=True)
def _their_own_day():
    """THE CALENDAR (22 Dec 2026): every test here asks for NOW, a day in December - but the push's own money is read for the month of the clock on the
    wall (governor.extras_allowed -> push.winner_part) and PUSH_MONEY holds December and January only: from 1 February 2027 four of these were red."""
    with time_machine.travel(NOW): yield

def H(h): return NOW + dt.timedelta(hours=h)
def queue(): return core.store().rows("Breakout_Queue")

@pytest.fixture
def ours(monkeypatch, setting):
    """The shipped winner's bars and our own channel's numbers: 44% engaged, 60% watched (the ruling's 61 of 140) - under both bars."""
    _quiet(monkeypatch)
    for k in ("WINNER_FLOOR_VIEWS", "WINNER_ENGAGED_MIN", "WINNER_APV_MIN"): setting(k, core.DEFAULTS[k][0])
    asked = []
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: asked.append(vid) or (0.44, 60.0)); monkeypatch.setattr(PUB, "yt_engaged", lambda vid, s: 100)
    return asked

# ------------------------------------------------------------------ 1. a hit counts by public views alone
def test_20000_views_at_hour_9_are_ordered_at_44_percent_engaged_and_19999_are_not(monkeypatch, ours):
    _short("SHH", "p hit", 0, now=H(-9)); _short("SHN", "p near", 0, now=H(-9))
    _monitored(monkeypatch, {"yt_SHH": 20000, "yt_SHN": 19999}); BRK.monitor(NOW)
    assert [(q["video_key"], q["status"], int(q["left"])) for q in queue()] == [("SHH", "ORDERED", 1)] and SH.order_due(NOW)["video_key"] == "SHH"
    assert ours == []                                                                              # YouTube Analytics is not waited for, nor asked
    card = [a for a in core.store().rows("Owner_Actions") if a.get("kind") == "breakout"]; assert len(card) == 1 and "20000 views" in card[0]["text"] and "after 9 hours" in card[0]["text"]
    from whatifs.org import memos as MEM
    pm = [m for m in MEM.rows(core.store()) if m["type"] == "performance_memo"]; assert [m["evidence"][0]["source"] for m in pm] == ["Snapshots:yt_SHH"]      # hour 9 stands on tab Snapshots; Monitor48 holds the two marks only
    assert [(x["yt_id"], int(x["views"])) for x in core.store().rows("Snapshots")] == [("yt_SHH", 20000), ("yt_SHN", 19999)]
    BRK.monitor(H(1)); assert len(queue()) == 1 and LAD.row("SHH")["note"].count("winner at") == 1      # one order, one note, however often it is read

def test_the_marks_never_say_not_followed_of_a_hit_and_the_old_bars_stay_under_it(monkeypatch, ours):
    _short("SHH", "p hit", 0, now=H(-9)); _short("SHN", "p near", 0, now=H(-9))
    _monitored(monkeypatch, {"yt_SHH": 20000, "yt_SHN": 19999}); BRK.monitor(NOW); BRK.monitor(H(16))      # hour 25: the 24-hour mark
    assert "not followed" not in LAD.row("SHH")["note"] and "yt_SHH" not in ours
    assert "not followed: only 44%" in LAD.row("SHN")["note"] and [q["video_key"] for q in queue()] == ["SHH"]

def test_with_a_history_a_hit_is_three_times_our_usual_48_hours_too(monkeypatch, ours):
    for i, v in enumerate((9000, 10000, 11000)): _short(f"SHO{i}", f"po{i}", 9, now=NOW, v48=v)      # the usual: 10,000 at 48 hours
    core.store().append("Monitor48", [{"yt_id": "reelx", "video_key": "E9#r1", "kind": "short", "v48": 10}])      # another product: never in the median
    _short("SHH", "p hit", 0, now=H(-9)); _short("SHN", "p near", 0, now=H(-9))
    _monitored(monkeypatch, {"yt_SHH": 30000, "yt_SHN": 29999}); BRK.monitor(NOW)
    assert [q["video_key"] for q in queue()] == ["SHH"]

def test_his_stop_on_that_short_wins_before_and_after_the_order(monkeypatch, ours):
    _short("SHH", "p hit", 0, now=H(-9)); _short("SHS", "p stopped", 0, now=H(-9)); BRK._answer({}, "BREAKOUT NO SHS")
    _monitored(monkeypatch, {"yt_SHH": 20000, "yt_SHS": 25000}); BRK.monitor(NOW)
    assert {q["video_key"]: q["status"] for q in queue()} == {"SHS": "DECLINED", "SHH": "ORDERED"}
    card = next(a for a in core.store().rows("Owner_Actions") if a.get("kind") == "breakout"); assert NT.answer(card["id"], "BREAKOUT NO SHH").startswith("stopped")
    _monitored(monkeypatch, {"yt_SHH": 90000, "yt_SHS": 90000}); BRK.monitor(H(2)); BRK.monitor(H(16))
    assert [q["status"] for q in queue()] == ["DECLINED", "DECLINED"] and SH.order_due(H(16)) is None

def test_a_hit_needs_a_read_count_a_topic_of_its_own_and_its_cell(monkeypatch, ours, setting):
    st = core.store(); st.append("Episodes", [{"episode_id": "E1", "slot_et": core.iso(H(-9)), "yt_id": "long1", "reel1_yt": "reel1", "premise": "p"}])
    _short("SHU", "p unread", 0, now=H(-9)); monkeypatch.setattr(BRK, "_views", lambda ids: {"reel1": 500000, "long1": 500000}); BRK.monitor(NOW); assert queue() == []
    setting("HIT_VIEWS", "0"); _monitored(monkeypatch, {"yt_SHU": 90000}); BRK.monitor(NOW); assert queue() == []      # 0 = off: the marks and their bars decide, as before
    setting("HIT_VIEWS", core.DEFAULTS["HIT_VIEWS"][0]); BRK.monitor(NOW); assert [q["video_key"] for q in queue()] == ["SHU"]

# ------------------------------------------------------------------ one hit, one owner: the ladder's order; the push follows the same order and counts the same Shorts
@pytest.fixture
def pushing(setting):
    setting("PUSH_ON", "TRUE")

def _followed(key, hours, t0=NOW):
    """What the live path starts, tick by tick (shorts2.run asks the ladder's order first, the push's after it), each one made: the ids."""
    out = []
    for h in range(hours):
        now = t0 + dt.timedelta(hours=h); q = SH.order_due(now); push = not q
        q = q or PU.order_due(now)
        if not q: continue
        sid = f"{'PSH' if push else 'BRK'}{now:%Y%m%d%H%M}"; assert q["video_key"] == key
        core.store().append("Specials", [{"ts": core.iso(now), "id": sid, "kind": "short", "format": "D", "premise": f"new {h}", "status": "POSTED", "made": core.iso(now)}])
        LAD.order_done(key, sid, now); out.append((h, sid[:3]))
    return out

def test_a_hit_with_the_push_on_gets_seven_follow_ups_in_all_one_a_day(monkeypatch, ours, pushing):
    _short("SHH", "p hit", 0, now=H(-9)); _monitored(monkeypatch, {"yt_SHH": 20000}); BRK.monitor(NOW)
    assert _followed("SHH", 24 * 10) == [(0, "BRK")] + [(24 * d, "PSH") for d in range(1, 7)] and len(queue()) == 1      # his item 640: seven days, seven Shorts, the ladder's own one among them

def test_seven_in_all_also_over_the_turn_of_the_month(monkeypatch, ours, pushing):
    t = core.parse_iso("2026-12-29T06:00:00Z"); _short("SHH", "p hit", 0, now=t - dt.timedelta(hours=9)); LAD.order_followup("SHH", "yt_SHH", 20000, None, 9, t)
    assert [k for _h, k in _followed("SHH", 24 * 10, t)] == ["BRK"] + ["PSH"] * 6      # the month's count starts again on the 1st; the hit's own does not

def test_a_hit_with_the_push_off_gets_the_ladders_one(monkeypatch, ours):
    _short("SHH", "p hit", 0, now=H(-9)); _monitored(monkeypatch, {"yt_SHH": 20000}); BRK.monitor(NOW)
    assert _followed("SHH", 24 * 10) == [(0, "BRK")]

def test_his_stop_ends_the_pushs_follow_ups_of_that_short_too(monkeypatch, ours, pushing):
    _short("SHH", "p hit", 0, now=H(-9)); _monitored(monkeypatch, {"yt_SHH": 20000}); BRK.monitor(NOW)
    assert PU.order_due(NOW)["video_key"] == "SHH"
    BRK._answer({}, "BREAKOUT NO SHH"); assert _followed("SHH", 24 * 10) == []

def test_his_stop_after_the_first_follow_up_was_made_ends_the_rest(monkeypatch, ours, pushing):
    _short("SHH", "p hit", 0, now=H(-9)); _monitored(monkeypatch, {"yt_SHH": 20000}); BRK.monitor(NOW)
    assert _followed("SHH", 3) == [(0, "BRK")]; BRK._answer({}, "BREAKOUT NO SHH")                  # the order is DONE: his Stop is a row of its own beside it
    assert sorted(q["status"] for q in queue()) == ["DECLINED", "DONE"] and PU.order_due(H(30)) is None and SH.order_due(H(30)) is None

# ------------------------------------------------------------------ 2. the follow-up's subject is a judged one, from the bench
def _judged(*rows):
    """Premises on the bench, best first: (premise, family[, more cells])."""
    core.store().append("Premise_Bench", [dict({"bench_id": f"B{i}", "premise": p, "headline": p, "family": fam, "status": "READY", "claude_score": 9, "gemini_score": 9, "combined": 9 - i / 10,
                                                "added": core.iso(), "src": "original"}, **(more[0] if more else {})) for i, (p, fam, *more) in enumerate(rows)])

def _won(monkeypatch, premise="What if the Moon left?"):
    """A winner of ours with its order, as the live path writes it."""
    _short("SHH", premise, 0, now=H(-9)); core.store().update("Specials", "id", "SHH", {"title": "What if the Moon LEFT?"})
    _monitored(monkeypatch, {"yt_SHH": 20000}); BRK.monitor(NOW); return SH.order_due(NOW)

SPACE, FOOD = "F09_space_visitors", "F10_food_chain"

def test_the_follow_ups_subject_is_a_judged_row_the_winners_family_first(monkeypatch, ours):
    _judged(("What if salt vanished?", FOOD), ("What if Saturn came close?", SPACE), ("What if rain burned?", ""), ("What if the Moon left?", SPACE, {"status": "USED"}))
    q = _won(monkeypatch); t = SH.pick_topic(q, NOW)
    assert (t["premise"], t["bench_id"], t["new_subject"]) == ("What if Saturn came close?", "B1", True)
    assert (t["origin"], t["follow_of"], t["frame"]) == ("breakout", "SHH", "What if the Moon LEFT?") and t["said"]      # it is still the winner's follow-up, in its title frame
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "BRK1", "kind": "short", "premise": "What if Saturn came close?", "status": "POSTED", "made": core.iso(NOW)}])
    assert SH.pick_topic(q, NOW)["premise"] == "What if salt vanished?"                            # one subject, one Short; no more of its family: the bench's best

def test_among_equals_the_subject_nearest_the_hits_own_goes_first(monkeypatch, ours):
    """23 Dec 2026: the hit's thing is what its viewers came for: of the family's judged subjects the one that shares most of the hit's telling words, a tie-break inside the first five and nothing more."""
    _judged(("What if salt vanished?", FOOD), ("What if Saturn came close?", SPACE), ("What if the Moon doubled?", SPACE), ("What if the Moon left?", SPACE, {"status": "USED"})); q = _won(monkeypatch)
    assert SH.pick_topic(q, NOW)["premise"] == "What if the Moon doubled?"
    core.store().update("Premise_Bench", "bench_id", "B2", {"family": FOOD}); assert SH.pick_topic(q, NOW)["premise"] == "What if Saturn came close?"      # the family still leads

def test_the_family_leads_inside_the_benchs_first_five_only(monkeypatch, ours):
    _judged(*[(f"What if food {i} vanished?", FOOD) for i in range(5)], ("What if Saturn came close?", SPACE), ("What if the Moon left?", SPACE, {"status": "USED"}))
    assert SH.pick_topic(_won(monkeypatch), NOW)["premise"] == "What if food 0 vanished?"

def test_no_judged_row_left_takes_todays_road(monkeypatch, ours):
    q = _won(monkeypatch); old = {"premise": "What if the Moon left?", "origin": "breakout", "follow_of": "SHH", "said": "A line. Another line.", "frame": "What if the Moon LEFT?", "used": ["What if the Moon LEFT?"]}
    assert SH.pick_topic(q, NOW) == old                                                            # an empty bench
    _judged(("what if the moon left? ", SPACE), ("What did a viewer ask?", SPACE, {"src": "comment"}), ("What did he send?", SPACE, {"src": "owner"}), ("What was never judged?", SPACE, {"combined": ""}),
            ("Sequel to a breakout: the Moon", SPACE, {"source": "breakout", "combined": 99}), ("What is too old?", SPACE, {"added": core.iso(H(-24 * 400))}), ("What was made?", SPACE))
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHM", "kind": "short", "premise": "What was made?", "status": "POSTED", "made": core.iso(NOW)}])
    assert SH.pick_topic(q, NOW) == old                                                            # its own premise, a viewer's question, his own topic, an unjudged, a code-written sequel, a stale and a made one are no such row

def test_the_topic_gate_is_asked_and_the_cell_switches_it_off(monkeypatch, ours, setting):
    from whatifs import topicgate as TPG
    _judged(("What if salt vanished?", ""), ("What if rain burned?", "")); q = _won(monkeypatch); seen = []
    monkeypatch.setattr(TPG, "sieve", lambda rows, kind="short": seen.append(kind) or iter([b for b in rows if "rain" in b["premise"]]))
    assert SH.pick_topic(q, NOW)["premise"] == "What if rain burned?" and seen == ["short"]
    setting("FOLLOWUP_BENCH_ON", "FALSE"); assert SH.pick_topic(q, NOW)["premise"] == "What if the Moon left?"

def test_a_long_videos_follow_up_keeps_its_own_topic(monkeypatch, ours):
    _judged(("What if salt vanished?", "")); core.store().append("Episodes", [{"episode_id": "EP1", "premise": "What if the Sun went out?", "title": "THE SUN WENT OUT"}])
    t = SH.pick_topic({"video_key": "EP1", "status": "APPROVED"}, NOW); assert t["premise"] == "What if the Sun went out?" and "new_subject" not in t      # his card for a long video said: on its topic

def _brief(monkeypatch, topic, fmt="A"):
    """The words the Short's writers get for this topic."""
    import whatifs.models as M
    got = []; many = M.ask_many
    monkeypatch.setattr(M, "ask_many", lambda calls, **k: got.extend(c["prompt"] for c in calls if c.get("fake_key") == "short_script") or many(calls, **k))
    SH.write(topic, fmt, "shock", "BRKHIT", []); return got[0]

def test_the_writer_is_told_the_judged_premise_is_the_subject(monkeypatch, ours):
    q = _won(monkeypatch); old = _brief(monkeypatch, SH.pick_topic(q, NOW)); assert "The PREMISE above is the winner's, for its frame" in old
    _judged(("What if Saturn came close?", SPACE)); t = SH.pick_topic(q, NOW); new = _brief(monkeypatch, t)
    assert "PREMISE: What if Saturn came close?" in new and "The PREMISE above IS the new subject: tell that one and no other" in new and "is the winner's, for its frame" not in new
    bare = _brief(monkeypatch, dict(t, frame="")); assert "The PREMISE above IS the new subject: tell that one and no other" in bare and "the same premise from a new side" not in bare

def test_a_follow_up_on_a_judged_subject_is_made_and_leaves_true_records(monkeypatch, ours, setting):
    from tests.test_s1d_look import calibrated
    for f in ("S2", "S3"): setting("SHORT_SHARE_" + f, "0")
    calibrated("S1"); _judged(("What if gravity doubled?", SPACE), ("What if salt vanished?", FOOD)); _won(monkeypatch)
    r = SH.run(force=True, publish=False, now=H(1)); assert r["ok"] and r["id"].startswith("BRK") and r["premise"] == "What if gravity doubled?", r
    bench = {b["premise"]: b["status"] for b in core.store().rows("Premise_Bench")}; assert bench == {"What if gravity doubled?": "USED", "What if salt vanished?": "READY"}      # used once: neither the plan nor the next follow-up takes it again
    lr = LAD.row(r["id"]); assert lr["topic"] == r["id"] and "follow-up of SHH" in lr["note"]      # a subject of its own: its numbers may earn it its own long video
    assert queue()[0]["status"] == "DONE" and queue()[0]["done"] == r["id"]

def test_two_held_tries_give_the_order_up_whatever_their_subjects_were(monkeypatch, ours, pushing):
    _judged(("What if salt vanished?", ""), ("What if rain burned?", "")); _won(monkeypatch)
    LAD.order_tried("SHH", "a follow-up Short was started", NOW); LAD.order_tried("SHH", "held at the short gate (short_open)", NOW)
    assert SH.order_due(H(5)) is None and SH.order_due(H(7))["video_key"] == "SHH"                 # one held try: tried again, as before
    LAD.order_tried("SHH", "no money (the fund is empty)", H(7)); assert SH.order_due(H(14))["video_key"] == "SHH"      # no money is no held try
    LAD.order_tried("SHH", "held by a free check before its voice (short_plain)", H(14))
    assert "last try" in queue()[0]["plan"] and "short_plain" in queue()[0]["plan"]
    assert SH.order_due(H(24)) is None and PU.order_due(H(40)) is None                             # held twice: nothing is paid a third time, not by the push either

def test_a_follow_up_that_was_made_keeps_the_orders_count_of_held_tries(monkeypatch, ours, pushing):
    _won(monkeypatch); LAD.order_tried("SHH", "held at the short gate (short_open)", NOW); LAD.order_done("SHH", "BRK1", H(7))
    assert PU.order_due(H(40))["video_key"] == "SHH"; LAD.order_tried("SHH", "held at the short gate (short_open)", H(40)); assert PU.order_due(H(70)) is None

def test_his_card_says_a_new_subject(monkeypatch, ours):
    _won(monkeypatch); card = next(a for a in core.store().rows("Owner_Actions") if a.get("kind") == "breakout")["text"]
    assert "ONE follow-up Short" in card and "a new subject" in card and "on its topic" not in card

# ------------------------------------------------------------------ 4. a share for a form whose judge is not proven is refused, and form D goes on
class Started(BaseException):
    """Raised by the first step after every question a start asks: the form of the Short that was started (nothing is paid yet)."""

@pytest.fixture
def d_can_be_made(monkeypatch, tmp_path, setting):
    """The sheet of form D's figure is filed and the judge is calibrated for form D alone, as on the live Sheet."""
    from tests.test_s1d_look import _png, calibrated
    _quiet(monkeypatch); setting("SHORT_SHEET_FILE", _png(tmp_path / "sheet.png")); calibrated("D"); _judged(("What if a tornado crossed your road?", ""))
    monkeypatch.setattr(SH, "launch_slate", lambda path=None: [])      # the hit join: the launch slate goes first on this code; these tests are about the form

def _shares(setting, **k):
    for f in ("S1", "S2", "S3", "A", "B", "C", "D"): setting("SHORT_SHARE_" + f, str(k.get(f, 0)))

def _form(monkeypatch, **kw):
    """The form the run asks its own film judge about, right before its money (the hit join: the month's room is asked at other forms' prices on the way)."""
    from whatifs import publicdoor as DOOR
    real = DOOR.may_start
    def ask(kind, now=None, form=None):
        if form: raise Started(form)
        return real(kind, now)
    monkeypatch.setattr(DOOR, "may_start", ask)
    with pytest.raises(Started) as e: SH.run(force=True, publish=False, now=NOW, **kw)
    return str(e.value)

def test_a_share_for_a_form_with_no_judge_is_refused_and_a_form_d_short_is_made(monkeypatch, d_can_be_made, setting, capsys):
    from whatifs import formats as FMT
    _shares(setting, D=80, A=20)
    core.store().append("Specials", [{"ts": core.iso(H(-24 * i)), "id": f"SHD{i}", "kind": "short", "format": "D", "premise": f"old {i}", "status": "POSTED", "made": core.iso(H(-24 * i)), "script": f"line {i}"} for i in range(5, 1, -1)])
    assert FMT.short_pick("x", [h["format"] for h in SH.history()]) == "A"                          # the share says A - and would say it again until an A is made
    r = SH.run(force=True, publish=False, now=NOW); assert r["ok"] and r["format"] == "D" and r["file"], r
    row = core.store().rows("Specials")[-1]; assert row["id"] == r["id"] and row["format"] == "D" and SH._made(row)
    assert "form A is refused" in capsys.readouterr().out                                          # said in the log, never silent

@pytest.mark.parametrize("cells", [{"shares": {"A": 100}}, {"shares": {"S1": 40, "S2": 40, "S3": 20}}, {"shares": {}}, {"shares": {"D": 100}, "force": "B"}])
def test_no_share_and_no_forced_form_stops_all_shorts(monkeypatch, d_can_be_made, setting, cells):
    _shares(setting, **cells["shares"]); setting("SHORT_FORMAT_FORCE", cells.get("force", ""))
    assert _form(monkeypatch) == "D"

def test_a_follow_up_on_a_winner_of_an_unjudged_form_is_made_in_form_d(monkeypatch, d_can_be_made, setting, pushing):
    _shares(setting, D=100); _short("SHH", "p hit", 0, now=H(-9)); LAD.order_followup("SHH", "yt_SHH", 20000, None, 9, NOW)      # the helper's winner is an S1
    LAD.order_tried("SHH", "no money", NOW); assert SH.order_due(NOW) is None and PU.order_due(NOW)["format"] == "S1"
    assert _form(monkeypatch) == "D"

def test_a_judged_form_keeps_its_share(monkeypatch, d_can_be_made, setting):
    from tests.test_s1d_look import calibrated
    _shares(setting, A=100); calibrated("A"); calibrated("D"); assert _form(monkeypatch) == "A"

def test_without_any_judge_nothing_starts(monkeypatch, d_can_be_made, setting):
    from tests.test_s1d_look import calibrated
    _shares(setting, A=100); calibrated("D", status="fail"); calibrated("S1")                      # S1 is judged and has no share: a form nobody switched on is never the way out
    r = SH.run(force=True, publish=False, now=NOW); assert r["skipped"] == "judge_void" and "form A" in r["why"] and not core.store().rows("Specials"), r
