"""The desk's own tool: a long film's script as the rows of tab Stories that storyshort.paper_of reads. See docs/CURRENT/SYSTEM.md."""
# python tools/paper_rows.py <kind> <id> <file.json> writes <file.json>.rows.json beside it; nothing of the script is printed.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from whatifs import storyshort as ST

def paper_rows(kind, id_, text, most=45000):
    """The rows that hold this text, each short enough for a cell."""
    n = -(-len(text) // most); return [{"kind": kind, "id": id_, "note": f"part {i + 1} of {n}, {len(text)} characters in all, sum {ST._sum(text)}", "json": text[i * most:(i + 1) * most]} for i in range(n)]

if __name__ == "__main__":
    kind, id_, path = sys.argv[1:4]
    with open(path, encoding="utf-8") as f: rows = paper_rows(kind, id_, json.dumps(json.load(f), ensure_ascii=True, separators=(",", ":")))
    with open(path + ".rows.json", "w", encoding="utf-8", newline="\n") as f: json.dump(rows, f, indent=1)
    print(len(rows), "rows")
