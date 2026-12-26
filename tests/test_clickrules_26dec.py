"""THE CLICK AND THE FIRST SECONDS (26 Dec 2026, whatifs/clickrules.py): the title, the two covers, the first seconds, the second cover after posting. Offline, WI_FAKE=1."""
import datetime as dt, json, os, types
import pytest
from whatifs import core

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
TITLE = "What If You Could Stop The Kettle"


def lines(n=20):
    """Made-up lines: a man, a kettle, his neighbour."""
    out = [{"say": f"you hold the kettle still and number {i} goes by slowly", "who": {1: "hero", 3: "Nina"}.get(i % 6, ""), "place": "kitchen", "seen": "", "shown": "ONE RULE" if i == 2 else "", "hurt": i == 1} for i in range(n)]
    return out


def clock(ls):
    from whatifs import comicwrite as CW
    return CW.estimate(ls)


def good(k="a"):
    return {"line": 0 if k == "a" else 6, "hero": "hero", "hero_face": "sly", "other": "nina", "other_face": "angry", "thing": "clock", "words": "ONE SECOND"}


# ------------------------------------------------------------------ the title
def test_a_title_keeps_its_rules_or_says_why():
    from whatifs import clickrules as CK
    assert CK.title_faults(TITLE, "ONE SECOND", ["What If You Sang"]) == []
    for title, why in (("The Kettle That Flew", "What If"), ("What If A Kettle Flew", "YOU"), ("What If You " + "Waved At Every Bus " * 4, "characters"), (TITLE, "made")):
        assert any(why in f for f in CK.title_faults(title, "", [TITLE] if why == "made" else []))
    assert any("cover" in f for f in CK.title_faults(TITLE, "STOP THE KETTLE")) and CK.title_faults(TITLE, "THE ONE") == []      # small words are free


def test_a_title_that_fails_by_its_form_goes_back_once_and_the_best_is_taken():
    from whatifs import comicidea as CI
    long_ = "What If You Waved At Every Single Passing Bus In Town For Ten Long Years"
    idea = dict(title=long_, wish="to be noticed", engine="grows", palette="warm", opening="thing", ending="return"); asked = []
    def ask(role, prompt, **kw):
        asked.append(kw["step"])
        return {"ideas": [idea]} if kw["step"] == "ideas" else {"titles": ["What If You Waved At Every Bus"]}
    stand, _ = CI.make(["to be noticed"], ask)
    assert asked == ["ideas", "titles"] and [i["title"] for i in stand] == ["What If You Waved At Every Bus"]
    asked.clear()
    def worse(role, prompt, **kw):
        asked.append(kw["step"]); return {"ideas": [idea]} if kw["step"] == "ideas" else {"titles": [long_]}
    stand, _ = CI.make(["to be noticed"], worse)
    assert asked == ["ideas", "titles"] and [i["title"] for i in stand] == [long_], "never a stop"


# ------------------------------------------------------------------ the order
def test_an_order_that_keeps_every_rule_is_left_as_it_is():
    from whatifs import clickrules as CK
    ls = lines(); order, wrong = CK.mend_order({"a": good("a"), "b": dict(good("b"), words="NOT HERE")}, ls, clock(ls), {"hero", "nina"}, TITLE)
    assert wrong == [] and order["a"] == dict(good("a"), words="ONE SECOND") and order["b"]["line"] == 6


@pytest.mark.parametrize("spoil, why", [(dict(other=""), "alone"), (dict(other="hero"), "one person"), (dict(other="wizard"), "not of the story"), (dict(hero_face="angry"), "calm"), (dict(other_face="calm"), "beside"),
                                        (dict(thing=""), "no thing"), (dict(thing="exploding clock"), "flies or breaks"), (dict(words="ONE TWO THREE FOUR FIVE"), "not 1 to 4"), (dict(words="STOP THE KETTLE"), "title"), (dict(line=12), "not inside"), (dict(line=99), "no line")])
def test_an_order_that_breaks_a_rule_is_named_and_put_right_by_code(spoil, why):
    from whatifs import clickrules as CK
    ls = lines(); at = CK.starts(clock(ls)); o = dict(good(), **spoil)
    assert any(why in f for f in CK.order_faults(o, "a", at, {"hero", "nina"}, TITLE)), CK.order_faults(o, "a", at, {"hero", "nina"}, TITLE)
    order, wrong = CK.mend_order({"a": o}, ls, clock(ls), {"hero", "nina"}, TITLE, "note")
    assert wrong and all(CK.order_faults(order[k], k, at, {"hero", "nina"}, TITLE) == [] for k in "ab"), order


def test_with_no_order_at_all_code_builds_two_of_them():
    from whatifs import clickrules as CK
    ls = lines(); order, wrong = CK.mend_order(None, ls, clock(ls), {"hero", "nina", "dog"}, TITLE, "note")
    assert order["a"]["other"] == "nina" and order["a"]["line"] == 0 and order["b"]["line"] > 0 and order["a"]["words"] != order["b"]["words"] and "no order" in wrong[0]


# ------------------------------------------------------------------ the drawn picture
def picture(path, faces=((60, 90, 460, 540), (820, 120, 1220, 450)), words=(520, 320, 760, 480), bg=(47, 143, 157), ink=(23, 15, 28), paper=(255, 210, 63)):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1280, 720), bg); d = ImageDraw.Draw(im)
    for b in faces: d.ellipse(b, fill=(234, 150, 91))
    d.rectangle((words[0] - 10, words[1] - 10, words[2] + 10, words[3] + 10), fill=paper)
    for x in range(words[0] + 10, words[2] - 20, 44): d.rectangle((x, words[1] + 10, x + 22, words[3] - 10), fill=ink)
    im.save(path, quality=95); return {"faces": [list(b) for b in faces], "words": list(words), "cap_px": 130, "apart_m": 0.4}


def codes(faults): return sorted({c for c, _ in faults})


def test_the_check_passes_a_good_cover(tmp_path):
    from whatifs import clickrules as CK
    p = str(tmp_path / "c.jpg"); assert CK.measure(p, picture(p)) == []


@pytest.mark.parametrize("change, note, code", [(dict(faces=((60, 250, 460, 540), (820, 260, 1220, 450))), {}, "small"), (dict(faces=((-150, 90, 250, 540), (820, 120, 1220, 450))), {}, "cut"),
                                                (dict(words=(380, 320, 700, 480)), {}, "overlap"), ({}, {"cap_px": 60}, "letters"), (dict(ink=(200, 170, 40)), {}, "contrast"), (dict(bg=(150, 150, 150)), {}, "colour"),
                                                (dict(words=(1000, 640, 1200, 700), faces=((60, 90, 460, 540), (640, 120, 940, 450))), {}, "badge"), ({}, {"apart_m": 1.4}, "apart"), ({}, {"hidden": 0.2}, "hidden")])
def test_the_check_names_each_fault_of_the_drawn_cover(tmp_path, change, note, code):
    from whatifs import clickrules as CK
    p = str(tmp_path / "c.jpg"); n = dict(picture(p, **change), **note)
    assert code in codes(CK.measure(p, n)), CK.measure(p, n)


def fake_drawer(seen, first=None):
    def run(paper, out, a, b, **kw):
        with open(paper, encoding="utf-8") as f: C = json.load(f)["cover"]
        seen.append((C, kw)); note = picture(os.path.join(out, "f00000.jpg"), **(first or {}) if len(seen) == 1 else {})
        with open(os.path.join(out, "notes.json"), "w", encoding="utf-8") as f: json.dump({"cover": note}, f)
    return run


def test_a_faulty_cover_is_drawn_again_at_most_twice_and_the_best_stays(tmp_path):
    from whatifs import clickrules as CK
    seen = []; _, _, faults = CK.draw_cover(good(), "#2f8f9d", str(tmp_path / "a"), fake_drawer(seen, {"faces": ((60, 250, 460, 540), (820, 260, 1220, 450))}))
    assert faults == [] and len(seen) == 2 and seen[1][0]["zoom"] > 1 and seen[0][1]["more"] == ("scene=cover",) and seen[0][1]["size"] == (1280, 720)
    seen = []
    def bad(paper, out, a, b, **kw):
        seen.append(1); note = picture(os.path.join(out, "f00000.jpg"), bg=(150, 150, 150))
        with open(os.path.join(out, "notes.json"), "w", encoding="utf-8") as f: json.dump({"cover": note}, f)
    _, _, faults = CK.draw_cover(good(), "#2f8f9d", str(tmp_path / "b"), bad)
    assert len(seen) == 3 and codes(faults) == ["colour"]


def test_a_film_of_the_stage_gets_two_covers_of_their_own_and_its_row_says_what_they_are_made_of(tmp_path):
    from whatifs import clickrules as CK
    ls = lines()
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f: json.dump({"clock": clock(ls)}, f)
    script = {"lines": ls, "drawer": "stage", "paper": {"people": [{"name": "hero"}, {"name": "Nina"}], "carrier": "note"}, "cover_order": {"a": good("a"), "b": good("b")}}
    out = CK.covers({"id": "F1", "title": TITLE}, script, str(tmp_path), 2, fake_drawer([]))
    assert [os.path.basename(x) for x in out] == ["cover1.jpg", "cover2.jpg"] and all(os.path.isfile(x) for x in out)
    row = CK.row("F1"); assert row["covers"]["a"]["two_faces"] and row["covers"]["a"]["hero_face"] == "sly" and row["covers"]["b"]["words"] == 2 and row["covers"]["a"]["apart_m"] == 0.4


def test_the_comic_films_covers_come_from_here_and_from_its_frames_where_the_stage_cannot_draw(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, clickrules as CK
    monkeypatch.setattr(CK, "covers", lambda p, s, wd, n: ["x"]); assert CF.covers({"id": "F1", "title": TITLE}, {"drawer": "stage"}, str(tmp_path)) == ["x"]
    monkeypatch.setattr(CK, "covers", lambda *a: (_ for _ in ()).throw(RuntimeError("no node")))
    monkeypatch.setattr(CF, "stage_covers", lambda p, s, wd: ["frames"]); assert CF.covers({"id": "F1", "title": TITLE}, {"drawer": "stage"}, str(tmp_path)) == ["frames"]


def test_the_drawers_own_file_changes_no_scene():
    from whatifs import comicstage as CG
    import inspect
    assert '"cover.js"' in inspect.getsource(CG.stage_mark)


# ------------------------------------------------------------------ the first seconds
def test_the_first_seconds_are_checked_in_the_form_of_the_film_laws():
    from whatifs import clickrules as CK
    ls = lines(); c = clock(ls)
    assert CK.first_faults(ls, c, [[0.0, "a"], [20.0, "b"], [50.0, "c"]], [{"who": [1], "kind": "scene"}], {"a": {"line": 0}}, "the kettle", "Some Channel") == []
    bad = lines(); bad[0]["say"] = "hello and welcome to the film about a quiet cup of tea"; bad[1]["say"] = "the man holds the kettle"; bad[3]["say"] = "please subscribe before it starts"
    F = CK.first_faults(bad, clock(bad), [[0.0, "a"], [4.0, "b"]], [{"who": [], "kind": "insert"}], {"a": {"line": 3}}, "his fortune")
    text = " | ".join(F)
    for why in ("no 'you'", "greeting", "request", "not in the first second", "first picture", "not at least 3", "first chapter lasts 4", "not said or seen by 10"): assert why in text, why
    assert all(f.startswith("line ") and "(at " in f and ": " in f for f in F)


def test_a_late_first_word_is_a_fault():
    from whatifs import clickrules as CK
    ls = lines(3); c = clock(ls)
    for w in c["words"]: w["t0"] += 2.0; w["t1"] += 2.0
    assert any("after 1.5 s" in f for f in CK.first_faults(ls, c))


def test_a_second_chapter_that_starts_too_soon_goes_into_the_first():
    from whatifs import clickrules as CK, comicfilm as CF
    assert CK.chapters_fix([[0.0, "a"], [3.0, "b"], [8.0, "c"], [30.0, "d"], [50.0, "e"]]) == [[0.0, "a"], [30.0, "d"], [50.0, "e"]]
    assert CK.chapters_fix([[0.0, "a"], [3.0, "b"], [30.0, "c"]]) == [[0.0, "a"], [3.0, "b"], [30.0, "c"]], "never under three"
    ls = lines(8); got = CF.chapters({"chapters": [{"name": str(k), "line": k} for k in range(8)]}, clock(ls))
    assert got[1][0] >= 10


# ------------------------------------------------------------------ the writer
def test_the_stage_writer_is_told_and_orders_the_covers_in_the_call_that_picks_the_rooms(tmp_path):
    from whatifs import stagewrite as ST, comicwrite as CW
    ls = [CW.read_line(dict(l, place="kitchen")) for l in lines()]; seen = []
    def ask(role, prompt, **kw):
        seen.append((kw["step"], kw["system"], prompt)); return {"rooms": [{"place": "kitchen", "set": "kitchen"}], "covers": {"a": good("a"), "b": good("b")}}
    purse, book = CW.Purse("S1", spent=lambda ep: 0.0), CW.Book("S1", str(tmp_path / "w"))
    assert ST.rooms_step(ls, purse, ask, book) == [{"place": "kitchen", "set": "kitchen"}]
    assert "OPPOSITE" in seen[0][1] and "THE OPENING" in seen[0][2] and book.get("cover_order", purse, dict)["a"]["other"] == "nina" and len(seen) == 1


def test_a_stage_films_first_act_is_told_the_opening_and_a_cutout_films_is_not(tmp_path, setting):
    from whatifs import comicwrite as CW
    book = CW.Book("S1", str(tmp_path / "w"))
    assert CW._click(book) is None
    setting("COMIC_DRAWER", "stage"); assert "first second" in CW._click(book).OPENING_ASK
    setting("CLICK_RULES_ON", "FALSE"); assert CW._click(book) is None


# ------------------------------------------------------------------ after posting
def days(n, imp=300, ctr=0.02, start=20): return [(f"2026-12-{start + k:02d}", imp, ctr) for k in range(n)]


def test_the_second_cover_is_put_on_and_taken_off_by_the_numbers():
    from whatifs import clickrules as CK
    assert CK.decide(30, {}, days(2), {}, NOW)[0] == "wait"
    assert CK.decide(60, {}, days(2), {}, NOW)[0] == "B"
    assert CK.decide(60, {}, days(2, ctr=0.05), {}, NOW)[0] == "wait" and CK.decide(60, {}, days(1, imp=400), {}, NOW)[0] == "wait"
    assert CK.decide(100, {}, [], {}, NOW)[0] == "card" and CK.decide(400, {}, days(2, ctr=0.05), {}, NOW)[0] == "end"
    swap = {"step": "B", "at": "2026-12-22T09:00:00Z"}; reach = [("2026-12-21", 1000, 0.02), ("2026-12-23", 1000, 0.04), ("2026-12-24", 1000, 0.04)]
    less = {"2026-12-21": 400.0, "2026-12-23": 200.0, "2026-12-24": 200.0}; more = {"2026-12-21": 400.0, "2026-12-23": 600.0, "2026-12-24": 600.0}
    assert CK.decide(150, swap, reach, less, NOW)[0] == "A" and CK.decide(150, swap, reach, more, NOW)[0] == "keep" and CK.decide(150, swap, reach, {}, NOW)[0] == "keep"
    assert CK.decide(150, swap, reach[:2], less, NOW)[0] == "wait"


def _film(monkeypatch, fid="F9"):
    from whatifs import clickrules as CK, publish as PUB, setfilm as SF
    put = []; monkeypatch.setattr(PUB, "yt_status", lambda vid: "public"); monkeypatch.setattr(PUB, "yt_thumbnail", lambda vid, path: put.append((vid, os.path.basename(path))) or True)
    def back(p, wd, *what):
        for n in ("cover1.jpg", "cover2.jpg"): open(os.path.join(wd, n), "wb").write(b"x")
        return {"covers"}
    monkeypatch.setattr(SF, "_back", back)
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": fid, "kind": "setfilm", "format": "comic", "title": TITLE, "status": "PUBLIC", "yt_id": "vid1"}])
    return put


def test_a_posted_film_with_few_clicks_gets_its_second_cover_once_and_the_week_says_so(monkeypatch):
    from whatifs import clickrules as CK
    put = _film(monkeypatch); CK.posted("F9", "vid1", NOW - dt.timedelta(hours=60))
    core.store().append("Reach", [{"key": f"2026-12-2{d}|vid1", "date": f"2026-12-2{d}", "video_id": "vid1", "impressions": 400, "ctr": 0.015} for d in (4, 5)])
    assert CK.after_posting(NOW) == [("F9", "B")] and put == [("vid1", "cover2.jpg")]
    assert CK.after_posting(NOW + dt.timedelta(hours=1)) == [] and len(put) == 1
    line = CK.week_lines(NOW)[0]; assert "second" in line and "1.5 per cent" in line and "800 showings" in line
    assert CK.row("F9")["changes"][0]["to"] == "B"


def test_numbers_that_cannot_be_read_become_one_card_and_his_tap_shows_the_second_cover(monkeypatch):
    from whatifs import clickrules as CK, notify as NT
    put = _film(monkeypatch); CK.posted("F9", "vid1", NOW - dt.timedelta(hours=100))
    assert CK.after_posting(NOW) == [("F9", "card")] and CK.after_posting(NOW) == []
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "cover_swap"]; assert len(cards) == 1 and "COVER B" in cards[0]["buttons"]
    core.store().update("Owner_Actions", "id", cards[0]["id"], {"status": "ANSWERED", "answer": "COVER B"})
    assert CK.after_posting(NOW) == [("F9", "B")] and put == [("vid1", "cover2.jpg")]


def test_with_the_cell_off_nothing_of_this_runs(monkeypatch, setting):
    from whatifs import clickrules as CK, comicfilm as CF
    setting("CLICK_RULES_ON", "FALSE"); _film(monkeypatch); CK.posted("F9", "vid1", NOW - dt.timedelta(hours=100))
    assert CK.after_posting(NOW) == []
    assert CF.chapters({"chapters": [{"name": str(k), "line": k} for k in range(8)]}, clock(lines(8)))[1][0] < 10
