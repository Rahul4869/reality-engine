"""Tests for the six patched findings of first_year.md (desk/onejoin34-27dec)."""
from __future__ import annotations
import datetime as dt
import json
import os
import zipfile

from whatifs import core


def _fresh_store(monkeypatch, tmp_path):
    st = core.LocalStore(str(tmp_path / "sheet.json"))
    st.ensure_tabs()
    monkeypatch.setattr(core, "_store", st)
    monkeypatch.setattr(core, "FAKE", True)
    monkeypatch.setenv("WI_WORK", str(tmp_path / "work"))
    return st


def test_1_setfilm_compresses_and_cleans_intermediates(monkeypatch, tmp_path):
    from whatifs import publish as PUB, scenecut as SC, setfilm as SF
    _fresh_store(monkeypatch, tmp_path)
    wd = str(tmp_path / "wd")
    os.makedirs(wd, exist_ok=True)
    for name in ("v0.wav", "script.json", "silent.mp4"):
        with open(os.path.join(wd, name), "wb") as f:
            f.write(b"A" * 4096)

    zips = {}
    deleted = []
    def fake_upload(path, name, public=False, parent=None):
        with zipfile.ZipFile(path, "r") as zf:
            zips[name] = [i.compress_type for i in zf.infolist()]
        return ("fid_" + name, "https://drive.example/" + name)
    monkeypatch.setattr(PUB, "drive_upload", fake_upload)
    monkeypatch.setattr(PUB, "drive_delete", lambda fid: deleted.append(fid) or True)

    p = {"id": "CF20270101000001"}
    SF._store(p, "voice0", wd, ["v0.wav"])
    SF._store(p, "script", wd, ["script.json"])
    SF._store(p, "covers", wd, ["script.json"])      # the second cover: clickrules takes it out of there days after the film is public
    assert zips["CF20270101000001_voice0.zip"] == [zipfile.ZIP_DEFLATED]
    assert hasattr(SF, "clean")
    SF.clean(p["id"])
    assert "fid_CF20270101000001_voice0.zip" in deleted
    assert not {"fid_CF20270101000001_script.zip", "fid_CF20270101000001_covers.zip"} & set(deleted)

    ep = "SC20270101000001"
    SF._store({"id": ep}, "silent", wd, ["silent.mp4"])
    SC._closed(p["id"], {"made": [], "now": {"ep": ep, "scene": 0}, "no": ""}, {"ep": ep, "scene": 0}, dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc), {"ok": True})
    assert f"fid_{ep}_silent.zip" not in deleted      # 1 Jan 2027: kept for the film judge's one mend (scenemend), until he has spoken, KEPT_D days at most
    from whatifs import scenemend as MEND
    assert MEND.tidy(dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=MEND.KEPT_D)) == 1 and f"fid_{ep}_silent.zip" in deleted


def test_2_steward_and_owner_brief_save_keep_valid_json(monkeypatch, tmp_path):
    from whatifs import owner_brief as OB, steward as SW
    _fresh_store(monkeypatch, tmp_path)

    big_health = {f"vendor/model-{i:03d}": {"status": "ok" if i < 200 else "dead", "at": f"2027-01-{(i % 28) + 1:02d}", "note": "x" * 200} for i in range(250)}
    assert len(json.dumps(big_health)) > 45000
    SW._save(big_health)
    raw_h = core.S("MODEL_HEALTH")
    assert len(raw_h) <= 45000
    got_h = SW.health()
    assert isinstance(got_h, dict) and len(got_h) > 0
    assert "vendor/model-249" in got_h

    big_brief = {"idea": "what if gravity reversed", "turns": [{"who": "owner", "text": "t" * 500} for _ in range(60)]}
    assert len(json.dumps(big_brief)) > 20000
    OB._save(big_brief)
    raw_b = core.S("WA_BRIEF")
    assert len(raw_b) <= 20000
    got_b = OB.state()
    assert isinstance(got_b, dict) and got_b.get("idea") == "what if gravity reversed"


def test_3_turns_kind_clears_long_line_after_recovery(monkeypatch, tmp_path):
    from whatifs import lifetime as LIFE, longlearn as LL, turns as TN
    st = _fresh_store(monkeypatch, tmp_path)
    now = dt.datetime(2027, 4, 15, 10, 0, tzinfo=dt.timezone.utc)
    TN._keep("long_line", "THE TURN: our last 5 long films stayed small. Open this one another way.")
    assert LL._turn(now)

    for i in range(TN.KIND_N):
        fid = f"CF2027030{i}"
        pub = (now - dt.timedelta(days=20 - i)).strftime("%Y-%m-%dT00:00:00Z")
        st.append("Specials", [{"ts": pub, "id": fid, "kind": "setfilm", "format": "comic", "title": f"Film {i}", "status": "POSTED"}])
        st.append(LIFE.TAB, [{"video_key": fid, "yt_id": f"yt{i:09d}", "kind": "long", "published": pub, "marks": json.dumps({"14d": [pub, 5000 if i == TN.KIND_N - 1 else 400]})}])

    TN._kind(now)
    assert TN._said().get("long_line") == ""
    assert LL._turn(now) == []


def test_6_expiry_check_alerts_past_due_expired_token(monkeypatch, tmp_path):
    from whatifs import caretaker as CT
    st = _fresh_store(monkeypatch, tmp_path)
    now = dt.datetime(2027, 12, 20, 9, 0, tzinfo=dt.timezone.utc)
    st.append("Expiry_Calendar", [{"item": "GitHub merge key (GH_MERGE_TOKEN)", "expires": "2027-12-18", "renew": "Regenerate PAT", "reminded": ""}])

    sent = CT.expiry_check(now)
    assert any("GH_MERGE_TOKEN" in s and "expired" in s for s in sent)
    actions = st.rows("Owner_Actions")
    assert any(r.get("kind") == "expiry" and "expired" in str(r.get("dedupe_key") or "") for r in actions)
