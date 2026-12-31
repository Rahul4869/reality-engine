"""JOB 2B N3 (LIVE_AUDIT M9 item 11; audit rows C9/F3).
C9 - run 47875228775: the weekly refresh wrote "models refreshed: ... 'gem_pro': '<the Pro id>'" and the next call met "<the Pro id> answers 'not
found'": the providers' list still names an id its maker no longer serves, so the refresh picked it again. MENDED: an id that answered 'not found'
for a role is remembered (TEXT_MODEL_STATE[role]["not_found"]) and the refresh never picks it again; a role whose current id is such an id is walked
at once (drift.revive: the newest id of its tier that answers), never left on it.
F3 - run 48455788308: "<the Flash id> has no row in MODEL_PRICES: ... costed at the higher of the Flash prices"; the Pro preview the drift switched to
had none either. MENDED: both rows, read on Google's own pricing page on 10 Dec 2026 (ai.google.dev/gemini-api/docs/pricing, now served at
aistudio.google.com/docs/pricing, Standard, paid tier, USD a million tokens): the Flash 0.75 in / 3.75 out / cache 0.075 to 31 Dec 2026 and 1.50 /
7.50 / 0.15 from 1 Jan 2027 (the page's own two dates); the Pro preview 2.00 in / 12.00 out / cache 0.20 (prompts up to 200k tokens). A row the
Sheet already holds (his hand or a price the drift verified) is never overwritten; the dated row costs a reply at the price in force that day."""
import datetime as dt, json
from whatifs import core, drift as DR, models as M
from tests.test_short_fixes import _drift_on, _live, _tab, _models_tab, _cards, G, GONE      # noqa: F401 (_drift_on: the drift switched on, as there)

OLDER = G + "2-pro"      # an older Pro id of the same tier that still answers

def test_c9_the_weekly_refresh_never_picks_again_an_id_that_answered_not_found(monkeypatch):
    _live(monkeypatch, [GONE, OLDER, G + "3.8-flash"], dead=(GONE,))
    _tab(gem_pro=GONE, gem_flash=G + "3.8-flash")
    assert M.ask("jury", "s", "p", want_json=False) == "fine" and _models_tab()["gem_pro"] == OLDER                  # the 404, the walk: the next Pro that answers
    monkeypatch.setattr(DR, "_REVIVED", {}, raising=False); M._models = None                                         # a later job: the weekly refresh (manage.py:636)
    assert M.discover_models(write=False).get("gem_pro") != GONE                                                     # BROKEN: the list's newest Pro, the dead one
    M.discover_models()
    assert _models_tab()["gem_pro"] == OLDER and not [r for r in core.store().rows("Model_Changes") if r.get("to") == GONE and r.get("kind") != "switch"], core.store().rows("Model_Changes")
    assert not [c for c in _cards("text_model_new") if GONE in c["text"]]

def test_c9_a_role_left_on_a_dead_id_is_walked_by_the_next_refresh(monkeypatch):
    _live(monkeypatch, [GONE, OLDER, G + "3.8-flash"], dead=(GONE, OLDER))                                           # the first walk: nothing of the tier answers
    _tab(gem_pro=GONE, gem_flash=G + "3.8-flash")
    M.ask("jury", "s", "p", want_json=False); assert _models_tab()["gem_pro"] == GONE and len(_cards("model_dead")) == 1      # told; the backup judged
    monkeypatch.setattr(DR, "_REVIVED", {}, raising=False); M._models = None
    _live(monkeypatch, [GONE, OLDER, G + "3.8-flash"], dead=(GONE,))                                                 # a day later the older Pro answers again
    M.discover_models()
    assert _models_tab()["gem_pro"] == OLDER, _models_tab()                                                          # BROKEN: the refresh kept the dead id

def test_f3_the_two_live_ids_get_their_rows_from_googles_page_once_and_never_over_a_row_he_has(monkeypatch):
    from whatifs import manage as MG
    flash, pro = G + "3.8-flash", G + "3.1-pro-preview"
    core.set_setting("MODEL_PRICES", json.dumps({pro: {"in": 9, "out": 99}})); core.set_setting("LIVE_AUDIT_N3_DONE", "")
    assert MG.n3_price_rows(core.store()) == [flash]                                                                 # his row stands; the missing one is written
    rows = json.loads(core.S("MODEL_PRICES")); assert rows[pro] == {"in": 9, "out": 99} and core.S("LIVE_AUDIT_N3_DONE")
    assert MG.n3_price_rows(core.store()) == []                                                                      # once
    core.set_setting("MODEL_PRICES", "{}"); core.set_setting("LIVE_AUDIT_N3_DONE", "")
    assert sorted(MG.n3_price_rows(core.store())) == sorted([flash, pro]) and DR.price_known(flash) and DR.price_known(pro)
    monkeypatch.setattr(DR, "now_utc", lambda: dt.datetime(2026, 12, 31, 23, 0, tzinfo=dt.timezone.utc))
    assert M._gem_prices("gem_flash", flash)[:2] == (0.75, 3.75) and M._gem_prices("gem_pro", pro)[:2] == (2.0, 12.0)
    monkeypatch.setattr(DR, "now_utc", lambda: dt.datetime(2027, 1, 1, 0, 30, tzinfo=dt.timezone.utc))
    assert M._gem_prices("gem_flash", flash)[:2] == (1.5, 7.5) and DR._row_of(flash)["read"] == 0.1              # the page's price from 1 Jan 2027
