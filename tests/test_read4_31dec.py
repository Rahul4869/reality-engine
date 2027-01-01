"""K51: the thirteen faults the fourth reader proved by running the code, each with its test. Offline, WI_FAKE=1."""
import datetime as dt, importlib.util, inspect, json, os

import pytest
from whatifs import allin as AI, comiccheck as CK, comicfilm as CF, core, costguard as CG, earlylook as EL, freemotion as FM, governor as G, manage as MG
from whatifs import models as M, outbook as OB, paintalive as PA, paintfilm as PF, reachhelps as RH, samplekinds as SK, sellers as SL, setfilm as SF, setplan as SPL
from whatifs.org import audit as AU, risk as RK
from tests import test_paintfilm_28dec as PT
from tests.test_paintfilm_28dec import road, clean_paint      # noqa: F401 (fixtures)

NOW = dt.datetime(2026, 12, 31, 5, 7, tzinfo=dt.timezone.utc)


def _cost_rows(ep=None):
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if ep is None or str(r.get("episode_id")) == ep]


# ------------------------------------------------------------------ 1. open rows of the free machines are a reservation
def _run(run, usd, state):
    core.store().append(FM.TAB, [{"run": run, "month": FM.month(), "ts": core.iso(), "ep": "F1", "state": state, "asked": 1, "used": 0, "usd_most": usd, "usd": usd, "freed_inr": 0}])


@pytest.fixture
def paid_machine(setting, monkeypatch):
    for k, v in (("FREE_MOTION_PAID_ON", "TRUE"), ("FREE_MOTION_USD_MONTH", "30"), ("FREE_MOTION_LIMIT_USD", "100"), ("USD_INR", "100")): setting(k, v)
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 1000.0); monkeypatch.setattr(FM, "_meter", lambda: None)
    core.store().ensure_tabs()


def test_1_an_open_row_takes_from_what_is_left_and_never_raises_the_stop(paid_machine, monkeypatch):
    _run("closed", 30, "closed")
    assert FM.stop_usd() == pytest.approx(40) and FM.credit_left() == pytest.approx(10)
    _run("open", 6, "open")
    assert FM.stop_usd() == pytest.approx(40) and FM.credit_left() == pytest.approx(4)
    monkeypatch.setattr(PA, "on", lambda: True); monkeypatch.setattr(PA, "ready", lambda: True); monkeypatch.setattr(PA, "_closed", lambda: False); core.set_setting("PAINT_FILM_LEAST_USD", "5.0")
    assert PA.affordable() is False


def test_1_shutting_one_ask_books_nothing_for_another_ones_reservation(paid_machine):
    _run("closed", 15, "closed"); _run("a", 20, "open"); _run("b", 20, "open")
    FM.Film("F1", os.path.join(core.WORK, "r4film"), 9.0)._shut("a", 2.0, 1)
    assert [r for r in _cost_rows("F1") if r.get("item") == "rented_machine"] == []
    FM.book("F1", 2.0)
    assert [r for r in _cost_rows("F1") if r.get("item") == "rented_machine"] == []


# ------------------------------------------------------------------ 2. every try has its own number
class Killed(BaseException): pass


def _buy(monkeypatch, tmp_path, second):
    said = [{"state": "unsettled", "why": "fal: the result holds no file"}, second]
    def call(kind, text, **k):
        OB.sent(); r = said.pop(0)      # the order leaves, as with the real post
        if isinstance(r, BaseException): raise r
        return dict(r, model="m", kind=kind)
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda kind: (True, "")); monkeypatch.setattr(SL, "_today", lambda kind: 1.0); monkeypatch.setattr(SK, "call", call)
    return SL.buy("pic_gpt_wide", "words", "F2", str(tmp_path / "p.png"))


def test_2_a_row_that_failed_once_is_not_taken_for_the_earlier_tries_row(monkeypatch, tmp_path):
    core.store().ensure_tabs(); st = core.store(); real, n = st.append, []
    def flaky(tab, rows):
        if tab == "Cost_Log":
            n.append(1)
            if len(n) == 2: raise RuntimeError("a blip")
        return real(tab, rows)
    monkeypatch.setattr(st, "append", flaky)
    _buy(monkeypatch, tmp_path, {"state": "paid", "usd": 0.30, "data": b"x"})
    got = _cost_rows("F2")
    assert len(got) == 2 and len({r["cid"] for r in got}) == 2


def test_2_a_try_that_died_is_booked_at_its_most(monkeypatch, tmp_path):
    core.store().ensure_tabs(); OB.forget()
    with pytest.raises(Killed): _buy(monkeypatch, tmp_path, Killed())
    core.flush_costs(); OB.forget(); OB.settle(core.now_utc() + dt.timedelta(hours=3))
    got = _cost_rows("F2")
    assert len(got) == 2, got
    order = sorted(str(r["cid"]) for r in got)
    assert order[1] == order[0] + ":1"      # the first try under <order>:1, the one that died under the order's own number


# ------------------------------------------------------------------ 3. a film that waits for money still counts what it holds
def test_3_what_the_owed_film_has_spent_counts_toward_it(setting):
    setting("COMIC_ON", "TRUE"); core.store().ensure_tabs()
    SPL._row(CF.PAPER, "SCOWE", NOW, short_id="none: waited", json=json.dumps({"id": "SCOWE", "owed": True, "idea": "CI1"}))
    SPL._row(CF.IDEA, "CI1", NOW, json=json.dumps({"title": "t", "state": "waiting", "kept": "SCOWE"}))
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "SCOWE", "item": "voice", "provider": "fal", "inr": 1100, "basis": "logged"}])
    assert CF.current() is None and CF._owed() is not None
    assert G._begun_comic_had() == pytest.approx(1100)


# ------------------------------------------------------------------ 4. a declined order is raised, never a file that is not there
def test_4_a_slot_the_maker_declined_raises_again(monkeypatch, tmp_path):
    core.store().ensure_tabs(); monkeypatch.setattr(SK, "_key", lambda family: "k")
    core.store().append("Text_Batches", [{"ts": core.iso(), "key": SL.PIC_LATER + "F4|loud|loudcover1", "batch_id": "-", "episode_id": "F4", "role": "loudcover1", "family": "google", "model": "m", "state": "none", "usd": 0.06}])
    path = str(tmp_path / "loud1.png")
    with pytest.raises(SL.Declined): SL.picture_later("pic_google", "words", "F4", path, name="loudcover1", slot="F4|loud|loudcover1")
    assert SL.booked_inr() is None


# ------------------------------------------------------------------ 5. yesterday's clips stay, whatever stops today
HAD = {"pics": {"a": {"pic": "fields/alive_a.mp4"}}, "views": {}, "asked": 3}


@pytest.mark.parametrize("where", ["order", "money", "network"])
def test_5_a_stop_on_a_later_day_keeps_the_clips_that_are_paid(monkeypatch, tmp_path, where):
    p = {"id": "F5", "alive_days": 1}; script = {"painted": {"plans": [{}], "shots": []}, "lines": []}
    def stop(e):
        def f(*a, **k): raise e
        return f
    monkeypatch.setattr(PA, "on", lambda: True); monkeypatch.setattr(SF, "_rows", lambda p: {"alive": {"json": json.dumps({"alive": HAD})}}); monkeypatch.setattr(SF, "_clock", lambda *a: None)
    for mod, name, f in ((CF, "_pays", lambda *a, **k: None), (CF, "_keep", lambda *a, **k: None), (PF, "fetch_fields", lambda *a: None), (PF, "_dump", lambda *a: None), (PA, "looks_inr", lambda *a: 1.0), (PA, "_lots", lambda *a: 1),
                         (PA, "_bring", lambda *a: None), (PA, "_enough", lambda *a: None), (PA, "_again_standing", lambda p, s, w, t, a, known: known), (PA, "_place", lambda *a: 0), (PA, "share", lambda *a: 0.0)):
        monkeypatch.setattr(mod, name, f)
    if where == "money": monkeypatch.setattr(CF, "_pays", stop(CF.Held("money: no room")))
    monkeypatch.setattr(PA, "order", stop(CF.Waits("it waits") if where == "order" else OSError("the line broke")))
    PA.step(p, script, {}, str(tmp_path), take=lambda *a, **k: {})
    assert script["painted"]["alive"]["pics"] == HAD["pics"] and script["painted"]["alive"]["why"]


# ------------------------------------------------------------------ 6. the early look: what goes up, and a wait that never holds for good
def _early(monkeypatch, errors):
    def look(*a):
        if errors: raise errors.pop(0)
    monkeypatch.setattr(EL, "on", lambda: True); monkeypatch.setattr(EL, "_look", look); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(PF, "_dump", lambda *a: None)
    return {"id": "F6"}, {"painted": {"flow": {}, "shots": [1], "plans": [1]}}


@pytest.mark.parametrize("error", [core.GoogleSignInDead("revoked"), M.BatchLater("an order is out"), SL.Unsettled("billed, no file")])
def test_6_a_dead_sign_in_a_waiting_batch_and_an_unsettled_order_go_up(monkeypatch, tmp_path, error):
    p, script = _early(monkeypatch, [error])
    with pytest.raises(type(error)): EL.step(p, script, {}, str(tmp_path))
    assert not p.get("early_done")


def test_6_a_wait_goes_up_twice_and_then_the_film_goes_on_and_says_so(monkeypatch, tmp_path):
    p, script = _early(monkeypatch, [CF.Waits("money"), CF.Waits("money"), CF.Waits("money")])
    for _visit in range(2):
        with pytest.raises(CF.Waits): EL.step(p, script, {}, str(tmp_path))
        assert not p.get("early_done")
    EL.step(p, script, {}, str(tmp_path))
    assert p["early_done"] is True and "without the early look" in script["painted"]["early"]["gave_up"]


def test_6_a_look_whose_order_is_still_out_is_asked_at_the_next_visit(monkeypatch, tmp_path):
    from whatifs import tellkind as TK
    def out(*a): raise M.BatchLater("an order is out")
    for mod, name, f in ((PF, "fetch_fields", lambda *a: None), (EL, "sheets", lambda *a: []), (EL, "_words", lambda *a: "w"), (EL, "inr", lambda *a: 1.0), (EL, "_ask", out), (TK, "eyes", lambda *a: "s"),
                         (CF, "_fits", lambda *a: True), (CF, "_pays", lambda *a: None), (CF, "_keep", lambda *a, **k: None)):
        monkeypatch.setattr(mod, name, f)
    p = {"id": "F6"}
    with pytest.raises(M.BatchLater): EL._look(p, {}, {}, str(tmp_path), {"shots": [{"n": 1, "flow": {}, "t0": 0, "layers": [{"place": "a"}]}], "sheets": []})
    assert not p["early"].get("asked") and not p.get("out")


# ------------------------------------------------------------------ 7. the row written before the door says that the film is painted
def test_7_the_row_before_the_door_says_the_film_is_painted(road, setting, monkeypatch, clean_paint):
    rows, real = [], SPL._row
    def row(tab, *a, **k):
        if tab == CF.REC: rows.append(json.loads(k["json"]))
        return real(tab, *a, **k)
    monkeypatch.setattr(SPL, "_row", row); monkeypatch.setattr(core, "WORK", road.wd + "_books")
    story = PT.script_of(PT.lines9()); story["paper"]["tell_kind"] = "POWER"
    p = PT.seed("SCR4DOOR", road.wd, story); SF._store(p, "script", road.wd, ["script.json"])
    got = None
    for k in range(1, 9):
        try: got = CF.make(p, road.wd, PT.NOW + dt.timedelta(hours=k)); break
        except CF.Waits: p = next(d for _r, d in CF.papers() if d["id"] == p["id"])
    assert got and rows and isinstance(rows[0].get("painted"), dict), rows[:1]


# ------------------------------------------------------------------ 8. an older mark in the cell never undoes the tab
def _wake(*statuses):
    return [{"feature": "wake|youtube", "episode_id": "S1", "status": s, "ts": core.iso(), "detail": "{}"} for s in ("taking",) + statuses]


def test_8_the_tabs_refused_stands_over_the_cells_older_trying(monkeypatch):
    monkeypatch.setattr(RH, "_cell", lambda: {"sid": "S1", "vid": "v", "trying": 1, "refused": 0})
    w = RH._wakes_open(_wake("down", "restoring", "refused"))["S1"]
    assert w["refused"] is True and w["trying"] is False
    assert RH._wakes_open(_wake("down"))["S1"]["trying"] is True      # the tab says nothing of an opening: the cell's word counts


# ------------------------------------------------------------------ 9. a fault nobody could look at again
def _faults(*whats): return [(f"at {10 + 10 * k} s: {w} (a look)", None) for k, w in enumerate(whats)]


@pytest.fixture
def no_ffmpeg(monkeypatch):
    monkeypatch.setattr(CK, "_closer", lambda path, t, still, out: out); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 10000.0); monkeypatch.setattr(CK, "SURE_ROOM", None)


@pytest.mark.parametrize("what", ["an arm is broken", "a leg is missing", "a second head on the king", "the wrong person stands there", "the sword vanishes", "a word on the picture cannot be read",
                                  "foreign writing on the wall", "a child is hit by the cart", "a naked man"])
def test_9_a_grave_fault_nobody_could_look_at_is_kept(no_ffmpeg, monkeypatch, what):
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 0.0)
    assert CK.sure("film", _faults(what), "F9", 100.0) == _faults(what)


def test_9_a_lesser_one_is_only_noted(no_ffmpeg, monkeypatch):
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 0.0)
    assert CK.sure("film", _faults("the voice breaks off", "the cup is missing", "a leg is broken"), "F9", 100.0) == [_faults("a", "b", "a leg is broken")[2]]


def test_9_the_other_reader_is_asked_once(no_ffmpeg):
    asked = []
    def again(shot, q, fid):
        asked.append(os.path.splitext(shot)[1])
        return None if shot.endswith(".mp4") else {"broken": [{"second": 10, "what": "yes"}]}
    assert CK.sure("film", _faults("an arm is broken"), "F9", 100.0, again) == _faults("an arm is broken")
    assert asked == [".mp4", ".mp4", ".jpg"]


def test_9_the_faults_after_the_fourth_are_looked_at_when_none_of_the_four_was_seen(no_ffmpeg):
    found = _faults("a", "b", "c", "d", "an arm is broken", "f")
    again = lambda shot, q, fid: {"broken": [{"second": 1, "what": "yes"}] if "an arm is broken" in q else []}
    assert CK.sure("film", found, "F9", 100.0, again) == found[4:]


# ------------------------------------------------------------------ 10. a clip that is paid takes no great scene from another
class Stop(Exception): pass


def test_10_an_own_clip_is_not_picked_as_a_great_scene_again(monkeypatch, tmp_path):
    import hashlib
    from whatifs import flowplan as FP
    seen = []
    def dearest(painted, lines, want, up, most):
        seen.extend(r[1] for r in want); raise Stop()
    for mod, name, f in ((PA, "bared", lambda x: x), (PA, "_texts", lambda x: {}), (PA, "wanted", lambda x: [("pic", "s1", 5.0, None), ("pic", "s2", 5.0, None)]), (PA, "views", lambda x: iter([(0, 0, {})])), (FP, "flows", lambda x: True),
                         (PA, "by_machine", lambda: False), (PA, "great_most", lambda: 3), (PA, "_machine_inr", lambda *a: 0.0), (PA, "_bring", lambda *a: None), (PA, "standing", lambda *a: []), (FM, "spent_usd", lambda *a: 0.0),
                         (CF, "_fits", lambda *a: True), (PA, "dearest", dearest)):
        monkeypatch.setattr(mod, name, f)
    (tmp_path / "k1.mp4").write_bytes(b"x")
    with pytest.raises(Stop): PA.order({"id": "F10"}, {"painted": {"plans": [1]}, "lines": []}, str(tmp_path), room=5.0, had={"bought": {"p" + hashlib.sha256(b"s1").hexdigest()[:10]: "k1.mp4"}})
    assert seen == ["s2"]


# ------------------------------------------------------------------ 11. never past the whole, named or not
def _january(setting, own, github, override=""):
    for k, v in (("BUDGET_ALL_IN_INR", "13500"), ("GITHUB_MONTH_MOST_INR", github), ("BUDGET_FLOOR_INR", "13250"), ("BUDGET_CEILING_INR", "13250"), ("BUDGET_ALL_TAP_AT", "2026-12-20T00:00:00Z 20000"),
                 ("OWN_PLANS_INR", own), ("MONTH_CAP_OVERRIDES", override)): setting(k, v)


def test_11_with_a_plan_he_buys_a_month_he_did_not_name_stays_inside_his_whole(setting):
    _january(setting, "2027-01=10000", "2000")
    assert AI.limit("2027-01", None) <= AI.TOTAL - 10000 - 2000


def test_11_january_as_he_named_it_stays_exactly(setting):
    _january(setting, "2027-01=0", "250", "2027-01=14750")
    assert AI.limit("2027-01", G.month_override_inr("2027-01")) == 14750


# ------------------------------------------------------------------ 12. a painted film is what the channel makes
def test_12_painted_ships_true_and_a_sheet_with_the_older_standard_is_moved(setting):
    spec = importlib.util.spec_from_file_location("core_as_shipped", core.__file__); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.DEFAULTS["PAINTED_ON"][0] == "TRUE"
    setting("STANDARDS_DONE", "{}"); setting("PAINTED_ON", "FALSE")
    assert "PAINTED_ON" in MG.standards_move(core.store()) and core.S("PAINTED_ON", bool) is True
    setting("PAINTED_ON", "")
    assert core.S("PAINTED_ON", bool) is True


# ------------------------------------------------------------------ 13. the overhead pocket is the one the month counts
@pytest.fixture
def pocket_of_40(setting, monkeypatch):
    core.store().ensure_tabs(); setting("BUDGET_MAINT_RESERVE_INR", "300"); setting("RING_FENCE_ON", "TRUE"); setting("ORG_KEEP_FOR_DAILY_INR", "0")
    monkeypatch.setattr(G, "long_first", lambda: True); monkeypatch.setattr(CG, "uncapped_month", lambda *a, **k: 150.0)
    last = (core.now_utc().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    core.store().append("Cost_Log", [{"ts": last + "-15T00:00:00Z", "item": "llm", "role": "brief", "provider": "anthropic", "inr": 140, "basis": "logged"}])
    assert G.maint_inr() == pytest.approx(140)      # above K38d's floor of Rs 100, under the cell


def test_13_the_door_the_envelope_and_the_readings_use_that_pocket(pocket_of_40, setting):
    assert CG.envelope() == pytest.approx(round(G.org_caps_inr() + core.S("CHAT_MONTHLY_CAP_INR", float) + 140, 2))
    with pytest.raises(M.EnvelopeFull): M._ring_fence("brief")
    assert RK.money_guard()[0]["numbers"]["reserve"] == pytest.approx(140)
    assert RK.monthly_room(0) is False


def test_13_no_line_reads_the_cell_past_the_pocket():
    for f in (CG.envelope, M._ring_fence, AU, RK.monthly_room, RK.premortem, RK.money_guard):
        assert 'S("BUDGET_MAINT_RESERVE_INR"' not in inspect.getsource(f) and "S('BUDGET_MAINT_RESERVE_INR'" not in inspect.getsource(f), f
