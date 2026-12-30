"""THE CLICK AND THE FIRST SECONDS (26 Dec 2026, whatifs/clickrules.py): the title, the two covers, the first seconds, the second cover after posting. Offline, WI_FAKE=1."""
import datetime as dt, json, os, types
import pytest
from whatifs import core

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
TITLE = "What If You Could Stop The Kettle"


@pytest.fixture(autouse=True)
def _letters_of_this_machine(monkeypatch):
    """The made-up covers are measured with the house font; a test machine that never fetched it letters them with a wider one, so its letters come out lower: the same rule, its own least height."""
    from whatifs import clickrules as CK
    house = any(os.path.isfile(f) for f in ("fonts/Anton-Regular.ttf", os.path.join(os.environ.get("WINDIR") or "", "Fonts", "impact.ttf")))
    if not house: monkeypatch.setattr(CK, "LETTERS_PX", 7)


def lines(n=20):
    """Made-up lines: a man, a kettle, his neighbour."""
    out = [{"say": f"you hold the kettle still and number {i} goes by slowly", "who": {1: "hero", 3: "grubb"}.get(i % 6, ""), "place": "kitchen", "seen": "", "shown": "ONE RULE" if i == 2 else "", "hurt": i == 1} for i in range(n)]
    return out


def clock(ls):
    from whatifs import comicwrite as CW
    return CW.estimate(ls)


def good(k="a"):
    return {"line": 0 if k == "a" else 6, "hero": "hero", "hero_face": "sly", "other": "grubb", "other_face": "angry", "thing": "clock", "words": "ONE SECOND"}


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
    idea = dict(title=long_, wish="to be noticed", engine="grows", palette="warm", opening="thing", ending="return", rule="every wave is answered", catch="one wave a day is lost", stakes="your home"); asked = []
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
    ls = lines(); order, wrong = CK.mend_order({"a": good("a"), "b": dict(good("b"), words="NOT HERE")}, ls, clock(ls), {"hero", "grubb"}, TITLE)
    assert wrong == [] and order["a"] == dict(good("a"), words="ONE SECOND") and order["b"]["line"] == 6


@pytest.mark.parametrize("spoil, why", [(dict(other=""), "alone"), (dict(other="hero"), "one person"), (dict(other="wizard"), "not of the story"), (dict(hero_face="angry"), "calm"), (dict(other_face="calm"), "beside"),
                                        (dict(thing=""), "no thing"), (dict(thing="exploding clock"), "flies or breaks"), (dict(words="ONE TWO THREE FOUR FIVE"), "not 1 to 4"), (dict(words="STOP THE KETTLE"), "title"), (dict(line=12), "not inside"), (dict(line=99), "no line")])
def test_an_order_that_breaks_a_rule_is_named_and_put_right_by_code(spoil, why):
    from whatifs import clickrules as CK
    ls = lines(); at = CK.starts(clock(ls)); o = dict(good(), **spoil)
    assert any(why in f for f in CK.order_faults(o, "a", at, {"hero", "grubb"}, TITLE)), CK.order_faults(o, "a", at, {"hero", "grubb"}, TITLE)
    order, wrong = CK.mend_order({"a": o}, ls, clock(ls), {"hero", "grubb"}, TITLE, "note")
    assert wrong and all(CK.order_faults(order[k], k, at, {"hero", "grubb"}, TITLE) == [] for k in "ab"), order


def test_with_no_order_at_all_code_builds_two_of_them():
    from whatifs import clickrules as CK
    ls = lines(); order, wrong = CK.mend_order(None, ls, clock(ls), {"hero", "grubb", "dog"}, TITLE, "note")
    assert order["a"]["other"] == "grubb" and order["a"]["line"] == 0 and order["b"]["line"] > 0 and order["a"]["words"] != order["b"]["words"] and "no order" in wrong[0]


# ------------------------------------------------------------------ the drawn picture
def order(**kw): return dict(good(), **kw)


def table(**kw):
    from whatifs import clickrules as CK
    return CK.auto_table(order(**kw), "#2f8f9d")


HEADS = {"hero": [60, 130, 410, 470], "other": [870, 130, 1220, 440]}


def drawn(d, heads=HEADS, bg=(47, 143, 157), block=None, hands=(), note=None, skin=(234, 150, 91)):
    """What a drawer would give back: the picture without words, what lies in front of the note, and its boxes."""
    from PIL import Image, ImageDraw
    os.makedirs(d, exist_ok=True); im = Image.new("RGB", (1280, 720), bg); dr = ImageDraw.Draw(im); n = note or [425, 290, 430, 340]
    for b in heads.values(): dr.ellipse(b, fill=skin)
    dr.rectangle((n[0], n[1], n[0] + n[2], n[1] + n[3]), fill=(255, 210, 63)); im.save(os.path.join(d, "f00000.jpg"), quality=95)
    front = Image.new("RGB", (1280, 720), (255, 0, 255))
    if block: ImageDraw.Draw(front).rectangle(block, fill=(20, 20, 20))
    front.save(os.path.join(d, "z00000.png"))
    with open(os.path.join(d, "notes.json"), "w", encoding="utf-8") as f: json.dump({"cover": {"heads": heads, "hands": list(hands), "boxes": {}}}, f)
    return d


def fake_drawer(seen, first=None):
    def run(paper, out, a, b, **kw):
        with open(paper, encoding="utf-8") as f: C = json.load(f)["cover"]
        seen.append((C, kw)); n = next(e for e in C["elements"] if e["kind"] == "note")["box"]
        drawn(out, note=n, **(first or {}) if len(seen) == 1 else {})
    return run


def test_an_orders_table_holds_two_people_opposite_one_note_and_the_heros_hand_on_its_corner():
    from whatifs import clickrules as CK
    t = table(); men = [e for e in t["elements"] if e["kind"] == "figure"]; n = next(e for e in t["elements"] if e["kind"] == "note")
    assert [m["face"] for m in men] == ["sly", "angry"] and n["words"] == "ONE SECOND" and n["box"][2] >= CK.NOTE_WIDE
    hand = men[0]["hands"][0]["box"]; assert abs(hand[0] - n["box"][0]) < 60 and hand[1] > n["box"][1] + n["box"][3] / 2, "under the words, at the corner"
    assert not any(e["kind"] == "note" for e in CK.auto_table(order(), "#2f8f9d", {"hands": False})["elements"] if e.get("hands"))


def test_the_words_never_reach_the_drawer_and_code_letters_them_large(tmp_path):
    from whatifs import clickrules as CK
    seen = []; path, notes, faults = CK.finish(table(), str(tmp_path), fake_drawer(seen))
    assert faults == [] and "ONE SECOND" not in json.dumps(seen[0][0]) and seen[0][1]["more"] == ("scene=cover",) and seen[0][1]["size"] == (1280, 720)
    assert notes["cap_px"] * 94 / 720 >= 12 and os.path.isfile(path)


@pytest.mark.parametrize("words", ["ONE LEFT", "HANDS OFF", "NO", "STOP", "NOBODY MOVES", "I AM LATE"])
def test_no_letter_stands_on_the_notes_pin(tmp_path, words):
    """27 Dec 2026, seen on the practice film's cover: a short first word is laid so high that the red pin covered the top of its N."""
    import numpy as np
    from PIL import Image
    from whatifs import clickrules as CK
    seen = []; path, _notes, _faults = CK.finish(table(words=words, thing="note"), str(tmp_path), fake_drawer(seen)); n = next(e for e in seen[0][0]["elements"] if e["kind"] == "note"); pin = n["pin"]
    if not pin: return      # no room beside the word: then the note has none
    x, y = n["box"][0] + (n["box"][2] / 2 if pin is True else pin), n["box"][1] + 4; assert n["box"][0] + 22 <= x <= n["box"][0] + n["box"][2] - 22
    a = np.asarray(Image.open(path).convert("L"), int); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    assert not (((xx - x) ** 2 + (yy - y) ** 2 <= 22 ** 2) & (yy > n["box"][1]) & (a < 60)).any()


def test_the_pin_stays_in_the_middle_where_the_words_leave_it_room():
    from whatifs import clickrules as CK
    n = CK._note(table(words="HANDS OFF", thing="note")); assert CK._pin(n) == n["box"][2] / 2 and CK._pin(dict(n, pin=False)) is False


def test_a_letter_under_a_hand_is_named_and_not_drawn_over_it(tmp_path):
    from PIL import Image
    from whatifs import clickrules as CK
    d = drawn(str(tmp_path), block=(560, 380, 720, 520)); t = table()
    got = CK.letter(t, os.path.join(d, "f00000.jpg"), os.path.join(d, "z00000.png"), os.path.join(d, "cover.png"))
    assert got["covered"] > CK.COVERED_MOST
    before, after = Image.open(os.path.join(d, "f00000.jpg")).crop((570, 390, 710, 510)), Image.open(os.path.join(d, "cover.png")).crop((570, 390, 710, 510))
    assert max(abs(a - b) for pa, pb in zip(before.getdata(), after.getdata()) for a, b in zip(pa, pb)) < 40


@pytest.mark.parametrize("change, code", [(dict(heads={"hero": [60, 250, 410, 470], "other": [870, 260, 1220, 440]}), "small"), (dict(heads={"hero": [-200, 130, 150, 470], "other": [870, 130, 1220, 440]}), "cut"),
                                          (dict(heads={"hero": [60, 130, 410, 470], "other": [420, 130, 770, 440]}), "apart"), (dict(block=(560, 380, 720, 520)), "covered"), (dict(bg=(150, 150, 150), skin=(150, 150, 150)), "colour"),
                                          (dict(hands=[[1100, 650, 1200, 700]]), "badge"), (dict(heads={"hero": [60, 130, 410, 470], "other": [870, 340, 1220, 700]}), "badge")])
def test_the_check_names_each_fault_of_the_drawn_cover(tmp_path, change, code):
    from whatifs import clickrules as CK
    d = drawn(str(tmp_path), **change); t = table()
    L = CK.letter(t, os.path.join(d, "f00000.jpg"), os.path.join(d, "z00000.png"), os.path.join(d, "cover.png"))
    with open(os.path.join(d, "notes.json"), encoding="utf-8") as f: notes = json.load(f)["cover"]
    assert code in {c for c, _ in CK.measure(t, notes, L, os.path.join(d, "cover.png"))}


def test_the_check_names_a_table_that_breaks_the_rules(tmp_path):
    from whatifs import clickrules as CK
    d = drawn(str(tmp_path)); t = table(); L = {"cap": 60, "covered": 0, "box": [500, 300, 780, 500]}
    with open(os.path.join(d, "notes.json"), encoding="utf-8") as f: notes = json.load(f)["cover"]
    for e in t["elements"]:
        if e["kind"] == "figure": e["face"] = "sly"
        if e["kind"] == "note": e["box"] = [500, 300, 200, 200]
    t["elements"].append({"kind": "fill", "box": [0, 0, 9, 9], "words": "MORE"})
    got = {c for c, _ in CK.measure(t, notes, L, os.path.join(d, "f00000.jpg"))}
    assert {"feelings", "words", "note", "letters"} <= got, got
    t["elements"] = [e for e in t["elements"] if e.get("id") != "other"]
    assert CK.measure(t, notes, L, os.path.join(d, "f00000.jpg"))[0][0] == "people"


def test_a_faulty_cover_is_drawn_again_at_most_twice_and_the_best_stays(tmp_path):
    from whatifs import clickrules as CK
    seen = []; _, _, faults = CK.draw_cover(good(), "#2f8f9d", str(tmp_path / "a"), fake_drawer(seen, {"heads": {"hero": [60, 250, 410, 470], "other": [870, 260, 1220, 440]}}))
    assert faults == [] and len(seen) == 2 and next(e for e in seen[1][0]["elements"] if e["kind"] == "figure")["headH"] > next(e for e in seen[0][0]["elements"] if e["kind"] == "figure")["headH"]
    seen = []
    def bad(paper, out, a, b, **kw): seen.append(1); drawn(out, bg=(150, 150, 150), skin=(150, 150, 150))
    _, _, faults = CK.draw_cover(good(), "#2f8f9d", str(tmp_path / "b"), bad)
    assert len(seen) == 3 and {c for c, _ in faults} == {"colour"}


def test_a_film_of_the_stage_gets_two_covers_of_their_own_and_its_row_says_what_they_are_made_of(tmp_path):
    from whatifs import clickrules as CK
    ls = lines()
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f: json.dump({"clock": clock(ls)}, f)
    script = {"lines": ls, "drawer": "stage", "paper": {"people": [{"name": "hero"}, {"name": "grubb"}], "carrier": "note"}, "cover_order": {"a": good("a"), "b": good("b")}}
    out = CK.covers({"id": "F1", "title": TITLE}, script, str(tmp_path), 2, fake_drawer([]))
    assert [os.path.basename(x) for x in out] == ["cover1.jpg", "cover2.jpg"] and all(os.path.isfile(x) for x in out)
    row = CK.row("F1"); assert row["covers"]["a"]["two_faces"] and row["covers"]["a"]["hero_face"] == "sly" and row["covers"]["b"]["words"] == 2 and row["covers"]["a"]["apart_px"] == 460


def test_the_comic_films_covers_come_from_here_and_from_its_frames_where_the_stage_cannot_draw(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, clickrules as CK
    monkeypatch.setattr(CK, "covers", lambda p, s, wd, n: ["x"]); assert CF.covers({"id": "F1", "title": TITLE}, {"drawer": "stage"}, str(tmp_path)) == ["x"]
    monkeypatch.setattr(CK, "covers", lambda *a: (_ for _ in ()).throw(RuntimeError("no node")))
    monkeypatch.setattr(CF, "stage_covers", lambda p, s, wd: ["frames"]); p = {"id": "F1", "title": TITLE}
    with pytest.raises(CF.Waits): CF.covers(p, {"drawer": "stage"}, str(tmp_path))      # 27 Dec 2026: drawn again at the next job, not frames at once
    assert CF.covers(p, {"drawer": "stage"}, str(tmp_path)) == ["frames"] and CK.row("F1")["covers"] == "frames"
    said, = [x for x in CK.week_lines() if "cover drawing did not work" in x]


def test_the_drawers_own_file_changes_no_scene():
    from whatifs import comicstage as CG
    import inspect
    assert '"cover.js"' in inspect.getsource(CG.stage_mark)


# ------------------------------------------------------------------ the first seconds
def test_the_first_seconds_are_checked_in_the_form_of_the_film_laws():
    from whatifs import clickrules as CK
    ls = lines(); c = clock(ls)
    assert CK.first_faults(ls, c, [[0.0, "a"], [20.0, "b"], [50.0, "c"]], [{"who": [1], "kind": "scene"}], {"a": {"line": 0}}, "the kettle", "Some Channel") == []
    bad = lines(); bad[1]["hurt"] = False; bad[0]["say"] = "hello and welcome to the film about a quiet cup of tea"; bad[1]["say"] = "the man holds the kettle"; bad[3]["say"] = "please subscribe before it starts"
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
    assert "OPPOSITE" in seen[0][1] and "THE OPENING" in seen[0][2] and book.get("cover_order", purse, dict)["a"]["other"] == "grubb" and len(seen) == 1


def test_a_stage_films_first_act_is_told_the_opening_and_a_cutout_films_is_not(tmp_path, setting):
    from whatifs import comicwrite as CW
    book = CW.Book("S1", str(tmp_path / "w"))
    setting("COMIC_DRAWER", "cutout"); assert CW._click(book) is None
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


def test_a_film_in_youtubes_own_test_keeps_its_cover_for_14_days(monkeypatch):
    """27 Dec 2026: cover B put on in the middle ended YouTube's own Test and Compare. The mark by hand counts from the day it is first seen, his tap from the tap."""
    from whatifs import clickrules as CK
    put = _film(monkeypatch); D = dt.timedelta(days=1); CK.posted("F9", "vid1", NOW - 3 * D)
    core.store().append("Reach", [{"key": f"2026-12-2{d}|vid1", "date": f"2026-12-2{d}", "video_id": "vid1", "impressions": 400, "ctr": 0.015} for d in (4, 5)])
    CK.note("F9", NOW, own_test=True)
    assert CK.after_posting(NOW) == [] and CK.after_posting(NOW + 13.9 * D) == [] and CK.row("F9")["own_test_at"] == core.iso(NOW)
    assert CK.after_posting(NOW + 14.1 * D) == [] and CK.row("F9")["swap"] == {"step": "done", "kept": "YouTube's own test"} and CK.after_posting(NOW + 40 * D) == [], "the viewers chose: never touched again"
    assert put == []


def test_the_card_for_youtubes_own_test_goes_out_once_and_only_with_two_covers(monkeypatch, setting):
    from whatifs import clickrules as CK, notify as NT, packaging as PK, setfilm as SF
    put = _film(monkeypatch, "F8"); H = dt.timedelta(hours=1); CK.posted("F8", "vid1", NOW + H); back = SF._back
    cards = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ab_ready"]
    CK.after_posting(NOW); assert cards() == [], "its public hour has not come"
    monkeypatch.setattr(SF, "_back", lambda p, wd, *w: open(os.path.join(wd, "cover1.jpg"), "wb").write(b"x") and {}); CK.after_posting(NOW + 5 * H); assert cards() == [], "one cover is no test"
    monkeypatch.setattr(SF, "_back", back); CK.after_posting(NOW + 25 * H); CK.after_posting(NOW + 30 * H)
    assert len(cards()) == 1 and "https://studio.youtube.com/video/vid1/edit" in cards()[0]["text"] and "one minute" in cards()[0]["text"] and "NATIVETEST F8" in cards()[0]["buttons"]
    core.store().append("Reach", [{"key": f"2026-12-2{d}|vid1", "date": f"2026-12-2{d}", "video_id": "vid1", "impressions": 400, "ctr": 0.015} for d in (4, 5)])
    assert "nothing of this video" in PK._ab_answer(cards()[0], "NATIVETEST F8") and CK.row("F8")["own_test"] is True and PK.native_test("nobody") == ""
    CK.note("F8", NOW, own_test=False); assert CK.after_posting(NOW + 60 * H) == [("F8", "B")] and put == [("vid1", "cover2.jpg")], "no tap: our own swap after 48 hours as before"


def test_no_card_for_the_test_while_his_switch_is_off(monkeypatch, setting):
    from whatifs import clickrules as CK
    setting("NATIVE_TEST_REMINDER_ON", "FALSE"); _film(monkeypatch); CK.posted("F9", "vid1", NOW - dt.timedelta(hours=5)); CK.after_posting(NOW)
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ab_ready"]


def test_with_the_cell_off_nothing_of_this_runs(monkeypatch, setting):
    from whatifs import clickrules as CK, comicfilm as CF
    setting("CLICK_RULES_ON", "FALSE"); _film(monkeypatch); CK.posted("F9", "vid1", NOW - dt.timedelta(hours=100))
    assert CK.after_posting(NOW) == []
    assert CF.chapters({"chapters": [{"name": str(k), "line": k} for k in range(8)]}, clock(lines(8)))[1][0] < 10
