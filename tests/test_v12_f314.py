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
    assert HR._langs()[0] == "hi" and HR.short_langs()[:1] == ["hi"] and HR.short_langs() == ["hi", "es", "pt"]            # the shipped cell: the owner's order, three languages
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
    _plant("LanguageWatch", _lw("Z", 2, minutes=0)); assert HR.held_out(hid)                                                # nine read (a Short that read 0 minutes WAS read)
    _plant("LanguageWatch", _lw("Y", 1, minutes=3))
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
    _plant("Localizations", [_loc("W1", "YW1", 8), _loc("W2", "YW2", 8, "HOLDOUT"), _loc("W3", "YW3", 2), _loc("EL", "YEL", 30)])
    monkeypatch.setitem(HR.FAKE_COUNTRY, "YW1", {"US": 50.0, "IN": 30.0, "BR": 5.0, "MX": 10.0}); monkeypatch.setitem(HR.FAKE_COUNTRY, "YW2", {"US": 40.0, "IN": 12.5})
    monkeypatch.setitem(HR.FAKE_COUNTRY, "YW3", {"IN": 99.0}); monkeypatch.setitem(HR.FAKE_COUNTRY, "YEL", {"IN": 99.0})
    asked = []; real = HR.by_country; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append((v, s, e)) or real(v, s, e))
    assert HR.watch_tick(NOW) == 2
    rows = {r["yt_id"]: r for r in _lw_rows()}; assert set(rows) == {"YW1", "YW2"}                     # the 2-day-old Short and the long video have none
    assert rows["YW1"]["arm"] == "translated" and rows["YW2"]["arm"] == "held out"
    assert float(rows["YW1"]["minutes"]) == 95.0 and float(rows["YW2"]["minutes"]) == 52.5            # the sum over every country
    b1, b2 = json.loads(rows["YW1"]["by_lang"]), json.loads(rows["YW2"]["by_lang"])
    assert b1["hi"] == 30.0 and b1["es"] == 10.0 and b1["pt"] == 5.0 and b1["fr"] == 0.0 and b2["hi"] == 12.5          # the minutes of the countries of each language
    assert asked == [("YW1", "2026-12-08", "2026-12-15"), ("YW2", "2026-12-08", "2026-12-15")]         # the first seven days of each Short
    assert HR.watch_tick(NOW + H) == 0 and len(asked) == 2 and len(_lw_rows()) == 2                     # the same day: nothing is read
    assert HR.watch_tick(NOW + D) == 0 and len(asked) == 2 and len(_lw_rows()) == 2                     # the next day: nothing is read twice
    assert HR.watch_tick(NOW + 5 * D) == 1 and asked[-1][0] == "YW3" and _lw_rows()[-1]["yt_id"] == "YW3"  # the young Short, once it is seven days old
    from whatifs import manage as MG; assert "HRW.watch_tick()" in inspect.getsource(MG.tick)                  # the daily tick makes the reading (a failure of it is a WARN, never a stopped tick)

def test_no_rows_yet_is_never_written_as_zero(monkeypatch, setting):
    setting("LANGUAGE_WATCH_ON", "TRUE")
    _shorts(["Z1", "Z2"]); _plant("Localizations", [_loc("Z1", "YZ1", 8), _loc("Z2", "YZ2", 30)])
    asked = []; ans = {"YZ1": {}, "YZ2": None}; monkeypatch.setattr(HR, "by_country", lambda v, s, e: asked.append(v) or ans[v])
    setting("LANGUAGE_WATCH_ON", "FALSE"); assert HR.watch_tick(NOW) == 0 and not asked and core.S("LANGUAGE_WATCH_DAY") == ""   # the switch off: no Short is asked
    setting("LANGUAGE_WATCH_ON", "TRUE")
    assert HR.watch_tick(NOW) == 0 and not _lw_rows() and asked == ["YZ2", "YZ1"]                       # no rows yet (and an error for the older one): nothing is written - never a 0
    assert core.S("LANGUAGE_WATCH_DAY") == "2026-12-16" and HR.watch_tick(NOW + H) == 0 and len(asked) == 2   # the day is stamped: the same day asks nobody again
    ans["YZ1"] = None; assert HR.watch_tick(NOW + D) == 0 and not _lw_rows()                            # the call failed: nothing either, the Short is asked again
    ans["YZ1"] = {"IN": 7.5, "US": 2.5}; assert HR.watch_tick(NOW + 2 * D) == 1                         # the day after, with minutes: the row appears
    r, = _lw_rows(); assert r["yt_id"] == "YZ1" and float(r["minutes"]) == 10.0 and r["note"] == "" and int(r["days"]) == 7
    assert HR.watch_tick(NOW + 3 * D) == 0 and len(_lw_rows()) == 1                                     # an error never turns into a "no country data" row, however old the Short

def test_a_short_youtube_never_shows_does_not_block_the_queue(monkeypatch, setting):
    setting("LANGUAGE_WATCH_ON", "TRUE"); setting("LANGUAGE_WATCH_PER_DAY", "5"); ids = [f"G{k}" for k in range(7)]; _shorts(ids)
    _plant("Localizations", [_loc(s, "Y" + s, 8) for s in ids[:6]] + [_loc("G6", "YG6", 8 - 1 / 24)])    # six old Shorts and one newer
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
