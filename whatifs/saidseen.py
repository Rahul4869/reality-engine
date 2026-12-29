"""What is said is seen: the named things and deeds of a spoken line against the rows that run under it. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import re

from whatifs import stagerows as SR

IN_TIME_S = 0.5                   # a row that starts within so many seconds after the word is still in time
MAKES_MOST = 5                    # at most so many moments of a film may need what we do not own
MEDIA = {"pad", "note", "list", "phone", "photo", "sign", "map", "booklet", "paper stack", "notebook cover"}      # a named thing drawn or written on one of these is seen as words/picture on it
NEG = {"no", "not", "never", "without", "none", "nothing", "neither", "isnt", "arent", "wasnt", "werent", "dont", "didnt",
       "doesnt", "hasnt", "havent", "hadnt", "wont", "cant", "couldnt", "wouldnt", "shouldnt", "hardly"}
POSSESSIVE = {"your", "his", "her", "their", "my", "our", "its", "the", "a", "an", "some", "any"}
QUANT = POSSESSIVE | {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "all", "another", "every", "each"}
SLOT_VERBS = {"buy", "buys", "bought", "buying", "get", "gets", "got", "getting", "wish", "wishes", "wished", "wishing",
              "want", "wants", "wanted", "wanting", "win", "wins", "won", "winning", "find", "finds", "found", "finding",
              "make", "makes", "made", "making", "draw", "draws", "drew", "drawing", "take", "takes", "took", "taking",
              "steal", "steals", "stole", "keep", "keeps", "kept", "keeping"}
SKIP_AFTER_SLOT = {"then", "just", "quickly", "slowly", "finally", "now", "also", "even", "only", "already", "still", "again", "once"}
WEAR_VERBS = {"wear", "wears", "wearing", "wore", "worn"}
LOSS_VERBS = {"lost", "lose", "loses", "losing", "loss"}
STOP_VERBS = {"is", "are", "was", "were", "be", "been", "being", "has", "have", "had", "do", "does", "did", "will", "would", "can", "could",
              "may", "might", "shall", "should", "must", "say", "says", "said", "tell", "tells", "told", "ask", "asks", "asked", "look", "looks",
              "looked", "looking", "see", "sees", "saw", "seeing", "watch", "watches", "watched", "think", "thinks", "thought", "know", "knows", "knew",
              "feel", "feels", "felt", "go", "goes", "went", "going", "come", "comes", "came", "coming", "get", "gets", "got", "like", "likes", "liked",
              "touch", "touches", "touched", "touching"}
GENERIC = set("""time day night morning evening afternoon today tomorrow yesterday now then again still just only even really very so too quite almost always ever once twice
way part bit thing things moment minute second hour week month year years idea thought secret rule story film question answer truth lie promise reason choice chance world life
name word words line scene picture home work job price cost kind sort type lot deal matter point case fact facts""".split())
GENERIC |= {"first", "second", "third", "fourth", "fifth", "last", "next", "other", "another", "same", "whole", "every", "each", "all", "any", "some", "much", "many", "more", "most", "least", "own", "able", "sure", "right", "wrong", "true", "false", "long", "short", "big", "small", "little", "great", "good", "bad", "new", "old", "young", "ready", "sorry", "please", "thanks", "hello", "welcome"}
FEELINGS = set("""happy sad angry afraid scared surprised calm sly worried anxious excited tired hungry thirsty sick ill proud shy brave angry furious miserable delighted
wonder warm suspense love hate fear hope joy sorrow pain glad sorry pleased afraid fearful hopeful lonely bored interested curious""".split())
BODY = set("""hair head face eye eyes hand hands mouth nose ear ears arm arms leg legs foot feet finger fingers back chest chin cheek neck shoulder shoulders pocket pockets
skin bone bones stomach toe toes knee knees heart blood palm palms breath""".split())
PRONOUNS = {"it", "he", "she", "they", "we", "you", "i", "me", "him", "her", "us", "them", "this", "that", "these", "those", "there", "here"}
WEARABLES = {"coat", "glasses", "sock", "socks", "boots", "boot", "jacket", "cardigan", "tie", "dress", "uniform", "badge", "apron", "hat", "scarf",
             "glove", "gloves", "shirt", "jumper", "dungarees", "stethoscope", "shoes", "shoe", "trousers", "skirt", "suit", "helmet", "cap", "robe", "gown", "vest", "cloak", "overcoat", "plait"}
PERSON_WORDS = set("""man woman men women boy girl boys girls customer customers barber doctor driver lady father mother sister brother friend friends people person persons
everyone everybody somebody someone anyone nobody hero heroes boss bosses kid kids child children baby babies guest guests waiter waitress teacher student students
neighbour neighbor stranger strangers lady ladies gentleman gentlemen""".split())
ROLE_PERSON = {"boss": "grubb"}
ACTIONS_SYN = {}
for _canon, _alts, _words in (
        ("stand", ("idle", "stand"), "stand stands stood standing"),
        ("walk", ("walk", "walk_rec", "sneak", "run"), "walk walks walked walking"),
        ("run", ("run",), "run runs ran running"),
        ("sit", ("sit",), "sit sits sat sitting"),
        ("sneak", ("sneak",), "sneak sneaks sneaked sneaking"),
        ("sing", ("sing",), "sing sings sang singing"),
        ("listen", ("listen",), "listen listens listened listening"),
        ("eat", ("eat",), "eat eats ate eating"),
        ("take", ("take",), "take takes took taking"),
        ("give", ("give",), "give gives gave giving"),
        ("hold", ("hold",), "hold holds held holding"),
        ("reach", ("reach",), "reach reaches reached reaching"),
        ("stick", ("stick",), "stick sticks stuck sticking"),
        ("write", ("write",), "write writes wrote writing"),
        ("point", ("point", "point_at"), "point points pointed pointing"),
        ("hit", ("hit",), "hit hits hitting"),
        ("throw", ("throw",), "throw throws threw throwing"),
        ("push", ("push",), "push pushes pushed pushing"),
        ("jump", ("jump", "dive"), "jump jumps jumped jumping"),
        ("dive", ("dive", "jump"), "dive dives dove diving"),
        ("fall", ("fall", "stumble_into"), "fall falls fell falling slip slips slipped slipping trip trips tripped tripping stumble stumbles stumbled stumbling"),
        ("sleep", ("sleep",), "sleep sleeps slept sleeping"),
        ("celebrate", ("celebrate",), "celebrate celebrates celebrated celebrating"),
        ("comfort", ("comfort", "hug"), "hug hugs hugged hugging comfort comforts comforted comforting"),
        ("shrug", ("shrug",), "shrug shrugs shrugged shrugging"),
        ("quarrel", ("quarrel",), "quarrel quarrels quarrelled quarreled argue argues argued arguing"),
        ("pull_resist", ("pull_resist",), "pull pulls pulled pulling"),
        ("cry", ("cry",), "cry cries cried crying"),
        ("laugh", ("laugh",), "laugh laughs laughed laughing"),
        ("miss", ("miss", "stop_short"), "miss misses missed"),
        ("stop_short", ("stop_short", "miss"), "stop stops stopped stopping")):
    for _w in _words.split(): ACTIONS_SYN[_w] = (_canon, frozenset(_alts))
# "stopped" alone is a stop word of speech, not the deed stop_short (which reaches for a named target): keep it out
del ACTIONS_SYN["stop"]; ACTIONS_SYN.pop("stopped", None)
CROWD_SYN = {w: "queue" for w in ("queue", "queues", "queued", "queueing", "queuing")}
CROWD_SYN.update({w: "clap" for w in ("clap", "claps", "clapped", "clapping")})
ANIMAL_DEED_SYN = {}
for _d, _ws in (("bark", "bark barks barked barking"), ("wag", "wag wags wagged wagging"), ("sniff", "sniff sniffs sniffed sniffing"),
                ("peck", "peck pecks pecked pecking")):
    for _w in _ws.split(): ANIMAL_DEED_SYN[_w] = _d
CODE_PREV = {"code", "room", "gate", "platform", "flight", "train", "bus", "route", "number", "plate", "door", "seat", "table"}
UNIT_WORDS = {"hours", "hour", "hrs", "hr", "minutes", "minute", "mins", "min", "seconds", "second", "secs", "sec", "days", "day", "nights", "night",
              "weeks", "week", "months", "month", "years", "year", "old", "am", "pm", "oclock", "percent", "dollars", "dollar", "euros", "euro",
              "pounds", "pound", "rupees", "rupee", "cents", "metres", "metre", "meters", "meter", "kilometres", "kilometers", "km", "miles", "mile",
              "feet", "foot", "yards", "yard", "inches", "inch", "cm", "mm", "kg"}


def on():
    """The switch SAIDSEEN_ON: TRUE = said is seen is counted, mended and reported; FALSE = as before, no call is added."""
    from whatifs.core import S
    return S("SAIDSEEN_ON", bool)


def _human(v):
    v = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", str(v or ""))
    return " ".join(re.sub(r"[-_]+", " ", v).lower().split())


def _key(tok):
    low = str(tok or "").lower()
    if low.endswith("'s"): low = low[:-2]
    return re.sub(r"[^a-z0-9$]", "", low)


def _variants(phrase):
    words = phrase.split(); out = {phrase}
    if not words: return out
    last = words[-1]
    for v in (last + "s", last + "es", last[:-1] if last.endswith("s") else last,
              last[:-3] + "y" if last.endswith("ies") and len(last) > 3 else last,
              last[:-2] if last.endswith("es") and len(last) > 2 else last):
        if v and v != last: out.add(" ".join(words[:-1] + [v]))
    return out


_SET_WORDS_SKIP = {"front", "back", "left", "right", "side", "top", "middle", "inside", "outside", "away", "a", "b", "c", "queue2", "post", "stand", "gate"}


def _set_words(name):
    e = SR.catalogue().get(str(name)) or {}
    words = {v for v in (e.get("spots") or {}).values() if v} | set(e.get("things") or ()) | set(e.get("put") or ()) | set(e.get("walls") or ())
    return {_human(w) for w in words if _human(w) and _human(w) not in _SET_WORDS_SKIP}


def _vocab(lines=()):
    """{phrase tuple: (kind, canonical)} from the stage itself: stagerows' things (things.js, by its test), their everyday names, the sets' standing words, places, animals and inserts."""
    phrases = {}

    def add(phrase, kind, canon, keep_first=True):
        for v in _variants(_human(phrase)):
            key = tuple(v.split())
            if key and not (keep_first and key in phrases): phrases[key] = (kind, canon)

    for n in SR.STAGE_THINGS:
        add(n, "thing", _human(n))
    for alias, canon in SR.THING_ALIASES.items():
        add(alias, "thing", _human(canon))
    for name in SR.catalogue():
        for w in sorted(_set_words(name)):
            if w not in ("money",) and w not in SR.CROWD_DEEDS: add(w, "thing", w)
    for n in SR.WORDS["insert"]:
        add(n, "insert", n)
    for n in SR.WORDS["with"]:
        if n: add(n, "insert", n)
    add("money", "thing", "money"); add("cash", "thing", "money")
    for name in SR.catalogue():
        key = tuple(name.split())
        if key not in phrases: phrases[key] = ("place", name)
    for a, canon in (("dog", "dog"), ("puppy", "dog"), ("cat", "cat"), ("kitten", "cat"), ("pigeon", "pigeon")):
        add(a, "animal", canon)
    for l in lines or ():
        p = " ".join(re.sub(r"^(?:the|a|an) ", "", " ".join(re.sub(r"[^a-z0-9]+", " ", str(l.get("place") or "").lower()).split())).split())
        if p:
            key = tuple(p.split())
            if key not in phrases: phrases[key] = ("place", p)
            for tok in p.split():
                if (tok,) not in phrases and tok in SR.catalogue(): phrases[(tok,)] = ("place", tok)
    return phrases, max((len(k) for k in phrases), default=1)


def showable_text():
    """The list of what we can show, made by code from the stage itself (stagerows and its sets; things.js by the test that holds them equal)."""
    things = ", ".join(_human(n) for n in SR.STAGE_THINGS)
    inset = set()
    for name in SR.catalogue(): inset |= _set_words(name)
    inset = sorted(inset - {_human(n) for n in SR.STAGE_THINGS} - set(SR.catalogue()))
    animals = "; ".join(f"{a}: {', '.join(ds)}" for a, ds in SR.ANIMAL_DEEDS.items())
    return ("WHAT WE CAN SHOW (our stage; a line's seen is made only of these, or the line carries a make): "
            f"things: {things}; in the sets: {', '.join(inset)}; places: {', '.join(SR.catalogue())}; "
            f"people: {', '.join(SR.CAST_TEXT)}, boss (grubb); deeds: {', '.join(SR.ACTIONS)}; "
            f"crowd deeds: {', '.join(SR.CROWD_DEEDS)}; animals: {animals}; inserts: {', '.join(SR.WORDS['insert'])}; "
            f"a number beside: {', '.join(w for w in SR.WORDS['with'] if w)}")


def _tokens(text):
    out, seg = [], 0
    for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)?|\d+(?:[.,:]\d+)*%?|\$|[.!?;,]", str(text or "")):
        tok = m.group(0)
        if tok in ".!?;,":
            seg += 1; continue
        out.append({"w": tok, "low": tok.lower(), "key": _key(tok), "seg": seg, "i": len(out), "proper": tok[:1].isupper()})
    for idx, t in enumerate(out):
        t["seg_start"] = idx == 0 or out[idx - 1]["seg"] != t["seg"]
    for idx, t in enumerate(out):
        t["like"] = any(out[j]["key"] == "like" for j in range(idx) if out[j]["seg"] == t["seg"])
        prev = [out[j] for j in range(max(0, idx - 3), idx) if out[j]["seg"] == t["seg"]]
        t["neg"] = any(p["key"] in NEG or "n't" in p["low"] for p in prev)
        if not t["neg"]:      # "the key is not in your pocket": the denial stands after the thing, over the copula only
            for j in range(idx + 1, min(len(out), idx + 4)):
                if out[j]["seg"] != t["seg"]: break
                if out[j]["key"] in NEG or "n't" in out[j]["low"]:
                    if all(out[x]["key"] in ("is", "are", "was", "were", "be", "been", "being", "has", "have", "had", "do", "does", "did") for x in range(idx + 1, j)):
                        t["neg"] = True; break
    return out


def _cast_of(key):
    key = str(key or "").lower()
    if key in ROLE_PERSON: return ROLE_PERSON[key]
    return key if key in SR.CAST_TEXT else None


def _person_before(tokens, i, line):
    for j in range(i - 1, max(-1, i - 7), -1):
        if tokens[j]["seg"] != tokens[i]["seg"]: break
        k = tokens[j]["key"]
        if _cast_of(k): return _cast_of(k)
        if k in ("you", "your"): return "hero"
        if k in ("he", "she"): return _cast_of(line.get("who")) or (str(line.get("who") or "").lower() or None)
    return _cast_of(line.get("who"))


def _noun_at(tokens, j, vocab):
    """(canonical, owned, kind, end) for a noun phrase at token j..j+1, or None: an own phrase, else the plain words there."""
    if j >= len(tokens): return None
    seg = tokens[j]["seg"]
    for start in (j, j + 1):
        if start >= len(tokens) or tokens[start]["seg"] != seg or tokens[start]["neg"] or tokens[start]["like"]: continue
        for ln in (2, 1):
            if start + ln > len(tokens) or any(tokens[start + x]["seg"] != seg for x in range(ln)): continue
            ph = tuple(tokens[start + x]["key"] for x in range(ln))
            if ph in vocab:
                kind, canon = vocab[ph]
                if kind == "place": return None
                return canon, True, kind, start + ln - 1
    words = []
    for x in range(j, min(len(tokens), j + 2)):
        t = tokens[x]
        if t["seg"] != seg or t["key"] in POSSESSIVE or t["key"] in SKIP_AFTER_SLOT: continue
        if t["key"] in GENERIC or t["key"] in FEELINGS or t["key"] in BODY or t["key"] in PERSON_WORDS or t["key"] in STOP_VERBS or t["key"] in PRONOUNS: break
        if t["proper"] and not t["seg_start"]: break
        words.append(t["key"])
        if len(words) == 1 and x + 1 < len(tokens) and tokens[x + 1]["key"] in ("of", "on", "in", "at", "to", "and", "the"): break
    return (" ".join(words), False, "thing", j + len(words) - 1) if words else None


def _wear_loss(tokens, line, vocab, consumed, out, word0):
    for i, t in enumerate(tokens):
        if i in consumed or t["neg"] or t["like"]: continue
        kind, via_in = None, False
        if t["key"] in WEAR_VERBS: kind = "wear"
        elif t["key"] in LOSS_VERBS: kind = "lost"
        elif t["key"] == "in":
            person = _person_before(tokens, i, line)
            if not person: continue
            kind, via_in = "wear", True
        else: continue
        person = _person_before(tokens, i, line)
        j = i + 1
        while j < len(tokens) and tokens[j]["seg"] == t["seg"] and tokens[j]["key"] in POSSESSIVE: j += 1
        got = _noun_at(tokens, j, vocab)
        if not got: continue
        canon, owned, _k, end = got
        if _human(canon) in SR.catalogue(): continue
        if via_in and not (set(_human(canon).split()) & WEARABLES): continue      # "in the doorway/corridor" is where he stands, not what he wears
        mention = " ".join(tokens[x]["w"] for x in range(j, end + 1))
        out.append({"line": word0[0], "word": i if word0[1] == "say" else 0, "kind": kind, "mention": mention,
                    "canonical": _human(canon), "owned": owned, "person": person, "alts": frozenset((canon,)), "source": word0[1]})
        for x in range(i, end + 1): consumed.add(x)


def _numbers(tokens, consumed, out, line_i, source):
    numwords = getattr(SR, "_NUMWORDS", {})
    for i, t in enumerate(tokens):
        if i in consumed or t["neg"] or t["like"]: continue
        k = t["key"]
        is_digit = bool(re.fullmatch(r"\$?\d+(?:[.,:]\d+)*%?", t["low"]))
        is_word = k in numwords
        if not (is_digit or is_word): continue
        if i and tokens[i - 1]["key"] == "line" and tokens[i - 1]["seg"] == t["seg"]: continue
        following = [tokens[x]["key"] for x in range(i + 1, min(len(tokens), i + 4)) if tokens[x]["seg"] == t["seg"]]
        phrase = " ".join([t["w"]] + [tokens[x]["w"] for x in range(i + 1, min(len(tokens), i + 4)) if tokens[x]["seg"] == t["seg"]])
        prev = tokens[i - 1]["key"] if i and tokens[i - 1]["seg"] == t["seg"] else ""
        if is_digit:
            if not (SR.number_card_ok(phrase) or prev in CODE_PREV): continue
            canon = re.sub(r"^[$]", "", t["low"].strip("%")).replace(",", "")
        else:
            if not following or not (following[0] in UNIT_WORDS or any(f in UNIT_WORDS for f in following) or SR.number_card_ok(phrase) and following[0] in ("old",)): continue
            canon = str(numwords[k])
        out.append({"line": line_i, "word": i if source == "say" else 0, "kind": "number", "mention": t["w"],
                    "canonical": canon, "owned": True, "person": None, "alts": frozenset((canon,)), "source": source})
        consumed.add(i)


def _extract(text, line, line_i, vocab, maxlen, source, allow_unknown=True):
    tokens = _tokens(text); consumed, out = set(), []
    _wear_loss(tokens, line, vocab, consumed, out, (line_i, source))
    _numbers(tokens, consumed, out, line_i, source)
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if i in consumed or t["neg"] or t["like"] or (t["proper"] and not t["seg_start"]):
            i += 1; continue
        hit = None
        for ln in range(min(maxlen, len(tokens) - i), 0, -1):
            if any(tokens[i + x]["seg"] != t["seg"] or (i + x) in consumed for x in range(ln)): continue
            ph = tuple(tokens[i + x]["key"] for x in range(ln))
            if ph in vocab: hit = (ln, vocab[ph]); break
        if hit:
            ln, (kind, canon) = hit
            out.append({"line": line_i, "word": i if source == "say" else 0, "kind": kind,
                        "mention": " ".join(tokens[i + x]["w"] for x in range(ln)), "canonical": canon,
                        "owned": True, "person": None, "alts": frozenset((canon,)), "source": source})
            for x in range(i, i + ln): consumed.add(x)
            i += ln; continue
        i += 1
    for i, t in enumerate(tokens):
        if i in consumed or t["neg"] or t["like"] or (t["proper"] and not t["seg_start"]): continue
        k = t["key"]
        if k in CROWD_SYN:
            out.append({"line": line_i, "word": i if source == "say" else 0, "kind": "crowd", "mention": t["w"],
                        "canonical": CROWD_SYN[k], "owned": True, "person": None, "alts": frozenset((CROWD_SYN[k],)), "source": source}); consumed.add(i)
        elif k in ANIMAL_DEED_SYN:
            out.append({"line": line_i, "word": i if source == "say" else 0, "kind": "animal_deed", "mention": t["w"],
                        "canonical": ANIMAL_DEED_SYN[k], "owned": True, "person": None, "alts": frozenset((ANIMAL_DEED_SYN[k],)), "source": source}); consumed.add(i)
        elif k in ACTIONS_SYN:
            nxt = tokens[i + 1]["key"] if i + 1 < len(tokens) and tokens[i + 1]["seg"] == t["seg"] else ""
            if k.startswith("slip") and nxt == "out": continue      # "it slips out" is said of words, not a fall
            if ACTIONS_SYN[k][0] == "hold" and any(tokens[x]["key"] == "breath" for x in range(i + 1, min(len(tokens), i + 4)) if tokens[x]["seg"] == t["seg"]): continue      # "holds its breath" is a feeling held, no deed to show
            canon, alts = ACTIONS_SYN[k]
            out.append({"line": line_i, "word": i if source == "say" else 0, "kind": "action", "mention": t["w"],
                        "canonical": canon, "owned": True, "person": None, "alts": alts, "source": source}); consumed.add(i)
    if allow_unknown and source == "say":
        _unknown_slots(tokens, line_i, consumed, out)
    return out


def _unknown_at(tokens, j, consumed):
    if j >= len(tokens) or j in consumed: return None
    t = tokens[j]; k = t["key"]
    if t["neg"] or t["like"] or (t["proper"] and not t["seg_start"]): return None
    if k in GENERIC or k in FEELINGS or k in BODY or k in PERSON_WORDS or k in STOP_VERBS or k in ACTIONS_SYN or k in CROWD_SYN or k in POSSESSIVE or k in PRONOUNS or k == "to": return None
    words = [k]
    if j + 1 < len(tokens) and tokens[j + 1]["seg"] == t["seg"]:
        n = tokens[j + 1]["key"]
        if n not in GENERIC and n not in FEELINGS and n not in BODY and n not in PERSON_WORDS and n not in STOP_VERBS and n not in ACTIONS_SYN and n not in POSSESSIVE and n not in ("of", "on", "in", "at", "to", "and", "or", "the", "a", "an"):
            words.append(n)
    return " ".join(words), j + len(words) - 1


def _unknown_slots(tokens, line_i, consumed, out):
    for i, t in enumerate(tokens):
        object_at = None
        if t["key"] in SLOT_VERBS and i not in consumed and not t["neg"] and not t["like"]:
            j = i + 1
            while j < len(tokens) and tokens[j]["seg"] == t["seg"] and tokens[j]["key"] in SKIP_AFTER_SLOT.union({"to", "him", "her", "them", "me", "us"}): j += 1
            object_at = j
        elif t["seg_start"] and t["key"] in ("then", "now", "next", "also") and i + 2 < len(tokens):
            if any(x["key"] in SLOT_VERBS for x in tokens[:i]) and tokens[i + 1]["key"] in QUANT:
                object_at = i + 2
        if object_at is None: continue
        j = object_at
        for _round in range(3):
            while j < len(tokens) and tokens[j]["seg"] == t["seg"] and tokens[j]["key"] in QUANT: j += 1
            got = _unknown_at(tokens, j, consumed)
            if not got: break
            phrase, end = got
            out.append({"line": line_i, "word": j, "kind": "thing", "mention": " ".join(tokens[x]["w"] for x in range(j, end + 1)),
                        "canonical": phrase, "owned": False, "person": None, "alts": frozenset((phrase,)), "source": "say"})
            for x in range(j, end + 1): consumed.add(x)
            j = end + 1
            if j < len(tokens) and tokens[j]["seg"] == t["seg"] and tokens[j]["key"] in ("and", "or"):
                j += 1; continue
            break


def mentions(lines):
    """Every named thing or deed of every line: from "say", and what an own thing or deed its "seen" promises. [{line, word, kind, mention, canonical, owned, person, source}]"""
    vocab, maxlen = _vocab(lines); out = []
    for i, line in enumerate(lines or ()):
        line = line if isinstance(line, dict) else {}
        silent = bool(re.match(r"SILENCE\b", str(line.get("say") or "").strip(), re.I))      # a silence direction is not spoken: its seconds are no spoken number (its seen still promises a picture)
        got = ([] if silent else _extract(str(line.get("say") or ""), line, i, vocab, maxlen, "say")) + _extract(str(line.get("seen") or ""), line, i, vocab, maxlen, "seen", allow_unknown=False)
        seen_keys = set()
        for m in got:
            key = (m["kind"], m["canonical"], m["person"])
            if key in seen_keys: continue
            seen_keys.add(key); out.append(m)
    return out


def _start(row, clock):
    try:
        c = clock["lines"][row["line"]]; first, last = int(c["first"]), int(c["last"])
        k = min(first + int(row.get("word") or 0), last); k = max(k, first)
        return float(clock["words"][k]["t0"])
    except Exception:
        return None


def _intervals(lines, rows, clock=None):
    if clock is None:
        from whatifs import comicwrite as CW
        clock = CW.estimate(lines)
    words = clock.get("words") or []; end = float(words[-1]["t1"]) if words else 0.0
    items = []
    for idx, r in enumerate(rows or ()):
        if not isinstance(r, dict): continue
        a = _start(r, clock)
        if a is not None: items.append([idx, r, a, end])
    items.sort(key=lambda x: (x[2], x[0]))
    for j in range(len(items)):
        if j + 1 < len(items): items[j][3] = max(items[j][2], items[j + 1][2])
    return items, clock, end


def _word_time(m, clock):
    try:
        c = clock["lines"][m["line"]]; k = min(int(c["first"]) + int(m.get("word") or 0), int(c["last"]))
        return float(clock["words"][max(int(c["first"]), k)]["t0"])
    except Exception:
        return 0.0


def _canon(v):
    return _human(SR.thing_name(v)) if isinstance(v, str) and v.strip() else ""


def _row_words(r):
    """(thing canon set, text tokens, who list) of a row, as the drawer would show them."""
    things, texts = set(), []
    for t in r.get("things") or []:
        if isinstance(t, dict):
            if t.get("what"): things.add(_canon(t["what"]))
            if t.get("text"): texts.append(str(t["text"]))
    who = [p for p in r.get("who") or [] if isinstance(p, dict)]
    for p in who:
        for k in ("holds", "target"):
            if p.get(k): things.add(_canon(p[k]))
    cam = r.get("camera") if isinstance(r.get("camera"), dict) else {}
    if cam.get("on") and cam["on"] != "all": things.add(_canon(cam["on"]))
    ins = r.get("insert") if isinstance(r.get("insert"), dict) else None
    if ins:
        if ins.get("what"): things.add(_human(ins["what"]))
        if ins.get("with"): things.add(_human(ins["with"]))
        if ins.get("text"): texts.append(str(ins["text"]))
    of = r.get("set") or r.get("place")
    things |= _set_words(of)
    text_tokens = set()
    for x in texts: text_tokens |= {_key(t["w"]) for t in _tokens(x)}
    return things, text_tokens, who


def _cast_has(person, phrase):
    cast = _cast_of(person)
    if not cast: return False
    text = " ".join(_key(t["w"]) for t in _tokens(SR.CAST_TEXT.get(cast, "")))
    return all(w in text.split() for w in _human(phrase).split()) if phrase else False


def _life_of(r):
    try: return SR.life([r]) if isinstance(r, dict) else {}
    except Exception: return {}


def _matches(m, r, line):
    kind, canon = m["kind"], m["canonical"]
    things, text_tokens, who = _row_words(r)
    if kind in ("thing", "insert"):
        if canon in things: return True
        if canon == "doorway" and things & {"door", "lift", "doorway", "gate", "glass door", "swing doors"}: return True      # a set's door opening drawn is the doorway seen
        if canon.split() and all(w in text_tokens for w in canon.split()): return True
        if any(_cast_has(p.get("person"), canon) for p in who): return True
        if not m["owned"]:
            seen_tokens = {_key(t["w"]) for t in _tokens(str(line.get("seen") or ""))}
            if things & MEDIA and canon.split()[0] in seen_tokens and (things & MEDIA) and any(w in seen_tokens for med in (things & MEDIA) for w in med.split()): return True
        return False
    if kind == "place":
        place_tokens = set(_place_tokens(r.get("place"))) | ({_human(r.get("set"))} if r.get("set") else set())
        ct = canon.split()
        return all(w in place_tokens for w in ct) or str(r.get("set") or "") in ct or canon == _human(r.get("set"))
    if kind == "action":
        if canon == "stand" and who: return True
        if canon == "hold" and any(p.get("holds") for p in who): return True
        acts = {p.get("action") for p in who} | {b.get("action") for b in r.get("beats") or [] if isinstance(b, dict)}
        if acts & m["alts"]: return True
        if {c.get("deed") for c in r.get("crowd") or [] if isinstance(c, dict)} & m["alts"]: return True
        if {a.get("action") for a in r.get("animals") or [] if isinstance(a, dict)} & m["alts"]: return True
        return False
    if kind == "crowd":
        if r.get("crowd") is not None:
            return canon in {c.get("deed") for c in r.get("crowd") or [] if isinstance(c, dict)}
        return canon in {c.get("deed") for c in _life_of(r).get("crowd") or []}
    if kind == "animal":
        animals = [a for a in r.get("animals") or [] if isinstance(a, dict)] or list(_life_of(r).get("animals") or [])
        return canon in {a.get("animal") for a in animals}
    if kind == "animal_deed":
        animals = [a for a in r.get("animals") or [] if isinstance(a, dict)] or list(_life_of(r).get("animals") or [])
        return canon in {a.get("action") for a in animals}
    if kind == "number":
        if canon in text_tokens: return True
        words = [k for k, v in getattr(SR, "_NUMWORDS", {}).items() if float(v) == float(canon) if _is_number(canon)]
        return any(w in text_tokens for w in words)
    if kind == "wear":
        person = m.get("person")
        present = [p for p in who if not person or _cast_of(p.get("person")) == person or str(p.get("person") or "").lower() == str(person).lower()]
        if person and not present: return False
        for p in present or who:
            if canon in {_canon(p.get("holds")), _canon(p.get("target"))}: return True
            if _cast_has(p.get("person"), canon): return True
        return canon in things or (canon.split() and all(w in text_tokens for w in canon.split()))
    if kind == "lost":
        person = m.get("person")
        present = [p for p in who if not person or _cast_of(p.get("person")) == person or str(p.get("person") or "").lower() == str(person).lower()]
        if person and not present: return False
        for p in present or who:
            if canon in {_canon(p.get("holds")), _canon(p.get("target"))} or _cast_has(p.get("person"), canon): return False
        return bool(present or who)
    return False


def _is_number(v):
    try: float(v); return True
    except Exception: return False


def _place_tokens(p):
    return " ".join(re.sub(r"^(?:the|a|an) ", "", " ".join(re.sub(r"[^a-z0-9]+", " ", str(p or "").lower()).split())).split()).split()


def _summary(idx, r):
    bits = []
    for p in r.get("who") or []:
        if isinstance(p, dict):
            b = f"{p.get('person')} {p.get('action') or ''}".strip()
            if p.get("holds"): b += f" holds {p['holds']}"
            bits.append(b)
    for t in r.get("things") or []:
        if isinstance(t, dict) and t.get("what"): bits.append(str(t["what"]) + (f" ({t['text']})" if t.get("text") else ""))
    ins = r.get("insert") if isinstance(r.get("insert"), dict) else None
    if ins: bits.append(f"insert {ins.get('what')} {ins.get('text') or ''}".strip())
    for c in r.get("crowd") or []:
        if isinstance(c, dict): bits.append(f"crowd {c.get('deed')}")
    for a in r.get("animals") or []:
        if isinstance(a, dict): bits.append(f"{a.get('animal')} {a.get('action')}")
    cam = r.get("camera") if isinstance(r.get("camera"), dict) else {}
    return f"row {idx}: " + ("; ".join(bits) if bits else f"camera on {cam.get('on') or 'all'} in {r.get('place') or r.get('set')}")


def _evaluate(lines, rows, clock=None):
    lines = lines or []
    all_mentions = mentions(lines)
    items, clock, _end = _intervals(lines, rows, clock)
    faults, verdicts = [], []
    for m in all_mentions:
        line = lines[m["line"]] if isinstance(lines[m["line"]], dict) else {}
        wt = _word_time(m, clock); win_end = wt + IN_TIME_S
        window = [x for x in items if x[2] <= win_end + 1e-9 and (x[3] > wt + 1e-9 or x[2] == x[3] and wt - 1e-9 <= x[2] <= win_end + 1e-9)]
        seen = any(_matches(m, r, line) for _idx, r, _a, _b in window)
        verdicts.append(seen)
        if seen: continue
        if not m["owned"] and str(line.get("make") or "").strip(): continue
        primary = next((x for x in window if x[2] <= wt < x[3]), None) or (window[0] if window else None)
        if primary is None:
            after = next((x for x in items if x[2] > wt), None)
            primary = after if after and after[2] <= win_end + 1e-9 else None
        shown = _summary(primary[0], primary[1]) if primary else "no shot runs while it is said"
        faults.append({"line": m["line"], "word": m["word"], "said": str(line.get("say") or ""), "shown": shown,
                       "mention": m["mention"], "canonical": m["canonical"], "kind": m["kind"], "owned": m["owned"],
                       "person": m.get("person"), "row": primary[0] if primary else None, "source": m["source"]})
    return all_mentions, verdicts, faults


def said_seen(lines, rows, clock=None):
    """[(line, what is said, what the picture shows) as a dict with the mention and its row] for every named thing or deed not seen in its second. No model is asked."""
    return _evaluate(lines, rows, clock)[2]


def counts(lines, rows, clock=None):
    """(seen, total) of the named things and deeds of the lines."""
    ms, verdicts, _f = _evaluate(lines, rows, clock)
    return sum(1 for v in verdicts if v), len(ms)


def report_text(lines, rows, clock=None):
    seen, total = counts(lines, rows, clock)
    return f"{seen} of {total} named things were seen"


def mend_text(f):
    """The exact row and the thing to put in it, for the shots step's first mend round."""
    row, canon, kind = f.get("row"), f["canonical"], f["kind"]
    if row is None: return f"line {f['line']}: '{f['mention']}' is said and no row runs there: put {canon} in the row of line {f['line']}"
    head = f"row {row}: line {f['line']} says '{f['mention']}' but row {row} shows {f['shown']}: "
    if kind == "action": return head + f"put this deed in row {row}: {canon} (a who action, or a beat)"
    if kind == "place": return head + f"put the {canon} place in row {row}"
    if kind == "crowd": return head + f"put a crowd deed '{canon}' in row {row}"
    if kind == "animal": return head + f"put an animal '{canon}' with its deed in row {row}"
    if kind == "animal_deed": return head + f"put an animal doing '{canon}' in row {row}"
    if kind == "number": return head + f"put a number plate with '{canon}' in row {row}"
    if kind == "wear": return head + f"put {canon} on {f.get('person') or 'the person in the picture'} in row {row} (who holds, or its things)"
    if kind == "lost": return head + f"take {canon} away from {f.get('person') or 'the person in the picture'} in row {row} (show it no longer held or worn)"
    if not f["owned"]: return head + f"put the word '{f['mention']}' on a note or thing in row {row}"
    return head + f"put {canon} in row {row} (in its things, or who holds it)"


def unknown_mentions(lines):
    """The named things we do not own and that carry no make (and are not promised as words/drawing on a thing we own in "seen")."""
    out = []
    for m in mentions(lines):
        if m["owned"]: continue
        line = lines[m["line"]] if isinstance(lines[m["line"]], dict) else {}
        if str(line.get("make") or "").strip(): continue
        seen_tokens = {_key(t["w"]) for t in _tokens(str(line.get("seen") or ""))}
        if m["canonical"].split()[0] in seen_tokens and seen_tokens & {w for med in MEDIA for w in med.split()}: continue
        out.append(m)
    return out


def makes(lines):
    """The lines with a "make", heaviest first (opening, big moments, wishes, jokes), at most MAKES_MOST: [{line, what, place, people, weight}]."""
    out = []
    for i, line in enumerate(lines or ()):
        line = line if isinstance(line, dict) else {}
        mk = line.get("make")
        if mk is None or (isinstance(mk, str) and not mk.strip()): continue
        if isinstance(mk, dict):
            what = str(mk.get("what") or mk.get("sentence") or "").strip(); place = str(mk.get("place") or line.get("place") or "")
            people = mk.get("people") if isinstance(mk.get("people"), list) else [mk.get("people")] if mk.get("people") else []
        else:
            what, place, people = " ".join(str(mk).split()), str(line.get("place") or ""), []
        people = [str(p).strip() for p in people if str(p or "").strip()]
        hay = _human(what + " " + str(line.get("say") or ""))
        for name in SR.CAST_TEXT:
            if re.search(rf"\b{name}\b", hay) and name not in people: people.append(name)
        if ROLE_PERSON.get("boss") not in people and re.search(r"\bboss\b", hay): people.append(ROLE_PERSON["boss"])
        who = _cast_of(line.get("who"))
        if who and who not in people: people.append(who)
        for name in line.get("in_picture") or []:
            c = _cast_of(name)
            if c and c not in people: people.append(c)
        weight = 1
        if line.get("opening"): weight += 100
        if line.get("moment") or line.get("big") or line.get("climax"): weight += 50
        if re.search(r"\b(wish|want|buy|bought|get|gets|if only)\b", hay): weight += 25
        if line.get("power"): weight += 20
        loss = line.get("loss") if isinstance(line.get("loss"), dict) else None
        if loss: weight += 20 if float(loss.get("size") or 0) >= 7 else 10
        if line.get("joke"): weight += 15
        if line.get("hurt"): weight += 10
        if line.get("fact"): weight += 10
        out.append({"line": i, "what": what, "place": place, "people": people, "weight": weight})
    out.sort(key=lambda x: (-x["weight"], x["line"]))
    return out[:MAKES_MOST]
