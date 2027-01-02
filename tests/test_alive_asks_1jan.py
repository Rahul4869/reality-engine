"""A PAINTED FILM DOES NOT STAND STILL BETWEEN ITS ASKS (paintalive._rest_h) AND THE BRAKE ON ITS FIRST LOT (paintalive._braked). No key, no network, no machine; everybody here is invented."""
import datetime as dt, json, os

import pytest

from tests.test_k30_still import _ten, quiet      # noqa: F401 - quiet is a fixture
from tests.test_lookfirst_31dec import Desk, flowing, row, shot      # noqa: F401 - flowing is a fixture
from tests.test_paintalive_30dec import _clip, _eye, _took
from whatifs import comicfilm as CF, core, freemotion as FM, paintalive as PA


@pytest.fixture(autouse=True)
def as_before(setting): setting("WAY_OUT_ON", "FALSE")      # 1 Jan 2027: these tests pin the end by a hold, a lock or a person; the way out of every wait has its own (tests/test_wayout_1jan.py, tests/test_stoprule_1jan.py)

T0 = dt.datetime(2027, 1, 1, 3, tzinfo=dt.timezone.utc)


def visits(monkeypatch, p, s, wd, take, ask, most=9, ends=True):
    """The film's visits by its own clock: each comes when its rest is over. (the hours of every visit, what each wait said)."""
    now, at, said = [T0], [], []; monkeypatch.setattr(core, "now_utc", lambda: now[0])
    for _n in range(most):
        at.append((now[0] - T0).total_seconds() / 3600)
        try: PA.step(p, s, {}, wd, take=take, ask=ask); return at, said
        except CF.Waits as x: said.append(str(x)); now[0] = core.parse_iso(p["after"])
    assert not ends, f"it never ended: {said}"; return at, said


def drive(monkeypatch):
    """The store of a film that visits it more than once: what one visit kept, the next one finds."""
    from whatifs import setfilm as SF
    kept = {}; monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.update({p["id"]: {what: {"json": json.dumps(note)}}})); monkeypatch.setattr(SF, "_rows", lambda p: kept.get(p["id"], {})); monkeypatch.setattr(SF, "_back", lambda *a: None)


# ------------------------------------------------------------------ the rest between the asks
def test_a_film_with_refused_clips_asks_again_at_the_next_visit_and_ends_the_same_day(tmp_path, quiet, monkeypatch):
    s, p = _ten(tmp_path), {"id": "F"}; eye = _eye(); lots = []
    def judge(system, prompt, images, ep):      # one picture's clip is refused each time it comes
        got = eye(system, prompt, images, ep); return got if system == PA.DIRECT else {"rows": [dict(r, ok=lots[-1][r["row"] - 1] != "q2.png") for r in got["rows"][:len(lots[-1])]]}
    def take(what, jobs, ep, film=None): lots.append([os.path.basename(j["first"]) for j in jobs]); return _took(tmp_path)(what, jobs, ep, film=film)
    at, said = visits(monkeypatch, p, s, str(tmp_path), take, judge)
    assert at == [0, 2, 4, 6] and p["alive_asks"] == 4 == PA.DAYS_MOST + 1 and p["other_asked"]      # until 31 Dec 2026: 0, 20, 40, 60
    assert [x.rsplit(", ", 1)[1] for x in said] == ["ask 1 of 3", "ask 2 of 3", "ask 3 of 3"] and all("at the next visit" in x and "tomorrow" not in x for x in said)
    assert not p.get("still") and [os.path.basename(v["still"])[:7] for v in s["painted"]["alive"]["views"].values()] == ["alive_o"] and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0      # at the last another view of the same deed, as before


def test_the_rest_stays_long_where_waiting_has_a_reason(tmp_path, quiet, monkeypatch, setting):
    monkeypatch.setattr(CF, "_away", lambda *a, **k: None)
    shut = [{"ep": "F", "why": "credit", "used": 0}]; monkeypatch.setattr(FM, "_rows", lambda: shut); s, p = _ten(tmp_path), {"id": "F"}
    at, said = visits(monkeypatch, p, s, str(tmp_path), lambda *a, **k: {}, _eye(), 5, ends=False); assert at == [0, 20, 40, 60, 80] and "in 20 hours, when the machine may be open again" in said[0] and not p.get("still")      # the month's credit is used up: it waits for the 1st, and is not locked for it
    for why, left, hours in (("no room in this month's machine money", 0.2, 20), ("no room in this month's machine money", 9.0, 2), ("it had to wait after it had asked", 9.0, 20), ("no room for the one look at them", 9.0, 2), ("too many clips were refused", 0.0, 2)):
        monkeypatch.setattr(FM, "credit_left", lambda: left); assert PA._rest_h({"why": why}, "") == hours, (why, left)      # an empty purse of the film's own is filled by no day
    monkeypatch.setattr(FM, "credit_left", lambda: 1 / 0); assert PA._rest_h({"why": "no room in this month's machine money"}, "") == 20 and PA._rest_h({}, "refused") == 20


# ------------------------------------------------------------------ the brake
# THE LAST REAL TRY (31 Dec 2026), by number only: 116 scenes went to the machine at once, 94 were refused, 94 went again, 91 were refused again; USD 4.58. Who passed, counted in the order they were asked:
PASSED = (14, 21, 23, 24, 28, 29, 30, 32, 41, 43, 46, 48, 56, 68, 69, 72, 73, 75, 77, 90, 91, 96); AGAIN_PASSED = (79, 85, 89)      # ... of the 94


class Moved(Desk):
    """The machine and its judge over a flowing film: no(n, go) = is the clip of the n-th scene (in the order of asking, from 1) refused the go-th time it is made?"""
    def __init__(self, wd, painted, no, brings=lambda n, go: True, see=None):
        super().__init__(wd, *([see] if see else [])); self.of = {"v" + __import__("hashlib").sha256(r[1].encode()).hexdigest()[:10]: k + 1 for k, r in enumerate(PA.wanted(painted))}; self.no, self.brings, self.goes, self.judged, self.made = no, brings, {}, 0, []
    table = ()      # what PA.look is looking at (moving)
    between = 5      # so many scenes the machine makes while the first ones are looked at
    def take(self, what, jobs, ep, film=None, watch=None):
        """The machine makes scene after scene; watch sees what is home and may end the order (freemotion.takes)."""
        files, got, seen, end = super().take(what, jobs, ep, film), {}, {}, None; self.made.append([])
        for n, j in enumerate(jobs):
            if end is not None and n >= end + self.between: break
            k = j["key"]; self.goes[k] = self.goes.get(k, 0) + 1; self.made[-1].append(self.of.get(k, 0)); seen[k] = []
            if self.brings(self.of.get(k, 0), self.goes[k]): got[k] = seen[k] = files[k]
            if watch and end is None and watch(dict(seen)): end = n + 1
        return got
    def ask(self, system, prompt, images, ep):
        if "\nSCENES\n" in prompt: return super().ask(system, prompt, images, ep)
        part = list(Moved.table); self.judged += 1      # the clips that lie on the table, whichever order they came in
        return {"rows": [{"row": k + 1, "ok": not self.no(self.of.get(key, 0), self.goes[key]), "good": 1, "why": "somebody vanishes"} for k, key in enumerate(part)]}
    numbers = property(lambda self: [[self.of.get(j["key"], 0) for j in lot] for lot in self.lots])


def on_table(monkeypatch):
    """The judge knows which clips lie before it (Moved.table), whichever order they came in."""
    real = PA.look
    def look(rows, *a, **k): Moved.table = [r[0][0] for r in rows]; return real(rows, *a, **k)
    monkeypatch.setattr(PA, "look", look)


@pytest.fixture
def moving(flowing, quiet, setting, monkeypatch):      # noqa: F811
    setting("LOOK_FIRST_ON", "FALSE"); from whatifs import paintfilm as PF
    monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); monkeypatch.setattr(PA, "_nearer", lambda *a: None); drive(monkeypatch); on_table(monkeypatch)
    return flowing


def test_the_last_real_try_would_have_stopped_after_its_first_twelve(moving, monkeypatch, capsys, quiet):      # noqa: F811
    p, s, wd = moving([shot(n) for n in range(1, 117)]); left = [n for n in range(1, 117) if n not in PASSED]; assert len(left) == 94
    desk = Moved(wd, s["painted"], lambda n, go: n not in PASSED if go == 1 else n not in [left[k - 1] for k in AGAIN_PASSED])
    at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, 6, ends=False); out = capsys.readouterr().out
    assert desk.made == [list(range(1, 18)), list(range(1, 13))] and desk.judged == 2      # one start, ended at the look: 29 clips instead of 210, and nothing more at any later visit
    assert set(said) == {"the brake: 12 of its first 12 moving scenes were refused, and no more are ordered; it waits for a mend of its orders"} and at == [0, 2, 4, 6, 8, 10]
    assert "THE BRAKE: comic film LOOKT" in out and out.count(" is not shown") >= 24 and "somebody vanishes" not in out      # why a painting was refused stands in the private log only (1 Jan 2027)
    assert not CF.stays_private(p) and not quiet and p["alive_asks"] == 1      # the brake locks nothing


def test_nothing_is_bought_before_the_first_lot_is_judged(moving, monkeypatch, setting):
    setting("PAINT_GREAT_CLIPS", "4"); calls = []
    for bad, bought in ((5, False), (4, True)):
        p, s, wd = moving([shot(n) for n in range(1, 31)]); desk = Moved(wd, s["painted"], lambda n, go: 0 < n <= 12 and desk.lots and desk.goes and n in first[:bad]); calls.clear(); first = []
        real = desk.take
        def take(what, jobs, ep, film=None, watch=None):
            if not first: first.extend(desk.of[j["key"]] for j in jobs)
            return real(what, jobs, ep, film=film, watch=watch)
        monkeypatch.setattr(PA, "great", lambda payer, jobs, *a, **k: calls.append((desk.judged, len(jobs))) or {})
        desk.no = lambda n, go: n in first[:bad]; known = PA.order(p, s, wd, take, desk.ask, room=9.0)
        assert bool(calls) is bought and all(n >= 1 for n, _jobs in calls) and bool(known.get("lot")) is bought and bool(p.get("alive_brake")) is not bought, bad
        assert [len(m) for m in desk.made] == [17, 5] if not bought else {n for m in desk.made[:2] for n in m} == set(range(1, 31)), bad


def test_a_good_first_lot_lets_the_rest_go_and_what_was_refused_is_told_another_way(moving):
    p, s, wd = moving([shot(n) for n in range(1, 31)]); desk = Moved(wd, s["painted"], lambda n, go: go == 1 and n in (2, 5, 20)); known = PA.order(p, s, wd, desk.take, desk.ask, room=9.0)
    assert desk.numbers == desk.made == [list(range(1, 31)), [2, 5, 20]] and len(known["views"]) == 30 and known["lot"] is True and "alive_brake" not in p and "ways" not in known
    assert desk.judged == 3 <= 2 * PA._questions(30, True)      # and what the looks may cost was held
    p, s, wd = moving([shot(n) for n in range(1, 31)]); desk = Moved(wd, s["painted"], lambda n, go: go == 1 and n < 8); known = PA.order(p, s, wd, desk.take, desk.ask, room=9.0)
    assert desk.made == [list(range(1, 18)), list(range(1, 8)), list(range(18, 31))] and len(known["views"]) == 30      # seven refused: only they go again, their other words were right, and what was made meanwhile is not made twice


def test_a_scene_never_goes_twice_with_the_same_words_and_the_same_picture(moving, monkeypatch, setting):
    from whatifs import lookfirst as LF
    for looked in ("FALSE", "TRUE"):
        setting("LOOK_FIRST_ON", looked); drive(monkeypatch); p, s, wd = moving([shot(n) for n in range(1, 21)]); desk = Moved(wd, s["painted"], lambda n, go: n in (3, 15)); at, _said = visits(monkeypatch, p, s, wd, desk.take, desk.ask)
        went = [(j["first"], j["words"]) for j in desk.jobs]; assert len(went) == len(set(went)) and at == [0, 2]      # two ways at the first visit, the third at the next; then its nearer picture
        assert sorted(sum(1 for j in desk.jobs if desk.of.get(j["key"]) == n) for n in (1, 3, 15)) == [1, 3, 3] and p["other_asked"] and s["painted"]["alive"]["cut"] and not p.get("still")
        third = [j["words"] for j in desk.jobs if desk.of.get(j["key"]) == 3][2]; assert LF.LEAST in third and "weight against the wheel" not in third


def test_silence_is_no_refusal(moving, monkeypatch):
    p, s, wd = moving([shot(n) for n in range(1, 31)]); desk = Moved(wd, s["painted"], lambda n, go: False, brings=lambda n, go: n < 4); known = PA.order(p, s, wd, desk.take, desk.ask, room=9.0)
    assert desk.made == [list(range(1, 18))] and known["why"] == "the machine brought 3 of its first 12 scenes home" and "lot" not in known and "alive_brake" not in p and len(known["views"]) == 3
    p, s, wd = moving([shot(n) for n in range(1, 31)]); desk = Moved(wd, s["painted"], None); desk.ask = lambda *a: None; known = PA.order(p, s, wd, desk.take, desk.ask, room=9.0)
    assert desk.made == [list(range(1, 18))] and not known["views"] and "ways" not in known and "alive_brake" not in p and PA._rest_h(known, "") == 2      # the judge said nothing: no way of telling is used up
    desk = Moved(wd, s["painted"], lambda n, go: False); known = PA.order(p, s, wd, desk.take, desk.ask, room=9.0, had=known); assert len(known["views"]) == 30 and known["lot"] is True


@pytest.mark.parametrize("how", ["hangs", "breaks", "hangs, then answers"])
def test_a_look_that_fails_or_hangs_never_loses_the_film_and_starts_no_second_machine(moving, monkeypatch, how):
    """1 Jan 2027 (the desk): the machine is not kept waiting at its price for a judge who does not come; the film waits as it did, with no way used up and no brake, and the next visit makes it whole."""
    import time
    p, s, wd = moving([shot(n) for n in range(1, 31)]); desk = Moved(wd, s["painted"], lambda n, go: False); monkeypatch.setattr(PA, "LOOK_MOST_S", 0.4); real, asks = desk.ask, []
    def ask(system, prompt, images, ep):
        if system == PA.DIRECT: return real(system, prompt, images, ep)
        asks.append(1)
        if how == "breaks": raise RuntimeError("503")
        if how == "hangs" or len(asks) == 1: time.sleep(1.5); return None
        return real(system, prompt, images, ep)
    known = PA.order(p, s, wd, desk.take, ask, room=9.0)
    assert desk.made == [list(range(1, 18))] and known["why"] == "nobody answered in time for its first scenes" and "ways" not in known and "alive_brake" not in p and PA._rest_h(known, "") == 2      # one machine, ended after the scene in hand
    assert (len(known["views"]), known.get("lot")) == ((17, True) if how == "hangs, then answers" else (0, None)) and len(asks) <= 3      # what was made is not thrown away where the judge answers after all
    desk = Moved(wd, s["painted"], lambda n, go: False); known = PA.order(p, s, wd, desk.take, desk.ask, room=9.0, had=known)
    assert len(known["views"]) == 30 and known["lot"] is True and len(desk.made) == 1 and len(desk.made[0]) == (13 if how == "hangs, then answers" else 30)


def test_a_mend_of_the_orders_lifts_the_brake(moving, monkeypatch):
    from whatifs import lookfirst as LF
    p, s, wd = moving([shot(n) for n in range(1, 31)]); desk = Moved(wd, s["painted"], lambda n, go: True); now = [T0]; monkeypatch.setattr(core, "now_utc", lambda: now[0])
    for _n in (1, 2):
        with pytest.raises(CF.Waits, match="the brake: 12 of its first 12"): PA.step(p, s, {}, wd, take=desk.take, ask=desk.ask)
    assert len(desk.lots) == 2 and PA._braked(p); monkeypatch.setattr(LF, "sign", lambda: "mended"); desk.no = lambda n, go: False
    assert PA.step(p, s, {}, wd, take=desk.take, ask=desk.ask) is True and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0 and "alive_brake" not in p and [len(x) for x in desk.made] == [17, 12, 30]


def test_the_looks_of_the_first_lot_are_held_before_anything_is_asked():
    assert [PA._questions(n, True) for n in (1, 12, 13, 60, 61, 119)] == [1, 1, 2, 2, 3, 4] and [PA._questions(n) for n in (0, 1, 48, 49, 119)] == [1, 1, 1, 2, 3]


# ------------------------------------------------------------------ the lock: a film that goes up private and stays so
def test_a_film_is_locked_only_after_three_real_asks(tmp_path, quiet, monkeypatch):
    s, p = _ten(tmp_path), {"id": "F", "alive_days": 3}      # begun with the days of before used up, its first weak visit locked it for good until 31 Dec 2026
    no = _eye(no=range(1, 41)); now = [T0]; monkeypatch.setattr(core, "now_utc", lambda: now[0]); went = []
    def visit(take, eye=no):
        try: PA.step(p, s, {}, str(tmp_path), take=take, ask=eye); return True
        except CF.Waits as x: went.append(str(x)); now[0] = core.parse_iso(p["after"]); assert not CF.stays_private(p); return False
    assert not visit(_took(tmp_path)) and "ask 1 of 3" in went[-1]
    for _k in range(6): assert not visit(lambda *a, **k: {}) and p["alive_asks"] == 1      # a silent machine is no ask, however often it is silent
    assert "no clip came to be judged, 1 asks were made" in went[-1] and (now[0] - T0).total_seconds() / 3600 == 2 + 3 * 2 + 3 * 20      # after three silent visits it is as good as shut
    assert not visit(_took(tmp_path), lambda *a: None) and p["alive_asks"] == 1      # clips nobody judged are none either
    assert not visit(_took(tmp_path)) and not visit(_took(tmp_path)) and "ask 3 of 3" in went[-1] and visit(_took(tmp_path)) and p["still"] is True and p["alive_asks"] == 4 and "private" in quiet[0][1]


def test_a_flowing_film_whose_every_telling_is_refused_gets_its_three_asks_before_it_is_locked(moving, monkeypatch, quiet):      # noqa: F811
    p, s, wd = moving([shot(n) for n in range(1, 25)]); p["alive_days"] = 3; desk = Moved(wd, s["painted"], lambda n, go: n == 0 or n > 12); at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask)      # 0 = its nearer pictures
    assert at == [0, 2, 4] and p["alive_asks"] == 3 and p["still"] is True and len(quiet) == 1; went = [(j["first"], j["words"]) for j in desk.jobs]; assert len(went) == len(set(went)) == 12 + 5 * 12      # every one of them another order: three of the painting, two of its nearer picture


def test_a_film_that_moves_enough_is_not_held_by_a_silent_machine(tmp_path, quiet, monkeypatch):
    drive(monkeypatch); s, p = _ten(tmp_path, dict.fromkeys(range(10), 1.0)), {"id": "F"}; real, no, went = _took(tmp_path), _eye(no=(10,)), []
    def take(*a, **k): went.append(1); return real(*a, **k) if len(went) == 1 else {}      # its first clips came home, one was refused; since then the machine brings nothing
    at, said = visits(monkeypatch, p, s, str(tmp_path), take, no); assert at == [0, 2, 4, 6] and not p.get("still") and p["alive_asks"] == 1 and not quiet and s["painted"]["alive"]["share"] == 0.9, said


def test_a_film_locked_for_its_clips_is_opened_when_enough_of_them_move(tmp_path, quiet, monkeypatch):
    kept = []; monkeypatch.setattr(CF, "_keep", lambda p, now=None: kept.append(dict(p)))
    clips = lambda n: {"pics": {f"fields/q{k}.png": {"pic": f"fields/c{k}.mp4", "secs": 2.0, "head": 0.2} for k in range(n)}, "views": {}, "cut": True, "said": 1, "share": n / 10}
    for lock, n, stays in (({"still_by": "clips"}, 9, False), ({"still_by": "clips"}, 8, True), ({"still_by": "grave"}, 10, True), ({"alive_days": 4}, 10, False), ({"alive_days": 4, "eye": {"grave_days": 2}}, 10, True), ({}, 10, True)):
        s = _ten(tmp_path); s["painted"]["alive"] = clips(n); p = {"id": "F", "still": True, **lock}; PA.step(p, s, {}, str(tmp_path), take=lambda *a, **k: {}, ask=_eye()); assert CF.stays_private(p) is stays, (lock, n)
    from whatifs import eyemend as EYE
    monkeypatch.setattr(EYE, "_tell", lambda *a, **k: None); p = {"id": "F", "still": True, "still_by": "clips"}; EYE._private(p, "a hand too many"); assert p["still"] is True and p["still_by"] == "grave"


def test_what_waits_for_a_mend_is_laid_aside_after_a_day_and_never_locked(monkeypatch):
    done = []; monkeypatch.setattr(CF, "_lay_aside", lambda p, why, now, unseen=False: done.append(why) or {"ok": False}); monkeypatch.setattr(CF, "_voice_paid", lambda p: True); monkeypatch.setattr(CF.SF, "_rows", lambda p: {}); H = dt.timedelta(hours=1)
    p = {"id": "F", "alive_held": {"why": "x", "since": core.iso(T0)}}; assert CF._waited_out(p, "the brake: x", T0 + 23 * H) is None and not done
    assert CF._waited_out(p, "the brake: x", T0 + 24 * H) == {"ok": False} and done == ["the brake: x"]      # what is paid stays, the next film begins
    assert CF._waited_out({"id": "F"}, "the brake: x", T0 + 24 * H) is None and CF._waited_out(p, "Drive 503", T0 + 24 * H) is None and len(done) == 1      # only for the reason it was held for


# ------------------------------------------------------------------ the pretend walk
def test_a_whole_painted_film_whose_first_clips_are_refused_is_a_finished_file_the_same_day(tmp_path, monkeypatch, setting):
    """From its voice to its joined file by the pipeline's own visits (comicfilm._film_due, _film): the director, the painter, the eyes and the machine are pretended, every painting, clip, plan and drawn second is real.
    At the first visit the machine leaves two scenes out and the look refuses three; at the second all but one come right."""
    import cv2
    from tests.test_flowplan_30dec import answer, film
    from whatifs import governor as G, notify as NT, paintfilm as PF, preflight as PRE, proof as PRF, release as REL, setfilm as SF, stagejob as SJ
    p, script, v, wd, _bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt)); setting("LOOK_FIRST_ON", "TRUE"); setting("PAINT_GREAT_CLIPS", "0")
    PF.prepare(p, script, v, wd); painted = script["painted"]; n = len(painted["shots"]); assert n >= 6
    def see(rows): return [row(r["n"], [{"who": x, "looks": "tall figure in a long red coat" if k == 0 else "small figure in a green jumper", "at": "in the middle", "near": True} for k, x in enumerate(r.get("who") or ["told"])][:2]) for r in rows]
    visit, first = [0], []; on_table(monkeypatch)
    desk = Moved(str(tmp_path), painted, lambda k, go: k == 3 or (visit[0] == 1 and k in (1, 2)), brings=lambda k, go: not (visit[0] == 1 and k in (4, 5)), see=see); plain = desk.take
    def take(what, jobs, ep, film=None): return {k: [_clip(tmp_path / f"home_{k}_{len(desk.lots)}.mp4", n=130, w=640, h=360)] for k in plain(what, jobs, ep, film)}
    step = PA.step; monkeypatch.setattr(PA, "step", lambda p, s, v, wd: step(p, s, v, wd, take=take, ask=desk.ask)); monkeypatch.setattr(PA, "again", lambda *a: None)
    now, made, ended = [T0], [], []; monkeypatch.setattr(core, "now_utc", lambda: now[0]); p["flags"] = {}
    for where, what, how in ((CF, "current", lambda: None if ended else p), (CF, "open_films", lambda: [] if ended else [p]), (CF, "room", lambda t: True), (CF, "_keep", lambda *a, **k: None), (CF, "_close", lambda q, why, t: ended.append(why)), (CF, "_fits", lambda *a: True), (CF, "_pays", lambda *a, **k: None), (CF, "rest_inr", lambda *a: 0.0), (CF, "stays_private", lambda q: False),
                             (CF, "send", lambda r, private, t: made.append((t, r["file"], private)) or {}), (PRE, "drive_room", lambda t: True), (G, "film_holds", lambda *a: True), (G, "film_over", lambda *a: None), (PRF, "make", lambda *a: None), (SF, "_clock", lambda m: None), (FM, "credit_left", lambda: 20.0),
                             (SJ, "_missing", lambda *a: []), (NT, "send", lambda *a, **k: None)): monkeypatch.setattr(where, what, how)
    def make(q, _wd, t):
        visit[0] += 1; first.append((t - T0).total_seconds() / 3600); return {"file": SJ.scenes(q, script, v, wd, t), "sec": v["seconds"]}
    monkeypatch.setattr(CF, "make", make)
    while not ended and now[0] < T0 + dt.timedelta(days=4):      # the clock of the pipeline ticks twice an hour
        if CF._film_due(now[0]) == "film": CF._film(now[0], False)
        now[0] += dt.timedelta(minutes=30)
    assert ended == ["made: FLOWFILM"] and first == [0, 2] and not made[0][2], (first, ended)      # until 31 Dec 2026 the second visit came 20 hours later
    cap = cv2.VideoCapture(made[0][1]); secs = cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS); cap.release(); assert abs(secs - v["seconds"]) < .5 and os.path.getsize(made[0][1]) > 10000
    went = [(j["key"], j["words"]) for j in desk.jobs]; assert PA.share(painted["plans"], painted["alive"]) == 1.0 and len(desk.asked) >= 1 and max(sum(1 for w in went if w == x) for x in went if desk.of.get(x[0]) in (1, 2, 3)) == 1      # what was refused went on in other words
