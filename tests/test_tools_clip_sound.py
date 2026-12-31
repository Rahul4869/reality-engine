"""TOOLS S1 (Fable desk e60af892, 11 Dec 2026; his item 629): every moving clip the pipeline buys from fal gets its OWN sound from the
video-to-audio model of cell FAL_CLIP_SOUND_MODEL, laid under the voice in place of the code-made place texture for its seconds. Proven both
ways on a reply shaped as the model's fal page documents it ({"video": {"url", "content_type", "file_name", "file_size"}}) - no real call is
made: the request body, the money door, the Cost_Log row, the cache by the clip's own hash, every failure keeping the code-made sound, the
cost model's line, the made A and B Shorts passing every check of their file (short_bed still fails a Short with no music), the long video's
mix, and the switch off = today's sound, call for call."""
import copy, json, math, os, subprocess, types
import numpy as np, pytest, soundfile as sf
from whatifs import core, clipsound as CS, media as MD, costguard as CG, render as RN, shortab as AB, shorts2 as SH, contract as CON, sound as SD, specials as SP
from whatifs import governor as G
from whatifs.org import shortseat as SEAT
from tests.test_job3_short_formats import script, live, again

REPLY = {"content_type": "application/octet-stream", "file_name": "mmaudio_input.mp4", "file_size": 1001342}      # the page's own example of the reply's file


@pytest.fixture(autouse=True)
def own_cache(monkeypatch, tmp_path):
    """Each test keeps its clip sounds in its own folder: a sound kept by one test is never found by another."""
    d = str(tmp_path / "_clip_sound"); os.makedirs(d, exist_ok=True); monkeypatch.setattr(CS, "_cache_dir", lambda: d)


def _on(setting):
    setting("CLIP_SOUND_ON", "TRUE"); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")      # the tools join part B: the month pays the clips' own sound (below its need it yields: tests/test_tools_partb_money.py)


def _clip(path, sec=4.0, seed="a quiet harbour at dawn", w=96, h=64):
    return MD.fake_clip(path, w, h, seed, sec)


def _reply(clip, path, sec, kind="sound"):
    """What fal hands back for `clip`: the clip with a sound track on it ('sound'), with a silent one ('silent'), or with none ('none')."""
    n = int(sec * 48000); t = np.arange(n) / 48000.0
    x = (0.0 if kind == "silent" else 0.2) * np.random.default_rng(3).standard_normal(n) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t))
    wav = path + ".wav"; sf.write(wav, np.stack([x, x], 1).astype(np.float32), 48000)
    tail = ["-an"] if kind == "none" else ["-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", clip] + ([] if kind == "none" else ["-i", wav]) + tail + ["-c:v", "libx264", "-preset", "ultrafast", "-shortest", path],
                   check=True, timeout=120)
    return path


def _live_fal(monkeypatch, clip, kind="sound", allow=True):
    """The pipeline's own fal client answering as the page documents it (nothing leaves this laptop). Returns the requests it was handed."""
    sent = []
    def run(model, args, timeout=900):
        sent.append((model, args, timeout)); return {"video": dict(REPLY, url="https://v3.fal.media/files/x/mmaudio_input.mp4")}
    monkeypatch.setattr(CS, "FAKE", False); monkeypatch.setattr(MD, "fal_run", run); monkeypatch.setattr(G, "fal_allowed", lambda: allow)
    monkeypatch.setattr(MD, "_paid_dl", lambda url, path: _reply(clip, path, CS._probe(clip), kind))
    return sent


def _rows(item="clip_sound"):
    core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r.get("item") == item]


def test_the_request_is_the_model_pages_and_the_sound_is_kept_by_the_clips_own_hash(monkeypatch, setting, tmp_path):
    _on(setting); clip = _clip(str(tmp_path / "c0.mp4")); sent = _live_fal(monkeypatch, clip)
    p = CS.sound_of(clip, "waves slap the hull of a small boat", "SHT1")
    assert p and p.endswith(".flac") and os.path.dirname(p) == os.path.dirname(os.path.abspath(clip)) and CS.loud(p)
    (model, a, wait), = sent
    assert model == core.S("FAL_CLIP_SOUND_MODEL") == "fal-ai/mmaudio-v2" and wait == core.S("CLIP_SOUND_WAIT_S", int) == 300
    assert set(a) == {"video_url", "prompt", "negative_prompt", "seed", "num_steps", "duration", "cfg_strength"}, a.keys()      # the page's fields, nothing invented
    assert a["video_url"].startswith("data:video/mp4;base64,") and "waves slap the hull of a small boat" in a["prompt"] and a["prompt"].endswith("No speech, no voices, no music.")
    assert all(w in a["negative_prompt"] for w in ("speech", "voices", "music")) and a["num_steps"] == 25 and a["cfg_strength"] == 4.5 and isinstance(a["seed"], int)
    assert abs(a["duration"] - 4.0) < 0.1 and 1.0 <= a["duration"] <= 30.0
    x, sr = sf.read(p); assert sr == 48000 and abs(len(x) / sr - 4.0) < 0.1
    r, = _rows(); assert r["provider"] == "fal" and int(float(r["units"])) == 4 and abs(float(r["inr"]) - round(4 * 0.001 * core.S("USD_INR", float), 2)) < 0.006, r
    assert CS.sound_of(clip, "another description", "SHT1") == p and len(sent) == 1 and len(_rows()) == 1                     # never bought twice: the same clip finds its sound ...
    os.remove(p); q = CS.sound_of(clip, "x", "SHT1"); assert q and os.path.basename(q) == os.path.basename(p) and len(sent) == 1      # ... in the work cache when the copy beside it is gone
    other = _clip(str(tmp_path / "c1.mp4"), seed="another clip"); assert CS.key(other) != CS.key(clip)                                                                                      # another clip is another sound


def test_a_failure_a_time_out_a_silent_or_soundless_reply_and_the_money_door_keep_the_code_made_sound(monkeypatch, setting, tmp_path):
    _on(setting); clips = [_clip(str(tmp_path / f"c{k}.mp4"), 2.0, seed=f"clip {k}") for k in range(6)]
    sent = _live_fal(monkeypatch, clips[0])
    def boom(model, args, timeout=900): sent.append(1); raise RuntimeError("fal submit 503: busy")
    monkeypatch.setattr(MD, "fal_run", boom); assert CS.sound_of(clips[0], "rain", "SHT2") is None and _rows() == []          # an error: nothing billed, no sound
    def late(model, args, timeout=900): sent.append(1); raise MD.FalUnsettled("fal timeout: the job stays in fal's queue")
    monkeypatch.setattr(MD, "fal_run", late); assert CS.sound_of(clips[1], "rain", "SHT2") is None
    r, = _rows(); assert r.get("basis") == "unsettled" and int(float(r["units"])) == 2, r                                     # a time-out may be billed: its row, marked
    for c, kind in ((clips[2], "silent"), (clips[3], "none")):
        _live_fal(monkeypatch, c, kind)
        assert CS.sound_of(c, "rain", "SHT2") is None, kind
    monkeypatch.setattr(MD, "fal_run", lambda model, args, timeout=900: {"video": {}}); assert CS.sound_of(clips[4], "rain", "SHT2") is None      # a reply with no file
    s2 = _live_fal(monkeypatch, clips[5], allow=False); assert CS.sound_of(clips[5], "rain", "SHT2") is None and s2 == []       # the money door shut: nothing is asked
    s3 = _live_fal(monkeypatch, clips[2], "sound"); assert CS.sound_of(clips[2], "rain", "SHT2") is None and s3 == []             # a silent reply is kept: never bought again
    setting("CLIP_SOUND_ON", "FALSE"); s4 = _live_fal(monkeypatch, clips[4]); assert CS.sound_of(clips[4], "rain", "SHT2") is None and s4 == []


def test_a_clip_longer_than_the_models_thirty_seconds_goes_in_parts(monkeypatch, setting, tmp_path):
    assert CS.parts(12.0) == [(0.0, 12.0)] and CS.parts(30.0) == [(0.0, 30.0)]
    p = CS.parts(65.0); assert len(p) == 3 and all(CS.MIN_S <= s <= CS.MAX_S for _, s in p) and abs(sum(s for _, s in p) - 65.0) < 1e-6 and abs(p[1][0] - p[0][1]) < 1e-6
    _on(setting); clip = _clip(str(tmp_path / "long.mp4"), 31.0, w=64, h=48); sent = _live_fal(monkeypatch, clip)
    snd = CS.sound_of(clip, "a long walk on a beach", "EPT3")
    assert len(sent) == 2 and all(abs(a["duration"] - 15.5) < 0.05 for _m, a, _w in sent), [a["duration"] for _m, a, _w in sent]
    x, sr = sf.read(snd); assert abs(len(x) / sr - 31.0) < 0.1 and sum(int(float(r["units"])) for r in _rows()) == 32      # two requests, whole seconds each


def test_the_cost_model_has_a_clip_sound_line_for_a_short_and_a_long_video_and_none_switched_off(setting):
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")      # the tools join part B: both sides at a month that pays its plan (a short month bridges with fewer clip seconds in its Shorts)
    setting("CLIP_SOUND_ON", "FALSE"); off = {k: CG.lines(k, fmt="A" if k == "short" else None) for k in ("short", "long", "ladder")}
    _on(setting); on = {k: CG.lines(k, fmt="A" if k == "short" else None) for k in ("short", "long", "ladder")}
    u = core.S("USD_INR", float)
    for k in on:
        cs = [l for l in on[k] if l["key"] == "clip_sound"]; assert len(cs) == 1 and [l for l in on[k] if l["key"] != "clip_sound"] == off[k], k      # one line more, the rest key for key
        assert cs[0]["item"] == "clip_sound" and cs[0]["stage"] == "visuals" and cs[0]["unit"] == "s" and cs[0]["unit_inr"] == round(0.001 * u, 4), cs
        from whatifs import clips as CL
        moving = sum(l["n"] for l in on[k] if l["key"] in ("hero_clips", "living_clips") and l["unit"] == "s") + sum(l["n"] * CL.OLD_CLIP_S for l in on[k] if l["key"] == "living_clips" and l["unit"] != "s")
        assert cs[0]["n"] == math.ceil(moving) and abs(CG.total(on[k]) - CG.total(off[k]) - cs[0]["inr"]) < 0.011, (k, cs, moving)
    assert CG.stage_of("clip_sound", "fal") == "visuals"
    core.cost("clip_sound", "fal", 25, 0.025, "SHT4"); r = CG.reconcile("SHT4", on["short"], "short"); assert r and "clip_sound" not in r["unlisted"] and r["over"] == [], r


def test_his_panel_shows_the_switch_in_plain_words_and_a_tap_sets_it(setting):
    from whatifs import dash as DS
    page = open(os.path.join("mission_control", "mission_control.html"), encoding="utf-8").read()
    assert DS.SETTINGS_MAP["clip_sound"] == ("CLIP_SOUND_ON", "bool") and core.DEFAULTS["CLIP_SOUND_ON"][0] == "TRUE" and 'tg("clip_sound", "Real sound under every clip"' in page
    _on(setting); assert DS._switches()["clip_sound"] is True
    assert DS.route("SET|clip_sound|off")[0] and core.S("CLIP_SOUND_ON", bool) is False and DS._switches()["clip_sound"] is False


# ------------------------------------------------------------------ the mix: the place texture handed over, the clip sound under the voice
def _voice(path, total, spans, sr=48000):
    """A stand-in guide: a voiced tone in each span (its speaking level about 0.18 RMS), silence between."""
    t = np.arange(int(total * sr)) / sr; v = np.zeros(len(t))
    for a, b in spans:
        m = (t >= a) & (t < b); v[m] = 0.25 * np.sin(2 * np.pi * 180 * t[m]) * (0.75 + 0.25 * np.sin(2 * np.pi * 4 * t[m]))
    sf.write(path, v.astype(np.float32), sr); return path, v


def _rms(x, a, b, sr=48000):
    y = x[int(a * sr):int(b * sr)]; return float(np.sqrt(np.mean(np.square(y)))) if len(y) else 0.0


def test_the_layer_sits_under_the_voice_ducks_under_its_words_and_hands_the_texture_over(tmp_path, setting):
    _on(setting); sr = 48000; snd = str(tmp_path / "s.wav"); n = 10 * sr
    tt = np.arange(6 * sr) / sr; y = 0.3 * np.sin(2 * np.pi * 220 * tt) + 0.2 * np.sin(2 * np.pi * 331 * tt); sf.write(snd, np.stack([y, y], 1).astype(np.float32), sr)      # a steady sound: its level is its target
    vp, v = _voice(str(tmp_path / "v.wav"), 10.0, [(1.0, 3.0), (5.0, 7.0)])
    lay = CS.layer(n, sr, [(snd, 2.0, 6.0)], v); sp = CS.speaking(v)
    assert np.all(lay[:int(2.0 * sr)] == 0) and np.all(lay[int(8.0 * sr):] == 0)                                             # only where the clip plays
    pause = 20 * math.log10(_rms(lay, 3.6, 4.6) / sp); word = 20 * math.log10(_rms(lay, 5.6, 6.6) / sp)
    assert abs(pause + core.S("CLIP_SOUND_UNDER_DB", float)) < 2.5 and pause - word > core.S("CLIP_SOUND_DUCK_DB", float) - 2.5, (pause, word)
    k = CS.keep(n, sr, [(snd, 2.0, 6.0)]); assert k[0] == 1 and k[int(1.99 * sr)] == 1 and k[int(4 * sr)] == 0 and 0 < k[int(2.15 * sr)] < 1 and k[int(8.5 * sr)] == 1
    a, _ = SD.short_bed(6.0, [2, 2, 2], "rain on your window tonight", "SHA", str(tmp_path / "a.wav")); b, _ = SD.short_bed(6.0, [2, 2, 2], "rain on your window tonight", "SHA", str(tmp_path / "b.wav"), keep=None)
    assert np.array_equal(sf.read(a)[0], sf.read(b)[0])                                                                      # no clip sound: the S-format bed as today
    c, _ = SD.short_bed(6.0, [2, 2, 2], "rain on your window tonight", "SHA", str(tmp_path / "c.wav"), keep=CS.keep(6 * sr, sr, [(snd, 1.0, 3.0)]))
    xa, xc = sf.read(a)[0], sf.read(c)[0]; o = slice(int(4.3 * sr), int(5.9 * sr)); g = float(np.sum(xc[o] * xa[o]) / np.sum(xa[o] * xa[o]))      # the bed is peak-normalised: the same sounds at another scale
    assert _rms(xc - g * xa, 4.3, 5.9) < 1e-3 and _rms(xc - g * xa, 1.5, 3.5) > 5e-3, (g, _rms(xc - g * xa, 4.3, 5.9), _rms(xc - g * xa, 1.5, 3.5))      # outside the clip as before; inside, the place's texture handed over
    m0 = SP._mix(a, [(vp, 0.0)], str(tmp_path / "m0.wav")); m1 = SP._mix(a, [(vp, 0.0)], str(tmp_path / "m1.wav"), clips=[(snd, 3.2, 1.6)])
    x0, x1 = sf.read(m0)[0], sf.read(m1)[0]; assert _rms(x1 - x0, 3.3, 4.6) > 0.005 and _rms(x1 - x0, 0.0, 3.1) < 0.2 * _rms(x1 - x0, 3.3, 4.6)


def test_a_long_videos_mix_lays_each_clips_sound_where_the_render_played_it(tmp_path, setting):
    _on(setting); fps = RN.fps(); total = 20.0
    vp, v = _voice(str(tmp_path / "v.wav"), total, [(0.5, 3.0), (6.5, 9.0), (12.0, 15.0)])
    c1, c2 = _clip(str(tmp_path / "clip001.mp4"), 4.0, seed="harbour"), _clip(str(tmp_path / "clip003.mp4"), 5.0, seed="forest")
    shots = [{"type": "still"}, {"type": "kling", "prompt": "a harbour at dawn, gulls"}, {"type": "still"}, {"type": "living", "prompt": "wind in a pine forest"}, {"type": "stock"}]
    units = [{"text": f"line {i}", "start": 4.0 * i, "end": 4.0 * i + 3.0} for i in range(5)]
    seg = [{"i": 0, "k": 0, "f0": 0, "nf": int(2 * fps), "clip": False}, {"i": 1, "k": 0, "f0": int(2 * fps), "nf": int(4 * fps), "clip": True},
           {"i": 3, "k": 0, "f0": int(10 * fps), "nf": int(6 * fps), "clip": True}, {"i": 4, "k": 0, "f0": int(16 * fps), "nf": int(4 * fps), "clip": True}]
    job = types.SimpleNamespace(files={"clips": {1: c1, 3: c2, 4: c1}}, shots=shots, units=units, segmeta=seg, ep="EPT6")
    got = CS.prefetch(shots, units, job.files, "EPT6"); assert set(got) == {c1, c2} and all(got.values())                     # the asset step: hero and living clips, never free footage
    n_rows = len(_rows()); pieces = CS.long_pieces(job); assert len(_rows()) == n_rows                                         # the render finds them kept: nothing bought again
    assert [(round(a, 2), round(ln, 2)) for _p, a, ln in pieces] == [(2.0, 4.0), (10.0, 5.0)], pieces                         # where it played, as long as the clip (the rest of a longer segment keeps code-made sound)
    dz = {"arc": "still", "peaks": [], "hush": [], "sections": [], "sensory": [("drip", 0.0, 20.0)], "ambience": [("rain", 0.0, 20.0)], "close": [], "impacts": []}
    a = RN.score(total, "EPT6", [("boom", 2.0)], vp, design=dz); assert np.array_equal(a, RN.score(total, "EPT6", [("boom", 2.0)], vp, design=dz, clips=None))      # off: today's mix, sample for sample
    b = RN.score(total, "EPT6", [("boom", 2.0)], vp, design=dz, clips=pieces)
    assert np.array_equal(a[:int(1.69 * 48000)], b[:int(1.69 * 48000)]) and np.array_equal(a[int(15.01 * 48000):], b[int(15.01 * 48000):])      # outside the clips: untouched
    d = b - a; assert _rms(d, 3.2, 5.8) > 0.003 and _rms(d, 10.3, 11.8) > 0.003, (_rms(d, 3.2, 5.8), _rms(d, 10.3, 11.8))          # inside: the clip's own sound
    setting("CONTRACT_MEASURE_IN_FAKE", "TRUE"); out = RN.write_mix(b, str(tmp_path / "mix.wav"))
    st, ev = CON.p_music({"master": out, "timeline": {"units": [{"start": s, "end": e} for s, e in [(0.5, 3.0), (6.5, 9.0), (12.0, 15.0)]]}}); assert st == CON.PASS, ev
    from whatifs import episode as EP
    seen = []; job2 = EP.Job(vo=types.SimpleNamespace(duration=total, wav_path=vp), ep="EPT6", events=[], design=dz, out=str(tmp_path), video="v.mp4", clip_sounds=pieces)
    import whatifs.render as _R
    orig = (_R.score, _R.write_mix, _R.mux)
    try:
        _R.score = lambda *a_, **k_: (seen.append(k_.get("clips")), np.zeros((10, 2)))[1]; _R.write_mix = lambda m, p, lufs=-14: p; _R.mux = lambda v_, a_, p: p
        job2.remix(-14); assert seen == [pieces]                                                                                  # a loudness fix re-mixes WITH the clips' sounds
    finally: _R.score, _R.write_mix, _R.mux = orig


# ------------------------------------------------------------------ the made Shorts (fake mode, the clip sound on)
def _made(tmp_path, setting, fmt, ep):
    live(setting); setting("MOTION_LADDER_ON", "TRUE"); _on(setting)
    sc = script(fmt); wd = str(tmp_path / ep); os.makedirs(wd)
    v = SH.voice(sc, ep, wd); pl = SEAT.shape(SH.plan(sc, v["timeline"], fmt), sc, fmt); m = SH.make(sc, v, pl, ep, wd)
    return sc, v, pl, m, wd


def _proof(sc, v, pl, m, wd, fmt, ep):
    """Every check of the made file passes with the clips' own sounds in it; the sound is really there; short_bed still fails a Short whose
    music is missing even with the clip sounds in it (it measures the music outside them). Returns the measured levels."""
    u = v["timeline"]["units"]; sd = pl["sounds"]; total = float(pl["seconds"])
    paid = [s for s in pl["shots"] if s.get("src") != "loop" and s.get("type") != "still"]
    assert 1 <= m.get("clip_sounds", 0) == len(sd["clips"]) <= len(paid) and all(c in sd["skip"] for c in sd["clips"]), (m.get("clip_sounds"), sd)
    assert sum(b - a for a, b in AB.bed_spans(u, pl)) >= CS.BED_MIN_S - 1e-9 or AB.bed_report(m["path"], u, pl).get("read") == "stems"      # SOUND S2: or the bed is read on the mix's stems
    fctx = {"ep": ep, "short_file": {"path": m["path"], "units": u, "sound": m["sound"], "format": fmt, "plan": pl}}
    rows = {r["feature"]: (r["status"], r["evidence"]) for r in CON.run("short_file", fctx, ep, write=False)["rows"]}
    for f in ("short_type", "short_open_move", "short_scenes", "short_bed", "short_moving", "short_first", "short_sound"): assert rows[f][0] == CON.PASS, (f, rows[f])
    lv = AB.bed_report(m["path"], u, pl); assert lv["problems"] == [] and AB.BED_UNDER[0] <= lv["under_db"] <= AB.BED_UNDER[1], lv
    pieces = CS.short_pieces(pl["shots"], m["parts"]["clips"], copy.deepcopy(pl), u, wd, ep); assert len(pieces) == m["clip_sounds"]      # kept: found again, nothing bought
    cuts = [float(x["start"]) for x in pl["scenes"][1:]]; plain = dict(sd); plain.pop("clips"); plain["skip"] = [s for s in sd["skip"] if s not in sd["clips"]]
    pb, _ = AB.music_bed(total, cuts, ep, os.path.join(wd, "plainbed.wav"), sounds=plain); pm = AB.mix(pb, v["wav"], os.path.join(wd, "plainmix.wav"), spans=u)      # BY DESIGN 27 Dec: the plain mix carries the same voice-band guard (voiceheard), so the difference read is the clips' sound alone
    made, sr = sf.read(m["parts"]["snd"]); base, _ = sf.read(pm); d = made[:, 0] - base[:, 0]
    inside = [(a + 0.35, b - 0.35) for a, b in sd["clips"] if b - a > 1.0]; outside = AB.bed_spans(u, pl)
    din = np.sqrt(np.mean(np.concatenate([np.square(d[int(a * sr):int(b * sr)]) for a, b in inside]))); dout = np.sqrt(np.mean(np.concatenate([np.square(d[int(a * sr):int(b * sr)]) for a, b in outside])))
    assert din > 5 * dout and din > 1e-3, (din, dout)                                                                        # the clip's own sound is in the made file, and only in its seconds
    n = len(made); nobed = os.path.join(wd, "nomusic.wav"); sf.write(nobed, np.zeros((n, 2), np.float32), sr)
    r = AB.bed_report(again(m, pl, os.path.join(wd, "nomusic.mp4"), snd=AB.mix(nobed, v["wav"], os.path.join(wd, "nomusicmix.wav"), clips=pieces)), u, pl)
    assert r["problems"] and any("no bed" in p or "under the voice" in p or "does not carry the bed" in p for p in r["problems"]), r                         # the clip sounds alone are no music bed: short_bed still fails
    for h in sd.get("hits") or []:                                                                                            # the moment stays the moment: the hit as loud as without the clip sounds,
        at = float(h["at"]); assert _rms(made[:, 0], at, at + 0.5, sr) >= 10 ** (-0.5 / 20) * _rms(base[:, 0], at, at + 0.5, sr), h      # and the clip sound hushed with the music before it
        assert _rms(d, at - AB.HUSH_S + 0.03, at - 0.03, sr) <= 0.35 * float(din), (h, _rms(d, at - AB.HUSH_S + 0.03, at - 0.03, sr), din)
    out = {k: lv[k] for k in ("voice_db", "bed_db", "under_db", "accent_db", "rise_db", "hit_db")}
    out["hit_mix_db_with_and_without_clip_sounds"] = [(round(20 * math.log10(_rms(made[:, 0], float(h["at"]), float(h["at"]) + 0.5, sr)), 1), round(20 * math.log10(_rms(base[:, 0], float(h["at"]), float(h["at"]) + 0.5, sr)), 1)) for h in sd.get("hits") or []]
    out["clip_sound_db_in_its_seconds"] = round(20 * math.log10(max(1e-9, float(din))), 1); out["clips_with_sound"] = f"{m['clip_sounds']} of {len(paid)}"
    out["bed_measured_s"] = round(sum(b - a for a, b in AB.bed_spans(u, pl)), 2); out["nomusic_problems"] = r["problems"]
    json.dump(out, open(os.path.join(wd, "levels.json"), "w")); print(f"TOOLS S1 levels, made {fmt}:", out)
    return out


def test_a_made_short_of_format_a_with_its_clips_own_sounds_passes_every_check_of_its_file(tmp_path, setting):
    sc, v, pl, m, wd = _made(tmp_path, setting, "A", "SHCSA")
    rows = _rows(); assert rows and sum(int(float(r["units"])) for r in rows) == sum(math.ceil(CS._probe(c) - 1e-6) for c in {c for s, c in zip(pl["shots"], m["parts"]["clips"]) if s.get("src") != "loop" and s.get("type") != "still"})
    _proof(sc, v, pl, m, wd, "A", "SHCSA")


def test_a_made_short_of_format_b_with_its_clips_own_sounds_passes_every_check_of_its_file(tmp_path, setting):
    sc, v, pl, m, wd = _made(tmp_path, setting, "B", "SHCSB")
    _proof(sc, v, pl, m, wd, "B", "SHCSB")


def test_switched_off_a_made_short_asks_for_no_clip_sound_and_mixes_as_today(tmp_path, setting, monkeypatch):
    """CLIP_SOUND_ON FALSE: no clip-sound call at all, the bed and the mix called exactly as on the base (no new argument), no new plan key - and
    with it on and every clip's sound failing, the made bed and mix are the same bytes as switched off (the fall-back is whole)."""
    asked, calls = [], []
    monkeypatch.setattr(CS, "sound_of", lambda *a, **k: asked.append(a) or None)
    mb, mx = AB.music_bed, AB.mix
    monkeypatch.setattr(AB, "music_bed", lambda *a, **k: (calls.append(("bed", sorted(k))), mb(*a, **k))[1])
    monkeypatch.setattr(AB, "mix", lambda *a, **k: (calls.append(("mix", sorted(k))), mx(*a, **k))[1])
    live(setting); setting("MOTION_LADDER_ON", "TRUE"); setting("CLIP_SOUND_ON", "FALSE")
    sc = script("A"); outs = []; vd = str(tmp_path / "voice"); os.makedirs(vd); v = SH.voice(sc, "SHCSOFF", vd)      # ONE voice for both (a cached take is read back as float32)
    for sw in ("FALSE", "TRUE"):
        setting("CLIP_SOUND_ON", sw); wd = str(tmp_path / sw); os.makedirs(wd)
        pl = SEAT.shape(SH.plan(sc, v["timeline"], "A"), sc, "A"); m = SH.make(sc, v, pl, "SHCSOFF", wd)
        outs.append((open(os.path.join(wd, "bed.wav"), "rb").read(), open(m["parts"]["snd"], "rb").read(), json.dumps(pl["sounds"], sort_keys=True), "clip_sounds" in m))
        if sw == "FALSE": assert asked == [] and calls == [("bed", ["sounds"]), ("mix", ["cuts", "spans"])], (asked, calls)      # BY DESIGN 27 and 28 Dec: spans and cuts are the voiceheard guard's clock, not clip-sound arguments
    assert asked and outs[0] == outs[1]                                                                                       # every clip failing = today's sound, byte for byte
    setting("CLIP_SOUND_ON", "FALSE"); assert CS.long_pieces(types.SimpleNamespace(segmeta=[{"i": 0, "clip": True, "f0": 0, "nf": 30}], shots=[{"type": "kling"}], units=[{}], files={"clips": {0: "x.mp4"}}, ep="E")) is None
    assert CS.prefetch([{"type": "kling"}], [{}], {"clips": {0: "x.mp4"}}, "E") == {} and CS.short_pieces([{"type": "kling", "start": 0, "end": 1}], ["x.mp4"], {}, [], str(tmp_path), "E") == []


# ------------------------------------------------------------------ QC MEND 15 Dec (the real run of 15 Dec, Short SH202612150312): the seed inside the model's range
# fal refused EVERY clip: 'fal result 422: {"detail":[{"type":"less_than_equal","loc":["body","seed"],"msg":"Input should be less than or equal to 65535", ...'
# - the seed of a clip is int(key[:7], 16) (up to 268,435,455) and went into the request unchanged; the offline stand-in had no such limit, so no test saw it.
def test_qc_mend_the_seed_sent_is_inside_the_models_range_and_the_same_every_time():
    a, b = CS.args("u", "rain", 2.0, 268435455), CS.args("u", "rain", 2.0, 268435455)
    assert isinstance(a["seed"], int) and 0 <= a["seed"] <= 65535 and a["seed"] == b["seed"], (a["seed"], b["seed"])      # the same clip, the same seed: its sound is the same
    assert all(0 <= CS.args("u", "rain", 2.0, s)["seed"] <= 65535 for s in (0, 1, 65535, 65536, 70000, 16 ** 7 - 1))


def test_qc_mend_a_clip_whose_key_gives_a_seed_above_the_range_gets_its_sound_from_the_stand_in(setting, tmp_path):
    """The real road of a seed (int(key[:7], 16)) for a clip whose key gives a seed above 65535: the stand-in, which refuses as the model does, accepts
    the request and the clip GETS its own sound (red on the args() of 955e2e5: the stand-in refused it and the clip kept the code-made sound)."""
    _on(setting); clip = _clip(str(tmp_path / "c0.mp4")); seed = int(CS.key(clip)[:7], 16)
    assert seed > 65535, seed
    p = CS.sound_of(clip, "waves slap the hull of a small boat", "SHQS1")
    assert p and p.endswith(".flac") and CS.loud(p), p
    assert len(_rows()) == 1                                                                                                  # one request, its row


def test_qc_mend_the_stand_in_refuses_a_seed_out_of_range_and_the_clip_keeps_the_code_made_sound(monkeypatch, setting, tmp_path):
    """The stand-in refuses seed 70000 as the model did (media.fal_run's 'fal result 422', less_than_equal) - before any row is written (fal bills no
    refused request); a make whose every clip is refused so finishes with the code-made sound under every clip, never raising out of the make."""
    with pytest.raises(RuntimeError, match=r"fal result 422: .*less_than_equal.*65535"): CS._fake_refusal(dict(CS.args("u", "rain", 2.0, 1), seed=70000))
    assert CS._fake_refusal(CS.args("u", "rain", 2.0, 70000)) is None                                                         # the seed args() sends is taken
    real = CS.args; monkeypatch.setattr(CS, "args", lambda url, text, sec, seed: dict(real(url, text, sec, seed), seed=70000))      # the request of 955e2e5, every clip
    lines = []; rl = CS.log; monkeypatch.setattr(CS, "log", lambda m, *a, **k: (lines.append(str(m)), rl(m, *a, **k))[1])
    _on(setting); clip = _clip(str(tmp_path / "c0.mp4"))
    assert CS.sound_of(clip, "rain", "SHQS2") is None and _rows() == [] and not CS._paid_before(clip, CS.key(clip))          # refused: no sound, no row, never marked paid
    said = [l for l in lines if l.startswith("no clip sound for c0.mp4 (fal result 422") and "less_than_equal" in l and l.endswith("the clip keeps the code-made sound")]
    assert len(said) == 1, lines
    sc, v, pl, m, wd = _made(tmp_path, setting, "A", "SHQS3")                                                                # a whole made Short, every clip refused
    assert os.path.isfile(m["path"]) and not m.get("clip_sounds") and not pl["sounds"].get("clips") and _rows() == [], (m.get("clip_sounds"), pl["sounds"].get("clips"))
    assert len([l for l in lines if "fal result 422" in l]) >= 2
