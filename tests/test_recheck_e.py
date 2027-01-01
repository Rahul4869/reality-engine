"""RECHECK part E (K85, K86, AG5): each test is red on NEW and green after its mend. Made-up names, offline."""
import os

import pytest

from whatifs import core, publicdoor as DOOR, release as REL


def _row_with_two_files(sid, tmp):
    yt, meta = os.path.join(tmp, "yt.mp4"), os.path.join(tmp, "meta.mp4")
    open(yt, "wb").write(b"the file with youtube's pointer"); open(meta, "wb").write(b"the file with meta's own row")
    row = {"id": sid, "kind": "short", "file": "drive:yt1", "sha": REL.sha(yt), "turns": f"story_scene_of=L1;tease=a;meta_file=drive:m1;meta_sha={REL.sha(meta)};meta_end=rest"}
    core.store().append("Specials", [row])
    DOOR.record(sid, "pass", {"why": "judged"}, REL.sha(yt))      # the judge saw the master, as on the real road
    return row, yt, meta


@pytest.mark.parametrize("platform", ["instagram", "facebook"])
def test_k85_the_meta_file_of_a_passed_short_is_sent_and_not_held_at_the_door(tmp_path, monkeypatch, platform):
    row, yt, meta = _row_with_two_files(f"S85{platform}", str(tmp_path))
    monkeypatch.setattr(REL, "connected", lambda p: ""); monkeypatch.setattr(REL, "fit", lambda p, pr: []); monkeypatch.setattr(REL, "_ask_reel", lambda p, sid, rec, now: rec)
    monkeypatch.setattr(REL, "master", lambda r, path=None: (meta, REL.sha(meta)) if str(r["file"]) == "drive:m1" else (yt, REL.sha(yt)))
    sent = []
    def send(r, path, digest, cov, tx, rec, now):
        DOOR.ask(r["id"], "R2" if platform == "instagram" else "R3", path, "short", now); sent.append(path); DOOR.record_sent(r["id"], digest, "m-1")      # the sender's own first two door calls
        return "m-1", {}, {}, {}
    monkeypatch.setitem(REL._SEND, platform, send)
    path, digest = REL.master_for(row, platform, yt)
    assert path == meta
    REL._one(platform, row, path, digest, "", {}, {}, None, core.parse_iso("2027-01-02T10:00:00Z"))
    assert sent == [meta], [r.get("note") for r in REL.records(row["id"])]
    DOOR.ask(row["id"], "R2", None, "short")      # a story's kept container, published later: the newest sent file is Meta's


def test_k85_the_door_still_refuses_any_other_file(tmp_path):
    row, _yt, meta = _row_with_two_files("S85x", str(tmp_path))
    other = str(tmp_path / "other.mp4"); open(other, "wb").write(b"a third cut nobody judged")
    assert not DOOR.may_go_public(row["id"], "R2", other)[0]
    assert not DOOR.may_go_public(row["id"], "R1", meta)[0]                      # never to YouTube
    DOOR.record(row["id"], "fail", {"why": "x"}, row["sha"])
    assert not DOOR.may_go_public(row["id"], "R2", meta)[0]
    DOOR.record(row["id"], "pass", {"why": "x"}, "0" * 64)                       # the pass is for a newer master: the old Meta file does not ride on it
    assert not DOOR.may_go_public(row["id"], "R2", meta)[0]


def test_k85_the_second_opening_on_instagram_is_not_cut_from_youtube_s_file(tmp_path, monkeypatch):
    from whatifs import reachhelps as RH
    row, yt, meta = _row_with_two_files("S85t", str(tmp_path))
    monkeypatch.setattr(REL, "master", lambda r, path=None: (meta, REL.sha(meta)) if str(r["file"]) == "drive:m1" else (yt, REL.sha(yt)))
    monkeypatch.setattr(REL, "_short_row", lambda sid: row); monkeypatch.setattr(REL, "probe", lambda p: {"sec": 40.0, "fps": 30.0}); monkeypatch.setattr(REL, "trial", lambda *a: "t-1")
    for name, value in (("_claim", "me"), ("_read", []), ("_state", "open"), ("_put", None), ("say", None), ("_took_down", False), ("strong_moment", 9.0), ("_before", None)):
        monkeypatch.setattr(RH, name, lambda *a, _v=value, **k: _v)
    cut_from = []; monkeypatch.setattr(RH, "second_cut", lambda path, out, at, fps: cut_from.append(path))
    assert RH._make("S85t", "instagram", "second", {"sent": '{"caption": "x"}'}, core.parse_iso("2027-01-02T10:00:00Z"))
    assert cut_from == [meta]      # the whole film with another opening: it ends on the file's own last words


def test_k86_a_short_of_shorts2_can_still_be_put_together(tmp_path, monkeypatch):
    import subprocess
    from whatifs import filefix as FIX, shortab as AB, shorts2 as SH
    seen = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: None); monkeypatch.setattr(AB, "under_peak", lambda *a: None); monkeypatch.setattr(AB, "level", lambda *a: None)
    monkeypatch.setattr(FIX, "finish", lambda path, **k: seen.append((path, k.get("loops"), k.get("what"))))
    out = str(tmp_path / "SH1.mp4")
    assert SH._assemble([{"start": 0, "end": 1}], ["a.mp4"], "a.wav", "c.ass", ".", out, 1.0) == out
    assert seen == [(out, True, "Short SH1.mp4")]


# ------------------------------------------------------------------ K86 points 1 to 7: the painter's order
def _P(name, called): return {"name": name, "called": called, "look": "thin", "clothes": "grey coat"}


_PEOPLE = [_P("Tavi", "the round-headed tall woman"), _P("Orrin", "the round-headed old man in the green vest")]


def _scene(n, who, place="a yard at night", first="Somebody lifts a lamp.", **more):
    return {"n": n, "place": place, "view": "from the front", "who": who, "first": first, "goes": [{"on": "", "does": "x"}], "hits": [], "lines": [n], **more}


def _order(scenes, people=_PEOPLE, **sheet):
    from whatifs import flowplan as FP
    got = FP.scene_sheets(FP.dress(scenes, people), people)[0]; got.update(sheet); return FP.order(got)


def _field(text): return next(l for l in text.split("\n") if l.startswith("field 1 "))
def _four(who, **kw): return [_scene(k, who, **kw) for k in (1, 2, 3, 4)]


def test_k86_the_place_itself_is_not_taken_out_with_an_absent_name():
    assert "boat shed" in _field(_order(_four(["Tavi"], place="Orrin's boat shed at night, cold rain")))


def test_k86_somebody_who_is_there_is_not_taken_for_absent():
    people = [_P("Bram", "the round-headed old man"), _P("Orrin", "the round-headed old man in the green vest")]
    assert "lit from below" in _order(_four(["Orrin"]), people, film_light="amber on the yard, the old man in the green vest lit from below, deep shadows")
    five = [_P(n, f"the round-headed {w}") for n, w in zip(["Ana", "Bo", "Cy", "Dee", "Eri"], ["cook", "porter", "clerk", "nurse", "diver"])]
    assert "yellow lamp" in _field(_order(_four(["Ana", "Bo", "Cy", "Dee"], place="a hall, the diver's yellow lamp on the table", also=["the round-headed diver"]), five))


def test_k86_a_changed_thing_names_nobody_who_is_not_in_the_picture():
    from whatifs import flowplan as FP
    scenes = [_scene(1, ["Tavi"], changes={"Tavi's hat": "lost in the river", "the moon": "gone"})] + [_scene(k, ["Orrin"]) for k in (2, 3, 4, 5)]
    got = _field(FP.order(FP.scene_sheets(FP.dress(scenes, _PEOPLE)[1:], _PEOPLE)[0]))
    assert "Tavi" not in got and "the moon: gone" in got


def test_k86_the_count_of_people_orders_no_crowd_away_and_none_in():
    assert "besides the crowd" not in _field(_order(_four(["Tavi", "Orrin"], first="Tavi and Orrin, the only two people on the pier, lift one lamp.")))
    assert "Exactly 1 person in this picture." not in _field(_order(_four(["Tavi"], place="a square packed with a hundred soldiers", first="Tavi climbs the fountain.")))
    got = _field(_order(_four(["Tavi"], also=["the crowd"])))
    assert "Exactly 1 person in this picture, besides the crowd." in got


def test_k86_no_dry_ground_in_a_boat_and_no_water_in_a_pool_of_light():
    assert "dry firm ground" not in _order(_four(["Tavi"], place="a small boat on the open sea", first="Tavi stands in the boat and lifts a lamp."))
    assert "water" not in _field(_order(_four(["Tavi"], place="a dark attic, one pool of light")))
    assert "dry firm ground" in _order(_four(["Tavi"], place="the bank of the river"))


def test_k86_a_long_films_changes_never_cut_the_deed_away():
    from whatifs import flowplan as FP
    scenes = [_scene(k, ["Tavi"], changes={f"the window number {k}": "broken, its glass all over the floor"}) for k in range(1, 41)]
    scenes += [_scene(k, ["Tavi"], place="a wide stone yard under a low red evening sky with the old mill behind", first="Tavi stands at the gate, turned to the left, and looks up at the mill. Her face is set and hard. Her arm is drawn far back with the burning torch.") for k in range(41, 45)]
    text = FP.order(FP.scene_sheets(FP.dress(scenes, _PEOPLE)[40:], _PEOPLE)[0])
    assert "burning torch" in _field(text) and "window number 40" in text and len(text) <= FP.ORDER_MOST + 400


# ------------------------------------------------------------------ K86 points 8 to 12: the finished file
def test_k86_the_face_that_hears_is_not_from_what_this_short_showed(monkeypatch):
    from whatifs import filmteaser as T
    lines = [{"say": "The door opened.", "who": ""}, {"say": "Nobody moved.", "who": ""}, {"say": "Run, the dam is breaking!", "who": "Orrin", "danger": True}] + [{"say": f"line {k}.", "who": ""} for k in range(3, 12)]
    voice = {"units": [{"line": k, "who": l["who"], "words": [{"w": "a", "s": 10.0 * k + 1, "e": 10.0 * k + 3}]} for k, l in enumerate(lines)]}
    script = {"lines": lines, "painted": {"shots": [{"t0": 10.0 * k, "t1": 10.0 * k + 10, "whose": "Tavi"} for k in range(12)]}}
    for n, v in (("on", True), ("true_now", True), ("length", 3.0), ("sentences", []), ("look", (None, 1, "Who?", "")), ("question", "Who?"), ("choose_picture", {"way": "c", "film_at": 60.0}), ("_marks", 1.0), ("pointer_turn", "p1")):
        monkeypatch.setattr(T, n, lambda *a, _v=v, **k: _v)
    monkeypatch.setattr(core, "safe_rows", lambda tab: [])
    short = {"ep": "s1", "i": 0, "j": 1, "t0": 0.0, "t1": 20.0}
    t = T.plan("lid", {"made": []}, short, {"title": "t"}, script, voice, "/none", 30.0, moves=lambda *a: 99.0)
    assert t["line"] == 2 and not (t["film_at"] < short["t1"] and t["film_at"] + t["s"] > short["t0"]), t["film_at"]


def _ff(*a):
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True, timeout=120)


def test_k86_a_wrong_first_picture_of_the_file_is_mended(tmp_path):
    import numpy as np, subprocess
    from whatifs import filefix as F
    f = tmp_path / "c.mp4"; rng = np.random.default_rng(1)
    old, new = (np.kron(rng.integers(0, 255, (9, 16), np.uint8), np.ones((10, 10), np.uint8)) for _ in "ab")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "160x90", "-r", "10", "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(f)],
                   input=b"".join(x.tobytes() for x in [old] + [new] * 12), check=True, timeout=60)
    F.finish(str(f))
    g = F._frames(f, 160, 90, "gray")
    assert len(g) == 13 and np.abs(g[0] - g[1]).mean() < 5


def test_k86_a_black_strip_above_a_plain_sky_is_found(tmp_path):
    from whatifs import filefix as F
    f = tmp_path / "s.mp4"
    _ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=10:d=2", "-vf", "drawbox=0:0:320:90:color=0x80B0E0:t=fill,drawbox=0:0:320:4:black:fill", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", str(f))
    assert F.strips(str(f))[1] >= 4


def test_k86_more_than_60_pieces_are_never_copied_with_other_headers(tmp_path, monkeypatch):
    import subprocess
    from whatifs import filefix as F, comicstage as CG
    def piece(name, size):
        p = tmp_path / name
        _ff("-f", "lavfi", "-i", f"testsrc2=s={size}:r=60", "-frames:v", "3", *CG.code_words(60), str(p))
        return str(p)
    a, b = piece("a.mp4", "320x180"), piece("b.mp4", "160x90")
    paths = [a] * 60 + [b]; lst = tmp_path / "l.txt"; lst.write_text("".join(f"file '{p}'\n" for p in paths))
    said = []; monkeypatch.setattr(F, "log", lambda text, *a, **k: said.append(text))
    F.join(paths, str(tmp_path / "o.mp4"), str(lst))
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=width", "-of", "csv=p=0", str(tmp_path / "o.mp4")], capture_output=True, text=True, check=True, timeout=60)
    got = [x.strip(",") for x in r.stdout.split()]
    assert set(got) == {"320"} and len(got) == 183 and not [x for x in said if "joined as before" in x], said


def test_k86_a_loop_9_db_softer_at_its_end_ends_within_1_db(tmp_path):
    import numpy as np
    from whatifs import filefix as F
    f = tmp_path / "l.mp4"
    _ff("-f", "lavfi", "-i", "testsrc2=s=160x90:r=10:d=3", "-f", "lavfi", "-i", "aevalsrc='(random(0)-0.5)*if(lt(t\\,2.5)\\,0.3\\,0.106)':d=3:s=48000", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(f))
    gap = lambda: (lambda y: F.db(y[-F.RATE // 10:]) - F.db(y[:F.RATE // 10]))(F._sound(str(f)))
    assert gap() < -6
    F.finish(str(f), loops=True)
    assert abs(gap()) <= 1.0 and np.abs(F._sound(str(f))).max() <= 1.0


# ------------------------------------------------------------------ AG5
R = 48000


def _tone(path, seconds, hole):
    import numpy as np, soundfile as sf
    t = np.arange(seconds * R) / R; x = 0.2 * np.sin(2 * np.pi * 220 * t); x[hole[0] * R:hole[1] * R] = 0.0
    sf.write(path, x, R)
    return path


def _said(words, a, b): return [{"line": 0, "who": "hero", "text": words, "start": a, "end": b, "words": [{"w": words, "s": a, "e": b}]}]


def test_ag5_the_bed_of_the_end_covers_no_silence_in_front_of_it(tmp_path):
    import numpy as np, soundfile as sf
    from whatifs import comiccheck as CC, scenecut as SC
    p = _tone(str(tmp_path / "mix.wav"), 8, (3, 4)); said = _said("Then there was silence.", 1.0, 2.5)
    row = {"kind": "scene", "place": "forest", "set": ""}; script = {"rows": [row], "lines": [{"say": said[0]["text"]}]}; voice = {"clock": {"words": [], "lines": []}, "units": said}; c = {"s": 0, "t0": 0.0, "t1": 8.0, "i": 0, "j": 0}
    faded = SC.end_fade(p, said, script, voice, c); SC.end_bed(p, said, script, voice, c, "S1", faded=faded)      # _finish's order
    CC.fill_holes(p, script, voice["clock"], rows=[row], spans=[(0, 200)], units=said, quiet=[(3.0, 4.0)], seed="S1", fps=25, least_s=CC.SHORT_HOLE_S)      # announced AND ordered
    assert np.max(np.abs(sf.read(p)[0][int(3.2 * R):int(3.8 * R)])) < 1e-3


def test_ag5_keep_quiet_protects_the_silence_after_it_and_no_other(tmp_path):
    from whatifs import comiccheck as CC
    p = _tone(str(tmp_path / "mix.wav"), 30, (20, 23)); row = {"kind": "scene", "place": "forest", "set": ""}
    got = CC.fill_holes(p, {"rows": [row]}, {"words": [], "lines": []}, rows=[row], spans=[(0, 750)], units=_said("Keep quiet!", 1.0, 2.0), seed="L")
    assert len(got) == 1, got


def test_ag5_the_cover_never_says_the_story_s_last_line_when_a_teaser_follows():
    from whatifs import filmteaser as TEASE, scenecut as SC
    u = lambda k, who, text, a, b: {"line": k, "who": who, "text": text, "start": a, "end": b, "words": [{"w": text, "s": a, "e": b}]}
    story = [u(0, "hero", "Wait here.", 0.5, 1.5), u(1, "other", "It was me.", 27.0, 28.5)]
    voice = {"units": [u(2, "other", "Who winds the clock?", 100.0, 102.0)]}
    teaser = TEASE.unit({"line": 2, "t0": 100.0}, voice, {"lines": [{}, {}, {"say": "Who winds the clock?"}]}, 30.0)
    assert SC.spoken_cover([*story, teaser], hero=("hero",), at=27.5) == "Wait here."


@pytest.mark.parametrize("loud, fault", [(-14.2, ""), (None, ""), (-21.0, "it is -21 LUFS loud"), (-8.0, "it is -8 LUFS loud")])
def test_metas_own_file_passes_the_same_loudness_as_the_master(monkeypatch, loud, fault):
    from whatifs import scenecut as SC, shortab as AB, storyrun as STR
    monkeypatch.setattr(AB, "loudness", lambda path: (loud, -1.5)); monkeypatch.setattr(STR, "seen", lambda made, text, ep: ("", "")); monkeypatch.setattr(SC, "_shape", lambda path: f"{SC.SIZE[0]},{SC.SIZE[1]}")
    assert SC._meta_fault("x_meta.mp4", "a line", "SH1") == fault
