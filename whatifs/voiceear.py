"""The narrator is heard before a picture is paid: one ear on the whole voice, at most three passages spoken once more, the better take stays. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027. In a painted film nobody heard the take: a flat voice, a cheerful death or a swallowed word went out, and every Short cut from the film had it too. Two listeners, one job each:
# - the free word reader on the machine (voiceheard) holds the voice against the written words; what it misses twice is a suspect;
# - ONE ear (the strongest listener) hears the whole voice beside the lines and the suspects, says what it feels in each passage, and names at most WORST; what was asked for it is not told, the code compares.
# Only these are spoken again, once, each a whole passage (one request, as it was made), never a sentence put into a take. Then both takes lie before the ear without a name, and the better one stays.
# It holds no film: no room, no answer, no second take = the first take stays and the film's paper says so ("unjudged"). A film whose first voices were paid before this rule is left as it is.
from __future__ import annotations
import difflib, hashlib, json, os, re, subprocess
import numpy as np
from whatifs.core import FAKE, S, iso, log, scrub

WORST = 3                   # passages spoken again at most
THINK, ANSWER = 4000, 2000   # the room of one hearing, in tokens
THINK2, ANSWER2 = 1200, 300   # of the short comparison of two takes: with the room of the whole hearing a film over ten minutes had nothing left of its Rs 20 for a second take (1 Jan 2027)
LETTERS_S = 16               # the letters of the sheet beside one second of voice, for the estimate before a voice is there (costguard.paid_steps)
FAULTS = ("feeling", "flat", "machine", "stress", "word", "swallowed")
PETTY = ("flat", "stress")      # K83: heard and written down, never spoken a second time
FEELINGS = ("awed", "dread", "wonder", "amused", "urgent", "afraid", "stunned", "delighted", "triumphant", "troubled", "defiant")      # what a line's tone may ask of him (breath.FEELINGS, storyvoice.TOLD)
FEEL = {**dict.fromkeys(("delighted", "amused", "triumphant"), 1), **dict.fromkeys(("dread", "afraid", "troubled"), -1)}      # glad or dark; the other feelings clash with nobody
NEAR, FAR = 0.8, 0.5        # a word heard so like the written one is that word; one heard so unlike it is another
SMALL = frozenset("a an the and or but so then as at by in of on to for from with into up is are was were be been am it its it's he she they we you i me him her them us his my your our their this that there here had has have do did does would could will can just now oh ah".split())      # a small word lost is not noticed; "not", "never" and "no" are not small
SYSTEM = ("You are one listener with a good ear. You hear the whole narration of ONE told film, without its pictures. You want to be carried away by the one who tells it. Beside it lie the written words, passage by "
          "passage, with the second each begins. First write for EVERY passage the one feeling you really hear in his voice, whatever its words say. Then name the passages that would throw an ordinary listener out of the story: at most three, the worst first. Most narrations have none or one: "
          "an empty list is a good answer, and a passage that is merely plain is not named.\n"
          "fault = feeling (the voice feels another thing than what happens there: cheerful at a death), flat (a great moment said like nothing), machine (it sounds made by a machine), stress (the wrong word is stressed, so "
          "the sense is lost), word (another word is said than the written one), swallowed (a word is missing or cannot be understood).\n"
          'Answer ONLY with this JSON: {"felt": {"<the passage>": "<the feeling heard, ONE of the feelings below>"}, "passages": [{"n": <the passage>, "fault": "<one of the six>", "words": "<the exact written words where it happens, at most eight>", "heard": "<what you hear there, at most twelve words>", '
          '"should": "<the feeling it should have, ONE of: ' + ", ".join(FEELINGS) + '; empty when the fault is a word>"}], "doubts": [{"n": <the passage>, "word": "<the word in doubt>", "said": "yes|no"}]}')
BETTER = ("You hear pairs of recordings: in each pair the same words of a told story are spoken twice by the same voice. For each pair say which one a listener would rather hear in the story: the right feeling for what happens, "
          "every word clear and as written, a person who tells and not a machine. \"same\" where you hear no difference that matters.\n"
          'Answer ONLY with this JSON: {"pairs": [{"n": <the pair>, "better": "first|second|same"}]}')


def on(): return S("VOICE_EAR_ON", bool)

def most_inr(): return max(0.0, S("VOICE_EAR_MAX_INR", float))

def hearing_inr(seconds, letters=0, out=0):
    """The most one hearing costs: the sound, the words beside it, the answer with its thinking (the strongest listener's price cells)."""
    usd = ((float(seconds) * S("STRANGER_AUDIO_TOK_S", float) + (len(SYSTEM) + letters) / 4.0) * S("PRICE_GEM_PRO_IN", float) + (out or THINK + ANSWER) * S("PRICE_GEM_PRO_OUT", float)) / 1e6
    return round(usd * S("USD_INR", float), 2)


# ------------------------------------------------------------------ the passages and the free reader
def _norm(w): return "".join(re.findall(r"[a-z0-9']+", str(w or "").lower()))

def takes(units, lines):
    """The voice's passages in their order: [{"take", "lines", "a", "b", "text", "who", "asked"}]. A line without a take of its own (an older piece) is none."""
    out = []
    for u in units:
        if not u.get("take") or not any(str(w.get("w") or "").strip() for w in u["words"]): continue
        l = lines[u["line"]]
        if out and out[-1]["take"] == u["take"]: t = out[-1]
        else: t = {"take": u["take"], "lines": [], "a": u["start"], "text": "", "who": str(u.get("who") or ""), "asked": [], "at": []}; out.append(t)
        t["at"] += [(str(w["w"]), float(w["s"]), float(w["e"])) for w in u["words"] if str(w.get("w") or "").strip() and w.get("s") is not None and w.get("e") is not None]; t["lines"].append(u["line"]); t["b"] = u["end"]; t["text"] = (t["text"] + " " + str(l.get("say") or "")).strip()
        if (tone := str(l.get("tone") or "").strip()) and tone not in t["asked"]: t["asked"].append(tone)
    return out

def missed(text, heard):
    """{the written words of a passage the reader did not hear: how like what it heard instead (0..1)}. Names, numbers and small words are forgiven, a word written in two parts is found."""
    from whatifs import voiceheard as VH
    said = [(w, _norm(w)) for w in str(text).split() if _norm(w)]; got = [_norm(w) for w in heard if _norm(w)]; out = {}
    m = difflib.SequenceMatcher(None, [n for _w, n in said], got, autojunk=False)
    for tag, i0, i1, j0, j1 in m.get_opcodes():
        if tag in ("equal", "insert"): continue
        there = got[max(0, j0 - 1):j1 + 1]; run = "".join(there)
        for w, n in said[i0:i1]:
            if n in SMALL or VH._forgiven(w): continue
            like = max([difflib.SequenceMatcher(None, n, h).ratio() for h in got[j0:j1]] or [0.0])
            if like >= NEAR or (len(n) > 3 and n in run): continue
            out[n] = round(like, 2)
    return out

def doubts(wav, T, reader=None):
    """{passage number: {word: likeness}}: the written words the free reader misses in the whole voice AND in the passage heard alone. None = no reader here."""
    from whatifs import voiceheard as VH
    if reader is None: reader = None if FAKE or not VH.on() else VH._whisper_words
    if reader is None: return None
    words = reader(wav)
    if words is None: return None
    out = {}
    for n, t in enumerate(T, 1):
        mine = [w for a, b, w in ((float(x[0]), float(x[1]), x[2]) for x in words) if t["a"] - 0.3 <= (a + b) / 2 <= t["b"] + 0.3]
        if not (first := missed(t["text"], mine)): continue
        alone = reader(_cut(wav, t["a"] - 0.2, t["b"] + 0.3, f"{wav}.p{n}.wav"))
        if alone is None: continue
        again = missed(t["text"], [x[2] for x in alone])
        if both := {w: max(v, again[w]) for w, v in first.items() if w in again}: out[n] = both
    return out

GAP_S, GAP_PART, GAP_DB = .1, .6, -45      # a word is cut out of the sound where so long, and so much of its own time, lies so far under the voice
def gaps(x, rate, T):
    """{passage number: [words]}: the words in whose own time there is no sound at all (1 Jan 2027: a planted hole of 0.24 s was heard neither by the free reader nor by the ear; measured, it stands out: no spoken word of 156 had more than 0.27 s or, where it was over 0.1 s, 39 % of silence in it). Free, no model. A voice full of them is a wrong clock, not a broken voice: none."""
    loud = x[np.abs(x) > 1e-3]; out = {}; step = max(1, int(.01 * rate))
    if not len(loud): return out
    least = float(np.sqrt(np.mean(np.square(loud, dtype=np.float64)))) * 10 ** (GAP_DB / 20)
    for n, t in enumerate(T, 1):
        for w, a, b in t.get("at") or ():
            s = x[int(a * rate):int(b * rate)]; k = len(s) // step; q = np.sqrt(np.mean(np.square(s[:k * step].reshape(k, step), dtype=np.float64), axis=1)) < least if k else (); most = c = 0
            for low in q: c = c + 1 if low else 0; most = max(most, c)
            if most * .01 >= GAP_S and most * .01 >= GAP_PART * (b - a): out.setdefault(n, []).append(_norm(w))
    return out if sum(map(len, out.values())) <= max(WORST, .05 * sum(len(t.get("at") or ()) for t in T)) else {}

def _cut(wav, a, b, out):
    import soundfile as sf
    with sf.SoundFile(wav) as f:
        i = max(0, int(a * f.samplerate)); f.seek(i); x = f.read(max(1, int(b * f.samplerate) - i), dtype="float32"); sf.write(out, x, f.samplerate)
    return out


# ------------------------------------------------------------------ the one ear
def _small(wav, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-vn", "-ac", "1", "-ar", "24000", "-b:a", "48k", str(out)], check=True, timeout=300, capture_output=True); return out

def _ask(system, prompt, wav, ep, fake, think=0, answer=0):
    from whatifs import models as M
    return M.ask_video(system, prompt, wav if FAKE else _small(wav, str(wav) + ".ear.mp3"), episode=ep, role="gem_pro", fake=fake, max_tokens=answer or ANSWER, think=think or THINK)

def _paid(most, ask=None):
    """What the hearing just answered really cost, never more than was asked for; no number = the most."""
    if ask or FAKE: return most
    from whatifs import models as M
    try: inr = float(M.last_call().get("usd") or 0) * S("USD_INR", float)
    except Exception: inr = 0.0
    return min(most, inr) if inr > 0 else most

def sheet(T, unsure):
    """The written side of the hearing. What each passage was asked to feel is not in it (1 Jan 2027: told "troubled" beside the words, the ear let a death pass that was told with delight; asked blind what it hears, it said delighted at once): the code compares."""
    rows = [f"PASSAGE {n}, from {int(t['a']) // 60}:{int(t['a']) % 60:02d}{' (' + t['who'] + ')' if t['who'] else ''}\n{t['text']}" for n, t in enumerate(T, 1)]
    doubt = [f"passage {n}: {w}" for n, ws in sorted((unsure or {}).items()) for w in ws][:12]
    return "\n\n".join(rows) + ("\n\nA machine was not sure it heard these written words; listen there and say for each whether it is said as written:\n" + "\n".join(doubt) if doubt else "")

def read(ans, T, unsure):
    """[{"n", "fault", "words", "should"}] of an answer, the worst first, WORST at most; None = it cannot be read. What the answer cannot prove by the film's own words is not believed: a fault stands at words of a passage,
    and a word the free reader heard is not lost."""
    if not isinstance(ans, dict) or not isinstance(ans.get("passages"), list): return None
    own = [[_norm(w) for w in t["text"].split() if _norm(w)] for t in T]; out = []
    def there(k, ws): return ws and sum(w in own[k] for w in ws) >= 0.7 * len(ws)
    for x in ans["passages"]:
        if not isinstance(x, dict) or str(x.get("fault") or "").strip().lower() not in FAULTS: continue
        ws = [_norm(w) for w in str(x.get("words") or "").split() if _norm(w)]; k = x.get("n") - 1 if type(x.get("n")) is int else -1
        if not 0 <= k < len(T) or not there(k, ws): k = next((j for j in range(len(T)) if there(j, ws) and len(ws) > 1), None)
        if k is None or any(o["n"] == k + 1 and o["fault"] not in PETTY for o in out): continue      # job 120: a note (K83) on a passage never hides what is spoken again there
        fault = str(x["fault"]).strip().lower()
        if fault in ("word", "swallowed") and unsure is not None and not any(w in (unsure.get(k + 1) or {}) for w in ws) and not _named(T[k]["text"], ws): continue
        should = str(x.get("should") or "").strip().lower()
        out.append({"n": k + 1, "fault": fault, "words": " ".join(ws)[:80], "should": should if should in FEELINGS and fault in ("feeling", "flat", "machine") else ""})
    felt = ans.get("felt") if isinstance(ans.get("felt"), dict) else {}
    for k, t in enumerate(T):      # glad where dark was asked, or dark where glad was. A passage is told whole now and may ask for more than one feeling (dread, then awe): it is wrong where the other side alone was asked for, whatever stands beside it
        want = {FEEL.get(str(a).strip().lower(), 0) for a in t.get("asked") or ()}; hears = FEEL.get(str(felt.get(str(k + 1)) or "").strip().lower(), 0)
        if hears and -hears in want and hears not in want and not any(o["n"] == k + 1 and o["fault"] not in PETTY for o in out): out.append({"n": k + 1, "fault": "feeling", "words": " ".join(own[k][:8])[:80], "should": next(s for a in t["asked"] if FEEL.get(s := str(a).strip().lower(), 0) == -hears)})
    for x in ans.get("doubts") or []:
        n = x.get("n") if isinstance(x, dict) else None
        if type(n) is int and str(x.get("said") or "").strip().lower() == "no" and _norm(x.get("word")) in ((unsure or {}).get(n) or {}) and not any(o["n"] == n and o["fault"] not in PETTY for o in out):
            out.append({"n": n, "fault": "word", "words": _norm(x["word"]), "should": ""})
    out = [o for o in out if o["fault"] not in PETTY or not any(q["n"] == o["n"] and q["fault"] not in PETTY for q in out)]
    return sorted(out, key=lambda o: o["fault"] in PETTY)[:WORST]      # job 120: a note never takes the place of a passage that is spoken again

def _named(text, ws):
    """Does the fault stand on a name or a number, which the free reader never counts?"""
    from whatifs import voiceheard as VH
    return any(_norm(w) in ws and VH._forgiven(w) and not _norm(w) in VH._STARTERS for w in text.split())

def alone(unsure):
    """What the free reader can say by itself when the ear gave no answer: a passage in which a word is plainly lost or another one."""
    bad = {n: [w for w, like in ws.items() if like < FAR] for n, ws in (unsure or {}).items()}
    return [{"n": n, "fault": "swallowed", "words": " ".join(ws)[:80], "should": ""} for n, ws in sorted(bad.items(), key=lambda x: -len(x[1])) if ws][:WORST]


# ------------------------------------------------------------------ the better take stays
def put_in(x, rate, units, q, y, yrate, new):
    """A piece with passage q spoken anew: (wave, units), or None where the new take does not fit in. Everything before and after it stays as it was, later by what the new take is longer."""
    mine = [i for i, u in enumerate(units) if u.get("passage") == q]
    if not mine or len(mine) != len(new) or rate != yrate or len({u.get("passage") for u in new}) != 1 or not all(any(w["w"] and w["e"] > w["s"] for w in u["words"]) for u in new): return None
    a, b = units[mine[0]]["start"], units[mine[-1]]["end"]; c, d = new[0]["start"], new[-1]["end"]; seg = np.array(y[int(round(c * rate)):int(round(d * rate))], np.float32)
    if len(seg) < 0.1 * rate: return None
    k = min(len(seg) // 2, int(0.005 * rate)); seg[:k] *= np.linspace(0, 1, k, dtype=np.float32); seg[len(seg) - k:] *= np.linspace(1, 0, k, dtype=np.float32)
    later = len(seg) / rate - (b - a)
    def moved(u, t): return dict(u, start=round(u["start"] + t, 3), end=round(u["end"] + t, 3), words=[dict(w, s=round(w["s"] + t, 3), e=round(w["e"] + t, 3)) for w in u["words"]])
    out = [dict(moved(new[mine.index(i)], a - c), i=u.get("i", i), passage=q) if i in mine else moved(u, later) if i > mine[-1] else u for i, u in enumerate(units)]
    return np.concatenate([np.asarray(x[:int(round(a * rate))], np.float32), seg, np.asarray(x[int(round(b * rate)):], np.float32)]), out

def _level(x): return x * np.float32(0.06 / (float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) + 1e-9))      # a louder take is always liked better: both lie at one level

def better(pairs, rate, wd, ep, ask=None):
    """Which of two takes stays: {passage: True = the new one}. pairs = [(n, the first take, the new take, the words, the feeling)]. They lie before the ear without a name and in an order nobody chose. {} = no answer."""
    import soundfile as sf
    wave, rows, turned, t = [], [], {}, 0.0
    for k, (n, old, new, text, asked) in enumerate(pairs, 1):
        turned[k] = int(hashlib.sha256(f"{ep}|{n}|{text}".encode()).hexdigest(), 16) % 2 == 0; at = []
        for x in ((new, old) if turned[k] else (old, new)): at.append((t, t + len(x) / rate)); wave += [_level(np.asarray(x, np.float32)), np.zeros(int(1.5 * rate), np.float32)]; t = at[-1][1] + 1.5
        rows.append(f"PAIR {k}: first from {at[0][0]:.1f} to {at[0][1]:.1f} s, second from {at[1][0]:.1f} to {at[1][1]:.1f} s. The feeling asked for: {asked or 'what its words call for'}. The words: {text}")
    path = os.path.join(wd, "voice_pairs.wav"); sf.write(path, np.concatenate(wave), rate)
    ans = ask(BETTER, "\n".join(rows), path, ep, {"pairs": []}) if ask else _ask(BETTER, "\n".join(rows), path, ep, {"pairs": []}, THINK2, ANSWER2); out = {}
    for x in (ans or {}).get("pairs") or [] if isinstance(ans, dict) else []:
        said = str(x.get("better") or "").strip().lower() if isinstance(x, dict) else ""; k = x.get("n") if isinstance(x, dict) else None
        if k in turned and said in ("first", "second", "same"): out[pairs[k - 1][0]] = said != "same" and (said == "first") == turned[k]
    return out


# ------------------------------------------------------------------ one film
def mend(p, lines, units, wd, anew, people=(), ask=None, reader=None):
    """The film's joined voice heard once and mended once. anew(lines' numbers, {line: feeling}, folder) speaks one passage again. True = a piece changed: the voice is joined anew (free). Raises nothing."""
    from whatifs import comicfilm as CF
    if p.get("voice_ear"): return False      # heard, or cut off while it was being heard: nothing is paid twice
    ep = p["id"]; rec = p["voice_ear"] = {"at": iso(), "status": "unjudged", "named": [], "kept": {}}
    def end(why, status="unjudged", said=True):
        rec.update(status=status, **({"why": why} if why else {})); CF._keep(p)
        if said: log(f"comic film {ep}: its narrator was {'not ' if status == 'unjudged' else ''}heard before the pictures" + (f": {why}" if why else ""), "WARN" if status == "unjudged" else "INFO", ep)
        return False
    try:
        import soundfile as sf
        from whatifs import governor as G, sameman as SM
        wav = os.path.join(wd, "voice.wav"); T = takes(units, lines)
        if not T: return end("its voice has no passages")
        unsure = doubts(wav, T, reader); gone = gaps(*sf.read(wav, dtype="float32"), T); words = sheet(T, unsure) + SM.hint(p); one = hearing_inr(T[-1]["b"], len(words)); top = most_inr(); named = None
        if one <= top and CF._optional(p, "ear on the narrator", top, "voice") and G.extras_allowed(top, kind="film", ref=ep)[0]:
            CF._keep(p)      # written down before the money goes
            try: named = read((ask or _ask)(SYSTEM, words, wav, ep, {"passages": []}), T, unsure)
            except Exception as e: log(f"comic film {ep}: the ear on its narrator gave no answer ({type(e).__name__}: {scrub(e)[:80]})", "WARN", ep)
        else: return end("no room for it in the film's money")
        rec["status"] = "unjudged" if named is None else "heard"
        if named is None: named = alone(unsure)
        sure = [{"n": n, "fault": "swallowed", "words": " ".join(ws)[:80], "should": "", "gap": True} for n, ws in sorted(gone.items())]; named = (sure + [x for x in named if x["n"] not in gone])[:WORST]      # what is measured needs nobody's opinion
        rec["named"] = named; CF._keep(p)
        from whatifs import firsttry as FT
        for x in named:
            if x["fault"] not in PETTY: FT.learn("voice", x["fault"], ep)
        if not named: return end("", rec["status"])
        left = top - _paid(one, ask); pieces, pairs = {}, []
        fit, takes_inr, secs, letters = [], 0.0, 0.0, 0      # all of them are reserved before the first is bought: each take, and the one comparison that hears both takes of all with 1.5 s after each
        for x in named:
            if x["fault"] in PETTY: rec["kept"][T[x["n"] - 1]["take"]] = "first: a note"; continue
            t = T[x["n"] - 1]; cost = CF.letters_inr([lines[i] for i in t["lines"]], people); s = 2.25 * (t["b"] - t["a"]) + 3.0      # a second take may run a little longer than the first
            if takes_inr + cost + hearing_inr(secs + s, letters + len(t["text"]), THINK2 + ANSWER2) > left: rec["kept"][t["take"]] = "no room for a second take"; continue
            fit.append(x); takes_inr += cost; secs += s; letters += len(t["text"])
        for x in fit:
            t = T[x["n"] - 1]; k, q = (int(v) for v in t["take"].split(".")); rec["kept"][t["take"]] = "asked"; CF._keep(p)
            tone = {i: x["should"] for i in t["lines"] if x["should"] and (i == t["lines"][0] or set(x["words"].split()) & {_norm(w) for w in lines[i]["say"].split()})}
            try: v = anew(t["lines"], tone, f"voice_{k}_anew{q}"); y, yr = sf.read(v["wav"], dtype="float32")
            except Exception as e: rec["kept"][t["take"]] = "first: no second take came"; log(f"comic film {ep}: a passage of its narrator was not spoken once more ({type(e).__name__}: {scrub(e)[:80]})", "WARN", ep); continue
            js, pw = (os.path.join(wd, f"voice{k}.{z}") for z in ("json", "wav")); d, x0, r = pieces.get(k) or (json.load(open(js, encoding="utf-8")), *sf.read(pw, dtype="float32")); pieces[k] = (d, x0, r)
            new = v["timeline"]["units"]; got = put_in(x0, r, d["units"], q, y, yr, new)
            if got is None: rec["kept"][t["take"]] = "first: the second take did not fit"; continue
            mine = [u for u in d["units"] if u.get("passage") == q]; old = x0[int(mine[0]["start"] * r):int(mine[-1]["end"] * r)]; fresh = y[int(new[0]["start"] * r):int(new[-1]["end"] * r)]
            pairs.append({"n": x["n"], "k": k, "q": q, "take": t["take"], "old": old, "new": fresh, "y": y, "units": new, "rate": r, "text": t["text"], "asked": x["should"] or ", ".join(t["asked"]), "fault": x["fault"], "gap": x.get("gap")})
        if not pairs: return end("", rec["status"])
        heard_ = list(pairs)      # a take that ran long: the comparison hears as many as the reserved money still carries, the free reader judges the rest
        while heard_ and takes_inr + hearing_inr(sum((len(x["old"]) + len(x["new"])) / x["rate"] + 3.0 for x in heard_), sum(len(x["text"]) for x in heard_), THINK2 + ANSWER2) > left: heard_.pop()
        try: liked = better([(x["n"], x["old"], x["new"], x["text"], x["asked"]) for x in heard_], pairs[0]["rate"], wd, ep, ask) if heard_ else {}
        except Exception as e: liked = {}; log(f"comic film {ep}: nobody said which take is better ({type(e).__name__}: {scrub(e)[:80]})", "WARN", ep)
        changed = set()
        for x in pairs:
            lost = _lost(x, wd, reader); new = liked.get(x["n"])
            if lost is not None: new = new and lost[1] <= lost[0] if new is not None else lost[1] < lost[0]      # the free reader's word: a take that loses more words never stays, and where the ear was silent it alone decides
            if x["gap"]: new = (lost is None or lost[1] <= lost[0]) and not gaps(x["y"], x["rate"], [{"at": [(w["w"], w["s"], w["e"]) for u in x["units"] for w in u["words"] if str(w.get("w") or "").strip()]}])      # a hole in the sound never stays because its feeling was liked
            rec["kept"][x["take"]] = ("new" if new else "first") + ("" if x["n"] in liked else ", unjudged")
            if not new: continue
            d, x0, r = pieces[x["k"]]; x1, units1 = put_in(x0, r, d["units"], x["q"], x["y"], r, x["units"]); pieces[x["k"]] = (dict(d, units=units1, seconds=round(d["seconds"] + (len(x1) - len(x0)) / r, 3)), x1, r); changed.add(x["k"])
        from whatifs import setfilm as SF
        for k in sorted(changed):
            d, x1, r = pieces[k]; js, pw = (os.path.join(wd, f"voice{k}.{z}") for z in ("json", "wav")); first = os.path.join(wd, f"voice{k}.first.wav"); os.replace(pw, first); sf.write(pw, x1, r)
            with open(js, "w", encoding="utf-8", newline="\n") as f: json.dump(d, f)
            SF._store(p, f"voice{k}", wd, [os.path.basename(z) for z in (js, pw, first)])
        CF._keep(p); log(f"comic film {ep}: {len(named)} passages of its narrator were named, {len(pairs)} spoken once more, {sum(str(v).startswith('new') for v in rec['kept'].values())} new takes stay", "INFO", ep); return bool(changed)
    except Exception as e: return end(f"{type(e).__name__}: {scrub(e)[:80]}")

def _lost(x, wd, reader=None):
    """(words lost in the first take, in the new one) by the free reader; None = no reader here."""
    import soundfile as sf
    from whatifs import voiceheard as VH
    if reader is None: reader = None if FAKE or not VH.on() else VH._whisper_words
    if reader is None: return None
    out = []
    for name in ("old", "new"):
        path = os.path.join(wd, f"voice_take_{name}.wav"); sf.write(path, x[name], x["rate"]); words = reader(path)
        if words is None: return None
        out.append(len(missed(x["text"], [w[2] for w in words])))
    return tuple(out)
