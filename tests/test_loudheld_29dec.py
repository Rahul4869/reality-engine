"""Two loud thumbnails are never optional (29 Dec 2026): their usual price is held in every sum until both are ordered,
the third, a second mend round, the masters and the cause law's extra sheet yield first, the retell is asked only where
there is room, and a job killed after a paid order pays nothing twice and forgets no held money. Offline."""
import copy, json, os
import pytest
from whatifs import core, comicfilm as CF, comicwrite as CW, loudcover as LC, paintfilm as PF, paintplan as PP, retell as RT, storyrun as STR
from tests import test_loudcover_27dec as LT
from tests import test_paintfilm_28dec as PT
from tests import test_retell_29dec as RR
from tests.test_paintfilm_28dec import road, clean_paint      # noqa: F401 (fixtures)
from tests.test_loudcover_27dec import rig      # noqa: F401 (fixture)


REAL_PAYS, REAL_KEEP = CF._pays, CF._keep      # the loud covers' rig fakes both: the money tests put the real ones back


class Killed(BaseException):
    pass


@pytest.fixture(autouse=True)
def _cells(setting):
    setting("LOUD_COVER_ON", "TRUE"); setting("COMIC_DRAWER", "stage"); setting("PICTURE_HALF_PRICE_ON", "FALSE")
    setting("COMIC_FILM_MAX_INR", "450"); setting("USD_INR", core.DEFAULTS["USD_INR"][0])


def _p(**more): return dict({"id": "SCHELD1", "flags": {}, "seconds": 500.0}, **more)


def _two(half=1.0): return LC.IDEAS_INR + 2 * CF.picture_inr() * half + STR.look_inr()


def _held(p, after, setting):
    on = CF.rest_inr(p, after)
    setting("LOUD_COVER_ON", "FALSE"); off = CF.rest_inr(p, after); setting("LOUD_COVER_ON", "TRUE")
    return on - off


# ------------------------------------------------------------------ 1. held in every sum
@pytest.mark.parametrize("after", ["script", "voice", "pictures", "check", "door"])
def test_both_are_held_after_every_step(setting, after):
    assert _held(_p(), after, setting) == pytest.approx(_two())


def test_after_the_covers_step_nothing_is_held_for_them(setting):
    assert _held(_p(covers_done=True), "door", setting) == pytest.approx(0.0)


def test_half_price_halves_the_pictures_only(setting, monkeypatch):
    monkeypatch.setattr(CF, "half_picture_on", lambda p=None: True)
    assert _held(_p(), "check", setting) == pytest.approx(_two(0.5))


def test_what_is_ordered_is_no_longer_held_and_what_is_not_stays(setting):
    look, pic = STR.look_inr(), CF.picture_inr()
    ideas = [{"n": 1}, {"n": 2}, {"n": 3}]
    assert _held(_p(loud_ideas=ideas), "check", setting) == pytest.approx(2 * pic + look)
    assert _held(_p(loud_ideas=ideas, loud_paid=["loudcover1"]), "check", setting) == pytest.approx(pic + look)
    assert _held(_p(loud_ideas=ideas, loud_paid=["loudcover1", "loudcover1b"]), "check", setting) == pytest.approx(pic + look)      # a second try is not the second picture
    assert _held(_p(loud_ideas=ideas, loud_lost=["loudcover1"]), "check", setting) == pytest.approx(pic + look)      # paid by a killed job: spent, not held again
    assert _held(_p(loud_ideas=ideas, loud_paid=["loudcover1", "loudcover2"], loud_looked=True), "check", setting) == pytest.approx(0.0)
    assert _held(_p(loud_ideas_lost=True), "check", setting) == pytest.approx(0.0)      # no ideas: no picture can be ordered


def test_a_half_price_order_that_is_out_counts_as_ordered(setting, monkeypatch):
    from whatifs import sellers as SL
    setting("PICTURE_HALF_PRICE_ON", "TRUE")
    monkeypatch.setattr(CF, "half_picture_on", lambda p=None: True)
    monkeypatch.setattr(SL, "pic_known", lambda slot: slot == "SCHELD1|loud|loudcover1")
    p = _p(loud_ideas=[{"n": 1}, {"n": 2}, {"n": 3}])
    assert _held(p, "check", setting) == pytest.approx(CF.picture_inr() * 0.5 + STR.look_inr())


def test_the_painters_purses_hold_both(setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    p = _p()
    def sums():
        sheet, shots = PF._sheet_purse(p), PF._ask_purse(p)
        return PF._never_falls(p, 500.0), sheet.keep, sheet.all_usual, shots.keep, shots.all_usual
    on = sums()
    setting("LOUD_COVER_ON", "FALSE"); off = sums()
    never, sheet_keep, sheet_usual, shots_keep, shots_usual = (x - y for x, y in zip(on, off))
    assert never == pytest.approx(_two()) and sheet_keep == pytest.approx(_two()) and shots_keep == pytest.approx(_two())
    assert sheet_usual == pytest.approx(_two()) and shots_usual == pytest.approx(_two())      # once, not twice


def test_a_second_plot_is_weighed_with_the_two_at_their_usual_price(setting, monkeypatch):
    monkeypatch.setattr(CF, "half_picture_on", lambda p=None: True)
    on = CF._two_rest(_p())
    setting("LOUD_COVER_ON", "FALSE")
    assert on - CF._two_rest(_p()) == pytest.approx(_two(0.5))


# ------------------------------------------------------------------ the order of what yields
def _money(monkeypatch, had):
    from whatifs import governor as G
    box = [had]
    monkeypatch.setattr(CF, "_had", lambda fid: box[0])
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    return box


def _cover_road(monkeypatch, setting, rig, had_left, half=False):
    """LC.make with room for exactly `had_left` rupees beside the door's look; every buy is booked."""
    import types
    from whatifs import sellers as SL
    p = dict(LT.paper(), verdict=["pass", {}], seconds=500.0)
    LT.rig_models(monkeypatch, rig)
    monkeypatch.setattr(CF, "_pays", REAL_PAYS)
    box = _money(monkeypatch, 450.0 - CF.door_inr(500.0) - had_left)
    bought, orders = [], []
    real_buy = SL.buy
    def buy(kind, text, ep, path, **k):
        bought.append(os.path.basename(path)); box[0] += CF.picture_inr(); return real_buy(kind, text, ep, path, **k)
    monkeypatch.setattr(SL, "buy", buy)
    if half:
        setting("PICTURE_HALF_PRICE_ON", "TRUE")
        out = set()
        def later(kind, text, ep, path, name="", slot="", **k):
            if slot in out: bought.append(os.path.basename(path)); LT.loud_image(path); return path
            out.add(slot); orders.append(name); box[0] += CF.picture_inr() * 0.5
            raise SL.PictureLater("out")
        monkeypatch.setattr(SL, "picture_later", later)
        monkeypatch.setattr(SL, "pic_known", lambda slot: slot in out)
        monkeypatch.setattr(SL, "picture_later_on", lambda *a, **k: True)
        monkeypatch.setattr(SL, "pic_later_active", lambda *a, **k: True)
    return p, box, bought, orders


@pytest.mark.parametrize("half", [False, True])
def test_the_third_yields_and_the_two_are_ordered(tmp_path, monkeypatch, setting, rig, half):
    from whatifs import sellers as SL
    g = 0.5 if half else 1.0
    p, box, bought, orders = _cover_road(monkeypatch, setting, rig, LC.IDEAS_INR + 2 * CF.picture_inr() * g + STR.look_inr() + 0.5, half)
    if half:
        with pytest.raises(SL.PictureLater): LC.make(p, LT.script(), str(tmp_path), None)
        assert orders == ["loudcover1", "loudcover2"], orders
    else:
        LC.make(p, LT.script(), str(tmp_path), None)
        assert bought == ["loud1.jpg", "loud2.jpg"], bought
    assert "third loud cover" in p.get("left_out", [])


def test_money_never_cuts_the_two_to_one(tmp_path, monkeypatch, setting, rig):
    p, box, bought, _o = _cover_road(monkeypatch, setting, rig, LC.IDEAS_INR + CF.picture_inr() + STR.look_inr() + 0.5)
    LC.make(p, LT.script(), str(tmp_path), None)
    assert not (p.get("flags") or {}).get("oneloud") and CF._loud_n(dict(p, flags={"oneloud": True})) >= 2


def test_a_second_mend_round_yields_before_the_two(setting, monkeypatch):
    from whatifs import comiccheck as CC
    monkeypatch.setattr(CF, "half_picture_on", lambda p=None: True)
    p = _p(rounds=1)
    _money(monkeypatch, 450.0 - CF.door_inr(500.0) - CC.stills_inr(first=True) - _two(0.5) + 1.0)
    assert CF.mend_rounds(p, 500.0) == 1 and p["flags"]["onemend"]


def test_a_master_yields_before_the_two(setting, monkeypatch):
    setting("PAINTED_ON", "TRUE"); setting("MASTERS_ON", "TRUE")
    monkeypatch.setattr(CF, "half_picture_on", lambda p=None: True)
    monkeypatch.setattr(CF, "drawn_later_inr", lambda p, sec: CF.rest_inr(p, "check"))
    from whatifs import costguard as CG
    sheets = next(x["inr"] for x in CG.paid_steps("long", seconds=500.0, pictures=0, half=True) if x["key"] == "painted_sheets")
    rest = PF.ask_usual(PP.SHEETS_STEP) + sheets + PF.shot_parts() * PF.ask_usual(PP.SHOTS_STEP) + CF.door_inr(500.0) + CW.inr(CW.usual("master_acting"))
    _money(monkeypatch, 450.0 - rest - _two(0.5) + 1.0)
    p = _p()
    assert not CF._master_room(p, "master_acting", 500.0) and "acting master" in p["left_out"]


@pytest.mark.parametrize("law, half", [(True, False), (False, False), (True, True)])
def test_the_cause_laws_extra_sheet_yields_last_for_this_film(road, setting, monkeypatch, law, half):
    from whatifs import sellers as SL
    later_orders = []
    if half:
        setting("PICTURE_HALF_PRICE_ON", "TRUE")
        def later(kind, text, ep, path, **k):
            later_orders.append(text); raise SL.PictureLater("out")
        monkeypatch.setattr(SL, "picture_later", later)
        monkeypatch.setattr(SL, "picture_later_on", lambda *a, **k: True)
        monkeypatch.setattr(SL, "pic_later_active", lambda *a, **k: True)
    from whatifs import paintbuy as PB, governor as G
    setting("PAINTED_ON", "TRUE"); setting("CAUSE_SEEN_ON", "TRUE" if law else "FALSE"); setting("LOUD_COVER_ON", "FALSE")
    things = PT._sheet("things_yard", "things", "stone", "A round grey stone and its pieces", ["gate_stone", "gate_chip", "gate_dust", "gate_key"])
    paint = road.ask
    def ask(role, prompt, system="", max_tokens=0, episode=None, step=""):
        got = paint(role, prompt, system=system, max_tokens=max_tokens, episode=episode, step=step)
        if step == "paint_sheets": got["sheets"].insert(0, copy.deepcopy(things))      # first in the list, still the last to be bought
        return got
    monkeypatch.setattr(CW, "_door", ask)
    pays = []
    def room(p, what, need, after):      # room for every sheet but one: the whole order (or the last sheet) does not fit
        if "sheet" in what:
            pays.append((what, need))
            if (what[0].isdigit() and len(pays) == 1) or what.endswith("things_yard"): raise CF.Held("money: no room")
    monkeypatch.setattr(CF, "_pays", room)
    script = PT.script_of(PT.lines9())
    p = PT.seed("SCEXTRA1", road.wd, script); p["seconds"] = 27.0
    v = PT.fake_speak({"beats": [{"lines": [{"say": l["say"]}]} for l in script["lines"]]}, None, road.wd)
    try: PF.prepare(p, script, v, road.wd)
    except (CF.Waits, SL.PictureLater): pass
    orders = later_orders if half else list(road.seller.calls)
    if half:      # the first sheet of each being goes in the first order; the sheets that copy it follow it
        assert p.get("cause_sheet_left") == "things_yard" and orders and not any("grey stone" in t for t in orders), (p.get("cause_sheet_left"), len(orders))
    elif law:
        assert p.get("cause_sheet_left") == "things_yard" and len(orders) == 4 and not any("grey stone" in t for t in orders), (p.get("cause_sheet_left"), len(orders))
    else:
        assert not p.get("cause_sheet_left")


@pytest.mark.parametrize("law", [True, False])
def test_the_sheet_ask_keeps_one_sheet_less_only_when_there_is_no_room(setting, monkeypatch, law):
    setting("PAINTED_ON", "TRUE"); setting("CAUSE_SEEN_ON", "TRUE" if law else "FALSE")
    from whatifs import paintbuy as PB
    _money(monkeypatch, 0.0); roomy = PF._sheet_purse(_p()).keep
    _money(monkeypatch, 450.0 - roomy)
    assert roomy - PF._sheet_purse(_p()).keep == pytest.approx(PB.sheet_inr() + STR.look_inr() if law else 0.0)


# ------------------------------------------------------------------ 3. the retell only where there is room
def _retell(tmp_path, monkeypatch, room, lost, name):
    core.set_setting("COMIC_DRAWER", "cutout")      # the retell tests' spine has its own people
    sp = RR.base_spine(); asked = RT.asked_of(RR.truth(sp)); base = [CW.read_line(dict(l)) for l in RR.good()]
    say = {"retell_a": RR.riddle(sp) if lost else RR.answer(sp), "retell_b": RR.riddle(sp) if lost else RR.answer(sp),
           "retell_judge": lambda: RR.marks(set(asked) - ({"rule", "wait"} if lost else set()), 2, asked),
           "retell_mend": lambda: {"lines": [{"i": 0, "to": [dict(base[0])]}]}, "retell_c": RR.answer(sp),
           "retell_judge2": lambda: RR.marks2(asked, asked)}
    a = RR.ask(say)
    monkeypatch.setattr(RT, "ROOM", lambda inr: inr <= room, raising=False)
    got = RT.make(RR.good(), sp, RR.purse(), a, CW.Book(name, str(tmp_path)), title="The singing kettle")
    return got, [s for s, _p, _r in a.log]


def test_a_film_with_no_room_is_not_retold(tmp_path, monkeypatch):
    got, steps = _retell(tmp_path, monkeypatch, 1.0, False, "R0")
    assert steps == [] and "room" in got["retell"]["note"]


def test_a_clear_retell_needs_only_its_own_room(tmp_path, monkeypatch):
    got, steps = _retell(tmp_path, monkeypatch, 4.0, False, "R1")
    assert steps == ["retell_a", "retell_b", "retell_judge"] and got["retell"] == {}


def test_a_lost_retell_in_a_tight_film_is_a_note_not_a_second_ask(tmp_path, monkeypatch):
    got, steps = _retell(tmp_path, monkeypatch, 4.0, True, "R2")
    assert steps == ["retell_a", "retell_b", "retell_judge"], steps
    assert got["retell"]["lost"] == ["rule", "wait"] and "room" in got["retell"]["note"] and got["retell"]["lesson"]


def test_a_retell_already_paid_is_read_though_the_room_is_gone(tmp_path, monkeypatch):
    _retell(tmp_path, monkeypatch, 100.0, True, "R3")
    got, steps = _retell(tmp_path, monkeypatch, 0.0, True, "R3")
    assert steps == [] and got["retell"]["lost"] == []


def test_the_writing_tells_the_retell_the_films_own_room(tmp_path, monkeypatch, setting):
    setting("RETELL_ON", "TRUE")
    seen = {}
    def run(*a, **k):
        seen["fits"] = (RT.ROOM(1.0), RT.ROOM(10000.0))
        raise CW.Held("stop here")
    monkeypatch.setattr(CW, "run", run)
    _money(monkeypatch, 50.0)
    p = {"id": "SCWRITE1", "title": "The Kettle", "plan": {"title": "The Kettle"}, "flags": {}, "two": False}
    CF._keep(p)
    with pytest.raises(CF.Held): CF._write(p, str(tmp_path), {})
    assert seen["fits"] == (True, False) and RT.ROOM is None
    assert CF.after_writing_inr(p) > _two()


# ------------------------------------------------------------------ 4. a job killed after each paid order
@pytest.mark.parametrize("half", [False, True])
@pytest.mark.parametrize("kill_after", ["ideas", "loud1.jpg", "loud2.jpg", "loud3.jpg"])
def test_a_job_killed_after_a_paid_order_pays_it_once_and_still_holds_the_rest(tmp_path, monkeypatch, setting, rig, kill_after, half):
    from whatifs import models as M, sellers as SL
    p, box, bought, orders = _cover_road(monkeypatch, setting, rig, 100.0, half)
    monkeypatch.setattr(CF, "_keep", REAL_KEEP)
    CF._keep(p)
    asked, dead = [], [False]
    real_ask = M.ask
    def ask(*a, **k):
        asked.append(1); return real_ask(*a, **k)
    monkeypatch.setattr(M, "ask", ask)
    def die(name):
        if name == kill_after and not dead[0]: dead[0] = True; raise Killed()
    if kill_after == "ideas":
        def ask_die(*a, **k):
            ask(*a, **k); die("ideas")
        monkeypatch.setattr(M, "ask", ask_die)
    elif half:
        real = SL.picture_later
        def later(kind, text, ep, path, **k):
            try: return real(kind, text, ep, path, **k)
            except SL.PictureLater: die(os.path.basename(path)); raise
        monkeypatch.setattr(SL, "picture_later", later)
    else:
        real = SL.buy
        def buy(kind, text, ep, path, **k):
            real(kind, text, ep, path, **k); die(os.path.basename(path)); return path
        monkeypatch.setattr(SL, "buy", buy)
    def job():
        q = next(json.loads(r["json"]) for r in CF.ST.rows(CF.PAPER) if r["id"] == p["id"])      # what the next job reads
        try: LC.make(q, LT.script(), str(tmp_path), None)
        except SL.PictureLater: CF._keep(q); return q, False
        CF._keep(q); return q, True
    for _visit in range(6):
        try:
            q, done = job()
        except Killed:
            q = next(json.loads(r["json"]) for r in CF.ST.rows(CF.PAPER) if r["id"] == p["id"])
            firsts = len({x for x in (orders if half else bought) if not x.endswith(("b", "b.jpg"))})      # what has really left: none of these is owed any more, the rest of the two is
            assert _held(dict(q), "voice", setting) >= max(0, 2 - firsts) * CF.picture_inr() * (0.5 if half else 1.0) - 1e-9, (firsts, q)
            continue
        if done: break
    assert len(asked) <= 1, asked
    assert len(bought) == len(set(bought)) and len(orders) == len(set(orders)), (bought, orders)


def test_a_restart_after_each_paid_retell_call_pays_none_twice(tmp_path, monkeypatch):
    core.set_setting("COMIC_DRAWER", "cutout")
    sp = RR.base_spine(); asked = RT.asked_of(RR.truth(sp)); base = [CW.read_line(dict(l)) for l in RR.good()]
    monkeypatch.setattr(RT, "ROOM", None)
    say = {"retell_a": RR.riddle(sp), "retell_b": RR.riddle(sp), "retell_judge": lambda: RR.marks(set(asked) - {"rule", "wait"}, 2, asked),
           "retell_mend": lambda: {"lines": [{"i": 0, "to": [dict(base[0])]}]}, "retell_c": RR.answer(sp), "retell_judge2": lambda: RR.marks2(asked, asked)}
    paid = []
    for kill in list(say) + [""]:
        fake = RR.ask(say)
        def ask(role, prompt, **k):
            out = fake(role, prompt, **k); paid.append(k["step"]); return out
        class Book(CW.Book):
            def get(self, key, purse, make):
                new = not self.has(key); v = super().get(key, purse, make)
                if new and key == kill: raise Killed()      # the job dies right after this order is paid and kept
                return v
        try: got = RT.make(RR.good(), sp, RR.purse(), ask, Book("RK", str(tmp_path)), title="The singing kettle")
        except Killed: continue
    assert paid == list(say) and got["retell"]["lost"] == [], (paid, got["retell"])
