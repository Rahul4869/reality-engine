"""JOB 62 part 6 as ruled on 25 Dec 2026: the same check stopped three films (or three stories) in a row = an ALARM. Nothing it stops ever goes out: no check becomes a note. The case goes to the
repair road once, and one card says so in plain words, until that check passes again. Fake mode, no keys, no money."""
import datetime as dt, inspect, os, re
import pytest, yaml
from whatifs import badrule as BR, builds as BLD, core, notify as NT, storyrun as RUN, storyshort as ST

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SILENT, SILLY = "3 of its 3 lines are missing from the finished file: 'Your'", "the film has a blue pixel in its corner"

@pytest.fixture
def road(monkeypatch, tmp_path):
    """A job whose end the Repair Bot reads, with a repair that can start: the case it finds, or ""."""
    p = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(p)); monkeypatch.setattr(BLD, "repair_shut", lambda films=False: ("", "", False))
    return lambda: p.read_text(encoding="utf-8") if p.exists() else ""

def _film(ep, sound="", picture=""): return RUN.gate(ep, "short_file", [("story_film", picture, "48 s, 12 cuts", "a finished film that is whole"), ("story_sound", sound, "-14 LUFS", "its voices are heard")])["ok"]
def _cards(all_=False): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith(BR.KEY) and (all_ or r.get("status") in ("OPEN", "QUEUED"))]
def _story(title, *bad): return [c for c, _w in ST._stops([(c, f"{c} is wrong") for c in bad], {"title": title}, "SH1")]

def test_silent_films_stay_held_the_fourth_too_with_one_case_and_one_card(road):
    assert not _film("SH1", SILENT) and not _film("SH2", SILENT) and not road() and not _cards()
    assert not _film("SH3", SILENT); case = road(); card, = _cards()
    assert all(x in case for x in ("SH1", "SH2", "SH3", "story_sound", SILENT)) and "never loosen" in case and not BR.OUTSIDE.search(case) and not core.machine_fault(case)      # nothing in it makes repair.yml pass it over
    assert card["text"].startswith("Three finished films in a row were stopped by the same check: the sound of the finished film") and "None of them went public. The pipeline is repairing it." in card["text"]
    os.remove(os.environ["WI_CRASH_FILE"])
    assert [_film(f"SH{n}", SILENT) for n in (4, 5, 6)] == [False] * 3 and not road() and len(_cards(True)) == 1      # held for ever, told and handed over once
    assert not [r for r in core.store().rows("Feature_Ledger") if r["feature"] == "story_sound" and r["status"] != "FAIL"]

def test_a_good_film_ends_it_and_the_next_three_are_a_new_case(road):
    for n in (1, 2): _film(f"SH{n}", SILENT)
    assert _film("SH3") and not _film("SH4", SILENT) and not _film("SH5", SILENT) and not _cards() and not _film("SH6", SILENT) and len(_cards()) == 1
    os.remove(os.environ["WI_CRASH_FILE"]); assert _film("SH7") and not _cards()                  # the card closes by itself
    for n in (8, 9, 10): _film(f"SH{n}", SILENT)
    assert road() and len(_cards()) == 1

def test_a_planted_senseless_check_stops_films_and_the_case_names_its_code(road):
    assert [_film(f"SH{d}", picture=SILLY if d >= 3 else "") for d in range(1, 9)] == [True, True] + [False] * 6
    case = road(); assert SILLY in case and "story_film" in case and len(_cards()) == 1
    rel = re.findall(r'File "([^"]*?/(?:whatifs|tools)/[^"]+\.py)"', case)[-1]; assert rel.endswith("/whatifs/storyrun.py") and ", in seen" in case      # as tools/repair.py finds the file to mend

def test_the_same_film_checked_twice_is_one_film(road):
    for _n in range(4): _film("SH1", SILENT)
    assert not _cards() and not _film("SH2", SILENT) and not _cards() and not _film("SH3", SILENT) and _cards()

def test_a_story_that_passes_does_not_clear_three_silent_films(road):
    for n in (1, 2): _film(f"SH{n}", SILENT); assert _story(f"S{n}") == []
    _film("SH3", SILENT); assert len(_cards()) == 1 and _story("S3") == [] and len(_cards()) == 1
    os.remove(os.environ["WI_CRASH_FILE"])      # the next job
    for n in range(3): assert _story(f"T{n}", "unsafe") == ["unsafe"]
    assert len(_cards()) == 2 and any(r["text"].startswith("Three new stories in a row were stopped by the same check: whether it is safe") and "None of them is filmed." in r["text"] for r in _cards())
    assert _story("S4") == [] and [r["dedupe_key"] for r in _cards()] == [BR.KEY + "film|story_sound"]

def test_told_before_is_counted_and_nothing_else(road):
    assert [_story(f"S{n}", "again") for n in range(5)] == [["again"]] * 5 and not _cards() and not road()

@pytest.mark.parametrize("shut, says", [(("the week's 3 repairs are used", "Give this card to a coding assistant", False), "Nobody repairs it yet: the week's 3 repairs are used. Give this card to a coding assistant."),
                                        (("this month's money for repairs is used up", "Its own card lets you start it sooner", True), "Its repair waits for the 1st: this month's money for repairs is used up. Its own card lets you start it sooner.")])
def test_a_repair_that_cannot_start_says_what_he_is_needed_for(road, monkeypatch, shut, says):
    monkeypatch.setattr(BLD, "repair_shut", lambda films=False: shut)
    for n in (1, 2, 3): _film(f"SH{n}", SILENT)
    card, = _cards(); assert says in card["text"] and "is repairing it" not in card["text"] and NT.stand(card)[3] and bool(road()) == shut[2]      # what waits for the 1st is handed over now, and kept there
    monkeypatch.setattr(BLD, "repair_shut", lambda films=False: ("", "", False)); _film("SH4", SILENT); card, = _cards()
    assert road() and (shut[2] or "The pipeline is repairing it." in card["text"])                 # a road that opens later gets the case at the next stop

def test_what_came_from_outside_is_no_repair_of_the_code(road):
    for n in (1, 2, 3): _film(f"SH{n}", "its sound could not be measured (Command 'ffmpeg' timed out after 120 seconds)")
    card, = _cards(); assert not road() and "Nothing for you to do yet" in card["text"] and not NT.stand(card)[3]
    y = open(os.path.join(ROOT, ".github", "workflows", "repair.yml"), encoding="utf-8").read(); assert f'grep -qiE "{BR.OUTSIDE.pattern}"' in y      # the very words repair.yml passes over

def test_a_crash_of_the_same_job_keeps_its_own_record(road):
    for n in (1, 2): _film(f"SH{n}", SILENT)
    with open(os.environ["WI_CRASH_FILE"], "w", encoding="utf-8") as f: f.write("a crash")
    _film("SH3", SILENT); assert road() == "a crash" and not _cards()
    os.remove(os.environ["WI_CRASH_FILE"]); _film("SH4", SILENT); assert "story_sound" in road() and _cards()

def test_when_a_repair_would_not_start(setting, monkeypatch):
    from whatifs import governor as G, machine_time as MT, manage, unwatched as UNW
    monkeypatch.setattr(manage, "paused", lambda *a: False); monkeypatch.setattr(MT, "room", lambda *a, **k: (True, "")); monkeypatch.setattr(BLD, "est_inr", lambda: 100.0); monkeypatch.setattr(UNW, "claude_empty", lambda *a: False)
    monkeypatch.setattr(G, "build_room_inr", lambda **k: 500.0); assert BLD.repair_shut(True) == ("", "", False)
    monkeypatch.setattr(G, "build_room_inr", lambda **k: 50.0); monkeypatch.setattr(BLD, "_month_room", lambda i: 500.0 if i["spec"].startswith(BLD.STOPS_FILMS) else 0.0)
    assert BLD.repair_shut(True)[0] == "" and BLD.repair_shut(False)[2] is True
    monkeypatch.setattr(UNW, "claude_empty", lambda *a: True); assert "Claude" in BLD.repair_shut(True)[0]; monkeypatch.setattr(UNW, "claude_empty", lambda *a: False)
    monkeypatch.setattr(manage, "paused", lambda *a: True); assert "paused" in BLD.repair_shut(True)[0]; monkeypatch.setattr(manage, "paused", lambda *a: False)
    setting("MAX_REPAIRS_PER_WEEK", "0"); assert "switched off" in BLD.repair_shut(True)[0] and not BLD.repair_shut(True)[2]
    setting("MAX_REPAIRS_PER_WEEK", "1"); core.store().append("Run_Log", [{"ts": core.iso(), "message": "repair attempt sigx whatifs/a.py"}]); assert "are used" in BLD.repair_shut(True)[0]

def test_no_dead_road_stays_and_each_job_that_stops_ends_red():
    assert not [n for n in ("is_note", "notes", "week_line", "looked", "register", "KIND") if hasattr(BR, n)] and "bad_rule" not in NT.KINDS and "NOTE" not in inspect.getsource(RUN.gate)
    for f, job in (("special.yml", "special"), ("preprod.yml", "preprod")):
        steps = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", f), encoding="utf-8"))["jobs"][job]["steps"]; i = next(i for i, s in enumerate(steps) if s.get("if") == "hashFiles('last_error.txt') != ''")
        assert "exit 1" in steps[i]["run"] and [s for s in steps[i + 1:] if s.get("if") == "failure()"], f

def test_a_fault_that_had_its_repair_and_came_back_is_not_said_to_be_in_repair(road, monkeypatch):
    for n in (1, 2, 3): _film(f"SH{n}", SILENT)
    case = road(); assert "The pipeline is repairing it." in _cards()[0]["text"]; os.remove(os.environ["WI_CRASH_FILE"])
    core.store().append("Run_Log", [{"ts": core.iso(core.now_utc() - dt.timedelta(days=d)), "message": f"repair attempt {BLD.fault_sig(case)} whatifs/storysound.py"} for d in (60, 40, 20)]); assert _film("SH4") and not _cards()
    for n in (5, 6, 7): _film(f"SH{n}", SILENT)
    c, = _cards(); assert "It was repaired three times in 90 days and came back; a repair by itself does not start again. You are needed: give this card to a coding assistant" in c["text"] and "is repairing it" not in c["text"] and not road()
