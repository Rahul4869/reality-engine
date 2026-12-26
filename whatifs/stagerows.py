"""THE STAGE'S SHOT ROW: the one form of a shot of a film drawn by our own stage (whatifs/stage: jointed figures in real rooms, any camera). See docs/CURRENT/SYSTEM.md."""
# The writer writes it, the checks read it, comicstage draws it. Words only: no share of the frame, no pose drawing.
# One row:
# {"line": 12, "word": 0, "kind": "scene", "place": "kitchen", "light": "night",
#  "camera": {"view": "left", "on": "hero", "size": "waist", "move": "still"},      ("on": a person of "who", a thing of "things", or "all" = everybody in the picture)
#  "who": [{"person": "hero", "spot": "back_right", "to_spot": null, "action": "hold", "target": "note", "faces": "you", "face": "sly", "holds": "note"}],
#  "things": [{"what": "suitcase", "at": "front", "state": "", "text": ""}],
#  "insert": null,
#  "beats": [{"at": 0.6, "who": 0, "action": null, "face": "surprised", "faces": null}],
#  "wants": "he must reach the door before she wakes", "sound": ""}
# "place" is the story's place (scenes are cut by it), "set" the room of the stage it is drawn in (catalogue; code writes it; a row without it is drawn as its place). "spot"s are the set's own; a thing's "at" is a spot, a put or a wall of it.
# An insert (kind "insert") has no people: {"insert": {"what": "note", "text": "ONE RULE"} (a number may name its thing: "with": "clock"), "who": [], ...}: a flat, sharp picture by code.
from __future__ import annotations

import functools, json, os, re

FPS = 25                        # frames a second of a film of the stage
SPOTS = ("back_left", "back", "back_right", "left", "right", "front")      # the KITCHEN's six places where somebody can stand (whatifs/stage/place_kitchen.js); every set has its own: spots_of
WORDS = {"kind": ("scene", "insert"),
         "light": ("day", "evening", "night", "rain"),
         "view": ("front", "left", "right"),
         "size": ("eyes", "face", "waist", "whole", "room", "thing"),
         "move": ("still", "follow", "push_in", "pull_back", "round"),
         "join": ("whip", "whip_left"),      # camera.join: null by default; a whip pan into this row (shot.js whipCamera), the law in stagewrite.hard_faults
         "insert": ("note", "number", "dial", "clock", "photo", "phone", "sign", "map", "list"),
         "with": ("clock", "money", "calendar", "dial", "plate")}      # a number stands beside its thing; "" = the drawer takes it from the text ("11 minutes" = a clock)
ACTIONS = ("idle", "talk", "sing", "listen", "walk", "sneak", "run", "sit", "stand_up", "reach", "take", "give", "hold", "stick", "write", "point", "hit", "throw", "push", "eat", "jump", "dive", "fall", "sleep", "panic", "celebrate", "hug", "shrug", "sly_look",
           "pull_resist", "quarrel", "comfort", "stumble_into", "cry", "laugh", "scared", "walk_rec")      # the recorded deeds (whatifs/stage/motion4.js): by the lines below the writer is told what each shows
GOES = ("walk", "sneak", "run", "dive", "push", "walk_rec")      # these want a to_spot
ACTION_ALIASES = {"hug": "comfort", "pull": "pull_resist", "cry_c3": "cry", "laugh_c3": "laugh"}      # an old word for comforting, pulling, crying or laughing is read as the new deed (stagewrite.norm, paper.js)
DEED_LINES = {"pull_resist": "pull_resist: one pulls hard, the other holds back and digs in (two people, about 3.5 s)",
              "quarrel": "quarrel: two people argue face to face, hands flying, answering each other (two people, about 3.5 s)",
              "comfort": "comfort: one walks to the other and holds him in a real hug, chest to chest, and he leans in (two people, about 3 s)",
              "stumble_into": "stumble_into: one trips into the other, who catches the blow, and both recover (two people, about 3 s)",
              "cry": "cry: one cries, shoulders shaking, a hand wiping an eye (one person, about 3.5 s)",
              "laugh": "laugh: one laughs, head back, shoulders shaking (one person, about 3.5 s)",
              "scared": "scared: one starts back in fright, hands up, then stands shaking (one person, about 3 s)",
              "walk_rec": "walk_rec: one walks with a walk taken from a real recording (one person, about 3 s across a room)"}
FACES = ("calm", "happy", "laugh", "surprised", "sad", "angry", "scared", "sly", "blink")
GAZE_WORDS = ("away", "down", "up", "shut")      # "faces" words that name no person or thing: to the side with fewer people (a little down), to the floor before his feet, over the heads, eyes shut and held shut
CROWD_DEEDS = ("stand", "sit", "walk_by", "queue", "look_at", "hold_phone", "clap", "laugh", "jump_back", "duck", "point_at", "freeze")      # whatifs/stage/people_crowd.js
ANIMAL_DEEDS = {"dog": ("stand", "sit", "walk", "trot", "run", "jump", "bark", "wag", "sniff", "look_at", "shake", "freeze"), "cat": ("sit", "walk", "jump", "arch", "wash", "look_at", "sleep"),
                "pigeon": ("peck", "walk", "fly_off")}      # animals.js; the first word is what one does of whom nothing fitting was said
SEATS = ("bus", "airport")      # the sets whose seats the crowd knows
CROWDS_MOST, CROWD_ONE, CROWD_ALL, ANIMALS_MOST = 3, 20, 30, 3      # of one picture: groups, people in a group, people in all (crowd_check.mjs: 30 stay under its 60,000 triangles), animals
CROWD_SCENES = 2                # so many scenes of a film may have a crowd the writer asked for (the desk, 26 Dec 2026)
OPTIONAL = ("crowd", "animals")      # a row may carry them; "crowd": [] = this place is empty on purpose
OWN = re.compile(r"[a-z][a-z0-9_]{0,23}")      # "own": the name of a moment typed by hand (whatifs/stage/own_<name>.js); no writer is told of it
KEYS = ("line", "word", "kind", "place", "set", "light", "camera", "who", "things", "insert", "beats", "wants", "sound")
PERSON = ("person", "spot", "to_spot", "action", "target", "faces", "face", "holds")
WHO_MOST = 3                    # people with a part in one shot; more are the crowd of the place
MOVES_MOST = 0.25               # the writer's own moves (a walk followed, something uncovered, round somebody): at most so many of the shots; the slow push in is laid by code (comicstage.pushes)
PUSH_SHARE, PUSH_LEAST, PUSH_MOST = 0.6, 0.5, 2 / 3      # 26 Dec 2026, counted on 23 films (the desk): a slow eased push in on half to two thirds of the shots, the others stand
PUSH_RATE, PUSH_S, PUSH_SHORT_S = 0.0014, 1.0, 0.5       # so much of the picture a frame on the mean of the move, about so many seconds long, never shorter than the last
MEAN_MOST = 2.1                 # seconds of a shot on the mean: about 30 shots a minute
INSERT_EVERY_S = 20.0           # a flat insert (a number, a note, a dial) at least so often
EYES_EVERY_S = 120.0            # the eyes alone (chin and hair cut) at most so often: between them it is a face


@functools.lru_cache(maxsize=1)
def catalogue():
    """{set: {"spots": {spot: what stands there or ""}, "things", "put", "walls", "lights", "kind"}} of the sets the stage can draw (whatifs/stage/places.json, made by tools/stage_places.mjs)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage", "places.json"), encoding="utf-8") as f: return json.load(f)


def spots_of(place):
    """The spots of one set in its own order; () where the stage has no such set."""
    return tuple((catalogue().get(str(place)) or {}).get("spots") or ())


# THE LIFE OF A PLACE: who is there although no row asks for it, by the light. A private place (kitchen, bedroom, hall, hill, field) has nobody.
LIFE = {"street": {"day": {"walk_by": 12, "hold_phone": 2}, "evening": {"walk_by": 7, "hold_phone": 1}, "night": {"walk_by": 4}, "rain": {"walk_by": 4}},
        "square": {"day": {"walk_by": 8, "stand": 2}, "evening": {"walk_by": 6, "stand": 1}, "night": {"walk_by": 3}, "rain": {"walk_by": 2}},
        "park": {"day": {"walk_by": 6}, "evening": {"walk_by": 4}, "night": {"walk_by": 2}},
        "airport": {"day": {"queue": 8, "sit": 4}, "evening": {"queue": 6, "sit": 3}, "night": {"queue": 3, "sit": 2}},
        "bus": {"day": {"sit": 10}, "evening": {"sit": 8}, "night": {"sit": 5}},
        "office": {"day": {"stand": 4}, "evening": {"stand": 3}, "night": {"stand": 1}},
        "canteen": {"day": {"stand": 4}, "evening": {"stand": 3}, "night": {"stand": 2}},
        "coffee": {"day": {"stand": 4}, "evening": {"stand": 3}, "night": {"stand": 2}, "rain": {"stand": 3}},
        "runway": {"day": {"stand": 3, "walk_by": 2}, "evening": {"stand": 2}, "night": {"stand": 1}, "rain": {"stand": 1}}}


def life(rows):
    """What code puts into a scene by itself, from its rows: {"crowd": [...], "animals": [...]}, or nothing where a row says the place is empty."""
    of, light = rows[0].get("set") or rows[0].get("place"), rows[0].get("light")
    if any(r.get("crowd") == [] for r in rows): return {}
    out = {"crowd": [{"n": n, "deed": d} for d, n in (LIFE.get(of) or {}).get(light, {}).items()]}
    if of == "park" and light == "day":      # two pigeons where nobody of the scene stands
        used = {p.get(k) for r in rows for p in r.get("who") or [] for k in ("spot", "to_spot")}
        out["animals"] = [{"animal": "pigeon", "action": "peck", "spot": s} for s in [s for s in reversed(spots_of(of)) if s not in used][:2]]
    return {k: v for k, v in out.items() if v}


def clean(row):
    """The row with its crowd and animals in words the drawer knows: a wrong name is left out, a wrong deed becomes a plain one, a wrong number or animal goes. Never a reason to hold a film."""
    if not isinstance(row, dict) or not any(k in row for k in OPTIONAL + ("own",)): return row
    row = dict(row); of = row.get("set") or row.get("place"); spots = spots_of(of); people = [p.get("person") for p in row.get("who") or [] if isinstance(p, dict)]; first = people[0] if people else None
    known = lambda x, names: {k: x[k] for k in ("target", "from", "to", "spot", "near", "leash") if isinstance(x.get(k), str) and x[k] in names[k]}
    for k in OPTIONAL:
        if k in row and not isinstance(row[k], list): row.pop(k)      # null = the writer said nothing
    if "own" in row and not (isinstance(row["own"], str) and OWN.fullmatch(row["own"])): row.pop("own")
    if row.get("crowd"):
        out, left = [], CROWD_ALL
        for x in row["crowd"]:
            if not isinstance(x, dict) or type(x.get("n")) is not int or not 1 <= x["n"] <= CROWD_ONE or len(out) == CROWDS_MOST or not left: continue
            c = {"n": min(x["n"], left), "deed": x.get("deed"), **known(x, {"target": [*people, *spots], "from": spots, "to": spots, "spot": (), "near": (), "leash": ()})}
            if c["deed"] in ("look_at", "point_at") and not c.get("target") and first: c["target"] = first
            if c["deed"] not in CROWD_DEEDS or c["deed"] == "sit" and of not in SEATS or c["deed"] in ("look_at", "point_at") and not c.get("target"): c["deed"] = "stand"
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
    return row


def own_names(rows):
    """The moments typed by hand that these rows name."""
    return sorted({r["own"] for r in rows if r.get("own")})


# THE CAST IS FIXED: the people the stage draws (whatifs/stage/people.js; paper.js draws "hero" as its look "you"). A person with a voice is one of these; anybody else passing by has no name.
CAST_TEXT = {"hero": "curly dark hair, glasses, a green cardigan, one orange sock", "nina": "a young woman, curls tied up, a yellow coat and boots",
             "grubb": "a big bald man with a moustache, white shirt, a red tie with ducks", "driver": "short grey hair, a blue uniform jacket with a badge",
             "lady": "a small old woman, a white plait, purple dress, glasses, a red bag"}
CAST_ALSO = {"boss": "grubb"}      # a name the stage draws as one of them


def in_cast(name): n = str(name or "").strip().lower(); return n in CAST_TEXT or n in CAST_ALSO
