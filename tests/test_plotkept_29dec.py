"""RULES 41 (29 Dec 2026, the film the pipeline made alone): a whole plot was asked anew four times and its film refused for two sentences meant for the words under the film and for a count beside the story. Now the plot stands, the sentences are left out, the counts go to the one mend, and a reply nobody could read sends the idea back to the list."""
import datetime as dt, json
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core
from tests.test_comicwrite import spine as make_spine

TITLE = "What If a Hook Held in Empty Air?"


def _with_hook(setting, first):
    setting("COMIC_DRAWER", "cutout"); setting("NEXT_FILM_ON", "TRUE")
    d = make_spine(); d["rule"] = "A hook set into empty air holds whatever hangs from it."
    d["last"] = "The lantern hangs from the hook in empty air over the harbour."
    d["desc_hook"] = [first, "What hangs up there can fall on everybody he loves before the morning comes."]
    return d


def test_the_words_of_the_premise_tell_no_ending(setting):
    d = _with_hook(setting, "One evening he sets a hook into empty air and finds that whatever hangs there stays.")
    assert CW.desc_hook_of(d, TITLE) == d["desc_hook"]


def test_the_ending_itself_is_still_named_and_costs_no_plot(setting):
    d = _with_hook(setting, "At last the lantern hangs quietly over the sleeping harbour and lights everybody home.")
    d["last"] = "The lantern hangs quietly over the sleeping harbour and lights the boats."
    with pytest.raises(ValueError, match="tells the ending"): CW.desc_hook_of(d, TITLE)
    assert CW.read_spine(d, strict=True, title=TITLE) is d and "desc_hook" not in d


def test_two_sentences_in_one_place_keep_the_first(setting):
    a = "He owns a small workshop by the sea where nobody ever asks him for anything."
    d = _with_hook(setting, a + " Then it changes.")
    assert CW.desc_hook_of(d, TITLE)[0] == a


@pytest.mark.parametrize("why,state,closed", [("its script: spine: the reply could not be read twice (x)", "waiting", "broken: "), ("its script: the strangers still do not tell the same story", "taken", "refused: ")])
def test_a_reply_nobody_could_read_gives_the_idea_back(monkeypatch, why, state, closed):
    from whatifs import setplan as SPL, storyshort as ST
    from whatifs.org import finance as FIN
    now = dt.datetime(2026, 12, 30, 15, tzinfo=dt.timezone.utc); core.store().ensure_tabs()
    SPL._row(CF.IDEA, "CI-one", now, title="What If One?", json=SPL._js({"title": "What If One?", "wish": "w", "state": "taken"}))
    p = {"id": "SC1", "idea": "CI-one", "title": "What If One?", "step": "ordered"}; CF._keep(p, now)
    monkeypatch.setattr(FIN, "wide_run", lambda *a, **k: ("ran", why))
    assert CF._go_on(p, now, lambda *a, **k: "") == why
    row = next(r for r in ST.rows(CF.IDEA) if r["id"] == "CI-one"); paper = next(r for r in ST.rows(CF.PAPER) if r["id"] == "SC1")
    assert json.loads(row["json"])["state"] == state and str(paper["short_id"]).startswith(closed)
