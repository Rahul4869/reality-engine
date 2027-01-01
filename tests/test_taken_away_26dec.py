"""Taken away (26 Dec 2026): red tests for every real fault found when each outside dependency is removed for a day."""
import datetime as dt, errno, subprocess, sys
import pytest
from whatifs import cli, core, drift as DR, notify as NT, publish as PUB, shorts2 as SH, storypics as PICS, storyrun as STR, storyshort as ST, storyvoice as SV, voice as VO, wa as WA

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)


def _owners(): return core.store().rows("Owner_Actions")


def _prep_storyrun(setting, monkeypatch, tmp_path):
    setting("STORY_ON", "TRUE")
    monkeypatch.setattr(STR, "_voice_cell", lambda: "")
    monkeypatch.setattr(STR, "WORK", str(tmp_path))
    monkeypatch.setattr(STR, "_pays", lambda *a, **k: (True, ""))
    from whatifs import preflight as PF, publicdoor as DOOR, governor as G
    monkeypatch.setattr(PF, "drive_room", lambda *a, **k: True)
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    monkeypatch.setattr(G, "film_holds", lambda *a, **k: True)


def test_1_writer_404_tells_owner_about_missing_model_not_bad_story(setting, monkeypatch, tmp_path):
    _prep_storyrun(setting, monkeypatch, tmp_path)
    monkeypatch.setattr(ST, "story", lambda *a, **k: (_ for _ in ()).throw(
        ST.Unwritten("the writer did not answer, and no story lies ready (all models failed for story_writer: Claude 404: model_not_found)")))
    r = STR.run(force=True, publish=True, now=NOW)
    assert not r["ok"]
    rows = _owners()
    assert rows, "owner was not told when the writer model answered 404"
    text = rows[-1]["text"].lower()
    assert "did not pass its own check" not in text, rows[-1]["text"]
    assert "404" in text or "model" in text or "service" in text, rows[-1]["text"]


def test_2_gemini_judge_gone_spends_nothing_and_tells_owner_once(setting, monkeypatch, tmp_path):
    _prep_storyrun(setting, monkeypatch, tmp_path)
    fake_story = {"title": "What If Rain Fell Up?", "power": "upward rain", "figures": [], "beats": [{"lines": [{"who": "NARRATOR", "say": "Rain fell up.", "tone": "calm"}], "shots": [{"start": "rain", "seconds": 3}]}], "ask_line": {"say": ""}}
    monkeypatch.setattr(ST, "story", lambda *a, **k: {"story": fake_story, "story_notes": ["judge: nobody judged it, it did not answer"]})
    monkeypatch.setattr(ST, "script", lambda s: {"story": s, "beats": s["beats"]})
    monkeypatch.setattr(ST, "text", lambda s: "Rain fell up.")
    monkeypatch.setattr(ST, "_name", lambda s, ep: "rain-up")
    from whatifs import storycold as COLD, storylayer as LAY
    monkeypatch.setattr(COLD, "asked", lambda s, sl: ("FALSE", s))
    monkeypatch.setattr(LAY, "missing", lambda s: "")
    paid = []
    monkeypatch.setattr(PICS, "frame_zero", lambda *a, **k: paid.append("frame_zero") or (fake_story, {"status": "named"}))
    monkeypatch.setattr(SV, "speak", lambda *a, **k: paid.append("voice") or {})
    monkeypatch.setattr(PICS, "make", lambda *a, **k: paid.append("pics") or {})
    r = STR.run(force=True, publish=True, now=NOW)
    assert not r["ok"]
    assert paid == [], f"paid for {paid} while the Gemini judge did not answer"
    rows = [x for x in _owners() if x.get("dedupe_key") == "special|lost|judge"]
    assert len(rows) == 1 and "judge" in rows[0]["text"].lower(), _owners()


def test_3_voice_seller_gone_tells_owner_after_a_day_not_three_days():
    rec = {"id": "SH202701201200", "ts": core.iso(NOW), "kind": "short", "status": SH.MAKING, "voice_tries": 0}
    core.store().append("Specials", [rec])
    err = VO.NewVoiceOnce("ElevenLabs on fal: fal submit 503: service unavailable")
    for k in range(1, 5):
        rec["voice_tries"] = k
        SH._voice_wait(dict(rec), {"beats": []}, {"premise": "t"}, {"level": "story"}, False, err, NOW)
    rows = [x for x in _owners() if x.get("dedupe_key") == "special|lost|voice"]
    assert len(rows) == 1 and "voice" in rows[0]["text"].lower(), _owners()


def test_6_youtube_upload_limit_exceeded_marks_quota_and_tells_owner_once(setting, monkeypatch, tmp_path):
    setting("YT_QUOTA_ON", "TRUE"); setting("DRIFT_ON", "TRUE")
    class _Ans:
        def __init__(self, code, text): self.status_code, self.text, self.headers = code, text, {}
    v = tmp_path / "v.mp4"; v.write_bytes(b"x")
    monkeypatch.setattr(PUB, "FAKE", False)
    monkeypatch.setattr(PUB, "gheaders", lambda: {})
    monkeypatch.setattr(core.time, "sleep", lambda s: None)
    monkeypatch.setattr(PUB.requests, "post", lambda *a, **k: _Ans(400, '{"error":{"errors":[{"reason":"uploadLimitExceeded"}]}}'))
    with pytest.raises(DR.QuotaHeld):
        PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False, ledger=False, now=NOW)
    assert DR.yt_exceeded("upload", NOW), "uploadLimitExceeded did not mark YT_QUOTA_LEDGER"
    rows = [x for x in _owners() if str(x.get("dedupe_key") or "").startswith("drift|yt_quota")]
    assert len(rows) == 1, _owners()


def test_9_mail_gone_flush_still_delivers_all_queued_messages_via_whatsapp(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda *a, **k: False)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: False)
    pushed = []
    monkeypatch.setattr(WA, "send_action", lambda row: pushed.append(row["id"]) or True)
    ids = []
    for i in range(2):      # so many go in one day since the law of few messages (NOTIFY_NOW_MAX_PER_DAY ships 2, item 1882); a third waits for the next
        aid = NT._new_id()
        ids.append(aid)
        core.store().append("Owner_Actions", [{
            "id": aid, "created": core.iso(NOW), "tier": "now", "kind": "recharge", "episode_id": "",      # a kind that still goes to his phone: the older one stands on the dashboard alone since item 1882 (1 Jan 2027)
            "text": f"Queued {i}", "buttons": "[]", "default_action": "", "expires_at": "",
            "status": "QUEUED", "answered_at": "", "answer": "", "channel": "", "delivered_at": "",
            "dedupe_key": f"q|{i}", "urgent": "",
        }])
    assert NT.flush() == 2
    assert pushed == ids
    got = {r["id"]: r["status"] for r in _owners() if r["id"] in ids}
    assert all(s == "OPEN" for s in got.values()), got


def test_12a_disk_full_recognizes_ffmpeg_no_space_left():
    e1 = subprocess.CalledProcessError(1, ["ffmpeg"], stderr="av_interleaved_write_frame(): No space left on device")
    e2 = RuntimeError("ffmpeg failed: No space left on device")
    e3 = OSError(errno.ENOSPC, "No space left on device")
    assert core.disk_full(e3) is True
    assert core.disk_full(e1) is True
    assert core.disk_full(e2) is True


def test_12b_disk_full_crash_in_cli_tells_owner_once(monkeypatch):
    from whatifs import manage as MG
    monkeypatch.setattr(MG, "tick", lambda: (_ for _ in ()).throw(OSError(errno.ENOSPC, "No space left on device")))
    monkeypatch.setattr(sys, "argv", ["cli", "tick"])
    with pytest.raises(OSError):
        cli.main()
    rows = [x for x in _owners() if x.get("dedupe_key") == "special|lost|disk_full"]
    assert len(rows) == 1 and "disk" in rows[0]["text"].lower(), _owners()
