"""Nothing is paid twice and every new part is reached (29 Dec 2026). The count of one clean painted film on the real road, the same
film killed and started again, and each fault of the last update's joined work. Offline: stand-in sellers, no key, no net."""
import collections, copy, datetime, json, re
import numpy as np
import pytest
import time_machine

from whatifs import comicfilm as CF, comicwrite as CW, core, models as M, paintbuy as PB, paintfilm as PF, paintlive as PL, paintplan as PP, sellers as SL
from tests import test_realwalk_28dec as RW
from tests.test_halfprice_26dec import seller, through, books      # noqa: F401 (fixture)
from tests.test_paintfilm_28dec import FakePaintAsk, GOOD_SHEETS, NOW, clean_paint, road, lines9, script_of, seed      # noqa: F401 (fixtures)
from tests.test_painted_audit_3 import painted      # noqa: F401 (fixture)


@pytest.fixture(autouse=True)
def _december():
    """These walks count December's prices under the code's own stop of Rs 450; since 1 January 2027 the code counts Google's doubled ones (googleprices.STEP), which some of these films do not fit. January under the live stop: tests/test_january_1jan.py."""
    with time_machine.travel(datetime.datetime(2026, 12, 31, 12, 0, tzinfo=datetime.timezone.utc), tick=True): yield


# one clean film of 500 s: every paid call and order. Eight voice pieces; the shot plan is five parts of 40 lines, each asked once
# (the cause law's one more try is left as a note where the film's money is kept for its check); four sheets, three of them looked at.
CLEAN = {"voice": 8, "order master_acting": 1, "order master_light": 1, "order paint_sheets": 1, "order master_sound": 1,
         "picture fig_ana": 1, "picture fig_ben": 1, "picture faces_ana": 1, "picture place_yard": 1, "sheet points look": 3,
         "paint_shots": 5, "viewer strips": 1, "viewer tired": 2, "beside-hit": 1, "check": 1,
         "ask loud_cover": 1, "picture loud": 3, "loud cover look": 1, "door": 1, "more_titles": 1}      # more_titles: K40, two more titles for YouTube's own test, once a film


def _bought(road, setting, monkeypatch, die_at=0, mended=False):
    paid = []
    monkeypatch.setattr(core, "WORK", road.wd + "_books")      # no answer another walk of this process kept is picked up
    setting("COMIC_FILM_MAX_INR", "480")      # 2 Jan 2027: each look at a sheet is laid aside at the length Google bills, so what yields first needs its room above the old stop of Rs 450
    ended = RW._film_walk(road, setting, monkeypatch, 500.0, paid=paid, die_at=die_at, mended=mended)
    return ended, [re.sub(r"paint_screal500r?y?_", "", x) for x in paid]


def test_a_clean_film_buys_each_thing_once(road, setting, monkeypatch):
    ended, paid = _bought(road, setting, monkeypatch)
    assert ended == "film done" and dict(collections.Counter(paid)) == CLEAN
    assert paid.index("picture faces_ana") < paid.index("paint_shots")      # a sheet bought after the shot plan is a picture no shot can use


def test_a_film_mended_once_buys_the_second_check_and_nothing_else_twice(road, setting, monkeypatch):
    ended, paid = _bought(road, setting, monkeypatch, mended=True)      # 1 Jan 2027: the walk has a stranger now: on this resting road his mend asks the painter for its parts again (eyemend, as it is reckoned in usual_inr), once; the two extra titles yield to it
    assert ended == "film done" and dict(collections.Counter(paid)) == {k: v for k, v in dict(CLEAN, check=2, paint_shots=9).items() if k != "more_titles"}, (ended, collections.Counter(paid))


@pytest.mark.parametrize("name,nth", [("paint_shots", 4), ("viewer tired", 1), ("beside-hit", 1)])
def test_a_film_killed_at_a_paid_call_buys_nothing_again(road, setting, monkeypatch, name, nth):
    ended, paid = _bought(road, setting, monkeypatch, die_at=(name, nth))
    again = {k: n - CLEAN.get(k, 0) for k, n in collections.Counter(paid).items() if n > CLEAN.get(k, 0)}
    assert ended == "film done" and again == {}, (ended, again)


# ------------------------------------------------------------------ the shot plan, part by part
def _long(n=100):
    sheets = copy.deepcopy(GOOD_SHEETS["sheets"])
    for s in sheets: s["ready"] = True
    fields = {f["name"]: {"pic": f["name"] + ".png", "points": {}} for s in sheets for f in s["fields"]}
    lines = [{"who": "Ana", "place": "yard", "say": f"Line {i} of the yard."} for i in range(n)]
    script = {"drawer": "stage", "rows": [], "lines": lines, "painted": {"sheets": sheets, "fields": fields, "shots": [], "plans": []}}
    return script, {"clock": [(i * 3.0, i * 3.0 + 3.0) for i in range(n)], "seconds": n * 3.0}


class Parts(FakePaintAsk):
    """The faked painter, keeping the first line of every part it is asked for."""
    def __init__(self, die_on=0):
        super().__init__(); self.first, self.die_on = [], die_on

    def __call__(self, role, prompt, **kw):
        head = next((h for h in ("THE SCRIPT LINES WITH THEIR TIMES (t0/t1 in film seconds)\n", "THE SCRIPT LINES NEEDED, WITH THEIR TIMES\n") if h in prompt))      # the second is the ask for the missing shots alone (M15b)
        told = json.JSONDecoder().raw_decode(prompt, prompt.index(head) + len(head))[0]
        self.first.append(told[0]["line"]); self.told = [x["line"] for x in told]
        if len(self.first) == self.die_on: raise RW.PT.Killed()
        return super().__call__(role, prompt.replace("THE SCRIPT LINES NEEDED, WITH THEIR TIMES\n", "THE SCRIPT LINES WITH THEIR TIMES (t0/t1 in film seconds)\n").split("\nTHE MISSING SHOTS")[0], **kw)


@pytest.fixture
def shots_of(painted, setting, monkeypatch, tmp_path):
    setting("PAINTED_ON", "TRUE")
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0)
    return painted


def test_a_mend_asks_only_the_part_that_holds_the_named_line(shots_of, tmp_path):
    script, v = _long()
    ask = Parts(); assert PF.prepare(shots_of, script, v, str(tmp_path), ask=ask) and set(ask.first) == {1, 41, 81}
    ask = Parts(); PF.replan(shots_of, script, [50], words=["brighter"], v=v, wd=str(tmp_path), ask=ask)
    assert set(ask.first) == {41}, ask.first


def test_the_missing_shots_are_asked_only_of_their_own_part(shots_of, tmp_path):
    script, v = _long()
    PF.prepare(shots_of, script, v, str(tmp_path), ask=Parts())
    script["painted"]["safe"] = [25, 26]      # two stand-ins side by side, both in the second part
    ask = Parts()
    with pytest.raises(CF.Waits):      # RULES 12 (M15b): a film of stand-ins side by side waits for the next working day before it asks
        PF.prepare(shots_of, script, v, str(tmp_path), ask=ask)
    assert ask.first == []
    with time_machine.travel(core.parse_iso(shots_of["safe_wait"]["next"]), tick=True):
        PF.prepare(shots_of, script, v, str(tmp_path), ask=ask)
    named = [x for i in (25, 26) for x in script["painted"]["shots"][i].get("lines") or []]
    assert len(ask.first) == 1 and ask.told == sorted(named) and not script["painted"]["safe"], (ask.first, ask.told, named)


def test_a_killed_job_never_buys_an_answered_part_again(shots_of, tmp_path):
    script, v = _long()
    whole = Parts(); PF.prepare(shots_of, copy.deepcopy(script), v, str(tmp_path / "clean"), ask=whole)
    die = whole.first.index(81) + 1
    with pytest.raises(RW.PT.Killed):
        PF.prepare(shots_of, script, v, str(tmp_path), ask=Parts(die_on=die))
    kept = json.loads((tmp_path / "script.json").read_text(encoding="utf-8"))
    ask = Parts()
    assert PF.prepare(shots_of, kept, v, str(tmp_path), ask=ask)
    assert set(ask.first) == {81}, ask.first      # the answered parts are kept; the one in the air is asked once more
    assert not kept["painted"]["safe"]


def test_a_part_that_died_with_two_jobs_is_not_asked_a_third_time(shots_of, tmp_path):
    script, v = _long(30)
    for _ in range(2):
        with pytest.raises(RW.PT.Killed):
            PF.prepare(shots_of, script, v, str(tmp_path), ask=Parts(die_on=1))
        script = json.loads((tmp_path / "script.json").read_text(encoding="utf-8"))
    ask = Parts()
    with pytest.raises(CF.Waits):      # its safe shots open the film: made once more on the next visit, as before
        PF.prepare(shots_of, script, v, str(tmp_path), ask=ask)
    assert ask.first == []


def test_a_later_part_is_not_judged_as_if_it_held_the_films_first_deed():
    rows = [{"n": n, "say": "STOP", "strike": True} for n in (1, 2)]
    ball = lambda a, b, t: {"carries": "ball", "path": [[0, a, 0.5], [2, b, 0.5]], "hits": [{"t": t, "at": [b, 0.5]}]}
    first = {"n": 1, "lines": [1], "t0": 0.0, "t1": 3.0, "secs": 3.0, "layers": [{"alive": "hero_a", "at": "left"}, ball(0.25, 0.75, 2), {"poses": ["cart_go", "cart_stop"], "at": "right", "when": [0, 2.4]}]}
    later = {"n": 2, "lines": [2], "t0": 3.0, "t1": 6.0, "secs": 3.0, "layers": [ball(0.9, 0.5, 5), {"poses": ["wall_up", "wall_down"], "at": "centre", "when": [0, 2.4]}]}
    cause = lambda **kw: [f for f in PP.clock_shot_faults([later], rows, [(0, 3), (3, 6)], [], interval=(3.0, 6.0), line_idxs=[1], n_start=2, **kw) if PP.CAUSE_NOTE in f]
    assert cause(prev_shot=first, before=[first]) == []
    assert PP._cause_faults([first], {1: [rows[0]]}) == []


# ------------------------------------------------------------------ built and never reached
def test_the_second_spine_for_another_hero_is_really_asked_at_half_price(seller, monkeypatch, tmp_path):
    monkeypatch.setattr(CW, "_hero_history", lambda ep="": [{"age": "adult", "sex": "her", "day": "bakes", "home": "a town"}])
    through(tmp_path, seller)
    assert seller.ordered().count("spine") == 2 and not seller.twice(), seller.ordered()


def test_an_order_at_half_price_is_booked_under_its_step(seller, tmp_path):
    through(tmp_path, seller)
    roles = [str(r.get("role")) for r in books() if str(r.get("basis")) == "measured_batch"]
    assert any(x.startswith("spine:") for x in roles) and any(x.startswith("words:") for x in roles), roles


def test_the_force_cells_of_width_and_breath_reach_the_picture(setting):
    pic = np.full((20, 60, 4), 200, np.float32)
    def width(size, t):
        F = PL.Force({"force": "f", "path": [[0.2, 0.5, size], [0.8, 0.5, size]], "go": [0, 1], "pics": {"front": pic}}, ".")
        return 2 * F._sized(F._screen_path(1920, 1080, 1.0, [0.5, 0.5], np.array([0.0, 0.0])), t)[0][2]      # the one count: the widths and the breath are M5b's _sized, the same cells once
    setting("PAINT_FORCE_BREATH", "0"); setting("PAINT_FORCE_WIDTH_MIN", "0.2"); setting("PAINT_FORCE_WIDTH_MAX", "0.4")
    assert width(0.01, 0.0) == pytest.approx(0.2) and width(2.0, 0.0) == pytest.approx(0.4)
    setting("PAINT_FORCE_BREATH", "0.05"); setting("PAINT_FORCE_BREATH_HZ", "0.5")
    assert width(0.5, 0.5) == pytest.approx(width(0.5, 0.0) * 1.05)


def test_a_power_film_is_offered_the_force_sheet_and_a_missing_one_is_a_note():
    shape = PP.sheets_system(power=True).split("Answer ONLY with this JSON:")[1]
    assert "|force" in shape
    paper = [{"n": 1, "who": "ana", "say": "STOP the sea, she shouts.", "seen": "ana at the yard gate"}]
    sheets = {"sheets": [{"id": "y", "kind": "place", "of": "yard", "look": "a yard", "fields": [{"name": f"yard_{i}", "text": "the yard gate"} for i in range(4)]}]}
    core.set_setting("PAINT_FORCE_MAX", "0")
    assert PP._read_sheets(sheets, paper)      # a film that may have no force sheet is never asked for one
    core.set_setting("PAINT_FORCE_MAX", "1")
    with pytest.raises(ValueError, match="force sheet"):
        PP._read_sheets(sheets, paper)
    assert [s["id"] for s in PP._read_sheets(sheets, paper, last=True)] == ["plain figure ana", "y", "plain force"]      # RULES 5 (M15): after the second try code puts right what it can, a plain sheet for a missing one


def test_the_first_try_lesson_reaches_the_writer_beside_a_full_book(monkeypatch):
    from whatifs import firsttry as FT, lessons as LS
    monkeypatch.setattr(LS, "writer_lines", lambda **kw: [f"book line {i}" for i in range(12)])
    monkeypatch.setattr(FT, "lessons", lambda: "What earlier long films made again most often: 3 voices.")
    assert "made again most often" in CW.learned()


@pytest.mark.parametrize("of,buys", [("mara", 1), ("storm being", 1)])      # K83: another name is a note, no second sheet
def test_a_being_known_only_by_its_own_name_is_not_painted_twice(monkeypatch, tmp_path, of, buys):
    bought = []
    def buy(fid, sheet, folder, **kw):
        bought.append(1); p = tmp_path / "sheet.png"; p.write_bytes(b"x"); return str(p)
    monkeypatch.setattr(PB, "buy_sheet", buy)
    monkeypatch.setattr(PB, "cut", lambda path, sheet, out, **kw: {"faults": [], "fields": [{"file": str(tmp_path / "a.png"), "name": "a", "ok": True}]})
    monkeypatch.setattr(PB, "_points_sheet", lambda *a: ([{}], True, "a great dragon"))
    monkeypatch.setattr(PB, "_remember", lambda *a: None)
    sheet = {"id": "f", "kind": "figure", "of": of, "look": "a dragon of smoke", "expects": ["a", "b", "c", "d"], "layout": "grid", "ground": "green", "fields": [{"name": x, "text": "t"} for x in "abcd"], "text": "paint it"}
    assert PB.sheet_ready("F1", sheet, str(tmp_path), buy=lambda *a: None)["ready"] is True and len(bought) == buys


def test_a_job_killed_inside_a_mend_asks_only_what_was_not_answered(shots_of, tmp_path):
    script, v = _long()
    PF.prepare(shots_of, script, v, str(tmp_path), ask=Parts())
    before = copy.deepcopy(script)
    whole = Parts(); PF.replan(shots_of, script, [10, 50], words=["brighter"], v=v, wd=str(tmp_path / "clean"), ask=whole)
    assert set(whole.first) == {1, 41}
    with pytest.raises(RW.PT.Killed):
        PF.replan(shots_of, before, [10, 50], words=["brighter"], v=v, wd=str(tmp_path), ask=Parts(die_on=whole.first.index(41) + 1))
    kept = json.loads((tmp_path / "script.json").read_text(encoding="utf-8"))
    ask = Parts(); PF.replan(shots_of, kept, [10, 50], words=["brighter"], v=v, wd=str(tmp_path), ask=ask)
    assert set(ask.first) == {41}, ask.first


def test_the_drawing_machines_can_letter_a_power_word(tmp_path):
    """The package the job lays beside cloud_paint.py, as stagejob builds it: the lettering module and the library it draws with are both there."""
    import os, shutil, subprocess, sys
    from whatifs import cloud_paint as CP
    here = os.path.dirname(os.path.abspath(CP.__file__)); pkg = tmp_path / "whatifs"; pkg.mkdir()
    for m in (*CP.PAINT_MODULES, "__init__"): shutil.copy(os.path.join(here, m + ".py"), pkg)
    got = subprocess.run([sys.executable, "-c", "from whatifs import paintlive; from whatifs.paintmove import letter, any_font"], cwd=tmp_path, capture_output=True, text=True)
    assert got.returncode == 0, got.stderr[-300:]
    assert '"pillow' in open(CP.__file__, encoding="utf-8").read().split("_draws = ")[1].split("@app.function")[0]
