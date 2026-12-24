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
def record(monkeypatch, tmp_path):
    f = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(f)); return f

def _quiet_days(hours, record):
    """Whole ticks at these hours after his Resume; returns the hours at which the tick's job turned red (the record is there; each job starts without one)."""
    red = []
    for h in hours:
        with _at(T24 + h * H): MG.tick()
        if record.exists(): red.append(h); record.rename(record.with_name(f"red{h}.txt"))
    return red

def test_24_four_silent_days_are_one_message_and_one_red_job_that_names_the_fault(live, setting, monkeypatch, record):
    from whatifs import silence as SIL
    setting("RESUMED_AT", _z(T24)); monkeypatch.setattr(SH2, "due", lambda *a, **k: {}["a cell"])      # a fault of the code inside a wrapped step: today one WARN line in a green job
    assert _quiet_days((0, 30, 60, 95, 97, 98, 120, 160), record) == [97]
    r, = cards(SIL.KEY); assert r["status"] == "OPEN" and "Nothing has gone public since you started the pipeline on Tue 29 Dec" in r["text"]; plain(r["text"])
    assert len([m for m in live[1] if "gone public" in str(m)]) == 1
    err = record.with_name("red97.txt").read_text(encoding="utf-8").replace("\\", "/")
    named = re.findall(r'File "([^"]*?/(?:whatifs|tools)/[^"]+\.py)"', err); assert named and named[-1].endswith("whatifs/manage.py") and "KeyError: 'a cell'" in err      # what tools/repair.py reads: the file it mends
    skip = re.search(r'grep -qiE "([^"]+)"', open(os.path.join(ROOT, ".github", "workflows", "repair.yml"), encoding="utf-8").read().split("- name: Skip non-code failures")[1])[1]
    assert not re.search(skip.replace("\\b", r"\b"), err, re.I), "the repair job would read past it"
    assert _quiet_days((97 + 7 * 24 + 1,), record) == [97 + 7 * 24 + 1]      # a week later, still nothing: said again, red again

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
    """The cells as they stand in his Sheet: the push on since December, his Rs 20,000 tap made, 12 a month in the plan's own cell, paused until his Resume."""
    for k, v in (("PUSH_ON", "TRUE"), ("PUSH_OFFERED", "2026-12-14 A1"), ("PUSH_WROTE", "2026-12=6400,2027-01=9000"), ("PUSH_SAVED", ""), ("MONTH_CAP_OVERRIDES", "2026-12=15203"), ("BUDGET_ALL_IN_INR", "13500"), ("GITHUB_MONTH_MOST_INR", "250"),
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
