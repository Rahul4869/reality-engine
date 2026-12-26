"""Not part of the commit: eight made-up kitchen shots drawn upright (the module's own road) and wide, for the eye."""
import copy, json, os, subprocess, sys
sys.path.insert(0, "."); os.environ.setdefault("WI_FAKE", "1")
from PIL import Image, ImageDraw
from whatifs import comicstage as CG, scenecut as SC

os.makedirs("out/up", exist_ok=True); FPS, L = 25, 50


def who(person, spot, action="idle", faces="you", face="calm", to=None, target=None):
    return {"person": person, "spot": spot, "to_spot": to, "action": action, "target": target, "faces": faces, "face": face, "holds": None}


def shot(k, on, size, people, move="still", things=(), insert=None, kind="scene"):
    return {"line": 0, "word": 0, "kind": kind, "place": "kitchen", "set": "kitchen", "light": "day", "camera": {"view": "front", "on": on, "size": size, "move": move}, "who": people,
            "things": list(things), "insert": insert, "beats": [], "wants": "", "sound": "", "row": k, "from": k * L, "to": (k + 1) * L}


shots = [
    shot(0, "all", "waist", [who("hero", "left", "talk", "nina"), who("nina", "right", "listen", "hero", "surprised")]),
    shot(1, "nina", "face", [who("hero", "left", "listen", "nina"), who("nina", "right", "talk", "hero", "happy")]),
    shot(2, "hero", "waist", [who("hero", "back_left", "walk", "you", "happy", to="front"), who("nina", "right", "idle", "hero")]),
    shot(3, "all", "whole", [who("hero", "back_left", "idle", "nina"), who("nina", "front", "point", "hero", "angry", target="hero")]),
    shot(4, "fridge", "thing", [], things=()),
    shot(5, "nina", "whole", [who("hero", "back", "idle", "nina"), who("nina", "right", "jump", "you", "laugh")]),
    shot(6, "", "waist", [], insert={"what": "number", "text": "11", "with": "clock"}, kind="insert"),
    shot(7, "", "waist", [], insert={"what": "note", "text": "ONE RULE"}, kind="insert"),
]
SAY = ["So who will pour the tea now", "The cat will and it does it well", "Then I will walk over to the table", "You said the kettle could not fly", "Look at the door of the fridge",
       "It flies it really truly flies", "Eleven times before the clock strikes", "There is only one rule here"]
said, units = [], []
for k, text in enumerate(SAY):
    w = text.split(); a = k * L / FPS + 0.1; d = 1.7 / len(w); got = [{"w": x, "s": round(a + i * d, 3), "e": round(a + (i + 1) * d, 3)} for i, x in enumerate(w)]
    units.append({"line": k, "who": "NAR", "text": text, "start": got[0]["s"], "end": got[-1]["e"], "words": got})
    talker = next((p["person"] for p in shots[k]["who"] if p["action"] == "talk"), None)
    if talker: said += [{"who": talker, "w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]
sheet = {"fps": FPS, "place": "kitchen", "frames": len(shots) * L, "t0": 0, "shots": shots, "said": said}
total = sheet["frames"] / FPS; mids = [k * L + 30 for k in range(len(shots))]

SC.draw(copy.deepcopy(sheet), "out/up", "out/up_silent.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{30 / FPS}", "-i", "out/up_silent.mp4", "-frames:v", "1", "out/bare0.png"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total}", "out/silence.wav"], check=True)
SC.join("out/up_silent.mp4", "out/silence.wav", SC.captions(units, "out/c.ass"), "out/up.mp4", total)
for k, n in enumerate(mids):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{n / FPS:.3f}", "-i", "out/up.mp4", "-frames:v", "1", f"out/u{k}.png"], check=True)
with open("out/wide.json", "w", encoding="utf-8", newline="\n") as f: json.dump(sheet, f)
r = subprocess.run(["node", "whatifs/stage/draw.mjs", "paper=out/wide.json", "out=out/wide", "at=" + ",".join(map(str, mids))], capture_output=True, text=True)
print("wide:", (r.stdout or r.stderr).strip().splitlines()[-1][:600])
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0", "-i", "out/up.mp4", "-t", "6", "-c:v", "libx264", "-crf", "22", "out/upright_6s.mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "out/u0.png", "-vf", "null", "out/clean0.png"], check=True)
SC.cover("out/bare0.png", "What if your kettle could fly?", "out/cover.jpg")

U = [Image.open(f"out/u{k}.png").convert("RGB") for k in range(8)]
G = Image.new("RGB", (4 * 540 + 30, 2 * 960 + 10), (255, 255, 255))
for k, im in enumerate(U):
    s = im.resize((540, 960)); d = ImageDraw.Draw(s)
    d.line([(0, 90), (540, 90)], fill=(255, 0, 255)); d.line([(0, 725), (540, 725)], fill=(255, 0, 255)); d.line([(480, 0), (480, 960)], fill=(255, 0, 255))      # the free area: 180 top, 390 low, 120 right
    G.paste(s, (k % 4 * 550, k // 4 * 970))
G.save("out/up_guides.jpg", quality=90)
P = Image.new("RGB", (640 + 10 + 360, 8 * 650), (255, 255, 255))
for k, n in enumerate(mids):
    P.paste(Image.open(f"out/wide/f{n:05d}.jpg").convert("RGB").resize((640, 360)), (0, k * 650)); P.paste(U[k].resize((360, 640)), (650, k * 650))
P.save("out/stills.jpg", quality=90)
for f in ("out/up_silent.mp4", "out/silence.wav", "out/up.mp4"): os.remove(f)
for d in ("out/up", "out/wide"):
    for n in os.listdir(d):
        if n.endswith(".jpg") or n.endswith(".png"): os.remove(os.path.join(d, n))
print("done")
