"""C7 PR B: a WHOLE offline production of a long video in the flat 2D look, from the slot to its final gate. No key, no network, no rupee."""
import json, os
import pytest
from whatifs import core, ladder as LAD, episode as EP, render as RN, contract as CON, costguard as CG, flat2d as FL, media as MD, publicdoor as DOOR
from tests.paid_calls import watch
from tests.test_v12_opening_e2e import _start, _seed_cards, _slot, _ledger, _plan

def test_a_whole_flat_film_is_made_offline_and_pays_only_its_own_lines(monkeypatch, setting):
    _start(monkeypatch, setting); _seed_cards(); ep = "EP209903010900"; setting("LONG_LOOK", "flat2d"); setting("FORMAT_FORCE", "F1"); setting("FPS", "24"); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    never = lambda what: (lambda *a, **k: pytest.fail(f"{what} in a flat film"))
    for name in ("clip_segment", "parallax_segment", "graphic_segment"): monkeypatch.setattr(RN, name, never(name))
    monkeypatch.setattr(MD, "animate", never("a bought clip")); asked = []; still = MD.still
    monkeypatch.setattr(MD, "still", lambda p, path, e, *a, **k: (asked.append((os.path.basename(path), k.get("look"), k.get("premium"))), still(p, path, e, *a, **k))[1])
    assert LAD.override("owner", "make it anyway")
    paid = watch(monkeypatch); r = EP.produce(_slot(10), episode_id=ep); led = _ledger(ep); bad = {k: v for k, v in led.items() if v[0] == "FAIL"}
    assert r.get("ok") and not bad, (r, bad)
    out, S_, units = _plan(ep); d = json.loads(next(x for x in core.store().rows("Episodes") if x["episode_id"] == ep)["draw_json"]); rec = json.load(open(os.path.join(out, "assets.json")))["flat"]
    assert FL.is_flat(d) and d["kling"] == 0 and {s["type"] for s in S_["shots"]} <= {"flat", "still"} and all(s.get("maker") for s in S_["shots"] if s["type"] == "still") and S_["opening"]["none"] == "flat"
    assert led["flat_film"][0] == "PASS" and "drawn pictures" in led["flat_film"][1] and {led[k][0] for k in ("animation", "real_motion", "moving_share", "opening_footage", "opening_shown", "camera_path", "camera_shown") if k in led} == {CON.NA}, led
    L = {l["key"]: l for l in CG.lines("long", flat=True)}; backs = [a for a in asked if a[1] is not None]
    assert not paid.get("clip") and not paid.get("clip_kling") and paid.get("image", 0) == len(backs) == rec["bought"] <= L["stills"]["n"] and all(a[1] == FL.LOOK_WORDS for a in backs) and rec["unseen"] == 0 and rec["looks"] == -(-rec["seen"] // 12)
    print("A FLAT FILM OFFLINE", dict(paid), led["flat_film"][1])
