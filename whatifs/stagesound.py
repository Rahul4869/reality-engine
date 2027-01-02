"""The sound of a stage film under its voices: the rooms, the music, what each shot does, its big moments and a power film's mark on a worked order. See docs/CURRENT/SYSTEM.md."""
# A MOMENT is a row of the paper's "moments": {"line", "word", "at", "build": [{"from", "to", "sound", "cut"}], "out_from", "out_to", "hit_sound", "face_from", "face_to"}. line + word = the word on which it lands, "at" = seconds after that
# word's start; no word = the END of the line; a line that is itself a silence = its start. from / to / out_from / out_to count from there, minus = before. The voices are never touched.
import math, os, re

import numpy as np

DULL = r"boom|thud|bang|slam|crash|explosion|thunder|fall|gong|stamp|thump|door|table"      # job 117 lesson 1: a dull blow, which covers a word's first sound; a bright click (snap, tick, knock, clap, clink) stays where it is
BRIGHT = r"click|snap|tick|clap|clink|knock|latch|switch|shutter|pencil|keys"
DULL_ON_WORD_S, DULL_MOVE_MAX_S = 0.12, 0.2      # a dull blow whose onset falls within this long after a spoken word's start moves to the nearest free place, at most this much later
QUIET_BEFORE_S, QUIET_LEAST_S = (0.5, 1.0), 0.5  # job 117 lesson 2: before a great blow everything else is quiet this long where no word is spoken (the time since the last word, within these bounds), never under QUIET_LEAST_S

HUSH_DB, FALL_S, BACK_S = 24.0, 0.33, 0.045      # the deep hush: everything around drops so far, so fast, and is back so fast; counted on 23 films, 27 Dec 2026
BREATH_DB = 15.0                                 # counted on 23 films, 27 Dec 2026: every other big moment's hush is only this deep
DEEP_OUT_S, BREATH_OUT_S = (1.2, 2.5), (0.5, 0.9)      # counted on 23 films, 27 Dec 2026: the deep hush's seconds, and a breath's
ROOM_UP_DB = 6.0                                 # counted on 23 films, 27 Dec 2026: under a breath the room's own sound stays this many dB up from there
SHORT_DEEP_MAX_S, SHORT_S = 1.2, 120.0           # counted on 23 films, 27 Dec 2026: in a Short no deep hush is longer than this; under this many seconds a film is a Short here
BUILD_PEAK, BUILD_LOW = 0.30, 0.08               # a build's loudest moment on the bed's scale, and what share of it it begins with
TOUCH_DB, WEIGHT, WEIGHT_S, WEIGHT_G = 4.0, "thud_soft", 0.010, 0.55      # a touch is so much softer than a blow; a blow's weight: a low soft thump, so long after it, so loud beside it
BLOWS = r"slap|bang|slam|door|thud|crash|knock|break|brake|stamp|hit|fall|crack|gong|explosion|thunder"
ROOM_G, STEP_S, STEP_DB = 0.45, 0.013, 1.5       # a room beside the music; sounds that repeat never fall alike
OPENING_SAME_S = 1.0            # kept name for the hand-typed opening slap; the one list in bed now holds it within SAME_S like every other sound
SAME_S, HUSH_BLOW_S = 1.2, 0.5  # the same sound within this long is laid once; a deed hit this long before its moment's blow (or inside its deep hush) is the blow
LAST = {"notes": [], "plan": [], "laid": [], "left_out": [], "blows": [], "hush": None, "quiet_before": []}      # what the last bed() did: one short note per mend, the one list of the sounds laid, the laid seconds returned, and the sounds left out (world sounds in a stopped world)
STILL_DB, STILL_FALL_S, STILL_RETURN_S = 34.0, 0.05, 0.08      # a stopped world: the room falls this far, this fast, and stays there; the world comes back this long after the hit (between 0.05 and 0.12 s)
STILL_G = 10 ** (-STILL_DB / 20)
STOP_S = 2.5                    # a big moment so short before the first still row is the blow that stops the world
STILL_MUSIC_DB, STILL_MUSIC_FIRST_S, STILL_MUSIC_LAST_S, RETURN_MUSIC_S = 6.0, 8.0, 12.0, 4.0
STILL_MUSIC_G = 10 ** (-STILL_MUSIC_DB / 20)
DEEP_BLOW_DB, DEEP_WEIGHT_S, DEEP_PITCH = 6.0, 0.1, -2.0      # the greatest blow: this much over every other blow, its weight this much longer, pitched this far when its name is an earlier blow's
SAME_REC_S, REPEAT_WINDOW_S = 120.0, 120.0      # never the same noise: one recording at most twice within this long
BIRD_DB, BIRD_G = 10.0, 10 ** (-10.0 / 20)
BIRD_ROOMS = frozenset(("garden", "park", "dawn"))      # the bird rooms, and any morning room (a place or light with morning or dawn in it)
NEAR_SIZES = frozenset(("eyes", "face", "waist", "thing", "close"))      # a close picture
BREATH_SWAP = {"breath_in_deep": "breath_in"}      # a figure's breath: breath_in and its sisters, never the spray-can recording; the name breath_in_deep stays allowed
HAND = frozenset("""heart_calm heart_race snap cup chair door knock brushing sock_steps shriek run_off pencil wade puddle_step thud thud_soft sniff sneeze rope_snap wade_heavy wicker letterbox steps_back dress_step water_pour glass_down shoes_scuff laugh_short laugh_nose cup_saucer chair_creak keys splash whooping box_down snore light_switch slippers cup_rattle breathe_out road_steps breath_in breath_in_deep gasp_out man_laugh wood_break grass_steps grass_steps_fast grunt boots_drag splash_bus small_feet window_break ball_bounce ball_leaves kids_scream latch throat paper spoons run_gravel bite umbrella_drop ladder_hit trolley net gasp_man mum_laugh chair_fall mum_giggle shoe_squeak shoe_squeak_low boots_squeak boots_squeak_back squeak_up ice_glass gulp snort_laugh boots_heavy boss_roar floor_creak hug_cloth throat_clear steps_run cutlery paper_tear skateboard metal_clang dive steps_gravel gate_creak coffee_pour paper_crumple metal_scrape steps_grass fizz typewriter yawn steps_snow pots_fall clap_one sigh grunt_effort spray branch_snap finger_snap gasp snoring_old steps_mud steps_barefoot door_slam scissors bottle_clink coin_drop balloon_squeak hammer rowing old_man_laugh breath_out steps_slippers door_creak cupboard marker basketball_net toy_squeak saw child_laugh panting_man door_knock chop keys_jingle baby_laugh door_knock_hard table_bang plate_break lighter keys_drop wood_crack stone_in_water cough baby_cry steps_wood steps_stairs_down door_lock cup_down bag_plastic keyboard gasp_2 gasp_3 gasp_4 gasp_5 breath_in_2 breath_in_3 breath_in_4 breath_out_2 breath_out_3 sigh_2 sigh_3 sigh_4 sigh_5 blow camera_shutter hands_rub joint_crack cloth_rip cloth_flap humming slap heart breath""".split())      # HAND: made by a body or by what a hand touches (steps, shoes, cloth, paper, pencil, marker, breath, heart, sniff, gulp, bite, grunt, effort, slap, knock, a plate, a cup, keys, a latch, thud_soft, and every such name of list.json); everything else is WORLD
try:
    from whatifs import storysound as _SS_TABLE
    WORLD = frozenset(_SS_TABLE.library()) - HAND      # WORLD: rooms, weather, wind, vehicles, tyres, horns, brakes, birds, animals, crowds, bells, clocks, machines, phones, bangs far away; a new recording without a place in the table is WORLD
except Exception:
    WORLD = frozenset()
OPENING = "slap"                                 # counted on 23 films, 27 Dec 2026: no longer laid on every film's first frame; only a film typed by hand whose first moment names it keeps it (see bed)
OPENING_BODY_S, OPENING_BODY_G = 0.015, 0.0875   # the opening slap's body: a low thud this long after it, at this share of HIT_PEAK (measured on the recordings: about +3 dB at 120..300 Hz over the first 80 ms, ringing longer, the peak unchanged)
ROOM = {"airport": "cafe", "bathroom": "kitchen", "bedroom": "living_room", "bus": "bus", "canteen": "cafe", "car": "bus", "classroom": "office", "coffee": "cafe", "dawn": "dawn", "field": "garden", "garden": "garden", "hall": "living_room", "hill": "mountain_wind", "hospital": "office", "morning": "dawn",
        "kitchen": "kitchen", "livingroom": "living_room", "mayor": "office", "office": "office", "park": "park", "restaurant": "cafe", "rooftop": "mountain_wind", "runway": "mountain_wind", "shop": "cafe", "square": "street", "street": "street"}  # the stage's places by our recorded rooms; a hospital room is the quiet office hum, the nearest we have
OUTSIDE = ("field", "hill", "park", "rooftop", "runway", "square", "street")

def _plain(w): return "".join(c for c in str(w or "").lower() if c.isalnum())

def _same_sound(a, b):
    """Are two sound names the same sound heard: the same name, or one family (slap/smack, a door's slam/bang, crash/pots/plates, thud/fall, a small table, knocks)? The soft doors are not a slam, a drip is not a bang and a waterfall is not a thud."""
    a, b = str(a or "").strip().lower(), str(b or "").strip().lower()
    if not a or not b: return False
    if a == b: return True
    def any_of(n, ws): return any(w in n for w in ws)
    door = lambda n: n in ("door_slam", "slam", "bang", "door")      # shutting: a creak, a lock or a handle is another sound
    if "drip" in a or "drip" in b: return False                        # a drip on a table is no bang on it
    a, b = (("" if n in ("waterfall", "icecream_fall") else n) for n in (a, b))      # nothing that lands like a thud
    return bool((any_of(a, ("slap", "smack")) and any_of(b, ("slap", "smack"))) or (door(a) and door(b)) or (any_of(a, ("crash", "pots", "plate")) and any_of(b, ("crash", "pots", "plate"))) or (any_of(a, ("thud", "fall")) and any_of(b, ("thud", "fall"))) or ("knock" in a and "knock" in b) or ("table" in a and any_of(b, ("bang", "thud", "fall", "table"))) or ("table" in b and any_of(a, ("bang", "thud", "fall", "table"))))

def _repeat(name):
    """What repeats on purpose and stays: "knock" (up to four close together), "repeat" (steps, a ringing phone or alarm, rain, engines, applause, a crowd), else ""."""
    n = str(name or "").lower()
    if "knock" in n: return "knock"
    return "repeat" if any(w in n for w in ("step", "ring", "alarm", "rain", "applause", "crowd", "motor", "engine", "doorbell")) else ""

def _eff_name(name):
    """The name whose recording is actually laid: a figure's deep breath is breath_in (see BREATH_SWAP)."""
    n = str(name or "").strip()
    return BREATH_SWAP.get(n.lower(), n)

FAMILY = tuple((re.compile(rx), rec) for rx, rec in (      # what a missing recording is played by: the first that fits its name
    (r"thunder|lightning|\bbolt", "thunder"), (r"explo|blast|boom|erupt|collaps|crumbl|quake|cannon|avalanche", "explosion_far"), (r"glass|window|mirror|shatter", "window_break"), (r"door|gate", "door_slam"),
    (r"metal|iron|steel|sword|blade|armou?r|anvil|clang|chain|shield", "metal_clang"), (r"wood|plank|timber|tree|branch|mast|beam|bone", "wood_break"), (r"splash|water|wave|dive", "splash"), (r"cloth|cloak|cape|whoosh|swing|flag|sail", "cloth_flap"),
    (r"gravel|rubble|rocks", "run_gravel"), (r"punch|kick|hit|slam|crash|blow|impact|strike|smash|thud|stomp|stone|rock|wall|fall|drop|body|slap|knock|ram", "thud"), (r"crowd", "crowd_gasp"), (r"step|walk|foot", "steps_gravel")))
def nearest(name):
    """The recording a placed sound is played by: its own; one of ours whose whole name stands in it; the nearest of its family; "" = none is near enough (a wrong sound is worse than none, and it is noted)."""
    from whatifs import storysound as SS
    from whatifs.core import S
    n = re.sub(r"[^a-z0-9]+", "_", str(name or "").strip().lower()).strip("_"); there = lambda r: bool(r) and SS._rec(_eff_name(r)) is not None
    if there(str(name or "").strip()): return str(name).strip()
    if not n or not S("LAST_MENDS_ON", bool): return ""
    mine = [r for r in SS.placed() if "_" in r and f"_{r}_" in f"_{n}_"]
    for r in [*sorted(mine, key=len, reverse=True), *(rec for rx, rec in FAMILY if rx.search(n.replace("_", " ")))]:
        if there(r): return r
    return ""

def classify_sound(name):
    """"hand" = made by a body or by what a hand touches, "world" = everything else in the table, and every new recording without a place in it."""
    n = str(name or "").strip().lower()
    if n in HAND: return "hand"
    try:
        from whatifs import storysound as SS
        e = SS.library().get(n) or {}
        if e.get("of") in HAND: return "hand"
    except Exception: pass
    return "world"

def is_hand(name): return classify_sound(name) == "hand"

POWER_MARK_DB, POWER_MARK_S = 6.0, 0.418      # the mark's peak under the shouted word, its length
POWER_MARK = "power_mark"

_power_mark_cache = {}

def power_mark(rate=None):
    """The sound of a power that answers an order: ball_leaves cut and played backwards four semitones down at -10 dB, plop seven down at -6 dB 96 ms in; at `rate` samples a second, made once and kept. An empty result is not kept: the next call reads the recordings again."""
    from whatifs import storysound as SS
    r = int(rate or SS._SR)
    if r in _power_mark_cache: return _power_mark_cache[r]
    out = _power_mark(r)
    if np.any(out): _power_mark_cache[r] = out      # both recordings gone gives zeros of 0.096 s, never a length of 0
    return out

def _power_mark(rate=None):
    from whatifs import storysound as SS
    r = int(rate or SS._SR)
    ball, plop = SS._rec("ball_leaves"), SS._rec("plop")
    a = b = None
    if ball is not None:
        x = np.asarray(ball[int(round(0.237 * SS._SR)):int(round(0.317 * SS._SR))][::-1], dtype=np.float64)
        a = _pitch_array(x, -4.0) * 10 ** (-10.0 / 20.0)
    if plop is not None:
        x = np.asarray(plop[:int(round(0.215 * SS._SR))], dtype=np.float64)
        b = _pitch_array(x, -7.0) * 10 ** (-6.0 / 20.0)
    n = max(len(a) if a is not None else 0, int(round(0.096 * SS._SR)) + (len(b) if b is not None else 0))
    if n <= 0: return np.zeros(0)
    out = np.zeros(n)
    if a is not None: out[:min(n, len(a))] += a[:n]
    if b is not None: SS._put(out, 0.096, b)
    if r != SS._SR:
        out = np.interp(np.linspace(0, len(out) - 1, max(1, int(round(len(out) * r / SS._SR)))), np.arange(len(out)), out)
    return out


def power_sound(rate=None):
    """The power sound at `rate`, or None when it is missing or silent."""
    z = np.asarray(power_mark(rate), np.float64)
    if not len(z) or float(np.max(np.abs(z))) <= 0.0: return None
    return z

def _mark_on():
    try:
        from whatifs.core import S
        return bool(S("POWER_MARK_ON", bool))
    except Exception:
        return True


def _truthy(v):
    if isinstance(v, bool): return v
    return str(v or "").strip().lower() not in ("", "false", "0", "no", "none")


def _power_film(script):
    if not isinstance(script, dict): return False
    try:
        from whatifs import comicwrite as CW
        for d in (script, script.get("paper"), script.get("plan")):
            if isinstance(d, dict) and CW.is_power(d) is True: return True
    except Exception:
        pass
    return False


def _marked_deed(l, r):
    for src in (l, r):
        if isinstance(src, dict):
            for k in ("deed", "strike", "climax", "opening", "moment"):
                if _truthy(src.get(k)): return True
    return False


def _power_orders(script, clock):
    """The hero's orders that work in a power film, each {"line", "t", "t0", "t1", "word"}: the first, the climax, and at most two more 20 s apart."""
    if not _power_film(script): return []
    lines = _lines_of(script); rows = script.get("rows") if isinstance(script, dict) else []
    rows = rows if isinstance(rows, list) else []
    clines = (clock or {}).get("lines") or []; words = (clock or {}).get("words") or []
    mlines = set()
    for m in moments(script):
        try: mlines.add(int(m["line"]))
        except (KeyError, TypeError, ValueError): pass
    fail_keys = ("fails", "lame", "refused")
    film_explicit = any(k in x for i, l in enumerate(lines) if isinstance(l, dict) for x in [l, *[r for r in rows if isinstance(r, dict) and r.get("line") == i]] for k in fail_keys)
    cands = []
    for i, l in enumerate(lines):
        if not isinstance(l, dict): continue
        if str(l.get("who") or "").strip().lower() != "hero": continue
        if not 1 <= len(str(l.get("say") or "").split()) <= 4: continue
        if not 0 <= i < len(clines): continue
        try:
            a, b = int(clines[i]["first"]), int(clines[i]["last"])
            if not 0 <= a <= b < len(words): continue
            t0, t1 = float(words[a]["t0"]), float(words[b]["t1"])
        except (KeyError, IndexError, TypeError, ValueError): continue
        rs = [r for r in rows if isinstance(r, dict) and r.get("line") == i]
        if not (any(_marked_deed(l, r) for r in [None, *rs]) or i in mlines): continue
        srcs = [l, *rs]
        failed = any(_truthy(x.get(k)) for x in srcs for k in fail_keys)
        if i + 1 < len(lines):
            nxt = lines[i + 1] if isinstance(lines[i + 1], dict) else {}
            who = str(nxt.get("who") or "").strip().lower()
            # the foe often speaks BECAUSE it worked: after a deed, a strike or the climax his line rules nothing out
            if who and who not in ("hero", "narrator") and not any(_truthy(x.get(k)) for x in srcs for k in ("deed", "strike", "climax")): failed = True
        if failed: continue
        strike = any(_truthy(x.get(k)) for x in srcs for k in ("strike", "climax"))
        climax = any(_truthy(x.get(k)) for x in srcs for k in ("climax",))
        cands.append({"line": i, "t": round(t1 + 0.02, 3), "t0": t0, "t1": t1, "word": (t0, t1), "strike": strike, "climax": climax})
    if not cands: return []
    cands.sort(key=lambda c: c["t"])
    first = cands[0]
    climax = next((c for c in cands if c["climax"] and c is not first), None)
    if climax is None and first["climax"]: climax = first
    selected = [first]
    if climax is not None and climax is not first: selected.append(climax)
    for c in cands:
        if len(selected) >= 4: break
        if any(c is s for s in selected): continue
        if not (c["strike"] or c["climax"] or film_explicit): continue
        ok = True
        for s in selected:
            if (s is first and c is climax) or (c is first and s is climax): continue
            if abs(c["t"] - s["t"]) < 20.0: ok = False; break
        if ok: selected.append(c)
    selected.sort(key=lambda c: c["t"])
    return selected


def _pitch_array(x, semitones):
    """A recording pitched by resampling (see storysound._shift); 0 = itself."""
    if not semitones or x is None: return x
    try:
        from whatifs import storysound as SS
        return SS._shift(x, semitones)
    except Exception:
        return x

def _stretch(x, newlen):
    """A recording stretched to newlen samples, its peak kept."""
    if x is None or not len(x) or newlen <= 0: return x
    y = np.interp(np.linspace(0, len(x) - 1, int(newlen)), np.arange(len(x)), np.asarray(x, dtype=np.float64))
    peak, cur = float(np.max(np.abs(x))), float(np.max(np.abs(y))) if len(y) else 0.0
    return y * (peak / cur) if cur > 1e-12 else y

def _sisters_of(name):
    """The sister recordings of a name ("of" in list.json) that we have."""
    try:
        from whatifs import storysound as SS
        return [n for n in SS.sisters(name) if SS._rec(n) is not None]
    except Exception:
        return []

def stops_at(start, hits):
    """Where the sound of a stopped world ends whose first still row begins at `start`: at the big moment that stopped it (at most STOP_S before), not at the row after it."""
    return max([float(h) for h in hits if start - STOP_S <= float(h) < start], default=start)

def _still_runs(rows, sp, at=()):
    """The stopped worlds in a film: one dict a run of still_world rows, {"start", "end", "next", "trigger", "ret"} in seconds: trigger is a moment's hit inside the 1.5 s before the run's end when there is one, else the end; ret is when the world comes back (trigger + STILL_RETURN_S)."""
    try:
        from whatifs.comicfilm import FPS
    except Exception:
        FPS = 30
    out, i = [], 0
    while i < len(rows):
        if not (isinstance(rows[i], dict) and rows[i].get("still_world") is True):
            i += 1; continue
        j = i
        while j + 1 < len(rows) and isinstance(rows[j + 1], dict) and rows[j + 1].get("still_world") is True:
            j += 1
        start, end = float(sp[i][0]) / FPS, float(sp[j][1]) / FPS
        start = stops_at(start, [h for h, _m in at or ()])
        cand = [float(h) for h, _m in (at or ()) if end - 1.5 - 1e-9 <= float(h) <= end + 1e-9]
        trigger = max(cand) if cand else end
        out.append({"start": start, "end": end, "next": j + 1 if j + 1 < len(rows) else None, "trigger": trigger, "ret": round(trigger + STILL_RETURN_S, 3), "first": i, "last": j})
        i = j + 1
    return out


def _still_tuple(run):
    if isinstance(run, dict): return float(run.get("start") or 0), float(run.get("end") or 0), float(run.get("trigger") if run.get("trigger") is not None else run.get("end") or 0), float(run.get("ret") or 0)
    return float(run[0]), float(run[1]), float(run[2]), float(run[3] if len(run) > 3 else run[2] + STILL_RETURN_S)

def _merge_windows(windows):
    out = []
    for a, b in sorted((float(a), float(b)) for a, b in windows if b > a):
        if out and a <= out[-1][1] + 1e-9: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return [(a, b) for a, b in out]

def _voice_windows(clock):
    """[(from, to)] a voice sounds, by the clock's lines (else its words)."""
    try:
        words, lines = (clock or {}).get("words") or [], (clock or {}).get("lines") or []
        out = []
        for ln in lines:
            a, b = int(ln["first"]), int(ln["last"])
            if 0 <= a <= b < len(words): out.append((float(words[a]["t0"]), float(words[b]["t1"])))
        if not out:
            out = [(float(w["t0"]), float(w["t1"])) for w in words if w.get("t1") is not None]
        return _merge_windows(out)
    except Exception:
        return []

def _near_windows(rows, sp):
    """[(from, to)] of the close pictures."""
    try:
        from whatifs.comicfilm import FPS
    except Exception:
        FPS = 30
    return _merge_windows([(float(a) / FPS, float(b) / FPS) for r, (a, b) in zip(rows, sp) if str(((r.get("camera") or {}).get("size") if isinstance(r, dict) else "") or "").lower() in NEAR_SIZES])

def _bird_room(word, row=None):
    """Is this room word (or its row) a bird room: garden, park, dawn, or any morning room?"""
    w = str(word or "").strip().lower()
    if w in BIRD_ROOMS or "morning" in w or "dawn" in w: return True
    if isinstance(row, dict):
        p, light = str(row.get("place") or "").strip().lower(), str(row.get("light") or "").strip().lower()
        if p in BIRD_ROOMS or "morning" in p or "dawn" in p or light in ("morning", "dawn") or "morning" in light: return True
    return False

def _room_factor(rows, sp, n, clock=None, at=(), still=None):
    """Sample by sample, what the rooms are multiplied by beyond hush: bird rooms BIRD_DB lower under a voice or a close picture, and a stopped world's room at STILL_G for the whole run; None = neither is in this film."""
    from whatifs.storysound import _SR
    try:
        from whatifs.comicfilm import FPS
    except Exception:
        FPS = 30
    runs = still if still is not None else _still_runs(rows, sp, at)
    near = _near_windows(rows, sp)
    if clock is None:
        under = near or [(0.0, n / _SR)]
    else:
        under = _merge_windows(list(_voice_windows(clock)) + list(near))
    bird = []
    for a, b, w in _room_runs(rows, sp):
        if not any(_bird_room(w, r) for r, (ra, rb) in zip(rows, sp) if ra < b and a < rb):
            continue
        for ua, ub in under:
            lo, hi = max(float(a) / FPS, ua), min(float(b) / FPS, ub)
            if hi > lo: bird.append((lo, hi))
    asked = [(a / FPS, b / FPS, float(r["room_db"])) for r, (a, b) in zip(rows, sp) if isinstance(r, dict) and r.get("room_db")]
    if not runs and not bird and not asked: return None
    factor = np.ones(n)
    edge = max(1, int(round(0.02 * _SR)))
    for lo, hi in bird:
        i0, i1 = max(0, int(round(lo * _SR))), min(n, int(round(hi * _SR)))
        if i1 <= i0: continue
        factor[i0:i1] = BIRD_G
        k = min(edge, (i1 - i0) // 2)
        if k > 0:
            factor[i0:i0 + k] = np.linspace(factor[i0 - 1] if i0 > 0 else 1.0, BIRD_G, k + 1)[:k]
            factor[i1 - k:i1] = np.linspace(BIRD_G, factor[i1] if i1 < n else 1.0, k + 1)[:k]
    for a, b, db in asked: t = np.arange(n) / _SR; factor *= 10 ** (np.interp(t, [a - 0.02, a, b - 0.02, b], [0.0, db, db, 0.0]) / 20)
    for run in runs:
        start, _end, _trig, ret = _still_tuple(run)
        i0, i1 = max(0, int(round(start * _SR))), min(n, int(round(ret * _SR)))
        if i1 <= i0: continue
        prev = float(factor[i0 - 1]) if i0 > 0 else 1.0
        factor[i0:i1] = STILL_G
        k = min(int(round(STILL_FALL_S * _SR)), i1 - i0)
        if k > 0: factor[i0:i0 + k] = np.linspace(prev, STILL_G, k + 1)[:k]
    return factor

def _still_music_gain(n, runs):
    """Sample by sample, the music's gain in and just after a stopped world: none in its first 8 s, STILL_MUSIC_G after that, none in its last 12 s, and none for RETURN_MUSIC_S from the hit that ends it; None = no stopped world."""
    if not runs: return None
    from whatifs.storysound import _SR
    g = np.ones(n); fall = max(1, int(round(STILL_FALL_S * _SR)))
    for run in runs:
        start, end, trigger, _ret = _still_tuple(run)
        i0, i1 = max(0, int(round(start * _SR))), min(n, int(round(end * _SR)))
        if i1 > i0:
            g[i0:i1] = 0.0
            k = min(fall, i1 - i0)
            if k > 0: g[i0:i0 + k] = np.linspace(1.0, 0.0, k + 1)[:k]
            m0, m1 = int(round((start + STILL_MUSIC_FIRST_S) * _SR)), int(round((end - STILL_MUSIC_LAST_S) * _SR))
            if m1 > m0 and m0 >= 0 and m1 <= n:
                g[m0:m1] = STILL_MUSIC_G
                k = min(fall, m1 - m0)
                if k > 0: g[m0:m0 + k] = np.linspace(0.0, STILL_MUSIC_G, k + 1)[:k]
                if m1 + k <= n: g[m1:m1 + k] = np.linspace(STILL_MUSIC_G, 0.0, k + 1)[:k]
        p0, p1 = max(0, int(round(trigger * _SR))), min(n, int(round((trigger + RETURN_MUSIC_S) * _SR)))
        if p1 > p0:
            g[p0:p1] = 0.0
            k = min(fall, n - p1)
            if k > 0: g[p1:p1 + k] = np.linspace(0.0, 1.0, k + 1)[:k]
    return g


def moments(script):
    """The big moments of a film: the writer keeps them in its paper, a script typed by hand may carry them itself."""
    return [m for m in script.get("moments") or (script.get("paper") or {}).get("moments") or [] if isinstance(m, dict)]

def lands(m, clock):
    """The second on which a moment lands, or None: its line or its word is not in the film."""
    try:
        ln, w = clock["lines"][int(m["line"])], m.get("word"); words = clock["words"]; a, b = int(ln["first"]), int(ln["last"])
        if isinstance(w, str) and w.strip() and not w.strip().isdigit():      # the word itself, as the writer names it; one the voice's clock spells otherwise: the line's end (comicwrite.moments_at does the same)
            t = next((words[k]["t0"] for k in range(a, b + 1) if _plain(words[k].get("w")) == _plain(w)), words[b]["t1"])
        elif w not in ("", None):
            if not 0 <= int(w) <= b - a: return None
            t = words[a + int(w)]["t0"]
        else: t = words[a]["t0"] if a == b and not str(words[a].get("w") or "").strip() else words[b]["t1"]
        return round(float(t) + float(m.get("at") or 0), 3)
    except (KeyError, IndexError, TypeError, ValueError): return None

HELD_LEAST = 0.2                # a held picture shorter than this is none

def held(script, clock):
    """[[from, to]] film seconds of the pictures held whole: the face of each big moment (face_from to face_to, counted from its blow), until somebody in the film speaks (the narrator moves no mouth)."""
    who = [(float(clock["words"][k]["t0"]), float(clock["words"][k]["t1"])) for l in clock["lines"] if l.get("who") for k in range(int(l["first"]), int(l["last"]) + 1) if str(clock["words"][k].get("w") or "").strip()]; out = []
    for m in moments(script):
        h = lands(m, clock)
        try: a, b = h + float(m["face_from"]), h + float(m["face_to"])
        except (KeyError, TypeError, ValueError): continue
        a = max([a] + [e for s, e in who if s < a < e]); b = min([b] + [s for s, _e in who if s >= a])
        if b - a >= HELD_LEAST - 1e-9: out.append([round(a, 3), round(b, 3)])
    return out

def _lines_of(script):
    if not isinstance(script, dict): return []
    lines = script.get("lines") or (script.get("paper") or {}).get("lines") or []
    return lines if isinstance(lines, list) else []


def deep_index(ms, lines=()):
    """The index of the one deep moment: the moment on the last climb's \"out\" line, else the last moment (filmlaws.deep_moment); None = none."""
    try:
        from whatifs import filmlaws as FL
        return FL.deep_moment(ms, lines)
    except Exception: return len(ms) - 1 if ms else None


def told_moment(script, clock, hits):
    """K19: a told film's paper marks its greatest deed "strike" (telling.DIVIDE) and nobody mends a missing "moment": that deed had no silence and no blow. The moment made of the last "climax", else "strike", line of the second half;
    it lands on the first hard painted hit in that line (hits = [{"t", "name"}]), else its first, else on its first word; a quiet kind's deed (tellkind.forceful) is not made heavier. None = no such line."""
    lines, spans, words = _lines_of(script), (clock or {}).get("lines") or [], (clock or {}).get("words") or []
    if not words: return None
    end = float(words[-1]["t1"])
    for mark in ("climax", "strike"):
        for i in range(min(len(lines), len(spans)) - 1, -1, -1):
            if not (isinstance(lines[i], dict) and _truthy(lines[i].get(mark))): continue
            a, b = float(words[spans[i]["first"]]["t0"]), float(words[spans[i]["last"]]["t1"])
            if not 0.5 * end <= a <= 0.96 * end: continue      # a turn of the first half or the closing question is not it
            near = [h for h in hits if a - 0.3 <= h["t"] <= b + 0.5 and not re.search(MOUTHS, str(h.get("name") or ""))]
            h = min(near, key=lambda h: (not re.search(BLOWS, str(h.get("name") or "")), h["t"]), default=None)      # a chair before the deed is not the deed
            from whatifs import tellkind as TK
            return {"line": i, "word": 0, "at": round((h["t"] if h else a) - a, 3), "out_from": -DEEP_OUT_S[0], "out_to": 0.0, "hit_sound": str(h["name"]) if h and TK.forceful((script or {}).get("paper")) else ""}
    return None

def deep_strike(script, clock, hits):
    """RULES 39, for a road that lays the shots' own hits: (the second, the sound, which hit is that blow or None) of the one deep moment; None = none or it names no sound."""
    every = moments(script); k = deep_index(every, _lines_of(script))
    if k is None or not 0 <= k < len(every): return None
    h, name = lands(every[k], clock), _eff_name(str(every[k].get("hit_sound") or ""))
    if h is None or not name: return None
    near = [(h - x["t"], i) for i, x in enumerate(hits) if -1e-9 <= h - x["t"] <= HUSH_BLOW_S + 1e-9]
    return (hits[min(near)[1]]["t"], name, min(near)[1]) if near else (h, name, None)


def hush_window(h, m, is_deep, short=False):
    """(from, to) in film seconds code actually plays for a moment at h: a longer written hush is shortened to its range (keeping out_to), never refused."""
    a, b = h + float(m.get("out_from") or 0), h + float(m.get("out_to") or 0)
    hi = (SHORT_DEEP_MAX_S if short else DEEP_OUT_S[1]) if is_deep else BREATH_OUT_S[1]
    return (max(a, b - hi), b) if b - a > hi else (a, b)


def hush(at, n, deep=None, short=False, room=False):
    """The gain of everything around, sample by sample: counted on 23 films, 27 Dec 2026, ONE moment is deep (HUSH_DB, shortened to DEEP_OUT_S; in a Short to SHORT_DEEP_MAX_S) and every other is a breath (BREATH_DB, BREATH_OUT_S), down in FALL_S from its played from, back in BACK_S from its played to. `deep` is the index into `at` (None = the last, <0 = none); `room` = the room's own gain, ROOM_UP_DB up from there."""
    from whatifs.storysound import _SR
    d = np.zeros(n); t = np.arange(n) / _SR
    for k, (h, m) in enumerate(at):
        is_deep = (k == deep) if deep is not None else k == len(at) - 1
        a, b = hush_window(h, m, is_deep, short)
        db = (HUSH_DB if is_deep else BREATH_DB) - (ROOM_UP_DB if room else 0.0)
        if b - a > FALL_S: d = np.maximum(d, np.interp(t, [a, a + FALL_S, b, b + BACK_S], [0.0, db, db, 0.0]))
    return 10 ** (-d / 20)

PICTURE_LAG_S = 1 / 30      # a sound's stroke is heard one frame after its picture and never before it: light comes first
def from_stroke(x, name, pitch=0):
    """(a recording as it is laid on a picture, the seconds from its start to its first hard stroke): of a soft run-up one frame at most is kept, faded in (storysound.stroke)."""
    from whatifs import storysound as SS
    s = SS.stroke(name, x, pitch); cut = int(round((s - PICTURE_LAG_S) * SS._SR))
    if cut > 0 and float(np.max(np.abs(x[:cut]), initial=0.0)) >= 0.5 * float(np.max(np.abs(x), initial=0.0)): return x, 0.0      # only a soft run-up is ever cut: the kept second is not this recording's
    if cut <= 0: return x, s
    y = np.array(x[cut:], dtype=np.float64); k = min(len(y), int(0.005 * SS._SR)); y[:k] *= np.linspace(0.0, 1.0, k); return y, PICTURE_LAG_S

def _grows(x):
    """A recording that builds: its last third is at least twice as strong as its first."""
    k = len(x) // 3; return k > 0 and float(np.mean(x[-k:] ** 2)) > 4 * float(np.mean(x[:k] ** 2))

VOICED = r"roar|scream|shriek|cry|laugh|giggle|gasp|grunt|panic|pant|sigh|cough|bark|growl|whin|mew|meow|yap"      # somebody's own voice: never pitched into another's
def _turns(blows):
    """{id of a hit: (recording, pitch)} for every second hit of one name in the order they are heard: the same recording never twice in a row for the same thing (a sister recording, else two half tones off)."""
    out, seen = {}, {}
    for e in sorted((e for e in blows if e.get("x") is None and not e.get("mark") and not e.get("build")), key=lambda e: e["t"]):
        k = seen[e["name"]] = seen.get(e["name"], -1) + 1
        if k % 2 and not e.get("deep"):
            sisters = _sisters_of(e["name"])
            out[id(e)] = (sisters[k // 2 % len(sisters)], e.get("pitch", 0)) if sisters else (e["name"], e.get("pitch", 0) - (0 if re.search(VOICED, str(e["name"])) else 2.0))
    return out

RISER = "our_rise"                                 # Job 93: the build our own code makes (riser), never bought and never a recording
GROW_S, GROWS_MOST, GROW_PEAKS = (3.0, 6.0), 3, (0.55, 0.75, 1.0)      # a painted film's build before its great moment: so long, at most so many a film, their peaks (share of BUILD_PEAK), the last the largest
GROW_LONG = (3.0, 4.5, 6.0)                        # their seconds, the last the longest
GROW_CLEAR_S = 0.06                                # a build steps out of the way so long around every spoken word: it never covers one

def grow_on():
    """Is the great moment of a painted film heard coming (cell BUILDUP_ON, shipped TRUE)? Off = its bed as before."""
    from whatifs.core import S
    try: return bool(S("BUILDUP_ON", bool))
    except Exception: return True

def riser(n, sr, seed=""):
    """Job 93: a build made by our own code, level from end to end (build() makes it grow): a tone that climbs from 300 to 1,400 Hz under noise that thins as it goes (it narrows). Peak 1. (1 Jan 2027: from 300 to 1,400 Hz; under 350 Hz a phone gives nothing, and nobody heard it coming.)"""
    from whatifs import storysound as SS
    if n <= 0: return np.zeros(0)
    t = np.arange(n) / sr; s = np.linspace(0.0, 1.0, n)
    f = 300.0 * ((1400.0 / 300.0) ** s) if _new() else 90.0 * (4.0 ** s); tone = np.sin(2 * np.pi * np.cumsum(f) / sr) + 0.35 * np.sin(4 * np.pi * np.cumsum(f) / sr)
    w = SS._rng(seed, "rise").standard_normal(n); thin = np.diff(w, prepend=0.0) / 2.0      # the difference of the noise is its upper half: the sound gets narrower
    x = 0.6 * tone + 0.4 * ((1 - s) * w + s * thin) * 0.5
    pk = float(np.max(np.abs(x))) if len(x) else 0.0
    return x / pk if pk > 0 else x

def build(out, h, m):
    """What grows before a moment: the scene's own sound (a recording we have) or our own riser (RISER), from BUILD_LOW to BUILD_PEAK (times its "gain"), cut dead at its end when its row says so."""
    from whatifs import storysound as SS
    for b in m.get("build") or []:
        name = _eff_name(str(b.get("sound") or "")) if str(b.get("sound") or "") != RISER else RISER
        a, e = h + float(b.get("from") or 0), h + float(b.get("to") or 0); n = int((e - a) * SS._SR)
        x = riser(n, SS._SR, b.get("seed", "")) if name == RISER else SS._rec(name)
        if x is None or n < SS._SR // 10 or a < 0: continue
        if len(x) > n and _grows(x): x = x[-n:]      # its top lands on the moment, not somewhere past it
        y = np.resize(x, n) * BUILD_PEAK * float(b.get("gain") or 1.0) * (BUILD_LOW + (1 - BUILD_LOW) * np.linspace(0, 1, n) ** 1.6); k = min(n, int((0.006 if b.get("cut") else 0.15) * SS._SR)); y[-k:] *= np.linspace(1, 0, k); SS._put(out, a, y)

def grows(script, clock, total=None, fid=""):
    """Job 93: the builds of a painted film: [(second it lands, its moment with "build")] for at most GROWS_MOST of its moments, the one deep moment last and largest
    (GROW_PEAKS, GROW_LONG), each growing in the seconds before its silence (hush_window) and stopping dead where the silence begins. A build that would start before
    the film or before the moment ahead of it is shortened; under GROW_S[0] seconds it is left out. [] = the film has no great moment."""
    every = moments(script)
    if not every: return []
    k = deep_index(every, _lines_of(script)); short = (total is not None and total < SHORT_S) or str((script or {}).get("kind") or "").strip().lower() == "short"
    at = [(lands(m, clock), i) for i, m in enumerate(every)]
    if k is None or not 0 <= k < len(every) or at[k][0] is None: return []
    great = max(0.0, hush_window(at[k][0], every[k], True, short)[0] - GROW_LONG[-1])      # Job 105: the great one is placed first, whole; the others only where they land before it begins
    before = sorted([(h, i) for h, i in at if h is not None and i != k and h + 0.5 <= great + 1e-9], reverse=True)[:GROWS_MOST - 1]
    chosen = sorted(before) + [(at[k][0], k)]; out = []; floor = 0.0
    for rank, (h, i) in enumerate(chosen):
        r = len(GROW_LONG) - len(chosen) + rank      # the last (the deep one) takes the last, largest row
        a, _b = hush_window(h, every[i], i == k, short)
        start = max(floor, a - GROW_LONG[r])
        if a - start >= GROW_S[0] - 1e-9:
            out.append((h, dict(every[i], build=[{"from": round(start - h, 3), "to": round(a - h, 3), "sound": RISER, "cut": True, "gain": GROW_PEAKS[r], "seed": f"{fid}|{i}"}])))
        floor = h + 0.5
    return out

def clear_of_words(z, clock, sr):
    """A build's samples with every spoken word (and GROW_CLEAR_S around it) taken out, faded: it never covers a word."""
    words = (clock or {}).get("words") or []
    if not len(z) or not words: return z
    t = np.arange(len(z)) / sr; g = np.ones(len(z))
    for w in words:
        if not str(w.get("w") or "").strip(): continue
        a, b = float(w["t0"]) - GROW_CLEAR_S, float(w["t1"]) + GROW_CLEAR_S
        if b < 0 or a > t[-1]: continue
        g = np.minimum(g, np.interp(t, [a - 0.05, a, b, b + 0.05], [1.0, 0.0, 0.0, 1.0]))
    return z * g

def blow(out, h, m, deep=False, pitch=0, **kw):
    """The sound on which a moment lands: a blow with its weight, or a touch. Returns its name, "" = none. The greatest blow (deep=True) is DEEP_BLOW_DB over the others, its weight DEEP_WEIGHT_S longer, and pitched `pitch` semitones."""
    from whatifs import storysound as SS
    deep = bool(deep or kw.get("greatest") or kw.get("is_deep"))
    pitch = kw.get("semitones", kw.get("pitch_semitones", pitch))
    name = str(m.get("hit_sound") or "").strip(); eff = _eff_name(str(kw.get("name") or name)); x = SS._rec(eff) if eff else None
    if x is None: return ""
    hard = re.search(BLOWS, eff); over = 10 ** (DEEP_BLOW_DB / 20) if deep else 1.0
    if kw.get("gain_db") is not None: over *= 10 ** (float(kw["gain_db"]) / 20)
    y = _pitch_array(x, pitch)
    SS._put(out, h, from_stroke(y, eff, pitch)[0] if kw.get("struck") else y, SS.HIT_PEAK * (1 if hard else 10 ** (-TOUCH_DB / 20)) * over); w = SS._rec(WEIGHT) if hard else None
    if w is not None: SS._put(out, h + WEIGHT_S, _stretch(w, len(w) + int(DEEP_WEIGHT_S * SS._SR)) if deep else w, SS.HIT_PEAK * WEIGHT_G * over)
    if kw.get("great"):      # RULES 73: where the picture itself strikes, something huge is hit
        z = great_body(SS._SR); tail = SS._rec(GREAT_TAIL); k = int((h + WEIGHT_S) * SS._SR); m_ = min(len(z), len(out) - k); pk = max(float(np.max(np.abs(out))), 1e-9)
        out *= .6 / pk
        if m_ > 0: out[k:k + m_] += z[:m_]
        if tail is not None: SS._put(out, h + 2 * WEIGHT_S, _pitch_array(tail, GREAT_PITCH), GREAT_TAIL_G)
        out[:] = sum(np.tanh(1.8 * q) for q in _two(out, SS._SR)) if _new() else np.tanh(1.8 * out)
        for of, laid in GREAT_AFTER:      # what the thing itself still does when it has been hit: a hull groans, its chains swing; that tells its size
            if not re.search(of, eff or name): continue
            for n_, at_, pitch_, g_ in laid:
                w = SS._rec(n_)
                if w is not None: SS._put(out, h + at_, _pitch_array(w, pitch_), g_)
            break
    return name

GREAT_TAIL, GREAT_PITCH, GREAT_TAIL_G = "explosion_far", -5.0, 0.5
GREAT_AFTER = (      # (what was hit, by the name of its sound: [(recording, seconds after, half tones, share)])
    (r"metal|iron|steel|anvil|clang|chain|bell|sword|car_", (("metal_scrape", 0.2, -12.0, 0.85), ("lamp_chain", 0.55, -5.0, 0.35))),
    (r"splash|water|wave|sea", (("splash_many", 0.15, -7.0, 0.5),)),
    (r"wood|door|branch|table|floor", (("wood_break", 0.12, -7.0, 0.5), ("wood_crack", 0.5, -5.0, 0.3))),
    (r"rope|cloth|leather|snap|rip|tear", (("cloth_rip", 0.05, -5.0, 0.6), ("wood_crack", 0.0, 0.0, 0.4))),
    (r"glass|ice|plate|window|crystal", (("ice_crack", 0.1, -7.0, 0.5), ("glass_break", 0.3, -4.0, 0.35))),
)
def _new():
    from whatifs import breath as BR
    return BR.new_sound()
def _body_before(r):
    """The great blow's body before the cell SOUND_NEW_ON."""
    n = int(1.4 * r); t = np.arange(n) / r; f = 40 + 70 * np.exp(-t / .07); boom = np.sin(2 * np.pi * np.cumsum(f) / r) * np.exp(-t / .38)
    noise = np.random.default_rng(3).standard_normal(n); F = np.fft.rfft(noise); k = np.fft.rfftfreq(n, 1 / r); F *= np.exp(-.5 * (np.log(np.maximum(k, 1) / 380) / .55) ** 2); crunch = np.fft.irfft(F, n); crunch *= np.exp(-t / .16) / max(1e-9, float(np.max(np.abs(crunch[:n // 8]))))
    x = boom + .9 * crunch; x[:max(1, int(.003 * r))] *= np.linspace(0, 1, max(1, int(.003 * r))); return x / float(np.max(np.abs(x)))
def _two(x, r, at=200.0):
    """(what lies under `at` Hz, the rest): each is pressed by itself, or the boom chops what lies over it 40 to 100 times a second, and that is heard as a loudspeaker breaking (blind, 1 Jan 2027: "harsh, almost like speaker breakup")."""
    F = np.fft.rfft(x); low = np.fft.irfft(F / (1 + (np.fft.rfftfreq(len(x), 1 / r) / at) ** 6), len(x)); return low, x - low
def great_body(r):
    """The body of a great blow, made by code: a boom that falls from 110 to 40 Hz and over it the skin of a huge drum, nine tones from 172 to 1,620 Hz that bend down as it is hit, which a phone's small speaker can give out, with one short puff of air. (For a day it was noise round 700 Hz, and one of two listeners heard it crackle.)"""
    if not _new(): return _body_before(r)
    n = int(1.4 * r); t = np.arange(n) / r; f = 40 + 70 * np.exp(-t / .07); boom = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / r) * np.exp(-t / .38)); bend = np.cumsum(1 + .22 * np.exp(-t / .035)) / r
    z = sum(g * np.sin(2 * np.pi * hz * bend + 1.7 * k) * np.exp(-t / (1.3 * s)) for k, (hz, g, s) in enumerate(DRUM)); k = np.fft.rfftfreq(n, 1 / r); F = np.fft.rfft(np.random.default_rng(3).standard_normal(n)) * np.exp(-.5 * (np.log(np.maximum(k, 1) / 800) / .55) ** 2)
    puff = np.fft.irfft(F, n); puff *= np.exp(-t / .05) / max(1e-9, float(np.max(np.abs(puff[:n // 8])))); x = boom + 1.2 * z / float(np.max(np.abs(z))) + .4 * puff; x[:max(1, int(.003 * r))] *= np.linspace(0, 1, max(1, int(.003 * r))); return x / float(np.max(np.abs(x)))
DRUM = ((172, 1.0, .20), (254, .95, .19), (338, .9, .17), (437, .95, .15), (620, .85, .13), (810, .7, .11), (1010, .5, .085), (1230, .32, .06), (1620, .2, .04))      # (Hz, loudness, seconds it rings). Over 400 Hz two neighbours lie more than 150 Hz apart: nearer, they beat 30 to 150 times a second, and that is heard as a crackle
GREAT_ROOM_S, GREAT_ROOM_DB = 0.25, 6.0
MOUTHS = r"breath|gasp|sigh|grunt|laugh|giggle|cry|scream|shriek|panic|pant|throat|cough|gulp|yawn|snor|sniff|roar|hum|mew|meow|bark|growl|whin|yap|jingle|drip|creak|squeak|scuff|rub|paper|switch|chime|steam|flap"      # what a mouth does, a drop, a creak is never a great blow: a thud is laid beside it
GREAT_UNDER_DB, GREAT_APART_S, GREAT_NEAR_S = 4.0, 5.0, 0.4      # so little under the voice's peaks (it is so dense that it stands over the voice in a silence); never two within so long, or none is great; so near a sound of ours takes the strike
BEFORE_S, BEFORE_DB, UNDER_BLOW_DB, HELD_S, AFTER_S = 0.25, 60.0, 14.0, 0.45, 0.5      # the short nothing before it: every other sound goes so long, so far; with the blow it is back so far down (the picture's own sounds and the music's break are heard), and whole again in so long
SMALL, SIZED = r"creak|squeak|scrape|rattle|snap|crack|rip|chain|latch|clang", -8.0
def sized(blows, spans):
    """A creak, a rip or a snap of something huge is as deep as the thing is large. spans = [(from, to)] of the shots with something huge."""
    for b in blows:
        if not b.get("pitch") and not b.get("build") and re.search(SMALL, str(b["name"])) and any(a <= b["t"] < z for a, z in spans): b["pitch"] = SIZED
    return blows


def great_blows(times, blows, quiet=()):
    """The strikes of the picture (seconds) given to the blows laid there: the nearest one becomes great, or a thud is laid where the picture strikes and nothing sounds. A strike in a silence of the voice (quiet = [(from, to)]) goes before the ones
    around it: there alone it is heard whole. Returns the seconds of the great ones."""
    out = []; still = lambda t: any(a - .4 <= t < b - .2 for a, b in quiet)
    for b in blows if _new() else ():      # 1 Jan 2027: the film's deepest blow has the same body, which a phone can sound; its place under the voice stays its own
        if b.get("deep") and not re.search(MOUTHS, str(b["name"])): b["great"] = True
    for t in sorted(times, key=lambda t: (not still(t), t)):
        if any(abs(t - x) < GREAT_APART_S for x in out): continue
        near = [b for b in blows if abs(b["t"] - t) <= GREAT_NEAR_S and not b.get("mark") and not b.get("build") and not re.search(MOUTHS, str(b["name"]))]
        b = min(near, key=lambda b: abs(b["t"] - t)) if near else None
        if b is None: b = {"t": round(t, 3), "name": "thud", "deep": False, "pitch": 0, "under": LIFT_ROW_DB, "gain": 1.0, "x": None, "build": False}; blows.append(b)
        if not b["deep"]: b.update(great=True, under=min(b["under"], GREAT_UNDER_DB))
        out.append(b["t"])
    return sorted(out)

def is_dull(name):
    """Job 117 lesson 1: is a sound a dull blow (boom, thud, bang ...), not a bright click?"""
    n = str(name or "").lower(); return bool(re.search(DULL, n)) and not re.search(BRIGHT, n)


def off_word(t, name, starts):
    """Job 117 lesson 1: the onset (seconds) of a sound, moved off a word's beginning: a dull blow whose onset falls within DULL_ON_WORD_S after a spoken word's start (starts = the words' starts)
    moves to the nearest free place, at most DULL_MOVE_MAX_S later; none free, or a bright click: it stays where it is."""
    if not is_dull(name): return t
    on = lambda x: any(w <= x < w + DULL_ON_WORD_S for w in starts)
    if not on(t): return t
    free = [x for x in [t] + [w + DULL_ON_WORD_S for w in starts] if t <= x <= t + DULL_MOVE_MAX_S + 1e-9 and not on(x)]
    return round(min(free), 4) if free else t


def word_starts(word, r):
    """The spoken words' starts (seconds) of a 0..1 curve of speech, sample by sample (_talk with no gap)."""
    w = np.asarray(word) >= 0.5
    return (np.flatnonzero(w[1:] & ~w[:-1]) + 1) / float(r)


def quiet_before(x, gaps):
    """Job 117 lesson 2: how long everything else is quiet before a great blow at x seconds: the time since the voice stopped (gaps = [(from, to)] where nobody speaks), within QUIET_BEFORE_S, at least QUIET_LEAST_S."""
    a = max((g0 for g0, g1 in gaps if g0 <= x <= g1 + 0.05), default=None)
    return QUIET_LEAST_S if a is None else max(QUIET_LEAST_S, min(QUIET_BEFORE_S[1], x - a))


def before(times, n, r, lens=None):
    """The gain of the music around the great blows, sample by sample: a short nothing before each, back behind it. lens = how long before each it is quiet (job 117 lesson 2: quiet_before); none = BEFORE_S."""
    t = np.arange(n) / r; g = np.zeros(n)
    for k, x in enumerate(times):
        b = BEFORE_S if lens is None else float(lens[k])
        g = np.minimum(g, np.interp(t, [x - b - 0.06, x - b, x - 0.01, x, x + HELD_S, x + HELD_S + AFTER_S], [0.0, -BEFORE_DB, -BEFORE_DB, -UNDER_BLOW_DB, -UNDER_BLOW_DB, 0.0]))
    return 10 ** (g / 20)

ALONE_LATE_S, ALONE_BACK_S, ALONE_OVER_DB, PHONE = 0.35, 0.3, 1.0, (150.0, 4000.0)      # K43d: a great blow waits so long for the word to end; the music is back so long after; it stands so much over the narrator, as a phone hears both
TEAR_AGAIN = 0.16      # a long tear made from our short one: again every so many seconds
def alone(clock, blows):
    """K43d: the ordered blow of each silence the voice left after a great deed (clock["alone"] = [[line, the word's end, the next word]]) is marked to stand alone: it waits for the word to end, ALONE_LATE_S at most,
    is as large as a great blow, and nothing hushes it. Returns [(from, to)] in which the music is gone. A deed with no sound ordered gets none here."""
    out = []
    for _i, a, b in (clock or {}).get("alone") or []:
        mouth = lambda x: bool(re.search(MOUTHS, str(x["name"])))
        near = [x for x in blows if a - 0.6 <= x["t"] < b - 0.3 and not x.get("mark") and not x.get("build") and not x.get("alone") and (not mouth(x) or str(x["name"]).startswith("crowd"))]      # one mouth is no blow; a crowd's gasp is a deed
        if not near: continue
        x = min(near, key=lambda x: (not x.get("deep"), mouth(x), not re.search(BLOWS, str(x["name"])), abs(x["t"] - a)))
        if 0 <= a + 0.02 - x["t"] <= ALONE_LATE_S: x["t"] = round(a + 0.02, 3)
        x.update(alone=(a, b), great=not mouth(x), under=0.0, gain=1.0); x.pop("quiet", None); out.append((a, b))      # no boom under a gasp
    LAST["alone"] = out; return out

def gone(windows, n, r):
    """The gain of the music, sample by sample: nothing in each window, back ALONE_BACK_S after it."""
    t = np.arange(n) / r; g = np.ones(n)
    for a, b in windows: g = np.minimum(g, np.interp(t, [a - 0.12, a, b - 0.05, b + ALONE_BACK_S], [1.0, 0.0, 0.0, 1.0]))
    return g

def _phone(x, r):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / r); F[(f < PHONE[0]) | (f > PHONE[1])] = 0
    return np.fft.irfft(F, len(x))

def as_loud_as(z, level, r, skip=0.0):
    """A blow at least ALONE_OVER_DB over `level` (RMS, as a phone hears it) in its first 0.35 s after `skip` (what still lies on the word), pressed as far as it needs and never over LIFT_TOP."""
    z = np.asarray(z, np.float64) / max(1e-9, float(np.max(np.abs(z), initial=0.0)))
    for k in (1.0, 2.0, 3.5, 6.0, 10.0, 18.0):
        c = np.tanh(k * z) / np.tanh(k); i = max(0, min(len(c) - int(.1 * r), int(skip * r))); head = _phone(c[i:i + int(.35 * r)], r); g = level * 10 ** (ALONE_OVER_DB / 20) / max(1e-9, float(np.sqrt(np.mean(head ** 2))))
        if g <= LIFT_TOP: break
    return c * min(g, LIFT_TOP)

DENSE_LOW, DENSE_KNEE = 1.25, .7      # the weight's peak against the decided one; from this share of a voice's peaks on the sum is rounded, never cut
def dense(z, level, r, skip, over, peak, cap=0.0):
    """(sound, True = it can be made no denser): a great blow whose weight keeps its decided `peak`, and whose drum is raised by itself until its first 0.35 s after `skip` stand `over` dB over `level` (RMS) where a phone sounds; the whole never over `cap`, a voice's own peaks (as loud as a voice: 27 Dec 2026)."""
    z = np.asarray(z, np.float64); i = max(0, min(len(z) - int(.1 * r), int(skip * r))); low, high = _two(z, r); cap = max(cap, peak); want = level * 10 ** (over / 20); a, b = 0.0, 2.5
    low = low / max(1e-9, float(np.max(np.abs(low)))) * peak * DENSE_LOW; high = np.tanh(2.0 * high / max(1e-9, float(np.max(np.abs(high))))) * peak
    fit = lambda x: np.where(np.abs(x) > DENSE_KNEE * cap, np.sign(x) * cap * (DENSE_KNEE + (1 - DENSE_KNEE) * np.tanh((np.abs(x) / cap - DENSE_KNEE) / (1 - DENSE_KNEE))), x)
    heard = lambda x: float(np.sqrt(np.mean(_phone(x[i:i + r], r)[:int(.35 * r)] ** 2)))
    for _ in range(18):
        m = (a + b) / 2; a, b = (m, b) if heard(fit(low + m * high)) < want else (a, m)
    x = fit(low + b * high); return x, heard(x) < want * .98
PHONE_OVER_DB, PHONE_LEAST_DB, PHONE_MORE_DB, PHONE_STILL_S = 2.0, -30.0, 6.0, 0.1      # 1 Jan 2027: a great blow stands so much over the narrator in a phone's band, and its first 0.2 s at least so loud; one new mix asks at most so much more; measured only where at least so much of it lies in a silence
def phone_check(path, voice, blows):
    """The finished sound at `path` (film or wav) as a phone gives it: for every great or deepest blow what its first 0.35 s lack to stand PHONE_OVER_DB over the narrator, 150 to 4,000 Hz: [{"t": the blow's own second, "name", "over": dB over the narrator, "short": dB lacking, 0 = right}]. voice = the narrator alone, on the same clock.
    A blow under a word is left out: there the word wins. Nothing can be read = []. It never raises and holds nothing."""
    import soundfile as sf, subprocess, tempfile
    want = [b for b in blows or () if (b.get("great") or b.get("deep")) and not b.get("mark") and not b.get("build")]
    if not want: return []
    tmp = ""
    try:
        if not str(path).lower().endswith(".wav"):
            fd, tmp = tempfile.mkstemp(suffix=".wav"); os.close(fd); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "48000", tmp], check=True, timeout=600)
        y, r = sf.read(tmp or path, dtype="float64", always_2d=True); y = y.mean(1); v, rv = sf.read(voice, dtype="float64", always_2d=True); v = v.mean(1)
        if rv != r: v = np.interp(np.arange(int(len(v) * r / rv)) * rv / r, np.arange(len(v)), v)
        v = np.pad(np.abs(v), (0, max(0, len(y) - len(v))))[:len(y)]; k = int(.02 * r); m = len(y) // k; on = np.repeat(v[:m * k].reshape(m, k).max(1) > .02 * v.max(initial=0.0) + 1e-9, k); on = np.pad(on, (0, len(y) - len(on))); B = 1 << 18; near = np.zeros(len(y), bool)
        for b in want: near[max(0, int((b["t"] - .1) * r)):int((b["t"] + 1.5) * r)] = True
        said = [q for i in range(0, len(y), B) if (o := (on & ~near)[i:i + B]).any() for q in [_phone(y[i:i + B], r)[o]]]
        if not said: return []
        said = 10 * math.log10(float(np.mean(np.concatenate(said) ** 2)) + 1e-12); out = []
        for b in want:
            i = int((b["t"] + PICTURE_LAG_S) * r); z = _phone(y[max(0, i - r // 4):i + r], r)[min(i, r // 4):]; still = ~on[i:i + int(.35 * r)]; head = z[:len(still)]
            if still.sum() < PHONE_STILL_S * r: continue
            db = lambda q: 10 * math.log10(float(np.mean(q ** 2)) + 1e-12); first = still[:int(.2 * r)]
            over = db(head[still]) - said; short = max(0.0, PHONE_OVER_DB - over, PHONE_LEAST_DB - db(head[:len(first)][first]) if first.any() else 0.0)
            out.append({"t": b["t"], "name": b["name"], "over": round(over, 1), "short": round(short, 1) if short > .25 else 0})
        return out
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"the great blows were not measured as a phone gives them ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); return []
    finally:
        if tmp and os.path.exists(tmp): os.remove(tmp)


GREAT_WORD_UP_DB, WORD_ROOM_UNDER_DB, WORD_ROOM_S, WORD_ROOM_LEAST_S = 8.0, 11.0, 1.4, 0.3      # 1 Jan 2027: the music lies so much less under the hero's great word; the room that answers it: under the voice's peaks, its seconds, and the least silence it needs
def word_rooms(voice, units, which):
    """The room answers the hero's great word: its echo, laid as a deed (LAST["blows"]) from the word's end to the next word at most, never over a word. In the voice itself it would count as speech and press down the blow that follows. Returns how many."""
    import soundfile as sf
    from whatifs import storysound as SS
    x, r = sf.read(voice, dtype="float64", always_2d=True); x = x.mean(1); said = sorted((float(w["s"]), float(w["e"])) for u in units for w in u.get("words") or [] if str(w.get("w") or "").strip()); done = 0
    for u in units:
        w = [q for q in u.get("words") or [] if str(q.get("w") or "").strip()]
        if u.get("line") not in which or not w: continue
        a, b = float(w[0]["s"]), float(w[-1]["e"]); free = min([WORD_ROOM_S] + [s - b - .05 for s, _e in said if s >= b - 1e-6]); z = x[int(a * r):int(b * r)]
        if free < WORD_ROOM_LEAST_S or not len(z) or not np.abs(z).max(): continue
        n = int(WORD_ROOM_S * r); h = np.random.default_rng(3).standard_normal(n) * np.exp(-np.arange(n) / r * 4.2); h = np.convolve(h, np.ones(9) / 9, "same"); m = len(z) + n
        y = np.fft.irfft(np.fft.rfft(z, m) * np.fft.rfft(h, m), m)[len(z):len(z) + int(free * r)]; k = min(len(y), int(.12 * r)); y[-k:] *= np.linspace(1, 0, k)
        if r != SS._SR: y = np.interp(np.arange(int(len(y) * SS._SR / r)) * r / SS._SR, np.arange(len(y)), y)
        LAST["blows"].append({"t": round(b, 3), "name": "word_room", "deep": False, "pitch": 0, "under": WORD_ROOM_UNDER_DB, "gain": 1.0, "x": y, "build": False}); done += 1
    return done


def guarded(laid):
    """The seconds of every single sound the voice's guard presses down for itself alone (voiceheard.duck_file): what the bed laid, and every blow of LAST, also a thud great_blows added, or a blow that waited for its word, after "laid" was written; an unnamed one pulled the music of the whole line down with it."""
    return sorted({round(float(t), 2) for t, n in laid if not str(n).startswith("music:")} | {round(float(b["t"]), 2) for b in LAST.get("blows") or ()})


STRUCK_HARD = r"slap|slam|bang|crash|explosion"      # a hard blow that is a row's own sound: seen, so never left out as one time too many
LIFT_OTHER_DB, LIFT_ROW_DB, LIFT_SAID_DB, LIFT_STILL_DB = 4.0, 8.0, 14.0, 5.0      # peaks under a voice's peaks (the greatest blow: 0): another big moment's blow; a deed where nobody speaks; a deed while somebody speaks; a deed in a stopped world, where it is all there is
LIFT_TALK_DB, LIFT_TOP, LIFT_AHEAD_S = 6.0, 0.89, 0.003      # a blow on a spoken word is so much lower; the file's top (shortab.mix); so far ahead what is laid gives way to it
WEATHER = r"(^|_)(wind|rain|storm|snowstorm)(_|$)"

def in_bed(name):
    """Does a row's sound stay in the bed with the music: a room, or weather? All else is a deed: lift() lays it."""
    from whatifs import storysound as SS
    n = str(name or "").strip().lower(); return bool((SS.library().get(n) or {}).get("place") or re.search(WEATHER, n))

def _talk(av, r, top, gap):
    """Where somebody speaks, 0..1 sample by sample (av = the voice, absolute; top = its peaks): pauses shorter than `gap` seconds count as speech."""
    k = max(1, int(0.02 * r)); n = len(av) // k + 1; on = np.array([av[i * k:(i + 1) * k].max(initial=0.0) > 0.06 * top for i in range(n)]); at = np.flatnonzero(on)
    for a, b in zip(at[:-1], at[1:]):
        if 1 < b - a <= gap / 0.02: on[a:b] = True
    w = np.ones(3) / 3; return np.interp(np.arange(len(av)) / k, np.arange(n) + 0.5, np.convolve(on.astype(float), w, "same"))

def _give_way(z, y, r):
    """The laid sounds z under the file's top where the mix y is loud already: they alone give way, LIFT_AHEAD_S ahead, nothing around them does."""
    from numpy.lib.stride_tricks import sliding_window_view as win
    k = max(1, int(LIFT_AHEAD_S * r)); g = np.clip((LIFT_TOP - np.abs(y)) / np.maximum(np.abs(z), 1e-9), 0.0, 1.0)
    if g.min(initial=1.0) >= 1.0: return z
    low = win(np.pad(g, k, constant_values=1.0), 2 * k + 1).min(1); return z * win(np.pad(low, k // 2, mode="edge"), 2 * (k // 2) + 1).mean(1)

def lift(path):
    """What is done in the film of the last bed(apart=True), laid over its mix at `path`, already as loud as every film, against the voice's peaks in it (LIFT_*). (In the bed it lay as far under the voice as the music does: measured 27 Dec 2026, the greatest slap 15 dB under a word.) Returns [[seconds, name, dB against the voice where nobody speaks]]."""
    import soundfile as sf
    from whatifs import shortab as AB, storysound as SS
    out = []; stem = AB.stem_paths(path)["voice"]
    if not LAST.get("blows") or not os.path.exists(stem): return out
    y, r = sf.read(path, dtype="float64", always_2d=True); v = np.abs(sf.read(stem, dtype="float64", always_2d=True)[0].mean(1)); on = v > 0.02 * v.max(initial=0.0) + 1e-9; n = len(y)
    if not on.any(): return out
    v, on = (np.pad(q, (0, max(0, n - len(q))))[:n] for q in (v, on)); top = float(np.quantile(np.abs(y).max(1)[on], 0.999)); own = float(np.quantile(v[on], 0.999)); word, line = _talk(v, r, own, 0.0), _talk(v, r, own, 0.6); starts = word_starts(word, r)
    done, struck = np.zeros(n), np.zeros(n)
    spans = []      # filled by the marks really laid, which therefore go first
    sv = sf.read(stem, dtype="float64", always_2d=True)[0].mean(1); sv = np.pad(sv, (0, max(0, n - len(sv))))[:n]
    turns = _turns(LAST["blows"])
    said = None
    if any(e.get("alone") or _new() and (e.get("great") or e.get("deep")) for e in LAST["blows"]):      # the narrator's own level in this mix, as a phone hears it
        mono, B = y.mean(1), 1 << 18      # block by block: a long film's sound is not transformed in one
        said = float(np.sqrt(np.mean(np.concatenate([_phone(mono[i:i + B], r)[on[i:i + B]] for i in range(0, n, B) if on[i:i + B].any()]) ** 2)))
    for e in sorted(LAST["blows"], key=lambda e: not e.get("mark")):
        if e.get("mark"):
            z = np.asarray(power_mark(r), np.float64); pk = float(np.max(np.abs(z))) if len(z) else 0.0
            a, b = e.get("word") or (0.0, 0.0); i0, i1 = max(0, int(round(float(a) * r))), min(n, max(int(round(float(a) * r)) + 1, int(round(float(b) * r))))
            wp = float(np.max(np.abs(v[i0:i1]))) if i1 > i0 else 0.0
            if wp > 1e-9:      # the stem is before the mix's loudness gain: the gain is read from the word itself
                g = float(y[i0:i1].mean(1) @ sv[i0:i1]) / max(float(sv[i0:i1] @ sv[i0:i1]), 1e-12); wp *= g if g > 0 else 1.0
            i = int(round(e["t"] * r))
            if pk <= 0 or wp <= 0 or i >= n: continue
            z = (z / pk * wp * 10 ** (-POWER_MARK_DB / 20.0))[:n - i]; j = i + len(z)
            if j <= i: continue
            done[i:j] += z; spans.append((i, j)); out.append([round(e["t"], 2), POWER_MARK, -POWER_MARK_DB]); continue
        name, pitch = turns.get(id(e), (e["name"], e["pitch"]))
        if e["x"] is None:
            z = np.zeros(4 * SS._SR); blow(z, 0.0, {"hit_sound": name}, deep=e["deep"], pitch=pitch, great=bool(e.get("great")), struck=True); rec = SS._rec(_eff_name(name))
            lead = from_stroke(rec, _eff_name(name), pitch)[1] if rec is not None else 0.0
        else: z, lead = (np.asarray(e["x"], np.float64), 0.0) if e["build"] else from_stroke(np.asarray(e["x"], np.float64), e["name"], pitch)
        if name == "cloth_rip" and e.get("great") and (rec := SS._rec(name)) is not None:      # cloth that tears long, from our own short rip
            for k in range(1, 7): SS._put(z, k * TEAR_AGAIN, _pitch_array(rec, -2 - k % 3), SS.HIT_PEAK * 0.8)
        pk, i = float(np.max(np.abs(z), initial=0.0)), int(round((e["t"] + (0.0 if e["build"] else PICTURE_LAG_S - lead)) * r))      # the stroke, not the file's start, one frame after the picture
        if pk <= 0 or i >= n: continue
        if not e["build"] and not e.get("alone") and is_dull(name): i = int(round((off_word(i / r + lead, name, starts) - lead) * r))      # job 117 lesson 1: a dull blow's stroke never lies on a word's beginning
        if not e["build"] and not e.get("great") and not e["deep"] and not e.get("alone") and any(x - q <= i / r + lead < x - 0.02 for x, q in LAST.get("quiet_before") or []): continue      # job 117 lesson 2: before a great blow nothing else sounds
        end = next((s1 for s0, s1 in spans if s0 <= i < s1), None)
        if end is not None and not e["build"]:      # inside a power sound: the greatest blow moves to its end, any other hit is left out
            if not e["deep"] or end >= n: continue
            i = end
        if r != SS._SR: z = np.interp(np.arange(int(len(z) * r / SS._SR)) * SS._SR / r, np.arange(len(z)), z)
        z = z[:n - i]; j = i + len(z); hit = e["x"] is None
        if e.get("alone") and said:      # K43d: nobody speaks: it stands at the narrator's own level or above
            if _new() and hit and e.get("great"): z, e["at_most"] = dense(z, said, r, e["alone"][0] - i / r, PHONE_OVER_DB + min(PHONE_MORE_DB, float(e.get("more") or 0.0)), top, top); struck[i:j] += z
            else: struck[i:j] += as_loud_as(z, said, r, e["alone"][0] - i / r)[:j - i]
            out.append([round(i / r, 2), e["name"], ALONE_OVER_DB]); continue
        if q := e.get("quiet"): z = z * np.interp(np.arange(i, j) / r, [q[0] - FALL_S, q[0], q[1], q[1] + BACK_S], [1.0, 10 ** (-HUSH_DB / 20), 10 ** (-HUSH_DB / 20), 1.0])      # also what began before and rings on
        if _new() and said and hit and pk and (e.get("great") or e.get("deep")):      # 1 Jan 2027: where a phone sounds it stands over the narrator by its body; its peak stays the one decided; the guard of the words below stays
            z, e["at_most"] = dense(z, said, r, lead, PHONE_OVER_DB + min(PHONE_MORE_DB, float(e.get("more") or 0.0)), own_peak := top * e["gain"] * 10 ** (-e["under"] / 20), top); pk = own_peak
        db = -e["under"] - ((LIFT_TALK_DB / 4 if e.get("great") else LIFT_TALK_DB) * word[i:j] if hit else max(0.0, LIFT_SAID_DB - e["under"]) * line[i:j])
        (struck if hit or e["build"] else done)[i:j] += z / pk * top * e["gain"] * 10 ** (db / 20); out.append([round(i / r, 2), e["name"], -round(e["under"], 1)])
    if LAST.get("hush"): done *= np.interp(np.arange(n) / r, np.arange(int(n * SS._SR / r) + 1) / SS._SR, hush(LAST["hush"][0], int(n * SS._SR / r) + 1, *LAST["hush"][1:]))      # a big moment's hush falls on what is done, not on its own blow
    for e in LAST["blows"]:      # RULES 73: at a great blow all else steps back for a quarter of a second: beside a voice as loud as ours there was no room for it, and nobody heard it
        if e.get("great"): y *= (10 ** (np.interp(np.arange(n) / r, [e["t"] - .03, e["t"], e["t"] + GREAT_ROOM_S, e["t"] + GREAT_ROOM_S + .3], [0.0, -GREAT_ROOM_DB, -GREAT_ROOM_DB, 0.0]) / 20))[:, None]
    z = _give_way(done + struck, np.abs(y).max(1), r); sf.write(path, (y + z[:, None]).astype(np.float32), r); return out

def _body_name():
    """The hand-typed opening slap's body, chosen by the words of our recordings' list: the first whose "what" says thud, else knock, else the blows' weight."""
    from whatifs import storysound as SS
    try: lib = SS.library()
    except Exception: return WEIGHT
    for word in ("thud", "knock"):
        got = sorted(n for n, x in lib.items() if word in str(x.get("what") or "").lower())
        if got: return got[0]
    return WEIGHT

def _hand_slap(script):
    """A film typed by hand (its moments stand on the script itself, not in its paper) whose first moment names \"slap\": True (counted on 23 films, 27 Dec 2026, it alone keeps the first-frame slap)."""
    top = script.get("moments") if isinstance(script, dict) else None
    first = top[0] if isinstance(top, list) and top and isinstance(top[0], dict) else {}
    return str(first.get("hit_sound") or "").strip().lower() == OPENING


def _opening(out):
    """A hand-typed film's opening slap on its first frame, with its body under it (OPENING_BODY_S later); counted on 23 films, 27 Dec 2026, no other film gets it. Returns its name, "" = none."""
    from whatifs import storysound as SS
    x = SS._rec(OPENING)
    if x is None: return ""
    SS._put(out, 0.0, x, SS.HIT_PEAK); w = SS._rec(_body_name())
    if w is not None: SS._put(out, OPENING_BODY_S, w, SS.HIT_PEAK * OPENING_BODY_G)
    return OPENING

PLACE_SOUNDS = {"desert": "desert_wind", "forest": "wind_leaves", "woods": "wind_leaves", "harbour": "sea", "harbor": "sea", "ship": "sea", "snow": "winter_wind", "ice": "winter_wind", "window": "air"}
def _room(r):
    """The room's words of a shot, "" = a card or a shot without a place."""
    p = str(r.get("place") or ""); light = r.get("light")
    if r.get("kind") != "scene" or not p: return ""
    if p not in ROOM: return PLACE_SOUNDS.get(p.lower(), p)      # K19: a told film's places are the writer's own words: each was heard as the last known room (a kitchen on a beach); without a recording it is quiet
    return "rain" if p in OUTSIDE and light == "rain" else "night_street" if p in ("street", "square") and light == "night" else ROOM[p]

def _room_runs(rows, sp):
    """[[first frame, frame after the last, room word]] the places run in, a card keeping the room it stands in."""
    runs = []
    for r, (a, b) in zip(rows, sp):
        w = _room(r)
        if runs and (not w or runs[-1][2] == w): runs[-1][1] = b
        elif w: runs.append([a, b, w])
    return runs

MODERN = frozenset(("street", "night_street", "bus", "cafe", "office", "shop", "car", "metro", "motorway", "server_room", "plane", "train"))      # rooms with engines, tills or cups: never guessed for a place that only looks like none of ours
OPEN_AIR = re.compile(r"\b(outside|field|hill|valley|cliff|gate|road|path|yard|courtyard|deck|roof|tower|plain|sky|clouds?|camp|bridge|walls?|ruins?|coast|shore|island|mountain|peak|ridge|garden|square|village|graveyard|quarry|crater|canyon|steppe|meadow|wood|wall)s?\b", re.I)
NOWHERE = re.compile(r"\b(void|nothing|nowhere|space|dream|darkness|blackness|limbo)\b", re.I)
QUIET_OUT_DB, QUIET_IN_DB, QUIET_IN_HZ = 4.0, 9.0, 500.0      # a place of no recording: leaves in the wind, so much lower; indoors the same air through a wall, lower still
ROOM_LEAD_S, ROOM_CROSS_S = 0.4, 0.3      # a room is heard so long before it is seen, and two cross over in so long
SILENT_PLACES = set()      # the places of the film being mixed that stay silent
def _inside(words):
    """The recorded place whose name stands inside a longer word ("riverside", "seashore", "farmhouse kitchen"), "" = none."""
    from whatifs import storysound as SS
    names = {n: n for n, x in SS.library().items() if x.get("place") and "_" not in n and len(n) >= 3}; names.update({k: v for k, v in {**ROOM, **PLACE_SOUNDS}.items() if len(k) >= 4 and k != "hall" and SS._rec(SS.place(v)) is not None})
    for w in re.findall(r"[a-z]+", str(words).lower()):
        got = max((n for n in names if (w.startswith(n) or w.endswith(n)) and (len(n) >= 4 or w in (n, n + "s") or w in ("seashore", "seaside", "seabed"))), key=len, default="")
        if got: return names[got]
    return ""

def _recorded(word, room_set=""):
    """(the recording of a place, dB lower, through a wall): its own; one whose name stands inside its words; its set's, where that holds no engine; else quiet air, outdoors or indoors. ("", 0, False) = it stays silent."""
    from whatifs import storysound as SS
    have = lambda w: w and SS._rec(SS.place(w)) is not None
    if have(word): return word, 0.0, False
    if NOWHERE.search(str(word)): return "", 0.0, False
    if have(w := _inside(word)): return w, 0.0, False
    w = ROOM.get(str(room_set or ""), str(room_set or ""))
    if have(w) and SS.place(w) not in MODERN: return w, 0.0, False
    if not have("wind_leaves"): return "", 0.0, False
    return ("wind_leaves", QUIET_OUT_DB, False) if OPEN_AIR.search(str(word)) else ("wind_leaves", QUIET_IN_DB, True)

def _through_a_wall(x, sr): X = np.fft.rfft(x, 2 * len(x)); f = np.fft.rfftfreq(2 * len(x), 1 / sr); return np.fft.irfft(X / (1 + (f / QUIET_IN_HZ) ** 2))[:len(x)]

def _rooms_before(rows, sp, n, rng, clock=None, at=(), still=None):
    """The places as they were laid before the cell SOUND_NEW_ON."""
    from whatifs import storysound as SS
    from whatifs.comicfilm import FPS
    out = np.zeros(n); runs = _room_runs(rows, sp)
    for a, b, w in runs:
        i, j = int(a / FPS * SS._SR), min(n, int(b / FPS * SS._SR)); x = SS.room(w, j - i, rng) if j - i > 100 else None
        if x is not None: k = min(len(x) // 2, int(0.03 * SS._SR)); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); out[i:j] += x * ROOM_G
    factor = _room_factor(rows, sp, n, clock, at, still)
    if factor is not None: out *= factor
    return out
def rooms(rows, sp, n, rng, clock=None, at=(), still=None):
    """The places as one hears them, each from just before its first shot (ROOM_LEAD_S) to the next place, crossing over; a card between two shots keeps the room it stands in; a place without a recording of its own gets the nearest true one, or quiet air (_recorded); one that stays silent is named in SILENT_PLACES. Bird rooms lie BIRD_DB lower under a voice or a close picture and a stopped world's room falls to STILL_G for its run (see _room_factor)."""
    from whatifs import storysound as SS
    from whatifs.comicfilm import FPS
    if not _new(): SILENT_PLACES.clear(); return _rooms_before(rows, sp, n, rng, clock=clock, at=at, still=still)
    out = np.zeros(n); runs = _room_runs(rows, sp); SILENT_PLACES.clear(); sets = {}; ahead, over = ROOM_LEAD_S, ROOM_CROSS_S
    for r in rows: sets.setdefault(_room(r), r.get("set"))
    for k, (a, b, w) in enumerate(runs):
        name, less, wall = _recorded(w, sets.get(w))
        if not name: SILENT_PLACES.add(w); continue
        i, j = int(max(0.0, a / FPS - (ahead if k else 0)) * SS._SR), min(n, int((b / FPS + (over - ahead if k < len(runs) - 1 else 0)) * SS._SR)); x = SS.room(name, j - i, rng) if j - i > 100 else None
        if x is None: continue
        x = np.array(x, np.float64); x = _through_a_wall(x, SS._SR) if wall else x; e = lambda first: min(len(x) // 2, int((0.03 if first else over) * SS._SR)); p, q = e(not k), e(k == len(runs) - 1)
        x[:p] *= np.sin(np.linspace(0, np.pi / 2, p)); x[-q:] *= np.cos(np.linspace(0, np.pi / 2, q)); out[i:j] += x * ROOM_G * 10 ** (-less / 20)
    factor = _room_factor(rows, sp, n, clock, at, still)
    if factor is not None: out *= factor
    return out

def bed(script, clock, total, fid, path, rate, music, plain=(), apart=False):
    """The bed of a stage film, written at `rate`: music(n) = n samples of its music. `plain` = the numbers of the moments that stay plain (the film is mixed twice and heard blind). apart = only rooms, weather and music go into the bed; what is done (deeds, blows, what grows before them) waits in LAST["blows"] for lift(). Returns [[seconds, name]] of the sounds laid; LAST["plan"] is the one list planned before mixing and LAST["notes"] one short note per mend."""
    import soundfile as sf
    from whatifs import comicshots as CS, storysound as SS
    from whatifs.comicfilm import FPS, SOUND_PEAK
    LAST.update(notes=[], plan=[], laid=[], left_out=[], blows=[], hush=None, quiet_before=[])
    n = max(2, int(total * SS._SR)); rows = script["rows"]; sp = CS.spans(rows, clock, FPS); rng = SS._rng(fid, "stage")
    marks = _power_orders(script, clock) if _mark_on() else []
    pz = power_sound(SS._SR) if marks else None
    from whatifs import score as SC
    hand_slap = _hand_slap(script) and 0 not in plain      # a plain mix leaves that moment (and its slap) out whole; counted on 23 films, 27 Dec 2026: no slap is laid on every film's first frame, only this hand-typed one keeps it
    every = moments(script); deep_all = deep_index(every, _lines_of(script))
    at, deep_at = [], -1
    for i, m in enumerate(every):
        if i in plain: continue
        h = lands(m, clock)
        if h is None: continue
        if i == deep_all: deep_at = len(at)
        at.append((h, m))
    short = total < SHORT_S or str(script.get("kind") or "").strip().lower() == "short"
    still_info = _still_runs(rows, sp, at)
    room_wave = rooms(rows, sp, n, rng, clock, at, still_info)
    scored = SC.on(script, total)
    if scored:      # a long film: scored music part by part in place of the one mood (whatifs/score.py); the rooms stay under it; the score itself keeps a stopped world's music rules
        y, music_laid = SC.wave(script, clock, total, fid); y = np.asarray(y, dtype=np.float64)[:n]; y = np.pad(y, (0, max(0, n - len(y)))); laid = list(music_laid)
    else:
        y = np.asarray(music(n), np.float64)[:n]; y = np.pad(y, (0, n - len(y))); laid = []
        mgain = _still_music_gain(n, still_info)
        if mgain is not None: y = y * mgain
    from whatifs import eyemend as EYE
    y = EYE.music_bed(script, clock, y, fid, SS._SR)      # a scene whose mood a stranger named wrong
    deeds = []      # the one list, before anything is laid: opening, deeds and moments, then rooms and builds
    for ri, (r, (a, b)) in enumerate(zip(rows, sp)):
        raw = str(r.get("sound") or "").strip(); name = _eff_name(raw); x = SS._rec(name) if name else None
        if x is None: continue
        t = round((a / FPS + (CS.hit_at(r, (b - a) / FPS) or 0.0)) * FPS) / FPS
        deeds.append({"t": t, "name": name, "raw": raw, "actual": name, "pitch": 0, "whence": "deed", "kept": True, "rescued": False, "x": x, "gain": SOUND_PEAK, "put_t": t, "row": ri, "still": isinstance(r, dict) and r.get("still_world") is True})
    hits = []
    for k, (h, m) in enumerate(at):
        raw = str(m.get("hit_sound") or "").strip(); name = _eff_name(raw)
        if name and SS._rec(name) is not None: hits.append({"t": h, "name": name, "raw": raw, "actual": name, "pitch": 0, "whence": "moment", "at": k, "line": m.get("line"), "kept": True, "gain": SS.HIT_PEAK if re.search(BLOWS, name) else SS.HIT_PEAK * 10 ** (-TOUCH_DB / 20)})
    opening = {"t": 0.0, "name": OPENING, "actual": OPENING, "pitch": 0, "whence": "opening", "kept": True, "gain": SS.HIT_PEAK} if hand_slap else None
    left_out = []
    for d in deeds:
        if d["still"] and not is_hand(d["actual"]):
            d["kept"] = False; left_out.append([round(d["t"], 2), d["name"]])
    left_out.sort()
    for run in still_info:
        if run["next"] is not None:
            for d in deeds:
                if d["row"] == run["next"] and d["kept"]: d["t"] = run["ret"]; d["put_t"] = run["ret"]; d["pulled"] = True      # the next row's own sound is pulled forward to just after the hit, though its shot starts later
    notes = []
    if pz is None:
        for mk in marks:
            if 0 <= mk["t"] < total: notes.append(f"power mark missing: the power sound is not there at {mk['t']:g}s")
    if left_out:
        msg = "still world: " + ", ".join(f"{n} at {t:g}s" for t, n in left_out) + " left out: only what the moving person does makes a sound"
        notes.append(msg)
        try:
            from whatifs.core import log; log(msg, "WARN")
        except Exception: pass
    at_adj = list(at); claimed = set()
    for d in sorted(deeds, key=lambda e: e["t"]):
        if not d["kept"] or _repeat(d["name"]): continue
        if opening is not None and abs(d["t"] - opening["t"]) <= SAME_S + 1e-9 and _same_sound(d["name"], opening["name"]): continue      # the opening already is this deed's sound; the dedup below notes the one mend
        best = None
        for k, (h, m) in enumerate(at):
            if k in claimed or not _same_sound(d["name"], _eff_name(m.get("hit_sound"))): continue
            a, b = hush_window(h, m, k == deep_at, short)
            deep_in = k == deep_at and a - 1e-9 <= d["t"] <= b + 1e-9
            if deep_in or -1e-9 <= h - d["t"] <= HUSH_BLOW_S + 1e-9:
                key = (0 if deep_in else 1, h - d["t"])
                if best is None or key < best[0]: best = (key, k, h)
        if best is None: continue
        _key, k, h = best; claimed.add(k); d["rescued"] = True; d["kept"] = False; d["mend"] = k; at_adj[k] = (d["t"], at[k][1])      # the deed is the blow: it is laid ONCE at the deed's time by blow() after the hush, at the moment's force; the deed's own copy is not laid and its hush and build move to it, never swallowed
        for e in hits:
            if e["at"] == k: e["t"] = d["t"]; e["mend"] = d["t"]
        notes.append(f"sound once: {d['name']} at {d['t']:g}s is the blow at {h:g}s: hush ends at {d['t']:g}s, laid once")
    kept = []; noted = set()
    for e in ([opening] if opening else []) + sorted(deeds, key=lambda e: e["t"]) + sorted(hits, key=lambda e: e["t"]):
        if not e["kept"]: continue
        rep = _repeat(e["name"])
        if rep == "knock" and sum(1 for q in kept if _repeat(q["name"]) == "knock" and abs(e["t"] - q["t"]) <= SAME_S + 1e-9) >= 4:
            e["kept"] = False
            if "knock" not in noted: noted.add("knock"); notes.append(f"sound once: {e['name']} at {e['t']:g}s is past four knocks: not laid")
            continue
        if rep: kept.append(e); continue
        blocker = next((q for q in kept if abs(e["t"] - q["t"]) <= SAME_S + 1e-9 and _same_sound(e["name"], q["name"])), None)
        if blocker is None: kept.append(e)
        elif e["whence"] == "moment" and blocker["whence"] == "deed" and not _repeat(blocker["name"]):
            if e.get("mend") is not None:
                blocker["kept"] = False; kept.remove(blocker); kept.append(e)
                if id(blocker) not in noted: noted.add(id(blocker)); notes.append(f"sound once: {blocker['name']} at {blocker['t']:g}s is {e['name']} at {e['t']:g}s: laid once at {e['t']:g}s")
            else:
                orig = e["t"]; blocker["kept"] = False; blocker["mend"] = e["at"]; kept.remove(blocker); e["t"] = blocker["t"]; e["mend"] = blocker["t"]; at_adj[e["at"]] = (blocker["t"], at[e["at"]][1]); kept.append(e)      # caught by the 1.2 s rule on either side: the hit keeps its force, laid once at the deed's time by blow(); the deed's copy is not laid
                if id(blocker) not in noted: noted.add(id(blocker)); notes.append(f"sound once: {e['name']} at {orig:g}s is {blocker['name']} at {blocker['t']:g}s: laid once at {blocker['t']:g}s")
        elif id(blocker) not in noted:
            e["kept"] = False; noted.add(id(blocker)); notes.append(f"sound once: {e['name']} at {e['t']:g}s is {blocker['name']} at {blocker['t']:g}s: laid once at {blocker['t']:g}s")      # opening first, then a deed at its seen contact, else a moment's hit: the one laid sound; one note no matter how many copies the cluster held
        else: e["kept"] = False
    hist, pitch_turn, sister_turn, knock_last = {}, {}, {}, {}
    for e in sorted([e for e in deeds + hits if e["kept"]], key=lambda e: e["t"]):
        name = e["actual"]
        if "step" in name or name in ("slippers", "small_feet", "run_off", "boots_heavy", "shoes_scuff"): continue      # steps are excepted (the opening slap is not in this list either)
        if "knock" in name and name in knock_last and e["t"] - knock_last[name] <= SAME_S + 1e-9:
            knock_last[name] = e["t"]; continue      # four knocks close together are one knocking, counted once
        if "knock" in name: knock_last[name] = e["t"]
        recent = [t for t in hist.get(name, []) if e["t"] - t <= SAME_REC_S + 1e-9]
        if len(recent) >= 3 and e["whence"] != "moment" and not re.search(STRUCK_HARD, name):      # a big moment's blow, and a slap that is seen, are never left out: they are varied
            e["kept"] = False; hist[name] = recent; notes.append(f"same sound: {name} at {e['t']:g}s is the fourth in {SAME_REC_S:g}s: not laid")
            continue
        if len(recent) >= 2:
            sisters = _sisters_of(name)
            if sisters:
                idx = sister_turn.get(name, 0); sister_turn[name] = idx + 1; sister = sisters[idx % len(sisters)]; x = SS._rec(sister)
                if x is not None: e["actual"] = sister; e["x"] = x; e["pitch"] = 0
            else:
                turn = pitch_turn.get(name, 0); pitch_turn[name] = turn + 1; e["pitch"] = -2.0 if turn % 2 == 0 else 2.0
                if e["whence"] == "deed": e["x"] = _pitch_array(e["x"], e["pitch"])
        hist[name] = recent + [e["t"]]
    deep_entry = next((e for e in hits if e["kept"] and e["at"] == deep_at), None)
    if deep_entry is not None:
        earlier = ([opening] if opening is not None and opening["kept"] else []) + [e for e in deeds if e["kept"]] + [e for e in hits if e["kept"] and e["at"] != deep_at]
        if any(e["t"] < deep_entry["t"] - 1e-9 and e.get("actual") == deep_entry.get("actual") for e in earlier):
            deep_entry["pitch"] = DEEP_PITCH      # never the same recording played the same way as an earlier blow when the name is the same
        deep_entry["deep"] = True; deep_entry["gain"] = deep_entry["gain"] * 10 ** (DEEP_BLOW_DB / 20)
    if apart and deep_entry is not None:
        a, b = hush_window(*at_adj[deep_at], True, short)
        for d in deeds:
            if d["kept"] and a - 1e-6 <= d["t"] < b - 1e-6 and not in_bed(d["name"]): d["kept"] = False; notes.append(f"deep hush: {d['name']} at {d['t']:g}s falls into the silence before the greatest blow: not laid")
    delayed = {}
    if marks:
        for mk in marks:
            li, mt, lo = mk["line"], mk["t"], mk["t0"] - 0.5
            for d in deeds:
                if d["kept"] and 0 <= d.get("row", -1) < len(rows) and rows[d["row"]].get("line") == li and lo <= d["t"] < mt:
                    d["t"] = d["put_t"] = mt
            for e in hits:
                if e["kept"] and e.get("line") == li and lo <= e["t"] < mt:
                    e["t"] = mt
                    if e.get("at") is not None: delayed[e["at"]] = mt
    last = ""
    for d in deeds:
        if not d["kept"]: continue
        g = 10 ** (rng.uniform(-STEP_DB, STEP_DB) / 20) if d["name"] == last else 1.0; d["gain"] = SOUND_PEAK * g * 10 ** (float(rows[d["row"]].get("sound_db") or 0) / 20); d["put_t"] = max(0.0, d["t"] + (rng.uniform(-STEP_S, STEP_S) if d["name"] == last else 0.0)) if not d.get("pulled") else d["put_t"]; last = d["name"]
    plan = ([{"t": opening["t"], "name": opening["actual"], "whence": "opening", "gain": opening["gain"]}] if opening is not None and opening["kept"] else []) + [{"t": d["t"], "name": d["actual"], "whence": "deed", "gain": d["gain"]} for d in deeds if d["kept"]] + [{"t": e["t"], "name": e["actual"], "whence": "moment", "gain": e["gain"]} for e in hits if e["kept"]] + [{"t": round(a / FPS, 3), "name": w, "whence": "room", "gain": ROOM_G} for a, _b, w in _room_runs(rows, sp)]
    for h, m in at_adj:
        for b in m.get("build") or []:
            try: a, e2 = h + float(b.get("from") or 0), h + float(b.get("to") or 0)
            except (TypeError, ValueError, AttributeError): continue
            if SS._rec(_eff_name(str(b.get("sound") or ""))) is None or int((e2 - a) * SS._SR) < SS._SR // 10 or a < 0: continue
            plan.append({"t": round(a, 3), "name": _eff_name(str(b.get("sound") or "")), "whence": "effect", "gain": BUILD_PEAK})
    if pz is not None: plan += [{"t": round(mk["t"], 3), "name": POWER_MARK, "whence": "power_mark", "gain": SOUND_PEAK * 10 ** (-POWER_MARK_DB / 20.0)} for mk in marks if 0 <= mk["t"] < total]
    plan.sort(key=lambda e: e["t"]); LAST.update(notes=notes, plan=plan, laid=[], left_out=left_out)
    if opening is not None and opening["kept"]: laid.append([0.0, OPENING])
    for d in deeds:
        if d["kept"]: laid.append([round(d["t"], 2), d["actual"]])
    for e in hits:
        if e["kept"]: laid.append([round(e["t"], 2), e["actual"]])
    if pz is not None:
        for mk in marks:
            if 0 <= mk["t"] < total: laid.append([round(mk["t"], 2), POWER_MARK])
    if scored and deep_at >= 0:      # RULES 39: the piece breaks out on the blow as it is struck; the list above may have moved it onto a deed's own sound
        t = next((e["t"] for e in hits if e["kept"] and e.get("at") == deep_at), at_adj[deep_at][0])
        if abs(t - at[deep_at][0]) > 0.02:
            y = np.asarray(SC.wave(script, clock, total, fid, blow=(t, *hush_window(t, at_adj[deep_at][1], True, short)))[0], dtype=np.float64)[:n]
            y = EYE.music_bed(script, clock, np.pad(y, (0, max(0, n - len(y)))), fid, SS._SR)
    for d in deeds:
        if d["kept"] and not d["rescued"] and (not apart or in_bed(d["name"])): SS._put(y, d["put_t"], d["x"], d["gain"])
    room_gain = hush(at_adj, n, deep_at, short, room=True)
    if still_info:
        for run in still_info:
            i0, i1 = int(round(run["start"] * SS._SR)), min(n, int(round(run["ret"] * SS._SR)))
            if i1 > i0: room_gain[i0:i1] = 1.0      # rooms() already laid the stopped world's own level there; no hush, breath or place change brings it back before the return
    y = y * hush(at_adj, n, deep_at, short) + room_wave * room_gain      # the room's own sound stays ROOM_UP_DB up from the hush
    if pz is not None and not apart:
        z = pz; pk = float(np.max(np.abs(z)))
        for mk in marks:
            if 0 <= mk["t"] < total: SS._put(y, mk["t"], z / pk * SOUND_PEAK * 10 ** (-POWER_MARK_DB / 20.0))
    if opening is not None and opening["kept"] and not apart: _opening(y)
    hit_by_at = {e["at"]: e for e in hits if e["kept"]}
    if apart:
        for e in ([opening] if opening is not None and opening["kept"] else []) + hits + [d for d in deeds if not in_bed(d["name"])]:
            if not e["kept"]: continue
            deed = e["whence"] == "deed"; under = (LIFT_STILL_DB if e["still"] else LIFT_ROW_DB) if deed else 0.0 if e.get("deep") else LIFT_OTHER_DB + (0.0 if re.search(BLOWS, e["actual"]) else TOUCH_DB)
            LAST["blows"].append({"t": e["put_t"] if deed else e["t"], "name": e["actual"], "deep": bool(e.get("deep")), "pitch": e.get("pitch", 0), "under": under, "gain": e["gain"] / SOUND_PEAK if deed else 1.0, "x": e["x"] if deed else None, "build": False})
        for h, m in at_adj:
            for b in m.get("build") or []:
                t = h + float(b.get("from") or 0); end_t = max(h, h + float(b.get("to") or 0)); z = np.zeros(int(max(0.0, end_t - t) * SS._SR) + 1); build(z, h - t, {"build": [b]})
                if t >= 0 and z.any(): LAST["blows"].append({"t": t, "name": _eff_name(str(b.get("sound") or "")), "deep": False, "pitch": 0, "under": LIFT_ROW_DB, "gain": 1.0, "x": z, "build": True})
        if pz is not None:
            for mk in marks:
                if 0 <= mk["t"] < total:
                    LAST["blows"].append({"t": mk["t"], "name": POWER_MARK, "deep": False, "pitch": 0, "under": 0.0, "gain": 1.0, "x": None, "build": False, "mark": True, "word": mk["word"]})
        LAST["hush"] = (at_adj, deep_at, short); at_adj = []      # nothing of it is laid below
    for k, (h, m) in enumerate(at_adj):
        ht = delayed.get(k, h)
        build(y, ht, m)
        if k in hit_by_at: e = hit_by_at[k]; blow(y, ht, m, deep=bool(e.get("deep")), pitch=e.get("pitch", 0), name=e["actual"])
    if deep_entry is not None and deep_entry["kept"] and not apart:
        peak = float(np.max(np.abs(y))) if len(y) else 0.0
        if peak > 0.999: y = y * (0.999 / peak)      # the greatest blow is over the others, but the finished file does not clip
    if rate != SS._SR: y = np.interp(np.linspace(0, n - 1, int(n * rate / SS._SR)), np.arange(n), y)
    sf.write(path, y.astype(np.float32), rate); out = sorted(laid, key=lambda x: x[0]); LAST.update(notes=notes, plan=plan, laid=out, left_out=left_out); return out
