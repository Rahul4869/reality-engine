"""By hand only, paid (about Rs 4, never over Rs 15): does the real chooser name a scene nobody can follow without the film, and is a smeared hand found? See docs/CURRENT/SYSTEM.md."""
import os, subprocess, sys

VAGUE = ("He gives it back to her, as she had said.", "So that was the third one, and it was worse than the two before.", "Because of what happened there she cannot keep it now.", "He knows what it means when it does that.")      # the plant: invented lines that lean on a film nobody saw
MOST_INR = 15.0
BOOK = "TOLD-PROOF"      # its rupees stand under this name: the film that is read pays nothing


def planted(script, c):
    """The film's words with one scene's lines exchanged for lines that cannot be understood alone."""
    lines = [dict(l) for l in script["lines"]]
    for n, k in enumerate(range(c["i"], c["j"] + 1)): lines[k] = {**lines[k], "say": VAGUE[n % len(VAGUE)], "seen": ""}
    return {**script, "lines": lines}


def upright(film, out, t0, secs):
    """The middle of the film's picture for these seconds, upright and without sound: what a Short's own silent picture is."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.3f}", "-i", film, "-t", f"{secs:.3f}", "-vf", "crop=ih*9/16:ih,scale=720:1280", "-an", out], check=True, timeout=600); return out


def smear(path, out, at, secs=2.0):
    """The picture with a patch in its middle melted for `secs` seconds from second `at`: the stand-in for a hand that goes wrong."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-filter_complex", f"[0:v]split[a][b];[b]crop=iw*.4:ih*.25:iw*.3:ih*.4,rotate=2.4:fillcolor=pink,boxblur=12:2:6:2[c];[a][c]overlay=W*.3:H*.4:enable='between(t,{at},{at + secs})'[v]", "-map", "[v]", "-an", out], check=True, timeout=600); return out


def main(lid, wd="told_proof"):
    """0 = all three seen, 1 = one of them missed, 2 = no answer came, so nothing is proven. Prints yes or no, counts and rupees alone: the log is public."""
    from whatifs import comiccheck as CC, comicfilm as CF, scenecut as SC, models as M, scenemend as MEND, setfilm as SF
    os.makedirs(wd, exist_ok=True); before = CF._had(BOOK); at = lambda n: os.path.join(wd, n); cost = lambda: CF._had(BOOK) - before
    for what in ("script", "voice", "film"): SF._back({"id": lid}, wd, what)
    if not all(os.path.isfile(at(n)) for n in ("script.json", "voice.json", "film.mp4")): print("NOTHING TO READ: the film's script, voice or picture is not kept; cost Rs 0.00"); return 2
    script, voice = SC._load(at("script.json")), SC._load(at("voice.json")); cands = SC.pick_scenes(script, voice, n=3, learned=[])
    if len(cands) < 2: print(f"NOTHING TO READ: {len(cands)} scenes can be cut of it, two are needed; cost Rs 0.00"); return 2
    said = []
    def reads(*a, **k): said.append(M.ask_vision(*a, **k)); return said[-1]
    got = SC.look_pick(planted(script, cands[0]), voice, cands, BOOK, limit=3, film=at("film.mp4"), see=reads)
    if not got or any(c.get("unjudged") for c in got): print(f"NO ANSWER: nobody read the scenes; cost Rs {cost():.2f}"); return 2
    told = MEND.told_of(said[-1], len(cands)) if said and isinstance(said[-1], dict) else {}      # what was said of each, also of one it did not pick
    if not told: print(f"NO ANSWER: nobody told the scenes back with their pictures; cost Rs {cost():.2f}"); return 2
    bad = told.get(0, {}); found = bool(bad.get("missing")) and bad.get("alone") is False; good = any(t.get("alone") is True for k, t in told.items() if k)
    secs = min(30.0, cands[0]["t1"] - cands[0]["t0"]); pic = smear(upright(at("film.mp4"), at("silent.mp4"), cands[0]["t0"], secs), at("smeared.mp4"), 10.0)
    heard, see = [], CC._see
    def seeing(*a, **k): heard.append(CC.read_look(x := see(*a, **k), "still", CC.STILLS) is not None); return x
    CC._see = seeing
    try: spots = MEND.where(pic, secs, "", BOOK, lambda inr: cost() + inr <= MOST_INR)
    finally: CC._see = see
    chose = f"planted scene named: {found}; a good scene passes: {good}"
    if not any(heard): print(f"{chose}; the smear: NO ANSWER; cost Rs {cost():.2f}"); return 2
    seen = any(8.5 <= s <= 13.5 for s in spots); print(f"{chose}; the smear found: {seen} ({len(spots)} places named); cost Rs {cost():.2f}"); return 0 if found and good and seen else 1


if __name__ == "__main__": sys.exit(main(sys.argv[1]))
