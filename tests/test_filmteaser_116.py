"""JOB 116 A: the end of a Short out of a film gives a reason, never a label (whatifs/filmteaser.py). Offline, WI_FAKE=1, the invented film of tests/test_filmteaser_1jan.py."""
import json, re

import pytest
from whatifs import core, filmteaser as FT
from tests.test_filmteaser_1jan import LID, NOW, film, short

ASKED = {0: "The kettle wakes up.", 3: "Then the kettle sits.", 5: "Then the kettle sits again."}      # no narrator line opens up: the look's own question stands in letters
TITLE = "What if your kettle could fly?"


def go(p=None, line="Who pays for the kettle's table?", pick=None, then="", made=(), says=None):
    script, voice = film(says=ASKED if says is None else says); p = p or short()
    t = FT.plan(LID, {"made": list(made)}, p, {"id": LID, "title": TITLE, "yt_id": "v"}, script, voice, "/x", 27.6, now=NOW, keep=lambda: None,
                ask=lambda role, system, prompt: {"pick": pick, "line": line, "then": then}, moves=lambda *a: 9.0, status="public")
    return t, p


def said(p=None, then="", says=None):
    """A teaser whose narrator line 3 is spoken."""
    from tests.test_filmteaser_1jan import SAYS
    return go(p, line="", pick=0, then=then, says=SAYS if says is None else says)


def words(row): return " ".join(re.sub(r"\{[^}]*\}", "", re.sub(r"\{\\p1\}.*?\{\\p0\}", "", row[2])).replace("\\N", " ").split())
def px(row): return int(re.search(r"\\fs(\d+)", row[2])[1])
def end_of(p): return re.search(r";tease_end=(\w*)", FT.turns(p))[1]


@pytest.fixture
def yt_only(setting):
    """A Short that goes to YouTube alone, its film public, its Related video set by hand."""
    for k, v in (("SCENE_TEASER_ON", "TRUE"), ("SCENE_TEASER_S", "4"), ("META_ON", "FALSE"), ("RELATED_LINK_SURE", "TRUE"), ("CHANNEL_NAME", "Far Kettles")): setting(k, v)


# ------------------------------------------------------------------ 1. no label: the question to the last picture, a pointer with a drawn arrow under it
def test_no_label_the_question_stands_to_the_last_picture_and_a_pointer_with_a_drawn_arrow_stands_under_it(yt_only):
    t, p = go(); rows = FT.small(p); every = " ".join(r[2] for r in rows).upper()
    assert "FULL FILM" not in every and "FAR KETTLES" not in every and "YOUTUBE" not in every
    q, ptr = rows
    assert words(q) == "WHO PAYS FOR THE KETTLE'S TABLE?" and q[0] == t["at"] and q[1] == pytest.approx(t["at"] + t["s"])      # the question stands to the last picture
    assert words(ptr) in FT.POINTERS.values() and (ptr[0], ptr[1]) == (q[0], q[1]) and px(ptr) < px(q) and ptr[4] > q[4]      # under it, smaller
    assert re.search(r"\{\\p1\}m [0-9 ml]+\{\\p0\}", ptr[2]) and ptr[2].isascii() and "\\1c" not in ptr[2]      # a drawn shape in the letters' own colour, no symbol of a font


def test_the_two_pointers_take_turns(yt_only):
    seen = []
    for k in range(4):
        _t, p = go(short(12, 18, f"SH{k}")); seen.append(end_of(p))
        core.store().append("Specials", [{"id": f"SH{k}", "kind": "short", "ts": f"2027-01-01T0{k}:00:00Z", "turns": f"story_scene_of={LID};story_scene={k}" + FT.turns(p)}])
    assert seen in (["p1", "p2", "p1", "p2"], ["p2", "p1", "p2", "p1"]), seen


def test_a_spoken_line_and_nothing_in_letters_leaves_the_pointer_alone(yt_only):
    _t, p = said(); rows = FT.small(p)
    assert len(rows) == 1 and words(rows[0]) in FT.POINTERS.values() and "FULL FILM" not in rows[0][2]


# ------------------------------------------------------------------ 2. a spoken line: what happens next, in capitals, over the pointer
def test_a_spoken_line_gets_what_happens_next_in_capitals_over_the_pointer(yt_only):
    t, p = said(then="The cat pours tea."); rows = FT.small(p)
    assert t["line"] is not None and t["then"] == "THE CAT POURS TEA." and len(rows) == 2
    big, ptr = rows
    assert words(big) == "THE CAT POURS TEA." and words(ptr) in FT.POINTERS.values() and ptr[4] > big[4] and big[1] == ptr[1] == pytest.approx(t["at"] + t["s"])
    assert '"then"' in FT.LOOK_SYS and "THEN THE DRAWING MOVED." in FT.LOOK_SYS      # the look is asked for it, with the invented example


@pytest.mark.parametrize("then, why", [("Then the dragon came.", "a thing the film does not have"), ("Then the kettle moves on the table.", "seven words"), ("Who moves the kettle?", "a question, no fact"),
    ("What if your kettle could fly", "the title"), ("The cat will", "this Short says it"), ("Then the silver spoon wins.", "only the film's last fifth has it"), ("Then the kettle bleeds blood.", "not safe for ads"), ("", "nothing"), (None, "nothing"), (5, "no words")])
def test_a_then_the_program_does_not_let_stand(then, why):
    from tests.test_filmteaser_1jan import SAYS
    script, voice = film(says={**SAYS, 9: "The kettle bleeds blood on the table.", 27: "The silver spoon wins the kettle."})
    assert FT.then_of(then, script, voice, short(), TITLE) == "", why
    assert FT.then_of("The cat pours tea.", script, voice, short(), TITLE) == "THE CAT POURS TEA."


def test_no_good_then_or_a_question_in_letters_leaves_no_then(yt_only):
    t, p = said(then="Then the dragon came."); assert t["then"] == "" and len(FT.small(p)) == 1      # the pointer alone
    t, p = go(then="The cat pours tea."); assert t["ask"] and not t.get("then") and words(FT.small(p)[0]).endswith("?")      # a question stands: it stays to the last picture, no then


# ------------------------------------------------------------------ 3. the pointer is true or it is not there
def test_the_related_link_is_set_by_hand_so_a_cell_says_it_is_sure():
    v, note = core.DEFAULTS["RELATED_LINK_SURE"]
    assert v == "FALSE" and "Studio" in note and "by hand" in note


def test_no_sure_related_link_the_last_row_is_the_reason_to_subscribe(yt_only, setting):
    setting("RELATED_LINK_SURE", "FALSE")
    _t, p = said(then="The cat pours tea."); rows = FT.small(p)
    assert [words(r) for r in rows] == ["SUBSCRIBE. THE CAT POURS TEA."] and "\\p1" not in rows[0][2] and end_of(p) == "sub"
    _t, p = go(); rows = FT.small(p); assert [words(r) for r in rows] == ["WHO PAYS FOR THE KETTLE'S TABLE?"] and end_of(p) == ""      # the question alone, to the last picture
    _t, p = said(); assert FT.small(p) == [] and end_of(p) == ""      # no then: no bare ask


def test_while_meta_is_connected_youtube_keeps_its_pointer_and_one_file_for_all_carries_only_what_is_true_on_each(yt_only, setting):
    setting("META_ON", "TRUE")      # K85: Instagram and Facebook get a file of their own
    assert FT.places() == ("youtube", "instagram", "facebook")
    t, p = go(); assert end_of(p) in ("p1", "p2") and len(FT.small(p)) == 2
    p["tease"]["end"] = "all"; rows = FT.small(p)      # that file could not be made: one file goes everywhere (scenecut.for_meta)
    assert [words(r) for r in rows] == ["WHO PAYS FOR THE KETTLE'S TABLE?"] and rows[0][1] == pytest.approx(t["at"] + t["s"]) and end_of(p) == ""
    _t, p = said(then="The cat pours tea."); p["tease"]["end"] = "all"; assert [words(r) for r in FT.small(p)] == ["THE CAT POURS TEA."]      # no FOLLOW, no SUBSCRIBE: neither is true on all
    assert FT.last_row({"youtube"}, "THE CAT POURS TEA.") == "SUBSCRIBE." and FT.last_row({"instagram", "facebook"}, "THE CAT POURS TEA.") == "FOLLOW." and FT.last_row({"youtube", "instagram"}, "X.") == ""


def test_a_film_not_public_at_the_short_s_hour_has_no_pointer(yt_only):
    script, voice = film(); p = short()
    t = FT.plan(LID, {"made": []}, p, {"id": LID, "yt_id": "v"}, script, voice, "/x", 27.6, now=NOW, ask=lambda *a: {"pick": 0}, moves=lambda *a: 9.0, status="private")
    assert not t.get("way") and FT.small(p) == [] and FT.turns(p) == ""


# ------------------------------------------------------------------ 4. the turns keep which last row stood; the better pointer gets two turns of three, never all
def _read(n_each, went=(9, 3), subs=(1, 4)):
    """Specials rows and Lifetime rows of 2 x n_each shown Shorts, p1 and p2 by turns, each read at 1,000 views."""
    sp, life = [], []
    for k in range(2 * n_each):
        e = ("p1", "p2")[k % 2]; key = f"R{k:02d}"
        sp.append({"id": key, "kind": "short", "ts": f"2027-01-{1 + k // 24:02d}T{k % 24:02d}:00:00Z", "turns": f"story_scene_of=L;story_scene=1;tease=c;tease_at=30.00;tease_line=3;tease_ask=0;tease_end={e}"})
        life.append({"video_key": key, "kind": "short", "published": sp[-1]["ts"], "days": json.dumps([[0, 1000, 600, 20.0, 1, subs[k % 2]]]), "held": json.dumps({"went": went[k % 2]})})
    return sp, life


def test_the_row_keeps_which_last_row_stood(yt_only, setting):
    _t, p = go(); assert end_of(p) in ("p1", "p2")
    setting("RELATED_LINK_SURE", "FALSE"); _t, p = said(then="The cat pours tea."); assert FT.turns(p).endswith(";tease_end=sub")


def test_after_six_shorts_of_each_the_pointer_that_sends_more_on_gets_two_turns_of_three_never_all():
    sp, life = _read(6); got = []
    for k in range(9):
        e = FT.pointer_turn(sp, life); got.append(e)
        sp.append({"id": f"N{k}", "kind": "short", "ts": f"2027-02-01T{k:02d}:00:00Z", "turns": f"tease=c;tease_end={e}"})
    assert got.count("p1") == 6 and got.count("p2") == 3 and "p1p1p1" not in "".join(got), got      # p1 sent 9 of 1,000 on, p2 3: two of three, never all
    sp, life = _read(5); assert FT.pointer_turn(sp, life) == "p1" and FT.pointer_turn(sp[:-1], life) == "p2"      # five of each: still strictly by turns


def test_the_reading_says_per_last_row_who_went_on_and_who_subscribed(monkeypatch):
    sp, life = _read(6); core.store().append("Specials", sp)
    got = FT.end_reading(life)
    assert got["p1"]["went"] == pytest.approx(9.0) and got["p2"]["subs"] == pytest.approx(4.0) and got["p1"]["n"] == 6
    line = " ".join(FT.went_line(life)); assert "THE ANSWER IS ONE TAP DOWN" in line and "9.0 went on" in line and "4.0 subscribed" in line


# ------------------------------------------------------------------ 5. out of the apps' corner and bottom, read on a phone
CASES = {"question and pointer": dict(line="Who pays for the kettle's little table?"), "then and pointer": dict(then="The cat pours tea.", said=True), "pointer alone": dict(said=True),
         "subscribe": dict(then="The cat pours tea.", said=True, sure="FALSE")}


def _rows(setting, case):
    c = dict(CASES[case]); setting("RELATED_LINK_SURE", c.pop("sure", "TRUE"))
    _t, p = said(then=c.get("then", "")) if c.pop("said", False) else go(**c)
    rows = FT.small(p); assert rows, case
    return rows


def _frame(rows, path, W=1080, H=1920):
    """The rows as libass burns them on a grey picture of the Short's size, shown at W x H."""
    import subprocess
    import numpy as np
    from whatifs import scenecut as SC, shortab as AB
    SC.captions([], path, small=[(0.0, 1.0, *r[2:]) for r in rows])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=0x707070:s=1080x1920:d=0.1", "-vf", f"ass={path}:fontsdir={AB.fonts_dir()},scale={W}:{H}:flags=area",
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=120).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3)


@pytest.mark.parametrize("case", sorted(CASES))
def test_the_rows_stay_out_of_the_right_15_and_the_lowest_20_per_cent_and_are_read_at_360_by_640(yt_only, setting, tmp_path, case):
    import numpy as np
    from whatifs import shortab as AB
    rows = _rows(setting, case); big = _frame(rows, str(tmp_path / "r.ass")); ink = (big.min(2) >= 200) | (big.max(2) <= 60); ys, xs = np.where(ink)
    assert len(xs) and xs.max() < 0.85 * 1080 and ys.max() < 0.80 * 1920, (case, xs.max(), ys.max())      # the letters, their edge and the arrow
    prof = ink.any(1); bands, y = [], 0
    while y < len(prof):
        if prof[y]:
            a = y
            while y < len(prof) and prof[y]: y += 1
            bands.append((a, y))
        y += 1
    phone = _frame(rows, str(tmp_path / "r.ass"), 360, 640)
    assert len(bands) >= len(rows) and all(AB.text_height(phone, max(0, a // 3 - 2), b // 3 + 2) >= FT.READ_640 for a, b in bands), (case, bands)      # every row's capitals, measured at phone size


@pytest.mark.parametrize("case", sorted(CASES))
def test_with_the_letters_the_check_machines_measured_every_row_is_still_read_at_360_by_640(yt_only, setting, monkeypatch, case):
    from whatifs import shortab as AB
    real = AB.measure(1920); monkeypatch.setattr(AB, "measure", lambda H: dict(real, ratio=0.485))      # Anton as GitHub measured it (shortab.RATIO_SAFE's note): its capitals are lower per size than this machine's font
    for r in _rows(setting, case): assert 0.485 * px(r) / 3 >= FT.READ_640, (case, r[2][:40])
