"""LOOK G19 (the desk, 13 Dec 2026; the top AI channels keep the question on screen for the whole Short - a viewer who joins late or loops still reads
what it asks): SHORT_TITLE_KEPT_ON - the opening unchanged, and when the top line leaves it SETTLES to one compact line kept to the last frame
(shortab.kept_line: the top line if it holds one line at TITLE_MIN_FS, else the Short's own name - B's series stem, then the subject - only else cut
at a word; never B's DAY n), under the name mark in two tiers from HEAD_TOP (shortab.header) and above every label; the labels, B's bar and box and
the verdict stamp keep their size and place. tests/conftest.py runs the suite with it FALSE (the JOIN5/T10/J3 pins)."""
import copy, re, subprocess
import pytest
from whatifs import shortab as AB, core
from tests.test_join5_type import A_PLAN, A_WORDS, B_PLAN, B_WORDS
from tests.test_third_t10 import C_PLAN, C_WORDS

TOP_AREA = ("Top", "Kept", "Label", "Stamp", "Bar", "Box", "Mark")
A_K = dict(A_PLAN, kept={"names": [["subject", "a tiny stopped clock"]], "marker": False})            # what shortab.plan adds with the cell on
B_K = dict(B_PLAN, kept={"names": [["series", "Your first day without stars"], ["subject", "the night sky"]], "marker": True})
C_K = dict(C_PLAN, kept={"names": [["subject", "a moon in the garden"]], "marker": False})
PLANS = ((A_K, A_WORDS, "A"), (B_K, B_WORDS, "B"), (C_K, C_WORDS, "C"))
TRACE = 8                        # libass's antialiasing of an edge: a few levels of 255 in the row next to the ink are no ink a viewer sees
ANTON = {(1080, 1920): (0.6354, 0.1614), (360, 640): (0.6341, 0.1635)}      # the real font's measurement at the two sizes (shortab.measure)


def _m(ratio, top):
    return {"font": AB.FONT, "ratio": ratio, "top": top, "adv": 0.45, "k": None, "measured": True}


def _made_ass(tmp_path, setting, plan, words, on, W, H, name, mark=False):
    setting("SHORT_TITLE_KEPT_ON", "TRUE" if on else "FALSE"); setting("SHORT_NAME_MARK_ON", "TRUE" if mark else "FALSE")
    if mark: setting("CHANNEL_NAME", "Moon Court Tales")      # a made-up name (the package scan keeps his channel's own name out of the tests)
    pl = copy.deepcopy(plan); text = open(AB.ass({"units": words}, str(tmp_path / f"{name}.ass"), pl, W, H), encoding="utf-8").read()
    return text, pl


def _ts(t):
    h, m_, s = t.split(":"); return int(h) * 3600 + int(m_) * 60 + float(s)


def _inks(text, H, m):
    """[(style, start, end, ink top, ink end, words)] of every block of words (and B's bar box) in the top area, rows in pixels (to a fraction)."""
    sizes = {ln.split(",")[0][7:]: int(ln.split(",")[2]) for ln in text.splitlines() if ln.startswith("Style:")}
    out = []
    for ln in text.splitlines():
        if not ln.startswith("Dialogue:"): continue
        p = ln.split(","); st = p[3]
        if st not in TOP_AREA: continue
        body = ln.split(",,", 1)[1].split(",,", 1)[1]; y = float(re.search(r"\\pos\([\d.]+,([\d.]+)\)", body).group(1))
        if st == "Box":
            bh = int(re.search(r"\\p1\}m 0 0 l \d+ 0 \d+ (\d+)", body).group(1)); out.append((st, _ts(p[1]), _ts(p[2]), y, y + bh, "")); continue
        f = re.search(r"\\fs(\d+)", body); s = int(f.group(1)) if f else sizes[st]; e = max(2, s // 16) if st == "Mark" else max(3, s // 9)
        out.append((st, _ts(p[1]), _ts(p[2]), y + float(m["top"]) * s - e, y + (float(m["top"]) + float(m["ratio"])) * s + e, re.sub(r"\{[^}]*\}", "", body)))
    return out


def _strip(text, *styles):
    return [ln for ln in text.splitlines() if not any(f",{s}," in ln or ln.startswith(f"Style: {s},") for s in styles)]


def _holds(text, W, H, m):
    return AB._width(text, int(H * AB.TITLE_MIN_FS), W, H, m) <= AB.avail_of(W)


def test_the_cell_ships_on_and_the_older_tests_run_it_off():
    assert core.DEFAULTS["SHORT_TITLE_KEPT_ON"][0] == "TRUE" and not core.S("SHORT_TITLE_KEPT_ON", bool)
    assert AB.TITLE_MIN_FS < AB.TITLE_FS < AB.TOP_FS and 0 < AB.HEAD_TOP < AB.TITLE_Y and AB.TIER_GAP[1] <= AB.TIER_GAP[0]
    assert AB.kept_name({"series": "x", "subject": "y"}, {"ending": "next_day"}) == {}                                   # off: the plan as today


def test_the_plan_carries_the_shorts_own_names_never_a_new_field(setting):
    """The cell on: shortab.plan's record names the Short by the writer's own fields - B (a top line that is only a marker, DAY n): its series
    stem, then its subject; A and C: the subject. No call, no new field."""
    setting("SHORT_TITLE_KEPT_ON", "TRUE")
    sc = {"title": "Your first day without stars (Day 2)", "series": "Your  first day without stars", "subject": "the night sky", "day": 2}
    assert AB.kept_name(sc, {"ending": "next_day"}) == {"kept": {"names": [["series", "Your first day without stars"], ["subject", "the night sky"]], "marker": True}}
    assert AB.kept_name(sc, {"ending": "unfinished"}) == {"kept": {"names": [["subject", "the night sky"]], "marker": False}}
    assert AB.kept_name({}, {"ending": "whole"}) == {"kept": {"names": [], "marker": False}}
    src = open(AB.__file__, encoding="utf-8").read(); body = src[src.index("def plan(sc, tl, fmt):"):src.index("\nVIEW_ZOOM_STEP")]
    assert body.count("**kept_name(sc, f)}") == 1                                                                         # the plan's record carries it


def test_the_kept_line_is_the_top_line_else_the_shorts_name_and_only_else_cut_at_a_word(monkeypatch, tmp_path):
    monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    W, H = 1080, 1920; m = _m(0.62, 0.25); hi, lo, av = int(H * AB.TITLE_FS), int(H * AB.TITLE_MIN_FS), AB.avail_of(W)
    def kl(top, names=(), marker=False): return AB.kept_line({"promise": {"text": top}, "kept": {"names": [list(x) for x in names], "marker": marker}}, W, H, m)
    words = "IF THIS APPEARED ON YOUR BED WHILE EVERYONE IN THE WHOLE STREET WAS ASLEEP AND NOBODY SAW IT".split()
    mid = next(" ".join(words[:k]) for k in range(1, len(words)) if AB._width(" ".join(words[:k]), hi, W, H, m) > av)    # the first that does not hold at TITLE_FS
    assert _holds(mid, W, H, m) and not _holds(" ".join(words), W, H, m), mid
    assert kl("Day 1") == ("DAY 1", hi, "top line")                                                                      # short: whole, at TITLE_FS
    line, s, src = kl(mid.lower(), [("subject", "a stopped clock")]); assert (line, src) == (mid, "top line") and lo <= s < hi and AB._width(line, s, W, H, m) <= av
    assert kl(" ".join(words), [("subject", "a stopped clock")])[::2] == ("A STOPPED CLOCK", "subject")                   # too long at the least size: the Short's name
    long_name = [("subject", " ".join(words[::-1]))]
    line, s, src = kl(" ".join(words), long_name)                                                                        # the name too long as well: only then cut
    assert src == "cut" and s == lo and line.endswith("...") and AB._width(line, s, W, H, m) <= av, (line, s)
    kept = line[:-3].split(); assert kept == words[:len(kept)] and 1 <= len(kept) < len(words), line                     # the top line's whole words, never mid-word
    assert AB._width(" ".join(words[:len(kept) + 1]) + "...", lo, W, H, m) > av, line                                    # as many as the line holds
    b = [("series", "Your first day without stars"), ("subject", "the night sky")]
    assert kl("DAY 1", b, True)[::2] == ("YOUR FIRST DAY WITHOUT STARS", "series")                                       # B: never the marker
    assert kl("DAY 1", [("series", " ".join(words)), b[1]], True)[::2] == ("THE NIGHT SKY", "subject")
    assert kl("DAY 1", [("series", " ".join(words))], True)[2] == "cut" and "DAY" not in kl("DAY 1", [("series", " ".join(words))], True)[0].split()[:1]
    assert kl("DAY 1", [], True) is None                                                                                 # nothing of its own to keep: not kept


@pytest.mark.parametrize("W,H", [(1080, 1920), (360, 640)])
def test_the_header_fits_the_mark_first_then_the_gap_then_the_kept_line_and_no_ink_above_head_top(W, H):
    m = _m(*ANTON[(W, H)]); r, tp = ANTON[(W, H)]; hi, lo = int(H * AB.TITLE_FS), int(H * AB.TITLE_MIN_FS)
    ms0 = AB._fit("MOON COURT TALES", max(8, int(round(H * AB.MARK_PCT / 100.0 / r))), int(W * AB.MARK_W), W, H, m)
    def mh(s): return r * s + 2 * max(2, s // 16)
    def th(s): return r * s + 2 * max(3, s // 9)
    floor = min(s for s in range(1, ms0 + 1) if mh(s) >= AB.MARK_INK_MIN * H)
    seen = set()
    for room in [x / 4.0 for x in range(int(H * 0.03) * 4, int(H * 0.09) * 4)]:
        hd = AB.header(hi, W, H, m, room, ms0)
        if hd is None:
            assert AB.HEAD_TOP * H + mh(floor) + AB.TIER_GAP[1] * H + th(lo) > room - 0.03, room; seen.add("none"); continue
        (s, by, y0, y1), (ms, mby, my0, my1) = hd; gap = y0 - (my1 - 0.01)
        assert my0 >= AB.HEAD_TOP * H - 1e-9 and mby + tp * ms - max(2, ms // 16) >= my0 - 1e-9 and by + tp * s - max(3, s // 9) >= y0 - 1e-9, (room, hd)
        assert mh(ms) >= AB.MARK_INK_MIN * H and gap >= AB.TIER_GAP[1] * H - 1e-6 and y1 <= room + 1e-6 and lo <= s <= hi, (room, hd)
        if ms < ms0: seen.add("mark")
        if gap < AB.TIER_GAP[0] * H - 1e-6: assert ms == floor, (room, hd); seen.add("gap")                              # the gap only after the mark is at its least
        if s < hi: assert ms == floor and abs(gap - AB.TIER_GAP[1] * H) < 1e-6, (room, hd); seen.add("line")             # the line only after both
    assert seen == {"none", "mark", "gap", "line"}, seen                                                                 # every step reached in this sweep of rooms
    (s, by, y0, y1), none = AB.header(hi, W, H, m, H, 0); assert none is None and y0 == AB.TITLE_Y * H and s == hi        # no mark in the Short: the line alone


@pytest.mark.parametrize("meas", [(0.47, 0.25), (0.62, 0.25), "anton"])
@pytest.mark.parametrize("W,H", [(1080, 1920), (360, 640)])
@pytest.mark.parametrize("mark", [False, True])
def test_the_top_line_settles_to_one_kept_line_under_the_mark_above_every_label_and_nothing_else_moves(tmp_path, monkeypatch, setting, meas, W, H, mark):
    """A, B and C (the measurement replaced, Anton's own among them), with and without the name mark: ONE Kept line from the top line's leaving
    (top_s) past the last frame, at TITLE_MIN_FS..TITLE_FS on one line (kept_line's order; B never its DAY n); the mark (when in the Short) above
    it at its own moments, both inside HEAD_TOP and above the labels; the opening's top line, the labels, B's bar and box, the stamp and the
    captions byte for byte as with the cell off; nothing the cell adds carries words lower than the top area did without it."""
    m = _m(*(ANTON[(W, H)] if meas == "anton" else meas))
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    for plan, words, name in PLANS:
        off, p_off = _made_ass(tmp_path, setting, plan, words, False, W, H, name + "0", mark)
        on, p_on = _made_ass(tmp_path, setting, plan, words, True, W, H, name + "1", mark)
        assert "Kept" not in off and not [k for k in p_off["type"] if k.startswith("title_")], name                      # off: nothing of it
        assert _strip(on, "Kept", "Mark") == _strip(off, "Kept", "Mark"), name                                           # every other line as it was
        ty = p_on["type"]; drop = ("title_", "mark_")
        assert {k: v for k, v in ty.items() if not k.startswith(drop)} == {k: v for k, v in p_off["type"].items() if not k.startswith(drop)}, name
        ink_on = _inks(on, H, m); kept = [x for x in ink_on if x[0] == "Kept"]
        assert len(kept) == 1 and kept[0][1] == float(plan["top_s"]) and kept[0][2] >= float(plan["seconds"]) + 0.5, (name, kept)
        st, a, e, y0, y1, line = kept[0]; s = ty["title_s"]; pr = plan["promise"]["text"].upper(); names = [n.upper() for _, n in plan["kept"]["names"]]
        assert int(H * AB.TITLE_MIN_FS) <= s <= int(H * AB.TITLE_FS) and AB._width(line, s, W, H, m) <= AB.avail_of(W), (name, s, line)
        first = names[0] if name == "B" else pr
        want = pr if name != "B" and _holds(pr, W, H, m) else next((n for n in names if _holds(n, W, H, m)), None)
        assert line == want if want else (line.endswith("...") and first.startswith(line[:-3]) and first[len(line) - 3] == " "), (name, line, want)
        assert not re.fullmatch(r"DAY \d+", line) and ty["title_line"] == line and ty["title_at"] == [a, round(e, 3)], (name, line, ty)
        marks = [x for x in ink_on if x[0] == "Mark"]
        assert y0 >= (AB.HEAD_TOP if marks else AB.TITLE_Y) * H - 1e-6 and y1 < 0.30 * H, (name, y0, y1)
        top_rows = [x for x in ink_on if x[0] == "Top"]
        assert top_rows and max(x[2] for x in top_rows) <= a + 1e-6, name                                              # the opening's top line leaves as it did
        if mark:
            mk_off = [x for x in _inks(off, H, m) if x[0] == "Mark"]
            assert marks and [list(x[1:3]) for x in marks] == [list(x) for x in ty["mark_at"]] and ty["mark_s"] <= p_off["type"].get("mark_s", ty["mark_s"]), (name, marks)      # both show:
            assert [x[1:3] for x in mk_off] in ([x[1:3] for x in marks], []), (name, mk_off)                             # at its own moments (where today it gives way, it shows)
            assert all(x[3] >= AB.HEAD_TOP * H - 1e-6 and x[4] - x[3] >= AB.MARK_INK_MIN * H - 1e-6 and x[4] + AB.TIER_GAP[1] * H <= y0 + 0.02 for x in marks), (name, marks, y0)
        for st_, a_, e_, y0_, y1_, w_ in ink_on:
            if st_ in ("Kept", "Top", "Mark") or e_ <= a or a_ >= e: continue
            assert y0_ >= y1 + AB.PITCH_GAP * H - 0.02, (name, st_, w_, y0_, y1_, y0, y1)                               # under it by the gap between two blocks
        low_on = max(x[4] for x in ink_on if x[0] != "Top"); low_off = max(x[4] for x in _inks(off, H, m) if x[0] != "Top")
        assert low_on == low_off, (name, low_on, low_off)


def test_no_room_above_the_labels_leaves_the_top_line_and_the_mark_as_before_and_says_so(tmp_path, monkeypatch, setting):
    monkeypatch.setattr(AB, "TITLE_Y", 0.07); monkeypatch.setattr(AB, "HEAD_TOP", 0.07)                                  # where the labels stand
    for mark in (False, True):
        off, p_off = _made_ass(tmp_path, setting, A_K, A_WORDS, False, 1080, 1920, f"a0{mark}", mark)
        on, p_on = _made_ass(tmp_path, setting, A_K, A_WORDS, True, 1080, 1920, f"a1{mark}", mark)
        assert on == off and p_on["type"].pop("title_none") and p_on["type"] == p_off["type"], mark
    off, p_off = _made_ass(tmp_path, setting, B_PLAN, B_WORDS, False, 1080, 1920, "b0")                                 # B with no name of its own
    on, p_on = _made_ass(tmp_path, setting, B_PLAN, B_WORDS, True, 1080, 1920, "b1")
    assert on == off and p_on["type"].pop("title_none") and p_on["type"] == p_off["type"]


def _render(tmp_path, a, W, H, secs, name):
    out = str(tmp_path / f"{name}.mkv")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x4a5a6a:s={W}x{H}:d={secs}:r=2", "-vf", f"ass={AB._q(a)}:fontsdir={AB._q(AB.fonts_dir())}",
                    "-c:v", "ffv1", out], check=True, timeout=300)
    return out


def test_on_the_made_file_both_tiers_read_from_the_settling_to_the_last_frame_and_the_checks_read_the_same(tmp_path, monkeypatch, setting):
    """A, B and C drawn (the real measurement here, whatever font libass finds), A with its loop's last seconds after the labels and the stamp, the
    name mark in: the opening's frames identical to the cell off; from the top line's leaving to the LAST frame words in the Kept line's band;
    no pixel above HEAD_TOP differs from the bare background at any moment after the opening; the mark's pixels at its moments; the type check
    reads the same top line, captions, B's bar and badge and the stamp."""
    import numpy as np
    monkeypatch.setattr(AB, "_TYPE", {})
    W, H = 360, 640; a_loop = dict(copy.deepcopy(A_K), loop_at=10.5); hd = int(AB.HEAD_TOP * H)
    for plan, words, name in ((a_loop, A_WORDS, "A"), (B_K, B_WORDS, "B"), (C_K, C_WORDS, "C")):
        secs = int(plan["seconds"]); files = {}
        for on, mark in ((False, False), (True, False), (True, True)):
            text, pl = _made_ass(tmp_path, setting, plan, words, on, W, H, f"{name}{int(on)}{int(mark)}", mark)
            files[(on, mark)] = (_render(tmp_path, str(tmp_path / f"{name}{int(on)}{int(mark)}.ass"), W, H, secs, f"{name}{int(on)}{int(mark)}"), pl)
        (f0, p0), (f1, p1), (f2, p2) = files[(False, False)], files[(True, False)], files[(True, True)]
        y0, y1 = (int(round(H * v)) for v in p1["type"]["title_band"])
        for t in (0.0, 1.0, 2.5):                                                                                        # the opening, untouched
            assert not np.abs(AB._frame(f1, t, W, H).astype(int) - AB._frame(f0, t, W, H).astype(int)).any(), (name, t)
        for t in (float(plan["top_s"]), 5.0, 9.0, secs - 0.5):                                                          # settled, mid-Short, the last frame (A: after its loop point)
            assert AB.text_height(AB._frame(f1, t, W, H), y0, y1 + 1) > 0 and AB.text_height(AB._frame(f0, t, W, H), y0, y1 + 1) == 0, (name, t)
            g0, g2 = AB._frame(f0, t, W, H).astype(int), AB._frame(f2, t, W, H).astype(int)
            assert np.abs(g2[:hd] - g0[:hd]).max() <= TRACE, (name, t, np.abs(g2[:hd] - g0[:hd]).max())                 # no ink above HEAD_TOP, the mark in
        ky0, ky1 = (int(round(H * v)) for v in p2["type"]["title_band"]); my0, my1 = (int(round(H * v)) for v in p2["type"]["mark_band"])
        assert p2["type"]["mark_at"] and my1 <= ky0 + 1, (name, p2["type"])
        for a_, e_ in p2["type"]["mark_at"]:
            t = (a_ + e_) / 2; g0, g2 = AB._frame(f0, t, W, H).astype(int), AB._frame(f2, t, W, H).astype(int)
            assert np.abs(g2[my0:my1 + 1] - g0[my0:my1 + 1]).any() and AB.text_height(AB._frame(f2, t, W, H), ky0, ky1 + 1) > 0, (name, t)      # both tiers show
        r0, r1 = AB.type_report(f0, p0, words), AB.type_report(f1, p1, words)
        assert all(r1.get(k) == r0.get(k) for k in ("top_pct", "cap_pct", "bar_pct", "badge_pct", "stamp_pct")) and r1["problems"] == r0["problems"], (name, r0, r1)


def test_with_the_cell_off_the_plan_and_the_file_are_todays(tmp_path, setting):
    setting("SHORT_TITLE_KEPT_ON", "FALSE")
    assert AB.kept_name({"series": "x", "subject": "y"}, {"ending": "next_day"}) == {}
    for plan, words, name in PLANS:
        off, p = _made_ass(tmp_path, setting, plan, words, False, 1080, 1920, name, True)
        assert ",Kept," not in off and "Style: Kept," not in off and not [k for k in p["type"] if k.startswith("title_")], name
