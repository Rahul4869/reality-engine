import collections, json
from tests import test_livesim as T
def test_the_raised_page():
    w = T._lived("g", "--days", "14", "--seed", "2", "--trouble", "Google asks double", "--day", "2")
    bill, book = collections.Counter(), collections.Counter(); import datetime as dt
    for p in (w.get("bill") or w["world"].bill):
        if p["who"] == "google": bill[dt.datetime.fromtimestamp(p["t"], dt.timezone.utc).strftime("%m-%d")] += p["usd"]
    for r in T._rows(w, "Cost_Log"):
        if r.get("provider") == "google": book[str(r.get("ts"))[5:10]] += float(r.get("usd") or 0)
    told = [r["text"][:160] for r in T._rows(w, "Owner_Actions") if r.get("kind") == "scout_price"]; lst = next((r["value"] for r in T._rows(w, "Settings") if r["key"] == "PRICES_LISTED"), "")
    for d in sorted(set(bill) | set(book)): print("E   DAY", d, "billed", round(bill[d], 3), "booked", round(book[d], 3))
    print("E   TOLD", told); print("E   CELL", json.dumps(json.loads(lst or "{}").get("google"))[:250]); print("E   MONEY", [b["what"][:120] for b in T.kinds(w, "money")][:4]); print("E   KEYS", list(w)[:20])
    assert False
