"""DUET JOB 59 (23 Dec 2026): THE STORY WRITER of the film agent (whatifs/filmstory.py). Its shape, its check by code (one test for each fault), its writer on the Short writer's money line with a
scripted stand-in (good at once, mended at the second try, bad twice, money used up), the twelve stories it ships with, and the door that hands the pipeline its next story. Rs 0, no network."""
import copy, json, os
import pytest
from whatifs import costguard as CG, filmstory as FS

ADDED = [("steps on the wet sand", "the ground turns to liquid", "home", 10), ("drops", "the sand holds him at the waist", "move", 30), ("stops sinking", "he floats: the sand is denser", "close", 30),
         ("pulls at the sand", "it holds", "home", 35), ("pulls one leg", "the leg does not move", "close", 35), ("stops a moment", "the sand packs tight", "home", 40),
         ("looks at the sea", "the tide comes in", "move", 40), ("waits", "the water reaches his chest", "home", 70), ("leans back", "his weight spreads", "move", 70),
         ("wriggles one leg", "water runs in, the leg comes free", "close", 60), ("lies flat and crawls", "the sand lets him go", "move", 20), ("lies on firm sand", "he breathes", "home", 0)]


def quicksand():
    """The one story written by hand (film_topics.json), with the four keys of a beat added here."""
    t = copy.deepcopy(FS.example())
    for b, (d, a, v, s) in zip(t["beats"], ADDED): b.update(does=d, answers=a, view=v, state=s)
    return t


def test_quicksand_with_the_four_keys_is_a_story():
    st = quicksand(); assert FS.misses(st) == [] and FS.words(st) == 90 and len(st["beats"]) == 12


def _one(st, part):
    ms = FS.misses(st); assert ms and any(part in m for m in ms), ms


# ------------------------------------------------------------------ one test for each fault
def test_a_missing_key_or_ordeal_key():
    st = quicksand(); del st["last"]; _one(st, 'no "last"')
    st = quicksand(); st["ordeal"]["mark"] = ""; _one(st, 'the ordeal has no "mark"')

def test_too_few_and_too_many_beats():
    st = quicksand(); st["beats"] = st["beats"][:9]; _one(st, "9 beats")
    st = quicksand(); st["beats"] = st["beats"] + [dict(st["beats"][-1], line="Rest.", does="rests", view="move")] * 2; _one(st, "14 beats")

def test_too_few_and_too_many_words():
    st = quicksand(); st["beats"][3]["line"] = "But it does not let go of you, not now, not later."; _one(st, "spoken words (70 to 90)")
    st = quicksand()
    for b in st["beats"]: b["line"] = " ".join(b["line"].split()[:5])
    _one(st, "spoken words (70 to 90)")

def test_a_beat_without_does_or_answers():
    st = quicksand(); st["beats"][4]["does"] = ""; _one(st, "beat 5 has no does")
    st = quicksand(); del st["beats"][6]["answers"]; _one(st, "beat 7 has no answers")

def test_a_view_that_is_none_of_the_three_and_a_state_that_is_no_number():
    st = quicksand(); st["beats"][2]["view"] = "drone"; _one(st, "the view 'drone'")
    st = quicksand(); st["beats"][2]["state"] = "deep"; _one(st, "beat 3 has no state")
    st = quicksand(); st["beats"][2]["state"] = 140; _one(st, "beat 3 has no state")

def test_two_neighbours_with_the_same_act_in_the_same_view():
    st = quicksand(); st["beats"][4].update(does="pulls at the sand", view="home"); _one(st, "beats 4 and 5 show the same act in the same view")

def test_the_home_view_fewer_than_three_times():
    st = quicksand()
    for i in (5, 7, 11): st["beats"][i]["view"] = "move"
    _one(st, "the home view comes 2 times")

def test_the_sign_that_does_not_grow_at_home():
    st = quicksand(); st["beats"][3]["state"] = 10; _one(st, "the sign grows over only")

def test_two_cries():
    st = quicksand(); st["beats"][4]["does"] = "screams and pulls one leg"; st["beats"][7]["line"] = "The water reaches your chest!"; _one(st, "cry out (one cry a film at most)")
    st = quicksand(); st["beats"][4]["does"] = "screams and pulls one leg"; assert FS.misses(st) == []      # one cry is allowed

def test_blood_or_gore():
    st = quicksand(); st["beats"][5]["answers"] = "blood runs from his shin"; _one(st, "blood or gore")

def test_a_brand():
    st = quicksand(); st["beats"][0]["does"] = "steps on the wet sand in his Nike boots"; _one(st, "a brand")

def test_a_second_person():
    st = quicksand(); st["beats"][6]["answers"] = "someone on the dune waves"; _one(st, "a second person")
    st = quicksand(); st["beats"][8]["line"] = "So stop pulling. Lean back. Wait for your friend."; _one(st, "a second person")

def test_a_number_no_fact_says():
    st = quicksand(); st["beats"][4]["line"] = "Pull one leg out? That takes 400 kilos of force."; _one(st, "beat 5 says '400'")
    st = quicksand(); st["beats"][2]["line"] = "It cannot swallow you whole: it is three times as dense."; _one(st, "beat 3 says 'three'")

def test_a_fact_without_its_source_or_link_and_too_few_facts():
    st = quicksand(); st["facts"][0]["link"] = "nationalgeographic.com"; _one(st, "fact 1 has no claim, no source or no https link")
    st = quicksand(); st["facts"][1]["source"] = ""; _one(st, "fact 2 has no claim")
    st = quicksand(); st["facts"] = st["facts"][:2]; _one(st, "2 facts (at least 3")

def test_not_spoken_to_you():
    st = quicksand()
    for b in st["beats"]: b["line"] = b["line"].replace("You ", "He ").replace("you", "him").replace("your", "his")
    _one(st, "lines speak to you")

def test_the_first_line_is_the_accident_itself():
    st = quicksand(); st["beats"][0]["line"] = "It is a fine bright morning and you walk out on the wide beach."; _one(st, "the first line has 14 words")
    st = quicksand(); st["beats"][0]["state"] = 0; _one(st, "the sign stands at 0 in the first beat")

def test_a_line_too_long_and_a_word_too_long():
    st = quicksand(); st["beats"][9]["line"] = "Wriggle one leg very slowly and carefully, back and forth. Water runs in. Grip goes."; _one(st, "the line of beat 10 has 15 words")
    st = quicksand(); st["beats"][5]["line"] = "The sand you stirred settles, and packs incomprehensibly."; _one(st, "plain word")

def test_he_ends_alive_and_safe():
    st = quicksand(); st["last"] = "He lies on the sand, dead."; _one(st, "he ends alive and safe")

def test_one_affliction():
    st = quicksand(); st["beats"][7]["answers"] = "the water freezes on his chest, frost on his skin"; _one(st, "afflictions")


# ------------------------------------------------------------------ the writer, with a scripted stand-in
class Writer:
    def __init__(self, *answers): self.answers, self.calls = list(answers), []
    def __call__(self, role, system, prompt, **k): self.calls.append((role, system, prompt, k)); a = self.answers.pop(0); return a(prompt) if callable(a) else copy.deepcopy(a)

def yes(*a, **k): return {"ok": True, "why": "", "bad": []}

@pytest.fixture
def money(monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)

def test_the_writer_is_asked_on_the_short_writers_money_line_and_names_no_model(money):
    w = Writer(quicksand()); r = FS.write("What if you step in quicksand?", "EP1", ask=w, look=yes)
    assert r["story"] and r["tries"] == 1 and r["why"] == "" and len(w.calls) == 1
    role, system, prompt, k = w.calls[0]
    assert role == FS.ROLE == "short_writer" and role in CG.WRITE_ROLES and "PREMISE: What if you step in quicksand?" in prompt and k["episode"] == "EP1"
    assert "claude" not in (system + prompt).lower() and "opus" not in (system + prompt).lower()

def test_good_at_once(money):
    r = FS.write("What if you step in quicksand?", "EP1", ask=Writer(quicksand()), look=yes); assert r["story"]["title"] == "What If You Step In Quicksand?" and r["misses"] == []

def test_mended_at_the_second_try(money):
    bad = quicksand(); bad["beats"][3]["state"] = 10; w = Writer(bad, quicksand()); r = FS.write("What if you step in quicksand?", "EP1", ask=w, look=yes)
    assert r["story"] and r["tries"] == 2 and "REWRITE this story once" in w.calls[1][2] and "the sign grows over only" in w.calls[1][2]

def test_bad_twice_is_no_story_and_no_crash(money):
    bad = quicksand(); bad["beats"] = bad["beats"][:5]; w = Writer(bad, bad, quicksand()); r = FS.write("What if you step in quicksand?", "EP1", ask=w, look=yes)
    assert r["story"] is None and r["tries"] == 2 and len(w.calls) == 2 and "after its one rewrite" in r["why"]

def test_a_writer_that_breaks_or_answers_nonsense_is_no_story_and_no_crash(money):
    def boom(p): raise RuntimeError("no answer")
    r = FS.write("What if you step in quicksand?", "EP1", ask=Writer(boom), look=yes); assert r["story"] is None and "no answer" in r["why"]
    r = FS.write("What if you step in quicksand?", "EP1", ask=Writer("words", "words"), look=yes); assert r["story"] is None and r["tries"] == 2

def test_money_used_up_is_no_call(monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: True)
    w = Writer(); r = FS.write("What if you step in quicksand?", "EP1", ask=w, look=lambda *a, **k: pytest.fail("a look was paid"))
    assert r["story"] is None and w.calls == [] and "money" in r["why"]

def test_the_story_is_looked_up_at_a_source_as_filmrun_does_it(money):
    seen = []
    def look(sc, t, ep, role="research"): seen.append(role); return {"ok": None if role == "research" else True, "why": "", "bad": []}
    r = FS.write("What if you step in quicksand?", "EP1", ask=Writer(quicksand()), look=look); assert r["story"] and seen == ["research", "facts_second"]
    r = FS.write("What if you step in quicksand?", "EP1", ask=Writer(quicksand()), look=lambda *a, **k: {"ok": False, "why": "the sand is not twice as dense", "bad": []})
    assert r["story"] is None and "a source refuses" in r["why"]


# ------------------------------------------------------------------ the twelve stories
PREMISES = ("grain silo", "space station", "avalanche", "frozen pole", "volcano", "elevator", "car", "ocean", "parachute", "oxygen", "lightning", "thundercloud")

def test_twelve_stories_written_each_passing_its_check():
    ss = FS.stories(); assert len(ss) == 12 and len({s["id"] for s in ss}) == 12 and "quicksand" not in {s["id"] for s in ss}
    bad = {s["id"]: FS.misses(s) for s in ss if FS.misses(s)}; assert not bad, bad
    for s in ss: assert all(f["link"].startswith("https://") and f["source"] for f in s["facts"])
    said = " ".join(s["premise"].lower() for s in ss); assert all(p in said for p in PREMISES), said
    raw = open(FS.STORIES, "rb").read(); assert b"\r" not in raw and all(c < 128 for c in raw)

def test_the_stories_hand_on_as_filmrun_reads_a_topic():
    from whatifs import felt as FELT
    for s in FS.stories():
        sc = FS.script(s); assert set(sc) == {"title", "premise", "place", "light", "last", "ordeal", "beats", "facts"} and FELT.ordeal(sc)


# ------------------------------------------------------------------ the door
def test_next_story_gives_the_best_one_not_yet_used_and_asks_nobody():
    ss = FS.stories(); w = Writer()
    assert FS.next_story((), ask=w)["story"]["id"] == ss[0]["id"]
    r = FS.next_story([ss[0]["id"], ss[1]["id"]], ask=w); assert r["story"]["id"] == ss[2]["id"] and r["from"] == "kept" and w.calls == []

def test_next_story_writes_when_every_story_is_used(money):
    done = [s["id"] for s in FS.stories()]
    assert FS.next_story(done)["story"] is None
    r = FS.next_story(done, premise="What if you step in quicksand?", ask=Writer(quicksand()), look=yes); assert r["story"] and r["from"] == "written"

def test_the_door_skips_a_kept_story_its_check_refuses(monkeypatch):
    ss = FS.stories(); broken = copy.deepcopy(ss[0]); broken["beats"] = broken["beats"][:3]
    monkeypatch.setattr(FS, "stories", lambda: [broken] + ss[1:]); assert FS.next_story(())["story"]["id"] == ss[1]["id"]
