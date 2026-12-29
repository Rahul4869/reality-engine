"""JOB 84: the writer's rooms and shot rows for a film of our own stage (the rows' form is stagerows.py), with code's mends and faults. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import copy, json, os, re

from whatifs import clickrules as CK, comicwrite as CW, direction as DIR, filmlaws as FL, moves as MV, saidseen as SAID, stagerows as SR, storylife as LIFE, storysound as SND

# ------------------------------------------------------------------ the rooms: one cheap step before the shots. The stage has its sets (stagerows.catalogue): the writer picks, nothing is invented
ROOMS_INR, ROOMS_ROLE = 4, "story_reader"      # the step's usual rupees and who answers; kept here, not in comicwrite.STEP_INR, which prices a film of drawings
STANDING = ("fridge", "table", "chair", "sofa", "bed", "window", "door", "counter", "sink", "stove", "oven", "desk", "shelf", "cupboard", "wardrobe", "bench", "lamp", "tree", "mirror", "piano", "fence", "stall")
ROOMS = """STEP: THE ROOMS. The film is drawn on a small stage. It has these sets and no others, each with the spots where somebody can stand and the things in it:
%s
For each place below say in which set it is drawn. Answer ONLY with this JSON:
{"rooms": [{"place": "the place's name as given", "set": "one of the sets"}]}
Two places of the words that are one place in the story (two ends of one room) are one: give the second only as {"place": "its name", "same_as": "the first one's name"}.
Two different places may take the same set. Where no set fits a place, give the nearest one and add "far": true."""


def _things(e): return sorted(set(e["things"] + e["put"] + e["walls"]))


def rooms_system():
    one = lambda n, e: f"{n} ({e['kind']}): spots " + ", ".join(s if w in ("", s) else f"{s} ({w})" for s, w in e["spots"].items()) + "; things " + (", ".join(_things(e)) or "none")
    return CW._prompt(ROOMS % "\n".join(one(n, e) for n, e in SR.catalogue().items()), CW.ONLY_JSON)


def places(lines): return list(dict.fromkeys(l["place"] for l in lines))


def _room(rooms, place): return next((r for r in rooms if place == r["place"] or place in r.get("also", ())), None)


def set_of(rooms, place):
    """The set of the stage a place of the words is drawn in."""
    r = _room(rooms, place); return r.get("set", r["place"]) if r else place


def room_names(of):
    """Every name of a thing in a set: what stands at its spots, what opens, where a thing lies or hangs."""
    e = SR.catalogue().get(of); return {v for v in e["spots"].values() if v} | set(_things(e)) if e else set()


def read_rooms(d, want):
    """The writer's picks: every place of the words once, each in a set the stage has; a ValueError says what is wrong. A set used again is marked here, whatever the writer says."""
    got, same, sets = {}, {}, SR.catalogue()
    for r in d["rooms"]:
        p = str(r.get("place") or "")
        if p not in want: raise ValueError(f"'{p}' is no place of the words")
        if p in got or p in same: raise ValueError(f"the place '{p}' is there twice")
        if r.get("same_as"): same[p] = str(r["same_as"]); continue
        if str(r.get("set") or "") not in sets: raise ValueError(f"'{p}': set '{r.get('set')}' is not one of {', '.join(sets)}")
        got[p] = dict({"place": p, "set": r["set"]}, **({"far": True} if r.get("far") else {}))
    miss = [p for p in want if p not in got and p not in same]
    if miss: raise ValueError(f"no room for {', '.join(miss)}")
    for p, to in same.items():
        if to not in got: raise ValueError(f"'{p}' is the same room as '{to}', which is no room of the list")
        got[to].setdefault("also", []).append(p)
    out = [got[p] for p in want if p in got]
    for i, r in enumerate(out):
        if any(x["set"] == r["set"] for x in out[:i]): r["again"] = True
    return out


def room_notes(rooms):
    """The soft notes of the picks: a set that is only near, a set that stands for two places."""
    first, out = {}, []
    for r in rooms:
        if r.get("far"): out.append(f"the words want '{r['place']}', the stage has '{r['set']}'")
        if r.get("again"): out.append(f"'{r['place']}' is drawn in the set of '{first[r['set']]}' again ({r['set']})")
        first.setdefault(r["set"], r["place"])
    return out


class _Small:
    """The film's money stop for the one step that comicwrite's price table does not hold."""
    def __init__(self, purse): self.p = purse

    def call(self, ask, step, system, prompt, role=None):
        p = self.p; role = role or ROOMS_ROLE; mt = CW.sized(role, ROOMS_INR, system, prompt); need = CW.most(role, system, prompt, mt); had = float(p.spent(p.ep) or 0)
        if had + need + p.keep > p.stop: raise CW.Held(f"money: Rs {had:.0f} spent + Rs {need:.0f} at most for {step} + Rs {p.keep:.0f} kept is over Rs {p.stop:.0f}")
        p.usual += CW.price(role, (CW._in(system, prompt), mt)); p.top += need
        return ask(role, prompt, system=system, max_tokens=mt, episode=p.ep, step=step)


def rooms_step(lines, purse, ask, book):
    """The set of each place of the words, asked once (again when refused)."""
    want = places(lines)
    shown = json.dumps([{"place": p, "lines": [l.get("seen") or l["say"] for l in lines if l["place"] == p and (l.get("seen") or any(w in l["say"].lower() for w in STANDING))]} for p in want])
    system, prompt, covers = rooms_system(), "THE PLACES\n" + shown, []
    if CK.on():      # the two covers are ordered in the same call (clickrules): code puts right whatever of it is wrong or missing
        try: system, prompt = CW._prompt(system, CK.COVER_ASK), CW._prompt(prompt, "THE OPENING\n" + json.dumps(CK.opening(lines)))
        except Exception: pass      # no order is asked: code builds it from the story
    def read(d):
        out = read_rooms(d, want); covers[:] = [d.get("covers")] if isinstance(d.get("covers"), dict) else []; return out
    rooms = book.get("rooms", purse, lambda: CW.ask_read(_Small(purse), ask, "rooms", system, prompt, read))
    if covers: book.get("cover_order", purse, lambda: covers[0])
    return rooms


CHAPTERS = """STEP: THE CHAPTERS. The film's words are finished and stay as they are. Name its chapters, %d to %d in all, each at least 15 seconds of the film. Answer ONLY with this JSON:
{"chapters": [{"name": "a joke of at most 5 words that never tells the end", "line": the number of its first line}]}
The first begins at line 0."""

def chapters_step(lines, title, purse, ask, book):
    """The chapters of finished words, asked once (again when they break the law of the ends): only a paper of the desk comes without its own."""
    def read(d):
        ch = [{"name": CW._text(c.get("name"), "a chapter's name"), "line": CW._int(c.get("line"))} for c in d["chapters"]]
        if [c["line"] for c in ch] != sorted({c["line"] for c in ch}) or not ch or ch[0]["line"] != 0 or ch[-1]["line"] >= len(lines): raise ValueError("the chapters' lines are not in order from 0")
        if F := CW.chapter_faults(lines, ch, title): raise ValueError("; ".join(F))
        return ch
    return book.get("chapters", purse, lambda: CW.ask_read(_Small(purse), ask, "chapters", CW._prompt(CHAPTERS % CW.CHAPTERS, CW.ONLY_JSON), "THE LINES\n" + json.dumps([{"i": i, "say": l["say"], "who": l.get("who") or ""} for i, l in enumerate(lines)]), read))


# ------------------------------------------------------------------ the rows: their words, the order to the writer, the refused ones, the stand-in
SHOTS = """STEP: THE SHOT TABLE FOR THE STAGE. The film is drawn by jointed figures in real rooms: you say who stands at which spot of the room, what he does to whom, and how the camera looks.
Write the rows of the lines below. A row starts on a word of a line. Answer ONLY with this JSON:
{"rows": [{"line": line number, "word": index of the word inside the line on which the shot starts, "kind": "%(kind)s", "place": "the line's place", "light": "%(light)s",
  "camera": {"view": "%(view)s", "on": "a person of who, a thing of things, or all", "size": "%(size)s", "move": "%(move)s", "join": "%(join)s or null", "from": "%(from)s or null", "whose": "person of who (for eyes_of)", "past": "thing or person (for past)"},
  "who": [{"person": "%(people)s", "spot": "a spot of the line's room", "to_spot": "a spot of that room or null", "action": "%(actions)s", "target": "a person, a thing, a spot or null", "faces": "you, a name, away, down, up, shut or null", "face": "%(faces)s", "holds": "a thing's name or null", "wears": "%(wears)s or null"}],
  "things": [{"what": "one plain word", "at": "a spot, a put or a wall of the line's room", "state": "", "text": ""}],
  "plate": null, or on a scene shot {"what": "%(plate)s", "text": "the few words on it", "with": "%(with)s or empty"},
  "beats": [{"at": 0.0 to 1.0 of the shot, "who": the number of the person in who, "action": "an action or null", "face": "a face or null", "faces": "you, a name (he may stand outside the picture), away, down, up, shut or null"}],
  "wants": "what somebody in the picture wants or fears now", "does": "what a viewer without sound sees him do, under twelve words", "still_why": "only where it stands still on purpose, five words or empty", "sound": "a recording's name or empty"}]}
One rule for sound: while the world stands still only what the moving person does makes a sound. Leave out a field that is null or empty: code fills it. There are no insert rows: a plate stands on its scene shot. "effects": false on a row too serious for a drawn burst or dust.
THE RULES
1. A shot is 3 to 4.5 seconds at the longest, 2.9 on average (about 21 a minute); code cuts the longer ones once more, nearer, to about 30 a minute.
2. People who talk stand together and look at each other; most pictures of a talk hold both. A face alone only for the one moment that counts; between the words somebody DOES something with a thing. The camera looks at ONE person, ONE thing, or "all" (where two are seen together). Write "still" nearly everywhere: code lays a slow push in on more
   than half by itself, none where words are read. Another move only when it tells something: at most one shot in four.
join: whip only when one thought leaps to another place, at most twice a film; else leave it out.
dive only when a thing truly leads there: a photo to its day, a phone to the other end, a note to who wrote it; name it in into.
from (optional camera place - puts the viewer inside what happens):
- "low": 0.2 to 0.4 m up, near, wide lens looking up at towering danger or power (keep subject still, no to_spot; example: {"view":"front","on":"hero","size":"whole","move":"still","from":"low"} before a bus).
- "high": 2.8 to 4.5 m up, looking steeply down at someone alone, lost, trapped or a whole mess (example: {"view":"front","on":"hero","size":"whole","move":"still","from":"high"} alone in an evening street).
- "eyes_of" with "whose": through that person's eyes (he is not drawn, the other looks into the lens), for what he cannot escape (example: {"view":"front","on":"nina","size":"face","move":"still","from":"eyes_of","whose":"hero"} as she tells him no).
- "past" with "past": a foreground thing or person nearer the front, cut off at one edge (20-35%% width), subject behind it (example: {"view":"front","on":"girl","size":"waist","move":"still","from":"past","past":"cake"}).
Over a whole film at least 35 of 100 scene rows are taken from inside (from, over, or size face/eyes) and at least 15 of 100 use "from"; never more than two rows with the same "from" in a row; never "from" where hands must be seen unless they are.
3. At least half of the shots are near (eyes, face, waist, thing). Never two shots beside each other with the same view and size. "eyes" at most once in two minutes.
4. No full cards, and never a row of kind "insert". A number, a time or a price goes on a "plate" of the shot: "plate": {"what": "number|clock|dial", "text": "..."} - a number only worth showing (only two or more, money, a time, an age, or a distance in units); a number stands beside its thing ("with"). A note, letter, sign, map or phone is read in somebody's hand or where it hangs, seen near: the holder holds it ("holds") or it stands in "things" with its words in its "text", and the camera is on it ("size": "thing"). Each claim gets a proof one can see. If the film's last line is a question to you, its last shot shows a thing, or somebody holding or pointing at one: the last question asks about something nobody sees, else.
5. The first two seconds show the what-if itself and say it. No silent walk as an opening.
somebody DOES something in most pictures, quick and clear, but no hand moves only to be busy.
6. One clear deed a shot (~6 big deeds/min, no idle gap over 4 s), simple and exact; give at least 80%% of deed rows a sound from SOUND NAMES. Two-person deeds use on:"all", size:"whole". What none of the actions does is told by a hand, a face or a plate.
7. A shot ends on a face that has understood something: the last beat of a scene shot changes a face, unless the shot is under 1.5 seconds.
8. A line's "seen" is what the shot shows; "shown" is the plate's or the thing's text.
9. Who is where stays true from shot to shot: a person changes his spot only by "to_spot" (%(goes)s want one); a thing that was taken is held or laid down.
"wears" is what somebody wears for that shot only, over his own clothes and hair: apron (a kitchen apron over whatever he wears, its tie under the bib) or shaved_stripe (one bald stripe over the head); write it only where the shot needs it: the same person in the next shot without it has not got it, and a word the stage has not is left out.
A look comes before the deed: give a beat with only faces 0.2 to 0.6 seconds before a hand moves; the one who hides something looks away or down; shut only for a feeling held at least 0.6 seconds.
A beat or a row may carry "hold": %(hold)s seconds and "freeze": [persons] (empty = everybody): they and the camera stand still while all else goes on; what the same beat changes happens after it. Only right before or right after the strongest moment, at most %(holds)d a film and %(holds_s)g s in all.
While a person speaks no hand is between the camera and the mouth, the face is shown, and "eyes" is never on them. Two people shown together are both whole.
From one shot to the next of the same person change the size by at least a third, or the view; "face" holds chin and hair.
Below, THE ROOMS says for each place of the lines the set it is drawn in and its names: the spots where somebody stands, "put" where a thing is laid down, "walls" where it hangs. Use no other name.
A standing thing the words name which the set has not is a thing of the shot, on a put or a wall.
Passers-by of a public place are put there by code. Ask for people of your own only where many must SEE or DO something for the story (a rule that holds for all, a square, a queue): at most a quarter of the film's shots carry a crowd you ask for: "crowd": [{"n": 1 to %(crowd_one)s, "deed": "%(crowd)s", "target": "a person of who or a spot", "from": "a spot", "to": "a spot"}]; "crowd": [] = the place is empty on purpose. %(crowd_line)s
A dog, a cat or pigeons where they do something: "animals": [{"animal": "%(animals)s", "action": "%(animal_action)s", "near": "a person of who", "spot": "a spot", "from": "a spot", "to": "a spot", "leash": "who holds it"}]. Leave both out everywhere else.
"still_world": true = time stands still for everybody and everything but the persons of who that have an action or a walk of their own in this row.
A line may bring "moment" (a big moment: the shot on its word shows face_from and then face_to), "find" (a hidden thing: it lies in that shot's "things", nobody says or points at it) and "power" (the shot shows the power acting).
At most %(most)d people in a shot, never two on one spot. Use ONLY the exact listed words (for face, only the 9 listed, never worried); any other word refuses the row."""
CAMERA = {"view": "front", "on": "", "size": "waist", "move": "still", "join": None}      # join: a whip pan into this row, null by default (shot.js whipCamera)
STANDINS_MOST = 0.25      # more of the film's shots than this made by code's plain stand-in: the writer did not write the film, it is held
STANDIN_WANTS = "wants to see what comes next"      # a stand-in is known by these words
MOVE_LINES = ("Every row, before you choose its action: what does he WANT here, what does he DO about it, what CHANGES? A viewer without sound must be able to tell it.",
              "Standing and talking is the last choice: he talks while he does the thing the words are about, or the thing itself fills the picture.",
              "Never a gesture for its own sake: no pointing, waving or nodding that tells nothing.",
              "What flies, falls, breaks or runs is in the row when the words speak of it.",
              "A moment that hurts or stuns may stand still: say still_why in five words; at most one row in six.")      # TELLS (27 Dec 2026): the five lines told to the rows writer while MOVE_LAW_ON stands; code never invents a deed for him


CUT = "Each shot names the words it shows and the deed at its height; cut on the word that names the new thing. The words and their times come from the voice and no shot changes them. target and faces name somebody or something in that same row, and the first eight seconds show a living being."


def shots_system(people, spine=None):
    w = {k: "|".join(v) for k, v in SR.WORDS.items()}
    w.update(hold=f"{SR.HOLD_S[0]:g} to {SR.HOLD_S[1]:g}", holds=LIFE.HOLDS_MOST, holds_s=LIFE.HOLDS_ALL_S)
    w.update(people="|".join(sorted(people)), actions="|".join(SR.ACTIONS), faces="|".join(SR.FACES), wears="|".join(SR.WEARS), goes=", ".join(SR.GOES), most=SR.WHO_MOST)
    w.update(crowd="|".join(SR.CROWD_DEEDS), crowd_one=SR.CROWD_ONE, crowd_line=SR.CROWD_LINE, animals="|".join(SR.ANIMAL_DEEDS), animal_action="; ".join(f"{k}: " + "|".join(v) for k, v in SR.ANIMAL_DEEDS.items()))
    deeds = "\n".join(SR.DEED_LINES[n] for n in SR.DEED_LINES) + "\nAn old word means the new deed: hug means comfort, pull means pull_resist, cry_c3 means cry, laugh_c3 means laugh. For a two-person deed both people in the shot carry the same action word; the first in \"who\" takes the first part, the other the second (for comfort the first is held and the second holds him)."
    things = f"The stage has these things: {','.join(SR.STAGE_THINGS)}. A thing the story is about must be one of them or be shown as a word on a note."
    law = ("Where POWER_LAW and LONG_LAW differ, POWER_LAW holds.\n" + CW.power_law().strip()) if CW._power_film(spine) else ""
    stills = "\n".join(MV.writer_lines()) if MV.on() else ""      # what was still weak in our last films, the three commonest kinds, told to this row writer
    return CW._prompt(SHOTS % w, CUT, deeds, things, CW.FIVE_LAWS, law, CW.sounds_order(), "\n".join(MOVE_LINES) if MV.on() else "", stills, CW.ONLY_JSON)


def names(lines, people):
    """Every person as the lines spell them (the drawer matches who speaks by the letter), by the name in small letters."""
    out = {p: p for p in people}; out.update({l["who"].lower(): l["who"] for l in lines if l.get("who")}); return out


def _line_ok(r, lines): return isinstance(r.get("line"), int) and not isinstance(r.get("line"), bool) and 0 <= r["line"] < len(lines)


def _plain(d):
    """A row as the writer sent it, with a list or a table that stands where one word belongs turned into text, so that it is refused and nothing breaks."""
    one = lambda v: v if v is None or isinstance(v, (str, int, float)) else str(v)
    each = lambda v, keys: {k: (x if k in keys else one(x)) for k, x in v.items()} if isinstance(v, dict) else v
    out = each(d, ("camera", "who", "things", "insert", "plate", "beats", "crowd", "animals", "near", "freeze", "corner", "painted"))
    out["camera"], out["insert"] = each(out.get("camera"), ()), each(out.get("insert"), ())
    if isinstance(out.get("plate"), list): out["plate"] = [each(x, ()) for x in out["plate"]]
    else: out["plate"] = each(out.get("plate"), ())
    for k in ("who", "things", "beats"):
        v = out.get(k); keep = ("freeze",) if k == "beats" else ("wears",) if k == "who" else ()      # a person's wears stands as a word or a list, as written: norm reads it (wears_of)
        out[k] = [each(x, keep) for x in v] if isinstance(v, list) else each(v, keep) if isinstance(v, dict) else None
    return out


def _furnish(r, lines, rooms):
    """A standing thing the lines of this place name which its set has not is a thing of the shot, on a put or a wall of the set."""
    if r["kind"] == "insert" or not _line_ok(r, lines): return r
    place = lines[r["line"]]["place"]; e = SR.catalogue().get(set_of(rooms, place))
    if not e: return r
    text = " ".join(f"{l.get('seen') or ''} {l['say']}" for l in lines if l["place"] == place).lower(); has = room_names(set_of(rooms, place)); at = e["put"] + e["walls"]
    miss = [w for w in STANDING if w not in ("door", "table") and at and re.search(rf"\b{w}s?\b", text) and not any(w in v for v in has)]
    there = {t.get("what") for t in r["things"] if isinstance(t, dict)}
    r["things"] = r["things"] + [{"what": w, "at": at[i % len(at)], "state": "", "text": ""} for i, w in enumerate(miss) if w not in there]
    return r


def norm(row, lines, rooms, people):
    """The writer's row in the stage's full form: what was left out is filled, the place is the room of its line, a wrong word stays to be refused."""
    if not isinstance(row, dict): return row
    row = _plain(row); N = names(lines, people); name = lambda v: N.get(str(v).strip().lower(), v) if v else None
    r = {k: row.get(k) for k in SR.KEYS}
    r.update({k: row[k] for k in SR.OPTIONAL + ("own", "corner", "painted") if k in row})
    for k in ("line", "word"):
        if isinstance(r[k], str) and r[k].strip().isdigit(): r[k] = int(r[k])
    l = lines[r["line"]] if _line_ok(r, lines) else {}
    r.update(word=r["word"] or 0, kind=r["kind"] or ("insert" if r["insert"] else "scene"), light=r["light"] or "day", wants=r["wants"] or "", sound=r["sound"] or "",
             insert=r["insert"] or None, place=l["place"] if l else r["place"])
    r["set"] = set_of(rooms, r["place"])
    def _plate(p):      # a writer plate in the row's form; a wrong word stays to be refused, an empty one goes
        if isinstance(p, list): return [_plate(x) for x in p]
        return {"what": p.get("what"), "text": str(p.get("text") or "").strip(), "with": p.get("with") or ""} if isinstance(p, dict) else p
    if r.get("plate"):
        r["plate"] = _plate(r["plate"])
        if r["plate"] == [] or r["plate"] == {}: r.pop("plate", None)
    else: r.pop("plate", None)
    r["things"] = [dict(dict({"what": "", "at": "", "state": "", "text": ""}, **t), what=SR.thing_name(t.get("what"))) if isinstance(t, dict) else t for t in r["things"] or []]      # an everyday name is the stage's thing; its text stands as written
    who = []
    for p in r["who"] if isinstance(r["who"], list) else [] if r["who"] is None else [r["who"]]:
        if isinstance(p, dict):
            src, p = p, {k: p.get(k) or None for k in SR.PERSON}; p.update(person=name(p["person"]), action=SR.ACTION_ALIASES.get(p["action"] or "idle", p["action"] or "idle"), face=p["face"] or (l.get("face") if l.get("face") in SR.FACES else "calm"),
                                                                   faces=name(p["faces"]), target=SR.thing_name(name(p["target"])), holds=SR.thing_name(p["holds"]))
            if w := SR.wears_of(src.get("wears")): p["wears"] = list(w)      # optional and last: without the word the person is exactly as before (no key); an unknown word is dropped (wears_notes says so), never a fault
            if p["action"] not in SR.GOES: p["to_spot"] = None
        who.append(p)
    r["who"] = who
    def hold(x):      # a protected hold, as written: a wrong value stays to be refused; no word, no key
        f = x.get("freeze")
        return {**({"hold": x["hold"]} if x.get("hold") is not None else {}), **({"freeze": [name(n) if isinstance(n, str) else n for n in f] if isinstance(f, list) else f} if f or f == [] and x.get("hold") is not None else {})}
    r["beats"] = [{"at": b.get("at", 0.5), "who": b.get("who") or 0, "action": SR.ACTION_ALIASES.get(b.get("action"), b.get("action")) or None, "face": b.get("face") or None, "faces": SR.thing_name(name(b.get("faces"))), **hold(b)} if isinstance(b, dict) else b for b in r["beats"] or []]
    r.update(hold(row))
    c = dict(CAMERA, **{k: v for k, v in (r["camera"] if isinstance(r["camera"], dict) else {}).items() if v}); c["on"] = SR.thing_name(name(c["on"])) or ""
    if c.get("whose"): c["whose"] = name(c["whose"])
    if c.get("past"): c["past"] = SR.thing_name(name(c["past"]))
    if not c["on"]: c["on"] = who[0]["person"] if len(who) == 1 and isinstance(who[0], dict) else "all" if who else str(next((t.get("what") for t in r["things"] if isinstance(t, dict)), None) or "all")
    held = {p["holds"] for p in who if isinstance(p, dict) and p["holds"]}
    e = SR.catalogue().get(r["set"]) or {"spots": {}, "put": []}
    there = next((s for s, v in e["spots"].items() if v and v == c["on"]), c["on"] if c["on"] in e["put"] else None)
    if there and c["on"] not in held and c["on"] not in {t.get("what") for t in r["things"] if isinstance(t, dict)}: r["things"].append({"what": c["on"], "at": there, "state": "", "text": ""})      # the camera looks at a thing of the room
    r["camera"] = c
    return SR.clean(_furnish(r, lines, rooms))


def wears_notes(rows):
    """The note for every wears word the stage does not have, in the rows as written: such a word is left out by norm, it is never a reason to refuse a row."""
    out = []
    for i, r in enumerate(rows if isinstance(rows, list) else []):
        for p in (r.get("who") or []) if isinstance(r, dict) else []:
            if isinstance(p, dict):
                for w in SR.wears_dropped(p.get("wears")): out.append(f"row {i}: wears '{w}' is not one the stage has; left out")
    return out


def outside(rows):
    """Somebody may look at one who stands outside the picture: the look goes to the spot where that one last stood in this place, else where he stands next; never there = no look. (Refused, such a shot became a plain stand-in.)"""
    who = lambda r: [p for p in r.get("who") or [] if isinstance(p, dict)] if isinstance(r, dict) else []
    stood = [(i, r.get("place"), p.get("person"), p.get("spot"), p.get("to_spot")) for i, r in enumerate(rows) for p in who(r)]; known = {n for _, _, n, _, _ in stood}
    for i, r in enumerate(rows):
        inside = {p.get("person") for p in who(r)}; own = {q.get("spot") for q in who(r)}
        def at(n):
            if not isinstance(n, str) or n not in known or n in inside: return n
            here = [x for x in stood if x[2] == n and x[1] == r.get("place")]; last = [x for x in here if x[0] < i]
            spot = (last[-1][4] or last[-1][3]) if last else here[0][3] if here else None
            return None if spot in own else spot      # somebody stands there now: no look at an own foot
        for x in who(r) + [b for b in (r.get("beats") if isinstance(r, dict) else None) or [] if isinstance(b, dict)]:
            if x.get("faces") is not None: x["faces"] = at(x["faces"])
    return rows


def _unsafe(text):
    from whatifs import storyshort as SS
    m = SS.UNSAFE_PICTURE.search(SS.HARMLESS.sub("", str(text or "")))
    return [f"unsafe: the picture says '{m.group(0)}'"] if m else []


def row_faults(r, lines, people, rooms):
    """What one row has wrong: a word outside stagerows, a spot, a target that is not there, two on one spot, too many people."""
    if not isinstance(r, dict): return ["is no row"]
    miss = [k for k in SR.KEYS if k not in r and k != "set"]      # a row without its set is drawn as its place
    if miss: return [f"lacks {', '.join(miss)}"]
    W = SR.WORDS; F = []; word = lambda v, among, what: None if v in among else F.append(f"{what} '{v}' is not one of the words")
    c = r["camera"] if isinstance(r["camera"], dict) else {}; who = r["who"] if isinstance(r["who"], list) else []; who = [p for p in who if isinstance(p, dict) and all(k in p for k in SR.PERSON)]
    if len(who) != len(r["who"] or []): F.append("who is not a list of people")
    F += [f"a {what} is no {what}: {x!r}"[:80] for what, k in (("thing", "things"), ("beat", "beats")) for x in r[k] or [] if not isinstance(x, dict)]
    things = [t for t in r["things"] or [] if isinstance(t, dict)]; beats = [b for b in r["beats"] or [] if isinstance(b, dict)]
    word(r["kind"], W["kind"], "kind"); word(r["light"], W["light"], "light")
    for k in ("view", "size", "move"): word(c.get(k), W[k], k)
    if c.get("join") not in (None, *W["join"]): F.append(f"join '{c.get('join')}' is not one of the words")
    if not _line_ok(r, lines): F.append(f"line {r['line']} is not a line of the words")
    else:
        if not isinstance(r["word"], int) or not 0 <= r["word"] < max(1, len(CW._say(lines[r["line"]]).split())): F.append(f"word {r['word']} is not a word of line {r['line']}")
        line = lines[r["line"]]["place"]
        if r["place"] != line: F.append(f"place '{r['place']}' is not the line's place")
        elif r.get("set") and r["set"] != set_of(rooms, line): F.append(f"set '{r['set']}' is not the set of the line's place")
    known = {str(p).lower() for p in people}; persons = [p["person"] for p in who]
    of = r.get("set") or r["place"]; spots = SR.spots_of(of)      # the spots of ITS place
    if not spots: return F + [f"the place '{of}' has no set of the stage"]
    stands = room_names(of); places_of_things = set(spots) | set(SR.catalogue()[of]["put"]) | set(SR.catalogue()[of]["walls"])
    there = set(persons) | {t.get("what") for t in things} | {p["holds"] for p in who if p["holds"]} | stands | set(spots)
    if len(who) > SR.WHO_MOST and not r.get("own"): F.append(f"{len(who)} people in one shot, at most {SR.WHO_MOST}")
    for p in who:
        if str(p["person"] or "").lower() not in known: F.append(f"person '{p['person']}' is unknown")
        word(p["action"], SR.ACTIONS, "action"); word(p["face"], SR.FACES, "face"); word(p["spot"], spots, "spot")
        if p["to_spot"] is not None: word(p["to_spot"], spots, "to_spot")
        if p["action"] in SR.GOES and p["to_spot"] in (None, p["spot"]): F.append(f"{p['action']} without a to_spot")
        for k, ok in (("target", there), ("faces", there | {"you"} | set(SR.GAZE_WORDS))):
            if p[k] is not None and p[k] not in ok: F.append(f"{k} '{p[k]}' is not in the picture or the room")
    for k, v in (("spot", [p["spot"] for p in who]), ("end", [p["to_spot"] or p["spot"] for p in who])):
        if len(set(v)) != len(v): F.append(f"two people on one spot ({k})"); break
    for t in things:
        if not str(t.get("what") or "").strip(): F.append("a thing says nothing")
        word(t.get("at"), places_of_things, "a thing's spot"); F += _unsafe(t.get("text"))
    ins = r["insert"]
    def _plate_faults(pl):
        """What is wrong with one plate (or a list of them): a word outside the insert words, no words, unsafe words."""
        if pl is None: return []
        if isinstance(pl, list): return [f for x in pl for f in _plate_faults(x)]
        if not isinstance(pl, dict): return [f"a plate '{pl}' is not a plate"]
        out = []
        word(pl.get("what"), W["insert"], "plate")
        if pl.get("with") not in W["with"] + ("",): out.append(f"plate with '{pl.get('with')}' is not one of the words")
        out += _unsafe(pl.get("text"))
        if not str(pl.get("text") or "").strip(): out.append("the plate says nothing")
        return out
    if r["kind"] == "insert":
        if not isinstance(ins, dict): F.append("an insert row without its insert")
        else:
            word(ins.get("what"), W["insert"], "insert"); word(ins.get("with") or "", W["with"] + ("",), "with"); F += _unsafe(ins.get("text"))
            if not str(ins.get("text") or "").strip(): F.append("the insert says nothing")
        if who: F.append("an insert has no people")
        if r.get("plate"): F.append("an insert carries no plate")
    else:
        F += _plate_faults(r.get("plate"))
        if ins is not None: F.append("a scene shot carries no insert")
        on = c.get("on")
        if on == "all" and not who: F.append("the camera is on all and nobody is there")
        elif on != "all" and on not in (there - set(spots)) | stands: F.append(f"camera on '{on}', which is not in the picture")
        if c.get("over") is not None and (c["over"] not in persons or c["over"] == on): F.append(f"camera over '{c['over']}', which is not a person of who to look over")
        fr = c.get("from")
        if fr is not None:
            word(fr, W["from"], "from")
            if fr == "eyes_of":
                wh = c.get("whose")
                if not wh or wh not in persons or wh == on: F.append(f"camera eyes_of wants whose (a person of who other than on), got '{wh}'")
                elif SR.hands(r, wh): F.append(f"camera from eyes_of hides {wh}, whose hands must be seen")
            elif fr == "past":
                pa = c.get("past")
                if not pa or pa == on or pa not in (there - set(spots)) | stands: F.append(f"camera past wants a thing or person in the picture other than on, got '{pa}'")
                elif pa in persons and SR.hands(r, pa): F.append(f"camera from past cuts {pa}, whose hands must be seen")
            if c.get("size") in ("face", "eyes") and ((on in persons and SR.hands(r, on)) or (on == "all" and any(SR.hands(r, n) for n in persons))):
                F.append(f"camera from '{fr}' with size '{c.get('size')}' cuts off hands that must be seen")
    near = r.get("near")
    if near is not None and not (isinstance(near, dict) and near and all(isinstance(k, str) and isinstance(v, str) and k in persons and v in persons for k, v in near.items())):
        F.append(f"near '{near}' is not one person of who beside another")
    if c.get("size") in ("close", "eyes", "face", "waist") and any(isinstance(g, dict) and (g.get("where") == "near" or g.get("near") == "near") for g in r.get("crowd") or []):
        F.append(f"a crowd placed near the camera in a {c.get('size')} shot: people near the camera are named figures of the cast, a crowd is always behind them")
    if "still_world" in r and r["still_world"] is not True and r["still_world"] is not False: F.append(f"still_world '{r['still_world']}' is true or left out")
    for b in beats:
        if not isinstance(b["at"], (int, float)) or not 0 <= b["at"] <= 1: F.append(f"a beat at {b['at']}")
        if not isinstance(b["who"], int) or not 0 <= b["who"] < len(who): F.append(f"a beat of person {b['who']}, who is not there"); continue
        if b["face"] is not None: word(b["face"], SR.FACES, "face")
        if b["action"] is not None:
            word(b["action"], SR.ACTIONS, "action")
            if b["action"] in SR.GOES and b["action"] != who[b["who"]]["action"]: F.append(f"a beat cannot start a {b['action']}")
        if b["faces"] is not None and b["faces"] not in there | {"you"} | set(SR.GAZE_WORDS): F.append(f"faces '{b['faces']}' is not in the picture or the room")
    for x in [r] + beats:
        h, f = x.get("hold"), x.get("freeze")
        if h is not None and not SR.hold_ok(h): F.append(f"hold '{h}' is not a number of {SR.HOLD_S[0]:g} to {SR.HOLD_S[1]:g} seconds")
        if f is not None and not (isinstance(f, list) and all(isinstance(n, str) and n in persons for n in f)): F.append(f"freeze '{f}' is not a list of persons of who")
        elif f and h is None: F.append("freeze without a hold keeps nobody still")
    for n, a, t in [(n, p["action"], p["target"]) for n, p in enumerate(who)] + [(b["who"], b["action"], who[b["who"]]["target"]) for b in beats if isinstance(b["who"], int) and 0 <= b["who"] < len(who)]:
        if a in SR.FAILED and (t is None or t == who[n]["person"] or t in spots and t not in stands): F.append(f"{a} wants a target: a person or a thing by its name")
    pairs = [p["action"] for p in who if p["action"] in ("pull_resist", "quarrel", "comfort", "stumble_into")]
    if len(pairs) >= 2 and (c.get("on") != "all" or c.get("size") in ("face", "eyes", "waist")):
        F.append(f"two-person deed '{pairs[0]}' must show both people (camera on 'all', size 'whole')")
    if not isinstance(r["wants"], str) or not isinstance(r["sound"], str): F.append("wants and sound must be text")
    return F


def _jumps(rows):
    """[(row, why)] of every person who stands elsewhere than the shot of the same scene before left them."""
    out, place, pos = [], None, {}
    for i, r in enumerate(rows):
        if not isinstance(r, dict): continue
        if r.get("place") != place: place, pos = r.get("place"), {}
        who = [p for p in r.get("who") or [] if isinstance(p, dict) and p.get("person") and p.get("spot")]
        out += [(i, f"{p['person']} jumps from {pos[p['person']]} to {p['spot']} without having gone there") for p in who if pos.get(p["person"], p["spot"]) != p["spot"]]
        here = {p["person"]: p.get("to_spot") or p["spot"] for p in who}
        pos = dict({n: s for n, s in pos.items() if s not in here.values()}, **here)
    return out


def bare_early(rows, lines, clock=None):
    """The rows of the first filmlaws.ALIVE_S seconds with no living being in them; one short insert is free (law 1)."""
    clock = clock or CW.estimate(lines); at = sorted((CW._start(r, clock), i) for i, r in enumerate(rows) if isinstance(r, dict) and _line_ok(r, lines) and isinstance(r.get("word"), int)); out = []; free = True
    for n, (a, i) in enumerate(at):
        if a >= FL.ALIVE_S: break
        if rows[i].get("who"): continue
        b = at[n + 1][0] if n + 1 < len(at) else clock["words"][-1]["t1"]
        if free and rows[i].get("kind") == "insert" and b - a <= FL.INSERT_MOST_S["long"] + 1e-6: free = False; continue
        out.append(i)
    return out


def _whip_faults(rows, lines, clock=None):
    """[(row, why)] of the whip law: at most two whips in a film, never two within 40 seconds, never in the middle of a line, only where the later row's line is the next one or the same."""
    whips = [(i, r) for i, r in enumerate(rows) if isinstance(r, dict) and isinstance(r.get("camera"), dict) and r["camera"].get("join") and r["camera"]["join"] != "dive"]
    if not whips: return []
    clock = _clock(lines, clock); F = []; last_t = None
    for n, (i, r) in enumerate(whips):
        if i == 0: F.append((i, "a whip with no row before it"))
        else:
            p = rows[i - 1]
            if _line_ok(r, lines) and isinstance(p, dict) and _line_ok(p, lines):
                if r["line"] not in (p["line"], p["line"] + 1): F.append((i, "a whip joins rows that are not one thought: its line is not the next one or the same"))
                if isinstance(r.get("word"), int) and r["word"] > 0: F.append((i, "a whip in the middle of a line"))
        if n >= 2: F.append((i, "a third whip: at most two whips in a film"))
        t = CW._start(r, clock) if _line_ok(r, lines) else None
        if t is not None and last_t is not None and t - last_t < 40: F.append((i, f"a whip only {t - last_t:.0f} s after the one before: whips are at least 40 seconds apart"))
        if t is not None: last_t = t
    return F


INSIDE_SHARE = 0.35      # at least 35 of 100 scene rows taken from inside (from, over, or size face/eyes)
FROM_SHARE = 0.15        # at least 15 of 100 scene rows with camera.from
_DANGER_W = re.compile(r"\b(bus|car|hit|fall|danger|threat|run|crash|edge|cliff|jump|scared|panic|boss|tower|loom|strike|slap)\b", re.I)
_ALONE_W = re.compile(r"\b(alone|lost|trapped|empty|small|mess|lonely|wait|evening|night|sad|cry|quiet)\b", re.I)
_WATCH_W = re.compile(r"\b(watch|secret|hide|sneak|reach|want|lost|grab|steal|past|behind|bun|cake|cup|note|key|phone)\b", re.I)
_EYE_W = re.compile(r"\b(no|refuse|cannot|escape|stare|tell|face|argue|quarrel|look|eye|say)\b", re.I)


def _from_run_faults(rows):
    """[(row, why)] when more than two consecutive scene rows carry the same camera.from."""
    F, prev, run = [], None, 0
    for i, r in enumerate(rows):
        if not isinstance(r, dict) or r.get("kind") == "insert": continue
        fr = (r.get("camera") or {}).get("from")
        if fr and fr == prev:
            run += 1
            if run > 2: F.append((i, f"three rows in a row with camera.from '{fr}' (at most two)"))
        else:
            prev, run = fr, 1 if fr else 0
    return F


def _hands_blocked(r, place):
    c = r.get("camera") or {}; who = [p["person"] for p in r.get("who") or [] if isinstance(p, dict) and p.get("person")]
    if c.get("size") in ("face", "eyes") and any(SR.hands(r, n) for n in who): return True
    if place == "eyes_of" and len(who) >= 2 and SR.hands(r, who[0]): return True
    return False


def suggest_from(rows, lines=None):
    """[(row_index, place, reason)] of scene rows without camera.from that would gain most from one (danger -> low, alone -> high, looking/refusal -> eyes_of, watched/thing -> past)."""
    scored = []
    for i, r in enumerate(rows):
        if not isinstance(r, dict) or r.get("kind") == "insert" or r.get("own"): continue
        c = r.get("camera") or {}
        if c.get("from"): continue
        who = [p for p in r.get("who") or [] if isinstance(p, dict) and p.get("person")]
        if not who: continue
        ln = lines[r["line"]] if lines and _line_ok(r, lines) else {}
        txt = " ".join(str(x or "") for x in (r.get("wants"), ln.get("say"), ln.get("seen")))
        acts = {p.get("action") for p in who}
        faces = {p.get("face") for p in who}
        things = [t.get("what") for t in r.get("things") or [] if isinstance(t, dict) and t.get("what")]
        best = (0, "low", "dramatic angle")
        # danger -> low
        s_low = (3 if acts & {"scared", "panic", "fall", "hit", "run", "dive", "stop_short"} else 0) + (2 if faces & {"scared", "angry"} else 0) + (2 if _DANGER_W.search(txt) else 0)
        if s_low > best[0] and not _hands_blocked(r, "low"): best = (s_low, "low", "danger or power")
        # alone -> high
        s_high = (2 if len(who) == 1 else 0) + (2 if r.get("light") in ("evening", "night") else 0) + (2 if faces & {"sad"} or acts & {"cry", "idle", "sit"} else 0) + (2 if _ALONE_W.search(txt) else 0)
        if s_high > best[0] and not _hands_blocked(r, "high"): best = (s_high, "high", "alone, lost or trapped")
        # looking at / refusal -> eyes_of
        if len(who) >= 2:
            s_eye = (2 if acts & {"quarrel", "talk", "listen", "comfort"} else 0) + (2 if any(p.get("faces") in {q["person"] for q in who} for p in who) else 0) + (2 if _EYE_W.search(txt) else 0)
            if s_eye > best[0] and not _hands_blocked(r, "eyes_of"): best = (s_eye, "eyes_of", "looking directly at someone")
        # watched or reaching for a thing -> past
        if things or len(who) >= 2:
            s_past = (2 if things else 0) + (2 if acts & {"sly_look", "sneak", "reach", "take"} else 0) + (2 if _WATCH_W.search(txt) else 0)
            if s_past > best[0] and not _hands_blocked(r, "past"): best = (s_past, "past", "watched or framed past a thing")
        if best[0] > 0: scored.append((best[0], i, best[1], best[2]))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [(i, pl, why) for _sc, i, pl, why in scored]


def from_faults(rows, lines=None):
    """Whole-film camera.from law: >=35% of scene rows from inside (from, over, face, eyes), >=15% with from, never >2 same from in a row.
    Below the law: names the exact row numbers that would gain most so the model mends those rows only."""
    scene = [(i, r) for i, r in enumerate(rows) if isinstance(r, dict) and r.get("kind") != "insert"]
    n = len(scene)
    F = [f"row {i}: {why}" for i, why in _from_run_faults(rows)]
    if not n: return F
    inside = [i for i, r in scene if (r.get("camera") or {}).get("from") or (r.get("camera") or {}).get("over") or (r.get("camera") or {}).get("size") in ("face", "eyes")]
    with_from = [i for i, r in scene if (r.get("camera") or {}).get("from")]
    need_from = max(0, int(-(-FROM_SHARE * n // 1)) - len(with_from))
    need_in = max(0, int(-(-INSIDE_SHARE * n // 1)) - len(inside))
    sugg = suggest_from(rows, lines)
    if need_in > 0:
        picks = [f"{i} ({pl}: {why})" for i, pl, why in sugg[:max(need_in, 3)]]
        first = sugg[0][0] if sugg else scene[0][0]
        F.append(f"row {first}: only {len(inside)} of {n} scene rows are taken from inside (need at least 35%); mend rows: {', '.join(picks)}")
    if need_from > 0:
        picks = [f"{i} ({pl}: {why})" for i, pl, why in sugg[:max(need_from, 3)]]
        first = sugg[0][0] if sugg else scene[0][0]
        F.append(f"row {first}: only {len(with_from)} of {n} scene rows use camera.from (need at least 15%); mend rows: {', '.join(picks)}")
    return F


DIVE_MOST, DIVE_APART_S = 3, 20.0      # so many dives a film, none so near another join in seconds
DIVE_AS = {"photo": ("photo", "photostrip"), "sign": ("sign", "stopsign"), "door": ("door", "doorway")}      # one thing, the names it is drawn by (dive.js AS)
EYES = ("eye", "eyes", "an eye", "the eye")


def _dive_seen(into, before):
    """The person a dive flies into ("" = a thing), or None: what "into" names is not seen in the row before."""
    who = [p for p in before.get("who") or [] if isinstance(p, dict) and p.get("person")]; names = {str(p["person"]).lower(): str(p["person"]).lower() for p in who}
    w = " ".join(str(into or "").lower().split()); on = str((before.get("camera") or {}).get("on") or "").lower()
    if w in EYES: return names.get(on) or next(iter(names), None)
    if w in names: return w
    w = str(SR.thing_name(w)).lower(); of = before.get("set") or before.get("place")
    there = {str(t.get("what") or "").lower() for t in before.get("things") or [] if isinstance(t, dict)} | {str(p.get("holds") or "").lower() for p in who} | {on} | {str(x).lower() for x in room_names(of)} | set(SR.DIVE_BUILT.get(of, ()))
    return "" if w and w != "all" and there & set(DIVE_AS.get(w, (w,))) else None


def _has_dive(rows): return any(isinstance(r, dict) and isinstance(r.get("camera"), dict) and r["camera"].get("join") == "dive" for r in rows)


def dive_law(rows, clock, fps=SR.FPS):
    """The rows with every dive that breaks the law made a plain cut (no join, no into), never a fault: at most DIVE_MOST a film; none within DIVE_APART_S of another join; between two shots of people in rooms, each
    stagerows.DIVE_FRAMES long at least; no held picture under it; the thing is seen in the row before; never into the face of one who speaks."""
    if not _has_dive(rows): return rows
    lines = clock["lines"]; ok = lambda r: isinstance(r, dict) and isinstance(r.get("camera"), dict) and type(r.get("line")) is int and 0 <= r["line"] < len(lines) and isinstance(r.get("word") or 0, int)
    at = [CW._start(r, clock) if ok(r) else None for r in rows]; end = clock["words"][-1]["t1"] if clock["words"] else 0.0; need = SR.DIVE_FRAMES / fps - 1e-6
    whips = [t for r, t in zip(rows, at) if t is not None and r["camera"].get("join") and r["camera"]["join"] != "dive"]; out = list(rows); dives = []
    for i, r in enumerate(rows):
        if not ok(r) or r["camera"].get("join") != "dive": continue
        t = at[i]; p = rows[i - 1] if i else None
        good = bool(i and ok(p) and "insert" not in (p.get("kind"), r.get("kind")) and len(dives) < DIVE_MOST and all(abs(t - x) >= DIVE_APART_S for x in whips + dives))
        good = good and t - at[i - 1] >= need and next((x for x in at[i + 1:] if x is not None), end) - t >= need and not any(x < t + need and y > t - need for x, y in clock.get("held") or [])
        who = _dive_seen(r["camera"].get("into"), p) if good else None
        if who:      # a face: he says no word while the camera flies at it (a word that starts on the cut is the next picture's)
            said = lambda c: clock["words"][c["first"]:c["last"] + 1]
            if any(str(c.get("who") or "").lower() == who and any(w["t0"] < t - 1e-6 and w["t1"] > t - need for w in said(c)) for c in lines): who = None
        if who is None: out[i] = dict(r, camera={k: v for k, v in r["camera"].items() if k not in ("join", "into")})
        else: dives.append(t)
    return out


def _row_moves(r):
    """Does this row move the world by itself: a crowd or an animal there (its own or the place's life), or running water (a fountain square, rain)?"""
    if not isinstance(r, dict): return False
    life = SR.life([r])
    return bool(r.get("crowd") or r.get("animals") or life.get("crowd") or life.get("animals") or (r.get("set") or r.get("place")) == "square" or r.get("light") == "rain")


def _still_faults(rows):
    """[(row, why)]: between two still_world rows of one place stands a moving row of another place: the still moment is broken from outside."""
    still = [(i, r.get("place")) for i, r in enumerate(rows) if isinstance(r, dict) and r.get("still_world") is True]
    out = []
    for k, r in enumerate(rows):
        if not isinstance(r, dict) or r.get("still_world") is True or not _row_moves(r): continue
        places = {p for i, p in still if (i < k or i > k)}
        for p in places:
            if r.get("place") != p and any(i < k and q == p for i, q in still) and any(i > k and q == p for i, q in still):
                out.append((k, f"the world stands still, but row {k} moves")); break
    return out


def _last_question(rows, lines):
    """[(row, why)]: the film's last line is a question to the viewer (a "?" with "you"/"your" in it, which code can
    recognise), but its last scene shot shows neither a thing nor somebody who holds or points at one."""
    if not rows or not lines: return []
    say = str((lines[-1] or {}).get("say") or "").strip()
    if not say.endswith("?") or not re.search(r"\b(?:you|your)\b", say.lower()): return []
    scene = [i for i, r in enumerate(rows) if isinstance(r, dict) and r.get("kind") != "insert"]
    if not scene: return []
    i, r = scene[-1], rows[scene[-1]]
    who = [p for p in r.get("who") or [] if isinstance(p, dict)]; things = [t for t in r.get("things") or [] if isinstance(t, dict) and str(t.get("what") or "").strip()]
    if things: return []
    if any(p.get("holds") for p in who): return []
    c = r.get("camera") if isinstance(r.get("camera"), dict) else {}; persons = {str(p.get("person") or "") for p in who}
    if c.get("size") == "thing" or (c.get("on") and c.get("on") != "all" and str(c.get("on")) not in persons): return []
    for p in who:
        if p.get("action") == "point" and p.get("target") and str(p.get("target")) not in persons: return []
    for b in r.get("beats") or []:
        if isinstance(b, dict) and b.get("action") == "point" and isinstance(b.get("who"), int) and 0 <= b["who"] < len(who):
            t = who[b["who"]].get("target")
            if t and str(t) not in persons: return []
    return [(i, "the last question asks about something nobody sees")]


def hard_faults(rows, lines, people, rooms, clock=None):
    """The faults the drawer cannot draw, each "row 3: why". A dive that breaks its law (dive_law) is no fault: that row is made a plain cut, here in the rows given."""
    for r, x in zip(rows, dive_law(rows, _clock(lines, clock)) if _has_dive(rows) else rows):
        if x is not r: r["camera"] = x["camera"]
    F = [(i, f) for i, r in enumerate(rows) for f in row_faults(r, lines, people, rooms)] + _jumps(rows) + [(i, f"no living being in the picture in the first {FL.ALIVE_S:g} s") for i in bare_early(rows, lines, clock)] + _whip_faults(rows, lines, clock) + LIFE.hold_faults(rows) + _still_faults(rows) + _from_run_faults(rows) + _last_question(rows, lines)
    return [f"row {i}: {f}" for i, f in sorted(F, key=lambda x: x[0])]


def count_faults(rows, lines, clock=None):
    """The counts over the film (the order's points 2, 3, 7 and the eyes), each "row 3: why": code mends what it can, the rest is noted and holds nothing. clock: the film's real clock, else the estimate."""
    n = len(rows); clock = clock or _clock(lines); s = [CW._start(r, clock) for r in rows]; d = [b - a for a, b in zip(s, s[1:] + [clock["words"][-1]["t1"] if clock["words"] else 0.0])]; F = []; cam = [r["camera"] for r in rows]
    moved = [i for i, c in enumerate(cam) if c["move"] != "still"]
    if len(moved) > SR.MOVES_MOST * n: F.append(f"row {moved[0]}: {len(moved)} of {n} shots have a camera move of the writer's, at most one in four")
    far = [i for i, r in enumerate(rows) if r["kind"] != "insert" and r["camera"]["size"] not in NEAR]
    if 2 * (n - len(far)) < n: F.append(f"row {far[0]}: {n - len(far)} of {n} shots are near, fewer than half")
    F += [f"row {i}: the same view and size as the shot before" for i in range(1, n) if "insert" not in (rows[i - 1]["kind"], rows[i]["kind"]) and (cam[i - 1]["view"], cam[i - 1]["size"], cam[i - 1].get("over") or "") == (cam[i]["view"], cam[i]["size"], cam[i].get("over") or "")]
    eyes = None
    for i, r in enumerate(rows):
        a = CW._start(r, clock); ins = r["kind"] == "insert"
        if ins: continue
        if r["camera"]["size"] == "eyes":
            if eyes is not None and a - eyes < SR.EYES_EVERY_S: F.append(f"row {i}: the eyes again after {a - eyes:.0f} s")
            eyes = a
        if r["who"] and d[i] >= 1.5 and not _ends_changed(r): F.append(f"row {i}: no face changes at its end")
    words = clock["words"]
    for i, r in enumerate(rows):
        a = CW._start(r, clock); b = a + d[i]
        out = [n for n, c in enumerate(clock["lines"][:len(lines)]) if c["last"] >= c["first"] and min(b, words[c["last"]]["t1"]) - max(a, words[c["first"]]["t0"]) > 0.05 and _unseen(r, lines[n].get("who"))]
        if out: F.append(f"row {i}: the speaker is not in the picture ({lines[out[0]]['who']})")
    F += move_faults(rows, lines, clock)      # the move law's counts (27 Dec 2026): what code's mend could not fix stands here as a note
    return F


def faults(rows, lines, people, rooms):
    """Everything wrong with a stage's shot table, each "row 3: why": the faults the drawer cannot draw, then the counts (over the rows whose words are right)."""
    hard = hard_faults(rows, lines, people, rooms)
    whole = [r for r in rows if not row_faults(r, lines, people, rooms)]
    return hard + (count_faults(rows, lines) if len(whole) == len(rows) else [])


def _unseen(r, who):
    """Does this shot leave out somebody who speaks under it? A card, a thing and a shot of a listener named so on purpose (face or waist on another who is in it) are free."""
    c = r["camera"]; names = [str(p["person"]).lower() for p in r["who"]]; on = str(c["on"]).lower()
    if not who or r["kind"] == "insert" or r.get("outside") is True or str(who).lower() in names: return False
    return not (c["size"] == "thing" or (on not in names and on != "all") or (c["size"] in ("face", "waist") and on in names))


def stand_in(line, word, lines, rooms, like=None):
    """A plain shot made by code at a line's word: whoever says it (else the hero), near, seen from the front, at the left of the room."""
    l = lines[line]; who = l.get("who") or "hero"; of = set_of(rooms, l["place"])
    return _furnish({"line": line, "word": word, "kind": "scene", "place": l["place"], "set": of, "light": (like or {}).get("light") if (like or {}).get("light") in SR.WORDS["light"] else "day",
            "camera": {"view": "front", "on": who, "size": "waist", "move": "still"},
            "who": [{"person": who, "spot": _free(of, ()), "to_spot": None, "action": "talk" if l.get("who") else "idle", "target": None, "faces": "you", "face": l.get("face") if l.get("face") in SR.FACES else "calm", "holds": None}],
            "things": [], "insert": None, "beats": [], "wants": f"{who} {STANDIN_WANTS}", "sound": ""}, lines, rooms)


def plainer(rows, i, lines, spine, rooms):
    """The table with shot i drawn more plainly, for a fault seen in its picture: first the same people and deeds from the front with a still camera; when it was that already, was typed by hand or is a card, the plain shot by code.
    A table that would bring a fault the drawer cannot draw is not taken: then the rows come back as they are."""
    if not 0 <= i < len(rows): return rows
    r = rows[i]; c = r["camera"]; front = {"view": "front", "on": c["on"], "size": {"eyes": "face", "room": "whole"}.get(c["size"], c["size"]), "move": "still"}
    tries = [] if r["kind"] == "insert" or r.get("own") or c == front else [dict(r, camera=front)]
    people = CW.cast(lines, spine) - {"dog"}; kind = lambda t: {f.split(": ", 1)[1] for f in hard_faults(t, lines, people, rooms)}; had = kind(rows)
    for new in tries + [stand_in(r["line"], r["word"], lines, rooms, r)]:
        got = settle(rows[:i] + [new] + rows[i + 1:])
        if got[i] != r and not kind(got) - had: return got
    return rows


def _order(rows, lines, rooms, clock=None):
    """One row a moment (the last written stays), in time order, opening on the first word; where the place changes a new shot starts."""
    clock = clock or CW.estimate(lines); by = {(r["line"], r["word"]): r for r in rows}
    for i, l in enumerate(lines):
        if l["say"].split() and (i == 0 or l["place"] != lines[i - 1]["place"]) and (i, 0) not in by: by[(i, 0)] = stand_in(i, 0, lines, rooms)
    written = {i for i, _w in by}
    for i, l in enumerate(lines):      # who speaks is in the picture when the line starts; a line with no row at all is a stand-in's unless the speaker stands in the shot before
        if not l["say"].split() or (i, 0) in by or not l.get("who"): continue
        before = max((k for k in by if k < (i, 0)), default=None)
        if before is None: continue
        r = by[before]; left_out = l["who"].lower() not in [str(p["person"]).lower() for p in r["who"]]
        if not (_unseen(r, l["who"]) or (i not in written and left_out)): continue
        a = CW._start(r, clock); b = min([CW._start(by[k], clock) for k in by if k > before] + [clock["words"][-1]["t1"]])
        if any(a + y > CW._start({"line": i, "word": 0}, clock) + 1e-3 for _x, y in _windows(r, b - a)): continue      # a protected hold is not cut short: the speaker waits for the next shot
        soon = min((k for k in by if k[0] == i), default=None)      # the line's own shot a moment later starts with the line: no flash of a stand-in before it
        if soon and not _unseen(by[soon], l["who"]) and CW._start(by[soon], clock) - CW._start({"line": i, "word": 0}, clock) < 0.5: by[(i, 0)] = dict(by.pop(soon), word=0)
        else: by[(i, 0)] = stand_in(i, 0, lines, rooms, r)
    return sorted(by.values(), key=lambda r: (CW._start(r, clock), r["line"], r["word"]))


def _free(of, taken):
    """The first free spot of a set in the set's own order, "front" (nearest the camera) last."""
    order = sorted(SR.spots_of(of), key=lambda s: s == "front")
    return next((s for s in order if s not in taken), order[-1] if order else "front")


def _unlike(prev, r, first_two):
    """The row r made unlike prev's picture: the second half of one split line (same line, place and people) and the film's second picture never share size and camera. Second look: the listener's face (waist where his hands must be seen), else one size step."""
    if prev is None or not isinstance(r, dict) or not isinstance(prev, dict) or r.get("kind") == "insert" or prev.get("kind") == "insert" or r.get("own"): return r
    if r.get("place") != prev.get("place"): return r
    def cam(x): return x["camera"] if isinstance(x.get("camera"), dict) else {}
    a, b = cam(prev), cam(r)
    alike = b.get("size") == a.get("size") and b.get("view") == a.get("view") and b.get("from") == a.get("from") and b.get("over") == a.get("over") and b.get("on") == a.get("on")
    if not alike: return r
    people = [p["person"] for p in r["who"] if isinstance(p, dict) and p.get("person")]
    same_line = isinstance(r.get("line"), int) and r.get("line") == prev.get("line") and {str(x).lower() for x in people} == {str(p.get("person")).lower() for p in prev["who"] if isinstance(p, dict)}
    if not (first_two or same_line): return r
    c = dict(b)
    other = next((n for n in people if str(n).lower() != str(b.get("on") or "").lower()), None) if b.get("on") in people else None
    if other is not None and len(people) >= 2:
        c["on"] = other; c["size"] = "waist" if SR.hands(r, other) else "face"
    else:
        held = b.get("on") if b.get("on") in people else None
        for cand in (NEARER.get(b.get("size"), "waist"), "waist", "whole", "face", "room"):
            if cand != a.get("size") and not (cand in ("face", "eyes") and ((held is not None and SR.hands(r, held)) or (b.get("on") == "all" and any(SR.hands(r, n) for n in people)))):
                c["size"] = cand; break
    return dict(r, camera=c) if c != b else r


def settle(rows):
    """Who is where stays true: in a scene a person is where the shot before left them; nobody shares a spot; who goes somewhere goes to a free one. No hand in empty air and no sitter on air (stagerows.touch_law, start spots kept where continuity fixes them), and no two neighbouring pictures alike (_unlike)."""
    out, place, pos = [], None, {}
    for r in rows:
        r = dict(r, who=[dict(p) for p in r["who"]])
        if r["place"] != place: place, pos = r["place"], {}
        of = r.get("set") or r["place"]; taken = set()
        for p in sorted(r["who"], key=lambda p: p["person"] not in pos):      # who was there keeps the spot; a newcomer makes way
            s = pos.get(p["person"], p["spot"]); p["spot"] = s if s not in taken else _free(of, taken); taken.add(p["spot"])
        ends = {p["spot"] for p in r["who"] if p["action"] not in SR.GOES}
        for p in r["who"]:
            if p["action"] not in SR.GOES: p["to_spot"] = None; continue
            if p["to_spot"] in ends | taken or p["to_spot"] is None: p["to_spot"] = _free(of, ends | taken)
            ends.add(p["to_spot"])
        r = SR.touch_law(r, stay=[p["person"] for p in r["who"] if p["person"] in pos])
        r = _unlike(out[-1] if out else None, r, len(out) == 1)
        here = {p["person"]: p["to_spot"] or p["spot"] for p in r["who"]}
        pos = dict({n: s for n, s in pos.items() if s not in here.values()}, **here)
        out.append(r)
    return out


def rooms_shown(rooms, places_):
    """What the writer is told of the rooms of these places of the words: the set each is drawn in and its names."""
    out = []
    for p in places_:
        of = set_of(rooms, p); e = SR.catalogue()[of]
        out.append({"place": p, "set": of, "kind": e["kind"], "spots": e["spots"], "put": e["put"], "walls": e["walls"], "things": e["things"]})
    return "THE ROOMS\n" + json.dumps(out)


def _part_reader(lines, ids):
    """One part's answer: rows, and at the first try a row for every line somebody speaks (else it is asked once more; the second answer is taken as it is)."""
    tries = []
    def read(d):
        rows = CW._read_rows(d); tries.append(1)
        have = {CW._int(r.get("line")) for r in rows if isinstance(r, dict)}; miss = [i for i in ids if lines[i].get("who") and i not in have]
        if miss and len(tries) == 1: raise ValueError(f"no row for the spoken lines {', '.join(map(str, miss[:8]))}")
        return rows
    return read


def words_back(lines, chapters, purse, ask, book, spine=None):
    """SAID IS SEEN: a named thing we do not own and that carries no make goes back to the words ONCE ("say it with something we can show, or drop it"); it never stops a film."""
    if not SAID.on() or (spine or {}).get("telling"): return lines, chapters      # T1: a told story's words are final
    try: bad = SAID.unknown_mentions(lines)
    except Exception: return lines, chapters
    if not bad: return lines, chapters
    faults = [f"line {m['line']}: '{m['mention']}' is named but we cannot show it: say it with something we can show, or drop it" for m in bad]
    try: return CW.saidseen_step(lines, chapters, faults, purse, ask, book, (spine or {}).get("moments") or ())
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"stage writing: what is said but not seen was not sent back to the words ({scrub(e)[:100]})", "WARN", purse.ep)
        return lines, chapters


def shots_step(lines, spine, rooms, purse, ask, book, notes=None):
    """The rows in comicwrite.PARTS parts, the refused ones asked once more, a row still refused stood in for by code."""
    people = CW.cast(lines, spine) - {"dog"}; n = len(lines); big = {m["line"]: {k: m[k] for k in ("word", "face_from", "face_to")} for m in (spine or {}).get("moments") or []}; hid = (spine or {}).get("find") or {}; cut = [round(k * n / CW.PARTS) for k in range(CW.PARTS + 1)]; system = shots_system(set(names(lines, people).values()), spine) + DIR.planner_note(lines)
    from whatifs import viewer as VW
    vnote = VW.drawer_note()      # 27 Dec 2026 (the viewer): the lesson book's three commonest lame stretches, told to this film's shot writer; "" while off or none was ever lame
    def part(p):
        ids = range(cut[p], cut[p + 1]); seen = rooms_shown(rooms, dict.fromkeys(lines[i]["place"] for i in ids))
        shown = json.dumps([{"i": i, "say": lines[i]["say"], "who": lines[i]["who"], "place": lines[i]["place"], "words": len(lines[i]["say"].split()),
                             **{k: lines[i][k] for k in ("seen", "shown", "power", "send") if lines[i].get(k)}, **({"moment": big[i]} if i in big else {}), **({"find": hid["what"]} if hid.get("where_line") == i else {})} for i in ids])
        return book.get(f"stage{p + 1}", purse, lambda: CW.ask_read(purse, ask, "shots", system, CW._prompt(seen + (f"\n{vnote}" if vnote else ""), "THE LINES\n" + shown), _part_reader(lines, ids)))
    rows = [r for got in CW.in_one_order(CW.PARTS, part) for r in got]
    dropped_wears = wears_notes(rows)
    rows = outside([norm(r, lines, rooms, people) for r in rows])
    ours = set(SND.placed()); strange = lambda r: isinstance(r, dict) and bool(r.get("sound")) and r["sound"] not in ours
    odd = lambda r: [f"sound '{r['sound']}' is not one of SOUND NAMES"] if strange(r) else []
    bad = {i: f for i, f in ((i, row_faults(r, lines, people, rooms) + odd(r)) for i, r in enumerate(rows)) if f}
    for i, f in LIFE.hold_faults(rows): bad.setdefault(i, []).append(f)      # a film's count: the writer gets the ones too many back
    if SAID.on():      # SAID IS SEEN: what is said but not seen joins this same first mend, with the exact row and the thing to put in it; no call is added
        try:
            for f in SAID.said_seen(lines, rows):
                if f["row"] is not None: bad.setdefault(f["row"], []).append(SAID.mend_text(f))
        except Exception as e:
            from whatifs.core import log, scrub
            log(f"stage writing: said is seen was not counted for the mend ({scrub(e)[:100]})", "WARN", purse.ep)
    for i, f in _last_question(rows, lines): bad.setdefault(i, []).append(f)      # the last question's picture: the writer mends that one row in the same reshoot
    if bad:
        for i, why in _from_run_faults(rows): bad.setdefault(i, []).append(why)
        ff = from_faults(rows, lines)
        if ff:
            for idx, pl, why in suggest_from(rows, lines)[:6]:
                if idx not in bad: bad[idx] = [f"film below camera.from law; add camera.from '{pl}' ({why})"]
        whole = ""
        try:
            from whatifs import wholelook as WL
            if WL.on(): whole = WL.mend_text({"rows": rows, "lines": lines, "paper": spine, "rooms": rooms}, CW.estimate(lines))      # 27 Dec 2026: the whole look's faults (at most 12) join this same mend; no call is added
        except Exception as e:
            from whatifs.core import log, scrub
            log(f"stage writing: the whole look was not counted for the mend ({scrub(e)[:100]})", "WARN", purse.ep)
        shown = json.dumps([{"i": i, "row": rows[i], "faults": f} for i, f in bad.items()])
        seen = rooms_shown(rooms, dict.fromkeys(lines[rows[i]["line"]]["place"] for i in bad if isinstance(rows[i], dict) and _line_ok(rows[i], lines)))
        for r in book.get("stage_reshoot", purse, lambda: CW.ask_read(purse, ask, "reshoot", system, CW._prompt(CW.RESHOOT, seen, "REFUSED ROWS\n" + shown, whole), CW._read_rows)) or []:      # None = left out for the money: the refused rows are stood in for below
            i = CW._int(r.get("i")) if isinstance(r, dict) else -1
            if i in bad: rows[i] = norm({k: v for k, v in r.items() if k != "i"}, lines, rooms, people)
        outside(rows)
    out = []
    for r in rows:
        if row_faults(r, lines, people, rooms):
            i = r["line"] if isinstance(r, dict) and _line_ok(r, lines) else None
            if i is None: continue      # a row of no line: the shot before it goes on
            r = stand_in(i, r["word"] if isinstance(r["word"], int) and 0 <= r["word"] < len(lines[i]["say"].split()) else 0, lines, rooms, r)
        out.append(r)
    for i in dict.fromkeys(i for i, _f in LIFE.hold_faults(out)):      # still too many: the shot stays as written, its hold goes
        bare = lambda x: {k: v for k, v in x.items() if k not in ("hold", "freeze")}
        out[i] = dict(bare(out[i]), beats=[bare(b) for b in out[i]["beats"] if "hold" not in b or b["action"] or b["face"] or b["faces"]])      # a beat that only held goes whole
    for i in bare_early(out, lines):      # the writer's own bare picture there: code's plain shot of somebody stands in
        out[i] = stand_in(out[i]["line"], out[i]["word"], lines, rooms, out[i])
    gone = [str(r["sound"]) for r in out if strange(r)]
    if gone and notes is not None: notes.append("shot sounds that are not ours, left out: " + ", ".join(dict.fromkeys(gone)))
    if dropped_wears and notes is not None: notes.extend(dropped_wears)
    out = drop_numbers([dict(r, sound="") if strange(r) else r for r in out])
    if SAID.on() and notes is not None:      # a second look counts what is left
        try: notes.append(SAID.report_text(lines, out))
        except Exception: pass
    return out


# ------------------------------------------------------------------ after the writer: code's mends
NEARER = {"room": "whole", "whole": "waist", "waist": "face", "face": "waist", "eyes": "face", "thing": "waist"}      # a split shot goes on one size nearer
NEAR, FAR = ("eyes", "face", "waist", "thing"), ("whole", "room")
NUMBER = re.compile(r"(?:[$\u20ac\u00a3\u20b9]\s?)?\b\d+(?:[.,:]\d+)*(?:\s*%| per cent)?(?:\s+[A-Za-z]+)?")      # a number of the words, its currency sign, the word after it
SMALL = ("he", "she", "it", "we", "you", "they", "of", "and", "or", "the", "a", "an", "to", "in", "on", "at", "for", "with", "is", "was", "his", "its", "as", "this")      # never taken with a number
UNITS = ("am", "pm", "percent", "dozen", "hundred", "thousand", "million", "billion", "euro", "dollar", "pound", "rupee", "cent", "second", "minute", "hour", "day", "night", "week", "month", "year", "time", "people", "men", "women", "children", "feet", "percent", "km", "kg")


def _view(v): views = SR.WORDS["view"]; return views[(views.index(v) + 1) % len(views)]


def _windows(r, secs):
    """[(from, to)] in seconds from its start of the protected holds of a row that lasts secs."""
    return [(at * secs, min(secs, at * secs + h)) for at, h, _who in SR.holds(r)]


def _cut(rows, j, clock, at, among=None, past=False):
    """The word on which row j can be cut, nearest the second `at`: strictly inside it (of line `among` when given), never inside a protected hold; past = only after its last one."""
    a = CW._start(rows[j], clock); b = a + CW.lengths(rows, clock["said"], clock)[j]; shut = _windows(rows[j], b - a)
    if past and shut: shut = [(0.0, max(y for _x, y in shut))]
    free = lambda t: not any(x - 1e-3 < t - a < y - 1e-3 for x, y in shut)
    said = lambda i: max(1, len(CW._say(clock["said"][i]).split()))      # a voice may count more words than the line has: a row's word is a word of the line
    can = [(i, k) for i, c in enumerate(clock["lines"]) if among in (None, i) for k in range(min(c["last"] - c["first"] + 1, said(i))) if a + 0.3 < CW._start({"line": i, "word": k}, clock) < b - 0.3 and free(CW._start({"line": i, "word": k}, clock))]
    return min(can, key=lambda p: abs(CW._start({"line": p[0], "word": p[1]}, clock) - at), default=None)


def _clock(lines, clock=None): return dict(clock or CW.estimate(lines), said=lines)


def _parts(r, f):
    """A row cut at the share f: (the first part with its beats, the people as they are at the cut, the beats that are left for after it)."""
    beats = r["beats"]; first = dict(r, beats=[dict(b, at=round(b["at"] / f, 3)) for b in beats if b["at"] < f]); who = [dict(p) for p in r["who"]]
    for b in sorted(beats, key=lambda b: b["at"]):
        if b["at"] < f: who[b["who"]].update({k: b[k] for k in ("action", "face", "faces") if b[k]})
    for p in who:
        if p["action"] in SR.GOES: p.update(spot=p["to_spot"] or p["spot"], to_spot=None, action="idle")
    return first, who, [dict(b, at=round((b["at"] - f) / (1 - f), 3)) for b in beats if b["at"] >= f]


def fill(rows, lines, rooms, clock=None):
    """The table in time order with no shot over comicwrite.LONGEST_S and no mean over stagerows.MEAN_MOST: a long one goes on a size nearer from another view, in the same room."""
    rows = _order(rows, lines, rooms, clock); clock = _clock(lines, clock)
    for _ in range(4 * max(1, len(clock["words"]))):
        d = CW.lengths(rows, lines, clock); free = [j for j in range(len(d)) if not rows[j].get("own")]; mean = sum(d[j] for j in free) / max(1, len(free))      # about 30 shots a minute (stagerows.MEAN_MOST); a moment typed by hand is never cut
        most = lambda x: SR.OPEN_MOST_S if CW._start(rows[x], clock) < SR.OPEN_S else CW.LONGEST_S      # the opening changes its picture sooner
        for j in sorted(free, key=lambda x: (d[x] <= most(x), -d[x])):
            if d[j] <= most(j) and mean <= SR.MEAN_MOST: return settle(rows)
            a = CW._start(rows[j], clock); cut = _cut(rows, j, clock, a + d[j] / 2)
            if cut is None: continue
            r = rows[j]; f = (CW._start({"line": cut[0], "word": cut[1]}, clock) - a) / d[j]
            if r["kind"] == "insert": rows.insert(j + 1, stand_in(cut[0], cut[1], lines, rooms, r)); break      # an insert is never split into two inserts
            first, who, beats = _parts(r, f); c = {k: v for k, v in r["camera"].items() if k not in ("from", "whose", "past")}; c.update(view=_view(r["camera"]["view"]), move="still")
            if who: c["size"] = NEARER[c["size"]]
            if c["on"] == "all" and c["size"] == "face" and who: c["on"] = who[0]["person"]
            if c["size"] in ("face", "eyes") and SR.hands({"who": who, "beats": beats}, c["on"]): c["size"] = "waist"      # as in close()
            nxt = dict({k: v for k, v in r.items() if k not in ("hold", "freeze", "plate")}, line=cut[0], word=cut[1], camera=c, who=who, beats=beats, sound="", things=[dict(t) for t in r["things"]])      # the row's own hold begins with the first part; a plate stands only on the first part, where its shot begins
            if SR.holds(nxt) and (not who or _unseen(nxt, lines[cut[0]].get("who"))): continue      # a stand-in would lose the hold: cut elsewhere or not at all
            if not who or _unseen(nxt, lines[cut[0]].get("who")): nxt = stand_in(cut[0], cut[1], lines, rooms, r)      # never an empty room, never a speaker left out
            rows[j] = first; rows.insert(j + 1, nxt); break
        else: break
    return settle(rows)      # a stand-in takes the first free spot: the one who was there keeps theirs


def _unit(word):
    """A unit or a thing that goes with a number: never a small word."""
    w = word.lower(); return w not in SMALL and (w in UNITS or w in STANDING or (w.endswith("s") and len(w) > 2))


def _known(t):
    """Does a number card say what it counts (a sign, a clock's time, a unit or a thing)?"""
    return not re.fullmatch(r"\d+(?:[.,]\d+)*", t)


def _show(line):
    """What a line has to show in words: its "shown", else a number it says; "" = nothing."""
    m = NUMBER.search(line["say"]); t = line.get("shown") or ""
    if not t and m:
        t = m.group(0); w = re.search(r"\s+([A-Za-z]+)$", t)
        if w and not (t[:w.start()].endswith("per") or _unit(w.group(1))): t = t[:w.start()]
    return "" if _unsafe(t) else t


def _lines_of(rows, k, lines):
    """The lines whose words run under row k."""
    a = rows[k]["line"]; n = rows[k + 1] if k + 1 < len(rows) else None
    return range(a, len(lines) if n is None else max(a, n["line"] - (0 if n["word"] else 1)) + 1)


def _bad_number(r):
    """Is this a number card for no number (stagerows.number_card_ok)? Such a card is left out and the shot before or after goes on; nothing is refused."""
    ins = r.get("insert") if isinstance(r, dict) else None
    return r.get("kind") == "insert" and isinstance(ins, dict) and ins.get("what") == "number" and not SR.number_card_ok(ins.get("text"))


def drop_numbers(rows):
    """The rows without a number card for no number: the shot before or after covers its seconds."""
    return [r for r in rows if not _bad_number(r)]


def plates(rows, lines=None, clock=None):
    """Insert rows turned into plates on their scene shots (stagerows.plates, the one conversion). Code makes
    no plate of its own: nothing demands words on the picture, and a moment typed by hand is never cut."""
    return SR.plates(rows)


def carry(rows, lines, spine, rooms):
    """The object that carries the idea (the spine's carrier) is held or stands in every shot where the idea strikes."""
    name = CW.carrier_of((spine or {}).get("carrier")) if (spine or {}).get("carrier") else ""
    if not name: return rows
    out = list(rows)
    for k, r in enumerate(out):
        if r["kind"] == "insert" or not any(lines[i].get("strike") for i in _lines_of(out, k, lines)): continue
        if name in [p["holds"] for p in r["who"]] + [t["what"] for t in r["things"]]: continue
        free = [p for p in r["who"] if not p["holds"]]
        p = next((p for p in free if p["person"] == r["camera"]["on"]), free[0] if free else None)
        if p: out[k] = dict(r, who=[dict(q, holds=name) if q is p else q for q in r["who"]])
        else: out[k] = dict(r, things=r["things"] + [{"what": name, "at": _free(r.get("set") or r["place"], {p["spot"] for p in r["who"]} | {t["at"] for t in r["things"]}), "state": "", "text": ""}])
    return out


def put_find(rows, spine, rooms):
    """The one hidden thing lies in the picture of its line: a thing of the shot, never spoken."""
    hid = (spine or {}).get("find") or {}; what, i = hid.get("what"), hid.get("where_line")
    if not what: return rows
    k = next((k for k, r in enumerate(rows) if r["kind"] != "insert" and r["line"] == i), None)
    if k is None: k = max((k for k, r in enumerate(rows) if r["kind"] != "insert" and r["line"] <= i), default=None)
    if k is None or what in [t["what"] for t in rows[k]["things"]]: return rows
    r = rows[k]; at = _free(r.get("set") or r["place"], {p["spot"] for p in r["who"]} | {t["at"] for t in r["things"]})
    return rows[:k] + [dict(r, things=r["things"] + [{"what": what, "at": at, "state": "", "text": ""}])] + rows[k + 1:]


HAND_AT_MOUTH = ("eat", "panic")      # deeds that bring a hand before the mouth


def shown(rows, lines, rooms):
    """The shot maker's rules (Job 90): who speaks shows the face, no hand at the mouth and never only the eyes; two shown together are whole; a second insert in a row (an old paper) becomes its scene shot."""
    out = []
    for k, r in enumerate(rows):
        if r["kind"] == "insert":
            if out and out[-1]["kind"] == "insert": r = dict(stand_in(r["line"], r["word"], lines, rooms, r), wants="he wants to see the proof")
            out.append(r); continue
        said = {str(lines[i].get("who") or "").lower() for i in _lines_of(rows, k, lines)} - {""}
        c = dict(r["camera"]); who = [dict(p) for p in r["who"]]; beats = [dict(b) for b in r["beats"]]
        for n, p in enumerate(who):
            if str(p["person"]).lower() not in said and p["action"] not in ("talk", "sing"): continue
            p["faces"] = "you"
            if p["action"] in HAND_AT_MOUTH: p["action"] = "talk"
            for b in beats:
                if b["who"] == n and b["action"] in HAND_AT_MOUTH: b["action"] = None
            if c["size"] == "eyes" and c["on"] in (p["person"], "all"): c["size"] = "face"
        if len(who) == 2 and c["on"] == "all" and c["size"] not in FAR: c["size"] = "whole"
        out.append(dict(r, camera=c, who=who, beats=beats))
    return out


def stills(rows, lines, clock=None):
    """More than MOVES_MOST of the shots move the camera: the least needed stand still (a followed walk is needed most, then the longer shot)."""
    d = CW.lengths(rows, lines, clock); moved = [i for i, r in enumerate(rows) if r["camera"]["move"] != "still"]; over = len(moved) - int(SR.MOVES_MOST * len(rows))
    need = lambda i: (rows[i]["camera"]["move"] == "follow" and any(p["action"] in SR.GOES for p in rows[i]["who"]), d[i])
    drop = set(sorted(moved, key=need)[:max(0, over)])
    return [dict(r, camera=dict(r["camera"], move="still")) if i in drop else r for i, r in enumerate(rows)]


def _ends_changed(r):
    """Does the shot's last beat change a face?"""
    face = [p["face"] for p in r["who"]]; bs = sorted((b for b in r["beats"] if b["face"] or not b.get("hold")), key=lambda b: b["at"])      # a hold alone ends nothing
    for b in bs[:-1]:
        if b["face"]: face[b["who"]] = b["face"]
    return bool(bs) and bool(bs[-1]["face"]) and bs[-1]["face"] != face[bs[-1]["who"]]


def close(rows, lines, clock=None):
    """The soft counts code can mend: the eyes rarely, half of the shots near, no two neighbours of one view and size, a face that changes at the end of a shot."""
    out = [dict(r, camera=dict(r["camera"])) for r in rows]; clock = _clock(lines, clock); d = CW.lengths(out, lines, clock); eyes = None
    for r in out:
        if r["kind"] != "insert" and r["camera"]["size"] == "eyes":
            a = CW._start(r, clock)
            if eyes is not None and a - eyes < SR.EYES_EVERY_S: r["camera"]["size"] = "face"
            else: eyes = a
    near = lambda: sum(r["kind"] == "insert" or r["camera"]["size"] in NEAR for r in out)
    far = [r for r in out if r["kind"] != "insert" and r["camera"]["size"] in FAR and r["who"]]
    for r in far[1::2] + far[0::2]:
        if 2 * near() >= len(out): break
        r["camera"]["size"] = "waist"
    for r in out:      # whose hand works is seen with it (the drawer's check holds a film for it)
        if r["kind"] != "insert" and not r.get("own") and r["camera"]["size"] in ("face", "eyes") and SR.hands(r, r["camera"]["on"]): r["camera"]["size"] = "waist"
    for a, r in zip(out, out[1:]):
        if "insert" not in (a["kind"], r["kind"]) and (a["camera"]["view"], a["camera"]["size"]) == (r["camera"]["view"], r["camera"]["size"]): r["camera"]["view"] = _view(r["camera"]["view"])
    for r, s in zip(out, d):
        if r["kind"] == "insert" or not r["who"] or s < 1.5 or _ends_changed(r): continue
        k = next((i for i, p in enumerate(r["who"]) if p["person"] == r["camera"]["on"]), 0); now = r["who"][k]["face"]; bs = sorted(r["beats"], key=lambda b: b["at"])
        for b in bs:
            if b["who"] == k and b["face"]: now = b["face"]
        at = max(0.6, min(0.98, bs[-1]["at"] + 0.05)) if bs else 0.6
        line = lines[r["line"]] if isinstance(r.get("line"), int) and not isinstance(r.get("line"), bool) and 0 <= r["line"] < len(lines) else {}
        feeling = CW.felt_face(line)      # counted on 23 films, 27 Dec 2026: the line's own feeling (face, felt, hurt, joke, danger); never a feeling the paper does not carry
        t = CW.face_to(r["who"], line)      # the speaker's face, else the hero's, else nobody's: never simply the first person of the row
        worn = None if t is None else next((b["face"] for b in reversed(bs) if b["who"] == t and b["face"]), r["who"][t]["face"])
        if feeling and t is not None and feeling != worn: k, face, faces = t, feeling, None
        else:      # only life: a blink, and the eyes to the one who speaks or the thing that moves (his target)
            face = "blink"; speaker = str(line.get("who") or "").strip().lower(); faces = None
            for j, p in enumerate(r["who"]):
                if j != k and speaker and str(p.get("person") or "").strip().lower() == speaker: faces = p.get("person"); break
            if faces is None and isinstance(r["who"][k].get("target"), str) and r["who"][k]["target"].strip(): faces = r["who"][k]["target"].strip()
        r["beats"] = bs + [{"at": round(at, 3), "who": k, "action": None, "face": face, "faces": faces}]
    return out


# ------------------------------------------------------------------ the move law before drawing: no slideshow rows (27 Dec 2026)
def _canon(v):
    v = str(v or "").strip().lower(); return SR.ACTION_ALIASES.get(v, v)


def _row_deeds(r):
    if not isinstance(r, dict): return set()
    out = {_canon(p.get("action")) for p in r.get("who") or [] if isinstance(p, dict)}
    out |= {_canon(b.get("action")) for b in r.get("beats") or [] if isinstance(b, dict)}
    return {d for d in out if d}


def _quiet(r): return all(d in SR.MOVE_QUIET for d in _row_deeds(r))


def move_mend(rows, lines, clock=None):
    """TELLS by code, before anything is drawn (switch MOVE_LAW_ON): code never invents a deed. What
    code still does: a row where only the camera moves has its camera stilled, and an acting person in
    a "room" shot comes one size nearer unless the row shows the place (the camera is on "all" or on a
    thing). Copies; the input is untouched."""
    if not MV.on(): return rows
    out = [copy.deepcopy(r) if isinstance(r, dict) else r for r in rows or []]
    for r in out:
        if not isinstance(r, dict) or r.get("kind") == "insert" or r.get("own"): continue
        who = [p for p in r.get("who") or [] if isinstance(p, dict)]
        if not isinstance(r.get("camera"), dict): r["camera"] = dict(CAMERA)
        cam = r["camera"]
        if cam.get("move") not in (None, "", "still") and _quiet(r) and not _row_moves(r):
            cam["move"] = "still"      # only the camera moved: it stands now; a deed is the writer's work
        persons = {str(p.get("person") or "") for p in who}
        if _row_deeds(r) - set(SR.MOVE_QUIET) and cam.get("size") == "room" and str(cam.get("on") or "") in persons:
            cam["size"] = "whole"      # one size nearer: the acting figure fills the picture; a row on nobody shows the place and stands
    return out


def quiet_rows(rows, lines, clock=None):
    """The rows TELLS sends back before drawing: longer than 1.2 s, their people only stand, sit, talk
    or listen (stagerows.MOVE_QUIET), and they may not stand still on purpose - no still_why, or a
    still_why past the first one row in six. Their numbers, in order."""
    clock = _clock(lines, clock)
    try: d = CW.lengths(rows, lines, clock)
    except Exception: d = [2.0] * len(rows or [])
    out, seen, quota = [], 0, len(rows or []) // 6
    for i, r in enumerate(rows or []):
        if not isinstance(r, dict) or r.get("kind") == "insert" or r.get("own"): continue
        if i >= len(d) or d[i] <= 1.2 or not r.get("who") or not _quiet(r): continue
        if str(r.get("still_why") or "").strip():
            seen += 1
            if seen <= quota: continue
        out.append(i)
    return out


def move_faults(rows, lines, clock=None):
    """What TELLS still finds, each 'row i: why' (count_faults carries them; the writer's one rewrite
    in tells_rewrite is what fixes a quiet row). [] with the switch off."""
    if not MV.on(): return []
    clock = _clock(lines, clock)
    try: d = CW.lengths(rows, lines, clock)
    except Exception: d = [2.0] * len(rows or [])
    out, seen, quota = [], 0, len(rows or []) // 6
    for i, r in enumerate(rows or []):
        if not isinstance(r, dict) or r.get("kind") == "insert": continue
        who = [p for p in r.get("who") or [] if isinstance(p, dict)]
        cam = r.get("camera") if isinstance(r.get("camera"), dict) else {}
        still = bool(str(r.get("still_why") or "").strip())
        if who and i < len(d) and d[i] > 1.2 and _quiet(r) and still:
            seen += 1
            if seen > quota: out.append(f"row {i}: still_why past one row in six: give it a deed that tells instead")
        elif who and i < len(d) and d[i] > 1.2 and _quiet(r):
            out.append(f"row {i}: only stands, sits or talks for {d[i]:.1f} s and tells nothing: give it a deed (WANTS, DOES, CHANGES) or a still_why")
        if cam.get("move") not in (None, "", "still") and _quiet(r) and not _row_moves(r):
            out.append(f"row {i}: only the camera moves")
        persons = {str(p.get("person") or "") for p in who}
        if _row_deeds(r) - set(SR.MOVE_QUIET) and cam.get("size") == "room" and str(cam.get("on") or "") in persons:
            out.append(f"row {i}: the acting figure fills under half the picture (a room shot): bring the camera nearer, unless the row shows the place")
    return out


TELLS_ASK = ("These rows only stand and talk. For each: WANTS, DOES, CHANGES in one line, then the row again "
             "with an action, a target, a thing or an insert that shows it; or still_why.")      # TELLS (27 Dec 2026): the one ask to the rows writer, before drawing and after the viewer sends a row back


def _tells_prompt(rows, lines, rooms, idxs, saw=None):
    asked, people, things, places = [], [], [], []
    for i in idxs:
        r = rows[i]; ln = lines[r["line"]] if isinstance(r, dict) and _line_ok(r, lines) else {}
        asked.append({"i": i, "say": ln.get("say") or "", "who": ln.get("who") or "", "place": r.get("place") or "",
                      "before": rows[i - 1] if i > 0 else None, "row": r,
                      "after": rows[i + 1] if i + 1 < len(rows) else None})
        people += [p.get("person") for p in r.get("who") or [] if isinstance(p, dict) and p.get("person")]
        people += [p.get("holds") for p in r.get("who") or [] if isinstance(p, dict) and p.get("holds")]
        things += [str(t.get("what") or "") for t in r.get("things") or [] if isinstance(t, dict) and t.get("what")]
        if r.get("place"): places.append(r["place"])
    parts = [TELLS_ASK]
    if saw: parts.append("\n".join(f"row {i}: a stranger saw: {saw[i]}" for i in idxs if saw.get(i)))
    parts.append('Keep each row\'s line and word. Answer ONLY with this JSON: {"rows": [{"i": row number, ...the row again...}]}. '
                 'Give every row a "does" under twelve words; only where it stands still on purpose, a "still_why" of five words.')
    parts.append("THE ROWS\n" + json.dumps(asked))
    parts.append("THE PEOPLE AND THINGS\n" + json.dumps({"people": sorted(set(people)), "things": sorted(set(things)),
                                                         "deeds": list(SR.ACTIONS), "stage_things": list(SR.STAGE_THINGS)}))
    if places: parts.append(rooms_shown(rooms, dict.fromkeys(places)))
    return CW._prompt(*parts)


def tells_rewrite(rows, lines, rooms, purse, ask, idxs=None, saw=None, clock=None, people=None, ep=""):
    """TELLS before drawing, once (and after drawing, for the rows the viewer sends back): the quiet
    rows go to the same rows writer in ONE call (the reshoot step's price; purse=None means the caller
    already asked the film's money). The answer is read like the first rows and must pass row_faults and
    still tell; a row that comes back unusable stays as it was, and still_why past one in six is taken
    off. No room in the purse: nothing is asked and the rows stay. Copies, same order, same words."""
    if idxs is None and not MV.on(): return rows
    rows = list(rows or [])
    if idxs is None: idxs = quiet_rows(rows, lines, clock)
    idxs = [i for i in idxs or [] if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(rows) and isinstance(rows[i], dict)]
    if not idxs: return rows
    people = people or (CW.cast(lines, {}) - {"dog"})
    system = shots_system(set(names(lines, people).values()))
    prompt = _tells_prompt(rows, lines, rooms, idxs, saw)

    def read(d):
        try: raw = CW._read_rows(d if isinstance(d, dict) else CW._json(d))
        except Exception: return {}
        out = {}
        for pos, x in enumerate(raw):
            if not isinstance(x, dict): continue
            i = x.get("i", idxs[pos] if pos < len(idxs) else None)
            try: i = CW._int(i)
            except Exception: continue
            if i not in idxs or i in out: continue
            cand = norm({k: v for k, v in x.items() if k != "i"}, lines, rooms, people)
            old = rows[i]
            if not isinstance(cand, dict) or cand.get("line") != old.get("line") or cand.get("word") != old.get("word"): continue
            if row_faults(cand, lines, people, rooms): continue
            if _quiet(cand) and not str(cand.get("still_why") or "").strip(): continue      # still only stands and talks
            if not _quiet(cand): cand.pop("still_why", None)      # it acts now: a still_why would be a lie
            out[i] = cand
        return out


    try:
        if purse is not None:
            got = CW.ask_read(purse, ask, "reshoot", system, prompt, read)
        else:
            role = "story_reader"
            try: mt = CW.sized(role, CW.inr(CW.STEP_INR["reshoot"]), system, prompt)
            except Exception: mt = 6000
            got = read(ask(role, prompt, system=system, max_tokens=mt, episode=ep, step="reshoot"))
    except CW.Held:
        return rows
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"stage writing: the rows that tell nothing were not sent back ({scrub(e)[:100]})", "WARN", ep or (purse.ep if purse is not None and hasattr(purse, "ep") else ""))
        return rows
    if not isinstance(got, dict) or not got: return rows
    out = [copy.deepcopy(r) if isinstance(r, dict) else r for r in rows]
    for i, cand in got.items(): out[i] = cand
    seen, quota = 0, len(out) // 6
    for r in out:
        if isinstance(r, dict) and str(r.get("still_why") or "").strip() and r.get("who") and _quiet(r):
            seen += 1
            if seen > quota: r.pop("still_why", None)
    return out


# ------------------------------------------------------------------ after the voice: the same mends on the real clock
def _off(rows, lines, clock): return bool(off_why(rows, lines, clock))


def off_why(rows, lines, clock):
    """Which counts of time the voice breaks: a shot over LONGEST_S or the mean over MEAN_MOST. A moment typed by hand
    ("own") lasts as long as it lasts; no card is ever demanded, so no time without one breaks anything."""
    d = CW.lengths(rows, lines, clock); free = [x for x, r in zip(d, rows) if not r.get("own")] or [0.0]
    F = [f"row {i}: {x:.1f} s, at most {CW.LONGEST_S:g}" for i, x in enumerate(d) if x > CW.LONGEST_S + 1e-6 and not rows[i].get("own")]
    if sum(free) / len(free) > SR.MEAN_MOST + 1e-6: F.append(f"a shot lasts {sum(free) / len(free):.2f} s on the mean, at most {SR.MEAN_MOST:g}")
    return F


def measure(rows, lines, spine, rooms, clock):
    """JOB 91: the shot table was made on an estimated clock; on the clock of the real voice what breaks its rule is split or joined by the functions that made it. A row's line and word stay. No paid call.
    A table that keeps its rules comes back as it is; so does one whose mend would bring a fault the drawer cannot draw."""
    rows = plates(drop_numbers(rows), lines)
    if not rows or not clock.get("words") or not _off(rows, lines, clock): return rows
    new = fill(rows, lines, rooms, clock)
    new = carry(plates(new, lines, clock), lines, spine, rooms)
    new = settle(close(stills(move_mend(new, lines, clock), lines, clock), lines, clock))      # the move law on the real clock too, before anything is drawn
    new = put_find(settle(shown(new, lines, rooms)), spine, rooms)
    for i in bare_early(new, lines, clock): new[i] = stand_in(new[i]["line"], new[i]["word"], lines, rooms, new[i])
    new = settle(new)
    people = CW.cast(lines, spine) - {"dog"}; kind = lambda t, c=None: {f.split(": ", 1)[1] for f in hard_faults(t, lines, people, rooms, c)}
    worse = kind(new, clock) - kind(rows)
    if worse:
        from whatifs.core import log
        log(f"the shot table on the real voice: kept as written, its mend would bring: {'; '.join(sorted(worse)[:3])}", "WARN")
        return rows
    return new


# ------------------------------------------------------------------ the film's writing for the stage
def wanted(book):
    """Is this film written for the stage? One with its rooms written stays so, one with rows of drawings stays so, a new one goes by the cell COMIC_DRAWER."""
    from whatifs.core import S
    has = lambda n: os.path.exists(os.path.join(book.dir, f"{n}.json"))
    return has("rooms") or (str(S("COMIC_DRAWER")).strip().lower() == "stage" and not has("shots1"))


def few_crowds(rows):
    """Counted on 23 films, 27 Dec 2026: at most a quarter of the film's shots carry a crowd the writer asked for; over it the earliest ones of the scene with the most lose theirs (the others get the place's own life)."""
    from whatifs.comicshots import scenes
    out = [dict(r) if isinstance(r, dict) else r for r in rows]; limit = int(SR.CROWD_SHARE_MOST * len(out))
    while sum(1 for r in out if isinstance(r, dict) and r.get("crowd")) > limit:
        fullest = []
        for g in scenes(out):
            ids = [i for i in g if isinstance(out[i], dict) and out[i].get("crowd")]
            if len(ids) > len(fullest): fullest = ids
        if not fullest: break
        i = fullest[0]; out[i] = {k: v for k, v in out[i].items() if k != "crowd"}
    return out


def _talk(rows, lines):
    """The talk law (whatifs/talk.py): people in a talk together and facing each other, no impossible walk. The cell TALK_LAW_ON off = the rows as written."""
    from whatifs.core import S
    if not S("TALK_LAW_ON", bool): return rows
    from whatifs import talk as TK
    return settle(TK.stage(rows, lines))


def plain_table(spine, lines, chapters, book, purse, ask):
    """RULES 48: the paper of a painted, told film. Its pictures are planned by paintplan from every line's own "seen", so no row is written, mended, paid or refused by the laws of our small stage:
    one plain row a line by code, for the clock, the places and the sound. Only the places' ask stays (it orders the two covers too), and it stops no film."""
    try: rooms = rooms_step(lines, purse, ask, book)
    except CW.Held as e:
        from whatifs.core import log, scrub
        log(f"comic writing: the places were not named ({scrub(e)[:90]}): code names them", "WARN", purse.ep)
        rooms = [{"place": p, "set": p if p in SR.catalogue() else "square", "far": True} for p in places(lines)]
    rows = [stand_in(i, 0, lines, rooms) for i in range(len(lines))]
    for r, l in zip(rows, lines):
        r["wants"] = l.get("seen") or l["say"]
        if l.get("who"): r["camera"]["size"] = "face"      # who speaks is seen near: the painter's list of speaking faces reads this
    order = book.get("cover_order", purse, dict) if os.path.exists(os.path.join(book.dir, "cover_order.json")) else None
    return {**({"cover_order": order} if order else {}), "paper": spine, "lines": lines, "chapters": chapters, "rows": rows, "rows_by_code": True, "rooms": rooms, "drawer": "stage",
            "rupees": {"usual": round(book.usual, 2), "most": round(book.top, 2)}, "left": purse.left, "soft": CW.soft_faults(spine) + CW.paper_notes(spine)}


def run(spine, lines, chapters, book, purse, ask, painted=True):
    """The rest of comicwrite.run for a film of the stage: the rooms, the rows, code's mends. Held when a fault the drawer cannot draw is left."""
    if painted and spine.get("telling") and CW.painted_told(): return plain_table(spine, lines, chapters, book, purse, ask)      # RULES 48
    if SAID.on(): lines, chapters = words_back(lines, chapters, purse, ask, book, spine)
    rooms = rooms_step(lines, purse, ask, book)
    notes = []; rows = settle(_order(shots_step(lines, spine, rooms, purse, ask, book, notes), lines, rooms))
    rows = plates(rows, lines)      # an insert row a writer still gave is a plate from here on, before any mend draws
    rows = settle(close(stills(move_mend(carry(fill(rows, lines, rooms), lines, spine, rooms), lines), lines), lines))      # TELLS (27 Dec 2026): code stills a camera-only row and brings an acting room shot nearer; deeds are the writer's
    rows = put_find(settle(shown(rows, lines, rooms)), spine, rooms)
    wet = [r for r in rows if r["light"] == "rain" and "rain" not in SR.catalogue()[r["set"]]["lights"]]      # street and square hold K.rain as a list, which the drawer would call
    for r in wet: r["light"] = "day"
    rows = few_crowds(rows)
    rows = plates(_talk(rows, lines), lines)
    rows = settle(tells_rewrite(rows, lines, rooms, purse, ask, ep=getattr(purse, "ep", "")))      # TELLS before drawing, once: the quiet rows back to the rows writer in one call, or they stay (no room)
    rows = plates(rows, lines)
    stood = sum(str(r["wants"]).endswith(STANDIN_WANTS) for r in rows)
    if stood:
        from whatifs.core import log
        log(f"comic writing: {stood} of {len(rows)} shots are stand-ins", "WARN" if stood > STANDINS_MOST * len(rows) else "INFO", purse.ep)
        from whatifs import firsttry as FT
        FT.refused("shots", f"{stood} shots could not be taken as written and were stood in for", purse.ep, "fallback" if stood > STANDINS_MOST * len(rows) else "second")
        if stood > STANDINS_MOST * len(rows): raise CW.Held(f"{stood} of {len(rows)} shots are stand-ins, more than {STANDINS_MOST:.0%}".replace("%", " per cent"))
    left = hard_faults(rows, lines, CW.cast(lines, spine) - {"dog"}, rooms)
    if left:
        from whatifs import firsttry as FT
        FT.refused("shots", left[0], purse.ep, "fallback"); raise CW.Held("the shot table still breaks: " + "; ".join(left[:6]))
    order = book.get("cover_order", purse, dict) if os.path.exists(os.path.join(book.dir, "cover_order.json")) else None
    paper, mk, said_seen_notes = spine, [], []
    if SAID.on():      # SAID IS SEEN: the makes are collected in the paper (their rows are drawn as today and noted), and the report names how many named things were seen
        mk = SAID.makes(lines); paper = dict(spine)
        if mk: paper["makes"] = mk
        elif "makes" in paper: paper.pop("makes")
        notes = [n for n in notes if "named things were seen" not in n]      # the shots step's count after its mend stands once, on the finished rows
        said_seen_notes = [SAID.report_text(lines, rows)] + ([f"{len(mk)} moments to make are collected in the paper and drawn as today until they are made"] if mk else [])
    return {**({"cover_order": order} if order else {}), "paper": paper, "lines": lines, "chapters": chapters, "rows": rows, "rooms": rooms, "drawer": "stage", "rupees": {"usual": round(book.usual, 2), "most": round(book.top, 2)}, "left": purse.left, "soft": CW.soft_faults(spine) + CW.paper_notes(spine) + notes + room_notes(rooms) + said_seen_notes + ([f"{len(wet)} shots asked for rain: these sets do no rain, drawn by day"] if wet else []) + ([f"{stood} of {len(rows)} shots are stand-ins"] if stood else []) + ([f"camera.from: {f}" for f in from_faults(rows, lines)] if from_faults(rows, lines) else []) + count_faults(rows, lines)}
