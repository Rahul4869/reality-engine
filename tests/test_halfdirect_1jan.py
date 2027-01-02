"""HALF-PRICE DIRECTING (1 Jan 2027): a film directed ahead of its turn on the month's money orders its scenes at half price, one answer paid only, and never waits for one when its turn is near. A made-up seller keeps the orders and counts what it billed. Offline."""
import json
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, costguard as CG, flowplan as FP, models as M, paintfilm as PF, paintplan as PP, realprice, scenedirector as SD, shorts2 as SH
from tests.test_ahead_1jan import D, H, NOW, month, paper, real, rows, step      # noqa: F401 (fixtures)
from tests.test_flowplan_30dec import answer
from tests.test_halfprice_26dec import Seller as Writers, batch_rows, seller      # noqa: F401

STRONG, READER = "story_writer", "story_reader"


class Seller(Writers):
    """The director's seller: .bad = so many of the next answers leave a scene out; .doubt = the next one names somebody nobody described (it would stand if nobody brought better); .words = every (model, system, prompt, room, effort) it was sent, by order or directly."""
    def __init__(self): super().__init__(); self.bad, self.doubt, self.words = 0, 0, []
    def step_of(self, system, prompt): return "paint_shots" if "\nSCENES\n" in str(prompt) else "supervisor"
    def reply(self, step, system, prompt):
        if step != "paint_shots": return {}
        prompt = str(prompt).split("\nAGAIN")[0].split("\n\nYour last")[0]; n = self.bad; self.bad = max(0, n - 1)
        out = answer(prompt, bad=(2, 8) if n else ()); d = self.doubt; self.doubt = 0
        if d: out["scenes"][0]["who"] = ["Nora", "Boris"]
        elif "Boris" in self.better: out["scenes"][0]["first"] = "Nora alone holds the great wheel with both arms, better told."
        return out
    better = ""
    def post(self, url, headers=None, json=None, timeout=None, **kw):
        for b in [q["params"] for q in json["requests"]] if url.endswith("messages/batches") else [json] if url.endswith("/messages") else []:
            said = b["system"] if isinstance(b["system"], str) else "".join(x.get("text", "") for x in b["system"]); self.words.append((b["model"], said, str(b["messages"][-1]["content"]), b["max_tokens"], (b.get("output_config") or {}).get("effort"), b.get("temperature")))
        return super().post(url, headers=headers, json=json, timeout=timeout, **kw)


@pytest.fixture
def halved(seller, real, month, monkeypatch, setting):
    """The REAL door and the REAL batch road before a made-up seller; the line's own film (real) is the one directed; another film moves."""
    s = Seller(); monkeypatch.setattr(M, "requests", s); monkeypatch.setattr(M, "_gemini", s.gemini); monkeypatch.setattr(M.time, "sleep", lambda n: setattr(s, "naps", s.naps + n)); monkeypatch.setattr(CW, "_door", DOOR)
    M._CALL.task = ""; monkeypatch.setattr(FP, "carries", lambda *a: True); monkeypatch.setattr(CF, "FILM_H", 9999)      # the film that moves takes its time
    paper("SC1", "scenes", world="war", begun=core.iso(NOW - H), after=core.iso(NOW + 30 * D)); return s

DOOR = CW._door
def bill(fid="FLOWFILM"): core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r["episode_id"] == fid and str(r.get("role")).startswith("paint_shots:")]
def inr(R): return sum(float(r["inr"]) for r in R)
def whole(model=STRONG): return M.claude_usd("opus" if model == STRONG else "sonnet", {"input_tokens": 2000, "output_tokens": 1000})[0] * core.S("USD_INR", float)      # one answer at the full price
def ahead(month, h=0): month[0] = NOW + h * H; return CF.line_ahead(month[0])
def through(month, s, most=12):
    for k in range(most):
        got = ahead(month, 4 * k)
        if got.get("ok"): return got
        s.answer()
    raise AssertionError((got, batch_rows()))
def scenes(W): return FP.of(json.load(open(W.wd + "/script.json")))["scenes"]


# ------------------------------------------------------------------ the five the desk asked for
def test_a_film_of_the_line_is_directed_at_half_price_and_read_at_the_next_visit(halved, real, month):
    got = ahead(month); assert not got["ok"] and step("FLOWFILM") == "voiced" and len(halved.posts) == 1 and not halved.direct
    out = bill(); assert [r["basis"] for r in out] == ["batch_unread"] and rows()["FLOWFILM"][1]["after"] == core.iso(NOW + CF.ORDER_REST_H * H)      # on the books at its most before it is answered
    assert ahead(month, 1)["skipped"] and len(halved.posts) == 1      # it rests; the job has other work
    halved.answer(); assert ahead(month, 4)["ok"] and step("FLOWFILM") == "directed" and scenes(real) and real.spoken == 1
    assert [r["basis"] for r in bill()] == ["measured_batch"] and inr(bill()) == pytest.approx(whole() / 2, abs=.02) and not halved.direct and not halved.twice() and len(halved.posts) == 1

@pytest.mark.parametrize("where", ["sending", "open", "answered"])
def test_killed_between_the_order_and_its_answer_nothing_is_bought_twice(halved, real, month, monkeypatch, where):
    class Killed(BaseException): pass
    def die(*a, **k): raise Killed()
    with pytest.MonkeyPatch.context() as m:
        m.setattr(M, {"sending": "_later_opened", "open": "_later_item", "answered": "_later_settle"}[where], die)
        if where == "answered": halved.auto = True
        for k in range(3):      # killed three times over: an order that is out is read, however often a job died
            with pytest.raises(Killed): ahead(month, 4 * k)
            if where != "open": break
    halved.answer(); got = ahead(month, 12); assert got["ok"] and scenes(real) and len(halved.posts) == 1 and not halved.direct and not halved.twice()
    assert inr(bill()) == pytest.approx(whole() / 2, abs=.02)

@pytest.mark.parametrize("begun", [False, True])
def test_its_turn_comes_while_the_order_is_out_it_goes_on_at_once_and_one_answer_is_paid(halved, real, month, begun):
    ahead(month); assert len(halved.posts) == 1; halved.begun = begun      # begun = the cancel comes too late: the seller answers and bills all the same
    CF._close(CF.current(), "made: SC1", NOW + H); month[0] = NOW + 2 * H; p = CF.begin(month[0]); assert p["id"] == "FLOWFILM"
    script = json.load(open(real.wd + "/script.json")); v = json.load(open(real.wd + "/voice.json")); naps = halved.naps
    PF.prepare(p, script, v, real.wd); assert FP.of(script)["scenes"] and real.bought and halved.cancels == halved.posts == ["msgbatch_1"]
    assert sum(halved.billed.values()) == 1 and len(halved.direct) == (0 if begun else 1) and inr(bill()) == pytest.approx(whole() * (.5 if begun else 1), abs=.02) and halved.naps - naps < 300

def test_an_open_free_credit_directs_at_half_price_too_but_not_in_its_last_day(halved, real, month, monkeypatch):
    """2 Jan 2027 (price list, 1): until then the credit was always asked at the full price; at half it directs twice the films. An order read after its end would be billed to him."""
    from whatifs.org import finance as FIN
    monkeypatch.setattr(FIN, "wide_open", lambda *a: True); until = [(NOW + 1.5 * D).strftime("%Y-%m-%d")]; monkeypatch.setattr(FIN, "credit", lambda now=None: {"until": until[0], "left_inr": 9000.0})
    near = CF._credit_ends(NOW); until[0] = (NOW + 9 * D).strftime("%Y-%m-%d"); assert near and not CF._credit_ends(NOW)
    p = dict(rows()["FLOWFILM"][1], ep="CRD-1"); CF._LINED["FLOWFILM"] = ["voiced", "directed", NOW]
    try:
        assert CF.flow_order(p)["may"]; until[0] = NOW.strftime("%Y-%m-%d"); assert CF.flow_order(p) is None
    finally: CF._LINED.clear()
    until[0] = (NOW + 9 * D).strftime("%Y-%m-%d"); assert not ahead(month)["ok"] and len(halved.posts) == 1 and not halved.direct

@pytest.mark.parametrize("cell", ["STORY_HALF_PRICE_ON", "BATCH_ON"])
def test_the_switch_off_is_the_road_of_today(halved, real, month, setting, cell):
    setting(cell, "FALSE"); assert CF.flow_order(rows()["FLOWFILM"][1]) is None and ahead(month)["ok"] and not halved.posts and len(halved.direct) == 1 and not batch_rows() and inr(bill()) == pytest.approx(whole(), abs=.02)


# ------------------------------------------------------------------ the same question
def test_it_is_the_same_question_of_the_same_mind_with_the_same_thinking(halved, real, month, setting):
    ahead(month); setting("STORY_HALF_PRICE_ON", "FALSE"); halved.lapse(); assert ahead(month, 4)["ok"]; order, direct = halved.words
    assert order == direct and order[4] == SD.EFFORT and order[3] >= M.THINK_ROOM_BY_EFFORT[SD.EFFORT] and "story_writer" not in order[0] and "opus" in order[0]

def test_a_second_ask_is_ordered_too_and_the_first_answer_is_not_taken_while_it_is_out(halved, real, month):
    halved.bad = 1; ahead(month); halved.answer(); assert not ahead(month, 4)["ok"] and len(halved.posts) == 2
    once = rows()["FLOWFILM"][1]["director_more"]; assert once > 0 and not ahead(month, 8)["ok"] and len(halved.posts) == 2
    halved.answer(); assert ahead(month, 12)["ok"] and not halved.direct and not halved.twice() and inr(bill()) == pytest.approx(whole(), abs=.02)      # two halves
    assert rows()["FLOWFILM"][1]["director_more"] == pytest.approx(2 * once, abs=.02)      # an answer read again is not counted again: the strong director keeps the whole film

def test_a_first_answer_with_a_doubt_that_code_settles_buys_no_second(halved, real, month):
    """K83: who is meant is settled by code: until 1 Jan 2027 such an answer was paid for twice."""
    halved.doubt = 1; halved.better = "Boris"; ahead(month); halved.answer(); assert ahead(month, 4)["ok"] and len(halved.posts) == 1 and not halved.direct and not halved.twice() and "better told" not in scenes(real)[0]["first"]

def test_a_film_of_several_parts_comes_home_part_by_part(halved, real, month, monkeypatch):
    monkeypatch.setattr(FP, "PART", 4); got = through(month, halved); n = len(halved.posts); assert got["ok"] and n >= 2 and not halved.direct and not halved.twice() and inr(bill()) == pytest.approx(n * whole() / 2, abs=.05)

def test_answers_in_one_visit_are_taken_in_one_visit(halved, real, month, monkeypatch):
    monkeypatch.setattr(FP, "PART", 4); halved.auto = True; assert ahead(month)["ok"] and len(halved.posts) >= 2 and halved.naps == 0

def test_two_answers_nobody_can_read_are_not_read_for_ever(halved, real, month, monkeypatch):
    halved.bad = 9; monkeypatch.setattr(FP, "read", lambda *a, **k: (_ for _ in ()).throw(ValueError("no")))
    for k in range(9):
        ahead(month, 30 * k); halved.answer()
    assert {r["state"] for r in batch_rows()} <= {"dead"} and len(halved.posts) == 4 and rows()["FLOWFILM"][1]["director_more"] > 0      # the strong one twice, the second reader twice; what comes after is asked directly, as ever


# ------------------------------------------------------------------ what comes back without an answer
def test_an_order_that_lapsed_is_asked_directly_once_and_its_mend_too(halved, real, month):
    ahead(month); halved.lapse(); halved.bad = 1; assert ahead(month, 4)["ok"] and len(halved.posts) == 1 and len(halved.direct) == 2 and not halved.twice()      # never a direct answer whose mend is ordered: a killed visit would pay it again

def test_an_order_too_old_is_stopped_and_an_answer_the_seller_lost_does_not_end_the_film(halved, real, month, monkeypatch):
    ahead(month); assert ahead(month, core.S("BATCH_LATER_MOST_H", float) + 1)["ok"] and halved.cancels == halved.posts and len(halved.direct) == 1

def test_an_answer_the_seller_keeps_no_more_is_asked_directly(halved, real, month, monkeypatch):
    ahead(month); monkeypatch.setattr(M, "_later_item", lambda *a: (_ for _ in ()).throw(ValueError("gone"))); assert not ahead(month, 4)["ok"] and not halved.direct
    assert ahead(month, 24 * (M.LATER_KEPT_D + 1))["ok"] and len(halved.direct) == 1

def test_a_strong_order_that_is_out_is_read_even_when_the_strong_director_is_off_by_now(halved, real, month, monkeypatch):
    from whatifs import governor as G
    ahead(month); monkeypatch.setattr(G, "opus_allowed", lambda *a, **k: False); monkeypatch.setattr(SD, "MORE_MOST_INR", 0.0); halved.answer()
    assert ahead(month, 4)["ok"] and len(halved.posts) == 1 and not halved.direct

def test_an_order_of_the_second_reader_is_read_before_the_strong_one_is_asked(halved, real, month, monkeypatch):
    from whatifs import governor as G
    with pytest.MonkeyPatch.context() as m:
        m.setattr(G, "opus_allowed", lambda *a, **k: False); ahead(month)
    halved.answer(); assert ahead(month, 4)["ok"] and len(halved.posts) == 1 and not halved.direct and "sonnet" in halved.words[0][0]


# ------------------------------------------------------------------ the money
def test_an_order_is_held_to_the_films_stop_at_half_and_the_way_back_at_the_full_price(halved, real, month):
    spent, asked = [0.0], []
    class Money: ep = "F"; keep = 0.0; all_usual = 0.0; usual = top = 0.0; film = {}; stop = 0.0; spent = staticmethod(lambda ep: spent[0])
    order = {"slot": "F|flow|1-4", "may": True, "wait": lambda: 0.0}; prompt = "\nSCENES\n" + json.dumps({"n": 1, "words": "a b c"}); need = CW.most(STRONG, "s", prompt, CW.sized(PP.PAINT_ROLE, PP.SHOTS_INR, "s", prompt))
    def go(stop): Money.stop = stop; purse = PP._PaintPurse(Money, order); door = purse.door(lambda *a, **k: asked.append(1) or {"ok": 1}); return purse.call(door, PP.SHOTS_STEP, "s", prompt, STRONG)
    Money.all_usual = need * .35
    with pytest.raises(CW.Held): go(need * .4)
    assert not batch_rows()
    with pytest.raises(M.BatchLater): go(need * .8)
    spent[0] = need * .5      # its order is on the books
    with pytest.raises(M.BatchLater): go(need * .6)      # reading it asks for no room
    halved.lapse(); spent[0] = 0.0
    with pytest.raises(CW.Held): go(need * .8)
    assert not asked and go(need * 1.3) == {"ok": 1} and len(asked) == 1

def test_what_is_paid_for_its_scenes_is_not_held_for_them_a_second_time(halved, real, month, monkeypatch):
    seen = []; monkeypatch.setattr(FP, "carries", lambda p, n, asks: seen.append(asks) or True); ahead(month); first = seen[-1]; halved.answer(); ahead(month, 4)
    assert seen[-1] < first and PF.shots_ordered_inr("FLOWFILM") == pytest.approx(inr(bill())) and PF.shots_ordered_inr("SC1") == 0

def test_half_price_bills_teach_the_full_price(halved, real, month):
    for k in range(3): core.store().append("Cost_Log", [{"ts": core.iso(NOW), "episode_id": f"F{k}", "role": "paint_shots:story_writer", "inr": 60.0, "basis": "measured_batch"}])
    realprice.CACHE.clear(); assert PF._paid_before(PP.SHOTS_STEP) == pytest.approx(120.0)


# ------------------------------------------------------------------ when its turn is near
def test_its_turn_is_counted_from_below(month):
    paper("P0", "voiced", lined="1"); paper("P1", "voiced", lined="2"); P = {d["id"]: d for d in CF._line()}; far = lambda f, now=NOW: CF._turn_far(P[f], now)
    assert not far("P0") and far("P1")      # nothing moves and the week has room: the first is begun any hour
    paper("SC1", "scenes", begun=core.iso(NOW - 2 * H)); assert far("P0") and not far("P0", NOW + 5 * H)      # the film that moves takes 30 hours, a guess: in five hours it has 23 left
    for k in range(3): paper(f"M{k}", "check", state="made: x", begun=core.iso(NOW - (9 + k) * D), closed=core.iso(NOW - (9 + k) * D + (20 + k) * H))
    assert not far("P0") and far("P1")      # the quickest of the last three took 20

def test_a_week_that_is_full_is_far_from_the_next_turn(month):
    paper("P0", "voiced", lined="1"); p = CF._line()[0]; assert not CF._turn_far(p, NOW)
    for k in range(4): paper(f"M{k}", "check", state="made: x", begun=core.iso(NOW - 2 * D), closed=core.iso(NOW - 2 * D + 5 * H), when=NOW - 2 * D)
    assert CF._turn_far(p, NOW) and not CF._turn_far(p, NOW + 4.5 * D)

def test_a_film_of_the_line_whose_turn_is_near_is_asked_directly(halved, real, month, monkeypatch):
    monkeypatch.setattr(CF, "_turn_far", lambda p, now: False); assert ahead(month)["ok"] and not halved.posts and len(halved.direct) == 1

def test_one_visit_waits_once_and_never_into_the_jobs_last_minutes(halved, real, month, monkeypatch, setting):
    monkeypatch.setattr(FP, "PART", 4); ahead(month); assert halved.naps == pytest.approx(M.visit_wait_s()); left = [LEFT := 31.0]; monkeypatch.setattr(SH, "time_left_min", lambda: left[0]); halved.naps = 0; ahead(month, 4)
    assert halved.naps == pytest.approx((LEFT - CF.LINE_JOB_MIN / 2) * 60)


def test_an_answer_that_comes_in_the_visits_wait_is_read_in_it_and_the_wait_stays_one(halved, real, month, monkeypatch):
    def nap(n):
        halved.naps += n
        if halved.naps >= 600 and len(halved.posts) == 1: halved.answer()
    monkeypatch.setattr(FP, "PART", 4); monkeypatch.setattr(M.time, "sleep", nap); ahead(month); assert len(halved.posts) == 2 and halved.naps == pytest.approx(M.visit_wait_s())


# ------------------------------------------------------------------ a film half made under the update before, and the page
def test_a_film_half_directed_before_this_update_goes_on(halved, real, month, monkeypatch, setting):
    monkeypatch.setattr(FP, "PART", 4); setting("STORY_HALF_PRICE_ON", "FALSE")
    class Killed(BaseException): pass
    door, n = CW._door, []
    def once(*a, **k):
        if n: raise Killed()
        n.append(1); return door(*a, **k)
    monkeypatch.setattr(CW, "_door", once)
    with pytest.raises(Killed): ahead(month)
    monkeypatch.setattr(CW, "_door", door); setting("STORY_HALF_PRICE_ON", "TRUE"); month[0] = NOW + 4 * H
    for k in range(1, 9):
        if ahead(month, 4 * k).get("ok"): break
        halved.answer()
    assert step("FLOWFILM") == "directed" and len(halved.direct) == 1 and halved.posts and not halved.twice()

def test_the_page_shows_both_prices_of_the_directing_side_by_side(setting):
    for k in ("STORY_HALF_PRICE_ON", "BATCH_ON", "PAINTED_ON", "PAINT_FLOW_ON"): setting(k, "TRUE")
    rows_ = SD.prices(); once, ahead_ = (sum(x[i] for x in rows_) for i in (2, 3)); claude = sum(x[2] for x in rows_[:2])
    assert once - ahead_ == pytest.approx(claude / 2) and SD.ahead_share() == pytest.approx(.5) and claude == pytest.approx(len(SD._asks(SD._scenes(None), FP.PART)) * PF.ask_usual(PP.SHOTS_STEP))
    text = CG.month_money_text(); assert f"| its whole directing | | {once:,.2f} | {ahead_:,.2f} |" in text and f"{FP.usual_inr():,.2f} | {FP.usual_inr(ahead=True):,.2f} |" in text
    setting("STORY_HALF_PRICE_ON", "FALSE"); assert SD.ahead_share() == 1.0 and FP.usual_inr(ahead=True) == pytest.approx(FP.usual_inr())
