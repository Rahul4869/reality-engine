"""THIRD PR T9 (the desk, 12 Dec 2026; NOTES/LIVE_AUDIT/THIRD_PR_BRIEF.md, DESK_STATE 1850-1864): W-e (a My line tap in the app says where to
type), TO-c (five rows the prompts and the record said wrongly), TV-b's first half (a Short's new voice gets a second try before Google speaks),
TV-e (a clip's sound is asked on its own fal address first), M-d (the month's even clip cut reaches every Short) and M-e (shortab.plan under a
bridge) - each proven both ways where it can break."""
import datetime as dt, json, os, subprocess
import pytest
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ W-e: a tap on WhatsApp or the dashboard carries no words
def test_w_e_a_my_line_tap_in_the_app_says_where_to_type_and_sends_no_second_ask(setting, monkeypatch):
    from whatifs import notify as NT, dash as DS, maker as MK
    from whatifs.org import verdicts as V
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    setting("OWNER_VERDICT_ON", "TRUE"); setting("MAKER_LINE_ON", "TRUE"); setting("OWNER_VERDICT_SINCE", (core.now_utc() - dt.timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    core.store().append("Ladder", [{"id": "SHW9E", "topic": "pillows", "title": "Pillow Short", "yt_id": "ytW", "state": "POSTED",
                                    "posted": (core.now_utc() - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")}])
    V.sync()
    def cards(): return [a for a in core.store().rows("Owner_Actions") if a.get("kind") == "maker_line" and a.get("episode_id") == "SHW9E"]
    a, = cards()
    ok, out = DS.route(f"ACT|{a['id']}|0")                                                                    # WhatsApp's and the dashboard's tap: the button's own payload
    assert ok and "A tap here carries no words" in out and "Owner_Verdicts tab, on the row of 'Pillow Short', under 'maker_line'" in out, out
    assert len(cards()) == 1 and next(x for x in cards())["status"] == "ANSWERED"                              # no second ask (it would carry no words either); the card left
    assert not str(next(r for r in core.store().rows("Owner_Verdicts") if r["ref"] == "SHW9E").get("maker_line") or "")
    MK.ask("SHW9E", "Pillow Short", key="makerline|SHW9E|mail"); b = [x for x in cards() if x["status"] in ("OPEN", "QUEUED")][0]
    assert "No words came with your tap" in NT.answer(b["id"], "LINE SHW9E")                                    # the e-mail's link: as before (its title can carry words)


# ------------------------------------------------------------------ TO-c: what the prompts and the record said wrongly
def test_to_c_a_hook_the_format_cannot_follow_never_reaches_its_brief():
    from whatifs import formats as FMT
    for f in ("A", "B", "C"):
        b = FMT.short_brief(f, "verdict_first")
        assert "HOOK ARCHETYPE (for the first sentence): you_pov" in b and "verdict_first" not in b, f        # the verdict once, at the end: one ending
    assert "HOOK ARCHETYPE (for the first sentence): verdict_first" in FMT.short_brief("S1", "verdict_first")  # a format that names no hooks keeps every one


def test_to_c_the_scenes_brief_says_bs_arrival_is_the_place_at_person_height():
    from whatifs import formats as FMT
    assert "close and bright (B's arrival: the place itself, at person height)" in FMT.SHORT_SCENES and "a person-height view of the place" in FMT.SHORT_BRIEF["B"]


def test_to_c_the_director_is_offered_only_the_moves_its_format_lets_through(setting, monkeypatch):
    from whatifs import prompts as P, path as PATH, room as RM
    assert P.fill(P.DIRECTOR).count("push_parallax | pull | drift | orbit | handheld | rack_focus | kb_roll | whip_settle") == 1      # the trial: word for word
    monkeypatch.setattr(PATH, "on", lambda: True); m = RM._moves()
    assert m == " | ".join(PATH.MOVES) and "pull" not in m and "kb_roll" not in m
    t = P.fill(P.DIRECTOR, moves=m); assert "\"camera\" = push_parallax | drift | handheld" in t and "| pull |" not in t and "kb_roll |" not in t
    monkeypatch.setattr(PATH, "on", lambda: False); assert RM._moves() == P.MOVES_ALL
    assert "moves=_moves()" in open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read()


def test_to_c_the_bible_asks_only_for_the_asks_its_format_carries(setting):
    from whatifs import prompts as P, formats as FMT
    whole = P.fill(P.BIBLE); assert all(f'"{k}":"a witty' in whole for k in ("like", "subscribe", "share"))      # the trial: all three, word for word
    one = P.fill(P.BIBLE, cta=P.bible_asks(("subscribe",))); assert '"subscribe":"a witty' in one and '"like":' not in one and '"share":' not in one
    assert '"cta":{}}' in P.fill(P.BIBLE, cta=P.bible_asks(()))                                                # a format with no ask: none asked of the bible
    setting("ENDINGS_ON", "TRUE"); assert P.bible_asks(FMT.asks("F1")) == P.BIBLE_ASKS["subscribe"] and P.bible_asks(FMT.asks("F3")) == ""          # F1 one ask, F3 none
    assert "cta=P.bible_asks(FMT.asks())" in open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read()


def test_to_c_the_viewers_seat_d13_words_say_what_every_short_does():
    from whatifs import shorts2 as SH
    seat = next(json.loads(l.rstrip().rstrip(",")) for l in open(os.path.join(ROOT, "whatifs", "org", "seed", "build.json"), encoding="utf-8")
                if '"key": "v2c.short_seat"' in l)
    for t in (seat["summary"], SH.__doc__):
        assert "every second an animated clip" not in t and "the last shot is the first clip returning" not in t, t[:200]
    assert "every second moving" in seat["summary"] and len(seat["summary"]) <= 400 and "where the format loops" in SH.__doc__


# ------------------------------------------------------------------ TV-b (first half, ruling A): the new voice's second try before Google speaks
DUMMY = "dummy-fal-key-for-tests"


@pytest.fixture
def down(monkeypatch, setting):
    """fal's stand-in answers every request but the new voice's (a 503 there); the month's money pays the new tools."""
    from whatifs import eleven as EL
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("TTS_CACHE_ON", "FALSE"); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    real = EL._fake
    monkeypatch.setattr(EL, "_fake", lambda mid, args: (_ for _ in ()).throw(RuntimeError("fal result 503: busy (fake)")) if "/tts/" in mid else real(mid, args))


def test_tv_b_a_shorts_first_run_never_lets_google_speak_and_its_second_does(tmp_path, down):
    from whatifs import shorts2 as SH, formats as FMT, fakes as FK, voice as VO
    sc = json.loads(FK.fake_reply("short_script", "PREMISE: What if the Moon left tonight?\nSHORT FORMAT: A\n"))
    wd = str(tmp_path / "v"); os.makedirs(wd)
    SH._FIRST_VOICE.add("SHT9V")
    try:
        with FMT.short_using("A"), pytest.raises(VO.NewVoiceOnce, match="first try"): SH.voice(sc, "SHT9V", wd)
    finally: SH._FIRST_VOICE.discard("SHT9V")
    with FMT.short_using("A"): tl = SH.voice(sc, "SHT9V", wd, "voice2")["timeline"]                          # not its first run: the stand-by speaks, as before
    assert tl["engine"] == "gemini" and tl["engine_note"].startswith("ElevenLabs voice failed") and VO.record(tl) == "gemini (stand-by)"


MOON = "What if the Moon left tonight?"


def test_tv_b_a_failed_short_keeps_its_script_and_is_voiced_first_on_the_next_run(monkeypatch, setting):
    from whatifs import shorts2 as SH, publish as PUB, notify as NT, voice as VO
    setting("SHORT_FORMAT_FORCE", "S1"); setting("PSYCHE_TAGS_ON", "FALSE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.store().append("Premise_Bench", [{"bench_id": "B9", "premise": MOON, "status": "READY", "combined": 9}])
    seen = {"write": 0, "voice": []}; real_w = SH.write
    monkeypatch.setattr(SH, "write", lambda *a, **k: (seen.__setitem__("write", seen["write"] + 1), real_w(*a, **k))[1])
    def voice(sc, ep, wd, sub="voice"):
        seen["voice"].append((ep, ep in SH._FIRST_VOICE, sc["title"]))
        if ep in SH._FIRST_VOICE: raise VO.NewVoiceOnce("the new voice failed its first try: 503 (fake)")
        raise RuntimeError("stopped after the second voice (the test)")
    monkeypatch.setattr(SH, "voice", voice)
    t0 = dt.datetime(2026, 12, 3, 6, 0, tzinfo=dt.timezone.utc)
    r = SH.run(force=True, publish=False, now=t0)
    row = next(x for x in core.store().rows("Specials") if x["id"] == r["id"])
    assert r["ok"] is False and r["skipped"] == "voice" and row["status"].startswith(SH.VOICE_WAITING) and int(float(row["voice_tries"])) == 1, (r, row)
    d = json.loads(row["draft"]); assert d["sc"]["title"] == row["title"] and d["topic"]["premise"] == MOON and seen["write"] == 1 and not row.get("made")
    assert SH.voice_waiting()["id"] == r["id"]
    r2 = SH.run(force=True, publish=False, now=t0 + dt.timedelta(hours=3))                                   # the next run: that row first, on its kept script
    assert seen["write"] == 1 and seen["voice"][-1] == (r["id"], False, row["title"]) and len(seen["voice"]) == 2, seen
    row2 = next(x for x in core.store().rows("Specials") if x["id"] == r["id"])
    assert r2["ok"] is False and row2["status"].startswith("FAILED") and int(float(row2["voice_tries"])) == 2 and SH.voice_waiting() is None
    assert len([x for x in core.store().rows("Specials") if x.get("kind") == "short"]) == 1                    # one row a Short, never a second


# ------------------------------------------------------------------ TV-e: the clip's sound asked on its own fal address first
def _clip(path, sec=2.0, sound=False):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=size=160x90:rate=10:duration={sec}"]
    if sound: cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={sec}", "-c:a", "aac", "-shortest"]
    subprocess.run(cmd + ["-c:v", "libx264", "-pix_fmt", "yuv420p", path], check=True, timeout=120); return path


def test_tv_e_the_clips_fal_address_is_kept_and_its_sound_is_asked_on_it_first(tmp_path, monkeypatch):
    import shutil
    from whatifs import media as MD, clipsound as CS, governor as G
    clip = _clip(str(tmp_path / "c1.mp4")); reply = _clip(str(tmp_path / "reply.mp4"), sound=True)
    assert MD.kept_url(clip) == "" and (MD.keep_url(clip, "not-an-address") or MD.kept_url(clip)) == ""
    MD.keep_url(clip, "https://v3.fal.media/files/x/clip.mp4"); assert MD.kept_url(clip) == "https://v3.fal.media/files/x/clip.mp4"
    asked = []
    def fal_run(model, args, timeout=None):
        asked.append(args["video_url"][:40])
        if args["video_url"].startswith("https://") and refuse: raise RuntimeError("fal 422: the address could not be read (fake)")
        return {"video": {"url": "https://v3.fal.media/files/x/with_sound.mp4"}}
    monkeypatch.setattr(CS, "FAKE", False); monkeypatch.setattr(G, "fal_allowed", lambda *a, **k: True); monkeypatch.setattr(CS, "model", lambda: "fal-ai/mmaudio-v2")
    monkeypatch.setattr(MD, "fal_run", fal_run); monkeypatch.setattr(MD, "_paid_dl", lambda url, path: shutil.copyfile(reply, path))
    refuse = False; tmp = str(tmp_path / "t"); os.makedirs(tmp)
    assert os.path.isfile(CS._buy(clip, 0.0, 2.0, "a bell", 1, "SHT9E", tmp)) and asked == ["https://v3.fal.media/files/x/clip.mp4"]      # nothing uploaded
    asked.clear(); refuse = True
    assert os.path.isfile(CS._buy(clip, 0.0, 2.0, "a bell", 1, "SHT9E", tmp)) and asked[0].startswith("https://") and asked[1].startswith("data:video/mp4;base64,")
    asked.clear(); refuse = False
    assert os.path.isfile(CS._buy(clip, 0.5, 1.5, "a bell", 1, "SHT9E", tmp)) and [a[:5] for a in asked] == ["data:"]      # a part of the clip: uploaded, as before
    core.flush_costs(); assert len([c for c in core.store().rows("Cost_Log") if c.get("item") == "clip_sound" and c.get("episode_id") == "SHT9E"]) == 3
    src = open(MD.__file__, encoding="utf-8").read(); assert "_paid_dl(url, path); keep_url(path, url)" in src and "_paid_dl(url_, path); keep_url(path, url_)" in src      # both doors of a fal clip keep its address


# ------------------------------------------------------------------ M-d: the month's even clip cut reaches a Short of a clip every second
def test_m_d_s3_and_sights_off_shorts_shrink_by_the_months_even_cut_and_only_then(setting, monkeypatch):
    from whatifs import shorts2 as SH, governor as G, costguard as CG, clips as CL
    from whatifs.org import shortseat as SEAT
    from tests.test_v12_short import good, tl
    cell = core.S("SHORT_CLIP_S_MAX", float)
    for fmt, sights in (("S3", "TRUE"), ("S1", "FALSE")):
        setting("SHORT_SIGHTS_ON", sights); sc = good(fmt); t = tl(sc)
        monkeypatch.setattr(G, "short_clip_s_max", lambda now=None: cell)
        whole = SH.plan(sc, t, fmt); n_whole = CG.short_shots(fmt)[0]
        assert all(s["type"] == "kling" for s in whole["shots"]), fmt                                          # a month not bridged: a clip every second, as before
        monkeypatch.setattr(G, "short_clip_s_max", lambda now=None: cell - 6.0)
        pl = SH.plan(sc, t, fmt); paid = [s for s in pl["shots"] if s["type"] == "kling" and s.get("src") != "loop"]
        was = sum(float(s["buy"]) for s in whole["shots"] if s["type"] == "kling" and s.get("src") != "loop")
        stills = [s for s in pl["shots"] if s["type"] == "still"]
        assert stills and all(s["bridge"] and s["move"] in SEAT.STILL_MOVES and s["buy"] == 0 for s in stills) and pl["shots"][0]["type"] == "kling", fmt
        assert was - 6.0 - CL.longest() <= sum(float(s["buy"]) for s in paid) <= was - 6.0 + 1e-6, fmt           # about six seconds less, the first clip kept
        shaped = SEAT.shape(pl, sc, fmt); assert [s["type"] for s in shaped["shots"]] == [s["type"] for s in pl["shots"]], shaped.get("seat")      # the seat takes them as moving
        assert CG.short_shots(fmt)[0] < n_whole, fmt                                                         # and the month's plan prices them so


# ------------------------------------------------------------------ M-e: shortab.plan under a bridge
def test_m_e_a_scenes_short_buys_fewer_clip_seconds_under_a_bridge_never_its_first(tmp_path, setting, monkeypatch):
    from whatifs import shorts2 as SH, shortab as AB, governor as G, fakes as FK, formats as FMT
    for k in ("CLIP_VALUE_ON", "SPLIT_ON", "FAL_HERO_MODEL", "PRICE_KLING_USD"): setting(k, core.DEFAULTS[k][0])
    setting("SHORT_SIGHTS_ON", "TRUE")
    sc = json.loads(FK.fake_reply("short_script", "PREMISE: What if the Moon left tonight?\nSHORT FORMAT: A\n")); wd = str(tmp_path / "a"); os.makedirs(wd)
    with FMT.short_using("A"): v = SH.voice(sc, "SHT9M", wd)
    def paid_s(cap):
        monkeypatch.setattr(G, "short_clip_s_max", lambda now=None: cap)
        pl = AB.plan(sc, v["timeline"], "A"); k = [s for s in pl["shots"] if s["type"] == "kling" and s.get("src") != "loop"]
        return sum(float(s["buy"]) for s in k), pl["shots"][0]["type"]
    cell = core.S("SHORT_CLIP_S_MAX", float); full, first = paid_s(cell); cut, first2 = paid_s(cell - 10.0); low, first3 = paid_s(0.0)
    assert 0 < cut < full <= cell and cut <= cell - 10.0 and first == first2 == first3 == "kling" and 0 < low <= cut, (full, cut, low)      # never under the first scene's clip


# ------------------------------------------------------------------ M-d follow-up (item 557): a bridge's saving is never a build's room
@pytest.mark.parametrize("mix", ({"S1": 40, "S2": 40, "S3": 20, "A": 0, "B": 0, "C": 0}, {"S1": 0, "S2": 0, "S3": 0, "A": 42, "B": 25, "C": 33}))
def test_m_d_a_poorer_month_cut_deeper_never_shows_more_room_for_a_build(setting, mix):
    from whatifs import governor as G
    from tests.test_partb_to import _month_short_by_a_little
    _month_short_by_a_little(setting)
    for f, w in mix.items(): setting(f"SHORT_SHARE_{f}", str(w))
    got = {}
    for bud in ("6000", "5000"):
        setting("BUDGET_FLOOR_INR", bud); setting("BUDGET_CEILING_INR", bud); G._YMEMO.clear()
        got[bud] = (G.build_room_inr(), G.build_room_inr(repair=True), (G.yields().get("bridge") or {}).get("clip_s_max"))
    assert got["5000"][2] is not None, got                                                      # the poorer month is bridged by shorter clips in every Short
    assert got["5000"][0] <= got["6000"][0] and got["5000"][1] <= got["6000"][1], got           # and never shows more room for a build or a repair
