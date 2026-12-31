"""Pilot Shorts' measurement: `measure` scores the rows of tab Pilots that were posted before; no pilot Short is made any more. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
from whatifs.core import S, log, store, now_utc, parse_iso, scrub

def measure(now=None):
    """After PILOT_MEASURE_HOURS: engaged views -> a bonus (0..PILOT_MAX_BONUS) added to the premise's bench score. Never raises."""
    from whatifs import publish as PUB
    import statistics
    now = now or now_utc(); st = store(); done = 0
    rows = st.rows("Pilots")
    vals = [float(r["views"]) for r in rows if str(r.get("views", "")).strip() not in ("",)]
    for r in rows:
        t = parse_iso(r.get("ts"))
        if not r.get("yt_id") or str(r.get("views", "")).strip() or not t or (now - t).total_seconds() < S("PILOT_MEASURE_HOURS", float) * 3600: continue
        try:
            v = PUB.yt_engaged_views(r["yt_id"], t.strftime("%Y-%m-%d"))
            if v is None: v = PUB.yt_views(r["yt_id"])
            if v is None: continue
            med = statistics.median(vals) if len(vals) >= 3 else None
            bonus = round(min(S("PILOT_MAX_BONUS", float), max(-S("PILOT_MAX_BONUS", float), ((v / med) - 1.0) * S("PILOT_MAX_BONUS", float))) if med else 0.0, 2)
            st.update("Pilots", "id", r["id"], {"views": int(v), "bonus": bonus}); vals.append(float(v)); done += 1
            if bonus:
                for b in st.rows("Premise_Bench"):
                    if b.get("bench_id") == r.get("bench_id"):
                        try: st.update("Premise_Bench", "bench_id", b["bench_id"], {"combined": round(float(b.get("combined") or 0) + bonus, 2)})
                        except Exception: pass
        except Exception as x: log(f"pilot measure skipped: {scrub(x)[:80]}", "WARN")
    return done
