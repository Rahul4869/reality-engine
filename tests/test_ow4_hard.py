"""Row 4 of the open rows (23 Dec 2026): a script that still breaks a HARD rule after its fix rounds (a breach a later gate holds the film for) costs no voice and no
picture: the next best of the scripts already written takes its place; when none passes, the topic goes back with the reason and nothing more is paid. Variety and
style never hold. Offline."""
import datetime as dt, json

import pytest

from whatifs import core, formats as FMT, models as M, room2 as R2, shorthook as SHH, shorts2 as SH

NOW = dt.datetime(2026, 12, 23, 6, 0, tzinfo=dt.timezone.utc)
PREM = "What if a tornado crossed your road?"


def _asks(monkeypatch, bad, scores=(3.0, 1.0, 2.0)):
    """The three scripts of the offline writer; those numbered in `bad` carry an ask no fix round takes out. Returns the paid writer calls made after the scripts."""
    many, one, paid = M.ask_many, M.ask, []
    def spoil(o): o = json.loads(json.dumps(o)); o["beats"][-1]["line"] = str(o["beats"][-1]["line"]).rstrip() + " Subscribe now."; return o
    def three(calls, *a, **k):
        outs = many(calls, *a, **k)
        if calls and calls[0].get("fake_key") == "short_script":
            for i, o in enumerate(outs): o["nth"] = i
            outs = [spoil(o) if i in bad else o for i, o in enumerate(outs)]
        return outs
    def fix(role, system, prompt, *a, **k):
        r = one(role, system, prompt, *a, **k)
        if role == "short_writer": paid.append(k.get("fake_key")); r = spoil(r) if isinstance(r, dict) and r.get("beats") and "Subscribe" in prompt else r
        return r
    monkeypatch.setattr(M, "ask_many", three); monkeypatch.setattr(M, "ask", fix)
    monkeypatch.setattr(R2, "jury", lambda items, *a, **k: (max(range(len(items)), key=lambda i: scores[i]), {"scores": list(scores[:len(items)]), "judges": [], "notes": {}}))
    return paid


def _write(): return SH.write({"premise": PREM, "family": "F01"}, "D", "plain", "SHHARD1", [])


def test_the_hard_rules_are_what_a_later_gate_holds_for(monkeypatch):
    monkeypatch.setattr(SH, "time_left_min", lambda: None); _asks(monkeypatch, ()); sc = _write()
    assert SHH.hard_text(sc, "D", "SHHARD1") == []
    ask = json.loads(json.dumps(sc)); ask["beats"][-1]["line"] += " Subscribe now."
    assert [f for f, _w in SHH.hard_text(ask, "D", "SHHARD1")] == ["short_shape"] and "an ask in a Short" in SHH.hard_text(ask, "D", "SHHARD1")[0][1]
    short = json.loads(json.dumps(sc)); [b.update(line=" ".join(str(b["line"]).split()[:4]) + ".") for b in short["beats"][1:-1]]
    assert any(f == "short_shape" and "words" in w for f, w in SHH.hard_text(short, "D", "SHHARD1")), SHH.hard_text(short, "D", "SHHARD1")      # no pace the judge allows can fill 45 s with it
    monkeypatch.setattr(FMT, "variety_issues", lambda *a, **k: ["SAME OPENING AGAIN: x"]); assert SHH.hard_text(sc, "D", "SHHARD1") == []             # variety is advice


def test_the_next_best_script_takes_the_place_of_one_that_stays_broken(monkeypatch):
    monkeypatch.setattr("whatifs.org.shortseat.script_issues", lambda s, f, last=(): ["THE SHAPE: an ask"] if "Subscribe" in json.dumps(s) else ["HUMAN VOICE: a phrase"])      # none is clean: the jury sees all three
    paid = _asks(monkeypatch, (0,)); sc = _write()
    assert sc["nth"] == 2 and "Subscribe" not in json.dumps(sc) and SHH.hard_text(sc, "D", "SHHARD1") == [], sc.get("nth")      # the jury's second, not the third
    assert sc["_write"]["won"] == 2 and not sc["_write"].get("none") and "short_gate_mend" not in paid, (sc["_write"], paid)


def _spent(monkeypatch, tmp_path, setting, sid):
    from tests.test_s1d_clips import _d_run
    _d_run(monkeypatch, tmp_path, setting); voices = []; v = SH.voice; monkeypatch.setattr(SH, "voice", lambda *a, **k: voices.append(1) or v(*a, **k))
    r = SH.run(force=True, publish=False, now=NOW, episode_id=sid); return r, next(x for x in core.store().rows("Specials") if x["id"] == sid), voices


def test_none_passes_no_voice_no_mend_is_paid_and_the_topic_goes_back_with_the_reason(monkeypatch, tmp_path, setting):
    paid = _asks(monkeypatch, (0, 1, 2)); r, row, voices = _spent(monkeypatch, tmp_path, setting, "SH202612240601")
    assert r["ok"] is False and r["held"] and voices == [] and str(row["status"]) == "HELD (short_shape)", (r, row["status"], voices)
    assert "short_gate_mend" not in paid, paid                                                                # nothing more is paid once every script broke a hard rule
    assert "an ask in a Short" in json.loads(row["steps"])["why"], row["steps"]
    from whatifs import remake as RM
    t = RM.told({"premise": PREM, "origin": "bench"}); assert "an ask in a Short" in t["refused"], t        # the next writer of this topic reads it
    assert RM.told({"premise": "What if another?", "origin": "bench"}) == {"premise": "What if another?", "origin": "bench"}


def test_the_reason_reaches_the_writer_of_the_topics_second_try(monkeypatch, tmp_path, setting):
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=1)), "id": "SHOLD", "kind": "short", "format": "D", "premise": PREM, "status": "HELD (short_shape)", "steps": json.dumps({"why": "an ask in a Short: 'subscribe'"})}])
    said = []; paid = _asks(monkeypatch, (0, 1, 2)); three = M.ask_many
    monkeypatch.setattr(M, "ask_many", lambda calls, *a, **k: (said.extend(c["prompt"] for c in calls if c.get("role") == "short_writer"), three(calls, *a, **k))[1])
    _spent(monkeypatch, tmp_path, setting, "SH202612240701"); assert said and all("refused because: an ask in a Short: 'subscribe'. Do not repeat it" in p for p in said), said[:1]


def test_the_switch_off_is_the_paid_mend_of_before(monkeypatch, tmp_path, setting):
    setting("SHORT_NEXT_BEST_ON", "FALSE"); paid = _asks(monkeypatch, (0, 1, 2)); _spent(monkeypatch, tmp_path, setting, "SH202612240801"); assert "short_gate_mend" in paid, paid
