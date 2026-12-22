"""Form E's sample cards (printed, never bought), its free frame sheet, and the first ten seconds joined from bought files. See docs/CURRENT/SYSTEM.md."""
import json, os, subprocess, sys, wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
TOPICS = {k: v for k, v in json.load(open(os.path.join(ROOT, "tools", "form2_topics.json"), encoding="utf-8")).items() if k != "about"}
MOMENTS, TEN_S, TEN_CLIPS = (0.0, 2.0, 5.0, 20.0), 10.0, 3      # the sheet's four frames; the ten seconds are scene 1 (two pictures) and scene 2
COLOURS = ("0x5080a0", "0x806040", "0x408060", "0x705070", "0x907030", "0x4a6a8a")      # what stands for the clips on the free sheet
NOTE = "WORDS ONLY: a plain colour stands where each bought clip will be. Real layout code, real timing rule, {font}."


def even_timeline(sc, slow=None, wps=3.1, head=0.25, gap=0.35):
    """A voice timeline before a voice exists: one unit a line, its words evenly spread at the form's pace; `slow` = {line: the seconds it really takes}."""
    t, units = head, []
    for i, b in enumerate(sc["beats"]):
        ws = b["line"].split(); d = (slow or {}).get(i, len(ws) / wps)
        units.append({"text": b["line"], "start": round(t, 3), "end": round(t + d, 3), "words": [{"w": w, "s": round(t + d * k / len(ws), 3), "e": round(t + d * (k + 1) / len(ws), 3)} for k, w in enumerate(ws)]}); t += d + gap
    return {"units": units, "duration": round(t - gap + 0.4, 2)}

def plan(sc, tl):
    """The film's plan by the live code (shorts2.plan, then the seat's shape), as shorts2.run makes it."""
    from whatifs import formats as FMT, shorts2 as SH
    from whatifs.org import shortseat as SEAT
    with FMT.short_using("E"): return SEAT.shape(SH.plan(sc, tl, "E"), sc, "E")

def _shots(name): return plan(TOPICS[name], even_timeline(TOPICS[name]))["shots"]

def _first_words(shot):
    from whatifs import looks as LK, shorts2 as SH
    return LK.words(shot, SH._f1l().get("tail", ""))      # with the light words make() adds to a first picture

def first_card(card_id, only=("T1", "T3", "T2")):
    """Step "stills": the first picture of each topic, for his eye beside a hit's first frame."""
    from whatifs import looks as LK
    return {"card_id": card_id, "step": "stills", "prev_runs": [], "items": [{"key": k + ".first", "kind": LK.FIGURE_KIND, "text": _first_words(_shots(k)[0])} for k in only]}

def ten_pictures(card_id):
    """Step "r1s1": the three pictures of T1's first ten seconds, the later two with the first as their reference (looks.buyer)."""
    from whatifs import looks as LK
    s = _shots("T1")[:TEN_CLIPS]; one = lambda k, text, **kw: dict({"key": f"T1.f{k}", "kind": LK.FIGURE_KIND, "text": text}, **kw)
    return {"card_id": card_id, "step": "r1s1", "prev_runs": [], "items": [one(0, _first_words(s[0]))] + [one(k, LK.words(dict(s[k], ref=True)), refs=["T1.f0"]) for k in range(1, TEN_CLIPS)]}

def ten_clips(card_id, run):
    """Step "r1s2" of the same card: each picture's whole clip, and the two lines in the voice of cell SHORT_VOICE_D. `run` = the id of the ten_pictures run."""
    from whatifs import looks as LK
    kind, voice = LK.voice_pick(); said = " ".join(b["line"] for b in TOPICS["T1"]["beats"][:2])
    return {"card_id": card_id, "step": "r1s2", "prev_runs": [str(run)], "items": [{"key": f"T1.clip{k}", "kind": LK.clip_kind(), "text": LK.clip_words(s), "start": f"T1.f{k}"} for k, s in enumerate(_shots("T1")[:TEN_CLIPS])]
            + [{"key": "T1.voice", "kind": kind, "text": said, "voice": voice}]}


def _ff(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)

def _words(sc, tl, pl, path):
    from whatifs import shortab as AB
    return AB.ass(tl, path, pl, 1080, 1920), AB.fonts_dir()

def frames(out, name="T1"):
    """FREE: the frame at each of the four moments as the live caption code draws it, over a plain colour, and the four side by side. Returns the files."""
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(out, exist_ok=True); sc = TOPICS[name]; tl = even_timeline(sc); pl = plan(sc, tl); ass, fonts = _words(sc, tl, pl, os.path.join(out, "words.ass")); made = []
    for t in MOMENTS:
        k = next(s["i"] for s in pl["shots"] if s["start"] <= t < s["end"]); p = os.path.join(out, f"{name}_at_{t:04.1f}s.png")
        _ff("-f", "lavfi", "-i", f"color=c={COLOURS[k % len(COLOURS)]}:s=1080x1920:r=25:d=0.1", "-vf", f"setpts=PTS+{t}/TB,ass={ass}:fontsdir={fonts}", "-frames:v", "1", p); made.append(p)
    os.remove(ass); w, h, top = 432, 768, 64; sheet = Image.new("RGB", (w * len(made) + 12 * (len(made) - 1), h + top + 40), "white"); d = ImageDraw.Draw(sheet)
    real = os.path.isfile(os.path.join(fonts, "Anton-Regular.ttf")); f = lambda n: ImageFont.load_default(n)
    for i, (p, t) in enumerate(zip(made, MOMENTS)):
        sheet.paste(Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS), (i * (w + 12), top)); d.text((i * (w + 12) + 8, 20), f"second {t:g}", fill="black", font=f(26))
    d.text((8, h + top + 10), NOTE.format(font="the film's own font" if real else "in a STAND-IN font (the film's own is narrower)"), fill="black", font=f(20))
    p = os.path.join(out, f"{name}_four_moments.png"); sheet.save(p); return made + [p]

def film(folder, out, voice=True):
    """FREE: T1's first ten seconds from the files the two card runs bought (`folder`: T1.clip0-2.mp4, T1.voice.wav), the question, the counter and the label
    drawn by the live code; voice=False = the same ten seconds without the narrator. A file that is missing raises."""
    clips = [os.path.join(folder, f"T1.clip{k}.mp4") for k in range(TEN_CLIPS)]; wav = os.path.join(folder, "T1.voice.wav")
    for p in clips + [wav]:
        if not os.path.isfile(p): raise FileNotFoundError(p)
    with wave.open(wav, "rb") as w: long = w.getnframes() / w.getframerate()
    sc = TOPICS["T1"]; n = [len(b["line"].split()) for b in sc["beats"][:2]]; talk = long - 0.35; tl = even_timeline(sc, slow={i: talk * n[i] / sum(n) for i in (0, 1)}); pl = plan(sc, tl)
    if [s["beat"] for s in pl["shots"][:TEN_CLIPS]] != [0, 0, 1] or pl["shots"][TEN_CLIPS]["start"] < TEN_S: raise ValueError(f"the voice take ({long:.1f} s) does not fill the three clips to second {TEN_S:g}: another take, no hole in the film")
    ass, fonts = _words(sc, tl, pl, out + ".ass"); keep = f"[v]ass={ass}:fontsdir={fonts}[o]"
    part = "".join(f"[{k}:v]setpts={s['slow']}*(PTS-STARTPTS),scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,trim=0:{s['end'] - s['start']:.3f},setpts=PTS-STARTPTS[c{k}];" for k, s in enumerate(pl["shots"][:TEN_CLIPS]))
    ins = [x for p in clips for x in ("-i", p)] + (["-itsoffset", "0.25", "-i", wav] if voice else [])
    _ff(*ins, "-filter_complex", part + "".join(f"[c{k}]" for k in range(TEN_CLIPS)) + f"concat=n={TEN_CLIPS}:v=1:a=0[v];" + keep, "-map", "[o]", *(["-map", f"{TEN_CLIPS}:a"] if voice else []), "-t", str(TEN_S), "-pix_fmt", "yuv420p", out)
    os.remove(ass); return out


USAGE = """usage (WI_FAKE=1; nothing is bought, no run is started):
  python tools/form2_samples.py first <card id> [T1 T3 T2]        > samples/card.json
  python tools/form2_samples.py pictures <card id>                > samples/card.json
  python tools/form2_samples.py clips <card id> <pictures run id> > samples/card.json
  python tools/form2_samples.py frames <folder>
  python tools/form2_samples.py film <folder of the bought files> <out.mp4> [silent]"""

if __name__ == "__main__":
    a = sys.argv[1:]; do = a[0] if a else ""
    if len(a) < (3 if do in ("clips", "film") else 2) or do not in ("first", "pictures", "clips", "frames", "film"): sys.exit(USAGE)
    if do in ("frames", "film"): print(frames(a[1]) if do == "frames" else film(a[1], a[2], voice="silent" not in a[3:]))
    else: print(json.dumps(first_card(a[1], tuple(a[2:]) or ("T1", "T3", "T2")) if do == "first" else ten_pictures(a[1]) if do == "pictures" else ten_clips(a[1], a[2]), indent=1))
