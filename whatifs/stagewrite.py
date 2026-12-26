"""JOB 84: the writer's rooms and shot rows for a film of our own stage (the rows' form is stagerows.py), with code's mends and faults. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import colorsys, json, os, re

from whatifs import comicwrite as CW, stagerows as SR

# ------------------------------------------------------------------ the rooms: one cheap step before the shots
ROOM_KINDS = ("room", "street", "vehicle", "field")
ROOMS_INR, ROOMS_ROLE = 4, "story_reader"      # the step's usual rupees and who answers; kept here, not in comicwrite.STEP_INR, which prices a film of drawings
WALL = "#d8cfc0"                # the wall code paints where the writer gave no quiet colour
STANDING = ("fridge", "table", "chair", "sofa", "bed", "window", "door", "counter", "sink", "stove", "oven", "desk", "shelf", "cupboard", "wardrobe", "bench", "lamp", "tree", "mirror", "piano", "fence", "stall")
FREE_FIRST = ("left", "right", "back_left", "back_right", "back", "front")      # the order in which code takes a free spot
ROOMS = """STEP: THE ROOMS. The film is drawn on a small stage of real 3D rooms. For each place below say what it is, so that it looks the same in every shot. Answer ONLY with this JSON:
{"rooms": [{"place": "the place's name as given", "kind": "%s", "wall": "#rrggbb, one quiet colour",
  "spots": {%s}}]}
The six spots are where somebody can stand or one thing stands; the front camera looks from "front" towards "back". One thing a spot, at most; "" where there is none.
Every thing the lines name as standing in a place gets a spot. Keep "front" empty and leave room for people.
Two places that are two ends of one room are one room: give the second only as {"place": "its name", "same_as": "the first one's name"}.""" % ("|".join(ROOM_KINDS), ", ".join(f'"{s}": ""' for s in SR.SPOTS))


def places(lines): return list(dict.fromkeys(l["place"] for l in lines))


def room_of(rooms, place):
    """The room a place of the words is drawn in: its own, or the one it is an end of."""
    return next((r["place"] for r in rooms if place == r["place"] or place in r.get("also", ())), place)


def room_things(rooms, room): return {v for r in rooms if r["place"] == room for v in r["spots"].values() if v}


def quiet(colour):
    """The colour when it is a quiet wall (#rrggbb, not loud, not near black), else ""."""
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", str(colour or "").strip())
    if not m: return ""
    _h, s, v = colorsys.rgb_to_hsv(*(int(m.group(1)[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    return m.group(0).lower() if s <= 0.45 and v >= 0.35 else ""


def read_rooms(d, want):
    """The writer's rooms: every place of the words once, only the six spots, one thing a spot; a ValueError says what is wrong."""
    got, same = {}, {}
    for r in d["rooms"]:
        p = str(r.get("place") or "")
        if p not in want: raise ValueError(f"'{p}' is no place of the words")
        if p in got or p in same: raise ValueError(f"the place '{p}' is there twice")
        if r.get("same_as"): same[p] = str(r["same_as"]); continue
        if r.get("kind") not in ROOM_KINDS: raise ValueError(f"'{p}': kind '{r.get('kind')}' is not one of {', '.join(ROOM_KINDS)}")
        spots = r.get("spots") or {}
        extra = [k for k in spots if k not in SR.SPOTS]
        if extra: raise ValueError(f"'{p}': '{extra[0]}' is none of the six spots")
        for k, v in spots.items():
            if v and (not isinstance(v, str) or re.search(r"[,;+]| and ", v)): raise ValueError(f"'{p}': one thing a spot, '{k}' has {v!r}")
        got[p] = {"place": p, "kind": r["kind"], "wall": quiet(r.get("wall")) or WALL, "spots": {s: " ".join(str(spots.get(s) or "").lower().split()) for s in SR.SPOTS}}
    miss = [p for p in want if p not in got and p not in same]
    if miss: raise ValueError(f"no room for {', '.join(miss)}")
    for p, to in same.items():
        if to not in got: raise ValueError(f"'{p}' is the same room as '{to}', which is no room of the list")
        got[to].setdefault("also", []).append(p)
    return [got[p] for p in want if p in got]


def _stand(rooms, lines):
    """A standing thing the lines name in a room (seen or said) has a spot: code puts it on a free one."""
    for r in rooms:
        text = " ".join(f"{l.get('seen') or ''} {l['say']}" for l in lines if room_of(rooms, l["place"]) == r["place"]).lower()
        for w in STANDING:
            if not re.search(rf"\b{w}s?\b", text) or any(w in v for v in r["spots"].values()): continue
            s = next((s for s in ("back", "back_left", "back_right", "left", "right", "front") if not r["spots"][s]), None)
            if s: r["spots"][s] = w
    return rooms


class _Small:
    """The film's money stop for the one step that comicwrite's price table does not hold."""
    def __init__(self, purse): self.p = purse

    def call(self, ask, step, system, prompt, role=None):
        p = self.p; role = role or ROOMS_ROLE; mt = CW.sized(role, ROOMS_INR, system, prompt); need = CW.most(role, system, prompt, mt); had = float(p.spent(p.ep) or 0)
        if had + need + p.keep > p.stop: raise CW.Held(f"money: Rs {had:.0f} spent + Rs {need:.0f} at most for {step} + Rs {p.keep:.0f} kept is over Rs {p.stop:.0f}")
        p.usual += CW.price(role, (CW._in(system, prompt), mt)); p.top += need
        return ask(role, prompt, system=system, max_tokens=mt, episode=p.ep, step=step)


def rooms_step(lines, purse, ask, book):
    """The rooms of the places of the words, asked once (again when refused), the named things given their spots."""
    want = places(lines)
    shown = json.dumps([{"place": p, "lines": [l.get("seen") or l["say"] for l in lines if l["place"] == p and (l.get("seen") or any(w in l["say"].lower() for w in STANDING))]} for p in want])
    return book.get("rooms", purse, lambda: _stand(CW.ask_read(_Small(purse), ask, "rooms", CW._prompt(ROOMS, CW.ONLY_JSON), "THE PLACES\n" + shown, lambda d: read_rooms(d, want)), lines))
