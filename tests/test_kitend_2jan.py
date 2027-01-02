"""2 Jan 2027: a film of our own 3D kit ends as a painted one does: its last shot lives on after the last word, the music goes, and the small closing lines and the joke with Subscribe stand over the picture."""
import copy, inspect, json, subprocess
import cv2, numpy as np
from whatifs import comiccheck as CC, comicfilm as CF, kit3d as KT, loudcover as LC, paintfilm as PF, stagejob as SJ
from tests.test_kit3d_2jan import V, _kitfilm

LAST = max(float(w["t1"]) for w in V["clock"]["words"])


def _told(**paper): return dict(_kitfilm(), paper={"sub_ask": "Subscribe, or the kettle tells him", "next_film": "The Man Who Sold the Sea", **paper})


def test_its_last_shot_goes_on_six_seconds_after_the_last_word_and_no_other_piece_changes():
    s = _told(); s["kit3d"] = json.loads(json.dumps(s["kit3d"])); before = KT.pieces(s, V); to = KT.lives_on(s, V); assert LAST + 6.0 <= to and PF.whole(s, V)["seconds"] == to > V["seconds"]
    got = KT.pieces(s, V); assert got[-1]["to"] == round(to * KT.FPS) and [q["name"] for q in got[:-1]] == [q["name"] for q in before[:-1]] and got[-1]["name"] != before[-1]["name"]
    assert KT.lives_on(s, dict(V, clock={"words": [{"w": "x", "t0": 0, "t1": 1.0}]})) == to      # made once
    assert KT.pieces(_kitfilm(), V)[-1]["to"] == round(V["seconds"] * KT.FPS) and KT.lives_on({"painted": None}, V) == 0.0      # one begun before ends as it was begun
    assert KT.closed(s["kit3d"], PF.whole(s, V))["shots"][-1]["to"].startswith("+") and "KT.lives_on(script, v)" in inspect.getsource(CF.make) and "PF.whole(script, v)" in inspect.getsource(KT.part)


def test_the_closing_lines_stand_after_the_last_word_alone_one_behind_the_other():
    s = _told(); s["kit3d"] = json.loads(json.dumps(s["kit3d"])); assert not [q for q in KT.writing(s, V) if q[1] == PF.SUB_BOX]; to = KT.lives_on(s, V); W = [q for q in KT.writing(s, V) if q[1] == PF.SUB_BOX]
    assert [q[0] for q in W] == ["Subscribe, or the kettle tells him", "Watch next: The Man Who Sold the Sea"] and W[0][2] >= LAST and W[0][3] == W[1][2] and abs(W[1][3] - to) < 1e-6
    assert CC._letters_stand(s, V["clock"], [], [], 30, to - 1, to) and not CC._letters_stand(s, V["clock"], [], [], 30, 1.0, 2.0)


def test_the_words_are_seen_on_the_piece_and_only_while_they_stand(tmp_path, monkeypatch):
    f = str(tmp_path / "kscene000_a.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x406080:s=1920x1080:r=30", "-frames:v", "60", "-pix_fmt", "yuv420p", f], check=True)
    seg = {"from": 300, "to": 360, "frames": 60, "name": "kscene000_a.mp4"}; said = [("Subscribe, or the kettle tells him", PF.SUB_BOX, 11.0, 12.0), ("far away", PF.SUB_BOX, 20.0, 21.0)]; out = KT.written(f, seg, said)
    assert out != f and SJ._shape(out) == (1920, 1080, 60); c = cv2.VideoCapture(out); P = [c.read()[1] for _ in range(60)]; c.release(); x0, y0, x1, y1 = (int(a * b) for a, b in zip(PF.SUB_BOX, (1920, 1080, 1920, 1080)))
    P = [p[..., 1].astype(float) for p in P]      # one colour: the blue ground is flat in it
    inside = [float(np.std(p[y0:y1, x0:x1])) for p in P]; assert max(inside[:29]) < 5 and min(inside[32:]) > 20 and float(np.std(P[45][:y0 - 10])) < 5
    assert KT.written(f, dict(seg, **{"from": 0, "to": 60}), said) == f      # nothing stands there: the piece as it is
    monkeypatch.setattr(KT.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError("no ffmpeg"))); assert KT.written(f, seg, said) == f      # never a stop


def test_its_covers_maker_gets_a_near_shot_of_the_one_it_is_about(tmp_path, monkeypatch):
    s = copy.deepcopy(_told()); shots = s["kit3d"]["shots"]; shots[1]["cam"] = {"size": "full"}; shots[4]["cam"] = {"size": "face", "on": "ann"}; shots[2]["cam"] = {"size": "eyes", "on": "ben"}; asked = []
    for n in ("film.mp4", "voice.json"): (tmp_path / n).write_text(json.dumps(V))
    monkeypatch.setattr(KT.subprocess, "run", lambda cmd, **k: asked.append(float(cmd[cmd.index("-ss") + 1])) or open(cmd[-1], "w").write("x")); got = LC._ref({"id": "SC1"}, s, str(tmp_path))
    Q = KT.timed(s["kit3d"], KT.words_of(V), V["seconds"])[0]; assert got.endswith("loud_ref.jpg") and len(asked) == 1 and Q[4]["a"] <= asked[0] < Q[4]["b"]      # ann stands in the most shots
    for q in shots: q["cam"] = {"size": "wide"}
    assert KT.face_still(s, str(tmp_path), str(tmp_path / "other.jpg")) is None      # no near shot of her: the older way


def test_it_gets_two_more_titles_as_a_painted_film_does(setting, monkeypatch):
    from whatifs import comicidea as CI, governor as G
    setting("MORE_TITLES_ON", "TRUE"); monkeypatch.setattr(CF, "_optional", lambda *a, **k: True); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(CF, "_keep", lambda p: None); monkeypatch.setattr(CF, "_cover_said", lambda *a: "")
    monkeypatch.setattr(CI, "more_titles", lambda *a, **k: ["One", "Two"]); assert CF._more_titles({"id": "SC1", "title": "T"}, _told(), "x") == ["One", "Two"]
    assert CF._more_titles({"id": "SC2", "title": "T"}, dict(_told(), kit3d=None, drawer="stage"), "x") == []
