"""WATCHED BY ITSELF (25 Dec 2026), board rows Q12, 17b, B13, B19 and L72: Google's prices, the counted balances, a new or restored Sheet, the name in the pipeline's memory, YouTube's money lines.
Offline: no key, nothing is bought. The page below is written in the form of Google's own price page as it was read on 25 Dec 2026."""
import datetime as dt, json
import pytest, time_machine
from whatifs import core, dash as DS, drift as DR, governor as G, looks as LK, manage as MG, models as M, notify as NT, scout as SC, sellers as SL, tts_gemini as TG

FLASH, PRO, VOICE, PICTURE = "gem" + "ini-3.8-flash", "gem" + "ini-3.1-pro-preview", "gem" + "ini-3.8-flash-tts", "gem" + "ini-nano-banana-3"
MON, NEXT_MON = "2027-01-11T06:00:00Z", "2027-01-18T06:00:00Z"

def at(s): return time_machine.travel(core.parse_iso(s), tick=False)

def rows(ep): core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]

def told(kind="scout_price"): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]

def dated(a, b, tag=""): return f"${a:g}{tag} through December 31, 2026.\n${b:g}{tag} starting January 1, 2027."

def page(flash=1.0, pro=1.0, voice=1.0, picture=1.0):
    """Google's page, each model's prices times so much of what they are today; its cheaper slow way (Batch) stands behind the standard one, as there."""
    def model(name, mid, tin, tout, extra=""):
        return (f"## {name} {{#{mid}}}\n*[`{mid}`](/docs/models/{mid})*\nStandard\nFeature\nFree Tier\nPaid Tier, per 1M tokens in USD\nInput price\nFree of charge\n{tin}\nOutput price (including thinking tokens)\nFree of charge\n{tout}\n"
                f"Context caching price\n$0.075\n$1.00 / 1,000,000 tokens per hour (storage price)\n{extra}Used to improve our products\n[No](/docs/terms)\nBatch\nFeature\nInput price\n$0.01\nOutput price\n$0.02\nEquivalent to $0.0001 per 1K image,\n")
    return "".join((model("A Flash", FLASH, dated(.75 * flash, 1.5 * flash), dated(3.75 * flash, 7.5 * flash)),
                    model("A Pro", PRO, f"${2 * pro:g}, prompts <= 200k tokens\n$4.00, prompts > 200k tokens", f"${12 * pro:g}, prompts <= 200k\n$18.00, prompts > 200k"),
                    model("A Picture", PICTURE, "$1.50 (text/image/video)", f"$7.50 (text and thinking)\n$30.00 (images)\nEquivalent to ${.0336 * picture:g} per 1K image,\n$0.0504 per 2K image,"),
                    model("A Voice", VOICE, dated(.5 * voice, 1 * voice, " (text)"), dated(9 * voice, 18 * voice, " (audio)"))))

@pytest.fixture
def google(monkeypatch, setting):
    """The models in use in tab Models, his price rows in, and Google's page as `say` says it."""
    setting("DRIFT_ON", "TRUE"); monkeypatch.setenv("GEMINI_KEY", "made-up"); state = {"text": page(), "asked": 0}
    core.store().replace("Models", [{"role": r, "provider": "google", "model": m, "chosen_at": "t"} for r, m in (("gem_flash", FLASH), ("gem_pro", PRO), ("gem_tts", VOICE), ("gem_image", PICTURE))])
    with at("2026-12-28T06:00:00Z"): MG.n3_price_rows(core.store())
    def fetch(url):
        state["asked"] += 1
        if state["text"] is None: raise OSError("no answer")
        return state["text"]
    monkeypatch.setattr(DR, "_fetch_page", fetch); return state

def look(s):
    from whatifs import googleprices as GPR
    with at(s): return GPR.read()


# ------------------------------------------------------------------ Q12: Google raises a price without a word
def test_a_price_google_raised_is_booked_as_it_is_billed_and_told_in_one_line(google, monkeypatch, tmp_path):
    from tests.test_price_days_24dec import _R
    from tests.test_s1d_sellers import _answer, _paid_road
    assert look(MON) == "" and not told(), "the page says what we count: no word"
    with at(MON): was = LK.plan_usd(), LK.usd(), SL.usd("pic_google"), core.S("PRICE_GEM_IMAGE_USD", float)
    google["text"] = page(flash=2, pro=1.5, voice=2, picture=2); said = look(NEXT_MON); u = core.S("USD_INR", float)
    assert "100 percent more for the looks at pictures and films, 50 percent more for the second judge, 100 percent more for Google's voice, 100 percent more for the pictures than before" in said and len(told()) == 1
    monkeypatch.setattr(M, "model", lambda role: FLASH)
    monkeypatch.setattr(M.requests, "post", lambda url, **k: _R({"modelVersion": FLASH, "candidates": [{"content": {"parts": [{"text": "ok"}]}, "finishReason": "STOP"}], "usageMetadata": {"promptTokenCount": 10000, "candidatesTokenCount": 2000}}))
    with at(NEXT_MON):
        assert M._gemini("gem_flash", "s", "p", 4000, 0.1, False, False, episode="SHQ1") == "ok" and M._gem_prices("gem_pro", PRO)[:2] == (3.0, 18.0)
        assert float(rows("SHQ1")[0]["inr"]) == pytest.approx((10000 * 3.0 + 2000 * 15.0) / 1e6 * u, abs=0.01), "booked = billed"
        assert M._flash_cells() == (3.0, 15.0) and core.S("PRICE_GEM_FLASH_IN", float) == 3.0 and core.S("PRICE_GEM_PRO_OUT", float) == 18.0 and (TG.price_in(), TG.price_out()) == (2.0, 36.0), "and the plan reads the same"
        assert (LK.plan_usd(), LK.usd(), SL.usd("pic_google"), core.S("PRICE_GEM_IMAGE_USD", float)) == pytest.approx(tuple(2 * x for x in was)), "a picture: in the plan, at the door, the older road's cell"
        _paid_road(monkeypatch, _answer("paid", usd=0.05, data=b"png")); SL.buy("pic_google", "a kettle", "SHQ2", str(tmp_path / "p.png")); assert float(rows("SHQ2")[0]["inr"]) == pytest.approx(0.10 * u, abs=0.01)

def test_a_lower_price_is_taken_over_too_and_the_page_is_read_once_a_week(google):
    look(MON); n = google["asked"]; google["text"] = page(flash=.5)
    assert look("2027-01-12T06:00:00Z") == "" and look("2027-01-17T23:00:00Z") == "" and google["asked"] == n
    assert "50 percent less for the looks" in look(NEXT_MON)
    with at(NEXT_MON): assert M._gem_prices("gem_flash", FLASH)[:2] == (.75, 3.75)

def test_a_price_named_ahead_counts_from_its_own_day_without_a_word(google, setting):
    google["text"] = page(flash=1.2); assert "20 percent more" in look("2026-12-29T06:00:00Z")
    with at("2026-12-31T23:59:59Z"): assert M._gem_prices("gem_flash", FLASH)[:2] == pytest.approx((.9, 4.5)) and M._flash_cells() == pytest.approx((.9, 4.5))
    with at("2027-01-01T00:00:00Z"): assert M._gem_prices("gem_flash", FLASH)[:2] == pytest.approx((1.8, 9.0)) and M._flash_cells() == pytest.approx((1.8, 9.0)) and TG.price_out() == 18.0
    assert look("2027-01-01T06:00:00Z") == "" and len(told()) == 1 and core.S("PRICE_GEM_FLASH_OUT", float) == 9.0, "read again on that day, two readings within one week; the older cells follow"

@pytest.mark.parametrize("times,then", [(1.0, 1.5), (4.0, 3.0)])
def test_a_step_we_know_of_stays_when_the_page_no_longer_names_it(google, times, then):
    plain = lambda k: page().replace(dated(.75, 1.5), f"${.75 * k:g}").replace(dated(3.75, 7.5), f"${3.75 * k:g}")
    google["text"] = plain(times); look("2026-12-28T06:00:00Z")
    with at("2026-12-28T06:00:00Z"): assert M._gem_prices("gem_flash", FLASH)[0] == .75 * times
    with at("2027-01-01T00:00:01Z"): assert M._gem_prices("gem_flash", FLASH)[0] == then, "never cheaper than the page's last word"
    google["text"] = plain(2.0); look("2027-01-01T06:00:00Z")
    with at("2027-01-01T06:00:00Z"): assert M._gem_prices("gem_flash", FLASH)[0] == 1.5, "read again on that day: the page decides"

@pytest.mark.parametrize("bad", [None, "A page that says the same every day.", "x40", "/40"])
def test_a_page_that_cannot_be_right_changes_nothing_and_is_told_after_two_weeks_once(google, bad):
    look(MON); before = {k: core.S(k) for k in ("MODEL_PRICES", "PRICE_GEM_FLASH_IN", "PRICE_GEM_PRO_IN", "PRICE_GEM_TTS_OUT", "PRICE_GEM_IMAGE_USD")}
    google["text"] = page(40, 40, 40, 40) if bad == "x40" else page(1 / 40, 1 / 40, 1 / 40, 1 / 40) if bad == "/40" else bad
    for d in range(18, 32): assert look(f"2027-01-{d:02d}T06:00:00Z") == ""
    assert not told() and {k: core.S(k) for k in before} == before
    with at("2027-01-31T06:00:00Z"): assert SL._today("pic_google") == 1.0
    for d in range(1, 6): look(f"2027-02-{d:02d}T06:00:00Z")
    r, = told(); assert "no price that can be right for the looks at pictures and films, the second judge, Google's voice, the pictures" in r["text"]
    google["text"] = page(); look("2027-02-06T06:00:00Z"); assert json.loads(core.S("PRICES_LISTED"))["google"]["read"] == "2027-02-06" and len(told()) == 1

def test_the_tick_asks_it_beside_fals_list_and_without_a_key_nothing_is_asked(google, monkeypatch):
    import inspect; src = inspect.getsource(MG); assert src.index("SCTP.prices()") < src.index("GPR.read()") < src.index("if SH2.due()")
    monkeypatch.delenv("GEMINI_KEY"); assert look(MON) == "" and not google["asked"]


# ------------------------------------------------------------------ 17b: the counted balances are the sellers' own
def _row(k): return {r["id"]: r for r in DS._balance_rows()}[k]

def test_fals_own_figure_is_the_count_every_day_and_a_recharge_there_needs_no_tap(setting, monkeypatch):
    from whatifs import unwatched as UNW
    setting("USD_INR", "100"); core.cost("image", "fal", 1, 3.0, "EPB1"); core.flush_costs(); left = [12.5]; monkeypatch.setenv("FAL_KEY", "made-up"); monkeypatch.setattr(SC, "fal_balance", lambda: left[0])
    with at(MON): assert G._balance("fal") is None and _row("fal")["v"] is None; UNW.balances(); assert G._balance("fal") == pytest.approx(12.5), "no recharge was ever told: fal says it itself"
    NT.send("topup", "Recharge fal soon.", dedupe_key="topup|x"); left[0] = 52.5
    with at("2027-01-12T06:00:00Z"):
        UNW.balances(); r = _row("fal"); assert r["v"] == 52.5 and r["note"] == "fal's own figure, read on 12 Jan, less what was paid since." and not [x for x in NT.open_rows() if x["kind"] == "topup"]
        core.cost("image", "fal", 1, 2.0, "EPB1"); core.flush_costs(); assert _row("fal")["v"] == 50.5, "between two readings the book counts on"
    left[0] = None
    with at("2027-01-13T06:00:00Z"): UNW.balances(); assert _row("fal")["v"] == 50.5 and "Counted by the pipeline" in _row("fal")["note"], "it does not answer: our count stands"

@pytest.mark.parametrize("k,prov", [("google", "google"), ("claude", "anthropic")])
def test_where_no_program_may_read_it_one_number_on_the_card_sets_it_from_zero_up(setting, k, prov):
    setting("USD_INR", "100"); core.cost("x", prov, 1, 7.0, "EPB2"); core.flush_costs()
    for typed in ("33.4", "0.40", "0"):
        assert DS.funded(k, typed)[0] and _row(k)["v"] == pytest.approx(float(typed)), typed
    assert not DS.funded(k, "-1")[0] and not DS.funded(k, "1001")[0] and not DS.funded("github", "0")[0]

def test_the_card_asks_for_the_number_alone():
    page_ = open("mission_control/mission_control.html", encoding="utf-8").read(); f = page_.split("async function fund(id)")[1].split("document.addEventListener")[0]
    assert "const okc = !gh || await confirmSheet(" in f and 'raw === ""' in f and "0 to 1,000" in f

def test_an_open_free_claude_line_is_named_so_it_is_not_typed_with_the_rest(setting, monkeypatch):
    from whatifs.org import finance as FIN
    setting("USD_INR", "100"); monkeypatch.setattr(FIN, "lane", lambda now=None: {"left_inr": 4000.0}); monkeypatch.setattr(G, "runway_days", lambda p: 30); assert DS.funded("claude", "5")[0]
    assert "Leave the free credit out (USD 40.00 by our count)" in _row("claude")["hint"] and _row("claude")["v"] == pytest.approx(45)


# ------------------------------------------------------------------ B19: the pipeline's own memory says the name and the kind its cells say
def test_the_memory_follows_the_cell_of_the_channels_name_and_its_kind(setting):
    from whatifs.org import palace as PAL
    raw = open("whatifs/org/seed/owner.json", encoding="utf-8").read() + open("whatifs/org/seed/golden.json", encoding="utf-8").read(); from whatifs import truth as TRU
    assert not [n for n in TRU.PERSONAL if n.lower() in raw.lower()], "no name stands in a seed file"
    setting("STORY_ON", "TRUE"); PAL.ensure_seed(); assert PAL.seed_issues() == []; one = next(r for r in PAL.rows() if "owner.concept" in str(r["body_ref"])); assert core.CHANNEL_TOKEN in one["title"] and core.CHANNEL_IS in one["summary"], "the row holds the word, never a name"
    for name in ('A "New" Name', "Another Name"):
        setting("CHANNEL_NAME", name); said = _handed(PAL); assert name in said and core.channel_is() in said and "<<" not in said, "what a writer is handed follows the cells at once"
    setting("STORY_ON", "FALSE"); assert core.channel_is() in _handed(PAL) and "3D" not in core.channel_is() and PAL.ensure_seed()["updated"] == 0

def _handed(PAL):
    """That row as the palace hands it to a department's writer."""
    r = next(x for x in PAL.rows() if "owner.concept" in str(x["body_ref"])); return PAL.playbook(r["departments"][0], rs=[r], record=False)["text"]


# ------------------------------------------------------------------ B13: an empty or restored Sheet starts the new channel, nothing of the old one
def test_an_empty_sheet_makes_a_story_of_the_new_channel_and_nothing_of_the_old_one(monkeypatch):
    from whatifs import dash as D, formats as F, manage as MG, notify as NT, publicdoor as DOOR, release as REL, shorts2 as SH, storyrun as RUN, storyshort as STY
    st = core.store(); st.replace("Settings", []); core._settings_cache = None; MG.setup(); core._settings_cache = None
    assert {k: core.S(k) for k in RULED} == RULED
    assert STY.on() and F.short_shares() == {"D": 100} and core.channel_name() == core.DEFAULTS["CHANNEL_NAME"][0] and "3D" in core.channel_is()
    assert not DOOR.may_start("long")[0] and D._sheet_line() == "" and "#science" not in REL.hashtags(5)
    assert not [r for r in st.rows("Owner_Actions") if "shapes" in str(r["text"])], "no card about the older forms"
    seen = []; monkeypatch.setattr(RUN, "run", lambda *a, **k: seen.append("story") or {"status": "HELD"}); monkeypatch.setattr(SH, "cadence", lambda *a, **k: (True, "")); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    SH.run(force=True, publish=False); assert seen == ["story"], "the next Short is a story"
    MG.tick(); core._settings_cache = None; assert F.short_shares() == {"D": 100}, "no later look moves it back"

RULED = {"STORY_ON": "TRUE", "STORY_NEW_TITLE_ON": "TRUE", "FREE_MOTION_ON": "FALSE", "MAKER_LINE_ON": "FALSE", "POST_BY_HAND_ON": "TRUE", "POST_BY_HAND_H": "24", "HD_GATE_ON": "TRUE", "ELEVEN_STABILITY": "0.3", "MODEL_AUTO_UPGRADE_ON": "FALSE",
         "SHORT_HASHTAGS": "#whatif", "SHORT_SHARE_D": "100", "SHORT_SHARE_S1": "0", "SHORT_SHARE_S2": "0", "SHORT_SHARE_S3": "0", "SHORT_SHARE_A": "0", "SHORT_SHARE_B": "0", "SHORT_SHARE_C": "0",
         "JURY_COMMENT_ON": "FALSE", "CTA_JURY_ON": "FALSE", "VIEWER_QUESTIONS_ON": "FALSE", "IG_TRIAL_REELS_ON": "FALSE", "VOICE_TRIAL_ON": "FALSE", "WEEK_PICK_ON": "FALSE", "AUTO_MERGE_REPAIRS": "FALSE", "STORY_JUDGE_SPLIT_ON": "FALSE"}      # each a ruling of the desk

def test_the_older_road_by_name_still_gets_its_own_forms(setting):
    from whatifs import formats as F, manage as MG
    setting("STORY_ON", "FALSE"); setting("SHORT_SHARE_D", "100"); setting("JOB3_SHORTS_DONE", ""); MG.j3_short_formats(core.store()); assert F.short_shares() == {"A": 42, "B": 25, "C": 33}, "a form whose sheet is not filed waits"


# ------------------------------------------------------------------ the two small ones: words and thinking of the picture model; what Shorts earn from February on
@pytest.mark.parametrize("out,thought,want", [(1120, 0, 1120 * 30e-6), (1120, 480, 1120 * 30e-6 + 480 * 7.5e-6), (1300, 100, 1120 * 30e-6 + 280 * 7.5e-6), (500, 0, 500 * 30e-6)])
def test_the_picture_models_words_and_thinking_are_booked_at_their_own_price(out, thought, want):
    from whatifs import samplekinds as SK
    assert SK._usd("pic_google", "x", {"usage": {"total_output_tokens": out, "total_thought_tokens": thought, "total_input_tokens": 1000}}) == pytest.approx(want + 1000 * 1.5e-6)

def test_the_scoreboard_says_when_shorts_earn_and_what_keeps_the_channel_active(setting):
    from whatifs import scoreboard as SB
    setting("STRATEGY_ON", "TRUE"); setting("YPP_KEEP", core.DEFAULTS["YPP_KEEP"][0]); core.store().append("Scoreboard", [{"date": "2026-12-28", "subs": 10, "hours": 1, "shorts_90": 900}])
    s = SB.line(dt.datetime(2026, 12, 28, 6, tzinfo=dt.timezone.utc)); after = SB.line(dt.datetime(2027, 2, 2, 6, tzinfo=dt.timezone.utc))
    assert "From Mon 1 Feb 2027 Shorts earn only in a month with 10,000,000 counted Shorts views in the last 90 days; long films are not touched by that." in s and "Now Shorts earn only in a month with" in after
    for x in (s, after): assert "stays in the programme with 1,000 long watch hours in 12 months, or 1,000,000 Shorts views in 90 days, or 2 long films or 5 Shorts every 90 days" in x
    for bad in ("", "[]", "{", '{"from": "x"}'): setting("YPP_KEEP", bad); assert "Shorts earn" not in SB.line(dt.datetime(2026, 12, 28, 6, tzinfo=dt.timezone.utc))
