"""Job 99 (1 Jan 2027): a green, clean repair of a file that makes the films (tools/repair.py LIST_B) may go in by itself after REPAIR_FILM_FILES_H hours, written but shipped at 0;
and the bot's own last merge is taken back once when a job then breaks twice in a function it changed. A stand-in GitHub (tests/test_job63_repairs.py), no keys, no network."""
import datetime as dt, json, os, pathlib
import pytest
from whatifs import core, builds as BLD, takeback as TB
from tools import repair as RP
from tests.test_job63_repairs import Hub, _f, _rows, _cards, _in, SIG, REF, ATTEMPT, ROOT, GOOD, BAD

B_MEND = _f("whatifs/paintcut.py", "@@ -32,1 +32,1 @@\n-def _clamp(v, lo, hi): return max(lo, min(hi, v))\n+def _clamp(v, lo, hi): return min(hi, max(lo, v))")
A_MEND = _f("whatifs/paintfilm.py", "@@ -44,1 +44,1 @@\n-    return isinstance(painted, dict)\n+    return isinstance(painted, (dict,))")
B_NUMBER = _f("whatifs/paintcut.py", "@@ -11,1 +11,1 @@\n-W, H, FPS = 1080, 1920, 30\n+W, H, FPS = 1080, 1920, 25")
B_OLD_TEST = [B_MEND, _f("tests/test_repair_yes_24dec.py", "@@ -1,1 +1,1 @@\n-\"\"\"x\"\"\"\n+\"\"\"y\"\"\"")]


@pytest.fixture
def hub(setting, monkeypatch):
    from whatifs import repairread as RR
    h = Hub(); setting("QUIET_HOURS_IST", "00:00-00:00"); setting("TWO_SCREENS_ON", "TRUE"); setting("AUTO_MERGE_REPAIRS", "TRUE"); setting("REPAIR_READ_ON", "TRUE"); real = BLD.merge_pr
    monkeypatch.setattr(BLD, "pr_state", h.state); monkeypatch.setattr(BLD, "pr_files", h.files); monkeypatch.setitem(BLD.FAKE_GH, "pulls", h.pulls)
    h.read = []; monkeypatch.setattr(RR, "read", lambda n, files, sig, now, head=None: (h.read.append(n) or ("ok", "")))
    def merge(n, why="owner"):
        ok, msg = real(n, why)
        if ok: h.merged.append((str(n), h.head))
        return ok, msg
    monkeypatch.setattr(BLD, "merge_pr", merge); h.pull(63); core.log(f"{ATTEMPT}{SIG} whatifs/paintcut.py"); core.flush_log(); return h


def _start(hub, diff):
    hub.diffs = {"h1": diff}; BLD.build_ready("63", "repair", REF); BLD.sweep(); BLD.sweep()


def test_the_lists_each_name_of_protected_once_and_list_b_buys_nothing():
    assert set(RP.LIST_A) | set(RP.LIST_B) == set(RP.PROTECTED) and not set(RP.LIST_A) & set(RP.LIST_B)
    assert all(RP.film_file(p) for p in RP.LIST_B), [p for p in RP.LIST_B if not RP.film_file(p)]
    assert not RP.film_file("whatifs/paintcut.py", "def f():\n    core.cost('x', 1)\n")          # a list B file that starts to buy counts as list A
    assert not RP.film_file("whatifs/charts.py") and not RP.film_file("whatifs/comicfilm.py") and not RP.film_file("tools/repair.py")
    for p in ("whatifs/builds.py", "whatifs/takeback.py", "tools/repair.py", "whatifs/core.py", "whatifs/governor.py", "whatifs/manage.py", "whatifs/notify.py", "whatifs/wa.py",
              "whatifs/costguard.py", "whatifs/sellers.py", "whatifs/samplekinds.py", "whatifs/freemotion.py", "whatifs/publish.py", "whatifs/filmjudge.py", "whatifs/publicdoor.py"):
        assert p in RP.LIST_A, p


def test_cell_0_every_decision_as_today_for_each_file_of_the_project(hub, monkeypatch, setting):
    setting("REPAIR_FILM_FILES_H", "0")
    monkeypatch.setattr(BLD, "_film_look", lambda *a, **k: pytest.fail("the films' road was taken with the cell at 0"))
    calls = []; real = BLD._repair_held
    monkeypatch.setattr(BLD, "_repair_held", lambda files, film=False: (calls.append(film) or real(files, film)))
    files = sorted(str(p.relative_to(ROOT)).replace("\\", "/") for d in ("whatifs", "tools") for p in pathlib.Path(ROOT, d).rglob("*.py"))
    for p in files:
        hub.diffs = {"h1": [_f(p, "@@ -1,1 +1,1 @@\n-#\n+# ")]}; hub.calls = 0
        BLD._repair_look("63", {}, _in(25))
    assert calls and not any(calls)
    _start(hub, [B_MEND]); BLD.repairs_in(_in(25))
    assert hub.merged == [] and len(_cards()) == 1 and "guarded file" in _cards()[0]["text"]
    assert set(json.loads(core.S("REPAIRS_LIVE") or "{}")) <= {"waits", "went", "back"}          # the cell reads as today


def test_cell_48_a_green_clean_mend_of_a_list_b_file_goes_in_after_48_hours_and_not_before(hub, setting):
    setting("REPAIR_FILM_FILES_H", "48"); _start(hub, [B_MEND])      # the tick's first look (sweep) puts its card up now
    BLD.repairs_in(_in(1))
    card, = [r for r in _rows("repair_film")]
    assert "#63" in card["text"] and "whatifs/paintcut.py" in card["text"] and "need do nothing" in card["text"] and json.loads(card["buttons"]) == [["No", "REPAIR NO #63"]]
    assert hub.merged == [] and not _cards()
    BLD.repairs_in(_in(47)); assert hub.merged == [] and not _cards() and hub.read == []
    BLD.repairs_in(_in(49)); assert [n for n, _ in hub.merged] == ["63"] and hub.read == ["63"] and not _cards()
    told, = _rows("repair_back"); assert json.loads(told["buttons"]) == [["Take it back", "TAKEBACK #63"]]


@pytest.mark.parametrize("name, diff", [("a list A file", [A_MEND]), ("a number", [B_NUMBER]), ("an old test", B_OLD_TEST)])
def test_cell_48_the_same_mend_in_list_a_or_one_that_changes_a_number_or_an_old_test_waits_for_him(hub, setting, name, diff):
    setting("REPAIR_FILM_FILES_H", "48"); _start(hub, diff)
    BLD.repairs_in(_in(25)); BLD.repairs_in(_in(49))
    assert hub.merged == [] and not _rows("repair_film") and len(_cards()) == 1, name


def test_his_no_holds_it(hub, setting):
    setting("REPAIR_FILM_FILES_H", "48"); _start(hub, [B_MEND]); BLD.repairs_in(_in(1))
    assert "does not go in by itself" in BLD._on_film_no({}, "REPAIR NO #63")
    BLD.repairs_in(_in(49))
    assert hub.merged == [] and len(_cards()) == 1 and "No" in _cards()[0]["text"]


def test_the_fourth_of_a_week_waits(hub, setting):
    setting("REPAIR_FILM_FILES_H", "48"); _start(hub, [B_MEND])
    d = BLD._live(); d["film"] = {str(k): {"at": core.iso(_in(-60)), "went": core.iso(_in(-10 - k))} for k in (1, 2, 3)}; BLD._live_put(d)
    BLD.repairs_in(_in(1)); BLD.repairs_in(_in(49))
    assert hub.merged == [] and not _cards()                                                     # it waits, on its own card
    d = BLD._live(); d["film"] = {k: v for k, v in d["film"].items() if k == "63"}; BLD._live_put(d)
    BLD.repairs_in(_in(50)); assert [n for n, _ in hub.merged] == ["63"]


TRACE = 'Traceback (most recent call last):\n  File "/repo/whatifs/comicfilm.py", line 10, in run\n  File "/repo/whatifs/paintcut.py", line 32, in _clamp\nTypeError: x'
ELSEWHERE = 'Traceback (most recent call last):\n  File "/repo/whatifs/paintcut.py", line 40, in _pt\nTypeError: x'


def _merged_by_the_bot(hub, n="63"):
    hub.diffs = {"h1": [B_MEND]}; hub.merged.append(n)      # the stand-in GitHub reads a merge by its number
    d = BLD._live(); d["went"][SIG] = [core.iso(_in(-2)), n]; BLD._live_put(d)


def test_a_bot_merge_after_which_a_job_breaks_twice_in_the_changed_function_is_taken_back_once_and_not_twice(hub, setting):
    setting("REPAIR_FILM_FILES_H", "48"); _merged_by_the_bot(hub)
    assert TB.changed_in("63") == {("whatifs/paintcut.py", "_clamp")}
    assert TB.broke(ELSEWHERE) == "" and TB.broke(TRACE) == "counted" and "63" not in BLD._live()["back"]
    assert TB.broke(TRACE) == "taken" and "63" in BLD._live()["back"]
    BLD._live_put(dict(BLD._live(), back={}))
    assert TB.broke(TRACE) == "" and TB.broke(TRACE) == "" and BLD._live()["back"] == {}          # once for each merge


def test_a_merge_of_his_is_never_taken_back(hub, setting):
    setting("REPAIR_FILM_FILES_H", "48"); hub.diffs = {"h1": [B_MEND]}; hub.merged.append("63")      # merged, but by his Merge: it never stood in went
    assert TB.broke(TRACE) == "" and TB.broke(TRACE) == "" and BLD._live()["back"] == {}


def test_with_the_cell_at_0_a_break_reads_and_writes_nothing(hub, setting, monkeypatch):
    setting("REPAIR_FILM_FILES_H", "0"); _merged_by_the_bot(hub); was = core.S("REPAIRS_LIVE")
    monkeypatch.setattr(BLD, "pr_files", lambda n: pytest.fail("GitHub was asked with the cell at 0"))
    assert TB.broke(TRACE) == "" and TB.broke(TRACE) == "" and core.S("REPAIRS_LIVE") == was


def test_the_cell_ships_at_0():
    assert core.DEFAULTS["REPAIR_FILM_FILES_H"][0] == "0"
