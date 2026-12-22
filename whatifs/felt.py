"""The felt form (D14): a Short that is one thing done to one body and grows worse - its writer's order, the counts on the answer, its plan. See docs/CURRENT/SYSTEM.md."""
# FELT_BRIEF (23 Dec 2026). The owner watched our first whole Short and felt nothing: fourteen facts read over fourteen posed pictures, as form D's order asked. With FELT_FORM_ON a form-D
# Short is written another way: first a BODY LADDER (one force, one place, one clock, each rung worse because of the one before), then its SHOTS. Code counts the answer (misses), makes the
# pictures' orders, the clips, the gauge, the effects and the sound cues from it. FELT_FORM_ON FALSE (as it ships): nothing here is asked, form D is as it was.
from __future__ import annotations
import json, re, statistics
from whatifs.core import S

VIEWS = ("own-eyes-down", "own-eyes-up", "own-hands", "extreme-close", "medium", "tiny-in-wide")
OWN_EYES = VIEWS[:3]
FX = ("none", "darken", "flash", "black", "tunnel", "shake")      # the closed list of effects: all by code, Rs 0
RUNGS, SHOTS, WORDS = (6, 8), (22, 30), (144, 172)                # the words: 48 to 57 s at the voice's 3 words a second (144 = the least form D's own band asks for, formats.word_band), the held breath beside them
SAY_MOST, HOOK_WORDS = 8, 10
OWN_LEAST, CLOSE_LEAST, BARE_MOST, BARE_S = 4, 4, 2, 2.0
WORST_AT = (0.60, 0.75)
BREATH_S = 0.9                    # the one shot without words, right before the worst rung
CAMS = 2                          # the most camera places a rung has: each is ONE picture and ONE clip
CAM_WORDS = 13                    # the most words over one camera's shots together: about 4.4 s, inside a clip of 5 s
TOKENS = 8000                     # the answer's room: the six answers of 22 Dec were 18,000 to 19,000 characters
KEPT = ("title", "promise", "event", "place", "gear", "gauge", "worst", "rungs", "shots", "facts")      # what the writer writes; `beats` is the code's (carry)
PARTS = ("arms?|hands?|palms?|fists?|fingers?|fingertips?|thumbs?|knuckles?|wrists?|elbows?|shoulders?|legs?|thighs?|knees?|shins?|calf|calves|ankles?|foot|feet|toes?|heels?|soles?|hips?|waist|belly|stomach|"
         "chest|ribs?|ribcage|back|spine|neck|throat|jaw|chin|mouth|lips?|teeth|tongue|nose|nostrils?|cheeks?|ears?|eardrums?|eyes?|eyelids?|eyelashes|lashes|pupils?|brows?|forehead|temples?|face|head|hair|skin|veins?|"
         "heart|lungs?|body|limbs?|torso|breath")
BODY = re.compile(rf"\b(?:man|man's|he|him|his|{PARTS})\b", re.I)
CALM = re.compile(r"\b(?:calm(?:ly)?|relaxed|posing|poses|posed|smil(?:es?|ing)|grin(?:s|ning)?|peaceful(?:ly)?|serene(?:ly)?|resting|looking at the camera|looks at the camera)\b", re.I)
SIMILE = re.compile(r"\b(?:like (?:a|an|the)|as if|as though)\b", re.I)
CLOTHES = re.compile(r"\b(?:rain ?coat|coat|jacket|hoodie|sweater|jumper|suit|spacesuit|wetsuit|helmet|gloves?|boots?|sandals?|jeans|trousers|pants|shorts|t-shirt|shirt|tie|scarf|hat|cap|mask|goggles|glasses|vest|uniform|"
                     r"dress|robe|harness|backpack|sneakers|trainers|shoes?|socks?)\b", re.I)


def on(fmt="D"):
    """Is this Short made in the felt form? Only form D, only with the cell FELT_FORM_ON (ships FALSE)."""
    return str(fmt or "") == "D" and S("FELT_FORM_ON", bool)

def rungs(sc): return [r for r in (sc or {}).get("rungs") or [] if isinstance(r, dict)]
def shots(sc): return [s for s in (sc or {}).get("shots") or [] if isinstance(s, dict)]
def said(s): return " ".join(str(s.get("say") or "").split())
def _int(v):
    try: return int(float(v))
    except (TypeError, ValueError): return 0
def _num(v):
    try: return float(str(v).replace(",", ""))
    except (TypeError, ValueError): return None
def worst(sc): return _int((sc or {}).get("worst"))

def wps():
    from whatifs.org.shortseat import _wps
    return _wps()

def times(sc):
    """[(start, end)] of the shots before there is a voice: each shot's words at the guide's pace, the held breath BREATH_S."""
    out, t, w = [], 0.0, wps()
    for s in shots(sc):
        n = len(said(s).split()); e = t + (n / w if n else BREATH_S); out.append((round(t, 3), round(e, 3))); t = e
    return out

# ------------------------------------------------------------------ the writer's order (FELT_BRIEF point 7: tried on six topics by writers who saw nothing else; DUET/felt/)
ORDER = """\
You write ONE vertical Short of 45 to 60 seconds for the channel Reality on Trial. It explains nothing for its own sake. It is ONE thing being done to ONE body - the viewer's - and it gets worse until it nearly ends him. A tired stranger watches with his thumb over the screen. He stays only while he feels it in his own body and fears what comes next.

STEP 1. THE EVENT. Whatever the what-if is - a fall, a place, a size, a loss, a whole world changed - it becomes ONE accident happening to one man, in ONE place, on ONE clock that only runs forward. If the what-if is a state ("you are ...", "there is no ..."), film the minutes in which it is done to him, while it grows. The premise is granted; everything after it is true physics and true medicine. Decide, one sentence each:
- force: the ONE thing that gets at his body (weight, cold, pressure, suction, heat, lost air, speed). The whole film is this one force growing. A second danger may come only because the first one brought it.
- want: the one thing he fights to reach or do, near enough to be SEEN in the pictures (a ladder, a hatch, a handle, the surface, his next breath).
- trap: why the thing everybody would do makes it worse.
- line: the point where his body gives up. It is what THIS force does to a body and no other force does: "he cannot breathe" is not enough, say what stops the breath and how it looks. The voice names it inside the first 12 seconds, so that the viewer waits for it.

STEP 2. THE BODY LADDER, before any spoken word: 6 to 8 RUNGS. The force travels through his body toward what he cannot live without: first a foot, the skin, the fingers, at the end what the line names. Every rung begins with something he still has and ends with it gone. Rung after rung happens BECAUSE of the one before: that cause is the field "worse". THE SWAP TEST: if two rungs could change places and the film still made sense, you have written a list of facts - begin again. THE PICTURE TEST: every rung puts his body in a posture it has not been in before; two rungs with the same picture are one rung.
In at least three rungs he FIGHTS, does what the viewer would do himself, and the force answers (field "fight"). THE TURN: at 35 to 45% of the film his best try seems to work, and it is the very thing that takes away his way out; say it in at most eight words, with nothing explained ("The light is behind you.").
The worst rung is where the line is crossed: it starts at 60 to 75% of the film. After it comes ONE rung of release: the force lets go of him through something the film has already shown, never through helpers from nowhere, and we see what it left on his body - the gasp, the shaking, the marks. No smile, no calm, no lesson.

STEP 3. THE SHOTS: 28 to 30, in film order, about 1.7 seconds each. A shot is what the screen shows while a few words are spoken.
- Shot 1: the force is ALREADY acting on him, in daylight or bright light, and the thing or his body moves in the first second. Never the calm before, never a man looking at it.
- view, one of: own-eyes-down (his own legs and feet below us), own-eyes-up, own-hands (his own hands before our eyes), extreme-close (one part of him fills the screen: an eye, the mouth, fingers, a foot), medium (the man from the waist or knees up), tiny-in-wide (the man very small in the thing that has him). At least 6 own-eyes shots and at least 5 extreme-close. At most 2 shots without any of his body.
- cam: each rung has two camera places, seldom one, named by the rung's number and a letter (3a, 3b). Cut back and forth between them: his hands, his face, his hands again. All shots of one cam are ONE unbroken take of at most 4 seconds, so together they carry at most 12 words, and the later picture is what the same camera sees a second or two later: his body only got there by the "move" of the shot before.
- seen: at most 30 words, for a maker of pictures who knows nothing of the film. FIRST the part of the body and what the force is visibly doing to it (corn packed tight around both thighs, his fists pulling at one knee), then his face if it is in the picture, then the place. One frozen instant in the middle of the action. He is never posed, never standing by, never calm. When the thing covers him, stay on the part that is still out; never a cut-open view. One man, never a second person. No text. Write him as "the man", or as "my hands", "my legs" in an own-eyes shot, and call what he wears by the gear's own words.
- move: at most 12 words, one physical motion that goes on from that picture and is seen within half a second. The body or the force moves, never the camera.
- say: 0 to 7 words. A sentence runs on over two or three shots: cut in the middle of it, so that the next picture brings the word that hurts. At least half of the shots carry 3 to 5 words. Exactly ONE shot has no words: the last one before the worst rung, a held breath.

STEP 4. THE VOICE: 146 to 160 words in all. One person who knows what is about to happen to you and says it a second before it does. Present tense, "you" and "your". Every sentence has your body in it, or the thing that is on its way to it. The picture shows WHAT happens; the voice says what it means for your next second: a line that only repeats the picture is cut. Everything the voice names is in the picture or comes into it next: no advice, no rule, nothing that others did elsewhere. A fact is spoken only at the moment it acts on you, and only as what you feel or lose. So: not "the pressure is 100 times higher" but "your chest cannot push back any more". At most ONE spoken number. Never "like a", never "imagine", "in fact", "scientists", "also", "did you know". No question except the title. Short plain words a twelve-year-old knows. Short sentences and long ones change places; the shortest stand where it hurts most. Two moments the viewer would never guess, both true: one before the middle, one at or after the worst rung.
The first sentence is a statement of at most 10 words, spoken over shots 1 and 2: the condition and what it does to YOU that nobody would guess, never how it ends. The last sentence is finished, spoken to you, and sends the viewer back to shot 1.
Never use these phrases: delve, buckle up, here's the thing, but here's the catch, let that sink in, mind-blowing.
If a RECIPE from watched breakouts stands below the premise, take its FRAME ONE for shot 1, its SENTENCE ONE for the first sentence, its SURPRISE for one of the two moments and its END for the last line. Its COUNT is not for this film: one event is never a count.

ONE GEAR: "gear" is what he wears and carries, one line, the same from the first picture to the last. Without a reason in the what-if it is: orange T-shirt with one broad white band, navy knee-length shorts, white sneakers. A rung only says what has happened to it (soaked, torn, frosted).
ONE GAUGE: one number that runs on the screen and is true for every picture (height, depth, minutes, the level on his body). Each rung gives its value at the start and at the end; it moves one way only until the release.
FX, one a rung: none, darken, flash, black, tunnel or shake. SOUND, one a rung: the sound of the force itself, at most 5 words.
SAFE: no blood, no open wound, no dead body, nobody who wants to be hurt.

STEP 5. READ IT BACK before you answer. With the sound off, does a stranger see one man losing one fight, worse in every picture? With the picture off, is something happening to him, or is he being taught? Wherever he is being taught, change it. Where would your own thumb move? Change that rung.

JSON only: {"title": "What if ...?, at most 60 characters, with you or your", "promise": "the thing and what it does, at most 6 words", "event": {"force": "", "want": "", "trap": "", "line": ""}, "place": "", "gear": "", "gauge": {"name": "", "unit": ""}, "worst": 0, "rungs": [{"n": 1, "force": "what the force does now", "part": "the part of the body it takes", "seen": "what we see of it on him", "fight": "what he does and what the force answers, or empty", "worse": "because of the rung before: ...", "light": "the light of every picture of this rung", "gear": "what has happened to the gear", "from": 0, "to": 0, "fx": "none", "sound": ""}], "shots": [{"rung": 1, "cam": "1a", "view": "", "seen": "", "move": "", "say": ""}], "facts": [{"said": "the spoken words that claim something", "basis": "why it is true, with its number, at most 25 words"}]}
"worst" is the number n of the worst rung.
"""
RUBRIC = ("Rank these films for a vertical Short, best first, as a tired viewer with a thumb over the screen. Each is its pictures in order, the spoken words beside them. Judge ONLY what you would feel in your own body: "
          "(1) is something being done to a body in the first two seconds; (2) is it ONE event that grows, every picture worse BECAUSE of the one before, or a list; (3) at which second would your thumb move - later is better, never is best; "
          "(4) does the worst moment turn your stomach; (5) do the words say what it means for you, or teach; (6) is it true. The films are anonymous; never guess who wrote them.")

def brief(avoid=()):
    """The system prompt of a felt Short's writer: ORDER, the phrases an AI is known by, and the openers of the last Shorts."""
    from whatifs.data import AI_TELLS
    away = [a for a in avoid if a]
    return ORDER + "\nNever use these phrases: " + ", ".join(AI_TELLS) + "." + ("\nThe last Shorts began with these words; begin and build differently: " + "; ".join(f"'{a}'" for a in away) + "." if away else "")

# ------------------------------------------------------------------ the answer as the road of a Short reads it
def faults(sc):
    """Has the answer the SHAPE that was asked for? [] = yes (shorts2.valid)."""
    if not isinstance(sc, dict): return ["not an object"]
    p = [] if str(sc.get("title") or "").strip() else ["no title"]
    if len(rungs(sc)) < 3 or len(shots(sc)) < 8: return p + [f"{len(rungs(sc))} rungs, {len(shots(sc))} shots"]
    bare = [str(i) for i, s in enumerate(shots(sc), 1) if not str(s.get("seen") or "").strip() or not _int(s.get("rung"))]
    return p + ([f"shot {', '.join(bare)} has no picture or no rung"] if bare else []) + ([] if len(text(sc).split()) > 20 else ["no spoken words"])

def carry(sc):
    """The answer with `beats`, the lines every step after the writer reads (the voice, the gates, the record): one a rung, its shots' words in the order they are said. The shots stay the script."""
    if not isinstance(sc, dict) or not shots(sc): return sc
    from whatifs.formats import SHORTS
    b = []
    for n in range(1, len(rungs(sc)) + 1):
        mine = [s for s in shots(sc) if _int(s.get("rung")) == n and said(s)]
        if mine: b.append({"line": " ".join(said(s) for s in mine), "picture": str(mine[0].get("seen") or "").strip(), "figure": True})
    first, mid, last = SHORTS["D"]["beats"]
    for i, x in enumerate(b): x["role"] = first if not i else last if i == len(b) - 1 else mid
    return dict(sc, beats=b)

def asked(sc):
    """The answer as its one rewrite is shown it: what the writer wrote, nothing of the code's."""
    return json.dumps({k: sc[k] for k in KEPT if k in sc}, ensure_ascii=False)

def shown(sc):
    """The film as the blind jury sees it: every shot's picture and motion with its words."""
    return "\n".join(f"{i}. [{s.get('view')}] {str(s.get('seen') or '').strip()} ({str(s.get('move') or '').strip()}) - \"{said(s)}\"" for i, s in enumerate(shots(sc), 1))

def says(sc):
    """The kept counts in one line, for the short gate's row."""
    v = [s.get("view") for s in shots(sc)]; tm = times(sc); i = next((k for k, s in enumerate(shots(sc)) if _int(s.get("rung")) == worst(sc)), 0)
    return (f"one event in {len(rungs(sc))} rungs and {len(v)} shots: {sum(x in OWN_EYES for x in v)} through his own eyes, {v.count('extreme-close')} extreme close; the worst rung ({worst(sc)}) from {tm[i][0] / tm[-1][1]:.0%}; "
            f"every picture shows what the force does to his body")

def text(sc): return " ".join(x for x in (said(s) for s in shots(sc)) if x)
def sentences(sc): return [x for x in re.split(r"(?<=[.!?])\s+", text(sc)) if x]

def misses(sc):
    """What the writer's answer misses of the felt form, each in words its one rewrite can follow ([] = every count kept). Pure: the answer alone, no model."""
    rs, ss = rungs(sc), shots(sc); p = []; W = worst(sc)
    if not RUNGS[0] <= len(rs) <= RUNGS[1]: p.append(f"the ladder has {len(rs)} rungs ({RUNGS[0]} to {RUNGS[1]})")
    if not SHOTS[0] <= len(ss) <= SHOTS[1]: p.append(f"the film has {len(ss)} shots ({SHOTS[0]} to {SHOTS[1]})")
    if not rs or not ss: return p
    for i, r in enumerate(rs, 1):
        bare = [k for k in ("force", "part", "seen", "light") if not str(r.get(k) or "").strip()]
        if bare: p.append(f"rung {i} does not name its {', '.join(bare)}")
        if i > 1 and not str(r.get("worse") or "").strip(): p.append(f"rung {i} does not say why it happens because of rung {i - 1}: a rung that could stand anywhere makes a list")
        if str(r.get("fx") or "none").strip().lower() not in FX: p.append(f"rung {i} asks for the effect '{str(r.get('fx'))[:30]}' (one of {', '.join(FX)})")
    order = [_int(s.get("rung")) for s in ss]
    if [x for x in order if not 1 <= x <= len(rs)]: p.append("a shot belongs to no rung")
    back = next((i for i in range(1, len(order)) if order[i] < order[i - 1]), None)
    if back is not None: p.append(f"shot {back + 1} goes back to rung {order[back]} after rung {order[back - 1]}: one event, one clock")
    idle = [str(n) for n in range(1, len(rs) + 1) if n not in order]
    if idle: p.append(f"rung {', '.join(idle)} has no shot")
    odd = [f"shot {i} ('{str(s.get('view'))[:30]}')" for i, s in enumerate(ss, 1) if s.get("view") not in VIEWS]
    if odd: p.append(f"{', '.join(odd[:4])}: a view is one of {', '.join(VIEWS)}")
    tm = times(sc); total = tm[-1][1]; body = [bool(BODY.search(str(s.get("seen") or ""))) for s in ss]
    if not any(body[:2]) or any(CALM.search(str(s.get("seen") or "")) for s in ss[:1]): p.append("shot 1 or 2 does not show the force on his body: the film begins with it already acting on him")
    n = sum(1 for s in ss if s.get("view") in OWN_EYES)
    if n < OWN_LEAST: p.append(f"{n} own-eyes shots (at least {OWN_LEAST}: his own legs, his own hands, what is above him)")
    n = sum(1 for s in ss if s.get("view") == "extreme-close")
    if n < CLOSE_LEAST: p.append(f"{n} extreme-close shots (at least {CLOSE_LEAST})")
    bare = [i for i, b in enumerate(body) if not b]
    if len(bare) > BARE_MOST: p.append(f"{len(bare)} shots without a body: {', '.join(str(i + 1) for i in bare)} (at most {BARE_MOST}) - name the part of him that is in the picture")
    slow = [str(i + 1) for i in bare if tm[i][1] - tm[i][0] >= BARE_S]
    if slow: p.append(f"shot {', '.join(slow)} is without a body for {BARE_S:g} s or more: fewer words over it")
    calm = [f"{i} ('{CALM.search(str(s.get('seen') or '')).group(0)}')" for i, s in enumerate(ss, 1) if CALM.search(str(s.get("seen") or ""))]
    if calm: p.append(f"shot {', '.join(calm[:4])} shows him posed or calm: say what the force does to him in that instant")
    m = SIMILE.search(text(sc))
    if m: p.append(f"the voice says '{m.group(0)}': no 'like a' - say the thing itself")
    gear = str((sc or {}).get("gear") or "").lower()
    if not gear.strip(): p.append("no gear: one line of what he wears and carries, the same from first to last")
    other = sorted({x.group(0).lower() for s in ss for x in CLOTHES.finditer(str(s.get("seen") or "")) if x.group(0).lower().rstrip("s") not in gear})
    if other and gear.strip(): p.append(f"a picture dresses him in what the gear does not name: {', '.join(other[:5])}")
    long_ = [f"shot {i} has {len(said(s).split())} words" for i, s in enumerate(ss, 1) if len(said(s).split()) > SAY_MOST]
    if long_: p.append(f"{'; '.join(long_[:4])} (at most {SAY_MOST})")
    n = len(text(sc).split())
    if not WORDS[0] <= n <= WORDS[1]: p.append(f"the voice has {n} words, about {total:.0f} s ({WORDS[0]} to {WORDS[1]} words)")
    med = statistics.median(b - a for a, b in tm)
    if not 1.3 <= med <= 1.9: p.append(f"the usual shot lasts {med:.1f} s (1.3 to 1.9 s): most shots carry 4 or 5 words")
    hook = len((sentences(sc) or [""])[0].split())
    if hook > HOOK_WORDS: p.append(f"the first sentence has {hook} words (at most {HOOK_WORDS})")
    first = next((i for i, x in enumerate(order) if x == W), None)
    if not 1 <= W <= len(rs) or first is None: p.append("the worst rung is not named")
    else:
        at = tm[first][0] / total; silent = [i for i, s in enumerate(ss) if not said(s)]
        if not WORST_AT[0] - 0.005 <= at <= WORST_AT[1] + 0.005: p.append(f"the worst rung begins at {at:.0%} of the film (60 to 75%)")
        if silent != [first - 1]: p.append(f"exactly one shot is without words, the one right before the worst rung (shot {first}); without words now: {', '.join(str(i + 1) for i in silent) or 'none'}")
        if W >= len(rs): p.append("no rung of release after the worst one: the force lets go of him, and we see what it left on him")
    vals = [(_num(r.get("from")), _num(r.get("to"))) for r in rs]
    if any(a is None or b is None for a, b in vals): p.append("a rung has no gauge value at its start or its end (numbers only)")
    else:
        run = [x for i, v in enumerate(vals, 1) if i <= max(1, W) for x in v]; up = run[-1] >= run[0]
        if any((b < a) if up else (b > a) for a, b in zip(run, run[1:])) or run[-1] == run[0]: p.append("the gauge does not move one way up to the worst rung")
    many = [str(n) for n in range(1, len(rs) + 1) if len({str(s.get("cam") or "") for s in ss if _int(s.get("rung")) == n}) > CAMS]
    if many: p.append(f"rung {', '.join(many)} has more than {CAMS} camera places")
    over = {}
    for s in ss: over[str(s.get("cam") or "")] = over.get(str(s.get("cam") or ""), 0) + len(said(s).split())
    over = [f"{k} ({n} words)" for k, n in over.items() if n > CAM_WORDS]
    if over: p.append(f"camera {', '.join(over)} is asked for longer than one clip lasts: at most {CAM_WORDS - 1} words over all shots of one camera")
    open_ = [str(n) for n in range(1, len(rs) + 1) for w in [" ".join(said(s) for s in ss if _int(s.get("rung")) == n).strip()] if w and w[-1] not in ".!?"]
    if open_: p.append(f"rung {', '.join(open_)} ends inside a sentence: a sentence ends in its own rung")
    return p
