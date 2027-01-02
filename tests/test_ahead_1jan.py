"""THE LINE AHEAD (1 Jan 2027): while one long film moves, the next two get their voice and their directing, by the film's own code and on their own books; the day's money line leaves room for them; four fixed evenings a week. Offline, fake sellers."""
import datetime as dt, json, os
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, digests as DIG, facts as F, flowplan as FP, governor as G, manage as MG, paintalive as PA, paintfilm as PF, setfilm as SF, setplan as SPL, shorts2 as SH, storyshort as ST, telling as TL
from tests.test_k23_month_money import ON
from tests.test_longmoney_26dec import T, at, pay
from tests.test_flowplan_30dec import answer, film as flowing

NOW = T("2027-01-12 06:00"); D, H = dt.timedelta(days=1), dt.timedelta(hours=1)
VOICE, DIRECT = 70.0, 40.0


def rows(): return {r["id"]: (r, json.loads(r["json"])) for r in ST.rows(CF.PAPER)}
def step(fid): return rows()[fid][1]["step"]
def paper(fid, step="ready", world="", state="", when=NOW - 5 * D, **more):
    d = {"id": fid, "idea": f"idea-{fid}", "title": f"Film {fid}", "step": step, "jobs": 0, "rounds": 0, "plan": {"title": fid, "world": world}, "told_by": TL.mark(), "law": CW.law_marks(), "own_mend": True, **more}
    core.store().append(ST.TAB, [{"ts": core.iso(when), "kind": CF.PAPER, "id": fid, "short_id": state, "json": json.dumps(d)}]); return d
def wants(now): return CF._line_next(now) is not None      # a film that is due at once goes first (line_due)
def books(fid): return round(sum(float(r["inr"]) for r in core.store().rows("Cost_Log") if str(r.get("episode_id")).split("|")[0] == fid), 1)


@pytest.fixture
def month(setting, monkeypatch, tmp_path):
    for k, v in (*ON, ("PAINTED_ON", "TRUE"), ("PAINT_FLOW_ON", "TRUE"), ("TELLING_ON", "TRUE"), ("TELL_KINDS_ON", "TRUE"), ("COMIC_FILM_MAX_INR", "1500"), ("COMIC_KEEP_INR", "700"), ("COMIC_FILMS_MONTH", "16"), ("COMIC_WEEK_FIRST", "4"), ("COMIC_WEEK_THEN", "4")): setting(k, v)
    now = [NOW]; at(monkeypatch, now); monkeypatch.setattr(CF, "WORK", str(tmp_path / "work")); core._base["v"] = None
    monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(PA, "month_inr", lambda n: 0.0); monkeypatch.setattr(PA, "stop_holds", lambda n, price: True); monkeypatch.setattr(PA, "affordable", lambda: True)
    return now


@pytest.fixture
def real(month, tmp_path, monkeypatch, setting):
    """One waiting paper whose voice, directing and pictures the REAL make() makes; the sellers alone are fakes. .seen = what current() said while they worked."""
    asked = []
    def ask(role, prompt, step="", **k):
        asked.append(step); W.seen.append((CF.current() or {}).get("id")); W.steps.append(globals()["step"]("FLOWFILM")); core.cost("directing", "anthropic", 1, DIRECT / 117.9, "FLOWFILM")
        if W.stop.get("ask"): raise W.stop["ask"]
        return answer(prompt)
    W = type("W", (), {"asked": asked, "seen": [], "steps": [], "spoken": 0, "stop": {}})
    p, script, v, wd, W.bought = flowing(tmp_path, monkeypatch, setting, ask); at(monkeypatch, month); setting("COMIC_FILM_MAX_INR", "1500")
    monkeypatch.setattr(CF, "_whole_look", lambda *a: None); monkeypatch.setattr(CF, "_length", lambda *a: None)
    def speak(p, lines, wd, *a, **k):
        W.seen.append((CF.current() or {}).get("id")); W.spoken += 1; CF._sent(p, "voice0"); W.steps.append(step("FLOWFILM")); core.cost("voice", "fal", 1, VOICE / 117.9, p["id"])
        if W.stop.get("voice"): raise W.stop["voice"]
        open(os.path.join(wd, "voice.wav"), "wb").write(b"x"); CF._back_in(p); return json.loads(json.dumps(v))
    monkeypatch.setattr(CF, "speak", speak)
    for n in ("write", "voice"): SPL._row(SF.MADE, f"FLOWFILM|{n}", short_id="")
    work = os.path.join(CF.WORK, "FLOWFILM"); os.makedirs(work, exist_ok=True); json.dump(script, open(os.path.join(work, "script.json"), "w")); SF._store(p, "script", work, ["script.json"])
    p.update(step="ready", told_by=TL.mark(), plan=dict(p["plan"], world="sea")); CF._keep(p, NOW - 5 * D); W.wd = work
    return W


# ------------------------------------------------------------------ 1. the voice and the directing of a film whose turn is next
def test_the_next_film_is_spoken_and_directed_while_one_moves_and_pays_on_its_own_books(real, month):
    paper("SC1", "scenes", world="war", begun=core.iso(NOW - H), after=core.iso(NOW + 5 * H)); pay("SC1", 400, NOW - H)
    assert CF.line_due(NOW); got = CF.line_ahead(NOW); assert got["ok"] and got["step"] == "directed" == step("FLOWFILM"), got
    assert set(real.seen) == {"SC1"} and CF.current()["id"] == "SC1" and set(real.steps) <= {"lined", "voiced"}      # never two films in the making, not even for a moment
    assert books("FLOWFILM") == VOICE + DIRECT and books("SC1") == 400 and real.bought == []      # no picture is painted ahead
    assert not CF.line_due(NOW) and CF.line_ahead(NOW)["skipped"]

def test_at_its_turn_it_is_begun_and_nothing_of_it_is_bought_a_second_time(real, month):
    assert CF.line_ahead(NOW)["ok"]; asked = list(real.asked); p = CF.begin(NOW + D)
    assert p["id"] == "FLOWFILM" and p["begun"] == core.iso(NOW + D) and p["step"] == "voice" and CF.current()["id"] == "FLOWFILM"
    script = json.load(open(os.path.join(real.wd, "script.json"))); v = json.load(open(os.path.join(real.wd, "voice.json")))
    PF.prepare(p, script, v, real.wd); assert real.spoken == 1 and real.asked == asked and real.bought and FP.of(script)["scenes"]

def test_painted_ahead_is_there_and_off(real, setting):
    assert core.S("COMIC_PAINT_AHEAD_ON", bool) is False; CF.line_ahead(NOW); assert not real.bought and not wants(NOW)
    setting("COMIC_PAINT_AHEAD_ON", "TRUE"); assert wants(NOW) and CF.line_ahead(NOW)["ok"]
    assert step("FLOWFILM") == "painted" and real.bought and real.spoken == 1 and CF.current() is None

@pytest.mark.parametrize("where", ["voice", "ask"])
def test_a_job_killed_in_it_leaves_no_second_film_in_the_making_and_pays_at_most_once_more(real, where):
    class Killed(BaseException): pass
    real.stop[where] = Killed()
    with pytest.raises(Killed): CF.line_ahead(NOW)
    assert CF.current() is None and step("FLOWFILM") in CF.LINE_STEPS and not CF._LINED
    real.stop.clear(); assert CF.line_ahead(NOW + 3 * H)["ok"] and real.spoken == (2 if where == "voice" else 1)

def test_a_seller_that_is_away_makes_it_wait_and_its_turn_comes_all_the_same(real):
    real.stop["voice"] = CF.Waits("the voice seller did not answer"); assert not CF.line_ahead(NOW)["ok"]
    assert step("FLOWFILM") == "lined" and not wants(NOW + H) and wants(NOW + 4 * H) and CF.begin(NOW + H)["id"] == "FLOWFILM"

def test_what_ends_a_film_ends_it_ahead_of_its_turn_and_begins_nothing_beside_the_one_that_moves(real):
    paper("SC1", "scenes", begun=core.iso(NOW - H), after=core.iso(NOW + 5 * H)); paper("SC2")
    real.stop["voice"] = CF.GiveWay("its voices make it 20 s long"); assert not CF.line_ahead(NOW)["ok"]
    assert rows()["FLOWFILM"][0]["short_id"].startswith("gaveway") and CF.current()["id"] == "SC1" and step("SC2") == "ready"

def test_a_film_too_dear_or_a_fault_of_ours_is_left_for_its_own_turn(real):
    real.stop["voice"] = CF.Held("money: Rs 9 are spent"); CF.line_ahead(NOW); d = rows()["FLOWFILM"][1]
    assert d["line_no"].startswith("Held") and not rows()["FLOWFILM"][0]["short_id"] and not wants(NOW + 2 * D) and "line_no" not in CF.begin(NOW + D)

def test_a_film_that_is_not_painted_is_never_made_ahead_past_its_voice(real, monkeypatch):
    monkeypatch.setattr(PF, "wanted", lambda *a: False); CF.line_ahead(NOW); assert step("FLOWFILM") == "voiced" and not real.asked and not real.bought and not wants(NOW + D)


# ------------------------------------------------------------------ 2. who stands in the line, and when nothing is made ahead
@pytest.fixture
def quick(month, monkeypatch):
    """The making is a stand-in: each part books its rupees."""
    def make(p, wd, now, have=None):
        for part, inr, who in (("voiced", VOICE, "fal"), ("directed", DIRECT, "anthropic")):
            if CF.LINE_STEPS.index(CF._LINED[p["id"]][0]) < CF.LINE_STEPS.index(part): pay(p["id"], inr, now, provider=who, item="tts"); CF._enough(p, part)
        raise AssertionError("it went on")
    monkeypatch.setattr(CF, "make", make); return month

def line(now=NOW, most=9):
    for _ in range(most):
        if not CF.line_ahead(now).get("ok"): break
    return [d["id"] for d in CF._line()]

def test_two_stand_in_the_line_five_while_a_free_credit_is_open_none_when_the_cell_says_so(quick, setting, monkeypatch):
    for k in range(8): paper(f"P{k}", when=NOW - 5 * D + k * H)
    setting("COMIC_LINE_NEXT", "0"); setting("COMIC_LINE_CREDIT", "5")      # (ships 25) this month's line alone: the next month's first films, which a free credit puts behind it, have their own tests
    setting("COMIC_LINE", "0"); assert line() == []; setting("COMIC_LINE", "2"); assert line() == ["P0", "P1"]
    from whatifs.org import finance as FIN
    monkeypatch.setattr(FIN, "wide_open", lambda *a: True); assert line() == ["P0", "P1", "P2", "P3", "P4"] and all(step(f"P{k}") == "directed" for k in range(5))

def test_films_of_one_world_never_follow_each_other(quick):
    paper("SC1", "scenes", world="sea", begun=core.iso(NOW - H), after=core.iso(NOW + 5 * H))
    for k, w in enumerate(("sea", "sea", "moon", "war")): paper(f"P{k}", world=w, when=NOW - 5 * D + k * H)
    assert line() == ["P2", "P3"]

def test_with_only_its_own_world_waiting_nothing_is_made_ahead_and_without_a_line_the_other_world_is_begun_first(quick, setting):
    paper("SC1", "check", world="sea", state="made: SC1", begun=core.iso(NOW - D)); paper("P0", world="sea"); assert line() == []
    setting("COMIC_LINE", "0"); paper("P1", world="war", when=NOW - 4 * D); assert CF.begin(NOW)["id"] == "P1"

def test_a_lost_film_does_not_bring_two_of_one_world_together(quick):
    paper("SC1", "check", world="moon", state="made: SC1", begun=core.iso(NOW - D)); paper("P0", "directed", world="moon", lined="1"); paper("P1", "directed", world="war", lined="2")
    assert CF.begin(NOW)["id"] == "P1"; CF._close(CF.current(), "made: P1", NOW + H); assert CF.begin(NOW + 2 * H)["id"] == "P0"

@pytest.mark.parametrize("why", ["paused", "over the line", "owed", "off", "channel", "stage road", "short month"])
def test_nothing_is_made_ahead(quick, setting, monkeypatch, why):
    paper("SC1", "scenes", begun=core.iso(NOW - H), after=core.iso(NOW + 5 * H)); paper("P0"); assert CF.line_due(NOW)
    if why == "paused": monkeypatch.setattr(MG, "paused", lambda: True)
    if why == "over the line": monkeypatch.setattr(F, "held", lambda now: True)
    if why == "owed": monkeypatch.setattr(CF, "_owed", lambda: ({"id": "i"}, {"kept": "x"}))
    if why == "off": setting("COMIC_ON", "FALSE")
    if why == "channel": setting("CHANNEL_SHUT_AT", "2027-01-01")
    if why == "stage road": setting("PAINTED_ON", "FALSE")
    if why == "short month": monkeypatch.setattr(G, "films_now", lambda now=None: 0)
    assert not CF.line_due(NOW) and CF.line_ahead(NOW)["ok"] is False and books("P0") == 0

def test_no_more_is_made_ahead_than_the_month_carries_beside_the_film_that_moves(quick, monkeypatch):
    paper("SC1", "scenes", begun=core.iso(NOW - H), after=core.iso(NOW + 5 * H)); paper("P0"); paper("P1"); monkeypatch.setattr(G, "films_now", lambda now=None: 2); assert line() == ["P0"]

def test_the_film_in_the_making_is_never_kept_waiting(quick):
    p = paper("SC1", "scenes", begun=core.iso(NOW - H), after=core.iso(NOW + 2 * H)); paper("P0"); assert CF.line_due(NOW)
    for after in (core.iso(NOW + H), core.iso(NOW - H), ""): CF._keep(dict(p, after=after), NOW); assert not CF.line_due(NOW), after

def test_the_job_of_a_resting_film_uses_its_last_minutes_for_the_line(quick, monkeypatch):
    paper("SC1", "scenes", begun=core.iso(NOW - H)); paper("P0"); left = [20.0]; monkeypatch.setattr(SH, "time_left_min", lambda: left[0])
    monkeypatch.setattr(CF, "_film", lambda now, private: {"ok": False, "waits": "its views do not move yet"}); CF.run(NOW); assert step("P0") == "ready"
    left[0] = 60.0; CF.run(NOW); assert step("P0") == "directed"
    monkeypatch.setattr(CF, "due", lambda *a: ""); paper("P1"); assert SF.due(NOW) != "line"      # SC1 is due at once

def test_it_has_a_job_of_its_own_after_everything_else(quick, setting, monkeypatch):
    setting("COMIC_OPEN_MOST", "1")      # with two in the making a directed film of the line is begun beside the resting one
    from whatifs import makingof as MK, scenecut as SC
    paper("SC1", "scenes", begun=core.iso(NOW - H), after=core.iso(NOW + 5 * H)); paper("P0"); monkeypatch.setattr(MK, "due", lambda now: False); short = [True]; monkeypatch.setattr(SC, "due", lambda now: short[0]); monkeypatch.setattr(SC, "hurried", lambda now: False)
    assert SF.due(NOW) == "scene"; short[0] = False; assert SF.due(NOW) == "line" and SF.run(NOW)["did"] == "line" and step("P0") == "directed" and SF.due(NOW) == ""

def test_the_writer_leaves_a_film_of_the_line_alone_and_the_stock_counts_it(quick, setting):
    for k in range(3): paper(f"P{k}", when=NOW - 5 * D + k * H, own_mend=False, law="")
    paper("L0", "directed", lined="1", told_by="an older law"); assert [d["id"] for d in CF._ready()] == ["P0", "P1", "P2"] and CF.old_paper(CF._line()[0]) == ""
    setting("COMIC_STOCK", "4"); setting("COMIC_STOCK_CREDIT", "4"); assert CF._no_paper(NOW) == "the stock is full" and not CF._film_due_next(CF._ready()[0], NOW)
    assert [x[0] for x in CF.coming()][:2] == ["L0", "P0"]


# ------------------------------------------------------------------ 3. what is bought ahead counts for its own film
def test_what_a_film_has_paid_ahead_is_not_asked_of_the_month_a_second_time(quick):
    for k in range(2): paper(f"P{k}", when=NOW - 5 * D + k * H); pay(f"P{k}", min(700, G.story_inr()), NOW - 20 * D)      # each paper's story stands on its own books
    pay("", 13250 - 5 * 700 - 400 - G.film_short_inr() * 5, NOW); core._base["v"] = None; before, keep = G.films_carried(NOW, 9), G.long_keep_inr(5)
    line(); core._base["v"] = None; assert G.films_carried(NOW, 9) == before and G.long_keep_inr(5) == pytest.approx(keep - 2 * (VOICE + DIRECT))
    assert G.long_keep_inr(1) == pytest.approx(700 - VOICE - DIRECT - min(700, G.story_inr())) and G.long_keep_inr(0) == 0

def test_its_voice_at_fal_counts_for_it_in_the_purse_too(quick, monkeypatch, setting):
    left = [10.0]; monkeypatch.setattr(G, "purse_left", lambda now=None: left[0]); monkeypatch.setattr(G, "fal_film_usd", lambda: (1.0, 0.5))
    assert G.purse_films(NOW) == 9; paper("P0", "directed", lined="1"); paper("P1", "directed", lined="2")
    for f in ("P0", "P1"): core.store().append("Cost_Log", [{"ts": core.iso(NOW), "episode_id": f, "item": "tts", "provider": "fal", "usd": 1.0, "inr": 117.9, "basis": "logged"}]); left[0] -= 1.0
    core._base["v"] = None; assert G.purse_films(NOW) == 9 and G._begun_fal(1) == pytest.approx(1.0) and G._begun_fal(9) == pytest.approx(2.0)

def test_the_days_line_is_the_days_money_and_two_films_and_never_more_than_the_month(month, setting):
    setting("COMIC_ON", "TRUE"); T10 = T("2027-01-10 06:00"); cap = G.cap_inr(); assert F._line(T10) == pytest.approx(cap * 10 / 31 + 2 * G.long_price()) and F._line(T("2027-01-31 06:00")) == cap
    setting("FACTS_OVER", "2027-01"); month[0] = T10; pay("", 5600, T10); assert not F.held(T10)      # Rs 5,560 shut the door on this day before
    pay("", 13250 - 5600, T10); assert F.held(T10) and not CF.room(T10)      # the month's own end stands as it was


# ------------------------------------------------------------------ 4. four evenings a week
def test_the_first_films_evening_and_the_count_of_films_do_not_ask_each_other_for_ever(month, setting, monkeypatch):
    """The evening counts the films still to come, the count asks a film's price, and before the first film is made the price asks for its evening again."""
    setting("PICTURE_HALF_PRICE_ON", "TRUE"); setting("COMIC_KEEP_INR", "0"); asked = []; own = G.films_now; monkeypatch.setattr(G, "films_now", lambda now=None: asked.append(1) or own(now)); monkeypatch.setattr(MG, "_learned_hour", lambda: None)
    assert CF.publish_slot(NOW, "ONE") and len(asked) == 1 and FP.usual_inr() > 0 and len(asked) <= 2 and not CF._COUNTING

def evenings(monkeypatch, start, weeks=4):
    took = []; monkeypatch.setattr(MG, "_learned_hour", lambda: None)
    for k in range(weeks * 4):
        at_ = core.parse_iso(CF.publish_slot(start + k // 4 * 7 * D, f"F{k}")); took.append(at_); core.store().append("Specials", [{"id": f"F{k}", "kind": "setfilm", "format": "comic", "ts": core.iso(at_), "yt_id": f"v{k}", "status": "POSTED"}])
    return [t.astimezone(MG.ET) for t in took]

def test_february_has_sixteen_evenings_on_four_fixed_days(month, monkeypatch):
    got = evenings(monkeypatch, T("2027-02-01 00:30")); assert [f"{t:%a}" for t in got] == ["Tue", "Thu", "Sat", "Sun"] * 4 and all(t.month == 2 for t in got) and len({t.date() for t in got}) == 16
    assert {f"{t:%H}" for t in got} <= {"08", "09", "10", "11"}, [f"{t:%a %d %H:%M}" for t in got]

def test_before_the_day_and_above_the_pace_and_without_the_cell_any_day_counts(month, setting, monkeypatch):
    may = CF._fixed_days(4); assert may(dt.date(2027, 1, 25)) and not may(dt.date(2027, 2, 1)) and may(dt.date(2027, 2, 2)); assert CF._fixed_days(5)(dt.date(2027, 2, 1)) and not CF._fixed_days(3)(dt.date(2027, 2, 1))
    for v in ("", "Tue,Thu", "2027-02-01", "rubbish Mon"): setting("COMIC_DAYS", v); assert CF._fixed_days(4)(dt.date(2027, 2, 1)), v


# ------------------------------------------------------------------ 5. a film begun under the update before
from tests.test_comicfilm import bought_drawings, road      # noqa: E402,F401  fixtures

def test_a_half_made_film_of_the_update_before_is_finished_and_then_the_line_goes_on(road, setting, monkeypatch):
    from tests.test_comicfilm import NOW as N0
    left = iter([90, 90, 90, 5]); monkeypatch.setattr(SH, "time_left_min", lambda: next(left, 90)); a = CF.run(N0); assert a["waits"].endswith("goes on from here")
    half = rows()[a["id"]][1]; assert half["step"] in ("voice", "pictures", "scenes") and not {"lined", "line_no"} & set(half)      # as the older code leaves it
    paper("L0", "directed", lined="1", when=N0); b = CF.run(N0); assert b["ok"] and b["id"] == a["id"] and [c[0] for c in road.calls].count("script") == 1 and road.up
    assert step("L0") == "directed" and CF.due(N0) == "film" and CF.begin(N0)["id"] == "L0"
