"""PART B LIST C (the desk, 12 Dec 2026; NOTES/LIVE_AUDIT/TOOLS_PARTB_FORMATC_BRIEF.md) - FORMAT C "The whole story": the whole what-if inside one Short
of about 2:00 to 2:45, built on the machinery of the scenes formats A and B. Every rule is proven both ways: it passes when kept and fails when broken."""
import json, math, os
import pytest
from whatifs import core, contract as CON, formats as FMT, shorts2 as SH, fakes as FK, shortab as AB, costguard as CG
from whatifs.org import shortseat as SEAT


def script(fmt="C", premise="What if the Moon left tonight?", before=""):
    """The offline writer's Short in a format."""
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))


# ------------------------------------------------------------------ C1: the format is data, its cells as A's, ships off
def test_c1_format_c_is_data_with_its_own_cells_and_ships_off(setting):
    c = FMT.SHORTS["C"]
    assert (c["name"], c["camera"], c["label"], c["ending"], c["scenes"], c["caption_words"], c["top_s"], c["hooks"]) == ("The whole story", "scenes", "clock", "whole", (30, 42), 2, 3.0, ("you_pov",))
    assert c["turn"] == FMT.SHORTS["B"]["turn"] and set(c["fits"]) == set(FMT.SHORTS["A"]["fits"]) | set(FMT.SHORTS["B"]["fits"])      # every family A or B fits
    assert (core.DEFAULTS["SHORT_SHARE_C"][0], core.DEFAULTS["SHORT_MIN_S_C"][0], core.DEFAULTS["SHORT_MAX_S_C"][0]) == ("0", "125", "165")
    assert FMT.scenes_cells("C") == (0, 125.0, 165.0) and FMT.short_len("C") == (125.0, 165.0) and "C" not in FMT.short_shares()      # ships 0, as A and B
    setting("SHORT_SHARE_C", "40"); assert FMT.short_shares().get("C") == 40
    setting("SHORT_MAX_S_C", "200"); assert FMT.short_len("C") == (125.0, FMT.PLATFORM_MAX_S) == (125.0, 178.0)      # never past the platform's three minutes
    assert FMT.short_len("A") == (28.0, 35.0) and FMT.short_len("B") == (50.0, 64.0)                                    # A and B as before
    assert FMT.short_scale("A") == FMT.short_scale("B") == FMT.short_scale("S1") == 1.0 and FMT.short_scale("C") == 42 / 16
    assert FMT.short_tokens("A") == FMT.short_tokens("B") == 1500 and FMT.short_tokens("C") == 3938


# ------------------------------------------------------------------ C5: the money - C's writing priced honestly; the mix yields before any tool (rule h10)
def mix(setting, a=33, b=33, c=34, n=12):
    for k in ("S1", "S2", "S3"): setting("SHORT_SHARE_" + k, "0")
    setting("SHORT_SHARE_A", str(a)); setting("SHORT_SHARE_B", str(b)); setting("SHORT_SHARE_C", str(c)); setting("SHORTS_PER_MONTH", str(n))


def test_c5_a_whole_story_is_priced_from_the_same_cells_its_writing_for_its_scenes(setting):
    L = {f: {l["key"]: l for l in CG.lines("short", fmt=f)} for f in ("A", "B", "C")}
    w = core.S("REPLAN_SHORT_INR", float)
    assert L["A"]["writing"]["inr"] == L["B"]["writing"]["inr"] == w and abs(L["C"]["writing"]["inr"] - w * 42 / 16) < 0.01      # A and B as before
    assert L["C"]["hero_clips"]["n"] == L["A"]["hero_clips"]["n"] and L["C"]["hero_clips"]["unit_inr"] == L["A"]["hero_clips"]["unit_inr"]      # the same paid seconds
    assert L["C"]["pictures"]["n"] > L["A"]["pictures"]["n"] and L["C"]["voice"]["inr"] > L["A"]["voice"]["inr"]                  # a still a scene, the voice by the second
    assert "sound" not in L["C"]                                                                                                   # a whole story never buys a sound
    assert CG.total(CG.lines("short", fmt="C")) > CG.total(CG.lines("short", fmt="B")) > CG.total(CG.lines("short", fmt="A"))


def forget():
    from whatifs import governor as G
    G._YMEMO.clear()                                                   # the plan's short memos (governor.YIELD_MEMO_S, formats.CARRY_MEMO_S) are read again


def shipped(setting, monkeypatch):
    """THIRD PR T2: every cell as it ships (tests/conftest.py pins older prices and switches tools off) and fal's key there (made up): every tool on -
    the month's plan of builder M at its real limit (as tests/test_tools_partb_money.py._shipped)."""
    monkeypatch.setenv("FAL_KEY", "pbc-made-up-not-a-key-0000")
    for k, (v, desc) in core.DEFAULTS.items():
        if str(desc).lower().startswith("auto"): continue
        if str(core.S(k)) != str(v): setting(k, v)
    forget()


def cap(setting, c):
    setting("BUDGET_FLOOR_INR", str(c)); setting("BUDGET_CEILING_INR", str(c)); forget()


def need_without_c(setting):
    """The A/B plan's need (governor.month_need_inr: every tool on, nothing yields, the hero paid), C's share put back after."""
    from whatifs import governor as G
    c = core.S("SHORT_SHARE_C"); setting("SHORT_SHARE_C", "0"); forget(); need = G.month_need_inr(); setting("SHORT_SHARE_C", c); forget()
    return need


def drawn(monkeypatch, setting, free_for, n=12, move=False):
    """`n` Shorts drawn one after another in a month whose plan - builder M's, at the REAL limit with nothing yielding (THIRD PR T2) - has room for
    `free_for` whole stories (the cap cells set so); move=True: the shares are the first-run move's (manage.j3_short_formats, the decided mix), else mix()'s."""
    made = []
    monkeypatch.setattr(SH, "_rows", lambda: list(made))
    monkeypatch.setattr(SH, "_made", lambda r: True); monkeypatch.setattr(SH, "_kept", lambda r: False)
    shipped(setting, monkeypatch)
    if move:
        from whatifs import manage as MG
        MG.j3_short_formats(core.store())
    else: mix(setting)
    setting("SHORTS_PER_MONTH", str(n)); forget()
    need = need_without_c(setting); extra = FMT._carry()["extra_inr"]; assert extra > 0
    cap(setting, need + int(math.ceil(free_for * extra)))
    hist = []
    for i in range(n):
        f = FMT.short_pick(f"SH{i:03d}", hist); hist.insert(0, f)
        made.append({"id": f"SH{i:03d}", "format": f, "ts": core.iso()})
    return hist


def test_c5_rule_h10_the_mix_yields_before_any_tool(setting, monkeypatch):
    h = drawn(monkeypatch, setting, 2)
    assert len(h) == 12 and h.count("C") == 2 and set(h) <= {"A", "B", "C"}, h                              # room for two: two whole stories, then A and B
    w = FMT.whole_carried(); assert (w["carried"], w["wanted"], w["made"]) == (2, 4, 2), w
    assert FMT.whole_note() == f"this month's money carries 2 of 4 whole stories; Rs {w['all_in_inr']:,} a month for AI, services and GitHub's machines would carry all 4"
    assert core.S("WHOLE_CARRIED").startswith(f"2 of 4|{w['all_in_inr']}|")


def test_c5_rule_h10_no_room_no_whole_story_and_twelve_shorts_still(setting, monkeypatch):
    """THIRD PR T2 (the desk's ruling): a whole story never makes a tool yield and never lowers a count - with no room for one, none is drawn (no floor
    is forced) and the slot is made as A or B; the hero line and what yields are those of the plan without C; counted at its share, C would make tools yield."""
    from whatifs import governor as G, clips as CL
    h = drawn(monkeypatch, setting, 0)
    assert len(h) == 12 and "C" not in h and h.count("A") == 6 and h.count("B") == 6, h                       # 12 Shorts, none of them C
    w = FMT.whole_carried(); assert (w["carried"], w["wanted"]) == (0, 4) and 0 <= w["room_inr"] < w["extra_inr"], w
    note = FMT.whole_note(); assert note.startswith("this month's money carries 0 of 4 whole stories; Rs "), note
    a_b = (CG.total(CG.lines("short", fmt="A")) + CG.total(CG.lines("short", fmt="B"))) / 2
    assert abs(G.short_inr() - a_b) < 0.05                                                                    # the month's plan counts the Shorts it will make: A and B
    y = G.yields(); line = G.line_usd_s()
    assert y["off"] == frozenset() and y["fits"] and line >= CL.hero_usd_s() - 1e-9 and G.split()["fit"] == 12, y      # nothing yields, the hero is paid
    setting("SHORT_SHARE_C", "0"); forget(); assert G.yields()["off"] == frozenset() and abs(G.line_usd_s() - line) < 1e-9      # as without C
    assert not y.get("bridge")                                                                                # ... and no moving second gives way
    setting("SHORT_SHARE_C", "34"); monkeypatch.setattr(FMT, "plan_shares", FMT.short_shares); forget()       # were C counted at its share,
    y2 = G.yields()                                                                                           # MOVED BY JOB 30 E3 (T24b, the desk's ruling): the moving seconds would give way for it - the
    assert y2["off"] == frozenset() and y2.get("bridge") and y2["bridge"]["gap_inr"] > 0, y2                  # reserve and shorter clips; what he hears stays ON (the old order: a tool yielded for it)


def test_t2_the_room_is_the_plan_at_the_real_limit_and_no_whole_story_makes_a_tool_yield(setting, monkeypatch):
    """THIRD PR T2: the whole stories carried are exactly the room of builder M's plan at the real limit with nothing yielding over C's extra cost over an
    A Short; at every step nothing yields, the hero is paid and all 12 Shorts are made; the one all-in figure carries them all; below the A/B plan's own
    need C adds no yield."""
    from whatifs import governor as G, clips as CL
    shipped(setting, monkeypatch); mix(setting, 42, 25, 33); forget()
    need = need_without_c(setting); cap(setting, need); w = FMT._carry()
    with G.assume((), None): a, c = (CG.total([l for l in CG.lines("short", fmt=f) if l["key"] != "sound"]) for f in ("A", "C"))      # the month's sound line
    assert w["wanted"] == 4 and w["n"] == 12 and abs(w["extra_inr"] - (c - a)) < 0.1 and w["other_inr"] == round(a, 1), (w, a, c)      # is one figure; over an A Short
    for k in range(6):
        cap(setting, need + int(math.ceil(k * w["extra_inr"])))
        r = FMT._carry(); y = G.yields()
        assert r["carried"] == min(4, k) and y["off"] == frozenset() and y["fits"] and G.line_usd_s() >= CL.hero_usd_s() - 1e-9, (k, r, y)
        assert G.split()["fit"] == 12 and G.max_long_videos() == 4, k
    cap(setting, need); fig = FMT._carry()["all_in_inr"]
    cap(setting, fig - int(core.S("GITHUB_MONTH_MOST_INR", float))); assert FMT._carry()["carried"] == 4                 # the one figure carries all four
    cap(setting, need - 200); y = G.yields()                                                                                # MOVED BY JOB 30 E3 (T24b): the A/B plan itself is short - the reserve and the
    assert y["off"] == frozenset() and y.get("bridge") and y["bridge"]["gap_inr"] > 0 and FMT._carry()["carried"] == 0, y     # moving seconds give way, no tool he hears (the old order: a tool yielded); no whole story is carried
    setting("SHORT_SHARE_C", "0"); forget(); y0 = G.yields()
    assert y0["off"] == frozenset() and abs(y0["bridge"]["gap_inr"] - y["bridge"]["gap_inr"]) < 0.05, (y0, y)               # C added nothing to it: the same gap without C


def test_t2_a_floor_of_one_only_when_it_fits_and_the_push_count_decides(setting, monkeypatch):
    """THIRD PR T2: a small share still wants one whole story a month (never 0 while its share is above 0), drawn only when it fits; the wanted count
    follows the plan's own count of Shorts (the push's, while it runs)."""
    from whatifs import governor as G
    shipped(setting, monkeypatch); mix(setting, 50, 47, 3); forget()
    need = need_without_c(setting); cap(setting, need); w = FMT._carry()
    assert w["wanted"] == 1 and w["carried"] == 0, w                                                                         # round(12 x 3%) = 0: the floor wants one, it does not fit
    cap(setting, need + int(math.ceil(w["extra_inr"]))); assert FMT._carry()["carried"] == 1
    monkeypatch.setattr(G, "push_shorts", lambda n, now=None: 23); forget(); mix(setting, 42, 25, 33); setting("SHORTS_PER_MONTH", "12"); forget()
    assert FMT._carry()["n"] == 23 and FMT._carry()["wanted"] == 8                                                             # round(23 x 33%) of the push's 23


def test_c5_c_at_zero_changes_nothing(setting):
    from whatifs import governor as G
    sh = FMT.short_shares(); assert "C" not in sh and FMT.plan_shares() == sh and FMT.whole_carried()["wanted"] == 0 and FMT.whole_note() == ""
    assert FMT.short_pick("SH1", ["S1", "S2"]) in ("S1", "S2", "S3") and G.short_inr() > 0


# ------------------------------------------------------------------ C2: the story - the writers are told it whole; the checks hold it both ways
def story(sc, fmt="C"):
    return CON.p_short_story({"ep": "SHC", "short": {"script": sc, "format": fmt}})


def test_c2_the_writers_instruction_tells_the_whole_story(setting):
    b = FMT.short_brief("C")
    for want in ("THE WHOLE STORY", "'What if'", "13 words", "no date, holiday", "30 to 42 SCENES", "IF THIS", "5 or 6 STAGES", "SAME", "TIME PASSED",
                 "4 to 7 scenes", "NEEDED", "never 'but wait'", '"wrong"', '"right"', "ONE middle stage", "exactly two words", "FINISHED", "never with '...'",
                 "'full video'", "'part 2'", "labels", '"label"', '"subject"', '"verdict"', "125 to 165 seconds"):
        assert want in b, want
    assert "left unfinished" not in b and "left hanging" not in b and "Every beat names what the viewer SEES" not in b


def test_c2_the_offline_whole_story_passes_every_check_of_its_script():
    sc = script()
    assert 30 <= len(sc["beats"]) <= 42 and SH.valid(sc, "C") == [] and FMT.short_kept_report(sc, "C")["problems"] == []
    assert AB.story_report(sc, "C")["problems"] == [] and SEAT.script_issues(sc, "C") == [] and SEAT.plain_report(sc)["problems"] == []
    st, ev = story(sc); assert st == CON.PASS and "34 scenes" in ev, ev


def test_c2_every_rule_of_the_whole_story_holds_it_when_broken():
    sc = script()
    def broken(fn):
        s = json.loads(json.dumps(sc)); fn(s); return s
    def relabel(s, i, lb): s["beats"][i]["label"] = lb
    cases = (
        (broken(lambda s: s.update(beats=s["beats"][:25] + s["beats"][-4:])), "29 scenes (format C: 30 to 42)"),
        (broken(lambda s: [relabel(s, i, "10 seconds") for i in range(6, 12)]), "only 4 stage(s)"),                           # two stages under one label
        (broken(lambda s: relabel(s, 9, "2 minutes")), "runs backwards"),
        (broken(lambda s: s.update(verdict="the end of everything")), "exactly two words"),
        (broken(lambda s: s["beats"][-1].update(line="And it all began with the small moon in your garden...")), "the last line is not finished"),
        (broken(lambda s: s["beats"][-1].update(line="And it all began with a small moon in a garden.")), "the last line is not finished"),      # not to 'you'
        (broken(lambda s: s["beats"][-2].update(line="The rest of this story is in the full video on the channel.")), "points to another video ('full video')"),
        (broken(lambda s: s["beats"][-2].update(line="Tomorrow we find out what the moon does to the sea.")), "points to another video ('Tomorrow')"),
        (broken(lambda s: s.update(title="Your Garden Moon on Christmas Morning")), "is not ONE plain statement of at most 13 words"),      # THE ONE PR (U7): judged as the form it came out as - a statement with a holiday in it (a pin moved by design)
        (broken(lambda s: s.update(title="Why does your garden suddenly have its own moon?")), "is not ONE plain 'What if ...' question"),
        (broken(lambda s: s["beats"][20].update(picture="a quiet beach at sunset")), "scene(s) 21 do not show the subject"),
    )
    for s, needle in cases:
        st, ev = story(s); assert st == CON.FAIL and needle in ev, (needle, ev)
        assert any(i.startswith("THE STORY: ") and needle in i for i in SEAT.script_issues(s, "C")), needle      # the writers' one fix is told exactly that
    first_turn = broken(lambda s: [s["beats"].insert(2, s["beats"].pop(15)), s["beats"].insert(2, s["beats"].pop(15))])      # wrong / right moved into the first stage
    for b in first_turn["beats"][2:4]: b["label"] = "10 seconds"
    st, ev = story(first_turn); assert st == CON.FAIL and "not inside one middle stage" in ev, ev
    no_tail = broken(lambda s: [b.update(role="stage") for b in s["beats"][-4:-1]])                                               # one verdict scene only
    assert any("on the last 3 to 4 scenes" in x for x in FMT.short_kept_report(no_tail, "C")["problems"])
    assert FMT.short_kept_report(broken(lambda s: s["beats"][15].update(role="stage")), "C")["problems"]                         # the turn is not whole


# ------------------------------------------------------------------ C3: the plan and the sound - one picture a scene, today's clip seconds, A's music repeated
def tl_of(sc, pace=0.40, lead=0.12, gap=0.42):
    """A voice timeline as the voice job makes it (tests/test_job3_short_formats.tl_of) at the guide's own pace, 150 words a minute."""
    from whatifs.voice import parse_script
    units, t = [], lead
    for line in FMT.short_lines(sc):
        for u in parse_script(f"[DIRECTOR] {line}"):
            ws = []
            for w in u.text.split(): ws.append({"w": w, "s": round(t, 3), "e": round(t + pace - 0.03, 3)}); t += pace
            units.append({"text": u.text, "start": ws[0]["s"], "end": ws[-1]["e"], "speaker": "DIRECTOR", "words": ws}); t += gap
    return {"units": units, "duration": round(t - gap + 0.6, 2)}


def live(setting):
    for k in ("CLIP_VALUE_ON", "SPLIT_ON", "FAL_HERO_MODEL", "PRICE_KLING_USD"): setting(k, core.DEFAULTS[k][0])
    setting("SHORT_SIGHTS_ON", "TRUE")


def test_c3_a_whole_story_is_planned_one_picture_a_scene_with_today_s_clip_seconds_and_its_moments(setting):
    live(setting); sc = script(); t = tl_of(sc); u = t["units"]
    with FMT.short_using("C"): pl = SEAT.shape(SH.plan(sc, t, "C"), sc, "C")
    shots = [s for s in pl["shots"] if s["src"] != "loop"]; n = len(sc["beats"])
    assert 125 <= pl["seconds"] <= 165 and len(shots) == n == len(pl["scenes"]) == 34, (pl["seconds"], len(shots))
    assert shots[0]["start"] == 0.0 and shots[0]["type"] == "kling" and all(s["type"] in ("kling", "still") for s in shots)
    paid = sum(float(s["buy"]) for s in shots if s["type"] == "kling"); assert 0 < paid <= core.S("SHORT_CLIP_S_MAX", float), paid      # the same clip seconds as A
    assert sum(s["type"] == "still" for s in shots) >= n - 8 and all(s.get("move") for s in shots if s["type"] == "still")              # every other scene a moving still
    assert pl["verdict"] == "New mountain" and [s["label"] for s in shots][1:6] == ["10 seconds"] * 5
    snd = pl["sounds"]; why = [h["why"] for h in snd["hits"]]; starts = [s["start"] for s in shots]
    assert why.count("stage") == 5 and why.count("verdict") == 1 and why.count("turn") == 1, why                                       # a hit where each stage begins, the turn, the verdict
    v = next(h["at"] for h in snd["hits"] if h["why"] == "verdict"); assert v == starts[30] and snd["rise"] and snd["rise"][1] <= v       # the rise into the verdict's first scene
    assert SEAT.shape_report(sc, "C", u, pl)["problems"] == []
    rows = {r["feature"]: (r["status"], r["evidence"]) for r in CON.run("short", {"ep": "SHC", "short": {"script": sc, "format": "C", "hook": "you_pov", "units": u, "plan": pl, "last": []}}, "SHC", write=False)["rows"]}
    for f in ("short_open", "short_plain", "short_shape", "short_kept", "short_story"): assert rows[f][0] == CON.PASS, (f, rows[f])
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        txt = open(AB.ass(t, os.path.join(d, "c.ass"), pl, 1080, 1920), encoding="utf-8").read()
    def said(style):      # THE ONE PR M1 (13 Dec): a style's words, its Dialogue lines joined in order - with no fonts folder (GitHub's unit tests) the stand-in font is wider and the stamp wraps onto two lines
        import re
        return " ".join(" ".join(re.sub(r"\{[^}]*\}", "", ln.split(",", 9)[9]).replace("\\N", " ").split()) for ln in txt.splitlines() if ln.startswith("Dialogue:") and ln.split(",")[3] == style)
    assert txt.count(",Label,") == 6 and "NEW MOUNTAIN" in said("Stamp") and "WRONG WAY" in said("Badge") and "RIGHT WAY" in said("Badge")      # a stage's label once (5 stages + the verdict's), the stamp, the turn's badges


@pytest.fixture
def fal(monkeypatch, setting):
    """tests/test_tools_v_eleven.fal: FAL_KEY present (a dummy), and every request the stand-in of fal answers: [(model id, arguments)]."""
    from whatifs import eleven as EL
    monkeypatch.setenv("FAL_KEY", "pbc-made-up-not-a-key-0000"); setting("TTS_CACHE_ON", "FALSE"); seen = []; real = EL._fake
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")      # THIRD PR (C x M, as JOINB 5f777cd): the month's money pays every new tool (below its need a tool yields: M's governor.tool_on)
    monkeypatch.setattr(EL, "_fake", lambda mid, args: seen.append((mid, dict(args))) or real(mid, args))
    return seen


def test_c3_a_whole_story_buys_no_sound_and_its_music_is_a_kept_piece_repeated_without_a_gap(tmp_path, fal, setting):
    import numpy as np, soundfile as sf
    from whatifs import eleven as EL
    snd = {"textures": [], "rise": [118.0, 120.0], "hits": [{"at": 20.0, "why": "stage"}, {"at": 120.3, "why": "verdict"}], "skip": [[19.65, 21.4], [118.0, 121.7]]}
    cuts = [round(4.2 * i, 2) for i in range(1, 34)]
    with FMT.short_using("C"):
        assert EL.bed_pieces(140.0, snd, "SHC0") is None and os.path.exists(AB.music_bed(140.0, cuts, "SHC0", str(tmp_path / "c0.wav"), sounds=snd)[0]) and fal == []      # no piece kept: the code-made bed, nothing bought
    with FMT.short_using("A"):
        AB.music_bed(31.0, [4.0, 9.5, 15.0], "SHCA", str(tmp_path / "a.wav"), sounds={"textures": [], "rise": [26.0, 28.0], "hits": [{"at": 28.3, "why": "verdict"}], "skip": [[26.0, 28.3], [28.05, 29.7]]})
    bought = len(fal); assert bought == 3 and EL.sound_inr("C", 150.0) == 0.0                                                         # A's library: music, rise, hit
    with FMT.short_using("C"):
        pieces = EL.bed_pieces(140.0, snd, "SHC1")
        p, kind = AB.music_bed(140.0, cuts, "SHC1", str(tmp_path / "c1.wav"), sounds=snd)
    assert len(fal) == bought and kind == "music" and pieces and len(pieces["music"]) >= 140 * 48000, (len(fal), kind)                 # nothing bought for the whole story
    a = EL._lead(EL.kept_piece("music", "A", 60, "SHC1"), 48000); f = int(1.5 * 48000); L = len(a); sr = 48000
    m = EL.music(pieces, int(140 * sr)); win = int(0.1 * sr)
    lv = lambda x: 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)
    mid = np.median([lv(m[i:i + win]) for i in range(0, len(m) - win, win)]); joins = [k * (L - f) for k in range(1, 4) if k * (L - f) + f < len(m)]
    assert joins, (L, len(m))
    for j in joins:                                                                                                                   # the level across each join: no gap, no click
        around = [lv(m[i:i + win]) for i in range(max(0, j - sr), min(len(m) - win, j + f + sr), win)]
        assert min(around) > mid - 6.0 and max(around) < mid + 6.0, (j, min(around), max(around), mid)
        jump = np.abs(np.diff(m[j - win:j + f + win])).max(); assert jump < 4 * np.percentile(np.abs(np.diff(m)), 99.9), (j, jump)
    y, r = sf.read(p); assert abs(len(y) / r - 140.0) < 0.05


def test_c3_a_whole_story_speaks_in_a_s_voice_and_its_last_line_lands(setting):
    from whatifs import shortvoice as SV, eleven as EL
    setting("ELEVEN_VOICE_A", "Brian"); setting("ELEVEN_VOICE_B", "Chris")
    assert SV.guide("C") == SV.guide("A")
    with FMT.short_using("C"): assert EL.speakers("x", None, "SHC|short")["NARRATOR"] == "Darian"      # LASTING VOICES (22 Dec 2026, BY DESIGN): his pick by ear; George ends on 31 December. MOVED at the join of batch 1 (22 Dec): his item 874 - the voice in SHORT_VOICE_D speaks every Short, whatever its format
    setting("SHORT_VOICE_D", "voice_google|Puck")                                                      # ... and while that cell names Google's voice, the format's own cell speaks: a whole story in A's voice, as before
    with FMT.short_using("C"): assert EL.speakers("x", None, "SHC|short")["NARRATOR"] == "Brian"
    sc = script(); d = SV.plan(FMT.short_lines(sc), "C", [b["role"] for b in sc["beats"]], [b.get("label", "") for b in sc["beats"]], sc["subject"], sc["verdict"])
    assert "hanging" not in d[-1]["feel"] and "landing whole" in d[-1]["feel"] and "warning" in d[14]["feel"] and "relieved" in d[15]["feel"]
    assert FMT.short_tokens("C") > 1500 and "max_tokens=FMT.short_tokens(fmt)" in open(SH.__file__, encoding="utf-8").read()


# ------------------------------------------------------------------ C4: every check and gate knows a whole story; never past three minutes
def _clip(path, sec):
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=36x64:r=5", "-t", str(sec), "-pix_fmt", "yuv420p", path], check=True)
    return path


def test_c4_the_length_of_a_whole_story_is_held_at_the_short_gate_both_ways(setting):
    sc = script(); assert AB.on("C")                                                                 # the four checks of the made file run on C (_ab_file)
    for pace, ok in ((0.40, True), (0.27, False), (0.47, False)):
        t = tl_of(sc, pace=pace)
        with FMT.short_using("C"): pl = SEAT.shape(SH.plan(sc, t, "C"), sc, "C")
        probs = SEAT.shape_report(sc, "C", t["units"], pl)["problems"]
        assert (probs == []) == ok, (pace, t["duration"], probs)                                     # under 125 s or over 165 s: the short gate holds it, as A's
        if not ok: assert any("second" in p or " s " in p for p in probs), probs


def test_c4_a_made_file_over_the_platform_s_three_minutes_is_never_uploaded(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(AB, "scenes_report", lambda path, pl, fmt: seen.append(path) or {"problems": [], "found": 34, "cuts": [1.0]})
    for sec, bad in ((179, True), (150, False)):
        p = _clip(str(tmp_path / f"c{sec}.mp4"), sec)
        monkeypatch.setattr(CON, "_ab_file", lambda ctx, p=p: ({"path": p, "plan": {"scenes": [1]}, "format": "C"}, None))
        st, ev = CON.p_short_scenes({})
        assert (st == CON.FAIL and "over the platform's three minutes" in ev and "never uploaded" in ev) if bad else st == CON.PASS, (sec, st, ev)
    assert seen == [str(tmp_path / "c150.mp4")]


def test_c4_facebook_skips_a_whole_story_with_a_plain_note_never_a_fail(monkeypatch):
    from whatifs import release as RL
    pr = {"w": 1080, "h": 1920, "sec": 150.0, "fps": 30}
    assert RL.fit("youtube", pr, small=False) == [] and RL.fit("instagram", pr, small=False) == []
    assert RL.fit("facebook", pr, small=False) == []      # K65: over 90 s goes to the page as a page video
    pr = dict(pr, sec=2.0)
    why = "2 s is outside the 3 s to 240 min Facebook takes (3 to 90 s as a Reel, longer as a page video)"
    assert RL.fit("facebook", pr, small=False) == [why]
    saved = []; monkeypatch.setattr(RL, "connected", lambda p: ""); monkeypatch.setattr(RL, "_save", lambda *a, **k: saved.append((a, k)))
    monkeypatch.setitem(RL._SEND, "facebook", lambda *a: (_ for _ in ()).throw(AssertionError("sent")))
    assert RL._one("facebook", {"id": "SHC"}, "x.mp4", "d", "c.png", pr, {}, None, None) == RL.SKIPPED and RL.SKIPPED in RL.GOOD
    assert saved[0][1]["state"] == RL.SKIPPED and saved[0][1]["note"] == why


# ------------------------------------------------------------------ C6: the lever - judged on its own readings, a trailing format keeps one slot in ten
def test_c6_a_trailing_format_keeps_one_slot_in_ten_and_is_judged_only_on_its_own_readings(setting):
    import datetime as dt
    from whatifs.org import strategy as STR
    setting("STRATEGY_ON", "TRUE")
    for k in ("S1", "S2", "S3"): setting("SHORT_SHARE_" + k, "0")
    setting("SHORT_SHARE_A", "35"); setting("SHORT_SHARE_B", "35"); setting("SHORT_SHARE_C", "30"); n0 = core.now_utc() - dt.timedelta(days=60)
    oth = [("A" if i % 2 else "B", n0 + dt.timedelta(hours=i), 100.0 + i) for i in range(16)]
    STR.judge_arms("SHORT_ARMS", "SHORT_SHARE_", oth + [("C", n0 + dt.timedelta(hours=20 + i), 10.0) for i in range(3)], 8, 16, 8, "Shorts", floor_in_ten=STR.SHORT_FLOOR_IN_TEN)
    assert not [r for r in core.store().rows("Decisions") if r["key"] == "SHORT_SHARE_C"]                                          # 3 readings of C: C is not judged
    bad = [("C", n0 + dt.timedelta(hours=20 + i), 10.0) for i in range(16)]
    assert STR.judge_arms("SHORT_ARMS", "SHORT_SHARE_", oth + bad, 8, 16, 8, "Shorts", floor_in_ten=STR.SHORT_FLOOR_IN_TEN) >= 2
    js = sorted((json.loads(r["numbers"]) for r in core.store().rows("Decisions") if r["key"] == "SHORT_SHARE_C"), key=lambda x: x["point"])
    assert [(j["point"], j["verdict"], j["target"]) for j in js] == [(8, "below", 15), (16, "below", 10)], js                        # never under one slot in ten
    assert STR.SHORT_FLOOR_IN_TEN == 1
    src = open(STR.__file__, encoding="utf-8").read()
    assert 'S("SHORT_ARM_MIN", int), "Shorts", now, st,\n                   floor_in_ten=SHORT_FLOOR_IN_TEN)' in src                       # the rule's own judgement carries the floor


# ------------------------------------------------------------------ THE DECIDED MIX (the desk, 12 Dec 2026, from the count of 1,168 small-channel Shorts)
def test_mix_the_first_run_move_writes_the_decided_mix_and_c_ships_at_0(setting):
    from whatifs import manage as MG
    assert core.DEFAULTS["SHORT_SHARE_C"][0] == "0" and "C" not in FMT.short_shares()                                     # as shipped in code: C at 0
    assert MG.j3_short_formats(core.store()) == ["SHORT_SHARE_A", "SHORT_SHARE_B", "SHORT_SHARE_C"] and MG.j3_short_formats(core.store()) == []
    assert FMT.short_shares() == MG.J3_MIX == {"A": 42, "B": 25, "C": 33}                                                 # 5 / 3 / 4 of every 12 Shorts
    assert MG.J3_TOLD == "From today your Shorts come in three shapes: 'If this happened to you', 'Your first day' and 'The whole story'. Nothing to do."

def test_t4_the_mix_reaches_his_live_sheet_where_job3_already_ran_once_and_never_over_a_later_change(setting):
    """THIRD PR T4 (C-f): his live Sheet ran the JOB 3 move before format C existed (JOB3_SHORTS_DONE set, A 50 / B 50): a one-time move with its own
    done cell writes A 42 / B 25 / C 33 there; a change of his or of the learner after it is never overwritten; shares moved before it are kept, said so."""
    import inspect
    from whatifs import manage as MG
    st = core.store()
    def left():
        for k, v in (("S1", 0), ("S2", 0), ("S3", 0), ("A", 50), ("B", 50), ("C", 0)): setting("SHORT_SHARE_" + k, str(v))
        setting("JOB3_SHORTS_DONE", "2026-12-08T10:00:00Z was S1=40,S2=40,S3=20")
    left(); assert core.S("SHORT_SHARE_C", int) == 0 and MG.j3_short_formats(st) == []                                   # the old move: never again
    assert MG.mix_c_move(st) == ["SHORT_SHARE_A", "SHORT_SHARE_B", "SHORT_SHARE_C"] and FMT.short_shares() == {"A": 42, "B": 25, "C": 33}
    assert "was A=50,B=50,C=0" in core.S("MIX_C_DONE")
    setting("SHORT_SHARE_C", "20"); setting("SHORT_SHARE_A", "55")                                                         # the learner (or he) moves it later
    assert MG.mix_c_move(st) == [] and FMT.short_shares() == {"A": 55, "B": 25, "C": 20}                                  # never overwritten: once
    setting("MIX_C_DONE", ""); left(); setting("SHORT_SHARE_A", "60"); setting("SHORT_SHARE_B", "40")                     # moved BEFORE the move ran
    assert MG.mix_c_move(st) == [] and FMT.short_shares() == {"A": 60, "B": 40} and core.S("MIX_C_DONE").split(" ", 1)[1].startswith("kept A=60,B=40")
    setting("MIX_C_DONE", ""); setting("JOB3_SHORTS_DONE", ""); assert MG.mix_c_move(st) == []                             # the JOB 3 move has not run: it waits
    assert MG.j3_short_formats(st) and MG.mix_c_move(st) == [] and core.S("MIX_C_DONE").endswith("the mix was already there")      # a new Sheet: JOB 3 wrote it
    for fn in (MG.setup, MG.learn):                                                                                       # both jobs run it, after the JOB 3 move
        body = inspect.getsource(fn); assert body.index("mix_c_move(st)") > body.index("j3_short_formats(st)"), fn


@pytest.mark.parametrize("n, want", [(12, {"A": 5, "B": 3, "C": 4}), (22, {"A": 9, "B": 6, "C": 7})])
def test_mix_the_fair_count_draw_gives_the_decided_mix_in_a_month_the_money_carries_it(setting, monkeypatch, n, want):
    h = drawn(monkeypatch, setting, 99, n=n, move=True)
    assert {k: h.count(k) for k in "ABC"} == want and len(h) == n, h                                                   # of 12: 5 / 3 / 4; of January's 22: 9 / 6 / 7
    assert FMT.whole_carried()["wanted"] == want["C"]


def test_mix_no_title_of_a_or_c_carries_a_part_or_day_number(setting):
    for t in ("What If a Moon Grew in Your Garden? Part 2", "What if the Sun went out (Day 3)", "What if gravity flipped #4", "What If Ep 2: The Moon Left",
              "What if the Moon left - Pt. 3", "What if the sea froze (2/3)", "What if Mars was close, part two"):
        assert AB.SERIES_NO.search(t), t
    for t in ("What if you lived 100 days on Mars?", "What if the Moon left tonight?", "What if 2 suns rose over your town?", "What if a day lasted a year?"):
        assert not AB.SERIES_NO.search(t), t
    for fmt in ("A", "C"):
        sc = script(fmt); assert AB.story_report(sc, fmt)["problems"] == []
        sc["title"] = str(sc["title"]).rstrip("?") + " (Day 3)?"
        assert any("part or day number" in x for x in AB.story_report(sc, fmt)["problems"]), (fmt, AB.story_report(sc, fmt))
        st, ev = story(sc, fmt); assert st == CON.FAIL and "part or day number" in ev, ev                                  # the short gate holds it
    b = script("B"); assert "day 1" in str(b["title"]).lower() and AB.story_report(b, "B")["problems"] == []      # B asks its day: its rule is not rewritten (the desk)



# ------------------------------------------------------------------ C10: the whole-story line on the budget card, read from cell WHOLE_CARRIED
def test_c10_the_budget_card_says_how_many_whole_stories_the_month_carries(setting, tmp_path):
    import html, shutil, subprocess
    from whatifs import dash as DS
    mk = core.now_utc().strftime("%Y-%m"); mix(setting)
    def card(cell): setting("WHOLE_CARRIED", cell); return DS._money()["whole"]
    assert card(f"2 of 4|6905|{mk}|{core.iso()}") == "Whole-story Shorts this month: the money carries 2 of 4. Rs 6,905 a month for AI, services and GitHub's machines would carry all 4."
    assert card(f"0 of 4|6905|{mk}|{core.iso()}") == "Whole-story Shorts this month: the money carries 0 of 4. Rs 6,905 a month for AI, services and GitHub's machines would carry all 4."
    assert card(f"4 of 4|0|{mk}|{core.iso()}") == "Whole-story Shorts this month: the money carries all 4."             # all carried: the figure leaves by itself
    assert card(f"0 of 0|0|{mk}|{core.iso()}") == "" and card("") == ""                                            # none wanted: nothing shown
    assert card(f"2 of 4|450|2000-01|{core.iso()}") == ""                                                          # another month's reading: nothing
    setting("SHORT_SHARE_C", "0"); assert card(f"2 of 4|450|{mk}|{core.iso()}") == ""; setting("SHORT_SHARE_C", "34")      # C at 0: nothing
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if not shutil.which("node"): pytest.skip("node not installed")
    seen = []
    for cell in (f"2 of 4|6905|{mk}|{core.iso()}", f"0 of 0|0|{mk}|{core.iso()}"):                                  # the page: under the month's money
        setting("WHOLE_CARRIED", cell); p = tmp_path / "s.json"; p.write_text(json.dumps(DS.build_snapshot()), encoding="utf-8")
        run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], cwd=root, capture_output=True,
                             text=True, encoding="utf-8", timeout=60)
        lines = run.stdout.strip().splitlines(); assert lines and lines[0] == "ALL TABS RENDERED", run.stdout[-600:] + run.stderr[-600:]
        seen.append(json.loads(lines[-1])["money"])
    assert "Whole-story Shorts this month: the money carries 2 of 4. Rs 6,905 a month for AI, services and GitHub's machines would carry all 4." in html.unescape(seen[0]), seen[0][:800]
    assert "Whole-story" not in seen[1] and "WHOLE_CARRIED" not in seen[0]


def test_t2_the_line_is_worked_out_by_the_plan_at_every_tick_and_its_figure_leaves_when_all_are_carried(setting, monkeypatch):
    """THIRD PR T2 (the desk's ruling 1): the dashboard's whole-story line says how many of how many the month's money carries and, while fewer, the ONE
    all-in figure a month that carries them all - worked out by the plan at the real limit at every tick (governor.split_tell), never typed; when all are
    carried the figure leaves by itself; no card, no button, no message."""
    from whatifs import governor as G, dash as DS, notify as NT
    shipped(setting, monkeypatch); mix(setting, 42, 25, 33); forget()
    need = need_without_c(setting); cap(setting, need)
    G.split_tell(); w = FMT._carry(); line = DS._money()["whole"]
    assert line == f"Whole-story Shorts this month: the money carries 0 of 4. Rs {w['all_in_inr']:,} a month for AI, services and GitHub's machines would carry all 4.", line
    cap(setting, w["all_in_inr"] - 125); G.split_tell()
    assert DS._money()["whole"] == "Whole-story Shorts this month: the money carries all 4.", DS._money()["whole"]
    assert not [r for r in NT.open_rows() if "whole" in str(r.get("text") or "").lower()]                     # no card, no message: one line on the page


def test_t2_the_sound_line_is_spread_over_the_shorts_the_plan_makes_never_over_whole_stories_it_does_not_carry(setting, monkeypatch):
    """THIRD PR T2 (C x M, found measuring T2): a C slot the money does not carry is made as A or B, so the month's sound line is spread over the Shorts
    the PLAN counts (formats.plan_shares), never over a share of whole stories that are not made (with C at 33 and none carried, every A and B Short
    carried the line as if only 8 of 12 bought sound: the plan counted it 1.5 times and a whole story looked dearer than it is)."""
    from whatifs import governor as G
    shipped(setting, monkeypatch); mix(setting, 42, 25, 0); cap(setting, 6375)
    with G.assume((), None): a0 = {l["key"]: l["inr"] for l in CG.lines("short", fmt="A")}
    assert a0.get("sound", 0) > 0, a0                                                                          # the library still lacks: A carries a share of the line
    setting("SHORT_SHARE_C", "33"); forget(); assert FMT._carry()["carried"] == 0
    with G.assume((), None): a1 = {l["key"]: l["inr"] for l in CG.lines("short", fmt="A")}
    assert abs(a1["sound"] - a0["sound"]) < 0.01, (a0["sound"], a1["sound"])


def test_join_the_voice_need_counts_a_whole_story_only_as_the_plan_carries_it(setting, monkeypatch):
    """THIRD PR (a join red, C x TV V3: tests/test_tools_v_eleven.py test_v3_the_library_is_read...): what the voice keeps of the month's ElevenLabs money
    before any sound is bought (eleven.voice_need_usd) counts every Short at the longest of the formats before C - format C's 165 s only for the whole
    stories the month's plan carries. C at 0 (as it ships) = the figure before C; at 165 s for every Short, no sound piece of a new mood was bought."""
    from whatifs import eleven as EL, governor as G
    shipped(setting, monkeypatch); mix(setting, 42, 25, 0); setting("SHORTS_PER_MONTH", "12"); forget()
    k = EL.usd_1k(EL.model_id()) / 1000.0; top = max(FMT.short_len(f)[1] for f in FMT.SHORTS if f not in ("C", "D")); c_s = FMT.short_len("C")[1]
    sh = 12 - SH.made_this_month(); lg = max(0, G.max_long_videos() - G.long_videos_this_month()); base = lg * EL.chars(core.S("RUNTIME_MAX_SEC", float)) * k
    assert top == FMT.short_len("B")[1] == 64 and c_s == 165 and sh > 0
    before = sh * EL.chars(top) * k + base
    assert abs(EL.voice_need_usd() - before) < 1e-9, (EL.voice_need_usd(), before)                             # C at 0: as before format C
    setting("SHORT_SHARE_C", "33"); cap(setting, 6375); assert FMT._carry()["carried"] == 0
    assert abs(EL.voice_need_usd() - before) < 1e-9                                                              # none carried: as before format C
    cap(setting, 20000); w = FMT._carry(); assert w["carried"] == w["wanted"] > 0, w
    ps = FMT.plan_shares(); c = ps["C"] / sum(ps.values()); assert abs(c - w["carried"] / w["n"]) < 1e-9 and c > 0.3      # 4 of 12
    want = sh * ((1 - c) * EL.chars(top) + c * EL.chars(c_s)) * k + base
    assert abs(EL.voice_need_usd() - want) < 1e-9 and before < want < sh * EL.chars(c_s) * k + base      # its whole stories at 165 s, never every Short
