"""REST M2 (Duet 21E R10): the Outlier Lab's money is a named line of the one table and its watches are booked under that name, so the money view and the growth allowance read them; no production total moves. See docs/CURRENT/SYSTEM.md."""
from whatifs import core, costguard as CG, governor as G, dash as DS, outlier_lab as OL, models as MD


def test_the_lab_has_a_line_of_its_own_priced_from_its_cells(setting):
    setting("OBS_LAB_ENDS_ON", "TRUE"); setting("SMALL_WATCH_ON", "TRUE"); setting("OUTLIER_LAB_ON", "TRUE")      # the shipped cells
    L = CG.lines("outlier"); assert [l["key"] for l in L] == ["outlier_lab"], L
    l = L[0]
    assert l["n"] == core.S("OUTLIER_LAB_DAILY", int) * 30 == 90 and l["unit_inr"] == OL.watch_inr() and l["item"] == "gemini_flash" and l["calls"] == {"text:outlier_lab": 90}
    assert 150 <= CG.total(L) <= 250, CG.total(L)                                                        # about Rs 200 a month (21E R10)
    setting("SMALL_WATCH_ON", "FALSE"); assert CG.total(CG.lines("outlier")) == 0                          # the lab cannot run: nothing planned
    setting("OBS_LAB_ENDS_ON", "FALSE"); assert CG.lines("outlier")[0]["n"] == 90                          # the lab as built (the wide search) runs again
    setting("OUTLIER_LAB_ON", "FALSE"); assert CG.total(CG.lines("outlier")) == 0


def test_no_production_total_reads_the_line(setting):
    was = (G.full_episode_inr(), CG.total(CG.lines("observatory")), CG.total(CG.lines("org")))
    setting("OUTLIER_LAB_DAILY", "9")
    assert CG.total(CG.lines("outlier")) > 0 and (G.full_episode_inr(), CG.total(CG.lines("observatory")), CG.total(CG.lines("org"))) == was


def test_a_watch_is_booked_under_the_lab_and_the_money_view_and_the_allowance_read_it(setting, monkeypatch):
    from whatifs import face as FACE      # since 1 Jan 2027 (97480c67) the page's groups have one list, in his words
    setting("ORCHESTRA_RELEASE_GUARD_H", "0"); setting("OBS_LAB_ENDS_ON", "FALSE")
    def watch(*a, **k):                                                                                   # what models._gemini books: the thread's task as the role
        core.cost("gemini_flash", "google", 900, 0.05, None, role=getattr(MD._CUR, "task", ""), basis="measured"); return None
    monkeypatch.setattr(MD, "ask_video", watch)
    MD._CUR.task = "research"; MD._CALL.task = "research"                                                 # the thread's last task before the lab
    allowance0 = G.month_spend_of(G._prefixes("GROWTH_ITEMS"))
    try:
        assert OL.run() == ["FAKEvid1"]
        core.flush_costs()
        row = [r for r in core.store().rows("Cost_Log") if r.get("item") == "gemini_flash"][-1]
        assert row["role"] == "outlier_lab", row
        assert (MD._CUR.task, MD._CALL.task) == ("research", "research")                                  # the tags are put back
        assert G.month_spend_of(G._prefixes("GROWTH_ITEMS")) > allowance0                                   # the growth allowance counts it
        assert any(l["label"] == FACE.group("outlier_lab gemini_flash") != "Other" and l["inr"] > 0 for l in DS._money()["lines"])      # the money view shows it
    finally:
        MD._CUR.__dict__.pop("task", None); MD._CALL.__dict__.pop("task", None)
