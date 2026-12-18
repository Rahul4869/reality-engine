"""STAGE 1, task D9 (DUET/STAGE1/PLAN.md): form D's captions - one to three words a group, bold with a dark outline, centred between 60% and 75% of
the frame's height. Proven both ways: form A's captions stay where they stood."""
import re
from whatifs import core, formats as FMT, shortab as AB

W, H = 1080, 1920


def _script(n=14):
    beats = [{"line": f"You watch scene number {i + 1} change the whole quiet street tonight.", "picture": f"the street lamp, view {i + 1}"} for i in range(n)]
    return {"title": "Your street lamp never switches off", "subject": "street lamp", "promise": "IF YOUR LAMP STAYED ON", "beats": beats}


def _timeline(sc, pace=0.33, lead=0.12, gap=0.42):
    """A voice timeline as the voice job makes it: one unit a sentence, a time for every word (as tests/test_job3_short_formats.py tl_of)."""
    from whatifs.voice import parse_script
    units, t = [], lead
    for line in FMT.short_lines(sc):
        for u in parse_script(f"[DIRECTOR] {line}"):
            ws = []
            for w in u.text.split(): ws.append({"w": w, "s": round(t, 3), "e": round(t + pace - 0.03, 3)}); t += pace
            units.append({"text": u.text, "start": ws[0]["s"], "end": ws[-1]["e"], "speaker": "DIRECTOR", "words": ws}); t += gap
    return {"units": units, "duration": round(t - gap + 0.6, 2)}


def _cap(fmt, tmp_path):
    sc = _script(14 if fmt == "D" else 8); tl = _timeline(sc); pl = AB.plan(sc, tl, fmt)
    text = open(AB.ass(tl, str(tmp_path / f"{fmt}.ass"), pl, W, H), encoding="utf-8").read()
    st = next(l for l in text.splitlines() if l.startswith("Style: Cap,")).split(",")
    size, bold, outline_colour, align, margin_v = int(st[2]), st[7], st[5], st[18], int(st[21])
    m = AB.measure(H); caps = size * float(m["ratio"])                    # the height of the capitals of the style's size
    under = max(0.0, 1.0 - float(m["top"]) - float(m["ratio"])) * size    # the font's depth under them
    centre = (H - margin_v - under - caps / 2.0) / H
    return pl, text, centre, bold, outline_colour, align


def test_d_captions_sit_between_60_and_75_percent(tmp_path):
    pl, text, centre, bold, outline, align = _cap("D", tmp_path)
    assert 0.60 <= centre <= 0.75, centre
    assert bold == "1" and outline == "&H00000000" and align == "2"                      # bold, a dark outline, centred on the line
    _pl, _t, a_centre, *_ = _cap("A", tmp_path)
    assert pl["captions"]["margin"] == FMT.SHORTS["D"]["caption_margin"] and _pl["captions"]["margin"] == core.S("REEL_CAPTION_MARGIN_PCT", float)      # A's stay where they stood
    assert a_centre < centre


def test_d_caption_groups_hold_at_most_three_words(tmp_path):
    pl, text, *_ = _cap("D", tmp_path)
    caps = [re.sub(r"\{[^}]*\}", "", l.split(",,", 1)[1].split(",,")[-1]) for l in text.splitlines() if l.startswith("Dialogue:") and ",Cap," in l]
    assert pl["captions"]["words"] == 3 and caps and max(len(c.split()) for c in caps) <= 3 and min(len(c.split()) for c in caps) >= 1, caps[:6]
    assert FMT.SHORTS["A"]["caption_words"] == 2                                          # the others as before
