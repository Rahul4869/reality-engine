"""29 Dec 2026: the judge's seventh question of a world, "asks": does the title alone leave one big question open."""
import pytest
from whatifs import comicidea as CI

IDEA = lambda t: {"title": t, "wish": "w", "form": "survive"}
YES = {"friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "wants": "yes", "sense": "yes", "asks": "yes", "best": 7}


def judge(*answers):
    seen = []
    def ask(role, prompt, system="", **k):
        seen.append(system); return {"ideas": [dict(a, n=n) for n, a in enumerate(answers, 1)]}
    got = [IDEA(f"T{n}") for n in range(1, len(answers) + 1)]
    return [i["title"] for i in CI.judge(got, ask)], seen


def test_a_no_on_asks_puts_an_idea_behind_like_any_other_no(setting):
    setting("WORLDS_ON", "TRUE")
    stood, seen = judge(dict(YES, asks="no", best=9), YES)
    assert stood == ["T2", "T1"] and len(seen) == 1 and "asks = " in seen[0] and "seven questions" in seen[0]


def test_an_answer_without_asks_keeps_its_verdict_and_asks_alone_never_empties_a_round(setting):
    setting("WORLDS_ON", "TRUE")
    old = {k: v for k, v in YES.items() if k != "asks"}
    assert judge(old)[0] == ["T1"]
    assert judge(dict(YES, asks="no"), dict(YES, asks="no", sense="no"))[0] == ["T1"]


def test_with_worlds_off_the_question_is_not_asked(setting):
    setting("WORLDS_ON", "FALSE")
    stood, seen = judge(dict(YES, asks="no", rule="yes", catch="yes"))
    assert stood == ["T1"] and "asks" not in seen[0]
