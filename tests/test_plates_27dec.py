"""PLATES INSTEAD OF FULL CARDS (27 Dec 2026): no law demands a full card any more; a writer's insert row
becomes a small plate on the running scene shot (or the note itself, in a hand, seen near), and a film
with neither insert nor plate draws exactly as before. Made-up people and places only."""
import copy, json, pathlib, shutil, subprocess
import pytest
from whatifs import comicstage as CG, comicwrite as CW, stagerows as SR, stagewrite as SW, wholelook as WL

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
ROOMS = [{"place": "kitchen", "set": "kitchen"}]


def line(say, who="hero", place="kitchen"):
    return CW.read_line({"say": say, "who": who, "place": place, "face": "calm"})


def scene(line_no, lines, **kw):
    r = {"line": line_no, "word": 0, "kind": "scene", "place": "kitchen",
         "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
         "who": [{"person": "hero", "spot": "left", "to_spot": None, "action": "talk", "target": None,
                  "faces": "you", "face": "calm", "holds": None}],
         "things": [], "beats": [{"at": 0.5, "who": 0, "action": None, "face": "surprised", "faces": None}],
         "wants": "he wants to keep his spoons", "sound": ""}
    r.update(kw)
    return SW.norm(r, lines, ROOMS, {"hero"})


def insert(line_no, what, text, lines, word=0):
    return SW.norm({"line": line_no, "word": word, "kind": "insert", "place": "kitchen",
                    "camera": {"view": "front", "on": "all", "size": "thing", "move": "still"},
                    "who": [], "things": [], "insert": {"what": what, "text": text, "with": ""},
                    "beats": [], "wants": "", "sound": ""}, lines, ROOMS, {"hero"})


def plates_of(rows):
    out = []
    for r in rows:
        p = r.get("plate")
        if isinstance(p, dict):
            out.append(p)
        elif isinstance(p, list):
            out.extend(x for x in p if isinstance(x, dict))
    return out


def film_lines(n, last=None):
    ls = [line("the hero counts his spoons again and then he stops and waits") for _ in range(n)]
    if last:
        ls[-1] = line(last)
    return ls


# ------------------------------------------------------------------ nothing demands a card
def test_no_constant_and_no_law_demands_a_card_any_more():
    assert not hasattr(SR, "INSERT_EVERY_S")
    src = pathlib.Path(SW.__file__).read_text(encoding="utf-8")
    assert "INSERT_EVERY_S" not in src and "no insert for" not in src and "without a card" not in src
    assert not hasattr(SW, "inserts"), "the filler that made cards where 20 s passed is gone"
    s = SW.shots_system({"hero"})
    assert "every 20 seconds" not in s and "at least every" not in s
    assert "No full cards" in s and '"plate": {"what": "number|clock|dial", "text":' in s
    assert "in somebody's hand or where it hangs, seen near" in s


def test_a_paper_of_about_90_seconds_without_any_card_has_no_fault():
    lines = film_lines(21)
    assert 80 < CW.estimate(lines)["words"][-1]["t1"] < 100
    rows = [scene(i, lines) for i in range(len(lines))]
    wrong = [f for f in SW.count_faults(rows, lines) + SW.off_why(rows, lines, CW.estimate(lines)) + SW.faults(rows, lines, {"hero"}, ROOMS)
             if "insert" in f or "card" in f]
    assert wrong == [], wrong
    assert SW.hard_faults(rows, lines, {"hero"}, ROOMS) == []


def test_the_writer_may_give_a_plate_and_a_wrong_one_is_refused():
    lines = film_lines(3)
    good = scene(0, lines, plate={"what": "number", "text": "300 spoons"})
    assert good["plate"] == {"what": "number", "text": "300 spoons", "with": ""}
    assert SW.row_faults(good, lines, {"hero"}, ROOMS) == []
    for bad in ({"what": "moon", "text": "300"}, {"what": "number", "text": ""}, {"what": "number", "text": "1 HAND", "with": "moon"}, "300"):
        r = scene(0, lines)
        r["plate"] = bad
        assert any("plate" in f for f in SW.row_faults(r, lines, {"hero"}, ROOMS)), bad
    r = insert(0, "number", "300 spoons", lines)
    r["plate"] = {"what": "number", "text": "300 spoons", "with": ""}
    assert any("plate" in f for f in SW.row_faults(r, lines, {"hero"}, ROOMS))


# ------------------------------------------------------------------ insert rows become plates
FIVE = [("number", "300 spoons"), ("clock", "9:41"), ("dial", "87 %"), ("note", "ONE RULE"), ("phone", "I am outside")]


def five_rows():
    lines = film_lines(17)
    rows = []
    for i in range(17):
        rows.append(scene(i, lines))
        if i in (1, 4, 7, 10, 13):
            what, text = FIVE[(i - 1) // 3]
            rows.append(insert(i, what, text, lines, word=4))
    return lines, rows


def test_five_insert_rows_give_five_plates_no_full_card_same_length_no_shorter_shot():
    lines, rows = five_rows()
    was = CW.lengths(rows, lines)
    got = SW.plates(rows, lines)
    assert [r["kind"] for r in got] == ["scene"] * 17, "no full card stands in the table"
    got_plates = plates_of(got)
    assert [(p["what"], p["text"]) for p in got_plates] == FIVE
    assert abs(sum(CW.lengths(got, lines)) - sum(was)) < 1e-6, "the same length in seconds"
    before = {(r["line"], r["word"]): d for r, d in zip(rows, was) if r["kind"] == "scene"}
    for r, d in zip(got, CW.lengths(got, lines)):
        assert d >= before[(r["line"], r["word"])] - 1e-6, (r["line"], d)
    assert SW.hard_faults(got, lines, {"hero"}, ROOMS) == []
    assert SR.plates(rows) == got, "one conversion, in stagerows, used by the writer's mends"


def test_plates_stay_in_the_paper_with_a_window_of_1_2_to_3_5_seconds():
    lines, _rows = five_rows()
    words, ls = [], []
    for i in range(17):
        ls.append({"first": len(words), "last": len(words) + 3, "who": "hero"})
        words += [{"w": "word", "t0": k * 0.5, "t1": k * 0.5 + 0.5} for k in range(i * 4, i * 4 + 4)]
    clock = {"words": words, "lines": ls}
    _l, rows = five_rows()
    for r in rows:      # the rows of the old paper as they stand, inserts and all
        pass
    p = CG.paper(rows, clock, 0)
    assert p["frames"] == 17 * 2 * SR.FPS, "the same length"
    assert all(s["kind"] != "insert" for s in p["shots"])
    pls = [pl for s in p["shots"] for pl in (s.get("plate") or [])]
    assert [(x["what"], x["text"]) for x in pls] == FIVE
    for x in pls:
        assert SR.PLATE_MIN_S * SR.FPS - 1 <= x["to"] - x["from"] <= SR.PLATE_MAX_S * SR.FPS + 1, x
        assert x["from"] >= 0 and x["to"] <= p["frames"]
    assert [(s["from"], s["to"]) for s in p["shots"]][0][0] == 0 and p["shots"][-1]["to"] == p["frames"]
    assert all(b >= a for a, b in zip([s["to"] - s["from"] for s in p["shots"]], [2 * SR.FPS] * len(p["shots"]))), "no shot shorter than its 2 s"


def test_a_note_in_a_hand_carries_its_words_and_the_camera_is_on_it():
    lines = film_lines(3)
    held = scene(0, lines, who=[{"person": "hero", "spot": "left", "to_spot": None, "action": "hold", "target": "note",
                                 "faces": "you", "face": "calm", "holds": "note"}],
                 camera={"view": "front", "on": "hero", "size": "waist", "move": "still"})
    rows = [held, insert(0, "note", "ONE RULE", lines, word=4), scene(1, lines), scene(2, lines)]
    got = SW.plates(rows, lines)
    assert plates_of(got) == [] and all(r["kind"] == "scene" for r in got)
    first = got[0]
    assert first["camera"]["size"] == "thing" and first["camera"]["on"] == "note", first["camera"]
    assert first["who"][0]["holds"] == "note", "the hand stays in the picture: the camera is on the held note"
    assert [t for t in first["things"] if t["what"] == "note"][0]["text"] == "ONE RULE"
    assert SW.hard_faults(got, lines, {"hero"}, ROOMS) == []


def test_a_note_in_a_hand_is_seen_near_in_the_paper_too():
    def row(line_no, **more):
        return dict({"line": line_no, "word": 0, "kind": "scene", "place": "kitchen", "light": "day",
                     "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                     "who": [{"person": "hero", "spot": "left", "to_spot": None, "action": "hold", "target": "note",
                              "faces": "you", "face": "calm", "holds": "note"}],
                     "things": [], "insert": None, "beats": [], "wants": "x", "sound": ""}, **more)
    clock = {"words": [{"w": "w", "t0": k * 0.5, "t1": k * 0.5 + 0.5} for k in range(12)],
             "lines": [{"first": i * 4, "last": i * 4 + 3, "who": "hero"} for i in range(3)]}
    ins = dict(row(0, kind="insert", who=[], camera={"view": "front", "on": "all", "size": "thing", "move": "still"},
                   insert={"what": "note", "text": "ONE RULE", "with": ""}), line=1)
    p = CG.paper([row(0), ins, row(2)], clock, 0)
    assert all(s["kind"] != "insert" and not s.get("plate") for s in p["shots"])
    assert p["shots"][0]["camera"]["size"] == "thing" and p["shots"][0]["camera"]["on"] == "note"
    assert [t for t in p["shots"][0]["things"] if t["what"] == "note"][0]["text"] == "ONE RULE"
    assert p["frames"] == 150 and p["shots"][0]["to"] == 100, "the shot before goes on over the card's seconds"


# ------------------------------------------------------------------ a plate never over a face or the captions
def node(code):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=120, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1200:]
    return json.loads(r.stdout.strip().splitlines()[-1])


VIEWS = {"front": {"p": [0.2, 1.45, 5.6], "look": [0.2, 1.15, 0], "fov": 38},
         "left": {"p": [-2.7, 1.6, 4.3], "look": [1.3, 1.05, 0.6], "fov": 42},
         "right": {"p": [2.9, 1.6, 4.3], "look": [-1.2, 1.05, 0.6], "fov": 42}}


def plate_cases():
    code = (f"const SH = await import({json.dumps((S / 'shot.js').as_uri())}); const IN = await import({json.dumps((S / 'insert.js').as_uri())});"
            f" const V = {json.dumps(VIEWS)}; const out = [];"
            " const put = (W, H, cam, people) => { const asp = W / H;"
            "  const seen = { cam: { ...cam }, people, things: {}, say: [] };"
            "  const pick = SH.picks([seen], V, asp)[0]; const c = SH.camera(seen.cam, V, people, {}, asp, 0, null, pick);"
            "  const heads = Object.values(people).map(m => SH.headBox(c, m, asp)).filter(Boolean);"
            "  out.push({ W, H, box: IN.plateBox(W, H, { what: 'number', text: '300 spoons', with: 'plate' }, heads), heads }); };"
            " put(1920, 1080, { view: 'front', on: 'hero', size: 'face', move: 'still' }, { hero: { x: -0.1, z: 1.0 } });"
            " put(1920, 1080, { view: 'front', on: 'all', size: 'waist', move: 'still' }, { hero: { x: -0.1, z: 1.0 }, nina: { x: 2.4, z: 2.5 } });"
            " put(1920, 1080, { view: 'left', on: 'hero', size: 'whole', move: 'still' }, { hero: { x: -2.3, z: 2.4 } });"
            " put(1080, 1920, { view: 'front', on: 'hero', size: 'face', move: 'still' }, { hero: { x: -0.1, z: 1.0 } });"
            " put(1080, 1920, { view: 'front', on: 'all', size: 'waist', move: 'still' }, { hero: { x: -0.1, z: 1.0 }, nina: { x: 2.4, z: 2.5 } });"
            " console.log(JSON.stringify(out))")
    return node(code)


def test_a_plate_is_never_over_a_face_or_the_captions_wide_and_upright():
    for c in plate_cases():
        W, H, b = c["W"], c["H"], c["box"]
        share = b["w"] / W
        assert abs(share - (0.30 if H > W else 0.17)) < 0.02, (share, c)
        assert 0 <= b["x"] and b["x"] + b["w"] <= W and 0 <= b["y"] and b["y"] + b["h"] <= 0.8 * H, (b, W, H)      # clear of the captions' fifth
        assert b["side"] in ("left", "right")
        for x0, x1, y0, y1 in c["heads"]:      # headBox counts from below; the canvas from the top
            hx0, hx1, hy0, hy1 = x0 * W, x1 * W, (1 - y1) * H, (1 - y0) * H
            assert not (b["x"] < hx1 and hx0 < b["x"] + b["w"] and b["y"] < hy1 and hy0 < b["y"] + b["h"]), (b, (hx0, hy0, hx1, hy1), c)


CANVAS = """
let M = [1, 0, 0, 1, 0, 0], st = [], out = []; const mul = (a, b) => [a[0]*b[0]+a[2]*b[1], a[1]*b[0]+a[3]*b[1], a[0]*b[4]+a[2]*b[5]+a[4], a[1]*b[4]+a[3]*b[5]+a[5]];
const px = () => +String(o.font).match(/(\\d+)px/)[1], o = { font: '10px x', save() { st.push(M); }, restore() { M = st.pop(); }, setTransform(...a) { M = a; }, translate(x, y) { M = mul(M, [1, 0, 0, 1, x, y]); }, scale(x, y) { M = mul(M, [x, 0, 0, y, 0, 0]); }, rotate(r) { M = mul(M, [Math.cos(r), Math.sin(r), -Math.sin(r), Math.cos(r), 0, 0]); },
  measureText: s => ({ width: String(s).length * px() * 0.46 }), fillText(s, x, y) { const w = String(s).length * px() * 0.23, h = px() * 0.45; for (const [i, j] of [[-w, -h], [w, -h], [-w, h], [w, h]]) out.push([M[0]*(x+i)+M[2]*(y+j)+M[4], M[1]*(x+i)+M[3]*(y+j)+M[5]]); } };
const g = new Proxy(o, { get: (t, k) => k in t ? t[k] : () => {}, set: (t, k, v) => { t[k] = v; return true; } });
"""


def test_a_number_plate_is_read_at_320_pixels_wide_and_is_not_the_first_thing_seen():
    got = node(CANVAS + f"const I = await import({json.dumps((S / 'insert.js').as_uri())});"
                         " const r = I.drawPlate(g, 320, 180, { what: 'number', text: '300 spoons', with: 'plate' }, 0.5, 2, [], null);"
                         " console.log(JSON.stringify({ ...r, text: out }));")
    assert got["px"] >= 12, got                       # the figure's letters, at 320 wide
    assert abs(got["box"][2] / 320 - 0.17) < 0.02 and got["box"][3] / 180 < 0.8
    assert got["box"][2] * got["box"][3] < 0.1 * 320 * 180, "a small plate in a corner: the picture is seen first"


# ------------------------------------------------------------------ the last picture
def last_rows(last_say, **last_kw):
    lines = film_lines(3, last_say)
    rows = [scene(0, lines), scene(1, lines), scene(2, lines, **last_kw)]
    return lines, rows


def test_the_last_question_asks_about_something_nobody_sees():
    lines, rows = last_rows("Would you open the note?")
    assert any("the last question asks about something nobody sees" in f for f in SW.hard_faults(rows, lines, {"hero"}, ROOMS))
    assert any("the last question asks about something nobody sees" in f for f in SW.faults(rows, lines, {"hero"}, ROOMS))

    holds = scene(2, lines, who=[{"person": "hero", "spot": "left", "to_spot": None, "action": "hold", "target": "note",
                                  "faces": "you", "face": "calm", "holds": "note"}])
    ok = [rows[0], rows[1], holds]
    assert not any("last question" in f for f in SW.hard_faults(ok, lines, {"hero"}, ROOMS))

    points = scene(2, lines, who=[{"person": "hero", "spot": "left", "to_spot": None, "action": "point", "target": "spoon",
                                   "faces": "you", "face": "calm", "holds": None}],
                   things=[{"what": "spoon", "at": "counter", "state": "", "text": ""}])
    assert not any("last question" in f for f in SW.hard_faults([rows[0], rows[1], points], lines, {"hero"}, ROOMS))

    thing = scene(2, lines, camera={"view": "front", "on": "spoon", "size": "thing", "move": "still"},
                  who=[], things=[{"what": "spoon", "at": "counter", "state": "", "text": ""}], beats=[])
    assert not any("last question" in f for f in SW.hard_faults([rows[0], rows[1], thing], lines, {"hero"}, ROOMS))

    lines2, rows2 = last_rows("You will open the note.")
    assert not any("last question" in f for f in SW.hard_faults(rows2, lines2, {"hero"}, ROOMS)), "no question: no fault"


# ------------------------------------------------------------------ nothing changes without a plate
def test_no_insert_no_plate_the_paper_is_the_same():
    lines = film_lines(4)
    rows = [scene(i, lines) for i in range(4)]
    was = copy.deepcopy(rows)
    assert SW.plates(rows, lines) == rows and rows == was, "the conversion touches nothing and mutates nothing"
    clock = {"words": [{"w": "w", "t0": k * 0.5, "t1": k * 0.5 + 0.5} for k in range(16)],
             "lines": [{"first": i * 4, "last": i * 4 + 3, "who": "hero"} for i in range(4)]}
    with_none = copy.deepcopy(rows)
    for r in with_none:
        r["plate"] = None
    assert CG.paper(with_none, clock, 0) == CG.paper(rows, clock, 0)
    assert all("plate" not in s for s in CG.paper(rows, clock, 0)["shots"])


def test_the_whole_look_counts_plates_not_a_share_of_inserts():
    lines = film_lines(4)
    rows = [scene(i, lines) for i in range(4)]
    rows[2]["plate"] = {"what": "dial", "text": "87 %", "with": ""}
    m = WL.measure({"rows": rows, "lines": lines}, CW.estimate(lines))
    assert "INSERT" not in m and m["PLATE"]["rows"] == 1 and m["WORDS"]["rows"] == 1, m.get("PLATE")
