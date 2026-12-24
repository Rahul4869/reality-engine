"""SET TWO (24 Dec 2026): the seven films that are told after set one, dreams first, each in its own file of whatifs/data/story/first/. The paper's spoken lines stand frozen here, row by row: a film says them word for word."""
import json, os, re
import pytest
from whatifs import core, freemotion as FM, samplekinds as SK, storycold as COLD, storypics as SP, storyrun as STR, storyshort as ST, storysound as SS
from tests.test_story_pics import eye, road      # noqa: F401 - fixtures
from tests.test_story_run import spoken
from whatifs.packaging import natural_issues
from whatifs.storyshort import cast, first_list      # as they ship (tests/conftest.py)

EIGHT = ["shoes", "stop-time", "float", "take-back", "invisible", "hundred-feet-tall", "boss", "read-minds"]      # set one, told first
NEW = {"dreams": {"HAT"}, "one-day-back": {"GRANDPA"}, "deleted": {"MUM"}, "photo-of-tomorrow": {"MUM"}}      # drawn once for their film: no kept sheet yet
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
    "deleted": (("What If Every Text You Deleted Flew To Your Ex Tonight?", "What If Your Ex Got Every Message You Deleted?"), (120, 47.0, 15), 13, "Your Ex Got Every Message You Deleted?", [
        "Tonight, every message you ever deleted gets sent.",
        "Two hundred of them. All to the girl who left.",
        "You run in one shoe. You catch the poem.",
        "The dog catches the one where you sing.",
        "A hundred and ninety-eight get through.",
        "One is you with a rose in your teeth. She laughs.",
        "Then the oldest one lands. From the night you never came.",
        "She waited two hours in the rain. Two tickets.",
        "Your mom was in the hospital. It sounded like an excuse. Deleted.",
        "She reads it twice.",
        "On her doorstep, you've given up. You stopped two.",
        "Then one lands on your shoe. Pink.",
        "It isn't yours. Tonight works both ways.",
        "You look up.",
        "She deleted more than you did."]),
    "double": (("What If Everything You Tapped On Your Body Doubled?", "What If You Could Double Any Part Of Your Body?"), (129, 48.7, 17), 15, "You Could Double Any Part Of Your Body?", [
        "You tap your nose. It doubles.",
        "Whatever you tap doubles. Don't imagine too much, I know what you're thinking!",
        "She likes smart people. So you tap your head.",
        "Now you know everything. Except how to stand.",
        "So you tap your arms, to get up.",
        "A bee lands on your nose. Those arms don't bend.",
        "So you tap your legs. One step. Bye, bee.",
        "Now your head's in a tree. A pigeon moves in.",
        "She's calling. So you tap your ears.",
        "Turns out, big ears can fly.",
        "You land in the fountain. Cold water shrinks everything.",
        "She laughs so hard she sits down.",
        "Then she taps you. Here.",
        "Your heart doubles.",
        "The whole park hears it. She leans closer.",
        "Don't use this power to impress your girlfriend or boyfriend though!"]),
    "one-day-back": (("What If Grandpa Came Back For One Day, As Your Servant?", "What If You Could Bring One Person Back As Your Servant?"), (125, 48.5, 16), 13, "Bring One Person Back As Your Servant?", [
        "You ring a small bell. Your grandfather walks in.",
        "Back until sunset. As your servant.",
        "First order: sit down, Grandpa.",
        "Your stomach growls. He's up. Pancakes.",
        "So you go fishing. Nothing to want there.",
        "The wind takes your hat. You only think: oh no. Splash.",
        "Then he ties your shoe. Like when you were six.",
        "So you sit on your hands. And try to want nothing.",
        "It works. He sits. A whole hour.",
        "Then the sun touches the hill. You want one thing.",
        "That one, I can't do.",
        "So you ring the bell. For him.",
        "You pour his tea. You tuck him in with your coat.",
        "The sun goes. The cup is still warm.",
        "His knot holds. Even the dog can't get that shoe off."]),
    "photo-of-tomorrow": (("What If Tomorrow's Photo Showed You Hugging Your Boss?", "What If Your Phone Showed Tomorrow's Photos?"), (125, 48.2, 16), 14, "What If Your Phone Showed Tomorrow's Photos?", [
        "There's a photo on your phone. Taken tomorrow. You, hugging your boss.",
        "Swipe. A pigeon, a gold cup, and her kiss.",
        "Swipe. The last one is black.",
        "The plan: kiss, yes. Boss, no. Dark, never.",
        "You sneak around the pond. Guess who's feeding the ducks.",
        "He falls in. Somebody has to jump.",
        "He hugs you so hard, your phone takes the photo.",
        "You're wet and covered in bread. Ten pigeons land. You don't move.",
        "The fair thinks you're a statue. First prize.",
        "One photo left. The black one. Sun's going down.",
        "Home is dark. You try the light. Click. Nothing.",
        "Something breathes. Your thumb slips. Black.",
        "Then thirty candles.",
        "You forgot your birthday. Tomorrow didn't.",
        "At midnight, a new photo. You, your boss, one horse."]),
    "the-powers": (("What If You Fired An Energy Beam Right Round The Earth?", "What If You Woke Up With An Anime Hero's Powers?"), (128, 48.5, 16), 13, "You Woke Up With An Anime Hero's Powers?", [
        "You jump out of bed. And you don't come down.",
        "Your sock is on fire. So: how strong are you?",
        "Up through the clouds. One loop, because you can.",
        "One punch. Every cloud for a mile runs away.",
        "Your hands glow. So you aim at the empty sea.",
        "You let go.",
        "It runs to the edge of the world.",
        "Then you remember. The world is round.",
        "It's coming back. From behind. Straight at her house.",
        "You race it. Somebody loses a hat.",
        "Both hands out. You catch your own light.",
        "It shoves you over every roof. You shove back.",
        "Then you throw it straight up.",
        "The town cheers. You float down like you planned it.",
        "The power was never yours. It's the sock.",
        "And socks come in pairs."]),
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


def test_thirteen_films_are_told_set_one_first_then_dreams_then_the_six():
    assert json.loads(ST._file("first.json"))["stories"] == [n + ".json" for n in EIGHT + SEVEN] and [st["id"] for st in first_list()] == EIGHT + SEVEN

@pytest.mark.parametrize("n", SEVEN)
def test_it_reads_whole_and_nothing_in_it_is_broken(n):
    f, st = raw(n), tale(n); assert st["id"] == n and f["set"] == "set-two" and ST.broken(ST.faults(st)) == [] and ST.shots(st)[0]["hero"] and SP._other_opening(st) and st["own_question"] == f["own_question"] and len(st["openings"]) == 2
    a, b = ST.shots(st), [{"place": y["place"], **x} for y in f["beats"] for x in y["shots"]]; assert len(a) == len(b) and all(x[k] == y[k] for x, y in zip(a, b) for k in ("start", "act", "end", "place", "figures", "seconds")) and all(x.get(k) == y[k] for x, y in zip(a, b) for k in ("bubble", "crowd", "part", "wears", "like") if y.get(k))
    assert [x["id"] for x in st["figures"]] == [x["id"] for x in f["figures"]] and [x["words"] for x in st["places"]] == [x["words"] for x in f["places"]] and {x["place"] for x in a} == {x["id"] for x in st["places"]}
    assert st["openings"][0]["say"] == ST.spoken(st)[0]["say"] and st["openings"][0]["picture"] == a[0]["start"] and st["openings"][1]["picture"] != a[0]["start"]

@pytest.mark.parametrize("n", SEVEN)
def test_every_line_is_the_papers_word_for_word_and_the_film_has_its_length(n):
    title, size, _enters, _line, rows = PAPER[n]; st = tale(n); said = ST.spoken(st); assert " ".join(l["say"] for l in said) == " ".join(rows) and (st["title"], st["other_title"]) == title and [l["say"] for l in said] == [l["say"] for b in raw(n)["beats"] for l in b["lines"]]
    words, seconds, shots = (sum(ST._words(l["say"]) for l in said), ST.seconds(st), len(ST.shots(st))); assert (words, seconds, shots) == size and 42 <= seconds <= 49 and 2.3 <= words / seconds <= 2.8 and 14 <= shots <= 19 and max(x["seconds"] for x in ST.shots(st)) < 4.5
    assert len(ST.pictures(st)) == len(ST.filmed(st)) == shots <= min(ST.PICTURES, int(core.DEFAULTS["STORY_CLIPS"][0])) and ST.shots(st)[0]["seconds"] >= ST.FIRST_S      # every shot is a picture and a clip of its own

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
    if "MUM" in new: assert next(f for f in st["figures"] if f["id"] == "MUM") == next(f for f in tale("take-back")["figures"] if f["id"] == "MUM")      # the same mother in every film
    by, _go = road(st); assert set(SP.sheets(st, "SHST", str(tmp_path), by)) == {f["id"] for f in st["figures"]} and bool(by[0].asked) is bool(new) and by[1].asked == []
    assert all(next(f["voice"] for f in st["figures"] if f["id"] == l["who"]) for l in ST.spoken(st) if l["who"] != ST.NARRATOR)

@pytest.mark.parametrize("n", SEVEN)
def test_every_word_that_goes_to_a_maker_passes_its_door(n):
    st = tale(n)
    for k, x in enumerate(ST.shots(st), 1):
        w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.TEXT_MOST and x["act"].rstrip(".") in c, (n, k)
        assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (n, k)
    pl = STR.plan(st, spoken(st)); assert STR.topic_line(st) == PAPER[n][3] and STR.cover_of(st)[0] in ST.pictures(st) and len(pl["shots"]) == len(ST.shots(st))

def test_no_two_films_of_the_list_are_one_story():
    films = first_list(); assert len({st["own_question"] for st in films}) == len({st["title"] for st in films}) == len({st["power"] for st in films}) == len(films)
    dog = {x["words"] for st in films for x in st["figures"] if x["id"] == "BISCUIT"}; assert len(dog) == 1
