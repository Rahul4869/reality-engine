"""A SHORT MOVES BY THE NEXT MAKER TOO (1 Jan 2027, paintalive.order and phone): what the month's machine has no dollars for goes to the next maker in the cell MOVERS, upright, and not to Google at many times the price;
the one first scene that is bought for a Short stays at Google until the cell SHORT_FIRST_BY says otherwise. No key, no network, no paid call; everybody here is invented."""
import json, os

import pytest

from tests.test_alive_asks_1jan import moving      # noqa: F401 - a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing      # noqa: F401 - a fixture
from tests.test_movers_1jan import NEXT, THIRD, film, silent_for      # noqa: F401 - film is a fixture
from whatifs import comicfilm as CF, lookfirst as LF, movers as MV, paintalive as PA, sellers as SL

TALL = NEXT.replace("_wide_", "_tall_")


@pytest.fixture
def short(film, monkeypatch, setting):      # noqa: F811
    """make(scenes, MOVERS, great = may its one first scene be bought, ...) -> (folder, desk, go(room, had, ask)): a Short whose views are these scenes, paid by the film LOOKT."""
    def make(n=8, movers=f"modal,{NEXT}", great=1, machine_short=True, **k):
        setting("PAINT_GREAT_CLIPS", "4"); p, s, wd, desk = film(n, movers, **k); desk.paid = []; buy = desk.buy
        def booked(kind, text, ep, path, start=None, **z): desk.paid.append(ep); return buy(kind, text, ep, path, start=start, **z)
        monkeypatch.setattr(SL, "buy", booked); monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(PA, "month_usd_left", lambda: (0.0, 0.0 if machine_short else 1e6))
        monkeypatch.setattr(CF, "_keep", lambda q: pytest.fail("a Short has no paper of the comic films"))
        one = {"id": "SH1"}; go = lambda room=0.0, had=None, ask=None: PA.order(one, s, wd, desk.take, ask or desk.ask, room=room, up=True, had=had, film=("LOOKT", great, lambda inr: inr <= desk.left + 1e-9))
        return one, desk, go
    return make


def kinds(desk): return [k for _n, k, _t in desk.sold]


def test_what_the_machine_cannot_pay_goes_to_the_next_maker_upright_and_the_first_scene_stays_at_google(short):
    one, desk, go = short(); known = go(); k = kinds(desk)
    assert len(known["views"]) == 8 and not desk.made and sum(x.startswith("clip_omni_tall_") for x in k) == 1 and k.count(TALL) == 7
    assert len(k) == 8 == len({n for n, _k, _t in desk.sold}) and set(desk.paid) == {"LOOKT"}      # each scene once; booked on its film, whose stop is asked


def test_the_cells_word_gives_the_first_scene_to_the_next_maker_too(short, setting):
    setting("SHORT_FIRST_BY", "movers"); one, desk, go = short(); known = go(); assert kinds(desk) == [TALL] * 8 and len(known["views"]) == 8


def test_named_alone_everything_is_bought_as_before(short, setting):
    for word in ("google", "movers"):
        setting("SHORT_FIRST_BY", word); one, desk, go = short(movers="modal"); known = go(); assert len(known["views"]) == 8 and all(x.startswith("clip_omni_tall_") for x in kinds(desk)) and len(desk.sold) == 8 and not PA.phone_beside("LOOKT")


def test_a_maker_of_wide_scenes_only_never_stands_in_a_shorts_way(short):
    one, desk, go = short(movers=f"modal,{THIRD}"); known = go(); assert MV.shape(THIRD, True) is None and not PA.phone_beside("LOOKT") and len(known["views"]) == 8 and all(x.startswith("clip_omni_tall_") for x in kinds(desk))


def test_a_scene_too_long_for_the_next_maker_is_bought_as_before(short, monkeypatch):
    monkeypatch.setattr(MV, "long_enough", lambda name, secs, up: False); one, desk, go = short(); assert len(go()["views"]) == 8 and all(x.startswith("clip_omni_tall_") for x in kinds(desk))


def test_the_machine_goes_first_and_only_the_rest_is_bought(short):
    one, desk, go = short(great=0); known = go(room=.6); made = {n for lot in desk.made for n in lot}
    assert made and {n for n, _k, _t in desk.sold} == set(range(1, 9)) - made and set(kinds(desk)) == {TALL} and len(known["views"]) == 8


def test_what_the_machine_was_refused_for_goes_to_the_next_maker(short):
    one, desk, go = short(great=0, no=lambda n, at: n in (2, 5)); known = go(room=9.0); assert {n for n, _k, _t in desk.sold} == {2, 5} and len(known["views"]) == 8


def test_nothing_is_bought_over_the_films_stop(short):
    one, desk, go = short(great=0, left=3 * PA.great_inr(NEXT) + PA.looks_inr(1, True) + .5); known = go(); assert len(desk.sold) == 3 == len(known["views"]) and desk.lowest >= PA.looks_inr(1, True)


def test_a_bought_clip_nobody_judged_is_not_paid_again(short):
    one, desk, go = short(great=0); known = go(ask=silent_for(desk, "next")); n = len(desk.sold); assert n and not known["views"] and len(known["bought"]) == n
    known = go(had=json.loads(json.dumps(known))); assert len(known["views"]) == 8 and len({m for m, _k, _t in desk.sold}) == len(desk.sold) == 8


def test_the_brake_of_a_maker_is_kept_on_the_shorts_own_record(short):
    one, desk, go = short(great=0, bad=lambda n, kind: True); go(); n = len(desk.sold); assert MV.braked(one, NEXT) and n <= 2 * 8      # judged by refusals, each in two ways at most
    go(); assert not [k for k in kinds(desk)[n:] if k == TALL]


def test_a_short_may_begin_while_the_machine_is_shut_and_gives_it_no_room(monkeypatch, setting):
    from whatifs import freemotion as FM, setfilm as SF, shorts2 as SH
    seen = []; monkeypatch.setattr(PA, "on", lambda: True); monkeypatch.setattr(PA, "ready", lambda: False); monkeypatch.setattr(PA, "short_usd", lambda *a: 0.0); monkeypatch.setattr(SH, "time_left_min", lambda: None)
    for k in FM.KEYS: monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(PA, "order", lambda one, *a, **k: seen.append((a[4], k["up"], k["film"][0], dict(one))) or one.update(alive_brakes={NEXT: {"by": LF.sign()}})); go = lambda p: PA.phone(p, [], {"painted": {}}, ".", lambda: None, lambda inr: True, film="LOOKT")
    monkeypatch.setattr(PA, "phone_beside", lambda lid: False); p = {"ep": "S1"}; go(p); assert not seen and not p.get("alive_asked")      # nobody can carry it: it is not begun
    monkeypatch.setattr(PA, "phone_beside", lambda lid: True); go(p); assert seen[0][:3] == (0.0, True, "LOOKT") and p["alive_asked"] and p["alive_brakes"]
    p.pop("alive_asked"); go(p); assert seen[1][3]["alive_brakes"]      # the second try knows whose brake has fallen


def test_who_can_stand_for_a_short(monkeypatch, setting):
    monkeypatch.setattr(MV, "able", lambda p: [m for m in MV.list_() if m != "modal"])
    for word, yes in (("modal", False), (f"modal,{NEXT}", True), (f"modal,{THIRD}", False), (NEXT, True)): setting("MOVERS", word); assert PA.phone_beside("LOOKT") is yes
    assert PA.phone_beside(None) is False
