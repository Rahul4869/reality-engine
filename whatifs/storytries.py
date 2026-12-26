"""The first-try book of the story road: what each order of a film came home with at its first try; what failed at the first try in several films puts its own sentence into every later order, until it stops helping. See docs/CURRENT/SYSTEM.md."""
# RIGHT ON THE FIRST TRY, row 4 (24 Dec 2026). One row a film on tab Stories (kind "tries"): {"picture": [ordered, right at the first try, {kind of fault: orders}], "clip", "voice", "says": the sentences its orders heard}. Whether a sentence
# is on is worked out from those rows alone: nothing else is kept, and a row that cannot be read is no film.
import datetime as dt
import json
import re

from whatifs.core import iso, log, now_utc, parse_iso, scrub, store
from whatifs import storyshort as ST

KIND = "tries"
KEEP, FILMS, HELP = 10, 3, 5          # the films looked back at; so many of them make a kind a habit of the maker, never a chance; so many films a sentence is tried before it is measured
_HAND, _LIMB = "Every hand is simple, whole and at rest, one thumb and four fingers close together.", "Every body has its two arms and two legs apart from each other, each joined where it belongs."
_FACE, _WHO = "Every face is turned to the light, whole and clean, both eyes at one height.", "Exactly the people named here are in it, each one time, and nobody else."
SAYS = {"picture": {"hand": _HAND, "finger": _HAND, "arm": _LIMB, "leg": _LIMB, "ear": _FACE, "face": _FACE, "double": _WHO, "extra_person": _WHO, "missing_person": "Everybody named here is large and seen at once.",
                    "not_the_same": "Each face, hair and piece of clothing is taken over from the reference picture unchanged.", "scene": "What the first sentence says stands large in the middle and is understood at one look.",
                    "text": "Every wall, page and screen is plain, without a letter or a number.", "melted": "Things stand a little apart, each with its own clear edge."},
        "clip": {"hand": "The hands move slowly and keep their shape to the end.", "finger": "The hands move slowly and keep their shape to the end.", "arm": "Arms and legs keep their number and their place to the end.", "leg": "Arms and legs keep their number and their place to the end.",
                 "face": "The face keeps its shape to the end.", "ear": "The face keeps its shape to the end.", "double": "Nobody comes in and nobody goes.", "extra_person": "Nobody comes in and nobody goes.", "missing_person": "Nobody comes in and nobody goes.",
                 "not_the_same": "Everybody looks the same from the first moment to the last.", "scene": "The movement is the one described here, and it ends as described.", "still": "The movement begins at once and is large.", "melted": "Every thing keeps its own shape while it moves."}}
_OF_PEOPLE = ("hand", "finger", "arm", "leg", "ear", "face", "double", "extra_person", "missing_person", "not_the_same")      # ... and is said only where people are ordered


def _films():
    out = []
    for r in ST.rows(KIND):
        try: x = json.loads(r["json"]); out.append(dict({w: (int(x[w][0]), int(x[w][1]), dict(x[w][2])) for w in ("picture", "clip", "voice")}, says=list(x["says"]), ts=str(r.get("ts") or "")))
        except (ValueError, TypeError, KeyError, IndexError): continue
    return out

def _share(films, what, kind): return sum(int(f[what][2].get(kind, 0)) for f in films) / max(1, sum(f[what][0] for f in films))

def says():
    """{"picture": [(kind, its sentence)], "clip": [...]}: what every order hears beside its own words now."""
    films = _films(); out = {}
    for what, some in SAYS.items():
        out[what] = []
        for kind, text in some.items():
            heard = [i for i, f in enumerate(films) if f"{what}|{kind}" in f["says"]]; with_ = [films[i] for i in heard]
            if with_: on = len(with_) < HELP or _share(with_[-KEEP:], what, kind) < _share(films[:heard[0]][-KEEP:], what, kind)
            else: on = sum(int(f[what][2].get(kind, 0)) > 0 for f in films[-KEEP:]) >= FILMS
            if on: out[what].append((kind, text))
    return out

def told(count):
    """What this film's orders hear, read once a film."""
    if "says" not in count:
        try: count["says"] = says()
        except Exception as e: log(f"the first-try book was not read ({scrub(e)[:120]}): the orders go out in their own words", "WARN"); count["says"] = {}
    return count["says"]

def with_(what, words, count, most):
    """An order's words with the sentences that belong to it; a sentence for which there is no room is left out."""
    people = re.search(r"two arms|reference picture|everybody|person", words)
    for text in dict.fromkeys(t for kind, t in told(count).get(what, ()) if people or kind not in _OF_PEOPLE):
        if len(words) + 1 + len(text) <= most: words = f"{words} {text}"
    return words

def room(what, count):
    """The letters its sentences take in an order; three of them at most are waited for."""
    return sum(len(t) + 1 for t in list(dict.fromkeys(t for _kind, t in told(count).get(what, ())))[:3])

def note(ep, v=None):
    """One film's orders, written down once: what each came home with at its FIRST try. Several files of one try are one order; one good one is enough. Never raises."""
    from whatifs import storypics as SP
    try:
        c = SP._count(ep); row = {"picture": [0, 0, {}], "clip": [0, 0, {}], "voice": [0, 0, {}]}; first = {}
        for t in c["tries"]: first.setdefault((t["what"], t["shot"]), []).append(t)
        for (what, _k), some in first.items():
            seen = [t for t in some if (t["by"], t["words"]) == (some[0]["by"], some[0]["words"]) and t["faults"] is not None]
            if not seen: continue      # nobody judged its first try (the eye did not answer): it says nothing, and the film keeps its line
            best = min(seen, key=lambda t: len(t["faults"])); r = row[what]; r[0] += 1; r[1] += not best["faults"]
            for kind in {f[0] for f in best["faults"]}: r[2][kind] = r[2].get(kind, 0) + 1
        s = ((v or {}).get("timeline") or {}).get("tts_stats") or {}; n = int(s.get("chunks") or 0); row["voice"][:2] = [n, max(0, n - int(s.get("line_by_line") or 0))]
        if not sum(row[w][0] for w in ("picture", "clip", "voice")) or any(r["id"] == f"{ep}|{KIND}" for r in ST.rows(KIND)): return
        row["says"] = [f"{what}|{kind}" for what, some in (c.get("says") or {}).items() for kind, _t in some]
        store().append(ST.TAB, [{"ts": iso(), "kind": KIND, "id": f"{ep}|{KIND}", "short_id": "", "note": "; ".join(f"{row[w][1]} of {row[w][0]} {w}s right at the first try" for w in ("picture", "clip", "voice") if row[w][0]), "json": json.dumps(row, separators=(",", ":"))}])
    except Exception as e: log(f"Short {ep}: what its orders came home with was not written down ({scrub(e)[:120]})", "WARN", ep)

def line(now=None):
    """The one line he sees of it; "" while no film of the last 30 days has a row."""
    since = (now or now_utc()) - dt.timedelta(days=30); films = [f for f in _films() if (parse_iso(f["ts"]) or since) > since]; n, ok = (sum(f[w][i] for f in films for w in ("picture", "clip", "voice")) for i in (0, 1))
    return f"Right at the first try, the last 30 days: of 10 ordered pictures, clips and voices {round(10 * ok / n)} were used as they first came." if n else ""
