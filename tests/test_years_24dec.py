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
