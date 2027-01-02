"""The 3D kit grows by itself (order 2032) and stays fresh (2033, 2034): a fake seller, a fake eye, a fake machine; his Drive is a dictionary."""
import datetime as dt, copy, json, os, re, shutil, subprocess, types
import pytest
from tests.test_stagejob import world      # noqa: F401 (his Drive as a dictionary, the started workflows in .sent)
from whatifs import comicstage as CG, core, kit3d as KT, models as M, paintfilm as PF, publish as PUB, setfilm as SF

REAL_RUN = subprocess.run
SAY = ["A woman finds a door in the ice.", "She kneels and knocks twice.", "Far below somebody knocks back.", "She runs for the shore.", "The door opens behind her.", "Nobody ever saw her run again."]

def _voice(seconds=42.0):
    W, L, each = [], [], seconds / len(SAY)
    for i, s in enumerate(SAY):
        ws = s.split(); L.append({"first": len(W), "last": len(W) + len(ws) - 1, "who": ""})
        for k, w in enumerate(ws): W.append({"w": w, "t0": round(i * each + k * .5, 2), "t1": round(i * each + k * .5 + .45, 2)})
    return {"clock": {"words": W, "lines": L}, "seconds": seconds, "units": []}
V = _voice()

def _script(): return {"lines": [{"say": s} for s in SAY], "drawer": "stage", "rows": []}

PLACE = {"form": "place", "name": "ice_cellar", "kind": "inside", "mood": {"time": "night", "weather": "clear", "key": "#ffb866", "fill": "#2c2f55"}, "climate": {"cold": False, "floor": "stone", "dress": "indoor"},
         "ground": {"paint": "stone", "size": [6, 5]}, "parts": [{"shape": "box", "at": [0, 0, 0], "size": [1, 1, 1], "paint": "stone"}],
         "spots": {"door": [1.8, 1, -90, "stand"], "table": [-1, -0.75, 180, "stand kneel"]}, "views": {"lamp": [-0.6, 0.9, -1.6]}}
NEED = {"places": [{"name": "ice_cellar", "have": "", "say": "a cellar under the ice", "words": "a door in the ice"}], "things": [], "deeds": [],
        "persons": [{"name": "ann", "look": {"is": "woman", "age": 30}}], "mood": {"time": "night", "weather": "clear"}}

def _paper(place="ice_cellar", spot="door"):
    return {"place": place, "cast": {"ann": {}, "ben": {"look": {"coat": "#123456"}}}, "shots": [
        {"from": "+0", "who": {"ann": {"at": spot}}, "cam": {"size": "wide", "move": "push"}},
        {"from": "She kneels", "who": {"ann": {"do": [["run", "knocks"]]}, "ben": {"at": spot}}},
        {"from": "She runs", "who": {"ann": {}}}]}

CHECK_PIECE = """import json, sys
p = json.load(open(sys.argv[1]))
bad = ["MEND  part %d floats" % (i + 1) for i, x in enumerate(p.get("parts") or []) if (x.get("at") or [0, 0, 0])[1] > 4 and not x.get("hang")]
print("\\n".join(bad)); sys.exit(1 if bad else 0)
"""


@pytest.fixture
def kit(world, monkeypatch, tmp_path, setting):
    """The kit with all four parts that grow it (stand-ins), the cell on; money, Drive, eye and the stills' machine faked."""
    d = tmp_path / "stage3d"; shutil.copytree(KT.HERE, d)
    (d / "player.js").write_text("// plays a paper\n")
    for n, text in (("check_piece.py", CHECK_PIECE), ("PIECES.md", "# MAKE FILM PIECES: answer with JSON only\n"), ("data_parts.js", "// reads PAPER.grown\n"), ("still.mjs", "// four sides\n")): (d / n).write_text(text)
    with open(d / "parts.js", "a", newline="\n") as f: f.write('// "data_parts.js"\n')
    monkeypatch.setattr(KT, "HERE", str(d)); monkeypatch.setattr(KT, "WORK", str(tmp_path / "work3d")); setting("KIT3D_ON", "TRUE")
    checked = KT.check; monkeypatch.setattr(KT, "check", lambda paper, words, end: [])
    K = types.SimpleNamespace(dir=d, check=checked, spent=0.0, by={}, stop=1000.0, asks=[], looks=[], drive={}, drawn=0,
                              cost={"kit_need": 12.0, "kit_places": 28.0, "kit_pieces": 20.0, "kit_mend_pieces": 15.0, "kit_paper": 40.0},
                              need=lambda prompt: copy.deepcopy(NEED), places=lambda prompt: {"pieces": [copy.deepcopy(PLACE)]}, mend=lambda prompt: {"pieces": [copy.deepcopy(PLACE)]},
                              paper=lambda prompt: _paper("road", "wall1") if "NOT TO BE HAD" in prompt else _paper(), eye=lambda q: {"seen": "a cellar", "same": True, "broken": ""})
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", most_inr=None):
        K.asks.append(types.SimpleNamespace(step=step, prompt=prompt, system=system, max_tokens=max_tokens, episode=episode)); K.spent += K.cost[step]; K.by[episode] = K.by.get(episode, 0.0) + K.cost[step]
        return {"kit_need": K.need, "kit_places": K.places, "kit_pieces": K.places, "kit_mend_pieces": K.mend, "kit_paper": K.paper}[step](prompt)
    def eye(system, prompt, images, episode=None, roles=None, think=None, room=None): K.looks.append((prompt, images)); K.spent += 1.0; return K.eye(prompt)
    def run(cmd, *a, **k):
        if cmd and cmd[0] == "node" and cmd[1].endswith("still.mjs"):
            K.drawn += 1
            with open(os.path.join(cmd[3], "side0.jpg"), "wb") as f: f.write(b"jpg")
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        return REAL_RUN(cmd, *a, **k)
    def up(path, name):
        with open(path, "rb") as f: K.drive[name + str(len(K.drive))] = f.read()
        return (name + str(len(K.drive) - 1),)
    def down(fid, path):
        with open(path, "wb") as f: f.write(K.drive[fid])
    K.ask = ask; monkeypatch.setattr(subprocess, "run", run); monkeypatch.setattr(CG, "ready", lambda: None); monkeypatch.setattr(M, "ask_vision", eye)
    monkeypatch.setattr(PUB, "drive_upload", up); monkeypatch.setattr(PUB, "drive_download", down)
    monkeypatch.setattr(PF, "_purse", lambda p, after="", extra=0: types.SimpleNamespace(ep=p["id"], spent=lambda e: K.spent, keep=0.0, stop=K.stop, usual=0.0, top=0.0))
    K.steps = lambda: [a.step for a in K.asks]
    return K

def _film(world, K, fid="SC1", script=None, v=V):
    """The film's jobs one after the other, the machines between them, until the kit has taken it or not."""
    world.p = p = {"id": fid, "step": "pictures"}; script = script or _script()
    for k in ("kitgrow", "kitstills", "kitpaper"): world.kept.pop(k, None)      # the fake Drive keeps by step alone
    for job in range(12):
        wd = world.wd(f"{fid}_{job}"); os.makedirs(wd, exist_ok=True)
        try: return p, script, KT.take(p, script, v, wd, ask=K.ask)
        except SF.Waits:
            assert world.sent[-1] == ("kit3d.yml", {"film": fid})
            assert KT.part(fid, 0)["ok"] and KT.part(fid, 3)["ok"]
    raise AssertionError("the film never went on")

def _shelf():
    from whatifs import kitgrow as KG
    return KG.library()


# ------------------------------------------------------------------ the way of a film
def test_a_story_with_an_unknown_place_gets_it_and_is_filmed(world, kit):
    p, script, took = _film(world, kit)
    assert took is True and script["drawer"] == "kit3d" and script["kit3d"]["place"] == "ice_cellar"
    assert set(script["kit3d"]["grown"]["places"]) == {"ice_cellar"} and script["kit3d"]["grown"]["places"]["ice_cellar"]["spots"]["door"][3] == "stand"
    assert kit.steps() == ["kit_need", "kit_places", "kit_paper"] and len(kit.looks) == 1 and kit.drawn == 1 and len(kit.looks[0][1]) == 1
    assert ("places", "ice_cellar") in _shelf() and p["kit_grow_asks"] == 3 and p["kit_grow_inr"] == 41.0 and not p.get("kit_grow_draw") and not p.get("kit_draws")
    assert "PLACE road" in kit.asks[-1].system and "ice_cellar" in kit.asks[-1].system and "ice_cellar" in kit.asks[-1].prompt
    assert "a cellar under the ice" in kit.looks[0][0] and "broken or floating" in kit.looks[0][0]

def test_the_kits_own_checker_and_writer_know_the_grown_place(world, kit):
    from whatifs import kitgrow as KG
    grown = {"places": {"ice_cellar": KG.clean("places", "ice_cellar", PLACE, KT.lists())}}
    bare = kit.check(_paper(), KT.words_of(V), 42.0); got = kit.check(dict(_paper(), grown=grown), KT.words_of(V), 42.0)
    assert any('no place "ice_cellar"' in x for x in bare) and not any("ice_cellar" in x or "is not a key" in x for x in got)
    names = KT._names(grown, ["ice_cellar"]); assert "PLACE ice_cellar" in names and "table: stand, kneel" in names

def test_a_bad_piece_is_mended_once_and_then_the_moment_is_told_closer(world, kit):
    kit.eye = lambda q: {"seen": "a cellar", "same": True, "broken": "the roof floats"}
    p, script, took = _film(world, kit)
    assert took is True and kit.steps() == ["kit_need", "kit_places", "kit_mend_pieces", "kit_paper"] and len(kit.looks) == 2 and kit.drawn == 2
    assert "the roof floats" in kit.asks[2].prompt and "NOT TO BE HAD" in kit.asks[3].prompt and "a cellar under the ice" in kit.asks[3].prompt
    assert "grown" not in script["kit3d"] or "places" not in script["kit3d"]["grown"]
    assert _shelf() == {} and "kit3d_back" not in p

def test_a_piece_the_numbers_refuse_is_mended_before_any_still(world, kit):
    bad = dict(PLACE, parts=[{"shape": "box", "at": [0, 9, 0], "size": [1, 1, 1]}]); kit.places = lambda q: {"pieces": [copy.deepcopy(bad)]}
    _p, script, took = _film(world, kit)
    assert took and kit.steps() == ["kit_need", "kit_places", "kit_mend_pieces", "kit_paper"] and "part 1 floats" in kit.asks[2].prompt and kit.drawn == 1 and len(kit.looks) == 1
    assert "places" in script["kit3d"]["grown"]

def test_the_second_film_uses_the_kept_piece_without_an_ask(world, kit):
    _film(world, kit); kit.asks.clear(); sent = len(world.sent); kit.need = lambda q: dict(copy.deepcopy(NEED), places=[{"name": "cellar", "have": "ice_cellar", "say": "the cellar"}])
    _p, script, took = _film(world, kit, "SC2")
    assert took and kit.steps() == ["kit_need", "kit_paper"] and len(world.sent) == sent and "places ice_cellar" not in kit.asks[0].prompt and "ice_cellar (a cellar under the ice)" in kit.asks[0].prompt
    assert set(script["kit3d"]["grown"]["places"]) == {"ice_cellar"}

def test_the_pieces_used_are_part_of_every_drawn_pieces_name(world, kit):
    _p, script, _t = _film(world, kit); was = [s["name"] for s in KT.pieces(script, V)]
    script["kit3d"]["grown"]["places"]["ice_cellar"]["parts"][0]["size"] = [2, 1, 1]
    assert [s["name"] for s in KT.pieces(script, V)] != was


# ------------------------------------------------------------------ the money and the never-a-hold
def test_the_cells_stop_holds(world, kit, setting):
    setting("KIT_GROW_MOST_INR", "20")
    p, script, took = _film(world, kit)
    assert took and kit.steps() == ["kit_need", "kit_paper"] and p["kit_grow_inr"] <= 20 and world.sent == [] and "NOT TO BE HAD" in kit.asks[-1].prompt

def test_a_mend_is_not_starved_by_what_was_spent_before_it(world, kit, setting):
    setting("KIT_GROW_MOST_INR", "80"); kit.cost["kit_places"] = 35.0; kit.eye = lambda q: {"seen": "x", "same": True, "broken": "the roof floats"}
    p, _script_, took = _film(world, kit)
    assert took and "kit_mend_pieces" in kit.steps() and kit.asks[kit.steps().index("kit_mend_pieces")].max_tokens < 6000 and len(kit.looks) == 2 and p["kit_grow_inr"] <= 80

def test_the_films_own_stop_holds(world, kit):
    from whatifs import kitgrow as KG
    kit.stop = 10.0; os.makedirs(world.wd("s"), exist_ok=True)
    assert KG.grow({"id": "SC1"}, world.wd("s"), "0.0 | words", kit.ask) == ({}, "", []) and kit.asks == []

def test_machines_that_never_bring_the_stills_do_not_hold_the_film(world, kit):
    p = world.p = {"id": "SC1"}; script = _script(); took = None
    for job in range(8):
        try: took = KT.take(p, script, V, world.wd(f"d{job}"), ask=kit.ask); break
        except SF.Waits: p["kit_grow_draw"] = "2027-01-01T00:00:00+00:00"      # the run died: hours pass
    assert took is True and len(world.sent) == 3 and kit.looks == [] and "places" not in script["kit3d"].get("grown", {}) and _shelf() == {} and "kit3d_back" not in p

def test_an_eye_that_does_not_answer_keeps_nothing(world, kit):
    kit.eye = lambda q: None
    _p, script, took = _film(world, kit)
    assert took and "places" not in script["kit3d"].get("grown", {}) and _shelf() == {} and kit.steps() == ["kit_need", "kit_places", "kit_paper"]

def test_while_the_stills_are_drawn_the_last_machine_wakes_the_film(world, kit):
    world.p = p = {"id": "SC1"}
    with pytest.raises(SF.Waits): KT.take(p, _script(), V, world.wd("w"), ask=kit.ask)
    assert KT.done("SC1") and world.sent[-1] == ("special.yml", {"kind": "set"})

def test_without_the_parts_that_grow_nothing_is_asked(world, kit):
    from whatifs import kitgrow as KG
    os.remove(kit.dir / "still.mjs")
    assert KG.ready() is False and KG.grow({"id": "SC1"}, world.wd("n"), "x", kit.ask) == ({}, "", []) and kit.asks == []


def test_the_months_count_of_a_3d_film_holds_what_growing_may_cost(world, kit, setting):
    most, usual = KT.most_inr(), KT.usual_inr(); setting("KIT_GROW_ON", "FALSE")
    assert most - KT.most_inr() >= 79.0 and usual - KT.usual_inr() == 50.0

def test_each_new_piece_has_its_own_switch(world, kit, setting):
    _older(); setting("KIT_GROW_ON", "FALSE"); setting("KIT_LESSONS_ON", "FALSE"); setting("KIT_FRESH_ON", "FALSE")
    os.makedirs(world.wd("sw"), exist_ok=True); kit.paper = lambda q: _paper("road", "wall1")
    paper = KT._written({"id": "SC1"}, _script(), V, world.wd("sw"), ask=kit.ask); prompt = kit.asks[-1].prompt
    assert kit.steps() == ["kit_paper"] and "NOT AGAIN" not in prompt and "LOST VIEWERS" not in prompt and "EVERY person" not in prompt and paper["cast"]["ann"] == {}
    assert any(r.get("kind") == "kitfilm" and r.get("id") == "SC1" for r in core.store().rows("Stories"))      # the shots are recorded whatever the switches say


# ------------------------------------------------------------------ data, never code
EVIL = "__import__('os').system('x')"

def test_nothing_of_a_sellers_text_is_executed(world, kit):
    from whatifs import kitgrow as KG
    for bad in (dict(PLACE, far=EVIL), dict(PLACE, parts=[{"shape": "<script>alert(1)</script>"}]), dict(PLACE, ground={"paint": "a;b()"})):
        with pytest.raises(ValueError): KG.clean("places", "ice_cellar", bad, KT.lists())
    got = KG.clean("places", "ice_cellar", dict(PLACE, **{"__proto__": {"x": 1}, "constructor": 1, "name": "../../x", "form": EVIL.split("(")[0]}), KT.lists())
    assert "__proto__" not in got and "constructor" not in got and got["name"] == "ice_cellar" and got["form"] == "place"
    evil = lambda q: {"pieces": [dict(PLACE, far=EVIL)]}; kit.places = kit.mend = evil
    kit.need = lambda q: dict(copy.deepcopy(NEED), things=[{"name": "../../etc", "say": "x"}])
    _p, script, took = _film(world, kit)
    assert took and world.sent == [] and "__import__" not in json.dumps(script) and "__import__" not in json.dumps([f.decode("latin1") for f in kit.drive.values()]) and "../" not in json.dumps(world.kept["kitgrow"][1])


def test_the_second_form_a_creature_a_movement_of_two_and_words_in_the_world(world, kit):
    from whatifs import kitgrow as KG
    L = KT.lists(); dog = KG.clean("things", "dog", {"body": "four_legs", "size": [1, 0.6], "moves": {"run": {}, "bark": {}}}, L)
    punch = KG.clean("deeds", "punch", {"len": 2, "from": "float", "keys": [{"t": 0}], "partner": {"at": [0, 1, 180], "from": "stand", "to": "lie", "keys": [{"t": 0}]}, "prop": {"thing": "dog"}}, L)
    sign = KG.clean("places", "ice_cellar", dict(PLACE, parts=[{"shape": "label", "at": [0, 1, 0], "text": "DON'T OPEN!"}, {"shape": "window", "at": [0, 1, 0], "view": "place:far_room"}]), L)
    assert punch["from"] == "float" and sign["parts"][0]["text"] == "DON'T OPEN!"
    with pytest.raises(ValueError): KG.clean("places", "ice_cellar", dict(PLACE, parts=[{"shape": "label", "text": "<b>(x)</b>"}]), L)
    grown = {"things": {"dog": dog}, "deeds": {"punch": punch}, "places": {"ice_cellar": sign, "far_room": sign, "never": sign}}
    got = KG.merged(L, grown); assert got["things"]["dog"]["do"] == ["run", "bark"] and got["deeds"]["punch_other"]["to"] == "lie"
    use = KG.used({"place": "ice_cellar", "shots": [{"who": {"ben": {"do": [["punch_other", "x"]]}}}]}, grown)
    assert set(use["places"]) == {"ice_cellar", "far_room"} and set(use["deeds"]) == {"punch"} and set(use["things"]) == {"dog"}


# ------------------------------------------------------------------ Y3: the order does not grow with the kit
def test_y3_eighty_kept_places_and_a_ten_minute_story_leave_the_paper_its_room(world, kit):
    os.remove(kit.dir / "still.mjs")
    L = json.loads((kit.dir / "lists.json").read_text(encoding="utf-8"))
    for i in range(80): L["places"][f"kept_place_{i:02d}"] = {"spots": {f"spot_{k}": {"at": [k, 0, 0], "yaw": 0, "fits": ["stand", "sit"], "room": 0.6} for k in range(6)}, "views": {}, "things": [], "solids": []}
    (kit.dir / "lists.json").write_text(json.dumps(L), encoding="utf-8")
    v = _voice(600.0); os.makedirs(world.wd("y3"), exist_ok=True)
    KT._written({"id": "SC1"}, _script(), v, world.wd("y3"), ask=kit.ask)
    a = kit.asks[-1]; assert len(a.system) < 45000 and a.max_tokens >= 200 * 100 and "kept_place_79" in a.system


# ------------------------------------------------------------------ Y4: a bad kept piece can be retired
def test_y4_a_fault_that_names_a_kept_piece_switches_it_off_and_the_next_film_orders_it_anew(world, kit):
    from whatifs import kitgrow as KG
    p, script, _t = _film(world, kit)
    KG.named(p, script, {"mend": [{"why": "the sky is grey", "second": 1}]}); assert ("places", "ice_cellar") in KG.library()
    KG.named(p, script, {"mend": [{"why": "a wall of the ice cellar floats", "second": 1}]}); assert KG.library() == {}
    kit.asks.clear(); _p, script2, took = _film(world, kit, "SC2")
    assert took and "kit_places" in kit.steps() and KG.library()[("places", "ice_cellar")]["v"] == 2

def test_y4_a_hand_may_switch_a_piece_off(world, kit):
    from whatifs import kitgrow as KG, setplan as SPL
    _film(world, kit); SPL._row(KG.LIB, "places|ice_cellar", note="off")
    assert KG.library() == {}


# ------------------------------------------------------------------ Y5, Y6: what viewers did and what was shown already
def _older(coats=("#5c5a50",)):
    st = core.store()
    st.append("Specials", [{"id": "OLD1", "kind": "setfilm", "status": "POSTED", "stranger": json.dumps({"curve": {"7": {"s": 8}}})}])
    st.append("Stories", [{"ts": "2026-12-30T00:00:00+00:00", "kind": "kitfilm", "id": "OLD1", "json": json.dumps({"shots": [[0, "wide", "push", "road", []], [7, "waist", "still", "road", []], [20, "face", "still", "road", ["run"]]],
                          "places": ["road"], "sky": ["night snow"], "colours": ["#ffb866"], "looks": ["#5c5a50 #3a2a20 beanie"], "coats": list(coats), "open": [["wide", "push", "road"]]})}])

def _told(world, kit, fid="SC1"):
    os.remove(kit.dir / "still.mjs") if (kit.dir / "still.mjs").exists() else None
    kit.paper = lambda q: _paper("road", "wall1"); world.kept.pop("kitpaper", None); os.makedirs(world.wd(fid), exist_ok=True)
    paper = KT._written({"id": fid}, _script(), V, world.wd(fid), ask=kit.ask)
    return paper, kit.asks[-1].prompt

def test_y5_the_director_is_told_where_viewers_left_and_what_was_on_screen(world, kit):
    _older(); _paper_, prompt = _told(world, kit)
    assert "at 0:08 most viewers left; on screen then: a waist shot, camera still, place road, nobody doing anything" in prompt

def test_y5_each_film_keeps_its_shots_by_the_second(world, kit):
    _told(world, kit)
    row = json.loads([r for r in core.store().rows("Stories") if r.get("kind") == "kitfilm" and r.get("id") == "SC1"][0]["json"])
    assert [s[:4] for s in row["shots"]][0] == [0.0, "wide", "push", "road"] and row["shots"][1][4] == ["run"] and row["places"] == ["road"] and row["open"][0] == ["wide", "push", "road"]

def test_y6_the_director_is_told_what_the_last_films_showed(world, kit):
    _older(); _paper_, prompt = _told(world, kit)
    for x in ("NOT AGAIN", "places: road", "night snow", "#ffb866", "#5c5a50 #3a2a20 beanie", "a wide push on road"): assert x in prompt

def test_y6_a_look_is_compulsory_and_differs_from_film_to_film(world, kit):
    _older(coats=["#3f4754", "#6e5b43"]); paper, prompt = _told(world, kit)
    ann, ben = paper["cast"]["ann"]["look"], paper["cast"]["ben"]["look"]
    assert "EVERY person" in prompt and ben == {"coat": "#123456"} and {"coat", "legs", "skin", "hair"} <= set(ann) and ann["coat"] not in ("#3f4754", "#6e5b43")
    others = [_told(world, kit, f"SC{n}")[0]["cast"]["ann"]["look"] for n in range(2, 8)]
    assert len({json.dumps(x, sort_keys=True) for x in others + [ann]}) >= 5

def test_the_climate_of_a_place_goes_to_the_writer(world, kit):
    _p, _script_, took = _film(world, kit)
    assert took and "climate" in kit.asks[1].system and "ice_cellar: cold False, floor stone, dress indoor" in kit.asks[-1].prompt


# ------------------------------------------------------------------ ahead, on the free credit (order 2038)
def _credit(world, kit, monkeypatch, open_=True, until="2027-01-10"):
    """The free credit (open or not), the cell on, two papers that wait; each paper has its own shelf in the fake Drive."""
    from whatifs import comicfilm as CF, comicwrite as CW, governor as G
    from whatifs.org import finance as FIN
    monkeypatch.setattr(FIN, "wide_open", lambda now=None, lane="": open_); monkeypatch.setattr(FIN, "credit", lambda now=None: {"open": open_, "until": until})
    monkeypatch.setattr(FIN, "wide_run", lambda lane, est, fn, now=None: ("ran", fn()) if open_ else ("closed", "no credit line is open"))
    monkeypatch.setattr(CW, "_spent", lambda ep: kit.by.get(ep, 0.0)); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    shelf = {}
    def store(p, what, wd, names, note=None): shelf[(p["id"], what)] = ({n: open(os.path.join(wd, n), "rb").read() for n in names}, note or {})
    def back(p, wd, only=""):
        for (fid, what), (files, _n) in list(shelf.items()):
            if fid == p["id"] and only in ("", what):
                for n, b in files.items(): os.makedirs(os.path.dirname(os.path.join(wd, n)), exist_ok=True); open(os.path.join(wd, n), "wb").write(b)
        return {w: n for (f, w), (_f, n) in shelf.items() if f == p["id"] and only in ("", w)}
    monkeypatch.setattr(SF, "_store", store); monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SF, "_rows", lambda p: {w: {"json": json.dumps(n)} for (f, w), (_f, n) in shelf.items() if f == p["id"]})
    papers = [{"id": "SC7", "step": "ready"}, {"id": "SC8", "step": "ready"}]
    for p in papers:
        d = os.path.join(world.wd("seed"), p["id"]); os.makedirs(d)
        with open(os.path.join(d, "script.json"), "w", newline="\n") as f: json.dump(_script(), f)
        store(p, "script", d, ["script.json"])
    monkeypatch.setattr(CF, "_hit_next", lambda: None); monkeypatch.setattr(CF, "_line", lambda: []); monkeypatch.setattr(CF, "_ready", lambda: list(papers))
    monkeypatch.setattr(CF, "papers", lambda: [({"id": p["id"]}, p) for p in papers]); monkeypatch.setattr(CF, "current", lambda: None); monkeypatch.setattr(CF, "open_films", lambda: []); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    return papers

AHEAD_AT = dt.datetime(2027, 1, 3, 6, 0, tzinfo=dt.timezone.utc)

def test_the_open_credit_makes_the_waiting_stories_pieces_ahead_on_its_own_books(world, kit, monkeypatch):
    from whatifs import kitgrow as KG
    one, two = _credit(world, kit, monkeypatch)
    assert KG.ahead_due(AHEAD_AT) and KG.ahead(AHEAD_AT) == [] and world.sent[-1] == ("kit3d.yml", {"film": "SC7"}) and kit.steps() == ["kit_need", "kit_places"]
    assert KT.part("SC7", 0)["ok"]
    assert KG.ahead(AHEAD_AT) == ["SC7", "SC8"] and one["kit_ahead"] == two["kit_ahead"] == "done"      # the second finds the first one's place in the library
    assert kit.steps() == ["kit_need", "kit_places", "kit_need"] and all(a.episode.startswith("CRD-story-") for a in kit.asks) and ("places", "ice_cellar") in _shelf()
    assert not one.get("kit_grow_inr") and one["kit_ahead_inr"] >= 40 and "0.0 |" in kit.asks[0].prompt
    assert KG.ahead(AHEAD_AT) == [] and not KG.ahead_due(AHEAD_AT) and len(kit.asks) == 3

@pytest.mark.parametrize("why", ["closed", "switch", "clock"])
def test_without_the_credit_only_the_due_film_gets_its_pieces(world, kit, monkeypatch, setting, why):
    from whatifs import kitgrow as KG
    one, _two = _credit(world, kit, monkeypatch, open_=why != "closed")
    if why == "switch": setting("KIT_AHEAD_ON", "FALSE")
    at = dt.datetime(2027, 1, 9, 14, 31, tzinfo=dt.timezone.utc) if why == "clock" else AHEAD_AT      # 9 January 20:01 in India
    assert not KG.ahead_due(at) and KG.ahead(at) == [] and not kit.asks and not one.get("kit_ahead") and KG.credit_id(one, at) is None

def test_a_film_of_the_line_has_its_3d_paper_written_on_the_credit_and_its_stills_drawn(world, kit, monkeypatch):
    from whatifs import comicfilm as CF
    one, _two = _credit(world, kit, monkeypatch); one["step"] = "voiced"; monkeypatch.setattr(CF, "in_line", lambda fid: fid == "SC7")
    monkeypatch.setattr(KG_(), "on_credit", lambda now=None: True)
    script = _script()
    with pytest.raises(SF.Waits): KT.take(one, script, V, world.wd("line"), ask=kit.ask)
    assert KT.part("SC7", 0)["made"] == 1 and KT.done("SC7")
    assert KT.take(one, script, V, world.wd("line2"), ask=kit.ask) is True
    assert kit.steps()[-1] == "kit_paper" and all(a.episode.startswith("CRD-story-") for a in kit.asks) and not one.get("kit_grow_inr")

def test_the_due_films_asks_stay_on_its_own_books_while_the_credit_is_open(world, kit, monkeypatch):
    from whatifs import comicfilm as CF
    _credit(world, kit, monkeypatch); monkeypatch.setattr(CF, "current", lambda: world.p); monkeypatch.setattr(CF, "open_films", lambda: [world.p])
    _p, _s, took = _film(world, kit)
    assert took and {a.episode for a in kit.asks} == {"SC1"}

def KG_():
    from whatifs import kitgrow as KG
    return KG

def test_the_numbers_are_checked_again_where_the_stills_are_drawn(world, kit, monkeypatch):
    from whatifs import kitgrow as KG
    seen = []
    def numbers(wd, name, piece):      # the job that made it could not look; the kit's machine can
        seen.append(name); return ["part 1 floats"] if len(seen) == 2 else []
    monkeypatch.setattr(KG, "numbers", numbers)
    _p, script, took = _film(world, kit)
    assert took and "kit_mend_pieces" in kit.steps() and "part 1 floats" in next(a.prompt for a in kit.asks if a.step == "kit_mend_pieces") and "places" in script["kit3d"]["grown"]

def test_a_story_written_anew_since_its_needs_were_asked_is_asked_again(world, kit):
    from whatifs import kitgrow as KG
    p, _s, _t = _film(world, kit); kit.asks.clear()
    KG.grow(p, world.wd("again"), "0.0 | A woman finds a door in the ice. She kneels and knocks twice.", kit.ask); assert not kit.asks
    KG.grow(p, world.wd("anew"), "0.0 | Seven camels cross the burning salt desert toward an abandoned lighthouse.", kit.ask)
    assert kit.steps() == ["kit_need"]

# ------------------------------------------------------------------ the telling (orders 69 and 86)
def _told_paper(kit, world, first_paper, mended, felt=None):
    kit.cost["kit_paper_mend"] = 5.0; script = _script()
    if felt is not None: script["lines"][felt]["felt"] = "wonder"
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", most_inr=None):
        if step == "kit_paper_mend": kit.asks.append(types.SimpleNamespace(step=step, prompt=prompt, system=system, max_tokens=max_tokens, episode=episode)); return mended()
        return kit.ask(role, prompt, system=system, max_tokens=max_tokens, episode=episode, step=step)
    kit.paper = lambda q: first_paper; kit.need = lambda q: {}
    world.p = p = {"id": "SC1", "step": "pictures"}; world.kept.pop("kitpaper", None)
    wd = world.wd("told"); os.makedirs(wd, exist_ok=True); return script, KT.take(p, script, V, wd, ask=ask)

def test_a_wonder_gets_its_empty_place(world, kit):
    first = _paper("road", "wall1"); empty = {"from": "She kneels", "cam": {"move": "push"}}
    script, took = _told_paper(kit, world, first, lambda: {"shots": {"2": empty}}, felt=1)
    assert took and script["kit3d"]["shots"][1] == empty and "empty place" in kit.asks[-1].prompt and "the empty place where it was" in kit.asks[1].system

def test_a_story_s_words_are_shown_on_a_thing_of_the_picture(world, kit):
    got = {"things": {"rule_sign": {"parts": [{"shape": "label", "at": [0, 1, 0], "size": [0.6, 0.2], "text": "NO KNOCKING"}]}}}
    script = _script(); script["lines"][1]["shown"] = "No knocking!"; paper = _paper("road", "wall1")
    bad = KT.untold(paper, script, V, got); assert len(bad) == 1 and "rule_sign" in bad[0] and "NO KNOCKING" not in bad[0] and KT.untold(dict(paper, grown=got), script, V, got) == [] and KT.untold(paper, script, V, {}) == []
    new = KT._mended(paper, {"shots": {"2": {"from": "She kneels", "who": {}}}, "things": {"sign": {"is": "rule_sign", "at": "wall1"}}}); assert new["things"]["sign"]["is"] == "rule_sign"
    assert "on a thing in the picture" in KT.ORDER and "never as a box of text" in KT.ORDER and "[on a thing in the picture: No knocking!]" in KT._told(script, V)

def test_a_failed_mend_for_the_telling_costs_no_film(world, kit):
    script, took = _told_paper(kit, world, _paper("road", "wall1"), lambda: (_ for _ in ()).throw(ValueError("nobody could read it")), felt=1)
    assert took and "empty place" in kit.asks[-1].prompt and len(script["kit3d"]["shots"]) == 3

# ------------------------------------------------------------------ the camera's words
CAM_LISTS = {"cam": {"moves": dict.fromkeys(("still", "push", "dive", "loom", "round", "crash", "whip", "travel"), ""), "sizes": {"wide": 8, "face": 1}, "sides": {"front": 0}, "high": {"eye": 3}}}

def test_four_great_moves_in_one_minute_come_back_as_three():
    words = [[float(i), f"w{i}"] for i in range(60)]
    paper = {"shots": [{"from": "+0" if not i else "+15", "cam": {"move": m, "on": "ann"}} for i, m in enumerate(("dive", "loom", "round", "crash"))]}
    done = KT.tame(paper, words, 60.0, CAM_LISTS)
    assert [s["cam"].get("move") for s in paper["shots"]] == ["dive", "loom", "round", None] and len(done) == 1 and "at most 3 a minute" in KT.ORDER and "upright Shorts" in KT.ORDER
    close = {"shots": [{"from": "+0", "cam": {"move": "dive"}}, {"from": "+5", "cam": {"move": "loom"}}, {"from": "+20", "cam": {"move": "swoop", "size": ["huge", "face"], "zoom": 2}},
                       {"from": "+9", "cam": {"move": "whip", "on": "ann"}}, {"from": "+9", "cam": "dive"}, {"from": "+9"}]}
    assert len(KT.tame(close, words, 60.0, CAM_LISTS)) == 6 and [s.get("cam") for s in close["shots"]] == [{"move": "dive"}, {}, {}, {"on": "ann"}, None, None]

def test_an_unknown_camera_word_stops_no_film(world, kit):
    first = _paper("road", "wall1"); first["shots"][0]["cam"] = {"size": "wide", "move": "swoop"}
    script, took = _told_paper(kit, world, first, lambda: {"shots": {}})
    assert took and script["kit3d"]["shots"][0]["cam"] == {"size": "wide"} and "kit_paper_mend" not in kit.steps()


# ------------------------------------------------------------------ the number follows the story, the stop is money
def _three_places(kit):
    def need(prompt):
        one = lambda n, must, secs: {"name": n, "have": "", "say": f"the {n}", "words": "", "must": must, "seconds": secs}
        return {**copy.deepcopy(NEED), "places": [one("cellar_c", False, 50), one("cellar_a", True, 5), one("cellar_b", False, 90)]}
    kit.need = need
    kit.places = lambda prompt: {"pieces": [dict(copy.deepcopy(PLACE), name=n) for n in re.findall(r'place "([a-z_]+)"', prompt)]}
    kit.paper = lambda prompt: _paper("road", "wall1")

def test_every_place_the_story_needs_is_made_the_musts_first(world, kit):
    _three_places(kit)
    _p, _script_, took = _film(world, kit)
    first, second = [a.prompt for a in kit.asks if a.step == "kit_places"]
    assert took and re.findall(r'place "([a-z_]+)"', first) == ["cellar_a", "cellar_b"] and re.findall(r'place "([a-z_]+)"', second) == ["cellar_c"]
    assert {n for _f, n in _shelf()} == {"cellar_a", "cellar_b", "cellar_c"}

def test_where_the_money_ends_the_rest_is_told_closer(world, kit, setting):
    setting("KIT_GROW_MOST_INR", "60"); _three_places(kit)
    p, _script_, took = _film(world, kit)
    assert took and kit.steps() == ["kit_need", "kit_places", "kit_paper"] and p["kit_grow_inr"] <= 60 and {n for _f, n in _shelf()} == {"cellar_a", "cellar_b"}

def test_the_line_says_needed_kept_built_and_replaced():
    from whatifs import kitgrow as KG
    st = {"have": [["a lamp", "lamp"]], "pieces": {"a": {"state": "good"}, "b": {"state": "good", "old": True}, "c": {"state": "nearest", "must": True}}}
    assert KG.count_line(st) == "needed 4 / in the library 2 / built 1 / replaced by the nearest 1 (1 of them musts)"

def test_a_story_on_the_free_credit_may_take_six_dollars_and_the_trial_only_eighty_rupees(world, kit, monkeypatch, setting):
    from whatifs import kitgrow as KG
    p = {"id": "SC1"}; assert KG.cap(p) == 120.0
    monkeypatch.setattr(KG, "credit_id", lambda p, now=None: "CRD-story-x"); assert KG.cap(p) == 6 * core.S("USD_INR", float)
    setting("KIT_TRIAL_FILM", "SC1"); assert KG.cap(p) == 80.0
