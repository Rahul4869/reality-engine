"""THE FOUR TITLE FORMS IN THE IDEA STEP (2 Jan 2027, row 41): the order for ideas takes all four, the screen lets them stand, the last films' forms take turns. Offline, made-up titles only."""
import json
import pytest
from whatifs import clickrules as CK, comicidea as CI, core, daytwo as DT
from tests.test_k98 import TITLES
from tests.test_worlds_27dec import SURV


@pytest.fixture(autouse=True)
def _on(setting):
    for k in ("WORLDS_ON", "CLICK_RULES_ON", "TITLE_FORM_QUOTA_ON"): setting(k, "TRUE")


def films(*titles):
    for n, t in enumerate(titles): CK.note(f"T{n}", title=CK.title_features(t))


def test_it_ships_on(): assert core.DEFAULTS["TITLE_FORM_QUOTA_ON"][0] == "TRUE"


def test_the_order_for_ideas_takes_all_four_forms_and_the_cell_off_is_the_old_order(setting):
    s = CI.IDEA_SYSTEM; assert all(w in s for w in CK.FORMS_SAID) and 'A title begins "What If ", holds' not in s and "at most two of one form in every five" in s and "odd half last" in s and len(s) < len(CI._IDEA_SYSTEM_NEW) + 9000
    setting("TITLE_FORM_QUOTA_ON", "FALSE"); old = CI.IDEA_SYSTEM; assert 'A title begins "What If ", holds "You" or "Your" somewhere' in old and "two short beats" not in old


@pytest.mark.parametrize("form,title", list(TITLES.items()))
def test_an_idea_in_each_form_stands(setting, form, title):
    later = []; got, why = CI.screen([dict(SURV, title=title)], later=later); assert [i["title"] for i in got] == [title] and not later, why
    setting("TITLE_FORM_QUOTA_ON", "FALSE"); got, why = CI.screen([dict(SURV, title=title)], later=[]); assert bool(got) == (form == "what-if")


def test_no_form_or_nobody_spoken_to_is_still_thrown_out():
    for t in ("The Kettle That Flew", "What If A Kettle Flew", "I Waited 9 Years. The Kettle Never Boiled."): assert CI.screen([dict(SURV, title=t)], later=[])[0] == [], t
    assert "title" in CI._lacking(dict(SURV, title="The Kettle That Flew"), {}) and "title" not in CI._lacking(dict(SURV, title=TITLES["confession"]), {})


def test_the_form_two_of_the_last_four_films_had_waits_and_the_writer_is_told_first():
    films("What If You Sold The Lamp", TITLES["number"], "What If Your Door Sang"); later = []
    got, _w = CI.screen([dict(SURV, title=TITLES["what-if"])], later=later); assert got == [] and "another form" in later[0][1][0]
    assert CI._worn_forms() == "TITLE FORMS OF OUR LAST FILMS: a what-if, a number, a what-if. No new title is a what-if."
    assert CI.screen([dict(SURV, title=TITLES["confession"])], later=[])[0]


def test_nothing_is_said_of_forms_while_no_film_is_known_or_the_cell_is_off(setting):
    assert CI._worn_forms() == ""; films(TITLES["number"]); assert CI._worn_forms().endswith("a number."); setting("TITLE_FORM_QUOTA_ON", "FALSE"); assert CI._worn_forms() == ""


def test_the_further_titles_of_one_film_take_the_four_forms_and_never_wait_for_their_turn():
    films("What If You Sold The Lamp", "What If Your Door Sang"); asked = []
    def ask(role, prompt, system="", **k): asked.append(system); return json.dumps({"titles": ["What If You Heard The Kettle Twice", TITLES["confession"]]})
    assert len(CI.more_titles(TITLES["what-if"], "It rang.", "", ask)) == 2 and len(asked) == 1 and CK.FORMS_SAID[2] in asked[0] and DT._lawful("What If You Heard The Kettle Twice")
