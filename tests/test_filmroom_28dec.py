"""ONE LONG FILM MUST FIT ITS OWN STOP (28 Dec 2026): a paper written ahead asks Claude's steps at half
price and the count says so; the room for the voices and the two looks that decide the film is kept at
their MOST from the first paid call; what is optional (places seen least, then the third loud picture)
falls in that order, one log line a cut with its rupees; the second plot is asked only when the musts,
two loud pictures and seven places still fit; the price card shows written ahead and due at once.
No stop is raised (COMIC_FILM_MAX_INR stays 450), no price is changed, no check is weakened."""
import pytest
from whatifs import core


def _ship(setting):
    for k, v in (("STORY_HALF_PRICE_ON", "TRUE"), ("BATCH_ON", "TRUE"), ("PRICE_BATCH_DISCOUNT", "0.5"),
                 ("PROMISE_ON", "TRUE"), ("ENDING_GUESS_ON", "TRUE"), ("LOUD_COVER_ON", "TRUE"),
                 ("NO_DEAD_SECOND_ON", "TRUE"), ("PLACE_SKINS_ON", "TRUE"), ("PAINTED_ON", "FALSE"),
                 ("COVER_PAINTED_ON", "TRUE"), ("COMIC_DRAWER", "stage"), ("COMIC_FILM_MAX_INR", "450"),
                 ("COMIC_PICTURES_MOST", "14"), ("SKINS_FILM_MAX", "14")):
        setting(k, v)
    setting("USD_INR", core.DEFAULTS["USD_INR"][0])


def _pin(monkeypatch, CF, spent):
    """The film's own gate with the money it has really spent, no month door in the way."""
    from whatifs import governor as G
    monkeypatch.setattr(CF, "_had", lambda fid: spent[0])
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))


# ------------------------------------------------------------------ 1. the count tells the truth
def test_written_ahead_claude_steps_are_half_in_the_list_and_at_once_stays_full(setting, monkeypatch):
    _ship(setting)
    from whatifs import comicwrite as CW, costguard as CG
    assert CW.half_on()
    by = {x["key"]: x for x in CG.paid_steps("long", seconds=480.0)}
    spine = by["writing_spine"]
    assert spine["usual_inr"] == pytest.approx(CW.inr(CW.STEP_INR["spine"]))            # due at once: full
    assert spine["ahead_usual_inr"] == pytest.approx(spine["usual_inr"] / 2)            # written ahead: half
    assert spine["ahead_most_inr"] == pytest.approx(spine["most_inr"] / 2)
    assert by["writing_laws"]["ahead_usual_inr"] == pytest.approx(by["writing_laws"]["usual_inr"] / 2)
    assert by["writing_rooms"]["ahead_usual_inr"] == pytest.approx(by["writing_rooms"]["usual_inr"] / 2)
    assert by["writing_guess"]["ahead_usual_inr"] < by["writing_guess"]["usual_inr"]    # one Claude call of three
    assert by["writing_strangers"]["ahead_usual_inr"] == pytest.approx(
        by["writing_strangers"]["usual_inr"] * 0.75)                                   # one Claude call of two
    assert by["writing_promise_pick"]["ahead_usual_inr"] == pytest.approx(by["writing_promise_pick"]["usual_inr"])  # Gemini: full
    assert by["voices"]["ahead_usual_inr"] == pytest.approx(by["voices"]["usual_inr"])  # not a writer step
    ahead = {x["key"]: x for x in CG.paid_steps("long", seconds=480.0, ahead=True)}
    assert ahead["writing_spine"]["inr"] == pytest.approx(spine["ahead_usual_inr"])
    ahead_m = {x["key"]: x for x in CG.paid_steps("long", seconds=480.0, ahead=True, most=True)}
    assert ahead_m["writing_spine"]["inr"] == pytest.approx(spine["ahead_most_inr"])
    assert CG.paid_steps("long", seconds=480.0, ahead=True)  # the plots line is halved in its Claude part
    plots = by["writing_plots"]
    assert plots["ahead_usual_inr"] < plots["usual_inr"] - 10
    setting("STORY_HALF_PRICE_ON", "FALSE")
    off = {x["key"]: x for x in CG.paid_steps("long", seconds=480.0)}
    assert off["writing_spine"]["ahead_usual_inr"] == pytest.approx(off["writing_spine"]["usual_inr"])


def test_rest_and_the_writers_room_count_ahead_at_half_and_at_once_at_full(setting, monkeypatch):
    _ship(setting)
    from whatifs import comicfilm as CF, comicwrite as CW
    from whatifs import governor as G
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    spent = [0.0]; _pin(monkeypatch, CF, spent)
    ahead_p = {"id": "SCA", "flags": {}, "ahead": True, "two": True, "seconds": 480.0}
    once_p = {"id": "SCO", "flags": {}, "ahead": False, "two": True, "seconds": 480.0}
    assert CF.writing_inr(ahead=True) < CF.writing_inr()
    assert CF.rest_inr(ahead_p, "") < CF.rest_inr(once_p, "")
    # the difference is the Claude half of the writing (steps, plots and rooms as the list counts them)
    assert CF.rest_inr(once_p, "") - CF.rest_inr(ahead_p, "") == pytest.approx(
        CF.writing_inr() - CF.writing_inr(ahead=True)
        + CW.more_inr(CW.OWN_TRIES) - CW.more_inr(CW.OWN_TRIES, ahead=True), abs=0.02)


def test_a_batch_order_is_gated_at_half_and_the_way_back_at_full(setting, monkeypatch, tmp_path):
    """comicwrite._later: a new order needs room at its half price; an order that comes back unanswered
    and is asked directly is checked again at the full price before the call, and what was paid (the
    purse's usual/top) is the real figure on each road."""
    _ship(setting)
    from whatifs import comicwrite as CW, models as M
    ep = "SCBATCH"
    gate_need = []

    def fake_batch(role, system, prompt, **kw):
        gate_need.append(kw.get("gate"))
        return {"ok": True}

    monkeypatch.setattr(M, "ask_batch", fake_batch)
    purse = CW.Purse(ep, spent=lambda e: 400.0, keep=0.0, stop=450.0)
    with CW.half_price(ep, urgent=False):
        purse.at = (CW.Book(ep, str(tmp_path / "w")), "spine")
        out = purse._later(lambda *a, **k: {"ok": True}, "spine", "sys", "prompt", "story_writer",
                           str(tmp_path / "w" / "spine.story_writer.0.order.json"), None)
    assert out == {"ok": True}
    gate = gate_need[0]
    assert gate is not None
    gate()        # at half price the gate holds (400 + half of the most); at full it would not be asked here
    half_most = purse.top
    assert half_most > 0 and purse.usual > 0
    # the words kept beside the step carry the half figures
    import json, os
    kept = json.load(open(str(tmp_path / "w" / "spine.story_writer.0.order.json")))
    assert kept["most"] == pytest.approx(half_most, abs=0.01)
    assert kept["usual"] == pytest.approx(purse.usual, abs=0.01)


def test_the_way_back_to_full_price_is_checked_at_full_before_it_is_asked(setting, monkeypatch, tmp_path):
    _ship(setting)
    from whatifs import comicwrite as CW, models as M
    ep = "SCFULL"
    asked = []

    def fake_batch(role, system, prompt, **kw):
        kw["full"]()        # the order came back unanswered: the full-price call, checked again first
        return {"ok": True}

    monkeypatch.setattr(M, "ask_batch", fake_batch)
    def ask(role, prompt, **kw):
        asked.append(role); return {"ok": True}
    purse = CW.Purse(ep, spent=lambda e: 440.0, keep=20.0, stop=450.0)
    with CW.half_price(ep, urgent=False):
        purse.at = (CW.Book(ep, str(tmp_path / "w")), "words")
        with pytest.raises(CW._NoRoom):
            purse._later(ask, "words", "sys", "prompt", "story_writer",
                         str(tmp_path / "w" / "words.story_writer.0.order.json"), None)
    assert asked == []          # checked at full price before the call: never asked


def test_free_credit_is_never_counted_at_half(setting, monkeypatch):
    _ship(setting)
    from whatifs import comicfilm as CF
    from whatifs.org import finance as FIN
    p = {"id": "SCC", "flags": {}, "ep": FIN.wide_id("story", core.now_utc(), "SCC"), "two": True, "seconds": 480.0}
    assert CF._ahead(p) is False
    assert CF.writing_inr(ahead=CF._ahead(p)) == pytest.approx(CF.writing_inr())


# ------------------------------------------------------------------ 2/3. musts at most, optionals fall in order
def test_the_room_keeps_voices_at_their_most_and_looks_at_their_usual(setting, monkeypatch):
    _ship(setting)
    from whatifs import comicfilm as CF
    spent = [0.0]; _pin(monkeypatch, CF, spent)
    p = {"id": "SCM", "flags": {}, "ahead": False, "seconds": 480.0}
    rest_script = CF.rest_inr(p, "script")      # the writer's keep, from the first paid call on
    assert rest_script >= CF.voice_inr(480.0, most=True) + CF.look_inr(480.0) + CF.door_inr(480.0) - 1e-9
    rest_pictures = CF.rest_inr(p, "pictures")  # an optional thing's gate (the skins): a sum that looks ahead takes the usual (the desk, 28 Dec)
    assert rest_pictures >= CF.look_inr(480.0) + CF.door_inr(480.0) - 1e-9
    from whatifs import comiccheck as CC
    assert CF.look_inr(480.0, most=True) == pytest.approx(CC.stills_inr() + CC.watch_inr(480.0)) and CF.look_inr(480.0, most=True) > CF.look_inr(480.0)
    assert CF.door_inr(480.0, own=True) == pytest.approx(CC.watch_inr(480.0))      # the door adds one watch to bytes the check already passed


def test_cuts_fall_skins_least_first_then_the_third_loud_picture(setting, monkeypatch):
    _ship(setting)
    from whatifs import comicfilm as CF
    spent = [0.0]; _pin(monkeypatch, CF, spent)
    p = {"id": "SCCUT", "flags": {}, "ahead": False, "seconds": 480.0}
    cuts = CF._cuts(p, "")
    kinds = [c for c, _v in cuts]
    assert kinds[0] == "no8"
    skin_cuts = [v for c, v in cuts if c == "skins"]
    assert skin_cuts == list(range(13, 6, -1))                           # 14 down to seven places, one at a time
    assert ("loud", 2) in cuts
    assert cuts.index(("loud", 2)) > max(i for i, (c, _v) in enumerate(cuts) if c == "skins")
    assert CF._cuts(p, "check") == []                                    # before the check has passed two loud pictures alone are kept: nothing to cut
    assert CF._cuts(dict(p, verdict=["pass", {}]), "check") == [("loud", 2)]      # the third is ordered only after the check, and only there can it fall
    assert all(v >= 2 for c, v in cuts if c == "loud")                   # never under two loud pictures


def test_each_cut_is_said_in_one_log_line_with_its_rupees(setting, monkeypatch):
    _ship(setting)
    from whatifs import comicfilm as CF
    spent = [449.0]; _pin(monkeypatch, CF, spent)
    lines = []
    monkeypatch.setattr(CF, "log", lambda msg, *a, **k: lines.append(str(msg)))
    p = {"id": "SCLOG", "flags": {}, "ahead": True, "seconds": 480.0}
    with pytest.raises(CF.Held):
        CF._pays(p, "the script", 0.0, "")
    assert p["flags"] == {}                                              # a held film keeps its flags as they were
    spent[0] = 0.0; p["ahead"] = False; p["seconds"] = 450.0
    CF._pays(p, "the script", 0.0, "")
    said = [x for x in lines if "falls" in x]
    assert said and all("Rs" in x for x in said), lines


def test_the_second_plot_is_asked_only_when_musts_two_loud_and_seven_places_fit(setting, monkeypatch):
    _ship(setting)
    from whatifs import comicfilm as CF, governor as G
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    spent = [0.0]; _pin(monkeypatch, CF, spent)
    ahead = {"id": "SC2A", "flags": {}, "ahead": True, "seconds": 480.0}
    assert CF._two_plots(dict(ahead)) == (2, 1)                          # ahead at 480 the second plot fits with its minimums
    once = {"id": "SC2O", "flags": {}, "ahead": False, "seconds": 480.0}
    assert CF._two_plots(dict(once)) == (1, 1)                           # at once at full price it does not
    poor = {"id": "SC2P", "flags": {}, "ahead": True, "seconds": 480.0}
    spent[0] = 400.0
    assert CF._two_plots(dict(poor)) == (1, 1)


def test_skins_are_bought_most_seconds_first_so_the_least_seen_fall(setting, tmp_path):
    _ship(setting)
    from whatifs import skins as SK
    lines = [{"say": "one two three four five six seven eight nine ten"} for _ in range(30)]
    rows = ([{"place": "longplace", "light": "day", "line": i, "word": 0} for i in range(20)]
            + [{"place": "shortplace", "light": "day", "line": 20 + i, "word": 0} for i in range(2)])
    want = SK.wanted(rows, lines)
    fronts = [w["place"] for w in want if w["kind"] == "front"]
    assert fronts[0] == "longplace"                                      # longest on screen bought first
    calls = []
    def buy(kind, text, ep, path, refs=(), **kw):
        calls.append(path)
        with open(path, "wb") as f: f.write(b"x")
        return path
    setting("SKINS_FILM_MAX", "1")
    wd = str(tmp_path / "film")
    got = SK.ensure({"id": "SCSK"}, {"drawer": "stage", "rows": rows, "lines": lines}, wd,
                    buy=buy, look=lambda *a, **k: "", pays=lambda need: True)
    assert got["bought"] == ["painted_longplace_day_front.png"]          # the place seen least is the one that falls


def test_the_loud_cover_buys_only_the_planned_pictures(setting, monkeypatch, tmp_path):
    _ship(setting)
    from whatifs import loudcover as LC
    import os
    wd = str(tmp_path / "loud"); os.makedirs(wd)
    ideas = [{"moment": f"m{i}", "hero_does": "leaps", "hero_face": "joy", "thing_giant": "kettle",
              "other": "", "sky_and_colours": "hot", "word": "", "in_the_air": ["a", "b", "c", "d"],
              "from_line": 0} for i in range(5)]
    bought = []
    real_buy = LC._buy_one
    def fake_buy(p, script, wd_, ref, n, idea, part, fname, fault=""):
        bought.append(part)
        path = os.path.join(wd_, fname)
        with open(path, "wb") as f: f.write(b"x")
        return {"n": n, "idea": idea, "path": path, "part": part, "faults": [], "facts": {}}, False
    monkeypatch.setattr(LC, "_buy_one", fake_buy)
    monkeypatch.setattr(LC, "_vision", lambda *a, **k: None)
    script = {"lines": [{"say": "hi"}], "paper": {"people": [{"name": "hero"}]}}
    p = {"id": "SCL", "flags": {"loud": 2}, "loud_ideas": ideas}
    LC.make(p, script, wd)
    assert bought == ["loudcover1", "loudcover2"]                        # the third picture falls, two stand


# ------------------------------------------------------------------ 4. the price card
def test_the_price_card_shows_both_roads(setting, monkeypatch):
    _ship(setting)
    from whatifs import costguard as CG
    text = CG.month_money_text()
    assert "written ahead" in text and "due at once" in text
    spine_row = next(x for x in text.splitlines() if "writer's step spine" in x)
    assert spine_row.count("|") >= 6


# ------------------------------------------------------------------ 5. the walk
def _skin_unit(CF):
    from whatifs import storyrun as STR
    return CF.picture_inr() + STR.look_inr()


def _writing_paid(CG, CF, p, ahead, sec):
    lines = CG.paid_steps("long", seconds=sec, two_plots=bool(p.get("two")),
                          no8=bool((p.get("flags") or {}).get("no8")), ahead=ahead)
    return round(sum(x["inr"] for x in lines if x["key"].startswith("writing_") and x["key"] != "writing_moments"), 2)


def _walk(setting, monkeypatch, sec, two_requested, ahead):
    _ship(setting)
    setting("NO_DEAD_SECOND_ON", "FALSE")      # in this walk step 8 stands as the bored mend, as _cuts names it (shipped, the thumb check is the step left out instead)
    from whatifs import comicfilm as CF, comicwrite as CW, costguard as CG, governor as G, loudcover as LC
    spent = [0.0]; _pin(monkeypatch, CF, spent)
    lines = []
    monkeypatch.setattr(CF, "log", lambda msg, *a, **k: lines.append(str(msg)))
    p = {"id": "SCWALK", "flags": {}, "ahead": ahead, "seconds": float(sec), "plan": {}}
    if two_requested:
        CF._two_plots(p)
    else:
        p["two"] = False
    held = None
    skins_bought, loud_bought = 0, 0
    try:
        CF._pays(p, "the script", 0.0, "")
    except (CF.Held, CF.Waits) as x:
        held = str(x)
    if held is None:
        spent[0] += _writing_paid(CG, CF, p, ahead, sec)
        piece = 50.0; done = 0.0
        while held is None and done < sec - 1e-9:
            this = min(piece, sec - done)
            try:
                CF._pays(p, "the voices", lambda q, c=this, r=max(0.0, sec - done - this): CF.voice_inr(c, most=True) + CF.voice_inr(r), "voice")      # as the voices gate asks: this piece at its most, the pieces after it at usual
            except (CF.Held, CF.Waits) as x:
                held = str(x); break
            spent[0] += CF.voice_inr(this); done += this
    if held is None:
        unit = _skin_unit(CF)
        for k in range(14):
            planned = (p.get("flags") or {}).get("skins")
            if isinstance(planned, int) and k >= planned: break
            try:
                CF._pays(p, "a painted skin", unit, "pictures")      # as the skins gate asks: the picture and its one look
            except (CF.Held, CF.Waits):
                break
            spent[0] += unit; skins_bought += 1
            p.setdefault("skins_bought", []).append(f"skin{k}")
    if held is None:
        try:
            CF._pays(p, "a look of its check", CF.look_inr(sec, own=True), "check")      # as the check's own gate asks
        except (CF.Held, CF.Waits) as x:
            held = str(x)
        else:
            spent[0] += CF.look_inr(sec)
    if held is None:
        try:
            CF._pays(p, "the loud cover ideas", LC.IDEAS_INR, "check")
            spent[0] += LC.IDEAS_INR; p["loud_ideas"] = [{}]
            planned_loud = int((p.get("flags") or {}).get("loud") or 3)
            planned_loud = max(2, min(3, planned_loud))
            for n in range(1, planned_loud + 1):
                p["loud_buying"] = True
                try:
                    CF._pays(p, f"the loud cover {n}", CF.picture_inr(), "check")
                except (CF.Held, CF.Waits):
                    break
                finally:
                    p.pop("loud_buying", None)
                spent[0] += CF.picture_inr(); loud_bought += 1
                p.setdefault("loud_paid", []).append(f"loudcover{n}")
            from whatifs import storyrun as STR
            spent[0] += STR.look_inr(); p["loud_looked"] = True
        except (CF.Held, CF.Waits) as x:
            held = str(x)
    if held is None:
        try:
            CF._pays(p, "the door's look", CF.door_inr(sec, own=True), "door")
        except (CF.Held, CF.Waits) as x:
            held = str(x)
        else:
            spent[0] += CF.door_inr(sec)
    return {"sec": sec, "two_requested": two_requested, "two": bool(p.get("two")), "ahead": ahead,
            "paid": round(spent[0], 2), "skins": skins_bought, "loud": loud_bought,
            "held": held, "flags": dict(p.get("flags") or {}), "log": lines}


@pytest.mark.parametrize("sec", [480.0, 600.0])
@pytest.mark.parametrize("two", [True, False])
@pytest.mark.parametrize("ahead", [True, False])
def test_whole_films_fit_their_stop(setting, monkeypatch, sec, two, ahead):
    row = _walk(setting, monkeypatch, sec, two, ahead)
    if sec == 600.0 and not ahead:      # storyrun.LOOK_TOK, measured on 1 Jan 2027: a look had been counted at a third of its price:
        assert row["held"] and "Rs 450 is the most" in row["held"] and row["paid"] == 0, row; return      # ten minutes of the drawn road, written at once, are past the old stop by Rs 10 and held before the first rupee; the stop is not raised here
    assert row["held"] is None, row
    assert row["paid"] <= 450.0 + 1e-6, row
    assert row["loud"] >= 2 or row["held"], row
    if ahead and sec == 480.0 and two:
        assert row["two"] is True, row
        assert row["loud"] == 3, row          # whole, or losing only places seen least
        assert row["skins"] >= 7, row         # the places seen longest stand


def test_the_stop_is_not_raised(setting):
    assert core.DEFAULTS["COMIC_FILM_MAX_INR"][0] == "450"
    _ship(setting)
    assert core.S("COMIC_FILM_MAX_INR", float) == 450.0
