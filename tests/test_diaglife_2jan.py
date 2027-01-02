from tests.test_livesim import _lived, _rows


def test_diag_life():
    L = _lived("g", "--days", "4", "--seed", "2", "--views", "1600,15", "--private-from", "2026-12-27")
    for b in L["breaks"].values(): print("BREAK", b["own"], b["day"], b["at"], b["kind"], "|", b["what"][:300], "|", str(b.get("why"))[:900].replace("\n", " / "))
    for k, v in L["videos"].items(): print("VIDEO", k, {x: str(v.get(x))[:80] for x in ("public_at", "by_hand", "job", "thumb", "total", "privacy")}, v["snippet"]["title"][:60])
    for r in _rows(L, "Specials"): print("ROW", r.get("id"), r.get("status"), r.get("yt_id"))
    for r in L["lines"]: print("LINE", r)
    assert False
