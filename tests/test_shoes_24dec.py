"""SHOES and FLOAT (24 Dec 2026): the first and the third film of the new channel, SET_RULES_V2.md sections A and B. The paper's spoken lines stand frozen here, row by row: a film says them word for word."""
import json, os, re
import pytest
from whatifs import core, filmjudge as FJ, freemotion as FM, samplekinds as SK, storycold as COLD, storypics as SP, storyrun as STR, storyshort as ST, storysound as SS
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures
from tests.test_story_run import spoken
from whatifs.packaging import natural_issues
from whatifs.storyshort import cast, first_list      # as they ship (tests/conftest.py)

EIGHT = ["shoes", "stop-time", "float", "take-back", "invisible", "hundred-feet-tall", "boss", "read-minds"]      # help desk 4, 24 Dec
PAPER = {      # id: (title, plain title), (words, seconds, shots), the pictures the music runs through, the small line, who is drawn once for the film, the paper's rows
    "shoes": (("What If Your Shoes Pointed At The One You Love?", "What If Your Shoes Gave Away Your Crush?"), (48, 45.4, 17), (12, 15), "What If Your Shoes Gave Away Your Crush?", {"TOM", "COLLEAGUE", "TEALADY"}, [
        ("NARRATOR", "Your shoes always point at the one you love."),
        ("NARRATOR", "And anyone can look down."),
        ("NARRATOR", "So you walk past Maya like this."),
        ("NARRATOR", "Your boss can't hide it either."),
        ("NARRATOR", "Then you do what nobody should do."),
        ("NARRATOR", "You look at Maya's."),
        ("NARRATOR", "They point at Tom. Of course. Tom."),
        ("NARRATOR", "Tom leaves."),
        ("MAYA", "Don't.")]),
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
    assert json.loads(ST._file("first.json"))["stories"][:8] == [n + ".json" for n in EIGHT] and [st["id"] for st in first_list()][:8] == EIGHT and {st["set"] for st in first_list()[:8]} == {"set-one"}

@pytest.mark.parametrize("n", TWO)
def test_it_reads_whole_and_nothing_in_it_is_broken(n):
    f, st = raw(n), tale(n); assert st["id"] == n and ST.broken(ST.faults(st)) == [] and ST.shots(st)[0]["hero"] and SP._other_opening(st) and SP._other(st)["opened"].startswith("opening 2") and st["own_question"] == f["own_question"]
    a, b = ST.shots(st), [{"place": y["place"], **x} for y in f["beats"] for x in y["shots"]]; assert len(a) == len(b) and all(x[k] == y[k] for x, y in zip(a, b) for k in ("start", "act", "end", "camera", "place", "figures", "seconds")) and all(x.get(k) == y[k] for x, y in zip(a, b) for k in ("crowd", "part", "like", "same") if y.get(k))
    assert [x["words"] for x in st["figures"]] == [x["words"] for x in f["figures"]] and [x["words"] for x in st["places"]] == [x["words"] for x in f["places"]] and {x["place"] for x in a} == {x["id"] for x in st["places"]}
    assert st["openings"][0]["say"] == ST.spoken(st)[0]["say"] and st["openings"][0]["picture"] == a[0]["start"] and st["topic_words"] == f["topic_words"]

@pytest.mark.parametrize("n", TWO)
def test_every_line_is_the_papers_word_for_word_in_its_own_voice(n):
    st = tale(n); said = ST.spoken(st); rows = PAPER[n][5]; assert " ".join(l["say"] for l in said) == " ".join(t for _w, t in rows) and (st["title"], st["other_title"]) == PAPER[n][0]
    assert {w: " ".join(l["say"] for l in said if l["who"] == w) for w in {l["who"] for l in said}} == {w: " ".join(t for v, t in rows if v == w) for w in {v for v, _t in rows}} and all(o["say"] == rows[0][1] for o in st["openings"])
    assert all(next(f["voice"] for f in st["figures"] if f["id"] == l["who"]) in ST.VOICES for l in said if l["who"] != ST.NARRATOR)

@pytest.mark.parametrize("n", TWO)
def test_it_is_long_enough_to_be_let_out_and_no_second_of_it_is_too_full(n):
    st = tale(n); sec = ST.seconds(st); assert (sum(ST._words(l["say"]) for l in ST.spoken(st)), sec, len(ST.shots(st))) == PAPER[n][1]
    assert FJ.GATES["length_s"][0] + 0.3 <= sec <= 49 and sec == round(sum(x["seconds"] for x in ST.shots(st)), 1) and ST.shots(st)[0]["seconds"] >= ST.FIRST_S and max(x["seconds"] for x in ST.shots(st)) < 4.5      # a finished film under the judge's 45 s is held (storyrun.seen); the words fit into the planned time
    assert len(ST.filmed(st)) <= int(core.DEFAULTS["STORY_CLIPS"][0]) and len(ST.pictures(st)) <= ST.PICTURES

def test_the_first_film_buys_no_more_clips_than_its_trial_can_pay():
    """Bought, not made by the free machine, 14 clips and 16 pictures cost about Rs 504; the trial's own stop (governor.TRIAL_MOST_INR, the owner's figure) leaves about Rs 548 for them. With 18 clips not one was paid (test_stage1_road.py)."""
    st = tale("shoes"); assert len(ST.filmed(st)) == 14 and len(ST.pictures(st)) == 16 and [k for k in range(1, 18) if k not in ST.filmed(st)] == [5, 8, 12] and not any(ST.shots(st)[k - 1]["figures"] for k in (5, 8, 12))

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
        w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.TEXT_MOST and x["act"].rstrip(".") in c, (n, k)
        assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (n, k)
    pl = STR.plan(st, spoken(st)); assert STR.topic_line(st) == PAPER[n][3] and STR.cover_of(st)[0] in ST.pictures(st) and len(pl["shots"]) == len(ST.shots(st))

def test_the_sock_is_the_only_orange_thing_in_shoes():
    st = tale("shoes"); every = [x["words"] for x in st["figures"] + st["places"]] + [o["picture"] for o in st["openings"]] + [x.get(k, "") for x in ST.shots(st) for k in ("start", "act", "end", "part", "crowd")]; n = 0
    for t in every: n += len(re.findall("orange", t, re.I)); assert not re.sub(r"orange (?:knitted )?sock", "", t, flags=re.I).lower().count("orange") and not OTHER_ORANGE.search(t), t
    assert n > 20 and [k for k, x in enumerate(ST.shots(st), 1) if "Over the handle of the trolley hangs" in x["start"]] == [6]      # the other sock is seen once

def test_the_other_sock_looks_out_of_the_handbag_in_the_last_picture_of_float():
    hits = [k for k, x in enumerate(ST.shots(tale("float")), 1) if "handbag looks the toe" in x["start"]]; assert hits == [21]

def test_in_shoes_the_line_is_one_picture_with_and_without_tom_and_the_last_squeak_is_alone():
    st = tale("shoes"); x = ST.shots(st); assert x[10]["same"] == 9 and ST.like(st, 12) == 9 and x[8]["start"] == x[10]["start"] and "CREAM" in x[8]["start"] and "CREAM" not in x[11]["start"] and ST.like(st, 15) == 14
    sc = SS.score(st, SS.plain_clock(st), ST.seconds(st)); begins = SS.plain_clock(st)[15]["start"]; last = sc["hits"][-1]
    assert last[1] == "squeak_up" and [h for h in sc["hits"] if h[0] >= begins] == [last] and sc["dead"] == [(pytest.approx(begins, abs=0.05), ST.seconds(st))] and all(b <= begins + 0.05 for _a, b, _w in sc["rooms"]) and max(b for _a, b, _m, how in sc["music"] if how == "bed") == pytest.approx(begins, abs=0.05)

def test_the_boss_shouts_over_three_pictures_and_is_silent_when_the_cup_is_held_out():
    b = raw("shoes")["beats"][3]; hits = {h["what"]: sum(x["seconds"] for x in b["shots"][:h["shot"] - 1]) + h["at"] for h in b["sound"]["hits"]}; ends = hits["boss_roar"] + len(SS._rec("boss_roar")) / SS._SR; arrives = sum(x["seconds"] for x in b["shots"][:2])
    assert arrives + 1 < ends < hits["cup_saucer"]
