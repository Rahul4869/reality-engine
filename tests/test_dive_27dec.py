"""THE DIVE (K13, 27 Dec 2026): a row may be entered by "camera": {"join": "dive", "into": a thing or person of the row before}. The last 9 frames of
the row before fly straight at it until it is at least 1.3 times as large as the picture; the first 9 frames of the new row start as near to its own
subject and pull back. Speed greatest at the cut and the same either side; the look never swings over 12 degrees; the two frames either side of the cut
are blurred from the middle and mixed half and half. The law makes a plain cut of a dive that breaks it, never a fault. Node runs the stage's sums,
a headless browser draws the frames; rows without a dive are drawn byte for byte as the base commit's drawer draws them."""
import json, math, os, pathlib, shutil, subprocess
import numpy as np
import pytest
from PIL import Image
from whatifs import comicshots as CS, comicstage as CG, comicwrite as CW, stagerows as SR, stagewrite as SW

ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / "whatifs" / "stage"
BASE = "31cc85b07fbc78798da6666d02ae0cd2a711e544"
BROWSERS = ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
SIZE = (1280, 720)

# ------------------------------------------------------------------ the sums (shot.js)
def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    code = f"const SH=await import({json.dumps((S / 'shot.js').as_uri())}); const D={json.dumps(data)}; const out=await (async()=>{{ {body} }})(); console.log(JSON.stringify(out))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=120, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1800:]
    return json.loads(r.stdout.strip().splitlines()[-1])

OWN = {"p": [0.35, 1.6, 6.0], "look": [0.2, 1.25, 0.4], "fov": 40}
TARGETS = {"photo on a wall": {"c": [0.73, 2.0, 0.165], "a": [0.205, 0, 0], "b": [0, 0.145, 0]},
           "a door, far to the side": {"c": [3.2, 1.0, 0.0], "a": [0.43, 0, 0], "b": [0, 1.02, 0]},
           "a phone, turned": {"c": [-0.6, 1.2, 3.0], "a": [0.026, 0, 0.026], "b": [0, 0.076, 0]}}
FLIGHT = r"""
  const out = [], own = D.own, sw = SH.diveSwing(own, D.t);
  for (let off = -10; off <= 9; off++) out.push({off, share: SH.diveShare(off), cam: SH.diveCamera(own, D.t, sw, SH.diveShare(off), D.asp)});
  return {frames: SH.DIVE_FRAMES, out};"""

def unit(v): n = math.hypot(*v); return [x / n for x in v]
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def sub(a, b): return [x - y for x, y in zip(a, b)]

def on_screen(cam, t, asp):
    """(width, height) of the thing in pictures: 1 = as wide or as high as the picture."""
    f = unit(sub(cam["look"], cam["p"])); w = math.hypot(f[0], f[2]); r = [-f[2] / w, 0, f[0] / w]; u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    tan = math.tan(math.radians(cam["fov"] / 2)); X, Y = [], []
    for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        q = sub([c + i * a + j * b for c, a, b in zip(t["c"], t["a"], t["b"])], cam["p"]); z = dot(q, f); assert z > 0
        X.append(dot(q, r) / z / tan / asp); Y.append(dot(q, u) / z / tan)
    return (max(X) - min(X)) / 2, (max(Y) - min(Y)) / 2

@pytest.mark.parametrize("asp", [16 / 9, 9 / 16])
@pytest.mark.parametrize("name", sorted(TARGETS))
def test_the_thing_is_13_times_the_picture_at_the_cut_and_the_look_swings_12_degrees_at_most(name, asp):
    t = TARGETS[name]; g = js(FLIGHT, own=OWN, t=t, asp=asp); assert g["frames"] == 9
    by = {x["off"]: x for x in g["out"]}
    for off in (-1, 0):      # the last frame of the row before; the first of the new one
        w, h = on_screen(by[off]["cam"], t, asp); assert w >= 1.3 - 1e-6 and h >= 1.3 - 1e-6, (off, w, h)
    for off in (-10, 9): assert by[off]["cam"] == OWN, off      # outside the 18 frames: the row's own camera
    f0 = unit(sub(OWN["look"], OWN["p"]))
    for x in g["out"]: assert math.degrees(math.acos(min(1.0, dot(f0, unit(sub(x["cam"]["look"], x["cam"]["p"])))))) <= 12 + 1e-6, x
    sizes = [on_screen(by[off]["cam"], t, asp)[1] for off in range(-9, 0)]
    assert all(a < b for a, b in zip(sizes, sizes[1:])), sizes                                        # nearer in every frame

def test_the_speed_is_greatest_at_the_cut_and_the_same_on_both_sides():
    s = js("return [...Array(20).keys()].map(k => SH.diveShare(k - 10));")
    before = [b - a for a, b in zip(s[0:10], s[1:10])]      # off -10..-1
    after = [a - b for a, b in zip(s[10:20], s[11:20])]     # off 0..9
    assert s[9] == s[10] == 1 and s[0] == 0 and s[19] == 0
    assert all(abs(x - y) < 1e-12 for x, y in zip(before, after[::-1])), (before, after)
    assert all(a < b for a, b in zip(before, before[1:])) and all(a > b for a, b in zip(after, after[1:])), (before, after)

def test_a_thing_seen_edge_on_is_no_target():
    t = {"c": [0.2, 1.25, 3.0], "a": [0, 0.076, 0], "b": [0.001, -0.0015, 0.037]}      # a phone, its thin side to the camera
    assert js("return SH.diveCamera(D.own, D.t, SH.diveSwing(D.own, D.t), 1, 16 / 9);", own=OWN, t=t) is None

# ------------------------------------------------------------------ the law
def lines_of(n, place=lambda i: "livingroom", who=lambda i: "hero" if i % 3 else "", say="the hero counts his spoons again and then he stops and waits"):
    return [CW.read_line({"say": say, "who": who(i), "place": place(i), "face": "calm"}) for i in range(n)]

def row(i, line, lines, on="hero", size="waist", spot="talk_l", view="front", things=(), join=None, into=None, holds=None, kind="scene"):
    cam = {"view": view, "on": on, "size": size, "move": "still", **({"join": join} if join else {}), **({"into": into} if into else {})}
    r = {"line": line, "word": 0, "kind": kind, "place": lines[line]["place"], "light": "day", "camera": cam,
         "who": [] if kind == "insert" else [{"person": "hero", "spot": spot, "to_spot": None, "action": "idle", "target": None, "faces": None, "face": "calm", "holds": holds}],
         "things": [{"what": w, "at": at, "state": "", "text": ""} for w, at in things], "insert": {"what": "note", "text": "ONE RULE"} if kind == "insert" else None, "beats": [], "wants": "x", "sound": ""}
    return SW.norm(r, lines, [{"place": p, "set": p} for p in {x["place"] for x in lines}], {"hero"})

def table(n, joins, **kw):
    lines = lines_of(n); rows = [row(i, i, lines, things=[("note", "wall")], join=joins.get(i, (None, None))[0], into=joins.get(i, (None, None))[1], **kw) for i in range(n)]
    return rows, lines

def law(rows, lines):
    got = SW.hard_faults(rows, lines, {"hero"}, [{"place": "livingroom", "set": "livingroom"}])
    assert not [f for f in got if "dive" in f or "into" in f], got          # a broken dive is never a fault
    return {i: r["camera"].get("join") for i, r in enumerate(rows) if r["camera"].get("join")}, got

def test_the_words():
    assert "dive" in SR.WORDS["join"]
    s = SW.shots_system({"hero"})
    assert s.count("dive only when a thing truly leads there: a photo to its day, a phone to the other end, a note to who wrote it; name it in into.") == 1
    assert "into" not in row(0, 0, lines_of(1))["camera"]

def test_at_most_three_dives_and_never_within_20_s_of_another_join():
    d = ("dive", "note")
    rows, lines = table(60, {5: d, 15: d, 25: d, 35: d})
    assert law(rows, lines)[0] == {5: "dive", 15: "dive", 25: "dive"}
    assert "into" not in rows[35]["camera"] and rows[25]["camera"]["into"] == "note"
    rows, lines = table(30, {10: d, 13: d})                                 # 13 s apart
    assert law(rows, lines)[0] == {10: "dive"}
    rows, lines = table(30, {10: ("whip", None), 13: d})
    assert law(rows, lines)[0] == {10: "whip"}
    rows, lines = table(30, {10: d, 13: ("whip", None)})                    # the dive gives way to the whip on either side of it
    assert law(rows, lines)[0] == {13: "whip"}
    rows, lines = table(60, {10: ("whip", None), 20: d, 30: ("whip", None), 45: d})
    kept, got = law(rows, lines)
    assert kept == {10: "whip", 20: "dive", 30: "whip", 45: "dive"} and not [f for f in got if "whip" in f], got      # a dive is no whip

def test_the_thing_is_seen_in_the_row_before():
    d = lambda into: table(30, {10: ("dive", into)})
    for into, stays in (("note", True), ("sticky note", True), ("door", True), ("photo", True), ("suitcase", False), ("", False)):
        rows, lines = d(into); assert bool(law(rows, lines)[0]) is stays, into
    rows, lines = d("phone"); rows[9]["who"][0]["holds"] = "phone"
    assert law(rows, lines)[0] == {10: "dive"}
    rows, lines = table(30, {0: ("dive", "note")}); assert law(rows, lines)[0] == {}
    lines = lines_of(30)
    for k in (9, 10):      # no flight out of a flat card or into one
        rows = [row(i, i, lines, things=[("note", "wall")], join="dive" if i == 10 else None, into="note" if i == 10 else None, kind="insert" if i == k else "scene") for i in range(30)]
        assert law(rows, lines)[0] == {}, k

@pytest.mark.parametrize("into", ["hero", "eye"])
def test_never_into_the_face_of_one_who_is_speaking(into):
    rows, lines = table(30, {11: ("dive", into)}); assert lines[10]["who"] == "hero"
    assert law(rows, lines)[0] == {}
    rows, lines = table(30, {10: ("dive", into)}); assert lines[9]["who"] == ""
    assert law(rows, lines)[0] == {10: "dive"}

# ------------------------------------------------------------------ the paper: one scene file or two
def example(dive, places=("livingroom", "street"), into="photo"):
    lines = lines_of(2, place=lambda i: places[i], who=lambda i: "", say="and then it happens to him")
    a = row(0, 0, lines, on="all", size="room", spot="talk_r" if places[0] == "livingroom" else SR.spots_of(places[0])[0])
    b = row(1, 1, lines, spot="talk_r" if places[1] == "livingroom" else SR.spots_of(places[1])[0], view="left" if places[0] == places[1] else "front",
            join="dive" if dive else None, into=into if dive else None)
    return [a, b], CW.estimate(lines)

def test_two_scene_files_carry_each_others_side_and_a_row_without_a_dive_is_written_as_before():
    rows, clock = example(True); a, b = CG.paper(rows, clock, 0), CG.paper(rows, clock, 1)
    out, in_ = a["shots"][-1]["dive_out"], b["shots"][0]["dive_in"]
    assert out["into"] == "photo" and out["paper"]["place"] == "street" and in_["paper"]["place"] == "livingroom" and in_["paper"]["frames"] == a["frames"]
    assert "whip_out" not in a["shots"][-1] and "paper" not in in_["paper"]["shots"][-1]["dive_out"]
    rows, clock = example(False); a0, b0 = CG.paper(rows, clock, 0), CG.paper(rows, clock, 1)
    assert not [k for p in (a0, b0) for s in p["shots"] for k in s if k.startswith("dive")]
    assert a0["frames"] == a["frames"] and a0["said"] == a["said"] and b0["t0"] == b["t0"]          # words, lips and sound keep their clock
    rows, clock = example(True, ("livingroom", "livingroom")); p = CG.paper(rows, clock, 0)
    assert p["shots"][1]["camera"]["join"] == "dive" and not [k for s in p["shots"] for k in s if k.startswith("dive")]
    rows, clock = example(True, into="suitcase")
    assert CG.paper(rows, clock, 1)["shots"][0]["camera"].get("join") is None                        # the law holds at the drawing too

# ------------------------------------------------------------------ the frames
def need_browser():
    exe = os.environ.get("CHROME") or next((p for p in BROWSERS if os.path.exists(p)), None)
    if not exe or not shutil.which("node") or not (S / "node_modules" / "three").is_dir(): pytest.skip("no browser, node or three.js here")

def drawn(tmp, name, paper, at, size=SIZE):
    """{frame: the bytes of its JPEG} and the notes."""
    d = tmp / name; d.mkdir(); (d / "paper.json").write_text(json.dumps(paper))
    CG.run_draw(str(d / "paper.json"), str(d / "f"), 0, paper["frames"], procs=1, gl="swift", size=size, more=(f"at={','.join(map(str, at))}",))
    return {n: (d / "f" / f"f{n:05d}.jpg").read_bytes() for n in at}, json.loads((d / "f" / "notes.json").read_text())

def pix(b):
    import io
    return np.asarray(Image.open(io.BytesIO(b)).convert("RGB"), np.int16)

def apart(a, b): return float(np.abs(pix(a) - pix(b)).mean())

def both(tmp, name, rows, clock, size=SIZE):
    """The 20 frames round the cut of the two rows, however many scene files they are: {off: bytes}."""
    cut = CS.spans(rows, clock, 25)[1][0]; papers = [CG.paper(rows, clock, k) for k in range(len(CG.scenes(rows)))]; got, notes = {}, {}
    if len(papers) == 1:
        f, notes = drawn(tmp, name, papers[0], range(cut - 10, cut + 10), size); got = {n - cut: b for n, b in f.items()}
    else:
        for k, (p, at, base) in enumerate(((papers[0], range(cut - 10, cut), cut), (papers[1], range(0, 10), 0))):
            f, n = drawn(tmp, f"{name}{k}", p, at, size); got.update({x - base: b for x, b in f.items()}); notes["lacks"] = {**notes.get("lacks", {}), **n.get("lacks", {})}
    return got, notes

def test_across_two_files_the_18_frames_move_and_the_cut_looks_alike(tmp_path):
    need_browser(); (d, notes), (p, _) = both(tmp_path, "dive", *example(True)), both(tmp_path, "plain", *example(False))
    assert not [k for k in notes.get("lacks", {}) if k.startswith("dive")], notes
    for off in (-10, 9): assert d[off] == p[off], off                              # only 9 frames either side
    for off in range(-8, 9): assert d[off] != p[off], off
    assert apart(p[-1], p[0]) > 30, "the two places look different"
    assert apart(d[-1], d[0]) < apart(p[-1], p[0]) / 3, apart(d[-1], d[0])                        # half of each: alike over the cut
    assert apart(d[-2], d[1]) < apart(p[-2], p[1]) * 0.8, apart(d[-2], d[1])                      # each still moving, both in both
    white = lambda b: float((pix(b).min(axis=2) > 245).mean())
    for off in (-2, -1, 0, 1): assert white(d[off]) <= max(white(x) for x in (d[-3], d[2])) + 0.01, (off, white(d[off]))          # no white flash

def test_one_file_and_upright(tmp_path):
    need_browser()
    d, notes = both(tmp_path, "one", *example(True, ("livingroom", "livingroom")))
    assert not [k for k in notes.get("lacks", {}) if k.startswith("dive")], notes
    assert apart(d[-1], d[0]) < 6 and apart(d[-4], d[3]) > 2 * apart(d[-1], d[0])
    u, notes = both(tmp_path, "tall", *example(True), size=(720, 1280))
    assert pix(u[-1]).shape == (1280, 720, 3) and apart(u[-1], u[0]) < 12, (notes, apart(u[-1], u[0]))

def test_where_the_drawer_cannot_fly_it_cuts_plainly_and_says_so(tmp_path):
    need_browser()
    d, notes = both(tmp_path, "sofa", *example(True, into="sofa")); p, _ = both(tmp_path, "bare", *example(False))
    assert [k for k in notes["lacks"] if k.startswith("dive")], notes
    assert d == p

def test_the_films_check_does_not_call_a_dives_cut_undrawn(tmp_path):
    if not shutil.which("ffmpeg"): pytest.skip("ffmpeg is not installed")
    from whatifs import comiccheck as CC
    for dive in (False, True):      # one picture over both rows: the mix at a dive's cut is the same on both sides of it
        rows, clock = example(dive); n = CS.spans(rows, clock, 25)[-1][1]; film = tmp_path / f"{dive}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=orange:s=640x360:r=25", "-frames:v", str(n), "-pix_fmt", "yuv420p", str(film)], check=True, timeout=120)
        assert CC.stage_frames(str(film), rows, clock)["undrawn"] == ([] if dive else [1]), dive

# ------------------------------------------------------------------ rows without a dive: byte for byte
def plain_rows():
    lines = lines_of(3, place=lambda i: ("livingroom", "livingroom", "street")[i], who=lambda i: "hero", say="and then it happens")
    rows = [row(0, 0, lines, on="all", size="room", things=[("note", "wall")]), row(1, 1, lines, size="face", view="left", join="whip"), row(2, 2, lines, spot=SR.spots_of("street")[0], join="whip_left")]
    return rows, CW.estimate(lines)

def test_every_frame_of_rows_without_a_dive_is_drawn_as_before(tmp_path, monkeypatch):
    need_browser()
    rows, clock = plain_rows(); papers = [CG.paper(rows, clock, k) for k in range(len(CG.scenes(rows)))]
    now = [drawn(tmp_path, f"now{k}", p, range(p["frames"]))[0] for k, p in enumerate(papers)]
    have = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{BASE}^{{commit}}"], capture_output=True).returncode == 0
    if not have:      # a shallow checkout has no old drawer: a paper with no dive gives the drawer nothing to dive by
        assert js(f"return {json.dumps(papers)}.map(p => SH.diveCuts(p));") == [[] for _ in papers]
        return
    old = tmp_path / "old"; old.mkdir()
    tar = subprocess.run(["git", "-C", str(ROOT), "archive", BASE, "whatifs/stage"], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(old)], input=tar, check=True)
    shutil.copytree(S / "node_modules", old / "whatifs" / "stage" / "node_modules")
    monkeypatch.setattr(CG, "STAGE", str(old / "whatifs" / "stage"))
    for k, p in enumerate(papers):
        before = drawn(tmp_path, f"old{k}", p, range(p["frames"]))[0]
        assert [n for n in before if before[n] != now[k][n]] == [], k
