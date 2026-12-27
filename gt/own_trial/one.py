"""One moment, plain and with its scene, only the scene(s) it lies in; one sheet, side by side, side at random.
Usage: one.py ROWS ANSWERDIR NAME OUTDIR"""
import os, secrets, subprocess, sys, tempfile
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.join(os.getcwd(), "gt"))
from PIL import Image, ImageDraw, ImageFont
import own_try as T
from whatifs import ownscene as OW, comicstage as CG, comicshots as CS, stagerows as SR


def grab(film, t, w, h, tmp, tag):
    p = os.path.join(tmp, f"{tag}.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(t, 0):.3f}", "-i", film, "-frames:v", "1", "-vf", f"scale={w}:{h}", p], check=True, timeout=120)
    return Image.open(p).convert("RGB").copy()


def clip(rows, clock, grp, path):
    sp = CS.spans(rows, clock, SR.FPS)
    mine = [k for k, g in enumerate(CG.scenes(rows)) if set(g) & set(grp)]
    parts = []
    for k in mine:
        part = f"{path}.s{k}.mp4"
        CG._draw_scene(CG.paper(rows, clock, k, SR.FPS), part, None)
        if os.path.isfile(part[:-4] + ".json"):
            print("drawer notes:", open(part[:-4] + ".json", encoding="utf-8").read()[:600])
        parts.append(part)
    lst = path + ".txt"
    with open(lst, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(f"file '{os.path.abspath(x)}'\n" for x in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-an", path], check=True, timeout=300)
    start = sp[CG.scenes(rows)[mine[0]][0]][0]
    return (sp[grp[0]][0] - start) / SR.FPS, (sp[grp[-1]][1] - start) / SR.FPS


def main(rows_path, answerdir, name, outdir):
    rows, lines, clock, paper = T.load(rows_path)
    m = [x for x in OW.pick(rows, lines, clock, paper) if x["name"] == name][0]
    js = OW.clean(T.answer_for(answerdir, name))
    grp = m["rows"]
    own_rows = [dict(r, own=name) if i in grp else r for i, r in enumerate(rows)]
    said = dict(clock, said=lines)
    os.makedirs("work", exist_ok=True)
    os.makedirs(os.path.join(outdir, "big"), exist_ok=True)
    plain, own = f"work/{name}_plain.mp4", f"work/{name}_own.mp4"
    a, b = clip(rows, said, grp, plain)
    try:
        OW.lay({name: js}, OW.STAGE)
        clip(own_rows, said, grp, own)
    finally:
        OW.clear(OW.STAGE)
    hit = m.get("hit") or 0.0
    print(f"{name}: hit {hit:.2f} s, local window {a:.2f}-{b:.2f}")
    try:
        font = ImageFont.truetype(os.path.join("fonts", "Inter-Bold.ttf"), 28)
    except Exception:
        font = ImageFont.load_default()
    with tempfile.TemporaryDirectory() as tmp:
        times = [min(max(t, 0.0), b - 0.04) for t in (a + hit + 0.3, (a + b) / 2, b - 0.24)]
        mid = (a + b) / 2
        strip = [min(max(mid - 0.75 + i / 6, a), b - 0.04) for i in range(9)]
        sides = [("scene", own), ("plain", plain)] if secrets.randbelow(2) else [("plain", plain), ("scene", own)]
        W, gap = 640, 24
        sheet = Image.new("RGB", (W * 2 + gap, 44 + 3 * 364 + 40 + 3 * 124), (30, 30, 30))
        d = ImageDraw.Draw(sheet)
        for c, (_kind, film) in enumerate(sides):
            x, letter = c * (W + gap), "AB"[c]
            d.text((x + 8, 6), f"{name}  side {letter}", fill=(255, 255, 0), font=font)
            for i, t in enumerate(times):
                sheet.paste(grab(film, t, 640, 360, tmp, f"{letter}s{i}"), (x, 44 + i * 364))
                grab(film, t, 1280, 720, tmp, f"{letter}b{i}").save(os.path.join(outdir, "big", f"{name}_{letter}_{i}.jpg"), quality=88)
            y0 = 44 + 3 * 364
            d.text((x + 8, y0 + 4), "middle, 6 frames a second", fill=(220, 220, 220), font=font)
            for i, t in enumerate(strip):
                sheet.paste(grab(film, t, 212, 119, tmp, f"{letter}t{i}"), (x + (i % 3) * 214, y0 + 40 + (i // 3) * 124))
        sheet.save(os.path.join(outdir, f"sheet_{name}.jpg"), quality=90)
    with open(os.path.join(outdir, f"key_{name}.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{name}: A={sides[0][0]} B={sides[1][0]}\n")


if __name__ == "__main__":
    main(*sys.argv[1:5])
