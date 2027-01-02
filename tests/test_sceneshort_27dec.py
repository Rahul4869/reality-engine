"""THE SHORT OUT OF A LONG FILM (27 Dec 2026): tests for all 6 points, red before and green after. Offline, WI_FAKE=1."""
import datetime as dt
import json
import os
import subprocess

import numpy as np
import pytest
import soundfile as sf
from PIL import Image

from whatifs import (
    clickrules as CK,
    comicfilm as CF,
    comicstage as CG,
    core,
    publicdoor as DOOR,
    publish as PUB,
    release as REL,
    scenecut as SC,
    seo as SEO,
    setfilm as SF,
    shorts2 as SH,
    stagesound as STG,
)

NOW = dt.datetime(2026, 12, 27, 9, 0, tzinfo=dt.timezone.utc)
LID = "SC20261225090000"


def _rich_film():
    """Comic long film with paper marks (strike, face, tone, danger, joke, fact, answer, places)."""
    # 30 lines, each ~3.5s + 0.3s gap (~114s total)
    specs = []
    # Lines 0..1: intro (kitchen)
    specs.append(("What if every lie you told turned into a brick?", "kitchen", {"strike": False, "face": "calm", "tone": "calm"}))
    specs.append(("At breakfast nothing seemed wrong at first.", "kitchen", {"face": "calm", "tone": "calm"}))
    # Lines 2..9: Scene A (kitchen -> hall, 2 places, ~30s) - strong threat/strike start, rising tension, laugh end
    specs.append(("A red brick drops straight out of his pocket onto the table!", "kitchen", {"strike": True, "danger": True, "face": "surprised", "tone": "urgent", "action": "jump"}))
    specs.append(("Wait, did you tell your boss you were sick today?", "kitchen", {"face": "scared", "tone": "sharp"}))
    specs.append(("Two more bricks smash the chair as he backs into the hall.", "hall", {"strike": True, "danger": True, "face": "scared", "tone": "panic", "action": "run"}))
    specs.append(("His phone buzzes and the boss is walking up the stairs!", "hall", {"danger": True, "hurt": True, "face": "scared", "tone": "urgent", "felt": "suspense"}))
    specs.append(("Quick, hide them behind the coat rack before he sees!", "hall", {"danger": True, "face": "angry", "tone": "shout", "action": "point"}))
    specs.append(("He opens the door and says he only stayed home for a tiny cold.", "hall", {"strike": True, "face": "surprised", "tone": "panic"}))
    specs.append(("A whole wall of bricks falls on the boss's shiny shoes!", "hall", {"strike": True, "joke": 2, "face": "laugh", "tone": "shout", "action": "wave"}))
    # Lines 9..15: Scene C (office, ~26s) - ends on an EXPLANATION (must be rejected!)
    specs.append(("In the office a brick hits the printer with a loud crack.", "office", {"strike": True, "danger": True, "face": "surprised", "tone": "urgent", "action": "jump"}))
    specs.append(("Everyone stares at the pile growing beside his desk.", "office", {"danger": True, "face": "scared", "tone": "tense"}))
    specs.append(("He tries to whisper that the quarterly report is finished.", "office", {"strike": True, "face": "scared", "tone": "whisper"}))
    specs.append(("Three bricks crush his keyboard right in front of the team.", "office", {"strike": True, "hurt": True, "face": "angry", "tone": "shout"}))
    specs.append(("His manager asks what on earth is happening here.", "office", {"face": "surprised", "tone": "sharp"}))
    specs.append(("Because that is why every small fib weighs ten kilos today.", "office", {"fact": True, "face": "calm", "tone": "explain"}))
    # Lines 15..22: Scene B (street, 1 place, ~26s) - strong start, rising tension, turn end (pay + strike)
    specs.append(("On the street a speeding taxi nearly clips his brick-filled bag!", "street", {"strike": True, "danger": True, "face": "scared", "tone": "urgent", "plant": "truth", "action": "jump"}))
    specs.append(("The driver yells at him to move out of the crosswalk.", "street", {"face": "angry", "tone": "shout"}))
    specs.append(("He starts to blame traffic, and his coat rips wide open.", "street", {"strike": True, "hurt": True, "face": "scared", "tone": "panic"}))
    specs.append(("A crowd gathers and films the bricks tumbling down the curb.", "street", {"danger": True, "face": "surprised", "tone": "urgent", "felt": "suspense"}))
    specs.append(("His sister spots him and asks if he lied about the rent.", "street", {"danger": True, "face": "angry", "tone": "sharp"}))
    specs.append(("He finally blurts out the ugly truth, and every brick turns to feathers!", "street", {"strike": True, "pay": "truth", "decides": True, "face": "surprised", "tone": "shout", "action": "wave"}))
    # Lines 21..27: Scene D (rooftop, ~25s) - contains film's FINAL ANSWER (must be rejected!)
    specs.append(("Up on the roof the storm shakes the chimney bricks loose.", "rooftop", {"strike": True, "danger": True, "face": "scared", "tone": "urgent", "action": "jump"}))
    specs.append(("He clutches the last brick before it slides off the ledge.", "rooftop", {"danger": True, "face": "scared", "tone": "panic"}))
    specs.append(("His brother reaches out a hand across the wet tiles.", "rooftop", {"hurt": True, "face": "sad", "tone": "urgent"}))
    specs.append(("He confesses every lie from the last ten years at once.", "rooftop", {"strike": True, "climax": True, "face": "sad", "tone": "shout"}))
    specs.append(("So the answer is simple: only honesty makes the weight vanish.", "rooftop", {"answer": True, "face": "happy", "tone": "warm"}))
    specs.append(("Would you tell the truth or carry the bricks?", "rooftop", {"ask": True, "story_end": True, "face": "calm", "tone": "calm"}))

    lines, words, ls, us, rows = [], [], [], [], []
    line_s, gap = 3.5, 0.3
    for i, (say, place, meta) in enumerate(specs):
        l = {"say": say, "who": "hero" if i % 2 else "nina", "place": place, **meta}
        lines.append(l)
        a = i * (line_s + gap)
        ws = say.split()
        d = line_s / len(ws)
        first = len(words)
        got = [{"w": x, "s": round(a + k * d, 3), "e": round(a + (k + 1) * d, 3)} for k, x in enumerate(ws)]
        words += [{"w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]
        ls.append({"first": first, "last": len(words) - 1, "who": l["who"]})
        us.append({"line": i, "who": l["who"], "start": got[0]["s"], "end": got[-1]["e"], "words": got})
        act = meta.get("action", "talk")
        rows.append({
            "line": i, "word": 0, "kind": "scene", "place": place, "set": place, "light": "day",
            "camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
            "who": [
                {"person": "hero", "spot": "back", "to_spot": None, "action": act, "target": None, "faces": "you", "face": meta.get("face", "calm"), "holds": None},
                {"person": "nina", "spot": "left", "to_spot": None, "action": "listen", "target": None, "faces": "hero", "face": meta.get("face", "calm"), "holds": None},
            ],
            "things": [], "insert": None, "beats": [], "wants": "stay safe", "sound": "",
        })
    script = {"lines": lines, "rows": rows, "paper": {"moments": [{"line": 8}, {"line": 20}]}, "plan": {}, "drawer": "stage"}
    voice = {"seconds": words[-1]["t1"], "units": us, "clock": {"words": words, "lines": ls}}
    return script, voice


def _kept_film(tmp_path, script, voice, lid=LID):
    wd = str(tmp_path / f"long_{lid}")
    os.makedirs(wd, exist_ok=True)
    rate = 16000
    n = int(voice["seconds"] * rate) + rate
    a = np.zeros(n, dtype=np.float32)
    for u in voice["units"]:
        x, y = int(u["start"] * rate), int(u["end"] * rate)
        a[x:y] = 0.2 * np.sin(2 * np.pi * 220 * np.arange(y - x) / rate)
    sf.write(os.path.join(wd, "voice.wav"), a, rate)
    for name, val in (("script.json", script), ("voice.json", voice)):
        with open(os.path.join(wd, name), "w", encoding="utf-8") as f:
            json.dump(val, f)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=gray:s=64x36:r=5:d={n / rate:.2f}",
         "-i", os.path.join(wd, "voice.wav"), "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac",
         os.path.join(wd, "film.mp4")],
        check=True, timeout=300,
    )
    p = {"id": lid}
    SF._store(p, "script", wd, ["script.json"])
    SF._store(p, "voice", wd, ["voice.wav", "voice.json"])
    SF._store(p, "film", wd, ["film.mp4"])


def _add_long(lid=LID, ts=NOW - dt.timedelta(days=2), status="POSTED", yt_id=None):
    core.store().append("Specials", [{
        "ts": core.iso(ts), "id": lid, "kind": SF.KIND, "format": "comic",
        "title": "What if every lie turned into a brick?",
        "yt_id": yt_id if yt_id is not None else "vid" + lid[-8:],
        "status": status,
    }])


# ------------------------------------------------------------------ 1. comicstage.film size=(1080, 1920) + 16:9 byte-for-byte
def test_1_comicstage_film_upright_size_and_wide_byte_for_byte(tmp_path, monkeypatch):
    ws, ls = [], []
    for i in range(4):
        ls.append({"first": len(ws), "last": len(ws) + 3, "who": "hero"})
        for _ in range(4):
            ws.append({"w": "word", "t0": round(len(ws) * 0.5, 3), "t1": round((len(ws) + 1) * 0.5, 3)})
    clk = {"words": ws, "lines": ls}
    rows = [
        {"line": i, "word": 0, "kind": "scene", "place": "kitchen" if i < 2 else "street", "light": "day",
         "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
         "who": [{"person": "hero", "spot": "back", "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}],
         "things": [], "insert": None, "beats": [], "wants": "wait", "sound": ""}
        for i in range(4)
    ]
    calls = []

    def fake_draw(paper, out, a, b, **kw):
        sz = kw.get("size") or (1920, 1080)
        calls.append(sz)
        os.makedirs(out, exist_ok=True)
        for n in range(a, b):
            Image.new("RGB", sz, (30 + n % 50, 70, 110)).save(os.path.join(out, f"f{n:05d}.jpg"))
        with open(os.path.join(out, "notes.json"), "w", encoding="utf-8") as f:
            json.dump({"0": {"life": 0.01}}, f)
        return {"frames": b - a, "missing": 0, "restarts": 0, "black": 0}

    monkeypatch.setattr(CG, "run_draw", fake_draw)

    # 16:9 default vs explicit (1920, 1080) must stay byte-for-byte identical
    assert CG.files(rows, clk) == CG.files(rows, clk, size=(1920, 1080))
    assert CG.code_words(25) == CG.code_words(25, (1920, 1080))
    w1 = str(tmp_path / "w1.mp4")
    w2 = str(tmp_path / "w2.mp4")
    CG.film(rows, {}, clk, w1)
    CG.film(rows, {}, clk, w2, size=(1920, 1080))
    assert open(w1, "rb").read() == open(w2, "rb").read()

    # Upright (1080, 1920): distinct cache key, upright draw + encode, NOT scaled to 1920:1080
    assert CG.files(rows, clk, size=(1080, 1920)) != CG.files(rows, clk)
    cw_up = " ".join(CG.code_words(25, (1080, 1920)))
    assert "1920:1080" not in cw_up
    calls.clear()
    up = str(tmp_path / "up.mp4")
    CG.film(rows, {}, clk, up, size=(1080, 1920))
    assert calls == [(1080, 1920), (1080, 1920)]
    dim = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", up],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert dim == "1080,1920"


# ------------------------------------------------------------------ 2. Pure scene picker + ONE story look + film stop + fallback
def test_2a_pure_scene_picker_rules():
    script, voice = _rich_film()
    picks = SC.pick_scenes(script, voice, n=3)
    assert len(picks) >= 2
    for c in picks:
        assert 20.0 <= c["t1"] - c["t0"] <= 45.0
        pls = {script["lines"][k]["place"] for k in range(c["i"], c["j"] + 1)}
        assert 1 <= len(pls) <= 2
        # Never the film's final answer or story_end
        assert not any(script["lines"][k].get("answer") or script["lines"][k].get("story_end") for k in range(c["i"], c["j"] + 1))
        # Never ends on an explanation (line 14 is office explanation)
        assert c["j"] != 14
        assert not script["lines"][c["j"]].get("fact")
    # Non-overlapping
    for a, b in zip(picks, picks[1:]):
        assert a["j"] < b["i"] or b["j"] < a["i"]
    # Pure & deterministic
    assert picks == SC.pick_scenes(script, voice, n=3)


def test_2b_story_look_film_stop_and_code_fallback(monkeypatch, setting):
    script, voice = _rich_film()
    cands = SC.pick_scenes(script, voice, n=3)
    assert len(cands) >= 2

    # ONE small existing story look, booked under film's own episode_id
    asked = []
    def fake_ask(role, system, prompt, **kw):
        asked.append((role, kw.get("episode")))
        return {"picks": [
            {"index": 0, "hook": "EVERY LIE DROPS A REAL BRICK", "title": "Bricks fell on his boss's shoes"},
            {"index": 1, "hook": "HE TOLD ONE UGLY TRUTH", "title": "Bricks turned into feathers on the street"},
        ]}

    setting("COMIC_FILM_MAX_INR", "500")
    monkeypatch.setattr("whatifs.models.ask", fake_ask)
    monkeypatch.setattr(CF, "_had", lambda fid: 10.0)
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda *a, **k: (True, ""))
    got = SC.look_pick(script, voice, cands, LID, limit=2)
    assert len(asked) == 1 and asked[0][1] == LID
    assert len(got) == 2
    assert all(1 <= len(x["hook"].split()) <= 6 for x in got)
    assert all(x["title"] and x["title"] != "What if every lie turned into a brick?" for x in got)

    # Money short in film's own stop -> ZERO calls, code picks alone
    asked.clear()
    monkeypatch.setattr(CF, "_had", lambda fid: 500.0)
    got_short = SC.look_pick(script, voice, cands, LID, limit=2)
    assert asked == [] and len(got_short) == 2
    assert all(1 <= len(x["hook"].split()) <= 6 for x in got_short)

    # Model error -> falls back to code picks alone
    monkeypatch.setattr(CF, "_had", lambda fid: 10.0)
    monkeypatch.setattr("whatifs.models.ask", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("api down")))
    got_err = SC.look_pick(script, voice, cands, LID, limit=2)
    assert len(got_err) == 2 and all(1 <= len(x["hook"].split()) <= 6 for x in got_err)


# ------------------------------------------------------------------ 3. First frame strongest + moving at once + clickrules middle hook + no bans
def test_3_first_frame_moving_hook_middle_no_bans(tmp_path):
    script, voice = _rich_film()
    c = SC.pick_scenes(script, voice, n=3)[0]
    p = SC.paper(script, voice, c)
    lead = p["shots"][0]
    assert lead["row"] == c["s"]
    # Moving at once: either push is present or camera move is not still
    assert bool(lead.get("push")) or (lead.get("camera") or {}).get("move") != "still"

    # Hook overlay via clickrules.py inside middle band (260..1660), clear of app buttons, <=6 words, no "watch the full video"
    hook_png = str(tmp_path / "hook.png")
    text, box = SC.hook_overlay("Watch the full video EVERY LIE DROPS A REAL BRICK NOW", hook_png)
    assert "watch the full" not in text.lower()
    assert 1 <= len(text.split()) <= 6
    assert os.path.isfile(hook_png)
    assert CK.upright_faults(SC.SIZE, [("the hook", box)]) == []
    assert box[0] >= SC.RIGHT and box[2] <= SC.SIZE[0] - SC.RIGHT
    assert box[1] >= CK.UPRIGHT_BAND[0] and box[3] <= CK.UPRIGHT_BAND[1]


# ------------------------------------------------------------------ 4. Sound: word borders, fades, first sound, Shorts loudness
def test_4_sound_word_borders_fades_slap_and_loudness(tmp_path):
    script, voice = _rich_film()
    c = SC.pick_scenes(script, voice, n=3)[0]
    parts = SC.pieces(voice, c)
    at = SC.times(voice)
    # Cut at word borders: scene piece starts at first word of line i and ends at or after last word of line j, before next word
    scene_a, scene_b, _ = parts[-1]
    assert scene_a == pytest.approx(at[c["i"]][0], abs=0.05)
    assert scene_b >= at[c["j"]][1] - 0.05
    if c["j"] + 1 in at:
        assert scene_b <= at[c["j"] + 1][0]

    # Build a source track with quiet opening (0.5s silence then tone) to prove no made-up slap is added at t=0 (counted on 23 films, 27 Dec 2026)
    sr = 48000
    dur = scene_a + 15.0
    t = np.arange(int(sr * dur)) / sr
    sig = (0.15 * np.sin(2 * np.pi * 240 * t)).astype(np.float32)
    # Make first 0.4s around scene_a completely silent
    ia = int(scene_a * sr)
    sig[max(0, ia - 2000):min(len(sig), ia + int(0.4 * sr))] = 0.0
    src = str(tmp_path / "src.wav")
    sf.write(src, sig, sr)

    no_slap = str(tmp_path / "noslap.wav")
    with_slap = str(tmp_path / "slap.wav")
    SC.cut_sound(src, [(scene_a, scene_a + 12.0, 12.0)], no_slap, loud=True, slap=False)
    SC.cut_sound(src, [(scene_a, scene_a + 12.0, 12.0)], with_slap, loud=True, slap=True)

    y0, r0 = sf.read(no_slap)
    y1, r1 = sf.read(with_slap)
    assert r1 == 48000
    e0 = float(np.sqrt(np.mean(y0[:int(0.25 * r0)] ** 2)))
    e1 = float(np.sqrt(np.mean(y1[:int(0.25 * r1)] ** 2)))
    assert e1 == pytest.approx(e0, abs=1e-4)      # counted on 23 films, 27 Dec 2026: slap=True lays nothing made up; the piece begins at its first word (was: the opening slap at t=0)

    # Check integrated loudness matches Shorts target (~ -14 LUFS)
    probe = subprocess.run(
        ["ffmpeg", "-i", with_slap, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    ).stderr
    j = json.loads(probe[probe.rfind("{"):probe.rfind("}") + 1])
    assert -16.5 <= float(j["input_i"]) <= -11.5


# ------------------------------------------------------------------ 5. Posting, +1d/+3d timing, desc line 1, held/private, idempotency, SCENE_SHORTS
def test_5_posting_guards_timing_desc_line1_idempotency_and_setting(setting, monkeypatch):
    # Setting SCENE_SHORTS in core.DEFAULTS (default 3, clamped 0..3; the third only with our own movement)
    assert core.DEFAULTS["SCENE_SHORTS"][0] == "3"
    setting("SCENE_ON", "TRUE")
    pub = NOW - dt.timedelta(days=4)
    _add_long(LID, ts=pub)

    # SCENE_SHORTS = 0 -> none made
    setting("SCENE_SHORTS", "0")
    assert SC.limit() == 0 and SC.due(NOW) == "" and SC.run(LID, NOW) == {"ok": False, "skipped": "off"}

    # SCENE_SHORTS = 1 -> stops after 1 even at +4 days
    setting("SCENE_SHORTS", "1")
    assert SC.limit() == 1 and SC.due(NOW) == LID
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 2}], "now": None, "no": ""}, NOW)
    assert SC.due(NOW) == ""

    # SCENE_SHORTS = 2 -> 2nd Short due at +2 days even without 1500 views
    setting("SCENE_SHORTS", "2")
    assert SC.due(pub + dt.timedelta(days=1, hours=23)) == ""
    assert SC.due(pub + dt.timedelta(days=2, minutes=1)) == LID

    # Description's FIRST line links the film and passes text_issues
    row1 = {"ts": core.iso(pub + dt.timedelta(hours=2)), "id": "SH1", "kind": "short", "format": "D",
            "slate": f"story:{LID}.2", "turns": f"story_scene_of={LID};story_scene=2",
            "title": "Bricks fell on his boss", "script": "A red brick drops!", "made": core.iso(NOW)}
    row2 = dict(row1, id="SH2", ts=core.iso(pub + dt.timedelta(hours=3)),
                slate=f"story:{LID}.4", turns=f"story_scene_of={LID};story_scene=4")
    core.store().append("Specials", [row1, row2])
    tx = REL.texts(row1)
    assert not tx["youtube"]["description"].splitlines()[0].startswith("Full story:") and "Full film on this channel: What if every lie turned into a brick?" in tx["youtube"]["description"].splitlines() and "youtu.be" not in tx["youtube"]["description"] and "The full film is on YouTube: What if every lie turned into a brick?" in tx["facebook"]["description"] and "youtu.be" not in tx["facebook"]["description"]      # K65: Facebook carries no YouTube address
    assert REL.text_issues("youtube", tx["youtube"]["description"]) == []
    assert REL.text_issues("facebook", tx["facebook"]["description"]) == []

    # Posting timing: 1st Short 6 hours after the film, 2nd two days; private/taken-down long film blocks both
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    assert SC.post_wait(row1, pub + dt.timedelta(hours=5)) != ""
    assert SC.post_wait(row1, pub + dt.timedelta(hours=6, minutes=1)) == ""
    assert SC.post_wait(row2, pub + dt.timedelta(days=1)) != ""
    assert SC.post_wait(row2, pub + dt.timedelta(days=2, minutes=1)) == ""

    monkeypatch.setattr(PUB, "yt_status", lambda *_: "private")
    assert SC.post_wait(row1, pub + dt.timedelta(days=5)) != ""


# ------------------------------------------------------------------ 6. Cleanup: work files & Drive intermediates do not pile up
def test_6_cleanup_work_and_drive_intermediates(tmp_path, setting, monkeypatch):
    script, voice = _rich_film()
    setting("SCENE_ON", "TRUE")
    setting("SCENE_SHORTS", "2")
    setting("POST_BY_HAND_ON", "TRUE")
    _add_long(LID, ts=NOW - dt.timedelta(days=2))
    _kept_film(tmp_path, script, voice, LID)
    wd_root = tmp_path / "work"
    monkeypatch.setattr(SC, "WORK", str(wd_root))
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    monkeypatch.setattr(CF, "_had", lambda fid: 5000.0)  # force code-only pick (no LLM)

    def fake_draw(sheet, wd, out):
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
             "-i", f"testsrc2=size={SC.SIZE[0]}x{SC.SIZE[1]}:rate={SC.FPS}",
             "-frames:v", str(sheet["frames"]), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35", out],
            check=True, timeout=300,
        )
        return out

    deleted = []
    real_del = PUB.drive_delete
    monkeypatch.setattr(PUB, "drive_delete", lambda fid: deleted.append(fid) or real_del(fid))
    monkeypatch.setattr(SC, "draw", fake_draw)
    got = SC.run(LID, NOW)
    assert got["ok"], got
    ep = got["id"]
    wd = wd_root / f"{LID}_scene"
    # Work intermediates cleaned up
    for junk in ("film", "frames", "silent.mp4", "mix.wav", "voice.wav", "captions.ass", "hook.png", "cover.png", "cover.jpg"):
        assert not (wd / junk).exists(), f"{junk} left behind in {wd}"
    # Drive intermediates for ep cleaned up via setfilm.clean -> publish.drive_delete
    silent_id = SF._rows({"id": ep})["silent"]["short_id"]
    assert silent_id not in deleted      # 1 Jan 2027: kept for the film judge's one mend (scenemend), until he has spoken, KEPT_D days at most
    from whatifs import scenemend as MEND
    assert MEND.tidy(NOW + dt.timedelta(days=MEND.KEPT_D)) == 1 and silent_id in deleted and MEND.tidy(NOW + dt.timedelta(days=MEND.KEPT_D)) == 0
