"""C7 PR A: THE FLAT 2D KIT, switched off (LONG_LOOK "old"). What it draws, what it refuses to draw, and that nothing of a Short or of today's long
video knows it is there. All offline, no model, no money. The road that uses it: tests/test_flat2d_road.py."""
import json, os, subprocess, sys
import numpy as np, pytest
import skia          # named here so that tests/test_s1e_checks.py keeps it on the line GitHub's checks must get through
from whatifs import core
from whatifs import flat2d as FL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# three films on file (whatifs/seedbook.json ranks 1, 28, 30): lines a script of ours would say, each with the word a viewer must see
SUN = [("You pull the cord and the Sun goes out at noon.", "sun"), ("On your street nobody has noticed yet.", "street"), ("Your coffee is still warm.", "coffee"),
       ("For 8 minutes the sky lies to you.", "sky"), ("Then your kitchen goes dark.", "kitchen"), ("The thermometer by your door starts to fall.", "thermometer"),
       ("Out at sea the first glacier cracks louder.", "glacier"), ("You light a candle and count what is left.", "candle"), ("Your neighbours drag wood to one fire.", "fire")]
SEA = [("You stand on your beach and the water leaves.", "beach"), ("A fishing boat tips over on the mud.", "boat"), ("You walk where the fish were.", "fish"),
       ("Past the shelf a shipwreck stands up.", "shipwreck"), ("Your map has no name for this place.", "map"), ("The deep is 11 kilometres down.", "deep")]
BODY = [("At 10 times gravity your room does not change.", "room"), ("Your mug weighs as much as a brick.", "mug"), ("Your heart lifts blood that weighs like iron.", "heart"),
        ("Your car sinks on its springs.", "car"), ("A bridge outside lets go.", "bridge"), ("Your scale says 700 kilos.", "scale")]
FILMS = {"rank 1": SUN, "rank 28": SEA, "rank 30": BODY}


def units_of(lines, sec=3.0):
    return [{"i": i, "text": x, "start": round(i * sec, 3), "end": round((i + 1) * sec, 3), "speaker": "DIRECTOR", "tag": "none"} for i, (x, _w) in enumerate(lines)]


def shots_of(lines):
    return FL.normalise([{"unit": i, "scenes": [{"thing": w}]} for i, (_x, w) in enumerate(lines)], units_of(lines))


# ------------------------------------------------------------------ switched off
def test_it_ships_off_and_only_a_long_film_of_two_formats_gets_it(setting):
    assert core.DEFAULTS["LONG_LOOK"][0] == "old" and core.DEFAULTS["FLAT_PLATES_MAX"][0] == "60"
    assert core.DEFAULTS["FLAT_PIECE_SEC_FIRST"][0] == "2.4" and core.DEFAULTS["FLAT_PIECE_SEC"][0] == "3.3"
    assert not FL.on() and not FL.on("EP1", "F1")
    setting("LONG_LOOK", "flat2d")
    assert FL.on() and FL.on("EP1", "F1") and FL.on("EP1", "F3")
    assert not FL.on("EP1", "F2") and not FL.on("SH1", "F1") and not FL.on("SHX", None)          # the courtroom and a Short: never
    setting("LONG_LOOK", "flat"); assert not FL.on()                                             # an unknown word is the old look, never a guess


# ------------------------------------------------------------------ the vocabulary and the drawings are one table
def test_every_name_the_rules_offer_is_really_drawn():
    from whatifs import flatkit as K
    text = FL.rules(); assert len(K.PLACES) >= 12 and len(K.PROPS) >= 30
    for table in (K.PLACES, K.PROPS, K.POSES, K.FACES, FL.CAMERAS):
        for name in table: assert name in text, name
    seen = {}
    for name in K.PLACES: seen["place " + name] = K.still({"place": name, "who": "nobody"}, None, 0.8, 3.0, size=(320, 180))
    for name in K.PROPS: seen["prop " + name] = K.still({"place": "stage", "prop": name, "who": "nobody", "camera": "object"}, None, 0.8, 3.0, size=(320, 180))
    bare = K.still({"place": "stage", "who": "nobody"}, None, 0.8, 3.0, size=(320, 180)).astype(int)
    for k, a in seen.items():
        assert a.shape == (180, 320, 3) and a.std() > 6, k
        if k.startswith("prop "): assert (np.abs(a.astype(int) - bare).max(axis=2) > 24).mean() > 0.02, f"{k} leaves no mark on the picture"
    keys = list(seen)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]: assert np.abs(seen[a].astype(int) - seen[b]).mean() > 0.3, f"{a} and {b} are the same picture"
    for f in K.FACES: K.still({"place": "room", "who": "you", "face": f, "camera": "close"}, None, 0.5, 2.0, size=(320, 180))
    for p in K.POSES: K.still({"place": "room", "who": "you", "pose": p}, None, 0.5, 2.0, size=(320, 180))


def test_a_word_of_the_line_belongs_to_one_picture_only():
    from whatifs import flatkit as K
    says = [(w, n) for t in (K.PLACES, K.PROPS) for n, row in t.items() for w in row["says"]]
    twice = {w for w, _ in says if sum(1 for x, _ in says if x == w) > 1}
    assert not twice, twice
    assert all(w == w.lower() and w.isascii() for w, _ in says)


# ------------------------------------------------------------------ the picture shows the line, for any topic
@pytest.mark.parametrize("film", list(FILMS))
def test_every_line_shows_its_thing(film):
    lines = FILMS[film]; shots = shots_of(lines)
    assert len(shots) == len(lines) and all(s["type"] == "flat" for s in shots)
    for (text, word), s in zip(lines, shots):
        for sc in s["scenes"]:
            assert sc["thing"] in text.lower(), (text, sc)
            how = FL.shown(sc, s)
            assert how in ("kit", "plate"), (text, sc)
            if how == "plate": assert word in s["plate"].lower(), s["plate"]
    if film == "rank 28": assert any("shipwreck" in str(s.get("plate")) for s in shots)              # not in the kit: bought as a back
    assert sum(1 for s in shots if s.get("plate")) <= len(lines) // 2


def test_a_line_whose_thing_is_not_in_it_gets_its_own_word_never_a_stray_street():
    u = units_of([("The glacier has been here for ten thousand years.", "glacier"), ("It is quite silly.", "")])
    s = FL.normalise([{"unit": 0, "scenes": [{"thing": "street", "place": "street"}]}, {"unit": 1, "scenes": [{"thing": "unicorn"}]}], u)
    assert s[0]["scenes"][0]["thing"] == "glacier" and s[0]["scenes"][0]["place"] != "street"
    assert FL.shown(s[1]["scenes"][0], s[1]) == "words" and s[1]["scenes"][0]["big"] and set(s[1]["scenes"][0]["big"].lower().split()) <= set("it is quite silly".split())


def test_the_director_may_be_missing_and_every_line_still_has_a_picture():
    u = units_of(SUN); s = FL.normalise([], u)
    assert [x["unit"] for x in s] == list(range(len(SUN))) and all(x["scenes"] for x in s)
    assert FL.normalise([{"unit": "x"}, None, {"scenes": 3}], u)[0]["scenes"]


# ------------------------------------------------------------------ nothing is drawn that the script does not say
def test_no_number_the_script_does_not_say():
    line = "The street has 8 minutes of light left."
    assert FL.clean({"thing": "street", "chip": "8 MINUTES"}, line)["chip"] == "8 MINUTES"
    assert FL.clean({"thing": "street", "chip": "9 MINUTES"}, line)["chip"] == ""
    assert FL.clean({"thing": "street", "big": "MINUS 40"}, line)["big"] == ""
    assert FL.clean({"thing": "street", "chip": "EIGHT MINUTES"}, line)["chip"] == "EIGHT MINUTES"
    assert FL.clean({"thing": "street", "chip": "NINE MINUTES"}, line)["chip"] == ""


def test_big_type_is_short_and_in_the_lines_words():
    line = "The street has 8 minutes of light left and then nothing at all."
    assert FL.clean({"thing": "street", "big": "one two three four five six"}, line)["big"] == ""
    assert FL.clean({"thing": "street", "big": "THEN NOTHING AT ALL"}, line)["big"] == "THEN NOTHING AT ALL"
    assert FL.clean({"thing": "street", "big": "BUY NOW"}, line)["big"] == ""                        # words the voice does not say


def test_unknown_words_are_dropped_not_drawn():
    c = FL.clean({"thing": "street", "place": "volcano", "prop": "dragon", "pose": "moonwalk", "face": "evil", "camera": "drone", "who": "Elvis",
                  "values": {"light": 7, "smell": 1, "cold": "x"}, "shader": "rm -rf /"}, "The street is quiet.")
    assert set(c) <= set(FL.FIELDS) and c["place"] == "street" and not c.get("prop")
    assert c["pose"] in FL._kit().POSES and c["face"] in FL._kit().FACES and c["camera"] in FL.CAMERAS and c["who"] in FL.WHO
    assert c["values"] == {"light": 1.0}                                                             # a value is held in its range, an unknown one is dropped


# ------------------------------------------------------------------ the same scene is the same picture, everywhere
SAME = {"thing": "street", "place": "street", "who": "you", "pose": "walk", "face": "smile", "camera": "wide", "chip": "12:00", "values": {"light": 1.0}}

def test_same_scene_same_bytes():
    import hashlib
    from whatifs import flatkit as K
    a = K.still(SAME, None, 0.7, 2.4, size=(640, 360)); K.still({"place": "room", "who": "you"}, None, 0.2, 2.0, size=(640, 360)); b = K.still(SAME, None, 0.7, 2.4, size=(640, 360))
    assert a.tobytes() == b.tobytes()
    code = ("import json,sys,hashlib; from whatifs import flatkit as K; "
            "print(hashlib.sha256(K.still(json.loads(sys.argv[1]), None, 0.7, 2.4, size=(640, 360)).tobytes()).hexdigest())")
    r = subprocess.run([sys.executable, "-c", code, json.dumps(SAME)], capture_output=True, text=True, cwd=ROOT, env=dict(os.environ, WI_FAKE="1"), timeout=120)
    assert r.stdout.split()[-1] == hashlib.sha256(a.tobytes()).hexdigest(), r.stderr[-400:]


def test_a_picture_is_never_held_still():
    from whatifs import flatkit as K
    for sc in (SAME, {"place": "stage", "who": "nobody", "prop": "candle", "camera": "object"}, {"place": "map", "who": "nobody", "camera": "wide"}, {"place": "room", "who": "you", "camera": "close"}):
        fr = [K.still(sc, None, t, 3.0, size=(320, 180), finish=False).astype(int) for t in (1.4, 1.9, 2.4)]
        assert all(np.abs(a - b).mean() > 0.12 for a, b in zip(fr, fr[1:])), (sc, [float(np.abs(a - b).mean()) for a, b in zip(fr, fr[1:])])


# ------------------------------------------------------------------ the pace
def test_pace():
    lines = [(f"Your street is quiet and then the lamp number {'one two three four'.split()[i % 4]} goes out again.", "lamp") for i in range(40)]
    u = units_of(lines, 4.3); p = FL.pieces(FL.normalise([], u), u, 40 * 4.3)
    assert p[0]["t0"] == 0 and abs(p[-1]["t1"] - 40 * 4.3) < 1e-6 and all(abs(a["t1"] - b["t0"]) < 1e-6 for a, b in zip(p, p[1:]))       # no hole, no overlap
    first = [x for x in p if x["t0"] < 60]; assert 60 / len(first) <= 2.6, 60 / len(first)
    rest = [x for x in p if x["t0"] >= 60]; assert 2.8 <= (40 * 4.3 - rest[0]["t0"]) / len(rest) <= 4.0


def test_a_run_of_tiny_lines_never_flashes():
    u, t = [], 0.0
    for i, d in enumerate([0.4, 0.3, 0.5, 0.4, 0.6, 3.0, 0.3, 0.3, 2.0]):
        u.append({"i": i, "text": "The lamp. The street.", "start": t, "end": t + d, "speaker": "DIRECTOR", "tag": "none"}); t += d
    p = FL.pieces(FL.normalise([], u), u, t); at = [x["t0"] for x in p]
    assert all(b - a >= FL.PIECE_MIN_S - 1e-6 for a, b in zip(at, at[1:] + [t])), at
    assert max(sum(1 for y in at if x <= y < x + 2.0) for x in at) < 5


def test_no_place_more_than_twice_running():
    lines = [("Your street is dark and your street is cold.", "street")] * 9; u = units_of(lines, 2.4)
    p = [x["scene"] for x in FL.pieces(shots_of(lines), u, 9 * 2.4)]
    looks = [(s["place"], s["camera"], s.get("prop")) for s in p]
    assert all(len({a[1] for a in looks[i:i + 3]}) > 1 for i in range(len(looks) - 2)), looks             # the same place is seen from another distance at the latest in the third picture


# ------------------------------------------------------------------ the layout (ruling 1.5): type never over a busy area, the head clear
def test_the_head_is_clear_and_the_type_is_inside_the_frame():
    from whatifs import flatkit as K
    for cam in FL.CAMERAS:
        for side in ("left", "right"):
            for prop in ("car", "candle", "ship"):
                sc = {"thing": "lamp", "place": "street", "prop": prop, "who": "you", "camera": cam, "side": side, "big": "THEN NOTHING AT ALL", "chip": "12:08:20", "values": {}}
                assert K.layout_problems(sc) == [], (cam, side, prop, K.layout_problems(sc))
    bad = {"place": "street", "who": "you", "camera": "mid", "side": "left", "big": "NOON", "at": {"big": [430, 520, 200]}}
    assert any("head" in p for p in K.layout_problems(bad))                                             # planted: type typed over the face is seen
    out = {"place": "street", "who": "you", "camera": "mid", "big": "NOON", "at": {"big": [1900, 200, 200]}}
    assert any("frame" in p for p in K.layout_problems(out))


def test_type_never_stands_on_a_busy_area():
    from whatifs import flatkit as K
    busy = np.zeros((1080, 1920, 3), np.uint8); busy[::8, :] = 255; busy[:, ::8] = 255
    calm = np.full((1080, 1920, 3), 90, np.uint8)
    assert K.busy(busy, (400, 100, 700, 200)) > K.BUSY_MAX > K.busy(calm, (400, 100, 700, 200))
    sc = FL.settle({"thing": "street", "place": "street", "who": "you", "camera": "mid", "side": "left", "big": "NOTHING", "values": {}}, None)
    assert sc["band"] is True and K.layout_problems(sc, measure=True) == []                               # the fronts of the houses: the type gets its own ribbon
    assert K.layout_problems(dict(sc, band=False), measure=True)                                        # planted: without it the check is red
    sc = FL.settle({"thing": "sky", "place": "stage", "who": "you", "camera": "mid", "side": "left", "big": "NOTHING", "values": {}}, None)
    assert sc["band"] is False


# ------------------------------------------------------------------ a bought plate is only ever a back, in our colours
def test_a_plate_goes_through_our_palette_and_never_carries_the_figure(tmp_path):
    from PIL import Image
    from whatifs import flatkit as K
    y, x = np.mgrid[0:528, 0:936]; a = np.dstack([(x * 255 // 936), 255 - (y * 255 // 528), np.full_like(x, 20)]).astype(np.uint8); a[200:330, 300:600] = (0, 255, 0)
    src = str(tmp_path / "p.jpg"); Image.fromarray(a).save(src, quality=95)
    b = K.house(src); near = lambda im: np.min([np.linalg.norm(im.reshape(-1, 3)[::97].astype(float) - np.array(K.rgb(c)) * 255, axis=1) for c in K.HOUSE], axis=0).mean()
    assert near(b) < 0.75 * near(a) and b.shape == (1080, 1920, 3)
    assert np.array_equal(b, K.house(src))                                                              # the same plate, the same colours
    with_you = K.still({"thing": "wreck", "place": "plate", "who": "you", "camera": "mid", "side": "left"}, src, 1.0, 3.0, size=(640, 360))
    alone = K.still({"thing": "wreck", "place": "plate", "who": "nobody", "camera": "mid"}, src, 1.0, 3.0, size=(640, 360))
    assert (np.abs(with_you.astype(int) - alone).max(axis=2) > 30).mean() > 0.05                            # the figure is drawn over it by code
    assert FL.plate_words("shipwreck", "a dry sea floor") == "shipwreck, a dry sea floor" and "no people" in FL.LOOK_WORDS and "no text" in FL.LOOK_WORDS


# ------------------------------------------------------------------ the pieces of a film: a pool of processes, one file each, as long as asked
def test_the_pool_draws_each_piece_to_its_exact_length(tmp_path):
    from whatifs import render as RN
    jobs = [{"key": f"{i}_0", "scene": dict(SAME, camera=c), "img": None, "path": str(tmp_path / f"s{i}.mp4"), "nf": 24, "seed": "x"} for i, c in enumerate(("wide", "mid", "close"))]
    got = FL.render_all(jobs, workers=2); assert set(got) == {"0_0", "1_0", "2_0"}
    assert all(abs(RN.probe_dur(p) - 24 / RN.fps()) < 0.04 for p in got.values())


def test_a_piece_that_cannot_be_drawn_stops_the_film_and_says_which(tmp_path):
    with pytest.raises(RuntimeError, match="1_0"):
        FL.render_all([{"key": "1_0", "scene": {"place": "plate", "who": "nobody"}, "img": str(tmp_path / "gone.jpg"), "path": str(tmp_path / "a.mp4"), "nf": 5, "seed": "x"}], workers=1)


# ------------------------------------------------------------------ a machine that cannot draw
def test_missing_skia_is_said_in_plain_words(monkeypatch):
    assert FL.ready() == ""
    monkeypatch.setitem(sys.modules, "whatifs.flatkit", None)          # what a machine without the package shows: the import fails
    monkeypatch.delattr("whatifs.flatkit", raising=False)
    why = FL.ready(); assert why and "machine" in why and "Traceback" not in why


def test_the_two_machines_that_draw_install_what_the_kit_needs():
    import yaml
    req = open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8").read().split(); assert "skia-python>=144,<145" in req and hasattr(skia, "Surface")
    for wf, job in (("pipeline.yml", "produce"), ("checks.yml", "guard_and_rehearsal")):
        steps = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", wf), encoding="utf-8"))["jobs"][job]["steps"]
        extra = " ".join(str((s.get("with") or {}).get("extra", "")) for s in steps if "actions/ffmpeg" in str(s.get("uses")))
        assert {"libegl1", "libgl1", "fonts-dejavu-core"} <= set(extra.split()), (wf, extra)


@pytest.mark.parametrize("line", ["The kitchen is cold and the kitchen stays dark.", "On your street nobody moves.", "The city, the city and only the city.", "A shipwreck lies there."])
def test_the_places_rule_is_kept_by_the_plan_even_when_every_line_names_one_place(line):
    """Ruling 1.4 is decided before a rupee is spent: whatever the script or the Director names, no place holds over a quarter of the film, the first minute has five
    and a chapter opens somewhere else - otherwise check flat_film would hold a paid film."""
    from whatifs import flatfilm as FF
    units = [{"i": i, "text": line, "start": i * 3.1, "end": (i + 1) * 3.1} for i in range(80)]; want = [{"unit": i, "scenes": [{"thing": line.split()[1].strip(",."), "where": "a dry sea floor"}] * 3} for i in range(80)]
    for plan in (want, []):
        shots = FL.normalise(plan, units, (25, 50)); st = [dict(p, scene=p["scene"]) for p in FL.pieces(shots, units, 248.0)]; at = [FF._place(s, shots[s["i"]]) for s in st]
        assert max(at.count(p) for p in set(at)) <= 0.25 * len(at), {p: at.count(p) for p in set(at)}
        assert len({p for p, s in zip(at, st) if s["t0"] < 60}) >= 5 and all(FL.shown(s["scene"], shots[s["i"]]) for s in st)
        for c in (25, 50): j = next(k for k, s in enumerate(st) if s["i"] == c); assert at[j] != at[j - 1], (c, at[j - 1:j + 1])


def test_a_line_that_says_dark_is_drawn_dark_when_the_director_gave_no_light():
    """The code's own fallback drew "Then the sky goes black" as a sunny noon. The Director's own value always stands; "a black smoker" is no night."""
    light = lambda line, scene=None: FL.clean(scene or {}, line)["values"].get("light")
    for line in ("Then the sky goes black, all at once.", "Your street is dark now.", "You walk home in the dark.", "At midnight the city sleeps.", "You wake in total darkness."): assert light(line) == 0.0, line
    for line in ("Down by a black smoker on the ocean floor, life goes on.", "You drink dark coffee.", "The birds sing at noon."): assert light(line) is None, line
    assert light("Then the sky goes black.", {"values": {"light": 0.4}}) == 0.4
