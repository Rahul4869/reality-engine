"""The ready film of tools/livesim.py: where the pipeline cuts, zooms and measures a film with ffmpeg, a small finished file stands in its place, with the cuts of the Short's own plan as its record. See docs/CURRENT/SYSTEM.md."""
import hashlib, os, re, shutil, struct, subprocess, sys

# Kinder than the real render in one thing, said in the report: every planned cut is seen by the cut counter, nothing is ever dark, silent or torn. What stays real: every purchase before it (voice,
# pictures, clips, sounds), the looks at the pictures, the plan's own pace against the judge's gates, the cover, frame 1's light, the file's shape, length and hash.
PASSED = ("short_moving", "short_open_move", "short_scenes", "short_bed", "short_sound", "short_variety", "short_type")      # the file checks that read pixels or samples of the finished film

def standing(kit, sec):
    """A real mp4 of `sec` seconds (1080 x 1920, 30 a second, a bright picture, a tone), made once and kept."""
    sec = max(3, int(round(sec))); p = os.path.join(kit.d, f"film_{sec}.mp4")
    if not os.path.isfile(p):
        t = p + f".{os.getpid()}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=1", "-f", "lavfi", "-i", "sine=f=220:r=44100", "-t", str(sec), "-r", "30", "-c:v", "libx264", "-preset", "ultrafast",
                        "-crf", "40", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "32k", t], check=True)
        os.replace(t, p)
    return p

def install(life, job, clock, put):
    from whatifs import shorts2 as SH, filmjudge as FJ, shortab as AB, contract as CON, stranger as ST
    REC = {}                                                    # finished file -> its shots' starts and its length
    def small(img, out): shutil.copyfile(life.kit.small_clip(), out)
    def assemble(shots, clips, snd, ass, fd, out, total, grade="", lift=0.0, swell=""):
        with open(standing(life.kit, total), "rb") as f: data = f.read()
        ep = os.path.splitext(os.path.basename(out))[0]; note = (f"LIVESIM:{ep}:{float(total):.2f}:" + ",".join(f"{float(s['start']):.2f}" for s in shots) + f"|{grade[:12]}|{lift}|{len(clips)}").encode()
        if getattr(life, "special", {}).get("story"):           # a story is measured by ear as well (storyrun.heard): its own mix stands under the ready picture
            t = out + ".own.mp4"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", standing(life.kit, total), "-i", snd, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}", t], check=True)
            with open(t, "rb") as f: data = f.read()
            os.remove(t)
        with open(out, "wb") as f: f.write(data + struct.pack(">I", 8 + len(note)) + b"free" + note)
        return out
    def record(path):
        with open(path, "rb") as f: f.seek(max(0, os.path.getsize(path) - 2000)); m = re.search(rb"LIVESIM:([\w-]+):([\d.]+):([\d.,]*)\|", f.read())
        return (float(m.group(2)), [float(x) for x in m.group(3).split(b",") if x and float(x) > 0.05]) if m else None
    real_m, real_c = FJ.measures, AB.cuts_of
    def measures(path, script=""):
        r = record(path)
        if r is None: return real_m(path, script)
        import statistics
        dur, cuts = r; e = [0.0] + cuts + [dur]; sh = [b - a for a, b in zip(e, e[1:])]; third = dur / 3.0; words = len(re.findall(r"\S+", str(script or "")))
        return {"length_s": round(dur, 2), "cuts": len(cuts), "median_shot_s": round(statistics.median(sh), 2), "longest_shot_s": round(max(sh), 2),
                "third_rate_per_10s": [round(10.0 * sum(1 for c in cuts if i * third <= c < (i + 1) * third) / third, 2) for i in range(3)], "first_change_s": round(cuts[0] if cuts else dur, 2), "last_shot_s": round(sh[-1], 2),
                "frame0_light": round(FJ._frame0(path), 1), "fade": False, "words_per_s": round(words / dur, 2) if script else None}
    def cuts_of(path, until, strength=False):
        r = record(path)
        if r is None: return real_c(path, until, **({"strength": True} if strength else {}))
        return [(c, 0.5) if strength else c for c in r[1] if c < until]
    put(SH._assemble, assemble); put(FJ.measures, measures); put(AB.cuts_of, cuts_of); put(FJ.still_time, lambda path: 2.0)
    put(SH._sight_still, lambda img, out, s, ep: small(img, out)); put(SH._closer, lambda src, out, at, zoom, sec=0.3: small(src, out)); put(SH._reverse, lambda src, out, sec: small(src, out))
    put(SH._frame_at, lambda clip, t, out: open(out, "wb").write(life.kit.picture(hashlib.md5(f"{clip}{t}".encode()).hexdigest())) and None); put(SH._loop_diff, lambda path: 0.009); put(SH.regrade, lambda made, shots: {})
    put(ST.small_copy, lambda path, out, seconds=None: shutil.copyfile(path, out))
    CON.FEATURES = [(a, b, (lambda ctx: (CON.PASS, "the ready film of the life (not measured)")) if b == "short_file" and a in PASSED else c, *d) for a, b, c, *d in CON.FEATURES]

def story(life, put):
    """What the story road needs beside it: a shot that code moves (storypics.moved) is a small clip. Its voices, pictures, clips and looks are all asked and paid at the pipeline's own doors; its sound is made and measured for real."""
    from whatifs import storypics as SP
    def moved(img, out, secs, k, fps=30): shutil.copyfile(life.kit.small_clip(), out); return out
    put(SP.moved, moved)
