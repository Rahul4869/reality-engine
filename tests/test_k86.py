"""K86: the paper and the finished file. Offline, made-up names."""
import json, subprocess

import numpy as np
import pytest

PEOPLE = [{"name": "Tavi", "called": "the round-headed tall woman in the red coat", "look": "thin, brown skin", "clothes": "red coat, grey trousers"},
          {"name": "Orrin", "called": "the round-headed old man in the green vest", "look": "short, pale", "clothes": "green vest, black trousers"}]


def _scene(n, who, **more):
    return {"n": n, "place": more.pop("place", "a yard at night"), "view": "from the front", "who": who, "first": "Somebody lifts a lamp.", "goes": [{"on": "", "does": "x"}], "hits": [], "lines": [n], **more}


def _order(scenes, **sheet):
    from whatifs import flowplan as FP
    got = FP.scene_sheets(FP.dress(scenes, PEOPLE), PEOPLE)[0]
    got.update(sheet)
    return FP.order(got)


def _field(text, k): return next(l for l in text.split("\n") if l.startswith(f"field {k} "))


# ---------------------------------------------------------------- 1
def test_01_a_joke_comes_at_most_twice_said_and_asked():
    from whatifs import comicwrite as CW
    assert "same joke comes at most twice" in CW.WORDS_ASK and "only with a new turn" in CW.WORDS_ASK
    assert "a joke of one kind that comes a third time without a new turn" in CW.READER_OFF
    assert "a joke of one kind that comes a third time" in CW.READER


# ---------------------------------------------------------------- 2
def test_02_a_gone_thing_stays_gone_in_every_later_order():
    from whatifs import flowplan as FP
    scenes = [_scene(1, ["Tavi"]), _scene(2, ["Tavi"], changes={"the moon": "gone from the sky"}), _scene(3, ["Orrin"]), _scene(4, ["Orrin"])]
    text = _order(scenes)
    assert "moon" not in _field(text, 2)
    for k in (3, 4): assert "Changed earlier and still so: the moon: gone from the sky." in _field(text, k)
    assert FP.things(scenes) == [("the moon", 2, "gone from the sky")]
    assert '"changes"' in FP.asked() and FP._changes({"the hat": "lost in the river.", "x": ""}) == {"the hat": "lost in the river"}


# ---------------------------------------------------------------- 3
def test_03_only_who_is_in_the_picture_and_the_exact_number():
    text = _order([_scene(1, ["Tavi"], place="a yard, warm light, Orrin's green vest on a nail"), _scene(2, ["Tavi", "Orrin"]), _scene(3, ["Orrin"]), _scene(4, ["Orrin"])])
    one = _field(text, 1)
    assert one.split(": ", 1)[1].startswith("Exactly 1 person in this picture.")
    assert "Orrin" not in one and "warm light" in one
    assert _field(text, 2).split(": ", 1)[1].startswith("Exactly 2 people in this picture.")


def test_03_a_general_light_line_loses_who_is_not_on_the_page():
    text = _order([_scene(k, ["Tavi"]) for k in (1, 2, 3, 4)], film_light="amber from the left, Orrin in cold blue, deep shadows")
    assert "THE LIGHT of this film: amber from the left, deep shadows" in text and "Orrin" not in text


# ---------------------------------------------------------------- 4
def test_04_who_stands_gets_ground_under_the_feet():
    text = _order([_scene(1, ["Tavi"], place="a well, only water at the bottom"), _scene(2, ["Tavi"], under="wet planks"),
                   _scene(3, ["Tavi"], place="a lake", first="Tavi swims to the post."), _scene(4, [], place="only water at the bottom")])
    assert "Underfoot: whoever stands, stands on dry firm ground" in _field(text, 1)
    assert "stands on wet planks" in _field(text, 2)
    assert "Underfoot" not in _field(text, 3) and "Underfoot" not in _field(text, 4)


# ---------------------------------------------------------------- 5
def test_05_what_the_picture_shows_is_not_lettered_again():
    from whatifs import comicwrite as CW
    lines = [{"say": "a", "shown": "40 000"}]
    rows = [{"line": 0, "words": "40,000", "who": [{"person": "Tavi", "holds": {"what": "phone", "text": "40000 LEFT"}}]},
            {"line": 0, "words": "RUN", "who": [], "props": [{"what": "board", "text": "OPEN"}]},
            {"line": 0, "kind": "sign", "words": "OPEN", "props": [{"what": "board", "text": "OPEN"}]}]
    assert [r["words"] for r in CW.once(rows)] == ["", "RUN", "OPEN"]
    import inspect
    assert "once(put_shown(" in inspect.getsource(CW)


# ---------------------------------------------------------------- 6
def test_06_what_falls_or_flies_is_known_at_one_look():
    from whatifs import flowplan as FP
    assert "Whatever falls or flies through a picture is a thing known at one look" in FP.asked()
    assert "Whatever falls or flies through" in FP.asked(power=True)


# ---------------------------------------------------------------- 7
def test_07_the_second_look_holds_every_painting_against_the_named_faults(tmp_path):
    from whatifs import comiccheck as CC, governor as G
    asked = []
    def watch(small, prompt, seconds, ep=None): asked.append(prompt); return {"about": "a film", "moments": []}
    f = tmp_path / "f.mp4"
    _make(f, "testsrc2=s=160x90:r=10:d=1")
    mp = pytest.MonkeyPatch()
    try:
        mp.setattr(G, "production_room_inr", lambda: 1e6)
        CC.stranger(str(f), "x", 1.0, watch=watch, again=[{"wrong": "a third arm", "instead": "two arms"}])
        CC.stranger(str(f), "x", 1.0, watch=watch)
    finally: mp.undo()
    assert "a third arm (should be: two arms)" in asked[0] and "EVERY painting" in asked[0]
    assert "EVERY painting" not in asked[1]
    import inspect
    from whatifs import eyemend as EYE
    assert '{"again": named}' in inspect.getsource(EYE._look)


# ---------------------------------------------------------------- 8
def _teaser_film():
    lines = [{"say": "The door opened.", "who": ""}, {"say": "Nobody moved.", "who": ""}, {"say": "Run, the dam is breaking!", "who": "Orrin", "danger": True}] + [{"say": f"line {k}.", "who": ""} for k in range(3, 12)]
    voice = {"units": [{"line": k, "who": l["who"], "words": [{"w": "a", "s": 10.0 * k + 1, "e": 10.0 * k + 3}]} for k, l in enumerate(lines)]}
    script = {"lines": lines, "painted": {"shots": [{"t0": 10.0 * k, "t1": 10.0 * k + 10, "whose": "Tavi" if k == 5 else "Orrin"} for k in range(12)]}}
    return script, voice


def test_08_the_next_dangers_line_over_a_face_that_hears_it_by_turns(monkeypatch):
    from whatifs import filmteaser as T
    script, voice = _teaser_film()
    monkeypatch.setattr(T, "on", lambda: True); monkeypatch.setattr(T, "true_now", lambda *a, **k: True)
    monkeypatch.setattr(T, "length", lambda now=None: 3.0)
    monkeypatch.setattr(T, "sentences", lambda *a, **k: [])
    monkeypatch.setattr(T, "look", lambda *a, **k: (None, 1, "Who opened the door?", ""))
    monkeypatch.setattr(T, "question", lambda *a, **k: "Who opened the door?")
    monkeypatch.setattr(T, "choose_picture", lambda *a, **k: {"way": "c", "film_at": 0.0})
    monkeypatch.setattr(T, "_marks", lambda *a: 1.0)
    rows = []
    monkeypatch.setattr(T, "pointer_turn", lambda *a, **k: "p1")
    from whatifs import core
    monkeypatch.setattr(core, "safe_rows", lambda tab: rows)
    def plan():
        return T.plan("lid", {"made": []}, {"ep": "s1", "i": 0, "j": 1}, {"title": "t"}, script, voice, "/none", 30.0, moves=lambda *a: 99.0)
    first = plan()
    assert first["line"] == 2 and first["film_at"] == 50.0 and first["lead"] == T.HUSH_S      # shot 5 shows the one who hears, not Orrin
    assert T._pieces(first, 30.0)[0] == (0.0, 0.0, T.HUSH_S)
    assert T.unit(first, voice, script, 30.0)["start"] == pytest.approx(30.0 + T.HUSH_S, abs=0.01)
    assert ";tease_by=danger" in T.turns({"tease": first})
    rows.append({"ts": "1", "turns": T.turns({"tease": first})})
    second = plan()
    assert second["line"] is None and second["ask"] == "Who opened the door?" and ";tease_by=ask" in T.turns({"tease": second})


# ---------------------------------------------------------------- the file
def _make(path, src, extra=(), sound=None, crf="18"):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", src]
    if sound: cmd += ["-f", "lavfi", "-i", sound]
    cmd += [*extra, "-c:v", "libx264", "-preset", "veryfast", "-crf", crf, "-pix_fmt", "yuv420p", *(("-c:a", "aac", "-shortest") if sound else ()), str(path)]
    subprocess.run(cmd, check=True, timeout=120)


def _grey(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "scale=32:18,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=120)
    return np.frombuffer(r.stdout, np.uint8).reshape((-1, 18, 32)).astype(float)


def test_09_strips_at_the_edge_are_cut_off(tmp_path):
    from whatifs import filefix as F
    f = tmp_path / "s.mp4"
    _make(f, "testsrc2=s=320x180:r=10:d=2", ("-vf", "crop=314:176:0:0,pad=320:180:6:4:black"), sound="sine=d=2")
    l, t, r, b = F.mend_strips(str(f))
    assert l >= 5 and t >= 3 and r == 0 and b == 0
    assert F.strips(str(f)) == (0, 0, 0, 0) and F.stream(f)["width"] == 320
    sky = tmp_path / "sky.mp4"
    _make(sky, "testsrc2=s=320x180:r=10:d=1"); assert F.mend_strips(str(sky)) == (0, 0, 0, 0)


def test_10_a_wrong_picture_at_a_cut_is_moved(tmp_path):
    from whatifs import filefix as F
    f = tmp_path / "c.mp4"; a, b, c = (tmp_path / f"{x}.raw" for x in "abc")
    rng = np.random.default_rng(1)
    one, two, odd = (np.kron(rng.integers(0, 255, (9, 16), np.uint8), np.ones((10, 10), np.uint8)) for _ in "abc")
    frames = [one] * 10 + [odd] + [two] * 10      # the second piece starts at picture 10 with one picture of neither
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "160x90", "-r", "10", "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(f)],
                   input=b"".join(x.tobytes() for x in frames), check=True, timeout=60)
    assert F.mend_flashes(str(f), [10]) == [(10, 1)]
    g = _grey(f)
    assert len(g) == 21 and np.abs(g[10] - g[11]).mean() < 5 and np.abs(g[9] - g[10]).mean() > 20
    assert F.mend_flashes(str(f), [10]) == []
    assert F.mend_flashes(str(f), [9]) == []      # a cut that comes one picture late: nobody sees it, and no film is coded again for it


@pytest.mark.parametrize("rate", [24, 25, 30])
def test_9_a_wrong_picture_is_found_in_a_film_with_sound(tmp_path, rate):
    """1 Jan 2027: a real film has AAC sound and 24 pictures a second; there every picture was read one too early and nothing was found."""
    from whatifs import filefix as F
    rng = np.random.default_rng(3); pic = lambda: np.kron(rng.integers(0, 255, (9, 16)), np.ones((10, 10))).astype(np.uint8)
    one, odd, two = pic(), pic(), pic(); f = tmp_path / "s.mp4"; n = rate * 2
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "160x90", "-r", str(rate), "-i", "-", "-f", "lavfi", "-i", "sine=f=220:r=48000", "-shortest",
                    "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "aac", str(f)], input=b"".join(x.tobytes() for x in [one] * n + [odd] + [two] * n), check=True, timeout=60)
    assert F.flashes(str(f), [n]) == [(n, 1)] and F.flashes(str(f), [n - 1]) == [] and F.flashes(str(f), [n // 2]) == []


def test_11_other_headers_are_coded_again_never_copied(tmp_path):
    from whatifs import filefix as F, setfilm as SF
    def piece(name, size, sound=False, words=SF.CODE, frames=25):
        path = tmp_path / name
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=s={size}:r=25"]
        if sound: cmd += ["-f", "lavfi", "-i", "sine=d=1"]
        cmd += ["-frames:v", str(frames), *[x for x in words if not (sound and x == "-an")], *(("-c:a", "aac", "-t", "1") if sound else ()), str(path)]
        subprocess.run(cmd, check=True, timeout=120); return path
    def seen(path, kind, field):
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", kind, "-show_entries", f"frame={field}", "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True, timeout=60)
        return [x.strip(",") for x in r.stdout.split()]
    for sound in (False, True):
        a, b, out, lst = piece("a.mp4", "320x180", sound), piece("b.mp4", "160x90", sound), tmp_path / "o.mp4", tmp_path / "l.txt"
        lst.write_text(f"file '{a}'\nfile '{b}'\n")
        assert F.odd_pieces([a, a, b]) == [1 + 1]
        F.join([str(a), str(b)], str(out), str(lst), sound=sound)
        widths = seen(out, "v:0", "width")
        assert set(widths) == {"320"} and len(widths) == 50
        assert F.odd_pieces([a, b]) == []      # the odd piece itself was coded again, and then copied
        assert bool(seen(out, "a:0", "nb_samples")) is sound
    one = piece("one.mp4", "320x180", True, frames=1)
    assert F.odd_pieces([a, a, one]) == []      # a piece of one picture has the same headers: not coded again


def test_12_a_loop_ends_nearer_to_the_loudness_of_its_start_and_an_ordered_silence_stays(tmp_path):
    from whatifs import filefix as F
    gap = lambda f: (lambda y: F.db(y[-F.RATE // 10:]) - F.db(y[:F.RATE // 10]))(F._sound(str(f)))
    for name, end, changed in (("quiet", 0.17, True), ("hush", 0.0, False), ("far", 0.03, False)):
        f = tmp_path / f"{name}.mp4"
        _make(f, "testsrc2=s=160x90:r=10:d=3", sound=f"aevalsrc='(random(0)-0.5)*if(lt(t\\,2.5)\\,0.3\\,{end})':d=3:s=48000"); was = f.read_bytes()
        assert F.mend_loop(str(f)) is changed, name
        assert abs(gap(f)) <= 1.5 if changed else f.read_bytes() == was, name


def test_09_to_12_run_on_every_finished_file():
    import inspect
    from whatifs import comicfilm as CF, scenecut as SC, shorts2 as SH, paintfilm as PF, shotjump as SJ
    assert "FIX.finish(out, cuts=_piece_starts(" in inspect.getsource(CF)
    assert "FIX.finish(out, cuts=cuts, loops=loops)" in inspect.getsource(SC.join)
    assert "FIX.finish(out, loops=True" in inspect.getsource(SH)
    assert "FIX.join(" in inspect.getsource(PF) and "FIX.join(new" in inspect.getsource(SJ)
