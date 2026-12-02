"""v12 V5 step 11 (miss 275): a film's pictures against the last ten films of its kind - the fingerprint (whatifs/lookalike.py), the two checks
`look_variety` (a long video) and `short_variety` (a Short), their switches and their place in the aspect map.
Names after RUL-J2 (N\\RULING_J2.md): DRAWN-b's `contract._look`, `p_short_look` and the row `short_look` (the look bar, D13) are not touched here.
Frames are small arrays made from a seeded generator in the test: no ffmpeg, no clock."""
import inspect, os
import numpy as np
import pytest
from whatifs import core, contract as CON, aspects as ASP, lookalike as LIKE, motion as MOT
from whatifs.org import rnd as RND, registry as REG, levers as LV

LONG_ON_A = "EP202612010001"
LONG_ON_B = "EP202612010002"


@pytest.fixture(autouse=True)
def _guard_on():
    core.set_setting("LOOK_GUARD_ON", "TRUE")          # the older tests run with it off (tests/conftest.py OLD_OBS); this file is its own test


def _frame(seed): return np.random.RandomState(seed).randint(0, 256, (64, 64)).astype(np.uint8)
def _sig(seeds): return LIKE.sig_of([_frame(s) for s in seeds])
def _rows(): return core.store().rows("Look_Fingerprints")


def _real(monkeypatch, sigs):
    """Real mode for the check (the fake pictures are not judged) and a `signature` that answers from the table instead of reading a file."""
    monkeypatch.setattr(core, "FAKE", False)
    monkeypatch.setattr(LIKE, "signature", lambda path: sigs[os.path.basename(str(path))])


def test_the_same_frames_are_fully_alike_and_different_frames_are_not():
    a, same, other = _sig(range(0, 10)), _sig(range(0, 10)), _sig(range(100, 110))
    assert len(a) == 10 and LIKE.alike(a, same) == 1.0 and LIKE.alike(a, other) == 0.0
    x = a[0]
    assert LIKE.NEAR == 6 and LIKE.alike([x], [x ^ 0b111111]) == 1.0 and LIKE.alike([x], [x ^ 0b1111111]) == 0.0          # 6 bits apart: near-copies; 7: not
    assert LIKE.alike([], a) == 0.0 and LIKE.alike(a, []) == 0.0
    assert LIKE.alike(a + other, same) == 0.5          # the share of a's pictures that are near-copies of SOME picture of b
    g = _frame(5) // 2
    assert LIKE.frame_hash(g) == LIKE.frame_hash(g + 100)          # the whole picture lighter: the same hash
    big = np.random.RandomState(6).randint(0, 256, (67, 70)).astype(np.uint8)
    assert LIKE.frame_hash(big) == LIKE.frame_hash(big[:64, :64]) and 0 <= LIKE.frame_hash(big) < 2 ** 64          # cut to a multiple of 8 each way
    with pytest.raises(ValueError): LIKE.frame_hash(np.zeros((4, 64), np.uint8))          # nothing to fingerprint: it says so, it never answers 0
    assert LIKE.KEEP == 120 and len(LIKE.sig_of([_frame(s) for s in range(130)])) == 120 and LIKE.sig_of([]) == []


def test_a_shared_intro_of_a_fifth_of_the_film_is_not_a_hold(monkeypatch):
    core.set_setting("LOOK_HOLD_ON", "TRUE")
    film_a, film_b = _sig(range(0, 50)), _sig(list(range(0, 10)) + list(range(200, 240)))          # the first ten of B's fifty pictures are A's
    _real(monkeypatch, {"a.mp4": film_a, "b.mp4": film_b})
    assert CON._pictures_alike({"ep": LONG_ON_A}, "long", "a.mp4") == (CON.PASS, "at most 0% of its pictures resemble one of the last ten (none yet)")
    s, why = CON._pictures_alike({"ep": LONG_ON_B}, "long", "b.mp4")
    assert s == CON.PASS and why == f"at most 20% of its pictures resemble one of the last ten ({LONG_ON_A})", why


def test_a_film_whose_pictures_are_mostly_an_earlier_films_is_held(monkeypatch):
    core.set_setting("LOOK_HOLD_ON", "TRUE")
    film_a = _sig(range(0, 50))
    _real(monkeypatch, {"a.mp4": film_a, "b.mp4": _sig(list(range(0, 40)) + list(range(300, 310))), "c.mp4": _sig(list(range(0, 30)) + list(range(400, 420))),
                        "d.mp4": _sig(list(range(0, 31)) + list(range(500, 519))), "e.mp4": _sig(list(range(0, 40)) + list(range(600, 610)))})
    CON.p_look_variety({"ep": LONG_ON_A, "master": "a.mp4"})
    s, why = CON.p_look_variety({"ep": LONG_ON_B, "master": "b.mp4"})
    assert s == CON.FAIL and why == f"80% of its pictures are near-copies of {LONG_ON_A}'s (limit 60%)", why
    s, why = CON.p_look_variety({"ep": "EP202612010003", "master": "c.mp4"})          # exactly the limit: not over it
    assert s == CON.PASS and why.startswith("at most 60% of its pictures resemble"), why
    s, why = CON.p_look_variety({"ep": "EP202612010004", "master": "d.mp4"})          # 62%: over it
    assert s == CON.FAIL and "62% of its pictures are near-copies of " in why and why.endswith("(limit 60%)"), why
    core.set_setting("LOOK_SIMILAR_MAX", "0.9"); assert CON.p_look_variety({"ep": "EP202612010005", "master": "e.mp4"})[0] == CON.PASS          # 80% is over the limit of 60% and under one of 90%: the limit is a cell


def test_a_film_is_never_compared_with_its_own_earlier_render(monkeypatch):
    core.set_setting("LOOK_HOLD_ON", "TRUE")
    film = _sig(range(0, 40))
    _real(monkeypatch, {"first.mp4": film, "again.mp4": film})
    assert CON._pictures_alike({"ep": LONG_ON_A}, "long", "first.mp4")[0] == CON.PASS
    assert CON._pictures_alike({"ep": LONG_ON_A}, "long", "again.mp4") == (CON.PASS, "at most 0% of its pictures resemble one of the last ten (none yet)")          # made again under its own id
    assert [r["episode_id"] for r in _rows()] == [LONG_ON_A]          # one row for the film: replaced, never doubled
    s, why = CON._pictures_alike({"ep": LONG_ON_B}, "long", "again.mp4")          # the same pictures under another id ARE the same video twice
    assert s == CON.FAIL and why == f"100% of its pictures are near-copies of {LONG_ON_A}'s (limit 60%)", why


def test_a_short_is_compared_with_shorts_only(monkeypatch, tmp_path):
    core.set_setting("LOOK_HOLD_ON", "TRUE")
    film = _sig(range(0, 40))
    _real(monkeypatch, {"long.mp4": film, "s1.mp4": film, "s2.mp4": film})
    monkeypatch.setattr(MOT, "on", lambda: True)
    CON.p_look_variety({"ep": LONG_ON_A, "master": "long.mp4"})
    def short(ep, name):
        (tmp_path / name).write_bytes(b"x"); return CON.p_short_variety({"ep": ep, "short_file": {"path": str(tmp_path / name)}})
    assert short("SH202612010001", "s1.mp4") == (CON.PASS, "at most 0% of its pictures resemble one of the last ten (none yet)")          # the long film is not one of the last ten Shorts
    s, why = short("SH202612010002", "s2.mp4")          # a second Short with the same pictures
    assert s == CON.FAIL and why == "100% of its pictures are near-copies of SH202612010001's (limit 60%)", why
    assert [(r["episode_id"], r["kind"]) for r in _rows()] == [(LONG_ON_A, "long"), ("SH202612010001", "short"), ("SH202612010002", "short")]
    s, why = CON.p_look_variety({"ep": LONG_ON_B, "master": "s1.mp4"})          # and a long film is compared with long films only
    assert s == CON.FAIL and why == f"100% of its pictures are near-copies of {LONG_ON_A}'s (limit 60%)", why
    monkeypatch.setattr(MOT, "on", lambda: False); assert short("SH202612010003", "s3.mp4")[0] == CON.NA          # the Short's file gate off: not applicable, as for the other Short checks
    monkeypatch.setattr(MOT, "on", lambda: True)
    assert CON.p_short_variety({"ep": "SH202612010004", "short_file": {}})[0] == CON.FAIL          # no finished Short at the gate of its file: held, never passed


def test_a_guard_that_could_not_look_holds_the_film(monkeypatch):
    monkeypatch.setattr(core, "FAKE", False)
    def boom(path): raise RuntimeError("ffmpeg gave no picture")
    monkeypatch.setattr(LIKE, "signature", boom)
    assert CON._pictures_alike({"ep": LONG_ON_A}, "long", "x.mp4") == (CON.FAIL, "the look guard did not run (ffmpeg gave no picture)")
    monkeypatch.setattr(LIKE, "signature", lambda path: _sig(range(5)))
    st = core.store()
    def unreadable(tab): raise RuntimeError("Sheets 500: the tab could not be read")
    monkeypatch.setattr(st, "rows", unreadable)          # step 10's lesson: an unreadable tab is never answered as an empty one
    s, why = CON._pictures_alike({"ep": LONG_ON_A}, "long", "x.mp4")
    assert s == CON.FAIL and why == "the look guard did not run (Sheets 500: the tab could not be read)", why
    with pytest.raises(RuntimeError): LIKE.check(_sig(range(5)), LONG_ON_A, "long", st)          # the check itself catches nothing
    monkeypatch.undo(); monkeypatch.setattr(core, "FAKE", False)
    s, why = CON.p_look_variety({"ep": LONG_ON_A, "master": ""})          # no finished film to look at: the real reader raises, the film is held
    assert s == CON.FAIL and why.startswith("the look guard did not run ("), why
    assert _rows() == []


def test_every_film_leaves_its_fingerprint(monkeypatch):
    film_a, film_b, film_s = _sig(range(0, 30)), _sig(range(60, 90)), _sig(range(120, 150))
    _real(monkeypatch, {"a.mp4": film_a, "b.mp4": film_b, "s.mp4": film_s})          # LOOK_HOLD_ON stays FALSE: it is stored whatever the answer
    for ep, kind, path in ((LONG_ON_A, "long", "a.mp4"), ("SH202612010001", "short", "s.mp4"), (LONG_ON_B, "long", "b.mp4")): CON._pictures_alike({"ep": ep}, kind, path)
    rows = _rows()
    assert core.TABS["Look_Fingerprints"] == ["ts", "episode_id", "kind", "sig"] and [(r["episode_id"], r["kind"]) for r in rows] == [(LONG_ON_A, "long"), ("SH202612010001", "short"), (LONG_ON_B, "long")]
    assert all(r["ts"] for r in rows) and [[int(h, 16) for h in r["sig"].split(",")] for r in rows] == [film_a, film_s, film_b]          # the hashes as hex joined by commas
    core.set_setting("LOOK_GUARD_ON", "FALSE")
    assert CON._pictures_alike({"ep": "EP202612010009"}, "long", "a.mp4") == (CON.NA, "the look guard is switched off (LOOK_GUARD_ON)") and len(_rows()) == 3          # not compared, not stored


def test_fake_pictures_are_not_judged_and_the_words_say_so(monkeypatch):
    assert core.FAKE          # the whole suite runs in fake mode
    def never(path): raise AssertionError("the fake pictures were read")
    monkeypatch.setattr(LIKE, "signature", never)
    na = (CON.NA, "fake pictures: the look is judged on real films")
    assert CON._pictures_alike({"ep": LONG_ON_A}, "long", "x.mp4") == na and CON.p_look_variety({"ep": LONG_ON_A, "master": "x.mp4"}) == na and _rows() == []
    core.set_setting("LOOK_GUARD_ON", "FALSE")          # the switch is asked first
    assert CON._pictures_alike({"ep": LONG_ON_A}, "long", "x.mp4") == (CON.NA, "the look guard is switched off (LOOK_GUARD_ON)")


def test_before_the_pairs_are_measured_the_share_is_said_and_nothing_is_held(monkeypatch):
    assert core.DEFAULTS["LOOK_GUARD_ON"][0] == "TRUE" and core.DEFAULTS["LOOK_HOLD_ON"][0] == "FALSE" and core.DEFAULTS["LOOK_SIMILAR_MAX"][0] == "0.6"
    assert not core.S("LOOK_HOLD_ON", bool) and core.S("LOOK_SIMILAR_MAX", float) == 0.6
    _real(monkeypatch, {"a.mp4": _sig(range(0, 50)), "b.mp4": _sig(list(range(0, 40)) + list(range(300, 310)))})
    CON._pictures_alike({"ep": LONG_ON_A}, "long", "a.mp4")
    s, why = CON._pictures_alike({"ep": LONG_ON_B}, "long", "b.mp4")
    assert s == CON.PASS and why == f"MEASURED, NOT HELD: 80% of its pictures are near-copies of {LONG_ON_A}'s (the limit is set from real films first)", why
    assert [r["episode_id"] for r in _rows()] == [LONG_ON_A, LONG_ON_B]          # the share is measured and stored all the same
    core.set_setting("LOOK_HOLD_ON", "TRUE"); assert CON._pictures_alike({"ep": LONG_ON_B}, "long", "b.mp4")[0] == CON.FAIL          # the switch of the hold


def test_the_two_checks_sit_on_the_variety_row_and_are_promises_about_the_show():
    stage = {f[0]: f[1] for f in CON.FEATURES}; ids = [f[0] for f in CON.FEATURES]
    assert stage["look_variety"] == "final" and stage["short_variety"] == "short_file" and len(stage) == len(ids)
    assert ids.index("look_variety") == ids.index("aliveness") + 1 and ids.index("short_variety") == ids.index("short_sound") + 1 and ids[ids.index("short_variety") + 1] == "short_look"
    a24 = next(a for a in ASP.ASPECTS if a["id"] == "A24")
    assert a24["name"] == "variety across uploads" and {"look_variety", "short_variety"} <= set(a24["checks"]) and ASP.issues() == [] and not {"look_variety", "short_variety"} & set(ASP.unplaced())
    assert all(k not in RND.ORG_CHECKS and k in RND.metrics() for k in ("look_variety", "short_variety")) and len(stage) - len(RND.ORG_CHECKS) == RND.SHOW_CHECKS          # promises about the show
    assert REG.CHECK_OWNER["look_variety"] == "D6" and REG.CHECK_OWNER["short_variety"] == "D6" and REG.check_owner("short_variety") == "D6"
    lv = LV.LEVERS["LOOK_SIMILAR_MAX"]
    assert (lv["kind"], lv["lo"], lv["hi"], lv["step"], lv["owner"], lv["checks"]) == ("float", 0.3, 0.95, 0.1, "up", ("look_variety",)) and "LOOK_SIMILAR_MAX" in REG.DEPTS["D6"]["levers"]
    assert LV.issues() == [] and REG.data_issues() == []
    # DRAWN-b's look bar is untouched by the names of this step (RUL-J2): its one-argument `_look`, its Short check and its row stay where they were
    assert list(inspect.signature(CON._look).parameters) == ["ctx"] and list(inspect.signature(CON._pictures_alike).parameters) == ["ctx", "kind", "path"]
    assert ids.count("short_look") == 1 and ids.count("look_bar") == 1 and stage["short_look"] == "short_file" and REG.CHECK_OWNER["short_look"] == "D13" and REG.CHECK_OWNER["look_bar"] == "D13"


def test_a_long_film_is_fingerprinted_over_its_whole_length():
    """RUL-GJ J2-1: at most KEEP pictures, spread evenly over the WHOLE film - never only its first minutes (at 0.5 a second the first 120 are 4 minutes of 8 or 9)."""
    earlier = _sig(range(1000, 1120))          # an earlier film of 120 pictures
    film = _sig(list(range(0, 120)) + [1000 + i % 120 for i in range(180)])          # 300 pictures: the first 120 its own, the last 180 the earlier film's
    assert len(film) == LIKE.KEEP == 120
    assert film[0] == LIKE.frame_hash(_frame(0)) and film[-1] == LIKE.frame_hash(_frame(1000 + (297 - 120) % 120)) == earlier[57]          # picture (i * 300) // 120 for i in 0..119: the first, and picture 297 = the earlier film's 58th
    assert LIKE.alike(film, earlier) > 0.5          # 72 of the 120 are the earlier film's (0.0 when only the first 120 were kept)
    assert LIKE.sig_of([_frame(s) for s in range(120)]) == _sig(range(0, 120)) and LIKE.sig_of([_frame(s) for s in range(7)]) == _sig(range(7))          # a film of KEEP pictures or fewer keeps every one


def test_the_look_guard_is_d6s_module_and_protected():
    """RUL-GJ J2-3: the two checks lookalike.py decides are D6's, so a problem memo reaches the module through D6's wraps; it guards quality (it holds a film with LOOK_HOLD_ON), so a repair never merges it alone."""
    from tools import repair as RP
    assert "whatifs/lookalike.py" in REG.DEPTS["D6"]["wraps"] and isinstance(RP.PROTECTED, tuple) and "whatifs/lookalike.py" in RP.PROTECTED
    assert REG.data_issues() == []
