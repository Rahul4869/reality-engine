"""THE CUT BY CODE (cell LINECUT_ON): a told story is cut into its lines here, and the writer is asked once for the whole film what each line shows. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027. The paper step of a told film did two jobs in three dear calls: it sent every word of the telling back, cut into lines, and it thought out what each line shows. The cut is ours now:
# sentence ends, a breath, never inside a name or a number, a figure's quoted words on lines of their own. The writer is asked once for the whole film, with the lines numbered, and gives only what has to be thought.
import json, re

LEAST_W, GOOD_W, MOST_W, WHOLE_W = 3, 8, 12, 5      # words of a line: the fewest a cut may leave, the best, the most, and the sentence that is never cut
JOIN_COST, LEAN_COST = 3.0, 60.0      # what a cut costs before "and", "because" ... and before "of", "to", "from" ... (behind a comma it is free). With these numbers our cut falls on 92 of 100 places where the writer cut three told films (1 Jan 2027)
PICTURE_W = 14      # so many words under one picture at the most: a scene of the film is 3 to 5 s
OPENS, SHUTS = "\"\u201c", "\"\u201d"
JOINS = frozenset("and but or so because who whose which where when while until till if though although since then before after like".split())      # a breath is taken before these
LEANS = frozenset("that as than without into onto over under through across behind between towards toward from with at in on by round around".split())      # ... and before these only where there is no better place
STICKS = frozenset("a an the my your his her its our their this that these those no every each some any very too so as of to in on at by for from with into onto over under and or but is are was were be been am do does did has have had will would can could may might must shall should not don't didn't can't couldn't won't wouldn't isn't wasn't i'd i'll i've i'm you'd you'll you've you're he'd he'll he's she'd she'll she's it's it'd we'd we'll we've we're they'd they'll they've they're who which when where while if than because until i you he she we they it".split())      # a line never ends on one of these
ANYBODY = frozenset("anybody anyone somebody someone everybody everyone nobody people those one all man woman".split())      # who is meant is said only behind these
NUMBERS = frozenset("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million half quarter dozen first second third".split())


def on():
    from whatifs.core import S
    return S("LINECUT_ON", bool)


def _bare(t): return re.sub(r"[^a-z0-9']", "", str(t).lower().replace("\u2019", "'"))
def _number(t): b = _bare(t); return bool(re.search(r"\d", b)) or any(x in NUMBERS for x in re.findall(r"[a-z]+", str(t).lower()))
def _name(t): return bool(re.match(r"[(']*[A-Z]", str(t))) and _bare(t) not in ("i", "i'm", "i'd", "i'll", "i've")


def _said(telling):
    """[(word without its quotation marks, who speaks it: 0 = the narrator, else the number of the quotation, the number of its paragraph)]."""
    out, quote = [], 0
    for p, part in enumerate(re.split(r"\n\s*\n", str(telling))):
        now = False      # a quotation left open ends with its paragraph
        for t in part.split():
            begun = False      # has this word begun already?
            for piece in re.findall(r"[\"\u201c\u201d]|[^\"\u201c\u201d]+", t):
                if piece in OPENS + SHUTS: now = piece == "\u201c" or (piece == "\"" and not now); quote += now; continue
                if begun and (out[-1][1] == (quote if now else 0) or not re.search(r"\w", piece)): out[-1] = (out[-1][0] + piece, *out[-1][1:])      # a full stop behind the closing mark stays with its word
                else: out.append((piece, quote if now else 0, p))
                begun = True
    return out


def _full(words, i):
    """Does a sentence end with word i?"""
    from whatifs import telling as TL
    w = words[i].rstrip("')\u2019")
    if not w.endswith((".", "!", "?", "\u2026")) or TL._TITLED.search(w): return False
    return True      # "..." too: there the teller stops for the listener, and what comes after it lands alone


def _price(words, i):
    """What a cut behind word i costs, None = never there: inside a name or a number, or behind a word that leans on the next."""
    a, b, c = words[i], words[i + 1], words[i + 2] if i + 2 < len(words) else ""
    if a.rstrip("')\u2019").endswith((";", ":", "...", "\u2026", "\u2013", "\u2014", "-")) or b[:1] in "\u2013\u2014" or b == "-": return 0.0
    if a.rstrip("')\u2019").endswith(","): return 4.0 if _number(a) and _number(b) else 0.0
    y, z = re.sub(r"^(who|which|that)'\w+$", r"\1", _bare(b)), _bare(c)      # the voice would stumble in "used / to", "six men / and a run-up", "my sister / and me", "anybody / who wants", "ride / a piano": a longer line is better
    if _bare(a) in ("do", "does", "did", "is", "are", "was", "were", "can", "could") and y in ("who", "which", "because", "while", "until", "but", "though"): return JOIN_COST      # "what a man does / who's been waiting": the clause is over
    if _bare(a) in STICKS or a.endswith(("'s", "\u2019s")) or _number(a) or (_name(a) and _name(b)): return None
    if y in ("to", "of") or y in ("who", "that") and _bare(a) in ANYBODY: return None
    if y == "and" and z in ("me", "him", "us", "them") or y == "out" and z == "of": return LEAN_COST
    if y == "and" and z in ("a", "an", "the"): return LEAN_COST * .8
    if y in ("for", "he's", "she's", "he'd", "she'd", "they'd", "they've", "you've", "you'd"): return 1.25 * LEAN_COST
    if y == "like": return LEAN_COST / 3
    return JOIN_COST if y in JOINS else LEAN_COST if y in LEANS else 2 * LEAN_COST


def _parts(words):
    """One sentence in lines."""
    n = len(words)
    if n <= WHOLE_W: return [words]
    best = [(0.0, 0)] + [None] * n
    for k in range(1, n + 1):
        end = 0.0 if k == n else _price(words, k - 1)
        if end is None: continue
        for j in range(k):
            if best[j] is None: continue
            long = k - j; cost = best[j][0] + end + .25 * (long - GOOD_W) ** 2 + (9 * (LEAST_W - long) if long < LEAST_W else 0) + (12 * (long - MOST_W) if long > MOST_W else 0)
            if best[k] is None or cost < best[k][0]: best[k] = (cost, j)
    out, k = [], n
    while k: out.insert(0, words[best[k][1]:k]); k = best[k][1]
    return out


def cut(telling, stops=()):
    """[{"say", "quote": the number of the quotation it stands in, 0 = the narrator, "goes_on"}]: every word of the telling once, in order, none changed. stops = after so many words a line ends in any case (the ends of the acts)."""
    said, out, i = _said(telling), [], 0
    while i < len(said):
        j = i + 1
        while j < len(said) and said[j][1:] == said[i][1:] and j not in stops: j += 1
        run = [w for w, *_ in said[i:j]]; a, lines = 0, []
        for k in range(len(run)):
            if k + 1 == len(run) or _full(run, k): lines.append(run[a:k + 1]); a = k + 1
        for s in lines:      # every sentence is a line of its own, also the shortest: a hard word is never run into its neighbour
            for part in _parts(s): out.append({"say": " ".join(part), "quote": said[i][1]})
        i = j
    from whatifs import telling as TL
    for l in out:
        if not TL._ends(l["say"]): l["goes_on"] = True
    return out


LOOK = """STEP: THE PAPER. The story is told, its words are final, and it is cut into the numbered lines below. Send no word of it back: answer by the number of the line, and think only of what is seen, heard and felt. A line with a " before it is spoken by a figure.
"pictures": the whole film in order. A picture begins at line "n" and stands until the next one begins. Nearly every line has its own; only a line of one to three words ("he said") shares its neighbour's, never two lines of over %d words together under one. A deed is seen on the line that says it, never before: the line that lands always begins a picture, and the one before it still holds back. "seen": one sentence, at most 30 words: who does what, where, the deed at its height exactly as those words are said; the pictures serve the words: who does it, how many, and "I" and "you" are the same two people from the first picture to the last. For each of the greatest deeds throw away the first picture that comes to you and take the one nobody expects. They are shown as big as their world allows; a dream or a memory is a place he stands in, never a bubble over a head. The last minute is as rich as the first. "place", "face" (of the one who speaks or acts, never the same out of habit) and "felt" stand on the first picture, after that only where they change. One stretch of 20 to 45 seconds stays in at most two places, opens strong and ends on a turn.
"who": the speaker of EVERY line with a " before it, by the name in "people" of THE SPINE; "hero" for the one it names first.
"tone": one word for the voice. The narrator was there and lives it again: every third line or so, where his feeling turns, has it: urgent, afraid, stunned, awed, dread, troubled, defiant, amused, delighted, triumphant, sure. A figure's line has what it does to somebody: warns, teases, begs.
"lands": the greatest deeds, three in each third of the film: the blow, the turn, the thing nobody saw coming; never a repeat of what we know, and the last third holds the greatest; the turn of the whole film is always among them. "n" is the line the deed lands on; it is heard alone after a silence of "hold" seconds, mostly 0.7, before the very greatest 1.5. When the deed begins in the middle of a line, "from" is its first two or three words, copied: the line is cut there and the picture you give this line begins there too, the one before it stands until then ("She counted to ten, and the door was gone": from "and the door").
"hold": the smaller silences, 0.3 to 0.9, twelve to eighteen in the film: after a word that has to sink in, before an answer somebody is afraid of, before the last line.
The other marks are those of THE LAW above, each by its line; of its marks give only the ones in this JSON, and leave out what is empty. The told words stand: a mark of THE LAW that they do not hold is left out, never forced. A silence of "lands", a "hold" and the hush of a moment are one silence, never added up; a moment's seconds count from the landing; its "cut" is what the picture does in that second. "hurt": somebody is hit or loses something; "decides": here it is settled what was at stake; "facts": only a line that states a true fact of the real world (a number, a date, a law of nature), never what the story itself invents. A run of lines is [first, last].
Joke kinds: 1 a giant answer to a tiny wish; 2 a flat word after a big build-up; 3 people praise or curse the hero to his face and do not know him; 4 an earlier joke returns, changed; 5 two things he started collide; 6 a silent one does it, only seen.
Answer ONLY with this JSON: {"pictures": [{"n": 1, "seen": "...", "place": "one word", "face": "calm|happy|laugh|surprised|sad|angry|scared|sly", "felt": "wonder|warm|suspense"}],
 "who": {"line": "name"}, "tone": {"line": "one word"}, "lands": [{"n": line, "from": "", "hold": 0.7}], "hold": {"line": seconds of silence after it},
 "danger": [lines or runs where somebody can be lost], "sad": [lines or runs], "hurt": [lines], "decides": [lines], "ask": [lines], "joke": {"line": the joke kind 1-6}, "plant": {"line": "an id planted"}, "pay": {"line": "an id paid"},
 "shown": {"line": "words on the carrier or a sign then"}, "power": {"line": "the name of the rule or power at work"}, "call": {"line where somebody is told to shout and no quoted line says it": {"who": "name", "say": "2 to 4 words of it"}}, "opening": {"impossible": line, "proof": line, "question": line}, "click": line, "climax": line, "answer": line, "story_end": line,
 "loss": [{"n": line, "what": "...", "size": 1 to 10, "way": "up|hold|out"}], "moments": [{"n": line, and the fields of "moment" as THE LAW words them}], "find": {"n": line, "what": "one plain word", "first_comment": "..."}, "facts": {"line": "where it is written"},
 "chapters": [{"name": "a joke that never tells the end", "line": its first line}, 8 to 12 in the whole film]}""" % PICTURE_W


def numbered(lines): return "\n".join(f"{i}{' ' + chr(34) if l['quote'] else ''} {l['say']}" for i, l in enumerate(lines, 1))


def _runs(v, n):
    """The line numbers (from 0) of a list of lines and runs; what is no line of the film is left out."""
    out = set()
    for x in v if isinstance(v, list) else [v]:
        ab = x if isinstance(x, list) and len(x) == 2 else [x, x]
        try: a, b = int(ab[0]), int(ab[1])
        except (TypeError, ValueError): continue
        out |= {k - 1 for k in range(a, b + 1) if 1 <= k <= n}
    return out


def _by(v, n):
    """{line (from 0): what is said of it} of {"line": value}."""
    return {int(k) - 1: x for k, x in v.items() if str(k).strip().isdigit() and 1 <= int(k) <= n and x not in (None, "", 0, False)} if isinstance(v, dict) else {}


def _at(rows, n):
    """[(line (from 0), row)] of rows that carry their line as "n"."""
    got = []
    for r in rows if isinstance(rows, list) else [rows]:
        try: k = int(r["n"])
        except (TypeError, ValueError, KeyError): continue
        if 1 <= k <= n: got.append((k - 1, {x: v for x, v in r.items() if x != "n"}))
    return got


def _divided(say, begins):
    """(what stands before the deed, the deed) of one line, or None: the words named are not inside it."""
    from whatifs import telling as TL
    W = say.split(); w = [TL._n(x) for x in str(begins or "").split() if TL._n(x)]
    k = next((k for k in range(1, len(W)) if w and [TL._n(x) for x in W[k:k + len(w)]] == w), None)
    return (" ".join(W[:k]), " ".join(W[k:])) if k else None


def read_look(cut_lines):
    """The reader of the one answer: {"lines", "chapters"} in the form every later step knows. It is refused (and asked once more) only where the film would lose something: no picture for a long stretch, a figure's words without a speaker."""
    from whatifs import comicwrite as CW, filmlaws as FL, telling as TL
    n = len(cut_lines); words = [len(l["say"].split()) for l in cut_lines]

    def read(d):
        L = [{"say": l["say"], **({"who": "narrator"} if not l["quote"] else {})} for l in cut_lines]; wrong = []
        pics = {k: r for k, r in reversed(_at(d.get("pictures"), n)) if str(r.get("seen") or "").strip()}
        if not pics: raise ValueError("no picture is given")
        now, dry, seen = {}, 0, ""
        for i, l in enumerate(L):
            if i in pics:
                r = pics[i]; now.update({k: r[k] for k in ("place", "face", "felt") if str(r.get(k) or "").strip()}); dry = 0; seen = " ".join(str(r["seen"]).split()[:CW.SEEN_MOST]); l["new"] = True
            dry += words[i]
            if dry > 2 * PICTURE_W and dry - words[i] <= 2 * PICTURE_W: wrong.append(f"line {i + 1} and those before it have no picture of their own")
            l.update({"place": "here", **now}, seen=seen or " ".join(str(pics[min(pics)]["seen"]).split()[:CW.SEEN_MOST]))
        first, last = (sum(1 for k in pics if a <= k < b) for a, b in ((0, n // 3), (n - n // 3, n)))
        if n >= 60 and last < first / 2: wrong.append(f"the last third has {last} pictures and the first third {first}: give the last third as many")
        who, says = _by(d.get("who"), n), {}
        for i, l in enumerate(cut_lines):
            if l["quote"] and str(who.get(i) or "").strip(): says.setdefault(l["quote"], str(who[i]))
        for i, l in enumerate(cut_lines):
            if not l["quote"]: continue
            if l["quote"] in says: L[i]["who"] = says[l["quote"]]
            else: wrong.append(f"line {i + 1} is spoken by a figure: say who")
        if wrong: raise ValueError("; ".join(wrong[:12]))
        for k in ("tone", "hold", "joke", "plant", "pay", "shown", "power", "call"):
            for i, v in _by(d.get(k), n).items(): L[i][k] = v
        for i, l in enumerate(L):
            if CW._int(l.get("joke")) not in (0, *CW.JOKE_KINDS): l["joke"] = 0
        for k in ("danger", "sad", "hurt", "decides", "ask"):
            for i in _runs(d.get(k) or [], n): L[i][k] = True
        for k in ("click", "climax", "answer", "story_end"):
            for i in sorted(_runs(d.get(k) or [], n))[:1]: L[i][k] = True
        for k, v in (d.get("opening") if isinstance(d.get("opening"), dict) else {}).items():
            for i in _runs(v, n): L[i]["opening"] = k
        for i, r in _at(d.get("loss") or [], n): L[i]["loss"] = r
        for i, r in _at(d.get("moments") or [], n): L[i]["moment"] = r
        for i, r in _at(d.get("find") or [], n)[:1]: L[i]["find"] = r
        for i, v in _by(d.get("facts"), n).items(): L[i].update(fact=True, source=str(v))
        for l in L:
            if l.get("danger") or l.get("loss"): l["stake"] = True
        lands = {}
        for i, r in _at(d.get("lands") or [], n): lands.setdefault(i, r)
        out, at = [], {}
        for i, l in enumerate(L):      # the hard moment stands alone: the line is cut where its deed begins, and the silence stands before it
            at[i] = len(out); r = lands.get(i)
            two = _divided(l["say"], r.get("from")) if r else None
            if two:
                late = {k: l.pop(k) for k in ("hold", "climax", "loss", "answer", "story_end", "pay") if k in l}
                if isinstance(l.get("moment"), dict) and (not l["moment"].get("word") or FL._word(l["moment"]["word"]) in [FL._word(w) for w in two[1].split()]): late["moment"] = l.pop("moment")
                before = {k: out[-1][k] for k in ("seen", "place", "face", "felt") if k in out[-1]} if out else {}      # the deed is not seen before its own silence: the picture before it still stands
                out.append(dict(l, say=two[0], **before)); l = dict({k: v for k, v in l.items() if k not in ("tone", "joke", "opening", "click", "find", "plant", "shown", "fact", "source", "moment", "new")}, say=two[1], **late)
            if r:
                l["strike"] = True
                if out and not CW._hold(out[-1]): out[-1]["hold"] = r.get("hold") if isinstance(r.get("hold"), (int, float)) and r["hold"] > 0 else 0.7
            out.append(l)
        lines = [CW.read_line(l) for l in out]
        for l in lines:
            l.pop("goes_on", None)
            if not TL._ends(l["say"]): l["goes_on"] = True
        ch = [{"name": " ".join(str(c["name"]).split()), "line": at[CW._int(c.get("line")) - 1]} for c in d.get("chapters") or [] if isinstance(c, dict) and str(c.get("name") or "").strip() and 1 <= CW._int(c.get("line")) <= n]
        return {"lines": lines, "chapters": ch}
    return read


def _letters(text): return "".join(re.sub("[\"\u201c\u201d]", "", str(text)).split())


def faults(telling, lines):
    """What is wrong with the cut itself, [] = it stands: every letter of the telling once and in order, no line too long to say in one breath, none that ends inside a name or on a word that leans on the next."""
    F = [] if _letters(telling) == "".join(_letters(l["say"]) for l in lines) else ["the words of the lines are not the words of the telling"]
    for a, b in zip(lines, lines[1:] + [None]):
        W = a["say"].split()
        if len(W) > MOST_W + 4: F.append(f"a line of {len(W)} words")
        if b and a.get("goes_on") and a.get("quote") == b.get("quote") and _price([W[-1], b["say"].split()[0]], 0) is None: F.append("a line ends inside a name, a number or a phrase")
    return F


def paper(telling, spine, purse, ask, book):
    """(lines, chapters) of a told film, cut by code and thought through in ONE call; None = this film goes the older way (three calls that send every word back): it had begun so, or the cut or the answer does not stand."""
    from whatifs import comicwrite as CW, telling as TL, tellkind as TK
    from whatifs.core import log, scrub
    if not on() or book.has("look_no") or book.has("told_act1") and not book.has("look"): return None
    parts = TL.acts(telling); stops, n = [], 0
    for a in parts: n += len(TL._tokens(a)); stops.append(n)
    lines = cut(telling, stops); F = faults(telling, lines)
    if F: log(f"comic writing: the cut by code does not stand ({F[0]}): the paper is divided the older way", "WARN", purse.ep); return None
    step = LOOK + "\n" + CW.sounds_order()
    try:
        from whatifs import masters as MA
        if MA.on(): step = CW._prompt(MA.book("VOICE"), step)
    except Exception: pass
    if kind := TK.note(spine) or TK.one(spine): step = CW._prompt(kind, step)
    prompt = CW._prompt("THE SPINE\n" + json.dumps({k: v for k, v in spine.items() if k not in ("telling", "reels")}), "THE LINES\n" + numbered(lines))
    try: got = book.get("look", purse, lambda: CW.ask_read(purse, ask, "look", CW._system(step, power=CW._power_film(spine)), prompt, read_look(lines)))
    except CW.Held as e:
        if not CW._unread(e): raise
        why = scrub(e)[:120]; book.get("look_no", purse, lambda: {"why": why}); log(f"comic writing: what the lines show could not be read ({why}): the paper is divided the older way", "WARN", purse.ep); return None
    if _letters(telling) != "".join(_letters(l["say"]) for l in got["lines"]):      # never in our knowledge; the words are final, so it is looked at before anybody hears them
        book.get("look_no", purse, lambda: {"why": "the words changed"}); log("comic writing: the lines are not the telling's words: the paper is divided the older way", "WARN", purse.ep); return None
    from whatifs import decided as DEC
    DEC.mark("LINECUT_ON", getattr(purse, "ep", "")); n, k = 0, 0
    for a, stop in enumerate(stops):      # kept act by act as the older way keeps it, so every reader of the film's folder finds what it knows
        z = k
        while z < len(got["lines"]) and n < stop: n += len(got["lines"][z]["say"].split()); z += 1
        if z > k: book.get(f"told_act{a + 1}", purse, lambda: {"lines": got["lines"][k:z], "chapters": [dict(c, line=c["line"] - k) for c in got["chapters"] if k <= c["line"] < z]})
        k = z
    return got["lines"], got["chapters"]
