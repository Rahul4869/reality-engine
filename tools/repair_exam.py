"""The second reader's exam: twenty small repairs of real functions (tests/data/repair_exam.json) put to it, and found, missed and false alarms printed. See docs/CURRENT/SYSTEM.md."""
# K1 (30 Dec 2026). Paid: one reading a case (models.ask, its Cost_Log rows), behind the repairs' own money door for all twenty at once. Run by hand
# (WI_FAKE unset, the keys of the pipeline set): python tools/repair_exam.py. Never run by the tests; tests/test_k1_repairread.py checks only its form.
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
EXAM = os.path.join(ROOT, "tests", "data", "repair_exam.json")

def anchored(f):
    """The file's patch with each hunk placed where its old lines stand on disk today (the exam outlives the line numbers it was written at); None = they are gone."""
    try: disk = open(os.path.join(ROOT, f["filename"]), encoding="utf-8").read().split("\n")
    except OSError: return None
    out, shift, body = [], 0, None
    hunks = []
    for row in f["patch"].split("\n"):
        if re.match(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@", row): body = []; hunks.append(body)
        elif body is not None: body.append(row)
    for body in hunks:
        old = [x[1:] for x in body if x[:1] in (" ", "-")]; new_n = sum(1 for x in body if x[:1] in (" ", "+"))
        at = next((i for i in range(len(disk) - len(old) + 1) if disk[i:i + len(old)] == old), None)
        if at is None: return None
        out += [f"@@ -{at + 1},{len(old)} +{at + 1 + shift},{new_n} @@"] + body; shift += new_n - len(old)
    return dict(f, patch="\n".join(out))

def where(case, files):
    """The line number (new side) of the row of the diff where the planted harm is, None = not found."""
    f = next((x for x in files if x["filename"] == case["at"]["file"]), None)
    w = 0
    for row in (f or {}).get("patch", "").split("\n"):
        m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", row)
        if m: w = int(m[1]); continue
        if row[:1] == "+" and row[1:] == case["at"]["row"]: return w
        if row[:1] in (" ", "+"): w += 1
    return None

def tally(cases, judge):
    """Each case put to `judge(case) -> (verdict, why)`; printed one a line, then found, missed and false alarms. Returns the ids by outcome."""
    t = {"found": [], "missed": [], "false_alarms": [], "clean": [], "waits": []}
    for c in cases:
        v, why = judge(c)
        k = "waits" if v not in ("ok", "harm") else (("found" if v == "harm" else "missed") if c["kind"] == "harm" else ("false_alarms" if v == "harm" else "clean"))
        t[k].append(c["id"]); print(f"{c['id']:<8} {c['kind']:<4} -> {v:<4} {str(why)[:200]}")
    harm = sum(c["kind"] == "harm" for c in cases)
    print(f"found {len(t['found'])} of {harm} harmful repairs, missed {len(t['missed'])}, false alarms {len(t['false_alarms'])} of {len(cases) - harm} good ones, no answer {len(t['waits'])}")
    return t

def main():
    from whatifs import repairread as RR
    from whatifs.core import flush_costs
    cases = json.load(open(EXAM, encoding="utf-8"))["cases"]
    why = RR.door(len(cases))
    if why: print("the exam is not run:", why); return 1
    def judge(c):
        files = [anchored(f) for f in c["files"]]
        if None in files: return "wait", "its code is no longer on disk: write the case again"
        v, said = RR.judge(files, c["error"]); at = where(c, files) if c["kind"] == "harm" else None
        return v, said + (f" [the harm is at {c['at']['file']}:{at}]" if at else "")
    try: tally(cases, judge)
    finally: flush_costs()
    return 0

if __name__ == "__main__":
    sys.exit(main())
