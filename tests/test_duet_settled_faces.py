"""JOB 16 (the settled sweep): what reads the ONE table of his messages (tab Owner_Actions) on every face, and the kinds whose settling already
works. The helpers here (`live`, `faces`, `counts`, `mails`) are shared by every tests/test_duet_settled_*.py file. Fake mode only (WI_FAKE=1):
no GitHub, WhatsApp, e-mail, Sheet or Cloudflare is called; GitHub's answers are stand-ins set on builds.pr_state."""
import datetime as dt, re
from whatifs import core, notify as NT, dash as DS, wa as WA, digests as DG, publish as PUB


_MAILS = []          # every e-mail the code sent in this test: (subject, html)


def live(monkeypatch, setting):
    """The owner's faces as shipped (core.DEFAULTS of the face switches), every card delivered (no quiet hour, no daily cap), every mail kept."""
    for k in ("TWO_SCREENS_ON", "PHONE_SHAPE_ON", "OWNER_ACT_ONLY_ON", "DIGEST_WA_ON", "PR_MAIL_ON", "BUILDS_ON", "AUTO_MERGE_TWEAKS_ON"):
        setting(k, core.DEFAULTS[k][0])
    setting("NOTIFY_NOW_MAX_PER_DAY", "99")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    del _MAILS[:]
    monkeypatch.setattr(PUB, "email", lambda subject, html, kind="essential": _MAILS.append((str(subject), str(html))) or True)
    return _MAILS


def row(aid):
    return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)


def evening(now=None):
    """The 'Needs you' list of the evening (WhatsApp push + its mail), forced to be due now. Returns (pushed, mail_text)."""
    now = now or core.now_utc()
    core.set_setting("NEEDS_SENT", ""); core.set_setting("NEEDS_HOUR_IST", "0")
    pushed = []
    real = WA.push
    WA.push = lambda kind, row=None, now=None, text="": pushed.append(kind) or "wamid.TEST"
    try:
        before = len(_MAILS)
        DG.needs_tick(now)
        return pushed, " ".join(h for _s, h in _MAILS[before:])
    finally:
        WA.push = real


def faces(aid, mails=None):
    """Where the matter of row `aid` still stands in front of him: the dashboard (its docket, its alarms, an open row in any group), the WhatsApp
    'Needs you' list, the morning message's ALARM lines, and the rows the evening mail lists."""
    r = row(aid); text = NT.whole(r.get("text") or "", 60)
    out = []
    if any(c.get("id") == aid for c in DS._docket()): out.append("dashboard: docket")
    if any(a.get("id") == aid for a in DS._alarms(True)): out.append("dashboard: alarms")
    for g, rows in DS._groups(True).items():
        if any(x.get("id") == aid and x.get("verbs") for x in rows): out.append(f"dashboard: group {g} (open, with buttons)")
    if any(x.get("id") == aid for x in WA._decisions()): out.append("whatsapp: needs list")
    if text[:40] and text[:40] in DG.head(): out.append("whatsapp+mail: morning message")
    return out


def counts():
    """Every number of 'what waits for you' the faces show: notify.needs (the one definition), the morning head, the WhatsApp menu's
    'to decide', the dashboard's docket and the WhatsApp 'status' reply (which counts the docket)."""
    head = DG.head(); m = re.search(r"Needs you: (\d+)", head)
    menu = next(int(t.split()[0]) for p, _l, t in WA._menu_rows() if p == "MENU|needs")
    return {"needs": len(NT.needs()), "morning": int(m.group(1)) if m else None, "menu": menu, "docket": len(DS._docket())}


# ------------------------------------------------------------------ kinds that WORK (passing tests: the proof that the one table carries every face)
def _merge_card(n, kind="feature"):
    from whatifs import builds as BD
    return BD.build_ready(str(n), kind)


def test_a_merge_card_closed_on_github_leaves_every_face_at_the_next_tick_and_no_reminder_fires(monkeypatch, setting):
    from whatifs import builds as BD
    mails = live(monkeypatch, setting); BD.ensure_registered()
    aid = _merge_card(41)
    assert "dashboard: docket" in faces(aid) and "whatsapp: needs list" in faces(aid), faces(aid)
    assert counts() == {"needs": 1, "morning": 1, "menu": 1, "docket": 1}, counts()
    monkeypatch.setattr(BD, "pr_state", lambda n: {"merged": False, "state": "closed", "checks": "green"})      # he closed it on GitHub
    assert BD.sweep() == 1
    assert faces(aid) == [] and row(aid)["status"] == "ANSWERED" and row(aid)["answer"] == "closed on GitHub", (faces(aid), row(aid))
    assert counts() == {"needs": 0, "morning": 0, "menu": 0, "docket": 0}, counts()
    pushed, _mail = evening()
    assert pushed == [] and not [s for s, _h in mails if "need you" in s], (pushed, mails)        # no 'Needs you' push, no evening mail: nothing is open
    assert NT.alarm_retry() == 0 and NT.expire_defaults(now=core.now_utc() + dt.timedelta(days=30)) == 0      # no alarm retried, no default runs on it later


def test_a_tap_on_the_dashboard_settles_the_card_on_whatsapp_and_in_the_mail_too(monkeypatch, setting):
    from whatifs import builds as BD
    mails = live(monkeypatch, setting); BD.ensure_registered()
    aid = _merge_card(42)
    monkeypatch.setattr(BD, "merge_pr", lambda n, why="owner": (True, f"merged #{n}"))
    ok, note = DS.route("MERGE|42")
    assert ok, note
    assert faces(aid) == [] and counts()["needs"] == 0, (faces(aid), counts())
    pushed, mail = evening()
    assert pushed == [] and "#42" not in mail


def test_a_tap_on_whatsapp_settles_the_card_on_the_dashboard(monkeypatch, setting):
    from whatifs import builds as BD
    live(monkeypatch, setting); BD.ensure_registered()
    aid = _merge_card(43)
    monkeypatch.setattr(BD, "merge_pr", lambda n, why="owner": (True, f"merged #{n}"))
    ok, note = DS.route(f"ACT|{aid}|0")                                                     # WhatsApp's button is ACT|<id>|<i> through the same route
    assert ok and "merged #43" in note, note
    assert not any(c["id"] == aid for c in DS._docket()) and counts()["docket"] == 0


def test_a_stuck_memo_card_leaves_when_its_memo_is_resolved_by_the_department(monkeypatch, setting):
    from whatifs.org import memos as MEM
    live(monkeypatch, setting)
    st = core.store()
    aid = NT.send("org_stuck", "A department is stuck on memo M9. Drop or keep?", [("Keep", "KEEP M9"), ("Drop", "DROP M9")], tier="week",
                  default="nothing changes; the organisation works around it", dedupe_key="org_stuck|M9|0")
    assert "dashboard: group plan (open, with buttons)" in faces(aid)      # G2 (22 Dec 2026): a stuck department is the pipeline's own matter (memos.watchdog): the row stands, on no "Needs you" list
    monkeypatch.setattr(MEM, "rows", lambda st=None: [{"id": "M9", "status": "RESOLVED"}])
    assert MEM.owner_sweep(st) == 1 and faces(aid) == []


def test_a_contract_hold_card_leaves_when_the_video_is_no_longer_held(monkeypatch, setting):
    from whatifs import contract as CON
    live(monkeypatch, setting)
    core.store().append("Episodes", [{"episode_id": "EP202612110001", "status": "HOLD_QC", "title": "x"}])
    aid = NT.send("contract_hold", "EP202612110001 is HELD at the final check.", [("Fix", "FIX EP202612110001")], tier="now", urgent=True,
                  episode="EP202612110001", dedupe_key="contract|EP202612110001|final")
    assert "whatsapp: needs list" in faces(aid)
    core.store().update("Episodes", "episode_id", "EP202612110001", {"status": "KILLED"})
    assert CON.hold_sweep() == 1 and faces(aid) == [] and counts()["needs"] == 0


def test_a_settled_merge_card_never_comes_back_after_a_rerun_of_the_tick_or_at_the_months_turn(monkeypatch, setting):
    """Point 3 (e), the road that works: once the sweep closed a Merge card, the tick run again (twice) and the clocks of a turned month bring
    nothing back - no open row, no face, no default, no alarm. (A re-run of the CHECKS is GAP M6 in test_duet_settled_merge.py.)"""
    from whatifs import builds as BD, manage as MG
    live(monkeypatch, setting); BD.ensure_registered()
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")      # JOINB (R x M): a month that pays every tool - the tick sends no money line of M's (its card ends on the 1st by design: not this test's subject) - set at the join
    aid = _merge_card(44)
    monkeypatch.setattr(BD, "pr_state", lambda n: {"merged": True, "state": "closed", "checks": "green"})
    assert BD.sweep() == 1
    MG.tick(); MG.tick()
    month_on = core.now_utc() + dt.timedelta(days=32)
    assert NT.expire_defaults(now=month_on) == 0 and NT.alarm_retry(now=month_on) == 0
    assert faces(aid) == [] and not [r for r in NT.open_rows() if r.get("kind") == "build_ready"] and counts()["needs"] == 0
