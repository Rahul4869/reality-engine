"""H2 (the open rows, row 21, 23 Dec 2026): the three openings a Short's scripts are asked for follow what viewers did - a kind the learning core retired is not asked for while two others are left, the
rest come best evidence first; with nothing learned the list is today's. The blind jury still chooses among what is asked. Fake mode, Rs 0."""
import pytest

from tests.test_c4_hooks import STORM, _no_slate, asked, desk, two_before      # noqa: F401 (two fixtures)
from whatifs import core, formats as FMT, shorts2 as SH

NEVER = []      # no Short before: every kind is unused, so the order is the form's own


def learned(level, status="testing", p=0.5, n=6):
    core.store().append("Technique_Evidence", [{"technique_id": f"short:hook:{level}", "format": "short", "family": "hook", "level": level, "status": status, "p_beats_baseline": p, "n_videos": n}])


def said(desk, hook, hist):
    """The kinds the three scripts are really asked for, read from the orders themselves."""
    desk["jobs"].clear(); SH.write(STORM, "D", hook, "SV3", hist)
    return [next((k for k in FMT.SHORT_OPENINGS if f": {k} - " in asked(j["prompt"])), hook) for j in desk["jobs"]]


def test_a_retired_kind_is_never_asked_for(desk):
    assert said(desk, "if_flip", NEVER) == ["if_flip", "if_command", "when"]; learned("if_command", "retired", 0.02)
    assert said(desk, "if_flip", NEVER) == ["if_flip", "when", "number"]
    assert said(desk, "if_command", NEVER) == ["if_flip", "when", "number"]      # the drawn one too: the 1 Short in 5 that is a control may draw it


def test_with_nothing_learned_the_list_is_todays(desk):
    today = said(desk, "number", two_before()); assert today == ["number", "if_command", "when"]
    learned("when", "untested"); learned("if_flip", "testing", 0.97, n=1); assert said(desk, "number", two_before()) == today      # one film is no evidence


def test_the_rest_come_best_evidence_first(desk):
    learned("if_flip", "promising", 0.88); learned("if_command", "testing", 0.2); assert said(desk, "number", two_before()) == ["number", "if_flip", "when"]


def test_two_kinds_are_always_left():
    for k, p in (("if_flip", 0.05), ("if_command", 0.01), ("when", 0.09), ("number", 0.03)): learned(k, "retired", p)
    assert FMT.variant_kinds("D", "number", NEVER) == ["when", "if_flip"]      # all four retired: the two least bad


def test_the_switch_and_a_tab_that_cannot_be_read_give_todays_list(monkeypatch, setting):
    learned("if_command", "retired", 0.02); today = ["if_flip", "if_command", "when", "number"]; assert FMT.variant_kinds("D", "if_flip", NEVER) != today
    setting("OPENINGS_BY_EVIDENCE", "FALSE"); assert FMT.variant_kinds("D", "if_flip", NEVER) == today; setting("OPENINGS_BY_EVIDENCE", "TRUE")
    st = core.store(); real = st.rows; monkeypatch.setattr(st, "rows", lambda t: (_ for _ in ()).throw(RuntimeError("Sheets 503")) if t == "Technique_Evidence" else real(t))
    assert FMT.variant_kinds("D", "if_flip", NEVER) == today
