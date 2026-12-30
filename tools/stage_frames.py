"""Three standard frames of the stage, drawn and compared with the kept ones, so that a change which alters every picture is red by itself. See docs/CURRENT/SYSTEM.md."""
# 27 Dec 2026: a remark in the middle of a line of paper.js took the background, the light and the ink's width of EVERY scene with it, and 69 tests stayed green, because none looked at a picture.
# Compared with tests/fixtures/stage_frames: the mean difference, the share of the picture that changed, and the ink.
USE = """python tools/stage_frames.py check [FOLDER]     draws, compares, says which frame changed (FOLDER = keeps the large pictures too)
python tools/stage_frames.py renew [FOLDER]     the ONLY way the kept ones are written anew: after a change of the look that was looked at and meant"""
import json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
KEPT, SMALL, SIZE = os.path.join(ROOT, "tests", "fixtures", "stage_frames"), (96, 54), (960, 540)
MEAN_MOST, SHARE_MOST, INK_MOST = 3.0, 0.06, 0.20      # of 255; of the small picture's points, those off by more than FAR; the ink's share against the kept one's
FAR, DARK = 24, 40


def _p(who, spot, action, faces, face, holds=None): return {"person": who, "spot": spot, "to_spot": None, "action": action, "target": None, "faces": faces, "face": face, "holds": holds}
def _row(place, light, size, on, who, things=()):
    return {"line": 0, "word": 0, "kind": "scene", "place": place, "set": place, "light": light, "camera": {"view": "front", "on": on, "size": size, "move": "still"}, "who": who, "things": list(things), "insert": None, "beats": [], "wants": "", "sound": "", "crowd": []}
FRAMES = {"family_day": _row("livingroom", "day", "waist", "all", [_p("hero", "talk_l", "talk", "father", "calm"), _p("father", "talk_r", "listen", "hero", "sad")]),
          "kitchen_night": _row("kitchen", "night", "whole", "hero", [_p("hero", "back", "idle", "you", "surprised", "cup")]),
          "street_day": _row("street", "day", "whole", "hero", [_p("hero", "d", "idle", "you", "happy")])}
AT = 20      # the frame of the scene that is drawn


def draw(name):
    """One standard frame as the stage's own runner draws it (comicstage.run_draw). Raises comicstage.NotDrawn where node, three.js or a browser is missing."""
    from PIL import Image
    from whatifs import comicstage as CG
    clock = {"words": [{"w": "", "t0": 0.0, "t1": 2.0}], "lines": [{"first": 0, "last": 0, "who": ""}]}
    with tempfile.TemporaryDirectory(prefix="frame_") as tmp:
        sheet = os.path.join(tmp, "paper.json"); out = os.path.join(tmp, "frames")
        paper = CG.paper([FRAMES[name]], clock, 0)
        paper.update(out_fps=paper["fps"], out_frames=paper["frames"])      # RULES 19: one instant whatever STAGE_OUT_FPS says (the tests set 25, the cell ships 60: frame 20 was another moment of the same film)
        with open(sheet, "w", encoding="utf-8", newline="\n") as f: json.dump(paper, f)
        CG.run_draw(sheet, out, AT, AT + 1, procs=1, limit=600, size=SIZE)
        with Image.open(os.path.join(out, f"f{AT:05d}.jpg")) as im: return im.convert("RGB")


def small(im):
    from PIL import Image
    return im.convert("RGB").resize(SMALL, Image.BOX)


def ink(im):
    """The share of the picture that is as dark as the ink line."""
    h = im.convert("L").histogram(); return sum(h[:DARK]) / max(sum(h), 1)


def compare(name, im, kept, kept_ink):
    """[] or what changed in this frame, in words."""
    a, b = small(im).tobytes(), kept.convert("RGB").tobytes(); d = [abs(x - y) for x, y in zip(a, b)]
    mean = sum(d) / len(d); share = sum(max(d[i:i + 3]) > FAR for i in range(0, len(d), 3)) / (len(d) / 3); now = ink(im); off = abs(now - kept_ink) / max(kept_ink, 0.001); F = []
    if mean > MEAN_MOST or share > SHARE_MOST: F.append(f"its colours or its shapes: {mean:.1f} of 255 in the mean (at most {MEAN_MOST:g}), {share:.0%} of the picture (at most {SHARE_MOST:.0%})")
    if off > INK_MOST: F.append(f"its ink: {now:.2%} of the picture, {kept_ink:.2%} before (at most {INK_MOST:.0%} apart)")
    return [f"THE STANDARD FRAME {name} CHANGED: {'; '.join(F)}. A change of the look that was meant and looked at: python tools/stage_frames.py renew"] if F else []


def kept(name):
    from PIL import Image
    with open(os.path.join(KEPT, "ink.json"), encoding="utf-8") as f: k = json.load(f)[name]
    with Image.open(os.path.join(KEPT, f"{name}.png")) as im: return im.convert("RGB"), k


def main(what, folder=""):
    got, inks = [], {}
    for name in FRAMES:
        im = draw(name)
        if folder: os.makedirs(folder, exist_ok=True); im.save(os.path.join(folder, f"{name}.jpg"), quality=92)
        if what == "renew": os.makedirs(KEPT, exist_ok=True); small(im).save(os.path.join(KEPT, f"{name}.png")); inks[name] = round(ink(im), 5)
        else: got += compare(name, im, *kept(name))
    if what == "renew":
        with open(os.path.join(KEPT, "ink.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(inks, f, indent=1); f.write("\n")
        print("the kept frames are written anew:", inks)
    else: print("\n".join(got) or "the three standard frames are as they were")
    return got


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("check", "renew"): sys.exit(USE)
    from whatifs import comicstage as CG
    try: sys.exit(1 if main(sys.argv[1], *sys.argv[2:3]) else 0)
    except CG.NotDrawn as x: print(f"NOT CHECKED: {x}"); sys.exit(2)
