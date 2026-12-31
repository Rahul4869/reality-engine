"""DASH1 L (the desk's ruling, 13 Dec 2026): a card whose deadline passed while the pipeline was not running LAPSES with nothing done - at the first
tick after his Resume no November default runs (nothing posted, merged or changed); a card a few hours late in a running pipeline still runs its default
exactly as before; ONE line tells him, once, and leaves by itself; while paused no stale card is listed and no card past its deadline offers a live tap
or says "in now". Fake mode, a fresh local store (tests/conftest.py)."""
import datetime as dt, json
from whatifs import core, notify as NT

NOW = core.now_utc()

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _card(kind, hours_late, default="posted by your silence", buttons=(("Approve", "SPECIAL APPROVE S1"), ("Remake", "SPECIAL REMAKE short")), ep="S1"):
    """An OPEN row of `kind` whose deadline passed `hours_late` hours ago (made 72 hours before its deadline)."""
    exp = NOW - dt.timedelta(hours=hours_late); aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(exp - dt.timedelta(hours=72)), "tier": "week", "kind": kind, "episode_id": ep,
                                           "text": f"A {kind} card.", "buttons": json.dumps([list(b) for b in buttons]), "default_action": default,
                                           "expires_at": _iso(exp), "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": "",
                                           "dedupe_key": f"{kind}|{aid}", "urgent": ""}])
    return aid

def _row(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)

def _spy_special(monkeypatch):
    from whatifs import specials as SP
    ran = []
    monkeypatch.setattr(SP, "_ready_silence", lambda row: ran.append(row["id"]) or "posted")      # specials.register reads it at every _ensure_handlers
    return ran

def test_a_november_special_ready_does_not_post_at_the_first_tick_after_resume(monkeypatch):
    ran = _spy_special(monkeypatch)
    aid = _card("special_ready", 24 * 30)
    NT.expire_defaults()
    assert ran == [] and _row(aid)["status"] == NT.LAPSED and _row(aid)["answer"].startswith("lapsed")
    assert _row(aid)["episode_id"] == "S1" and _row(aid)["text"] == "A special_ready card."      # nothing deleted: what it concerned stays on the row

def test_a_stale_build_ready_does_not_merge(monkeypatch):
    NT._ensure_handlers(); ran = []
    monkeypatch.setitem(NT.DEFAULTS, "build_ready", lambda row: ran.append(row["id"]))
    from whatifs import builds as BD
    monkeypatch.setattr(BD, "ensure_registered", lambda: None)
    aid = _card("build_ready", 24 * 20, default="auto-merge 24 h after every check is green", buttons=(("Merge now", "MERGE"), ("Reject", "REJECT")), ep="")
    NT.expire_defaults()
    assert ran == [] and _row(aid)["status"] == NT.LAPSED

def test_every_kind_with_a_default_handler_lapses_with_nothing_run(monkeypatch):
    NT._ensure_handlers(); kinds = sorted(NT.DEFAULTS); ran = []
    assert {"special_ready", "build_ready", "build_wait", "creative_review", "floor_eye", "org_lever", "risk_gone"} <= set(kinds)
    monkeypatch.setattr(NT, "_ensure_handlers", lambda: None)
    for k in kinds: monkeypatch.setitem(NT.DEFAULTS, k, lambda row: ran.append(row["kind"]))
    ids = [_card(k, 24 * 20, ep="") for k in kinds]
    NT.expire_defaults()
    assert ran == [k for k in kinds if k in NT.PROTECTIVE] and [_row(a)["status"] for a in ids] == [("DEFAULTED" if k in NT.PROTECTIVE else NT.LAPSED) for k in kinds]      # MEND3 M2: a protective default runs

def test_a_card_three_hours_late_in_a_running_pipeline_still_runs_its_default(monkeypatch):
    ran = _spy_special(monkeypatch)
    aid = _card("special_ready", 3)
    assert NT.expire_defaults() == 1
    assert ran == [aid] and _row(aid)["status"] == "DEFAULTED"
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "lapsed"]          # no line when nothing lapsed

def test_the_one_line_appears_once_on_both_screens_and_leaves_by_itself(monkeypatch):
    _spy_special(monkeypatch)
    for h in (24 * 30, 24 * 29, 24 * 20): _card("special_ready", h)
    NT.expire_defaults(); NT.expire_defaults()
    lines = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "lapsed"]
    a, b = ((NOW - dt.timedelta(hours=h)).astimezone(NT.IST) for h in (24 * 30, 24 * 20))           # REST W5 (a pin moved by design): the days his answers were due, never "long passed"
    span = f"{a.day}-{b.day} {b:%b}" if (a.year, a.month) == (b.year, b.month) else f"{a.day} {a:%b}-{b.day} {b:%b}"
    assert len(lines) == 1 and lines[0]["text"] == f"3 old items due {span} were closed. Nothing was posted, merged or changed."
    assert lines[0]["status"] == "ANSWERED" and lines[0]["channel"] == "self"                         # closed: never "Needs you", never a tap
    assert [r["id"] for r in NT.group_rows("decided")] == [lines[0]["id"]] and not NT.needs()
    from whatifs import dash as DS
    assert [c["title"] for c in DS._decided_two()] == [lines[0]["text"]]
    later = NT.now_utc() + dt.timedelta(hours=49)
    assert NT.group_rows("decided", later) == [] and DS._decided_two(later) == []                       # 48 hours, then it leaves

def test_paused_no_stale_card_is_listed_and_a_late_one_has_no_live_tap(monkeypatch, setting):
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): with the one rule a card past its deadline leaves the list (notify.asks_him); this pins the words the older list shows on it
    setting("PAUSED", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")      # the shipped value (the older tests run with it off: conftest OLD_SCREENS)
    old = _card("special_ready", 24 * 25); late = _card("scout_price", 5, default="the price is kept", buttons=(("Use it", "USE"), ("Keep", "KEEP")), ep="")
    week = _card("week_pick", 24 * 20, default="", buttons=(("Topic 1", "WATCH B1"), ("Topic 2", "WATCH B2")), ep="")
    assert [r["id"] for r in NT.needs()] == [late] and week not in [r["id"] for g in NT.GROUPS for r in NT.group_rows(g)]
    from whatifs import dash as DS, wa as WA
    snap = DS.build_snapshot()
    ids = [c["id"] for c in snap["docket"]]
    assert old not in ids and late in ids
    c = next(c for c in snap["docket"] if c["id"] == late)
    assert c["verbs"] == {} and c["overdue"] is True and "while paused" in c["default_label"] and "closes with nothing done" in c["default_label"]
    assert [r["id"] for r in WA._decisions()] == [late] and WA._decision(_row(late))[2].startswith("Its time ended")
    assert NT.answer(old, "SPECIAL APPROVE S1").startswith(NT.SETTLED) and _row(old)["status"] == NT.LAPSED      # a tap on an old message acts on nothing

def test_the_page_says_the_late_cards_words_and_never_in_now():
    page = open("mission_control/mission_control.html", encoding="utf-8").read()
    assert 'const sub = c.overdue ? String(c.default_label || "")' in page and ': c.overdue ? `<div class="fuse"><p>${esc(c.default_label)}</p></div>`' in page

def test_the_cell_at_0_keeps_every_default_however_late(monkeypatch, setting):
    setting("CARD_LAPSE_H", "0"); setting("CARD_OLD_DAYS", "0"); ran = _spy_special(monkeypatch)
    aid = _card("special_ready", 24 * 30)
    NT.expire_defaults()
    assert ran == [aid] and _row(aid)["status"] == "DEFAULTED" and NT.stale(_row(aid)) is False
