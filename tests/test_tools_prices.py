"""TOOLS 5 (22 Dec 2026): every price the money door counts with has a source and a day; one older than 45 days is read again free on its maker's page; a rise
counts from that day. Fake mode: every page is planted, in the makers' own words as read on 22 Dec 2026."""
import datetime as dt, json
import pytest
from whatifs import core, drift as DR, looks as LK, makers as MK, models as M, pricebook as PB, samplekinds as SK
D0, LATE = dt.datetime(2026, 12, 22, 6, tzinfo=dt.timezone.utc), dt.datetime(2027, 2, 8, 6, tzinfo=dt.timezone.utc)      # the day the book was read; 48 days later
C = "clau" + "de-"; FAMILY = {f: f"{C}{f}-5-{1 if f == 'fable' else 5}" for f in ("fable", "opus", "sonnet", "haiku")}      # what tab Models says answers
MODELS = {**FAMILY, "gem_pro": "gem" + "ini-3.1-pro-preview", "gem_flash": "gem" + "ini-3.8-flash", "gem_tts": "gem" + "ini-3.8-flash-tts", "gem_image": "gem" + "ini-3.1-flash-image"}
FAST = "Fast mode pricing\nModel Input Output\nClaude Opus 5.5 $8 USD / MTok $40 USD / MTok\nClaude Opus 5 $10 USD / MTok $50 USD / MTok\n"
BASE = """Model pricing
Name Input Output 5m writes 1h writes Hits and refreshes
Claude Haiku 5.5 For high-volume tasks
$0.10 / MTok for prompts up to 100,000 tokens
$0.50 / MTok
$0.125 / MTok
$0.20 / MTok
$0.01 / MTok
$0.50 / MTok for prompts over 100,000 tokens
$2.50 / MTok
Claude Fable 5.1
$10 / MTok
$50 / MTok
$12.50 / MTok
$20 / MTok
$0.25 / MTok
Claude Opus 5.5
$4 / MTok
$20 / MTok
$5 / MTok
$8 / MTok
$0.20 / MTok
Claude Opus 5
$5 / MTok
$75 / MTok
$18.75 / MTok
$30 / MTok
$1.50 / MTok
Claude Sonnet 5.5
$2 / MTok
$10 / MTok
$2.50 / MTok
$4 / MTok
$0.10 / MTok
"""
TAIL = "The Batch API allows asynchronous processing of large volumes of requests with a 50 percent discount on both input and output tokens.\nName Input Output\nClaude Opus 5.5\n$2 / MTok\n$10 / MTok\nOn the Claude API, web search costs $10 USD per 1,000 searches , plus standard token costs.\n"
def _gem(mid, i, o): return f"## A model {{#{mid}}}\n*[`{mid}`](/docs/models/{mid})*\nStandard\nInput price\nFree of charge\n{i}\nOutput price (including thinking tokens)\nFree of charge\n{o}\nContext caching price\n$0.075\nBatch\nInput price\n$0.01\nOutput price\n$0.02\n"
def _step(a, b, x=""): return f"${a:.2f}{x} through December 31, 2026.\n${b:.2f}{x} starting January 1, 2027."
GOOGLE = (_gem(MODELS["gem_flash"], _step(.75, 1.5), _step(3.75, 7.5)) + _gem(MODELS["gem_pro"], "$2.00, prompts <= 200k tokens\n$4.00, prompts > 200k tokens", "$12.00, prompts <= 200k tokens\n$18.00, prompts > 200k")
          + _gem(MODELS["gem_tts"], _step(.5, 1, " (text)"), _step(9, 18, " (audio)")) + _gem("gem" + "ini-2.5-pro-preview-tts", "$1.00 (text)", "$20.00 (audio)")
          + _gem(MODELS["gem_image"], "$0.50 (text/image)", "$3 (text and thinking)\n$60.00 (images)\nEquivalent to $0.045 per 0.5K image\n$0.067 per 1K image,") + _gem(SK.KINDS["pic_google"]["model"], "$1.50", "$7.50 (text)\n$30.00 (images)\nEquivalent to $0.0336 per 1K image,")
          + _gem(SK.KINDS["clip_omni_720_3s"]["model"], "$1.50", "$12.00 (video)") + "* this equates to an effective price of\napproximately $0.07 per second (~$0.70 for a 10s clip)\n")
HUB = "Operating system Billing SKU Per-minute rate (USD)\nLinux 1-core (x64) actions_linux_ slim $0.002\nLinux 2-core (x64) actions_linux $0.006\nLinux 2-core (arm64) actions_linux_arm $0.005\n"
def _sec(*p): return "Video costs " + " , ".join(f"${x:g} per second at {s}" for s, x in p) + " ."
FAL = {"fal-ai/flux/schnell": "Your request will cost $ 0.003 per megapixel .", "fal-ai/flux-pro/v1.1": "Your request will cost $ 0.04 per megapixel .", "elevenlabs/tts/eleven-v4": "Your request will cost $ 0.08 per 1000 character .",
       "elevenlabs/tts/eleven-v4-turbo": "Your request will cost $ 0.04 per 1000 character .", "elevenlabs/sound-effects/v3": "Your request will cost $ 0.002 per second .", "elevenlabs/music/v2.5": "Your request will cost $0.6 per output audio minute.",
       "fal-ai/mmaudio-v2": "Your request will cost $ 0.001 per second .", "heygen/heygen-video/image-to-video": "Video costs $0.02 per second at 480p , $0.035 per second at 768p , and $0.075 per second at 1080p and 2K .",
       "minimax/h3/image-to-video": _sec(("480p", .05), ("768p", .06), ("2K", .13), ("4K", .16)), "minimax/h3-max/image-to-video": _sec(("480p", .05), ("768p", .08), ("1080p", .16)), "minimax/h3-max-turbo/image-to-video": _sec(("480p", .025), ("768p", .04), ("1080p", .08)),
       "minimax/h3-max/reference-to-video": "output duration at $0.05 per second for 480p , $0.08 for 768p , and $0.16 for 1080p .", "fal-ai/kling-video/o3/standard/image-to-video": "Pricing Audio off Audio on Per second $0.084 $0.112 5s example $0.42 $0.56",
       "fal-ai/pixverse/v6/image-to-video": "360p: $0.025 / $0.035 ; 540p: $0.035 / $0.045 ; 720p: $0.045 / $0.060 ; 1080p: $0.090 / $0.115 ."}
HEYGEN = "heygen/heygen-video/image-to-video"

@pytest.fixture(autouse=True)
def _live(setting, monkeypatch):
    for k in ("FAL_HERO_MODEL", "FAL_LIVING_MODEL", "PRICE_KLING_USD", "PRICE_LIVING_USD"): setting(k, core.DEFAULTS[k][0])      # conftest keeps the older tests on the older clip models
    setting("CLIP_MODELS", json.dumps([{**r, "read": "2026-12-22"} for r in json.loads(core.DEFAULTS["CLIP_MODELS"][0])])); setting("DRIFT_ON", True); monkeypatch.setattr(DR, "_current", lambda: dict(MODELS)); monkeypatch.setattr(PB, "now_utc", lambda: LATE)

def net(anth=BASE + FAST + TAIL, google=GOOGLE, hub=HUB, dead=(), **fal):
    """The makers' pages; asked = every address read. A page in `dead` does not answer."""
    pages = {**FAL, **{k.replace("__", "/"): v for k, v in fal.items()}}
    def fetch(url):
        fetch.asked.append(url)
        if any(d in url for d in dead): raise RuntimeError("404 not found")
        return anth if "claude.com" in url else google if "google" in url else hub if "github" in url else pages[url.split("/models/", 1)[1]]
    fetch.asked = []; return fetch

def _cards(key="prices|"): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(key)]
def _read(): return json.loads(core.S("PRICE_READ") or "{}")


# ------------------------------------------------------------------ every price has a source and a day
def test_every_price_the_money_door_counts_with_has_a_source_and_a_day():
    """A new PRICE_ cell, a new maker or a new clip row without them is red here."""
    want = {k for k in core.DEFAULTS if k.startswith("PRICE_") and k not in ("PRICE_READ", "PRICE_READ_ON", "PRICE_AGE_D")} | {"USD_INR", "MACHINE_RATES", "ANTH_SEARCH_USD"} | set(SK.KINDS)
    have = {k.split(":")[0] for k in PB.BOOK} | set(PB.SAME) | set(PB.WATCHED) | set(PB.OURS); assert sorted(want - have) == [] and sorted(have - want) == []
    for k, (page, how, per) in PB.BOOK.items(): assert page.startswith("https://") and how and per > 0 and PB.day_of(k) == dt.date(2026, 12, 22), k
    assert set(PB.SAME.values()) <= set(PB.BOOK) and set(PB.WATCHED.values()) <= {r["id"] for r in DR.BOOK if r["probe"]} and all(len(v) > 20 for v in PB.OURS.values())
    for r in json.loads(core.DEFAULTS["CLIP_MODELS"][0]): assert r["page"].startswith("https://") and dt.date.fromisoformat(r["read"]), r["id"]

def test_the_book_of_outside_things_reads_them_every_week():
    r = next(r for r in DR.BOOK if r["probe"] is PB.probe); assert r["when"] == "weekly" and r["watch"] == "tools" and {"docs.github.com", "platform.claude.com", "ai.google.dev", "fal.ai"} <= set(r["hosts"])
    assert (core.DEFAULTS["PRICE_READ_ON"][0], core.DEFAULTS["PRICE_AGE_D"][0]) == ("TRUE", "45")

def test_a_young_price_is_not_read_again():
    f = net(); s, note = PB.probe(now=D0 + dt.timedelta(days=30), fetch=f); assert s == "ok" and f.asked == [] and "none is older" in note

def test_an_old_price_is_read_again_free_and_only_its_day_moves_when_the_page_says_the_same():
    before = {k: core.S(k) for k in core.DEFAULTS if k.startswith("PRICE_") and k != "PRICE_READ"}; f = net(); s, note = PB.probe(now=LATE, fetch=f)
    assert s == "ok" and len(f.asked) == len(set(f.asked)), "each page is read once"; assert {k: core.S(k) for k in before} == before and _cards() == [] and MK.times("clip_heygen_768_5s") == 1.0
    assert sorted(set(PB.BOOK) - set(_read())) == ["PRICE_GEM_FLASH_IN", "PRICE_GEM_FLASH_OUT", "PRICE_GEM_TTS_IN", "PRICE_GEM_TTS_OUT"], "all but the four that nothing counts with since 1 January"; assert all(v["on"] == "2027-02-08" for v in _read().values())
    assert all(r["read"] == "2027-02-08" for r in json.loads(core.S("CLIP_MODELS")))
    f2 = net(); assert PB.probe(now=LATE + dt.timedelta(days=7), fetch=f2)[0] == "ok" and f2.asked == []

def test_switched_off_reads_nothing(setting):
    setting("PRICE_READ_ON", False); f = net(); assert PB.probe(now=LATE, fetch=f)[0] == "ok" and f.asked == []

def test_offline_no_page_is_read():
    with pytest.raises(RuntimeError, match="no live look"): PB.probe(now=LATE)


# ------------------------------------------------------------------ a rise counts from that day
def test_a_dearer_text_model_is_counted_from_that_day_and_he_is_told_once():
    up = net(anth=BASE.replace("Claude Opus 5.5\n$4 / MTok\n$20", "Claude Opus 5.5\n$5 / MTok\n$25").replace("$25 / MTok\n$5 / MTok\n$8 / MTok\n$0.20", "$25 / MTok\n$6.25 / MTok\n$10 / MTok\n$0.25") + FAST + TAIL)
    PB.probe(now=LATE, fetch=up); assert (core.S("PRICE_OPUS_IN", float), core.S("PRICE_OPUS_OUT", float)) == (5.0, 25.0) and M._family_prices("opus")["in"] == 5.0 and core.S("PRICE_SONNET_IN", float) == 2.0
    c = _cards(); assert len(c) == 1 and "+25%" in c[0]["text"] and "Anthropic" in c[0]["text"] and "money limit stays" in c[0]["text"] and "Nothing for you to do" in c[0]["text"]
    PB.probe(now=LATE + dt.timedelta(days=7), fetch=up); assert len(_cards()) == 1

def test_the_fast_table_and_the_batch_table_are_never_taken_for_the_price():
    """Seen live on 22 Dec 2026: the same page prices the same model twice as high in its fast table and half as high in its batch table."""
    PB.probe(now=LATE, fetch=net(anth=FAST + TAIL + BASE)); assert core.S("PRICE_OPUS_IN", float) == 4.0 and "PRICE_OPUS_IN" in _read()
    core.set_setting("PRICE_READ", "{}"); PB.probe(now=LATE, fetch=net(anth=FAST + TAIL)); assert core.S("PRICE_OPUS_IN", float) == 4.0 and "PRICE_OPUS_IN" not in _read() and "ANTH_SEARCH_USD" in _read()

def test_a_doubled_clip_price_reaches_the_plan_the_door_and_the_books_and_is_not_forgotten_by_the_weekly_list(monkeypatch):
    from whatifs import scout as SC
    was, b = LK.clip_usd(), MK.bound("clip_heygen_768_5s"); PB.probe(now=LATE, fetch=net(**{HEYGEN.replace("/", "__"): FAL[HEYGEN].replace("0.035", "0.07")}))
    assert MK.times("clip_heygen_768_5s") == pytest.approx(2.0) and MK.bound("clip_heygen_768_5s") == pytest.approx(2 * b) and LK.clip_usd() == pytest.approx(2 * was)
    r = next(r for r in json.loads(core.S("CLIP_MODELS")) if r["id"] == HEYGEN); assert r["usd_s"]["768p"] == 0.07 and r["usd_s"]["480p"] == 0.02
    assert (core.S("PRICE_KLING_USD", float), core.S("PRICE_LIVING_USD", float)) == (0.35, 0.35); assert len(_cards()) == 1 and "+100%" in _cards()[0]["text"] and "HeyGen" in _cards()[0]["text"]
    monkeypatch.setattr(SC, "fal_prices", lambda ids: {HEYGEN: {"unit_price": 0.04, "unit": "seconds"}}); MK.prices(LATE); assert MK.times("clip_heygen_768_5s") == pytest.approx(2.0), "the list's first figure is its base, not a fall"
    MK.prices(LATE); assert MK.times("clip_heygen_768_5s") == pytest.approx(2.0)

def test_a_rise_the_weekly_list_followed_already_is_not_counted_twice(setting):
    m = "fal-ai/flux/schnell"; setting("MAKER_PRICES", json.dumps({m: {"base": 0.003, "unit": "megapixels", "typed": 0.003, "x": 2.0, "on": "2027-01-10"}})); setting("PRICE_STILL_PER_MP", "0.006")
    PB.probe(now=LATE, fetch=net(**{m.replace("/", "__"): FAL[m].replace("0.003", "0.006")})); assert MK.times("pic_plain") == 2.0 and _cards() == []

def test_a_cheaper_page_never_lowers_the_count():
    PB.probe(now=LATE, fetch=net(**{"elevenlabs__tts__eleven-v4": FAL["elevenlabs/tts/eleven-v4"].replace("0.08", "0.05")})); assert core.S("PRICE_ELEVEN_V4_USD_1K", float) == 0.08 and _cards() == []
    assert _read()["PRICE_ELEVEN_V4_USD_1K"] == {"on": "2027-02-08", "said": 0.05}

def test_a_price_three_times_away_is_not_followed_and_is_said_with_the_one_thing_to_do():
    PB.probe(now=LATE, fetch=net(**{"elevenlabs__tts__eleven-v4": FAL["elevenlabs/tts/eleven-v4"].replace("0.08", "0.8")})); assert core.S("PRICE_ELEVEN_V4_USD_1K", float) == 0.08 and "PRICE_ELEVEN_V4_USD_1K" not in _read()
    c = _cards(); assert len(c) == 1 and "Open Claude" in c[0]["text"] and "fal.ai/models/elevenlabs/tts/eleven-v4" in c[0]["text"]

def test_the_step_of_the_first_of_january_is_read_by_its_day():
    """The page prints both prices with their days: before the day the next one is checked, after it the old one is dead and never raised again."""
    s = D0 - dt.timedelta(days=2)
    for k in PB.BOOK: assert PB.count(k) > 0, k
    pg = GOOGLE; assert PB.figure("PRICE_GEM_FLASH_IN", pg, s.date()) == 0.75 and PB.figure("PRICE_GEM_FLASH_IN_2027", pg, s.date()) == 1.5 and PB.figure("PRICE_GEM_TTS_OUT", pg, s.date()) == 9.0 and PB.figure("PRICE_GEM_TTS_OUT_2027", pg, s.date()) == 18.0
    PB.probe(now=LATE, fetch=net()); assert core.S("PRICE_GEM_FLASH_IN", float) == 0.75 and _cards() == []
    PB.probe(now=LATE + dt.timedelta(days=46), fetch=net(google=GOOGLE.replace("$1.50 starting", "$2.00 starting"))); assert core.S("PRICE_GEM_FLASH_IN_2027", float) == 2.0 and M._flash_cells(LATE)[0] == 2.0 and core.S("PRICE_GEM_FLASH_IN", float) == 0.75

def test_a_price_row_of_one_model_is_read_again_too(setting):
    mid = MODELS["gem_flash"]; row = {"in": 0.75, "out": 3.75, "read": 0.1, "then": {"from": "2027-01-01", "in": 1.5, "out": 7.5, "read": 0.1}, "url": "https://aistudio.google.com/docs/pricing", "at": "2026-12-10"}
    setting("MODEL_PRICES", json.dumps({mid: row, FAMILY["opus"]: {"in": 4, "out": 20, "at": "2027-02-01", "url": PB.ANTH}})); PB.probe(now=LATE, fetch=net(google=GOOGLE.replace("$7.50 starting", "$9.00 starting")))
    r = json.loads(core.S("MODEL_PRICES")); assert r[mid]["at"][:10] == "2027-02-08" and DR._row_of(mid)["out"] == 9.0 and DR._row_of(mid)["in"] == 1.5 and r[FAMILY["opus"]]["at"] == "2027-02-01"

def test_a_row_three_times_away_is_neither_followed_nor_called_read(setting):
    mid = MODELS["gem_pro"]; setting("MODEL_PRICES", json.dumps({mid: {"in": 2.0, "out": 12.0, "at": "2026-12-10", "url": PB.GOOGLE}})); far = GOOGLE.replace("$12.00, prompts", "$50.00, prompts")
    PB.probe(now=LATE, fetch=net(google=far)); r = json.loads(core.S("MODEL_PRICES"))[mid]; assert r["out"] == 12.0 and r["at"] == "2026-12-10"

def test_a_dearer_machine_minute_is_counted():
    PB.probe(now=LATE, fetch=net(hub=HUB.replace("actions_linux $0.006", "actions_linux $0.008"))); assert core.S("MACHINE_RATES") == "std=0.008,slim=0.002" and len(_cards()) == 1 and "GitHub" in _cards()[0]["text"]

def test_a_maker_the_pipeline_found_is_read_again_too(setting):
    mid = "newmaker/newclip/image-to-video"; setting("MAKERS_FOUND", json.dumps({mid: {"job": "clip", "model": mid, "bound": 0.15, "args": {}, "start": "image_url", "secs": 5, "size": "768p", "on": "2026-12-24"}})); setting("SHORT_CLIP_KIND", mid)
    try:
        assert MK.learn(mid) and MK.bound(mid) == 0.15; PB.probe(now=LATE, fetch=net(**{mid.replace("/", "__"): _sec(("480p", .02), ("768p", .045))})); assert MK.bound(mid) == pytest.approx(0.225)
    finally: MK.forget(mid)


# ------------------------------------------------------------------ a page that cannot be read
def test_a_dead_page_leaves_its_prices_and_their_days_and_the_others_are_read():
    PB.probe(now=LATE, fetch=net(dead=("fal.ai",))); assert "PRICE_OPUS_IN" in _read() and "PRICE_STILL_PER_MP" not in _read() and core.S("PRICE_STILL_PER_MP", float) == 0.003 and _cards() == []

def test_no_page_at_all_is_a_blind_look():
    s, note = PB.probe(now=LATE, fetch=net(dead=("http",))); assert s == "blind" and _read() == {}

def test_a_price_nobody_can_read_for_weeks_is_one_card_a_quarter_with_the_one_thing_to_do():
    f = net(hub="Prices moved to another page"); PB.probe(now=LATE, fetch=f); assert _cards() == []
    t = dt.datetime(2027, 3, 1, 6, tzinfo=dt.timezone.utc); PB.probe(now=t, fetch=f); PB.probe(now=t + dt.timedelta(days=7), fetch=f); c = _cards()
    assert len(c) == 1 and "Open Claude" in c[0]["text"] and "docs.github.com" in c[0]["text"] and "2026-12-22" in c[0]["text"]
    PB.probe(now=t + dt.timedelta(days=40), fetch=f); assert len(_cards()) == 2
