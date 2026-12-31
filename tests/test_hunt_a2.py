"""Hunt A 2: films laid aside are taken up in a new month: the new film waits behind every one of them."""
import datetime as dt, json
from whatifs import comicfilm as CF, core, setfilm as SF, setplan as SPL
from tests.test_comicfilm import NOW, bought_drawings, road      # road, bought_drawings: fixtures

D = dt.timedelta(days=1)


def _stuck(k, now):
    SPL._row(CF.IDEA, f"idea-{k}", now, ts=core.iso(now), json=SPL._js({"title": f"Stuck {k}", "wish": f"w{k}", "state": "taken"}))
    p = {"id": f"SC{k}", "idea": f"idea-{k}", "title": f"Stuck {k}", "step": "check", "jobs": 1, "rounds": 0, "flowing": True}
    CF._keep(p, now); SPL._row(SF.MADE, f"SC{k}|voice", now, short_id="drive:v", json="{}")      # its voice is paid
    CF._lay_aside(p, "its check gave no verdict", now)


def test_in_a_new_month_a_new_film_is_begun_within_two_weeks(road):
    for k in range(5): _stuck(k, NOW + k * dt.timedelta(minutes=1))
    now = dt.datetime(NOW.year + (NOW.month == 12), NOW.month % 12 + 1, 1, 12, tzinfo=NOW.tzinfo); start = now; begun = []
    while now < start + 40 * D:
        p = CF.current()
        if not p:
            p = CF.begin(now)
            if p: begun.append(((now - start).days, p["id"], p["idea"]))
        elif not CF._waited_out(p, "its check gave no verdict", now): CF._keep(p, now)      # the stuck film waits on, and the job keeps its paper
        if p and p["idea"] in ("idea-kettle", "idea-spoon"): break
        now += D
    assert begun and begun[-1][2] in ("idea-kettle", "idea-spoon") and begun[-1][0] <= 14, begun
