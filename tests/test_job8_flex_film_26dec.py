"""JOB 68 part 2 (26 Dec 2026): long comic films use the half-price look road, story reads stay normal, one film's
waits stop at 15 minutes, and the bill of one long film at FALSE and TRUE is shown beside estimates that never move.
A scripted stand-in for Google (tests/duet_outage_kit.py); no keys, no network."""
import time_machine
import threading, time
import pytest
from whatifs import core, models as M, governor as G, filmjudge as FJ, comiccheck as CC, stagefilm as SF
from whatifs import stagefilm, comicwrite as CW, setjudge as SJ, shorts2 as SH, costguard as CG
from tests import duet_outage_kit as K


def _answer(tier):
    return {"candidates": [{"content": {"parts": [{"text": '{"ok": 1, "broken": [], "opening_act": "yes", "same_figure": "yes", "explaining": "yes", '
                                                       '"captions_ok": "yes", "look_ok": "yes", "ends_clean": "yes", "design_changes": "no", "score": 8, '
                                                       '"why": "ok", "better": "first", "about": "a film", "leave": [], "lost": []}'}]},
                            "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 200, "serviceTier": tier}}


@pytest.fixture
def google(monkeypatch, tmp_path):
    K.real(monkeypatch, M, FJ)
    known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash")}
    monkeypatch.setattr(M, "_models", dict(known)); monkeypatch.setattr(M, "discover_models", lambda **k: dict(known))
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setenv("GEMINI_KEY", "k-test"); monkeypatch.setenv("ANTHROPIC_KEY", "k-test")
    core.set_setting("BATCH_ON", "FALSE"); core.set_setting("FLEX_LOOKS_ON", "TRUE")
    K.waits(monkeypatch)
    M._REFUSED.clear(); M._CUR.task = ""; M._CALL.task = ""; M._CALL.last = {}
    calls = []
    def net(method, url, kw):
        body = dict(kw.get("json") or {}); calls.append(body)
        return K.Resp(200, _answer("flex" if body.get("serviceTier") == "flex" else "standard"))
    K.install(monkeypatch, net)
    page = tmp_path / "page.jpg"; film = tmp_path / "film.mp4"
    page.write_bytes(b"page"); film.write_bytes(b"film")
    yield {"calls": calls, "page": str(page), "film": str(film), "tmp": tmp_path}
    M._CUR.task = ""; M._CALL.task = ""


def _looks(g, fid):
    """Every look a long comic film asks of pictures or film: the check's page and whole film, the stage's pieces and
    blunt look, the stranger, and the film judge's film, design and pair looks."""
    from whatifs import setjudge
    CC._see(g["page"], CC.STILLS_Q, fid)
    CC._watch(g["film"], CC.WATCH_Q, 120, fid)
    SF._ask(fid)("You see the pieces.", "What is there?", [("image/png", "AAAA")])
    SF.blunt(g["film"], fid, str(g["tmp"]))
    with pytest.MonkeyPatch.context() as mp:      # put back afterwards: left standing it broke the judge's own tests later in the same run (29 Dec 2026)
        mp.setattr(setjudge, "copy_of", lambda clips, out: str(g["film"]))
        CC.stranger(g["film"], fid, 120)
    FJ.look(g["film"], seconds=120, episode=fid)
    FJ.design_look(g["film"], seconds=120, episode=fid)
    FJ.pair_look(g["film"], g["film"], episode=fid)


def test_long_comic_film_looks_are_flexible_and_story_reads_stay_normal(google, monkeypatch):
    monkeypatch.setattr(SH, "time_left_min", lambda: None)
    before = len(google["calls"]); _looks(google, "SCLONG")
    look_calls = google["calls"][before:]
    assert len(look_calls) == 8 and all(b.get("serviceTier") == "flex" for b in look_calls)
    before = len(google["calls"]); CW._door("gem_pro", "Read this story.", episode="SCLONG")
    assert len(google["calls"]) == before + 1 and google["calls"][-1].get("serviceTier") != "flex"
    monkeypatch.setitem(M.CHAINS, "sonnet", [("g", "gem_pro")])
    before = len(google["calls"]); CW._door("story_reader", "Read this story again.", episode="SCLONG")
    assert len(google["calls"]) == before + 1 and google["calls"][-1].get("serviceTier") != "flex"
    core.store().append("Episodes", [{"episode_id": "SCNEAR", "slot_et": core.iso(core.now_utc())}])
    before = len(google["calls"]); CC._see(google["page"], CC.STILLS_Q, "SCNEAR")
    assert google["calls"][-1].get("serviceTier") != "flex"      # its hour is here: normal price


def test_a_long_films_waits_together_take_at_most_15_minutes(monkeypatch, tmp_path):
    K.real(monkeypatch, M, FJ)
    known = {r: "m-" + r for r in ("opus", "sonnet", "fable", "haiku", "gem_pro", "gem_flash")}
    monkeypatch.setattr(M, "_models", dict(known)); monkeypatch.setattr(M, "discover_models", lambda **k: dict(known))
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setenv("GEMINI_KEY", "k-test"); core.set_setting("FLEX_LOOKS_ON", "TRUE")
    monkeypatch.setattr(SH, "time_left_min", lambda: None)
    sleep = time.sleep; c = {"t": 0.0, "waits": [], "pend": [], "seen": []}
    monkeypatch.setattr(M, "_flex_now", lambda: c["t"])
    def net(method, url, kw):
        b = dict(kw.get("json") or {}); c["seen"].append(b)
        if b.get("serviceTier") == "flex":
            ev = threading.Event(); c["pend"].append(ev); ev.wait(10); return K.Resp(200, _answer("flex"))
        return K.Resp(200, _answer("standard"))
    K.install(monkeypatch, net)
    def join(t, wait):
        n = len(c["pend"]); end = time.monotonic() + 5
        while len(c["pend"]) == n and t.is_alive() and time.monotonic() < end: sleep(0.005)
        if 8 * 60 <= wait: c["t"] += 8 * 60; c["waits"].append(8 * 60); c["pend"][-1].set(); t.join(5)
        else: c["t"] += wait; c["waits"].append(wait)
    monkeypatch.setattr(M, "_flex_join", join)
    film = tmp_path / "film.mp4"; film.write_bytes(b"film")
    M._REFUSED.clear()
    for k in range(3):
        CC._watch(str(film), CC.WATCH_Q + f" {k}", 120, "SCWAIT")
    assert sum(c["waits"]) == M.FLEX_FILM_S == 15 * 60
    assert [b.get("serviceTier") for b in c["seen"]] == ["flex", "flex", None]
    for ev in c["pend"]: ev.set()


def _figures():
    from whatifs import comicfilm as CF
    p = {"id": "SCFIG", "plan": {}, "flags": {}, "seconds": 600.0, "pictures_left": 8, "rounds": 0}
    return {"plan": CF.plan_inr(), "plan600": CF.plan_inr(600.0), "rest": CF.rest_inr(p, ""), "rest_check": CF.rest_inr(dict(p, verdict=1), "check"),
            "stop": CF.stop(p, ""), "price": CF.price_inr(p), "look": CF.look_inr(600.0), "look_most": CF.look_inr(600.0, most=True),
            "stills": CC.stills_inr(), "watch": CC.watch_inr(600.0), "worst": FJ._worst_inr(600.0), "long": CG.total(CG.lines("long"))}


@pytest.mark.parametrize("day", ["2026-12-31T08:00:00Z", "2027-01-01T08:00:00Z"])      # Google's prices step on 1 January 2027
def test_the_bill_of_one_long_film_false_and_true_beside_figures_that_never_move(google, day):
    with time_machine.travel(day, tick=True): _bill_both_ways(google)


def _bill_both_ways(google):
    figures = {}
    bill = {}
    for cell in ("FALSE", "TRUE"):
        core.set_setting("FLEX_LOOKS_ON", cell); figures[cell] = _figures()
        M._REFUSED.clear(); M._CUR.task = ""; M._CALL.task = ""
        core.flush_costs(); n = len(core.store().rows("Cost_Log")); before = len(google["calls"])
        _looks(google, "SCBILL")
        core.flush_costs(); bill[cell] = [r for r in core.store().rows("Cost_Log")[n:] if str(r.get("episode_id") or "") == "SCBILL"]
        assert len(google["calls"]) - before == 8 and len(bill[cell]) == 8      # one request and one row a look
    gates = ("stop", "look_most", "stills", "watch", "worst")      # what a gate asks stays at the full price: a look may still be asked at the normal one
    assert {k: figures["TRUE"][k] for k in gates} == {k: figures["FALSE"][k] for k in gates}
    assert 0 < figures["TRUE"]["look"] < figures["FALSE"]["look"] and figures["TRUE"]["rest"] < figures["FALSE"]["rest"]      # 1 Jan 2027 (92be4deb, models.look_share): a plan reckons what a look usually costs
    assert {r["basis"] for r in bill["FALSE"]} == {"measured"} and {r["basis"] for r in bill["TRUE"]} == {"measured_flex"}
    for f, t in zip(bill["FALSE"], bill["TRUE"]):
        assert abs(float(t["inr"]) - float(f["inr"]) * M.FLEX_DISCOUNT) <= 0.0051      # the made-up seller's bill: half price a row, to the paisa (the row is half the unrounded price: 0.351 -> 0.18, not half of 0.35)
    full = sum(float(r["inr"]) for r in bill["FALSE"]); half = sum(float(r["inr"]) for r in bill["TRUE"])
    assert full > half > 0
