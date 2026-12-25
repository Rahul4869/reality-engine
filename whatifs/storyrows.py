"""A text of ours that may not lie in the public repository: it stands in his own Sheet, on tab Stories, in one row or in parts, and is read whole or not at all. See docs/CURRENT/SYSTEM.md."""
# 25 Dec 2026. The repository is public and Drive shows the pipeline only the files it made itself (core.DRIVE_SCOPES: drive.file), so the desk puts such a text into the Sheet: kind "proof" = a story that is filmed once by hand
# (storyshort.proof), kind "alone" = the text of a film that stands alone. Columns: ts, kind, id, note, json; the others stay empty. A cell takes 50,000 characters, so a longer text is several rows with the same id: the text of part k in
# json, and in note "part k of n, so many characters, sum <the first 12 signs of its sha256>". The sum tells a cell that was cut, or a sign that was typed wrong, before anything is paid.
# No road picks these rows: every one asks for its own kind. (storyproof's rows, "<a story>|proof", say how a film was made: another id, never read here.) No line of the log carries such a text (core.quiet).
#   python -m whatifs.storyrows proof snore story.json rows.csv      writes the rows, for the desk to put into the Sheet
from __future__ import annotations
import csv, hashlib, json, re, sys
from whatifs.core import TABS, iso, quiet, store

TAB, KINDS = "Stories", ("proof", "alone")
PART = 45000                    # characters of one cell: under the Sheet's 50,000 and under the 49,000 at which core._cell cuts
NOTE = re.compile(r"part (\d+) of (\d+), (\d+) characters, sum ([0-9a-f]{12})")

class Unread(RuntimeError):
    """The text is not there, or not whole: why, in one plain line that holds no word of it."""

def _sum(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()[:12]

def names(kind):
    """The ids of the texts of this kind."""
    return {str(r["id"]) for r in store().rows(TAB) if r.get("kind") == kind and r.get("id") and "|" not in str(r["id"])}

def text(kind, name):
    """The whole text, its parts joined in their order. Raises Unread when one is missing, there twice, cut or changed."""
    if kind not in KINDS: raise Unread(f"there is no kind of text '{kind}'")
    mine = [r for r in store().rows(TAB) if r.get("kind") == kind and str(r.get("id")) == name]; quiet([str(r.get("json") or "") for r in mine]); got, of = {}, set()
    if not mine: raise Unread(f"tab {TAB} holds no row of kind {kind} with the id '{name}'")
    for r in mine:
        m = NOTE.fullmatch(str(r.get("note") or "").strip()); s = str(r.get("json") or "")
        if not m: raise Unread(f"a row of '{name}' does not say in its note which part it is (part 1 of 1, ... characters, sum ...)")
        k, n, long = (int(x) for x in m.groups()[:3]); of.add(n)
        if k in got: raise Unread(f"part {k} of '{name}' is there twice")
        if len(s) != long or _sum(s) != m.group(4): raise Unread(f"part {k} of '{name}' is cut or was changed: {len(s)} characters, {long} are named")
        got[k] = s
    if len(of) != 1: raise Unread(f"the rows of '{name}' name different numbers of parts: {', '.join(str(n) for n in sorted(of))}")
    if lack := sorted(set(range(1, max(of) + 1)) ^ set(got)): raise Unread(f"part {lack[0]} of '{name}' is missing" if lack[0] not in got else f"'{name}' has a part {lack[0]}, of {max(of)}")
    whole = "".join(got[k] for k in sorted(got)); quiet(whole); return whole      # whole: the words over a joint too

def load(kind, name):
    """The text as the object its JSON says."""
    try: return json.loads(text(kind, name))
    except ValueError: raise Unread(f"the text of '{name}' is no whole JSON") from None

def split(kind, name, whole, ts=""):
    """The rows that carry this text."""
    parts, left = [], str(whole)
    while len(left) > PART:
        at = next((i for i in range(PART, PART // 2, -1) if left[i].isalpha() and not left[i - 1].isspace()), PART)      # a cell never begins with a sign a table reads as a sum, nor ends in a blank
        parts.append(left[:at]); left = left[at:]
    parts.append(left)
    return [{c: {"ts": ts or iso(), "kind": kind, "id": name, "note": f"part {k} of {len(parts)}, {len(s)} characters, sum {_sum(s)}", "json": s}.get(c, "") for c in TABS[TAB]} for k, s in enumerate(parts, 1)]

def main(argv):
    if len(argv) != 4 or argv[0] not in KINDS: raise SystemExit(f"python -m whatifs.storyrows {' | '.join(KINDS)} <id> <the text, .json or .txt> <rows.csv>")
    kind, name, src, out = argv
    with open(src, encoding="utf-8") as f: whole = f.read()
    if src.endswith(".json"): whole = json.dumps(json.loads(whole), separators=(",", ":"))
    rows = split(kind, name, whole)
    with open(out, "w", encoding="utf-8", newline="") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(TABS[TAB]); w.writerows([[r[c] for c in TABS[TAB]] for r in rows])
    print(f"{len(rows)} row{'s' if len(rows) != 1 else ''} of {len(whole)} characters")

if __name__ == "__main__": main(sys.argv[1:])
