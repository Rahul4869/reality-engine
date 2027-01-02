"""THIRD PR T13 (the desk, 12 Dec 2026): the idle tick inside one billed minute. Measured by the desk on GitHub's job records (9-10 Dec, the OLD code):
30 idle ticks a day, 2 min 07-15 s each = 3 billed minutes. On the live road the new code's idle tick also builds the dashboard's snapshot
(dash.publish, Cloudflare set up) - on this file's stub of Google (tests/test_job2b_tick.py) its 24 tabs came ALONE, one request each, in every
tick - and wrote last month's two figures though they had not changed. MENDED: the snapshot's tabs come in the tick's one batch read
(manage.TICK_TABS) and governor.record_month_close writes a figure only when it changed. Nothing a tick does is left out: the same action, the
same snapshot, the same writes when a figure changes (tests/test_v12_strategy.py)."""
import copy
import re

from tests.test_job2b_tick import _live, _on_sheet
from whatifs import core


def _idle_tick_as_live(monkeypatch, setting, prep=None):
    from whatifs import dash as DS
    from whatifs import manage as MG
    from whatifs.org import finance as FIN
    _live(setting); setting("PRODUCE_AHEAD_HOURS", "0"); setting("DASH_ON", "TRUE")
    if prep: prep()
    snaps = []
    monkeypatch.setattr(DS, "publish", lambda: snaps.append(DS.build_snapshot()) or True)      # as on the live road: the snapshot is built in every tick (nothing leaves)
    MG.tick(); MG.tick()                                                                        # the day's first tick did its daily work (and what it spent moved the month's figure); the next is the idle tick of every half hour
    local = core.store(); d = copy.deepcopy(local.d)
    local.d = copy.deepcopy(d); monkeypatch.setattr(core, "_store", local); FIN.forget(); core._settings_cache = None
    _G, sent, _dispatched = _on_sheet(monkeypatch, True)
    answer, cells = core.requests.request, []
    def keep(method, url, **kw):
        if method != "GET" and "/values/Settings" in url: cells.extend(r[0] for r in (kw.get("json") or {}).get("values") or [])
        return answer(method, url, **kw)
    monkeypatch.setattr(core.requests, "request", keep)
    return MG.tick(), sent, snaps, cells


def test_t13_an_idle_tick_with_the_dashboard_reads_no_tab_alone_that_it_did_not_write(monkeypatch, setting):
    a, sent, snaps, _cells = _idle_tick_as_live(monkeypatch, setting)
    assert a == {"action": "idle"} and len(snaps) == 3 and snaps[-1].get("money") is not None, (a, len(snaps))
    writes = {t for m, t in sent if m != "GET"}
    alone = [t for m, t in sent if m == "GET" and t != "batchGet" and t not in writes]
    assert alone == [], f"tabs read alone in the idle tick: {alone}"
    assert len(sent) <= 9, [(m, t) for m, t in sent]                                            # measured 37 before (1 batch, 24 tabs alone, 8 reads and 4 writes of Settings)


def test_t13_an_idle_tick_of_the_quiet_hours_does_not_write_a_waiting_message_again(monkeypatch, setting):
    """2 Jan 2027: the suite ran at 07:57 and a message that waited for 08:00 was written anew at every tick (ten requests where nine are allowed)."""
    setting("QUIET_HOURS_IST", "00:00-23:59"); _a, sent, _snaps, _cells = _idle_tick_as_live(monkeypatch, setting)
    assert ("POST", "Owner_Actions") not in sent and len(sent) <= 9, [(m, t) for m, t in sent]


def test_t13_an_idle_tick_writes_last_months_figures_only_when_they_changed(monkeypatch, setting):
    _a, _sent, _snaps, cells = _idle_tick_as_live(monkeypatch, setting)
    assert not [c for c in cells if re.match(r"LAST_MONTH_(CAP|SPEND)_INR$", str(c))], cells       # unchanged: not written
    assert set(cells) <= {"ORG_WATCHDOG_AT", "EXEC_TICK_AT"}, cells                               # the two clocks the gates read stay written every tick
    from whatifs import governor as G
    core.set_setting("LAST_MONTH_SPEND_INR", "1234"); G.record_month_close()
    assert core.S("LAST_MONTH_SPEND_INR") == f"{G.own_spend_inr():.0f}"                           # a changed figure is written as before


def test_t13_an_idle_tick_reads_no_tab_alone_while_his_words_wait_and_after_the_seeds_are_judged(monkeypatch, setting):
    """THIRD PR (the desk, 12 Dec; Duet's review of 7a5a1fa, findings 5 and 6): once the seeds are loaded (SEED_DONE) every tick asks seedbook.judge,
    which reads Premise_Bench; while a word of his waits to be used once, or for its Short, touches.follow reads Palace_Items, Palace_Playbooks and
    Premise_Bench in every tick. Each of them comes in the tick's one batch read, never alone."""
    def prep():
        setting("SEED_ON", "TRUE"); setting("SEED_DONE", "2026-12-12T05:00:00Z added 29, refused 1")
        core.store().append("Owner_Desk", [{"n": "901", "ts": "2026-12-12T05:00:00Z", "verbatim": "use the upward rain idea once", "verdict": "TAKEN", "use": "once",
                                            "briefed": "2026-12-12T05:01:00Z", "how": "taken: used once"},
                                           {"n": "902", "ts": "2026-12-12T05:02:00Z", "verbatim": "a Short about a moon that blinks", "verdict": "TAKEN", "use": "topic",
                                            "briefed": "2026-12-12T05:03:00Z", "how": "taken: a Short topic"}])
    a, sent, _snaps, _cells = _idle_tick_as_live(monkeypatch, setting, prep)
    writes = {t for m, t in sent if m != "GET"}
    alone = [t for m, t in sent if m == "GET" and t != "batchGet" and t not in writes]; asked = list(sent)
    assert a == {"action": "idle"}, a
    assert [r["use"] for r in core.store().rows("Owner_Desk") if r["n"] in ("901", "902")] == ["once", "topic"]      # both words still wait: follow read for them
    assert alone == [], f"tabs read alone in the idle tick: {alone}"
    assert len(asked) <= 9, asked
