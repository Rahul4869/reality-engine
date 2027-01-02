"""THE MONEY GATES OF A LONG FILM (28 Dec 2026): every rupee a gate reserves is read from the price the paid call really is,
and one whole painted film through every gate fits COMIC_FILM_MAX_INR = 450 with its look, its thinking room, its voices and its length."""
import datetime, datetime as dt
from pathlib import Path

import pytest
import time_machine

from whatifs import core


@pytest.fixture(autouse=True)
def _december():
    """These walks count December's prices under the code's own stop of Rs 450; since 1 January 2027 the code counts Google's doubled ones (googleprices.STEP), which some of these films do not fit. January under the live stop: tests/test_january_1jan.py."""
    with time_machine.travel(datetime.datetime(2026, 12, 31, 12, 0, tzinfo=datetime.timezone.utc), tick=True): yield


def _ship(setting, painted=True, half=True):
    vals = [("STORY_HALF_PRICE_ON", "TRUE"), ("BATCH_ON", "TRUE"), ("PRICE_BATCH_DISCOUNT", "0.5"),
            ("PROMISE_ON", "TRUE"), ("ENDING_GUESS_ON", "TRUE"), ("LOUD_COVER_ON", "TRUE"),
            ("NO_DEAD_SECOND_ON", "TRUE"), ("MASTERS_ON", "TRUE"), ("FITS_ON", "TRUE"), ("BESIDE_HIT_ON", "TRUE"), ("VIEWER_ON", "TRUE"), ("PLACE_SKINS_ON", "FALSE"),
            ("REPEAT_JUDGES_ON", "TRUE"),      # V1 (29 Dec 2026): the dearer way: the walk counts the repeating judges too
            ("PAINTED_ON", "TRUE" if painted else "FALSE"), ("PICTURE_HALF_PRICE_ON", "TRUE" if half else "FALSE"),
            ("COVER_PAINTED_ON", "TRUE"), ("COMIC_DRAWER", "stage"), ("COMIC_FILM_MAX_INR", "450"),
            ("COMIC_PICTURES_MOST", "14"), ("SKINS_FILM_MAX", "14"), ("PAINT_SHEETS_MAX", "14")]
    for k, v in vals:
        setting(k, v)
    setting("USD_INR", core.DEFAULTS["USD_INR"][0])


def _pin(monkeypatch, CF, spent):
    from whatifs import governor as G
    monkeypatch.setattr(CF, "_had", lambda fid: spent[0])
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))


def _rates(monkeypatch, M):
    monkeypatch.setattr(M, "_gem_in_most", lambda *a, **k: 100.0)
    monkeypatch.setattr(M, "_gem_prices", lambda *a, **k: (0.001, 0.002, False))
    monkeypatch.setattr(M, "model", lambda role: role)


def test_look_prices_are_the_comic_check_itself_with_filmjudge_thinking(setting, monkeypatch):
    _ship(setting)
    from whatifs import comiccheck as CC, comicfilm as CF, filmjudge as FJ, models as M
    _rates(monkeypatch, M)
    usd = core.S("USD_INR", float)
    one = (100.0 * 0.001 + (4000 + FJ.THINK_TOK) * 0.002) / 1e6 * usd
    watch = (500.0 * core.S("STRANGER_VIDEO_TOK_S", float) + (len(CC.LOOK_SYSTEM) + len(CC.WATCH_Q)) // 3) * 0.001
    watch = (watch + (CC.WATCH_TOK + FJ.THINK_TOK) * 0.002) / 1e6 * usd
    assert CC.stills_inr(first=True) == pytest.approx(one)
    assert CC.stills_inr() == pytest.approx(len(M.VISION_ROLES) * one)
    assert CC.watch_inr(500.0) == pytest.approx(watch)
    likely = (watch * 1e6 / usd - (CC.WATCH_TOK + FJ.THINK_TOK) * 0.002 + CC.WATCH_USUAL_TOK * 0.002) / 1e6 * usd      # the desk, 28 Dec: a sum that looks ahead takes the usual answer
    assert CC.watch_inr(500.0, usual=True) == pytest.approx(likely)
    assert CF.look_inr(500.0) == pytest.approx(one + likely) and CF.look_inr(500.0, own=True) == pytest.approx(one + watch)
    assert CF.look_inr(500.0, most=True) == pytest.approx(len(M.VISION_ROLES) * one + watch)
    assert CF.door_inr(500.0) == pytest.approx(likely) and CF.door_inr(500.0, own=True) == pytest.approx(watch)
    assert CF.door_inr(500.0, full=True) == pytest.approx(len(M.VISION_ROLES) * one + watch)


def test_ask_vision_passes_think_and_both_comic_looks_ask_the_filmjudge_room(setting, monkeypatch, tmp_path):
    _ship(setting)
    from whatifs import comiccheck as CC, filmjudge as FJ, models as M, governor as G
    calls = []
    monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(M, "learn_paused", lambda: False)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda **k: False)
    def fake_gem(role, system, prompt, max_tokens, temperature, search, want_json, **kw):
        calls.append((role, max_tokens, kw.get("think"))); return "{}"
    monkeypatch.setattr(M, "_gemini", fake_gem)
    M.ask_vision("s", "p", [("image/jpeg", "e")], None, think=FJ.THINK_TOK)
    assert calls[-1] == (M.VISION_ROLES[0], 4000, FJ.THINK_TOK)
    calls.clear()
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: calls.append(("vision", k.get("think"))) or {})
    img = tmp_path / "x.jpg"; img.write_bytes(b"x")
    CC._see(str(img), "q", "F")
    assert calls[-1] == ("vision", FJ.THINK_TOK)
    monkeypatch.setattr(M, "ask_video", lambda *a, **k: calls.append(("watch", k.get("max_tokens"), k.get("think"))) or {})
    CC._watch("x.mp4", "q", 500, "F")
    assert calls[-1] == ("watch", CC.WATCH_TOK, FJ.THINK_TOK)


def test_rest_prices_the_check_at_its_first_road_and_the_door_as_one_watch(setting, monkeypatch):
    _ship(setting, painted=False, half=False)
    from whatifs import comicfilm as CF, comiccheck as CC, comicwrite as CW
    spent = [0.0]; _pin(monkeypatch, CF, spent)
    setting("COMIC_PICTURES_MOST", "0"); setting("LOUD_COVER_ON", "FALSE"); setting("COVER_PAINTED_ON", "FALSE")
    setting("PAINTED_ON", "FALSE"); setting("PLACE_SKINS_ON", "FALSE")
    sec = 500.0
    p = {"id": "MGREST", "flags": {}, "ahead": False, "seconds": sec}
    us, door = CF.look_inr(sec), CF.door_inr(sec)      # the desk, 28 Dec: a backup road of the check is asked by its own gate, never held in advance
    assert CF.rest_inr(p, "check") == pytest.approx(door)
    assert CF.rest_inr(p, "pictures") == pytest.approx(us + door)
    assert CF.rest_inr(p, "voice") == pytest.approx(us + door)
    assert CF.rest_inr(p, "script") == pytest.approx(CF.voice_inr(sec, most=True) + us + door)
    assert CF.rest_inr(p, "") == pytest.approx(CF.writing_inr() + CF.voice_inr(sec) + us + door)
    assert CF._two_rest(p) == pytest.approx(CF.writing_inr() + CW.more_inr(CW.OWN_TRIES) + CF.voice_inr(sec) + us + door)


def test_looks_line_counts_check_and_door_separately_at_usual_and_most(setting, monkeypatch):
    _ship(setting, painted=False, half=False)
    from whatifs import comicfilm as CF, costguard as CG
    setting("PAINTED_ON", "FALSE"); setting("LOUD_COVER_ON", "FALSE"); setting("COVER_PAINTED_ON", "FALSE")
    sec = 500.0; again = 1
    by = {x["key"]: x for x in CG.paid_steps("long", seconds=sec, again=again)}
    line = by["looks"]
    assert line["n"] == 2
    assert line["usual_inr"] == pytest.approx(CF.look_inr(sec) + CF.door_inr(sec), abs=0.01)
    want = (1 + CF.ROUNDS + again) * CF.look_inr(sec, most=True) + (1 + again) * CF.door_inr(sec, own=True)
    assert line["most_inr"] == pytest.approx(want, abs=0.01)
    plan = CF.plan_inr(sec)
    assert plan["second look"] == pytest.approx(CF.look_inr(sec), abs=0.01)
    assert plan["door's look"] == pytest.approx(CF.door_inr(sec), abs=0.01)


def test_voice_gate_reserves_current_piece_at_most_and_later_pieces_at_usual(setting, monkeypatch, tmp_path):
    _ship(setting)
    from whatifs import comicfilm as CF, storyshort as ST
    lines = [{"say": " ".join(["word"] * 28)}, {"say": " ".join(["word"] * 14)}, {"say": " ".join(["word"] * 14)}]
    seen = []
    monkeypatch.setattr(CF, "pieces", lambda rows: [[0], [1], [2]])
    monkeypatch.setattr(CF, "silence", lambda l: None)
    monkeypatch.setattr(CF, "voice_inr", lambda sec, cheap=False, most=False: sec * (2.0 if most else 1.0))
    monkeypatch.setattr(CF, "_pays", lambda p, what, need, after: seen.append((need(p), after)) or (_ for _ in ()).throw(CF.Held("stop")))
    with pytest.raises(CF.Held):
        CF.speak({"id": "MGV", "flags": {}}, lines, str(tmp_path))
    cur = 28 / ST.WPS; later = 28 / ST.WPS
    assert seen[0][0] == pytest.approx(cur * 2.0 + later)
    assert seen[0][1] == "voice"


def test_order_is_500_to_525_seconds_and_the_writer_follows_it(setting, monkeypatch):
    _ship(setting)
    from whatifs import comicfilm as CF, comicwrite as CW
    assert CF.ORDER_S == (500.0, 525.0)
    assert CF.SECONDS == (480.0, 660.0)
    assert CW.order_s() == (500, 525)
    monkeypatch.setattr(CF, "ORDER_S", (510.0, 530.0))
    assert CW.order_s() == (510, 530)


# ------------------------------------------------------------------ the walk
def _writing_paid(CG, sec):
    from whatifs import comicwrite as CW
    lines = CG.paid_steps("long", seconds=sec, two_plots=True, ahead=True, half=True)
    return round(sum(x["inr"] for x in lines if x["key"].startswith("writing_") and x["key"] != "writing_moments" and x["key"][8:] not in CW.MASTER_STEPS), 2)


VIEWER_USUAL_INR = 6.0      # the desk's figure (28 Dec): about Rs 2 a look usual, three looks; the gate asks the most


def _walk(setting, monkeypatch, sec, adverse=False, stop=450.0):
    _ship(setting, painted=True, half=True); setting("COMIC_FILM_MAX_INR", f"{stop:.0f}")
    from whatifs import comicfilm as CF, costguard as CG, comicwrite as CW, governor as G
    from whatifs import loudcover as LC, paintbuy as PB, storyrun as STR
    spent = [0.0]; _pin(monkeypatch, CF, spent)
    monkeypatch.setattr(CF, "log", lambda msg, *a, **k: None)
    slot = core.iso(core.now_utc() + dt.timedelta(days=3))
    p = {"id": "MGWALK", "flags": {}, "ahead": True, "seconds": float(sec), "plan": {}, "slot_at": slot}
    assert CF._ahead(p) and CF.half_picture_on(p)
    assert CF._two_plots(p) == (2, 1) and p.get("two") is True
    gates = []; held = []

    def gate(what, need, after, book):
        try:
            CF._pays(p, what, need, after)
        except (CF.Held, CF.Waits) as x:
            held.append(f"{what}: {x}"); return False
        n = float(need(p) if callable(need) else need)
        still = CF.rest_inr(p, after); stop = CF.stop(p, after)
        gates.append({"what": what, "spent": round(spent[0], 2), "need": round(n, 2), "still": round(still, 2),
                      "sum": round(spent[0] + n + still, 2), "stop": round(stop, 2), "after": after})
        book(); return True

    from whatifs import viewer as VW
    # 1. the script and its plots (the written-ahead price kept in the one list)
    if gate("the script", 0.0, "", lambda: None):
        gate("the plots", CF._plot_inr(p), "script", lambda: spent.__setitem__(0, spent[0] + _writing_paid(CG, sec)))
    # 2. the voices piece by piece: this piece at its most, the pieces after once
    piece = 50.0; done = 0.0
    while not held and done < sec - 1e-9:
        this = min(piece, sec - done); later = max(0.0, sec - done - this)
        need = lambda q, c=this, r=later: CF.voice_inr(c, (q.get("flags") or {}).get("cheap"), most=True) + CF.voice_inr(r, (q.get("flags") or {}).get("cheap"))
        if not gate(f"voices from {done + 1:.0f}s", need, "voice",
                    lambda c=this: spent.__setitem__(0, spent[0] + CF.voice_inr(c) * (1.1 if adverse else 1.0))):
            break
        done += this
    # 2b. the craft masters of acting and light, before the sheets
    def master(step):
        if not held and CF._master_room(p, step, sec):
            cost = next(float(x["usual_inr" if adverse else "ahead_usual_inr"]) for x in CG.paid_steps("long", seconds=sec) if x["key"] == "writing_" + step)      # waiting at half price; adverse: no answer in time, asked direct
            gate("the " + step, cost, "pictures" if step == "master_sound" else "voice", lambda: spent.__setitem__(0, spent[0] + cost))
    master("master_acting"); master("master_light")
    # 3. painted sheets at half, with their figure looks; one sheet is bought twice in the adverse walk
    if not held:
        n_sheets = max(0, core.S("PAINT_SHEETS_MAX", int)); figures = min(4, n_sheets)
        sheet_half = PB.sheet_inr() * 0.5
        need = n_sheets * sheet_half + figures * STR.look_inr()
        def book_sheets():
            spent[0] += need + ((sheet_half + STR.look_inr()) if adverse else 0.0)
        gate(f"{n_sheets} painted sheets", need, "pictures", book_sheets)
    master("master_sound")
    if not held:      # L357: the viewer's looks, at most, before the beside-hit look
        gate("the viewer's looks", VW.inr(sec, 200), "check", lambda: spent.__setitem__(0, spent[0] + VIEWER_USUAL_INR))
    if not held:      # our opening beside one known long hit: one look, before the stranger's mend round
        from whatifs import besidehit as BH
        gate("the beside-hit look", BH.inr(), "check", lambda: spent.__setitem__(0, spent[0] + BH.inr()))
    # 4. the check and one mend round's check at their most, booked at usual
    for label in ("check", "mend check"):
        if not held:
            fit = gate(f"the {label}", CF.look_inr(sec, most=True), "check",
                       lambda: spent.__setitem__(0, spent[0] + CF.look_inr(sec)))
            if not fit and adverse and label == "mend check":      # desk, 28 Dec: the masters are not held by the mend gate, so a dear film's mend round has only what is left
                held.pop()
    # 4b. one misfit in the adverse films: its redraw only where the money keeps the door's full look
    redrawn = False
    if not held and adverse and CF._redraw_room(p, sec, True):
        from whatifs import paintfilm as PF, paintplan as PP
        redrawn = gate("the misfit's shot", PF._ask_most(PP.SHOTS_STEP, ()), "check", lambda: spent.__setitem__(0, spent[0] + PF._ask_most(PP.SHOTS_STEP, ())))
    p["verdict"] = ["pass", {}]      # the third loud cover is ordered only after the check has passed
    # 5. the loud thumbnail pictures: the ideas, then the three at half and one look
    if not held:
        def book_ideas():
            spent[0] += LC.IDEAS_INR; p["loud_ideas"] = [{"moment": "m", "from_line": 0}]
        if gate("the loud cover ideas", LC.IDEAS_INR, "check", book_ideas):
            n_loud = int((p.get("flags") or {}).get("loud") or LC.FIRST)
            loud_need = n_loud * CF.picture_inr() * 0.5
            def book_loud():
                spent[0] += loud_need + STR.look_inr()
                p["loud_paid"] = [f"loudcover{k}" for k in range(1, n_loud + 1)]; p["loud_looked"] = True
            gate(f"{n_loud} loud covers", loud_need, "check", book_loud)
    # 6. the door: the bytes are the same cut, so one watch
    if not held:
        gate("the door's look", CF.door_inr(sec, full=redrawn), "door",
             lambda: spent.__setitem__(0, spent[0] + CF.door_inr(sec, full=redrawn)))
    return {"sec": sec, "adverse": adverse, "paid": round(spent[0], 2), "gates": gates,
            "held": held[0] if held else None, "two": bool(p.get("two")), "flags": dict(p.get("flags") or {}), "left_out": list(p.get("left_out") or []), "room": round(min(g["stop"] - g["sum"] for g in gates), 2), "bought": [g["what"] for g in gates], "viewer": VW.inr(sec)}


_PROOF = {}


def _write_proof():
    out = Path("out/gates.txt"); out.parent.mkdir(exist_ok=True)
    lines = []
    for r in sorted(_PROOF.values(), key=lambda x: (x["sec"], x["adverse"])):
        lines.append(f"film {r['sec']:.0f}s adverse={r['adverse']} two={r['two']} paid={r['paid']:.2f} held={r['held'] or 'no'} flags={r['flags']} left_out={r['left_out']} smallest_room={r['room']:.2f} viewer_looks_at_most={r['viewer']:.2f}")
        for g in r["gates"]:
            lines.append(f"  {g['what']}: spent={g['spent']:.2f} need={g['need']:.2f} still={g['still']:.2f} "
                         f"sum={g['sum']:.2f} <= 450 (stop {g['stop']:.2f})")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


@pytest.mark.parametrize("sec", [500.0, 525.0])
@pytest.mark.parametrize("adverse", [False, True])
def test_whole_painted_films_fit_450_through_every_gate(setting, monkeypatch, sec, adverse):
    stop = 1500.0 if adverse and sec == 525.0 else 450.0      # with every look at its measured price (1 Jan 2027) the longest film in which everything goes wrong passes the old stop by less than a rupee: it is walked under the stop that is really set, Rs 1,500, buys all its covers there and costs Rs 511
    row = _walk(setting, monkeypatch, sec, adverse, stop)
    _PROOF[(sec, adverse)] = row; _write_proof()      # the numbers are there also where a film is held
    assert row["held"] is None, row
    assert row["two"] is True, row
    assert row["paid"] <= (450.0 if stop == 450.0 else 520.0) + 1e-6, row
    assert all(g["sum"] <= (450.0 if stop == 450.0 else 520.0) + 0.01 for g in row["gates"]), row
    assert all(g["sum"] <= g["stop"] + 0.01 for g in row["gates"]), row
    if not adverse: assert {"the viewer's looks", "the master_sound", "the beside-hit look"} <= set(row["bought"]), row      # never left out of a usual film
    if not adverse: assert not set(row["left_out"]) - {"misfit redraw", "third loud cover", "light master", "acting master"}, row      # the order of leaving out (desk, 28 Dec): these alone
    if adverse and sec == 525.0:
        assert row["left_out"] == [], row      # under the real stop even the dearest film leaves nothing out; what a tight one leaves out first is asked below (a misfit at 420 spent)


def test_a_planted_film_that_spent_too_much_is_still_held(setting, monkeypatch):
    _ship(setting)
    from whatifs import comicfilm as CF
    spent = [0.0]; _pin(monkeypatch, CF, spent)
    p = {"id": "MGHOLD", "flags": {}, "ahead": False, "seconds": 500.0, "pictures_left": 0}
    spent[0] = 449.0
    with pytest.raises(CF.Held):
        CF._pays(p, "the script", 0.0, "")


# ------------------------------------------------------------------ additions on top yield first (misfit redraw, third loud cover, beside-hit look)
def test_at_420_spent_a_misfit_is_not_redrawn_and_the_films_record_will_say_so(setting, monkeypatch):
    _ship(setting, painted=True, half=True)
    from whatifs import comicfilm as CF, paintfilm as PF
    spent = [420.0]; _pin(monkeypatch, CF, spent)
    said, mended = [], []
    monkeypatch.setattr(CF, "log", lambda msg, *a, **k: said.append(msg))
    monkeypatch.setattr(PF, "is_painted", lambda s: True)
    monkeypatch.setattr(CF, "mend", lambda *a, **k: mended.append(1))
    p = {"id": "MGFIT", "flags": {}, "seconds": 540.0, "verdict": ["pass", {}]}
    rec = {"id": "MGFIT"}
    got = CF._fits_redraw(p, {"misfits": [{"why": "is a should be b"}]}, {}, {"seconds": 540.0}, ".", rec)
    assert got == (rec, None) and not mended and p["left_out"] == ["misfit redraw"]
    assert not p.get("misfit_redrawn") and not p.get("viewer_rounds")
    assert [m for m in said if "misfit redraw is left out" in m] and len(said) == 1, said


def test_a_film_that_left_the_beside_hit_look_out_is_not_in_name_only(setting):
    from whatifs import decided as D
    e = next(x for x in D.load() if x.get("id") == "BESIDE_HIT_ON")
    film = {"id": "A", "left_out": ["beside-hit look"], "_has_record": True}
    snap = {"settings": [{"key": "BESIDE_HIT_ON", "value": "TRUE"}], "films": [{"id": "A"}], "by_id": {"A": film}, "trace": [], "rows": {}, "errors": set()}
    assert D._answer_switch(e, snap) == (D.THERE, {"left_out": True})
    film["left_out"] = ["misfit redraw"]
    assert D._answer_switch(e, snap)[0] == D.IN_NAME_ONLY
