"""AF-L2 (the owner's audit fixes, RULING_AUDIT.md part 1 item b + rider M1): a reviewed long video never carries a clock on YouTube before his
Approve, whatever fails after the upload; bookkeeping never fails a finished video; an uploaded row that failed owns its slot. Fake mode, no network."""
import datetime as dt, os, shutil
from whatifs import core, notify as NT

AF_EP = "EP209912031117"          # this file's one whole production: an id no other test file uses

def _mailbox(monkeypatch):
    from whatifs import publish as PUB
    box = []; monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append(str(subj)) or True); return box

def test_a_reviewed_long_video_has_no_clock_on_youtube_before_his_approve_whatever_fails_after_the_upload(monkeypatch, setting):
    """Ruling 1b: SALVO_ON FALSE, CREATIVE_REVIEW_FIRST_N 1, the PILOT_DONE write raises after the upload. The upload itself goes up private with
    no publish time; the row waits AWAITING_APPROVAL with its yt_id (never FAILED); one review card is open; the slot is owned (no second video)."""
    from whatifs import episode as EP, manage as MG, publish as PUB
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    _mailbox(monkeypatch)
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    setting("SALVO_ON", "FALSE"); setting("CREATIVE_REVIEW_FIRST_N", "1"); setting("PILOT_DONE", "FALSE")
    real = EP.set_setting
    def set_(k, v):
        if k == "PILOT_DONE": raise RuntimeError("planted: the Sheet refused the PILOT_DONE write")
        return real(k, v)
    monkeypatch.setattr(EP, "set_setting", set_)
    slot = (core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        try: r = EP.produce(slot, episode_id=AF_EP)
        except Exception as e: r = {"raised": str(e)}
    finally: shutil.rmtree(os.path.join(core.WORK, AF_EP), ignore_errors=True)
    row = next((x for x in core.store().rows("Episodes") if x.get("episode_id") == AF_EP), {})
    assert row.get("yt_id"), (r, row)
    sent = (PUB._fake_get("youtube", row["yt_id"]).get("sent") or {}).get("status") or {}
    assert sent.get("privacyStatus") == "private" and not sent.get("publishAt"), sent              # the upload itself carries no clock
    assert row.get("status") == "AWAITING_APPROVAL", (r, row.get("status"))                       # never FAILED: bookkeeping never fails a finished video
    cards = [x for x in NT.open_rows() if x.get("dedupe_key") == f"review|{AF_EP}"]
    assert len(cards) == 1, [x.get("dedupe_key") for x in NT.open_rows()]
    assert (EP._slot_taken(core.store(), slot) or {}).get("episode_id") == AF_EP                  # its slot is owned: produce never makes a second video for it

def _slots(monkeypatch):
    from whatifs import manage as MG, governor as G
    monkeypatch.setattr(MG, "audit_gate", lambda eps: (True, "")); monkeypatch.setattr(G, "can_start_episode", lambda: (True, ""))
    t1 = core.now_utc() + dt.timedelta(hours=20); t2 = t1 + dt.timedelta(days=7)
    monkeypatch.setattr(MG, "next_slots", lambda n=3, after=None: [t1, t2])
    return t1.strftime("%Y-%m-%dT%H:%M:%SZ")

def test_a_failed_row_with_a_yt_id_owns_its_slot_and_one_without_is_tried_again(monkeypatch, setting):
    """Ruling 1b step 5: manage._produce_slot's `taken` and episode._slot_taken hold a FAILED row WITH a yt_id (it was uploaded); a FAILED row
    without one is offered again (its tries < 2), as before."""
    from whatifs import manage as MG, episode as EP
    setting("SALVO_ON", "FALSE"); s1 = _slots(monkeypatch); st = core.store()
    st.append("Episodes", [{"episode_id": "EPAFL2A", "slot_et": s1, "status": "FAILED", "notes": "attempts=1", "updated": core.iso()}])
    assert MG._produce_slot(st.rows("Episodes")) == s1 and EP._slot_taken(st, s1) is None          # nothing uploaded: the retry is offered
    st.update("Episodes", "episode_id", "EPAFL2A", {"yt_id": "VIDAFL2A"})
    assert MG._produce_slot(st.rows("Episodes")) != s1                                            # uploaded, then failed: never made and paid twice
    assert (EP._slot_taken(st, s1) or {}).get("episode_id") == "EPAFL2A"

def test_a_video_kept_private_after_a_failure_tells_him_once_and_says_when_youtube_refused(monkeypatch, setting):
    """Ruling 1b steps 2 and 4: the helper the failed gate and produce's handler call asks YouTube for private, writes the status it is given and
    sends ONE contract_hold alarm with Approve / Keep it private; when YouTube refuses, the alarm says it can go public on its slot."""
    from whatifs import episode as EP, publish as PUB
    _mailbox(monkeypatch); st = core.store()
    st.append("Episodes", [{"episode_id": "EPAFL2B", "slot_et": "2099-01-01T10:00:00Z", "status": "SCHEDULED", "yt_id": "VIDAFL2B", "title": "The Sun"}])
    EP._kept_private(st, "EPAFL2B", "VIDAFL2B", "The Sun", "planted", status="AWAITING_APPROVAL")
    EP._kept_private(st, "EPAFL2B", "VIDAFL2B", "The Sun", "planted", status="AWAITING_APPROVAL")
    assert (PUB._fake_get("youtube", "VIDAFL2B").get("fixed") or {}).get("privacy") == "private"
    assert next(x for x in st.rows("Episodes") if x["episode_id"] == "EPAFL2B")["status"] == "AWAITING_APPROVAL"
    al = [x for x in NT.open_rows() if x.get("dedupe_key") == "kept_private|EPAFL2B"]
    assert len(al) == 1 and al[0]["kind"] == "contract_hold" and "kept private" in al[0]["text"], al
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"refuse": ("privacy",)})
    st.append("Episodes", [{"episode_id": "EPAFL2C", "slot_et": "2099-01-01T10:00:00Z", "status": "FAILED", "yt_id": "VIDAFL2C", "title": "The Moon"}])
    EP._kept_private(st, "EPAFL2C", "VIDAFL2C", "The Moon", "planted")
    assert next(x for x in st.rows("Episodes") if x["episode_id"] == "EPAFL2C")["status"] == "FAILED"     # no status given: the row is left as it is
    al = [x for x in NT.open_rows() if x.get("dedupe_key") == "kept_private|EPAFL2C"]
    assert len(al) == 1 and "did NOT accept" in al[0]["text"], al
