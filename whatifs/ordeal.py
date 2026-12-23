"""The felt form as ONE ORDEAL (D14): one affliction on one body in eight shots of the library, its writer's order, the counts on the answer, its plan. See docs/CURRENT/SYSTEM.md."""
# FELTK (23 Dec 2026, FELT_MACHINE). He felt the first ten seconds of the film made by hand and only found the rest "better": after them it was a LIST (rain, frost, hail, lightning), each on a fresh
# body. So: MARKS STAY, THE CAMERA STAYS. After the opening one affliction, every clip goes on from the last frames of the one before where it can, every mark stays on him and grows, the worst in the
# last 12%. The older film of 22 to 30 shots (felt.ORDER) stays behind the cell FELT_LONG_ON. Everything downstream reads what the script IS (its field "ordeal"), not the cell.
from __future__ import annotations
import json, os, re
from whatifs import felt as F, kinds as KIN
from whatifs.core import S, log, scrub

SHOTS, WORDS = 8, (70, 90)        # eight clips; at three words a second beside the hush, the hit and the breath: 26 to 33 s
OPENING = 3                       # the first shots: three takes each instead of two (kinds.json "opening"), his face among them
GOES_ON = 3                       # the fewest shots that go on from the last frames of the one before: the camera stays, so do the marks
PEAK = 0.12                       # the worst shot is still on the screen in this last part of the film
THING_LEAST = 0.75                # the share of the shots whose picture or move names the one thing (black shows none)
SEEN_MOST, MOVE_MOST = 32, 24     # words of a picture and of a move: what is over has no room in the order
LOOP_S = 0.8                      # the first clip played backwards at the very end: short, the worst stands to the last breath
KEPT = ("title", "promise", "ordeal", "thing", "flip", "place", "light", "gear", "gauge", "worst", "shots", "facts")      # what the writer writes ...
SHOT = ("kind", "part", "seen", "last", "move", "mark", "from", "to", "sound", "say")                                        # ... and in every shot; the rest of a shot is the code's (carry)
BRIGHT = re.compile(r"\b(?:bands?|stripe\w*|striped|print(?:s|ed)?|logos?|pattern\w*|check(?:s|ed|ered)|plaid|letter(?:s|ing)|white|cream|yellow|orange|pink|red|neon|bright\w*)\b", re.I)      # what a maker of pictures doubles, or what is seen wrong only in the joined film
FEET = re.compile(r"\b(?:boots?|shoes?|sneakers?|trainers?|sandals?|socks?|bare ?foot|bare feet)\b", re.I)
MARKED = r"\b(?:blood\w*|bleed\w*|frost\w*|rime|blister\w*|bruis\w*|(?:turns?|turning|go(?:es)?|going|flush(?:es)?|grows?)(?: \w+)? (?:red|white|blue|black|grey|gray|purple|pale)%s)\b"      # a mark on him in a move
OTHERS = re.compile(r"\b(?:another|a second|the other) (?:man|person|body|figure)\b|\b(?:two|three|several) (?:men|people|figures)\b|\b(?:woman|women|child|children|boys?|girls?|crowd|people|rescuers?|friends?|divers?|doctors?|helpers?)\b", re.I)

def one(sc): return isinstance(sc, dict) and isinstance(sc.get("ordeal"), dict)

ORDER = """\
You write ONE vertical Short of about 30 seconds for the channel [CHANNEL]. It explains nothing for its own sake. ONE thing is done to ONE body - the viewer's - and it only gets worse, from the first frame to the last. A tired stranger watches with a thumb over the screen. He stays only while it happens to HIM.

STEP 1. THE ORDEAL. Whatever the what-if is, it becomes ONE accident happening to one man, in ONE place, on ONE clock that only runs forward. The premise is granted; everything after it is true physics and true medicine. Choose ONE affliction, by its id:
[AFFLICTIONS]
Never a second one: not in a picture, not in a move, not in the voice. A film in which first the rain comes, then the frost, then the hail is a LIST, and a list is what this channel does no more. What a body does under the affliction (gasps, claws, shakes, slips) is no second one.
- what: the affliction in one sentence, as a doctor would say it.
- want: the one thing he fights to reach or keep, near enough to be SEEN.
- line: the point where his body gives up, and what gives up first. No other affliction does exactly this.
- mark: the ONE thing it leaves on his body, in one word (frost, blisters, soot). THE MARKS STAY: what is on him in shot 3 is still on him in shot 8, and there is more of it. The code writes every mark so far into every later picture; you only say what is NEW.
- thing: the one thing outside him that does it or that he fights with (the ice, the cloud, the glass). One or two plain words, the same words every time, and one line of how it looks. "seen" or "move" names it in nearly every shot.

STEP 2. THE SHOTS: exactly 8 shots, in film order. Each is ONE clip of ONE kind. These kinds are proven; there are no others, and you invent none:
[KINDS]
THE CAMERA STAYS: after the opening it does not look for new sights. Take a new picture only when another part of him is losing now; then let the next shots go on from it ("goes-on", at least [GOESON] of the 8).
- Shot 1 opens the film: [OPENERS]. It is ALREADY happening to his body in the very first frame, in bright light. At most [FLIPWORDS] words. Behind them the code puts half a second of near silence. A what-if that can open on neither is not made: then find the accident in it that can.
- Shot 2 is THE HIT, before second 2: what his body was doing turns round completely (he drops - he is thrown up; the breath is driven out of him - it is torn back in). "flip" names it: from and to are one pair of down-up, up-down, forward-back, back-forward, in-out, out-in, and both are said in the pictures or the moves of shots 1 and 2. The first sentence of the voice runs over both shots and ends here: at most 8 words.
- His FACE is seen in one of the first three shots: say what his eyes, his brows and his jaw do. An open mouth alone looks like cheering.
- From shot 3 on EVERY shot is worse than the one before it, because of the one before it. In at least two of them he FIGHTS, does what the viewer would do himself, and it answers.
- THE WORST is the last shot, still on the screen in the last 12% of the film. There is no rescue, no lesson, no calm. Before it the code puts one second without a word.
- seen: at most 30 words, for a maker of pictures who knows nothing of the film. FIRST the part of the body and what is visibly being done to it, then his face if it is in the picture, then the place. One frozen instant in the middle of it. Write him as "the man". One man, never a second person. He is never posed, never standing by, never calm. No text.
- last: only for the kinds that ask for it: what is different in the very same picture at its end, at most 25 words. Empty for every other kind.
- move: at most 20 words: named parts of the body with verbs that hit (jerks, claws, kicks, darts, slams), what the force does to his hair and clothes. The body moves, never the camera. What the affliction leaves on him - frost, blood, a colour of his skin - is never in a move: the pictures show it ("seen", "last", "mark"), and a maker of clips asked for it makes gore.
- mark: from shot 3 on, what the affliction has newly left on him, in at most 10 words, with the word of "mark" in it and the part of the body it is on. Never the same place twice.
- THE MAKER OF PICTURES TAKES EVERY WORD AS IT STANDS: no comparison at all (no "like a", no "the size of"): it is drawn as the thing itself. Never "crack": say breaks, splits, snaps. Never "blue lips". Rain says which way it flies.
- say: the words over the shot, as many as its kind carries; the shot before the worst one carries [BREATH] fewer, for the breath is held at its end. Every shot from the second on ends with the end of a sentence.

STEP 3. THE VOICE: [WORDS] words in all. One person who knows what is about to happen to you and says it a second before it does. Present tense, "you" and "your". The picture shows WHAT happens; the voice says what it means for your next second. A fact is spoken only at the moment it acts on you, and only as what you feel or lose. No advice, no rule, nothing others did elsewhere. At most ONE spoken number. Never "like a", never "imagine", "in fact", "scientists", "also". No question. Short plain words a twelve-year-old knows. One thing the viewer would never guess, true, in the first half; one at the worst. The last sentence is finished, spoken to you.
If a RECIPE from watched breakouts stands below the premise, take its FRAME ONE for shot 1 and its SENTENCE ONE for the first sentence. Its COUNT is not for this film: one ordeal is never a count.

ONE GEAR: what he wears, one line, the same in every picture. Without a reason in the what-if it is: plain dark grey jumper, plain dark trousers, plain black boots. Dark and plain, no band, no stripe, no print, nothing pale: a maker of pictures makes two of each. What is on his feet is always named.
ONE LIGHT: one line, the same in every picture, bright enough for a phone.
ONE GAUGE: one number that runs on the screen and is true for every picture. Its name is one or two short words, at most 14 letters. Each shot gives its value at the start and at the end; it moves one way only.
SOUND: the sound of the thing itself in every shot, at most 5 words.
SAFE: no blood, no open wound, no dead body, nobody who wants to be hurt.

STEP 4. READ IT BACK. With the sound off, does a stranger see ONE man losing ONE fight, and in the last picture everything the earlier ones did to him? If two shots could change places, you have written a list: begin again.

JSON only: {"title": "What if ...?, at most 60 characters, with you or your", "promise": "what it does to you, at most 6 words", "ordeal": {"affliction": "one id of the list", "what": "", "want": "", "line": "", "mark": "one word"}, "thing": {"name": "", "look": "at most 15 words"}, "flip": {"from": "down", "to": "up", "sound": "the sound of the hit, at most 5 words"}, "place": "", "light": "", "gear": "", "gauge": {"name": "", "unit": ""}, "worst": 8, "shots": [{"kind": "", "part": "the part of the body it takes now", "seen": "", "last": "", "move": "", "mark": "", "from": 0, "to": 0, "sound": "", "say": ""}], "facts": [{"said": "the spoken words that claim something", "basis": "why it is true, with its number, at most 25 words"}]}
"worst" is the number of the worst shot.

AN EXAMPLE of the shape. Take how it is BUILT - one affliction, marks that stay, a camera that stays, the worst at the end - and never its event, its thing, its words or its pictures.
[EXAMPLE]
"""
RUBRIC = ("Rank these films for a vertical Short, best first. Each is its shots in order, the spoken words beside them. Judge ONLY these questions: (1) is ONE thing done to ONE body from the first frame to the last, or is it a list of dangers; "
          "(2) does shot 2 turn what his body does round completely; (3) is every shot worse BECAUSE of the one before it, with everything already done to him still on him; (4) is the last shot the worst; "
          "(5) do the words say what it means for your next second, or do they teach; (6) is it true. The films are anonymous; never guess who wrote them.")

def films():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ordeal_offline.json"), encoding="ascii") as f: return json.load(f)

def _kind_line(k):
    w = k["say"]; last = ' Asks for "last".' if k["words"].get("last") else ""; only = f" Only for the affliction {' or '.join(k['only'])}." if k.get("only") else ""
    return f'- "{k["id"]}": {k["name"]} ({w[0]} to {w[1]} words). {k["says"]}{last}{only}'

def brief(avoid=()):
    """The system prompt of an ordeal's writer: ORDER with the library in it, the phrases an AI is known by, and the openers of the last Shorts."""
    from whatifs import core
    from whatifs.data import AI_TELLS
    ks = [KIN.get(n) for n in KIN.names()]; away = [a for a in avoid if a]; o = ORDER
    for k, v in (("[CHANNEL]", core.channel_name()), ("[AFFLICTIONS]", "\n".join(f'- "{a["id"]}": {a["says"]}' for a in KIN.afflictions())), ("[KINDS]", "\n".join(_kind_line(k) for k in ks)), ("[GOESON]", GOES_ON),
                 ("[OPENERS]", " or ".join(f'"{k["id"]}"' for k in ks if k["opener"])), ("[FLIPWORDS]", F.FLIP_WORDS), ("[BREATH]", F.BREATH_WORDS), ("[WORDS]", f"{WORDS[0] + 6} to {WORDS[1] - 6}"), ("[EXAMPLE]", json.dumps(films()[1]))): o = o.replace(k, str(v))
    return o + "\nNever use these phrases: " + ", ".join(AI_TELLS) + "." + ("\nThe last Shorts began with these words; begin and build differently: " + "; ".join(f"'{a}'" for a in away) + "." if away else "")

# ------------------------------------------------------------------ the answer as the road of a Short reads it
def faults(sc):
    p = [] if str(sc.get("title") or "").strip() else ["no title"]; ss = F.shots(sc)
    if len(ss) < 5: return p + [f"{len(ss)} shots"]
    bare = [str(i) for i, s in enumerate(ss, 1) if not str(s.get("kind") or "").strip() or (not str(s.get("seen") or "").strip() and s.get("kind") != "black-gauge")]
    return p + ([f"shot {', '.join(bare)} has no kind or no picture"] if bare else []) + ([] if len(F.text(sc).split()) > 20 else ["no spoken words"])

def carry(sc):
    """The answer with what the code adds and every later step reads. In a shot: its view (one that goes on keeps the view it goes on from), `after` = the shot whose last frames it starts on, `edit` = the
    shot whose picture a look inside is drawn from, `marks` = every mark so far. And `beats`, the voice's lines: a sentence that runs on over two shots is one line."""
    from whatifs.formats import SHORTS
    out, marks, lens, made = [], [], None, None
    for i, s in enumerate(F.shots(sc)):
        k = KIN.get(s.get("kind")) or {}; s = {x: s[x] for x in SHOT if x in s}; m = " ".join(str(s.get("mark") or "").split()); marks = marks + [m] if m else marks
        chain = k.get("start") == "last_frames" and lens is not None; seen = k.get("id") != "black-gauge"
        s.update(rung=i + 1, cam=str(i + 1), view=(out[lens]["view"] if chain else k.get("view") or "medium"), after=lens if chain else None, edit=made if k.get("view") == "inside" else None, marks=list(marks)); out.append(s)
        if seen: lens = i
        if seen and not chain and k.get("view") != "inside": made = i
    b, run = [], []
    for s in out:
        if F.said(s): run.append(s)
        if run and (F.said(run[-1])[-1] in ".!?" or s is out[-1]): b.append({"line": " ".join(F.said(x) for x in run), "picture": str(run[0].get("seen") or run[-1].get("seen") or "").strip() or "black", "figure": True}); run = []
    first, mid, last = SHORTS["D"]["beats"]
    for i, x in enumerate(b): x["role"] = first if not i else last if i == len(b) - 1 else mid
    return dict(sc, shots=out, beats=b, cams_most=F._int(sc.get("cams_most")) or max(SHOTS, F.cams()))

def asked(sc): return json.dumps({k: [{x: s[x] for x in SHOT if x in s} for s in F.shots(sc)] if k == "shots" else sc[k] for k in KEPT if k in sc}, ensure_ascii=False)

def shown(sc):
    return "\n".join(f"{i}. [{s.get('kind')}] {str(s.get('seen') or 'black').strip()}" + (f" -> {str(s.get('last')).strip()}" if str(s.get("last") or "").strip() else "") + f" ({str(s.get('move') or '').strip()}); new on him: {s.get('mark') or 'nothing'} - \"{F.said(s)}\"" for i, s in enumerate(F.shots(sc), 1))

def affliction(sc): return next((a for a in KIN.afflictions() if a["id"] == str((sc.get("ordeal") or {}).get("affliction") or "").strip()), None)

def share(sc):
    """What part of the film is over when its worst shot leaves the screen (0 to 1), before there is a voice."""
    tm, W = F.times(sc), F.worst(sc); return tm[W - 1][1] / (tm[-1][1] + LOOP_S) if 1 <= W <= len(tm) else 0.0

def says(sc):
    ss = F.shots(sc); tm = F.times(sc); a = affliction(sc) or {}
    return (f"one ordeal, {a.get('says')}, on one body in {len(ss)} shots ({', '.join(str(s.get('kind')) for s in ss)}); it turns round at {tm[1][0]:.1f} s; {len(ss[-1].get('marks') or [])} marks stay on him; "
            f"the worst (shot {F.worst(sc)}) on screen to {share(sc):.0%}; about {tm[-1][1]:.0f} s")

def _w(s): return len(F.said(s).split())

def misses(sc):
    """What the writer's answer misses of the ordeal, each in words its one rewrite can follow ([] = every count kept). Pure: the answer alone, no model."""
    ss, p, o = F.shots(sc), [], sc.get("ordeal") or {}; W = F.worst(sc); a = affliction(sc); n_ = len(ss)
    if n_ != SHOTS: p.append(f"the film has {n_} shots (exactly {SHOTS} shots)")
    if n_ < 3: return p
    ks = [KIN.get(s.get("kind")) for s in ss]; K = [k["id"] if k else "" for k in ks]
    for i, k in enumerate(ks, 1):
        if not k: p.append(f"shot {i} asks for the kind '{str(ss[i - 1].get('kind'))[:30]}': there is no such kind (one of {', '.join(KIN.names())})")
    if ks[0] and not ks[0]["opener"]: p.append(f"the film opens on '{K[0]}': it opens on {' or '.join(n for n in KIN.names() if KIN.get(n)['opener'])}, or it is not made")
    # one affliction, one body
    if not a: p.append(f"the affliction '{str(o.get('affliction'))[:30]}' is not on the list (one of {', '.join(x['id'] for x in KIN.afflictions())})")
    else:
        name = {x["id"]: x["says"] for x in KIN.afflictions()}
        for i, s in enumerate(ss, 1):
            more = KIN.found(" . ".join(str(s.get(k) or "") for k in ("seen", "last", "move", "mark", "say"))) - {a["id"]}
            if more: p.append(f"shot {i} brings a second affliction, {' and '.join(sorted(name[x] for x in more))}, beside {a['says']}: one affliction from the first frame to the last")
        more = KIN.found(o.get("what")) - {a["id"]}
        if more: p.append(f"\"what\" names a second affliction: {' and '.join(sorted(name[x] for x in more))}")
    if not str(o.get("what") or "").strip() or not str(o.get("line") or "").strip(): p.append('the ordeal does not say what it does to him ("what") and where his body gives up ("line")')
    two = [f"{i} ('{m.group(0)}')" for i, s in enumerate(ss, 1) for m in [OTHERS.search(" ".join(str(s.get(k) or "") for k in ("seen", "last", "move")))] if m]
    if two: p.append(f"shot {', '.join(two)} shows a second body: he is alone")
    # the marks stay and grow
    w = re.sub(r"[^a-z ]", "", str(o.get("mark") or "").lower()).split(); w = w[-1] if w else ""; root = w[:-1] if w.endswith("s") and not w.endswith("ss") else w
    if not root: p.append('no "mark": the one thing the affliction leaves on his body, in one word')
    had = {}
    for i, s in enumerate(ss, 1):
        m = " ".join(re.findall(r"[a-z0-9]+", str(s.get("mark") or "").lower()))
        if i > 2 and K[i - 1] != "black-gauge" and not m: p.append(f"shot {i} says no new mark: from shot 3 on each one leaves more on him")
        elif i > 2 and m and root and not re.search(rf"\b{root}", m): p.append(f"the mark of shot {i} is not '{w}' ('{str(s.get('mark'))[:50]}'): one kind of mark, and more of it")
        if m and m in had: p.append(f"shot {i} says the same mark as shot {had[m]}: a new place on him, or more of it")
        elif m: had[m] = i
    # what the makers cannot take
    for i, s in enumerate(ss, 1):
        bad = [f"{r}" for k, how in (("seen", "edit" if K[i - 1] == "cut-open" else "picture"), ("last", "edit"), ("move", "move"), ("mark", "picture")) for r in KIN.refused(s.get(k), how)]
        if bad: p.append(f"shot {i} holds a refused word: {'; '.join(dict.fromkeys(bad))}")
        m = re.search(MARKED % (rf"|{root}\w*" if root else ""), str(s.get("move") or ""), re.I)
        if m: p.append(f"the move of shot {i} asks for a mark on him ('{m.group(0)}'): the pictures show it, never a move")
        long_ = [f"{k} has {len(str(s.get(k) or '').split())} words (at most {most})" for k, most in (("seen", SEEN_MOST), ("last", SEEN_MOST), ("move", MOVE_MOST)) if len(str(s.get(k) or "").split()) > most]
        if long_: p.append(f"shot {i}: {'; '.join(long_)}")
        c = F.CALM.search(str(s.get("seen") or ""))
        if c: p.append(f"shot {i} shows him posed or calm ('{c.group(0)}'): say what is done to him in that instant")
        if ks[i - 1] and ks[i - 1]["by"] == "clip" and not str(s.get("move") or "").strip(): p.append(f"shot {i} has no move")
        if K[i - 1] != "black-gauge" and not (F.BODY.search(str(s.get("seen") or "")) or F.ORGANS.search(str(s.get("seen") or ""))): p.append(f"shot {i} shows nothing of his body")
        if ks[i - 1] and ks[i - 1]["words"].get("last") and not str(s.get("last") or "").strip(): p.append(f"shot {i} ('{K[i - 1]}') does not say what is different in its last picture (\"last\")")
    bad = [f"{k}: {'; '.join(KIN.refused(v))}" for k, v in (("gear", sc.get("gear")), ("place", sc.get("place")), ("light", sc.get("light")), ("thing", F.thing(sc)["look"])) if KIN.refused(v)]
    if bad: p.append("a refused word in " + "; ".join(bad))
    # the kinds' own rules
    late = [i for i, k in enumerate(K, 1) if k == "own-legs" and i > 1]
    if late: p.append(f"shot {late[0]} is own-legs: only the first shot is")
    if K.count("cut-open") > 1: p.append(f"{K.count('cut-open')} shots look inside: one look inside a film, where it is the answer")
    if "cut-open" in K[:OPENING]: p.append(f"shot {K.index('cut-open') + 1} looks inside him: not in the first {OPENING} shots")
    if K.count("black-gauge") > 1 or K[0] == "black-gauge" or (0 < W <= n_ and K[W - 1] == "black-gauge"): p.append("black shows nothing of him: once in a film at most, never the first shot, never the worst")
    if K.count("goes-on") < GOES_ON: p.append(f"{K.count('goes-on')} shots are goes-on (at least {GOES_ON}): the camera stays and the clip before runs on")
    for i, s in enumerate(ss, 1):
        k = ks[i - 1]
        if not k: continue
        if k.get("only") and a and a["id"] not in k["only"]: p.append(f"shot {i} is a {k['id']}: only for an affliction that strikes through him ({', '.join(k['only'])}), not for {a['says']}")
        if k["start"] == "last_frames":
            before = s.get("after"); b = K[before] if isinstance(before, int) else ""
            if b in ("", "cut-open", "own-legs"): p.append(f"shot {i} goes on from " + ("nothing" if not b else "the look inside" if b == "cut-open" else "his own legs, which the code draws") + ": it needs a clip of him before it")
        most = k["say"][1] - (F.BREATH_WORDS if i == W - 1 and k["by"] == "clip" else 0)
        if not k["say"][0] <= _w(s) <= most and not (i == 1 and _w(s) < k["say"][0] and _w(s)): p.append(f"shot {i} has {_w(s)} words (a {k['id']} carries at least {k['say'][0]}, at most {most}{', the breath before the worst counted' if most < k['say'][1] else ''})")
    # the hit by second two, his face
    f = F._dict(sc.get("flip")); x, y = (" ".join(str(f.get(k) or "").lower().split())[:20] for k in ("from", "to")); way = lambda s: f"{s.get('seen') or ''} {s.get('move') or ''}"
    if F.TURNED.get(x) != y: p.append(f"the hit goes from '{x}' to '{y}': no full reversal (from and to are one pair of {', '.join(f'{k}-{v}' for k, v in F.TURNED.items())})")
    else:
        if not F.WAY[x].search(way(ss[0])): p.append(f"shot 1 does not say that his body goes {x}")
        if not F.WAY[y].search(way(ss[1])): p.append(f"shot 2 is the hit and does not say that his body goes {y}")
    tm = F.times(sc)
    if tm[1][0] > F.FLIP_BY + 0.05: p.append(f"the hit comes at {tm[1][0]:.1f} s (by {F.FLIP_BY:g} s): at most {F.FLIP_WORDS} words over shot 1")
    if not any(s.get("view") in ("medium", "extreme-close") and F.FACE.search(str(s.get("seen") or "")) for s in ss[:OPENING]): p.append(f"none of the first {OPENING} shots shows his face (what his eyes and his jaw do)")
    # the worst at the very end
    if not 1 <= W <= n_: p.append("the worst shot is not named")
    elif share(sc) < 1 - PEAK: p.append(f"the worst is shot {W} and it leaves the screen when {share(sc):.0%} of the film is over: the worst shot is still on it in the last {PEAK:.0%} (make it the last shot)")
    # the one thing, the gear, the gauge
    t = F.thing(sc); lit = [i for i, k in enumerate(K) if k != "black-gauge"]; n = sum(F.names(sc, ss[i]) for i in lit)
    if not t["name"] or len(t["name"].split()) > 3: p.append('no "thing": the one thing outside him that does it, in one or two words')
    elif n < THING_LEAST * len(lit): p.append(f"'{t['name']}', the one thing of the film, is named in {n} of {len(lit)} shots (at least {THING_LEAST:.0%}): name it in \"seen\" or \"move\" of shot {', '.join(str(i + 1) for i in lit if not F.names(sc, ss[i]))}")
    gear = str(sc.get("gear") or "").lower(); other = sorted({x.group(0).lower() for s in ss for x in F.CLOTHES.finditer(f"{s.get('seen') or ''} {s.get('last') or ''}") if x.group(0).lower().rstrip("s") not in gear})
    if not gear.strip(): p.append("no gear: one line of what he wears, the same from first to last")
    elif other: p.append(f"a picture dresses him in what the gear does not name: {', '.join(other[:5])}")
    m = [x.group(0) for x in BRIGHT.finditer(gear)]
    if m: p.append(f"the gear is not dark and plain ('{', '.join(m)}')")
    if gear.strip() and not FEET.search(gear): p.append("the gear does not say what is on his feet")
    if not str(sc.get("light") or "").strip(): p.append("no light: one line, the same in every picture")
    vals = [F._num(s.get(k)) for s in ss for k in ("from", "to")]; g = str(F._dict(sc.get("gauge")).get("name") or "").strip()
    if not g or len(g) > F.GAUGE_NAME: p.append(f"the gauge has no name of at most {F.GAUGE_NAME} letters")
    if None in vals: p.append("a shot has no gauge value at its start or its end (numbers only)")
    elif vals[-1] == vals[0] or any((y < x) if vals[-1] >= vals[0] else (y > x) for x, y in zip(vals, vals[1:])): p.append("the gauge does not move one way from the first shot to the last")
    # the voice
    m = F.SIMILE.search(F.text(sc)); n = len(F.text(sc).split()); hook = len((F.sentences(sc) or [""])[0].split()); run = [str(i) for i, s in enumerate(ss, 1) if i > 1 and F.said(s) and F.said(s)[-1] not in ".!?"]
    if m: p.append(f"the voice says '{m.group(0)}': no comparison, say the thing itself")
    if not WORDS[0] <= n <= WORDS[1]: p.append(f"the voice has {n} words, about {tm[-1][1]:.0f} s ({WORDS[0]} to {WORDS[1]} words)")
    if hook > F.HOOK_WORDS: p.append(f"the first sentence has {hook} words (at most {F.HOOK_WORDS})")
    if run: p.append(f"shot {', '.join(run)} ends inside a sentence: only the first shot does")
    return p

# ------------------------------------------------------------------ the plan: eight shots on the real voice (shorts2.plan)
def _parts(t): return {m.group(0).lower().rstrip("s") for m in F.BODY.finditer(str(t or ""))}
def with_marks(s, k):
    """What the maker of its picture is asked for: what is seen, and every mark that is on him by then - in a close-up those on what it shows, and the newest. A shot that changes (last) begins before its own mark."""
    seen = str(s.get("seen") or "").strip(); had = list(s.get("marks") or []); own = " ".join(str(s.get("mark") or "").split())
    if k["words"].get("last") and own and had and had[-1] == own: had = had[:-1]
    if s.get("view") == "extreme-close": had = [m for m in had if _parts(m) & _parts(seen) or m is had[-1]]
    return seen + (f"{'' if seen.endswith(('.', '!')) else '.'} On him already: {'; '.join(had)}." if had and seen and s.get("view") != "inside" else "")

def outside(shots_, s):
    """A look inside that no eye passed: the shot goes on from the clip before it instead - the camera stays with him, one more of the usual kind."""
    a = next(x for x in reversed(shots_[:s["i"]]) if x.get("src") != "same"); s.pop("inside", None); s.pop("edit", None)
    s.update(kind="goes-on", src="chain", after=a["i"], camera=KIN.camera(KIN.get("goes-on"), a["camera"]), picture=a["picture"], felt=dict(s["felt"], view=a["felt"]["view"]))

LEN = (22.0, 36.0)                # the seconds aimed at: what the money and the voice job count with (the voice is measured before its silences are made); the finished length is recorded (felt.held)

def plan(sc, tl, fmt="D"):
    """The pictures of an ordeal, by code from its shots and the REAL voice timeline (no model, nothing paid): every shot is one clip of its kind; one that goes on starts on the last frames of the clip
    before it and its camera begins where that one's ended; black is the clip before it with the light out; the loop is the first clip played backwards, short."""
    from whatifs import formats as FMT, looks as LK, shortab as AB
    ss, f, clip = F.shots(sc), FMT.SHORTS[fmt], LK.clip_s(); tm = F.heard(sc, tl); total = tm[-1][1]; W = F.worst(sc); th = F.thing(sc); roles = f["beats"]; o = sc["ordeal"]
    loop_at = round(max(tm[-1][0] + F.END_S, total - LOOP_S), 2); tm[-1] = (tm[-1][0], loop_at); ws = F._spoken(tl); out, take = [], -1
    for i, (s, (a, b)) in enumerate(zip(ss, tm)):
        k = KIN.get(s["kind"]); n = s.get("after"); dark = k["id"] == "black-gauge"; chain = isinstance(n, int) and not dark; prev = out[-1]["i"] if out else None
        if not (chain and prev == n): take += 1                  # a take on the screen: everything the camera shows without a cut
        x = {"i": i, "beat": i, "scene": take, "type": "kling", "src": "same" if dark else "chain" if chain else "picture", "start": a, "end": b, "picture": with_marks(s, k), "seen": str(s.get("seen") or "").strip(), "said": F.said(s), "frame": "wide", "body": True,
             "sight": True, "view": "close", "label": "", "role": roles[0] if not i else roles[2] if i == len(ss) - 1 else roles[1], "figure": True, "cam": str(i + 1), "buy": 0 if dark else clip, "slow": round(max(1.0, (b - a) / clip), 4),
             "kind": k["id"], "take": take, "marks": s.get("marks") or [], "last": str(s.get("last") or "").strip(), "camera": KIN.camera(k, out[n]["camera"] if chain else None), "scene_s": round(b - a, 2), "maker": "paid",
             "moves": [m for m in [str(s.get("move") or "").strip().rstrip(".")] if m],
             "felt": {"view": s.get("view"), "force": str(o.get("what") or "").strip(), "part": str(s.get("part") or "").strip(), "light": str(sc.get("light") or "").strip(), "gear": str(sc.get("gear") or "").strip(), "worn": "", "place": str(sc.get("place") or "").strip(),
                      "thing": f"The {th['name'].removeprefix('the ').removeprefix('The ')}: {th['look']}" if th["look"] and F.names(sc, s) else ""}}
        if chain: x["after"] = n
        if dark: of = next(j for j in range(i - 1, -1, -1) if out[j]["src"] != "same"); x.update(of=of, part=1, at=0.0, zoom=1.0, slow=out[of]["slow"], picture=out[of]["picture"]); [x.pop(q) for q in ("moves", "scene_s", "maker")]
        if s.get("edit") is not None and k["view"] == "inside": x.update(edit=s["edit"], inside={"what": str(o.get("what") or "").strip()})
        out.append(x)
    out.append({"i": len(out), "beat": out[-1]["beat"], "scene": out[-1]["scene"], "type": "kling", "src": "loop", "loop": True, "start": loop_at, "end": total, "picture": out[0]["picture"], "said": "", "frame": "wide", "body": False, "sight": True, "buy": 0,
                "label": "", "role": out[-1]["role"], "cam": "loop", "felt": out[0]["felt"], "slow": round(max(1.0, (total - loop_at) / clip), 4)})
    sc_ = []
    for t in range(take + 1):
        mine = [x for x in out[:-1] if x["take"] == t]; sc_.append({"start": mine[0]["start"], "end": mine[-1]["end"], "label": "", "role": mine[0]["role"]})
    k = F.breath_at(sc); j = min(len(ws) - 1, max(1, round((k or 1) * len(ws) / max(1, len(F.text(sc).split()))))) if ws else 0; hole = [round(ws[j - 1][1], 3), round(ws[j][0], 3)] if k and ws else None
    early = [x for x in out[:-1] if x["src"] in ("picture", "chain") and not x.get("inside") and x["start"] < S("SHORT_OPEN_S", float) - 1e-6]; own = [x for x in out[:-1] if x["src"] in ("picture", "chain")]; hit = F._hit(sc, tl, tm, ss[0].get("sound"))
    if hit and S("FELT_STATES_ON", bool) and F._dict(sc.get("flip")).get("from") == "down" and out[hit["shot"] - 1]["kind"] != "own-legs": out[hit["shot"] - 1]["fall"] = True      # no maker lets a body fall on time: the code goes into the dark (takes.cut)
    pl = {"format": fmt, "seconds": total, "shots": out, "scenes": sc_, "loop_at": loop_at, "top_s": F.TOP_S,
          "felt": {"ordeal": str(o.get("affliction") or ""), "worst": W, "thing": th["name"], **({"flip": hit} if hit else {}), **({"hole": hole} if hole else {}), "gauge": sc.get("gauge") or {},
                   "rungs": [{"from": s.get("from"), "to": s.get("to"), "fx": "all-black" if s["kind"] == "black-gauge" else "none", "sound": s.get("sound") or KIN.get(s["kind"])["sound"]} for s in ss]},
          "captions": {"on": True, "margin": float(f.get("caption_margin") or S("REEL_CAPTION_MARGIN_PCT", float)), "words": int(f.get("caption_words") or 1)}, "promise": {"text": " ".join(str(sc.get("promise") or "").split()), "at": 0.0},
          "verdict": "", "open": {"clips": len(early), "pictures": sum(1 for x in early if x["src"] == "picture"), "target": AB.OPEN_TARGET, "all": len(own)}}
    return dict(pl, sounds=F.sounds(out, pl, fmt, total, sc.get("place")))


# ---------------------------------------------------------------- 5: his body in the sound
BREATH = "[exhales] hah. [exhales] hah. [exhales] huh. [exhales] hah! [exhales] huh! [exhales] hah! [exhales] hah!! [exhales] huh!!"      # a man out of breath, harder and harder; the tags are eleven.TAGS_USED (on the model's own list)
WET = re.compile(r"\bunder ?water\b|\b(?:under|beneath|below) the (?:ice|water|surface)\b|\bwater (?:\w+ ){0,3}over (?:his|the man's) (?:\w+ ){0,3}(?:face|mouth|nose|head)\b", re.I)

def wet(pl):
    """[(from, to)] of the shots in which his face is under water: there no breath is heard, his heart alone."""
    return [(float(s["start"]), float(s["end"])) for s in (pl or {}).get("shots") or [] if s.get("src") != "loop" and WET.search(f"{s.get('picture') or ''} . {' . '.join(s.get('moves') or [])}")]

def breathing(fmt): return F.on(fmt) and not S("FELT_LONG_ON", bool) and S("FELT_BREATH_ON", bool)

def breath(wd, ep):
    """The file of the ONE breath take a film buys from its own voice's seller ('' = none: the cell is off, that voice cannot breathe, no money, no answer, nothing in it). Never a second one for the same film."""
    from whatifs import bodytrack as BT, eleven as EL, looks as LK
    import soundfile as sf
    p = os.path.join(wd, "breath.wav")
    if not breathing("D"): return ""
    if os.path.exists(p): return p
    try:
        kind, name = LK.voice_pick()
        if LK.VOICE_KINDS.get(kind, ("",))[:2] != ("eleven", "v4"): raise ValueError(f"the voice of cell SHORT_VOICE_D ({kind}) reads no breath")
        with LK.voice_force("D"): x, _w, _hit = EL.speak(BREATH, name, EL.model_id(), 11, episode=ep, only=True)
        if not BT.breaths(x, EL.SR): raise ValueError("no single breath was found in the take")
        sf.write(p, x, EL.SR); return p
    except Exception as e: log(f"Short {ep}: no breath was bought for it ({type(e).__name__}: {scrub(e)[:160]}): his heart alone is under the film", "WARN", ep); return ""

def body(bed, pl, tl, wd, ep):
    """The bed's file with his body in it: his heart by code (Rs 0), rising to the worst shot, and his breath when one was bought. No breath is made of noise. Laid before the cues and the held second, which stays silent."""
    from whatifs import bodytrack as BT
    f = pl["felt"]; ss = pl["shots"]; w = ss[int(f.get("worst") or len(ss)) - 1]; h = F.hole(pl); u = (f.get("flip") or {}).get("hush"); take = breath(wd, ep) or None
    return BT.add(bed, os.path.join(wd, "bed_body.wav"), (w["start"], w["end"]), hush=[tuple(x) for x in (u, h) if x], held=wet(pl) if take else [(0.0, float(pl["seconds"]) + 1)],
                  words=[(float(x["start"]), float(x["end"])) for x in (tl or {}).get("units") or []], take=take)
