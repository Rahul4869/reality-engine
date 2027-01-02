"""The painted film's plan, second step: layouts, move sheets, views, cuts inside a shot, the clock after the voices, hits and the look at the whole. A script of 24 lines (two people, one a storm; one strike, one climax) through a fake model, whole."""
import copy

import pytest

from whatifs import comicwrite as CW, core, paintplan as PP, paintshot, poses as PO
from whatifs import paintlive as PL


def L(n, who, place, say, seen, **kw):
    d = {"n": n, "who": who, "place": place, "say": say, "seen": seen}
    d.update(kw)
    return d

LINES = [
    L(1, "keeper", "lighthouse top", "The lamp holds for the night tide.", "keeper stands by the great lamp and lantern at the lighthouse top, storm far over the shore"),
    L(2, "storm", "shore", "The sea will take the shore road tonight.", "storm rises over the rocky shore and pushes at the lighthouse door, keeper watches from the lamp"),
    L(3, "keeper", "lighthouse top", "I keep this light for every boat.", "keeper holds the rope by the lamp lantern, storm leans over the shore"),
    L(4, "keeper", "lighthouse top", "Climb and take the lantern, storm.", "keeper laughs by the lamp and rope, storm below at the shore door"),
    L(5, "storm", "shore", "Give me the light and the stone road.", "storm pushes forward over the shore, keeper at the lighthouse lamp"),
    L(6, "", "shore", "The tide presses the door and stone.", "storm leans over the shore door, keeper holds the lantern rope"),
    L(7, "keeper", "lighthouse top", "You will not take my lamp, storm.", "keeper faces the storm with the lantern lamp, rope in hand", size="face"),
    L(8, "storm", "shore", "Keeper, the stone road is mine.", "storm face close over the shore, lantern glow near the door", size="face"),
    L(9, "keeper", "lighthouse top", "The rope holds the lamp to the stone.", "keeper coils the rope by the lamp lantern, storm over the shore"),
    L(10, "keeper", "lighthouse top", "Now the lamp chain snaps the tide back.", "keeper yanks the lantern chain, lamp flares, storm recoils over the shore rope", strike=True, sounds=["metal_clang"]),
    L(11, "storm", "shore", "The waves climb the lighthouse stone.", "storm pushes waves at the lighthouse door and lamp, keeper pulls the rope"),
    L(12, "storm", "shore", "The sea takes the stone and the shore and the road and the boats tonight.", "storm surge covers the shore and lighthouse door, keeper holds lamp lantern rope", sounds=["wind_whistle"]),
    L(13, "keeper", "lighthouse top", "The lamp still burns for the boats.", "keeper stands by the great lamp, lantern rope coiled, storm far over shore"),
    L(14, "keeper", "lighthouse top", "The light holds a moment more, lantern.", "keeper raises the lantern lamp, rope taut, storm over the shore stone", moment=True, sounds=["lamp_chain"]),
    L(15, "storm", "shore", "The tide takes the boat road home.", "storm drags water over the shore stone, keeper watches lamp lantern"),
    L(16, "", "shore", "SILENCE [storm waits over the shore, keeper holds the lamp, 2]", "storm waits over the shore, keeper holds the lamp lantern rope"),
    L(17, "keeper", "lighthouse top", "Every boat finds the lamp tonight.", "keeper lights the great lamp, lantern and rope by his hand, storm over shore"),
    L(18, "storm", "shore", "Now the sea takes the lighthouse itself.", "storm surges over the lighthouse door and lamp, keeper hangs on the rope lantern", climax=True, sounds=["door_slam"]),
    L(19, "keeper", "lighthouse top", "The stone holds, and so does the rope.", "keeper braces the rope by the lamp lantern, storm recoils from the shore door"),
    L(20, "storm", "shore", "I turn and leave the shore to you.", "storm seen from behind walking away over the shore, keeper at the lighthouse lamp"),
    L(21, "storm", "shore", "The sea goes back from the stone.", "storm from behind walking away from the shore door, keeper holds the lantern"),
    L(22, "keeper", "lighthouse top", "You took the road, not the light.", "keeper faces the shore and storm, lamp lantern rope bright"),
    L(23, "storm", "shore", "The night keeps what the lamp gives.", "storm settles over the shore stone, keeper by the lighthouse lamp lantern"),
    L(24, "keeper", "lighthouse top", "Then we both keep the light tonight.", "keeper and storm by the great lamp lantern rope at the lighthouse, shore calm below"),
]
DURS = [1.6] * 24
DURS[11] = 8.0
KEEPER_LOOK = "An old keeper in a green coat, grey beard, tall and thin"
STORM_LOOK = "A tall storm being of dark cloud, face of rain"


def _sheet(sid, kind, of, look, pairs, layout, ground="green"):
    return {"id": sid, "kind": kind, "of": of, "look": look, "layout": layout, "ground": ground,
            "fields": [{"name": n, "text": t + (", seen from the side" if kind == "figure" and "behind" not in t else "")} for n, t in pairs]}

GOOD = {"sheets": [
    _sheet("fig_keeper", "figure", "keeper", KEEPER_LOOK, [
        ("keeper_stand", "keeper standing tall in three-quarter front view"), ("keeper_laughs", "keeper laughing with mouth wide"),
        ("keeper_resists", "keeper resisting with both arms raised"), ("keeper_down", "keeper forced down on one knee")], "row"),
    _sheet("fig_storm", "figure", "storm", STORM_LOOK, [
        ("storm_stand", "storm being standing tall"), ("storm_rise", "storm being rising with arms wide"),
        ("storm_push", "storm being pushing forward"), ("storm_lean", "storm being leaning down")], "row"),
    _sheet("fig_storm_back", "figure", "storm", STORM_LOOK, [
        ("storm_back_stand", "storm seen from behind standing tall"), ("storm_back_arm", "storm from behind with arm raised"),
        ("storm_back_walk", "storm walking away from behind"), ("storm_back_knee", "storm from behind on one knee")], "row"),
    _sheet("faces_keeper", "faces", "keeper", KEEPER_LOOK, [
        ("keeper_still", "keeper still face with mouth shut"), ("keeper_speaking", "keeper speaking with mouth open"),
        ("keeper_afraid", "keeper afraid face"), ("keeper_stern", "keeper stern face")], "grid"),
    _sheet("faces_storm", "faces", "storm", STORM_LOOK, [
        ("storm_still", "storm still face with mouth shut"), ("storm_speaking", "storm speaking with mouth open"),
        ("storm_angry", "storm angry face"), ("storm_smug", "storm smug face")], "grid"),
    _sheet("move_keeper", "move", "keeper", KEEPER_LOOK, [
        ("keeper_swing_begins", "keeper begins the swing with the lantern chain"), ("keeper_swing_third", "keeper a third through the lantern swing"),
        ("keeper_swing_twothirds", "keeper two thirds through the lantern swing"), ("keeper_swing_beforeend", "keeper just before the end of the lantern swing"),
        ("keeper_swing_end", "keeper at the end of the lantern swing"), ("keeper_swing_after", "keeper after the lantern swing, rope taut")], "six"),
    _sheet("move_storm", "move", "storm", STORM_LOOK, [
        ("storm_surge_begins", "storm begins to surge over the shore"), ("storm_surge_third", "storm a third through the surge over the shore"),
        ("storm_surge_twothirds", "storm two thirds through the surge over the shore"), ("storm_surge_beforeend", "storm just before the end of the surge"),
        ("storm_surge_end", "storm at the end of the surge at the lighthouse door"), ("storm_surge_after", "storm after the surge over the shore")], "six"),
    _sheet("place_lighthouse", "place", "lighthouse top", "A lighthouse top room with a great lamp", [
        ("lighthouse_as", "the lighthouse top as it is"), ("lighthouse_changed", "the lighthouse top shaken by wind"),
        ("lighthouse_below", "the lighthouse seen from below"), ("lighthouse_far", "the lighthouse seen from far")], "grid", "none"),
    _sheet("place_shore", "place", "shore", "A rocky shore under open sky", [
        ("shore_as", "the shore as it is"), ("shore_changed", "the shore washed by big waves"),
        ("shore_below", "the shore seen from below"), ("shore_far", "the shore seen from far")], "grid", "none"),
    _sheet("props", "things", "props", "Plain sea props, each one alone", [
        ("lantern", "one lantern alone"), ("rope", "one coiled rope alone"),
        ("lamp", "one great lamp alone"), ("door", "one heavy door alone")], "grid"),
]}

STORM_EXPECTS = ["body of dark cloud", "face of rain", "arms of wind", "voice of thunder"]
for _s in GOOD["sheets"]:
    if _s.get("of") == "storm": _s["expects"] = list(STORM_EXPECTS)


def _clock(lines, durs=None):
    words, out, t = [], [], 0.0
    for i, row in enumerate(lines):
        dur = (durs[i] if durs else 1.6); first = len(words)
        if CW.silent_s(row) is not None:
            words.append({"w": "", "t0": round(t, 3), "t1": round(t + dur, 3)})
        else:
            ws = str(row.get("say") or "").split()
            for j, w in enumerate(ws):
                words.append({"w": w, "t0": round(t + dur * j / len(ws), 3), "t1": round(t + dur * (j + 1) / len(ws), 3)})
        out.append({"first": first, "last": len(words) - 1, "who": str(row.get("who") or "")}); t += dur
    return {"words": words, "lines": out}


CLOCK = _clock(LINES, DURS)
TIMES, END = CW.times(CLOCK)


def _clock_reply(lines, times):
    """A good fake model's clock shots: one shot a group, mostly poses, some faces."""
    groups = PP._clock_groups(lines, times); orders = PP._order_ns(lines); out = []
    fig = {"keeper": ["keeper_laughs", "keeper_resists"], "storm": ["storm_rise", "storm_push"]}
    alive = {"keeper": "keeper_stand", "storm": "storm_stand"}
    face = {"keeper": "keeper_speaking", "storm": "storm_speaking"}
    for gi, g in enumerate(groups):
        rows = [lines[i] for i in g["lines"]]
        who = next((str(r.get("who") or "") for r in rows if r.get("who")), "keeper")
        if who not in ("keeper", "storm"): who = "keeper"
        other = "storm" if who == "keeper" else "keeper"
        place_f = "lighthouse_as" if str(rows[0].get("place") or "").lower().startswith("lighthouse") else "shore_as"
        secs = round(g["t1"] - g["t0"], 3); layers = [{"place": place_f}]
        if any(r.get("strike") for r in rows):
            layers.append({"poses": ["keeper_swing_begins", "keeper_swing_third", "keeper_swing_twothirds", "keeper_swing_beforeend"], "when": [0, 0.8, 1.6, 2.4], "travel": True})
        elif any(r.get("climax") for r in rows):
            layers.append({"poses": ["storm_surge_begins", "storm_surge_third", "storm_surge_twothirds", "storm_surge_beforeend"], "when": [0, 0.8, 1.6, 2.4], "travel": True})
        elif any(r.get("moment") for r in rows):
            layers.append({"poses": fig[who], "when": [0, round(secs / 2, 3)]})
        elif gi % 4 == 3:
            layers.append({"poses": fig[who], "when": [0, round(secs / 2, 3)]})
        else:
            layers.append({"poses": fig[who], "when": [0, round(secs / 2, 3)]})
        if gi % 3 == 1 and not any(r.get("strike") for r in rows):
            layers.append({"face": face[other], "speaks": False})
        hits = []
        for idx in g["lines"]:
            for snd in (lines[idx].get("sounds") or []):
                ht = round(times[idx][0] + 0.2, 3)
                if g["t0"] - 1e-9 <= ht < g["t1"]: hits.append({"t": ht, "what": snd})
        if any(r.get("strike") or r.get("climax") or r.get("moment") for r in rows):      # 29 Dec 2026, the cause is seen: a deed shows the doer, a thing that flies from him, its hit on the target, and the target changed after it
            cause_t = round(secs * 0.75, 3)
            foe = "keeper" if any(r.get("climax") for r in rows) and not any(r.get("strike") for r in rows) else ("storm" if any(r.get("strike") for r in rows) else other)
            layers.append({"poses": fig[foe], "when": [0, cause_t]})
            layers.append({"carries": "lantern", "path": [[0, 0.4, 0.5], [cause_t, 0.6, 0.5]], "hits": [{"t": round(g["t0"] + cause_t, 3), "at": [0.6, 0.5]}]})
        shot = {"n": gi + 1, "lines": [i + 1 for i in g["lines"]], "t0": g["t0"], "t1": g["t1"], "secs": secs,
                "layers": layers, "camera": ["push", "still", "rise", "pull"][gi % 4], "words": who, "hits": hits}
        if orders & {lines[i]["n"] for i in g["lines"]}:
            shot["tremble"] = 0.5; layers[-1] = dict(layers[-1], tremble=0.5)
        if gi == 2:
            half = round(secs / 2, 3)
            shot["cuts"] = [
                {"secs": half, "layers": [{"place": place_f}, {"poses": fig[who], "when": [0, round(secs / 4, 3)]}], "camera": "push", "size": "whole"},
                {"secs": round(secs - half, 3), "layers": [{"place": place_f}, {"face": face[other], "speaks": False}], "camera": "still", "size": "face"}]
            shot["layers"] = shot["cuts"][0]["layers"]; shot["camera"] = "push"
        out.append(shot)
    return {"shots": out}


GOOD_CLOCK_SHOTS = _clock_reply(LINES, TIMES)


class FakeAsk:
    def __init__(self, sheets=(), shots=()):
        self.q = {"paint_sheets": list(sheets), "paint_shots": list(shots)}; self.calls = []

    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
        self.calls.append({"role": role, "prompt": prompt, "system": system, "step": step})
        if not self.q.get(step): raise AssertionError(f"unexpected ask {step}")
        return copy.deepcopy(self.q[step].pop(0))

    def n(self, step): return sum(1 for c in self.calls if c["step"] == step)


def _purse(): return CW.Purse("EP_PAINT2", spent=lambda ep: 0, keep=0, stop=10 ** 9)


def _sheets(setting, fake=None):
    setting("PAINTED_ON", "TRUE"); fake = fake or FakeAsk(sheets=[GOOD])
    return PP.sheets(LINES, _purse(), fake), fake


def _shot_covering(shots, line_no):
    return next(s for s in shots if line_no in s["lines"])


# ---------------------------------------------------------------- cells, layouts, order

def test_moves_cell_default_three(setting):
    assert core.DEFAULTS["PAINT_MOVES_MAX"][0] == "3"
    assert PP._moves_max() == 3
    setting("PAINT_MOVES_MAX", "1"); assert PP._moves_max() == 1


def test_off_asks_nothing_clock_too(setting):
    setting("PAINTED_ON", "FALSE"); fake = FakeAsk()
    assert PP.sheets(LINES, _purse(), fake) == []
    assert PP.shots(LINES, [], CLOCK, _purse(), fake) == []
    assert fake.calls == []


def test_layouts_and_order_words(setting):
    got, _ = _sheets(setting); by = {s["id"]: s for s in got}
    assert by["fig_keeper"]["layout"] == "row" and by["fig_storm_back"]["layout"] == "row"
    assert by["faces_keeper"]["layout"] == "grid" and by["place_shore"]["layout"] == "grid" and by["props"]["layout"] == "grid"
    assert by["move_keeper"]["layout"] == "six" and len(by["move_keeper"]["fields"]) == 6
    assert PP.sheet_faults(GOOD["sheets"], LINES) == []
    row = PP.order(by["fig_keeper"])
    assert "four equal tall fields side by side, the figure fills nine tenths of the height" in row
    assert "one warm light from the right, quiet cool shadow from the left" in row and "rim light" not in row      # 2 Jan 2027: the grown-up look has no coloured rim light (the owner's order of this day)
    for i in (1, 2, 3, 4): assert f"field {i}" in row
    assert row.index("field 1") < row.index("field 4") and "No catalogue poses" in row
    grid = PP.order(by["faces_keeper"])
    assert "four equal fields, two above, two below" in grid and "field 4" in grid and "top left" in grid
    six = PP.order(by["move_keeper"])
    assert "six equal fields, three above, three below" in six
    for stage in ("begins", "a third", "two thirds", "just before the end", "the end", "after"): assert stage in six
    for i in (1, 6): assert f"field {i}" in six
    back = PP.order(by["fig_storm_back"])
    assert "from behind" in back and "walking away" in back and "arm raised" in back and "one knee" in back
    lit = dict(by["fig_keeper"], light="blue moonlight from above")
    assert "blue moonlight from above" in PP.order(lit) and "one warm light from the right" not in PP.order(lit)


def test_look_copied_from_first_sheet_of_a_being(setting):
    bad = copy.deepcopy(GOOD)
    for s in bad["sheets"]:
        if s["id"] in ("faces_keeper", "move_keeper"): s["look"] = "A different keeper altogether in red"
    setting("PAINTED_ON", "TRUE"); fake = FakeAsk(sheets=[bad])
    got = PP.sheets(LINES, _purse(), fake)
    assert fake.n("paint_sheets") == 1
    assert {s["look"] for s in got if s["of"] == "keeper"} == {KEEPER_LOOK}
    assert {s["look"] for s in got if s["of"] == "storm"} == {STORM_LOOK}


# ---------------------------------------------------------------- sheets: each new law broken, then mended

def _broken_sheets(fn):
    d = copy.deepcopy(GOOD); fn(d); return d


SHEET_BREAKS2 = [
    ("layout", lambda d: d["sheets"][0].__setitem__("layout", "six"), "layout"),
    ("movefields", lambda d: d["sheets"][5].__setitem__("fields", d["sheets"][5]["fields"][:5]), "six"),
    ("moveunjustified", lambda d: d["sheets"].append(_sheet("move_gull", "move", "gull", "A grey gull", [
        (f"gull_{i}", f"gull picture {i} over the shore") for i in range(6)], "six")), "strike, climax or moment"),
    ("backmissing", lambda d: d["sheets"].pop(2), "back figure sheet"),
    ("backfields", lambda d: d["sheets"][2]["fields"].__setitem__(2, {"name": "storm_back_walk", "text": "storm standing still from behind"}), "walking away"),
    ("resting", lambda d: [d["sheets"][0]["fields"].__setitem__(i, {"name": n, "text": "keeper standing still, seen from the side"}) for i, n in ((0, "keeper_stand"), (1, "keeper_laughs"))], "no catalogue poses"),
]


@pytest.mark.parametrize("name,mut,word", SHEET_BREAKS2, ids=[b[0] for b in SHEET_BREAKS2])
def test_new_sheet_law_broken_then_mended(setting, name, mut, word):
    bad = _broken_sheets(mut)
    faults = PP.sheet_faults(bad["sheets"], LINES)
    assert any(word in f for f in faults), (name, faults)
    setting("PAINTED_ON", "TRUE"); fake = FakeAsk(sheets=[bad, GOOD])
    got = PP.sheets(LINES, _purse(), fake)
    asks = 1 if name in ("layout", "moveunjustified") else 2      # M15: the layout is set by code; a move sheet no line allows is dropped with a note
    assert fake.n("paint_sheets") == asks and PP.sheet_faults(got, LINES) == []


def test_moves_max_broken_then_mended(setting):
    setting("PAINT_MOVES_MAX", "1")
    faults = PP.sheet_faults(GOOD["sheets"], LINES)
    assert any("PAINT_MOVES_MAX" in f for f in faults), faults
    setting("PAINTED_ON", "TRUE")
    mended = {"sheets": [s for s in GOOD["sheets"] if s["id"] != "move_storm"]}
    fake = FakeAsk(sheets=[GOOD, mended]); got = PP.sheets(LINES, _purse(), fake)
    assert fake.n("paint_sheets") == 2 and sum(1 for s in got if s["kind"] == "move") == 1


# ---------------------------------------------------------------- the clock shots, whole

def test_clock_groups_pair_short_and_split_long(setting):
    groups = PP._clock_groups(LINES, TIMES)
    assert all(len(g["lines"]) <= 2 for g in groups)
    assert [i + 1 for i in groups[0]["lines"]] == [1, 2]
    twelves = [g for g in groups if g["lines"] == [11]]
    assert len(twelves) == 2 and all(round(g["t1"] - g["t0"], 3) <= 7 for g in twelves)
    ends = [g["t1"] for g in groups]
    assert groups[-1]["t1"] == END or ends[-1] == TIMES[-1][1]


def test_whole_script_through_fake_model_sheets_shots_plans(setting):
    setting("PAINT_ALIVE_ON", "FALSE")      # 30 Dec 2026: pictures that stand still, the law this test was written for; the law of the clips that act stands below
    sheets, _ = _sheets(setting)
    fake = FakeAsk(shots=[GOOD_CLOCK_SHOTS])
    got = PP.shots(LINES, sheets, CLOCK, _purse(), fake)
    assert fake.n("paint_shots") == 1
    assert got[0]["t0"] == 0 and got[-1]["t1"] == TIMES[-1][1]
    assert all(abs(got[i]["t1"] - got[i + 1]["t0"]) < 1e-9 for i in range(len(got) - 1))
    covered = [ln for s in got for ln in s["lines"]]
    assert sorted(set(covered)) == list(range(1, 25)) and covered.count(12) == 2
    assert sum(1 for s in got if s["lines"] == [12]) == 2, "the long line is in parts"
    assert PP.clock_shot_faults(got, LINES, TIMES, sheets) == []
    order_shot = _shot_covering(got, 4)
    assert order_shot.get("tremble", 0) >= 0.5
    names = PP.hit_names()
    assert "metal_clang" in names and "door_slam" in names
    all_hits = [h for s in got for h in s.get("hits") or []]
    assert {h["what"] for h in all_hits} >= {"metal_clang", "door_slam", "lamp_chain"}
    assert all(h["what"] in names and " " not in h["what"] for h in all_hits)
    look = PP.look_report(got, sheets)
    assert look["acting_pct"] >= 60 and look["face_pct"] >= 25
    assert look["places"] == 2 and look["longest_s"] >= 3.9
    # plans: one plan a shot, one plan a cut in order
    files = {}
    for s in sheets:
        for f in s["fields"]:
            files[f["name"]] = {"pic": f["name"] + ".png", "chest": [.5, .6], "mouth": [.5, .7], "eyes": []}
    cut_shot = next(s for s in got if s.get("cuts"))
    plans = PP.plan(cut_shot, files, sheets)
    assert isinstance(plans, list) and len(plans) == len(cut_shot["cuts"])
    assert [p["secs"] for p in plans] == [c["secs"] for c in cut_shot["cuts"]]
    assert all(paintshot.check(p) for p in plans)
    for s in got:
        if s.get("cuts"): continue
        p = PP.plan(s, files, sheets); assert paintshot.check(p) and p["secs"] == s["secs"]
    strike = _shot_covering(got, 10); sp = PP.plan(strike, files, sheets)
    pose_pics = [q["pic"] for lay in sp["layers"] if "poses" in lay and lay["poses"][0]["pic"].startswith("keeper_swing") for q in lay["poses"]]      # the swing itself; the being it hits stands in a second pose layer (the cause is seen)
    assert pose_pics == ["keeper_swing_begins.png", "keeper_swing_third.png", "keeper_swing_twothirds.png", "keeper_swing_beforeend.png"]
    climax = _shot_covering(got, 18); cp = PP.plan(climax, files, sheets)
    assert any("poses" in lay and lay["poses"][0]["pic"].startswith("storm_surge") for lay in cp["layers"])


# ---------------------------------------------------------------- clock shots: each new law broken, then mended

def _mut_clock(fn):
    d = copy.deepcopy(GOOD_CLOCK_SHOTS); fn(d["shots"]); return d


def _all_alive(shots):
    for s in shots:
        s.pop("cuts", None)
        s["layers"] = [l for l in s["layers"] if "place" in l] + [{"alive": "keeper_stand", "size": "whole", "at": "centre"}]
        s["tremble"] = s.get("tremble", 0)


def _no_faces(shots):
    for s in shots:
        s.pop("cuts", None)
        s["layers"] = [dict(l, size="whole") if "face" in l else l for l in s["layers"] if "face" not in l]


CLOCK_BREAKS = [
    ("gap", lambda s: s[2].__setitem__("t0", round(s[2]["t0"] + 0.5, 3)), "gap"),
    ("thirdthing", lambda s: _shot_covering(s, 9)["layers"].append({"thing": "door", "path": "across"}), "third thing"),
    ("deednoposes", lambda s: _shot_covering(s, 10).__setitem__("layers", [l for l in _shot_covering(s, 10)["layers"] if "place" in l] + [{"alive": "keeper_stand", "size": "whole", "at": "centre"}]), "strike, climax or moment"),
    ("ordernotremble", lambda s: (_shot_covering(s, 4).pop("tremble", None), _shot_covering(s, 4)["layers"].__setitem__(-1, {k: v for k, v in _shot_covering(s, 4)["layers"][-1].items() if k != "tremble"})), "tremble"),
    ("hitunknown", lambda s: _shot_covering(s, 10).__setitem__("hits", [{"t": _shot_covering(s, 10)["t0"] + 0.2, "what": "laser_zap"}]), "laser_zap"),
    ("hitoutside", lambda s: _shot_covering(s, 10).__setitem__("hits", [{"t": s[-1]["t1"] + 5, "what": "door_slam"}]), "outside"),
    ("hitsmissing", lambda s: _shot_covering(s, 10).pop("hits", None), "hits"),
    ("cutlong", lambda s: _shot_covering(s, 5)["cuts"][0].__setitem__("secs", 3.6) or _shot_covering(s, 5)["cuts"][1].__setitem__("secs", round(_shot_covering(s, 5)["secs"] - 3.6, 3)), "3.5"),
    ("toomanylines", lambda s: s[0].__setitem__("lines", [1, 2, 3]), "at most two"),
    ("posenonneighbour", lambda s: next(l for l in _shot_covering(s, 18)["layers"] if "poses" in l).__setitem__("poses", ["storm_surge_begins", "storm_surge_twothirds", "storm_surge_beforeend", "storm_surge_end"]), "neighbour"),
    ("posenotime", lambda s: next(l for l in _shot_covering(s, 18)["layers"] if "poses" in l).__setitem__("when", [0, 0.8]), "own time"),
    ("travelspan", lambda s: next(l for l in _shot_covering(s, 18)["layers"] if "poses" in l).__setitem__("when", [0, 0.5, 1.0, 1.5]), "travelling"),
    ("actinglow", _all_alive, "act"),
    ("faceslow", _no_faces, "face close enough"),
]


@pytest.mark.parametrize("name,mut,word", CLOCK_BREAKS, ids=[b[0] for b in CLOCK_BREAKS])
def test_clock_shot_law_broken_then_mended(setting, name, mut, word):
    setting("PAINT_ALIVE_ON", "FALSE")      # 30 Dec 2026: pictures that stand still, the law this test was written for; the law of the clips that act stands below
    sheets, _ = _sheets(setting)
    bad = _mut_clock(mut)["shots"]
    faults = PP.clock_shot_faults(bad, LINES, TIMES, sheets)
    assert any(word in f for f in faults), (name, faults)
    fake = FakeAsk(shots=[{"shots": bad}, GOOD_CLOCK_SHOTS])
    got = PP.shots(LINES, sheets, CLOCK, _purse(), fake)
    assert fake.n("paint_shots") == (1 if name in ("gap", "toomanylines") else 2), name      # a small gap and a wrong list of lines are put right by code (tidy_clock), nothing is asked twice for them
    assert PP.clock_shot_faults(got, LINES, TIMES, sheets) == [], name


def test_cut_max_first_minute_and_later(setting):
    setting("PAINT_ALIVE_ON", "FALSE")      # 30 Dec 2026: pictures that stand still, the law this test was written for; the law of the clips that act stands below
    sheets, _ = _sheets(setting)
    late = copy.deepcopy(GOOD_CLOCK_SHOTS["shots"])
    target = _shot_covering(late, 23)
    target["t0"], target["t1"] = 61.0, 65.0; target["secs"] = 4.0
    target["cuts"] = [{"secs": 4.0 - 3.9, "layers": target["cuts"][0]["layers"] if target.get("cuts") else target["layers"], "camera": "push"},
                      {"secs": 3.9, "layers": target["layers"], "camera": "still"}]
    target["cuts"][0]["secs"] = 0.1
    faults = PP.clock_shot_faults(late, LINES, TIMES, sheets)
    assert not any("3.5" in f or "5 s" in f for f in faults if "23" in f or "cut" in f), faults
    early = copy.deepcopy(GOOD_CLOCK_SHOTS["shots"])
    first = _shot_covering(early, 5)
    first["cuts"][0]["secs"] = 3.6
    assert any("3.5" in f for f in PP.clock_shot_faults(early, LINES, TIMES, sheets))


# ---------------------------------------------------------------- the pictures really move (30 Dec 2026): a shot is one whole act

def test_where_the_pictures_move_an_act_tells_up_to_four_lines_and_no_more(setting):
    """The law of an act bites as the old one did: five lines, a view over 5 s and lines that are no neighbours are refused; four lines in one act are its own and code never takes two of them away."""
    sheets, _ = _sheets(setting); lines = [dict(x) for x in LINES[:6]]; lines[4]["place"] = lines[5]["place"] = "shore"
    durs = [1.2, 1.2, 1.2, 1.2, 1.2, 1.2]; times, _e = CW.times(_clock(lines, durs))
    def act(n, ls, t0, t1, place="lighthouse_as", **kw):
        return {"n": n, "lines": ls, "t0": t0, "t1": t1, "secs": round(t1 - t0, 3), "layers": [{"place": place}, {"poses": ["storm_rise", "storm_push"] if place == "shore_as" else ["keeper_laughs", "keeper_resists"], "when": [0, 1.0]}], "camera": "push", "hits": [], "tremble": 0.5, **kw}
    four = [act(1, [1, 2, 3, 4], 0.0, 4.8), act(2, [5, 6], 4.8, 7.2, "shore_as")]
    of_lines = lambda shots: [f for f in PP.clock_shot_faults(shots, lines, times, sheets) if "lines a shot" in f or "neighbours" in f or "covered" in f or "single view" in f]
    assert of_lines(four) == [] and [s["lines"] for s in PP.tidy_clock(four, lines, times, (0.0, 7.2), 1)] == [[1, 2, 3, 4], [5, 6]]
    assert any("5 lines, at most four" in f for f in of_lines([act(1, [1, 2, 3, 4, 5], 0.0, 4.8), four[1]]))
    assert any("neighbours" in f for f in of_lines([act(1, [1, 2, 4], 0.0, 4.8), four[1]]))
    assert PP.tidy_clock([act(1, [1, 2, 3, 4, 5], 0.0, 4.8), four[1]], lines, times, (0.0, 7.2), 1)[0]["lines"] == [1, 2, 3, 4]      # a line it does not lie over is not its own
    view = lambda secs: [{"secs": secs, "layers": four[0]["layers"], "camera": "push", "size": "whole"}, {"secs": round(6.0 - secs, 3), "layers": four[1]["layers"], "camera": "still", "size": "face"}]
    long = lambda secs: [f for f in PP._cut_faults({"secs": 6.0, "cuts": view(secs)}, 1, 0.0, clip=True) if "single view" in f]
    assert long(4.8) == [] and "over 5 s" in long(5.4)[0]
    assert any("3.5" in f for f in PP._cut_faults({"secs": 6.0, "cuts": view(4.8)}, 1, 0.0))      # a script without a clock keeps the law it is asked by
    setting("PAINT_ALIVE_ON", "FALSE")
    assert any("4 lines, at most two" in f for f in of_lines(four)) and [s["lines"] for s in PP.tidy_clock(four, lines, times, (0.0, 7.2), 1)][0] == [1, 2]
    assert any("3.5" in f for f in PP._cut_faults({"secs": 6.0, "cuts": view(4.8)}, 1, 0.0, clip=True))


def test_where_the_pictures_move_the_whole_script_becomes_whole_acts(setting):
    sheets, _ = _sheets(setting); fake = FakeAsk(shots=[GOOD_CLOCK_SHOTS])
    got = PP.shots(LINES, sheets, CLOCK, _purse(), fake)
    assert fake.n("paint_shots") == 1 and got[0]["t0"] == 0 and got[-1]["t1"] == TIMES[-1][1]
    assert all(abs(a["t1"] - b["t0"]) < 1e-9 for a, b in zip(got, got[1:])) and {n for s in got for n in s["lines"]} == set(range(1, 25))
    assert not any(s.get("cuts") for s in got) and all(s["secs"] <= 5 or len(s["lines"]) == 1 for s in got)      # the views of one shot in one place are one act
    assert {h["what"] for s in got for h in s.get("hits") or []} >= {"metal_clang", "door_slam", "lamp_chain"}
    assert [s["n"] for s in got] == list(range(1, len(got) + 1))


# ---------------------------------------------------------------- poses widened, smear only between neighbours

def _pose_pic(d, name, col):
    import cv2, numpy as np
    im = np.zeros((80, 80, 3), "uint8"); im[:] = (20, 220, 30)
    import cv2 as _cv
    _cv.rectangle(im, (20, 10), (60, 70), col, -1); _cv.imwrite(str(d / name), im)


def test_poses_up_to_eight_and_smear_only_between_neighbours(tmp_path):
    for i, c in enumerate([(40, 60, 230), (230, 80, 40), (40, 200, 90)]):
        _pose_pic(tmp_path, f"p{i}.png", c)
    _pose_pic(tmp_path, "back.png", (200, 200, 200))

    def layer(n, hop_at=None):
        ps = [{"pic": f"p{i % 3}.png", "green": 1, "foot": [.5, .94], "to": [.2 + .15 * i, .9], "size": .6, "t": float(i)} for i in range(n)]
        if hop_at is not None and hop_at < n: ps[hop_at]["hop"] = .2
        return {"poses": ps}
    eight = PL.layer(layer(8), str(tmp_path))
    assert len(eight.P) == 8
    plan9 = {"w": 320, "h": 180, "fps": 60, "secs": 4, "layers": [{"pic": "back.png"}, layer(9)], "cam": {"push": [1, 1]}}
    with pytest.raises(ValueError, match="eight"):
        paintshot.check(plan9)
    faults9 = PP._poses_faults({"poses": [f"p{i}" for i in range(9)]}, 1, {}, {}, 4.0)
    assert any("at most eight" in f for f in faults9), faults9
    plan = {"w": 320, "h": 180, "fps": 60, "secs": 4, "layers": [{"pic": "back.png"}, layer(3, hop_at=2)], "cam": {"push": [1, 1]}}
    assert paintshot.check(plan) is True
    acts = PL.layer(layer(3, hop_at=2), str(tmp_path))
    smeared_at = []
    poses_seen = []
    for n in range(0, 180):
        s = acts.now(n / 60); poses_seen.append(s.pose)
        if s.smear > 0: smeared_at.append(round(n / 60, 3))
    assert poses_seen == sorted(poses_seen)
    assert smeared_at and all(abs(t - 0.93) < 0.02 or abs(t - 1.93) < 0.02 for t in smeared_at), smeared_at
    # the arc (hop) is only in the second neighbour transition, never the first
    lifts1 = [acts.where(0.85 + k / 60).lift for k in range(1, 12)]
    lifts2 = [acts.where(1.85 + k / 60).lift for k in range(1, 12)]
    assert max(lifts1) == 0 and max(lifts2) > 0


# ---------------------------------------------------------------- asks in parts, prices

def test_shots_asked_in_parts_of_forty_last_two_shown(setting):
    lines41 = []
    for i in range(1, 42):
        who = "keeper" if i % 2 else "storm"
        lines41.append(L(i, who, "lighthouse top" if i % 4 in (1, 2) else "shore",
                         f"The line {i} holds steady tonight.",
                         f"{who} by the lamp lantern rope lighthouse shore keeper storm"))
    times41, _e = CW.times(_clock(lines41))
    sheets, _ = _sheets(setting)
    reply = _clock_reply(lines41, times41)["shots"]
    part1 = [s for s in reply if max(s["lines"]) <= 40]
    part2 = [s for s in reply if max(s["lines"]) > 40]
    fake = FakeAsk(shots=[{"shots": part1}, {"shots": part2}])
    got = PP.shots(lines41, sheets, _clock(lines41), _purse(), fake)
    assert fake.n("paint_shots") == 2
    assert [ln for s in got for ln in s["lines"]] == list(range(1, 42))
    assert "LAST TWO SHOTS" in fake.calls[1]["prompt"]
    assert str(part1[-1]["n"]) in fake.calls[1]["prompt"] and str(part1[-2]["n"]) in fake.calls[1]["prompt"]


def test_prices_usual_and_most_for_150_lines_in_parts(setting):
    p = PP.prices(150)
    assert p["lines"] == 150 and p["parts"] == 4
    assert p["sheets"]["usual"] > 0 and p["sheets"]["most"] >= p["sheets"]["usual"] * 0.99
    assert p["shots"]["usual"] > 0 and p["shots"]["most"] >= p["shots"]["usual"] * 0.99
    one = PP.prices(40)
    assert one["parts"] == 1 and p["shots"]["usual"] > 3 * one["shots"]["usual"]
    assert PP.prices(24, LINES)["parts"] == 1


def test_a_doer_that_swings_counts_as_the_doer_and_a_lone_change_does_not():
    swing = {"poses": ["a_1", "a_2"], "when": [0, 0.8]}; struck = {"poses": ["b_1", "b_2"], "when": [0, 2.4]}
    ball = {"carries": "lantern", "path": [[0, 0.4, 0.5], [2.4, 0.6, 0.5]], "hits": [{"t": 2.4, "at": [0.6, 0.5]}]}
    assert PP._cause_view_faults({"secs": 3.2, "layers": [swing, ball, struck]}, 1, [], True, None)[0] == []
    lone = PP._cause_view_faults({"secs": 3.2, "layers": [ball, struck]}, 1, [], True, None)[0]
    assert lone and "doer" in lone[0]


@pytest.mark.parametrize("room, asks", [(True, 2), (False, 1)])
def test_the_cause_alone_is_asked_again_only_from_spare_money(setting, room, asks):
    sheets, _ = _sheets(setting)
    bare = copy.deepcopy(GOOD_CLOCK_SHOTS)
    for x in bare["shots"]: x["layers"] = [l for l in x["layers"] if "carries" not in l]      # no thing flies: only the cause law is broken
    faults = PP.clock_shot_faults(bare["shots"], LINES, TIMES, sheets)
    assert faults and all(PP.CAUSE_NOTE in f for f in faults), faults
    purse = _purse(); purse.note_room = lambda: room
    fake = FakeAsk(shots=[bare, GOOD_CLOCK_SHOTS])
    got = PP.shots(LINES, sheets, CLOCK, purse, fake)
    assert fake.n("paint_shots") == asks and got and not any(x.get("safe") for x in got)      # no money for it: a note, never a safe shot in the painted one's place
