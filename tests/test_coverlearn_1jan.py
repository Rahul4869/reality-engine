"""1 Jan 2027: a cover that reads at thumb size, is judged for light, business and darkness without ever holding a film, and learns from our own click rate. Offline, made-up stories only."""
import datetime as dt, json, os
import pytest
from PIL import Image, ImageDraw
from tests.test_daytwo_27dec import _fake_media, _plant_film
from tests.test_loudcover_27dec import loud_image, script
from whatifs import clickrules as CK, core, daytwo as DT, loudcover as LC, models as M

NOW = core.now_utc()
FINE = {"childish": "no", "calm": "yes", "reacts": "yes", "click": "8", "realistic": "no", "fingers": "yes", "words": "", "only_words": "yes", "first": "", "feel": "awe", "elsewhere": "no", "mark": "no", "tells": "yes", "seen": "x", "gore": "no", "ugly": "no", "indecent": "no", "hero": "yes", "lit": "yes"}


def sheet(path, how="good"):
    im = Image.new("RGB", (1280, 720), (190, 60, 190)); d = ImageDraw.Draw(im)
    if how == "crowd":
        for x in range(0, 1280, 32):
            for y in range(0, 520, 32): d.rectangle((x, y, x + 15, y + 15), fill=(255, 250, 200)); d.rectangle((x + 16, y + 16, x + 31, y + 31), fill=(40, 0, 80))
    if how == "dark": d.rectangle((520, 0, 1280, 720), fill=(6, 4, 14)); d.rectangle((0, 0, 520, 720), fill=(250, 120, 190))
    d.ellipse((180, 200, 420, 460), fill=(255, 220, 150)); im.save(path, quality=95); return str(path)


def cand(tmp_path, n, how="good", line=None, faults=(), pull=8.0, **idea):
    f = sheet(tmp_path / f"loud{n}.jpg", how); return {"n": n, "path": f, "part": f"loudcover{n}", "faults": list(faults), "facts": {"pull": pull}, "idea": {"moment": f"deed {n}", "thing_giant": f"thing {n}", "hero": "stands", "others": "stare", "situation": f"deed {n}", "word": "", "from_line": n if line is None else line, "at_s": 5.0 * n, **idea}}


def look(monkeypatch, *said):
    asked = []; monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, episode=None, **k: asked.append(prompt) or {"covers": [{"n": i + 1, **FINE, **x} for i, x in enumerate(said)]}); return asked


# ------------------------------------------------------------------ the words of the order
def test_the_order_keeps_three_things_sharp_and_the_ground_coloured():
    t = LC.TEMPLATE; assert "AT MOST THREE THINGS are sharp" in t and "never black" in t and "dark rich background" not in t
    assert "one calm empty stretch of sky behind the words" in LC.BUILD and "a quarter of the head's width" in LC.OURS and "different heights" in LC.OURS and "ONE clear, lit colour" in LC.OURS
    w = LC.BUILDS["WISH"] + LC.RULE_C["WISH"]; assert "delighted" not in w and "almost bored" in w and "one corner of the mouth up" in w and "cannot believe it" in w
    idea = {"situation": "a kettle sings", "hero": "stands calm", "others": "a cat stares", "place": "a kitchen", "word": "it sings", "from_line": 0}
    for paper in ({}, {"tell_kind": "WISH"}, {"tell_kind": "DANGER"}, {"tell_kind": "LOVE"}):
        s = dict(script(), paper={**script()["paper"], **paper}); said = LC.order(idea, s); assert said.count("calm empty stretch") == 1 and "{" not in said and "calm empty stretch" not in LC.order(dict(idea, word=""), s).replace(LC.BUILD.split("{OTHERS}")[1][:60], "") and said.isascii()


# ------------------------------------------------------------------ notes, never a stop
def test_a_crowd_is_busy_and_a_black_ground_is_dark(tmp_path):
    codes = lambda how: {c for c, _ in LC.measure(sheet(tmp_path / f"{how}.jpg", how))[0]}
    assert "busy" in codes("crowd") and "dark" in codes("dark") and not codes("good") & {"busy", "dark"} and {"busy", "dark", "lit", "alike"} <= set(LC.NOTED)
    facts = LC.measure(sheet(tmp_path / "c.jpg", "crowd"))[1]; assert facts["busy"] > 21.0 and facts["dark"] < 40


def test_an_unlit_hero_is_a_fault_only_where_the_look_says_no(tmp_path, monkeypatch):
    a, b, c = (cand(tmp_path, n) for n in (1, 2, 3)); asked = look(monkeypatch, {"lit": "no"}, {"lit": "yes"}, {"lit": None}); LC._vision([a, b, c], str(tmp_path), {"id": "F"}, "s.jpg", script())
    assert [x for x, _ in a["faults"]] == ["lit"] and not b["faults"] and not c["faults"] and "head AND" in asked[0] and '"lit"' in asked[0]


def test_a_colour_that_stands_twice_is_no_fault_while_the_word_is_read_first(tmp_path, monkeypatch):
    a, b = cand(tmp_path, 1, word="it sings", key="sings"), cand(tmp_path, 2, word="it sings", key="sings")
    look(monkeypatch, {"words": "it sings", "first": "sings", "elsewhere": "yes"}, {"words": "it sings", "first": "it", "elsewhere": "no"}); LC._vision([a, b], str(tmp_path), {"id": "F"}, "s.jpg", script())
    assert not a["faults"] and [x for x, _ in b["faults"]] == ["accent"]


def test_none_of_the_notes_holds_a_film_and_a_better_picture_with_a_note_goes_first(tmp_path):
    x = [cand(tmp_path, 1, faults=[("dark", "d")], pull=9.0), cand(tmp_path, 2, faults=[("busy", "b")], pull=6.0)]
    assert LC._two(x) and len(LC.pick(x, str(tmp_path), "F1")) == 2 and CK.row("F1")["loud_chosen"] == [1, 2]
    assert len(LC.pick([cand(tmp_path, 1, faults=[("lit", "l")]), cand(tmp_path, 2, faults=[("lit", "l"), ("dark", "d")])], str(tmp_path), "F2")) == 2


@pytest.fixture
def bought(monkeypatch):
    """LC.make with every idea at hand: what is bought, and what each picture is said to be."""
    def go(tmp_path, faults, again=()):
        got = []; faults, again = dict(faults), dict(again); ideas = [cand(tmp_path, n)["idea"] for n in range(1, 6)]
        monkeypatch.setattr(LC, "_ref", lambda *a: "ref.png"); monkeypatch.setattr(LC, "ideas", lambda *a: ideas)
        def buy(p, s, wd, ref, n, idea, part, fname, fault="", **k): got.append((part, fault)); return cand(tmp_path, n, faults=[(c, c) for c in (again if fault else faults).get(n, ())]) | {"part": part}, False
        monkeypatch.setattr(LC, "_buy_one", buy); monkeypatch.setattr(LC, "_vision", lambda *a, **k: True)
        core.set_setting("PICTURE_HALF_PRICE_ON", "FALSE"); p = {"id": "SCB", "title": "What If You Held The Kettle", "loud_ideas": ideas, "flags": {}}
        return got, LC.make(p, script(), str(tmp_path / "wd"), "ref.png")
    return go


def test_dark_and_busy_alone_buy_nothing_and_are_named_in_the_try_that_is_bought(tmp_path, bought):
    got, _ = bought(tmp_path, {1: ["dark"], 2: ["busy"], 3: ["dark"]}); assert [g[0] for g in got] == ["loudcover1", "loudcover2", "loudcover3"]
    got, _ = bought(tmp_path, {1: ["fingers", "dark"], **{n: ["fingers"] for n in (2, 3, 4, 5)}}); assert ("loudcover1b", "fingers; dark") in got


def test_an_unlit_hero_is_painted_again_once_a_film_and_no_more_is_tried_than_before(tmp_path, bought):
    got, _ = bought(tmp_path, {1: ["lit"], 2: ["lit"], 3: ["lit"]}); assert [g[0] for g in got] == ["loudcover1", "loudcover2", "loudcover3", "loudcover1b"] and LC.RETRY_MOST == 2
    got, out = bought(tmp_path, {1: ["lit"], 2: ["lit"], 3: ["lit"]}, {1: ["fingers"]}); assert out[0]["part"] == "loudcover1" and LC._colour_only(out[0])      # the better of the two stays


# ------------------------------------------------------------------ learning from our own clicks
def planted(n=7, shown=1500):
    for i in range(n):
        fid = f"SCF{i}"; pub = NOW - dt.timedelta(days=40 - i); _plant_film(fid, pub, reach_days=[(1, shown if i % 2 else 300, .04 + i / 1000), (2, 100, .04)])
        CK.note(fid, loud_covers=[{"moment": f"deed of film {i}", "word": f"word{i}", "colour": "acid green"}, {"moment": "other"}])
    CK.note("SCNEW", loud_covers=[{"moment": "not public"}])


def test_the_next_order_holds_our_last_six_covers_with_a_rate_only_from_a_thousand_showings(monkeypatch):
    planted(); got = LC.our_covers(6, "SCNOW"); assert [g["moment"] for g in got] == [f"deed of film {i}" for i in (6, 5, 4, 3, 2, 1)] and [g["rate"] is not None for g in got] == [False, True, False, True, False, True]
    assert got[1]["rate"] == pytest.approx((1500 * .045 + 100 * .04) / 1600)
    asked = []; monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": []}); LC.ideas({"id": "SCNOW", "title": "What If You Held The Kettle"}, script())
    assert all(f"deed of film {i}" in asked[0] for i in range(1, 7)) and "deed of film 0" not in asked[0] and "4.5 of 100" in asked[0] and "acid green" in asked[0] and asked[0].count(" of 100") == 3 and "never a rule" in asked[0]


def test_a_cover_that_was_changed_keeps_only_the_clicks_of_its_own_days():
    pub = NOW - dt.timedelta(days=20); _plant_film("SCF", pub, reach_days=[(1, 2000, .02), (6, 2000, .10)]); CK.note("SCF", loud_covers=[{"moment": "a"}, {"moment": "b"}], changes=[{"at": core.iso(pub + dt.timedelta(days=4)), "to": "B"}])
    assert LC.our_covers(6)[0]["rate"] == pytest.approx(.02)


def test_no_old_film_changes_no_word_and_a_sheet_that_cannot_be_read_stops_nothing(tmp_path, monkeypatch):
    asked = look(monkeypatch, {}); LC._vision([cand(tmp_path, 1)], str(tmp_path), {"id": "F"}, "s.jpg", script()); assert "alike" not in asked[0] and LC.our_covers(6) == []
    monkeypatch.setattr(CK, "_rows", lambda: 1 / 0); assert LC.our_covers(6) == []


def test_the_look_sees_our_last_five_and_a_twin_is_a_note(tmp_path, monkeypatch):
    planted(); asked = look(monkeypatch, {"alike": 2}, {"alike": 0}); a, b = cand(tmp_path, 1), cand(tmp_path, 2); LC._vision([a, b], str(tmp_path), {"id": "F"}, "s.jpg", script())
    assert all(f"deed of film {i}" in asked[0] for i in (2, 3, 4, 5, 6)) and "deed of film 1" not in asked[0] and [x for x, _ in a["faults"]] == ["alike"] and "deed of film 5" in a["faults"][0][1] and not b["faults"] and LC._two([a, b])


# ------------------------------------------------------------------ the third picture
def test_a_passing_third_picture_is_kept_for_day_two_and_none_is_bought_for_it(tmp_path):
    assert len(LC.pick([cand(tmp_path, n, pull=9.0 - n) for n in (1, 2, 3)], str(tmp_path), "F3")) == 2
    assert os.path.isfile(tmp_path / "cover3.jpg") and CK.row("F3")["cover3"]["n"] == 3 and LC.third(str(tmp_path)) == [str(tmp_path / "cover3.jpg")]
    from whatifs import comicfilm as CF; assert CF._third(str(tmp_path)) == LC.third(str(tmp_path))      # stored beside the two
    LC.pick([cand(tmp_path, 1), cand(tmp_path, 2), cand(tmp_path, 3, faults=[("fingers", "f")])], str(tmp_path), "F3"); assert LC.third(str(tmp_path)) == [] and not CK.row("F3")["cover3"]


def third_ready(monkeypatch):
    calls = _fake_media(monkeypatch); from whatifs import setfilm as SF; was = SF._back
    monkeypatch.setattr(SF, "_back", lambda p, wd, *w: [open(os.path.join(wd, "cover3.jpg"), "wb").write(b"c"), was(p, wd, *w)][1]); return calls


def test_day_two_puts_up_the_third_where_the_second_was_already_there_and_never_twice(monkeypatch):
    calls = third_ready(monkeypatch); at = NOW - dt.timedelta(days=5); fid, yt = _plant_film("SCT", NOW - dt.timedelta(days=9), swap_step={"step": "done"}, cc_changes=[{"at": core.iso(at), "to": "B"}])
    CK.note(fid, loud_covers=[{"moment": "one"}, {"moment": "two"}], cover3={"n": 3, "moment": "three"}); row = next(r for r in core.store().rows("Specials") if r["id"] == fid); cc = CK.row(fid)
    assert DT._next_cover(cc, {}) == "cover3.jpg"; ch, rec = DT._change(fid, yt, row, cc, {}, "cover", "b", {"impressions": 500, "ctr": .01}, 2, NOW)
    assert (ch["old_cover"], ch["new_cover"]) == ("cover2.jpg", "cover3.jpg") and calls["thumbs"] == [(yt, "cover3.jpg")] and DT._moments(CK.row(fid), ch) == ("two", "three")
    assert DT._next_cover(CK.row(fid), {"change": ch}) == "" and DT._put_back(fid, yt, ch) and calls["thumbs"][-1] == (yt, "cover2.jpg")


def test_the_second_comes_before_the_third_and_youtubes_own_test_leaves_none():
    assert DT._next_cover({"cover3": {"n": 3}}, {}) == "cover2.jpg" and DT._next_cover({}, {}) == "cover2.jpg" and DT._next_cover({"changes": [{"at": core.iso(NOW), "to": "B"}]}, {}) == ""
    assert DT._next_cover({"cover3": {"n": 3}, "own_test": True, "swap": {"step": "done", "kept": "YouTube's own test"}}, {}) == ""
