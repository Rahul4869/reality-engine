"""The felt form (D14): a Short that is one thing done to one body and grows worse - its writer's order, the counts on the answer, its plan. See docs/CURRENT/SYSTEM.md."""
# FELT_BRIEF (23 Dec 2026). The owner watched our first whole Short and felt nothing: fourteen facts read over fourteen posed pictures, as form D's order asked. With FELT_FORM_ON a form-D
# Short is written another way: first a BODY LADDER (one force, one place, one clock, each rung worse because of the one before), then its SHOTS. Code counts the answer (misses), makes the
# pictures' orders, the clips, the gauge, the effects and the sound cues from it. FELT_FORM_ON FALSE (as it ships): nothing here is asked, form D is as it was.
# FELT2 (23 Dec 2026, evening): he watched ten seconds of another kind and said "I felt it". What those ten seconds do is now the order and is counted: a body already in it in frame one, a full
# reversal by second 2 out of half a second of near silence, his face in the next shot, every shot worse (opening); one thing followed to the end, the worst at the end (misses); a look inside him
# drawn as an edit of the picture before it (insides). The scene's own plan is the order's example (data/felt_scene.json).
from __future__ import annotations
import json, os, re, statistics
from whatifs.core import S

VIEWS = ("own-eyes-down", "own-eyes-up", "own-hands", "extreme-close", "medium", "tiny-in-wide", "inside")
OWN_EYES = VIEWS[:3]
FX = ("none", "darken", "flash", "black", "tunnel", "shake")      # the closed list of effects: all by code, Rs 0
RUNGS, SHOTS, WORDS = (6, 8), (22, 30), (144, 172)                # the words: 48 to 57 s at the voice's 3 words a second (144 = the least form D's own band asks for, formats.word_band), the held breath beside them
SAY_MOST, HOOK_WORDS = 8, 8         # the first sentence: with the hush in it eight words end at 3.5 s, inside SHORT_HOOK_BY_S (ten would end at 4.1 s)
OPEN_WORDS = 22                   # the most words of rung 1: rung 2, and with it the opening's third clip (SHORT_OPEN_FLOOR), begins before second 9 even with a slow guide
OWN_LEAST, CLOSE_LEAST, BARE_MOST, BARE_S = 4, 4, 2, 2.0
RELEASE_MOST = 0.15               # the biggest thing at the very end (WATCHED_GIANTS 4.4): the worst rung is on screen to the last 15% of the film, what comes after it is no longer than that
THING_LEAST = 0.80                # one thing followed from first to last (WATCHED_GIANTS 4.1): the share of the shots whose picture or move names it
FLIP_BY, FLIP_WORDS = 2.0, 4      # the reversal of what his body does comes by this second; so many words fit before it at 3 words a second beside the hush
HUSH_S, HIT_S = 0.5, 0.3          # the near silence before the hit; how long the hit is heard alone before the voice goes on (both made in the voice file: breathe)
LONG_WORDS = (13, 15)             # the one long shot in which the thing keeps changing: 4.3 to 5 s at the guide's pace, 6.2 s with a slow one - a clip of 5 s is never slowed over 30% for it (MEASURED offline: 16 words were 6.7 s)
LONG_MOVE = 25
INSIDE_MOST, INSIDE_SAY = 2, 12   # the most cameras inside him or the thing (what costguard counts, no quota); the most words of one such shot
THIRD_LEAST = 3.6                 # changes in 10 s in every third of the plan (the film judge holds a film under 3.5)
BREATH_WORDS = 3                  # ... which costs its camera's clip as much as so many words
BREATH_S = 0.9                    # the one shot without words, right before the worst rung
CAMS = 2                          # the most camera places a rung has: each is ONE picture and ONE clip (FELT2: rung 1 has one more - the fall, the flip, the face; a look inside is one more too)
GAUGE_NAME = 14                   # letters of the gauge's name (SEEN 23 Dec 2026 on the first joined film: 21 letters stood too small)
CAM_WORDS = 15                    # the most words over one camera's shots together: 5 s at the guide's pace, 6.2 s with a slow one (never over 30% slower than made); a third and each further sentence that ends in it costs a pause, a word's worth, and so does the end of the film (MEASURED offline)
CAMS_OF = (10, 16)                # the cameras of a whole film: fewer than the first and a clip would have to stand for over 5 s; the second = two a rung in eight rungs
TOKENS = 8000                     # the answer's room: the six answers of 22 Dec were 18,000 to 19,000 characters
KEPT = ("title", "promise", "event", "thing", "flip", "place", "gear", "gauge", "worst", "rungs", "shots", "facts")      # what the writer writes; `beats` is the code's (carry)
PARTS = ("arms?|hands?|palms?|fists?|fingers?|fingertips?|thumbs?|knuckles?|wrists?|elbows?|shoulders?|legs?|thighs?|knees?|shins?|calf|calves|ankles?|foot|feet|toes?|heels?|soles?|hips?|waist|belly|stomach|"
         "chest|ribs?|ribcage|back|spine|neck|throat|jaw|chin|mouth|lips?|teeth|tongue|nose|nostrils?|cheeks?|ears?|eardrums?|eyes?|eyelids?|eyelashes|lashes|pupils?|brows?|forehead|temples?|face|head|hair|skin|veins?|"
         "heart|lungs?|body|limbs?|torso|breath")
BODY = re.compile(rf"\b(?:man|man's|he|him|his|{PARTS})\b", re.I)
CALM = re.compile(r"\b(?:calm(?:ly)?|relaxed|posing|poses|posed|smil(?:es?|ing)|grin(?:s|ning)?|peaceful(?:ly)?|serene(?:ly)?|resting|looking at the camera|looks at the camera)\b", re.I)
SIMILE = re.compile(r"\b(?:like (?:a|an|the)|as if|as though)\b", re.I)
CLOTHES = re.compile(r"\b(?:rain ?coat|coat|jacket|hoodie|sweater|jumper|suit|spacesuit|wetsuit|helmet|gloves?|boots?|sandals?|jeans|trousers|pants|shorts|t-shirt|shirt|tie|scarf|hat|cap|goggles|glasses|vest|uniform|"
                     r"dress|robe|harness|backpack|sneakers|trainers|shoes?|socks?)\b", re.I)


WAY = {"down": r"down\w*|drop\w*|fall\w*|sink\w*|plung\w*|plummet\w*", "up": r"up\w*|ris(?:es?|ing)|lift\w*|skyward\w*|climb\w*|soar\w*", "forward": r"forward\w*|ahead|lung\w*|runs?|running|sprint\w*|toward\w*",
       "back": r"back\w*|away|revers\w*", "in": r"into|inward\w*|inhal\w*|swell\w*|fill\w*|gasps?|gulps?|sucks?", "out": r"out|outward\w*|exhal\w*|burst\w*|empt\w*|leav\w*|collaps\w*|pour\w*"}
WAY = {k: re.compile(rf"\b(?:{v})\b", re.I) for k, v in WAY.items()}      # the ways a body (or its breath) goes, and the words of a picture or a move that say so
TURNED = {"down": "up", "up": "down", "forward": "back", "back": "forward", "in": "out", "out": "in"}
FACE = re.compile(r"\b(?:face|eyes?|mouth|lips?|teeth|jaw|cheeks?|brows?)\b", re.I)
ORGANS = re.compile(r"\b(?:heart|lungs?|liver|stomach|gut|guts|bowels?|intestines?|kidneys?|brain|bones?|ribs?|ribcage|spine|skull|pelvis|muscles?|tendons?|nerves?|veins?|arter(?:y|ies)|vessels?|eardrums?|windpipe|throat|diaphragm|bladder|spleen|joints?|blood)\b", re.I)


def on(fmt="D"):
    """Is this Short made in the felt form? Only form D, only with the cell FELT_FORM_ON (ships FALSE)."""
    return str(fmt or "") == "D" and S("FELT_FORM_ON", bool)

def ordeal(sc=None):
    """The felt form as ONE ORDEAL (FELTK, 23 Dec 2026: whatifs/ordeal.py)? A script says so itself; before there is one (sc None): what the writer is asked for now, unless FELT_LONG_ON asks for the older film."""
    return isinstance(sc.get("ordeal"), dict) if isinstance(sc, dict) else on() and not S("FELT_LONG_ON", bool)
def is_the_form(fmt, sc=None):
    """Is this the kind of film he felt: form D as ONE ORDEAL? What is asked for now, or what a script says it is. His lock (publicdoor.felt_lock) opens for no other: the fifty-second film was only "better"."""
    return on(fmt) and ordeal(sc)
def _ord():
    from whatifs import ordeal as ORD
    return ORD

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

def _dict(v): return v if isinstance(v, dict) else {}
def thing(sc):
    """{name, look} of the one thing the film follows ('' = none named)."""
    t = (sc or {}).get("thing"); t = t if isinstance(t, dict) else {"name": t}; return {k: " ".join(str(t.get(k) or "").split()) for k in ("name", "look")}
def names(sc, s):
    """Does this shot's picture or its move name the thing (its last word: 'the storm cloud' = cloud, clouds)?"""
    w = re.sub(r"[^a-z ]", "", thing(sc)["name"].lower()).split(); w = w[-1] if w else ""; w = w[:-1] if w.endswith("s") and not w.endswith("ss") else w
    return bool(w and re.search(rf"\b{w}(?:s|es)?\b", f"{s.get('seen') or ''} {s.get('move') or ''}", re.I))
def flip_at(sc):
    """The place (from 0) of the shot in which what his body does turns round, or None: shot 2 or 3 of the writer's count."""
    if ordeal(sc or {}): return 1 if len(shots(sc)) > 1 else None      # FELTK: the hit is shot 2
    n = _int(_dict((sc or {}).get("flip")).get("shot")); return n - 1 if 2 <= n <= min(3, len(shots(sc))) else None
def goes_in(ss, i):
    """Is shot i the look inside that the shot before it runs into without a cut (both of one rung, that one from outside)?"""
    return 0 < i < len(ss) and ss[i].get("view") == "inside" and ss[i - 1].get("view") != "inside" and ss[i].get("rung") == ss[i - 1].get("rung") and all(s.get("cam") != ss[i].get("cam") for s in ss[:i])

def times(sc):
    """[(start, end)] of the shots before there is a voice: each shot's words at the guide's pace, the held breath BREATH_S; the hush before the flip belongs to the shot before it, the hit to the flip."""
    out, t, w, f = [], 0.0, wps(), flip_at(sc); held = worst(sc) - 2 if ordeal(sc or {}) else None      # FELTK: the breath is held over the end of the shot before the worst
    for i, s in enumerate(shots(sc)):
        n = len(said(s).split()); e = t + (n / w if n else BREATH_S) + (BREATH_S if i == held and n else 0.0) + (HUSH_S if f is not None and i == f - 1 else HIT_S if i == f else 0.0); out.append((round(t, 3), round(e, 3))); t = e
    return out

def for_the_eye(sc, tm):
    """The seconds at which a viewer sees a cut: every shot's start but the first's and that of a look inside, which the shot before runs into."""
    ss = shots(sc); return [a for i, (a, _b) in enumerate(tm) if i and not goes_in(ss, i)]

def free():
    """Is the free clip maker in and on (whatifs/freemotion.py: branch duet/job58-freemotion)? Not in this tree: no."""
    try: from whatifs import freemotion as FM
    except ImportError: return False
    return bool(FM.on())

def cams():
    """How many cameras this Short may have - each is one picture and one clip: the clips the month's money pays it (governor.d_clip_s, the share as it is), with the free maker in all of CAMS_OF."""
    from whatifs import governor as G, looks as LK
    if ordeal(): return min(_ord().SHOTS, int(float(G.d_clip_s()) // LK.clip_s()))      # FELTK: every clip of an ordeal can be bought - the free machines save the money, they are never counted on
    return CAMS_OF[1] if free() else min(CAMS_OF[1], int(float(G.d_clip_s()) // LK.clip_s()))

# ------------------------------------------------------------------ the writer's order (FELT_BRIEF point 7: tried on six topics by writers who saw nothing else; DUET/felt/)
ORDER = """\
You write ONE vertical Short of 45 to 60 seconds for the channel [CHANNEL]. It explains nothing for its own sake. It is ONE thing being done to ONE body - the viewer's - and it gets worse until it nearly ends him. A tired stranger watches with his thumb over the screen. He stays only while he feels it in his own body and fears what comes next. So he is never shown a thing: it happens to HIM. He looks down his own legs, he is thrown, he sees his own face scream.

STEP 1. THE EVENT. Whatever the what-if is - a fall, a place, a size, a loss, a whole world changed - it becomes ONE accident happening to one man, in ONE place, on ONE clock that only runs forward. If the what-if is a state ("you are ...", "there is no ..."), film the minutes in which it is done to him, while it grows. The premise is granted; everything after it is true physics and true medicine. Decide, one sentence each:
- force: the ONE thing that gets at his body (weight, cold, pressure, suction, heat, lost air, speed). The whole film is this one force growing. A second danger may come only because the first one brought it.
- want: the one thing he fights to reach or do, near enough to be SEEN in the pictures (a ladder, a hatch, a handle, the surface, his next breath).
- trap: why the thing everybody would do makes it worse.
- thing: the ONE thing the film follows from the first picture to the last: what gets at him or what his life hangs on (the corn, the cloud, the ice, the rope). One or two plain words, the SAME words every time, and one line of how it looks. In every picture it has changed: nearer, higher, tighter, darker, broken. "seen" or "move" names it by its word in at least nine shots of ten.
- line: the point where his body gives up. It is what THIS force does to a body and no other force does: "he cannot breathe" is not enough, say what stops the breath and how it looks. The voice names it inside the first 12 seconds, so that the viewer waits for it.

STEP 2. THE BODY LADDER, before any spoken word: 6 to 8 RUNGS. The force travels through his body toward what he cannot live without: first a foot, the skin, the fingers, at the end what the line names. Every rung begins with something he still has and ends with it gone. Rung after rung happens BECAUSE of the one before: that cause is the field "worse". THE SWAP TEST: if two rungs could change places and the film still made sense, you have written a list of facts - begin again. THE PICTURE TEST: every rung puts his body in a posture it has not been in before; two rungs with the same picture are one rung.
In at least three rungs he FIGHTS, does what the viewer would do himself, and the force answers (field "fight"). THE TURN: at 35 to 45% of the film his best try seems to work, and it is the very thing that takes away his way out; say it in at most eight words, with nothing explained ("The light is behind you.").
The worst rung is where the line is crossed. It is the BIGGEST moment of the whole film and it stands at the END: everything before it is smaller, and it is still on the screen when six sevenths of the film are over. After it comes ONE short rung of release, two to four shots, at most 20 words: the force lets go of him through something the film has already shown, never through helpers from nowhere, and we see what it left on his body - the gasp, the shaking, the marks. No smile, no calm, no lesson.

STEP 3. THE SHOTS: 26 to 30, in film order, about 1.7 seconds each. A shot is what the screen shows while a few words are spoken.
THE FIRST THREE SHOTS decide whether he stays:
- Shot 1: it is ALREADY happening to his body in the very first frame, in daylight or bright light, seen through his own eyes when it can be: he is falling, being dragged, running for his life. "seen" and "move" say which way his body goes. Never the calm before, never a man looking at it. At most [FLIPWORDS] words. Behind them the code puts half a second of near silence.
- Shot 2 is THE FLIP, before second 2: what his body was doing turns round COMPLETELY - the falling man is ripped upward, the running man is dragged back, the breath he let out is sucked in. It is a CUT to a new camera, for no maker of clips can turn a body round inside one take: the picture shows him already thrown the other way, legs, hair, clothes and ground all streaming. The voice ends its first sentence here. "flip" names it: from and to are one pair of down-up, up-down, forward-back, back-forward, in-out, out-in (in and out: his breath, or his body swelling and caving), and both are said in the pictures or the moves.
- Shot 3 is his FACE with that instant in it. An open mouth alone looks like cheering: say what his eyes, his brows and the cords of his neck do.
- From shot 2 to the end of the worst rung EVERY shot is worse than the one before it. "worse": in 2 to 8 words what he has lost, or what has come nearer, since the last picture; never the same thing twice. A shot that is only another view of the same moment is cut.
- Rung 1 is short, at most 22 words in all its shots: by second 8 the force is taking the next thing from him.
- view, one of: own-eyes-down (his own legs and feet below us), own-eyes-up, own-hands (his own hands before our eyes), extreme-close (one part of him fills the screen: an eye, the mouth, fingers, a foot), medium (the man from the waist or knees up), tiny-in-wide (the man very small in the thing that has him). At least 6 own-eyes shots and at least 5 extreme-close. At most 2 shots without any of his body.
- cam: each rung has one or two camera places, named by the rung's number and a letter (3a, 3b); rung 1 has three: the fall, the flip, the face. Cut back and forth between them: his hands, his face, his hands again. The whole film has at most [CAMS] cameras: when they run out it gets fewer rungs, never a rung nobody feels. All shots of one cam are ONE unbroken take of at most 5 seconds, so together they carry at most 15 words: one less for each sentence after the second that ends in them, one less in the last camera of the film, three less where the breath is held. The one long shot has its camera to itself. And the later picture is what the same camera sees a second or two later: his body only got there by the "move" of the shot before.
- seen: at most 30 words, for a maker of pictures who knows nothing of the film. FIRST the part of the body and what the force is visibly doing to it (corn packed tight around both thighs, his fists pulling at one knee), then his face if it is in the picture, then the place. One frozen instant in the middle of the action. He is never posed, never standing by, never calm. When the thing covers him, stay on the part that is still out; he is never cut open. One man, never a second person. No text. Write him as "the man", or as "my hands", "my legs" in an own-eyes shot, and call what he wears by the gear's own words.
  The maker of pictures takes every word as it stands (SEEN on our own pictures): a comparison is drawn as the thing itself (a golf ball, an egg, a feather), "a crack" as a crack, "blue lips" as lipstick; rain, hail and snow say which way they fly; in an extreme close name only the one piece of his gear that is in it.
- move: at most 12 words, one physical motion that goes on from that picture and is seen within half a second: a named part of the body or the force with a verb that hits (jerks, claws, kicks, darts, shoots upward). The body or the force moves, never the camera.
- THE LONG SHOT, once in the film, wanted: where the thing itself keeps changing before our eyes (it fills, swells, climbs, cracks, closes), stay on it for 5 to 6 seconds: one shot with "long": true, 13 to 15 words, a camera of its own, and a move of at most 25 words that goes on to the last frame in three steps, each worse. Every other shot stays short.
[INSIDE]- say: 0 to 7 words. A sentence runs on over two or three shots: cut in the middle of it, so that the next picture brings the word that hurts; it ends inside its own rung. At least half of the shots carry 3 to 5 words. Exactly ONE shot has no words: the last one before the worst rung, a held breath.

STEP 4. THE VOICE: 146 to 160 words in all. One person who knows what is about to happen to you and says it a second before it does. Present tense, "you" and "your". Every sentence has your body in it, or the thing that is on its way to it. The picture shows WHAT happens; the voice says what it means for your next second: a line that only repeats the picture is cut, and so is a line one must think about: heard once, it lands in the body. Everything the voice names is in the picture or comes into it next: no advice, no rule, nothing that others did elsewhere. A fact is spoken only at the moment it acts on you, and only as what you feel or lose. So: not "the pressure is 100 times higher" but "your chest cannot push back any more". At most ONE spoken number. Never "like a", never "imagine", "in fact", "scientists", "also", "did you know". No question except the title. Short plain words a twelve-year-old knows. Short sentences and long ones change places; the shortest stand where it hurts most. Two moments the viewer would never guess, both true: one before the middle, one at or after the worst rung.
The first sentence is a statement of at most 8 words, spoken over shots 1 and 2: over shot 1 the condition, over the flip what it does to YOU that nobody would guess, never how it ends. The last sentence is finished, spoken to you, and sends the viewer back to shot 1.
If a RECIPE from watched breakouts stands below the premise, take its FRAME ONE for shot 1, its SENTENCE ONE for the first sentence, its SURPRISE for one of the two moments and its END for the last line. Its COUNT is not for this film: one event is never a count.

ONE GEAR: "gear" is what he wears and carries, one line, the same from the first picture to the last. Without a reason in the what-if it is: orange T-shirt with one broad white band, navy knee-length shorts, white sneakers. A rung only says what has happened to it (soaked, torn, frosted).
ONE GAUGE: one number that runs on the screen and is true for every picture (height, depth, minutes, the level on his body). Its name is one or two short words, at most 14 letters: AIR LEFT, GAP, DEPTH. Each rung gives its value at the start and at the end; it moves one way only until the release.
FX, one a rung: none; darken (the light goes); shake (a blow at every cut); flash (three white frames as it begins); black (nothing to see as it begins); tunnel (his sight closes at its end). SOUND, one a rung: the sound of the force itself, at most 5 words.
SAFE: no blood, no open wound, no dead body, nobody who wants to be hurt.

STEP 5. READ IT BACK before you answer. With the sound off, does a stranger see one man losing one fight, worse in every picture? With the picture off, is something happening to him, or is he being taught? Wherever he is being taught, change it. Where would your own thumb move? Change that rung.

JSON only: {"title": "What if ...?, at most 60 characters, with you or your", "promise": "the thing and what it does, at most 6 words", "event": {"force": "", "want": "", "trap": "", "line": ""}, "thing": {"name": "", "look": "how it looks in every picture, at most 15 words"}, "flip": {"shot": 2, "from": "down", "to": "up", "sound": "the sound of the hit, at most 5 words"}, "place": "", "gear": "", "gauge": {"name": "", "unit": ""}, "worst": 0, "rungs": [{"n": 1, "force": "what the force does now", "part": "the part of the body it takes", "seen": "what we see of it on him", "fight": "what he does and what the force answers, or empty", "worse": "because of the rung before: ...", "light": "the light of every picture of this rung",[INSIDEKEY] "gear": "what has happened to the gear", "from": 0, "to": 0, "fx": "none", "sound": ""}], "shots": [{"rung": 1, "cam": "1a", "view": "", "seen": "", "move": "", "worse": "", "long": false, "say": ""}], "facts": [{"said": "the spoken words that claim something", "basis": "why it is true, with its number, at most 25 words"}]}
"worst" is the number n of the worst rung.

AN EXAMPLE: the first ten seconds of a film, in this form. A viewer who had felt nothing in our other films felt these in his stomach. Take how it is BUILT - already falling, the hush, the flip, the face, each picture worse, one thing all the way - and never its event, its thing, its words or its pictures.
[EXAMPLE]
"""
INSIDE_ORDER = """\
- THE LOOK INSIDE, only when the ANSWER to this what-if happens inside his body or inside the thing (why the hands stop, what the stomach does, which strand snaps). Most films have none, and a film gains nothing by one that only decorates it. Where it is the answer, its rung says in "inside" what happens in there, as a doctor or an engineer would sign it, and has ONE shot of the view "inside" with a camera of its own, right after a medium or extreme-close shot of the same rung: it is that very picture drawn again, the same man in the same pose, his skin and clothes drained to clear glass. Its "seen": which organs we see and where each one lies (the heart behind the breastbone, the liver under the right ribs), and the cause as a thing with a colour. Its "move": what moves in there and never stops moving. Clean like a doctor's glass model. The shot before it and this one are one take for the eye: together at most 15 words. At most [INSIDES] such cameras.
"""
INSIDE_KEY = ' "inside": "what happens inside there, or empty",'
RUBRIC = ("Rank these films for a vertical Short, best first, as a tired viewer with a thumb over the screen. Each is its pictures in order, the spoken words beside them. Judge ONLY what you would feel in your own body: "
          "(1) is something being done to a body in the first frame, and does it turn round completely by second 2; (2) is it ONE event that grows, every picture worse BECAUSE of the one before, or a list; (3) at which second would your thumb move - later is better, never is best; "
          "(4) does the worst moment turn your stomach; (5) do the words say what it means for you, or teach; (6) is it true. The films are anonymous; never guess who wrote them.")

# FELTK point 3 (OPEN_ROWS_2 ruling 1, FELT_MACHINE): of the film judge's code gates an ordeal is HELD for what it promises (the first change, the last shot, frame 1's light, the words a second, no fade);
# its length and its pace are RECORDED. filmjudge.GATES stays whole.
PACE = ("median_shot_s", "longest_shot_s", "third_rate_per_10s")
def _film(film):
    """Is this film - its plan, or its row on tab Specials (column steps, key "form") - an ordeal? The film says so, never the cell of today."""
    f = film or {}
    if _dict(f.get("felt")).get("ordeal"): return True
    try: return _dict(json.loads(str(f.get("steps") or "{}"))).get("form") == "ordeal"
    except ValueError: return False
def recorded(bad, film):
    """Those of the missed gates (a list of their names) that are only written down for this film."""
    return [k for k in bad if k in PACE or (k == "length_s" and not S("FELT_LENGTH_HOLDS", bool))] if _film(film) else []
def held(bad, film): out = recorded(bad, film); return [k for k in bad if k not in out]

def rubric(): return _ord().RUBRIC if ordeal() else RUBRIC
def kept(sc): return _ord().KEPT if ordeal(sc or {}) else KEPT

def inside_on():
    """May a felt Short look inside him or the thing (cell FELT_INSIDE_ON, read only with the form itself on)?"""
    return S("FELT_INSIDE_ON", bool)

def scene():
    """The plan of the ten seconds he felt (23 Dec 2026), as the form's worked example: read from this package, the same file as DUET/felt/ten_second_scene.json."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "felt_scene.json"), encoding="ascii") as f: d = json.load(f)
    if not inside_on(): d["shots"] = [s for s in d["shots"] if s["view"] != "inside"]; [r.pop("inside", None) for r in d["rungs"]]
    return d

def brief(avoid=()):
    """The system prompt of a felt Short's writer: ORDER, the phrases an AI is known by, and the openers of the last Shorts."""
    if ordeal(): return _ord().brief(avoid)
    from whatifs import core
    from whatifs.data import AI_TELLS
    away = [a for a in avoid if a]; o = ORDER.replace("[INSIDE]", INSIDE_ORDER if inside_on() else "").replace("[INSIDEKEY]", INSIDE_KEY if inside_on() else "")
    for k, v in (("[CHANNEL]", core.channel_name()), ("[CAMS]", max(CAMS_OF[0], cams())), ("[INSIDES]", INSIDE_MOST), ("[FLIPWORDS]", FLIP_WORDS), ("[EXAMPLE]", json.dumps(scene()))): o = o.replace(k, str(v))
    return o + "\nNever use these phrases: " + ", ".join(AI_TELLS) + "." + ("\nThe last Shorts began with these words; begin and build differently: " + "; ".join(f"'{a}'" for a in away) + "." if away else "")

# ------------------------------------------------------------------ the answer as the road of a Short reads it
def faults(sc):
    """Has the answer the SHAPE that was asked for? [] = yes (shorts2.valid)."""
    if not isinstance(sc, dict): return ["not an object"]
    if ordeal(sc) or ordeal(): return _ord().faults(sc)
    p = [] if str(sc.get("title") or "").strip() else ["no title"]
    if len(rungs(sc)) < 3 or len(shots(sc)) < 8: return p + [f"{len(rungs(sc))} rungs, {len(shots(sc))} shots"]
    bare = [str(i) for i, s in enumerate(shots(sc), 1) if not str(s.get("seen") or "").strip() or not _int(s.get("rung"))]
    return p + ([f"shot {', '.join(bare)} has no picture or no rung"] if bare else []) + ([] if len(text(sc).split()) > 20 else ["no spoken words"])

def carry(sc):
    """The answer with `beats`, the lines every step after the writer reads (the voice, the gates, the record): one a rung, its shots' words in the order they are said. The shots stay the script."""
    if not isinstance(sc, dict) or not shots(sc): return sc
    if ordeal(sc) or ordeal(): return _ord().carry(sc)
    from whatifs.formats import SHORTS
    b = []
    for n in range(1, len(rungs(sc)) + 1):
        mine = [s for s in shots(sc) if _int(s.get("rung")) == n and said(s)]
        if mine: b.append({"line": " ".join(said(s) for s in mine), "picture": str(mine[0].get("seen") or "").strip(), "figure": True})
    first, mid, last = SHORTS["D"]["beats"]
    for i, x in enumerate(b): x["role"] = first if not i else last if i == len(b) - 1 else mid
    return dict(sc, beats=b, cams_most=_int(sc.get("cams_most")) or max(CAMS_OF[0], cams()))

def asked(sc):
    """The answer as its one rewrite is shown it: what the writer wrote, nothing of the code's."""
    if ordeal(sc or {}): return _ord().asked(sc)
    return json.dumps({k: sc[k] for k in KEPT if k in sc}, ensure_ascii=False)

def shown(sc):
    """The film as the blind jury sees it: every shot's picture and motion with its words."""
    if ordeal(sc or {}): return _ord().shown(sc)
    return "\n".join(f"{i}. [{s.get('view')}] {str(s.get('seen') or '').strip()} ({str(s.get('move') or '').strip()}) - \"{said(s)}\"" for i, s in enumerate(shots(sc), 1))

def says(sc):
    """The kept counts in one line, for the short gate's row."""
    if ordeal(sc or {}): return _ord().says(sc)
    v = [s.get("view") for s in shots(sc)]; tm = times(sc); i = max((k for k, s in enumerate(shots(sc)) if _int(s.get("rung")) == worst(sc)), default=0); f = flip_at(sc)
    return (f"one event in {len(rungs(sc))} rungs and {len(v)} shots: {sum(x in OWN_EYES for x in v)} through his own eyes, {v.count('extreme-close')} extreme close; it turns round at {tm[f][0] if f else 0:.1f} s; the worst rung ({worst(sc)}) "
            f"on screen to {tm[i][1] / tm[-1][1]:.0%}; '{thing(sc)['name']}' in {sum(names(sc, s) for s in shots(sc))} shots; " + (f"{v.count('inside')} from inside; " if "inside" in v else "") + "every picture shows what the force does to his body")

def text(sc): return " ".join(x for x in (said(s) for s in shots(sc)) if x)
def sentences(sc): return [x for x in re.split(r"(?<=[.!?])\s+", text(sc)) if x]

def opening(sc):
    """FELT2 (23 Dec 2026): what the plan misses of the shape of the ten seconds he felt: a body already in it in the first frame, the full reversal by second 2 out of the hush, his face in the next shot,
    every shot worse than the one before it. Also asked of a plan of ten seconds."""
    ss, p = shots(sc), []
    if len(ss) < 3: return ["the film has no first three shots"]
    a, i = ss[0], flip_at(sc); seen = str(a.get("seen") or ""); f = _dict((sc or {}).get("flip")); x, y = (" ".join(str(f.get(k) or "").lower().split())[:20] for k in ("from", "to"))
    if not BODY.search(seen) or CALM.search(seen) or not str(a.get("move") or "").strip(): p.append("shot 1 does not show his body with the force already acting on it: in the first frame it is happening to him, and its move says what goes on")
    if i is None: p.append('no flip: "flip" names the shot (2, or 3) in which what his body does turns round completely')
    elif TURNED.get(x) != y: p.append(f"the flip goes from '{x}' to '{y}': no full reversal (from and to are one pair of {', '.join(f'{k}-{v}' for k, v in TURNED.items())})")
    else:
        at = times(sc)[i][0]
        if not any(WAY[x].search(f"{s.get('seen') or ''} {s.get('move') or ''}") for s in ss[:i]): p.append(f"no picture before the flip says that his body goes {x}")
        if not WAY[y].search(f"{ss[i].get('seen') or ''} {ss[i].get('move') or ''}"): p.append(f"shot {i + 1} is the flip and does not say that his body goes {y}")
        if at > FLIP_BY + 0.05: p.append(f"the flip comes at {at:.1f} s, the half second of silence before it counted (by {FLIP_BY:g} s): at most {FLIP_WORDS} words before it")
        if ss[i].get("cam") == ss[i - 1].get("cam"): p.append(f"the flip (shot {i + 1}) is in the camera of the shot before it: it is a cut, its picture shows him already going {y}")
        g = ss[i + 1] if i + 1 < len(ss) else {}
        if g.get("view") not in ("medium", "extreme-close") or not FACE.search(str(g.get("seen") or "")): p.append(f"shot {i + 2}, right after the flip, does not show his face (medium or extreme-close, what his eyes and mouth do)")
    end = max((k for k, s in enumerate(ss) if _int(s.get("rung")) <= (worst(sc) or 99)), default=0); w = [" ".join(re.findall(r"[a-z0-9]+", str(s.get("worse") or "").lower())) for s in ss[:end + 1]]
    bare = [str(k + 1) for k in range(1, end + 1) if len(w[k].split()) < 2]; twice = [str(k + 1) for k in range(1, end + 1) if w[k] and w[k] in w[1:k]]
    if bare: p.append(f"shot {', '.join(bare[:8])} does not say what is worse than in the shot before it (\"worse\")")
    if twice: p.append(f"shot {', '.join(twice[:4])} is worse in the same words as an earlier one: a new loss, or the shot goes")
    return p

def inside_misses(sc):
    """What is wrong with the looks inside a film uses ([] = none used, or all as ordered). Never asked for: no quota."""
    ss, rs, p = shots(sc), rungs(sc), []; mine = [i for i, s in enumerate(ss) if s.get("view") == "inside"]; told = [n for n, r in enumerate(rs, 1) if str(r.get("inside") or "").strip()]
    if not mine and not told: return p
    if not inside_on(): return ["a look inside is not used now: show what the force does to him from outside"]
    for n in told:
        if n not in [_int(ss[i].get("rung")) for i in mine]: p.append(f"rung {n} says what happens inside and has no shot of the view inside: one shot, or the field stays empty")
    for i in mine:
        n, first = _int(ss[i].get("rung")), all(s.get("cam") != ss[i].get("cam") for s in ss[:i])
        if n not in told: p.append(f"shot {i + 1} looks inside and its rung does not say what happens in there (\"inside\")")
        if first and (not goes_in(ss, i) or ss[i - 1].get("view") not in ("medium", "extreme-close")): p.append(f"shot {i + 1} looks inside: the shot before it is a medium or extreme-close one of the same rung, the picture that turns to glass")
        if any(s.get("cam") == ss[i].get("cam") and s.get("view") != "inside" for s in ss): p.append(f"shot {i + 1} looks inside from a camera that also stands outside: a camera of its own")
        if goes_in(ss, i):
            k = len(said(ss[i - 1]).split()) + len(said(ss[i]).split())
            if k > LONG_WORDS[1]: p.append(f"shots {i} and {i + 1} are one take for the eye and carry {k} words (at most {LONG_WORDS[1]})")
    k = len({ss[i].get("cam") for i in mine})
    if k > INSIDE_MOST: p.append(f"{k} cameras look inside (at most {INSIDE_MOST})")
    return p

def misses(sc):
    """What the writer's answer misses of the felt form, each in words its one rewrite can follow ([] = every count kept). Pure: the answer alone, no model."""
    if ordeal(sc or {}) or ordeal(): return _ord().misses(sc or {})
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
    tm = times(sc); total = tm[-1][1]; body = [bool(BODY.search(str(s.get("seen") or ""))) or (s.get("view") == "inside" and bool(ORGANS.search(str(s.get("seen") or "")))) for s in ss]
    p += opening(sc) + inside_misses(sc); t = thing(sc); n = sum(names(sc, s) for s in ss)
    if not t["name"] or len(t["name"].split()) > 3 or re.fullmatch(r"(?:the |his )?(?:man|body|viewer|you)", t["name"], re.I): p.append('no "thing": the one thing the film follows from the first picture to the last, in one or two words (the corn, the cloud, the ice), never the man himself')
    elif n < THING_LEAST * len(ss): p.append(f"'{t['name']}', the one thing the film follows, is named in {n} of {len(ss)} shots (at least {THING_LEAST:.0%}): name it by that word in \"seen\" or \"move\" of shot {', '.join(str(i) for i, s in enumerate(ss, 1) if not names(sc, s))}")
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
    if "visor" in gear: gear += " helmet"                         # a visor is in a helmet
    other = sorted({x.group(0).lower() for s in ss for x in CLOTHES.finditer(str(s.get("seen") or "")) if x.group(0).lower().rstrip("s") not in gear})
    if other and gear.strip(): p.append(f"a picture dresses him in what the gear does not name: {', '.join(other[:5])}")
    stay = [i for i, s in enumerate(ss) if s.get("long") is True]
    if len(stay) > 1: p.append(f"{len(stay)} long shots (one at most): {', '.join(str(i + 1) for i in stay)}")
    for i in stay[:1]:
        k = len(said(ss[i]).split())
        if not LONG_WORDS[0] <= k <= LONG_WORDS[1]: p.append(f"the long shot {i + 1} has {k} words ({LONG_WORDS[0]} to {LONG_WORDS[1]})")
        if sum(s.get("cam") == ss[i].get("cam") for s in ss) > 1: p.append(f"the long shot {i + 1} needs a camera of its own")
        if i < 3: p.append(f"the long shot {i + 1} stands among the first three: they are short")
    long_ = [f"shot {i} has {len(said(s).split())} words" for i, s in enumerate(ss, 1) if i - 1 not in stay and len(said(s).split()) > (INSIDE_SAY if s.get("view") == "inside" else SAY_MOST)]
    if long_: p.append(f"{'; '.join(long_[:4])} (at most {SAY_MOST})")
    n = len(text(sc).split())
    if not WORDS[0] <= n <= WORDS[1]: p.append(f"the voice has {n} words, about {total:.0f} s ({WORDS[0]} to {WORDS[1]} words)")
    cuts = for_the_eye(sc, tm); edges = [0.0] + cuts + [total]; med = statistics.median(b - a for a, b in zip(edges, edges[1:]))
    if not 1.3 <= med <= 1.9: p.append(f"the usual shot lasts {med:.1f} s (1.3 to 1.9 s): most shots carry 4 or 5 words")
    few = [w for k, w in enumerate(("first", "middle", "last")) if sum(k * total / 3 <= c < (k + 1) * total / 3 for c in cuts) * 30.0 / total < THIRD_LEAST]
    if few: p.append(f"the {' and the '.join(few)} third of the film changes its picture less than {THIRD_LEAST:g} times in 10 s: shorter shots there")
    hook = len((sentences(sc) or [""])[0].split())
    if hook > HOOK_WORDS: p.append(f"the first sentence has {hook} words (at most {HOOK_WORDS})")
    first = next((i for i, x in enumerate(order) if x == W), None); last = max((i for i, x in enumerate(order) if x == W), default=0)
    if not 1 <= W <= len(rs) or first is None: p.append("the worst rung is not named")
    else:
        after = 1 - tm[last][1] / total; silent = [i for i, s in enumerate(ss) if not said(s)]
        if after > RELEASE_MOST + 0.005: p.append(f"what comes after the worst rung takes {after:.0%} of the film (at most {RELEASE_MOST:.0%}): the biggest moment stands at the end, then a short release")
        if silent != [first - 1]: p.append(f"exactly one shot is without words, the one right before the worst rung (shot {first}); without words now: {', '.join(str(i + 1) for i in silent) or 'none'}")
        if W >= len(rs): p.append("no rung of release after the worst one: the force lets go of him, and we see what it left on him")
    vals = [(_num(r.get("from")), _num(r.get("to"))) for r in rs]
    if len(str(((sc or {}).get("gauge") or {}).get("name") or "").strip()) > GAUGE_NAME: p.append(f"the name of the gauge is too long to be read on a phone (at most {GAUGE_NAME} letters: AIR LEFT, GAP, DEPTH)")
    if any(a is None or b is None for a, b in vals): p.append("a rung has no gauge value at its start or its end (numbers only)")
    else:
        run = [x for i, v in enumerate(vals, 1) if i <= max(1, W) for x in v]; up = run[-1] >= run[0]
        if any((b < a) if up else (b > a) for a, b in zip(run, run[1:])) or run[-1] == run[0]: p.append("the gauge does not move one way up to the worst rung")
    many = [str(n) for n in range(1, len(rs) + 1) if len({str(s.get("cam") or "") for s in ss if _int(s.get("rung")) == n and s.get("view") != "inside"}) > CAMS + (n == 1)]
    if many: p.append(f"rung {', '.join(many)} has more than {CAMS} camera places (rung 1: {CAMS + 1})")
    n, most = len({str(s.get("cam") or "") for s in ss}), _int((sc or {}).get("cams_most"))
    if most and n > most: p.append(f"the film has {n} cameras, the money pays at most {most}: fewer rungs, never a rung nobody feels")
    over = {}
    for i, s in enumerate(ss): over[str(s.get("cam") or "")] = over.get(str(s.get("cam") or ""), 0) + (0 if i in stay else len(said(s).split()) or BREATH_WORDS)
    for k in over: over[k] += max(0, sum(len(re.findall(r"[.!?](?:\s|$)", said(s))) for i, s in enumerate(ss) if str(s.get("cam") or "") == k and i not in stay) - 2) + (k == str(ss[-1].get("cam") or ""))
    over = [f"{k} (counts as {n} words)" for k, n in over.items() if n > CAM_WORDS]
    if over: p.append(f"camera {', '.join(over)} is asked for longer than one clip lasts: at most {CAM_WORDS} words over all shots of one camera, one less for each sentence after the second that ends in them and in the last camera, {BREATH_WORDS} less where the breath is held")
    open_ = [str(n) for n in range(1, len(rs) + 1) for w in [" ".join(said(s) for s in ss if _int(s.get("rung")) == n).strip()] if w and w[-1] not in ".!?"]
    n1 = sum(len(said(s).split()) for s in ss if _int(s.get("rung")) == 1)
    if n1 > OPEN_WORDS: p.append(f"rung 1 says {n1} words (at most {OPEN_WORDS}): by second 8 the force is taking the next thing from him")
    if open_: p.append(f"rung {', '.join(open_)} ends inside a sentence: a sentence ends in its own rung")
    return p

# ------------------------------------------------------------------ the plan: a clip a camera, each used by its shots from other seconds of it (FELT_BRIEF point 3; shorts2.plan)
WORST_PAID_S = 10.0               # the clips that begin before this second, and the worst rung's, are bought from the paid maker; the others may come from the free one (`free`)
AGAIN = 1.35                      # a camera seen again after another one: a little closer (between two different pictures any framing is a cut)
END_S = 1.0                       # the least of the last shot before the loop

def unchecked():
    """FELT2 (23 Dec 2026): why nothing checks what a felt Short SAYS ('' = something does): whatifs/shortfacts.py (branch desk/lessons-22dec) looks every spoken fact up at a source before the voice is
    paid. Not in this tree, or switched off by its own cell: no felt Short starts."""
    try: from whatifs import shortfacts as SF
    except ImportError: return "nothing in the pipeline checks the facts it speaks yet (the fact look-up, whatifs/shortfacts.py, is not in)"
    return "" if SF.on() else "the check of the facts it speaks is switched off (SHORT_FACTS_ON)"

def why_not():
    """Why no felt Short can be made now ('' = it can), said before its first paid call (looks.ready): nobody checks its facts, or the month's money pays fewer clips than CAMS_OF[0] (a man slid about as a still)."""
    if unchecked(): return f"a felt Short waits (FELT_FORM_ON): {unchecked()}"
    n = cams(); least = _ord().SHOTS if ordeal() else CAMS_OF[0]; return "" if n >= least else f"the month's money pays a Short {n} clips, and a felt Short needs at least {least} (FELT_FORM_ON): a man is never shown as a still moved by code"

def _spoken(tl):
    """[(start, end)] of every word of a voice timeline (a unit whose words are not timed: its words in equal parts)."""
    ws = []
    for u in (tl or {}).get("units") or []:
        mine = [(float(w["s"]), float(w["e"])) for w in u.get("words") or [] if isinstance(w, dict) and w.get("s") is not None]; n = len(str(u.get("text") or "").split())
        if not mine and n: a, d = float(u["start"]), (float(u["end"]) - float(u["start"])) / n; mine = [(a + i * d, a + (i + 1) * d) for i in range(n)]
        ws += mine
    return ws

def heard(sc, tl):
    """[(start, end)] of the shots on the REAL voice: a shot begins with its first word (the first at 0.0), a shot without words is the silence before the next word."""
    ws = _spoken(tl); total = float((tl or {}).get("duration") or (ws[-1][1] + 0.6 if ws else 0)); ss = shots(sc); n_all = max(1, len(text(sc).split())); k, at = 0, []; f = flip_at(sc)
    def word(j): return ws[min(len(ws) - 1, round(j * len(ws) / n_all))] if ws else (0.0, 0.0)      # the voice job may split a word or join two: counted by share
    for i, s in enumerate(ss):
        n = len(said(s).split()); at.append(max(0.0, word(k)[0] - 0.04) if n else word(max(0, k - 1))[1] + 0.06); k += n
        if i == f and n: at[-1] = max(word(k - n - 1)[1] + 0.02, word(k - n)[0] - HIT_S)      # the flip: the hit is seen and heard before the voice goes on
    at = [0.0] + [round(x, 2) for x in at[1:]] + [round(total, 2)]
    for i in range(1, len(at) - 1): at[i] = max(at[i], round(at[i - 1] + 0.3, 2))
    return list(zip(at, at[1:]))

MED_AIM = 1.8                     # the usual shot of a plan is no longer than this (the film judge holds a film over 1.9 s)

def quick(sc, tl):
    """The script as its plan shows it on this voice: while the usual shot lasts over MED_AIM (a guide who speaks slowly), the longest one is cut once more between two of its words - the same
    camera, the same clip, closer in: nothing is paid and nothing is held for it. The first and the last shot stay whole; so do the flip, the face behind it, the long shot and a look inside."""
    import statistics
    ss = [dict(s) for s in shots(sc)]; whole = max(1, (flip_at(sc) or -1) + 2)
    for _ in range(12):
        d = [b - a for a, b in heard(dict(sc, shots=ss), tl)]
        if statistics.median(d) <= MED_AIM: break
        k = max((i for i in range(whole, len(ss) - 1) if len(said(ss[i]).split()) >= 4 and d[i] >= 1.6 and ss[i].get("long") is not True and ss[i].get("view") != "inside"), key=lambda i: d[i], default=None)
        if k is None: break
        w = said(ss[k]).split(); h = (len(w) + 1) // 2; ss[k:k + 1] = [dict(ss[k], say=" ".join(w[:h])), dict(ss[k], say=" ".join(w[h:]), move="")]
    return dict(sc, shots=ss)

def breath_at(sc):
    """How many words are said before the one shot without words, the held breath (None: there is none)."""
    if ordeal(sc or {}): return sum(len(said(s).split()) for s in shots(sc)[:max(0, worst(sc) - 1)]) or None      # FELTK: right before the worst shot
    n = 0
    for s in shots(sc):
        if not said(s): return n
        n += len(said(s).split())
    return None

def breathe(v, sc):
    """The silences of a felt Short in its finished voice (shorts2.voice, Rs 0): the hush before the flip with the hit behind it (HUSH_S + HIT_S), and the held breath before the worst rung (BREATH_S)."""
    f = flip_at(sc); v = _gap(v, sc, sum(len(said(s).split()) for s in shots(sc)[:f]) if f else None, HUSH_S + HIT_S, "hush")
    return _gap(v, sc, breath_at(sc), BREATH_S, "breath")

def _gap(v, sc, k, long_s, name):
    """The voice with the silence behind its word k made long_s long: the wav, every time behind it and the length move together. Made once; no such word, or a voice whose words are not timed: nothing."""
    tl = (v or {}).get("timeline") or {}; us = tl.get("units") or []; ws = [w for u in us for w in u.get("words") or []]
    if not k or k >= len(text(sc).split()) or not ws: return v
    j = min(len(ws) - 1, max(1, round(k * len(ws) / len(text(sc).split())))); a, b = float(ws[j - 1]["e"]), float(ws[j]["s"]); more = round(long_s - (b - a), 3)
    if more < 0.02: return v
    import numpy as np, soundfile as sf
    x, sr = sf.read(v["wav"], dtype="int16"); i = int(round((a + b) / 2 * sr)); sf.write(v["wav"], np.concatenate([x[:i], np.zeros((int(round(more * sr)),) + x.shape[1:], x.dtype), x[i:]]), sr, subtype="PCM_16")
    def t(y): return round(float(y) + (more if float(y) > (a + b) / 2 else 0.0), 3)
    units = [dict(u, start=t(u["start"]), end=t(u["end"]), words=[dict(w, s=t(w["s"]), e=t(w["e"])) for w in u.get("words") or []]) for u in us]; d = round(float(v["seconds"]) + more, 3)
    return dict(v, timeline=dict(tl, units=units, duration=d), seconds=d, **{name: [t(a), t(b)]})

def _hit(sc, tl, tm, sound=""):
    """{shot, hush: [from, to], sound} of the flip on the real voice; {} = the script has none."""
    ss, fl = shots(sc), flip_at(sc)
    if not fl: return {}
    k = sum(len(said(s).split()) for s in ss[:fl]); ws = _spoken(tl); j = round(k * len(ws) / max(1, len(text(sc).split()))) - 1
    return {"shot": fl, "hush": [round(max(tm[fl][0] - HUSH_S, ws[j][1] if 0 <= j < len(ws) else 0.0), 3), tm[fl][0]], "sound": " ".join(str(_dict(sc.get("flip")).get("sound") or sound or "").split())}

def plan(sc, tl, fmt="D"):
    """The pictures of a felt Short, by code from its shots and the REAL voice timeline (no model, nothing paid): every camera of the script is ONE picture and ONE clip, bought where it is first
    seen; every later shot of that camera is the same clip from the second it had reached, in another framing. No shot is a still. The loop is the first clip played backwards."""
    if ordeal(sc): return _ord().plan(sc, tl, fmt)
    from whatifs import beat as BEAT, formats as FMT, looks as LK, shortab as AB
    sc = quick(sc, tl); ss, rs, f = shots(sc), rungs(sc), FMT.SHORTS[fmt]; tm = heard(sc, tl); total = tm[-1][1]; clip = LK.clip_s(); last = tm[-1][0]
    loop_at = BEAT.loop_start(last, round(max(last + END_S, total - min(max(0.0, S("SHORT_LOOP_S", float)), clip)), 2), total)
    tm[-1] = (last, loop_at); on_, first, seen, frames, out = {}, {}, {}, {}, []
    for s, (a, b) in zip(ss, tm): on_[s.get("cam")] = on_.get(s.get("cam"), 0.0) + b - a
    roles = f["beats"]; spare = free(); hit = _hit(sc, tl, tm, rs[0].get("sound"))
    for i, (s, (a, b)) in enumerate(zip(ss, tm)):
        c, n = str(s.get("cam") or f"shot {i}"), _int(s.get("rung")); r = rs[n - 1]; slow = round(max(1.0, on_[s.get("cam")] / clip), 4)
        x = {"i": i, "beat": n - 1, "scene": n - 1, "type": "kling", "src": "picture", "start": a, "end": b, "picture": str(s.get("seen") or "").strip(), "said": said(s), "frame": "wide", "body": True, "sight": True, "view": "close",
             "label": "", "role": roles[0] if n == 1 else roles[2] if n == len(rs) else roles[1], "figure": True, "cam": c, "buy": clip, "slow": slow,
             "felt": {"view": s.get("view"), "force": str(r.get("force") or "").strip(), "part": str(r.get("part") or "").strip(), "light": str(r.get("light") or "").strip(), "gear": str(sc.get("gear") or "").strip(),
                      "worn": str(r.get("gear") or "").strip(), "place": str(sc.get("place") or "").strip(), "thing": thing(sc)["look"] and names(sc, s) and f"The {thing(sc)['name'].removeprefix('the ').removeprefix('The ')}: {thing(sc)['look']}" or ""}}
        if goes_in(ss, i) and c not in first and str(ss[i - 1].get("cam")) in first: x.update(inside={"what": str(r.get("inside") or "").strip()}, edit=first[str(ss[i - 1].get("cam"))])      # FELT2: its picture is the one before it, drawn again (insides)
        if c in first:
            near = out[-1]["cam"] == c or (i + 1 < len(ss) and ss[i + 1].get("cam") == s.get("cam"))      # beside another shot of this camera only a clearly closer view is a cut (AB.VIEW_ZOOM)
            x.update(src="same", part=seen[c][1], of=first[c], buy=0, at=round(seen[c][0] / slow, 3), zoom=1.0 if frames[c] > 1.0 else AB.VIEW_ZOOM if near else AGAIN)
        else:
            first[c] = i; mine = [q for q in ss if q.get("cam") == s.get("cam")]
            x["moves"] = [m for m in (str(q.get("move") or "").strip().rstrip(".") for q in mine) if m]; x["scene_s"] = round(on_[s.get("cam")], 2)
            x["maker"] = "paid" if not spare or a < WORST_PAID_S or n == worst(sc) else "free"
        w = seen.get(c, (0.0, 1)); seen[c] = (w[0] + b - a, w[1] + (c in first and first[c] != i)); frames[c] = x.get("zoom", 1.0); out.append(x)
    out.append({"i": len(out), "beat": out[-1]["beat"], "scene": out[-1]["scene"], "type": "kling", "src": "loop", "loop": True, "start": loop_at, "end": total, "picture": out[0]["picture"], "said": "", "frame": "wide", "body": False,
                "sight": True, "buy": 0, "label": "", "role": out[-1]["role"], "cam": "loop", "felt": out[0]["felt"], "slow": round(max(1.0, (total - loop_at) / clip), 4)})
    sc_ = []
    for n in range(1, len(rs) + 1):
        mine = [x for x in out[:-1] if x["beat"] == n - 1]
        if mine: sc_.append({"start": mine[0]["start"], "end": mine[-1]["end"], "label": "", "role": mine[0]["role"]})
    early = [x for x in out if x["src"] == "picture" and not x.get("inside") and x["start"] < S("SHORT_OPEN_S", float) - 1e-6]      # a look inside may still stay outside: the opening never counts on it
    pl = {"format": fmt, "seconds": total, "shots": out, "scenes": sc_, "loop_at": loop_at, "top_s": TOP_S, "felt": {"worst": worst(sc), "thing": thing(sc)["name"], **({"flip": hit} if hit else {}), "gauge": sc.get("gauge") or {}, "rungs": [{k: r.get(k) for k in ("from", "to", "fx", "sound")} for r in rs]},
            "captions": {"on": True, "margin": float(f.get("caption_margin") or S("REEL_CAPTION_MARGIN_PCT", float)), "words": int(f.get("caption_words") or 1)}, "promise": {"text": " ".join(str(sc.get("promise") or "").split()), "at": 0.0},
            "verdict": "", "open": {"clips": len(early), "pictures": len(early), "target": AB.OPEN_TARGET, "all": len(first)}}
    return dict(pl, sounds=sounds(out, pl, fmt, total, sc.get("place")))
TOP_S = 2.8                       # the top line is gone by then (the ruling, section 2)

# ------------------------------------------------------------------ what a picture and a clip are asked with (FELT_BRIEF point 2; looks._fit, looks.clip_words)
FRAMES = {"own-eyes-down": "Seen through his own eyes, looking straight down his own body, no horizon; his face is not in the picture.", "own-eyes-up": "Seen through his own eyes, looking straight up; his face is not in the picture.",
          "own-hands": "Seen through his own eyes, his own two hands in front of us; his face is not in the picture.", "extreme-close": "Extreme close-up: this one part of him fills the frame, centred in the upper half.",
          "medium": "Close to him, from the waist or the knees up, his face in the upper half, clear of the top.", "tiny-in-wide": "Very wide: the man very small inside it.", "inside": ""}
CAUGHT = "One instant in mid-action, his whole body straining."
LOOK_FRAME = "vertical 9:16 frame"
# FELT2 (23 Dec 2026): the order words that WORKED when the whole thundercloud film was made by hand with free models (152 pictures, 50 clips, 22 kept; the recipe of that film): said behind a picture of the
# man from the waist up (when it has room, as CAUGHT) and behind every clip's own words, a look inside excepted. Made with other models than the ones the month buys: NOT PROVEN on those.
RECIPE_PICTURE = "One violent instant: his hair, clothes and everything loose flung one way."
RECIPE_MOVE = "It happens violently from the very first frame, his hair and clothes whip with it, the camera shakes. One continuous shot, no cut, realistic physics."

def worn_here(shot):
    """What the picture is told he wears: everything; in an extreme close-up only the pieces its own words name, else the first one (the whole list there brought the whole body into the picture: that recipe)."""
    f = shot["felt"]; g = " ".join(str(f["gear"]).split()).rstrip(".")
    if f.get("view") != "extreme-close": return g
    ps = [x.strip() for x in re.split(r",\s*|\s+and\s+(?=(?:a|an|the)\b)", g) if x.strip()]; pic = str(shot.get("picture") or "").lower()
    def there(x): w = re.split(r"\s+(?:with|of|on|in)\s+", x.lower())[0].split()[-1].rstrip("s"); return bool(re.search(rf"\b{re.escape(w)}", pic))      # the piece's own noun: T-shirt, shorts, sneakers
    return ", ".join([x for x in ps if there(x)] or ps[:1])

def _behind(tail, own):
    """The words other steps put behind a picture (clear light for frame 1, what a mend adds), as a felt order says them: its own picture is not said twice, and nothing sends his hands or his face out of the frame."""
    from whatifs import looks as LK, shorts2 as SH
    t = LK.plain(tail)
    for a, b in ((SH.PICTURE_NOT_SHOWN.format(picture=own.rstrip(". ")), ""), (SH.PICTURE_NOT_SHOWN.format(picture=own), ""), (SH.PICTURE_NOT_CLEAN, "Every hand with five fingers, one natural face, no lettering."), (SH.PICTURE_SIMPLE, "Simple shapes, plain surfaces without lettering.")): t = t.replace(LK.plain(a), b)
    return " ".join(t.split())

def order(shot, first="", tail=""):
    """(what a felt picture is asked with, [the words that had no room]): a correction first, then the force on his body as the writer saw it, what he wears, the rung's light - never cut - then the view, the instant, the
    place and the look's words, which give way from the end; the upright frame and 'no lettering' always stay."""
    from whatifs import looks as LK, samplekinds as SK
    f = shot["felt"]; P = LK.plain; must = [P(first), LK._stop(P(shot.get("picture"))), f"The man of the reference sheet, the only person, the same face, hair and build, wearing {P(worn_here(shot)).rstrip('.')}" + (f", now {P(f['worn']).rstrip('.')}" if P(f.get("worn")) else "") + ".",
                                            "Light: " + LK._stop(P(f["light"]))]
    kind, _c, more = LK.card()["looks"][LK.look()].partition(",")      # what kind of picture it is always stays; how the look is lit and drawn gives way first
    caught = RECIPE_PICTURE if f.get("view") == "medium" else CAUGHT
    rest = [_behind(tail, str(shot.get("picture") or "")), FRAMES.get(f.get("view"), ""), *([P(LK._stop(P(f["thing"])))] if f.get("thing") else []), "Place: " + LK._stop(P(f.get("place"))) if P(f.get("place")) else "", caught, more.strip()[:1].upper() + more.strip()[1:]]
    frame = f"{kind}, no lettering, {LOOK_FRAME}."; t = " ".join(x for x in must if x); lost = []; put = []
    for x in rest:
        room = SK.TEXT_MOST - len(" ".join([t, *put, frame])) - 1
        if x and len(x) <= room: put.append(x)
        elif x is rest[-1] and room > 60: put.append(LK._stop(LK._cut(x, room - 1)))      # the look's own words give way first: nobody misses them
        elif x and x is not caught and x is not rest[-1]: lost.append(x)
    t = " ".join([t, *put[:2], frame, *put[2:]]); return LK._cut(t, SK.TEXT_MOST), lost + ([t[SK.TEXT_MOST:]] if len(t) > SK.TEXT_MOST else [])

def moved(shot):
    """What a felt clip is asked with: the moves of its shots in their order, already begun, in one take; the camera is not told to hold still (the force may shake it)."""
    from whatifs import looks as LK, samplekinds as SK
    m = [LK.plain(x).rstrip(" .,;:-") for x in shot.get("moves") or []]; m = [x[:1].upper() + x[1:] if not i else x[:1].lower() + x[1:] for i, x in enumerate(m) if x]
    if shot.get("last") and m: m.append("at its end: " + LK.plain(shot["last"]).rstrip(" .,;:-"))      # FELTK: a bought clip has no last picture - its words say how it ends
    glass = "His skin and his clothes have drained to clear glass and stay clear; the parts inside him move" if shot.get("inside") else ""
    return LK._cut(" ".join(x for x in (LK._stop(glass), LK._stop("; then ".join(m)), "" if glass else RECIPE_MOVE, "The movement has already begun in the first frame, strong and fast, and never stops. One unbroken take, the camera stays with him.", LK._stop(LK.plain(shot.get("picture"))), LK.CLIP_NEVER + ".") if x), SK.TEXT_MOST)

# ------------------------------------------------------------------ the look inside (FELT2 point 3): the picture before it drawn again with him turned to glass; a no = once more, then the rung stays outside
INSIDE_TRIES = 2                  # how often the picture inside is made: once, and once more after a no
DRAIN_S = 0.35                    # the seconds in which the shot before drains into it (code, Rs 0): no cut
GLASS = ("Edit this picture. Keep the very same man, his face, his hair, his pose, the framing, the light and the place exactly as they are. His skin, his hair and all his clothes lose all colour and become clear pale glass with a thin bright rim. "
         "Inside him, in full natural colour and each in its right place in the body: {seen} {what} A clean glass model as a doctor has it, dry and whole, readable at a glance on a phone. No lettering, " + LOOK_FRAME + ".")

def edit_words(shot, show=""):
    """What the maker is asked to change in the picture before (its image-to-image road): the correction first, the organs and the cause never cut."""
    from whatifs import looks as LK, samplekinds as SK
    seen, what = LK._stop(LK.plain(shot.get("picture"))), LK._stop(LK.plain((shot.get("inside") or {}).get("what"))); t = GLASS.format(seen=seen, what=what); show = LK._stop(LK.plain(show))
    if len(t) + len(show) + 1 > SK.TEXT_MOST: t = GLASS.format(seen=seen, what="")
    return LK._cut(f"{show} {t}".strip(), SK.TEXT_MOST)

INSIDE_EYE = ('You are shown TWO pictures of a short vertical video. Picture 1 is a man as anyone sees him. Picture 2 should be the very same picture with his skin and clothes turned to clear glass, so that one sees inside him. '
              'What picture 2 was asked to show: "{picture}".\nAnswer about picture 2 as a viewer sees it on a phone, at a glance:\n'
              '1. anatomy - does it read at once as the inside of a human body (or of the thing, when a thing was asked for), not as mush, patterns or meat?\n'
              '2. placed - is every organ where it belongs in a body, once each, in a likely size: lungs beside the heart under the ribs, liver and stomach below them, bowels above the hips?\n'
              '3. same - is it the same man in the same pose and the same framing as in picture 1?\n'
              'When one is false, also say in one short line what picture 2 should show instead: the organs and where they lie, or the man of picture 1; positive words only, never the fault.\n'
              'Return ONLY JSON: {{"anatomy": true|false, "placed": true|false, "same": true|false, "why": "<one short line>", "show": "<one short line, or empty>"}}')

def inside_asks(shot): return INSIDE_EYE.format(picture=" ".join(str(shot.get("picture") or "").split()).replace('"', "'"))

def inside_says(r):
    """The eye's three answers on a picture inside as its loop reads them; None = it cannot be read. CODE decides: one no is a no."""
    if not isinstance(r, dict) or not all(isinstance(r.get(k), bool) for k in ("anatomy", "placed", "same")): return None
    from whatifs.shorts2 import _show
    no = [w for k, w in (("anatomy", "it does not read as anatomy"), ("placed", "organs are not where they belong"), ("same", "it is not the same man")) if not r[k]]
    return {"ok": not no, "shows": r["anatomy"] and r["placed"], "clean": r["same"], "why": "; ".join(no + [" ".join(str(r.get("why") or "").split())[:120] or "no reason given"]), "show": _show(r.get("show"))}

def outside(shots_, s):
    """The rung stays outside: shot s, and every later view of its picture, become later views of the camera before it - the same clip from other seconds, closer or wider by turns. Nothing is bought for them."""
    from whatifs import shortab as AB
    a = shots_[int(s["edit"])]; part = 0; t = 0.0; z = None
    for v in shots_:
        if v is s or (v.get("src") == "same" and v.get("of") == s["i"]): v.pop("inside", None); v.pop("edit", None); v.pop("moves", None); v.pop("scene_s", None); v.update(src="same", of=a["i"], buy=0, cam=a["cam"], slow=a["slow"])
    for k, v in enumerate(shots_):
        if v.get("cam") != a["cam"] or v.get("loop"): continue
        if v is not a:
            part += 1; near = shots_[k - 1].get("cam") == a["cam"] or (k + 1 < len(shots_) and shots_[k + 1].get("cam") == a["cam"])
            v.update(part=part, at=round(t / float(a["slow"]), 3), zoom=1.0 if z > 1.0 else AB.VIEW_ZOOM if near else AGAIN)
        z = float(v.get("zoom") or 1.0); t += float(v["end"]) - float(v["start"])

def insides(pl, own, wd, ep, w, h, eye, redo=None, kept=(), free_=None):
    """FELT2 point 3: the pictures inside of a felt Short, made AFTER its outside pictures were judged together and before any clip is bought (shorts2.make): each one is the picture before it given back to the
    maker with the words of what changes (edit_words), looked at beside that picture (INSIDE_EYE). A no, or no readable answer = made once more; then the rung stays outside (outside) and the film goes on. An eye
    that is closed buys none. Returns the pictures bought here; the plan keeps what came of each (pl["felt"]["inside"])."""
    from whatifs import looks as LK, sellers as SL, shorts2 as SH
    from whatifs.core import cost_mark, log, scrub
    n = 0; told = pl["felt"].setdefault("inside", [])
    for s in [x for x in pl["shots"] if x.get("inside") and x.get("src") == "picture" and x["i"] not in (kept or ())]:
        was, img = (os.path.join(wd, f"f{i}.png") for i in (s["edit"], s["i"])); show = str((redo or {}).get(s["i"]) or ""); ok, why = False, ""
        for k in range(INSIDE_TRIES):
            left = SH.time_left_min()
            if not eye or not eye.get("open") or s["edit"] in eye.get("unread", ()): why = "nobody can look at it now"; break
            if left is not None and left < SH.PICTURE_EYE_LEFT_MIN: why = f"{left:.0f} minutes of the job are left"; break
            try:
                if free_ is not None:      # FELTK: a take of the free machine first, the same eye on it
                    from whatifs import takes as TK
                    if not TK.offer(free_, s["i"], img): free_ = None
                if free_ is None:
                    with cost_mark(SH.PICTURE_MEND if k else ""): SL.buy(LK.FIGURE_KIND, edit_words(s, show), ep, img, refs=[was], seed=f"{ep}|{s['i']}|inside{k}")
                n += 1
            except Exception as e: why = f"it could not be made ({scrub(e)[:80]})"; break
            with cost_mark(SH.PICTURE_MEND): r = SH._picture_eye(img, s.get("said"), s["picture"], ep, shot=dict(s, outside=was))
            if r == SH.PICTURE_SLOW: eye["open"], eye["closed"] = False, f"no answer in {SH.PICTURE_LOOK_S} s"; why = "the eye did not answer in time"; break
            if isinstance(r, dict) and r["ok"]: ok = True; own[s["i"]] = {"img": img, "words": edit_words(s), "still": None, "seed": f"{ep}|{s['i']}"}; break
            why = r["why"] if isinstance(r, dict) else "the eye could not read it"; show = (r or {}).get("show") or show
        told.append({"shot": s["i"] + 1, "ok": ok, "why": "" if ok else why[:160]})
        if not ok: (_ord().outside if s.get("kind") else outside)(pl["shots"], s)
        log(f"Short {ep}: its look inside (shot {s['i'] + 1}) " + ("reads as anatomy, everything in its place, the same man" if ok else f"is not used, the rung stays outside: {why}"), "INFO" if ok else "WARN", ep)
    return n

def drain(clip, frame):
    """The clip inside begins as the last picture of the shot before it, which drains into it in DRAIN_S: no cut (ffmpeg, Rs 0). The file is changed in place."""
    import cv2, subprocess
    c = cv2.VideoCapture(clip); w, h, r = int(c.get(cv2.CAP_PROP_FRAME_WIDTH)), int(c.get(cv2.CAP_PROP_FRAME_HEIGHT)), float(c.get(cv2.CAP_PROP_FPS) or 30.0); c.release(); out = clip + ".drain.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", clip, "-loop", "1", "-framerate", f"{r:g}", "-t", f"{DRAIN_S + 0.1:g}", "-i", frame, "-filter_complex",
                    f"[1:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},format=yuva420p,fade=t=out:st=0:d={DRAIN_S:g}:alpha=1[a];[0:v][a]overlay=eof_action=pass,format=yuv420p[v]",
                    "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-c:a", "copy", out], check=True, timeout=300)
    os.replace(out, clip); return clip

EYE = ('You are shown ONE picture made for one moment of a short vertical video in which something is being done to a man\'s body. What it was asked to show: "{picture}". The force that acts on him: "{force}". The part of his body it takes: "{part}".\n'
       'Answer as a viewer sees it on a phone, at a glance:\n'
       '1. part - which part of a body is in the picture? At most 6 words; "none" when there is none.\n2. force - what acts on that body? At most 8 words; "none" when nothing does.\n'
       '3. seen - is that force SEEN acting on that part of his body at this very instant? True only when its effect on the body itself is in plain sight.\n'
       '4. posed - is he posed, calm, or only standing by, as a man who waits for his photograph?\n'
       '5. clean - is it free of the faults a viewer notices at once: a deformed or extra face, hand, finger or limb; garbled text; a melted or doubled object?\n'
       'When 3 or 5 is false or 4 is true, also say in one short line what the picture should show instead: the part of the body, the force on it, what the body does; positive words only, never the fault.\n'
       'Return ONLY JSON: {{"part": "", "force": "", "seen": true|false, "posed": true|false, "clean": true|false, "why": "<one short line>", "show": "<one short line, or empty>"}}')

def eye_asks(shot):
    def q(x): return " ".join(str(x or "").split()).replace('"', "'")
    return EYE.format(picture=q(shot.get("picture")), force=q(shot["felt"]["force"]), part=q(shot["felt"]["part"]))

def eye_says(r, shot):
    """The picture eye's answer on a felt picture as its loop reads it ({ok, shows, clean, why, show}); None = it cannot be read. CODE decides: a force not seen on his body, or a man posed or calm, is a fault."""
    if not isinstance(r, dict) or not all(isinstance(r.get(k), bool) for k in ("seen", "posed", "clean")): return None
    from whatifs.shorts2 import _show
    part, force = (" ".join(str(r.get(k) or "").split())[:80] for k in ("part", "force")); shows = r["seen"] and not r["posed"] and part.lower() not in ("", "none"); f = shot["felt"]
    why = " ".join(str(r.get("why") or "").split())[:160] or "no reason given"
    return {"ok": shows and r["clean"], "shows": shows, "clean": r["clean"], "part": part, "force": force, "posed": r["posed"], "why": ("he is posed or calm: " if r["posed"] else "the force is not seen on his body: " if not shows else "") + why,
            "show": _show(r.get("show")) or ("" if shows else f"His {f['part']} at the instant the force hits: {f['force']}"[:158])}

ANEW = ('You write the picture for ONE moment of a short vertical video in which something is being done to a man\'s body. An image maker could not draw its first picture cleanly, after several tries. '
        'Write a DIFFERENT picture of the same instant that is EASIER to draw: the same part of his body under the same force, seen from another side or a little further away, simple shapes, no text or signs. '
        'Begin with the part of the body and what the force visibly does to it. He is never posed, never calm. Name only what to draw, in positive words, in one sentence of at most 30 words. '
        'Return JSON only: {"picture": "<one sentence>"}')

# ------------------------------------------------------------------ the screen: one caption line (shortab.ass) and one gauge run by code (FELT_BRIEF point 4)
GAUGE_STEP = 0.2                  # seconds between two values on the gauge

def gauge(pl):
    """[(start, end, "AIR IN SUIT 84 %")] - the gauge from the second the top line leaves: inside a rung it runs from the rung's `from` to its `to` over the seconds the rung is on screen, so it is always
    true for its picture; over the loop (the first picture again) the first rung's value."""
    f = (pl or {}).get("felt") or {}; rs = f.get("rungs") or []; name = " ".join(str((f.get("gauge") or {}).get("name") or "").split()).upper(); unit = " ".join(str((f.get("gauge") or {}).get("unit") or "").split()); unit = unit.upper() if len(unit) > 2 else unit
    if not name or not rs: return []
    def num(v): return float(_num(v) or 0.0)
    dec = 1 if any(num(r.get(k)) % 1 for r in rs for k in ("from", "to")) else 0; top = float(pl.get("top_s") or TOP_S); loop_at = float(pl["loop_at"]); out = []
    for n, r in enumerate(rs):
        mine = [s for s in pl["shots"] if s.get("beat") == n and s.get("src") != "loop"]
        if not mine: continue
        a, b, lo, hi = float(mine[0]["start"]), float(mine[-1]["end"]), num(r.get("from")), num(r.get("to")); t = a
        while t < b - 0.01:
            e = min(b, t + GAUGE_STEP); e = b if b - e < 0.05 else e; out.append((t, e, lo + (hi - lo) * min(1.0, (t - a) / max(0.1, b - a - GAUGE_STEP)))); t = e
    out.append((loop_at, float(pl["seconds"]), num(rs[0].get("from")))); ev = []; top = float(f.get("top_end", top))      # FELT2: a top line that made way for his face leaves its seconds to the gauge
    for a, e, v in out:
        a = max(a, top); tx = f"{name} {v:,.{dec}f}{unit if unit in ('%', 'x') else ' ' + unit if unit else ''}"
        if e - a < 0.02: continue
        if ev and ev[-1][2] == tx and abs(ev[-1][1] - a) < 0.02: ev[-1] = (ev[-1][0], e, tx)
        else: ev.append((a, e, tx))
    return ev

# ------------------------------------------------------------------ no text over a face (the coordinator's word of 23 Dec 2026: in our own frames a label lay over the man's forehead)
GAUGE_AT = (0.05, 0.07)           # where the gauge begins: this share of the width from its edge, this share of the height (SEEN: the ten seconds he felt have it there, small, top left)
GAUGE_K, GAUGE_W, GAUGE_LINE = 0.68, 0.36, 0.55      # its figure as a share of a label (3.1% of the height, as in those ten seconds); the most of the width it takes: never the middle; its name's line as a share of the figure
FACE_PAD = (0.10, 0.40, 0.10)     # what belongs to a face beside the finder's box (brows to chin): shares of the box at its sides, above it (forehead and hair) and below it
FACE_STEP = 0.2                   # a shot's clip is looked at so often, seconds
TOP_LEAST = 1.2                   # the top line stands at least this long or not at all

def face_box(im):
    """(x0, y0, x1, y1) of the largest face of a picture, as shares of it; None = none found. The same finder with the same numbers as shorts2._face (render.face on desk/cuts-22dec), which gives only its middle."""
    import cv2
    try:
        f = _FINDER.get("f") or _FINDER.setdefault("f", cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_alt2.xml"))); h, w = im.shape[:2]
        g = cv2.equalizeHist(cv2.cvtColor(cv2.resize(im, (max(1, round(w * 640 / h)), 640)), cv2.COLOR_BGR2GRAY)); r = f.detectMultiScale(g, 1.1, 4, minSize=(28, 28))
        if not len(r): return None
        x, y, a, b = (float(v) for v in max(r, key=lambda q: q[2])); return x / g.shape[1], y / 640, (x + a) / g.shape[1], (y + b) / 640
    except Exception: return None
_FINDER = {}

def faces(pl, clips, W, H):
    """Where his face is in every shot of the film, read from the clips themselves before the words are laid (shorts2.make): pl["felt"]["faces"] = [{i, a, b, box}], one box a shot around the face at all its
    moments, forehead and hair in it, as shares of the finished frame. A shot in which no face is found has none (an eye, a hand, a face turned away or bent far back: the finder does not see those)."""
    import cv2
    from whatifs.shorts2 import slow_of
    out = []; rs = pl["felt"].get("rungs") or []; pl["felt"].pop("top_end", None)
    for s, c in zip(pl["shots"], clips):
        cap = cv2.VideoCapture(c); w, h = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT); dur = (cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0) / (cap.get(cv2.CAP_PROP_FPS) or 30.0); n = (float(s["end"]) - float(s["start"])) / slow_of(s)
        t0 = max(0.0, dur - n) if s.get("src") == "loop" else 0.0; got = []; k = 0
        while w and h and k * FACE_STEP < max(n, 0.01):
            cap.set(cv2.CAP_PROP_POS_MSEC, 1000.0 * min(t0 + k * FACE_STEP, max(0.0, dur - 0.05))); ok, im = cap.read(); k += 1
            b = face_box(im) if ok else None
            if b: got.append(b)
        cap.release()
        if not got: continue
        x0, y0, x1, y1 = min(b[0] for b in got), min(b[1] for b in got), max(b[2] for b in got), max(b[3] for b in got); fw, fh = max(b[2] - b[0] for b in got), max(b[3] - b[1] for b in got)
        x0, x1, y0, y1 = x0 - FACE_PAD[0] * fw, x1 + FACE_PAD[0] * fw, y0 - FACE_PAD[1] * fh, y1 + FACE_PAD[2] * fh; z = max(W / w, H / h); fit = lambda v, a, B: (v * a * z - (a * z - B) / 2) / B      # the clip fills the frame, its middle kept (shorts2._assemble)
        j = 0.05 if str((rs[int(s["beat"])] if int(s["beat"]) < len(rs) else {}).get("fx") or "").strip().lower() == "shake" else 0.0                               # a blow moves the picture under the words
        out.append({"i": s["i"], "a": float(s["start"]), "b": float(s["end"]), "box": [round(v, 4) for v in (fit(x0, w, W) - j, fit(y0, h, H) - j, fit(x1, w, W) + j, fit(y1, h, H) + j)]})
    pl["felt"]["faces"] = out; return out

def on_face(pl, a, e, box, W, H):
    """The first second in [a, e] at which this box of ink (pixels) touches a face; None = never."""
    x0, y0, x1, y1 = box[0] / W, box[1] / H, box[2] / W, box[3] / H
    return min((max(float(a), f["a"]) for f in ((pl or {}).get("felt") or {}).get("faces") or [] if f["a"] < e - 0.02 and f["b"] > a + 0.02 and f["box"][0] < x1 and f["box"][2] > x0 and f["box"][1] < y1 and f["box"][3] > y0), default=None)

def two(text):
    """("HEIGHT", "5,160 m"): the gauge's name and its figure, a line each."""
    q = re.match(r"(.*?)\s*(-?\d.*)$", text); return (q.group(1), q.group(2)) if q else ("", text)

# ------------------------------------------------------------------ the free effects (FELT_BRIEF point 5; shorts2._assemble): made by ffmpeg under the words, Rs 0
WHITE_N = 3                       # white frames of a flash
BLACK_S = 0.5                     # black at the start of its rung (at most a third of its first shot)

def effect(s, pl, W, H):
    """The filters one shot's picture gets for its rung's effect ('' = none). Nothing dark or white ever touches the first shot (frame 1 has its own light gate) or the loop (its last frame joins the first)."""
    rs = ((pl or {}).get("felt") or {}).get("rungs") or []; n = int(s.get("beat") or 0)
    if s.get("loop") or n >= len(rs): return ""
    k = str(rs[n].get("fx") or "none").strip().lower(); mine = [x for x in pl["shots"] if x.get("beat") == n and x.get("src") != "loop"]; t0 = round(float(s["start"]) - float(mine[0]["start"]), 3); T = f"(t+{t0:g})"
    if k == "shake" and s["i"] == 1: return ""      # the film's first cut stays as the pictures make it: a blow on it hid it from the film judge once (MEASURED 23 Dec 2026)
    if k == "shake": return (f"scale={2 * round(W * 0.54)}:{2 * round(H * 0.54)},crop={W}:{H}:x='(iw-ow)/2*(1+0.95*exp(-5*t)*sin(n*2.3))':y='(ih-oh)/2*(1+0.95*exp(-5*t)*sin(n*3.1+1))',setsar=1,")
    if not s.get("i"): return ""
    if k == "all-black": return "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill,"      # FELTK: black with the gauge, the whole shot
    if k == "darken": return f"eq=brightness='-0.18*min(1,{T}/1.2)':eval=frame,"
    if k == "tunnel": return f"vignette=angle='0.35+0.9*min(1,t/{max(0.3, 0.8 * (float(s['end']) - float(s['start']))):.2f})':eval=frame," if s["i"] == mine[-1]["i"] else ""      # the sight closes in the rung's last shot: a whole rung in the dark shows no cuts (MEASURED 23 Dec 2026)
    if t0 > 0: return ""
    if k == "flash": return f"drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='lt(n,{WHITE_N})',"
    if k == "black": return f"drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='lt(t,{black_s(s)})',"
    return ""

def black_s(s): return round(min(BLACK_S, (float(s["end"]) - float(s["start"])) / 3), 2)

def jumps(pl):
    """The seconds where an effect itself ends with a jump of the picture (the last white frame, the end of a black start): no cut of the plan's (shortab.scenes_report)."""
    out = []
    for n, r in enumerate(((pl or {}).get("felt") or {}).get("rungs") or []):
        k = str(r.get("fx") or "").strip().lower(); s = next((x for x in pl["shots"] if x.get("beat") == n and x.get("i")), None)
        if n and s and k in ("flash", "black"): out.append(round(float(s["start"]) + (WHITE_N / 30.0 if k == "flash" else black_s(s)), 3))
    return out

# ------------------------------------------------------------------ the sound: one cue a rung, the voice under it, one hole before the worst rung (FELT_BRIEF point 5; shorts2.make)
CUE_S, CUE_DB, WORST_DB = 0.8, 2.0, 8.0      # how long a cue is; how far its first moment stands over the speaking voice, and the worst rung's (NOT HEARD by any session: his ear decides)
HUSH_G = 0.1                      # FELT2: what is left of the bed and of the clips' own sound in the hush before the flip: 20 dB down (the ten seconds he felt: the hit stands 20 dB over the moment before it, MEASURED)
DUCK, DUCK_S = 0.45, 0.35         # the voice's gain while a cue strikes, and for how long
KINDS = (("heart", r"heart|pulse|throb"), ("hiss", r"hiss|air|steam|wind|breath|gasp|whistl|sucking|valve|gas\b"), ("creak", r"creak|groan|grind|bend|stretch|strain|squeal|shriek|scrap"),
         ("crack", r"crack|snap|rip|tear|break|pop|crunch|tick|kernel|clang|click"), ("roar", r"roar|rush|pour|rumbl|slid|water|corn|flood|surge|splash|bubbl"), ("boom", r"."))

def cue_kind(said):
    """Which of the house's cues a rung's own words ask for: the word said FIRST decides ('stone cracking under his feet' = crack); no word of ours = boom."""
    t = str(said or "").lower(); hit = [(m.start(), i, k) for i, (k, rx) in enumerate(KINDS[:-1]) for m in [re.search(rx, t)] if m]; return min(hit)[2] if hit else "boom"

def cue(kind, seed="", sr=48000):
    """One cue made by code (mono, peak 1, a hard start, nothing downloaded): each has a part a phone's speaker plays (over 400 Hz)."""
    import hashlib, numpy as np
    from whatifs import sound as SD
    rng = np.random.default_rng(int(hashlib.md5(f"{seed}|{kind}".encode()).hexdigest()[:8], 16)); m = int(CUE_S * sr); t = np.arange(m) / sr; nz = rng.standard_normal(m); low = SD._smooth(nz.astype(np.float32), max(2, sr // 1200)) * 4
    if kind == "hiss": x = (nz - SD._smooth(nz.astype(np.float32), 6)) * np.exp(-t * 3.2)
    elif kind == "roar": x = (low + 0.35 * nz) * np.exp(-t * 2.2) * (1 + 0.3 * np.sin(2 * np.pi * 11 * t))
    elif kind == "crack": x = nz * (np.exp(-t * 60) + 0.7 * np.exp(-np.clip(t - 0.07, 0, None) * 70) * (t > 0.07) + 0.4 * np.exp(-np.clip(t - 0.19, 0, None) * 60) * (t > 0.19)) + 0.6 * np.sin(2 * np.pi * 520 * t) * np.exp(-t * 22)
    elif kind == "creak": f = 210 + 90 * np.sin(2 * np.pi * 1.3 * t) + 25 * np.sin(2 * np.pi * 17 * t); x = (np.sign(np.sin(2 * np.pi * np.cumsum(f) / sr)) * 0.6 + 0.25 * nz) * np.exp(-t * 2.4)
    elif kind == "heart": x = sum(np.sin(2 * np.pi * 95 * np.clip(t - a, 0, None)) * np.exp(-np.clip(t - a, 0, None) * 16) * (t >= a) * g + 0.3 * np.sin(2 * np.pi * 440 * np.clip(t - a, 0, None)) * np.exp(-np.clip(t - a, 0, None) * 40) * (t >= a) * g for a, g in ((0.0, 1.0), (0.24, 0.8)))
    else: x = np.sin(2 * np.pi * (52 + 70 * np.exp(-t * 14)) * t) * np.exp(-t * 4) + 0.55 * np.sin(2 * np.pi * 430 * t) * np.exp(-t * 14) + 0.5 * nz * np.exp(-t * 45)
    x = np.tanh(2.2 * x / (np.abs(x).max() + 1e-9)); x[-int(0.08 * sr):] *= np.linspace(1, 0, int(0.08 * sr)); return x / (np.abs(x).max() + 1e-9)

def hole(pl):
    """(start, end) of the held breath as the plan shows it (its one shot without words); None without one."""
    h = ((pl or {}).get("felt") or {}).get("hole")
    if h: return float(h[0]), float(h[1])      # FELTK: over the end of the shot before the worst
    for s in (pl or {}).get("shots") or []:
        if s.get("felt") and not s.get("said") and s.get("src") != "loop": return float(s["start"]), float(s["end"])
    return None

def cues(pl):
    """[{at, kind, worst}] - the hit of the flip, then one cue where each rung after the first begins (the first rung opens the film with its own words and picture); the worst rung's at the end of the held breath."""
    f = (pl or {}).get("felt") or {}; rs = f.get("rungs") or []; h = hole(pl); out = [{"at": float(f["flip"]["hush"][1]), "kind": cue_kind(f["flip"].get("sound")), "worst": False, "flip": True}] if f.get("flip") else []
    for n in range(1, len(rs)):
        mine = [s for s in pl["shots"] if s.get("beat") == n and s.get("src") != "loop"]
        if mine: at = float(mine[0]["start"]); w = n + 1 == f.get("worst"); out.append({"at": round(h[1], 3) if w and h and abs(h[0] - at) < 0.01 else at, "kind": cue_kind(rs[n].get("sound")), "worst": w})
    return out

def sounds(shots_, pl, fmt, total, subject=""):
    """What the bed is told (shortab.music_bed) and where its level is not measured: the place's texture as every scenes Short has it; no rise and no hit of the house's - the cues are the hits."""
    from whatifs import shortab as AB
    s = AB.moments(shots_, fmt, total, subject); h = hole(pl); q = cues(pl); u = ((pl.get("felt") or {}).get("flip") or {}).get("hush")
    return {"textures": s.get("textures") or [], "skip": [[round(c["at"] - 0.05, 2), round(c["at"] + CUE_S, 2)] for c in q] + ([[round(h[0] - 0.05, 2), round(h[1] + 0.02, 2)]] if h else []) + ([[round(u[0] - 0.05, 2), round(u[1] + 0.02, 2)]] if u else []), **({"hole": [round(x, 3) for x in h]} if h else {}), **({"hush": [round(x, 3) for x in u] + [HUSH_G]} if u else {})}

def score(bed, voice, pl, wd, tl=None, ep=""):
    """(bed, voice) as a felt Short mixes them: the bed silent in the held breath and carrying each rung's cue, the voice lower while a cue strikes. The two files as they are for any other Short."""
    q = cues(pl)
    if tl and ((pl or {}).get("felt") or {}).get("ordeal"): from whatifs import ordeal as ORD; bed = ORD.body(bed, pl, tl, wd, ep)      # FELTK 5: his heart, and his breath when one was bought
    if not q: return bed, voice
    import os, numpy as np, soundfile as sf
    from whatifs import shortab as AB
    x, sr = sf.read(bed, dtype="float64"); x = x.mean(1) if x.ndim > 1 else x; v, vr = sf.read(voice, dtype="float64"); v = v.mean(1) if v.ndim > 1 else v
    h = hole(pl); t = np.arange(len(x)) / sr; tv = np.arange(len(v)) / vr; loud = AB.BED_RMS * 10 ** (S("SHORT_BED_UNDER_DB", float) / 20.0)      # the voice's speaking level as the bed file counts it (shortab.mix)
    if h: x *= np.interp(t, [h[0], h[0] + 0.05, h[1] - 0.005, h[1]], [1.0, 0.0, 0.0, 1.0])
    u = ((pl.get("felt") or {}).get("flip") or {}).get("hush")
    if u: x *= np.interp(t, [u[0], u[0] + 0.05, u[1] - 0.005, u[1]], [1.0, HUSH_G, HUSH_G, 1.0])
    g = np.ones(len(v))
    for i, c in enumerate(q):
        z = cue(c["kind"], f"{i}|{c['at']:g}", sr); k = int(0.25 * sr); z = z * loud * 10 ** ((WORST_DB if c["worst"] or c.get("flip") else CUE_DB) / 20.0) / (np.sqrt(np.mean(z[:k] ** 2)) + 1e-9); i0 = int(round(c["at"] * sr)); e = min(len(x), i0 + len(z)); x[i0:e] += z[:e - i0]
        g *= np.interp(tv, [c["at"] - 0.03, c["at"], c["at"] + DUCK_S, c["at"] + DUCK_S + 0.12], [1.0, DUCK, DUCK, 1.0])
    b2, v2 = os.path.join(wd, "bed_felt.wav"), os.path.join(wd, "voice_felt.wav"); sf.write(b2, np.stack([x, x], 1).astype(np.float32), sr, subtype="FLOAT"); sf.write(v2, (v * g).astype(np.float32), vr, subtype="FLOAT"); return b2, v2
