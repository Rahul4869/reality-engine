"""The count on screen from the first frame (the desk's ruling C5 of 22 Dec 2026, its point 3; cell SHORT_COUNT_FIRST_ON). The words on top of a Short -
its what-if in six words - have stood there from 0.0 since JOB 3; its count waited until they left. In 11 of 11 first hits the promise is clear without
sound by second 3. Now a form that tells along a count shows the count's first label under those words from frame one; nothing else on screen moves."""
import copy, re
import pytest
from whatifs import core, shortab as AB
from tests.test_join5_type import A_PLAN, A_WORDS, B_PLAN, B_WORDS

D_PLAN = {"format": "D", "captions": {"words": 3}, "promise": {"text": "If you were ten times taller"}, "top_s": 2.8, "seconds": 12, "loop_at": 12,
          "kept": {"names": [["subject", "a giant man"]], "marker": False},
          "scenes": [{"start": 0, "end": 3.6, "label": ""}, {"start": 3.6, "end": 6, "label": "1.8 METRES"}, {"start": 6, "end": 8, "label": "1.8 METRES"}, {"start": 8, "end": 12, "label": "18 METRES"}]}

@pytest.fixture(autouse=True)
def shipped(setting, monkeypatch):
    for k in ("SHORT_TITLE_KEPT_ON", "SHORT_NAME_MARK_ON", "SHORT_COUNT_FIRST_ON"): setting(k, core.DEFAULTS[k][0])
    setting("CHANNEL_NAME", "Moon Court Tales")

def _lines(tmp_path, setting, plan, on=True, words=A_WORDS, W=1080, H=1920):
    setting("SHORT_COUNT_FIRST_ON", "TRUE" if on else "FALSE")
    return open(AB.ass({"units": words}, str(tmp_path / "t.ass"), copy.deepcopy(plan), W, H), encoding="utf-8").read().splitlines()

def _s(t): h, m, s = t.split(":"); return int(h) * 3600 + int(m) * 60 + float(s)

def _labels(lines):
    """[(start, end, y, words)] of the label's events."""
    return [(_s(ln.split(",")[1]), _s(ln.split(",")[2]), float(re.search(r"\\pos\(\d+,([\d.]+)\)", ln).group(1)), re.sub(r"\{[^}]*\}", "", ln.split(",,", 2)[2])) for ln in lines if ",Label," in ln and ln.startswith("Dialogue:")]

def test_the_shipped_cell_is_on(): assert core.DEFAULTS["SHORT_COUNT_FIRST_ON"][0] == "TRUE"

@pytest.mark.parametrize("W,H", [(1080, 1920), (360, 640)])
def test_the_count_stands_from_frame_one_under_the_top_line_with_no_gap(tmp_path, setting, W, H):
    off = _lines(tmp_path, setting, D_PLAN, False, W=W, H=H); on = _lines(tmp_path, setting, D_PLAN, True, W=W, H=H); lab = _labels(on)
    assert _labels(off)[0][0] == 3.6 and [x[0] for x in _labels(off)] == [3.6, 8.0]                # before: nothing of the count for 3.6 s
    assert [(a, e, w) for a, e, _y, w in lab] == [(0.0, 2.8, "1.8 METRES"), (2.8, 6.0 + 2.0, "1.8 METRES"), (8.0, 12.0, "18 METRES")], lab      # frame one to the last, one value at a time
    assert lab[1][2] == lab[2][2] == _labels(off)[0][2]                                            # its own place as before, once the top line has gone
    m = AB.measure(H); tops = [ln for ln in on if ",Top," in ln and ln.startswith("Dialogue:")]; size = int(re.search(r"^Style: Top,[^,]*,(\d+)", "\n".join(on), re.M).group(1))
    last = max(float(re.search(r"\\pos\(\d+,([\d.]+)\)", ln).group(1)) for ln in tops); fs = [int(x) for ln in tops for x in re.findall(r"\\fs(\d+)", ln)] or [size]
    lb = int(re.search(r"^Style: Label,[^,]*,(\d+)", "\n".join(on), re.M).group(1))
    gap = lab[0][2] + m["top"] * lb - (last + (m["top"] + m["ratio"]) * max(fs)); assert gap >= AB.COUNT_GAP * H      # clear of the top line: close under it the count read as its next words ("TEN TIMES 1.8 METRES")
    assert lab[0][2] + (m["top"] + m["ratio"]) * lb <= H * AB.TYPE_TOP[1]                          # and end above the band that never carries words
    rest = lambda ls: [x for x in ls if ",Label," not in x or not x.startswith("Dialogue:")]; assert rest(on) == rest(off)      # nothing else on screen moves

def test_a_short_with_no_count_is_unchanged(tmp_path, setting):
    bare = dict(D_PLAN, scenes=[dict(s, label="") for s in D_PLAN["scenes"]])
    for plan, words in ((bare, A_WORDS), (dict(A_PLAN, format="A"), A_WORDS), (dict(B_PLAN, format="B"), B_WORDS), (A_PLAN, A_WORDS)):
        assert _lines(tmp_path, setting, plan, True, words) == _lines(tmp_path, setting, plan, False, words)      # no label; a clock, an hour bar: another form's words are not this rule's

def test_no_top_line_puts_the_count_at_its_own_place_from_frame_one(tmp_path, setting):
    lab = _labels(_lines(tmp_path, setting, dict(D_PLAN, promise={"text": ""}))); assert lab[0][:2] == (0.0, 8.0) and lab[0][2] == lab[1][2] and len(lab) == 2

def test_no_room_under_the_top_line_leaves_the_count_where_it_was(tmp_path, setting, monkeypatch):
    monkeypatch.setattr(AB, "TYPE_TOP", (0.02, 0.20))                                              # the band without words starts higher than the count would end
    assert _lines(tmp_path, setting, D_PLAN, True) == _lines(tmp_path, setting, D_PLAN, False)     # words never enter it: the count waits, as before
