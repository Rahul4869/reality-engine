"""23 Dec 2026 (the help desk's MUST at the join of group 2b): the topic judge's paid exam (about Rs 166, stopped at Rs 300) never starts by itself before his yes. The learning job is the one
road that starts it alone (`topicroad.first_proof`); it asks the cell TOPIC_EXAM_OK first, FALSE as it ships and set by him alone. Offline."""
from whatifs import core, topicgate as TPG, topicroad as ROAD


def _open_doors(monkeypatch, setting):
    """Every other door of the exam stands open: resumed, the film judge ready, room in the month, the job's hour young."""
    from whatifs import publicdoor as PD, governor as G
    n = []; monkeypatch.setattr(TPG, "calibrate", lambda *a, **k: n.append(1)); monkeypatch.setattr(PD, "judge_ready", lambda f=None: (True, "")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.delenv("WI_JOB_T0", raising=False); setting("TOPIC_ROAD_ON", "TRUE"); setting("PAUSED", "FALSE")
    return n


def test_the_paid_topic_exam_never_starts_by_itself_before_his_yes(monkeypatch, setting):
    n = _open_doors(monkeypatch, setting); said = []; monkeypatch.setattr(ROAD, "log", lambda *a, **k: said.append(a))
    before = {t: len(core.store().rows(t)) for t in ("Feature_Ledger", "Owner_Actions", "Cost_Log")}
    setting("TOPIC_EXAM_OK", core.DEFAULTS["TOPIC_EXAM_OK"][0]); assert core.DEFAULTS["TOPIC_EXAM_OK"][0] == "FALSE"
    for no in ("FALSE", "", "ask me"): setting("TOPIC_EXAM_OK", no); assert ROAD.first_proof() is None
    assert not n and not said and before == {t: len(core.store().rows(t)) for t in before}      # nothing starts, nothing is written
    setting("TOPIC_EXAM_OK", "TRUE"); ROAD.first_proof(); assert n == [1]


def test_only_he_sets_that_cell():
    from whatifs.org import strategy as ST
    assert "TOPIC_EXAM_OK" in ST.OWNER_ONLY and "YOURS ALONE" in core.DEFAULTS["TOPIC_EXAM_OK"][1] and "Rs 300" in core.DEFAULTS["TOPIC_EXAM_OK"][1]
