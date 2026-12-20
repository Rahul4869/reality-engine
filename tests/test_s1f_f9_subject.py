"""STAGE 1 F9 (19 Dec 2026; F9_TOP_CHANNELS: under one fixed title frame the SUBJECT differs in every Short, 30 of 30 on three channels; YouTube's
reused-content rule: never the same situation again). What already refused a repeat: the bench (premise.similar at intake, premise.py:283), the
pick (an exact premise already made, shorts2.pick_topic) and the likeness gate (wording, formats.short_kept_report). What did not: a winner's
follow-up was ASKED for a new subject (shorts2.write's brief) but nothing measured it. Now formats.subject_repeat does, the writer's fix repairs
it before the voice, and the short_kept gate holds what is still a repeat."""
import pytest

from tests.test_onepr_g import _quiet, _short, NOW
from whatifs import core, formats as FMT
from whatifs import ladder as LAD
from whatifs import shorts2 as SH

USED = ["Your bath is BOILING", "Your pillow is BOILING"]          # the winner's title first, then the subjects its frame already carried


@pytest.mark.parametrize("title,bad", [("Your bed is BOILING", False), ("Your pillow is BOILING again", True), ("Your PILLOW is boiling", True),
                                       ("Your bath is BOILING", True), ("", True), ("Your pillow and bed are BOILING", True)])
def test_a_follow_ups_title_needs_a_subject_of_its_own(title, bad):
    why = FMT.subject_repeat({"title": title, "subjects_used": USED})
    assert bool(why) == bad, (title, why)
    if bad: assert "NEW SUBJECT" in why


def test_not_a_follow_up_is_never_measured_and_the_kept_report_carries_the_repeat():
    assert FMT.subject_repeat({"title": "Your pillow is BOILING"}) == "" and FMT.subject_repeat({}) == "" and FMT.subject_repeat(None) == ""
    fmt = next(iter(FMT.SHORTS))
    sc = {"title": "Your pillow is BOILING again", "beats": [], "subjects_used": USED}
    assert any("repeats the subject of 'Your pillow is BOILING'" in p for p in FMT.short_kept_report(sc, fmt)["problems"])
    assert not any("NEW SUBJECT" in p for p in FMT.short_kept_report(dict(sc, title="Your bed is BOILING"), fmt)["problems"])
    assert any("NEW SUBJECT" in i for i in FMT.short_kept_issues(sc, fmt))                                # the writer's one fix is told


def test_the_code_field_rides_every_rewrite():
    old = {"title": "a", "beats": [], "subjects_used": USED}
    assert SH._carried(old, {"title": "b", "beats": []})["subjects_used"] == USED
    assert SH._carried(old, {"title": "b", "subjects_used": ["forged"]})["subjects_used"] == USED          # the writer never sets it


def test_a_follow_up_written_with_a_used_subject_is_rewritten_before_the_voice(monkeypatch, setting):
    import whatifs.models as M
    _quiet(monkeypatch)
    _short("SHW", "What if your bath boiled?", 1, now=NOW, script="Your bath is boiling.\nThe tiles crack.")
    core.store().update("Specials", "id", "SHW", {"title": "Your bath is BOILING"})
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "BRK1", "kind": "short", "premise": "What if your bath boiled?", "title": "Your pillow is BOILING", "made": core.iso(NOW)}])
    LAD.order_followup("SHW", "yt_SHW", 9000, 1000, 24, NOW)
    import datetime as dt
    t = SH.pick_topic(LAD.open_orders()[0], NOW + dt.timedelta(hours=1)); assert t["frame"] == USED[0], t
    many, one, fixes = M.ask_many, M.ask, []
    monkeypatch.setattr(M, "ask_many", lambda calls, **k: [dict(o, title="Your pillow is BOILING again") if isinstance(o, dict) else o for o in many(calls, **k)])
    def ask(role, system, prompt, **k):
        out = one(role, system, prompt, **k)
        if k.get("fake_key") == "short_fix": fixes.append(prompt); out = dict(out, title="Your bed is BOILING")
        return out
    monkeypatch.setattr(M, "ask", ask)
    sc = SH.write(t, "A", "shock", "BRKF9", [])
    assert fixes and "repeats the subject of 'Your pillow is BOILING'" in fixes[0], fixes[:1]
    assert sc["title"] == "Your bed is BOILING" and sc["subjects_used"] == USED and FMT.subject_repeat(sc) == "", sc.get("title")
