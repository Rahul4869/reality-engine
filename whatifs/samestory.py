"""NO TWO FILMS RUN THE SAME WAY: how a story runs, read from its written plot, beside our last 120 films. See docs/CURRENT/SYSTEM.md."""
# The idea step already keeps the closed words (opening, engine, ending) apart over 2 to 3 films: comicidea.NOT_AGAIN, telling._unlike. This file adds what was missing: the WRITTEN plot (who
# stands against him, what he wants, where, what goes wrong, the turn, the price, the end) over the last LAST films. Code reads it; the plot step says it in one short field ("run") of its own answer.
from __future__ import annotations
import collections, json, re

from whatifs.core import S, log, now_utc, scrub

LAST, NEAR, READ_MOST = 120, 40, 20      # so many films a plot is set beside (at 20 to 25 a month half a year); field by field the last NEAR, an older one only as a story: its promise and its turn or end; so many old records are read from Drive at most
SHARE = 0.5                     # two sentences say the same from this word share on (storyshort._share, as storyshort.again)
ROW_MOST, THIRD_OF = 2, 12      # never a kind of story three times in a row, nor more than a third of the last twelve
FIELDS = ("against", "want", "place", "wrong", "turn", "price", "end", "kind", "opening")
SAID = {"against": "who stands against him", "want": "what he wants", "place": "where it plays", "wrong": "what goes wrong first", "turn": "the great turn",
        "price": "what it costs", "end": "how it ends", "kind": "the kind of story", "opening": "the form of its opening"}
EXACT = ("kind", "opening")     # closed words; the rest are sentences
SEVEN, SEVEN_MOST, SEVEN_SHARE = ("premise", "want", "turn", "end", "opening", "world", "colours"), 4, 0.34      # job 119: how a film looks from outside, beside how it runs: four of the seven the same = alike too; two texts are the same there when so many of the shorter one's telling words stand in the other
SAID.update(premise="its promise", world="its world", colours="its main colours")
ASK = ('\nAlso "run", how the film runs, at most 50 words in all, plain words and no names: {"against": "who stands against him", "place": "where most of it plays", '
       '"wrong": "what goes wrong first", "turn": "the great turn", "end": "how it ends"}.')
MEND_ASK = ASK + " Give it with every mend, written for the plot as mended."      # K96: the mend's order asks for it too, in its one answer
ANEW = "Keep the promise of the title; another place, another turn, another end than in {}."
WORDS = ("look", "look_no", "told_act1", "act1")      # the Book's keys of words already divided from a telling or written from a plot
KEPT = ("premise", "opening", "world", "colours")      # job 120: of SEVEN, what a new telling keeps (ANEW keeps the promise; the idea's world, colours and opening stay): a likeness in these alone is no reason to tell anew
ROW = "sameshape"               # the row of tab Stories that holds the shape of a film made before this file
SHAPE_LETTERS = 160


def on(): return S("SAME_STORY_ON", bool)


# ------------------------------------------------------------------ 1. how a film runs
def _plain(v): return " ".join(str(v or "").split())[:SHAPE_LETTERS]


def shape(x):
    """{field: words} of a script, a record, a plot or an idea; a field that is not there is "". Older records have no "run": the choice, the loss or bill, the last picture and the uses' places stand in."""
    x = x if isinstance(x, dict) else {}; d = {}
    for part in (x.get("plan"), x.get("paper"), x):
        if isinstance(part, dict): d.update({k: v for k, v in part.items() if v not in (None, "", [], {})})
    obj = lambda k: d[k] if isinstance(d.get(k), dict) else {}
    run = obj("run"); places = collections.Counter(_plain(u.get("place")) for u in d.get("uses") or [] if isinstance(u, dict) and u.get("place"))
    out = {"against": run.get("against"), "want": d.get("want"), "place": run.get("place") or (places.most_common(1)[0][0] if places else ""), "wrong": run.get("wrong"),
           "turn": run.get("turn") or obj("choice").get("instead"), "price": obj("gives_up").get("what") or d.get("bill"), "end": run.get("end") or d.get("last"),
           "kind": str(d.get("tell_kind") or "").upper(), "opening": str(d.get("opening") or "").lower()}
    out = {k: _plain(v) for k, v in out.items()}
    out["title"] = _plain(d.get("title"))
    out.update(premise=_plain(f"{d.get('title') or ''} {d.get('wish') or ''}"), world=_plain(d.get("world")).lower(), colours=_plain(d.get("palette")).lower())
    if d.get("sister") and d.get("hit"): out["sister_of"] = str(d["hit"])
    if d.get("goes_on"): out["part_of"] = str(d["goes_on"])
    return out


# ------------------------------------------------------------------ 2. beside the films before it
def same(a, b):
    """The fields in which two shapes say the same."""
    from whatifs import storyshort as SS
    return [f for f in FIELDS if a.get(f) and b.get(f) and (a[f] == b[f] if f in EXACT else SS._share(a[f], b[f]) >= SHARE)]


def seven(a, b):
    """The fields of SEVEN in which two films are the same (job 119)."""
    from whatifs import storyshort as SS
    def one(f):
        x, y = a.get(f), b.get(f)
        if not x or not y: return False
        if f in ("opening", "world", "colours"): return x == y
        p, q = SS.own(x), SS.own(y); return bool(p and q) and len(p & q) >= min(2, len(p), len(q)) and len(p & q) / min(len(p), len(q)) >= SEVEN_SHARE - 1e-9      # one word in common makes no two sentences the same
    return [f for f in SEVEN if one(f)]


def _tied(a, b, k): return bool(a.get(k) and a[k] == b.get("id") or b.get(k) and b[k] == a.get("id"))


def too_like(a, b):
    """The fields that make a alike b, [] = not alike. Alike = the ending and two more, or five in all, or four of SEVEN. A sister on purpose shares the wish and the power, never the ending and the place;
    a Part 2 goes on in its part 1's world: only its ending has to be another one."""
    got = same(a, b)
    if _tied(a, b, "sister_of"):
        if {"end", "place"} & set(got): return got
        got = [f for f in got if f not in ("want", "kind")]
    elif _tied(a, b, "part_of"): return got if "end" in got else []
    if "end" in got and len(got) >= 3 or len(got) >= 5: return got
    return near if not _tied(a, b, "sister_of") and len(near := seven(a, b)) >= SEVEN_MOST else []


def _name(s): return f"'{s.get('title') or s.get('id') or 'an earlier film'}'"


def kind_faults(me, last):
    k = me.get("kind"); out = []
    if not k: return out
    if len(last) >= ROW_MOST and all(x.get("kind") == k for x in last[:ROW_MOST]): out.append(f"the kind of story, {k}, would come a third time in a row, after {_name(last[1])} and {_name(last[0])}")
    had = [x for x in last[:THIRD_OF - 1] if x.get("kind") == k]
    if len(had) >= THIRD_OF // 3: out.append(f"the kind of story, {k}, would be more than a third of the last {THIRD_OF} films; the newest of them is {_name(had[0])}")
    return out


def _old_story(me, x):
    """The fields in which a film of months ago is the same STORY, [] = another one: its promise and its turn or its end. A kind, a world or a colour may come again after so long."""
    got = [] if _tied(me, x, "sister_of") or _tied(me, x, "part_of") else list(dict.fromkeys(seven(me, x) + same(me, x)))
    return got if "premise" in got and {"turn", "end"} & set(got) else []


def _alike(me, last): return [(x, f) for n, x in enumerate(last[:LAST]) if (f := too_like(me, x) if n < NEAR else _old_story(me, x))]


def beside(me, last):
    """Plain sentences, [] = its own story. last = the shapes of the films before it, newest first."""
    return [f"alike {_name(x)} in " + ", ".join(SAID[k] for k in f) for x, f in _alike(me, last)] + kind_faults(me, last)


def _weight(me, last): return (len(_alike(me, last)) + len(kind_faults(me, last)), max((len(same(me, x)) for x in last[:LAST]), default=0))


def nearest(me, last):
    """(the earlier shape with the most fields the same, those fields); (None, []) = there is none."""
    got = max(((x, same(me, x)) for x in last[:LAST]), key=lambda z: len(z[1]), default=(None, []))
    return got


# ------------------------------------------------------------------ the films there are
def history(waiting=True, drive=False, but=""):
    """The shapes of our films, newest first. waiting = also the papers written ahead. drive = a film made before this file has its written plot read once from its record and kept (no paid call).
    but = a title left out (the film that asks)."""
    from whatifs import comicfilm as CF, storyshort as ST
    kept = {str(r.get("id")): CF._js(r) for r in ST.rows(ROW)}; got = []
    for r, d in CF.papers():
        if not (CF._alive(r) or waiting and d.get("step") in CF.AHEAD_STEPS and d.get("shape") and not str(r.get("short_id") or "").strip()): continue
        got.append((str(d.get("begun") or d.get("written") or r.get("ts") or ""), len(got), str(d.get("id") or r.get("id")), d))
    out = []
    for _t, _n, fid, d in sorted(got, reverse=True):
        if but and d.get("title") == but: continue
        s = d.get("shape") or kept.get(fid)
        if not isinstance(s, dict):
            s = shape(d)
            if drive and len(out) < READ_MOST: s = _from_record(fid, d) or s
        out.append(dict(s, id=fid, title=s.get("title") or str(d.get("title") or "")))
    return out


def _from_record(fid, d):
    from whatifs import comicfilm as CF, setplan as SPL
    try:
        rec = CF.paper_of(fid)
        if not rec: return None
        s = shape(dict(rec, plan=d.get("plan") or rec.get("plan"), title=d.get("title")))
        SPL._row(ROW, fid, now_utc(), json=SPL._js(s)); return s
    except Exception as e: log(f"same story: the record of film {fid} was not read ({scrub(e)[:90]})", "WARN"); return None


def keep(p, written):
    """The shape of the plot just written, on the film's own paper (p["shape"])."""
    if on() and isinstance(written, dict) and isinstance(written.get("paper"), dict):
        p["shape"] = shape({"plan": p.get("plan"), "paper": written["paper"], "title": p.get("title")})


# ------------------------------------------------------------------ 3. where it acts
def _given():
    """The ideas whose story came told (the desk's own): their papers stand in the order the desk gave them."""
    from whatifs import comicfilm as CF, storyshort as ST
    return {str(r.get("id")) for r in ST.rows(CF.IDEA) if str(CF._js(r).get("told") or "").strip()}


def _exempt(d, given=()): return bool(d.get("first") or d.get("told") or str(d.get("idea") or "") in given or d.get("goes_on") or d.get("sister") or (d.get("plan") or {}).get("goes_on") or d.get("source") == "owner")


def _order(items, shape_of, dict_of, last, given=()):
    """Those that are not alike first, in their own order; then the alike ones, the least alike first. None is dropped: production never stands still."""
    def key(it):
        w = (0, 0) if _exempt(dict_of(it), given) else _weight(shape_of(it), last)
        return (1, w) if w[0] else (0, (0, 0))
    return sorted(items, key=key)


def order_papers(papers):
    """The papers written ahead, in the order they may be filmed. Never raises."""
    if not on() or len(papers) < 2: return list(papers)
    try: return _order(papers, lambda d: d.get("shape") or shape(d), lambda d: d, history(waiting=False), _given())
    except Exception as e: log(f"same story: the papers keep their order ({scrub(e)[:100]})", "WARN"); return list(papers)


def order_ideas(waiting):
    """The waiting ideas the pick may take from: those not alike; when all are, the least alike one alone. An idea has no plot yet: its kind of story is what can be judged."""
    if not on() or len(waiting) < 2: return waiting
    try:
        d = lambda it: it[1] if isinstance(it, (list, tuple)) else it; last = history()
        free = [it for it in waiting if _exempt(d(it)) or not _weight(shape(d(it)), last)[0]]
        return free or [min(waiting, key=lambda it: _weight(shape(d(it)), last))]
    except Exception as e: log(f"same story: the ideas keep their order ({scrub(e)[:100]})", "WARN"); return waiting


def _first_alike(idea, spine):
    """The title of the earlier film this written plot is alike, "" = none. A Part 2 and a story already spoken are not told anew."""
    if idea.get("goes_on") or idea.get("as_is"): return ""
    me = shape(dict(idea, paper=spine, title=idea.get("title")))
    if idea.get("sister") and idea.get("hit"): me["sister_of"] = str(idea["hit"])
    found = [(x, f) for x, f in _alike(me, history(drive=True, but=idea.get("title") or "")) if set(f) - set(KEPT)]      # job 120: alike only in what a retelling keeps buys nothing
    return max(found, key=lambda z: len(z[1]))[0].get("title") or "an earlier film" if found else ""


def line(idea, spine, purse, book):
    """"" = the plot is its own; else the order for its one new telling. Asked of code once a paper (kept in the Book), before any voice or picture. Never raises."""
    if not on(): return ""
    if not book.has("same_story") and any(book.has(k) for k in WORDS): return ""      # words divided before this file: they stand, nothing is told anew
    def find():
        try: got = _first_alike(idea, spine)
        except Exception as e: log(f"same story: the plot was not compared ({scrub(e)[:100]})", "WARN", purse.ep); return ""
        from whatifs import decided as DEC
        DEC.mark("SAME_STORY_ON", purse.ep)
        if got: log("same story: this plot runs like an earlier film: it is told anew once", "INFO", purse.ep)      # the log is public: no title, no word of the plot
        return ANEW.format(f"'{got}'") if got else ""
    return book.get("same_story", purse, find)


def told_anew(idea, spine, told, purse, ask, book, lost=()):
    """A story told before its plot was read off it: told once more and its plot read again, both by the steps that book them ("telling", "spine"). (the story, its plot): the old pair where no new one
    can be had: no film is thrown away, nothing stops. A story that came told (its idea's "told") is its writer's and stands."""
    from whatifs import comicwrite as CW, storymix as MX, telling as TL
    order = "" if TL.ready(idea) else line(idea, spine, purse, book)
    if not order or book.has("same_no"): return told, spine      # same_no: the first pair went on at an earlier visit: it stands
    try:
        new = MX.keep(book, purse, "same_telling", lambda box: TL.anew(idea, told, order, purse, ask, **({} if box is None else {"box": box})))
        if not new: return told, spine
        plot = CW.spine_step(dict(idea, told_now=new), purse, ask, book, lost, "anew", ())
        return new, plot
    except CW.Held as e:
        why = scrub(e)[:100]; book.get("same_no", purse, lambda: why)      # kept: a later visit asks and pays nothing again
        log(f"same story: the new telling was not had, the first one stands ({why})", "WARN", purse.ep); return told, spine


# ------------------------------------------------------------------ 4. the Shorts of one film open differently
def _opens(script, c):
    lines = script.get("lines") or []; k = c.get("w") if c.get("pre") else c.get("i")
    say = str(lines[k].get("say") or "") if isinstance(k, int) and 0 <= k < len(lines) else ""
    return " ".join(re.findall(r"[a-z0-9']+", say.lower())[:4])


def _bare(script, voice, c):
    """The same piece without the film's What-if line before it; None = it is then too short for a Short."""
    from whatifs import scenecut as SC
    x, y = SC.times(voice)[c["w"]]; seconds = round(float(c["seconds"]) - (y - x) - SC.WHATIF_PAUSE, 2)
    if seconds < SC.SHORT_S[0]: return None
    return dict(c, pre=False, w=0, seconds=seconds, loops=SC.loops_into(script["lines"], c["i"], c["j"]))


def openings(script, voice, picked, before=()):
    """The picked pieces so that no two Shorts of a film begin with the same words: a second What-if opening loses that line; a piece that cannot goes last (it is still made).
    before = the pieces of this film made or queued already."""
    if not on(): return list(picked)
    had = {_opens(script, c) for c in before if isinstance(c, dict) and "i" in c}; out, late = [], []
    for c in picked:
        got = c if _opens(script, c) not in had else _bare(script, voice, c) if c.get("pre") else None
        if got is None or _opens(script, got) in had: late.append(c); continue
        had.add(_opens(script, got)); out.append(got)
    if late: log(f"same story: {len(late)} Short(s) of a film can only open on words another one opens on: made last", "WARN")
    return out + late


def free_whatif(script, before):
    """True = no piece of `before` opens on "What if": the stranger's mend may lay the film's line before one more Short."""
    return not on() or not any(_opens(script, c).startswith("what if ") for c in before if "i" in c)


def kept_of(st):
    """The pieces of a film's Shorts that stand: made (their kept paper, or where they began once that is cleared away) and queued."""
    return [k for x in st.get("made") or [] if (k := x.get("kept") or x.get("opens"))] + list(st.get("plan") or [])


# ------------------------------------------------------------------ 5. the record
def proof_lines(pid):
    """Plain lines for a film's proof: how it runs and which earlier film is nearest. [] = nothing is known."""
    if not on(): return []
    films = history(waiting=False); k = next((k for k, s in enumerate(films) if s.get("id") == str(pid)), None)
    if k is None: return []
    me = films[k]; out = [f"How this film runs, {SAID[f]}: {me[f]}" for f in FIELDS if me.get(f)]
    x, f = nearest(me, films[k + 1:])
    if x is None: return out + ["There is no earlier film of ours to set beside it."]
    return out + [f"The nearest earlier film is {_name(x)}: " + (f"the two agree in {len(f)} of {len(FIELDS)} points ({', '.join(SAID[n] for n in f)})." if f else f"the two agree in none of {len(FIELDS)} points.")]


def week_lines(now=None):
    """The owner's weekly line over the last films."""
    if not on(): return []
    films = history(waiting=False)[:LAST]
    if len(films) < 2: return []
    pairs = [(len(same(a, b)), a, b) for i, a in enumerate(films) for b in films[i + 1:]]; _n, a, b = max(pairs, key=lambda z: z[0])
    return [f"{len(films)} films, {len({s['kind'] for s in films if s.get('kind')})} kinds of story, nearest pair: {_name(a)} and {_name(b)}"]
