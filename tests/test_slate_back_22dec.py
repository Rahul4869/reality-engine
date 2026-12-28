"""A LAUNCH TOPIC THE JUDGE REFUSED COMES BACK ONCE (the desk, 22 Dec 2026, points 6 and 4b): the slate row of a made film the FILM JUDGE refused is open
again, with the judge's reason in its writer's brief, and nothing of the film nobody saw holds the second one as a repeat. Only a judge's no is a try of a
row (the short gate's hold or the film judge's fail), two in all; a job that broke off is none, but the fourth one stops the row. Fake mode, no money."""
import datetime as dt, json
import pytest
from tests.test_hitjoin_22dec import world, push_january, case, fresh, hit, planned, rows, HIT_JAN, JAN, Started      # noqa: F401 (world and push_january are fixtures)
from whatifs import core, contract as CON, formats as FMT, lookalike as LIKE, makeup as MU, publicdoor as DOOR, shorts2 as SH

NOW = dt.datetime(2026, 12, 26, 6, 0, tzinfo=dt.timezone.utc)
WHY = "the rows: opening_act is a no"
SLATE = [{"id": f"row{i}", "premise": p, "title": t, "first_picture": pic, "first_sentence": s, "count_from": "", "count_to": ""} for i, (p, t, pic, s) in enumerate((
    ("What if rain fell upward?", "What If Rain Fell Up Over Your House?", "the man on his porch as raindrops rise from the grass", "When rain falls up, your roof goes first."),
    ("What if the Moon came twice as close?", "What If the Moon Came Twice As Close to You?", "a huge moon filling the kitchen window over the sink", "If the Moon doubled in size, your sea would climb."),
    ("What if your shadow could not leave you at night?", "What If Your Shadow Stayed All Night?", "a dark shadow standing up from a bedroom floor", "This shadow stays awake, so you never sleep alone."),
    ("What if your bed sank an inch an hour?", "What If Your Bed Sank Into the Floor?", "a bed half sunk into a wooden floor at night", "Your bed is sinking, and the floor is closing.")), 1)]

@pytest.fixture
def slate(monkeypatch):
    monkeypatch.setattr(SH, "launch_slate", lambda path=None: SLATE)

def short(sid, row="row1", status="POSTED", made=True, h=0, **k):
    t = core.iso(NOW + dt.timedelta(hours=h))
    core.store().append("Specials", [dict({"ts": t, "id": sid, "kind": "short", "title": "t", "format": "D", "status": status, "made": t if made else "", "premise": SLATE[0]["premise"],
                                           "hook": "when", "script": "Line one here.\nLine two here.", "slate": row}, **k)])

def refused(sid, row="row1", why=WHY, h=0, **k):
    """A made film the film judge said no to, as publicdoor.sweep leaves it."""
    short(sid, row, "AWAITING_APPROVAL", h=h, **k); DOOR.record(sid, "fail", {"why": why}, "abc", "j1"); DOOR._not_passed(sid, NOW); assert rows()[-1]["status"] == "FILE_HELD (film_verdict)"

def test_the_four_rows_of_these_tests_are_good_rows(): assert [SH.slate_issues(r) for r in SLATE] == [[]] * 4

def pick(): return SH.pick_topic(None, NOW, "D")
def alarms(): return [r["text"] for r in rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("slate|")]

# ------------------------------------------------------------------ which row is open
def test_a_film_the_judge_refused_opens_its_row_once_more_with_the_reason(slate):
    refused("SH1"); t = pick(); assert t["slate_id"] == "row1" and t["refused"] == WHY and t["title"] == SLATE[0]["title"]
    brief = FMT.short_brief("D", "when", [], fixed=SH.slate_fixed(t)); line = f"The first film of this topic was refused because: {WHY}. Do not repeat it."
    assert brief.count(line) == 1 and SLATE[0]["first_sentence"] in brief and SLATE[0]["title"] in brief and "\n" not in line
    assert "was refused" not in FMT.short_brief("D", "when", [], fixed=SH.slate_fixed({k: v for k, v in t.items() if k != "refused"}))      # a row's first film: the brief as it was

def test_a_second_no_of_the_film_judge_closes_it_for_ever(slate):
    refused("SH1"); refused("SH2", h=30); assert pick()["slate_id"] == "row2" and len(alarms()) == 1 and "row1" in alarms()[0] and "2 times" in alarms()[0]

@pytest.mark.parametrize("status,verdict", [("HELD (his word: Don't publish)", "pass"), ("HELD (his word: Don't publish)", "fail"), ("POSTED", "pass"), ("AWAITING_APPROVAL", None), (DOOR.NO_VERDICT, None),
                                            ("FILE_HELD (no film verdict)", None), ("HELD (short_look)", None), ("FILE_HELD (short_moves)", "pass")])
def test_any_other_end_of_a_made_film_keeps_its_row_used(slate, status, verdict):
    short("SH1", status=status)
    if verdict: DOOR.record("SH1", verdict, {"why": WHY}, "abc", "j1")
    t = pick(); assert t["slate_id"] == "row2" and "refused" not in t and not alarms()                # his Don't publish above all: never undone by a verdict

def test_the_newest_verdict_counts_and_the_reason_is_short_plain_and_never_empty(slate):
    refused("SH1", why="x"); DOOR.record("SH1", "pass", {}, "abc", "j2"); assert pick()["slate_id"] == "row2"      # judged again and passed: not refused
    fresh_why = 'the  rows:\n"look_ok" is a no \u2014 ' + "a word " * 60; short("SH2", "row2"); refused("SH3", "row3", why=fresh_why)
    t = pick(); assert t["slate_id"] == "row3" and t["refused"].isascii() and "\n" not in t["refused"] and "  " not in t["refused"] and len(t["refused"]) <= SH.REFUSED_CHARS and t["refused"].startswith("the rows: look_ok is a no")
    short("SH4", "row3", h=1); refused("SH5", "row4", why=""); assert pick()["refused"] == "the film judge did not pass it"

# ------------------------------------------------------------------ what counts as a try (4b)
def test_only_a_judges_no_is_a_try_two_in_all_of_either_kind(slate):
    short("SH1", status="HELD (short_open)", made=False); assert pick()["slate_id"] == "row1"
    short("SH2", status="FAILED (the voice broke)", made=False, h=1); assert pick()["slate_id"] == "row1"      # RED before: any two ends gave the row up
    refused("SH3", h=2); assert pick()["slate_id"] == "row2" and "SH1" in alarms()[0] and "SH3" in alarms()[0] and "SH2" not in alarms()[0]

NO_TRY = {      # each way a Short ends for a fault or a stop that says nothing about the row (the batch's reader, B1), in the words shorts2.run writes
    "the look at the pictures void by an outage": "FAILED (pictures not looked at together (transport: 503): held before its clips were bought)",
    "a picture never read or still faulty (PictureHeld)": "FAILED (picture 1, 2 of the opening was never read by the picture eye (no readable answer) and would stand)",
    "the money, once the plan is priced": "FAILED (money: Rs 40 left after this, Rs 1074 kept for 1 long slot(s))",
    "the job's clock": "FAILED (the job's time ran out before its pictures: 12 minutes were left, 20 are needed; no picture paid)",
    "a pause": "FAILED (the engine was paused while it was written: no picture paid)",
    "a crash": "FAILED (KeyError: 'beats')",
    "its job cut off": SH.MAKING,
    "a voice given up after its waits": "FAILED (no voice could speak it after 6 tries)",
    "no money for its voice again": "FAILED (set aside: no money for its voice again - the month is spent)",
    "a trial that failed": "FAILED (the voice service refused)"}

@pytest.mark.parametrize("how", list(NO_TRY))
def test_a_fault_or_a_stop_burns_no_try_of_a_launch_row(slate, monkeypatch, how):
    """B1: two of them, or one beside one no, once gave a judged opening up for good."""
    monkeypatch.setattr(SH, "now_utc", lambda: NOW + dt.timedelta(hours=9))
    for i in range(2): short(f"SH{i}", status=NO_TRY[how], made=False, h=i)
    assert pick()["slate_id"] == "row1" and not alarms()
    short("SH2", status="HELD (short_open)", made=False, h=2); assert pick()["slate_id"] == "row1" and not alarms()      # and beside them one real no: one more try is left
    short("SH3", status="HELD (short_open)", made=False, h=3); assert pick()["slate_id"] == "row2" and "refused by a judge 2 times" in alarms()[0]

STILLS = "FAILED (pictures not one set (the same figure and one style): held before its clips were bought)"

def test_a_no_on_its_pictures_together_is_a_judges_no_and_its_reason_goes_to_the_writer(slate):
    """The desk's ruling on open point 4: the judge LOOKED at all its pictures and said no (StillsHeld on "fail"). RED before: a job that broke off, so one row paid for its pictures up to four times."""
    short("SH1", status=STILLS, made=False); t = pick()
    assert t["slate_id"] == "row1" and t["refused"] == "in its pictures the figure is not drawn the same and the style is not the same" and not alarms()
    assert f"was refused because: {t['refused']}. Do not repeat it." in FMT.short_brief("D", "when", [], fixed=SH.slate_fixed(t))
    short("SH2", status=STILLS.replace("the same figure and ", ""), made=False, h=30); assert pick()["slate_id"] == "row2" and "refused by a judge 2 times" in alarms()[0] and "SH1" in alarms()[0] and "SH2" in alarms()[0]

def kept(sid, row="row1", status="FILE_HELD (short_first, short_moves)", h=0, **k): short(sid, row, status, h=h, **k)      # as _file_hold leaves it: made, kept by its file's gate, never judged

def test_a_film_its_own_file_gate_kept_opens_the_row_once_more_with_the_failed_checks(slate):
    """The desk's ruling on open point 3: nobody saw that film. RED before: the row was used up, one of the five launch topics gone for a fault of the file."""
    from whatifs import specials as SP
    kept("SH1"); t = pick(); assert t["slate_id"] == "row1" and not alarms()
    assert t["refused"] == SP.held_words("(short_first, short_moves)")[:SH.REFUSED_CHARS].rsplit(" ", 1)[0].rstrip(" .") or t["refused"] == SP.held_words("(short_first, short_moves)"), t["refused"]
    assert "short_" not in t["refused"] and t["refused"].startswith("it did not pass these checks: ") and f"was refused because: {t['refused']}. Do not repeat it." in FMT.short_brief("D", "when", [], fixed=SH.slate_fixed(t))
    kept("SH2", h=30); assert pick()["slate_id"] == "row2" and "refused by a judge 2 times" in alarms()[0]              # a second one: given up, as for any two noes

@pytest.mark.parametrize("second", [lambda: refused("SH2", h=30), lambda: short("SH2", status=STILLS, made=False, h=30), lambda: short("SH2", status="HELD (short_open)", made=False, h=30)])
def test_a_no_of_the_file_gate_and_one_of_any_judge_are_two(slate, second):
    kept("SH1"); second(); assert pick()["slate_id"] == "row2" and len(alarms()) == 1

def test_what_keeps_its_row_used_whatever_the_file_gate_found(slate):
    """Lost for want of a verdict: it may be a good film (he is told as today). Stopped by him: his word stands for good."""
    kept("SH1", status="FILE_HELD (no film verdict)"); assert pick()["slate_id"] == "row2" and SH._refused_films("row1") == set()
    kept("SH2", "row2", status="HELD (his word: Don't publish)"); assert pick()["slate_id"] == "row3"
    kept("SH3", "row3"); assert pick()["slate_id"] == "row3"; short("SH4", "row3", h=1); t = pick(); assert t["slate_id"] == "row4" and "refused" not in t      # its second film is out: used

def test_a_long_list_of_failed_checks_is_told_whole_words_only(slate):
    names = ["short_first", "short_moves", "short_shape", "short_type", "short_open_move", "short_scenes", "short_bed", "short_look", "short_loop"]; cut = ("FILE_HELD (" + ", ".join(names) + ")")[:120]
    assert not cut.endswith(")"); kept("SH1", status=cut); t = pick()["refused"]; assert len(t) <= SH.REFUSED_CHARS and "FILE_HELD" not in t and "short_" not in t and "(" not in t and t.startswith("it did not pass these checks: "), t

def test_the_film_its_file_gate_kept_does_not_hold_the_second_one_as_a_repeat(slate):
    short("SH0", "", premise="another"); kept("SH1", h=1); assert SH._refused_films("row1") == {"SH1"} and [h["id"] for h in SH.history(but=SH._refused_films("row1"))] == ["SH0"]

def test_beside_it_a_job_that_broke_off_is_still_no_try_and_the_newest_no_is_the_one_told(slate):
    for i in range(3): short(f"SH{i}", status="FAILED (KeyError)", made=False, h=i)
    short("SH3", status=STILLS, made=False, h=3); assert pick()["slate_id"] == "row1" and not alarms()                  # three that broke off and one no: one more start is left
    short("SH5", "row2"); refused("SH6", "row3", h=4); short("SH7", "row1", h=5)
    assert pick()["slate_id"] == "row3" and pick()["refused"] == WHY                                                   # the film judge's own words, as before

def test_the_words_the_make_stops_with_are_the_words_the_row_is_read_by(slate, tmp_path, monkeypatch, setting):
    """The real make, stopped by the real rule: what run() writes of it on the Short's row is counted as the no it is - and a look that gave no answer is not."""
    from tests.test_stage1b import _stills
    from tests.test_b1b_second_look import NO
    got = []
    class Seen(SH.StillsHeld):
        def __init__(self, why, say): got.append((why, say)); super().__init__(why, say)
    monkeypatch.setattr(SH, "StillsHeld", Seen)
    for k, look in enumerate((lambda n: NO, lambda n: None)):
        (tmp_path / str(k)).mkdir(); _stills(tmp_path / str(k), monkeypatch, setting, f"SHMAKE{k}", look=look, ends=Seen)
    (no, say), (void, _s) = got; row = lambda why: {"id": "SHX", "made": "", "status": ("FAILED (" + core.scrub(why)[:90] + ")")[:120]}
    assert SH._stills_no(row(no)) and SH._failed(row(no)) and not SH._stills_no(row(void)) and SH._failed(row(void)), got
    assert say.startswith(SH._refusal(row(no))), (say, SH._refusal(row(no)))                                           # he and the writer read the same reason

def test_a_trial_the_gate_held_is_one_no_and_the_row_has_one_more(world, slate, monkeypatch):
    """The trial Short of a pause takes the same row by the same rule: held once = tried once more, a second hold = the next row; it is never a second trial beside a waiting one."""
    from whatifs.org import runner as ORG
    def work(dept, trigger, ep, fn, **k): raise Started(ep)
    monkeypatch.setattr(ORG, "work", work); world.now = NOW
    def go():
        try: SH.run(force=True, publish=False, now=world.now, rehearse=True)
        except Started: return rows()[-1]
    a = go(); assert a["slate"] == "row1"; core.store().update("Specials", "id", a["id"], {"status": "HELD (short_open)"}); world.now += dt.timedelta(hours=1)
    b = go(); assert b["slate"] == "row1" and b["id"] != a["id"]; core.store().update("Specials", "id", b["id"], {"status": "HELD (short_shape)"}); world.now += dt.timedelta(hours=1)
    assert go()["slate"] == "row2"

def test_a_hand_start_with_skip_wait_never_pays_a_second_short_of_a_row_that_waits_for_its_voice(world, slate, monkeypatch):
    """The batch's reader, C5: inside the hours its voice waits, a start by hand wrote and paid the same row again."""
    world.now = NOW
    short("SH1", status=SH.VOICE_WAITING + " (voiced again in 6 h)", made=False, h=-1, voice_tries=3, draft=json.dumps({"topic": {"slate_id": "row1", "premise": "p"}, "sc": {}}))
    with pytest.raises(Started): SH.run(force=True, publish=False, now=NOW, skip_wait=True)
    assert rows()[-1]["slate"] == "row2" and [r["status"][:13] for r in rows() if r.get("slate") == "row1"] == ["VOICE_WAITING"]

def test_a_row_in_the_making_or_waiting_for_its_voice_is_not_started_a_second_time(slate, monkeypatch):
    monkeypatch.setattr(SH, "now_utc", lambda: NOW + dt.timedelta(minutes=10))
    short("SH1", status=SH.MAKING, made=False); assert pick()["slate_id"] == "row2"                             # RED before: started again beside itself
    core.store().update("Specials", "id", "SH1", {"status": SH.VOICE_WAITING + " (voiced again in 3 h)", "draft": "{}"}); assert pick()["slate_id"] == "row2"
    core.store().update("Specials", "id", "SH1", {"status": SH.MAKING}); monkeypatch.setattr(SH, "now_utc", lambda: NOW + dt.timedelta(minutes=SH.MAKING_STALE_MIN + 10))
    assert pick()["slate_id"] == "row1" and not alarms()                                                      # its job was cut off by its time limit: a crash, no try

def test_the_fourth_job_that_broke_off_stops_the_row_with_its_alarm(slate):
    for i in range(3): short(f"SH{i}", status="FAILED (KeyError)", made=False, h=i)
    assert pick()["slate_id"] == "row1" and not alarms()
    short("SH3", status="FAILED (KeyError)", made=False, h=3); assert pick()["slate_id"] == "row2" and len(alarms()) == 1 and "broke off 4 times" in alarms()[0] and "KeyError" in alarms()[0]

def test_the_stop_after_three_in_a_row_only_waits_it_never_ends_such_a_row(slate, monkeypatch, setting):
    """Why the fourth crash needs its own stop: cadence's stop after SHORT_STOP_AFTER in a row lets ONE more try go every SHORT_STOP_WAIT_H hours, without end."""
    for k in ("SHORT_STOP_AFTER", "SHORT_STOP_WAIT_H"): setting(k, core.DEFAULTS[k][0])
    from whatifs.org import repairs as RP
    monkeypatch.setattr(RP, "on", lambda: True); monkeypatch.setattr(RP, "short_stop", lambda *a, **k: None); monkeypatch.setattr(RP, "short_clear", lambda *a, **k: None)
    for i in range(9): short(f"SH{i}", status="FAILED (KeyError)", made=False, h=-73 * (9 - i))
    ok, why = SH.cadence(NOW - dt.timedelta(hours=30)); assert not ok and "in a row were held or crashed" in why, why
    assert SH.cadence(NOW)[0]                                                                                 # nine in a row, and the tenth may start

def test_in_no_order_of_ends_is_one_row_started_more_than_five_times(slate, monkeypatch):
    """The worst case of one row, walked through every order of its possible ends: at most two noes and four broken jobs, five starts in all; two when only judges say no."""
    ENDS = {"film judge": ("FILE_HELD (film_verdict)", True), "file gate": ("FILE_HELD (short_first)", True), "pictures": (STILLS, False), "short gate": ("HELD (short_open)", False), "broke off": ("FAILED (KeyError)", False)}
    had = []; monkeypatch.setattr(SH, "_rows", lambda: [{"id": f"SH{i}", "ts": core.iso(NOW), "slate": "row1", "status": ENDS[e][0], "made": "x" if ENDS[e][1] else ""} for i, e in enumerate(had)])
    monkeypatch.setattr(DOOR, "verdict", lambda sid: ("fail" if had[int(sid[2:])] == "film judge" else "void", "")); monkeypatch.setattr(SH, "_slate_alarm", lambda *a, **k: None); monkeypatch.setattr(SH, "log", lambda *a, **k: None)
    monkeypatch.setattr(SH, "slate_issues", lambda row: []); walks = []
    def go():
        if SH._slate_topic("D")["slate_id"] != "row1": walks.append(tuple(had)); return
        for e in ENDS: had.append(e); go(); had.pop()
    go(); assert max(map(len, walks)) == 5 and all(w.count("broke off") <= SH.SLATE_CRASHES and len(w) - w.count("broke off") <= SH.SLATE_TRIES for w in walks), max(walks, key=len)
    assert {len(w) for w in walks if "broke off" not in w} == {SH.SLATE_TRIES}

# ------------------------------------------------------------------ the film nobody saw never holds the second one as a repeat
def test_the_refused_film_is_out_of_what_the_second_one_must_not_be_like(slate):
    short("SH0", "", premise="another"); refused("SH1", h=1, script="The same words of this very topic said here.\nAnd its end is the same.")
    assert [h["id"] for h in SH.history()] == ["SH1", "SH0"] and SH._refused_films("row1") == {"SH1"} and SH._refused_films("") == set() == SH._refused_films("row2")
    assert [h["id"] for h in SH.history(but=SH._refused_films("row1"))] == ["SH0"]

def test_its_pictures_are_not_compared_with_the_refused_films_but_with_every_other(slate, monkeypatch, setting):
    setting("LOOK_GUARD_ON", "TRUE"); setting("LOOK_HOLD_ON", "TRUE"); monkeypatch.setattr(core, "FAKE", False)
    monkeypatch.setattr(LIKE, "signature", lambda path: [1 << 40, 1 << 20]); refused("SH1"); short("SH2", status=SH.MAKING, made=False, h=30)
    core.store().append("Look_Fingerprints", [{"ts": core.iso(NOW), "episode_id": "SH1", "kind": "short", "sig": f"{1 << 40:x},{1 << 20:x}"}])
    st, ev = CON._pictures_alike({"ep": "SH2"}, "short", "f.mp4"); assert st == CON.PASS, ev                  # RED before: "100% of its pictures are near-copies of SH1's"
    st, ev = CON._pictures_alike({"ep": "SH9"}, "short", "f.mp4"); assert st == CON.FAIL and "SH1" in ev or "SH2" in ev, ev      # another Short: held as ever

def test_the_second_film_is_written_with_the_reason_and_judged_against_the_others_only(world, slate, monkeypatch):
    world.now = NOW; short("SH0", "", premise="another", h=-300); refused("SH1", h=-60); got = {}
    from whatifs.org import runner as ORG
    monkeypatch.setattr(SH, "write", lambda topic, fmt, arch, ep, hist, **k: got.update(topic=topic, hist=[h["id"] for h in hist]) or {})
    def work(dept, trigger, ep, fn, **k): fn(None); raise Started(ep)
    monkeypatch.setattr(ORG, "work", work)
    with pytest.raises(Started): SH.run(force=True, publish=False, now=NOW)
    assert got["topic"]["slate_id"] == "row1" and got["topic"]["refused"] == WHY and got["hist"] == ["SH0"] and rows()[-1]["slate"] == "row1"
    d = {"topic": got["topic"], "fmt": "D"}; assert [h["id"] for h in SH._resumed({"id": "SH2", "format": "D", "draft": json.dumps(d)})[2]] == ["SH0"]      # and after a wait for its voice

# ------------------------------------------------------------------ the month
def _noes(w, k):
    """The film judge refuses the first k launch films at the very hour they are made (sweep's two steps)."""
    real = type(w).end.__get__(w); left = [k]
    def end(row):
        real(row)
        if row.get("slate") and left[0]: left[0] -= 1; DOOR.record(row["id"], "fail", {"why": WHY}, "abc", "j1"); DOOR._not_passed(row["id"], w.now)
    w.end = end

@pytest.mark.parametrize("noes,order", [(1, ["row1", "row1", "row2"]), (2, ["row1", "row1", "row2"])])
def test_the_row_comes_back_as_the_made_up_short_and_the_month_makes_what_it_made_before(world, slate, monkeypatch, noes, order):
    """The refused film's place is owed as today: the month ends with the same count and the same money whether the owed Short tells the same row or the next."""
    _noes(world, noes); case(world, JAN, 31)
    got = [r["slate"] for r in rows() if r.get("slate")]; assert got[:3] == order, got
    mine = (MU.short_made("2027-01"), MU.short_lost("2027-01"), planned("2027-01"), shorts_inr())
    fresh(world); core.store().replace("Feature_Ledger", [r for r in rows("Feature_Ledger") if r.get("feature") != DOOR.VERDICT]); PU_stop(); _noes(world, noes)
    monkeypatch.setattr(SH, "_film_no", lambda r: False, raising=False); case(world, JAN, 31)              # the row never opens again: today's month
    assert [r["slate"] for r in rows() if r.get("slate")][:2] == ["row1", "row2"]
    assert (MU.short_made("2027-01"), MU.short_lost("2027-01"), planned("2027-01"), shorts_inr()) == mine

def shorts_inr(): return round(sum(float(c["inr"]) for c in rows("Cost_Log") if c["item"] == "short"))      # the Shorts' own money: the alarm of a given-up row is a WhatsApp message beside it

def PU_stop():
    from whatifs import push as PU
    PU.stop("the walk again", JAN)

def test_a_hit_while_a_refused_row_waits_goes_first_and_the_row_loses_no_try(world, push_january, slate):
    from tests.test_hitjoin_22dec import follow
    def low(): core.store().append("Monitor48", [{"video_key": r["id"], "yt_id": "y" + r["id"], "published": r["ts"], "v48": 300} for r in follow()[-2:]])      # two in a row that did not pull: the hit is over (shorts2.hit_over)
    _noes(world, 1); case(world, HIT_JAN - dt.timedelta(hours=4), 14, HIT_JAN, more={24 * 7: low})
    got = [(r.get("slate") or "", bool(r.get("follow_of") or SH._followup(r))) for r in rows() if r["id"] != "SHOLD"]
    first = [i for i, (_s, f) in enumerate(got) if f]; assert got[0] == ("row1", False) and first[0] == 1 and not any(s for s, _f in got[first[0]:first[-1] + 1]), got
    assert [s for s, f in got if not f][1:5] == ["row1", "row2", "row3", "row4"] and not alarms(), got

# ------------------------------------------------------------------ point 7: one count for what is made and what goes out
@pytest.mark.parametrize("extra", [3, 7])
def test_in_a_hit_month_every_passed_film_goes_out_and_one_over_the_plan_does_not(world, push_january, extra):
    """The month's planned Shorts and the hit's seven, both kinds: `extra` the winner's part paid, the rest told by planned Shorts. What may be made may also go out."""
    from whatifs import push as PU
    PU.start(JAN); world.now = now = JAN + dt.timedelta(days=30, hours=9); n = MU.month_count("2027-01", now); assert n >= 20
    def film(sid, k, **more):
        """One film: made, passed by the judge, asked at the door, then seen public on YouTube."""
        t = core.iso(JAN + dt.timedelta(hours=20 * k + 1)); core.store().append("Specials", [dict({"ts": t, "id": sid, "kind": "short", "format": "D", "status": "POSTED", "made": t, "premise": sid}, **more)])
        DOOR.record(sid, "pass", {}, "d" + sid, "j1"); DOOR.record_sent(sid, "d" + sid); ok, why = DOOR.may_go_public(sid, "youtube", now=now)
        if ok: core.store().append("Release_Sheet", [{"ts": t, "id": sid, "platform": "youtube", "kind": "short", "native_id": "yt" + sid, "state": "DONE", "sent": "{}"}])
        return ok, why
    films = [(f"{'BRK' if i == 0 else 'PSH'}{i}", {"follow_of": "SHP0"}) for i in range(extra)] + [(f"SHP{i}", {"follow_of": "SHX"} if i < 7 - extra else {}) for i in range(n)]
    got = [(sid, film(sid, k, **more)) for k, (sid, more) in enumerate(films)]; assert all(ok for _s, (ok, _w) in got), [(s, w) for s, (ok, w) in got if not ok]      # RED before: the last planned ones are "all out"
    assert MU.short_made("2027-01") == DOOR._shorts_public("2027-01") == n
    ok, why = film("SHP99", 36); assert not ok and f"({n} of {n} public in 2027-01)" in why                       # one planned Short too many is still refused
    ok, why = film("PSH99", 36, follow_of="SHP0"); assert ok, why                                             # an extra one never takes a planned Short's place, nor waits for one
