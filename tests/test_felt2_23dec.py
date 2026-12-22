"""FELT2 (23 Dec 2026): the ten seconds the owner felt, made the form's own shape - a body already in it in frame one, the full reversal by second 2 out of near silence, his face, every shot worse, one thing
followed to the end, the worst at the end, a look inside him only where the answer lies there. All offline; nothing is bought."""
import copy, json, os
import pytest
from whatifs import core, costguard as CG, felt as FELT, formats as FMT, governor as G, looks as LK, models as M, samplekinds as SK, sellers as SL, shortab as AB, shorts2 as SH
from tests.test_felt_23dec import _script, _voice

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def _pace(setting): setting("SHORT_WPS", "3.0")


@pytest.fixture
def felt_on(monkeypatch, setting): setting("FELT_FORM_ON", "TRUE"); monkeypatch.setattr(G, "d_clip_s", lambda now=None: 12 * LK.clip_s())


def _films(): return json.load(open(os.path.join(ROOT, "whatifs", "data", "felt_offline.json"), encoding="ascii"))
def _cloud(): return copy.deepcopy(_films()[0])
def _said(sc, *do):
    sc = copy.deepcopy(sc); [f(sc) for f in do]; return " | ".join(FELT.misses(sc))


# ------------------------------------------------------------------ point 2: the shape of the ten seconds
@pytest.mark.parametrize("name, do, word", [
    ("nothing happens to him yet", lambda sc: sc["shots"][0].update(seen="a wide field of golden corn at noon"), "shot 1 does not show his body"),
    ("he poses in frame one", lambda sc: sc["shots"][0].update(seen="the man falling calmly at the corn"), "shot 1 does not show his body"),
    ("no flip", lambda sc: sc.pop("flip"), "no flip"),
    ("half a turn", lambda sc: sc["flip"].update(to="forward"), "no full reversal"),
    ("a flip no picture shows", lambda sc: sc["shots"][1].update(seen="the man in corn, eyes wide", move="corn hits him"), "does not say that his body goes up"),
    ("a fall no picture shows", lambda sc: sc["shots"][0].update(seen="my legs in corn", move="corn moves"), "says that his body goes down"),
    ("the flip comes late", lambda sc: sc["shots"][0].update(say="If you ever fall into corn,"), "the flip comes at 2.5 s"),
    ("the flip inside one take", lambda sc: sc["shots"][1].update(cam="1a"), "it is a cut"),
    ("no face after it", lambda sc: sc["shots"][2].update(view="own-hands"), "does not show his face"),
    ("a chest is no face", lambda sc: sc["shots"][2].update(seen="the man's chest hit by corn"), "does not show his face"),
    ("a shot that is not worse", lambda sc: sc["shots"][9].update(worse=""), "shot 10 does not say what is worse"),
    ("worse in the same words", lambda sc: sc["shots"][9].update(worse=sc["shots"][5]["worse"]), "same words"),
])
def test_the_shape_of_the_felt_scene_is_counted(name, do, word): said = _said(_script(), do); assert word in said, f"{name}: {said or 'nothing missed'}"


def test_the_release_need_not_be_worse(): assert _said(_script(), lambda sc: [s.update(worse="") for s in sc["shots"] if s["rung"] == 7]) == ""


def test_the_order_says_the_shape_and_shows_the_scene_he_felt(felt_on):
    b = FMT.short_brief("D"); assert b.isascii() and "[" not in b.split("JSON only:")[0].replace("[INSIDE]", "[") and "{" not in b.split("JSON only:")[0]
    for w in ("ALREADY happening to his body in the very first frame", "THE FLIP, before second 2", "turns round COMPLETELY", "half a second of near silence", "Shot 3 is his FACE", "EVERY shot is worse than the one before it", "At most 4 words", "the ONE thing the film follows",
              "it stands at the END", '"flip"', '"thing"', '"worse"', "THE LONG SHOT"): assert w in b, w
    assert "60 to 75%" not in b and "never a cut-open view" not in b and json.dumps(FELT.scene()) in b and b.index("AN EXAMPLE") > b.index("JSON only:")


def test_no_channels_name_stands_in_the_order(monkeypatch, felt_on):
    """The same mend as on desk/felt-23dec (4b464495): tests/test_v12_b10.py finds a channel's name in the code."""
    assert "[CHANNEL]" in FELT.ORDER and "Reality" not in FELT.ORDER and "[CHANNEL]" not in FELT.brief() and f"for the channel {core.channel_name()}." in FELT.brief()
    monkeypatch.setattr(core, "channel_name", lambda: "Another Name"); assert "for the channel Another Name." in FELT.brief()


def test_the_scene_he_felt_keeps_its_own_shape_and_is_one_file():
    a, b = (open(os.path.join(ROOT, *p), "rb").read() for p in (("whatifs", "data", "felt_scene.json"), ("DUET", "felt", "ten_second_scene.json"))); assert a == b and a.isascii() and b"\r" not in a
    sc = FELT.scene(); assert FELT.opening(sc) == [] and FELT.inside_misses(sc) == [] and all(FELT.names(sc, s) for s in FELT.shots(sc) if s["view"] not in ("inside",)) and 9 <= FELT.times(sc)[-1][1] <= 12


def test_the_miss_is_named_in_the_one_rewrite_and_then_held(monkeypatch, setting, felt_on):
    from tests.test_felt_23dec import _written
    from whatifs import contract as CON
    setting("SHORTS_VARIANTS", "1"); bad = _cloud(); bad.pop("flip"); sc, asked = _written(monkeypatch, [bad] * 4); w = [a for a in asked if a.get("role") == "short_writer"]
    assert len(w) == 2 and "no flip" in w[1]["prompt"] and CON.p_short_story({"short": {"script": sc, "format": "D"}})[0] == CON.FAIL
    sc, _ = _written(monkeypatch, [bad, _cloud()]); assert FELT.misses(sc) == [] and "it turns round at 1.8 s" in CON.p_short_story({"short": {"script": sc, "format": "D"}})[1]


def _wav(sc, tmp_path):
    """A voice file of a script with 0.01 s between its words and 0.15 s between its sentences: what a voice job hands to breathe."""
    import numpy as np, soundfile as sf
    units, t, sr = [], 0.1, 24000
    for x in FELT.sentences(sc):
        ws = [{"w": w, "s": round(t + .32 * i, 3), "e": round(t + .32 * i + .31, 3)} for i, w in enumerate(x.split())]; units.append({"text": x, "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws}); t = ws[-1]["e"] + 0.15
    d = round(t + 0.4, 3); a = np.zeros(int(d * sr)); [a.__setitem__(slice(int(u["start"] * sr), int(u["end"] * sr)), 0.3) for u in units]
    p = str(tmp_path / "v.wav"); sf.write(p, a, sr, subtype="PCM_16"); return {"wav": p, "timeline": {"units": units, "duration": d}, "seconds": d}


def test_the_hush_stands_before_the_hit_and_the_hit_before_the_voice(tmp_path, felt_on):
    """On the finished files: half a second of near silence, then the flip's picture and its sound together by second 2, then the voice."""
    import numpy as np, soundfile as sf
    sc = FELT.carry(_cloud()); v = FELT.breathe(_wav(sc, tmp_path), sc); pl = SH.plan(sc, v["timeline"], "D"); flip = pl["shots"][1]; w = [x for u in v["timeline"]["units"] for x in u["words"]]
    assert abs(w[4]["s"] - w[3]["e"] - FELT.HUSH_S - FELT.HIT_S) < 0.02 and flip["start"] <= 2.05 and abs(w[4]["s"] - flip["start"] - FELT.HIT_S) < 0.02, (w[3], w[4], flip["start"])
    a, b = pl["felt"]["flip"]["hush"]; assert abs(b - flip["start"]) < 1e-6 and 0.45 <= b - a <= 0.55
    c = FELT.cues(pl)[0]; assert c["at"] == flip["start"] and c["flip"] and FELT.cue_kind(pl["felt"]["flip"]["sound"]) == c["kind"]
    sr = 24000; n = int(pl["seconds"] * sr); bed, voice = str(tmp_path / "b.wav"), v["wav"]; sf.write(bed, 0.1 * np.random.default_rng(1).standard_normal(n), sr); B = sf.read(FELT.score(bed, voice, pl, str(tmp_path))[0])[0]
    rms = lambda x, y: float(np.sqrt(np.mean(B[int(x * sr):int(y * sr)] ** 2))) + 1e-9
    assert 20 * np.log10(rms(b, b + 0.25) / rms(a + 0.1, b - 0.02)) >= 18 and rms(a + 0.1, b - 0.02) < 0.15 * rms(b + 1.2, b + 2.0)
    g = AB.hush(n, pl["sounds"], sr); at = np.arange(n) / sr; low = g[(at > a + 0.1) & (at < b - 0.02)]; assert low.max() <= FELT.HUSH_G + 1e-6 and g[(at > b + 0.02) & (at < b + 1)].min() > 0.9      # the clips' own sound too
    assert pl["sounds"]["hush"][:2] == [round(a, 3), round(b, 3)] and pl["sounds"]["hush"][2] == FELT.HUSH_G


# ------------------------------------------------------------------ point 4: one thing, the worst at the end, one long shot
def test_one_thing_is_followed_from_first_to_last():
    assert 'no "thing"' in _said(_script(), lambda sc: sc.pop("thing")) and 'no "thing"' in _said(_script(), lambda sc: sc["thing"].update(name="the man"))
    said = _said(_script(), lambda sc: [s.update(seen=s["seen"].replace("corn", "grain"), move="it pours in") for s in sc["shots"][8:14]]); assert "'corn', the one thing the film follows, is named in 22 of 28 shots" in said and "9, 10" in said, said
    assert _said(_script(), lambda sc: sc["thing"].update(name="the falling corns")) == "" and FELT.names({"thing": {"name": "ice"}}, {"seen": "a slice of nice bread"}) is False      # one or many; never inside another word


def test_the_look_of_the_thing_goes_into_every_picture_that_names_it(felt_on):
    sc = FELT.carry(_cloud()); pl = SH.plan(sc, _voice(sc), "D")
    for s in [x for x in pl["shots"] if x["src"] == "picture" and not x.get("inside")]: t, lost = LK._fit(s); assert len(t) <= SK.TEXT_MOST and not lost and (LK.plain(sc["thing"]["look"]) in t) == FELT.names(sc, {"seen": s["picture"], "move": " ".join(s["moves"])}), (s["i"], len(t), t)


def test_the_worst_stands_at_the_end_and_the_release_is_short():
    said = _said(_cloud(), lambda sc: sc["shots"][-1].update(say="Toward the same green field that you jumped at in the first place, and it is still there, waiting for you to come down once more and never")); assert "what comes after the worst rung takes" in said and "at most 15%" in said, said
    for f in _films(): t = FELT.times(f); last = max(i for i, s in enumerate(f["shots"]) if s["rung"] == f["worst"]); assert t[last][1] / t[-1][1] >= 0.85 and f["worst"] < len(f["rungs"])


@pytest.mark.parametrize("name, do, word", [
    ("two long shots", lambda sc: sc["shots"][2].update(long=True), "2 long shots"),
    ("a long shot of six words", lambda sc: next(s for s in sc["shots"] if s["long"]).update(say="Ice closes your lashes for good."), "the long shot 24 has 6 words"),
    ("a long shot that shares its camera", lambda sc: next(s for s in sc["shots"] if s["long"]).update(cam="6a"), "needs a camera of its own"),
    ("sixteen words in a common shot", lambda sc: next(s for s in sc["shots"] if s["long"]).update(long=False), "shot 24 has 14 words"),
    ("a third that stands still", lambda sc: [s.update(say="the cloud pulls at you and then pulls you up again.") for s in sc["shots"][9:21]], "the middle third of the film changes its picture less than"),
])
def test_the_long_shot_and_the_thirds_are_counted(name, do, word):
    said = _said(_cloud(), do); assert word in said, f"{name}: {said or 'nothing missed'}"


def test_one_shot_may_stay_and_the_film_keeps_the_judges_pace(felt_on):
    """The long shot is one clip of its own, never cut in two for a slow guide, and never slowed over 30%."""
    for f in _films():
        sc = FELT.carry(f)
        for w in (0.30, 0.345, 0.385):
            pl = SH.plan(sc, _voice(sc, 0.1, w), "D"); r = AB.pace_report(pl, "D"); long_ = [s for s in pl["shots"] if s["said"] == next(x["say"] for x in f["shots"] if x["long"])]
            assert r["problems"] == [] and r["in_pace"] and len(long_) == 1 and 4.2 <= long_[0]["end"] - long_[0]["start"] <= 6.5 and long_[0]["src"] == "picture" and max(s["slow"] for s in pl["shots"]) <= 1.3, (f["title"], w, r, [(s["i"], s["slow"]) for s in pl["shots"] if s["slow"] > 1.25])


# ------------------------------------------------------------------ point 3: the look inside
def _inside(pl): return next(s for s in pl["shots"] if s.get("inside") and s["src"] == "picture")


@pytest.mark.parametrize("name, do, word", [
    ("said and not shown", lambda sc: [s.update(view="extreme-close", seen="the man's belly in cloud") for s in sc["shots"] if s["view"] == "inside"], "has no shot of the view inside"),
    ("shown and not said", lambda sc: sc["rungs"][1].pop("inside"), "does not say what happens in there"),
    ("out of nowhere", lambda sc: sc["shots"][5].update(view="tiny-in-wide"), "the picture that turns to glass"),
    ("one camera for both", lambda sc: [s.update(cam="2b") for s in sc["shots"] if s["cam"] == "2a"], "a camera of its own"),
    ("too long for one take", lambda sc: sc["shots"][6].update(say="Your stomach stays behind you, down there where the green field was."), "carry 17"),
])
def test_a_look_inside_is_counted_only_when_it_is_used(name, do, word):
    sc = _cloud(); sc["shots"][6]["say"] = "Your stomach stays behind you down there,"; said = _said(sc, do); assert word in said, f"{name}: {said or 'nothing missed'}"


def test_there_is_no_quota_and_its_own_cell_shuts_it(setting, felt_on):
    assert not any(s["view"] == "inside" for s in _films()[1]["shots"]) and _said(_films()[1]) == "" == _said(_cloud()); assert "no quota" not in FMT.short_brief("D") and "THE LOOK INSIDE, only when the ANSWER" in FMT.short_brief("D")
    assert core.DEFAULTS["FELT_INSIDE_ON"][0] == "TRUE"; setting("FELT_INSIDE_ON", "FALSE"); b = FMT.short_brief("D")
    assert "THE LOOK INSIDE" not in b and '"inside"' not in b and "not used now" in _said(_cloud()) and "pictures_inside" not in {l["key"] for l in CG.lines("short", fmt="D")}


def test_its_picture_is_the_one_before_drawn_again_and_the_move_says_so(felt_on):
    sc = FELT.carry(_cloud()); pl = SH.plan(sc, _voice(sc), "D"); s = _inside(pl); a = pl["shots"][s["edit"]]; assert a["felt"]["view"] == "medium" and a["i"] == s["i"] - 1 and s["buy"] == LK.clip_s()
    t = FELT.edit_words(s); assert t.startswith("Edit this picture. Keep the very same man") and "his pose" in t and "clear pale glass" in t and "right place" in t and "the liver under the right ribs" in t and len(t) <= SK.TEXT_MOST and t.isascii(), t
    assert FELT.edit_words(s, "The heart behind the breastbone").startswith("The heart behind the breastbone. Edit"); m = LK.clip_words(s); assert "drained to clear glass" in m and "The gut flies up" in m and len(m) <= SK.TEXT_MOST, m
    assert not AB.cut_seen(a, s) and AB.cut_seen(a, dict(s, inside=None))      # the shot before runs into it: no cut for the eye, none for the count


@pytest.fixture
def studio(monkeypatch, tmp_path, felt_on):
    """The inside pass alone: its plan, its outside pictures as files, a maker and an eye that are scripted."""
    sc = FELT.carry(_cloud()); pl = SH.plan(sc, _voice(sc), "D"); bought, looks = [], []; answers = []
    for s in pl["shots"]:
        if s["src"] == "picture" and not s.get("inside"): (tmp_path / f"f{s['i']}.png").write_bytes(b"\x89PNG" + bytes([s["i"]]))
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None): bought.append((kind, text, list(refs), seed)); open(path, "wb").write(b"\x89PNGin"); return path
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: (looks.append((prompt, images)), answers.pop(0) if answers else None)[1])
    def go(*a, eye=None): answers[:] = a; own = {}; n = FELT.insides(pl, own, str(tmp_path), "SHFELT2I", 720, 1280, eye or {"open": True, "closed": ""}); return n, own
    return pl, bought, looks, go


YES = {"anatomy": True, "placed": True, "same": True, "why": "fine", "show": ""}
def _no(k, show=""): return dict(YES, **{k: False}, why="wrong", show=show)


def test_the_eye_sees_both_pictures_and_asks_the_three_things(studio, tmp_path):
    pl, bought, looks, go = studio; s = _inside(pl); n, own = go(YES); q, images = looks[0]
    assert n == 1 == len(bought) and own[s["i"]]["img"].endswith(f"f{s['i']}.png") and bought[0][0] == LK.FIGURE_KIND and bought[0][2] == [os.path.join(str(tmp_path), f"f{s['edit']}.png")] and len(images) == 2      # an edit of the outside picture, seen beside it
    for w in ("at a glance", "inside of a human body", "where it belongs", "same man", "same pose", "the liver under the right ribs"): assert w in q, w
    assert s["src"] == "picture" and pl["felt"]["inside"] == [{"shot": s["i"] + 1, "ok": True, "why": ""}]


@pytest.mark.parametrize("k", ["anatomy", "placed", "same"])
def test_a_no_is_made_once_more_with_what_to_show(studio, k):
    pl, bought, looks, go = studio; n, own = go(_no(k, "The heart behind the breastbone, the stomach under the left ribs"), YES)
    assert n == 2 == len(looks) and bought[1][1].startswith("The heart behind the breastbone") and bought[0][3] != bought[1][3] and _inside(pl)["i"] in own


@pytest.mark.parametrize("answers, eye, n", [((_no("same"), _no("placed")), None, 2), ((None, None), None, 2), ((), {"open": False, "closed": "no answer"}, 0)])
def test_after_two_noes_the_rung_stays_outside_and_the_film_goes_on(studio, answers, eye, n):
    """No second no, no unread picture and no closed eye reaches a clip: the shot is a later view of the camera before it, nothing is bought for it, and the pace still holds."""
    pl, bought, looks, go = studio; i = _inside(pl)["i"]; got, own = go(*answers, eye=eye); s = pl["shots"][i]; a = pl["shots"][i - 1]
    assert got == n == len(bought) and i not in own and not [x for x in pl["shots"] if x.get("inside")] and s["src"] == "same" and s["of"] == a["i"] and s["cam"] == a["cam"] and not s["buy"] and s["at"] > 0
    assert pl["felt"]["inside"][0]["ok"] is False and pl["felt"]["inside"][0]["why"]; mine = [x for x in pl["shots"] if x.get("cam") == a["cam"]]; r = AB.pace_report(pl, "D")
    assert all(x["at"] > (y.get("at") or 0) for y, x in zip(mine, mine[1:])) and all(max(x["zoom"], y.get("zoom", 1.0)) / min(x["zoom"], y.get("zoom", 1.0)) >= AB.VIEW_ZOOM - 1e-6 for y, x in zip(mine, mine[1:]) if x["i"] == y["i"] + 1) and r["problems"] == [], r


def test_its_price_is_counted_before_it_is_written_and_after(felt_on):
    L = {l["key"]: l for l in CG.lines("short", fmt="D")}; u = core.S("USD_INR", float); a, b = L["pictures_inside"], L["inside_look"]; assert a["n"] == FELT.INSIDE_MOST == 2 and a["unit_inr"] == pytest.approx(LK.plan_usd() * u, abs=1e-3) and b["n"] == 4 and b["calls"] == {"vision": 4} and b["inr"] > 0
    from whatifs.org import finance as FIN
    assert {"pictures_inside", "inside_look"} <= set(FIN.GOOGLE_ALSO); sc = FELT.carry(_cloud()); pl = SH.plan(sc, _voice(sc), "D"); n = lambda p: next((l["n"] for l in CG._picture_lines("D", p["shots"], 12, u) if l["key"] == "pictures_inside"), 0); assert n(pl) == 1
    sc = FELT.carry(_films()[1]); assert n(SH.plan(sc, _voice(sc), "D")) == 0
    core.set_setting("FELT_FORM_ON", "FALSE"); assert "pictures_inside" not in {l["key"] for l in CG.lines("short", fmt="D")}


def test_the_shot_before_runs_into_it_without_a_cut(tmp_path):
    """On a file: the clip inside begins as the frame before it and is itself after a third of a second."""
    import subprocess, cv2
    from whatifs import filmjudge as FJ
    a, b, f, j = (str(tmp_path / x) for x in ("a.mp4", "b.mp4", "f.png", "j.mp4"))
    for p, c in ((a, "0x305070"), (b, "0xe0d0b0")): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={c}:s=270x480:r=30:d=2", "-pix_fmt", "yuv420p", p], check=True)
    def at(p, n): c = cv2.VideoCapture(p); c.set(cv2.CAP_PROP_POS_FRAMES, n); return c.read()[1].astype(float)
    SH._frame_at(a, 2.0, f); was = at(b, 40); FELT.drain(b, f); assert abs(at(b, 0) - at(a, 59)).mean() < 12 and abs(at(b, 40) - was).mean() < 6 and abs(at(b, 5) - at(b, 0)).mean() > 10
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-i", b, "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]", j], check=True); assert FJ._cuts(j) == []


# ------------------------------------------------------------------ points 5 and 6: the facts, the ear
def test_no_felt_short_starts_while_nobody_checks_what_it_says(monkeypatch, tmp_path, setting, felt_on):
    import sys, types
    setting("SHORT_SHEET_FILE", str(tmp_path / "sheet.png")); monkeypatch.setattr(SL, "buy", lambda *a, **k: pytest.fail("something was paid")); monkeypatch.setitem(sys.modules, "whatifs.shortfacts", None)
    import whatifs
    monkeypatch.delattr(whatifs, "shortfacts", raising=False); why = LK.ready(); assert "checks the facts it speaks" in why and "\n" not in why and "FELT_FORM_ON" in why, why
    for on, word in ((False, "switched off"), (True, "")):
        m = types.ModuleType("whatifs.shortfacts"); m.on = lambda on=on: on; monkeypatch.setitem(sys.modules, "whatifs.shortfacts", m); monkeypatch.setattr(whatifs, "shortfacts", m, raising=False); assert (word in LK.ready()) if word else LK.ready() == ""
    setting("FELT_FORM_ON", "FALSE"); monkeypatch.setitem(sys.modules, "whatifs.shortfacts", None); monkeypatch.delattr(whatifs, "shortfacts", raising=False); assert LK.ready() == ""      # form D of today waits for nothing


def test_the_ear_without_pictures_is_recorded_and_costs_no_rewrite(monkeypatch, setting, felt_on):
    from whatifs import stranger as STRG
    monkeypatch.setattr(STRG, "hear", lambda *a, **k: {"status": "fail", "why": "could not say what happens", "said": "x"}); monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("a rewrite was asked for")); monkeypatch.setattr(SH, "write", lambda *a, **k: pytest.fail("written again"))
    for n in ("ear_on", "on"):
        if hasattr(STRG, n): monkeypatch.setattr(STRG, n, lambda *a, **k: True)
    rec = {}; sc = FELT.carry(_cloud()); v, pl, g = {"wav": "v.wav"}, {}, {"ok": True}
    assert SH._ear(sc, v, pl, g, "SHFELT2E", "D", "", [], "", {"premise": "x"}, False, rec) == (sc, v, pl, g) and "fail" in json.dumps(rec["stranger"])


def test_a_late_first_sentence_is_not_rewritten_without_its_pictures(monkeypatch, felt_on):
    """SEEN on the first join: the writer shortened the opening line alone, and shots 1 and 2 stood there showing the old one. The hush makes this gate near: eight words end at 3.5 s of the 3.6."""
    monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("the line was rewritten alone")); g = {"ok": False, "failed": [("short_open", "the hook ends at 3.8 s of the voice (limit 3.6 s)")]}; sc = FELT.carry(_cloud())
    v = {"timeline": {"units": [{"start": 0.0, "end": 3.8, "text": "Jump into a thundercloud, and you fall up."}]}, "wav": "v.wav", "seconds": 50.0}; assert SH._open_retry(sc, v, {}, g, "SHFELT2O", "D", "", [], "", {"premise": "x"}, False) == (sc, v, {}, g)
    assert "at most 8 words" in FELT.ORDER and "the first sentence has 9 words" in _said(_cloud(), lambda sc: sc["shots"][1].update(say="and you fall right up.")) and FELT.times(_cloud())[1][1] <= core.S("SHORT_HOOK_BY_S", float)


@pytest.mark.parametrize("name, do", [("sixteen words", lambda sc: sc["shots"][17].update(say="The rain freezes on both of your arms.")), ("three sentences", lambda sc: sc["shots"][10].update(say="You pull down to sink."))])
def test_a_pause_counts_in_what_one_clip_can_carry(name, do): assert "is asked for longer than one clip lasts" in _said(_cloud(), do), _said(_cloud(), do)


# ------------------------------------------------------------------ no text over a face
SLATE = os.path.join(ROOT, "whatifs", "data", "slate", "3-ten-times-taller.png")      # his approved kind of picture: a tall man, his face at 18% of the height


def _clip(tmp_path, name, crop):
    """A still clip of a tall man in a medium shot: the picture cut so that his face stands where the test wants it."""
    import cv2, subprocess
    im = cv2.imread(SLATE); h, w = im.shape[:2]; x, y, k = crop; cw, ch = int(w * k), int(h * k); x, y = int((w - cw) * x), int((h - ch) * y); p, o = str(tmp_path / f"{name}.png"), str(tmp_path / f"{name}.mp4"); cv2.imwrite(p, im[y:y + ch, x:x + cw])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", "1", "-i", p, "-vf", "scale=540:960,fps=10", "-pix_fmt", "yuv420p", o], check=True); return o


def _ink(path, pl, W, H):
    """[(start, end, style, box)] of every text of an .ass file, by the font's own widths."""
    m = AB.measure(H); out = []; st = {r[0]: (int(r[2]), int(r[-2])) for r in (ln[7:].split(",") for ln in open(path, encoding="utf-8").read().splitlines() if ln.startswith("Style: "))}
    import re
    def sec(x): a, b, c = x.split(":"); return int(a) * 3600 + int(b) * 60 + float(c)
    for r in (ln.split(",", 9) for ln in open(path, encoding="utf-8").read().splitlines() if ln.startswith("Dialogue:")):
        q = re.search(r"\\pos\(([\d.]+),([\d.]+)\)", r[9]); an = re.search(r"\\an(\d)", r[9]); fs = re.search(r"\\fs(\d+)", r[9]); size, mv = st[r[3]]; size = int(fs.group(1)) if fs else size; a = int(an.group(1)) if an else 2
        lines = re.sub(r"\{[^}]*\}", "", r[9]).split("\\N"); x, y = (float(q.group(1)), float(q.group(2))) if q else (W / 2, H - mv)
        sizes = [int(f.group(1)) if (f := re.search(r"\\fs(\d+)", k)) else size for k in r[9].split("\\N")]; w = max(AB._width(x, z, W, H, m) for x, z in zip(lines, sizes)); x0 = x if a in (7, 1) else x - w if a in (9, 3) else x - w / 2
        top = y if a >= 7 else y - size; low = top + sum(sizes[:-1]) + (float(m["top"]) + float(m["ratio"])) * sizes[-1]; out.append((sec(r[1]), sec(r[2]), r[3], (x0, top + float(m["top"]) * size, x0 + w, low)))
    return out


def _touches(ink, pl, W, H): return [(a, e, st, f["i"]) for a, e, st, b in ink for f in pl["felt"]["faces"] if a < f["b"] - 0.03 and e > f["a"] + 0.03 and f["box"][0] * W < b[2] and f["box"][2] * W > b[0] and f["box"][1] * H < b[3] and f["box"][3] * H > b[1]]


@pytest.mark.parametrize("name, crop, corner", [("the face at the right", (0.0, 0.0, 0.75), 7), ("the face at the left", (1.0, 0.2, 0.5), 9), ("the whole man", (0.5, 0.0, 1.0), 7)])
def test_no_text_lies_over_the_face_of_a_tall_man(tmp_path, monkeypatch, felt_on, name, crop, corner):
    """The rule on real pictures: gauge, top line and captions beside the box of the finder, forehead and hair in it, in every shot; the gauge changes its corner for a shot, or is left out of it."""
    W, H = 1080, 1920; monkeypatch.setattr(FELT, "FACE_STEP", 0.9); sc = FELT.carry(_cloud()); v = _voice(sc); pl = SH.plan(sc, v, "D"); c = _clip(tmp_path, "tall", crop); got = FELT.faces(pl, [c] * len(pl["shots"]), W, H); assert len(got) == len(pl["shots"]), "the finder does not see him"
    p = AB.ass(v, str(tmp_path / "c.ass"), pl, W, H); ink = _ink(p, pl, W, H); assert _touches(ink, pl, W, H) == []
    g = [x for x in ink if x[2] == "Gauge"]; assert g and all((x[3][0] < W / 4) == (corner == 7) for x in g), (got[0], g[:2])
    before = dict(pl, felt=dict(pl["felt"], faces=[])); before["felt"].pop("top_end", None); assert {x[2] for x in _ink(AB.ass(v, str(tmp_path / "d.ass"), before, W, H), pl, W, H)} == {"Top", "Cap", "Gauge"}


@pytest.mark.parametrize("box, gauge, caps", [([0.0, 0.05, 1.0, 0.3], 0, "all"), ([0.2, 0.3, 0.8, 0.70], 7, "low"), ([0.1, 0.0, 0.9, 0.95], 0, "none"), ([0.0, 0.02, 0.4, 0.2], 9, "all")])
def test_each_text_makes_way_in_its_own_order(tmp_path, felt_on, box, gauge, caps):
    """One shot of the middle holds a face there: only that shot's words move. The gauge: left, right, out. The caption: its place, lower, out. What is left out is not measured as too small on the file."""
    W, H = 1080, 1920; sc = FELT.carry(_cloud()); v = _voice(sc); pl = SH.plan(sc, v, "D"); s = pl["shots"][12]; pl["felt"]["faces"] = [{"i": 12, "a": s["start"], "b": s["end"], "box": box}]
    ink = _ink(AB.ass(v, str(tmp_path / "c.ass"), pl, W, H), pl, W, H); assert _touches(ink, pl, W, H) == []; mid = (s["start"] + s["end"]) / 2; on = lambda st, at: [x for x in ink if x[2] == st and x[0] <= at < x[1]]
    assert (not on("Gauge", mid)) if not gauge else (on("Gauge", mid)[0][3][0] > W / 2) == (gauge == 9); c = on("Cap", mid); assert (not c) if caps == "none" else c and (c[0][3][3] > 0.75 * H) == (caps == "low"), (c, caps)
    assert on("Gauge", s["end"] + 3)[0][3][0] < W / 4 and on("Cap", s["end"] + 3)[0][3][3] < 0.75 * H and bool(pl["type"].get("cap_gone")) == (caps == "none")


def test_the_top_line_leaves_for_a_face_or_is_not_shown(tmp_path, felt_on):
    W, H = 1080, 1920; sc = FELT.carry(_cloud()); v = _voice(sc)
    for at, end in ((2.0, 2.0), (0.0, None)):
        pl = SH.plan(sc, v, "D"); pl["felt"]["faces"] = [{"i": 1, "a": at, "b": 4.0, "box": [0.42, 0.02, 0.6, 0.2]}]; ink = _ink(AB.ass(v, str(tmp_path / "c.ass"), pl, W, H), pl, W, H); top = [x for x in ink if x[2] == "Top"]; first = min(x[0] for x in ink if x[2] == "Gauge")
        assert _touches(ink, pl, W, H) == [] and ([round(x[1], 2) for x in top] == [end] and abs(first - end) < 0.05 if end else not top and first < 0.05 and pl["type"]["top_gone"])


def test_a_face_that_moves_in_its_shot_is_one_box_and_a_blow_makes_it_wider(tmp_path, felt_on):
    import subprocess
    W, H = 1080, 1920; sc = FELT.carry(_cloud()); pl = SH.plan(sc, _voice(sc), "D"); a, b = _clip(tmp_path, "a", (0.95, 0.0, 0.75)), _clip(tmp_path, "b", (1.0, 0.0, 0.6)); j = str(tmp_path / "j.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-i", b, "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]", j], check=True)
    n = len(pl["shots"]); one, two, both = (FELT.faces(pl, [c] * n, W, H)[17]["box"] for c in (a, b, j)); assert both[0] <= min(one[0], two[0]) + 0.02 and both[2] >= max(one[2], two[2]) - 0.02 and both[3] >= max(one[3], two[3]) - 0.02, (one, two, both)
    f = FELT.faces(pl, [a] * n, W, H); calm, blow = f[17]["box"], next(x["box"] for x in f if pl["felt"]["rungs"][pl["shots"][x["i"]]["beat"]]["fx"] == "shake"); assert blow[0] < calm[0] - 0.04 and blow[3] > calm[3] + 0.04


# ------------------------------------------------------------------ the words that worked when the whole film was made by hand
def test_the_words_that_worked_reach_the_orders(felt_on):
    """A close-up names only the gear that is in it; the man from the waist up is flung about; every clip but a look inside is violent from its first frame; nothing else is pushed out for it."""
    sc = FELT.carry(_cloud()); pl = SH.plan(sc, _voice(sc), "D"); own = [s for s in pl["shots"] if s["src"] == "picture"]; b = FMT.short_brief("D"); assert "blue lips" in b and "a verb that hits" in b
    for s in own:
        c = FELT.moved(s); assert ("violently from the very first frame" in c and "realistic physics" in c) != bool(s.get("inside")) and LK.plain(s["moves"][0]).rstrip(" .,;:-")[1:] in c, c
        if s.get("inside"): continue
        t, lost = LK._fit(s); v = s["felt"]["view"]; assert not lost and ("flung one way" not in t or v == "medium") and ("no horizon" in t) == (v == "own-eyes-down"), (v, lost, t)
        if v == "extreme-close": assert LK.plain(sc["gear"]) not in t and "wearing " in t, t
    assert sum("flung one way" in LK._fit(s)[0] for s in own if s["felt"]["view"] == "medium") >= 2
    g = {"gear": "orange T-shirt with one broad white band, navy knee-length shorts, white sneakers", "view": "extreme-close"}
    assert FELT.worn_here({"picture": "one white sneaker frozen to the ice, laces stiff", "felt": g}) == "white sneakers"
    assert FELT.worn_here({"picture": "his eye, ice on the lashes", "felt": g}) == "orange T-shirt with one broad white band" and FELT.worn_here({"picture": "his eye", "felt": dict(g, view="medium")}) == g["gear"]
