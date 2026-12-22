"""BATTLE B6 (22 Dec 2026): what the free Claude credit made ahead - a topic, its opening, its script, its follow-ups - is taken by the live run by itself and reaches a made Short; with
nothing prepared, or the switch off, the live run is what it was. The real shorts2.run, offline."""
import datetime as dt, json
import pytest
from whatifs import core, fakes as FK, formats as FMT, shorts2 as SH, win as WIN
from tests.test_battle_b_22dec import NOW, credit, _bench60, _ready

# ================================================================== 6. THE LIVE RUN takes what was made, by itself
@pytest.fixture
def live(credit, monkeypatch, tmp_path, setting):
    """The month's own run of a form-D Short, offline: the real shorts2.run from the pick to the made file; counts what the writer was asked."""
    from tests import test_s1d_clips as _C
    from tests.s1j_kit import GOOD
    from whatifs import filmjudge as FJ
    _ready(2);
    setting("SHORT_SHEET_FILE", _C._png(tmp_path / "sheet.png")); _C.LT.calibrated("D"); monkeypatch.setattr(FMT, "short_pick", lambda ep, hist=(), premise=None: "D"); monkeypatch.setattr(FJ, "measures", lambda path, script="": dict(GOOD)); monkeypatch.setattr(SH, "launch_slate", lambda path=None: [])
    asked = []; real = FK.fake_reply; monkeypatch.setattr(FK, "fake_reply", lambda k, p: (asked.append((k, p)), real(k, p))[1])
    def go(ep, order=None):
        asked.clear()
        if order: monkeypatch.setattr(SH, "order_due", lambda now=None: dict(order))
        r = SH.run(force=True, publish=False, now=credit["now"], episode_id=ep); return r, next(x for x in core.store().rows("Specials") if x["id"] == ep), [k for k, _ in asked], asked
    return go

def test_a_prepared_topic_opening_and_script_reach_a_made_short_and_no_writer_is_paid(live):
    top = _bench60()[0]; op = WIN.body(next(r for r in WIN.rows("opening") if r["premise"] == top["premise"])); sc = WIN.body(next(r for r in WIN.rows("script") if r["premise"] == top["premise"]))["script"]
    r, row, keys, _ = live("SHPREP1")
    assert r["ok"] and SH._made(row) and row["premise"] == top["premise"] and row["title"] == op["title"], (r, row["status"])
    lines = row["script"].splitlines(); assert lines[0] == op["first_sentence"] and lines == FMT.short_lines(sc) and "short_script" not in keys, keys
    got = next(x for x in WIN.rows("script") if x["premise"] == top["premise"]); assert got["state"] == "TAKEN" and got["used_by"] == "SHPREP1"
    assert next(b for b in core.store().rows("Premise_Bench") if b["premise"] == top["premise"])["status"] == "USED"

def test_a_prepared_opening_without_a_script_is_what_the_writer_and_the_picture_maker_receive(live, monkeypatch):
    from whatifs import sellers as SL
    for r in WIN.rows("script"): core.store().update(WIN.TAB, "id", r["id"], {"state": "OLD"})
    top = _bench60()[0]; op = WIN.body(next(r for r in WIN.rows("opening") if r["premise"] == top["premise"])); texts = []; buy = SL.buy
    monkeypatch.setattr(SL, "buy", lambda kind, text, *a, **k: (texts.append(str(text)), buy(kind, text, *a, **k))[1])
    r, row, keys, asked = live("SHPREP2"); assert r["ok"] and SH._made(row) and row["title"] == op["title"] and row["script"].splitlines()[0] == op["first_sentence"]
    p = next(p for k, p in asked if k == "short_script"); assert keys.count("short_script") == core.S("SHORTS_VARIANTS", int) and op["pictures"][3] in p and "THE FIRST FIVE PICTURES" in p
    assert any(op["first_picture"][:60] in t for t in texts), "the first picture is bought in the judged words"

def test_a_prepared_follow_up_is_the_one_a_hit_gets_with_its_script(live, credit):
    top = _bench60()[0]; f = next(r for r in WIN.rows("follow") if WIN._low(WIN.body(r)["parent"]) == WIN._low(top["premise"]))
    t = core.iso(NOW - dt.timedelta(days=3)); core.store().append("Specials", [{"ts": t, "id": "SHHIT", "kind": "short", "title": "The hit", "format": "D", "status": "POSTED", "made": t, "premise": top["premise"], "hook": "when", "script": "Line one.\nLine two."}])
    r, row, keys, _ = live("BRKPREP", order={"video_key": "SHHIT", "premise": top["premise"]})
    assert r["ok"] and SH._made(row) and row["premise"] == f["premise"] and row["follow_of"] == "SHHIT" and "short_script" not in keys, (r, row["status"], row["premise"])
    assert row["script"].splitlines() == FMT.short_lines(WIN.body(f)["script"]) and next(x for x in WIN.rows("follow") if x["id"] == f["id"])["state"] == "TAKEN"
    assert SH.pick_topic({"video_key": "SHHIT", "premise": top["premise"]}, NOW, "D")["premise"] == [x["premise"] for x in WIN.rows("follow") if WIN._low(WIN.body(x)["parent"]) == WIN._low(top["premise"])][1], "the second waits for the second"

def test_with_nothing_prepared_or_switched_off_the_live_run_is_todays(live, setting):
    setting("WIN_TAKE_ON", "FALSE"); r, row, keys, asked = live("SHPLAIN")
    assert r["ok"] and SH._made(row) and keys.count("short_script") == core.S("SHORTS_VARIANTS", int) and "THE FIRST FIVE" not in "".join(p for _, p in asked) and all(x["state"] == "READY" for x in WIN.rows("script"))
    setting("WIN_TAKE_ON", "TRUE"); t = {"premise": "What if nobody prepared this?", "origin": "bench"}
    assert WIN.dress(t, "D") == t and WIN.told(t) == "" and WIN.script(t, "D", [], "SHX") is None and WIN.follow(t["premise"], set()) is None and WIN.variants(3, "SHX") == 3

def test_a_prepared_script_passes_todays_rules_once_more_or_the_live_writer_writes(live, monkeypatch):
    top = _bench60()[0]; r0 = next(r for r in WIN.rows("script") if r["premise"] == top["premise"]); b = WIN.body(r0); b["script"]["beats"][4]["line"] = "The mitochondria phosphorylate adenosine in the endoplasmic reticulum of hepatocytes."
    core.store().update(WIN.TAB, "id", r0["id"], {"body": json.dumps(b)}); r, row, keys, _ = live("SHOLD")
    assert r["ok"] and "short_script" in keys and "mitochondria" not in row["script"] and next(x for x in WIN.rows("script") if x["id"] == r0["id"])["state"] == "OLD"

def test_a_script_whose_job_broke_off_is_handed_over_again_a_held_one_never(credit):
    _ready(1); top = _bench60()[0]; t = WIN.dress({"premise": top["premise"], "origin": "bench"}, "D"); assert WIN.script(t, "D", [], "SHA1") and WIN.script(t, "D", [], "SHA2") is None
    put = lambda st: core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHA1", "kind": "short", "format": "D", "premise": top["premise"], "status": st, "made": ""}])
    put("HELD (short_open)"); assert WIN.script(t, "D", [], "SHA3") is None
    core.store().update("Specials", "id", "SHA1", {"status": "FAILED (voice)"}); assert WIN.script(t, "D", [], "SHA4")["_write"]["prepared"].startswith("S-")
