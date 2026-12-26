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

import functools, json, os

FPS = 25                        # frames a second of a film of the stage
SPOTS = ("back_left", "back", "back_right", "left", "right", "front")      # the KITCHEN's six places where somebody can stand (whatifs/stage/place_kitchen.js); every set has its own: spots_of
WORDS = {"kind": ("scene", "insert"),
         "light": ("day", "evening", "night", "rain"),
         "view": ("front", "left", "right"),
         "size": ("eyes", "face", "waist", "whole", "room", "thing"),
         "move": ("still", "follow", "push_in", "pull_back", "round"),
         "insert": ("note", "number", "dial", "clock", "photo", "phone", "sign", "map", "list"),
         "with": ("clock", "money", "calendar", "dial", "plate")}      # a number stands beside its thing; "" = the drawer takes it from the text ("11 minutes" = a clock)
ACTIONS = ("idle", "talk", "sing", "listen", "walk", "sneak", "run", "sit", "stand_up", "reach", "take", "give", "hold", "stick", "write", "point", "hit", "throw", "push", "eat", "jump", "dive", "fall", "sleep", "panic", "celebrate", "hug", "shrug", "sly_look")
GOES = ("walk", "sneak", "run", "dive", "push")      # these want a to_spot
FACES = ("calm", "happy", "laugh", "surprised", "sad", "angry", "scared", "sly", "blink")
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


# THE CAST IS FIXED: the people the stage draws (whatifs/stage/people.js; paper.js draws "hero" as its look "you"). A person with a voice is one of these; anybody else passing by has no name.
CAST_TEXT = {"hero": "curly dark hair, glasses, a green cardigan, one orange sock", "nina": "a young woman, curls tied up, a yellow coat and boots",
             "grubb": "a big bald man with a moustache, white shirt, a red tie with ducks", "driver": "short grey hair, a blue uniform jacket with a badge",
             "lady": "a small old woman, a white plait, purple dress, glasses, a red bag"}
CAST_ALSO = {"boss": "grubb"}      # a name the stage draws as one of them


def in_cast(name): n = str(name or "").strip().lower(); return n in CAST_TEXT or n in CAST_ALSO
