"""Painted film writing: sheets, shots and plans from a finished script, with a fake model. No key, no net (conftest blocks both)."""
import copy, os
import pytest
from whatifs import comicwrite as CW, core, paintplan as PP, paintshot
from whatifs.skyfx import PIECES

PAPER = [
    {"n": 1, "who": "keeper", "place": "lighthouse top", "size": "whole", "say": "The light is mine tonight.", "seen": "keeper stands by the lamp lantern and rope"},
    {"n": 2, "who": "storm", "place": "shore", "size": "whole", "say": "Then give me the light, keeper.", "seen": "storm rises over the shore"},
    {"n": 3, "who": "keeper", "place": "lighthouse top", "size": "face", "say": "You will not take it.", "seen": "keeper faces the storm"},
    {"n": 4, "who": "storm", "place": "shore", "size": "whole", "say": "I take the sea and the stone.", "seen": "storm pushes at the lighthouse door"},
    {"n": 5, "who": "keeper", "place": "lighthouse top", "size": "whole", "say": "Then climb and try, storm.", "seen": "keeper laughs by the lamp"},
    {"n": 6, "who": "", "place": "shore", "size": "whole", "say": "The storm presses down.", "seen": "storm leans over the shore door"},
    {"n": 7, "who": "storm", "place": "shore", "size": "face", "say": "Keeper, open!", "seen": "storm face close lantern glow"},
    {"n": 8, "who": "keeper", "place": "lighthouse top", "size": "whole", "say": "The light holds for both of you.", "seen": "keeper and storm by the lamp lantern"},
]

def _sheet(sid, kind, of, look, names_texts, ground="green"):
    return {"id": sid, "kind": kind, "of": of, "ground": ground, "look": look,
            "fields": [{"name": n, "text": t + (", seen from the side" if kind == "figure" and "behind" not in t else "")} for n, t in names_texts]}

GOOD_SHEETS = {"sheets": [
    _sheet("fig_keeper", "figure", "keeper", "An old keeper in a green coat, grey beard, tall and thin",
           [("keeper_stand", "keeper standing tall holding still"), ("keeper_laughs", "keeper laughing with mouth wide"),
            ("keeper_resists", "keeper resisting with both arms raised"), ("keeper_down", "keeper forced down on one knee")]),
    _sheet("fig_storm", "figure", "storm", "A tall storm being of dark cloud, face of rain",
           [("storm_stand", "storm being standing tall"), ("storm_rise", "storm being rising with arms wide"),
            ("storm_push", "storm being pushing forward"), ("storm_lean", "storm being leaning down")]),
    _sheet("faces_keeper", "faces", "keeper", "An old keeper in a green coat, grey beard, tall and thin",
           [("keeper_still", "keeper still face with mouth shut"), ("keeper_speaking", "keeper speaking with mouth open"),
            ("keeper_afraid", "keeper afraid face"), ("keeper_stern", "keeper stern face")]),
    _sheet("faces_storm", "faces", "storm", "A tall storm being of dark cloud, face of rain",
           [("storm_still", "storm still face with mouth shut"), ("storm_speaking", "storm speaking with mouth open"),
            ("storm_angry", "storm angry face"), ("storm_smug", "storm smug face")]),
    _sheet("place_lighthouse", "place", "lighthouse top", "A lighthouse top room with a great lamp",
           [("lighthouse_as", "the lighthouse top as it is"), ("lighthouse_changed", "the lighthouse top shaken by wind"),
            ("lighthouse_below", "the lighthouse seen from below"), ("lighthouse_far", "the lighthouse seen from far")]),
    _sheet("place_shore", "place", "shore", "A rocky shore under open sky",
           [("shore_as", "the shore as it is"), ("shore_changed", "the shore washed by big waves"),
            ("shore_below", "the shore seen from below"), ("shore_far", "the shore seen from far")]),
    _sheet("props", "things", "props", "Plain sea props, each one alone",
           [("lantern", "one lantern alone"), ("rope", "one coiled rope alone"),
            ("lamp", "one great lamp alone"), ("door", "one heavy door alone")]),
]}

def _shot(n, secs, layers, camera, words="", hits=None, moment=None):
    out = {"n": n, "secs": secs, "layers": layers, "camera": camera, "words": words, "hits": [] if hits is None else hits}
    if moment is not None: out["moment"] = moment
    return out

GOOD_SHOTS = {"shots": [
    _shot(1, 1.6, [{"place": "lighthouse_as"}, {"alive": "keeper_stand", "size": "whole", "at": "centre"}], "push"),
    _shot(2, 3.5, [{"place": "shore_as"}, {"piece": "sky"}, {"poses": ["storm_rise", "storm_push"], "when": [0, 1.8]}], "still"),
    _shot(3, 1.6, [{"place": "lighthouse_as"}, {"face": "keeper_speaking", "speaks": True}], "still"),
    _shot(4, 5, [{"place": "shore_as"}, {"poses": ["storm_push", "storm_lean"], "when": [0, 2.5]}], "pull"),
    _shot(5, 3, [{"place": "lighthouse_as"}, {"poses": ["keeper_laughs", "keeper_resists"], "when": [0, 1.5]}], "push"),
    _shot(6, 1.8, [{"place": "shore_as"}, {"alive": "storm_stand", "size": "whole", "at": "centre", "tremble": 0.5}], "still"),
    _shot(7, 1.6, [{"place": "shore_as"}, {"poses": ["storm_stand", "storm_rise"], "when": [0, 0.8]}], "still"),
    _shot(8, 4.5, [{"place": "lighthouse_as"}, {"thing": "lantern", "path": "across"}, {"alive": "keeper_down", "size": "whole", "at": "left"}], "slide"),
]}

for _s in GOOD_SHOTS["shots"]:
    _r = next(r for r in PAPER if r["n"] == _s["n"])
    _s["feel"] = "awe"
    _s["whose"] = str(_r.get("who") or "nobody")

for _s in GOOD_SHEETS["sheets"]:
    if _s.get("of") == "storm": _s["expects"] = ["body of dark cloud", "face of rain", "arms of wind", "voice of thunder"]

class FakeAsk:
    """The shot writer's model, faked: queued replies per step, every call counted."""
    def __init__(self, sheets=(), shots=()):
        self.q = {"paint_sheets": list(sheets), "paint_shots": list(shots)}; self.calls = []
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
        self.calls.append({"role": role, "prompt": prompt, "system": system, "step": step})
        if not self.q.get(step): raise AssertionError(f"unexpected ask {step}")
        return copy.deepcopy(self.q[step].pop(0))
    def n(self, step): return sum(1 for c in self.calls if c["step"] == step)

def _purse(): return CW.Purse("EP_PAINT", spent=lambda ep: 0, keep=0, stop=10 ** 9)

def _good_sheets(setting, fake=None):
    setting("PAINTED_ON", "TRUE"); fake = fake or FakeAsk(sheets=[GOOD_SHEETS])
    return PP.sheets(PAPER, _purse(), fake), fake

def _mut_sheets(fn):
    d = copy.deepcopy(GOOD_SHEETS); fn(d); return d

def _mut_shots(fn):
    d = copy.deepcopy(GOOD_SHOTS); fn(d["shots"]); return d

# ---------------------------------------------------------------- cells, switch, order, magenta

def test_cells_default_off_and_sheets_max(setting):
    assert core.DEFAULTS["PAINTED_ON"][0] == "TRUE" and core.DEFAULTS["PAINT_SHEETS_MAX"][0] == "20"      # the painted cells ship TRUE (K50)
    setting("PAINTED_ON", "FALSE"); assert PP.on() is False
    setting("PAINTED_ON", "TRUE"); assert PP.on() is True

def test_off_asks_nothing(setting):
    setting("PAINTED_ON", "FALSE"); fake = FakeAsk()
    assert PP.sheets(PAPER, _purse(), fake) == [] and PP.shots(PAPER, [], _purse(), fake) == []
    assert fake.calls == []

def test_sheets_good_ground_by_code_and_order(setting):
    got, fake = _good_sheets(setting)
    assert fake.n("paint_sheets") == 1 and not os.environ.get("ANTHROPIC_KEY")
    by = {s["id"]: s for s in got}
    assert by["fig_keeper"]["ground"] == "magenta"          # model said green; look names green
    assert by["faces_keeper"]["ground"] == "magenta" and by["fig_storm"]["ground"] == "green"
    assert by["place_lighthouse"]["ground"] == "none" and by["props"]["ground"] == "green"
    names = [f["name"] for s in got for f in s["fields"]]
    assert len(names) == len(set(names)) == 28 and len(got) <= 14
    text = PP.order(by["fig_keeper"])
    for corner in ("top left", "top right", "bottom left", "bottom right"): assert corner in PP.order(by["faces_keeper"])   # 28 Dec: the figure sheet is a row of tall fields by number, the grid keeps its corners
    for f in by["fig_keeper"]["fields"]: assert f["text"] in text and f["name"] in text
    assert by["fig_keeper"]["look"] in text and "magenta" in text and PP.PAINT_STYLE in text
    assert PP.sheet_faults(GOOD_SHEETS["sheets"], PAPER, 14) == []

def test_magenta_from_field_text(setting):
    bad = _mut_sheets(lambda d: d["sheets"][1]["fields"].__setitem__(0, {"name": "storm_stand", "text": "storm being in a green shawl standing tall"}))
    setting("PAINTED_ON", "TRUE"); fake = FakeAsk(sheets=[bad])
    got = PP.sheets(PAPER, _purse(), fake)
    assert next(s for s in got if s["id"] == "fig_storm")["ground"] == "magenta"

# ---------------------------------------------------------------- sheets: each law broken, then mended

SHEET_BREAKS = [
    ("duplicate", lambda d: d["sheets"][1]["fields"].__setitem__(0, {"name": "keeper_stand", "text": "storm being standing tall"}), "twice"),
    ("blood", lambda d: d["sheets"][0]["fields"].__setitem__(0, {"name": "keeper_stand", "text": "keeper bleeding from a wound standing tall"}), "blood"),
    ("writing", lambda d: d["sheets"][0]["fields"].__setitem__(0, {"name": "keeper_stand", "text": "keeper with HELP written across his chest"}), "writing"),
    ("known", lambda d: d["sheets"][0]["fields"].__setitem__(0, {"name": "keeper_stand", "text": "keeper like Batman standing tall"}), "known"),
    ("figure", lambda d: d["sheets"].pop(0), "figure"),
    ("faces", lambda d: d["sheets"].pop(2), "faces"),
    ("unused", lambda d: d["sheets"][6]["fields"].__setitem__(3, {"name": "telescope", "text": "one telescope alone"}), "used by no shot"),
]

@pytest.mark.parametrize("name,mut,word", SHEET_BREAKS, ids=[b[0] for b in SHEET_BREAKS])
def test_sheet_law_broken_then_mended(setting, name, mut, word):
    bad = _mut_sheets(mut)
    faults = PP.sheet_faults(bad["sheets"], PAPER, 14)
    assert any(word in f for f in faults), (name, faults)
    setting("PAINTED_ON", "TRUE"); fake = FakeAsk(sheets=[bad, GOOD_SHEETS])
    got = PP.sheets(PAPER, _purse(), fake)
    assert fake.n("paint_sheets") == (1 if name == "duplicate" else 2) and [s["id"] for s in got] == [s["id"] for s in GOOD_SHEETS["sheets"]]      # M15: a name used twice is made unique by code
    assert PP.sheet_faults(got, PAPER, 14) == []

def test_sheets_max_breaks_then_mends(setting):
    tiny = [{"n": 1, "who": "keeper", "place": "lighthouse top", "size": "whole", "say": "Mine.", "seen": "keeper by the lighthouse lamp"}]
    two = {"sheets": GOOD_SHEETS["sheets"][:1] + GOOD_SHEETS["sheets"][4:5]}
    three = {"sheets": GOOD_SHEETS["sheets"][:1] + GOOD_SHEETS["sheets"][4:6]}
    assert any("at most 2 sheets" in f for f in PP.sheet_faults(three["sheets"], tiny, 2))
    setting("PAINTED_ON", "TRUE"); setting("PAINT_SHEETS_MAX", "2")
    fake = FakeAsk(sheets=[three, two]); got = PP.sheets(tiny, _purse(), fake)
    assert fake.n("paint_sheets") == 2 and len(got) == 2

def test_sheets_through_book_asked_once(setting, tmp_path):
    setting("PAINTED_ON", "TRUE"); fake = FakeAsk(sheets=[GOOD_SHEETS]); book = CW.Book("EP_PAINT", work=str(tmp_path / "book"))
    PP.sheets(PAPER, _purse(), fake, book); got = PP.sheets(PAPER, _purse(), fake, book)
    assert fake.n("paint_sheets") == 1 and len(got) == 7

# ---------------------------------------------------------------- shots: menu, good, laws

def test_menu_names_only_pieces_that_exist():
    text = PP.menu(); words = [ln.split(" - ")[0].split(": ", 1)[-1].strip() for ln in text.splitlines() if ln.startswith("piece: ")]
    assert set(words) == set(PIECES) - set(PP.NOT_OFFERED) - {"sky"} and set(PP.NOT_OFFERED) <= set(PIECES) and len(words) == len(set(words))
    for w in ("push", "pull", "still", "slide", "across"): assert w in text

def test_shots_good(setting):
    sheets, _ = _good_sheets(setting)
    fake = FakeAsk(shots=[GOOD_SHOTS]); got = PP.shots(PAPER, sheets, _purse(), fake)
    assert fake.n("paint_shots") == 1 and "piece: bolts" in fake.calls[0]["system"]
    assert [s["n"] for s in got] == list(range(1, 9)) and [s["words"] for s in got] == [p["who"] for p in PAPER]
    assert PP.shot_faults(got, PAPER, sheets) == []

SHOT_BREAKS = [
    ("secs", lambda s: s[0].__setitem__("secs", 9), "shot 1: secs"),
    ("static", lambda s: s[2].__setitem__("layers", [{"place": "lighthouse_as"}, {"alive": "keeper_stand", "size": "whole", "at": "centre"}]), "shot 3:"),
    ("long", lambda s: (s[3].__setitem__("layers", [{"place": "shore_as"}, {"alive": "storm_lean", "size": "whole", "at": "centre"}]), s[3].__setitem__("camera", "still")), "shot 4: over 4 s"),
    ("neighbours", lambda s: s[1].__setitem__("layers", [{"place": "shore_as"}, {"piece": "sky"}, {"alive": "keeper_stand", "size": "whole", "at": "centre"}]), "shot 2:"),
    ("tremble", lambda s: s[5]["layers"][1].pop("tremble"), "shot 6:"),
    ("place", lambda s: s[2].__setitem__("layers", [{"face": "keeper_speaking", "speaks": True}]), "shot 3: place"),
    ("piece", lambda s: s[1]["layers"].__setitem__(1, {"piece": "dragon"}), "shot 2: piece"),
    ("poses_mixed", lambda s: s[1]["layers"].__setitem__(2, {"poses": ["storm_rise", "keeper_stand"], "when": [0, 1.8]}), "shot 2: poses"),
    ("camera", lambda s: s[0].__setitem__("camera", "spin"), "shot 1: camera"),
    ("field", lambda s: s[2]["layers"].__setitem__(1, {"face": "keeper_unknown", "speaks": True}), "shot 3: field"),
]

@pytest.mark.parametrize("name,mut,word", SHOT_BREAKS, ids=[b[0] for b in SHOT_BREAKS])
def test_shot_law_broken_then_mended(setting, name, mut, word):
    sheets, _ = _good_sheets(setting); bad = _mut_shots(mut)["shots"]
    faults = PP.shot_faults(bad, PAPER, sheets)
    assert any(word in f for f in faults), (name, faults)
    fake = FakeAsk(shots=[{"shots": bad}, GOOD_SHOTS]); got = PP.shots(PAPER, sheets, _purse(), fake)
    assert fake.n("paint_shots") == 2 and PP.shot_faults(got, PAPER, sheets) == []

def test_covering_piece_needs_no_place(setting):
    sheets, _ = _good_sheets(setting); shots = copy.deepcopy(GOOD_SHOTS["shots"])
    shots[2]["layers"] = [{"piece": "sky", "cover": True}, {"face": "keeper_speaking", "speaks": True}]
    assert not any("place" in f for f in PP.shot_faults(shots, PAPER, sheets) if f.startswith("shot 3:"))

def test_shot_still_wrong_becomes_safe(setting):
    sheets, _ = _good_sheets(setting)
    bad = _mut_shots(lambda s: (s[3].__setitem__("secs", 9), s[3].__setitem__("layers", [{"alive": "storm_push", "size": "whole", "at": "centre"}]), s[3].__setitem__("camera", "still")))["shots"]
    fake = FakeAsk(shots=[{"shots": bad}, {"shots": bad}]); got = PP.shots(PAPER, sheets, _purse(), fake)
    assert fake.n("paint_shots") == 2
    safe = got[3]
    assert safe["layers"][0] == {"place": "shore_as"}
    assert any("poses" in l for l in safe["layers"]), safe["layers"]
    assert safe["camera"] == "push" and safe["light"] is True and safe["words"] == "storm" and safe["secs"] == 7

def test_shots_unreadable_twice_all_safe(setting):
    sheets, _ = _good_sheets(setting)
    fake = FakeAsk(shots=[{"nope": 1}, {"nope": 2}]); got = PP.shots(PAPER, sheets, _purse(), fake)
    assert len(got) == 8 and all(s["camera"] == "push" and s["light"] is True for s in got)
    assert all(any("place" in l for l in s["layers"]) and any(("alive" in l) or ("poses" in l) for l in s["layers"]) for s in got)

# ---------------------------------------------------------------- plan: paintshot's own reader

LID = {"up": [[.3, .3], [.7, .3]], "low": [[.3, .45], [.7, .45]], "skin": [.5, .37]}

def test_plan_read_by_paintshot(setting):
    shot = _shot(2, 4.5, [{"place": "shore_as"}, {"piece": "drops"},
                          {"poses": ["storm_rise", "storm_push", "storm_lean"], "when": [0, 1.8, 3.2]},
                          {"thing": "lantern", "path": "across"},
                          {"alive": "keeper_stand", "size": "whole", "at": "right"}], "pull")
    files = {"shore_as": {"pic": "shore.png"}, "storm_rise": {"pic": "s1.png", "eyes": [LID], "chest": [.5, .6], "hair": {"still": [[0, 0], [1, 0], [1, .2], [0, .2]]}},
             "storm_push": {"pic": "s2.png"}, "storm_lean": {"pic": "s3.png", "eyes": [LID]},
             "lantern": {"pic": "lantern.png"}, "keeper_stand": {"pic": "keeper.png", "ground": "magenta", "chest": [.5, .5], "eyes": [LID]}}
    P = PP.plan(shot, files)
    assert paintshot.check(P) is True and P["secs"] == 4.5 and P["cam"] == {"push": [1.08, 1.0]}
    assert P["layers"][0] == {"pic": "shore.png", "near": 0, "fields": []} and P["layers"][1] == {"piece": "drops"}
    poses = P["layers"][2]["poses"]
    assert [p["t"] for p in poses] == [0, 1.8, 3.2] and all(p["green"] == 1 for p in poses)
    assert poses[0]["lids"] and poses[0]["fields"] and poses[1]["lids"] == [] and poses[1]["fields"] == []
    thing = P["layers"][3]; assert thing["pic"] == "lantern.png" and thing["path"][0][1] < 0 and thing["path"][-1][1] > 1
    alive = P["layers"][4]; assert alive.get("magenta") == 1 and "green" not in alive and alive["shift"] == [.18, 0]
    assert alive["lids"] and any(f["kind"] == "swell" for f in alive["fields"])

def test_plan_face_and_missing_points(setting):
    shot = _shot(3, 2.5, [{"place": "lighthouse_as"}, {"face": "keeper_speaking", "speaks": True}], "still")
    full = {"lighthouse_as": {"pic": "lh.png"}, "keeper_speaking": {"pic": "face.png", "mouth": [.5, .7], "eyes": [LID], "hair": {"still": [[0, 0], [1, 0], [1, .2], [0, .2]]}}}
    P = PP.plan(shot, full); assert paintshot.check(P) is True and P["cam"] == {"push": [1, 1]}
    face = P["layers"][1]; assert face["lids"] and face["fields"] and any(f.get("at") == [.5, .7] for f in face["fields"])
    bare = PP.plan(shot, {"lighthouse_as": {"pic": "lh.png"}, "keeper_speaking": {"pic": "face.png"}})
    assert bare["layers"][1]["lids"] == [] and bare["layers"][1]["fields"] == []

def test_paintshot_check_refuses_bad_plan():
    with pytest.raises(ValueError): paintshot.check({"w": 1920, "h": 1080, "fps": 60, "secs": 3, "layers": [{"piece": "dragon"}]})
    with pytest.raises(ValueError): paintshot.check({"w": 1920, "h": 1080, "fps": 60, "secs": 3, "layers": []})
    with pytest.raises(ValueError): paintshot.check({"w": 1920, "h": 1080, "fps": 60, "secs": 3, "layers": [{"poses": [{"pic": "a.png"}]}]})
