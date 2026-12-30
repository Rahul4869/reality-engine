"""THE STAGE'S SHOT ROW: the one form of a shot of a film drawn by our own stage (whatifs/stage: jointed figures in real rooms, any camera). See docs/CURRENT/SYSTEM.md."""
# The writer writes it, the checks read it, comicstage draws it. Words only: no share of the frame, no pose drawing.
# One row:
# {"line": 12, "word": 0, "kind": "scene", "place": "kitchen", "light": "night",
#  "camera": {"view": "left", "on": "hero", "size": "waist", "move": "still"},      ("on": a person of "who", a thing of "things", or "all" = everybody in the picture; "over": a person of "who" whose shoulder the camera looks over)
#     ("keep": true in "camera", optional: this view is meant; else the drawer may film the whole run of rows it belongs to from another of front, left, right, where the one written has a fault: whatifs/stage/shot.js goodSides)
#  "who": [{"person": "hero", "spot": "back_right", "to_spot": null, "action": "hold", "target": "note", "faces": "you", "face": "sly", "holds": "note"}],
#  "things": [{"what": "suitcase", "at": "front", "state": "", "text": ""}],
#  "insert": null,
#  "beats": [{"at": 0.6, "who": 0, "action": null, "face": "surprised", "faces": null}],
#  "wants": "he must reach the door before she wakes", "sound": ""}
# "place" is the story's place (scenes are cut by it), "set" the room of the stage it is drawn in (catalogue; code writes it; a row without it is drawn as its place). "spot"s are the set's own; a thing's "at" is a spot, a put or a wall of it.
# An insert (kind "insert") has no people: {"insert": {"what": "note", "text": "ONE RULE"} (a number may name its thing: "with": "clock"), "who": [], ...}: a flat, sharp picture by code. Old papers still write them; plates() turns every one into a small plate on a scene shot (or onto the thing itself, in a hand) before anything is drawn: no full card ever stands. A scene shot may carry "plate": {"what": "number", "text": "300 spoons"} instead.
from __future__ import annotations

import functools, json, math, os, re

FPS = 25                        # frames a second of a film of the stage
SPOTS = ("back_left", "back", "back_right", "left", "right", "front")      # the KITCHEN's six places where somebody can stand (whatifs/stage/place_kitchen.js); every set has its own: spots_of
WORDS = {"kind": ("scene", "insert"),
         "light": ("day", "evening", "night", "rain"),
         "view": ("front", "left", "right"),
         "size": ("eyes", "face", "waist", "whole", "room", "thing"),
         "move": ("still", "follow", "push_in", "pull_back", "round"),
         "join": ("whip", "whip_left", "dive"),      # camera.join: null by default; a whip pan into this row (shot.js whipCamera) or a dive (diveCamera: camera.into = a thing or person of the row before), the laws in stagewrite.hard_faults
         "from": ("low", "high", "eyes_of", "past"),      # camera.from: optional vantage place (shot.js placeCamera): low, high, eyes_of (with whose), past (with past)
         "insert": ("note", "number", "dial", "clock", "photo", "phone", "sign", "map", "list"),
         "plate": ("number", "clock", "dial"),      # the writer's own plate words; code-made plates may carry any insert word (a note with no hand to hold it)
         "with": ("clock", "money", "calendar", "dial", "plate")}      # a number stands beside its thing; "" = the drawer takes it from the text ("11 minutes" = a clock)
ACTIONS = ("idle", "talk", "sing", "listen", "walk", "sneak", "run", "sit", "stand_up", "reach", "take", "give", "hold", "stick", "write", "point", "hit", "throw", "push", "eat", "jump", "dive", "fall", "sleep", "panic", "celebrate", "hug", "shrug", "sly_look",
           "pull_resist", "quarrel", "comfort", "stumble_into", "cry", "laugh", "scared", "walk_rec",      # the recorded deeds (whatifs/stage/motion4.js): by the lines below the writer is told what each shows
           "stop_short", "miss")
FAILED = ("stop_short", "miss")      # failed contact (whatifs/stage/actions.js): one person with a target, a person or a thing by its name
HOLD_S = (0.4, 2.5)      # a protected hold, the seconds of a beat's or a row's "hold"
HANDS = ("reach", "take", "give", "hold", "stick", "write", "point", "hit", "throw", "push", "eat", "stop_short", "miss")      # the hand is the picture here: never a face alone (27 Dec 2026: 14 of the first film's last 15 faults)
GOES = ("walk", "sneak", "run", "dive", "push", "walk_rec")      # these want a to_spot
ACTION_ALIASES = {"hug": "comfort", "pull": "pull_resist", "cry_c3": "cry", "laugh_c3": "laugh"}      # an old word for comforting, pulling, crying or laughing is read as the new deed (stagewrite.norm, paper.js)
DEED_LINES = {"pull_resist": "pull_resist: one pulls hard, the other holds back and digs in (two people, about 3.5 s)",
              "quarrel": "quarrel: two people argue face to face, hands flying, answering each other (two people, about 3.5 s)",
              "comfort": "comfort: one walks to the other and holds him in a real hug, chest to chest, and he leans in (two people, about 3 s)",
              "stumble_into": "stumble_into: one trips into the other, who catches the blow, and both recover (two people, about 3 s)",
              "cry": "cry: one cries, shoulders shaking, a hand wiping an eye (one person, about 3.5 s)",
              "laugh": "laugh: one laughs, head back, shoulders shaking (one person, about 3.5 s)",
              "scared": "scared: one starts back in fright, hands up, then stands shaking (one person, about 3 s)",
              "walk_rec": "walk_rec: one walks with a walk taken from a real recording (one person, about 3 s across a room)",
              "stop_short": "stop_short: reaches for its target and stops just before it, the hand sinks; once a film at most, where he wants to touch and may not (one person with a target, about 2.2 s)",
              "miss": "miss: a quick grab at its target that closes on air; for the thing that is lost for good (one person with a target, about 1.1 s)"}
FACES = ("calm", "happy", "laugh", "surprised", "sad", "angry", "scared", "sly", "blink")
WEARS = ("apron", "shaved_stripe")      # what somebody wears for one row only, over his own clothes and hair (whatifs/stage/figure.js, figure_hair.js): "apron" a kitchen apron, "shaved_stripe" one bald stripe over the head; more words may follow, in this tuple and nowhere else


def wears_of(v):
    """The wears words of a person's "wears" (one word or a list of them) that the stage has, in WEARS order, each once; anything else is dropped, never a fault."""
    words = [v] if isinstance(v, str) else list(v) if isinstance(v, (list, tuple)) else []
    got = {str(w).strip().lower() for w in words if isinstance(w, str)}
    return tuple(w for w in WEARS if w in got)


def wears_dropped(v):
    """The wears words a row asked for that the stage does not have (for the note that says they were left out)."""
    words = [v] if isinstance(v, str) else list(v) if isinstance(v, (list, tuple)) else []
    return [str(w).strip() for w in words if isinstance(w, str) and w.strip() and w.strip().lower() not in WEARS]
GAZE_WORDS = ("away", "down", "up", "shut")      # "faces" words that name no person or thing: to the side with fewer people (a little down), to the floor before his feet, over the heads, eyes shut and held shut
CROWD_DEEDS = ("stand", "sit", "walk_by", "queue", "look_at", "hold_phone", "clap", "laugh", "jump_back", "duck", "point_at", "freeze")      # whatifs/stage/people_crowd.js
CROWD_REACTS = ("run", "fall", "hit", "slam", "throw", "jump", "scream", "laugh", "cheer", "fly", "rush")      # what the actors/row do that a stand/sit/queue/walk_by crowd answers (people_crowd.js REACT); a crowd group may name one in "react", else the stage reads it from the row
CROWD_CAST_FACTOR = 1.0             # a crowd figure in a picture with cast may reach this many times the tallest cast figure's share (whatifs/stage/shot.js CROWD_CAST_FACTOR, enforced in people_crowd.js sieve)
CROWD_NO_CAST_TALLEST = 0.55        # share of the picture's height a crowd figure may reach with no cast figure in the picture, soles to crown (whatifs/stage/shot.js CROWD_NO_CAST_TALLEST)
CROWD_ABSOLUTE_TALLEST = 0.85       # share of the picture's height no crowd figure may ever reach (whatifs/stage/shot.js CROWD_ABSOLUTE_TALLEST)
CROWD_LINE = "People near the camera are named figures of the cast; a crowd is always behind them."      # one line of the writer's order (stagewrite shots_system)
ANIMAL_DEEDS = {"dog": ("stand", "sit", "walk", "trot", "run", "jump", "bark", "wag", "sniff", "look_at", "shake", "freeze"), "cat": ("sit", "walk", "jump", "arch", "wash", "look_at", "sleep"),
                "pigeon": ("peck", "walk", "fly_off")}      # animals.js; the first word is what one does of whom nothing fitting was said
SEATS = ("bus", "airport", "car", "classroom", "restaurant")      # the sets whose seats the crowd knows
STAGE_THINGS = ("pad", "pencil", "note", "booklet", "plate", "fork", "spoon", "bowl", "cup", "umbrella", "umbrella_open", "phone", "suitcase", "coat", "sock", "broom", "strainer", "microphone", "paperBag", "paperStack", "magnet", "jamJar", "guitar", "tuba", "ladder", "envelope", "lanyard", "toyplane", "passport_open", "photostrip", "stamp", "notebook_cover", "keys", "wristphone_case", "briefcase", "glasses", "bus", "chair", "officechair", "cake", "passport", "plane", "boardingpass", "ticket", "doorway", "canoe", "foldingchair", "photocamera", "stopsign", "sheetline", "kettle", "fridge", "ticketdesk", "moving_box", "washing_basket", "trolley_caserow", "car", "van", "motorbike", "bicycle", "piano", "televisions", "television", "pram", "fire", "smoke", "mayorchair", "sailboat", "captaincap", "alarmclock", "notepad", "clippers", "fishplate")      # ALL in whatifs/stage/things.js, by the name the drawer calls it
THING_ALIASES = {      # the other names people use for the stage's things, each read as the stage's own name (stagewrite.norm); a name that would draw a wrong picture is left out (a backpack is not a suitcase)
    "writing pad": "pad", "drawing pad": "pad", "paper pad": "pad", "scratch pad": "pad",
    "lead pencil": "pencil", "graphite pencil": "pencil",
    "sticky note": "note", "paper note": "note", "handwritten note": "note", "note paper": "note",
    "small book": "booklet", "little book": "booklet", "pamphlet": "booklet", "thin book": "booklet",
    "dinner plate": "plate", "side plate": "plate", "flat plate": "plate",
    "table fork": "fork", "dinner fork": "fork", "salad fork": "fork",
    "teaspoon": "spoon", "tablespoon": "spoon", "soup spoon": "spoon",
    "soup bowl": "bowl", "cereal bowl": "bowl", "salad bowl": "bowl", "mixing bowl": "bowl",
    "mug": "cup", "coffee cup": "cup", "tea cup": "cup", "coffee mug": "cup", "cup of coffee": "cup",
    "brolly": "umbrella", "rain umbrella": "umbrella", "folding umbrella": "umbrella",
    "open umbrella": "umbrella_open", "opened umbrella": "umbrella_open", "raised umbrella": "umbrella_open",
    "cell phone": "phone", "mobile": "phone", "smartphone": "phone", "mobile phone": "phone", "cellphone": "phone",
    "suit case": "suitcase", "luggage": "suitcase", "valise": "suitcase", "travel case": "suitcase",
    "overcoat": "coat", "winter coat": "coat", "long coat": "coat", "outdoor coat": "coat",
    "long sock": "sock", "thick sock": "sock", "woolly sock": "sock",
    "sweeping brush": "broom", "yard broom": "broom", "floor broom": "broom", "besom": "broom",
    "sieve": "strainer", "kitchen sieve": "strainer", "tea strainer": "strainer",
    "mic": "microphone", "mike": "microphone", "hand mic": "microphone", "handheld microphone": "microphone",
    "paper bag": "paperBag", "brown paper bag": "paperBag", "paper sack": "paperBag", "grocery bag": "paperBag", "brown bag": "paperBag",
    "stack of paper": "paperStack", "pile of paper": "paperStack", "bundle of papers": "paperStack", "stack of papers": "paperStack",
    "horseshoe magnet": "magnet", "u magnet": "magnet",
    "jam jar": "jamJar", "jar of jam": "jamJar", "marmalade jar": "jamJar", "preserve jar": "jamJar",
    "acoustic guitar": "guitar", "folk guitar": "guitar",
    "brass tuba": "tuba", "bass tuba": "tuba",
    "stepladder": "ladder", "extension ladder": "ladder",
    "letter": "envelope", "letter envelope": "envelope", "mail envelope": "envelope", "brown envelope": "envelope",
    "id lanyard": "lanyard", "badge lanyard": "lanyard", "security lanyard": "lanyard", "neck strap": "lanyard",
    "toy plane": "toyplane", "toy aeroplane": "toyplane", "toy airplane": "toyplane", "model plane": "toyplane",
    "open passport": "passport_open", "passport open": "passport_open",
    "photo strip": "photostrip", "photo booth strip": "photostrip", "strip of photos": "photostrip", "photo booth photos": "photostrip",
    "rubber stamp": "stamp", "ink stamp": "stamp", "hand stamp": "stamp",
    "notebook": "notebook_cover", "exercise book": "notebook_cover", "composition book": "notebook_cover", "copybook": "notebook_cover",
    "key": "keys", "house keys": "keys", "keyring": "keys", "key ring": "keys", "bunch of keys": "keys",
    "wristphone": "wristphone_case", "wrist phone": "wristphone_case", "phone on wrist": "wristphone_case", "wrist phone case": "wristphone_case",
    "attache case": "briefcase", "document case": "briefcase", "work case": "briefcase", "brief case": "briefcase",
    "spectacles": "glasses", "eyeglasses": "glasses", "reading glasses": "glasses", "eye glasses": "glasses",
    "city bus": "bus", "town bus": "bus",
    "dining chair": "chair", "kitchen chair": "chair",
    "office chair": "officechair", "desk chair": "officechair", "swivel chair": "officechair", "rolling chair": "officechair", "computer chair": "officechair",
    "birthday cake": "cake", "iced cake": "cake", "celebration cake": "cake",
    "travel passport": "passport", "passport book": "passport",
    "little plane": "plane", "small aeroplane": "plane", "little aeroplane": "plane",
    "boarding pass": "boardingpass", "flight pass": "boardingpass",
    "travel ticket": "ticket", "paper ticket": "ticket",
    "door frame": "doorway", "open doorway": "doorway",
    "camping canoe": "canoe", "open canoe": "canoe",
    "folding chair": "foldingchair", "camp chair": "foldingchair", "fold up chair": "foldingchair",
    "photo camera": "photocamera", "camera on tripod": "photocamera", "studio camera": "photocamera", "tripod camera": "photocamera",
    "stop sign": "stopsign", "road stop sign": "stopsign",
    "washing line": "sheetline", "sheet on washing line": "sheetline", "sheet line": "sheetline",
    "electric kettle": "kettle", "tea kettle": "kettle", "water kettle": "kettle",
    "refrigerator": "fridge", "kitchen fridge": "fridge",
    "ticket desk": "ticketdesk", "ticket counter": "ticketdesk",
    "moving box": "moving_box", "cardboard box": "moving_box", "removal box": "moving_box", "packing box": "moving_box",
    "laundry basket": "washing_basket", "laundry hamper": "washing_basket", "wash basket": "washing_basket",
    "luggage trolley": "trolley_caserow", "airport trolley": "trolley_caserow", "suitcase trolley": "trolley_caserow", "trolley with suitcases": "trolley_caserow",
    "town car": "car", "small car": "car", "motor car": "car",
    "ice cream van": "van", "icecream van": "van", "ice cream truck": "van",
    "motorcycle": "motorbike", "motor bike": "motorbike", "power bike": "motorbike",
    "bike": "bicycle", "push bike": "bicycle", "pedal cycle": "bicycle",
    "upright piano": "piano", "old piano": "piano", "home piano": "piano",
    "stack of televisions": "televisions", "three televisions": "televisions", "televisions in boxes": "televisions",
    "tv": "television", "telly": "television", "television set": "television",
    "baby carriage": "pram", "perambulator": "pram", "pram cart": "pram",
    "flames": "fire", "flame": "fire", "open fire": "fire", "burning fire": "fire",
    "smoke cloud": "smoke", "column of smoke": "smoke", "smoke column": "smoke", "grey smoke": "smoke",
    "mayor chair": "mayorchair", "mayor's chair": "mayorchair", "big red chair": "mayorchair", "throne": "mayorchair",
    "sail boat": "sailboat", "sailing boat": "sailboat", "model sailboat": "sailboat", "small yacht": "sailboat",
    "captain cap": "captaincap", "captain hat": "captaincap", "navy cap": "captaincap", "sailor cap": "captaincap",
    "alarm clock": "alarmclock", "bedside alarm clock": "alarmclock", "twin bell alarm clock": "alarmclock", "wind up alarm clock": "alarmclock",
    "yellow note pad": "notepad", "note pad": "notepad", "sticky note pad": "notepad", "pad of paper notes": "notepad",
    "hair clippers": "clippers", "barber clippers": "clippers", "electric hair clippers": "clippers", "barbers clippers": "clippers",
    "fish plate": "fishplate", "fish on a plate": "fishplate", "cooked fish on a plate": "fishplate", "whole fish on a plate": "fishplate"}

def _thing_key(v):
    return " ".join(re.sub(r"[-_]+", " ", str(v).strip().lower()).split())

_THING_CANON = {_thing_key(re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", n)): n for n in STAGE_THINGS}

def thing_name(v):
    """A thing's name as the stage draws it: an everyday name or its own spelled with spaces is read as the stage's name; any other word stands as written."""
    if not isinstance(v, str) or not v.strip(): return v
    key = _thing_key(v)
    variants = [key]
    if key.endswith("ies") and len(key) > 3: variants.append(key[:-3] + "y")
    if key.endswith("es") and len(key) > 2: variants.append(key[:-2])
    if key.endswith("s") and len(key) > 1: variants.append(key[:-1])
    variants.append(key + "s")
    for w in variants:
        if w in THING_ALIASES: return THING_ALIASES[w]
        if w in _THING_CANON: return _THING_CANON[w]
    return v

_NUMWORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
             "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "dozen": 12}

def number_card_ok(text):
    """Is this text a number worth a card: a count of two or more, money, a time, an age, or a distance in units? ("1 HAND" is none of them.)"""
    t = str(text or ""); low = t.lower()
    m = re.search(r"\d+(?:[.,]\d+)?", t)
    if m: value = float(m.group(0).replace(",", ""))
    else:
        w = next((v for k, v in _NUMWORDS.items() if re.search(rf"\b{k}s?\b", low)), None)
        if w is None: return False
        value = float(w)
    if re.search(r"[$\u20ac\u00a3\u20b9]", t): return True
    if re.search(r"\b(?:dollars?|euros?|pounds?|rupees?|cents?|pence|pennies|penny)\b", low): return True
    if re.search(r"\d+\s*:\s*\d+", t) or re.search(r"\b(?:am|pm|o'clock)\b", low): return True
    if re.search(r"\b(?:hours?|hrs?|minutes?|mins?|seconds?|secs?|days?|nights?|weeks?|months?|years?)\b", low): return True
    if re.search(r"\b(?:aged?|old)\b", low): return True
    if re.search(r"\b(?:metres?|meters?|kilometres?|kilometers?|km|miles?|feet|foot|yards?|inches|inch|cm|mm)\b", low): return True
    return value >= 2
DIVE_FRAMES = 9      # so many frames of each row beside a dive's cut (shot.js DIVE_FRAMES)
DIVE_BUILT = {"airport": ("clock",), "bathroom": ("mirror",), "bedroom": ("window",), "canteen": ("clock",), "classroom": ("clock", "door"), "coffee": ("door",), "hall": ("door", "mirror"), "hospital": ("door",), "kitchen": ("clock", "door"),
              "livingroom": ("door", "photo", "window"), "office": ("clock",), "rooftop": ("door",), "shop": ("clock",), "street": ("window",)}      # the parts of a set's own room a camera may fly into (userData.dive in whatifs/stage)
CROWDS_MOST, CROWD_ONE, CROWD_ALL, ANIMALS_MOST = 3, 20, 30, 3      # of one picture: groups, people in a group, people in all (crowd_check.mjs: 30 stay under its 60,000 triangles), animals
CROWD_SHARE_MOST = 0.25         # counted on 23 films, 27 Dec 2026: at most a quarter of a film's shots carry a crowd the writer asked for (hits 6 of 100 in the middle, up to 24)
OPTIONAL = ("crowd", "animals", "near", "outside", "effects", "still_world", "plate", "sound_db", "room_db", "does", "still_why")      # a row may carry them; "sound_db" / "room_db": its sound or its room so many dB louder (+) or softer (-) than the rule (stagesound.py), after an ear has asked for it; "effects": false = a serious moment, no drawn burst, dust or splash in it (effects.js); "outside": true = who speaks here is only heard (behind a shut door, on the telephone); "crowd": [] = this place is empty on purpose; "near": {person: person} = the first stands beside the second, turned to each other (whatifs/talk.py lays it); "still_world": true = time stands still for everybody but the persons of who with a deed or walk of their own in this row (stagewrite faults a moving row between two still ones of one place); "plate": a small card in a corner of this shot (plates() below); "does": what a viewer without sound sees him do (under twelve words) and "still_why": why this row stands still on purpose (five words) - both kept in the script, never drawn as text (27 Dec 2026)
CORNER = re.compile(r"[ -~]{1,14}")      # "corner": {"text": "23:59:51", "run": true}: a clock (run = it goes on with the picture) or two words small in the upper corner of a moving picture (whatifs/stage/insert.js); no writer is told of it
PAINTED_FILE = re.compile(r"[a-z0-9_-]{1,40}\.(png|webp|jpg)")
PAINTED_MOVES = ("hold", "push", "pull", "parallax", "shake", "whip")      # "painted": a picture from the film's private folder in place of the stage's own (whatifs/stage/painted.js); no writer is told of it

# PLATES (27 Dec 2026): no full card stands any more. An old insert row becomes a plate on the scene shot
# before it (else the one after): a number, clock or dial always as a plate; a note, sign, phone, photo,
# map or list onto the thing itself where the scene already has it (a held thing, or a thing of the shot:
# it carries the insert's text and the camera goes to it, size "thing"), else as a plate too. plates() is
# the ONE conversion; comicstage.paper applies the same helpers with the film's frames for their windows.
PLATE_WHATS = ("number", "clock", "dial")
THING_WHATS = ("note", "sign", "phone", "photo", "map", "list")
THING_FOR = {"note": ("note", "pad", "booklet", "envelope", "notebook_cover", "paperStack"),
             "sign": ("sign", "stopsign"),
             "phone": ("phone", "wristphone_case"),
             "photo": ("photo", "photostrip", "photocamera"),
             "map": ("map", "booklet", "pad", "note"),
             "list": ("list", "pad", "notebook_cover", "booklet", "note", "paperStack")}


def make_plate(ins):
    """An insert dict as a plate: {"what", "text", "with"}; an unknown what is read as a note."""
    what = ins.get("what") if isinstance(ins, dict) else None
    return {"what": what if what in WORDS["insert"] else "note", "text": str((ins or {}).get("text") or "").strip(), "with": (ins or {}).get("with") or ""}


def bad_number_plate(ins):
    """Is this a number for no number (number_card_ok)? No plate is made of it; the shot before or after goes on."""
    return isinstance(ins, dict) and ins.get("what") == "number" and not number_card_ok(ins.get("text"))


COUNTDOWN_S = re.compile(r"\b\d{1,2}[:.]\d{2}[:.]\d{2}\b")      # a clock text with seconds: a countdown, running with its shot (insert.js isCountdown)


def has_seconds(text):
    """Does this clock text carry seconds ("23:59:51")?"""
    return bool(COUNTDOWN_S.search(str(text or "")))


def is_countdown_plate(pl):
    """Is this a countdown plate: a clock whose text has seconds?"""
    return isinstance(pl, dict) and pl.get("what") == "clock" and has_seconds(pl.get("text"))


def only_countdown(pls):
    """A shot with a countdown shows no other plate: the first countdown alone stands, else the plates as they are."""
    cds = [p for p in pls if is_countdown_plate(p)]
    return cds[:1] if cds else list(pls)


def plates_of(row):
    """The plates a row carries, as a list of dicts: [] for none (a row without inserts and plates is untouched)."""
    p = row.get("plate") if isinstance(row, dict) else None
    if isinstance(p, dict): return [p]
    if isinstance(p, list): return [x for x in p if isinstance(x, dict)]
    return []


def thing_for_insert(ins, row):
    """The thing of this scene shot that can carry this insert's words: {"name", "held": a person or None, "spot"} or None.
    A held thing first (the hand stays in the picture), then a thing of the shot. Only a note-like insert has one."""
    if not isinstance(ins, dict) or ins.get("what") not in THING_WHATS or not isinstance(row, dict): return None
    names = THING_FOR.get(ins["what"], ())
    for p in row.get("who") or []:
        if isinstance(p, dict) and p.get("holds") in names: return {"name": p["holds"], "held": p.get("person"), "spot": p.get("spot")}
    for t in row.get("things") or []:
        if isinstance(t, dict) and t.get("what") in names: return {"name": t["what"], "held": None, "spot": t.get("at")}
    return None


def apply_insert_thing(row, ins, match):
    """row (a copy) made to show the thing itself: camera size "thing" on it, its text the insert's words, in its own place."""
    name = match["name"]
    row["camera"] = dict(row.get("camera") or {}, size="thing", on=name)
    things = [dict(t) if isinstance(t, dict) else t for t in row.get("things") or []]
    for t in things:
        if isinstance(t, dict) and t.get("what") == name:
            t["text"] = str(ins.get("text") or "").strip(); break
    else:
        at = match.get("spot") or (spots_of(row.get("set") or row.get("place")) or ("front",))[0]
        things.append({"what": name, "at": at, "state": "", "text": str(ins.get("text") or "").strip()})
    row["things"] = things
    return row


def _copy_row(row):
    out = dict(row)
    for k in ("who", "things", "beats"):
        if isinstance(out.get(k), list): out[k] = [dict(x) if isinstance(x, dict) else x for x in out[k]]
    if isinstance(out.get("camera"), dict): out["camera"] = dict(out["camera"])
    if isinstance(out.get("plate"), dict): out["plate"] = dict(out["plate"])
    elif isinstance(out.get("plate"), list): out["plate"] = [dict(x) if isinstance(x, dict) else x for x in out["plate"]]
    if not out.get("plate"): out.pop("plate", None)
    return out


def plates(rows):
    """Every insert row turned into a plate (or onto its thing) on a scene shot; the rows as copies, the input untouched.
    A number for no number makes nothing. A film with no insert row comes back equal, row for row."""
    if not rows or any(not isinstance(r, dict) for r in rows): return list(rows or [])
    def _sanitise(r):
        cds = [p for p in plates_of(r) if is_countdown_plate(p)]
        if cds: r["plate"] = cds[0]      # a shot with a countdown shows no other plate (a shot without one is untouched)
        return r
    scene_at = [i for i, r in enumerate(rows) if r.get("kind") != "insert"]
    if len(scene_at) == len(rows): return [_sanitise(_copy_row(r)) for r in rows]
    made = {i: _sanitise(_copy_row(rows[i])) for i in scene_at}
    def attach(target, pl, alt):
        if is_countdown_plate(pl):      # a countdown stands alone on its shot, replacing any plate there
            for i in (target, alt):
                if i is not None: made[i]["plate"] = pl; return
            return
        for i in (target, alt):
            if i is not None and not plates_of(made[i]): made[i]["plate"] = pl; return
        if target is None: return
        if any(is_countdown_plate(x) for x in plates_of(made[target])): return      # no other plate beside a countdown
        have = made[target].get("plate")
        made[target]["plate"] = [have, pl] if isinstance(have, dict) else list(have or []) + [pl] if isinstance(have, list) else pl
    for pos, r in enumerate(rows):
        if r.get("kind") != "insert": continue
        ins = r.get("insert")
        if not isinstance(ins, dict) or not str(ins.get("text") or "").strip() or bad_number_plate(ins): continue
        before = sum(1 for i in scene_at if i < pos)
        prev_i, next_i = (scene_at[before - 1] if before else None), (scene_at[before] if before < len(scene_at) else None)
        hit = None
        for i in (prev_i, next_i):
            if i is not None and (m := thing_for_insert(ins, made[i])): hit = (i, m); break
        if hit: apply_insert_thing(made[hit[0]], ins, hit[1]); continue
        attach(prev_i if prev_i is not None else next_i, make_plate(ins), next_i if prev_i is not None else prev_i)
    return [made[i] for i in scene_at]


OWN = re.compile(r"[a-z][a-z0-9_]{0,23}")      # "own": the name of a moment typed by hand (whatifs/stage/own_<name>.js); no writer is told of it
KEYS = ("line", "word", "kind", "place", "set", "light", "camera", "who", "things", "insert", "beats", "wants", "sound")
PERSON = ("person", "spot", "to_spot", "action", "target", "faces", "face", "holds")
WHO_MOST = 3                    # people with a part in one shot; more are the crowd of the place
MOVES_MOST = 0.25               # the writer's own moves (a walk followed, something uncovered, round somebody): at most so many of the shots; the slow push in is laid by code (comicstage.pushes)
PUSH_SHARE, PUSH_LEAST, PUSH_MOST = 0.6, 0.5, 2 / 3      # 26 Dec 2026, counted on 23 films (the desk): a slow eased push in on half to two thirds of the shots, the others stand
PUSH_RATE, PUSH_S, PUSH_SHORT_S = 0.0014, 1.0, 0.5       # so much of the picture a frame on the mean of the move, about so many seconds long, never shorter than the last
PUSH_STAND_S = 0.5              # 27 Dec 2026, seen in the first two whole films: a longer shot is pushed in on until so many seconds before its end, half as fast after the first PUSH_S; a picture in which nobody is or acts, to its end
CALM = ("idle", "listen", "hold", "sit")      # who only does this moves too little for a picture whose camera stands
MOVE_QUIET = ("idle", "talk", "listen", "hold", "sit", "stand")      # TELLS (27 Dec 2026): a person doing only this only stands, sits or talks; a row over 1.2 s of only these goes back to the rows writer (stagewrite.tells_rewrite), never to a deed code invents
OPEN_S, OPEN_MOST_S = 15.0, 2.5      # in the first 15 s no picture stands longer (27 Dec 2026: three hits of tiny channels change theirs every 1 to 2 s there; twelve long hits: median 1.7 s)
MEAN_MOST = 2.1                 # seconds of a shot on the mean: about 30 shots a minute
PLATE_MIN_S, PLATE_MAX_S = 1.2, 3.5      # a plate stands at least so long (where its shot allows) and at most so long; it comes in within 0.2 s (whatifs/stage/insert.js drawPlate)
PLATE_WIDE, PLATE_UPRIGHT = 0.17, 0.30   # a plate's width as a share of the picture's width, wide film and upright film
EYES_EVERY_S = 120.0            # the eyes alone (chin and hair cut) at most so often: between them it is a face


@functools.lru_cache(maxsize=1)
def catalogue():
    """{set: {"spots": {spot: what stands there or ""}, "things", "put", "walls", "lights", "kind"}} of the sets the stage can draw (whatifs/stage/places.json, made by tools/stage_places.mjs)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage", "places.json"), encoding="utf-8") as f: return json.load(f)


def spots_of(place):
    """The spots of one set in its own order; () where the stage has no such set."""
    return tuple((catalogue().get(str(place)) or {}).get("spots") or ())


REACH_M = 1.2      # spot centre to thing: the arm is about 0.7 m from the shoulder (whatifs/stage/actions.js REACHERS, arm 0.57), the shoulder stands ahead of the spot centre and the figure steps in up to 0.5 m (stepIn there); past this the hand is in empty air
TOUCH = ("reach", "take", "give", "hold", "stick", "write", "hit", "push", "eat", "pull_resist")      # the deeds whose hand must arrive at their target (stage/actions.js REACHERS, and write/eat at their surface); point/throw need no arrival, stop_short/miss are the failed arrival itself
_NOT_PUTTABLE = {"bus", "car", "van", "motorbike", "bicycle", "piano", "fridge", "televisions", "television", "sailboat", "canoe", "pram", "ladder", "trolley_caserow", "moving_box", "fire", "smoke", "mayorchair", "ticketdesk", "doorway", "chair", "officechair", "foldingchair"}      # too big to lay on a surface
_TIRED = re.compile(r"\b(tired|beaten|exhausted|exhaust|collapse|collapses|collapsed|sinking|sinks)\b", re.I)


def _entry(row):
    return catalogue().get(str(row.get("set") or row.get("place"))) or {}


def seat_spots(of):
    """The spots of a set that have a seat (places.json "seat", from the place's own code): only there may somebody sit."""
    return tuple((catalogue().get(str(of)) or {}).get("seat") or ())


def has_seat(of, spot):
    return spot in seat_spots(of)


def _at_xy(e, at):
    for key in ("xy", "put_xy", "walls_xy"):
        v = (e.get(key) or {}).get(at)
        if v is not None: return (v[0], v[2]) if len(v) == 3 else (v[0], v[1])
    return None


def _end_xy(e, p):
    return (e.get("xy") or {}).get(p.get("to_spot") or p.get("spot") or "")


def _target_xy(r, e, p, target):
    """Where the thing/person a deed touches stands in this row, as (x, z), or None where the row does not say."""
    for q in r["who"]:
        if q.get("person") == target and q is not p: return _end_xy(e, q)
    for t in r["things"]:
        if isinstance(t, dict) and t.get("what") == target: return _at_xy(e, t.get("at"))
    for q in r["who"]:
        if q.get("holds") == target: return _end_xy(e, q)
    for s, what in (e.get("spots") or {}).items():
        if what == target: return (e["xy"][s][0], e["xy"][s][1])
    return _at_xy(e, target)


def _seatless(p, r):
    """No seat under a sitter: he stands, or a tired/beaten one sinks to the floor (the fall deed, where the stage has it)."""
    tired = p.get("face") in ("sad", "scared") or bool(_TIRED.search(str(r.get("wants") or "")))
    return "fall" if tired and "fall" in ACTIONS else "idle"


def touch_law(row, stay=()):
    """The row with no hand in empty air and no sitter on air: a touch deed stands within REACH_M of its target (the end spot becomes the free spot nearest the target, else a small thing is laid on the surface nearest the figure, else the deed is one without touch), and "sit" only where the set has a seat. stay = persons whose start spot continuity fixes: their end spot still moves, their start does not. Rows it cannot place are returned as they are."""
    if not isinstance(row, dict) or row.get("kind") == "insert" or not isinstance(row.get("who"), list) or not row["who"]: return row
    e = _entry(row)
    if not e.get("xy"): return row
    stay = {str(s) for s in stay or ()}
    r = dict(row, who=[dict(p) if isinstance(p, dict) else p for p in row["who"]])
    if "things" in row: r["things"] = [dict(t) if isinstance(t, dict) else t for t in row.get("things") or []]
    if "beats" in row: r["beats"] = [dict(b) if isinstance(b, dict) else b for b in row.get("beats") or []]
    r.setdefault("things", []); r.setdefault("beats", [])
    of = str(row.get("set") or row.get("place") or "")
    for p in r["who"]:
        if isinstance(p, dict) and p.get("action") == "sit" and not has_seat(of, p.get("spot") or ""):
            p["action"] = _seatless(p, r); p["target"] = None
    for b in r["beats"]:
        if isinstance(b, dict) and b.get("action") == "sit" and isinstance(b.get("who"), int) and 0 <= b["who"] < len(r["who"]):
            p = r["who"][b["who"]]
            if isinstance(p, dict) and not has_seat(of, p.get("spot") or ""): b["action"] = _seatless(p, r)
    def fix(p, act):
        target = p.get("target") or (p.get("holds") if act == "hold" else None)
        if not target or target == p.get("person"): return True
        txy, exy = _target_xy(r, e, p, target), _end_xy(e, p)
        if txy is None or exy is None or math.dist(exy, txy) <= REACH_M: return True
        used = {(q.get("to_spot") or q.get("spot")) for q in r["who"] if isinstance(q, dict) and q is not p}
        if act in GOES or str(p.get("person")) not in stay:
            cands = sorted((math.dist(v, txy), s) for s, v in e["xy"].items() if s not in used)
            if cands and cands[0][0] <= REACH_M:
                if act in GOES: p["to_spot"] = cands[0][1]
                else: p["spot"], p["to_spot"] = cands[0][1], None
                return True
        rec = next((t for t in r["things"] if isinstance(t, dict) and t.get("what") == target), None)
        if rec is not None and thing_name(target) in STAGE_THINGS and thing_name(target) not in _NOT_PUTTABLE:
            puts = sorted((math.dist(exy, (v[0], v[2])), n) for n, v in (e.get("put_xy") or {}).items())
            if puts and puts[0][0] <= REACH_M: rec["at"] = puts[0][1]; return True
        return False
    for p in r["who"]:
        if not isinstance(p, dict): continue
        act = ACTION_ALIASES.get(p.get("action"), p.get("action"))
        if act in TOUCH and not fix(p, act): p["action"], p["target"], p["to_spot"] = "idle", None, None
    for b in r["beats"]:
        if not isinstance(b, dict) or ACTION_ALIASES.get(b.get("action"), b.get("action")) not in TOUCH or not isinstance(b.get("who"), int) or not (0 <= b["who"] < len(r["who"])): continue
        p = r["who"][b["who"]]
        if isinstance(p, dict) and not fix(p, ACTION_ALIASES.get(b.get("action"), b.get("action"))): b["action"] = "idle"
    return r


# THE LIFE OF A PLACE: who is there although no row asks for it, by the light. A private place (kitchen, bedroom, bathroom, hall, hill, field, livingroom, hospital, rooftop, a car) has nobody, nor has the classroom (the crowd knows grown-ups only): a family room and a patient's room hold only the story's own people.
LIFE = {"street": {"day": {"walk_by": 12, "hold_phone": 2}, "evening": {"walk_by": 7, "hold_phone": 1}, "night": {"walk_by": 4}, "rain": {"walk_by": 4}},
        "square": {"day": {"walk_by": 8, "stand": 2}, "evening": {"walk_by": 6, "stand": 1}, "night": {"walk_by": 3}, "rain": {"walk_by": 2}},
        "park": {"day": {"walk_by": 6}, "evening": {"walk_by": 4}, "night": {"walk_by": 2}},
        "airport": {"day": {"queue": 8, "sit": 4}, "evening": {"queue": 6, "sit": 3}, "night": {"queue": 3, "sit": 2}},
        "bus": {"day": {"sit": 10}, "evening": {"sit": 8}, "night": {"sit": 5}},
        "office": {"day": {"stand": 4}, "evening": {}, "night": {}},      # after hours it is empty but for the story's own people
        "canteen": {"day": {"stand": 4}, "evening": {"stand": 3}, "night": {"stand": 2}},
        "coffee": {"day": {"stand": 4}, "evening": {"stand": 3}, "night": {"stand": 2}, "rain": {"stand": 3}},
        "restaurant": {"day": {"sit": 3, "stand": 1}, "evening": {"sit": 5, "stand": 1}, "night": {"sit": 2}},      # diners at the bench, the tables and the bar; one stander by is the waiter
        "runway": {"day": {"stand": 3, "walk_by": 2}, "evening": {"stand": 2}, "night": {"stand": 1}, "rain": {"stand": 1}},
        "shop": {"day": {"stand": 5, "hold_phone": 2}, "evening": {"stand": 3, "hold_phone": 1}, "night": {"stand": 1}}}      # shoppers browsing by day, one late hand at night


def life(rows):
    """What code puts into a scene by itself, from its rows: {"crowd": [...], "animals": [...]}, or nothing where a row says the place is empty."""
    of, light = rows[0].get("set") or rows[0].get("place"), rows[0].get("light")
    if any(r.get("crowd") == [] for r in rows): return {}
    out = {"crowd": [{"n": n, "deed": d} for d, n in (LIFE.get(of) or {}).get(light, {}).items()]}
    if of == "park" and light == "day":      # two pigeons where nobody of the scene stands
        used = {p.get(k) for r in rows for p in r.get("who") or [] for k in ("spot", "to_spot")}
        out["animals"] = [{"animal": "pigeon", "action": "peck", "spot": s} for s in [s for s in reversed(spots_of(of)) if s not in used][:2]]
    return {k: v for k, v in out.items() if v}


def hold_ok(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and HOLD_S[0] <= v <= HOLD_S[1]


def hands(row, name):
    """This person's hands do something in the row (stagerows.HANDS), or hold something: a face alone would cut them off."""
    who = row.get("who") or []; mine = [i for i, p in enumerate(who) if isinstance(p, dict) and str(p.get("person") or "").strip().lower() == str(name or "").strip().lower()]
    acts = [who[i] for i in mine] + [b for b in row.get("beats") or [] if isinstance(b, dict) and b.get("who") in mine]
    return any(a.get("holds") or a.get("action") in HANDS for a in acts)


def holds(row):
    """[(share of the shot at which it begins, seconds, whom it keeps still; [] = everybody)] of a row's protected holds: the row's own from the start, then its beats'."""
    got = [(0.0, row)] + [(b.get("at"), b) for b in row.get("beats") or [] if isinstance(b, dict)]
    return [(float(at), float(x["hold"]), list(x["freeze"]) if isinstance(x.get("freeze"), list) else []) for at, x in got if hold_ok(x.get("hold")) and isinstance(at, (int, float))]


def painted(p):
    """A row's painted picture in words the drawer knows, or None: one to four files by their plain names, a known move, numbers that are numbers. A wrong part goes, a wrong file takes the whole."""
    if not isinstance(p, dict) or ("file" in p) == ("layers" in p): return None
    names = p["layers"] if "layers" in p else [p["file"]]
    if not isinstance(names, list) or not 1 <= len(names) <= 4 or not all(isinstance(n, str) and PAINTED_FILE.fullmatch(n) for n in names): return None
    num = lambda v, n, lo, hi: isinstance(v, list) and len(v) == n and all(type(x) in (int, float) and lo <= x <= hi for x in v)
    moves = p.get("move"); many = isinstance(moves, list); known = [m for m in (moves if many else [moves]) if m in PAINTED_MOVES]
    out = {k: p[k] for k in ("file", "layers") if k in p}; out["move"] = known if many and known else known[0] if known else "push"
    for k in ("from", "to"):
        if num(p.get(k), 3, 0, 3) and p[k][0] <= 1 and p[k][1] <= 1 and p[k][2] >= 1: out[k] = p[k]
    if type(p.get("hit")) in (int, float) and 0 <= p["hit"] <= 30: out["hit"] = p["hit"]
    if num(p.get("at"), 2, 0, 1): out["at"] = p["at"]
    n = p.get("note")
    if isinstance(n, dict) and isinstance(n.get("text"), str) and n["text"].strip() and num(n.get("at"), 4, 0, 1) and n["at"][2] > 0 and n["at"][3] > 0:
        out["note"] = {"text": n["text"].strip(), "at": n["at"], **({"tilt": n["tilt"]} if type(n.get("tilt")) in (int, float) and abs(n["tilt"]) <= 45 else {})}
    if type(p.get("depth")) in (int, float) and 0 <= p["depth"] <= 1: out["depth"] = p["depth"]
    cuts = []
    for c in p["cuts"] if isinstance(p.get("cuts"), list) else []:      # another view of the same painting from its second s on
        if not isinstance(c, dict) or type(c.get("s")) not in (int, float) or not 0 < c["s"] <= 30: continue
        q = painted({"file": "x.png", **{k: c[k] for k in ("from", "to", "hit", "at", "move") if k in c}})
        cuts.append({"s": c["s"], **{k: q[k] for k in ("from", "to", "hit", "at", "move") if k in c and k in q and (k != "move" or q[k] == c[k])}})
    if cuts: out["cuts"] = cuts[:6]
    if p.get("lines") is True: out["lines"] = True
    if p.get("effects") is False: out["effects"] = False
    return out


def clean(row):
    """The row with its crowd and animals in words the drawer knows: a wrong name is left out, a wrong deed becomes a plain one, a wrong number or animal goes. Never a reason to hold a film."""
    if not isinstance(row, dict): return row
    has_wears = any(isinstance(p, dict) and p.get("wears") for p in row.get("who") or [])
    if not any(k in row for k in OPTIONAL + ("own", "corner", "painted")) and not has_wears: return row
    row = dict(row); of = row.get("set") or row.get("place"); spots = spots_of(of); people = [p.get("person") for p in row.get("who") or [] if isinstance(p, dict)]; first = people[0] if people else None
    if row.get("still_world") is not True: row.pop("still_world", None)      # only true stands still; false or any other word is no still world
    known = lambda x, names: {k: x[k] for k in ("target", "from", "to", "spot", "near", "leash", "react") if isinstance(x.get(k), str) and x[k] in names[k]}
    for k in OPTIONAL:
        if k in row and k not in ("near", "outside", "effects", "still_world", "plate", "sound_db", "room_db", "does", "still_why") and not isinstance(row[k], list): row.pop(k)      # null = the writer said nothing
    for k, words in (("does", 12), ("still_why", 5)):      # TELLS: what he does / why it stands still, kept as written up to its word count; never drawn as text
        if k in row:
            x = " ".join(str(row[k] or "").split()[:words])
            if x: row[k] = x
            else: row.pop(k)
    for k in ("sound_db", "room_db"):
        if k in row and not (type(row[k]) in (int, float) and -24 <= row[k] <= 6): row.pop(k)
    if "own" in row and not (isinstance(row["own"], str) and OWN.fullmatch(row["own"])): row.pop("own")
    if "painted" in row:
        p = painted(row["painted"]); row.pop("painted")
        if p: row["painted"] = p
    if "corner" in row:
        c = row["corner"] if isinstance(row["corner"], dict) else {}; x = str(c.get("text") or "").strip()
        if CORNER.fullmatch(x): row["corner"] = {"text": x, **({"run": True} if c.get("run") is True else {})}
        else: row.pop("corner")
    if "outside" in row and row["outside"] is not True: row.pop("outside")
    if row.get("still_world") is not True: row.pop("still_world", None)      # only true stands still
    if "effects" in row and row["effects"] is not False: row.pop("effects")
    if "near" in row and not (isinstance(row["near"], dict) and row["near"] and all(isinstance(k, str) and isinstance(v, str) and k in people and v in people for k, v in row["near"].items())): row.pop("near")
    if row.get("crowd"):
        out, left = [], CROWD_ALL
        for x in row["crowd"]:
            if not isinstance(x, dict) or type(x.get("n")) is not int or not 1 <= x["n"] <= CROWD_ONE or len(out) == CROWDS_MOST or not left: continue
            c = {"n": min(x["n"], left), "deed": x.get("deed"), **known(x, {"target": [*people, *spots], "from": spots, "to": spots, "spot": (), "near": (), "leash": (), "react": CROWD_REACTS})}
            if c["deed"] in ("look_at", "point_at") and not c.get("target") and first: c["target"] = first
            if c["deed"] not in CROWD_DEEDS or c["deed"] == "sit" and of not in SEATS or c["deed"] in ("look_at", "point_at") and not c.get("target"): c["deed"] = "stand"
            if x.get("where") == "near": c["where"] = "near"      # placed near the camera: kept, so row_faults can refuse it in a close shot
            if x.get("near") == "near": c["near"] = "near"
            left -= c["n"]; out.append(c)
        row["crowd"] = out
        if not out: row.pop("crowd")      # all of it was wrong: the place's own life, not an empty place
    if row.get("animals"):
        out = []
        for x in row["animals"]:
            deeds = ANIMAL_DEEDS.get(str(x.get("animal"))) if isinstance(x, dict) else None
            if not deeds or len(out) == ANIMALS_MOST: continue
            a = {"animal": x["animal"], "action": x.get("action"), **known(x, {"target": [*people, *spots], "from": spots, "to": spots, "spot": spots, "near": people, "leash": people if x["animal"] == "dog" else ()})}
            if a["action"] not in deeds or a["action"] in ("walk", "trot", "run") and not (a.get("from") and a.get("to")): a["action"] = deeds[0]      # who runs needs a way
            if a.get("leash"): a["near"] = a["leash"]
            if not (a.get("spot") or a.get("near") or a.get("from")): a.update({"near": first} if first and x["animal"] != "pigeon" else {"spot": spots[-1]} if spots else {})
            out.append(a)
        row["animals"] = out
    if has_wears:      # a wears word the stage has not is left out here too, so a row drawn straight is read the same (comicstage.paper)
        who = []
        for p in row.get("who") or []:
            if isinstance(p, dict) and p.get("wears"):
                p = dict(p); w = wears_of(p.get("wears"))
                if w: p["wears"] = list(w)
                else: p.pop("wears", None)
            who.append(p)
        row["who"] = who
    return row


def own_names(rows):
    """The moments typed by hand that these rows name."""
    return sorted({r["own"] for r in rows if r.get("own")})


# THE CAST IS FIXED: the people the stage draws (whatifs/stage/people.js; paper.js draws "hero" as its look "you"). A person with a voice is one of these; anybody else passing by has no name.
CAST_TEXT = {"hero": "curly dark hair, glasses, a green cardigan, one orange sock", "nina": "a young woman, curls tied up, a yellow coat and boots",
             "grubb": "a big bald man with a moustache, white shirt, a red tie with ducks", "driver": "short grey hair, a blue uniform jacket with a badge",
             "lady": "a small old woman, a white plait, purple dress, glasses, a red bag",
             "father": "a broad slightly bent man of 62, thin grey curls, big eyebrows, brown work jacket over a checked shirt, a pencil behind his ear",
             "brother": "a broad man of 34, short dark curls, trimmed beard, orange bomber jacket, easy stance",
             "girl": "a 9-year-old girl, two bunches of hair, red-and-cream striped jumper, blue dungarees, a plaster on her chin",
             "doctor": "a 45-year-old woman, dark brown skin, short grey-black natural hair, white coat over dark green, stethoscope",
             "hero_old": "the hero at 65, grey thinner curls, same glasses, same green cardigan darned at the elbow, slightly bent",
             "mayor": "white hair combed back, a blue suit with gold buttons, a red tie", "waiter": "dark hair combed back, a small moustache, a purple jacket, a red tie", "barber": "bald, a wide red moustache, a mint green jacket",
             "gymman": "a broad man, short blond hair, a pink sports shirt, teal trousers", "oldman": "an old man, thin white hair, glasses, an orange cardigan", "firechief": "a fire chief, a yellow helmet, a moustache, a red coat", "nurse": "a nurse in turquoise, red hair in a bun",
             "referee": "a bald referee in a yellow shirt", "player": "a football player in a red shirt", "player2": "a football player in a blue shirt", "teacher": "a teacher, hair in a bun, red glasses, a pink cardigan", "mum": "a woman, red hair in a tail, a blue coat", "boy": "a boy of seven, short ginger hair, a blue shirt, orange trousers"}
CAST_ALSO = {"boss": "grubb"}      # a name the stage draws as one of them


def in_cast(name): n = str(name or "").strip().lower(); return n in CAST_TEXT or n in CAST_ALSO
