"""C7 PR B, the road of a flat 2D long video (cell LONG_LOOK, off): the Director's list, the bought backs, the eye on every finished sheet, the render, the
money and the measured check. Offline: no key, no network, no rupee."""
import json, os, re
import numpy as np, pytest
from whatifs import core, costguard as CG, governor as G, formats as FMT, flat2d as FL, media as MD, room as ROOM, prompts as P, episode as EP, contract as CON, render as RN

SUN = ["You pull the cord and the Sun goes out.", "It is noon on your street and nobody looks up.", "Your coffee is still warm in your hand.", "The last light left the Sun 8 minutes ago.", "On the beach the waves still shine.",
       "Your phone says 12:08.", "Then every window goes black at once.", "The city turns on its lamps.", "A lighthouse in Iceland stops turning.", "By night your kitchen is cold.", "You light a candle and count to eight.", "In the lab a thermometer keeps falling.",
       "The trees on the mountain hold their last leaves.", "Somewhere a bird sings at the wrong hour.", "The sea begins to freeze from the top.", "You look up and the stars never leave."]

def U(lines, sec=3.4, at=0.0): return [{"i": i, "text": t, "speaker": "NARRATOR", "tag": "none", "start": round(at + i * sec, 2), "end": round(at + (i + 1) * sec, 2)} for i, t in enumerate(lines)]
def flat(setting): setting("LONG_LOOK", "flat2d"); setting("FORMAT_FORCE", "")

# ------------------------------------------------------------------ the money and the plan
def test_no_clip_is_estimated_or_bought(setting):
    old = {k: CG.total(CG.lines(k)) for k in ("long", "ladder")}; flat(setting)
    for kind in ("long", "ladder"):
        L = {l["key"]: l for l in CG.lines(kind)}
        assert not [k for k in ("hero_clips", "start_frames", "living_clips") if L.get(k, {}).get("n")] and "clip_sound" not in L and "drawn_scenes" not in L, list(L)
        assert L["stills"]["n"] == core.S("FLAT_PLATES_MAX", int) and L["flat_plan"]["inr"] > 0 and L["flat_eye"]["n"] >= 14 and L["flat_eye"]["calls"] == {"vision": None}
        assert CG.total(CG.lines(kind)) < old[kind]
    mf = G.moving_floor("long"); assert mf["on"] is False and mf["living_s"] == 0 and G.moving_plan("long")["living_s"] == 0

def test_the_plans_own_sum_of_a_flat_film_is_inside_the_rulings_room(setting, monkeypatch):
    from tests.test_s1z_fit import _his                                                                # every cell as it ships, then the cells the desk saw on his Sheet on 18 Dec
    _his(setting, monkeypatch); before = CG.total(CG.lines("long")); setting("LONG_LOOK", "flat2d"); core._settings_cache = None; now = CG.total(CG.lines("long")); print("A FILM BY THE PLAN'S OWN SUM", before, now)
    assert 653 <= now <= 718 and before - now > 350, (before, now)                                      # ruling 1.5: a flat film = about Rs 716, inside the room of Rs 653 to 718

def test_the_old_look_is_untouched_and_no_drawn_line_reaches_a_short(setting):
    keep = {k: CG.lines(k) for k in ("long", "ladder")}; short = CG.lines("short", fmt="D"); assert keep["long"] == CG.lines("long", flat=False)
    setting("LONG_LOOK", "flat2d"); assert CG.lines("long", flat=False) == keep["long"]                 # a film made in the old look is counted as it was made
    assert [l["key"] for l in CG.lines("short", fmt="D")] == [l["key"] for l in short]                 # a cheaper long video leaves more of the month to the Shorts (the plan's own share): the same lines, never a drawn one
    setting("LONG_LOOK", "old"); assert CG.lines("short", fmt="D") == short and CG.lines("long") == keep["long"]
    d = {"episode_id": "EP1", "ladder": "", "kling": 4, "stills": 40, "living": 0}; was = EP.est_cost_inr(d); setting("LONG_LOOK", "flat2d"); assert EP.est_cost_inr(d) < was

def test_a_film_takes_its_look_once_with_its_plan(setting):
    d, plan = {"format": "F1", "stills": 40, "kling": 4, "living": 8, "living_s": 60, "moving": {"a": 1}}, {"kling": 4, "living": 8, "living_s": 60}
    FL.dress(d, plan, "EP1"); assert not FL.is_flat(d) and d["kling"] == 4                             # the cell says old: nothing changes
    flat(setting); FL.dress(d, plan, "EP1")
    assert FL.is_flat(d) and (d["kling"], d["living"], plan["kling"], plan["living"]) == (0, 0, 0, 0) and d["stills"] == 60 and not plan.get("living_s") and not d.get("living_s") and "moving" not in d
    c = {"format": "F2", "stills": 40, "kling": 4, "living": 0}; FL.dress(c, {"kling": 4, "living": 0}, "EP1"); assert not FL.is_flat(c)

def test_the_courtroom_is_never_picked_while_the_look_is_on(setting):
    for k, v in (("FORMAT_FORCE", ""), ("FORMAT_SHARE_F1", "10"), ("FORMAT_SHARE_F2", "80"), ("FORMAT_SHARE_F3", "10")): setting(k, v)
    assert FMT.shares().get("F2") == 80 and FMT.pick("EP1", {"deep_trial": True}) == "F2"
    setting("LONG_LOOK", "flat2d"); assert "F2" not in FMT.shares() and all(FMT.pick(f"EP{i}", d) in FL.FORMATS_2D for i in range(20) for d in ({}, {"deep_trial": True}))
    setting("FORMAT_FORCE", "F2"); assert FMT.pick("EP1") in FL.FORMATS_2D

def test_a_courtroom_draft_waits_while_the_look_is_on(setting):
    from whatifs import preview as PV
    setting("PREVIEW_USE_APPROVED", "TRUE"); setting("PALACE_ON", "FALSE")
    core.store().append("Script_Previews", [{"draft_id": "D1", "status": "APPROVED", "note": "", "room_json": PV._pack({"d": {"format": "F2"}, "room": {"script": {}}})}])
    setting("LONG_LOOK", "flat2d"); assert PV.take_approved("EP1") is None and core.store().rows("Script_Previews")[0]["status"] == "APPROVED"
    setting("LONG_LOOK", "old"); assert PV.take_approved("EP1")[0]["format"] == "F2"

def test_missing_skia_stops_before_money(setting, monkeypatch):
    from whatifs import publicdoor as DOOR
    from tests.paid_calls import watch
    flat(setting); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); told = []; monkeypatch.setattr(EP.NT, "mail", lambda kind, *a, **k: told.append(kind)); paid = watch(monkeypatch)
    def gone(): raise ImportError("libEGL.so.1: cannot open shared object file")
    monkeypatch.setattr(FL, "_kit", gone)
    for _ in range(2):
        r = EP.produce("2027-01-05T14:00:00Z"); assert r["ok"] is False and r["skipped"] == "flat_kit" and "libEGL" in r["why"], r
    assert not dict(paid) and not core.store().rows("Episodes") and told == ["pipeline_stop"]      # nothing written, nothing bought, told once a day

# ------------------------------------------------------------------ the shop: what is asked for a bought back
def _shop(monkeypatch):
    asked = []
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda *a, **k: True)
    monkeypatch.setattr(MD, "fal_run", lambda m, a: (asked.append(a["prompt"]), {"images": [{"url": "x"}]})[1]); monkeypatch.setattr(MD, "_paid_dl", lambda u, p: None)
    return asked

def test_a_short_never_gets_the_flat_look(setting, monkeypatch, tmp_path):
    asked = _shop(monkeypatch); p = str(tmp_path / "a.jpg"); setting("STYLE_LOCK", "LOCKWORDS deep shadows"); setting("ART_STYLE", "STYLEWORDS cinematic 3D")
    MD.still("A wave over a street", p, "SH1"); setting("LONG_LOOK", "flat2d"); MD.still("A wave over a street", p, "SH1")
    assert asked[0] == asked[1] and "LOCKWORDS" in asked[0] and "flat vector" not in asked[0]

def test_a_bought_back_is_asked_for_in_our_own_words_only(setting, monkeypatch, tmp_path):
    asked = _shop(monkeypatch); setting("STYLE_LOCK", "LOCKWORDS deep shadows"); setting("ART_STYLE", "STYLEWORDS cinematic 3D")
    MD.still("lighthouse, Iceland", str(tmp_path / "a.jpg"), "EP1", look=FL.LOOK_WORDS)
    assert asked == ["lighthouse, Iceland. " + FL.LOOK_WORDS] and "flat vector" in FL.LOOK_WORDS and "no people" in FL.LOOK_WORDS and "no text" in FL.LOOK_WORDS

# ------------------------------------------------------------------ the Director
def test_the_director_is_asked_for_flat_pictures_from_the_closed_list(setting, monkeypatch):
    flat(setting); units = U(SUN * 3); jobs = []; real = ROOM.ask_many
    monkeypatch.setattr(ROOM, "ask_many", lambda j, **k: (jobs.extend(j), real(j, **k))[1])
    d = {"look": "flat2d", "stills": 60, "ptype": "cosmic", "beat_map": [[0.0, "Lights out"], [54.4, "The long night"]]}
    shots = ROOM.plan_shots({"bible": {"look": "deep shadows"}, "spine": {"premise": "The Sun vanishes at noon"}}, units, d, {"kling": 0, "living": 0}, "EP1")
    assert len(shots) == len(units) and {s["type"] for s in shots} == {"flat"} and all(j["role"] == "director" for j in jobs) and len(jobs) == 2
    t = str(jobs[0]["system"]) + jobs[0]["prompt"]; assert "PROPS (things)" in t, t[-3000:]
    assert "PLACES: " in t and "thermometer" in t and "deep shadows" not in t and "kling" not in t.lower() and "0: (x" in t
    assert [i for i, s in enumerate(shots) if s["plate"]] and all(FL.shown(sc, s) for s in shots for sc in s["scenes"])      # the kit has no lighthouse: its back is bought; every picture shows its line
    i = next(i for i, u in enumerate(units) if u["start"] >= 54.4); assert shots[i]["scenes"][0]["place"] != shots[i - 1]["scenes"][-1]["place"]      # a new place at the chapter

def test_the_old_director_is_asked_as_before(setting, monkeypatch):
    units = U(SUN[:8]); jobs = []; real = ROOM.ask_many; room = {"bible": {"look": "deep shadows"}, "spine": {}}
    monkeypatch.setattr(ROOM, "ask_many", lambda j, **k: (jobs.extend(j), real(j, **k))[1]); d = {"stills": 40, "ptype": "cosmic"}; plan = {"kling": 1, "living": 1}
    a = ROOM.plan_shots(dict(room), units, dict(d), dict(plan), "EP1"); setting("LONG_LOOK", "flat2d"); b = ROOM.plan_shots(dict(room), units, dict(d), dict(plan), "EP1")      # a film planned in the old look stays in it
    assert a == b and str(jobs[0]["system"]) == str(jobs[1]["system"]) and "flat" not in {s["type"] for s in a}

# ------------------------------------------------------------------ the backs and the eye
def _film(lines=SUN, chapters=(8,), sec=3.4):
    units = U(lines, sec); return FL.normalise([], units, chapters), units

def test_only_backs_are_bought_and_every_finished_sheet_is_looked_at(setting, monkeypatch, tmp_path):
    from whatifs import flatfilm as FF
    from tests.paid_calls import watch
    flat(setting); shots, units = _film([*SUN[:9], "A shipwreck lies on the sand.", *SUN[9:]]); seen = []; paid = watch(monkeypatch)
    shots = FL.normalise([{"unit": 8, "scenes": [{"thing": "lighthouse", "where": "Iceland"}]}, {"unit": 9, "scenes": [{"thing": "shipwreck", "where": "a dry sea floor"}]}], units, (8,))
    asked = []; real = FF.still_of; monkeypatch.setattr(FF, "still_of", lambda *a, **k: (asked.append(a), real(*a, **k))[1])
    ask = FF.ask_eye; monkeypatch.setattr(FF, "ask_eye", lambda *a, **k: (seen.append(a), ask(*a, **k))[1])
    f = FF.assets(shots, units, str(tmp_path), "EP1"); n = len(FL.pieces(shots, units, units[-1]["end"]))
    assert paid["image"] == 2 == len(asked) and sorted(f["img"]) == [8, 9] and f["clips"] == {} and f["missing"] == [] and f["delivered"] == {"kling": 0, "living": 0}
    assert paid["vision"] == -(-n // 12) == len(seen) == f["flat"]["looks"] and f["flat"]["seen"] == n and not f["flat"]["unseen"]
    pal = FL._kit().house(f["img"][8]); assert pal.shape == (1080, 1920, 3)

def _eye(monkeypatch, bad):
    """The eye refuses the pictures `bad` names (thing -> how many times)."""
    from whatifs import flatfilm as FF
    left = dict(bad)
    def ask(sheet, items, ep):
        out = []
        for n, it in enumerate(items, 1):
            t = it["scene"].get("thing"); no = left.get(t, 0) > 0
            if no: left[t] -= 1
            out.append({"n": n, "shows": not no, "clean": True, "why": "it shows a road" if no else ""})
        return {"pictures": out}
    monkeypatch.setattr(FF, "ask_eye", ask); return left

def test_a_refused_back_is_bought_once_more_and_then_the_words_stand_there(setting, monkeypatch, tmp_path):
    from whatifs import flatfilm as FF
    flat(setting); units = U(SUN[:10]); plan = [{"unit": 8, "scenes": [{"thing": "lighthouse", "where": "Iceland"}]}]; seeds = []
    real = MD.still; monkeypatch.setattr(MD, "still", lambda *a, **k: (seeds.append(k.get("seed")), real(*a, **k))[1])
    _eye(monkeypatch, {"lighthouse": 1}); s1 = FL.normalise(plan, units); f1 = FF.assets(s1, units, str(tmp_path / "a"), "EP1")
    assert len(seeds) == 2 and seeds[0] != seeds[1] and s1[8]["scenes"][0]["place"] == "plate" and f1["flat"]["mended"] == 1      # another try with another seed: it is right now
    seeds.clear(); _eye(monkeypatch, {"lighthouse": 9}); s2 = FL.normalise(plan, units); f2 = FF.assets(s2, units, str(tmp_path / "b"), "EP1")
    sc = s2[8]["scenes"][0]; assert len(seeds) == 2 and sc["place"] != "plate" and sc["big"] and FL.shown(sc, s2[8]) == "words" and f2["flat"]["words"] >= 1      # refused twice: the line's own words, never an unrelated street

def test_a_refused_drawn_picture_becomes_the_plain_one_and_no_look_is_bought_twice(setting, monkeypatch, tmp_path):
    from whatifs import flatfilm as FF
    flat(setting); shots, units = _film(SUN[:12]); _eye(monkeypatch, {"coffee": 1, "candle": 9}); f = FF.assets(shots, units, str(tmp_path), "EP1")
    cup = next(s for s in shots if s["unit"] == 2)["scenes"]; assert any(c["prop"] == "cup" and c["camera"] == "object" and not c.get("chip") for c in cup)
    can = next(s for s in shots if s["unit"] == 10)["scenes"]; assert any(FL.shown(c, None) == "words" for c in can) and all(FL.shown(c, s) for s in shots for c in s["scenes"])
    state = EP._assets_state(f); json.dump(state, open(tmp_path / "assets.json", "w")); have = EP._load_assets(str(tmp_path))
    looks = []; monkeypatch.setattr(FF, "ask_eye", lambda *a: looks.append(1)); again, u2 = _film(SUN[:12]); f2 = FF.assets(again, u2, str(tmp_path), "EP1", have=have)
    assert not looks and [s["scenes"] for s in again] == [s["scenes"] for s in shots] and f2["flat"]["looks"] == f["flat"]["looks"]      # a resume reads the record

def test_an_eye_that_cannot_look_is_never_a_pass(setting, monkeypatch, tmp_path):
    from whatifs import flatfilm as FF
    flat(setting); shots, units = _film(SUN[:12]); monkeypatch.setattr(FF, "ask_eye", lambda *a: None); f = FF.assets(shots, units, str(tmp_path), "EP1")
    assert f["flat"]["unseen"] == f["flat"]["seen"] + f["flat"]["unseen"] > 0
    st, why = CON.p_flat({"d": {"look": "flat2d"}, "master": __file__, "shots": shots, "units": units, "flat": dict(f["flat"], states=[{"t0": 0, "t1": 3, "i": 0, "k": 0}])}); assert st == CON.FAIL and "not looked at" in why

# ------------------------------------------------------------------ the render and the measured check
def _job(tmp_path, shots, units, files=None):
    from types import SimpleNamespace as NS
    wav = str(tmp_path / "v.wav"); total = units[-1]["end"]
    import wave
    with wave.open(wav, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes((np.sin(np.arange(int(total * 24000)) * 0.05) * 6000).astype(np.int16).tobytes())
    return EP.Job(ep="EP1", out=str(tmp_path), files=files or {"img": {}, "clips": {}, "anchors": []}, shots=shots, units=units, vo=NS(duration=total, wav_path=wav), tl={"units": units}, rx=[], fps=RN.fps(), srt=str(tmp_path / "c.srt"), overlay=None, rhythm={}, d={"look": "flat2d", "format": "F1"})

def _ctx(job, shots, units, **k):
    from whatifs import flatfilm as FF
    return dict({"d": {"look": "flat2d"}, "master": job.master, "shots": shots, "units": units, "chapters": [["0:00", "Lights out"], ["0:15", "The long night"]], "flat": FF.record(job)}, **k)

def test_a_whole_short_film_is_drawn_to_the_frame_and_passes_its_check(setting, tmp_path, monkeypatch):
    from whatifs import flatfilm as FF
    flat(setting); FMT.use("F1"); shots, units = _film(SUN[:10], (5,), 3.0); f = FF.assets(shots, units, str(tmp_path), "EP1"); job = _job(tmp_path, shots, units, f)
    monkeypatch.setattr(RN, "clip_segment", lambda *a, **k: pytest.fail("a clip in a flat film")); monkeypatch.setattr(RN, "parallax_segment", lambda *a, **k: pytest.fail("a moved still in a flat film"))
    m = job.render_all(); total = units[-1]["end"]; fps = RN.fps()
    assert abs(RN.probe_dur(m) - total) < 0.2 and sum(x["nf"] for x in job.segmeta) == int(round(total * fps)) and [x["f0"] for x in job.segmeta] == list(np.cumsum([0] + [x["nf"] for x in job.segmeta])[:-1])
    ctx = _ctx(job, shots, units); st, why = CON.p_flat(ctx); assert st == CON.PASS, why
    assert "places" in why and "MB" in why
    for fid in ("p_animation", "p_motion", "p_moving_share", "p_opening_footage", "p_opening_shown", "p_one_story", "p_camera_path", "p_camera_shown", "p_promise_paid"): assert getattr(CON, fid)(dict(ctx, opening={"none": "flat"}))[0] == CON.NA, fid
    assert CON.p_visual_change(dict(ctx, states=[(x["f0"] / fps, (x["f0"] + x["nf"]) / fps, "flat", False, False) for x in job.segmeta]))[0] == CON.PASS
    job.rerender_times([5.0]); assert job.master and CON.p_flat(_ctx(job, shots, units))[0] == CON.PASS          # a repair never puts another picture in a drawn one's place

def test_the_check_names_a_film_that_stands_still_or_stays_in_one_place(setting, tmp_path):
    from whatifs import flatfilm as FF
    flat(setting); FMT.use("F1"); shots, units = _film(SUN, (8,), 3.4); total = units[-1]["end"]; fps = RN.fps()
    fine = [dict(p, t0=round(p["t0"], 3), t1=round(p["t1"], 3)) for p in FL.pieces(shots, units, total)]; base = {"states": fine, "seen": len(fine), "unseen": 0, "layout": []}
    def judge(states=fine, still=None, chapters=(("0:00", "a"), ("0:27", "b"))):
        n = int(total * FF.READ_FPS); fr = np.random.default_rng(1).normal(128, 40, (1, 36, 64)).repeat(n, 0) + np.arange(n)[:, None, None] * 1.5
        for k, s in enumerate(states): fr[int(s["t0"] * FF.READ_FPS):] += 37 * (1 if k % 2 else -1)
        if still: a, b = still; fr[int(a * FF.READ_FPS):int(b * FF.READ_FPS)] = fr[int(a * FF.READ_FPS)] + np.random.default_rng(2).normal(0, 0.18, fr[int(a * FF.READ_FPS):int(b * FF.READ_FPS)].shape)      # held under the film's grain: a held picture is a still one
        return FF.report(fr, FF.READ_FPS, total, dict(base, states=states), shots, chapters, mb=20.0)
    ok, why = judge(); assert ok, why
    ok, why = judge(still=(10.0, 13.0)); assert not ok and "stands still" in why
    one = [dict(s, scene=dict(s["scene"], place="street")) for s in fine]; ok, why = judge(one); assert not ok and "places" in why and "quarter" in why
    slow = [dict(fine[i], t1=fine[min(i + 2, len(fine) - 1)]["t1"]) for i in range(0, len(fine), 3)]; ok, why = judge(slow); assert not ok and "every" in why
    lost = [dict(s, scene=dict(s["scene"], thing="volcano")) if k == 4 else s for k, s in enumerate(fine)]; ok, why = judge(lost); assert not ok and "does not show" in why
    j = next(k for k, s in enumerate(fine) if s["t0"] >= 27); same = [dict(s, scene=dict(s["scene"], place=fine[j - 1]["scene"]["place"])) if k == j else s for k, s in enumerate(fine)]; ok, why = judge(same); assert not ok and "chapter" in why
    ok, why = FF.report(np.zeros((10, 36, 64)), FF.READ_FPS, total, base, shots, (), mb=900.0); assert not ok and "MB" in why
    assert CON.p_flat({"d": {}})[0] == CON.NA and any(f[0] == "flat_film" and f[1] == "final" and f[2] is CON.p_flat for f in CON.FEATURES)
