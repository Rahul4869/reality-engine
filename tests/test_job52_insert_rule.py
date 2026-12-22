"""JOB 52 (his ruling, 21 Dec): stills proof run 50899700572 (HIGH detail, Rs 35.28) did not flag the redrawn face of yFdXrZv39fs on either pass - the look named its
shots inserts, and THE RULE let "a stand-in" pass as one. THE RULE now says a picture that shows the main figure is never an insert (the live gate and the proof ask
it alike); our plants' frames are looked at by Flash alone (a failed look is void, never the Pro fallback), so the set's worst case is Rs 50.67 and the bound Rs 51,
moved once on his live Sheet. Positives, negatives and the pass rule are unchanged. Offline."""
import datetime as dt, json
from PIL import Image
from whatifs import core, models as M, filmjudge as FJ, shorts2 as SH, stillsproof as SPF, manage as MG, governor as G
from tests.test_job45_stills_gate import _offline_run

DEC21 = dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)
JOB45_RULE = ("THE RULE: the SAME figure is drawn the same in every picture where it appears - the same face, hair, build, clothes and colours. DELIBERATE INSERTS are allowed: "
              "a diagram, a thermal or camera view, a graphic, a stand-in. Name every such picture under \"inserts\" and never answer no because of one.")
MAIN = "A picture that shows the main figure is never an insert: its face and style must match the others."


def test_the_rule_says_a_picture_of_the_main_figure_is_never_an_insert_in_the_live_look_and_in_the_proof():
    assert SH.STILLS_RULE == JOB45_RULE + " " + MAIN                                           # tightened only: every word of JOB 45's rule is kept
    for q in (SH.stills_prompt(6), SPF.question(6), SPF.address_question(), dict(SH.STILLS_OWN)["figure"]):
        assert MAIN in q and JOB45_RULE in q, q[:200]


def test_the_old_rule_is_an_unproven_look(monkeypatch):
    v = SPF.version(); monkeypatch.setattr(SH, "STILLS_RULE", JOB45_RULE); assert SPF.version() != v


def _pics(tmp_path, n=2):
    out = []
    for i in range(n):
        p = tmp_path / f"f{i}.png"; Image.new("RGB", (64, 96), (40 * i, 80, 120)).save(p); out.append(str(p))
    return out


def _gemini_fails(monkeypatch):
    asked = []
    def gem(role, *a, **k): asked.append(role); raise RuntimeError("503 from the model")
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_gemini", gem); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    return asked


def test_the_proofs_plant_look_asks_flash_alone_and_a_failed_look_is_void_while_the_live_gate_keeps_its_fallback(monkeypatch, tmp_path):
    asked = _gemini_fails(monkeypatch); pics = _pics(tmp_path)
    r = SPF.look_of(pics, SPF.EP)
    assert r is None and asked == ["gem_flash"] and SPF.PLANT_ROLES == ("gem_flash",), asked          # never Pro: the look is void
    assert SPF.flagged(r, len(pics)) is None and SPF.proof_verdict({"plant 0": [None, True]}, {k: [False, False] for k in SPF.NEGATIVES})[0] is False      # a void look counts against
    asked.clear(); assert SH._stills_eye(pics, "EPJ52") is None and asked == list(M.VISION_ROLES) == ["gem_flash", "gem_pro", "gem_flash"]      # the live gate: Flash, Pro, Flash as before


def test_the_set_is_priced_at_flash_and_fits_55_and_the_pro_fallback_would_not(monkeypatch):
    monkeypatch.setattr(core, "now_utc", lambda: DEC21)
    counted = {**{v: v for v in SPF.POSITIVES + SPF.NEGATIVES}, **{f"plant {i}": ["x"] * 6 for i in range(3)}, **{f: p for f, (_r, p) in SPF.own_sets().items()}}          # JOB 55: our own three sets in, the bound 51 -> 55
    assert round(SPF.worst_inr(["x"] * 6), 2) == 9.50 and round(SPF.worst_inr("yFdXrZv39fs"), 2) == 10.91
    plan = SPF.size(counted, 55.0); assert plan == {"looks": 18, "priced": 37.28, "spare": 10.91}, plan
    assert round(plan["priced"] + plan["spare"], 2) == 48.19 <= core.S("STILLS_PROOF_MOST_INR", float) == 100.0          # desk 22 Dec, the owner's yes: was 55
    monkeypatch.setattr(SPF, "PLANT_ROLES", ("gem_flash", "gem_pro"))                         # the Pro fallback back in: Rs 67.29, over the bound - the run would refuse at Rs 0
    assert round(SPF.worst_inr(["x"] * 6), 2) == 30.0 and SPF.size(counted, 55.0) is None


def _cell(key): return {r["key"]: str(r["value"]) for r in core.store().rows("Settings")}.get(key)


def test_his_live_bound_moves_once_from_70_to_51_and_a_typed_figure_is_left(monkeypatch):
    core.set_setting("STILLS_PROOF_MOST_INR", "70"); core.set_setting("STILLSCAP51_DONE", "")
    assert MG.stillscap51_upgrade(core.store()) == ["STILLS_PROOF_MOST_INR"] and _cell("STILLS_PROOF_MOST_INR") == "51" and _cell("STILLSCAP51_DONE").strip()
    core.set_setting("STILLS_PROOF_MOST_INR", "70"); assert MG.stillscap51_upgrade(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "70"      # stamped: never twice
    core.set_setting("STILLSCAP51_DONE", ""); core.set_setting("STILLS_PROOF_MOST_INR", "45"); said = []
    monkeypatch.setattr(MG, "log", lambda m, level="INFO", **k: said.append((level, m)))
    assert MG.stillscap51_upgrade(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "45" and any(lv == "WARN" and "'45'" in m for lv, m in said)
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("try: stillscap51_upgrade(st)") == src.count("try: stillscap_upgrade(st)") == 2      # at both call sites


def test_the_run_moves_his_70_to_51_to_55_to_100_before_it_reads_it(monkeypatch, tmp_path):
    yes = {k: "yes" for k in SH.stills_asked()}
    core.set_setting("STILLSCAP_FLIPS_DONE", "stamped"); core.set_setting("STILLS_PROOF_MOST_INR", "70"); core.set_setting("STILLSCAP51_DONE", "")
    row, seen = _offline_run(monkeypatch, tmp_path, lambda f, role: {"answers": dict(yes, figure="no") if role == "pos" else yes, "remake": []}, room=107.0)
    assert core.S("STILLS_PROOF_MOST_INR", float) == 100.0 and row["status"] == "pass" and len(seen) == 18, (row, seen)          # JOB 55: 51 -> 55, our own three sets in; desk 22 Dec: 55 -> 100, and Rs 100 of room with it (was 57)
    monkeypatch.setattr(MG, "stillscap51_upgrade", lambda st: [])                            # the move left out: Rs 70 over a room of Rs 57 refuses at Rs 0
    core.set_setting("STILLS_PROOF_MOST_INR", "70")
    row, seen = _offline_run(monkeypatch, tmp_path, lambda f, role: {"answers": yes}, room=57.0)
    assert row["status"] == "fail" and "room is under" in json.loads(row["evidence"])["why"] and seen == []


def test_a_redrawn_main_figure_named_an_insert_is_still_flagged_when_the_look_says_no_and_the_pass_rule_is_unchanged():
    yes = {k: "yes" for k in SH.stills_asked()}
    assert SPF.flagged({"answers": dict(yes, figure="no"), "remake": [], "inserts": [23, 46, 47]}, 99) is True      # inserts never excuse a figure no in code
    assert SPF.POSITIVES == () and SPF.PLANTS_FLAGGED is True and SPF.NEGATIVES == ("9_WNQtFkz3U", "hzKoTQZznos", "F52q3YmVZMg")
    assert SPF.PASSES == 2 and SPF.MIN_NEGATIVES == 3 and SPF.ADDRESS_ROAD == "high" and SPF.SCORED_LOOKED is False
