"""The beat sheet: a Short's plan is made to the numbers of the top Shorts, a miss is mended for free or put on record, never a hold. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
from whatifs.core import S, log

# THE NUMBERS (22 Dec 2026, the desk's beat sheet and its ruling: six English hits of the niche watched shot by shot). MEND = the plan is made to it, for free where
# it is free; AIM = told and recorded. None of them holds a Short: the film judge's own gates (filmjudge.GATES) and the short gate hold as they did.
TABLE = {
    "first_picture": {"n": 1, "kind": "MEND", "moment": "happening", "small": "under a quarter"},                                       # the danger or wonder in plain sight, not small (the look FIRST_LOOK)
    "first_words": {"n": 2, "kind": "MEND", "voice_s": 0.3, "tol_s": 0.1},                                                              # AIM inside it: the first sentence ends by the cell SHORT_HOOK_BY_S (the one place of that number)
    "first_change": {"n": 3, "kind": "MEND", "first_s": 2.0, "by_s": 3.0, "changes": (1, 2)},
    "pictures": {"n": 4, "kind": "MEND", "by_s": 9.0, "shots": 5, "different": 3, "aim_different": 5},                                  # AIM inside it: 5 different, each a clip
    "pace": {"n": 5, "kind": "MEND", "median_s": (1.4, 1.75), "longest_s": 5.0, "third_per_10s": 4.5, "near_s": 1.6},
    "light": {"n": 6, "kind": "AIM", "luma": 80},                                                                                       # the band that never carries words (shortseat.light_of), not their whole frame
    "first_caption": {"n": 7, "kind": "MEND", "at_s": 0.0},
    "words": {"n": 8, "kind": "AIM", "wps": (2.8, 3.1), "retake": (2.7, 3.15)},
    "last_shot": {"n": 9, "kind": "MEND", "last_s": (1.2, 3.8)},                                                                        # AIM inside it: the last frame is the first (the loop)
}
LAST_SCENE_S = 0.8               # loop_start: the least the last scene keeps before the loop
STEP_TOP, STEP_LOW, STEP_OVER, STEP = 1.75, 1.3, 2.2, 0.05      # paced: the lengths a scene's views are tried at - from the top of the row's band down, then the longer ones


def on(fmt):
    """Is a Short of this form made to the beat sheet - the cell SHORT_BEAT_ON, and a form with a pace of its own (form D)?"""
    from whatifs import formats as FMT
    return S("SHORT_BEAT_ON", bool) and bool(FMT.pace(fmt))


# ------------------------------------------------------------------ the rows
def _row(key, is_, miss=(), aims=(), measured=True):
    """One row of the sheet: {n, row, kind, state: pass | miss | not measured, is: what was measured, miss: [what is off], aims: [the aims inside it that were missed]}."""
    return {"n": TABLE[key]["n"], "row": key, "kind": TABLE[key]["kind"], "state": "not measured" if not measured else "miss" if miss else "pass", "is": is_, "miss": list(miss), "aims": list(aims)}


def numbers(pl, fmt):
    """The numbers of a picture plan the rows ask for: shortab.pace_report's own (one arithmetic for the short gate and this sheet) with, beside them, the
    changes by second 3 and the shots begun by second 9 - how many, of how many different pictures, how many of them a clip."""
    from whatifs import shortab as AB
    r = AB.pace_report(pl, fmt); shots = [s for s in (pl or {}).get("shots") or [] if isinstance(s, dict)]; by, t = TABLE["first_change"]["by_s"], TABLE["pictures"]["by_s"]
    begun = [s for s in shots if s.get("src") != "loop" and float(s["start"]) < t - 1e-6]
    return dict(r, changes=sum(1 for s in shots[1:] if float(s["start"]) <= by + 1e-6), begun=len(begun), different=len({s.get("of") if s.get("src") == "same" else s.get("i") for s in begun}),
                moving=sum(1 for s in begun if s.get("type") == "kling"))


def plan_rows(pl, tl, fmt):
    """The rows a PLAN can answer, before any picture is paid: 3, 4, 5 and 9 from its shots; with the real voice timeline also 2 and 8. Pure."""
    n = numbers(pl, fmt); T = TABLE; out = []
    if tl is not None: out.append(voice_row(tl))
    c = T["first_change"]; lo, hi = c["changes"]; miss = []
    if n["first_s"] > c["first_s"] + 1e-6: miss.append(f"the first change comes at {n['first_s']:g} s (by {c['first_s']:g} s)")
    if not lo <= n["changes"] <= hi: miss.append(f"{n['changes']} changes by {c['by_s']:g} s ({lo} or {hi})")
    out.append(_row("first_change", f"first change {n['first_s']:g} s; {n['changes']} by {c['by_s']:g} s", miss))
    c = T["pictures"]; miss, aims = [], []
    if n["begun"] < c["shots"]: miss.append(f"{n['begun']} shots begun by {c['by_s']:g} s (at least {c['shots']})")
    if n["different"] < c["different"]: miss.append(f"{n['different']} different pictures by {c['by_s']:g} s (at least {c['different']})")
    if n["different"] < c["aim_different"]: aims.append(f"{n['different']} different pictures by {c['by_s']:g} s (the aim is {c['aim_different']})")
    if n["moving"] < n["begun"]: aims.append(f"{n['begun'] - n['moving']} of the {n['begun']} shots begun by {c['by_s']:g} s does not move by itself (a still under a camera move)")
    out.append(_row("pictures", f"{n['begun']} shots, {n['different']} different, {n['moving']} clips by {c['by_s']:g} s", miss, aims))
    c = T["pace"]; lo, hi = c["median_s"]; least = min(n["thirds"] or [0.0]); miss = []
    if not lo <= n["median_s"] <= hi: miss.append(f"the median shot is {n['median_s']:g} s ({lo:g} to {hi:g} s)")
    if n["longest_s"] > c["longest_s"]: miss.append(f"one shot stays {n['longest_s']:g} s (at most {c['longest_s']:g} s)")
    if least < c["third_per_10s"]: miss.append(f"a third changes {least:g} times in 10 s (at least {c['third_per_10s']:g})")
    out.append(_row("pace", f"median {n['median_s']:g} s, longest {n['longest_s']:g} s, changes per 10 s a third {' / '.join(f'{x:g}' for x in n['thirds'])}", miss))
    if tl is not None: out.append(words_row(tl))
    c = T["last_shot"]; lo, hi = c["last_s"]
    out.append(_row("last_shot", f"last shot {n['last_s']:g} s", [] if lo - 1e-6 <= n["last_s"] <= hi + 1e-6 else [f"the last shot is {n['last_s']:g} s ({lo:g} to {hi:g} s)"]))
    return out


def loop_start(scene, loop_at, total):
    """Row 9 on the plan: where the loop starts - earlier than planned (`loop_at`) where it would be shorter than the row's least and the last scene (from second `scene`)
    keeps LAST_SCENE_S; a loop he set shorter himself (SHORT_LOOP_S) stays his, and a last scene too short for both stays as planned."""
    least = TABLE["last_shot"]["last_s"][0]; at = round(total - least, 2)
    return at if total - loop_at < least - 1e-6 <= S("SHORT_LOOP_S", float) and at - scene >= LAST_SCENE_S - 1e-6 else loop_at


def first_word(tl):
    """Second of the voice's first word on the real timeline (None: no times)."""
    try: u = ((tl or {}).get("units") or [])[0]; return float(((u.get("words") or [{}])[0]).get("s", u["start"]))
    except (IndexError, KeyError, TypeError, ValueError): return None


def wps(tl):
    """The words a second of the whole Short, as the film judge counts them (all its words over its whole length); None without a timeline."""
    try: w = sum(len(str(u.get("text") or "").split()) for u in tl["units"]); d = float(tl["duration"]); return round(w / d, 2) if w and d > 0 else None
    except (KeyError, TypeError, ValueError): return None


def voice_row(tl):
    """Row 2 on the real voice: its first word by voice_s (the tool's own tolerance: the word times come from a listener), and the AIM: the first sentence ends by SHORT_HOOK_BY_S."""
    c = TABLE["first_words"]; at = first_word(tl); by = S("SHORT_HOOK_BY_S", float)
    if at is None: return _row("first_words", "no word times on the voice timeline", measured=False)
    end = round(float(tl["units"][0]["end"]), 2)
    return _row("first_words", f"voice starts {at:g} s, first sentence ends {end:g} s", [] if at <= c["voice_s"] + c["tol_s"] + 1e-6 else [f"the voice starts at {at:g} s (by {c['voice_s']:g} s)"],
                [] if end <= by + 1e-6 else [f"the first sentence ends at {end:g} s (the aim is {by:g} s)"])


def words_row(tl):
    """Row 8 on the real voice: the words a second of the whole Short."""
    lo, hi = TABLE["words"]["wps"]; w = wps(tl)
    if w is None: return _row("words", "no words on the voice timeline", measured=False)
    return _row("words", f"{w:g} words a second", [] if lo - 1e-6 <= w <= hi + 1e-6 else [f"{w:g} words a second ({lo:g} to {hi:g})"])


# ------------------------------------------------------------------ rows 3, 4 and 5 on the plan (shortab.paced asks here): nothing is bought, a scene is only cut into other views of the same picture
def paced(shots, fmt, total):
    """The views of a Short at the sheet's pace: every step from STEP_TOP down to STEP_LOW, then the longer ones to STEP_OVER, is tried, and the plan kept is
    - first one with nothing the short gate would hold (shortab.pace_report: so no plan is held that was not before), then the one missing the fewest rows of the
    sheet, then the one whose median shot is nearest near_s. (The longer steps are needed: scenes of 1.8 to 2.3 s cut at 1.75 s give shots of about 1.1 s.)"""
    from whatifs import shortab as AB
    n, m = int(round((STEP_TOP - STEP_LOW) / STEP)), int(round((STEP_OVER - STEP_TOP) / STEP)); near = TABLE["pace"]["near_s"]; best = None
    for st in [round(STEP_TOP - STEP * k, 2) for k in range(n + 1)] + [round(STEP_TOP + STEP * k, 2) for k in range(1, m + 1)]:
        v = AB.views(shots, step=st); pl = {"shots": v, "seconds": total}; r = AB.pace_report(pl, fmt)
        key = (bool(r["problems"]), not r["in_pace"], sum(1 for x in plan_rows(pl, None, fmt) if x["state"] == "miss"), round(abs(r["median_s"] - near), 2))
        if best is None or key < best[0]: best = (key, v)
    return best[1]


# ------------------------------------------------------------------ row 8 at the voice step: the retake that exists (the take with its own gaps, its speech from the voice cache, Rs 0)
def retake(vo, again, band_s, ep):
    """ONE more take where the words a second are over the row's `retake` band: `again()` = the same speech with its own longer gaps. It stands only when it is nearer
    the row's band and inside the format's seconds (band_s: never a Short the gate would hold for its length); under the band nothing free makes a take faster, and
    that is on record. Returns (the take that stands, what the record says: {} = inside the band)."""
    import json
    def read(x):
        with open(x.timeline_path, encoding="utf-8") as f: return wps(json.load(f))
    (lo, hi), (a, b) = TABLE["words"]["retake"], TABLE["words"]["wps"]; w = read(vo)
    if w is None or lo <= w <= hi: return vo, {}
    if w < lo: return vo, {"voice": f"{w:g} words a second is slow (under {lo:g}): nothing free makes a take faster"}
    v2 = again(); w2 = read(v2); off = lambda x: max(0.0, a - x, x - b)
    ok = w2 is not None and band_s[0] <= float(v2.duration) <= band_s[1] and off(w2) < off(w)
    log(f"Short {ep}: {w:g} words a second is over {hi:g} - spoken again with its own gaps (Rs 0): {w2 or 0:g} in {float(v2.duration):.1f} s, " + ("kept" if ok else "no better, the first take stands"), "INFO", ep)
    return (v2, {"voice": f"retake with its own gaps: {w:g} to {w2:g} words a second"}) if ok else (vo, {"voice": f"{w:g} words a second; the retake with its own gaps was no better ({w2 or 0:g} in {float(v2.duration):.1f} s)"})


# ------------------------------------------------------------------ row 2 at the voice step (shorts2.voice asks here): the silence before the first word, cut by code
def head(v, floor_s):
    """THE VOICE'S SILENT HEAD, shorter (Rs 0): the voice job leaves 0.35 s of silence before its first line; it is cut so that the first word is heard at
    shortseat.LEAD_S, and every time of the timeline moves with it. Only silence goes: never past the start of the first line's own sound, and never when it would take
    the Short under its format's floor (a hold it did not have). Returns v ({wav, timeline, seconds}), what was done or why not added to v["beat"]."""
    from whatifs.org import shortseat as SEAT
    tl = v["timeline"]; at = first_word(tl)
    if at is None: return v
    cut = round(min(at - SEAT.LEAD_S, float(tl["units"][0]["start"])), 3)
    if cut < 0.01: return v
    if float(v["seconds"]) - cut < floor_s: return dict(v, beat={**(v.get("beat") or {}), "head": f"the voice starts at {at:g} s and its silent head was kept: without it the Short is under the {floor_s:g} s of its format"})
    import soundfile as sf
    a, sr = sf.read(v["wav"], dtype="int16"); sf.write(v["wav"], a[int(round(cut * sr)):], sr, subtype="PCM_16")
    def t(x): return round(float(x) - cut, 3)
    units = [dict(u, start=t(u["start"]), end=t(u["end"]), words=[dict(w, s=max(0.0, t(w["s"])), e=max(0.0, t(w["e"]))) for w in u.get("words") or []]) for u in tl["units"]]
    d = round(float(v["seconds"]) - cut, 3)
    return dict(v, timeline=dict(tl, units=units, duration=d), seconds=d, beat={**(v.get("beat") or {}), "head_cut_s": cut})


# ------------------------------------------------------------------ row 7 on the caption file
def caption_row(path):
    """Row 7: when the first caption of the burned-in caption file (shortab.ass) comes on screen."""
    try:
        with open(path, encoding="utf-8") as f: at = min(sum(float(x) * k for x, k in zip(l.split(",")[1].split(":"), (3600, 60, 1))) for l in f if l.startswith("Dialogue:") and ",Cap," in l)
    except (OSError, ValueError, IndexError): return _row("first_caption", "no caption was read on the caption file", measured=False)
    want = TABLE["first_caption"]["at_s"]; return _row("first_caption", f"first caption at {at:.2f} s", [] if at <= want + 0.005 else [f"the first caption comes at {at:.2f} s (on the first frame)"])
