"""JOB 51 (his ruling, 21 Dec): stills proof run 50812579335 read their films at LOW and did not flag the redrawn face (yFdXrZv39fs) on either pass. Their films are
now read at HIGH media resolution (Google's default for Gemini 3 video is the same 70 tokens a frame as LOW; HIGH is 280), the set is priced at that road, the 3
scored films are left out of this run, and the bound is the set's worst case (Rs 69.76 -> 70), moved once on his live Sheet. The pass rule is unchanged. Offline."""
import datetime as dt, json
import pytest
from whatifs import core, models as M, filmjudge as FJ, shorts2 as SH, stillsproof as SPF, manage as MG
from tests.test_job45_stills_gate import _offline_run

DEC21 = dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)


def _body(monkeypatch, road):
    sent = []
    class Sent(Exception): pass
    def post(url, headers=None, json=None, timeout=None): sent.append(json); raise Sent()
    monkeypatch.setattr(M.requests, "post", post)
    with pytest.raises(Sent): M._gemini("gem_flash", "s", "q", 100, 0.1, False, True, video=("https://www.youtube.com/watch?v=x", 75, road))
    return sent[0]["generationConfig"]


def test_a_video_call_asks_high_resolution_on_the_high_road_and_low_on_the_low_road(monkeypatch):
    assert _body(monkeypatch, "high")["mediaResolution"] == "MEDIA_RESOLUTION_HIGH"
    assert _body(monkeypatch, "low")["mediaResolution"] == "MEDIA_RESOLUTION_LOW"            # the Observatory's blind watch and filmjudge keep LOW
    assert "mediaResolution" not in _body(monkeypatch, "normal")                             # any other road: Google's default (for Gemini 3 video, the same as LOW)


def test_their_films_are_read_at_high_and_priced_at_high():
    assert SPF.ADDRESS_ROAD == "high" and SPF.ADDRESS_ROAD in M.MEDIA_ROADS
    assert SPF._tokens_in("9_WNQtFkz3U") == FJ.SECONDS * SPF.ADDRESS_TOK_S + SPF.PROMPT_TOK == 75 * 305 + 1500
    assert SPF._tokens_in(["x"] * 6) == 6 * SPF.IMG_TOK + SPF.PROMPT_TOK                     # our plants' frames: unchanged


def test_the_set_without_the_scored_films_fits_its_bound_and_with_them_it_would_not(monkeypatch):
    monkeypatch.setattr(core, "now_utc", lambda: DEC21)
    counted = {**{v: v for v in SPF.POSITIVES + SPF.NEGATIVES}, **{f"plant {i}": ["x"] * 6 for i in range(3)}, **{f: p for f, (_r, p) in SPF.own_sets().items()}}
    plan = SPF.size(counted, 55.0); assert plan == {"looks": 18, "priced": 37.28, "spare": 10.91}, plan          # JOB 52: our plants by Flash alone - the worst one more look is an address look; JOB 55: our own three sets in
    assert round(plan["priced"] + plan["spare"], 2) == 48.19 <= core.S("STILLS_PROOF_MOST_INR", float) == 100.0          # desk 22 Dec, the owner's yes: was 55
    assert SPF.size({**counted, **{v: v for v in SPF.SCORED}}, 55.0) is None                 # the scored films too: Rs 78.36, over the bound


def test_the_run_looks_at_no_scored_film_and_says_so(monkeypatch, tmp_path):
    yes = {k: "yes" for k in SH.stills_asked()}
    assert SPF.SCORED_LOOKED is False
    row, seen = _offline_run(monkeypatch, tmp_path, lambda f, role: {"answers": dict(yes, figure="no") if role == "pos" else yes, "remake": []})
    assert row["status"] == "pass" and not set(seen) & set(SPF.SCORED) and len(seen) == 2 * (len(SPF.POSITIVES) + len(FJ.DESIGN_PLANTS) + len(SPF.NEGATIVES) + len(SPF.OWN_SETS)), seen
    assert json.loads(row["evidence"])["marks"]["scored"] == "not looked at in this run (5 left out, never counted)"
    monkeypatch.setattr(SPF, "SCORED_LOOKED", True)                                          # switched back on, they are looked at again (and still never counted)
    row, seen = _offline_run(monkeypatch, tmp_path, lambda f, role: {"answers": yes, "remake": []}, room=600.0, most=90)          # all 14 films: Rs 78.36 (JOB 55)
    assert set(SPF.SCORED) <= set(seen)


def test_the_pass_rule_is_unchanged():
    T, F = True, False
    pos = {"p": [T, T]}; neg = {k: [F, F] for k in SPF.NEGATIVES}
    assert SPF.proof_verdict(pos, neg)[0] is True and SPF.proof_verdict({"p": [T, F]}, neg)[0] is False and SPF.proof_verdict(pos, dict(neg, x=[F, T]))[0] is False
    assert SPF.PASSES == 2 and SPF.MIN_NEGATIVES == 3 and SPF.POSITIVES == () and SPF.PLANTS_FLAGGED is True          # JOB 55: yFdXrZv39fs is scored; the rule over our own sets: test_job55_own_pair.py


def _cell(key): return {r["key"]: str(r["value"]) for r in core.store().rows("Settings")}.get(key)


def test_his_live_bound_moves_once_from_100_to_70_and_a_typed_figure_is_left(monkeypatch):
    core.set_setting("STILLS_PROOF_MOST_INR", "100")
    assert MG.stillscap_upgrade(core.store()) == ["STILLS_PROOF_MOST_INR"] and _cell("STILLS_PROOF_MOST_INR") == "70" and _cell("STILLSCAP_FLIPS_DONE").strip()
    core.set_setting("STILLS_PROOF_MOST_INR", "100"); assert MG.stillscap_upgrade(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "100"      # stamped: never twice
    core.set_setting("STILLSCAP_FLIPS_DONE", ""); core.set_setting("STILLS_PROOF_MOST_INR", "55"); said = []
    monkeypatch.setattr(MG, "log", lambda m, level="INFO", **k: said.append((level, m)))
    assert MG.stillscap_upgrade(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "55" and any(lv == "WARN" and "'55'" in m for lv, m in said)
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("try: stillscap_upgrade(st)") == src.count("try: usdinr_upgrade(st)") == 2      # at both call sites


def test_the_run_moves_his_bound_before_it_reads_it(monkeypatch, tmp_path):
    """A live cell still at 100, never moved: the run makes every one-time move before it reads its bound. (Desk 22 Dec: the last one ends at 100 again, so the run needs Rs 100 of room.)"""
    yes = {k: "yes" for k in SH.stills_asked()}
    core.set_setting("STILLS_PROOF_MOST_INR", "100"); core.set_setting("STILLSCAP_FLIPS_DONE", "")
    row, seen = _offline_run(monkeypatch, tmp_path, lambda f, role: {"answers": dict(yes, figure="no") if role == "pos" else yes, "remake": []}, room=107.0)
    assert core.S("STILLS_PROOF_MOST_INR", float) == 100.0 and all(core.S(k) for k in ("STILLSCAP_FLIPS_DONE", "STILLSCAP51_DONE", "STILLSCAP55_DONE", "STILLSCAP100_DONE")) and seen and "room is under" not in json.loads(row["evidence"]).get("why", ""), row          # JOB 52, JOB 55, desk 22 Dec: 100 -> 70 -> 51 -> 55 -> 100
    monkeypatch.setattr(MG, "stillscap_upgrade", lambda st: [])                              # a room under the bound refuses at Rs 0
    core.set_setting("STILLS_PROOF_MOST_INR", "100")
    row, seen = _offline_run(monkeypatch, tmp_path, lambda f, role: {"answers": yes}, room=88.0)
    assert row["status"] == "fail" and "room is under" in json.loads(row["evidence"])["why"] and seen == []
