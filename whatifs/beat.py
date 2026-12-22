"""The beat sheet: a Short's plan is made to the numbers of the top Shorts, a miss is mended for free or put on record, never a hold. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import re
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
    return dict(r, changes=sum(1 for s in shots[1:] if float(s["start"]) <= by + 1e-6), begun=len(begun), different=len({AB.shows(shots, s) for s in begun}),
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
def _first_cut(shots, step):
    """shortab.views at `step` with the FIRST scene cut by itself, so that its picture does not stay past the row's first change (one more view of it, Rs 0); None where `step`
    alone does that already. The other scenes keep `step`: only their numbers move up by the views the first scene gained."""
    from whatifs import shortab as AB
    first = TABLE["first_change"]["first_s"]; L = float(shots[0]["end"]) - float(shots[0]["start"]); a = AB.views(shots[:1], step=step)
    if float(a[0]["end"]) - float(a[0]["start"]) <= first + 1e-6 or shots[0].get("src") == "loop": return None
    a = AB.views(shots[:1], step=min(first, L / 2)); n = len(a)
    return a + [dict(s, i=s["i"] + n, **({"of": s["of"] + n} if s.get("part") else {})) for s in AB.views(shots[1:], step=step)]


def paced(shots, fmt, total):
    """The views of a Short at the sheet's pace: every step from STEP_TOP down to STEP_LOW, then the longer ones to STEP_OVER, is tried, and the plan kept is
    - first one with nothing the short gate would hold (shortab.pace_report: so no plan is held that was not before), then the one missing the fewest rows of the
    sheet, then the one whose median shot is nearest near_s. (The longer steps are needed: scenes of 1.8 to 2.3 s cut at 1.75 s give shots of about 1.1 s.)"""
    from whatifs import shortab as AB
    n, m = int(round((STEP_TOP - STEP_LOW) / STEP)), int(round((STEP_OVER - STEP_TOP) / STEP)); near = TABLE["pace"]["near_s"]; best = None
    for st in [round(STEP_TOP - STEP * k, 2) for k in range(n + 1)] + [round(STEP_TOP + STEP * k, 2) for k in range(1, m + 1)]:
        for v in (AB.views(shots, step=st), _first_cut(shots, st)):
            if v is None: continue
            pl = {"shots": v, "seconds": total}; r = AB.pace_report(pl, fmt)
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


# ------------------------------------------------------------------ rows 1 and 6 at the picture step (shorts2.make asks here, for picture 1 alone, before any clip is paid)
FIRST_LOOK = ('You are shown the FIRST picture of a short vertical video, as a stranger sees it on a phone for a third of a second, without sound. The video\'s premise: "{premise}". '
              '1. seen - in at most 8 words: the largest thing in the picture and what it is doing. 2. moment - choose one: "happening" (the premise\'s danger or wonder itself is in plain sight), '
              '"before" (only the place or a person, nothing unusual to see yet), "after" (only its result), "absent". 3. size - how much of the picture\'s height the danger or wonder fills: '
              '"under a quarter", "a quarter to a half", "over a half". Return ONLY JSON: {{"seen": "", "moment": "", "size": ""}}')      # the ruling's words (R4), exact: forced choices, and CODE decides (judged). Its proof: firstproof - until a pass stands, a no makes picture 1 again and never stops a Short
LOOK_SYSTEM = "You look at the first picture of a short vertical video before its moving clip is bought. Judge only what you see."
FIRST_MOMENTS, FIRST_SIZES = ("happening", "before", "after", "absent"), ("under a quarter", "a quarter to a half", "over a half")
FIRST_SHOW = " The danger or wonder itself is happening here, in plain sight, over half of the height."      # at the END of the words picture 1 is made again with when none were written anew. Short: with FIRST_LIGHT behind it, it is whole inside the room every shot has at its maker (22 Dec 2026)
WRITER, WRITE_MOST = "first_picture", 300      # the role of the one small call that writes picture 1's words anew (models.ROUTES: the class of the Short's other small rewrite, hooks), and its longest answer in tokens
FIRST_PARTS = ("event", "body", "face", "camera")      # the four parts of picture 1's new words, in the order the image maker reads them
FIRST_WRITE = ('You write what the FIRST picture of a short vertical video shows, for an image maker. A stranger looked at the picture that was made and did not see the video\'s danger or wonder '
               'happening, large and in plain sight. Write it anew so that the EVENT ITSELF is under way at its strongest moment, right at him. Four parts, each a few plain words that can be drawn in ONE picture: '
               '1. event - what the danger or wonder is doing to the man right now, both of them large (at most 14 words). 2. body - what his body does in it: arms, legs, weight (at most 8 words). '
               '3. face - his eyes and mouth: afraid or struggling, never calm (at most 5 words). 4. camera - from where we see it, close (at most 7 words). '
               'Positive words only: name what to draw. Never a bone, a wound or blood. His looks and his clothes are told elsewhere: leave them out. '
               'Return ONLY JSON: {"event": "", "body": "", "face": "", "camera": ""}')
NEVER_DRAWN = re.compile(r"\b(blood\w*|bleed\w*|bones?|skulls?|skeletons?|wound\w*|injur\w*|gore|gory|corpses?)\b", re.I)
CALM_FACE = re.compile(r"\b(calm\w*|smil\w*|relax\w*|serene\w*|peaceful\w*|neutral|composed|happy|bored|confident\w*)\b", re.I)
FIRST_LOOKS = 4      # the most looks at picture 1 a Short pays for: as made, after each of two tries, and once more when the all-stills look made it again (shorts2._picture_door counts them)


def judged(r):
    """CODE's verdict on one answer of FIRST_LOOK: {ok, seen, moment, size} - ok = happening, and not under a quarter of the height; None = an answer that cannot be read."""
    if not isinstance(r, dict): return None
    mo, sz = (" ".join(str(r.get(k) or "").lower().split()) for k in ("moment", "size"))
    if mo not in FIRST_MOMENTS or (sz not in FIRST_SIZES and mo != "absent"): return None
    return {"ok": mo == TABLE["first_picture"]["moment"] and sz != TABLE["first_picture"]["small"], "seen": " ".join(str(r.get("seen") or "").split())[:80], "moment": mo, "size": sz}


def look(img, premise, ep, roles=None):
    """ONE look of the vision model at picture 1 (FIRST_LOOK), marked and timed as the picture eye's (shorts2.PICTURE_MEND, PICTURE_LOOK_S; the proof's run marks its own). judged()'s
    verdict, or None when it could not look, did not answer in time or cannot be read: the row is then not measured, and nothing is made again or held for it. roles = the models
    asked in order: none given = ask_vision's own, and once the look is proven (firstproof) the proven model alone - its no can hold a Short, another model's never."""
    import base64, threading
    from whatifs import firstproof as FP, shorts2 as SH
    from whatifs.core import COST_MARK, cost_mark, scrub
    from whatifs.models import ask_vision
    left = SH.time_left_min(); roles = roles or (FP.ROLES if FP.proven()[0] else None); mark = getattr(COST_MARK, "name", "") or SH.PICTURE_MEND
    if left is not None and left < SH.PICTURE_EYE_LEFT_MIN: return None
    got = {}
    def ask():
        try:
            with open(img, "rb") as f: raw = f.read()
            mime = "image/jpeg" if raw[:3] == b"\xff\xd8\xff" else "image/webp" if raw[8:12] == b"WEBP" else "image/png"
            with cost_mark(mark):
                got["r"] = ask_vision(LOOK_SYSTEM, FIRST_LOOK.format(premise=" ".join(str(premise or "").split()).replace('"', "'")), [(mime, base64.b64encode(raw).decode())], episode=ep,
                                      **({"roles": roles} if roles else {}))
        except Exception as e: got["e"] = e
    t = threading.Thread(target=ask, name=f"first-look-{ep}", daemon=True); t.start(); t.join(SH.PICTURE_LOOK_S)
    r = judged(got.get("r"))
    if r is None: log(f"Short {ep}: its first picture was not judged as a stranger sees it ({scrub(got['e'])[:100] if 'e' in got else 'no answer that can be read'}) - kept as made, the row is not measured", "WARN", ep)
    return r


def new_words(premise, say, was, r, shot, tail, ep):
    """PICTURE 1'S WORDS WRITTEN ANEW after a no of the look (what the desk did by hand on 22 Dec 2026): one small call told the premise, the first sentence, the words the
    picture was made with and what the look saw (r). They are whole inside the room the shot has at its maker with `tail` behind it (looks.room): the camera gives way as
    a whole, and words that are still too long, miss a part, show a wound or a calm face are not used. "" = none: the caller goes today's way (FIRST_SHOW)."""
    from whatifs import looks as LK, models as M, packaging as PK
    from whatifs.core import scrub
    if not S("SHORT_FIRST_WORDS_ON", bool): return ""
    most = LK.room(dict(shot, picture="the man"), tail); said = why = ""
    try:
        out = M.ask(WRITER, FIRST_WRITE, f'PREMISE: "{premise}"\nTHE NARRATOR\'S FIRST SENTENCE, SPOKEN OVER IT: "{say}"\nTHE WORDS THE PICTURE WAS MADE WITH: "{was}"\n'
                    f'WHAT THE STRANGER SAW: "{r["seen"]}" - the danger or wonder is "{r["moment"]}", its size in the picture: "{r["size"] or "none"}"\nROOM: all four parts together at most {most} characters.',
                    episode=ep, fake_key="short_first_words", max_tokens=WRITE_MOST, temperature=0.9)
        parts = [LK.plain(out.get(k)).strip(" .,;:") if isinstance(out, dict) else "" for k in FIRST_PARTS]
        said = ", ".join(parts); said = said if len(said) <= most else ", ".join(parts[:3])
        why = ("a part of them is missing" if not all(parts) else "his face is calm in them" if CALM_FACE.search(parts[1] + " " + parts[2]) else "they show what is never drawn" if NEVER_DRAWN.search(said) or PK.ad_risk(said)
               else f"{len(said)} characters, room for {most}" if len(said) > most else "")
    except Exception as e: why = scrub(e)[:100] or "no answer"
    if why: log(f"Short {ep}: its first picture's words were not written anew ({why}) - it is made again with its own words", "WARN", ep); return ""
    said = said[0].upper() + said[1:]; log(f"Short {ep}: its first picture's words written anew - before: '{was}' - now: '{said}'", "INFO", ep); return said


def first_picture(pl, sc, s, img, words, ep, w, h, still, first, used):
    """ROWS 1 AND 6, before picture 1's clip is bought: a stranger's look at it (look) and its light. A calm place, a result, a small danger = made again, inside the tries
    that exist (PICTURE_FIX_TRIES less `used`, the picture eye's own re-makes of it), with its words written anew (new_words; without them FIRST_SHOW behind the old); a picture under the sheet's light plus the clip's own loss (FIRST_MARGIN) = made again
    ONCE in clear light, unless it was already. A new picture takes the place of the old only when the picture eye passes it, its light is over the floor and it
    is the better one; else the picture that was there is put back. New words that stand are the shot's own from then on (s["picture"]: its clip and every later look are asked
    with them; the caller takes its new buyer). NOTHING HERE STOPS A SHORT: the record says how many re-makes of picture 1 were `used`, and make() decides (shorts2._first_held). `words` = what the
    picture was made with. The answer goes on pl["beat"]. Returns (pictures bought, the light of the picture that stands, the words it was made with)."""
    import shutil
    from whatifs import looks as LK, shorts2 as SH
    from whatifs.core import cost_mark, scrub
    from whatifs.org import shortseat as SEAT
    aim = TABLE["light"]["luma"] + SEAT.FIRST_MARGIN; premise = pl.get("premise") or (sc or {}).get("title") or ""; tries = max(0, SH.PICTURE_FIX_TRIES - int(used)); pic, say = SH._scene_words(sc, s)
    def worth(r, f): return ((r["ok"], r["moment"] == "happening", FIRST_SIZES.index(r["size"]) if r["size"] in FIRST_SIZES else -1) if r else ()) + (min(float(f["luma"]), aim),)
    new = ""; told = (pic, r := look(img, premise, ep)); n = kept = 0; dim = float(first["luma"]) < aim and not first.get("remade"); was = img + ".was"
    for k in range(tries):
        no = r is not None and not r["ok"]
        if not no and not (dim and not k): break
        left = SH.time_left_min()
        if left is not None and left < SH.PICTURE_EYE_LEFT_MIN: break
        light = SH.FIRST_LIGHT if float(first["luma"]) < aim or SH.FIRST_LIGHT in words else ""; tail = {} if light else SH._f1l(); r2 = None      # the clear light is asked for ONCE: both sentences together were cut at the maker's limit and took half of the picture's own words
        with cost_mark(SH.PICTURE_MEND): new = new or (new_words(premise, say, *told, s, light or tail.get("tail", ""), ep) if no and hasattr(still, "anew") else "")      # words no look has answered yet are tried once more, not paid again
        buy, shows = (still.anew(new), new) if new else (still, pic); shutil.copyfile(img, was)
        said = LK.words(dict(s, picture=new)) + light if new else words + (FIRST_SHOW if no and FIRST_SHOW not in words else "") + (light if SH.FIRST_LIGHT not in words else "")
        try:
            with cost_mark(SH.PICTURE_MEND): buy(said, img, ep, seed=f"{ep}|0|beat{k + 1}", w=w, h=h, **tail)
            n += 1; f = SH._first_light(img); floor = SH.first_floor(f)
            if f["luma"] < floor: f = SH._lift_first(img, floor, f, ep)
            good = f["ok"] and f["luma"] >= floor and f["contrast"] >= f["contrast_min"] + SEAT.FIRST_MARGIN
            if good:
                with cost_mark(SH.PICTURE_MEND): e = SH._picture_eye(img, say, shows, ep)
                good = isinstance(e, dict) and e["ok"]
            r2 = look(img, premise, ep) if good and r is not None else None
            good = good and (r is None or r2 is not None) and worth(r2, f) > worth(r, first)
        except Exception as x:
            good = False; log(f"Short {ep}: its first picture could not be made again ({scrub(x)[:100]}) - the one it has stands", "WARN", ep)
        if new and r2: told, new = (new, r2), ""      # the look has answered these words: the next ones are written from them
        if good: r, first, words, kept, still, pic = r2, dict(f, **({"remade": True} if SH.FIRST_LIGHT in said else {})), said, kept + 1, buy, shows
        else: shutil.copyfile(was, img)
    anew = pic != SH._scene_words(sc, s)[0]
    if anew: s["picture"] = pic
    pl.setdefault("beat", {})["first_picture"] = dict(r or {}, tries=n, new=bool(kept), used=int(used) + n, **({"words": pic} if anew else {}))
    log(f"Short {ep}: its first picture as a stranger sees it - " + (f"'{r['seen']}', {r['moment']}, {r['size']} of the height" if r else "not measured") + f", mean grey {float(first['luma']):g}"
        + (f"; made again {n} time(s), " + ("the better one stands" if kept else "none better: the first one stands") if n else ""), "INFO", ep)
    return n, first, words


def picture_row(pl):
    """Row 1 of a made Short: what the look at its first picture said (first_picture, on the plan)."""
    r = ((pl or {}).get("beat") or {}).get("first_picture") or {}
    if "ok" not in r: return _row("first_picture", "nobody looked at the first picture as a stranger", measured=False)
    return _row("first_picture", f"{r['moment']}, {r['size'] or 'no'} of the height" + (f"; made again {r['tries']} time(s)" if r.get("tries") else ""),
                [] if r["ok"] else [f"the first picture shows '{r['seen']}' ({r['moment']}, {r['size'] or 'no'} of the height), not the danger or wonder large and in plain sight"])


# ------------------------------------------------------------------ row 7 on the caption file
def caption_row(path):
    """Row 7: when the first caption of the burned-in caption file (shortab.ass) comes on screen."""
    try:
        with open(path, encoding="utf-8") as f: at = min(sum(float(x) * k for x, k in zip(l.split(",")[1].split(":"), (3600, 60, 1))) for l in f if l.startswith("Dialogue:") and ",Cap," in l)
    except (OSError, ValueError, IndexError): return _row("first_caption", "no caption was read on the caption file", measured=False)
    want = TABLE["first_caption"]["at_s"]; return _row("first_caption", f"first caption at {at:.2f} s", [] if at <= want + 0.005 else [f"the first caption comes at {at:.2f} s (on the first frame)"])


# ------------------------------------------------------------------ the finished file: one row a Short on the record, one line on his card. NO HOLD: nothing here is a check of a gate, and nothing here raises
STAGE, SHEET, RECORD = "beat", "beat_sheet", "RECORD"      # tab Feature_Ledger: a stage of its own, and a status that is no PASS and no FAIL - a missed row is not a failed check
CUT_NEAR_S = 0.2      # a planned change is on the file when the file has a cut within this of it (shortab.scenes_report's own test)


def on_file(pl, cuts):
    """(the plan as the finished file shows it, [the seconds of its changes that are not there]): a planned change with no cut of the file near it is no change to a
    viewer, so its shot is joined to the one before. The times that count stay the plan's: never a second set of limits for the file (the ruling)."""
    out, gone = [], []
    for k, s in enumerate(pl["shots"]):
        if k and not any(abs(float(c) - float(s["start"])) <= CUT_NEAR_S for c in cuts): out[-1] = dict(out[-1], end=s["end"]); gone.append(float(s["start"]))
        else: out.append(dict(s))
    return dict(pl, shots=out), gone


def file_rows(made, pl, tl, fmt, gate_rows=()):
    """THE NINE ROWS of a finished Short, in order: 1 from the look at its first picture and the file gate's own answer on the first three seconds; 2 and 8 from the real
    voice; 3, 4, 5 and 9 from the plan's changes that are on the file; 6 from the file's first frame; 7 from its caption file. What cannot be read is 'not measured'."""
    from whatifs import shortab as AB, shorts2 as SH
    from whatifs.org import shortseat as SEAT
    one = picture_row(pl); mv = next((str(r.get("status")) for r in gate_rows or () if r.get("feature") == "short_open_move"), "")
    if mv == "FAIL": one = _row("first_picture", one["is"], one["miss"] + ["the first three seconds stand still (short_open_move)"])
    out = [one, voice_row(tl), words_row(tl), caption_row((made.get("parts") or {}).get("ass") or "")]
    try: cuts = AB.cuts_of(made["path"], float(made["seconds"]))
    except Exception as e: cuts = []; log(f"the changes of a finished Short could not be read: {str(e)[:100]}", "WARN")
    if cuts:
        seen, gone = on_file(pl, cuts)
        for r in plan_rows(seen, None, fmt): out.append(dict(r, **({"is": r["is"] + f" ({len(gone)} planned change(s) not seen on the file: " + ", ".join(f"{x:g}" for x in gone[:6]) + " s)"} if gone else {})))
    else: out += [_row(k, "the changes of the finished file could not be read", measured=False) for k in ("first_change", "pictures", "pace", "last_shot")]
    if made.get("loop_diff") is not None and float(made["loop_diff"]) > SH.LOOP_MAX and cuts: out[-1]["aims"].append(f"the last frame is not the first (they differ by {float(made['loop_diff']):.3f}, at most {SH.LOOP_MAX})")
    c = TABLE["light"]["luma"]
    try: y = float(SEAT.light_of(made["path"])["luma"]); out.append(_row("light", f"first frame at mean grey {y:g}", [] if y >= c else [f"the first frame is at mean grey {y:g} (at least {c})"]))
    except Exception: out.append(_row("light", "the first frame could not be read", measured=False))
    return sorted(out, key=lambda r: r["n"])


def line(rows):
    """His card's one line: how many rows the Short passes, the aims it missed, the rows nobody could measure - never a pass (the ruling, R3) - and the honest end: none of these
    numbers was ever measured on the top Shorts' own files with these tools (R6)."""
    aims = sum(len(r["aims"]) + (r["kind"] == "AIM" and r["state"] == "miss") for r in rows)
    return f"Beat sheet: {sum(r['state'] == 'pass' for r in rows)} of {len(TABLE)}, {aims} aims missed, {sum(r['state'] == 'not measured' for r in rows)} not measured - not proven on their file."


def record(ep, made, v, pl, fmt, gate=None):
    """ONE row a Short on Feature_Ledger: the file it measured, each row's number and state, what was mended on the way - so what the hits have in common can be read later.
    Never raises, never holds. Returns the card's line ("" when nothing could be written)."""
    import json
    from whatifs import release as REL
    from whatifs.core import iso, scrub, store
    try:
        rows = file_rows(made, pl, v.get("timeline"), fmt, (gate or {}).get("rows") or ()); said = line(rows); fp = (pl.get("beat") or {}).get("first_picture") or {}
        mended = dict(v.get("beat") or {}, **({"first_picture": fp["tries"]} if fp.get("tries") else {}))
        store().append("Feature_Ledger", [{"ts": iso(), "episode_id": ep, "stage": STAGE, "feature": SHEET, "status": RECORD,
                                           "evidence": json.dumps({"line": said, "file": REL.sha(made["path"]), "rows": rows, "mended": mended}, ensure_ascii=True, separators=(",", ":")),
                                           "promise": "the beat sheet: a record, never a hold"}])
        off = "; ".join(m for r in rows for m in r["miss"] + r["aims"])
        log(f"Short {ep}: {said}" + (f" Off: {off}." if off else ""), "INFO", ep); return said
    except Exception as e:
        log(f"Short {ep}: its beat sheet was not written ({scrub(e)[:120]}) - the Short goes on", "WARN", ep); return ""


def card(ep):
    """The line on his card, read from the Short's newest row on the record ("" without one: the card is as it was)."""
    import json
    from whatifs.core import store
    try: return next((str(json.loads(r["evidence"])["line"]) for r in reversed(store().rows("Feature_Ledger")) if r.get("episode_id") == ep and r.get("stage") == STAGE and r.get("feature") == SHEET), "")
    except Exception: return ""
