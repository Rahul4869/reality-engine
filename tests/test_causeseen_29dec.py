"""The cause seen in one shot, one film power look with code lettering, and every non-ordinary being's expects."""
import copy

import pytest

from whatifs import core, paintbuy as PB, paintfilm as PF, paintplan as PP, paintlive as PL


@pytest.fixture(autouse=True)
def _cause_on():
    core.set_setting("CAUSE_SEEN_ON", "TRUE")
    yield


def _sheet(sid, kind, of, look, pairs, layout="row"):
    return {"id": sid, "kind": kind, "of": of, "look": look, "layout": layout, "ground": "green" if kind != "place" else "none",
            "fields": [{"name": n, "text": t} for n, t in pairs]}


def _fig(sid, of, look, p=("a", "b", "c", "d")):
    return _sheet(sid, "figure", of, look, [(f"{sid}_{x}", f"{of} {x}") for x in p], "grid")


def test_default_on_and_off_no_cause():
    assert core.DEFAULTS["CAUSE_SEEN_ON"][0] == "TRUE" and PP.cause_on()
    core.set_setting("CAUSE_SEEN_ON", "FALSE")
    row = {"n": 1, "say": "STOP", "strike": True}
    bad = [{"n": 1, "secs": 3, "layers": [{"alive": "h_a", "at": "left"}], "hits": []}]
    assert not PP._cause_faults(bad, {1: [row]})
    assert not PP._power_faults([{"layers": [{"power_look": {"what": "x"}}]}])


def test_cause_first_deed_must_be_one_shot_and_the_cut_is_refused():
    row = {"n": 1, "say": "STOP", "strike": True}
    first = {"n": 1, "secs": 3, "layers": [
        {"alive": "hero_a", "at": "left"},
        {"carries": "ball", "path": [[0, 0.25, 0.5], [3, 0.75, 0.5]], "hits": [{"t": 2.8, "at": [0.75, 0.5]}]},
        {"poses": ["truck_go", "truck_stop"], "at": "right", "when": [0, 2.9]}]}
    assert PP._cause_faults([first], {1: [row]}) == []
    two = [copy.deepcopy(first), {"n": 2, "secs": 3, "layers": [{"poses": ["truck_go", "truck_stop"], "at": "right", "when": [0, 2]}]}]
    F = PP._cause_faults(two, {1: [row], 2: [dict(row, n=2)]})
    assert any("shot 2" in x for x in F)
    cut = copy.deepcopy(first)
    cut["layers"] = [cut["layers"][0], {"carries": "ball", "path": [[0, 0.25, 0.5], [3, 0.75, 0.5]], "hits": [{"t": 2.8}]}]
    assert PP._cause_faults([cut], {1: [row]})


def test_cause_path_and_hit_are_checked():
    row = {"n": 1, "say": "STOP", "strike": True}
    shot = {"n": 1, "secs": 3, "layers": [
        {"alive": "hero_a", "at": "right"},
        {"carries": "ball", "path": [[0, 0.25, 0.5], [3, 0.75, 0.5]], "hits": [{"t": 1.0, "at": [0.75, 0.5]}]},
        {"poses": ["truck_go", "truck_stop"], "at": "right", "when": [0, 0.9]}]}
    assert any("start at the doer" in x or "end of its path" in x for x in PP._cause_faults([shot], {1: [row]}))


def test_later_target_alone_only_from_the_side_it_left():
    row = {"n": 1, "say": "STOP", "strike": True}
    first = {"n": 1, "secs": 3, "layers": [
        {"alive": "hero_a", "at": "left"},
        {"carries": "ball", "path": [[0, 0.25, 0.5], [3, 0.75, 0.5]], "hits": [{"t": 2.8, "at": [0.75, 0.5]}]},
        {"poses": ["truck_go", "truck_stop"], "at": "right", "when": [0, 2.9]}]}
    good = {"n": 2, "secs": 3, "layers": [
        {"carries": "ball", "path": [[0, 0.8, 0.5], [3, 0.75, 0.5]], "hits": [{"t": 2.7}]},
        {"poses": ["truck_go", "truck_stop"], "at": "right", "when": [0, 2.8]}]}
    wrong = copy.deepcopy(good); wrong["layers"][0]["path"][0][1] = 0.2
    assert PP._cause_faults([first, good], {1: [row], 2: [dict(row, n=2)]}) == []
    assert any("side it left" in x for x in PP._cause_faults([first, wrong], {1: [row], 2: [dict(row, n=2)]}))


def test_power_look_is_one_film_look_and_foe_colour_contrasts():
    look = {"what": "storm fire", "colour": "red", "sheet": "places"}
    assert PP._power_faults([{"layers": [{"power_look": look}]}]) == []
    changed = {"what": "storm ice", "colour": "blue", "sheet": "places"}
    assert PP._power_faults([{"layers": [{"power_look": look}, {"power_look": changed}]}])
    foe = {"what": "storm ice", "colour": "red", "sheet": "places"}
    assert PP._power_faults([{"power_look": look, "foe_power_look": foe}])


def test_spoken_power_is_drawn_by_code_as_loud_letters():
    look = {"what": "storm", "colour": "gold", "sheet": "places"}
    shot = {"n": 1, "secs": 3, "camera": "still", "say": "A storm, and STOP.", "power_look": look, "hits": [], "layers": [{"place": "shore"}, {"carries": "shore", "path": [[0.5, .2, .5], [1.5, .7, .5]]}]}
    files = {"shore": {"pic": "shore.png", "ground": "none", "eyes": []}}
    core.set_setting("PAINTED_ON", "TRUE")
    P = PP.plan(shot, files, [])
    assert P["letters"] and P["letters"][0]["text"] == "STORM" and P["letters"][0]["by"] == "code"
    assert all(x["text"] != "STOP" for x in P["letters"])
    assert (P["letters"][0]["t0"], P["letters"][0]["t1"]) == (0.5, 2.3)
    assert not PP.plan({**shot, "layers": [{"place": "shore"}]}, files, []).get("letters")      # nothing flies: no lettering
    assert not PP.plan({**shot, "say": "He waits, and STOP."}, files, []).get("letters")        # the power's word is not said: no lettering


def test_nonordinary_being_needs_expects_and_order_has_it():
    storm = _fig("fig_storm", "storm being", "A tall storm being of cloud and rain")
    F = PP.sheet_faults([storm], [])
    assert any("expects" in x and "storm" in x for x in F)
    storm["expects"] = ["body of cloud", "rain face", "long arms", "glowing eyes"]
    assert not [x for x in PP.sheet_faults([storm], []) if "expects" in x]
    o = PP.order(storm)
    assert "Expects" in o and "body of cloud" in o and "glowing eyes" in o
    storm["expects"] = ["one", "two"]
    assert any("4 to 6" in x for x in PP.sheet_faults([storm], []))


def test_bought_sheet_look_asks_the_name_free_question(monkeypatch):
    seen = []
    def fake_ask(look, system, prompt, images, episode):
        seen.append(prompt)
        return {"fields": [{}], "same": True, "called": "rain giant"}
    monkeypatch.setattr(PB, "_images", lambda paths: ["img"])
    monkeypatch.setattr(PB, "_ask", fake_ask)
    monkeypatch.setattr(PB, "_clean", lambda ans, path, kind, ground: {"called": ans.get("called")})
    sheet = _fig("fig_storm", "storm being", "A storm being")
    got, same, called = PB._points_sheet(["a.png"], sheet, None, "")
    assert same is True and got
    assert called == "rain giant"
    assert any("without its name, what would you call this being?" in x for x in seen)
    assert not PB._called_is_name("storm being", called)
    assert PB._called_is_name("storm being", "a storm being")


def test_hit_time_is_film_seconds():
    row = {"n": 1, "say": "STOP", "strike": True}
    shot = {"n": 3, "t0": 6.0, "secs": 3, "layers": [
        {"alive": "hero_a", "at": "left"},
        {"carries": "ball", "path": [[0, 0.25, 0.5], [3, 0.75, 0.5]], "hits": [{"t": 8.5, "at": [0.75, 0.5]}]},
        {"poses": ["truck_go", "truck_stop"], "at": "right", "when": [0, 2.6]}]}
    assert PP._cause_faults([shot], {3: [dict(row, n=3)]}) == []
    cut = copy.deepcopy(shot)
    cut["layers"][2]["when"] = [0, 1.2]
    F = PP._cause_faults([cut], {3: [dict(row, n=3)]})
    assert any("target must change" in x for x in F)


def test_force_names_are_nonordinary():
    for nm in ("wind", "winter", "frost", "fire", "sea", "sun", "death", "gravity", "time"):
        sh = _fig("fig_" + nm.lower(), nm, f"A {nm}")
        F = PP.sheet_faults([sh], [])
        assert any("expects" in x for x in F), nm


def test_sheet_power_look_copies_are_ignored():
    s1 = {"power_look": {"what": "a", "colour": "red", "sheet": "s"}}
    s2 = {"power_look": {"what": "b", "colour": "blue", "sheet": "s"}}
    assert PP._power_faults([], [s1, s2]) == []


def test_sheets_system_asks_power_look_only_with_a_power():
    txt = PP.sheets_system()
    assert '"power_look"' not in txt
    look = {"what": "storm", "colour": "red", "sheet": "s"}
    txt2 = PP.sheets_system(None, power_look=look)
    assert '"power_look"' in txt2
    assert "The film has one power_look table" in txt2
    assert "things that fly" in txt2


def test_paper_rows_carry_strike_and_moment():
    script = {"lines": [{"who": "a", "say": "x", "strike": True}, {"who": "b", "say": "y", "moment": True}]}
    ps = PF.paper_shots(script)
    assert ps[0].get("strike") is True
    assert ps[1].get("moment") is True and ps[1].get("big") is True


def test_the_planner_is_asked_for_the_power_look_from_the_papers_own_word(monkeypatch):
    """The live road: the rows carry no power_look; the paper's "power" alone brings the ask."""
    seen = []
    monkeypatch.setattr(PP, "on", lambda: True)
    monkeypatch.setattr(PP.CW, "ask_read", lambda purse, ask, step, system, prompt, read, **k: seen.append(system) or [])
    for power in (False, True):
        PP.sheets([{"n": 1, "who": "a", "place": "p", "say": "s", "seen": "s", "secs": 3}], None, ask=lambda *a: None, power=power)
    assert '"power_look"' not in seen[0] and '"power_look"' in seen[1]


@pytest.mark.parametrize("second", ["other name", "not sold", "not the same"])
def test_a_name_miss_asks_once_and_never_loses_the_sheet(monkeypatch, tmp_path, second):
    buys = []

    def buy(fid, sheet, folder, **k):
        buys.append(sheet["text"])
        if len(buys) == 2 and second == "not sold": return None
        p = tmp_path / "sheet.png"; p.write_bytes(b"first" if len(buys) == 1 else b"second"); return str(p)

    def cut(path, sheet, folder, **k):
        f = tmp_path / "field.png"; f.write_bytes(open(path, "rb").read())
        return {"faults": [], "fields": [{"file": str(f)}]}

    looks = []

    def look_at(files, sheet, look, ep):
        looks.append(1)
        return [{}], not (len(looks) == 2 and second == "not the same"), "rain giant"

    monkeypatch.setattr(PB, "buy_sheet", buy)
    monkeypatch.setattr(PB, "cut", cut)
    monkeypatch.setattr(PB, "_points_sheet", look_at)
    monkeypatch.setattr(PB, "_remember", lambda *a: None)
    sheet = dict(_fig("fig_storm", "storm being", "A storm being"), expects=["a", "b", "c", "d"], text="paint it")
    rec = PB.sheet_ready("F1", sheet, str(tmp_path), buy=lambda *a: None)
    assert len(buys) == 2 and "called this being" in buys[1]
    assert rec["ready"] is True
    kept = open(rec["sheet_file"], "rb").read()
    assert kept == (b"second" if second == "other name" else b"first")


def test_a_cause_fault_is_a_note_and_never_a_safe_shot():
    F = PP._cause_faults([{"n": 1, "secs": 3, "cause": True, "layers": [{"alive": "h_a", "at": "left"}], "hits": []}], {1: [{"n": 1, "strike": True}]}, [])
    assert F and all(PP.taste(x) for x in F)
