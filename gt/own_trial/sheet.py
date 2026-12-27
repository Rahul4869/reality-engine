"""One sheet a moment: two columns, which side is the scene is random; key in OUTDIR/key.txt. Usage: sheet.py ROWS ANSWERDIR PLAIN.mp4 OWN.mp4 OUTDIR"""
import os, secrets, subprocess, sys, tempfile
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.join(os.getcwd(), "gt", "own_trial"))
from PIL import Image, ImageDraw, ImageFont
from whatifs import ownscene as OW
import check as C


def grab(film, t, w, h, tmp, tag):
    p = os.path.join(tmp, f"{tag}.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(t, 0):.3f}", "-i", film, "-frames:v", "1",
                    "-vf", f"scale={w}:{h}", p], check=True, timeout=120)
    return Image.open(p).convert("RGB").copy()


def main(rows_path, answerdir, plain, own, outdir):
    rows, lines, clock, result = C.check(rows_path, answerdir)
    spans, _ = OW._spans(rows, lines, clock)
    os.makedirs(os.path.join(outdir, "big"), exist_ok=True)
    try:
        font = ImageFont.truetype(os.path.join("fonts", "Inter-Bold.ttf"), 28)
    except Exception:
        font = ImageFont.load_default()
    key = []
    with tempfile.TemporaryDirectory() as tmp:
        for m, js, faults in result:
            name = m["name"]
            a, b = spans[m["rows"][0]][0], spans[m["rows"][-1]][1]
            times = [min(max(t, 0.0), max(b - 0.04, 0.0)) for t in (a + (m.get("hit") or 0.0), (a + b) / 2, max(a, b - 0.24))]
            mid = (a + b) / 2
            strip = [mid - 0.75 + i / 6 for i in range(9)]
            strip = [min(max(t, a), b - 0.04) for t in strip]
            flip = secrets.randbelow(2)
            sides = [("scene", own), ("plain", plain)] if flip else [("plain", plain), ("scene", own)]
            key.append(f"{name}: A={sides[0][0]} B={sides[1][0]}" + ("   (scene NOT laid, both sides are plain)" if faults else ""))
            W, gap = 640, 24
            sheet = Image.new("RGB", (W * 2 + gap, 44 + 3 * 364 + 40 + 3 * 124), (30, 30, 30))
            d = ImageDraw.Draw(sheet)
            for c, (_kind, film) in enumerate(sides):
                x = c * (W + gap)
                letter = "AB"[c]
                d.text((x + 8, 6), f"{name}  side {letter}", fill=(255, 255, 0), font=font)
                for i, t in enumerate(times):
                    sheet.paste(grab(film, t, 640, 360, tmp, f"{name}{letter}s{i}"), (x, 44 + i * 364))
                    big = grab(film, t, 1280, 720, tmp, f"{name}{letter}b{i}")
                    big.save(os.path.join(outdir, "big", f"{name}_{letter}_{i}.jpg"), quality=88)
                y0 = 44 + 3 * 364
                d.text((x + 8, y0 + 4), "middle, 6 frames a second", fill=(220, 220, 220), font=font)
                for i, t in enumerate(strip):
                    sheet.paste(grab(film, t, 212, 119, tmp, f"{name}{letter}t{i}"), (x + (i % 3) * 214, y0 + 40 + (i // 3) * 124))
            sheet.save(os.path.join(outdir, f"sheet_{name}.jpg"), quality=90)
            print(f"sheet_{name}.jpg: moment {a:.2f}-{b:.2f} s, rows {m['rows']}")
    with open(os.path.join(outdir, "key.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(key) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:6])
