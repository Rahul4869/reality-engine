"""Job 92: Shorts with a story of their own, on their own money and moved without our own machine. Offline, WI_FAKE=1; the K64 file's stand-ins."""
import datetime as dt, os

import numpy as np, pytest
from tests.test_k64_31dec import NOW, LIVE, setup  # noqa: F401
from whatifs import comicfilm as CF, core, ownshort as OWN, paintalive as PA


def heygen_of(bought, rate=24):
    """The HeyGen seller offline: a five-second clip that moves from its start picture, booked at its price on the Short's own id."""
    import cv2
    from whatifs import sellers as SL
    def buy(kind, text, ep, path, start=None, **k):
        im = cv2.imread(start); h, w = im.shape[:2]; wr = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), rate, (w, h))
        for f in range(5 * rate): wr.write(np.roll(im, 4 * f, axis=1))
        wr.release(); bought.append((kind, ep)); core.cost("heygen_clip", "fal", 1, SL.usd(kind), episode=ep); return path
    return buy


def test_the_cells_ship_own_and_no_money():
    assert core.DEFAULTS["OWN_SHORTS_MOVER"][0] == "own"      # K92: bought movement is given up and core.DEFAULTS["OWN_SHORTS_INR_MONTH"][0] == "0" and core.DEFAULTS["OWN_SHORTS_ON"][0] == "FALSE"


def test_money_zero_buys_nothing_whatever_the_switch_says(tmp_path, monkeypatch, setting):
    setup(tmp_path, monkeypatch, setting); setting("OWN_SHORTS_INR_MONTH", "0")
    out = OWN.run(NOW, rehearse=True)
    assert out.get("skipped") == "no room" and "OWN_SHORTS_INR_MONTH is 0" in out["why"] and not OWN.state()["made"]
    setting("OWN_SHORTS_INR_MONTH", str(OWN.price_inr() - 1)); assert "its own line" in OWN.may_begin(NOW)[1]
    setting("OWN_SHORTS_INR_MONTH", str(OWN.price_inr() + OWN._six_inr() + 1)); assert OWN.may_begin(NOW)[0]      # K97: with an empty stock the call for six is counted first


def test_heygen_counts_eight_clips_and_never_the_machine(setting):
    for k, v in LIVE.items(): setting(k, v)
    setting("OWN_SHORTS_MOVER", "heygen"); lines = dict(OWN.price_lines())
    assert lines[f"{OWN.CLIPS_COUNTED} HeyGen clips of five seconds"] == pytest.approx(8 * OWN._heygen_usd() * 118.9, abs=.02)
    assert not any("the machine" in w for w in lines)


def test_an_own_short_from_story_to_post_with_no_machine_call(tmp_path, monkeypatch, setting):
    setup(tmp_path, monkeypatch, setting); setting("OWN_SHORTS_MOVER", "heygen"); bought = []
    monkeypatch.setattr(PA, "phone", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the machine was asked")))
    monkeypatch.setattr(PA, "month_usd_left", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the machine's dollars were read")))
    out = OWN.run(NOW, rehearse=True, take=heygen_of(bought), vision=lambda *a, **k: {"weak": [], "broken": False, "dangerous": False})
    assert out.get("path") and os.path.isfile(out["path"]), out
    rec = OWN.state()["made"][-1]
    assert not rec.get("failed") and len(bought) == rec["about"]["scenes"] + 2 and all(k == OWN.HEYGEN and ep == out["id"] for k, ep in bought)      # two proof clips first
    assert core.S("OWN_SHORTS_PROOF") and core.S("OWN_SHORTS_ON", bool)
    assert CF._spent(out["id"]) <= OWN.stop_inr() + 1e-6


def test_the_films_plan_is_the_same_with_the_switch_on_and_off(setting):
    from whatifs import governor as G
    setting("OWN_SHORTS_ON", "FALSE"); before = (G.comic_month(NOW), G.long_price(), CF.week_most(NOW))
    setting("OWN_SHORTS_ON", "TRUE"); setting("OWN_SHORTS_INR_MONTH", "5000"); after = (G.comic_month(NOW), G.long_price(), CF.week_most(NOW))
    assert before == after


def test_the_end_is_its_own_then_one_line_for_the_channel(tmp_path, setting):
    from whatifs import scenecut as SC
    setting("CHANNEL_NAME", "Our Channel")
    a, e, words, x, y, an = OWN.end_line(30.0)
    assert (a, e, words) == (30.0 - OWN.END_LINE_S, 30.0, "Our Channel") and an == 2
    path = SC.captions([], str(tmp_path / "c.ass"), small=[OWN.end_line(30.0)])
    text = open(path).read(); assert "Our Channel" in text and "Small" in text
    assert not OWN.BANNED.search(words)                                                    # no ask, no "to be continued", no film's teaser


# ------------------------------------------------------------------ the stories on the shelf first
def test_the_shelf_comes_first_in_its_order_once_each_and_never_beside_a_planned_film(setting, monkeypatch):
    assert OWN.shelf_next(NOW) == "take-back"
    OWN._keep({"made": [{"ep": "OS1", "at": core.iso(NOW), "shelf": "take-back"}], "now": None})
    assert OWN.shelf_next(NOW) == "repair"                                                    # once each
    planned = OWN.shelf_story("repair")["title"].replace("Violin", "Cello")                  # a planned film with the same idea, in other words
    monkeypatch.setattr(OWN, "_planned_titles", lambda now: [planned])
    assert OWN.shelf_next(NOW) == "double"                                                   # not in the same month as that film
    core.store().append("Specials", [{"id": "SHX", "kind": "short", "title": OWN.shelf_story("double")["title"], "yt_id": "yX", "status": "POSTED"}])
    assert OWN.shelf_next(NOW) == "the-reply"                                                # one already public is left out


def test_a_shelf_story_is_retold_once_for_30_to_40_seconds(monkeypatch, setting):
    calls = []; setting("OWN_SHORTS_INR_MONTH", "300")      # the writer's call is held to their own line
    def ask(role, prompt, system="", step="", **k):      # K97: the shelf's stories are retold inside the one call for six
        calls.append((step, system, prompt))
        if step == OWN.PICK_STEP: return {"order": [0]}
        say = ("The power is here and the cost is real " * 20).split()[:90]      # 90 words: about 32 seconds spoken
        lines = [{"who": "narrator", "say": " ".join(say[i:i + 16]), "seen": "a hall", "place": "a hall", "hit": ""} for i in range(0, 90, 16)]
        return {"stories": [{"topic": 0, "title": "A retold story", "hook": "what does it cost", "power": "the power is here", "want": "w", "risk": "r", "people": [], "lines": lines}]}
    monkeypatch.setattr(OWN, "_planned_titles", lambda now: [])
    assert OWN.fill(NOW, ask) == 1
    got = OWN.stock()[0][1]
    assert got["shelf"] == "take-back" and OWN.SHELF_SECONDS[0] <= OWN.seconds_of(got["story"]) <= OWN.SHELF_SECONDS[1] and [c[0] for c in calls] == [OWN.WRITE_STEP]
    assert "running joke" in calls[0][1] and "THE FINISHED STORY OF TOPIC 0" in calls[0][2]


def test_a_refused_proof_puts_the_switch_off_and_a_card_says_why(tmp_path, monkeypatch, setting):
    from whatifs import models as M
    setup(tmp_path, monkeypatch, setting); setting("OWN_SHORTS_MOVER", "heygen"); bought = []
    def see(system, prompt, images, **k):
        if '"rows"' in prompt or "clip" in system: return {"rows": [{"row": 1, "ok": True, "good": 8}, {"row": 2, "ok": False, "why": "a face melts"}]}
        return {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4}
    monkeypatch.setattr(M, "ask_vision", see)
    out = OWN.run(NOW, rehearse=True, take=heygen_of(bought), vision=lambda *a, **k: {})
    assert not out.get("path") and len(bought) == 2 and not core.S("OWN_SHORTS_ON", bool) and not core.S("OWN_SHORTS_PROOF")
    card, = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "own_proof"]
    assert "refused one of the two proof clips" in card["text"]
