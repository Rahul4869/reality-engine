"""The shelf (1 Jan 2027): our two covers among real ones of their own kind, on one board, and the better one goes up; a title taken by the day of upload; ONE change on day two, the other one three days later; the wake list.
Offline: a fake look, a fake painter, a fake channel; every film, name and title here is made up."""
import base64, datetime as dt, io, json, os, sys, types
import pytest
from PIL import Image
from whatifs import besidehit as BH, clickrules as CK, comicfilm as CF, core, daytwo as DT, loudcover as LC, models as M, storyrun as STR
from tests.test_daytwo_27dec import _fake_media, _plant_film, _special
from tests.test_loudcover_27dec import loud_image, paper, rig, script, valid_ideas      # noqa: F401 (rig: a fixture)

NOW = dt.datetime(2027, 6, 10, 12, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)
RED, BLUE, GREEN = (220, 30, 30), (30, 30, 220), (30, 200, 30)


# ------------------------------------------------------------------ 1. the shelf
def _covers(wd, one=RED, two=BLUE):
    out = []
    for k, c in enumerate((one, two), 1):
        f = os.path.join(str(wd), f"cover{k}.jpg"); Image.new("RGB", (1280, 720), c).save(f, quality=95); out.append(f)
    return out


def _ids(now=None, kind=""): return [v for v, _t in BH._shelf_rows(now, kind)]


def _colour(path):
    with Image.open(path) as im: px = im.convert("RGB").getpixel((640, 60))
    return max(zip(px, ("red", "green", "blue")))[1]


GREY = (120, 120, 120)


def _tiles(image, tall=False):
    """The colour name of each tile of a board, grey = somebody else's."""
    im = Image.open(io.BytesIO(base64.b64decode(image[1]))).convert("RGB"); size, across = (BH.TALL_TILE, 4) if tall else (BH.SHELF_TILE, 3); w, h = size[0] + BH.SHELF_GAP, size[1] + BH.SHELF_BAR
    assert abs(im.size[0] - 1080) <= 4, im.size      # a phone's width
    out = []
    for k in range(im.size[0] // (w - 20) * (im.size[1] // h)):
        px = im.getpixel((k % across * w + 100, k // across * h + 20))
        if min(px) < 250: out.append("grey" if max(px) - min(px) < 30 else max(zip(px, ("red", "green", "blue")))[1])
    return out


def _eye(taps, seen, plain=True):
    """A look at the one board: it finds our covers by their colour and taps each at the place `taps` says."""
    def ask(system, prompt, images, episode=None, **kw):
        lot = _tiles(images[0]); assert len(images) == 1 and f"{len(lot)} thumbnails" in prompt and "ours" not in prompt.lower()      # he is never told which are ours
        ours = [c for c in lot if c != "grey"]; seen.append(sorted(ours)); tap = [n for n, c in enumerate(lot, 1) if c == "grey"][:3]
        for c in sorted(ours, key=lambda c: taps.get(c, 9)):
            if c in taps: tap.insert(taps[c], lot.index(c) + 1)
        return {"tap": tap[:3], "seen": [{"n": n, "happens": "a hand lets go of a rope", "strong": "the calm one" if plain else "", "shocked": "the crowd" if plain else "nobody"} for n in range(1, len(lot) + 1)]}
    return ask


def _others(n=None, tall=False): return [(Image.new("RGB", BH.TALL_TILE if tall else BH.SHELF_TILE, GREY), f"What others made {k}") for k in range(n or BH.SHELF_N)]


@pytest.fixture
def board(monkeypatch, setting):
    setting("SHELF_ON", "TRUE")
    monkeypatch.setattr(BH, "shelf_others", lambda now=None, kind="", tall=False: _others(tall=tall))
    monkeypatch.setattr(CF, "_optional", lambda p, name, need, after, reserve=0.0: True)


def test_both_cells_ship_true():
    assert core.DEFAULTS["SHELF_ON"][0] == "TRUE" and core.DEFAULTS["WAKE_ON"][0] == "TRUE"


def test_the_better_cover_goes_up_and_its_row_says_so(board, tmp_path, monkeypatch):
    seen = []; monkeypatch.setattr(M, "ask_vision", _eye({"blue": 0}, seen))
    p = {"id": "SFSHELF", "title": "What If You Held A Rope"}; cv = _covers(tmp_path)
    CK.note("SFSHELF", loud_covers=[{"n": 1, "moment": "one", "at_s": 4.0}, {"n": 3, "moment": "two", "at_s": 8.0}], loud_chosen=[1, 3])
    assert LC.shelved(p, {}, str(tmp_path), cv) == cv and seen == [["blue", "red"]]      # both on one board: one look
    assert _colour(cv[0]) == "blue" and _colour(cv[1]) == "red"
    row = CK.row("SFSHELF"); assert [c["moment"] for c in row["loud_covers"]] == ["two", "one"] and row["loud_chosen"] == [3, 1] and row["shelf"]["swapped"] is True
    assert row["shelf"]["said"][0]["strong"] == "the calm one"


def test_the_first_stays_when_it_does_as_well_and_a_look_is_never_paid_twice(board, tmp_path, monkeypatch):
    seen = []; monkeypatch.setattr(M, "ask_vision", _eye({"red": 1, "blue": 2}, seen)); p = {"id": "SFEVEN", "title": "T"}; cv = _covers(tmp_path)
    LC.shelved(p, {}, str(tmp_path), cv); assert _colour(cv[0]) == "red" and len(seen) == 1
    LC.shelved(p, {}, str(tmp_path), cv); assert len(seen) == 1


@pytest.mark.parametrize("answer", [None, {}, {"tap": "one"}, {"tap": [1, 1, 2]}, {"tap": [1, 2, 44]}, "text"])
def test_an_answer_nobody_can_read_leaves_the_first_cover_and_the_film_goes_on(board, tmp_path, monkeypatch, answer):
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: answer); cv = _covers(tmp_path)
    assert LC.shelved({"id": "SFMUTE", "title": "T"}, {}, str(tmp_path), cv) == cv and _colour(cv[0]) == "red" and "shelf" not in CK.row("SFMUTE")
    p = {"id": "SFMUTE2", "title": "T"}; LC.shelved(p, {}, str(tmp_path), cv); assert "no answer" in p["unjudged"]["its cover beside real ones"]      # no answer never counts as good


def test_a_broken_look_or_no_money_or_too_few_real_covers_never_holds_the_film(board, tmp_path, monkeypatch):
    cv = _covers(tmp_path); asked = []
    def boom(*a, **k): asked.append(1); raise RuntimeError("away")
    monkeypatch.setattr(M, "ask_vision", boom)
    assert LC.shelved({"id": "SFAWAY", "title": "T"}, {}, str(tmp_path), cv) == cv and len(asked) == 1
    monkeypatch.setattr(CF, "_optional", lambda *a, **k: False)
    assert LC.shelved({"id": "SFPOOR", "title": "T"}, {}, str(tmp_path), cv) == cv and len(asked) == 1
    monkeypatch.setattr(BH, "shelf_others", lambda now=None, kind="", tall=False: [])
    assert LC.shelved({"id": "SFBARE", "title": "T"}, {}, str(tmp_path), cv) == cv and len(asked) == 1 and _colour(cv[0]) == "red"


def test_a_cover_whose_scene_comes_late_goes_first_only_by_a_clear_win(setting):
    setting("CLICK_KEPT_ON", "TRUE")
    row = lambda a, b: {"loud_covers": [{"at_s": a}, {"at_s": b}]}; won, both = [{"place": None}, {"place": 0}], [{"place": 2}, {"place": 0}]
    assert LC._may_lead(row(4.0, 9.0), both) and LC._may_lead(row(4.0, 22.0), won) and not LC._may_lead(row(4.0, 22.0), both) and not LC._may_lead(row(4.0, 41.0), won)
    assert LC._may_lead({}, both)


def _loud(p, wd):
    p["loud_ideas"] = valid_ideas(); p["loud_paid"] = ["loudcover1", "loudcover2"]
    CK.note(p["id"], loud_covers=[{"n": 1, "moment": "one"}, {"n": 2, "moment": "two"}], loud_chosen=[1, 2]); return _covers(wd)


def _painter(monkeypatch, rig, colour=GREEN):
    from whatifs import sellers as SL
    bought = []
    def buy(kind, text, ep, path, **k): bought.append(text); Image.new("RGB", (1280, 720), colour).save(path); return path
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(LC, "measure", lambda path, **k: ([], {})); monkeypatch.setattr(LC, "_vision", lambda c, wd, p, name, script=None: True)
    monkeypatch.setattr(LC, "_ref", lambda *a, **k: rig["ref"]); return bought


def test_neither_tapped_is_one_new_try_told_why_and_it_goes_up_when_it_does_better(rig, board, tmp_path, monkeypatch):
    p = paper(); cv = _loud(p, tmp_path); bought = _painter(monkeypatch, rig); seen = []; monkeypatch.setattr(M, "ask_vision", _eye({"green": 0}, seen))
    LC.shelved(p, script(), str(tmp_path), cv)
    assert len(bought) == 1 and "one person calm and one person shocked" in bought[0] and "BEFORE it is decided" in bought[0]
    assert seen == [["blue", "red"], ["blue", "green", "red"]] and _colour(cv[0]) == "green" and _colour(cv[1]) == "red"
    assert p["loud_paid"][-1] == "loudcover1b" and CK.row(p["id"])["shelf"]["new"] is True and CK.row(p["id"])["loud_chosen"] == [1, 1]
    assert _colour(LC.third(str(tmp_path))[0]) == "blue" and CK.row(p["id"])["cover3"]["moment"] == "two"      # the one that gave way is kept for day two


def test_the_new_try_is_looked_at_with_the_films_own_hero_and_another_face_does_not_go_up(rig, board, tmp_path, monkeypatch):
    p = paper(); cv = _loud(p, tmp_path); bought = _painter(monkeypatch, rig); monkeypatch.setattr(M, "ask_vision", _eye({"green": 0}, [])); given = []
    def look(c, wd, p, name, script=None):      # as loudcover._vision: without the film's script nobody is asked whether it is our hero
        given.append(script)
        if script: c[0]["faults"].append(("hero", "it is not our hero"))
        return True
    monkeypatch.setattr(LC, "_vision", look); LC.shelved(p, script(), str(tmp_path), cv)
    assert len(bought) == 1 and given and given[0].get("lines") and _colour(cv[0]) == "red"


def test_a_new_try_that_does_no_better_is_not_used_and_there_is_no_third(rig, board, tmp_path, monkeypatch):
    p = paper(); cv = _loud(p, tmp_path); bought = _painter(monkeypatch, rig); monkeypatch.setattr(M, "ask_vision", _eye({}, []))
    LC.shelved(p, script(), str(tmp_path), cv); assert len(bought) == 1 and _colour(cv[0]) == "red"
    LC.shelved(p, script(), str(tmp_path), cv); assert len(bought) == 1


def test_no_paid_picture_beyond_the_films_own_tries_or_money(rig, board, tmp_path, monkeypatch):
    p = paper(); cv = _loud(p, tmp_path); bought = _painter(monkeypatch, rig); monkeypatch.setattr(M, "ask_vision", _eye({}, []))
    p["loud_paid"] += ["loudcover1b", "loudcover3b"]      # both second tries are used
    LC.shelved(p, script(), str(tmp_path), cv); assert bought == [] and _colour(cv[0]) == "red"
    q = dict(paper(), id="SCLOUD2"); cv = _loud(q, tmp_path)
    monkeypatch.setattr(CF, "_optional", lambda p, name, need, after, reserve=0.0: "new cover" not in name)
    LC.shelved(q, script(), str(tmp_path), cv); assert bought == [] and _colour(cv[0]) == "red"


def test_the_board_takes_the_waves_films_first_then_the_freshest_long_hits_and_never_ours(monkeypatch):
    now = core.now_utc(); ago = lambda d: core.iso(now - d * D)
    core.store().append("Specials", [{"id": "SFO", "kind": "setfilm", "yt_id": "ours", "status": "POSTED"}])
    row = lambda vid, d, views=900000, sec=600: {"ts": ago(d), "video_id": vid, "title": "t", "channel": f"c{vid}", "channel_id": f"c{vid}", "views": views, "published": ago(d), "length_s": sec}
    core.store().append("Small_Watch", [row("old", 9), row("new", 2), row("ours", 1), row("short", 1, sec=40), row("few", 1, views=300), row("ancient", 200)])
    assert BH.wave_rows() == [] and BH.waves() == [] and _ids() == ["new", "old"]      # no wave board yet
    monkeypatch.setitem(sys.modules, "whatifs.wave", types.SimpleNamespace(rows=lambda now: [{"video_id": "w1", "published": ago(4)}, {"video_id": "w2", "published": ago(1)}, {"video_id": ""}]))
    import whatifs; monkeypatch.setattr(whatifs, "wave", sys.modules["whatifs.wave"], raising=False)
    assert _ids() == ["w2", "w1", "new", "old"]


def test_four_real_covers_are_enough_and_fewer_are_no_shelf(monkeypatch):
    monkeypatch.setattr(BH, "_shelf_rows", lambda now=None, kind="": [(f"v{k}", "t") for k in range(20)]); tile = Image.new("RGB", BH.SHELF_TILE)
    monkeypatch.setattr(BH, "_shelf_thumb", lambda vid: tile if vid in ("v1", "v2", "v3") else None); assert BH.shelf_others() == []
    monkeypatch.setattr(BH, "_shelf_thumb", lambda vid: tile if vid in ("v1", "v2", "v3", "v9") else None); assert len(BH.shelf_others()) == 4
    monkeypatch.setattr(BH, "_shelf_thumb", lambda vid: tile); assert len(BH.shelf_others()) == BH.SHELF_N


def test_films_of_its_own_kind_stand_beside_it_first():
    ago = lambda d: core.iso(core.now_utc() - d * D)
    core.store().append("Small_Watch", [{"ts": ago(d), "video_id": v, "title": t, "channel": v, "channel_id": v, "views": 900000, "published": ago(d), "length_s": 600} for v, t, d in (("a", "A big fight", 1), ("b", "Her last kiss", 5), ("c", "The girlfriend from tomorrow", 3))])
    assert _ids(None, "LOVE") == ["c", "b", "a"] and _ids() == ["a", "c", "b"]
    assert BH._once([{"video_id": v, "title": v} for v in "abcab"]) == [("a", "a"), ("b", "b"), ("c", "c")]      # seen twice = its best place


# ------------------------------------------------------------------ the title beside the cover that won; the Short's clothes
def _one(pick, boards):
    """A look that taps the tile whose clothes `pick` names: told the numbers of the one video."""
    def ask(system, prompt, images, episode=None, **kw):
        import re
        ns = sorted({int(x) for x in re.findall(r"\d+", prompt.split("Numbers ")[1].split(" are ONE")[0])}); boards.append((ns, images[0], prompt))
        return pick(ns)
    return ask


def _numbers(p, cover, titles, others):
    """Which number each title has on the board of this look."""
    return [k + 1 for k in BH._places(BH._key(p, "one", [(cover, t) for t in titles]), len(titles) + len(others), len(titles))]


def test_the_title_that_is_tapped_under_the_winning_cover_goes_up_and_in_doubt_the_first(board, tmp_path, monkeypatch):
    cover = _covers(tmp_path)[0]; T = ["First Title", "Second Title", "Third Title"]; others = _others(BH.SHELF_LEAST + 1); boards = []
    for want in range(3):
        p = {"id": f"SFT{want}"}; n = _numbers(p, cover, T, others)[want]
        assert BH.title_of(p, cover, T, others=others, ask=_one(lambda ns: {"tap": (ns + [x for x in range(1, 9) if x not in ns])[:3], "one": n, "why": ""}, boards)) == T[want] and "unjudged" not in p
    assert all(len(ns) == 3 and _tiles(im).count("red") == 3 and "First Title" not in q for ns, im, q in boards)      # the same cover three times, its title under it
    p = {"id": "SFT9"}; assert BH.title_of(p, cover, T, others=others, ask=_one(lambda ns: {"tap": [1, 2, 3], "one": 0}, [])) == T[0] and "unjudged" not in p      # he cannot tell them apart
    for bad in (None, {}, {"tap": [1, 2, 3]}, {"tap": [1, 1, 1], "one": 2}):
        p = {"id": "SFT" + str(bad)}; assert BH.title_of(p, cover, T, others=others, ask=lambda *a, **k: bad) == T[0] and p["unjudged"]["its title beside real ones"]
    p = {"id": "SFTB"}; assert BH.title_of(p, cover, T, others=others, ask=lambda *a, **k: 1 / 0) == T[0] and p["unjudged"]


def test_a_film_goes_up_with_the_tapped_title_once_and_the_others_wait(board, tmp_path, monkeypatch):
    asked = []; monkeypatch.setattr(BH, "title_of", lambda p, cover, titles, **k: asked.append(titles) or titles[2]); cv = _covers(tmp_path); p = {"id": "SFPAIR", "title": "One", "more_titles": ["Two", "Three"]}; rec = {"title": "One"}
    assert CF._title_that_goes(p, cv, ["Two", "Three"], rec) == ["One", "Two"] and p["title"] == rec["title"] == "Three" and p["more_titles"] == ["One", "Two"] and CK.row("SFPAIR")["more_titles"] == ["One", "Two"]
    assert CF._title_that_goes(p, cv, p["more_titles"], rec) == ["One", "Two"] and len(asked) == 1      # a later job asks nothing


def test_a_shorts_pictures_in_their_hooks_are_looked_at_once_among_real_shorts(board, tmp_path):
    fs = []
    for k, c in enumerate((RED, BLUE, GREEN)): fs.append((str(tmp_path / f"t{k}.jpg"), "")); Image.new("RGB", (1080, 1920), c).save(fs[-1][0], quality=95)
    boards = []; p = {"id": "SHX"}; others = _others(5, tall=True); at = BH._places(BH._key(p, "one", fs), 8, 3)
    assert BH.short_of(p, fs, others=others, ask=_one(lambda ns: {"tap": [at[1] + 1, 1, 2] if at[1] not in (0, 1) else [1, 2, 3], "one": at[1] + 1}, boards)) == 1
    assert sorted(c for c in _tiles(boards[0][1], tall=True) if c != "grey") == ["blue", "green", "red"] and "covers of short videos" in boards[0][2]
    q = {"id": "SHY"}; assert BH.short_of(q, fs, others=[], ask=lambda *a, **k: 1 / 0) == 0 and q["unjudged"]


def test_three_films_of_three_channels_are_a_wave(monkeypatch):
    f = lambda vid, ch, wish="to stop time", d=2: {"video_id": vid, "channel": ch, "wish": wish, "published": core.iso(NOW - d * D)}
    for rows, n in (([f("a", "1"), f("b", "2"), f("c", "3")], 1), ([f("a", "1"), f("b", "1"), f("c", "1")], 0), ([f("a", "1"), f("a", "2"), f("a", "3")], 0), ([f("a", "1"), f("b", "2"), f("c", "3", d=20)], 0)):
        monkeypatch.setattr(BH, "wave_rows", lambda now=None: rows); assert len(BH.waves(NOW)) == n, rows


# ------------------------------------------------------------------ 2. the title on the day of upload
def _titles(monkeypatch, found):
    """YouTube's search: [(title, views)] of other people's films, whatever is asked; what was asked comes back."""
    from whatifs import demand as DM
    asked = []; monkeypatch.setattr(DM, "rivals", lambda q: asked.append(q) or [t for t, v in found if v >= DM.SEEN]); return asked


FIRST, SECOND, THIRD = "What If You Could Stop A Clock", "What If Your Clock Asked You To Pay", "What If You Owed A Clock Your Sleep"


from whatifs import scenecut as SC      # noqa: E402


def test_practically_the_same_title():
    from whatifs import demand as DM
    for a, b in ((FIRST, "What if you could stop a clock?"), (FIRST, "STOP THE CLOCK | Some Channel"), (FIRST, "What If We Could Stop Clocks #shorts"), ("Time", "TIME!")): assert DM.same_title(a, b), (a, b)
    for a, b in ((FIRST, "What If You Could Stop The Rain"), (FIRST, SECOND), ("Time", "Time Travel"), (FIRST, "")): assert not DM.same_title(a, b), (a, b)


def test_a_title_others_have_by_the_day_of_upload_gives_way_to_the_second_one_and_one_line_says_so(monkeypatch, setting, capsys):
    setting("SHELF_ON", "TRUE"); row = {"id": "SFT", "title": FIRST}; CK.note("SFT", more_titles=[SECOND, THIRD], cover_said="PAY NOW")
    asked = _titles(monkeypatch, [("Stop The Clock", 900), (SECOND + " Twice In One Single Night", 9e6)]); assert CF._free_title(row) == FIRST and asked == [FIRST]      # nobody watched that one
    assert CF._free_title(row) == FIRST and len(asked) == 1      # once a day
    CK.note("SFT", searched=""); _titles(monkeypatch, [("Stop The Clock", 50000)]); assert CF._free_title(row) == THIRD and CK.row("SFT")["more_titles"] == [SECOND]      # the second says the cover's word again: the next one that fits it
    said = capsys.readouterr().out; assert "'Stop The Clock'" in said and THIRD in said
    CK.note("SFT", searched="", more_titles=[THIRD]); part = {"id": "SFT", "title": FIRST + ", Part 2"}; _titles(monkeypatch, [(FIRST + ", Part 2", 50000)]); assert CF._free_title(part) == part["title"]      # a Part 2 never loses its end


def test_a_second_part_keeps_its_title_on_the_day_of_upload(monkeypatch, setting):
    """1 Jan 2027: it is part 1's title with "Part 2" behind it, and part 1 sends its viewer to it: another title breaks the pair."""
    setting("SHELF_ON", "TRUE"); part2 = f"{FIRST}, Part 2"; CK.note("SFV", more_titles=[SECOND])
    asked = _titles(monkeypatch, [(part2, 9e6)]); assert CF._free_title({"id": "SFV", "title": part2}) == part2 and asked == []


def test_nothing_fits_no_search_left_or_switched_off_keeps_the_title(monkeypatch, setting):
    setting("SHELF_ON", "TRUE"); row = {"id": "SFU", "title": FIRST}; CK.note("SFU", more_titles=[SECOND])
    _titles(monkeypatch, [(FIRST, 9e6), (SECOND, 9e6)]); assert CF._free_title(row) == FIRST
    from whatifs import demand as DM
    def none(q): raise RuntimeError("quota kept for the upload")
    CK.note("SFU", searched=""); monkeypatch.setattr(DM, "rivals", none); assert CF._free_title(row) == FIRST
    setting("SHELF_ON", "FALSE"); CK.note("SFU", searched=""); asked = _titles(monkeypatch, [(FIRST, 9e6)]); assert CF._free_title(row) == FIRST and asked == []


def test_a_shorts_title_is_looked_up_once_too_on_the_day_it_goes_out(monkeypatch, setting):
    setting("SHELF_ON", "TRUE"); core.store().append("Specials", [{"id": "SHT", "kind": "short", "title": "She stops the clock"}, {"id": "SHO", "kind": "short", "title": "He owes a clock"}])
    SC.spare_titles({"ep": "SHT", "title": "She stops the clock", "titles": ["He owes a clock", "The clock wants her sleep"]}); row = {"id": "SHT", "title": "She stops the clock"}
    asked = _titles(monkeypatch, [("SHE STOPPED THE CLOCK", 200)]); assert SC.free_title(row) is row and SC.free_title(row) is row and len(asked) == 1
    SC.spare_titles({"ep": "SHT", "title": "She stops the clock", "titles": ["He owes a clock", "The clock wants her sleep"]}); _titles(monkeypatch, [("She stops the clock!", 200000)]); got = SC.free_title(row)
    assert got["title"] == "The clock wants her sleep" and next(r for r in core.store().rows("Specials") if r["id"] == "SHT")["title"] == got["title"]      # never a title of ours
    bare = {"id": "SHN", "title": "She stops the clock"}; assert SC.free_title(bare) is bare      # no second one: it goes out as it is


def test_the_search_leaves_our_own_films_and_the_unseen_out_and_a_refusal_is_no_answer(monkeypatch):
    import requests
    from whatifs import demand as DM, drift as DR, publish
    class A:
        def __init__(self, d): self.d = d
        def json(self): return self.d
    core.store().append("Specials", [{"id": "SX", "kind": "setfilm", "yt_id": "ours"}]); calls = []
    hits = {"items": [{"id": {"videoId": v}, "snippet": {"title": t}} for v, t in (("ours", "A"), ("big", "Tom &amp; the clock"), ("small", "B"))]}; stats = {"items": [{"id": "big", "statistics": {"viewCount": "20000"}}, {"id": "small", "statistics": {"viewCount": "12"}}]}
    monkeypatch.setattr(DM, "FAKE", False); monkeypatch.setattr(publish, "gheaders", lambda *a: {}); monkeypatch.setattr(DR, "yt_allowed", lambda *a: True); monkeypatch.setattr(DR, "yt_spend", lambda *a: None)
    monkeypatch.setattr(requests, "get", lambda url, **k: calls.append((url, k["params"])) or A(hits if url.endswith("search") else stats)); assert DM.rivals("x") == ["Tom & the clock"]
    assert sum(u.endswith("search") for u, _p in calls) == 1 and "ours" not in calls[1][1]["id"]
    monkeypatch.setattr(requests, "get", lambda *a, **k: A({"error": {"code": 403}}))
    with pytest.raises(RuntimeError): DM.rivals("x")


# ------------------------------------------------------------------ 3. one change, then the other one
@pytest.fixture
def lawful(monkeypatch, setting):
    monkeypatch.setattr(DT, "_lawful", lambda t, words="": True)
    for k in ("DAY_TWO_ON", "CLICK_RULES_ON", "LONG_COLD_ON", "WAKE_ON"): setting(k, "TRUE")


def _reach(yt, *days):
    for day, imp, ctr in days:
        d = day.date().isoformat(); core.store().append("Reach", [{"key": f"{d}|{yt}", "date": d, "video_id": yt, "impressions": imp, "ctr": ctr}])


def test_door_a_changes_the_title_and_not_the_cover_and_door_b_the_cover_and_not_the_title(lawful, monkeypatch):
    calls = _fake_media(monkeypatch); pub = NOW - 2 * D
    _plant_film("AA", pub, title="What If Old A", reach_days=[(0, 50, 0.05), (1, 40, 0.05)], title_b="What If New A")
    _plant_film("BB", pub, title="What If Old B", reach_days=[(0, 900, 0.01), (1, 900, 0.01)], title_b="What If New B")
    assert sorted(DT.read(NOW)) == [("AA", "a"), ("BB", "b")]
    assert calls["titles"] == [("yt_AA", "What If New A")] and calls["thumbs"] == [("yt_BB", "cover2.jpg")]
    assert DT.row("AA")["change"]["what"] == "title" and DT.row("BB")["change"]["what"] == "cover" and _special("BB")["title"] == "What If Old B"


def test_the_lesson_names_the_one_thing_changed():
    ch = {"what": "title", "old_title": "Old", "new_title": "New"}
    assert "as the only change" in DT._lesson_line("a", ch, "better", "impressions", 10, 30) and "thumbnail" not in DT._lesson_line("a", ch, "better", "impressions", 10, 30)
    said = DT._lesson_line("b", dict(ch, what="cover"), "better", "ctr", 0.01, 0.03, ("a calm king", "a burning door")); assert "only the thumbnail" in said and "the new one (a burning door) did better than the old one (a calm king)" in said and "'New'" not in said


def test_the_papers_second_title_is_used_before_a_writer_is_paid(lawful, monkeypatch):
    calls = _fake_media(monkeypatch); monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("a writer was paid"))
    _plant_film("PP", NOW - 2 * D, reach_days=[(0, 50, 0.05), (1, 40, 0.05)]); CK.note("PP", more_titles=[SECOND])
    assert DT.read(NOW) == [("PP", "a")] and calls["titles"] == [("yt_PP", SECOND)]


def test_a_refused_title_leaves_everything_as_it_was_and_its_writer_is_paid_once(lawful, monkeypatch):
    calls = _fake_media(monkeypatch, title_ok=False); asked = []
    monkeypatch.setattr(M, "ask", lambda *a, **k: asked.append(1) or {"title": "What If You Paid Once"})
    _plant_film("RR", NOW - 2 * D, title="What If Old R", reach_days=[(0, 50, 0.05), (1, 40, 0.05)], script="You wake up and the street is gone.")
    assert DT.read(NOW) == [] and DT.read(NOW + D) == [] and len(asked) == 1 and len(calls["titles"]) == 2
    assert _special("RR")["title"] == "What If Old R" and calls["thumbs"] == [] and "change" not in DT.row("RR") and "swap" not in CK.row("RR")


def test_a_climbing_film_is_not_touched(lawful, monkeypatch):
    calls = _fake_media(monkeypatch)
    _plant_film("CC", NOW - 2 * D, reach_days=[(0, 50, 0.01), (1, 40, 0.01)], life_days=[[0, 100, 0, 40, 0, 0], [1, 220, 0, 90, 0, 0]], title_b="What If Climbing")
    assert DT.read(NOW) == [] and calls["titles"] == [] and calls["thumbs"] == []


def test_still_hardly_shown_three_days_after_the_title_the_cover_follows_once_and_then_nothing_more(lawful, monkeypatch):
    calls = _fake_media(monkeypatch); pub = NOW - 2 * D
    _plant_film("SS", pub, reach_days=[(0, 50, 0.05), (1, 40, 0.05)], title_b="What If Second Step"); assert DT.read(NOW) == [("SS", "a")]
    _reach("yt_SS", (NOW + D, 20, 0.05), (NOW + 2 * D, 20, 0.05))
    assert DT.read(NOW + 2.5 * D) == [("SS", "same")] and calls["thumbs"] == []      # judged; under three days nothing more
    assert DT.read(NOW + 3.1 * D) == [("SS", "second cover")] and calls["thumbs"] == [("yt_SS", "cover2.jpg")] and len(calls["titles"]) == 1
    _reach("yt_SS", (NOW + 4 * D, 5, 0.05), (NOW + 5 * D, 5, 0.05))
    assert DT.read(NOW + 6 * D) == [("SS", "same")] and DT.row("SS")["second"]["result"]["metric"] == "impressions"
    for k in range(7, 12): assert DT.read(NOW + k * D) == []
    assert len(calls["thumbs"]) == 1 and len(calls["titles"]) == 1 and sum("What If" in l for l in DT.writer_lines()) == 2


def test_a_film_that_is_shown_and_clicked_after_the_first_change_gets_no_second(lawful, monkeypatch):
    calls = _fake_media(monkeypatch); _plant_film("OK", NOW - 2 * D, reach_days=[(0, 50, 0.05), (1, 40, 0.05)], title_b="What If Fine Now"); DT.read(NOW)
    _reach("yt_OK", (NOW + D, 900, 0.06), (NOW + 2 * D, 900, 0.06))
    assert DT.read(NOW + 3 * D) == [("OK", "better")] and DT.read(NOW + 4 * D) == [] and calls["thumbs"] == []


def test_the_daily_cover_rule_counts_as_the_first_step_and_the_title_follows(lawful, monkeypatch):
    calls = _fake_media(monkeypatch); pub = NOW - 7 * D; at = core.iso(NOW - 4 * D)
    _plant_film("DD", pub, reach_days=[(0, 900, 0.01), (1, 900, 0.01), (4, 500, 0.01), (5, 500, 0.01)], title_b="What If The Title Follows", cc_changes=[{"at": at, "to": "B"}], swap_step={"step": "B", "at": at})
    assert DT.read(NOW) == []      # that rule is still judging its cover: never two changes at once
    CK.note("DD", swap={"step": "done", "kept": "B"})
    assert DT.read(NOW) == [("DD", "second title")] and calls["titles"] == [("yt_DD", "What If The Title Follows")] and calls["thumbs"] == []


# ------------------------------------------------------------------ 4. the wake list
WISH = "to stop time"


def _old(fid, monkeypatch, age=40, views=10, imp=5, premise=WISH, title="What If You Could Stop Time", now=NOW, **kw):
    pub = now - age * D; _plant_film(fid, pub, title=title, title_b=f"What If {fid} Woke", **kw)
    core.store().update("Specials", "id", fid, {"premise": premise}); core.store().append("Reach", [{"key": f"{(now - k * D).date()}|yt_{fid}", "date": (now - k * D).date().isoformat(), "video_id": f"yt_{fid}", "impressions": imp, "ctr": 0.01} for k in range(3, 10)])
    VIEWS[f"yt_{fid}"] = views


VIEWS = {}


@pytest.fixture
def waves(lawful, monkeypatch):
    VIEWS.clear(); monkeypatch.setattr(DT, "_views_week", lambda vid, pub, now: VIEWS.get(vid)); monkeypatch.setattr(BH, "waves", lambda now=None: [(WISH, [{}, {}, {}])]); return _fake_media(monkeypatch)


@pytest.mark.parametrize("why, kw", [("too young", {"age": 12}), ("still watched", {"views": 50}), ("no answer", {"views": None}), ("another wish", {"premise": "to talk with whales", "title": "What If You Could Talk With Whales"})])
def test_the_wake_needs_all_three_conditions(waves, monkeypatch, why, kw):
    _old("WW", monkeypatch, **kw); assert DT.wake(NOW) == [] and waves["titles"] == [] and waves["thumbs"] == [], why


def test_no_wave_or_the_switch_off_wakes_nobody(waves, monkeypatch, setting):
    _old("WN", monkeypatch); monkeypatch.setattr(BH, "waves", lambda now=None: []); assert DT.wake(NOW) == []
    monkeypatch.setattr(BH, "waves", lambda now=None: [(WISH, [])]); setting("WAKE_ON", "FALSE"); assert DT.wake(NOW) == [] and waves["titles"] == []


def test_hardly_shown_gets_a_title_shown_but_not_clicked_the_unused_cover_and_one_film_a_week(waves, monkeypatch):
    _old("W1", monkeypatch, age=60); _old("W2", monkeypatch, age=50, imp=400)
    assert DT.wake(NOW) == [("W1", "wake title")] and waves["titles"] == [("yt_W1", "What If W1 Woke")] and waves["thumbs"] == []
    assert DT.wake(NOW + D) == [] and DT.wake(NOW + 6 * D) == []
    _reach("yt_W1", *[(NOW + k * D, 90, 0.05) for k in range(1, 9)]); _reach("yt_W2", *[(NOW + k * D, 400, 0.01) for k in range(1, 9)])
    assert DT.wake(NOW + 9 * D) == [("W1", "better"), ("W2", "wake cover")]      # the week is over: the first stays, the next one is woken
    assert waves["thumbs"] == [("yt_W2", "cover2.jpg")] and len(waves["titles"]) == 1


def test_not_shown_more_puts_the_old_clothes_back_and_the_film_rests_sixty_days(waves, monkeypatch):
    _old("WB", monkeypatch); assert DT.wake(NOW) == [("WB", "wake title")] and _special("WB")["title"] == "What If WB Woke"
    _reach("yt_other", *[(NOW + k * D, 10, 0.01) for k in range(1, 70)])      # the report goes on, this film is in it no more: shown to nobody
    assert DT.wake(NOW + 7.5 * D) == [("WB", "worse")]
    assert waves["titles"] == [("yt_WB", "What If WB Woke"), ("yt_WB", "What If You Could Stop Time")] and _special("WB")["title"] == "What If You Could Stop Time" and waves["thumbs"] == []
    for k in (8, 20, 40, 59): assert DT.wake(NOW + k * D) == [], k
    CK.note("WB", more_titles=["What If WB Woke", SECOND])      # what did not wake it is not tried again
    assert DT.wake(NOW + 61 * D) == [("WB", "wake title")] and len(DT.row("WB")["wakes"]) == 2 and waves["titles"][-1] == ("yt_WB", SECOND)


def test_a_refused_wake_leaves_the_film_as_it_was(waves, monkeypatch):
    _fake_media(monkeypatch, title_ok=False); _old("WR", monkeypatch)
    assert DT.wake(NOW) == [] and _special("WR")["title"] == "What If You Could Stop Time" and not DT.row("WR").get("wakes")


def test_the_views_of_the_last_week_are_counted_from_the_days_youtube_has_counted(monkeypatch):
    from whatifs import brain as BR
    pub = NOW - 40 * D; last = 40 - BR.LATENCY_DAYS
    monkeypatch.setattr(BR, "_short_days", lambda vid, t, now: [{"i": 0, "views": 9000}, {"i": last - 7, "views": 500}, {"i": last - 6, "views": 3}, {"i": last, "views": 4}])
    assert DT._views_week("v", pub, NOW) == 7
    monkeypatch.setattr(BR, "_short_days", lambda vid, t, now: None); assert DT._views_week("v", pub, NOW) is None


# ------------------------------------------------------------------ 5. the places they are called from
def test_a_films_covers_go_past_the_shelf_before_anything_else_reads_them(monkeypatch):
    order = []
    monkeypatch.setattr(CF, "_covers", lambda p, s, wd: order.append("made") or ["one", "two"]); monkeypatch.setattr(LC, "shelved", lambda p, s, wd, cv: order.append("shelf") or cv)
    monkeypatch.setattr(CF, "_note_click_s", lambda *a: order.append("click"))
    assert CF.covers({"id": "SFX"}, {}, "wd") == ["one", "two"] and order == ["made", "shelf", "click"]


from tests.test_comicfilm import road, NOW as CNOW      # noqa: E402,F401


def test_the_film_goes_up_under_the_title_that_is_free_and_its_row_and_words_say_the_same(road, monkeypatch, setting):
    said = []; setting("SHELF_ON", "TRUE"); real = CF._words
    monkeypatch.setattr(CF, "_words", lambda row, rec: said.append((row["title"], rec.get("title"))) or real(row, rec)); monkeypatch.setattr(CF, "_free_title", lambda row: SECOND)
    CF.run(CNOW); row = [r for r in core.store().rows("Specials") if r.get("kind") == "setfilm"][-1]
    assert len(road.up) == 1 and road.up[0][1] == SECOND and row["title"] == SECOND and said[-1] == (SECOND, SECOND)


def test_the_daily_job_reads_the_wake_list_and_never_in_a_pause(monkeypatch):
    import inspect
    from whatifs import manage as MG
    src = inspect.getsource(MG.learn); at = src.index("DT3.wake()"); assert src.index("DT2.read()") < at and "if not paused(): DT3.wake()" in src
