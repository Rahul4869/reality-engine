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
# An insert (kind "insert") has no people: {"insert": {"what": "note", "text": "ONE RULE"} (a number may name its thing: "with": "clock"), "who": [], ...}: a flat, sharp picture by code.
from __future__ import annotations

FPS = 25                        # frames a second of a film of the stage
SPOTS = ("back_left", "back", "back_right", "left", "right", "front")      # the six places of a room where somebody can stand (whatifs/stage/place_kitchen.js)
WORDS = {"kind": ("scene", "insert"),
         "light": ("day", "evening", "night", "rain"),
         "view": ("front", "left", "right"),
         "size": ("eyes", "face", "waist", "whole", "room", "thing"),
         "move": ("still", "follow", "push_in", "pull_back", "round"),
         "insert": ("note", "number", "dial", "clock", "photo", "phone", "sign", "map", "list"),
         "with": ("clock", "money", "calendar", "dial", "plate")}      # a number stands beside its thing; "" = the drawer takes it from the text ("11 minutes" = a clock)
ACTIONS = ("idle", "talk", "sing", "listen", "walk", "sneak", "run", "sit", "stand_up", "reach", "take", "give", "hold", "stick", "write", "point", "hit", "throw", "push", "eat", "jump", "dive", "fall", "sleep", "panic", "celebrate", "hug", "shrug")
GOES = ("walk", "sneak", "run", "dive", "push")      # these want a to_spot
FACES = ("calm", "happy", "laugh", "surprised", "sad", "angry", "scared", "sly", "blink")
KEYS = ("line", "word", "kind", "place", "light", "camera", "who", "things", "insert", "beats", "wants", "sound")
PERSON = ("person", "spot", "to_spot", "action", "target", "faces", "face", "holds")
WHO_MOST = 3                    # people with a part in one shot; more are the crowd of the place
MOVES_MOST = 0.25               # the camera stands: at most one shot in four moves it
INSERT_EVERY_S = 20.0           # a flat insert (a number, a note, a dial) at least so often
EYES_EVERY_S = 120.0            # the eyes alone (chin and hair cut) at most so often: between them it is a face
