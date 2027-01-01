"""JOB 112: a look that counts - a refused idea goes back to its writer with its reasons, the story is heard by another maker than its teller, and a broken rule of the opening seconds reaches the next teller. See docs/CURRENT/SYSTEM.md."""
import datetime as dt

from whatifs import comicidea as CI, comicwrite as CW

NOW = dt.datetime(2027, 1, 1, 6, 0, tzinfo=dt.timezone.utc)


def asker(*replies):
    """A model stand-in: each call gets the next reply; every call is kept."""
    calls, left = [], list(replies)
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        calls.append({"role": role, "step": step}); return left.pop(0) if left else {}
    ask.calls = calls
    return ask


def idea(n):
    return {"title": f"What If You Counted Every Cloud {n}", "wish": f"to see tomorrow {n}", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "gift",
            "rule": "every cloud counted stays", "catch": "one counted cloud a day rains", "stakes": "your home", "pitch": "An invented idea for a test."}


def two_noes(n):
    return {"n": n, "friend": "no: nobody would tell it on", "loses": "no: it is not plain who loses", "see": "yes", "stakes": "yes", "rule": "yes", "catch": "yes", "best": 5 + n}


# ------------------------------------------------------------------ 1: a refused round goes back to its writer (K46), and the idea that goes on carries why it was refused
def test_a_round_whose_ideas_are_all_refused_goes_back_to_its_writer_before_one_is_filmed(setting):
    setting("WORLDS_ON", "FALSE")
    got, no = [idea(1), idea(2)], []
    assert CI.judge(got, asker({"ideas": [two_noes(1), two_noes(2)]}), refused=no) == []      # the round's own judgement: nothing stands yet, so _once_more asks the writer once more with the reasons
    assert sorted(x[2]["title"] for x in no) == sorted(i["title"] for i in got) and all(set(x[3]) == {"friend", "loses"} for x in no)
    assert all({q for q, _why in x[2]["deepen"]} == {"friend", "loses"} for x in no)      # whichever refused idea goes on at last, its teller hears why


def test_the_best_of_a_refused_round_goes_on_with_the_judges_reasons(setting):
    setting("WORLDS_ON", "FALSE")
    got = [idea(1), idea(2)]
    out = CI.judge(got, asker({"ideas": [two_noes(1), two_noes(2)]}))      # no second ask is possible (refused not given): K17 C, the best goes on
    assert len(out) == 1
    said = dict((q, why) for q, why in out[0].get("deepen") or [])
    assert set(said) == {"friend", "loses"} and "nobody would tell it on" in said["friend"]


# ------------------------------------------------------------------ 2: the story and its first passage are judged by another maker than the one who told them
def test_the_story_and_its_first_passage_are_judged_by_another_maker_than_their_teller():
    teller = CW.answers(CW.ROLE["telling"][0])[0]
    assert CW.answers(CW.ROLE["openings"][0])[0] == teller
    for step in ("telling_reader", "openings_pick"):
        assert CW.answers(CW.ROLE[step][0])[0] != teller, step
