"""TWO STORIES THE WRITER'S OWN PROMPT FOUND (25 Dec 2026): the lost dog and the boss's voice, both liked best by blind readers. VOICES is told; SONG was read again on paper and passed over."""
import json, os
import pytest
from whatifs import storypics as SP, storyshort as ST, storysound as SS

TWO = ("song", "voices")


def raw(n):
    with open(os.path.join(ST.DATA, "first", f"{n}.json"), encoding="ascii") as f: return json.load(f)


@pytest.mark.parametrize("n", TWO)
def test_it_is_whole_and_can_be_paid_filmed_and_heard(n):
    st = ST.read(raw(n)); assert ST.faults(st) == [] and len(ST.pictures(st)) <= 8 and len(ST.filmed(st)) <= 7 and ST.seconds(st) <= 43.5
    assert {h["what"] for b in raw(n)["beats"] for h in b["sound"]["hits"]} <= set(SS.placed()) and all(ST.used(st, k) <= 5.6 for k in ST.filmed(st))
    assert all(ST.mute_s(b) + ST.beat_words(b) / ST.WPS <= ST.beat_s(b) + 1e-9 for b in st["beats"])


@pytest.mark.parametrize("n", TWO)
def test_what_can_be_lost_or_won_stands_in_the_very_first_picture(n):
    first = raw(n)["beats"][0]["shots"][0]["start"]; assert raw(n)["openings"][0]["picture"] == first and {"song": "EMPTY loop", "voices": "does not look at him at all"}[n] in first
    assert len({o["say"] for o in raw(n)["openings"]} | {raw(n)["beats"][0]["lines"][0]["say"]}) == 1


def test_voices_is_told_and_song_is_not(): d = json.loads(ST._file("first.json")); assert "voices.json" in d["stories"] and "song.json" not in d["stories"] and "song.json (" in d["note"]


def test_nobody_has_to_remember_who_has_what():
    """The blind readers' one trouble with the voice story: whose is the golden ball? It is seen in the dog's throat before it moves, and said when it has."""
    home, floor = raw("voices")["beats"][3:5]; assert "GOLD ball of light glowing in his throat" in home["shots"][0]["start"] and floor["lines"][2]["say"] == "And you got his bark."


def test_the_boss_stops_at_one_word_before_he_sits_at_one_word():
    run = raw("voices")["beats"][2]; assert [l["say"] for l in run["lines"]][-1] == "Stop." and "looks down in horror at his own foot" in run["shots"][1]["end"] and sum(x["seconds"] for x in run["shots"]) < 5
    xs = [x for b in raw("voices")["beats"] for x in b["shots"]]; assert "microphone" not in json.dumps(raw("voices")) and sum(any("mouth" in x[k] and "cover" in x[k] for k in ("start", "end", "act")) for x in xs) == 2      # twice in the film: at the first word that is not his, and at the bark
