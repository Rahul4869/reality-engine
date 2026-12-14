"""THIRD PR T10 (C'S STAMPS; the desk saw short_C_1/tiles.png: WRONG WAY / RIGHT WAY a small box, the verdict's stamp small): C's wrong way and
right way take J9's badge - under the caption word, AS TALL AS THE CAPTION, its box inside 0.044-0.82 of the width and ending by 0.80 of the
height (the readable floor wins where the span cannot hold it) - and the verdict's stamp meets the Shorts' capitals floor, measured on the made
file by short_type in its own colour (the house accent), as the captions, B's bar and the badge are."""
import re, subprocess
import pytest
from whatifs import shortab as AB, core, contract as CON

W, H = 1080, 1920


def _unit(text, t0, step=0.35):
    ws = text.split(); return {"text": text, "start": t0, "end": t0 + step * len(ws), "words": [{"w": w, "s": t0 + step * i, "e": t0 + step * (i + 1)} for i, w in enumerate(ws)]}


C_PLAN = {"captions": {"words": 2}, "promise": {"text": "If this grew in your garden"}, "top_s": 3.0, "verdict": "New mountain", "seconds": 12, "loop_at": 12,
          "scenes": [{"start": 0, "end": 3, "label": ""}, {"start": 3, "end": 5, "label": "10 SECONDS"}, {"start": 5, "end": 7, "label": "3 HOURS", "role": "wrong"},
                     {"start": 7, "end": 9, "label": "3 HOURS", "role": "right"}, {"start": 9, "end": 12, "label": "40 YEARS"}]}
C_WORDS = [_unit("A moon is growing in your garden. The stairs are sinking. Families move. The small grew into a new mountain.", 0.2)]


def _style(text, name):
    return [ln for ln in text.splitlines() if ln.startswith(f"Style: {name},")][0].split(",")


@pytest.mark.parametrize("ratio,adv", [(0.62, 0.45), (0.47, 0.36), (0.62, 0.80)])
def test_cs_badge_is_as_tall_as_the_caption_inside_the_players_span_and_the_stamp_over_the_floor(tmp_path, monkeypatch, ratio, adv):
    """With the measurement replaced (a narrow and a wide letter, and a font so wide the span cannot hold the caption's size): the badge's size is
    the caption's wherever the span holds it, else set to the span and never under least_size (the floor wins, said on the plan); its box under the
    captions' last line, inside BADGE_SPAN of the width, ending by BADGE_LOW of the height; the stamp at least least_size and its capitals over
    SHORT_TYPE_MIN_PCT, its band (where type_report reads it) round its lines."""
    m = {"font": AB.FONT, "ratio": ratio, "top": 0.25, "adv": adv, "k": None, "measured": True}
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    pl = dict(C_PLAN); text = open(AB.ass({"units": C_WORDS}, str(tmp_path / "c.ass"), pl, W, H), encoding="utf-8").read()
    lo, mn = AB.least_size(H, m), core.S("SHORT_TYPE_MIN_PCT", float)
    cap, bdg = _style(text, "Cap"), _style(text, "Badge")
    cs, bs, bo, ml, mr, top = int(cap[2]), int(bdg[2]), int(bdg[16]), int(bdg[19]), int(bdg[20]), int(bdg[21])
    room = (W - mr) - ml; wide = max(AB._width(t, cs, W, H, m) for t in ("WRONG WAY", "RIGHT WAY"))
    if wide <= room: assert bs == cs, (bs, cs)                                                                 # as tall as the caption
    else: assert lo <= bs < cs and (bs > lo or max(AB._width(t, bs, W, H, m) for t in ("WRONG WAY", "RIGHT WAY")) <= room or pl["type"].get("badge_wide")), (bs, cs, lo)
    assert ml - bo >= int(round(W * AB.BADGE_SPAN[0])) and W - mr + bo <= int(round(W * AB.BADGE_SPAN[1])) + 1, (ml, mr, bo)      # the box inside the span
    cap_end = H - int(cap[-2]) + max(3, cs // 9) + 3
    assert top - bo >= cap_end + bo and top + bs + bo <= AB.BADGE_LOW * H, (top, bs, bo, cap_end)              # under the caption word, ending by 0.80 H
    assert re.search(r",Badge,,0,0,0,,\{[^}]*\}WRONG WAY", text) and re.search(r",Badge,,0,0,0,,\{[^}]*\}RIGHT WAY", text)
    st = [ln for ln in text.splitlines() if ",Stamp," in ln and ln.startswith("Dialogue:")]
    ss = [int(f.group(1)) if f else int(_style(text, "Stamp")[2]) for f in (re.search(r"\\fs(\d+)", ln) for ln in st)]
    assert st and min(ss) >= lo and 100.0 * ratio * min(ss) / H >= mn - 1e-9, (ss, lo)                         # the stamp's capitals over the floor
    y0, y1 = pl["type"]["stamp_band"]; ys = [int(re.search(r"\\pos\(\d+,(\d+)\)", ln).group(1)) for ln in st]
    assert y0 * H <= min(ys) + 0.25 * min(ss) and max(ys) + (0.25 + ratio) * min(ss) <= y1 * H + 1 and pl["type"]["stamp_at"] == [9.3, 12.0], (y0, y1, ys, pl["type"]["stamp_at"])


def _make(tmp_path, plan, words, name, small_stamp=False):
    pl = dict(plan); a = AB.ass({"units": words}, str(tmp_path / f"{name}.ass"), pl, 360, 640); out = str(tmp_path / f"{name}.mp4")
    if small_stamp:                                                                                            # the stamp drawn at 10 px: under the floor on any font
        t = open(a, encoding="utf-8").read(); t = re.sub(r"(,Stamp,,0,0,0,,\{\\an8\\pos\(\d+,\d+\)\})(\{\\fs\d+\})?", r"\1{\\fs10}", t)
        with open(a, "w", encoding="utf-8", newline="\n") as fh: fh.write(t)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x4a5a6a:s=360x640:d=12:r=10", "-vf", f"ass={AB._q(a)}:fontsdir={AB._q(AB.fonts_dir())}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p", out], check=True, timeout=300)
    return out, pl


def test_short_type_measures_the_verdicts_stamp_in_its_own_colour_and_holds_one_under_the_floor(tmp_path, monkeypatch, setting):
    """The real measurement on this machine (whatever font libass finds for FONT here): a C Short's file passes short_type with its stamp and its
    badge measured over the floor, the evidence naming the stamp; the same file with its stamp drawn at 10 px fails, the stamp named."""
    monkeypatch.setattr(AB, "_TYPE", {}); mn = core.S("SHORT_TYPE_MIN_PCT", float)
    path, pl = _make(tmp_path, C_PLAN, C_WORDS, "c")
    r = AB.type_report(path, pl, C_WORDS[0:1])
    assert r["problems"] == [] and r["stamp_pct"] >= mn and r["badge_pct"] >= mn, r
    st, ev = CON.p_short_type({"short_file": {"path": path, "units": C_WORDS, "format": "C", "plan": pl}})
    assert st == CON.PASS and f", the verdict's stamp {r['stamp_pct']:g}%" in ev, (st, ev)
    path2, pl2 = _make(tmp_path, C_PLAN, C_WORDS, "small", small_stamp=True)
    r2 = AB.type_report(path2, pl2, C_WORDS[0:1])
    assert r2["stamp_pct"] < mn and any("the verdict's stamp is" in p for p in r2["problems"]), r2
    st2, ev2 = CON.p_short_type({"short_file": {"path": path2, "units": C_WORDS, "format": "C", "plan": pl2}})
    assert st2 == CON.FAIL and "the verdict's stamp is" in ev2, (st2, ev2)
