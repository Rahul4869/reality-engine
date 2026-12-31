"""Two of the fifteen faults of tests/test_hunt_outside_25dec.py that need the other shop of clips (tests/test_orders_out_24dec.py). No keys, no network."""
from whatifs import core as C, governor as G, outbook as OB, sellers, storypics as P
from tests.test_steady_24dec import HEY
from tests.test_orders_out_24dec import shop, cap, clip      # noqa: F401 - fixture
from tests.test_hunt_outside_25dec import live, story      # noqa: F401 - fixture

def test_month(shop, monkeypatch, tmp_path):
    OB.forget()
    cap(monkeypatch, 31)
    other = tmp_path / "second"
    other.mkdir()
    book = sellers.cost
    def preempt(*a, **kw):
        monkeypatch.setattr(sellers, "cost", book)
        try:
            P._all(lambda p: clip(p, "SH1"), [other])
        except G.NoRoom:
            pass
        return book(*a, **kw)
    monkeypatch.setattr(sellers, "cost", preempt)
    clip(tmp_path, "SH1")
    assert G.remaining_inr() >= 0, f"Rs {C.month_spend():.2f} booked against 31"

def test_disk(shop, tmp_path, monkeypatch):
    cap(monkeypatch, 500)
    m = P.StandIn("SHdisk", str(tmp_path))
    P._counted([m], story("stop-time"), m.ep)
    P._count(m.ep)["by"] = HEY
    def full(*a, **kw):
        raise OSError("disk full")
    monkeypatch.setattr(sellers, "open", full, raising=False)
    def buy(m, want):
        return m.clips([(k,w,2) for k,w in want], {1:(b"x","image/png")})
    P._rounds("clip", [1], [m], buy, lambda *_: "turn", None, m.ep, {"looked":0}, gone={})
    booked, counted = C.month_spend(), P._count(m.ep)["spent"]
    assert 0 < booked <= counted+.01, f"booked={booked:.2f}, counted={counted:.2f}"
