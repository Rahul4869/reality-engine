"""The long films' writer at half price when nobody waits for it (design 26 Dec 2026, section 7). A made-up seller keeps orders, answers late, lapses and counts what was billed. No network, no paid call."""
import collections, datetime as dt, hashlib, json, os
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, governor as G, manage as MG, models as M, setfilm as SF
from tests.test_comicwrite import IDEA, Writer, good, spine
from tests.test_comicfilm import NOW, paper, road      # noqa: F401 (road is a fixture)

USAGE = {"input_tokens": 2000, "output_tokens": 1000}
REAL_RUN = CW.run      # the road fixture stands a writer of its own in its place

def real_writer(monkeypatch): monkeypatch.setattr(CW, "run", REAL_RUN); monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0))


class Rsp:
    def __init__(self, js=None, text="", code=200): self.status_code, self._js, self.text = code, js, text or json.dumps(js or {})
    def json(self): return self._js
    def raise_for_status(self): pass


class Seller:
    """Claude's messages and message batches, and Gemini: every order is kept; answer() answers the waiting ones, lapse() lets them go unbilled, a cancel stops those not yet begun.
    billed counts, per (step, words), every answer that was charged: nothing may stand there twice."""
    def __init__(self):
        self.w = Writer(); self.orders, self.posts, self.direct, self.gem, self.cancels = {}, [], [], [], []
        self.billed, self.auto, self.naps, self.listed = collections.Counter(), False, 0, True
        self.begun = False      # True: a cancel comes too late, the order is answered and billed all the same

    # ---- what a writer of the fake story says to these words
    def step_of(self, system, prompt):
        s = str(system)
        for mark, step in (("STEP: THE SPINE", "spine"), ("You are a stranger", "strangers"), ("STEP: THE MEND", "mend"), ("STEP: THE WORDS", "words"), ("STEP: THE WEAK WINDOWS", "weak"), ("You read a story film", "readers"),
                           ("STEP: THE BORED", "bored"), ("You have one free evening", "choose"), ("STEP: NEW POINTS", "laws"), ("STEP: THE FILM'S LAWS", "laws"), ("STEP: THE SHOT TABLE", "shots"), ("STEP: THE REFUSED ROWS", "reshoot")):
            if mark in s or mark in str(prompt)[:60]: return step
        raise AssertionError(f"the seller does not know these words: {s[:120]}")

    def reply(self, step, system, prompt):
        if step == "words":
            a = int(str(system).split("STEP: THE WORDS, act ", 1)[1].split()[0]) - 1; self.w.log = [("story_writer", "words")] * a
        if step == "choose": return {"order": [p[8] for p in str(prompt).split("\n\n") if p.startswith("VERSION ")], "why": {}}
        if step == "laws": return {"lines": []}
        return self.w("story_writer", str(prompt), step=step)

    def message(self, body):
        system = body["system"] if isinstance(body["system"], str) else "".join(b.get("text", "") for b in body["system"])
        prompt = body["messages"][-1]["content"]; step = self.step_of(system, prompt)
        return step, system, prompt, {"content": [{"type": "text", "text": json.dumps(self.reply(step, system, prompt))}], "stop_reason": "end_turn", "usage": dict(USAGE), "model": body["model"]}

    def bill(self, step, system, prompt): self.billed[(step, hashlib.sha1((system + "\x00" + prompt).encode()).hexdigest())] += 1

    # ---- the wire
    def post(self, url, headers=None, json=None, timeout=None, **kw):
        if url.endswith("/cancel"):
            bid = url.split("/")[-2]; self.cancels.append(bid); o = self.orders[bid]
            if o["state"] == "out":
                if self.begun: self.answer(bid)
                else: o["state"] = "cancelled"
            return Rsp({"id": bid})
        if url.endswith("messages/batches"):
            bid = f"msgbatch_{len(self.orders) + 1}"; self.orders[bid] = {"state": "out", "requests": json["requests"], "at": core.iso()}; self.posts.append(bid)
            if self.auto: self.answer(bid)
            return Rsp({"id": bid})
        step, system, prompt, msg = self.message(json); self.direct.append((step, system, prompt, json["max_tokens"])); self.bill(step, system, prompt)
        return Rsp(msg)

    def get(self, url, headers=None, timeout=None, **kw):
        if "messages/batches?" in url:
            if not self.listed: raise ConnectionError("the list cannot be read")
            return Rsp({"data": [{"id": b, "processing_status": self.status(b), "results_url": f"https://res.example/{b}", "created_at": o["at"]} for b, o in reversed(list(self.orders.items()))], "has_more": False})
        if url.startswith("https://res.example/"):
            bid = url.rsplit("/", 1)[1]; o = self.orders[bid]; out = []
            for q in o["requests"]:
                res = o["answers"][q["custom_id"]] if o["state"] == "answered" else {"type": {"lapsed": "expired", "cancelled": "canceled"}[o["state"]]}
                out.append(__import__("json").dumps({"custom_id": q["custom_id"], "result": res}))
            return Rsp(text="\n".join(out))
        bid = url.rsplit("/", 1)[1]
        return Rsp({"processing_status": self.status(bid), "results_url": f"https://res.example/{bid}"})

    def status(self, bid): return "in_progress" if self.orders[bid]["state"] == "out" else "ended"

    def answer(self, *bids):
        for bid in bids or [b for b, o in self.orders.items() if o["state"] == "out"]:
            o = self.orders[bid]; o["answers"] = {}
            for q in o["requests"]:
                step, system, prompt, msg = self.message(q["params"]); self.bill(step, system, prompt); o["answers"][q["custom_id"]] = {"type": "succeeded", "message": msg}
            o["state"] = "answered"

    def lapse(self):
        for o in self.orders.values():
            if o["state"] == "out": o["state"] = "lapsed"

    def gemini(self, role, system, prompt, *a, **k):
        step = self.step_of(system, prompt); self.gem.append((step, str(system), str(prompt)))
        return json.dumps(self.reply(step, system, prompt))

    # ---- what was asked
    def steps(self, bid): return [self.step_of(q["params"]["system"], q["params"]["messages"][-1]["content"]) for q in self.orders[bid]["requests"]]
    def ordered(self): return [s for b in self.posts for s in self.steps(b)]
    def twice(self): return {k[0]: n for k, n in self.billed.items() if n > 1}


@pytest.fixture
def seller(monkeypatch, setting):
    s = Seller(); setting("COMIC_DRAWER", "cutout")
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "requests", s); monkeypatch.setattr(M, "_gemini", s.gemini)
    monkeypatch.setattr(M, "env", lambda k, *a, **kw: "test-key"); monkeypatch.setattr(M, "model", lambda role, *a, **k: f"claude-{role}-test" if role in M.CLAUDE_FAMILIES else "gemini-test")
    monkeypatch.setattr(M.time, "sleep", lambda n: setattr(s, "naps", s.naps + n))
    for name in ("claude_allowed", "opus_allowed"): monkeypatch.setattr(G, name, lambda *a, **k: True)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); monkeypatch.setattr(G, "fits", lambda *a, **k: True); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(MG, "paused", lambda: False)
    return s


def later(tmp_path, ep="SC1", urgent=False, spent=None, **k):
    """One visit of the writer to one paper, its steps through Message Batches."""
    with CW.half_price(ep, urgent=urgent):
        return CW.run(IDEA, ep, spent=spent or CF._spent, work=str(tmp_path / ep / "write"), **k)


def visit(tmp_path, s, **k):
    try: return later(tmp_path, **k)
    except M.BatchLater: return None


def through(tmp_path, s, most=40, **k):
    for _ in range(most):
        got = visit(tmp_path, s, **k)
        if got: return got
        s.answer()
    raise AssertionError("the paper never came: " + str(s.ordered()))


def books(ep="SC1"):
    core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r["episode_id"] == ep]


def inr(rows): return round(sum(float(r["inr"] or 0) for r in rows), 2)
def batch_rows(): return core.store().rows("Text_Batches")
def age(hours):
    old = core.iso(core.now_utc() - dt.timedelta(hours=hours))
    for r in batch_rows(): core.store().update("Text_Batches", "batch_id", r["batch_id"], {"ts": old})


def full_inr(n_in=2000, n_out=1000, fam="opus"): return M.claude_usd(fam, {"input_tokens": n_in, "output_tokens": n_out}, f"claude-{fam}-test")[0] * core.S("USD_INR", float)


# ------------------------------------------------------------------ 1 to 5: one order
def test_01_unanswered_is_not_cancelled_not_ordered_again_and_booked_once(seller, tmp_path):
    assert visit(tmp_path, seller) is None and visit(tmp_path, seller) is None
    assert seller.ordered() == ["spine"] and seller.cancels == [] and seller.direct == []
    (row,), (b,) = books(), batch_rows()
    assert b["state"] == "open" and row["basis"] == "batch_unread" and float(row["inr"]) == pytest.approx(float(b["usd"]) * core.S("USD_INR", float), abs=0.02) and float(row["inr"]) > 0

def test_02_the_next_visit_reads_it_and_the_true_cost_replaces_the_booked(seller, tmp_path):
    visit(tmp_path, seller); booked = inr(books()); seller.answer(); visit(tmp_path, seller)
    first = [r for r in books() if r["basis"] == "measured_batch"]
    assert len(first) == 1 and float(first[0]["inr"]) == pytest.approx(full_inr() * 0.5, abs=0.02) and float(first[0]["inr"]) < booked and seller.ordered().count("spine") == 1 and not seller.twice()
    assert [r["basis"] for r in books()].count("batch_unread") == 1, "the one row still at its most is the next order, the strangers'"

def test_03_older_than_20_hours_it_is_cancelled_and_then_asked_once_at_full_price(seller, tmp_path):
    visit(tmp_path, seller); age(21); visit(tmp_path, seller)
    assert seller.cancels == ["msgbatch_1"] and [d[0] for d in seller.direct] == ["spine"] and not seller.twice() and sum(n for k, n in seller.billed.items() if k[0] == "spine") == 1
    assert sorted(float(r["inr"]) for r in books() if r["basis"] != "batch_unread")[0] == 0.0

def test_03b_an_answer_that_comes_with_the_cancel_is_used_and_nothing_is_asked(seller, tmp_path):
    visit(tmp_path, seller); age(21); seller.begun = True; visit(tmp_path, seller)
    assert seller.cancels == ["msgbatch_1"] and seller.direct == [] and not seller.twice() and os.path.exists(tmp_path / "SC1" / "write" / "spine.json")

def test_04_a_lapsed_order_is_booked_at_nothing_and_asked_at_full_price(seller, tmp_path):
    visit(tmp_path, seller); seller.lapse(); visit(tmp_path, seller)
    assert [d[0] for d in seller.direct] == ["spine"] and seller.cancels == [] and not seller.twice()
    assert [float(r["inr"]) for r in books() if r["basis"] == "batch_unbilled"] == [0.0]

def test_05_without_room_for_the_full_price_nothing_is_sent(seller, tmp_path):
    with pytest.raises(CW.Held, match="money"): later(tmp_path, spent=lambda ep: 449.0)
    assert seller.posts == [] and seller.direct == [] and books() == [] and batch_rows() == []


# ------------------------------------------------------------------ 6 to 10: the visits
def lane(monkeypatch, status="closed"):
    from whatifs.org import finance as FIN
    def wide(l, est, fn, now=None):
        if status != "ran": return status, "closed"
        try: return "ran", fn()
        except Exception as e: return "failed", str(e)
    monkeypatch.setattr(FIN, "wide_run", wide); monkeypatch.setattr(FIN, "wide_why", lambda *a, **k: "" if status == "ran" else "closed")

@pytest.fixture
def stock(road, seller, monkeypatch, setting):
    """Papers written ahead on the month's money, no film due."""
    setting("COMIC_ON", "TRUE"); setting("COMIC_DRAWER", "cutout"); setting("COMIC_FILM_MAX_INR", "450"); lane(monkeypatch); real_writer(monkeypatch)
    monkeypatch.setattr(CF, "room", lambda now: False); monkeypatch.setattr(CF, "_two_plots", lambda p: (1, 1))
    return seller

def one_paper(setting): setting("COMIC_STOCK", "1"); setting("COMIC_STOCK_CREDIT", "1")      # no second paper beside it
def steps_of(): return {d["id"]: d["step"] for r, d in paper() if not r["short_id"]}

def test_06_two_papers_in_one_visit_both_go_a_step_on_and_the_wait_is_paid_once(stock, monkeypatch, setting):
    setting("BATCH_VISIT_WAIT_MIN", "20")
    CF.write_ahead(NOW); CF.write_ahead(NOW + dt.timedelta(minutes=1)); assert list(steps_of().values()) == ["ordered", "ordered"]
    stock.naps = 0; M.WAITED["s"] = 0.0; stock.answer(); n = len(stock.posts); CF.write_ahead(NOW + dt.timedelta(hours=1))
    assert len(stock.posts) >= n + 2 and list(steps_of().values())[:2] == ["ordered", "ordered"] and 0 < stock.naps <= 20 * 60 + 1 and not stock.twice()

def test_06b_the_wait_is_five_minutes_once_the_code_is_private(stock, setting):
    setting("REPO_PRIVATE_FROM", "2027-01-10"); CF.write_ahead(NOW); assert 0 < stock.naps <= 5 * 60 + 1

def test_06c_answers_that_come_within_the_visit_take_a_paper_to_the_end(stock):
    stock.auto = True; got = CF.write_ahead(NOW); assert got["written"] == 1 and list(steps_of().values()) == ["ready"] and not stock.twice() and stock.direct == []

def test_07_a_killed_job_goes_on_from_the_kept_step(stock, monkeypatch, setting):
    one_paper(setting)
    class Killed(BaseException): pass
    CF.write_ahead(NOW); stock.answer(); post = stock.post
    def dies(url, **k):
        got = post(url, **k)
        if url.endswith("messages/batches"): raise Killed()      # the order left and the job died before its number was written down
        return got
    monkeypatch.setattr(stock, "post", dies)
    with pytest.raises(Killed): CF.write_ahead(NOW + dt.timedelta(hours=1))
    monkeypatch.setattr(stock, "post", post); assert [b["state"] for b in batch_rows()].count("sending") == 1
    import shutil; shutil.rmtree(CF.WORK)      # the next job runs on another machine
    n = len(stock.posts); CF.write_ahead(NOW + dt.timedelta(hours=2)); assert len(stock.posts) == n, "the order that left is found at the seller, not sent again"
    stock.answer(); CF.write_ahead(NOW + dt.timedelta(hours=3)); assert not stock.twice() and stock.direct == [] and len(paper()) == 1 and len(stock.posts) == n + 1

def test_07b_a_kill_before_the_order_left_is_ordered_once(stock, monkeypatch):
    class Killed(BaseException): pass
    post = stock.post
    def dies(url, **k):
        if url.endswith("messages/batches"): raise Killed()
        return post(url, **k)
    monkeypatch.setattr(stock, "post", dies)
    with pytest.raises(Killed): CF.write_ahead(NOW)
    monkeypatch.setattr(stock, "post", post); CF.write_ahead(NOW + dt.timedelta(hours=1)); assert stock.ordered().count("spine") == 1 and stock.direct == [] and not stock.twice()
    assert [float(r["inr"]) for r in core.store().rows("Cost_Log") if r["basis"] == "batch_unbilled"] == [0.0]

def test_07c_while_the_sellers_list_cannot_say_nothing_is_sent_again(stock, monkeypatch, setting):
    one_paper(setting)
    post = stock.post
    def lost(url, **k):
        post(url, **k); raise __import__("requests").exceptions.ReadTimeout("the answer was lost")
    monkeypatch.setattr(stock, "post", lost); CF.write_ahead(NOW); monkeypatch.setattr(stock, "post", post)
    stock.listed = False; CF.write_ahead(NOW + dt.timedelta(hours=1)); assert len(stock.posts) == 1
    stock.listed = True; stock.answer(); CF.write_ahead(NOW + dt.timedelta(hours=2)); assert stock.ordered().count("spine") == 1 and not stock.twice() and stock.direct == []

def test_08_on_the_free_credit_every_call_is_direct_and_the_month_pays_nothing(road, seller, monkeypatch, setting):
    setting("COMIC_ON", "FALSE"); setting("COMIC_DRAWER", "cutout"); lane(monkeypatch, "ran"); real_writer(monkeypatch)
    got = CF.write_ahead(NOW); assert got["written"] == 1 and seller.posts == [] and seller.direct
    core.flush_costs(); claude = [r for r in core.store().rows("Cost_Log") if r["provider"] == "anthropic"]
    assert claude and all(r["episode_id"].startswith("CRD-") for r in claude)

def test_08b_an_order_of_the_month_met_on_the_free_credit_is_read_and_nothing_new_is_ordered(stock, monkeypatch, setting):
    one_paper(setting); CF.write_ahead(NOW); lane(monkeypatch, "ran"); CF.write_ahead(NOW + dt.timedelta(hours=1))
    assert len(stock.posts) == 1 and stock.direct == [] and stock.cancels == [], "not answered yet: it waits, the credit does not buy it again"
    stock.answer(); got = CF.write_ahead(NOW + dt.timedelta(hours=2))
    assert got["written"] == 1 and len(stock.posts) == 1 and [d[0] for d in stock.direct].count("spine") == CW.CREDIT_TRIES[0] - 1, "the first plot is read; the credit writes only its two further ones"
    ordered = stock.orders["msgbatch_1"]["requests"][0]["params"]["messages"][-1]["content"]; assert ordered not in [d[2] for d in stock.direct]
    core.flush_costs(); rows = [r for r in core.store().rows("Cost_Log") if r["provider"] == "anthropic"]
    assert [r["episode_id"][:3] for r in rows if r["basis"] == "measured_batch"] == ["SC2"] and all(r["episode_id"].startswith("CRD-") for r in rows if r["basis"] != "measured_batch")

def test_09_the_cell_at_false_gives_the_calls_of_today_word_for_word(seller, tmp_path, setting):
    CW.run(IDEA, "SC1", spent=CF._spent, work=str(tmp_path / "today")); today, gem = list(seller.direct), list(seller.gem)
    seller.direct.clear(); seller.gem.clear(); setting("STORY_HALF_PRICE_ON", "FALSE"); later(tmp_path, ep="SC1")
    assert seller.direct == today and seller.gem == gem and seller.posts == [] and batch_rows() == []

def test_09b_turned_off_with_an_order_out_it_is_still_not_paid_twice(seller, tmp_path, setting):
    visit(tmp_path, seller); setting("STORY_HALF_PRICE_ON", "FALSE"); seller.begun = True; got = later(tmp_path)
    assert got and seller.cancels == ["msgbatch_1"] and "spine" not in [d[0] for d in seller.direct] and not seller.twice()

def test_10_the_three_shot_parts_go_in_one_order(seller, tmp_path):
    got = through(tmp_path, seller); shots = [b for b in seller.posts if "shots" in seller.steps(b)]
    assert [seller.steps(b) for b in shots] == [["shots"] * 3] and len(got["rows"]) > 0 and seller.direct == [] and not seller.twice()
    assert not [f for f in os.listdir(tmp_path / "SC1" / "write") if f.endswith(".order.json")]
    assert all(isinstance(q["params"]["system"], str) for o in seller.orders.values() for q in o["requests"]), "no cache mark on an order"


# ------------------------------------------------------------------ 11 to 16: section 7
def test_11_a_prompt_that_changed_is_not_ordered_again_the_first_order_is_read(seller, tmp_path, monkeypatch):
    views = ["100 views"]; monkeypatch.setattr(CW, "learned", lambda *a: "WHAT OUR FILMS HAVE TAUGHT\n" + views[0])
    visit(tmp_path, seller); views[0] = "900 views"; visit(tmp_path, seller); seller.answer(); visit(tmp_path, seller)
    assert seller.ordered().count("spine") == 1 and not seller.twice() and "100 views" in seller.orders["msgbatch_1"]["requests"][0]["params"]["messages"][-1]["content"]

def test_11b_the_way_back_at_full_price_sends_the_kept_words(seller, tmp_path, monkeypatch):
    views = ["100 views"]; monkeypatch.setattr(CW, "learned", lambda *a: "WHAT OUR FILMS HAVE TAUGHT\n" + views[0])
    visit(tmp_path, seller); views[0] = "900 views"; seller.lapse(); visit(tmp_path, seller)
    assert [d[0] for d in seller.direct] == ["spine"] and "100 views" in seller.direct[0][2]

def test_12_batch_later_inside_best_loses_no_plot_and_asks_nothing_twice(seller, tmp_path):
    got = through(tmp_path, seller, tries=(2, 1)); o = seller.ordered()
    assert got and o.count("spine") == 2 and o.count("choose") == 1 and not seller.twice()
    d = tmp_path / "SC1" / "write"; assert os.path.exists(d / "spine.json") and os.path.exists(d / "spine_2.json") and len(json.load(open(d / "choose_spine.json"))["result"]["reads"]) == 2

def test_13_five_visits_close_no_paper_and_two_stand_side_by_side(stock):
    for n in range(5): CF.write_ahead(NOW + dt.timedelta(hours=n))
    assert all(not r["short_id"] for r, _d in paper()) and list(steps_of().values()).count("ordered") >= 2 and not stock.twice()
    assert all(int(d.get("picked") or 0) == 0 for _r, d in paper()) and stock.cancels == [] and stock.direct == []

def test_14_after_batch_later_the_paper_has_no_out_and_the_film_goes_on(stock, monkeypatch):
    CF.write_ahead(NOW); ((r, d),) = paper(); assert d["step"] == "ordered" and "out" not in d and CF.current() is None and CF.begun(NOW) == 0
    for k in range(9): core.store().update("Stories", "id", f"idea-{k}", {"kind": "gone"})
    monkeypatch.setattr(CF, "room", lambda now: True); assert CF.due(NOW) == "film"
    monkeypatch.setattr(CF, "speak", lambda *a, **k: (_ for _ in ()).throw(SF.Waits("the voices wait")))
    got = CF._film(NOW, True); d = paper()[0][1]; assert got["waits"] == "the voices wait" and not paper()[0][0]["short_id"] and stock.cancels == ["msgbatch_1"] and d.get("out") is None
    assert [x[0] for x in stock.direct][:1] == ["spine"] and not stock.twice()

def test_14b_a_film_due_within_a_day_with_no_finished_paper_is_written_at_full_price(stock, monkeypatch):
    CF.write_ahead(NOW); monkeypatch.setattr(CF, "room", lambda now: True); n = len(stock.posts)
    got = CF.write_ahead(NOW + dt.timedelta(hours=1)); assert got["written"] == 1 and len(stock.posts) == n and stock.cancels == ["msgbatch_1"] and not stock.twice() and len(paper()) == 1

def test_14c_where_the_full_price_does_not_fit_the_order_goes_on_and_the_film_waits(stock, monkeypatch, setting):
    """RULES 33: due within a day, no finished paper, and the full price is over the film's stop: nothing is cancelled or asked direct, the paper stays on order (before: refused for money)."""
    CF.write_ahead(NOW); setting("COMIC_FILM_MAX_INR", "340"); monkeypatch.setattr(CF, "room", lambda now: True)
    got = CF.write_ahead(NOW + dt.timedelta(hours=1)); ((r, d),) = paper()
    assert stock.cancels == [] and stock.direct == [] and d["step"] == "ordered" and not d.get("closed"), (got, d.get("step"), d.get("closed"), stock.cancels)
    for k in range(9): core.store().update("Stories", "id", f"idea-{k}", {"kind": "gone"})
    got = CF._film(NOW + dt.timedelta(hours=2), True); ((r, d),) = paper()
    assert got.get("waits") and stock.cancels == [] and stock.direct == [] and not d.get("closed"), got


def test_14d_the_first_film_after_a_restart_is_ordered_at_half_price_where_the_full_price_does_not_fit(stock, monkeypatch, setting):
    """RULES 33: no paper at all and a film due at once: a painted film's writing at the full price is over the stop, so it is ordered, not refused."""
    setting("COMIC_FILM_MAX_INR", "480")      # 1 Jan 2027: what is kept for the rest of a film is Rs 438 now; the case is a stop between the half price and the full one (the live cell stands far above both)
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE"); monkeypatch.setattr(CF, "room", lambda now: True)      # K37: a painted film is written only from a told story
    CF.write_ahead(NOW); ((r, d),) = paper()
    assert d["step"] == "ordered" and not d.get("closed") and stock.posts and stock.direct == [], (d.get("step"), d.get("closed"), stock.direct[:2])


def test_15_reading_a_kept_order_with_the_stop_nearly_reached_is_not_held(seller, tmp_path):
    visit(tmp_path, seller); seller.answer()
    with pytest.raises(CW.Held, match="money") as x: later(tmp_path, spent=lambda ep: 449.0)
    assert "strangers" in str(x.value) and os.path.exists(tmp_path / "SC1" / "write" / "spine.json") and seller.direct == []

def test_16_the_gemini_read_of_a_choice_is_paid_once_over_three_visits(seller, tmp_path):
    for _ in range(30):
        visit(tmp_path, seller, tries=(2, 1))
        if "choose" in seller.ordered(): break
        seller.answer()
    visit(tmp_path, seller, tries=(2, 1)); visit(tmp_path, seller, tries=(2, 1)); seller.answer(); visit(tmp_path, seller, tries=(2, 1))
    assert [g[0] for g in seller.gem].count("choose") == 1 and seller.ordered().count("choose") == 1

def test_16b_the_strangers_and_readers_of_gemini_are_paid_once(seller, tmp_path):
    through(tmp_path, seller); g = [x[0] for x in seller.gem]; assert g.count("strangers") == 1 and g.count("readers") == 1


# ------------------------------------------------------------------ models alone, the mend, the answer that is gone
def test_ask_batch_later_alone_orders_and_leaves_then_reads_by_the_same_words(seller):
    ask = lambda: M.ask_batch("story_reader", "You are a stranger", "THE SCENES\nx", max_tokens=1000, episode="SC9", later=True, max_wait_min=0)
    with pytest.raises(M.BatchLater) as x: ask()
    assert x.value.batch_id == "msgbatch_1" and not isinstance(x.value, (RuntimeError, CW.Held))
    seller.answer(); assert ask()["rule"] and len(seller.posts) == 1 and seller.direct == []

def test_an_order_whose_file_was_lost_is_still_read_when_somebody_waits(seller, tmp_path):
    visit(tmp_path, seller); os.remove(tmp_path / "SC1" / "write" / "spine.story_writer.0.order.json"); seller.answer()
    visit(tmp_path, seller, urgent=True); assert seller.ordered().count("spine") == 1 and "spine" not in [d[0] for d in seller.direct] and not seller.twice()

def test_a_visit_that_fails_leaves_two_waiting_papers_open(stock, monkeypatch):
    CF.write_ahead(NOW); CF.write_ahead(NOW + dt.timedelta(minutes=1)); stock.answer(); back = SF._back
    monkeypatch.setattr(SF, "_back", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the Drive was away")))
    for n in range(3): CF.write_ahead(NOW + dt.timedelta(hours=n + 1))
    monkeypatch.setattr(SF, "_back", back); assert all(not r["short_id"] for r, _d in paper()) and list(steps_of().values()).count("ordered") == 2
    CF.write_ahead(NOW + dt.timedelta(hours=5)); assert not stock.twice() and all(not r["short_id"] for r, _d in paper())

def test_a_waiting_paper_that_breaks_holds_no_other_up(stock, monkeypatch):
    CF.write_ahead(NOW); CF.write_ahead(NOW + dt.timedelta(minutes=1)); stock.answer(); first = paper()[0][1]["id"]; back = SF._back
    monkeypatch.setattr(SF, "_back", lambda p, *a, **k: (_ for _ in ()).throw(RuntimeError("the Drive was away")) if p["id"] == first else back(p, *a, **k))
    n = len(stock.posts); CF.write_ahead(NOW + dt.timedelta(hours=1)); assert len(stock.posts) == n + 1 and all(not r["short_id"] for r, _d in paper())

def test_an_answer_the_seller_no_longer_keeps_is_not_bought_again(seller, tmp_path, monkeypatch):
    visit(tmp_path, seller); age(30 * 24); get = seller.get
    monkeypatch.setattr(seller, "get", lambda url, **k: Rsp({"type": "error"}, code=404) if "msgbatch_1" in url else get(url, **k))
    with pytest.raises(CW.Held, match="not bought again"): later(tmp_path)
    assert seller.direct == [] and len(seller.posts) == 1

def test_a_mend_of_a_waiting_paper_is_ordered_and_full_price_when_its_film_is_due(stock, monkeypatch, setting):
    stock.auto = True; monkeypatch.setattr(CW, "law", lambda: "A. one"); CF.write_ahead(NOW); assert list(steps_of().values()) == ["ready"]
    stock.auto = False; one_paper(setting); monkeypatch.setattr(CW, "law", lambda: "A. one\nB. two"); n = len(stock.posts)
    CF.write_ahead(NOW + dt.timedelta(hours=1)); d = paper()[0][1]
    assert [stock.steps(b) for b in stock.posts[n:]] == [["laws"]] and d["step"] == "ready" and d["mending"] and stock.direct == []
    CF.write_ahead(NOW + dt.timedelta(hours=2)); assert len(stock.posts) == n + 1
    monkeypatch.setattr(CF, "room", lambda now: True); monkeypatch.setattr(CF, "speak", lambda *a, **k: (_ for _ in ()).throw(SF.Waits("the voices wait")))
    CF._film(NOW + dt.timedelta(days=1), True); d = paper()[0][1]
    assert stock.cancels == [stock.posts[n]] and [x[0] for x in stock.direct] == ["laws"] and not d.get("mending") and not stock.twice()


@pytest.mark.parametrize("when", ["before", "after"])
def test_10b_a_kill_after_the_three_parts_left_never_sends_them_again(seller, tmp_path, monkeypatch, when):
    """The three rows share one number, written in one request: a job killed before or after that write still finds the order for all three."""
    class Killed(BaseException): pass
    for _ in range(30):
        visit(tmp_path, seller)
        if "readers" in seller.ordered(): break
        seller.answer()
    seller.answer(); store = core.store(); write = store.update_many
    def dies(tab, col, changes):
        if tab != "Text_Batches" or len(changes) < 3: return write(tab, col, changes)
        if when == "after": write(tab, col, changes)
        raise Killed()
    monkeypatch.setattr(store, "update_many", dies)
    with pytest.raises(Killed): visit(tmp_path, seller)
    monkeypatch.setattr(store, "update_many", write); assert seller.ordered().count("shots") == 3
    visit(tmp_path, seller); assert seller.ordered().count("shots") == 3, "not answered yet: wait, do not send"
    seller.answer(); assert visit(tmp_path, seller) and seller.ordered().count("shots") == 3 and not seller.twice() and seller.direct == []

def test_a_server_error_on_the_order_is_looked_up_not_taken_for_a_no(seller, tmp_path, monkeypatch):
    post = seller.post
    def error(url, **k):
        post(url, **k); return Rsp({"type": "error"}, code=504)
    monkeypatch.setattr(seller, "post", error); assert visit(tmp_path, seller) is None; monkeypatch.setattr(seller, "post", post)
    seller.answer(); visit(tmp_path, seller); assert seller.ordered().count("spine") == 1 and seller.direct == [] and not seller.twice()


def test_a_film_of_the_stage_orders_its_three_shot_parts_in_one(seller, tmp_path, setting, monkeypatch):
    """The drawer as shipped (stagewrite.shots_step): its rooms are asked directly, its three shot parts go as one order."""
    from tests.test_stagewrite import Planted
    setting("COMIC_DRAWER", "stage")
    seller.w.lines = [json.loads(json.dumps(l).replace('"Tom"', '"Nina"')) for l in seller.w.lines]; reply, step_of = seller.reply, seller.step_of
    def told(system, prompt):
        return "rooms" if "STEP: THE ROOMS" in str(system) else step_of(system, prompt)
    def answer(step, system, prompt):
        if step == "rooms": return {"rooms": [{"place": f"place{i}", "set": "kitchen"} for i in range(11)]}
        if step == "shots": return Planted().shots(str(prompt))
        got = reply(step, system, prompt)
        if step in ("spine", "mend"): [p.update(name=n) for p, n in zip(got["people"], ("hero", "Nina", "grubb"))]
        return got
    monkeypatch.setattr(seller, "step_of", told); monkeypatch.setattr(seller, "reply", answer)
    got = through(tmp_path, seller)
    assert got["drawer"] == "stage" and [seller.steps(b) for b in seller.posts if "shots" in seller.steps(b)][0] == ["shots"] * 3
    assert [d[0] for d in seller.direct] == ["rooms"] and not seller.twice()

def test_the_sweep_of_old_orders_books_one_of_them_at_its_true_cost_once(seller, tmp_path):
    """models._batches_old meets such a row too (the other batch road calls it): its own result by its own name, written over the booked row, read later without a new order."""
    visit(tmp_path, seller); age(25); seller.answer(); M._batches_old(M.AH()); M._batches_old(M.AH())
    (row,), (b,) = books(), batch_rows()
    assert b["state"] == "done" and row["basis"] == "measured_batch" and float(row["inr"]) == pytest.approx(full_inr() * 0.5, abs=0.02)
    visit(tmp_path, seller); assert seller.ordered().count("spine") == 1 and [r["basis"] for r in books()].count("measured_batch") == 1 and not seller.twice()

def test_a_cancel_that_does_not_end_makes_the_film_wait_it_is_not_stopped_and_nothing_is_bought(stock, monkeypatch):
    CF.write_ahead(NOW)
    for k in range(9): core.store().update("Stories", "id", f"idea-{k}", {"kind": "gone"})
    post = stock.post; monkeypatch.setattr(stock, "post", lambda url, **k: Rsp({}) if url.endswith("/cancel") else post(url, **k))      # the seller takes the cancel and does nothing
    monkeypatch.setattr(CF, "room", lambda now: True); got = CF._film(NOW, True)
    ((r, d),) = paper(); assert "waits" in got and not r["short_id"] and d["jobs"] == 0 and "out" not in d and stock.direct == [] and len(stock.posts) == 1

def test_with_the_months_money_door_shut_an_answer_is_read_and_nothing_is_bought(stock, monkeypatch, setting):
    one_paper(setting); CF.write_ahead(NOW); stock.answer(); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "no room")); gem = len(stock.gem)
    CF.write_ahead(NOW + dt.timedelta(hours=1)); ((r, d),) = paper()
    assert d["step"] == "ordered" and not r["short_id"] and len(stock.posts) == 1 and stock.direct == [] and len(stock.gem) == gem and [b["state"] for b in batch_rows()] == ["done"]
    assert not CF.ahead_due(NOW)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); CF.write_ahead(NOW + dt.timedelta(hours=2)); assert stock.ordered() == ["spine", "strangers"] and not stock.twice()
