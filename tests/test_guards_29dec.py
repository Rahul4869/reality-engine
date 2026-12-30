"""M15b: one small test for each unguarded line that matters to what is SEEN or PAID: the planner's laws and repairs, money kept back,
a second purchase, public or private. Offline: fakes everywhere, no key, no net."""
import copy, datetime as dt, json, os, types
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, paintbuy as PB, paintfilm as PF, paintplan as PP, sellers as SL
from tests.test_getthrough_29dec import _good, _rows
from tests.test_paintfilm_28dec import clean_paint, road, script_of, seed, lines9      # noqa: F401 (fixtures)
from tests.test_painted_audit_3 import painted      # noqa: F401 (fixture)
from tests.test_safecount_29dec import NAMES, _film, _shot

NOW = dt.datetime(2026, 12, 29, 9, 0, tzinfo=dt.timezone.utc)


class Stop(BaseException):
    pass


def stop(*a, **k):
    raise Stop()


# ------------------------------------------------------------------ the planner's laws: seen on the screen, or a second ask paid
def _sheet(**more):
    return dict({"id": "s", "kind": "figure", "of": "storm", "look": "a storm being", "layout": "row",
                 "fields": [{"name": f"storm_{i}", "text": "storm leaps, seen from the side"} for i in range(4)]}, **more)


def test_the_same_feature_twice_is_not_four_features():
    said = PP.sheet_faults([_sheet(expects=["grey cloak", "Grey cloak", "white eyes", "long beard"])], [])
    assert any("same feature twice" in f for f in said)


def test_a_power_look_that_lacks_its_colour_is_named():
    shots = [{"n": 1, "power_look": {"what": "a shout", "sheet": "s"}}]
    assert any("table with what, colour and sheet" in f for f in PP._power_faults(shots))


def test_crimson_is_red_so_the_foe_may_not_wear_it():
    hero = {"what": "a flame", "colour": "bright red", "sheet": "a"}
    foe = {"what": "a flame", "colour": "crimson", "sheet": "b"}
    said = PP._power_faults([{"n": 1, "power_look": hero}, {"n": 2, "foe_power_look": foe}])
    assert any("contrast" in f for f in said)


def test_a_figure_sheet_is_never_used_as_a_force():
    sheets = PP._norm_sheets(_good()["sheets"], _rows())
    layer = {"force": "fig_ana", "path": [[.1, .5, .3], [.9, .5, .4]], "go": [0, 1], "end": "hit"}
    said = PP._force_layer_faults(layer, 1, "", {}, 3.0, sheets)
    assert any("cannot be used as a force" in f for f in said)


def test_no_writing_reaches_the_picture_order_through_expects(monkeypatch, setting):
    setting("PAINTED_ON", "TRUE")
    d = _good()
    d["sheets"][0]["expects"] = ["red coat", "dark hair", "tall", "green eyes", "a sign saying HERO on her back"]
    got = PP.sheets(_rows(), ask=lambda *a, **k: copy.deepcopy(d))
    assert "HERO" not in PP.order(got[0]) and len(got[0]["expects"]) == 4


def test_a_force_layer_with_wrong_times_and_words_is_put_right():
    shot = {"n": 1, "lines": [1], "t0": 0, "t1": 3, "camera": "push", "hits": [],
            "layers": [{"place": "yard_as"}, {"force": "f", "path": [[.1, .5, .3], [.9, .5, .4]], "go": [5, 1], "end": "boom", "say": "yes"}]}
    sheets = [{"id": "f", "kind": "force", "of": "ben", "fields": [{"name": "front", "text": "x"}]}]
    got = PP._read_clock_shots({"shots": [shot]}, [{"n": 1}], [(0.0, 3.0)], [0], 1, sheets)[0]["layers"][1]
    assert 0 <= got["go"][0] < got["go"][1] <= 3 and got["end"] == "hit" and got["say"] is False


def test_a_mend_without_a_voice_clock_takes_no_safe_shot_either(painted, monkeypatch):
    script = {"lines": [{"who": "Ana", "say": "a"}], "rows": [], "painted": {"sheets": [], "fields": {}, "shots": [{"n": 1, "secs": 3}], "plans": [{}]}}
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(PP, "shots", lambda *a, **k: [{"n": 1, "secs": 3, "safe": True, "camera": "push", "layers": [{"piece": "sky", "cover": True}], "hits": []}])
    assert PF.replan(painted, script, [0]) == [] and script["painted"]["shots"] == [{"n": 1, "secs": 3}]


# ------------------------------------------------------------------ money kept back
def _parts(monkeypatch, setting):
    from whatifs import besidehit as BH, viewer as VW
    setting("MASTERS_ON", "FALSE")
    monkeypatch.setattr(CF, "look_inr", lambda *a, **k: 1.0)
    monkeypatch.setattr(CF, "door_inr", lambda *a, **k: 2.0)
    monkeypatch.setattr(CF, "viewer_usual", lambda: 10.0)
    monkeypatch.setattr(VW, "on", lambda: True)
    monkeypatch.setattr(BH, "on", lambda: True)
    monkeypatch.setattr(BH, "inr", lambda: 100.0)


def test_what_may_never_fall_holds_the_viewer_and_the_beside_hit_look(monkeypatch, setting):
    _parts(monkeypatch, setting)
    assert PF._never_falls({}, 500.0) == 113.0
    assert PF._never_falls({"viewer_done": True}, 500.0) == 103.0


def _purse(monkeypatch, spent=0.0, top=float("inf")):
    from whatifs import eyemend as EYE
    monkeypatch.setattr(EYE, "usual_inr", lambda p, sec: 5.0)      # M14 (joined): the stranger's second look yields first, so no painter sum keeps it
    monkeypatch.setattr(PF, "_never_falls", lambda p, sec: 100.0)
    monkeypatch.setattr(PF, "ask_usual", lambda step: 10.0)
    monkeypatch.setattr(PF, "shot_parts", lambda *a: 2)
    monkeypatch.setattr(CF, "drawn_later_inr", lambda p, sec: 1000.0)
    monkeypatch.setattr(CF, "look_inr", lambda *a, **k: 1.0)
    monkeypatch.setattr(PF, "_purse", lambda p, after="voice": types.SimpleNamespace(ep="E", spent=lambda ep: spent, stop=top, keep=0.0))


def test_the_shot_ask_keeps_the_later_steps_and_the_other_parts(monkeypatch):
    _purse(monkeypatch)
    purse = PF._ask_purse({"id": "E"})
    purse.keep_for(2)
    assert purse.keep == 120.0 and purse.all_usual == 1025.0


@pytest.mark.parametrize("top, may", [(2000.0, True), (1500.0, False)])
def test_notes_alone_are_mended_only_from_spare_money(monkeypatch, top, may):
    _purse(monkeypatch, spent=600.0, top=top)
    assert PF._ask_purse({"id": "E"}).note_room() is may


def test_the_sheet_ask_keeps_the_sheets_the_shots_and_the_later_steps(monkeypatch):
    from whatifs import costguard as CG
    _purse(monkeypatch)
    monkeypatch.setattr(CF, "_out", lambda fid: 0.0)
    monkeypatch.setattr(CF, "pictures_most", lambda p: 0)
    monkeypatch.setattr(CF, "half_picture_on", lambda p: False)
    monkeypatch.setattr(CG, "paid_steps", lambda *a, **k: [{"key": "painted_sheets", "inr": 50.0}])
    purse = PF._sheet_purse({"id": "E"})
    assert purse.keep == 170.0 and purse.all_usual == 1075.0


def test_a_sheet_the_stop_refuses_is_not_paid(monkeypatch):
    def held(*a):
        raise CF.Held("money: no room")
    monkeypatch.setattr(CF, "_pays", held)
    assert PF._sheet_pays({"id": "E"}, 5.0) is False


def test_a_mend_the_stop_refuses_asks_nothing(painted, monkeypatch):
    script, v = _film()
    script["painted"].update(shots=[_shot(i) for i in range(1, 15)])
    def held(*a):
        raise CF.Held("money: no room")
    monkeypatch.setattr(CF, "_pays", held)
    monkeypatch.setattr(PP, "shots", stop)
    assert PF.replan(painted, script, [2], v=v) == []


# ------------------------------------------------------------------ never bought twice
def _order(**more):
    return dict({"id": "fig_ana", "kind": "figure", "of": "ana", "ground": "green", "layout": "row", "text": "PAINT IT",
                 "fields": [{"name": n, "text": n} for n in NAMES]}, **more)


def test_a_sheet_that_lies_on_the_disk_is_not_bought_again(tmp_path):
    path = tmp_path / PB.sheet_name("SCG1", "fig_ana")
    path.write_bytes(b"the painting")
    assert PB.buy_sheet("SCG1", _order(), str(tmp_path), buy=stop, pays=lambda n: True) == str(path)


def test_without_a_film_paper_nothing_is_bought():
    assert PB._pays("SCNOPAPER", 5.0) is False


def test_a_sheet_is_painted_twice_at_most(tmp_path):
    from PIL import Image
    calls = []

    def buy(kind, text, ep, path, refs=(), **kw):
        calls.append(1)
        Image.new("RGB", (800, 450), (0, 255, 0)).save(path)
    got = PB.sheet_ready("SCG2", _order(), str(tmp_path), buy=buy, pays=lambda n: True)
    assert len(calls) == 2 and not got["ready"]


def test_a_moment_sheet_is_not_looked_at_without_room(tmp_path, monkeypatch):
    monkeypatch.setattr(PB, "cut", lambda *a, **k: {"faults": [], "fields": [], "ground_line": None})
    monkeypatch.setattr(PB, "_check_moment", stop)
    room = iter([True, False])

    def buy(kind, text, ep, path, refs=(), **kw):
        open(path, "wb").write(b"x")
    mom = _order(id="mom", kind="place", ground="none", layout="grid", moment=True, beings=["ana"])
    assert PB.sheet_ready("SCG3", mom, str(tmp_path), buy=buy, pays=lambda n: next(room))["ready"]


def test_a_refused_order_is_not_tried_again_in_another_size(tmp_path):
    class Refused(Exception):
        pass
    calls = []

    def buy(*a, **k):
        calls.append(1)
        raise Refused("no")
    assert PB.buy_sheet("SCG4", _order(), str(tmp_path), buy=buy, pays=lambda n: True) is None and len(calls) == 1


def test_an_order_already_out_is_read_whatever_the_stop_says(tmp_path, monkeypatch, setting):
    setting("PICTURE_HALF_PRICE_ON", "TRUE")
    monkeypatch.setattr(SL, "pic_later_active", lambda *a: True)
    monkeypatch.setattr(SL, "pic_known", lambda *a: True)
    monkeypatch.setattr(SL, "picture_later", lambda k, text, ep, path, **kw: open(path, "wb").write(b"x"))
    monkeypatch.setattr(PB, "_pays", lambda *a: False)
    assert PB.buy_sheet("SCG5", _order(), str(tmp_path), paper={"id": "SCG5"})


def _batch(monkeypatch, known):
    monkeypatch.setattr(SL, "picture_later_on", lambda p: True)
    monkeypatch.setattr(SL, "pic_known", lambda slot: known(slot))
    monkeypatch.setattr(CF, "_pays", lambda *a: None)


def _two_sheets():
    script, v = _film()
    one = script["painted"]["sheets"][0]
    script["painted"] = {"sheets": [dict(_order(id=i), ready=False) for i in ("a", "b")], "fields": {}, "shots": [], "plans": []}
    return script, v


def test_a_lost_sheet_is_not_ordered_again(painted, monkeypatch, tmp_path):
    script, v = _two_sheets()
    painted["painted_lost"] = ["a"]
    ordered = []
    _batch(monkeypatch, lambda slot: False)

    def buy_sheet(fid, sheet, wd, **kw):
        ordered.append(sheet["id"])
        raise Stop()
    monkeypatch.setattr(PB, "buy_sheet", buy_sheet)
    with pytest.raises(Stop):
        PF.prepare(painted, script, v, str(tmp_path), ask=stop)
    assert ordered == ["b"]


def test_the_second_order_of_a_sheet_is_a_second_picture(painted, monkeypatch, tmp_path):
    script, v = _two_sheets()
    forced = []
    _batch(monkeypatch, lambda slot: slot.endswith("|a|0"))

    def sheet_ready(fid, sheet, wd, defer_retry=None, **kw):
        if defer_retry is not None:
            defer_retry.append((sheet, dict(sheet), 1, "torn"))

    def buy_sheet(fid, sheet, wd, force=False, **kw):
        forced.append((sheet["id"], force))
        if sheet["id"] == "a":
            raise Stop()
    monkeypatch.setattr(PB, "sheet_ready", sheet_ready)
    monkeypatch.setattr(PB, "buy_sheet", buy_sheet)
    with pytest.raises(Stop):
        PF.prepare(painted, script, v, str(tmp_path), ask=stop)
    assert ("a", True) in forced


def test_the_shot_ask_is_written_down_before_it_is_paid(painted, monkeypatch, tmp_path):
    script, v = _film()
    monkeypatch.setattr(PP, "shots", stop)
    with pytest.raises(Stop):
        PF.prepare(painted, script, v, str(tmp_path), ask=stop)
    assert painted["out"] == "paint-ask-shots"


def test_a_killed_painted_call_is_marked_lost(painted, monkeypatch, tmp_path):
    painted["out"] = "paint-fig_ana"
    monkeypatch.setattr(CF, "_pays", stop)
    with pytest.raises(Stop):
        CF.make(painted, str(tmp_path), NOW, have={})
    assert painted["painted_lost"] == ["fig_ana"] and "out" not in painted


# ------------------------------------------------------------------ public or private
def _sending(monkeypatch, tmp_path, tried, handfile=None):
    """send() of a passed film whose upload may or may not have begun; returns what was uploaded."""
    from whatifs import publish as PUB, release as REL, setfilm as SF
    sent = []
    monkeypatch.setattr(CF, "WORK", str(tmp_path))
    monkeypatch.setattr(CF, "_tried", lambda fid: dict(tried))
    monkeypatch.setattr(CF, "_try", lambda *a: None)
    monkeypatch.setattr(CF, "_handfile", lambda fid: handfile or {})
    monkeypatch.setattr(CF, "_found", lambda *a: None)
    monkeypatch.setattr(CF, "_by_hand_road", lambda *a: None)
    monkeypatch.setattr(CF, "_words", lambda *a: ("words", []))
    monkeypatch.setattr(CF, "publish_slot", lambda now, *a: "2026-12-31T15:00:00Z")
    monkeypatch.setattr(CF, "_went", lambda row, got, *a: got)
    monkeypatch.setattr(REL, "master", lambda row: ("film.mp4", "sha"))
    monkeypatch.setattr(SF, "_back", lambda *a: {})
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: sent.append(k) or "vid")
    from whatifs import spinoff as SPO
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: sent.append({"privacy": "public-door"}) or {"yt_id": "vid", "status": "POSTED"})
    os.makedirs(tmp_path / "SCSEND", exist_ok=True)
    (tmp_path / "SCSEND" / "comic.json").write_text("{}")
    return sent


def test_a_private_upload_sent_again_stays_private(monkeypatch, tmp_path):
    sent = _sending(monkeypatch, tmp_path, {"private": True, "after": core.iso(NOW - dt.timedelta(days=2)), "n": 0, "sha": "sha"})
    got = CF.send({"id": "SCSEND", "status": CF.SENDING, "title": "t", "sec": 500}, False, NOW)
    assert [k["privacy"] for k in sent] == ["private"] and got["status"].startswith("PRIVATE")


def test_a_handed_film_without_a_future_hour_goes_up_private(monkeypatch, tmp_path):
    sent = _sending(monkeypatch, tmp_path, {}, handfile={"desc": "d", "tags": [], "at": core.iso(NOW - dt.timedelta(days=1))})
    got = CF.send({"id": "SCSEND", "status": "passed", "title": "t", "sec": 500, "cover": ""}, False, NOW)
    assert got["status"].startswith("PRIVATE") and not sent[0].get("publish_at")


def test_a_film_the_door_refuses_is_not_passed_on(road, monkeypatch):
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "verdict", lambda fid: ("fail", {}))
    monkeypatch.setattr(DOOR, "_rows", lambda *a: [{}])
    monkeypatch.setattr(DOOR, "_ev", lambda row: {})
    monkeypatch.setattr(CF, "_again", lambda *a: False)
    p = seed("SCGDOOR", road.wd, script_of(lines9()))
    with pytest.raises(CF.Waits):
        CF.make(p, road.wd, NOW, have={"script": {}})
    with pytest.raises(CF.DoorNo):
        CF.make(p, road.wd, NOW)
