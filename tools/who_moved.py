"""Who moved each second of a painted film, and where its viewers left - read only, no key needed for a script file, Rs 0. See docs/CURRENT/SYSTEM.md."""
# python tools/who_moved.py FILM_ID                     the list kept in the film's row of tab Specials (and its loss by mover once its day-7 curve is read)
# python tools/who_moved.py --script script.json --seconds 512.4    the list made from a film's own script.json (offline: no Sheet is read)
from __future__ import annotations
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def said(rows, loss=None):
    """The list in plain lines: from, to, scene, who moved it, how fast its clip plays; then the loss by mover."""
    from whatifs import whomoved as WM
    out = [f"{r['from']:7.2f} {r['to']:7.2f}  scene {r['scene']:>3}  {WM.called(r['by'])}" + (f", played at {r['speed']:.2f} of its speed" if r["speed"] < 1 else "")
           + (" (its own clip was refused)" if r.get("refused") else "") for r in rows]
    if loss:
        out.append(f"the film's middle loss: {loss['film']:.2f} of 100 viewers a second; {loss['slow']} of {loss['scenes']} scenes slower than {WM.SLOW:g}, {loss['neighbour']} told by a neighbour")
        out += [f"  {WM.called(m)}: {b['loss']:.2f} a second over {b['s']} s" + (f", {b['x']:.2f} times the film's middle" if b.get("x") is not None else "") for m, b in loss["by"].items()]
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    from whatifs import whomoved as WM
    if "--script" in argv:
        with open(argv[argv.index("--script") + 1], encoding="utf-8") as f: script = json.load(f)
        secs = float(argv[argv.index("--seconds") + 1]) if "--seconds" in argv else 0.0
        try: rows = WM.of_script(script, {"seconds": secs} if secs else None)
        except WM.Gap as e: print(f"NOT WHOLE: {e}"); return 1
        print("\n".join(said(rows))); return 0
    if not argv: print(__doc__); return 2
    row, k = WM.film_rows(argv[0])
    if row is None: print(f"no film {argv[0]} on tab Specials"); return 1
    if not k: print(f"film {argv[0]} keeps no list (made before K68, or not painted)"); return 1
    if k.get("error"): print(f"NOT WHOLE: {k['error']}"); return 1
    print("\n".join(said(WM.unpacked(k), k.get("loss")))); return 0


if __name__ == "__main__":
    sys.exit(main())
