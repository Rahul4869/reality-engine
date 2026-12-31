"""A FILM IS NEVER LOST AFTER ITS MONEY IS SPENT (1 Jan 2027): every wait of a paid film has an end that somebody sees. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json

import pytest

from tests.test_alive_asks_1jan import T0, Moved, drive, moving, visits      # noqa: F401 - moving is a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import NORA, PEOPLE, Desk, flowing, row, shot      # noqa: F401 - flowing is a fixture
from whatifs import comicfilm as CF, core, freemotion as FM, lookfirst as LF, paintalive as PA


# ------------------------------------------------------------------ a painting that is not its scene's
@pytest.mark.parametrize("n, wrong", [(24, (9, 10)), (20, (4, 5, 11, 12)), (10, (3, 6, 9))])
def test_paintings_that_no_neighbour_can_tell_are_moved_by_what_is_seen_in_them(flowing, quiet, monkeypatch, n, wrong):      # noqa: F811
    from whatifs import paintfilm as PF
    monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); drive(monkeypatch); p, s, wd = flowing([shot(k) for k in range(1, n + 1)])
    desk = Desk(wd, lambda rows: [row(r["n"], (NORA,), missing=["Tim"]) if r["n"] in wrong else row(r["n"]) for r in rows])
    at, _said = visits(monkeypatch, p, s, wd, desk.take, desk.ask); assert at == [0, 2] and not p.get("still") and not quiet and "alive_held" not in p      # until 1 Jan 2027 it waited for a mend nobody makes
    assert len(desk.jobs) == n and all("small boy" not in j["words"] for j in desk.jobs[n - len(wrong):]) and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0


def test_the_note_of_a_nearer_ask_keeps_the_paintings_called_wrong(flowing, monkeypatch):      # noqa: F811
    monkeypatch.setattr(PA, "_nearer", lambda *a: None); p, s, wd = flowing(); names = [PA.name_of(x) for x in s["painted"]["plans"]]; had = {"pics": {}, "views": {}, "wrong": {names[0]: "somebody is missing"}}; desk = Desk(wd)
    assert PA.order(p, s, wd, desk.take, desk.ask, had=had, instead={names[1]}, room=9.0)["wrong"] == had["wrong"]
    assert "wrong" not in PA.order({**p, "wrong_moved": True}, s, wd, desk.take, desk.ask, had=had, instead={names[1]}, room=9.0)


def test_one_wrong_upright_painting_does_not_cost_a_short_its_movement(flowing):      # noqa: F811
    p, s, wd = flowing([shot(k) for k in range(1, 7)]); desk = Desk(wd, lambda rows: [row(r["n"], (NORA,), missing=["Tim"]) if r["n"] == 3 else row(r["n"]) for r in rows])
    known = PA.order(p, s, wd, desk.take, desk.ask, room=9.0, up=True, film=("LONGT", 0, lambda inr: True)); assert len(desk.jobs) == 6 == len(known["views"]) and "wrong" not in known


# ------------------------------------------------------------------ the film's own machine purse is empty
@pytest.mark.parametrize("refused, still", [((2, 4, 6, 8), True), ((5,), False)])
def test_a_film_whose_own_machine_purse_is_empty_ends_at_that_visit(moving, quiet, monkeypatch, refused, still):      # noqa: F811
    p, s, wd = moving([shot(k) for k in range(1, 11)]); desk = Moved(wd, s["painted"], lambda n, go: n in refused)
    monkeypatch.setattr(FM, "credit_left", lambda: 20.0); monkeypatch.setattr(FM, "spent_usd", lambda ep, rows=None: 5.45 if desk.lots else 0.0)      # its first go took all of PAINT_ALIVE_USD; the month has plenty left
    at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, 6); assert at == [0, 2] and len(said) == 1      # no day and no month fills it: until 1 Jan 2027 it asked for a week, was laid aside and came back to the same
    assert bool(p.get("still")) is still and p["alive_asks"] == 3 and len(quiet) == still and (not still or "its own machine money is used up" in quiet[0][1])


# ------------------------------------------------------------------ THE BRAKE lets a film that comes back go on, and holds the next films
def braked(): return {"by": LF.sign(), "of": 12, "no": 7, "why": "7 of its first 12 moving scenes were refused, and no more are ordered"}


@pytest.fixture
def books(monkeypatch):
    """The papers and the ideas of the comic films, as rows: papers([(short_id, json)]) and ideas([...]); cards = what the owner is told."""
    P, I, cards = [], [], []
    monkeypatch.setattr(CF.ST, "rows", lambda tab: P if tab == CF.PAPER else I)
    def put(tab, id_, now=None, **k):
        rows = P if tab == CF.PAPER else I; r = next((r for r in rows if r["id"] == id_), None)
        if r is None: r = {"id": id_, "short_id": ""}; rows.append(r)
        r.update(k)
    monkeypatch.setattr(CF.SPL, "_row", put); monkeypatch.setattr(CF, "_book_orders", lambda fid: None)
    from whatifs import notify as NT
    monkeypatch.setattr(NT, "send", lambda kind, text, episode=None, dedupe_key=None, **k: cards.append((dedupe_key, text)))
    return P, I, cards


def test_a_braked_film_that_comes_back_is_asked_again_and_keeps_its_clips(books):
    P, I, _cards = books; old = {"id": "SC1", "idea": "", "step": "alive", "alive_brake": braked(), "alive_silent": 3, "alive_days": 4, "alive_asks": 1, "alive_held": {"why": "x", "since": core.iso(T0)}}
    P.append({"id": "SC1", "short_id": "none: laid aside: x", "json": json.dumps(old)}); p = CF._revive(({"id": "I1"}, {"kept": "SC1", "laid": core.iso(T0)}), T0)
    assert PA._braked(p) == "" and "alive_held" not in p and "alive_silent" not in p and p["alive_days"] == 4 and p["brake_again"] == 1      # alive_days: without it the paid clips are asked for anew


def test_a_film_braked_again_and_again_gives_its_turn_to_others(books):
    P, I, cards = books; idea = {"id": "I1", "short_id": "", "json": json.dumps({"title": "A", "state": "waiting", "kept": "SC1", "laid": core.iso(T0)})}; I.append(idea)
    paper = lambda again, by=None: P.__setitem__(slice(None), [{"id": "SC1", "short_id": "none: laid aside: x", "json": json.dumps({"id": "SC1", "brake_again": again, "alive_brake": {**braked(), **({"by": by} if by else {})}, "closed": core.iso(T0)})}])
    month = T0 + dt.timedelta(days=40)
    for again, by, comes in ((0, None, True), (1, None, True), (2, None, False), (2, "written otherwise", True)): paper(again, by); assert bool(CF._again_due(month)) is comes, (again, by)


def test_the_card_of_a_braked_film_says_what_stopped_it(books, monkeypatch):
    P, I, cards = books; monkeypatch.setattr(CF, "store", lambda: type("S", (), {"rows": lambda self, tab: []})()); monkeypatch.setattr(CF, "_close", lambda p, why, now: P.append({"id": p["id"], "short_id": why, "json": json.dumps(dict(p, closed=core.iso(now)))}))
    CF._lay_aside({"id": "SC1", "idea": "", "title": "A", "alive_brake": braked()}, "the brake", T0); assert "the machine that moves its pictures" in cards[-1][1] and "7 of its first 12" in cards[-1][1] and "tried again" in cards[-1][1]; P.clear()
    CF._lay_aside({"id": "SC1", "idea": "", "title": "A", "alive_brake": braked(), "brake_again": 2}, "the brake", T0); assert "tried again" not in cards[-1][1] and "in another way" in cards[-1][1] and cards[-1][0] != cards[-2][0]      # nothing is promised that does not come


def test_two_braked_films_in_a_row_let_only_one_film_a_week_begin(books, monkeypatch, setting):
    from whatifs import facts as FCT, governor as G
    P, I, cards = books; setting("PAINTED_ON", "FALSE"); setting("COMIC_WEEK_FIRST", "3")
    monkeypatch.setattr(G, "comic_month", lambda *a: 15); monkeypatch.setattr(G, "long_first", lambda *a: False); monkeypatch.setattr(FCT, "held", lambda now: False); monkeypatch.setattr(CF, "_full_by_hand", lambda: False); monkeypatch.setattr(CF, "_voice_rest", lambda now: False)
    monkeypatch.setattr(CF, "store", lambda: type("S", (), {"rows": lambda self, tab: [{"dedupe_key": k} for k, _t in cards]})())
    def january(brake, made=()):
        P.clear(); cards.clear(); now = T0; begins = []
        for n in range(30):
            for h in (0, 12):
                now = T0 + dt.timedelta(days=n, hours=h)
                if not CF.room(now): continue
                p = {"id": f"SC{len(begins)}", "idea": "", "title": "A", "begun": core.iso(now), **({"alive_brake": brake} if brake else {})}; begins.append(n)
                if len(begins) in made: P.append({"id": p["id"], "short_id": "made: x", "json": json.dumps(dict(p, alive_brake=None, closed=core.iso(now + dt.timedelta(hours=1))))})
                else: monkeypatch.setattr(CF, "_close", lambda q, why, t: P.append({"id": q["id"], "short_id": why, "json": json.dumps(dict(q, closed=core.iso(t)))})); CF._lay_aside(p, "the brake", now + dt.timedelta(hours=1))
        return begins
    got = january(braked()); assert 5 <= len(got) <= 6 and all(b - a >= 7 for a, b in zip(got[2:], got[3:])), got      # the pipeline never stops for good: one film a week tries whether it goes again
    assert len([k for k, _t in cards if k.startswith("comic_brake_row")]) == 1 and "one new film a week" in next(t for k, t in cards if k.startswith("comic_brake_row"))
    assert len(january({**braked(), "by": "written otherwise"})) >= 12 and len(january(braked(), made=(3, 4, 5, 6, 7, 8, 9, 10, 11, 12))) > 8      # written otherwise since, or a film made since: as before


# ------------------------------------------------------------------ small ends
def test_a_scene_without_people_and_without_a_deed_keeps_its_order_of_before():
    seen = lambda **more: LF.parse({"rows": [row(1, (), **more)]}, [{"key": "a"}], PEOPLE)
    assert seen(deed="") == {} == seen(deed="It moves") and seen(acts=0, deed="The wave climbs over the wall of the harbour")["a"]["people"] == []      # an order without any event cost a clip


def test_the_public_log_says_nothing_of_what_stands_in_a_painting(capsys, monkeypatch):
    kept = []; monkeypatch.setattr(core, "_logbuf", kept); looks = "tall woman with long black hair"
    seen = LF.parse({"rows": [row(1, (NORA, dict(NORA, who="stranger")))]}, [{"key": "a"}], PEOPLE); assert LF.judged({"id": "SC1"}, [{"key": "a", "shot": shot(1)}], seen)
    PA._brake({"id": "SC1"}, [{"key": f"k{n}"} for n in range(12)], [{"key": f"k{n}"} for n in range(5)], {f"k{n}": f"the {looks} is bald" for n in range(5)})
    import numpy as np
    PA.look([("k", [np.zeros((144, 256, 3), np.uint8)] * 6)], "SC1", ask=lambda *a: {"rows": [{"row": 1, "ok": False, "why": f"the {looks} is bald"}]}, good={})
    said = capsys.readouterr().out; assert "black hair" not in said and "bald" not in said and said.count("[WARN]") + said.count("[INFO]") >= 3
    assert sum("black hair" in r["message"] for r in kept) == 3      # the private log keeps the whole reason


def test_a_desk_films_extra_voices_do_not_hold_it_when_their_model_has_ended(monkeypatch, tmp_path):
    from whatifs import filmmodels as FMD, governor as G, setfilm as SF, storyvoice as SV
    monkeypatch.setattr(CF, "WORK", str(tmp_path)); monkeypatch.setattr(CF, "asked", lambda: ("desk", 100.0)); monkeypatch.setattr(CF, "speak", lambda *a, **k: {"seconds": 0.5}); monkeypatch.setattr(CF, "_cast", lambda *a, **k: {})
    for n in ("_keep", "_sent", "_spent", "_had", "_voices_hold", "_back_in"): monkeypatch.setattr(CF, n, lambda *a, **k: 0.0)
    monkeypatch.setattr(SF, "_back", lambda *a, **k: {}); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(G, "film_holds", lambda *a, **k: True); monkeypatch.setattr(G, "film_over", lambda *a, **k: None)
    monkeypatch.setattr(SV, "speak", lambda *a, **k: (_ for _ in ()).throw(CF.Waits("submit 404: not found"))); q = {"title": "t", "lines": [{"who": "hero", "say": "One.", "takes": 2}], "paper": {"people": [{"name": "hero"}]}}
    for gone in (False, True):
        monkeypatch.setattr(FMD, "voice_gone", lambda kind: gone); p = {"id": "SCOWN", "step": "speaking", "jobs": 0, "rounds": 0, "voice_model": "v4"}; got = CF._own_voices(q, p, T0); assert bool(got.get("ok")) is gone and (p["step"] == "spoken") is gone
