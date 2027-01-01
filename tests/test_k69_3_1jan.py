"""K69 3: release.scenes_again (a long film hardly shown: its scene Shorts get one more try on Instagram and Facebook) must send nothing of a long film the owner took down himself. Fake mode, no keys, no network."""
import datetime as dt
from whatifs import core

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)


def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def test_the_scenes_of_a_long_film_he_took_down_do_not_go_to_instagram_or_facebook(monkeypatch):
    from whatifs import release as REL
    from whatifs.org import risk as RISK
    monkeypatch.setattr(REL, "connected", lambda p: "")      # Meta is connected
    made = NOW - dt.timedelta(days=1)
    core.store().append("Specials", [{"id": "L1", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yt_L1", "ts": _iso(NOW - dt.timedelta(days=3))},
                                     {"id": "S1", "kind": "short", "status": "POSTED", "yt_id": "yt_S1", "made": _iso(made), "ts": _iso(made), "turns": "story_scene_of=L1;story_scene=2"}])
    REL._save("S1", "youtube", made, native_id="yt_S1", state=REL.KEPT, checked=_iso(made))
    REL._save("S1", "instagram", made, state=REL.FAILED, tries=3, note="try 3: Instagram did not answer", checked=_iso(made))
    REL._save("S1", "facebook", made, state=REL.FAILED, tries=3, note="try 3: Facebook did not answer", checked=_iso(made))
    RISK.his_own("yt_L1", now=NOW - dt.timedelta(hours=30))      # his "Take it down": the long film is private on YouTube, its row still says POSTED
    got = REL.scenes_again("L1", NOW)
    assert got == [], f"scenes of a film he took down are sent again: {got}"
    assert {r["platform"]: r["state"] for r in REL.records("S1")}["instagram"] == REL.FAILED
