"""OUR OWN 3D KIT AS A FILM'S DRAWER (2 Jan 2027, whatifs/kit3d.py, cell KIT3D_ON, off as it ships). No key, no network, no browser; the story here is invented."""
import copy, datetime as dt, importlib.util, inspect, json, os, re, shutil, subprocess, sys, types
import pytest, yaml
from tests.test_stagejob import NOW, _dump, world      # noqa: F401 (his Drive as a dictionary, the started workflows in .sent)
from whatifs import comicfilm as CF, comicstage as CG, core, filefix as FIX, kit3d as KT, scenecut as SC, setfilm as SF, stagejob as SJ

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAY = ["A woman finds a door in the ice.", "She kneels and knocks twice.", "Far below somebody knocks back.", "She runs for the shore.", "The door opens behind her.", "Nobody ever saw her run again."]
def _voice(each=7.0):
    W, L = [], []
    for i, s in enumerate(SAY):
        ws = s.split(); L.append({"first": len(W), "last": len(W) + len(ws) - 1, "who": ""})
        for k, w in enumerate(ws): W.append({"w": w, "t0": round(i * each + k * .5, 2), "t1": round(i * each + k * .5 + .45, 2)})
    return {"clock": {"words": W, "lines": L}, "seconds": round(len(SAY) * each, 2), "units": []}
V = _voice()
PAPER = {"place": "road", "cast": {"ann": {}, "ben": {}}, "groups": {"both": ["ann", "ben"]}, "things": {"bag": {"is": "bag"}}, "shots": [
    {"from": "+0", "who": {"ann": {"at": "wall1", "do": [["run", "+0.2", "wall1", "fast"]], "look": "ahead", "face": "calm"}}, "cam": {"size": "wide"}},
    {"from": "She kneels", "who": {"ann": {"do": [["run", "knocks"]]}}, "cam": {"size": ["full", "face"]}},
    {"from": "knocks back", "who": {"ben": {"at": "wall1", "face": "fear"}}},
    {"from": "She runs+0.5", "who": {"ann": {"at": "wall1", "do": [["run", "-0.4"]]}}},
    {"from": "+3", "who": {"ann": {}}},
    {"from": "The door opens", "who": {}, "things": {"bag": ["slide", "opens"]}},
    {"from": "Nobody ever", "who": {"both": {}}}]}
def _script(paper=PAPER): return {"rows": [{"line": i, "word": 0, "kind": "scene", "place": "ice"} for i in range(len(SAY))], "lines": [{"say": s} for s in SAY], "drawer": "stage", **({"kit3d": copy.deepcopy(paper)} if paper else {})}

REAL_BACK = SF._back

@pytest.fixture
def kit(monkeypatch, tmp_path, setting):
    """The kit with a player in it, and the cell on."""
    d = tmp_path / "stage3d"; shutil.copytree(KT.HERE, d, ignore=shutil.ignore_patterns("check.py", "sounds.py", "player.js")); (d / "player.js").write_text("// plays a paper\n"); monkeypatch.setattr(KT, "HERE", str(d)); setting("KIT3D_ON", "TRUE"); setting("KIT_GROW_ON", "FALSE"); return d      # the paper's road alone: growing has its own tests (test_kitgrow_2jan)


# ------------------------------------------------------------------ the switch is off and nothing changes
def test_it_ships_switched_off(): assert core.DEFAULTS["KIT3D_ON"][0] == "FALSE" and KT.on() is False

def test_switched_off_no_film_is_taken_and_its_script_is_not_touched():
    for s in (_script(None), _script(), {"painted": {"plans": [1]}, "drawer": "stage"}):
        was = copy.deepcopy(s); s2 = dict(s); s2.pop("kit3d", None); p = {"id": "SC1"}
        assert KT.take(p, s2, V, "nowhere") is False and p == {"id": "SC1"} and s2 == {k: x for k, x in was.items() if k != "kit3d"}
    s = {"paper": {"kit3d": PAPER}, "drawer": "stage"}; p = {"id": "SC1", "desk": True}
    with pytest.raises(SF.Waits, match="never painted"): KT.take(p, s, V, "nowhere")      # 2 Jan 2027 (P77): a desk film that brings its 3D paper waits for the cell; until then it went to the painters
    assert s == {"paper": {"kit3d": PAPER}, "drawer": "stage"} and p == {"id": "SC1", "desk": True}

def test_switched_off_a_film_of_the_stage_and_a_painted_one_never_enter_the_kit(world, monkeypatch):
    """Everything of the kit but its two questions ("is it one?", "may it be one?") breaks when it is called: both other roads go through without it, with the same start and the same names as before."""
    for n, f in list(vars(KT).items()):
        if inspect.isfunction(f) and f.__module__ == KT.__name__ and n not in ("is_kit", "take", "wanted", "on", "ready", "_desk_paper"): monkeypatch.setattr(KT, n, lambda *a, _n=n, **k: pytest.fail(f"kit3d.{_n} was called"))
    from tests.test_stagejob import SCRIPT, V as SV
    with pytest.raises(SF.Waits): CF.scenes(world.p, SCRIPT, SV, world.wd("a"))
    assert world.sent == [("stage.yml", {"film": "SC1", "road": "machines"})]
    [SJ.part("SC1", k, NOW) for k in range(4)]; assert sorted(world.drawn) == ["bus", "field", "hall", "kitchen", "street"] and open(CF.scenes(world.p, SCRIPT, SV, world.wd("b")), "rb").read() == b"film"
    from whatifs import paintfilm as PF
    asked = []; monkeypatch.setattr(PF, "mend", lambda *a, **k: asked.append("mend") or 0.0); monkeypatch.setattr(PF, "covers", lambda *a, **k: asked.append("covers") or []); monkeypatch.setattr(PF, "on", lambda: True)
    painted = {"painted": {"plans": [{}], "shots": [{}]}, "drawer": "stage", "rows": [], "lines": []}
    monkeypatch.setattr(SJ, "scenes", lambda *a, **k: asked.append("scenes")); CF.scenes(world.p, painted, SV, "x"); CF.mend(world.p, painted, {"mend": []}, "x"); CF._covers(world.p, painted, "x"); assert asked == ["scenes", "mend", "covers"]

def test_the_cell_alone_does_not_start_it_while_the_player_is_missing(setting, monkeypatch, tmp_path):
    d = tmp_path / "k"; shutil.copytree(KT.HERE, d, ignore=shutil.ignore_patterns("player.js")); monkeypatch.setattr(KT, "HERE", str(d)); setting("KIT3D_ON", "TRUE"); assert KT.on() is False


# ------------------------------------------------------------------ the paper
def test_every_shot_and_deed_finds_its_second():
    shots, bad = KT.timed(PAPER, KT.words_of(V), V["seconds"]); assert bad == []
    assert [q["a"] for q in shots] == [0.0, 7.0, 15.5, 21.5, 24.5, 28.0, 35.0] and [q["b"] for q in shots] == [7.0, 15.5, 21.5, 24.5, 28.0, 35.0, 42.0]
    assert shots[1]["do"] == [[8.5, "ann", "run", "", "normal"]] and shots[3]["do"][0][0] == 21.1 and shots[0]["do"][0] == [0.2, "ann", "run", "wall1", "fast"]

def test_words_that_are_not_there_are_refused_and_unknown_names_are_taken_by_the_table(kit):
    assert KT.check(PAPER, KT.words_of(V), V["seconds"]) == []
    q = copy.deepcopy(PAPER); q["shots"][1].update({"from": "She sings"}); assert any("not in the text" in x for x in KT.check(q, KT.words_of(V), V["seconds"]))
    # 3D only since 2 January 14:24, no way back to painting: a name the kit does not know never stops a film (it was refused before)
    for change in (lambda q: q["shots"][0]["who"]["ann"]["do"][0].__setitem__(0, "fly"), lambda q: q["shots"][2]["who"].update(carl={}), lambda q: q.update(place="moon")):
        q = copy.deepcopy(PAPER); change(q); assert KT.check(q, KT.words_of(V), V["seconds"]) == [] and KT.soft(q) != q

def test_the_kits_own_checker_has_the_last_word(kit):
    (kit / "check.py").write_text("import sys, json\njson.load(open(sys.argv[1])); json.load(open(sys.argv[2])); print('MEND  shot 2: he lies and runs'); print('note  x'); print('1 to mend, 1 notes'); sys.exit(1)\n"); assert KT.check(PAPER, KT.words_of(V), V["seconds"]) == ["shot 2: he lies and runs"]

def _desk(world, tmp_path, kept=None):
    wd = world.wd("film"); os.makedirs(wd, exist_ok=True); s = _script(kept or None); world.p["plan"] = {"title": "x"}; return wd, s

def test_the_writer_writes_it_once_and_mends_it_once(kit, world, monkeypatch, tmp_path):
    _python(monkeypatch)
    from whatifs import paintfilm as PF
    monkeypatch.setattr(PF, "_purse", lambda p, after="": types.SimpleNamespace(ep="SC1", spent=lambda e: 0.0, keep=0.0, stop=1000.0, usual=0.0, top=0.0))
    wd, s = _desk(world, tmp_path); wrong = copy.deepcopy(PAPER); wrong["shots"][1]["from"] = "She sings"; asked = []
    _checker(kit, "if P['shots'][1]['from'] != 'She kneels': E.append('shot 2: a fault code has no hand for')")      # a wrong time alone is mended by code (2 Jan 2027), nobody asked
    def ask(role, prompt, system="", step="", **k):
        asked.append((step, prompt)); assert "ONLY with" in system and "scramble" in system
        return json.dumps(wrong if step == "kit_paper" else {"shots": {"2": PAPER["shots"][1]}})
    assert KT.take(world.p, s, V, wd, ask=ask) is True and s["kit3d"] == dict(PAPER, mended=True) and s["drawer"] == "kit3d" and not CF.staged(s) and [a[0] for a in asked] == ["kit_paper", "kit_paper_mend"]
    assert "0.0 | A woman finds" in asked[0][1] and "shot 2" in asked[1][1]
    again = _script(None); os.remove(os.path.join(wd, "kitpaper.json")); assert KT.take(world.p, again, V, wd, ask=ask) and len(asked) == 2      # a killed job: what was paid is taken from the Drive

def test_a_paper_that_cannot_stand_leaves_the_film_to_the_painters(kit, world, monkeypatch, tmp_path):
    _python(monkeypatch)
    from whatifs import paintfilm as PF
    monkeypatch.setattr(PF, "_purse", lambda p, after="": types.SimpleNamespace(ep="SC1", spent=lambda e: 0.0, keep=0.0, stop=1000.0, usual=0.0, top=0.0))
    wd, s = _desk(world, tmp_path); wrong = copy.deepcopy(PAPER); wrong["shots"][1]["from"] = "She sings"
    _checker(kit, "if P['shots'][1]['from'] == 'She sings': E.append('shot 2: a fault code has no hand for')")
    assert KT.take(world.p, s, V, wd, ask=lambda role, prompt, step="", **k: json.dumps(wrong if step == "kit_paper" else {"shots": {"2": wrong["shots"][1]}})) is False
    assert s["kit3d"] is None and s["drawer"] == "stage" and "faults" in world.p["kit3d_back"] and not KT.wanted(world.p, s)      # and it is not asked again
    poor = _script(None); monkeypatch.setattr(PF, "_purse", lambda p, after="": types.SimpleNamespace(ep="SC1", spent=lambda e: 999.0, keep=0.0, stop=1000.0, usual=0.0, top=0.0)); world.kept.pop("kitpaper"); os.remove(os.path.join(wd, "kitpaper.json"))
    p = {"id": "SC1"}
    with pytest.raises(SF.Waits, match="money"): KT.take(p, poor, V, wd, ask=lambda *a, **k: pytest.fail("no room, and yet asked"))      # a money stop waits (2 Jan 2027): the film is not given away for it
    assert poor["drawer"] == "stage" and "kit3d_back" not in p

def test_a_desk_paper_is_taken_without_a_call(kit, world):
    s = dict(_script(None), paper={"kit3d": PAPER}); assert KT.take({"id": "SC1", "desk": True}, s, V, "x", ask=lambda *a, **k: pytest.fail("asked")) and s["kit3d"] == PAPER
    assert not KT.wanted({"id": "SC1", "desk": True}, _script(None))      # a desk film without one keeps the road it says


# ------------------------------------------------------------------ the pieces
def _kitfilm(paper=PAPER): return dict(_script(paper), drawer="kit3d")

def test_the_pieces_cover_the_film_to_the_picture_and_only_a_changed_one_gets_a_new_name():
    s = _kitfilm(); P = KT.pieces(s, V); assert P[0]["from"] == 0 and P[-1]["to"] == round(V["seconds"] * 30) and all(a["to"] == b["from"] for a, b in zip(P, P[1:])) and len(P) == 3, P
    assert [q["name"] for q in KT.pieces(copy.deepcopy(s), json.loads(json.dumps(V)))] == [q["name"] for q in P]      # the same on every machine
    t = copy.deepcopy(s); t["kit3d"]["shots"][6]["cam"] = {"move": "push"}; Q = KT.pieces(t, V); assert [a["name"] == b["name"] for a, b in zip(P, Q)] == [True, True, False]
    t = copy.deepcopy(s); t["kit3d"]["shots"][4]["who"]["ann"] = {"face": "fear"}; Q = KT.pieces(t, V); assert [a["name"] == b["name"] for a, b in zip(P, Q)] == [True, False, False]      # she is seen again in the last one: her face stays until changed
    t = copy.deepcopy(s); t["kit3d"]["shots"][0]["who"]["ann"]["face"] = "fear"; Q = KT.pieces(t, V); assert [a["name"] == b["name"] for a, b in zip(P, Q)] == [False, False, True], "after her new spot the first shot is no more part of her"

def test_a_change_of_the_kit_draws_anew_and_a_long_film_is_shared_evenly(kit):
    s = _kitfilm(); P = KT.pieces(s, V); (kit / "figure.js").write_text("// other\n"); assert all(a["name"] != b["name"] for a, b in zip(P, KT.pieces(s, V)))
    segs = [{"frames": 600 - i} for i in range(33)]; W = KT.shares(segs); assert sorted(x for w in W for x in w) == list(range(33)) and max(sum(segs[i]["frames"] for i in w) for w in W) <= 2400

def test_a_scene_typed_by_hand_is_cut_by_its_seconds(kit):      # 2 Jan 2027: none lies in the kit any more (they are stories of ours); the way for one stands
    (kit / "scene_typed.js").write_text("// a scene\n"); P = KT.pieces(_kitfilm({"scene": "typed"}), {"clock": V["clock"], "seconds": 31.3}); assert [(q["from"], q["to"]) for q in P] == [(0, 600), (600, 939)]
    assert KT.check({"scene": "typed"}, [], 31.3) == [] and KT.check({"scene": "../x"}, [], 1) and KT.check({"scene": "other"}, [], 1)


# ------------------------------------------------------------------ drawn, kept, waited for, joined
@pytest.fixture
def film(world, monkeypatch, tmp_path):
    """A film of the kit in the making; the drawer writes the piece's numbers instead of pictures."""
    _dump(tmp_path, "script.json", _kitfilm()); _dump(tmp_path, "voice.json", V); SF._store(world.p, "script", str(tmp_path), ["script.json"]); SF._store(world.p, "voice", str(tmp_path), ["voice.json"]); monkeypatch.setattr(KT, "WORK", str(tmp_path / "work"))
    def draw(paper, words, a, b, path, size=()):
        if (a, b) in world.broken: raise CG.NotDrawn("3 pictures are missing")
        world.drawn.append((a, b)); open(path, "w").write(f"{a} {b}"); return {"a_picture": .6, "restarts": 0}
    monkeypatch.setattr(KT, "draw", draw); monkeypatch.setattr(SJ, "_shape", lambda x: (*KT.SIZE, int(open(x).read().split()[1]) - int(open(x).read().split()[0])))
    monkeypatch.setattr(CG, "joined_list", lambda paths: "".join(open(x).read() + "\n" for x in paths)); monkeypatch.setattr(FIX, "join", lambda paths, out, lst, **k: shutil.copyfile(lst, out)); return world

def test_it_asks_for_its_own_machines_once_draws_each_piece_once_and_joins(film):
    with pytest.raises(SF.Waits, match="drawn"): CF.scenes(film.p, _kitfilm(), V, film.wd("a"))
    with pytest.raises(SF.Waits, match="still to come"): CF.scenes(film.p, _kitfilm(), V, film.wd("a"))
    assert film.sent == [("kit3d.yml", {"film": "SC1"})]; film.sent.clear()
    assert all(KT.part("SC1", k, NOW)["ok"] for k in range(KT.MACHINES)) and sorted(film.drawn) == [(0, 465), (465, 1050), (1050, 1260)] and KT.done("SC1", NOW) is True and film.sent == [("special.yml", {"kind": "set"})]
    assert open(KT.scenes(film.p, _kitfilm(), V, film.wd("b"), NOW)).read() == "0 465\n465 1050\n1050 1260\n" and not film.p["kit_drawing"]; n = len(film.drawn); [KT.part("SC1", k, NOW) for k in range(KT.MACHINES)]; assert len(film.drawn) == n

def test_a_piece_that_failed_is_asked_again_and_after_three_starts_the_film_is_painted(film):
    film.broken = {(465, 1050)}; s, t = _kitfilm(), NOW
    for n in range(1, 4):
        with pytest.raises(SF.Waits): KT.scenes(film.p, s, V, film.wd("c"), t)
        assert len([x for x in film.sent if x[0] == "kit3d.yml"]) == n; [KT.part("SC1", k, t) for k in range(KT.MACHINES)]; t += dt.timedelta(hours=2, minutes=1)
    with pytest.raises(SF.Waits): KT.scenes(film.p, s, V, film.wd("c"), t)
    os.makedirs(film.wd("c"), exist_ok=True); s["pictures"] = []
    with pytest.raises(SF.Waits, match="painted from its next job"): KT.scenes(film.p, s, V, film.wd("c"), t + dt.timedelta(hours=3))
    kept = json.loads(film.kept["script"][0]["script.json"]); assert kept["kit3d"] is None and kept["drawer"] == "stage" and "pictures" not in kept and "missing" in film.p["kit3d_back"]      # its next job goes the painted road from the same voice

def test_the_last_machine_asks_again_for_what_is_missing_at_once(film):
    film.p.update(kit_draws=1); assert KT.done("SC1", NOW) is False and film.sent == [("kit3d.yml", {"film": "SC1"})] and film.p["kit_draws"] == 2

def test_a_film_asks_for_the_machines_eight_times_in_its_whole_life_whatever_is_written_anew(film, monkeypatch):
    """2 Jan 2027: kit_draws begins again with every round, so a film sent back again and again drew without end. kit_ever is never set back."""
    film.broken = {(465, 1050)}; t = NOW; starts = lambda: len([x for x in film.sent if x[0] == "kit3d.yml"])
    for n in range(20):
        film.p.update(rounds=n); s = _kitfilm(); s["pictures"] = []; os.makedirs(film.wd("e"), exist_ok=True); t += dt.timedelta(hours=3)      # a new round each time: its own counter stands at 0
        with pytest.raises(SF.Waits): KT.scenes(film.p, s, V, film.wd("e"), t)
        if s["kit3d"] is None: break
    assert starts() == KT.EVER == 8 and film.p["kit_ever"] == 8 and "8 in its whole life" in film.p["kit3d_back"]      # then it is painted, never held
    film.p.update(kit_draws=1); assert KT.done("SC1", t) is not True or starts() == 8; assert starts() == 8, "the last machine asks for no ninth either"

def test_no_shot_is_written_anew_and_no_paper_bought_when_its_starts_are_used_up(film, setting, monkeypatch):
    wd = film.wd("u"); os.makedirs(wd); _dump(__import__("pathlib").Path(wd), "voice.json", V); s = _kitfilm(); before = copy.deepcopy(s); film.p["kit_ever"] = KT.EVER - KT.STARTS + 1
    monkeypatch.setattr("whatifs.comicwrite._door", lambda *a, **k: pytest.fail("a paid ask")); assert KT.mend(film.p, s, {"mend": [{"row": 5, "why": "nobody knows who runs"}]}, wd) == 0.0 and s == before      # the finished film stands
    monkeypatch.setattr(KT, "on", lambda: True); assert KT.wanted(dict(film.p), _script(None)) is False and KT.wanted({"id": "SC1", "kit_ever": KT.EVER - KT.STARTS}, _script(None)) is True

def test_a_piece_of_the_wrong_length_is_never_joined(film, monkeypatch):
    [KT.part("SC1", k, NOW) for k in range(KT.MACHINES)]; monkeypatch.setattr(SJ, "_shape", lambda x: (1920, 1080, 7)); lost = []; monkeypatch.setattr(SF.SPL, "_row", lambda *a, **k: lost.append(a[1]))
    with pytest.raises(SF.Waits, match="wrong"): KT.scenes(film.p, _kitfilm(), V, film.wd("d"), NOW)
    assert lost == ["SC1|kscene000", "SC1|kscene001", "SC1|kscene002"]      # all wrong pieces at once (2 Jan 2027, the cold reading): one a start used up the film's starts

def test_paused_or_another_film_draws_nothing(film):
    film.off = True; assert KT.part("SC1", 0, NOW)["ok"] is False; film.off = False; assert KT.part("SC2", 0, NOW)["ok"] is False and film.drawn == []

def test_the_drawer_is_told_everything_and_its_no_is_heard(monkeypatch, tmp_path):
    got = []; monkeypatch.setattr(CG, "ready", lambda: None); monkeypatch.setattr(KT, "_black", lambda *a: 0); said = {"pictures": 30, "missing": 0, "restarts": 0}
    monkeypatch.setattr(KT.subprocess, "run", lambda cmd, **k: got.append(cmd) or types.SimpleNamespace(stdout="PAGE 0 x\n" + json.dumps(said), stderr=""))
    KT.run_draw(PAPER, KT.words_of(V), str(tmp_path / "o"), 30, 60); c = " ".join(got[0]); assert "draw.mjs" in c and " from=30 to=60 " in c and "scene=player" in c and "w=1920 h=1080" in c and json.load(open(tmp_path / "o" / "paper.json")) == KT.soft(PAPER)      # what is drawn is the softened paper: a deed with no target gets one
    KT.run_draw({"scene": "typed"}, [], str(tmp_path / "o"), 0, 1); assert "scene=scene_typed" in " ".join(got[1]); said["missing"] = 2
    with pytest.raises(CG.NotDrawn, match="2 pictures"): KT.run_draw(PAPER, [], str(tmp_path / "o"), 0, 1)
    js = open(os.path.join(ROOT, "whatifs", "stage3d", "draw.mjs"), encoding="utf-8").read(); assert "'/paper.json': a.paper" in js and "'..', 'stage', 'node_modules', 'three'" in js

def test_the_kit_in_the_pipeline_is_whole():
    """Every program the road starts lies there, and what the player asks the page for is what the drawer hands out."""
    assert KT.ready(); d = lambda n: open(os.path.join(KT.HERE, n), encoding="utf-8").read(); js, pl = d("draw.mjs"), d("player.js"); assert "q.set('paper', 'paper'); q.set('words', 'words')" in js and "nm(q.paper" in pl and "nm(q.words" in pl
    files = re.search(r"FILES = \[(.*?)\]", d("parts.js")).group(1); assert all(os.path.isfile(os.path.join(KT.HERE, n)) for n in re.findall(r'"([^"]+)"', files)); assert "upright(" in d("main.js") and "sound_list.mjs" in d("walk.mjs") and os.path.isfile(os.path.join(KT.HERE, "sound_list.mjs"))
    assert all("PLACE " in x or x for x in KT._names().split("\n\n")) and "DEEDS" in KT._names()

def test_no_story_of_ours_lies_in_the_public_kit():
    """Help desk 6, 2 Jan 2027: the repository is public, so the kit holds parts, names and rules, never a scene or a person of one of our films."""
    names = os.listdir(KT.HERE); assert not [n for n in names if n.startswith("scene_")]
    assert all('"by"' not in open(os.path.join(KT.HERE, n), encoding="utf-8").read() for n in names if n.endswith(".json")) and "'player'" in open(os.path.join(KT.HERE, "main.js"), encoding="utf-8").read()

def test_why_a_browser_began_again_is_on_the_record(monkeypatch, tmp_path):
    monkeypatch.setattr(CG, "ready", lambda: None); monkeypatch.setattr(KT, "_black", lambda *a: 0)
    monkeypatch.setattr(KT.subprocess, "run", lambda cmd, **k: types.SimpleNamespace(stdout="browser 1 again: the drawing engine died\n" + json.dumps({"pictures": 1, "missing": 0, "restarts": 1}), stderr=""))
    assert KT.run_draw(PAPER, [], str(tmp_path / "o"), 0, 1)["again"] == ["1 again: the drawing engine died"]

def test_a_thing_that_goes_before_it_comes_is_named_before_anything_is_drawn():
    """Cold read, point 11: the player looks for "until" after "since"; the checker looked from the film's beginning, and the drawing died."""
    spec = importlib.util.spec_from_file_location("kitcheck", os.path.join(KT.HERE, "check.py")); CK = importlib.util.module_from_spec(spec); spec.loader.exec_module(CK)
    with open(os.path.join(KT.HERE, "lists.json"), encoding="utf-8") as f: L = json.load(f)
    words = [[.1, "stop"], [.9, "go"], [1.5, "home"]]; paper = lambda until: {"place": list(L["places"])[0], "things": {"b": {"is": "bag", "since": "go", "until": until}}, "shots": [{"from": "+0"}]}
    said = lambda until: [x for x in CK.check(paper(until), words, L)[0] if x.startswith("thing b") and "not spoken" in x]; assert said("stop") and not said("home")

def test_a_picture_that_cannot_be_read_costs_its_piece_and_not_the_machine(film, monkeypatch):
    """Cold read, point 2: an empty picture stopped the machine, and its other pieces were not drawn."""
    film.p.update(kit_drawing="x"); was = KT.draw; monkeypatch.setattr(KT, "draw", lambda paper, words, a, b, path, size=(): (_ for _ in ()).throw(OSError("cannot identify image file")) if a == 465 else was(paper, words, a, b, path, size))
    got = [KT.part("SC1", k, NOW) for k in range(KT.MACHINES)]; assert sorted(film.drawn) == [(0, 465), (1050, 1260)] and sum(len(g["failed"]) for g in got) == 1

def test_black_pictures_are_no_pictures(tmp_path):
    from PIL import Image
    for n in range(20): Image.new("RGB", (64, 36), (200, 190, 180)).save(tmp_path / f"f{n:05d}.jpg")
    assert KT._black(str(tmp_path), 0, 20) == 0
    for n in range(8, 13): Image.new("RGB", (64, 36)).save(tmp_path / f"f{n:05d}.jpg")
    assert KT._black(str(tmp_path), 0, 20) == 5


# ------------------------------------------------------------------ mended, sounded, covered, cut into Shorts
def test_only_the_named_shot_is_written_and_drawn_anew(film, monkeypatch):
    from whatifs import paintfilm as PF
    monkeypatch.setattr(PF, "_purse", lambda p, after="": types.SimpleNamespace(ep="SC1", spent=lambda e: 0.0, keep=0.0, stop=1000.0, usual=0.0, top=0.0))
    wd = film.wd("m"); os.makedirs(wd); _dump(tmp := __import__("pathlib").Path(wd), "voice.json", V); s = _kitfilm(); was = [q["name"] for q in KT.pieces(s, V)]; new = dict(PAPER["shots"][6], cam={"move": "push", "size": "face"})
    ask = lambda role, prompt, **k: json.dumps({"shots": {"7": new}}) if "shot 7: nobody knows who runs" in prompt else pytest.fail(prompt[:200])
    monkeypatch.setattr(KT, "_names", lambda *a: "DEEDS"); monkeypatch.setattr(KT, "check", lambda *a: []); monkeypatch.setattr("whatifs.comicwrite._door", ask); assert CF.mend(film.p, s, {"mend": [{"row": 5, "why": "nobody knows who runs"}]}, wd) == 0.0
    assert s["kit3d"]["shots"][6] == new and [a == q["name"] for a, q in zip(was, KT.pieces(s, V))] == [True, True, False] and json.loads(film.kept["script"][0]["script.json"])["kit3d"]["shots"][6] == new
    monkeypatch.setattr("whatifs.comicwrite._door", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no answer"))); before = copy.deepcopy(s); CF.mend(film.p, s, {"mend": [{"row": 5, "why": "again"}]}, wd); assert s == before      # the film stands

def _mix(tmp_path, rate=48000):
    """A finished mix: a narrator (a tone on each of his words) over a soft bed."""
    import numpy as np, soundfile as sf
    n = int(V["seconds"] * rate); t = np.arange(n) / rate; on = np.zeros(n)
    for w in V["clock"]["words"]: on[int(w["t0"] * rate):int(w["t1"] * rate)] = 1
    voice = .3 * np.sin(2 * np.pi * 220 * t) * on; sf.write(tmp_path / "voice.wav", voice.astype("float32"), rate); sf.write(tmp_path / "mix.wav", np.stack([voice * .9 + .002 * np.sin(2 * np.pi * 90 * t)] * 2, 1).astype("float32"), rate)
    L = V["clock"]["lines"]; W = V["clock"]["words"]; return str(tmp_path / "mix.wav"), str(tmp_path / "voice.wav"), dict(V, units=[{"t0": W[x["first"]]["t0"], "t1": W[x["last"]]["t1"], "line": i} for i, x in enumerate(L)]), voice

@pytest.mark.parametrize("rate", [48000, 44100])
def test_the_kits_own_sounds_lie_on_their_deeds_under_every_word(kit, tmp_path, monkeypatch, rate):
    import numpy as np, soundfile as sf
    monkeypatch.setattr(KT, "_walked", lambda script, v: {"seconds": v["seconds"], "cues": KT.cues(script, v), "shots": []}); KT._MADE.clear(); s = _kitfilm(); assert KT.cues(s, V)[:2] == [[0.2, "run", "ann", None, None, "fast"], [8.5, "run", "ann", None, None, "normal"]] and [29.0, "bag.slide", "bag", None, None, "normal"] in KT.cues(s, V)
    path, voice, v, clean = _mix(tmp_path, rate); before = sf.read(path, always_2d=True)[0]; assert KT.own_sounds(path, s, v, voice) == []      # no sound program yet: the mix stays as it was
    assert np.array_equal(sf.read(path, always_2d=True)[0], before)
    for n in ("sounds.py", "sound_paper.py"): shutil.copy(os.path.join(ROOT, "whatifs", "stage3d", n), kit / n)
    laid = KT.own_sounds(path, s, v, voice); assert laid and any("step" in n for _t, n in laid); after = sf.read(path, always_2d=True)[0]; own = after - before; assert after.shape == before.shape and np.abs(after).max() <= 1
    loud = lambda x, a, b: float(np.sqrt(np.mean(x[int(a * rate):int(b * rate)] ** 2)))
    assert loud(own, 9.6, 12.0) > 1e-3, "her steps are not heard in the pause"; word = [(w["t0"], w["t1"]) for w in V["clock"]["words"]]; assert max(20 * np.log10(loud(own, a + .05, b - .05) / loud(before, a + .05, b - .05)) for a, b in word) < -14, "a deed lies over a word"

def test_a_broken_sound_program_costs_a_line_and_no_film(kit, tmp_path, monkeypatch):
    import soundfile as sf
    path, voice, v, _c = _mix(tmp_path); was = open(path, "rb").read(); KT._MADE.clear()
    for n in ("sounds.py", "sound_paper.py"): (kit / n).write_text("def film(*a): raise ValueError('x')\n")
    assert KT.own_sounds(path, _kitfilm(), v, voice) == [] and open(path, "rb").read() == was

def test_a_walk_that_lists_too_few_deeds_is_not_believed(monkeypatch):
    def run(cmd, **k): open(cmd[-1], "w").write('{"seconds": 42, "cues": [], "shots": []}')
    monkeypatch.setattr(KT.subprocess, "run", run); assert KT._walked(_kitfilm(), V)["cues"] == KT.cues(_kitfilm(), V)

def test_where_the_walk_cannot_be_made_the_sounds_lie_in_the_middle(monkeypatch):
    monkeypatch.setattr(KT.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError("no node"))); got = KT._walked(_kitfilm(), V); assert got["cues"] == KT.cues(_kitfilm(), V) and len(got["shots"]) == 7 and got["shots"][0] == {"a": 0.0, "b": 7.0, "in": "road"}

def test_its_record_says_who_drew_it_and_its_best_seconds_are_near_shots():
    s = _kitfilm(); t = KT.strong(s, V); assert len(t) == 2 and 7.0 <= t[0] < 15.5 and abs(t[0] - t[1]) > 15 and "KT.DRAWER" in inspect.getsource(CF.record)

def test_a_short_of_it_is_staged_anew_for_the_phone(monkeypatch, tmp_path):
    got = []; monkeypatch.setattr(KT, "draw", lambda paper, words, a, b, path, size=(): got.append((a, b, size)) or open(path, "w").write("x")); monkeypatch.setattr(KT.subprocess, "run", lambda cmd, **k: open(cmd[-1], "w").write("held")); monkeypatch.setattr(CG, "joined_list", lambda p: "l"); monkeypatch.setattr(FIX, "join", lambda p, out, l, **k: open(out, "w").write(f"{len(p)}"))
    KT.short(_kitfilm(), V, [(7.0, 15.0, 8.0)], str(tmp_path / "s.mp4")); assert got == [(210, 450, (1080, 1920))] and sorted(x for x in os.listdir(tmp_path) if x.endswith("mp4")) == ["s.mp4"]; got.clear()
    KT.short(_kitfilm(), V, [(0.0, 2.0, 2.5), (7.0, 9.0, 2.0)], str(tmp_path / "s.mp4")); assert [x[:2] for x in got] == [(0, 60), (210, 270)] and open(tmp_path / "s.mp4").read() == "2" and sorted(x for x in os.listdir(tmp_path) if x.endswith("mp4")) == ["s.mp4"]
    src = inspect.getsource(SC._run); assert "KT.short(script, voice, pieces(voice, p), silent, act=not p.get(" in src and src.count("not KT.is_kit(script)") == 2


# ------------------------------------------------------------------ its machines
def test_the_workflow_gives_the_machines_no_paid_key_and_as_many_as_the_code_shares_over():
    with open(os.path.join(ROOT, ".github", "workflows", "kit3d.yml"), encoding="utf-8") as f: txt = f.read()
    y = yaml.safe_load(txt); draw = y["jobs"]["draw"]; assert draw["strategy"] == {"fail-fast": False, "matrix": {"part": list(range(KT.MACHINES))}} and y["jobs"]["done"]["needs"] == ["draw"] and y["permissions"] == {"contents": "read"}
    for k in ("ANTHROPIC", "GEMINI", "FAL", "ELEVEN", "META", "WA_"): assert k not in txt
    assert "npm ci --ignore-scripts" in txt and "mesa-vulkan-drivers" in txt and '"$FILM" "$PART"' in txt and txt.count("if: failure()") == 2

def test_the_command_goes_to_the_machine_and_to_the_end(monkeypatch, capsys):
    from whatifs import cli
    got = []; monkeypatch.setattr(KT, "part", lambda f, k: got.append((f, k)) or {"ok": True}); monkeypatch.setattr(KT, "done", lambda f: got.append((f, "done")) or True)
    src = inspect.getsource(cli); assert 'cmd == "kit3d"' in src and 'cmd == "kit3dpart"' in src and "KT.part(sys.argv[2], int(sys.argv[3]))" in src and "KT.done(sys.argv[2])" in src


# ------------------------------------------------------------------ 2 Jan 2027: a taste fault, the head and a passing error never cost the film
REAL_RUN = subprocess.run
def _python(monkeypatch):
    """The drawing world fakes subprocess.run for ffmpeg (an int comes back); the kit's checker is real python."""
    fake = subprocess.run; monkeypatch.setattr(subprocess, "run", lambda cmd, *a, **k: REAL_RUN(cmd, *a, **k) if cmd and cmd[0] == sys.executable else fake(cmd, *a, **k))

def _rich(monkeypatch):
    from whatifs import paintfilm as PF
    _python(monkeypatch)
    monkeypatch.setattr(PF, "_purse", lambda p, after="": types.SimpleNamespace(ep="SC1", spent=lambda e: 0.0, keep=0.0, stop=1000.0, usual=0.0, top=0.0))

def _checker(kit, body):
    (kit / "check.py").write_text("import sys, json\nP = json.load(open(sys.argv[1])); E = []\n" + body + "\nfor x in E: print('MEND  ' + x)\nsys.exit(1 if E else 0)\n")

def test_the_kits_checker_runs_also_when_a_time_is_wrong(kit):
    _checker(kit, "E.append('shot 2: he lies and runs')")
    q = copy.deepcopy(PAPER); q["shots"][1]["from"] = "She sings"; bad = KT.check(q, KT.words_of(V), V["seconds"])
    assert any("not in the text" in x for x in bad) and "shot 2: he lies and runs" in bad

def test_a_taste_fault_left_after_the_mend_never_costs_the_film(kit, world, monkeypatch, tmp_path):
    _rich(monkeypatch); _checker(kit, "E += ['shot 2: lasts 6.0 s, longer than 4.6 s. Cut it in two.', 'shot 3: the same picture (ann) for the 3rd time within 10 shots.', 'shot 4: nobody does anything for 3.0 s (from second 0.0 of the shot).']")
    wd, s = _desk(world, tmp_path); asked = []
    def ask(role, prompt, system="", step="", **k):
        asked.append((step, prompt)); return json.dumps(PAPER if step == "kit_paper" else {"shots": {"2": PAPER["shots"][1]}})
    assert KT.take(world.p, s, V, wd, ask=ask) is True and s["drawer"] == "kit3d" and "kit3d_back" not in world.p and [a[0] for a in asked] == ["kit_paper", "kit_paper_mend"] and "longer than" in asked[1][1]

def test_a_desk_paper_is_not_lost_to_taste(kit, world, monkeypatch):
    _python(monkeypatch); _checker(kit, "E.append('shot 2: lasts 6.0 s, longer than 4.6 s.')"); s = dict(_script(None), paper={"kit3d": PAPER})
    assert KT.take({"id": "SC1", "desk": True}, s, V, "x", ask=lambda *a, **k: pytest.fail("asked")) is True

def test_an_unknown_look_is_dropped_by_code_and_nothing_is_asked_for_it(kit, world, monkeypatch, tmp_path):
    _rich(monkeypatch); _checker(kit, "if 'wear' in P['cast']['ann'].get('look', {}): E.append('cast ann: \"wear\" is not a look.')")
    wd, s = _desk(world, tmp_path); q = copy.deepcopy(PAPER); q["cast"]["ann"] = {"look": {"wear": "x", "hat": 1}}; asked = []
    assert KT.take(world.p, s, V, wd, ask=lambda role, prompt, step="", **k: asked.append(step) or json.dumps(q)) is True and asked == ["kit_paper"] and (lk := KT.soft(s["kit3d"])["cast"]["ann"]["look"])["hat"] == 1 and "wear" not in lk

def test_the_mend_may_write_the_head_anew(kit, world, monkeypatch, tmp_path):
    _rich(monkeypatch); _checker(kit, "if not P['things']['bag'].get('big'): E.append('thing bag: a small bag is not what the story means.')")      # a fault code has no hand for (a wrong name it takes by itself)
    wd, s = _desk(world, tmp_path); q = copy.deepcopy(PAPER); q["things"]["bag"] = {"is": "sack"}; asked = []
    def ask(role, prompt, system="", step="", **k):
        asked.append(step); assert step == "kit_paper" or ('"head"' in system and "THE HEAD" in prompt)
        return json.dumps(q if step == "kit_paper" else {"head": {"things": {"bag": {"is": "bag", "big": 1}}}})
    assert KT.take(world.p, s, V, wd, ask=ask) is True and s["kit3d"]["things"] == {"bag": {"is": "bag", "big": 1}} and asked == ["kit_paper", "kit_paper_mend"]

def test_a_passing_error_waits_and_the_paper_that_was_paid_is_not_bought_twice(kit, world, monkeypatch, tmp_path):
    _rich(monkeypatch); _checker(kit, "if P['shots'][1]['from'] == 'She sings': E.append('shot 2: wrong')")
    wd, s = _desk(world, tmp_path); q = copy.deepcopy(PAPER); q["shots"][1]["from"] = "She sings"; asked = []
    def ask(role, prompt, system="", step="", **k):
        asked.append(step)
        if step == "kit_paper": return json.dumps(q)
        raise RuntimeError("503 overloaded")
    p = world.p
    for _ in range(2):
        with pytest.raises(SF.Waits): KT.take(p, s, V, wd, ask=ask)
    assert p.get("after") and "kit3d_back" not in p and asked.count("kit_paper") == 1
    assert KT.take(p, s, V, wd, ask=ask) is False and "kit3d_back" in p and asked.count("kit_paper") == 1      # the third time in a row it is no passing one


# ------------------------------------------------------------------ the road's last three holes (2 January, read by an outside helper, mended here)
def test_a_kept_piece_that_is_gone_or_broken_is_drawn_again_and_a_moment_of_drives_is_not(film, monkeypatch):
    import zipfile
    from whatifs import publish as PUB
    [KT.part("SC1", k, NOW) for k in range(KT.MACHINES)]; back, lost = SF._back, []; monkeypatch.setattr(SF.SPL, "_row", lambda *a, **k: lost.append((a[1], k)))
    def at(bad):
        def f(p, wd, only=""):
            if only in bad: raise bad[only]
            return back(p, wd, only)
        return f
    monkeypatch.setattr(SF, "_back", at({"kscene001": PUB.DriveGone("404"), "kscene002": zipfile.BadZipFile("x")}))
    with pytest.raises(SF.Waits, match="2 of its kept pieces"): KT.scenes(film.p, _kitfilm(), V, film.wd("g1"), NOW)
    assert lost == [("SC1|kscene001", {"json": "{}"}), ("SC1|kscene002", {"json": "{}"})] and not film.p.get("kit_drawing"); lost.clear()
    monkeypatch.setattr(SF, "_back", at({"kscene001": ConnectionError("away")}))
    with pytest.raises(ConnectionError): KT.scenes(film.p, _kitfilm(), V, film.wd("g2"), NOW)
    assert lost == []

def test_when_no_start_is_left_the_film_goes_on_at_once_and_not_hours_later(film):
    film.broken = {(465, 1050)}; s = _kitfilm()
    with pytest.raises(SF.Waits): KT.scenes(film.p, s, V, film.wd("h"), NOW)
    film.p["kit_draws"] = KT.STARTS; t = NOW + dt.timedelta(minutes=20)
    assert KT.done("SC1", t) is True and film.p["kit_drawing"] is None
    os.makedirs(film.wd("h"), exist_ok=True)
    with pytest.raises(SF.Waits, match="did not come|as it was"): KT.scenes(film.p, s, V, film.wd("h"), t)

def test_a_mend_whose_order_is_still_out_gives_its_round_back(monkeypatch):
    from whatifs import models as M
    kept, p = [], {"id": "SC1", "rounds": 1}; monkeypatch.setattr(CF, "_keep", lambda p: kept.append(p["rounds"]))
    monkeypatch.setattr(CF, "mend", lambda *a: (_ for _ in ()).throw(M.BatchLater("out")))
    with pytest.raises(M.BatchLater): CF._mend_round(p, {}, {}, "", 0)
    assert p["rounds"] == 1 and kept == [2, 1]
    monkeypatch.setattr(CF, "mend", lambda *a: 3); assert CF._mend_round(p, {}, {}, "", 1) == 3 and p["rounds"] == 2 and p["under"] == 3

def test_a_shot_that_begins_after_the_end_is_named_and_makes_no_piece():
    w = [[0.0, .5, "go"]]; got, bad = KT.timed({"shots": [{"from": "+0"}, {"from": "+20"}]}, w, 10.0); assert len(got) == 1 and got[0]["b"] == 10.0 and "after the film has ended" in bad[0]

def test_a_lost_piece_does_not_stop_the_job_before_it_can_be_drawn_again(film, monkeypatch, tmp_path):
    """The film's job brings everything back first: one lost piece ended it there, every hour, and the kit never heard of it."""
    from whatifs import publish as PUB
    wd = str(tmp_path / "all"); os.makedirs(wd); rows = {"kscene001": {"short_id": "x"}, "voice": {"short_id": "y"}}
    monkeypatch.setattr(SF, "_back", REAL_BACK); monkeypatch.setattr(SF, "_rows", lambda p: rows); monkeypatch.setattr(PUB, "drive_download", lambda i, z: (_ for _ in ()).throw(PUB.DriveGone(i)) if i == "x" else shutil.copyfile(_zip(tmp_path), z))
    assert SF._back({"id": "SC1"}, wd) == {"voice": {}}
    with pytest.raises(PUB.DriveGone): SF._back({"id": "SC1"}, wd, "kscene001")
    rows["voice"]["short_id"] = "x"
    with pytest.raises(PUB.DriveGone): SF._back({"id": "SC1"}, wd)

def _zip(d):
    import zipfile
    z = str(d / "one.zip")
    with zipfile.ZipFile(z, "w") as f: f.writestr("voice.json", "{}")
    return z
