"""The voice of a film the agent makes (D7): one take before the machines, sealed; laid over the rest and lit word by word in every join; what the voice's gates read. See docs/CURRENT/SYSTEM.md."""
# FILM_AGENT_BUILD, order 3 (23 Dec 2026): calibrate.yml, mode filmagent, input voice = yes (ships no). The take is made by the job with the Sheet (whatifs/filmrun.py, before) on the voice road of every
# Short (shorts2.voice: the cell SHORT_VOICE_D, its stand-ins, its money, its rows) - nobody new calls the voice service. The agent's job holds no voice key: it gets the finished take, sealed, and keeps the
# original outside the agent's folder, so nothing the agent does reaches the film's words. `job.voice` = {wav, units, seconds, engine, made: [what every join burned in]}; None = a film without a voice, as before.
import json, os, shutil
import numpy as np
from whatifs import core

SEALED, SAID = "voice.sealed", "voice.json"
UNDER_DB, PLACE_DB = 7.0, 12.0     # a hit is turned down to 7 dB under the voice in every sentence (the order: at least 5), the steady sounds of the place to 12 all through (check short_bed: the bed 6 to 26 under the voice, every hit at least 6 over the bed - in a pause and in the middle of a sentence)
STEP_S, RAMP = 0.05, 5            # the hand on the rest: 20 times a second, a quarter of a second to come and go
HIT_S = 2.5                       # a sound up to this long is a hit of its moment, no bed: check short_bed measures the bed beside it, as beside the hits of a Short's own plan
TOP_WORDS, TOP_S, TOP_LEAST_S = 6, 1.9, 1.2      # the words of the first frame: at most six, gone by 1.9 s, never shorter than they can be read


class NoVoice(Exception): pass


# ------------------------------------------------------------------ the take (the job with the Sheet)
def take(t, ep, most_s):
    """ONE take of the topic's lines, sealed into the work folder. Raises where it cannot be made, or is no voice this film can use."""
    from whatifs import filmrun as FR, shorthook as SHH, shorts2 as SH
    from whatifs.org import runner as ORG
    held = SHH.topic_held(t["script"], ep, {"premise": t["premise"]})
    if held: raise NoVoice(f"the topic gate held its first line: {held[0][1]}")
    d, wd = (os.path.join(core.WORK, x) for x in ("take", "speak"))
    for x in (d, wd): shutil.rmtree(x, ignore_errors=True); os.makedirs(x)
    v = ORG.work("D7", "short_voice", ep, lambda b: SH.voice(t["script"], ep, wd), measure=SH.m_voice)
    us = [{"text": str(u["text"]), "start": float(u["start"]), "end": float(u["end"]), "words": [{"w": str(w["w"]), "s": float(w["s"]), "e": float(w["e"])} for w in u.get("words") or []]} for u in v["timeline"]["units"]]
    if not us or not all(u["words"] for u in us): raise NoVoice("the take came without the seconds of its words")
    if float(v["seconds"]) > most_s: raise NoVoice(f"the take is {float(v['seconds']):.1f} s long, a film at most {most_s:g} s")
    shutil.copyfile(v["wav"], os.path.join(d, "voice.wav"))
    with open(os.path.join(d, SAID), "w", encoding="utf-8") as f: json.dump({"units": us, "seconds": float(v["seconds"]), "engine": str(v["timeline"].get("engine") or "")}, f)
    FR.seal_dir(d, os.path.join(core.WORK, SEALED)); return v

# ------------------------------------------------------------------ the agent's job
def given(wd):
    """The take as the job before sealed it: the original outside the agent's folder, a copy to listen to inside it."""
    from whatifs import filmrun as FR
    d = os.path.join(core.WORK, "voice"); shutil.rmtree(d, ignore_errors=True); FR.unseal(os.path.join(core.WORK, SEALED), d)
    with open(os.path.join(d, SAID), encoding="utf-8") as f: v = json.load(f)
    v = {"wav": os.path.realpath(os.path.join(d, "voice.wav")), "units": v["units"], "seconds": float(v["seconds"]), "engine": v.get("engine", ""), "made": []}; c = os.path.join(wd, "voice"); os.makedirs(c, exist_ok=True); shutil.copyfile(v["wav"], os.path.join(c, "voice.wav"))
    with open(os.path.join(c, "words.txt"), "w", encoding="utf-8") as f: f.write("\n".join(f"{w['s']:.2f}-{w['e']:.2f} {w['w']}" for u in v["units"] for w in u["words"]) + "\n")
    return v

def tell(v):
    """What the agent reads of its take on every page."""
    return (f"THE VOICE TAKE of this film is made and fixed: voice/voice.wav, {v['seconds']:.1f} s (every word's seconds: voice/words.txt). The runner lays it from second 0 under every join and burns its words in, lit as they are said; you cannot change, move or cut it. ITS SECONDS SET YOUR CUTS: the picture shows what the line says while it is said.\n"
            + "\n".join(f"{u['start']:.2f}-{u['end']:.2f} {u['text']}" for u in v["units"])
            + f"\n- A join shorter than the voice is refused. `captions` hold no spoken line now, only: the words of the first frame (one line from 0, at most {TOP_WORDS} words, gone by {TOP_S:g} s) and what the viewer should do (do: true). ONE LINE AT A TIME, all at one height: while a line of yours stands, the spoken words are not shown."
            + f"\n- The runner lays your `sounds` under it: a sound up to {HIT_S:g} s is a HIT, whole in a pause and at least 5 dB under every word; a longer one is THE PLACE, kept low all through. Let the place never stop, and lay a hit on every cut. The loudest cry goes into a pause, never under a word.")

# ------------------------------------------------------------------ the join (whatifs/filmtools.py)
def own_lines(lines):
    """The agent's own lines beside a voice: the promise of the first frame, up to its last second, then the lines that say what to do."""
    top = [x for x in lines if x["from"] < .05 and not x.get("do")]; rest = [x for x in lines if x not in top]
    if len(top) != 1: raise NoVoice(f"the first frame needs its words: one line in `captions` from 0, at most {TOP_WORDS} words, a promise of the worst thing to come")
    if len(top[0]["text"].split()) > TOP_WORDS: raise NoVoice(f"the first frame carries at most {TOP_WORDS} words, six words read at a glance: '{top[0]['text'][:60]}'")
    odd = next((x for x in rest if not x.get("do")), None)
    if odd: raise NoVoice(f"'{odd['text'][:40]}': spoken words are lit by the runner; here stands only what the viewer should do (do: true)")
    end = max(TOP_LEAST_S, min(TOP_S, float(top[0]["to"])))
    if any(x["from"] < end for x in rest): raise NoVoice(f"one line at a time: until {end:.1f} s the words of the first frame stand there")
    return [dict(top[0], to=end)] + rest

def _lit(units, lines):
    """The spoken words that are shown: none that begins while a line of the agent's own stands, none that runs into one."""
    out = []
    for u in units:
        run = []
        for w in u["words"]:
            if any(x["from"] <= w["s"] + .02 and w["s"] < x["to"] for x in lines): run = []; continue
            if not run: run = []; out.append(run)
            run.append(dict(w, e=min([w["e"]] + [x["from"] for x in lines if w["s"] < x["from"]])))
    return [{"text": " ".join(w["w"] for w in r), "start": r[0]["s"], "end": r[-1]["e"], "words": r} for r in out]

def _speech(v, sr, n):
    import soundfile as sf
    x, r = sf.read(v["wav"], dtype="float64"); x = x.mean(1) if x.ndim > 1 else x; y = np.interp(np.arange(int(len(x) * sr / r)) / sr, np.arange(len(x)) / r, x)[:n]; return np.concatenate([y, np.zeros(n - len(y))])

def _hand(rest, vo, units, sr, under=UNDER_DB, always=False):
    """The gain on the rest: 1 in the pauses, in every sentence no more than lets the voice stand `under` dB over it - come and gone before the sentence begins and after it ends. `always` = in the pauses too, by the voice's middle level."""
    h = int(STEP_S * sr); k = len(rest) // h + 1; need = np.ones(k); e = np.concatenate([[0], np.cumsum(rest ** 2)])
    said = [(a, b, np.sqrt(np.mean(vo[a:b] ** 2))) for a, b in ((int(u["start"] * sr), min(len(rest), int(u["end"] * sr))) for u in units) if b > a]
    for a, b, level in ([(0, len(rest), float(np.median([x[2] for x in said])))] if always and said else []) + said:
        aim = level * 10 ** (-under / 20)
        for i in range(a // h, min(k, b // h + 1)): p, q = max(0, (i - 1) * h), min(len(rest), (i + 2) * h); need[i] = min(need[i], aim / max(np.sqrt((e[q] - e[p]) / max(1, q - p)), 1e-9))
    w = RAMP // 2; pad = lambda x, m: np.pad(x, m, mode="edge"); low = np.array([pad(need, 2 * w)[i:i + 4 * w + 1].min() for i in range(k)]); smooth = np.convolve(pad(low, w), np.ones(RAMP) / RAMP, mode="valid"); return np.interp(np.arange(len(rest)) / h, np.arange(k) + .5, smooth)

def lay(rest, hits, v, sr, sounds=()):
    """The voice over the steady sounds and the hits -> (the film's sound, a file; what the gates read of it). The two stems are kept outside the agent's folder, as they stand in the film."""
    import soundfile as sf
    from whatifs import shortab as AB
    vo = _speech(v, sr, len(rest)); bed = rest * _hand(rest, vo, v["units"], sr, PLACE_DB, True) + hits * _hand(hits, vo, v["units"], sr); y = bed + vo; k = min(1.0, .89 / max(np.abs(y).max(), 1e-9)); d = os.path.join(core.WORK, "voice_stems"); os.makedirs(d, exist_ok=True); n = len(v["made"]) + 1
    mix = os.path.join(d, f"join{n}.wav"); st = {x: AB.stem_paths(mix)[x] for x in ("bed", "voice")}; sf.write(mix, np.stack([y * k] * 2, 1).astype(np.float32), sr)
    for x, z in (("bed", bed), ("voice", vo)): sf.write(st[x], (z * k).astype(np.float32), sr, subtype="FLOAT")
    AB.master(mix, v["units"], stems=list(st.values())); T = len(rest) / sr
    return mix, {"stems": st, "skip": [[round(a, 3), round(min(T, a + s), 3)] for a, s in sounds if s <= HIT_S]}

def tall(H): from whatifs import shortab as AB; m = AB.measure(H); return m["ratio"] * AB.sizes(H, m)["Cap"] / H      # the capitals of the lit words, as a share of the picture

def words(v, lines, top, y, seconds, W, H, out):
    """The ass file of a joined film: the spoken words lit as every Short's are, at the one height of all its words - and what the gates need to read them again. The agent's own lines are drawn by the join."""
    from whatifs import formats as FMT, shortab as AB
    f = FMT.SHORTS["D"]; m = AB.measure(H); n = int(f["caption_words"]); gone = max(x["to"] for x in lines if not x.get("do")); margin = round(1 - y - tall(H) / 2 - (1 - m["top"] - m["ratio"]) * AB.CAP_FS, 4)      # so that the capitals' middle stands at y (shortab.ass: cap_mv)
    pl = {"format": "", "felt": {"ordeal": True}, "seconds": seconds, "loop_at": seconds, "scenes": [{"start": 0.0, "end": seconds}], "shots": [], "top_s": gone, "promise": {"text": "", "at": 0.0}, "captions": {"on": True, "margin": margin, "words": n}}
    AB.ass({"units": _lit(v["units"], lines)}, out, pl, W, H); t = dict(pl.get("type") or {}); fits = AB._fits(W, H, m)
    t.update(top_gone=True, cap_gone=[[round(a, 3), round(e, 3)] for a, e, _w in AB.caption_groups(v["units"], n, fits) if any(a < x["to"] and e > x["from"] - .02 for x in lines)])      # no line at the top, and where a line of the agent's own stands no caption is looked for
    return out, {"top": top, "top_s": gone, "captions": pl["captions"], "type": t}

def burn(out): from whatifs import shortab as AB; q = lambda p: str(p).replace("\\", "/").replace(":", "\\:").replace("'", ""); return f"ass={q(out)}:fontsdir={q(AB.fonts_dir())}"

# ------------------------------------------------------------------ what the film says of itself, and what the door makes of it
def said(v, film):
    """The voice's part of film.json, for the join that made this very file; {} = no join of this voice did (then the film says it has no voice)."""
    from whatifs import release as REL
    m = next((m for m in reversed(v["made"]) if film and os.path.isfile(film) and m["sha"] == REL.sha(film)), None)
    return {} if m is None else {"voice": True, "voice_by": v["engine"], "timeline": {"units": v["units"], "duration": v["seconds"]}, "words": {k: m[k] for k in ("top", "top_s", "captions", "type", "skip")}, "stems": m["stems"]}

def hear(film, v, m, cuts):
    """What the gates of the file will say of this join's sound and words, by their own functions, free: '' or what is wrong - told to the agent while it can still mend it."""
    from whatifs import contract as CON, filmrun as FR
    f = FR.file_of(film, cuts, v["units"], plan(m, m["stems"])); bad = [y for st, y in (p({"short_file": f}) for p in (CON.p_short_bed, CON.p_short_type, CON.p_short_sound)) if st == CON.FAIL]; return "; ".join(bad)

def plan(w, st):
    """What a film that speaks adds to the plan its file's checks read: its promise, how its words were set, its hits, its stems (in the package they lie beside the film: stem_bed.wav, stem_voice.wav)."""
    if not isinstance(w, dict) or not w: return {}
    return {"promise": {"text": str(w.get("top") or ""), "at": 0.0}, "top_s": float(w.get("top_s") or TOP_S), "captions": w.get("captions") or {}, "type": w.get("type"), "sounds": {"skip": w.get("skip") or []}} | ({"stems": st} if all(os.path.isfile(p) for p in st.values()) else {})
