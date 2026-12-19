"""T10 of job 26 (rulings 4 and 8; F17-F20, F33, F72, F77): no money before any free check, and the line voiced is the line checked. Fake mode."""
import pytest

from whatifs import core, shorts2 as SH, shorthook as SHH, notify as NT
from whatifs.org import psyche as PSY

FAULT = " It weighs 4,000 tons, 73 percent more, 9 times a day."      # numbers a layman cannot hear at once: the short gate's plain check fails on the text alone


def _faulty(sc):
    out = dict(sc); out["beats"] = [dict(b) for b in sc["beats"]]
    out["beats"][1]["line"] = out["beats"][1]["line"] + FAULT
    return out


def _mend_faulty(monkeypatch):
    """JOB 34 fault 4: a text fault of the free check is now mended before the voice (shorts2._free_mend); here the writer's mend keeps the fault,
    so the Short is still held - and nothing but the mend's text calls (Cost_Log rows marked short_gate_mend) is paid."""
    import json
    from whatifs import fakes as FK
    real = FK.fake_reply
    monkeypatch.setattr(FK, "fake_reply", lambda key, prompt: json.dumps(_faulty(json.loads(real(key, prompt)))) if key == "short_gate_mend" else real(key, prompt))


def _only_mend_paid(ep): return all("short_gate_mend" in " ".join(str(v) for v in r.values()) for r in _paid(ep))


@pytest.fixture
def road(setting, monkeypatch):
    """A Short's run up to its first money, with every paid step after the writer spied (each records its name and stops the test)."""
    setting("SHORT_HOOK_SCORE_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "What if a grain of sand weighed as much as a mountain?"})
    spent = []
    monkeypatch.setattr(SHH, "score", lambda sc, ep: spent.append("score") or 9.0)
    monkeypatch.setattr(PSY, "tag", lambda *a, **k: spent.append("psyche") or {})
    def voice(sc, ep, wd, sub="voice"): spent.append(("voice", "\n".join(SH.FMT.short_lines(sc)))); raise RuntimeError("the test stops at the voice")
    monkeypatch.setattr(SH, "voice", voice)
    return spent


def _row(): return [r for r in core.store().rows("Specials") if r.get("kind") == "short"][-1]
def _paid(ep): return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]


def test_a_script_failing_a_free_check_buys_no_before_spend_score(road, monkeypatch):
    real = SH.write
    monkeypatch.setattr(SH, "write", lambda *a, **k: _faulty(real(*a, **k))); _mend_faulty(monkeypatch)      # JOB 34 fault 4: the mend keeps the fault
    out = SH.run(force=True, publish=False, now=core.now_utc())
    row = _row()
    assert road == [] and out.get("held") and "short_plain" in out["failed"], (road, out)          # no score, no tags, no voice
    assert row["status"].startswith("HELD (") and "short_plain" in row["status"] and _only_mend_paid(row["id"]), row      # JOB 34 fault 4: was == [] - now only the text mend is paid


def test_a_short_whose_text_checks_fail_after_before_spend_buys_no_voice(road, monkeypatch):
    monkeypatch.setattr(SHH, "before_spend", lambda sc, fmt, ep, hist, rec, wait=None: road.append("score") or _faulty(sc))      # its rewrite breaks a check
    _mend_faulty(monkeypatch)                                                                                     # JOB 34 fault 4: the mend keeps the fault
    out = SH.run(force=True, publish=False, now=core.now_utc())
    row = _row()
    assert road == ["score"] and out.get("held") and "short_plain" in out["failed"], (road, out)   # scored; then neither the tags nor the voice
    assert row["status"].startswith("HELD (") and "4,000 tons" in row["script"], row


def test_the_line_voiced_is_the_line_checked(road, monkeypatch):
    checked = []; real = SHH.free_text
    monkeypatch.setattr(SHH, "free_text", lambda sc, *a, **k: checked.append("\n".join(SH.FMT.short_lines(sc))) or real(sc, *a, **k))
    def rewritten(sc, fmt, ep, hist, rec, wait=None):
        road.append("score"); out = dict(sc); out["beats"] = [dict(b) for b in sc["beats"]]
        out["beats"][0]["line"] = "Your palm holds a mountain."; return out
    monkeypatch.setattr(SHH, "before_spend", rewritten)
    SH.run(force=True, publish=False, now=core.now_utc())
    voiced = [x[1] for x in road if isinstance(x, tuple)]
    assert voiced and voiced[0].startswith("Your palm holds a mountain.") and checked[-1] == voiced[0], (checked, voiced)      # the rewrite itself was checked last
    assert road.index("score") < road.index(next(x for x in road if isinstance(x, tuple)))


def test_a_retry_roads_new_script_is_checked_before_its_voice(road, tmp_path):
    sc = SH.write({"premise": "What if a grain of sand weighed as much as a mountain?"}, "A", "plain", "T10R", [])
    with pytest.raises(SHH.FreeHeld) as e:
        SH._road_again(_faulty(sc), "T10R", "A", "plain", [], str(tmp_path), {"premise": "x"}, True, "voice_gate_mend_1")
    assert "short_plain" in str(e.value) and road == [], road                                          # no tags, no voice for the new script
    assert SHH.pre_voice(sc, "A", "T10R", [], "plain") is sc                                          # the clean script passes the same function


def test_a_short_stops_for_time_before_its_voice(road, monkeypatch):
    monkeypatch.setattr(SH, "time_left_min", lambda: 5.0)
    out = SH.run(force=True, publish=False, now=core.now_utc())
    row = _row()
    assert road == [] and out.get("skipped") == "time", (road, out)
    assert row["status"].startswith("FAILED (the job's time ran out before its voice"), row
    monkeypatch.setattr(SH, "time_left_min", lambda: None)
    import whatifs.manage as MG
    monkeypatch.setattr(MG, "paused", lambda *a, **k: True)
    out = SH.run(force=True, publish=False, now=core.now_utc())
    assert road == [] and out.get("skipped") == "paused", (road, out)


# ---------------------------------------------------------------- the long video (F19, F20)
GREET = "Hello and welcome to the show.\n\n"          # cold_open (a text-only check of the script gate) fails on these words alone


def _long(monkeypatch, room_fn=None):
    import datetime as dt
    from whatifs import episode as EP, manage as MG, publish as PUB, room as ROOM
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    MG.setup(); core.set_setting("VOICE", "C")
    if room_fn: real = ROOM.run_room; monkeypatch.setattr(ROOM, "run_room", lambda d, ep: room_fn(real(d, ep)))
    slot = (core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return EP, ROOM, slot


def _greets(room):
    room["script"] = dict(room["script"], script=GREET + room["script"]["script"]); return room


def test_a_long_voiced_script_failing_a_text_check_buys_no_voice(monkeypatch):
    import datetime as dt
    from whatifs import makeup as MU, governor as G
    EP, ROOM, slot = _long(monkeypatch, _greets)
    voiced = []; monkeypatch.setattr(EP, "narrate", lambda *a, **k: voiced.append(a[0]) or pytest.fail("the voice was bought for a script that failed a free check"))
    r = EP.produce(slot)
    e = core.store().rows("Episodes")[-1]
    assert voiced == [] and r.get("skipped") and e["status"] == "SKIPPED" and "cold_open" in e["notes"] and "nothing was paid for its voice" in e["notes"], (r, e)
    assert not [x for x in core.store().rows("Cost_Log") if x.get("episode_id") == e["episode_id"] and "voice" in str(x.get("item", "")).lower()]
    later = core.parse_iso(slot) + dt.timedelta(days=1); mk = str(e["slot_et"])[:7]
    assert MU.long_lost(mk, now=later) == 1                                    # a lost place, made up
    assert G.long_videos_this_month(now=later) == 0                            # and not counted as made


def test_an_extended_long_script_is_checked_before_its_second_voice(monkeypatch):
    EP, ROOM, slot = _long(monkeypatch)
    calls = []
    class Short:                                                                # the first voice reads under the floor
        duration = 1.0
    monkeypatch.setattr(EP, "narrate", lambda *a, **k: calls.append(a[0]) or Short())
    def extend(room, script, add, ep):
        return None if not calls else GREET + script                           # before the first voice: no longer script; after it the writer adds a greeting
    monkeypatch.setattr(ROOM, "extend", extend)
    r = EP.produce(slot)
    e = core.store().rows("Episodes")[-1]
    assert len(calls) == 1 and e["status"] == "SKIPPED" and "extended script" in e["notes"] and "cold_open" in e["notes"], (r, e, len(calls))


# ---------------------------------------------------------------- the compilation (F18)
def test_a_compilation_that_cannot_fill_its_film_buys_nothing(setting, monkeypatch, tmp_path):
    from whatifs import spinoff as SPO
    from tests import test_v12_f301 as F
    F._wire(monkeypatch, tmp_path, setting)
    long_words = " ".join(["word"] * 600)                                      # 600 words a comment: 133 s even at the fastest guide - no case keeps 10 s of its own
    monkeypatch.setattr(SPO, "write_month", lambda cases, texts, words, ep: {"title": "T", "open": "Open.", "end": "End.", "before": [long_words] * len(cases), "after": [long_words] * len(cases)})
    monkeypatch.setattr(SPO, "script_issues", lambda *a, **k: [])
    judged = []
    for f in ("words_repeat", "words_facts", "words_floor"): monkeypatch.setattr(SPO, f, lambda *a, _f=f, **k: judged.append(_f) or pytest.fail(f"{_f} was paid"))
    said = []; monkeypatch.setattr(SPO, "_say", lambda *a, **k: said.append(a[0]) or pytest.fail("the voice was bought"))
    r = SPO.compile_month()
    assert r["ok"] is False and r["why"].startswith("the cases cannot fill the film at any guide's pace from 1.5 to 4.5") and judged == [] and said == [], r
