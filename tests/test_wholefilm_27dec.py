"""What the first whole film of the stage showed (27 Dec 2026): the slow push goes where the picture would stand dead, never into a moment typed by hand; the check of the finished film knows such a moment and reads large words. See docs/CURRENT/SYSTEM.md."""
import numpy as np
from whatifs import comiccheck as CC, comicshots as CS, comicstage as CG, stagerows as SR
from tests.test_comicstage import clock, row
from tests.test_stagecheck import N, picture, make, rec, row as srow, small, texts      # noqa: F401 (small: the short film's own bounds)


def many(n=30): return [row(i, "kitchen" if i // 5 % 2 else "street") for i in range(n)], clock(n)


def test_a_moment_typed_by_hand_takes_no_push_from_the_others():
    rows, c = many(); hand = [dict(r, own="strap") if 5 <= i < 15 else r for i, r in enumerate(rows)]
    got = CG.pushes(hand, c); assert not set(range(5, 15)) & set(got) and 0.5 <= len(got) / 20 <= 2 / 3 and CG.pushed_share(hand, c) == len(got) / 20


def test_a_thing_alone_is_always_pushed_in_on_for_as_long_as_it_is_seen_with_words_too():
    rows, c = many(); alone = dict(who=[], beats=[])
    for i in (3, 4, 9, 10): rows[i] = dict(rows[i], **alone, things=[{"what": "note", "at": "left", "state": "", "text": "NO" if i > 5 else ""}])
    got = CG.pushes(rows, c); assert all(got[i] == (i * 50, i * 50 + 50) for i in (3, 4, 9, 10)) and 0.5 <= len(got) / 30 <= 2 / 3


def test_where_everybody_only_stands_the_camera_moves():
    rows, c = many(); calm = lambda r: dict(r, who=[dict(p, action="idle", to_spot=None) for p in r["who"]])
    for i in (3, 4, 9, 10): rows[i] = calm(rows[i]); c["lines"][i]["who"] = ""
    assert {3, 4, 9, 10} <= set(CG.pushes(rows, c))


def test_no_picture_stands_longer_than_a_second_after_its_push():
    rows, c = many(4)
    for w in c["words"]: w["t0"] *= 2; w["t1"] *= 2      # shots of four seconds
    got = CG.pushes(rows, c); assert got and all(i * 100 + 100 - b <= SR.PUSH_STAND_S * SR.FPS for i, (_a, b) in got.items())
    assert CG.push_size(25) == SR.PUSH_RATE * 25 and CG.push_size(25) < CG.push_size(75) < SR.PUSH_RATE * 75


def test_a_picture_in_which_nobody_acts_is_pushed_in_on_to_its_end():
    """The second whole film: the push stopped a second before the end of each shot, and twelve pictures froze for 0.9 to 1.0 s (the limit is 0.8)."""
    rows, c = many(8)
    for w in c["words"]: w["t0"] *= 2; w["t1"] *= 2
    rows[3] = dict(rows[3], who=[dict(p, action="idle", to_spot=None) for p in rows[3]["who"]]); c["lines"][3]["who"] = ""
    got = CG.pushes(rows, c); sp = CS.spans(rows, c, SR.FPS); assert all(sp[i][1] - b <= 0.8 * SR.FPS for i, (_a, b) in got.items())
    assert got[3][1] == sp[3][1]


def hand_film(tmp_path, own):
    """One shot, then a moment of three lines without a cut in it, the second of them five seconds long and still in the drawer's note."""
    r = rec([srow(i) for i in range(4)]); w = r["clock"]["words"]
    for k in range(4, 8): w[k]["t0"] += 3.0; w[k]["t1"] += 3.0
    w[3]["t1"] += 3.0; r["seconds"] = 11.0; r["life"]["2"] = 0.0; r["inside"]["2"] = {"hero": 0.5}
    if own: r["rows"] = [r["rows"][0]] + [dict(x, own="strap") for x in r["rows"][1:]]
    return CC.code_faults(make(tmp_path / f"{own}.mp4", [picture(k if k < N else N + (k - N) % N) for k in range(11 * 25)]), r)[0]


def test_the_check_knows_a_moment_typed_by_hand(tmp_path):
    said = lambda out: [x for x in texts(out) if any(k in x for k in ("not drawn", "the shot runs", "nobody moves", "inside the picture"))]
    assert len(said(hand_film(tmp_path, False))) >= 4 and said(hand_film(tmp_path, True)) == []


def test_words_as_large_as_a_card_writes_them_are_read(monkeypatch):
    from PIL import Image, ImageDraw
    from whatifs import drawn as DR
    im = Image.new("RGB", (1920, 1080), (45, 110, 115)); ImageDraw.Draw(im).text((960, 60), "222", font=DR.font(465), fill=(255, 245, 225)); monkeypatch.setattr(CC, "_frame_at", lambda path, t: np.asarray(im)[:, :, ::-1].copy())
    r = rec([srow(0, kind="insert", insert={"what": "number", "text": "222 km/h", "with": "dial"}), srow(1)]); r["texts"] = {"0": {"text": "222 km/h", "px": 465}}
    assert not [f for _t, _i, f in CC.insert_faults("x", r["rows"], r["clock"], r["texts"]) if "cannot be read" in f]


def test_the_finished_sound_is_as_loud_as_every_other_film_of_ours(tmp_path, setting):
    """The practice film came out at -19.4 LUFS: this road alone laid the voice over the bed and brought it to no loudness, and the check holds a film under -17.5. A blow far louder than the voice must not keep it quiet."""
    import subprocess, numpy as np, soundfile as sf
    from whatifs import comicfilm as CF, core, shortab as AB
    for k in ("SHORT_LUFS", "SHORT_TRUE_PEAK_DB", "SHORT_END_WITHIN_DB"): setting(k, core.DEFAULTS[k][0])
    r = 48000; n = 8 * r; t = np.arange(n) / r; v = 0.06 * np.sin(2 * np.pi * 220 * t) * (np.sin(2 * np.pi * 1.5 * t) > -0.3); v[:900] += 0.8 * np.hanning(900) * np.sin(2 * np.pi * 900 * t[:900])
    sf.write(tmp_path / "voice.wav", v.astype(np.float32), r)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=25:d=8", str(tmp_path / "silent.mp4")], check=True)
    clock = {"words": [{"w": f"w{k}", "t0": round(0.5 * k, 3), "t1": round(0.5 * k + 0.4, 3)} for k in range(16)], "lines": [{"first": 0, "last": 15, "who": ""}]}
    rows = [{"line": 0, "word": 0, "kind": "pair", "who": [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}], "move": "", "sound": ""}]
    got = CF.sound({"id": "SC1"}, {"rows": rows, "plan": {}}, {"clock": clock, "seconds": 8.0, "units": [{"line": 0, "start": 0.0, "end": 7.9, "words": clock["words"]}]}, str(tmp_path))
    lu, pk = AB.loudness(got["path"]); assert -17.5 <= lu <= -11.5 and pk <= -0.5 and got["missed"] == [], (lu, pk, got["missed"])


def test_two_together_in_the_narrow_bus_are_not_seen_from_the_floor():
    """The practice film's bus: two who stand beside each other were taken from so near that the camera looked 33 degrees up: a ceiling, and two faces cut by the lower edge."""
    from tests.test_stageshot import js
    bus = {"front": {"p": [4.85, 1.95, 0.15], "look": [-5, 1.25, 0], "fov": 58}, "left": {"p": [-5.0, 2.08, -0.3], "look": [4.5, 1.15, 0.45], "fov": 56}, "right": {"p": [4.3, 1.7, 0.75], "look": [-4, 1.2, -0.55], "fov": 56}}
    shots = [{"cam": {"view": v, "on": "all", "size": z, "move": "still"}, "people": {"a": {"x": 1.6, "z": 0.0, "look": -1.14}, "b": {"x": 0.62, "z": 0.45, "look": 2.0}}, "things": {}, "say": ["a"]} for v in bus for z in ("waist", "whole")]
    got = js("D.L.map(s => { const c = S.camera(s.cam, D.V, s.people, {}, 16/9, 0, null, S.picks([s], D.V, 16/9)[0]); return [s.cam.view + s.cam.size, Math.atan2(c.look[1] - c.p[1], Math.hypot(c.look[0] - c.p[0], c.look[2] - c.p[2])) * 57.3, S.headBox(c, s.people.a, 16/9), S.headBox(c, s.people.b, 16/9)]; })", L=shots, V=bus)
    for name, up, a, b in got: assert up <= 15 and a and b and min(a[2], b[2]) > 0.05 and min(a[0], b[0]) > 0 and max(a[1], b[1]) < 1, (name, round(up), a, b)


def test_a_leaning_card_is_read_at_the_size_the_drawer_noted_not_at_small_print_below(monkeypatch):
    f = np.full((1080, 1920), 240, np.uint8)
    for px, turn, x, y in ((235, 1.5, 560, 250), (26, 0, 1200, 960)):      # the card's word leans; the same word stands small near the lower edge
        t = CC._turned(CC._drawn("WINDOW", px), turn); f[y:y + t.shape[0], x:x + t.shape[1]] = np.minimum(f[y:y + t.shape[0], x:x + t.shape[1]], t)
    monkeypatch.setattr(CC, "_frame_at", lambda path, t: np.dstack([f] * 3))
    rows = [{"line": 0, "word": 0, "kind": "insert", "insert": {"what": "note", "text": "WINDOW TABLE", "with": ""}}]
    monkeypatch.setattr(CC, "_spans", lambda rows, clock: [(0, 50)])
    assert CC.insert_faults("x", rows, None, {"0": {"text": "WINDOW TABLE", "px": 235}}) == []
