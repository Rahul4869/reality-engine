"""JOB 3 (Fable desk e60af892, 10 Dec 2026; NOTES/STEP1_WHAT_WINS/DECISION.md and the owner's verdict on the present Shorts) - the two formats of a
Short that win at this channel's size. FORMAT A "If this happened to you", with a clock: about eight scenes, each under the time passed, every
scene showing the thing the title asks about, big words, a music bed with an accent on every scene change, and a check that reads the MADE file
for each point. Every rule is proven both ways: it passes when kept and fails when broken. S1, S2 and S3 are untouched (their tests are theirs)."""
import json, re
from whatifs import allin as AI, core, contract as CON, formats as FMT, shorts2 as SH, fakes as FK, shortab as AB
from whatifs.org import shortseat as SEAT


def script(fmt="A", premise="What if the Moon left tonight?", before=""):
    """The offline writer's Short in a format (its second script when `before` names an earlier Short of the format)."""
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))


def story(sc, fmt="A"):
    return CON.p_short_story({"ep": "SHJ3", "short": {"script": sc, "format": fmt}})


def blur_bands(path, every=1.0):
    """J2 (the join): [(second, side, bottom)] of a made Short, one frame a second, in the two bands that never carry words (under the top words,
    above the captions: shorts2.LOOP_BAND; under the captions: 0.66 to 0.97 of the height) - the sharpness (mean |Laplacian| after a one-pixel
    smoothing) of the left and the right eighth of the width, the weaker of the two, and of the bottom strip (the last 6% of the height), each
    over the median eighth. A picture that fills the frame reads about 0.6 or more; a blurred band at an edge (the offline camera travelling off its
    picture, the desk's finding of 10 Dec) reads under 0.1."""
    import cv2, numpy as np
    cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS) or 30; n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); out = []
    for f in range(0, n, max(1, int(round(every * fps)))):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f); ok, fr = cap.read()
        if not ok: break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32); H, W = g.shape; L = np.abs(cv2.Laplacian(cv2.GaussianBlur(g, (0, 0), 1.0), cv2.CV_32F))
        band = np.vstack([L[int(H * SH.LOOP_BAND[0]):int(H * SH.LOOP_BAND[1])], L[int(H * 0.66):int(H * 0.97)]])
        cols = [float(band[:, int(W * i / 8):int(W * (i + 1) / 8)].mean()) for i in range(8)]; med = max(1e-6, float(np.median(cols)))
        out.append((round(f / fps, 1), round(min(cols[0], cols[-1]) / med, 2), round(float(L[int(H * 0.94):].mean()) / med, 2)))
    cap.release(); return out


def fills(path):
    r = blur_bands(path); return [x for x in r if min(x[1], x[2]) < 0.35], r


# ------------------------------------------------------------------ A1: format A is data; its writer is told the clock; the story check
def test_format_a_is_data_and_its_writer_is_told_the_scenes_the_clock_and_the_verdict():
    a = FMT.SHORTS["A"]
    assert (a["camera"], a["scenes"], a["caption_words"], a["ending"], a["label"]) == ("scenes", (7, 10), 2, "unfinished", "clock") and FMT.short_len("A") == (28.0, 35.0)
    assert "A" not in FMT.short_shares()                                                    # behind its cell until the pick is switched (piece A4)
    b = FMT.short_brief("A")
    for want in ("TIME PASSED", "exactly two words", '"label"', '"subject"', '"verdict"', "IF THIS"): assert want in b, want
    sc, other = script(), script(before="A: this tiny moon")
    for s in (sc, other):
        assert 7 <= len(s["beats"]) <= 10 and SH.valid(s, "A") == [] and FMT.short_kept_report(s, "A")["problems"] == [], s
        assert AB.story_report(s, "A")["problems"] == [] and SEAT.script_issues(s, "A") == [], (AB.story_report(s, "A"), SEAT.script_issues(s, "A"))
    assert FMT.likeness("\n".join(FMT.short_lines(sc)), "\n".join(FMT.short_lines(other))) < core.S("SHORT_SIMILAR_MAX", float)      # two A Shorts in a row are not alike
    assert SH.valid(sc) != [] and SH.valid(script("S1"), "S1") == []                         # eight beats are not the shape of S1-S3; S1's own shape is as before


def test_every_scene_follows_from_the_title_and_the_clock_climbs_or_the_short_gate_holds_it():
    sc = script(); st, ev = story(sc)
    assert st == CON.PASS and "8 scenes" in ev and "climbs" in ev, ev
    def broken(fn):
        s = json.loads(json.dumps(sc)); fn(s); return s
    rev = broken(lambda s: s["beats"][2].update(label="3 days"))                            # the clock runs backwards at scene 4
    away = broken(lambda s: s["beats"][4].update(picture="a quiet beach at sunset"))         # scene 5 does not show what the title asks about
    for s, needle in ((rev, "does not climb"), (away, "scene(s) 5 do not show the subject"), (broken(lambda s: s.update(verdict="the end of everything")), "exactly two words"),
                      (broken(lambda s: s["beats"][-1].update(line=s["beats"][-1]["line"].rstrip(".") + ".")), "left unfinished"),
                      (broken(lambda s: s["beats"][3].update(label="soon")), "carry no time passed"), (broken(lambda s: s.update(beats=s["beats"][:5])), "5 scenes (format A: 7 to 10)")):
        st, ev = story(s); assert st == CON.FAIL and needle in ev, (needle, ev)
        assert any(i.startswith("THE STORY: ") and needle in i for i in SEAT.script_issues(s, "A")), needle      # the writers' one fix is told exactly that
    res = story(script("S1"), "S1"); st, ev = res; assert st == CON.NA and ev.startswith("not part of format S1") and getattr(res, "part", True) is False, ev      # K2: written as not part
    rows = [{"feature": "short_story", "status": st, "evidence": ev, "part": False}]         # an S1 Short: the row is no check of it (contract.run writes part=False) - it stays a checked video
    assert SH._not_checked([{"rows": rows + [{"feature": "short_open", "status": CON.PASS, "evidence": "ok"}]}, {"rows": [{"feature": "short_moving", "status": CON.PASS, "evidence": "ok"}]}]) == ""
    assert ("short_story", "short") in [(f[0], f[1]) for f in CON.FEATURES]
    assert AB.clock_s("0.3 ms") == 0.0003 and AB.clock_s("3 minutes") == 180 and AB.clock_s("6 days") == 518400 and AB.clock_s("2 million years") > AB.clock_s("40 days") and AB.clock_s("soon") is None


# ------------------------------------------------------------------ A2: one picture a scene on the real voice, the clip seconds of today, no dearer
def live(setting):
    """The clip market as it runs live (as tests/test_pr14_short_pictures.py sets it): the hero model of the table, bought by the second."""
    for k in ("CLIP_VALUE_ON", "SPLIT_ON", "FAL_HERO_MODEL", "PRICE_KLING_USD"): setting(k, core.DEFAULTS[k][0])
    setting("SHORT_SIGHTS_ON", "TRUE")


def tl_of(sc, pace=0.33, lead=0.12, gap=0.42):
    """A voice timeline as the voice job makes it: one unit per sentence, a time for every word, `pace` seconds a word, `gap` between sentences."""
    from whatifs.voice import parse_script
    units, t = [], lead
    for line in FMT.short_lines(sc):
        for u in parse_script(f"[DIRECTOR] {line}"):
            ws = []
            for w in u.text.split(): ws.append({"w": w, "s": round(t, 3), "e": round(t + pace - 0.03, 3)}); t += pace
            units.append({"text": u.text, "start": ws[0]["s"], "end": ws[-1]["e"], "speaker": "DIRECTOR", "words": ws}); t += gap
    return {"units": units, "duration": round(t - gap + 0.6, 2)}


def test_a_short_of_format_a_is_planned_one_picture_a_scene_inside_today_s_clip_seconds_and_costs_no_more(setting):
    live(setting); sc = script(); t = tl_of(sc); u = t["units"]; pl = SEAT.shape(SH.plan(sc, t, "A"), sc, "A")
    shots = [s for s in pl["shots"] if s["src"] != "loop"]; keys = AB._content(sc["subject"])
    assert len(shots) == len(sc["beats"]) == len(pl["scenes"]) == 8 and pl["shots"][-1]["loop"] and pl["shots"][-1]["src"] == "loop", pl["shots"]
    assert shots[0]["start"] == 0.0 and shots[0]["type"] == "kling" and all(s["type"] in ("kling", "still") for s in shots)      # the first scene is a paid, moving clip
    assert all(u[i - 1]["end"] < shots[i]["start"] < u[i]["start"] for i in range(1, 8))                     # a scene changes in the pause before its sentence
    assert [s["label"] for s in shots] == [""] + [b["label"] for b in sc["beats"][1:]] and all(keys & AB._content(s["picture"]) for s in shots)
    paid = sum(float(s["buy"]) for s in shots if s["type"] == "kling"); assert 0 < paid <= core.S("SHORT_CLIP_S_MAX", float), paid      # the clip seconds of a Short of S1
    assert SEAT.shape_report(sc, "A", u, pl)["problems"] == [] and max(s["end"] - s["start"] for s in shots) <= 6.0
    assert SH.est_inr("A") <= SH.est_inr("S1") and SH.est_inr("A", pl) <= SH.est_inr("S1"), (SH.est_inr("A"), SH.est_inr("A", pl), SH.est_inr("S1"))      # no Short dearer than today's
    rows = {r["feature"]: (r["status"], r["evidence"]) for r in CON.run("short", {"ep": "SHJ3", "short": {"script": sc, "format": "A", "hook": "you_pov", "units": u, "plan": pl, "last": []}}, "SHJ3", write=False)["rows"]}
    for f in ("short_open", "short_plain", "short_shape", "short_kept", "short_story"): assert rows[f][0] == CON.PASS, (f, rows[f])
    assert rows["short_sights"][0] == CON.NA and rows["short_sights"][1].startswith("not part of format A"), rows["short_sights"]      # sights are no check of a scenes Short


# ------------------------------------------------------------------ A3: the made file - big words, the first seconds moving, the scenes, the bed
def made_a(tmp_path, setting, ep="SHJ3A"):
    import os
    live(setting); setting("MOTION_LADDER_ON", "TRUE")
    sc = script(); wd = str(tmp_path / ep); os.makedirs(wd)
    v = SH.voice(sc, ep, wd); pl = SEAT.shape(SH.plan(sc, v["timeline"], "A"), sc, "A"); m = SH.make(sc, v, pl, ep, wd)
    return sc, v, pl, m, wd


def again(m, pl, out, ass=None, snd=None):
    """The same made parts joined again with other captions or another sound (nothing bought)."""
    p = m["parts"]; return SH._assemble(pl["shots"], p["clips"], snd or p["snd"], ass or p["ass"], p["fd"], out, p["total"])


def moment_sounds(m, v, pl, wd, ep):
    """COMPANY C5 (audit S-d): the moment's sounds the plan names (shortab.moments) reach the made bed - each hit is in bed.wav and not in the same bed
    made without them - and the file's check short_bed still fails a Short with no bed, and one with the hits and the rise alone (the bed is measured
    where it is meant to sound). Returns the check's levels of the made file."""
    import os, numpy as np, soundfile as sf
    sd = pl["sounds"]; total = float(pl["seconds"]); cuts = [float(x["start"]) for x in pl["scenes"][1:]]
    made, sr = sf.read(os.path.join(wd, "bed.wav")); plain = sf.read(AB.music_bed(total, cuts, ep, os.path.join(wd, "plain.wav"))[0])[0]
    rms = lambda x: float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0
    for h in sd["hits"]:
        a, b = int((h["at"] + 0.15) * sr), int((h["at"] + 0.9) * sr)
        assert rms(made[a:b, 0] - plain[a:b, 0]) >= 0.05, (h, rms(made[a:b, 0] - plain[a:b, 0]))      # the hit is in the made bed (0 without the hand-over)
    assert sd["textures"] and rms(made[:, 0] - plain[:, 0]) > 0.01, sd                                   # ... and the place's texture under the scenes
    u = v["timeline"]["units"]; n = len(made)
    nobed = os.path.join(wd, "nobed.wav"); sf.write(nobed, np.zeros((n, 2), np.float32), sr)
    fx = AB._layers(n, dict(sd, textures=[]), ep, sr)[1]; only = os.path.join(wd, "moments.wav"); sf.write(only, np.stack([fx, fx], 1).astype(np.float32), sr)
    for bed, name in ((nobed, "nobed"), (only, "moments")):
        r = AB.bed_report(again(m, pl, os.path.join(wd, name + ".mp4"), snd=AB.mix(bed, v["wav"], os.path.join(wd, name + "mix.wav"))), u, pl)
        assert r["problems"] and r["under_db"] > AB.BED_UNDER[1], (name, r)
    lv = AB.bed_report(m["path"], u, pl)
    json.dump({k: lv[k] for k in ("voice_db", "bed_db", "under_db", "accent_db", "rise_db", "hit_db")}, open(os.path.join(wd, "levels.json"), "w"))      # the levels the desk reads
    return lv


def q(path):
    import os
    return ("'" + path.replace("\\", "/").replace(":", "\\:") + "'") if os.name == "nt" else path      # as `make` quotes a path on a Windows laptop


def test_a_made_short_of_format_a_has_big_words_moves_at_once_shows_its_scenes_and_a_bed_under_the_voice(tmp_path, setting):
    import os, subprocess
    from whatifs import specials as SP
    sc, v, pl, m, wd = made_a(tmp_path, setting); u = v["timeline"]["units"]
    tr = AB.type_report(m["path"], pl, u); assert tr["problems"] == [] and min(tr["cap_pct"], tr["top_pct"]) >= core.S("SHORT_TYPE_MIN_PCT", float), tr
    op = AB.open_report(m["path"]); assert op["problems"] == [] and op["moving"] == op["cells"] >= 5, op
    sr = AB.scenes_report(m["path"], pl, "A"); assert sr["problems"] == [] and sr["found"] == sr["planned"] == 8, sr
    br = AB.bed_report(m["path"], u, pl); assert br["problems"] == [] and br["accents"] == br["changes"] == 7 and AB.BED_UNDER[0] <= br["under_db"] <= AB.BED_UNDER[1], br
    assert m["sound"] == "music" and m["loop_diff"] <= SH.LOOP_MAX, m
    bad, r = fills(m["path"]); assert bad == [] and len(r) >= 29, (bad, r)                                          # J2: the picture fills the frame, every second
    fctx = {"ep": "SHJ3A", "short_file": {"path": m["path"], "units": u, "sound": m["sound"], "format": "A", "plan": pl}}
    rows = {r["feature"]: (r["status"], r["evidence"]) for r in CON.run("short_file", fctx, "SHJ3A", write=False)["rows"]}
    for f in ("short_type", "short_open_move", "short_scenes", "short_bed", "short_moving", "short_first", "short_sound"): assert rows[f][0] == CON.PASS, (f, rows[f])
    s1 = {r["feature"]: (r["status"], r["evidence"]) for r in CON.run("short_file", {"ep": "X", "short_file": dict(fctx["short_file"], format="S1")}, "X", write=False)["rows"]}
    assert all(s1[f][0] == CON.NA and s1[f][1].startswith("not part of format S1") for f in ("short_type", "short_open_move", "short_scenes", "short_bed")), s1
    # each point broken on the same made parts, and the file's check sees it
    small = SH._ass(v["timeline"], os.path.join(wd, "small.ass"), pl["promise"]["text"], *SP._vsize(), 0.38)                  # the present Shorts' words
    r = AB.type_report(again(m, pl, os.path.join(wd, "small.mp4"), ass=q(small)), pl, u); assert r["cap_pct"] < core.S("SHORT_TYPE_MIN_PCT", float) and any("captions are" in x for x in r["problems"]), r
    held = os.path.join(wd, "held.mp4"); W, H = SP._vsize()                                                                     # six still seconds (the owner's verdict)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", os.path.join(wd, "f0.png"), "-t", "6", "-vf", f"scale={W}:{H},format=yuv420p", "-r", "30", held], check=True)
    r = AB.open_report(held); assert r["moving"] == 0 and any("do not move" in x for x in r["problems"]) and any("no push" in x for x in r["problems"]), r
    r = AB.scenes_report(m["path"], dict(pl, scenes=pl["scenes"][:-1]), "A"); assert any("8 scenes found on the file, the plan holds 7" in x for x in r["problems"]), r
    loud = AB.mix(os.path.join(wd, "bed.wav"), v["wav"], os.path.join(wd, "loud.wav"), under_db=0)                         # a bed as loud as the voice
    r = AB.bed_report(again(m, pl, os.path.join(wd, "loud.mp4"), snd=loud), u, pl); assert r["under_db"] < AB.BED_UNDER[0] and any("under the voice" in x for x in r["problems"]), r
    flat, _ = AB.music_bed(float(pl["seconds"]), [], "SHJ3A", os.path.join(wd, "flat.wav"))                                  # no accent on a scene change
    r = AB.bed_report(again(m, pl, os.path.join(wd, "flat.mp4"), snd=AB.mix(flat, v["wav"], os.path.join(wd, "flatmix.wav"))), u, pl); assert r["accents"] < 7 and any("accent on" in x for x in r["problems"]), r
    lv = moment_sounds(m, v, pl, wd, "SHJ3A")                                                                                 # COMPANY C5: a hit on the verdict, a rise into it
    assert [h["why"] for h in pl["sounds"]["hits"]] == ["verdict"] and pl["sounds"]["hits"][0]["at"] == pl["scenes"][-1]["start"] and pl["sounds"]["rise"][1] < pl["scenes"][-1]["start"], pl["sounds"]
    print("COMPANY C5 levels, made A:", {k: lv[k] for k in ("voice_db", "bed_db", "under_db", "accent_db", "rise_db", "hit_db")}, pl["sounds"])


# ------------------------------------------------------------------ A4: from the merge on the Shorts are made in format A; S1-S3 stay behind their cells
def test_setup_switches_the_shorts_to_format_a_once_and_the_strategy_can_judge_it(setting):
    from whatifs import manage as MG
    from whatifs.org import strategy as STR, levers as LV
    st = core.store()
    assert MG.j3_short_formats(st) == ["SHORT_SHARE_A", "SHORT_SHARE_B", "SHORT_SHARE_C"] and FMT.short_shares() == {"A": 42, "B": 25, "C": 33} and core.S("JOB3_SHORTS_DONE").endswith(" was S1=40,S2=40,S3=20")      # PART B C: the decided mix (a pin moved BY DESIGN)
    setting("SHORT_SHARE_C", "0")      # PART B C: with C at 0, A and B turn by turn as before (the mix's draw: tests/test_format_c.py)
    assert {FMT.short_pick(f"SH{i}") for i in range(20)} == {"A", "B"} and FMT.short_pick("SH9", ["A"]) == "B" and FMT.short_pick("SH9", ["B", "A"]) == "A"      # turn by turn
    setting("SHORT_SHARE_S2", "30"); assert MG.j3_short_formats(st) == [] and FMT.short_shares() == {"S2": 30, "A": 42, "B": 25}      # never twice: a share moved after it stays
    assert set(FMT.SHORTS) >= {"S1", "S2", "S3"} and all(FMT.SHORTS[k]["status"] == "on" for k in ("S1", "S2", "S3"))      # S1-S3 stay in the code, behind their cells
    assert "SHORT_SHARE_A" in STR.rule_of("SHORT_SHARE_A")["keys"] and LV.owner_of("SHORT_SHARE_A") == LV.owner_of("SHORT_SHARE_B") == "D14" and "Short format A: 25%" in STR.WORDS["SHORT_SHARE_A"].format(new=25, old=50)


def test_the_long_video_opens_on_no_more_of_an_a_short_than_the_clip_seconds_of_a_short_of_s1():
    from whatifs import opening as OPEN
    units = [{"text": f"Line {i}.", "start": 3.0 * i, "end": 3.0 * i + 2.6} for i in range(12)]
    man = {"short": "SHA", "seconds": 30.0, "track": [{"clip": f"c{i}.mp4", "start": 3.75 * i, "end": 3.75 * (i + 1), "slow": 1.0} for i in range(8)]}      # eight scenes, 30 s
    assert max(OPEN.lay(units, man)) == 9                                                    # the footage of a Short of clips: the opening runs to its end, as today
    lay = OPEN.lay(units, dict(man, scenes=True))                                             # a Short of scenes hands over no more seconds than a Short of S1 (its clips)
    assert max(lay) == 7 and 3.0 * max(lay) + 3.0 <= core.S("SHORT_CLIP_S_MAX", float), lay


# ------------------------------------------------------------------ B1: format B is data - a numbered series told to you, a bar, one wrong way / right way
def test_format_b_is_a_numbered_series_with_a_bar_a_wrong_and_a_right_way_and_the_next_day(setting):
    b = FMT.SHORTS["B"]
    assert (b["camera"], b["scenes"], b["caption_words"], b["ending"], b["label"], b["turn"], b["top_s"]) == ("scenes", (12, 16), 2, "next_day", "hour", ("wrong", "right"), 2.0)
    assert FMT.short_len("B") == (50.0, 64.0)
    br = FMT.short_brief("B")
    for want in ("SERIES DAY", '"series"', "wrong", "right", '"bar"', "tomorrow", "07:00"): assert want in br, want
    sc = script("B")
    assert 12 <= len(sc["beats"]) <= 16 and sc["title"].endswith("(Day 1)") and SH.valid(sc, "B") == [] and FMT.short_kept_report(sc, "B")["problems"] == []
    assert AB.story_report(sc, "B")["problems"] == [] and SEAT.script_issues(sc, "B") == [], (AB.story_report(sc, "B"), SEAT.script_issues(sc, "B"))
    assert json.loads(FK.fake_reply("short_script", "PREMISE: What if the Moon left tonight?\nSHORT FORMAT: B\nSERIES DAY: 2\n"))["title"].endswith("(Day 2)")
    st, ev = story(sc, "B"); assert st == CON.PASS and "15 scenes" in ev, ev
    def broken(fn):
        s = json.loads(json.dumps(sc)); fn(s); return s
    for s, needle in ((broken(lambda s: s["beats"][4].update(label="06:00")), "clock of the day does not climb"),
                      (broken(lambda s: s.update(title="The Moon Is Gone")), "naming its part, Day 1"),
                      (broken(lambda s: s.update(day=2)), "naming its part, Day 2"),
                      (broken(lambda s: s["beats"][-1].update(line="And the night goes on, quiet and dark without the moon.")), "what tomorrow brings"),
                      (broken(lambda s: s.pop("bar")), "no bar")):
        st, ev = story(s, "B"); assert st == CON.FAIL and needle in ev, (needle, ev)
    two = broken(lambda s: s["beats"][9].update(role="wrong"))                               # a second wrong way: the format holds ONE turn
    assert any("with wrong then right once" in p for p in FMT.short_kept_report(two, "B")["problems"])
    assert AB.day_min("07:00") == 420 and AB.day_min("9:30 pm") == 1290 and AB.day_min("dusk") is None


def test_the_day_of_a_series_follows_the_b_shorts_made_on_its_premise():
    st = core.store(); p = "What if the Moon left tonight?"
    assert AB.day_of(p) == 1
    st.append("Specials", [{"id": "SHB1", "kind": "short", "format": "B", "premise": p, "status": "MADE", "made": "2026-12-01T00:00:00Z", "yt_id": "x"},
                           {"id": "SHA1", "kind": "short", "format": "A", "premise": p, "status": "MADE", "made": "2026-12-01T00:00:00Z", "yt_id": "y"}])
    assert AB.day_of(p) == 2 and AB.day_of("What if rain fell upward?") == 1                  # the A Short on the premise is no part of the series


# ------------------------------------------------------------------ B2: B made and checked on its file
def test_a_made_short_of_format_b_counts_its_fifteen_scenes_fills_its_bar_and_passes_every_check_of_its_file(tmp_path, setting):
    import os
    live(setting); setting("MOTION_LADDER_ON", "TRUE")
    sc = script("B"); wd = str(tmp_path / "b"); os.makedirs(wd)
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"): setting(k, dict(AI.cells(False))[k])      # THE CALENDAR (22 Dec 2026): at the limit his own tap writes (the smaller of its two), as the live month runs - at the seed limit the month is bridged from 1 January 2027, when Google's Flash costs twice as much (manage.N3_PRICES, "then"), and a Short buys 20 clip seconds, not 25
    v = SH.voice(sc, "SHJ3B", wd); u = v["timeline"]["units"]; pl = SEAT.shape(SH.plan(sc, v["timeline"], "B"), sc, "B")
    assert pl["promise"]["text"] == "DAY 1" and pl["bar"] == "PANIC" and len(pl["scenes"]) == 15 and FMT.short_len("B")[0] <= pl["seconds"] <= FMT.short_len("B")[1], pl["seconds"]
    paid = sum(float(s["buy"]) for s in pl["shots"] if s["type"] == "kling" and s["src"] != "loop"); assert 0 < paid <= core.S("SHORT_CLIP_S_MAX", float)
    from whatifs import costguard as CG                       # K11/K14 (MEND list; the desk, 13 Dec 2026, E2-3 (a)): the voice and the stranger's eye and ear are priced BY THE SECOND (the rise the month plan judges, never this rule)
    def est(f, pl=None):                                      # bar allows): B, the longest, pays a little more for them - the rule compares the making
        ls = CG.lines("short", fmt=f, shots=(pl or {}).get("shots"), seconds=(pl or {}).get("seconds"))
        return round(CG.total(ls) - sum(l["inr"] for l in ls if l["key"] in ("voice", "stranger", "stranger_ear")), 1)
    today = {f: est(f) for f in ("S1", "S2", "S3")}; shares = {"S1": 40.0, "S2": 40.0, "S3": 20.0}      # the mix of that day; the shares ship 0 since 25 Dec 2026 (B13)
    assert est("B", pl) <= est("B") <= max(today.values()), (est("B", pl), est("B"), today)      # no Short dearer to MAKE than today's dearest
    assert (est("A") + est("B")) / 2 <= sum(today[f] * shares[f] for f in today) / sum(shares.values()), (est("A"), est("B"), today)      # A and B turn by turn: no dearer a Short than today's mix
    assert SH.est_inr("B", pl) <= SH.est_inr("B")                                       # its real plan never dearer than its estimate (the stranger lines in both)
    m = SH.make(sc, v, pl, "SHJ3B", wd)
    text = open(os.path.join(wd, "captions.ass"), encoding="utf-8").read()
    assert "PANIC 100%" in text and "WRONG WAY" in text and "RIGHT WAY" in text and any(",Top," in ln and ln.endswith("}DAY 1") for ln in text.splitlines())
    fctx = {"ep": "SHJ3B", "short_file": {"path": m["path"], "units": u, "sound": m["sound"], "format": "B", "plan": pl}}
    rows = {r["feature"]: (r["status"], r["evidence"]) for r in CON.run("short_file", fctx, "SHJ3B", write=False)["rows"]}
    for f in ("short_type", "short_open_move", "short_scenes", "short_bed", "short_moving", "short_first", "short_sound"): assert rows[f][0] == CON.PASS, (f, rows[f])
    tr = AB.type_report(m["path"], pl, u); assert tr["problems"] == [] and tr["bar_pct"] >= core.S("SHORT_TYPE_MIN_PCT", float) and "the label over its bar" in rows["short_type"][1], (tr, rows["short_type"])      # J3
    assert "15 scenes counted" in rows["short_scenes"][1] and "an accent on 14 of 14" in rows["short_bed"][1], rows
    bad, r = fills(m["path"]); assert bad == [] and len(r) >= 50, (bad, r)                                          # J2: the picture fills the frame, every second
    lv = moment_sounds(m, v, pl, wd, "SHJ3B"); turn = next(s for s in pl["shots"] if s.get("role") == "wrong")              # COMPANY C5: a hit where the day turns, a rise into tomorrow
    assert [h["why"] for h in pl["sounds"]["hits"]] == ["turn"] and pl["sounds"]["hits"][0]["at"] == turn["start"] and pl["sounds"]["rise"][1] == pl["scenes"][-1]["start"], pl["sounds"]
    print("COMPANY C5 levels, made B:", {k: lv[k] for k in ("voice_db", "bed_db", "under_db", "accent_db", "rise_db", "hit_db")}, pl["sounds"])


# ------------------------------------------------------------------ COMPANY C3 (audit S6): the hook fits the format
def test_a_and_b_open_only_on_a_hook_their_writer_can_follow_and_s1_to_s3_keep_all_four(setting):
    """COMPANY C3: hook_for drew A and B a hook from all four archetypes - a number, a countdown or the verdict in the first sentence, which their
    brief forbids (the numbers live in the labels, the verdict is stamped last) - and the learning core then learned from a hook the writer could not
    follow. Each format names its hooks (formats.SHORTS "hooks"); hook_for draws only from them; the brief and the brain's tag get that hook. A format of
    one hook kind is never held for repeating it (format A and B turn by turn, the hook cannot rotate); S1-S3 rotate their four as before."""
    assert FMT.short_hooks("A") == FMT.short_hooks("B") == ("you_pov",) and all(FMT.short_hooks(f) == FMT.SHORT_HOOKS for f in ("S1", "S2", "S3"))
    two = [{"id": "SHB1", "format": "B", "hook": "you_pov"}, {"id": "SHA1", "format": "A", "hook": "you_pov"}]          # the last two Shorts: a B, then an A
    for brain in ("TRUE", "FALSE"):
        setting("BRAIN_ON", brain)
        for fmt in ("A", "B"):
            got = {SH.hook_for(fmt, h, f"SH20261211{i:04d}")["level"] for i in range(30) for h in ([], two)}
            assert got == {"you_pov"}, (brain, fmt, got)
            assert "HOOK ARCHETYPE (for the first sentence): you_pov" in FMT.short_brief(fmt, SH.hook_for(fmt, two, "SHC3")["level"])
            assert not [p for p in FMT.short_kept_report(script(fmt), fmt, "you_pov", two)["problems"] if "must rotate" in p], fmt
        s1 = {SH.hook_for("S1", [], f"SH20261211{i:04d}")["level"] for i in range(40)}
        assert s1 <= set(FMT.SHORT_HOOKS) and (len(s1) > 1 or brain == "FALSE"), s1
    assert any("must rotate" in p for p in FMT.short_kept_report(script("S1"), "S1", "you_pov", [{"id": "X", "format": "S1", "hook": "you_pov", "script": ""}])["problems"])


# ------------------------------------------------------------------ J1 (the join): the first sentence of A and B speaks to 'you'
def test_the_first_sentence_of_a_and_b_speaks_to_you_so_its_long_video_keeps_it_and_runs_no_hook_lab():
    """J1: a long video that opens on its Short's footage takes the Short's first sentence as its own first line only when that sentence holds a
    question or a 'you' (hooks.stake, V4's repair C25); otherwise it runs the hook lab - one call a long video did not make before this week. The
    writers of A and B are told so, each offline script keeps it, and a script that misses it is told in the writer's one fix - never held for it."""
    from whatifs import hooks as HK
    for fmt in ("A", "B"):
        assert "speaks to 'you'" in FMT.SHORT_BRIEF[fmt] and "speaks to 'you'" in FMT.short_brief(fmt), fmt
        for before in ("", f"{fmt}: this tiny moon"):
            sc = script(fmt, before=before); assert HK.stake(sc["beats"][0]["line"]), (fmt, sc["beats"][0]["line"])
        sc = script(fmt); sc["beats"][0]["line"] = re.sub(r"\byour\b", "the", sc["beats"][0]["line"], flags=re.I).capitalize()      # the same sentence, not said to 'you'
        assert not HK.stake(sc["beats"][0]["line"]), sc["beats"][0]["line"]
        assert AB.story_report(sc, fmt)["problems"] == [] and story(sc, fmt)[0] == CON.PASS, fmt            # never held for it
        iss = SEAT.script_issues(sc, fmt); assert len(iss) == 1 and iss[0].startswith("THE FIRST SENTENCE: ") and "'you'" in iss[0], iss
    assert AB.story_issues(script("S1"), "S1") == []                                                      # S1-S3 as before


# ------------------------------------------------------------------ J3 (the join; the desk's call, his item 619 "understandable"): words in groups
def _unit(text, t0):
    ws = text.split(); return {"text": text, "start": t0, "end": t0 + 0.4 * len(ws), "words": [{"w": w, "s": t0 + 0.4 * i, "e": t0 + 0.4 * (i + 1)} for i, w in enumerate(ws)]}


def test_captions_of_a_and_b_come_in_groups_of_two_or_three_words_and_one_word_only_ends_a_sentence(tmp_path):
    """J3: B showed ONE word at a time ("TO", "ON,"); A two, but a long pair a word at a time. Both formats: two or three words a group; a group of
    one word only as the last of its sentence; a group longer than the line is set smaller to fit it, never split into single words.
    JOIN5 (PR 15's online check, the real Anton: captions 3.9% of the frame): smaller only down to shortab.least_size (the floor by the MEASURED
    font); a pair too wide even there goes a word at a time - the one case a single word stands inside a sentence."""
    for fmt in ("A", "B"):
        assert FMT.SHORTS[fmt]["caption_words"] == 2, fmt
        units, t = [], 0.0
        for ln in [str(b["line"]) for b in script(fmt)["beats"]] + ["Gone. It is just gone, and everything everywhere disappears tonight."]:
            units.append(_unit(ln, t)); t = units[-1]["end"] + 0.3
        gs = AB.caption_groups(units, FMT.SHORTS[fmt]["caption_words"])
        assert [w for _, _, g in gs for w in g.split()] == [AB._clean(w).upper() for u in units for w in u["text"].split()], fmt      # every word, in order, once
        for a, e, g in gs:
            assert 1 <= len(g.split()) <= 3 and a < e, (fmt, g)
            if len(g.split()) == 1: assert re.search(r"[.!?]$", g), (fmt, g, [x[2] for x in gs])                     # one word only at the end of a sentence
    W, H = 1080, 1920
    pl = {"captions": {"words": 2}}
    text = open(AB.ass({"units": [_unit("Everything everywhere disappears tonight.", 0.0)]}, str(tmp_path / "c.ass"), pl, W, H), encoding="utf-8").read()
    caps = [ln.split(",,", 1)[1].split(",,", 1)[1] for ln in text.splitlines() if ",Cap," in ln]
    words = [re.sub(r"\{[^}]*\}", "", c) for c in caps]; m = pl["type"]; cap = m["sizes"]["Cap"]
    assert " ".join(words) == "EVERYTHING EVERYWHERE DISAPPEARS TONIGHT." and cap >= int(H * AB.CAP_FS), (words, cap)        # every word, in order; never under the designed size
    for c, w in zip(caps, words):                                                                                     # JOIN5: set smaller to fit the line, never under least_size
        s = int(c[4:c.index("}")]) if c.startswith(r"{\fs") else cap
        assert AB.least_size(H, m) <= s <= cap and AB._width(w, s, W, H, m) <= AB.avail_of(W), (c, s, AB.least_size(H, m))
    assert ("EVERYTHING EVERYWHERE" in words) == (AB._fits(W, H, m)("EVERYTHING EVERYWHERE") <= 1.0), words                    # the long pair stays one group only where it fits


def test_the_label_over_bs_bar_is_as_tall_as_the_words_and_short_type_measures_it(tmp_path):
    """J3: the "PANIC n%" label over B's bar was about 2.5% of the frame height (the least for words is SHORT_TYPE_MIN_PCT, 4); it is set as large
    as the top line, under the clock of the day and above its bar, and short_type measures it on the made file (the made B test reads it)."""
    import inspect
    assert AB.BAR_FS >= AB.TOP_FS and AB.LABEL_FS + 0.07 < AB.BAR_Y and AB.BAR_Y + AB.BAR_FS < AB.BAR_BOX_Y, (AB.BAR_FS, AB.BAR_Y, AB.BAR_BOX_Y)
    pl = {"captions": {"words": 2}, "scenes": [{"start": 0.0, "end": 4.0, "label": "", "role": "arrive"}], "seconds": 4.0, "loop_at": 4.0, "bar": "PANIC", "top_s": 2.0}
    text = open(AB.ass({"units": []}, str(tmp_path / "b.ass"), pl, 1080, 1920), encoding="utf-8").read()
    bar = [ln for ln in text.splitlines() if ln.startswith("Style: Bar,")][0]; assert int(bar.split(",")[2]) == pl["type"]["sizes"]["Bar"] >= int(1920 * AB.BAR_FS), bar      # JOIN5: by the measured font
    assert "bar_pct" in inspect.getsource(AB.type_report) and "bar_pct" in inspect.getsource(CON.p_short_type)
