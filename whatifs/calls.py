"""WHO CALLS IN A STORY CALLS IN WORDS (2 January 2027): where the story has somebody shout to be heard, the film holds the call itself, in the caller's own voice, in the gap after the narrator's sentence, and his painted mouth moves on it. See docs/CURRENT/SYSTEM.md."""
# A call is no word of the narrator: it stands in no voice.wav and in none of the clock's words, only in clock["calls"]. Whatever goes wrong costs the call, never the film.
from __future__ import annotations
import json, os, re

from whatifs.core import log, scrub

NAME = "voice_calls"                      # its files beside the film's pieces, and its row among the film's steps
MOST, LEAST_W, MOST_W = 3, 2, 4           # calls a film; words of a call
TONE = "calls-out"                        # storyvoice.TOLD: said with the tag [excited], as every shout so far, in capitals; [shouting] itself waits until somebody has heard it (K19)
AT_S, AFTER_S = 0.05, 0.35                # the call begins so long after the narrator's last word, and he goes on so long after it
TAIL_S = 0.55                             # the room that answers it rings so long
ECHOES = ((.085, .30, 2200), (.19, .20, 1700), (.34, .12, 1200))      # (seconds later, how loud, nothing above so many Hz): far off, as the sample had it; no band filter on the call itself, it made it thin
UNDER_DB, QUIET_DB, LOUDER_DB = 3.0, 5.0, 3.0      # so far under the narrator's own level; wind and music step back so much under it; the one mix more where nobody hears its words
SHUT = 0.12                               # a mouth at rest (paintfilm.mouth_factor)
BROKEN = "a call is {\"who\", \"say\"}: a name and two to four words that end there"
ASK = "Where the narrator tells that somebody shouts to be heard and no quoted line says it, that line has \"call\": {\"who\": the name, \"say\": 2 to 4 words of it}; three in a film at most, mostly none.\n"      # into the order that divides the told story (telling.DIVIDE)
ASK_OWN = ' Only where the narrator tells that somebody shouts to be heard and no line says it, that line also has "call": {"who": the name, "say": 2 to 4 words of it}; one a story at most, mostly none.'      # into the order of our own short stories (ownshort.WRITE)


def _t(x): return " ".join(str(x or "").split())
def _low(x): return _t(x).casefold()


def words(say):
    """A call in LEAST_W to MOST_W words, "" = none: what stands between two stops, whole, while it fits, never a sentence torn off; one word alone is called twice."""
    w = re.sub("[\"\u201c\u201d\\[\\]{}<>]", "", _t(say)).split(); got = []
    for s in re.findall(r"[^.!?,;:]+[.!?,;:]*", " ".join(w)):
        if len(got) + len(s.split()) > MOST_W: break
        got += s.split()
    if not any(re.search(r"[A-Za-z]", x) for x in got): return ""
    if len(got) < LEAST_W: got = [got[0].rstrip(".,!?;:") + "!"] * 2
    return " ".join(got).rstrip(" .,;:-") + ("" if got[-1].endswith(("!", "?")) else "!")


def read(v):
    """The field "call" of one line of the paper, None where it is missing or broken: it stops nothing."""
    return {"who": _t(v.get("who"))[:60], "say": said} if isinstance(v, dict) and _t(v.get("who")) and (said := words(v.get("say") or v.get("words"))) else None


def _bare(x): return " " + " ".join(re.findall(r"[a-z0-9']+", _low(x).replace("\u2019", "'"))) + " "


def _folk(lines, paper, narrator=""):
    """{name: (his name as the paper has it, why he has no voice for a call, "" = he has one)}, "hero" = the first. Never the one who tells (his voice is the narrator's), a beast or a crowd."""
    from whatifs import comicfilm as CF, flowplan as FP
    raw = [q for q in paper.get("people") or [] if isinstance(q, dict) and _t(q.get("name"))]; out = {}
    for c in CF.paper_people(paper, lines, narrator):
        n = _low(c["name"]); q = next((q for q in raw if _low(q["name"]) == n), {}); told = [n, _t(q.get("looks")), _t(q.get("called"))]
        none = FP.CROWD.search(n) or FP.OTHERS_VOICE.search(n.replace(" ", "_")) and not c["child"] or any(t and FP.creature(t) for t in told)
        out[n] = (c["name"], "the one who tells has the narrator's voice" if c["i"] else "a beast, a crowd or a thing calls in no words" if none else "")
    if raw: out["hero"] = out["the hero"] = out[_low(raw[0]["name"])]
    return out


def fault(lines, i, folk):
    """Why the call on line i is none, "" = it is one. Never words the narrator says himself there, in the line before or in the next: they would be heard twice."""
    from whatifs import comicfilm as CF
    l = lines[i]; got = read(l.get("call"))
    if not got: return BROKEN
    if _low(l.get("who")) not in ("", "narrator") or CF.silence(l) is not None: return "the line is not the narrator's: who calls there speaks himself"
    if _low(got["who"]) not in folk: return "nobody of this film has the caller's name"
    if why := folk[_low(got["who"])][1]: return why
    near = _bare(" ".join(str(q.get("say") or "") for q in lines[max(0, i - 1):i + 2] if isinstance(q, dict))); w = _bare(got["say"]).split()
    return "a line there says the same words: they would be heard twice" if _bare(" ".join(w[:1] if len(set(w)) == 1 else w)) in near else ""


def find(lines, paper, narrator="", most=MOST):
    """[{"line", "who", "say"}] of the film's calls, MOST at most, by the paper's own field "call" on a narrator's line (fault)."""
    if not isinstance(paper, dict) or not any(isinstance(l, dict) and l.get("call") for l in lines or ()): return []
    folk = _folk(lines, paper, narrator); got = [(i, read(l["call"])) for i, l in enumerate(lines) if isinstance(l, dict) and l.get("call") and not fault(lines, i, folk)]
    return [{"line": i, "who": folk[_low(c["who"])][0], "say": c["say"]} for i, c in got][:most]


def laid(lines, paper, asked, narrator=""):
    """{line: why} of the calls the desk lays on these lines (papermend) that no film would hold."""
    folk = _folk(lines, paper, narrator); out = {i: why for i in asked if (why := fault(lines, i, folk))}
    return out or ({asked[-1]: "the film has three calls already, and more it does not hold"} if len(find(lines, paper, narrator, None)) > MOST and asked else {})


def room(calls, have, most):
    """The calls for which a voice of `have` seconds has room under `most`: each counted with its quiet, before it is ordered (lay counts it again by its real length)."""
    out = []
    for c in calls:
        have += AT_S + AFTER_S + secs([c])
        if have > most: break
        out.append(c)
    return out


def secs(said=None, most=False):
    """The seconds the price counts: one call of a usual film, MOST of the longest."""
    from whatifs import storyshort as ST
    return (sum(len(c["say"].split()) for c in said) if said is not None else MOST * MOST_W if most else MOST_W) / ST.WPS


# ------------------------------------------------------------------ the voice
def _trimmed(x, r):
    """The sounding part of a take, a breath of 20 ms kept round it."""
    import numpy as np
    x = np.asarray(x, np.float64); k = max(1, int(.02 * r)); e = np.sqrt(np.convolve(x ** 2, np.ones(k) / k, "same")); on = np.where(e > .06 * e.max())[0] if len(x) and e.max() > 1e-4 else []
    if not len(on): raise RuntimeError("the call is silent")
    a = max(0, on[0] - k); return x[a:on[-1] + k], a / r


def _free(calls, people):
    """The free voice of this machine (voice.KokoroBackend), pushed to a shout and a little higher, as the sample's call was made. A child has no free voice. Raises where there is none."""
    import numpy as np
    from whatifs import voice as V
    be, out = None, []
    for c in calls:
        q = people[_low(c["who"])]
        if q["child"]: out.append(None); continue
        be = be or V.KokoroBackend(V.Blend("call", {"am_fenrir": 1.0})); who = "HER" if q["sex"] == "she" else "NARRATOR"
        if who == "HER" and who not in be.packs: be.register_speaker(who, V.Blend("call", {"af_bella": 1.0}))
        up = 1.12; x, w = be.synth(c["say"], .95 / up, who); x = np.interp(np.arange(int(len(x) / up)) * up, np.arange(len(x)), x); k = max(1, int(.02 * V.SR)); e = np.sqrt(np.convolve(x ** 2, np.ones(k) / k, "same")); x = np.tanh(2.2 * x / (e + .35 * max(float(e.max()), 1e-6)))
        y, a = _trimmed(x, V.SR); out.append((y, V.SR, [(q["w"], q["s"] / up - a, q["e"] / up - a) for q in w]))
    return out


def speak(p, calls, people, wd, say, pays, fits=None):
    """The film's calls spoken once, beside its voices: one take, asked at the film's money stop and written down before it goes out, so a killed job never orders it twice; kept as NAME. No room, refused or failed: the free
    voice of the machine; that too: no call. say(lines, folder) orders it. people = {name: he or she, child}. Never raises."""
    js, wav = (os.path.join(wd, f"{NAME}.{e}") for e in ("json", "wav"))
    if not calls or os.path.exists(js) or not p.get("calls_due") or p.get("calls_done"): return
    try:
        import numpy as np, soundfile as sf
        from whatifs import comicfilm as CF, setfilm as SF
        got = []
        try:
            if p.get("calls_asked"): raise RuntimeError("it went out with a job that was killed")
            need = CF.voice_inr(secs(calls), (p.get("flags") or {}).get("cheap"), most=True)
            if not (fits(need) if fits else CF._fits(p, need, "voice")): raise RuntimeError("no room under the film's stop")      # an extra: nothing of the film falls for it
            pays(p, "the calls of its story", need, "voice"); p["calls_asked"] = 1; CF._keep(p)
            v = say([{"say": c["say"].upper(), "who": c["who"], "cut": True, "tone": TONE} for c in calls], NAME); units = v["timeline"]["units"]
            if not CF._voiced_piece(units, len(calls)): raise RuntimeError("it lacks a call or its word times")
            x, r = sf.read(v["wav"], dtype="float64"); x = x if x.ndim == 1 else x.mean(1)
            for u in units:
                a = max(0.0, float(u["words"][0]["s"]) - .05); y, cut = _trimmed(x[int(a * r):int((float(u["words"][-1]["e"]) + .12) * r)], r); got.append((y, r, [(w["w"], float(w["s"]) - a - cut, float(w["e"]) - a - cut) for w in u["words"]]))
            got = [(y, r, [(s, *w[1:]) for s, w in zip(c["say"].split(), W)] if len(W) == len(c["say"].split()) else W) for c, (y, r, W) in zip(calls, got)]      # sent in capitals, kept as written
        except Exception as e:
            log(f"comic film {p.get('id')}: its calls are not spoken by the paid voice ({type(e).__name__}: {scrub(e)[:100]}): the free one calls", "WARN", p.get("id")); got = _free(calls, people)
        kept, waves, at = [], [], 0.0
        for c, g in zip(calls, got):
            if g is None: continue
            y, r, W = g; rate = 48000; y = np.interp(np.arange(int(len(y) * rate / r)) * r / rate, np.arange(len(y)), y) if r != rate else y; y = y / max(float(np.abs(y).max()), 1e-9) * .8; d = len(y) / rate
            kept.append({**c, "a": round(at, 4), "secs": round(d, 4), "words": [[w, round(max(0.0, s), 3), round(min(d, e), 3)] for w, s, e in W]}); waves.append(y); at += d
        if not kept: raise RuntimeError("no voice for who calls")
        sf.write(wav, np.concatenate(waves), 48000)
        with open(js + ".part", "w", encoding="utf-8", newline="\n") as f: json.dump({"calls": kept}, f)
        os.replace(js + ".part", js); SF._store(p, NAME, wd, [os.path.basename(js), os.path.basename(wav)])
    except Exception as e: p["calls_done"] = 1; log(f"comic film {p.get('id')}: nobody calls in it ({type(e).__name__}: {scrub(e)[:120]}): it goes on without", "WARN", p.get("id"))


def kept(wd):
    """(the calls that were spoken, their sound, its rate); ([], None, 0) = none."""
    js, wav = (os.path.join(wd, f"{NAME}.{e}") for e in ("json", "wav"))
    if not (os.path.exists(js) and os.path.exists(wav)): return [], None, 0
    import soundfile as sf
    with open(js, encoding="utf-8") as f: got = json.load(f)["calls"]
    x, r = sf.read(wav, dtype="float64"); return got, x, r


def _own(c, x, r): return x[int(round(c["a"] * r)):int(round((c["a"] + c["secs"]) * r))]


# ------------------------------------------------------------------ its place
def lay(wave, units, calls, x, r, lines, sr, alone=(), still=(), most=None):
    """The narrator's gap for each call, after the sentence that tells of it: where it is too short silence is laid between two takes, or where the voice itself ended a sentence and paused (as breath.greatest_quiet lays it), and every time
    moves along; no word is touched. (wave, units, alone, still, the placed calls for the clock). A call with no such gap, whose gap belongs to a great blow, or that would make the voice longer than `most` seconds, is left out."""
    import numpy as np
    from whatifs import breath as BR, ownmove as OM
    units = [dict(u, words=[dict(w) for w in u.get("words") or []]) for u in units]; alone, still, placed = [list(a) for a in alone], [list(a) for a in still], []; wave = np.asarray(wave)
    for c in calls:
        spoken = [u for u in units if BR._said(u)]; k = next((k for k, u in enumerate(spoken) if u.get("line") == c["line"]), None)
        while k is not None and k < len(spoken) - 1 and (lines[spoken[k]["line"]] if spoken[k]["line"] < len(lines) else {}).get("goes_on"): k += 1      # the sentence is told to its end first
        if k is None: continue
        end = BR._said(spoken[k])[-1]["e"]; nxt = BR._said(spoken[k + 1])[0]["s"] if k + 1 < len(spoken) else None; need = AT_S + c["secs"] + AFTER_S
        if any(a - .05 <= end <= b + .05 for a, b in [q[1:] for q in alone] + still) or nxt is not None and any(a - .05 <= nxt <= b + .05 for a, b in still) or any(abs(q["t0"] - AT_S - end) < .01 for q in placed): continue
        a, b = spoken[k], spoken[k + 1] if nxt is not None else None; apart = b is None or not a.get("take") or a.get("take") != b.get("take") or a.get("who") != b.get("who")
        if not apart and not (nxt - end >= BR.PAUSED_S and str(BR._said(a)[-1]["w"]).rstrip("\"')\u201d\u2019").endswith((".", "!", "?", "\u2026"))): continue
        more = round(need - ((nxt if nxt is not None else len(wave) / sr) - end), 3)
        if most is not None and len(wave) / sr + max(0.0, more) > most: continue
        if more > 0:
            at = round(min(end, nxt) / 2 + nxt / 2 if apart and nxt is not None else len(wave) / sr if nxt is None else BR._stillest(wave, sr, end, nxt), 3); i = int(round(at * sr)); n = int(round(more * sr)); head, tail = wave[:i].copy(), wave[i:].copy(); m = min(int(.005 * sr), len(head), len(tail))
            if m: ramp = np.linspace(1, 0, m, dtype=wave.dtype); head[-m:] *= ramp; tail[:m] *= ramp[::-1]      # no click
            wave = np.concatenate([head, np.zeros(n, wave.dtype), tail]); move = lambda t: round(t + more, 3) if t >= at - 1e-6 else t
            here = next(n for n, u in enumerate(units) if u is a)
            for n, u in enumerate(units):
                if n <= here: continue      # what is told before the call stands where it stood
                u["start"], u["end"] = move(u["start"]), move(u["end"])
                for w in u["words"]: w["s"], w["e"] = move(w["s"]), move(w["e"])
            for q in alone: q[1], q[2] = move(q[1]), move(q[2])
            for q in still: q[0], q[1] = move(q[0]), move(q[1])
            for q in placed: shift(q, lambda t: move(t))
        t0 = round(end + AT_S, 3); placed.append({"line": c["line"], "who": c["who"], "say": c["say"], "a": c["a"], "more": max(0.0, more), "t0": t0, "t1": round(t0 + c["secs"], 3), "words": [[w, round(t0 + s, 3), round(t0 + e, 3)] for w, s, e in c["words"]], "open": OM.loud(_own(c, x, r), r, 0.0, c["secs"])})
    return wave, units, alone, still, sorted(placed, key=lambda q: q["t0"])


def shift(c, at):
    """One placed call on a clock that moved, in place; it moves as one piece."""
    d = round(at(c["t0"]) - c["t0"], 3); c.update(t0=round(c["t0"] + d, 3), t1=round(c["t1"] + d, 3), words=[[w, round(s + d, 3), round(e + d, 3)] for w, s, e in c["words"]])


def of(v): return [c for c in v["clock"].get("calls") or [] if isinstance(c, dict)] if isinstance(v, dict) and isinstance(v.get("clock"), dict) else []


# ------------------------------------------------------------------ its sound
def _low_pass(x, r, hz):
    import numpy as np
    n = 2 * len(x); f = np.fft.rfftfreq(n, 1 / r); return np.fft.irfft(np.fft.rfft(x, n) / (1 + (f / hz) ** 4) ** .5, n)[:len(x)]


def far(x, r):
    """The call as it comes from over there: itself untouched, then the place gives it back three times, softer and duller."""
    import numpy as np
    y = np.zeros(len(x) + int(TAIL_S * r)); y[:len(x)] = x
    for d, g, hz in ECHOES: i = int(d * r); z = np.pad(x, (0, len(y) - len(x)))[:len(y) - i]; y[i:] += g * _low_pass(z, r, hz)
    k = int(.25 * r); y[-k:] *= np.linspace(1, 0, k); return y


def step_back(path, v):
    """Wind and music go QUIET_DB down under each call, in the bed at `path`, in place."""
    if not (calls := of(v)): return
    import numpy as np, soundfile as sf
    y, r = sf.read(path, dtype="float64", always_2d=True); t = np.arange(len(y)) / r; g = np.zeros(len(y))
    for c in calls: g = np.maximum(g, np.interp(t, [c["t0"] - .1, c["t0"], c["t1"], c["t1"] + .25], [0.0, QUIET_DB, QUIET_DB, 0.0]))
    sf.write(path, (y * 10 ** (-g / 20)[:, None]).astype(np.float32), r)


def into(path, v, wd, voice, more=0.0, p=None):
    """The calls laid into the mix at `path`, in place, by the narrator's own level in it (UNDER_DB under him, `more` louder); each ends before his next word. How many; never raises."""
    if not (calls := of(v)): return 0
    try:
        import numpy as np, soundfile as sf
        from whatifs import voiceheard as VH
        if p and kept(wd)[1] is None:      # made by an earlier job
            from whatifs import setfilm as SF
            SF._back(p, wd, NAME)
        _had, x, r = kept(wd); n = 0
        if x is None: raise RuntimeError("their sound is not here")
        y, sr = sf.read(path, dtype="float64", always_2d=True); va = VH._voice_array(voice, sr); va = np.pad(va, (0, max(0, len(y) - len(va))))[:len(y)]; spans = VH.spans_of(v["units"]); gain = VH._voice_gain(VH._mono(y), va, spans, sr); loud = np.abs(va) > .02 * np.abs(va).max(initial=0.0) + 1e-9
        level = gain * float(np.sqrt(np.mean(va[loud] ** 2))) if loud.any() and gain > 0 else 0.1; starts = sorted(float(w["t0"]) for w in v["clock"].get("words") or [] if _t(w.get("w")))
        for c in calls:
            z = _own({**c, "secs": c["t1"] - c["t0"]}, x, r); z = np.interp(np.arange(int(len(z) * sr / r)) * r / sr, np.arange(len(z)), z) if r != sr else z
            if not len(z): continue
            on = np.abs(z) > .05 * np.abs(z).max(); z = far(z, sr) * level * 10 ** ((more - UNDER_DB) / 20) / max(float(np.sqrt(np.mean(z[on] ** 2))), 1e-9); i = int(round(c["t0"] * sr)); nxt = next((s for s in starts if s >= c["t1"] - 1e-3), None); m = min(len(z), len(y) - i, int((nxt - c["t0"]) * sr) if nxt is not None else len(z))
            if m <= 0: continue
            z = z[:m]; k = min(m, int(.06 * sr)); z[-k:] *= np.linspace(1, 0, k); y[i:i + m] += z[:, None]; n += 1
        peak = float(np.abs(y).max()); sf.write(path, (y / max(1.0, peak / .98)).astype(np.float32), sr); return n
    except Exception as e: log(f"the calls of this film are not in its sound ({type(e).__name__}: {scrub(e)[:120]}): it goes on without", "WARN"); return 0


class Ear:
    """The machine's own listener of the finished film (voiceheard._whisper_words), its words kept: the calls are looked for in them without hearing the film twice."""
    def __init__(self, reader=None): self.reader, self.got = reader, None
    def __call__(self, media):
        from whatifs import voiceheard as VH
        self.got = (self.reader or VH._whisper_words)(media); return self.got


def _found(c, heard):
    from whatifs import voiceheard as VH
    want = {VH._norm(w) for w, *_x in c["words"]} - {""}; got = {VH._norm(w) for _a, _b, w in heard or ()}; return len(want & got) * 2 >= len(want)


def unheard(film, v, ear):
    """The calls whose words nobody finds in the finished film: neither among the words of the whole film near them, nor where the call's own gap is heard alone. [] also where no listener is on this machine."""
    if not (calls := of(v)) or ear is None or ear.got is None: return []
    out = []
    try:
        import subprocess
        for c in calls:
            if _found(c, [q for q in ear.got if c["t0"] - .6 <= (q[0] + q[1]) / 2 <= c["t1"] + .6]): continue
            bit = film + ".call.wav"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0.0, c['t0'] - .1):.3f}", "-t", f"{c['t1'] - c['t0'] + .5:.3f}", "-i", film, "-vn", "-ac", "1", "-ar", "16000", bit], check=True, timeout=120)
            whole = ear.got; alone = ear(bit); ear.got = whole; os.remove(bit)
            if not _found(c, alone): out.append(c)
    except Exception as e: log(f"the calls were not listened for ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); return []
    return out


# ------------------------------------------------------------------ his mouth
def names(shot, row=None):
    """Who stands in this picture: the people of a flowing scene, else who speaks in its line and whose face or body its layers show."""
    f = (shot or {}).get("flow") or {}
    return {_low(x.get("name")) for x in f.get("who") or [] if isinstance(x, dict)} | {_low(x.get("full")) for x in f.get("who") or [] if isinstance(x, dict) and x.get("full")} if f else {_low((row or {}).get("who")), *(_low(re.split(r"[_/]", str(l[k]))[0]) for l in (shot or {}).get("layers") or [] if isinstance(l, dict) for k in ("face", "figure") if isinstance(l.get(k), str))} - {""}


def _his_words(v, who):
    """The seconds of the caller's own spoken lines in the film."""
    C = (v or {}).get("clock") or {}; W = C.get("words") or []
    return [[float(w["t0"]), float(w["t1"])] for l in C.get("lines") or [] if _low(l.get("who")) == _low(who) for w in W[int(l["first"]):int(l["last"]) + 1] if _t(w.get("w"))]


def over(v, a, b, shot=None, row=None):
    """What the mouths of a picture that stands from a to b must know of the calls in it: [{"t0", "t1", "open", "mine", "a", "b", "own"}]; mine = it is the caller's picture. [] = none sounds in it."""
    out = []
    for c in of(v):
        if c["t1"] <= a or c["t0"] >= b: continue
        mine = _low(c["who"]) in names(shot, row); out.append({"t0": c["t0"], "t1": c["t1"], "open": c["open"], "mine": mine, "a": round(a, 3), "b": round(b, 3), "own": [q for q in _his_words(v, c["who"]) if q[1] > a and q[0] < b] if mine else []})
    return out


def mouth(calls, t):
    """How open a marked mouth is at film second t where calls are in its picture; None = by the film's voice as ever. The caller's follows his own call and his own lines, never the narrator; nobody else's moves while he calls."""
    for c in calls or ():
        if c["t0"] <= t < c["t1"]: return round(SHUT + .88 * min(1.5, int((c["open"] or "0")[min(len(c["open"]) - 1, int((t - c["t0"]) * 24))]) / 5), 4) if c["mine"] and c["open"] else SHUT
    for c in calls or ():
        if c["mine"] and c["a"] - .1 <= t <= c["b"] + .1: return None if any(x - .02 <= t <= y + .02 for x, y in c["own"]) else SHUT
    return None


# ... on our own movement's road (ownfilm): the scene carries the call as words of the caller, and what was read in the painting is put right by it
def told(scene, v, t0, secs, who):
    """The scene of one view with the calls that sound in it: the call's words, said by the caller, the loudness of his call in the voice's own, and "calls" = [[his name there, from, to]]. Where he is not in the picture nobody's mouth moves on it."""
    for c in of(v):
        if c["t1"] <= t0 or c["t0"] >= t0 + secs: continue
        name = next((n for n, all_ in who if _low(c["who"]) in all_), ""); a, b = round(c["t0"] - t0, 3), round(c["t1"] - t0, 3); scene.setdefault("calls", []).append([name, max(0.0, a), min(secs, b)])
        if name: scene["words"] = sorted(scene["words"] + [{"w": w, "t": round(s - t0, 2), "e": round(e - t0, 2), "who": name} for w, s, e in c["words"] if s >= t0 - .05 and s < t0 + secs], key=lambda q: q["t"])
        if scene.get("voice") or not any(w.get("who") for w in scene.get("words") or [] if _low(w["who"]) != _low(name)):
            d, k = list(scene.get("voice") or "0" * (int(secs * 24) + 2)), round(a * 24)
            for n, z in enumerate(c["open"]):
                if 0 <= k + n < len(d): d[k + n] = z
            scene["voice"] = "".join(d)
    return scene


def settled(eye, scene):
    """The reader's answer for a painting in which somebody calls: the caller's head speaks his call and his own words and nothing else, and no other head speaks while he calls. An answer without heads stays."""
    if not isinstance(eye, dict) or not (scene or {}).get("calls") or not eye.get("heads"): return eye
    heads = [dict(h) for h in eye["heads"]]; out = lambda L, a, b: [[round(x, 3), round(y, 3)] for s, e in L or () for x, y in ((s, min(e, a - .05)), (max(s, b + .05), e)) if y - x > .05]
    for name, a, b in scene["calls"]:
        his = next((h for h in heads if name and _low(h.get("who")) == _low(name)), heads[0] if name and len(heads) == 1 else None)
        for h in heads: h["speaks"] = out(h.get("speaks"), a, b)
        if his is not None: his["called"] = his.get("called", []) + [[a, b]]; his["named"] = name
    for h in heads:
        if (mine := h.pop("called", None)) is None: continue
        name = h.pop("named"); own = [[w["t"], w["e"]] for w in scene.get("words") or [] if _low(w.get("who")) == _low(name)]
        h["speaks"] = sorted([s for s in h["speaks"] if any(x < s[1] and y > s[0] for x, y in own)] + mine)
    return {**eye, "heads": heads, "speaks": {_low(h.get("who")): h["speaks"] for h in heads if h["speaks"]}}


def heads(eyes, jobs):
    """{scene key: the reader's answer} put right (settled) for every scene in which somebody calls, its second pose too; the very same answers where nobody does."""
    with_ = {j["key"] + x: j["scene"] for j in jobs if (j.get("scene") or {}).get("calls") for x in ("", "t")}; return {k: settled(e, with_[k]) if k in with_ else e for k, e in eyes.items()} if with_ else eyes


def piece(eye, scene, cut):
    """The heads of a scene with a call that is shown in two pieces: who speaks, on the piece's own clock; cut = ownfilm._from there."""
    return {"heads": [{**h, "speaks": cut({"x": h.get("speaks")}).get("x", [])} for h in eye.get("heads") or []]} if scene.get("calls") else {}


def added(v, a, b):
    """The seconds of silence the calls between a and b brought into the film."""
    return sum(float(c.get("more") or 0) for c in of(v) if a <= c["t0"] < b)


def last(v, end, t1, after):
    """Where a Short ends whose last line is followed by a call: behind the call, never in it."""
    return max([t1, *(min(c["t1"] + .25, max(c["t1"], after - .05)) for c in of(v) if end <= c["t0"] < after)])


# ------------------------------------------------------------------ the scene order and the captions
def ordered(scene, v):
    """What the scene order says beside the words of a scene in which somebody calls; {} = nobody does."""
    got = [c for c in of(v) if scene["t0"] <= c["t0"] < scene["t1"]]
    return {"calls": "; ".join(f"{c['who']} calls aloud: {c['say']}" for c in got) + " This picture is the caller's own: turned to us, near enough to see the mouth."} if got else {}


def captions(said, v, parts, lead=0.0):
    """A Short's lines with the calls that sound in its pieces [(from, to, seconds)], on its own clock: for the captions alone."""
    add, at = [], -lead
    for a, b, n in parts:
        for c in of(v):
            if a - .01 <= c["t0"] and c["t1"] <= b + .01 and c["t0"] - a + at >= 0: d = at - a; W = [{"w": w, "s": round(s + d, 3), "e": round(e + d, 3)} for w, s, e in c["words"]]; add.append({"line": c["line"], "who": c["who"], "text": c["say"], "start": W[0]["s"], "end": W[-1]["e"], "words": W, "call": True})
        at += n
    return sorted([*said, *add], key=lambda u: u["start"]) if add else said
