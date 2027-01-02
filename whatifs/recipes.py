"""Our own movement: the reader names places and a recipe in a finished painting, this code makes its shots (ownmove.planned). See docs/CURRENT/SYSTEM.md."""
# Director's recipes for moving finished paintings by code (OWN_MOVE contract).
#
# Turns a single compact vision-look answer (places + chosen recipe + landing word)
# into bounded, deterministic, engine_free.py-compatible shots with all 10 OWN_MOVE
# laws enforced in code. Pure Python stdlib; numpy/cv2/PIL are optional and only
# used by plain() when inspecting an image file or array.
from __future__ import annotations

import copy
import difflib
import hashlib
import json
import math
import random
import re

# ------------------------------------------------------------------ law constants
FPS = 24
WIDE_SIZE = (1920, 1080)
TALL_SIZE = (1080, 1920)
WIDE_ASP = WIDE_SIZE[0] / WIDE_SIZE[1]
TALL_ASP = TALL_SIZE[0] / TALL_SIZE[1]

SHOT_MIN_S = 0.7
SHOT_MAX_S = 4.5      # a shot may stand so long where the words show one thing (2 Jan 2027: every shot over 2.5 s was told in two, and a quarter of a film's shots lasted 1.8 s)
QUIET_LAST_MAX_S = 4.5
TALL_MAX_S = WAS_MAX_S = 3.2      # on the phone no longer than before
SIZE_DIFF_MIN = 1.35
CENTER_DIFF_MIN = 0.25

SHARP_MIN_PX = 0.55
Z_MIN = 1.0
Z_MAX_DEFAULT = 1.81  # floor(1.0 / 0.55 * 100) / 100: safe even at 1x painting resolution
Z_MAX_ABS = 3.6

HEAD_SIDE_PAD = 0.95
HEAD_TOP_PAD = 1.0       # the whole forehead: in the very hit of d3 it was cut (1 Jan 2027)
HEAD_BOT_PAD = 0.75
HEAD_OUT_SIDE_PAD = 0.85
HEAD_OUT_TOP_PAD = 0.85
HEAD_OUT_BOT_PAD = 0.85

FOLD_MIN = 0.45
ACT_MIN_SHARE = 1.0 / 3.0

BLINK_HEAD_MIN_H = 1.0 / 6.0
BLINK_MIN_S = 2.5
BLINK_MAX_S = 4.0
BLINK_DUR_S = 0.14
STANDS_S = 2.0
BLINK_HIT_CLEAR_S = 0.6      # no eye shuts so near the great moment

CUT_BEFORE_LAND_FRAMES = 2
FLASH_MAX_PER_S = 3
FLASH_GAP_S = 0.36
MAX_ANSWER_TOKENS = 260

MARK_KINDS = ("blow", "fall", "magic", "water", "door", "step")
AIRS = ("none", "dust", "rain", "spray", "snow", "sparks", "leaves", "mist")
EASE_WORDS = ("lin", "in", "out", "io", "snap", "back")
RECIPE_FALLBACK_ORDER = (
    "arrival", "towering", "shock", "disbelief", "command", "begging",
    "quiet_talk", "joke_dry", "stare", "blow", "fall", "splash", "storm",
    "magic_out", "reveal_behind", "crowd_reacts", "chase", "hiding",
    "fear_dark", "power_grows", "thing_found", "tenderness", "grief",
    "triumph", "loneliness", "time_passes", "door", "map_plan", "last_look",
)
QUIET_RECIPES = frozenset((
    "quiet_talk", "stare", "begging", "tenderness", "grief",
    "loneliness", "time_passes", "hiding", "last_look", "map_plan",
))
FAULTS = (
    "", "doubled", "missing_person", "wrong_clothes", "bad_face",
    "bad_hands", "broken", "off_scene", "text_smear", "dark", "indecent",
)
COL_GOLD = [255, 214, 120]
COL_WHITE = [235, 240, 255]
COL_BLUE = [120, 190, 255]
COL_WARM = [255, 190, 90]
COL_GREEN = [120, 255, 140]
COL_SPRAY = [205, 230, 255]
COL_ASH = [155, 160, 175]
COL_DUST = [255, 230, 170]
COL_PAPER = [250, 242, 228]

HOWS = ("raise", "lower", "close", "push", "pull", "hold", "step")      # what a hand or a body does

# ------------------------------------------------------------------ reader prompt & schema
ORDER = (
    "You look at a page of 4 to 6 paintings for an animated story film. "
    "For each numbered painting you get: words spoken with seconds, who does what, whom it is about. "
    "Return JSON only: one entry per painting id under \"items\". "
    "Use 0..1 shares of width (x) and height (y); r is a share of width. "
    "Keep each painting entry under 260 tokens.\n"
    "Fields per painting:\n"
    "- id: painting id string.\n"
    "- ok: true if usable, else false with one fault word from FAULTS.\n"
    "- fault: \"\" or one of doubled, missing_person, wrong_clothes, bad_face, bad_hands, broken, off_scene, text_smear, dark, indecent.\n"
    "- heads: [{\"who\":\"A\",\"at\":[x,y],\"r\":r,\"top\":y,\"mouth\":[x,y,r]|null,\"lips\":[x,y,r]|null,\"child\":false}] (top: the highest point of hair, hat or crown; mouth: one that is painted open; lips: the line of one that is painted shut, r half its length; both null where it is hidden; at most 6; main subject first; leave out a face that is only a shape under water or in the dark).\n"
    "- hands: [[x,y,r]] (up to 4 hands that move or hold something; r takes in the whole thing held).\n"
    "- does: [{\"who\":\"A\",\"how\":\"raise\",\"hand\":[x,y,r],\"joint\":[x,y]}] (1 or 2, the main one first, then whoever else stretches out a hand: the hand that acts at the land word and the elbow or shoulder it turns about; "
    "how is one of raise, lower, close, push, pull, hold, step; hold = carries or withstands a weight, step = is thrown or steps back; nobody's hand in sight: hand null).\n"
    "- hangs: [[x,y,r]] (up to 4 hanging cloth, hair, cape, lamp or sign).\n"
    "- floats: [[x,y,r]] (up to 2 boats or things afloat).\n"
    "- water: [[x,y,rx,ry]] (up to 2 water areas).\n"
    "- lights: [[x,y,r]] (up to 3 lamps, fire, eyes, sun or glowing things).\n"
    "- leftover: [x,y,r] or null (a ghost of something that was painted out: a half-erased wing or limb, a smear, a round thing that lost its shape; null where the painting is clean).\n"
    "- air: what flies in the air of this painting or belongs to its place, one of dust, rain, spray, snow, sparks, leaves, mist, none.\n"
    "- same: only for a painting whose scene says \"after\": true when it is the painting just before it one beat later (the same place, people, faces, clothes and side), else false.\n"
    "- crowd: [x,y,w,h] round the faces of a crowd behind or over the main people, null when there is none (no picture may show its bodies without their faces).\n"
    "- great: {\"at\":[x,y,rx,ry],\"goes\":\"presses\",\"word\":\"lifts\"} or null: the one huge thing over or behind the people (a fist, wave, beast, ship, moon) and what the words say it does here: presses, lifts, falls, sinks, rises or stays; word = the spoken word at which it does it, or \"\".\n"
    "- shows: {\"what\":\"phone\",\"at\":[x,y,w,h,lean]|null,\"how\":\"count\",\"from\":0,\"to\":100,\"unit\":\"%\",\"word\":\"charged\",\"till\":\"hundred\"} or null: a thing the words turn on that changes (a screen, dial, gauge, clock): at = its screen or dial, lean in degrees, null when the painting does not hold it; how = count (its number runs), fill (its level rises) or turn (the hands of a clock, from and to in turns); from which spoken word till which.\n"
    "- runs: {\"who\":\"A\",\"of\":\"lightning\",\"how\":\"round\",\"path\":[[x,y]],\"word\":\"around\"} or null: a force the words send round somebody (path empty) or along a way (path of 3 to 8 places); of = lightning, fire, water or light.\n"
    "- recipe: one name from RECIPES.\n"
    "- second: a different backup name from RECIPES.\n"
    "- land: the single spoken word where the deed lands, or \"\".\n"
    "- about: [{\"word\":\"she\",\"who\":\"A\"}] (up to 3: from which spoken word on the words are about whom in this painting; empty when about the same one all the time).\n"
    "- speaks: [{\"who\":\"A\",\"at\":[[t0,t1]]}] (seconds from scene start; empty for narrator).\n"
    "RECIPES: " + ", ".join(RECIPE_FALLBACK_ORDER) + "."
)

FORCES = {"lightning": [255, 232, 120], "fire": [255, 138, 48], "water": [120, 200, 255], "light": [255, 226, 170]}
GOES = ("presses", "lifts", "falls", "sinks", "rises", "stays")

SCHEMA = {
    "type": "object",
    "required": ["items"],
    "properties": {
        "items": {
            "type": "array",
            "minItems": 1,
            "maxItems": 6,
            "items": {
                "type": "object",
                "required": ["id", "ok", "heads", "recipe", "second", "land", "speaks"],
                "properties": {
                    "id": {"type": "string"},
                    "ok": {"type": "boolean"},
                    "same": {"type": "boolean"},
                    "great": {"anyOf": [{"type": "null"}, {"type": "object", "additionalProperties": False, "required": ["at", "goes", "word"], "properties": {
                        "at": {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4}, "goes": {"type": "string", "enum": list(GOES)}, "word": {"type": "string"}}}]},
                    "shows": {"anyOf": [{"type": "null"}, {"type": "object", "required": ["what", "how", "word"], "properties": {
                        "what": {"type": "string"}, "at": {"anyOf": [{"type": "null"}, {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 5}]}, "how": {"type": "string", "enum": ["count", "fill", "turn"]},
                        "from": {"type": "number"}, "to": {"type": "number"}, "unit": {"type": "string"}, "word": {"type": "string"}, "till": {"type": "string"}}}]},
                    "runs": {"anyOf": [{"type": "null"}, {"type": "object", "required": ["who", "of", "how", "word"], "properties": {
                        "who": {"type": "string"}, "of": {"type": "string", "enum": list(FORCES)}, "how": {"type": "string", "enum": ["round", "along"]}, "word": {"type": "string"},
                        "path": {"type": "array", "maxItems": 8, "items": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2}}}}]},
                    "crowd": {"anyOf": [{"type": "null"}, {"type": "array", "items": {"type": "number"}, "minItems": 4, "maxItems": 4}]},
                    "air": {"type": "string", "enum": list(AIRS)},
                    "leftover": {"anyOf": [{"type": "null"}, {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}]},
                    "fault": {"type": "string", "enum": list(FAULTS)},
                    "heads": {
                        "type": "array",
                        "maxItems": 6,
                        "items": {
                            "type": "object",
                            "required": ["who", "at", "r"],
                            "properties": {
                                "who": {"type": "string"},
                                "at": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
                                "r": {"type": "number", "minimum": 0.01, "maximum": 0.5},
                                "mouth": {
                                    "anyOf": [
                                        {"type": "null"},
                                        {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3},
                                    ]
                                },
                                "top": {"type": "number"},
                                "lips": {"anyOf": [{"type": "null"}, {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}]},
                                "child": {"type": "boolean"},
                            },
                        },
                    },
                    "hands": {"type": "array", "maxItems": 4, "items": {"type": "array", "minItems": 3, "maxItems": 3}},
                    "does": {
                        "type": "array",
                        "maxItems": 2,
                        "items": {
                            "type": "object",
                            "required": ["who", "how"],
                            "properties": {
                                "who": {"type": "string"},
                                "how": {"type": "string", "enum": list(HOWS)},
                                "hand": {"anyOf": [{"type": "null"}, {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}]},
                                "joint": {"anyOf": [{"type": "null"}, {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2}]},
                            },
                        },
                    },
                    "hangs": {"type": "array", "maxItems": 4, "items": {"type": "array", "minItems": 3, "maxItems": 3}},
                    "floats": {"type": "array", "maxItems": 2, "items": {"type": "array", "minItems": 3, "maxItems": 3}},
                    "water": {"type": "array", "maxItems": 2, "items": {"type": "array", "minItems": 4, "maxItems": 4}},
                    "lights": {"type": "array", "maxItems": 3, "items": {"type": "array", "minItems": 3, "maxItems": 3}},
                    "recipe": {"type": "string", "enum": list(RECIPE_FALLBACK_ORDER)},
                    "second": {"type": "string", "enum": list(RECIPE_FALLBACK_ORDER)},
                    "land": {"type": "string"},
                    "about": {"type": "array", "maxItems": 3, "items": {"type": "object", "required": ["word", "who"], "properties": {"word": {"type": "string"}, "who": {"type": "string"}}}},
                    "speaks": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["who", "at"],
                            "properties": {
                                "who": {"type": "string"},
                                "at": {"type": "array", "items": {"type": "array", "minItems": 2, "maxItems": 2}},
                            },
                        },
                    },
                },
            },
        }
    },
}

_RECIPE_ALIASES = {
    "arrive": "arrival", "entrance": "arrival", "mighty_arrival": "arrival",
    "tower": "towering", "loom": "towering", "looming": "towering", "giant": "towering",
    "stun": "shock", "stunned": "shock", "surprise": "shock", "gasp": "shock",
    "doubt": "disbelief", "double_take": "disbelief", "doubletake": "disbelief",
    "order": "command", "shout": "command", "speak_command": "command",
    "beg": "begging", "plead": "begging", "pleading": "begging",
    "talk": "quiet_talk", "conversation": "quiet_talk", "whisper": "quiet_talk", "quiet": "quiet_talk",
    "joke": "joke_dry", "dry_joke": "joke_dry", "punchline": "joke_dry", "comedy": "joke_dry",
    "staring": "stare", "hold_stare": "stare", "gaze": "stare",
    "hit": "blow", "strike": "blow", "punch": "blow", "impact": "blow", "slam": "blow",
    "drop": "fall", "falling": "fall", "tumble": "fall",
    "water_splash": "splash", "plunge": "splash", "wave": "splash",
    "tempest": "storm", "rain": "storm", "lightning": "storm", "thunder": "storm",
    "magic_fails": "magic_out", "power_fails": "magic_out", "fade": "magic_out", "empty_magic": "magic_out",
    "reveal": "reveal_behind", "behind": "reveal_behind", "unveil": "reveal_behind",
    "crowd": "crowd_reacts", "reaction": "crowd_reacts", "crowd_gasp": "crowd_reacts",
    "run": "chase", "pursuit": "chase", "flee": "chase",
    "hide": "hiding", "sneak": "hiding", "hidden": "hiding",
    "fear": "fear_dark", "dark": "fear_dark", "horror": "fear_dark", "shadow": "fear_dark",
    "power": "power_grows", "charge": "power_grows", "rise": "power_grows", "energy": "power_grows",
    "found": "thing_found", "find": "thing_found", "discovery": "thing_found", "clue": "thing_found",
    "tender": "tenderness", "warm": "tenderness", "kindness": "tenderness", "comfort": "tenderness",
    "sad": "grief", "mourning": "grief", "loss": "grief", "sorrow": "grief",
    "win": "triumph", "victory": "triumph", "hero": "triumph",
    "alone": "loneliness", "lonely": "loneliness", "solitude": "loneliness",
    "time": "time_passes", "later": "time_passes", "wait": "time_passes", "passage": "time_passes",
    "open_door": "door", "gate": "door", "knock": "door",
    "map": "map_plan", "plan": "map_plan", "note": "map_plan", "letter": "map_plan",
    "ending": "last_look", "goodbye": "last_look", "farewell": "last_look", "final_look": "last_look",
}


# ------------------------------------------------------------------ deterministic helpers
def _seed_int(seed):
    if isinstance(seed, int):
        return seed & 0xFFFFFFFF
    return int(hashlib.sha256(str(seed).encode("ascii", "ignore")).hexdigest()[:8], 16)


def _rng(seed, salt=""):
    return random.Random(_seed_int(f"{seed}:{salt}"))


def _snap_t(t):
    return round(round(max(0.0, float(t)) * FPS) / FPS, 4)


def _clamp(v, lo, hi):
    return max(lo, min(hi, float(v)))


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))


def _asp(tall=False):
    return TALL_ASP if tall else WIDE_ASP


def _z_max(places=None, tall=False):
    out_w = TALL_SIZE[0] if tall else WIDE_SIZE[0]
    pic_w = None
    if isinstance(places, dict):
        pic_w = places.get("pic_w") or places.get("src_w")
    if _is_num(pic_w) and float(pic_w) > 0:
        return max(Z_MIN, min(Z_MAX_ABS, (float(pic_w) / out_w) / SHARP_MIN_PX))
    return Z_MAX_DEFAULT


def _norm_coord(v):
    if not _is_num(v):
        return None
    f = float(v)
    if 1.0 < f <= 100.0:
        f /= 100.0
    return _clamp(f, 0.0, 1.0)


def _norm_radius(v, lo=0.015, hi=0.45):
    if not _is_num(v):
        return None
    f = float(v)
    if 1.0 < f <= 100.0:
        f /= 100.0
    return _clamp(f, lo, hi)


def _norm_pair(raw, default=(0.5, 0.5)):
    if isinstance(raw, (list, tuple)) and len(raw) >= 2:
        x, y = _norm_coord(raw[0]), _norm_coord(raw[1])
        if x is not None and y is not None:
            return [round(x, 4), round(y, 4)]
    return [float(default[0]), float(default[1])]


def _norm_circle(raw, default_r=0.06, lo=0.02, hi=0.35):
    if isinstance(raw, (list, tuple)) and len(raw) >= 2:
        x, y = _norm_coord(raw[0]), _norm_coord(raw[1])
        if x is None or y is None:
            return None
        r = _norm_radius(raw[2], lo, hi) if len(raw) >= 3 else default_r
        return [round(x, 4), round(y, 4), round(r if r is not None else default_r, 4)]
    if isinstance(raw, dict) and "at" in raw:
        xy = _norm_pair(raw["at"], None)
        if xy is None:
            return None
        r = _norm_radius(raw.get("r"), lo, hi)
        return [xy[0], xy[1], round(r if r is not None else default_r, 4)]
    return None


def _norm_water(raw):
    if isinstance(raw, (list, tuple)) and len(raw) >= 2:
        x, y = _norm_coord(raw[0]), _norm_coord(raw[1])
        if x is None or y is None:
            return None
        rx = _norm_radius(raw[2], 0.08, 0.9) if len(raw) >= 3 else 0.45
        ry = _norm_radius(raw[3], 0.04, 0.45) if len(raw) >= 4 else 0.14
        return [round(x, 4), round(y, 4), round(rx or 0.45, 4), round(ry or 0.14, 4)]
    if isinstance(raw, dict) and "at" in raw:
        xy = _norm_pair(raw["at"], None)
        if xy is None:
            return None
        rx = _norm_radius(raw.get("rx", raw.get("r", 0.45)), 0.08, 0.9) or 0.45
        ry = _norm_radius(raw.get("ry", 0.14), 0.04, 0.45) or 0.14
        return [xy[0], xy[1], round(rx, 4), round(ry, 4)]
    return None


def _norm_head(raw, idx=0):
    if isinstance(raw, (list, tuple)) and len(raw) >= 2:
        x, y = _norm_coord(raw[0]), _norm_coord(raw[1])
        if x is None or y is None:
            return None
        r = _norm_radius(raw[2], 0.015, 0.42) if len(raw) >= 3 else 0.07
        return {
            "who": f"P{idx + 1}",
            "at": [round(x, 4), round(y, 4)],
            "r": round(r if r is not None else 0.07, 4),
            "mouth": None,
            "speaks": [],
            "child": False,
        }
    if not isinstance(raw, dict):
        return None
    at_raw = raw.get("at")
    if not (isinstance(at_raw, (list, tuple)) and len(at_raw) >= 2):
        if _is_num(raw.get("x")) and _is_num(raw.get("y")):
            at_raw = [raw["x"], raw["y"]]
        else:
            return None
    x, y = _norm_coord(at_raw[0]), _norm_coord(at_raw[1])
    if x is None or y is None:
        return None
    r = _norm_radius(raw.get("r"), 0.015, 0.42)
    r = round(r if r is not None else 0.07, 4)
    mouth = _norm_circle(raw.get("mouth"), default_r=max(0.01, r * 0.25), lo=0.008, hi=0.16)
    speaks = []
    for sp in raw.get("speaks") or ():
        if isinstance(sp, (list, tuple)) and len(sp) >= 2 and _is_num(sp[0]) and _is_num(sp[1]):
            a, b = max(0.0, float(sp[0])), max(0.0, float(sp[1]))
            if b > a + 0.02:
                speaks.append([round(a, 3), round(b, 3)])
    age = raw.get("age")
    child = bool(raw.get("child") or raw.get("minor")) or (_is_num(age) and float(age) < 18)
    who = str(raw.get("who") or f"P{idx + 1}").strip() or f"P{idx + 1}"
    top = float(raw["top"]) if _is_num(raw.get("top")) and -0.02 <= raw["top"] < y and y - raw["top"] < 6 * r * 16 / 9 else None
    lips = None if mouth else _norm_circle(raw.get("lips"), default_r=max(0.004, r * 0.2), lo=0.002, hi=0.1)
    lips = lips if lips and math.hypot(lips[0] - x, (lips[1] - y) / 1.3) < 1.3 * r else None      # a mouth is on its face
    return {"who": who, "at": [round(x, 4), round(y, 4)], "r": r, "mouth": mouth, **({"lips": lips} if lips else {}), **({"top": round(top, 4)} if top is not None else {}), "speaks": speaks, "child": child}


def _clean_does(raw):
    """What is done with the body, the main one first; whatever cannot be read is left out, never a fault."""
    out = []
    for d in raw if isinstance(raw, (list, tuple)) else ():
        if not isinstance(d, dict):
            continue
        how = str(d.get("how") or "").strip().lower()
        hand = _norm_circle(d.get("hand"), 0.055, 0.015, 0.16) if isinstance(d.get("hand"), (list, tuple)) else None
        j = d.get("joint")
        joint = [round(_norm_coord(j[0]), 4), round(_norm_coord(j[1]), 4)] if isinstance(j, (list, tuple)) and len(j) >= 2 and _is_num(j[0]) and _is_num(j[1]) else None
        out.append({"who": str(d.get("who") or ""), "how": how if how in HOWS else "pull", "hand": hand, "joint": joint})
    return out[:2]


def _clean_places(places):
    """Normalise any places dict (contract or raw) into safe lists."""
    src = places if isinstance(places, dict) else {}
    heads = []
    for i, h in enumerate(src.get("heads") or ()):
        nh = _norm_head(h, i)
        if nh is not None:
            heads.append(nh)
    hands = [c for c in (_norm_circle(x, 0.055, 0.02, 0.16) for x in (src.get("hands") or ())) if c]
    hangs = [c for c in (_norm_circle(x, 0.09, 0.03, 0.28) for x in (src.get("hangs") or ())) if c]
    water = [w for w in (_norm_water(x) for x in (src.get("water") or ())) if w]
    lights = [c for c in (_norm_circle(x, 0.07, 0.015, 0.25) for x in (src.get("lights") or ())) if c]
    floats = [c for c in (_norm_circle(x, 0.05, 0.015, 0.25) for x in (src.get("floats") or ())) if c]
    out = {"heads": heads, "hands": hands, "hangs": hangs, "water": water, "lights": lights, "floats": floats, "does": _clean_does(src.get("does"))}
    for k in ("pic_w", "src_w", "focus", "image"):
        if k in src:
            out[k] = src[k]
    return out


# ------------------------------------------------------------------ engine_free act/fx builders
def _act_head(h, deg=2.6, f=0.35, phase=0.0):
    x, y = h["at"]
    r = h["r"]
    return {
        "k": "turn", "head": [x, y, r], "at": [x, y],
        "pin": [round(x, 4), round(_clamp(y + r * 1.9, 0.0, 1.0), 4)],
        "r": [round(min(0.32, r * 1.75), 4), round(min(0.32, r * 1.75), 4)],
        "core": 0.62, "deg": round(deg, 2), "w": ["swing", round(f, 3), round(phase, 3)],
    }


def _act_nod(h, times, deg=6.0, dur=0.45):
    x, y = h["at"]
    r = h["r"]
    ts = [round(max(0.0, float(t)), 3) for t in times]
    return {
        "k": "turn", "head": [x, y, r], "at": [x, y],
        "pin": [round(x, 4), round(_clamp(y + r * 1.9, 0.0, 1.0), 4)],
        "r": [round(min(0.32, r * 1.75), 4), round(min(0.32, r * 1.75), 4)],
        "core": 0.62, "deg": round(deg, 2), "w": ["beat", ts, round(max(0.15, dur), 3)],
    }


def _act_breathe(h, s=0.025, f=0.28, phase=0.0):
    x, y = h["at"]
    r = h["r"]
    bx = round(x, 4)
    by = round(_clamp(y + r * 2.1, 0.05, 0.96), 4)
    br = round(_clamp(r * 1.4, 0.05, 0.22), 4)
    return {"k": "size", "at": [bx, by], "r": br, "s": round(_clamp(s, 0.0, 0.025), 4), "w": ["swing", round(f, 3), round(phase, 3)]}


def _act_pull(pt, r, dx, dy, w, core=0.55):
    rx, ry = (r[0], r[1]) if isinstance(r, (list, tuple)) else (r, r)
    return {
        "k": "pull", "at": [round(pt[0], 4), round(pt[1], 4)],
        "r": [round(rx, 4), round(ry, 4)], "d": [round(dx, 4), round(dy, 4)],
        "core": core, "w": list(w),
    }


def _act_turn(pt, pin, r, deg, w, core=0.55):
    rx, ry = (r[0], r[1]) if isinstance(r, (list, tuple)) else (r, r)
    return {
        "k": "turn", "at": [round(pt[0], 4), round(pt[1], 4)],
        "pin": [round(pin[0], 4), round(pin[1], 4)],
        "r": [round(rx, 4), round(ry, 4)], "deg": round(deg, 2),
        "core": core, "w": list(w),
    }


def _act_size(pt, r, s, w, core=0.55):
    rx, ry = (r[0], r[1]) if isinstance(r, (list, tuple)) else (r, r)
    return {
        "k": "size", "at": [round(pt[0], 4), round(pt[1], 4)],
        "r": [round(rx, 4), round(ry, 4)], "s": round(s, 4),
        "core": core, "w": list(w),
    }


def _act_wave(pt, r, amp=0.004, f=0.55, length=0.14, direction=1.2, core=0.4):
    rx, ry = (r[0], r[1]) if isinstance(r, (list, tuple)) else (r, r)
    return {
        "k": "wave", "at": [round(pt[0], 4), round(pt[1], 4)],
        "r": [round(rx, 4), round(ry, 4)], "core": core,
        "amp": round(amp, 5), "f": round(f, 3), "len": round(length, 3), "dir": round(direction, 3),
    }


def _act_talk(mouth, a, b, s=0.52):
    x, y, r = mouth
    return {
        "k": "flat", "at": [round(x, 4), round(y, 4)],
        "r": [round(max(0.012, r * 1.35), 4), round(max(0.010, r * 1.0), 4)],
        "core": 0.6, "s": round(s * 0.62, 4), "w": ["talk", round(a, 3), round(b, 3)],
    }


def _fx_glow(at, r, col=COL_GOLD, a=0.45, t0=-9.0, t1=99.0, fin=0.12, fout=0.2, fl=0.18):
    return {
        "k": "glow", "at": [round(at[0], 4), round(at[1], 4)], "r": round(r, 4),
        "col": list(col), "a": round(a, 3), "t0": round(t0, 3), "t1": round(t1, 3),
        "in": round(fin, 3), "out": round(fout, 3), "fl": round(fl, 3),
    }


def _fx_ring(at, r1, ts, col=COL_WHITE, dur=0.65, th=16, r0=0.02, wide=1.0, high=1.0, go=(0.0, 0.0), a=0.9):
    return {
        "k": "ring", "at": [round(at[0], 4), round(at[1], 4)],
        "r0": round(r0, 4), "r1": round(r1, 4),
        "t": [round(float(t), 3) for t in (ts if isinstance(ts, (list, tuple)) else [ts])],
        "dur": round(dur, 3), "th": int(th), "col": list(col),
        "wide": round(wide, 2), "high": round(high, 2), "go": [round(go[0], 3), round(go[1], 3)], "a": round(a, 2),
    }


def _fx_burst(at, t, n=42, direction=-90, spread=140, v=0.36, g=0.55, size=8, col=COL_WHITE, life=0.85, wide=0.05, shape="dot", seed=7):
    return {
        "k": "burst", "at": [round(at[0], 4), round(at[1], 4)], "t": round(t, 3),
        "n": int(n), "dir": direction, "spread": spread, "v": round(v, 3), "g": round(g, 3),
        "size": int(size), "col": list(col), "life": round(life, 3), "wide": round(wide, 3),
        "shape": shape, "seed": int(seed),
    }


def _fx_fall(n=26, size=5, v=-0.03, side=0.0, shape="dot", col=COL_DUST, t0=-9.0, seed=3):
    return {
        "k": "fall", "n": int(n), "size": int(size), "v": round(v, 3),
        "side": round(side, 3), "shape": shape, "col": list(col), "t0": round(t0, 3), "seed": int(seed),
    }


def _fx_rain(n=150, ang=14, a=0.72, stop=None, away=None):
    d = {"k": "rain", "n": int(n), "ang": ang, "a": round(a, 2)}
    if stop is not None:
        d["stop"] = round(stop, 3)
    if away is not None:
        d["away"] = round(away, 3)
    return d


def _fx_bolt(a0, b0, t0, t1, col=COL_WHITE, w=70, th=8):
    return {
        "k": "bolt", "a0": [round(a0[0], 4), round(a0[1], 4)],
        "b0": [round(b0[0], 4), round(b0[1], 4)], "t0": round(t0, 3), "t1": round(t1, 3),
        "col": list(col), "w": int(w), "th": int(th),
    }


def _fx_dark(a=0.25, t0=-9.0, t1=99.0, fin=0.15, fout=0.2, keep=None):
    d = {"k": "dark", "a": round(a, 3), "t0": round(t0, 3), "t1": round(t1, 3), "in": round(fin, 3), "out": round(fout, 3)}
    if keep is not None:
        d["keep"] = [round(keep[0], 4), round(keep[1], 4), round(keep[2], 4)]
    return d


def _fx_shade(t0, t1, a=0.55, wide=1.1):
    return {"k": "shade", "t0": round(t0, 3), "t1": round(t1, 3), "a": round(a, 3), "wide": round(wide, 2)}


def _fx_flash(t, a=0.45, col=COL_WHITE, dur=0.24):
    return {"k": "flash", "t": round(t, 3), "dur": round(dur, 3), "a": round(a, 3), "col": list(col)}


def _fx_lines(t0, t1, at=(0.5, 0.5), n=48, a=0.45):
    return {"k": "lines", "t0": round(t0, 3), "t1": round(t1, 3), "at": [round(at[0], 4), round(at[1], 4)], "n": int(n), "a": round(a, 2)}


def _shot(cam, acts=None, fx=None, hits=None, rumble=None, whip=0, to=None, par=0.055, drift=0.12, hand=0.8, mark_kind=None, mark_at=None, focus_head=None, dir_hint=None):
    """Internal shot draft before timing, camera clamping and law enforcement."""
    return {
        "cam": cam,
        "acts": list(acts or ()),
        "fx": list(fx or ()),
        "hits": list(hits or ()),
        "rumble": list(rumble or ()),
        "whip": int(whip),
        "blink": [],
        "to": to,
        "par": par,
        "drift": drift,
        "hand": hand,
        "_mark_kind": mark_kind,
        "_mark_at": mark_at,
        "_focus_head": focus_head,
        "_dir_hint": dir_hint,
    }


def _cam_key(share, x, y, z, turn=0.0, ease="io"):
    if ease not in EASE_WORDS:
        ease = "io"
    return [round(float(share), 4), round(float(x), 4), round(float(y), 4), round(float(z), 4), round(float(turn), 2), ease]


# ------------------------------------------------------------------ camera & law geometry
def _clamp_cam_key(key, asp, z_max):
    """Clamp a single camera key strictly inside painting bounds and sharpness limit."""
    share, cx, cy, z, turn, ease = key[0], float(key[1]), float(key[2]), float(key[3]), float(key[4]), key[5] if len(key) > 5 else "io"
    h = 1.0 / asp
    z = _clamp(z, Z_MIN, z_max)
    # Reduce turn if zoom cannot contain the rotated frame without exceeding z_max
    for _ in range(16):
        rad = math.radians(turn)
        c, s = abs(math.cos(rad)), abs(math.sin(rad))
        ex = 0.5 / z * c + 0.5 * h / z * s
        ey_h = (0.5 / z * s + 0.5 * h / z * c) / h
        over = max(ex / 0.5, ey_h / 0.5)
        if over <= 1.0 + 1e-6:
            break
        if z * over * 1.002 <= z_max:
            z = min(z_max, z * over * 1.002)
        else:
            turn *= 0.5
            if abs(turn) < 0.05:
                turn = 0.0
    rad = math.radians(turn)
    c, s = abs(math.cos(rad)), abs(math.sin(rad))
    ex = min(0.5, 0.5 / z * c + 0.5 * h / z * s)
    ey_h = min(0.5, (0.5 / z * s + 0.5 * h / z * c) / h)
    cx = _clamp(cx, ex, 1.0 - ex)
    cy = _clamp(cy, ey_h, 1.0 - ey_h)
    return _cam_key(share, cx, cy, z, turn, ease)


def _head_state(cx, cy, z, head, asp):
    """Return ('whole'|'out'|'cut', screen_x, screen_y, screen_r, screen_ry)."""
    hx, hy = head["at"]
    hr = head["r"]
    X = (hx - cx) * z + 0.5
    Y = (hy - cy) * z + 0.5
    r = hr * z
    ry = r * asp
    whole = (
        X - HEAD_SIDE_PAD * r >= -1e-4
        and X + HEAD_SIDE_PAD * r <= 1.0001
        and Y - HEAD_TOP_PAD * ry >= -1e-4
        and Y + HEAD_BOT_PAD * ry <= 1.0001
    )
    out = (
        X + HEAD_OUT_SIDE_PAD * r <= 1e-4
        or X - HEAD_OUT_SIDE_PAD * r >= 0.9999
        or Y + HEAD_OUT_TOP_PAD * ry <= 1e-4
        or Y - HEAD_OUT_BOT_PAD * ry >= 0.9999
    )
    if whole:
        return "whole", X, Y, r, ry
    if out:
        return "out", X, Y, r, ry
    return "cut", X, Y, r, ry


def _cut_heads_count(key, heads, asp):
    """Count heads cut by the frame edge (ignoring heads already clipped at the painting border)."""
    cx, cy, z = key[1], key[2], key[3]
    bad = 0
    for h in heads:
        if _head_state(0.5, 0.5, 1.0, h, asp)[0] == "cut":
            continue
        if _head_state(cx, cy, z, h, asp)[0] == "cut":
            bad += 1
    return bad


def _child_adult_violation(key, heads, asp):
    """Law 10: a child head and a grown-up head never framed tightly together."""
    cx, cy, z = key[1], key[2], key[3]
    if z <= 1.25:
        return False
    seen = []
    for h in heads:
        st, X, Y, r, ry = _head_state(cx, cy, z, h, asp)
        if st != "out":
            seen.append((h.get("child", False), X, Y, r, ry))
    for i in range(len(seen)):
        for j in range(i + 1, len(seen)):
            c1, x1, y1, r1, ry1 = seen[i]
            c2, x2, y2, r2, ry2 = seen[j]
            if c1 != c2:
                dist = math.hypot(x1 - x2, (y1 - y2) / max(0.05, asp))
                if dist < 2.2 * (r1 + r2):
                    return True
    return False


def _differs(prev_key, cand_key):
    """Law 1: two neighbouring shots differ by >= 1.35x size OR >= 0.25 width centre."""
    if prev_key is None:
        return True
    z1, z2 = max(1e-4, float(prev_key[3])), max(1e-4, float(cand_key[3]))
    if max(z1 / z2, z2 / z1) >= SIZE_DIFF_MIN - 1e-4:
        return True
    if math.hypot(float(prev_key[1]) - float(cand_key[1]), float(prev_key[2]) - float(cand_key[2])) >= CENTER_DIFF_MIN - 1e-4:
        return True
    return False


def cam_direction(cam):
    """Coarse direction of a shot's camera path: in, out, left, right, up, down, or hold."""
    if not cam:
        return "hold"
    a, b = cam[0], cam[-1]
    dx = float(b[1]) - float(a[1])
    dy = float(b[2]) - float(a[2])
    dz = float(b[3]) / max(1e-4, float(a[3]))
    if abs(dx) >= 0.08 or abs(dy) >= 0.08:
        if abs(dx) >= abs(dy):
            return "right" if dx > 0 else "left"
        return "down" if dy > 0 else "up"
    if dz >= 1.04:
        return "in"
    if dz <= 1.0 / 1.04:
        return "out"
    return "hold"


def _opposite_cam(cam):
    """Reverse key order or pan direction while preserving shares and ease words."""
    if len(cam) < 2:
        return cam
    vals = [(k[1], k[2], k[3], k[4]) for k in reversed(cam)]
    return [_cam_key(cam[i][0], vals[i][0], vals[i][1], vals[i][2], vals[i][3], cam[i][5]) for i in range(len(cam))]


def _shift_cam_dir(cam, want_dir, asp, z_max):
    """Adjust camera keys gently to achieve a non-repeating direction."""
    a, b = list(cam[0]), list(cam[-1])
    cx, cy, z = (a[1] + b[1]) / 2.0, (a[2] + b[2]) / 2.0, max(a[3], b[3])
    if want_dir == "in":
        z0 = _clamp(min(a[3], b[3]), Z_MIN, z_max / 1.12)
        z1 = _clamp(z0 * 1.15, Z_MIN, z_max)
        a[3], b[3] = z0, z1
    elif want_dir == "out":
        z1 = _clamp(min(a[3], b[3]), Z_MIN, z_max / 1.12)
        z0 = _clamp(z1 * 1.15, Z_MIN, z_max)
        a[3], b[3] = z0, z1
    elif want_dir in ("left", "right"):
        zz = _clamp(max(z, 1.32), Z_MIN, z_max)
        s = -0.10 if want_dir == "left" else 0.10
        a[1], b[1], a[3], b[3] = cx - s, cx + s, zz, zz
    elif want_dir in ("up", "down"):
        zz = _clamp(max(z, 1.32), Z_MIN, z_max)
        s = -0.10 if want_dir == "up" else 0.10
        a[2], b[2], a[3], b[3] = cy - s, cy + s, zz, zz
    else:
        return cam
    out = [_clamp_cam_key(a, asp, z_max)]
    for k in cam[1:-1]:
        out.append(_clamp_cam_key(k, asp, z_max))
    out.append(_clamp_cam_key(b, asp, z_max))
    return out


# What the ten scenes of 1 January 2027 showed beside film one: near shots stood too far off, a shot about one person showed another,
# a gold ring and a blow lay on quiet words, and whoever spoke was not looked at.
NEAR_HEAD, NEAR_MAX, DETAIL_MORE = 0.26, 2.9, 1.3      # half the height of the head a near shot is about (film one's middle); the nearest it goes for it; a detail comes so much nearer


def _headless(k, heads, asp):
    """How many people stand in this view without their head: it is just above the edge, their body below it."""
    n = 0
    for h in heads:
        st, X, Y, r, ry = _head_state(k[1], k[2], k[3], h, asp)
        n += st == "out" and Y < 0 and Y > -2.4 * ry and -0.3 * r < X < 1 + 0.3 * r
    return n


def _nearer(cam, focus, asp, z_max):
    """A near shot comes as near as film one's: by the size of its own head, not by one number for a giant and a child."""
    top = max(float(k[3]) for k in cam)
    if top < 1.35:
        return cam
    want = _clamp(NEAR_HEAD / max(0.01, focus["r"] * asp), top, NEAR_MAX) if focus else top * DETAIL_MORE
    m = min(want, z_max) / top
    return [[*k[:3], round(k[3] * m, 4) if k[3] >= 1.35 else k[3], *k[4:]] for k in cam] if m > 1.0 else cam


def _speaker(heads, t0, t1):
    """Who speaks longest in this time, or nobody."""
    best = max(heads, key=lambda h: sum(max(0.0, min(t1, b) - max(t0, a)) for a, b in h.get("speaks") or ()), default=None)
    return best if best and sum(max(0.0, min(t1, b) - max(t0, a)) for a, b in best.get("speaks") or ()) > 0.15 else None


def _told(heads, t0, t1):
    """Whom the words are about at this time (the reader's "about"), or nobody."""
    best = max(heads, key=lambda h: sum(max(0.0, min(t1, b) - max(t0, a)) for a, b in h.get("told") or ()), default=None)
    return best if best and sum(max(0.0, min(t1, b) - max(t0, a)) for a, b in best.get("told") or ()) > 0.35 else None


def _safe_key(target, heads, asp, z_max, prev_end=None, need_diff=False, focus_head=None):
    """Find a valid camera key nearest target that avoids cutting heads and obeys Law 1/2/3/10."""
    base = _clamp_cam_key(target, asp, z_max)
    ok_diff = (lambda k: _differs(prev_end, k)) if (need_diff and prev_end is not None) else (lambda k: True)

    near = base[3] >= 1.35 and focus_head is not None
    lost = lambda k: 1 if near and _head_state(k[1], k[2], k[3], focus_head, asp)[0] != "whole" and _head_state(0.5, 0.5, 1.0, focus_head, asp)[0] == "whole" else 0
    if _cut_heads_count(base, heads, asp) == 0 and not lost(base) and not _headless(base, heads, asp) and not _child_adult_violation(base, heads, asp) and ok_diff(base):
        return base

    # Candidate zooms: target first, then wide, then spaced levels up to z_max
    z_cands = [base[3], Z_MIN]
    for zt in (base[3] * 0.88, base[3] * 1.14, base[3] * 0.76, base[3] * 1.3, 1.05, 1.36, 1.48, 1.62, 1.75, z_max):
        zt = _clamp(zt, Z_MIN, z_max)
        if all(abs(zt - old) > 0.03 for old in z_cands):
            z_cands.append(zt)
    # Candidate centres: target, focus head, painting center, 5x5 grid
    c_cands = [(base[1], base[2])]
    if focus_head is not None:
        c_cands.append((focus_head["at"][0], focus_head["at"][1]))
    c_cands += [(base[1] + dx, base[2] + dy) for dx in (-0.1, -0.05, 0.0, 0.05, 0.1) for dy in (-0.1, -0.05, 0.0, 0.05, 0.1)]
    c_cands.append((0.5, 0.5))
    for gx in (0.18, 0.34, 0.5, 0.66, 0.82):
        for gy in (0.2, 0.38, 0.5, 0.66, 0.8):
            c_cands.append((gx, gy))

    best = None
    for z in z_cands:
        for cx, cy in c_cands:
            k = _clamp_cam_key([base[0], cx, cy, z, base[4], base[5]], asp, z_max)
            cuts = _cut_heads_count(k, heads, asp)
            child_bad = 1 if _child_adult_violation(k, heads, asp) else 0
            diff_bad = 0 if ok_diff(k) else 1
            dist = (1.0 if near or base[3] < 1.35 else 2.5) * math.hypot(k[1] - base[1], k[2] - base[2]) + 0.6 * abs(k[3] - base[3])      # a detail steps back rather than aside: beside it lies nothing
            score = (lost(k), cuts + _headless(k, heads, asp), child_bad, diff_bad, dist)
            if best is None or score < best[0]:
                best = (score, k)
            if score[:4] == (0, 0, 0, 0) and dist < 0.08:
                return k
    return best[1] if best is not None else _clamp_cam_key([base[0], 0.5, 0.5, Z_MIN, 0.0, base[5]], asp, z_max)


# ------------------------------------------------------------------ Law 4: Jacobian fold guard
def _act_jacobian_min(act, asp):
    """Conservative minimum Jacobian determinant of one engine_free act over its support."""
    k = act.get("k")
    if k not in ("pull", "turn", "size", "flat", "wave"):
        return 1.0
    r = act.get("r", 0.08)
    rx, ry = (float(r[0]), float(r[1])) if isinstance(r, (list, tuple)) else (float(r), float(r))
    rx = max(0.01, rx)
    ry = max(0.01, ry)
    core = _clamp(act.get("core", 0.55), 0.0, 0.92)
    band = max(0.05, 1.0 - core)
    slope_max = 1.5 / band  # max |dw/dq| for smoothstep(1 - (q - core) / (1 - core))

    if k == "pull":
        dx, dy = float(act["d"][0]), float(act["d"][1]) / asp      # heights are shares of the height: in widths they are so much less
        gx = slope_max * abs(dx) / rx
        gy = slope_max * abs(dy) / ry
        return 1.0 - (gx + gy)
    if k == "turn":
        rad = math.radians(abs(float(act.get("deg", 0.0))))
        px, py = float(act.get("pin", act["at"])[0]), float(act.get("pin", act["at"])[1]) / asp
        ax, ay = float(act["at"][0]), float(act["at"][1]) / asp
        lever = math.hypot(ax - px, ay - py) + max(rx, ry)
        shear = slope_max * rad * lever / max(0.01, min(rx, ry))
        return 1.0 - shear * 0.55
    if k == "size":
        s = float(act.get("s", 0.0))
        if s >= 0:
            inv_z = 1.0 / (1.0 + s)
            return max(0.0, inv_z * inv_z - abs(s) * slope_max * 0.12)
        z = max(0.1, 1.0 + s)
        return max(0.0, 1.0 / (z * z) - abs(s) * slope_max * 0.35)
    if k == "flat":
        # Mouth/blink flattening is intentionally compressed along y only inside a tiny oval.
        s = abs(float(act.get("s", 0.0)))
        if act.get("w") and act["w"][0] == "talk":
            return 1.0 if s <= 0.45 else max(0.0, 1.0 - s * 0.5)
        return max(0.0, 1.0 - s * slope_max * 0.15)
    if k == "wave":
        amp = abs(float(act.get("amp", 0.0)))
        lam = max(0.02, float(act.get("len", 0.12)))
        k_wave = 2.0 * math.pi / lam
        return 1.0 - amp * (k_wave + slope_max / max(0.02, min(rx, ry)))      # held to this for its look: it slides across its own way and cannot fold
    return 1.0


def _scale_act(act, share):
    a = copy.deepcopy(act)
    k = a.get("k")
    if k == "pull":
        a["d"] = [round(a["d"][0] * share, 5), round(a["d"][1] * share, 5)]
    elif k == "turn":
        a["deg"] = round(a["deg"] * share, 2)
    elif k == "size":
        a["s"] = round(a["s"] * share, 4)
    elif k == "flat":
        a["s"] = round(a["s"] * share, 4)
    elif k == "wave":
        a["amp"] = round(a["amp"] * share, 5)
    return a


LEAN_MOST = .06      # the head beside is pressed by no more than this, measured over its own size


def _spared(act, heads, asp):
    """An act of one head ends before the next head: it reaches less far, and where that is not enough it is smaller. Else the neighbour's round head is pressed flat (1 Jan 2027: two who sat close)."""
    own = act.get("head")
    if not own or act.get("k") not in ("pull", "turn", "size") or not act.get("at"):
        return act
    a = copy.deepcopy(act)
    r = a.get("r", .08)
    rx, ry = (float(r[0]), float(r[1])) if isinstance(r, (list, tuple)) else (float(r), float(r))
    x, y = float(a["at"][0]), float(a["at"][1]) / asp
    core = float(a.get("core", .55))
    pin = a.get("pin", a["at"])
    rim = lambda h, k: [(h[0] + k * h[2] * math.cos(t * math.pi / 12), h[1] / asp + k * h[2] * math.sin(t * math.pi / 12)) for t in range(24)]
    far = lambda P: [math.hypot((p - x) / rx, (q - y) / ry) for p, q in P]
    beside = [(h["at"][0], h["at"][1], h["r"]) for h in heads or () if math.hypot(h["at"][0] - own[0], (h["at"][1] - own[1]) / asp) >= .5 * max(h["r"], own[2])]
    q = min([min(far(rim(o, 1.05))) for o in beside] or [1.0])
    if q >= 1:
        return act
    whole = max(far(rim(own, 1.0)))      # its own head stays in the middle that moves stiffly, or it would be pressed itself
    f = min(1.0, max(q, whole / .8))
    rx, ry, core = rx * f, ry * f, max(core, min(.8, whole / f))
    share = 1.0
    for o in beside:
        out = []
        for (p, v), d in zip(rim(o, 1.0), far(rim(o, 1.0))):
            e = _clamp((d - core) / (1 - core), 0.0, 1.0)
            go = math.hypot(a["d"][0], a["d"][1] / asp) if a["k"] == "pull" else abs(a.get("s", 0)) * math.hypot(p - x, v - y) if a["k"] == "size" else math.radians(abs(a["deg"])) * math.hypot(p - pin[0], v - pin[1] / asp)
            out.append(go * (1 - e * e * (3 - 2 * e)))
        lean = (max(out) - min(out)) / (2 * o[2])
        share = min(share, LEAN_MOST / lean) if lean > LEAN_MOST else share
    a["r"] = [round(rx, 4), round(ry, 4)] if isinstance(r, (list, tuple)) else round(rx, 4)
    a["core"] = round(core, 3)
    return _scale_act(a, share) if share < 1 else a


def _guard_acts(acts, asp, dur, heads):
    """Enforce Law 4 (fold >= 0.45, drop < 1/3) and Law 6 (no mouth without speak)."""
    out = []
    for raw in acts:
        a = _spared(raw, heads, asp)
        a = copy.deepcopy(a)
        w = a.get("w")
        if isinstance(w, list) and w and w[0] == "go":
            t0, t1 = _clamp(w[1], 0.0, max(0.0, dur - 0.05)), _clamp(w[2], 0.05, max(0.1, dur))
            if t1 <= t0 + 0.04:
                t1 = min(dur, t0 + 0.25)
            w[1], w[2] = round(t0, 3), round(t1, 3)
        elif isinstance(w, list) and w and w[0] == "pop":
            w[1] = round(_clamp(w[1], 0.0, max(0.0, dur - 0.05)), 3)
            w[2] = round(_clamp(w[2], 0.08, max(0.12, dur)), 3)
        elif isinstance(w, list) and w and w[0] == "beat":
            ts = [round(_clamp(t, 0.0, max(0.0, dur - 0.05)), 3) for t in (w[1] or [])]
            if not ts:
                continue
            w[1] = ts
            w[2] = round(_clamp(w[2], 0.12, max(0.15, dur)), 3)
        elif isinstance(w, list) and w and w[0] == "shake":
            w[1] = round(_clamp(w[1], 0.0, max(0.0, dur - 0.05)), 3)
            w[2] = round(_clamp(w[2], w[1] + 0.08, max(0.12, dur)), 3)

        if _act_jacobian_min(a, asp) >= FOLD_MIN:
            out.append(a)
            continue
        # Shrink until Jacobian >= FOLD_MIN; drop if below ACT_MIN_SHARE
        kept = None
        lo, hi = ACT_MIN_SHARE, 1.0
        if _act_jacobian_min(_scale_act(a, lo), asp) >= FOLD_MIN:
            for _ in range(10):
                mid = 0.5 * (lo + hi)
                if _act_jacobian_min(_scale_act(a, mid), asp) >= FOLD_MIN:
                    kept = _scale_act(a, mid)
                    lo = mid
                else:
                    hi = mid
        if kept is not None:
            out.append(kept)
    return out


STRETCH_MOST = 2.5      # a place is never drawn out to more than so many times its own size: more, and a flat patch stands beside the limb


def _stretch(acts, asp):
    """(how far the picture is drawn out where it is worst, how near it is to folding) with all these acts at their full: our movement bends the one painting and cuts nothing out of it, so no hole opens, and this measures that none is smeared over."""
    import numpy as np
    n = 96
    gy, gx = np.mgrid[0:int(n / asp), 0:n].astype(np.float64) / n + 0.5 / n
    X, Y = gx.copy(), gy.copy()
    for a in acts:
        if a.get("k") not in ("pull", "turn", "size") or (a.get("w") or ["on"])[0] not in ("go", "on"):
            continue
        r = a["r"]
        rx, ry = (r[0], r[1]) if isinstance(r, (list, tuple)) else (r, r)
        x, y, core = a["at"][0], a["at"][1] / asp, a.get("core", 0.55)
        q = np.clip((np.sqrt(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2) - core) / (1 - core), 0, 1)
        w = 1 - q * q * (3 - 2 * q)
        if a["k"] == "pull":
            X, Y = X - a["d"][0] * w, Y - a["d"][1] / asp * w
        elif a["k"] == "turn":
            an, px, py = -math.radians(a["deg"]) * w, a["pin"][0], a["pin"][1] / asp
            dx, dy = X - px, Y - py
            X, Y = px + dx * np.cos(an) - dy * np.sin(an), py + dx * np.sin(an) + dy * np.cos(an)
        else:
            z = 1 + a["s"] * w
            X, Y = x + (X - x) / z, y + (Y - y) / z
    (xy, xx), (yy, yx) = np.gradient(X, 1 / n), np.gradient(Y, 1 / n)
    det = xx * yy - xy * yx
    e = xx ** 2 + xy ** 2 + yx ** 2 + yy ** 2
    small = np.sqrt(np.maximum(1e-9, (e - np.sqrt(np.maximum(0.0, e * e - 4 * det * det))) / 2))
    return float(1 / small.min()), float(det.min())


def _unstretched(acts, asp):
    """A limb moves less far where its way would smear or fold what lies round it."""
    for _ in range(8):
        far, fold = _stretch(acts, asp)
        if far <= STRETCH_MOST and fold >= 0.3:
            break
        acts = [_scale_act(a, 0.82) if (a.get("w") or [""])[0] == "go" else a for a in acts]
    return acts


# ------------------------------------------------------------------ place selectors
LEAP, STARTS = 0.013, {"back": 4.2, "snap": 7.0, "out": 3.0, "in": 3.0, "io": 1.5, "lin": 1.0}      # a body that fills the view goes at most so much of it from one picture to the next; how fast each ease is at its fastest


def _paced(acts, z, dur):
    """A great body near the camera gathers itself: thrown from one picture to the next it is a jump, not a deed (a giant who filled the phone, 1 Jan 2027). A small one may be as quick as it likes."""
    out = []
    for a in acts:
        r, w = a.get("r"), a.get("w")
        wide = max(r) if isinstance(r, (list, tuple)) else r
        if a.get("k") == "pull" and isinstance(w, list) and w and w[0] == "go" and wide and 2 * wide * z > 0.7:
            far, T = math.hypot(*a["d"]) * z, max(0.05, w[2] - w[1])
            need = far * STARTS.get(w[3] if len(w) > 3 else "io", 1.5) / (LEAP * FPS)
            if need > T:
                end = min(max(w[2], dur - 0.05), w[1] + need)
                share = min(1.0, (end - w[1]) / need)
                a = {**a, "w": [w[0], w[1], round(end, 3), *w[3:]], "d": [round(v * share, 5) for v in a["d"]]}
        out.append(a)
    return out


def _head_at(heads, i=0):
    if not heads:
        return None
    return heads[i % len(heads)]


def _wide_cam(z0=1.0, z1=1.08, x0=0.5, y0=0.5, x1=0.5, y1=0.5, turn=0.0, ease="io"):
    return [_cam_key(0.0, x0, y0, z0, 0.0, "io"), _cam_key(1.0, x1, y1, z1, turn, ease)]


def _near_cam(pt, z0=1.45, z1=1.75, turn=0.0, ease="io"):
    x, y = pt[0], pt[1]
    return [_cam_key(0.0, x, y, z0, 0.0, "io"), _cam_key(1.0, x, y, z1, turn, ease)]


def _pullback_cam(pt, z0=1.72, z1=1.04, turn=0.0, ease="out"):
    x, y = pt[0], pt[1]
    return [_cam_key(0.0, x, y, z0, turn, "io"), _cam_key(1.0, 0.5, 0.5, z1, 0.0, ease)]


def _pan_cam(p0, p1, z=1.48, turn=0.0, ease="io"):
    return [_cam_key(0.0, p0[0], p0[1], z, turn, "io"), _cam_key(1.0, p1[0], p1[1], z, -turn * 0.5, ease)]


def _focus_pt(places, fallback=(0.5, 0.5)):
    if places.get("focus"):
        return places["focus"]
    if places["heads"]:
        return places["heads"][0]["at"]
    if places["lights"]:
        return places["lights"][0][:2]
    if places["hands"]:
        return places["hands"][0][:2]
    if places["hangs"]:
        return places["hangs"][0][:2]
    return list(fallback)


def _detail_pt(places, idx=0):
    cands = []
    for key in ("hands", "lights", "hangs"):
        for item in places[key]:
            cands.append(item[:2])
    if places["water"]:
        cands.append(places["water"][0][:2])
    if cands:
        return cands[idx % len(cands)]
    if places["heads"]:
        h = places["heads"][0]
        return [h["at"][0], _clamp(h["at"][1] + h["r"] * 1.4, 0.08, 0.92)]
    return [0.62, 0.58]


def _living_acts(places, r, include_heads=True):
    """Subtle continuous motion drawn only from real painted places (never ground/walls)."""
    out = []
    if include_heads:
        for i, h in enumerate(places["heads"][:4]):
            if i == 0:      # no head rocks to and fro by itself: it moves for a reason (_reasons) or stays
                out.append(_act_breathe(h, s=0.022, f=0.26, phase=r.random() * 3.0))
    for i, hg in enumerate(places["hangs"][:2]):
        out.append(_act_wave(hg[:2], [hg[2], hg[2] * 1.3], amp=0.0065, f=0.62 + 0.08 * i, length=0.14, direction=1.25))
    for w in places["water"][:1]:
        out.append({**_act_wave(w[:2], w[2:4], amp=0.004, f=0.52, length=0.11, direction=0.0, core=0.68), "water": 1})
        out.append({**_act_wave(w[:2], w[2:4], amp=0.005, f=0.95, length=0.05, direction=1.5708, core=0.68), "water": 1})      # the path of light runs
    for i, b in enumerate(places.get("floats") or ()):
        x, y, rr = b
        out.append({"k": "turn", "at": [x, y], "pin": [x, round(min(0.99, y + rr), 4)], "r": [round(rr * 1.9, 4), round(rr * 1.9, 4)], "core": 0.6, "deg": 5.0, "w": ["swing", 0.42, i * 1.3]})
        out.append(_act_pull([x, y], rr * 1.9, 0.0, rr * 0.16, ["swing", 0.3, 0.8 + i]))
    return out


def _place_lights(places, col=COL_WARM, a=0.32, fl=0.35):
    return [_fx_glow(l[:2], max(0.04, l[2]), col=col, a=a, fl=fl) for l in places["lights"][:2]]


CALM_MIN_S = 1.15      # a calm scene is not chopped: its shots stand so long at least


END_S = 0.1            # a clip is drawn two pictures longer than it is shown (ownmove.MORE_S), and a cut is rounded to a picture: so much its last shot needs beyond the least
HOLD_S = (3.0, 4.0)    # so long one picture stands at a reveal and right after the greatest line


def _starts(words):
    """[(second a word begins, how good a cut before it is)]: a sentence's end, a comma and a silence are better than the middle of a phrase."""
    num = lambda w, *names: next((float(w[k]) for k in names if _is_num(w.get(k))), None)
    W = sorted((num(w, "s", "t", "start"), num(w, "e", "end"), str(w.get("w") or w.get("word") or "").rstrip("\"')")) for w in words or () if isinstance(w, dict) and num(w, "s", "t", "start") is not None)
    return [(b[0], (1.2 if a[2].endswith((".", "!", "?")) else 0.7 if a[2].endswith((",", ";", ":")) else 0.0) + min(0.5, max(0.0, b[0] - a[1]) if a[1] is not None else 0.0)) for a, b in zip(W, W[1:])]


def _beats(heads, lands, turns, named, starts, secs):
    """The seconds at which the words have a second thing to show: the deed falls, another one speaks, they turn to somebody else, a thing is named. The deed comes first."""
    out, who = [], None
    for a, _b, w in sorted((float(a), float(b), h["who"]) for h in heads for a, b in h.get("speaks") or () if min(float(b), secs) - a > 0.15):
        if w != who:
            out.append(a)
        who = w
    near = lambda t: min((s for s, _g in starts if abs(s - t) <= 0.3), key=lambda s: abs(s - t), default=t)      # the reader's seconds are not as exact as the words'
    return ([float(lands)] if lands is not None else []) + sorted(near(t) for t in [*out, *turns, *named] if t is not None)


def _timing_plan(secs, beats=(), lands=None, starts=(), quiet=False, fewest=1, most=4, cap=SHOT_MAX_S, reveal=False, seed="", calls=()):
    """(the seconds of each shot, which of them holds the landing). A cut falls one picture before the word that brings a second thing (_beats); a shot with one thing stays whole up to `cap`, and a longer one is parted unevenly where the voice pauses."""
    secs = max(0.1, float(secs))
    least = math.ceil(CALM_MIN_S * FPS) / FPS      # no cut of ours makes a shorter shot: where the word lies nearer, the shot stays whole
    end = secs - END_S
    cuts = []
    need = lambda C: sum(max(1, math.ceil((b - a) / cap - 1e-6)) for a, b in zip([0.0, *C], [*C, secs]))
    before = lambda t: _snap_t(max(0.0, t - 1.0 / FPS))
    if secs >= 2.0 * SHOT_MIN_S:
        if reveal:      # the picture that is revealed stands: nothing cuts it but the word it comes on, and only where it then stands long enough
            beats = [t for t in beats[:1] if t == lands and HOLD_S[0] <= secs - t <= cap]
            if not beats and secs > cap:
                beats = [t for t in [_parted(0.0, secs, secs - sum(HOLD_S) / 2, secs - HOLD_S[1], secs - HOLD_S[0], starts, calls)] if t is not None]
        room = min(most - 1, 1 if secs <= cap + 1e-6 else 2 if secs <= 1.5 * cap else 3)
        for t in map(before, beats):
            if len(cuts) < room and all(abs(t - c) >= least - 1e-6 for c in (0.0, end, *cuts)) and t < end and need(sorted([*cuts, t])) <= most and outside(t, calls) == t:
                cuts = sorted([*cuts, t])
        for _ in range(8):
            ends = [0.0, *cuts, secs]
            long, i = max((b - a, -n) for n, (a, b) in enumerate(zip(ends, ends[1:])))
            if long <= cap + 1.0 / FPS and len(cuts) + 1 >= fewest or long < 2.0 * least + END_S:
                break
            a, b = ends[-i], ends[-i + 1]
            share = 0.38 if _seed_int(f"{seed}{len(cuts)}") % 2 else 0.62      # never two equal halves
            for top in (cap, max(cap, SHOT_MAX_S), long):      # where somebody calls all that time the cut waits for the end of the call or comes before it: a shot on the phone then stands as long as a wide one may
                t = _parted(a, b, a + share * long, max(a + least, b - top if long <= 2 * top else 0.0), min(min(b, end) - least, a + top), starts, calls)
                if t is not None:
                    break
            if t is None or calls and len(cuts) + 1 >= most:
                break
            cuts = sorted([*cuts, t])
    ends = [0.0, *cuts, secs]
    at = None if lands is None else max(i for i, c in enumerate(ends[:-1]) if c <= _snap_t(_clamp(lands, 0.0, max(0.0, secs - 0.05))) + 1e-6)
    return [round(b - a, 4) for a, b in zip(ends, ends[1:])], at


def outside(t, calls, lo=-math.inf, hi=math.inf):
    """Second t, or where it lies inside a call the nearer end of that call between lo and hi; None = there is no such place. Nobody is cut off while he calls."""
    inside = lambda x: any(p + 1e-3 < x < q - 1e-3 for p, q in calls)
    if not inside(t):
        return t
    ends = [x for p, q in calls for x in (math.floor(p * FPS + 1e-3) / FPS, math.ceil(q * FPS - 1e-3) / FPS) if lo - 1e-6 <= x <= hi + 1e-6 and not inside(x)]
    return min(ends, key=lambda x: abs(x - t), default=None)


def _parted(a, b, want, lo, hi, starts, calls=()):
    """Where a stretch is parted: before the word nearest to `want` that follows a pause, else before any word, else just there."""
    ok = [(abs(t - want) - good, t) for t, good in starts if lo - 1e-6 <= t - 1.0 / FPS <= hi + 1e-6 and outside(t - 1.0 / FPS, calls) == t - 1.0 / FPS]
    return outside(_snap_t(_clamp(min(ok)[1] - 1.0 / FPS if ok else want, lo, hi)), calls, lo, hi)


# ------------------------------------------------------------------ 29 distilled recipes
# Every recipe: recipe(places, secs, lands, seed, tall, variant=None) -> list[dict]
def _v(seed, variant):
    if variant is not None:
        return int(variant) % 2
    return _rng(seed, "var").randint(0, 1)


def _r_arrival(places, secs, lands, seed, tall, variant=None):
    """Wide world, low-to-high reveal of the mighty one, detail of hand/light."""
    p = _clean_places(places)
    r = _rng(seed, "arrival")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    fp = _focus_pt(p, (0.5, 0.35))
    dt = _detail_pt(p, 0)
    base_acts = _living_acts(p, r)
    lfx = _place_lights(p, COL_GOLD, 0.36, 0.35)
    t_hit = 0.08 if lands is None else 0.08
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.12, 0.5, 0.54, fp[0], 0.48), base_acts, [_fx_shade(0.0, secs * 0.5, 0.45)] + lfx, rumble=[[0.0, 1.2, 0.03]], drift=0.22, dir_hint="in"),
            _shot(_near_cam(fp, 1.72, 1.48, -2.0 if not tall else 0.0, "out"), ([_act_nod(h0, [0.25], 5.0, 0.55)] if h0 else []) + base_acts, [_fx_glow(fp, 0.14, COL_GOLD, 0.45, fl=0.4), _fx_fall(22, 5, -0.04, col=COL_DUST, seed=r.randint(1, 99))], hits=[[t_hit, 0.32]], whip=45 if not tall else 0, mark_kind="step", mark_at=t_hit, focus_head=h0, dir_hint="out"),
            _shot(_near_cam(dt, 1.45, 1.78, 1.5), base_acts, [_fx_ring(dt, 0.32, [t_hit], col=COL_GOLD, dur=0.7, th=12), _fx_fall(18, 5, -0.03, col=COL_DUST, seed=11)], drift=0.14, dir_hint="in"),
        ]
    h1 = p["heads"][1] if len(p["heads"]) > 1 else None      # whoever waits is seen first: the mighty one is not given away before its word
    return [
        _shot(_near_cam(h1["at"], 1.62, 1.46, 1.0) if h1 else _pan_cam([0.28, 0.65] if tall else [0.5, 0.72], [0.5, 0.36], 1.38, 1.0), base_acts, [_fx_fall(24, 5, 0.08, col=COL_ASH, seed=9)] + lfx, rumble=[[0.0, 1.0, 0.04]], focus_head=h1, dir_hint="up"),
        _shot(_wide_cam(1.0, 1.14, 0.5, 0.5, 0.5, 0.46), base_acts, [_fx_lines(0.05, 0.55, at=fp, a=0.35), _fx_glow(fp, 0.18, COL_WHITE, 0.32)], hits=[[t_hit, 0.28]], mark_kind="step", mark_at=t_hit, dir_hint="in"),
        _shot(_near_cam(fp, 1.52, 1.76, 1.5), ([_act_head(h0, 3.0, 0.4)] if h0 else []) + base_acts, [_fx_glow(fp, 0.12, COL_GOLD, 0.42, fl=0.35)], focus_head=h0, dir_hint="in"),
    ]


def _r_towering(places, secs, lands, seed, tall, variant=None):
    """Low wide scale shot, steep rise to the towering head, small witness."""
    p = _clean_places(places)
    r = _rng(seed, "towering")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    h1 = _head_at(p["heads"], 1) if len(p["heads"]) > 1 else None
    top = h0["at"] if h0 else [0.5, 0.26]
    low = h1["at"] if h1 else [0.5, 0.72]
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.1, 0.5, 0.56, 0.5, 0.48), acts, [_fx_dark(0.22, keep=top + [0.22]), _fx_fall(20, 5, 0.05, col=COL_ASH)], rumble=[[0.0, 1.1, 0.03]], dir_hint="up"),
            _shot(_pan_cam([low[0], min(0.76, low[1])], [top[0], max(0.22, top[1])], 1.48, -1.5), acts, [_fx_glow(top, 0.18, COL_WHITE, 0.26)] + _place_lights(p, COL_WARM, 0.28), mark_kind="step", mark_at=0.1, focus_head=h0, dir_hint="up"),
            _shot(_near_cam(low, 1.42, 1.72, 1.0), ([_act_nod(h1, [0.3], -6.0, 0.5)] if h1 else []) + acts, [_fx_dark(0.26, keep=low + [0.16])], focus_head=h1, dir_hint="in"),
        ]
    return [
        _shot(_near_cam(low, 1.65, 1.42), acts, [_fx_shade(0.0, 1.4, 0.52)], focus_head=h1, dir_hint="out"),
        _shot(_wide_cam(1.02, 1.1, 0.5, 0.5, top[0], 0.44), acts, [_fx_glow(top, 0.22, COL_GOLD, 0.34), _fx_ring(top, 0.45, [0.12], col=COL_WHITE, th=10, dur=0.7)], hits=[[0.12, 0.25]], mark_kind="step", mark_at=0.12, dir_hint="in"),
        _shot(_near_cam(top, 1.5, 1.78, -2.0), acts, [_fx_fall(18, 5, -0.04, col=COL_DUST)], focus_head=h0, dir_hint="in"),
    ]


def _r_shock(places, secs, lands, seed, tall, variant=None):
    """Snap zoom to face, hard wide reaction with lines, trembling hold."""
    p = _clean_places(places)
    r = _rng(seed, "shock")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    fp = _focus_pt(p, (0.5, 0.42))
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.06, 0.5, 0.5, fp[0], fp[1]), acts, _place_lights(p, COL_WHITE, 0.28) + [_fx_fall(16, 4, -0.02, col=COL_DUST)], dir_hint="in"),
            _shot([_cam_key(0.0, fp[0], fp[1], 1.42, 0.0, "io"), _cam_key(0.28, fp[0], fp[1], 1.76, -2.0, "snap"), _cam_key(1.0, fp[0], fp[1], 1.72, 0.0, "out")], ([_act_nod(h0, [0.08], -7.0, 0.32)] if h0 else []) + acts, [_fx_flash(0.0, 0.48, COL_WHITE, 0.22), _fx_lines(0.0, 0.55, at=fp, a=0.45)], hits=[[0.0, 0.35]], whip=55, mark_kind="blow", mark_at=0.0, focus_head=h0, dir_hint="in"),
            _shot(_pullback_cam(fp, 1.46, 1.04, 1.5, "out"), acts, [_fx_dark(0.24, keep=fp + [0.18])], rumble=[[0.0, 0.7, 0.03]], dir_hint="out"),
        ]
    return [
        _shot(_near_cam(fp, 1.45, 1.74, 1.0, "snap"), acts, [_fx_lines(0.0, 0.45, at=fp, a=0.42), _fx_flash(0.04, 0.42, COL_WHITE)], hits=[[0.04, 0.32]], mark_kind="blow", mark_at=0.04, focus_head=h0, dir_hint="in"),
        _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, 0.5, 0.48), acts, [_fx_ring(fp, 0.42, [0.08], col=COL_WHITE, th=14, dur=0.55)], rumble=[[0.0, 0.6, 0.025]], dir_hint="in"),
        _shot(_near_cam(_detail_pt(p, 0), 1.65, 1.42, -1.5), acts, [_fx_dark(0.22, keep=_detail_pt(p, 0) + [0.18])], dir_hint="out"),
    ]


def _r_disbelief(places, secs, lands, seed, tall, variant=None):
    """Look, look away, look again: three beats across the same painting."""
    p = _clean_places(places)
    r = _rng(seed, "disbelief")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    h1 = _head_at(p["heads"], 1) if len(p["heads"]) > 1 else None
    fp = _focus_pt(p, (0.35, 0.45))
    away = h1["at"] if h1 else [round(1.0 - fp[0], 3), fp[1]]
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_near_cam(fp, 1.42, 1.68), ([_act_nod(h0, [0.2], 4.0, 0.4)] if h0 else []) + acts, [_fx_fall(16, 4, -0.02, col=COL_DUST)], focus_head=h0, dir_hint="in"),
            _shot(_pan_cam(away, [fp[0], fp[1]], 1.45, -1.5), acts, _place_lights(p, COL_WARM, 0.25) or [_fx_shade(0.0, 1.2, 0.25)], whip=40, dir_hint="left" if fp[0] < away[0] else "right"),
            _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, fp[0], fp[1]), acts, [_fx_glow(fp, 0.14, COL_WHITE, 0.24)], dir_hint="in"),
            _shot([_cam_key(0.0, fp[0], fp[1], 1.45, 0.0, "io"), _cam_key(0.45, fp[0], fp[1], 1.78, 1.5, "snap"), _cam_key(1.0, fp[0], fp[1], 1.78, 0.0, "out")], ([_act_nod(h0, [0.15, 0.7], -5.0, 0.35)] if h0 else []) + acts, [_fx_ring(fp, 0.28, [0.15], col=COL_WHITE, th=10, dur=0.55)], focus_head=h0, dir_hint="in"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.05, 0.5, 0.5, 0.5, 0.48), acts, [_fx_fall(16, 4, -0.02, col=COL_DUST)], dir_hint="in"),
        _shot(_pan_cam(fp, away, 1.48, 1.5), acts, _place_lights(p, COL_BLUE, 0.24) or [_fx_dark(0.16)], dir_hint="right" if away[0] > fp[0] else "left"),
        _shot(_near_cam(fp, 1.5, 1.78, -1.5, "snap"), ([_act_nod(h0, [0.1, 0.65], 6.0, 0.38)] if h0 else []) + acts, [_fx_glow(fp, 0.13, COL_GOLD, 0.3, fl=0.25)], focus_head=h0, dir_hint="in"),
    ]


def _r_command(places, secs, lands, seed, tall, variant=None):
    """Tight speaker, punch on command word with ring, wide answer."""
    p = _clean_places(places)
    r = _rng(seed, "command")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    fp = _focus_pt(p, (0.5, 0.38))
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_near_cam(fp, 1.42, 1.66, 1.0), ([_act_nod(h0, [0.12], 6.0, 0.38)] if h0 else []) + acts, _place_lights(p, COL_GOLD, 0.3) or [_fx_glow(fp, 0.14, COL_GOLD, 0.25)], focus_head=h0, dir_hint="in"),
            _shot([_cam_key(0.0, fp[0], fp[1], 1.72, 0.0, "io"), _cam_key(0.28, 0.5, 0.5, 1.04, 0.0, "snap"), _cam_key(1.0, 0.5, 0.48, 1.12, -1.0, "out")], acts, [_fx_flash(0.0, 0.42, COL_GOLD, 0.25), _fx_ring(fp, 0.65, [0.02, 0.24], col=COL_GOLD, th=18, dur=0.7), _fx_lines(0.0, 0.6, at=fp, a=0.4)], hits=[[0.02, 0.42]], rumble=[[0.0, 0.85, 0.04]], mark_kind="blow", mark_at=0.02, dir_hint="out"),
            _shot(_near_cam(_detail_pt(p, 0), 1.45, 1.74, -1.5), acts, [_fx_glow(_detail_pt(p, 0), 0.14, COL_GOLD, 0.4, fl=0.3)], dir_hint="in"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, fp[0], fp[1]), acts, [_fx_shade(0.0, 1.2, 0.35)], dir_hint="in"),
        _shot(_near_cam(fp, 1.48, 1.78, -2.0, "snap"), ([_act_nod(h0, [0.08], 7.0, 0.35)] if h0 else []) + acts, [_fx_ring(fp, 0.55, [0.06], col=COL_WHITE, th=16, dur=0.65), _fx_lines(0.0, 0.5, at=fp, a=0.38)], hits=[[0.06, 0.36]], mark_kind="blow", mark_at=0.06, focus_head=h0, dir_hint="in"),
        _shot(_pullback_cam(fp, 1.66, 1.02, 1.0, "out"), acts, [_fx_fall(24, 5, -0.05, col=COL_DUST)], dir_hint="out"),
    ]


def _r_begging(places, secs, lands, seed, tall, variant=None):
    """Downward look on hands/face, slow close plea, lonely wide pull."""
    p = _clean_places(places)
    r = _rng(seed, "begging")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    fp = _focus_pt(p, (0.45, 0.52))
    hand = p["hands"][0][:2] if p["hands"] else [fp[0], _clamp(fp[1] + 0.14, 0.1, 0.9)]
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.08, 0.5, 0.46, fp[0], 0.54), acts, [_fx_dark(0.28, keep=fp + [0.2]), _fx_fall(18, 4, 0.04, col=COL_ASH)], dir_hint="down"),
            _shot(_near_cam(hand, 1.48, 1.74, 1.0), acts, [_fx_dark(0.32, keep=hand + [0.16]), _fx_glow(hand, 0.12, COL_WARM, 0.25, fl=0.25)], dir_hint="in"),
            _shot(_near_cam(fp, 1.72, 1.42, -1.0, "io"), ([_act_nod(h0, [0.4, 1.1], 4.0, 0.55)] if h0 else []) + acts, [_fx_dark(0.3, keep=fp + [0.16])], focus_head=h0, dir_hint="out"),
        ]
    return [
        _shot(_near_cam(fp, 1.42, 1.66, 0.0, "io"), acts, [_fx_dark(0.32, keep=fp + [0.18])], focus_head=h0, dir_hint="in"),
        _shot(_wide_cam(1.0, 1.06, 0.5, 0.5, 0.5, 0.54), acts, [_fx_fall(22, 4, 0.05, col=COL_ASH), _fx_dark(0.24)], dir_hint="down"),
    ]


def _r_quiet_talk(places, secs, lands, seed, tall, variant=None):
    """Balanced wide opener, speaker A, listener/detail B."""
    p = _clean_places(places)
    r = _rng(seed, "quiet_talk")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    h1 = _head_at(p["heads"], 1) if len(p["heads"]) > 1 else None
    a_pt = h0["at"] if h0 else [0.38, 0.44]
    b_pt = h1["at"] if h1 else _detail_pt(p, 0)
    acts = _living_acts(p, r)
    lfx = _place_lights(p, COL_WARM, 0.24, 0.2) or [_fx_fall(18, 4, -0.025, col=COL_DUST)]
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, a_pt[0], a_pt[1]), acts, lfx, hand=0.45, dir_hint="in"),
            _shot(_near_cam(a_pt, 1.44, 1.68, 0.0), ([_act_nod(h0, [0.45, 1.2], 4.0, 0.48)] if h0 else []) + acts, lfx, hand=0.4, focus_head=h0, dir_hint="in"),
            _shot(_near_cam(b_pt, 1.66, 1.42, 0.0), ([_act_nod(h1, [0.5], 4.5, 0.5)] if h1 else []) + acts, lfx, hand=0.4, focus_head=h1, dir_hint="out"),
        ]
    return [
        _shot(_near_cam(a_pt, 1.42, 1.64), acts, lfx, hand=0.4, focus_head=h0, dir_hint="in"),
        _shot(_pan_cam(a_pt, b_pt, 1.46, 0.0), acts, lfx, hand=0.45, dir_hint="right" if b_pt[0] >= a_pt[0] else "left"),
        _shot(_wide_cam(1.08, 1.0, 0.5, 0.48, 0.5, 0.5), acts, lfx, hand=0.4, dir_hint="out"),
    ]


def _r_joke_dry(places, secs, lands, seed, tall, variant=None):
    """Dry flat hold for setup, blink/deadpan detail, tiny snap push on punchline."""
    p = _clean_places(places)
    r = _rng(seed, "joke_dry")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    h1 = _head_at(p["heads"], 1) if len(p["heads"]) > 1 else None
    fp = _focus_pt(p, (0.5, 0.44))
    lp = h1["at"] if h1 else _detail_pt(p, 0)
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.03, 0.5, 0.5, 0.5, 0.5), acts, [_fx_fall(12, 4, -0.02, col=COL_DUST)], hand=0.25, dir_hint="hold"),
            _shot(_near_cam(lp, 1.45, 1.48, 0.0), ([_act_nod(h1, [0.55], 3.5, 0.45)] if h1 else []) + acts, _place_lights(p, COL_WARM, 0.18) or [_fx_fall(10, 4, -0.015, col=COL_DUST)], hand=0.2, focus_head=h1, dir_hint="hold"),
            _shot([_cam_key(0.0, fp[0], fp[1], 1.5, 0.0, "io"), _cam_key(0.32, fp[0], fp[1], 1.76, 1.5, "snap"), _cam_key(1.0, fp[0], fp[1], 1.76, 1.5, "out")], ([_act_nod(h0, [0.22], 5.0, 0.35)] if h0 else []) + acts, [_fx_glow(fp, 0.1, COL_WARM, 0.16)], hand=0.25, focus_head=h0, dir_hint="in"),
        ]
    return [
        _shot(_near_cam(fp, 1.46, 1.49), acts, [_fx_fall(12, 4, -0.02, col=COL_DUST)], hand=0.2, focus_head=h0, dir_hint="hold"),
        _shot(_wide_cam(1.02, 1.0, 0.5, 0.5, 0.5, 0.5), acts, [_fx_fall(12, 4, -0.02, col=COL_DUST)], hand=0.2, dir_hint="out"),
        _shot(_near_cam(lp, 1.5, 1.76, -1.0, "snap"), acts, _place_lights(p, COL_GOLD, 0.2) or [_fx_glow(lp, 0.1, COL_WARM, 0.18)], hand=0.25, focus_head=h1, dir_hint="in"),
    ]


def _r_stare(places, secs, lands, seed, tall, variant=None):
    """Slow unbroken pressure inward, brief wide space, still close eyes."""
    p = _clean_places(places)
    r = _rng(seed, "stare")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    fp = _focus_pt(p, (0.5, 0.38))
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.12, 0.5, 0.5, fp[0], fp[1]), acts, [_fx_dark(0.2, keep=fp + [0.22])], hand=0.3, dir_hint="in"),
            _shot(_near_cam(fp, 1.48, 1.78, 0.0, "lin"), acts, [_fx_dark(0.32, keep=fp + [0.16]), _fx_fall(14, 4, -0.02, col=COL_DUST)], hand=0.2, focus_head=h0, dir_hint="in"),
        ]
    return [
        _shot(_near_cam(fp, 1.44, 1.72, 0.0, "in"), acts, [_fx_dark(0.28, keep=fp + [0.16])], hand=0.2, focus_head=h0, dir_hint="in"),
        _shot(_wide_cam(1.04, 1.0, 0.5, 0.5, 0.5, 0.5), acts, [_fx_shade(0.0, 2.0, 0.3)], hand=0.25, dir_hint="out"),
        _shot(_near_cam(fp, 1.54, 1.8, 0.0, "lin"), acts, [_fx_dark(0.34, keep=fp + [0.14]), _fx_glow(fp, 0.09, COL_WHITE, 0.22, fl=0.3)], hand=0.2, focus_head=h0, dir_hint="in"),
    ]


def _r_blow(places, secs, lands, seed, tall, variant=None):
    """Wind-up wide, impact snap with flash/ring/burst, aftermath recoil."""
    p = _clean_places(places)
    r = _rng(seed, "blow")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    pt = _detail_pt(p, 0)
    fp = _focus_pt(p, (0.5, 0.46))
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_near_cam(fp, 1.52, 1.74, -2.0, "in"), acts, [_fx_lines(0.15, 0.7, at=pt, a=0.32)], hand=0.7, focus_head=h0, dir_hint="in"),
            _shot([_cam_key(0.0, pt[0], pt[1], 1.38, 0.0, "io"), _cam_key(0.18, 0.5, 0.5, 1.02, 2.0, "snap"), _cam_key(1.0, 0.5, 0.5, 1.08, 0.0, "out")], ([_act_pull(pt, 0.14, 0.03, -0.02, ["pop", 0.0, 0.45])] if p["hands"] else []) + acts, [_fx_flash(0.0, 0.58, COL_GOLD, 0.24), _fx_ring(pt, 0.62, [0.0, 0.18], col=COL_GOLD, th=20, dur=0.65), _fx_burst(pt, 0.02, 52, -90, 180, 0.45, 0.55, 9, COL_GOLD)], hits=[[0.0, 0.62], [0.22, 0.26]], rumble=[[0.0, 0.9, 0.055]], whip=75, mark_kind="blow", mark_at=0.0, dir_hint="out"),
            _shot(_near_cam(fp, 1.46, 1.76, -1.5), ([_act_nod(h0, [0.12], -7.0, 0.35)] if h0 else []) + acts, [_fx_burst(pt, 0.04, 28, -90, 120, 0.25, 0.6, 7, COL_DUST)], focus_head=h0, dir_hint="in"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.12, 0.5, 0.5, pt[0], pt[1]), acts, [_fx_dark(0.16, keep=pt + [0.25])], dir_hint="in"),
        _shot([_cam_key(0.0, pt[0], pt[1], 1.74, 2.5, "io"), _cam_key(0.22, pt[0], pt[1], 1.44, -1.0, "snap"), _cam_key(1.0, pt[0], pt[1], 1.4, 0.0, "out")], acts, [_fx_flash(0.0, 0.55, COL_WHITE, 0.22), _fx_lines(0.0, 0.45, at=pt, a=0.5), _fx_burst(pt, 0.0, 48, -90, 160, 0.42, 0.5, 9, COL_WHITE)], hits=[[0.0, 0.58]], rumble=[[0.0, 0.75, 0.05]], whip=70, mark_kind="blow", mark_at=0.0, dir_hint="out"),
        _shot(_wide_cam(1.06, 1.0, 0.5, 0.5, 0.5, 0.5), acts, [_fx_fall(24, 6, 0.14, col=COL_DUST)], dir_hint="out"),
    ]


def _r_fall(places, secs, lands, seed, tall, variant=None):
    """High edge start, downward plunge tracking, settling wide."""
    p = _clean_places(places)
    r = _rng(seed, "fall")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.34))
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_near_cam([fp[0], max(0.24, fp[1] - 0.06)], 1.48, 1.72, -2.0), acts, [_fx_fall(28, 7, 0.32, col=COL_ASH, shape="line")], whip=40, dir_hint="in"),
            _shot(_pan_cam([fp[0], 0.26], [fp[0], 0.74], 1.42, 2.0, "in"), acts, [_fx_lines(0.0, 0.8, at=[fp[0], 0.8], a=0.4), _fx_fall(40, 8, 0.9, col=COL_WHITE, shape="line")], hits=[[0.08, 0.34]], rumble=[[0.0, 0.9, 0.05]], whip=65, mark_kind="fall", mark_at=0.08, dir_hint="down"),
            _shot(_wide_cam(1.0, 1.08, 0.5, 0.56, 0.5, 0.5), acts, [_fx_burst([fp[0], 0.8], 0.06, 40, -90, 150, 0.35, 0.65, 8, COL_DUST), _fx_dark(0.2)], hits=[[0.06, 0.42]], dir_hint="up"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.08, 0.5, 0.44, 0.5, 0.54), acts, [_fx_fall(32, 7, 0.55, col=COL_WHITE, shape="line")], dir_hint="down"),
        _shot(_pan_cam([0.5, 0.24], [0.5, 0.76], 1.46, -2.0, "in"), acts, [_fx_burst([0.5, 0.82], 0.35, 45, -90, 160, 0.38, 0.6, 8, COL_ASH)], hits=[[0.35, 0.48]], rumble=[[0.1, 0.85, 0.045]], mark_kind="fall", mark_at=0.35, dir_hint="down"),
    ]


def _r_splash(places, secs, lands, seed, tall, variant=None):
    """Water surface anticipation, erupting splash burst + rings, settling ripples."""
    p = _clean_places(places)
    r = _rng(seed, "splash")
    v = _v(seed, variant)
    wp = p["water"][0][:2] if p["water"] else [0.5, 0.68]
    acts = _living_acts(p, r)      # no water named: nothing waves as water
    if v == 0:
        return [
            _shot(_near_cam(wp, 1.42, 1.66, 0.0, "in"), acts, [_fx_rain(60, 10, 0.42)], dir_hint="in"),
            _shot(_wide_cam(1.02, 1.12, 0.5, 0.54, wp[0], 0.5), acts, [_fx_flash(0.0, 0.35, COL_SPRAY, 0.22), _fx_burst(wp, 0.02, 85, -90, 110, 0.5, 0.75, 10, COL_SPRAY, 1.1, 0.18), _fx_ring(wp, 0.42, [0.04, 0.28], col=COL_SPRAY, high=0.28, th=12, dur=0.8)], hits=[[0.02, 0.52]], rumble=[[0.0, 0.8, 0.045]], mark_kind="water", mark_at=0.02, dir_hint="up"),
            _shot(_near_cam(_focus_pt(p, wp), 1.48, 1.72, -1.5), acts, [_fx_burst(wp, 0.08, 36, -90, 90, 0.24, 0.75, 7, COL_SPRAY)], dir_hint="in"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.08, 0.5, 0.46, 0.5, 0.56), acts, [_fx_burst(wp, 0.2, 80, -90, 120, 0.48, 0.75, 10, COL_SPRAY, 1.0, 0.2), _fx_ring(wp, 0.48, [0.22, 0.44], col=COL_SPRAY, high=0.26, th=10, dur=0.8)], hits=[[0.2, 0.5]], rumble=[[0.18, 0.9, 0.04]], mark_kind="water", mark_at=0.2, dir_hint="down"),
        _shot(_near_cam(wp, 1.46, 1.74, 1.5), acts, [_fx_rain(70, 12, 0.48), _fx_ring(wp, 0.36, [0.1], col=COL_SPRAY, high=0.25, th=9, dur=0.75)], dir_hint="in"),
    ]


def _r_storm(places, secs, lands, seed, tall, variant=None):
    """Rain-swept wide, lightning strike bolt, close wind-torn figure."""
    p = _clean_places(places)
    r = _rng(seed, "storm")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.45))
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.1, 0.46, 0.5, 0.54, 0.48, -1.0), acts, [_fx_rain(170, 18, 0.76), _fx_dark(0.2)], rumble=[[0.0, 1.2, 0.035]], drift=0.24, dir_hint="right"),
            _shot(_near_cam(fp, 1.48, 1.76, 2.0, "snap"), acts, [_fx_rain(190, 20, 0.8), _fx_bolt([0.56, 0.02], [0.46, 0.78], 0.05, 0.28, COL_BLUE, 75, 9), _fx_flash(0.05, 0.45, COL_BLUE, 0.24)], hits=[[0.05, 0.54]], rumble=[[0.04, 0.9, 0.06]], whip=55, mark_kind="blow", mark_at=0.05, focus_head=h0, dir_hint="in"),
            _shot(_pullback_cam(fp, 1.5, 1.02, -1.5, "out"), acts, [_fx_rain(160, 16, 0.74), _fx_shade(0.0, 1.4, 0.42)], dir_hint="out"),
        ]
    return [
        _shot(_pan_cam([0.28, 0.42], [0.72, 0.48], 1.42, 1.5), acts, [_fx_rain(180, 19, 0.78), _fx_bolt([0.32, 0.02], [0.38, 0.8], 0.22, 0.44, COL_WHITE, 65, 8), _fx_flash(0.22, 0.42, COL_WHITE, 0.22)], hits=[[0.22, 0.48]], mark_kind="blow", mark_at=0.22, dir_hint="right"),
        _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, 0.5, 0.46), acts, [_fx_rain(165, 17, 0.75), _fx_dark(0.22)], rumble=[[0.0, 1.0, 0.03]], dir_hint="in"),
        _shot(_near_cam(fp, 1.45, 1.72, -1.0), acts, [_fx_rain(150, 15, 0.7), _fx_glow(fp, 0.14, COL_BLUE, 0.28, fl=0.6)], focus_head=h0, dir_hint="in"),
    ]


def _r_magic_out(places, secs, lands, seed, tall, variant=None):
    """Bright glowing core flickers out, dark swallows the room, quiet close."""
    p = _clean_places(places)
    r = _rng(seed, "magic_out")
    v = _v(seed, variant)
    pt = p["lights"][0][:2] if p["lights"] else _detail_pt(p, 0)
    fp = _focus_pt(p, (0.5, 0.45))
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_near_cam(pt, 1.46, 1.76, 1.0), acts, [_fx_glow(pt, 0.18, COL_GREEN, 0.65, t0=0.0, t1=0.65, fout=0.28, fl=0.8), _fx_burst(pt, 0.45, 34, -90, 200, 0.22, 0.35, 6, COL_GREEN)], hits=[[0.55, 0.22]], mark_kind="magic", mark_at=0.55, dir_hint="in"),
            _shot(_wide_cam(1.06, 1.0, 0.5, 0.5, 0.5, 0.52), acts, [_fx_dark(0.62, t0=0.05, fin=0.35, keep=fp + [0.16]), _fx_fall(20, 5, 0.04, col=COL_ASH)], dir_hint="out"),
            _shot(_near_cam(fp, 1.5, 1.72, -1.0), acts, [_fx_dark(0.45, keep=fp + [0.15]), _fx_glow(fp, 0.09, COL_BLUE, 0.22, fl=0.3)], focus_head=h0, dir_hint="in"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, pt[0], pt[1]), acts, [_fx_glow(pt, 0.2, COL_GOLD, 0.6, t1=0.7, fout=0.3, fl=0.9), _fx_dark(0.55, t0=0.45, fin=0.35, keep=fp + [0.18])], mark_kind="magic", mark_at=0.55, dir_hint="in"),
        _shot(_near_cam(fp, 1.72, 1.42, 0.0), acts, [_fx_dark(0.5, keep=fp + [0.16]), _fx_fall(22, 5, -0.02, col=COL_ASH)], focus_head=h0, dir_hint="out"),
    ]


def _r_reveal_behind(places, secs, lands, seed, tall, variant=None):
    """Tight foreground focus pulls back/pans to reveal what waited behind."""
    p = _clean_places(places)
    r = _rng(seed, "reveal_behind")
    v = _v(seed, variant)
    h0 = _head_at(p["heads"], 0)
    h1 = _head_at(p["heads"], 1) if len(p["heads"]) > 1 else None
    front = h0["at"] if h0 else [0.32, 0.5]
    back = h1["at"] if h1 else [round(1.0 - front[0], 3), 0.36]
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_near_cam(front, 1.65, 1.5), acts, [_fx_dark(0.2, keep=front + [0.18])], focus_head=h0, dir_hint="out"),
            _shot(_pan_cam(front, back, 1.44, 1.5), acts, [_fx_shade(0.0, 1.0, 0.55), _fx_glow(back, 0.16, COL_WHITE, 0.28)], mark_kind="step", mark_at=0.4, dir_hint="right" if back[0] >= front[0] else "left"),
            _shot(_pullback_cam(back, 1.5, 1.02, -1.0, "out"), acts, [_fx_lines(0.0, 0.45, at=back, a=0.35)], hits=[[0.04, 0.28]], dir_hint="out"),
        ]
    return [
        _shot(_near_cam(front, 1.48, 1.72), acts, [_fx_fall(16, 4, -0.02, col=COL_DUST)], focus_head=h0, dir_hint="in"),
        _shot([_cam_key(0.0, back[0], back[1], 1.55, 0.0, "io"), _cam_key(0.6, 0.5, 0.5, 1.04, 0.0, "out"), _cam_key(1.0, 0.5, 0.5, 1.0, 0.0, "io")], acts, [_fx_ring(back, 0.38, [0.1], col=COL_WHITE, th=12, dur=0.6)], hits=[[0.1, 0.25]], mark_kind="step", mark_at=0.1, dir_hint="out"),
    ]


def _r_crowd_reacts(places, secs, lands, seed, tall, variant=None):
    """Wide sweep across everyone, rapid close beats on two faces, pull back."""
    p = _clean_places(places)
    r = _rng(seed, "crowd_reacts")
    v = _v(seed, variant)
    hs = p["heads"]
    p0 = hs[0]["at"] if hs else [0.3, 0.46]
    p1 = hs[1]["at"] if len(hs) > 1 else [0.7, 0.46]
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_pan_cam([0.28, 0.5], [0.72, 0.5], 1.42, 0.0), acts, [_fx_fall(20, 5, -0.03, col=COL_DUST)], drift=0.22, dir_hint="right"),
            _shot(_near_cam(p0, 1.5, 1.76, -1.5, "snap"), ([_act_nod(hs[0], [0.1], -6.0, 0.35)] if hs else []) + acts, [_fx_lines(0.0, 0.4, at=p0, a=0.35)], hits=[[0.05, 0.25]], whip=45, mark_kind="step", mark_at=0.05, focus_head=hs[0] if hs else None, dir_hint="in"),
            _shot(_near_cam(p1, 1.72, 1.45, 1.5), ([_act_nod(hs[1], [0.12], 6.0, 0.35)] if len(hs) > 1 else []) + acts, [_fx_ring(p1, 0.32, [0.06], col=COL_WHITE, th=10, dur=0.55)], focus_head=hs[1] if len(hs) > 1 else None, dir_hint="out"),
            _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, 0.5, 0.48), acts, [_fx_fall(24, 5, 0.06, col=COL_PAPER, shape="paper")], dir_hint="in"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.06, 0.5, 0.5, 0.5, 0.46), acts, [_fx_fall(20, 5, -0.03, col=COL_DUST)], dir_hint="in"),
        _shot(_pan_cam(p1, p0, 1.46, 1.0), acts, [_fx_lines(0.0, 0.45, at=[0.5, 0.45], a=0.32)], whip=45, dir_hint="left"),
        _shot(_near_cam(p0, 1.48, 1.76, -1.5), acts, [_fx_ring(p0, 0.35, [0.08], col=COL_GOLD, th=12, dur=0.55)], hits=[[0.08, 0.28]], mark_kind="step", mark_at=0.08, focus_head=hs[0] if hs else None, dir_hint="in"),
    ]


def _r_chase(places, secs, lands, seed, tall, variant=None):
    """Whip pan speed lines, foot/hand surge, wide breathless leap."""
    p = _clean_places(places)
    r = _rng(seed, "chase")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.48))
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_pan_cam([0.24, 0.5], [0.76, 0.48], 1.48, 2.0, "in"), acts, [_fx_lines(0.0, 0.9, at=[0.78, 0.48], a=0.42), _fx_fall(30, 8, 0.05, side=-0.45, shape="line", col=COL_WHITE)], hits=[[0.08, 0.26]], rumble=[[0.0, 1.0, 0.04]], whip=75, mark_kind="step", mark_at=0.08, dir_hint="right"),
            _shot(_near_cam(fp, 1.74, 1.42, -2.0, "out"), acts, [_fx_burst([fp[0], min(0.9, fp[1] + 0.16)], 0.06, 36, -140, 80, 0.36, 0.5, 7, COL_DUST)], whip=60, dir_hint="out"),
            _shot(_wide_cam(1.0, 1.12, 0.38, 0.5, 0.62, 0.5), acts, [_fx_lines(0.0, 0.55, at=[0.5, 0.5], a=0.35), _fx_fall(26, 7, 0.04, side=-0.35, shape="line", col=COL_ASH)], rumble=[[0.0, 0.8, 0.035]], dir_hint="right"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.12, 0.62, 0.5, 0.38, 0.5), acts, [_fx_lines(0.0, 0.6, at=[0.35, 0.5], a=0.38)], whip=65, dir_hint="left"),
        _shot(_pan_cam([0.72, 0.48], [0.28, 0.5], 1.46, -2.0, "in"), acts, [_fx_fall(30, 8, 0.05, side=0.45, shape="line", col=COL_WHITE)], hits=[[0.1, 0.28]], rumble=[[0.0, 0.9, 0.04]], mark_kind="step", mark_at=0.1, dir_hint="left"),
        _shot(_near_cam(_detail_pt(p, 0), 1.45, 1.76, 1.5), acts, [_fx_burst(_detail_pt(p, 0), 0.08, 30, -90, 110, 0.3, 0.6, 7, COL_DUST)], dir_hint="in"),
    ]


def _r_hiding(places, secs, lands, seed, tall, variant=None):
    """Deep dark vignette, slow creeping search, still guarded face."""
    p = _clean_places(places)
    r = _rng(seed, "hiding")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.36, 0.52))
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, fp[0], fp[1]), acts, [_fx_dark(0.42, keep=fp + [0.18]), _fx_shade(0.0, 2.2, 0.58)], hand=0.35, dir_hint="in"),
            _shot(_near_cam(fp, 1.46, 1.74, 0.0, "io"), acts, [_fx_dark(0.48, keep=fp + [0.15]), _fx_fall(14, 4, -0.02, col=COL_DUST)], hand=0.3, focus_head=h0, dir_hint="in"),
        ]
    return [
        _shot(_pan_cam([0.74, 0.48], [0.28, 0.5], 1.42, 0.0), acts, [_fx_shade(0.0, 1.8, 0.62), _fx_dark(0.32)], hand=0.3, dir_hint="left"),
        _shot(_wide_cam(1.04, 1.0, 0.5, 0.5, 0.5, 0.5), acts, [_fx_dark(0.42, keep=fp + [0.17])], hand=0.3, dir_hint="out"),
        _shot(_near_cam(fp, 1.5, 1.76, 0.0), acts, [_fx_dark(0.5, keep=fp + [0.14]), _fx_glow(fp, 0.08, COL_BLUE, 0.18, fl=0.25)], hand=0.25, focus_head=h0, dir_hint="in"),
    ]


def _r_fear_dark(places, secs, lands, seed, tall, variant=None):
    """Darkness closes in, flickering tiny light, trembling eye pull-back."""
    p = _clean_places(places)
    r = _rng(seed, "fear_dark")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.46))
    lp = p["lights"][0][:2] if p["lights"] else fp
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.1, 0.5, 0.5, 0.5, 0.46), acts, [_fx_dark(0.52, keep=lp + [0.16]), _fx_glow(lp, 0.12, COL_WARM, 0.35, fl=0.9)], rumble=[[0.0, 1.4, 0.025]], dir_hint="in"),
            _shot(_near_cam(fp, 1.48, 1.78, -2.0, "in"), acts, [_fx_dark(0.6, keep=fp + [0.13]), _fx_glow(lp, 0.09, COL_WARM, 0.42, fl=1.1)], rumble=[[0.2, 1.0, 0.04]], hits=[[0.2, 0.24]], mark_kind="step", mark_at=0.2, focus_head=h0, dir_hint="in"),
            _shot(_pullback_cam(fp, 1.52, 1.02, 1.0, "out"), acts, [_fx_dark(0.56, keep=fp + [0.15]), _fx_shade(0.0, 1.6, 0.5)], dir_hint="out"),
        ]
    return [
        _shot(_near_cam(lp, 1.46, 1.72, 1.5), acts, [_fx_dark(0.58, keep=lp + [0.14]), _fx_glow(lp, 0.11, COL_WARM, 0.45, fl=1.2)], rumble=[[0.0, 1.0, 0.03]], dir_hint="in"),
        _shot(_wide_cam(1.06, 1.0, 0.5, 0.5, 0.5, 0.5), acts, [_fx_dark(0.62, keep=fp + [0.16]), _fx_fall(18, 4, 0.03, col=COL_ASH)], dir_hint="out"),
    ]


def _r_power_grows(places, secs, lands, seed, tall, variant=None):
    """Low hum, rising glow & sparks from centre, wide ring eruption."""
    p = _clean_places(places)
    r = _rng(seed, "power_grows")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.45))
    lp = p["lights"][0][:2] if p["lights"] else fp
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_near_cam(lp, 1.44, 1.76, -1.0, "in"), acts, [_fx_glow(lp, 0.14, COL_GOLD, 0.48, fin=0.6, fl=0.6), _fx_fall(26, 6, -0.22, col=COL_GOLD)], rumble=[[0.0, 1.4, 0.03]], dir_hint="in"),
            _shot([_cam_key(0.0, fp[0], fp[1], 1.74, 0.0, "io"), _cam_key(0.28, 0.5, 0.5, 1.04, 0.0, "snap"), _cam_key(1.0, 0.5, 0.48, 1.12, 1.0, "out")], acts, [_fx_flash(0.0, 0.55, COL_GOLD, 0.28), _fx_ring(lp, 0.78, [0.02, 0.22, 0.42], col=COL_GOLD, th=22, dur=0.75), _fx_lines(0.0, 0.75, at=lp, a=0.45), _fx_burst(lp, 0.04, 54, -90, 360, 0.36, -0.1, 7, COL_GOLD)], hits=[[0.02, 0.55]], rumble=[[0.0, 1.0, 0.055]], mark_kind="magic", mark_at=0.02, dir_hint="out"),
            _shot(_near_cam(fp, 1.48, 1.76, 1.5), acts, [_fx_glow(lp, 0.2, COL_GOLD, 0.55, fl=0.4), _fx_fall(22, 6, -0.18, col=COL_GOLD)], focus_head=h0, dir_hint="in"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.12, 0.5, 0.54, lp[0], lp[1]), acts, [_fx_glow(lp, 0.16, COL_BLUE, 0.5, fl=0.5), _fx_fall(24, 6, -0.2, col=COL_BLUE)], rumble=[[0.0, 1.2, 0.035]], dir_hint="in"),
        _shot(_near_cam(lp, 1.5, 1.78, 2.0, "snap"), acts, [_fx_flash(0.08, 0.5, COL_BLUE, 0.26), _fx_ring(lp, 0.65, [0.08, 0.3], col=COL_BLUE, th=20, dur=0.7)], hits=[[0.08, 0.5]], mark_kind="magic", mark_at=0.08, dir_hint="in"),
        _shot(_pullback_cam(lp, 1.46, 1.0, -1.0, "out"), acts, [_fx_burst(lp, 0.05, 48, -90, 360, 0.32, 0.0, 7, COL_BLUE)], dir_hint="out"),
    ]


def _r_thing_found(places, secs, lands, seed, tall, variant=None):
    """Wide search, glint detail reveal, reacting face."""
    p = _clean_places(places)
    r = _rng(seed, "thing_found")
    v = _v(seed, variant)
    dt = _detail_pt(p, 0)
    fp = _focus_pt(p, (0.5, 0.44))
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.1, 0.5, 0.5, dt[0], dt[1]), acts, [_fx_fall(18, 4, -0.02, col=COL_DUST)], dir_hint="in"),
            _shot(_near_cam(dt, 1.48, 1.78, 1.5, "snap"), acts, [_fx_flash(0.06, 0.38, COL_GOLD, 0.22), _fx_glow(dt, 0.12, COL_GOLD, 0.58, fl=0.45), _fx_ring(dt, 0.28, [0.06], col=COL_GOLD, th=10, dur=0.55)], hits=[[0.06, 0.18]], mark_kind="magic", mark_at=0.06, dir_hint="in"),
            _shot(_pullback_cam(fp, 1.52, 1.04, -1.0, "out"), ([_act_nod(h0, [0.22], 5.0, 0.45)] if h0 else []) + acts, [_fx_glow(dt, 0.08, COL_GOLD, 0.35, fl=0.3)], focus_head=h0, dir_hint="out"),
        ]
    return [
        _shot(_near_cam(dt, 1.45, 1.76, -1.0), acts, [_fx_glow(dt, 0.12, COL_GOLD, 0.55, fl=0.5), _fx_ring(dt, 0.26, [0.1], col=COL_GOLD, th=10, dur=0.5)], hits=[[0.1, 0.16]], mark_kind="magic", mark_at=0.1, dir_hint="in"),
        _shot(_wide_cam(1.06, 1.0, 0.5, 0.5, 0.5, 0.5), acts, [_fx_fall(20, 4, -0.025, col=COL_DUST)], dir_hint="out"),
        _shot(_near_cam(fp, 1.44, 1.7, 1.0), acts, _place_lights(p, COL_GOLD, 0.28) or [_fx_glow(fp, 0.11, COL_WARM, 0.24)], focus_head=h0, dir_hint="in"),
    ]


def _r_tenderness(places, secs, lands, seed, tall, variant=None):
    """Warm drifting air, gentle near portrait, quiet hand/light detail."""
    p = _clean_places(places)
    r = _rng(seed, "tenderness")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.44))
    dt = _detail_pt(p, 0)
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    fx = [_fx_glow(fp, 0.22, COL_WARM, 0.28, fl=0.18), _fx_fall(20, 5, 0.04, side=-0.04, col=COL_DUST)]
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, fp[0], fp[1]), acts, fx, hand=0.3, dir_hint="in"),
            _shot(_near_cam(fp, 1.42, 1.66, 0.0), ([_act_nod(h0, [0.5], 3.5, 0.65)] if h0 else []) + acts, fx, hand=0.25, focus_head=h0, dir_hint="in"),
            _shot(_near_cam(dt, 1.62, 1.4, 0.0), acts, [_fx_glow(dt, 0.16, COL_WARM, 0.34, fl=0.15), _fx_fall(18, 5, 0.04, side=-0.03, col=COL_DUST)], hand=0.25, dir_hint="out"),
        ]
    return [
        _shot(_near_cam(fp, 1.4, 1.62, 0.0), acts, fx, hand=0.25, focus_head=h0, dir_hint="in"),
        _shot(_wide_cam(1.06, 1.0, 0.5, 0.48, 0.5, 0.5), acts, fx, hand=0.25, dir_hint="out"),
    ]


def _r_grief(places, secs, lands, seed, tall, variant=None):
    """Dimmed world, slow falling ash/petals, gentle withdrawal."""
    p = _clean_places(places)
    r = _rng(seed, "grief")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.46))
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    fx = [_fx_dark(0.32, keep=fp + [0.18]), _fx_fall(24, 7, 0.1, side=-0.02, shape="petal", col=COL_ASH)]
    if v == 0:
        return [
            _shot(_near_cam(fp, 1.44, 1.68, 0.0, "io"), ([_act_nod(h0, [0.6], 4.5, 0.9)] if h0 else []) + acts, fx, hand=0.25, focus_head=h0, dir_hint="in"),
            _shot(_wide_cam(1.08, 1.0, 0.5, 0.48, 0.5, 0.54), acts, [_fx_dark(0.38, keep=fp + [0.2]), _fx_fall(26, 7, 0.12, side=-0.02, shape="petal", col=COL_ASH)], hand=0.2, dir_hint="out"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.06, 0.5, 0.48, 0.5, 0.54), acts, fx, hand=0.2, dir_hint="down"),
        _shot(_near_cam(fp, 1.68, 1.42, 0.0), acts, fx, hand=0.2, focus_head=h0, dir_hint="out"),
    ]


def _r_triumph(places, secs, lands, seed, tall, variant=None):
    """Heroic rise, radiant burst and warm rings, wide victorious hold."""
    p = _clean_places(places)
    r = _rng(seed, "triumph")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.36))
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_near_cam(fp, 1.42, 1.72, -1.5), acts, [_fx_glow(fp, 0.18, COL_GOLD, 0.45, fl=0.3), _fx_fall(26, 7, -0.1, col=COL_GOLD)], focus_head=h0, dir_hint="in"),
            _shot(_pullback_cam(fp, 1.64, 1.0, 1.5, "out"), acts, [_fx_flash(0.0, 0.42, COL_GOLD, 0.28), _fx_ring(fp, 0.72, [0.02, 0.28], col=COL_GOLD, th=18, dur=0.75), _fx_burst(fp, 0.04, 48, -90, 220, 0.34, 0.25, 8, COL_GOLD)], hits=[[0.02, 0.34]], mark_kind="magic", mark_at=0.02, dir_hint="out"),
            _shot(_wide_cam(1.0, 1.1, 0.5, 0.54, 0.5, 0.44), acts, [_fx_fall(28, 8, 0.12, side=-0.04, shape="petal", col=COL_GOLD), _fx_glow(fp, 0.22, COL_GOLD, 0.35)], dir_hint="up"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.1, 0.5, 0.56, fp[0], 0.44), acts, [_fx_glow(fp, 0.24, COL_GOLD, 0.38)], dir_hint="up"),
        _shot(_near_cam(fp, 1.48, 1.78, 1.5, "snap"), acts, [_fx_flash(0.06, 0.38, COL_GOLD, 0.25), _fx_ring(fp, 0.48, [0.06], col=COL_GOLD, th=16, dur=0.65)], hits=[[0.06, 0.3]], mark_kind="magic", mark_at=0.06, focus_head=h0, dir_hint="in"),
        _shot(_pullback_cam(fp, 1.54, 1.02, -1.0, "out"), acts, [_fx_fall(24, 7, 0.1, shape="petal", col=COL_GOLD)], dir_hint="out"),
    ]


def _r_loneliness(places, secs, lands, seed, tall, variant=None):
    """Tiny distant figure in a large frame, slow drift away, quiet fade."""
    p = _clean_places(places)
    r = _rng(seed, "loneliness")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.5))
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    fx = [_fx_dark(0.28, keep=fp + [0.18]), _fx_fall(20, 5, 0.04, col=COL_ASH)]
    if v == 0:
        return [
            _shot(_near_cam(fp, 1.52, 1.42, 0.0), acts, fx, hand=0.2, focus_head=h0, dir_hint="out"),
            _shot(_wide_cam(1.08, 1.0, 0.5, 0.5, 0.5, 0.5), acts, [_fx_dark(0.36, keep=fp + [0.16]), _fx_fall(22, 5, 0.045, col=COL_ASH)], hand=0.18, dir_hint="out"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.05, 0.5, 0.5, 0.5, 0.52), acts, fx, hand=0.2, dir_hint="in"),
        _shot(_near_cam(fp, 1.44, 1.7, 0.0), acts, fx, hand=0.2, focus_head=h0, dir_hint="in"),
    ]


def _r_time_passes(places, secs, lands, seed, tall, variant=None):
    """Sweeping shadow across the scene, drifting weather, shifted re-entry."""
    p = _clean_places(places)
    r = _rng(seed, "time_passes")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.48))
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_pan_cam([0.7, 0.5], [0.3, 0.48], 1.42, 0.0), acts, [_fx_shade(0.0, 2.2, 0.62, 1.3), _fx_fall(20, 5, 0.04, col=COL_DUST)], drift=0.32, hand=0.25, dir_hint="left"),
            _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, 0.5, 0.46), acts, [_fx_dark(0.18), _fx_fall(22, 5, -0.02, col=COL_DUST)], hand=0.25, dir_hint="in"),
            _shot(_near_cam(fp, 1.45, 1.72, 0.0), acts, _place_lights(p, COL_WARM, 0.3, 0.25) or [_fx_glow(fp, 0.16, COL_WARM, 0.22)], hand=0.25, dir_hint="in"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, 0.5, 0.48), acts, [_fx_shade(0.0, 2.4, 0.58, 1.25)], hand=0.25, dir_hint="in"),
        _shot(_pan_cam([0.3, 0.48], [0.7, 0.5], 1.44, 0.0), acts, [_fx_fall(22, 6, 0.1, side=-0.03, shape="petal", col=COL_ASH)], hand=0.25, dir_hint="right"),
    ]


def _r_door(places, secs, lands, seed, tall, variant=None):
    """Wide doorway approach, handle/edge detail, burst open light + rumble."""
    p = _clean_places(places)
    r = _rng(seed, "door")
    v = _v(seed, variant)
    dt = _detail_pt(p, 0)
    fp = _focus_pt(p, (0.5, 0.46))
    acts = _living_acts(p, r)
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.1, 0.5, 0.5, dt[0], dt[1]), acts, [_fx_dark(0.28, keep=dt + [0.2])], dir_hint="in"),
            _shot(_near_cam(dt, 1.46, 1.76, -1.0, "in"), acts, [_fx_glow(dt, 0.12, COL_WARM, 0.4, fl=0.4)], dir_hint="in"),
            _shot([_cam_key(0.0, fp[0], fp[1], 1.44, 0.0, "io"), _cam_key(0.28, 0.5, 0.5, 1.04, 1.0, "snap"), _cam_key(1.0, 0.5, 0.5, 1.08, 0.0, "out")], acts, [_fx_flash(0.0, 0.44, COL_WARM, 0.28), _fx_ring(fp, 0.55, [0.02], col=COL_WARM, th=14, dur=0.6), _fx_burst(fp, 0.02, 32, -90, 160, 0.28, 0.35, 7, COL_DUST)], hits=[[0.02, 0.46]], rumble=[[0.0, 0.8, 0.045]], mark_kind="door", mark_at=0.02, dir_hint="out"),
        ]
    return [
        _shot(_near_cam(dt, 1.7, 1.44, 1.0), acts, [_fx_dark(0.26, keep=dt + [0.18])], dir_hint="out"),
        _shot(_wide_cam(1.0, 1.1, 0.5, 0.5, fp[0], fp[1]), acts, [_fx_flash(0.14, 0.42, COL_WHITE, 0.25), _fx_glow(fp, 0.22, COL_WARM, 0.48, t0=0.14)], hits=[[0.14, 0.44]], rumble=[[0.12, 0.85, 0.04]], mark_kind="door", mark_at=0.14, dir_hint="in"),
    ]


def _r_map_plan(places, secs, lands, seed, tall, variant=None):
    """Overhead table/paper wide, crisp glide across detail, thoughtful face."""
    p = _clean_places(places)
    r = _rng(seed, "map_plan")
    v = _v(seed, variant)
    dt = _detail_pt(p, 0)
    fp = _focus_pt(p, (0.5, 0.42))
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    lfx = _place_lights(p, COL_WARM, 0.26, 0.25) or [_fx_fall(16, 4, -0.02, col=COL_DUST)]
    if v == 0:
        return [
            _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, dt[0], dt[1]), acts, lfx, hand=0.25, dir_hint="in"),
            _shot(_pan_cam([max(0.22, dt[0] - 0.14), dt[1]], [min(0.78, dt[0] + 0.14), dt[1]], 1.5, 1.0), acts, [_fx_glow(dt, 0.12, COL_GOLD, 0.34)] + lfx, hand=0.25, dir_hint="right"),
            _shot(_near_cam(fp, 1.44, 1.72, 0.0), ([_act_nod(h0, [0.35], 4.5, 0.5)] if h0 else []) + acts, lfx, hand=0.25, focus_head=h0, dir_hint="in"),
        ]
    return [
        _shot(_near_cam(dt, 1.46, 1.74, -1.0), acts, [_fx_glow(dt, 0.14, COL_GOLD, 0.32)] + lfx, hand=0.25, dir_hint="in"),
        _shot(_wide_cam(1.06, 1.0, 0.5, 0.46, 0.5, 0.52), acts, lfx, hand=0.25, dir_hint="out"),
        _shot(_near_cam(fp, 1.48, 1.76, 1.0), acts, lfx, hand=0.25, focus_head=h0, dir_hint="in"),
    ]


def _r_last_look(places, secs, lands, seed, tall, variant=None):
    """Quiet warm detail, long pull-back into the full painting, lingering glow."""
    p = _clean_places(places)
    r = _rng(seed, "last_look")
    v = _v(seed, variant)
    fp = _focus_pt(p, (0.5, 0.44))
    h0 = _head_at(p["heads"], 0)
    acts = _living_acts(p, r)
    fx = [_fx_glow(fp, 0.18, COL_GOLD, 0.28, fl=0.2), _fx_fall(20, 5, -0.025, col=COL_DUST)]
    if v == 0:
        return [
            _shot(_near_cam(fp, 1.5, 1.74, 0.0), ([_act_nod(h0, [0.55], 3.5, 0.7)] if h0 else []) + acts, fx, hand=0.22, focus_head=h0, dir_hint="in"),
            _shot(_wide_cam(1.08, 1.0, 0.5, 0.48, 0.5, 0.5), acts, [_fx_dark(0.24, t0=0.4, fin=1.2, keep=fp + [0.22])] + fx, hand=0.18, dir_hint="out"),
        ]
    return [
        _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, fp[0], fp[1]), acts, fx, hand=0.2, dir_hint="in"),
        _shot(_near_cam(fp, 1.72, 1.44, 0.0), acts, [_fx_dark(0.28, t0=0.3, fin=1.0, keep=fp + [0.18])] + fx, hand=0.18, focus_head=h0, dir_hint="out"),
    ]


RECIPES = {
    "arrival": _r_arrival,
    "towering": _r_towering,
    "shock": _r_shock,
    "disbelief": _r_disbelief,
    "command": _r_command,
    "begging": _r_begging,
    "quiet_talk": _r_quiet_talk,
    "joke_dry": _r_joke_dry,
    "stare": _r_stare,
    "blow": _r_blow,
    "fall": _r_fall,
    "splash": _r_splash,
    "storm": _r_storm,
    "magic_out": _r_magic_out,
    "reveal_behind": _r_reveal_behind,
    "crowd_reacts": _r_crowd_reacts,
    "chase": _r_chase,
    "hiding": _r_hiding,
    "fear_dark": _r_fear_dark,
    "power_grows": _r_power_grows,
    "thing_found": _r_thing_found,
    "tenderness": _r_tenderness,
    "grief": _r_grief,
    "triumph": _r_triumph,
    "loneliness": _r_loneliness,
    "time_passes": _r_time_passes,
    "door": _r_door,
    "map_plan": _r_map_plan,
    "last_look": _r_last_look,
}

RECIPE_VARIANTS = {name: 2 for name in RECIPES}


# ------------------------------------------------------------------ plain() fallback (no places needed)
def _image_focus(source, seed):
    """Find the brightest and busiest spot in an image file/array/PIL image, or seeded safe point."""
    try:
        if source is None:
            raise ValueError("none")
        import numpy as np
        arr = None
        if hasattr(source, "shape") and len(source.shape) >= 2:
            arr = np.asarray(source, dtype=np.float32)
        elif isinstance(source, str):
            try:
                import cv2
                im = cv2.imread(source)
                if im is not None:
                    arr = im.astype(np.float32)
            except Exception:
                pass
            if arr is None:
                from PIL import Image
                arr = np.asarray(Image.open(source).convert("RGB"), dtype=np.float32)
        if arr is not None and arr.size > 0:
            if arr.ndim == 3:
                gray = arr[..., :3].mean(axis=2)
            else:
                gray = arr
            h, w = gray.shape[:2]
            gy, gx = 6, 8
            best = (-1.0, 0.5, 0.45)
            for iy in range(1, gy - 1):
                for ix in range(1, gx - 1):
                    y0, y1 = iy * h // gy, (iy + 1) * h // gy
                    x0, x1 = ix * w // gx, (ix + 1) * w // gx
                    tile = gray[y0:y1, x0:x1]
                    if tile.size < 4:
                        continue
                    luma = float(tile.mean()) / 255.0
                    busy = float(tile.std()) / 128.0
                    score = 0.55 * busy + 0.45 * luma
                    if score > best[0]:
                        best = (score, (ix + 0.5) / gx, (iy + 0.5) / gy)
            return [round(best[1], 4), round(best[2], 4)]
    except Exception:
        pass
    # PIL-only fallback when numpy is absent
    try:
        if isinstance(source, str):
            from PIL import Image
            im = Image.open(source).convert("L").resize((48, 36))
            px = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
            w, h = 48, 36
            best = (-1.0, 0.5, 0.45)
            for iy in range(1, 5):
                for ix in range(1, 7):
                    vals = [px[(iy * 6 + dy) * w + (ix * 6 + dx)] for dy in range(6) for dx in range(6)]
                    mean = sum(vals) / len(vals)
                    var = sum((v - mean) ** 2 for v in vals) / len(vals)
                    score = 0.55 * (math.sqrt(var) / 128.0) + 0.45 * (mean / 255.0)
                    if score > best[0]:
                        best = (score, (ix + 0.5) / 8.0, (iy + 0.5) / 6.0)
            return [round(best[1], 4), round(best[2], 4)]
    except Exception:
        pass
    r = _rng(seed, "plain_focus")
    return [round(r.uniform(0.32, 0.68), 4), round(r.uniform(0.34, 0.62), 4)]


def plain(places_or_none, secs, seed, tall=False):
    """A strong fallback telling with no reliable places: wide, near brightest/busiest, wide from elsewhere."""
    p = _clean_places(places_or_none) if isinstance(places_or_none, dict) else _clean_places({})
    fp = p.get("focus") or _image_focus(p.get("image") if p.get("image") is not None else places_or_none if isinstance(places_or_none, str) else None, seed)
    r = _rng(seed, "plain")
    alt_x = round(_clamp(1.0 - fp[0], 0.28, 0.72), 4)
    alt_y = round(_clamp(1.0 - fp[1], 0.34, 0.66), 4)
    acts = _living_acts(p, r)
    air = [_fx_fall(22, 5, -0.028, side=-0.02, col=COL_DUST, seed=r.randint(1, 999))]
    glow = [_fx_glow(fp, 0.2, COL_WARM, 0.28, fl=0.22)]
    raw = [
        _shot(_wide_cam(1.0, 1.08, 0.5, 0.5, fp[0], fp[1]), acts, air + glow, hand=0.35, dir_hint="in"),
        _shot(_near_cam(fp, 1.46, 1.74, -1.0 if r.random() < 0.5 else 1.0), acts, air + [_fx_glow(fp, 0.16, COL_GOLD, 0.32, fl=0.3)], hand=0.35, dir_hint="in"),
        _shot(_wide_cam(1.08, 1.0, alt_x, alt_y, 0.5, 0.5), acts, air + [_fx_shade(0.0, max(0.8, secs), 0.22)], hand=0.3, dir_hint="out"),
    ]
    return _finalize_shots(raw, p, secs, None, seed, tall, quiet=True, fewest=min(len(raw), max(1, int(secs / CALM_MIN_S))))


# ------------------------------------------------------------------ answer parsing & mending
def _strip_json_fences(raw):
    s = str(raw or "").strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", s, re.S | re.I)
    if m:
        s = m.group(1).strip()
    # Fix trailing commas before ] or }
    s = re.sub(r",\s*([}\]])", r"\1", s)
    return s


def _mend_recipe(name, fallback=None):
    raw = re.sub(r"[^a-z0-9_]+", "_", str(name or "").strip().lower()).strip("_")
    if not raw:
        return fallback
    if raw in RECIPES:
        return raw
    if raw in _RECIPE_ALIASES:
        return _RECIPE_ALIASES[raw]
    hit = difflib.get_close_matches(raw, list(RECIPES) + list(_RECIPE_ALIASES), n=1, cutoff=0.6)
    if hit:
        h = hit[0]
        return h if h in RECIPES else _RECIPE_ALIASES[h]
    return fallback


def _mend_who(name, known):
    raw = str(name or "").strip()
    if not raw:
        return ""
    if not known:
        return raw
    by_low = {k.casefold(): k for k in known}
    if raw.casefold() in by_low:
        return by_low[raw.casefold()]
    # Strip punctuation/titles
    clean = re.sub(r"[^a-z0-9 ]+", "", raw.casefold()).strip()
    for k in known:
        if re.sub(r"[^a-z0-9 ]+", "", k.casefold()).strip() == clean:
            return k
    hit = difflib.get_close_matches(raw.casefold(), list(by_low), n=1, cutoff=0.58)
    return by_low[hit[0]] if hit else raw


def _mend_fault(fault):
    raw = re.sub(r"[^a-z0-9_]+", "_", str(fault or "").strip().lower()).strip("_")
    if raw in FAULTS:
        return raw
    hit = difflib.get_close_matches(raw, [f for f in FAULTS if f], n=1, cutoff=0.6)
    return hit[0] if hit else ("broken" if raw else "")


def _known_names(scene):
    names = []
    if not isinstance(scene, dict):
        return names
    for k in ("cast", "people", "who"):
        val = scene.get(k)
        if isinstance(val, str) and val.strip():
            names.append(val.strip())
        elif isinstance(val, (list, tuple)):
            for x in val:
                if isinstance(x, str) and x.strip():
                    names.append(x.strip())
                elif isinstance(x, dict) and str(x.get("name") or x.get("who") or "").strip():
                    names.append(str(x.get("name") or x.get("who")).strip())
    for h in scene.get("heads") or ():
        if isinstance(h, dict) and str(h.get("who") or "").strip():
            names.append(str(h["who"]).strip())
    return list(dict.fromkeys(names))


def _scene_id(scene, idx=0):
    if isinstance(scene, dict):
        return str(scene.get("scene") or scene.get("id") or f"s{idx + 1:03d}")
    return str(scene or f"s{idx + 1:03d}")


def _clean_great(q):
    """The huge thing of a painting: where it is and what it does, or None."""
    at = q.get("at") if isinstance(q, dict) else None
    if not (isinstance(at, (list, tuple)) and len(at) == 4 and all(_is_num(v) for v in at) and -0.3 <= at[0] <= 1.3 and -0.3 <= at[1] <= 1.3 and min(at[2:]) >= 0.05 and max(at[2:]) <= 1.0):
        return None
    goes = str(q.get("goes") or "").strip().lower()
    return {"at": [round(float(v), 4) for v in at], "goes": goes if goes in GOES else "stays", "word": str(q.get("word") or "").strip()[:40]}


def _clean_shows(q):
    """The thing the words turn on and how it changes, or None."""
    if not isinstance(q, dict) or q.get("how") not in ("count", "fill", "turn") or not str(q.get("word") or "").strip():
        return None
    at = q.get("at")
    at = [round(float(v), 4) for v in at] if isinstance(at, (list, tuple)) and len(at) in (4, 5) and all(_is_num(v) for v in at) and 0 <= at[0] <= 1 and 0 <= at[1] <= 1 and all(0.01 <= v <= 0.8 for v in at[2:4]) else None
    what = str(q.get("what") or "").strip().lower()[:30]
    if at is None and "phone" not in what:      # only a phone of our own can be drawn where no painting holds the thing
        return None
    a, b = (float(q[k]) if _is_num(q.get(k)) else d for k, d in (("from", 0.0), ("to", 1.0 if q["how"] == "turn" else 100.0)))
    return {"what": what, "at": at, "how": q["how"], "from": a, "to": b, "unit": re.sub(r"[^%A-Za-z ]", "", str(q.get("unit") or ""))[:4], "word": str(q["word"]).strip()[:40], "till": str(q.get("till") or "").strip()[:40]}


def _clean_runs(q, known):
    """A force that runs round somebody or along a way, or None."""
    if not isinstance(q, dict) or q.get("of") not in FORCES or not str(q.get("word") or "").strip():
        return None
    path = [[round(_clamp(float(p[0]), -0.1, 1.1), 4), round(_clamp(float(p[1]), -0.1, 1.1), 4)] for p in q.get("path") or () if isinstance(p, (list, tuple)) and len(p) == 2 and all(_is_num(v) for v in p)][:8] if isinstance(q.get("path"), (list, tuple)) else []
    if q.get("how") == "along" and len(path) < 2:
        return None
    return {"who": _mend_who(q.get("who"), known) or "", "of": q["of"], "how": "along" if q.get("how") == "along" else "round", "path": path if q.get("how") == "along" else [], "word": str(q["word"]).strip()[:40]}


def _clean_item(raw, scene):
    if not isinstance(raw, dict):
        return None
    known = _known_names(scene)
    ok_raw = raw.get("ok", True)
    if isinstance(ok_raw, str):
        ok = ok_raw.strip().lower() in ("true", "yes", "ok", "1", "good")
    elif isinstance(ok_raw, (int, float)) and not isinstance(ok_raw, bool):
        ok = bool(ok_raw)
    else:
        ok = bool(ok_raw)
    fault = _mend_fault(raw.get("fault")) if not ok else ""
    heads = []
    for i, h in enumerate(raw.get("heads") or () if isinstance(raw.get("heads"), (list, tuple)) else ()):
        nh = _norm_head(h, i)
        if nh is not None:
            nh["who"] = _mend_who(nh["who"], known) or f"P{i + 1}"
            heads.append(nh)
    speaks_map = {}
    sp_raw = raw.get("speaks")
    if isinstance(sp_raw, list):
        for entry in sp_raw:
            if not isinstance(entry, dict):
                continue
            who = _mend_who(entry.get("who"), known)
            spans = []
            for s in entry.get("at") or entry.get("spans") or () if isinstance(entry.get("at") or entry.get("spans"), list) else ():
                if isinstance(s, (list, tuple)) and len(s) >= 2 and _is_num(s[0]) and _is_num(s[1]):
                    a, b = max(0.0, float(s[0])), max(0.0, float(s[1]))
                    if b > a + 0.02:
                        spans.append([round(a, 3), round(b, 3)])
            if who and spans:
                speaks_map.setdefault(who.casefold(), []).extend(spans)
    for h in heads:
        extra = speaks_map.get(h["who"].casefold())
        if extra:
            h["speaks"] = sorted(h["speaks"] + extra)
    places = _clean_places({
        "heads": heads,
        "hands": raw.get("hands") if isinstance(raw.get("hands"), (list, tuple)) else [],
        "hangs": raw.get("hangs") if isinstance(raw.get("hangs"), (list, tuple)) else [],
        "water": raw.get("water") if isinstance(raw.get("water"), (list, tuple)) else [],
        "lights": raw.get("lights") if isinstance(raw.get("lights"), (list, tuple)) else [],
        "floats": raw.get("floats") if isinstance(raw.get("floats"), (list, tuple)) else [],
        "does": [{**d, "who": _mend_who(d.get("who"), known)} for d in _clean_does(raw.get("does"))],
        **({"pic_w": raw["pic_w"]} if _is_num(raw.get("pic_w")) else {}),
    })
    second = _mend_recipe(raw.get("second"), None)
    recipe = _mend_recipe(raw.get("recipe"), second)
    if second == recipe:
        second = None
    land = str(raw.get("land") or "").strip()[:40]
    left = raw.get("leftover")
    left = left[0] if isinstance(left, (list, tuple)) and len(left) == 1 and isinstance(left[0], (list, tuple)) else left
    left = [round(float(v), 4) for v in left[:3]] if isinstance(left, (list, tuple)) and len(left) >= 3 and all(_is_num(v) for v in left[:3]) and 0 <= left[0] <= 1 and 0 <= left[1] <= 1 and 0.004 <= left[2] <= 0.25 else None
    return {
        **({"leftover": left} if left else {}),
        "id": str(raw.get("id") or _scene_id(scene)),
        "ok": ok,
        "fault": fault,
        "heads": places["heads"],
        "hands": places["hands"],
        "hangs": places["hangs"],
        "water": places["water"],
        "lights": places["lights"],
        "floats": places["floats"],
        "does": places["does"],
        "recipe": recipe,
        "second": second,
        "land": land,
        "same": raw.get("same") is True,
        **({"crowd": [round(float(v), 4) for v in raw["crowd"]]} if isinstance(raw.get("crowd"), (list, tuple)) and len(raw["crowd"]) == 4 and all(_is_num(v) and 0 < v <= 1 for v in raw["crowd"]) else {}),
        **{k: q for k, q in (("shows", _clean_shows(raw.get("shows"))), ("runs", _clean_runs(raw.get("runs"), known))) if q},
        **({"great": great} if (great := _clean_great(raw.get("great"))) else {}),
        "about": [{"word": str(q.get("word") or "")[:40], "who": _mend_who(q.get("who"), known)} for q in (raw.get("about") if isinstance(raw.get("about"), (list, tuple)) else []) if isinstance(q, dict)][:3],
        "air": str(raw.get("air") or "").strip().lower() if str(raw.get("air") or "").strip().lower() in AIRS else "",
        "speaks": speaks_map,
        "plain": (not ok) or (recipe is None and not places["heads"]),
    }


def read(answer, scenes):
    """Parse and mend a reader answer for a list of scenes. Never raises, never re-asks."""
    scene_list = list(scenes or ())
    parsed = None
    if isinstance(answer, str):
        txt = _strip_json_fences(answer)
        try:
            parsed = json.loads(txt)
        except Exception:
            # Try extracting the outermost JSON object or array
            m = re.search(r"(\{.*\}|\[.*\])", txt, re.S)
            if m:
                try:
                    parsed = json.loads(m.group(1))
                except Exception:
                    parsed = None
    elif isinstance(answer, (dict, list)):
        parsed = answer

    items = []
    if isinstance(parsed, dict):
        if isinstance(parsed.get("items"), list):
            items = parsed["items"]
        elif isinstance(parsed.get("paintings"), list):
            items = parsed["paintings"]
        elif "recipe" in parsed or "heads" in parsed or "id" in parsed:
            items = [parsed]
        else:
            # Map of id -> item dict
            for k, v in parsed.items():
                if isinstance(v, dict):
                    items.append(dict(v, id=v.get("id", k)))
    elif isinstance(parsed, list):
        items = parsed

    by_id = {}
    for pos, it in enumerate(items):
        if isinstance(it, dict):
            key = str(it.get("id") if it.get("id") is not None else "")
            if key:
                by_id[key.casefold()] = it
            by_id[f"__pos_{pos}"] = it

    out = {}
    for idx, sc in enumerate(scene_list):
        sid = _scene_id(sc, idx)
        raw = by_id.get(sid.casefold())
        if raw is None and len(items) == len(scene_list) and idx < len(items):
            raw = items[idx]
        if raw is None:
            raw = by_id.get(str(idx + 1)) or by_id.get(str(idx))
        cleaned = _clean_item(raw, sc)
        if cleaned is None:
            out[sid] = {
                "id": sid, "ok": False, "fault": "broken",
                "heads": [], "hands": [], "hangs": [], "water": [], "lights": [],
                "recipe": None, "second": None, "land": "", "speaks": {}, "plain": True,
            }
        else:
            cleaned["id"] = sid
            out[sid] = cleaned
    return out


# ------------------------------------------------------------------ law enforcement & assembly
def _resolve_land_sec(scene, ans, secs):
    """Resolve a landing word or numeric second into a frame-snapped scene second."""
    if _is_num(scene.get("lands")):
        return _snap_t(_clamp(float(scene["lands"]), 0.0, max(0.0, secs - 0.05)))
    land = str((ans or {}).get("land") or scene.get("land") or "").strip().casefold()
    land_clean = re.sub(r"[^a-z0-9']+", "", land)
    if land_clean:
        for w in scene.get("words") or ():
            if isinstance(w, dict):
                tok = re.sub(r"[^a-z0-9']+", "", str(w.get("w") or w.get("word") or "").casefold())
                t = w.get("s", w.get("t", w.get("start")))
                if tok == land_clean and _is_num(t):
                    return _snap_t(_clamp(float(t), 0.0, max(0.0, secs - 0.05)))
            elif isinstance(w, (list, tuple)) and len(w) >= 2 and _is_num(w[1]):
                tok = re.sub(r"[^a-z0-9']+", "", str(w[0]).casefold())
                if tok == land_clean:
                    return _snap_t(_clamp(float(w[1]), 0.0, max(0.0, secs - 0.05)))
    return None


def _choose_recipe(ans, scene, last=(), seed=""):
    """Pick a recipe obeying Law 8 (no recipe twice in a row against last two)."""
    banned = {str(x) for x in (last or ())[-2:] if x}
    primary = _mend_recipe((ans or {}).get("recipe") or scene.get("recipe"), None)
    second = _mend_recipe((ans or {}).get("second") or scene.get("second"), None)
    last_ = set(scene.get("dull") or ())      # K83: what earlier films' looks called still, dark or muddy for this kind of scene is chosen only when nothing else is left
    for cand in (primary, second):
        if cand and cand in RECIPES and cand not in banned and cand not in last_:
            return cand
    pool = [name for name in RECIPE_FALLBACK_ORDER if name not in banned and name not in last_] or [name for name in RECIPE_FALLBACK_ORDER if name not in banned]
    if not pool:
        pool = list(RECIPE_FALLBACK_ORDER)
    return _rng(seed, "recipe_pick").choice(pool)


def _enforce_mouths(acts, heads, shot_t0, shot_t1):
    """Law 6: remove any talk act that lacks a matching speaks interval; add valid ones."""
    out = [a for a in acts if a.get("k") != "flat" or not (isinstance(a.get("w"), list) and a["w"] and a["w"][0] == "talk")]
    for h in heads:
        mouth = h.get("mouth")
        if not mouth:
            continue
        for sp in h.get("speaks") or ():
            a, b = max(shot_t0, float(sp[0])), min(shot_t1, float(sp[1]))
            if b - a > 0.06:
                said = str(h.get("voice") or "")[int(round(a * 24)):int(round(b * 24)) + 1]
                out.append({**_act_talk(mouth, a - shot_t0, b - shot_t0), **({"s": 0.55, "w": ["said", round(a - shot_t0, 3), round(b - shot_t0, 3), said]} if len(said) > 2 else {})})      # by the loudness of the real voice, where it is at hand
    return out


def _says(shots, secs, heads):
    """Somebody whose mouth is painted shut and who speaks opens it: drawn by the engine, as wide as the real voice is loud (by beats where no voice is at hand)."""
    for i, s in enumerate(shots):
        st, en = s["at"], shots[i + 1]["at"] if i + 1 < len(shots) else secs
        for h in heads:
            for sp in (h.get("speaks") or ()) if h.get("lips") else ():
                a, b = max(st, float(sp[0])), min(en, float(sp[1]))
                if b - a > 0.06:
                    said = str(h.get("voice") or "")[int(round(a * 24)):int(round(b * 24)) + 1]
                    s.setdefault("say", []).append({"at": h["lips"], "w": ["said", round(a - st, 3), round(b - st, 3), said] if len(said) > 2 else ["talk", round(a - st, 3), round(b - st, 3)]})


def _cap_flashes(shots, starts):
    """Law 10: at most FLASH_MAX_PER_S (3) flashes in any rolling 1.0 s window across the scene."""
    kept_times = []
    for sh, st in zip(shots, starts):
        new_fx = []
        for f in sh["fx"]:
            if f.get("k") != "flash":
                new_fx.append(f)
                continue
            gt = st + float(f.get("t", 0.0))
            recent = [x for x in kept_times if gt - 1.0 < x <= gt + 1e-6]
            if len(recent) >= FLASH_MAX_PER_S or (kept_times and abs(gt - kept_times[-1]) < FLASH_GAP_S):
                continue
            kept_times.append(gt)
            new_fx.append(f)
        sh["fx"] = new_fx


LOUD = frozenset(("blow", "command", "power_grows", "magic_out", "shock", "storm", "fall", "chase", "triumph"))      # a face that shouts or strikes never shuts its eyes


def _circle_of(h, asp):
    """The body under a head: its middle and its half width and height (an act over it leaves the feet where they are)."""
    x, y, r = h["at"][0], h["at"][1], h["r"]
    return [x, _clamp(y + 0.9 * r * asp, 0.05, 0.95)], [round(min(0.32, 2.4 * r), 4), round(max(2.8 * r, min(0.26, 3.2 * r)), 4)]


def _actor(places):
    """Who acts with what: the reader's own word, else the hand nearest to the main head, else shoulders and breath."""
    heads = places["heads"]
    d = (places.get("does") or [None])[0]
    if d is None and heads:
        h = heads[0]
        near = [q for q in places["hands"] if math.hypot(q[0] - h["at"][0], (q[1] - h["at"][1]) * 0.5625) < 4.5 * h["r"]]
        d = {"who": h["who"], "how": "pull", "hand": min(near, key=lambda q: math.hypot(q[0] - h["at"][0], q[1] - h["at"][1])) if near else None, "joint": None}
    if d is None and places["hands"]:
        d = {"who": "", "how": "close", "hand": places["hands"][0], "joint": None}
    if d is None:
        return None, None
    return d, next((h for h in heads if h["who"].casefold() == d["who"].casefold()), None if d["who"] and d["hand"] else (heads[0] if heads else None))


def _hand_act(d, h, asp, w, share=1.0, both=()):
    """One act of the hand itself: about its elbow where the reader named it, else straight the way it goes."""
    x, y, r = d["hand"]
    how = d["how"]
    mate = next((q for q in both if 0.02 < math.hypot(q[0] - x, (q[1] - y) / asp) < 0.22), None) if not d["joint"] else None
    if mate:      # two hands that hold one thing go together
        r = max(r, math.hypot(mate[0] - x, (mate[1] - y) / asp) / 2 * 1.15)
        x, y = (x + mate[0]) / 2, (y + mate[1]) / 2
    if how == "close":
        return _act_size([x, y], r * 1.7, -0.13 * share, w)
    home = h["at"] if h else [0.5, 0.5]
    want = {"raise": (0.0, -1.0), "lower": (0.0, 1.0), "hold": (0.0, 1.0)}.get(how)
    if want is None:
        dx, dy = home[0] - x, (home[1] + (h["r"] * asp if h else 0.0) - y) / asp
        m = math.hypot(dx, dy) or 1.0
        want = (dx / m, dy / m) if how == "pull" else (-dx / m, -dy / m)
    if d["joint"]:
        jx, jy = d["joint"]
        X, Y = x - jx, (y - jy) / asp
        L = math.hypot(X, Y)
        along = (-Y * want[0] + X * want[1]) / (L or 1.0)      # a turn with the clock carries the hand this way
        if L > r * 0.6 and abs(along) > 0.35:
            R_ = max(r * 1.6, L * 0.7)
            return _act_turn([x - X * 0.2, y - Y * 0.2 * asp], [jx, jy], [R_, R_], math.copysign(9.0 * share, along), w)
    go = r * 0.34 * share
    return _act_pull([x, y], r * 2.1, want[0] * go, want[1] * go * asp, w)


def _apart(a, b, asp):
    return math.hypot(a[0] - b[0], (a[1] - b[1]) / asp)


def _touched(d, places, asp):
    """The acting hand lies on a head, or (a hand with a joint moves alone) on another hand: pulled, it would tear what it touches."""
    q = d["hand"]
    if any(_apart(q, h["at"], asp) < q[2] + h["r"] for h in places["heads"]):
        return True
    return bool(d.get("joint")) and any(0.02 < _apart(q, o, asp) < q[2] + o[2] for o in places["hands"])


def _short_of(act, d, places, asp):
    """The reach of a moving limb ends before the next outline."""
    q = d["hand"]
    if not isinstance(act.get("r"), (int, float, list, tuple)):
        return act
    rx, ry = act["r"] if isinstance(act["r"], (list, tuple)) else (act["r"], act["r"])
    others = [o for o in [*places["hands"], *places["lights"], *(places.get("floats") or ())] if _apart(q, o, asp) >= q[2] + o[2]]
    gap = min([_apart(act["at"], o, asp) - o[2] for o in others] or [9.0])
    f = min(1.0, max(gap, q[2] * 1.1) / max(1e-6, rx))
    if f >= 1:
        return act
    return {**act, "r": [round(rx * f, 4), round(ry * f, 4)] if isinstance(act["r"], (list, tuple)) else round(rx * f, 4)}


def _body_acts(places, asp, t, dur, main, seed, z=1.7):
    """Somebody does something with the body: law of every scene (1 Jan 2027). `main` = this shot holds the deed, at t; else the same hand is only alive."""
    d, h = _actor(places)
    if d is None:
        return []
    out, far = [], _clamp(1.8 / max(0.5, z), 0.55, 1.7)      # from afar the same deed is told larger, or nobody sees it
    if h:
        at, r = _circle_of(h, asp)
        whole = {"head": [*h["at"], h["r"]], "core": 0.68}      # a whole body takes its head along
        if not main:
            out.append(_act_breathe(h, s=0.02, f=0.4, phase=_seed_int(seed) % 3))      # calm breath, no rubber swell
        elif d["how"] == "hold":
            out.append({**_act_pull(at, r, 0.0, 0.34 * far * h["r"] * asp, ["go", t - 0.02, t + 0.16, "back"]), **whole})
            if d["hand"] and d["hand"][1] < h["at"][1]:      # the weight above him comes down with the blow
                x, y, q = d["hand"]
                out.append(_act_pull([x, max(0.0, y - 2.6 * q * asp)], [0.3, 0.17], 0.0, 0.30 * far * h["r"] * asp, ["go", t - 0.1, t + 0.1, "back"]))
            out.append({**_act_pull(at, r, 0.03 * h["r"], 0.03 * h["r"] * asp, ["shake", t + 0.1, dur]), **whole})
        elif d["how"] == "step":
            side = d["hand"][0] if d["hand"] and not places["lights"] else places["lights"][0][0] if places["lights"] else next((o["at"][0] for o in places["heads"] if o is not h), h["at"][0] + 0.1)
            away = -1.0 if side >= h["at"][0] else 1.0
            foot = [h["at"][0], _clamp(h["at"][1] + 6.0 * h["r"] * asp, 0.3, 1.0)]
            out.append({**_act_turn(at, foot, r, away * 5.0 * min(1.3, far), ["go", t - 0.02, t + 0.2, "back"]), **whole})
        else:
            lift = -0.26 if d["hand"] is None or d["how"] in ("raise", "push") else 0.2
            out.append({**_act_pull(at, r, 0.0, lift * far * h["r"] * asp, ["go", t - 0.12, t + 0.3, "back"]), **whole})
    if d["hand"] and not _touched(d, places, asp):
        hand = lambda w, share: _short_of(_hand_act(d, h, asp, w, share, places["hands"]), d, places, asp)
        if main:
            out.append(hand(["pop", t - 0.42, 0.36], -0.35 * far))      # it draws back first
            out.append(hand(["go", t - 0.08, t + 0.2, "back"], far))
        else:
            out.append(hand(["swing", 0.55, 0.0], 0.35))
    elif h:
        b = _act_breathe(h, s=0.025 if main else 0.018, f=0.42)
        out.append(b)
    if main:      # cloth and hair come after it, and come back
        near = [q for q in places["hangs"] if h is None or math.hypot(q[0] - h["at"][0], (q[1] - h["at"][1]) / asp) < 6 * h["r"]]
        for x, y, r in near[:2]:
            for dt, deg in ((0.12, 7.0), (0.52, -4.0)):
                out.append(_act_turn([x, y], [x, _clamp(y - 1.1 * r * asp, 0.0, 1.0)], [min(0.1, r * 1.4), min(0.1, r * 1.4)], deg, ["pop", t + dt, 0.5]))
    return out


def _in_view(k, pt, pad, asp):
    """Is this place, with so much room about it (shares of the width), inside the view?"""
    ex, ey = 0.5 / k[3], 0.5 / k[3]
    return abs(pt[0] - k[1]) + pad <= ex + 1e-6 and abs(pt[1] - k[2]) + pad * asp <= ey + 1e-6


def _shows(cam, d, h, asp, z_max):
    """The deed's shot steps back until the acting hand and its owner's whole head are both in it."""
    if not d or not d["hand"]:
        return cam, False
    x, y, r = d["hand"]
    B = [x - 1.2 * r, y - 1.2 * r * asp, x + 1.2 * r, y + 1.2 * r * asp]
    if h:
        hx, hy, hr = *h["at"], h["r"] * 1.1
        B = [min(B[0], hx - hr), min(B[1], hy - hr * asp), max(B[2], hx + hr), max(B[3], hy + hr * asp)]
    B = [max(0.0, B[0]), max(0.0, B[1]), min(1.0, B[2]), min(1.0, B[3])]
    fits = lambda k: k[1] - 0.5 / k[3] <= B[0] + 1e-6 and k[1] + 0.5 / k[3] >= B[2] - 1e-6 and k[2] - 0.5 / k[3] <= B[1] + 1e-6 and k[2] + 0.5 / k[3] >= B[3] - 1e-6
    if all(fits(k) for k in cam):
        return cam, False
    z = _clamp(0.97 / max(B[2] - B[0], B[3] - B[1], 0.05), Z_MIN, z_max)
    out = []
    for k in cam:
        zz = min(z, k[3])
        cx, cy = _clamp(k[1], B[2] - 0.5 / zz, B[0] + 0.5 / zz), _clamp(k[2], B[3] - 0.5 / zz, B[1] + 0.5 / zz)
        out.append(_clamp_cam_key([k[0], cx, cy, zz, 0.0, k[5]], asp, z_max))
    if abs(out[-1][3] - out[0][3]) < 0.02 and out[0][3] > 1.12:
        out[0] = _clamp_cam_key([out[0][0], out[0][1], out[0][2], out[0][3] / 1.08, 0.0, out[0][5]], asp, z_max)
    return out, True


def _hand_view(d, places, asp, z_max):
    """The acting hand from near (both, where two lie together). A mouth over them may stand in it, half a face with its eyes never: then it looks a little lower, or there is no such view."""
    x, y, r = d["hand"]
    pair = [q for q in places["hands"] if 0.02 < math.hypot(q[0] - x, (q[1] - y) / asp) < 0.22]
    if pair:
        x, y = (x + pair[0][0]) / 2, (y + pair[0][1]) / 2
    for z in (2.15, 2.6):
        for dy in (0.0, 0.04, 0.08):
            cam = [_clamp_cam_key([u, x, y + dy, min(z_max, q), 0.0, "io"], asp, z_max) for u, q in ((0.0, z * 0.88), (1.0, z))]
            eyes = any(_head_state(k[1], k[2], k[3], h, asp)[0] == "cut" and h["at"][1] + 0.55 * h["r"] * asp > k[2] - 0.5 / k[3] for k in cam for h in places["heads"])
            if not eyes and all(_in_view(k, d["hand"], 0.8 * r, asp) for k in cam):
                return cam
    return None


def _last_face(first, prev, places, asp, z_max):
    """The last picture of a scene is the one that stays: a whole face, with the acting hand where both fit. (person, camera), or None where nobody stands in the painting."""
    d, owner = _actor(places)
    who = sorted(places["heads"], key=lambda h: (owner is None or h["who"] != owner["who"], -h["r"]))
    hand = d["hand"] if d else None
    small, wide = (0.0, -0.03, 0.03, -0.06, 0.06), (0.0, -0.06, 0.06, -0.1, 0.1, -0.15, 0.15)
    others = [h for h in who[1:]] if owner is not None else []
    # whoever acted, near the middle; then they again, a little more like the first picture; then somebody else; last, as unlike the first picture as the painting allows
    for group, most, aside in ((who[:1], AGAIN, small), (who[:1], 0.75, small), (others or who[1:], AGAIN, wide), (who, 0.75, wide), (who, 1.01, wide)):
        for h in group:
            mine = hand and (owner is None or h["who"] == owner["who"])
            for with_hand in ((True, False) if mine else (False,)):
                for z in (2.4, 2.2, 2.0, 1.85, 1.7, 1.55, 1.4, 1.28, 1.15, 1.05):
                    for dy in (0.0, 0.05, 0.1, 0.15, -0.05):
                        for dx in aside:
                            end = _clamp_cam_key([1.0, h["at"][0] + dx, h["at"][1] + dy, min(z, z_max), 0.0, "io"], asp, z_max)
                            a = _clamp_cam_key([0.0, *end[1:3], max(Z_MIN, end[3] / 1.09), 0.0, "io"], asp, z_max)
                            if h["r"] * asp * end[3] > 0.4 or any(_head_state(k[1], k[2], k[3], h, asp)[0] != "whole" for k in (a, end)) or any(_cut_heads_count(k, places["heads"], asp) for k in (a, end)):
                                continue
                            if with_hand and not all(_in_view(k, hand, 0.8 * hand[2], asp) for k in (a, end)):
                                continue
                            if (prev is None or _differs(prev, a)) and max(_same_view(k, q) for k in (a, end) for q in (first[0], first[-1])) <= most:
                                return h, [a, end]
    return None


def _foreheads(cam, heads, asp, z_max, shakes):
    """On the whole way of the camera no forehead is cut by the upper edge; where the picture is struck it keeps room for the blow."""
    room = 0.03 if shakes else 0.0
    for _ in range(6):
        bad = 0.0
        for a, b in zip(cam, cam[1:]):
            for i in range(7):
                u = i / 6
                x, y, z = (a[j] + (b[j] - a[j]) * u for j in (1, 2, 3))
                for h in heads:
                    X, r = (h["at"][0] - x) * z + 0.5, h["r"] * z
                    top, low = (h["at"][1] - h["r"] * asp - y) * z + 0.5, (h["at"][1] + h["r"] * asp * 0.5 - y) * z + 0.5
                    if 0 < X < 1 and top < room and low > 0 and h["at"][1] - h["r"] * asp > 0.004:
                        bad = max(bad, (room - top) / z)
        if bad <= 1e-4:
            break
        was = [k[2] for k in cam]
        cam = [_clamp_cam_key([k[0], k[1], k[2] - bad - 0.002, *k[3:]], asp, z_max) for k in cam]
        if max(abs(a - k[2]) for a, k in zip(was, cam)) < 1e-4:      # the painting ends there: it steps back
            if max(k[3] for k in cam) <= Z_MIN + 1e-6:
                break
            cam = [_clamp_cam_key([k[0], k[1], k[2], max(Z_MIN, 1.0 + (k[3] - 1.0) * 0.5) if k[3] > 1.02 else Z_MIN, *k[4:]], asp, z_max) for k in cam]
    return cam


def _same_view(a, b):
    """How much of two views is the same picture (0 to 1)."""
    f = lambda k: (k[1] - 0.5 / k[3], k[2] - 0.5 / k[3], k[1] + 0.5 / k[3], k[2] + 0.5 / k[3])
    p, q = f(a), f(b)
    w, h = min(p[2], q[2]) - max(p[0], q[0]), min(p[3], q[3]) - max(p[1], q[1])
    both = max(0.0, w) * max(0.0, h)
    return both / (1 / a[3] ** 2 + 1 / b[3] ** 2 - both)


AGAIN = 0.5      # so much the same and it is the first shot over again


def _again(cam, first):
    return min(_same_view(cam[0], k) for k in (first[0], first[-1])) > AGAIN or _same_view(cam[-1], first[-1]) > AGAIN or _same_view(cam[-1], first[0]) > AGAIN


EVEN_SD, EVEN_MOST = 9.0, 0.45      # a place is even where its colours differ by less than this (Lab, summed, a 1/38 of the width about it); more of a view than this is empty. 1 Jan 2027, ten scenes: 0.40 at most in the good ones, 0.49 and more in the one with an empty dark sea
TWICE_Z, TWICE_X = 1.6, 0.33        # a second look at the same figure is so many times nearer or farther, or has it so far (of the view) to the other side


def _even(path):
    """A measure for one painting: how much of a view (camera key) is even ground with nothing in it, 0 to 1. None where the painting cannot be read."""
    try:
        import cv2
        import numpy as np
        im = cv2.imread(path) if isinstance(path, str) else None
        if im is None:
            return None
        h = max(8, round(480 * im.shape[0] / im.shape[1]))
        L = cv2.cvtColor(cv2.resize(im, (480, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2LAB).astype(np.float32)
        m = cv2.blur(L, (13, 13))
        flat = (np.sqrt(np.maximum(0, cv2.blur(L * L, (13, 13)) - m * m)).sum(2) < EVEN_SD).astype(np.uint8)
        T = cv2.integral(flat)
    except Exception:
        return None

    def share(k):
        a, b = (int(round(_clamp(k[1] + s * 0.5 / k[3], 0, 1) * 480)) for s in (-1, 1))
        c, d = (int(round(_clamp(k[2] + s * 0.5 / k[3], 0, 1) * h)) for s in (-1, 1))
        return float(T[d, b] - T[c, b] - T[d, a] + T[c, a]) / max(1, (b - a) * (d - c))
    return share


def _mid(cam):
    return [0.5, *((cam[0][j] + cam[-1][j]) / 2 for j in (1, 2, 3)), 0.0, "io"]


def _figure(k, heads, asp):
    """Whom a view is about: the biggest head that is whole in it."""
    return max((h for h in heads if _head_state(k[1], k[2], k[3], h, asp)[0] == "whole"), key=lambda h: h["r"], default=None)


def _twice(cam, before, heads, asp):
    """0 where this view is new in its scene, up to 1 where it is an earlier one over again."""
    k, worst = _mid(cam), 0.0
    f = _figure(k, heads, asp)
    for b in before:
        q = _mid(b)
        g = _figure(q, heads, asp)
        if (f or {}).get("who") != (g or {}).get("who"):
            continue
        size = (max(k[3] / q[3], q[3] / k[3]) - 1) / (TWICE_Z - 1)
        at = f["at"][0] if f else 0.5
        side = abs((at - k[1]) * k[3] - (at - q[1]) * q[3]) / TWICE_X if f else (1 - _same_view(k, q)) / 0.6
        worst = max(worst, 1 - max(size, side))
    return worst


def _faceless(k, crowd):
    """How much of this picture's width shows a crowd's bodies whose faces are cut away above it."""
    if not crowd:
        return 0.0
    x, y, w, h = crowd
    half = 0.5 / k[3]
    top, across = k[2] - half, min(k[1] + half, x + w / 2) - max(k[1] - half, x - w / 2)
    deep = min(1.0, (y + 2.2 * h - top) / (0.8 * half))      # a narrow strip of robes counts less than a third of the picture
    return round(max(0.0, across) / (2 * half) * deep, 2) if y - 0.4 * h < top < y + 2.2 * h and across > 0.16 * half else 0.0


def _stray(cam, places, asp):
    """1 where a hand hangs in the picture for a good part of the shot while the face it belongs to is outside (1 Jan 2027: a man's loose hand beside the girl who was told). A view of the hand itself has nobody else in it, and a giant's whole hand is a threat, not a stray; the tip of it at the edge is one."""
    heads, owned = places["heads"], [(d["hand"], next((h for h in places["heads"] if h["who"].casefold() == d["who"].casefold()), None)) for d in places.get("does") or () if d.get("hand")]
    for q in places.get("hands") or ():
        near = min(heads, key=lambda h: math.hypot(h["at"][0] - q[0], (h["at"][1] - q[1]) / asp), default=None)
        if near and math.hypot(near["at"][0] - q[0], (near["at"][1] - q[1]) / asp) < 6 * near["r"] and all(math.hypot(o[0] - q[0], o[1] - q[1]) > 0.03 for o, _h in owned):
            owned.append((q, near))
    worst = 0
    for q, h in owned:
        n = 0
        for u in (i / 8 for i in range(9)):
            x, y, z = (cam[0][j] + (cam[-1][j] - cam[0][j]) * u for j in (1, 2, 3))
            there = [p for p in heads if _head_state(x, y, z, p, asp)[0] == "whole"]
            n += bool(h and there) and (h["r"] < 1.5 * max(p["r"] for p in there) or max(abs(q[0] - x), abs(q[1] - y)) > 0.5 / z) and abs(h["at"][0] - x) * z > 0.5 and abs(q[0] - x) < 0.5 / z + 0.8 * q[2] and abs(q[1] - y) < 0.5 / z + 0.8 * q[2] * asp
        worst = max(worst, n)
    return float(worst > 1)


HAPPENS, HAPPENS_TALL = 3.0, 2.4      # and so long without anything that moves the bodies or the light: a new view of a held pose is "a still being zoomed" (a stranger, 1 Jan 2027)
HOLD_MOST, HOLD_MOST_TALL = 4.0, 2.8      # so long a painting may stand without a deed, a thing not seen before, or an event of its own


def _news(shots, places, deeds=False):
    """The seconds at which this painting gives a viewer something new: somebody or something shown near for the first time, a blow, a second pose. deeds = only what moves somebody or the light."""
    things = [(h["who"], h["at"], h["r"]) for h in places["heads"]] + [(f"{g}{n}", q[:2], q[2]) for g in ("hands", "lights", "floats", "hangs") for n, q in enumerate(places.get(g) or [])]
    seen, out = {}, [0.0]
    for i, s in enumerate(shots):
        n = (shots[i + 1]["at"] if i + 1 < len(shots) else s["at"] + 1.5) - s["at"]
        for u, k in ((0.0, s["cam"][0]), (0.6, s["cam"][-1])):
            for who, at, r in () if deeds else things:
                big = r * k[3] if abs(at[0] - k[1]) < 0.4 / k[3] and abs(at[1] - k[2]) < 0.4 / k[3] else 0.0
                if big >= 0.09 and big > 1.5 * seen.get(who, 0.0):
                    out.append(s["at"] + u * n)
                seen[who] = max(big, seen.get(who, 0.0))
        out += [s["at"] + h[0] for h in s.get("hits") or () if h[1] >= 0.3] + ([s["at"] + s["to"]["t"]] if s.get("to") else []) + [s["at"] + t for t in s.get("event") or ()]
    return sorted(out)


def _great_deeds(shots, secs, places, ans, words, asp, z_max, seed):
    """What the words name as happening is drawn happening: the thing changes, the force runs, the great thing leaves or comes. Each in every shot it lasts through, by one clock, and where it happens the picture shows it."""
    heads, great = places["heads"], places.get("great")
    at_word = lambda w: _resolve_land_sec({"words": words}, {"land": w}, secs) if w else None
    span = lambda i: (shots[i]["at"], shots[i + 1]["at"] if i + 1 < len(shots) else secs)
    of = lambda t: max(i for i, s in enumerate(shots) if s["at"] <= t + 1e-6)
    main = heads[0] if heads else None

    def look(i, sees, tries):
        """Shot i shows it: its own view where that does, else the first of these that cuts nobody and is another view than its neighbours."""
        s = shots[i]
        if sees(s["cam"][0]) and sees(s["cam"][-1]):
            return True
        clean = lambda k: not (_cut_heads_count(k, heads, asp) or _headless(k, heads, asp))
        prev = shots[i - 1]["cam"] if i else None
        ends = [None] + ([_clamp_cam_key([1.0, k[1], k[2], k[3] * m, 0.0, "lin"], asp, z_max) for k in [prev[-1]] for m in (1.3, 1.5, 0.75)] if prev else [])
        def _after(i, last):      # where the cut after it would show the same view, that one begins elsewhere
            if i + 1 >= len(shots) or _differs(last, shots[i + 1]["cam"][0]):
                return True
            nxt = shots[i + 1]["cam"]
            for c in [_opposite_cam(nxt)] + [[_clamp_cam_key([nxt[0][0], nxt[0][1], nxt[0][2], nxt[0][3] * m, *nxt[0][4:]], asp, z_max), *nxt[1:]] for m in (0.7, 1.4)]:
                if all(clean(k) for k in c) and _differs(last, c[0]) and (i + 2 >= len(shots) or _differs(c[-1], shots[i + 2]["cam"][0])):
                    shots[i + 1]["cam"] = c
                    return True
            return False

        for end in ends:      # where the cut before it would show the same size again, the shot before it ends nearer
            for c in tries:
                c = [_clamp_cam_key([float(n), *k, 0.0, "io" if not n else "lin"], asp, z_max) for n, k in enumerate(c)]
                if all(sees(k) and clean(k) for k in c) and not _stray(c, places, asp) and (not i or _differs(end or prev[-1], c[0])) and (end is None or clean(end)) and _after(i, c[-1]):
                    if end:
                        prev[-1] = end
                    s["cam"], s["whip"] = c, 0
                    return True
        return False

    def lasts(t0, t1, add):
        for i in range(len(shots)):
            a, b = span(i)
            if t0 < b and t1 > a:
                add(shots[i], a)
        k = of(t0)
        shots[k].setdefault("event", []).append(round(t0 - shots[k]["at"], 4))

    tw = at_word(great["word"]) if great and great["goes"] in ("lifts", "falls", "sinks", "rises") else None
    if tw is not None:
        x, y, rx, ry = great["at"]
        t0, t1 = {"lifts": (tw, tw + 1.7), "falls": (tw - 0.6, tw + 0.3)}.get(great["goes"], (tw, tw + 2.2))
        t0, t1 = max(0.0, min(t0, secs - 0.9)), min(t1, secs)
        up = -1 if great["goes"] in ("lifts", "rises") else 1
        hands = [d["hand"] for d in places.get("does") or () if d.get("hand")]
        for s in shots:
            r0, r1 = round(t0 - s["at"], 4), round(t1 - s["at"], 4)
            s["leaves"] = {"at": great["at"], "goes": great["goes"], "t0": r0, "t1": r1, "hands": hands, "else": [_act_pull((x, y), (rx * 1.15, ry * 1.15 / asp), 0.0, 0.03 * up * asp, ["go", r0, r1, "io"], core=0.35)]}
        places["great"] = {**great, "goes": "gone"}      # it does nothing else in this scene
        i = of(min(secs - 0.05, t0 + 0.3))
        sees = lambda k: min(y + ry, k[2] + 0.5 / k[3]) - max(y - ry, k[2] - 0.5 / k[3]) > 0.25 / k[3] and k[3] < 1.9
        look(i, sees, [[(0.5, 0.5, 1.12), (0.5, 0.5, 1.0)], [(0.5, 0.45, 1.3), (0.5, 0.42, 1.12)], [(0.5, 0.5, 1.0), (0.5, 0.42, 1.18)]])
        k = of(t0)
        shots[k].setdefault("event", []).append(round(t0 - shots[k]["at"], 4))
        end = t1 if great["goes"] == "falls" else t0 + 0.1
        k = of(min(end, secs - 0.1))
        h = round(min(end, secs - 0.1) - shots[k]["at"], 4)
        shots[k]["hits"] = sorted([*(shots[k].get("hits") or []), [h, 0.5 if great["goes"] == "falls" else 0.3]])
        shots[k]["fx"].append(_fx_burst((_clamp(x, 0.05, 0.95), _clamp(y + ry * 0.9, 0.05, 0.95)), h, 60, 90 if great["goes"] == "lifts" else -90, 150, 0.3, 0.6, 7, COL_SPRAY if ans.get("air") in ("rain", "spray", "snow") else COL_DUST, 1.0, wide=min(0.6, 1.4 * rx), seed=_seed_int(seed) % 900))
    run = ans.get("runs")
    tw = at_word(run["word"]) if run else None
    who = next((h for h in heads if run and h["who"].casefold() == run["who"].casefold()), main)
    if tw is not None and (run["path"] or who):
        t0 = min(tw, secs - 1.0)
        t1 = min(secs, t0 + 1.9)
        f = {"k": "run", "col": FORCES[run["of"]], "th": 0.011, **({"path": run["path"]} if run["path"] else {"at": [*who["at"], who["r"]], "A": round(1 / asp, 5), "rounds": 2.2})}
        if who and not run["path"]:
            body = lambda k: _head_state(k[1], k[2], k[3], who, asp)[0] == "whole" and 0.5 / k[3] - abs(k[1] - who["at"][0]) > 1.6 * who["r"]
            c = lambda z: (who["at"][0], who["at"][1] + 1.6 * who["r"] * asp, z)
            look(of(min(secs - 0.05, t0 + 0.4)), body, [[c(m * 0.16 / who["r"]), c(m * 0.16 / who["r"] * 1.1)] for m in (1.0, 0.8, 1.25, 0.65)] + [[(0.5, 0.5, 1.1), (0.5, 0.5, 1.0)]])
        lasts(t0, t1, lambda s, a: s["fx"].append({**f, "t0": round(t0 - a, 4), "t1": round(t1 - a, 4)}))
    show = ans.get("shows")
    tw = at_word(show["word"]) if show else None
    if tw is not None:
        named = at_word(show["what"].split()[-1]) if show["what"] else None
        till = at_word(show["till"])
        t0 = min(tw, secs - 0.9)
        t1 = min(secs - 0.25, max(t0 + 0.7, till + 0.3 if till is not None else t0 + 1.4))
        i = of(min(t1 - 0.05, t0 + 0.4))
        f = {"k": "gauge", **{k: show[k] for k in ("how", "from", "to", "unit")}, "col": COL_GREEN if show["unit"] == "%" else COL_GOLD}
        if show["at"]:
            x, y, w, h = show["at"][:4]
            sees = lambda k: w * k[3] >= 0.1 and abs(x - k[1]) + w / 2 < 0.48 / k[3] and abs(y - k[2]) + h / 2 < 0.48 / k[3]
            z = min(z_max, NEAR_MAX, 0.22 / w, 0.7 / h)
            near = min(heads, key=lambda q: abs(q["at"][0] - x), default=None)
            mid = [((x + near["at"][0]) / 2, (y + near["at"][1]) / 2, zz) for zz in (z * 0.8, z * 0.65, z * 0.5, min(z, 0.105 / w))] if near else []
            look(i, sees, [[p, (p[0], p[1], p[2] * 1.1)] for p in [*mid, (x, y, z), (x, y, z * 0.8)]])
            lasts(t0, t1, lambda s, a: None)
            for s in shots:      # it stands at its first number before, and at its last one after
                s["fx"].append({**f, "at": show["at"], "t0": round(t0 - s["at"], 4), "t1": round(t1 - s["at"], 4)})
        elif main:
            side = 1 if main["at"][0] < 0.55 else -1
            sees = lambda k: _head_state(k[1], k[2], k[3], main, asp)[0] == "whole" and (main["at"][0] - k[1]) * k[3] * side < -0.08
            tries = [[(main["at"][0] + side * dx / z, main["at"][1] + dy / z, z), (main["at"][0] + side * dx / z, main["at"][1] + dy / z, z * 1.08)] for z in (1.6, 1.4, 1.9, 2.3, 1.2, 1.0) for dx in (0.18, 0.14, 0.22) for dy in (0.1, 0.0, 0.2)]
            if look(i, sees, tries):
                comes = named - 0.1 if named is not None and named < t0 else t0 - 0.35
                comes = max(comes, span(i)[0])
                t0 = max(t0, comes + 0.3)
                k = _mid(shots[i]["cam"])
                place = [round(k[1] + side * 0.24 / k[3], 4), round(k[2] + 0.04 / k[3], 4), round(0.15 / k[3], 4), round(0.15 * 1.75 * asp / k[3], 4), 8 * side]
                shots[i]["fx"].append({**f, "drawn": 1, "at": place, "comes": round(comes - span(i)[0], 4), "t0": round(t0 - span(i)[0], 4), "t1": round(min(t1, span(i)[1] - 0.2) - span(i)[0], 4)})
                shots[i].setdefault("event", []).append(round(max(0.0, t0 - span(i)[0]), 4))


def _crowns(shots, secs, places, asp, z_max):
    """Where the painting holds a whole crown, hat or head of hair, a camera at rest does not cut it: it looks a little higher, and in the last shot, the one people carry away, it goes back as far as that needs."""
    heads = places["heads"]
    for i, s in enumerate(shots):
        last = i == len(shots) - 1
        for n in ((-1,) if len(s["cam"]) == 2 and not last else range(len(s["cam"]))):
            k = s["cam"][n]
            h = max((h for h in heads if h.get("top") is not None and _head_state(k[1], k[2], k[3], h, asp)[0] == "whole"), key=lambda h: h["r"], default=None)
            edge = k[2] - 0.5 / k[3]
            if h is None or h["r"] * k[3] < 0.05 or (edge <= h["top"] - 0.012 and h["top"] > 0.03):
                continue
            low = h["at"][1] + 1.25 * h["r"] * asp      # his chin stays in
            z = min(k[3], 1 / max(0.05, low - h["top"] + 0.03)) if last else k[3]
            z = max(z, 1.06) if h["top"] <= 0.03 else max(z, Z_MIN)      # where it ends at the painting's own edge, what the depth takes away is taken below
            y = min(k[2], max(0.5 / z, h["top"] - 0.015 + 0.5 / z))
            c = _clamp_cam_key([k[0], k[1], y, z, 0.0 if h["top"] <= 0.03 else k[4], *k[5:]], asp, z_max)      # at the painting's own edge not even a tilt: its corners would push the view down
            beside = (i and n in (0, -len(s["cam"])) and not _differs(shots[i - 1]["cam"][-1], c)) or (n in (-1, len(s["cam"]) - 1) and not last and not _differs(c, shots[i + 1]["cam"][0]))
            if c[2] + 0.5 / c[3] >= low and not beside and not _cut_heads_count(c, heads, asp) and not _headless(c, heads, asp):
                s["cam"][n] = c
                if h["top"] <= 0.03:
                    s["par"], s["drift"] = 0.012, 0.0


def _alive(shots, secs, places, asp, z_max, most, often, air, seed):
    """No painting stands longer than `most` without something happening in it: the great thing comes a good way nearer, lightning lights it, or a gust goes through all that hangs. Counted before a picture is drawn."""
    great, turn = places.get("great"), 0
    for _ in range(12):
        gaps = [(a, b, m) for m, d in ((most, False), (often, True)) for T in [[*_news(shots, places, d), secs]] for a, b in zip(T, T[1:]) if b - a > m + 0.32]
        a, b, much = min(gaps, default=(None, None, 0))
        if a is None:
            break
        room = [s["at"] + 0.35 for s in shots if a + 1.2 <= s["at"] + 0.35 <= a + much + 0.3]
        there = lambda s: great and all(min(great["at"][1] + great["at"][3], k[2] + 0.5 / k[3]) - max(great["at"][1] - great["at"][3], k[2] - 0.5 / k[3]) > 0.15 / k[3] for k in (s["cam"][0], s["cam"][-1]))      # it is seen doing it
        room = [t for t in room if there(next(s for s in reversed(shots) if s["at"] <= t))] or room
        t = _snap_t(min(max(room) if room else a + 0.8 * much, b - 0.5))
        i = max(j for j, s in enumerate(shots) if s["at"] <= t + 1e-6)
        s = shots[i]
        at = round(t - s["at"], 4)
        n = (shots[i + 1]["at"] if i + 1 < len(shots) else secs) - s["at"]
        s.setdefault("event", []).append(at)
        turn += 1
        who = _figure(_mid(s["cam"]), places["heads"], asp)
        if who:      # whoever is looked at gives way to it with the whole body, and comes back
            x, y, q = *who["at"], who["r"]
            away = 1 if x > (great["at"][0] if great else 0.5) else -1
            s["acts"].append(_act_pull((x, _clamp(y + 2.2 * q * asp, 0, 1)), (4.2 * q, 5.5 * q), 0.16 * q * away, 0.14 * q * asp, ["pop", round(at + 0.04, 3), 1.1], core=0.45))
        if there(s) and great["goes"] in ("presses", "stays", "falls") and turn <= 3:
            x, y, rx, ry = great["at"]
            f = max(places["heads"], key=lambda h: h["r"], default={"at": [0.5, 0.6]})["at"]
            dx, dy = f[0] - x, (f[1] - y) / asp
            far = math.hypot(dx, dy) or 1.0
            step = 0.032 * 0.65 ** (turn - 1)      # each time a little less: under it nothing may fold
            act = lambda w: {**_act_pull((x, y), (rx * 1.15, ry * 1.15 / asp), step * dx / far, step * dy / far * asp, w, core=0.35), "great": 1}
            s["acts"].append(act(["go", at, round(at + 0.25, 3), "out"]))
            for later in shots[i + 1:]:
                later["acts"].append(act(["on"]))
            s["hits"] = sorted([*(s.get("hits") or []), [at, 0.3]])
            s["fx"].append(_fx_burst((_clamp(x + dx * 0.5, 0.05, 0.95), _clamp(y + ry * 0.9, 0.05, 0.95)), at, 46, 90, 150, 0.22, 0.6, 7, COL_SPRAY if air in ("rain", "spray", "snow") else COL_DUST, 0.9, wide=min(0.5, rx), seed=_seed_int(seed) % 900 + turn))
            continue
        if air == "rain":
            s["fx"].append({**_fx_flash(at, 0.4), "screen": 1})
        lamp = max(places["lights"], key=lambda q: q[2], default=[0.5, 0.06, 0.2])
        wide = min(0.3, max(0.12, lamp[2] * 1.8))
        if not any(math.hypot(h["at"][0] - lamp[0], (h["at"][1] - lamp[1]) / asp) < wide + h["r"] for h in places["heads"]):      # a light never lies over a face: a god was washed yellow (1 Jan 2027)
            s["fx"].append(_fx_glow(lamp[:2], wide, COL_BLUE if air in ("rain", "snow", "spray") else COL_WARM, 0.12, at, round(min(n, at + 1.5), 3), 0.1, 0.6))
        for q in places["hangs"][:4]:
            s["acts"].append(_act_turn(q[:2], (q[0], q[1] - q[2] * asp), (q[2] * 1.1, q[2] * 1.1), 6.0, ["shake", at, round(min(n, at + 1.3), 3)]))
        s["fx"].append(_fx_fall(26, 5, 0.34, 0.26, "line", COL_SPRAY if air in ("rain", "spray", "snow") else COL_DUST, t0=at, seed=_seed_int(seed) % 900 + turn))
    T = [*_news(shots, places), secs]
    return round(max(b - a for a, b in zip(T, T[1:])), 2)


def reach(d, things, asp):
    """What the acting hand reaches for: the nearest of these circles that lies the way the hand points, within four hands of it, else None."""
    if not d.get("hand") or not d.get("joint"):
        return None
    x, y, r = d["hand"][:3]
    dx, dy = x - d["joint"][0], (y - d["joint"][1]) / asp
    far = math.hypot(dx, dy)
    best = None
    for q in things:
        ax, ay = q[0] - x, (q[1] - y) / asp
        n = math.hypot(ax, ay)
        if far > 1e-4 and 0.5 * r < n < 4 * r + q[2] and (ax * dx + ay * dy) / (n * far) > 0.6 and (best is None or n < best[0]):
            best = (n, q)
    return best[1] if best else None


def _hands_in(shots, places, asp, z_max, tall):
    """The hand that acts is the deed. Where its owner's whole head is in view and the hand is cut, and upright also where it is left out, the view goes aside or wider until head and hand are both in it, and what the hand reaches for too where that fits. Faces come first: nobody's head is cut for it."""
    heads = places["heads"]
    whole = lambda k: {h["who"] for h in heads if _head_state(k[1], k[2], k[3], h, asp)[0] == "whole"}
    cut = lambda k, q: not _in_view(k, q, 0.8 * q[2], asp) and abs(q[0] - k[1]) < 0.5 / k[3] + q[2] and abs(q[1] - k[2]) < 0.5 / k[3] + q[2] * asp
    for d in places.get("does") or ():
        h = next((h for h in heads if h["who"].casefold() == d["who"].casefold()), None)
        if h is None or not d.get("hand") or abs(d["hand"][0] - h["at"][0]) + h["r"] + d["hand"][2] > 0.98:
            continue
        hand = d["hand"]
        aim = reach(d, [[q["at"][0], q["at"][1], q["r"]] for q in heads if q is not h] + [q[:3] for q in places.get("lights") or ()], asp)
        for i, s in enumerate(shots):
            cam = s["cam"]
            if s.get("whip") or any(f.get("k") == "gauge" for f in s.get("fx") or ()) or not all(h["who"] in whole(k) for k in (cam[0], cam[-1])):
                continue
            if not any(cut(k, hand) or (tall and h["r"] * k[3] < 0.2 and not _in_view(k, hand, 0.8 * hand[2], asp)) for k in (cam[0], cam[-1])):
                continue
            before, after = shots[i - 1]["cam"][-1] if i else None, shots[i + 1]["cam"][0] if i + 1 < len(shots) else None
            for want in ([hand, aim], [hand]) if aim else ([hand],):
                best = None
                for m in (1.0, 0.93, 0.86, 0.8, 0.74, 0.68, 0.62, 0.56, 0.5):
                    c = []
                    for k in cam:
                        z = max(1.0, k[3] * m)
                        move = []
                        for j, scale in ((1, 1.0), (2, asp)):      # as far aside as the hand needs, and no farther
                            low = max(q[j - 1] + 0.85 * q[2] * scale for q in want) - 0.5 / z
                            high = min(q[j - 1] - 0.85 * q[2] * scale for q in want) + 0.5 / z
                            move.append(min(max(k[j], low), high) if low <= high else (low + high) / 2)
                        c.append(_clamp_cam_key([k[0], move[0], move[1], z, *k[4:]], asp, z_max))
                    if all(_in_view(k, q, 0.8 * q[2], asp) for k in c for q in want) and all(whole(b) >= whole(a) and not _cut_heads_count(b, heads, asp) for a, b in zip(cam, c)) and _differs(before, c[0]) and (after is None or _differs(c[-1], after)):
                        best = c
                        break
                if best:
                    s["cam"] = best
                    break
    acting = [d["hand"] for d in places.get("does") or () if d.get("hand")]
    for q in places.get("hands") or ():      # weaker: what somebody in the picture holds is not cut in half; the view goes a little aside or wider, or stays as it is
        h = min(heads, key=lambda p: math.hypot(p["at"][0] - q[0], (p["at"][1] - q[1]) / asp), default=None)
        if h is None or math.hypot(h["at"][0] - q[0], (h["at"][1] - q[1]) / asp) > 6 * h["r"] or any(math.hypot(o[0] - q[0], o[1] - q[1]) < 0.03 for o in acting):
            continue
        for i, s in enumerate(shots):
            cam = s["cam"]
            if s.get("whip") or not any(cut(k, q) for k in (cam[0], cam[-1])) or not all(h["who"] in whole(k) for k in (cam[0], cam[-1])):
                continue
            held = [o for o in acting if all(_in_view(k, o, 0.8 * o[2], asp) for k in (cam[0], cam[-1]))]
            for m in (1.0, 0.93, 0.86):
                c = []
                for k in cam:
                    z = max(1.0, k[3] * m)
                    e = [max(0.0, abs(q[j - 1] - k[j]) + 0.85 * q[2] * (1.0, asp)[j - 1] - 0.5 / z) for j in (1, 2)]
                    c.append(_clamp_cam_key([k[0], *(k[j] + math.copysign(e[j - 1], q[j - 1] - k[j]) for j in (1, 2)), z, *k[4:]], asp, z_max))
                if all(_in_view(k, o, 0.8 * o[2], asp) for k in c for o in [q, *held]) and all(whole(b) >= whole(a) and not _cut_heads_count(b, heads, asp) for a, b in zip(cam, c)) and (i == 0 or _differs(shots[i - 1]["cam"][-1], c[0])) and (i + 1 == len(shots) or _differs(c[-1], shots[i + 1]["cam"][0])):
                    s["cam"] = c
                    break


def _crown_room(shots, heads):
    """Who rises takes the crown along: no higher than the picture, or the painting itself, holds it."""
    for s in shots:
        for h in heads:
            if h.get("top") is None:
                continue
            k = s["cam"][-1]
            edge = k[2] - 0.5 / k[3]
            if edge > h["top"] + 0.02:      # a near view that does without it
                continue
            room = max(0.004, h["top"] - max(0.0, edge) - 0.01)
            for a in s.get("acts") or []:
                own = a.get("head")
                if a.get("k") == "pull" and own and abs(own[0] - h["at"][0]) + abs(own[1] - h["at"][1]) < 0.01 and a["d"][1] < -room:
                    a["d"] = [a["d"][0], round(-room, 5)]


ASKS = ("begging", "tenderness")      # somebody holds out his hands to somebody: the last close view shows face and hands
FACE_EDGE, FACE_AHEAD = 0.04, 0.10      # so much air a near face keeps at the edge, and so much on the side it looks to


def _close_face(shots, places, asp, z_max, recipe=""):
    """A near view drifts only as far as the whole face keeps its margin, the lean of the body counted, and the room is on the side the face looks to. Where somebody asks or gives, the last near view is as wide as face and hands (the main desk, 1 Jan 2027: a king's eye slid to the edge)."""
    heads, near = places["heads"], []
    for i, s in enumerate(shots):
        k = s["cam"][-1]
        h = max((h for h in heads if abs(h["at"][0] - k[1]) < 0.5 / k[3]), key=lambda h: h["r"], default=None)
        if h and h["r"] * k[3] * max(1.0, asp) >= 0.3 and not s.get("whip") and not s.get("to"):
            near.append((i, h))
    cuts = lambda cam: [_cut_heads_count(k, heads, asp) for k in (cam[0], cam[-1])]
    fits = lambda i, c: (i == 0 or _differs(shots[i - 1]["cam"][-1], c[0])) and (i + 1 == len(shots) or _differs(c[-1], shots[i + 1]["cam"][0]))
    for i, h in near:
        s, (x, y), r = shots[i], h["at"], h["r"]
        was, lips = s["cam"], h.get("mouth") or h.get("lips")
        side = 0 if not lips or abs(lips[0] - x) < 0.2 * r else 1 if lips[0] > x else -1
        lean = [a["d"][0] for a in s.get("acts") or () if a.get("k") == "pull" and math.hypot((x - a["at"][0]) / a["r"][0], (y - a["at"][1]) / asp / a["r"][1]) < 1]
        low, high = x - r + sum(min(0.0, v) for v in lean), x + r + sum(max(0.0, v) for v in lean)

        def view(more):
            a, b = min([low] + [q[0] - 0.8 * q[2] for q in more]), max([high] + [q[0] + 0.8 * q[2] for q in more])
            ahead = [FACE_AHEAD if side == v and not more else FACE_EDGE for v in (-1, 1)]      # a hand held out is itself what lies ahead
            most, out = (1 - sum(ahead)) / (b - a), []
            for share in (0.0, 0.5, 1.0) if most >= 1 else ():      # the same way in; where the view before is too like it, a shorter way at the nearest size
                cam, top = [], max(k[3] for k in was)
                for k in was:
                    z = max(1.0, min(1.0, most / top) * (k[3] + (top - k[3]) * share))
                    cy = max([k[2]] + [q[1] + 0.8 * q[2] * asp - 0.5 / z for q in more])
                    cam.append(_clamp_cam_key([k[0], min(max(k[1], b + ahead[1] / z - 0.5 / z), a - ahead[0] / z + 0.5 / z), cy, z, *k[4:]], asp, z_max))
                out += [cam, [[c[0], *o[1:5], c[5]] for c, o in zip(cam, cam[::-1])]]
            return [c for c in out if all(n <= m for n, m in zip(cuts(c), cuts(was)))]

        hands = [d["hand"] for d in places.get("does") or () if d.get("hand") and d["who"].casefold() == h["who"].casefold()] if recipe in ASKS and i == near[-1][0] else []
        good, face = next((c for c in view(hands) if fits(i, c)), None) if hands else None, view([])
        before = shots[i - 1] if i else None
        if good is None and hands and face and before and not before.get("whip") and not before.get("to") and all(_in_view(k, q, 0.8 * q[2], asp) for k in before["cam"] for q in hands):
            pair = next((c for c in face if _differs(c[-1], before["cam"][0]) and (i < 2 or _differs(shots[i - 2]["cam"][-1], c[0])) and (i + 1 == len(shots) or _differs(before["cam"][-1], shots[i + 1]["cam"][0]))), None)
            if pair:      # face and hands are as wide as the view before: then the face comes first and the hands are the end
                good, before["cam"] = before["cam"], pair
        good = good or next((c for c in face if fits(i, c)), None)
        for go in (0.6, 0.3, 0.1) if good is None and face and before and len(before["cam"]) == 2 and not before.get("whip") and not before.get("to") else ():      # the view before comes less near, so that this one is still a new one
            p, q = before["cam"]
            less = [p, [q[0], *(round(p[j] + (q[j] - p[j]) * go, 4) for j in (1, 2, 3, 4)), q[5]]]
            good = next((c for c in face if _differs(less[1], c[0]) and (i + 1 == len(shots) or _differs(c[-1], shots[i + 1]["cam"][0]))), None)
            if good:
                before["cam"] = less
                break
        s["cam"] = good or was


def _throws(shots, places, asp):
    """The light of a throw starts at the hand that throws, not at the head of the one who throws. A throw: the arm goes out to the side, it is not held up."""
    for d in places.get("does") or ():
        h = next((h for h in places["heads"] if h["who"].casefold() == d["who"].casefold()), None)
        if h is None or not d.get("hand") or not d.get("joint") or d.get("how") not in ("push", "raise") or abs(d["hand"][0] - d["joint"][0]) < abs(d["hand"][1] - d["joint"][1]) / asp:
            continue
        for s in shots:
            mine = [f for f in s["fx"] if f.get("k") in ("ring", "burst", "lines") and f.get("at") and math.hypot(f["at"][0] - h["at"][0], (f["at"][1] - h["at"][1]) / asp) < 1.2 * h["r"]]
            if any(f["k"] == "ring" for f in mine) and _in_view(s["cam"][-1], d["hand"], 0, asp):
                for f in mine:
                    f["at"] = [round(v, 4) for v in d["hand"][:2]]


def _vary(shots, heads, asp, keep_first=False, before=()):
    """Never three cuts in a row with the camera going the same way: one of them goes the other way through the same two views. Not one in which something happens that needs its end."""
    n = len(shots)
    for i in range(n):
        way = ([*before][-2:] + [cam_direction(s["cam"]) for s in shots[:i + 1]])[-3:]      # the scene before it counts too
        if len(way) < 3 or len(set(way)) > 1:
            continue
        free = [k for k in (i - 1, i, i - 2) if k >= 0 and len(shots[k]["cam"]) >= 2 and not (keep_first and k == 0) and not any(f.get("k") == "gauge" for f in shots[k].get("fx") or ())]
        free.sort(key=lambda k: k == n - 1)      # the last one keeps its end as long as another can turn
        fits = lambda k, c: (k == 0 or _differs(shots[k - 1]["cam"][-1], c[0])) and (k == n - 1 or _differs(c[-1], shots[k + 1]["cam"][0]))
        turned = [(k, c) for k in free for c in [_opposite_cam(shots[k]["cam"])] if cam_direction(c) != way[0]]
        best = next(((k, c) for k, c in turned if fits(k, c)), turned[0] if turned else None)
        if best:
            shots[best[0]]["cam"] = best[1]


WAY_S = 2.0      # 2 Jan 2027: a shot that stands longer goes no farther than one of so many seconds: else it ends too near a big head, or on the view another shot of the scene has


def _going(shots, secs, places, asp, z_max, quiet):
    """The camera is always on its way, never so slow that the picture stands and never so fast that nobody can read it. A way that would cut a head, or show the cut before or after it as the same view, is not taken."""
    heads, least = places["heads"], 0.6 if quiet else 1.0
    pace = lambda a, b, n: math.hypot(math.log(b[3] / a[3]) / 0.13, math.hypot(b[1] - a[1], b[2] - a[2]) * math.sqrt(a[3] * b[3]) / 0.10) / n
    whole = lambda k: {h["who"] for h in heads if _head_state(k[1], k[2], k[3], h, asp)[0] == "whole"}
    for i, s in enumerate(shots):
        cam, n = s["cam"], (shots[i + 1]["at"] if i + 1 < len(shots) else secs) - s["at"]
        if len(cam) != 2 or n < 0.6 or s.get("whip"):
            continue
        a, b = cam
        before, after = shots[i - 1]["cam"][-1] if i else None, shots[i + 1]["cam"][0] if i + 1 < len(shots) else None
        ok = lambda p, q: not any(_cut_heads_count(k, heads, asp) or _headless(k, heads, asp) for k in (p, q)) and whole(q) >= whole(b) and whole(p) >= whole(a) and (before is None or _differs(before, p)) and (after is None or _differs(q, after)) and max(_faceless(p, places.get("crowd")), _faceless(q, places.get("crowd"))) <= max(_faceless(a, places.get("crowd")), _faceless(b, places.get("crowd"))) and _stray([p, q], places, asp) <= _stray(cam, places, asp)
        other = shots[0]["cam"] if i and i + 1 == len(shots) else shots[-1]["cam"] if i == 0 and len(shots) > 1 else None
        again = lambda w: bool(other) and (_again(w, other) if i else _again(other, w))      # the last shot is never the first one again
        now, m_s = pace(a, b, n), min(n, WAY_S)
        if pace(a, b, m_s) < least:
            now = pace(a, b, m_s)
            far = math.exp(0.13 * least * m_s)
            side = 0.10 * least * m_s / a[3]
            sign = 1 if b[3] >= a[3] else -1
            ways = [(a, [b[0], b[1], b[2], a[3] * far ** m, *b[4:]]) for m in (sign, -sign)] + [([a[0], a[1], a[2], b[3] / far ** sign, *a[4:]], b)] + [(a, [b[0], a[1] + d * side, a[2], *b[3:]]) for d in (1, -1)] + [(a, [b[0], a[1], a[2] + d * side, *b[3:]]) for d in (-1, 1)]
            z, h0, h1 = a[3] * far, 0.5 / a[3], 0.5 / (a[3] * far)
            ways += [(a, [b[0], a[1] + dx * (h0 - h1), a[2] + dy * (h0 - h1), z, *b[4:]]) for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1))]      # nearer along an edge, where somebody stands there
            ways = [[_clamp_cam_key(list(k), asp, z_max) for k in w] for w in ways]
            best = max((w for w in ways if ok(*w) and (again((a, b)) or not again(w))), key=lambda w: min(least, pace(*w, m_s)), default=None)
            if best and pace(*best, m_s) > now + 0.1:
                s["cam"] = best
        elif now > 2.6:
            f = 2.6 / now
            p = _clamp_cam_key([a[0], *(b[j] + (a[j] - b[j]) * f for j in (1, 2)), b[3] * (a[3] / b[3]) ** f, *a[4:]], asp, z_max)
            if ok(p, b):
                s["cam"] = [p, b]


def _fresh(cam, before, places, asp, z_max, prev, says=None, hand=None, last=False, even=None):
    """A view more than half empty, or one the scene has had already, goes nearer, farther, aside or to somebody else, by as little as will do. What cannot be had stays as it is; nobody is cut, whoever speaks or acts stays in it."""
    heads, things = places["heads"], [q for g in ("lights", "floats", "hands") for q in places.get(g) or []]
    empty = lambda c: max(0.0, max(even(k) for k in (c[0], c[-1])) - EVEN_MOST) if even else 0.0
    bad = lambda c: 1.5 * _stray(c, places, asp) + round(_twice(c, before, heads, asp), 2) + round(4 * empty(c), 2) + 2 * max(_faceless(k, places.get("crowd")) for k in (c[0], c[-1]))
    was = bad(cam)
    if was <= 0.02:
        return cam
    k0, top = _mid(cam), max(k[3] for k in cam)
    whole = lambda c: [h["who"] for h in heads if all(_head_state(k[1], k[2], k[3], h, asp)[0] == "whole" for k in (c[0], c[-1]))]
    had = whole(cam)
    need = [says["who"]] if says and says["who"] in had else []
    held = bool(hand) and all(_in_view(k, hand, 0.8 * hand[2], asp) for k in (cam[0], cam[-1]))
    own = [q for q in things if _in_view(k0, q[:2], 0.0, asp)]
    was_again = bool(before) and last and _again(cam, before[0])
    zs = [k0[3] * m for m in (1.0, 1.15, 1.3, 1.5, 1.7, 2.0, 2.5, 0.85, 0.7, 0.6, 0.5)] + [_mid(b)[3] * m for b in before for m in (TWICE_Z + 0.02, 1 / (TWICE_Z + 0.02))]
    spots = [(k0[1] + dx, k0[2] + dy, 0.0) for dx in (0, -0.06, 0.06, -0.13, 0.13, -0.22, 0.22, -0.34, 0.34) for dy in (0, -0.07, 0.07, -0.16, 0.16, -0.28, 0.28)]
    if not need and not held:
        spots += [(h["at"][0] + dx, h["at"][1] + dy, 0.3) for h in heads for dx in (0, -0.06, 0.06) for dy in (0, 0.06)] + [(q[0], q[1], 0.45 if heads else 0.1) for q in things]
    def airy(k):      # hair, hat or crown of whoever it is about has room too
        f = _figure(k, heads, asp)
        return f is None or 0.5 / k[3] - abs(f["at"][0] - k[1]) >= 1.5 * f["r"]

    best = (was - 0.1, 9.0, None)      # a change is made only where it helps
    for z in zs:
        z = _clamp(z, Z_MIN, min(z_max, NEAR_MAX))
        for x, y, more in spots:
            c = [_clamp_cam_key([k[0], x + (k[1] - k0[1]) * k0[3] / z, y + (k[2] - k0[2]) * k0[3] / z, _clamp(z * k[3] / k0[3], Z_MIN, min(z_max, NEAR_MAX)), *k[4:]], asp, z_max) for k in cam]
            v = bad(c)
            cost = more + math.hypot(c[0][1] - cam[0][1], c[0][2] - cam[0][2]) + 0.35 * abs(math.log(z / k0[3]))
            if (v, cost) >= best[:2] or v > best[0]:
                continue
            if any(_cut_heads_count(k, heads, asp) or _headless(k, heads, asp) or _child_adult_violation(k, heads, asp) for k in c) or (prev is not None and not _differs(prev, c[0])):
                continue
            if not all(airy(k) for k in (c[0], c[-1])) and all(airy(k) for k in (cam[0], cam[-1])):
                continue
            seen = whole(c)
            if (had and not seen) or any(w not in seen for w in need) or (last and heads and not seen) or (last and not was_again and before and _again(c, before[0])):
                continue
            if held and not all(_in_view(k, hand, 0.8 * hand[2], asp) for k in (c[0], c[-1])):
                continue
            if not seen and own and not any(_in_view(k, q[:2], 0.0, asp) for q in things for k in (c[-1],)):
                continue
            best = (v, cost, c)
    return best[2] or cam


def _other_end(first, focus, places, asp, z_max, prev, shown=(), deed=False):
    """A last shot that is not the first one over again: the other person, or nearer, or what changed, or the whole."""
    heads, (d, owner) = places["heads"], _actor(places)
    tries = [(h, _nearer(_near_cam(h["at"], 1.5, 1.62), h, asp, z_max)) for h in heads if focus is None or h["who"] != focus["who"]][:2]
    seen = [q for q in tries if q[0]["who"] in shown]
    tries = [q for q in tries if q[0]["who"] not in shown]
    if deed and d and d["hand"]:      # the deed itself stands at the end: near enough for the hand and its owner's face
        c = _shows([_cam_key(0.0, *d["hand"][:2], NEAR_MAX), _cam_key(1.0, *d["hand"][:2], NEAR_MAX)], d, owner, asp, z_max)[0]
        tries.insert(0, (owner, [_clamp_cam_key([0.0, *c[0][1:3], c[0][3] * 0.92, 0.0, "io"], asp, z_max), c[1]]))
        tries.insert(1, (owner, _wide_cam(1.15, 1.0)))      # or the whole of it: a face alone would leave out what the hands do
    if focus:
        z = min(z_max, max(k[3] for k in first) * 1.5)
        tries.append((focus, [_cam_key(0.0, *focus["at"], z * 0.94), _cam_key(1.0, *focus["at"], z)]))
    hand = _hand_view(d, places, asp, z_max) if d and d["hand"] else None
    if hand:
        tries.append((None, hand))
    tries += [(None, _near_cam(q[:2], 1.55, 1.7)) for q in places["lights"][:1]]
    tries += seen
    tries.append((None, _wide_cam(1.1, 1.0)))
    for h, c in tries:
        if c is hand:
            if not _again(c, first) and _differs(prev, c[0]):
                return h, c
            continue
        c = [_clamp_cam_key(k, asp, z_max) for k in c]
        c = [_safe_key(k, heads, asp, z_max, prev_end=prev if i == 0 else None, need_diff=i == 0, focus_head=h) for i, k in enumerate(c)]
        if not _again(c, first) and _differs(prev, c[0]) and not any(_cut_heads_count(k, heads, asp) for k in c):
            return h, c
    return None


def _schedule_blinks(shots, starts, durs, heads, asp, seed, marks=()):
    """Law 6: faces larger than 1/6 of frame height blink every 2.5 to 4.0 s, never on a hit."""
    if not heads:
        return
    r = _rng(seed, "blink")
    total = sum(durs)
    great = [starts[i] + float(ht[0]) for i, sh in enumerate(shots) for ht in sh.get("hits") or ()] + [float(m["t"]) for m in marks]
    for h in heads:
        t = r.uniform(0.35, min(BLINK_MAX_S, max(0.5, total - BLINK_DUR_S)))
        while t + BLINK_DUR_S <= total + 1e-6:
            si = 0
            for i in range(len(starts)):
                if starts[i] <= t < starts[i] + durs[i]:
                    si = i
                    break
            placed = False
            # Try preferred shot first, then nudging clear of hits/cut boundaries
            for cand_i in [si] + [j for j in range(len(shots)) if j != si]:
                sh = shots[cand_i]
                z = max(float(k[3]) for k in sh["cam"])
                if 2.0 * h["r"] * z * asp <= BLINK_HEAD_MIN_H:
                    continue
                hi = durs[cand_i] - BLINK_DUR_S - 0.02
                if hi < 0.04:
                    continue
                base = _clamp(t - starts[cand_i], 0.04, hi)
                offsets = (0.0, 0.3, -0.3, 0.55, -0.55, 0.85, -0.85, 1.2, -1.2)
                for off in offsets:
                    lt = _snap_t(_clamp(base + off, 0.04, hi))
                    if lt + BLINK_DUR_S > durs[cand_i] + 1e-6:
                        continue
                    hit_near = any(abs(starts[cand_i] + lt - q) < BLINK_HIT_CLEAR_S for q in great)
                    if not hit_near and all(abs(lt - bt) > 0.4 for bt in sh["blink"]):
                        sh["blink"].append(lt)
                        placed = True
                        break
                if placed:
                    break
            t += r.uniform(BLINK_MIN_S, BLINK_MAX_S)
    for sh, st, d in zip(shots, starts, durs):      # 2 Jan 2027: a close face that stands over STANDS_S blinks once in that shot, never on a hit
        close = any(2.0 * h["r"] * max(float(k[3]) for k in sh["cam"]) * asp > BLINK_HEAD_MIN_H for h in heads)
        if close and d > STANDS_S and not sh["blink"]:
            sh["blink"] += [t for t in (_snap_t(d * q) for q in (0.55, 0.3, 0.8)) if not any(abs(st + t - q) < BLINK_HIT_CLEAR_S for q in great)][:1]
        sh["blink"].sort()


RINGS = ("blow", "magic")      # a ring of light is a blow or magic; around a surprised head it means nothing
RINGLESS = frozenset(("disbelief", "crowd_reacts", "fear_dark", "reveal_behind", "chase", "arrival", "towering", "joke_dry", "quiet_talk", "begging", "stare", "tenderness", "grief", "loneliness", "time_passes", "hiding", "last_look", "map_plan", "door"))
FACE_GLOW = 0.5      # a light laid on a face has so much of its strength: more, and the face is washed out


SHOTS_MOST = 4
REVEAL_RECIPES = frozenset(("reveal_behind", "thing_found", "arrival", "towering", "last_look"))      # one picture stands at them


def _another(old, heads, first):
    """One shot more than the recipe has: the same picture, but somebody else from near (or the whole again where nobody else is), and nothing of the deed."""
    near, f = min(float(k[3]) for k in old["cam"]) >= 1.35, old.get("_focus_head")
    others = [h for h in heads if f is None or h["who"] != f["who"]]
    if near and f is None and heads and first:
        others = heads[1:]      # the first one is shown by the shot itself
    new = copy.deepcopy(old)
    if others:
        new["cam"], new["_focus_head"] = _near_cam(others[0]["at"], 1.62, 1.46), others[0]
    elif near:
        new["cam"], new["_focus_head"] = _wide_cam(1.08, 1.0), None
    else:
        new["cam"] = _opposite_cam(new["cam"])
    new["hits"], new["rumble"], new["whip"], new["_mark_kind"], new["to"] = [], [], 0, None, None
    new["fx"] = [x for x in new["fx"] if x.get("k") not in ("flash", "ring", "burst", "lines", "bolt")]
    return new


EYE_GLOW = 0.3
FACE_LIGHT, WATER_LIGHT, SKY = 0.12, 0.28, 0.4     # light laid over a lit thing stays small: on a face or the moon (a light the reader named in the sky), and on water


def _small_glow(f, places, asp):
    x, y = f["at"][0], f["at"][1]
    if any(math.hypot(x - h["at"][0], (y - h["at"][1]) / asp) < h["r"] * 1.3 for h in places["heads"]):
        f["a"] = round(min(float(f.get("a", 0.4)) * FACE_GLOW, FACE_LIGHT), 3)
        f["r"] = round(min(float(f["r"]), EYE_GLOW * min(h["r"] for h in places["heads"] if math.hypot(x - h["at"][0], (y - h["at"][1]) / asp) < h["r"] * 1.3)), 4)      # a glow in the eyes never lights the whole face
    elif y < SKY and any(math.hypot(x - q[0], (y - q[1]) / asp) < q[2] for q in places["lights"]):
        f["a"] = round(min(float(f.get("a", 0.4)), FACE_LIGHT), 3)
    elif any(((x - w[0]) / w[2]) ** 2 + ((y - w[1]) / w[3]) ** 2 <= 1 for w in places["water"]):
        f["a"] = round(min(float(f.get("a", 0.4)), WATER_LIGHT), 3)
    return f


def _finalize_shots(raw_shots, places, secs, lands, seed, tall=False, quiet=False, last_dirs=(), loud=False, even=None, fewest=2, most=SHOTS_MOST, reveal=False, beats=(), starts=(), calls=()):
    """Apply all 10 laws to a recipe's draft shots and emit contract shots + marks."""
    asp = _asp(tall)
    z_max = _z_max(places, tall)
    heads = places["heads"]
    r = _rng(seed, "finalize")

    # Decide durations obeying Law 1 and Law 7. Never more shots than before 2 Jan 2027, when every shot of the draft was shown: a word may move a cut onto itself, it never adds one (the owner: pictures changing fast are a slideshow)
    most = min(most, max(math.ceil(secs / WAS_MAX_S - 1e-6), min(len(raw_shots) or 1, SHOTS_MOST, int(secs / (CALM_MIN_S if quiet else SHOT_MIN_S) + 1e-6)))); fewest = min(fewest, most)
    marked = next((i for i, sh in enumerate(raw_shots) if sh.get("_mark_kind") in MARK_KINDS), None) if not quiet else None
    durs, land_idx = _timing_plan(secs, beats, lands, starts, quiet, fewest, most, TALL_MAX_S if tall else SHOT_MAX_S, reveal, seed, calls)

    # Match shot list length to durs
    pool = [copy.deepcopy(x) for x in raw_shots] if raw_shots else [_shot(_wide_cam())]
    while len(pool) < len(durs):
        pool.append(_another(pool[-1], heads, len(pool) == 1))
    if marked is not None and land_idx is not None and marked != land_idx and marked < len(pool):
        pool[marked], pool[land_idx] = pool[land_idx], pool[marked]      # the word comes in another shot: the deed's shot goes there
    pool = pool[:len(durs)]

    starts = []
    acc = 0.0
    for d in durs:
        starts.append(round(acc, 4))
        acc += d

    # Clamp cameras & enforce Laws 1, 2, 3, 8 (directions), 10 (child/adult)
    dir_hist = list(last_dirs or ())[-2:]
    alt_dirs = ["in", "out", "right", "left", "up", "down"]
    prev_end = None
    out_shots = []
    marks = []

    doer, owner = _actor(places)
    n = len(durs)
    ends = [starts[i] + durs[i] for i in range(n)]
    of = lambda i: (_speaker(heads, starts[i], ends[i]) if min(k[3] for k in pool[i]["cam"]) >= 1.35 else None) or pool[i].get("_focus_head")
    fits = lambda i: owner is None or of(i) is None or of(i)["who"] == owner["who"]
    main = land_idx if land_idx is not None and lands is not None and (fits(land_idx) or n == 1) else next((i for i in [*range(1, n), 0] if fits(i)), n - 1)
    first, shown_who, idle = None, [], []

    for i, (sh, st, dur) in enumerate(zip(pool, starts, durs)):
        fhead = sh.get("_focus_head")
        cam = [list(k) for k in (sh.get("cam") or _wide_cam())]
        says = _speaker(heads, st, st + dur) or (_told(heads, st, st + dur) if i != main or n == 1 else None)
        if says is not None and min(k[3] for k in cam) >= 1.35 and (fhead is None or fhead["who"] != says["who"]) and sh.get("_mark_kind") is None:
            fhead = says      # whoever speaks is looked at
            cam = [[k[0], says["at"][0], says["at"][1], *k[3:]] for k in cam]
        if i == 0 and fhead is None and heads and min(k[3] for k in cam) >= 1.35:
            fhead = heads[0]      # a scene never opens on a hand or a post: first somebody
            cam = [[k[0], fhead["at"][0], fhead["at"][1], *k[3:]] for k in cam]
        cam = [_clamp_cam_key(k, asp, z_max) for k in _nearer(cam, fhead, asp, z_max)]
        if len(cam) < 2:
            cam = [cam[0], _clamp_cam_key([1.0, cam[0][1], cam[0][2], min(z_max, cam[0][3] * 1.08), cam[0][4], "io"], asp, z_max)]
        cam[0][0] = 0.0
        cam[-1][0] = 1.0

        # Avoid 3 equal camera directions in a row
        cur_dir = cam_direction(cam)
        if len(dir_hist) >= 2 and dir_hist[-1] == dir_hist[-2] == cur_dir:
            for cand_dir in alt_dirs:
                if cand_dir != cur_dir:
                    trial = _shift_cam_dir(cam, cand_dir, asp, z_max)
                    if cam_direction(trial) != cur_dir:
                        cam = trial
                        cur_dir = cam_direction(cam)
                        break

        # Safe camera key projection (Laws 1, 2, 3, 10)
        safe_cam = []
        for ki, k in enumerate(cam):
            need_diff = (ki == 0 and i > 0 and prev_end is not None)
            sk = _safe_key(k, heads, asp, z_max, prev_end=prev_end if need_diff else None, need_diff=need_diff, focus_head=fhead)
            if ki == 0 and i > 0 and prev_end is not None and not _differs(prev_end, sk):
                # Force a contrasting zoom/pan from the previous shot's end key
                target_z = Z_MIN if prev_end[3] >= 1.32 else _clamp(max(1.42, prev_end[3] * 1.38), Z_MIN, z_max)
                alt_k = _cam_key(0.0, sk[1], sk[2], target_z, sk[4], sk[5])
                sk = _safe_key(alt_k, heads, asp, z_max, prev_end=prev_end, need_diff=True, focus_head=fhead)
            safe_cam.append(sk)
        # Keep direction non-repeating after safety clamp
        cur_dir = cam_direction(safe_cam)
        if len(dir_hist) >= 2 and dir_hist[-1] == dir_hist[-2] == cur_dir:
            # Flip endpoints gently inside the safe zoom range
            flipped = _opposite_cam(safe_cam)
            if cam_direction(flipped) != cur_dir and _cut_heads_count(flipped[0], heads, asp) == 0:
                safe_cam = flipped
                cur_dir = cam_direction(safe_cam)
            else:
                safe_cam[-1] = _clamp_cam_key(
                    [1.0, safe_cam[-1][1], safe_cam[-1][2], Z_MIN if safe_cam[0][3] > 1.25 else min(z_max, safe_cam[0][3] + 0.14), safe_cam[-1][4], "io"],
                    asp, z_max,
                )
                cur_dir = cam_direction(safe_cam)

        by_hand = False
        # Somebody acts with the body in every scene, and it is seen; the last shot is never the first one again
        if i == main:
            shown, moved = _shows(safe_cam, doer, owner, asp, z_max)
            clean = lambda c: not any(_cut_heads_count(k, heads, asp) for k in c)
            if moved and not clean(shown):      # somebody else would be cut in two: a little aside, or a little wider
                own = lambda k: _in_view(k, doer["hand"], 0.8 * doer["hand"][2], asp) and (owner is None or _head_state(k[1], k[2], k[3], owner, asp)[0] == "whole")
                shown = next((c for m in (1.0, 1.1, 1.2, 1.3, 0.92, 0.84, 0.76, 0.68) for dx in (0.0, -0.02, 0.02, -0.04, 0.04, -0.07, 0.07, -0.1, 0.1) for dy in (0.0, 0.02, -0.02, 0.05, -0.05) for c in [[_clamp_cam_key([k[0], k[1] + dx, k[2] + dy, max(Z_MIN, k[3] * m), 0.0, k[5]], asp, z_max) for k in shown]] if clean(c) and own(c[0]) and own(c[-1])), shown)
            if moved and (i == 0 or _differs(prev_end, shown[0])):
                safe_cam = shown
            elif moved:      # so wide it would be the last shot again: the hand itself
                hand = _hand_view(doer, places, asp, z_max)
                far = next((c for m in (0.72, 0.6, 0.5) for c in [[_clamp_cam_key([k[0], k[1], k[2], max(Z_MIN, k[3] * m), 0.0, k[5]], asp, z_max) for k in shown]] if _differs(prev_end, c[0]) and not any(_cut_heads_count(k, heads, asp) for k in c)), None)
                if far:
                    safe_cam = far
                elif hand and _differs(prev_end, hand[0]):
                    safe_cam, by_hand = hand, True
                else:      # the camera stays where the hand is seen
                    k = next((k for k in safe_cam if _in_view(k, doer["hand"], 0.9 * doer["hand"][2], asp)), None)
                    if k and not _in_view(safe_cam[-1], doer["hand"], 0.9 * doer["hand"][2], asp) and (i == 0 or _differs(prev_end, k)):
                        safe_cam = [_cam_key(0.0, *k[1:5], "io"), _clamp_cam_key([1.0, k[1], k[2], k[3] / 1.05, k[4], "io"], asp, z_max)]
        if i == n - 1 and n > 1 and first is not None and _again(safe_cam, first):
            other = _other_end(first, fhead or (_speaker(heads, 0, secs) or (heads[0] if heads else None)), places, asp, z_max, prev_end, shown_who, i == main)
            if other:
                fhead, safe_cam = other
                by_hand = fhead is None
        safe_cam = safe_cam if by_hand else _foreheads(safe_cam, heads, asp, z_max, bool(sh.get("hits")) or i == land_idx)
        if i == n - 1 and n > 1 and heads and not any(_head_state(*safe_cam[-1][1:4], h, asp)[0] == "whole" for h in heads):      # a hand under half a face is no ending
            face = _last_face(first, prev_end, places, asp, z_max)
            if face:
                fhead, safe_cam = face
                by_hand = False
        bare = lambda c: max(_faceless(k, places.get("crowd")) for k in (c[0], c[-1]))
        if bare(safe_cam) > 0:      # a little lower, where whoever is in the picture stays whole: no robes without faces over him
            state = lambda c: [_head_state(k[1], k[2], k[3], h, asp)[0] for k in (c[0], c[-1]) for h in heads]
            lower = [[_clamp_cam_key([k[0], k[1], k[2] + d, *k[3:]], asp, z_max) for k in safe_cam] for d in (0.02, 0.04, 0.06, 0.08, 0.1, 0.13)]
            lower = [c for c in lower if state(c) == state(safe_cam) and bare(c) < bare(safe_cam) - 0.02 and (prev_end is None or _differs(prev_end, c[0]))]
            safe_cam = min(lower, key=bare, default=safe_cam)
        if not by_hand:      # no half empty picture, and never the same look twice in one scene
            new = _fresh(safe_cam, [q["cam"] for q in out_shots], places, asp, z_max, prev_end, says, doer["hand"] if doer and i == main else None, i == n - 1 and n > 1, even)
            if new is not safe_cam:
                safe_cam = _foreheads(new, heads, asp, z_max, bool(sh.get("hits")) or i == land_idx)
                fhead = _figure(_mid(safe_cam), heads, asp) or fhead
        cur_dir = cam_direction(safe_cam)
        if len(dir_hist) >= 2 and dir_hist[-1] == dir_hist[-2] == cur_dir:      # never three the same way: the other way round, else held
            k = safe_cam[0]
            ways = [_opposite_cam(safe_cam), [k, [1.0, *k[1:]]], [k, _clamp_cam_key([1.0, k[1], k[2], k[3] / 1.06, 0.0, "io"], asp, z_max)], [_clamp_cam_key([0.0, k[1], k[2], k[3] / 1.06, 0.0, "io"], asp, z_max), [1.0, *k[1:]]]]
            safe_cam = next((c for c in ways if cam_direction(c) != cur_dir and (c[0] is k or prev_end is None or _differs(prev_end, c[0]))), safe_cam)
            cur_dir = cam_direction(safe_cam)
        if first is None:
            first = safe_cam
        shown_who.append(fhead["who"] if fhead else "")

        dir_hist.append(cur_dir)
        prev_end = safe_cam[-1]

        # Clamp/guard acts (Law 4 + Law 6)
        t_deed = _clamp(lands - st if lands is not None and i == land_idx else dur * 0.35, min(0.3, dur * 0.3), max(0.3, dur - 0.35))
        acts = _unstretched(_guard_acts([*_body_acts(places, asp, t_deed, dur, i == main, seed, safe_cam[-1][3] * (1.5 if by_hand else 1.0)), *(sh.get("acts") or [])], asp, dur, heads), asp)
        acts = _paced(_enforce_mouths(acts, heads, st, st + dur), max(k[3] for k in safe_cam), dur)

        # Clamp fx times into shot
        fx = []
        for f in sh.get("fx") or ():
            fc = copy.deepcopy(f)
            if fc.get("k") == "glow": fc = _small_glow(fc, places, asp)
            if "t" in fc:
                if isinstance(fc["t"], list):
                    fc["t"] = [_snap_t(_clamp(x, 0.0, max(0.0, dur - 0.04))) for x in fc["t"]]
                elif _is_num(fc["t"]):
                    fc["t"] = _snap_t(_clamp(fc["t"], 0.0, max(0.0, dur - 0.04)))
            if "t0" in fc and _is_num(fc["t0"]) and fc["t0"] >= 0:
                fc["t0"] = _snap_t(_clamp(fc["t0"], 0.0, max(0.0, dur - 0.04)))
            if "t1" in fc and _is_num(fc["t1"]) and fc["t1"] < 90:
                fc["t1"] = _snap_t(_clamp(fc["t1"], 0.05, dur))
            fx.append(fc)

        hits = [[_snap_t(_clamp(ht[0], 0.0, max(0.0, dur - 0.04))), round(float(ht[1]), 3)] for ht in (sh.get("hits") or ()) if len(ht) >= 2]
        rumble = [[_snap_t(_clamp(rb[0], 0.0, max(0.0, dur - 0.05))), _snap_t(_clamp(rb[1], 0.05, dur)), round(float(rb[2]), 3)] for rb in (sh.get("rumble") or ()) if len(rb) >= 3]
        to = copy.deepcopy(sh.get("to")) if isinstance(sh.get("to"), dict) else None

        seen_now = [h for h in heads if all(_head_state(k[1], k[2], k[3], h, asp)[0] != "out" for k in (safe_cam[0], safe_cam[-1]))]
        if not seen_now and places["lights"] and max(q[2] for q in places["lights"]) >= 0.1 and max(k[3] for k in safe_cam) < 2.2:
            moon = max(places["lights"], key=lambda q: q[2])      # a view without anybody: a few birds cross the moon
            fx.append({"k": "birds", "at": moon[:2], "r": moon[2], "n": 5, "t0": 0.0, "dur": round(max(2.2, secs * 0.9), 3), "from": round(st, 3)})

        # Law 5: never only a slow zoom
        if not acts and not fx and to is None:
            fx.append(_fx_fall(18, 5, -0.025, col=COL_DUST, seed=r.randint(1, 999)))

        # Law 7: land mark, hit, ring and flash on exact landing frame
        # ... but only a deed has one: on a quiet word the cut alone lands
        deed = sh.get("_mark_kind") if not quiet and sh.get("_mark_kind") in MARK_KINDS else None
        if land_idx is not None and i == land_idx and lands is not None and deed:
            lt = _snap_t(_clamp(lands - st, 0.0, max(0.0, dur - 0.04)))
            mk_kind = deed
            marks.append({"t": _snap_t(st + lt), "kind": mk_kind})
            if not any(abs(h[0] - lt) <= 1e-3 for h in hits):
                hits.append([lt, 0.36])
                hits.sort()
            if deed in RINGS and not any(f.get("k") in ("flash", "ring", "burst") for f in fx):
                fx.append(_fx_ring(_focus_pt(places), 0.34, [lt], col=COL_GOLD, dur=0.55, th=12))
            elif fx:
                # Snap the primary flash/ring onto the exact landing frame
                for f in fx:
                    if f.get("k") == "flash":
                        f["t"] = lt
                        break
                    if f.get("k") == "ring" and isinstance(f.get("t"), list) and f["t"]:
                        f["t"][0] = lt
                        break
        elif sh.get("_mark_kind") in MARK_KINDS and _is_num(sh.get("_mark_at")):
            mt = _snap_t(st + _clamp(float(sh["_mark_at"]), 0.0, max(0.0, dur - 0.04)))
            marks.append({"t": mt, "kind": sh["_mark_kind"]})

        idle.append(_guard_acts([*_body_acts(places, asp, 0.0, dur, False, seed, safe_cam[-1][3]), *(sh.get("acts") or [])], asp, dur, heads))
        out_shots.append({
            "at": _snap_t(st),
            "cam": safe_cam,
            "acts": acts,
            "fx": fx,
            "hits": hits,
            "rumble": rumble,
            "whip": int(sh.get("whip") or 0),
            "blink": [],
            "to": to,
        })

    hand = doer["hand"] if doer else None
    seen_in = lambda s: not hand or any(_in_view(k, hand, 0.5 * hand[2], asp) for k in (s["cam"][0], s["cam"][-1]))
    if not seen_in(out_shots[main]):      # its own shot could not show the hand: the deed is done where it is seen
        j = next((j for j in [*range(1, n), 0] if seen_in(out_shots[j])), None)
        if j is not None:
            out_shots[main]["acts"] = _enforce_mouths(idle[main], heads, starts[main], ends[main])
            out_shots[j]["acts"] = _enforce_mouths(_unstretched(_guard_acts([*_body_acts(places, asp, durs[j] * 0.4, durs[j], True, seed, out_shots[j]["cam"][-1][3]), *(pool[j].get("acts") or [])], asp, durs[j], heads), asp), heads, starts[j], ends[j])

    _cap_flashes(out_shots, starts)
    if not loud:
        _schedule_blinks(out_shots, starts, durs, heads, asp, seed, marks)
    marks.sort(key=lambda m: m["t"])
    return out_shots, marks


DIM_MOST, DIM_IN_S, DIM_OUT_S = 0.3, 0.45, 0.35      # what is not told dims by so much at most, and comes and goes so slowly


def _dims(shots, secs, places, asp):
    """A shot dims only what is NOT told: every face with its body, the hands that act and the light itself stay as they were painted, nothing ever darkens the whole picture, and the light is back before the cut.
    (1 Jan 2027: a face went grey-brown and the sun dull, a god was nearly gone and the next picture jumped back to bright.)"""
    told = [[h["at"][0], _clamp(h["at"][1] + k * h["r"] * asp, 0.0, 1.0), round(h["r"] * w, 4)] for h in places["heads"] for k, w in ((0.0, 1.5), (2.4, 1.9), (5.0, 1.9))]
    told += [[q[0], q[1], round(q[2] * 1.6, 4)] for q in places["lights"]] + [[*d["hand"][:2], round(d["hand"][2] * 1.5, 4)] for d in places["does"] if d.get("hand")]
    ends = [q["at"] for q in shots[1:]] + [secs]
    dim = [max((f["a"] for f in s["fx"] if f.get("k") == "dark"), default=0.0) if told else 0.0 for s in shots]
    for i, s in enumerate(shots):
        s["fx"] = [f for f in s["fx"] if f.get("k") not in ("dark", "shade")]
        if not dim[i]:
            continue
        a = b = i      # the shots beside it that are dim too: over their cuts the light stays as it is
        while a and dim[a - 1]:
            a -= 1
        while b + 1 < len(shots) and dim[b + 1]:
            b += 1
        if ends[b] - shots[a]["at"] < DIM_IN_S + DIM_OUT_S + 0.1:
            continue
        s["fx"].append({"k": "dark", "a": round(min(DIM_MOST, max(dim[a:b + 1])), 3), "t0": round(shots[a]["at"] - s["at"], 3), "t1": round(ends[b] - s["at"], 3), "in": DIM_IN_S, "out": DIM_OUT_S, "keep": told})
    for i, s in enumerate(shots):
        if not s["fx"] and not s["acts"] and not s["to"]:      # never only a slow zoom
            s["fx"].append(_fx_fall(18, 5, -0.025, col=COL_DUST, seed=i + 5))
# ------------------------------------------------------------------ what every shot has: a reason for each head, air, gloss
NOD_REST_S = 0.7      # between two words that move the speaker's head


def _stresses(voice, a, b):
    """The seconds of the loudest words between a and b."""
    got = []
    for i in sorted(range(int(a * 24), min(len(voice), int(b * 24))), key=lambda i: (-int(voice[i]), i)):
        if int(voice[i]) < 5 or len(got) >= 3:
            break
        if all(abs(i / 24 - t) >= NOD_REST_S for t in got):
            got.append(i / 24)
    return sorted(got)


def _reasons(shots, secs, heads, lands):
    """A head moves because its owner speaks (on the loudest words) or because the blow lands; else it stays. Heads that rocked all the time were refused by the owner on 27 December 2026."""
    for i, s in enumerate(shots):
        st, en = s["at"], shots[i + 1]["at"] if i + 1 < len(shots) else secs
        s["acts"] = [a for a in s["acts"] if not (a.get("head") and a.get("k") == "turn" and a.get("core") == 0.62 and a["w"][0] in ("swing", "beat"))]
        struck = None
        for h in heads[:4]:
            spoken = [(max(st, x[0]), min(en, x[1])) for x in h["speaks"] if min(en, x[1]) - max(st, x[0]) > 0.15]
            if spoken:
                beats = [t for a, b in spoken for t in (_stresses(h.get("voice") or "", a, b) or [a + 0.05])][:3]
                s["acts"].append(_act_nod(h, [max(0.0, t - st - 0.06) for t in beats], 3.0, 0.36))
            elif struck is None and lands is not None and st <= lands < en - 0.25:      # the blow moves one head, never all of them together
                struck = h
                s["acts"].append(_act_nod(h, [lands - st + 0.05], -4.0, 0.42))


def _dressed(shots, secs, places, air, quiet, seed, asp):
    """Weather over the whole picture, the painting's own light that breathes, full colours, and a camera that never stands at either end of its way."""
    lamps = [[*q[:3]] for q in places["lights"][:3]]
    for i, s in enumerate(shots):
        n = _seed_int(f"{seed}{i}") % 900
        for f in s["fx"]:
            if f["k"] in ("ring", "bolt"):
                f["core"] = 1
            if f["k"] == "ring":      # it opens round a face, never over it
                f["r0"] = round(max([f.get("r0", 0.01)] + [1.15 * h["r"] for h in places["heads"] if math.hypot(h["at"][0] - f["at"][0], (h["at"][1] - f["at"][1]) / asp) < h["r"]]), 4)
            if f["k"] == "flash":
                f["screen"] = 1
        k = 0.6 if quiet else 1.0
        if not any(f["k"] == "rain" for f in s["fx"]):
            s["fx"] += {"rain": [_fx_rain(int(110 * k), 12, 0.55 * k)],
                        "spray": [_fx_fall(int(54 * k), 5, 0.62, -0.07, "line", COL_SPRAY, seed=n), _fx_fall(int(26 * k), 5, 0.30, -0.05, "dot", COL_SPRAY, seed=n + 1)],
                        "snow": [_fx_fall(int(90 * k), 9, 0.16, 0.03, "dot", COL_WHITE, seed=n)],
                        "sparks": [_fx_fall(int(44 * k), 6, -0.20, 0.03, "dot", COL_GOLD, seed=n)],
                        "leaves": [_fx_fall(int(16 * k), 13, 0.20, 0.08, "petal", COL_GOLD, seed=n)],
                        "mist": [_fx_fall(int(30 * k), 7, -0.05, 0.05, "dot", COL_WHITE, seed=n)],
                        "none": []}.get(air or "dust", [_fx_fall(int(34 * k), 5, -0.06, 0.02, "dot", COL_DUST, seed=n)])
        s["fx"].insert(0, {"k": "gloss", "a": 0.3, "full": 0.12, "lamps": lamps})
        en = shots[i + 1]["at"] if i + 1 < len(shots) else secs
        if len(s["cam"]) == 2 and en - s["at"] >= 0.8 and s["cam"][1][5] == "io":
            s["cam"][1][5] = "lin"


ONLY_POWER = ("ring", "burst", "lines", "bolt", "glow", "flash", "gloss", "run")      # light and lines laid over a picture: they belong to a power at work, two or three times a film

def effects_on():
    """Cell EFFECTS_ON, FALSE as it ships (2 January 2027: what was drawn over the paintings made them childish). TRUE = every recipe's own rings, sparks, glows and weather, as before."""
    try:
        from whatifs.core import S
        return S("EFFECTS_ON", bool)
    except Exception: return False

def _bare_picture(shots, scene, air):
    """What is drawn over the painting goes, unless the scene is a true moment of power (scene["power"] "great", ownfilm.scene_of). Nothing ever falls or floats as dots; rain falls where the painting stands outside (scene["outside"])."""
    great = scene.get("power") == "great"; rain = air == "rain" and bool(scene.get("outside"))
    for s in shots:
        s["fx"] = [f for f in s.get("fx") or [] if (f.get("k") == "rain" and rain) or (f.get("k") in ONLY_POWER and great) or f.get("k") not in (*ONLY_POWER, "rain", "fall")]
        if s.get("to") and not great: s["to"] = {**s["to"], "how": "now"}      # a second painting comes by the cut


# ------------------------------------------------------------------ public API: plan()
SAME_SIZE = 4.0 / 3.0      # two sizes of a face nearer together than this are one size


def shot_look(shot, heads, asp, view=""):
    """(how large, on which side, which way the camera goes): the largest face in view, and where nobody is, the picture itself and the side its scene is seen from."""
    k, cam = _mid(shot["cam"]), shot["cam"]
    main = max((h for h in heads or () if _head_state(k[1], k[2], k[3], h, asp)[0] != "out"), key=lambda h: h["r"], default=None)
    if main is None:
        return round(k[3], 4), next((s for s in ("left", "right", "high", "low") if s in str(view or "").casefold()), "center"), cam_direction(cam)
    x = (main["at"][0] - k[1]) * k[3] + 0.5
    return round(main["r"] * k[3] * asp, 4), "left" if x < 0.44 else "right" if x > 0.56 else "center", cam_direction(cam)


def alike(a, b):
    """Are two neighbouring shots alike in all three: size of face, side, way of the camera?"""
    return max(a[0], b[0]) <= min(a[0], b[0]) * SAME_SIZE + 1e-6 and a[1:] == b[1:]


def flat(looks):
    """Five shots in a row of which no two differ in size by more than a third."""
    return len(looks) >= 5 and max(x[0] for x in looks[-5:]) <= min(x[0] for x in looks[-5:]) * SAME_SIZE + 1e-6


def vary_row(shots, heads, asp, z_max, row=(), view="", hands=(), before=()):
    """No two neighbouring shots of a film are alike, and of five in a row two differ in size by more than a third. row = the looks of the shots before these (shot_look). Only the camera changes, and only to a view that cuts
    nobody, keeps whoever is looked at and the hand that acts, and still differs from the shots beside it; where there is none, the shot stays as it is."""
    look = lambda c: shot_look({"cam": c}, heads, asp, view)
    whole = lambda k: {h["who"] for h in heads if _head_state(k[1], k[2], k[3], h, asp)[0] == "whole"}
    size = lambda c, m: [_clamp_cam_key([k[0], k[1], k[2], _clamp(k[3] * m, Z_MIN, z_max), *k[4:]], asp, z_max) for k in c]
    row, far = list(row)[-4:], len(list(row)[-4:])

    def bad(i, c):
        L = [*row, *(look(c if n == i else q["cam"]) for n, q in enumerate(shots[:i + 2]))]
        at = far + i
        return 2 * sum(alike(a, b) for a, b in zip(L[max(0, at - 1):at], L[at:at + 1])) + flat(L[:at + 1]), 2 * sum(alike(a, b) for a, b in zip(L[at:at + 1], L[at + 1:at + 2])) + flat(L[:at + 2])

    def mend(i, cost):
        s = shots[i]; cam = s["cam"]
        if not cost(cam) or s.get("whip") or any(f.get("k") == "gauge" for f in s.get("fx") or ()): return
        last, after = shots[i - 1]["cam"][-1] if i else None, shots[i + 1]["cam"][0] if i + 1 < len(shots) else None
        main = max((h for h in heads if all(h["who"] in whole(k) for k in (cam[0], cam[-1]))), key=lambda h: h["r"], default=None)
        held = [q for q in hands if all(_in_view(k, q, 0.5 * q[2], asp) for k in (cam[0], cam[-1]))]
        cuts = max(_cut_heads_count(k, heads, asp) for k in (cam[0], cam[-1]))
        twice = lambda c: len(shots) > 1 and i in (0, len(shots) - 1) and _again(c if i else shots[-1]["cam"], shots[0]["cam"] if i else c)
        was = twice(cam)
        ways = lambda c: [*before][-2:] + [cam_direction(c if n == i else q["cam"]) for n, q in enumerate(shots)]
        three = lambda c: any(len(set(w)) == 1 for w in zip(ways(c), ways(c)[1:], ways(c)[2:]))
        ok = lambda c: (max(_cut_heads_count(k, heads, asp) for k in (c[0], c[-1])) <= cuts and not any(_headless(k, heads, asp) for k in (c[0], c[-1])) and (main is None or all(main["who"] in whole(k) for k in (c[0], c[-1])))
                        and all(_in_view(k, q, 0.5 * q[2], asp) for q in held for k in (c[0], c[-1])) and (last is None or _differs(last, c[0])) and (after is None or _differs(c[-1], after)) and not three(c)
                        and (was or not twice(c)))
        turned = [_opposite_cam(cam), *(_shift_cam_dir(cam, d, asp, z_max) for d in ("out", "in", "left", "right", "up", "down") if d != cam_direction(cam)), [cam[0], [1.0, *cam[0][1:]]]]
        aside = [[_clamp_cam_key([k[0], k[1] + d / k[3], *k[2:]], asp, z_max) for k in cam] for d in (-0.18, 0.18)]
        sized = [size(c, m) for m in (1.42, 0.74, 0.7, 1.65, 0.58, 2.0, 0.5) for c in (cam, *turned[:-1], *aside)]
        best = min((c for c in [*turned, *aside, *sized] if ok(c)), key=cost, default=cam)
        if cost(best) < cost(cam): s["cam"] = best

    for i in range(len(shots)):
        mend(i, lambda c: bad(i, c)[0])
        if i and bad(i, shots[i]["cam"])[0]: mend(i - 1, lambda c: sum(bad(i - 1, c)))      # this one cannot: the one before it
    return [*row, *(look(s["cam"]) for s in shots)][-4:]


CALL_ROOM, CALL_WIDE = 1.25, 1.1      # a head that calls has room for one so many times as large; a view no nearer than this is the wide one


def caller(heads, name, people=()):
    """The head of whoever calls, or None where its place is not surely known: the one of that name, else the only one where nobody else is in the picture."""
    low = lambda x: " ".join(str(x or "").split()).casefold()
    his = [h for h in heads or () if low(h.get("who")) == low(name)]
    return his[0] if len(his) == 1 else heads[0] if not his and len(heads or ()) == 1 and len(people or ()) <= 1 else None


def _calls(sc, heads):
    """[[the head that calls, from, to]] of a scene (calls.told): "" = he is not in this picture; a name no head has = nobody knows where he stands."""
    out = []
    for c in sc.get("calls") or ():
        if isinstance(c, (list, tuple)) and len(c) == 3 and _is_num(c[1]) and _is_num(c[2]) and c[2] > c[1]:
            out.append([(caller(heads, c[0], sc.get("who")) or {}).get("who") or str(c[0]) if c[0] else "", float(c[1]), float(c[2])])
    return out


def caller_in(plan, i, k):
    """Does view k of shot i show whoever calls in that shot: the whole head with its mouth and room round it? True where nobody calls. Where the head is not surely known, or the painting itself cuts it, only the wide look does."""
    shots, asp = plan["shots"], _asp(plan.get("tall"))
    i %= len(shots)
    a, b = shots[i]["at"], shots[i + 1]["at"] if i + 1 < len(shots) else plan["secs"]
    who = {c[0] for c in plan.get("calls") or () if c[0] and min(b, c[2]) - max(a, c[1]) > 0.04}
    if not who:
        return True
    his = [[h for h in plan.get("heads") or () if h["who"] == w] for w in who]
    sees = lambda k, m: all(_head_state(k[1], k[2], k[3], {**q[0], "r": q[0]["r"] * m}, asp)[0] == "whole" for q in his)
    room = next((m for m in (CALL_ROOM, 1.0) if sees([0.0, 0.5, 0.5, 1.0], m)), None) if all(len(q) == 1 for q in his) else None
    return k[3] <= CALL_WIDE + 1e-6 if room is None else sees(k, room)


def calls_seen(plan, z_max=None, hands=()):
    """While somebody calls, the shot shows him (caller_in). Only a shot that does not is changed, and only its camera: to a view that sits on him, as near as it was where that holds his head, else wider, else the whole painting."""
    if not plan.get("calls"):
        return
    shots, heads, asp = plan["shots"], plan.get("heads") or [], _asp(plan.get("tall"))
    z_max = z_max or max(k[3] for s in shots for k in s["cam"])
    way = lambda c: [*c, *([0.0, *((a[j] + b[j]) / 2 for j in (1, 2, 3))] for a, b in zip(c, c[1:]))]
    for i, s in enumerate(shots):
        cam, seen = s["cam"], lambda c: all(caller_in(plan, i, k) for k in way(c))
        if seen(cam):
            continue
        a, b = s["at"], shots[i + 1]["at"] if i + 1 < len(shots) else plan["secs"]
        who = {c[0] for c in plan["calls"] if min(b, c[2]) - max(a, c[1]) > 0.04}
        his = [h for h in heads if h["who"] in who] or [{"at": [0.5, 0.5]}]
        x, y = (sum(h["at"][j] for h in his) / len(his) for j in (0, 1))
        top, last, after = max(k[3] for k in cam), shots[i - 1]["cam"][-1] if i else None, shots[i + 1]["cam"][0] if i + 1 < len(shots) else None
        views = [[0.0, 0.5, 0.5, 1.0, 0.0, "io"]] + [_clamp_cam_key([0.0, x + dx / z, y + dy / z, z, 0.0, "io"], asp, z_max) for z in sorted({round(_clamp(top * m, Z_MIN, z_max), 4) for m in (1.0, 0.86, 0.74, 0.62, 0.5)} | {min(q, z_max) for q in (1.2, 1.4, 1.65)}) for dx in (0.0, -0.14, 0.14, -0.26, 0.26) for dy in (0.06, 0.0, 0.16, -0.1)]
        moves = [c for k in views for n in [_clamp_cam_key([1.0, *k[1:3], min(z_max, k[3] * 1.07), 0.0, "io"], asp, z_max)] for c in ([k, n], [[0.0, *n[1:]], [1.0, *k[1:]]], [k, [1.0, *k[1:]]])]
        held = [p for p in [*(f["at"][:2] for f in s.get("fx") or () if f.get("k") == "gauge" and f.get("at")), *(h[:2] for h in hands)] if all(_in_view(k, p, 0.02, asp) for k in (cam[0], cam[-1]))]
        ways = lambda c: [cam_direction(c if n == i else q["cam"]) for n, q in enumerate(shots)]
        cost = lambda c: (not seen(c), max(_cut_heads_count(k, heads, asp) for k in c), max(_headless(k, heads, asp) for k in c), (last is not None and not _differs(last, c[0])) + (after is not None and not _differs(c[-1], after)),
                          sum(not _in_view(k, p, 0.02, asp) for p in held for k in c), len(shots) > 1 and i in (0, len(shots) - 1) and _again(c if i else shots[-1]["cam"], shots[0]["cam"] if i else c),
                          any(len(set(w)) == 1 for w in zip(ways(c), ways(c)[1:], ways(c)[2:])), round(abs(math.log(max(k[3] for k in c) / top)) + math.hypot(c[0][1] - cam[0][1], c[0][2] - cam[0][2]), 4))
        s["cam"] = min(moves, key=cost)


def plan(scene, answer, last=(), last_dirs=(), row=()):
    """Build the OWN_MOVE contract JSON for one scene with all laws enforced."""
    sc = scene if isinstance(scene, dict) else {"scene": str(scene or "s001"), "secs": 4.0}
    sid = str(sc.get("scene") or sc.get("id") or "s001")
    pic = str(sc.get("pic") or f"fields/{sid}.png")
    pic2 = sc.get("pic2") if sc.get("pic2") else None
    secs = max(0.5, float(sc.get("secs") or 4.0))
    tall = bool(sc.get("tall", False))

    # Accept either a raw answer string/dict, a read() map, or a cleaned item dict
    ans = None
    if isinstance(answer, dict) and sid in answer and isinstance(answer[sid], dict):
        ans = answer[sid]
    elif isinstance(answer, dict) and ("heads" in answer or "recipe" in answer or "ok" in answer):
        ans = _clean_item(answer, sc)
    elif answer is not None:
        ans = read(answer, [sc]).get(sid)

    if ans is None:
        ans = _clean_item(None, sc) or {"ok": False, "plain": True, "heads": [], "hands": [], "hangs": [], "water": [], "lights": [], "recipe": None, "second": None, "land": ""}

    # Merge scene-supplied places/speaks if reader omitted them
    places = _clean_places({
        "heads": ans.get("heads") or sc.get("heads") or [],
        "hands": ans.get("hands") or sc.get("hands") or [],
        "hangs": ans.get("hangs") or sc.get("hangs") or [],
        "water": ans.get("water") or sc.get("water") or [],
        "lights": ans.get("lights") or sc.get("lights") or [],
        "floats": ans.get("floats") or sc.get("floats") or [],
        "does": ans.get("does") or sc.get("does") or [],
        **({"pic_w": sc["pic_w"]} if _is_num(sc.get("pic_w")) else {}),
        **({"focus": sc["focus"]} if sc.get("focus") else {}),
        **({"image": sc["image"]} if sc.get("image") is not None else {}),
    })
    if sc.get("speaks") and isinstance(sc["speaks"], dict):
        for h in places["heads"]:
            sp = sc["speaks"].get(h["who"]) or sc["speaks"].get(h["who"].casefold())
            if isinstance(sp, list):
                h["speaks"] = sorted(h["speaks"] + [[round(float(a), 3), round(float(b), 3)] for a, b in sp if b > a])

    for k in ("crowd", "great"):
        if ans.get(k):
            places[k] = ans[k]
    if re.fullmatch(r"[0-9]{3,}", str(sc.get("voice") or "")):
        for h in places["heads"]:
            h["voice"] = sc["voice"]
    turns = sorted((t, str(q["who"])) for q in ans.get("about") or () for t in [_resolve_land_sec({"words": sc.get("words")}, {"land": q["word"]}, secs)] if t is not None)
    for k, (t, who) in enumerate(turns):
        for h in places["heads"]:
            if h["who"] == who:
                h["told"] = [*(h.get("told") or []), [max(0.0, t - 0.2), turns[k + 1][0] - 0.2 if k + 1 < len(turns) else secs]]
    lands, calls = _resolve_land_sec(sc, ans, secs), _calls(sc, places["heads"])
    recipe_name = _choose_recipe(ans, sc, last=last, seed=sid)
    variant = _v(sid, sc.get("variant"))

    if ans.get("plain") or not ans.get("ok", True):
        raw_shots = [
            _shot(s["cam"], s["acts"], s["fx"], s["hits"], s["rumble"], s["whip"], s["to"], dir_hint=cam_direction(s["cam"]))
            for s in plain(places, secs, sid, tall=tall)[0]
        ]
        recipe_used = "plain"
    else:
        raw_shots = RECIPES[recipe_name](places, secs, lands, sid, tall, variant=variant)
        recipe_used = recipe_name

    if recipe_used in RINGLESS:
        for s in raw_shots:
            s["fx"] = [f for f in s.get("fx") or [] if f.get("k") != "ring"]

    quiet = recipe_name in QUIET_RECIPES
    even = _even(sc.get("image"))
    starts = _starts(sc.get("words"))
    at_word = lambda w: _resolve_land_sec({"words": sc.get("words")}, {"land": w}, secs) if w else None
    named = [at_word((ans.get(k) or {}).get("word")) for k in ("shows", "great", "runs")]; thing = at_word((str((ans.get("shows") or {}).get("what") or "").split() or [""])[-1])
    if named[0] is not None and thing is not None and thing < named[0]: named[0] = thing      # the phone is seen on its own name, and is there when its number runs
    beats = _beats(places["heads"], lands, [t for t, _who in turns], named, starts, secs)
    reveal = recipe_used in REVEAL_RECIPES or bool(sc.get("after_great"))
    final = lambda raw, most=SHOTS_MOST: _finalize_shots(raw, places, secs, lands, sid, tall=tall, quiet=quiet, last_dirs=last_dirs, loud=recipe_used in LOUD, even=even, fewest=1 if places["heads"] else min(2, len(raw), most), most=most, reveal=reveal, beats=beats, starts=starts, calls=[c[1:] for c in calls])
    shots, marks = final(raw_shots)
    while tall and len(shots) > 1 and secs <= TALL_MAX_S * (len(shots) - 1):      # a narrow picture has few views: a cut that shows the same one again is no cut, the shot before it runs on
        twin = next((i for i in range(1, len(shots)) if not _differs(shots[i - 1]["cam"][-1], shots[i]["cam"][0])), None)
        if twin is None:
            break
        raw_shots = raw_shots[:len(shots)]
        raw_shots.pop(twin - 1 if twin < len(raw_shots) and raw_shots[twin].get("_mark_kind") in MARK_KINDS else min(twin, len(raw_shots) - 1))
        if not raw_shots:
            break
        shots, marks = final(raw_shots, len(shots) - 1)
    _great_deeds(shots, secs, places, ans, sc.get("words"), _asp(tall), min(NEAR_MAX, _z_max(places, tall)), sid)
    _going(shots, secs, places, _asp(tall), min(NEAR_MAX, _z_max(places, tall)), quiet)
    _crowns(shots, secs, places, _asp(tall), min(NEAR_MAX, _z_max(places, tall)))
    _hands_in(shots, places, _asp(tall), min(NEAR_MAX, _z_max(places, tall)), tall)
    stands = _alive(shots, secs, places, _asp(tall), min(NEAR_MAX, _z_max(places, tall)), HOLD_MOST_TALL if tall else HOLD_MOST, HAPPENS_TALL if tall else HAPPENS, ans.get("air") or "", sid)
    _close_face(shots, places, _asp(tall), min(NEAR_MAX, _z_max(places, tall)), ans.get("recipe") or recipe_used)      # what is done, also where it is told as something else
    _vary(shots, places["heads"], _asp(tall), before=last_dirs or ())
    vary_row(shots, places["heads"], _asp(tall), min(NEAR_MAX, _z_max(places, tall)), row, sc.get("view"), [d["hand"] for d in places["does"] if d.get("hand")], last_dirs or ())
    calls_seen({"shots": shots, "heads": places["heads"], "secs": secs, "tall": tall, "calls": calls}, min(NEAR_MAX, _z_max(places, tall)), [d["hand"] for d in places["does"] if d.get("hand")])
    _dims(shots, secs, places, _asp(tall))
    _reasons(shots, secs, places["heads"], lands)
    _says(shots, secs, places["heads"])
    _crown_room(shots, places["heads"])
    _throws(shots, places, _asp(tall))
    _dressed(shots, secs, places, ans.get("air"), quiet, sid, _asp(tall))
    if not effects_on(): _bare_picture(shots, sc, ans.get("air"))

    if pic2:      # the second painted pose comes in one picture on the deed: no ring, no wipe, no fade, no shake
        t = _snap_t(_clamp(lands if lands is not None else secs / 2, 0.0, max(0.0, secs - 0.5)))
        s = max((s for s in shots if s["at"] <= t + 1e-6), key=lambda s: s["at"])
        s["to"] = {"pic": pic2, "t": round(t - s["at"], 4), "dur": 0.01, "how": "now"}
        s["hits"], s["rumble"], s["whip"], s["fx"] = [], [], 0, [f for f in s["fx"] if f.get("k") != "ring"]

    heads_out = [
        {
            "who": h["who"],
            "at": h["at"],
            "r": h["r"],
            "mouth": h["mouth"],
            "speaks": h["speaks"],
        }
        for h in places["heads"]
    ]
    return {
        "scene": sid,
        "pic": pic,
        "pic2": pic2,
        "secs": round(secs, 4),
        "tall": tall,
        "heads": heads_out,
        "shots": shots,
        "marks": marks,
        "recipe": recipe_used,
        "stands": stands,      # the longest time without anything new in it
        "variant": variant,
        **({"calls": calls} if calls else {}),      # ownmove's own mends of a view look at it again
    }


__all__ = [
    "FPS", "WIDE_SIZE", "TALL_SIZE", "SHOT_MIN_S", "SHOT_MAX_S", "QUIET_LAST_MAX_S",
    "SIZE_DIFF_MIN", "CENTER_DIFF_MIN", "SHARP_MIN_PX", "Z_MIN", "Z_MAX_DEFAULT",
    "FOLD_MIN", "ACT_MIN_SHARE", "BLINK_HEAD_MIN_H", "BLINK_MIN_S", "BLINK_MAX_S",
    "CUT_BEFORE_LAND_FRAMES", "FLASH_MAX_PER_S", "MAX_ANSWER_TOKENS",
    "ORDER", "SCHEMA", "RECIPES", "RECIPE_VARIANTS", "MARK_KINDS", "EASE_WORDS",
    "cam_direction", "shot_look", "alike", "flat", "vary_row", "read", "plain", "plan",
]
