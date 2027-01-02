"""3D only, no way back to painting: an unknown name never stops a piece, nothing left out crashes it, and a shot that cannot be drawn says so in one line."""
import functools, json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); STAGE = os.path.join(HERE, "..", "whatifs", "stage3d")
sys.path.insert(0, STAGE)
import soften as SO      # noqa: E402
def needs_node(test):      # every test machine installs both (npm ci in whatifs/stage): a missing one is red by name, never skipped
    @functools.wraps(test)
    def run(*a, **k):
        assert not (not shutil.which("node") or not os.path.isfile(os.path.join(STAGE, "..", "stage", "node_modules", "three", "build", "three.module.js"))), "node or three.js is missing: npm ci in whatifs/stage"
        return test(*a, **k)
    return run
with open(os.path.join(STAGE, "lists.json"), encoding="utf-8") as f: L = json.load(f)
WORDS = [[i * 0.5, w] for i, w in enumerate("the night was long and he did not sleep until the morning came over the city and the river again".split())]

# every kind of name wrong, and every kind of thing left out
ODD = {"place": "marble throne hall of the emperor", "cast": {"bo": {"look": {"cloak_colour": "red"}}, "ada": {"look": {"is": "empress"}}},
       "things": {"sceptre": {"is": "golden sceptre"}, "phone": {"is": "telephone"}},
       "shots": [{"from": "+0", "who": {"bo": {"do": [["somersault", "+0.2"]], "face": "overjoyed"}, "stranger": {}}, "cam": {"move": "zoom in", "size": "closeup", "side": "behind", "high": "overhead"}},
                 {"from": "he did", "in": "bedroom", "who": {"bo": {"do": [["embrace", "+0.2"]], "look": "the window"}, "ada": {"at": "by the fountain"}}, "cam": {"on": "nobody_known"}, "light": [["aurora", "sceptre"]], "things": {"ghost": ["boo"]}},
                 {"from": "the morning", "who": {}, "cam": {"move": "follow"}}]}


def test_unknown_names_are_taken_by_the_table_and_named_once():
    p, lines = SO.soften(ODD, L)
    assert p["place"] == "road" and p["things"]["phone"]["is"] == "radio" and p["cast"]["ada"]["look"]["is"] == "woman", p
    s = p["shots"][0]
    assert s["who"]["bo"]["face"] == "joy" and s["cam"] == {"move": "push", "size": "face", "side": "back", "high": "top"}, s
    assert all(d[0] in L["deeds"] for q in p["shots"] for w in q["who"].values() for d in w.get("do", []))
    assert all(x.startswith(("KITNAME {", "KITDEFAULT {")) and json.loads(x.split(" ", 1)[1]) for x in lines)
    assert sum('"asked": "somersault"' in x for x in lines) == 1 and sum("marble throne hall" in x for x in lines) == 1
    again, more = SO.soften(p, L)
    assert more == [] and again is p, "a paper that needs nothing is not touched"
    assert ODD["place"] != "road", "the paper given in is not touched"


def test_a_paper_with_no_place_to_stand_partner_or_target_gets_defaults():
    p, lines = SO.soften({"cast": {"a": {}}, "shots": [{"who": {"a": {"do": [["walk"], ["embrace", "+1"]]}}}]}, L)
    do = p["shots"][0]["who"]["a"]["do"]
    assert p["shots"][0]["who"]["a"]["at"] in L["places"][p["place"]]["spots"] and do[0][2] in L["places"][p["place"]]["spots"], p
    assert [d[0] for d in do] == ["walk"], "nobody to embrace: the deed is left out, not crashed on"
    assert any('"used": "left out"' in x for x in lines)


def test_the_paper_check_does_not_stop_on_unknown_names(tmp_path):
    a, b = tmp_path / "p.json", tmp_path / "w.json"; a.write_text(json.dumps(ODD), encoding="utf-8"); b.write_text(json.dumps(WORDS), encoding="utf-8")
    r = subprocess.run([sys.executable, os.path.join(STAGE, "check.py"), str(a), str(b)], capture_output=True, text=True, timeout=400)
    bad = [x for x in r.stdout.splitlines() if x.startswith("MEND")]
    assert not [x for x in bad if "there is no" in x.lower() or "not a look" in x or "never said where" in x or "needs a" in x], r.stdout
    assert "KITNAME {" in r.stdout


def test_the_road_draws_the_softened_paper(monkeypatch):
    sys.path.insert(0, os.path.join(HERE, ".."))
    from whatifs import kit3d
    got = kit3d.soft(ODD)
    assert got["place"] == "road" and got["things"]["phone"]["is"] == "radio"
    assert kit3d.closed(ODD, {"seconds": 12, "clock": {"words": [{"w": w, "t0": t} for t, w in WORDS]}})["place"] == "road"


def _js(tmp_path, paper, words, body):
    """The player in plain node on a paper: every line it says comes back with what the body prints last."""
    (tmp_path / "p.json").write_text(json.dumps(paper), encoding="utf-8"); (tmp_path / "w.json").write_text(json.dumps(words), encoding="utf-8")
    here = "file:///" + os.path.abspath(STAGE).replace("\\", "/").lstrip("/") + "/"; f = tmp_path / "t.mjs"
    f.write_text("const K = %s, fs = await import('node:fs'), rd = p => JSON.parse(fs.readFileSync(p, 'utf8'));\nglobalThis.PAPER = rd(%s); globalThis.WORDS = rd(%s); globalThis.READ = n => n === 'lists.json' ? rd(new URL(K + n)) : globalThis.PAPER;\nconst said = [], lg = console.log; console.log = x => said.push(String(x));\nconst P = await import(K + 'player.js'), w = new P.World(() => {});\n%s\nlg(JSON.stringify({ out, said }));\n"
                 % (json.dumps(here), json.dumps(str(tmp_path / "p.json")), json.dumps(str(tmp_path / "w.json")), body))
    r = subprocess.run([shutil.which("node"), "--import", here + "nodeload.mjs", str(f)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


ALL = "const out = []; for (const S of P.SHOTS) { w.begin(S); for (let t = S.a; t < S.b; t += 0.2) w.step(t); w.view(S.a); out.push(S.i); }"


@needs_node
def test_every_shot_of_the_softened_odd_paper_is_drawn(tmp_path):
    got = _js(tmp_path, SO.soften(ODD, L)[0], WORDS, ALL)
    assert got["out"] == [0, 1, 2] and not [x for x in got["said"] if x.startswith("KITSHOT")], got


@needs_node
def test_a_shot_that_cannot_be_drawn_as_written_says_so_in_one_line_and_the_film_goes_on(tmp_path):
    paper = {"place": "road", "cast": {"bo": {}}, "things": {"x": {"is": "no_such_thing", "at": "no_such_spot"}},
             "shots": [{"from": "+0", "who": {"bo": {"at": "room_mid", "do": [["no_such_deed", "+0.2"]]}}}, {"from": "words nobody speaks", "who": {"bo": {"at": "nowhere_at_all"}}, "cam": {"on": "nobody"}}, {"from": "+2", "who": {"bo": {}}}]}
    got = _js(tmp_path, paper, WORDS, ALL)
    rows = [json.loads(x.split(" ", 1)[1]) for x in got["said"] if x.startswith("KITSHOT ")]
    assert got["out"] == [0, 1, 2] and rows and all(isinstance(r["shot"], int) and r["why"] for r in rows) and len({r["shot"] for r in rows}) == len(rows), got


def test_the_road_reads_the_shot_lines():
    sys.path.insert(0, os.path.join(HERE, ".."))
    from whatifs import kit3d
    assert kit3d.shots_left(['PAGE 0 KITSHOT {"shot": 3, "why": "a"}', 'PAGE 1 KITSHOT {"shot": 3, "why": "a"}', "KITSHOT not json", '{"pictures": 1}']) == [{"shot": 3, "why": "a"}]


@needs_node
def test_a_grown_piece_with_no_positions_or_sizes_is_still_built(tmp_path):
    bare = {"form": "place", "name": "bare", "parts": [{"shape": "box"}, {"shape": "cyl", "paint": "stone"}, {"effect": "fire"}, {"effect": "smoke"}, {"effect": "glow"}, {"shape": "no_such_shape"}]}
    paper = {"place": "bare", "cast": {"bo": {}}, "things": {"c": {"is": "bare_thing", "at": "mid"}}, "shots": [{"from": "+0", "who": {"bo": {"at": "mid"}}}],
             "grown": {"places": {"bare": bare}, "things": {"bare_thing": {"form": "thing", "name": "bare_thing", "parts": [{"shape": "box"}, {"effect": "water"}]}}}}
    got = _js(tmp_path, SO.soften(paper, L)[0], WORDS, ALL)
    assert got["out"] == [0] and not [x for x in got["said"] if x.startswith("KITSHOT")], got


def test_the_writer_is_given_the_metres_of_every_spot_and_the_reach_of_every_deed():
    r = subprocess.run([sys.executable, os.path.join(STAGE, "check.py"), "--names", "road"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and "room_mid: x " in r.stdout and ", z " in r.stdout and "within 1.0 m" in r.stdout.replace("within 1.1 m", "within 1.0 m") and "never the target of a deed" in r.stdout, r.stderr[-600:]
