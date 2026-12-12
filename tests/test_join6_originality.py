"""JOIN6 (the desk's ruling, 12 Dec 2026): the originality guard (similarity.check, contract check `originality`) compares a new script with the last
10 scripts of OUR videos. A script dropped for a rewrite before anything was published (contract._drop_for_rewrite: the script gate's one rewrite,
his [Rewrite] tap, the salvo's clock) never became a video of ours: the slot's fresh script on the same topic is not compared with it. Red on
9cd3bb2: the dropped script's fingerprint stood among the 10, and the fresh script of the same promoted Short was held as a near-copy of a script
nobody ever saw. Everything else still counts: a published, scheduled or held film, and a finished film dropped on his silence."""
from whatifs import core, contract as CON, similarity as SIM

SLOT = "2099-12-01T15:00:00Z"
RAIN = "You set your cup on the table and a tiny rain begins to fall from nowhere onto the wood. " * 12
OTHER = "The stairs in your building grow one step longer every single time somebody climbs them at night. " * 12

def _ep(ep, status, **k):
    core.store().append("Episodes", [dict({"episode_id": ep, "slot_et": SLOT, "status": status, "notes": "attempts=1"}, **k)])

def test_join6_a_script_dropped_for_a_rewrite_is_not_one_of_our_videos(setting):
    setting("SIMILARITY_STRICT_ON", "TRUE")
    _ep("EPJ6O1", "PLANNING"); assert SIM.check(RAIN, "EPJ6O1")[0] == 0.0
    CON._drop_for_rewrite("EPJ6O1", "repair loop: viewer_probe")
    _ep("EPJ6O2", "PLANNING"); assert SIM.check(RAIN, "EPJ6O2") == (0.0, "")                                 # the slot's fresh script, same topic
    _ep("EPJ6O3", "PLANNING"); assert SIM.check(RAIN, "EPJ6O3") == (1.0, "EPJ6O2")                           # ... which IS ours now: a copy of it is held
    assert [r["episode_id"] for r in core.store().rows("Script_Fingerprints")] == ["EPJ6O1", "EPJ6O2", "EPJ6O3"]     # every fingerprint is kept

def test_join6_published_held_and_silence_dropped_films_are_still_compared(setting):
    setting("SIMILARITY_STRICT_ON", "TRUE")
    for ep, st, k in (("EPJ6P1", "PUBLISHED", {"yt_id": "yt-p1"}), ("EPJ6P2", "SCHEDULED", {"yt_id": "yt-p2"}), ("EPJ6P3", "HOLD_QC", {}),
                      ("EPJ6P4", "DROPPED", {"notes": "dropped on his silence: the stranger's eye did not pass it; not posted, the film is kept private"}),
                      ("EPJ6P5", "DROPPED", {"yt_id": "yt-p5", "notes": "dropped for a rewrite (contract)"})):
        core.store().replace("Script_Fingerprints", []); _ep(ep, st, **k)
        core.store().append("Script_Fingerprints", [{"ts": "t", "episode_id": ep, "sig": ",".join(map(str, SIM.signature(RAIN)))}])
        assert SIM.check(RAIN, "EPJ6NEW") == (1.0, ep), ep                                                     # two videos of ours too close: still held
    assert SIM.check(OTHER, "EPJ6NEW2")[0] < 0.2
