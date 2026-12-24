"""SET TWO (24 Dec 2026): dreams and she-feels-it, told no more, each in its own file of whatifs/data/story/first/. They were written before a film had its size (8 new pictures, 7 clips): that is the one rule they break, and why they lie aside. The paper's spoken lines stand frozen here, row by row: a film says them word for word. The films that are told: tests/test_v10_24dec.py."""
import json, os, re
import pytest
from whatifs import core, freemotion as FM, samplekinds as SK, storycold as COLD, storypics as SP, storyrun as STR, storyshort as ST, storysound as SS
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures
from tests.test_story_run import spoken
from whatifs.packaging import natural_issues
from whatifs.storyshort import cast, first_list      # as they ship (tests/conftest.py)

NEW = {"dreams": {"HAT"}}      # drawn once for their film: no kept sheet yet
PAPER = {      # id: (title, plain title), (words, seconds, shots), the picture where the music comes in, the small line in the picture, the paper's rows
    "dreams": (("What If You Fell Into Her Dream Of Another Man?", "What If You Could Enter Your Girlfriend's Dreams?"), (117, 47.6, 18), 15, "What If You Could Enter Your Girlfriend's Dreams?", [
        "Your girlfriend dreams of another man.",
        "Touch her hand, and you fall right in.",
        "There you are!",
        "She means him.",
        "And he's funnier than you.",
        "Each time you look, he turns away.",
        "So you shout: dream of ME!",
        "And she does. You're a goose.",
        "Then comes a wave. Big as a house.",
        "The goose runs first.",
        "The other man just opens his umbrella.",
        "His footprints end at a door with no house.",
        "Behind it, her head's on his shoulder. That's your spot.",
        "Then he turns around. And he can see you.",
        "White curls. Your glasses. Your sock.",
        "There you are.",
        "Your girlfriend dreams of growing old with you.",
        "Fifty years later, you still can't find your shoe."]),
    "she-feels-it": (("What If She Felt Your Heart Race Before You Proposed?", "What If She Could Feel Everything You Feel?"), (136, 48.8, 18), 17, "What If She Could Feel Everything You Feel?", [
        "She walks in. Your heart jumps. So does hers.",
        "Today, she feels everything you feel. And there's a ring in your pocket.",
        "You say: nice coffee. She feels the rest.",
        "A red dress. In your head, you're dancing.",
        "One flutter. She thinks it's for her.",
        "Then she sees where you're looking.",
        "Her cup's still spinning. You feel sick.",
        "She feels that, too.",
        "You lose her in the sunflowers. Now you're scared.",
        "She feels it. No red dress ever did that.",
        "So she lets you find her.",
        "On the bridge, your hand finds the box.",
        "Everything goes quiet. She hears your heart.",
        "She knows. She takes her time. Did you practice this?",
        "You say never. Your heart says eleven times.",
        "You kneel. She says yes before you ask.",
        "Then you feel a second heart. Hers. It's faster."]),
}
SEVEN = list(PAPER)
WAITS = (      # real recordings that are on their way into the library (24 Dec)
    "applause_small balloon_squeak bed_springs bee birds_take_off bucket camera candle_blow church_bells crowd_aah crowd_cheer dog_growl dog_paws dog_shake door_creak duck firework "
    "floor_creak frying gas_burner gasp goose heartbeat heartbeat_fast horse_neigh hug_cloth jump_land kiss metal_scrape old_man_laugh page_turn paper_crumple paper_rustle party_horn "
    "phone_vibrate ring_box rocket rope_creak sail splash_big steps_barefoot steps_gravel steps_heels steps_wood stomach_growl thunder thunder_far tiles_slide umbrella wind_gust "
    "wind_whistle window_rattle woman_laugh yell_far "
).split()

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list)

def raw(n): return json.loads(ST._file(os.path.join("first", n + ".json")))
def tale(n): return ST.read(raw(n))


def test_dreams_and_she_feels_it_are_in_no_list():
    assert not {n + ".json" for n in SEVEN} & set(json.loads(ST._file("first.json"))["stories"]) and not set(SEVEN) & {st["id"] for st in first_list()}

@pytest.mark.parametrize("n", SEVEN)
def test_it_reads_whole_and_nothing_in_it_is_broken(n):
    f, st = raw(n), tale(n); assert st["id"] == n and f["set"] == "set-two" and [w for w in ST.broken(ST.faults(st)) if "new pictures and" not in w] == [] and ST.shots(st)[0]["hero"] and SP._other_opening(st) and st["own_question"] == f["own_question"] and len(st["openings"]) == 2
    a, b = ST.shots(st), [{"place": y["place"], **x} for y in f["beats"] for x in y["shots"]]; assert len(a) == len(b) and all(x[k] == y[k] for x, y in zip(a, b) for k in ("start", "act", "end", "place", "figures", "seconds")) and all(x.get(k) == y[k] for x, y in zip(a, b) for k in ("bubble", "crowd", "part", "wears", "like") if y.get(k))
    assert [x["id"] for x in st["figures"]] == [x["id"] for x in f["figures"]] and [x["words"] for x in st["places"]] == [x["words"] for x in f["places"]] and {x["place"] for x in a} == {x["id"] for x in st["places"]}
    assert st["openings"][0]["say"] == ST.spoken(st)[0]["say"] and st["openings"][0]["picture"] == a[0]["start"] and st["openings"][1]["picture"] != a[0]["start"]

@pytest.mark.parametrize("n", SEVEN)
def test_every_line_is_the_papers_word_for_word_and_the_film_has_its_length(n):
    title, size, _enters, _line, rows = PAPER[n]; st = tale(n); said = ST.spoken(st); assert " ".join(l["say"] for l in said) == " ".join(rows) and (st["title"], st["other_title"]) == title and [l["say"] for l in said] == [l["say"] for b in raw(n)["beats"] for l in b["lines"]]
    words, seconds, shots = (sum(ST._words(l["say"]) for l in said), ST.seconds(st), len(ST.shots(st))); assert (words, seconds, shots) == size and 42 <= seconds <= 49 and 2.3 <= words / seconds <= 2.8 and 14 <= shots <= 19 and max(x["seconds"] for x in ST.shots(st)) < 4.5
    assert len(ST.pictures(st)) == len(ST.filmed(st)) == shots and ST.shots(st)[0]["seconds"] >= ST.FIRST_S      # every shot is a picture and a clip of its own

@pytest.mark.parametrize("n", SEVEN)
def test_it_has_two_titles_and_one_want_that_is_asked_early_and_answered_late(n):
    st = tale(n); q, k = st["one_question"], len(st["beats"]); assert all(t.startswith("What If ") and len(t) <= 60 and not natural_issues(t) for t in (st["title"], st["other_title"])) and COLD._other_title(st, st["title"]) == st["other_title"]
    assert q["question"].endswith("?") and 1 <= q["asked"] <= 3 and q["answered"] >= k - 2 and sum(x["seconds"] for b in st["beats"][:q["asked"] - 1] for x in b["shots"]) < 6
    assert not re.search(r"pyjama|ladybird|neighbour|colour|\bgrey|favourite|whilst|\bmum\b|metre|practise", " ".join([ST.text(st), st["title"], st["other_title"], st["screen"], st["own_question"], st["send_to"]]), re.I)      # American

@pytest.mark.parametrize("n", SEVEN)
def test_the_music_comes_in_once_and_every_sound_is_a_recording_that_is_there_or_waits_for_the_library(n):
    st = tale(n); m = [b["sound"]["music"] for b in st["beats"]]; k = m.index("bed"); assert set(m[:k]) == {"out"} and set(m[k:]) == {"bed"} and 1 + sum(len(b["shots"]) for b in st["beats"][:k]) == PAPER[n][2]
    f = raw(n)
    for b, r in zip(st["beats"], f["beats"]):
        assert b["sound"]["silence"] == 0 and len(r["sound"]["hits"]) <= 6 and all(0 <= h["at"] < b["shots"][h["shot"] - 1]["seconds"] for h in r["sound"]["hits"])
        assert [(h["what"], h["shot"], h["at"]) for h in b["sound"]["hits"]] == [(h["what"], h["shot"], h["at"]) for h in r["sound"]["hits"]] and all(h["what"] in SS.library() or h["what"] in (SS.STOP, SS.GO, *WAITS) for h in b["sound"]["hits"])
        assert not any("whoosh" in h["what"] for h in r["sound"]["hits"])
    rooms = [b["sound"]["room"] for b in f["beats"] if b["sound"]["room"] not in ("", "bathroom")]; assert rooms and all(SS.library().get(SS.place(x), {}).get("place") for x in rooms), rooms
    marks = [h["what"] for b in f["beats"] for h in b["sound"]["hits"] if h["what"] in (SS.STOP, SS.GO)]; assert marks == [SS.STOP, SS.GO][:len(marks)] and len(marks) in (0, 2)      # what is cut dead comes back

@pytest.mark.parametrize("n", SEVEN)
def test_its_people_are_the_kept_ones_and_only_a_new_one_is_drawn(n, road, tmp_path):
    st = tale(n); kept = {c["id"]: c for c in cast()}; new = {f["id"] for f in st["figures"]} - set(kept); assert new == NEW.get(n, set()) and all(f[k] == kept[f["id"]][k] for f in st["figures"] if f["id"] in kept for k in ("who", "voice", "words"))
    by, _go = road(st); assert set(SP.sheets(st, "SHST", str(tmp_path), by)) == {f["id"] for f in st["figures"]} and bool(by[0].asked) is bool(new) and by[1].asked == []
    assert all(next(f["voice"] for f in st["figures"] if f["id"] == l["who"]) for l in ST.spoken(st) if l["who"] != ST.NARRATOR)

@pytest.mark.parametrize("n", SEVEN)
def test_every_word_that_goes_to_a_maker_passes_its_door(n):
    st = tale(n)
    for k, x in enumerate(ST.shots(st), 1):
        w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.text_most("pic_google") and x["act"].rstrip(".") in c, (n, k)
        assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (n, k)
    pl = STR.plan(st, spoken(st)); assert STR.topic_line(st) == PAPER[n][3] and STR.cover_of(st)[0] in ST.pictures(st) and len(pl["shots"]) == len(ST.shots(st))

def test_no_two_films_of_the_list_are_one_story():
    films = first_list(); assert len({st["own_question"] for st in films}) == len({st["title"] for st in films}) == len({st["power"] for st in films}) == len(films)
    dog = {x["words"] for st in films for x in st["figures"] if x["id"] == "BISCUIT"}; assert len(dog) == 1
    for who in ("MUM", "GRANDPA"): assert len({json.dumps(x, sort_keys=True) for st in films for x in st["figures"] if x["id"] == who}) == 1, who      # the same mother in every film
