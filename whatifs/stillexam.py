"""The still floor's own exam: may a film that stands still be held? Measured on public hits, flops and our trial Short, nothing paid, nothing kept. See docs/CURRENT/SYSTEM.md."""
# List 2, row 2 (23 Dec 2026, ruling 1). Started by hand alone (.github/workflows/still_exam.yml). Each public film is fetched, measured by the judge's OWN code (filmjudge.measures,
# still_time) and deleted before the next. The floor holds only when HITS_LEAST of the 33 hits and every film of `must` stand inside FILM_STILL_MAX and the trial Short does not.
# The three pace numbers are counted beside it (evidence `pace`); nothing switches them on.
import json, os, subprocess, sys, tempfile

from whatifs.core import S, log, scrub, store

SET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "still_set.json")
HITS_LEAST = 31                      # of the 33 hits: a film that was not read is not inside
TRIAL_FROM = "2026-12-18"            # the trial Short: the first film of the launch slate made after the rejected ones (filmjudge.FLOOR_TO) that has a master file


def load(): return json.load(open(SET_PATH, encoding="utf-8"))


def fetch(vid, folder):
    """One public film as a small file in `folder`. Raises when it cannot be had: the exam then counts it as not read."""
    p = os.path.join(folder, vid + ".mp4")
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "--no-playlist", "-f", "bv*[height<=1280][ext=mp4]/b[ext=mp4]", "-o", p, "https://www.youtube.com/watch?v=" + vid],
                       capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not os.path.isfile(p): raise RuntimeError(f"not fetched: {r.stderr.strip()[-120:]}")
    return p


def trial_row():
    rows = [r for r in store().rows("Specials") if r.get("kind") == "short" and str(r.get("slate") or "").strip() and str(r.get("made") or "")[:10] >= TRIAL_FROM and str(r.get("file") or "").startswith("drive:")]
    return min(rows, key=lambda r: str(r["made"])) if rows else None


def _read(get, name, script=""):
    """{still, pace} of one film, None when it could not be fetched or measured. The file is gone when this returns."""
    from whatifs import filmjudge as FJ
    with tempfile.TemporaryDirectory(prefix="still_exam_") as d:
        try: p = get(d); m = FJ.measures(p, script); return {"still": FJ.still_time(p), "pace": not [k for k in FJ.code_gates(m) if k in FJ.RECORD_ONLY]}
        except Exception as e: log(f"still exam: {name} was not read: {scrub(str(e))[:140]}", "WARN", public="still exam: a film was not read (which one is in the run log)"); return None


def verdict(js, got, trial, most):
    """(passed, why not). Pure: got = {id: {still, pace} or None}, trial = its still percent or None."""
    ok = lambda v: got.get(v) is not None and got[v]["still"] <= most
    n = sum(1 for v in js["hits"] if ok(v)); lost = sum(1 for v in js["hits"] if got.get(v) is None); bad = [v for v in js["must"] if not ok(v)]
    why = [f"{n} of {len(js['hits'])} hits stand inside {most:g}% (at least {HITS_LEAST})" + (f", {lost} not read" if lost else "")] * (n < HITS_LEAST) + ["not inside or not read, and they must be: " + ", ".join(bad)] * bool(bad)
    if trial is None: why.append("the trial Short was not read")
    elif trial <= most: why.append(f"the trial Short stands still {trial:g}% and passes")
    return not why, "; ".join(why)


def run():
    """The whole exam: ONE row on Feature_Ledger, pass or fail, with every number. No paid call. Returns the row."""
    from whatifs import filmjudge as FJ, publicdoor as PD, publish as P
    js, most, t = load(), S("FILM_STILL_MAX", float), trial_row()
    own = lambda fid, sid: lambda d: P.drive_download(fid, os.path.join(d, sid + ".mp4")) or os.path.join(d, sid + ".mp4")
    got = {v: _read(lambda d, v=v: fetch(v, d), v) for v in dict.fromkeys(js["hits"] + js["must"] + js["flops"])}
    trial = _read(own(t["file"][6:], str(t["id"])), "the trial Short", str(t.get("script") or "")) if t else None
    ours = {sid: _read(own(fid, sid), sid, script) for sid, fid, _yt, script in FJ._ours(store())}          # our rejected films: numbers beside it, no part of the verdict
    ok, why = verdict(js, got, trial and trial["still"], most); share = lambda ids: [sum(1 for v in ids if got.get(v) and got[v]["pace"]), len(ids)]
    PD._put(FJ.STILL_EP, FJ.STILL_EXAM, "pass" if ok else "fail", {"max": most, "why": why, "hits_in": sum(1 for v in js["hits"] if got.get(v) and got[v]["still"] <= most), "not_read": sum(1 for v in got.values() if v is None),
            "trial": trial and trial["still"], "pace": {"hits": share(js["hits"]), "flops": share(js["flops"])}, "ours": {k: v and v["still"] for k, v in ours.items()}, "still": {k: v and v["still"] for k, v in got.items()}})
    log(f"still exam: {'passed' if ok else 'not passed - ' + why}", "INFO" if ok else "WARN", public="still exam: " + ("passed" if ok else "not passed (why is in the ledger)"))
    return PD._rows(FJ.STILL_EP, FJ.STILL_EXAM)[-1]


if __name__ == "__main__":      # python -m whatifs.stillexam
    from whatifs.core import flush_costs, flush_log
    try: _row = run(); print("still exam:", _row["status"], json.loads(_row["evidence"])["why"] or "every bar is met")
    finally: flush_costs(); flush_log()
