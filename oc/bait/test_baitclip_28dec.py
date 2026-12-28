"""The bait clip (whatifs/baitclip.py): one upright piece from a finished long film, cut by its paper, posted once to Instagram and Facebook."""
import datetime as dt, json, os, subprocess

import pytest
from whatifs import baitclip as BC, core, publish as PUB, release as REL, setfilm as SF, storyshort as ST

NOW = dt.datetime(2026, 12, 26, 14, 0, tzinfo=dt.timezone.utc)
LID = "SC20261226090000"
LINE_S, GAP = 3.6, 0.4


def film(n=24, answer=22, moments=(), places=None, deeds=(), peaks=(), title="What if your kettle could fly?"):
    place = places or (lambda i: "kitchen" if i < 8 else "garden" if i < 20 else "roof")
    say = [f"Then the kettle moves a little on the table {i}." for i in range(n)]
    say[0] = title
    lines = [{"say": s, "who": "", "place": place(i), "answer": i == answer} for i, s in enumerate(say)]
    words, ls, us = [], [], []
    for i, s in enumerate(say):
        a = i * (LINE_S + GAP); w = s.split(); d = LINE_S / len(w); first = len(words)
        got = [{"w": x, "s": round(a + k * d, 3), "e": round(a + (k + 1) * d, 3)} for k, x in enumerate(w)]
        words += [{"w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]
        ls.append({"first": first, "last": len(words) - 1, "who": "NAR"})
        us.append({"line": i, "who": "NAR", "start": got[0]["s"], "end": got[-1]["e"], "words": got})
    rows = [{"line": i, "word": 0, "kind": "scene", "place": place(i), "set": place(i), "camera": {"size": "waist", "on": "all", "move": "still"},
             "who": [{"person": "TOM", "action": "talk", "face": "calm", "at": "a"}, {"person": "ANN", "action": "listen", "face": "calm", "at": "b"}]} for i in range(n)]
    for i in deeds:
        rows[i]["who"][0]["action"] = "jump"
    for i in peaks:
        lines[i]["peak"] = True
    paper = {"moments": list(moments), "title": title}
    script = {"title": title, "lines": lines, "rows": rows, "paper": paper, "plan": {}, "drawer": "stage"}
    voice = {"seconds": words[-1]["t1"], "units": us, "clock": {"words": words, "lines": ls}}
    return script, voice


def at(script, i): return i * (LINE_S + GAP)


def test_the_piece_is_14_to_22_s_starts_in_a_deed_and_ends_before_the_answer_and_last_scene():
    script, voice = film(deeds=[10, 14], peaks=[14])
    c = BC.pick(script, voice)
    assert c and 14.0 <= c["seconds"] <= 22.0
    assert c["t0"] == pytest.approx(at(script, 14)) or c["t0"] >= at(script, 10)
    assert script["lines"][c["deed"]]["place"] != "roof"
    assert script["lines"][c["peak"]]["place"] == "garden"
    assert c["t0"] <= c["peak_at"] and c["peak_pos"] <= 0.8
    assert c["t1"] <= at(script, 22) - 0.3 and c["t1"] < at(script, 20)
    words = voice["clock"]["words"]
    assert not any(w["t0"] + 1e-4 < c["t1"] < w["t1"] - 1e-4 for w in words)
    assert BC.pick(json.loads(json.dumps(script)), voice) == c


def test_the_loudest_hit_with_a_deed_breaks_a_tie_when_no_peak_is_marked_and_no_deed_is_none():
    script, voice = film(deeds=[10, 14])
    script["sounds"] = {"hits": [{"at": at(script, 10) + 0.4, "peak": 0.2}, {"at": at(script, 14) + 0.4, "peak": 0.9}]}
    c = BC.pick(script, voice)
    assert c and c["t0"] <= at(script, 14) < c["t1"] and c["t1"] <= at(script, 22) - 0.3
    script, voice = film()
    assert BC.pick(script, voice) is None


def test_a_title_or_fade_is_never_the_start_and_a_marked_moment_can_be_the_deed():
    script, voice = film()
    script["lines"][0]["title"] = True; script["lines"][0]["deed"] = True
    assert BC.pick(script, voice) is None
    script, voice = film(moments=[{"line": 12, "build": [{"from": 0, "to": 1}]}])
    c = BC.pick(script, voice)
    assert c and c["t0"] <= at(script, 12) < c["t1"]


def test_the_paper_names_the_focus_and_the_burned_line_stays_in_the_reel_safe_place(tmp_path):
    from PIL import Image
    from whatifs import clickrules as CK
    script, voice = film(deeds=[14], peaks=[14])
    script["focus"] = 0.25
    c = BC.pick(script, voice)
    assert c and c["focus"] == pytest.approx(0.25)
    p = str(tmp_path / "line.png")
    BC._overlay("A kettle that pours itself", p)
    box = Image.open(p).getchannel("A").getbbox()
    assert box and box[0] >= 120 and box[2] <= 1080 - 120
    assert box[1] >= CK.UPRIGHT_BAND[0] and box[3] <= CK.UPRIGHT_BAND[1]


def test_the_claim_title_and_caption_order_without_a_link():
    row = {"title": "What if your kettle could fly?"}
    script = {"title": row["title"], "dare": {"claim": "A kettle that pours itself", "ask": "Would you drink it?"}}
    assert BC.text_for(row, script) == "A kettle that pours itself"
    assert BC.text_for(row, {}) == "What if your kettle could fly?"
    cap = BC.caption(row, script)
    assert cap.splitlines() == ["Would you drink it?", "What if your kettle could fly?", BC.FILM_LINE]
    assert "http" not in cap and "youtu.be" not in cap.lower()
    same = BC.caption({"title": "Tea?"}, {"title": "Tea?", "dare": {"ask": "Tea?"}})
    assert same.splitlines() == ["Tea?", BC.FILM_LINE]


def _src(path, w=640, h=360, sec=14, fps=25):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=size={w}x{h}:rate={fps}:duration={sec}",
                    "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={sec}", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)], check=True, timeout=120)
    return path


def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate:format=duration", "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_render_is_upright_own_fps_with_sound_and_one_burned_line(tmp_path):
    src = _src(tmp_path / "film.mp4", sec=15); out = str(tmp_path / "bait.mp4")
    BC.render(src, out, {"t0": 1.0, "t1": 15.0, "focus": 0.25}, text="A kettle that pours itself")
    j = _probe(out); v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = [s for s in j["streams"] if s["codec_type"] == "audio"]
    assert (v["width"], v["height"]) == (1080, 1920) and a
    n, d = (int(x) for x in v["avg_frame_rate"].split("/")); assert n / d == pytest.approx(25, abs=0.05)
    assert float(j["format"]["duration"]) == pytest.approx(14.0, abs=0.25)


def _seed_film(fid="BAIT1"):
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(hours=3)), "id": fid, "kind": "setfilm", "format": "comic", "title": "What if your kettle could fly?",
                                      "yt_id": "vidBAIT1", "status": "POSTED", "file": ""}])
    core.store().append("Release_Sheet", [{"ts": core.iso(NOW - dt.timedelta(hours=24)), "id": "OLD", "platform": "youtube", "kind": "bait", "native_id": "v", "state": REL.DONE, "sent": json.dumps({"at": core.iso(NOW - dt.timedelta(hours=24))})}])
    return fid


def test_gate_off_is_a_no_op_and_a_bait_post_is_once_at_an_et_slot_without_another_reel_today(monkeypatch, tmp_path):
    fid = _seed_film(); baked = _src(tmp_path / "baked.mp4", 1080, 1920, 14, 25)
    monkeypatch.setattr(BC, "_ensure_clip", lambda *a, **k: (baked, {"t0": 0, "t1": 14, "seconds": 14}, {"title": "What if your kettle could fly?"}, "cap"))
    calls = []
    monkeypatch.setattr(PUB, "ig_reel", lambda *a, **k: calls.append(("ig", a, k)) or "IG1")
    monkeypatch.setattr(PUB, "fb_reel", lambda *a, **k: calls.append(("fb", a, k)) or "FB1")
    assert BC.on() is False and BC.run(fid, NOW)["skipped"] == "off"
    core.set_setting(BC.SETTING, "TRUE")
    assert BC.post(fid, NOW - dt.timedelta(hours=2))["waiting"]
    assert calls == []
    assert BC.post(fid, NOW)["ok"] and [c[0] for c in calls] == ["ig", "fb"]
    cap = calls[0][1][1]; assert BC.FILM_LINE in cap and "http" not in cap.lower()
    assert calls[1][1][1] == cap
    assert BC.post(fid, NOW)["skipped"] == "already posted" and len(calls) == 2
    assert BC.on() is True


def test_none_before_the_film_is_public(monkeypatch):
    from whatifs import publicdoor as DOOR
    core.set_setting(BC.SETTING, "TRUE")
    fid = "BAITFUTURE"
    core.store().append("Specials", [{"ts": core.iso(NOW + dt.timedelta(hours=1)), "id": fid, "kind": "setfilm", "format": "comic", "title": "What if your kettle could fly?",
                                      "yt_id": "vidFUTURE", "status": "POSTED", "file": ""}])
    core.store().append("Release_Sheet", [{"ts": core.iso(NOW - dt.timedelta(hours=24)), "id": "OLD", "platform": "youtube", "kind": "bait", "native_id": "v", "state": REL.DONE, "sent": json.dumps({"at": core.iso(NOW - dt.timedelta(hours=24))})}])
    monkeypatch.setattr(BC, "_ensure_clip", lambda *a, **k: (_ for _ in ()).throw(AssertionError("cut before public")))
    assert BC.post(fid, NOW)["waiting"]
    assert DOOR.may_go_public(fid, "R12", kind="bait", now=NOW)[0] is False


def test_no_bait_on_a_day_that_already_has_a_reel_and_slot_is_et(monkeypatch):
    core.set_setting(BC.SETTING, "TRUE")
    fid = _seed_film(); monkeypatch.setattr(BC, "_ensure_clip", lambda *a, **k: ("/x.mp4", {"t0": 0, "t1": 14}, {}, "cap"))
    REL._save("OTHER", "instagram", NOW - dt.timedelta(hours=1), kind="short", native_id="ig0", state=REL.DONE, sent={"at": core.iso(NOW - dt.timedelta(hours=1))})
    assert BC.day_taken(NOW, fid)
    assert BC.post(fid, NOW)["waiting"]
    assert BC.at_slot(dt.datetime(2026, 12, 26, 13, 30, tzinfo=dt.timezone.utc)) is False
    assert BC.at_slot(dt.datetime(2026, 12, 26, 14, 30, tzinfo=dt.timezone.utc)) is True


def test_the_offline_reel_stand_in_takes_the_real_1080_upright_file_and_the_meta_label_is_sent(tmp_path):
    core.set_setting(BC.SETTING, "TRUE")
    fid = _seed_film("BAIT2"); baked = _src(tmp_path / "baked.mp4", 1080, 1920, 14, 25)
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "BAIT2", "kind": "setfilm", "format": "comic", "title": "What if your kettle could fly?",
                                      "yt_id": "vid2", "status": "POSTED", "file": ""}])
    paper = {"title": "What if your kettle could fly?", "dare": {"claim": "A kettle that pours itself", "ask": "Would you drink it?"}}
    out = BC._post(fid, baked, {"t0": 0, "t1": 14, "seconds": 14}, paper, {}, BC._spec(fid), NOW)
    assert out == {"instagram": f"FAKE_IG_{fid}", "facebook": f"FAKE_FB_{fid}"}
    sent = PUB._fake_get("instagram", f"FAKE_IG_{fid}").get("sent") or {}
    assert sent.get("is_ai_generated") == "true" and "Would you drink it?" in sent.get("caption", "") and BC.FILM_LINE in sent.get("caption", "")
    assert (PUB._fake_get("facebook", f"FAKE_FB_{fid}").get("sent") or {}).get("is_ai_generated") == "true"


def test_the_paper_and_film_are_read_from_the_kept_records_and_the_bait_stays_beside_them(tmp_path):
    fid = _seed_film("BAIT3")
    script, voice = film(deeds=[10, 14], peaks=[14])
    rec = tmp_path / "rec"; rec.mkdir()
    (rec / "script.json").write_text(json.dumps(script), encoding="utf-8")
    (rec / "comic.json").write_text(json.dumps({"clock": voice["clock"], "seconds": voice["seconds"]}), encoding="utf-8")
    SF._store({"id": fid}, "rec", str(rec), ["script.json", "comic.json"])
    fil = tmp_path / "fil"; fil.mkdir()
    _src(fil / "film.mp4", 640, 360, 100, 5)
    (fil / "comic.json").write_text(json.dumps({"clock": voice["clock"], "seconds": voice["seconds"]}), encoding="utf-8")
    SF._store({"id": fid}, "film", str(fil), ["film.mp4", "comic.json"])
    wd = tmp_path / "wd"
    baked, c, paper, cap = BC._ensure_clip(fid, BC._spec(fid), NOW, str(wd))
    assert baked and os.path.exists(baked) and c["seconds"] >= 14 and paper["lines"] == script["lines"]
    assert "bait" in SF._rows({"id": fid}) and (wd / "bait.json").exists()
    baked2, c2, _p, cap2 = BC._ensure_clip(fid, BC._spec(fid), NOW, str(wd))
    assert baked2 == baked and c2 == c and cap2 == cap
