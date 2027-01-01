"""JOB K38e: a film's stop stays a stop over the month, and a Short is staged anew, moves by the machine and borrows a wide scene only where nobody can be cut. See docs/CURRENT/SYSTEM.md."""
import json, re
import pytest
from whatifs import comicfilm as CF, core, freemotion as FM, governor as G, paintalive as PA, scenecut as SC
from tests.test_k23_month_money import JAN1, jan, january_cells, machine, pay      # jan is a fixture

CAP = 1500.0


def film(k, own, booked, share=115.0, first=None, day=None):
    """The k-th film of the month: its own rupees, its paid machine as booked, the even share on its paper."""
    fid = f"SC{k:02d}"; begun = day or f"2027-01-{k:02d}T06:00:00Z"
    paper = {"id": fid, "begun": begun, "machine_share_inr": share, **({"machine_first_inr": first} if first is not None else {})}
    core.store().append(CF.ST.TAB, [{"ts": begun, "kind": CF.PAPER, "id": fid, "short_id": "made", "json": json.dumps(paper)}])
    if own: pay(fid, own, JAN1)
    if booked: pay(fid, booked, JAN1, provider="modal", item="rented_machine")
    return fid


@pytest.fixture
def month(jan, setting):
    setting("COMIC_FILM_MAX_INR", str(int(CAP)))
    return jan


def test_the_first_film_of_the_month_has_nothing_to_take_off(month):
    assert CF._had(film(1, 900.0, 511.0)) == pytest.approx(1411.0)


def test_the_sixth_film_takes_off_only_what_the_first_five_left(month):
    for k in range(1, 6): film(k, 1300.0, 75.0)      # each leaves Rs 40 of its own share unused
    six = film(6, 900.0, 500.0)
    assert CF._had(six) == pytest.approx(1400.0 - 200.0)      # Rs 385 past its share, Rs 200 left by the five


def test_scenes_asked_a_second_time_are_the_films_own_money(month):
    for k in range(1, 6): film(k, 1000.0, 0.0)      # they had the free dollars
    six = film(6, 100.0, 1022.0, first=511.0)
    assert CF._had(six) == pytest.approx(1122.0 - (511.0 - 115.0))


def test_a_month_whose_first_films_took_their_whole_share_leaves_nothing(month):
    for k in range(1, 6): film(k, 1000.0, 115.0)
    assert CF._had(film(6, 900.0, 600.0)) == pytest.approx(1500.0)


def test_another_months_films_leave_nothing_and_unread_books_take_nothing_off(month, monkeypatch):
    for k in range(1, 6): film(k, 1000.0, 0.0, day=f"2026-12-{k:02d}T06:00:00Z")
    assert CF._had(film(6, 900.0, 600.0)) == pytest.approx(1500.0)
    core.store().append(CF.ST.TAB, []); two = film(7, 900.0, 0.0); eight = film(8, 900.0, 600.0)
    assert CF._had(eight) < 1500.0 and CF._had(two) == pytest.approx(900.0)
    monkeypatch.setattr(G, "costs_unread", lambda: True)
    assert CF._had(eight) == pytest.approx(1500.0)


def test_all_the_months_films_together_never_cost_more_than_their_count_times_the_stop(month):
    """Every film spends all its gate lets it, in turn, and then the earlier ones try to spend more."""
    ids = [film(k, 1000.0, 0.0) for k in range(1, 6)] + [film(6, 0.0, 511.0)]
    for fid in [ids[-1]] + ids[:-1] + [ids[-1]]:
        room = CAP - CF._had(fid)
        if room > 0: pay(fid, room, JAN1)
    total = sum(float(r.get("inr") or 0) for r in core.store().rows("Cost_Log") if str(r.get("episode_id")) in ids)
    assert total <= len(ids) * CAP + 0.01, total


# ------------------------------------------------------------------ the Short
def test_little_machine_money_gives_fewer_shorts_never_still_ones(jan, setting, monkeypatch):
    january_cells(setting); setting("SCENE_ON", "TRUE"); setting("STORY_3D_ON", "FALSE"); setting("COMIC_FILM_MAX_INR", "1500")
    def carried(left_all):
        monkeypatch.setattr(PA, "month_usd_left", lambda: (0.0, 8 * PA.FILM_USD + left_all))
        k, _own, moving = G.shorts_carried(JAN1, 8, 100000.0)
        assert moving == pytest.approx(k * PA.SHORT_USD * core.S("USD_INR", float), abs=0.01)      # every Short counted has its machine money
        return k
    assert [carried(x) for x in (0.0, 0.5, 2.5, 6.6)] == [0, 0, 2, 7]      # a Short is reckoned at USD 0.9 since 1 Jan 2027
    monkeypatch.setattr(PA, "spare_usd", lambda: 0.5); monkeypatch.setattr(PA, "order", lambda *a, **k: pytest.fail("a still Short was ordered"))
    assert PA.phone({"ep": "S1"}, [], {"painted": {}}, ".", lambda: None, lambda inr: True, take=lambda *a, **k: {}) == 0.0


def short_of_two(tmp_path, who):
    """A Short of two views; the wide shot of the second has `who` in it. Its own clips: the first comes, the second fails."""
    (tmp_path / "fields").mkdir(exist_ok=True)
    for name in ("own.mp4", "wide.mp4", "still.png"): (tmp_path / "fields" / name).write_bytes(b"x")
    wide = [{"w": 1920, "h": 1080, "fps": 30, "secs": 4.0, "layers": [{"pic": "fields/a.png", "flow": f"s{k}", "fields": []}], "cam": {"push": [1, 1]}} for k in (1, 2)]
    ups = [dict(wide[k], w=1080, h=1920, layers=[{"pic": "fields/u.png", "flow": f"u{k}", "fields": []}], at=k) for k in (0, 1)]
    clip = lambda f: {"pic": f"fields/{f}", "still": "fields/still.png", "secs": 4.0, "head": 0.0}
    shots = [{"n": 1, "flow": {"who": []}}, {"n": 2, "flow": {"who": who}}]
    script = {"painted": {"plans": wide, "shots": shots, "alive": {"views": {PA.name_of(x): clip("wide.mp4") for x in wide}}}}
    return ups, script, clip("own.mp4")


@pytest.mark.parametrize("who, moved, second", [([], 1.0, "fields/wide.mp4"), ([{"name": "a man at the left edge"}, {"name": "a woman at the right edge"}], 0.5, None)])
def test_a_short_with_one_failed_clip_borrows_the_wide_scene_only_where_nobody_can_be_cut(jan, setting, monkeypatch, tmp_path, who, moved, second):
    setting("PAINT_ALIVE_ON", "TRUE"); ups, script, own = short_of_two(tmp_path, who); first = PA.name_of(ups[0])
    monkeypatch.setattr(PA, "spare_usd", lambda: 2.0); monkeypatch.setattr(PA, "order", lambda *a, **k: {"pics": {}, "views": {first: own}})
    assert PA.phone({"ep": "S1"}, ups, script, str(tmp_path), lambda: None, lambda inr: True, take=lambda *a, **k: {}, film="SC01") == moved
    assert ups[0]["layers"][0]["film"]["pic"] == "fields/own.mp4" and ups[1]["layers"][0].get("film", {}).get("pic") == second


def test_the_plan_and_the_page_count_the_same_films_and_then_the_shorts(monkeypatch):      # a Short never costs a film
    from tools import gen_docs as GEN
    monkeypatch.setitem(core.DEFAULTS, "MOVERS", ("own", core.DEFAULTS["MOVERS"][1]))      # the page as it ships: our own movement makes every film (the owner, 1 Jan 2027); conftest holds the older tests on the machine's road
    month = GEN.render_month_money().split("## A month: ")[1].split("## What gives way")[0]
    films, shorts = map(int, re.match(r"(\d+) long films and (\d+) Shorts", month).groups()); left = float(re.search(r"\| left under the top \| \| (-?[0-9,.]+) \|", month)[1].replace(",", ""))
    assert films >= 14 and films * SC.limit() - 2 <= shorts <= films * SC.limit() and "their moving pictures on the machine" in month and left >= -0.5, month      # 2 Jan 2027: the second poses (the order: 8 to 12 a film) cost Rs 35 a film: two of 42 Shorts do not fit by Rs 12; half a rupee is the rounding of governor.shorts_carried
