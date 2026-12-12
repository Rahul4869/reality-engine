"""JOIN5 (PR 15's online check, 11 Dec 2026): with the REAL caption font (Anton, fetched by the workflows) the scenes Shorts' words were drawn at
3.3% (the top line, the label over B's bar) and 3.9% (the captions) of the frame height - the floor is SHORT_TYPE_MIN_PCT, 4 - because the sizes
were tuned on machines that never had the font file. MENDED: shortab.measure draws the font libass will use once per run and every style is sized
from what it measured (SHORT_TYPE_AIM_PCT); a line too wide wraps or regroups, never under the floor. These tests replace the measurement by
the cautious 0.47 and by 0.62, and then draw real INSTALLED fonts of clearly different shape through the made file's own check."""
import re, subprocess
import pytest
from whatifs import shortab as AB, core, contract as CON


def _unit(text, t0, step=0.35):
    ws = text.split(); return {"text": text, "start": t0, "end": t0 + step * len(ws), "words": [{"w": w, "s": t0 + step * i, "e": t0 + step * (i + 1)} for i, w in enumerate(ws)]}


A_PLAN = {"captions": {"words": 2}, "promise": {"text": "If this appeared on your kitchen table tonight"}, "top_s": 3.0, "verdict": "SEALED FOREVER", "seconds": 12, "loop_at": 12,
          "scenes": [{"start": 0, "end": 4, "label": ""}, {"start": 4, "end": 8, "label": "0.3 SECONDS"}, {"start": 8, "end": 12, "label": "NINE YEARS LATER"}]}
B_PLAN = {"captions": {"words": 2}, "promise": {"text": "DAY 1"}, "top_s": 3.0, "bar": "OXYGEN", "seconds": 12, "loop_at": 12,
          "scenes": [{"start": 0, "end": 4, "label": ""}, {"start": 4, "end": 8, "label": "07:00", "role": "wrong"}, {"start": 8, "end": 12, "label": "08:30", "role": "right"}]}
A_WORDS = [_unit("A tiny rain stopped. It landed on your table and slides toward the kitchen. Everything everywhere disappears tonight.", 0.2)]
B_WORDS = [_unit("Your stars are gone. The whole street is quiet, everyone looking up. The radio says nobody knows where.", 0.2)]


def _events(text, style):
    """[(start, y, size or None, pop scale, words)] of the Dialogue lines of `style`."""
    out = []
    for ln in text.splitlines():
        if not ln.startswith("Dialogue:") or f",{style}," not in ln: continue
        body = ln.split(",,", 1)[1].split(",,", 1)[1]; p = re.search(r"\\pos\((\d+),(\d+)\)", body); f = re.search(r"\\fs(\d+)", body); k = re.search(r"\\fscx(\d+)", body)
        out.append((ln.split(",")[1], int(p.group(2)) if p else None, int(f.group(1)) if f else None, int(k.group(1)) / 100.0 if k else 1.0, re.sub(r"\{[^}]*\}", "", body)))
    return out


@pytest.mark.parametrize("ratio,adv", [(0.47, 0.36), (0.62, 0.62)])
@pytest.mark.parametrize("W,H", [(1080, 1920), (360, 640)])
def test_every_style_of_words_is_set_so_its_capitals_reach_the_aim_by_the_measured_ratio(tmp_path, monkeypatch, ratio, adv, W, H):
    """With the measurement replaced (the cautious 0.47 a narrow letter, 0.62 a wide one): every style's size x the ratio >= SHORT_TYPE_AIM_PCT and
    never under the designed size; every line drawn is at least least_size (its capitals over the floor), inside its line at its largest moment."""
    m = {"font": AB.FONT, "ratio": ratio, "top": 0.25, "adv": adv, "k": None, "measured": True}
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    aim, mn = core.S("SHORT_TYPE_AIM_PCT", float), core.S("SHORT_TYPE_MIN_PCT", float)
    for plan, words in ((A_PLAN, A_WORDS), (B_PLAN, B_WORDS)):
        pl = dict(plan); text = open(AB.ass({"units": words}, str(tmp_path / "t.ass"), pl, W, H), encoding="utf-8").read()
        sz = pl["type"]["sizes"]; lo = AB.least_size(H, m)
        for st, fs in (("Cap", AB.CAP_FS), ("Top", AB.TOP_FS), ("Label", AB.LABEL_FS), ("Stamp", AB.STAMP_FS), ("Bar", AB.BAR_FS), ("Badge", AB.BADGE_FS)):      # TOOLS PART B W11: the badge too
            style = int([ln for ln in text.splitlines() if ln.startswith(f"Style: {st},")][0].split(",")[2])
            if st == "Badge":                                                                         # JOINB J9 (the desk's figure): the badge's box stays inside BADGE_SPAN of the width,
                span = W * (AB.BADGE_SPAN[1] - AB.BADGE_SPAN[0])                                       # clear of the player's buttons - at the aim when the span holds it, else set smaller
                wide = max(AB._width(t, style, W, H, m) for t in ("WRONG WAY", "RIGHT WAY"))           # to the span, never under the readable floor (the floor wins: type_report's row)
                tp = pl["type"]; floor_won = style == lo and (tp.get("badge_wide") is True or "badge_band" not in tp)      # the floor won: the plan says so where a badge is drawn
                assert style == sz[st] >= lo and (100.0 * ratio * style / H >= aim - 1e-9 or wide <= span or floor_won), (st, style, ratio, wide, span, tp.get("badge_wide"))
                continue
            assert style == sz[st] >= int(H * fs) and 100.0 * ratio * style / H >= aim - 1e-9, (st, style, ratio)
            for t, y, s, k, w in _events(text, st):
                s = s or style
                assert 100.0 * ratio * s / H >= mn and (s >= lo or st == "Bar"), (st, w, s, lo)                    # never under the floor (B's one-line bar label: down to it, not to least_size)
                assert AB._width(w, s * k, W, H, m) <= AB.avail_of(W) + 1e-6 and (y is None or y >= 0), (st, w, s, k)        # never off the frame
        assert float(core.S("SHORT_TYPE_AIM_PCT", float)) > mn


def test_a_caption_group_too_long_for_its_line_is_regrouped_and_never_set_under_the_floor(tmp_path, monkeypatch):
    """A pair too wide for the line even at least_size goes a word at a time, each word from its own time; a pair that fits stays a pair."""
    m = {"font": AB.FONT, "ratio": 0.47, "top": 0.25, "adv": 0.45, "k": None, "measured": True}
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    W, H = 1080, 1920; u = [_unit("Everything everywhere disappears tonight. It is gone.", 0.0)]
    fits = AB._fits(W, H, m); assert fits("EVERYTHING EVERYWHERE") > 1.0 >= max(fits("EVERYTHING"), fits("IT IS"))
    gs = AB.caption_groups(u, 2, fits); words = [g for _, _, g in gs]
    assert "EVERYTHING" in words and "EVERYWHERE" in words and "IT IS GONE." in words, words
    assert [a for a, _, g in gs if g == "EVERYWHERE"] == [0.35], gs                                                        # the word's own time
    pl = {"captions": {"words": 2}}; text = open(AB.ass({"units": u}, str(tmp_path / "c.ass"), pl, W, H), encoding="utf-8").read()
    for _t, _y, s, k, w in _events(text, "Cap"):
        assert (s or pl["type"]["sizes"]["Cap"]) >= AB.least_size(H, m) and AB._width(w, s or pl["type"]["sizes"]["Cap"], W, H, m) <= AB.avail_of(W), (w, s)
    assert [g for _, _, g in AB.caption_groups(u, 2)] == ["EVERYTHING EVERYWHERE", "DISAPPEARS TONIGHT.", "IT IS GONE."]       # without the rule: as J3 grouped them


@pytest.mark.parametrize("ratio,adv", [(0.47, 0.36), (0.62, 0.62), (0.36, 0.36)])
def test_a_top_line_too_long_wraps_two_lines_at_a_time_above_the_band_that_never_carries_words(tmp_path, monkeypatch, ratio, adv):
    """The desk's condition: at most TOP_LINES lines at a time; a longer promise in pages inside the first seconds (every word shown, none cut);
    every line at least least_size and inside the frame; the last line's edge above the band (shorts2.LOOP_BAND, motion.BAND) - and B's label over
    its bar, the bar and the badge under the words above them, none of them in that band."""
    from whatifs import shorts2 as SH
    m = {"font": AB.FONT, "ratio": ratio, "top": 0.25, "adv": adv, "k": None, "measured": True}
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    W, H = 1080, 1920; band = SH.LOOP_BAND[0] * H
    pl = dict(A_PLAN, promise={"text": "If this appeared on your kitchen table tonight"}); text = open(AB.ass({"units": []}, str(tmp_path / "t.ass"), pl, W, H), encoding="utf-8").read()
    top = _events(text, "Top"); s = top[0][2] or pl["type"]["sizes"]["Top"]
    pages = {}
    for t, y, _s, _k, w in top: pages.setdefault(t, []).append((y, w))
    assert " ".join(w for t in sorted(pages) for _y, w in sorted(pages[t])) == "IF THIS APPEARED ON YOUR KITCHEN TABLE TONIGHT", pages       # every word, in order
    assert all(len(p) <= AB.TOP_LINES for p in pages.values()) and s >= AB.least_size(H, m), (pages, s)
    edge = max(3, s // 9)
    for p in pages.values():
        y = max(y for y, _w in p); assert y + (m["top"] + ratio) * s + edge < band, (y, s, band)                     # above the band
        assert all(AB._width(w, s, W, H, m) <= W - 2 * int(W * 0.04) for _y, w in p)
    pl = dict(B_PLAN); text = open(AB.ass({"units": []}, str(tmp_path / "b.ass"), pl, W, H), encoding="utf-8").read()
    lab, bar = _events(text, "Label"), _events(text, "Bar")
    ls, bs = lab[0][2] or pl["type"]["sizes"]["Label"], bar[0][2] or pl["type"]["sizes"]["Bar"]
    lab_end = max(y for _t, y, *_ in lab) + (m["top"] + ratio) * ls + max(3, ls // 9)
    bar_top = min(y for _t, y, *_ in bar) + m["top"] * bs - max(3, bs // 9)
    box = int(re.search(r"\\pos\(\d+,(\d+)\)", [ln for ln in text.splitlines() if ",Box," in ln][0]).group(1))
    badge = int([ln for ln in text.splitlines() if ln.startswith("Style: Badge,")][0].split(",")[-2])
    bar_end = max(y for _t, y, *_ in bar) + (m["top"] + ratio) * bs + max(3, bs // 9)
    assert lab_end <= bar_top + 1 and bar_end < box, (lab_end, bar_top, bar_end, box)
    # TOOLS PART B W11 (the desk's ruling (b)): the badge at the aim under the captions - its box never in the band, never touching the captions'
    # last line (at least its own edge between them), never past BADGE_LOW unless the floor (least_size) needs the room
    st_ = lambda n: [ln for ln in text.splitlines() if ln.startswith(f"Style: {n},")][0].split(",")
    cap_s, cap_mv = int(st_("Cap")[2]), int(st_("Cap")[-2]); bs, bo = int(st_("Badge")[2]), int(st_("Badge")[16])
    cap_end = H - cap_mv + max(3, cap_s // 9) + 3                                                     # the captions' line, its edge and shadow
    assert badge - bo >= cap_end + bo and badge - bo >= SH.LOOP_BAND[1] * H, (badge, bo, cap_end)
    assert bs == pl["type"]["sizes"]["Badge"] >= AB.least_size(H, m) and (badge + bs + bo <= AB.BADGE_LOW * H or bs == AB.least_size(H, m)), (badge, bs, bo)
    assert pl["type"]["badge_band"] == [round((badge - bo) / H, 4), round((badge + bs + bo) / H, 4)]


def _make(tmp_path, plan, words, W, H, name):
    pl = dict(plan); a = AB.ass({"units": words}, str(tmp_path / f"{name}.ass"), pl, W, H); out = str(tmp_path / f"{name}.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={W}x{H}:d=12:r=10", "-vf", f"ass={AB._q(a)}:fontsdir={AB._q(AB.fonts_dir())}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p", out], check=True, timeout=300)
    return out, pl


def test_with_the_real_measurement_here_a_made_shorts_words_pass_the_check_and_the_record_says_what_was_measured(tmp_path, monkeypatch, setting):
    """The real measurement on this machine (whatever font libass finds for FONT here): A and B made, both pass short_type on the made file, and
    the check's evidence - the Short's record - names the font, the measured ratio and the letter width."""
    monkeypatch.setattr(AB, "_TYPE", {}); setting("CLIP_VALUE_ON", "TRUE"); setting("MOTION_LADDER_ON", "TRUE")      # the file gate runs with the motion ladder on (its shipped state)
    for plan, words, name in ((A_PLAN, A_WORDS, "A"), (B_PLAN, B_WORDS, "B")):
        path, pl = _make(tmp_path, plan, words, 360, 640, name)
        r = AB.type_report(path, pl, words[0:1]); assert r["problems"] == [] and r["type"]["measured"] is True, r
        st, ev = CON.p_short_type({"short_file": {"path": path, "units": words, "format": name, "plan": pl}})
        assert st == CON.PASS and f"the font named {AB.FONT}, as libass drew it here: capitals {pl['type']['ratio']} of the font size, a letter {pl['type']['adv']} wide" in ev, (st, ev)


def test_a_measurement_that_cannot_be_made_takes_the_cautious_ratio_and_says_so_on_the_record(tmp_path, monkeypatch, setting):
    monkeypatch.setattr(AB, "_TYPE", {})
    def boom(*a, **k): raise OSError("ffmpeg is not here")
    import types
    monkeypatch.setattr(AB, "subprocess", types.SimpleNamespace(run=boom))         # shortab's own name only (never the process's subprocess)
    m = AB.measure(1920); assert m["ratio"] == AB.RATIO_SAFE == 0.47 and m["measured"] is False and "ffmpeg is not here" in m["why"], m
    sz = AB.sizes(1920, m); assert all(100.0 * 0.47 * v / 1920 >= core.S("SHORT_TYPE_AIM_PCT", float) for v in sz.values()), sz
    monkeypatch.undo()
    monkeypatch.setattr(AB, "_TYPE", {(AB.FONT, AB.fonts_dir(), 640): dict(m)}); setting("CLIP_VALUE_ON", "TRUE"); setting("MOTION_LADDER_ON", "TRUE")
    path, pl = _make(tmp_path, A_PLAN, A_WORDS, 360, 640, "A")
    st, ev = CON.p_short_type({"short_file": {"path": path, "units": A_WORDS, "format": "A", "plan": pl}})
    assert "NOT MEASURED" in ev and "the cautious ratio" in ev, (st, ev)


def _drawn(tmp_path, font, text, s, Wc=1400, H=640):
    """The width in pixels libass really draws `text` at ASS size `s` with `font` in the Cap style (bold, its edge), on grey: the edge's dark columns."""
    import numpy as np
    a = str(tmp_path / "probe.ass")
    with open(a, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nPlayResX: %d\nPlayResY: %d\n\n[V4+ Styles]\n" % (Wc, H) + AB._STYLE_FMT
                 + "Style: P,%s,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,%d,3,8,40,40,100,1\n" % (font, s, max(3, s // 9))
                 + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\nDialogue: 0,0:00:00.00,0:00:01.00,P,,0,0,0,,%s\n" % text)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x808080:s={Wc}x{H}:d=0.1", "-vf", f"ass={AB._q(a)}:fontsdir={AB._q(AB.fonts_dir())}",
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=120).stdout
    cols = np.where((np.frombuffer(raw[:Wc * H * 3], np.uint8).reshape(H, Wc, 3).max(2) <= 60).any(0))[0]
    return int(cols[-1]) - int(cols[0]) + 1


@pytest.mark.parametrize("font", ("Arial", "Candara", "Myanmar Text"))
def test_a_lines_width_comes_from_the_letters_libass_measured_and_is_never_under_what_it_draws(tmp_path, monkeypatch, font):
    """JOIN5: measure also reads each letter's width as libass draws the font (shortab._table); _width adds them up. Against the real drawing of
    lines of narrow, wide and mixed letters: never narrower (a line said to fit never runs off the frame) and at most 8% wider (a pair of words
    that fits is not split for nothing). The single width of a probe word erred 7-65% wide here."""
    monkeypatch.setattr(AB, "FONT", font); monkeypatch.setattr(AB, "_TYPE", {})
    m = AB.measure(640); assert m["measured"] and len(m.get("w") or {}) > 40 and m["w"][" "] > 0, m
    for text in ("ILL LIT", "WHOLE TOWN", "IF THIS APPEARED", "PANIC 100%", "08:30", "WWWW MMMM", "A TINY STOPPED"):
        real = _drawn(tmp_path, font, text, 51); est = AB._width(text, 51, 1400, 640, m)
        assert real <= est <= real * 1.08, (font, text, real, est)


FONTS =("Arial", "Candara", "Myanmar Text")          # installed on the Windows laptops: three clearly different shapes (capitals about 0.64, 0.51, 0.36 of the size)


@pytest.mark.parametrize("font", FONTS)
def test_end_to_end_with_real_fonts_of_different_shape_the_made_file_passes_short_type(tmp_path, monkeypatch, font):
    """END TO END: FONT names the font libass draws with (a test-only switch); measured, sized and drawn, the made A and B pass short_type with
    each. Where the font is not installed libass draws a stand-in - still measured, still judged on the made file."""
    monkeypatch.setattr(AB, "FONT", font); monkeypatch.setattr(AB, "_TYPE", {})
    for plan, words, name in ((A_PLAN, A_WORDS, "A"), (B_PLAN, B_WORDS, "B")):
        path, pl = _make(tmp_path, plan, words, 360, 640, name)
        r = AB.type_report(path, pl, words)
        assert r["problems"] == [] and min(r["top_pct"], r["cap_pct"], r.get("bar_pct", 99), r.get("badge_pct", 99)) >= core.S("SHORT_TYPE_MIN_PCT", float), (font, name, r, pl["type"])
        assert ("badge_pct" in r) == (name == "B"), (font, name, r)                                   # TOOLS PART B W11: B's badge measured as its own block on the made file
