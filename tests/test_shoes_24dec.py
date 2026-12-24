"""SHOES and FLOAT (24 Dec 2026): the first and the third film of the new channel, SET_RULES_V2.md sections A and B, SHOES as SHOES_CHANGES_24DEC.md cut it. The paper's spoken lines stand frozen here, row by row: a film says them word for word."""
import json, os, re
import pytest
from whatifs import core, filmjudge as FJ, freemotion as FM, samplekinds as SK, storycold as COLD, storylayer as LAY, storypics as SP, storyrun as STR, storyshort as ST, storysound as SS
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures
from tests.test_story_run import spoken
from whatifs.packaging import natural_issues
from whatifs.storyshort import cast, first_list      # as they ship (tests/conftest.py)

EIGHT = ["shoes", "stop-time", "float", "take-back", "invisible", "hundred-feet-tall", "boss", "read-minds"]      # help desk 4, 24 Dec
PAPER = {      # id: (title, plain title), (words, seconds, shots), the pictures the music runs through, the small line, who is drawn once for the film, the paper's rows
    "shoes": (("What If Your Shoes Gave Away Your Crush?", "What If Your Shoes Pointed At The One You Love?"), (58, 35.6, 17), (11, 14), "YOUR SHOES POINT AT YOUR CRUSH", {"COLLEAGUE"}, [
        ("NARRATOR", "Your shoes always point at the one you love."),
        ("NARRATOR", "And anyone can look down."),
        ("NARRATOR", "His point at the boss."),
        ("NARRATOR", "The boss's point at his own picture."),
        ("NARRATOR", "So you walk past Maya like this."),
        ("NARRATOR", "You hide your foot in a bin."),
        ("NARRATOR", "Then you look at Maya's."),
        ("NARRATOR", "They point at... Tom. Of course. Tom."),
        ("NARRATOR", "Tom leaves."),
        ("YOU", "Oh."),
        ("MAYA", "Don't. My turn.")]),
    "float": (("What If Every Lie Made You Float?", "What If You Floated Every Time You Lied?"), (48, 45.6, 21), (19, 21), "What If Every Lie Made You Float?", {"MOTHER", "FATHER", "GRANDMOTHER"}, [
        ("YOU", "Mmm! Delicious!"),
        ("NARRATOR", "Every lie lifts you off the floor."),
        ("NARRATOR", "Only the truth brings you down."),
        ("NARRATOR", "And tonight you meet her parents."),
        ("YOU", "It tastes like socks."),
        ("NARRATOR", "Only Maya never lies."),
        ("MOTHER", "I'm not offended."),
        ("FATHER", "I like him."),
        ("GRANDMOTHER", "I'm forty-five."),
        ("YOU", "Do you love me?"),
        ("MAYA", "...No."),
        ("YOU", "I don't love you either."),
        ("GRANDMOTHER", "Forty-six!")]),
}
TWO = list(PAPER)
OTHER_ORANGE = re.compile(r"\b(?:amber|copper|ginger|rust\w*|peach|pumpkin|tangerine|carrot|apricot|terracotta|brick)\b", re.I)

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list)

def raw(n): return json.loads(ST._file(os.path.join("first", n + ".json")))
def tale(n): return ST.read(raw(n))


def test_the_eight_films_are_told_in_the_order_help_desk_4_ruled():
    assert json.loads(ST._file("first.json"))["stories"] == [n + ".json" for n in EIGHT] and [st["id"] for st in first_list()] == EIGHT and {st["set"] for st in first_list()} == {"set-one"}

@pytest.mark.parametrize("n", TWO)
def test_it_reads_whole_and_nothing_in_it_is_broken(n):
    f, st = raw(n), tale(n); assert st["id"] == n and ST.broken(ST.faults(st)) == [] and ST.shots(st)[0]["hero"] and SP._other_opening(st) and SP._other(st)["opened"].startswith("opening 2") and st["own_question"] == f["own_question"] and not ST.laid(SP._other(st), 1)      # another first picture is drawn anew: it is never laid from the pieces of the one before it
    a, b = ST.shots(st), [{"place": y["place"], **x} for y in f["beats"] for x in y["shots"]]; assert len(a) == len(b) and all(x[k] == y[k] for x, y in zip(a, b) for k in ("start", "act", "end", "camera", "place", "figures", "seconds")) and all(x.get(k) == y[k] for x, y in zip(a, b) for k in ("crowd", "part", "like", "same") if y.get(k))
    assert [x["words"] for x in st["figures"]] == [x["words"] for x in f["figures"]] and [x["words"] for x in st["places"]] == [x["words"] for x in f["places"]] and {x["place"] for x in a} == {x["id"] for x in st["places"]}
    assert st["openings"][0]["say"] == ST.spoken(st)[0]["say"] and st["openings"][0]["picture"] == a[0]["start"] and st["topic_words"] == f["topic_words"]

@pytest.mark.parametrize("n", TWO)
def test_every_line_is_the_papers_word_for_word_in_its_own_voice(n):
    st = tale(n); said = ST.spoken(st); rows = PAPER[n][5]; assert " ".join(l["say"] for l in said) == " ".join(t for _w, t in rows) and (st["title"], st["other_title"]) == PAPER[n][0]
    assert {w: " ".join(l["say"] for l in said if l["who"] == w) for w in {l["who"] for l in said}} == {w: " ".join(t for v, t in rows if v == w) for w in {v for v, _t in rows}} and all(o["say"] == rows[0][1] for o in st["openings"])
    assert all(next(f["voice"] for f in st["figures"] if f["id"] == l["who"]) in ST.VOICES for l in said if l["who"] != ST.NARRATOR)

def test_the_shoes_open_a_second_time_in_the_same_doorway():
    """When the first picture is not understood only the picture changes, never its act: another scene there would order a clip of a hand on a door frame that is not in the picture."""
    st = SP._other(tale("shoes")); x = ST.shots(st)[0]; assert "door frame" in x["end"] and "frame of the open door" in x["start"] and "doorway" in x["start"] and x["start"] != ST.shots(tale("shoes"))[0]["start"]

def test_four_lines_of_the_shoes_are_spoken_as_they_were_chosen_by_ear():
    """24 Dec 2026: heard alone in several tones (the voice test); a warning, his dignity, a little hope, and the name that hurts."""
    tone = {l["say"]: l["tone"] for l in ST.spoken(tale("shoes"))}; assert [tone[s] for s in ("And anyone can look down.", "So you walk past Maya like this.", "Then you look at Maya's.", "They point at... Tom.")] == ["calm", "calm", "soft", "breaking"]

@pytest.mark.parametrize("n", TWO)
def test_it_is_long_enough_to_be_let_out_and_no_second_of_it_is_too_full(n):
    st = tale(n); sec = ST.seconds(st); assert (sum(ST._words(l["say"]) for l in ST.spoken(st)), sec, len(ST.shots(st))) == PAPER[n][1]
    assert ST.LEN_S[0] + 0.3 <= sec <= 49 and sec == round(sum(x["seconds"] for x in ST.shots(st)), 1) and ST.shots(st)[0]["seconds"] >= ST.FIRST_S and max(x["seconds"] for x in ST.shots(st)) < 4.5      # a finished film under storyshort.HOLD_S[0] is held (storyshort.held); the words fit into the planned time
    assert len(ST.filmed(st)) <= int(core.DEFAULTS["STORY_CLIPS"][0]) and len(ST.pictures(st)) <= ST.PICTURES

def test_the_first_film_pays_for_people_only_and_its_feet_are_moved_by_code():
    """Nine pictures and eight clips (the new opening is one more of each, help desk 4, 24 Dec): what no maker holds (feet that turn on the frame of the squeak, three things on one line) is laid together from drawn pieces (storylayer) and costs nothing."""
    st = tale("shoes"); laid = [k for k in range(1, 18) if ST.laid(st, k)]; assert laid == [3, 4, 8, 9, 10, 11, 13, 16, 17] and ST.pictures(st) == [1, 2, 5, 6, 7, 8, 12, 14, 15] and ST.filmed(st) == [1, 2, 5, 6, 7, 12, 14, 15] and all(ST.shots(st)[k - 1]["figures"] for k in ST.filmed(st))

def test_a_finished_story_may_be_as_short_as_its_paper_and_every_other_short_keeps_the_judges_line(monkeypatch, tmp_path):
    """The writer may go down to 28 s and the paper check down to 26: the finished film was held under 45, then under 40, paid for and never shown (LESSONS_IN_CODE_24DEC.md, 3)."""
    from tests.test_story_run import GOODM, _judged
    def seen(sec): monkeypatch.setattr(FJ, "measures", lambda p, script="": dict(GOODM, length_s=sec)); monkeypatch.setattr(FJ, "still_time", lambda p: 10.0); return STR.seen({"path": "x"}, "a b", "SHD1")[0]
    assert seen(43.0) == seen(34.6) == seen(26.0) == "" and "25 s long (26 to" in seen(25.0) and "59.5 s is the most" in seen(60.0) and "80 s long (26 to" in seen(80.0)
    judged = lambda sec, **k: _judged(monkeypatch, tmp_path, {"length_s": sec}, **k)[0][0]; assert [judged(x) for x in (43.0, 34.6, 25.0, 80.0, None)] == ["pass", "pass", "fail", "fail", "fail"] and judged(43.0, slate="s1") == "fail"

@pytest.mark.parametrize("n", TWO)
def test_it_has_two_titles_and_one_want_that_is_asked_early_and_answered_late(n):
    st = tale(n); q, k = st["one_question"], len(st["beats"]); assert all(t.startswith("What If ") and len(t) <= 60 and not natural_issues(t) for t in (st["title"], st["other_title"])) and COLD._other_title(st, st["title"]) == st["other_title"]
    assert q["question"].endswith("?") and 1 <= q["asked"] <= 3 and q["answered"] >= k - 2
    assert not re.search(r"neighbour|colour|\bgrey|favourite|whilst|\bmum\b|metre|cosy", " ".join([ST.text(st), st["title"], st["other_title"], st["own_question"], st["send_to"]]), re.I)      # American

@pytest.mark.parametrize("n", TWO)
def test_the_music_comes_in_once_and_every_sound_is_a_recording_of_the_library(n):
    st, f = tale(n), raw(n); by = [b["sound"]["music"] for b in st["beats"] for _x in b["shots"]]; a, z = PAPER[n][2]; assert {k for k, m in enumerate(by, 1) if m == "bed"} == set(range(a, z + 1)) and set(by) == {"out", "bed"}
    for b, r in zip(st["beats"], f["beats"]):
        assert len(r["sound"]["hits"]) <= 6 and all(0 <= h["at"] < b["shots"][h["shot"] - 1]["seconds"] for h in r["sound"]["hits"]) and [(h["what"], h["shot"], h["at"]) for h in b["sound"]["hits"]] == [(h["what"], h["shot"], h["at"]) for h in r["sound"]["hits"]]
    gone = {h["what"] for b in st["beats"] for h in b["sound"]["hits"]} - set(SS.placed()); assert not gone, gone
    rooms = [b["sound"]["room"] for b in f["beats"] if b["sound"]["room"]]; assert rooms and all(SS.library().get(SS.place(x), {}).get("place") for x in rooms)

@pytest.mark.parametrize("n", TWO)
def test_its_people_are_the_kept_ones_and_only_a_new_one_is_drawn(n, road, tmp_path):
    st = tale(n); kept = {c["id"]: c for c in cast()}; new = {f["id"] for f in st["figures"]} - set(kept); assert new == PAPER[n][4] and all(f[k] == kept[f["id"]][k] for f in st["figures"] if f["id"] in kept for k in ("who", "voice", "words"))
    others = {f["id"] for o in os.listdir(os.path.join(ST.DATA, "first")) if o != n + ".json" for f in raw(o[:-5])["figures"]}; assert not new & others      # nobody else in another film has this id
    by, _go = road(st); assert set(SP.sheets(st, "SHST", str(tmp_path), by)) == {f["id"] for f in st["figures"]} and by[1].asked == []

@pytest.mark.parametrize("n", TWO)
def test_every_word_that_goes_to_a_maker_passes_its_door(n):
    st = tale(n)
    for k, x in enumerate(ST.shots(st), 1):
        w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.text_most("pic_google") and x["act"].rstrip(".") in c, (n, k)
        assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (n, k)
    pl = STR.plan(st, spoken(st)); assert STR.topic_line(st) == PAPER[n][3] and STR.cover_of(st)[0] in ST.pictures(st) and len(pl["shots"]) == len(ST.shots(st))

def test_the_sock_is_the_only_orange_thing_in_shoes():
    st = tale("shoes"); every = [x["words"] for x in st["figures"] + st["places"]] + [o["picture"] for o in st["openings"]] + [x.get(k, "") for x in ST.shots(st) for k in ("start", "act", "end", "part", "crowd")]; n = 0
    for t in every: n += len(re.findall("orange", t, re.I)); assert not re.sub(r"orange (?:knitted )?sock", "", t, flags=re.I).lower().count("orange") and not OTHER_ORANGE.search(t), t
    assert n > 20

def test_the_other_sock_looks_out_of_the_handbag_in_the_last_picture_of_float():
    hits = [k for k, x in enumerate(ST.shots(tale("float")), 1) if "handbag looks the toe" in x["start"]]; assert hits == [21]

def _frame(st, k, t): lay = ST.laid(st, k); return LAY.frame(lay, LAY.ground(LAY.file(lay["ground"])), t)

def test_in_shoes_the_line_is_one_picture_with_and_without_tom():
    """Her boots do not move by a hair while he walks out, and the bare line goes on in the very picture he has left."""
    import numpy as np
    st = tale("shoes"); x = ST.shots(st); assert "CREAM" in x[8]["start"] and "CREAM" in x[9]["start"] and "CREAM" not in x[10]["start"] and {ST.laid(st, k)["ground"] for k in (9, 10, 11)} == {"shoes/line.jpg"}
    there, gone, bare = _frame(st, 10, 0.0), _frame(st, 10, x[9]["seconds"]), _frame(st, 11, 0.0); d = np.abs(gone.astype(int) - bare).max(2); assert d.mean() < 0.2 and (d > 16).mean() < 0.001 and np.array_equal(there[1800:], gone[1800:]) and np.abs(there[:1700].astype(int) - gone[:1700]).mean() > 8
    assert np.abs(_frame(st, 9, 0.5).astype(int) - there).mean() < 0.5      # the picture he stood in before the view went up

def test_in_shoes_every_squeak_falls_on_the_turn_that_makes_it():
    """In one shot a piece begins to turn, or to move, within a tenth of a second of its sound."""
    st = tale("shoes"); k = 0; seen = 0
    for b in st["beats"]:
        for h in b["sound"]["hits"]:
            lay = ST.laid(st, k + h["shot"])
            if not lay or lay["ground"] == "" or not re.search("squeak|creak", h["what"]): continue
            seen += 1; starts = {a["t"] for p in LAY.whole(lay)["pieces"] for said in ([y for y in p["keys"] if "turn" in y],) for a, z in zip(said, said[1:]) if a["turn"] != z["turn"]}; assert any(abs(s - h["at"]) <= 0.1 for s in starts), (k + h["shot"], h["what"], h["at"], sorted(starts))
        k += len(b["shots"])
    assert seen == 10

def test_the_shoes_drag_him_in_the_first_picture_and_the_sock_is_named_where_it_was_lost():
    """RESCUE.md (help desk 4, 24 Dec): nobody understood two pairs of feet in one second; and in shot 5 the maker had put both his shoes on."""
    x = ST.shots(tale("shoes")); assert x[0]["figures"] == ["YOU"] and x[0]["hero"] and x[0]["seconds"] == 4.0 and "marching out of the picture" in x[0]["start"] and "drag him forward" in x[0]["act"] and "fills the lower half" in x[0]["end"]
    assert x[4]["start"].endswith("His left foot has NO shoe: only the bright ORANGE knitted sock; his right foot has the BROWN shoe.")

def test_in_shoes_the_last_squeak_is_alone():
    st = tale("shoes"); sc = SS.score(st, SS.plain_clock(st), ST.seconds(st)); begins = SS.plain_clock(st)[16]["start"]; dont = SS.plain_clock(st)[14]["start"]; last = sc["hits"][-1]
    assert last[1] == "squeak_up" and [h[1] for h in sc["hits"] if h[0] >= dont] == ["chair_creak", "squeak_up"] and last[0] - begins == pytest.approx(1.32, abs=0.02) and sc["dead"] == [(pytest.approx(dont, abs=0.05), ST.seconds(st))] and all(b <= dont + 0.05 for _a, b, _w in sc["rooms"]) and max(b for _a, b, _m, how in sc["music"] if how == "bed") == pytest.approx(dont, abs=0.05)

def test_words_too_long_for_the_first_seconds_leave_the_title_there():
    r = raw("shoes"); r["first_frame"] = "one two three four five six seven eight nine ten"; st = ST.read(r)
    assert "first_frame" not in st and STR.topic_line(st) == "What If Your Shoes Gave Away Your Crush?"
