"""THE MIX (2 January 2027, his 1986): what each story is made of, chosen before its first line beside our last films, and its reels planned with it. See docs/CURRENT/SYSTEM.md."""
# No template: the one call that writes the story (telling.tell) is shown the mix of our last films and answers its own, and names the stretches that stand alone as Shorts. Everybody after it reads the mix in an order
# that goes out anyway. No call, judge, tab or money stop is added, and no answer, or a broken one, stops a story.
from __future__ import annotations
import re
from whatifs.core import S, log, scrub

LAST, TOLD, NEW_EVERY, MADE_MOST = 8, 5, 5, 20      # so many of our last films are shown, the newest so many with who told them, their first and their last sentence; every fifth film tries a mix we never made; so many mixes made already are named to it
FIELDS = ("feeling", "truth", "used", "humour", "ends", "differs")
LETTERS = {"feeling": 40, "humour": 4}; LONGEST = 120      # of one field
HUMOUR, ENDS = ("none", "dry", "warm"), ("deed", "turn", "question")
REELS_MOST, ANCHOR = 4, 5      # reels of a film; so many words in a row say where a stretch begins and ends
REEL_S = (28, 38)              # asked inside scenecut.PIECE_S with room for its spoken closing line (reelclose), so that the voice's own pace keeps it there

ASK = """
BEFORE THE FIRST LINE choose this story's own mix: what THIS story needs, no template. It stands in "mix". "none" is a full answer: entertainment comes first; no lesson is wanted, and none is ever said.
When the story is told, name in "reels" three or four stretches of it, each %d to %d words as you told them, each a whole small story by itself, none of them with the film's own end. Its first sentence does not begin with And, But, So, Then, Because, Which, Or, Also, Too, Still or Anyway, and the sentence before it is no question; its last sentence is no question and does not trail off. "close" is one new line that closes that small story where it stands alone: its punchline or its last picture, never a moral, never a word about the film."""
MIX_FIELD = ('"mix": {"feeling": "the first feeling the viewer has, one to three words", "truth": "one truth a deed shows and nobody ever speaks, or none", "used": "one true thing of the real world that the HERO USES, or none", '
             '"humour": "none, dry or warm", "ends": "a deed, a turn or a question: which", "differs": "what differs from our last two films"}, ')
REELS_FIELD = ', "reels": [{"first": "its first sentence, copied exactly", "last": "its last sentence, copied exactly", "story": "the small story in one sentence", "close": "its one closing line", "end_kind": "laugh, shock or reversal"}]'
TELLING = '"telling": "the whole story as one text"'


def on(): return S("MIX_ON", bool)
def _one(v, n=LONGEST):
    s = " ".join(str(v if isinstance(v, (str, int, float)) else "").split()); return s if len(s) <= n else s[:n + 1].rsplit(" ", 1)[0][:n]
def _words(t): return re.findall(r"[a-z0-9]+", re.sub("['\u2019]", "", str(t or "").lower()))
def _some(v): return "" if str(v or "").strip(" .").lower() in ("", "none", "null", "no") else str(v)


# ------------------------------------------------------------------ what the writer is asked and shown
def asked(order):
    """The telling's order with the two fields; off = the order letter for letter."""
    if not on() or TELLING not in order: return order
    from whatifs import comicwrite as CW
    head, _, tail = order.replace(TELLING, MIX_FIELD + TELLING + REELS_FIELD, 1).partition("Answer ONLY with this JSON:")
    return head.rstrip("\n") + ASK % tuple(round(s * CW.WPS / 5) * 5 for s in REEL_S) + "\nAnswer ONLY with this JSON:" + tail


def number(ep):
    """This film's place among all our papers, from 0: it says by code, the same at every visit, whose turn it is."""
    from whatifs import comicfilm as CF
    ids = [str(r.get("id")) for r, _d in CF.papers()]; return ids.index(str(ep)) if str(ep) in ids else len(ids)


def _tales(films):
    """{id: who told it, its first and its last sentence} of films; an older one's last sentence comes from its idea's row, where that holds the story."""
    from whatifs import comicidea as CI, telling as TL
    ideas = {str(r.get("id")): d.get("told") for r, d in CI.newest(CI.IDEA) if d.get("told")} if any(not d.get("ended") and d.get("idea") for _i, d in films) else {}; out = {}
    for i, d in films:
        ended = d.get("ended") or (TL._sentences(str(ideas.get(str(d.get("idea") or "")) or "")) or [""])[-1]; cut = lambda t: TL._cut(" ".join(str(t).split()), TL.OPENED_MOST)
        out[i] = (f" Told by {d['teller']}." if d.get("teller") else "") + (f' It began: "{cut(d["opened"])}"' if d.get("opened") else "") + (f' It ended: "{cut(ended)}"' if ended else "")
    return out


def _three(d):
    """(first feeling, opening, ending) of a paper's row; "" where nobody wrote it down."""
    m, plan = d.get("mix") if isinstance(d.get("mix"), dict) else {}, d.get("plan") if isinstance(d.get("plan"), dict) else {}
    return str(m.get("feeling") or ""), str(plan.get("opening") or ""), str(m.get("ends") or plan.get("ending") or "")


def told(m): return " | ".join(str(m.get(k) or "none") for k in FIELDS[:5])
def _short(m): return "/".join((str(m.get("feeling") or "").lower(), str(m.get("humour") or "none"), end_of(m) or "?"))
def end_of(m): return next((w for w in _words((m or {}).get("ends")) if w in ENDS), "")


def said(ep, idea=None):
    """What the writer hears before the first line, in one block: who told the newest five films, how they began and ended (also while the mix is off); our last films' mixes, each with what viewers did where it is known, the three that may not all come again, and every fifth film's own order. Never raises, never pays."""
    try:
        from whatifs import longlearn as LL, telling as TL
        films = [(i, d) for i, d in TL.filmed(ep) if d.get("opened") or isinstance(d.get("mix"), dict)]; seen = LL.mix_numbers() if on() else {}; rows = []; tales = _tales(films[:TOLD])
        if not on(): return "HOW OUR NEWEST FILMS WERE TOLD, the newest first. This one has another teller, another first and another last sentence than each of them:\n" + "\n".join(f"- {TL._cut(TL.short(d.get('title')), 50)}:{tales[i]}" for i, d in films[:TOLD] if tales[i]) if any(tales.values()) else ""
        for fid, d in films[:LAST]:
            feel, opens, ends = _three(d)
            rows.append(f"- {TL._cut(TL.short(d.get('title')), 50)}: " + (told(d["mix"]) if isinstance(d.get("mix"), dict) else "its mix was not written down" + (f", it ended on a {ends}" if ends else ""))
                        + (f"; it opened on a {opens}" if opens else "") + (f". VIEWERS: {seen[fid]}" if fid in seen else "") + ("." + t if (t := tales.get(fid)) else ""))
        out = ["THE MIX OF OUR LAST FILMS, the newest first (first feeling | truth shown | true thing used | humour | how it ended). This one has another teller, another first and another last sentence than each of the newest:\n" + "\n".join(rows)] if rows else []
        if two := ["(" + ", ".join(x or "not known" for x in _three(d)) + ")" for _i, d in films[:2] if any(_three(d))]:
            own = str((idea or {}).get("opening") or "")
            out.append("FIRST FEELING, OPENING AND ENDING: never all three the same as in one of the last two films: " + " ".join(two) + "." + (f" This one opens on a {own}." if own else ""))
        if number(ep) % NEW_EVERY == NEW_EVERY - 1:
            made = list(dict.fromkeys(_short(d["mix"]) for _i, d in films if isinstance(d.get("mix"), dict)))[:MADE_MOST]
            out.append("THIS FILM TRIES A MIX WE NEVER MADE" + (" (first feeling/humour/ending made already: " + "; ".join(made) + ")." if made else "."))
        return "\n".join(out)
    except Exception as e: log(f"the mix: our last films' mixes were not read ({scrub(e)[:80]}): the story is told without them", "WARN", ep); return ""


# ------------------------------------------------------------------ what the writer answered
def _read_mix(m):
    if isinstance(m, str) and m.count("|") >= 4: m = dict(zip(FIELDS, m.split("|")))
    if not isinstance(m, dict): return {}
    got = {k: _one(m.get(k), LETTERS.get(k, LONGEST)) for k in FIELDS}; h = [w for w in _words(m.get("humour")) if w in HUMOUR]
    got.update(humour=h[0] if h else "none", truth=_some(got["truth"]) or "none", used=_some(got["used"]) or "none")
    return got if _some(got["feeling"]) and got["ends"] else {}


def _read_reels(rows):
    out = []
    for x in rows if isinstance(rows, list) else []:
        if not isinstance(x, dict): continue
        got = {k: _one(x.get(k), 400 if k in ("first", "last") else 160) for k in ("first", "last", "story", "close", "end_kind")}; got["end_kind"] = next((w for w in _words(got["end_kind"]) if w in ("laugh", "shock", "reversal")), "")
        if all(got[k] for k in ("first", "last", "story", "close")): out.append(got)
    return out[:REELS_MOST]


def read(d):
    """{"mix", "reels"} of the writer's answer, each empty where it is missing or cannot be read: one log line, and the story goes on. Never raises."""
    who = {"teller": t} if (t := _some(_one(d.get("teller"), 60))) else {}
    if not on(): return who
    try: got = {"mix": _read_mix(d.get("mix")), "reels": _read_reels(d.get("reels"))}
    except Exception: got = {"mix": {}, "reels": []}
    if gone := [k for k in got if not got[k]]: log(f"the mix: the writer gave no readable {' and no '.join(gone)}: the story goes on without", "INFO")
    return {**got, **who}


def keep(book, purse, key, find):
    """One telling and, beside it in the Book, its mix. find(box) tells the story and lays what it read of the two fields into the box; off = the teller alone."""
    box = {}; text = book.get(key, purse, lambda: find(box))
    if text and box: book.get(f"mix_{key}", purse, lambda: box)
    return text


def _find(words, said_, back=False, start=0):
    """Where a copied sentence stands in a run of words: the place of its first word, or of its last one (back); None = it does not."""
    w = _words(said_); w = w[-ANCHOR:] if back else w[:ANCHOR]
    at = next((i for i in range(start, len(words) - len(w) + 1) if words[i:i + len(w)] == w), None) if w else None
    return at if at is None or not back else at + len(w) - 1


def on_paper(book, text, ep):
    """{"mix", "reels"} for the film's paper: of the telling whose reels stand in the story as it is now; {} = off, or the story came without them."""
    words = _words(text); boxes = [book.get(f"mix_{k}", None, None) for k in ("telling", "telling_again", "telling_long", "telling_short", "same_telling") if book.has(f"mix_{k}")]
    if not boxes: return {}
    got = max(reversed(boxes), key=lambda b: sum(_find(words, r["first"]) is not None and _find(words, r["last"], True) is not None for r in b.get("reels") or ()))
    who = {"teller": got["teller"]} if got.get("teller") else {}
    if not on(): return who
    return {**who, **({"mix": dict(got["mix"], n=number(ep))} if got.get("mix") else {}), **({"reels": got["reels"]} if got.get("reels") else {})}


# ------------------------------------------------------------------ who comes after reads it, in an order that goes out anyway
def of(paper):
    m = paper.get("mix") if isinstance(paper, dict) else None; return m if isinstance(m, dict) and m.get("feeling") and on() else {}
def feeling(paper): return f"the film's first feeling is {m['feeling']}" if (m := of(paper)) else ""      # the painter's light, the acting, the music
def front(paper): return f"THE FILM'S FIRST FEELING: {m['feeling']}; its humour: {m['humour']}." if (m := of(paper)) else ""      # cover and title: never how it ends
def music(paper): return f"ITS FIRST FEELING: {m['feeling']}. ITS HUMOUR: {m['humour']}. IT ENDS ON: {m['ends']}.\n" if (m := of(paper)) else ""
def note(paper):
    """For whoever divides, directs and stages the film."""
    if not (m := of(paper)): return ""
    return f"THE MIX OF THIS FILM: first feeling: {m['feeling']}; humour: {m['humour']}; it ends on: {m['ends']}" + (f"; shown by a deed, never spoken: {t}" if (t := _some(m["truth"])) else "") + "."
def voice(paper): return {"humour": m["humour"]} if (m := of(paper)).get("humour") in ("dry", "warm") else {}      # the colour of the narrator's light passages (breath.head)


# ------------------------------------------------------------------ the planned reels, before the film's Shorts are chosen
def turn(paper):
    """Half and half until numbers decide: the Shorts of every second film are cut from its planned reels, the others' as today."""
    m = paper.get("mix") if isinstance(paper, dict) else None; n = m.get("n") if isinstance(m, dict) else None
    return on() and isinstance(n, int) and n % 2 == 0


def marks(script, voice_):
    """The film's planned reels as little stories (scenecut.mark_faults judges them), where it is this film's turn; [] = its Shorts are chosen as today."""
    paper = script.get("paper") if isinstance(script.get("paper"), dict) else {}
    if not turn(paper) or not paper.get("reels"): return []
    from whatifs import scenecut as SC
    at, words, line = SC.times(voice_), [], []
    for k, l in enumerate(script.get("lines") or []):
        if k in at: w = _words(l.get("say")); words += w; line += [k] * len(w)
    out, kinds = [], {}
    for r in paper["reels"]:
        a = _find(words, r["first"]); b = _find(words, r["last"], True, a) if a is not None else None
        if b is None: continue
        out.append(dict({k: r["story"] for k in SC.MARK_KEYS}, first=line[a], last=line[b], ends=r["close"], end_kind=r["end_kind"] or "reversal")); kinds[line[a], line[b]] = r
    kept, refused = SC.lawful_marks(script, voice_, out)
    log(f"the mix: {len(kept)} of {len(paper['reels'])} planned reels can be cut" + (f" ({'; '.join(why[0] for _m, why in refused)[:200]})" if refused else "") + ("" if kept else ": the film's Shorts are chosen as today"))
    return [dict(m, by="reel", end_kind=kinds[m["first"], m["last"]]["end_kind"], close=kinds[m["first"], m["last"]]["close"]) for m in kept]
