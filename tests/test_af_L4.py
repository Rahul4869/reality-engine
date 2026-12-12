"""AF-L4 (the owner's audit, RULING_AUDIT part 1 items e and f): a picture model that stops is told to the Model Steward (marked, carded, the weekly
watch says a model with no next rung once); a newer version of a known clip family is read by the scout's own reader, keeps its table row when it
wins its paid test, and so keeps its seat at the weekly pick. Fixtures copied from tests/test_v101_steward.py and tests/test_v12_ms1.py: fake mode,
a planted fal, a planted listing, no network, no sleep, every clock passed in."""
import datetime as dt, json
import pytest
from whatifs import core, steward as ST, media as MD, notify as NT, publish as PUB, bakeoff as BK, scout as SC, governor as G, clips as CL

UTC = dt.timezone.utc
T0 = dt.datetime(2026, 12, 2, 6, 0, tzinfo=UTC)
D = dt.timedelta(days=1)
HERO = "fal-ai/kling-video/v2.5-turbo/pro/image-to-video"
STILL = "fal-ai/flux/schnell"
NEWER = "fal-ai/kling-video/v3.5/pro/image-to-video"                   # a newer version of a family the ladder knows (FAMILY_RX)
LADDER = json.dumps({"hero": [{"id": HERO, "usd": 0.35}], "living": [{"id": "code-motion", "usd": 0}], "still": [{"id": STILL, "usd": 0.006}], "premium": [{"id": "fal-ai/flux-pro/v1.1", "usd": 0.08}]})
PROPS_OK = {"prompt": {"type": "string"}, "image_url": {"type": "string"}, "duration": {"type": "integer", "minimum": 5, "maximum": 10}}


@pytest.fixture(autouse=True)
def _af_l4(setting, monkeypatch):
    setting("MODEL_LADDERS", LADDER); setting("FAL_HERO_MODEL", HERO); setting("PRICE_KLING_USD", "0.35"); setting("FAL_STILL_MODEL", STILL)
    setting("MODEL_STEWARD_ON", "TRUE"); setting("MODEL_UPGRADE_SCOUT_ON", "TRUE"); setting("MODEL_AUTO_UPGRADE_ON", "TRUE"); setting("MODEL_SCOUT_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(G, "line_usd_s", lambda: 0.2)                    # the month's line: USD 0.20 a second


def _open(kind):
    return [r for r in core.store().rows("Owner_Actions") if r["kind"] == kind and str(r.get("status", "")).upper() in ("", "QUEUED", "PENDING", "SENT", "OPEN")]


def test_a_dead_still_model_is_marked_and_carded(monkeypatch, tmp_path):
    """Audit e: media.still tells the Steward. A passing error counts a fail, a success resets it, a 'not found' answer marks the model dead with ONE
    open model_dead card naming it (the still ladder has no second rung: no retry); the weekly watch then says once that no replacement is listed."""
    said = {"r": RuntimeError("fal failed: timeout 503")}; calls = []
    def run(model, args, timeout=0):
        calls.append(model); r = said["r"]
        if isinstance(r, Exception): raise r
        return r
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True); monkeypatch.setattr(MD, "fal_run", run)
    monkeypatch.setattr(MD, "_dl", lambda u, p: p); monkeypatch.setattr(MD, "cost", lambda *a, **k: None)
    pic = str(tmp_path / "s.jpg")
    with pytest.raises(RuntimeError, match="timeout 503"): MD.still("a harbour at night", pic, "EPL4")
    assert ST.health()[STILL]["fails"] == 1 and ST.health()[STILL].get("status") is None, ST.health()
    said["r"] = {"images": [{"url": "https://x.invalid/i.jpg"}]}
    assert MD.still("a harbour at night", pic, "EPL4") == (pic, "https://x.invalid/i.jpg")
    assert ST.health()[STILL]["fails"] == 0                                                           # a later success resets the fail count
    said["r"] = RuntimeError("fal submit 404: application not found")
    with pytest.raises(RuntimeError, match="application not found"): MD.still("a harbour at night", pic, "EPL4")
    assert ST.health()[STILL]["status"] == "dead" and calls == [STILL, STILL, STILL], (ST.health(), calls)
    dead = [r for r in _open("model_dead") if STILL in r["text"]]; assert len(dead) == 1, _open("model_dead")
    assert core.S("FAL_STILL_MODEL") == STILL                                                          # nothing to switch to: the cell is not touched
    fetch = lambda url: "" if "explore" in url else "For 5s video your request will cost $0.35"
    ST.watch(fetch=fetch, now=T0); ST.watch(fetch=fetch, now=T0 + 7 * D)
    plan = [r for r in _open("model_plan") if r.get("dedupe_key") == f"noreplace|{STILL}"]
    assert len(plan) == 1 and STILL in plan[0]["text"] and "(still)" in plan[0]["text"] and "no replacement is listed" in plan[0]["text"], _open("model_plan")


def test_a_still_retries_on_the_next_rung_and_the_bakeoffs_model_is_never_reported(monkeypatch, tmp_path, setting):
    """Audit e: the bake-off's explicit model is never told to the Steward (no health entry, no card, the cell untouched); a dead watched model is
    switched to the ladder's next rung and the SAME picture is retried on it once; the replacement's success resets its fail count."""
    ALT, OTHER = "fal-ai/flux/dev", "fal-ai/recraft-v3"
    lad = json.loads(LADDER); lad["still"].append({"id": ALT, "usd": 0.006}); setting("MODEL_LADDERS", json.dumps(lad))
    setting("MODEL_HEALTH", json.dumps({ALT: {"fails": 2}}))                                         # two passing errors on the second rung earlier: still usable
    calls = []
    def run(model, args, timeout=0):
        calls.append(model)
        if model != ALT: raise RuntimeError("fal submit 404: application not found")
        return {"images": [{"url": "https://x.invalid/alt.jpg"}]}
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True); monkeypatch.setattr(MD, "fal_run", run)
    monkeypatch.setattr(MD, "_dl", lambda u, p: p); monkeypatch.setattr(MD, "cost", lambda *a, **k: None)
    pic = str(tmp_path / "s.jpg")
    with pytest.raises(RuntimeError, match="application not found"): MD.still("a harbour at night", pic, "EPL4", model=OTHER)
    assert calls == [OTHER] and OTHER not in ST.health() and core.S("FAL_STILL_MODEL") == STILL and not _open("model_dead"), (calls, ST.health())
    assert MD.still("a harbour at night", pic, "EPL4") == (pic, "https://x.invalid/alt.jpg")
    assert calls == [OTHER, STILL, ALT] and ST.health()[STILL]["status"] == "dead" and core.S("FAL_STILL_MODEL") == ALT, (calls, ST.health())
    assert ST.health()[ALT]["fails"] == 0 and not [r for r in _open("model_dead") if STILL in r["text"]], ST.health()


def test_a_family_version_that_won_its_paid_test_keeps_its_seat_at_the_weekly_pick(monkeypatch, setting):
    """Audit f: a newer Kling version on the listing is read with the scout's reader and queued WITH its row; it wins its capped test, is switched in on
    its date, and four days later the weekly pick (clips.review) finds its row in CLIP_MODELS: the paid test's seat holds, FAL_HERO_MODEL stays the new id."""
    setting("CLIP_VALUE_ON", "TRUE")
    real_schema, real_lic = SC.fal_schema, SC.fal_licence
    monkeypatch.setattr(SC, "fal_schema", lambda mid: {"components": {"schemas": {"Input": {"properties": PROPS_OK}}}} if mid == NEWER else real_schema(mid))
    fetch = lambda url: f'<a href="/models/{NEWER}">kling</a>' if "explore" in url else f"<h1>{url.split('/models/', 1)[-1]}</h1> For 5s video your request will cost $0.35"
    ST.watch(fetch=fetch, now=T0)                                                                     # no licence on the listing yet: the row has an issue, so it is never queued for a paid test
    assert not [x for x in json.loads(core.S("MODEL_CANDIDATES") or "[]") if x.get("id") == NEWER], core.S("MODEL_CANDIDATES")
    assert any(r["kind"] == "model_new" and NEWER in r["text"] and "could not be read safely" in r["text"] for r in core.store().rows("Owner_Actions"))
    monkeypatch.setattr(SC, "fal_licence", lambda ids: {i: ("commercial" if i == NEWER else real_lic([i]).get(i, "")) for i in ids})
    s = ST.watch(fetch=fetch, now=T0)
    c = [x for x in json.loads(core.S("MODEL_CANDIDATES") or "[]") if x.get("id") == NEWER]
    assert s["new"] == [NEWER] and len(c) == 1 and c[0]["usd"] == pytest.approx(0.35) and "scout" not in c[0], c
    assert c[0]["row"]["id"] == NEWER and CL.issues(c[0]["row"]) == [] and CL.row(NEWER) is None
    monkeypatch.setattr(BK, "judge_pair", lambda a, b, cc, d: {"ok": True, "cur_score": 6.0, "new_score": 7.6})
    res = ST.test_candidates(T0); on = (T0.date() + dt.timedelta(days=core.S("MODEL_UPGRADE_NOTICE_DAYS", int))).isoformat()
    assert res["ok"] and json.loads(core.S("MODEL_PLANNED"))["hero"]["to"] == NEWER and CL.row(NEWER) is not None            # the winner's row joined the table
    when = dt.datetime.fromisoformat(on + "T06:00:00+00:00")
    assert ST.apply_planned(when) == ["hero"] and core.S("FAL_HERO_MODEL") == NEWER
    out = CL.review(when + 4 * D)
    assert core.S("FAL_HERO_MODEL") == NEWER and CL.row(NEWER) is not None, out                  # the weekly pick did not switch it back
    assert out.get("pick") and out["pick"] != NEWER and out.get("held") == NEWER, out               # the pick WOULD move: the paid test's seat held it
