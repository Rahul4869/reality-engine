"""The bait clip: one 3:4 teaser from a finished long film, posted once to Instagram and Facebook."""
import copy, datetime as dt, json, os, subprocess

import pytest
from PIL import Image, ImageChops, ImageStat
from whatifs import baitclip as BC, core, publish as PUB, release as REL, setfilm as SF

NOW = dt.datetime(2026, 12, 26, 14, 0, tzinfo=dt.timezone.utc)
STRIDE, SAY_S = 2.0, 1.7


def film(n=30, deeds=(10, 14), peak_at=29.0, answer=20, find=None, title="What if your kettle could fly?"):
    say = [f"Then the kettle moves a little on the table {i}." for i in range(n)]
    say[0] = title
    lines = [{"say": s, "who": "Ana" if i % 2 == 0 else "Ben", "place": "kitchen" if i < 20 else "roof",
              "answer": i == answer, **({"find": "the key is under the cup"} if i == find else {})} for i, s in enumerate(say)]
    words, clock_lines, units = [], [], []
    for i, s in enumerate(say):
        a = i * STRIDE; w = s.split(); d = SAY_S / len(w); first = len(words)
        got = [{"w": x, "s": round(a + k * d, 3), "e": round(a + (k + 1) * d, 3)} for k, x in enumerate(w)]
        words += [{"w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]
        clock_lines.append({"first": first, "last": len(words) - 1, "who": "Ana" if i % 2 == 0 else "Ben"})
        units.append({"line": i, "start": got[0]["s"], "end": got[-1]["e"], "words": got})
    rows = [{"line": i, "word": 0, "kind": "pair", "place": lines[i]["place"], "set": lines[i]["place"],
             "move": "freeze", "camera": {"size": "whole", "on": "all", "move": "still"},
             "who": [{"person": "Ana", "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0},
                     {"person": "Ben", "pose": "stand", "face": "calm", "at": [0.6, 0.9], "scale": 1.0}],
             "sound": "", "words": ""} for i in range(n)]
    for i in deeds:
        rows[i]["move"] = "jump"
        rows[i]["who"][0]["pose"] = "jump"
    if isinstance(peak_at, (list, tuple)):
        for i in peak_at:
            lines[i]["climax"] = True
    clock = {"words": words, "lines": clock_lines}
    script = {"title": title, "lines": lines, "rows": rows, "clock": clock, "seconds": n * STRIDE,
              "paper": {"title": title, "dare": {"claim": "A kettle that pours itself all over the kitchen table",
                                                 "ask": "Would you drink it?"}}}
    if peak_at is not None:
        script["viewer_strongest"] = [peak_at]
    voice = {"clock": clock, "seconds": n * STRIDE, "units": units}
    return script, voice


def at(i): return i * STRIDE


def test_pick_opens_on_a_deed_carries_the_peak_and_stops_before_the_answer_without_cutting_a_word():
    script, voice = film()
    c = BC.pick(script, voice)
    assert c and 14.0 <= c["seconds"] <= 22.0
    assert at(10) - 0.4 <= c["t0"] <= at(10) + 0.4
    assert c["peak_at"] == pytest.approx(29.0) and c["t0"] <= 29.0 < c["t1"]
    assert c["t1"] <= at(20)
    for w in voice["clock"]["words"]:
        assert not (w["t0"] + 1e-4 < c["t0"] < w["t1"] - 1e-4)
        assert not (w["t0"] + 1e-4 < c["t1"] < w["t1"] - 1e-4)
    assert BC.pick(copy.deepcopy(script), voice) == c
    assert c["sound_end"] == pytest.approx(c["freeze"] + 0.25)


def test_pick_returns_none_without_a_deed_or_when_the_highest_moment_is_in_the_last_fifth():
    script, voice = film(deeds=(), peak_at=None)
    assert BC.pick(script, voice) is None
    script, voice = film(peak_at=55.0)
    assert BC.pick(script, voice) is None


def test_pick_keeps_the_hidden_thing_and_the_answer_out_of_the_piece():
    script, voice = film(find=18)
    c = BC.pick(script, voice)
    assert c and 14.0 <= c["seconds"] <= 22.0 and c["t1"] <= at(18)


def test_pick_never_takes_a_line_of_the_films_last_place():
    script, voice = film(answer=27)
    for i, l in enumerate(script["lines"]): l["place"] = "kitchen" if i < 17 else "roof"      # the last place begins at line 17, the answer later
    c = BC.pick(script, voice)
    assert c is None or c["t1"] <= at(17)
    for l in script["lines"]: l["place"] = "kitchen"
    wide = BC.pick(script, voice)
    assert wide and wide["t1"] > at(17)


def test_claim_has_a_readable_word_in_yellow_and_fits_the_width_in_two_or_three_lines(tmp_path):
    claim = "A kettle that pours itself over the kitchen table by noon"
    rows = BC.claim_rows(claim)
    assert 2 <= len(rows) <= 3
    assert all(r["width"] <= 960 and r["height"] >= 78 for r in rows)
    assert all(60.0 <= r["x"] and r["x"] + r["width"] <= 1020.0 for r in rows)
    yellow = [w for r in rows for w in r["words"] if w["yellow"]]
    assert len(yellow) == 1 and yellow[0]["text"].lower() in claim.lower() and len(yellow[0]["text"]) >= 5
    p = str(tmp_path / "claim.png")
    BC._overlay(claim, p)
    box = Image.open(p).getchannel("A").getbbox()
    assert box and box[0] >= 60 and box[2] <= 1020


def test_focus_window_follows_actors_at_cuts_and_stands_still_inside_a_shot():
    painted = {"fields": {"ana": {"pic": "ana.png", "points": {"eyes": {"left": {"upper": [0.44, 0.34]}, "right": {"upper": [0.56, 0.34]}}}}},
              "shots": [
                  {"n": 1, "secs": 5.0, "layers": [{"place": "yard"}, {"alive": "ana", "at": "left"}], "camera": "push"},
                  {"n": 2, "secs": 5.0, "layers": [{"place": "yard"}, {"alive": "ana", "at": "right"}], "camera": "push"},
                  {"n": 3, "secs": 5.0, "layers": [{"place": "yard"}, {"alive": "ana", "at": "left"}, {"alive": "ana", "at": "right"}], "camera": "push"}],
              "plans": [
                  {"w": 1920, "h": 1080, "secs": 5.0, "layers": [{"pic": "yard.png"}, {"pic": "ana.png", "shift": [-0.18, 0.0]}]},
                  {"w": 1920, "h": 1080, "secs": 5.0, "layers": [{"pic": "yard.png"}, {"pic": "ana.png", "shift": [0.18, 0.0]}]},
                  {"w": 1920, "h": 1080, "secs": 5.0, "layers": [{"pic": "yard.png"}, {"pic": "ana.png", "shift": [-0.18, 0.0]}, {"pic": "ana.png", "shift": [0.18, 0.0]}]}]}
    script = {"lines": [{"say": "x"} for _ in range(3)], "painted": painted}
    voice = {"clock": {"words": [{"w": "x", "t0": 0, "t1": 1}], "lines": [{"first": 0, "last": 0}]}, "seconds": 15.0}
    w = BC.focus_windows(script, voice, 1.0, 14.0)
    assert len(w) == 3
    assert w[0][0] == pytest.approx(1.0) and w[0][1] == pytest.approx(5.0) and w[0][2] < 0.45
    assert w[1][1] == pytest.approx(10.0) and w[1][2] > 0.55
    assert w[2][2] == pytest.approx(0.5, abs=0.03)


def _src(path, w=640, h=360, sec=16, fps=25):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=size={w}x{h}:rate={fps}:duration={sec}",
                    "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={sec}", "-shortest", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)], check=True, timeout=120)
    return path


def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate,duration:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_render_is_1080x1920_own_fps_with_sound_and_a_frozen_end_card(tmp_path):
    src = _src(tmp_path / "film.mp4"); out = str(tmp_path / "bait.mp4")
    script, voice = film(deeds=(10, 14))
    c = BC.pick(script, voice)
    c = dict(c, t0=1.0, t1=15.0, seconds=14.0, freeze=14.4, sound_end=14.65)
    BC.render(src, out, c, script=script, voice=voice, text="A kettle that pours itself all over the kitchen table")
    j = _probe(out); v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = [s for s in j["streams"] if s["codec_type"] == "audio"]
    assert (v["width"], v["height"]) == (1080, 1920) and a
    n, d = (int(x) for x in v["avg_frame_rate"].split("/")); assert n / d == pytest.approx(25, abs=0.05)
    assert float(j["format"]["duration"]) == pytest.approx(14.0, abs=0.25)
    f1, f2 = tmp_path / "f1.png", tmp_path / "f2.png"
    for t, p in ((13.5, f1), (13.9, f2)):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", out, "-frames:v", "1", str(p)], check=True)
    im1, im2 = Image.open(f1).convert("RGB"), Image.open(f2).convert("RGB")
    d = ImageChops.difference(im1.crop((0, 340, 1080, 1760)), im2.crop((0, 340, 1080, 1760)))
    assert sum(ImageStat.Stat(d).mean) < 0.2


def _seed_film(fid="BAIT1"):
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(hours=3)), "id": fid, "kind": SF.KIND, "format": "comic",
                                      "title": "What if your kettle could fly?", "yt_id": "vid" + fid, "status": "POSTED", "file": ""}])
    core.store().append("Release_Sheet", [{"ts": core.iso(NOW - dt.timedelta(hours=24)), "id": "OLD", "platform": "youtube", "kind": "bait",
                                            "native_id": "v", "state": REL.DONE, "sent": json.dumps({"at": core.iso(NOW - dt.timedelta(hours=24))})}])
    return fid


def test_post_is_off_by_default_once_at_an_et_slot_and_never_on_a_reel_day(monkeypatch, tmp_path):
    from whatifs import publicdoor as DOOR
    fid = _seed_film(); baked = _src(tmp_path / "baked.mp4", 360, 640, 14, 25)
    monkeypatch.setattr(BC, "_ensure_clip", lambda *a, **k: (baked, {"t0": 0, "t1": 14, "seconds": 14}, {"title": "What if your kettle could fly?", "paper": {"dare": {"ask": "Would you drink it?"}}}, "cap"))
    calls = []
    monkeypatch.setattr(PUB, "ig_reel", lambda *a, **k: calls.append(("ig", a, k)) or "IG1")
    monkeypatch.setattr(PUB, "fb_reel", lambda *a, **k: calls.append(("fb", a, k)) or "FB1")
    assert BC.on() is False and BC.run(fid, NOW)["skipped"] == "off"
    core.set_setting(BC.SETTING, "TRUE")
    def may(fid_, road, *a, **k):
        return (True, "the long film is public") if road == "R12" else DOOR.may_go_public(fid_, road, *a, **k)
    monkeypatch.setattr(DOOR, "may_go_public", may)
    assert BC.post(fid, NOW - dt.timedelta(hours=2))["waiting"] and calls == []
    assert BC.post(fid, NOW)["ok"] and [x[0] for x in calls] == ["ig", "fb"]
    cap = calls[0][1][1]; assert BC.FILM_LINE in cap and "http" not in cap.lower() and "Would you drink it?" in cap
    assert calls[1][1][1] == cap and BC.post(fid, NOW)["skipped"] == "already posted" and len(calls) == 2
    assert not BC.at_slot(dt.datetime(2026, 12, 26, 13, 30, tzinfo=dt.timezone.utc))
    assert BC.at_slot(dt.datetime(2026, 12, 26, 14, 30, tzinfo=dt.timezone.utc))
    REL._save("OTHER", "instagram", NOW - dt.timedelta(hours=1), kind="short", native_id="ig0", state=REL.DONE,
              sent={"at": core.iso(NOW - dt.timedelta(hours=1))})
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(hours=3)), "id": "BAIT2", "kind": SF.KIND, "format": "comic",
                                      "title": "What if your kettle could fly?", "yt_id": "vidBAIT2", "status": "POSTED", "file": ""}])
    assert BC.day_taken(NOW, fid) and BC.post("BAIT2", NOW, force=False)["waiting"]


def test_nothing_is_cut_or_posted_before_the_long_film_is_public(monkeypatch):
    from whatifs import publicdoor as DOOR
    core.set_setting(BC.SETTING, "TRUE")
    fid = "BAITFUTURE"
    core.store().append("Specials", [{"ts": core.iso(NOW + dt.timedelta(hours=1)), "id": fid, "kind": SF.KIND, "format": "comic",
                                      "title": "What if your kettle could fly?", "yt_id": "vidFUTURE", "status": "POSTED", "file": ""}])
    monkeypatch.setattr(BC, "_ensure_clip", lambda *a, **k: (_ for _ in ()).throw(AssertionError("cut before public")))
    assert BC.post(fid, NOW)["waiting"]
    assert DOOR.may_go_public(fid, "R12", kind="bait", now=NOW)[0] is False


def test_caption_ask_title_and_where_the_whole_film_is_without_a_link():
    script, _v = film()
    script["paper"]["dare"] = {"claim": "A kettle that pours itself", "ask": "Would you drink it?"}
    assert BC.text_for({}, script) == "A kettle that pours itself"
    cap = BC.caption({}, script)
    assert cap.splitlines() == ["Would you drink it?", script["title"], BC.FILM_LINE]
    assert "http" not in cap and "youtu.be" not in cap.lower()
