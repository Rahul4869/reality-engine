"""JOIN6 (the desk's ruling 3, 12 Dec 2026): the product's promise for a script the script gate holds, proven as a test - not as a road of the rehearsal.
episode.produce sends a script held by a check of the viewer's seat back for ONE rewrite (whatifs/org/repairs.py rewrite: "the slot is written once
more: a fresh episode takes it at the next tick"): the episode is dropped before any picture is paid, the next tick's slot chooser
(manage._produce_slot) offers the same slot again, and a fresh episode - a new id, so a new line-up - writes the SAME topic and is made.
Red on 9cd3bb2: the dropped episode kept its promoted Short's ladder row USED, so the ladder gate refused the slot ("every Short with numbers
already has its long video, or its topic was passed over") and the slot waited for a Short; ladder.release (called by contract._drop_for_rewrite,
his own [Rewrite] answer's act too) gives the topic back. Here the promise line-up holds the episode, as a real pair of readers can."""
import os, shutil
import pytest
from whatifs import core, contract as CON, episode as EP, governor as GOV, ladder as LAD, manage as MG, notify as NT
from whatifs.org import layman as LAY, repairs as RP

TOPIC = {"id": "SHJ6", "premise": "What if rain fell upward for an hour?", "title": "What If a Tiny Rain Appeared on Your Table?", "state": "PROMOTED",
         "hook_line": "A tiny rain landed on your table."}
SLOT = "2099-12-01T15:00:00Z"
SEAT = [("viewer_probe", "from the first 30 s alone a first-time reader could not tell what the video is about")]
SETTINGS = (("REPAIR_LOOP_ON", "TRUE"), ("ORG_ON", "TRUE"), ("PALACE_ON", "TRUE"), ("LADDER_ON", "TRUE"), ("SHORTS_TRACK_ON", "TRUE"), ("OWNER_NEXT_PREMISE", ""),
            ("LAYMAN_ON", "TRUE"), ("LAYMAN_PROBE_ON", "TRUE"), ("PRODUCE_AHEAD_HOURS", "720"),
            ("OPENING_SHORT_ON", "FALSE"))          # the Short's kept footage has its own tests (test_v12_opening); the topic still comes from the promoted Short

def _rows(): return core.store().rows("Episodes")
def _row(ep): return next(e for e in _rows() if e["episode_id"] == ep)

def _production(monkeypatch, setting, held):
    """A production on a fresh Sheet with one promoted Short; the line-up holds every episode `held(ep)` names (the real readers' verdict)."""
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import publish as PUB
    for k, v in SETTINGS: setting(k, v)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    core.store().append(LAD.TAB, [dict(TOPIC)])
    real = LAY.probe
    def probe(seed, title, units, text="", episode=None, premise=""):         # THIRD PR: probe's sixth parameter (T6, the line-up's decoys never say the premise's words)
        r = real(seed, title, units, text, episode, premise)
        return dict(r, status="fail", why="from the first 30 s alone a first-time reader could not tell what the video is about: claude took it for another video") if held(episode) else r
    monkeypatch.setattr(LAY, "probe", probe)
    return MG.next_slots(1)[0].strftime("%Y-%m-%dT%H:%M:%SZ")

def _clean():
    for e in _rows(): shutil.rmtree(os.path.join(core.WORK, e["episode_id"]), ignore_errors=True)

FIRST = "EP209906130917"      # JOINB: an id no other test file uses (test_v12_motion owns the one this file had; its test of that rule was red)

def test_join6_a_slot_held_by_the_line_up_is_written_once_more_at_the_next_tick_about_the_same_topic_and_made(monkeypatch, setting):
    slot = _production(monkeypatch, setting, lambda ep: ep == FIRST)
    try:
        r1 = EP.produce(slot, episode_id=FIRST)
        assert r1.get("ok") is False and r1.get("skipped") == "rewrite" and r1["problems"] == ["contract:viewer_probe"], r1
        assert _row(FIRST)["status"] == "DROPPED" and RP.rewrites(slot) == 1, _row(FIRST)                     # dropped before any picture, its one rewrite counted
        lr = LAD.row("SHJ6"); assert lr["state"] == "PROMOTED" and not lr.get("episode_id") and FIRST in str(lr.get("note")), lr      # the topic is given back
        nxt = MG._produce_slot(_rows())
        assert nxt == slot, ("the next tick does not offer the held slot again", nxt, slot, LAD.why_not())   # the promise: the slot is written once more
        r2 = EP.produce(nxt)
        assert r2.get("ok"), ("the slot's fresh episode was not made", r2.get("problems"), r2.get("skipped"), r2.get("why"))
        fresh = r2["episode"]; row2 = _row(fresh)
        assert fresh != FIRST and row2["slot_et"] == slot and row2["status"] not in ("DROPPED", "HOLD_QC", "FAILED"), row2
        assert row2["premise"] == TOPIC["premise"] and _row(FIRST)["premise"] == TOPIC["premise"], (row2["premise"], _row(FIRST)["premise"])      # (a) the SAME topic
        lr = LAD.row("SHJ6"); assert lr["state"] == "USED" and lr["episode_id"] == fresh and LAD.used_by(fresh) and not LAD.used_by(FIRST), lr      # ... and `use` marks it the fresh one's
        vp = [x["status"] for x in core.store().rows("Feature_Ledger") if x.get("feature") == "viewer_probe" and x.get("episode_id") == fresh]
        assert vp and vp[-1] == "PASS", vp
    finally: _clean()

def test_join6_a_second_hold_of_the_slot_is_his_card_once_and_its_topic_is_not_given_back_again(monkeypatch, setting):
    slot = _production(monkeypatch, setting, lambda ep: True)                                             # (b) the readers hold every script of the slot
    try:
        r1 = EP.produce(slot, episode_id=FIRST); assert r1.get("skipped") == "rewrite", r1
        r2 = EP.produce(MG._produce_slot(_rows()) or "no slot offered")
        fresh = r2.get("episode"); assert r2.get("held") is True and r2["problems"] == ["contract:viewer_probe"], r2
        assert _row(fresh)["status"] == "HOLD_QC" and RP.rewrites(slot) == 1, _row(fresh)                      # no second rewrite: the hold of today
        cards = [x for x in NT.needs() if x.get("episode_id") == fresh]; assert len(cards) == 1, cards        # his card, once
        lr = LAD.row("SHJ6"); assert lr["state"] == "USED" and lr["episode_id"] == fresh, lr                   # the topic stays with the held film
        assert MG._produce_slot(_rows()) != slot                                                              # no third paid script for the slot
    finally: _clean()

@pytest.fixture
def loop(setting):
    for k, v in SETTINGS: setting(k, v)
    return setting

def _used(ep, rid="SHJ6", state="USED"):
    core.store().append("Episodes", [{"episode_id": ep, "slot_et": SLOT, "status": "PLANNING", "notes": "attempts=1", "updated": "2026-11-20T12:00:00Z"}])
    core.store().append(LAD.TAB, [dict(TOPIC, id=rid, state=state, episode_id=ep)])

def test_join6_the_topic_is_given_back_only_when_the_retry_is_paid_by_the_rules_that_always_decided(monkeypatch, loop):
    """(c) the once-a-slot rule, REPAIR_REWRITES_MONTH and governor.extras_allowed still decide; a refused retry keeps the topic where it is."""
    _used("EPJ6C1"); monkeypatch.setattr(GOV, "extras_allowed", lambda est, kind="extra": (False, "the month is full"))
    assert RP.rewrite("EPJ6C1", SLOT, SEAT, 10.0) is False and LAD.row("SHJ6")["state"] == "USED" and LAD.row("SHJ6")["episode_id"] == "EPJ6C1"
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, kind="extra": (True, "inside the allowance"))
    loop("REPAIR_REWRITES_MONTH", "0")
    assert RP.rewrite("EPJ6C1", SLOT, SEAT, 10.0) is False and LAD.row("SHJ6")["state"] == "USED"
    loop("REPAIR_REWRITES_MONTH", "2")
    assert RP.rewrite("EPJ6C1", SLOT, SEAT, 10.0) is True and _row("EPJ6C1")["status"] == "DROPPED"
    assert LAD.row("SHJ6")["state"] == "PROMOTED" and not LAD.row("SHJ6").get("episode_id")
    _used("EPJ6C2", rid="SHJ6B")                                                                            # the slot's fresh episode took another row
    assert RP.rewrite("EPJ6C2", SLOT, SEAT, 10.0) is False and LAD.row("SHJ6B")["state"] == "USED"          # once a slot: never given back twice

def test_join6_a_release_gives_back_only_that_episodes_own_used_row(loop):
    """(d) a Short he passed over, one that left its window, another video's topic and his own locked topic's override are never brought back;
    an override the dropped video used is open again."""
    _used("EPJ6D1")
    core.store().append(LAD.TAB, [dict(TOPIC, id="SHJ6S", state="SKIPPED", episode_id="EPJ6D1"), dict(TOPIC, id="SHJ6P", state="PASSED", episode_id="EPJ6D1"),
                                  dict(TOPIC, id="SHJ6O", state="USED", episode_id="EPJ6D9"), {"id": "OVJ6", "state": "OVERRIDE_USED", "episode_id": "EPJ6D2", "by": "owner_brief"}])
    assert LAD.release("EPJ6D1") == ["SHJ6"]
    st = {r["id"]: (r["state"], r.get("episode_id") or "") for r in LAD.rows()}
    assert st["SHJ6"] == ("PROMOTED", "") and st["SHJ6S"] == ("SKIPPED", "EPJ6D1") and st["SHJ6P"] == ("PASSED", "EPJ6D1") and st["SHJ6O"] == ("USED", "EPJ6D9"), st
    assert LAD.release("EPJ6D1") == [] and LAD.release("") == [] and LAD.release(None) == []                # nothing twice, nothing for no episode
    assert LAD.release("EPJ6D2") == ["OVJ6"] and LAD.row("OVJ6")["state"] == "OVERRIDE" and not LAD.row("OVJ6").get("episode_id")
    core.store().append("Episodes", [{"episode_id": "EPJ6D9", "slot_et": SLOT, "status": "HOLD_QC", "notes": "attempts=1", "updated": "2026-11-20T12:00:00Z"}])
    CON._drop_for_rewrite("EPJ6D9", "his Rewrite")                                                         # his own [Rewrite] answer's act gives it back too
    assert LAD.row("SHJ6O")["state"] == "PROMOTED"
