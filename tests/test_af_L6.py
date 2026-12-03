"""AF-L6 (N/AUDIT_3DEC/RULING_AUDIT.md part 3, FIX BEFORE LAUNCH): three small fixes, one behaviour test each.
(1) publish M8: an AI label the insert refused is set right after and believed only on its read-back; when it did not hold, ONE card.
(2) room MED 2: a policy score the critic left out counts as 0 (fail closed), never as 10 - the video is not passed.
(3) firstrun B8: a Sheet tab whose row 1 holds every column but in another order than core.TABS is refused, naming the tab."""
import json
import pytest
from whatifs import core, room as ROOM, firstrun as FR
from whatifs.sampler import draw as DRAW


def _cards(kind): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == kind]


def test_an_ai_label_the_insert_refused_is_set_after_and_a_label_that_did_not_hold_is_told(monkeypatch, tmp_path):
    """The REAL path on stand-in requests (as tests/test_v12_drift.py's paid-placement test): the insert answers 400 containsSyntheticMedia, the retry
    starts without the label, the chunk lands. A set that reads back an explicit False, or a set that is refused, sends ONE api_drift card for the id;
    a set that reads back True, or a read-back that leaves the field out (videos.list often does), sends none. A normal upload sets nothing."""
    from whatifs import publish as PUB
    class R:
        def __init__(s, code, body, headers=None): s.status_code, s._b, s.text, s.headers = code, body, json.dumps(body), headers or {}
        def json(s): return s._b
    shown, upd, refuse, starts, sets = {"ai": False}, {"r": R(200, {"id": "x"})}, {"on": True}, [], []
    ids = iter(["VL1", "VL2", "VL3", "VL4", "VL5"])
    def post(url, **k):
        b = k.get("json") or {}; starts.append("containsSyntheticMedia" in (b.get("status") or {}))
        if refuse["on"] and "containsSyntheticMedia" in (b.get("status") or {}):
            return R(400, {"error": {"code": 400, "message": "status.containsSyntheticMedia is not allowed"}})
        return R(200, {}, {"Location": "https://up.example/s"})
    def put(url, **k):
        if "part=status" in url: sets.append(k.get("json")); return upd["r"]
        return R(200, {"id": next(ids)})
    def get(url, **k):
        st = {"privacyStatus": "public"}
        if shown["ai"] is not None: st["containsSyntheticMedia"] = shown["ai"]
        return R(200, {"items": [{"status": st}]})
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"}); monkeypatch.setattr(PUB, "retry", lambda fn, **k: fn())
    monkeypatch.setattr(PUB, "requests", type("Rq", (), {"post": staticmethod(post), "put": staticmethod(put), "get": staticmethod(get), "RequestException": Exception}))
    def up(name):
        v = tmp_path / name; v.write_bytes(name.encode()); return PUB.yt_upload(str(v), "t", "d", [], verify=False, hd_gate=False)
    def told(vid): return [c for c in _cards("api_drift") if c["dedupe_key"] == f"label|{vid}"]
    core.take_degraded()
    assert up("afl6_1.mp4") == "VL1" and starts == [True, False] and len(sets) == 1 and sets[0]["status"]["containsSyntheticMedia"] is True      # refused, uploaded, set right after
    cards = told("VL1")
    assert len(cards) == 1 and "VL1" in cards[0]["text"] and cards[0]["tier"] == "now" and "Studio" in cards[0]["text"], _cards("api_drift")      # read back False: told once
    assert any("VL1" in x for x in core.take_degraded())
    upd["r"] = R(403, {"error": {"code": 403, "message": "forbidden"}}); assert up("afl6_2.mp4") == "VL2" and len(told("VL2")) == 1      # the set refused: told
    upd["r"] = R(200, {"id": "x"}); shown["ai"] = True; assert up("afl6_3.mp4") == "VL3" and told("VL3") == []                      # set and shown: nothing to tell
    assert not any("not confirmed" in x for x in core.take_degraded())                                                             # VL2 noted as NOT set, VL3 shown: nothing unconfirmed
    shown["ai"] = None; assert up("afl6_4.mp4") == "VL4" and told("VL4") == []                                                        # the field left out of the read: not a failure
    assert any("VL4" in x and "not confirmed" in x for x in core.take_degraded())                                                    # AF-L6r (review R1): but unconfirmed - noted, no card
    refuse["on"] = False; starts.clear(); sets.clear()
    assert up("afl6_5.mp4") == "VL5" and starts == [True] and sets == [] and told("VL5") == []                                       # a normal upload: no set, no card


def test_a_policy_score_the_critic_left_out_counts_as_zero_and_the_video_is_not_passed(monkeypatch):
    """After the one rewrite the critic still says REVISE and its scores carry NO policy_safe: the premise is skipped (policy risk), never passed as a 10.
    The same verdict WITH policy_safe 9 goes on (fail-forward), so the bar 7 is unchanged."""
    monkeypatch.setattr(ROOM, "critic", lambda spine, script, ctx, ep: {"verdict": "REVISE", "fixes": {"writer": "sharper"}, "scores": {"hook_strength": 9}, "mean": 9.0})
    d = DRAW("EPAFL6A", "collective"); d["budget"] = {"tier": "full"}
    with pytest.raises(RuntimeError, match="policy risk after rewrite"): ROOM.run_room(d, "EPAFL6A")
    monkeypatch.setattr(ROOM, "critic", lambda spine, script, ctx, ep: {"verdict": "REVISE", "fixes": {"writer": "sharper"}, "scores": {"policy_safe": 9}, "mean": 6.0})
    d = DRAW("EPAFL6B", "collective"); d["budget"] = {"tier": "full"}
    ROOM.run_room(d, "EPAFL6B")                                                                                                  # a present score at or above 7: no policy hold


def test_firstrun_refuses_a_tab_whose_header_holds_every_column_in_another_order(monkeypatch):
    """Row 1 of tab Floor_Log holds every column of core.TABS but two swapped: append/replace would write under the wrong columns - firstrun's
    group 3 is red and names the tab; the code's own order stays green; a missing column still reads as before."""
    real = core.LocalStore.header
    cols = list(core.TABS["Floor_Log"]); swapped = [cols[1], cols[0]] + cols[2:]
    def rows_of(hdr_fn):
        monkeypatch.setattr(core.LocalStore, "header", hdr_fn); out = []; FR._g3(core.store(), out)
        return [r for r in out if r["what"].startswith("the tab ")]
    rows = rows_of(lambda self, tab: list(swapped) if tab == "Floor_Log" else real(self, tab))
    red = [r for r in rows if not r["ok"]]
    assert len(red) == 1 and red[0]["tab"] == "Floor_Log" and "tab Floor_Log" in red[0]["line"] and "order" in red[0]["line"], [r["line"] for r in rows]
    assert cols[0] in red[0]["line"] and cols[1] in red[0]["line"], red[0]["line"]
    rows = rows_of(real); assert all(r["ok"] for r in rows), [r["line"] for r in rows if not r["ok"]]                         # the code's order: green
    rows = rows_of(lambda self, tab: cols[:-1] if tab == "Floor_Log" else real(self, tab))
    red = [r for r in rows if not r["ok"]]; assert len(red) == 1 and f"the column {cols[-1]} is missing" in red[0]["line"], [r["line"] for r in rows]
