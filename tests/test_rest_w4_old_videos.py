"""REST W4: a film or Short a sweep or the HD gate passes over for its age gets ONE row with Publish it / Leave it private; silence does nothing. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _card(kind, ep, days, default):
    made = core.now_utc() - dt.timedelta(days=days); aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "now", "kind": kind, "episode_id": ep, "text": f"A {kind} row.",
                                           "buttons": json.dumps([["Approve", f"APPROVE {ep}"]]), "default_action": default, "expires_at": _iso(made + dt.timedelta(hours=24)),
                                           "status": "DEFAULTED", "answered_at": _iso(made + dt.timedelta(hours=24)), "answer": default, "channel": "",
                                           "delivered_at": "", "dedupe_key": f"{kind}|{ep}", "urgent": ""}])
    return aid

def _film(ep): core.store().append("Episodes", [{"episode_id": ep, "status": "AWAITING_APPROVAL", "title": "A test film", "notes": ""}])

def _short(sid, days):
    made = core.now_utc() - dt.timedelta(days=days)
    core.store().append("Specials", [{"ts": _iso(made), "id": sid, "kind": "short", "status": "AWAITING_APPROVAL", "checks": "pass", "made": _iso(made), "title": "A test Short"}])

def _asks(ref=None): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == NT.OLD_KIND and (ref is None or r.get("episode_id") == ref)]

def _review(monkeypatch, setting):
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); ran = []
    monkeypatch.setattr(CON, "approve_by_silence", lambda ep, row=None: ran.append(ep) or "approved")
    _film("R_OLD"); _card("creative_review", "R_OLD", 30, "approved by your silence")
    _film("R_NEW"); _card("creative_review", "R_NEW", 2, "approved by your silence")
    return CON, ran

def test_one_row_per_old_video_and_a_second_sweep_adds_none(monkeypatch, setting):
    CON, ran = _review(monkeypatch, setting)
    for _tick in range(3): CON.review_sweep()
    assert ran == ["R_NEW", "R_NEW", "R_NEW"]                                          # the old film: nothing approved
    rows = _asks()
    assert len(rows) == 1 and rows[0]["episode_id"] == "R_OLD" and rows[0]["status"] == "OPEN", rows
    r = rows[0]; assert [b[0] for b in json.loads(r["buttons"])] == ["Publish it", "Leave it private"]
    assert "'A test film'" in r["text"] and "kept private" in r["text"] and "same checks" in r["text"]
    assert NT.OLD_KIND not in NT.DEFAULTS and NT.OLD_KIND not in NT.PROTECTIVE and NT.klass(NT.OLD_KIND) == NT.CARD
    assert NT.optional(r) and r["id"] not in {x["id"] for x in NT.needs()}             # G2 (22 Dec 2026): it stays private by itself, so his tap is optional: on the video's own row, not in "Needs you"
    assert 3 < len(NT.name(NT.OLD_KIND)) <= 24

def test_publish_it_publishes_nothing_itself_and_sends_it_down_the_normal_path_once(monkeypatch, setting):
    CON, ran = _review(monkeypatch, setting)
    CON.review_sweep(); ran.clear(); aid = _asks("R_OLD")[0]["id"]
    out = NT.answer(aid, json.loads(_asks("R_OLD")[0]["buttons"])[0][1])
    assert ran == [] and "checks" in out                                                # the tap itself: nothing approved
    CON.review_sweep()
    assert ran == ["R_OLD", "R_NEW"] and len(_asks()) == 1                              # the next sweep: the same road as a fresh one; no second row

def test_leave_it_private_closes_the_row_and_nothing_is_ever_published(monkeypatch, setting):
    CON, ran = _review(monkeypatch, setting)
    CON.review_sweep(); ran.clear(); a = _asks("R_OLD")[0]
    NT.answer(a["id"], json.loads(a["buttons"])[1][1])
    for _tick in range(2): CON.review_sweep()
    assert ran == ["R_NEW", "R_NEW"] and len(_asks()) == 1 and _asks()[0]["status"] == "ANSWERED"

def test_silence_does_nothing_and_the_row_leaves_by_itself(monkeypatch, setting):
    CON, ran = _review(monkeypatch, setting)
    CON.review_sweep(); ran.clear(); a = _asks("R_OLD")[0]
    later = core.now_utc() + dt.timedelta(days=core.S("CARD_OLD_DAYS", float), hours=1)
    assert NT.expire_defaults(later) >= 0 and _asks()[0]["status"] in ("DEFAULTED", "EXPIRED") and a["id"] not in {x["id"] for x in NT.needs()}
    assert _asks()[0]["answer"] == "it stays private"
    CON.review_sweep()
    assert "R_OLD" not in ran and len(_asks()) == 1                                     # still private; never asked twice

def test_the_eye_and_ready_sweeps_and_the_hd_gate_ask_once_too(monkeypatch, setting):
    from whatifs.org import floor as FL
    from whatifs import specials as SP, hdgate as HG
    setting("TWO_SCREENS_ON", "TRUE"); seen = []
    monkeypatch.setattr(FL, "_approve_eye", lambda ep, msg=None: seen.append(ep) or False)
    monkeypatch.setattr(SP, "_ready_silence", lambda row: seen.append(row["episode_id"]) or "posted")
    monkeypatch.setattr(HG, "finish", lambda vid, wait_s=0, now=None: seen.append(vid) or (HG.PUBLIC, 1, ""))
    _film("E_OLD"); _card("floor_eye", "E_OLD", 30, "approved by your silence")
    _short("S_OLD", 30); _card("special_ready", "S_OLD", 30, "posted after 24 hours when its checks passed")
    core.store().append(HG.TAB, [{"vid": "vOld", "kind": "short", "uploaded": _iso(core.now_utc() - dt.timedelta(days=30)), "cap_min": 30, "ai": "TRUE",
                                  "state": HG.WAITING, "public_at": "", "hd": "", "minutes": "", "note": ""}])
    for _tick in range(2): FL.eye_sweep(); SP.ready_sweep(); HG.tick()
    assert seen == [] and sorted(r["episode_id"] for r in _asks()) == ["E_OLD", "S_OLD", "vOld"]
    assert HG.row("vOld")["note"] == HG.OLD_NOTE
    for r in _asks(): NT.answer(r["id"], json.loads(r["buttons"])[0][1])
    assert seen == []
    FL.eye_sweep(); SP.ready_sweep(); HG.tick()
    assert sorted(seen) == ["E_OLD", "S_OLD", "vOld"] and len(_asks()) == 3

def test_the_cell_at_0_asks_nothing(monkeypatch, setting):
    CON, ran = _review(monkeypatch, setting); setting("CARD_OLD_DAYS", "0")
    CON.review_sweep()
    assert sorted(ran) == ["R_NEW", "R_OLD"] and _asks() == []
