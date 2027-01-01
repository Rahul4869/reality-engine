"""Specials: short cast reels that are not episode cut-downs (cast intro, occasion reels). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, os, subprocess
import numpy as np
from whatifs.core import cost_rows, S, log, store, iso, now_utc, parse_iso, FAKE, WORK, scrub, SMALL, channel_name, CHANNEL_TOKEN
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

LOOK_SUFFIX = "cinematic, dramatic rim light, shallow depth of field, rich film colour, vertical 9:16 framing, no text"
CAST_INTRO = [        # v10.2 (owner 2026-11-09: witty, set-driven, voiced): one comic beat per character in their own world, then the doors
    {"who": "GRIMM", "world": "lab", "sec": 4.5, "card": "DR. GRIMM", "style": "theatrical, gleeful, then deflated",
     "line": "Science demands a DEMONSTRATION! ...Prototype number one. Possibly number two."},
    {"who": "VALE", "world": "office", "sec": 4.5, "card": "INSPECTOR VALE", "style": "dry, calm, noir",
     "line": "Three facts. One flaw. The flaw is usually Grimm."},
    {"who": "ROSA", "world": "court", "sec": 4.5, "card": "NANA ROSA", "style": "deadpan, unimpressed, warm underneath",
     "line": "Sit down, Doctor. Tea first. Then the universe."},
    {"who": "ARCHIVIST", "world": "case", "sec": 4.0, "card": CHANNEL_TOKEN, "style": "formal, warm, a hint of mischief",
     "line": "Reality goes on trial. You are the jury."},
]
# ---------------------------------------------------------------- the Character Love Engine (owner 2026-11-08)
# Renewable formats (weights are learned from each format's engaged views at 7 days, with an exploration floor); lore drops are rationed.
FORMATS = {
    "lab_log":    {"w": 3, "who": "GRIMM", "brief": "Grimm's Lab Log #{n}: one gloriously doomed experiment in his gothic lab (bubbling flasks, coloured fumes, sparks), PG, ends in a comic fizzle and his grudging wonder"},
    "tea_ruling": {"w": 3, "who": "ROSA", "brief": "Nana's Tea Ruling: she settles one everyday dispute (from the comments when given) with one dry sentence, Vale and Grimm reacting"},
    "deduction":  {"w": 2, "who": "VALE", "brief": "Vale's 15-second deduction: he deduces something harmless and charming about the viewer, three fingers, the third one turns it"},
    "rivalry":    {"w": 2, "who": "VALE", "brief": "Vale and Grimm, former lab partners: a small rivalry that ends in a hidden kindness"},
    "vote":       {"w": 2, "who": "ROSA", "brief": "the jury decides: show the outcome the comments chose last time, then open a new two-option vote for the comments"},
    "backstory":  {"w": 1, "who": "ROSA", "brief": "a short, bittersweet lore drop from the CANON (one fact), then the other two show they are family; warm, earned, never tragic detail"},
}
CANON = [
    ("ROSA", "At nine, everyone told her a girl couldn't do physics; she kept the chipped teacup she was holding when she proved them wrong."),
    ("ROSA", "She has known Vale and Grimm since they were students who set the lab on fire twice."),
    ("GRIMM", "Grimm was Vale's lab partner; he quit the day an experiment proved him wrong, and he still keeps the notebook."),
    ("GRIMM", "Once an episode his mask slips: a moment of real wonder he hides at once."),
    ("VALE", "Vale lists three facts on his fingers because his first teacher made him count his evidence out loud."),
    ("VALE", "Vale's grey overcoat belonged to the detective who believed him when nobody else did."),
]
ASKS = {
    "identity": "Take your seat on the jury. Subscribe.",
    "beaker": "Every subscriber funds one beaker. Grimm needs many beakers.",
    "nana": "Nana says subscribe. Don't argue with Nana.",
    "vale": "Observe: the subscribe button. Consider it pressed.",
}
FORMAT_ASK = {"lab_log": "beaker", "tea_ruling": "nana", "deduction": "vale", "rivalry": "identity", "vote": "identity", "backstory": "nana"}

IDEAS = ["Grimm files an objection against Monday", "Nana Rosa rules on the last biscuit", "Vale cross-examines a cat that knocked a glass off a table",
         "Grimm tries to prove gravity is optional (it is not)", "the court's first ever recess: who drank Nana's tea?", "Vale's 15-second case: the missing sock",
         "Grimm vs. a self-checkout machine", "Nana Rosa explains black holes with a teacup"]

def _vsize(): return (360, 640) if SMALL else (1080, 1920)

def spent_this_month():
    """This month's spend on specials: every Cost_Log row of a special reel (episode id 'SP…': clips, pictures) plus the concept call (role 'special')."""
    mk = now_utc().strftime("%Y-%m"); tot = 0.0
    for r in cost_rows(store().rows("Cost_Log")):
        if r.get("basis") == "summary" or not str(r.get("ts", "")).startswith(mk): continue
        if str(r.get("episode_id") or "").startswith("SP") or str(r.get("role") or "") == "special":
            try: tot += float(r.get("inr") or 0)
            except Exception: pass
    return tot

def est_inr(n_clips, kind="special"):
    fx = S("USD_INR", float) or 117.0
    from whatifs.media import still_usd
    pics = n_clips * S("PRICE_GEM_IMAGE_USD", float) if kind == "cast_intro" else 4 * still_usd(576, 1024)       # v10.2: reference start frames
    return n_clips * S("PRICE_KLING_USD", float) * fx + pics * fx + 2.0

def allowed(n_clips, kind="special"):
    e = est_inr(n_clips, kind)
    if kind == "cast_intro":                                   # v10.2: the one-time intro (owner-requested remake) has its own cap, outside the monthly specials money
        return (True, f"Rs {e:.0f}") if e <= S("CAST_INTRO_CAP_INR", float) else (False, f"estimated Rs {e:.0f} is above CAST_INTRO_CAP_INR")
    if e > S("SPECIAL_REEL_CAP_INR", float): return False, f"estimated Rs {e:.0f} is above the per-reel cap Rs {S('SPECIAL_REEL_CAP_INR', float):.0f}"
    if spent_this_month() + e > S("SPECIALS_EARMARK_INR", float): return False, "this month's specials money is used"
    return True, f"Rs {e:.0f}"

def _portrait(who, workdir, episode):
    """A locked portrait for the cast member (downloaded from Drive), or a freshly drawn one (counted as the reel's cost)."""
    from whatifs import media as MD, show as SHOW, publish as PUB
    rows = [r for r in store().rows("Character_Sheets") if r.get("character") == who and r.get("status") == "LOCKED" and r.get("file")]
    rows.sort(key=lambda r: {"master": 0, "neutral": 1}.get(r.get("expression"), 2))      # v10.2: the Toybox Noir master first
    path = os.path.join(workdir, f"{who}.png")
    if rows and not FAKE:
        try:
            PUB.drive_download(str(rows[0]["file"]).replace("drive:", ""), path); return path
        except Exception as e: log(f"portrait download failed for {who}: {scrub(e)[:80]}", "WARN", episode)
    if who == "SET": desc = "an old grand courtroom at night, tall carved wooden doors, warm lamps, rain on tall windows"
    else:
        c = next((x for x in SHOW.CHARACTERS if x["id"] == who), {})
        desc = f"portrait of {c.get('name', who)}, {c.get('visual', '')}, proud and confident, waist-up"
    W, H = _vsize()
    MD.still(f"{desc}, {LOOK_SUFFIX}", path, episode, seed=f"special|{who}", w=576, h=1024)
    return path

def _face_ok(clip, portrait, who, episode):
    """G1 face consistency (K139): one frame of the animated clip vs the locked portrait, judged by the vision model (about ₹0.2).
    True when it is the same character or the judge cannot answer (never blocks); False only on a clear 'different person'."""
    if not S("FACE_CHECK_ON", bool) or who == "SET": return True
    import base64, tempfile
    from whatifs.models import ask_vision
    f = os.path.join(os.path.dirname(clip), f"{who}_check.jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.5", "-i", clip, "-frames:v", "1", "-vf", "scale=384:-2", f], check=False)
    if not os.path.exists(f) or not os.path.exists(portrait): return True
    imgs = [("image/jpeg", base64.b64encode(open(f, "rb").read()).decode()), ("image/png", base64.b64encode(open(portrait, "rb").read()).decode())]
    r = ask_vision("You compare two images of an animated character. Return JSON {\"same_person\": true|false, \"note\": \"\"}. false ONLY if the face is clearly a different person or badly distorted.",
                   "Image 0 is a frame from a video; image 1 is the reference portrait.", imgs, episode)
    return not (isinstance(r, dict) and r.get("same_person") is False)

def _portrait_motion(portrait, out, sec, W, H):
    """₹0 fallback: a slow push-in on the locked portrait (used when the animated face drifted)."""
    frames = int(sec * 30) + 15
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", portrait, "-vf",
                    f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},zoompan=z='min(zoom+0.0012,1.12)':d={frames}:s={W}x{H}:fps=30",
                    "-t", f"{sec + 0.5:.2f}", "-pix_fmt", "yuv420p", out], check=True, timeout=300)
    return out

def _wrap(d, text, f, maxw):
    words, lines, cur = str(text).split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=f) <= maxw or not cur: cur = trial
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def _card_png(text, sub, path, W, H, end=False):
    """Title + line, word-wrapped inside 84% of the width and kept in the upper-middle of the frame (clear of the Shorts/Reels buttons and caption
    area: the block ends above 64% of the height, i.e. at least 36% up from the bottom)."""
    from PIL import Image, ImageDraw
    from whatifs.media import font
    im = Image.new("RGBA", (W, H), (14, 16, 30, 255) if end else (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    maxw = int(W * 0.84); blocks = []
    for txt, size, bold, col in ((text, 0.058 if end else 0.052, True, (255, 214, 0, 255)), (sub, 0.032, False, (236, 238, 246, 255))):
        if not txt: continue
        sz = int(H * size)
        while True:
            f = font(sz, bold=bold); lines = _wrap(d, txt, f, maxw)
            if all(d.textlength(l, font=f) <= maxw for l in lines) and len(lines) <= 3 or sz < 18: break
            sz = int(sz * 0.9)
        blocks.append((lines, f, col))
    total = sum(len(ls) * int(f.size * 1.3) for ls, f, _ in blocks) + (int(H * 0.012) if len(blocks) > 1 else 0)
    y = int(H * (0.34 if end else 0.62)) - total
    y = max(int(H * 0.30), y)
    for ls, f, col in blocks:
        for l in ls:
            w = d.textlength(l, font=f); x = int((W - w) / 2)
            d.text((x + 2, y + 2), l, font=f, fill=(0, 0, 0, 210)); d.text((x, y), l, font=f, fill=col); y += int(f.size * 1.3)
        y += int(H * 0.012)
    im.save(path); return path

def _sound(total, beats, path, sr=48000):
    """Original sound by code: a rising drone, a hit on every beat change, a low boom on the title, a soft tail. Peak-normalised (-1 dBFS)."""
    n = int(total * sr); t = np.arange(n) / sr
    drone = 0.18 * np.sin(2 * np.pi * (55 + 25 * t / total) * t) * np.minimum(1, t / 1.5)
    noise = np.random.default_rng(7).standard_normal(n) * 0.02 * (t / total)
    out = drone + noise; at = 0.0
    for i, b in enumerate(beats):
        k = int(at * sr); L = int(0.35 * sr)
        if k + L < n:
            env = np.exp(-np.linspace(0, 6, L)); f = 80 if i < len(beats) - 1 else 45
            out[k:k + L] += (0.6 if i < len(beats) - 1 else 0.9) * env * np.sin(2 * np.pi * f * np.arange(L) / sr)
        at += b
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.89
    st = np.stack([out, out], 1).astype(np.float32)
    import soundfile as sf
    sf.write(path, st, sr); return path

def _voice_line(who, text, style, path, episode):
    """v10.2: one line in the character's DESIGNED voice (the same speaker blends the episodes use). Returns (path, seconds)."""
    from whatifs import tts_gemini as TG, episode as EPI
    import soundfile as sf
    from whatifs import show as SHOW
    bl = EPI.speaker_blends() or {}
    spk = next((c.get("speaker") for c in SHOW.CHARACTERS if c["id"] == who), who)        # VALE -> DIRECTOR, GRIMM -> SKEPTIC, ROSA -> JUDGE, ARCHIVIST -> WITNESS
    b = bl.get(spk)
    gv = getattr(b, "gvoice", "") if b else ""
    if not gv and FAKE: gv = "Gacrux"                          # the rehearsal has no designed voices; live it must be the owner's designed voice
    if not gv: raise RuntimeError(f"no designed voice for {who} ({spk})")
    a, sec = TG.synth([(spk, text, style)], {spk: gv}, episode)
    sf.write(path, a, TG.SR); return path, float(sec)

def _mix(bed, voices, out, sr=48000, clips=None, spans=None, extra_db=0.0):
    """The code-made bed with each voice line placed at its beat start; the bed ducks under speech (about -10 dB), and with `spans`
    (the spoken clock) everything but the voices is also ducked to VOICE_OVER_DB in the voice band while anybody speaks."""
    import soundfile as sf
    x, r = sf.read(bed, dtype="float32")
    if x.ndim == 1: x = np.stack([x, x], 1)
    duck = np.ones(len(x), np.float32)
    for vp, at in voices:
        v, vr = sf.read(vp, dtype="float32")
        if v.ndim > 1: v = v.mean(1)
        if vr != r: v = np.interp(np.linspace(0, len(v) - 1, int(len(v) * r / vr)), np.arange(len(v)), v).astype(np.float32)
        k = int(at * r); e = min(len(x), k + len(v))
        if e <= k: continue
        duck[max(0, k - int(0.15 * r)):e] = 0.32
        x[k:e] += np.stack([v[:e - k], v[:e - k]], 1) * 0.95
    x[:, 0] *= np.maximum(duck, 0); x[:, 1] *= np.maximum(duck, 0)
    for vp, at in voices:                                        # voices back at full level over the ducked bed
        v, vr = sf.read(vp, dtype="float32")
        if v.ndim > 1: v = v.mean(1)
        if vr != r: v = np.interp(np.linspace(0, len(v) - 1, int(len(v) * r / vr)), np.arange(len(v)), v).astype(np.float32)
        k = int(at * r); e = min(len(x), k + len(v))
        if e > k: x[k:e] += np.stack([v[:e - k], v[:e - k]], 1) * 0.68
    if clips:                                                    # TOOLS S1: each clip's own sound under the voice, ducked under its words (clipsound.layer)
        from whatifs import clipsound as CS
        vs = np.zeros(len(x))
        for vp, at in voices:
            v, vr = sf.read(vp, dtype="float32"); v = v.mean(1) if v.ndim > 1 else v
            if vr != r: v = np.interp(np.linspace(0, len(v) - 1, int(len(v) * r / vr)), np.arange(len(v)), v)
            k = int(at * r); e = min(len(x), k + len(v))
            if e > k: vs[k:e] += v[:e - k] * 0.984                # as the two passes above leave it: 0.95 x 0.32 + 0.68
        x += CS.layer(len(x), r, clips, vs)[:, None]
    if spans:
        from whatifs import voiceheard as VH
        vs = np.zeros(len(x))
        for vp, at in voices:
            v, vr = sf.read(vp, dtype="float32"); v = v.mean(1) if v.ndim > 1 else v
            if vr != r: v = np.interp(np.linspace(0, len(v) - 1, int(len(v) * r / vr)), np.arange(len(v)), v)
            k = int(at * r); e = min(len(x), k + len(v))
            if e > k: vs[k:e] += v[:e - k] * 0.984                # as the two passes above leave the voices: 0.95 x 0.32 + 0.68
        other = x.mean(1) - vs
        g, _rep = VH.gain_for(vs, other, r, VH.spans_of(spans), extra_db)
        if len(g) and float(g.min()) <= 0.994: x = (vs[:, None] + (x - vs[:, None]) * g[:, None]).astype(x.dtype)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.89
    sf.write(out, x, r); return out

def _cover(frame, title, path, W, H):
    """v10.2: the designed cover = the first frame viewers see (Shorts have no custom thumbnail): the strongest start frame + the show title."""
    from PIL import Image, ImageDraw
    from whatifs.media import font
    im = Image.open(frame).convert("RGB"); r = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1)); x0, y0 = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((x0, y0, x0 + W, y0 + H))
    d = ImageDraw.Draw(im); sz = max(28, W // 9); f = font(sz); lines = _wrap(d, title.upper(), f, int(W * 0.9))[:3]; y = int(H * 0.70)
    if H > W and lines:
        from whatifs import clickrules as CK
        lo, hi = CK.UPRIGHT_BAND[0] * H / CK.UPRIGHT_SIZE[1], CK.UPRIGHT_BAND[1] * H / CK.UPRIGHT_SIZE[1]
        while True:
            step = int(f.size * 1.15); ys = [d.textbbox(((W - d.textlength(ln, font=f)) / 2, y + i * step), ln, font=f) for i, ln in enumerate(lines)]
            box = [min(b[0] for b in ys), min(b[1] for b in ys), max(b[2] for b in ys) + 3, max(b[3] for b in ys) + 3]
            if not CK.upright_faults((W, H), [("the words", box)]): break
            if box[3] > hi: y -= int(box[3] - hi) + 1
            elif box[1] < lo: y += int(lo - box[1]) + 1
            if (box[3] - box[1]) > (hi - lo) and sz > 28: sz = max(28, sz - 6); f = font(sz); lines = _wrap(d, title.upper(), f, int(W * 0.9))[:3]
    for line in lines:
        w = d.textlength(line, font=f); d.text(((W - w) / 2 + 3, y + 3), line, font=f, fill=(0, 0, 0)); d.text(((W - w) / 2, y), line, font=f, fill=(255, 214, 0)); y += int(f.size * 1.15)
    im.save(path, "PNG"); return path

def _assemble(clips, beats, cards, end_card, sound, out_path, W, H):
    """Clips (cropped to 9:16, trimmed), crossfaded, card overlays faded in, the end card, the sound. One ffmpeg run."""
    inputs, filt = [], []
    for i, c in enumerate(clips):
        inputs += ["-i", c]
        filt.append(f"[{i}:v]{TC.lead(c)},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=6,trim=0:{beats[i]:.2f},setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
    k = len(clips)
    for j, cp in enumerate(cards): inputs += ["-loop", "1", "-t", f"{beats[j]:.2f}", "-i", cp]
    inputs += ["-loop", "1", "-t", "2.5", "-i", end_card, "-i", sound]
    for j in range(len(cards)):
        filt.append(f"[{k + j}:v]scale={W}:{H},setsar=1,fps=30,format=rgba,fade=t=in:st=0.3:d=0.4:alpha=1[c{j}];[v{j}][c{j}]overlay=0:0:shortest=1,format=yuv420p,setsar=1[o{j}]")
    filt.append(f"[{k + len(cards)}:v]scale={W}:{H},setsar=1,fps=30,{TC.lead(end_card)},format=yuv420p[endv]")
    labels = [f"[o{j}]" for j in range(len(cards))] + ["[endv]"]
    filt.append("".join(labels) + f"concat=n={len(labels)}:v=1:a=0[vout]")
    total = sum(beats) + 2.5
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + inputs + ["-filter_complex", ";".join(filt), "-map", "[vout]", "-map", f"{k + len(cards) + 1}:a",
                                                         "-t", f"{total:.2f}", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                                                         "-c:a", "aac", "-b:a", "160k", "-shortest", out_path]
    subprocess.run(cmd, check=True, timeout=600)
    from whatifs import shortab as AB
    AB.level(out_path)      # RULES 7
    return out_path

def _format_scores():
    """Median engaged views at 7 days per format (from the Specials tab)."""
    import statistics
    per = {}
    for r in store().rows("Specials"):
        try: v = float(r.get("views_7d"))
        except (TypeError, ValueError): continue
        per.setdefault(r.get("format"), []).append(v)
    return {f: statistics.median(v) for f, v in per.items() if v}

def pick_format(now=None, seed=None):
    """Weighted choice: base weights x learned performance (exploration floor 0.5x), lore drops at most one per SPECIALS_LORE_MIN_DAYS."""
    import random
    now = now or now_utc(); rows = store().rows("Specials")
    last_lore = max([str(r.get("ts", "")) for r in rows if r.get("format") == "backstory"] or [""])
    lore_ok = not last_lore or (now - parse_iso(last_lore)).days >= S("SPECIALS_LORE_MIN_DAYS", int)
    sc = _format_scores(); med = sorted(sc.values())[len(sc) // 2] if sc else 0
    weights = {}
    for f, d in FORMATS.items():
        if f == "backstory" and not lore_ok: continue
        perf = (sc[f] / med) if (f in sc and med) else 1.0
        weights[f] = d["w"] * max(0.5, min(2.0, perf))
    last = rows[-1].get("format") if rows else ""
    if last in weights and len(weights) > 1: weights[last] *= 0.3                    # rarely the same format twice in a row
    rng = random.Random(seed or now.strftime("%Y%m%d"))
    return rng.choices(list(weights), weights=list(weights.values()), k=1)[0]

def _canon_fact(fmt):
    used = {r.get("title") for r in store().rows("Specials") if r.get("format") == "backstory"}
    who = FORMATS[fmt]["who"]
    facts = [f for c, f in CANON if c == who] or [f for _, f in CANON]
    n = len([r for r in store().rows("Specials") if r.get("format") == "backstory"])
    return facts[n % len(facts)]

def _occasion_concept(key):
    from whatifs.occasions import OCCASIONS, FAMILY_ASK
    name, _r, brief = OCCASIONS[key]
    return {"format": "occasion", "occasion": key, "name": name, "brief": brief, "ask": FAMILY_ASK}

def _intro_beats():
    """The cast intro's beats with the channel's name (the cell CHANNEL_NAME) on the card that carries it."""
    return [dict(b, card=channel_name().upper()) if b.get("card") == CHANNEL_TOKEN else dict(b) for b in CAST_INTRO]

def concept(kind, fmt=None, occasion=None, topical=""):
    if kind == "cast_intro":
        beats = _intro_beats()
        fest = str(S("CAST_INTRO_FESTIVE") or "").strip()
        if fest:                                                   # e.g. "Diwali": the courtroom glows with lamps and the court greets the viewers
            beats[-1]["line"] = f"Happy {fest} from the court. Reality goes on trial. You are the jury."
        return {"title": "Meet the court: " + channel_name(), "beats": beats, "format": "cast_intro", "ask": ASKS["identity"]}
    from whatifs.models import ask
    try:                                                         # v10.3 (K154): the owner's locked reel topic comes first
        ot = json.loads(S("OWNER_SPECIAL_TOPIC") or "{}")
    except Exception: ot = {}
    if ot.get("premise") and kind == "special":
        topical = f"THE OWNER'S LOCKED TOPIC: {ot['premise']}. Brief: {json.dumps(ot.get('brief') or {})[:1200]}"
        from whatifs.core import set_setting as _ss; _ss("OWNER_SPECIAL_TOPIC", "")
    occ = _occasion_concept(occasion) if occasion else None
    fmt = "occasion" if occ else (fmt or pick_format())
    if occ: brief = f"{occ['name']} special: {occ['brief']} Last beat: a warm, slightly touching family moment and the line '{occ['ask']}'"
    else:
        n = 1 + len([r for r in store().rows("Specials") if r.get("format") == fmt])
        brief = FORMATS[fmt]["brief"].replace("{n}", str(n))
        if topical: brief += f" Tie it, lightly and accurately, to this week's topic: {topical}."
    extra = {"canon_fact": _canon_fact(fmt)} if fmt == "backstory" else {}
    used = {r.get("title") for r in store().rows("Specials")}
    sysm = ("Write a 12-15 second vertical reel for a witty science-courtroom show with three original characters: Inspector Vale (calm detective, grey "
            "overcoat, silver-rimmed glasses), Dr. Grimm (theatrical skeptic, black high-collar coat, red pocket square) and Nana Rosa (unimpressed judge, "
            "silver bun, floral teacup). Make viewers fall for the characters: specific details, one laugh or one warm moment, characters true to "
            "their bible. Family-friendly. No real people, no other shows' characters, no abuse, injury, self-harm or tragedy detail. "
            "JSON only: {title, beats:[{who: VALE|GRIMM|ROSA|SET, sec: 3-3.5, motion: one cinematic camera+action sentence, card: 1-4 WORDS, "
            "line: max 8 words}]} with exactly 4 beats.")
    out = ask("special", sysm, json.dumps({"format": fmt, "brief": brief, **extra, "avoid_titles": sorted(t for t in used if t)}, ensure_ascii=False),
              want_json=True, max_tokens=1500, fake_key="special")
    beats = [b for b in (out or {}).get("beats", []) if isinstance(b, dict) and b.get("who") in ("VALE", "GRIMM", "ROSA", "SET")][:4] if isinstance(out, dict) else []
    if len(beats) < 3: return {"title": "Meet the court: " + channel_name(), "beats": _intro_beats(), "format": "cast_intro", "ask": ASKS["identity"]}
    for b in beats: b["sec"] = float(min(3.5, max(2.5, float(b.get("sec") or 3))))
    ask_line = occ["ask"] if occ else ASKS[FORMAT_ASK.get(fmt, "identity")]
    return {"title": str(out.get("title") or channel_name())[:80], "beats": beats, "format": fmt if not occ else f"occasion:{occasion}", "ask": ask_line}

def record_views(now=None):
    """Learning job: engaged views of each special at 7 days (public views as the fallback), for the format weights. Never raises."""
    from whatifs import publish as PUB
    now = now or now_utc(); st = store(); n = 0
    for r in st.rows("Specials"):
        t = parse_iso(r.get("ts"))
        if r.get("kind") == "making" or not r.get("yt_id") or r.get("views_7d") not in (None, "") or not t or (now - t).days < 7: continue
        try:
            v = PUB.yt_engaged_views(r["yt_id"], t.strftime("%Y-%m-%d"))
            if v is None: v = PUB.yt_views(r["yt_id"])
            if v is not None: st.update("Specials", "id", r["id"], {"views_7d": int(v)}); n += 1
        except Exception as e: log(f"special views not read: {scrub(e)[:80]}", "WARN")
    return n

def m_reel(o):
    """v12 B10 (RULINGS_U3c 6) - what D14's runs 'special' and 'casefiles' report about their own output, in RULINGS_U3b 2's form: the order to make
    one reel was answered (a reel, or a gate that named why not) or it was not (a crash, or a reply with neither). Never 'made' 0/1: a gate's no
    follows the money, the archive and the Shorts ceiling, not the run's work."""
    ok = isinstance(o, dict) and not o.get("failed") and bool(o.get("ok") or str(o.get("why") or "").strip())
    return {"left_unanswered": 0 if ok else 1, "answered_pct": 100.0 if ok else 0.0}

def run(kind="special", force=False, publish=True):
    """Make (and post) one special reel. Returns a dict; never raises (fail-forward: nothing posted on any error)."""
    episode = f"SP{now_utc():%Y%m%d%H%M}"
    try:
        if not S("SPECIALS_ON", bool) and not force: return {"ok": False, "why": "SPECIALS_ON is FALSE"}
        from whatifs import publicdoor as DOOR
        if DOOR.felt_lock(): return {"ok": False, "why": DOOR.felt_lock()}                      # a special reel is a paid Short too: none before he felt a scene
        from whatifs import shortslab as SL
        if kind != "cast_intro" and not SL.allowed_today(): return {"ok": False, "why": "the 14-Shorts-a-week ceiling is reached"}
        occasion, topical = None, ""
        if kind == "special":
            from whatifs import occasions as OC
            occasion = OC.slot_for(now_utc().date()) or None
            if not occasion and S("SPECIALS_TOPICAL_ON", bool): topical = OC.topical_hook()
        c = concept(kind, occasion=occasion, topical=topical); beats = c["beats"]
        ok, why = allowed(len(beats), kind)
        if not ok: log(f"special reel not made: {why}", "WARN", episode); return {"ok": False, "why": why}
        from whatifs import media as MD
        W, H = _vsize(); wd = os.path.join(WORK, episode); os.makedirs(wd, exist_ok=True)
        clips, cards, voices = [], [], []
        if kind == "cast_intro":                                   # v10.2: the voiced, set-driven intro (each character in their own lit world)
            from whatifs import anim as ANIM
            at = 0.6
            for i, b in enumerate(beats):
                try:
                    vp, vs = _voice_line(b["who"], b["line"], b.get("style", ""), os.path.join(wd, f"v{i}.wav"), episode)
                    b["sec"] = max(float(b.get("sec", 4)), vs + 0.7); voices.append((vp, at + 0.15))
                except Exception as e:
                    raise RuntimeError(f"designed voice for {b['who']} failed ({scrub(e)[:80]}): the intro is not made without its voices")
                at += b["sec"]
        for i, b in enumerate(beats):
            if kind == "cast_intro":
                shot = {"anim": {"world": b.get("world", "case"), "line": b.get("line", ""), "slot": i}}
                img, how = ANIM.start_frame(shot, os.path.join(wd, f"frame{i}.png"), episode, wd, aspect="9:16")
                clip = os.path.join(wd, f"clip{i}.mp4")
                MD.animate(None, img, ANIM.acting_prompt(shot), clip, episode, hero=True)
                if b["who"] in ANIM.FACE_CAST:                         # K139 face check against the locked reference
                    try:
                        ref = _portrait(b["who"], wd, episode)
                        if not _face_ok(clip, ref, b["who"], episode):
                            log(f"special: {b['who']}'s face drifted; using a push-in on the reference-locked start frame", "WARN", episode)
                            clip = _portrait_motion(img, os.path.join(wd, f"clip{i}_portrait.mp4"), b["sec"], W, H)
                    except Exception as e: log(f"face check skipped: {scrub(e)[:100]}", "WARN", episode)
                if i == 0: first_frame = img
                b["card_text"] = (b.get("card", ""), b["line"])
                clips.append(clip); cards.append(_card_png(b.get("card", ""), b["line"], os.path.join(wd, f"card{i}.png"), W, H)); continue
            img = _portrait(b["who"], wd, episode)
            clip = os.path.join(wd, f"clip{i}.mp4")
            MD.animate(None, img, f"{b['motion']}, {LOOK_SUFFIX}", clip, episode, hero=True)
            try:
                if not _face_ok(clip, img, b["who"], episode):                # the face drifted: the locked portrait carries the beat (never a second paid clip)
                    log(f"special: {b['who']}'s face drifted in the animation; using the locked portrait instead", "WARN", episode)
                    clip = _portrait_motion(img, os.path.join(wd, f"clip{i}_portrait.mp4"), b["sec"], W, H)
            except Exception as e: log(f"face check skipped: {scrub(e)[:100]}", "WARN", episode)
            clips.append(clip); cards.append(_card_png(b.get("card", ""), b.get("line", ""), os.path.join(wd, f"card{i}.png"), W, H))
        end = _card_png(c.get("ask") or ASKS["identity"], channel_name() + " on YouTube + Instagram", os.path.join(wd, "end.png"), W, H, end=True)
        if kind == "cast_intro":                                   # the designed cover is the first 0.6 s (the first frame viewers see)
            cov = _cover(first_frame, channel_name(), os.path.join(wd, "cover.png"), W, H)
            covclip = os.path.join(wd, "cover.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", "0.6", "-i", cov, "-vf", f"scale={W}:{H},fps=30," + TC.CODED, "-c:v", "libx264", *TC.TAGS, covclip], check=True, timeout=120)
            blank = _card_png("", "", os.path.join(wd, "blank.png"), W, H)
            clips.insert(0, covclip); cards.insert(0, blank); beats = [{"sec": 0.6, "who": "COVER"}] + beats
        snd = _sound(sum(b["sec"] for b in beats) + 2.5, [b["sec"] for b in beats], os.path.join(wd, "sound.wav"))
        if voices:
            from whatifs import voiceheard as VH
            snd = _mix(snd, voices, os.path.join(wd, "mix.wav"), spans=VH.voice_spans(voices))
        out = _assemble(clips, [b["sec"] for b in beats], cards, end, snd, os.path.join(wd, f"{episode}.mp4"), W, H)
        rec = {"ts": iso(), "id": episode, "kind": kind, "title": c["title"], "format": c.get("format", ""), "ask": c.get("ask", ""), "yt_id": "", "ig": "", "fb": "", "status": "MADE", "views_7d": ""}
        if publish: rec.update(_held(episode, out))              # v12 B10: made, kept in his Drive (private), told on both screens - code posts no special, so no card asks him to approve a post
        store().append("Specials", [rec]); log(f"special reel {episode} ({kind}) {rec['status']}", episode=episode)
        return {"ok": True, **rec, "path": out}
    except Exception as e:
        log(f"special reel failed (nothing posted): {scrub(e)[:200]}", "WARN", episode); return {"ok": False, "why": str(e)[:200], "failed": True}

def _held(episode, path=None, what="Special"):
    """v12 B10 (issues 136, 160): a special is never posted through the older door (one text for every platform, nothing read back). It is made
    and KEPT - in his Drive, private - and he is told on both screens (item 149: a log line is not his screen); it goes out by his own hand
    until a special is a kind of the release sheet."""
    from whatifs import publish as PUB, notify as NT
    fid = PUB.drive_upload(path, f"{episode}.mp4", public=False)[0] if path else ""
    log(f"{what} {episode} is made and HELD: code posts no special (the older door is gone; the release sheet carries Shorts)", "WARN", episode)
    NT.send("special_held", f"{what} {episode} is made and kept. Code posts no {what.lower()}: post it by hand, or leave it." + (f" Watch: https://drive.google.com/file/d/{fid}/view" if fid else ""),
            (), tier="now", episode=episode, dedupe_key=f"special_held|{episode}")
    return {"status": "HELD", **({"file": f"drive:{fid}"} if fid else {})}

def due(now=None):
    """True on this month's special slots (occasions first, then SPECIALS_DAYS) while SPECIALS_ON, when no special was made that day."""
    if not S("SPECIALS_ON", bool): return False      # K32: no clock starts a job that would only say the reels are off
    from whatifs import occasions as OC
    now = now or now_utc()
    if OC.slot_for(now.date()) is None: return False
    return not any(str(r.get("ts", "")).startswith(now.strftime("%Y-%m-%d")) and r.get("kind") == "special" for r in store().rows("Specials"))

# ---------------------------------------------------------------- v10.2: owner review before any special goes public
SHORT_CHECK_WORDS = {      # item 619 (JOB 4): each check of a Short (contract.FEATURES) as he reads it on a held Short's card
    "short_open": "its opening (the promise picture and a quick hook)", "short_plain": "easy to follow on one listen", "short_shape": "its length and its loop",
    "short_sights": "a new picture every few seconds", "short_kept": "it fits its format and is not a repeat", "short_contract": "every team's own checklist",
    "short_psyche": "what pulls the viewer in", "short_moving": "movement in every second", "short_first": "a first frame that reads on a phone",
    "short_sound": "sound from the very first second", "short_variety": "pictures not copied from our recent Shorts", "short_look": "the look of its pictures",
    "short_story": "every scene follows from its title's question", "short_type": "words big enough to read on a phone",      # J4 (the join): job 3's checks
    "short_open_move": "movement in its first three seconds", "short_scenes": "every planned scene on screen", "short_bed": "music under the voice",
    "short_stranger": "a stranger who saw only the film understood it", "short_words": "no words that could harm a viewer or put off an advertiser",      # the open rows, row 7
    "story_script": "a story that is whole, safe and new", "story_film": "a finished film that is whole", "story_sound": "voices that are heard and silences that are silent",      # the story road
    "film_pace": "the length, pace and ending the top Shorts keep"}      # DESK B1b: the film judge's free gates on the finished file (shorts2._film_pace)

def voice_line(voice):
    """JOINB J4 (TV-b): one plain sentence for his ready card when the stand-by voice spoke the Short (voice.record's " (stand-by)"); '' otherwise."""
    v = str(voice or "")
    if "(stand-by)" not in v: return ""
    return "Google's stand-by voice spoke it: the new voice could not speak this time." if v.startswith("gemini") else "A stand-by voice spoke it: the new voice could not speak this time."

def held_words(why):
    """item 619: why a Short is held (shorts2._not_checked's words) in plain words - never the code's name of a check."""
    import re
    w = str(why or "").strip()
    if w.startswith("not every gate of the Short ran: "): return w.split(": ", 1)[1] + ", so it is not a checked video"      # JOINB J1: the gate that could not run, by name
    m = re.search(r"\(([^()]*)\)\s*$", w)
    if m and "gate" in m.group(1): return "one round of its checks could not run, so it is not a checked video"      # TOOLS PART B W9 (the desk's yes): kept_status's "(not every gate ran)" is no check's name
    if m and m.group(1).strip():
        names = [n.strip() for n in m.group(1).split(",") if n.strip()]
        return "it did not pass these checks: " + "; ".join(SHORT_CHECK_WORDS.get(n, n.replace("_", " ")) for n in names)
    if "gate" in w or not w or "no check" in w: return "not all of its checks ran"
    return w[:1].lower() + w[1:]

def kept_status(why):
    """K1 (MEND list, review 1): the status of a Short KEPT by the release rule - 'HELD (<the checks that did not run and pass>)', as FILE_HELD names its
    own. A made Short with this status is kept (shorts2._kept): it costs him no Short of the cadence (K3). The bare 'HELD' stays the older door's."""
    import re
    w = str(why or "").strip(); m = re.search(r"\(([^()]*)\)\s*$", w)
    return ("HELD (" + (m.group(1).strip() if m and m.group(1).strip() else "not every gate ran" if "gate" in w else "not checked") + ")")[:120]

def keep_short(path, episode, why, fid=None, seen=""):
    """K1 (MEND list, review 1 and 2; item 619): a Short whose checks did not ALL run and pass is KEPT - whatever SHORTS_REVIEW_FIRST_N and TWO_SCREENS_ON
    say: one row (`special_held`) that asks nothing, the checks in plain words (`held_words`), the film's link; no button, no clock, nothing posts it.
    `fid` = its Drive file when the caller has it already, else `path` is kept in his Drive (private). Returns what changes on its record."""
    from whatifs import publish as PUB, notify as NT
    if fid is None:
        try: fid = PUB.drive_upload(path, f"{episode}.mp4", public=False)[0] if path else ""
        except Exception as e: fid = ""; log(f"Short {episode}: its film was not kept in Drive ({scrub(e)[:100]}) - it is kept all the same, told without its link", "WARN", episode)      # REVIEW1 S4: never UPLOAD_WAITING for this
    why = str(why or "").strip() or "it has no check on record"
    log(f"Short {episode} is made and HELD, no tap put to the owner: {why}", "WARN", episode)
    NT.send("special_held", f"Your new Short is kept, not posted - {held_words(why)}." + (f" {seen}" if seen else "") + " Nothing for you to do."      # K11: the stranger's line, when it looked
            + (f" Watch it: https://drive.google.com/file/d/{fid}/view" if fid else ""), (), tier="now", episode=episode, dedupe_key=f"special|{episode}")
    return {"status": kept_status(why), **({"file": f"drive:{fid}"} if fid else {})}

def _await_review(path, c, kind, episode, beats, checks="", seen="", wait_h=None, fid=None):
    """v12 B-OWNER (PART 7, R18 (7 c)): with TWO_SCREENS_ON a special whose check result recorded at making is "pass" is a `special_ready` card that
    is posted by his silence after 72 hours (`_ready_silence`); every other one is `special_review` - a hold with no expiry that waits for his tap.
    RUL-U1f 3: with the switch off every special is a `special_review` of 72 hours that closes "not posted" and is never sent again, and the card
    says that his silence posts nothing."""
    from whatifs import publish as PUB, notify as NT
    if not fid: fid, _ = PUB.drive_upload(path, f"{episode}.mp4", public=False)      # LIST D (D6): a retried hand-over passes the film it has in Drive (`fid`) - never a second upload
    script = " | ".join(f"{b.get('who')}: {b.get('line', '')}" for b in beats if b.get("line"))
    btn = [("Approve", f"SPECIAL APPROVE {episode}"), ("Remake", f"SPECIAL REMAKE {kind}")]
    head = f"Your new {'Short' if kind == 'short' else kind.replace('_', ' ')} waits for your Approve (nothing is posted yet)."      # finish-7dec 12: the thing and his tap first - the e-mail's subject is this sentence
    if seen: head += f" {seen}"                                    # K11 (MEND list): the stranger's one line, right after the thing and his tap
    if kind == "short":                                            # PART O O1: a Short made from his idea says so on its card
        from whatifs import touches as TO
        head += TO.idea_line(episode)
    tail = f" Watch: https://drive.google.com/file/d/{fid}/view  Script: {script[:600]}"; text = head + tail
    if not S("TWO_SCREENS_ON", bool):                              # RUL-U1f 3: his silence holds it for good - the card says so, before the script any cut meets first
        NT.send("special_review", head + " If you do nothing it stays unposted for good: while the line TWO_SCREENS_ON in your Sheet's Settings tab is FALSE, your silence posts nothing. Tap Approve to post it." + tail,
                btn, tier="now", urgent=True, episode=episode, default="not posted", expires_h=72, dedupe_key=f"special|{episode}")
    elif str(checks or "").lower() == "pass":                      # he is told what his silence does, and what no button can take back afterwards (item 150: an Undo wherever undoing is possible)
        h = max(1.0, float(wait_h or 0) or S("CREATIVE_REVIEW_WAIT_H", float))      # LIVE_AUDIT M2 (item 223): the pipeline's own cell for how long a checked video waits for his tap (never under 1 hour, as the cell says); PART O O3: a Short past the first ones waits SHORT_EYE_WAIT_H
        from whatifs import touches as TO
        if kind == "short" and TO.eye_on(): TO.eye_card(episode, str(c.get("title") or ""), h, tail, seen, fmt=str(c.get("format") or ""))      # JOB 30 E8: the first form-D films say their hour and a top Short; PART O O3: the same ONE row, reworked to Good / Don't publish
        else: NT.send("special_ready", head + f" If you do nothing for {h:g} hours it is posted by your silence, and Remake makes a new one instead; once it is public, only your own hand in each app takes it down." + tail,
                btn, tier="now", urgent=True, episode=episode, default=f"posted after {h:g} hours when its checks passed", expires_h=h, dedupe_key=f"special|{episode}")
    elif kind == "short":                                          # item 619 (the desk, JOB 4): a Short whose checks did not all run and pass is never put to him with an Approve
        return keep_short(None, episode, checks, fid=fid)
    else:                                                          # A SPECIAL WITH NO RECORDED CHECK RESULT IS NOT POSTED BY SILENCE (no expiry, no renewal)
        why = str(checks or "").strip() or "it has no check on record"      # LIVE_AUDIT M2: a Short whose checks did not all run and pass says which
        NT.send("special_review", (head + f" Your silence does not post it: {why}." + tail) if checks else text, btn, tier="now", urgent=True, episode=episode,
                default=f"not posted: {why}, so it waits for your tap", dedupe_key=f"special|{episode}")
    return {"status": "AWAITING_APPROVAL", "file": f"drive:{fid}"}

def _ready_silence(row):
    """v12 B-OWNER (PART 7): the default of a `special_ready` card that expired unanswered. The special is posted (`approve`, the function his tap
    calls) only when its Specials row still waits, uploads are open, nothing is paused and its own check result recorded at making is a pass;
    otherwise nothing is posted and the card is not renewed."""
    from whatifs import launch as LA, notify as NT
    from whatifs.manage import paused
    sid = str(row.get("episode_id") or "")
    rec = next((r for r in store().rows("Specials") if r.get("id") == sid), None)
    if not rec: out = f"not posted: {sid} not found"
    elif rec.get("status") != "AWAITING_APPROVAL": out = f"not posted: {sid} no longer waits ({rec.get('status')})"
    elif str(rec.get("checks") or "").lower() != "pass": out = f"not posted: {sid} has no check on record"
    elif NT.old_hold(rec, sid, keys=("made", "ts"), what="Short" if rec.get("kind") == "short" else "video"): out = f"not posted: {sid} was made more than CARD_OLD_DAYS days ago"      # JOB 26 D5: his silence never posts a film that old (he is asked once)
    elif not LA.uploads_open(): out = "not posted: uploads are not open"
    elif paused(): out = "not posted: the engine is paused"
    else: out = str(approve(sid))
    NT.outcome(row, (row.get("default_action") or out) if out.startswith("posted") else out)      # "Decided for you" says what his silence really did
    return out

def _close_unchecked(row, cards):
    """K13 (MEND list; the face audit's F7): a Short with an OPEN Approve card (`special_review` / `special_ready`, e.g. one the older code sent for a
    Short whose made file failed a check) whose record carries no pass of every check: each card is closed with one plain line, the Short is KEPT
    and he gets the existing held line (`keep_short`: no button, the checks in plain words, its film). The checks named are the Short's FAIL rows
    on Feature_Ledger; none on record = 'it has no check on record'."""
    sid = str(row.get("id") or ""); st = store()
    for m in cards: st.update("Owner_Actions", "id", m["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": "closed: not every check of this Short ran and passed", "channel": "self"})
    bad = sorted({str(x.get("feature")) for x in st.rows("Feature_Ledger") if x.get("episode_id") == sid and x.get("stage") in ("short", "short_file") and x.get("status") == "FAIL"})
    why = f"not every check ran and passed ({', '.join(bad)})" if bad else "it has no check on record"
    fid = str(row.get("file") or "").replace("drive:", "")
    upd = keep_short(None, sid, why, fid=fid); upd.pop("file", None)
    st.update("Specials", "id", sid, upd)
    return upd

def ready_sweep():
    """v12 B-OWNER (G8-1; the pattern of contract.review_sweep): every tick, a special or a Short that still waits and whose newest card is a
    `special_ready` that DEFAULTED is asked again - uploads that opened or a pause that ended lets it out; one without its check on record never.
    Returns how many were posted."""
    try:                                                            # LIST D (D6): a checked Short whose hand-over failed is handed over once more (shorts2.hand_again)
        from whatifs import shorts2 as SH2; SH2.hand_again()
    except Exception as e: log(f"the failed hand-overs were not tried again: {scrub(e)[:160]}", "WARN")
    try:                                                            # STAGE 1B item 2: a Short kept only because a look could not run is looked at again (shorts2.relook)
        from whatifs import shorts2 as SH2; SH2.relook()
    except Exception as e: log(f"the Shorts kept for a look that could not run were not looked at again: {scrub(e)[:160]}", "WARN")
    if not S("TWO_SCREENS_ON", bool): return 0
    from whatifs import notify as NT
    st = store(); msgs = st.rows("Owner_Actions"); n = 0
    for r in st.rows("Specials"):
        if r.get("kind") == "short" and str(r.get("checks") or "").strip().lower() != "pass":      # K13 (MEND list; F7): an open review of a Short that is NOT checked - a card of the older code
            mine = [m for m in msgs if m.get("kind") in ("special_ready", "special_review") and m.get("episode_id") == r.get("id") and m.get("status") in ("OPEN", "QUEUED")]
            if mine:
                try: _close_unchecked(r, mine)
                except Exception as e: log(f"the open review of the unchecked Short {r.get('id')} was not closed: {scrub(e)[:160]}", "WARN", r.get("id"))
                continue
        if r.get("status") != "AWAITING_APPROVAL": continue
        mine = [m for m in msgs if m.get("kind") in ("special_ready", "special_review") and m.get("episode_id") == r.get("id")]
        if not mine or mine[-1].get("kind") != "special_ready" or mine[-1].get("status") != "DEFAULTED": continue
        if NT.old_hold(mine[-1], r.get("id"), what="Short" if r.get("kind") == "short" else "video"): continue      # MEND3 M6: a card older than CARD_OLD_DAYS (a long pause) is never asked again: nothing posted; REST W4: he is asked once
        try:
            if str(_ready_silence(mine[-1])).startswith("posted"): n += 1
        except Exception as e: log(f"a special his silence should post was not posted, tried again at the next tick: {scrub(e)[:160]}", "WARN", r.get("id"))
    return n

def _answer(row, choice):
    p = str(choice).split()
    if len(p) >= 3 and p[0].upper() == "SPECIAL" and p[1].upper() in ("GOOD", "STOP"):      # PART O O3: his eye on a ready Short
        from whatifs import touches as TO
        return TO.eye_good(p[2]) if p[1].upper() == "GOOD" else TO.eye_stop(p[2])
    if len(p) >= 3 and p[0].upper() == "SPECIAL" and p[1].upper() == "APPROVE":
        return approve(p[2], replace=len(p) > 3 and p[3].upper() == "REPLACE")
    if len(p) >= 3 and p[0].upper() == "SPECIAL" and p[1].upper() == "REMAKE":
        try:
            from whatifs.manage import paused
            from whatifs import builds as BL, notify as NT
            ep = str(row.get("episode_id") or "")
            was = dict(next((r for r in store().rows("Specials") if r.get("id") == ep), {}) or {}); s = str(was.get("status") or "")
            if s != "AWAITING_APPROVAL": return f"not changed: that {p[2]} is {s.lower() or 'not on the sheet'} - no new one is asked for"      # T9b (R-d): never on a Short public already
            from whatifs import makeup as MU
            try: MU.turn()                                                                                 # R-c (job 26): the month's turn reads it before it is given up
            except Exception as x: log(f"the month's make-up turn was not read ({scrub(x)[:120]})", "WARN")
            store().update("Specials", "id", ep, {"status": REMADE}); NT.close_key(f"special|{ep}", "a new one was asked for")      # T9 (F16): the old one is his refusal - kept, never posted
            try:
                if was.get("kind") == "short": MU.lost_late(was)                                          # R-c: made in an earlier month - its place is carried into this one
            except Exception as x: log(f"{ep}: its place was not carried ({scrub(x)[:120]})", "WARN", ep)
            if p[2] in ("special", "cast_intro"): return "nothing was started: special reels and the cast introduction are no longer made. The old one is kept, not posted"
            if paused() and p[2] != "short": return f"nothing was started: the pipeline is paused. The old {p[2]} is kept, not posted; no schedule makes a new {p[2]} - after your Resume, one is made when you ask for it"      # JOB 26 D8: a cast intro is started by hand only (special.yml)
            if paused(): return f"nothing was started: the pipeline is paused. The old {p[2]} is kept, not posted; a new one is made after your Resume, at the next start its schedule allows"      # T9 (F48) + T9b (R-a): no paid job starts in a pause, and no Short is left waiting with no card
            from whatifs import publicdoor as DOOR
            if p[2] == "short" and DOOR.felt_lock(): return f"nothing was started: {DOOR.felt_lock()}. The old short is kept, not posted"
            if not BL.dispatch("special.yml", {"kind": p[2], "skip_wait": "true"}): return "remake could not start: GitHub did not take the job; the old one is kept, not posted"
            return f"a new {p[2]} is asked for: it is made at the next start the cadence allows; you get its card"
        except Exception as e:
            try:                                                      # JOB 26 D7: nothing was done - his card is open again (contract._answer's pattern), with no default:
                if row.get("id"): store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": "", "default_action": "", "expires_at": ""})      # his Remake stands, so his silence never posts it
            except Exception as x: log(f"the Remake card {row.get('id')} was not opened again: {scrub(x)[:120]}", "WARN")
            return f"remake could not start: {scrub(e)[:80]} - the old one is not posted; tap Remake again"
    return "recorded"

REMADE = "HELD (his word: a new one was asked for)"      # T9 (F16): a Short he tapped Remake on - his word's family (shorts2._refused): kept, never posted

def _kept_answer(row, choice):
    """K3 (c): his answer to the breaker card. "Post it" posts the last kept Short through the existing approve path (his word over its failed
    check: release.approved(kept_ok=True)); "Keep it" keeps it. Either clears the stop (shorts2._breaker_said reads the answered card)."""
    p = str(choice).split()
    if len(p) >= 4 and p[0].upper() == "SHORTS" and p[1].upper() == "KEPT" and p[2].upper() == "POST":
        from whatifs import shorts2 as SH2                          # REVIEW1 S3: his word overrules a JUDGEMENT only - never a measured fault or a check that did not run
        row = next((r for r in store().rows("Specials") if r.get("id") == p[3]), None)
        if not row or not SH2.judged_only(row): return "kept: it has a fault the pipeline found, so it is not posted; the next Short is made at once"
        out = str(approve(p[3], kept=True))
        if out.startswith("posted ") or " is approved and waits" in out:      # REVIEW1 S11: posted on his word - its "kept, not posted" row leaves his list
            from whatifs import notify as NT; NT.close_key(f"special|{p[3]}", "you posted it")
        return out
    return "kept: nothing is posted; the next Short is made at once"

def approve(sid, replace=False, kept=False):
    """v12 B10 (REV1 6): an approved SHORT goes out through the release sheet (`release.approved`). Code posts no special, and no Short by the
    older door: a tap on a card sent before B10 gets the plain line and changes nothing - no file is fetched, no earlier intro is hidden."""
    st = store(); row = next((r for r in st.rows("Specials") if r.get("id") == sid), None)
    if not row: return f"{sid} not found"
    what = "Short" if row.get("kind") == "short" else "Special"
    if what == "Short":
        from whatifs import release as REL
        if REL.on(): return REL.approved(sid) if not kept else REL.approved(sid, kept_ok=True)      # K13: the release rule is asked there; kept=True only for his "Post it" on the kept Shorts' card (K3)
    st.update("Specials", "id", sid, {"status": "HELD"})
    return f"{what} {sid} is made and kept. Code posts no {what.lower()}: post it by hand, or leave it."

def register():
    from whatifs import notify as NT
    NT.register("special_review", on_answer=_answer)
    NT.register("special_ready", on_answer=_answer, on_default=_ready_silence)      # v12 B-OWNER (R17 (7 d)): his Approve on the turned card posts it
    NT.register("shorts_kept", on_answer=_kept_answer)                              # K3 (c): the breaker card - Post it / Keep it

