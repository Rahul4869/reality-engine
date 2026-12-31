"""PR14 - the Short's pictures: a sight for every sentence, paid clips spread, moving stills between, a short loop, frame 1 measured, the gate."""
import json, os, subprocess
from whatifs import allin as AI, core, contract as CON, formats as FMT, shorts2 as SH, fakes as FK, costguard as CG, media as MD, motion as MOT
from whatifs.org import shortseat as SEAT

# SH202612070132 "The Cave Where Your Skin Fogs Up" (S1, 30.29 s): its four lines as written (RE_TOOLS/short_573_run.log) and where each beat began
FILM = [("picture", "Step inside, and your arms fog. This air is hotter than your blood. You're the cold glass now.",
         ["giant white crystal beams in a hot cave, steam rising off them, seen as you step inside", "the fog rolling over the crystal beams ahead, lit warm and bright",
          "a cold glass of water beading with drops on a sunlit table"]),
        ("consequence", "Sweat can't save you. The air's own water beads on your skin, and each breath pours heat in, not out.",
         ["sweat dripping off a crystal beam into the steam", "your own forearm close up, the air's water beading on the skin like on a cold window"]),
        ("consequence", "Ten minutes in, you stagger out into desert noon and shiver.", ["the white glare of the desert at noon past the cave mouth, a hard blue sky"]),
        ("question", "Behind you, giant crystals glitter. Would you go back in, knowing your arms fog the second you do?",
         ["giant crystal beams glittering in the cave behind you as you turn", "the dark cave mouth with the fog waiting inside"])]
BEATS_AT = (0.35, 8.5, 17.0, 21.0, 29.69)          # the voice's first word, the four beats (the brief's frame-by-frame reading), the last word; the file is 30.29 s

def film(sights=True):
    return {"title": "The Cave Where Your Skin Fogs Up", "promise": "Your skin fogs up",
            "beats": [dict({"role": r, "line": l, "picture": s[0]}, **({"sights": s} if sights else {})) for r, l, s in FILM]}

def film_tl():
    """A voice timeline on the film's own beat times: one unit per sentence (the voice's parser), the words spread evenly inside their beat."""
    from whatifs.voice import parse_script
    units = []
    for bi, (_r, line, _s) in enumerate(FILM):
        us = [u.text for u in parse_script(f"[DIRECTOR] {line}")]; a, e = BEATS_AT[bi] + (0.0 if bi == 0 else 0.1), BEATS_AT[bi + 1] - 0.15
        n = sum(len(t.split()) for t in us); per = (e - a - 0.2 * (len(us) - 1)) / n; t = a
        for x in us:
            ws = [{"w": w, "s": round(t + k * per, 3), "e": round(t + (k + 1) * per - 0.03, 3)} for k, w in enumerate(x.split())]
            units.append({"text": x, "start": ws[0]["s"], "end": ws[-1]["e"], "speaker": "DIRECTOR", "beat": bi + 1, "words": ws}); t = ws[-1]["e"] + 0.23
    return {"units": units, "duration": 30.29}

def old_film_plan():
    """What SH202612070132 showed (the brief's facts): four pictures, all four a pair of the viewer's hands, the last nine seconds the first clip backwards."""
    pic = lambda i, t, b: {"i": i, "beat": b, "type": "kling", "src": "picture", "picture": t, "said": FILM[b][1], "body": True}      # one shot a beat: under the beat's whole line
    return {"seconds": 30.29, "shots": [dict(pic(0, "two open hands in a dark cave under a light beam", 0), start=0.0, end=8.5, buy=9),
                                         dict(pic(1, "cupped hands under a lamp, water drops on the fingers", 1), start=8.5, end=17.0, buy=10),
                                         dict(pic(2, "arms reaching to a bright canyon mouth", 2), start=17.0, end=21.0, buy=5),
                                         {"i": 3, "beat": 3, "type": "kling", "src": "loop", "loop": True, "start": 21.0, "end": 30.29, "picture": "two open hands in a dark cave under a light beam",
                                          "said": FILM[3][1], "body": True, "buy": 0}]}

def live(setting):
    """The clip market as it runs live: the hero model of the table (CLIP_MODELS), bought by the second (the older tests buy 5-second clips at a flat price)."""
    for k in ("CLIP_VALUE_ON", "SPLIT_ON", "FAL_HERO_MODEL", "PRICE_KLING_USD"): setting(k, core.DEFAULTS[k][0])

def on(setting): live(setting); setting("SHORT_SIGHTS_ON", "TRUE")

def test_the_old_film_reads_red_on_every_measure_of_the_new_gate(setting):
    on(setting); r = SEAT.sights_report(old_film_plan(), "S1", film_tl()["units"])
    assert (r["sights"], r["per_30s"], r["hold_s"], r["repeat_pct"], r["alike"], r["off_line"]) == (3, 3.0, 9.3, 30.7, 3, 1), r
    assert len(r["problems"]) == 5 and "3 per 30 s (at least 8)" in r["problems"][0] and "stays 9.3 s (at most 3.5 s)" in r["problems"][1], r
    assert not any("frame 1" in p for p in r["problems"])                     # frame 1 = hands passes the subject rule: its hook names the arms
    dark = __import__("numpy").full((640, 360), 18, dtype="uint8"); lt = SEAT.light(dark); assert lt["ok"] is False and lt["luma"] == 18.0      # a near-black frame 1 is under the floor

def test_the_film_sentences_plan_a_sight_every_few_seconds_inside_the_old_paid_seconds(setting):
    on(setting); sc = film(); tl = film_tl(); pl = SEAT.shape(SH.plan(sc, tl, "S1"), sc, "S1"); shots = pl["shots"]; body = [s for s in shots if s.get("body")]
    new = [s for s in shots if s["src"] != "loop"]; clips = [s for s in new if s["type"] == "kling"]; stills = [s for s in new if s["type"] == "still"]
    assert pl["sights"] and shots[0]["start"] == 0.0 and shots[0]["type"] == "kling" and shots[0]["src"] == "picture" and not shots[0]["body"]
    assert 10 <= len(new) <= 12 and len(clips) == SEAT.clip_count() == 5 and len(stills) == len(new) - 5, [(s["type"], s["start"], s["end"]) for s in shots]
    assert all(s["end"] - s["start"] <= 3.5 + 1e-6 for s in shots) and all(a["end"] == b["start"] for a, b in zip(shots, shots[1:])) and shots[-1]["end"] == 30.29
    assert shots[-1]["loop"] and shots[-1]["end"] - shots[-1]["start"] <= 1.5 + 1e-6 and shots[-1]["slow"] == 1.0
    assert all(s["move"] in SEAT.STILL_MOVES for s in stills) and all(a.get("move") != b.get("move") for a, b in zip(stills, stills[1:]))
    assert [s["said"] for s in body] == ["The air's own water beads on your skin, and each breath pours heat in, not out."]      # hands only where a line is about them
    assert all("crystal" in s["picture"] for s in shots if "crystals glitter" in s["said"])                                        # the best sight is on screen when it is named
    assert SEAT.sights_report(pl, "S1", tl["units"])["problems"] == [] and SEAT.shape_report(sc, "S1", tl["units"], pl)["problems"] == []
    assert SEAT.open_report(sc, tl["units"], pl)["problems"] == [] and pl["seat"] == []                                       # the seat repairs nothing: no still turned into a clip
    m = SEAT.m_shape(pl); assert (m["paid_clips"], m["stills"], m["loop"]) == (5, len(stills), 1)
    L = {l["key"]: l for l in CG.lines("short", fmt="S1", shots=shots, seconds=pl["seconds"])}
    assert L["hero_clips"]["n"] == 25 and L["hero_clips"]["calls"] == {"clip_kling": 5} and L["pictures"]["n"] == len(new) + 1          # every sight a picture, one remake of frame 1
    assert SH.plan(sc, tl, "S1") == SH.plan(json.loads(json.dumps(sc)), json.loads(json.dumps(tl)), "S1")                             # pure: same script and timeline, same plan

def test_the_estimate_before_a_plan_counts_the_sights_and_never_less_than_a_plan(setting):
    on(setting); est = {l["key"]: l["n"] for l in CG.lines("short", fmt="S1")}
    assert est["hero_clips"] == 25 and est["pictures"] == 15, est            # S1 may be 35 s long: 14 sights and one remake of frame 1
    sc = film(); pl = SH.plan(sc, film_tl(), "S1"); assert SH.est_inr("S1", pl) <= SH.est_inr("S1") + 0.05          # the plan never costs more than was said before it
    setting("SHORT_SIGHTS_ON", "FALSE"); assert {l["key"]: l["n"] for l in CG.lines("short", fmt="S1")}["pictures"] == 4

def test_switch_off_and_the_one_move_format_keep_the_old_plan(setting):
    live(setting); sc = film(sights=False); tl = film_tl(); old = SH.plan(sc, tl, "S1")
    assert "sights" not in old and all(s["type"] == "kling" for s in old["shots"]) and len(old["shots"]) <= 5 and old["shots"][-1]["end"] - old["shots"][-1]["start"] > 8
    on(setting); s3 = SH.plan(sc, tl, "S3"); assert "sights" not in s3 and all(s["type"] == "kling" for s in s3["shots"])
    assert "na" in SEAT.sights_report(s3, "S3") and "one continuous camera move" in SEAT.sights_report(s3, "S3")["na"]
    setting("SHORT_SIGHTS_ON", "FALSE"); assert "na" in SEAT.sights_report(SH.plan(film(), tl, "S1"), "S1")

def test_a_still_without_the_switch_is_made_a_clip_again_and_is_not_a_moving_picture(setting):
    on(setting); sc = film(); tl = film_tl(); pl = SH.plan(sc, tl, "S1"); setting("SHORT_SIGHTS_ON", "FALSE")
    assert any("is not animated" in p for p in SEAT.shape_report(sc, "S1", tl["units"], pl)["problems"])
    assert all(s["type"] == "kling" for s in SEAT.shape(pl, sc, "S1")["shots"])

def test_the_writer_is_asked_for_a_sight_per_sentence_and_the_offline_writer_gives_them(setting):
    on(setting); b1, b3 = FMT.short_brief("S1", "you_pov"), FMT.short_brief("S3", "you_pov")
    assert "SIGHTS." in b1 and '"sights"' in b1 and "eye level" not in b1 and "where natural" not in b1 and "PICTURES." in b3 and "SIGHTS." not in b3
    good = json.loads(FK.fake_reply("short_script", "PREMISE: What if the Moon left tonight?\nSHORT FORMAT: S1\n"))
    assert all(len(b["sights"]) == len(SEAT.sentences(b["line"])) for b in good["beats"]) and SEAT.script_issues(good, "S1") == []
    bad = film(); bad["beats"][2]["sights"] = ["your own hands shading your eyes from the desert", "x"]
    iss = [i for i in SEAT.script_issues(bad, "S1") if i.startswith("THE SIGHTS")]; assert len(iss) == 1 and "beat 3 has 1 sentence(s) and 2 sight(s)" in iss[0] and "hands" in iss[0]
    setting("SHORT_SIGHTS_ON", "FALSE"); assert "SIGHTS." not in FMT.short_brief("S1", "you_pov") and "eye level" in FMT.short_brief("S1", "you_pov")

def test_the_camera_library_draws_an_upright_still_at_the_shorts_size_with_no_grade(tmp_path):
    from whatifs import render as RN, path as PTH
    img = MD.fake_image(str(tmp_path / "f.png"), 360, 640, "s"); out = str(tmp_path / "c.mp4")
    RN.parallax_segment(img, out, 40, "s", energy="high", move="orbit", pool=PTH.MOVES, size=(360, 640))
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,nb_frames", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    assert pr.split(",")[:2] == ["360", "640"] and int(pr.split(",")[2]) == 40, pr

def test_a_short_of_sights_is_made_moves_in_every_half_second_loops_and_measures_frame_one(tmp_path, monkeypatch, setting):
    on(setting); setting("MOTION_LADDER_ON", "TRUE")
    calls = []; real = MD.animate
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"): setting(k, dict(AI.cells(False))[k])      # THE CALENDAR (22 Dec 2026): at the limit his own tap writes (the smaller of its two), as the live month runs - at the seed limit the month is bridged from 1 January 2027, when Google's Flash costs twice as much (manage.N3_PRICES, "then"), and a Short buys four clips, not five
    def anim(*a, **k): calls.append(k.get("seconds")); return real(*a, **k)
    monkeypatch.setattr(MD, "animate", anim)
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd)
    v = SH.voice(sc, "SHP14", wd); pl = SEAT.shape(SH.plan(sc, v["timeline"], "S1"), sc, "S1"); m = SH.make(sc, v, pl, "SHP14", wd)
    new = [s for s in pl["shots"] if s["src"] != "loop"]
    assert m["clips"] == len(calls) == 5 and m["pictures"] in (len(new), len(new) + 1) and m["loop_diff"] <= SH.LOOP_MAX, m
    assert all(os.path.exists(os.path.join(wd, f"c{s['i']}.mp4")) for s in pl["shots"])                       # every sight is a file: the kept footage and a long video's opening read them
    r = MOT.short_report(m["path"]); assert r["still"] == [] and r["cells"] >= 50, r                       # the moving stills move in every half second of the file
    assert m["first"]["ok"] and SEAT.light_of(m["path"])["ok"], (m["first"], SEAT.light_of(m["path"]))

def test_a_dark_first_picture_is_made_once_more_before_its_clip_is_bought(tmp_path, monkeypatch, setting):
    on(setting); made = []; real = MD.still
    def still(prompt, path, ep, seed=None, w=None, h=None, **k):
        made.append(seed); real(prompt, path, ep, seed=seed, w=w, h=h, **k)
        if seed == "SHD1|0":                                                   # the first picture comes out near black
            import cv2, numpy as np; cv2.imwrite(path, np.full((h, w, 3), 12, dtype=np.uint8))
        return path, None
    monkeypatch.setattr(MD, "still", still)
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd); v = SH.voice(sc, "SHD1", wd); pl = SH.plan(sc, v["timeline"], "S1")
    m = SH.make(sc, v, pl, "SHD1", wd)
    assert made[:2] == ["SHD1|0", "SHD1|0|light"] and m["first"]["remade"] and m["first"]["ok"] and m["pictures"] == len([s for s in pl["shots"] if s["src"] != "loop"]) + 1

def test_the_gate_holds_the_old_film_before_money_and_passes_the_new_plan(setting):
    on(setting); sc = film(); tl = film_tl(); units = tl["units"]; pl = SEAT.shape(SH.plan(sc, tl, "S1"), sc, "S1")
    st, ev = CON.p_short_sights({"short": {"script": sc, "format": "S1", "units": units, "plan": old_film_plan()}})
    assert st == CON.FAIL and "3 per 30 s" in ev and "9.3 s" in ev and "31% " not in ev and "30.7%" in ev, ev
    st, ev = CON.p_short_sights({"short": {"script": sc, "format": "S1", "units": units, "plan": pl}}); assert st == CON.PASS and "per 30 s" in ev, ev
    assert CON.p_short_sights({"short": {"script": sc, "format": "S3", "units": units, "plan": pl}})[0] == CON.NA
    setting("SHORT_SIGHTS_ON", "FALSE"); assert CON.p_short_sights({"short": {"script": sc, "format": "S1", "units": units, "plan": pl}})[0] == CON.NA

def test_frame_one_of_the_finished_file_is_judged_against_the_daylight_floor(tmp_path, setting):
    on(setting); setting("MOTION_LADDER_ON", "TRUE"); files = {}
    for name, colour in (("dark", "0x101010"), ("flat", "0x9a9a9a")):
        files[name] = str(tmp_path / f"{name}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={colour}:size=360x640:rate=30:duration=1", "-pix_fmt", "yuv420p", files[name]], check=True)
    files["good"] = str(tmp_path / "good.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=30:duration=1", "-pix_fmt", "yuv420p", files["good"]], check=True)
    rd = {k: CON.p_short_first({"short_file": {"path": p}}) for k, p in files.items()}
    assert rd["dark"][0] == rd["flat"][0] == CON.FAIL and "too dark or too flat" in rd["dark"][1] and rd["good"][0] == CON.PASS, rd
    setting("SHORT_SIGHTS_ON", "FALSE"); assert CON.p_short_first({"short_file": {"path": files["dark"]}})[0] == CON.NA

def test_the_two_checks_are_promises_about_the_show_owned_by_the_audience_seat():
    from whatifs.org import registry as REG, rnd as RND
    stage = {f[0]: f[1] for f in CON.FEATURES}; assert (stage["short_sights"], stage["short_first"]) == ("short", "short_file")
    assert [REG.check_owner(k) for k in ("short_sights", "short_first")] == ["D13", "D13"]
    assert RND.SHOW_CHECKS == 82 and all(k not in RND.ORG_CHECKS and k in RND.metrics() for k in ("short_sights", "short_first"))  # JOB 3: 75 -> 80 BY DESIGN (+ short_story, short_type, short_open_move, short_scenes, short_bed)

def test_the_real_production_makes_a_short_of_sights_that_passes_both_new_checks(monkeypatch, setting):
    import datetime as dt
    from tests.test_v12_short import _quiet, _bench, MOON, T0
    on(setting); setting("MOTION_LADDER_ON", "TRUE"); setting("SHORT_FORMAT_FORCE", "S1"); _quiet(monkeypatch); _bench(MOON)
    r = SH.run(force=True, publish=False, now=T0 + dt.timedelta(minutes=7)); assert r.get("ok"), r
    led = {x["feature"]: x for x in core.store().rows("Feature_Ledger") if x["episode_id"] == r["id"] and x.get("stage") != "public_door"}          # MOVED BY JOB 45: the Short's stills answer (stage public_door, the door's own row) is not a check of its gates
    assert led["short_sights"]["status"] == CON.PASS and led["short_first"]["status"] == CON.PASS and led["short_moving"]["status"] == CON.PASS, {k: (v["status"], v["evidence"][:90]) for k, v in led.items()}
    assert all(v["status"] in (CON.PASS, CON.NA) for v in led.values()), {k: (v["status"], v["evidence"][:90]) for k, v in led.items() if v["status"] not in (CON.PASS, CON.NA)}

def test_an_offline_short_clip_starts_on_the_picture_it_is_given(tmp_path):
    """PR14 short-pictures 2: a real clip starts on the picture it is given, so frame 1 of a Short is the picture make() measured before the buy.
    Offline, every clip drew a picture of its own from its motion words: the Short showed a picture no gate had measured. Now an offline SHORT
    clip starts on its picture, in the offline clip's own frame as before; a long video's offline clip is the old one; a one-grey card keeps a drawn one."""
    import cv2, numpy as np
    from PIL import Image
    W, H = core.S("STILL_W", int), core.S("STILL_H", int)
    def first(p):
        cap = cv2.VideoCapture(p); ok, fr = cap.read(); size = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))); cap.release(); assert ok; return fr, size
    pic = MD.fake_image(str(tmp_path / "f0.png"), 1040, 1872, "pic"); before = open(pic, "rb").read()
    fr, size = first(MD.animate(None, pic, "a slow first-person move forward", str(tmp_path / "c0.mp4"), "SHPR14", hero=True, seconds=2.6))
    assert size == (W, H) and open(pic, "rb").read() == before and not os.path.exists(str(tmp_path / "c0.mp4.start.jpg"))      # the clip's frame as before; the picture kept
    ww = round(H * 9 / 16); x0 = (W - ww) // 2; win = fr[:, x0:x0 + ww]                                                # the upright window the Short cuts from frame 1
    want = cv2.resize(cv2.imread(pic), (ww, H), interpolation=cv2.INTER_AREA); e = ww // 25
    assert float(np.mean(np.abs(win[:, e:-e].astype(np.float32) - want[:, e:-e].astype(np.float32)))) < 6.0                  # ... is the picture it was given
    g = cv2.cvtColor(win, cv2.COLOR_BGR2GRAY); r, m = SEAT.light(g), SEAT.light(cv2.cvtColor(want, cv2.COLOR_BGR2GRAY))
    assert abs(r["contrast"] - m["contrast"]) < 3 and abs(r["luma"] - m["luma"]) < 3, (r, m)                                 # the floor reads on the file what make() read on the picture
    old, _ = first(MD.fake_clip(str(tmp_path / "o.mp4"), W, H, "a slow first-person move forward", 3))
    land = MD.fake_image(str(tmp_path / "l0.png"), W, H, "pic")      # the join (JOIN3 F2): a long video's picture is landscape (STILL_W x STILL_H); since K0 (b570d4f) an UPRIGHT picture is a Short's whatever its id, so the upright one given here with an EP id was a Short's case, not a long video's
    lv, size = first(MD.animate(None, land, "a slow first-person move forward", str(tmp_path / "e.mp4"), "EPPR14", hero=True, seconds=2.6))
    assert size == (W, H) and float(np.mean(np.abs(lv.astype(np.float32) - old.astype(np.float32)))) < 0.5                    # a long video's offline clip: the old one
    card = str(tmp_path / "card.jpg"); Image.new("RGB", (1280, 720), (36, 36, 36)).save(card)                              # a one-grey placeholder: nothing a camera could move
    c = MD.animate(None, card, "a slow first-person move forward", str(tmp_path / "c2.mp4"), "SHPR14", hero=True, seconds=2.6); fr2, dur2 = MOT._read(c, MOT.REGION)
    assert min(x for _, x in MOT._cells(fr2, 0.0, dur2, MOT.GAP_SHORT)) > core.S("SHORT_CHANGE_MIN", float)                  # it keeps a drawn picture, and moves

# ------------------------------------------------------------------ PR14 step 3: the top words turn into the payoff; the best view for every sight
def viewed(views=(("close", "unseen", "close"), ("close", "eyes"), ("close",), ("unseen", "close")), payoff="Hotter than your blood", at=2):
    """The film with a view for every sight and a payoff said at its second sentence."""
    sc = film()
    for b, v in zip(sc["beats"], views): b["views"] = list(v)
    if payoff is not None: sc.update(payoff=payoff, payoff_at=at)
    return sc

def test_the_top_words_turn_into_the_payoff_when_its_sentence_starts(setting, tmp_path):
    on(setting); tl = film_tl(); u = tl["units"]
    pl = SH._plan_sights(viewed(), tl, "S1"); pay = pl["payoff"]
    assert pay == {"text": "Hotter than your blood", "at": round(u[1]["start"], 2), "until": pl["shots"][-1]["start"]} and pl["shots"][-1]["loop"]
    def ts(t): return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
    a = open(SH._ass(tl, str(tmp_path / "a.ass"), "YOUR SKIN FOGS UP", 1080, 1920, 0.2, payoff=pay), encoding="utf-8").read()
    assert [x for x in a.splitlines() if ",Hook,,0,0,0,," in x] == [f"Dialogue: 1,0:00:00.00,{ts(pay['at'])},Hook,,0,0,0,,YOUR SKIN FOGS UP",
                                                                  f"Dialogue: 1,{ts(pay['at'])},{ts(pay['until'])},Hook,,0,0,0,,HOTTER THAN YOUR BLOOD"]      # one after the other, never both
    b = open(SH._ass(tl, str(tmp_path / "b.ass"), "YOUR SKIN FOGS UP", 1080, 1920, 0.2), encoding="utf-8").read()
    c = open(SH._ass(tl, str(tmp_path / "c.ass"), "YOUR SKIN FOGS UP", 1080, 1920, 0.2, payoff=None), encoding="utf-8").read()
    assert b == c and "Dialogue: 1,0:00:00.00,0:00:02.60,Hook,,0,0,0,,YOUR SKIN FOGS UP\n" in b                       # no payoff: today's caption file, byte for byte
    assert "payoff" not in SH._plan_sights(viewed(payoff=None), tl, "S1") and not [i for i in SEAT.script_issues(viewed(), "S1") if i.startswith("THE PAYOFF")]
    for bad, why in ((dict(payoff="one two three four five six"), "6 words"), (dict(payoff="Your skin fogs up"), "repeats the promise"),
                     (dict(payoff_at=1), "names no sentence"), (dict(payoff_at=99), "names no sentence"), (dict(payoff=""), "no payoff")):
        sc = viewed(); sc.update(bad); iss = [i for i in SEAT.script_issues(sc, "S1") if i.startswith("THE PAYOFF")]
        assert len(iss) == 1 and why in iss[0] and "payoff" not in SH._plan_sights(sc, tl, "S1"), (bad, iss)              # one more reason in the one remake; still missing: no payoff
    b = FMT.short_brief("S1", "you_pov"); assert "PAYOFF." in b and '"payoff_at"' in b and "at most 6 words with the viewer in it" in b and "twelve-year-old" in b      # 1a: the promise written for the screen (the tighter 6 stands)
    setting("SHORT_PAYOFF_ON", "FALSE"); assert "payoff" not in SH._plan_sights(viewed(), tl, "S1") and "PAYOFF." not in FMT.short_brief("S1", "you_pov")
    assert not [i for i in SEAT.script_issues(viewed(payoff=None), "S1") if i.startswith("THE PAYOFF")]

def test_every_sight_gets_its_best_view_and_the_first_unseen_holds_a_paid_clip(setting):
    on(setting); tl = film_tl(); t = "the fog rolling over the crystal beams"
    ps = {v: SH._view_prompt(t, v) for v in ("close", "unseen", "eyes")}
    assert len(set(ps.values())) == 3 and ps["eyes"] == SH._sight_prompt(t) == SH._view_prompt(t)
    assert all("viewer's own eyes" not in ps[v] and "9:16" in ps[v] and "daylight" in ps[v] and "No text, no logo, no faces of people" in ps[v] for v in ("close", "unseen"))
    old, new = SH._plan_sights(film(), tl, "S1"), SH._plan_sights(viewed(), tl, "S1")
    sights = [s for s in new["shots"] if not s.get("loop")]
    un = next(s for s in sights if s.get("view") == "unseen")
    assert un["type"] == "kling" and un["said"] == tl["units"][1]["text"] and sights[0]["view"] == "close" and sights[0]["type"] == "kling"      # sight 1 and the first unseen are paid clips
    paid = lambda p: [s for s in p["shots"] if s["type"] == "kling" and not s.get("loop")]
    assert len(paid(new)) == len(paid(old)) == SEAT.clip_count() and SEAT.sights_report(new, "S1", tl["units"])["problems"] == []
    L = lambda p: [(x["key"], x["n"], round(x["inr"], 2)) for x in CG.lines("short", fmt="S1", shots=p["shots"], seconds=p["seconds"])]
    assert L(new) == L(old), (L(new), L(old))                                                                                # the cost guard's own lines, equal to the paisa
    assert all("view" not in s for s in old["shots"])                                                                         # a Short without views: today's plan
    for views, why in (((("eyes", "unseen", "close"), ("close", "eyes"), ("close",), ("unseen", "close")), "sight 1 is through the viewer's eyes"),
                       (((("close", "close", "close"), ("close", "eyes"), ("close",), ("unseen", "close"))), "no unseen sight among the first three"),
                       (((("close", "sideways", "close"), ("close", "eyes"), ("close",), ("unseen", "close"))), "sight 2 has no view")):
        iss = [i for i in SEAT.script_issues(viewed(views=views), "S1") if i.startswith("THE VIEWS")]; assert len(iss) == 1 and why in iss[0], (why, iss)
    assert not [i for i in SEAT.script_issues(viewed(), "S1") if i.startswith("THE VIEWS")]
    b = FMT.short_brief("S1", "you_pov"); assert '"views"' in b and '"unseen"' in b and "The camera is the viewer's own eyes" not in b
    setting("SHORT_VIEWS_ON", "FALSE"); assert SH._plan_sights(viewed(), tl, "S1")["shots"] == old["shots"] and "The camera is the viewer's own eyes" in FMT.short_brief("S1", "you_pov")
    assert not [i for i in SEAT.script_issues(viewed(), "S1") if i.startswith("THE VIEWS")]

def test_a_views_or_payoff_reason_the_writer_already_had_never_costs_the_challengers_first_line(setting, monkeypatch):
    """PR14 step 3 (item 557: no feature bites another): the challenger's first line is refused only for a reason it ADDS; a views or payoff reason the
    writer's script already had (the one remake that follows repairs it) never costs it the line; a line that breaks the sights or views still loses."""
    from whatifs import models as MDL, room2 as R2
    on(setting); line = ["Your arms fog up in here."]
    monkeypatch.setattr(MDL, "challenger", lambda card, key, now=None: card == "short")
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, *a, **k: {"line": line[0]})
    monkeypatch.setattr(R2, "jury", lambda items, rubric, ctx, ep, stage, **k: (1, {}))
    sc = viewed(views=(("close",), ("unseen", "eyes"), ("close",), ("unseen", "close")), payoff=None)
    sc["beats"][0] = dict(sc["beats"][0], line="Step inside, and your arms fog.", sights=sc["beats"][0]["sights"][:1])
    assert [i.split(":")[0] for i in SEAT.script_issues(sc, "S1")] == ["THE PAYOFF"], SEAT.script_issues(sc, "S1")      # the writer's script: only its payoff missing
    out = SH._first_line_contest(sc, "S1", [], {"premise": "What if the air was hotter than you?"}, "SHPR14C1")
    assert out["beats"][0]["line"] == line[0] and [i.split(":")[0] for i in SEAT.script_issues(out, "S1")] == ["THE PAYOFF"]      # the line is taken; the remake still repairs the payoff
    line[0] = "Your arms fog. You step in."
    out = SH._first_line_contest(sc, "S1", [], {"premise": "x"}, "SHPR14C2"); assert out["beats"][0]["line"] == "Step inside, and your arms fog."      # two sentences, one sight and one view: refused

# ------------------------------------------------------------------ PR14 step 4: an offline Short picture has detail where the long video's opening shows it
def test_an_offline_short_picture_has_detail_where_the_long_videos_opening_window_shows_it(tmp_path, monkeypatch):
    """PR14 step 4: a long video about a promoted Short opens on that Short's footage through a window that cuts the middle of an upright picture
    and enlarges it 1.78 times (opening.fit); a moving still pushes deeper still. The offline picture's large shapes alone can leave that window
    bare (SH209901010900|2, pushed: detail 2.3 - check opening_shown then read the film's grade, alike 0.04, though the film showed the footage);
    a real picture moved and cut so has 22.7 to 34.1. An offline SHORT picture now carries fine detail; a long video's is byte for byte as before."""
    import cv2
    from whatifs import opening as OP
    def window(p):            # the middle of the upright picture as the opening shows it once a push has gone 1.33 times deeper
        fr = cv2.resize(cv2.imread(p), (360, 640), interpolation=cv2.INTER_AREA); fr = cv2.resize(fr[79:560, 45:315], (360, 640))
        cw, ch = OP.fit(360, 640, 640, 360)["crop"]; y = max(0, min(640 - ch, int(round(640 * core.S("OPENING_WINDOW_Y", float) - ch / 2))))
        return float(OP.detail(cv2.resize(fr[y:y + ch, :cw], (640, 360), interpolation=cv2.INTER_LANCZOS4)).std())
    for k in (2, 18, 24, 26):                                                                       # the four bare ones among seeds 0..39
        a, b = str(tmp_path / f"a{k}.png"), str(tmp_path / f"b{k}.png")
        MD.fake_image(a, 1040, 1872, f"SH209901010900|{k}", "x"); MD.fake_image(b, 1040, 1872, f"SH209901010900|{k}", "x", fine=True)
        assert window(a) < 6 and window(b) >= 12, (k, window(a), window(b))      # bare before (1.2 to 5.2); 12.9 to 16.2 now
        assert abs(SEAT.light_of(b)["luma"] - SEAT.light_of(a)["luma"]) < 5, k                    # the same picture to the eye: its light is kept
    got, real = [], MD.fake_image
    monkeypatch.setattr(MD, "fake_image", lambda path, w, h, seed, label="", fine=False: (got.append(fine), real(path, w, h, seed, label, fine))[1])
    MD.still("a sight", str(tmp_path / "s.png"), "SHPR14", seed="s", w=104, h=187); MD.still("a sight", str(tmp_path / "e.png"), "EPPR14", seed="s", w=187, h=104)
    assert got == [True, False]                                                                       # a Short's picture is fine; a long video's as before
