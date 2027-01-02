"""FROM A FINISHED SCRIPT TO PAINTINGS AND SHOTS: painter sheets, painted shots and one plan a shot, all written by code and the shot writer's model, buying and drawing nothing. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import contextlib, copy, functools, hashlib, json, math, re
from collections import Counter

from whatifs import comicwrite as CW
from whatifs import direction as DIR
from whatifs import paintshot as PS
from whatifs import paintlive as PL
from whatifs.core import S, log, scrub, store
from whatifs.skyfx import PIECES

PAINT_STYLE = "Drawn like an animated adventure drama for grown-ups: an inked graphic novel, bold confident black outline, flat muted colours with one hard-edged shadow shape, real grown-up proportions, eyes of natural size with visible whites, no skin texture, a muted world with deep shadows and one warm accent light, hair and cloth in motion, faces with their whole feeling. Original, not resembling any known film, comic, game or anime. No text, no watermark, no frame lines."
PAINT_ROLE, SHEETS_INR, SHOTS_INR = "story_reader", 18, 18
SHEETS_STEP, SHOTS_STEP = "paint_sheets", "paint_shots"
KINDS = ("figure", "faces", "place", "things", "move", "force")
LAYOUT_BY_KIND = {"figure": "row", "faces": "grid", "place": "grid", "things": "grid", "move": "six", "force": "grid"}
FIELDS_BY_KIND = {"figure": 4, "faces": 4, "place": 4, "things": 4, "move": 6, "force": 4}
FORCE_LONG_PIECES = ("roar", "lines", "ripple")
FOOD_STAIN = re.compile(r"\b(stain|stains|stained(?!\s+glass)|spill|spills|spilled|spilt|splatter|sauce|ketchup|soup|curry|gravy|juice)\b", re.I)      # job 117 lesson 8: food, a stain, a spill; a wave's splash and a street's jam are none
RED_NEAR = re.compile(r"\b(red|crimson|scarlet|blood-red|dark red|bright red)(\s+)(?=(\w+\s+){0,2}(stain|stains|spill|sauce|ketchup|splatter|juice|soup|curry|gravy)\b|(jam|splash|smear|blot)\b)", re.I)      # ... a red one reads as blood
STAIN_RULE = "Any food stain, splash or spilled sauce is drawn small and orange-brown, never red, so that nobody can read it as blood."
FORCE_FRONT = "the front of the force flying to the RIGHT: hooked claws and crests of its own matter with bright edges, a hollow in the middle lit from inside, torn pieces flying ahead of it; its left end runs open to the left border"
FORCE_BODY = "a long band of the same matter from the left border to the right border, the same height at both ends so that it can be joined to itself; dark inside, lit from inside by its light (lightning, fire or sun), its upper and lower edge ragged flames of the same matter"
FORCE_CLOSE = "the same matter so near that it fills the whole field to every border, no ground to be seen: folds, light and torn pieces rushing from the upper right to the lower left"
FORCE_WORD = "the letters {word} and nothing else, huge, leaning, made of the same matter with a clean bright outline, readable at once"
FORCE_PIECES = "six torn pieces of the same matter, well apart"
FORCE_EXAMPLE = {"force": "<force sheet id>", "path": [[.12, .5, .18], [.5, .32, .26], [.88, .5, .40]], "go": [0.2, 2.0], "end": "hit", "say": False}
MOVE_STAGES = ("begins", "a third", "two thirds", "just before the end", "the end", "after")
FEELS = ("dread", "fear", "shock", "rage", "awe", "triumph", "calm power", "wonder", "tender", "playful", "grief", "mockery")
_DANGER_FEELS = frozenset(("dread", "fear", "shock", "rage", "grief"))
_CAUSE_KEYS = ("power", "power_use", "cause", "power_look", "foe_power_look", "power_owner", "owner", "power_colour", "foe_colour", "foe")
_SOFT_WORDS = re.compile(r"\b(smiling|laughing|relaxed|calm|cheerful|cute)\b", re.I)
_CRASH_PIECES = frozenset(("crash", "roar", "explosion"))
_SUNNY_PLACE = re.compile(r"\b(sunny|clear|holiday)\b", re.I)


def fits_on():
    try: return S("FITS_ON", bool)
    except Exception: return True


def cause_on():
    try: return S("CAUSE_SEEN_ON", bool)
    except Exception: return True


_NONORDINARY = re.compile(r"\b(god|goddess|dragon|monster|demon|devil|angel|spirit|ghost|phantom|giant|troll|ogre|goblin|fairy|elf|mermaid|merman|vampire|werewolf|zombie|alien|robot|android|cyborg|mutant|beast|creature|leviathan|kraken|phoenix|griffin|unicorn|sphinx|titan|deity|oracle|witch|wizard|sorcerer|sorceress|warlock|genie|jinn|elemental|storm|thunder|lightning|flame|shadow|wind|winter|frost|fire|sea|ocean|sun|moon|night|death|time|gravity|rain|snow|talking [a-z]+|[a-z]+ being|being of [a-z]+)\b", re.I)
_ORDINARY = re.compile(r"\b(man|woman|boy|girl|child|kid|baby|person|people|human|hero|heroine|villager|farmer|king|queen|prince|princess|soldier|captain|worker|mother|father|son|daughter|brother|sister|friend|driver|pilot|teacher|doctor|nurse|thief|guard|merchant|tailor|blacksmith|cook|priest|monk|dancer|singer|runner|walker|keeper|guardian)\b", re.I)


def _is_nonordinary(sheet):
    if not isinstance(sheet, dict): return False
    if sheet.get("ordinary") is False or sheet.get("nonordinary") is True or sheet.get("non_ordinary") is True: return True
    if sheet.get("ordinary") is True or sheet.get("nonordinary") is False or sheet.get("non_ordinary") is False: return False
    if str(sheet.get("kind") or "") not in ("figure", "faces", "move"): return False
    of = str(sheet.get("of") or "")
    text = " ".join([of, str(sheet.get("look") or "")])      # RULES 56: what it IS, never its poses: a coat flung open "like broken wings" made a young man a winged being, twice
    if _NONORDINARY.search(of): return True
    if _ORDINARY.search(of) and not _NONORDINARY.search(text): return False
    cues = re.search(r"\b(glow(?:s|ing)?|wings?|tentacles?|flames?|made of|born of|horns?|scales?|fangs?|claws?|smoke body|cloud body|not human|inhuman|supernatural|magic(?:al)?|enchanted|shape[- ]?shift(?:er|ing)?|levitat(?:e|es|ing)?|six arms|three eyes)\b", text, re.I)
    return bool(cues)


def _expects_clean(v):
    if not isinstance(v, (list, tuple)): return None
    out = [" ".join(str(x).split()) for x in v if str(x).strip()]
    return out if len(out) == len(v) else None


def _expects_fault(expects, sid):
    got = _expects_clean(expects)
    if got is None or not (4 <= len(got) <= 6):
        return f"sheet '{sid}': expects must be 4 to 6 features of this being"
    if len({x.lower() for x in got}) != len(got):
        return f"sheet '{sid}': expects has the same feature twice"
    if any(WRITING.search(x) for x in got):
        return f"sheet '{sid}': expects asks for writing in the picture"
    return ""


def _power_look_shape(v):
    if not isinstance(v, dict): return None
    what, colour, sheet = v.get("what"), v.get("colour"), v.get("sheet")
    if not all(isinstance(x, str) and x.strip() for x in (what, colour, sheet)): return None
    return {"what": " ".join(what.split()), "colour": " ".join(colour.split()), "sheet": " ".join(sheet.split())}


def _power_look_faults_obj(v, where="power_look"):
    if _power_look_shape(v) is None:
        return [f"{where} must be a table with what, colour and sheet"]
    return []


def _colour_key(c):
    s = " ".join(str(c or "").lower().split())
    for w, k in (("red", "red"), ("crimson", "red"), ("green", "green"), ("emerald", "green"), ("blue", "blue"), ("azure", "blue"), ("yellow", "yellow"), ("gold", "gold"), ("orange", "orange"), ("violet", "violet"), ("purple", "violet"), ("pink", "pink"), ("white", "white"), ("black", "black"), ("silver", "silver"), ("grey", "grey"), ("gray", "grey"), ("brown", "brown"), ("cyan", "cyan"), ("teal", "teal")):
        if w in s: return k
    return s


def _all_power_looks(shots_list=None, sheets_list=None, paper=None):
    out = []

    def walk(x, where, owner=None):
        if isinstance(x, dict):
            for k in ("power_look", "foe_power_look"):
                if k in x:
                    own = x.get("power_owner") or x.get("owner") or x.get("being") or x.get("of") or x.get("who") or x.get("speaker") or x.get("caster") or owner
                    out.append((x[k], where + "." + k, str(own or "").strip().lower(), k == "foe_power_look" or x.get("foe") is True))
            for k, v in x.items():
                if k not in ("power_look", "foe_power_look"):
                    walk(v, where + "." + str(k), owner)
        elif isinstance(x, (list, tuple)):
            for i, v in enumerate(x): walk(v, f"{where}[{i}]", owner)

    if shots_list is not None: walk(shots_list, "shots")
    if paper is not None: walk(paper, "paper")
    return out


def _power_faults(shots_list=None, sheets_list=None, paper=None):
    if not cause_on(): return []
    F = []; entries = _all_power_looks(shots_list, sheets_list, paper)
    seen = []
    for v, where, owner, foe in entries:
        F += [f"{where}: {m}" for m in _power_look_faults_obj(v, where)]
        ok = _power_look_shape(v)
        if ok: seen.append((ok, where, owner, foe))
    if not seen: return F
    base = None
    for ok, where, owner, foe in seen:
        if not foe and base is None: base = ok
    owners = {o for _, _, o, _ in seen if o}
    if base:
        for ok, where, owner, foe in seen:
            if foe:
                if _colour_key(ok["colour"]) == _colour_key(base["colour"]):
                    F.append(f"{where}: the foe's colour must contrast with the film's power_look colour")
            elif ok != base and (not owner or not owners or owner == str(_owner_of_base(seen, base) or "")):
                F.append(f"{where}: the film has ONE power_look, the same what, colour and sheet in every use")
    by_owner = {}
    for ok, where, owner, foe in seen:
        if owner: by_owner.setdefault(owner, []).append((ok, where))
    for owner, vals in by_owner.items():
        first = vals[0][0]
        for ok, where in vals[1:]:
            if ok != first:
                F.append(f"{where}: power_look for '{owner}' changes between uses; it is one look for the film")
    if len(by_owner) > 1 and not any(foe for _, _, _, foe in seen):
        oks = list(by_owner.values())
        for i in range(len(oks)):
            for j in range(i + 1, len(oks)):
                if _colour_key(oks[i][0][0]["colour"]) == _colour_key(oks[j][0][0]["colour"]):
                    F.append("the film's power colours do not contrast between its uses")
    foe_cols = []
    def scan(x):
        if isinstance(x, dict):
            for k in ("foe_colour", "foe_color", "foe_power_colour", "foe_power_color"):
                if isinstance(x.get(k), str) and x[k].strip(): foe_cols.append(x[k])
            if isinstance(x.get("foe"), str) and x["foe"].strip(): foe_cols.append(x["foe"])
            for v in x.values(): scan(v)
        elif isinstance(x, (list, tuple)):
            for v in x: scan(v)
    for src in (shots_list, sheets_list, paper):
        if src is not None: scan(src)
    if base:
        for c in foe_cols:
            if _colour_key(c) == _colour_key(base["colour"]):
                F.append("the foe's colour must contrast with the film's power_look colour")
    return list(dict.fromkeys(F))


def _owner_of_base(seen, base):
    for ok, where, owner, foe in seen:
        if ok == base and not foe: return owner
    return ""


def misfit_lessons(most=3, rows=None):
    """The newest "misfit: ..." lessons, at most most of them, for the next painted plan's prompt."""
    try: rows = store().rows("Lessons") if rows is None else rows
    except Exception: return []
    out = []
    for r in reversed(list(rows or [])):
        text = str((r or {}).get("lesson") or "")
        if text.lower().startswith("misfit:"):
            why = text.split(":", 1)[1].strip()
            if why and why not in out: out.append(why)
            if len(out) >= most: break
    return out


def _misfit_note():
    if not fits_on(): return ""
    from whatifs import firsttry as FT
    ft = ""
    try: ft = FT.lessons()
    except Exception: ft = ""
    from whatifs import masters as MA
    if MA.on(): return ("\n" + ft) if ft else ""      # each craft's guide already carries its own lessons: never told twice
    got = misfit_lessons(3)
    out = ("\nMISFITS TO AVOID (from earlier films: is ... should be ...)\n" + "\n".join(f"- {x}" for x in got)) if got else ""
    return (out + ("\n" + ft if ft else "")).strip("\n")


DEFAULT_LIGHT = "one warm light from the right, quiet cool shadow from the left"
LONG_LINE_S, SHORT_LINE_S, PART_LINES = 7.0, 3.5, 40
SPLIT_LINE_S, HELD_MIN = 2.4, 0.3      # a line from this length may be told in two shots; the shortest held breath
CUT_FIRST_MIN_S, CUT_LATER_S = 3.5, 5.0
ACTING_MIN, FACE_MIN = 60, 25
BEHIND = re.compile(r"(from behind|seen from behind|walking away|walks away|walked away|back view|back to (?:the|our) (?:camera|viewer)|backs? to (?:the|our)|turned away|turns away)", re.I)
FRONT_BAD = re.compile(r"\b(from behind|back view|seen from behind)\b", re.I)
# NO CATALOGUE POSES (28 Dec 2026): the first sheet this plan ordered alone came back as four men standing about; what made the difference was a deed at its peak in every field and a named camera
POSE_RESTS = re.compile(r"\b(stand(?:s|ing)? (?:still|tall|upright|quietly|there)|at rest|neutral|idle|relaxed|motionless|unmoving|waiting|arms? at (?:his|her|its|the) sides?)\b", re.I)
CAUSE_NOTE = "(cause)"      # a shot fault of this law is asked about once and is then a note: it never makes the deed a safe shot (R-K8)
FIELD_CAMERA = re.compile(r"\b(from (?:low|far |high )?(?:below|down|above|up|the side|the front)|seen from (?:low|below|above|the side|the front)|low angle|high angle|side view|three-quarter|straight at us|into the lens|toward us|close to us)\b", re.I)
_hits_cache = None


def hit_names():
    """The closed list of our sound names, taken from the code that lays the sounds today (storysound.placed, through comicwrite)."""
    global _hits_cache
    if _hits_cache is None:
        snd = getattr(CW, "_SND", None)
        if snd is None:
            from whatifs import storysound as snd
        _hits_cache = tuple(snd.placed())
    from whatifs import tellkind as TK
    return TK.toys(_hits_cache)


def _moves_max():
    try: return max(0, int(S("PAINT_MOVES_MAX", int)))
    except Exception: return 3


MOMENT_MAX_S = 1.8
ACT_LEAST_S, ACT_MOST_S = 3.0, 5.0      # his 1664: one action of the hits runs 2.4 to 3 s and longer and the next goes on from it; ours were 61 pieces of 1.5 s. The longest is one clip of the film machine
ACTS_ORDER = ("EVERY PICTURE REALLY MOVES: each shot becomes one clip in which its beings act. So a shot is one whole act of 3 to 5 s seen in one picture: the doer, the one it is done to and the place together, from the start of the deed to what comes of it. "
              "The next shot goes on from where this one ended, in the same place, nearer or from a new side. Shorter only for a blow, a shout or a jump to another place: two thirds of the film lie in shots of 3 s or more. Cuts inside a shot only where the place changes. ")
STILLS_ORDER = ("No shot over 4 s without a second pose, a piece, a place changing, a stride or a travelling layer; a moving camera does not count. ",
                "A view over 1.8 s needs a deed of its own (second pose, piece, stride, change, travelling layer or hit): a new face or breathing body alone carries at most 1.8 s, never two quiet views in a row, and once in 60 s one marked hush or moment held breath may last 2.5 s. ")      # where the pictures stand still
MOMENT_ORDER = ('A moment field is a whole picture with its beings in it: show it as {"place": field} ALONE, no figure, face or thing over it, at most 1.8 s, with a camera and with the light, spray, sparks or lines the deed throws (piece), and with its hit; the views before and after it show the movement that leads there. Use every moment field at least once, at the instant it was painted for.')


CROWD_MOST = 3      # one field in one view: more is a crowd of copies
CROWD_NOTE, TWICE_NOTE = "one figure copied", "shown the same way"      # both are asked about once and are then a note
CROWD_SHEETS_ORDER = "A crowd, army, flock or fleet is never one figure copied: paint it WHOLE (a moment field, or a place field with the crowd in it), every face in the front row different, no pattern. "
TWICE_SHEETS_ORDER = "A being that flies or runs is never shown twice the same way: paint it from the front, from above, from below and close on the face. "
CROWD_SHOTS_ORDER = "A crowd, army, flock or fleet is never one figure copied (one field at most three times a view): show it painted WHOLE (a moment field or a place field), every face in the front row different, no pattern. "
TWICE_SHOTS_ORDER = "A being in the air or running is never shown twice with the same field, view and act: turn to the front, above, below, or close on the face. "
POSE_SHOTS_ORDER = "A figure that sits, leans, falls or stands high up is shown with what holds it; with nothing seen to hold it, take a field that flies or leaps, or one that stands on the ground. "      # D1
_AIR_ACTS = r"(?:fly|flies|flying|flew|fall|falls|falling|fell|thrown|soars?|soaring|hovers?|hovering|leaps?|leaping|leapt|jumps?|jumping|dives?|diving|plunges?|plunging)"
_RUN_ACTS = r"(?:run|runs|running|ran|flee|flees|fleeing|fled|chase|chases|chasing|charge|charges|charging|march|marches|marching|sprint|sprints|sprinting|gallops?|galloping)"
_WALK_ACTS = r"(?:walk|walks|walking|walked)"
_ALOFT = r"(?:airborne|in the air|in mid[- ]?air|mid[- ](?:air|leap|jump|flight)|in (?:full )?flight|off the ground)"
_CLOSE_SIZES = ("waist", "chest", "face", "knees", "head", "close")


def _moments_max():
    try: return max(0, int(S("PAINT_MOMENTS_MAX", int)))
    except Exception: return 2


def _is_moment(sheet):
    return isinstance(sheet, dict) and str(sheet.get("kind") or "") == "place" and sheet.get("moment") is True


def _moment_fields(sheets_list):
    return {f["name"] for s in sheets_list or [] if _is_moment(s) for f in s.get("fields") or [] if isinstance(f, dict) and f.get("name")}


def _is_moment_view(v, mfields):
    return bool(mfields and isinstance(v, dict) and any(isinstance(l, dict) and isinstance(l.get("place"), str) and l["place"] in mfields for l in v.get("layers") or []))


def _force_max():
    try: return max(0, int(S("PAINT_FORCE_MAX", int)))
    except Exception: return 1


def _force_sentence(role, word=None):
    if role == "front": return FORCE_FRONT
    if role == "body": return FORCE_BODY
    if role == "close": return FORCE_CLOSE
    if role == "word": return FORCE_WORD.format(word=str(word or "").strip() or "<THE SHOUTED WORD>")
    return FORCE_PIECES


def layout_of(sheet):
    return str((sheet or {}).get("layout") or LAYOUT_BY_KIND.get(str((sheet or {}).get("kind") or ""), "grid"))


def _deed(line):
    return bool((line or {}).get("strike") or (line or {}).get("climax") or (line or {}).get("moment"))


QUIET_MAX_S, HELD_BREATH_MAX_S, HELD_BREATH_GAP_S = 1.8, 2.5, 60.0


def _view_marked(v, marked=False, row=None):
    if marked is True: return True
    for d in (marked, row, v):
        if isinstance(d, dict) and any(d.get(k) for k in ("hush", "moment", "big")):
            return True
    return False


def _view_deed(v, hits=None, start0=None):
    """True where a view does a deed of its own: a second pose, piece, stride, change or travelling layer, or a hit."""
    if not isinstance(v, dict): return False
    secs = v.get("secs") if isinstance(v.get("secs"), (int, float)) and not isinstance(v.get("secs"), bool) else 3.0
    for l in v.get("layers") or []:
        if not isinstance(l, dict): continue
        if isinstance(l.get("poses"), list) and len({x for x in l["poses"] if isinstance(x, str)}) >= 2: return True
        if "piece" in l or "stride" in l: return True
        if isinstance(l.get("change"), dict): return True
        if _travelling_layer(l): return True
    return bool(_hit_locals(v, secs, start0, hits))


def _is_note(f):
    return bool(re.search(r"quiet view|a held breath of [\d.e+-]+ s", str(f)))


def _cause_deed(line):
    return bool(_deed(line) or (line or {}).get("power") or (line or {}).get("power_use") or (line or {}).get("cause") or (line or {}).get("deed"))


def _is_back(sheet):
    if (sheet or {}).get("back") is True: return True
    sid = str((sheet or {}).get("id") or "").lower()
    if "back" in re.split(r"[^a-z]+", sid): return True
    blob = " " + str((sheet or {}).get("look") or "").lower() + " " + " ".join(str(f.get("text") or "").lower() for f in (sheet or {}).get("fields") or []) + " "
    return bool(BEHIND.search(blob))
CORNERS = ("top left", "top right", "bottom left", "bottom right")
CAMERAS = {
    "still": ("the camera stands still", {"push": [1, 1]}),
    "push": ("a slow push in", {"push": [1.02, 1.08]}),
    "pull": ("a slow pull back", {"push": [1.08, 1.0]}),
    "slide": ("a slow slide sideways, no push", {"push": [1, 1], "slide": [-0.04, 0]}),
    "push_slide": ("a slow push in while sliding sideways", {"push": [1.02, 1.08], "slide": [-0.04, 0]}),
    "punch": ("a hard punch-in on every hit, then back to rest; when something lands (needs a hit in the shot)", {"push": [1, 1]}),
    "follow": ("travel beside a moving being at one screen place while the place moves past, starting 0.12 s after the being and settling 0.2 s after it; when somebody runs, flies or falls across (needs a traveller)", {"push": [1.12, 1.12]}),
    "reveal": ("start close at 1.5x on look_at, hold 0.4 s, pull back to the whole picture fast first and soft at end over 0.5 to 1.2 s; when the viewer must first believe it is small (needs look_at)", {"push": [1.5, 1]}),
    "dive": ("fall toward look_at, accelerating from 1x to 1.45x, slow in the first third; when we go in with him (needs look_at)", {"push": [1, 1.45]}),
    "rise": ("rise from the lower to the upper third at 1.4x, for something huge; when how tall it is matters", {"push": [1.4, 1.4]}),
    "lean": ("a slow 1.06x to 1.14x push while turning at most 3 degrees, for dread; when something is wrong", {"push": [1.06, 1.14]}),
}
NEW_CAMERAS = ("punch", "follow", "reveal", "dive", "rise", "lean")
CAMERA_RULES = ("Camera laws: never the same camera word in three shots in a row (still counts); punch at most once in any 6 s of film; a speaking face of more than three words uses only still, push or lean; at least one of punch, follow, reveal, dive, rise or lean every 40 s of film. "
                "punch needs a hit in its shot; follow needs a traveller; reveal and dive need look_at [x, y] in picture shares 0..1; rise and lean take an optional look_at. Never show a black edge: travel is clamped to what the zoom leaves. "
                "A long shot over 4 s needs a second pose, piece, stride, change or travelling layer, never only a moving camera.")
SIZES = {"whole": 1.0, "waist": 0.85, "face": 0.7, "small": 0.45, "large": 1.2}
ATS = {"left": [-0.18, 0], "centre": [0, 0], "right": [0.18, 0], "low": [0, 0.09], "high": [0, -0.09]}
PATHS = {"still": None, "fall": [0, 0.08], "rise": [0, -0.08], "across": [0.1, 0], "away": [-0.1, 0], "come": [0, 0.05]}
PATH_SAYS = {"still": "it lies or stands where it is", "fall": "it falls in from above the picture, faster and faster, to its place", "rise": "it shoots up from below the picture to its place, slower and slower",
             "across": "it flies through the whole picture from one side to the other", "away": "it flies off into the depth and grows small", "come": "it rushes out of the depth toward us and grows huge"}
ORDER_VERBS = ("climb", "come", "open", "stay", "take", "give", "go", "stop", "hold", "run", "look", "watch", "bring", "shut", "push", "pull", "wait", "follow")
SHOUT_CUES = re.compile(r"\b(shout(?:s|ed|ing)?|yell(?:s|ed|ing)?|scream(?:s|ed|ing)?|roar(?:s|ed|ing)?|thunder(?:s|ed|ing)?|command(?:s|ed|ing)?|order(?:s|ed|ing)?|cry|cries|cried|call(?:s|ed|ing)?)\b", re.I)
_CAP_COMMON = frozenset("A I AN THE HE SHE IT WE YOU THEY AND OR TO OF IN ON AT BY AS IS ARE WAS WERE BE SO NO MY YOUR HIS HER OUR THEIR ALL BUT FOR NOT NOW ONE TWO".split())
def _language_text(row):
    if not isinstance(row, dict): return ""
    out = []
    for k in ("say", "text", "line", "seen", "words", "speech", "dialogue", "quote", "shout"):
        v = row.get(k)
        if isinstance(v, str) and v.strip(): out.append(v)
        elif isinstance(v, (list, tuple)): out += [str(x) for x in v if isinstance(x, str)]
    return " ".join(out)
def _shout_order(row):
    text = _language_text(row)
    if not text: return False
    low = text.lower()
    cue = bool(SHOUT_CUES.search(low))
    orders = [m for m in re.finditer(r"[a-z]+", low) if m.group(0) in ORDER_VERBS]
    caps = [w for w in re.findall(r"\b[A-Z]{1,6}\b", text) if w.lower() in ORDER_VERBS or (cue and w not in _CAP_COMMON)]
    return bool(caps) or (cue and bool(orders))
def _shouted_word(paper):
    rows = _paper_shots(paper); cands = []
    for i, row in enumerate(rows):
        if not _shout_order(row): continue
        text = _language_text(row); seen = set()
        for j, w in enumerate(re.findall(r"\b[A-Z]{1,6}\b", text)):
            low = w.lower()
            if w in _CAP_COMMON or low in seen: continue
            if low in ORDER_VERBS or len(w) <= 6:
                seen.add(low); cands.append((len(w), i, j, w))
        if not cands:
            for j, m in enumerate(re.finditer(r"[A-Za-z]{1,6}", text)):
                low = m.group(0).lower()
                if low in ORDER_VERBS: cands.append((len(low), i, j, low.upper()))
    if not cands:
        for i, row in enumerate(rows):
            text = _language_text(row)
            for j, m in enumerate(re.finditer(r"[A-Za-z]{1,6}", text)):
                if m.group(0).lower() in ORDER_VERBS:
                    if re.search(r"[A-Z]", m.group(0)) or SHOUT_CUES.search(text.lower()):
                        cands.append((len(m.group(0)), i, j, m.group(0).upper()))
    if not cands: return ""
    cands.sort(); return cands[0][3]
RUN_WORDS = ("run", "runs", "running", "ran", "flee", "flees", "fleeing", "fled", "chase", "chases", "chasing", "march", "marches", "marching", "charge", "charges", "charging", "walk", "walks", "walking", "walked")
FREE_WORDS = ("fly", "flies", "flying", "flew", "fall", "falls", "falling", "fell", "thrown", "throw", "throws", "slide", "slides", "sliding", "swim", "swims", "swimming", "ride", "rides", "riding", "rode")
RUN_RE = re.compile(rf"\b({'|'.join(RUN_WORDS)})\b", re.I)
FREE_RE = re.compile(rf"\b({'|'.join(FREE_WORDS)})\b", re.I)
STRIDE_ORDER_LINE = "Who runs or walks across a view for more than half a second gets a stride sheet, at most three such sheets in a film, the most seen beings first; crowds far away need none (smaller than a fifth of the height)."
STRIDE_EXAMPLE = {"stride": "<a stride sheet id>", "from": [0.1, 0.92], "to": [0.8, 0.92], "size": "whole", "pace": "run"}
STRIDE_COVER = {"run": 1.1, "walk": 0.55}
THING_EXAMPLE = {"thing": "<a field>", "path": "fall", "from": [0.5, 0.45], "to": [-0.3, 1.1], "size": 0.6, "to_size": 0.9, "turn": -40, "t0": 0.4, "t1": 1.6}


def _spot(v):
    """A place on or just outside the screen: [x, y] from -1 to 2."""
    return [float(v[0]), float(v[1])] if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and -1 <= x <= 2 for x in v) else None


def _eye_of(shot, secs):
    """Where a piece belongs when the planner did not say: the place looked at, else where the travelling thing or being arrives, else where the being stands."""
    look = _look_at_of(shot) if isinstance(shot, dict) else None
    if look: return [float(look[0]), float(look[1])], None
    for l in (shot or {}).get("layers") or []:
        if not isinstance(l, dict) or not any(k in l for k in ("thing", "alive", "face")): continue
        f = flight(l, secs) if ("thing" in l or _flies(l)) else None
        if f and 0 <= f[-1][1] <= 1 and 0 <= f[-1][2] <= 1: return f[-1][1:3], f[-1][0]
    for l in (shot or {}).get("layers") or []:
        if isinstance(l, dict) and ("alive" in l or "poses" in l):
            q = ATS.get(l.get("at"), [0, 0]) if isinstance(l.get("at"), str) else [0, 0]; return [.5 + q[0], .55 + q[1]], None
    return [.5, .5], None


def piece_full(l, shot):
    """A piece with every number its drawer needs: what the planner gave and is usable, the rest filled in by the shot itself. A bare {"piece": "lines"} was a crash in the drawing and a dull safe shot on the screen (28 Dec 2026: 21 of 48 views)."""
    n = l.get("piece"); secs = max(.2, float((shot or {}).get("secs") or 3)); (x, y), lands = _eye_of(shot, secs); _b = (shot or {}).get("t0"); base = float(_b) if isinstance(_b, (int, float)) and not isinstance(_b, bool) else 0.0
    hit = next((h["t"] - base for h in (shot or {}).get("hits") or [] if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) and not isinstance(h.get("t"), bool) and .05 <= h["t"] - base <= secs - .1), None)
    at0 = round(min(max(lands if lands and lands < secs - .15 else hit if hit is not None else .3 * secs, .04), max(.04, secs - .2)), 3); low = [x, min(.95, max(y, .8))]
    water = bool(re.search(r"\b(sea|ocean|waves?|water|river|lake|trough|surf)\b", " ".join(str(l.get(k) if k == "place" or not isinstance(l.get(k), dict) else l[k].get("to")) for l in (shot or {}).get("layers") or [] if isinstance(l, dict) for k in ("place", "change") if k in l), re.I))
    full = {"bolts": {"at": [x, y], "t0": at0, "t1": min(secs, at0 + .7), "n": 7, "r": [.05, .26], "sky": .25}, "dust": {"at": low, "t0": at0, "h": .6, "tones": [[150, 128, 78], [205, 196, 160], [244, 246, 236]] if water else [[84, 98, 116], [132, 150, 172], [186, 200, 216]]}, "embers": {"at": [x, 1.02], "t0": 0.0, "size": [.34, .5], "k": .55, "n": 150, "flame": 0},
            "hit": {"at": [x, y], "t0": at0}, "jag": {"at": [max(.02, x - .42), max(.02, y - .35)], "to": [min(.98, x + .4), min(.98, y + .33)], "t0": at0, "t1": min(secs, at0 + .25), "gone": max(at0 + .5, secs - .15)},
            "lines": {"at": [x, y], "t0": 0.0, "t1": secs}, "roar": {"path": [[min(.9, x + .1), max(.1, y - .12), .05], [1.08, max(.1, y - .05), .26]], "go": [[at0, 0], [min(secs, at0 + .45), 1]], "trench": 0, "spray": 0},
            "seam": {"path": [[max(.05, x - .25), min(.95, y + .3)], [x, y], [min(.95, x + .2), max(.05, y - .3)]], "k": [[at0, 0], [min(secs, at0 + .6), 1]]},
            "slash": {"at": [x, y], "r": .34, "a0": 205, "a1": 15, "t0": at0, "t1": min(secs, at0 + .16)}, "snow": {"t0": 0.0}, "swords": {"t0": at0}, "ground": {"at": low, "t0": at0, "light": low},
            "meteor": {"at": [x, .3]}, "sun": {"at": [x, .3], "r": .12, "t0": 0.0, "t1": secs}, "saw": {"path": [[.08, .45, .03], [x, y, .22]], "go": [[0.05, 0], [max(.35, at0), 1]]}}.get(n, {})
    got = {}
    for k, v in l.items():
        if k in ("piece", "cover") or v is None: continue
        if k in ("at", "light"):      # a place: a pair of shares, or one of our words; anything else is left out
            v = _spot(v) if isinstance(v, (list, tuple)) else [.5 + ATS[v][0], .5 + ATS[v][1]] if isinstance(v, str) and v in ATS else None
            if v is None: continue
        if k == "to" and not _spot(v): continue
        if k == "at" and n == "dust": v = [v[0], max(v[1], .82)]      # dust lies on the ground, never in the air
        if k in ("t0", "t1", "gone", "stop", "late") and (not isinstance(v, (int, float)) or isinstance(v, bool)): continue
        if k == "path" and not (isinstance(v, list) and len(v) >= 2 and all(isinstance(q, (list, tuple)) and len(q) >= 2 and all(isinstance(z, (int, float)) and not isinstance(z, bool) for z in q) for q in v)): continue
        if k == "path" and n in ("roar", "saw"): v = [list(q) if len(q) > 2 else [*q, .03 + .19 * i / max(1, len(v) - 1)] for i, q in enumerate(v)]
        got[k] = v
    out = {**full, **got}
    if n == "seam" and not (isinstance(out.get("k"), list) and len(out["k"]) >= 2 and all(isinstance(q, (list, tuple)) and len(q) == 2 for q in out["k"])): out["k"] = full["k"]
    if "t0" in out and "t1" in out and out["t1"] <= out["t0"]: out["t1"] = min(secs, out["t0"] + .3) if out["t0"] < secs - .1 else out["t0"] + .3
    if "gone" in out and out["gone"] <= out.get("t1", 0): out["gone"] = out["t1"] + .4
    return out


def _flies(l):
    """Does this standing being cross the picture itself: from and to, two different places?"""
    if isinstance(l, dict) and "face" in l and "alive" not in l and on() and _pb_fill(): return False      # RULES 69: a close-up is head and shoulders cut below: it never flies through the picture as a bust, it fills it; the camera moves
    a, b = _spot(l.get("from")), _spot(l.get("to"))
    return bool(a and b and abs(a[0] - b[0]) + abs(a[1] - b[1]) > .02)


def flight(l, secs):
    """The real way of a thing: [[t, x, y, how many pictures high, degrees], ...]; None = it stands still. A thing that was said to fall moved by a twelfth of the picture, bent like cloth (28 Dec 2026): now it travels, falls faster and faster, and keeps its shape."""
    w = l.get("path") if isinstance(l.get("path"), str) else "still"; a, b = _spot(l.get("from")), _spot(l.get("to"))
    if PATHS.get(w) is None and not (a and b): return None
    at = l.get("at", "centre"); at = _spot(at) if isinstance(at, (list, tuple)) else None
    if at is None: q = ATS.get(l.get("at", "centre"), [0, 0]) if isinstance(l.get("at", "centre"), str) else [0, 0]; at = [.5 + q[0], .5 + q[1]]
    num = lambda v, d: SIZES[v] if isinstance(v, str) and v in SIZES else float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and .02 <= v <= 4 else d
    s0 = num(l.get("size"), SIZES["small"]); s1 = num(l.get("to_size"), s0 * {"away": .22, "come": 2.4, "fall": 1.15}.get(w, 1.0))
    d0 = {"fall": [at[0] - .05, at[1] - .5 - s0 * .6], "rise": [at[0], at[1] + .5 + s0 * .6], "across": [-.05 - s0 * .5, at[1]], "come": [at[0] + .04, at[1] - .06]}.get(w, at)
    d1 = {"across": [1.05 + s1 * .5, at[1] - .03], "away": [at[0] + .14, at[1] - .14]}.get(w, at)
    a, b = a or d0, b or d1; secs = max(.1, float(secs or 0)); tt = lambda v, d: float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= secs else d
    t0, t1 = tt(l.get("t0"), 0.0), tt(l.get("t1"), secs); t1 = t1 if t1 > t0 + .08 else min(secs, t0 + .5) if t0 + .1 < secs else secs
    if t1 <= t0: t0 = 0.0
    turn = float(l["turn"]) if isinstance(l.get("turn"), (int, float)) and not isinstance(l.get("turn"), bool) and abs(l["turn"]) <= 1080 else 0.0
    ease = {"fall": lambda u: u * u, "come": lambda u: u ** 2.4, "rise": lambda u: 1 - (1 - u) ** 2, "away": lambda u: 1 - (1 - u) ** 1.6}.get(w, lambda u: u)
    out = []
    for i in range(9):
        u = i / 8; e = ease(u); out.append([round(t0 + (t1 - t0) * u, 3), round(a[0] + (b[0] - a[0]) * e, 4), round(a[1] + (b[1] - a[1]) * e, 4), round(s0 * (max(s1, .02) / s0) ** e, 4), round(turn * u, 2)])
    return out
CHANGE_WAYS = ("left", "right", "up", "burst")
CHANGE_EXAMPLE = {"change": {"from": "<the field as it is>", "to": "<the field changed>", "way": "left", "at": 1.0, "secs": 0.6}}
STRIDE_FPS_MIN, STRIDE_FPS_BASE, STRIDE_FPS_MAX = 8.0, 11.0, 14.0
RUNNER_FPS_MIN = 3.0      # D1: a runner made out of a slid picture
KNOWN = ("batman", "superman", "spider-man", "spiderman", "mickey mouse", "disney", "pixar", "marvel comics", "pokemon", "mario", "zelda", "fortnite", "minecraft",
         "harry " "potter", "star wars", "star trek", "anime style", "in the style of")
BLOOD = re.compile(r"\b(blood|bloody|bleeding|bleeds|wound|wounds|wounded|gore|gash)\b", re.I)
WRITING = re.compile(r"\b(written|writing|writes?|letters?|lettering|captions?|subtitles?|text|(?:road|street|shop|neon|name)[ -]?signs?|sign[ -]?(?:boards?|posts?)|signs? (?:saying|says|reading|that reads?|that says?|with (?:a |the )?(?:words?|name|letters?|writing))|label (?:saying|says)|words? (?:painted|carved|printed|scrawled|chalked)|words? on (?:a|an|the|his|her|its|their) (?:sign|wall|paper|page|banner|board|screen|door|flag|stone)|(?:a|the|film|chapter) titles?(?: over| across| on| card|$)|title card)\b", re.I)      # M15: real writing in the picture only, never "his first word", "says" or "shouts"
CLOSE = ("face", "close", "close-up", "closeup", "eyes")


def on():
    """Is the painted plan on (the cell PAINTED_ON)? Off, sheets and shots ask nothing and return nothing."""
    return bool(S("PAINTED_ON", bool))


_CARRIED = []      # while a film's sheets are asked: how many its own money carries (paintfilm), never more than the cell says


@contextlib.contextmanager
def carried(n):
    _CARRIED.append(max(1, int(n)))
    try: yield
    finally: _CARRIED.pop()


def _max():
    try: most = max(0, int(S("PAINT_SHEETS_MAX", int)))
    except Exception: most = 14
    return min(most, _CARRIED[-1]) if _CARRIED else most


NOT_OFFERED = {"ripple": "bolts", "roar": "bolts", **dict.fromkeys(("tremble", "fist", "man", "knee", "mouth", "giant", "city", "earth", "sea", "sun", "ground", "veil", "meteor", "ranks", "saw", "wave"))}      # 28 Dec 2026: bodies are painted, code moves air, water, dust, light; rings and a drum skin lie on a painting like a second film


def menu():
    """Every word a painted shot may use, one line each: cameras, sizes, places, paths, then every piece that exists with the first line of its own docstring - built from paintshot, poses and PIECES, never typed twice."""
    out = [f"camera {w}: {d}" for w, (d, _c) in CAMERAS.items()]
    out += [f"size {w}: size {v:g} of the picture width; a whole being of a figure sheet: {BODY_SAYS[w]}" for w, v in SIZES.items()]
    out += [f"at {w}: stands {w}" for w in ATS]
    out += [f"path {w}: {PATH_SAYS[w]}" for w in PATHS]
    out += ["layer place: the place without its figure, behind everything", "layer alive: a being that stands and lives (breath, blink, hair)",
            "layer poses: one being changes between painted poses of one figure sheet (2 to 4 fields) or neighbouring fields of one move sheet (4 to 6, each with its own time in when); \"at\" and \"size\" may be lists with one place [x, y] of the feet and one size for each pose, so it really moves from pose to pose",
            "a being that flies, falls, is thrown or is dragged: alive (or face) with from, to, size, to_size, turn, t0, t1 like a thing: it crosses the picture itself, never only the place behind it",
            "layer stride: a being runs or walks in a repeating four-picture stride " + json.dumps(STRIDE_EXAMPLE) + " (pace run or walk; from and to are the screen places of the feet)",
            "layer face: head and shoulders, speaking or still", "layer thing: one thing alone that really travels: its path word, or its own way with from and to (screen places of its middle, 0 to 1, outside = out of the picture), size and to_size (shares of the picture), turn (degrees), t0 and t1 (seconds of the shot); two halves that break apart are two such things "
            + json.dumps(THING_EXAMPLE),
            "layer change: one place turns into another, the first lives until at then a ragged front runs over it in secs (way left, right, up or burst); use it whenever a line says that something BECOMES something else in front of our eyes " + json.dumps(CHANGE_EXAMPLE),
            f"layer force: one force sheet id draws a force along path 2 to 5 points [x, y, size] (size is its height there), go [start, hit] seconds, end hit, stay or at us, say true or false; a shouted order gets a force layer, never piece roar, lines or ripple, and at most {_force_max()} force sheet in a film. Example: " + json.dumps(FORCE_EXAMPLE)]
    for n in sorted(set(PIECES) - set(NOT_OFFERED) - {"sky"}):      # flat drawn places (a sea, a city, a wall of water) stand on a painting like paper: seen side by side on 28 Dec 2026, the painter paints them
        doc = " ".join((PIECES[n].__doc__ or n).split())
        out.append(f"piece: {n} - {doc.split('.')[0] if doc else n}")
    return "\n".join(out)


# ------------------------------------------------------------------ the paper: a finished script, as lines or shots

def _paper_shots(paper):
    if isinstance(paper, dict):
        rows = paper.get("shots") or paper.get("lines") or paper.get("script") or []
    elif isinstance(paper, list): rows = paper
    else: rows = []
    out = []
    for i, r in enumerate(rows):
        if not isinstance(r, dict): continue
        s = dict(r); s.setdefault("n", i + 1); out.append(s)
    out.sort(key=lambda s: s.get("n") if isinstance(s.get("n"), int) else 0)
    return out


def _texts(shot):
    return " ".join(str(v) for k, v in shot.items() if k not in ("n", "secs") and isinstance(v, (str, int, float)))


def _speaker(shot):
    for k in ("who", "words", "speaker", "says"):
        v = shot.get(k)
        if isinstance(v, str) and v.strip(): return v.strip()
        if isinstance(v, list) and v and isinstance(v[0], str) and v[0].strip(): return v[0].strip()
    return ""


def _beings(shot):
    out = set()
    for k in ("who", "words", "speaker", "being", "beings", "cast", "people"):
        v = shot.get(k)
        for x in (v if isinstance(v, list) else [v]):
            if isinstance(x, str) and x.strip() and (k != "words" or len(x.split()) <= 3):
                out.add(x.strip().lower())
    sp = _speaker(shot)
    if sp: out.add(sp.lower())
    return out


def _word_in(name, text):
    return bool(name) and re.search(rf"\b{re.escape(str(name).lower())}\b", str(text).lower()) is not None


def _appearances(name, shots):
    name = str(name).lower()
    return sum(1 for s in shots if name in _beings(s) or _word_in(name, _texts(s)))


def _close_speakers(shots):
    out = set()
    for s in shots:
        vals = [str(s.get(k) or "").lower() for k in ("size", "view", "camera", "shot")]
        if s.get("close") is True or s.get("close_up") is True or any(v in CLOSE for v in vals):
            sp = _speaker(s)
            if sp: out.add(sp.lower())
    return out


def _forbidden(text):
    t = str(text or ""); out = []
    if BLOOD.search(t): out.append("blood or wounds are not drawn")
    if WRITING.search(t): out.append("writing in the picture is not asked")
    low = t.lower()
    if any(re.search(r"(?<![a-z0-9])" + re.escape(k) + r"s?(?![a-z0-9])", low) for k in KNOWN): out.append("a known film, comic, game or person is named")
    return out


def _wide_figure(sheet):
    """A figure sheet whose deeds are wide (flying, leaping, lying) may take the four wide fields of the grid."""
    return str((sheet or {}).get("kind") or "") == "figure" and str((sheet or {}).get("layout") or "") == "grid"


def _deeds_on():
    try: return bool(S("PAINT_DEEDS_ON", bool))
    except Exception: return True


def _ground(sheet):
    if sheet.get("kind") == "place": return "none"
    if sheet.get("kind") == "force": return "green"
    blob = " " + str(sheet.get("look") or "").lower() + " " + " ".join(str(f.get("text") or "").lower() for f in sheet.get("fields") or []) + " "
    return "magenta" if re.search(r"\bgreen\b", blob) else "green"


def sheet_faults(raw, paper, most=None):
    """What painter sheets as written break, each one plain mend sentence: shape, the layout of its kind, unique names, a field no shot of the script can use, a being in more than two shots with no figure sheet, close words with no faces sheet, a figure not in three-quarter front view, a being seen from behind in two shots or more with no back figure sheet, a move sheet not for a strike, climax or moment or more than PAINT_MOVES_MAX of them, forbidden field words, and more than PAINT_SHEETS_MAX sheets."""
    most = _max() if most is None else most; shots = _paper_shots(paper); F = []
    if not isinstance(raw, list) or not raw: return ["the sheets are no list, or none at all"]
    if len(raw) > most: F.append(f"{len(raw)} sheets, at most {most} sheets (PAINT_SHEETS_MAX)")
    moves = sum(1 for sh in raw if isinstance(sh, dict) and str(sh.get("kind") or "") == "move")
    if moves > _moves_max(): F.append(f"{moves} move sheets, at most {_moves_max()} move sheets (PAINT_MOVES_MAX)")
    strides = sum(1 for sh in raw if isinstance(sh, dict) and sh.get("stride") is True)
    if strides > 3: F.append(f"{strides} stride sheets, at most 3 stride sheets")
    forces = sum(1 for sh in raw if isinstance(sh, dict) and str(sh.get("kind") or "") == "force")
    if forces > _force_max(): F.append(f"{forces} force sheets, at most {_force_max()} force sheet in a film (PAINT_FORCE_MAX)")
    _, shout = _shouted_word(shots), any(_shout_order(r) for r in shots)
    if shout and forces == 0 and _force_max(): F.append("a shouted order needs a force sheet")
    blob = " ".join(_texts(s) for s in shots).lower(); tokens = set(re.findall(r"[a-z0-9]+", blob))
    ids, names, ofs = set(), set(), {}
    for sh in raw:
        if not isinstance(sh, dict): F.append("a sheet is no table"); continue
        sid, kind, of = str(sh.get("id") or "").strip(), str(sh.get("kind") or ""), str(sh.get("of") or "").strip()
        if not sid: F.append("a sheet has no id")
        elif sid in ids: F.append(f"sheet '{sid}' is there twice")
        ids.add(sid)
        if kind not in KINDS: F.append(f"sheet '{sid}': kind '{kind}' is not figure, faces, place, things, move or force")
        is_stride = kind == "move" and sh.get("stride") is True
        if "facing" in sh and str(sh.get("facing") or "") not in ("left", "right"): F.append(f"sheet '{sid}': facing '{sh.get('facing')}' is not left or right")
        if "pace" in sh and str(sh.get("pace") or "") not in STRIDE_COVER: F.append(f"sheet '{sid}': pace '{sh.get('pace')}' is not run or walk")
        want_layout = "grid" if is_stride or _wide_figure(sh) else LAYOUT_BY_KIND.get(kind)
        if want_layout and str(sh.get("layout") or "") and str(sh.get("layout")) != want_layout:
            F.append(f"sheet '{sid}': layout '{sh.get('layout')}' is not '{want_layout}' for kind {kind}")
        if not of: F.append(f"sheet '{sid}': of is empty")
        if not str(sh.get("look") or "").strip(): F.append(f"sheet '{sid}': look is empty")
        if cause_on() and "expects" in sh:
            msg = _expects_fault(sh.get("expects"), sid)
            if msg: F.append(msg)
            else: ofs.setdefault(of.lower(), set()).add(tuple(x.lower() for x in _expects_clean(sh.get("expects"))))
        if cause_on() and "power_look" in sh:
            for msg in _power_look_faults_obj(sh.get("power_look"), f"sheet '{sid}' power_look"): F.append(msg)
        fields = sh.get("fields"); want_n = 4 if is_stride else FIELDS_BY_KIND.get(kind, 4)
        if not isinstance(fields, list) or len(fields) != want_n:
            F.append(f"sheet '{sid}': fields are not {'six' if want_n == 6 else 'four'}"); fields = fields if isinstance(fields, list) else []
        if kind == "force" and len(fields) == 4:
            want_names = ["front", "body", "close", "word" if _shouted_word(shots) else "pieces"]
            got_names = [str(f.get("name") or "") if isinstance(f, dict) else "" for f in fields]
            if got_names != want_names:
                F.append(f"sheet '{sid}': force fields are not {', '.join(want_names)} in that order")
        ofs.setdefault(of.lower(), set()).add(kind)
        for f in fields:
            if not isinstance(f, dict): F.append(f"sheet '{sid}': a field is no table"); continue
            nm, tx = str(f.get("name") or "").strip(), str(f.get("text") or "").strip()
            if not nm: F.append(f"sheet '{sid}': a field has no name"); continue
            if nm.lower() in names: F.append(f"field '{nm}' is there twice")
            names.add(nm.lower())
            if not tx: F.append(f"field '{nm}': text is empty")
            for why in _forbidden(tx) if kind != "force" else (): F.append(f"field '{nm}': {why}")      # M15: a force sheet's texts are code's own (_norm_sheets writes them anyway)
            used = nm.lower() in blob or _word_in(of, blob) or any(len(w) >= 3 and w in tokens for w in re.findall(r"[a-z0-9]+", nm.lower()))
            if shots and kind != "force" and not used: F.append(f"field '{nm}' is used by no shot of the script: give it to a shot or take it out")
        all_text = " " + str(sh.get("look") or "") + " " + " ".join(str(f.get("text") or "") for f in fields if isinstance(f, dict)) + " "
        if kind == "figure" and not _is_back(sh) and FRONT_BAD.search(all_text):
            F.append(f"sheet '{sid}': a figure sheet is not seen from behind (that is the back sheet's)")
        if kind == "figure" and not _is_back(sh) and _deeds_on():
            texts = [str(f.get("text") or "") for f in fields if isinstance(f, dict)]
            if sum(1 for t in texts if POSE_RESTS.search(t)) > 1: F.append(f"sheet '{sid}': no catalogue poses: one field at most rests, every other field is one deed at its very peak, the body one bent line")
            if texts and sum(1 for t in texts if FIELD_CAMERA.search(t)) < min(3, len(texts)): F.append(f"sheet '{sid}': each field says where the camera stands: from low down, from above, from the side, or straight at us with the near hand huge")
        if kind == "figure" and _is_back(sh):
            low = re.sub(r"[_\-]+", " ", " ".join([all_text] + [str(f.get("name") or "") for f in fields if isinstance(f, dict)]).lower())
            for cue, words in (("standing", ("standing", "stands")), ("arm raised", ("arm raised", "raised arm", "arm up")), ("walking away", ("walking away", "walks away")), ("on one knee", ("one knee",))):
                if not any(w in low for w in words): F.append(f"sheet '{sid}': a back figure sheet shows standing, arm raised, walking away, on one knee: '{cue}' is missing")
        if kind == "move" and not is_stride:
            named_deed = any(_word_in(of, _texts(s)) or of.lower() in _beings(s) for s in shots if _deed(s))
            if shots and not named_deed:
                F.append(f"sheet '{sid}': a move sheet is only for a strike, climax or moment line that names '{of}'")
    if cause_on():
        nonord, told = {}, set()
        for sh in raw:
            if not isinstance(sh, dict): continue
            of = str(sh.get("of") or "").strip()
            key = of.lower()
            if _is_nonordinary(sh): nonord.setdefault(key, str(sh.get("id") or ""))
            if key in ofs and any(isinstance(x, tuple) for x in ofs.get(key, ())): told.add(key)
        for key, sid in sorted(nonord.items()):
            if key not in told:
                F.append(f"sheet '{sid}': '{key}' is not an ordinary being and needs expects, 4 to 6 features it always has")
            # RULES 56: two lists for one being ask nobody: read_sheets lays the first one on every sheet of it
    speakers = {b for s in shots for b in _beings(s)} | {str(s.get("who") or "").strip().lower() for s in shots if str(s.get("who") or "").strip()}
    behind_counts = {}
    for s in shots:
        named = set()
        for clause in re.split(r"[,.;]", _texts(s)):
            if not BEHIND.search(clause): continue
            here = {name for name in speakers if _word_in(name, clause)}
            named |= here or ({_speaker(s).lower()} if _speaker(s) else set())
        for name in named:
            if name: behind_counts[name] = behind_counts.get(name, 0) + 1
    backs = {str(sh.get("of") or "").strip().lower() for sh in raw if isinstance(sh, dict) and str(sh.get("kind") or "") == "figure" and _is_back(sh)}
    for name, cnt in sorted(behind_counts.items()):
        if cnt >= 2 and name not in backs:
            F.append(f"'{name}' is seen from behind in {cnt} shots and has no back figure sheet")
    for name in sorted(speakers):
        if _appearances(name, shots) > 2 and "figure" not in ofs.get(name, ()):
            F.append(f"'{name}' is in more than two shots and has no figure sheet")
    for name in sorted(_close_speakers(shots)):
        if "faces" not in ofs.get(name, ()):
            F.append(f"'{name}' speaks in close view and has no faces sheet")
    return F


def _kept_raw(raw):
    """Drop moment sheets beyond PAINT_MOMENTS_MAX (only sheets that keep moment: true after checking known beings)."""
    if not isinstance(raw, list): return raw
    known = {str(sh.get("of") or "").strip().lower() for sh in raw if isinstance(sh, dict) and str(sh.get("kind") or "") in ("figure", "faces") and str(sh.get("of") or "").strip()}
    cap = _moments_max(); seen = 0; out = []
    for sh in raw:
        if _is_moment(sh) and any(isinstance(b, str) and " ".join(b.split()).lower() in known for b in (sh.get("beings") if isinstance(sh.get("beings"), list) else [])):
            if seen >= cap: continue
            seen += 1
        out.append(sh)
    return out


def _norm_sheets(raw, paper=None, power_look=None):
    out = []; first_look = {}; first_expects = {}; raw_moments = []; word = _shouted_word(paper) if paper is not None else ""
    for sh in _kept_raw(raw):
        s = {"id": " ".join(str(sh.get("id") or "").split()), "kind": str(sh.get("kind") or ""), "of": " ".join(str(sh.get("of") or "").split()),
             "look": " ".join(str(sh.get("look") or "").split()),
             "fields": [{"name": " ".join(str(f.get("name") or "").split()), "text": " ".join(str(f.get("text") or "").split())} for f in sh.get("fields") or []]}
        s["layout"] = "grid" if ((s["kind"] == "move" and sh.get("stride") is True) or _wide_figure(sh)) else LAYOUT_BY_KIND.get(s["kind"], str(sh.get("layout") or "grid"))
        if sh.get("stride") is True: s["stride"] = True
        if str(sh.get("facing") or "") in ("left", "right"): s["facing"] = str(sh["facing"])
        if str(sh.get("pace") or "") in STRIDE_COVER: s["pace"] = str(sh["pace"])
        if s["kind"] == "force":
            old = s.get("fields") or []
            fourth = "word" if (word or (old and isinstance(old[-1], dict) and str(old[-1].get("name")) == "word")) else "pieces"
            roles = ("front", "body", "close", fourth)
            texts = {str(f.get("name") or ""): str(f.get("text") or "") for f in old if isinstance(f, dict)}
            s["fields"] = [{"name": roles[i], "text": _force_sentence(roles[i], word)} for i in range(4)]
            if word: s["word"] = word
        key = s["of"].lower()
        if key in first_look and first_look[key]: s["look"] = first_look[key]          # the same look sentence word for word on every sheet of one being: copied from the first
        elif key: first_look[key] = s["look"]
        if _expects_clean(sh.get("expects")) is not None:
            if key in first_expects and first_expects[key]: s["expects"] = list(first_expects[key])
            elif key: first_expects[key] = list(_expects_clean(sh.get("expects")))
        elif key in first_expects and first_expects[key]: s["expects"] = list(first_expects[key])
        pl = _power_look_shape(sh.get("power_look")) or _power_look_shape(power_look)
        if pl: s["power_look"] = dict(pl)
        if _power_look_shape(sh.get("foe_power_look")): s["foe_power_look"] = dict(_power_look_shape(sh.get("foe_power_look")))
        if isinstance(sh.get("light"), str) and sh.get("light").strip(): s["light"] = " ".join(sh["light"].split())
        if sh.get("back") is True: s["back"] = True
        for flag in ("ordinary", "nonordinary", "non_ordinary"):
            if isinstance(sh.get(flag), bool): s[flag] = sh[flag]
        s["ground"] = _ground(s)
        if _is_moment(sh): raw_moments.append((s, sh.get("beings")))
        out.append(s)
    for s in out:
        key = s["of"].lower()
        if key in first_expects and first_expects[key] and not s.get("expects"):
            s["expects"] = list(first_expects[key])
    being_looks = {}
    for s in out:
        if s["kind"] in ("figure", "faces") and s["of"]:
            being_looks.setdefault(s["of"].lower(), s["look"] + (". Always on this being: " + "; ".join(s["expects"]) if cause_on() and s.get("expects") else ""))
    for s, raw_b in raw_moments:
        kept_b, seen_b = [], set()
        for b in (raw_b if isinstance(raw_b, list) else []):
            if not isinstance(b, str): continue
            nm = " ".join(b.split()); key = nm.lower()
            if key in being_looks and key not in seen_b:
                seen_b.add(key); kept_b.append(nm)
                if len(kept_b) >= 3: break
        if kept_b:
            s["moment"] = True
            s["beings"] = kept_b
            s["looks"] = {nm: being_looks[nm.lower()] for nm in kept_b if being_looks[nm.lower()]}
    return out


def _answer_faults(raw, paper, top_look=None, foe_look=None):
    """What one answer's sheets break: the sheet laws and the power laws of its own (a fault of the script's own power_look is not the planner's)."""
    F = sheet_faults(raw, paper)
    from whatifs import eyelaws as EY
    F += EY.sheet_faults(raw)      # D2: the laws of the eye on a sheet
    if not cause_on(): return F
    own = _power_faults(paper=paper)
    F += [m for m in _power_faults(sheets_list=raw, paper=paper) if m not in own]
    if top_look and foe_look and _colour_key(top_look["colour"]) == _colour_key(foe_look["colour"]):
        F.append("foe_power_look: the foe's colour must contrast with the film's power_look colour")
    return F


def _read_sheets(d, paper, last=False, state=None):
    """M15: the form of an answer is put right by code. The first try hears what is still wrong and is asked for those sheets alone (kept in state);
    after the second a wrong sheet is made plain or dropped. Only an answer with no sheet at all is refused, and only on the first try."""
    from whatifs import paintform as PF
    rows = _paper_shots(paper); state = {} if state is None else state
    from whatifs import eyelaws as EY
    d = PF.bools(d); raw = PF.sheet_list(d)
    if not raw and not last: raise ValueError("the sheets are no list, or none at all")
    top_look, foe_look = (PF.look_table(d.get(k)) if isinstance(d, dict) else None for k in ("power_look", "foe_power_look"))
    fit = lambda sheets: PF.unique_names(PF.form_sheets(sheets, rows))
    raw = PF.form_sheets(_kept_raw(raw), rows)
    if "raw" in state:
        raw = PF.merge(state["raw"], raw, state["faults"]); top_look = state["top"] or top_look; foe_look = state["foe"] or foe_look
    raw = fit(raw)
    F = _answer_faults(raw, paper, top_look, foe_look)
    if F and not last:
        state.update(raw=raw, faults=F, top=top_look, foe=foe_look)
        of_field = {f["name"]: s["id"] for s in raw for f in s["fields"]}
        told = [f"sheet '{of_field[m.group(1)]}', {f}" if (m := re.match(r"field '(.*?)':", f)) and m.group(1) in of_field else f for f in F]
        e = ValueError("give back ONLY the sheets named here, each whole (and any that is missing); the others are kept: " + "; ".join(told))
        e.again = "\n\nTHE SHEETS NAMED, as you gave them. Change in each only what is named above; every other word of it stays:\n" + json.dumps([s for s in raw if f"sheet '{s['id']}'" in str(e)])      # RULES 53: a mend without the thing to mend is a new guess
        raise e
    if F:
        raw = PF.capped(fit(PF.settle(raw, rows, [f for f in F if EY.MARK not in f])), rows)      # an eye colour is put right by hold_look: the field keeps its deed
        if foe_look and any("foe" in f for f in F): foe_look = None
        log("painter sheets: taken with a note: " + "; ".join(F)[:300], "WARN")
    if not raw: raw = PF.plain_list(rows)
    sheets_out = EY.hold_look(_norm_sheets(PF.capped(PF.unique_names(PF.with_hero(raw, rows)), rows), paper, top_look))
    if cause_on() and foe_look:
        for s in sheets_out: s["foe_power_look"] = dict(foe_look)
    return sheets_out


def film_power_look(sheets_list=None, paper=None, script=None):
    for src in (sheets_list or (), paper, script):
        if isinstance(src, dict) and _power_look_shape(src.get("power_look")): return _power_look_shape(src.get("power_look"))
        if isinstance(src, (list, tuple)):
            for s in src:
                if isinstance(s, dict) and _power_look_shape(s.get("power_look")): return _power_look_shape(s.get("power_look"))
    return None


def _sheet_reader(paper, state=None):
    """The reading for ask_read: the first reply hears every fault, the second is taken whatever it still breaks (M15: made plain by code)."""
    seen = [0]; state = {} if state is None else state
    def read(d):
        seen[0] += 1; return _read_sheets(d, paper, last=seen[0] > 1, state=state)
    read.counts = True; return read


def _master_guides(names):
    try:
        from whatifs import masters as MA
        if not MA.on(): return []
        return [MA.book(n) for n in names if MA.book(n)]
    except Exception:
        return []


def _master_notes(notes):
    kind = str((notes or {}).get("kind") or "") if isinstance(notes, dict) else ""      # who the film is for and what scenes its kind asks for (tellkind.py)
    try:
        from whatifs import masters as MA
        return "\n".join(x for x in (kind, MA.notes_text(notes)) if x)
    except Exception:
        return kind


def sheets_system(notes=None, power_look=None, power=False, rows=None):
    mm = _moments_max()
    moment_kind = (f"place with moment true = FOUR WHOLE MOMENTS of the script in a 2 by 2 grid, each painted as one finished film picture: the beings stand IN the place and in its light, shoes on its ground, hands in its water, shadows and reflections true. Only for the strongest instants of a crowd or a giant: the deed of the first seconds, the strike, the climax, a being that touches, rides, holds or faces something huge. Each field says who does what at its very peak, where the camera is, and what lies between the being and the viewer. beings = who is in them. At most {mm} such sheets; " if mm > 0 else "")
    moment_shape = ('"moment": "true only on a moment place sheet", "beings": ["up to three being names on a moment sheet"], ' if mm > 0 else "")
    kinds = ("figure = ONE being, whole body, four tall fields in a row side by side (layout row), same being, same size of head, flat ground, nothing crossing its field, the figure fills nine tenths of the height (a being that flies, leaps, swims or lies: layout grid, four wide fields two by two, the figure fills nine tenths of the width). NO CATALOGUE POSES: one field at most rests, and even that one stands with weight and will; every other field is ONE DEED OF THIS SCRIPT AT ITS VERY PEAK, the instant of the hit, the leap, the shout, the fall: say where the weight is, what each arm and leg does far from the body, how the body bends, what hair and clothes do, what eyes and mouth do. Each field says its camera, and they differ: from low down, from the side, from above, or straight at us with the near hand or foot huge; "
             "faces = ONE being, four film close-ups in a 2 by 2 grid (layout grid), head and shoulders filling the whole field: still, speaking (mouth open), and two feelings the script needs, each at its strongest, the whole face taking part, each from another camera (straight on, three quarters, from below, from above); "
             "place = ONE place four times in a 2 by 2 grid (layout grid: as it is, changed by the story, from below, from far), nobody in it, no ground; a place that changes has its two states as neighbouring fields of ONE sheet: the same view, every house on the same spot; "
             + moment_kind +
             "things = four single things in a 2 by 2 grid (layout grid), each alone on flat ground; "
             "move = ONE movement of ONE being in six pictures in a 3 by 2 grid (layout six, three above, three below): begins, a third, two thirds, just before the end, the end, after; at most "
              f"{_moves_max()} move sheets in all (PAINT_MOVES_MAX), only for a line the script marks strike, climax or moment; "
              "move with stride true = ONE stride of ONE being in four moments in a 2 by 2 grid (layout grid): front heel touching the ground, low over the bent front leg, pushing off with the other knee high, both feet in the air, all facing the same way (facing left or right), same size. "
             "force = ONE unseen force four times in a 2 by 2 grid (layout grid), always these four fields in this order: "
             f"1 front: \"{FORCE_FRONT}\"; 2 body: \"{FORCE_BODY}\"; 3 close: \"{FORCE_CLOSE}\"; "
             f"4 word: \"{FORCE_WORD.format(word='<THE SHOUTED WORD>')}\" (the shortest shouted order in the script, 1 to 6 letters, capitals), or, when the script has no shouted order, pieces: \"{FORCE_PIECES}\". "
             f"The matter and colours come from the sheet's look; on one flat pure green ground; at most {_force_max()} force sheet in a film (PAINT_FORCE_MAX); a shouted order line gets a force layer, never piece roar, lines or ripple. "
             "A being seen from behind in two shots or more gets a second figure sheet in a row (layout row) whose id says back and whose four fields are standing, arm raised, walking away, on one knee, seen from behind. "
              "A back sheet keeps its own four poses. The look sentence says age, he or she (when the script does not say it, decide it once), build, hair, skin, each piece of clothing with its colour, and the one thing by which everybody knows this being at the size of a stamp; a being named after a force of nature IS made of it. It must be word for word the same on every sheet of one being, so exactly that it is the same in every sheet. "
              f"{STRIDE_ORDER_LINE} "
             + CROWD_SHEETS_ORDER + TWICE_SHEETS_ORDER +
             "No field text may hold words of blood or wounds, name a known film, comic, game or person, or ask for writing in the picture.")
    if cause_on():
        kinds += (" Every being of a figure or faces sheet, man or god, carries expects: 4 to 6 features it always has, that a stranger looks for in every picture of it (hair or a bald head, beard, build, each big piece of clothing with its colour, the one thing it is known by), the same list on every sheet of that being, in the sheet order. "
                  "A spoken-word power is loud lettering drawn by code, never painted text in a sheet.")
        if power or power_look is not None:
            kinds += ("The film has one power_look table {\"what\": \"the power in words\", \"colour\": \"its colour\", \"sheet\": \"where its look is painted\"}: it is the same table at every use, and a foe's colour contrasts with it. "
                      "The things that fly (a word, a wave of light, a stone, a shadow) are fields of their sheets: paint each of them as its own field.")
    kinds += (f" Sheets that pass at once: at most {_max()} sheets (PAINT_SHEETS_MAX); every sheet id and field name stands once in the whole list; each field is one a shot uses; whoever is in more than two shots "
              "has a figure sheet and whoever speaks close has a faces sheet.")
    shape = ('{"sheets": [{"id": "a short id", "kind": "figure|faces|place|things|move|force", "layout": "row|grid|six", "stride": "true only on a stride move sheet", "facing": "left or right on a stride sheet", "pace": "run or walk on a stride sheet", ' + moment_shape + '"of": "the being or place name", '
             '"ground": "green|magenta|none", "look": "one sentence", "light": "optional light by side and colour", "fields": [{"name": "a field name", "text": "what this field shows"}]}]}')
    if cause_on() and (power or power_look is not None):
        shape = ('{"power_look": {"what": "the power in words", "colour": "its colour", "sheet": "the sheet where its look is painted"}, "sheets": [{"id": "a short id", "kind": "figure|faces|place|things|move|force", "layout": "row|grid|six", "stride": "true only on a stride move sheet", "facing": "left or right on a stride sheet", "pace": "run or walk on a stride sheet", ' + moment_shape + '"of": "the being or place name", '
                 '"ground": "green|magenta|none", "look": "one sentence", "light": "optional light by side and colour", "expects": ["4 to 6 features this being always has"], "fields": [{"name": "a field name", "text": "what this field shows"}]}]}')
    from whatifs import paintform as PF
    kinds += PF.sheet_laws(cause_on(), power or power_look is not None) + ("" if rows is None else " " + PF.moves_order(rows))
    from whatifs import eyelaws as EY
    kinds += " " + EY.SHEET_WORDS
    nt = _master_notes(notes)
    return CW._prompt(f"STEP: THE PAINTER'S LIST. One picture is a sheet, in the layout of its kind. At most {_max()} sheets.\n{kinds}", nt, f"Answer ONLY with this JSON:\n{shape}", CW.ONLY_JSON)


def _room_tokens(role, system, prompt, max_tokens, room):
    """The largest max_tokens at or under max_tokens whose most cost fits room, or None where CW.MIN_TOKENS cannot fit."""
    if room <= 0: return None
    try:
        tk = min(int(max_tokens), CW.sized(role, max(0.0, float(room) - float(CW.price(role, (0, CW.think(role))))), system, prompt))
    except Exception:
        return None
    while tk >= CW.MIN_TOKENS and CW.most(role, system, prompt, tk) > float(room) + 1e-6:
        tk -= 1
    return tk if tk >= CW.MIN_TOKENS else None


def shots_inr():
    """What sizes the answer about a part's scenes: with facts and acts (acting.on) a scene's answer is a good third longer, and one that is cut off would be paid twice."""
    from whatifs import acting as AC
    return SHOTS_INR + (3 if AC.on() else 0)


class _PaintPurse:
    """The film's money stop for a step comicwrite's price table does not hold (stagewrite._Small's way): sized at its rupees, refused before the ask when the film's stop has no room."""
    def __init__(self, purse, order=None):
        """order = how a shot ask of Claude's may go by the half-price road (comicfilm.flow_order); None = directly, as ever."""
        self.p = purse; self.film = getattr(purse, "film", None); self.ep = getattr(purse, "ep", ""); self.answered = self.cut = False
        self.order, self.n, self.direct, self.road = order, 0, False, None      # n = the ask; direct = one of its asks went at the full price, so the next does too; road = the order of the one ask that is out now
    def door(self, ask):
        """`ask`, or the order _call made of this one ask in its place."""
        return lambda *a, **k: self.road(ask, *a, **k) if self.road else ask(*a, **k)
    def slot(self, role, n): return f"{self.order['slot']}|{role}|{n}"
    def spoiled(self, role):
        """Both answers came and neither could be read: their orders are not read a second time."""
        from whatifs import models as M
        for n in range(self.n if self.order else 0): M.later_dead(self.slot(role, n))
    def _half(self, role):
        """(the slot of this ask's order or "", is that order out or answered). Only Claude's asks; one already paid at the full price, or whose order brought nothing, goes directly."""
        if not self.order or CW.answers(role)[0] != "c": return "", ""
        from whatifs import models as M
        slot = self.slot(role, self.n); self.n += 1; state = M.later_state(slot)
        if state in M.LATER_LIVE: return slot, state
        if self.order["may"] and not self.direct and state != "dead": return slot, ""
        self.direct = True; return "", ""
    def call(self, ask, step, system, prompt, role=None):
        """M15: answered = the service gave a reply. A reply cut at the token limit is a reply that cannot be read: it is asked once more, shorter."""
        if self.cut: prompt += "\nYour last answer was cut off: answer shorter, only the JSON, no remarks."
        try: r = self._call(ask, step, system, prompt, role)
        except CW.Held as e:
            if "cut off at the token limit" not in str(e): raise
            self.answered = self.cut = True
            return ""
        if r is not None: self.answered = True
        return r
    def _call(self, ask, step, system, prompt, role=None):
        p = self.p; role = role or PAINT_ROLE
        from whatifs import tellkind as TK
        system = TK.for_step(system, step, self.film, prompt)      # the one viewer with his age, before the price is reckoned
        whole = float(getattr(p, "all_usual", 0.0) or 0.0)      # everything still to come at its usual price, this ask included, stands under the stop too
        slot, out = self._half(role) if step == SHOTS_STEP else ("", "")      # an order that is out stands on the books already: reading it asks for no room
        if whole and not out:
            paid = float(p.spent(p.ep) or 0); top = float(getattr(p, "stop", float("inf")) or float("inf"))
            if paid + whole > top: raise CW.Held(f"money: Rs {paid:.0f} spent + Rs {whole:.0f} still to come at usual is over Rs {top:.0f} ({step})")
        if step == SHEETS_STEP and CW.LATER is not None and getattr(p, "at", None):      # L357: the sheets may be ordered at half price (the shots run in parts, each after the one before: asked direct)
            if getattr(p, "_paint_at", None) is not p.at: p._paint_at, p.n = p.at, 0
            else: p.n += 1
            return p.call(ask, step, system, prompt, role)
        amount = SHEETS_INR if step == SHEETS_STEP else shots_inr()
        mt = CW.sized(PAINT_ROLE, amount, system, prompt); share = CW.batch_disc() if slot else 1.0; mark = CW.shared_most_inr(role, system, step); need = CW.most(role, system, prompt, mt) * share + mark      # the answer's room is the same whoever is asked (scenedirector); the dearer mind's price is in `need`
        spent = getattr(p, "spent", None); had = float(spent(p.ep) or 0) if callable(spent) else 0.0
        keep, stop = float(getattr(p, "keep", 0.0) or 0), float(getattr(p, "stop", float("inf")) or float("inf"))
        usual = getattr(p, "usual_gate", None); gate = min(need, float(usual(step))) if usual else need      # a film told twice: its painted sheets and shots are gated at their usual price, never refused for their worst (comicfilm.second_telling)
        if had + gate + keep > stop and not out:
            small = _room_tokens(role, system, prompt, mt, stop - had - keep) if role == PAINT_ROLE else None      # the strong director is never cut small: the second reader takes over
            if small is None: raise CW.Held(f"money: Rs {had:.0f} spent + Rs {need:.0f} at most for {step} + Rs {keep:.0f} kept is over Rs {stop:.0f}")
            mt = small; need = CW.most(role, system, prompt, mt) * share + mark
        try: p.usual += CW.price(role, (CW._in(system, prompt), mt)) * share; p.top += need
        except Exception: pass
        from whatifs import models as M
        was = M.ROOM_GATE; M.ROOM_GATE = lambda out: had + need + CW.price(role, (CW._in(system, prompt), int(out))) + keep <= stop      # a cut answer gets more room only inside the film's stop
        if slot: self.road = self._order(slot, out, spent, keep, stop, float(usual(step)) if usual else None)
        try: return ask(role, prompt, system=system, max_tokens=mt, episode=self.ep, step=step)
        finally: M.ROOM_GATE = was; self.road = None

    def _order(self, slot, out, spent, keep, stop, usual):
        """One ask of Claude's as an order at half price (models.ask_batch later=True): the same words, mind, thinking and room; its answer is read at a later visit. Not answered by the seller, or somebody waits: directly, and the film's stop is asked again at the full price."""
        from whatifs import models as M
        o = self.order
        def road(ask, role, prompt, system="", max_tokens=0, **k):
            need, had = CW.most(role, system, prompt, max_tokens), lambda: float(spent(self.ep) or 0) if callable(spent) else 0.0; price = lambda n: CW.price(role, (CW._in(system, prompt), int(n)))
            def full():
                self.direct = True; paid = had()
                if paid + (min(need, usual) if usual else need) + keep > stop: raise CW.Held(f"money: Rs {paid:.0f} spent + Rs {need:.0f} at most for its scenes + Rs {keep:.0f} kept is over Rs {stop:.0f}")
                was, M.ROOM_GATE = M.ROOM_GATE, lambda n: paid + need + price(n) + keep <= stop
                try: return ask(role, prompt, system=system, max_tokens=max_tokens, **k)
                finally: M.ROOM_GATE = was
            was, M.ROOM_GATE = M.ROOM_GATE, lambda n: had() + price(n) * CW.batch_disc() + keep <= stop
            try: got = M.ask_batch(role, system, prompt, want_json=True, max_tokens=max_tokens, episode=self.ep, temperature=1.0 if role == "story_writer" else 0.2, later=True, may_order=o["may"], fake_key=f"comic_{SHOTS_STEP}", slot=slot, full=full, urgent=not o["may"], max_wait_min=o["wait"]())
            except M.BatchLater as x:
                if not x.gone: raise
                M.later_dead(slot); return full()      # the seller keeps its answer no more: without one there is no film
            finally: M.ROOM_GATE = was
            if out == "done": M.forget_call()      # read a second time: what it cost is counted already (scenedirector.counting)
            return got
        return road


def _purse(purse):
    return purse if purse is not None else CW.Purse("", spent=lambda ep: 0, keep=0, stop=float("inf"))


def sheets(paper, purse=None, ask=None, book=None, notes=None, power=False):
    """The painter sheets of a finished script (paper: shots or lines, each with its words, who speaks and its place), asked once of the shot writer's model under the film's purse and stop, and once more when a sheet breaks a law. Off (PAINTED_ON FALSE): nothing is asked and the list is empty."""
    if not on(): return []
    rows = _paper_shots(paper); purse = _purse(purse); ask = ask or CW._door
    system, prompt = sheets_system(notes, power_look=film_power_look(None, paper), power=power, rows=rows) + DIR.planner_note(rows), "THE SCRIPT SHOTS\n" + json.dumps(rows)
    def make():
        state, money = {}, _PaintPurse(purse)
        try: return CW.ask_read(money, ask, SHEETS_STEP, system, prompt, _sheet_reader(rows, state))
        except (CW.Held, CW.Away) as e:
            if "raw" not in state and (not money.answered or isinstance(e, CW.Away) or str(e).startswith("money:")): raise      # money, or a service that does not answer: the film waits
            log(f"painter sheets: the second try brought nothing ({scrub(e)[:140]}): what is there is put right by code", "WARN")
            return [dict(s, by_code=True) for s in _read_sheets({"sheets": []}, rows, last=True, state=state)]      # K37: the film's record says it
    return book.get(SHEETS_STEP, purse, make) if book else make()


# ------------------------------------------------------------------ the shots

def _field_maps(sheets_list):
    by, kind, sheet_of = {}, {}, {}
    for s in sheets_list or []:
        for f in s.get("fields") or []:
            by[f["name"]] = s; kind[f["name"]] = s.get("kind"); sheet_of[f["name"]] = str(s.get("of") or "").lower()
    return by, kind, sheet_of


def _layer_fields(layer):
    out = []
    for k in ("place", "alive", "face", "thing"):
        if isinstance(layer.get(k), str): out.append(layer[k])
    if isinstance(layer.get("carries"), str): out.append(layer["carries"])
    if isinstance(layer.get("poses"), list): out += [x for x in layer["poses"] if isinstance(x, str)]
    if isinstance(layer.get("change"), dict):
        for k in ("from", "to"):
            if isinstance(layer["change"].get(k), str): out.append(layer["change"][k])
    return out


def _is_order(shot):
    words = re.findall(r"[a-z]+", " ".join(str(shot.get(k) or "") for k in ("say", "text", "line", "seen")).lower())
    return any(w in ORDER_VERBS for w in words[:3])


def _hero(rows):
    sp = [_speaker(s).lower() for s in rows if _speaker(s)]
    if not sp: return ""
    top = Counter(sp).most_common()
    best = max(n for _w, n in top); return next(w for w, n in top if n == best)


def _order_ns(rows):
    hero = _hero(rows)
    return {s["n"] for s in rows if hero and _speaker(s).lower() == hero and _is_order(s)}


def _main(shot):
    for l in shot.get("layers") or []:
        for k in ("alive", "face", "thing", "stride"):
            if isinstance(l.get(k), str): return l[k]
        if isinstance(l.get("poses"), list) and l["poses"]: return l["poses"][0]
    for l in shot.get("layers") or []:
        if isinstance(l.get("place"), str): return l["place"]
        if isinstance(l.get("change"), dict) and isinstance(l["change"].get("from"), str): return l["change"]["from"]
        if isinstance(l.get("piece"), str): return l["piece"]
    return None


def _size_of(shot):
    if shot.get("size") is not None: return shot["size"]
    for l in shot.get("layers") or []:
        if "alive" in l and l.get("size") is not None: return l["size"]
        if "poses" in l and l.get("size") is not None: return l["size"]
        if "stride" in l and l.get("size") is not None: return l["size"]
    return None


def _holds(*ds):
    out = {}
    for d in ds:
        if not isinstance(d, dict): continue
        if "held" in d: out["held"] = d["held"]
        if "tremble" in d:
            out["tremble"] = d["tremble"]
            out.setdefault("held", d["tremble"])
    return out


def _tremble(shot):
    vals = []
    for d in (shot, *(shot.get("layers") or [])):
        if isinstance(d, dict): vals += [d.get("held"), d.get("tremble")]
    nums = [float(v) for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return max(nums) if nums else 0.0


def _acts(shot, mfields=None):
    for l in shot.get("layers") or []:
        if "poses" in l or "stride" in l or "change" in l: return True
        if "carries" in l: return True
        if "piece" in l: return True
        if "force" in l: return True
        if "thing" in l and (l.get("path") not in (None, "still") or l.get("to")): return True
        if ("alive" in l or "face" in l) and _flies(l): return True
        if mfields and isinstance(l.get("place"), str) and l["place"] in mfields: return True
    return False


def _pose_maps(sheets_list):
    sheet_by, index_of = {}, {}
    for s in sheets_list or []:
        for i, f in enumerate(s.get("fields") or []):
            sheet_by[f["name"]] = s; index_of[f["name"]] = i
    return sheet_by, index_of


def views_of(shot):
    """The views of a shot: its cuts when it holds cuts, else the shot itself as its one view."""
    cuts = (shot or {}).get("cuts")
    return list(cuts) if isinstance(cuts, list) and cuts else [shot]


def _poses_faults(layer, n, sheet_by, index_of, view_secs):
    ps = layer.get("poses"); F = []
    if not isinstance(ps, list) or not ps or any(not isinstance(x, str) for x in ps):
        return [f"shot {n}: poses must be fields of one figure or move sheet"]
    if len(ps) > 8: return [f"shot {n}: poses are {len(ps)} pictures, at most eight pictures"]
    sheets = {id(sheet_by[x]) for x in ps if x in sheet_by}
    if len(sheets) != 1: return [f"shot {n}: poses must be fields of ONE figure or move sheet"]
    kind = sheet_by[ps[0]].get("kind") if ps[0] in sheet_by else None
    if kind == "move":
        if not 4 <= len(ps) <= 6: F.append(f"shot {n}: poses from a move sheet must be 4 to 6 fields of one move sheet")
        idxs = [index_of.get(x) for x in ps]
        if any(a is None or b is None or b - a != 1 for a, b in zip(idxs, idxs[1:])):
            F.append(f"shot {n}: poses from a move sheet must be neighbouring fields in order (smear and arc only between neighbours)")
        when = layer.get("when")
        if not isinstance(when, list) or len(when) != len(ps) or any(not isinstance(w, (int, float)) or isinstance(w, bool) for w in when) or when[0] < 0 or any(b <= a for a, b in zip(when, when[1:])):
            F.append(f"shot {n}: poses from a move sheet each need their own time in when, in order")
        else:
            at = layer.get("at"); travelling = layer.get("travel") is True or (isinstance(at, list) and len({str(a) for a in at}) > 1)
            span = float(when[-1]) - float(when[0])
            if travelling and not 2 <= span <= 4: F.append(f"shot {n}: a travelling move is {span:g} s of film, 2 to 4 s (held ones may be long)")
            if isinstance(view_secs, (int, float)) and float(when[-1]) > float(view_secs) + 1e-9:
                F.append(f"shot {n}: a pose lands at {float(when[-1]):g} s, after the view ends")
    elif kind == "figure":
        if not 2 <= len(ps) <= 4: F.append(f"shot {n}: poses must be 2 to 4 fields of one figure sheet")
    elif cause_on() and kind == "things" and 2 <= len(ps) <= 4:
        pass
    else:
        F.append(f"shot {n}: poses must be 2 to 4 fields of one figure sheet, or 4 to 6 neighbouring fields of one move sheet")
    return F


def _run_hit(text):
    return bool(RUN_RE.search(str(text or "")))


def _pace_of(text):
    t = str(text or "").lower()
    fast = ("run", "ran", "flee", "fled", "chase", "march", "charge")
    return "run" if any(re.search(rf"\b{w}", t) for w in fast) else "walk" if _run_hit(t) else "run"


def _stride_sheet(sheets_list, sid=None, being=None):
    for s in sheets_list or []:
        if not isinstance(s, dict) or s.get("kind") != "move" or s.get("stride") is not True: continue
        if sid is not None and str(s.get("id") or "") != str(sid): continue
        if being is not None and str(s.get("of") or "").strip().lower() != str(being).strip().lower(): continue
        return s
    return None


def _facing_of(sheet, layer=None):
    for src in (layer or {}, sheet or {}):
        if isinstance(src, dict) and str(src.get("facing") or "") in ("left", "right"): return str(src["facing"])
    blob = " ".join([str((sheet or {}).get("look") or "")] + [str(f.get("text") or "") for f in (sheet or {}).get("fields") or [] if isinstance(f, dict)])
    m = re.search(r"fac(?:ing|es)\s+(?:to\s+)?(?:the\s+)?(left|right)\b", blob, re.I)
    return m.group(1).lower() if m else "right"


def _trajectory(layer):
    frm, to = _point(layer.get("from")), _point(layer.get("to"))
    if frm and to: return [frm, to]
    if isinstance(layer.get("path"), list):
        out = []
        for x in layer["path"]:
            p = _point(x)
            if p: out.append(p)
            elif isinstance(x, (list, tuple)) and len(x) >= 3 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in x[:3]): out.append([float(x[1]), float(x[2])])
        if len(out) >= 2: return out
    at = layer.get("at")
    if _point(at) and to: return [list(at), to]
    if _point(at): return [list(at)]
    if isinstance(at, list):
        out = []
        for x in at:
            p = _point(x)
            if p: out.append(p)
            elif isinstance(x, str): out.append(_to_xy(x))
        return out
    return []


def _whole_for(size, poses=False):
    if size is None: return True
    if isinstance(size, list): return all(_whole_for(x, poses) for x in size) if size else True
    if isinstance(size, str): return size in ("whole", "large")
    if isinstance(size, (int, float)) and not isinstance(size, bool): return float(size) >= (0.55 if poses else 0.9)
    return False


def _copies(layers):
    """In how many layers of one view each painted picture stands (a stride sheet is one figure; poses over time are one layer)."""
    return Counter(f for l in layers if isinstance(l, dict) for f in sorted(set(_layer_fields(l)) | ({l["stride"]} if isinstance(l.get("stride"), str) else set())))


def _act_told(of, seen, field_text):
    """"in the air", "running" or None, as the script's picture words or the painted field say it of this being (hair or snow that flies is not the being)."""
    name = rf"(?:the\s+)?{re.escape(of)}" if of else r"(?!x)x"
    start = rf"(?:^|[,.;:])\s*(?:{name}|he|she|they|you)\s+(?:(?:is|are)\s+)?(?:\w+ly\s+)?"
    bare = r"(?:^|[,.;:])\s*(?:\w+ly\s+)?"      # no subject written: "falling snow" and "running water" are not the being
    goes = r"(?=\s*(?:$|[,.;:]|(?:\w+ly|over|above|past|through|across|into|off|from|down|up|toward|towards|away|in|out|after|along|around|between|to|at|on|with|by)\b))"
    named = rf"\b{name}\s+(?:(?:is|are)\s+|(?:\w+\s+){{0,3}}and\s+)?(?:\w+ly\s+)?"      # "hero flies", "hero takes off and flies"
    for act, words in (("in the air", _AIR_ACTS), ("running", _RUN_ACTS), ("walking", _WALK_ACTS)):
        pat = rf"(?:{start}|{named}){words}\b|{bare}{words}\b{goes}"
        if act == "in the air": pat += rf"|\b{name}\b[^,.;]*?\b{_ALOFT}\b"
        if re.search(pat, seen, re.I) or re.search(pat, field_text, re.I) or (act == "in the air" and re.search(rf"\b{_ALOFT}\b", field_text, re.I)): return act
    return None


def _shown_moving(v, rows, sheet_by, sheets_list):
    """The beings of one view that are in the air or running: {(painted field, "close" or "whole", act): the being}."""
    seen = ". ".join(str(x) for r in rows for k, x in r.items() if k not in ("n", "say", "text", "line", "who", "speaker", "words", "place", "size") and isinstance(x, str))
    out = {}
    for l in v.get("layers") or []:
        if not isinstance(l, dict): continue
        size = l.get("size", v.get("size"))
        if isinstance(l.get("stride"), str):
            sheet = _stride_sheet(sheets_list, sid=l["stride"])
            if sheet is None or str(l.get("pace") or sheet.get("pace") or "run") == "walk": continue
            shown = [(f"stride {l['stride']}", str(sheet.get("of") or ""), "running", size)]
        else:
            poses = l.get("poses") if isinstance(l.get("poses"), list) else []
            shown = []
            for i, f in enumerate([l.get("alive"), l.get("face"), *poses]):
                if not isinstance(f, str) or f not in sheet_by: continue
                of = str(sheet_by[f].get("of") or "")
                painted = next((str(x.get("text") or "") for x in sheet_by[f].get("fields") or [] if x.get("name") == f), "")
                parts = set(re.split(r"[^a-z]+", f.lower()))
                named = "in the air" if parts & {"fly", "flies", "flying", "soaring", "fall", "falls", "falling", "leap", "leaping", "airborne"} else "running" if parts & {"run", "runs", "running", "flee", "charging"} else None
                act = named or _act_told(of, seen, painted)
                if _flies(l): act = act if act in ("running", "walking") else "in the air"
                sz = size[i - 2] if isinstance(size, list) and 2 <= i < len(size) + 2 else size
                shown.append((f, of, act, "face" if f == l.get("face") else sz))
        for f, of, act, sz in shown:
            if act in ("in the air", "running"): out[(f, "close" if str(sz) in _CLOSE_SIZES else "whole", act)] = of or f
    return out


def _twice_faults(shots, rows_by_n, sheets_list, before=()):
    """Over the whole film, not only neighbours: one being in the air or running is never shown twice with the same field, view and act. before = the shots of the parts already planned."""
    sheet_by, _ = _pose_maps(sheets_list); first, F = {}, []
    for new, group in ((False, before or ()), (True, shots)):
        for s in group:
            if not isinstance(s, dict): continue
            views = views_of(s)
            for vi, v in enumerate(views):
                if not isinstance(v, dict): continue
                tag = f"cut {vi + 1}: " if len(views) > 1 else ""
                for key, being in _shown_moving(v, rows_by_n.get(s.get("n"), []), sheet_by, sheets_list).items():
                    if key not in first: first[key] = s.get("n")
                    elif new: F.append(f"shot {s.get('n')}: {tag}'{being}' is {key[2]} with field '{key[0]}' in the same view as in shot {first[key]}, {TWICE_NOTE} twice: show it from the front, from above, from below, or close on the face")
    return F


def _view_faults(v, n, kind, sheet_of, sheet_by, index_of, last_shown, cut_no=None, words="", sheets_list=None, hits=None, start0=None, say_words=None, quiet_state=None, marked=False, row=None, clip=False):
    F = []; tag = f"cut {cut_no}: " if cut_no else ""
    layers = v.get("layers") if isinstance(v.get("layers"), list) else []
    secs_v = v.get("secs") if isinstance(v.get("secs"), (int, float)) and not isinstance(v.get("secs"), bool) else 3.0
    if not layers: F.append(f"shot {n}: {tag}layers are empty")
    for l in layers:
        if not isinstance(l, dict): F.append(f"shot {n}: {tag}a layer is no table"); continue
        for f in _layer_fields(l):
            if f not in kind: F.append(f"shot {n}: {tag}field '{f}' is not on any sheet")
        if isinstance(l.get("alive"), str) and kind.get(l["alive"]) == "faces":
            F.append(f"shot {n}: {tag}field '{l['alive']}' is a faces field and cannot be used for an alive body")
        if isinstance(l.get("alive"), str) and kind.get(l["alive"]) in ("place", "things"):
            F.append(f"shot {n}: {tag}field '{l['alive']}' is a {kind[l['alive']]} field and cannot be used for an alive body")
        if isinstance(l.get("place"), str) and kind.get(l["place"]) not in (None, "place"):
            F.append(f"shot {n}: {tag}field '{l['place']}' is a {kind[l['place']]} field and cannot be used as a place")
        if isinstance(l.get("thing"), str) and kind.get(l["thing"]) not in (None, "things"):
            F.append(f"shot {n}: {tag}field '{l['thing']}' is a {kind[l['thing']]} field and cannot be used as a thing")
        if "change" in l:
            ch = l.get("change")
            if not isinstance(ch, dict):
                F.append(f"shot {n}: {tag}a change layer is no table")
            else:
                a, b = ch.get("from"), ch.get("to")
                if not isinstance(a, str) or not a.strip() or not isinstance(b, str) or not b.strip():
                    F.append(f"shot {n}: {tag}change needs both from and to fields")
                else:
                    for f in (a, b):
                        if kind.get(f) not in (None, "place"):
                            F.append(f"shot {n}: {tag}field '{f}' is a {kind[f]} field and cannot be used as a place")
                    if sheet_of.get(a) is not None and sheet_of.get(b) is not None and sheet_of.get(a) != sheet_of.get(b):
                        F.append(f"shot {n}: {tag}change from '{a}' and to '{b}' belong to different places")
                if str(ch.get("way") or "") not in CHANGE_WAYS:
                    F.append(f"shot {n}: {tag}change way '{ch.get('way')}' is not left, right, up or burst")
                cs, at = ch.get("secs"), ch.get("at")
                if not isinstance(cs, (int, float)) or isinstance(cs, bool) or not 0.2 <= float(cs) <= 1.5:
                    F.append(f"shot {n}: {tag}change secs is not 0.2 to 1.5")
                if not isinstance(at, (int, float)) or isinstance(at, bool) or at < 0 or (isinstance(v.get("secs"), (int, float)) and not isinstance(v.get("secs"), bool) and at > float(v["secs"])):
                    F.append(f"shot {n}: {tag}change at is not a second in the shot")
        if "poses" in l: F += _poses_faults(l, n, sheet_by, index_of, v.get("secs"))
        if "stride" in l:
            sid = l.get("stride")
            if not isinstance(sid, str) or not sid: F.append(f"shot {n}: {tag}stride sheet id '{sid}' is no sheet id")
            elif sheets_list is not None:
                sh = _stride_sheet(sheets_list, sid=sid)
                any_sheet = next((s for s in sheets_list or [] if isinstance(s, dict) and str(s.get("id") or "") == sid), None)
                if any_sheet is None: F.append(f"shot {n}: {tag}stride sheet '{sid}' is not on any sheet")
                elif sh is None: F.append(f"shot {n}: {tag}sheet '{sid}' is not a stride sheet (kind move with stride true)")
                elif len(sh.get("fields") or []) != 4: F.append(f"shot {n}: {tag}stride sheet '{sid}' has not four fields")
            if l.get("pace") is not None and str(l.get("pace")) not in STRIDE_COVER: F.append(f"shot {n}: {tag}stride pace '{l.get('pace')}' is not run or walk")
            if ("from" in l and not _point(l.get("from"))) or ("to" in l and not _point(l.get("to"))): F.append(f"shot {n}: {tag}a stride layer's from and to are the screen places of the feet")
        if "piece" in l and l.get("piece") not in PIECES: F.append(f"shot {n}: {tag}piece '{l.get('piece')}' is not in the menu")
        if "force" in l: F += _force_layer_faults(l, n, tag, kind, secs_v, sheets_list)
        if "piece" in l and l.get("piece") in FORCE_LONG_PIECES and _piece_duration_secs(l, secs_v) > .5:
            F.append(f"shot {n}: {tag}piece '{l.get('piece')}' over half a second must be a force layer (a force is its own whole sheet, never piece '{l.get('piece')}')")
        if "thing" in l and "carries" not in l and "look" not in l and l.get("path") not in PATHS and not (_spot(l.get("from")) and _spot(l.get("to"))): F.append(f"shot {n}: {tag}thing path '{l.get('path')}' is not in the menu")
        if "thing" in l and any(k in l and not _spot(l[k]) for k in ("from", "to")): F.append(f"shot {n}: {tag}a thing's from and to are screen places [x, y] from -1 to 2")
        sz = l.get("size")
        if isinstance(sz, str) and sz not in SIZES: F.append(f"shot {n}: {tag}size '{sz}' is not in the menu")
    for f, k in _copies(layers).items():
        if k > CROWD_MOST: F.append(f"shot {n}: {tag}field '{f}' is here {k} times, {CROWD_NOTE} (at most {CROWD_MOST}): a crowd is painted WHOLE, so show its moment field or a place field with the crowd in it, every face in the front row different, no pattern")
    if isinstance(v.get("size"), str) and v["size"] not in SIZES: F.append(f"shot {n}: {tag}size '{v['size']}' is not in the menu")
    camera = v.get("camera")
    if camera not in CAMERAS: F.append(f"shot {n}: {tag}camera '{camera}' is not in the menu")
    look = v.get("look_at")
    if look is not None and not _look_at_of(v):
        F.append(f"shot {n}: {tag}look_at {look!r} is not [x, y] in picture shares 0..1")
    if camera == "punch":
        hv = hits if hits is not None else v.get("hits")
        if not _hit_locals(v, secs_v, start0, hv):
            F.append(f"shot {n}: {tag}punch needs a hit in this shot")
    elif camera == "follow":
        if not _follow_path(v, secs_v):
            F.append(f"shot {n}: {tag}follow needs something travelling in this shot")
    elif camera in ("reveal", "dive") and not _look_at_of(v):
        F.append(f"shot {n}: {tag}{camera} needs look_at [x, y] in picture shares 0..1")
    if camera in CAMERAS and _has_speaking_face(v):
        text = str(say_words if say_words is not None else words or "")
        if _say_count(text) > 3 and camera not in ("still", "push", "lean"):
            F.append(f"shot {n}: {tag}a face speaking more than three words uses only still, push or lean (not '{camera}')")
    own_text = " ".join([str(words or "")] + [str(v.get(k) or "") for k in ("say", "seen", "text", "line", "words", "who", "speaker") if isinstance(v.get(k), str)])
    for l in layers:
        if isinstance(l, dict):
            for msg in PS.layer_motion_faults(l, own_text):
                F.append(f"shot {n}: {tag}{msg}")
    if _run_hit(own_text) and not FREE_RE.search(own_text):
        for l in layers:
            if not isinstance(l, dict) or "stride" in l: continue
            field = None
            if isinstance(l.get("alive"), str):
                if not _whole_for(l.get("size", v.get("size")), poses=False): continue
                field = l["alive"]
            elif isinstance(l.get("poses"), list) and l["poses"] and all(isinstance(x, str) for x in l["poses"]) and len(set(l["poses"])) == 1:
                if not _whole_for(l.get("size", v.get("size")), poses=True): continue
                field = l["poses"][0]
            if not field: continue
            pts = _trajectory(l)
            if len(pts) < 2 or max(p[0] for p in pts) - min(p[0] for p in pts) <= 0.12: continue
            being = str(sheet_of.get(field) or field)
            F.append(f"shot {n}: {tag}'{being}' runs with frozen legs: give it a stride sheet")
    for _i, field, pose in _floating(v, sheets_list, _moment_fields(sheets_list)) if sheets_list else []:
        F.append(f"shot {n}: {tag}'{field}' is a {pose} figure in the air with nothing seen to hold it (pose): take a field that flies or leaps, or one that stands on the ground, or show what it sits on, hangs from or is thrown by")
    acts = _acts(v, _moment_fields(sheets_list)); reacts = _tremble(v) >= HELD_MIN
    for l in layers:
        if isinstance(l, dict) and isinstance(l.get("face"), str): reacts = True
        if isinstance(l, dict) and isinstance(l.get("look"), str) and l.get("look") != (l.get("thing") or l.get("alive")): reacts = True
        if isinstance(l, dict) and isinstance(l.get("alive"), str) and sheet_of.get(l["alive"]) is not None and l["alive"] != last_shown.get(sheet_of[l["alive"]]): reacts = True
    beings = [l for l in v.get("layers") or [] if isinstance(l, dict) and any(k in l for k in ("alive", "poses", "face", "thing", "stride"))]; extra = [l for l in v.get("layers") or [] if isinstance(l, dict) and "piece" in l and not l.get("cover")]
    once = len(beings) - sum(k - 1 for k in _copies(beings).values() if k > CROWD_MOST)      # copies have their own law above (a note): here one painting counts once
    if once > 3 or len(extra) > 2: F.append(f"shot {n}: {tag}a crowded picture ({len(beings)} beings or things, {len(extra)} pieces): one deed a view, take away what the line does not need")
    if not acts and not reacts: F.append(f"shot {n}: {tag}nothing acts or reacts (no poses, piece or moving thing, and no new face or alive field for its being)")
    secs = v.get("secs")
    long_change = any(isinstance(l, dict) and ("poses" in l or "piece" in l or "stride" in l or "change" in l or _travelling_layer(l)) for l in layers)
    if isinstance(secs, (int, float)) and float(secs) > 4 and not long_change and not (clip and acts_on()):      # clip = a shot of the clock, which becomes one whole act of one clip; a shot without a clock keeps the law
        F.append(f"shot {n}: {tag}over 4 s with no second pose, piece, stride, change or travelling layer")
    quiet = not (clip and acts_on()) and not (_view_deed(v, hits, start0) or _is_moment_view(v, _moment_fields(sheets_list)))      # a moment is a deed painted whole
    if isinstance(quiet_state, dict):
        was = bool(quiet_state.get("prev"))
        heard = quiet_state.get("heard_at")
        at = float(start0) if isinstance(start0, (int, float)) and not isinstance(start0, bool) else None
        if quiet:
            if was:
                F.append(f"shot {n}: {tag}two quiet views in a row: give this one a deed of its own")
            elif float(secs_v) > QUIET_MAX_S + 1e-9:
                mark = _view_marked(v, marked, row)
                room = float(secs_v) <= HELD_BREATH_MAX_S + 1e-9
                far = heard is None or at is None or at - float(heard) >= HELD_BREATH_GAP_S - 1e-9
                if mark and room and far:
                    quiet_state["heard_at"] = at
                elif mark and room:
                    F.append(f"shot {n}: {tag}a held breath of {float(secs_v):g} s comes within 60 s of another held breath")
                elif mark:
                    F.append(f"shot {n}: {tag}a held breath of {float(secs_v):g} s is over 2.5 s")
                else:
                    F.append(f"shot {n}: {tag}a quiet view of {float(secs_v):g} s has no deed of its own (second pose, piece, stride, change, travelling layer or hit): a new face or breathing body alone carries at most 1.8 s")
            quiet_state["prev"] = True
        else:
            quiet_state["prev"] = False
    elif quiet and float(secs_v) > QUIET_MAX_S + 1e-9:
        mark = _view_marked(v, marked, row)
        room = float(secs_v) <= HELD_BREATH_MAX_S + 1e-9
        if mark and room:
            pass
        elif mark:
            F.append(f"shot {n}: {tag}a held breath of {float(secs_v):g} s is over 2.5 s")
        else:
            F.append(f"shot {n}: {tag}a quiet view of {float(secs_v):g} s has no deed of its own (second pose, piece, stride, change, travelling layer or hit): a new face or breathing body alone carries at most 1.8 s")
    fig_at = next((i for i, l in enumerate(layers) if isinstance(l, dict) and any(k in l for k in ("alive", "poses", "face", "stride"))), None)
    if fig_at is not None:
        has_place = any(isinstance(l, dict) and ("place" in l or "change" in l) for l in layers[:fig_at]); cover = any(isinstance(l, dict) and l.get("cover") is True for l in layers if "piece" in l)
        if not has_place and not cover: F.append(f"shot {n}: {tag}place must stand behind every figure (or a piece covers the whole picture)")
    return F


def _hits_faults(shot, n, t0=None, t1=None, require=True):
    if "hits" not in shot or shot.get("hits") is None:
        return [f"shot {n}: hits are missing (every shot says its hits, empty when nothing lands)"] if require else []
    hits = shot.get("hits")
    if not isinstance(hits, list): return [f"shot {n}: hits are no list"]
    ours = set(hit_names()); F = []
    for h in hits:
        if not isinstance(h, dict): F.append(f"shot {n}: a hit is no table"); continue
        t, what = h.get("t"), h.get("what")
        if not isinstance(t, (int, float)) or isinstance(t, bool): F.append(f"shot {n}: a hit has no second"); continue
        if not isinstance(what, str) or " " in what or what not in ours:
            F.append(f"shot {n}: hit '{what}' is not one of our sound names")
        if t0 is not None and t1 is not None and not (float(t0) - 1e-9 <= float(t) <= float(t1) + 1e-9):
            F.append(f"shot {n}: hit '{what}' at {float(t):g} s is outside the shot ({float(t0):g} to {float(t1):g} s)")
    return F


def _cut_faults(shot, n, start0, clip=False):
    cuts = shot.get("cuts")
    if cuts is None: return []
    if not isinstance(cuts, list) or not 2 <= len(cuts) <= 3:
        return [f"shot {n}: cuts must be two or three views of one moment"]
    F = []; total = 0.0; at = float(start0 or 0)
    for k, c in enumerate(cuts, 1):
        if not isinstance(c, dict): F.append(f"shot {n}: cut {k} is no table"); continue
        secs = c.get("secs")
        if not isinstance(secs, (int, float)) or isinstance(secs, bool) or float(secs) <= 0:
            F.append(f"shot {n}: cut {k}: secs {secs} is no view length"); continue
        if _size_of(c) is None: F.append(f"shot {n}: cut {k} has no size of its own (every view has its own layers, size and camera)")
        mx = CUT_FIRST_MIN_S if at < 60 and not (clip and acts_on()) else CUT_LATER_S
        if float(secs) > mx + 1e-9:
            where = "in the first minute" if at < 60 else "after the first minute"
            F.append(f"shot {n}: cut {k} is {float(secs):g} s, no single view over {mx:g} s {where}")
        total += float(secs); at += float(secs)
    shot_secs = shot.get("secs")
    if isinstance(shot_secs, (int, float)) and abs(total - float(shot_secs)) > 0.02:
        F.append(f"shot {n}: its cuts share {total:g} s but the shot is {float(shot_secs):g} s (cuts share the shot's seconds)")
    return F


def _held_faults(s, n, start):
    """A held shot stands and then catches up, so its first two held breaths take no cut, pose change or hit: one mend line, never a hold."""
    views = views_of(s); first = views[0] if views and isinstance(views[0], dict) else s
    free = 2 * max(_tremble(s), _tremble(first))
    if free <= 0: return []
    def num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
    at = []
    cuts = s.get("cuts")
    if isinstance(cuts, list) and cuts and isinstance(cuts[0], dict) and num(cuts[0].get("secs")): at.append(float(cuts[0]["secs"]))
    secs = first.get("secs") if num(first.get("secs")) else s.get("secs")
    for l in first.get("layers") or []:
        if not isinstance(l, dict) or not isinstance(l.get("poses"), list): continue
        whens = l.get("when") if isinstance(l.get("when"), list) else []
        for i in range(1, len(l["poses"])):
            if i < len(whens) and num(whens[i]): at.append(float(whens[i]))
            elif num(secs): at.append(i * float(secs) / len(l["poses"]))
    at += [float(h["t"]) - float(start) for h in (s.get("hits") if isinstance(s.get("hits"), list) else []) if isinstance(h, dict) and num(h.get("t"))]
    if not any(-1e-9 <= t < free - 1e-9 for t in at): return []
    return [f"shot {n}: its picture is held and then catches up: no cut, pose change or hit in its first {free:g} s"]


def _screen_xy(v):
    p = _point(v)
    if p: return p
    if isinstance(v, str):
        return {"left": [.25, .5], "right": [.75, .5], "centre": [.5, .5], "center": [.5, .5], "low": [.5, .8], "high": [.5, .2]}.get(v.strip().lower(), [.5, .5])
    if isinstance(v, dict):
        for k in ("at", "p", "point", "xy", "pos", "position"):
            if k in v:
                p = _screen_xy(v[k])
                if p: return p
        if all(isinstance(v.get(k), (int, float)) for k in ("x", "y")): return [float(v["x"]), float(v["y"])]
    return None


def _carry_data(l):
    c = l.get("carries") if isinstance(l, dict) else None
    d = dict(l or {})
    if isinstance(c, dict): d.update(c)
    elif isinstance(c, str): d.setdefault("field", c)
    return d


def _track_data(d):
    path = d.get("path")
    if isinstance(path, dict): path = path.get("points") or path.get("path") or path.get("keys")
    pts = []
    if isinstance(path, list):
        for x in path:
            if isinstance(x, dict):
                t = next((x[k] for k in ("t", "time", "at") if isinstance(x.get(k), (int, float)) and not isinstance(x.get(k), bool)), None)
                p = _screen_xy(x.get("at") if "at" in x and not isinstance(x.get("at"), (int, float)) else x.get("p") or x.get("point") or x.get("xy") or x)
                if p: pts.append((float(t) if t is not None else None, p[0], p[1]))
            elif isinstance(x, (list, tuple)):
                if len(x) >= 3 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in x[:3]):
                    pts.append((float(x[0]), float(x[1]), float(x[2])))
                elif len(x) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in x):
                    pts.append((None, float(x[0]), float(x[1])))
    if not pts:
        a, b = _screen_xy(d.get("from")), _screen_xy(d.get("to"))
        if a and b:
            pts = [(0.0 if isinstance(d.get("t0"), (int, float)) else None, a[0], a[1]), (float(d.get("t1")) if isinstance(d.get("t1"), (int, float)) else None, b[0], b[1])]
    return pts


def _layer_xy(l, end=False):
    if isinstance(l, dict):
        if isinstance(l.get("poses"), list) and l["poses"]:
            ats = l.get("at")
            if isinstance(ats, list) and ats:
                p = _screen_xy(ats[-1] if end else ats[0])
                if p: return p
        pts = _track_data(l)
        if pts: return [pts[-1 if end else 0][1], pts[-1 if end else 0][2]]
        for k in (("to", "at", "from") if end else ("at", "from", "to")):
            p = _screen_xy(l.get(k))
            if p: return p
    return [.5, .5]


def _hit_list(l, carries_d, shot=None):
    out = []
    for src in (carries_d, l, shot or {}):
        if not isinstance(src, dict) or "hits" not in src: continue
        h = src.get("hits")
        if isinstance(h, list): out += h
        elif h is not None: out.append(h)
    return out


def _hit_time_point(h):
    t = None; pt = None
    if isinstance(h, dict):
        for k in ("t", "time", "when", "second", "at", "x", "xy"):
            v = h.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and k != "x": t = float(v)
            if k in ("at", "point", "pos", "position", "xy", "p"):
                pt = _screen_xy(v) if not isinstance(v, (int, float)) else pt
            if k in ("x", "y") and all(isinstance(h.get(q), (int, float)) for q in ("x", "y")): pt = [float(h["x"]), float(h["y"])]
    elif isinstance(h, (int, float)) and not isinstance(h, bool): t = float(h)
    elif isinstance(h, (list, tuple)) and h:
        if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in h):
            if len(h) == 3: t, pt = float(h[0]), [float(h[1]), float(h[2])]
            elif len(h) == 2: pt = [float(h[0]), float(h[1])]
    return t, pt


def _target_change(l, hit_t, secs, hit_pt=None):
    if not isinstance(l, dict): return False, None
    when = None
    if isinstance(l.get("poses"), list) and len(l.get("poses")) >= 2:
        vals = [str(x) for x in l["poses"]]
        if len(set(vals)) >= 2:
            ws = l.get("when") if isinstance(l.get("when"), list) else []
            for x in ws[1:]:
                if isinstance(x, (int, float)) and not isinstance(x, bool): when = float(x); break
            if hit_t is None or when is None or when >= hit_t - 0.08: return True, when
    for pair in (("thing", "look"), ("alive", "look"), ("from", "to"), ("thing", "becomes"), ("alive", "becomes")):
        a, b = l.get(pair[0]), l.get(pair[1])
        if isinstance(a, str) and isinstance(b, str) and a.strip() and b.strip() and a != b:
            when = l.get("change_at") or l.get("at") if isinstance(l.get("change_at"), (int, float)) else (l.get("when") if isinstance(l.get("when"), (int, float)) else None)
            if hit_t is None or not isinstance(when, (int, float)) or when >= hit_t - 0.08: return True, when
    if isinstance(l.get("change"), dict) and l["change"].get("from") != l["change"].get("to"):
        when = l["change"].get("at")
        if hit_t is None or not isinstance(when, (int, float)) or when >= hit_t - 0.08: return True, when
    return False, None


def _cause_view_faults(v, n, rows, first, prev_side):
    """Returns (faults, side_left); all of one view must carry the doer, carries path, hit and target change."""
    layers = [l for l in v.get("layers") or [] if isinstance(l, dict)]
    carries = [l for l in layers if "carries" in l]
    targets = []
    for l in layers:
        if "carries" in l: continue
        changed, when = _target_change(l, None, v.get("secs"))
        if changed: targets.append((l, changed, when))
    if not carries:
        if first:
            return [f"shot {n}: the first deed must show its cause in one shot: a layer of the doer, a carries layer whose path starts at the doer and ends at the target, and a hits at the target at the end of that path, after which the target changes (its own pose or look)"], prev_side
        return [f"shot {n}: a later target may be alone only when the flying thing enters from the side it left, and it must change"], prev_side
    c0 = carries[0]; d = _carry_data(c0); pts = _track_data(d)
    if len(pts) < 2:
        return [f"shot {n}: a carries layer needs a path from the doer to the target"], prev_side
    start, end = pts[0], pts[-1]
    if not targets:
        return [f"shot {n}: a carries layer needs a target that changes (its own pose or look) after the hit"], prev_side
    t_layers = [x[0] for x in targets]
    doers = [l for l in layers if "carries" not in l and not any(l is t for t in t_layers) and any(k in l for k in ("alive", "face", "stride", "thing", "poses"))]
    start_xy, end_xy = [start[1], start[2]], [end[1], end[2]]
    if not doers and len(targets) > 1:      # a doer that swings changes too: the changing being at the path's start, moving first, is the doer; the others are what it hits
        able = [(math.hypot(start_xy[0] - p[0], start_xy[1] - p[1]), w if isinstance(w, float) else 0.0, i) for i, (l, _c, w) in enumerate(targets) for p in [_layer_xy(l, end=False)] if any(k in l for k in ("alive", "face", "stride", "thing", "poses"))]
        if able:
            doers = [t_layers.pop(min(able)[2])]
    side = "right" if end_xy[0] >= start_xy[0] else "left"
    if abs(end_xy[0] - start_xy[0]) < .05:
        side = "left" if start_xy[0] <= .35 else "right" if start_xy[0] >= .65 else None
    if not doers:
        if first:
            return [f"shot {n}: the first deed needs a layer of the doer in the same shot"], side or prev_side
        if prev_side and start_xy[0] <= .28 and prev_side == "left" or prev_side and start_xy[0] >= .72 and prev_side == "right":
            pass
        else:
            return [f"shot {n}: the first deed needs the doer; a later target may be alone only when the carries path enters from the side it left"], side or prev_side
    else:
        ok_start = any(math.hypot(start_xy[0] - p[0], start_xy[1] - p[1]) <= .34 for p in (_layer_xy(dl, end=False) for dl in doers))
        if not ok_start:
            return [f"shot {n}: the carries path must start at the doer"], side or prev_side
    best_end = min(math.hypot(end_xy[0] - p[0], end_xy[1] - p[1]) for p in (_layer_xy(tl, end=True) for tl in t_layers))
    if best_end > .34:
        return [f"shot {n}: the carries path must end at the target"], side or prev_side
    hits = _hit_list(c0, d, v)
    for tl in t_layers: hits += _hit_list(tl, tl, None)
    hit_ok = False; hit_t = None
    last_t = end[0]
    secs = float(v.get("secs") or 3.0) if isinstance(v.get("secs"), (int, float)) and not isinstance(v.get("secs"), bool) else 3.0
    base = v.get("t0") if isinstance(v.get("t0"), (int, float)) and not isinstance(v.get("t0"), bool) else None
    for h in hits:
        t, pt = _hit_time_point(h)
        ht = None
        if t is not None:
            ht = float(t) - float(base) if base is not None else float(t)
            end_t = last_t if last_t is not None else secs
            if ht < end_t - max(.35, .22 * secs): continue
        if pt is not None and min(math.hypot(pt[0] - p[0], pt[1] - p[1]) for p in (_layer_xy(tl, end=True) for tl in t_layers)) > .3: continue
        hit_ok = True; hit_t = ht if ht is not None else hit_t
    if not hit_ok:
        return [f"shot {n}: a carries layer needs a hits at the target at the end of its path"], side or prev_side
    if not any(_target_change(tl, hit_t, v.get("secs"), None)[0] for tl in t_layers):
        return [f"shot {n}: the target must change (its own pose or look) after the hit"], side or prev_side
    for tl in t_layers:
        if isinstance(tl.get("change"), dict) and str(tl["change"].get("way") or "") in ("left", "right"): side = str(tl["change"]["way"])
        if isinstance(tl.get("way"), str) and tl["way"] in ("left", "right"): side = tl["way"]
    return [], side or prev_side


def _cause_faults(shots, rows_by_n, sheets_list=None):
    if not cause_on(): return []
    shots = sorted([s for s in shots if isinstance(s, dict)], key=lambda s: (float(s.get("t0")) if isinstance(s.get("t0"), (int, float)) else 0.0, s.get("n") if isinstance(s.get("n"), int) else 0))
    F = []; first = True; prev_side = None
    for s in shots:
        n = s.get("n"); grows = rows_by_n.get(n) or []
        has_mark = any(isinstance(v, dict) and any(isinstance(l, dict) and "carries" in l for l in v.get("layers") or []) for v in views_of(s))
        if not (any(_cause_deed(r) for r in grows) or has_mark or s.get("cause") or s.get("power_use") or s.get("power")): continue
        if any(_is_moment_view(v, _moment_fields(sheets_list)) for v in views_of(s)): first = False; continue      # painted whole: doer, deed and target stand in one picture, and no cutout may lie over it
        views = [v for v in views_of(s) if isinstance(v, dict)]
        if not views: F.append(f"shot {n}: {CAUSE_NOTE} a deed needs a view"); first = False; continue
        faults_best = None; side_best = prev_side; ok = False
        for v in views:
            ff, sd = _cause_view_faults(v, n, grows, first, prev_side)
            if not ff:
                ok = True; side_best = sd; faults_best = []; break
            if faults_best is None: faults_best = ff; side_best = sd
        if not ok:
            F += [m.replace(f"shot {n}: ", f"shot {n}: {CAUSE_NOTE} ", 1) for m in faults_best or [f"shot {n}: its cause is not shown in one shot"]]
        prev_side = side_best
        first = False
    return F


def _fits_faults(shots, rows_by_n, sheets_list):
    """The plain contradictions of feeling and whose: missing or unknown feeling, whose not in the shot, a soft field against a dark feeling, a playful or tender feeling with a crash, roar or explosion piece, and three dangerous shots in a row under a sunny, clear or holiday place. A plan without either field on any shot is an old plan and is let be."""
    if not fits_on(): return []
    by, _kind, sheet_of = _field_maps(sheets_list); by_id = {str(s.get("id") or ""): s for s in sheets_list or []}
    shots = [s for s in shots if isinstance(s, dict)]
    if not any("feel" in s or "whose" in s for s in shots): return []
    shots.sort(key=lambda s: (float(s.get("t0")) if isinstance(s.get("t0"), (int, float)) else 0.0, s.get("n") if isinstance(s.get("n"), int) else 0))
    F, sunny_run = [], 0
    for s in shots:
        n = s.get("n"); feel = str(s.get("feel") or "").strip().lower(); whose = str(s.get("whose") or "").strip(); grows = rows_by_n.get(n) or []
        if feel not in FEELS: F.append(f"shot {n}: feel '{s.get('feel')}' is not one of the closed feelings: {', '.join(FEELS)}")
        fields, pieces, places, texts, people, field_texts = set(), set(), set(), [], set(), []
        for r in grows:
            people |= _beings(r); texts += [_texts(r), str(r.get("who") or ""), str(r.get("say") or ""), str(r.get("seen") or "")]
        for k in ("who", "words", "speaker", "being", "beings", "cast", "people"):
            v = s.get(k)
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, str) and x.strip(): people.add(x.strip().lower())
        for v in views_of(s):
            if not isinstance(v, dict): continue
            for l in v.get("layers") or []:
                if not isinstance(l, dict): continue
                if isinstance(l.get("piece"), str): pieces.add(l["piece"].lower())
                for f in _layer_fields(l):
                    if isinstance(f, str): fields.add(f)
                if isinstance(l.get("place"), str): places.add(l["place"])
                sid = l.get("stride")
                if isinstance(sid, str) and sid in by_id:
                    sh = by_id[sid]
                    if sh.get("of"): people.add(str(sh.get("of")).strip().lower())
                    for x in sh.get("fields") or []:
                        if x.get("name"): fields.add(x["name"])
        blob = " ".join([str(x) for x in texts] + [str(x) for x in fields] + [str(x) for x in pieces]).lower()
        for f in fields:
            sh = by.get(f)
            if sh is None: continue
            if sheet_of.get(f): people.add(str(sheet_of[f]).strip().lower())
            if _is_moment(sh): people.update(str(b).strip().lower() for b in sh.get("beings") or [])
            for x in sh.get("fields") or []:
                if x.get("name") == f:
                    ft = str(x.get("text") or ""); texts.append(ft); field_texts.append(ft); blob += " " + ft.lower()
        if not whose:
            F.append(f"shot {n}: whose is missing: name the person whose face or body shows the feeling in the shot")
        elif whose.lower() != "nobody":
            wl = whose.lower(); names = {wl, re.sub(r"^the\s+", "", wl)}
            in_shot = any(nm in people or re.search(r"(?<![a-z0-9])" + re.escape(nm) + r"(?![a-z0-9])", blob) for nm in names if nm)
            if not in_shot: F.append(f"shot {n}: whose '{whose}' is not in the shot")
        if feel in _DANGER_FEELS:
            hits = _SOFT_WORDS.findall(" ".join(field_texts))
            if hits: F.append(f"shot {n}: feel '{feel}' contradicts a field that says '{hits[0]}'")
        if feel in ("playful", "tender"):
            hit = sorted(pieces & _CRASH_PIECES)
            if hit: F.append(f"shot {n}: feel '{feel}' is not with a '{hit[0]}' piece")
        ptext = " ".join(str(by.get(f, {}).get("look") or "") + " " + " ".join(str(x.get("text") or "") for x in by.get(f, {}).get("fields") or []) for f in places)
        sunny = bool(_SUNNY_PLACE.search(ptext))
        danger = feel in _DANGER_FEELS or any(_deed(r) for r in grows)
        sunny_run = sunny_run + 1 if danger and sunny else 0
        if sunny_run == 3: F.append(f"shot {n}: three dangerous shots in a row stand under a sunny, clear or holiday place")
    return F


def shot_faults(raw, paper, sheets_list, told=()):
    """What painted shots as written break, each line "shot n: ..." for the one mend round: seconds, unknown fields, poses (a figure's, or neighbouring fields of a move sheet each with its own time), pieces, the six timed cameras and their rules, paths and sizes, cuts too long for their minute, hits outside the closed sound names or outside the shot, a shot that neither acts nor reacts, a long shot with no second pose, piece, stride, change or travelling layer, neighbours of one main field and size, a hero order with no held half second after it, and a figure with no place behind it."""
    rows = _paper_shots(paper); rows_by = {r["n"]: r for r in rows}; _by, kind, sheet_of = _field_maps(sheets_list); sheet_by, index_of = _pose_maps(sheets_list); F = []
    if not isinstance(raw, list): return ["the shots are no list"]
    shots = sorted([s for s in raw if isinstance(s, dict)], key=lambda s: s.get("n") if isinstance(s.get("n"), int) else 0)
    orders = _order_ns(rows); last_shown = {}; prev_view, prev_n, prev_shot, film_t = None, None, None, 0.0
    quiet = {"prev": False, "heard_at": None}
    for s in shots:
        n = s.get("n"); secs = s.get("secs"); has_cuts = isinstance(s.get("cuts"), list) and bool(s.get("cuts"))
        if not has_cuts and (not isinstance(secs, (int, float)) or isinstance(secs, bool) or not 1.5 <= float(secs) <= 7):
            F.append(f"shot {n}: secs {secs} outside 1.5 to 7")
        F += _cut_faults(s, n, film_t)
        t1 = film_t + float(secs) if isinstance(secs, (int, float)) and not isinstance(secs, bool) else None
        F += _hits_faults(s, n, film_t, t1, require=True)
        F += _held_faults(s, n, film_t)
        views = views_of(s); first_acts = None; v_at = 0.0
        for vi, v in enumerate(views):
            if not isinstance(v, dict):
                F.append(f"shot {n}: a view is no table"); continue
            row = rows_by.get(n, {})
            say = str(row.get("say") or "") if row else None
            F += _view_faults(v, n, kind, sheet_of, sheet_by, index_of, last_shown, cut_no=(vi + 1 if has_cuts else None), words=_texts(row), sheets_list=sheets_list,
                              hits=s.get("hits"), start0=film_t + v_at, say_words=say, quiet_state=quiet, marked=row)
            if vi == 0: first_acts = _acts(v, _moment_fields(sheets_list))
            if prev_view is not None and _main(v) is not None and _main(v) == _main(prev_view) and _size_of(v) is not None and _size_of(v) == _size_of(prev_view):
                F.append(f"shot {n}: same main field and size as shot {prev_n}; change the size or the field")
            for l in v.get("layers") or []:
                if not isinstance(l, dict): continue
                for f in (l.get("alive"), l.get("face")):
                    if isinstance(f, str) and sheet_of.get(f): last_shown[sheet_of[f]] = f
                if isinstance(l.get("poses"), list):
                    for f in l["poses"]:
                        if isinstance(f, str) and sheet_of.get(f): last_shown[sheet_of[f]] = f
            prev_view, prev_n = v, n
            if isinstance(v.get("secs"), (int, float)) and not isinstance(v.get("secs"), bool):
                film_t += float(v["secs"]); v_at += float(v["secs"])
        row_s = rows_by.get(n, {})
        if any(isinstance(x, dict) and x.get("kind") == "force" for x in sheets_list or []) and _shout_order(row_s):      # a film without a force sheet is asked for no force layer
            all_l = [l for v in views for l in (v.get("layers") or []) if isinstance(l, dict)] if isinstance(views, list) else []
            if not any(l.get("force") for l in all_l):
                F.append(f"shot {n}: a shouted order gets a force layer, not piece 'roar'")
            if any(l.get("piece") in FORCE_LONG_PIECES for l in all_l):
                F.append(f"shot {n}: a shouted order gets a force layer, not piece 'roar'")
        if prev_shot is not None and prev_shot.get("n") in orders and not (max(_tremble(s), _tremble(views[0] if views else s)) >= HELD_MIN and not first_acts):
            F.append(f"shot {n}: after the hero order in shot {prev_shot.get('n')}, nothing but a held breath for half a second: the picture stands still (held 0.5 is missing; old papers say tremble)")
        prev_shot = s
    F += _fits_faults(shots, {n: [r] for n, r in rows_by.items()}, sheets_list)
    by_n = {n: [r] for n, r in rows_by.items()}
    for r, s in told: by_n.setdefault(s.get("n"), [r])      # told: (line, shot) of what stands before these; the film has one first deed, never one a part
    here = {str(s.get("n")) for s in shots}
    F += [f for f in _cause_faults([s for _r, s in told] + shots, by_n, sheets_list) if f.split(":")[0].replace("shot ", "") in here]
    F += _twice_faults(shots, {n: [r] for n, r in rows_by.items()}, sheets_list)
    if cause_on():
        F += _power_faults(shots, sheets_list, paper)
    F += _camera_film_faults(_camera_views(shots))
    F += _force_film_faults(shots)
    from whatifs import eyelaws as EY
    F += EY.shot_faults(shots, sheets_list, rows)
    return F


def _norm_cut(c):
    if not isinstance(c, dict): raise ValueError("a cut is no table")
    if not isinstance(c.get("secs"), (int, float)) or isinstance(c.get("secs"), bool): raise ValueError("a cut has no secs")
    if not isinstance(c.get("layers"), list) or not c["layers"]: raise ValueError("a cut has no layers")
    return {"secs": float(c["secs"]), "layers": copy_layers(c["layers"]), "camera": c.get("camera"),
            **({"size": c["size"]} if "size" in c else {}), **({"look_at": copy_layers(c["look_at"])} if "look_at" in c else {}),
            **{k: copy_layers(c[k]) for k in _CAUSE_KEYS if k in c}, **_holds(c)}


def _check_layer_tables(layers, n):
    for l in layers:
        if not isinstance(l, dict) or not any(k in l for k in ("place", "alive", "poses", "face", "thing", "piece", "stride", "change", "carries", "force")):
            raise ValueError(f"shot {n}: a layer is none of place, alive, poses, face, thing, piece, stride, change, carries, force")


def _read_shots(d, paper, sheets_list=None):
    """M15: each shot is put right by code and read on its own; one that still cannot be read is left out (asked for again alone, then made safe)."""
    from whatifs import paintform as PF
    d = PF.bools(d); raw = PF.shot_list(d); rows = _paper_shots(paper)
    if not isinstance(raw, list): raise ValueError("the shots are no list")
    ix = PF.Sheets(sheets_list); by_n = {r["n"]: r for r in rows}; out, why = {}, []
    for k, s in enumerate(raw):
        try:
            if not isinstance(s, dict): raise ValueError("a shot is no table")
            n = PF.num(s.get("n", rows[k]["n"] if k < len(rows) else None))
            if not isinstance(n, int) or isinstance(n, bool): raise ValueError("a shot has no number")
            if n not in by_n or n in out: continue
            got = PF.form_shot(dict(s, n=n), ix, by_n[n], by_n[n].get("secs"))
            out[n] = _shot_of(got)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError) as e: why.append(str(e))
    if not out: raise ValueError(why[0] if why else f"the shots are not one a script shot ({', '.join(str(r['n']) for r in rows)})")
    return [out[n] for n in sorted(out)]


def _shot_of(s):
        cuts = [_norm_cut(c) for c in s["cuts"]] if isinstance(s.get("cuts"), list) and s.get("cuts") else None
        if cuts:
            hs = _holds(s)
            if hs:
                for c in cuts:
                    if not _holds(c): c.update(hs)
            if "look_at" in s:
                for c in cuts:
                    if "look_at" not in c: c["look_at"] = copy_layers(s["look_at"])
        secs = s.get("secs")
        if not isinstance(secs, (int, float)) or isinstance(secs, bool): secs = sum(c["secs"] for c in cuts) if cuts else None
        if secs is None: raise ValueError(f"shot {s.get('n')}: secs is no number")
        layers = s.get("layers") if isinstance(s.get("layers"), list) and s.get("layers") else (cuts[0]["layers"] if cuts else None)
        if not layers: raise ValueError(f"shot {s.get('n')}: layers are empty")
        _check_layer_tables(layers, s.get("n"))
        if cuts:
            for c in cuts: _check_layer_tables(c["layers"], s.get("n"))
        return {"n": s["n"], "secs": float(secs), "layers": copy_layers(layers), "camera": s.get("camera") or (cuts[0]["camera"] if cuts else None),
                    "words": s.get("words") if isinstance(s.get("words"), str) else "",
                    "hits": copy_layers(s["hits"]) if isinstance(s.get("hits"), list) else [],
                    **{k: copy_layers(s[k]) for k in _CAUSE_KEYS if k in s},
                    **({"feel": s["feel"]} if isinstance(s.get("feel"), str) else {}),
                    **({"whose": s["whose"]} if isinstance(s.get("whose"), str) else {}),
                    **({"look_at": copy_layers(s["look_at"])} if "look_at" in s else {}),
                    **({"cuts": cuts} if cuts else {}),
                    **({"size": s["size"]} if "size" in s else {}), **_holds(s), **({"light": s["light"]} if "light" in s else {})}


def copy_layers(layers):
    return json.loads(json.dumps(layers))


FIRST_DEED_ORDER = ('Before you write a shot, say who does what in it that a deaf viewer would retell; no answer = another shot. '
                    'THE FIRST DEED is done by second 5; no line before it may explain (what the rule is, what happened before), except who he is: a line may say who he is before the first deed. ONE TOUCH is the one small human thing every viewer knows from his own life (a glance, a habit, a hand that is held); it is one line only, within the first 45 seconds and after the first deed; the writer names its line number in the field "touch". A CALM MOMENT inside a fight stands only with the danger already in the picture behind it. A word, a power or a sound that does something flies, hits or bends something in the picture; never only said. When a power works, its light is SEEN where it comes from and where it lands, in the view of the deed itself (bolts round a body or a hand, a seam that runs to its goal, bolts at the mouth for a voice, then hit where it strikes; dust only where the ground is near and seen from the side, never in a view from above or over a far town). After every great deed the viewer SEES what it did to the world (a thing broken, thrown, bent, lit) in the same shot or the next.')      # for the planner of the shots, never for the painter of a sheet: words in a picture order get painted


def _eye_words():
    from whatifs import eyelaws as EY
    return EY.SHOT_WORDS


def shots_system(sheets_list, notes=None, clip=False):
    lines = []
    for s in sheets_list or []:
        names = ", ".join(f["name"] for f in s.get("fields") or [])
        tag = " (moment)" if _is_moment(s) else ""
        lines.append(f"{s.get('kind')}{tag} of {s.get('of')} (sheet {s.get('id')}): {names}")
    fits = fits_on()
    shape = ('{"shots": [{"n": 1, "secs": 3, ' + ('"feel": "one closed feeling", "whose": "whose face or body shows the feeling", ' if fits else '') + '"layers": [{"place": "a field"}], "camera": "one word of the menu", "words": "who speaks", "hits": [{"t": 0.5, "what": "one sound name"}]}]}\n'
             'A layer is one of {"place": field}, {"alive": field, "size": word, "at": word} (it stands) or {"alive": field, "from": [x, y], "to": [x, y], "size": share, "to_size": share, "turn": degrees} (it flies), {"poses": [2 to 4 fields of ONE figure sheet], "when": [seconds]}, {"poses": [4 to 6 neighbouring fields of ONE move sheet], "when": [one time a field]}, '
             '{"face": field, "speaks": true or false}, {"thing": field, "path": word, "from": [x, y], "to": [x, y], "size": share, "to_size": share, "turn": degrees, "t0": second, "t1": second} (all but thing and path may be left out), {"piece": a name of the menu}, '
             '{"force": a force sheet id, "path": [[x, y, size] 2 to 5 points in picture shares], "go": [start second, hit second], "end": hit|stay|at us, "say": true or false}, '
             '{"change": {"from": field, "to": field, "way": left|right|up|burst, "at": second, "secs": 0.2 to 1.5}} (two fields of ONE place sheet). '
             'A shot may instead hold "cuts": two or three views of one moment, each {"secs", "layers", "camera", "size"}, sharing the shot seconds and sound. Every shot says hits.')
    if cause_on():
        shape += ('\nA cause in one shot has a layer of the doer, a layer {"carries": field, "path": [[0, 0.25, 0.5], [1, 0.75, 0.5]], "hits": [{"t": 1.0, "at": [0.75, 0.5]}]} whose path starts at the doer and ends at the target, a hits at the target at the end of that path, '
                  'and a target layer that changes after it (its own pose or look). The first deed of the film always shows all of it. A later target may be alone only when its carries path enters from the side it left. '
                  'A power_look is one film-level table {"what", "colour", "sheet"} reused identically at every use with a contrasting foe colour; spoken-word powers are loud lettering drawn by code, never painted text. '
                  'A non-ordinary being keeps its sheet expects (4 to 6 features) in every shot.')
    fit_rules = ""
    if fits:
        fit_rules = ("Every shot carries feel, one of: " + ", ".join(FEELS) + ", and whose, the person whose face or body shows the feeling; the face, body, speed of the movement, light and weather, and every sound serve this one feeling and make it bigger. "
                     "The power's owner is calm, the mightier foe loses his face. Light and weather answer the story: danger is never under a plain blue sky, and once a place has darkened, no later shot shows its sunny picture again before the danger is over. The same face picture serves at most twice in a part: then its neighbour, the body, or what the person sees. A figure in danger never rests. A being whose face changes for fear, pain or a scream changes its body too (a pose of its own), never the face alone on a resting body. "
                     "A sound is of one kind, serves the feeling, and a sound starts at the frame of its cause. ")
    moment_line = ("\n" + MOMENT_ORDER) if any(_is_moment(s) for s in sheets_list or []) else ""
    acts = clip and acts_on()      # only a shot of the clock becomes one act of one clip: a script without a clock is asked, and checked, by the law of a picture that stands still
    if acts: moment_line = moment_line.replace("at most 1.8 s, with a camera", "3 to 5 s, its beings act in it, with a camera")
    from whatifs import paintform as PF
    shape += PF.shot_laws()
    nt = _master_notes(notes)
    return CW._prompt("STEP: THE PAINTED SHOTS. Give one shot for each shot of the script, secs 1.5 to 7 (where the step below gives the lines their times, those times decide). Every shot acts (poses, a piece, a thing on its path, a force) or reacts (a face, or an alive figure in a new field of its being). "
                      "A line where somebody shouts an order to a mighty being or to the world gets a force layer, never piece roar, lines or ripple; a force is one force sheet used along path 2 to 5 [x, y, size] points, go [start, hit] seconds, end hit, stay or at us, say true or false; at most " + str(_force_max()) + " force sheet in a film. "
                      + (ACTS_ORDER if acts else STILLS_ORDER[0]) + "ONE deed a view, found by the eye at once: beside the place at most three beings or things and at most two pieces. No two views one after the other (cuts counted) with the same first being or thing in the same size. "
                      + CROWD_SHOTS_ORDER + TWICE_SHOTS_ORDER + POSE_SHOTS_ORDER
                      + CAMERA_RULES + " "
                      + ("" if acts else STILLS_ORDER[1]) +
                      "After an order spoken by the hero, the next shot holds its breath for half a second: everything in the picture and the camera stand still, no shaking (\"held\": 0.5 on that next shot, never on the shot of the order itself). A place stands behind every figure unless a piece covers the whole picture (\"cover\": true). "
                      + "\n" + _eye_words() + "\n" + FIRST_DEED_ORDER + " " + CW.FIVE_LAWS + moment_line,
                      *_master_guides(("CAMERA", "MOTION")), nt,
                      fit_rules + CW.sounds_order() + "\n" + menu(),
                      "THE SHEETS\n" + "\n".join(lines) + "\n" + shape, CW.ONLY_JSON)


def _safe_shot(row, sheets_list, secs_hint=None, follows_order=False):
    place_field = None; being = _speaker(row).lower()
    if not being:
        for k in ("being", "beings"):
            v = row.get(k)
            if isinstance(v, str) and v.strip(): being = v.strip().lower(); break
            if isinstance(v, list) and v: being = str(v[0]).strip().lower(); break
    if not being or not any(s.get("kind") == "figure" and str(s.get("of") or "").lower() == being for s in sheets_list or []):
        text = _texts(row).lower(); cands = [str(s.get("of") or "").lower() for s in sheets_list or [] if s.get("kind") == "figure"]
        hit = next((c for c in sorted(cands, key=len, reverse=True) if c and _word_in(c, text)), None)
        being = hit or being
    for s in sheets_list or []:
        if s.get("kind") == "place" and not _is_moment(s) and str(s.get("of") or "").lower() == str(row.get("place") or "").lower() and s.get("fields"): place_field = s["fields"][0]["name"]; break
    if not place_field:
        for s in sheets_list or []:
            if s.get("kind") == "place" and not _is_moment(s) and s.get("fields"): place_field = s["fields"][0]["name"]; break
    alive_field = None
    face_field = None
    fig_fields = []
    for s in sheets_list or []:
        if s.get("kind") == "figure" and str(s.get("of") or "").lower() == being and s.get("fields"):
            alive_field = s["fields"][0]["name"]; fig_fields = [f.get("name") for f in s["fields"] if isinstance(f, dict) and f.get("name")]
            break
        if face_field is None and s.get("kind") == "faces" and str(s.get("of") or "").lower() == being and s.get("fields"):
            face_field = s["fields"][0]["name"]
    if not alive_field and not face_field:
        for s in sheets_list or []:
            if s.get("kind") == "figure" and s.get("fields"):
                alive_field = s["fields"][0]["name"]; fig_fields = [f.get("name") for f in s["fields"] if isinstance(f, dict) and f.get("name")]; break
    secs = secs_hint if isinstance(secs_hint, (int, float)) else row.get("secs") if isinstance(row.get("secs"), (int, float)) else 3
    layers = []
    if place_field: layers.append({"place": place_field})
    else: layers.append({"piece": "sky" if "sky" in PIECES else sorted(PIECES)[0], "cover": True})
    row_text = _texts(row); stride_sheet = _stride_sheet(sheets_list, being=being); used_stride = False
    if stride_sheet and _run_hit(row_text):
        layers.append({"stride": str(stride_sheet.get("id") or ""), "from": [0.25, 0.92], "to": [0.7, 0.92], "size": "whole", "pace": _pace_of(row_text)})
        used_stride = True
    elif alive_field:
        if len(fig_fields) >= 2 and float(secs) > QUIET_MAX_S:
            layers.append({"poses": fig_fields[:2], "when": [0, round(float(secs) / 3, 3)], "size": "waist" if _run_hit(row_text) else "whole"})
        else:
            alive = {"alive": alive_field, "size": "waist" if _run_hit(row_text) else "whole", "at": "centre"}
            layers.append(alive)
    elif face_field:
        face = {"face": face_field, "speaks": False}
        layers.append(face)
    if not any(k in l for l in layers for k in ("poses", "stride", "piece", "change")) and float(secs) > QUIET_MAX_S:
        secs = QUIET_MAX_S
    camera = "still" if used_stride else ("slide" if _run_hit(row_text) and alive_field else "push")
    fields = {}
    if fits_on():
        fl = str(row.get("feel") or "").strip().lower()
        fields = {"feel": fl if fl in FEELS else "awe", "whose": str(row.get("whose") or being or _speaker(row) or "nobody").strip() or "nobody"}
    return {"safe": True, "n": row.get("n"), "secs": round(min(7.0, max(1.5, float(secs))), 3), "layers": layers, "camera": camera, "words": _speaker(row), "light": True, "hits": [],
            **fields, **({"held": 0.5} if follows_order else {})}


# ------------------------------------------------------------------ the clock: shots over the voiced film's time

def _is_clock(v):
    if isinstance(v, dict): return "words" in v and "lines" in v
    if isinstance(v, (list, tuple)) and v:
        return all((isinstance(x, (list, tuple)) and len(x) == 2 and all(isinstance(y, (int, float)) for y in x)) or
                   (isinstance(x, dict) and any(k in x for k in ("t0", "start", "s")) and any(k in x for k in ("t1", "end", "e"))) for x in v)
    return False


def _line_times(rows, clock):
    out = None
    if isinstance(clock, dict) and "words" in clock and "lines" in clock:
        try:
            T, _end = CW.times(clock)
            if len(T) == len(rows): out = [(round(float(a), 3), round(float(b), 3)) for a, b in T]
        except Exception: out = None
    if out is None and isinstance(clock, (list, tuple)):
        parsed = []
        for x in clock:
            if isinstance(x, (list, tuple)) and len(x) == 2: parsed.append((round(float(x[0]), 3), round(float(x[1]), 3)))
            elif isinstance(x, dict):
                a = next((x[k] for k in ("t0", "start", "s") if isinstance(x.get(k), (int, float))), None)
                b = next((x[k] for k in ("t1", "end", "e") if isinstance(x.get(k), (int, float))), None)
                if a is not None and b is not None: parsed.append((round(float(a), 3), round(float(b), 3)))
        if len(parsed) == len(rows): out = parsed
    if out is None:
        T, _end = CW.times(CW.estimate(rows)); out = [(round(float(a), 3), round(float(b), 3)) for a, b in T]
        while len(out) < len(rows): out.append(out[-1] if out else (0.0, 0.0))
    return out[:len(rows)]


def _clock_groups(rows, times):
    """Code's grouping of the voiced lines: one line a shot, part of a long line a shot, or two short lines a shot; each group with the film interval its shot covers (to the next line's start, so no gap)."""
    raw = []; i = 0
    while i < len(rows):
        t0, t1 = times[i]; dur = round(t1 - t0, 3)
        if dur > LONG_LINE_S:
            parts = int(math.ceil(dur / LONG_LINE_S))
            for k in range(parts):
                raw.append({"lines": [i], "line_t0": round(t0 + dur * k / parts, 3), "line_t1": round(t0 + dur * (k + 1) / parts, 3)})
            i += 1
        elif dur <= SHORT_LINE_S and i + 1 < len(rows) and round(times[i + 1][1] - times[i + 1][0], 3) <= SHORT_LINE_S and round(times[i + 1][1] - t0, 3) <= LONG_LINE_S:
            raw.append({"lines": [i, i + 1], "line_t0": t0, "line_t1": times[i + 1][1]}); i += 2
        else:
            raw.append({"lines": [i], "line_t0": t0, "line_t1": t1}); i += 1
    for k, g in enumerate(raw):
        g["t0"] = 0.0 if k == 0 else g["line_t0"]
        g["t1"] = raw[k + 1]["line_t0"] if k + 1 < len(raw) else g["line_t1"]
    return raw


def _line_sounds(line):
    out = []
    def add(v):
        if isinstance(v, str) and v.strip(): out.append(v.strip())
        elif isinstance(v, list):
            for x in v: add(x)
        elif isinstance(v, dict):
            for k in ("what", "name", "sound", "hit_sound"):
                if v.get(k): add(v.get(k))
    for k in ("sounds", "sound", "hit_sound"): add((line or {}).get(k))
    m = (line or {}).get("moment")
    if isinstance(m, dict):
        add(m.get("hit_sound"))
        for b in m.get("build") or []:
            if isinstance(b, dict): add(b.get("sound"))
    return out


def _derived_hits(idxs, rows, times):
    ours = set(hit_names()); out, seen = [], set()
    for i in idxs:
        for snd in _line_sounds(rows[i]):
            key = (round(times[i][0] + 0.2, 3), snd)
            if snd in ours and key not in seen: seen.add(key); out.append({"t": key[0], "what": snd})
    return sorted(out, key=lambda h: h["t"])


def _shot_has_face(shot, kind):
    for v in views_of(shot):
        if not isinstance(v, dict): continue
        for l in v.get("layers") or []:
            if not isinstance(l, dict): continue
            if isinstance(l.get("face"), str): return True
            sz = v.get("size") if v.get("size") is not None else l.get("size")
            fld = next((l[k] for k in ("alive", "face", "thing") if isinstance(l.get(k), str)), None)
            if fld is None and isinstance(l.get("poses"), list) and l["poses"]: fld = l["poses"][0]
            if (isinstance(sz, str) and sz == "face") or (isinstance(sz, (int, float)) and float(sz) >= 0.7 and kind.get(fld) == "faces"): return True
    return False


def look_report(shots_list, sheets_list=None):
    """The look at the whole film, by code: share of shots where a being acts, share with a face close enough to read (of 100), the longest view in seconds, and the number of different places."""
    shots = [s for s in shots_list or [] if isinstance(s, dict)]
    _by, kind, _of = _field_maps(sheets_list); sheet_by, _ix = _pose_maps(sheets_list); mfields = _moment_fields(sheets_list)
    acting = faces = 0; longest = 0.0; places = set()
    for s in shots:
        if any(isinstance(v, dict) and _acts(v, mfields) for v in views_of(s)): acting += 1
        if _shot_has_face(s, kind): faces += 1
        for v in views_of(s):
            if isinstance(v, dict) and isinstance(v.get("secs"), (int, float)): longest = max(longest, float(v["secs"]))
            if isinstance(v, dict):
                for l in v.get("layers") or []:
                    if isinstance(l, dict) and isinstance(l.get("place"), str):
                        sh = sheet_by.get(l["place"]); places.add(str(sh.get("of") or l["place"]).lower() if sh else l["place"].lower())
                    if isinstance(l, dict) and isinstance(l.get("change"), dict):
                        f = l["change"].get("from")
                        if isinstance(f, str):
                            sh = sheet_by.get(f); places.add(str(sh.get("of") or f).lower() if sh else f.lower())
    total = len(shots)
    pct = lambda c: int(round(100 * c / total)) if total else 0
    rep = {"acting_pct": pct(acting), "face_pct": pct(faces), "longest_s": round(longest, 3), "places": len(places), "shots": total}
    rep.update({"acting": rep["acting_pct"], "faces": rep["face_pct"], "longest": rep["longest_s"]})
    return rep


def look_faults(shots_list, sheets_list=None):
    """The whole look's mend lines, each naming its shot: under 60 of 100 shots acting, or under 25 of 100 with a readable face; one film power_look and its contrasting foe."""
    shots = [s for s in shots_list or [] if isinstance(s, dict)]
    if not shots: return []
    _by, kind, _of = _field_maps(sheets_list); mfields = _moment_fields(sheets_list); rep = look_report(shots, sheets_list); F = []
    F += _power_faults(shots, sheets_list)
    if rep["acting_pct"] < ACTING_MIN:
        for s in shots:
            if not any(isinstance(v, dict) and _acts(v, mfields) for v in views_of(s)):
                F.append(f"shot {s.get('n')}: the whole look has only {rep['acting_pct']} of 100 shots acting, under {ACTING_MIN}: make a being act here (poses, a piece or a moving thing)")
    if rep["face_pct"] < FACE_MIN:
        for s in shots:
            if not _shot_has_face(s, kind) and not any(_is_moment_view(v, mfields) for v in views_of(s)):      # its faces are painted in; a face laid over it would be taken off again
                F.append(f"shot {s.get('n')}: the whole look has only {rep['face_pct']} of 100 shots with a face close enough to read, under {FACE_MIN}: bring a readable face here")
    return F


SAFE_VIEW_S = 1.8      # RULES 25: a view of the code's own safe shot stands at most so long, and is never a bare camera move

def _safe_clock_shot(group, rows, times, sheets_list, follows_order=False, act=False, face=False):
    idxs = group["lines"]; grows = [rows[i] for i in idxs]
    who = next((str(r.get("who") or "").strip().lower() for r in grows if str(r.get("who") or "").strip()), "")
    if not who or not any(s.get("kind") in ("figure", "move") and str(s.get("of") or "").lower() == who for s in sheets_list or []):
        cands = [str(s.get("of") or "").lower() for s in sheets_list or [] if s.get("kind") == "figure"]
        hit = next((c for c in sorted(cands, key=len, reverse=True) if c and _word_in(c, " ".join(_texts(r) for r in grows))), None)
        who = hit or who
    place_field = None
    for r in grows:
        for s in sheets_list or []:
            if s.get("kind") == "place" and not _is_moment(s) and str(s.get("of") or "").lower() == str(r.get("place") or "").strip().lower() and s.get("fields"):
                place_field = s["fields"][0]["name"]; break
        if place_field: break
    if not place_field:
        for s in sheets_list or []:
            if s.get("kind") == "place" and not _is_moment(s) and s.get("fields"): place_field = s["fields"][0]["name"]; break
    back = [{"place": place_field}] if place_field else [{"piece": "sky" if "sky" in PIECES else sorted(PIECES)[0], "cover": True}]
    secs = round(float(group["t1"]) - float(group["t0"]), 3)
    fig = next((s for s in sheets_list or [] if s.get("kind") == "figure" and str(s.get("of") or "").lower() == who and s.get("fields")), None)
    mov = next((s for s in sheets_list or [] if s.get("kind") == "move" and str(s.get("of") or "").lower() == who and s.get("fields")), None)
    fc = next((s for s in sheets_list or [] if s.get("kind") == "faces" and str(s.get("of") or "").lower() == who and s.get("fields")), None)
    deed = any(_deed(r) for r in grows)
    grow_text = " ".join(_texts(r) for r in grows); run_hit = _run_hit(grow_text) and not FREE_RE.search(grow_text)
    stride_sheet = _stride_sheet(sheets_list, being=who); used_stride = False
    n = max(1, math.ceil(secs / SAFE_VIEW_S - 1e-9)); view = secs / n
    size = "waist" if run_hit else "whole"
    pair = lambda names, v: {"poses": names, "when": [0, round(v / 2, 3)], **({"size": "waist"} if run_hit else {})}
    figure = []      # the ways the figure is shown, taken in turn
    if stride_sheet and run_hit:
        figure = [lambda v: {"stride": str(stride_sheet.get("id") or ""), "from": [0.25, 0.92], "to": [0.7, 0.92], "size": "whole", "pace": _pace_of(grow_text)}]; used_stride = True
    elif (deed or act) and mov and len(mov["fields"]) >= 4:
        names = [f["name"] for f in mov["fields"][:4]]
        figure = [lambda v: pair(names[:2], v), lambda v: pair(names[2:], v)] if n > 1 else [lambda v: {"poses": names, "when": [round(max(0.0, v - .1) * j / 3, 3) for j in range(4)]}]
    elif fig and len(fig["fields"]) >= 2:
        figure = [lambda v: pair([f["name"] for f in fig["fields"][:2]], v)]
    elif fig or mov:
        one = (fig or mov)["fields"][0]["name"]
        figure = [lambda v: {"alive": one, "size": size, "at": "centre"}]
        if not fc: figure = []      # RULES 25: a figure that cannot change does not stand under a moving camera
    if fc and (figure or face): figure.append(lambda v: {"face": fc["fields"][0]["name"], "speaks": False})
    if face and fc: figure = figure[::-1]
    still = figure and all("poses" not in f(view) and "stride" not in f(view) for f in figure[:1])
    if n == 1 and len(figure) > 1 and still: n, view = 2, secs / 2      # RULES 25: the face comes inside the shot
    wet = re.search(r"\b(sea|ocean|waves?|water|river|lake|harbou?r|rain|storm)\b", grow_text.replace("_", " "), re.I)
    bare = [{"piece": "drops" if wet else "embers", "at": [0.5, 0.7], "t0": 0.0}] if not figure else []      # K12: dust is taken out of a painted place, and a bare push over a still painting was left
    camera = "still" if used_stride else ("slide" if run_hit else "push")
    views = [{"layers": back + ([figure[k % len(figure)](view)] if figure else [dict(x) for x in bare]), "secs": round(view, 3), "camera": camera if k % 2 == 0 else "push"} for k in range(n)]
    layers = views[0]["layers"]
    hits = [h for h in _derived_hits(idxs, rows, times) if float(group["t0"]) - 1e-9 <= h["t"] <= float(group["t1"]) + 1e-9]
    shot = {"safe": True, "n": 0, "lines": [rows[i].get("n", i + 1) for i in idxs], "t0": float(group["t0"]), "t1": float(group["t1"]), "secs": secs,
            "layers": layers, "camera": camera, "words": _speaker(grows[0]) if grows else "", "hits": hits}
    if len(views) > 1:      # RULES 25: each view at most SAFE_VIEW_S
        views[-1]["secs"] = round(secs - sum(v["secs"] for v in views[:-1]), 3); shot["cuts"] = views; del shot["layers"]
    if fits_on():
        fl = next((str(r.get("feel") or "").strip().lower() for r in grows if str(r.get("feel") or "").strip().lower() in FEELS), "")
        wh = next((str(r.get("whose") or "").strip() for r in grows if str(r.get("whose") or "").strip()), "")
        shot.update({"feel": fl or "awe", "whose": wh or who or "nobody"})
    if follows_order: shot["held"] = 0.5
    return shot


def _read_clock_shots(d, rows, times, line_idxs, n_start, sheets_list=None):
    """M15: each shot is put right by code and read on its own; one that still cannot be read is left out (its lines are asked for again alone)."""
    from whatifs import paintform as PF
    d = PF.bools(d); raw = PF.shot_list(d)
    if not isinstance(raw, list) or not raw: raise ValueError("the clock shots are no list")
    ix = PF.Sheets(sheets_list); out, why = [], []
    for k, s in enumerate(raw):
        try:
            if not isinstance(s, dict): raise ValueError("a clock shot is no table")
            s = dict(s, n=PF.num(s.get("n", n_start + k)))
            t0, t1 = PF.num(s.get("t0")), PF.num(s.get("t1"))
            lines = s.get("lines") if isinstance(s.get("lines"), list) else [s.get("lines")]
            lines = [x for x in (PF.num(v) for v in lines) if isinstance(x, int) and not isinstance(x, bool)]
            told = [x - 1 for x in lines if 0 < x <= len(times)]
            if told and not PF.is_num(t0): t0 = times[told[0]][0]
            if told and not PF.is_num(t1): t1 = times[told[-1]][1]
            if not lines and PF.is_num(t0) and PF.is_num(t1): lines = [i + 1 for i, (a, b) in enumerate(times) if min(b, t1) - max(a, t0) > .05][:2]
            if line_idxs and lines and PF.is_num(t0) and PF.is_num(t1) and not any(x - 1 in line_idxs for x in lines):
                if t0 >= times[line_idxs[-1]][1] or t1 <= times[line_idxs[0]][0]: continue      # a shot of another part: not this answer's to give
            s.update(t0=t0, t1=t1, lines=lines)
            row = rows[told[0]] if told and told[0] < len(rows) else {}
            out.append(_clock_shot_of(PF.form_shot(s, ix, row, round(t1 - t0, 3) if PF.is_num(t0) and PF.is_num(t1) else None)))
        except (ValueError, KeyError, TypeError, AttributeError, IndexError) as e: why.append(str(e))
    if not out: raise ValueError(why[0] if why else "the clock shots are no list")
    return sorted(out, key=lambda s: (s["t0"], s["n"]))


def _clock_shot_of(s):
        if not isinstance(s.get("n"), int) or isinstance(s.get("n"), bool): raise ValueError("a clock shot has no number")
        if not isinstance(s.get("lines"), list) or not s["lines"] or any(not isinstance(x, int) or isinstance(x, bool) for x in s["lines"]):
            raise ValueError(f"shot {s.get('n')}: lines are no list of line numbers")
        t0, t1 = s.get("t0"), s.get("t1")
        if not isinstance(t0, (int, float)) or isinstance(t0, bool) or not isinstance(t1, (int, float)) or isinstance(t1, bool):
            raise ValueError(f"shot {s.get('n')}: t0 and t1 are no seconds")
        cuts = [_norm_cut(c) for c in s["cuts"]] if isinstance(s.get("cuts"), list) and s.get("cuts") else None
        if cuts:
            hs = _holds(s)
            if hs:
                for c in cuts:
                    if not _holds(c): c.update(hs)
            if "look_at" in s:
                for c in cuts:
                    if "look_at" not in c: c["look_at"] = copy_layers(s["look_at"])
        layers = s.get("layers") if isinstance(s.get("layers"), list) and s.get("layers") else (cuts[0]["layers"] if cuts else None)
        if not layers: raise ValueError(f"shot {s.get('n')}: layers are empty")
        _check_layer_tables(layers, s.get("n"))
        if cuts:
            for c in cuts: _check_layer_tables(c["layers"], s.get("n"))
        secs = float(s["secs"]) if isinstance(s.get("secs"), (int, float)) and not isinstance(s.get("secs"), bool) else round(float(t1) - float(t0), 3)
        return {"n": s["n"], "lines": list(s["lines"]), "t0": round(float(t0), 3), "t1": round(float(t1), 3), "secs": round(float(secs), 3),
                    "layers": copy_layers(layers), "camera": s.get("camera") or (cuts[0]["camera"] if cuts else None),
                    "words": s.get("words") if isinstance(s.get("words"), str) else "",
                    **({"hits": copy_layers(s["hits"])} if "hits" in s else {}),
                    **{k: copy_layers(s[k]) for k in _CAUSE_KEYS if k in s},
                    **({"feel": s["feel"]} if isinstance(s.get("feel"), str) else {}),
                    **({"whose": s["whose"]} if isinstance(s.get("whose"), str) else {}),
                    **({"look_at": copy_layers(s["look_at"])} if "look_at" in s else {}),
                    **({"cuts": cuts} if cuts else {}),
                    **({"size": s["size"]} if "size" in s else {}), **_holds(s),
                    **({"light": s["light"]} if "light" in s else {})}


def clock_shot_faults(shots_list, paper, times=None, sheets_list=None, clock=None, interval=None, line_idxs=None, n_start=1, prev_shot=None, with_look=True, before=None):
    """What clock shots as written break, each line "shot n: ...": coverage of the film's time without a gap or overlap in order, secs against t0/t1, a shot covering more than a line, part of a long line or two short lines, a long line taken whole, hits missing, outside the shot or outside our sound names, cuts too long for their minute, the layer laws, a strike/climax/moment line with no move or poses, an order with no held breath half a second at its end, a shot showing a third thing its lines do not say or leave unsaid, and (for the whole film) the whole look under its floors."""
    rows = _paper_shots(paper)
    if times is None: times = _line_times(rows, clock)
    _by, kind, sheet_of = _field_maps(sheets_list); sheet_by, index_of = _pose_maps(sheets_list); F = []
    if not isinstance(shots_list, list): return ["the shots are no list"]
    shots = sorted([s for s in shots_list if isinstance(s, dict)], key=lambda s: (float(s.get("t0")) if isinstance(s.get("t0"), (int, float)) else 0.0, s.get("n") if isinstance(s.get("n"), int) else 0))
    if not shots: return ["shot %d: there are no shots" % (n_start or 1)]
    lo = float(interval[0]) if interval else 0.0
    hi = float(interval[1]) if interval else (float(times[-1][1]) if times else 0.0)
    want_idxs = list(range(len(rows))) if line_idxs is None else list(line_idxs)
    orders = _order_ns(rows)
    last_shown = {}; prev_view = None
    if prev_shot:
        pv = views_of(prev_shot)
        if pv: prev_view = pv[-1]
    covered = []
    quiet = {"prev": False, "heard_at": None}
    for pos, s in enumerate(shots):
        n = s.get("n"); t0, t1, secs = s.get("t0"), s.get("t1"), s.get("secs")
        exp_n = (n_start or 1) + pos
        if n != exp_n: F.append(f"shot {n}: shots are out of order or misnumbered, expected shot {exp_n}")
        if not isinstance(t0, (int, float)) or not isinstance(t1, (int, float)):
            F.append(f"shot {n}: t0 and t1 are no seconds"); continue
        if pos == 0 and abs(float(t0) - lo) > 0.02:
            F.append(f"shot {n}: starts at {float(t0):g} s but the film time to cover starts at {lo:g} s: a gap or overlap")
        if pos > 0:
            prev_t1 = shots[pos - 1].get("t1")
            if isinstance(prev_t1, (int, float)) and abs(float(t0) - float(prev_t1)) > 0.02:
                F.append(f"shot {n}: starts at {float(t0):g} s but shot {shots[pos - 1].get('n')} ends at {float(prev_t1):g} s: a gap or overlap")
        if pos == len(shots) - 1 and abs(float(t1) - hi) > 0.02:
            F.append(f"shot {n}: ends at {float(t1):g} s but the film time to cover ends at {hi:g} s: a gap or overlap")
        if isinstance(secs, (int, float)) and abs(float(secs) - (float(t1) - float(t0))) > 0.02:
            F.append(f"shot {n}: secs {float(secs):g} is not {float(t1) - float(t0):g} s from its t0 to t1")
        if not s.get("cuts") and isinstance(secs, (int, float)) and float(secs) > 7 + 1e-9:
            F.append(f"shot {n}: secs {float(secs):g} is over 7 s: split a long line into parts")
        idxs = []
        for ln in s.get("lines") or []:
            idxs.append(ln - 1 if isinstance(ln, int) and not isinstance(ln, bool) else -1)
        if not idxs or any(i not in want_idxs for i in idxs):
            F.append(f"shot {n}: its lines {s.get('lines')} are not lines of this part of the film")
        acts = acts_on() and isinstance(secs, (int, float)) and float(secs) <= ACT_MOST_S + .05
        if len(idxs) > (4 if acts else 2): F.append(f"shot {n}: covers {len(idxs)} lines, at most {'four' if acts else 'two'} lines a shot")
        if acts and any(b - a != 1 for a, b in zip(idxs, idxs[1:])): F.append(f"shot {n}: its two lines are not neighbours in order")
        if len(idxs) == 2 and not acts:
            if idxs[1] - idxs[0] != 1: F.append(f"shot {n}: its two lines are not neighbours in order")
            for i in idxs:
                if 0 <= i < len(times) and round(times[i][1] - times[i][0], 3) > SHORT_LINE_S:
                    F.append(f"shot {n}: covers two lines but line {i + 1} is not short ({round(times[i][1] - times[i][0], 3):g} s)")
        if len(idxs) == 1 and 0 <= idxs[0] < len(times):
            i = idxs[0]; ldur = round(times[i][1] - times[i][0], 3)
            whole = float(t0) <= times[i][0] + 0.02 and float(t1) >= times[i][1] - 0.02
            partial = (float(t0) > times[i][0] + 0.02 or float(t1) < times[i][1] - 0.02) and float(t0) < times[i][1] and float(t1) > times[i][0]
            if ldur > LONG_LINE_S and whole:
                F.append(f"shot {n}: line {i + 1} is long ({ldur:g} s): split it into parts, never take it whole")
            if partial and ldur < SPLIT_LINE_S:
                F.append(f"shot {n}: covers only part of line {i + 1}, which is not long: a shot covers a whole line, part of a line of 2.4 s or more, or two short ones")
            if float(t1) <= times[i][0] or float(t0) >= times[i][1]:
                F.append(f"shot {n}: does not cover line {i + 1} at all")
        covered += [i for i in idxs if i in want_idxs]
        F += _hits_faults(s, n, float(t0), float(t1), require=True)
        F += _cut_faults(s, n, float(t0), clip=True)
        F += _held_faults(s, n, float(t0))
        has_cuts = isinstance(s.get("cuts"), list) and bool(s.get("cuts"))
        say_all = " ".join(str(rows[i].get("say") or "") for i in idxs if 0 <= i < len(rows))
        v_at = 0.0
        for vi, v in enumerate(views_of(s)):
            if not isinstance(v, dict):
                F.append(f"shot {n}: a view is no table"); continue
            F += _view_faults(v, n, kind, sheet_of, sheet_by, index_of, last_shown, cut_no=(vi + 1 if has_cuts else None), words=" ".join(_texts(rows[i]) for i in idxs if 0 <= i < len(rows)), sheets_list=sheets_list,
                              hits=s.get("hits"), start0=float(t0) + v_at, say_words=say_all, quiet_state=quiet, marked=any(_view_marked(None, False, rows[i]) for i in idxs if 0 <= i < len(rows)), clip=True)
            if prev_view is not None and _main(v) is not None and _main(v) == _main(prev_view) and _size_of(v) is not None and _size_of(v) == _size_of(prev_view):
                F.append(f"shot {n}: same main field and size as the view before; change the size or the field")
            for l in v.get("layers") or []:
                if isinstance(l, dict):
                    for f in (l.get("alive"), l.get("face")):
                        if isinstance(f, str) and sheet_of.get(f): last_shown[sheet_of[f]] = f
                    if isinstance(l.get("poses"), list):
                        for f in l["poses"]:
                            if isinstance(f, str) and sheet_of.get(f): last_shown[sheet_of[f]] = f
            if isinstance(v.get("secs"), (int, float)) and not isinstance(v.get("secs"), bool): v_at += float(v["secs"])
            prev_view = v
        grows = [rows[i] for i in idxs if 0 <= i < len(rows)]
        if any(_deed(r) for r in grows):
            has_poses = any(isinstance(v, dict) and any(isinstance(l, dict) and "poses" in l for l in v.get("layers") or []) for v in views_of(s))
            has_move = any(kind.get(f) == "move" for v in views_of(s) if isinstance(v, dict) for l in v.get("layers") or [] if isinstance(l, dict) for f in _layer_fields(l)) or any(isinstance(l, dict) and "stride" in l for v in views_of(s) if isinstance(v, dict) for l in v.get("layers") or [])
            has_moment = any(_is_moment_view(v, _moment_fields(sheets_list)) for v in views_of(s))
            if not has_poses and not has_move and not has_moment:
                F.append(f"shot {n}: a strike, climax or moment line gets a move sheet or poses")
        after = next((x for x in shots if isinstance(x.get("t0"), (int, float)) and isinstance(s.get("t0"), (int, float)) and x["t0"] > s["t0"]), None)      # the breath belongs to the shot after the order; on the order's own shot it is taken too
        if any(rows[i].get("n") in orders for i in idxs if 0 <= i < len(rows)) and max(_tremble(s), _tremble(after) if after else 0, _tremble(views_of(after)[0]) if after and views_of(after) else 0) < HELD_MIN:
            F.append(f"shot {n}: an order spoken aloud ends on a held breath of half a second: the picture of the next shot stands still (held 0.5 is missing there; old papers say tremble)")
        blob = " ".join(_texts(r) + " " + str(r.get("who") or "") + " " + str(r.get("place") or "") + " " + " ".join(_line_sounds(r)) for r in grows).lower()
        toks = {w for w in re.findall(r"[a-z0-9]+", blob) if len(w) >= 3}
        if grows and blob.strip():
            for v in views_of(s):
                if not isinstance(v, dict): continue
                for l in v.get("layers") or []:
                    if not isinstance(l, dict) or "piece" in l: continue
                    for f in _layer_fields(l):
                        sh = sheet_by.get(f)
                        if sh is None: continue
                        ftext = next((str(x.get("text") or "") for x in sh.get("fields") or [] if x.get("name") == f), "")
                        cand = {w for w in re.findall(r"[a-z0-9]+", (f + " " + ftext).lower()) if len(w) >= 3}
                        related = _word_in(sh.get("of"), blob) or (str(sh.get("of") or "").lower() in ("you", "hero") and bool(toks & {"you", "your", "yours", "yourself"})) or f.lower() in blob or any(w in toks for w in cand)
                        if not related:
                            F.append(f"shot {n}: field '{f}' shows a third thing its lines do not say or leave unsaid")
    if sorted(set(covered)) != sorted(set(want_idxs)):
        missing = [i + 1 for i in sorted(set(want_idxs) - set(covered))]
        extra = [i + 1 for i in sorted(set(covered) - set(want_idxs))]
        if missing: F.append(f"shot {shots[-1].get('n')}: line {missing[0]} is covered by no shot")
        if extra: F.append(f"shot {shots[-1].get('n')}: line {extra[0]} is covered twice")
    whole_film = (not line_idxs) or set(line_idxs) == set(range(len(rows)))
    by_n = {}
    for s in shots:
        idxs = [ln - 1 if isinstance(ln, int) and not isinstance(ln, bool) else -1 for ln in s.get("lines") or []]
        by_n[s.get("n")] = [rows[i] for i in idxs if 0 <= i < len(rows)]
    F += _fits_faults(shots, by_n, sheets_list)
    earlier = [x for x in before or () if isinstance(x, dict)]      # the parts already told: the film has one first deed
    for x in earlier:
        by_n.setdefault(x.get("n"), [rows[ln - 1] for ln in x.get("lines") or [] if isinstance(ln, int) and 0 < ln <= len(rows)])
    here = {str(x.get("n")) for x in shots}
    F += [f for f in _cause_faults(earlier + shots, by_n, sheets_list) if f.split(":")[0].replace("shot ", "") in here]
    F += _twice_faults(shots, by_n, sheets_list, before)
    F += _force_film_faults(shots)
    if whole_film: F += _camera_film_faults(_camera_views(shots, by_time=True), origin=lo, end=hi)
    if with_look and whole_film: F += look_faults(shots_list, sheets_list)
    return F




def _clock_system(sheets_list, notes=None):
    return (shots_system(sheets_list, notes, clip=True) + "\nSTEP: THE CLOCK. Every shot names the lines it covers, \"lines\": [their numbers], and its own \"t0\" and \"t1\" in film seconds; the times in when, at, t0 and t1 of a LAYER count from the start of its shot (or its cut). Each line has t0 and t1 from the voices; where the next line starts half a second or more after a t1, the voice is silent for the DEED: its blow (piece hit and its loudest sound) lands right at that t1, and the picture acts on until the next line. " + ("A shot covers the two to four neighbouring lines that tell its act, one line, or a part of a line of 2.4 s or more, up to 5 s in all; a line over 7 s is always split. " if acts_on() else
            "A shot covers one line, a part of a line of 2.4 s or more, or two neighbouring lines that are each under 3.5 s, never more; a line over 7 s is always split. ") +
            "Shots cover the film's time from its first second to the last line's end without a gap, in order, to the picture. The shot after an order spoken aloud begins with a short held breath "
            "(\"held\": 0.3 to 0.5 on that next shot; for twice that time it takes no cut, no pose change and no hit: the picture stands and then catches up). A shot shows what its lines say or leave unsaid, never a third thing (whoever the line speaks of is none: your, yourself = you). A shot of dread, fear, shock, rage or grief takes no field whose text says calm, smiling, relaxed, cheerful or cute. A strike, climax or moment line gets poses from a move sheet or a figure sheet. "
            "Shots are numbered in order from the first number given; secs is t1 less t0; every line is covered, by only the lines given here. "
            "Every shot says hits, t in film seconds and what one sound name. Cuts share the shot's seconds and sound; no single view over " + ("5 s. " if acts_on() else "3.5 s in the first minute, 5 s after. ") +
            "Each shot names the words it shows and the deed at its height; cut on the word that names the new thing. The words and their times come from the voice and no shot changes them.\n")


TASTE = (CAUSE_NOTE, CROWD_NOTE, TWICE_NOTE, "force layer", "a crowded picture", "covers only part of line", "covers two lines but", "shows a third thing", "same main field and size", "contradicts a field that says", "is not with a '", "its picture is held and then", "held breath", "a strike, climax or moment line",
         "whose is missing", "whose '", "sunny, clear or holiday", "no single view over", "a travelling move is", "speaking more than three words", "over 4 s with no second", "nothing acts or reacts", "at most two lines a shot", "split it into parts",
         "(pose)", "(eye)", "is outside the shot", "hits are missing", "a gap or overlap", "from its t0 to t1", "two lines are not neighbours", "does not cover line", "not lines of this part", "punch needs", "follow needs", "in a row", "of film", "over 7 s", "quiet view")


def _spare_only(fault):
    """A note that alone is asked again only from spare money."""
    return any(w in fault for w in (CAUSE_NOTE, CROWD_NOTE, TWICE_NOTE))


def taste(fault):
    """Is this fault about how a shot is told (asked about once, then a note), and not about whether it can be drawn at all?"""
    return any(w in fault for w in TASTE)


def _hole(kept, t0, t1):
    """The longest stretch of t0..t1 that no kept shot covers, or None when it is short enough for the neighbours to close."""
    free, at = [], t0
    for k in sorted(kept, key=lambda s: float(s["t0"])):
        a, b = float(k["t0"]), float(k["t1"])
        if b <= at or a >= t1: continue
        if a > at: free.append((at, a))
        at = max(at, b)
    if at < t1: free.append((at, t1))
    big = max(free, key=lambda f: f[1] - f[0], default=None)
    return (round(big[0], 3), round(big[1], 3)) if big and (big[1] - big[0] >= 1.2 or big[1] - big[0] >= .9 * (t1 - t0)) else None


def _stretch(s, t0, t1):
    """The same shot over t0..t1: its seconds, its cuts, its layer times and its hits go with it."""
    s = dict(s); old = float(s["t1"]) - float(s["t0"]); new = round(t1 - t0, 3); s["t0"], s["t1"], s["secs"] = round(t0, 3), round(t1, 3), new
    if isinstance(s.get("cuts"), list) and s["cuts"] and all(isinstance(c, dict) and isinstance(c.get("secs"), (int, float)) for c in s["cuts"]):
        total = sum(float(c["secs"]) for c in s["cuts"]); s["cuts"] = [dict(c) for c in s["cuts"]]
        if total > 0 and abs(total - new) > .001:
            for c in s["cuts"][:-1]: c["secs"] = round(float(c["secs"]) * new / total, 3)
            s["cuts"][-1]["secs"] = max(.05, round(new - sum(c["secs"] for c in s["cuts"][:-1]), 3))
    elif new < old - .001:
        for l in s.get("layers") or []:
            if isinstance(l, dict) and isinstance(l.get("when"), list) and l["when"] and all(isinstance(w, (int, float)) and not isinstance(w, bool) for w in l["when"]) and max(l["when"]) > new - .15: l["when"] = [round(float(w) * new / old, 3) for w in l["when"]]
    if isinstance(s.get("hits"), list): s["hits"] = [{**h, "t": round(min(max(float(h["t"]), t0), t1 - .05), 3)} if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) and not isinstance(h.get("t"), bool) and t0 - .6 <= h["t"] <= t1 + .6 else h for h in s["hits"]]
    return s


def _close_up(shots):
    """Shots in the film's order without gap or overlap: the next one's start (it stands on a word) decides; a shot that lies wholly under another goes."""
    out = []
    for s in sorted(shots, key=lambda s: (float(s["t0"]), float(s["t1"]))):
        if out and float(s["t0"]) - float(out[-1]["t0"]) < .25:
            if float(s["t1"]) <= float(out[-1]["t1"]) + .02: continue
            s = _stretch(s, float(out[-1]["t1"]), float(s["t1"])) if float(s["t1"]) - float(out[-1]["t1"]) >= .5 else None
            if s is None: continue
        out.append(s)
    for a, b in zip(range(len(out)), range(1, len(out))):
        if abs(float(out[a]["t1"]) - float(out[b]["t0"])) > .001: out[a] = _stretch(out[a], float(out[a]["t0"]), float(out[b]["t0"]))
    return out


def tidy_clock(shots, rows, times, interval, n_start):
    """What needs no second asking is put right by code: order, numbers, seconds, small gaps and overlaps, a hit a little outside its shot, the lines a shot really lies over."""
    good = [s for s in shots or [] if isinstance(s, dict) and all(isinstance(s.get(k), (int, float)) and not isinstance(s.get(k), bool) for k in ("t0", "t1")) and s["t1"] - s["t0"] > .05]
    if not good or len(good) != len(shots): return shots
    lo, hi = float(interval[0]), float(interval[1]); good.sort(key=lambda s: (float(s["t0"]), float(s["t1"]))); out = []
    for i, s in enumerate(good):
        t0, t1 = float(s["t0"]), float(s["t1"])
        if i == 0 and abs(t0 - lo) <= 1.2: t0 = lo
        if i == len(good) - 1 and abs(t1 - hi) <= 1.2: t1 = hi
        if i + 1 < len(good) and abs(float(good[i + 1]["t0"]) - t1) <= 1.2 and float(good[i + 1]["t0"]) - t0 > .3: t1 = float(good[i + 1]["t0"])
        if t1 - t0 <= .05: return shots
        s = _stretch(s, t0, t1); s["n"] = n_start + i
        over = [k + 1 for k, (a, b) in enumerate(times) if min(b, t1) - max(a, t0) > min(.35, .5 * (b - a))]
        have = [x for x in s.get("lines") or [] if isinstance(x, int)]; act = acts_on() and t1 - t0 <= ACT_MOST_S + .05      # an act may tell up to four lines: they are its own when it lies over them
        if over and (not set(have) & set(over) or len(have) > 2 and not (act and have == over[:4])): s["lines"] = over[:4 if act else 2]
        out.append(s)
    return out


class Kept:
    """The shot answers of one film, one for each part and ask: what was received is never asked again; an ask that was out when two jobs died is not sent a third time."""
    def __init__(self, store, save, tag=""): self.store, self.save, self.tag = store, save, tag

    def ask(self, key, rows, sight, out=False):
        """out = an order of this very ask is out: reading it is no asking."""
        k = f"{self.tag}{key}|{hashlib.md5(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:10]}"
        was = self.store.get(k) or {}
        if "shots" in was: return copy.deepcopy(was["shots"])
        sent = int(was.get("sent") or 0)
        if sent >= 2 and not out: raise CW.Held("two jobs died while this was asked: it is not asked a third time")
        self.store[k] = {"sent": sent + 1}; self.save()      # written down before it leaves
        try: got = sight()
        except Exception:
            self.store[k] = was; self.save(); raise      # no job died: the mark is taken back
        self.store[k] = {"shots": copy.deepcopy(got)}; self.save()
        return got


def _shots_clock(paper, sheets_list, clock, purse=None, ask=None, book=None, notes=None, answers=None, only=None, stands=None):
    rows = _paper_shots(paper); times = _line_times(rows, clock); groups = _clock_groups(rows, times)
    parts = []; cur = []; cur_lines = 0
    for g in groups:
        if cur and cur_lines + len(g["lines"]) > PART_LINES: parts.append(cur); cur = []; cur_lines = 0
        cur.append(g); cur_lines += len(g["lines"])
    if cur: parts.append(cur)
    purse = _purse(purse); ask = ask or CW._door; system = _clock_system(sheets_list, notes) + DIR.planner_note(rows)
    from whatifs import eyelaws as EY
    def make():
        out = []; mends = []
        def say_by(shots_list):
            return {s.get("n"): " ".join(str(rows[ln - 1].get("say") or "") for ln in s.get("lines") or [] if isinstance(ln, int) and 0 < ln <= len(rows)) for s in shots_list or [] if isinstance(s, dict)}
        def mend_known(shots_list, unknown=False):
            fixed, mm = _mend_moments(shots_list, sheets_list, ACT_MOST_S if acts_on() else MOMENT_MAX_S); mends.extend(mm)
            fixed, cm = _mend_cameras(fixed, by_time=True, include_unknown=unknown, say_by_n=say_by(fixed)); mends.extend(cm); return fixed
        for pi, part in enumerate(parts):
            idxs = [i for g in part for i in g["lines"]]
            if only is not None and not set(only) & set(idxs):      # a part nobody named: its shots stand, nothing is asked
                out += [copy.deepcopy(s) for s in stands or () if isinstance(s, dict) and (s.get("lines") or [0])[0] - 1 in idxs]
                continue
            part_rows = [dict(rows[i], line=i + 1, t0=times[i][0], t1=times[i][1]) for i in idxs]
            interval = (float(part[0]["t0"]), float(part[-1]["t1"])); n_start = (out[-1]["n"] + 1) if out else 1
            prompt = "THE SCRIPT LINES WITH THEIR TIMES (t0/t1 in film seconds)\n" + json.dumps(part_rows)
            if out: prompt += "\nTHE LAST TWO SHOTS BEFORE\n" + json.dumps(out[-2:])
            prompt += "\nTHE SHEETS\n" + json.dumps(sheets_list or []) + _misfit_note()
            if hasattr(purse, "keep_for"): purse.keep_for(len(parts) - pi - 1)      # the parts after this one, at usual
            money = _PaintPurse(purse)
            send = lambda pr: CW.ask_read(money, ask, SHOTS_STEP, system, pr, lambda d: _read_clock_shots(d, rows, times, idxs, n_start, sheets_list))
            def sight(pr, what="first"):
                if answers is None: return send(pr)
                got = answers.ask(f"{idxs[0]}-{idxs[-1]}|{what}", part_rows, lambda: send(pr))
                money.answered = True      # an answer kept by an earlier job was an answer too: what it cost is a note
                return got
            first = None
            try: first = sight(prompt)
            except CW.Held as e:
                if str(e).startswith("money:") and not out: raise      # a later part the money refuses leaves the paid parts standing
                log(f"painted shots part {pi + 1} of {len(parts)} not asked: {scrub(e)[:160]}", "WARN")
            if first is not None:
                first = mend_known(tidy_clock(first, rows, times, interval, n_start))
                faults = clock_shot_faults(first, rows, times, sheets_list, interval=interval, line_idxs=idxs, n_start=n_start,
                                           prev_shot=(out[-1] if out else None), with_look=(len(parts) == 1), before=out)
                faults += EY.shot_faults(out + first, sheets_list, rows, numbers={s.get("n") for s in first if isinstance(s, dict)})
                spare = getattr(purse, "note_room", None)
                if faults and all(EY.MARK in f for f in faults) and not (spare is not None and spare()):      # code mends a law of the eye itself: a second ask for it alone is bought from spare money only
                    log(f"painted shots part {pi + 1}: the laws of the eye are mended by code, the film's money is kept", "INFO")
                elif faults and spare is not None and all(_spare_only(f) or EY.MARK in f for f in faults) and not spare():      # 29 Dec 2026: the cause law alone is asked again only from spare money; else it is a note at once (it cost a mended film its loud covers)
                    log(f"painted shots part {pi + 1}: the cause, a crowd or a repeat is not asked again, the film's money is kept for its check and covers", "INFO")
                elif faults:
                    from whatifs import paintform as PF
                    try: first = PF.merge_clock(first, sight(prompt + "\nYOUR SHOTS\n" + json.dumps(first) + "\nMEND THESE SHOTS (change only what is named; give back ONLY the shots named here, each whole with its own n, lines, t0 and t1):\n" + "\n".join(faults), "mend"))      # M15: the wrong shots alone
                    except CW.Held as e:      # no second answer: the paid first one is kept, only what cannot be drawn becomes safe
                        log(f"painted shots part {pi + 1} is not asked again: {scrub(e)[:160]}", "WARN")
                    row_of = lambda x: rows[x["lines"][0] - 1] if x.get("lines") and 0 < x["lines"][0] <= len(rows) else {}
                    first = mend_known(PF.settle_shots(tidy_clock(first, rows, times, interval, n_start), sheets_list, row_of))
                faults = clock_shot_faults(first, rows, times, sheets_list, interval=interval, line_idxs=idxs, n_start=n_start,
                                           prev_shot=(out[-1] if out else None), with_look=(len(parts) == 1), before=out)
                faults += EY.shot_faults(out + first, sheets_list, rows, numbers={s.get("n") for s in first if isinstance(s, dict)})
                bad = {int(m.group(1)) for f in faults if not taste(f) and "is covered by no shot" not in f for m in [re.match(r"shot (\d+):", f)] if m}      # M15: a line no shot covers costs no other shot (the hole is filled below); a matter of taste was asked about once
                if faults: log(f"painted shots, notes after the mend: {len([f for f in faults if taste(f)])} of taste, {len(bad)} shot(s) that cannot be drawn: " + "; ".join(faults[:3])[:300], "INFO")
                rep = look_report(first, sheets_list); mfields = _moment_fields(sheets_list)
                act_named = {s["n"] for s in first if rep["acting_pct"] < ACTING_MIN and not any(isinstance(v, dict) and _acts(v, mfields) for v in views_of(s))} if len(parts) == 1 else set()
                _b2, kind2, _o2 = _field_maps(sheets_list)
                face_named = {s["n"] for s in first if rep["face_pct"] < FACE_MIN and not _shot_has_face(s, kind2)} if len(parts) == 1 else set()
                kept = []
                for s in first:
                    if s["n"] in bad: continue
                    s2 = dict(s); s2["words"] = _speaker(rows[s["lines"][0] - 1]) if s.get("lines") else s.get("words", "")
                    kept.append(s2)
                orders = _order_ns(rows)
                for g in part:
                    hole = _hole(kept, float(g["t0"]), float(g["t1"]))      # only what no kept shot covers: a line told in two shots, or two lines cut otherwise than code groups them, is told
                    if not hole: continue
                    g = {**g, "t0": hole[0], "t1": hole[1]}
                    safe = _safe_clock_shot(g, rows, times, sheets_list,
                                            follows_order=any(rows[i].get("n") in orders for i in g["lines"]),
                                            act=bool(act_named), face=bool(face_named))
                    kept.append(safe)
                kept = _close_up(kept)
                for j, s in enumerate(kept): s["n"] = n_start + j
                out += kept
            else:
                orders = _order_ns(rows); kept = []
                for g in part:
                    safe = _safe_clock_shot(g, rows, times, sheets_list, follows_order=any(rows[i].get("n") in orders for i in g["lines"]))
                    safe["n"] = n_start + len(kept); kept.append(safe)
                out += kept
        out = EY.mend_shots(mend_known(out, unknown=True), sheets_list, rows)
        _log_cam_mend(mends)
        return out
    return book.get(SHOTS_STEP, purse, make) if book else make()


def shots_missing(paper, sheets_list, shots_list, missing, purse=None, ask=None, clock=None, notes=None):
    """M15b: the shots at the places missing, asked alone with the plain list of what is missing, once (at most PART_LINES in one ask, as the
    first time). {place: shot} of those that can be drawn; an answer that cannot be read gives none. Money or a silent service raises where
    nothing was answered yet; later it keeps what was."""
    rows = _paper_shots(paper); purse = _purse(purse); ask = ask or CW._door
    missing = [i for i in missing if 0 <= i < len(shots_list)]
    out = {}
    for k in range(0, len(missing) if on() else 0, PART_LINES):
        try: out.update(_missing_part(rows, sheets_list, shots_list, missing[k:k + PART_LINES], purse, ask, clock, notes))
        except RuntimeError as e:      # money or a service (Held and Away are both of this kind): what is answered and paid stays
            if not out: raise
            log(f"painted shots: the next part of the missing ones was not asked ({scrub(e)[:120]})", "WARN"); break
    return out


def _missing_part(rows, sheets_list, shots_list, missing, purse, ask, clock, notes):
    from whatifs import models as M, paintform as PF
    times = _line_times(rows, clock) if clock is not None else []
    lines_of = lambda s: [x - 1 for x in s.get("lines") or [s.get("n")] if isinstance(x, int) and 0 < x <= len(rows)]
    idxs = sorted({k for i in missing for k in lines_of(shots_list[i])})
    told = [dict(rows[k], line=k + 1, **({"t0": times[k][0], "t1": times[k][1]} if times else {})) for k in idxs]
    listed = [f"shot {shots_list[i].get('n')}: line {', '.join(str(k + 1) for k in lines_of(shots_list[i]))}" + (f", t0 {shots_list[i]['t0']:g} to t1 {shots_list[i]['t1']:g}" if times else "") for i in missing]
    system = _clock_system(sheets_list, notes) if times else shots_system(sheets_list, notes)
    prompt = ("THE SCRIPT LINES NEEDED, WITH THEIR TIMES\n" + json.dumps(told) + "\nTHE SHEETS\n" + json.dumps(sheets_list or [])
              + "\nTHE MISSING SHOTS (these alone could not be made. Give back ONLY these, each whole with its own n" + (", lines, t0 and t1" if times else "")
              + ", acting, with fields of THE SHEETS):\n" + "\n".join(listed))
    try:
        r = _PaintPurse(purse).call(ask, SHOTS_STEP, system, prompt)
        if r is None: return {}
        d = CW._json(r)
        got = _read_clock_shots(d, rows, times, idxs, shots_list[missing[0]].get("n") or 1, sheets_list) if times else _read_shots(d, rows, sheets_list)
    except (M.Truncated, ValueError, KeyError, TypeError, AttributeError, IndexError) as e:
        log(f"painted shots: the answer for the missing ones could not be read ({scrub(e)[:120]})", "WARN")
        return {}
    out = {}
    for i in missing:
        old = shots_list[i]
        if times:
            over = lambda s: min(float(s["t1"]), float(old["t1"])) - max(float(s["t0"]), float(old["t0"]))
            cand = max((s for s in got if over(s) > .5 * (float(old["t1"]) - float(old["t0"]))), key=over, default=None)
            if cand is None: continue
            cand = dict(_stretch(cand, float(old["t0"]), float(old["t1"])), lines=old.get("lines"), n=old.get("n"))
        else:
            cand = next((s for s in got if s.get("n") == old.get("n")), None)
            if cand is None: continue
        full = [dict(s) for s in shots_list]; full[i] = cand
        full = PF.settle_shots(full, sheets_list, lambda x: rows[lines_of(x)[0]] if lines_of(x) else {}, line_path=not times)
        full, _msgs = _mend_cameras(full, by_time=bool(times), include_unknown=True)
        faults = clock_shot_faults(full, rows, times, sheets_list, with_look=False) if times else shot_faults(full, rows, sheets_list)
        if any(f.startswith(f"shot {old.get('n')}:") and not (taste(f) if times else _is_note(f) or CAUSE_NOTE in f or "force layer" in f) and "is covered by no shot" not in f and "out of order or misnumbered" not in f for f in faults):      # its number is the old shot's, given by code: another kept shot with a wrong t0 only sorts the list another way
            log(f"painted shots: the new shot {old.get('n')} still cannot be drawn", "WARN"); continue
        out[i] = full[i]
    return out


def unread_sheets(paper):
    """The painter's list code makes where the planner's answer cannot be had at all."""
    return [dict(s, by_code=True) for s in _read_sheets({"sheets": []}, paper, last=True)]


def prices(n_lines=150, paper=None, sheets_list=None):
    """The asks' prices in rupees for a film: the usual and the most of the sheets ask and of the shots asks, the shots asked in parts of 40 lines (the last two shots of a part shown to the next)."""
    rows = _paper_shots(paper) if paper is not None else [
        {"n": i + 1, "who": "keeper" if i % 2 else "storm", "place": "lighthouse top",
         "say": "The lamp holds for the night tide and the boats.", "seen": "keeper by the great lamp lantern rope, storm over the shore"} for i in range(max(0, int(n_lines)))]
    sheets_prompt = "THE SCRIPT SHOTS\n" + json.dumps(rows); ssys = sheets_system()
    mt = CW.sized(PAINT_ROLE, SHEETS_INR, ssys, sheets_prompt)
    s_usual = float(CW.price(PAINT_ROLE, (CW._in(ssys, sheets_prompt), mt))); s_most = float(CW.most(PAINT_ROLE, ssys, sheets_prompt, mt))
    sys2 = shots_system(sheets_list or []); chunks = [rows[i:i + PART_LINES] for i in range(0, len(rows), PART_LINES)] or [[]]
    sh_usual = sh_most = 0.0; prev = []
    for chunk in chunks:
        prompt = "THE SCRIPT LINES\n" + json.dumps(chunk)
        if prev: prompt += "\nTHE LAST TWO SHOTS BEFORE\n" + json.dumps(prev[-2:])
        prompt += "\nTHE SHEETS\n" + json.dumps(sheets_list or [])
        mt2 = CW.sized(PAINT_ROLE, shots_inr(), sys2, prompt)
        sh_usual += float(CW.price(PAINT_ROLE, (CW._in(sys2, prompt), mt2))); sh_most += float(CW.most(PAINT_ROLE, sys2, prompt, mt2))
        prev = [_safe_shot({"n": r.get("n"), "who": _speaker(r), "place": r.get("place"), "secs": 3}, sheets_list or []) for r in chunk]
    return {"lines": len(rows), "parts": len(chunks),
            "sheets": {"usual": round(s_usual, 2), "most": round(s_most, 2)},
            "shots": {"usual": round(sh_usual, 2), "most": round(sh_most, 2)},
            "sheets_usual": round(s_usual, 2), "sheets_most": round(s_most, 2),
            "shots_usual": round(sh_usual, 2), "shots_most": round(sh_most, 2)}




def _from_acting(shots_list, notes):
    """Each shot takes feel and whose of its line from the acting master's answer; a line it did not answer keeps what the shot writer chose."""
    if not fits_on(): return shots_list
    by = {x.get("line"): x for x in (((notes or {}).get("acting") or {}).get("lines") or []) if isinstance(x, dict)}
    for s in shots_list or []:
        for n in s.get("lines") or [s.get("n")]:
            x = by.get(n)
            if x and x.get("feel") in FEELS:
                s["feel"] = x["feel"]
                if x.get("whose"): s["whose"] = x["whose"]
                break
    return shots_list


def nobody_vanishes(shots_list):
    """RULES 78: two views of one shot in the same place, and in the second nobody stands: an emptied picture in the middle of a deed. Whoever was there is there, where his way ended; who left the picture is gone."""
    acts = ("alive", "face", "poses", "thing", "carries", "force", "change")
    for s in shots_list or []:
        cuts = [q for q in (s.get("cuts") if isinstance(s, dict) else None) or [] if isinstance(q, dict)]
        for q in list(cuts):      # under half a second nobody reads a picture in which nobody acts: an empty flash; its time goes to the view beside it
            if len(cuts) > 1 and isinstance(q.get("secs"), (int, float)) and q["secs"] < .5 and not any(isinstance(l, dict) and any(k in l for k in acts) for l in q.get("layers") or []):
                i = next(i for i, c in enumerate(cuts) if c is q); n = cuts[i + 1] if i + 1 < len(cuts) else cuts[i - 1]
                if isinstance(n.get("secs"), (int, float)): n["secs"] = round(n["secs"] + q["secs"], 3); cuts.pop(i); s["cuts"] = cuts
        if len(cuts) == 1 and s.get("cuts") is cuts:
            for k in ("camera", "size", "look_at"): s.pop(k, None)
            s.update({k: v for k, v in cuts[0].items() if k != "secs"}); s.pop("cuts")
        for p, q in zip(cuts, cuts[1:]):
            P, Q = ([l for l in v.get("layers") or [] if isinstance(l, dict)] for v in (p, q)); place = lambda L: next((l.get("place") for l in L if l.get("place")), None)
            if not place(Q) or place(P) != place(Q) or any(k in l for l in Q for k in acts): continue
            stay = []
            for l in P:
                if not any(k in l for k in ("alive", "face", "poses")): continue
                l = copy_layers(l); to = l.get("to")
                if isinstance(to, (list, tuple)) and len(to) == 2 and not (0 <= to[0] <= 1 and 0 <= to[1] <= 1.1): continue
                if to: l["from"] = list(to)
                if l.get("to_size") is not None: l["size"] = l["to_size"]
                if isinstance(l.get("poses"), list) and l["poses"]:      # he keeps the last look he had
                    last = lambda v: v[-1] if isinstance(v, list) and v and isinstance(v[0], list) else v
                    l = {"alive": l["poses"][-1], **({"at": last(l["at"])} if isinstance(l.get("at"), list) else {}), **({"size": l["size"][-1] if isinstance(l["size"], list) else l["size"]} if "size" in l else {})}
                for k in ("t0", "t1", "when"): l.pop(k, None)
                stay.append(l)
            i = next(i for i, l in enumerate(Q) if l.get("place")); q["layers"] = Q[:i + 1] + stay + Q[i + 1:]
    return shots_list


SILENCE_S = 0.45      # from so long a silence on, the voice has stepped back for a deed
def acts_on():
    """The pictures really move (paintalive): then a shot is a whole act and no still picture that has to be changed every second and a half."""
    from whatifs import paintalive as PA
    return PA.on()


def _later(layers, by):
    """The same layers begun `by` seconds later in their shot: poses, flights, blows and forces keep their moment in the film."""
    out = copy_layers(layers or [])
    for l in out:
        if not isinstance(l, dict): continue
        if isinstance(l.get("poses"), list) or l.get("piece") == "hit":      # they stand from the start: only what has a moment is moved
            if l.get("piece") == "hit": l["t0"] = round(float(l.get("t0") or 0) + by, 3)
        for k in ("when", "go"):
            if isinstance(l.get(k), list): l[k] = [round(x + by, 3) if isinstance(x, (int, float)) and not isinstance(x, bool) and (k == "go" or i) else x for i, x in enumerate(l[k])]
        for k in ("t0", "t1"):
            if l.get("piece") != "hit" and isinstance(l.get(k), (int, float)) and not isinstance(l[k], bool): l[k] = round(l[k] + by, 3)
        if isinstance(l.get("change"), dict) and isinstance(l["change"].get("at"), (int, float)): l["change"] = dict(l["change"], at=round(l["change"]["at"] + by, 3))
        if isinstance(l.get("hits"), list): l["hits"] = [dict(h, t=round(h["t"] + by, 3)) if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) else h for h in l["hits"]]
    return out


def whole_acts(shots_list, sheets_list):
    """The views of one shot in one place become one, and a short shot joins its neighbour in the same place with the same being, up to ACT_MOST_S: the picture in which most is done carries the whole deed, and the words of both are spoken over it. A jump to another place, and a held breath, stay cuts."""
    _by, _kind, sheet_of = _field_maps(sheets_list)
    layers = lambda v: [l for l in v.get("layers") or [] if isinstance(l, dict)]
    def where(v):
        f = next((l.get("place") or (l.get("change") or {}).get("from") for l in layers(v) if l.get("place") or isinstance(l.get("change"), dict)), None); return sheet_of.get(f) if isinstance(f, str) else None
    def who(v): return {sheet_of.get(f) for l in layers(v) for f in ([l.get("alive"), l.get("face"), l.get("stride")] + list(l.get("poses") or [])) if isinstance(f, str) and sheet_of.get(f)}
    def worth(v):
        L = layers(v); body = sum(any(k in l for k in ("alive", "poses", "stride")) for l in L); deed = sum(any(k in l for k in ("poses", "stride", "carries", "force", "change")) or bool(l.get("to")) for l in L)
        return (len(who(v)), deed, body, float(v.get("secs") or 0))      # who takes part, what is done, a body before a face
    def one(views, secs):
        best = max(views, key=worth); by = sum(float(v.get("secs") or 0) for v in views[:views.index(best)])
        return {**{k: best[k] for k in ("camera", "size", "look_at") if best.get(k) is not None}, "layers": _later(best.get("layers"), by) if by > .05 else copy_layers(best.get("layers") or []), "secs": round(secs, 3)}
    timed = lambda s: all(isinstance(s.get(k), (int, float)) for k in ("t0", "t1", "secs"))
    out = []
    for s in shots_list or []:
        if not isinstance(s, dict) or not timed(s): return shots_list      # only the clock's shots know when they are
        s = dict(s); cuts = [c for c in s.get("cuts") or [] if isinstance(c, dict)]
        if len(cuts) > 1 and s["secs"] <= ACT_MOST_S and len({where(c) for c in cuts}) == 1 and where(cuts[0]):
            for k in ("camera", "size", "look_at", "cuts"): s.pop(k, None)
            s.update(one(cuts, s["secs"]))
        out.append(s)
    k = 0
    while k + 1 < len(out):
        a, b = out[k], out[k + 1]; both = b["t1"] - a["t0"]
        joins = not a.get("cuts") and not b.get("cuts") and min(a["secs"], b["secs"]) < ACT_LEAST_S and both <= ACT_MOST_S + 1e-6 and where(a) and where(a) == where(b) and (who(a) & who(b) or not who(a) or not who(b)) and not a.get("safe") and not b.get("safe")
        if not joins: k += 1; continue
        view = one([a, b], both); c = {**a, **({x: b[x] for x in ("feel", "whose", "words") if b.get(x) is not None} if view["layers"] and worth(b) > worth(a) else {})}
        for x in ("camera", "size", "look_at"): c.pop(x, None)
        c.update(view); c["t1"] = b["t1"]; c["lines"] = list(dict.fromkeys([*(a.get("lines") or []), *(b.get("lines") or [])])); c["hits"] = [*(a.get("hits") or []), *(b.get("hits") or [])]
        out[k:k + 2] = [c]
    for i, s in enumerate(out): s["n"] = i + 1
    return out


def into_silence(shots_list, times):
    """RULES 74: the blow of a shot lands in the silence its line leaves for it: under a word no blow is ever large. times = [(t0, t1)] of the lines."""
    ends = [(b, times[i + 1][0]) for i, (_a, b) in enumerate(times[:-1]) if times[i + 1][0] - b >= SILENCE_S]
    for s in shots_list or []:
        if not isinstance(s, dict) or not isinstance(s.get("t0"), (int, float)) or not isinstance(s.get("t1"), (int, float)): continue
        gap = next((e for e, n in ends if s["t0"] <= e and e + .1 < s["t1"]), None)
        if gap is None: continue
        at, a = gap + .03, s["t0"]
        for q in s.get("cuts") or [s]:
            b = a + float(q.get("secs") or 0) if s.get("cuts") else s["t1"]
            hit = next((l for l in q.get("layers") or [] if isinstance(l, dict) and l.get("piece") == "hit"), None)
            if hit is None and a <= at < b and q.get("camera") == "punch":      # the camera is struck by its sound: that lands in the silence
                own = [h for h in s.get("hits") or [] if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) and a <= h["t"] < b]
                if own: min(own, key=lambda h: abs(h["t"] - at))["t"] = round(at, 3)
                break
            if hit is not None and a <= at < b:
                was = a + float(hit.get("t0") or 0); hit["t0"] = round(at - a, 3)
                if hit.get("t1") is not None: hit["t1"] = round(max(at - a + .1, float(hit["t1"]) + at - was), 3)
                near = [h for h in s.get("hits") or [] if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) and abs(h["t"] - was) <= .5]
                if near: min(near, key=lambda h: abs(h["t"] - was))["t"] = round(at, 3)
                break
            a = b
    return shots_list


def shots(paper, sheets_list, purse=None, ask=None, book=None, clock=None, notes=None, answers=None, only=None, stands=None, told=()):
    """One painted shot for each shot of a finished script, asked once of the shot writer's model under the film's purse and stop; broken shots go back in one mend round naming each shot, and a shot still wrong becomes the safe one (its place, its being alive, slow push, light) - the film never stops for a shot. With the clock after the voices (clock_of's clock, as the third argument or clock=): shots over the film's time, one line, part of a long line or two short ones a shot, asked in parts of 40 lines. Off: nothing is asked and the list is empty."""
    if not on(): return []
    if clock is None and _is_clock(purse):
        clock, purse = purse, None
        if book is not None and callable(book) and ask is not None and not callable(ask): purse, ask, book = ask, book, None   # the clock stood in the purse's place: the rest stood one place on
        elif ask is not None and not callable(ask): purse, ask = ask, None
    if clock is not None:
        made = _from_acting(_shots_clock(paper, sheets_list, clock, purse, ask, book, notes, answers, only, stands), notes); T = _line_times(_paper_shots(paper), clock)
        if acts_on() and only is None and stands is None: made = whole_acts(made, sheets_list)
        return into_silence(nobody_vanishes(made), [tuple(t[:2]) for t in (T.values() if isinstance(T, dict) else T)])
    rows = _paper_shots(paper); purse = _purse(purse); ask = ask or CW._door
    system = shots_system(sheets_list, notes) + DIR.planner_note(rows); prompt = "THE SCRIPT SHOTS\n" + json.dumps(rows) + "\nTHE SHEETS\n" + json.dumps(sheets_list or []) + _misfit_note()
    money = _PaintPurse(purse)
    def ask_once(pr):
        return CW.ask_read(money, ask, SHOTS_STEP, system, pr, lambda d: _read_shots(d, rows, sheets_list))
    def line_faults(shots_list):
        """M15: a shot the answer lacks is named as a fault of its own; the laws are read with the safe shot standing in its place."""
        have = {s["n"] for s in shots_list}
        full = sorted(shots_list + [_safe_shot(r, sheets_list) for r in rows if r["n"] not in have], key=lambda s: s["n"])
        F = [f for f in shot_faults(full, rows, sheets_list, told) if not ((m := re.match(r"shot (\d+):", f)) and int(m.group(1)) not in have)]
        F += [f"shot {r['n']}: it was not answered: give it" for r in rows if r["n"] not in have]
        return F
    def make():
        mends = []; say_by = {r["n"]: str(r.get("say") or "") for r in rows}
        def mend_known(shots_list, unknown=False):
            fixed, mm = _mend_moments(shots_list, sheets_list); mends.extend(mm)
            fixed, cm = _mend_cameras(fixed, include_unknown=unknown, say_by_n=say_by); mends.extend(cm); return fixed
        def finish(out):
            for i, r in enumerate(rows):
                cur = out[i] if i < len(out) else None
                if not isinstance(cur, dict) or not cur.get("safe") or cur.get("t0") is not None: continue
                orig = r.get("secs") if isinstance(r.get("secs"), (int, float)) and not isinstance(r.get("secs"), bool) else None
                if orig is None or float(cur.get("secs") or 0) + 1e-6 >= float(orig): continue
                if any(isinstance(l, dict) and "poses" in l for l in cur.get("layers") or []): continue
                cut = float(orig) - float(cur.get("secs") or 0)
                for j in (i + 1, i - 1):
                    nb = out[j] if 0 <= j < len(out) else None
                    if isinstance(nb, dict) and not nb.get("safe") and nb.get("t0") is None:
                        nb["secs"] = round(min(7.0, float(nb.get("secs") or 0) + cut), 3)
                        break
            from whatifs import eyelaws as EY
            fixed = EY.mend_shots(mend_known(out, unknown=True), sheets_list, rows); _log_cam_mend(mends); return fixed
        try: first = ask_once(prompt)
        except CW.Held as e:
            if str(e).startswith("money:"): raise
            return finish([_safe_shot(r, sheets_list) for r in rows])
        first = mend_known(first)
        faults = line_faults(first)
        if faults:
            mend = prompt + "\nGive back ONLY the shots named below, each whole with its own n; the others are kept.\nMEND THESE SHOTS:\n" + "\n".join(faults)
            try: first = [v for _n, v in sorted({s["n"]: s for s in first + ask_once(mend)}.items())]
            except CW.Held as e:
                if str(e).startswith("money:") and not all(_is_note(f) or CROWD_NOTE in f or TWICE_NOTE in f or "(eye)" in f for f in faults): raise
            from whatifs import paintform as PF
            first = mend_known(PF.settle_shots(first, sheets_list, lambda x: next((r for r in rows if r["n"] == x.get("n")), {}), line_path=True))
        faults = line_faults(first)
        bad = {int(m.group(1)) for f in faults if not _is_note(f) and not _spare_only(f) and "force layer" not in f and "(pose)" not in f and "(eye)" not in f for m in [re.match(r"shot (\d+):", f)] if m}
        q = [f for f in faults if _is_note(f)]
        if q: log(f"painted shots: {len(q)} quiet views stay after one mend: {q[0][:120]}", "WARN")
        c = [f for f in faults if CROWD_NOTE in f or TWICE_NOTE in f]
        if c: log(f"painted shots: {len(c)} crowd or repeat notes stay after one mend: {c[0][:160]}", "WARN")
        orders = _order_ns(rows); by = {s["n"]: s for s in first}; out = []
        for i, r in enumerate(rows):
            s = by.get(r["n"])
            if s is None or r["n"] in bad:
                out.append(_safe_shot(r, sheets_list, s.get("secs") if s else None, follows_order=(i > 0 and rows[i - 1]["n"] in orders))); continue
            s = dict(s); s["words"] = _speaker(r); s["secs"] = float(s["secs"]); out.append(s)
        return finish(out)
    return _from_acting(book.get(SHOTS_STEP, purse, make) if book else make(), notes)


# ------------------------------------------------------------------ the painter's order and one plan

def _pb_fill():
    from whatifs import paintbuy as PB
    return PB._faces_fill()


@functools.lru_cache(maxsize=512)
def box_of(path):
    """Where the painted being lies in its picture, as shares: [left, top, right, low]; None = no picture with a cleared ground."""
    try:
        import numpy as np
        from PIL import Image
        with Image.open(path) as im:
            if "A" not in im.getbands(): return None
            a = np.asarray(im.getchannel("A")) > 128
        r, c = np.flatnonzero(a.mean(axis=1) > .004), np.flatnonzero(a.mean(axis=0) > .004)
        return (round(float(c[0]) / a.shape[1], 4), round(float(r[0]) / a.shape[0], 4), round(float(c[-1] + 1) / a.shape[1], 4), round(float(r[-1] + 1) / a.shape[0], 4)) if len(r) and len(c) and (~a).any() else None
    except Exception:
        return None


def _head_in(y, size, top, pin, keep=.04):
    """How far down a being is moved so that its head stays in the picture: a giant on the horizon was two legs under the upper edge (29 Dec 2026). What does not fit is cut at the feet."""
    up = y - (pin - top) * size
    return round(max(0.0, keep - up), 4) if up < keep - .02 else 0.0


@functools.lru_cache(maxsize=256)
def _low_edge(path):
    """Where a cut face ends below, as a part of its picture's height (None = not a cut picture)."""
    try:
        import numpy as np
        from PIL import Image
        with Image.open(path) as im:
            if "A" not in im.getbands(): return None
            rows = np.flatnonzero((np.asarray(im.getchannel("A")) > 128).mean(axis=1) > 0.08)
        return float(rows[-1] + 1) / im.size[1] if len(rows) else None
    except Exception:
        return None


def _open_air(shot):
    """What stands behind a shot that names no place (RULES 62): a sky down to the lower edge; with a ship, a boat or water in the shot a sky and its sea. A black strip stood there."""
    if re.search(r"\b(sea|ocean|waves?|water|ships?|liners?|boats?|surf|harbour|harbor)\b", (_texts(shot) + " " + " ".join(str(l.get("thing") or "") for l in shot.get("layers") or [] if isinstance(l, dict))).replace("_", " "), re.I):
        return [PS.piece("sky", horizon=.72), PS.piece("sea", horizon=.72, tones=[[62, 30, 12], [104, 60, 24], [156, 108, 58]], far=[170, 120, 66], sun=[214, 196, 160])]
    return [PS.piece("sky", horizon=1.03)]


BODY = {"small": .6, "whole": .86, "large": 1.3, "waist": 1.75, "face": 3.2}      # RULES 57: how many frame heights a standing being is high

BODY_SAYS = {"small": "seen from head to feet, six tenths of the picture high", "whole": "from head to feet, filling the height", "large": "from the head to the knees", "waist": "from the head to the waist", "face": "head and shoulders"}


@functools.lru_cache(maxsize=512)
def _pic_wh(path):
    try:
        from PIL import Image
        with Image.open(path) as im: return im.size
    except Exception: return (0, 0)


def _body_seat(path, size, at, inf, w=1920, h=1080):
    """RULES 57: a whole being painted in a TALL field (a row of a figure sheet) is seated by its own head and feet: (size, shift, where its eyes stand). The size words are parts of the picture's WIDTH, right for a
    wide field; by them a standing man was four frames high and the film showed his belly at every second shot. None = a wide field, or nothing measured: as before."""
    pw, ph = inf.get("wh") or _pic_wh(path); box = inf.get("box")
    if not (pw and ph > 1.2 * pw and isinstance(box, (list, tuple)) and len(box) == 4 and box[3] - box[1] > .2): return None
    share = BODY.get(size, BODY["whole"]) if isinstance(size, str) or size is None else BODY["whole"] * float(size)
    f = share * h / ((box[3] - box[1]) * ph); cover = max(w / pw, h / ph)      # points of the frame a point of the picture
    lids = [p for e in inf.get("eyes") or [] if isinstance(e, dict) for k in ("up", "low") for p in e.get(k) or [] if isinstance(p, (list, tuple)) and len(p) >= 2]
    ex, ey = (sum(p[0] for p in lids) / len(lids), sum(p[1] for p in lids) / len(lids)) if lids else ((box[0] + box[2]) / 2, box[1] + .1 * (box[3] - box[1]))
    if share <= 1:      # all of it: its box round the middle, its head under the upper edge, never its feet for its head
        x = .5 + at[0]; cx = x - ((box[0] + box[2]) / 2 - .5) * pw * f / w
        top = max(.04, .5 + at[1] * w / h - share / 2); top = min(top, max(.04, .97 - share)); cy = top - (box[1] - .5) * ph * f / h
    else:               # a part of it: always the part with the face; what does not fit is cut below
        want = {True: .34, False: .42}[share < 2.4]; cx = .5 + at[0] - (ex - .5) * pw * f / w
        cy = min(want, .05 + (ey - box[1]) * ph * f / h) - (ey - .5) * ph * f / h if share < 1.5 else want - (ey - .5) * ph * f / h
        if share < 1.5: cy = max(cy, .2 - (ey - .5) * ph * f / h)
    eyes = [round(cx + (ex - .5) * pw * f / w, 4), round(cy + (ey - .5) * ph * f / h, 4)]
    return round(f / cover, 5), [round(cx - .5, 5), round((cy - .5) * h / w, 5)], eyes


def _aimed(shot, look):
    """Does the camera's aim lie on something this shot shows there (a hit, a piece, a thing with a place in numbers)? Then it is meant."""
    pts = []
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "at" and isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(q, (int, float)) and not isinstance(q, bool) for q in v): pts.append(v)
                else: walk(v)
        elif isinstance(o, (list, tuple)):
            for v in o: walk(v)
    walk(shot.get("layers")); walk(shot.get("hits"))
    return any(math.hypot(p[0] - look[0], p[1] - look[1]) <= .14 for p in pts)


def _face_seat(path, size, shift, alone, box=None):
    """A face is a close-up, never a bust that floats: its cut lower edge runs out of the frame (3 of 100 below it); alone it fills the picture."""
    b = (box[3] if box else _low_edge(path)) if _pb_fill() else None
    if b is None: return size, shift
    size = max(size, min(1.3, max(1.06, 0.53 / max(0.2, b - 0.5)))) if alone else max(size, 0.7)
    return round(size, 4), [shift[0], round(max(float(shift[1]), (0.53 - (b - 0.5) * size) * 9 / 16), 4)]


def stain_rule(text):
    """Job 117 lesson 8 (the one rule for the painted and the flowing film, said as the order leaves: paintbuy.buy_sheet): an order that names a food stain or a spill says it is small and orange-brown, never red; a colour word red before such a stain becomes orange-brown."""
    t = str(text or "")
    if not FOOD_STAIN.search(t): return t
    t = RED_NEAR.sub(lambda m: "orange-brown" + m.group(2), t)
    return t if STAIN_RULE in t else t + "\n" + STAIN_RULE


def order(sheet):
    """The exact order to the picture maker for one sheet: its layout in words, its fields by number, the look sentence, the light by side and colour, the ground, and the style line."""
    if isinstance(sheet, dict) and sheet.get("flow"):      # a flowing film's sheets have an order of their own
        from whatifs import flowplan as FP
        return FP.order(sheet)
    sheet = sheet or {}; kind = str(sheet.get("kind") or ""); layout = layout_of(sheet); is_moment = _is_moment(sheet)
    ground = {"green": "plain flat green everywhere behind the subject: one single screen colour, pure #00FF00, like a studio green screen; no grass, no water, no painted ground, no shadow on it", "magenta": "plain flat magenta everywhere behind the subject: one single screen colour, pure #FF00FF, no shadow on it",
              "none": "no flat ground colour; every field is a full picture"}.get("green" if kind == "force" else (sheet.get("ground") or "green"), "plain flat green everywhere behind the subject: one single screen colour, pure #00FF00, like a studio green screen; no grass, no water, no painted ground, no shadow on it")
    light = sheet.get("light") if isinstance(sheet.get("light"), str) and str(sheet.get("light")).strip() else DEFAULT_LIGHT
    if layout == "row":
        head = f"One picture of four equal tall fields side by side, the figure fills nine tenths of the height: {kind} of {sheet.get('of')} (layout row)."
        spots = ["far left", "second from the left", "third from the left", "far right"]
    elif layout == "six":
        head = f"One picture of six equal fields, three above, three below: {kind} of {sheet.get('of')} (layout six), one movement: begins, a third, two thirds, just before the end, the end, after."
        spots = ["top left", "top middle", "top right", "bottom left", "bottom middle", "bottom right"]
    else:
        head = f"One picture of four equal fields, two above, two below: {kind} of {sheet.get('of')} (layout grid)."
        spots = list(CORNERS)
    lines = [head, f"Look, the same in every field: {sheet.get('look')}", f"Light: {light}.", f"Ground: {ground}."]
    from whatifs import tellkind as TK
    if (said := TK.grown("pictures")) and (kind in ("figure", "faces", "move") or is_moment): lines += [x for x in (said, TK.people(sheet)) if x]
    if sheet.get("grown") and (kind in ("figure", "faces", "move") or is_moment):
        lines.append(TK.GROWN)
    if sheet.get("film_light") and (is_moment or kind == "place"): lines.append(f"The light of this film: {sheet['film_light']}")
    if cause_on() and _expects_clean(sheet.get("expects")) is not None:
        lines.append("Expects, always on this being: " + "; ".join(_expects_clean(sheet.get("expects"))))
    if is_moment:
        for nm in (sheet.get("beings") or [])[:3]:
            lk = (sheet.get("looks") or {}).get(nm)
            if lk: lines.append(f"Being {nm}, the same in every field it is in: {lk}")
        lines.append("Every being stands in this light, touches its ground, with true shadow and reflection; nothing looks pasted on, and nothing important touches the border between two fields. In every field the faces and hands of the deed stay in the middle third of its width: a phone shows only that part.")
    elif kind == "place":
        lines.append("Painted ground in every field, never one flat colour and never nearly black.")
        lines.append("A place that changes puts its two states as neighbouring fields of ONE sheet: the same view, every house on the same spot.")
    if kind == "move" and sheet.get("stride") is True:
        lines.append("One stride in four moments: front heel touching the ground; low over the bent front leg; pushing off, other knee high; both feet in the air. All facing the same way, same size.")
    if kind == "things":
        lines.append("Every thing is whole and alone in the middle of its field, bare ground all round it, as large as that allows: a ship, a car or a house without its water, road or lawn; nothing is cut off by a border. Only a hand or an arm that reaches in from outside comes from one side.")
    if kind == "faces" and _pb_fill():
        lines.append("Every field is its own film close-up: head and shoulders fill it, the shoulders run out only at the field's bottom edge, a little bare ground stays above the hair and at both sides, nothing of one field reaches into another. Each feeling at its strongest: brows, eyes, mouth, neck and hair all take part.")
    if kind == "figure" and _is_back(sheet):
        lines.append("Seen from behind: standing, arm raised, walking away, on one knee.")
    elif kind == "figure":
        lines.append("No catalogue poses: every field is one deed at its very peak, the whole body one strong bent line, arms and legs far from the body, hair and clothes flying, the face at full feeling, strong foreshortening where a hand or a foot comes toward us. The figure fills nine tenths of its field and a finger's breadth of bare ground stays free all round it: ropes, chains, cloth, hair and spray curl inside too, nothing touches a border or a neighbour, every hand with exactly five fingers. Every being is covered from the waist to the knee by what it wears or is made of: cloth, armour, a skirt of water, stone, fur.")
    if kind in ("figure", "faces", "move"):
        lines.append("In every field one body in one piece.")
    fword = str(sheet.get("word") or "").strip()
    for i, f in enumerate(sheet.get("fields") or []):
        spot = spots[i] if i < len(spots) else f"number {i + 1}"
        nm, text = f.get("name"), f.get("text")
        if kind == "force":
            role = nm if nm in ("front", "body", "close", "word", "pieces") else ("front", "body", "close", "word" if (fword or i == 3) else "pieces")[i]
            if role == "word" and not fword:
                m = re.search(r"the letters\s+(.+?)\s+and nothing else", str(text or ""), re.I)
                fword = m.group(1).strip() if m else (re.findall(r"\b[A-Z]{1,6}\b", str(text or "")) or [""])[0]
            text = _force_sentence(role, fword)
        lines.append(f"field {i + 1} ({spot}): {nm} - {text}")
    lines.append(PAINT_STYLE if (is_moment or kind not in ("place", "things")) else PAINT_STYLE.replace(", real grown-up proportions, eyes of natural size with visible whites, no skin texture", "").replace(", hair and cloth in motion, faces with their whole feeling", ""))      # nobody lives in a place: a word of faces there paints one
    return "\n".join(lines)


def _point(v):
    return [float(v[0]), float(v[1])] if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v) else None


def _numv(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def _piece_duration_secs(l, secs_v):
    t0 = l.get("t0"); t1 = l.get("t1")
    if _numv(t0) and _numv(t1): return max(0.0, float(t1) - float(t0))
    go = l.get("go")
    if isinstance(go, list) and len(go) >= 2 and _numv(go[0][0] if isinstance(go[0], (list, tuple)) and go[0] else None) and _numv(go[-1][0] if isinstance(go[-1], (list, tuple)) and go[-1] else None):
        return max(0.0, float(go[-1][0]) - float(go[0][0]))
    if _numv(t0): return max(0.0, float(secs_v) - float(t0))
    return float(secs_v)


def _piece_times(l, secs_v):
    t0 = float(l["t0"]) if _numv(l.get("t0")) else 0.0; t1 = float(l["t1"]) if _numv(l.get("t1")) else None
    if t1 is None:
        go = l.get("go")
        if isinstance(go, list) and len(go) >= 2 and isinstance(go[-1], (list, tuple)) and go[-1] and _numv(go[-1][0]): t1 = float(go[-1][0])
    if t1 is None: t1 = float(secs_v or 3.0)
    if t1 <= t0: t1 = t0 + max(.5, float(secs_v or 3.0) - t0)
    return t0, t1


def _force_path_from_piece(l):
    pts = []; raw = l.get("path")
    if isinstance(raw, list):
        for p in raw:
            if isinstance(p, (list, tuple)) and len(p) >= 2 and _numv(p[0]) and _numv(p[1]):
                size = float(p[2]) if len(p) >= 3 and _numv(p[2]) and float(p[2]) > 0 else .3
                pts.append([min(1.0, max(0.0, float(p[0]))), min(1.0, max(0.0, float(p[1]))), size])
    if len(pts) < 2:
        a, b = _point(l.get("at")), _point(l.get("to"))
        if a and b: pts = [[a[0], a[1], .3], [b[0], b[1], .4]]
        elif a: pts = [[a[0], a[1], .3], [min(1.0, a[0] + .35), a[1], .4]]
        else: pts = [[.1, .5, .3], [.9, .5, .4]]
    return pts[:5]


def _force_candidates(sheets_list):
    out = []
    for sh in sheets_list or []:
        if not isinstance(sh, dict) or str(sh.get("kind") or "") != "force": continue
        sid = str(sh.get("id") or "")
        if not sid: continue
        texts = " ".join(str(f.get("text") or "") for f in sh.get("fields") or [] if isinstance(f, dict))
        out.append((sid, str(sh.get("of") or ""), texts))
    return out


def _force_match(l, sheets_list, words=""):
    C = _force_candidates(sheets_list)
    if not C: return None
    blob = " ".join(str(x) for x in (l.get("piece"), l.get("of"), l.get("what"), l.get("text"), l.get("target"), l.get("source"), words) if x is not None).lower()
    toks = set(re.findall(r"[a-z0-9]+", blob))
    best, score = None, 0
    for sid, of, texts in C:
        tx = " ".join([sid, of, texts]).lower(); ft = set(re.findall(r"[a-z0-9]+", tx)); sc = 0
        if of and of.lower() in blob: sc += 6
        for t in ft:
            if len(t) >= 3 and t in toks: sc += 1
        piece = str(l.get("piece") or "").lower()
        if piece and piece in tx: sc += 3
        if piece in ("roar", "lines", "ripple") and any(w in tx for w in ("roar", "shout", "sound", "black", "line", "wave", "power", "force")): sc += 2
        if sc > score: best, score = sid, sc
    if best is not None and score > 0: return best
    return C[0][0]


def _force_layer_faults(l, n, tag, kind, secs_v, sheets_list=None):
    F = []; sid = l.get("force")
    if not isinstance(sid, str) or not sid.strip(): return [f"shot {n}: {tag}a force layer has no force sheet id"]
    if sheets_list is not None:
        sh = next((x for x in sheets_list or [] if isinstance(x, dict) and str(x.get("id") or "") == sid), None)
        if sh is None: F.append(f"shot {n}: {tag}force sheet '{sid}' is not on any sheet")
        elif str(sh.get("kind") or "") != "force": F.append(f"shot {n}: {tag}sheet '{sid}' is a {sh.get('kind')} sheet and cannot be used as a force")
    path = l.get("path")
    if not isinstance(path, list) or not 2 <= len(path) <= 5: F.append(f"shot {n}: {tag}a force layer's path is not two to five places")
    else:
        for p in path:
            if (not isinstance(p, (list, tuple)) or len(p) != 3 or not all(_numv(x) for x in p)
                    or not all(0.0 <= float(x) <= 1.0 for x in p[:2]) or float(p[2]) <= 0):
                F.append(f"shot {n}: {tag}a force layer's path point is not [x, y, size] in picture shares 0..1"); break
    go = l.get("go")
    if not (isinstance(go, (list, tuple)) and len(go) == 2 and all(_numv(x) for x in go)) or float(go[0]) < 0 or float(go[1]) <= float(go[0]):
        F.append(f"shot {n}: {tag}a force layer's go is not [start second, hit second] with hit after start")
    elif float(go[1]) > float(secs_v) + 2e-6:
        F.append(f"shot {n}: {tag}a force layer's hit is after the shot ends")
    if str(l.get("end", "")) not in ("hit", "stay", "at us"): F.append(f"shot {n}: {tag}a force layer's end is not hit, stay or at us")
    if "say" in l and not isinstance(l.get("say"), bool): F.append(f"shot {n}: {tag}a force layer's say is not true or false")
    return F


def _force_fields_in_view(v):
    out = set()
    for l in (v or {}).get("layers") or []:
        if isinstance(l, dict) and isinstance(l.get("force"), str) and l["force"].strip(): out.add(l["force"])
    return out


def _force_film_faults(shots):
    seen = set()
    for s in shots or []:
        if not isinstance(s, dict): continue
        for v in views_of(s): seen |= _force_fields_in_view(v)
    cap = _force_max()
    return [f"the film uses {len(seen)} force sheets, at most {cap} force sheet in a film (PAINT_FORCE_MAX)"] if len(seen) > cap else []

def _size_num(v, default=1.0):
    if isinstance(v, (int, float)): return float(v)
    return SIZES.get(v, default) if isinstance(v, str) else default


def _at_xy(v):
    p = _point(v)
    if p: return p
    return list(ATS.get(v, [0, 0])) if isinstance(v, str) else [0, 0]


def _to_xy(v):
    p = _point(v)
    if p: return p
    return {"left": [0.32, 0.92], "right": [0.68, 0.92], "low": [0.5, 0.97], "high": [0.5, 0.87]}.get(v, [0.5, 0.92]) if isinstance(v, str) else [0.5, 0.92]


def _pose_size(v):
    if isinstance(v, (int, float)): return float(v)
    return {"whole": 0.7, "waist": 0.55, "face": 0.4, "small": 0.35, "large": 0.85}.get(v, 0.7) if isinstance(v, str) else 0.7


def _breath_fields(chest):
    return [{"kind": "swell", "at": list(chest), "r": [.16, .14], "k": .01, "when": {"f": .29}},
            {"kind": "pull", "at": list(chest), "r": [.2, .14], "d": [0, -.002], "when": {"f": .29}}] if chest else []


def _hair_field(hair):
    """Only the hair moves, its tips and hardly to be seen. Until 30 Dec 2026 the polygon round the HAIR (paintbuy: "a polygon of at most 14 points around the hair") was handed on as what stands still,
    so face, body and arms wavered like a water surface, and a figure without points wavered whole: the owner saw it at once. A figure that does nothing stands still like a key pose; what acts is a clip (paintalive)."""
    P = hair.get("still") if isinstance(hair, dict) else None
    if not isinstance(P, list) or len(P) < 3: return None
    if hair.get("in"): return {"kind": "wave", "r": .12, "amp": .004, "f": .7, "len": .17, **hair}      # a field written by hand says itself what moves
    cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
    return {**{k: v for k, v in hair.items() if k != "still"}, "kind": "wave", "r": .12, "amp": .004, "f": .7, "len": .17, "soft": .012, "in": [list(p) for p in P], "still": [[round(cx + .6 * (p[0] - cx), 4), round(cy + .6 * (p[1] - cy), 4)] for p in P]}


def _hit_locals(v, secs, start0=None, hits=None):
    H = hits if hits is not None else v.get("hits")
    if not isinstance(H, list): return []
    base = start0 if isinstance(start0, (int, float)) and not isinstance(start0, bool) else (v.get("t0") if isinstance(v.get("t0"), (int, float)) and not isinstance(v.get("t0"), bool) else None)
    out = []
    for h in H:
        if not isinstance(h, dict) or not isinstance(h.get("t"), (int, float)) or isinstance(h.get("t"), bool): continue
        t = float(h["t"]) - float(base) if base is not None else float(h["t"])
        if -1e-9 <= t <= float(secs) + 1e-9: out.append(max(0.0, min(float(secs), t)))
    return sorted(out)


def _look_at_of(v):
    p = _point((v or {}).get("look_at"))
    if p and 0 <= p[0] <= 1 and 0 <= p[1] <= 1: return p
    return None


def _target_of(v):
    p = _look_at_of(v)
    if p: return p
    for l in (v.get("layers") or []):
        if not isinstance(l, dict): continue
        if _point(l.get("at")): return _point(l.get("at"))
        if _point(l.get("from")): return _point(l.get("from"))
        if isinstance(l.get("at"), str): return _to_xy(l.get("at"))
    return [.5, .5]


def _has_speaking_face(v):
    for l in (v.get("layers") or []):
        if isinstance(l, dict) and isinstance(l.get("face"), str) and bool(l.get("speaks")): return True
    return False


def _say_count(say_words=None, v=None):
    text = str(say_words or "") if say_words is not None else str((v or {}).get("words") or "")
    return len(re.findall(r"[A-Za-z0-9']+", text))


def _travelling_layer(l):
    if not isinstance(l, dict): return False
    if isinstance(l.get("thing"), str) and (l.get("path") not in (None, "still") or l.get("to")): return True
    if ("alive" in l or "face" in l) and _flies(l): return True
    if l.get("travel") is True: return True
    if _point(l.get("from")) and _point(l.get("to")) and list(l.get("from")) != list(l.get("to")): return True
    if isinstance(l.get("path"), list) and len(l["path"]) >= 2:
        pp = _trajectory(l)
        if any(abs(a[0] - b[0]) + abs(a[1] - b[1]) > .02 for a, b in zip(pp, pp[1:])): return True
    ats = l.get("at")
    if isinstance(ats, list) and len(ats) >= 2 and any(str(a) != str(ats[0]) for a in ats[1:]): return True
    return False


def _stride_motion_shot(l, secs):
    frm = _point(l.get("from")) or (_to_xy(l.get("from")) if isinstance(l.get("from"), str) else [.5, .92])
    to = _point(l.get("to")) or (_to_xy(l.get("to")) if isinstance(l.get("to"), str) else [.5, .92])
    pace = str(l.get("pace") or "run").lower()
    if pace not in STRIDE_COVER: pace = "run"
    sr = l.get("size"); sr = sr[0] if isinstance(sr, list) and sr else l.get("size", "whole")
    sh = _pose_size(sr); hw = 9 / 16; dx, dy = to[0] - frm[0], to[1] - frm[1]
    dist = math.hypot(dx, dy * hw)
    if dist <= .01 or secs <= 0: return None
    cover = STRIDE_COVER[pace] * sh * hw
    if cover <= 0: return None
    fps = min(STRIDE_FPS_MAX, max(RUNNER_FPS_MIN if l.get("fields") and not l.get("stride") else STRIDE_FPS_MIN, 4 * (dist / secs) / cover))
    gait = cover * fps / 4 * secs; actual = min(dist, gait); travel = 4 * actual / cover
    dur = min(secs, travel / fps) if fps > 0 else secs
    k = actual / dist if dist else 0
    end = [frm[0] + dx * k, frm[1] + dy * k]
    if abs(end[0] - frm[0]) + abs(end[1] - frm[1]) <= .02 or dur <= .02: return None
    return [(0.0, float(frm[0]), float(frm[1])), (float(dur), float(end[0]), float(end[1]))]


def _follow_path(v, secs):
    secs = float(secs or 3)
    def num(x): return isinstance(x, (int, float)) and not isinstance(x, bool)
    def giant(l): return any(num(x) and x > 1 for x in (l.get("size") if isinstance(l.get("size"), list) else [l.get("size"), l.get("to_size")]))
    for l in sorted((x for x in v.get("layers") or [] if isinstance(x, dict)), key=giant):      # whoever is taller than the picture is not followed when somebody smaller travels: the camera went down with his feet and lost his face
        if ("alive" in l or "face" in l) and _flies(l):
            fl = flight({**l, "size": _pose_size(l.get("size", "whole"))}, secs)
            if fl and abs(fl[-1][1] - fl[0][1]) + abs(fl[-1][2] - fl[0][2]) > .02: return [(k[0], k[1], k[2]) for k in fl]
        if "stride" in l:
            pts = _stride_motion_shot(l, secs)
            if pts: return pts
            continue
        if "poses" in l and isinstance(l.get("poses"), list) and l["poses"]:
            ats = l.get("at")
            if isinstance(ats, list) and len(ats) > 1:
                wh = l.get("when") if isinstance(l.get("when"), list) else None
                pts = []
                for i, a in enumerate(ats):
                    t = float(wh[i]) if wh and i < len(wh) and num(wh[i]) else (secs * i / max(1, len(ats) - 1))
                    p = _to_xy(a)
                    pts.append((max(0.0, min(secs, t)), float(p[0]), float(p[1])))
                pts.sort(key=lambda p: p[0])
                if len(pts) >= 2 and any(abs(a[1] - b[1]) + abs(a[2] - b[2]) > .02 for a, b in zip(pts, pts[1:])): return pts
            continue
        if "thing" in l and isinstance(l.get("path"), str) and l["path"] in PATHS and PATHS[l["path"]]:
            a = l.get("at", "centre")
            if isinstance(a, list) and _point(a): start = _point(a)
            else:
                sh = _at_xy(a); start = [.5 + sh[0], .5 + sh[1]]
            fl = flight(l, secs)
            if fl and abs(fl[-1][1] - fl[0][1]) + abs(fl[-1][2] - fl[0][2]) > .02: return [(k[0], k[1], k[2]) for k in fl]
            d = PATHS[l["path"]]; end = [start[0] + d[0], start[1] + d[1]]
            if abs(end[0] - start[0]) + abs(end[1] - start[1]) > .02:
                return [(0.0, float(start[0]), float(start[1])), (secs, float(end[0]), float(end[1]))]
            continue
        pathpts = _trajectory(l)
        if pathpts and len(pathpts) >= 2 and any(abs(a[0] - b[0]) + abs(a[1] - b[1]) > .02 for a, b in zip(pathpts, pathpts[1:])):
            wh = l.get("when") if isinstance(l.get("when"), list) else None
            rows = l.get("path") if isinstance(l.get("path"), list) else None
            pts = []
            for i, p in enumerate(pathpts):
                t = float(wh[i]) if wh and i < len(wh) and num(wh[i]) else (secs * i / max(1, len(pathpts) - 1))
                if rows and i < len(rows) and isinstance(rows[i], (list, tuple)) and len(rows[i]) >= 3 and num(rows[i][0]): t = float(rows[i][0])
                pts.append((max(0.0, min(secs, t)), float(p[0]), float(p[1])))
            pts.sort(key=lambda p: p[0])
            return pts
    return None


def _path_at(pts, t):
    if not pts: return .5, .5
    if t <= pts[0][0]: return pts[0][1], pts[0][2]
    if t >= pts[-1][0]: return pts[-1][1], pts[-1][2]
    for a, b in zip(pts, pts[1:]):
        if a[0] <= t <= b[0]:
            u = 0.0 if b[0] <= a[0] else (t - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
    return pts[-1][1], pts[-1][2]


def _ckey(t, cx, cy, z, roll=0.0, ease="lin"):
    return [round(max(0.0, float(t)), 6), round(float(cx), 6), round(float(cy), 6), round(float(z), 6), round(float(roll), 4), ease]


def _whole_heads(camera, faces, up=.13, down=.11, side=.07):
    """RULES 64: a keyed camera that comes close to a painted moment keeps its faces whole: the frame is shifted, never a head cut by its upper edge. All faces when they fit together, else the one nearest to its aim."""
    for k in camera.get("keys") or []:
        z = float(k[3])
        if z <= 1.02: continue
        m = 1 / (2 * z); near = sorted(faces, key=lambda p: math.hypot(p[0] - k[1], p[1] - k[2])); keep = []
        for p in near:
            q = keep + [p]
            if max(a[0] for a in q) - min(a[0] for a in q) + 2 * side <= 2 * m and max(a[1] for a in q) - min(a[1] for a in q) + up + down <= 2 * m: keep = q
        if not keep: continue
        x0, x1 = max(a[0] for a in keep) + side - m, min(a[0] for a in keep) - side + m
        y0, y1 = max(a[1] for a in keep) + down - m, min(a[1] for a in keep) - up + m
        k[1] = round(min(max(min(max(float(k[1]), x0), x1), m), 1 - m), 6); k[2] = round(min(max(min(max(float(k[2]), y0), y1), m), 1 - m), 6)


def _make_cam(v, word, secs, start0=None, hits=None, w=1920, h=1080):
    secs = max(.001, float(secs or 3)); v = v if isinstance(v, dict) else {}; look = _look_at_of(v)
    if word == "punch":
        hs = _hit_locals(v, secs, start0, hits)
        if not hs: raise ValueError("punch needs a hit in this shot")
        ts = {0.0, secs}
        for h in hs: ts.update([min(secs, h), min(secs, h + 2 / 60.0), min(secs, h + .18), min(secs, h + .35)])
        def val(t):
            vals = []
            for h in hs:
                u = t - h
                if u < 0 or u > .35: continue
                if u <= 2 / 60.0: q = 1 + .08 * (u / (2 / 60.0))
                elif u <= .18: q = 1.08 + (.995 - 1.08) * ((u - 2 / 60.0) / (.18 - 2 / 60.0))
                else: q = .995 + (1 - .995) * ((u - .18) / (.35 - .18))
                vals.append(q)
            return max(vals) if vals else 1.0
        return {"word": word, "keys": [_ckey(t, .5, .5, val(t), 0.0, "lin") for t in sorted(ts)]}
    if word == "follow":
        L_ = [l for l in v.get("layers") or [] if isinstance(l, dict)]
        if any("face" in l for l in L_) and not any("stride" in l or "poses" in l or ("alive" in l or "thing" in l) and _spot(l.get("to")) for l in L_) and not any("face" in l and _flies(l) for l in L_):      # RULES 71: a close-up fills the picture and goes nowhere: a camera that went on along its old way left the eyes; it comes closer to them and tips a little, and that is the fall
            return {"word": word, "keys": [_ckey(0.0, .5, .44, 1.08, 0.0, "in"), _ckey(secs, .5, .42, 1.2, 2.5, "lin")]}
        pts = _follow_path(v, secs)
        if not pts: raise ValueError("follow needs something travelling in this shot")
        xs, ys = [p[1] for p in pts], [p[2] for p in pts]
        D = max(max(xs) - min(xs), max(ys) - min(ys))
        if D <= .02: raise ValueError("follow needs something travelling in this shot")
        z = min(1.6, max(1.12, 1.02 / (1 - D)) if D < .98 else 1.6)      # a long way is not followed closer and closer: at 3.6 times the picture held a sleeve and a cloud (29 Dec 2026)
        z = max(z, PL.cam_clamp(.5, .5, z, 0, w, h)[2])
        m = 1 / (2 * z); room = 1 - 2 * m
        def off(vs):      # the traveller stands in the middle; only as far beside it as the picture's edge forces: a boy at the left edge was followed from the middle and never seen (29 Dec 2026)
            lo, hi = m - min(vs), 1 - m - max(vs); return 0.0 if lo <= 0 <= hi else lo if lo > 0 else hi
        ox, oy = off(xs), off(ys)
        def one(v, vs, o):      # what fits is followed still; a longer way is followed in part, and the being crosses the rest of the picture itself
            w = max(vs) - min(vs)
            return min(max(v + o, m), 1 - m) if w <= room + 1e-6 else m + (v - min(vs)) / w * room
        def cxy(t):
            x, y = _path_at(pts, t)
            return one(x, xs, ox), one(y, ys, oy)
        t0, t1 = pts[0][0], pts[-1][0]; ts = min(t1, t0 + .12)
        times = {0.0, ts, t1}
        if ts > t0 + 1e-4: times.add(ts - 1e-4)
        for p in pts:
            if ts < p[0] < t1: times.add(p[0])
        settle = min(secs, t1 + .2)
        times.add(settle); times.add(secs)
        keys = []
        for t in sorted(set(round(max(0.0, min(secs, x)), 6) for x in times)):
            cx, cy = cxy(t0) if t < ts - 1e-9 else cxy(t)
            keys.append(_ckey(t, cx, cy, z, 0.0, "lin"))
        cam = {"word": word, "keys": keys}
        if look: cam["look_at"] = list(look)
        return cam
    if word == "reveal":
        if not look: raise ValueError("reveal needs look_at [x, y] in picture shares 0..1")
        cx, cy, z = PL.cam_clamp(look[0], look[1], 1.5, 0, w, h)
        hold = min(.4, secs); end = min(secs, hold + min(1.2, max(.5, secs - hold)))
        keys = [_ckey(0, cx, cy, z, 0, "lin"), _ckey(hold, cx, cy, z, 0, "out"), _ckey(end, .5, .5, 1, 0, "lin")]
        if end < secs - 1e-6: keys.append(_ckey(secs, .5, .5, 1, 0, "lin"))
        seen = {}
        for k in keys: seen[k[0]] = k
        return {"word": word, "keys": [seen[t] for t in sorted(seen)], "look_at": list(look)}
    if word == "dive":
        if not look: raise ValueError("dive needs look_at [x, y] in picture shares 0..1")
        cx, cy, z = PL.cam_clamp(look[0], look[1], 1.45, 0, w, h)
        return {"word": word, "keys": [_ckey(0, .5, .5, 1, 0, "in"), _ckey(secs, cx, cy, z, 0, "lin")], "look_at": list(look)}
    if word == "rise":
        tgt = _target_of(v); z = 1.4 if float(h or 0) <= float(w or 0) else 1.6
        cx0, cy0, _ = PL.cam_clamp(tgt[0], .68, z, 0, w, h)
        cx1, cy1, _ = PL.cam_clamp(tgt[0], .32, z, 0, w, h)
        cam = {"word": word, "keys": [_ckey(0, cx0, cy0, z, 0, "io"), _ckey(secs, cx1, cy1, z, 0, "lin")]}
        if look: cam["look_at"] = list(look)
        return cam
    if word == "lean":
        tgt = _target_of(v)
        cx0, cy0, z0 = PL.cam_clamp(tgt[0], tgt[1], 1.06, 0, w, h)
        cx1, cy1, z1 = PL.cam_clamp(tgt[0], tgt[1], 1.14, 3, w, h)
        cam = {"word": word, "keys": [_ckey(0, cx0, cy0, z0, 0, "io"), _ckey(secs, cx1, cy1, z1, 3, "lin")]}
        if look: cam["look_at"] = list(look)
        return cam
    raise ValueError(f"camera '{word}' is not a timed camera")


def _camera_views(shots, by_time=False):
    def num(x): return isinstance(x, (int, float)) and not isinstance(x, bool)
    if not isinstance(shots, list): return []
    ss = [s for s in shots if isinstance(s, dict)]
    if by_time: ss.sort(key=lambda s: (float(s.get("t0")) if num(s.get("t0")) else 0.0, s.get("n") if isinstance(s.get("n"), int) else 0))
    else: ss.sort(key=lambda s: s.get("n") if isinstance(s.get("n"), int) else 0)
    out = []; cur = 0.0
    for s in ss:
        base = float(s["t0"]) if by_time and num(s.get("t0")) else cur
        views = views_of(s); total = float(s["secs"]) if num(s.get("secs")) else None; vs = base
        for vi, v in enumerate(views):
            if not isinstance(v, dict): continue
            sv = float(v["secs"]) if num(v.get("secs")) else ((total or 0.0) / max(1, len(views)))
            ve = vs + sv
            if by_time and vi == 0 and not s.get("cuts") and num(s.get("t1")): ve = float(s["t1"]); sv = max(0.0, ve - vs)
            out.append({"shot": s, "view": v, "n": s.get("n"), "vi": vi, "start": vs, "end": ve, "secs": sv, "camera": v.get("camera")})
            vs = ve
        if by_time and num(s.get("t1")): cur = float(s["t1"])
        else: cur = base + (total if total is not None else max(0.0, vs - base))
    return out


def _camera_film_faults(entries, origin=0.0, end=None):
    F = []
    for i in range(2, len(entries)):
        c = entries[i].get("camera")
        if isinstance(c, str) and entries[i - 1].get("camera") == c and entries[i - 2].get("camera") == c:
            F.append(f"shot {entries[i].get('n')}: three camera words in a row are '{c}' (at most two)")
    last_punch = None
    for e in entries:
        if e.get("camera") == "punch":
            if last_punch is not None and e["start"] - last_punch < 6 - 1e-6:
                F.append(f"shot {e.get('n')}: punch inside 6 s of the punch before (at most one in 6 s)")
            last_punch = e["start"]
    if not entries: return F
    total_end = float(end) if isinstance(end, (int, float)) and not isinstance(end, bool) else max((e["end"] for e in entries), default=origin)
    last = float(origin)
    for e in entries:
        if e.get("camera") in NEW_CAMERAS:
            if e["start"] - last > 40 + 1e-6:
                fv = next((x for x in entries if x["start"] <= last + 40 + 0.05 and x["end"] > last + 40 - 1e-6), None) or next((x for x in entries if x["start"] >= last + 40 - 1e-6), e)
                F.append(f"shot {fv.get('n')}: no new camera word for 40 s of film (use punch, follow, reveal, dive, rise or lean)")
            last = max(last, e["start"])
            if last >= total_end - 1e-9: pass
    if total_end - last > 40 + 1e-6:
        fv = next((x for x in entries if x["start"] <= last + 40 + 0.05 and x["end"] > last + 40 - 1e-6), None) or entries[-1]
        F.append(f"shot {fv.get('n')}: no new camera word for 40 s of film (use punch, follow, reveal, dive, rise or lean)")
    return F


def _alt_camera(word):
    return {"still": "push", "push": "still", "pull": "still", "slide": "still", "push_slide": "still",
            "punch": "push", "follow": "slide", "reveal": "pull", "dive": "push", "rise": "slide", "lean": "push"}.get(word, "push")


def _fallback_camera(word):
    return {"punch": "push", "follow": "slide", "reveal": "pull", "dive": "push", "rise": "slide", "lean": "push"}.get(word, "push")


def _mend_cameras(shots, by_time=False, include_unknown=False, say_by_n=None, origin=0.0):
    raw = json.loads(json.dumps(shots)) if isinstance(shots, list) else shots
    if not isinstance(raw, list): return raw, []
    say_by_n = say_by_n or {}; msgs = []
    def note(s, old, new, why):
        msgs.append(f"shot {s}: {old} -> {new} ({why})")
    def entries(): return _camera_views(raw, by_time)
    def start_for(e):
        if by_time: return e["start"]
        shot = e["shot"]; t0 = shot.get("t0")
        base = float(t0) if isinstance(t0, (int, float)) and not isinstance(t0, bool) else 0.0
        if shot.get("cuts"):
            return base + sum(float(v.get("secs") or 0) for v in views_of(shot)[:e["vi"]])
        return base
    # impossible new words and unknown words
    for e in entries():
        v = e["view"]; c = v.get("camera")
        if e["shot"].get("safe"): continue
        if v.get("look_at") is not None and not _look_at_of(v):
            note(e["n"], c, c, "look_at not in 0..1"); v.pop("look_at", None)
        if c in NEW_CAMERAS:
            try: _make_cam(v, c, e["secs"] or v.get("secs") or 3, start_for(e), e["shot"].get("hits"))
            except Exception:
                fb = _fallback_camera(c); note(e["n"], c, fb, "cannot be made"); v["camera"] = fb; v.pop("look_at", None)
        elif include_unknown and c not in CAMERAS:
            note(e["n"], c, "push", "not in menu"); v["camera"] = "push"; v.pop("look_at", None)
    # speaking face rule
    for e in entries():
        v = e["view"]; c = v.get("camera"); sw = say_by_n.get(e["n"], v.get("words", ""))
        if e["shot"].get("safe"): continue
        if _has_speaking_face(v) and _say_count(sw, v) > 3 and c not in ("still", "push", "lean"):
            note(e["n"], c, "push", "speaking face over three words"); v["camera"] = "push"; v.pop("look_at", None)
    # film rules, by code, until clean (bounded)
    for _ in range(max(4, 2 * len(raw) + 10)):
        es = entries(); changed = False
        # three in a row: change the middle of the first triple
        for i in range(2, len(es)):
            c = es[i].get("camera")
            if c in CAMERAS and es[i - 1].get("camera") == c and es[i - 2].get("camera") == c:
                mid = es[i - 1]
                if mid["shot"].get("safe"): continue
                nw = _alt_camera(c); note(mid["n"], c, nw, "three alike"); mid["view"]["camera"] = nw; mid["view"].pop("look_at", None); changed = True; break
        if changed: continue
        # punch spacing
        lp = None
        for e in es:
            if e.get("camera") == "punch":
                if lp is not None and e["start"] - lp < 6 - 1e-6:
                    if e["shot"].get("safe"): lp = e["start"]; continue
                    note(e["n"], "punch", "push", "punch within six seconds"); e["view"]["camera"] = "push"; e["view"].pop("look_at", None); changed = True; break
                lp = e["start"]
        if changed: continue
        # coverage: find first gap > 40 s
        total_end = max((e["end"] for e in es), default=float(origin)); last = float(origin); gap = None
        for e in es:
            if e.get("camera") in NEW_CAMERAS:
                if e["start"] - last > 40 + 1e-6: gap = last + 40; break
                last = max(last, e["start"])
        if gap is None and total_end - last > 40 + 1e-6: gap = last + 40
        if gap is not None:
            cand = [i for i, e in enumerate(es) if e["start"] <= gap + 1e-6]
            order = list(reversed(cand)) if cand else list(range(len(es) - 1, -1, -1))
            done = False
            for i in order:
                e = es[i]; v = e["view"]; old = v.get("camera")
                if e["shot"].get("safe"): continue
                speaking = _has_speaking_face(v) and _say_count(say_by_n.get(e["n"], v.get("words", "")), v) > 3
                for nw in ("lean", "rise", "dive", "reveal", "follow", "punch"):
                    if nw == old or (speaking and nw not in ("still", "push", "lean")): continue
                    try: _make_cam(v, nw, e["secs"] or v.get("secs") or 3, start_for(e), e["shot"].get("hits"))
                    except Exception: continue
                    v["camera"] = nw; note(e["n"], old, nw, "new word due within 40 s"); done = True; break
                if done: break
            if done: changed = True
        if not changed: break
    return raw, msgs


def _mend_moments(shots_list, sheets_list, most=MOMENT_MAX_S):
    """For any view whose place is a moment field: strip figure, face, poses, stride and thing layers; if longer than `most` (1.8 s; a whole act where the pictures really move) and sharing a shot with another view, cap it there and give the excess to the neighbouring view (before, else after)."""
    mfields = _moment_fields(sheets_list)
    if not mfields or not isinstance(shots_list, list): return shots_list, []
    out = json.loads(json.dumps(shots_list)); msgs = []
    drop = ("alive", "poses", "stride", "face", "thing")
    for s in out:
        if not isinstance(s, dict): continue
        cuts = s.get("cuts") if isinstance(s.get("cuts"), list) and s.get("cuts") else None
        views = cuts if cuts else [s]
        for v in views:
            if not _is_moment_view(v, mfields): continue
            kept = [l for l in v.get("layers") or [] if not (isinstance(l, dict) and any(k in l for k in drop))]
            if len(kept) != len(v.get("layers") or []):
                msgs.append(f"shot {s.get('n')}: stripped cutout layer(s) over moment field")
                v["layers"] = kept
        if cuts:
            for vi, v in enumerate(cuts):
                if not _is_moment_view(v, mfields): continue
                secs = v.get("secs")
                if isinstance(secs, (int, float)) and not isinstance(secs, bool) and float(secs) > most + 1e-9:
                    extra = round(float(secs) - most, 3)
                    nbr = next((cuts[j] for j in (vi - 1, vi + 1) if 0 <= j < len(cuts) and not _is_moment_view(cuts[j], mfields)), None)
                    if isinstance(nbr, dict) and isinstance(nbr.get("secs"), (int, float)) and not isinstance(nbr.get("secs"), bool):
                        v["secs"] = most
                        nbr["secs"] = round(float(nbr["secs"]) + extra, 3)
                        msgs.append(f"shot {s.get('n')}: cut {vi + 1} moment view capped at {most:g} s (+{extra:g} s to neighbour)")
            s["layers"] = copy_layers(cuts[0]["layers"])
            if cuts[0].get("camera"): s["camera"] = cuts[0]["camera"]
    return out, msgs


def _log_cam_mend(msgs):
    if msgs: log("painted cameras mended: " + "; ".join(msgs[:4]) + (" ..." if len(msgs) > 4 else ""), "INFO")


GOLD_INK = [63, 210, 255]      # #FFD23F, the gold of every word of ours


def _power_ink(colour):
    c = str(colour or "").strip().lower()
    if c.startswith("#") and len(c) == 7:
        try: return [int(c[5:7], 16), int(c[3:5], 16), int(c[1:3], 16)]
        except Exception: pass
    for w, ink in (("red", [40, 40, 220]), ("crimson", [50, 30, 200]), ("orange", [40, 140, 245]), ("yellow", [40, 230, 240]), ("gold", GOLD_INK),
                   ("green", [60, 180, 70]), ("emerald", [70, 160, 50]), ("cyan", [220, 220, 50]), ("teal", [160, 150, 40]), ("blue", [220, 90, 40]),
                   ("azure", [230, 120, 40]), ("white", [245, 245, 235]), ("black", [25, 20, 20]), ("silver", [200, 200, 200]), ("grey", [140, 140, 140]),
                   ("gray", [140, 140, 140]), ("pink", [180, 130, 250]), ("violet", [210, 70, 150]), ("purple", [200, 60, 140]), ("brown", [50, 90, 140])):
        if w in c: return ink
    return GOLD_INK


def loud_quad(faces=()):
    """Where a loud word stands (four corners, parts of the picture): the upper middle, large; beside a face that would lie under it."""
    y0, y1 = .07, .42; under = lambda a, b: [f for f in faces or () if a - .04 < f[0] < b + .04 and f[1] < y1 + .06]
    x0, x1 = (.22, .78) if not under(.22, .78) else min(((.53, .97), (.03, .47)), key=lambda s: (len(under(*s)), -min((abs(f[0] - sum(s) / 2) for f in faces), default=0)))
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def _power_letters(shot, sheets_list=None, faces=()):
    """The film's one spoken power word as loud letters: only on a shot where it flies (a carries layer) and only when this shot's own words say it; other capitals are never lettered (29 Dec 2026)."""
    look = _power_look_shape((shot or {}).get("power_look")) or film_power_look(sheets_list)
    if not look: return []
    words = str(look.get("what") or "").split()
    if len(words) != 1: return []          # only a power whose own word is one spoken word is lettered
    word = words[0]
    flying = [l for l in (shot or {}).get("layers") or [] if isinstance(l, dict) and "carries" in l]
    said = " ".join(str((shot or {}).get(k) or "") for k in ("say", "text", "power_word", "power_words", "spoken_word", "spoken_words", "shout", "shouts"))
    if not flying or not re.search(r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])", said, re.I): return []
    times = [float(t) for t, _x, _y in _track_data(_carry_data(flying[0])) if t is not None]
    t0 = min(times) if times else 0.0
    t1 = (max(times) if times else float(shot.get("secs") or 3)) + .8
    return [{"text": word.upper(), "quad": loud_quad(faces), "free": True, "faces": [[float(v) for v in f[:2]] for f in faces or ()], "t0": round(t0, 3), "t1": round(t1, 3), **({"hit": round(max(times), 3)} if times else {}),
             "ink": _power_ink(look.get("colour")), "colour": look.get("colour"), "what": look.get("what"), "sheet": look.get("sheet"), "by": "code"}]


LOUD_NEAR_S, LOUD_LETTERS = 1.5, 9      # a deed that lands so soon after the hero's order belongs to it; an order longer than so many letters is read slower than it is said


def loud_words(out, script, v):
    """1 Jan 2027: in a film whose hero's word does the deed, his order of one word (NO, SIT) stands large on the picture from the word until LOUD_AFTER_S after the deed, eyelaws.LOUD_MOST times at most: a scene painted whole has no layer that carries the word (_power_letters), and so never showed it. Laid on the finished segments (paintfilm.segments), never
    on the plan: a plan with letters is not brought into motion (paintalive.stands), and flowplan.marked takes them off. A film that already letters such a word in its plans stays as it is. Never raises, never holds."""
    try:
        from whatifs import eyelaws as EY, paintfilm as PF, stagesound as SO
        if not out or not SO._power_film(script) or any(q.get("by") == "code" for s in out for q in s["plan"].get("letters") or []): return out
        lines, rows, painted = script.get("lines") or [], script.get("rows") or [], script.get("painted") or {}; shots, fps = painted.get("shots") or [], out[0]["fps"]; found = []
        for o in SO._power_orders(script, PF._clock_of(v)):
            word = "".join(c for c in str(lines[o["line"]].get("say") or "") if c.isalnum() or c in " '-").strip()
            if word and " " not in word and len(word) <= LOUD_LETTERS: found.append((o["t0"], bool(lines[o["line"]].get("climax")) or any(r.get("climax") for r in rows if isinstance(r, dict) and r.get("line") == o["line"]), (word.upper(), o["t1"])))
        if not found: return out
        blows = PF.strikes(script, v); film_look = film_power_look((painted.get("sheets") or ()), script.get("paper"), script) or {}
        for a, _climax, (word, end) in EY.loudest(found):
            b = max([end] + [t for t in blows if a <= t <= end + LOUD_NEAR_S]) + EY.LOUD_AFTER_S; ink = None
            for i, seg in enumerate(out):
                if seg["to"] <= a * fps or seg["from"] >= b * fps: continue
                shot = shots[seg["shot"]] if seg["shot"] < len(shots) and isinstance(shots[seg["shot"]], dict) else {}
                view = ((shot.get("cuts") or [])[seg["view"]:] or [shot])[0]; at = [(painted.get("fields") or {}).get(str(l.get("place"))) or {} for l in view.get("layers") or [] if isinstance(l, dict) and l.get("place")]
                near = [[float(v) for v in q[:3]] for f in at for q in (f.get("eyes") or f.get("faces") or [f.get("face"), f.get("face2")]) if isinstance(q, (list, tuple)) and len(q) >= 2]      # each view has faces of its own; the drawer finds the empty place (wordplace.settle)
                flow = shot.get("flow") or {}; low = len(near) < len(flow.get("who") or []) + len(flow.get("also") or [])      # somebody of this scene has a face the look did not name: the word keeps to the low third
                if ink is None: ink = _power_ink(((shot.get("flow") or {}).get("power_look") or film_look).get("colour"))
                off = seg["shot_from"] / fps + (seg["plan"].get("span") or [0])[0]      # the drawer counts from where a plan's span begins
                out[i] = seg = dict(seg, plan=dict(seg["plan"], letters=list(seg["plan"].get("letters") or []) + [{"text": word, "quad": loud_quad(near), "free": "low" if low else True, "faces": near, "t0": round(a - off, 3), "t1": round(b - off, 3), "ink": ink, "by": "code"}]))
    except Exception as e: log(f"the hero's order was not written on the picture ({type(e).__name__}: {scrub(e)[:100]})", "WARN")
    return out


_CROWDS = r"(?:crowds?|army|armies|mob|throng|multitudes?|hordes?|procession|audience|ranks|giants?|giantess|titans?)"
CROWD_RE, NO_CROWD_RE = re.compile(r"\b" + _CROWDS + r"\b", re.I), re.compile(r"\b(?:no|without|empty of|not a)\s+(?:\w+\s+)?" + _CROWDS + r"\b", re.I)


def _stir_crowd(layers, asked, files, sheets_list, secs):
    """A crowd or a giant painted as one sheet, alone for more than two seconds: nothing of it lived. Its front row now sways slowly against the back; a lone giant's head and shoulders, so its feet stay."""
    if secs <= 2.0:
        return
    crowd = {}
    for s in sheets_list or []:
        text = " ".join(str(s.get(k) or "") for k in ("id", "of", "look")).replace("_", " ")
        if CROWD_RE.search(NO_CROWD_RE.sub(" ", text)):
            for f in s.get("fields") or []:
                crowd[(files.get(f.get("name")) or {}).get("pic")] = True
    theirs = lambda name: (files.get(name) or {}).get("pic") in crowd
    if any(isinstance(l, dict) and (any(k in l for k in ("poses", "face", "stride", "carries", "force")) or ("alive" in l and not theirs(l["alive"]))) for l in asked):
        return      # somebody acts in front
    for L in layers:
        if not isinstance(L, dict) or L.get("pic") not in crowd or L.get("fields") or "path" in L:
            continue
        lone = bool(L.get("lids")) or any(isinstance(l, dict) and "alive" in l for l in asked)
        band = [[-.1, -.1], [1.1, -.1], [1.1, .45], [-.1, .45]] if lone else [[-.1, .62], [1.1, .62], [1.1, 1.1], [-.1, 1.1]]
        L["fields"] = [{"kind": "pull", "at": [.5, .3 if lone else .8], "r": [3, 3], "core": .9, "d": [.004, 0], "when": {"f": .17}, "in": band, "soft": .04}]
        return


# ------------------------------------------------------------------ D1: five weak moments, mended where the shot is planned
STRIDE_FIELD_RE = re.compile(r"\b(stride|mid-?stride|running)\b", re.I)
FLY_RE = re.compile(r"\b(fl(?:y|ies|ying|ew|own)|flight|soar\w*|hover\w*|glid\w*|leap\w*|jump\w*|vault\w*|div(?:e|es|ing)|mid-?air|airborne)\b", re.I)
_SIT_RE, _LEAN_RE, _FALL_RE = re.compile(r"\b(sit|sits|sitting|seated|sat)\b", re.I), re.compile(r"\blean(?:s|ing|ed)?(?: \w+)? (?:on|against)\b|\blean(?:s|ing|ed)? back\b", re.I), re.compile(r"\b(fall|falls|falling|tumbl\w+|toppl\w+|plung\w+)\b", re.I)
_PROP_RE = re.compile(r"\blean\w* on (?:a|his|her|their|the) (?:own )?(?:staff|cane|stick|crutch|sword|spear|broom)\b", re.I)
_FLOOR_RE = re.compile(r"\b(?:sit\w*|seated|sat) (?:\w+ ){0,2}on (?:the )?(?:ground|floor|grass|sand|earth|snow|steps?)\b", re.I)
_BLOWS = ("hit", "bolts", "swords", "knee", "wave", "slash", "ground", "meteor", "dust")      # what can throw somebody, seen
SPLIT_RE = re.compile(r"\b(splits|splitting|(?:splits?|cracks?|breaks?|breaking|broke|cleaves?|cuts?|slic\w+|tears?|snaps?) (?:\w+ )?(?:(?:in|into) (?:two|half|halves)|apart|open)|shatters|shattering)\b", re.I)


def _field_text(sheets_list, field):
    """(the field's own name and words, its sheet)."""
    for s in sheets_list or []:
        for f in s.get("fields") or []:
            if isinstance(f, dict) and f.get("name") == field:
                return str(field).replace("_", " ") + " " + str(f.get("text") or ""), s
    return str(field).replace("_", " "), {}


def _pose_of(text):
    if FLY_RE.search(text): return "flying"
    if _FALL_RE.search(text): return "falling"
    if _SIT_RE.search(text) and not _FLOOR_RE.search(text): return "sitting"
    if _LEAN_RE.search(text) and not _PROP_RE.search(text) and not STRIDE_FIELD_RE.search(text): return "leaning"
    return "standing"


def _being_fields(l):
    if not isinstance(l, dict) or "stride" in l or l.get("leap"): return []
    if isinstance(l.get("alive"), str): return [l["alive"]]
    return [x for x in l.get("poses") or [] if isinstance(x, str)] if isinstance(l.get("poses"), list) else []


def _in_air(l, field=None):
    """Does the layer set its being above the ground: a way, or a pose's place, with the feet high in the picture (a standing being's "at" is a shift from the middle, not a place)."""
    pts = [p for p in (_point(l.get("from")), _point(l.get("to"))) if p]
    at = l.get("at")
    if isinstance(l.get("poses"), list):
        if field is not None and isinstance(at, list) and len(at) == len(l["poses"]):      # each picture is judged where it is shown: a jump starts on the ground
            at = [a for a, x in zip(at, l["poses"]) if x == field]
        pts += [p for p in ([_point(at)] if _point(at) else [_point(x) for x in at] if isinstance(at, list) else []) if p]
    return any(p[1] < .6 for p in pts)      # under the horizon is ground, seen near or far


def _floating(view, sheets_list, mfields):
    """The beings that stand in the air with nothing seen to hold them: [(layer index, field, pose)]."""
    out = []
    layers = [l for l in view.get("layers") or [] if isinstance(l, dict)]
    for i, l in enumerate(layers):
        for field in _being_fields(l):
            text, sheet = _field_text(sheets_list, field)
            pose = _pose_of(text)
            if pose == "flying" or (pose == "standing" and not _in_air(l, field)):
                continue
            me = str(sheet.get("of") or field).lower()
            others = [x for x in layers if x is not l]
            held = any("thing" in x or "force" in x or (isinstance(x.get("place"), str) and x["place"] in mfields) or
                       any(str(_field_text(sheets_list, f)[1].get("of") or f).lower() != me for f in _being_fields(x) + ([x["face"]] if isinstance(x.get("face"), str) else [])) for x in others)
            if pose in ("falling", "standing"):
                held = held or any(x.get("piece") in _BLOWS for x in others)
            if not held:
                out.append((i, field, pose))
    return out


def _pick_field(field, sheets_list, air):
    """The best field of the same being there is: in the air a flying or leaping one, else a standing one."""
    of = str(_field_text(sheets_list, field)[1].get("of") or "").lower()
    got = []
    for s in sheets_list or []:
        if s.get("kind") in ("figure", "move") and str(s.get("of") or "").lower() == of:
            for f in s.get("fields") or []:
                text = str(f.get("name") or "").replace("_", " ") + " " + str(f.get("text") or "")
                if f.get("name") != field and not STRIDE_FIELD_RE.search(text):
                    got.append((f["name"], _pose_of(text), s.get("kind")))
    want = "flying" if air else "standing"
    return next((n for n, pose, kind in sorted(got, key=lambda x: x[2] != "figure") if pose == want), None)


def _pose_law(shot, sheets_list, mfields):
    bad = _floating(shot, sheets_list, mfields)
    if not bad: return shot
    layers = [dict(l) if isinstance(l, dict) else l for l in shot.get("layers") or []]
    tables = [l for l in layers if isinstance(l, dict)]
    for i, field, _pose in bad:
        l = tables[i]
        air = _in_air(l, field)
        new = _pick_field(field, sheets_list, air)
        if new is None and air:      # no flying picture at all: he stands on the ground instead
            new = _pick_field(field, sheets_list, False)
            if new is not None:
                for k in ("from", "to", "path", "turn", "to_size"): l.pop(k, None)
                l["at"] = "centre"
        if new is None: continue
        if l.get("alive") == field: l["alive"] = new
        elif isinstance(l.get("poses"), list): l["poses"] = [new if x == field else x for x in l["poses"]]
    return dict(shot, layers=layers)


def _runner_law(shot, sheets_list):
    """A single picture never slides across the ground while its being runs: the stride pictures, else a moment painted whole, else a leap."""
    said = _texts(shot)
    layers = list(shot.get("layers") or [])
    for i, l in enumerate(layers):
        fields = _being_fields(l)
        size = l.get("size", shot.get("size", "whole"))
        if not fields or len(set(fields)) != 1 or size == "small" or (_pose_size if "poses" in l else _size_num)(size[0] if isinstance(size, list) and size else size) < .3:      # a far crowd needs no legs
            continue
        field = fields[0]
        text, sheet = _field_text(sheets_list, field)
        pts = _trajectory(l)
        if len(pts) < 2 or max(p[0] for p in pts) - min(p[0] for p in pts) <= 0.12:
            continue
        if not (((_run_hit(said) or STRIDE_FIELD_RE.search(text)) and not FREE_RE.search(said))):
            continue
        being = str(sheet.get("of") or "").lower()
        own = [s for s in sheets_list or [] if str(s.get("of") or "").lower() == being]
        way = {"from": list(pts[0]), "to": list(pts[-1]), "size": size}
        stride = _stride_sheet(sheets_list, being=being)
        pair = [f["name"] for s in own if s.get("kind") in ("figure", "move") for f in s.get("fields") or []
                if STRIDE_FIELD_RE.search(str(f.get("name") or "").replace("_", " ") + " " + str(f.get("text") or ""))]
        moment = next((f["name"] for s in sheets_list or [] if _is_moment(s) and being in [str(b).strip().lower() for b in s.get("beings") or []] for f in s.get("fields") or []), None)
        if stride or len(pair) >= 2:
            layers[i] = {"stride": str((stride or {}).get("id") or ""), "pace": _pace_of(said), **way}
            if not stride: layers[i]["fields"] = pair[:4] if len(pair) >= 4 else pair[:2]
            if _pose_of(text) == "standing" and not STRIDE_FIELD_RE.search(text): layers[i]["rest"] = field      # arrived, it stands: never frozen mid-stride
        elif moment:
            return dict(shot, layers=[{"place": moment}] + [x for x in layers if isinstance(x, dict) and "piece" in x], camera="push")
        elif _pace_of(said) == "walk":      # one picture and no steps to take: he stands where the middle of his way is, never slid
            high = float((_pose_size if "poses" in l else _size_num)(size[0] if isinstance(size, list) and size else size))
            feet = [round((pts[0][0] + pts[-1][0]) / 2, 4), round(min(.97, (pts[0][1] + pts[-1][1]) / 2 + (0 if "poses" in l else .45 * high)), 4)]      # a way gives the middle of a picture, a pose its feet
            layers[i] = {"poses": [field, field], "at": [feet, feet], "size": high, "when": [0, .1]}
        else:
            leap = next((f["name"] for s in own if s.get("kind") in ("figure", "move") for f in s.get("fields") or []
                         if FLY_RE.search(str(f.get("name") or "").replace("_", " ") + " " + str(f.get("text") or ""))), field)
            secs = float(shot.get("secs") or 2.0)
            layers[i] = {"poses": [field, leap], "leap": True, "at": [way["from"], way["to"]], "size": way["size"], "when": [0, round(min(secs * .75, 1.0), 3)]}
        camera = shot.get("camera")
        if camera == "follow" and "stride" not in layers[i]: camera = "push"
        shot = dict(shot, layers=layers, camera=camera)
    return shot


def _split_law(shot, sheets_list):
    """A thing that splits is one layer that breaks (paintlive.Split), never two pictures pushed apart under a drawn line."""
    layers = list(shot.get("layers") or [])
    things = [(i, l) for i, l in enumerate(layers) if isinstance(l, dict) and isinstance(l.get("thing"), str)]
    halves = [(i, l) for i, l in things if re.search(r"\b(half|halves)\b", _field_text(sheets_list, l["thing"])[0], re.I)]
    said = _texts(shot)
    spot = lambda l: _point(l.get("from")) or [.5 + _at_xy(l.get("at", "centre"))[0], .45 + _at_xy(l.get("at", "centre"))[1] * 16 / 9]
    end = lambda l: _point(l.get("to")) or spot(l)
    apart = lambda f: max(f(l)[0] for _i, l in halves) - min(f(l)[0] for _i, l in halves)
    # it breaks NOW: the words say so, or a crack is drawn over the halves, or a blow drives them apart; halves that only lie there stay as they are
    if len(halves) == 2 and (SPLIT_RE.search(said) or any(isinstance(l, dict) and l.get("piece") in ("seam", "slash", "jag") for l in layers) or (shot.get("hits") and apart(end) > apart(spot) + .1)):
        parts = halves
    elif len(things) == 1 and SPLIT_RE.search(said) and shot.get("hits"):
        parts = things
    else:
        return shot
    parts = sorted(parts, key=lambda x: (0 if re.search(r"\bleft\b", _field_text(sheets_list, x[1]["thing"])[0], re.I) else 1, end(x[1])[0]))
    secs = float(shot.get("secs") or 3.0)
    hits = _hit_locals(shot, secs, shot.get("t0") if isinstance(shot.get("t0"), (int, float)) else None)
    at = [round(sum(spot(l)[k] for _i, l in parts) / len(parts), 4) for k in (0, 1)]
    one = {"split": [l["thing"] for _i, l in parts], "at": at, "size": round(min(.9, max(.45, max(_size_num(l.get("size", "whole")) for _i, l in parts))), 3),
           "t0": round(hits[0] if hits else min(.3 * secs, .6), 3)}
    gone = {i for i, _l in parts} | {i for i, l in enumerate(layers) if isinstance(l, dict) and l.get("piece") in ("seam", "slash", "jag")}
    first = min(i for i, _l in parts)
    return dict(shot, layers=[one if i == first else l for i, l in enumerate(layers) if i == first or i not in gone])


def plan(shot, files, sheets_list=None):
    """One painted shot as paintshot's own plan (film): field names become the picture files given in files ({pic, eyes, mouth, chest, hair, ground}), a point that is missing leaves blink, breath or hair out, and the plan is refused unless paintshot.check accepts it without drawing. A shot with cuts returns one plan a cut, in order, sharing the shot's seconds order and sound (its hits ride on every cut's plan)."""
    if isinstance((shot or {}).get("cuts"), list) and shot.get("cuts"):
        out = []; at = 0.0
        base = float(shot["t0"]) if isinstance(shot.get("t0"), (int, float)) and not isinstance(shot.get("t0"), bool) else 0.0
        for c in shot["cuts"]:
            sub = {"n": shot.get("n"), "secs": c.get("secs"), "layers": c.get("layers"), "camera": c.get("camera"), "words": shot.get("words", ""),
                   **({"size": c["size"]} if "size" in c else ({"size": shot["size"]} if "size" in shot else {})),
                   **({"look_at": copy_layers(c["look_at"])} if "look_at" in c else ({"look_at": copy_layers(shot["look_at"])} if "look_at" in shot else {})),
                   **(_holds(c) if _holds(c) else _holds(shot)),
                   **({"light": c["light"]} if "light" in c else ({"light": shot["light"]} if "light" in shot else {})),
                   **({"hits": shot["hits"]} if isinstance(shot.get("hits"), list) else {}), **{k: shot[k] for k in ("say", "text", "power_look", "foe_power_look", "power", "power_use", "power_word", "power_words", "shout") if k in shot}, "_start": base + at}
            out.append(plan(sub, files, sheets_list))
            at += float(c.get("secs") or 0.0)
        return out
    if on() and isinstance(shot, dict):
        from whatifs import eyelaws as EY
        shot = _split_law(_pose_law(_runner_law(shot, sheets_list), sheets_list, _moment_fields(sheets_list)), sheets_list)      # runners first: who runs is on a surface, not in the air
        shot = EY.pin(shot, sheets_list)
    files = files or {}; ground_by = {}; sheet_kind = {}
    for s in sheets_list or []:
        for f in s.get("fields") or []:
            ground_by[f["name"]] = s.get("ground"); sheet_kind[f["name"]] = s.get("kind")
    def info(field):
        if field not in files: raise ValueError(f"no picture for field '{field}'")
        return files[field] or {}
    def pic(field):
        p = info(field).get("pic")
        if not isinstance(p, str) or not p: raise ValueError(f"field '{field}' has no pic")
        return p
    def ground(field): return info(field).get("ground") or ground_by.get(field) or "green"
    def force_sheet(sid):
        if sheets_list is None: return None
        sh = next((x for x in sheets_list if isinstance(x, dict) and str(x.get("id") or "") == sid), None)
        if sh is None: raise ValueError(f"force sheet '{sid}' is not on any sheet")
        if str(sh.get("kind") or "") != "force": raise ValueError(f"sheet '{sid}' is a {sh.get('kind')} sheet and cannot be used as a force")
        return sh
    def force_pics(sid, sh=None):
        sh = force_sheet(sid) if sh is None and sheets_list is not None else sh
        out = {}
        names = [str(f.get("name") or "") for f in (sh or {}).get("fields") or [] if isinstance(f, dict)]
        for nm in names + ["front", "body", "close", "word", "pieces"]:
            if nm in out or nm not in files: continue
            rec = files[nm] or {}; p = rec.get("pic") if isinstance(rec, dict) else rec
            if isinstance(p, str) and p: out[nm] = p
        if not out.get("front") and sid in files:
            rec = files[sid] or {}; p = rec.get("pic") if isinstance(rec, dict) else rec
            if isinstance(p, str) and p: out["front"] = p
        return out
    def make_force(l, sid, path, go, end, say):
        sh = force_sheet(sid)
        pics = force_pics(sid, sh)
        if not pics.get("front"):
            log(f"force sheet '{str(sid)[:40]}' has no front picture: light stands where it would go", "WARN")
            return PS.piece("bolts", **piece_full({"piece": "bolts", "at": list(path[0][:2]), "t0": go[0]}, shot))
        return PS.force(pics["front"], path, go=go, end=end, say=say, force=sid, pics=pics, near=l.get("near", .5) if isinstance(l, dict) else .5)
    def force_from_piece(l, sid):
        secs = float(shot.get("secs") or 3.0); t0, t1 = _piece_times(l, secs); path = _force_path_from_piece(l)
        return make_force(l, sid, path, [t0, t1], "hit", False)
    layers = []; heads = []; faces = []; asked = list(shot.get("layers") or [])
    back = [x for x in asked if isinstance(x, dict) and x.get("piece") in ("sky", "stars")]
    if back:      # what fills the whole picture is a background wherever it was named: a star sky named last covered the scene for a second and a half (29 Dec 2026)
        asked = [x for x in asked if not any(x is y for y in back)]
        if not any(isinstance(x, dict) and ("place" in x or "change" in x) for x in asked): asked[0:0] = back      # a painted place is the better sky: the drawn one would hide it
    if on():      # what crosses the picture passes behind a face, never over it; what comes at the viewer stays in front
        from whatifs import eyelaws as EY
        asked = EY.behind_faces(asked, sheets_list)
    _pw = " ".join(str(x.get(k) if k == "place" or not isinstance(x.get(k), dict) else x[k].get("to")) for x in asked if isinstance(x, dict) for k in ("place", "change") if k in x).replace("_", " ").replace("-", " ")
    _seat_place = "water" if re.search(r"\b(sea|ocean|waves?|water|river|lake|trough|surf)\b", _pw, re.I) else ("sky" if not _pw.strip() or re.search(r"\b(sky|clouds?|space|stars?)\b", _pw, re.I) else "ground")
    _air = lambda names: names and all(FLY_RE.search(_field_text(sheets_list, x)[0]) for x in names)      # in the air: no foam ring, no contact line
    _NO_FEET_SIZE = {"waist", "chest", "face", "knees", "head", "close"}
    for l in asked:
        if "place" in l:
            _p = PS.place(pic(l["place"]), near=l.get("near", 0))
            if on():      # a place is drawn a little larger than the frame, so no rim of its field can show (off: the plan as before)
                _p["size"] = 1.06
            inf = files.get(l["place"]) if isinstance(l.get("place"), str) else None
            if isinstance(inf, dict) and inf.get("faces") and inf.get("wh"):      # RULES 64: where the painted moment's faces stand in the frame
                pw, ph = inf["wh"]; f_ = max(1920.0 / pw, 1080.0 / ph) * float(_p.get("size") or 1)
                faces += [[.5 + (float(x) - .5) * pw * f_ / 1920, .5 + (float(y) - .5) * ph * f_ / 1080] for x, y in inf["faces"]]
            layers.append(_p)
        elif "force" in l:
            sid = l.get("force")
            if not isinstance(sid, str) or not sid.strip(): raise ValueError("a force layer has no force sheet id")
            secs = float(shot.get("secs") or 3.0)
            raw = l.get("path") if isinstance(l.get("path"), list) else []; pts = []
            for p in raw:
                if isinstance(p, (list, tuple)) and len(p) >= 2 and _numv(p[0]) and _numv(p[1]):
                    size = float(p[2]) if len(p) >= 3 and _numv(p[2]) and float(p[2]) > 0 else .3
                    pts.append([float(p[0]), float(p[1]), size])
            if not 2 <= len(pts) <= 5: raise ValueError("a force layer's path is not two to five places")
            go = l.get("go")
            go = [float(go[0]), float(go[1])] if isinstance(go, (list, tuple)) and len(go) == 2 and all(_numv(x) for x in go) else [0.0, secs]
            t0 = max(0.0, min(go[0], secs - .2)); t1 = max(t0 + .2, min(go[1], secs))      # a time out of the shot is brought into it: never a safe shot for a number
            end = str(l.get("end") or "") if str(l.get("end") or "") in ("hit", "stay", "at us") else "hit"
            layers.append(make_force(l, sid, pts, [round(t0, 3), round(t1, 3)], end, bool(l.get("say", False))))
        elif l.get("piece") == "dust" and on() and any(isinstance(x, dict) and any(k in x for k in ("alive", "poses", "face", "place")) for x in asked): pass      # RULES 67, 69 (in a painted place too: grey puffs hung over a stair with nobody there): a being's own feet throw their dust where they strike (paintseat); a second cloud at a guessed height lay over an arm, or beside a runner in the air
        elif l.get("piece") in ("dust", "ground") and _is_moment_view(shot, _moment_fields(sheets_list)): pass      # RULES 62: its ground is painted, nobody knows where: the puffs lay over belts and faces
        elif "piece" in l:
            long = bool(sheets_list) and l["piece"] in FORCE_LONG_PIECES and _piece_duration_secs(l, float(shot.get("secs") or 3.0)) > .5
            sid = _force_match(l, sheets_list, _texts(shot)) if long else None
            if sid: layers.append(force_from_piece(l, sid))
            elif l["piece"] in NOT_OFFERED:      # a paper that still names it: the ripple's way becomes the front of pressed air; anything else is left out
                way = l.get("path") if isinstance(l.get("path"), list) and l["path"] and isinstance(l["path"][0], (list, tuple)) else None; n = NOT_OFFERED[l["piece"]]
                if n: layers.append(PS.piece(n, **piece_full({"piece": n, "at": l.get("at") or (list(way[0][:2]) if way else None), "t0": l.get("t0")}, shot)))      # the paper spikes of the old roar are the light of power at its source
            else: layers.append(PS.piece(l["piece"], **piece_full(l, shot)))
        elif "poses" in l:
            secs = float(shot.get("secs") or 0); whens = l.get("when") if isinstance(l.get("when"), list) else []
            made = []
            ats = l.get("at") if isinstance(l.get("at"), list) else []
            for i, field in enumerate(l.get("poses") or []):
                inf = info(field); chest = _point(inf.get("chest")); fs = []
                if chest: fs += _breath_fields(chest)
                hf = _hair_field(inf.get("hair"))
                if hf: fs.append(hf)
                at_i = ats[i] if i < len(ats) else l.get("at", "centre")
                size_i = l.get("size")[i] if isinstance(l.get("size"), list) and i < len(l.get("size")) else l.get("size", "whole")
                d = {"pic": pic(field), "t": float(whens[i]) if i < len(whens) and isinstance(whens[i], (int, float)) else round(i * secs / max(1, len(l.get("poses") or [])), 3),
                     "to": _to_xy(at_i), "size": _pose_size(size_i), "foot": [.5, .97], "fields": fs,
                     "lids": inf["eyes"] if isinstance(inf.get("eyes"), list) else [],
                     **({"flip": 1} if l.get("mirror") else {}), **({"green": 1} if ground(field) == "green" else {}), **({"magenta": 1} if ground(field) == "magenta" else {})}
                if inf.get("box"): d["to"] = [d["to"][0], round(d["to"][1] + _head_in(d["to"][1], d["size"], inf["box"][1], .97, .2 if shot.get("camera") == "follow" else .04), 4)]
                made.append(d)
            for d, field in zip(made, l.get("poses") or []):
                if _air([field]): d["air"] = 1      # RULES 9: no foam ring and no contact line under this pose
            if l.get("leap") and len(made) == 2: made[1].update(hop=.14, take=round(max(.2, made[1]["t"] - .12), 3))
            _ly = PS.poses(*made, near=l.get("near", .5))
            if on(): _ly["seat"] = "none" if str(l.get("size") or "").lower() in _NO_FEET_SIZE or (not l.get("leap") and _air(l.get("poses"))) else _seat_place
            layers.append(_ly)
        elif "stride" in l:
            sid = str(l.get("stride") or ""); sheet = next((s for s in sheets_list or [] if isinstance(s, dict) and str(s.get("id") or "") == sid), None)
            names = [f["name"] for f in (sheet or {}).get("fields") or [] if isinstance(f, dict)]
            if len(names) != 4 and isinstance(l.get("fields"), list) and len(l["fields"]) == 4 and all(isinstance(x, str) for x in l["fields"]): names = list(l["fields"])
            if sheet is None and isinstance(l.get("fields"), list) and len(l["fields"]) in (2, 4) and not sid:      # the runner law's pictures, out of the being's own sheets
                names, sheet = list(l["fields"]), {"fields": [{"name": x, "text": _field_text(sheets_list, x)[0]} for x in l["fields"]]}
            if sheet is None or len(names) not in (2, 4): raise ValueError(f"stride sheet '{sid}' has no four fields")
            pace = str(l.get("pace") or sheet.get("pace") or "run").lower()
            if pace not in STRIDE_COVER: raise ValueError(f"stride pace '{pace}' is not run or walk")
            frm = _point(l.get("from")) or ([0.5, 0.92] if not isinstance(l.get("from"), str) else _to_xy(l.get("from")))
            to = _point(l.get("to")) or ([0.5, 0.92] if not isinstance(l.get("to"), str) else _to_xy(l.get("to")))
            secs = float(shot.get("secs") or 0) or 3.0
            size_raw = l.get("size")[0] if isinstance(l.get("size"), list) and l.get("size") else l.get("size", "whole")
            size_h = _pose_size(size_raw); hw = 9 / 16
            dx, dy = to[0] - frm[0], to[1] - frm[1]; dist_w = math.hypot(dx, dy * hw)
            ux_w, uy_w = (dx / dist_w, dy * hw / dist_w) if dist_w > 1e-9 else (1.0, 0.0)
            cover_w = STRIDE_COVER[pace] * size_h * hw; step_w = cover_w / 4
            lo = RUNNER_FPS_MIN if l.get("fields") and not sid else STRIDE_FPS_MIN      # the runner law's run lasts the shot: arriving early it stood frozen mid-stride
            fps = min(STRIDE_FPS_MAX, max(lo, 4 * (dist_w / secs) / cover_w)) if dist_w > 1e-9 and cover_w > 0 else STRIDE_FPS_BASE
            gait_w = cover_w * fps / 4 * secs; actual_w = min(dist_w, gait_w)
            end = [frm[0] + ux_w * actual_w, frm[1] + uy_w * actual_w / hw]
            step = [ux_w * step_w, uy_w * step_w / hw]
            travel = actual_w / step_w if step_w > 0 else 0.0
            facing = _facing_of(sheet, l)
            flip = bool((dx < -1e-9 and facing == "right") or (dx > 1e-9 and facing == "left"))
            bob_f = {"run": [0.0, 0.02, 0.008, -0.035], "walk": [0.0, 0.01, 0.004, -0.015]}[pace]
            bob = [round(b * size_h, 6) for b in bob_f]
            made = []
            for j, field in enumerate(names):
                inf = info(field); fs = []
                chest = _point(inf.get("chest"))
                if chest: fs += _breath_fields(chest)
                hf = _hair_field(inf.get("hair"))
                if hf: fs.append(hf)
                made.append({"pic": pic(field), "t": round(j / fps, 3), "to": [round(frm[0] + step[0] * j, 6), round(frm[1] + step[1] * j + bob[j], 6)],
                             "size": size_h, "foot": [.5, .97], "fields": fs, "lids": inf["eyes"] if isinstance(inf.get("eyes"), list) else [],
                             **({"flip": 1} if flip else {}), **({"green": 1} if ground(field) == "green" else {}), **({"magenta": 1} if ground(field) == "magenta" else {})})
            if isinstance(l.get("rest"), str):
                made.append({"pic": pic(l["rest"]), "t": round(len(made) / fps, 3), "to": made[-1]["to"], "size": size_h, "foot": [.5, .97], "fields": [], "lids": [], "rest": 1,
                             **({"flip": 1} if flip else {}), **({"green": 1} if ground(l["rest"]) == "green" else {}), **({"magenta": 1} if ground(l["rest"]) == "magenta" else {})})
                bob = bob + [0.0]
            lay = PS.poses(*made, near=l.get("near", .5))
            if on(): lay["seat"] = "none" if str(l.get("size") or "").lower() in _NO_FEET_SIZE else _seat_place
            lay["stride"] = {"fps": round(float(fps), 3), "pace": pace, "step": [round(step[0], 6), round(step[1], 6)],
                             "start": [round(frm[0], 6), round(frm[1], 6)], "end": [round(end[0], 6), round(end[1], 6)],
                             "travel": round(float(travel), 6), "hold": int(math.ceil(travel)) if actual_w >= dist_w - 1e-12 else None,
                             "bob": bob, "flip": flip, "cover": round(cover_w, 6)}
            lay["stride"].update(planted=1, secs=round(secs, 3), follow=int(shot.get("camera") == "follow"))      # a runner's feet meet the ground (D1), and so does a walker's: the body goes on only when the picture changes
            layers.append(lay)
        elif ("alive" in l or "face" in l) and _flies(l):
            k = "alive" if "alive" in l else "face"; inf = info(l[k]); fs = []; hf = _hair_field(inf.get("hair"))
            if hf: fs.append(hf)
            size = l.get("size", "whole"); fl = flight({**l, "size": _pose_size(size), **({"to_size": _pose_size(l["to_size"])} if "to_size" in l else {})}, shot.get("secs"))
            if inf.get("box") and all(.05 <= q[1] <= .95 and .05 <= q[2] <= .95 for q in (fl[0], fl[-1])) and abs(fl[-1][4]) < 45:      # it stays in the picture: then so does its head
                fl = [[q[0], q[1], round(q[2] + _head_in(q[2], q[3], inf["box"][1], .5), 4), *q[3:]] for q in fl]
            _ly = PS.stand(pic(l[k]), fl, near=l.get("near", .6), fields=fs, lids=inf["eyes"] if isinstance(inf.get("eyes"), list) else [],
                                   **({"green": 1} if ground(l[k]) == "green" else {}), **({"magenta": 1} if ground(l[k]) == "magenta" else {}))
            if on(): _ly["seat"] = "none"
            layers.append(_ly)
        elif "alive" in l and not (l.get("look") and isinstance(l.get("look"), str) and l.get("look") in files):
            inf = info(l["alive"]); moves = []; sz = _size_num(l.get("size", "whole")); sh = _at_xy(l.get("at", "centre")); seat = _body_seat(pic(l["alive"]), l.get("size", "whole"), sh, inf) if on() else None
            if seat: sz, sh = seat[0], seat[1]; heads.append(seat[2])
            elif inf.get("box"): sh = [sh[0], round(sh[1] + _head_in(.5 + sh[1] * 16 / 9, sz, inf["box"][1], .5) * 9 / 16, 4)]
            hf = _hair_field(inf.get("hair"))
            layers.append(PS.living(pic(l["alive"]), near=l.get("near", .6), green=1 if ground(l["alive"]) == "green" else 0, magenta=1 if ground(l["alive"]) == "magenta" else 0,
                                    hair={k: v for k, v in hf.items() if k != "kind"} if hf else None,
                                    breath=_point(inf.get("chest")), eyes=inf.get("eyes") if isinstance(inf.get("eyes"), list) else [],
                                    size=sz, shift=sh, moves=moves))
            if on(): layers[-1]["seat"] = "none" if str(l.get("size") or "").lower() in _NO_FEET_SIZE or _air([l["alive"]]) else _seat_place
        elif "face" in l:
            inf = info(l["face"]); moves = []
            mouth = _point(inf.get("mouth"))
            if l.get("speaks") and mouth: moves.append({"kind": "pull", "at": mouth, "r": .12, "d": [0, .012], "when": {"f": 2.0}})
            hf = _hair_field(inf.get("hair"))
            size, shift = _face_seat(pic(l["face"]), _size_num(l.get("size", "face")), _at_xy(l.get("at", "centre")), sum(any(k in x for k in ("alive", "poses", "face", "stride")) for x in shot["layers"] if isinstance(x, dict)) < 2, inf.get("box"))
            layers.append(PS.living(pic(l["face"]), near=l.get("near", .8), green=1 if ground(l["face"]) == "green" else 0, magenta=1 if ground(l["face"]) == "magenta" else 0,
                                    hair={k: v for k, v in hf.items() if k != "kind"} if hf else None,
                                    breath=_point(inf.get("chest")), eyes=inf.get("eyes") if isinstance(inf.get("eyes"), list) else [],
                                    size=size, shift=shift, moves=moves))
            if on(): layers[-1]["seat"] = "none"; layers[-1]["is_face"] = 1
            if l.get("speaks") and mouth: layers[-1]["speaks"] = list(mouth)      # the one movement that may repeat faster than once a second (paintshot._mouth_talks)
        elif l.get("look") and isinstance(l.get("look"), str) and (l.get("thing") or l.get("alive")) and l.get("look") in files and (l.get("thing") or l.get("alive")) in files:
            a, b = l.get("thing") or l.get("alive"), l.get("look")
            secs = float(shot.get("secs") or 3); ch_t = l.get("change_at") if isinstance(l.get("change_at"), (int, float)) else l.get("t") if isinstance(l.get("t"), (int, float)) else round(secs * .7, 3)
            at = _to_xy(l.get("at", "centre")); sz = _pose_size(l.get("size", "small" if "thing" in l else "whole"))
            made = [{"pic": pic(a), "t": 0.0, "to": at, "size": sz, "foot": [.5, .97], "fields": []}, {"pic": pic(b), "t": float(ch_t), "to": at, "size": sz, "foot": [.5, .97], "fields": []}]
            _ly = PS.poses(*made, near=l.get("near", .6))
            if on(): _ly["seat"] = "off" if "thing" in l and "alive" not in l else _seat_place
            layers.append(_ly)
        elif "carries" in l:
            d = _carry_data(l); field = d.get("field") or (l.get("carries") if isinstance(l.get("carries"), str) else None)
            pts = _track_data(d); secs = float(shot.get("secs") or 3)
            if not field or (sheet_kind and field not in sheet_kind) or len(pts) < 2 or not (files.get(field) or {}).get("pic"):
                log(f"a painted shot's flying thing cannot be drawn ({str(field)[:40]}): the shot goes without it", "WARN"); continue      # never a safe still shot for it
            inf = info(field)
            path = []
            for j, (t, x, y) in enumerate(pts):
                tt = float(t) if t is not None else secs * j / max(1, len(pts) - 1)
                path.append([round(tt, 3), round(float(x), 4), round(float(y), 4), round(_pose_size(d.get("size", "small")) * .55, 4), 0])
            h = _hit_list(l, d, shot); last = None
            for hh in h:
                tt, _pt = _hit_time_point(hh)
                if tt is not None: last = tt
            _ly = {"pic": pic(field), "near": l.get("near", .65), "path": path, "pin": [.5, .5], "fields": [],
                   **({"green": 1} if ground(field) == "green" else {}), **({"magenta": 1} if ground(field) == "magenta" else {})}
            if on(): _ly["seat"] = "off"
            layers.append(_ly)
        elif "thing" in l and l.get("pinned"):      # a window or screen: of its wall's own depth, nothing of it moves by itself
            layers.append(PS.living(pic(l["thing"]), near=next((float(x.get("near", 0)) for x in layers if isinstance(x, dict) and "pic" in x and "size" in x), 0.0), green=1 if ground(l["thing"]) == "green" else 0,
                                    magenta=1 if ground(l["thing"]) == "magenta" else 0, size=_size_num(l.get("size", "small")), shift=_at_xy(l.get("at", "centre"))))
            layers[-1]["pinned"] = 1
            if on(): layers[-1]["seat"] = "off"
        elif "thing" in l:
            fl = flight(l, shot.get("secs")); moves = []
            if fl:
                _ly = PS.stand(pic(l["thing"]), fl, near=l.get("near", .65), **({"green": 1} if ground(l["thing"]) == "green" else {}), **({"magenta": 1} if ground(l["thing"]) == "magenta" else {}))
                if on(): _ly["seat"] = "off"
                layers.append(_ly); continue
            _ly = PS.living(pic(l["thing"]), near=l.get("near", .65), green=1 if ground(l["thing"]) == "green" else 0, magenta=1 if ground(l["thing"]) == "magenta" else 0,
                                    size=_size_num(l.get("size", "small")), shift=_at_xy(l.get("at", "centre")), moves=moves)
            if on(): _ly["seat"] = "off"
            layers.append(_ly)
        elif "split" in l:
            layers.append({"split": [{"pic": pic(x), **({"green": 1} if ground(x) == "green" else {}), **({"magenta": 1} if ground(x) == "magenta" else {})} for x in l["split"]],
                           "at": list(l["at"]), "size": l["size"], "t0": l["t0"], "near": .6})
        elif "change" in l:
            ch = l["change"] if isinstance(l.get("change"), dict) else {}
            def _ch_place(field):
                _p = PS.place(pic(field), near=l.get("near", 0))
                if on(): _p["size"] = 1.06
                return _p
            layers.append(PS.change(_ch_place(ch.get("from")), _ch_place(ch.get("to")), ch.get("way", "left"), ch.get("at", 0.0), ch.get("secs", 0.6), near=l.get("near", 0)))
        else: raise ValueError("a layer is none of place, alive, poses, face, thing, piece, stride, change, force")
    if layers and not any(isinstance(l, dict) and (k in l) for l in shot.get("layers") or [] for k in ("place", "change")) and not any(isinstance(L, dict) and L.get("piece") in ("sky", "stars") for L in layers): layers[:0] = _open_air(shot)      # the flat place it named is no longer offered: nothing stands before black
    if not layers and shot.get("layers"): layers = _open_air(shot)      # nothing is left of a shot that named only pieces no longer offered
    if shot.get("camera") not in CAMERAS: raise ValueError(f"camera '{shot.get('camera')}' is not in the menu")
    _stir_crowd(layers, asked, files, sheets_list, float(shot.get("secs") or 0))
    light = shot.get("light")
    light_list = light if isinstance(light, list) else ([{"x0": .2, "x1": .8, "t0": 0, "t1": float(shot.get("secs") or 0), "w": .25, "top": [.5, 0.0], "k": .12}] if light else [])
    held = _tremble(shot)
    cam_word = shot["camera"]
    if cam_word in NEW_CAMERAS:
        start0 = shot.get("_start")
        if not (isinstance(start0, (int, float)) and not isinstance(start0, bool)):
            start0 = shot.get("t0") if isinstance(shot.get("t0"), (int, float)) and not isinstance(shot.get("t0"), bool) else 0.0
        aim = _look_at_of(shot)
        on_head = bool(heads and cam_word in ("dive", "reveal") and not (aim and _aimed(shot, aim)))
        if on_head:      # RULES 57: it goes to the face and comes from it, never to the middle of a coat
            shot = dict(shot, look_at=min(heads, key=lambda p: math.hypot(p[0] - (aim or [.5, .4])[0], p[1] - (aim or [.5, .4])[1])))
        camera = _make_cam(shot, cam_word, float(shot.get("secs") or 3), float(start0), shot.get("hits"))
        if on_head: camera["on_head"] = True      # the upright version aims at where the head stands there (paintcut)
        if faces and cam_word in ("dive", "reveal", "rise", "tilt"): _whole_heads(camera, faces)
    else:
        camera = json.loads(json.dumps(CAMERAS[cam_word][1]))
    P = PS.film(layers, secs=float(shot.get("secs")), camera=camera, light=light_list,
                blink=shot.get("blink") if isinstance(shot.get("blink"), list) else (), held=held)
    face_at = next((i for i, L in enumerate(layers) if isinstance(L, dict) and L.get("is_face")), None)
    if face_at is not None: P["sweep_under"] = face_at      # a bar of light or shadow passes behind the head (paintlive.draw)
    if isinstance(shot.get("hits"), list): P["hits"] = copy_layers(shot["hits"])
    if isinstance(shot.get("t0"), (int, float)): P["t0"] = float(shot["t0"])
    if cause_on():
        letters = _power_letters(shot, sheets_list, faces + heads)
        if letters: P["letters"] = letters
    PS.check(P, words=_texts(shot))
    return P
