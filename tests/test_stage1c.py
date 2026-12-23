"""DUET JOB 38 - STAGE 1C (20 Dec 2026): five gaps found on 20 Dec. Each item's tests are RED on the code before its commit and GREEN after.
Fake mode only (WI_FAKE=1): no key, no network, nothing bought."""
import datetime as dt
from whatifs import core, ypp

NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone.utc)


# ---------------- 1 (G1): Shorts views read in any case. Google's dimension docs list creatorContentType's value as SHORTS; rows typed either way
# count their views as Shorts views and leave their minutes out of the long-form hours.
def _reply(kind):
    def q(start, end, metrics, dims="creatorContentType"):
        if "Minutes" in metrics: return {"rows": [["videoOnDemand", 600.0, 3, 1], [kind, 6000.0, 2, 0]]}
        return {"rows": [[kind, 900], ["videoOnDemand", 40]]}
    return q


def test_1_shorts_rows_in_upper_case_count_as_shorts(monkeypatch):
    monkeypatch.setattr(ypp, "_query", _reply("SHORTS"))
    p = ypp.progress(NOW)
    assert p["shorts_views_90d"] == 900 and p["hours"] == 10.0 and p["subs"] == 4, p      # 600 long-form minutes = 10 h; the 6000 Shorts minutes stay out


def test_1_shorts_rows_in_lower_case_still_count_as_shorts(monkeypatch):
    monkeypatch.setattr(ypp, "_query", _reply("shorts"))
    p = ypp.progress(NOW)
    assert p["shorts_views_90d"] == 900 and p["hours"] == 10.0 and p["subs"] == 4, p


# ---------------- 2 (G2): no winner before its numbers exist. A Short over the public-views line waits for YouTube Analytics (48 to 72 hours late)
# and is read again on each run up to 72 hours; it is followed only when its average percentage viewed meets WINNER_APV_MIN and its Analytics
# engagedViews (loops and replays left out) clear the winner line - never on public viewCount alone.
def _winner_setup(monkeypatch, setting, ret, engaged):
    from tests.test_v12_ladder import _quiet, _short, _monitored, NOW as LNOW
    from whatifs import publish as PUB
    for k in ("WINNER_FLOOR_VIEWS", "WINNER_ENGAGED_MIN", "WINNER_APV_MIN", "WINNER_APV_MIN_C"): setting(k, core.DEFAULTS[k][0])
    _quiet(monkeypatch)
    for i in range(3): _short(f"SHO{i}", f"po{i}", 9, now=LNOW, v24=100 * (i + 1), v48=900 + 100 * i)      # the usual at 24 hours: 200 public views; each was tested by its 48th (TINY NUMBERS: one YouTube never tested is in no usual)
    _short("SHW", "pSHW", 0, now=LNOW - dt.timedelta(hours=25))
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: ret.get(vid, (None, None)))
    monkeypatch.setattr(PUB, "yt_engaged", lambda vid, s: engaged.get(vid), raising=False)
    _monitored(monkeypatch, {"yt_SHW": 5000})
    return LNOW


def _orders():
    return [q["video_key"] for q in core.store().rows("Breakout_Queue")]


def _mon(y):
    return next(r for r in core.store().rows("Monitor48") if r["yt_id"] == y)


def test_2_no_apv_yet_means_no_follow_up_and_a_waiting_state_then_one_order_once_analytics_reads_it(monkeypatch, setting):
    from whatifs import breakout as BK, ladder as LAD
    ret, engaged = {}, {}
    now = _winner_setup(monkeypatch, setting, ret, engaged)
    assert BK.monitor(now) == [] and _orders() == []                                       # 5,000 public views, 25 times the usual - but no APV yet
    assert "waiting for Analytics" in LAD.row("SHW")["note"] and _mon("yt_SHW")["wait"] == "v24", (LAD.row("SHW")["note"], _mon("yt_SHW"))
    assert BK.monitor(now + dt.timedelta(hours=2)) == [] and _orders() == []                # still unread two hours later: still waiting, nothing paid
    ret["yt_SHW"] = (0.8, 80.0); engaged["yt_SHW"] = 4000                                    # Analytics has read it: APV 80 >= 70, 4,000 engaged views
    found = BK.monitor(now + dt.timedelta(hours=4))
    assert [f["key"] for f in found] == ["SHW"] and _orders() == ["SHW"] and _mon("yt_SHW")["wait"] == "", (found, _mon("yt_SHW"))
    assert BK.monitor(now + dt.timedelta(hours=6)) == [] and _orders() == ["SHW"]           # read once: never a second order


def test_2_high_public_views_with_low_engaged_views_order_nothing(monkeypatch, setting):
    from whatifs import breakout as BK, ladder as LAD
    now = _winner_setup(monkeypatch, setting, {"yt_SHW": (0.8, 80.0)}, {"yt_SHW": 300})      # the public count is loops and replays: 300 engaged views
    assert BK.monitor(now) == [] and _orders() == []
    assert "engaged views" in LAD.row("SHW")["note"] and _mon("yt_SHW")["wait"] == "", LAD.row("SHW")["note"]


def test_2_apv_under_the_bar_orders_nothing(monkeypatch, setting):
    from whatifs import breakout as BK
    now = _winner_setup(monkeypatch, setting, {"yt_SHW": (0.8, 65.0)}, {"yt_SHW": 4000})      # WINNER_APV_MIN is 70 (core.py)
    assert BK.monitor(now) == [] and _orders() == []


def test_2_analytics_still_unread_after_72_hours_ends_the_wait_with_no_follow_up(monkeypatch, setting):
    from whatifs import breakout as BK, ladder as LAD
    now = _winner_setup(monkeypatch, setting, {}, {})
    BK.monitor(now); BK.monitor(now + dt.timedelta(hours=25))                               # the 24-hour mark, then the 48-hour mark: both wait
    assert _mon("yt_SHW")["wait"] == "v48" and _orders() == []
    BK.monitor(now + dt.timedelta(hours=48))                                                # 73 hours after it went up
    assert _orders() == [] and _mon("yt_SHW")["wait"] == "" and "72 hours" in LAD.row("SHW")["note"], LAD.row("SHW")["note"]


# ---------------- 3 (G3): same situation, same outcome. Each form D brief carries ONE outcome, the least used in the channel's last 8 Shorts (ties in
# the order of formats.OUTCOMES); a winner's follow-up gets a different outcome from its winner and keeps its series frame.
FOUR = ("does not survive", "survives", "a twist", "partly survives")


def _made_short(sid, outcome, fmt="D", n=0):
    core.store().append("Specials", [{"ts": core.iso(NOW + dt.timedelta(minutes=n)), "id": sid, "kind": "short", "title": "Your bath is BOILING", "format": fmt,
                                      "status": "POSTED", "made": core.iso(NOW + dt.timedelta(minutes=n)), "premise": "p" + sid, "hook": "you_pov", "outcome": outcome}])


def test_3_four_form_d_briefs_in_a_row_carry_four_different_outcomes():
    from whatifs import formats as FMT, shorts2 as SH2
    assert FMT.OUTCOMES == FOUR
    got = []
    for i in range(4):
        o = SH2.outcome_for("D", None)
        b = FMT.short_brief("D", "you_pov", [], outcome=o)
        assert FMT.outcome_words(o) in b and "OUTCOME" in b, (o, b[-600:])
        got.append(o); _made_short(f"SD{i}", o, n=i)
    assert got == list(FOUR), got                                                            # least used first; ties in that order
    _made_short("SD4", "survives", n=4); _made_short("SD5", "a twist", n=5); _made_short("SD6", "a twist", n=6)
    assert SH2.outcome_for("D", None) == "does not survive"                                   # 1 against 2, 3 and 1: the first of the least used
    assert SH2.outcome_for("A", None) == ""                                                  # only form D carries one


def test_3_a_follow_up_gets_a_different_outcome_from_its_winner():
    from whatifs import shorts2 as SH2
    for i, o in enumerate(("does not survive", "a twist", "partly survives")): _made_short(f"SO{i}", o, n=i)
    _made_short("SWIN", "survives", n=5)
    for i, o in enumerate(("does not survive", "a twist", "partly survives")): _made_short(f"SP{i}", o, n=6 + i)
    topic = {"premise": "pSWIN", "origin": "breakout", "follow_of": "SWIN", "frame": "Your bath is BOILING", "used": []}
    assert SH2.outcome_for("D", None) == "survives"                                           # the least used of the last 8 ...
    assert SH2.outcome_for("D", topic) == "does not survive"                                  # ... but never the winner's own outcome


def test_3_the_outcome_changes_only_its_own_line_the_hook_and_look_stay(monkeypatch, setting):
    from whatifs import formats as FMT, looks as LK, shorts2 as SH2, models as MD
    plain = FMT.short_brief("D", "you_pov", [])
    told = FMT.short_brief("D", "you_pov", [], outcome="a twist")
    extra = [l for l in told.splitlines() if l not in plain.splitlines()]
    assert len(extra) == 1 and extra[0].startswith("OUTCOME") and FMT.outcome_words("a twist") in extra[0], extra
    assert [l for l in told.splitlines() if l != extra[0]] == plain.splitlines()             # the hook archetype line and every other line unchanged
    assert "HOOK ARCHETYPE (for the first sentence): if_flip" in told      # DESK B3+ (pin moved BY DESIGN): you_pov is no kind of form D any more, its own first kind is told instead
    setting("SHORT_LOOK", "ink"); look = LK.look()
    _made_short("SWIN", "survives")
    seen = {}
    def stop(calls, *a, **k): seen["system"], seen["prompt"] = calls[0]["system"], calls[0]["prompt"]; raise RuntimeError("stop here")
    monkeypatch.setattr(MD, "ask_many", stop)
    topic = {"premise": "pSWIN", "origin": "breakout", "follow_of": "SWIN", "frame": "Your bath is BOILING", "used": []}
    try: SH2.write(topic, "D", "you_pov", "BRKT3", [], outcome=SH2.outcome_for("D", topic))
    except RuntimeError: pass
    assert FMT.outcome_words("does not survive") in seen["system"] and "OUTCOME" in seen["system"], seen["system"][-500:]
    assert "titled 'Your bath is BOILING'" in seen["prompt"] and "Keep its TITLE FRAME" in seen["prompt"]       # the series frame kept
    assert "ended with: you survive it" in seen["prompt"] and "a different ending" in seen["prompt"], seen["prompt"]
    assert LK.look() == look


# ---------------- 4 (G8): is it really a public Short? The API has no Shorts flag, so after a Short's upload the read-back checks what YouTube
# reads as its length (contentDetails.duration, at most formats.PLATFORM_MAX_S) and that the rendered file is vertical (read before the upload).
# A failure sends ONE card ("Short N may not show as a Short: <reason>"), never a delete.
class _Reply:
    def __init__(self, body): self.body, self.status_code = body, 200
    def json(self): return self.body


def _youtube_says(monkeypatch, duration):
    from whatifs import publish as PUB
    asked = []
    def get(url, **k):
        asked.append(url); assert "part=contentDetails" in url, url
        return _Reply({"items": [{"id": "vidS1", "contentDetails": {"duration": duration}}]} if duration else {"items": []})
    def never(*a, **k): raise AssertionError("the read-back never deletes, changes or uploads anything")
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "Bearer test"})
    monkeypatch.setattr(PUB.requests, "get", get)
    for verb in ("delete", "put", "post"): monkeypatch.setattr(PUB.requests, verb, never)
    return asked


def _cards():
    return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "short_shape"]


def test_4_a_short_that_youtube_reads_too_long_or_a_file_not_vertical_sends_one_card(monkeypatch):
    from whatifs import publish as PUB, formats as FMT
    asked = _youtube_says(monkeypatch, "PT3M5S")                                            # 185 s: over the 178 s of formats.PLATFORM_MAX_S
    why = PUB.short_readback("vidS1", (1080, 1920), "Your bath is BOILING")
    assert asked and len(why) == 1 and "185 seconds" in why[0] and f"{FMT.PLATFORM_MAX_S:.0f}" in why[0], why
    c = _cards(); assert len(c) == 1 and c[0]["text"].startswith("Short 'Your bath is BOILING' may not show as a Short: "), c
    PUB.short_readback("vidS1", (1080, 1920), "Your bath is BOILING"); assert len(_cards()) == 1         # ONE card, however often it is read
    _youtube_says(monkeypatch, "PT58S")
    why = PUB.short_readback("vidS2", (1920, 1080), "Your sky is GREEN")                    # the rendered file is wider than it is high
    assert len(why) == 1 and "not vertical" in why[0] and len(_cards()) == 2, why


def test_4_a_vertical_short_within_the_limit_or_an_unread_length_sends_no_card(monkeypatch):
    from whatifs import publish as PUB
    _youtube_says(monkeypatch, "PT2M58S")                                                   # exactly 178 s
    assert PUB.short_readback("vidS1", (1080, 1920), "T") == [] and _cards() == []
    _youtube_says(monkeypatch, "")                                                          # YouTube gave no item: unread, never a failure
    assert PUB.short_readback("vidS1", (1080, 1920), "T") == [] and _cards() == []


def test_4_the_upload_reads_the_files_shape_before_and_the_short_back_after():
    import inspect
    from whatifs import publish as PUB
    src = inspect.getsource(PUB.yt_upload)
    assert src.index("dims = _dims(path) if short else None") < src.index("def go():") < src.index("short_readback(vid, dims, title)")
    assert PUB.iso_seconds("PT1H2M3S") == 3723 and PUB.iso_seconds("PT45S") == 45 and PUB.iso_seconds("P0D") == 0 and PUB.iso_seconds("x") is None


# ---------------- 5 (G12a): rules on unchanged pages never reached R&D. A page's FIRST read (no stored baseline) sends its sentences (at most 40) to
# R&D's classification once, the same road as a changed page; later reads behave as before (only new sentences, nothing when none is new).
PAGE = "https://support.google.com/youtube/answer/1311392"


def test_5_a_pages_first_read_is_classified_once_and_its_second_read_is_not(monkeypatch):
    from whatifs import facts_watch as FW, models as M
    now = dt.datetime(2026, 11, 3, 12, 0, tzinfo=dt.timezone.utc)
    for k, v in (("FEATURE_WATCH_ON", "TRUE"), ("FACTS_WATCH_ON", "TRUE"), ("FEATURES_WEEK", ""), ("ORG_CAPS_INR", "{}"), ("FACTS_WATCH_URLS", PAGE), ("FEATURE_WATCH_URLS", "")):
        core.set_setting(k, v)
    monkeypatch.setattr(FW, "now_utc", lambda: now)
    calls = []
    def ask(key, system, prompt, **kw):
        assert key == "features"; calls.append(prompt)
        return {"changes": [{"i": 0, "class": "C", "what": "templated stories with the same outcome are not monetised", "source_date": "", "claim": "", "lever": ""}]}
    monkeypatch.setattr(M, "ask", ask)
    text = "Templated content with the same situation and the same outcome is inauthentic. " + " ".join(f"Rule number {n} is already on the page." for n in range(60))
    assert FW.run(fetch=lambda u: text) == [PAGE] and len(calls) == 1                         # the first read: ONE classification
    assert "same situation and the same outcome" in calls[0] and calls[0].count("\n- ") == 40, calls[0][:300]      # the page's own sentences, at most 40
    assert [r["what"] for r in core.store().rows("Features") if r["url"] == PAGE] == ["templated stories with the same outcome are not monetised"]
    core.set_setting("FEATURES_WEEK", "")                                                    # a later week
    assert FW.run(fetch=lambda u: text) == [] and len(calls) == 1                             # the second read of the same page: none


# ---------------- 6 (G12c, his item 630): no card sends him to a Claude chat - nothing rests on a Claude session after delivery. The three texts point
# at what the pipeline itself does.
CHAT_WORDS = ("build chat", "dashboard chat", "build session", "Claude")


def test_6_the_platform_page_card_says_what_the_pipeline_does_not_a_chat(monkeypatch):
    from whatifs import facts_watch as FW
    for k, v in (("FEATURE_WATCH_ON", "FALSE"), ("FACTS_WATCH_ON", "TRUE"), ("FACTS_WATCH_URLS", PAGE), ("FEATURE_WATCH_URLS", "")): core.set_setting(k, v)
    FW.run(fetch=lambda u: "The first version of the page."); FW.run(fetch=lambda u: "The second version of the page.")
    c = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "platform_change"]
    assert len(c) == 1 and not any(w in c[0]["text"] for w in CHAT_WORDS) and "R&D reads the page and files an action" in c[0]["text"], c


def test_6_the_drift_texts_say_what_the_pipeline_does_not_a_session(monkeypatch):
    from whatifs import drift as DR, notify as NT
    row = {"id": "ZZ9", "what": "a planted outside check", "kind": "platform_change"}
    DR.alarm(row, "blind", "the page did not answer", now=NOW, blinds=2)
    c = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "watch_blind"]
    assert len(c) == 1 and not any(w in c[0]["text"] for w in CHAT_WORDS) and "looks again by itself" in c[0]["text"], c
    said = []; monkeypatch.setattr(NT, "out_of_band", lambda kind, text, kv=None: said.append(text))
    monkeypatch.setattr(DR, "store", lambda: (_ for _ in ()).throw(RuntimeError("Sheets 503")))
    st, why = DR.probe_store()
    assert st == "changed" and said == [why] and not any(w in why for w in CHAT_WORDS) and "reads it again by itself" in why, why
