"""By hand only, paid (about Rs 4, never over Rs 15): does the real chooser name a scene nobody can follow without the film, and is a smeared hand found? See docs/CURRENT/SYSTEM.md."""
import os, subprocess, sys

VAGUE = ("He gives it back to her, as she had said.", "So that was the third one, and it was worse than the two before.", "Because of what happened there she cannot keep it now.", "He knows what it means when it does that.")      # the plant: invented lines that lean on a film nobody saw
MOST_INR = 15.0


def planted(script, c):
    """The film's words with one scene's lines exchanged for lines that cannot be understood alone."""
    lines = [dict(l) for l in script["lines"]]
    for n, k in enumerate(range(c["i"], c["j"] + 1)): lines[k] = {**lines[k], "say": VAGUE[n % len(VAGUE)], "seen": ""}
    return {**script, "lines": lines}


def smear(path, out, at, secs=2.0):
    """The picture with a patch in its middle melted for `secs` seconds from second `at`: the stand-in for a hand that goes wrong."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-filter_complex", f"[0:v]split[a][b];[b]crop=iw*.4:ih*.25:iw*.3:ih*.4,rotate=2.4:fillcolor=pink,boxblur=12:2[c];[a][c]overlay=W*.3:H*.4:enable='between(t,{at},{at + secs})'[v]", "-map", "[v]", "-an", out], check=True, timeout=600); return out


def main(lid, ep, wd="told_proof"):
    from whatifs import comicfilm as CF, scenecut as SC, scenemend as MEND, setfilm as SF
    os.makedirs(wd, exist_ok=True); before = CF._had(lid)
    for what in ("script", "voice", "film"): SF._back({"id": lid}, wd, what)
    SF._back({"id": ep}, wd, "silent"); script, voice = SC._load(os.path.join(wd, "script.json")), SC._load(os.path.join(wd, "voice.json"))
    cands = SC.pick_scenes(script, voice, n=3, learned=[]); got = SC.look_pick(planted(script, cands[0]), voice, cands, lid, limit=3, film=os.path.join(wd, "film.mp4"))
    bad = next((c for c in got if c["i"] == cands[0]["i"]), {}); found = bool(bad.get("missing")) and bad.get("alone") is False; good = any(c.get("alone") is True for c in got)
    silent = os.path.join(wd, "silent.mp4"); secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", silent], capture_output=True, text=True).stdout)
    spots = MEND.where(smear(silent, os.path.join(wd, "smeared.mp4"), 10.0), secs, "", lid, lambda inr: CF._had(lid) - before + inr <= MOST_INR); seen = any(8.5 <= s <= 13.5 for s in spots)
    print(f"planted scene named: {found}; a good scene passes: {good}; the smear found: {seen}; cost Rs {CF._had(lid) - before:.2f}"); return 0 if found and good and seen else 1


if __name__ == "__main__": sys.exit(main(*sys.argv[1:3]))
