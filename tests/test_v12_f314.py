"""v12 F314: Hindi first, and the held-out lane - one Short in four stays in English (by its id) until ten of them have been read, so the gain of
translation is a number and not a belief (steps 1-2); each Short's watch time read by country seven days on, and the honest line about it (steps 3-4).
Fake mode only: no keys, no network."""
import datetime as dt
import hashlib
import inspect
import json
import pytest
from whatifs import hours as HR, publish as PUB, release as REL, core
from whatifs.org import strategy as STR
from tests.test_v12_release import _short, _row, _rc, NOW, H
from tests.test_v12_f302 import _localize_is, _loc_rows, _vid, _drop

@pytest.fixture(autouse=True)
def _no_faults():
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()

def _by_hash(sid, n=4): return int(hashlib.sha256(str(sid).encode()).hexdigest(), 16) % n == 0        # the rule, written once more for the test (never the code's own call)

def _plant(tab, rows): core.store().append(tab, rows)
def _lw(tag, k, arm="held out", minutes=12):
    return [{"ts": core.iso(NOW), "id": f"{tag}{i}", "yt_id": f"Y{tag}{i}", "arm": arm, "days": 7, "minutes": minutes, "by_lang": "{}", "note": ""} for i in range(k)]
def _holdout_rows(k): return [{"ts": core.iso(NOW), "episode_id": f"E{i}", "yt_id": f"YH{i}", "langs": "", "ok": "HOLDOUT"} for i in range(k)]

def test_hindi_is_first_and_every_short_gets_it(setting):
    assert HR._langs()[0] == "hi" and HR.short_langs()[:1] == ["hi"] and HR.short_langs() == ["hi", "es", "pt"]            # the ranking of before 23 Dec 2026 (conftest OLD_SHORTLEARN): three languages
    setting("SHORT_LOCALIZE_HOLDOUT", "0")
    assert all(HR.short_langs(f"SHX{k}")[:1] == ["hi"] for k in range(6))                                                   # whatever the Short's id: Hindi first
    setting("SHORT_LOCALIZE_MAX", "1"); assert HR.short_langs() == ["hi"] and HR.short_langs("SHX1") == ["hi"]

def test_one_short_in_four_is_held_out_by_its_id_and_no_model_is_paid(monkeypatch, setting):
    setting("SHORT_LOCALIZE_HOLDOUT", "4")
    ids = [f"HO{k:02d}" for k in range(40)]; want = {i for i in ids if _by_hash(i)}
    assert 0 < len(want) < 40                                                                                               # the 40 ids hold both kinds
    held = {i for i in ids if HR.held_out(i)}; assert held == want and held == {i for i in ids if HR.held_out(i)}            # the id decides, and the same on a second call
    assert all(HR.short_langs(i) == [] for i in held) and all(HR.short_langs(i)[:1] == ["hi"] for i in ids if i not in held)  # no caller can translate a held-out Short by another door
    setting("SHORT_LOCALIZE_HOLDOUT", "0"); assert not [i for i in ids if HR.held_out(i)]                                    # 0 = none is held out (and never a division by zero)
    setting("SHORT_LOCALIZE_HOLDOUT", "4")
    pool = [f"SHF4{k:02d}" for k in range(40)]; hid = next(i for i in pool if _by_hash(i)); kid = next(i for i in pool if not _by_hash(i))
    seen = _localize_is(monkeypatch); _short(monkeypatch, setting, hid); vid = _vid(hid)
    rc = _rc(hid, "youtube", "translations"); assert rc[0] == REL.OFF and "held out" in rc[1] and not seen                   # receipt OFF, in the owner's words, no model call
    assert [r["ok"] for r in _loc_rows(vid)] == ["HOLDOUT"] and "localizations" not in PUB.yt_read(vid)
    ok, why = REL.report(hid); assert ok, why
    REL.short(hid, now=NOW + H); assert _rc(hid, "youtube", "translations")[0] == REL.OFF and not seen and len(_loc_rows(vid)) == 1   # a second pass adds nothing
    _short(monkeypatch, setting, kid, now=NOW + 48 * H, premise="What if the Moon left tonight, take 3?")
    assert _rc(kid, "youtube", "translations")[0] == REL.KEPT and len(seen) == 1                                            # the other three in four are translated as before
    for sid in (hid, kid): _drop(sid)

def test_the_lane_ends_itself_after_ten(monkeypatch, setting):
    setting("SHORT_LOCALIZE_HOLDOUT", "4"); setting("LANGUAGE_WATCH_MIN", "10")
    pool = [f"SHF5{k:02d}" for k in range(40)]; hid, hid2 = [i for i in pool if _by_hash(i)][:2]
    assert HR.held_out(hid) and HR.held_out(hid2)                                                                           # an empty record: the lane is open
    _plant("Localizations", _holdout_rows(10)); _plant("LanguageWatch", _lw("A", 7) + _lw("U", 3, minutes=""))
    assert HR.held_out(hid)                                                                                                 # ten HOLDOUT rows, three of them unread: the lane still holds out
    _plant("LanguageWatch", _lw("T", 5, arm="translated")); assert HR.held_out(hid)                                         # a translated Short's reading is not a held-out one's
    _plant("LanguageWatch", _lw("Z", 2, minutes=0)); assert HR.held_out(hid)                                                # seven measured: a Short that read 0 minutes is NOT a read for the lane (RULING_U3I D1: moved from "WAS read")
    _plant("LanguageWatch", _lw("Y", 2, minutes=3)); assert HR.held_out(hid)                                                # nine measured (the two zeros are still not counted)
    _plant("LanguageWatch", _lw("X", 1, minutes=3))
    assert not HR.held_out(hid) and HR.short_langs(hid)[:1] == ["hi"]                                                       # ten read: the lane has its answer and ends itself
    core.store().replace("LanguageWatch", []); assert HR.held_out(hid)                                                      # (back to an open lane, for the hard end)
    core.store().replace("Localizations", _holdout_rows(19)); assert HR.held_out(hid)
    core.store().replace("Localizations", _holdout_rows(20)); assert not HR.held_out(hid)                                   # twenty held out, none read: the hard end - never more than twenty
    core.store().replace("Localizations", []); core.store().replace("LanguageWatch", [])
    seen = _localize_is(monkeypatch); _short(monkeypatch, setting, hid); vid = _vid(hid)                                    # held out while the lane is open ...
    assert _rc(hid, "youtube", "translations")[0] == REL.OFF and not seen and [r["ok"] for r in _loc_rows(vid)] == ["HOLDOUT"]
    _plant("LanguageWatch", _lw("R", 10)); assert not HR.held_out(hid2)                                                   # ... then the lane ends
    _short(monkeypatch, setting, hid2, now=NOW + 48 * H, premise="What if the Moon left tonight, take 4?")
    assert _rc(hid2, "youtube", "translations")[0] == REL.KEPT and len(seen) == 1                                           # an id that would have been held out is translated
    got = PUB.yt_read(vid); assert REL._translations(vid, _row(hid), got, False, NOW + 72 * H)[0] == REL.OFF and len(seen) == 1   # the Short that has its HOLDOUT row stays held out for good
    assert [r["ok"] for r in _loc_rows(vid)] == ["HOLDOUT"]
    for sid in (hid, hid2): _drop(sid)

# ---- steps 3-4: each Short's watch time read BY COUNTRY, seven days on, and the honest line ----
D = dt.timedelta(days=1)

def _loc(sid, vid, age_days, ok="TRUE"): return {"ts": core.iso(NOW - age_days * D), "episode_id": sid, "yt_id": vid, "langs": "" if ok == "HOLDOUT" else "hi,es,pt", "ok": ok}
def _shorts(ids): _plant("Specials", [{"ts": core.iso(NOW), "id": s, "kind": "short"} for s in ids])
def _lw_rows(): return core.store().rows("LanguageWatch")
def _lr(tag, pcts, arm, minutes=100, at=NOW):                                                       # one reading a Short: `pcts` = its percent of watch time from India
    return [{"ts": core.iso(at), "id": f"{tag}{i}", "yt_id": f"Y{tag}{i}", "arm": arm, "days": 7, "minutes": minutes, "by_lang": json.dumps({"hi": p * (minutes or 0) / 100, "es": 0, "pt": 0}), "note": ""} for i, p in enumerate(pcts)]

def test_seven_days_after_a_short_its_watch_time_is_read_by_country(monkeypatch, setting):
    setting("LANGUAGE_WATCH_ON", "TRUE")                                                                  # the older tests run with it off (conftest OLD_F314)
    _shorts(["W1", "W2", "W3"])                                                                       # EL below is a long video: not on tab Specials
    _plant("Localizations", [_loc("W1", "YW1", 11), _loc("W2", "YW2", 11, "HOLDOUT"), _loc("W3", "YW3", 2), _loc("EL", "YEL", 30)])      # RULING_U3I D2: 8 -> 11 days old (seven days and the three days of lag, and one more)
    monkeypatch.setitem(HR.FAKE_COUNTRY, "YW1", {"US": 50.0, "IN": 30.0, "BR": 5.0, "MX": 10.0}); monkeypatch.setitem(HR.FAKE_COUNTRY, "YW2", {"US": 40.0, "IN": 12.5})
    monkeypatch.setitem(HR.FAKE_COUNTRY, "YW3", {"IN": 99.0}); monkeypatch.setitem(HR.FAKE_COUNTRY, "YEL", {"IN": 99.0})
    asked = []; real = HR.by_country; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append((v, s, e)) or real(v, s, e))
    assert HR.watch_tick(NOW) == 2
    rows = {r["yt_id"]: r for r in _lw_rows()}; assert set(rows) == {"YW1", "YW2"}                     # the 2-day-old Short and the long video have none
    assert rows["YW1"]["arm"] == "translated" and rows["YW2"]["arm"] == "held out"
    assert float(rows["YW1"]["minutes"]) == 95.0 and float(rows["YW2"]["minutes"]) == 52.5            # the sum over every country
    b1, b2 = json.loads(rows["YW1"]["by_lang"]), json.loads(rows["YW2"]["by_lang"])
    assert b1["hi"] == 30.0 and b1["es"] == 10.0 and b1["pt"] == 5.0 and b1["fr"] == 0.0 and b2["hi"] == 12.5          # the minutes of the countries of each language
    assert asked == [("YW1", "2026-12-05", "2026-12-11"), ("YW2", "2026-12-05", "2026-12-11")]         # the first seven days of each Short, d0..d0+6 (RULING_U3I D2: was 2026-12-08..2026-12-15, eight days)
    assert HR.watch_tick(NOW + H) == 0 and len(asked) == 2 and len(_lw_rows()) == 2                     # the same day: nothing is read
    assert HR.watch_tick(NOW + D) == 0 and len(asked) == 2 and len(_lw_rows()) == 2                     # the next day: nothing is read twice
    assert HR.watch_tick(NOW + 8 * D) == 1 and asked[-1][0] == "YW3" and _lw_rows()[-1]["yt_id"] == "YW3"  # the young Short, once it is ten days old (RULING_U3I D2: was NOW + 5 days, seven days old)
    from whatifs import manage as MG; assert "HRW.watch_tick()" in inspect.getsource(MG.tick)                  # the daily tick makes the reading (a failure of it is a WARN, never a stopped tick)

def test_no_rows_yet_is_never_written_as_zero(monkeypatch, setting):
    setting("LANGUAGE_WATCH_ON", "TRUE")
    _shorts(["Z1", "Z2"]); _plant("Localizations", [_loc("Z1", "YZ1", 11), _loc("Z2", "YZ2", 30)])      # RULING_U3I D2: Z1 8 -> 11 days old
    asked = []; ans = {"YZ1": {}, "YZ2": None}; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append(v) or ans[v])
    setting("LANGUAGE_WATCH_ON", "FALSE"); assert HR.watch_tick(NOW) == 0 and not asked and core.S("LANGUAGE_WATCH_DAY") == ""   # the switch off: no Short is asked
    setting("LANGUAGE_WATCH_ON", "TRUE")
    assert HR.watch_tick(NOW) == 0 and not _lw_rows() and asked == ["YZ2", "YZ1"]                       # no rows yet (and an error for the older one): nothing is written - never a 0
    assert core.S("LANGUAGE_WATCH_DAY") == "2026-12-16" and HR.watch_tick(NOW + H) == 0 and len(asked) == 2   # the day is stamped: the same day asks nobody again
    ans["YZ1"] = None; assert HR.watch_tick(NOW + D) == 0 and not _lw_rows()                            # the call failed: nothing either, the Short is asked again
    ans["YZ1"] = {"IN": 7.5, "US": 2.5}; assert HR.watch_tick(NOW + 2 * D) == 1                         # the day after, with minutes: the row appears
    r, = _lw_rows(); assert r["yt_id"] == "YZ1" and float(r["minutes"]) == 10.0 and r["note"] == "sent: hi,es,pt" and int(r["days"]) == 7      # RULING_U3I D4: the note was "" - the translated arm now names the languages that were sent
    assert HR.watch_tick(NOW + 3 * D) == 0 and len(_lw_rows()) == 1                                     # an error never turns into a "no country data" row: YZ2 is 33 days old, under the month past the give-up age
    assert HR.watch_tick(NOW + 8 * D) == 0 and len(_lw_rows()) == 1                                     # 38 days exactly (7 + 3 + 14 + 14): not past it
    assert HR.watch_tick(NOW + 9 * D) == 1 and len(_lw_rows()) == 2                                     # a call that fails for a month past the give-up age: ONE row that says so (RULING_U3I D6) ...
    gu = _lw_rows()[-1]; assert gu["yt_id"] == "YZ2" and gu["minutes"] == "" and gu["note"] == "the reading failed for a month" and gu["arm"] == "translated"
    assert HR.watch_tick(NOW + 10 * D) == 0 and len(_lw_rows()) == 2                                    # ... and never a second

def test_a_short_youtube_never_shows_does_not_block_the_queue(monkeypatch, setting):
    setting("LANGUAGE_WATCH_ON", "TRUE"); setting("LANGUAGE_WATCH_PER_DAY", "5"); ids = [f"G{k}" for k in range(7)]; _shorts(ids)
    _plant("Localizations", [_loc(s, "Y" + s, 11) for s in ids[:6]] + [_loc("G6", "YG6", 11 - 1 / 24)])    # six old Shorts and one newer (RULING_U3I D2: 8 -> 11 days old, by the lag)
    asked = []; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append(v) or ({"IN": 4.0, "US": 6.0} if v == "YG6" else {}))
    assert HR.watch_tick(NOW) == 0 and not _lw_rows() and asked == ["YG0", "YG1", "YG2", "YG3", "YG4"]   # the first day: the five oldest are asked, nothing readable is reached
    assert HR.watch_tick(NOW + 14 * D) == 5                                                              # past the give-up age: each of the five gets ONE row that says so
    assert all(r["minutes"] == "" and r["note"] == "no country data" for r in _lw_rows()) and len(_lw_rows()) == 5
    assert HR.language_line() == "no Short has been read by country yet"                                # a row without minutes is no reading
    assert HR.watch_tick(NOW + 15 * D) == 2 and asked[-2:] == ["YG5", "YG6"]                             # the sixth, and the seventh at last
    by = {r["yt_id"]: r for r in _lw_rows()}; assert len(by) == 7 and by["YG5"]["minutes"] == "" and float(by["YG6"]["minutes"]) == 10.0

def test_the_line_says_by_country_and_never_compares_too_few():
    def line(tr, ho): core.store().replace("LanguageWatch", tr + ho); return HR.language_line()
    assert line([], []) == "no Short has been read by country yet"                                      # an empty tab
    assert line(_lr("T", [21] * 6, "translated", minutes=""), []) == "no Short has been read by country yet"   # rows without minutes are skipped
    got = line(_lr("T", [21] * 6, "translated"), _lr("H", [15] * 3, "held out"))
    assert got.startswith("Hindi (India): a median 21% of a Short's watch time on 6 translated Shorts; 3 of 10 untranslated Shorts read - too few to compare")
    assert "too few to compare" in got and "against" not in got and "read by country" in got and "per language" not in got
    got = line(_lr("T", [24] * 10, "translated"), _lr("H", [15] * 10, "held out"))
    assert got.startswith("Hindi (India): a median 24% of a Short's watch time on 10 translated Shorts against 15% on 10 untranslated ones of the same weeks")
    assert "against" in got and "too few" not in got and "read by country" in got and "per language" not in got
    assert ". Spanish (Spain and Latin America): " in got and ". Portuguese (Brazil and Portugal): " in got and "(Brazil) (" not in got                # the next languages follow, each with its countries (one bracket only)
    late = _lr("N", [60] * 12, "translated", at=NOW + 30 * D)                                           # translated Shorts read AFTER the newest held-out one: not the same weeks
    assert line(_lr("T", [24] * 10, "translated") + late, _lr("H", [15] * 10, "held out")).startswith("Hindi (India): a median 24% of a Short's watch time on 10 translated Shorts against 15%")
    big = _lr("B", [5], "translated", minutes=10000) + _lr("U", [20, 21, 22, 24, 24, 26, 27, 28, 29], "translated")      # one Short of 10,000 minutes with 5% from India
    assert line(big, _lr("H", [15] * 10, "held out")).startswith("Hindi (India): a median 24% of a Short's watch time on 10 translated Shorts against 15%")
    got = line(_lr("T", [0] * 10, "translated", minutes=0), _lr("H", [15] * 10, "held out"))          # a side with no watch time: no division, no crash
    assert "no watch time yet" in got and "too few to compare" in got

def test_the_weekly_line_carries_the_language_line_once_a_short_is_read():
    assert "read by country" not in STR.weekly(NOW)                                                      # nothing read yet: the weekly line has no language sentence
    _plant("LanguageWatch", _lr("T", [21] * 6, "translated") + _lr("H", [15] * 3, "held out"))
    want = HR.language_line(); assert "too few to compare" in want and want in STR.weekly(NOW)         # the owner's weekly line carries the honest line

def test_by_country_asks_analytics_for_one_video_and_reads_its_countries(monkeypatch):
    sent = []
    class _Reply:
        def __init__(self, body): self.body = body
        def json(self): return self.body
    replies = [_Reply({"rows": [["IN", 20.5], ["US", 60.0]]}), _Reply({}), _Reply({"error": {"message": "quota"}}), RuntimeError("boom")]
    def _get(url, headers=None, params=None, timeout=None):
        sent.append((url, params)); r = replies.pop(0)
        if isinstance(r, Exception): raise r
        return r
    import requests
    monkeypatch.setattr(HR, "FAKE", False); monkeypatch.setattr(requests, "get", _get); monkeypatch.setattr(PUB, "gheaders", lambda *a, **k: {})
    assert HR.by_country("YV1", "2026-12-08", "2026-12-15") == {"IN": 20.5, "US": 60.0}                  # {country: minutes}
    url, p = sent[0]; assert url.endswith("/v2/reports") and p["dimensions"] == "country" and p["metrics"] == "estimatedMinutesWatched" and p["filters"] == "video==YV1"
    assert p["ids"] == "channel==MINE" and p["startDate"] == "2026-12-08" and p["endDate"] == "2026-12-15" and p["sort"] == "-estimatedMinutesWatched" and p["maxResults"] == 50
    assert HR.by_country("YV1", "2026-12-08", "2026-12-15") == {}                                        # no rows: {} (not yet - never a 0)
    assert HR.by_country("YV1", "2026-12-08", "2026-12-15") is None and HR.by_country("YV1", "2026-12-08", "2026-12-15") is None   # an error body and a failed call: None

# ---- RULING_U3I D1-D8 (row T-F314d): the fold of CODEREVIEW_U3I + SILENTFAIL_U3I + TESTGAP_U3I into hours.py / core.py / org/strategy.py ----

def test_the_lane_ships_on_and_its_give_up_edge_is_exact(monkeypatch, setting):                       # TG1 (and D2: the edge is 7 + 3 + 14 = 24 days)
    d = core.DEFAULTS
    assert [d[k][0] for k in ("SHORT_LOCALIZE_HOLDOUT", "LANGUAGE_WATCH_ON", "LANGUAGE_WATCH_PER_DAY", "LANGUAGE_WATCH_GIVE_UP_DAYS")] == ["4", "TRUE", "5", "14"]
    assert [d[k][0] for k in ("LANGUAGE_WATCH_MIN", "LANGUAGE_WATCH_DAYS", "LANGUAGE_WATCH_LAG_DAYS")] == ["10", "7", "3"]            # the shipped cells, not the conftest ones
    setting("LANGUAGE_WATCH_ON", "TRUE"); _shorts(["E1", "E2"])
    _plant("Localizations", [_loc("E1", "YE1", 24), _loc("E2", "YE2", 24 + 1 / 24)])
    asked = []; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append(v) or {})
    assert HR.watch_tick(NOW) == 1 and asked == ["YE2", "YE1"]                                               # exactly 24 days: no row yet; an hour past it: ONE row that says so
    r, = _lw_rows(); assert r["yt_id"] == "YE2" and r["minutes"] == "" and r["note"] == "no country data"

def test_the_reading_waits_for_the_lag_and_takes_the_first_seven_days(monkeypatch, setting):          # D2
    setting("LANGUAGE_WATCH_ON", "TRUE"); _shorts(["L1", "L2"])
    _plant("Localizations", [_loc("L1", "YL1", 10 - 1 / 24)])
    asked = []; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append((v, s, e)) or {"IN": 2.0})
    assert HR.watch_tick(NOW) == 0 and not asked                                                             # nine days and 23 hours: Analytics has not had its three days
    assert HR.watch_tick(NOW + D) == 1 and asked == [("YL1", "2026-12-06", "2026-12-12")]                    # ten days on: its first SEVEN days, d0 .. d0 + 6
    setting("LANGUAGE_WATCH_LAG_DAYS", "0"); _plant("Localizations", [_loc("L2", "YL2", 7)])
    assert HR.watch_tick(NOW + 2 * D) == 1 and asked[-1] == ("YL2", "2026-12-09", "2026-12-15")              # the lag is a cell: 0 = read at seven days

def test_five_shorts_whose_call_always_fails_free_the_queue(monkeypatch, setting):                    # D6 (SF F6)
    setting("LANGUAGE_WATCH_ON", "TRUE"); ids = [f"F{k}" for k in range(6)]; _shorts(ids)
    _plant("Localizations", [_loc(s, "Y" + s, 40) for s in ids[:5]] + [_loc("F5", "YF5", 11)])
    asked = []; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append(v) or ({"IN": 3.0} if v == "YF5" else None))
    assert HR.watch_tick(NOW) == 5 and asked == ["YF0", "YF1", "YF2", "YF3", "YF4"]                          # forty days of errors: each gets its ONE row ...
    assert all(r["minutes"] == "" and r["note"] == "the reading failed for a month" for r in _lw_rows())
    assert HR.watch_tick(NOW + D) == 1 and asked[-1] == "YF5" and _lw_rows()[-1]["yt_id"] == "YF5"          # ... and the sixth Short is read at last

def test_spanish_counts_every_spanish_speaking_country_its_label_names():                           # D3 (CR6)
    want = {"ES", "MX", "AR", "CO", "CL", "PE", "VE", "EC", "GT", "CU", "BO", "DO", "HN", "PY", "SV", "NI", "CR", "PA", "UY", "PR"}
    assert set(HR.COUNTRIES["es"]) == want and len(HR.COUNTRIES["es"]) == 20 and "BR" not in HR.COUNTRIES["es"] and HR.WHERE["es"] == "Spain and Latin America"
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "ES1", "kind": "short"}]); _plant("Localizations", [_loc("ES1", "YES1", 11)])
    core.set_setting("LANGUAGE_WATCH_ON", "TRUE"); HR.FAKE_COUNTRY["YES1"] = {"VE": 10.0, "PR": 5.0, "ES": 1.0, "BR": 7.0, "US": 2.0}
    try: assert HR.watch_tick(NOW) == 1
    finally: HR.FAKE_COUNTRY.pop("YES1", None)
    by = json.loads(_lw_rows()[-1]["by_lang"]); assert by["es"] == 16.0 and by["pt"] == 7.0 and float(_lw_rows()[-1]["minutes"]) == 25.0

def test_a_translated_short_that_never_carried_the_language_is_not_counted_for_it(monkeypatch, setting):   # D4 (CR7, SF3)
    setting("LANGUAGE_WATCH_ON", "TRUE"); _shorts(["N1", "N2", "N3", "N4"])
    n1 = _loc("N1", "YN1", 11); n1["langs"] = "es,pt"; n4 = _loc("N4", "YN4", 11); n4["langs"] = ""                # N1 went out without Hindi; N4 has no list at all
    _plant("Localizations", [n1, _loc("N2", "YN2", 11), _loc("N3", "YN3", 11, "HOLDOUT"), n4])
    assert HR.watch_tick(NOW) == 4
    assert {r["yt_id"]: r["note"] for r in _lw_rows()} == {"YN1": "sent: es,pt", "YN2": "sent: hi,es,pt", "YN3": "", "YN4": ""}      # the translated arm names what was sent; a held-out Short has none
    tr = _lr("T", [21] * 10, "translated") + _lr("U", [90] * 4, "translated")
    for r in tr[10:]: r["note"] = "sent: es,pt"                                                              # four Shorts that went out WITHOUT Hindi (and read 90% from India)
    core.store().replace("LanguageWatch", tr + _lr("H", [15] * 10, "held out")); got = HR.language_line()
    assert got.startswith("Hindi (India): a median 21% of a Short's watch time on 10 translated Shorts against 15% on 10 untranslated ones")     # the four are not Hindi's
    assert ". Spanish (Spain and Latin America): a median 0% of a Short's watch time on 14 translated Shorts" in got                         # ... but they are Spanish's (and Portuguese's)
    assert HR._sent_without({"note": "sent: es"}, "hi") and not HR._sent_without({"note": "sent: es"}, "es") and not HR._sent_without({"note": ""}, "hi") and not HR._sent_without({}, "hi")

def test_the_weekly_line_reads_the_sheet_it_is_given(tmp_path):                                      # D5 (CR8)
    other = core.LocalStore(str(tmp_path / "other.json")); other.ensure_tabs()
    other.append("LanguageWatch", _lr("T", [21] * 6, "translated") + _lr("H", [15] * 3, "held out"))
    want = HR.language_line(other); assert "too few to compare" in want and "6 translated Shorts" in want            # the line comes from the sheet it is given ...
    assert HR.language_line() == "no Short has been read by country yet"                                     # ... and the shared one says its own
    assert want in STR.weekly(NOW, other) and "read by country" not in STR.weekly(NOW)

def test_a_released_short_is_read_in_its_arm(monkeypatch, setting):                                  # TG6: release -> watch_tick, end to end
    setting("SHORT_LOCALIZE_HOLDOUT", "4"); setting("LANGUAGE_WATCH_ON", "TRUE")
    pool = [f"SHF9{k:02d}" for k in range(40)]; hid = next(i for i in pool if _by_hash(i)); kid = next(i for i in pool if not _by_hash(i))
    seen = _localize_is(monkeypatch); _short(monkeypatch, setting, hid); _short(monkeypatch, setting, kid, now=NOW + 48 * H, premise="What if the Moon left tonight, take 5?")
    assert _rc(hid, "youtube", "translations")[0] == REL.OFF and _rc(kid, "youtube", "translations")[0] == REL.KEPT and len(seen) == 1
    assert HR.watch_tick(NOW + 14 * D) == 2                                                                  # both are ten days old by then
    by = {r["id"]: r for r in _lw_rows()}; assert set(by) == {hid, kid}
    assert (by[hid]["arm"], by[hid]["yt_id"], by[hid]["note"]) == ("held out", _vid(hid), "") and (by[kid]["arm"], by[kid]["yt_id"]) == ("translated", _vid(kid))
    assert by[kid]["note"].startswith("sent: hi") and float(by[hid]["minutes"]) == 85.0                        # the fake stand-in: US 60 + IN 20 + BR 5
    for sid in (hid, kid): _drop(sid)

def test_the_line_is_empty_with_no_language(setting):                                                # TG7
    _plant("LanguageWatch", _lr("T", [21] * 6, "translated") + _lr("H", [15] * 3, "held out"))
    assert "read by country" in HR.language_line() and "read by country" in STR.weekly(NOW)                  # a language is on: the line is there
    setting("SHORT_LOCALIZE_ON", "FALSE"); assert HR.language_line() == "" and "read by country" not in STR.weekly(NOW)
    setting("SHORT_LOCALIZE_ON", "TRUE"); setting("SHORT_LOCALIZE_MAX", "0"); assert HR.language_line() == "" and "read by country" not in STR.weekly(NOW)
    setting("SHORT_LOCALIZE_MAX", "3"); setting("LOCALIZE_LANGS", ""); assert HR.language_line() == "" and "read by country" not in STR.weekly(NOW)

def test_per_day_zero_reads_nothing(monkeypatch, setting):                                           # TG8
    setting("LANGUAGE_WATCH_ON", "TRUE"); _shorts(["P1"]); _plant("Localizations", [_loc("P1", "YP1", 11)])
    asked = []; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append(v) or {"IN": 1.0})
    setting("LANGUAGE_WATCH_PER_DAY", "0"); assert HR.watch_tick(NOW) == 0 and not asked and not _lw_rows()
    setting("LANGUAGE_WATCH_PER_DAY", "-1"); assert HR.watch_tick(NOW + D) == 0 and not asked and not _lw_rows()
    setting("LANGUAGE_WATCH_PER_DAY", "1"); assert HR.watch_tick(NOW + 2 * D) == 1 and asked == ["YP1"]       # the same Short with a day's slot: read

def test_an_unreadable_tab_holds_nothing_back_and_says_so_once(monkeypatch, setting):                # TG5 (hours part)
    setting("SHORT_LOCALIZE_HOLDOUT", "4"); hid = next(i for i in (f"SHF8{k:02d}" for k in range(40)) if _by_hash(i)); assert HR.held_out(hid)
    real = core.store(); warns = []; monkeypatch.setattr(HR, "log", lambda m, lvl="INFO", *a, **k: warns.append((lvl, m)))
    class _Bad:
        def __init__(self, tab): self.tab = tab
        def rows(self, tab):
            if tab == self.tab: raise RuntimeError("sheet down")
            return real.rows(tab)
    for tab in ("LanguageWatch", "Localizations"):
        monkeypatch.setattr(HR, "store", lambda tab=tab: _Bad(tab)); warns.clear()
        assert HR.held_out(hid) is False                                                                     # nothing is held back on a count that cannot be read
        assert len(warns) == 1 and warns[0][0] == "WARN" and "nothing is held back" in warns[0][1]            # ... and it says so, once
        warns.clear(); assert HR.short_langs(hid)[:1] == ["hi"] and len(warns) == 1                          # the Short is translated (Hindi first)

# ---- RULING_U3I C1-C3 (row T-F314c): the hold-out decision beside F302's memory of a Short; no language, no hold-out; the unreadable tab ----
from tests.test_v12_f302 import TITLE, DESC

def _held_id(tag, held=True): return next(i for i in (f"{tag}{k:02d}" for k in range(40)) if _by_hash(i) == held)      # an id the lane holds out (or not), by the rule written once more above
_NO_LANG = [REL.OFF, "SHORT_LOCALIZE_ON is FALSE, or no language is set: the Short stays in English"]

def test_a_short_with_a_row_is_never_labelled_held_out(monkeypatch, setting):
    setting("SHORT_LOCALIZE_HOLDOUT", "4"); setting("LANGUAGE_WATCH_MIN", "10"); hid = _held_id("SHF3C1"); assert HR.held_out(hid)                  # an id the open lane would hold out
    seen = _localize_is(monkeypatch); got = {"title": TITLE, "description": DESC}; vid = "V_F314C_1"
    _plant("Localizations", [_loc(hid, vid, 0)])                                                                                   # it was translated and paid for on an earlier pass (TRUE)
    rc = REL._translations(vid, {"id": hid}, got, False, NOW)
    assert rc[0] == REL.DRIFT and rc[1].startswith("YouTube shows no title in") and not seen and [r["ok"] for r in _loc_rows(vid)] == ["TRUE"]   # its own word (a read-back that shows nothing): never "held out", no row, no model call
    setting("SHORT_LOCALIZE_HOLDOUT", "1"); kid = "SHF3C1K"; vid2 = "V_F314C_1B"; assert HR.held_out(kid)                               # "1" holds out every id
    _plant("Localizations", [{"ts": core.iso(NOW), "episode_id": kid, "yt_id": vid2, "langs": "", "ok": "DOWN"}])                  # a paid translation YouTube could never be asked for
    monkeypatch.setattr(PUB, "yt_read", lambda v: {}); rc = REL._translations(vid2, {"id": kid}, got, False, NOW + H)
    assert rc[0] == REL.WAITING and len(seen) == 1 and [r["ok"] for r in _loc_rows(vid2)] == ["DOWN", "TRUE"]                      # it is tried again with the languages of its row, never relabelled
    fresh = REL._translations("V_F314C_1C", {"id": "SHF3C1N"}, got, False, NOW)                                                    # a Short with no row yet IS still held out
    assert fresh[0] == REL.OFF and fresh[1].startswith("held out: one Short in 1") and [r["ok"] for r in _loc_rows("V_F314C_1C")] == ["HOLDOUT"] and len(seen) == 1

def test_a_failed_first_read_pays_nothing_and_labels_nothing(monkeypatch, setting):
    setting("SHORT_LOCALIZE_HOLDOUT", "4"); setting("LANGUAGE_WATCH_MIN", "10"); hid = _held_id("SHF3C2"); seen = _localize_is(monkeypatch); got = {"title": TITLE, "description": DESC}; vid = "V_F314C_2"
    _plant("Localizations", [{"ts": core.iso(NOW), "episode_id": hid, "yt_id": vid, "langs": "", "ok": "HOLDOUT"}])                 # held out on an earlier pass ...
    _plant("LanguageWatch", _lw("R", 10)); assert not HR.held_out(hid)                                                            # ... and the lane has ended since: held_out says False now
    real = REL.store; reads = []
    class _Once:                                                                                                                   # the FIRST read of tab Localizations fails, every later one works
        def __getattr__(s, k): return getattr(real(), k)
        def rows(s, tab):
            reads.append(tab)
            if tab == "Localizations" and reads.count("Localizations") == 1: raise OSError("tab down")
            return real().rows(tab)
    monkeypatch.setattr(REL, "store", lambda: _Once())
    assert REL._translations(vid, {"id": hid}, got, False, NOW) == [REL.WAITING, "tab Localizations could not be read: nothing is paid for until it can"] and not seen    # SF F2: nothing is paid for on a failed read
    rc = REL._translations(vid, {"id": hid}, got, False, NOW + H)                                                                  # the next pass reads the tab: its HOLDOUT row decides
    assert rc[0] == REL.OFF and rc[1].startswith("held out") and not seen and [r["ok"] for r in _loc_rows(vid)] == ["HOLDOUT"]

def test_no_language_writes_no_holdout_row(monkeypatch, setting):
    setting("SHORT_LOCALIZE_HOLDOUT", "4"); hid = _held_id("SHF3C3"); seen = _localize_is(monkeypatch); got = {"title": TITLE, "description": DESC}
    setting("SHORT_LOCALIZE_MAX", "0"); assert HR.held_out(hid) and HR.short_langs() == []                                          # the lane holds the id, but no language is set
    _short(monkeypatch, setting, hid); vid = _vid(hid)
    assert _rc(hid, "youtube", "translations") == _NO_LANG and not _loc_rows(vid) and not seen                                      # TG3: the "no language" word, as before, and no row for the hard end to count
    setting("SHORT_LOCALIZE_MAX", "3"); setting("LOCALIZE_LANGS", "")
    assert REL._translations("V_F314C_3B", {"id": hid}, got, False, NOW) == _NO_LANG and not _loc_rows("V_F314C_3B") and not seen   # LOCALIZE_LANGS empty: the same
    setting("LOCALIZE_LANGS", core.DEFAULTS["LOCALIZE_LANGS"][0])
    rc = REL._translations("V_F314C_3C", {"id": hid}, got, False, NOW); assert rc[0] == REL.OFF and rc[1].startswith("held out") and [r["ok"] for r in _loc_rows("V_F314C_3C")] == ["HOLDOUT"] and not seen   # languages back: held out again
    _drop(hid)

def test_switch_off_writes_no_holdout_row(monkeypatch, setting):
    setting("SHORT_LOCALIZE_HOLDOUT", "4"); hid = _held_id("SHF3C4"); assert HR.held_out(hid)                                       # the lane's own count would hold this id out
    setting("SHORT_LOCALIZE_ON", "FALSE"); seen = _localize_is(monkeypatch)
    assert REL._translations("V_F314C_4", {"id": hid}, {"title": TITLE, "description": DESC}, False, NOW) == _NO_LANG and not _loc_rows("V_F314C_4") and not seen   # TG2: translation switched off: the old word, no row

def test_lane_off_keeps_a_held_out_short_held_out(monkeypatch, setting):
    setting("SHORT_LOCALIZE_HOLDOUT", "4"); hid = _held_id("SHF3C5"); seen = _localize_is(monkeypatch); got = {"title": TITLE, "description": DESC}; vid = "V_F314C_5"
    rc = REL._translations(vid, {"id": hid}, got, False, NOW); assert rc[0] == REL.OFF and rc[1].startswith("held out: one Short in 4 stays in English")
    setting("SHORT_LOCALIZE_HOLDOUT", "0"); assert not HR.held_out(hid)                                                            # the lane is switched off after the Short was held out
    rc = REL._translations(vid, {"id": hid}, got, False, NOW + H)
    assert rc[0] == REL.OFF and rc[1].startswith("held out: a Short in the lane stays in English") and not seen and [r["ok"] for r in _loc_rows(vid)] == ["HOLDOUT"]   # TG9: still held out, in its own words; the control Short is never paid for

def test_a_holdout_row_that_cannot_be_written_waits_and_pays_nothing(monkeypatch, setting):
    setting("SHORT_LOCALIZE_HOLDOUT", "4"); hid = _held_id("SHF3C6"); seen = _localize_is(monkeypatch); real = REL.store
    class _NoLoc:                                                                                                                  # a write to tab Localizations fails; every other tab works
        def __getattr__(s, k): return getattr(real(), k)
        def append(s, tab, rows, *a, **k):
            if tab == "Localizations": raise OSError("sheet down")
            return real().append(tab, rows, *a, **k)
    monkeypatch.setattr(REL, "store", lambda: _NoLoc())
    _short(monkeypatch, setting, hid); monkeypatch.setattr(REL, "store", real); vid = _vid(hid)
    rc = _rc(hid, "youtube", "translations"); assert rc[0] == REL.WAITING and rc[1].startswith("the translation could not be done this pass") and not seen and not _loc_rows(vid)   # TG5: nothing paid, no row, the Short's other rows kept
    assert _rc(hid, "youtube", "playlist")[0] == REL.SENT
    REL.short(hid, now=NOW + H); rc = _rc(hid, "youtube", "translations")                                                          # the next pass writes the row it could not write
    assert rc[0] == REL.OFF and rc[1].startswith("held out") and [r["ok"] for r in _loc_rows(vid)] == ["HOLDOUT"] and not seen
    _drop(hid)

# ------------------------------------------------------------------ the last fix row F302e (RULING_U3J J5: TG G3, G4)
def test_a_negative_lag_reads_nothing_early(monkeypatch, setting):
    setting("LANGUAGE_WATCH_ON", "TRUE"); setting("LANGUAGE_WATCH_LAG_DAYS", "-3"); _shorts(["NL1"]); _plant("Localizations", [_loc("NL1", "YNL1", 5)])
    asked = []; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append((v, s, e)) or {"IN": 2.0})
    assert HR.watch_tick(NOW) == 0 and not asked and not _lw_rows()                                       # five days old: seven days and a lag floored at 0 - a lag that ran below zero would read it at four days, over a window past today
    assert HR.watch_tick(NOW + 3 * D) == 1 and asked == [("YNL1", "2026-12-11", "2026-12-17")]            # eight days old: its first SEVEN days d0 .. d0 + 6 (d0 = the day of its row), read once

def test_the_sweep_translates_every_short_it_runs():
    from tools import sweep as SW
    assert SW.TEST_SETTINGS["SHORT_LOCALIZE_HOLDOUT"] == "0"                                              # TG G4: no Short is held out by its id in a sweep, as in tests/conftest.py OLD_F314
