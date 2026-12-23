"""THE STORY ROAD, its voices: the narrator and each figure in its own voice, each line in its tone, and the film's clock made from the words as they were really spoken. See docs/CURRENT/SYSTEM.md."""
# Called by shorts2.voice for a story only. The voice is eleven.ElevenBackend, as for every Short (its money doors, its cache, its word timings); new here: more than one speaker, the tones, and the clock. A shot
# lasts as long as the story planned it, or as long as its words need; nobody speaks in a silence; a line marked `spare` is left out when the film would run past its length.
from __future__ import annotations
import json, os
import numpy as np
from whatifs.core import S, FAKE, log
from whatifs import storyshort as ST, storysound as SS

# A story's tone -> the seller's audio tag. ElevenLabs' v4 page (best practices, read 23 Dec 2026) names [whispers] [laughs] [curious] [excited] [exhales] [mischievously] and says that descriptions of
# a state work as well; one word each, so the word timings stay what they are. A tone without a mark is said as the voice says it.
MARKS = {"quiet": "[quietly]", "whisper": "[whispers]", "low": "[quietly]", "calm": "[calmly]", "warm": "[warmly]", "soft": "[softly]", "smile": "[smiling]", "amused": "[amused]", "wicked": "[mischievously]", "laughing": "[laughs]",
         "quick": "[excited]", "surprised": "[surprised]", "breathless": "[breathless]", "rising": "[excited]", "breaking": "[tearful]", "stiff": "[nervously]"}
FIRST_S, LEAD_S, TAIL_S = 0.05, 0.12, 0.13      # before a film's first word, before a beat's first word, after its last one
SAME_S, OTHER_S = 0.18, 0.28                    # between two lines of one speaker, of two


def voices(st):
    """{speaker: the seller's voice}: the narrator speaks with the Shorts' own voice (cell SHORT_VOICE_D), a figure with the one of its kind."""
    from whatifs import eleven as EL
    return {"NARRATOR": EL.short_voice() or EL.DEFAULT_VOICE, **{f["id"]: SS.CAST[f["voice"]] for f in st["figures"] if f["voice"]}}

def _units(st):
    from whatifs.voice import Unit
    out = []
    for k, b in enumerate(st["beats"], 1):
        for l in b["lines"]: u = Unit(l["say"], speaker=l["who"], beat=k, direction=l["tone"]); u.mark = MARKS.get(l["tone"], ""); out.append((u, bool(l.get("spare"))))
    return out

def _part(secs, mine, lead, tail):
    """One run of shots without a silence in it: (its lines' starts, its shots' lengths). A line begins on the shot it belongs to when there is room; else one follows the other, and the shots get longer together."""
    n, m, plan = len(mine), len(secs), sum(secs)
    def place(on_shot):
        out, e = [], 0.0
        for i, (_q, who, d) in enumerate(mine):
            at = e + (0.0 if not i else SAME_S if who == mine[i - 1][1] else OTHER_S)
            if on_shot or not i: at = max(at, sum(secs[:i * m // n]) + lead)
            out.append(at); e = at + d
        return out, e + tail if n else tail if tail > TAIL_S else 0.0
    out, need = place(True)
    if need > plan: out, need = place(False)
    return out, [x * max(1.0, need / plan) for x in secs]

def lay(st, lines, left_out=(), share=1.0):
    """THE CLOCK: ({line: its start}, [{beat, start, end} a shot], total). lines = [(beat, speaker, seconds)] in the story's order. A shot lasts as planned, or as long as its words need; before the shot that a silence stands
    in front of, nobody speaks for its half second. share = how much of the planned time without words is kept."""
    starts, clock, t, beats, still = {}, [], 0.0, st["beats"], SS.SILENCE_S + 0.03
    for k, b in enumerate(beats, 1):
        mine = [(i, w, d) for i, (q, w, d) in enumerate(lines) if q == k and i not in left_out]; secs = [float(x["seconds"]) * share for x in b["shots"]]; n, m = len(mine), len(secs); cut = max(0, b["sound"]["silence"] - 1)
        end = still if k < len(beats) and beats[k]["sound"]["silence"] == 1 else TAIL_S; lead = FIRST_S if k == 1 else LEAD_S
        if cut:      # the words before the silence, and the words after it
            a = min(n, max(1, round(n * cut / m))) if n > 1 else int(n == 1 and lead + mine[0][2] + still <= sum(secs[:cut]))
            runs = [(secs[:cut], mine[:a], lead, still), (secs[cut:], mine[a:], LEAD_S, end)]
        else: runs = [(secs, mine, lead, end)]
        for run in runs:
            at, real = _part(*run)
            for (i, _w, _d), x in zip(run[1], at): starts[i] = t + x
            for x in real: clock.append({"beat": k, "start": SS.frame(t), "end": SS.frame(t + x)}); t += x
            t = clock[-1]["end"]
    return starts, clock, t

def speak(st, ep, wd):
    """The story spoken: {"wav", "timeline", "seconds", "clock", "secs", "left_out"}, the timeline as voice.narrate writes it (one unit a line, a time for every word). Raises voice.NewVoiceOnce when the voice cannot
    speak now: the Short keeps its story and is voiced again later."""
    from whatifs import eleven as EL, looks as LK, voice as V, voiceq as VQ
    us = _units(st); units = [u for u, _s in us]; kind = (LK.VOICE_KINDS.get(LK.voice_pick()[0]) or ("", "v4"))[1] or "v4"
    with EL.forcing("eleven", kind):
        if not EL.wanted(short=True): raise V.NewVoiceOnce("the Shorts' voice could not speak: no key, or the month's ElevenLabs money of its plan is used up")
        try: be = EL.ElevenBackend(voices(st), episode=f"{ep}|short", take=True); be.figures = {f["id"] for f in st["figures"]}; be.prime(units)
        except Exception as e:
            from whatifs.core import scrub
            raise V.NewVoiceOnce(f"the Shorts' voice could not speak: {scrub(e)[:160]}") from e
    parts, words = [], []; level = {w: VQ.take_gain([V._trim(np.asarray(be.parts[i], np.float32)) for i, u in enumerate(units) if u.speaker == w]) for w in {u.speaker for u in units}}      # each speaker levelled as one: a whisper stays a whisper
    for i, u in enumerate(units):
        a, w = be.take(i, u); a, lead = V._trim(a, info=True); parts.append(VQ.limiter(a * np.float32(10 ** ((level[u.speaker] or 0.0) / 20)), V.SR, S("VOICE_PEAK_DBFS", float)))
        words.append([(x["w"], max(0.0, x["s"] - lead), max(0.0, x["e"] - lead)) for x in w])
    said = [(u.beat, u.speaker, len(a) / V.SR) for u, a in zip(units, parts)]; spare = [i for i, (_u, s) in enumerate(us) if s]
    for share, out in ((1.0, []), (0.95, []), (0.9, []), (0.9, spare), (0.8, spare)):      # too long: the wordless moments a little shorter, then the spare line, then shorter still
        starts, clock, total = lay(st, said, out, share)
        if total <= ST.LEN_S[1]: break
    raw = np.zeros(int(round(total * V.SR)), np.float32); rows = []
    for i, u in enumerate(units):
        if i in out: continue
        a = starts[i]; n = int(a * V.SR); x = parts[i][:max(0, len(raw) - n)]; raw[n:n + len(x)] += x; e = a + len(x) / V.SR; was = rows[-1]["end"] if rows else 0.0
        rows.append({"i": len(rows), "text": u.text, "tag": "none", "speaker": u.speaker, "speed": 1.0, "curve": [], "show": [], "start": round(a, 3), "end": round(e, 3), "words": [{"w": w, "s": round(a + s, 3), "e": round(min(e, a + z), 3)} for w, s, z in words[i]],
                     "pause_before": round(a - was, 3), "pause_before_reasons": ["direction"], "pause_after": 0.0, "pause_after_reasons": [], "beat": u.beat - 1, "direction": u.direction, "stress": "", "loud": 0})
    os.makedirs(wd, exist_ok=True); base = os.path.join(wd, "voice"); V._write_wav(base + "_raw.wav", raw, V.SR); V._master(base + "_raw.wav", base + ".wav"); os.remove(base + "_raw.wav")
    tl = {"style": "story", "humanized": True, "duration": round(total, 3), "units": rows, "engine": "eleven", "engine_note": "", "align": be.align, "tts_stats": be.stats, "eleven_voices": dict(be.spk), "eleven_notes": list(be.notes), "voice_fallback": []}
    with open(base + "_timeline.json", "w", encoding="utf-8", newline="\n") as f: json.dump(tl, f, indent=1)
    log(f"Short {ep}: {len(rows)} lines in {len(be.spk)} voices, {total:.1f} s" + (f"; left out for its length: {'; '.join(units[i].text for i in out)}" if out else ""), "INFO", ep)
    return {"wav": base + ".wav", "timeline": tl, "seconds": round(total, 3), "clock": clock, "secs": [round(c["end"] - c["start"], 3) for c in clock], "left_out": out}
