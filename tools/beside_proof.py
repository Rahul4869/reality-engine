"""THE PROOF OF THE TWO LOOKS BESIDE REAL HITS (besidehit.look and besidehit.shelf), by hand and never by a clock. See docs/CURRENT/SYSTEM.md."""
# it asks a real model and costs rupees.
# python -m tools.beside_proof film OURS.mp4 VIDEO_ID LENGTH_S   a known long hit beside a weak film of ours: both places, then our film with a standing picture in its first five seconds, then two equal copies. Four looks.
# python -m tools.beside_proof cover OUR_COVER.jpg               ten hits beside ten flops of the same channels, then our cover beside itself washed out to grey. Eleven looks.
# Each says its price first and asks nothing above --most RUPEES. Its last line is PASS or FAIL with what was missed.
from __future__ import annotations
import argparse, os, subprocess, sys, tempfile

PAIRS, NEED = 10, 7


def _ff(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True, timeout=600)


def film(path, vid, length, wd, ask=None):
    """[what was missed]; [] = the look sees the hit, the planted fault and the two equal films as they are."""
    from whatifs import besidehit as BH
    h = {"video_id": vid, "title": "", "link": BH._url(vid), "length_s": length}; small = os.path.join(wd, "ours.mp4"); still = os.path.join(wd, "still.mp4"); missed = []
    _ff("-i", path, "-t", BH.OPEN_S, "-vf", "scale=-2:480", "-c:v", "libx264", "-preset", "veryfast", "-b:v", "500k", "-c:a", "aac", "-ac", 1, small)
    _ff("-i", small, "-vf", "select='gte(t,5)',setpts=PTS-STARTPTS,tpad=start_duration=5:start_mode=clone", "-c:v", "libx264", "-preset", "veryfast", "-b:v", "500k", "-c:a", "copy", still)
    our = [(small, 0.0, float(BH.OPEN_S))]
    def said(clip, mine, other=None): return BH.read(BH.compare(clip, h, mine, "proof", ask, other=other), mine, our, h)
    for mine in "AB":
        got = said(small, mine); print(f"ours as film {mine}: {got}")
        if not got or got["start"] != "hit": missed.append(f"the hit did not win while ours stood as film {mine}")
    got = said(still, "A", other=small); print(f"planted standing picture: {got}"); bad = next((f for f in (got or {}).get("faults") or [] if f["part"] == "start"), None)
    if not bad or bad["second"] > 5: missed.append("the standing picture of the first five seconds was not named there")
    got = said(small, "B", other=small); print(f"two equal copies: {got}")
    if not got or got["faults"]: missed.append("two equal copies gave a fault")
    return missed


def pairs():
    """[(hit row, flop row)]: of each watched channel its best and its weakest long film of the last months, the clearest channels first."""
    from whatifs import besidehit as BH
    from whatifs.core import now_utc
    by = {}
    for c in BH._candidates(now_utc()):
        if c.get("length_s", 0) > 180 and c.get("views") and c.get("channel_id"): by.setdefault(c["channel_id"], []).append(c)
    got = [(max(v, key=lambda c: c["views"]), min(v, key=lambda c: c["views"])) for v in by.values() if len(v) > 1]
    return sorted((x for x in got if x[0]["views"] >= 5 * x[1]["views"]), key=lambda x: x[0]["views"] / x[1]["views"], reverse=True)


def cover(ours, ask=None, lot=None):
    """[what was missed]; [] = a hit is tapped before a flop of its channel in seven of ten, and our cover before itself washed out."""
    from PIL import Image, ImageEnhance
    from whatifs import besidehit as BH, direction as DIR, models as M
    others = BH.shelf_others(); missed = []; won = n = 0
    if len(others) < BH.SHELF_LEAST: return ["too few real covers could be had"]
    def better(a, b, key):
        """Is a tapped before b on one board?"""
        m = len(others) + 2; places = BH._places(f"proof{key}", m, 2)      # nothing of a proof is kept in the Sheet: it is asked anew each time
        ans = (ask or M.ask_vision)(DIR.head(BH.SHELF_SYSTEM), "You are the film's viewer. " + BH.SHELF_ASK % m, [BH._shelf_board([a, b], others, places)], episode="proof"); said = [BH._shelf_read(ans, at, m) for at in places]
        return None if None in said else BH.shelf_score(said[0]) > BH.shelf_score(said[1])
    for k, (hit, flop) in enumerate(lot if lot is not None else pairs()):
        if n == PAIRS: break
        a, b = BH._shelf_thumb(hit["video_id"]), BH._shelf_thumb(flop["video_id"])
        if a is None or b is None: continue
        n += 1; got = better((a, hit["title"]), (b, flop["title"]), k); won += bool(got); print(f"pair {n}: {'the hit' if got else 'no answer' if got is None else 'the flop or neither'}")
    if won < NEED: missed.append(f"the hit was tapped first in {won} of {n}, {NEED} of {PAIRS} are asked for")
    with Image.open(ours) as im: good = im.convert("RGB").resize(BH.SHELF_TILE)
    grey = ImageEnhance.Contrast(ImageEnhance.Color(good).enhance(0.1)).enhance(0.35)
    if not better((good, "t"), (grey, "t"), "grey"): missed.append("our cover was not tapped before itself washed out to grey")
    return missed


def main(argv=None):
    from whatifs import besidehit as BH, storyrun as STR
    a = argparse.ArgumentParser(); a.add_argument("what", choices=("film", "cover")); a.add_argument("files", nargs="+"); a.add_argument("--most", type=float, default=0.0); a = a.parse_args(argv)
    need = 4 * BH.inr() if a.what == "film" else (PAIRS + 1) * STR.look_inr(); print(f"this proof costs Rs {need:.2f} at most")
    if need > a.most: print(f"REFUSED: --most is Rs {a.most:g}; nothing was asked"); return 2
    with tempfile.TemporaryDirectory() as wd: missed = film(a.files[0], a.files[1], int(a.files[2]), wd) if a.what == "film" else cover(a.files[0])
    print("PASS" if not missed else "FAIL: " + "; ".join(missed)); return 1 if missed else 0


if __name__ == "__main__": sys.exit(main())
