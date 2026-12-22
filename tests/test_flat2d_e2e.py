"""C7 PR B and the long film's door: ONE film of the topic "the Sun at noon" from its slot to the owner's Approve, whole and offline: the real start question, the
real gates, his card, his tap. No key, no network, no rupee."""
import json, os
import pytest
from whatifs import core, ladder as LAD, episode as EP, render as RN, contract as CON, costguard as CG, fakes as FK, flat2d as FL, longdoor as LD, manage as MG, media as MD, notify as NT, publicdoor as DOOR, publish as PUB, room as RM
from tests.paid_calls import watch
from tests.test_v12_opening_e2e import _start, _seed_cards, _slot, _ledger, _plan

TOPIC, HEAD = "What if the Sun went out at noon?", "The Sun Goes Out At Noon"

def _stand_ins_keep_his_topic(monkeypatch):
    """The live Showrunner is told "THE OWNER'S DECISION: the FIRST pitch. Choose it and keep its premise"; the offline one always answers with its own film.
    Here it does as it is told, and the offline writer and packager begin on his topic the way they begin on a promoted Short's (fakes._forced_pitch)."""
    real = RM.ask
    def ask(role, system, *a, **k):
        r = real(role, system, *a, **k)
        if role == "showrunner" and "THE OWNER'S DECISION" in str(system) and TOPIC in str(system): r = RM.forced_packaging(dict(r, premise=TOPIC, headline=HEAD), {"premise": TOPIC, "headline": HEAD, "ladder": "his"})
        return r
    monkeypatch.setattr(RM, "ask", ask); monkeypatch.setattr(FK, "_forced_pitch", lambda src: {"line": "You pull the cord and the Sun goes out at noon.", "title": HEAD, "premise": TOPIC})

def test_a_whole_flat_film_is_made_offline_pays_only_its_own_lines_and_waits_for_his_approve(monkeypatch, setting):
    _start(monkeypatch, setting); _seed_cards(); ep = "EP209903010900"; setting("LONG_LOOK", "flat2d"); setting("FORMAT_FORCE", "F1"); setting("FPS", "24");
    setting("OWNER_NEXT_PREMISE", json.dumps({"premise": TOPIC, "headline": HEAD, "brief": {"premise": TOPIC}, "brief_id": "OBT"})); _stand_ins_keep_his_topic(monkeypatch); assert DOOR.may_start("long") == (True, "his own Approve is the door of a long film") and LAD.gate(salvo=True)[0]
    never = lambda what: (lambda *a, **k: pytest.fail(f"{what} in a flat film"))
    for name in ("clip_segment", "parallax_segment", "graphic_segment"): monkeypatch.setattr(RN, name, never(name))
    monkeypatch.setattr(MD, "animate", never("a bought clip")); asked = []; still = MD.still
    monkeypatch.setattr(MD, "still", lambda p, path, e, *a, **k: (asked.append((os.path.basename(path), k.get("look"), k.get("premium"))), still(p, path, e, *a, **k))[1])
    ups = []; up = PUB.yt_upload; monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: (ups.append((k.get("privacy"), k.get("publish_at"))), up(*a, **k))[1])
    paid = watch(monkeypatch); r = EP.produce(_slot(10), episode_id=ep); led = _ledger(ep); bad = {k: v for k, v in led.items() if v[0] == "FAIL"}
    assert r.get("ok") and not bad, (r, bad)
    out, S_, units = _plan(ep); d = json.loads(next(x for x in core.store().rows("Episodes") if x["episode_id"] == ep)["draw_json"]); rec = json.load(open(os.path.join(out, "assets.json")))["flat"]
    assert FL.is_flat(d) and d["kling"] == 0 and {s["type"] for s in S_["shots"]} <= {"flat", "still"} and all(s.get("maker") for s in S_["shots"] if s["type"] == "still") and S_["opening"]["none"] == "flat"
    assert led["flat_film"][0] == "PASS" and "drawn pictures" in led["flat_film"][1] and {led[k][0] for k in ("animation", "real_motion", "moving_share", "opening_footage", "opening_shown", "camera_path", "camera_shown") if k in led} == {CON.NA}, led
    L = {l["key"]: l for l in CG.lines("long", flat=True)}; backs = [a for a in asked if a[1] is not None]
    assert not paid.get("clip") and not paid.get("clip_kling") and paid.get("image", 0) == len(backs) == rec["bought"] <= L["stills"]["n"] and all(a[1] == FL.LOOK_WORDS for a in backs) and rec["unseen"] == 0 and rec["looks"] == -(-rec["seen"] // 12)
    print("A FLAT FILM OFFLINE", dict(paid), led["flat_film"][1])
    # his card: private, no clock, in plain words, beside the hit; nothing new starts while it waits
    e = next(x for x in core.store().rows("Episodes") if x["episode_id"] == ep); c = next(x for x in core.store().rows("Owner_Actions") if x["kind"] == LD.CARD)
    assert S_["room"]["spine"]["premise"] == TOPIC, S_["room"]["spine"]                              # his locked topic is the film's, word for word
    assert ups == [("private", None)] and e["status"] == "AWAITING_APPROVAL" and c["status"] == "OPEN" and LD.BESIDE in c["text"] and e["title"] in c["text"], (ups, e["status"], c["text"])
    assert DOOR.verdict(ep)[0] == "void" and DOOR.may_start("long")[0] is False and [r["status"] for r in DOOR._rows(ep, LD.HALF)] == ["pass"]
    monkeypatch.setattr("whatifs.launch.uploads_open", lambda: True); monkeypatch.setattr(MG, "paused", lambda: False); sent = []; monkeypatch.setattr(PUB, "yt_schedule", lambda v, t: sent.append((v, t)))
    assert NT.answer(c["id"], f"APPROVE {ep}", "dash").startswith("approved") and sent == [(e["yt_id"], e["slot_et"])] and DOOR.verdict(ep)[0] == "pass" and DOOR.may_start("long")[0] is True
    print("HIS CARD:", c["text"])
