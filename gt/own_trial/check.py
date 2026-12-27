"""Guard + try_out on the answers, as own_try.draw does; writes the mend prompt of every faulty one. Usage: check.py ROWS ANSWERDIR OUTDIR"""
import json, os, sys
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.join(os.getcwd(), "gt"))
from whatifs import ownscene as OW
import own_try as T


def check(rows_path, answerdir):
    rows, lines, clock, paper = T.load(rows_path)
    moments = OW.pick(rows, lines, clock, paper)
    out_rows = [dict(r) if isinstance(r, dict) else r for r in rows]
    result = []
    for m in moments:
        raw = T.answer_for(answerdir, m["name"])
        if raw is None:
            result.append((m, None, ["no answer file"]))
            continue
        js = OW.clean(raw)
        reason = OW.guard(js)
        faults = [reason] if reason else OW.try_out(js, m, OW._try_paper(m, out_rows, lines, clock))
        result.append((m, js, faults))
        if not faults:
            for g in m["rows"]:
                out_rows[g] = dict(out_rows[g], own=m["name"])
    return rows, lines, clock, result


def main(rows_path, answerdir, outdir):
    rows, lines, clock, result = check(rows_path, answerdir)
    os.makedirs(outdir, exist_ok=True)
    for m, js, faults in result:
        name = m["name"]
        if not faults:
            print(f"{name}: PASS")
            continue
        for f in faults:
            print(f"{name}: FAULT {f}")
        place = rows[m["rows"][0]].get("set") or rows[m["rows"][0]].get("place") or "kitchen"
        system, user = OW.brief(m, rows, lines, clock, place)
        mend = (user + "\nYOUR LAST FILE\n" + (js or "") + "\nTHE FAULTS IN IT (fix every one, keep what is good)\n" +
                "\n".join(f"- {f}" for f in faults) + "\nGive the whole corrected file only, with the same imports.\n")
        with open(os.path.join(outdir, f"mend_{name}.txt"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(mend)


if __name__ == "__main__":
    main(*sys.argv[1:4])
