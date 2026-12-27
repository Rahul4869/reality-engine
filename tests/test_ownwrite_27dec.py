"""THE PROGRAM WRITES ITS OWN MOMENTS (27 Dec 2026): pick the great moments, brief a writer, guard and try its file in node, mend once, lay it or leave the plain row.
No network, no key: the writer's answers and the look are planted here."""
import json, pathlib, shutil
import pytest
from whatifs import ownscene as OW

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
ROOT = pathlib.Path(__file__).resolve().parents[1]

def clock_of(lines, step=0.35):
    words, cls = [], []
    for ln in lines:
        first = len(words); t0 = len(words) * step
        for w in ln["say"].split():
            words.append({"w": w, "t0": round(t0, 3), "t1": round(t0 + step, 3)}); t0 += step
        cls.append({"first": first, "last": len(words) - 1, "who": (ln.get("who") or "").lower()})
    return {"words": words, "lines": cls, "said": lines}

def person(name, spot, action="talk", **kw):
    d = {"person": name, "spot": spot, "to_spot": None, "action": action, "target": None, "faces": "you", "face": "calm", "holds": None}
    d.update(kw); return d

def row(line, place, who, things=None, kind="scene", word=0, camera=None, beats=None):
    return {"line": line, "word": word, "kind": kind, "place": place, "set": place, "light": "day",
            "camera": camera or {"view": "front", "on": who[0]["person"] if who else "all", "size": "waist", "move": "still"},
            "who": who, "things": things or [], "insert": ({"what": "note", "text": "TEN MINUTES"} if kind == "insert" else None),
            "beats": beats or [], "wants": "x", "sound": ""}

def line(say, who="", place="kitchen", **kw):
    d = {"say": say, "who": who, "place": place, "seen": "", "shown": "", "joke": 0}
    d.update(kw); return d

def pick_film():
    lines = [
        line("He sits and waits for something to happen quietly today.", "hero", "kitchen"),
        line("He turns the brass key over and over in his palm.", "hero", "kitchen"),
        line("Ten minutes passed and nobody said a single word today.", "", "kitchen"),
        line("He slips on the stairs and lands soft.", "hero", "office", joke=2),
        line("The tall clock leaps one hour now.", "", "office", strike=True),
        line("The office hums and the afternoon drags on slowly here.", "hero", "office"),
        line("He runs along the street toward the pawn shop door now today.", "hero", "street"),
        line("The street is empty and the afternoon light fades slowly.", "hero", "street"),
        line("He runs on with the bundle in his fist today.", "hero", "street"),
        line("The bus door shuts on his coat tail.", "", "street"),
        line("The pavement shines and the shop windows glow in dusk.", "hero", "street"),
        line("His coat flies up and the pigeons scatter laughing loudly.", "hero", "street", joke=3),
    ]
    rows = [
        row(0, "kitchen", [person("hero", "left", "sit")]),
        row(1, "kitchen", [person("hero", "left", "hold", holds="cup", target="cup")], things=[{"what": "cup", "at": "counter", "state": "", "text": ""}]),
        row(2, "kitchen", [], kind="insert"),
        row(3, "office", [person("hero", "desks", "talk")]),
        row(4, "office", [person("hero", "desks", "talk", faces="grubb"), person("grubb", "aisle", "listen", faces="hero")]),
        row(5, "office", [person("hero", "desks", "talk")]),
        row(6, "street", [person("hero", "c", "run", to_spot="f")], word=0),
        row(6, "street", [person("hero", "f", "run", to_spot="f")], word=5),
        row(7, "street", [person("hero", "c", "idle")]),
        row(8, "street", [person("hero", "c", "run", to_spot="e", holds="keys", target="keys")], things=[{"what": "keys", "at": "bin", "state": "", "text": ""}]),
        row(9, "street", [person("hero", "e", "idle"), person("driver", "f", "sit", faces="hero")], things=[{"what": "bus", "at": "a", "state": "", "text": ""}]),
        row(10, "street", [person("hero", "c", "idle")]),
        row(11, "street", [person("hero", "c", "talk")]),
    ]
    spine = {"moments": [{"line": 6, "word": 2, "at": 0.0, "face_from": 0, "face_to": 1.0}]}
    return rows, lines, clock_of(lines), spine

def adapted_boat():
    js = (S / "own_boat.js").read_text(encoding="utf-8")
    js = js.replace("import { sailboat } from './things_film1.js';",
                    "import { ALL as THINGS_ALL } from './things.js'; const sailboat = THINGS_ALL.sailboat;")
    assert "things_film1" not in js
    return js

GOOD_SIMPLE = """import { seg } from './motion.js';
import { unseen } from './daykit.js';
export const make = () => ({});
export function scene(c) {
  const k = c.t - c.rowAt, B = c.base.hero, bx = (B.y || 0);
  const P = c.carry(B, { x: B.x, z: B.z, yaw: B.yaw });
  const up = seg(k, 0.1, 0.5, 'back');
  P.hR = [{ w: 1, p: [B.x + 0.3, bx + 1.05 + 0.3 * up, B.z + 0.35], dir: [0, 0.3, 0.9], nor: [0, -1, 0] }];
  P.gR = { curl: [0.8, 1, 1, 1, 1], spread: 0.03 };
  P.gaze = false; P.still = 1; P.face = 'surprised';
  const people = { hero: P }; unseen(c, people);
  return { people, things: {}, camera: { p: [B.x + 0.2, 1.5, B.z + 3.2], look: [B.x, 1.3, B.z], fov: 35 } };
}
"""

def office_paper():
    rows = [row(0, "office", [person("hero", "desks", "talk")])]
    return rows, {"fps": 25, "place": "office", "shots": [dict(rows[0], row=0, **{"from": 0, "to": 75})], "said": []}

class Purse:
    def __init__(self, ok=True):
        self.ok, self.calls = ok, []
    def can(self, usd):
        self.calls.append(usd); return self.ok

# ------------------------------------------------------------------ 1. pick
def test_pick_puts_hits_first_then_the_unseen_thing_then_the_gag_and_never_neighbours():
    rows, lines, clock, spine = pick_film()
    got = OW.pick(rows, lines, clock, spine)
    assert [m["rows"] for m in got] == [[1], [4], [6, 7], [10], [12]], got
    assert [m["name"] for m in got] == ["w1", "w2", "w3", "w4", "w5"]
    assert all(set(m) >= {"name", "rows", "say", "must", "sec"} for m in got)
    assert all(1.5 <= m["sec"] <= 6.0 for m in got)
    assert all(m["must"].count(".") == 1 and m["must"].endswith(".") and len(m["must"]) > 12 for m in got)
    used_lines = [lines[rows[i]["line"]] for m in got for i in m["rows"]]
    assert all(r["kind"] != "insert" for m in got for r in [rows[i] for i in m["rows"]])
    flat = [i for m in got for i in m["rows"]]
    assert flat == sorted(flat), flat
    assert all(b - a > 1 for a, b in zip([m["rows"][-1] for m in got], [m["rows"][0] for m in got][1:])), flat   # never two neighbouring moments
    assert len({rows[i]["line"] for i in flat}) == len(flat) - 1 or rows[6]["line"] == rows[7]["line"]  # one line, once (its two rows are one moment)

def test_pick_skips_a_quiet_line_and_the_card_even_with_room_left():
    rows, lines, clock, spine = pick_film()
    got = OW.pick(rows, lines, clock, spine, most=6)
    picked = {i for m in got for i in m["rows"]}
    assert 0 not in picked and 2 not in picked and 5 not in picked and 8 not in picked and 9 not in picked and 11 not in picked
    assert len(got) == 5

def test_pick_on_own_film_finds_the_clock_jump_the_grab_and_the_bus_door():
    d = json.loads((ROOT / "gt" / "own_film.json").read_text(encoding="utf-8"))
    assert len(d["rows"]) == 12 and {r["place"] for r in d["rows"]} == {"office", "street", "kitchen"}
    assert 35 < d["clock"]["words"][-1]["t1"] < 45, d["clock"]["words"][-1]
    got = OW.pick(d["rows"], d["lines"], d["clock"], d.get("paper") or {})
    picked = {i for m in got for i in m["rows"]}
    assert 5 in picked and 7 in picked and 9 in picked, got

# ------------------------------------------------------------------ 2. brief and rules
def test_brief_system_is_the_same_for_every_moment_and_the_rules_fit():
    d = json.loads((ROOT / "gt" / "own_film.json").read_text(encoding="utf-8"))
    rows, lines, clock = d["rows"], d["lines"], d["clock"]
    got = OW.pick(rows, lines, clock, d["paper"])
    assert len(got) >= 2
    s1, u1 = OW.brief(got[0], rows, lines, clock, "street")
    s2, _u2 = OW.brief(got[1], rows, lines, clock, "street")
    assert s1 == s2
    rules = (S / "own_rules.txt").read_text(encoding="utf-8")
    assert 0 < len(rules) <= 9000, len(rules)
    assert s1.startswith(rules)
    for name in ("own_example.js", "own_chair.js", "own_boat.js", "own_fish.js"):
        assert (S / name).read_text(encoding="utf-8") in s1, name
    order = [s1.index(x) for x in ("own_example", "own_chair", "own_boat", "own_fish")] if "own_example" in s1 else None
    assert order is None or order == sorted(order)

def test_brief_user_says_the_words_the_must_the_people_the_room_and_the_plain_deed():
    d = json.loads((ROOT / "gt" / "own_film.json").read_text(encoding="utf-8"))
    rows, lines, clock = d["rows"], d["lines"], d["clock"]
    m = [x for x in OW.pick(rows, lines, clock, d["paper"]) if 5 in x["rows"]][0]
    _s, u = OW.brief(m, rows, lines, clock, "street")
    assert m["must"] in u and "wristphone_case" in u       # the thing by the stage's name
    assert "hero" in u and "run" in u                      # who, and the row's plain deed as fallback
    assert "c" in u and "0.9" in u                         # his start spot in metres (street spot c)
    assert "bin" in u and "bus" in u                       # surfaces and stage things in reach
    assert "fov" in u or "camera" in u
    assert "0.00" in u                                     # words counted from the moment's start
    assert "seconds" in u.lower()

def test_own_rules_list_the_scene_pose_the_camera_and_the_ten_faults():
    rules = (S / "own_rules.txt").read_text(encoding="utf-8")
    for word in ("c.t", "c.base", "c.rowAt", "c.says", "c.carry", "unseen", "fov", "24", "50"):
        assert word in rules, word
    for word in ("yaw", "lean", "dy", "hp", "hy", "sit", "hL", "hR", "gR", "fL", "curl", "still", "blink", "gaze", "eyes"):
        assert word in rules, word
    faults = [l for l in rules.splitlines() if l.strip().startswith(tuple(f"{i}." for i in range(1, 11)))]
    assert len(faults) >= 10, faults[:3]

# ------------------------------------------------------------------ 3. guard and clean
def test_guard_passes_the_good_file_and_the_allowed_imports():
    assert OW.guard(adapted_boat()) == ""
    for imp in ("./motion.js", "./daykit.js", "./rope.js", "./things.js", "./things_big.js", "./animals.js", "./people_crowd.js", "./own_leaf.js", "./own_pad.js"):
        js = f"import {{}} from '{imp}';\nexport const make = () => ({{}});\nexport function scene(c) {{ return {{ people: {{}} }}; }}\n"
        if imp in ("./shapes.js",):
            js = js.replace("import {} from", "import { V } from")
        assert OW.guard(js) == "", (imp, OW.guard(js))

def test_guard_rejects_fetch_the_dynamic_import_and_every_banned_word():
    bads = [
        "fetch('x')", "import('x')", "eval('1')", "new Function('1')", "window.alert(1)", "document.title",
        "globalThis.x = 1", "self.here()", "navigator.userAgent", "localStorage.x", "process.pid",
        "require('fs')", "setTimeout(tick, 1)", "Date.now()", "performance.now()", "Math.random()",
        "while (true) { tick(); }", "XMLHttpRequest()", "WebSocket('x')",
    ]
    for evil in bads:
        js = GOOD_SIMPLE + f"\n// {evil}\n"
        assert OW.guard(js) != "", evil
    assert OW.guard(GOOD_SIMPLE.replace("motion.js", "ink.js")) != ""          # an import outside the list
    assert OW.guard(GOOD_SIMPLE.replace("motion.js", "kit.js")) != ""          # kit.js is not a file that exists
    assert OW.guard(GOOD_SIMPLE + "export const extra = 1;\n") != ""           # exports exactly make and scene
    assert OW.guard(GOOD_SIMPLE.replace("export function scene", "function scene")) != ""
    assert OW.guard("x" * 9001) != ""

def test_guard_rejects_an_address_and_a_key_shape():
    assert OW.guard(GOOD_SIMPLE + "\nconst u = 'https://example.invalid/x';\n") != ""
    assert OW.guard(GOOD_SIMPLE + "\nconst u = 'sk-abcdefghijklmnopqrstuvwxyz0123456789';\n") != ""
    assert OW.guard(GOOD_SIMPLE + "\nconst u = 'someone@example.invalid';\n") != ""

def test_clean_takes_the_code_out_of_fences_and_words():
    fenced = "Here is the file you asked for:\n```js\n" + GOOD_SIMPLE + "```\nHope this helps!\n"
    assert OW.clean(fenced).strip() == GOOD_SIMPLE.strip()
    plain = "Sure, here it is.\n" + GOOD_SIMPLE + "\nThat is all.\n"
    assert OW.guard(OW.clean(plain)) == ""
    assert OW.clean("no code here").strip() == "no code here"

# ------------------------------------------------------------------ 4. try_out in node
def test_try_out_passes_the_good_boat():
    if not shutil.which("node"): pytest.skip("node is not installed")
    rows = [row(0, "park", [person("hero", "c", "idle")])]
    rows[0]["set"] = "park"
    paper = {"fps": 25, "place": "park", "shots": [dict(rows[0], row=0, **{"from": 0, "to": 75})], "said": []}
    m = {"name": "w1", "rows": [0], "say": "He stands at the bow.", "must": "The viewer sees the hero lift his arm at the bow.", "sec": 3.0, "hit": 0.2, "subject": "hero"}
    faults = OW.try_out(adapted_boat(), m, paper)
    assert faults == [], faults

def test_try_out_names_a_hand_too_far_from_the_shoulder():
    if not shutil.which("node"): pytest.skip("node is not installed")
    rows, paper = office_paper()
    far = GOOD_SIMPLE.replace("B.x + 0.3, bx + 1.05 + 0.3 * up, B.z + 0.35", "B.x + 1.4, bx + 1.2, B.z")
    m = {"name": "w1", "rows": [0], "say": "He reaches out.", "must": "The hero reaches out.", "sec": 3.0, "hit": 0.0, "subject": "hero"}
    faults = OW.try_out(far, m, paper)
    assert any("shoulder" in f and "0.72" in f for f in faults), faults

def test_try_out_names_a_scene_that_is_not_pure():
    if not shutil.which("node"): pytest.skip("node is not installed")
    _rows, paper = office_paper()
    impure = GOOD_SIMPLE.replace("export function scene(c) {", "let n = 0;\nexport function scene(c) { n++;")
    impure = impure.replace("x: B.x, z: B.z", "x: B.x + 0.01 * n, z: B.z")
    m = {"name": "w1", "rows": [0], "say": "He reaches out.", "must": "The hero reaches out.", "sec": 3.0, "hit": 0.0, "subject": "hero"}
    faults = OW.try_out(impure, m, paper)
    assert any("same second" in f or "pure" in f for f in faults), faults

def test_try_out_names_a_scene_that_throws_at_second_two():
    if not shutil.which("node"): pytest.skip("node is not installed")
    _rows, paper = office_paper()
    bad = GOOD_SIMPLE.replace("export function scene(c) {", "export function scene(c) { if (c.t > 2) throw new Error('no strap');")
    m = {"name": "w1", "rows": [0], "say": "He reaches out.", "must": "The hero reaches out.", "sec": 3.0, "hit": 0.0, "subject": "hero"}
    faults = OW.try_out(bad, m, paper)
    assert any("fails" in f or "throw" in f for f in faults), faults
    assert all(f.count(".") >= 1 for f in faults)

# ------------------------------------------------------------------ 5. write, lay, clear
def park_film():
    lines = [line("He stands at the bow and lifts his arm ahead.", "hero", "park", strike=True, seen="He stands at the bow and lifts his arm ahead.")]
    rows = [row(0, "park", [person("hero", "c", "idle")])]
    rows[0]["set"] = "park"
    return rows, lines, clock_of(lines), {"moments": [{"line": 0, "word": 0, "at": 0}]}

def test_write_lays_a_good_file_and_marks_its_rows():
    rows, lines, clock, spine = park_film()
    asks, looks = [], []
    def ask(system, user):
        asks.append((system, user)); return adapted_boat()
    def look(pictures, question):
        looks.append((list(pictures), question)); return "He lifts his arm at the bow of the boat. YES."
    purse = Purse()
    got = OW.write(spine, rows, lines, clock, ask, look, purse, draw=lambda name: ["a.jpg", "b.jpg", "c.jpg"])
    assert list(got["files"]) == ["w1"], got
    assert got["rows"][0].get("own") == "w1" and "own" not in rows[0]
    assert got["usd"] > 0 and len(asks) == 1 and len(looks) == 1 and purse.calls
    assert "does a viewer see that" in looks[0][1]

def test_write_mends_a_faulty_file_once_with_the_fault_named():
    rows, lines, clock, spine = park_film()
    # the park moment's good file is the boat; the faulty one reaches in empty air
    far = adapted_boat().replace("p: [x + 1.86, y + 1.42, 0.34]", "p: [x + 3.2, y + 1.42, 0.34]")
    answers = [far, adapted_boat()]
    seen_users = []
    def ask(system, user):
        seen_users.append(user); return answers.pop(0)
    got = OW.write(spine, rows, lines, clock, ask, lambda p, q: "YES.", Purse())
    assert list(got["files"]) == ["w1"], got
    assert len(seen_users) == 2 and "shoulder" in seen_users[1]

def test_write_a_no_from_the_look_mends_once_when_no_mend_was_used():
    rows, lines, clock, spine = park_film()
    answers = [adapted_boat(), adapted_boat()]
    users = []
    def ask(system, user):
        users.append(user); return answers.pop(0)
    def look(pictures, question):
        return "A boat on a lake and a man standing still. NO."
    got = OW.write(spine, rows, lines, clock, ask, look, Purse(), draw=lambda name: ["a.jpg", "b.jpg", "c.jpg"])
    assert list(got["files"]) == ["w1"] and len(users) == 2, (got, len(users))
    assert "boat on a lake" in users[1]

def test_write_with_no_money_keeps_every_row_plain_and_never_asks():
    rows, lines, clock, spine = park_film()
    calls = []
    def ask(system, user):
        calls.append(1); return adapted_boat()
    got = OW.write(spine, rows, lines, clock, ask, lambda p, q: "YES.", Purse(ok=False))
    assert got["files"] == {} and calls == [] and all("own" not in r for r in got["rows"])
    assert any("money" in n.lower() or "plain" in n.lower() for n in got["notes"])

def test_write_never_raises_whatever_the_outside_does():
    rows, lines, clock, spine = park_film()
    def boom(system, user): raise RuntimeError("no seller")
    got = OW.write(spine, rows, lines, clock, boom, boom, Purse())
    assert got["files"] == {} and all("own" not in r for r in got["rows"]) and got["notes"]
    got2 = OW.write(spine, rows, lines, clock, lambda s, u: "not javascript at all", lambda p, q: (_ for _ in ()).throw(RuntimeError("blind")), Purse(), draw=lambda name: (_ for _ in ()).throw(RuntimeError("dark")))
    assert isinstance(got2["files"], dict)

def test_lay_and_clear_only_the_w_files(tmp_path):
    OW.lay({"w1": "one", "w2": "two", "chair": "keep"}, str(tmp_path))
    assert (tmp_path / "own_w1.js").read_text(encoding="utf-8").strip() == "one"
    assert (tmp_path / "own_chair.js").exists()
    OW.clear(str(tmp_path))
    assert not (tmp_path / "own_w1.js").exists() and not (tmp_path / "own_w2.js").exists()
    assert (tmp_path / "own_chair.js").exists()

# ------------------------------------------------------------------ 6. the workshop tool
def test_own_try_briefs_write_a_system_and_a_user_for_each_moment(tmp_path):
    out = tmp_path / "briefs"
    r = __import__("subprocess").run(["python3", str(ROOT / "gt" / "own_try.py"), "briefs", str(ROOT / "gt" / "own_film.json"), str(out)], capture_output=True, text=True, timeout=300, cwd=str(ROOT))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1500:]
    assert "w1.txt" in {p.name for p in out.iterdir()}
    assert (out / "system.txt").read_text(encoding="utf-8").startswith((S / "own_rules.txt").read_text(encoding="utf-8")[:80])
