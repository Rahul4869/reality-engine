"""24 Dec 2026: THE COVERS (thumbnails) of the story Shorts. A story names its cover: a cut of one of the film's pictures, or one picture of its own that is bought when the film has passed its check. A word stands on a thing in the picture and is
never printed by code. The look at the picture judges the cover in the same call; one new try, then the film's first picture. Stand-in makers and eyes only: no key, no network, no money."""
import copy, json, os
import numpy as np, pytest
from PIL import Image, ImageDraw
from whatifs import core, costguard as CG, freemotion as FM, governor as G, models as M, samplekinds as SK, sellers as SL, shorts2 as SH, storycover as COV, storypics as SP, storyrun as STR, storyshort as ST
from whatifs.storyshort import first_list
from tests.test_story_pics import Maker, _pic
from tests.test_story_run import spoken

OWN = {"shoes": "", "float": "", "repair": "", "take-back": "", "deleted": "MISS YOU", "photo-of-tomorrow": "NOT YET", "one-day-back": ""}      # a picture of its own, and the word in it
CUT = {"stop-time": (1, ""), "invisible": (3, ""), "the-reply": (1, "UNSENT"), "double": (3, ""), "voices": (1, ""), "dreams": (1, ""), "three-wishes": (1, ""), "talk-to-animals": (1, ""), "hundred-feet-tall": (1, ""), "the-powers": (1, ""), "shadow": (1, ""), "fly-unseen": (1, "")}      # cut from the film's picture of this shot
RED, BLUE = (230, 20, 20), (20, 40, 200)
YES = {"sees": "a thing", "clear": "yes", "huge": "yes", "whole": "yes", "word": "", "box": [0.1, 0.1, 0.9, 0.9], "draw": ""}

def tale(n): return next(copy.deepcopy(st) for st in first_list() if st["id"] == n)
def fine(faults=(), **c): return {"count": "", "faults": [{"kind": k, "what": "there"} for k in faults], "appeal": 7, "draw": "", "cover": {**YES, **c}}

@pytest.fixture
def eye(monkeypatch):
    """The one look: its answers in their order, the last one again and again."""
    class Eye:
        def __init__(self): self.asked, self.sent, self.line = [], [], [fine()]
    e = Eye()
    def look(system, prompt, images, episode=None, roles=None):
        e.asked.append(prompt); e.sent.append(images); a = e.line.pop(0) if len(e.line) > 1 else e.line[0]
        if isinstance(a, Exception): raise a
        return a
    monkeypatch.setattr(M, "ask_vision", look); return e

@pytest.fixture
def job(monkeypatch, tmp_path, eye):
    """A film that is made: its pictures lie in its folder, each another colour; its makers are stand-ins, the money says yes. go(st) = its cover's end: (file, note)."""
    class Job: bought, asked, says, wd = [], [], (True, ""), str(tmp_path)
    j = Job(); j.bought, j.asked = [], []; SP._FILM.clear()
    class Kept(Maker):
        def pictures(self, st, want, refs):
            j.bought.append((want[0][1], refs)); return {} if "pictures" in self.gone else {want[0][0]: [self._file(want[0][0], "png")]}
    j.makers = lambda ep, wd: [Kept("stand-in", tmp_path)]
    monkeypatch.setattr(SP, "makers", lambda ep, wd: j.makers(ep, wd)); monkeypatch.setattr(STR, "rest", lambda ep, need: j.asked.append(need) or j.says)
    def go(st, said=None):
        for k in range(1, len(ST.shots(st)) + 1): Image.new("RGB", (768, 1360), (10 * k % 250, 90, 60)).save(tmp_path / f"f{k - 1}.png")
        for f in st["figures"]: _pic(tmp_path / f"sheet_{f['id']}.png")      # its people, as the film left them
        t = COV.wanted(st)
        if said and t: SP._count("SHCOV")["picture"][t["shot"]] = ("p.png", said)
        now = tmp_path / "cover.jpg"; Image.new("RGB", (9, 16)).save(now); return COV.finish(st, "SHCOV", str(tmp_path), str(now))
    j.go = go; return j

def _colour(path): return Image.open(path).convert("RGB").resize((1, 1)).getpixel((0, 0))
def _is_shot(path, k): return all(abs(a - b) < 6 for a, b in zip(_colour(path), (10 * k % 250, 90, 60)))
def _kept(**c): return {"faults": [], "appeal": 7.0, "draw": "", "cover": COV.answer({**YES, **c})}


# ------------------------------------------------------------------ 1: what a story may name
def test_a_cover_may_be_a_cut_of_a_shot_or_a_picture_of_its_own():
    a = COV.wanted(tale("stop-time")); assert a["shot"] == 1 and a["own"] is None and a["area"] == {"x": 0.5, "y": 0.345, "w": 0.68} and COV.pictures(tale("stop-time")) == 1
    b = COV.wanted(tale("deleted")); assert b["own"]["figures"] == ["YOU"] and "MISS YOU" in b["own"]["start"] and b["word"] == "MISS YOU" and b["area"] == COV.WHOLE and COV.pictures(tale("deleted")) == 2

def test_a_story_as_the_writer_hands_it_in_has_the_whole_picture_and_a_word_only_where_the_picture_has_it():
    st = dict(tale("stop-time"), id="of-the-writer"); st["thumb"] = {"shot": 1, "words": "TOO LATE"}; t = COV.wanted(st); assert t["word"] == "" and t["area"] == COV.WHOLE and t["own"] is None      # nothing in the picture says so: it is not asked for, and nobody prints it
    ST.shots(st)[0]["start"] += " On the truck in red: TOO LATE."; assert COV.wanted(st)["word"] == "TOO LATE"
    st.pop("thumb"); assert COV.wanted(st) is None and COV.pictures(st) == 0 and COV.word(st, 1) == ""

@pytest.mark.parametrize("n", [*OWN, *CUT, "writer"])
def test_no_word_is_ever_printed_on_a_cover_by_code(monkeypatch, tmp_path, n):
    st = tale(n if n != "writer" else "shadow"); real, said = SH.cover, []
    if n == "writer": st.update(id="w", screen="SHE SEES YOU"); st.pop("thumb")
    p = tmp_path / "p.png"; Image.new("RGB", (768, 1360), (200, 90, 40)).save(p); monkeypatch.setattr(SH, "cover", lambda f, t, o: said.append(t) or real(f, t, o))
    cov = STR.cover_file(st, {"pictures": [str(p)] * len(ST.shots(st)), "clips": []}, "SHCOV", str(tmp_path)); a = np.asarray(Image.open(cov), dtype=int)
    assert said == [""] and a.reshape(-1, 3).std(0).max() < 2      # one plain colour: no letter lies on it

def test_the_picture_with_the_word_is_ordered_with_it_and_every_other_one_without_letters():
    st = tale("the-reply")
    for short in (False, True): w = SP.picture_words(st, 1, short=short); assert "One thing alone is written in it: UNSENT, spelled exactly so" in w and "no text, no letters" not in w and "no text, no letters" in SP.picture_words(st, 2, short=short)
    st["thumb"]["words"] = ""; assert "no text, no letters" in SP.picture_words(st, 1)


# ------------------------------------------------------------------ 3: each page shows the lines 260 to 1660 of 1920 (L165), and the named thing is whole in it
@pytest.mark.parametrize("size", [(768, 1360), (768, 1376), (1152, 2048)])
@pytest.mark.parametrize("box", [(0.3, 0.3, 0.7, 0.6), (0.0, 0.0, 0.5, 0.3), (0.5, 0.7, 1.0, 1.0), (0.05, 0.4, 0.95, 0.6), (0.4, 0.1, 0.6, 0.8), (0.2, 0.0, 0.8, 0.7)])
def test_the_middle_of_a_cut_holds_the_whole_named_thing(size, box):
    im = Image.new("RGB", size, BLUE); w, h = size; at = [round(box[0] * w), round(box[1] * h), round(box[2] * w) - 1, round(box[3] * h) - 1]; ImageDraw.Draw(im).rectangle(at, fill=RED)
    p = COV.cut(im, {"box": list(box)}); assert abs(p.width / p.height - 9 / 16) < 0.004
    m = p.height * COV.EDGE; a = np.asarray(p, dtype=int); red = (a[:, :, 0] > 180) & (a[:, :, 2] < 90); mid = red[int(np.floor(m)):int(np.ceil(p.height - m))]; assert mid.sum() >= 0.985 * (at[2] - at[0] + 1) * (at[3] - at[1] + 1)      # no part of it is outside what the page shows

@pytest.mark.parametrize("n", CUT)
def test_the_named_place_of_every_cut_of_ours_is_what_the_page_shows(n):
    t = COV.wanted(tale(n)); size = (768, 1360); left, top, wide, high = COV.window(size, t["area"]); x0, y0, x1, y1 = COV._box(t["area"], size)
    assert left - 1 <= x0 and x1 <= left + wide + 1 and top + high * COV.EDGE <= y0 + 1 and y1 <= top + high * (1 - COV.EDGE) + 1 and wide >= 0.6 * 768 and top > -1 and top + high < 1361      # and nothing has to be filled up

def test_the_whole_picture_is_taken_as_it_is(tmp_path): assert COV.cropped("a.png", COV.WHOLE, str(tmp_path)) == "a.png" == COV.cropped("a.png", None, str(tmp_path))


# ------------------------------------------------------------------ 2: the one look, in the same call
def test_the_look_at_the_shots_picture_judges_the_cover_in_the_same_call(eye, tmp_path):
    st = tale("the-reply"); p = _pic(tmp_path / "a.png", size=(768, 1360)); eye.line = [fine(word="UNSENT", box=[0.1, 0.2, 0.9, 0.8])]; said = SP.look(p, st, 1, p, "SHCOV")
    assert len(eye.asked) == 1 and len(eye.sent[0]) == 3 and "Picture 3 is the COVER" in eye.asked[0] and "UNSENT should stand there" in eye.asked[0] and "The word UNSENT stands written in it, and that is right" in eye.asked[0] and "the brother's face in the round window" in eye.asked[0]
    import base64, io
    assert Image.open(io.BytesIO(base64.b64decode(eye.sent[0][2][1]))).size == (339, 438) and said["cover"] == {"clear": True, "huge": True, "whole": True, "sees": "a thing", "word": "UNSENT", "box": [0.1, 0.2, 0.9, 0.8], "draw": ""} and json.loads(json.dumps(said)) == said
    SP.look(p, st, 2, None, "SHCOV"); assert "COVER" not in eye.asked[1] and len(eye.sent[1]) == 1 and "written in it" not in eye.asked[1]      # another shot is looked at as before
    SP.look(p, tale("deleted"), 1, None, "SHCOV"); assert "COVER" not in eye.asked[2]                                                            # its cover is a picture of its own

@pytest.mark.parametrize("said", [None, "yes", {}, {"clear": "yes"}])
def test_an_answer_without_the_cover_is_no_answer_about_it(eye, tmp_path, said):
    eye.line = [dict(fine(), cover=said)]; r = SP.look(_pic(tmp_path / "a.png"), tale("stop-time"), 1, None, "SHCOV"); assert "cover" not in r and r["faults"] == [] and len(eye.asked) == 1

def test_a_good_cut_costs_nothing_more(job, eye):
    p, note = job.go(tale("the-reply"), _kept(word="UNSENT")); assert note["status"] == "good" and note["bought"] == 0 and job.bought == job.asked == eye.asked == [] and _is_shot(p, 1) and os.path.basename(p) == "cover.jpg"

@pytest.mark.parametrize("k,bad", [("word", {"word": "UNSNET"}), ("word", {"word": ""}), ("clear", {"clear": "no", "word": "UNSENT"})])
def test_a_cover_that_is_not_good_gets_one_new_picture(job, eye, k, bad):
    eye.line = [fine(word="UNSENT")]; p, note = job.go(tale("the-reply"), _kept(**bad, draw="the word larger"))
    assert note["status"] == "good" and note["bought"] == 1 == len(job.bought) == len(eye.asked) == len(job.asked) and not _is_shot(p, 1); w = job.bought[0][0]; assert w.startswith("the word larger.") and "UNSENT, spelled exactly so" in w and COV.FRAME in w

def test_after_the_one_new_try_the_films_first_picture_is_the_cover(job, eye):
    eye.line = [fine(clear="no")]; p, note = job.go(tale("invisible"), _kept(clear="no")); assert note["status"] == "the film's first picture" and note["bought"] == 1 and len(eye.asked) == 1 and _is_shot(p, 1)
    eye.line = [fine(word="UNSNET")]; p, note = job.go(tale("the-reply"), _kept(word="UNSNET")); assert note["status"] == "the film's first picture" and _is_shot(p, ST.pictures(tale("the-reply"))[1])      # its first picture has the word in it, spelled wrongly: the next one has none

def test_a_thing_that_is_cut_off_or_small_is_cut_once_more_and_no_picture_is_bought(job, eye):
    p, note = job.go(tale("stop-time"), _kept(whole="no", box=[0.05, 0.3, 0.6, 0.8])); assert note["status"] == "kept with a note" and "its one thing is cut off" in note["why"] and note["bought"] == 0 and not job.bought and eye.asked == [] and _is_shot(p, 1)      # K83: cut nearer by code, with no second look and no new picture
    t = COV.wanted(tale("stop-time")); a = COV._nearer(t, _kept(whole="no", box=[0.05, 0.3, 0.6, 0.8])); assert a["box"][0] <= 0.05 and a["box"][2] >= 0.6 and a["box"][1] <= 0.3 and a["box"][3] >= 0.8
    assert COV._nearer(t, _kept(whole="no", box=None)) is None and COV._nearer(t, _kept(clear="no")) is None and COV._nearer(t, dict(_kept(whole="no"), faults=[("hand", "six")])) is None

def test_a_cut_nobody_looked_at_stands_as_the_paper_has_it(job, eye):
    eye.line = [RuntimeError("out")]; p, note = job.go(tale("stop-time")); assert note["status"] == "not looked at" and _is_shot(p, 1) and not job.bought


# ------------------------------------------------------------------ 1b: the picture of its own
def test_its_own_picture_is_bought_from_the_films_maker_and_looked_at_once(job, eye):
    eye.line = [fine(word="NOT YET")]; st = tale("photo-of-tomorrow"); p, note = job.go(st); assert note == {"status": "good", "why": "", "answer": COV.answer({**YES, "word": "NOT YET"}), "bought": 1} and len(job.bought) == len(eye.asked) == 1 and not _is_shot(p, 1)
    w, refs = job.bought[0]; assert COV.wanted(st)["own"]["start"] in w and "NOT YET, spelled exactly so" in w and "no text, no letters" not in w and "The place: a dark bedroom at midnight" in w and refs[COV.KEY].endswith("cast_YOU-MAYOR.jpg")
    c = SP._count("SHCOV"); assert c["asked"] and c["most"] == pytest.approx(c["spent"] + SL.usd("pic_google") * core.S("USD_INR", float)) and job.asked == [pytest.approx(SL.usd("pic_google") * core.S("USD_INR", float) + STR.look_inr())]

@pytest.mark.parametrize("first", [{"faults": ["hand"]}, {"faults": ["text"]}, {"clear": "no"}, {"word": "NOT YTE"}])
def test_its_own_picture_with_a_fault_gets_one_new_try_and_no_third(job, eye, first):
    eye.line = [fine(**{"word": "NOT YET", **first}), fine(word="NOT YET")]; _p, note = job.go(tale("photo-of-tomorrow")); assert note["status"] == "good" and note["bought"] == 2 == len(job.bought) == len(eye.asked) - (first.get("faults") == ["hand"])      # a hand that is broken is looked at a second time (storypics.GRAVE)
    job.bought.clear(); eye.asked.clear(); eye.line = [fine(**{"word": "NOT YET", **first})]; p, note = job.go(tale("photo-of-tomorrow")); assert note["status"] == "the film's first picture" and len(job.bought) == 2 and len(eye.asked) in (2, 4) and _is_shot(p, 1)

def test_where_the_money_says_no_nothing_is_bought_and_the_first_picture_is_the_cover(job, eye):
    job.says = (False, "the film's own ceiling leaves Rs 2"); p, note = job.go(tale("shoes")); assert note["status"] == "the film's first picture" and "leaves Rs 2" in note["why"] and job.bought == eye.asked == [] and len(job.asked) == 1 and _is_shot(p, 1)

def test_a_picture_nobody_looked_at_is_never_a_cover(job, eye):
    eye.line = [RuntimeError("out")]; p, note = job.go(tale("shoes")); assert note["status"] == "the film's first picture" and len(job.bought) == 1 and _is_shot(p, 1)

def test_no_sheet_of_a_person_is_drawn_for_a_cover(job, eye, tmp_path):
    st = tale("shoes"); job.go(st); job.bought.clear(); os.remove(tmp_path / "sheet_YOU.png"); SP._FILM.clear(); eye.asked.clear(); Image.new("RGB", (9, 16)).save(tmp_path / "now.jpg")
    _p, note = COV.finish(st, "SHCOV", str(tmp_path), str(tmp_path / "now.jpg")); assert note["status"] == "the film's first picture" and job.bought == eye.asked == [] and not os.path.exists(tmp_path / "sheet_YOU.png")

def test_no_time_and_a_pause_buy_nothing(job, monkeypatch, setting):
    monkeypatch.setattr(SH, "time_left_min", lambda: 4.0); assert job.go(tale("shoes"))[1]["status"] == "the film's first picture" and not job.bought
    monkeypatch.setattr(SH, "time_left_min", lambda: None); setting("PAUSED", "TRUE"); assert "paused" in job.go(tale("shoes"))[1]["why"] and not job.bought

def test_a_film_that_opens_another_way_gets_the_papers_picture_as_a_cover_of_its_own(job, eye):
    st = tale("stop-time"); was = ST.shots(st)[0]["start"]; ST.shots(st)[0]["start"] = "Something else altogether."; t = COV.wanted(st); assert t["own"]["start"] == was and t["area"] == COV.WHOLE and COV.area(st) is None and COV.pictures(st) == 2
    _p, note = job.go(st); assert note["status"] == "good" and was in job.bought[0][0]

def test_the_real_buy_is_inside_the_films_own_money(monkeypatch, tmp_path, eye, setting):
    """The bought maker itself, its seller a stand-in: the film had used all its plan gave it, and the month said yes to this one picture."""
    SP._FILM.clear(); st = tale("shoes"); setting("PAUSED", "FALSE"); monkeypatch.setattr(SP, "makers", lambda ep, wd: [SP.StandIn(ep, wd)]); monkeypatch.setattr(STR, "rest", lambda ep, need: (True, "")); got = []
    c = SP._count("SHCOV"); c.update(st=st, most=300.0, spent=300.0, asked=True); c["tried"] = {("picture", k) for k in ST.pictures(st)} | {("clip", k) for k in ST.filmed(st)}
    for k in range(len(ST.shots(st))): _pic(tmp_path / f"f{k}.png", k)
    for f in st["figures"]: _pic(tmp_path / f"sheet_{f['id']}.png")
    monkeypatch.setattr(SL, "buy", lambda kind, words, ep, path, start=None, refs=(), seed=None: got.append((kind, words)) or _pic(path, 3)); eye.line = [fine(clear="no"), fine()]
    _p, note = COV.finish(st, "SHCOV", str(tmp_path), "now.jpg"); assert note["status"] == "good" and note["bought"] == 2 and [k for k, _w in got] == ["pic_google"] * 2 and c["spent"] <= 300 + 2 * SL.usd("pic_google") * core.S("USD_INR", float) + 0.01


# ------------------------------------------------------------------ after the check, never for a film that is held; 4: it goes up as before; 5: old films
def _over(monkeypatch, tmp_path, ok, st):
    from whatifs import dash as DS, ladder as LAD, stranger as STRG
    done, kept, handed = [], [], []; monkeypatch.setattr(COV, "finish", lambda s, ep, wd, now: done.append(ep) or (str(tmp_path / "cover.jpg"), {"status": "good", "why": "", "answer": None, "bought": 1}))
    monkeypatch.setattr(SH, "_keep_master", lambda ep, out, cov, now: kept.append(cov) or {"made": "now", "sha": "x"}); monkeypatch.setattr(SH, "_hand_over", lambda rec, sc, out, cov, *a, **k: handed.append(cov) or {"status": "OUT"}); monkeypatch.setattr(SH, "_file_hold", lambda *a, **k: {"status": "HELD"})
    monkeypatch.setattr(SH, "_put", lambda rec: None); monkeypatch.setattr(DS, "put_thumb", lambda *a, **k: True); monkeypatch.setattr(LAD, "keep", lambda *a, **k: ""); monkeypatch.setattr(LAD, "enter", lambda *a, **k: None)
    good, bad = ({"ok": o, "failed": [] if o else [("story_film", "broken")], "rows": [{"feature": "story_film", "status": "PASS" if o else "FAIL", "evidence": ""}]} for o in (True, False)); v = spoken(st)
    rec = STR._over({"id": "SHCOV", "title": st["title"]}, {"title": st["title"]}, st, v, STR.plan(st, v), {"path": "film.mp4", "cover": "free.jpg", "seconds": 45.0, "clips": 3, "loop_diff": 0.0}, good, good if ok else bad, {}, "SHCOV", "", str(tmp_path), True, core.now_utc())
    return done, kept, handed, rec

def test_the_cover_is_finished_after_the_check_and_goes_the_way_every_cover_goes(monkeypatch, tmp_path):
    done, kept, handed, rec = _over(monkeypatch, tmp_path, True, tale("shoes")); assert done == ["SHCOV"] and kept == handed == [str(tmp_path / "cover.jpg")] and json.loads(rec["stranger"])["cover"]["status"] == "good"

def test_nothing_is_paid_for_the_cover_of_a_film_that_is_not_posted(monkeypatch, tmp_path):
    done, kept, handed, _r = _over(monkeypatch, tmp_path, False, tale("shoes")); assert done == [] and kept == ["free.jpg"] and handed == []

def test_an_old_film_without_a_thumb_keeps_its_cover_and_costs_nothing(job, eye, tmp_path):
    st = tale("dreams") if any(x["id"] == "dreams" for x in first_list()) else dict(tale("shadow"), id="old"); st.pop("thumb", None); st["screen"] = "SHE FELT IT"; k, w = STR.cover_of(st); assert w == "" and k in ST.pictures(st)
    p, note = job.go(st); assert note is None and p == str(tmp_path / "cover.jpg") and not job.bought and not eye.asked and COV.area(st) is None


# ------------------------------------------------------------------ 6: every film of the list
def test_all_films_of_the_list_have_the_covers_of_the_paper():
    st = {x["id"]: x for x in first_list()}; assert set(OWN) | set(CUT) == set(st)
    for n, w in OWN.items(): t = COV.wanted(st[n]); assert t["own"] and t["word"] == w == st[n]["thumb"]["words"] and set(t["own"]["figures"]) <= {f["id"] for f in st[n]["figures"]} and (not w or w in t["own"]["start"]), n
    for n, (k, w) in CUT.items(): t = COV.wanted(st[n]); assert t["own"] is None and (t["shot"], t["word"]) == (k, w) and k in ST.pictures(st[n]) and COV.area(st[n]) and not ST.laid(st[n], k), n
    assert all(t["thing"] != "what it is about" and '"' not in t["thing"] for t in map(COV.wanted, st.values())) and len({t["thing"] for t in map(COV.wanted, st.values())}) == len(st)

@pytest.mark.parametrize("n", OWN)
def test_every_order_of_a_cover_passes_the_makers_doors(n):
    from whatifs import storydraw as DRAW
    st = tale(n); t = COV.wanted(st); one = COV._alone(st, t, t["own"]); w, s = SP.picture_words(one, 1), SP.picture_words(one, 1, short=True)
    assert w.isascii() and s.isascii() and len(s) < SK.text_most("pic_google") and FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": s}, "scene")[1] == "" and t["own"]["start"] in w and COV.FRAME in w and DRAW._why(t["own"]["start"]) is None
    assert ("spelled exactly so" in w) is bool(OWN[n]) and all(any(f in x["figures"] for x in ST.shots(st)) for f in t["own"]["figures"])      # its people have their sheets from the film


# ------------------------------------------------------------------ the money
def test_two_covers_cost_at_most_twenty_three_rupees_and_stand_in_the_films_plan(setting):
    setting("STORY_ON", "TRUE"); pic = SL.usd("pic_google") * core.S("USD_INR", float); assert 2 * (pic + STR.look_inr()) <= 23.0      # our own plan figure, no stop: 17 stood on a look price guessed on 24 December; LOOK_TOK was measured on 33 real looks (30 Dec 2026) and is three times that
    line = lambda n: next((x for x in CG.lines("short", fmt="D", shots=STR.plan(tale(n), spoken(tale(n)))["shots"], seconds=45.0) if x["key"] == "cover"), None); assert line("shoes")["n"] == 2 and line("stop-time")["n"] == 1 and line("shoes")["stage"] == "visuals" and 2 * pic < line("shoes")["inr"] <= 23.0
    old = dict(tale("shadow"), id="old"); old.pop("thumb"); assert not any(x["key"] == "cover" for x in CG.lines("short", fmt="D", shots=STR.plan(old, spoken(old))["shots"], seconds=45.0)) and any(x["key"] == "cover" and x["n"] == 1 for x in CG.lines("short", fmt="D"))
