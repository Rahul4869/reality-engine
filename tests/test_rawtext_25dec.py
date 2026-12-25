"""Row L109 (help desk 4, 25 Dec 2026): no raw order text, bracket or placeholder reaches a public title, description or comment; a story film says no fixed line of ours under it."""
import pytest
from whatifs import core, publish as PUB, release as REL, storyshort as ST
from tests.test_job61_doors import p      # noqa: F401 - a set as the planner hands it in

RAW = ["[whispers] You wake up.", "What if {title} came true?", "@@TOPIC@@", "TODO: the hook", "NARRATOR: You wake up.", "Shot 3: the dog looks up", "```json", "None", "Insert the question here", "Beat 2 - she turns", "Write a title of at most 60 characters.", "Here is the description:", "As an AI language model, I cannot say."]
FINE = ["Part 2: <https://youtu.be/x>", "What If Your Dog Could Talk (For One Day)?", "None of them saw you.", "Your shoes: 40 years old.", "One shot. You take it.", "She says: run!", "#whatif #dog", "He beat 3 men at chess.", "It costs 5 - 6 coins", "What would you insert in the machine?", "Write your name on the door.", "Here is the key.", "She writes the title of the book."]
ROW = {"id": "SH1", "slate": "story:dog", "title": "What If Your Dog Could Talk?", "script": "Your dog says your name. You drop the cup.", "premise": "x"}

@pytest.mark.parametrize("t", RAW)
def test_order_text_is_known(t): assert PUB.raw(t)

@pytest.mark.parametrize("t", FINE)
def test_a_real_line_is_not_taken_for_it(t): assert not PUB.raw(t)

def test_a_line_of_order_text_is_left_out_on_every_platform_and_the_rest_goes_out():
    tx = REL.texts(dict(ROW, script="[whispers] Your dog says your name. You drop the cup.")); all3 = (tx["youtube"]["description"], tx["instagram"]["caption"], tx["facebook"]["description"])
    assert not any("[" in t for t in all3) and all("You drop the cup." in t or ROW["title"] in t for t in all3)
    assert PUB.clean_meta("T", "A good line.\n[music swells]\nAnother.", [])[1] == "A good line.\nAnother."      # the long film's description goes through here

def test_a_title_of_order_text_is_refused_before_anything_is_sent(tmp_path):
    f = tmp_path / "a.mp4"; f.write_bytes(b"x")
    with pytest.raises(RuntimeError, match="order text"): PUB.yt_upload(str(f), "What if [NAME] could fly?", "d", [], short=True)
    assert not PUB._fake_get("youtube", "FAKE_a.mp4")

def test_the_read_back_of_a_film_names_it_too(): assert any("order text" in x for x in REL.text_issues("youtube", "A line.\n[placeholder]")) and not REL.text_issues("youtube", "A line.")

def test_a_long_films_title_of_order_text_is_passed_over_before_any_money(p):
    from whatifs import joinfilm as JF, setplan as SPL
    with pytest.raises(JF.Held, match="title"): JF.words({"title": "What if [NAME]", "links": []}, 1)
    assert "raw" not in {c for c, _s in SPL.faults(p)}; p["film"]["title"] = "What if [NAME] could fly?"; assert "raw" in {c for c, _s in SPL.faults(p)} and "raw" not in SPL.SOFT

def test_a_comment_of_order_text_is_not_posted():
    assert PUB.yt_comment("V1", "Who would you be? {question}") is None and PUB.yt_comment("V1", "Who would you be?")

def test_a_story_with_such_a_title_is_broken_before_a_picture_is_paid():
    from tests.test_story_voice import first
    st = first(); assert "raw" not in [c for c, _ in ST.faults(st)]; assert "raw" in [c for c, _ in ST.faults(dict(st, title="What if [NAME] could fly?"))] and "raw" in ST.BROKEN

def test_a_story_film_carries_no_fixed_line_and_a_science_short_keeps_its_own():
    both = lambda r: str(REL.texts(r)); assert REL.HOW not in both(ROW) and REL.PROMISE not in both(ROW) and REL.HOW in both(dict(ROW, slate=""))

def test_the_long_road_passes_over_a_title_of_order_text_and_takes_the_promise_when_none_is_left():
    from whatifs import episode as EP
    plan = lambda *t: EP.plan_check({"shots": [{"type": "still", "prompt": "a dog"}], "plan": {}, "vo": {"duration": 900}, "d": {"promise": {"title": "What If You Woke Up Small?"}}, "pkg": {"titles": list(t)}}, [{"text": "You wake up."}])["pkg"]["titles"]
    assert plan("[TITLE]", "What If X?") == ["What If X?"] and plan("[TITLE]") == ["What If You Woke Up Small?"]
