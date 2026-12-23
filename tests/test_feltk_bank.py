"""FELTK (23 Dec 2026): on the first day after a pause the learning job does all that waited, and the month's premise bank alone took 24 of its 60 minutes: every idea of the old month was
retired by a read and a write of its own, at most 50 of each a minute (tools/livesim.py, the ten days of the Checks). Now one read and one write."""
import re
from whatifs import core, premise as PR


def _sheet(monkeypatch, tab, rows):
    """A Google Sheet of one tab behind the real SheetStore: what was asked of it, and its rows as they lie."""
    s = core.SheetStore("SHEET"); hdr = core.TABS[tab]; live = [list(hdr)] + [[str(r.get(c, "")) for c in hdr] for r in rows]; asked = []
    def req(method, url, **kw):
        asked.append(method); at = re.search(r"!A(\d+)\?", url)
        if method == "GET": return {"values": [list(r) for r in live]}
        assert at, url; n = int(at.group(1)) - 1; new = kw["json"]["values"]; live[n:n + len(new)] = [list(r) for r in new]; return {}
    monkeypatch.setattr(s, "_req", req); return s, asked, live


def test_many_rows_are_changed_by_one_read_and_one_write(monkeypatch):
    rows = [{"premise_id": f"P{i}", "premise": f"idea {i}", "status": "USED" if i % 7 == 0 else "FRESH"} for i in range(300)]; s, asked, live = _sheet(monkeypatch, "Premises", rows); st = core.TABS["Premises"].index("status")
    assert s.update_many("Premises", "premise_id", [r["premise_id"] for r in rows if r["status"] == "FRESH"], {"status": "RETIRED"}) == 257 and asked == ["GET", "PUT"]
    assert len(live) == 301 and live[0] == core.TABS["Premises"] and all(r[st] == ("USED" if i % 7 == 0 else "RETIRED") and r[core.TABS["Premises"].index("premise")] == f"idea {i}" for i, r in enumerate(live[1:]))
    asked.clear(); assert s.update_many("Premises", "premise_id", ["nobody"], {"status": "RETIRED"}) == 0 and s.update_many("Premises", "premise_id", [], {"status": "RETIRED"}) == 0 and "PUT" not in asked          # nothing to change: nothing is written
    loc = core.store(); loc.append("Premises", rows[:10]); assert loc.update_many("Premises", "premise_id", ["P1", "P2", "nobody"], {"status": "RETIRED"}) == 2 and [r["premise_id"] for r in loc.rows("Premises") if r["status"] == "RETIRED"] == ["P1", "P2"]


def test_the_months_bank_retires_the_old_ideas_in_one_go(monkeypatch):
    st = core.store(); st.append("Premises", [{"premise_id": f"OLD{i}", "premise": f"an old idea number {i}", "status": "FRESH"} for i in range(40)]); one = []; up = st.update
    monkeypatch.setattr(st, "update", lambda tab, *a: (one.append(tab), up(tab, *a))[1]); assert PR.regenerate_bank(force=True) >= 5
    assert "Premises" not in one and all(r["status"] == "RETIRED" for r in st.rows("Premises") if r["premise_id"].startswith("OLD")) and sum(r["status"] == "FRESH" for r in st.rows("Premises")) >= 5
