"""WHEN THE FILM MACHINE REFUSES, IS EMPTY OR IS SHUT, the next maker in the cell MOVERS takes the scene in the same visit, inside the film's own money (whatifs/movers.py, paintalive.order).
No key, no network, no paid call: the machine, the second maker and the judge are fakes; everybody here is invented."""
import hashlib, json, os, re, sys, types

import pytest

from tests.test_alive_asks_1jan import Moved, moving, visits      # noqa: F401 - moving is a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - flowing is a fixture
from whatifs import comicfilm as CF, freemotion as FM, governor as G, lookfirst as LF, paintalive as PA, samplekinds as SK, sellers as SL

NEXT, THIRD = "clip_longcat_wide_5s", "clip_mischief1_wide_5s"      # five seconds for 0.05 dollar each
BY = lambda known: sorted(c.get("by", "modal") for c in known["views"].values())


class Two(Moved):
    """The machine (no, brings: as in Moved) and a second maker beside it. left = the rupees still free under the film's stop; bad = does the second maker's clip of this scene fail the look; fail = what its seller answers."""
    def __init__(self, wd, painted, no=lambda n, go: False, brings=lambda n, go: True, left=1e6, bad=lambda n, kind: False, fail=None):
        super().__init__(wd, painted, no, brings); self.left, self.bad, self.fail, self.sold, self.whose, self.booked, self.lowest = left, bad, fail, [], {}, None, left      # whose = {a scene: the kind its last clip was bought in}, of the machine's own none
    def take(self, what, jobs, ep, film=None, watch=None):
        for j in jobs: self.whose.pop(j["key"], None)
        return super().take(what, jobs, ep, film=film, watch=watch)
    def fits(self, p, need, after): return need <= self.left + 1e-9
    def buy(self, kind, text, ep, path, start=None, **k):
        key = "v" + os.path.basename(start)[len("alive_v"):-len(".png")]; n = self.of[key]; self.sold.append((n, kind, text)); self.booked = None
        if self.fail: self.booked = PA.great_inr(kind) if self.fail == "lost" else None; raise RuntimeError(self.fail)
        self.left -= PA.great_inr(kind); self.lowest = min(self.lowest, self.left); self.whose[key] = kind
        with open(path, "wb") as f: f.write(b"clip")
    def ask(self, system, prompt, images, ep):
        if system == PA.DIRECT or "\nSCENES\n" in prompt: return super().ask(system, prompt, images, ep)
        part = list(Moved.table); self.judged += 1
        return {"rows": [{"row": k + 1, "ok": not (self.bad(self.of[key], self.whose[key]) if key in self.whose else self.no(self.of[key], self.goes.get(key, 0))), "good": 1, "why": "somebody vanishes"} for k, key in enumerate(part)]}


@pytest.fixture
def film(moving, monkeypatch, setting):      # noqa: F811
    """make(scenes, MOVERS, ...) -> (paper, script, folder, desk)."""
    monkeypatch.setattr(__import__("subprocess"), "run", lambda *a, **k: types.SimpleNamespace(returncode=1, stdout=b"", stderr=b"")); monkeypatch.setattr(PA, "_smooth", lambda path: False)      # a fake clip is not packed: it is copied
    setting("USD_INR", "117"); monkeypatch.setattr(PA, "GREAT_ATONCE", 3); monkeypatch.setattr(SK, "_key", lambda pr: "k"); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    def make(n=20, movers=f"modal,{NEXT}", **k):
        setting("MOVERS", movers); p, s, wd = moving([shot(i) for i in range(1, n + 1)]); desk = Two(wd, s["painted"], **k)
        monkeypatch.setattr(CF, "_fits", desk.fits); monkeypatch.setattr(SL, "buy", desk.buy); monkeypatch.setattr(SL, "booked_inr", lambda: desk.booked)
        return p, s, wd, desk
    return make


def money(scenes):
    """The rupees under which exactly so many scenes are bought: beside them the film keeps its Short's paintings, the look at the clips and its last looks."""
    from whatifs import eyemend as EYE, flowplan as FP
    return scenes * PA.great_inr(NEXT) + FP.short_inr() + EYE.aside_inr({"id": "LOOKT", "flags": {}}) + PA.looks_inr(1, True) + PA._last_looks_inr(None) + 1.0


def go(p, s, wd, desk, room=9.0, had=None): return PA.order(p, s, wd, desk.take, desk.ask, room=room, had=had)


# ------------------------------------------------------------------ (6) named alone, the machine is asked as ever
def machine_alone(film, monkeypatch, setting, tmp_path):
    """Everything the film machine and the seller are handed, and what stands on the film's papers after it, in four films: a good one, one that brings little, one the brake stops, one the month's room is too small for, with bought openings."""
    said = []
    for k, (room, great, no, brings) in enumerate(((9.0, "0", lambda n, go: go == 1 and n in (2, 5, 20), lambda n, go: True), (9.0, "0", lambda n, go: False, lambda n, go: n < 4), (9.0, "4", lambda n, go: n < 9, lambda n, go: True), (.6, "4", lambda n, go: n == 7, lambda n, go: True))):
        setting("PAINT_GREAT_CLIPS", great); p, s, wd, desk = film(22, "modal", no=no, brings=brings); known = go(p, s, wd, desk, room)
        said.append(json.dumps([[{**j, "first": os.path.basename(j["first"])} for j in lot] for lot in desk.lots] + [desk.made, desk.sold, known, p], sort_keys=True).replace(json.dumps(wd)[1:-1], ""))
        for f in os.listdir(os.path.join(wd, "fields")): os.remove(os.path.join(wd, "fields", f))
    if os.environ.get("GOLD_OUT"): open(os.environ["GOLD_OUT"], "w", newline="\n").write("\n".join(said))      # every letter of it, for a look beside another version of the code
    said = [re.sub(r'"deed": "unjudged",? ?', "", x.replace(LF.sign(), "SIGN")) for x in said]; words = {}      # the clip sorter's note is nobody's order: since 1 Jan 2027 only the clips seen in large carry it
    for k, x in enumerate(said): said[k] = re.sub(r'("words": |v[0-9a-f]{10}: )"((?:[^"\\\\]|\\\\.)*)"', lambda m: m[1] + str(words.setdefault(m[2], len(words))), x)      # which scene got the same words as before and which got others; how they are worded is other tests' matter
    said = [hashlib.sha256(x.encode()).hexdigest()[:16] for x in said]
    if os.environ.get("GOLD_OUT"): open(os.environ["GOLD_OUT"] + ".hash", "w", newline="\n").write(json.dumps(said))
    return said


BEFORE = ['8adc233a0b0a5a34', 'd114301870676662', '5b98b28ab23448d9', 'b183b5dd404222c6']      # the same four films, one start of the machine each (pull request 92). On 1 Jan 2027 every letter of them was compared on the code right before MOVERS (13b76f30) and right after it (af827349): the same; since then only the note "deed: unjudged" of the clip sorter came to each clip
# 2 Jan 2027: the fourth film's order alone is another (ae0cd51c652e21c1 before): its opening words and its eyes are the grown-up look's
# Compared letter by letter again with 3935a405: the machine's orders are the same in all four. Wanted since then: two notes, "lands" (the blow falls on its word, 92be4deb) and "machine_need_usd" (the stop rule, 77ca4ca7);
# and in the fourth film, whose part of the month carries 4 of its 22 scenes, the 18 that lack are bought once each inside its own stop instead of left still (77ca4ca7, paintalive.order: "what lacks is bought, where that makes it move")


def test_named_alone_the_machine_is_sent_the_same_orders_and_the_same_is_bought(film, monkeypatch, setting, tmp_path):
    assert machine_alone(film, monkeypatch, setting, tmp_path) == BEFORE


def test_how_orders_are_signed_does_not_hang_on_the_list(setting):
    was = LF.sign(); setting("MOVERS", f"own,{NEXT},modal"); assert LF.sign() == was      # (12) another mark would open again what was refused and lift every brake


# ------------------------------------------------------------------ (1) to (5): the machine says no
def test_twelve_refused_scenes_and_all_behind_them_go_to_the_next_maker_in_the_same_visit(film):
    p, s, wd, desk = film(20, no=lambda n, go: True); known = go(p, s, wd, desk)
    assert [len(x) for x in desk.made] == [17, 12] and p["alive_brake"]["no"] == 12                  # one start, ended at the look; the twelve once more; the machine's own brake fell, as before
    assert BY(known) == [NEXT] * 20 and len(desk.sold) == 20 and desk.lowest >= 0 and p["alive_lots"] == {NEXT: LF.sign()} and not p.get("alive_brakes")
    assert PA.share(s["painted"]["plans"], known) == 1.0 and known["judged"] == 20
    assert p["beside_inr"] == pytest.approx(20 * PA.great_inr(NEXT)) and all(len(v) == 1 for v in p["great_sold"].values())


@pytest.mark.parametrize("answer", [{}, None])      # no credit, a refused key, a crash, no net: freemotion.takes answers all of them so
def test_a_machine_that_brings_nothing_does_not_end_the_film(film, answer):
    p, s, wd, desk = film(20); asked = []; known = PA.order(p, s, wd, lambda *a, **k: asked.append(1) or answer, desk.ask, room=9.0)
    assert len(asked) == 1 and BY(known) == [NEXT] * 20 and "lot" not in known and "alive_brake" not in p


def test_without_a_key_for_the_machine_it_is_never_asked(film, monkeypatch):
    monkeypatch.setattr(FM, "takes", lambda *a, **k: pytest.fail("it has no key")); monkeypatch.setattr(PA, "ready", lambda: False)
    p, s, wd, desk = film(8); assert BY(PA.order(p, s, wd, None, desk.ask, room=9.0)) == [NEXT] * 8 and PA._other_view(p, s, wd, None, desk.ask, {"views": {}}) == {}


def test_what_the_months_machine_has_no_room_for_reaches_the_next_maker(film):
    p, s, wd, desk = film(20); known = go(p, s, wd, desk, .9); made = [n for lot in desk.made for n in lot]
    assert len(desk.made) == 1 and 0 < len(made) < 12 and sorted(made + [n for n, _k, _t in desk.sold]) == list(range(1, 21)) and BY(known) == [NEXT] * (20 - len(made)) + ["modal"] * len(made)
    p, s, wd, desk = film(20); known = go(p, s, wd, desk, 0.0); assert not desk.made and BY(known) == [NEXT] * 20      # an empty month


def test_the_film_goes_on_in_that_same_visit_and_waits_for_nothing(film, monkeypatch):
    p, s, wd, desk = film(20, no=lambda n, go: True); assert visits(monkeypatch, p, s, wd, desk.take, desk.ask) == ([0], []) and not p.get("still") and "alive_held" not in p


# ------------------------------------------------------------------ the money, the words, the order of buying
def test_nothing_is_bought_over_the_films_own_stop(film):
    p, s, wd, desk = film(20, brings=lambda n, go: False, left=3.0); known = go(p, s, wd, desk); assert not desk.sold and not known["views"] and desk.left == 3.0      # (9) one scene costs 5.85
    p, s, wd, desk = film(20, brings=lambda n, go: False, left=money(5)); known = go(p, s, wd, desk); assert len(desk.sold) == 5 and desk.lowest >= money(0) - 1 and len(known["views"]) == len(desk.sold)      # the rest stays open


def test_what_a_viewer_would_miss_most_is_bought_first(film):
    p, s, wd, desk = film(30, brings=lambda n, go: False, left=money(12)); s["painted"]["shots"][19]["flow"]["power"] = "great"; scene = [r[3][0] + 1 for r in PA.wanted(s["painted"])]; go(p, s, wd, desk); got = [scene[n - 1] for n, _k, _t in desk.sold]
    assert len(got) == 12 and sorted(got[:11]) == list(range(1, 12)) and got[11] == 20, got      # the first minute, then the great deed


def test_the_next_maker_gets_the_very_words_and_no_scene_is_sold_twice_alike_or_a_third_time(film):
    p, s, wd, desk = film(20, brings=lambda n, go: False, bad=lambda n, kind: n in (3, 4)); asked = []; take = desk.take
    desk.take = lambda what, jobs, ep, film=None, watch=None: asked.extend(jobs) or take(what, jobs, ep, film=film, watch=watch); go(p, s, wd, desk)
    first = {}; [first.setdefault(n, t) for n, _k, t in desk.sold]; told = {desk.of[j["key"]]: j["words"] for j in asked}; assert told and all(first[n] == t for n, t in told.items())
    twice = {n: [t for m, _k, t in desk.sold if m == n] for n in first}; assert {n: len(t) for n, t in twice.items() if len(t) > 1} == {3: 2, 4: 2} and all(len(set(t)) == len(t) for t in twice.values())
    n = len(desk.sold); known = {"views": {}}; go(p, s, wd, desk, had=known); assert not {m for m, _k, _t in desk.sold[n:]} & {3, 4}


def test_a_maker_whose_own_first_twelve_fail_is_stopped_and_the_next_one_goes_on(film):
    p, s, wd, desk = film(20, f"modal,{NEXT},{THIRD}", no=lambda n, go: True, bad=lambda n, kind: kind == NEXT); known = go(p, s, wd, desk)
    assert [k for _n, k, _t in desk.sold[:12]] == [NEXT] * 12 and {k for _n, k, _t in desk.sold[12:]} == {THIRD} and BY(known) == [THIRD] * 20
    assert p["alive_brakes"][NEXT]["no"] == 12 and THIRD not in p["alive_brakes"] and PA._stopped(p) == ""
    p, s, wd, desk = film(20, no=lambda n, go: True, bad=lambda n, kind: True); known = go(p, s, wd, desk)
    assert len(desk.sold) == 24 and not known["views"] and PA._stopped(p).startswith("12 of its first 12")      # each of its twelve in two ways; nobody is left, so the film is held as before


def test_a_seller_that_takes_nothing_is_not_asked_on_and_a_lost_answer_is_not_paid_again(film):
    p, s, wd, desk = film(20, brings=lambda n, go: False, fail="refused (422)"); go(p, s, wd, desk); assert len(desk.sold) == 3 and not p["great_sold"] and "alive_lots" not in p
    p, s, wd, desk = film(20, brings=lambda n, go: False, fail="lost"); go(p, s, wd, desk); lost = set(p["great_lost"]); assert len(desk.sold) == 6 == len(lost); n = len(desk.sold); go(p, s, wd, desk); assert not {desk.sold[k][0] for k in range(n, len(desk.sold))} & {desk.of[k] for k in lost}


def test_a_maker_that_is_gone_is_passed_over(film, setting):
    setting("CLIP_GONE", json.dumps({NEXT: "2027-02-01"})); p, s, wd, desk = film(8, f"modal,{NEXT},{THIRD}", brings=lambda n, go: False); assert BY(go(p, s, wd, desk)) == [THIRD] * 8
    p, s, wd, desk = film(8, brings=lambda n, go: False); assert not go(p, s, wd, desk)["views"] and not desk.sold      # nobody else is named


def test_a_word_that_names_no_maker_is_passed_over_and_said_once(setting, capsys):
    from whatifs import movers as MV
    MV._said.clear(); setting("MOVERS", f"modal, runway_9, voice_google,{NEXT},modal"); assert MV.list_() == ["modal", NEXT] == MV.list_() and capsys.readouterr().out.count("runway_9") == 1
    setting("MOVERS", ""); assert MV.list_() == ["modal"]; setting("MOVERS", "nobody"); assert MV.list_() == ["modal"]


def test_a_film_whose_job_was_killed_while_the_next_maker_worked_pays_nothing_again(film, monkeypatch):
    p, s, wd, desk = film(20, brings=lambda n, go: False); kept = []; from whatifs import setfilm as SF
    monkeypatch.setattr(SF, "_store", lambda p_, what, wd_, names, note=None: kept.append(json.dumps(note))); buy = desk.buy
    def killed(*a, **k):
        if len(desk.sold) >= 15: raise KeyboardInterrupt
        return buy(*a, **k)
    monkeypatch.setattr(SL, "buy", killed); monkeypatch.setattr(PA, "GREAT_ATONCE", 1)
    with pytest.raises(KeyboardInterrupt): go(p, s, wd, desk)
    had = json.loads(kept[-1])["alive"]; assert len(had["views"]) == 12 and len(had["bought"]) == 3 and [c["by"] for c in had["views"].values()] == [NEXT] * 12
    monkeypatch.setattr(SL, "buy", buy); sent = []; n = len(desk.sold); known = PA.order(p, s, wd, lambda *a, **k: sent.append(1) or {}, desk.ask, room=9.0, had=had)      # (11)
    later = [m for m, _k, _t in desk.sold[n:]]; assert not set(later) & {m for m, _k, _t in desk.sold[:n]} and len(known["views"]) == 20 and sorted(map(len, p["great_sold"].values())) == [1] * 19 + [2]      # only the one that was on its way when the job died is asked for once more, in other words (K53)


# ------------------------------------------------------------------ (7), (8): our own movement
@pytest.fixture
def ours(monkeypatch):
    """whatifs/ownmove.py as it will stand: it can the scenes in `can`, and says what it was handed."""
    import whatifs
    m = types.ModuleType("whatifs.ownmove"); m.can_, m.got = set(), []; m.on = lambda: True
    m.can = lambda j: "sway" if m.of.get(j["key"]) in m.can_ else None
    def make(jobs, p, wd):
        out = {}
        for j in jobs: out[j["key"]] = [os.path.join(wd, "fields", f"own_{j['key']}.mp4")]; open(out[j["key"]][0], "wb").write(b"clip"); m.got.append(m.of[j["key"]])
        return out
    m.make = make; monkeypatch.setitem(sys.modules, "whatifs.ownmove", m); monkeypatch.setattr(whatifs, "ownmove", m, raising=False); return m


def test_our_own_movement_gets_only_what_it_can_and_a_film_short_of_acting_scenes_waits_unlocked(film, ours, monkeypatch):
    monkeypatch.setattr(CF, "_away", lambda *a, **k: None); monkeypatch.setattr(FM, "_rows", lambda: [{"ep": "LOOKT", "why": "credit", "used": 0}])
    p, s, wd, desk = film(20, "modal,own", brings=lambda n, go: False); ours.of, ours.desk, ours.can_ = desk.of, desk, set(range(1, 13))
    at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, 10, ends=False)
    assert sorted(ours.got) == list(range(1, 13)) and all("40% of its views do not move" in x for x in said)      # 60 of 100 move: asked once each, never a body scene
    assert len(at) == 10 and not p.get("still") and not p.get("alive_asks") and not desk.sold      # ten visits, the machine shut: no real ask, no lock, nothing bought


def test_our_own_movement_goes_first_then_the_machine_then_the_next_maker(film, ours):
    p, s, wd, desk = film(20, f"modal,own,{NEXT}", brings=lambda n, go: n < 15); ours.of, ours.desk, ours.can_ = desk.of, desk, {1, 2, 3}
    known = go(p, s, wd, desk); assert BY(known) == sorted(["own"] * 3 + ["modal"] * 11 + [NEXT] * 6) and [sorted(x) for x in desk.made] == [list(range(4, 21)), list(range(15, 21))] and not {1, 2, 3} & set(desk.made[0]) and sorted(n for n, _k, _t in desk.sold) == list(range(15, 21))      # what the machine did not bring it is asked for once more, as in every film; then it is the next maker's


def test_while_our_own_movement_is_switched_off_the_word_changes_nothing(film, setting):
    setting("OWN_MOVE_ON", "FALSE")
    p, s, wd, desk = film(20, "modal,own", no=lambda n, go: go == 1 and n == 2); known = go(p, s, wd, desk); assert BY(known) == ["modal"] * 20 and [len(x) for x in desk.made] == [20, 1]


def test_the_films_list_names_who_moved_each_scene_by_its_maker(film, ours):
    """K68 (1 Jan 2027): whomoved reads the maker where the film's papers keep it."""
    from whatifs import whomoved as WM
    p, s, wd, desk = film(20, f"modal,own,{NEXT}", brings=lambda n, go: n < 15); ours.of, ours.desk, ours.can_ = desk.of, desk, {1, 2, 3}
    s["painted"]["alive"] = go(p, s, wd, desk)
    for k, x in enumerate(s["painted"]["shots"]): x.update(t0=4.5 * k, t1=4.5 * (k + 1))      # a film without a gap, as a voice's clock gives it
    rows = WM.of_script(s, None, p)
    assert {r["scene"]: r["by"] for r in rows} == {n: "own" if n < 4 else "machine" if n < 15 else NEXT for n in range(1, 21)} and all(WM.called(r["by"]) for r in rows)


# ------------------------------------------------------------------ the doors, the watch
def test_a_new_film_begins_on_the_next_maker_only_where_its_scenes_fit_under_a_films_stop(film, monkeypatch):
    from whatifs import movers as MV
    film(3); need = MV.inr(NEXT) * MV.scenes_least(); monkeypatch.setattr(PA, "bare_film_inr", lambda *a, **k: 100.0); assert MV.scenes_least() >= 90      # what lets a film go public, not forty
    for stop, yes in ((100.0 + need, True), (99.0 + need, False)): monkeypatch.setattr(PA, "film_stop", lambda *a, **k: stop); assert MV.carries() is yes
    monkeypatch.setattr(PA, "film_stop", lambda *a, **k: 1e6); monkeypatch.setattr(PA, "ready", lambda: True); monkeypatch.setattr(PA, "_closed", lambda *a, **k: True)
    assert PA.affordable() is True; film(3, "modal"); assert PA.affordable() is False      # shut and named alone: no film begins, as before
    monkeypatch.setattr(SL, "door", lambda k: (False, "shut")); film(3); assert MV.carries() is False


def test_the_next_makers_are_looked_up_each_week_and_an_ended_one_gives_way(setting, monkeypatch):
    from whatifs import filmmodels as FMD, movers as MV, notify as NT, scout as SC
    setting("MOVERS", f"modal,{NEXT},{THIRD}"); cards = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: cards.append(text)); asked = []
    monkeypatch.setattr(SC, "fal_status", lambda ids: asked.extend(ids) or {i: "active" for i in ids}); SC.makers_week()
    assert {SK.KINDS[NEXT]["model"], SK.KINDS[THIRD]["model"]} <= set(asked) and not set(FMD._makers()) & {NEXT, THIRD}      # watched, and no story film orders from them
    assert FMD.mover_of("clip_longcat_tall_5s") == NEXT and FMD.mover_ended(NEXT) and MV.list_() == ["modal", THIRD] and "Mischief takes its place" in cards[-1] and not FMD.mover_ended(NEXT)


# ------------------------------------------------------------------ the plan's three prices, and a film with its Shorts as one sum
def test_what_a_film_and_a_short_are_planned_at_are_cells_that_may_only_lower(setting):
    from whatifs import core
    names = {"FILM_USD": ("PAINT_FILM_USD", 4.3, 1.5), "SHORT_USD": ("PAINT_SHORT_USD", 0.9, .5)}
    for n, (cell, now, less) in names.items():
        assert float(core.DEFAULTS[cell][0]) == now == getattr(PA, n)      # today's value
        for said, is_ in ((str(less), less), (str(now + 2), now), ("", now), ("0", now), ("-3", now), ("nan", now), ("inf", now), ("much", now)): setting(cell, said); assert getattr(PA, n) == is_, (cell, said)
    with pytest.raises(AttributeError): PA.NO_SUCH_USD


def test_a_lower_film_price_plans_more_films_and_gives_none_of_them_more_of_the_machine(setting, monkeypatch):
    monkeypatch.setattr(PA, "month_usd_left", lambda: (30.0, 30.0)); assert PA.share_usd(8) == 30.0 / 8 and PA.share_usd(2) == PA.film_usd()
    setting("PAINT_FILM_USD", "3.0"); assert PA.share_usd(8) == 30.0 / 8      # until this was held to the number in the code it would have been the film's whole 5.5


@pytest.fixture
def month(film, monkeypatch, setting):
    """A January with `films` to come, `usd` machine dollars and `inr` rupees left once every film has its price."""
    from whatifs import scenecut as SC
    def make(movers=f"modal,{NEXT}", films=10, usd=30.0, inr=5000.0, stop=1e6):
        film(3, movers)
        for m, k, v in ((PA, "by_machine", lambda: True), (G, "long_first", lambda: True), (G, "long_kept", lambda *a, **k: films), (PA, "month_usd_left", lambda: (0.0, usd)), (PA, "share_inr", lambda n: 0.0), (G, "_begun_comic_had", lambda: 0.0), (G, "long_price", lambda *a, **k: 700.0), (G, "film_short_inr", lambda: 40.0), (G, "unit_shorts", lambda n, now=None: 0), (G, "stories_off_inr", lambda n, now=None: 0.0),      # films and Shorts counted apart
                        (PA, "bare_film_inr", lambda: 600.0), (PA, "_stop_for_moving", lambda: stop), (SC, "limit", lambda: 2), (SC, "_month_made", lambda now: 0), (CF, "week_most", lambda now: 1)): monkeypatch.setattr(m, k, v)
        monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: films * 740.0 + PA.month_inr(films) + inr + G.reserve_left_inr(CF.now_utc())); return SC
    return make


def test_the_second_short_is_not_refused_where_the_next_maker_makes_the_films_scenes_in_its_place(month):
    now = __import__("whatifs.core", fromlist=["x"]).now_utc()
    SC = month("modal"); assert SC.room(now) == 1 and PA.short_usd() == PA.spare_usd() == 0.0      # today: ten films ask 43 dollars of 30, and no Short moves
    SC = month(); assert SC.room(now) == 2 and PA.short_usd() == PA.SHORT_USD and PA.spare_usd() == 0.0
    cost = PA.bought_inr(PA.SHORT_USD); assert 100 < cost < 160
    for inr, one, two in ((cost - 1, False, False), (cost + 1, True, False), (11 * cost + 1, True, True)): SC = month(inr=inr); assert SC._bought_back(1) is one and SC._bought_back(11) is two      # never out of rupees a film to come needs
    room = PA.bought_inr(PA.FILM_USD - 3.0); SC = month(stop=600.0 + room + 1); assert not SC._bought_back(1)      # nor over a film's own stop
    SC = month(usd=.5); assert not SC._bought_back(1)      # the machine itself has nothing left: a Short moves by it


# ------------------------------------------------------------------ beside the one start a film (update 92): the first twelve are looked at while the machine makes the next
def silent_for(desk, whom):
    """A judge who never answers for the clips of `whom` ("machine" or "next")."""
    real = desk.ask
    def ask(system, prompt, images, ep): return None if system != PA.DIRECT and Moved.table and all((k in desk.whose) is (whom == "next") for k in Moved.table) else real(system, prompt, images, ep)
    return ask


def test_a_good_film_is_one_start_and_the_refused_ones_alone_reach_the_next_maker(film):
    p, s, wd, desk = film(20, no=lambda n, go: n in (2, 5, 17)); known = go(p, s, wd, desk)
    assert desk.made == [list(range(1, 21)), [2, 5, 17]] and sorted(n for n, _k, _t in desk.sold) == [2, 5, 17] and BY(known) == [NEXT] * 3 + ["modal"] * 17 and "alive_brake" not in p      # twice at the machine, then the next maker; what came good is never bought


def test_a_scene_goes_to_the_first_named_maker_that_may_have_it_and_to_no_dearer_one(film, monkeypatch):
    from whatifs import movers as MV
    cheap, dear = "clip_longcat480_wide_5s", "clip_mischief2_wide_5s"; assert MV.inr(cheap) < MV.inr(dear); takes = MV.takes
    p, s, wd, desk = film(20, f"modal,{cheap},{dear}", no=lambda n, go: True); monkeypatch.setattr(MV, "takes", lambda name, j: takes(name, j) and not (name == cheap and desk.of.get(j["key"]) in (4, 9))); known = go(p, s, wd, desk)
    assert {n for n, k, _t in desk.sold if k == dear} == {4, 9} and len(desk.sold) == 20 and BY(known) == sorted([cheap] * 18 + [dear] * 2)


@pytest.mark.parametrize("kind", ["clip_longcat480_wide_5s", "clip_mischief2_wide_5s"])
def test_the_brake_counts_refusals_and_not_what_they_cost(film, kind):
    for bad, falls in ((4, False), (5, True)):      # of its first twelve, whether a scene costs three rupees or twelve
        p, s, wd, desk = film(20, f"modal,{kind}", brings=lambda n, go: False, bad=lambda n, k: n in list(dict.fromkeys(m for m, _k, _t in desk.sold))[:bad]); go(p, s, wd, desk)
        assert bool(p.get("alive_brakes")) is falls and (len({n for n, _k, _t in desk.sold}) == 12) is falls, bad


def test_a_bought_clip_nobody_judged_lies_ready_and_is_never_paid_twice(film):
    p, s, wd, desk = film(20, f"modal,{NEXT},{THIRD}", brings=lambda n, go: False); known = PA.order(p, s, wd, desk.take, silent_for(desk, "next"), room=9.0)
    n = len(desk.sold); assert n == 12 and {k for _n, k, _t in desk.sold} == {NEXT} and len(known["bought"]) == 12 and not known["views"] and "alive_lots" not in p and "alive_brakes" not in p      # the judge is away: no second lot, no second maker, no first lot that counts as passed
    known = go(p, s, wd, desk, had=json.loads(json.dumps(known))); later = [m for m, _k, _t in desk.sold[n:]]
    assert len(known["views"]) == 20 and "bought" not in known and len(later) == 8 and not set(later) & {m for m, _k, _t in desk.sold[:n]} and all(len(v) == 1 for v in p["great_sold"].values())


def test_code_alone_throws_no_bought_clip_away_whoever_made_it(film, monkeypatch):
    from whatifs import takepick as TP
    monkeypatch.setattr(TP, "code", lambda path, kind: {"ok": False, "why": ["letters"], "good_s": 0.0}); p, s, wd, desk = film(6, brings=lambda n, go: False); known = go(p, s, wd, desk)
    assert len(known["views"]) == 6      # each was shown to the judge in the end, and what he likes moves
    # "None is bought a second time" (455bec81) was given up where the lines met (92be4deb took ee36d43d's, see paintalive.sieve): code is right about a next maker's clip in 57 of 57, so the scene has its second way with him, told otherwise, never a third
    assert len(desk.sold) == 12 and all(len(set(v)) == len(v) == 2 for v in p["great_sold"].values()) and desk.sold[:6] != desk.sold[6:]


def test_where_nobody_answers_at_the_machine_nothing_is_bought_in_its_place(film, monkeypatch):
    monkeypatch.setattr(PA, "LOOK_MOST_S", .2); p, s, wd, desk = film(20); known = PA.order(p, s, wd, desk.take, silent_for(desk, "machine"), room=9.0)
    assert desk.made == [list(range(1, 18))] and known["why"] == "nobody answered in time for its first scenes" and not desk.sold


def test_another_makers_clips_never_lift_the_machines_brake(film, monkeypatch):
    from whatifs import setfilm as SF
    p, s, wd, desk = film(20, no=lambda n, go: True); known = go(p, s, wd, desk); assert p["alive_brake"] and BY(known) == [NEXT] * 20; p["alive_days"] = 1; starts = len(desk.made)
    monkeypatch.setattr(SF, "_rows", lambda *a, **k: {"alive": {"json": json.dumps({"alive": {k: v for k, v in known.items() if k != "lot"}})}}); monkeypatch.setattr(PA, "_bring", lambda *a: None); monkeypatch.setattr(PA, "_enough", lambda *a, **k: None); monkeypatch.setattr(PA, "_again_standing", lambda p, s, wd, take, ask, known: known)
    try: PA.step(p, s, {}, wd, take=desk.take, ask=desk.ask)
    except CF.Waits: pass
    assert p.get("alive_brake") and len(desk.made) == starts      # all of it moves, by the next maker: the machine, which was refused, is not started again


def test_a_film_whose_scenes_nobody_may_have_any_more_ends_as_one_without_money(film):
    p, s, wd, desk = film(20, bad=lambda n, kind: n > 12); known = go(p, s, wd, desk, 0.0); assert len(known["views"]) == 12 and sorted(len(v) for v in p["great_sold"].values()) == [1] * 12 + [2] * 8
    n = len(desk.sold); known = go(p, s, wd, desk, 0.0, had=known); assert len(desk.sold) == n and not desk.made and known["why"] == PA.NO_MONEY[0]


# ------------------------------------------------------------------ a door that is shut for an hour, and what the makers' prices decide (the second reading of update 2)
def shut(monkeypatch, but=()): monkeypatch.setattr(SL, "door", lambda k: (k in but, "shut"))


def test_a_machine_that_is_passed_over_buys_no_google_scene_in_its_place(film, monkeypatch, setting):
    setting("PAINT_GREAT_CLIPS", "0")
    for m, k, v in ((PA, "by_machine", lambda: True), (G, "long_first", lambda: True), (G, "long_kept", lambda *a, **k: 10), (PA, "month_usd_left", lambda: (0.0, 30.0)), (PA, "share_inr", lambda n: 0.0)): monkeypatch.setattr(m, k, v)      # the month's machine does not carry every film to come
    p, s, wd, desk = film(20); p["alive_brake"] = {"by": LF.sign(), "why": "most were refused"}; go(p, s, wd, desk); assert not desk.made and {k for _n, k, _t in desk.sold} == {NEXT} and len(desk.sold) == 20
    monkeypatch.setattr(SL, "door", lambda k: (k != NEXT, "shut")); p, s, wd, desk = film(20); p["alive_brake"] = {"by": LF.sign(), "why": "most were refused"}; go(p, s, wd, desk); assert not desk.made and not desk.sold      # the next maker's door is shut for an hour, Google's is open: the scenes wait


def test_the_films_machine_goes_to_their_shorts_only_while_the_maker_in_its_place_can_be_asked(month, monkeypatch):
    from whatifs import movers as MV
    SC = month(movers=f"modal,{NEXT},{THIRD}"); plan = PA.bought_inr(PA.FILM_USD); assert MV.stands_now() and SC._bought_back(1) and PA.short_usd() == PA.SHORT_USD
    for but in ((), (THIRD,)):      # shut, or only a maker of another price is open
        shut(monkeypatch, but); assert MV.able(None) == list(but) and not MV.stands_now() and not SC._bought_back(1) and PA.short_usd() == PA.spare_usd() == 0.0
        assert PA.bought_inr(PA.FILM_USD) == plan      # the month's plan bears an hour's shut door


def test_a_film_begins_at_the_price_of_the_maker_that_gets_its_scenes(film, monkeypatch):
    from whatifs import movers as MV
    dear = "clip_mischief2_wide_5s"; film(3, f"modal,{dear},{THIRD}"); need = MV.inr(dear) * MV.scenes_least(); assert MV.inr(dear) > MV.inr(THIRD); monkeypatch.setattr(PA, "bare_film_inr", lambda *a, **k: 100.0)
    for stop, yes in ((100.0 + need, True), (99.0 + need, False)): monkeypatch.setattr(PA, "film_stop", lambda *a, **k: stop); assert MV.carries() is yes


def test_whoever_is_told_to_stand_up_is_never_told_to_stay_seated(film, setting):
    seated = "Whoever sits stays seated to the last picture."; assert PA.seen_of(PA.sent_up("somebody stands up", "The king rises from his throne."), 1) == [] and PA.seen_of(PA.sent_up("somebody stands up", "The king lifts his hand."), 1) == [seated]
    assert PA.seen_of(PA.sent_up("somebody stood up and his hat is gone", "He stands up."), 1) == ["The hat stays on, closed, the same to the last picture."] and PA.sent_up("", "He stands up.") == ""
    setting("PAINT_GREAT_CLIPS", "0"); p, s, wd, desk = film(8, "modal", no=lambda n, go: go == 1 and n in (1, 2)); s["painted"]["shots"][1]["flow"]["goes"] = [{"at": 0.0, "does": "Nora rises from the throne and points at the gate."}]
    def ask(system, prompt, images, ep):
        said = desk.ask(system, prompt, images, ep)
        for r in said.get("rows") or () if isinstance(said, dict) else ():
            if r.get("why") == "somebody vanishes": r["why"] = "somebody stands up"
        return said
    PA.order(p, s, wd, desk.take, ask, room=9.0); last = {desk.of[j["key"]]: j["words"] for lot in desk.lots for j in lot}; assert desk.goes and seated in last[1] and seated not in last[2] and not any(seated in last[n] for n in range(3, 9))
# ------------------------------------------------------------------ what a maker billed is on the books, and what is paid is not thrown away
def test_what_a_maker_billed_and_never_brought_stands_beside_the_film(film):
    p, s, wd, desk = film(20, brings=lambda n, go: False, fail="lost"); go(p, s, wd, desk); assert len(p["great_lost"]) == 6 and p["beside_inr"] == pytest.approx(6 * PA.great_inr(NEXT))


def test_a_job_killed_in_the_middle_of_a_lot_has_counted_every_clip_that_was_home(film, monkeypatch):
    class Killed(BaseException): pass
    p, s, wd, desk = film(20, brings=lambda n, go: False); real, kept = PA.great, []
    def great(pay, jobs, wd_, fits=None, kept_=None, *a, **k):
        def once(got):
            kept_(got); kept.append(len(got))
            if len(got) == 4: raise Killed()
        return real(pay, jobs, wd_, fits, once, *a, **k)
    monkeypatch.setattr(PA, "great", great)
    with pytest.raises(Killed): go(p, s, wd, desk)
    assert kept[-1] == 4 and p["beside_inr"] == pytest.approx(4 * PA.great_inr(NEXT))


@pytest.mark.parametrize("judge, shown", [(True, 20), (False, 19)])
def test_a_paid_clip_that_code_refused_goes_before_the_judge_once_no_second_take_can_be_had(film, monkeypatch, judge, shown):
    from whatifs import takepick as TP
    p, s, wd, desk = film(20, brings=lambda n, go: False, bad=lambda n, kind: n == 3 and not judge)
    monkeypatch.setattr(TP, "code", lambda path, order: {"ok": False, "why": ["letters"], "good_s": 1.0} if os.path.basename(path).startswith("moved_") and desk.of["v" + os.path.basename(path).split("_v")[1].split("_")[0]] == 3 else {"ok": True, "why": [], "good_s": 5.0})
    known = go(p, s, wd, desk); sold = [n for n, _k, _t in desk.sold]
    assert sold.count(3) == 2 and len(known["views"]) == shown      # two ways at most, never a third sale; then the better of the two before the judge
