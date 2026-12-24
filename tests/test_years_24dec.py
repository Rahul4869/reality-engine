"""THE YEARS (24 Dec 2026, BUILD_LIST rows 24 to 29): what the pipeline does by itself when nobody looks. One section a row; the stories are on, as in his Sheet."""
import datetime as dt, json, os, re, sys
import pytest, time_machine, yaml
from whatifs import core, manage as MG, notify as NT, publicdoor as DOOR, shorts2 as SH2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D, H = dt.timedelta(days=1), dt.timedelta(hours=1)
def _z(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def _at(t): return time_machine.travel(t, tick=False)
def _utc(*a): return dt.datetime(*a, tzinfo=dt.timezone.utc)
def cards(key, status=None): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(key) and status in (None, r["status"])]
def plain(text): assert text.isascii() and not re.search(r"\b[A-Z]+_[A-Z_]+\b|\w+\.py|None|TRUE|FALSE", text), text      # a card holds no word of the code


@pytest.fixture
def live(setting, monkeypatch):
    """His running pipeline on the story road: both screens on, the wire and the mailbox recorded, the judge ready unless a test says else."""
    from tests.test_v12_owner import _mailbox, _window, _wire
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("PAUSED", "FALSE"), ("SHORTS_TRACK_ON", "TRUE"), ("STORY_ON", "TRUE"), ("DIGEST_DAILY_SENT", "2099-01-01")): setting(k, v)
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "ready"))
    bodies = _wire(monkeypatch); box = _mailbox(monkeypatch); _window(False); return bodies, box


# ------------------------------------------------------------------ row 24: a silent stop is told, and wakes the repair bot
T24 = _utc(2026, 12, 29, 6)

@pytest.fixture
def record(monkeypatch, tmp_path, setting):
    setting("SHORTS_PER_MONTH", "23"); f = tmp_path / "last_error.txt";      # January aims at 23: a film nearly every day, so four days of nothing are a stop
    monkeypatch.setenv("WI_CRASH_FILE", str(f)); return f

def _quiet_days(hours, record):
    """Whole ticks at these hours after his Resume; returns the hours at which the tick's job turned red (the record is there; each job starts without one)."""
    red = []
    for h in hours:
        with _at(T24 + h * H): MG.tick()
        if record.exists(): red.append(h); record.rename(record.with_name(f"red{h}.txt"))
    return red

def test_24_three_silent_days_are_one_message_and_one_red_job_that_names_the_fault(live, setting, monkeypatch, record):
    from whatifs import silence as SIL
    setting("RESUMED_AT", _z(T24)); monkeypatch.setattr(SH2, "due", lambda *a, **k: {}["a cell"])      # a fault of the code inside a wrapped step: today one WARN line in a green job
    assert _quiet_days((0, 30, 60, 71, 73, 98, 120, 160), record) == [73]      # three days since L4 (24 Dec 2026); it was four
    r, = cards(SIL.KEY); assert r["status"] == "OPEN" and "Nothing has gone public since you started the pipeline on Tue 29 Dec" in r["text"]; plain(r["text"])
    assert len([m for m in live[1] if "gone public" in str(m)]) == 1
    err = record.with_name("red73.txt").read_text(encoding="utf-8").replace("\\", "/")
    named = re.findall(r'File "([^"]*?/(?:whatifs|tools)/[^"]+\.py)"', err); assert named and named[-1].endswith("whatifs/manage.py") and "KeyError: 'a cell'" in err      # what tools/repair.py reads: the file it mends
    skip = re.search(r'grep -qiE "([^"]+)"', open(os.path.join(ROOT, ".github", "workflows", "repair.yml"), encoding="utf-8").read().split("- name: Skip non-code failures")[1])[1]
    assert not re.search(skip.replace("\\b", r"\b"), err, re.I), "the repair job would read past it"
    assert _quiet_days((73 + 7 * 24 + 1,), record) == [73 + 7 * 24 + 1]      # a week later, still nothing: said again, red again

def test_24_a_silence_without_a_fault_of_the_code_is_red_too_and_no_repair_is_bought(live, setting, record):
    setting("RESUMED_AT", _z(T24)); assert _quiet_days((0, 97), record) == [97]
    err = record.with_name("red97.txt").read_text(encoding="utf-8"); assert "nothing went public" in err and "/whatifs/" not in err.replace("\\", "/")

def test_24_no_red_job_while_a_film_goes_out_or_in_a_pause(live, setting, record):
    setting("RESUMED_AT", _z(T24))
    for k in range(3):
        core.store().append("Specials", [{"ts": _z(T24 + 2 * k * D), "id": f"SH{k}", "kind": "short", "yt_id": f"V{k}", "status": "POSTED", "made": _z(T24 + 2 * k * D)}])
        core.store().append("Ladder", [{"ts": _z(T24 + 2 * k * D), "id": f"SH{k}", "yt_id": f"V{k}", "posted": _z(T24 + 2 * k * D), "state": "POSTED"}])
    assert _quiet_days((0, 97, 100), record) == []
    setting("PAUSED", "TRUE"); assert _quiet_days((400,), record) == []

def test_24_the_tick_s_job_turns_red_on_the_record_and_the_repair_bot_hears_it():
    y = lambda n: yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", n), encoding="utf-8"))
    red = next(s for s in y("pipeline.yml")["jobs"]["tick"]["steps"] if s.get("if") == "hashFiles('last_error.txt') != ''"); assert "exit 1" in red["run"] and "nothing went public" in red["run"]
    assert "Pipeline" in (y("repair.yml").get("on") or y("repair.yml")[True])["workflow_run"]["workflows"]

@pytest.mark.parametrize("door,said,word,do", [("google_short", lambda *a: DOOR.GOOGLE_LINE.format(left=0, need=1, url="-"), "Google", "Recharge Google"), ("youtube_refuses", lambda *a: "account suspended", "YouTube refuses our channel", "YouTube Studio")])
def test_24_the_card_names_the_door_the_tick_met_and_never_an_empty_list_of_topics(live, monkeypatch, record, door, said, word, do):
    """The stories need no topic from the older road's list; the doors shut the tick before the Short's job runs, so that job can note nothing."""
    from whatifs import silence as SIL
    _quiet_days((0,), record); monkeypatch.setattr(DOOR, door, said); _quiet_days((97,), record)
    r, = cards(SIL.KEY); assert word in r["text"] and do in r["text"] and "what-if topic" not in r["text"], r["text"]; plain(r["text"])
    assert word in NT.phone(r) and do in NT.phone(r)      # his phone shows the first lines: the reason, then what he can do


# ------------------------------------------------------------------ row 28: February keeps the count the money carries, once he said "no end"
JAN28, FEB1 = _utc(2026, 12, 28, 6), _utc(2027, 2, 1, 6)
MONEY = ("PUSH_MONEY", "PUSH_WROTE", "PUSH_SAVED", "MONTH_CAP_OVERRIDES", "BUDGET_ALL_IN_INR", "BUDGET_FLOOR_INR", "BUDGET_CEILING_INR", "GITHUB_MONTH_MOST_INR", "SHORTS_PER_MONTH", "SHORTS_PER_WEEK", "PUSH_MONTH_SHORTS", "PUSH_WEEK_SHORTS")

@pytest.fixture
def his_cells(live, setting):
    """The cells as they stand in his Sheet: the push on since December, his Rs 20,000 tap made, 12 a month in the plan's own cell, paused until his Resume. The older road: while every Short is a story no count ends a month and
    the card asks him nothing (board row 5: tests/test_monthcount_24dec.py)."""
    for k, v in (("STORY_ON", "FALSE"), ("PUSH_ON", "TRUE"), ("PUSH_OFFERED", "2026-12-14 A1"), ("PUSH_WROTE", "2026-12=6400,2027-01=9000"), ("PUSH_SAVED", ""), ("MONTH_CAP_OVERRIDES", "2026-12=15203"), ("BUDGET_ALL_IN_INR", "13500"), ("GITHUB_MONTH_MOST_INR", "250"),
                 ("BUDGET_FLOOR_INR", "13250"), ("BUDGET_CEILING_INR", "13250"), ("BUDGET_ALL_TAP_AT", "2026-12-20T10:00:00Z 20000"), ("SPLIT_ON", "TRUE"), ("PAUSED", "TRUE")): setting(k, v)

def _resume():
    from whatifs import dash
    with _at(JAN28): ok, said = dash.route("RESUME"); assert ok and said == "resumed"
    return cards("push|noend")

def test_28_his_tap_on_the_card_of_his_resume_keeps_the_count_in_february(his_cells):
    from whatifs import push as PU, makeup as MU, governor as G, dash
    card, = _resume(); t = card["text"]; plain(t); assert "31 Jan" in t and "12" in t and "money" in t and json.loads(card["buttons"])[0] == ["No end date", "PUSH NOEND"], t
    was = {k: core.S(k) for k in MONEY}
    with _at(JAN28): jan = MU.month_count("2027-01"); NT.answer(card["id"], "PUSH NOEND")
    assert core.S("PUSH_UNTIL") == "no end" and {k: core.S(k) for k in MONEY} == was, "his tap writes the word and no money cell"
    with _at(FEB1):
        MG.tick(); PU.daily(); assert core.S("PUSH_ON", bool) and PU.on() and PU.week_rate(FEB1) == 6 and MU.month_count("2027-02") >= jan > 12
        assert PU.winner_left() == 900 and PU.limit_all_in() is None and G.cap_inr() == 13250, "the winner's part goes on inside the month; no month limit but his own"
        said = [l for l in dash._plain_plan() if "push" in l.lower()]; assert said == ["The push runs with no end date: 6 Shorts a week, a winner followed daily."]
        assert "with no end date" in cards("push|on", "OPEN")[0]["text"] and {k: core.S(k) for k in MONEY} == was
    with _at(_utc(2028, 2, 1, 6)): PU.daily(); assert PU.on() and MU.month_count("2028-02") >= jan      # and for years

def test_28_without_his_tap_the_date_ends_it_as_the_card_said_and_an_empty_cell_is_no_word(his_cells, setting):
    from whatifs import push as PU, makeup as MU
    card, = _resume(); assert "12" in card["default_action"]
    with _at(_utc(2027, 1, 25, 6)): PU.daily(); PU.daily(); assert len(cards("push|noend")) == 2, "asked once more in the last week, not daily"
    with _at(FEB1): PU.daily(); assert not PU.on() and MU.month_count("2027-02") == 12 and core.S("PUSH_UNTIL") == "2027-01-31"
    setting("PUSH_ON", "TRUE"); setting("PUSH_UNTIL", "")
    with _at(FEB1): assert not PU.on(), "an empty date never means no end"

def test_28_he_may_let_it_end_and_is_not_asked_again_and_a_stop_ends_a_push_without_end(his_cells, setting):
    from whatifs import push as PU
    card, = _resume()
    with _at(JAN28): assert "31 Jan" in str(NT.answer(card["id"], "PUSH END"))
    with _at(_utc(2027, 1, 26, 6)): PU.daily(); assert len(cards("push|noend")) == 1 and core.S("PUSH_UNTIL") == "2027-01-31"
    setting("PUSH_UNTIL", "no end")
    with _at(FEB1): PU.stop("his Stop"); assert not PU.on() and PU.offer(FEB1) is None and not core.S("PUSH_ON", bool)


# ------------------------------------------------------------------ row 25: a judge's model is retired and nobody is there: one small proof, and films go on
JAN20 = _utc(2027, 1, 20, 6)
_READY = DOOR.judge_ready      # the door's own question (the fixture `live` answers it for the other rows)

@pytest.fixture
def judges(live, monkeypatch, tmp_path):
    """Both judges proven by their paid exams on the models in use; the door's own question is asked, not a stand-in. set_model moves one role to another model, as drift does."""
    from whatifs import filmjudge as FJ, models as M, stillsproof as SPF, judgejob as JJ, builds as BLD, stranger as ST
    monkeypatch.setattr(DOOR, "judge_ready", _READY)
    ids = {"gem_pro": "pro-a", "gem_flash": "flash-a"}; monkeypatch.setattr(M, "model", lambda role: ids.get(role))
    FJ.write_row("D", "pass", 6.5, {}, 0.0); SPF.write_row("pass", {}, 0.0)
    sent, seen = [], []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, inputs)) or True); monkeypatch.setattr(JJ, "can_look", lambda: False); monkeypatch.setattr(MG, "_gh", lambda path: {"workflow_runs": []})
    monkeypatch.setattr(ST, "small_copy", lambda p, out, seconds=None: open(out, "wb").write(b"x") and out); monkeypatch.setattr(FJ, "plant", lambda p, kind, out: open(out, "wb").write(b"x") and out); monkeypatch.setattr(FJ, "_duration", lambda p: 8.0)
    blind = set()
    def look(src, seconds=75, episode=None):
        core.cost("gem_pro", "gemini", 1, 0.02, episode); name = os.path.basename(str(src)); seen.append(name)
        return {"captions_ok": "text" not in name or "text" in blind, "ends_clean": "slate" not in name or "slate" in blind}
    def eyes(src, ep=""):
        bad = [os.path.basename(p) for p in src if "cheap" in p or "tee" in p]; seen.append(bad[0] if bad else "same"); no = bool(bad) and "stills" not in blind
        from whatifs import shorts2 as SH; return {"answers": {k: ("no" if no and k == "figure" else "yes") for k in SH.stills_asked()}, "remake": [], "inserts": []}
    monkeypatch.setattr(FJ, "look", look); monkeypatch.setattr(SPF, "look_of", eyes)
    return type("J", (), {"ids": ids, "sent": sent, "seen": seen, "blind": blind})

def _job():
    from whatifs import cli, smallproof as SMP
    SMP.run()

@pytest.mark.parametrize("role, new, looks", [("gem_pro", "pro-b", 3), ("gem_flash", "flash-b", 3)])
def test_25_a_model_swapped_gives_one_small_proof_and_the_door_opens(judges, role, new, looks):
    from whatifs import judgejob as JJ, drift as DR
    with _at(JAN20):
        assert DOOR.judge_ready("D")[0] and not JJ.start() and not judges.sent, "nothing is proven again while the paid exam stands"
        judges.ids[role] = new; ok, why = DOOR.judge_ready("D"); assert not ok and "changed" in why
        assert JJ.start() and judges.sent == [("special.yml", {"kind": "judge"})] and not JJ.start(), "one job, by the tick"
        _job(); assert len(judges.seen) == looks and DOOR.judge_ready("D")[0] and DOOR.judge_ready()[0]
        r, = [r for r in core.store().rows("Feature_Ledger") if r["feature"] == "small_proof"]; ev = json.loads(r["evidence"]); assert r["status"] == "pass" and ev["model"] == new and ev["rupees"] <= 60
        told, = [c for c in cards("judge_small")]; plain(told["text"]); assert "Nothing to do" in told["text"] and DR.proofs_on(role), "and no newer model moves it for nothing"
    with _at(JAN20 + 2 * D): assert not JJ.start(); _job(); assert len(judges.seen) == looks and len(judges.sent) == 1, "one proof a version"

def test_25_a_judge_that_misses_a_planted_fault_twice_stays_shut_and_he_gets_one_card(judges, setting):
    from whatifs import judgejob as JJ
    judges.ids["gem_pro"] = "pro-b"; judges.blind.add("slate")
    with _at(JAN20): assert JJ.start(); _job(); assert not DOOR.judge_ready("D")[0] and not cards("judge_small")
    with _at(JAN20 + H): assert not JJ.start()                                      # its second try is a day later: never the same hour
    with _at(JAN20 + 25 * H):
        assert JJ.start(); _job(); c, = cards("judge_small"); plain(c["text"]); assert json.loads(c["buttons"]) == [["Run the full check", "JUDGE FULL"]] and "600" in c["text"] and not DOOR.judge_ready("D")[0]
    with _at(JAN20 + 50 * H):
        assert not JJ.start(); judges.sent.clear(); NT.answer(c["id"], "JUDGE FULL"); assert judges.sent == [("calibrate.yml", {"form": "D", "mode": "door"})]
        judges.ids["gem_pro"] = "pro-c"; judges.blind.clear(); assert JJ.start(); _job(); assert DOOR.judge_ready("D")[0]      # the next model Google brings is tried by itself

def test_25_the_small_proof_never_stands_for_a_judge_whose_questions_changed_or_that_failed_its_exam(judges, monkeypatch, setting):
    from whatifs import filmjudge as FJ, judgejob as JJ, smallproof as SMP
    judges.ids["gem_pro"] = "pro-b"; _job(); assert DOOR.judge_ready("D")[0]
    was = FJ.QUESTION; monkeypatch.setattr(FJ, "QUESTION", was + " "); assert not DOOR.judge_ready("D")[0] and SMP.owed() == [] and not JJ.start()      # an engineer's change is his exam
    monkeypatch.setattr(FJ, "QUESTION", was); assert DOOR.judge_ready("D")[0]
    FJ.write_row("D", "fail", 0.0, {}, 0.0, "it chose wrong"); assert not DOOR.judge_ready("D")[0] and SMP.owed() == []                        # the paid exam always outranks it
    setting("PAUSED", "TRUE"); judges.ids["gem_flash"] = "flash-b"; assert not JJ.start(); n = len(judges.seen); _job(); assert len(judges.seen) == n, "nothing in a pause"

def test_25_never_past_rs_60_a_version_and_a_look_not_read_is_no_miss(judges, monkeypatch):
    from whatifs import filmjudge as FJ, smallproof as SMP
    judges.ids["gem_pro"] = "pro-b"; monkeypatch.setattr(FJ, "look", lambda *a, **k: None); _job(); assert SMP.owed() == ["gem_pro"] and SMP.tries("gem_pro")[-1]["status"] == "void"
    n = len(judges.seen); monkeypatch.setattr(FJ, "_worst_inr", lambda s: 61.0); _job(); assert len(judges.seen) == n and not DOOR.judge_ready("D")[0]

def test_25_a_story_is_not_held_by_the_topic_judge_it_never_asks(judges, monkeypatch, setting):
    from whatifs import topicgate as TPG
    monkeypatch.setattr(TPG, "proven", lambda: True); monkeypatch.setattr(TPG, "ready", lambda: (False, "the topic gate changed since its last calibration")); monkeypatch.setattr(DOOR, "google_short", lambda form=None: ""); monkeypatch.setattr(DOOR, "youtube_refuses", lambda: "")
    assert DOOR.may_start("short")[0]; setting("STORY_ON", "FALSE"); setting("SCENE_FELT_OK", "TRUE"); assert not DOOR.may_start("short")[0]


# ------------------------------------------------------------------ row 27: one card on the 1st holds all that needs him; no answer lowers the count, never to 0
def _jan(day, hour=6): return _utc(2027, 1, 1, hour) + (day - 1) * D

@pytest.fixture
def month1(live, setting):
    """His cells on 1 January: the Ultra credit claimed in December and not proven this month, fal nearly empty, Google's balance never told, a sign-in that ends on the 20th."""
    rate = core.S("USD_INR", float)
    for k, v in (("GOOGLE_CREDIT_MONTH_INR", "4680"), ("GEMINI_FUNDED_USD", "0"), ("FAL_FUNDED_USD", "30"), ("ANTHROPIC_FUNDED_USD", "900"), ("SCENE_FELT_OK", "TRUE")): setting(k, v)
    core.store().append("Owner_Actions", [{"id": "OLDCLAIM", "kind": "google_credit", "status": "ANSWERED", "created": _z(_utc(2026, 12, 20)), "answered_at": _z(_utc(2026, 12, 20)), "dedupe_key": "google_credit"}])
    core.store().append("Cost_Log", [{"ts": _z(_utc(2026, 12, 20 + k)), "provider": "fal", "item": "clip", "role": "x", "inr": 2.6 * rate, "units": 1} for k in range(11)])
    core.store().append("Expiry_Calendar", [{"item": "The YouTube sign-in", "expires": "2027-01-20"}]); core.refresh_spend()

def test_27_one_card_on_the_first_holds_all_that_needs_him_and_comes_once_more(month1):
    from whatifs.org import finance as FIN
    with _at(_utc(2026, 12, 29, 6)): assert not FIN.month_card(), "a month is asked about at its start"
    with _at(_jan(1)):
        assert FIN.month_card() and not FIN.month_card(); c, = cards("month_card"); t = c["text"]; plain(re.sub(r"https?://\S+", "", t))
        assert t.startswith("January needs 4 things from you") and all(w in t for w in ("fal", "Google", "Ultra credit", "The YouTube sign-in", "20 Jan", "only fewer")), t
        assert [b[1] for b in json.loads(c["buttons"])] == ["GPROOF YES", "GPROOF NO"] and "January needs" in NT.phone(c) and "only fewer" in NT.phone(c)
    with _at(_jan(2)): assert not FIN.month_card()
    with _at(_jan(3, 7)): assert FIN.month_card() and [r["status"] for r in cards("month_card")][1:] == ["OPEN"] and len(cards("month_card", "OPEN")) == 1
    with _at(_jan(6)): assert not FIN.month_card() and not FIN.google_proof_card() and not cards("google_proof"), "twice, and no second card asks the same"

def test_27_his_one_tap_ends_it_and_counts_the_credit_and_nothing_to_do_is_no_card(month1, setting):
    from whatifs.org import finance as FIN
    with _at(_jan(1)):
        FIN.month_card(); c, = cards("month_card"); assert "January" in str(NT.answer(c["id"], "GPROOF YES", who="dash")) and FIN.google_credit_inr() == 4680
    with _at(_jan(4)): assert not FIN.month_card()
    with _at(_utc(2027, 2, 1, 6)): setting("PAUSED", "TRUE"); assert not FIN.month_card(); setting("PAUSED", "FALSE")
    for k, v in (("GOOGLE_CREDIT_MONTH_INR", "0"), ("GEMINI_FUNDED_USD", "900"), ("FAL_FUNDED_USD", "900")): setting(k, v)
    core.refresh_spend()
    with _at(_utc(2027, 2, 1, 6)): assert not FIN.month_card(), "nothing needs him: no card"

def test_27_no_tap_at_all_and_shorts_are_made_all_month(month1, setting, monkeypatch):
    from whatifs import makeup as MU, steward as STW
    from whatifs.org import finance as FIN
    monkeypatch.setattr(DOOR, "youtube_refuses", lambda: "")
    for day in range(1, 32):
        with _at(_jan(day)): FIN.month_card(); assert DOOR.may_start("short") == (True, "ready") and FIN.google_credit_inr() == 0 and MU.month_count("2027-01") > 0, day
    with _at(_utc(2027, 2, 1, 6)):                                                 # an amount he told once and that the count has used up: he is asked, and after two days without an answer Google's own word decides
        setting("GEMINI_FUNDED_USD", "0.01"); ok, why = DOOR.may_start("short"); assert not ok and why.startswith(DOOR.GOOGLE_WHY) and len(cards(DOOR.GOOGLE_KEY)) == 1
    with _at(_utc(2027, 2, 3, 7)): assert DOOR.may_start("short")[0]
    with _at(_utc(2027, 2, 5, 6)):
        STW.tell_account("google", "Gemini 402: payment required"); assert not DOOR.may_start("short")[0]                                        # Google itself refuses: a Short would be paid for and never judged
        STW.account_ok("google"); assert DOOR.may_start("short")[0]; STW.tell_account("google", "Gemini 402: payment required")
    with _at(_utc(2027, 2, 6, 7)): assert DOOR.may_start("short")[0], "it is tried again a day later, whatever he did"

def test_27_the_daily_job_sends_it(live, monkeypatch):
    import inspect
    src = inspect.getsource(MG.learn); assert "FIN9.month_card()" in src and src.index("FIN9.month_card()") < src.index("FIN9.google_proof_card()")


# ------------------------------------------------------------------ row 26: "who stayed" has a reader without Studio, and three films in a row that nobody was shown rest the posting
T26 = _utc(2027, 1, 20, 6)

def _seen(i, feed, total=None, covered=4, days=None):
    """One story Short of ours, public on day i of January: feed = the Shorts feed's views (None = YouTube gives no such row), total = its public count at day 3."""
    core.store().append("Specials", [{"id": f"SH{i}", "kind": "short", "slate": "story:x", "title": f"Film {i}", "status": "POSTED", "made": _z(_jan(1)), "sec": "30"}])
    core.store().append("Lifetime", [{"yt_id": f"yt{i}", "video_key": f"SH{i}", "kind": "short", "published": _z(_jan(i, 10)), "covered": covered, "days": json.dumps(days or []),
                                      "sources": json.dumps({} if feed is None else {"SHORTS": [[0, feed, 0]]}), "marks": json.dumps({"3": [3.1, feed if total is None else total]}) if covered > 1 else "{}"}])

def test_26_three_in_a_row_rest_the_posting_with_one_card_and_it_goes_on_by_itself(live, setting):
    from whatifs import storycold as COLD
    setting("STORY_REST_DAYS", "14")      # shipped since row A7: 3 (tests/test_posting_24dec.py)
    for i, (f, n) in enumerate(((1600, None), (40, None), (None, 12), (99, 140)), 1): _seen(i, f, n)
    with _at(T26): assert COLD.rest()
    with _at(T26 + 5 * D): assert not COLD.rest() and not COLD.tell(), "one card, never a second line about the same films"
    c, = cards("posting_rest"); t = c["text"]; plain(t); assert "Wed 3 Feb" in t and "still made" in t and "Recommended: do nothing" in t and "goes on by itself" in c["default_action"], t
    assert [b[1] for b in json.loads(c["buttons"])] == ["REST END"] and "3 Feb" in NT.phone(c) and "do nothing" in NT.phone(c) and all(len(s) <= 160 for s in NT.sentences(t))
    with _at(T26 + 13 * D): assert COLD.resting() and cards("posting_rest", "OPEN")
    with _at(T26 + 14 * D + H): assert not COLD.resting() and not COLD.rest() and not cards("posting_rest", "OPEN") and not core.S("POSTING_RESTS_UNTIL"), "over, and the same three films rest it no second time"
    for i in (35, 36, 37): _seen(i, 10)      # sent after it (3 to 5 February)
    with _at(T26 + 20 * D): assert COLD.rest()
    c, = cards("posting_rest", "OPEN"); t = c["text"]; plain(t.replace("G_REFRESH_YT", "").replace("YT_CHANNEL_MARK", "").replace("YT_CHANNEL_OURS", ""))
    assert "Recommended: a fresh channel" in t and "20 minutes" in t and "Google Sign-in (one time)" in t and "if you do nothing, posting goes on" in t and len(t) <= 1500, t

@pytest.mark.parametrize("feeds", [(40, 40), (40, 40, 100), (40, 1600, 40, 40), (40, 40, None)])
def test_26_two_or_one_that_was_shown_or_a_film_youtube_says_nothing_of_rest_nothing(live, feeds):
    from whatifs import storycold as COLD
    for i, f in enumerate(feeds, 1): _seen(i, f, 400 if f is None else None)
    _seen(9, 0, covered=1); assert not COLD.rest(T26) and not cards("posting_rest")

def test_26_not_in_his_pause_and_nought_days_is_off(live, setting):
    from whatifs import storycold as COLD
    for i in (1, 2, 3): _seen(i, 40)
    setting("STORY_REST_DAYS", "0"); assert not COLD.rest(T26); setting("STORY_REST_DAYS", "14"); setting("PAUSED", "TRUE"); assert not COLD.rest(T26); setting("PAUSED", "FALSE"); assert COLD.rest(T26)

def test_26_a_finished_short_waits_out_the_rest_and_his_tap_ends_it(live, monkeypatch, setting):
    from whatifs import launch as LA, release as REL, storycold as COLD
    from tests.test_v12_release import NOW, _count, _row, _shipped_cells, _short
    monkeypatch.setattr(DOOR, "LEGACY", True); _shipped_cells(setting); setting("STORY_ON", "FALSE"); monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); n = _count(monkeypatch)
    with _at(NOW):
        setting("POSTING_RESTS_UNTIL", _z(NOW + 3 * D)); _short(monkeypatch, setting, "SHREST"); r = _row("SHREST"); assert not r["yt_id"] and n["youtube"] == 0 and r["status"].startswith("UPLOAD_WAITING (posting rests until"), r["status"]
        REL.settle(NOW + 2 * D); assert n["youtube"] == 0
        assert "again" in COLD.end_rest(None, "REST END") and not COLD.resting(NOW); REL.settle(NOW + H); assert _row("SHREST")["yt_id"] and n["youtube"] == 1

def test_26_the_silent_stop_says_nothing_of_a_rest_and_the_makers_go_on(live, setting):
    from whatifs import silence as SIL
    setting("RESUMED_AT", _z(T26)); setting("SCENE_FELT_OK", "TRUE"); setting("GEMINI_FUNDED_USD", "900")
    with _at(T26): SIL.tick()
    setting("POSTING_RESTS_UNTIL", _z(T26 + 14 * D))
    for d in (5, 9, 13):
        with _at(T26 + d * D): assert SIL.tick() == "quiet" and DOOR.may_start("short")[0]
    with _at(T26 + 15 * D): SIL.tick(); assert not cards(SIL.KEY)
    with _at(T26 + 20 * D): assert SIL.tick() == "sent"

def test_26_who_stayed_is_read_once_a_share_may_be_read_and_is_named_a_stand_in(live, monkeypatch):
    from whatifs import brain as BR, digests as DG, lifetime as LIFE
    asked = []; monkeypatch.setattr(LIFE, "_points", lambda y, t, sec, turn, now: asked.append((y, sec)) or {"3": 71.4})
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: [{"i": 0, "views": 500 if y == "yt11" else 40, "engaged": 310 if y == "yt11" else 30, "avp": 80, "shares": 0, "subs": 0}])
    for i in (11, 12): _seen(i, 0); core.store().update("Lifetime", "yt_id", f"yt{i}", {"covered": "", "sources": "", "marks": "{}"})
    for r in core.store().rows("Lifetime"): core.store().update("Lifetime", "yt_id", r["yt_id"], LIFE._read(r, {}, core.parse_iso(r["published"]), _jan(15), core.store().rows("Lifetime")))
    a, b = core.store().rows("Lifetime"); assert asked == [("yt11", 30.0)] and LIFE.standin(a) == {"glance": 62, "at3": 71} and LIFE.standin(b) == {}, "a share of 40 views is never read"
    line, = [x for x in DG.own_lines(_jan(17)) if "stand-in" in x]; plain(line); assert "Film 11" in line and "62 of 100" in line and "71 of 100" in line and "Film 12" not in line and "Studio" in line
    assert not [x for x in DG.own_lines(_utc(2027, 2, 17)) if "stand-in" in x], "only the newest films are said"

def test_26_the_curve_is_asked_of_youtube_itself_and_read_at_second_three(monkeypatch):
    import requests
    from whatifs import lifetime as LIFE, publish as PUB
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); sent = []; ans = {"rows": [[0.01, 1.2], [0.05, 1.0], [0.1, 0.9], [0.5, 0.4]]}
    monkeypatch.setattr(requests, "get", lambda url, **kw: sent.append(kw["params"]) or type("R", (), {"json": lambda s: ans})())
    assert LIFE._points("v", _jan(1), 30.0, 0, _jan(9))["3"] == 75.0 and sent[0]["metrics"] == "audienceWatchRatio" and sent[0]["dimensions"] == "elapsedVideoTimeRatio" and sent[0]["filters"] == "video==v"
    ans = {"error": {}}; assert LIFE._points("v", _jan(1), 30.0, 0, _jan(9)) == {}; ans = {"rows": []}; assert LIFE._points("v", _jan(1), 30.0, 0, _jan(9)) == {} == LIFE._points("v", _jan(1), 0.0, 0, _jan(9))

def test_26_the_tick_asks_it_after_the_numbers_and_before_his_line():
    import inspect
    src = inspect.getsource(MG.tick); assert src.index("LIFE.tick()") < src.index("COLDS.rest()") < src.index("COLDS.tell()")


# ------------------------------------------------------------------ row 29: the plan's turning points are read by the pipeline
T29 = _utc(2027, 1, 25, 6)

@pytest.fixture
def form_b(monkeypatch):
    from whatifs import storyshort as ST
    monkeypatch.setattr(ST, "FORM_B", "THE SECOND FORM", raising=False)      # its text is the desk's (row 47)

def _turns(t):
    from whatifs import turns as TURN
    with _at(t): return TURN.daily()

def test_29_five_tried_and_none_that_passed_turn_the_form_once(live, form_b, setting):
    for i, f in enumerate((400, 1200, 50, 700, 1400), 1): _seen(i, f)
    assert not _turns(T29) and core.S("STORY_FORM") == "A", "the third was shown to almost nobody: four were tried"
    _seen(6, 300); assert _turns(T29) == ["form"] and core.S("STORY_FORM") == "B"; c, = cards("plan_turn"); plain(c["text"]); assert "1,400" in c["text"] and "one thing, one place" in c["text"] and "nothing" in c["text"].lower()
    setting("STORY_FORM", "A"); assert not _turns(T29 + D) and core.S("STORY_FORM") == "A", "his or the desk's word stands until five new films say the same"

@pytest.mark.parametrize("feeds", [(400, 1200, 700, 1600, 300), (400, 1200, 700, 300)])
def test_29_one_that_passed_or_fewer_than_five_turn_nothing(live, form_b, feeds):
    for i, f in enumerate(feeds, 1): _seen(i, f)
    assert not _turns(T29) and core.S("STORY_FORM") == "A" and not cards("plan_turn")

def test_29_without_a_second_text_nothing_is_said_to_have_turned(live, monkeypatch):
    from whatifs import storyshort as ST
    monkeypatch.delattr(ST, "FORM_B", raising=False)
    for i in range(1, 6): _seen(i, 400)
    assert not _turns(T29) and core.S("STORY_FORM") == "A" and not cards("plan_turn")

def test_29_ten_in_a_row_that_were_left_take_another_well_too(live):
    from whatifs import storycold as COLD, storyshort as ST
    from tests.test_follow1_cold import film
    for i in range(9): film(f"SH{i}", 300, i=i, well=("SAVING", "LOVE")[i % 2])
    assert not COLD.plan()["well"] and _turns(T29) == ["form"]; film("SH9", 300, i=9, well="LOVE")
    p = COLD.plan(); assert p["left"] == 10 and p["opens"] and p["well"] in ST.WELLS and p["well"] not in ("SAVING", "LOVE") and p["wells"] == ("LOVE", "SAVING") and f"from the well {p['well']}" in ST.ask_words()
    assert not COLD.plan({"after": "SH3"})["well"], "a hit's follow-up keeps the hit's own feeling"
    assert _turns(T29) == ["well"] and not _turns(T29 + D); c, = cards("plan_turn|well"); plain(c["text"]); assert "Ten Shorts in a row" in c["text"]

def _long(i, views, day=1):
    core.store().append("Lifetime", [{"yt_id": f"ytL{i}", "video_key": f"L{i}", "kind": "long", "published": _z(_jan(day)), "covered": 14, "days": "[]", "sources": "{}", "marks": json.dumps({"14": [14.1, views]})}])

def test_29_four_long_films_that_stayed_small_leave_one_a_month(live, setting):
    from whatifs import governor as G
    setting("STANDARD_MAX_LONG_PER_MONTH", "2"); [_long(i, 900 * i, day=i) for i in range(1, 4)]; _long(4, 9000, day=14)
    assert not _turns(T29) and G.max_long_videos() == 2, "the fourth has had eleven days"
    assert _turns(T29 + 4 * D) == ["long"] and G.max_long_videos() == 1; c, = cards("plan_turn"); plain(c["text"]); assert "one long video a month" in c["text"] and "9,000" in c["text"]
    setting("STANDARD_MAX_LONG_PER_MONTH", "2"); assert not _turns(T29 + 5 * D) and G.max_long_videos() == 2, "the same four turn it once"

def test_29_one_long_film_at_ten_thousand_turns_nothing(live, setting):
    from whatifs import governor as G
    setting("STANDARD_MAX_LONG_PER_MONTH", "2"); [_long(i, 10000 if i == 2 else 100) for i in range(4)]; assert not _turns(T29) and G.max_long_videos() == 2

JUL = _utc(2027, 7, 1, 6)
def _subs(n, day="2027-07-01"): core.store().append("Scoreboard", [{"date": day, "subs": n, "hours": 10, "shorts_90": 100}])

def test_29_on_the_first_of_july_one_card_and_his_tap_alone_halves_the_money(live, setting):
    from whatifs import governor as G
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"): setting(k, "13250")
    setting("BUDGET_ALL_IN_INR", "13500"); setting("GITHUB_MONTH_MOST_INR", "250"); _seen(1, 90000); _subs("", "2027-06-30")
    assert not _turns(JUL - D) and not _turns(JUL), "no reading of the subscribers is not a small number of them"
    _subs(120)
    with _at(JUL): was = G.limit_inr()
    assert _turns(JUL) == ["half"]; c, = cards("half_year"); t = c["text"]; plain(t); assert "120 subscribers" in t and "Recommended: halve" in t and "another subject" in t and "nothing changes" in c["default_action"] and all(len(s) <= 160 for s in NT.sentences(t)), t
    assert core.S("BUDGET_CEILING_INR") == "13250" and not _turns(JUL + D) and not _turns(JUL + 40 * D)
    verb = json.loads(c["buttons"])[0][1]; assert verb == f"BUDGETSET {round(was / 2)}"
    with _at(JUL + H): NT.answer(c["id"], verb, who="dash"); assert G.limit_inr() == round(was / 2)

@pytest.mark.parametrize("subs,views", [(500, 90000), (120, 100000)])
def test_29_a_channel_that_lives_is_not_asked_in_july(live, subs, views): _seen(1, views); _subs(subs); assert not _turns(JUL) and not cards("half_year")

def test_29_nothing_turns_in_his_pause_and_the_daily_job_asks(live, form_b, setting):
    import inspect
    for i in range(1, 6): _seen(i, 400)
    setting("PAUSED", "TRUE"); assert not _turns(T29) and core.S("STORY_FORM") == "A"; assert "TURN.daily()" in inspect.getsource(MG.learn)

def test_29_the_card_to_apply_asks_for_one_look_as_a_reviewer(live, setting):
    from whatifs import scoreboard as SB
    setting("STRATEGY_ON", "TRUE")
    bar = SB.bars(JUL); _subs(int(bar["subs"]) + 1); core.store().update("Scoreboard", "date", "2027-07-01", {"hours": int(bar["hours"]) + 1})
    with _at(JUL): assert SB.apply_now()
    assert any("newest 15" in r["text"] for r in core.store().rows("Owner_Actions") if r["kind"] == "ypp_tier")
