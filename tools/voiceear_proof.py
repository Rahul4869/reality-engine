"""The planted proof of the ear on the narrator (whatifs/voiceear.py), with the real seller and the real listener. See docs/CURRENT/SYSTEM.md."""
# python -m tools.voiceear_proof [go] [FOLDER]. Without "go" it only says what it would cost. FOLDER = an earlier run's own takes (true, glad, other, each with voice.wav and voice_timeline.json): nothing is spoken again, only the two hearings are paid.
# A made-up story of eight passages is spoken once as a film's voice is. Three faults are planted in the joined take: a death told with delight (that passage spoken again with the wrong feeling), one word cut out of the
# sound, one word said as another (that passage spoken again with the other word). It passes when the ear names all three and at most one good passage beside them, and when the same take without the plants has at most one.
import json, os, sys, tempfile
import numpy as np
from whatifs import comicfilm as CF, eleven as EL, storyvoice as SV, voiceear as VE

LINES = [dict(say=s, who="", tone=t, hold=0.5) for s, t in (
    ("The lighthouse on Carrow Rock had burned for ninety years without going out once.", "sure"), ("On the night it went dark, four ships were already between the rocks.", "urgent"),
    ("My father took the small boat. He never came back, and we buried an empty coat.", "troubled"), ("In the morning I climbed the tower, and somebody had locked the lamp room from inside.", "afraid"),
    ("I broke the door with an iron bar, and the cold that came out smelled of deep water.", "afraid"), ("Behind the glass stood the sea itself, as high as the roof, and it was waiting.", "awed"),
    ("It offered me one trade: the light for the drowned men, all of them, before sunrise.", "stunned"), ("I put my hand on the switch, and I turned the lighthouse off for ever.", "defiant"))]
DEATH, CUT, OTHER = 2, (4, "iron"), (6, "drowned", "forgotten")      # the passage told with delight; the word cut out of the sound; the word said as another

def price(had=""):
    secs = sum(len(l["say"].split()) for l in LINES) / 2.4
    return round(2 * VE.hearing_inr(secs, 1500) + (0 if had else 1) * (CF.letters_inr(LINES) + CF.letters_inr([LINES[DEATH]]) + CF.letters_inr([LINES[OTHER[0]]])), 1)

def spoken(lines, wd, anew=0):
    import soundfile as sf
    if os.path.exists(os.path.join(wd, "voice_timeline.json")):
        with open(os.path.join(wd, "voice_timeline.json"), encoding="utf-8") as f: d = json.load(f)
        x, r = sf.read(os.path.join(wd, "voice.wav"), dtype="float32"); return x, r, d.get("units") or d["timeline"]["units"]
    with CF._more_voices(): v = SV.speak(dict(CF._story(lines), power="MYSTERY"), "EARPROOF", wd, anew=anew)
    x, r = sf.read(v["wav"], dtype="float32"); return x, r, v["timeline"]["units"]

def run(had=""):
    import soundfile as sf
    wd = had or tempfile.mkdtemp(); x, r, units = spoken(LINES, os.path.join(wd, "true")); glad = [dict(LINES[DEATH], tone="delighted")]; other = [dict(LINES[OTHER[0]], say=LINES[OTHER[0]]["say"].replace(OTHER[1], OTHER[2]))]
    bad, mine = x, units
    for n, lines, to in ((DEATH, glad, "glad"), (OTHER[0], other, "other")):
        y, r2, new = spoken(lines, os.path.join(wd, to)); bad, mine = VE.put_in(bad, r, mine, mine[n]["passage"], y, r2, new)
    w = next(w for w in mine[CUT[0]]["words"] if VE._norm(w["w"]) == CUT[1]); bad = bad.copy(); bad[int(w["s"] * r):int(w["e"] * r)] = 0
    said = {}
    for name, wave, us in (("planted", bad, mine), ("good", x, units)):
        wav = os.path.join(wd, name + ".wav"); sf.write(wav, wave, r)
        T = VE.takes([dict(u, line=i, who="", take=f"0.{u['passage']}") for i, u in enumerate(us)], LINES); unsure = VE.doubts(wav, T); said[name] = VE.read(VE._ask(VE.SYSTEM, VE.sheet(T, unsure), wav, "EARPROOF", None), T, unsure)
        gone = VE.gaps(wave, r, T); said[name] = None if said[name] is None else [o for o in said[name] if o["n"] not in gone] + [{"n": n, "fault": "swallowed", "words": " ".join(w)} for n, w in gone.items()]      # as a film does it: what is measured needs no ear
        print(name, "the free reader doubts:", unsure, "| cut out of the sound, measured:", gone, "| all named:", said[name])
    want = {DEATH + 1, CUT[0] + 1, OTHER[0] + 1}; got = {o["n"] for o in said["planted"] or []}
    ok = want <= got and len(got - want) <= 1 and said["good"] is not None and len(said["good"]) <= 1
    print(f"planted faults named: {len(want & got)} of 3; good passages named beside them: {len(got - want)}; in the good take: {len(said['good'] or []) if said['good'] is not None else 'no answer'} -> {'PASSED' if ok else 'NOT PASSED'}"); return ok

if __name__ == "__main__":
    had = next((a for a in sys.argv[1:] if a != "go"), "")
    if had and not all(os.path.exists(os.path.join(had, d, "voice_timeline.json")) for d in ("true", "glad", "other")): sys.exit("its takes are not all there: nothing was asked")
    if "go" in sys.argv[1:]: sys.exit(0 if run(had) else 1)
    print(f"about Rs {price(had):g}; nothing was bought")
