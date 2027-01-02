"""JANUARY COUNTED WHOLE (27 Dec 2026): every paid step of a long film and of a Short stands in ONE list
(costguard.paid_steps), read by the film stop, the month's count and the owner's card; the month of
20 long films and 20 Shorts is counted against the month's top with what gives way first; and the free
Claude credit ending on 10 January raises the shelf of written papers in time, changes what a film
costs its owner, moves the count, is read once in plain words, and stops nothing."""
import ast, datetime as dt, json, os, re, sys
import pytest
from whatifs import core
from whatifs.core import S


@pytest.fixture(autouse=True)
def _asked_again(setting): setting("REPEAT_JUDGES_ON", "TRUE")      # V1 (29 Dec 2026): the one list is counted here with the repeating judges on

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UTC = dt.timezone.utc


def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)


JAN9, JAN10, JAN11, FEB1 = T("2027-01-09 06:00"), T("2027-01-10 06:00"), T("2027-01-11 06:00"), T("2027-02-01 06:00")


def at(monkeypatch, now):
    for m in [m for k, m in sys.modules.items() if k.startswith("whatifs") and hasattr(m, "now_utc")]: monkeypatch.setattr(m, "now_utc", lambda: now[0])


def ship(setting, *keys):
    """The shipped cell values, whatever the older tests' settings stand at today."""
    for k in keys: setting(k, core.DEFAULTS[k][0])


def on(setting, monkeypatch, now=JAN9, cap=13250):
    ship(setting, "USD_INR", "COMIC_PICTURES_MOST", "SKINS_FILM_MAX", "PLACE_SKINS_ON", "COVER_PAINTED_ON", "OWN_SCENES_ON",
         "STORY_SECOND_WORDS_ON", "STORY_SECOND_READER_ON", "STORY_DRAW_ON", "STORY_VIEW_ON", "STORY_UGLY_ON", "STORY_RETELL_ON",
         "STORY_IDEA_ON", "STORY_FIRST_CLIP_ON", "STORY_DIRECT_ON", "STORY_FRAMES_ON", "SHORT_ANSWERS_ON", "MONTH_RESERVE_INR",
         "WA_MONTHLY_CAP_INR", "LESSON_PAIR_INR", "OBS_WATCH_EST_INR", "COMIC_FILM_MAX_INR", "COMIC_STOCK", "COMIC_STOCK_CREDIT",
         "COMIC_STOCK_LAST", "COMIC_FILMS_MONTH", "SHORTS_BESIDE_LONG", "PROMISE_ON")
    for k, v in (("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("SET_ON", "FALSE"), ("STRATEGY_ON", "TRUE"), ("CREDIT_WIDE_ON", "TRUE"),
                 ("CREDIT_TRUE_ZERO_OK", "TRUE"), ("PAUSED", "FALSE"), ("BUDGET_FLOOR_INR", str(cap)), ("BUDGET_CEILING_INR", str(cap)),
                 ("CLAUDE_CREDIT_LINES", "")): setting(k, v)
    clock = [now]; at(monkeypatch, clock); return clock


def pay(ep, inr, when, provider="anthropic", item="llm"):
    core.store().append("Cost_Log", [{"ts": core.iso(when), "episode_id": ep, "item": item, "provider": provider, "inr": inr, "basis": "logged"}])
    core._base["v"] = None


# ------------------------------------------------------------------ 1. the one list
def test_one_list_carries_every_paid_step_of_a_long_film(setting, monkeypatch):
    on(setting, monkeypatch)
    from whatifs import comicfilm as CF, comicwrite as CW, costguard as CG
    setting("OWN_SCENES_ON", "TRUE"); setting("SHORT_ANSWERS_ON", "TRUE"); setting("ENDING_GUESS_ON", "TRUE")      # the guessing step stands in the list while its cell does
    L = CG.paid_steps("long"); by = {x["key"]: x for x in L}
    for step in CW.STEP_INR: assert f"writing_{step}" in by, step                 # the writer's steps, moments included while it is on
    for key in ("writing_laws", "writing_plots", "writing_rooms", "voices", "pictures", "skins", "painted_covers", "looks", "answers"):
        assert key in by, key
    assert by["writing_spine"]["usual_inr"] == pytest.approx(CW.inr(CW.STEP_INR["spine"]))          # read from the step's own price
    assert by["writing_laws"]["usual_inr"] == pytest.approx(CW.repair_inr())
    assert by["writing_laws"]["most_inr"] == pytest.approx(CW.REPAIRS * CW.repair_inr())
    assert by["voices"]["usual_inr"] == pytest.approx(CF.voice_inr(float(CF.ORDER_S[1])), abs=0.01)
    assert by["pictures"]["unit_inr"] == pytest.approx(CF.picture_inr())
    assert by["skins"]["n"] == S("SKINS_FILM_MAX", int) == int(core.DEFAULTS["SKINS_FILM_MAX"][0])   # up to so many new places
    assert by["painted_covers"]["n"] == CF.COVERS                                                   # one painting a cover, usually
    assert by["painted_covers"]["most_inr"] > by["painted_covers"]["usual_inr"]                     # its second tries cost more
    assert by["looks"]["n"] == 2, by["looks"]
    assert by["looks"]["most_inr"] == pytest.approx((1 + CF.ROUNDS) * CF.look_inr(float(CF.ORDER_S[1]), most=True) + CF.door_inr(float(CF.ORDER_S[1]), own=True), abs=0.01)      # the checks at their most and the door's one watch
    assert all(x["most_inr"] >= x["usual_inr"] - 1e-9 for x in L), [(x["key"], x["usual_inr"], x["most_inr"]) for x in L if x["most_inr"] < x["usual_inr"]]
    assert all(x["door"] for x in L), [x["key"] for x in L if not x["door"]]                        # every line names the door that pays it


def test_one_list_carries_every_paid_step_of_a_short(setting, monkeypatch):
    on(setting, monkeypatch)
    from whatifs import costguard as CG
    setting("SHORT_ANSWERS_ON", "TRUE")
    S_ = CG.paid_steps("short"); base = CG.lines("short", fmt="D")
    assert {x["key"] for x in S_} == {x["key"] for x in base}                                        # no step of the Short is out of the list
    for x in S_: assert x["most_inr"] >= x["usual_inr"] - 1e-9, x
    assert sum(x["usual_inr"] for x in S_) == pytest.approx(CG.total(base))                         # the usual price is the cost model's own
    assert any(x["key"] == "answers" for x in S_)                                                   # replies to comments, while that switch is on


# the paid doors, scanned: (module, the function that makes the call) -> the line key that prices it.
# A paid call in a function not listed here fails this test until it is priced in the one list.
DOOR_MAP = {
    ("clickrules", "paint_cover"): "painted_covers", ("clickrules", "painted_look"): "painted_covers",
    ("comiccheck", "_see"): "looks", ("comiccheck", "_watch"): "looks",
    ("comicfilm", "_own_voices"): "voices", ("comicfilm", "ask"): "writing_moments", ("comicfilm", "buy"): "pictures",
    ("comicfilm", "look"): "writing_moments", ("comicfilm", "_more_titles"): "more_titles", ("comicfilm", "make"): "voices", ("comicfilm", "anew"): "voices", ("comicfilm", "mend"): "pictures",
    ("comicfilm", "speak"): "voices", ("comicfilm", "closing"): "voices", ("comicfilm", "calling"): "voices", ("comicfilm", "write_ahead"): "writing_spine", ("comicfilm", "_viewer_back"): "writing_reshoot",
    ("comicwrite", "_asked"): "writing_spine", ("comicwrite", "_door"): "writing_spine", ("comicwrite", "_later"): "writing_spine",
    ("comicwrite", "guarded"): "writing_spine", ("comicwrite", "ring"): "writing_promise",
    ("community", "answer_viewers"): "answers",
    ("filmjudge", "_asked"): "film_judge", ("filmjudge", "_design_paid"): "film_judge", ("filmjudge", "_paid_run"): "film_judge",
    ("lessons", "teach_market"): "market_pair",
    ("skins", "_seen_fault"): "skins", ("skins", "_writer_words"): "skins", ("skins", "ensure"): "skins",
    ("stagewrite", "call"): "writing_rooms", ("stagewrite", "tells_rewrite"): "writing_reshoot",
    ("storyrun", "_run"): "voice", ("storyrun", "judged"): "stranger",
    ("storyshort", "_draft"): "writing", ("storyshort", "dull"): "story_idea", ("storyshort", "judge"): "story_judge",
    ("storyshort", "retell"): "story_retell", ("storyshort", "sent_read"): "story_retell",
    ("storyview", "anew"): "story_draw", ("storyview", "missed"): "story_view", ("storyview", "same_odd"): "story_view",
    ("storyview", "seen"): "stranger", ("storyview", "where"): "story_view",
    ("stranger", "_ask"): "stranger", ("stranger", "first"): "first_same", ("stranger", "first_clip"): "first_clip",
    ("stranger", "frames"): "four_frames", ("stranger", "look"): "stranger",
    ("topickinds", "monthly"): "topic_kinds", ("nextpaper", "study"): "told_lessons",
}
SCAN_MODULES = ["comicfilm", "comicwrite", "stagewrite", "skins", "clickrules", "comiccheck", "filmjudge", "storyrun",
               "storyshort", "storyview", "stranger", "community", "lessons", "topickinds", "nextpaper"]


def _paid_sites():
    bases, attrs, names = {"M", "MDL", "SL", "SV", "CW", "STRG"}, {"ask", "ask_vision", "ask_video", "ask_batch", "buy", "speak", "_gemini", "_door", "look"}, {"ask", "watch", "speak", "buy", "_door"}
    found = set()
    for m in SCAN_MODULES:
        tree = ast.parse(open(os.path.join(ROOT, "whatifs", m + ".py"), encoding="utf-8").read())
        def visit(n, fn=""):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): fn = n.name
            if isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in bases and f.attr in attrs: found.add((m, fn))
                elif isinstance(f, ast.Name) and f.id in names: found.add((m, fn))
            if isinstance(n, ast.Attribute) and n.attr == "_door": found.add((m, fn))
            for c in ast.iter_child_nodes(n): visit(c, fn)
        visit(tree)
    return found


def test_every_call_of_a_paid_door_stands_in_the_one_list(setting, monkeypatch):
    on(setting, monkeypatch)
    from whatifs import costguard as CG
    setting("OWN_SCENES_ON", "TRUE"); setting("SHORT_ANSWERS_ON", "TRUE"); setting("STORY_FIRST_CLIP_ON", "TRUE")
    found = _paid_sites()
    assert ("comicfilm", "buy") in found and ("skins", "ensure") in found and ("clickrules", "paint_cover") in found
    assert ("community", "answer_viewers") in found and ("lessons", "teach_market") in found and len(found) >= 40, sorted(found)
    unpriced = sorted(found - set(DOOR_MAP))
    assert unpriced == [], f"paid doors with no line in the one list: {unpriced}"
    keys = {x["key"] for x in CG.paid_steps("long")} | {x["key"] for x in CG.paid_steps("short")} | {x["key"] for x in CG.month_lines()}
    missing = sorted({k for k in DOOR_MAP.values() if k not in keys})
    assert missing == [], f"lines the doors map to but the lists do not carry: {missing}"


def test_the_film_stop_the_months_count_and_the_card_read_the_one_list(setting, monkeypatch):
    on(setting, monkeypatch)
    from whatifs import allin as AI, comicfilm as CF, comicwrite as CW, costguard as CG, governor as G, unwatched as UNW
    setting("OWN_SCENES_ON", "TRUE")
    p = {"id": "SC9", "flags": {}, "two": True, "seconds": 600.0}
    skins_most = next(x["most_inr"] for x in CG.paid_steps("long", most=True) if x["key"] == "skins")
    with_skins = CF.price_inr(p)
    setting("PLACE_SKINS_ON", "FALSE"); without = CF.price_inr(p); setting("PLACE_SKINS_ON", "TRUE")
    assert with_skins - without == pytest.approx(skins_most)                                        # the stop counts the painted places
    painted_most = next(x["most_inr"] for x in CG.paid_steps("long", most=True) if x["key"] == "painted_covers")
    setting("COVER_PAINTED_ON", "FALSE"); without_painted = CF.price_inr(p); setting("COVER_PAINTED_ON", "TRUE")
    assert with_skins - without_painted == pytest.approx(painted_most)                              # ... and the painted covers
    assert CF.stop(p) == min(with_skins, S("COMIC_FILM_MAX_INR", float))                            # one stop, read from the list
    skins_usual = next(x["usual_inr"] for x in CG.paid_steps("long") if x["key"] == "skins")
    assert CF.rest_inr({"id": "SC9", "flags": {}}, "") == pytest.approx(CF.plan_inr()["all"] + skins_usual, abs=0.01)      # new form (28 Dec): the plan is the usual steps, and the rest before the script adds the painted places still planned
    most_total = sum(x["most_inr"] for x in CG.paid_steps("long", most=True))
    kept = G._kept_inr("COMIC_KEEP_INR", S("COMIC_FILM_MAX_INR", float))
    assert G.long_price() == pytest.approx(min(kept, most_total))                                   # the month keeps a film at the list's most
    room = G.month_room_inr(); price = G.long_price()
    planned = UNW.long_planned()
    assert planned == max(0, min(G.max_long_videos(), int((room - S("MONTH_RESERVE_INR", float)) // max(1.0, price))))
    claude_share = sum(x["usual_inr"] for x in CG.paid_steps("long") if x["key"].startswith("writing_") and x.get("claude"))
    assert UNW.paper_claude_inr() == pytest.approx(claude_share)                                    # the owner's Claude card reads the same list
    assert dict(AI.cells(True))["BUDGET_CEILING_INR"] == "13250" and CG.month_top() == 13250


# ------------------------------------------------------------------ 2. the month table
def test_the_month_of_twenty_and_twenty_against_the_top(setting, monkeypatch):
    on(setting, monkeypatch)
    from whatifs import costguard as CG
    plan = CG.month_plan()
    keys = {x["key"] for x in plan["lines"]}
    for key in ("long_films", "shorts", "skins", "whatsapp", "market_pair", "topic_kinds", "checks", "repairs", "reserve"):
        assert key in keys, key
    assert plan["top_inr"] == 13250 and plan["n_long"] == 20
    assert plan["fits"] and plan["planned_inr"] <= plan["top_inr"]
    assert plan["cuts"] == ["shorts"] or plan["cuts"] == [], plan["cuts"]                           # only the Shorts give way at the top
    assert 0 < plan["n_short"] <= 20
    wa = next(x for x in plan["lines"] if x["key"] == "whatsapp")
    assert wa["usual_inr"] == pytest.approx(S("WA_MONTHLY_CAP_INR", float))                         # WhatsApp at its own cap
    assert wa["usual_inr"] <= S("WA_MONTHLY_CAP_INR", float)


def test_what_gives_way_first_when_it_gets_tight(setting, monkeypatch):
    on(setting, monkeypatch)
    from whatifs import costguard as CG
    plan = CG.month_plan()
    tight = CG.month_plan(top=int(plan["planned_inr"]) - 1)
    assert tight["cuts"] == ["shorts"], tight["cuts"]                                               # Shorts first, and the long films keep their count
    assert tight["n_long"] == 20
    very = CG.month_plan(top=1)                                                                     # past every yield: only the protected stands
    assert very["cuts"] == ["shorts", "market", "thumbnail_retries"], very["cuts"]
    assert very["n_long"] == 20 and very["n_short"] == 0
    assert very["market_inr"] == 0 and very["retry_inr"] == 0
    by = {x["key"]: x for x in very["lines"]}
    assert by["long_films"]["usual_inr"] > 0 and by["checks"]["usual_inr"] >= 0                     # story and voices stand; no money check is cut


def test_the_table_in_docs_is_made_by_the_code(setting, monkeypatch):
    on(setting, monkeypatch); monkeypatch.undo()                                                      # the paper is made on its own day, whatever clock this test planted
    from tools import gen_docs as GEN
    from whatifs import costguard as CG
    path = os.path.join(ROOT, "docs", "MONTH_MONEY.md")
    assert os.path.exists(path)
    text = open(path, encoding="utf-8").read()
    assert text == GEN.render_month_money()                                                         # stale by one rupee in code = red here
    for must in ("14,750", "15 long films", "Shorts, each staged anew", "painted", "WhatsApp"):      # K38d: the page counts the plan that runs      # 2 Jan 2027: 16 before people acted: the page counts every picture at its full price; one ordered ahead costs half, and after three films the month counts what they really cost
        assert must in text, must


# ------------------------------------------------------------------ 3. the tenth of January
def test_january_the_free_credit_ends_on_the_tenth(setting, monkeypatch):
    clock = on(setting, monkeypatch, JAN9)
    from whatifs import allin as AI, comicfilm as CF, governor as G, unwatched as UNW
    from whatifs.org import finance as FIN
    ship(setting, "CLAUDE_CREDIT_USD_MONTH", "CREDIT_FLOOR_INR")
    setting("CLAUDE_CREDIT_USD_MONTH", "200"); setting("CLAUDE_CREDIT_FROM", "2026-12-11"); setting("CLAUDE_CREDIT_UNTIL", "2027-01-10")
    setting("CREDIT_FLOOR_INR", AI.CREDIT_FLOOR); setting("COMIC_STOCK_CREDIT", "16")      # both shelves ship 45 since: here the rise itself is tried
    pay("SC1", 4000.0, JAN9); pay("SC1", 70.0, JAN9, provider="google", item="image"); FIN.forget()
    stock_last = S("COMIC_STOCK_LAST", int); stock_credit = S("COMIC_STOCK_CREDIT", int)
    assert FIN.lane(JAN9) is not None and FIN.lane(JAN10) is not None and FIN.lane(JAN11) is None     # free until the tenth, bought after

    UNW.shelf_rises(JAN9)                                                                           # in time: the last days raise the shelf
    assert S("COMIC_STOCK_CREDIT", int) == stock_last and str(S("COMIC_STOCK_WAS")) == str(stock_credit)
    assert CF.stock_most(JAN9) == stock_last
    own9 = G.own_spend_inr(JAN9); planned9 = UNW.long_planned(); prod9 = G.production_room_inr()
    UNW.claude_card(JAN9)
    cards = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("recharge|claude_end|")]
    assert len(cards) == 1 and "10 January" in str(cards[0].get("text") or "")                      # read once, in plain words

    UNW.shelf_rises(JAN10); UNW.claude_card(JAN10)
    assert S("COMIC_STOCK_CREDIT", int) == stock_last
    assert len([r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("recharge|claude_end|")]) == 1

    clock[0] = JAN11
    UNW.shelf_rises(JAN11)                                                                          # after the tenth the shelf is itself again
    assert S("COMIC_STOCK_CREDIT", int) == stock_credit and str(S("COMIC_STOCK_WAS") or "") == ""
    assert CF.stock_most(JAN11) == S("COMIC_STOCK", int) > 0                                        # written papers still wait and film
    pay("SC2", 2000.0, JAN11); FIN.forget(); own11 = G.own_spend_inr(JAN11); planned11 = UNW.long_planned()
    assert own11 == pytest.approx(own9 + 2000)                                                      # writing after the tenth is bought credit: the owner's money, whole
    assert G.production_room_inr() == pytest.approx(prod9 - 2000, abs=1) and planned11 <= planned9   # and the count follows the price
    UNW.credit_end(JAN11); UNW.claude_card(JAN11)
    assert len([r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("recharge|claude_end|")]) == 1

    clock[0] = FEB1
    UNW.credit_end(FEB1)                                                                            # nothing stops in February either
    assert FIN.lane(FEB1) is None and FIN.cover(FEB1) == 0.0
    assert CF.stock_most(FEB1) == S("COMIC_STOCK", int) > 0 and UNW.long_planned() >= 1
    assert len([r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("recharge|claude_end|")]) == 1


def test_the_page_counts_the_shorts_that_really_run_on_the_start_day(monkeypatch):
    monkeypatch.setitem(core.DEFAULTS, "MOVERS", ("own", core.DEFAULTS["MOVERS"][1]))      # the page as it ships: our own movement makes every film (the owner, 1 Jan 2027)
    from tools import gen_docs as GEN
    text = GEN.render_month_money()
    assert "with the cells of the start day" in text
    assert "a Short that is a scene of a long film drawn again" in text
    films, shorts = map(int, re.search(r"At the top the plan stands with (\d+) long films and (\d+) Shorts", text).groups())
    assert films >= 9 and shorts >= 1 and "| left under the top | | -" not in text and f"Film {films + 1} is held back by " in text      # K38d: the planner's own count, never over the top; a Short never costs a film


def test_no_line_of_a_three_d_short_is_on_the_page_then(setting):
    from tools import gen_docs as GEN
    one_short = GEN.render_month_money().split("## One Short")[1].split("## A month")[0]
    rows = [l for l in one_short.splitlines() if l.startswith("| ")][1:]
    assert len(rows) == 1 and "drawn again" in rows[0]


# step 40: a Short is priced right from the first day, before any redrawn one is made
def test_from_the_start_day_a_short_is_priced_as_a_scene_drawn_again(setting, monkeypatch):
    from whatifs import costguard as CG, governor as G, unwatched as UNW, models as MDL, storyrun as STR
    on(setting, monkeypatch); setting("SCENE_ON", "TRUE"); setting("STORY_3D_ON", "FALSE"); setting("SHORTS_BESIDE_LONG", "20")      # the top of then; 75 ships, three Shorts a film (1 Jan 2027)
    assert not G.redrawn_shorts() and G.short_redrawn() and G.short_inr() == G.redrawn_inr() < 100
    assert UNW.month_films() == 20
    mine = lambda l: any(MDL.CHAINS.get(MDL.route(k[5:])[0], [("",)])[0][0] == "c" for k in l["calls"] if k.startswith("text:"))
    one_3d = sum(l["inr"] for l in CG.lines("short", fmt=STR.FORM) if mine(l)); assert one_3d > 0
    new = UNW.month_need_usd()
    setting("STORY_3D_ON", "TRUE")
    assert not G.short_redrawn() and G.short_inr() > 300
    assert UNW.month_films() < 20 and UNW.month_need_usd() != new


def test_a_painted_told_film_is_priced_by_the_steps_it_really_asks(setting, monkeypatch):
    """30 Dec 2026: the plan of a told film counted three steps nobody asks and left out the telling."""
    on(setting, monkeypatch)
    from whatifs import comicwrite as CW, costguard as CG
    old = sum(x["usual_inr"] for x in CG.paid_steps("long") if x["key"].startswith("writing_"))
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE")
    by = {x["key"]: x for x in CG.paid_steps("long")}
    assert not {f"writing_{k}" for k in ("weak", "readers", "bored", "thumb_check", "shots", "reshoot")} & set(by)
    assert by["writing_telling"]["usual_inr"] == pytest.approx(CW.inr(CW.MORE_INR["telling"])) and by["writing_telling"]["most_inr"] == pytest.approx(3 * by["writing_telling"]["usual_inr"], abs=0.02)
    assert by["writing_telling_reader"]["usual_inr"] > 0 and by["writing_telling_mend"]["usual_inr"] > 0 and by["writing_laws"]["most_inr"] == 0
    assert sum(x["usual_inr"] for x in by.values() if x["key"].startswith("writing_")) < old
