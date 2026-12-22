"""STAGE 1 D2 - THE MONEY PLAN PRICES A FORM-D SHORT AS IT IS MADE (costguard.lines, governor.short_inr, shorts2.est_inr): its clips in the kind
the cell SHORT_CLIP_KIND names, each at the kind's bound and counted by the kind's own seconds (what sellers.buy books), its pictures at their
makers' bounds; once the one-time job has set form D to 100 the month's plan counts every Short so; what a made Short booked agrees with its
lines; a mistyped cell never breaks an estimate (it is counted at the dearest kind). Fake mode, no keys, no network."""
import pytest
from tests.test_format_c import tl_of
from tests.test_s1d_look import SC, _make
from whatifs import clipeye as CE, core, costguard as CG, formats as FMT, governor as G, looks as LK, manage as MG, samplekinds as SK, sellers as SL, shorts2 as SH


def _plan():
    with FMT.short_using("D"): return SH.plan(SC, tl_of(SC), "D")

def _lines(pl=None): return {l["key"]: l for l in CG.lines("short", fmt="D", shots=(pl or {}).get("shots"), seconds=(pl or {}).get("seconds"))}

def _clips(pl): return [s for s in pl["shots"] if s.get("type") == "kling" and s.get("src") == "picture"]


def test_the_month_plan_prices_a_d_short_as_made(monkeypatch, tmp_path, setting):
    st = core.store(); u = core.S("USD_INR", float)
    for k, v in (("SHORT_SHARE_A", "42"), ("SHORT_SHARE_B", "25"), ("SHORT_SHARE_C", "0")): setting(k, v)
    d = CG.total(CG.lines("short", fmt="D")); assert G.short_inr() != pytest.approx(d, abs=1.0)          # the old mix prices no form-D Short
    setting("STAGE1_FORM_D_ON", "TRUE"); setting("SHORT_SHEET_FILE", "sheet.png"); MG.stage1_form_d(st)      # the move waits until form D can be made (its sheet filed)
    assert FMT.plan_shares() == {"D": 100} and G.short_inr() == pytest.approx(CG.total(CG.lines("short", fmt="D")))      # the month's plan: every Short a form-D Short
    kind = LK.clip_kind(); k = SK.KINDS[kind]; n0 = LK.clip_count(); h0 = _lines()["hero_clips"]
    assert kind == "clip_heygen_768_5s" and n0 == max(1, int(G.d_clip_s() // SL.SECONDS[kind])) == G.motion_clips() and 3 <= n0 <= 12      # MOVED BY P1 (22 Dec): the Short's share of the month (governor.motion_share), 3 to 12 clips of 5 s - was the cell's 25 s at most
    assert h0["n"] == n0 * SL.SECONDS[kind] and h0["inr"] == pytest.approx(n0 * k["bound"] * u, abs=0.01) and h0["calls"] == {"sell:" + kind: n0}      # each at USD 0.175
    # as made: the Short is made offline through the sellers' door, and what it booked agrees with the lines of its own plan
    setting("SHORT_PICTURE_MEND_ON", "FALSE")
    _bought, shots, _sheet, err = _make(tmp_path, monkeypatch, setting, "SHD2M"); assert err is None, err
    pl = {"shots": shots, "seconds": shots[-1]["end"]}; L = CG.lines("short", fmt="D", shots=shots, seconds=pl["seconds"])
    r = CG.reconcile("SHD2M", L, "short D"); n = len(_clips(pl))
    assert r["unlisted"] == [] and r["over"] == [], r
    # MOVED BY MENDS 22 Dec 9: the estimate also holds the second takes a Short may buy (clipeye.again_most); this one needed none
    assert r["paid"]["hero_clip"] == n * SL.SECONDS[kind] and r["lines"]["hero_clip"] == (n + CE.again_most(n)) * SL.SECONDS[kind] and r["paid"]["image"] <= r["lines"]["image"], r      # the clips to the second; the pictures inside their count
    assert SH.est_inr("D") >= SH.est_inr("D", pl)                                                   # the estimate before the plan only errs upward


def test_est_inr_of_d_counts_the_picked_kinds(setting):
    u = core.S("USD_INR", float); pl = _plan(); n = len(_clips(pl)); assert n >= 2
    est = {}
    for kind in LK.CLIP_KINDS:
        setting("SHORT_CLIP_KIND", kind); k = SK.KINDS[kind]; h = _lines(pl)["hero_clips"]
        assert h["item"] == "hero_clip" and h["unit"] == "s" and h["n"] == n * SL.SECONDS[kind] and h["calls"] == {"sell:" + kind: n}, (kind, h)
        assert h["inr"] == pytest.approx(n * k["bound"] * u, abs=0.01), (kind, h)                    # each clip at its kind's bound
        h0 = _lines()["hero_clips"]; n0 = LK.clip_count()
        assert n0 == max(1, int(G.short_clip_s_max() // SL.SECONDS[kind])) and h0["inr"] == pytest.approx(n0 * k["bound"] * u, abs=0.01), (kind, h0)
        est[kind] = SH.est_inr("D", pl)
    a, b = "clip_h3max_768_3s", "clip_heygen_768_5s"
    assert est[a] - est[b] == pytest.approx((n + CE.again_most(n)) * (SK.KINDS[a]["bound"] - SK.KINDS[b]["bound"]) * u, abs=0.11), est      # the cell is in the estimate, rupee for rupee (MOVED BY MENDS 22 Dec 9: its second takes too)
    # a mistyped cell never breaks an estimate: it is counted at the dearest kind (the Short itself is not started: looks.ready)
    dear = max(SK.KINDS[x]["bound"] for x in LK.CLIP_KINDS); setting("SHORT_CLIP_KIND", "clip_typo")
    h = _lines(pl)["hero_clips"]; assert h["inr"] == pytest.approx(n * dear * u, abs=0.01) and "SHORT_CLIP_KIND" in LK.ready()
    setting("SHORT_CLIP_KIND", "clip_heygen_768_5s"); setting("SHORT_PLAIN_KIND", "pic_typo")
    assert _lines(pl)["pictures_plain"]["unit_inr"] == pytest.approx(max(SK.KINDS[x]["bound"] for x in LK.PLAIN_KINDS) * u) and "SHORT_PLAIN_KIND" in LK.ready()
    setting("SHORT_PLAIN_KIND", "pic_google")
    # no other form's lines change
    for f in ("S1", "A", "B", "C"):
        h = {l["key"]: l for l in CG.lines("short", fmt=f)}["hero_clips"]; assert set(h["calls"]) == {"clip_kling"}, (f, h)
