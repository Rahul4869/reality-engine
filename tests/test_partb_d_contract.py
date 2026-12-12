"""TOOLS JOIN PART B, LIST D (D5, agreed with the desk before building): two rows of the gate that said more than they knew.
F3 (job 8): a Short whose pictures were mostly near-copies of an earlier Short's (over LOOK_SIMILAR_MAX, LOOK_HOLD_ON FALSE as shipped) read PASS
"MEASURED, NOT HELD" - counted as a passed check. Now it is measured and said, NOT HELD and NOT PASSED: a Short's row is written not part of this run
(part=False), a long video's N/A; under the limit PASS as before; LOOK_HOLD_ON TRUE holds as before. Nothing that passes today is kept.
F5 (job 8): a check in CONTRACT_OFF left no row, while the cell promises "shown in the ledger as not checked". Now its row is written N/A, not part of
this run ("switched off (CONTRACT_OFF): not checked"): it holds nothing, and a gate whose every row is switched off still did not run.
No keys, no network."""
from whatifs import core, contract as CON, motion as MOT, release as REL, shorts2 as SH


def test_d5_f3_a_near_copy_short_is_measured_not_held_and_never_counted_as_passed(monkeypatch, tmp_path):
    from tests.test_v12_v5_m275 import _sig, _real
    from tests.test_v12_owner import _gates8
    core.set_setting("LOOK_GUARD_ON", "TRUE"); assert not core.S("LOOK_HOLD_ON", bool) and core.S("LOOK_SIMILAR_MAX", float) == 0.6      # the shipped cells
    film = _sig(range(0, 40))
    _real(monkeypatch, {"s1.mp4": film, "s2.mp4": film, "s3.mp4": _sig(range(500, 540)), "l1.mp4": film, "l2.mp4": film})
    monkeypatch.setattr(MOT, "on", lambda: True)
    def short(ep, name):
        (tmp_path / name).write_bytes(b"x"); return CON.p_short_variety({"ep": ep, "short_file": {"path": str(tmp_path / name)}})
    assert short("SH209912120501", "s1.mp4")[0] == CON.PASS
    r = short("SH209912120502", "s2.mp4")
    assert r[0] == CON.NA and getattr(r, "part", True) is False, r                                                   # FAILED before: PASS "MEASURED, NOT HELD"
    assert r[1] == "measured, not held: 100% of its pictures are near-copies of SH209912120501's (limit 60%; it holds once LOOK_HOLD_ON is TRUE)", r[1]
    assert SH._not_checked(_gates8(short_variety=(r[0], r[1], False))) == ""                                         # still a checked Short: nothing kept
    assert short("SH209912120503", "s3.mp4")[0] == CON.PASS                                                          # under the limit: PASS, as before
    CON.p_look_variety({"ep": "EP209912120501", "master": "l1.mp4"}); lg = CON.p_look_variety({"ep": "EP209912120502", "master": "l2.mp4"})
    assert lg[0] == CON.NA and getattr(lg, "part", True) is not False and lg[1].startswith("measured, not held: 100%"), lg      # a long video: N/A, holds nothing
    assert not CON.failed([{"feature": "look_variety", "status": lg[0], "evidence": lg[1]}])
    core.set_setting("LOOK_HOLD_ON", "TRUE")                                                                         # the switch of the hold, as before
    assert short("SH209912120504", "s2.mp4")[0] == CON.FAIL and CON.p_look_variety({"ep": "EP209912120503", "master": "l2.mp4"})[0] == CON.FAIL

def test_d5_f5_a_switched_off_check_is_in_the_ledger_as_not_checked_and_keeps_nothing(setting):
    from tests.test_v12_owner import _gates8
    ep = "SH209912120511"
    setting("CONTRACT_OFF", "short_plain")
    g = CON.run("short", {"ep": ep, "short": {}}, ep)
    row = next((x for x in core.store().rows("Feature_Ledger") if x.get("episode_id") == ep and x.get("feature") == "short_plain"), None)
    assert row and row["status"] == CON.NA and row["evidence"] == "switched off (CONTRACT_OFF): not checked", row     # FAILED before: no row at all
    mine = next(x for x in g["rows"] if x["feature"] == "short_plain")
    assert mine.get("part") is False and "short_plain" not in [f for f, _ in g["failed"]], mine                       # not part of this run: holds nothing
    short, filed = _gates8()
    short["rows"] = [x for x in short["rows"] if x["feature"] != "short_plain"] + [mine]
    assert SH._not_checked((short, filed)) == ""                                                                    # the Short is checked, as when the row was absent
    off = [f for f, stg, _, _ in CON.FEATURES if stg == "short_file"]
    setting("CONTRACT_OFF", ",".join(off)); gf = CON.run("short_file", {"ep": ep}, ep)
    assert gf["rows"] and SH._not_checked((short, gf)) == "", gf["rows"][:2]          # every row off: JOINB J1 (the desk's ruling on D-a) - the gate ran with his own switches; it holds nothing (pin moved BY DESIGN)
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": ep, "stage": "short_file", "feature": "short_look", "status": "N/A",
                                            "evidence": "switched off (CONTRACT_OFF): not checked"}])
    assert REL.looked_not(ep) == []                                                                                 # a look he switched off is none of a Short's looks
