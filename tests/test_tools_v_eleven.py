"""tools PART V with its AMENDMENT 1 (the owner's items 624, 629, 632): ElevenLabs bought THROUGH FAL with the pipeline's FAL_KEY - no account, key
or plan of its own. V1 the voice (one take for a Short, chunks for a long video, the service's own word timings, the whole fall-back to Google's
voice), V2 the blind voice card, V3 a Short's music bed and moment sounds from a library, V4 the money, V5 the budget card, V6 the proof. All on
fal's documented reply shapes, offline (WI_FAKE): FAL_KEY is a dummy, nothing is bought, no real voice is made."""
import json, os, shutil
import numpy as np
import pytest
from whatifs import core, formats as FMT, shorts2 as SH, fakes as FK, tts_gemini as TG, voice as VO, costguard as CG, eleven as EL, notify as NT
from whatifs import governor as G, shortab as AB

DUMMY = "dummy-fal-key-for-tests"


def script(fmt="A", premise="What if the Moon left tonight?"):
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n"))


@pytest.fixture
def fal(monkeypatch, setting):
    """FAL_KEY present (a dummy), the voice cache off, and every request the stand-in of fal answers: [(model id, arguments)]."""
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("TTS_CACHE_ON", "FALSE"); seen = []; real = EL._fake
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")      # the tools join part B: the month's money pays every new tool (below its need a tool yields: tests/test_tools_partb_money.py)
    monkeypatch.setattr(EL, "_fake", lambda mid, args: seen.append((mid, dict(args))) or real(mid, args))
    return seen


def tts(seen): return [(m, a) for m, a in seen if "/tts/" in m]


def voice_of(sc, ep, tmp_path, fmt="A"):
    wd = str(tmp_path / ep); os.makedirs(wd, exist_ok=True)
    with FMT.short_using(fmt): return SH.voice(sc, ep, wd)


def rows(item_prefix):
    core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if str(r.get("item") or "").startswith(item_prefix)]


LONG = ("[DIRECTOR] Imagine the Moon is gone tonight. The tides fall quiet along every coast, and the sea simply waits.\n"
        "[SKEPTIC] Wait. Would anyone even notice by morning?\n"
        "[DIRECTOR] Fishermen would notice first. The water in the harbour would not rise at dawn. The boats would sit in the same mud, hour after hour, "
        "and the old men would stare at the posts and say nothing. Then the birds that feed on the tide line would circle and land and circle again.\n\n"
        "[DIRECTOR] By the second night the sky is darker than any of us has ever seen it. The Milky Way pours across it like spilled milk, and people "
        "go outside just to look up. Some of them are frightened. Some of them are amazed. Most of them are both at once, standing in the cold.\n"
        "[SKEPTIC] That sounds beautiful. What is the catch?\n"
        "[DIRECTOR] The catch is the spin. Without the Moon the Earth begins to wobble on its axis, slowly, over thousands of years.")


def long_blends():
    d = VO.Blend("director", {"am_puck": 1.0}, gvoice="Charon", gstyle="warm host")
    s = VO.Blend("skeptic", {"am_puck": 1.0}, gvoice="Kore", gstyle="dry skeptic")
    return d, {"DIRECTOR": d, "SKEPTIC": s}


# ------------------------------------------------------------------ V1/V6: pick = google, or no FAL_KEY = today's voice, byte for byte
def test_v1_pick_google_or_no_fal_key_is_todays_voice_byte_for_byte(tmp_path, monkeypatch, setting):
    setting("TTS_CACHE_ON", "FALSE")
    monkeypatch.setattr(VO, "_master", lambda src, dst: shutil.copyfile(src, dst))      # the master chain (unchanged) adds random room tone: compare what comes before it
    bodies = []; real = TG._fake_reply
    monkeypatch.setattr(TG, "_fake_reply", lambda body: bodies.append(json.dumps(body, sort_keys=True)) or real(body))
    called = []; monkeypatch.setattr(EL, "_fake", lambda mid, args: called.append(mid))
    def run(tag):
        out = {}
        for fmt in ("A", "B"):
            v = voice_of(script(fmt), "SHBYTE" + fmt, tmp_path / tag, fmt)
            out[fmt] = (open(v["wav"], "rb").read(), json.dumps(v["timeline"], sort_keys=True))
        d, sb = long_blends(); os.makedirs(tmp_path / tag / "long", exist_ok=True)
        r = VO.narrate(LONG, d, str(tmp_path / tag / "long" / "voice"), seed="EPBYTE", speaker_blends=sb)
        out["long"] = (open(r.wav_path, "rb").read(), open(r.timeline_path, encoding="utf-8").read())
        bed = AB.music_bed(31.0, [4.0, 9.5, 15.0], "SHBYTE", str(tmp_path / tag / "bed.wav"), sounds={"textures": [], "rise": [26.0, 28.0], "hits": [{"at": 28.3, "why": "verdict"}], "skip": []})
        out["bed"] = (open(bed[0], "rb").read(), bed[1])
        with FMT.short_using("A"): out["lines"] = json.dumps([CG.lines("short", fmt="A"), CG.lines("short", fmt="B"), CG.lines("long")], sort_keys=True)
        out["bodies"] = list(bodies); bodies.clear()
        return out
    base = run("nokey")                                                                     # FAL_KEY absent (the shipped pick is eleven): today's voice
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("VOICE_ENGINE_PICK", "google"); setting("ELEVEN_SOUND_ON", "FALSE")
    picked = run("google")                                                                  # the key present, his pick google, the sound switch off
    assert called == [] and not rows("eleven_")                                             # fal never asked for a voice or a sound, nothing paid
    for k in base:
        assert base[k] == picked[k], k                                                      # every byte of the voice, its timeline, the bed, the cost lines and the requests
    assert json.loads(base["A"][1])["engine"] == "gemini" and "eleven_voices" not in base["A"][1]
    monkeypatch.delenv("FAL_KEY"); setting("VOICE_ENGINE_PICK", "eleven"); setting("ELEVEN_SOUND_ON", "TRUE")
    assert not EL.picked() and not EL.wanted() and not EL.sound_on() and EL.sound_inr("A", 30) == 0      # the key absent: off whatever the cells say


def test_v1_no_new_secret_workflow_line_plan_or_sign_up_words():
    """AMENDMENT 1 a: no ELEVENLABS_KEY anywhere, no plan meter cells, no sign-up words; the voice and the sound go through the fal client."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for d in ("whatifs", ".github", "tools", "mission_control"):
        for dp, _dn, fs in os.walk(os.path.join(root, d)):
            for f in fs:
                if f.endswith((".py", ".yml", ".yaml", ".js", ".html", ".md")):
                    t = open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()
                    assert "ELEVENLABS_KEY" not in t and "ELEVEN_PLAN" not in t, os.path.join(dp, f)
    src = open(os.path.join(root, "whatifs", "eleven.py"), encoding="utf-8").read()
    assert "fal_buy(usd, mid, args" in src and "api.elevenlabs.io" not in src and "sign up" not in src.lower() and "subscription" not in src.lower()
    assert not any(k.startswith("ELEVENLABS") for k in core._SECRET_ENVS) if hasattr(core, "_SECRET_ENVS") else True


# ------------------------------------------------------------------ V1: a Short is ONE take on Eleven v4, directed with the documented tags
def test_v1_a_short_is_one_directed_take_on_eleven_v4_timed_by_the_services_own_word_timings(tmp_path, fal):
    sc = script("A"); v = voice_of(sc, "SHEL1A", tmp_path); tl = v["timeline"]; units = tl["units"]
    req = tts(fal); assert len(req) == 1, [m for m, _ in req]                               # ONE take: the guide is one speaker
    mid, a = req[0]
    assert mid == "elevenlabs/tts/eleven-v4" and a["voice"] == EL._voice_id("Darian") and a["output_format"] == "pcm_24000" and a["timestamps"] is True
    assert a["stability"] == 0.3 and isinstance(a["seed"], int) and len(a["text"]) <= EL.TEXT_MAX
    tags = set(t for t in __import__("re").findall(r"\[[^\]]+\]", a["text"]))
    assert tags and tags <= set(EL.TAGS_USED), tags                                          # only tags ElevenLabs' v4 page lists
    stressed = [u for u in units if u.get("stress")]
    assert stressed and all(u["stress"].upper() in a["text"] for u in stressed)             # the stressed word in capitals, in the request only
    assert [u["text"] for u in units] == [u.text for u in VO.parse_script(FMT.short_text(sc))]      # captions keep the words as written
    assert tl["engine"] == "eleven" and tl["align"].get("eleven") == len(units) and tl["eleven_voices"]["DIRECTOR"] == "Darian", tl["align"]      # MOVED by item 874 (desk P2, 22 Dec): one voice for every Short, was Brian (A) and Chris (B)
    assert tl["level"]["mode"] == "take"                                                     # levelled as ONE take, as Google's
    w = [x for u in units for x in u["words"]]; assert all(x["e"] >= x["s"] for x in w) and all(b["s"] >= a_["s"] for a_, b in zip(w, w[1:]))
    r = rows("eleven_tts"); assert len(r) == 1 and r[0]["provider"] == "fal" and int(r[0]["units"]) == len(a["text"]), r
    assert float(r[0]["inr"]) == pytest.approx(len(a["text"]) / 1000 * 0.08 * core.S("USD_INR", float), abs=0.01)
    assert not [x for x in core.store().rows("Cost_Log") if x.get("item") == "gemini_tts"]  # never two engines in one video
    vb = voice_of(script("B"), "SHEL1B", tmp_path, "B"); assert tts(fal)[-1][1]["voice"] == EL._voice_id("Darian") and vb["timeline"]["engine"] == "eleven"


def test_v1_a_long_video_goes_in_chunks_one_speakers_run_each_with_one_seed_and_stability(tmp_path, fal, setting):
    setting("ELEVEN_CHUNK_CHARS", "500"); d, sb = long_blends()
    r = VO.narrate(LONG, d, str(tmp_path / "voice"), seed="EPEL1", speaker_blends=sb)
    tl = json.load(open(r.timeline_path, encoding="utf-8")); req = tts(fal); units = tl["units"]
    assert tl["engine"] == "eleven" and len(req) >= 5 and all(len(a["text"]) <= 500 for _m, a in req), [len(a["text"]) for _m, a in req]
    assert len({a["seed"] for _m, a in req}) == 1 and len({a["stability"] for _m, a in req}) == 1      # one seed, one stability across the chunks
    ELD, LAW = EL._voice_id("Eldrin"), EL._voice_id("Lawrence")      # LASTING VOICES (22 Dec 2026, BY DESIGN): they follow George and Liam, asked by their ids
    assert {a["voice"] for _m, a in req} == {ELD, LAW} and tl["eleven_voices"]["SKEPTIC"] == "Lawrence"
    said = " ".join(a["text"] for _m, a in req)
    for u in units: assert u["text"].split()[0].upper() in said.upper()
    per = {}
    for _m, a in req: per.setdefault(a["voice"], []).append(a["text"])
    assert any("Wait." in t for t in per[LAW]) and not any("Wait." in t for t in per[ELD])      # each speaker's run of lines is its own request
    assert len(units) == len(VO.parse_script(LONG)) and all(u["words"] for u in units) and tl["tts_stats"]["chunks"] == len(req)
    setting("ELEVEN_VOICE_DIRECTOR", "George|Alice"); core.store().append("Cast", [{"id": "c1", "role": "host", "display_name": "Professor Ines Kore", "voice": "Charon", "gender": "female"}])
    assert EL.speakers(d, sb, "EPEL2")["DIRECTOR"] == "Alice"                               # the host's voice follows the cast member's gender


def test_v1_timestamps_of_both_documented_shapes_and_the_audio_tags_taken_out():
    words = [{"text": "[whispers]", "start": 0.0, "end": 0.0}, {"text": "The", "start": 0.1, "end": 0.2}, {"text": "MOON,", "start": 0.25, "end": 0.6}]
    chars = [{"char": c, "start_time": 0.1 + 0.05 * i, "end_time": 0.15 + 0.05 * i} for i, c in enumerate("The MOON,")]
    eleven = {"alignment": {"characters": list("The MOON,"), "character_start_times_seconds": [0.1 + 0.05 * i for i in range(9)],
                            "character_end_times_seconds": [0.15 + 0.05 * i for i in range(9)]}}
    for ts in (words, chars, eleven):
        w = EL.word_list(ts); assert [x[0] for x in w] == ["The", "MOON,"] and w[0][1] == pytest.approx(0.1), w
    assert EL.word_list(None) == [] and EL.word_list([{"x": 1}]) == []
    m = EL.map_units([("The", 0.1, 0.2), ("Moon", 0.25, 0.6), ("falls.", 0.7, 1.0), ("Then", 1.5, 1.7), ("silence.", 1.8, 2.2)], [["The", "Moon", "falls."], ["Then", "silence."]])
    assert [len(x) for x in m] == [3, 2] and m[1][0][1] == 1.5
    assert EL.map_units([("x", 0, 1)] * 5, [["The", "Moon", "falls"], ["far", "away", "now", "here"]]) is None      # timings that do not fit: not used


def test_the_real_replys_word_times_come_in_pieces_and_are_read_as_one():
    """24 Dec 2026: a real reply of elevenlabs/tts/eleven-v4 through fal, as it came (every one of 29 kept since 22 Dec has this shape): a LIST of pieces, each with its characters and their times. Not one word was read from it: the lines of a
    narration were cut at its pauses, 24 of 103 of them in the wrong place (a line's last words went to the next line)."""
    ts = [{"characters": list("[tearful] They point at"), "character_start_times_seconds": [0.0, 0.069, 0.086, 0.103, 0.12, 0.137, 0.149, 0.16, 0.171, 0.206, 0.24, 0.28, 0.32, 0.36, 0.4, 0.48, 0.528, 0.576, 0.624, 0.672, 0.72, 0.8, 0.92], "character_end_times_seconds": [0.069, 0.086, 0.103, 0.12, 0.137, 0.149, 0.16, 0.171, 0.206, 0.24, 0.28, 0.32, 0.36, 0.4, 0.48, 0.528, 0.576, 0.624, 0.672, 0.72, 0.8, 0.92, 1.04]},
        {"characters": list("... Tom"), "character_start_times_seconds": [1.04, 1.227, 1.413, 1.6, 1.6800000000000002, 1.8130000000000002, 1.947], "character_end_times_seconds": [1.227, 1.413, 1.6, 1.6800000000000002, 1.8130000000000002, 1.947, 2.08]},
        {"characters": list("."), "character_start_times_seconds": [2.08], "character_end_times_seconds": [2.4]}]
    w = EL.word_list(ts); assert [x[0] for x in w] == ["They", "point", "at...", "Tom."] and w[0][1] == 0.24 and all(a[2] <= b[1] + 0.05 for a, b in zip(w, w[1:]))
    assert [[x[0] for x in l] for l in EL.map_units(w, [["They", "point", "at..."], ["Tom."]])] == [["They", "point", "at..."], ["Tom."]] and EL.word_list([{"alignment": x} for x in ts]) == w

def test_the_practice_voice_answers_in_the_shape_of_the_real_one():
    """24 Dec 2026: the stand-in gave whole words, the seller gives pieces of characters: every practice film was cut right while no real one was."""
    ts = EL._fake("elevenlabs/tts/eleven-v4", {"text": "[tearful] They point at... Tom.", "voice": "Darian", "timestamps": True})["timestamps"]
    assert len(ts) > 1 and all(set(x) == {"characters", "character_start_times_seconds", "character_end_times_seconds"} and len({len(v) for v in x.values()}) == 1 for x in ts)
    assert "".join(c for x in ts for c in x["characters"]) == "[tearful] They point at... Tom." and [w[0] for w in EL.word_list(ts)] == ["They", "point", "at...", "Tom."]

def test_v1_no_timestamps_still_cuts_the_lines_and_keeps_elevenlabs(tmp_path, fal, monkeypatch):
    real = EL._fake
    monkeypatch.setattr(EL, "_fake", lambda mid, args: dict(real(mid, args), timestamps=None))
    v = voice_of(script("A"), "SHEL1N", tmp_path); tl = v["timeline"]
    assert tl["engine"] == "eleven" and "eleven" not in tl["align"] and all(u["words"] for u in tl["units"]), tl["align"]


# ------------------------------------------------------------------ V1: any failure = the WHOLE narration in Google's voice, said in the notes
def test_v1_a_failure_voices_a_whole_long_video_with_google_and_a_short_with_nobody(tmp_path, fal, monkeypatch, setting):
    n = []
    def boom(mid, args): n.append(mid); raise RuntimeError("fal result 503: busy (fake)")
    monkeypatch.setattr(EL, "_fake", boom)
    with pytest.raises(VO.NewVoiceOnce): voice_of(script("A"), "SHEL2A", tmp_path)              # MOVED by item 874: a Short waits for its own voice
    assert len(n) == core.S("ELEVEN_MAX_RETRIES", int) and not rows("eleven_tts") and not rows("gemini_tts"); n.clear()
    d, sb = long_blends(); film = lambda ep: json.load(open(VO.narrate(LONG, d, str(tmp_path / ep), seed=ep, speaker_blends=sb).timeline_path, encoding="utf-8"))
    tl = film("EPEL2A")
    assert tl["engine"] == "gemini" and tl["engine_note"].startswith("ElevenLabs voice failed, whole narration re-voiced with Google's voice"), tl["engine_note"]
    assert len(n) == core.S("ELEVEN_MAX_RETRIES", int) and not rows("eleven_tts") and tl["gemini_voices"]      # bounded tries, nothing paid, Google speaks it all
    n.clear(); monkeypatch.setattr(EL, "_fake", lambda mid, args: n.append(mid) or (_ for _ in ()).throw(RuntimeError("fal submit 401: no access (fake)")))
    assert film("EPEL2B")["engine"] == "gemini" and len(n) == 1                              # a refused request is not asked again


def test_v1_a_missing_or_refused_voice_gets_its_stand_in_and_a_note(tmp_path, fal, setting):
    notes = []; EL.speak("The Moon falls.", "Zed", EL.TTS["v4"], 7, episode="EPEL3A", notes=notes)      # MOVED by item 874: a long video's line (a Short is its own voice or none)
    assert tts(fal)[-1][1]["voice"] == EL._voice_id(EL.DEFAULT_VOICE) and "Zed" in notes[0], notes
    assert EL.resolve("Brian", EL.TTS["v4"]) == "Brian" and EL.resolve("brian", EL.TTS["v4"]) == "Brian"
    setting("SHORT_VOICE_D", "voice_el_v4|BROKEN-voice"); fal.clear(); notes.clear()
    import whatifs.eleven as E2
    E2._LIVE["v:" + EL.TTS["v4"]] = EL.DOC_VOICES + ("BROKEN-voice",)                         # listed, then refused by the service: asked once more in the closest voice
    try:
        EL.speak("The Moon falls.", "BROKEN-voice", EL.TTS["v4"], 7, episode="EPEL3B", notes=notes)
        assert [a["voice"] for _m, a in tts(fal)] == ["BROKEN-voice", EL._voice_id(EL.DEFAULT_VOICE)] and any("refused" in x for x in notes); fal.clear(); EL._GONE.clear()
        from tests.test_lasting_voices_22dec import refused
        refused("BROKEN-voice"); voice_of(script("A"), "SHEL3B", tmp_path)      # MOVED BY DESIGN (LASTING VOICES, 22 Dec 2026): a Short whose voice the seller REFUSES is spoken by the next of the three; before, by nobody. ONE VOICE (24 Dec 2026): ... once it was refused for three days
        assert [a["voice"] for _m, a in tts(fal)] == ["BROKEN-voice", EL._voice_id(EL.DEFAULT_VOICE)]
    finally: E2._LIVE.pop("v:" + EL.TTS["v4"], None)


def test_v1_the_cache_never_pays_twice_and_is_keyed_by_engine_model_voice_text_and_direction(tmp_path, fal, setting):
    setting("TTS_CACHE_ON", "TRUE"); sc = script("A")
    voice_of(sc, "SHEL4", tmp_path); voice_of(sc, "SHEL4", tmp_path / "again")
    assert len(tts(fal)) == 1 and len(rows("eleven_tts")) == 1                              # the same Short again: nothing bought
    setting("ELEVEN_MODEL", "turbo"); voice_of(sc, "SHEL4", tmp_path / "turbo")
    assert len(tts(fal)) == 2 and tts(fal)[-1][0] == "elevenlabs/tts/eleven-v4-turbo"       # another model: another request


# ------------------------------------------------------------------ V1 (d): the month stop and its ONE plain note
def test_v1_past_the_months_stop_a_long_videos_voice_is_googles_and_one_plain_note_tells_him(tmp_path, fal, setting):
    setting("ELEVEN_MONTH_USD", "6")      # THE ONE PR V1: ships 10; the door's mechanics are pinned at a stop of 6 (a pin moved by design)
    core.cost("eleven_tts", "fal", 70000, 5.99, "OLD"); core.flush_costs()
    assert EL.wanted() and EL.door(0.02)[0] is False                                        # the door: what is left cannot pay this narration
    d, sb = long_blends(); film = lambda ep: json.load(open(VO.narrate(LONG, d, str(tmp_path / ep), seed=ep, speaker_blends=sb).timeline_path, encoding="utf-8"))
    tl = film("EPEL5A")                                                                     # MOVED by item 874: the note and Google's voice are the long videos'
    assert tl["engine"] == "gemini" and "ElevenLabs" in tl["engine_note"] and not tts(fal)
    core.cost("eleven_tts", "fal", 1000, 0.02, "OLD"); core.flush_costs()
    assert EL.month_usd() >= 6 and not EL.wanted() and film("EPEL5B")["engine"] == "gemini"
    assert EL.wanted(short=True) and voice_of(script("A"), "SHEL5C", tmp_path)["timeline"]["engine"] == "eleven"      # a Short's stop is its month's plan
    EL.wanted(); EL.wanted()
    notes = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "voice_month"]
    assert len(notes) == 1 and "Google's voice" in notes[0]["text"] and "key" not in notes[0]["text"].lower() and NT.klass("voice_month") == NT.INFORM
    core.store().replace("Owner_Actions", [dict(r, status="ANSWERED") if r.get("kind") == "voice_month" else r for r in core.store().rows("Owner_Actions")])
    EL.wanted(); assert len([r for r in core.store().rows("Owner_Actions") if r.get("kind") == "voice_month"]) == 1      # once a month, read or not


def test_v1_the_doctor_row_is_honest(monkeypatch, setting):
    import inspect
    from whatifs import preflight as PF
    assert EL.doctor()[1].startswith("Google's voice speaks: no fal key")
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("VOICE_ENGINE_PICK", "google"); assert "VOICE_ENGINE_PICK" in EL.doctor()[1]
    setting("VOICE_ENGINE_PICK", "eleven"); core.cost("eleven_tts", "fal", 1000, 0.5, "X")
    ok, why = EL.doctor(); assert ok and "elevenlabs/tts/eleven-v4" in why and "USD 0.50 of the month's USD 10" in why, why      # THE ONE PR V1: the stop 6 -> 10 (a pin moved by design)
    assert 'add("voice pick", eok, ewhy, critical=False)' in inspect.getsource(PF.run)


# ------------------------------------------------------------------ V4: the money is true - priced by the engine in use, rows name fal
def test_v4_the_cost_model_prices_the_voice_by_the_engine_in_use_before_and_after(monkeypatch, setting):
    u = core.S("USD_INR", float); rt = 1 + core.S("TTS_RETAKES", int)
    def totals():
        with FMT.short_using("A"):
            a, b, lg = CG.total(CG.lines("short", fmt="A")), CG.total(CG.lines("short", fmt="B")), G.full_episode_inr()
        return {"short_A": a, "short_B": b, "long": lg, "month_4_long_12_shorts": round(4 * lg + 12 * (a + b) / 2, 2)}
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")      # the tools join part B: a month that pays every tool (below its need one yields)
    for k, v in (("SHORT_SHARE_S1", "0"), ("SHORT_SHARE_S2", "0"), ("SHORT_SHARE_S3", "0"), ("SHORT_SHARE_A", "50"), ("SHORT_SHARE_B", "50")): setting(k, v)      # h7: the sound line is for the formats planned this month
    before = totals()
    monkeypatch.setenv("FAL_KEY", DUMMY); after = totals()
    with FMT.short_using("A"): L = {l["key"]: l for l in CG.lines("short", fmt="A")}; LL = {l["key"]: l for l in CG.lines("long")}
    sec = (FMT.short_len("A")[0] + FMT.short_len("A")[1]) / 2
    assert L["voice"]["item"] == "eleven_tts" and L["voice"]["inr"] == pytest.approx(EL.chars(sec) / 1000 * 0.08 * u * rt, abs=0.01), L["voice"]
    assert LL["voice"]["item"] == "eleven_tts" and LL["voice"]["inr"] == pytest.approx(EL.chars(core.S("RUNTIME_MAX_SEC", float)) / 1000 * 0.08 * u * rt, abs=0.01)
    share = G.sound_line_usd() / core.S("SHORTS_PER_MONTH", int)      # the tools join part B (h7): an empty library - the month's sound line (the variety it lacks, at most ELEVEN_SOUND_USD_MONTH) over the month's Shorts
    assert G.sound_line_usd() == core.S("ELEVEN_SOUND_USD_MONTH", float) and G.sound_plan()["first_usd"] == pytest.approx(2 * (0.6 + 2.0 * 0.002 + 1.5 * 0.002) + 1.2, abs=0.001)      # the first pieces are no line (THIRD PR T11: + B's 120 s bed, USD 1.2 - moved BY DESIGN)
    assert L["sound"]["stage"] == "sound" and L["sound"]["inr"] == pytest.approx(share * u, abs=0.01), L["sound"]
    assert 12 * L["sound"]["inr"] <= core.S("ELEVEN_SOUND_USD_MONTH", float) * u * 12 / core.S("SHORTS_PER_MONTH", int) + 12 * 0.005 + 1e-9      # the line's rupees are rounded to the paisa
    assert "sound" not in LL                                                                 # a long video keeps its code-made bed
    assert CG.stage_of("eleven_tts", "fal") == "tts" and CG.stage_of("eleven_sound_music", "fal") == "sound" and CG.stage_of("kling", "fal") == "visuals"
    setting("ELEVEN_MODEL", "turbo"); assert CG.voice_inr(100) == pytest.approx(EL.chars(100) / 1000 * 0.04 * u * rt)
    setting("ELEVEN_MODEL", "v4"); setting("VOICE_ENGINE_PICK", "google"); assert CG.voice_inr(100) == pytest.approx(TG.est_inr(100) * rt)
    assert CG._compilation_lines(60, 2)[1]["unit_inr"] == pytest.approx(TG.est_inr(1.0) * rt, abs=1e-4)      # the compilation's commentary is Google's: priced so
    print("COST MODEL (Rs) before:", before, "after:", after, "voice line Short A after:", L["voice"]["inr"], "sound line:", L["sound"]["inr"], "long voice after:", LL["voice"]["inr"])


# ------------------------------------------------------------------ V2: the blind card - same lines, same direction, three ways, no brand
def test_v2_the_blind_card_three_takes_no_brand_and_his_tap_sets_the_engine(tmp_path, fal, monkeypatch, setting):
    import datetime as dt
    from whatifs import voice_trial as VL
    setting("TWO_SCREENS_ON", "TRUE"); setting("PHONE_SHAPE_ON", "TRUE"); setting("VOICE_TRIAL_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    calls = []; real = TG.synth
    monkeypatch.setattr(TG, "synth", lambda turns, voices, episode=None, **kw: calls.append((turns, kw.get("model"))) or real(turns, voices, episode, **kw))
    made = (core.now_utc() - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Specials", [{"ts": made, "id": "SHBL1", "kind": "short", "title": "The Moon Hits The Pacific", "premise": "What if the Moon fell?", "format": "A",
                                      "script": "In ten seconds the Moon touches the sea.\nYou feel the floor tilt under you.\nThe tide never comes back.",
                                      "status": "POSTED", "yt_id": "v1", "made": made}])
    out = VL.trial(short={"ok": True, "made": made})
    assert core.S("ELEVEN_TRIAL_AT") and not core.S("VOICE_TRIAL_AT") and VL.trial() == {}  # its own stamp, once
    req = tts(fal); assert [m for m, _ in req] == ["elevenlabs/tts/eleven-v4", "elevenlabs/tts/eleven-v4-turbo"] and len(calls) == 1, (req, calls)
    assert req[0][1]["text"] == req[1][1]["text"]                                            # the same lines with the same direction
    g = " ".join(TG._clean(x[1]) for x in calls[0][0]).upper()
    assert all(TG._clean(l).upper().rstrip(".") in g for l in ("In ten seconds the Moon touches the sea", "The tide never comes back"))
    row = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "voice_trial"][-1]
    btn = json.loads(row["buttons"]); assert [b[0] for b in btn] == ["Use 1", "Use 2", "Use 3"], btn
    for word in ("Eleven", "Google", "Pro", "Turbo"): assert word not in row["text"] and all(word not in b[0] for b in btn), word      # blind: no brand on the card
    assert row["text"].count("https://drive.google.com/file/d/") == 3 and "example.invalid" not in row["text"] and out["inr"] > 0 and "voice 1 stays" in row["default_action"]
    said = NT.answer(row["id"], btn[1][1]); assert core.S("VOICE_ENGINE_PICK") == "eleven" and core.S("ELEVEN_MODEL") == "turbo"
    reply = VL._answer(row, btn[1][1]); assert "Eleven v4 Turbo" in reply and "a month" in reply and f"Rs {VL.month_inr('eleven', 'turbo'):,.0f}" in reply, (said, reply)
    reply = VL._answer(row, btn[2][1]); assert core.S("VOICE_ENGINE_PICK") == "google" and "Google" in reply and "a month" in reply
    assert voice_of(script("A"), "SHBL2", tmp_path)["timeline"]["engine"] == "gemini"         # his pick holds
    VL._answer(row, btn[0][1]); assert core.S("VOICE_ENGINE_PICK") == "eleven" and core.S("ELEVEN_MODEL") == "v4"
    assert VL.month_inr("eleven", "turbo") < VL.month_inr("eleven", "v4")


def test_v2_with_pick_google_or_no_fal_key_the_card_is_exactly_the_k12_card(monkeypatch, setting):
    from whatifs import voice_trial as VL
    import inspect
    setting("VOICE_TRIAL_ON", "TRUE"); setting("TTS_CACHE_ON", "FALSE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    blind = []; monkeypatch.setattr(VL, "blind", lambda short=None: blind.append(1) or {})
    k12 = []; monkeypatch.setattr(VL, "_trial", lambda row: k12.append(row["id"]) or {"k12": True})
    import datetime as dt
    made = (core.now_utc() - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Specials", [{"ts": made, "id": "SHK12", "kind": "short", "title": "T", "script": "One line here.\nTwo lines here.", "status": "POSTED", "made": made}])
    assert VL.trial() == {"k12": True} and blind == []                                       # no key: the K12 card
    setting("VOICE_TRIAL_AT", ""); monkeypatch.setenv("FAL_KEY", DUMMY); setting("VOICE_ENGINE_PICK", "google")
    assert VL.trial() == {"k12": True} and blind == [] and k12 == ["SHK12", "SHK12"]        # the key with his pick google: the K12 card
    setting("VOICE_ENGINE_PICK", "eleven"); VL.trial(); assert blind == [1]
    assert 'if tl.get("engine") != engine' in inspect.getsource(VL._say)


# ------------------------------------------------------------------ V3: the bed and the two moment sounds from the library, bought once
SOUNDS = {"textures": [], "rise": [26.0, 28.0], "hits": [{"at": 28.3, "why": "verdict"}], "skip": [[26.0, 28.3], [28.05, 29.7]]}


def test_v3_the_library_is_read_before_anything_is_bought_and_a_piece_is_kept_and_reused(tmp_path, fal, setting):
    setting("ELEVEN_SOUND_VARIANTS", "1")
    with FMT.short_using("A"):
        p, kind = AB.music_bed(31.0, [4.0, 9.5, 15.0], "SHLIB1", str(tmp_path / "b1.wav"), sounds=SOUNDS)
        bought = [m for m, _ in fal]; lib = core.store().rows("Sound_Library")
        assert kind == "music" and sorted(bought) == sorted([EL.MUSIC, EL.SFX, EL.SFX]) and {r["kind"] for r in lib} == {"music", "rise", "hit"}, bought
        assert [a for m, a in fal if m == EL.MUSIC][0]["force_instrumental"] is True and [a for m, a in fal if m == EL.MUSIC][0]["music_length_ms"] == 60000
        assert {round(a["duration_seconds"], 1) for m, a in fal if m == EL.SFX} == {2.0, 1.5}
        assert len(rows("eleven_sound")) == 3 and all(r["provider"] == "fal" for r in rows("eleven_sound"))
        AB.music_bed(31.0, [4.0, 9.5, 15.0], "SHLIB1", str(tmp_path / "b1again.wav"), sounds=SOUNDS)      # the same Short made again: nothing bought
        AB.music_bed(31.0, [4.0, 9.5, 15.0], "SHLIB2", str(tmp_path / "b2.wav"), sounds=SOUNDS)           # another Short: the library is full (1 a kind) - re-used
        assert len(fal) == 3 and len(rows("eleven_sound")) == 3 and len(core.store().rows("Sound_Library")) == 3
        assert EL.sound_inr("A", 30) == 0                                                    # nothing left to buy: no sound line
    with FMT.short_using("B"):
        AB.music_bed(31.0, [4.0], "SHLIB3", str(tmp_path / "b3.wav"), sounds=SOUNDS); assert len(fal) == 6      # another mood: its own pieces
    import soundfile as sf
    x, sr = sf.read(p); assert sr == 48000 and x.shape[0] == int(31.0 * 48000)


def test_v3_any_piece_missing_or_the_caps_make_the_whole_bed_code_made(tmp_path, fal, monkeypatch, setting):
    import soundfile as sf
    def code(seed, name):
        setting("ELEVEN_SOUND_ON", "FALSE"); p = AB.music_bed(31.0, [4.0, 9.5], seed, str(tmp_path / name), sounds=SOUNDS)[0]; setting("ELEVEN_SOUND_ON", "TRUE"); return sf.read(p)[0]
    with FMT.short_using("A"):
        real = EL._fake
        monkeypatch.setattr(EL, "_fake", lambda mid, args: (_ for _ in ()).throw(RuntimeError("fal result 500 (fake)")) if mid == EL.SFX else real(mid, args))
        p = AB.music_bed(31.0, [4.0, 9.5], "SHMISS", str(tmp_path / "m.wav"), sounds=SOUNDS)[0]
        assert np.array_equal(sf.read(p)[0], code("SHMISS", "c.wav"))                       # the rise was not bought: the code-made sound, WHOLE
        monkeypatch.setattr(EL, "_fake", real)
        setting("ELEVEN_SOUND_USD_MONTH", "0.5"); n = len(rows("eleven_sound"))
        p = AB.music_bed(31.0, [4.0, 9.5], "SHCAP", str(tmp_path / "cap.wav"), sounds=SOUNDS)[0]
        assert np.array_equal(sf.read(p)[0], code("SHCAP", "c2.wav")) and len(rows("eleven_sound")) == n      # the sound's month cap: nothing bought
        setting("ELEVEN_SOUND_USD_MONTH", "1.5"); setting("ELEVEN_MONTH_USD", "6"); core.cost("eleven_tts", "fal", 60000, 4.5, "V"); core.flush_costs()      # THE ONE PR V1: the stop ships 10; pinned at 6 here
        assert EL.door(0.6, "sound")[0] is False and "voice keeps" in EL.door(0.6, "sound")[1]      # the voice has first call on the month's money
        monkeypatch.setattr(EL, "music", lambda pieces, n: np.asarray(pieces["music"][:n], np.float64) * 40)      # a bed so loud no accent stands out
        setting("ELEVEN_MONTH_USD", "50"); p = AB.music_bed(31.0, [4.0, 9.5], "SHLOUD", str(tmp_path / "loud.wav"), sounds=SOUNDS)[0]
        assert np.array_equal(sf.read(p)[0], code("SHLOUD", "c3.wav"))                      # the made file's check could not find an accent: code-made, whole


def made(fmt, ep, tmp_path, setting):
    from whatifs.org import shortseat as SEAT
    for k in ("CLIP_VALUE_ON", "SPLIT_ON", "FAL_HERO_MODEL", "PRICE_KLING_USD"): setting(k, core.DEFAULTS[k][0])
    setting("SHORT_SIGHTS_ON", "TRUE"); setting("MOTION_LADDER_ON", "TRUE")
    sc = script(fmt); wd = str(tmp_path / ep); os.makedirs(wd)
    with FMT.short_using(fmt):
        v = SH.voice(sc, ep, wd); pl = SEAT.shape(SH.plan(sc, v["timeline"], fmt), sc, fmt); m = SH.make(sc, v, pl, ep, wd)
    return sc, v, pl, m, wd


@pytest.mark.parametrize("fmt", ["A", "B"])
def test_v6_a_made_short_with_the_tools_live_passes_every_check_of_its_file(fmt, tmp_path, fal, setting):
    from whatifs import contract as CON
    ep = "SHTV" + fmt; sc, v, pl, m, wd = made(fmt, ep, tmp_path, setting); u = v["timeline"]["units"]
    assert v["timeline"]["engine"] == "eleven" and len(tts(fal)) == 1                       # the voice: ElevenLabs, one take
    assert {m_ for m_, _ in fal if "/tts/" not in m_} == {EL.MUSIC, EL.SFX} and m["sound"] == "music"      # the bed and its moments: ElevenLabs, from the library
    fctx = {"ep": ep, "short_file": {"path": m["path"], "units": u, "sound": m["sound"], "format": fmt, "plan": pl}}
    rows_ = {r["feature"]: (r["status"], r["evidence"]) for r in CON.run("short_file", fctx, ep, write=False)["rows"]}
    for f in ("short_type", "short_open_move", "short_scenes", "short_bed", "short_moving", "short_first", "short_sound"): assert rows_[f][0] == CON.PASS, (f, rows_[f])
    br = AB.bed_report(m["path"], u, pl); assert br["problems"] == [] and AB.BED_UNDER[0] <= br["under_db"] <= AB.BED_UNDER[1] and br["accents"] == br["changes"], br
    print(f"TOOLS V6 levels, made {fmt} (ElevenLabs voice, bed, rise and hit):", {k: br[k] for k in ("voice_db", "bed_db", "under_db", "accent_db", "rise_db", "hit_db")}, pl["sounds"])
    spent = {r["item"]: round(float(r["inr"]), 2) for r in rows("eleven_")}; print(f"TOOLS V6 paid rows, made {fmt}:", spent)
    assert all(r["provider"] == "fal" for r in rows("eleven_"))


# ------------------------------------------------------------------ V5: the budget card, once, with the cost model's month
def test_v5_the_budget_card_offers_the_months_need_once_and_his_tap_sets_his_budget_cells(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    assert EL.budget_card() == ""                                                            # no key: never
    monkeypatch.setenv("FAL_KEY", DUMMY); need, offer = EL.month_need_inr()
    assert need % 10 == 0 and offer == min(need, 6375), (need, offer)      # the tools join part B (h8): the month's need (to Rs 10), never above Rs 6,375 (his Rs 6,500 all-in less GitHub's most)
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    assert EL.budget_card() == "" and not core.S("ELEVEN_BUDGET_AT")                         # the present budget holds the need: never sent
    setting("BUDGET_FLOOR_INR", "1000"); setting("BUDGET_CEILING_INR", "1000"); need, offer = EL.month_need_inr()
    mk = core.now_utc().strftime("%Y-%m"); setting("MONTH_CAP_OVERRIDES", f"2020-01=10,{mk}=900")
    aid = EL.budget_card(); assert aid and EL.budget_card() == ""                            # once
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert row["kind"] == "voice_budget" and NT.klass("voice_budget") == NT.CARD and NT.group("voice_budget") == "money"
    assert row["text"].startswith(f"Set Rs {offer:,} a month for AI and services: it buys the new voice on all 4 long videos") and f"AI and services Rs {offer:,}, GitHub's machines at most Rs " in row["text"] and "Your Rs 20,000 for " in row["text"], row["text"]      # the tools join part B (h8): item 560's words; MONEY SCREEN (his item 1014): the whole Rs 20,000
    assert json.loads(row["buttons"]) == [[f"Set Rs {offer:,}", f"BUDGETSET {offer}"], ["Keep Rs 900", "BUDGETSET KEEP"]] and row["expires_at"]
    from whatifs import voice_trial as VL; VL.register()
    assert NT.HANDLERS["voice_budget"]("x", "BUDGETSET KEEP").startswith("kept") and core.S("BUDGET_CEILING_INR") == "1000"      # Keep: nothing changes
    assert NT.HANDLERS["voice_budget"]("x", "BUDGETSET 99999") == NT.UNDONE + "that is not the offered budget"      # UPDATE2 D10: "Not done: "
    NT.answer(aid, f"BUDGETSET {offer}")
    assert core.S("BUDGET_FLOOR_INR") == core.S("BUDGET_CEILING_INR") == str(offer) and core.S("MONTH_CAP_OVERRIDES") == f"2020-01=10,{mk}={offer}"
    assert G.cap_inr() == pytest.approx(offer)
    import inspect
    from whatifs import cli as CLI
    assert "EL11.budget_card()" in inspect.getsource(CLI)
