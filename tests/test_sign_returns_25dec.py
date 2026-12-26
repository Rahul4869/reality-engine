"""Board L102 (25 Dec 2026), out of a study of a film that 35 million people have watched: one tiny wrong thing one sees at once, a voice that never explains the trick before the eye has found it, and one sign of the first five seconds
that comes back near the end and means something else. The story's judge asks for them. The writer does NOT hear them: a blind test the same day (one premise, the writer's text with the new lines and without them, three readers) went 3 to 0
for the text without them, and the test before it 3 to 1; every line more makes a story harder to follow in its first seconds. Fake mode, no keys, no money."""
import pytest
from whatifs import models as M, storyshort as ST
from tests.test_story_write import asked, raw      # noqa: F401 - fixture

GONE = ("IN THE FIRST SECOND one SEES one tiny wrong thing", "THE VOICE NEVER EXPLAINS THE TRICK", "ONE SIGN of the first five seconds", "NO NEW RULE comes after them", "stands one full second, until it is read", "say ladder, show the ladder", "can one SEE how much is left")
NOTE = "nothing from the first five seconds comes back near the end with another meaning"

def roles(a): return [x[0] for x in a.log]
def judged(got):
    keep = M.ask
    try: M.ask = lambda *a, **k: got; return [c for c, _s in ST.judge(ST.read(raw()), "S1")[0]]
    finally: M.ask = keep

def test_the_writer_s_text_stays_the_short_one_that_won(asked):
    ST.write("S1"); role, system, prompt = asked.log[0][:3]; assert role == "story_writer" and not [x for x in GONE if x in system + prompt] and "it is shown before the middle" in system + prompt

def test_the_book_asks_about_the_easy_way_out_inside_one_of_its_five_questions():
    """A lead, no proof (24 pairs of hit and flop, in Shorts 8 to 1): a question the writer asks himself, never a hold, not for a pure wish."""
    b = ST._file("STORY_BRAIN.md"); q = next(l for l in b.splitlines() if l.startswith("FIVE QUESTIONS")); assert "within the first fifteen seconds why the easy way out does not help (a pure wish needs none)" in q and q.count("?") == 5

def test_a_new_rule_after_second_five_is_asked_of_the_judge_and_goes_back(asked):
    assert "or a NEW rule that nothing in the first five seconds has shown" in ST.side("logic"); asked.say["jury"] = [{"made_up": [{"beat": 3, "what": "lie awake and it all drains away"}]}]; ST.write("S1")
    assert "comes after second 5 without having been shown before: lie awake and it all drains away" in asked.log[2][2]

def test_the_judge_is_asked_which_sign_returns_when_and_what_it_means_then():
    assert "returns" in ST.SIDES["ending"][1] and ST.JUDGE.count('"returns": ') == 1 and [s for s in ST.SIDES if '"returns": ' in ST.side(s)] == ["ending"]
    assert all(w in ST.side("ending") for w in ("which sign of the first five seconds", "the second at which it comes back", "what it means the second time"))

@pytest.mark.parametrize("got", [{"sign": "none"}, {"sign": "None.", "second": 0, "means": ""}, {"sign": "", "means": ""}, {"sign": "the cup", "second": 31, "means": "none"}])
def test_no_sign_or_no_new_meaning_goes_back_to_the_writer_once(asked, got):
    assert judged({"returns": got}) == ["returns"]; asked.say["jury"] = [{"returns": got}]; ST.write("S1"); assert roles(asked).count("story_writer") == 2 and NOTE in asked.log[2][2]
    assert "returns" not in set(ST.HEAVY) | set(ST.HOLD_HEAVY) | set(ST.BROKEN), "it holds no story"

@pytest.mark.parametrize("got", [{"sign": "the word UNSENT", "second": 33, "means": "his brother never sent it either"}, None, "x", [], {}])
def test_a_sign_that_returns_and_an_answer_nobody_gave_are_no_note(got): assert judged({"returns": got} if got is not None else {}) == []

def test_the_long_films_law_lies_apart_and_no_short_hears_it(asked):
    t = ST._file("LONG_LAW.md"); rules = [l[2:] for l in t.splitlines() if l.startswith("- ")]; assert t.isascii() and len(rules) == 7 and all(any(w in r for r in rules) for w in ("fails before he can", "outsider", "No joke", "ONE rule", "second one is deeper", "first picture", "riddle"))
    ST.write("S1"); assert not [r for r in rules for _r, s, p, *_ in asked.log if r in s + p]

@pytest.mark.parametrize("name, first, seen", [("photo-of-tomorrow", 0, "a row of three small photos, the last one all BLACK"), ("shadow", 0, "a narrow strip of bright light: the lift door has begun to open")])
def test_the_first_picture_shows_how_much_is_left_where_the_story_has_it(name, first, seen):
    """Board L106: what is going wrong in the first second, and can one SEE how much is left? Asked of all eighteen; these two got it, the others have it already or do not need it."""
    d = ST.read(__import__("json").loads(ST._file(f"first/{name}.json"))); x = d["beats"][0]["shots"][first]; assert seen in x["start"] and d["openings"][0]["picture"] == x["start"] and len(x["start"]) < 600

def test_his_breath_is_seen_to_run_out(): assert "his blown cheeks go redder and redder" in __import__("json").loads(ST._file("first/stop-time.json"))["beats"][0]["shots"][0]["act"]

RULE_BY_FIVE = {"deleted": ("every deleted message", "Wait. Hers too!"), "dreams": ("Her dream, her rules.", "Her rules. So now you are one."), "repair": ("the toaster you love", "You never loved it."), "shadow": ("By force.", "It won't let go of the door!"),
                "one-day-back": ("You think: tea. He has it.", "You only think it. He's in!"), "double": ("Water undoes it.", "The sprinkler! Just you again."), "three-wishes": ("wishes said near you", "Before he finishes!")}
@pytest.mark.parametrize("name", sorted(RULE_BY_FIVE))
def test_no_new_rule_after_the_first_five_seconds(name):
    """A film of ours lost its viewers at 11 to 14 s, where a new rule came from nowhere. The rule is said or seen in beat 1; what happens later grows out of it."""
    d = ST.read(__import__("json").loads(ST._file(f"first/{name}.json"))); first, later = RULE_BY_FIVE[name]; say = lambda bs: " ".join(l["say"] for b in bs for l in b["lines"])
    assert first in say(d["beats"][:1]) and later in say(d["beats"][1:]) and sum(x["seconds"] for x in d["beats"][0]["shots"]) <= 6.2 and d["openings"][0]["say"] == d["beats"][0]["lines"][0]["say"]
