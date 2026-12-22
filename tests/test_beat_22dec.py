"""THE BEAT SHEET (whatifs/beat.py): a Short's plan is made to the numbers of the top Shorts, a miss is mended for free or put on record, one row a
Short, and nothing it adds may hold a Short that today's gates would pass. Fake mode, no keys, no network."""
import json, os, pytest
from tests.test_s1d_look import SC
from whatifs import beat as BEAT, core, formats as FMT, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

ROWS = ("first_picture", "first_words", "first_change", "pictures", "pace", "light", "first_caption", "words", "last_shot")      # the ruling's nine, in its order


def r8():
    """R8 of the ruling: ONE SHOT PLAN of 55.0 s - cuts at 1.6, 3.2, 5.0, 6.8, 8.4, then 28 shots of 1.61 s to 53.5, the loop 53.5 to 55.0."""
    at = [0.0, 1.6, 3.2, 5.0, 6.8, 8.4] + [round(8.4 + 1.61 * k, 2) for k in range(1, 28)] + [53.5]; end = at[1:] + [55.0]
    shots = [{"i": i, "beat": i, "src": "picture", "type": "kling" if a < 9 else "still", "start": a, "end": e, "picture": "a wave", "said": "a wave", "figure": False} for i, (a, e) in enumerate(zip(at, end))]
    shots[-1].update(src="loop", loop=True, type="kling")
    return {"format": "D", "seconds": 55.0, "shots": shots, "loop_at": 53.5}

def tl_of(words=163, first=0.25, hook_end=3.5, total=55.0):
    """A voice timeline: a first sentence of 10 words from `first` to `hook_end`, then the rest in one line; `words` words in all."""
    def u(i, a, e, n): return {"i": i, "text": " ".join(["word"] * n) + ".", "start": a, "end": e, "words": [{"w": "word", "s": round(a + (e - a) * k / n, 3), "e": round(a + (e - a) * (k + 1) / n, 3)} for k in range(n)]}
    return {"duration": total, "units": [u(0, first, hook_end, 10), u(1, hook_end + 0.2, total - 0.6, words - 10)]}

def state(rows): return {r["row"]: r["state"] for r in rows}


# ------------------------------------------------------------------ the table and the plan
def test_the_table_holds_the_rulings_numbers_and_says_which_rows_mend():
    T = BEAT.TABLE; assert tuple(T) == ROWS and [T[k]["n"] for k in ROWS] == list(range(1, 10))
    assert {k for k in ROWS if T[k]["kind"] == "AIM"} == {"light", "words"} and all(T[k]["kind"] in ("MEND", "AIM") for k in ROWS)
    assert (T["first_words"]["voice_s"], T["first_words"]["tol_s"]) == (0.3, 0.1) and not any("sentence" in k or "hook" in k for k in T["first_words"])      # the sentence's end is the cell SHORT_HOOK_BY_S: no second 3.6 here
    assert (T["first_change"]["first_s"], T["first_change"]["by_s"], T["first_change"]["changes"]) == (2.0, 3.0, (1, 2))
    assert (T["pictures"]["by_s"], T["pictures"]["shots"], T["pictures"]["different"], T["pictures"]["aim_different"]) == (9.0, 5, 3, 5)
    assert (T["pace"]["median_s"], T["pace"]["longest_s"], T["pace"]["third_per_10s"], T["pace"]["near_s"]) == ((1.4, 1.75), 5.0, 4.5, 1.6)
    assert T["light"]["luma"] == 80 and T["first_caption"]["at_s"] == 0.0 and T["last_shot"]["last_s"] == (1.2, 3.8)
    assert (T["words"]["wps"], T["words"]["retake"]) == ((2.8, 3.1), (2.7, 3.15))

def test_the_rulings_own_plan_passes_every_row_a_plan_can_answer():
    rows = BEAT.plan_rows(r8(), tl_of(), "D"); st = state(rows)
    assert st == {k: "pass" for k in ("first_words", "first_change", "pictures", "pace", "words", "last_shot")}, rows
    n = BEAT.numbers(r8(), "D")
    assert (n["shots"], n["first_s"], n["median_s"], n["longest_s"], n["last_s"]) == (34, 1.6, 1.61, 1.8, 1.5) and (n["changes"], n["begun"]) == (1, 6)      # R8's own arithmetic
    assert [round(x * 55 / 30) for x in n["thirds"]] == [11, 11, 11] and not [a for r in rows for a in r["aims"]], n

@pytest.mark.parametrize("row,break_it", [
    ("first_words", lambda p, t: t.update(tl_of(first=0.6))),
    ("first_change", lambda p, t: join(p, 1)),
    ("pictures", lambda p, t: [s.update(of=0, src="same") for s in p["shots"][1:6]]),
    ("pace", lambda p, t: [join(p, k) for k in (12, 12, 12)]),
    ("words", lambda p, t: t.update(tl_of(words=190))),
    ("last_shot", lambda p, t: (p["shots"][-2].update(end=54.2), p["shots"][-1].update(start=54.2)))])
def test_a_planted_fault_is_caught_by_its_own_row_and_by_no_other(row, break_it):
    p, t = r8(), tl_of(); break_it(p, t); st = state(BEAT.plan_rows(p, t, "D"))
    assert [k for k, v in st.items() if v == "miss"] == [row], BEAT.plan_rows(p, t, "D")

def join(p, k):
    """Shot k goes on over the next one: one cut taken out."""
    p["shots"][k - 1]["end"] = p["shots"][k]["end"]; del p["shots"][k]

def test_an_aim_missed_inside_a_mended_row_is_told_and_the_row_still_counts():
    p, t = r8(), tl_of(hook_end=4.4); p["shots"][3]["type"] = "still"
    rows = {r["row"]: r for r in BEAT.plan_rows(p, t, "D")}
    assert rows["first_words"]["state"] == "pass" and "4.4" in rows["first_words"]["aims"][0]                                    # the sentence's end is an AIM
    assert rows["pictures"]["state"] == "pass" and any("does not move" in a for a in rows["pictures"]["aims"]), rows["pictures"]


# ------------------------------------------------------------------ paced: the plan nearest 1.6, never a plan today's gate would hold
def scenes(cuts, total, loop=1.5):
    """A Short's scenes before their views: (start, end) from `cuts`, the loop its last `loop` seconds."""
    at = [0.0] + list(cuts); end = at[1:] + [round(total - loop, 2)]
    s = [{"i": i, "beat": i, "scene": i, "src": "picture", "type": "still", "move": "orbit", "buy": 0, "start": a, "end": e, "picture": "a wave", "said": "a wave", "figure": False} for i, (a, e) in enumerate(zip(at, end))]
    return s + [{"i": len(s), "beat": len(s) - 1, "src": "loop", "loop": True, "type": "kling", "start": end[-1], "end": total, "picture": "a wave", "said": ""}]

EVEN = scenes([round(3.6 * k, 2) for k in range(1, 15)], 55.5)      # 15 scenes of 3.6 s

def test_paced_keeps_the_plan_nearest_1_6_not_the_first_in_pace(setting):
    setting("SHORT_BEAT_ON", "FALSE"); old = AB.pace_report({"shots": AB.paced(EVEN, "D", 55.5), "seconds": 55.5}, "D")
    assert old["in_pace"] and old["median_s"] == 1.8                                                                              # today: the first plan in the film judge's band, at its slow edge
    setting("SHORT_BEAT_ON", "TRUE"); new = AB.paced(scenes([round(3.2 * k, 2) for k in range(1, 17)], 55.9), "D", 55.9)
    n = BEAT.numbers({"shots": new, "seconds": 55.9}, "D"); assert n["median_s"] == 1.6 and state(BEAT.plan_rows({"shots": new, "seconds": 55.9}, None, "D"))["pace"] == "pass", n
    # 3.6 s scenes can only be cut into 1.8 or 1.2: neither is inside 1.4 to 1.75 - the plan nearest 1.6 that the film judge's own band takes stands, and the miss is on record
    n = BEAT.numbers({"shots": AB.paced(EVEN, "D", 55.5), "seconds": 55.5}, "D"); assert n["median_s"] == 1.8 and n["in_pace"], n

def test_paced_never_gives_a_plan_todays_gate_would_hold_where_todays_plan_passes(setting):
    """THE FAULT the ruling's 'start at 1.75' alone would bring: scenes of 1.8 to 2.3 s cut at 1.75 s give shots of about 1.1 s, a median under the film
    judge's 1.3 - a plan the short gate holds. The steps over 1.75 are tried too."""
    import random; rnd = random.Random(22); worse = miss_old = miss_new = n = 0
    while n < 150:
        cuts, t = [], 0.0
        for k in range(rnd.randint(12, 20)): t = round(t + rnd.uniform(3.0, 4.3) if not k else t + rnd.uniform(1.8, 5.2), 2); cuts.append(t)
        total = round(t + 1.2, 2)
        if not 45 <= total <= 75: continue
        n += 1; sh = scenes(cuts[:-1], total)
        setting("SHORT_BEAT_ON", "FALSE"); a = {"shots": AB.paced(sh, "D", total), "seconds": total}
        setting("SHORT_BEAT_ON", "TRUE"); b = {"shots": AB.paced(sh, "D", total), "seconds": total}
        worse += not AB.pace_report(a, "D")["problems"] and bool(AB.pace_report(b, "D")["problems"])
        miss = lambda p: sum(r["state"] == "miss" for r in BEAT.plan_rows(p, None, "D")); miss_old += miss(a); miss_new += miss(b)
    assert worse == 0 and miss_new < miss_old, (worse, miss_old, miss_new)


# ------------------------------------------------------------------ row 2: one number for the first sentence, and the voice's silent head
def test_the_hook_cells_carry_the_new_number_and_the_writer_is_told_ten_words(setting):
    assert [core.DEFAULTS[k][0] for k in ("SHORT_HOOK_BY_S", "SHORT_HOOK_WORDS_AIM", "SHORT_HOOK_WORDS_MAX")] == ["3.6", "10", "12"]
    setting("SHORT_HOOK_WORDS_AIM", core.DEFAULTS["SHORT_HOOK_WORDS_AIM"][0]); setting("SHORT_WPS", "3.0"); setting("COLD_WHY", "")
    assert SEAT.hook_words() == 10 and "at most 10 words" in FMT.short_brief("D") and "inside 3.6 seconds" in FMT.short_brief("D")
    assert SEAT.LEAD_S + 10 / 3.0 <= core.S("SHORT_HOOK_BY_S", float)                                                             # ten words at the guide's pace, from where the voice now starts, end inside it
    setting("SHORT_BEAT_ON", "FALSE"); assert SEAT.hook_words() == 9                                                               # the head not cut: the voice starts at 0.35 as before, and one word less fits

def _cell(k): return next((str(r.get("value")) for r in core.store().rows("Settings") if r.get("key") == k), None)

def test_the_live_cells_move_once_and_only_from_the_old_default(setting):
    from whatifs import manage as MG
    setting("SHORT_HOOK_BY_S", "3"); setting("SHORT_HOOK_WORDS_AIM", "8"); setting("BEAT_FLIPS_DONE", "")
    assert MG.beat_upgrade(core.store()) == ["SHORT_HOOK_BY_S", "SHORT_HOOK_WORDS_AIM"] and (_cell("SHORT_HOOK_BY_S"), _cell("SHORT_HOOK_WORDS_AIM")) == ("3.6", "10") and _cell("BEAT_FLIPS_DONE").strip()
    core.set_setting("SHORT_HOOK_BY_S", "3"); assert MG.beat_upgrade(core.store()) == [] and _cell("SHORT_HOOK_BY_S") == "3"      # stamped: a 3 he types later stays
    setting("BEAT_FLIPS_DONE", ""); core.set_setting("SHORT_HOOK_BY_S", "2.5"); core.set_setting("SHORT_HOOK_WORDS_AIM", "8")
    assert MG.beat_upgrade(core.store()) == ["SHORT_HOOK_WORDS_AIM"] and _cell("SHORT_HOOK_BY_S") == "2.5"                          # a value he typed is never touched
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("try: beat_upgrade(st)") == src.count("try: v12v2c_upgrade(st)") == 2      # setup and the daily upgrade both run it

def _spoken(sc, ep, tmp_path):
    wd = str(tmp_path / ep); os.makedirs(wd, exist_ok=True)
    with FMT.short_using("D"): return SH.voice(sc, ep, wd)

def test_the_voices_silent_head_is_cut_so_that_it_speaks_by_0_3_s(tmp_path, setting):
    import soundfile as sf
    setting("SHORT_BEAT_ON", "FALSE"); old = _spoken(SC, "SHB1", tmp_path); o = old["timeline"]; wav0, sr = sf.read(old["wav"]); at0 = BEAT.first_word(o)
    assert at0 >= 0.35 and "beat" not in old
    setting("SHORT_BEAT_ON", "TRUE"); new = _spoken(SC, "SHB1", tmp_path); n = new["timeline"]; wav1, sr1 = sf.read(new["wav"]); cut = new["beat"]["head_cut_s"]
    assert BEAT.first_word(n) == pytest.approx(SEAT.LEAD_S, abs=0.002) and cut == pytest.approx(at0 - SEAT.LEAD_S, abs=0.002) and BEAT.voice_row(n)["state"] == "pass"
    assert sr1 == sr and len(wav0) - len(wav1) == pytest.approx(cut * sr, abs=2) and new["seconds"] == n["duration"] == pytest.approx(old["seconds"] - cut, abs=0.002)
    for a, b in zip(o["units"], n["units"]):                                                                                      # every time of the timeline moved with the sound, and nothing else changed
        assert (b["start"], b["end"]) == (pytest.approx(a["start"] - cut, abs=0.002), pytest.approx(a["end"] - cut, abs=0.002)) and a["text"] == b["text"]
        assert all(y["s"] == pytest.approx(x["s"] - cut, abs=0.002) and y["e"] == pytest.approx(x["e"] - cut, abs=0.002) for x, y in zip(a["words"], b["words"]))
    import numpy as np
    k = int(round(cut * sr)); assert np.allclose(wav0[k:k + sr], wav1[:sr], atol=4e-3) and np.abs(wav1[:sr]).max() > 0.05      # the same take from there on (the room tone of the master chain is new noise each time)

def test_the_head_is_never_cut_into_the_voice_nor_a_short_under_its_floor(tmp_path):
    import numpy as np, soundfile as sf
    def v(first, start, total, name):
        p = str(tmp_path / name); sf.write(p, np.zeros(int(total * 24000)), 24000); t = tl_of(first=first, total=total); t["units"][0]["start"] = start; return {"wav": p, "timeline": t, "seconds": total}
    a = BEAT.head(v(0.9, 0.35, 55.0, "a.wav"), 45.0); assert a["beat"]["head_cut_s"] == 0.35 and a["timeline"]["units"][0]["start"] == 0.0      # the line's own sound begins at 0.35 (a breath, a word heard late): never cut
    b = BEAT.head(v(0.4, 0.35, 45.1, "b.wav"), 45.0); assert "head_cut_s" not in b["beat"] and b["seconds"] == 45.1 and "45" in b["beat"]["head"]      # it would take the Short under its format's floor: a hold it did not have
    c = BEAT.head(v(0.25, 0.2, 55.0, "c.wav"), 45.0); assert "beat" not in c                                                       # it speaks in time already


# ------------------------------------------------------------------ row 7: the first spoken words are on screen from the first frame
def _ass(tl, pl, tmp_path, name):
    p = AB.ass(tl, str(tmp_path / name), pl, 1080, 1920); return p, [l for l in open(p, encoding="utf-8").read().splitlines() if l.startswith("Dialogue:") and ",Cap," in l]

def test_the_first_caption_is_on_the_first_frame_and_no_other_caption_moves(tmp_path, setting):
    from tests.test_s1d_captions import _script, _timeline
    sc = _script(14); tl = _timeline(sc, lead=0.25); pl = AB.plan(sc, tl, "D")
    setting("SHORT_BEAT_ON", "FALSE"); p0, off = _ass(tl, pl, tmp_path, "off.ass"); setting("SHORT_BEAT_ON", "TRUE"); p1, on = _ass(tl, pl, tmp_path, "on.ass")
    assert off[0].split(",")[1] == "0:00:00.25" and on[0].split(",")[1] == "0:00:00.00" and on[0].split(",")[2] == off[0].split(",")[2] and on[1:] == off[1:]
    assert (BEAT.caption_row(p1)["state"], BEAT.caption_row(p0)["state"]) == ("pass", "miss") and "0.25" in BEAT.caption_row(p0)["miss"][0]
    assert BEAT.caption_row(str(tmp_path / "none.ass"))["state"] == "not measured"
    # the word being spoken still lights up when it is spoken (the group's clock starts earlier, its words do not)
    lit = lambda l: [int(x) for x in __import__("re").findall(r"\\t\((\d+),", l)]
    if lit(off[0]): assert lit(on[0])[0] == lit(off[0])[0] + 250
    # a form without a pace of its own keeps its captions as they were
    sc = _script(8); tl = _timeline(sc, lead=0.25); pl = AB.plan(sc, tl, "A"); assert _ass(tl, pl, tmp_path, "a.ass")[1][0].split(",")[1] == "0:00:00.25"


# ------------------------------------------------------------------ row 8: one free retake at the voice step
def _narrated(monkeypatch, tmp_path, secs):
    """narrate as a stub: takes of secs[False] seconds (gaps held short) and secs[True] seconds (its own gaps), each of the script's own words. Returns the calls."""
    import numpy as np, soundfile as sf, types
    calls = []
    def narrate(text, blend, out, **kw):
        free = bool(kw.get("gap_free")); calls.append(free); d = secs[free]; os.makedirs(os.path.dirname(out), exist_ok=True); sf.write(out + ".wav", np.zeros(int(d * 24000)), 24000)
        json.dump(tl_of(words=160, first=0.25, total=d), open(out + "_timeline.json", "w")); return types.SimpleNamespace(wav_path=out + ".wav", timeline_path=out + "_timeline.json", duration=d)
    monkeypatch.setattr("whatifs.voice.narrate", narrate); return calls

@pytest.mark.parametrize("short,own,calls,kept,why", [
    (55.0, 60.0, [False], 55.0, ""),                    # 2.91 words a second: in the band, one take as before
    (50.0, 54.0, [False, True], 54.0, "retake"),        # 3.2: too fast - spoken again with its own gaps (the speech from the voice cache, Rs 0): 2.96
    (50.0, 70.0, [False, True], 50.0, "no better"),     # the other take is further off (2.29): the first one stands
    (48.0, 76.0, [False, True], 48.0, "no better"),     # it would leave the format's 45 to 75 s: a hold it did not have
    (62.0, 66.0, [False], 62.0, "slow")])               # 2.58: too slow - a longer take cannot help, and nothing free makes it faster: on record
def test_one_free_retake_where_the_words_run_outside_the_band(monkeypatch, tmp_path, setting, short, own, calls, kept, why):
    setting("SHORT_GAP_MAX_S", core.DEFAULTS["SHORT_GAP_MAX_S"][0])
    got = _narrated(monkeypatch, tmp_path, {False: short, True: own}); v = _spoken(SC, "SHB8", tmp_path)
    import soundfile as sf
    assert got == calls and v["seconds"] == kept == round(sf.info(v["wav"]).duration, 2), (got, v["seconds"], v.get("beat")); said = json.dumps(v.get("beat") or {})
    assert (why in said) if why else "beat" not in v, said

def test_no_retake_with_the_cell_off(monkeypatch, tmp_path, setting):
    setting("SHORT_GAP_MAX_S", core.DEFAULTS["SHORT_GAP_MAX_S"][0]); setting("SHORT_BEAT_ON", "FALSE"); got = _narrated(monkeypatch, tmp_path, {False: 50.0, True: 54.0}); assert _spoken(SC, "SHB8O", tmp_path)["seconds"] == 50.0 and got == [False]


# ------------------------------------------------------------------ row 9: the last shot is long enough to be seen (code moves the loop's start, nothing is bought)
@pytest.mark.parametrize("last,off,on_", [("The lamp stays awake.", 1.15, 1.2), ("The lamp never sleeps again in your street.", 1.5, 1.5), ("It stays.", 0.49, 0.49)])
def test_a_loop_too_short_to_be_seen_starts_a_little_earlier(setting, last, off, on_):
    from tests.test_s1d_captions import _script, _timeline
    sc = _script(14); sc["beats"][-1]["line"] = last; tl = _timeline(sc, lead=0.25)
    def end(): pl = AB.plan(sc, tl, "D"); a, b = pl["shots"][-2:]; assert a["end"] == b["start"] == pl["loop_at"] == pl["scenes"][-1]["end"] and b["src"] == "loop"; return round(pl["seconds"] - pl["loop_at"], 2), pl
    setting("SHORT_BEAT_ON", "FALSE"); assert end()[0] == off
    setting("SHORT_BEAT_ON", "TRUE"); s, pl = end(); assert s == on_                                                              # 1.2 where the last scene keeps LAST_SCENE_S; a last scene too short for both stays as it was, on record
    assert {r["row"]: r["state"] for r in BEAT.plan_rows(pl, None, "D")}["last_shot"] == ("pass" if on_ >= 1.2 else "miss")
    if on_ == 1.2: setting("SHORT_LOOP_S", "0.8"); assert end()[0] == 0.8                                                          # a loop he set shorter himself stays his


# ------------------------------------------------------------------ rows 1 and 6: the first picture, before its clip is bought (form D's real make, to the end of its pictures and clips)
YES = {"seen": "a tornado tearing a road apart", "moment": "happening", "size": "over a half"}
CALM = {"seen": "a man on an empty road", "moment": "before", "size": "over a half"}
SMALL = {"seen": "a thin tornado far away", "moment": "happening", "size": "under a quarter"}

class Stop(Exception): pass

def _first(tmp_path, monkeypatch, setting, ep, looks=(YES,), lumas=(100,), eye=None, door=None):
    """form D's make() to its captions. looks = the answers of the first picture's own look, in order (the last one repeats); lumas = the grey of picture 1 as it is
    made, in order; eye(n) = the picture eye's n-th answer on picture 1. Returns (events of picture 1 and of every clip, plan, what stands in f0.png)."""
    import cv2
    from tests.test_clipstart_22dec import _picture
    from tests.test_s1d_look import _png
    from whatifs import models as M, sellers as SL
    setting("SHORT_SIGHTS_ON", "TRUE"); setting("SHORT_PICTURE_MEND_ON", "TRUE"); setting("SHORT_STILLS_LOOK_ON", "FALSE"); setting("SHORT_SHEET_FILE", _png(tmp_path / "sheet.png"))
    wd = str(tmp_path / ep); os.makedirs(wd); ev = []; n = {"look": 0, "eye": 0, "pic": 0}; real = SL.buy
    with FMT.short_using("D"): v = SH.voice(SC, ep, wd); pl = SEAT.shape(SH.plan(SC, v["timeline"], "D"), SC, "D")
    pl["premise"] = "What if a tornado reached you in sixty seconds?"
    def buy(kind, text, ep_, path, start=None, refs=(), voice=None, seed=None):
        real(kind, text, ep_, path, start=start, refs=refs, voice=voice, seed=seed)
        if os.path.basename(str(path)) == "f0.png":
            y = lumas[min(n["pic"], len(lumas) - 1)]; n["pic"] += 1; cv2.imwrite(str(path), _picture(1280, 720, y)); ev.append(("picture", seed, text, y))
        return path
    def vision(system, prompt, images, episode=None):
        if "You are shown the FIRST picture" in prompt:
            assert pl["premise"] in prompt and len(images) == 1; r = looks[min(n["look"], len(looks) - 1)]; n["look"] += 1; ev.append(("look", core.COST_MARK.name))
            if isinstance(r, Exception): raise r
            return r
        if " ".join(SC["beats"][0]["picture"].split()) not in prompt or not eye: return {"shows": True, "clean": True, "why": "fine"}
        n["eye"] += 1; return eye(n["eye"])
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(M, "ask_vision", vision)
    monkeypatch.setattr("whatifs.looks.clip", lambda img, mo, out, *a, **k: ev.append(("clip", os.path.basename(out))))
    for cut in ("_sight_still", "_closer", "_reverse"): monkeypatch.setattr(SH, cut, lambda *a, **k: None)                       # the views and the loop are not looked at here (their own tests: tests/test_s1d_clips.py)
    if door is not None: monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: door)
    monkeypatch.setattr(AB, "ass", lambda *a, **k: (_ for _ in ()).throw(Stop()))
    with FMT.short_using("D"), pytest.raises(Stop): SH.make(SC, v, pl, ep, wd)      # nothing here ever stops the Short: every case reaches its captions
    pics = [e for e in ev if e[0] == "picture"]; at = next(i for i, e in enumerate(ev) if e[0] == "clip"); assert not [e for e in ev[at:] if e[0] != "clip"], ev      # everything about picture 1 is settled before the first clip is paid
    return pics, sum(e[0] == "look" for e in ev), pl, SEAT.light_of(os.path.join(wd, "f0.png"))["luma"]

def _row1(pl): return BEAT.picture_row(pl)

def test_a_first_picture_that_shows_only_the_place_is_made_again_before_its_clip(tmp_path, monkeypatch, setting):
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBP1", looks=(CALM, YES), lumas=(100, 110))
    assert [p[1] for p in pics] == ["SHBP1|0", "SHBP1|0|beat1"] and looks == 2 and luma == 110 and BEAT.FIRST_SHOW.strip() in pics[1][2] and BEAT.FIRST_SHOW.strip() not in pics[0][2]
    r = _row1(pl); assert r["state"] == "pass" and "happening" in r["is"] and "made again" in r["is"], r

@pytest.mark.parametrize("ans", [CALM, SMALL])
def test_still_a_no_after_its_two_tries_goes_on_with_the_miss_on_record(tmp_path, monkeypatch, setting, ans):
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBP2", looks=(ans,), lumas=(100, 110, 120))
    assert len(pics) == 1 + SH.PICTURE_FIX_TRIES and looks == 3 and luma == 100                                                    # no better: the picture that was there first stands
    r = _row1(pl); assert r["state"] == "miss" and ans["seen"] in r["miss"][0], r

def test_a_remade_first_picture_the_picture_eye_fails_is_set_aside(tmp_path, monkeypatch, setting):
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBP3", looks=(CALM, YES), lumas=(100, 110, 120), eye=lambda n: {"shows": n == 1, "clean": True, "why": "a beach"})
    assert len(pics) == 3 and looks == 1 and luma == 100 and _row1(pl)["state"] == "miss"                                          # never PictureHeld from here, and never a picture the eye did not pass

def test_the_eyes_own_remakes_are_counted_in_the_same_two_tries(tmp_path, monkeypatch, setting):
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBP4", looks=(CALM,), eye=lambda n: {"shows": n == 3, "clean": True, "why": "a beach"})
    assert [p[1] for p in pics] == ["SHBP4|0", "SHBP4|0|eye1", "SHBP4|0|eye2"] and looks == 1

@pytest.mark.parametrize("bad", [None, {"moment": "maybe", "size": "over a half"}, RuntimeError("no answer")])
def test_a_look_that_cannot_be_read_is_not_measured_and_nothing_is_made_again(tmp_path, monkeypatch, setting, bad):
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBP5", looks=(bad,)); assert len(pics) == 1 and looks == 1 and _row1(pl)["state"] == "not measured"

def test_a_first_picture_under_80_and_the_margin_is_made_again_once_and_the_brighter_stands(tmp_path, monkeypatch, setting):
    floor, aim = SH.first_floor({"luma_min": 70.0}), BEAT.TABLE["light"]["luma"] + SEAT.FIRST_MARGIN; assert (floor, aim) == (81, 86)
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBP6", lumas=(83, 95)); assert len(pics) == 2 and luma == 95 and SH.FIRST_LIGHT.strip() in pics[1][2] and BEAT.FIRST_SHOW.strip() not in pics[1][2]
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBP7", lumas=(83, 60)); assert len(pics) == 2 and luma == 83     # darker: lifted to the floor by code it is still no brighter than the first
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBP8", lumas=(86, 95)); assert len(pics) == 1 and luma == 86
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBP9", lumas=(78, 83)); assert [p[1] for p in pics] == ["SHBP9|0", "SHBP9|0|light"] and luma == 83      # made again for its light already: once, not twice

def test_nothing_is_asked_with_the_cell_off_or_the_money_door_shut(tmp_path, monkeypatch, setting):
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBPA", looks=(CALM,), lumas=(83,), door=(False, "no money")); assert len(pics) == 1 and looks == 0 and _row1(pl)["state"] == "not measured"
    setting("SHORT_BEAT_ON", "FALSE"); pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBPB", looks=(CALM,), lumas=(83,)); assert len(pics) == 1 and looks == 0

def test_a_first_picture_the_eye_made_again_too_dark_is_lifted_before_its_clip(tmp_path, monkeypatch, setting):
    """THE HOLE beside part 1: the light of picture 1 was read again after the picture eye's re-make and then not held to anything - its clip was bought at 77."""
    setting("SHORT_BEAT_ON", "FALSE")
    pics, looks, pl, luma = _first(tmp_path, monkeypatch, setting, "SHBPC", lumas=(100, 77), eye=lambda n: {"shows": n == 2, "clean": True, "why": "a beach"})
    assert [p[1] for p in pics] == ["SHBPC|0", "SHBPC|0|eye1"] and luma >= SH.first_floor({"luma_min": 70.0}), luma

def test_the_first_look_asks_the_rulings_words_and_code_decides():
    assert BEAT.FIRST_LOOK.format(premise="X") == ('You are shown the FIRST picture of a short vertical video, as a stranger sees it on a phone for a third of a second, without sound. The video\'s premise: "X". '
        '1. seen - in at most 8 words: the largest thing in the picture and what it is doing. 2. moment - choose one: "happening" (the premise\'s danger or wonder itself is in plain sight), '
        '"before" (only the place or a person, nothing unusual to see yet), "after" (only its result), "absent". 3. size - how much of the picture\'s height the danger or wonder fills: '
        '"under a quarter", "a quarter to a half", "over a half". Return ONLY JSON: {"seen": "", "moment": "", "size": ""}')
    assert [BEAT.judged(x)["ok"] for x in (YES, CALM, SMALL, dict(YES, size="a quarter to a half"), dict(YES, moment="after"))] == [True, False, False, True, False] and BEAT.judged({}) is None and BEAT.judged("x") is None
