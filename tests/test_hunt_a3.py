"""Hunt A 3: films laid aside are no ideas in stock."""
from whatifs import comicfilm as CF, comicidea as CI, core, setplan as SPL
from tests.test_comicfilm import NOW


def test_films_laid_aside_do_not_stop_the_search_for_new_ideas(setting):
    setting("COMIC_FILMS_MONTH", "14"); worlds = ["night train", "deep sea", "old palace", "snow mountain", "desert city", "space station", "jungle river", "harbour town"]
    for k in range(CI.stock()):
        SPL._row(CF.IDEA, f"idea-{k}", NOW, ts=core.iso(NOW), json=SPL._js({"title": f"T{k}", "wish": f"w{k}", "world": worlds[k], "state": "taken"}))
        p = {"id": f"SC{k}", "idea": f"idea-{k}", "title": f"T{k}", "step": "check", "flowing": True}; CF._keep(p, NOW); CF._lay_aside(p, "its check gave no verdict", NOW)
    assert not CF.ideas(NOW), "none of them may be begun now"
    assert CI.needed(), f"no new idea is searched, {CI.stock()} films laid aside fill the stock"
