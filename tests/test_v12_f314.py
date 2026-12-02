"""v12 F314 (steps 1-2): Hindi first, and the held-out lane - one Short in four stays in English (by its id) until ten of them have been read, so the gain of
translation is a number and not a belief. Fake mode only: no keys, no network. Steps 3-4 (the reading by country, the line) add their own tests to this file."""
import hashlib
import pytest
from whatifs import hours as HR, publish as PUB, release as REL, core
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
