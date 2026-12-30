import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.getcwd())
from whatifs import ownscene as OW

def load(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if isinstance(d, list):
        return d, [], {}, {}
    return d.get("rows") or [], d.get("lines") or [], d.get("clock") or {}, d.get("paper") or d

def briefs(rows_path, outdir):
    rows, lines, clock, paper = load(rows_path)
    moments = OW.pick(rows, lines, clock, paper)
    os.makedirs(outdir, exist_ok=True)
    if not moments:
        print("no moment was picked: nothing to brief")
        return 0
    system = None
    for m in moments:
        place = rows[m["rows"][0]].get("set") or rows[m["rows"][0]].get("place") or "kitchen"
        system, user = OW.brief(m, rows, lines, clock, place)
        with open(os.path.join(outdir, f"{m['name']}.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(user)
        print(f"{m['name']}: rows {m['rows']} ({m['sec']:.2f} s) must: {m['must']}")
    with open(os.path.join(outdir, "system.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(system or "")
    print(f"wrote system.txt and {len(moments)} brief(s) to {outdir}")
    return 0

def answer_for(answerdir, name):
    for fn in (f"{name}.js", f"own_{name}.js", f"{name}.txt"):
        p = os.path.join(answerdir, fn)
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                return f.read()
    return None

def stills_jpg(film, moments, rows, lines, clock, jpg):
    spans, _words = OW._spans(rows, lines, clock)
    times = []
    for m in moments:
        a = spans[m["rows"][0]][0]
        b = spans[m["rows"][-1]][1]
        hit = (m.get("hit") or 0.0)
        for t in (a + hit, (a + b) / 2, max(a, b - 0.24)):
            times.append(round(min(max(t, 0.0), max(b - 0.04, 0.0)), 3))
    if not times:
        return False
    tmp = tempfile.mkdtemp(prefix="ownstills_")
    try:
        for i, t in enumerate(times):
            r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", film, "-frames:v", "1",
                                "-vf", "scale=480:270", os.path.join(tmp, f"f{i:02d}.jpg")], capture_output=True, text=True, timeout=120)
            if r.returncode or not os.path.isfile(os.path.join(tmp, f"f{i:02d}.jpg")):
                print(f"still at {t:.2f} s failed: {(r.stderr or '').strip()[-300:]}")
                return False
        cols, nrows = 3, len(times) // 3
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(tmp, "f%02d.jpg"),
                            "-filter_complex", f"tile={cols}x{nrows}:padding=4:margin=4", "-frames:v", "1", jpg],
                           capture_output=True, text=True, timeout=120)
        if r.returncode:
            print(f"the stills sheet failed: {(r.stderr or '').strip()[-300:]}")
            return False
        print(f"wrote {jpg} ({len(times)} stills, {nrows} moment(s) x 3)")
        return True
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)

def draw(rows_path, answerdir, film):
    rows, lines, clock, paper = load(rows_path)
    moments = OW.pick(rows, lines, clock, paper)
    print(f"picked {len(moments)} moment(s): " + ", ".join(f"{m['name']} rows {m['rows']}" for m in moments))
    laid, out_rows = {}, [dict(r) if isinstance(r, dict) else r for r in rows]
    for m in moments:
        raw = answer_for(answerdir, m["name"])
        if raw is None:
            print(f"{m['name']}: no answer file in {answerdir}, the plain row stays")
            continue
        js = OW.clean(raw)
        reason = OW.guard(js)
        if reason:
            print(f"{m['name']}: guard: {reason}")
            continue
        tp = OW._try_paper(m, out_rows, lines, clock)
        faults = OW.try_out(js, m, tp)
        for f in faults:
            print(f"{m['name']}: {f}")
        if faults:
            print(f"{m['name']}: stays plain")
            continue
        laid[m["name"]] = js
        for g in m["rows"]:
            out_rows[g] = dict(out_rows[g], own=m["name"])
        print(f"{m['name']}: good, laid as own_{m['name']}.js")
    os.makedirs(os.path.dirname(os.path.abspath(film)), exist_ok=True)
    notes = []
    try:
        OW.lay(laid, OW.STAGE)
        from whatifs import comicstage as CG
        CG.film(out_rows, [], dict(clock, said=lines), film, notes=notes)
    finally:
        OW.clear(OW.STAGE)
    for n in notes:
        print(f"note: {n}")
    print(f"drew {film}")
    jpg = os.path.splitext(film)[0] + ".jpg"
    stills_jpg(film, moments, rows, lines, clock, jpg)
    return 0

def main(argv):
    if len(argv) == 4 and argv[1] == "briefs":
        return briefs(argv[2], argv[3])
    if len(argv) == 5 and argv[1] == "draw":
        return draw(argv[2], argv[3], argv[4])
    print("usage: python gt/own_try.py briefs ROWS.json OUTDIR")
    print("       python gt/own_try.py draw ROWS.json ANSWERDIR out/own.mp4")
    return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv))
