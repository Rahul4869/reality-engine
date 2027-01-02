"""THE STRANGER MENDS (cell STRANGER_MENDS_ON): the finished long film is watched once in motion and with sound before anything is public, one mend round follows, and the better of the two films is kept. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, os, re, shutil
from whatifs import direction as DIR
from whatifs.core import S, iso, log, now_utc, scrub, store

FIRST = "eyefirst"                  # the first film's bytes, kept until the two are compared (tab Stories, kind setmade)
KEPT = ("film.mp4", "comic.json", "script.json")
NEAR_S, MOVE_S = 1.0, 4.0           # an effect this near the named second is the one meant; a sound at the wrong moment is looked for so far
SOUNDS = (("glass_break", r"glass|shatter"), ("splash", r"splash|water"), ("door_slam", r"door|slam"), ("wood_crack", r"wood|crack|snap"), ("metal_clang", r"metal|clang"),
          ("thunder", r"thunder"), ("gong", r"gong"), ("explosion_far", r"explo"), ("knock", r"knock"), ("slap", r"slap"), ("thud", r""))      # sounds we own; a blow with no better word is a thud
MOODS = (("MYSTERY", r"danger|tense|tension|scar|fear|suspense|dark|threat|menac|ominous|uneasy"), ("EPIC", r"epic|big|chase|battle|urgent|action|drum|grand"),
         ("TENDER", r"sad|soft|warm|tender|gentle|calm|quiet|piano"), ("PLAYFUL", r"happy|light|fun|playful|cheer|bright|joy"))
STAGE_WHY = {"looks cheap": "empty", "wrong face or gesture": "face missing", "cannot tell what happens": "cannot read it"}      # the viewer's stage mends; any other picture fault is drawn again from a plainer paper


def on(): return S("STRANGER_MENDS_ON", bool)


GRAVE_DAYS = 3      # K46: a grave fault is made again twice; at the third try the film goes on without that view
GRAVE_REST_H = 2.0  # so long it rests before it is made again (job 118; it was 20)


def grave(faults):
    """The faults a viewer would laugh at, be disgusted by or be lost over (comiccheck.GRAVE_WRONG). All others, and every opinion, are small: noted for the lessons, the film goes out."""
    from whatifs import comiccheck as CC
    return [m for m in faults or [] if m.get("wrong") in CC.GRAVE_WRONG]


# JOB K17 B: his NO on a flowing film names seconds; the scenes there, at most AGAIN_MOST, worst first, are told again (flowplan.again) and the better film stays.
AGAIN_MOST = 4
MENDED = 0.5      # so many films are reckoned to be mended after the viewer's look and looked at once more (until three have ended)
NO_SECOND, LEAVES, UNFIT = "he says no", "he leaves here", "does not fit together"


def lay_aside(p):
    """What the mend of the viewer's NO may cost a flowing film, laid aside on its paper in the film's own money before its first optional extra is bought (comicfilm.make). No stop is raised."""
    if not on() or (p.get("eye") or {}).get("done"): return
    from whatifs import comiccheck as CC, comicfilm as CF, oldnew as ON, paintalive as PA, paintfilm as PF, paintplan as PP
    p["aside"] = round(PF._ask_most(PP.SHOTS_STEP, ()) + PA.looks_inr(1, True) + ON.inr(AGAIN_MOST) + CC.viewer_inr(float(p.get("seconds") or CF.ORDER_S[1])), 2)      # the scenes told again, the look at their new clips, old beside new, the second look


def aside_inr(p):
    """What of it an optional extra still has to leave free; 0 where nothing is laid aside or no mend can come any more."""
    e = p.get("eye") or {}; a = float(p.get("aside") or 0)
    if not a or not on() or e.get("done"): return 0.0
    if not e.get("state"): return a
    from whatifs import comiccheck as CC, comicfilm as CF
    return min(a, CC.viewer_inr(float(p.get("seconds") or CF.ORDER_S[1])))      # the mend is being made: what was laid aside buys its clips now, the second look stays


def _flows(script): return isinstance((script or {}).get("painted"), dict) and isinstance(script["painted"].get("flow"), dict)


def _faults(a, flows):
    """What one mend round takes up, worst first: on a flowing film the second he leaves for good, then the second that decides his NO, then the moments at which he would leave."""
    from whatifs import comiccheck as CC
    got = [m for m in a.get("moments") or [] if m.get("wrong") not in CC.VOICE_NOTED]      # a bad voice is noted, no mend reaches it (voice_note)
    if flows and (thing := DIR.viewer_no(a)) and a.get("thing_at") is not None:
        got.insert(0, {"second": float(a["thing_at"]), "kind": "picture", "wrong": NO_SECOND, "instead": thing[:80]})
    if flows and a.get("gone") is not None: got.insert(0, {"second": float(a["gone"]), "kind": "picture", "wrong": LEAVES, "instead": ""})
    if flows: got += [{"second": float(m["second"]), "kind": "picture", "wrong": UNFIT, "instead": m["what"]} for m in a.get("unfit") or []]      # 2 Jan 2027: what contradicts itself: that picture goes, a near one of the same people comes (facts.near_in), free
    return sorted(got, key=lambda m: not grave([m]))      # a grave fault is taken up first


def _beside(p, script, v, wd, faults):
    """The same round also takes up what a real hit of the film's own kind shows (besidehit.look, once a film): where ours holds less. Not on a later day of a grave fault: those rounds are of that fault alone."""
    from whatifs import besidehit as BH
    e = p["eye"]
    if e.get("grave_days"): return faults
    if not BH.done(p): BH.look(p, script, v, wd, room=lambda need, what: _room(p, v["seconds"], need, what))
    return BH.with_others(faults, e.get("beside") or [])


def usual_inr(p, sec):
    """What the step adds to the walk of a film's cost: the second look and, on a painted film, the shots asked again. The first look is the door's look, counted there already."""
    if not on() or (p.get("eye") or {}).get("done"): return 0.0
    from whatifs import comiccheck as CC, comicfilm as CF, paintfilm as PF, paintplan as PP, scenedirector as SD
    from whatifs import paintalive as PA
    if PA.own_only() and CF._painted_counting(p):      # the few scenes he named are told anew in ONE question, by the scene director, and our own code moves them again: nothing is bought; and not every film is mended
        return MENDED * (CC.watch_inr(sec, usual=True) + SD.part_inr(SD.role() == SD.STRONG, AGAIN_MOST))
    return CC.watch_inr(sec, usual=True) + (PF.shot_parts() * PF.ask_usual(PP.SHOTS_STEP) - SD.usual_more_inr() if CF._painted_counting(p) else 0.0)      # the painter is asked for every part again (a scene director's dearer mend is asked for at its own call: scenedirector)


# ------------------------------------------------------------------ the sound mends, read by comicfilm.bed and comicfilm.sound
def _mends(script, *what): return [m for m in (script or {}).get("eye_sound") or [] if m.get("wrong") in what]


def hear(script, rows):
    """What a look named as a fault of the SOUND (comiccheck, "of": "sound") goes to the sound mend, never to new pictures (mend 7). True = there is something new to mix."""
    from whatifs import comiccheck as CC
    had = list(script.get("eye_sound") or []); new = []
    for m in rows:
        if not isinstance(m, dict) or not isinstance(m.get("at", m.get("second")), (int, float)): continue
        t, why = float(m.get("at", m.get("second"))), str(m.get("why") or ""); wrong = m.get("wrong") if m.get("wrong") in CC.SOUND_WRONG else CC.sound_word(why)
        if wrong in CC.VOICE_NOTED: continue      # no mix mends it: noted (voice_note)
        if any(x["wrong"] == wrong and abs(x["t"] - t) <= NEAR_S for x in had + new): continue      # named by two looks: mended once
        new.append({"t": t, "wrong": wrong, "instead": str(m.get("instead") or why.split(" should be ", 1)[-1] if " should be " in why or m.get("instead") else "")[:80]})
    if new: script["eye_sound"] = had + new
    return bool(new)


def voice_note(p, rows):
    """What a viewer says of the voice itself, which nobody speaks again once the pictures stand: on this film's paper and in the lesson book for the next, once a fault."""
    from whatifs import comiccheck as CC
    had = p.setdefault("voice_said", []); new = []
    for m in rows or []:
        t, why = float(m.get("second", m.get("at")) or 0), str(m.get("why") or ""); wrong = m.get("wrong") or CC.sound_word(why)
        if wrong in CC.VOICE_NOTED and not any(x["wrong"] == wrong and abs(x["t"] - t) <= MOVE_S for x in had + new): new.append({"t": round(t, 1), "wrong": wrong, "instead": scrub(str(m.get("instead") or why.split(" should be ", 1)[-1] if m.get("instead") or " should be " in why else ""))[:80]})
    if not had and not new: p.pop("voice_said"); return []
    had += new
    try:
        if new: store().append("Lessons", [{"ts": iso(), "lesson": f"misfit: the voice at {x['t']:g} s: {x['wrong']}" + (f", should be: {x['instead']}" if x["instead"] else ""), "evidence": str(p.get("id") or "")[:80], "applies_to": "sound"} for x in new])
    except Exception as x: log(f"comic film {p.get('id')}: the note on its voice was not written ({scrub(x)[:80]})", "WARN", p.get("id"))
    return new


STEP_LEAST, STEP_TIMES, STEP_S, BREAK_S = 0.05, 12.0, 0.005, 2.0      # a jump in the voice: so large, so many times the usual step round it, smoothed over so long, looked for so far from the named second


def voice_file(script, wd):
    """The voice as it is mixed: where a look heard it break off, its jumps near that second are smoothed in a copy. The voice itself, its words and their times stay."""
    path = os.path.join(wd, "voice.wav"); at = [float(m["t"]) for m in _mends(script, "voice breaks off")]
    if not at: return path
    try:
        import numpy as np, soundfile as sf
        x, rate = sf.read(path, dtype="float32"); y = x.astype(np.float64); n = max(2, int(STEP_S * rate)); done = 0
        for t in at:
            i, j = max(0, int((t - BREAK_S) * rate)), min(len(y), int((t + BREAK_S) * rate)); d = np.abs(np.diff(y[i:j], axis=0)); d = d if d.ndim == 1 else d.max(1)
            if len(d) < 4 * n: continue
            usual = np.convolve(d, np.ones(4 * n + 1) / (4 * n + 1), "same")
            for k in np.nonzero((d > STEP_LEAST) & (d > STEP_TIMES * np.maximum(usual - d / (4 * n + 1), 1e-9)))[0][:20]:
                a = i + int(k); m = min(n, len(y) - a - 1); step = y[a + 1] - y[a]; fall = np.linspace(1.0, 0.0, m); y[a + 1:a + 1 + m] -= fall * step if y.ndim == 1 else fall[:, None] * step; done += 1
        if not done: return path
        out = os.path.join(wd, "voice_smooth.wav"); sf.write(out, y.astype(np.float32), rate, subtype=sf.info(path).subtype); return out
    except Exception as x: log(f"its voice was not smoothed ({type(x).__name__}: {scrub(x)[:100]}): it is mixed as it is", "WARN"); return path


def effects(script, hits):
    """The effects [{"t", "name", "gain", ...}] as the stranger wants them heard: a blow almost without a sound louder, a missing one added from the sounds we own, a loud one softer, a late one moved."""
    out = [dict(h) for h in hits]
    for m in _mends(script, "silent blow", "too quiet", "too loud", "sound at the wrong moment", "wrong sound"):
        t, what = float(m["t"]), m["wrong"]; far = MOVE_S if what == "sound at the wrong moment" else NEAR_S
        near = min((e for e in out if abs(e["t"] - t) <= far), key=lambda e: abs(e["t"] - t), default=None)
        if what == "sound at the wrong moment":
            if near: near["t"] = t
        elif what == "too loud":
            if near: near["gain"] *= 0.5
        elif what == "wrong sound":      # the right one of our sounds in its place; where we own none, silence is better than the wrong one
            better = next((n for n, rx in SOUNDS if rx and re.search(rx, str(m.get("instead") or "").lower())), None)
            if near and better and better != near["name"]: near["name"] = better
            elif near: out.remove(near)
        elif near: near["gain"] *= 2.0
        elif what == "silent blow": out.append({"t": t, "name": next(n for n, rx in SOUNDS if re.search(rx, str(m.get("instead") or "").lower())), "gain": 1.0, "new": True})
    return out


def scene(script, clock, t, total):
    """(from, to) in seconds of the scene heard at t: the lines in a row at its place."""
    lines, ws = script.get("lines") or [], clock.get("words") or []
    starts = [float(ws[int(x["first"])]["t0"]) for x in clock.get("lines") or []][:len(lines)]
    if not starts: return 0.0, float(total)
    i = max((k for k, s in enumerate(starts) if s <= t), default=0); a = b = i
    while a > 0 and lines[a - 1].get("place") == lines[i].get("place"): a -= 1
    while b + 1 < len(starts) and lines[b + 1].get("place") == lines[i].get("place"): b += 1
    return (starts[a] if a else 0.0), (starts[b + 1] if b + 1 < len(starts) else float(total))


def music_bed(script, clock, y, fid, sr, heard=()):
    """The music under the film with the stranger's mends: that scene's mood changed (at the level it had), and where "too loud" names no effect (heard = their seconds) the music itself lower."""
    mends = _mends(script, "wrong mood", "too loud", "sounds made for children")
    if not mends: return y
    import numpy as np
    from whatifs import comicfilm as CF
    y = np.array(y, dtype=np.float64); n = len(y)
    for m in mends:
        t = float(m["t"])
        if m["wrong"] == "too loud":
            if not any(abs(h - t) <= NEAR_S for h in heard): y[max(0, int((t - 1) * sr)):int((t + 2) * sr)] *= 0.5
            continue
        a, b = scene(script, clock, t, n / sr); i, j = max(0, int(a * sr)), min(n, int(b * sr))
        if j - i < 2: continue
        said = str(m.get("instead") or "").lower(); mood = next((k for k, rx in MOODS if re.search(rx, said) and not (k == "PLAYFUL" and m["wrong"] == "sounds made for children")), "MYSTERY")
        from whatifs import score as SC
        new = np.array(CF.music(SC.plain_mood(script, mood), j - i, fid), dtype=np.float64)[:j - i]; new = np.pad(new, (0, j - i - len(new)))
        was, got = float(np.sqrt(np.mean(y[i:j] ** 2))), float(np.sqrt(np.mean(new ** 2)))
        if was > 1e-6 and got > 1e-6: new *= was / got
        fade = np.minimum(1.0, np.minimum(np.arange(j - i), np.arange(j - i)[::-1]) / (0.3 * sr))
        y[i:j] = y[i:j] * (1 - fade) + new * fade
    return y


def ducks(script, v):
    """{line: dB} more the bed lies under a line whose words were not understood."""
    from whatifs import voiceheard as VH
    out = {}
    for m in _mends(script, "words not understood", "voice breaks off"):
        t = float(m["t"])
        u = min(v.get("units") or [], key=lambda u: 0.0 if u["start"] <= t <= u["end"] else min(abs(u["start"] - t), abs(u["end"] - t)), default=None)
        if u: out[u["line"]] = VH.LISTEN_DOWN_DB
    return out


# ------------------------------------------------------------------ the step
def _say(p, words): log(f"comic film {p['id']}: the stranger's eye: {words}", "WARN", p["id"])


def _reserve(p, sec):
    """The check still to come, at its most: every look and ask of this step leaves it its room."""
    from whatifs import comicfilm as CF
    return 0.0 if p.get("verdict") else CF.look_inr(sec, own=True)


def _room(p, sec, need, what, look=False):
    """The money stop before a look or the mend's ask (comicfilm._pays). No room = False, nothing is cut for it, nothing is held.
    look = the ask is the door's own look, asked early: from here rest_inr keeps no second one for this cut of the film (for_door), so a usual film's money holds it."""
    from whatifs import comicfilm as CF
    e = p["eye"]; was = e.get("for_door")
    if look: e["for_door"] = CF._of(p)
    try:
        if CF._fits(p, need + _reserve(p, sec), "check"): CF._pays(p, what, need, "check"); return True
    except Exception as x: log(f"comic film {p['id']}: {what} has no money: {scrub(x)[:120]}", "INFO", p["id"])
    e["for_door"] = was
    return False


def _look(p, film, sec, which, painted=None):
    """The stranger's answer to these bytes, asked once: None = not asked or nothing usable. painted = is this film painted (its script's own record; None = as its prices reckon it)."""
    from whatifs import comiccheck as CC, comicfilm as CF, release as REL
    seen = p["eye"]["seen"]; asked = p["eye"].setdefault("asked", []); digest = REL.sha(film)
    if digest in seen: return seen[digest] or None
    if which in asked: return None      # a job was killed in it: that look is not bought again
    stranger = CC.stranger      # who is asked is known before any money is: no stranger, no booking
    if not _room(p, sec, CC.viewer_inr(sec), "the stranger's look", look=True):      # ONE viewer (V1): his question carries the direction
        if which == "second": seen[digest] = {}      # RULES 15: dropped for money, so these bytes are answered for: the one viewer does not buy it after all
        _say(p, "no room in the film's money: the film goes on as today" if which == "first" else "no room for it: the second look is dropped"); return None
    seen[digest] = {}; asked.append(which); CF._sent(p, f"eye-{which}")      # said before it is asked: a job killed in it never pays these bytes twice, nor does the door
    got = []
    def watch(small, prompt, seconds, ep=None):
        got.append(CC._watch(small, prompt, seconds, ep)); return got[-1]
    from whatifs import direction as DIR, tellkind as TK
    answer = stranger(film, p["id"], sec, watch=watch, hit=DIR.hit_name(False, str((p.get("plan") or {}).get("hit") or p.get("hit") or "")), **TK.asker(p), **({"again": named} if which == "second" and (named := [m for m in (p["eye"].get("first") or {}).get("moments") or [] if m.get("kind") == "picture"]) else {}))
    if not answer and (not got or got[0] is None):      # nothing answered, nothing paid: the door asks as today
        seen.pop(digest, None)
        if which == "first": p["eye"]["for_door"] = None
    elif answer:
        if grave(answer.get("moments")):      # one look alone never mends or holds (31 Dec 2026): that second is looked at once more, out of the film's own money
            was = CC.SURE_ROOM; CC.SURE_ROOM = lambda inr: CF._fits(p, inr + _reserve(p, sec), "check")
            try: answer = {**answer, "moments": CC.confirmed(film, answer["moments"], p["id"], None, CF._painted_counting(p) if painted is None else painted)}
            finally: CC.SURE_ROOM = was
        seen[digest] = answer
    CF._back_in(p)
    if not answer: _say(p, "no answer that can be read: the film goes on")
    return answer


def _score(a):
    """Fewer grave faults, then a later second of leaving, then a yes before a no, then fewer faults."""
    from whatifs import comiccheck as CC
    gone = a["gone"] if "gone" in a else min((x["second"] for x in a.get("leave") or []), default=None)
    return -len(grave(a.get("moments"))), (float("inf") if gone is None else float(gone)), a.get("viral") is True, -sum(m.get("wrong") not in CC.VOICE_NOTED for m in a.get("moments") or [])      # the voice is one and the same in both


def _keep_first(p, script, wd):
    from whatifs import comicfilm as CF, setfilm as SF
    note = SF._rows(p).get("film")
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)      # the paper as it stands now
    os.makedirs(os.path.join(wd, FIRST), exist_ok=True)      # a folder of its own: a next job fetches every kept step, and this one must not lie over the mended film
    for n in KEPT: shutil.copyfile(os.path.join(wd, n), os.path.join(wd, FIRST, n))
    SF._store(p, FIRST, wd, [os.path.join(FIRST, n) for n in KEPT], json.loads((note or {}).get("json") or "{}"))
    p["eye"]["state"] = "kept"; CF._keep(p)


def _made(wd):
    with open(os.path.join(wd, "comic.json"), encoding="utf-8") as f: rec = json.load(f)
    return {"path": os.path.join(wd, "film.mp4"), "missed": rec["missed"], "sounds": rec["sounds"], "heard": rec.get("heard", "")}


def _restore(p, script, wd):
    """The first film back from its kept bytes, with its paper."""
    from whatifs import comicfilm as CF, setfilm as SF
    note = SF._back(p, wd, FIRST)[FIRST]
    for n in KEPT: shutil.copyfile(os.path.join(wd, FIRST, n), os.path.join(wd, n))
    if os.path.exists(os.path.join(wd, BEFORE)):      # JOB 119 (6): the first film's voice with it
        shutil.copyfile(os.path.join(wd, BEFORE), os.path.join(wd, "voice.wav")); SF._store(p, "voice", wd, ["voice.wav", "voice.json"])
    with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: old = json.load(f)
    script.clear(); script.update(old)
    SF._store(p, "script", wd, ["script.json"]); SF._store(p, "film", wd, ["film.mp4", "comic.json"], note)
    p["filmed"] = int(p.get("rounds") or 0); CF._keep(p)
    return _made(wd)


def _pictures(p, script, v, wd, faults):
    """The picture faults to their mend: on a painted film new shots for the lines on screen, by paintplan with the stranger's words (no sheet is bought); on our stage the viewer's stage mend, else the shot drawn again from a plainer paper."""
    from whatifs import comiccheck as CC, comicfilm as CF, kit3d as KT, paintfilm as PF, paintplan as PP
    if PF.is_painted(script):
        times = PF.shot_times(script, v); shots = script["painted"].get("shots") or []; lines = []; chosen, taken, told = [], [], []
        from whatifs import filmfacts as FA
        if near := [m for m in faults if m.get("wrong") == UNFIT]:
            faults = [m for m in faults if m.get("wrong") != UNFIT]; ks = FA.near_in(p, script, [next((i for i, (a, b) in enumerate(times) if a <= m["second"] < b), len(times) - 1) for m in near]); p["eye"].update(state="asked", near=[m["second"] for m in near]); CF._keep(p)
            _say(p, f"{len(near)} things do not fit together; {len(ks)} scenes are shown near, with nothing bought"); CC.note_misfits(p["id"], [{"why": f"at {m['second']:g} s does not fit together: {m['instead']}", "at": m["second"]} for m in near])
            if not faults: return
        if faults and all(m.get("wrong") in CC.PETTY_WRONG for m in faults): p["eye"]["unmended"] = True; return      # K83: an opinion buys no new shot: the view beside it tells its words (free)
        faults = [m for m in faults if m.get("wrong") not in CC.PETTY_WRONG]
        for m in faults:
            k = next((i for i, (a, b) in enumerate(times) if a <= m["second"] < b), len(times) - 1)
            if _flows(script):      # a flowing film: at most AGAIN_MOST scenes, in the order of the faults
                if k not in chosen and len(chosen) >= AGAIN_MOST: continue
                chosen.append(k)
            taken.append(m); told.append(k); lines += PF._shot_line_idxs(shots[k] if 0 <= k < len(shots) else {}, k, len(script.get("lines") or []))
        faults = taken
        paint = {}      # a fault of the painting is painted again, then moved (mend 7)
        for m, k in zip(faults, told):
            if _flows(script) and m["wrong"] in CC.PAINTING_WRONG:
                paint[k] = m["instead"] or f"no {m['wrong']}"
                from whatifs import firsttry as FT
                place = (shots[k].get("layers") or [{}])[0].get("place")      # K83: counted with its painter, as a kind
                if sid := next((str(s.get("id")) for s in script["painted"].get("sheets") or [] if any(isinstance(f, dict) and f.get("name") == place for f in s.get("fields") or ())), ""): FT.sheet(p["id"], sid, [m["wrong"]], kinded_only=True)
        words = [f"at {m['second']:g} s the picture {m['wrong']}" + (f", show instead: {m['instead']}" if m["instead"] else "") + "." for m in faults]
        if _flows(script):      # the director knows its scenes by number, not by second; the NO's one thing is what is wrong, never what to show
            words = [f"scene {shots[k]['n']}: {m['wrong']}" + (f"{': ' if m['wrong'] == NO_SECOND else ', show instead: '}{m['instead'].rstrip('.')}" if m["instead"] else "") + "." for m, k in zip(faults, told)]
        parts = PF.shot_parts(len(script.get("lines") or []))      # the painter is asked for every part again: the earlier ones at usual, one at its most
        need = (0 if _flows(script) else (parts - 1) * PF.ask_usual(PP.SHOTS_STEP)) + PF._ask_most(PP.SHOTS_STEP, script["painted"].get("sheets") or ())      # a flowing film's scenes are told again in one call
        if not _room(p, v["seconds"], need, "the stranger's mend"): p["eye"]["unmended"] = True; _say(p, "no room to ask for new shots: the pictures stand"); return
        p["eye"]["state"] = "asked"; CF._sent(p, "eye-mend")
        PF.replan(p, script, sorted(set(lines)), words, v=v, wd=wd, keep=_reserve(p, v["seconds"]), only=set(chosen) if _flows(script) else None, paint=paint); CF._back_in(p)
    elif KT.is_kit(script):
        p["eye"]["state"] = "asked"; CF._keep(p)
        KT.mend(p, script, {"mend": [{"second": m["second"], "why": f"{m['wrong']}" + (f", show instead: {m['instead']}" if m["instead"] else "")} for m in faults if m.get("wrong") not in CC.PETTY_WRONG]}, wd)
    elif CF.staged(script):
        p["eye"]["state"] = "asked"; CF._keep(p)      # mended once, also when the drawing machines make this job wait
        for m in faults:
            i = CC._row_at(script["rows"], v["clock"], m["second"]); why = STAGE_WHY.get(m["wrong"])
            changed = CF._viewer_stage_mend(script, [{"rows": [i], "why": why}]) if why else []
            CF.mend(p, script, {"mend": CF._viewer_ev(script, changed) if changed else [{"scene": i, "row": i}]}, wd)


def _seen_of(script):
    """What of the paper a viewer sees or hears: not the clips and paintings that lie at home unused."""
    painted = script.get("painted")
    return {**script, "painted": {k: x for k, x in painted.items() if k not in ("alive", "told", "told_was", "fields", "sheets")}} if isinstance(painted, dict) else script


def _shot_at(script, v, t):
    from whatifs import paintfilm as PF
    times = PF.shot_times(script, v); return next((i for i, (a, b) in enumerate(times) if a <= t < b), len(times) - 1)


VOICE_WRONG = "voice of the wrong person"      # JOB 119 (6): comiccheck.SOUND_WRONG's word for a line spoken in another person's voice
VOICE_ASKED = ((r"\bgirl", "SHE"), (r"\bboy", "HE"), (r"\b(child|kid|younger|little|small)", "CHILD"), (r"\b(woman|lady|mother|mum|grandmother|female|she|her)\b", "WOMAN"), (r"\b(man|father|dad|grandfather|male|he|him)\b", "MAN"))      # what the stranger asks for -> the voice that answers it
VOICE_PACE = (0.8, 1.25)      # the new take is fitted into the old line's seconds, its pitch kept, only inside these paces: the clock and every picture stay where they are
BEFORE = "voice_before_eye.wav"


def _voice_for(instead, cast, who):
    """The voice the stranger's words ask for, one nobody else of the film speaks with; None = his words name none, or it is the one it had."""
    from whatifs import comicfilm as CF
    said = str(instead or "").lower(); want = next((v for rx, v in VOICE_ASKED if re.search(rx, said)), None)
    if not want: return None
    used = {v for w, v in cast.items() if w != who}
    if want != cast.get(who) and want not in used: return want
    return next((x for x in dict.fromkeys((*CF.VOICES, *CF.CAST_MORE, *CF.KINDS)) if CF.KINDS.get(x) == CF.KINDS.get(want) and x != cast.get(who) and x not in used), None)


def voice_again(p, script, v, wd, faults):
    """JOB 119 (6): the first line the stranger heard in the wrong voice is spoken ONCE more, alone, by the voice his words ask for (inside the film's own money, written down
    before the call), fitted into that line's own seconds of voice.wav: the clock and the pictures stay. True = the voice changed."""
    import numpy as np, soundfile as sf
    from whatifs import comicfilm as CF, governor as G, setfilm as SF, storyvoice as SV
    e = p.setdefault("eye", {}); m = next((x for x in faults if x.get("wrong") == VOICE_WRONG), None)
    if not m or e.get("voiced"): return False
    t = float(m["second"]); units = [u for u in v.get("units") or [] if str(u.get("who") or "").strip() and u.get("words")]
    u = next((u for u in units if u["start"] - 0.5 <= t <= u["end"] + 0.5), None)
    lines = script.get("lines") or []
    if u is None or not isinstance(u.get("line"), int) or not 0 <= u["line"] < len(lines): _say(p, f"no line is spoken at {t:g} s: the voice stays"); return False
    line = lines[u["line"]]; who = str(line.get("who") or "").strip(); people = (script.get("paper") or {}).get("people") or ()
    cast = CF._cast(lines, people); new = _voice_for(m.get("instead"), cast, who)
    if not new: _say(p, f"line {u['line']}: no other voice answers '{m.get('instead')}': the voice stays"); return False
    need = CF.letters_inr([line], people)
    if not CF._optional(p, "a line spoken again in the right voice", need, "check") or not G.extras_allowed(need, kind="film", ref=p.get("id"))[0]: return False
    e["voiced"] = True; CF._keep(p)      # before the call: a job killed in it never pays it twice
    got = SV.speak(CF._story([line], people, {**cast, who: new}), p["id"], os.path.join(wd, "voice_again"))
    x, r = sf.read(got["wav"], dtype="float32"); x = x if x.ndim == 1 else x.mean(1)
    said = [w for w in (got["timeline"]["units"] or [{}])[0].get("words") or [] if str(w.get("w") or "").strip()]
    if said: x = x[int(said[0]["s"] * r):int(said[-1]["e"] * r) + 1]
    y, rate = sf.read(os.path.join(wd, "voice.wav"), dtype="float32"); y = y if y.ndim == 1 else y.mean(1)
    if rate != r: _say(p, "the new take is of another sample rate: the voice stays"); return False
    a, b = int(round(u["start"] * r)), min(len(y), int(round(u["end"] * r))); room = b - a
    if room <= 0 or not len(x): return False
    pace = len(x) / room
    if pace > VOICE_PACE[1]: _say(p, f"line {u['line']} spoken again does not fit its seconds (pace {pace:.2f}): the voice stays"); return False
    if pace >= VOICE_PACE[0] and abs(pace - 1.0) > 0.01: x = SV._faster(x, pace, os.path.join(wd, "voice_again_fit"))      # a much shorter take is laid in whole, the rest of its seconds silent
    x = np.pad(x[:room], (0, max(0, room - len(x))))
    if not os.path.exists(os.path.join(wd, BEFORE)): shutil.copyfile(os.path.join(wd, "voice.wav"), os.path.join(wd, BEFORE))
    y = np.array(y, copy=True); y[a:b] = x; sf.write(os.path.join(wd, "voice.wav"), y, r)
    SF._store(p, "voice", wd, ["voice.wav", "voice.json"])
    _say(p, f"line {u['line']} was heard in the wrong voice: spoken again once by {new}")
    return True


def _mend(p, script, v, wd, faults):
    """One mend round, taken up where a killed job left it. Returns the mended film's made."""
    from whatifs import comicfilm as CF, paintfilm as PF, setfilm as SF
    heard = [{"t": m["second"], "wrong": m["wrong"], "instead": m["instead"]} for m in faults if m["kind"] == "sound"]
    if heard: script["eye_sound"] = heard
    seen = [m for m in faults if m["kind"] == "picture"]
    from whatifs import comiccheck as CC, oldnew as ON, paintalive as PA
    small = [(m, PA.on_screen(script, v, m["second"])) for m in seen if m["wrong"] in CC.PICTURE_WRONG and not grave([m])] if PF.is_painted(script) else []
    if seen and p["eye"]["state"] == "kept": _pictures(p, script, v, wd, seen)
    if PF.is_painted(script):
        PA.told_again(p, script, v, wd)      # a scene told again gets its clip
        for m, was in small:      # K46b: a picture fault is mended as surely as a sound one: where its view could not be made anew (no room, no answer, no clip), the view beside it tells it, which costs nothing
            if was and not ON.stood(script, _shot_at(script, v, m["second"])) and PA.on_screen(script, v, m["second"]) == was: PA.drop(script, v, [m["second"]])
    voiced = voice_again(p, script, v, wd, faults)      # JOB 119 (6): a line in the wrong voice is spoken again once
    with open(os.path.join(wd, FIRST, "script.json"), encoding="utf-8") as f: unchanged = _seen_of(json.load(f)) == _seen_of(script)
    if unchanged and not voiced and not (seen and CF.staged(script) and not PF.is_painted(script)): return None      # nothing to mend with: the first film stands (a stage shot is drawn again from an unchanged paper too)
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
    SF._store(p, "script", wd, ["script.json"])
    if PF.is_painted(script): PF.film(p, script, v, wd)      # only what is missing is drawn
    else: CF.scenes(p, script, v, wd)
    return _sounded(p, script, v, wd)


def _sounded(p, script, v, wd):
    """The drawn film sounded, recorded and kept."""
    from whatifs import comicfilm as CF, setfilm as SF
    made = CF.sound(p, script, v, wd, float(p.get("under") or 0))      # the clock and the voices stay
    with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(CF.record(p, script, v, made), f)
    p["filmed"] = int(p.get("rounds") or 0); CF._keep(p)
    SF._store(p, "film", wd, ["film.mp4", "comic.json"], {"missed": made["missed"], "heard": made.get("heard", ""), "of": CF._of(p), "viewer_done": bool(p.get("viewer_done"))})
    return made


def _done(p, script, v, faults):
    """What stays wrong goes to the lesson book as the viewer's lame stretches do. (The kept first film leaves the Drive with the film's other steps: setfilm.clean.)"""
    from whatifs import comiccheck as CC, comicfilm as CF, viewer as VW
    p["eye"]["done"] = True; CF._keep(p)
    try:
        rows = script.get("rows") or []
        left = [{"why": m["wrong"], "row": (i := CC._row_at(rows, v["clock"], m["second"])), "place": (rows[i] if i < len(rows) else {}).get("place")} for m in faults]
        if left: VW.note(p["id"], left); log(f"comic film {p['id']}: the stranger's eye: {len(left)} fault(s) stay, noted in the lesson book", "INFO", p["id"])
    except Exception as x: _say(p, f"its notes were not finished ({scrub(x)[:100]})")


def _tell(p, words, private=False):
    """His one line about a film with a grave fault."""
    from whatifs import notify as NT
    if p["eye"].get("told"): return
    p["eye"]["told"] = True; key = f"grave|{p['id']}"
    try:
        if private: NT.send("uploads_private", words, episode=p["id"], dedupe_key=key)
        else: NT.send("slot_skipped", words, episode=p["id"], dedupe_key=key)
    except Exception as x: _say(p, f"the line about its grave fault was not sent ({scrub(x)[:100]})")


def _private(p, why):
    """A film that keeps a grave fault stays private (comicfilm sends a "still" record so)."""
    p["still"], p["still_by"] = True, "grave"      # no moving clip opens it again (paintalive._open_again)
    _tell(p, f"The film '{p.get('title') or p['id']}' shows a grave fault ({why}) that could not be taken out. It goes up private and stays private.", private=True)


def _held(p, script, v, wd, made, left):
    """A fault the program saw is never posted (orders 766 and 768): with a grave one left the film waits and its view is made again the next day; on the third day it goes on without that view."""
    from whatifs import comicfilm as CF, release as REL
    bad = grave(left); e = p["eye"]
    if not bad or p.get("still"): _done(p, script, v, left); return made      # "still": it stays private already
    e["grave_days"] = n = int(e.get("grave_days") or 0) + 1
    if n < GRAVE_DAYS - 1:      # one more day of making it again: the same round, on what is still wrong
        e.pop("state", None); e.update(first={"moments": bad}, first_sha=REL.sha(os.path.join(wd, "film.mp4")), asked=["first"])
    else: e["drop"] = bad
    p["after"] = iso(now_utc() + dt.timedelta(hours=GRAVE_REST_H))
    _tell(p, f"The film '{p.get('title') or p['id']}' is not posted: it shows a grave fault ({bad[0]['wrong']}). It is made again in {GRAVE_REST_H:g} hours; after three tries it goes on without that view.")
    CF._keep(p); raise CF.Waits(f"a grave fault stays in it ({bad[0]['wrong']}), try {n} of {GRAVE_DAYS}: it goes on in {GRAVE_REST_H:g} hours")


def _go_without(p, script, v, wd, bad):
    """The third day: the view with the fault is not shown, the moving view beside it tells its words (paintalive.drop; in a 3D film the shot beside it: kit3d.drop). Where none can, the film stays private."""
    from whatifs import comicfilm as CF, kit3d as KT, paintalive as PA, paintfilm as PF, setfilm as SF
    made = None
    if KT.is_kit(script) and (was := p["eye"].get("dropped")):      # its shot is out of the paper since an earlier job, which waited for the machines; the old paper come back = they could not draw it
        if was == KT.mark_of(script): CF.scenes(p, script, v, wd); made = _sounded(p, script, v, wd); _done(p, script, v, bad); return made
    elif KT.is_kit(script) and KT.drop(p, script, v, [m["second"] for m in bad]):
        p["eye"]["dropped"] = KT.mark_of(script); CF._keep(p)
        with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
        SF._store(p, "script", wd, ["script.json"]); CF.scenes(p, script, v, wd); made = _sounded(p, script, v, wd); _done(p, script, v, bad); return made
    if PF.is_painted(script) and PA.drop(script, v, [m["second"] for m in bad]):
        with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
        SF._store(p, "script", wd, ["script.json"]); PF.film(p, script, v, wd); made = _sounded(p, script, v, wd)
    else: _private(p, bad[0]["wrong"])
    _done(p, script, v, bad)
    return made


def _step(p, script, v, wd):
    from whatifs import comicfilm as CF, paintfilm as PF, release as REL, shotjump as SJ
    film = os.path.join(wd, "film.mp4"); e = p.setdefault("eye", {"seen": {}})
    if e.get("drop"): return _go_without(p, script, v, wd, e["drop"])
    if "first" not in e:
        first = _look(p, film, v["seconds"], "first", PF.is_painted(script))
        if not first: _done(p, script, v, []); return None
        e["first"], e["first_sha"] = first, REL.sha(film); CF._keep(p)
    voice_note(p, e["first"].get("moments")); faults = SJ.named(p, _beside(p, script, v, wd, _faults(e["first"], _flows(script))))      # and the scenes whose colours left their painting, where no pull helped
    if not faults: _done(p, script, v, []); return None
    if not e.get("state"): _keep_first(p, script, wd)
    if e["state"] == "drawn": made = _made(wd)
    else: made = _mend(p, script, v, wd, faults); e["state"] = "drawn"; CF._keep(p)
    if made is None or REL.sha(film) == e["first_sha"]: e["kept"] = "first"; return _held(p, script, v, wd, made, faults)
    second = _look(p, film, v["seconds"], "second", PF.is_painted(script))
    if second and _score(second) < _score(e["first"]):
        made = _restore(p, script, wd); e["kept"] = "first"; return _held(p, script, v, wd, made, faults)
    from whatifs import oldnew as ON
    if not second and not grave(faults) and (any(m["kind"] == "sound" for m in faults) or not ON.judged(script)) and not e.get("near"):      # nobody saw the mended film and nobody compared its scenes: the first version stays
        made = _restore(p, script, wd); e.update(kept="first", unjudged=True); _say(p, "nobody compared the mended film with the first: the first stays"); return _held(p, script, v, wd, made, faults)
    e["kept"] = "mended"
    from whatifs import comiccheck as CC
    left = [m for m in second.get("moments") or [] if m.get("wrong") not in CC.VOICE_NOTED] if second else [m for m in faults if m["kind"] == "picture" and (grave([m]) or e.get("unmended") or not (script.get("painted") or CF.staged(script)))]      # a grave one counts as mended only when a look says so
    return _held(p, script, v, wd, made, left)


def step(p, script, v, wd):
    """Once a film, after the still looks and their mends, before the maker's last check. Returns the new made (the film changed or was restored) or None. It holds no film: a fault of its own is one log line and the film goes on; only the drawing machines' own wait passes through."""
    if not on() or (p.get("eye") or {}).get("done"): return None
    from whatifs import comicfilm as CF, tellkind as TK
    if kind := TK.of(script.get("paper")): p["tell_kind"] = kind      # whose film it is (tellkind.asker)
    try: return _step(p, script, v, wd)
    except CF.Waits: raise
    except Exception as x:
        _say(p, f"not finished ({scrub(x)[:140]}): the film goes on")
        e = p.get("eye") or {}; bad = e.get("drop") or grave((e.get("first") or {}).get("moments")); told = e.get("told")
        made = None
        try:
            if (p.get("eye") or {}).get("state"): made = _restore(p, script, wd); p["eye"]["kept"] = "first"
        except Exception as y: _say(p, f"the first film was not put back ({scrub(y)[:140]})")
        if str(p.get("out") or "").startswith("eye"): p["out"] = None
        if "first" not in (p.get("eye") or {}): p["eye"] = {"seen": {}}      # it broke before any answer: the door keeps its money and asks as today
        p.setdefault("eye", {"seen": {}}).update(done=True, told=told)
        if bad: _private(p, bad[0]["wrong"])
        CF._keep(p)
        return made
