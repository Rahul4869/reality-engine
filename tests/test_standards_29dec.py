"""JOB M12, the switch-on: his Sheet holds the standard values of the day its rows were written, and an old one wins over a new one. So a standard value
never changes alone: tests/data/standards.json keeps the signature of every value a cell ever shipped (the last one is today's), and each older one has a
move (cellmoves.OLD_STANDARDS, or an earlier one-time move listed there) or a stated reason (cellmoves.KEPT)."""
import importlib.util, json, os, re
import pytest
from whatifs import cellmoves as CM, core, manage as MG

BOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "standards.json")


def book():
    with open(BOOK, encoding="ascii") as f: return json.load(f)


def shipped():
    """core.DEFAULTS as the file says it: a second reading, so that what the test setup plants in the running one is not judged."""
    spec = importlib.util.spec_from_file_location("core_as_shipped", core.__file__); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.DEFAULTS


def today(values):
    """Rows of a Sheet that holds today's standard in every cell the move looks at, `values` over them."""
    ships = shipped(); return {**{k: ships[k][0] for k in CM.OLD_STANDARDS}, **values}      # as the file ships them: the test setup plants older ones in the running one (MOVERS)


def gaps(defaults):
    """(cells whose standard the book does not know, cells with an older value that has neither a move nor a reason)."""
    b = book(); unknown, bare = [], []
    for k, v in defaults.items():
        signs = b["cells"].get(k)
        if not signs or signs[-1] != CM.sign(v[0]): unknown.append(k); continue
        if CM.KEPT.get(k, ("", ""))[0] == signs[-1]: continue
        covered = set(b["earlier"].get(k, ())) | {CM.sign(old) for old in CM.OLD_STANDARDS.get(k, ())}
        if set(signs[:-1]) - {signs[-1]} - covered: bare.append(k)
    return unknown, bare


def cell(k): return next((r["value"] for r in core.store().rows("Settings") if r.get("key") == k), None)


def sheet(values):
    st = core.store()
    st.replace("Settings", [r for r in st.rows("Settings") if r.get("key") not in values])
    st.append("Settings", [{"key": k, "value": v, "note": ""} for k, v in values.items()]); core.settings(refresh=True)
    return st


def test_every_standard_value_has_its_line_and_every_older_one_a_move_or_a_reason():
    unknown, bare = gaps(shipped())
    assert unknown == [], f"a standard value is new or changed: add CM.sign(value) to its line in {BOOK}, then give the value before it a move (cellmoves.OLD_STANDARDS) or a reason (cellmoves.KEPT): {unknown}"
    assert bare == [], f"an older standard value stays in his Sheet and wins: add it to cellmoves.OLD_STANDARDS, or state why not in cellmoves.KEPT: {bare}"


@pytest.mark.parametrize("name", ["SHORTS_BESIDE_LONG", "PUBLIC_GAP_H", "PAUSED"])
def test_a_changed_standard_with_nothing_beside_it_is_red(name):
    changed = dict(shipped(), **{name: ("12345", "")})
    assert gaps(changed)[0] == [name]                                       # changed and not written down
    b = book(); b["cells"][name].append(CM.sign("12345"))
    old = json.dumps(b)
    import builtins, io
    real = builtins.open
    with pytest.MonkeyPatch.context() as m:
        m.setattr(builtins, "open", lambda p, *a, **k: io.StringIO(old) if str(p) == BOOK else real(p, *a, **k))
        assert gaps(changed)[1] == [name]                                   # written down, but no move and no reason


def test_the_move_writes_todays_value_over_every_old_standard_it_lists():
    for k, olds in CM.OLD_STANDARDS.items():
        for old in olds:
            st = sheet(today({k: old, "STANDARDS_DONE": "{}"}))
            assert MG.standards_move(st) == [k], (k, old)
            assert cell(k) == core.DEFAULTS[k][0], (k, old)


def test_the_two_counts_of_the_job_reach_his_sheet_at_the_first_job_after_the_merge(setting, monkeypatch):
    setting("CELLS_EVERY_JOB_ON", "TRUE"); setting("CELLS_AT", ""); monkeypatch.setenv("GITHUB_REF", "refs/heads/main"); monkeypatch.setenv("GITHUB_SHA", "b" * 40)
    sheet({"SHORTS_BESIDE_LONG": "10", "COMIC_FILMS_MONTH": "12", "STANDARDS_DONE": ""})
    assert CM.first_job("tick")
    assert cell("SHORTS_BESIDE_LONG") == "75" and cell("COMIC_FILMS_MONTH") == "25"


def test_every_old_value_at_once_ends_at_todays_standard():
    st = sheet({**{k: olds[0] for k, olds in CM.OLD_STANDARDS.items()}, "STANDARDS_DONE": ""})
    CM.moves(st)
    assert {k: cell(k) for k in CM.OLD_STANDARDS} == {k: core.DEFAULTS[k][0] for k in CM.OLD_STANDARDS}


def test_the_sheet_may_write_a_number_or_a_word_in_its_own_way():
    st = sheet(today({"SHORTS_BESIDE_LONG": "10.0", "STORY_ON": "false", "STANDARDS_DONE": ""}))
    assert sorted(MG.standards_move(st)) == ["SHORTS_BESIDE_LONG", "STORY_ON"]


def test_a_value_a_person_typed_is_never_touched_and_a_move_never_runs_twice(monkeypatch):
    st = sheet(today({"SHORTS_BESIDE_LONG": "7", "COMIC_FILMS_MONTH": "16", "SHORT_HASHTAGS": "#mine", "EFFORT_OVERRIDES": '{"writer": "high"}', "STANDARDS_DONE": ""}))
    assert MG.standards_move(st) == []
    assert (cell("SHORTS_BESIDE_LONG"), cell("COMIC_FILMS_MONTH"), cell("SHORT_HASHTAGS")) == ("7", "16", "#mine")
    st = sheet({"SHORTS_BESIDE_LONG": "10"})                                # typed back after the move: it is his now
    assert MG.standards_move(st) == [] and cell("SHORTS_BESIDE_LONG") == "10"
    monkeypatch.setitem(core.DEFAULTS, "SHORTS_BESIDE_LONG", ("24", ""))     # a later standard moves again, by the list alone
    assert MG.standards_move(st) == ["SHORTS_BESIDE_LONG"] and cell("SHORTS_BESIDE_LONG") == "24"


def test_a_row_that_is_not_there_is_left_to_the_new_rows():
    st = core.store(); st.replace("Settings", [r for r in st.rows("Settings") if r.get("key") not in ("SHORTS_BESIDE_LONG", "STANDARDS_DONE")]); core.settings(refresh=True)
    assert "SHORTS_BESIDE_LONG" not in MG.standards_move(st) and cell("SHORTS_BESIDE_LONG") is None


def test_no_money_pause_key_or_id_cell_is_ever_moved():
    never = re.compile(r"_INR\b|_USD\b|_INR_|_USD_|PRICE|BUDGET|CEILING|FLOOR|SPEND|MONEY|PAUSE|_KEY|TOKEN|SECRET|_ID\b|_IDS\b|WATCHLIST|CHANNEL|MERGE|_MODEL\b|FAL_")
    assert [k for k in CM.OLD_STANDARDS if never.search(k)] == []
    assert [k for k in CM.OLD_STANDARDS if k in CM.KEPT] == []
    st = sheet(today({"BUDGET_CEILING_INR": "5000", "AUTO_MERGE_REPAIRS": "TRUE", "PAUSED": "TRUE", "PRICE_KLING_USD": "0.10", "CHANNEL_NAME": "as typed", "STANDARDS_DONE": ""}))
    MG.standards_move(st)
    assert [cell(k) for k in ("BUDGET_CEILING_INR", "AUTO_MERGE_REPAIRS", "PAUSED", "PRICE_KLING_USD", "CHANNEL_NAME")] == ["5000", "TRUE", "TRUE", "0.10", "as typed"]


def test_setup_and_the_daily_job_run_it_before_the_moves_that_ask_whether_stories_are_on():
    import inspect
    assert CM.MOVES.index("standards_move") < CM.MOVES.index("j3_short_formats") < CM.MOVES.index("stage1_form_d")
    for job in (MG.setup, MG.learn): assert "standards_move(st)" in inspect.getsource(job)
