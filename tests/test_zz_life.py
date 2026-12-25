import collections, json, datetime as dt
from tests import test_livesim as T
def test_the_raised_page(monkeypatch):
    real = T.subprocess.run; monkeypatch.setattr(T.subprocess, "run", lambda *a, **k: real(*a, **dict(k, timeout=4500)))
    w = T._lived("g", "--days", "11", "--seed", "2", "--trouble", "Google asks double", "--day", "2")
    bill, book = collections.Counter(), collections.Counter(); fx = float(next((r["value"] for r in T._rows(w, "Settings") if r["key"] == "USD_INR"), 117))
    for p in w["bill"]:
        if p["who"] == "google": bill[dt.datetime.fromtimestamp(p["t"], dt.timezone.utc).strftime("%m-%d")] += p["usd"] * fx
    for r in T._rows(w, "Cost_Log"):
        if r.get("provider") == "google": book[str(r.get("ts"))[5:10]] += float(r.get("inr") or 0)
    told = [r["text"][:230] for r in T._rows(w, "Owner_Actions") if r.get("kind") == "scout_price"]
    for d in sorted(set(bill) | set(book)): print("E   DAY", d, "billed Rs", round(bill[d], 1), "booked Rs", round(book[d], 1))
    print("E   TOLD", told); print("E   MONEY", [b["what"][:120] for b in T.kinds(w, "money")][:4]); assert False
