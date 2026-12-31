"""30 Dec 2026: one painting was given to three film makers; one kept the figure and gave it weight. A film's greatest moments are bought from it, only out of what the film's own stop has left over;
everything else stays with the free machine or stands still. The film under test and its helpers: test_paintalive_30dec.py."""
import os
import pytest
from whatifs import cloud_motion as CM, comicfilm as CF, core, governor as G, paintalive as PA, paintbuy as PB, samplekinds as SK, sellers as SL
from tests.test_paintalive_30dec import _clip, _eye, _film, _took


@pytest.fixture
def purse(monkeypatch, tmp_path, setting):
    """A film with money for `left` rupees more; every buy is booked, as the ledger does it."""
    from whatifs import setfilm as SF
    b = type("B", (), dict(left=1000.0, bought=[], fail={}))()
    setting("PAINT_GREAT_CLIPS", "3"); setting("PAINT_ALIVE_ON", "TRUE"); monkeypatch.setattr(SK, "_key", lambda pr: "k"); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: after == "pictures" and need <= b.left + 1e-9); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); booked = {}
    monkeypatch.setattr(SL, "booked_inr", lambda: booked.get("last"))
    def buy(kind, text, ep, path, start=None, **k):
        n = len(b.bought); b.bought.append((kind, text, os.path.basename(start))); booked["last"] = None
        if n in b.fail:
            if b.fail[n] == "lost": booked["last"] = 29.0
            raise RuntimeError(b.fail[n])
        b.left -= PA.great_inr(); return _clip(path)
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(PA, "GREAT_ATONCE", 1); b.set = monkeypatch.setattr; b.setting = setting; return b


def _go(tmp_path, take=None, room=1.85): s = _film(tmp_path); t = take or _took(tmp_path); return PA.order({"id": "F"}, s, str(tmp_path), take=t, ask=_eye(), room=room), t


def test_the_greatest_moments_are_bought_first_and_the_free_machine_makes_the_rest(purse, tmp_path):
    got, take = _go(tmp_path); assert [x[0] for x in purse.bought] == [PA.GREAT_KIND] * 3 and purse.bought[0][2] == "deed.png" and got["great"] == 3 and got["asked"] == 5 and len(take.jobs) == 2
    assert "great" not in take.jobs[0] and "said" not in take.jobs[0] and len(got["pics"]) + len(got["views"]) == 5
    t = purse.bought[0][1]; assert t.isascii() and len(t) <= SK.TEXT_MOST and "claws at the air" in t and t.startswith(PA.GREAT_HEAD) and t.endswith(PA.GREAT_TAIL)
    assert len(PA.great_words("He falls. " * 300)) <= SK.TEXT_MOST


def test_the_films_own_stop_is_never_passed(purse, tmp_path):
    purse.left = PA.great_inr() * 1.5; got, take = _go(tmp_path); assert len(purse.bought) == 1 and got["great"] == 1 and len(take.jobs) == 4 and purse.left >= 0
    purse.bought.clear(); purse.left = PA.great_inr() * .9; got, take = _go(tmp_path); assert not purse.bought and got["great"] == 0 and len(take.jobs) == 5


def test_side_by_side_they_are_counted_together(purse):
    purse.set(PA, "GREAT_ATONCE", 3); purse.left = PA.great_inr() * 2.5; seen = []
    purse.set(SL, "buy", lambda kind, text, ep, path, start=None, **k: seen.append(path))      # none of the lot is booked yet when the next one is asked
    PA.great({"id": "F"}, [{"key": str(k), "said": "He falls.", "first": "a.png"} for k in range(6)], "."); assert len(seen) == 2


def test_with_no_free_credit_the_great_moments_still_move(purse, tmp_path):
    got, take = _go(tmp_path, take=lambda *a, **k: 1 / 0, room=0.0); assert got["great"] == 3 and got["asked"] == 3 and len(got["pics"]) + len(got["views"]) == 3


def test_a_refused_one_goes_to_the_free_machine_and_a_lost_one_ends_it(purse, tmp_path):
    purse.fail = {0: "declined"}; got, take = _go(tmp_path); assert len(purse.bought) == 3 and got["great"] == 2 and len(take.jobs) == 3 and take.jobs[0]["first"].endswith("deed.png")
    purse.bought.clear(); purse.fail = {0: "lost"}; got, take = _go(tmp_path); assert len(purse.bought) == 1 and got["great"] == 0 and len(take.jobs) == 5


@pytest.mark.parametrize("what", ["none", "nothing alive", "no key", "door shut", "month shut"])
def test_every_no_is_the_road_of_before(purse, tmp_path, what):
    if what == "none": purse.setting("PAINT_GREAT_CLIPS", "0")
    if what == "nothing alive": purse.setting("PAINT_ALIVE_ON", "FALSE")
    if what == "no key": purse.set(SK, "_key", lambda pr: "")
    if what == "door shut": purse.set(SL, "door", lambda k: (False, "no"))
    if what == "month shut": purse.set(G, "extras_allowed", lambda *a, **k: (False, "no"))
    got, take = _go(tmp_path); assert not purse.bought and got["great"] == 0 and len(take.jobs) == 5


def test_what_was_bought_is_looked_at_like_every_other_clip(purse, tmp_path):
    s = _film(tmp_path); got = PA.order({"id": "F"}, s, str(tmp_path), take=_took(tmp_path), ask=_eye(no=(1, 2, 3, 4, 5)), room=1.85); assert len(purse.bought) == 3 and not got["pics"] and not got["views"]


def test_a_finer_sheet_leaves_the_money_for_one_great_moment(purse):
    assert PB.great_kept_inr() == PA.great_inr() > 20; purse.setting("PAINT_GREAT_CLIPS", "0"); assert PB.great_kept_inr() == 0.0
    assert core.DEFAULTS["PAINT_GREAT_CLIPS"][0] == "4" and SK.KINDS[PA.GREAT_KIND]["bound"] >= 3 * 5792 * 12e-6 + 1120 * 1.5e-6


def test_the_free_machine_is_told_the_shape_it_draws():
    import json, sys, types
    seen = []; fake = types.SimpleNamespace(Generator=lambda *a: types.SimpleNamespace(manual_seed=lambda s: s)); old = sys.modules.get("torch"); sys.modules["torch"] = fake
    try:
        for w, h in ((1280, 720), (720, 1280)): CM._gen(lambda **k: seen.append(json.loads(k["prompt"])["aspect_ratio"]) or [[]], "x", "2s", 49, w, h, 1)
    finally:
        if old is None: sys.modules.pop("torch")
        else: sys.modules["torch"] = old
    assert seen == ["16,9", "9,16"]
