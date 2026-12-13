"""LOOK G19 (the desk, 13 Dec 2026; the top AI channels keep the question on screen for the whole Short - a viewer who joins late or loops still reads
what it asks): SHORT_TITLE_KEPT_ON - the opening unchanged, and when the top line leaves it SETTLES to one compact line at the top (shortab.kept_title:
TITLE_Y, TITLE_FS, set smaller to fit down to TITLE_MIN_FS, then cut at a word with "...") kept to the last frame, above every label; the labels,
B's bar and box and the verdict stamp keep their size and their place. tests/conftest.py runs the suite with it FALSE (the JOIN5/T10/J3 pins)."""
import copy, re, subprocess
import pytest
from whatifs import shortab as AB, core
from tests.test_join5_type import A_PLAN, A_WORDS, B_PLAN, B_WORDS, _events
from tests.test_third_t10 import C_PLAN, C_WORDS

TOP_AREA = ("Top", "Kept", "Label", "Stamp", "Bar", "Box", "Mark")


def _made_ass(tmp_path, setting, plan, words, on, W, H, name, mark=False):
    setting("SHORT_TITLE_KEPT_ON", "TRUE" if on else "FALSE"); setting("SHORT_NAME_MARK_ON", "TRUE" if mark else "FALSE")
    if mark: setting("CHANNEL_NAME", "Moon Court Tales")      # a made-up name (the package scan keeps his channel's own name out of the tests)
    pl = copy.deepcopy(plan); text = open(AB.ass({"units": words}, str(tmp_path / f"{name}.ass"), pl, W, H), encoding="utf-8").read()
    return text, pl


def _ts(t):
    h, m_, s = t.split(":"); return int(h) * 3600 + int(m_) * 60 + float(s)


def _inks(text, pl, H, m):
    """[(style, start, end, ink top, ink end, words)] of every block of words (and B's bar box) in the top area, rows in pixels."""
    sizes = {ln.split(",")[0][7:]: int(ln.split(",")[2]) for ln in text.splitlines() if ln.startswith("Style:")}
    out = []
    for ln in text.splitlines():
        if not ln.startswith("Dialogue:"): continue
        p = ln.split(","); st = p[3]
        if st not in TOP_AREA: continue
        body = ln.split(",,", 1)[1].split(",,", 1)[1]; y = int(re.search(r"\\pos\(\d+,(\d+)\)", body).group(1))
        if st == "Box":
            bh = int(re.search(r"\\p1\}m 0 0 l \d+ 0 \d+ (\d+)", body).group(1)); out.append((st, _ts(p[1]), _ts(p[2]), y, y + bh, "")); continue
        f = re.search(r"\\fs(\d+)", body); s = int(f.group(1)) if f else sizes[st]; e = max(3, s // 9)
        out.append((st, _ts(p[1]), _ts(p[2]), y + float(m["top"]) * s - e, y + (float(m["top"]) + float(m["ratio"])) * s + e, re.sub(r"\{[^}]*\}", "", body)))
    return out


def _without_title(text):
    return [ln for ln in text.splitlines() if ",Kept," not in ln and not ln.startswith("Style: Kept,")]


def test_the_cell_ships_on_and_the_older_tests_run_it_off():
    assert core.DEFAULTS["SHORT_TITLE_KEPT_ON"][0] == "TRUE" and not core.S("SHORT_TITLE_KEPT_ON", bool)
    assert AB.TITLE_MIN_FS < AB.TITLE_FS < AB.TOP_FS and AB.TYPE_TOP[0] <= AB.TITLE_Y


@pytest.mark.parametrize("ratio,top", [(0.47, 0.25), (0.62, 0.25), (0.6354, 0.1614)])
@pytest.mark.parametrize("W,H", [(1080, 1920), (360, 640)])
def test_the_top_line_settles_to_one_kept_line_above_every_label_and_nothing_else_moves(tmp_path, monkeypatch, setting, ratio, top, W, H):
    """A, B and C (the measurement replaced, Anton's own among them): ONE Kept line from the top line's leaving (top_s) past the last frame,
    the promise's words at TITLE_FS..TITLE_MIN_FS on one line inside the frame, its ink from TITLE_Y; the opening's top line, the labels, B's bar
    and box, the stamp and the captions byte for byte as with the cell off; nothing of the top area overlaps it; nothing the cell adds carries
    words lower than the top area did without it (0.30 H, the band that never carries words, unless the stack already stood there)."""
    m = {"font": AB.FONT, "ratio": ratio, "top": top, "adv": 0.45, "k": None, "measured": True}
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    for plan, words, name in ((A_PLAN, A_WORDS, "A"), (B_PLAN, B_WORDS, "B"), (C_PLAN, C_WORDS, "C")):
        off, p_off = _made_ass(tmp_path, setting, plan, words, False, W, H, name + "0")
        on, p_on = _made_ass(tmp_path, setting, plan, words, True, W, H, name + "1")
        assert "Kept" not in off and not [k for k in p_off["type"] if k.startswith("title_")], name                      # off: nothing of it
        assert _without_title(on) == off.splitlines(), name                                                              # on: every other line as it was
        assert {k: v for k, v in p_on["type"].items() if not k.startswith("title_")} == p_off["type"], name
        kept = [x for x in _inks(on, p_on, H, m) if x[0] == "Kept"]; ty = p_on["type"]
        assert len(kept) == 1 and kept[0][1] == float(plan["top_s"]) and kept[0][2] >= float(plan.get("seconds") or plan["loop_at"]) + 0.5, (name, kept)
        st, a, e, y0, y1, line = kept[0]; s = ty["title_s"]; pr = plan["promise"]["text"].upper()
        assert int(H * AB.TITLE_MIN_FS) <= s <= int(H * AB.TITLE_FS) and AB._width(line, s, W, H, m) <= AB.avail_of(W), (name, s, line)
        assert line == pr or (line.endswith("...") and pr.startswith(line[:-3]) and pr[len(line) - 3] == " "), (name, line)      # the same words, or cut at a word
        assert abs(y0 - AB.TITLE_Y * H) <= 1 and y1 < 0.30 * H and ty["title_line"] == line and ty["title_at"] == [kept[0][1], round(e, 3)], (name, y0, y1, ty)
        top_rows = [x for x in _inks(on, p_on, H, m) if x[0] == "Top"]
        assert top_rows and max(x[2] for x in top_rows) <= a + 1e-6, name                                              # the opening's top line leaves as it did; the Kept line takes over
        for st_, a_, e_, y0_, y1_, w_ in _inks(on, p_on, H, m):
            if st_ in ("Kept", "Top") or e_ <= a or a_ >= e: continue
            assert y0_ >= y1 + AB.PITCH_GAP * H - 1 or (st_ == "Mark" and y1_ <= y0), (name, st_, w_, y0_, y1_, y0, y1)      # under it by the gap between two blocks
        low_on = max(x[4] for x in _inks(on, p_on, H, m) if x[0] != "Top"); low_off = max(x[4] for x in _inks(off, p_off, H, m) if x[0] != "Top")
        assert low_on <= max(0.30 * H, low_off) and low_on == low_off, (name, low_on, low_off)


def test_a_long_title_steps_down_to_its_least_size_and_only_then_is_cut_at_a_word(monkeypatch, tmp_path):
    m = {"font": AB.FONT, "ratio": 0.62, "top": 0.25, "adv": 0.45, "k": None, "measured": True}
    monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    W, H = 1080, 1920; hi, lo, av = int(H * AB.TITLE_FS), int(H * AB.TITLE_MIN_FS), AB.avail_of(W)
    line, s, *_ = AB.kept_title("DAY 1", W, H, m, H); assert (line, s) == ("DAY 1", hi)                                  # short: as designed
    words = "IF THIS APPEARED ON YOUR BED WHILE EVERYONE IN THE WHOLE STREET WAS ASLEEP AND NOBODY SAW IT".split()
    mid = next(" ".join(words[:k]) for k in range(1, len(words)) if AB._width(" ".join(words[:k]), hi, W, H, m) > av)    # the first that does not hold at TITLE_FS
    assert AB._width(mid, lo, W, H, m) <= av, mid
    line, s, *_ = AB.kept_title(mid, W, H, m, H); assert line == mid and lo <= s < hi and AB._width(line, s, W, H, m) <= av, (line, s)      # stepped down, whole
    line, s, *_ = AB.kept_title(" ".join(words), W, H, m, H)
    assert s == lo and line.endswith("...") and AB._width(line, s, W, H, m) <= av, (line, s)                           # at the least size, then cut
    kept = line[:-3].split(); assert kept == words[:len(kept)] and 1 <= len(kept) < len(words), line                     # whole words, never mid-word
    assert AB._width(" ".join(words[:len(kept) + 1]) + "...", lo, W, H, m) > av, line                                    # as many as the line holds
    assert AB.kept_title(" ".join(words), W, H, m, AB.TITLE_Y * H + 5) is None                                           # no room even at the least size: not kept


def test_no_room_above_the_labels_leaves_the_top_line_as_before_and_says_so(tmp_path, monkeypatch, setting):
    monkeypatch.setattr(AB, "TITLE_Y", 0.07)                                                                             # where the labels stand
    off, p_off = _made_ass(tmp_path, setting, A_PLAN, A_WORDS, False, 1080, 1920, "a0")
    on, p_on = _made_ass(tmp_path, setting, A_PLAN, A_WORDS, True, 1080, 1920, "a1")
    assert on == off and p_on["type"].pop("title_none") and p_on["type"] == p_off["type"]


def test_the_name_mark_stands_above_the_kept_title_at_its_own_moments(tmp_path, monkeypatch, setting):
    m = {"font": AB.FONT, "ratio": 0.6354, "top": 0.1614, "adv": 0.45, "k": None, "measured": True}
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    for W, H in ((1080, 1920), (360, 640)):
        off, p_off = _made_ass(tmp_path, setting, C_PLAN, C_WORDS, False, W, H, "c0", mark=True)
        on, p_on = _made_ass(tmp_path, setting, C_PLAN, C_WORDS, True, W, H, "c1", mark=True)
        mk_on, mk_off = [x for x in _inks(on, p_on, H, m) if x[0] == "Mark"], [x for x in _inks(off, p_off, H, m) if x[0] == "Mark"]
        kept = [x for x in _inks(on, p_on, H, m) if x[0] == "Kept"][0]
        assert [x[1:3] for x in mk_on] == [x[1:3] for x in mk_off] and mk_on, (W, mk_on)                                  # its moments as before
        assert all(0 <= x[3] and x[4] <= kept[3] + 1 for x in mk_on), (W, mk_on, kept)                                    # above the kept line (a pixel's rounding), inside the frame
        strip = lambda t: [ln for ln in _without_title(t) if ",Mark," not in ln]
        assert strip(on) == strip(off), W                                                                                 # nothing else moves


def _render(tmp_path, a, W, H, secs, name):
    out = str(tmp_path / f"{name}.mkv")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x4a5a6a:s={W}x{H}:d={secs}:r=2", "-vf", f"ass={AB._q(a)}:fontsdir={AB._q(AB.fonts_dir())}",
                    "-c:v", "ffv1", out], check=True, timeout=300)
    return out


def test_on_the_made_file_the_kept_title_reads_from_its_settling_to_the_last_frame_and_the_checks_read_the_same(tmp_path, monkeypatch, setting):
    """A, B and C drawn (the real measurement here, whatever font libass finds), A with its loop's last seconds after the labels and the stamp: the
    opening's frames identical to the cell off; from the top line's leaving to the LAST frame words in the Kept line's band; the type check
    reads the same top line, captions, B's bar and badge and the stamp."""
    import numpy as np
    monkeypatch.setattr(AB, "_TYPE", {})
    W, H = 360, 640; a_loop = dict(copy.deepcopy(A_PLAN), loop_at=10.5)
    for plan, words, name in ((a_loop, A_WORDS, "A"), (B_PLAN, B_WORDS, "B"), (C_PLAN, C_WORDS, "C")):
        secs = int(plan["seconds"]); files = {}
        for on in (False, True):
            setting("SHORT_TITLE_KEPT_ON", "TRUE" if on else "FALSE"); pl = copy.deepcopy(plan)
            a = AB.ass({"units": words}, str(tmp_path / f"{name}{int(on)}.ass"), pl, W, H); files[on] = (_render(tmp_path, a, W, H, secs, f"{name}{int(on)}"), pl)
        (f0, p0), (f1, p1) = files[False], files[True]
        y0, y1 = (int(round(H * v)) for v in p1["type"]["title_band"])
        for t in (0.0, 1.0, 2.5):                                                                                        # the opening, untouched
            assert not np.abs(AB._frame(f1, t, W, H).astype(int) - AB._frame(f0, t, W, H).astype(int)).any(), (name, t)
        last = secs - 0.5
        for t in (float(plan["top_s"]), 5.0, 9.0, last):                                                                 # settled, mid-Short, the last frame (A: after its loop point)
            assert AB.text_height(AB._frame(f1, t, W, H), y0, y1 + 1) > 0 and AB.text_height(AB._frame(f0, t, W, H), y0, y1 + 1) == 0, (name, t)
        r0, r1 = AB.type_report(f0, p0, words), AB.type_report(f1, p1, words)
        assert all(r1.get(k) == r0.get(k) for k in ("top_pct", "cap_pct", "bar_pct", "badge_pct", "stamp_pct")) and r1["problems"] == r0["problems"], (name, r0, r1)
