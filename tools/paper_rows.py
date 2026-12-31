"""The desk's own tool: a long film's script as the rows of tab Stories that storyshort.paper_of reads. See docs/CURRENT/SYSTEM.md."""
# python tools/paper_rows.py <kind> <id> <file.json> [voice.json, for comicown: its real clock] (kind handfilm: the record of a film put up by hand, whatifs/handfilm.py) writes <file.json>.rows.json beside it; nothing of the script is printed but a text that is too long for the loader, and then no rows are written.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from whatifs import setplan as SPL, storyshort as ST

def too_long(kind, raw, clock=None):
    """What of this paper the pipeline would not take: every text longer than it keeps, with the words that would fall off, or why it cannot be read. [] = nothing. For the desk's own screen: it shows words of the script."""
    if kind == "handfilm":
        from whatifs import handfilm as HF
        return HF.faults(raw)
    if kind == "comicown":      # a long comic film's paper: its own road reads it (comicfilm.own_paper)
        from whatifs import comicfilm as CF
        try: return [f"{part}: {f}" for part, f in CF.own_faults(CF.own_paper(raw), clock)]
        except ValueError as e: return [f"it cannot be read: {e}"]
    try: cut = ST.whole(lambda: (SPL.read if kind == "alone" else ST.read)(json.loads(json.dumps(raw))))[1]
    except ST.Unread as e: return [f"it cannot be read: {e}"]
    return [f"{x['long']} letters, {x['most']} are kept: '{x['says']}...' would lose '{x['lost']}'" for x in cut]

def paper_rows(kind, id_, text, most=45000):
    """The rows that hold this text, each short enough for a cell."""
    n = -(-len(text) // most); return [{"kind": kind, "id": id_, "note": f"part {i + 1} of {n}, {len(text)} characters in all, sum {ST._sum(text)}", "json": text[i * most:(i + 1) * most]} for i in range(n)]

if __name__ == "__main__":
    kind, id_, path = sys.argv[1:4]
    with open(path, encoding="utf-8") as f: raw = json.load(f)
    clock = json.load(open(sys.argv[4], encoding="utf-8"))["clock"] if len(sys.argv) > 4 else None
    if bad := too_long(kind, raw, clock): sys.exit("NO ROWS WRITTEN:\n" + "\n".join(bad))
    rows = paper_rows(kind, id_, json.dumps(raw, ensure_ascii=True, separators=(",", ":")))
    with open(path + ".rows.json", "w", encoding="utf-8", newline="\n") as f: json.dump(rows, f, indent=1)
    print(len(rows), "rows")
