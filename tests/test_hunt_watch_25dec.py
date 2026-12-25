"""25 Dec 2026, a hunt through the code of update 2 (row L82): a gap between two free Claude lines, a spoiled cell, a repair judged against its own new text, a drawn long film's AI answer, the words written twice,
a film past its window, the old key's no taken for the new one's, a search's used-up quota, the trial film's wait, a first try nobody judged. No key, no network, no money."""
import datetime as dt, json, types
import pytest
from whatifs import builds as BLD, core, drift as DR, governor as G, hdgate as HG, makeup as MU, notify as NT, publish as PUB, release as REL, shorts2 as SH, shown as SHOWN, storypics as SP, storytries as TRY, unwatched as UW
from whatifs.org import finance as FIN
from tests import test_story_run as TR
from tests.test_ownhand_24dec import cards as post_cards, film, judge, private, ready, row, title, LATER, VID      # noqa: F401 - fixtures
from tests.test_steady2_24dec import HEYGEN, day, fal, price_cards      # noqa: F401 - fixture
from tests.test_stock_24dec import T, _film, january      # noqa: F401 - fixture
from tests.test_story_run import quick, road      # noqa: F401 - fixtures
from tests.test_years_24dec import _at, _utc, live      # noqa: F401 - fixture

def cards(key, status="OPEN"): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(key) and r["status"] == status]

class Said:
    def __init__(self, code, body): self.status_code, self._b, self.text = code, body, json.dumps(body)
    def json(self): return self._b


# ------------------------------------------------------------------ 10: a gap between two free lines
GAP = [{"usd": 200, "from": "2026-12-13", "until": "2027-01-10"}, {"usd": 100, "from": "2027-02-01", "until": "2027-02-28"}]

@pytest.fixture
def lines(live, setting):
    def put(ls): FIN.forget(); setting("CLAUDE_CREDIT_LINES", json.dumps(ls))
    setting("STRATEGY_ON", "TRUE"); setting("USD_INR", "100"); setting("CREDIT_FLOOR_INR", "990"); put(GAP); return put

def test_a_later_line_does_not_hide_the_gap_before_it(lines):
    with _at(_utc(2027, 1, 5, 6)):
        assert G.runway_days("anthropic") <= 5 and UW.claude_card(); c, = cards("recharge|claude_end|"); assert "ends on 10 January" in c["text"] and "The next free credit starts on 1 February" in c["text"], c["text"]
    with _at(_utc(2027, 1, 20, 6)): FIN.forget(); UW.claude_card(); c, = cards("recharge|claude_end|"); assert "10 January" in c["text"]      # in the gap: the same card, once
    with _at(_utc(2027, 2, 1, 6)): FIN.forget(); assert UW.claude_card() == "" and not cards("recharge|claude_end|")      # free again: it leaves

def test_a_line_that_takes_over_the_next_day_leaves_no_gap(lines):
    lines([GAP[0], {"usd": 100, "from": "2027-01-11", "until": "2027-02-10"}])
    with _at(_utc(2027, 1, 5, 6)): assert FIN.free_until() == "2027-02-10" and G.runway_days("anthropic") == 999 and UW.claude_card() == ""
    with _at(_utc(2027, 2, 5, 6)): FIN.forget(); assert UW.claude_card(); c, = cards("recharge|claude_end|"); assert "ends on 10 February" in c["text"] and "The next free credit" not in c["text"]

def test_before_the_first_line_begins_and_without_one(lines):
    lines([GAP[1]])
    with _at(_utc(2027, 1, 5, 6)): assert FIN.free_until() == "2027-02-28" and UW.claude_card() == ""
    lines([]); assert FIN.free_until() == ""


# ------------------------------------------------------------------ 11: a spoiled cell crashes no job
@pytest.mark.parametrize("v", ["[]", "7", "null", '{"special.yml": "bad"}', '{"special.yml": [1]}', "{"])
def test_a_spoiled_count_of_unanswered_starts_begins_at_none(setting, v):
    setting("STARTS_UNANSWERED", v); assert BLD._starts("special.yml", 0) == 0 and BLD._starts("special.yml", None) == 1 and BLD._starts("special.yml", None) == 2

@pytest.mark.parametrize("n", ["", "x", "1.0"])
def test_a_spoiled_count_of_the_months_repairs(setting, n):
    setting("REPAIRS_FROM_MONTH", f"{core.now_utc():%Y-%m}|{n}"); assert BLD._month_repairs() == (1 if n == "1.0" else 0)      # a repair of what stops the films is not held to the 1st by a spoiled cell; the month's room still caps it

@pytest.mark.parametrize("bad", ["oops", "nan", "inf", "2.0"])
def test_a_spoiled_count_on_a_card_stops_no_tick(ready, setting, bad):
    sid, *_ = ready; setting("POST_BY_HAND_H", "0"); core.store().update("Owner_Actions", "id", post_cards(sid)[0]["id"], {"count": bad}); SH.hand_cards(TR.NOW + TR.H(30)); assert int(float(post_cards(sid)[0]["count"])) == 2

@pytest.mark.parametrize("bad", ["oops", "2.0"])
def test_a_spoiled_count_stops_no_alarm(setting, bad):
    setting("QUIET_HOURS_IST", "00:00-00:00"); setting("TWO_SCREENS_ON", "TRUE"); say = lambda t: NT.send("pipeline_stop", t, dedupe_key="pipeline_stop|x"); say("one"); c, = cards("pipeline_stop|x"); spoil = lambda: core.store().update("Owner_Actions", "id", c["id"], {"count": bad})
    spoil(); say("two"); assert int(float(cards("pipeline_stop|x")[0]["count"])) == (3 if bad == "2.0" else 2); spoil(); NT.alarm_retry()      # the retry reads it too

@pytest.mark.parametrize("bad", ["oops", "2.0"])
def test_a_spoiled_count_does_not_stop_a_matter_from_coming_again(bad):
    c = core.store(); c.append("Owner_Actions", [{"id": "A1", "kind": "advice", "status": "EXPIRED", "count": bad}]); new = {k: "" for k in ("text", "buttons", "default_action", "expires_at", "dedupe_key", "tier", "urgent")}
    assert NT._again(c.rows("Owner_Actions")[-1], dict(new, created=core.iso())) == "A1" and int(float(c.rows("Owner_Actions")[-1]["count"])) == (3 if bad == "2.0" else 2)


# ------------------------------------------------------------------ 2: a repair is judged against the code that runs, never against itself
def _repair(monkeypatch, tmp_path, src, fixed):
    from tests.test_af_L7b import _bench, _error, _merges
    from whatifs import models
    RP, calls, told, _asked = _bench(monkeypatch, tmp_path, {"REPAIR_ENGINE": "api", "AUTO_MERGE_REPAIRS": "TRUE"}); monkeypatch.setattr(RP, "_recent_repairs", lambda *a, **k: 0); monkeypatch.setattr(RP, "_same_error_recently", lambda sig: False)
    monkeypatch.setattr(BLD, "_ROOT", str(tmp_path / "repo")); open("whatifs/plainmod.py", "w", encoding="utf-8").write(src); monkeypatch.setattr(models, "ask", lambda *a, **k: fixed)
    monkeypatch.setattr(BLD, "_guarded_uses", lambda: {("whatifs/plainmod.py", "used")}); _error("/home/runner/work/re/re/whatifs/plainmod.py"); RP.main(); return _merges(calls), told

SRC = "def used(v):\n    w = v\n    return w\n\n\ndef free(v):\n    return v\n"

def test_a_repair_with_a_new_helper_is_not_held_for_defining_it_twice(monkeypatch, tmp_path):
    merged, told = _repair(monkeypatch, tmp_path, SRC, SRC.replace("def free(v):\n    return v", "def _whole(v):\n    return str(v)\n\n\ndef free(v):\n    return _whole(v)")); assert merged and not told, told

def test_a_repair_that_pushes_a_guarded_function_down_and_changes_it_waits(monkeypatch, tmp_path):
    merged, told = _repair(monkeypatch, tmp_path, SRC, "# why\n" * 40 + SRC.replace("    return w", "    return str(w)")); assert merged == [] and "changes used" in told[-1][1], told


# ------------------------------------------------------------------ 4: a drawn long film is drawn wherever it is asked
@pytest.fixture
def long_(monkeypatch, setting):
    from whatifs import publicdoor as DOOR
    PUB.FAKE_FAULTS.clear(); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); setting("AI_LABEL_DEFAULT", "TRUE"); core.store().append("Episodes", [{"episode_id": "EPL1", "title": "t", "yt_id": "ytEPL1LONG0", "status": "UPLOADED"}])
    PUB._fake_put("youtube", "ytEPL1LONG0", sent={"snippet": {"title": "t"}, "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False}}, fixed={}); yield "ytEPL1LONG0"; PUB.FAKE_FAULTS.clear()

@pytest.mark.parametrize("style, drawn", [("toybox_noir", True), ("photoreal", False)])
def test_a_long_film_answers_by_its_look_at_the_door_and_after(long_, setting, style, drawn):
    setting("ART_STYLE", style); assert REL.drawn_id("EPL1") is drawn and not REL.drawn_id("EPX")
    assert HG.go_public(long_, TR.NOW)[0] and PUB.yt_read(long_)["ai"] is (not drawn)
    said = SHOWN._answers(("EPL1", long_, TR.NOW, "long"), {"status": {"containsSyntheticMedia": True}, "statistics": {"commentCount": "1"}}, {"cost": 0}); assert bool(said) is drawn


# ------------------------------------------------------------------ 6: the words of an upload are written once, and one refused field stops no film
def test_the_pipelines_own_late_upload_is_not_dressed_again(ready, setting, monkeypatch):
    sid, _c, sent = ready; dressed = []; real = PUB.yt_dress; monkeypatch.setattr(PUB, "yt_dress", lambda vid, body: dressed.append(vid) or real(vid, body)); SH.posted_by_hand(TR.NOW + TR.H(25)); REL.settle(TR.NOW + TR.H(25))
    assert sent.count("yt_upload") == 1 and row(sid)["status"] == "POSTED" and dressed == []

@pytest.fixture
def wire(monkeypatch):
    """YouTube's videos.update; wire.no = the words of the fields it refuses."""
    w = types.SimpleNamespace(no=[], put=[], counted=[]); monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda *a, **k: {}); monkeypatch.setattr(PUB, "_yt_count", lambda b, what: w.counted.append(what)); monkeypatch.setattr(core, "WRITES_OFF", False, raising=False)
    def put(url, headers=None, json=None, timeout=0):
        w.put.append((url, __import__("copy").deepcopy(json))); bad = next((x for x in w.no if x in str(json)), None); return Said(400, {"error": f"{bad} rejected"}) if bad else Said(200, {})
    monkeypatch.setattr(PUB.requests, "put", put); w.set = []; monkeypatch.setattr(PUB, "yt_set_label", lambda v, on=True: w.set.append(("label", on)) or True); monkeypatch.setattr(PUB, "yt_set_paid", lambda v, on=None: w.set.append(("paid", on)) or False)
    monkeypatch.setattr(PUB, "_paid_unset", lambda v: w.set.append(("told", v))); return w

BODY = {"snippet": {"title": "t"}, "status": {"privacyStatus": "public", "containsSyntheticMedia": False}, "paidProductPlacementDetails": {"hasPaidProductPlacement": False}}

def test_a_refused_field_is_left_out_and_set_right_after(wire):
    wire.no = ["paidProductPlacementDetails", "containsSyntheticMedia"]; PUB.yt_dress("v1", json.loads(json.dumps(BODY))); url, last = wire.put[-1]
    assert len(wire.put) == 3 == len(wire.counted) and "paidProductPlacementDetails" not in url and last["snippet"] == {"title": "t"} and last["status"] == {"privacyStatus": "private"} and wire.set == [("label", False), ("paid", None), ("told", "v1")]

def test_any_other_refusal_still_leaves_it_private(wire):
    wire.no = ["snippet"]
    with pytest.raises(RuntimeError, match="did not take the words"): PUB.yt_dress("v1", json.loads(json.dumps(BODY)))
    assert len(wire.put) == 1 and wire.set == []


# ------------------------------------------------------------------ 9: a film past the window in which films are sent
def test_a_film_too_old_to_be_sent_is_not_taken_from_the_person(ready, setting):
    sid, _c, sent = ready; core.store().update("Specials", "id", sid, {"made": core.iso(LATER - dt.timedelta(days=core.S("LADDER_WINDOW_DAYS", int) + 2))}); SH.posted_by_hand(LATER + TR.H(30))
    assert row(sid)["status"] == SH.HAND_WAITS and post_cards(sid)[0]["status"] == "OPEN" and "yt_upload" not in sent

def test_the_card_of_a_film_too_old_to_be_sent_promises_nothing(ready):
    """Row L82: after its 30 days it still said that the pipeline puts it up itself, and that it opens a private one: it does neither."""
    sid, channel, sent = ready; c, = post_cards(sid); assert "the pipeline puts it up itself" in c["default_action"]; core.store().update("Specials", "id", sid, {"made": core.iso(LATER - dt.timedelta(days=40))}); SH.posted_by_hand(LATER); c, = post_cards(sid)
    said = c["text"] + c["default_action"]; assert c["status"] == "OPEN" and "itself" not in said and "PRIVATE" not in said and "The pipeline then" not in said and "PUBLIC" in c["text"] and "more than 30 days ago" in c["text"] and title(sid) in c["text"] and "drive.google.com" in c["text"], said
    from whatifs import plain; w = plain.words(c); assert "public" in w["tap"] and "pipeline" not in w["tap"] + w["leave"], w      # and so do both screens
    private(channel, title(sid), at=LATER - TR.H(1)); SH.posted_by_hand(LATER + TR.H(1)); assert row(sid)["status"] == SH.HAND_WAITS and post_cards(sid)[0]["status"] == "OPEN"      # a private one is not taken over: nobody would open it
    PUB._fake_put("youtube", VID, sent={"snippet": {"title": title(sid)}, "status": {"privacyStatus": "public"}}); SH.posted_by_hand(LATER + TR.H(2)); assert row(sid)["status"] == "POSTED" and post_cards(sid)[0]["status"] != "OPEN" and "yt_upload" not in sent

def test_a_card_first_written_after_the_thirty_days_says_the_same(ready):
    sid, *_ = ready; r = dict(row(sid), made=core.iso(LATER - dt.timedelta(days=31))); assert "PUBLIC" in SH.hand_text(r, LATER) and "itself" not in SH.hand_words(r, LATER) and "itself" in SH.hand_words(row(sid), LATER)

def test_a_younger_film_behind_it_still_goes(ready, setting):
    sid, _c, _s = ready; old = dict(row(sid), id="SHOLD", made=core.iso(LATER - dt.timedelta(days=40))); core.store().append("Specials", [old]); from whatifs import publicdoor as PD
    v = PD.verdict; PD_ = pytest.MonkeyPatch(); PD_.setattr(PD, "verdict", lambda f: v(sid) if f == "SHOLD" else v(f))
    try: assert SH._too_late({sid, "SHOLD"}, LATER + TR.H(30))["id"] == sid
    finally: PD_.undo()


# ------------------------------------------------------------------ 12, 13: what YouTube really said
def test_the_old_keys_no_is_not_the_new_ones(monkeypatch):
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda *a, **k: {"Authorization": "new"}); monkeypatch.setattr(PUB, "google_access", lambda *a, **k: "old");
    monkeypatch.setattr(PUB.requests, "get", lambda url, headers=None, timeout=0: Said(200, {"items": [{"id": "UC1"}]}) if headers["Authorization"] == "new" else Said(401, {}))
    assert PUB.channel_print() and PUB.channel_print(old=True) is None and PUB._REFUSED[0] is False
    monkeypatch.setattr(PUB.requests, "get", lambda url, headers=None, timeout=0: Said(401, {})); assert PUB.channel_print() is None and PUB._REFUSED[0] is True; PUB._REFUSED[0] = False

def test_a_used_up_search_quota_is_seen_and_not_asked_again_that_day(monkeypatch, setting):
    setting("YT_QUOTA_ON", "TRUE"); asked = []; monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda *a, **k: {})
    def get(url, headers=None, params=None, timeout=0):
        what = url.rsplit("/", 1)[1]; asked.append(what)
        return Said(200, {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}, "statistics": {"videoCount": "0"}}]}) if what == "channels" else Said(404, {"error": "playlistNotFound"}) if what == "playlistItems" else Said(403, {"error": "quotaExceeded"})
    monkeypatch.setattr(PUB.requests, "get", get)
    for _ in range(2):
        with pytest.raises(RuntimeError): PUB.uploads()
    assert DR.yt_exceeded("search") and not DR.yt_exceeded("main") and asked.count("search") == 1


# ------------------------------------------------------------------ 14: the pace
def test_the_trial_film_is_no_failed_one(january, setting):
    setting("STORY_FILMS_AHEAD", "4"); _film(1, 2, SH.TRIAL_KEPT, ""); assert SH.cadence(T) == (True, "")
    _film(2, 2, "FAILED (the machine stopped)", "", made=""); assert SH.cadence(T)[0] is False      # a film that really failed still makes the next one wait

@pytest.mark.parametrize("split, left", [("TRUE", 2), ("FALSE", 29)])
def test_what_the_months_money_still_pays_counts_a_hits_films_too(january, setting, monkeypatch, split, left):
    setting("SPLIT_ON", split); _film(1, 60); _film(2, 59, follow_of="SH1"); _film(3, 40); _film(4, 39, follow_of="SH1"); seen = []
    monkeypatch.setattr(G, "split", lambda now=None: {"fits": False, "fit": 6, "days_left": 20}); real = MU.story_gap; monkeypatch.setattr(MU, "story_gap", lambda now, n, made, *a: seen.append(n) or real(now, n, made, *a)); SH.cadence(T); assert seen == [left]


# ------------------------------------------------------------------ 15: a first try nobody judged
def test_an_order_whose_first_try_nobody_judged_leaves_the_others_their_line():
    c = SP._count("SU1"); t = lambda k, w, faults: {"what": "picture", "shot": k, "by": "bought", "path": f"{k}{w}.png", "words": w, "faults": faults}
    c["tries"] = [t(1, "a", None), t(1, "a2", []), t(2, "b", []), t(3, "c", None), t(3, "c", [("finger", "six")])]; TRY.note("SU1")
    from whatifs import storyshort as ST
    r, = [x for x in ST.rows(TRY.KIND) if x["id"].startswith("SU1|")]; assert json.loads(r["json"])["picture"] == [2, 1, {"finger": 1}]


# ------------------------------------------------------------------ fal's own price list: a fall is believed by the rule of Google's
def _clip():
    from whatifs import looks as LK
    return round(LK.clip_usd() / 0.175, 3)      # against the price that shipped

def test_a_fall_of_fals_list_counts_when_a_second_day_says_the_same(fal):
    day(0); fal[HEYGEN] = (0.03, "second"); day(1); assert _clip() == round(0.03 / 0.035, 3)      # up to 20 percent: at once
    fal[HEYGEN] = (0.02, "second"); day(2); assert _clip() == round(0.03 / 0.035, 3) and not price_cards(); fal[HEYGEN] = (0.021, "second"); day(3); assert _clip() == round(0.03 / 0.035, 3)      # another figure: from the start
    day(4); assert _clip() == 0.6 and "less" in price_cards()[-1]["text"]; fal[HEYGEN] = (0.035, "second"); day(5); assert _clip() == 1.0      # up again: at once

def test_small_falls_do_not_add_up(fal):
    day(0)
    for k, usd in ((1, 0.030), (2, 0.0255)): fal[HEYGEN] = (usd, "second"); day(k)
    assert _clip() == round(0.030 / 0.035, 3)      # 15 percent under the day before, 27 under what shipped

def test_a_deep_fall_of_fals_list_is_his_tap(fal):
    say = lambda: [c for c in price_cards() if c["dedupe_key"].startswith("fal_low|")]
    day(0); fal[HEYGEN] = (0.0105, "second"); day(1); day(2); day(3); c, = say(); assert _clip() == 1.0 and "70 percent less" in c["text"] and "HeyGen" in c["text"] and "fal" in c["text"] and "Google" not in c["text"], c["text"]
    NT.answer(c["id"], "GOOGLEPRICE NO"); day(4); assert _clip() == 1.0 and len(say()) == 1
    from whatifs import googleprices as GP
    GP.answer(c, "GOOGLEPRICE YES"); day(4); assert _clip() == 0.3; day(5); assert _clip() == 0.3 and len(say()) == 1

def test_his_yes_counts_for_the_sum_he_saw_alone(fal):
    from whatifs import googleprices as GP
    day(0); fal[HEYGEN] = (0.0105, "second"); day(1); c = next(c for c in price_cards() if c["dedupe_key"].startswith("fal_low|")); GP.answer(c, "GOOGLEPRICE YES"); fal[HEYGEN] = (0.008, "second"); day(2); assert _clip() == 1.0
