"""Bait clips: one 3:4 teaser cut from a finished long film and posted once to Instagram and Facebook. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, os, shutil, subprocess, tempfile
from PIL import Image, ImageDraw
from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, scrub, store
from whatifs import drawn as DR, paintalive as PA, paintcut as PC, paintfilm as PF, release as REL, setfilm as SF, setplan as SPL, storyshort as ST
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709
KIND, SETTING = "baitclip", "BAIT_CLIP_ON"
MIN_S, MAX_S, WANT_S, FREEZE_S, BREATH_S = 14.0, 22.0, 18.0, 0.6, 0.25
SIZE, FILM_Y, FILM_H, CLAIM_BOTTOM, TEXT_W, MIN_GLYPH = (1080, 1920), 330, 1440, 320, 960, 78
FILM_LINE = "WHOLE FILM ON YOUTUBE"
AT_X = {"left": .32, "centre": .5, "center": .5, "middle": .5, "right": .68, "low": .5, "high": .5}
STRONG = set("jump fall throw grab lift slam hit crash burst panic shiver hide run point turn hug laugh celebrate slap kick break drop push pull".split())
QUIET = set("none freeze still stand idle hold blink look smile talk listen sit".split()) | {""}
def on(): return bool(S("BAIT_CLIP_ON", bool))
def _num(v, d=None):
    try: return float(v)
    except (TypeError, ValueError): return d
def _one(s): return " ".join(str(s or "").split())
def _paper(script, paper=None): b = script if isinstance(script, dict) else {}; return b, (paper if isinstance(paper, dict) else b.get("paper") if isinstance(b.get("paper"), dict) else {})
def _voice(script, voice=None):
    b = script if isinstance(script, dict) else {}; v = dict(voice) if isinstance(voice, dict) else {}
    if "clock" not in v and isinstance(v.get("words"), list) and isinstance(v.get("lines"), list): v = {"clock": v, "seconds": v.get("seconds")}
    if not isinstance(v.get("clock"), dict) and isinstance(b.get("clock"), dict): v["clock"] = b["clock"]
    if not _num(v.get("seconds")): v["seconds"] = _num(b.get("seconds"), 0.0) or 0.0
    return v
def _words(script, voice=None):
    return [{"w": str(w.get("w") or ""), "t0": _num(w.get("t0")), "t1": _num(w.get("t1"))} for w in ((_voice(script, voice).get("clock") or {}).get("words") or []) if isinstance(w, dict) and _num(w.get("t0")) is not None and _num(w.get("t1")) is not None and _num(w.get("t1")) > _num(w.get("t0"))]
def _times(script, voice=None):
    b, _p = _paper(script); v = _voice(b, voice); lines = b.get("lines") or []
    try:
        if lines and (lt := PF.line_times(b, v)) and len(lt) == len(lines): return lt
    except Exception: pass
    return [(i * 2.0, i * 2.0 + 1.7) for i in range(len(b.get("rows") or lines))]
def _end(script, voice=None):
    ws = _words(script, voice); ts = _times(script, voice)
    return ws[-1]["t1"] if ws else ts[-1][1] if ts else (_num(_paper(script)[0].get("seconds"), 0.0) or 0.0)
def _in_word(t, ws): return any(w["t0"] + 1e-4 < t < w["t1"] - 1e-4 for w in ws)
def _snap(t, ws):
    for w in ws:
        if w["t0"] + 1e-4 < t < w["t1"] - 1e-4: return w["t0"]
    return t
def _deeds(b, pdoc, times, cutoff):
    lines, rows = b.get("lines") or [], b.get("rows") or []; cl = (_voice(b).get("clock") or {}).get("lines") or []; ws = _words(b); by = {}; out = []
    for r in (r for r in rows if isinstance(r, dict) and isinstance(r.get("line"), int) and not isinstance(r.get("line"), bool)): by.setdefault(r["line"], []).append(r)
    def add(i, w, name, word=0):
        if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(times) or times[i][0] >= cutoff - .05: return
        l = lines[i] if i < len(lines) and isinstance(lines[i], dict) else {}; t = times[i][0]
        if l.get("answer") or l.get("story_end") or l.get("find") or l.get("ask"): return
        if i < len(cl) and isinstance(cl[i], dict) and isinstance(cl[i].get("first"), int):
            k = _num(word, None)
            if k is None:      # filmlaws: a moment's "word" is a word of its line
                from whatifs import filmlaws as FL
                own = ws[cl[i]["first"]:int(cl[i].get("last", cl[i]["first"])) + 1]; k = next((n for n, x in enumerate(own) if FL._word(x["w"]) == FL._word(word)), 0)
            fi = cl[i]["first"] + int(k); t = ws[fi]["t0"] if 0 <= fi < len(ws) else t
        out.append({"line": i, "t": min(max(t, times[i][0]), max(times[i][0], times[i][1] - .01)), "strength": w, "name": name})
    for m in pdoc.get("moments") or []:
        if isinstance(m, dict) and isinstance(m.get("line"), int): add(m["line"], 8.0, "moment", m.get("word", 0))
    for i, (a, _z) in enumerate(times):
        l = lines[i] if i < len(lines) and isinstance(lines[i], dict) else {}
        if l.get("climax") or l.get("strike"): add(i, 10.0 if l.get("climax") else 7.0, "climax" if l.get("climax") else "strike")
        for r in by.get(i, []):
            move = str(r.get("move") or "").strip().lower(); best, name = (2.0 if move in ("walk", "sneak") else 8.0 if move in STRONG else 4.0) if move and move not in QUIET else 0.0, move if move and move not in QUIET else ""
            poses = [str(w.get("pose") or w.get("action")).strip().lower() for w in (r.get("who") or []) + (r.get("beats") or []) if isinstance(w, dict) and (w.get("pose") or w.get("action"))]
            ps = [(8.0 if p in STRONG else 3.0, p) for p in poses if p not in QUIET]
            if ps and max(ps)[0] > best: best, name = max(ps)
            if best: add(i, best, name, r.get("word", 0))
    return out
def _none(b, why):
    log(f"bait: no clip from '{_one(b.get('title'))}': {why}", "INFO", _one(b.get("title")) or "bait"); return None
def pick(script, voice=None, paper=None):
    b, pdoc = _paper(script, paper); v = _voice(b, voice); ws = _words(b, v); times = _times(b, v)
    total = max(v.get("seconds", 0.0), _num(b.get("seconds"), 0.0) or 0.0, times[-1][1] if times else 0.0, ws[-1]["t1"] if ws else 0.0)
    if total <= 0 or not times: return _none(b, "no timeline")
    cuts = [total * .8]; lines = b.get("lines") or []
    cuts += [times[i][0] for i, l in enumerate(lines) if i < len(times) and isinstance(l, dict) and (l.get("answer") or l.get("story_end") or l.get("find"))]
    cuts += [times[x][0] for key in ("answer", "story_end") for x in [pdoc.get(key) if isinstance(pdoc, dict) else None] if isinstance(x, int) and not isinstance(x, bool) and 0 <= x < len(times)]
    f = pdoc.get("find") if isinstance(pdoc, dict) else None
    if isinstance(f, dict) and isinstance(f.get("where_line"), int) and 0 <= f["where_line"] < len(times): cuts.append(times[f["where_line"]][0])
    places = [str((l.get("place") or l.get("set") or "") if isinstance(l, dict) else "") for l in lines]      # a line in the film's last place (the hidden thing's place) is never inside the piece
    if len(set(places)) > 1:
        k = next(i for i in range(len(places)) if all(x == places[-1] for x in places[i:]))
        if k < len(times): cuts.append(times[k][0])
    cutoff = min(cuts)
    try: from whatifs import besidehit as BH; peak_t = float(BH._peak(b, v))
    except Exception: peak_t = total * .5
    if peak_t <= 0 or peak_t >= cutoff or peak_t > total * .8: return _none(b, "the highest moment is after the answer or in the last fifth")
    deeds = _deeds(b, pdoc, times, cutoff)
    if not deeds: return _none(b, "no deed to open on")
    ends = [w["t1"] for w in ws if w["t1"] >= peak_t] or [z for _a, z in times if z >= peak_t]; best = None; peak_i = max((i for i, (a, z) in enumerate(times) if a <= peak_t <= z), default=0)
    for d in deeds:
        start = _snap(d["t"], ws)
        if abs(start - d["t"]) > .4 or start > peak_t + 1e-6: continue
        for speech in ends:
            fin = speech + FREEZE_S; dur = fin - start
            if not (MIN_S - 1e-6 <= dur <= MAX_S + 1e-6) or fin > cutoff + 1e-6 or _in_word(fin, ws) or _in_word(start, ws): continue
            pos = (peak_t - start) / dur; score = -abs((speech - start) - WANT_S) - abs(pos - .45) * 6 + d["strength"] * .05
            c = {"t0": round(start, 3), "t1": round(fin, 3), "seconds": round(dur, 3), "freeze": round(speech, 3), "sound_end": round(speech + BREATH_S, 3), "peak_at": round(peak_t, 3), "peak_pos": round(pos, 3), "deed": d["line"], "deed_name": d["name"], "peak": peak_i}
            if best is None or score > best[0]: best = (score, c)
    if best is None: return _none(b, "no clean cut of 14 to 22 seconds")
    c = best[1]; f = b.get("focus", pdoc.get("focus", .5)) if isinstance(b.get("focus", pdoc.get("focus", .5)), (int, float)) else .5; c["focus"] = max(0.0, min(1.0, float(f))); return c
def _at_x(v, d=.5): return max(0.0, min(1.0, _num(v[0]))) if isinstance(v, (list, tuple)) and v and _num(v[0]) is not None else (AT_X.get(str(v or "").strip().lower(), d) if isinstance(v, str) else d)
def _focus_of(plan, shot, fields):
    xs = []
    try: ds = PC._descs(plan, shot, fields, None) if isinstance(plan, dict) else []
    except Exception: ds = []
    for d in ds:
        L = d.get("plan") or {}; kind = d.get("kind")
        if kind == "poses":
            if got := [_at_x(q.get("to")) for q in L.get("poses") or [] if isinstance(q, dict) and q.get("to") is not None]: xs.append(sum(got) / len(got))
        elif kind in ("alive", "face"):
            sh = L.get("shift") if isinstance(L.get("shift"), (list, tuple)) else [0, 0]; sx = _num(sh[0], 0.0) if sh else 0.0; sc = _num(L.get("size"), 1.0) or 1.0
            eyes = PC._eyes(d.get("field") or {}); ex = sum(float(e[0]) for e in eyes) / len(eyes) if eyes else .5; xs.append(max(0.0, min(1.0, .5 + sx + (ex - .5) * sc)))
    if not xs: xs = [_at_x(l.get("at", "centre")) for l in (shot.get("layers") if isinstance(shot, dict) else []) or [] if isinstance(l, dict) and ("alive" in l or "face" in l)]
    return ((min(xs) + max(xs)) / 2.0 if len(xs) > 1 else xs[0]) if xs else .5
def focus_windows(script, voice=None, t0=0.0, t1=None, default=.5):
    b, _p = _paper(script); v = _voice(b, voice); painted = b.get("painted") if isinstance(b.get("painted"), dict) else None; end = float(t1) if t1 is not None else _end(b, v); lo, hi = float(t0), end
    if not painted: return [(lo, hi, float(default))]
    try: times = PF.shot_times(b, v)
    except Exception: times = []
    if not times: return [(lo, hi, float(default))]
    shots, plans, fields = painted.get("shots") or [], PA.bared(painted.get("plans")), painted.get("fields") or {}; out = []
    for i, (a, z) in enumerate((float(a), float(z)) for a, z in times):
        pl, sh_ = plans[i] if i < len(plans) else None, shots[i] if i < len(shots) else None; vs = [(a, z, pl, sh_)]
        if isinstance(pl, list) and pl:      # a shot of several views: each its own window
            cs = (sh_.get("cuts") if isinstance(sh_, dict) else None) or []; vs, x = [], a
            for n, v1 in enumerate(p if isinstance(p, dict) else {} for p in pl):
                y = z if n == len(pl) - 1 else min(z, x + _num(v1.get("secs"), 0.0)); vs.append((x, y, v1, dict(sh_, **cs[n]) if len(cs) == len(pl) and isinstance(cs[n], dict) else sh_)); x = y
        for x, y, v1, s1 in vs:
            if y > x and y > lo + 1e-6 and x < hi - 1e-6: out.append((max(x, lo), min(y, hi), _focus_of(v1, s1, fields)))
    return out or [(lo, hi, float(default))]
def _split(words, n, measure):
    if len(words) <= n: return [words]
    if n == 2:
        return min(([words[:i], words[i:]] for i in range(1, len(words))), key=lambda r: (max(measure(r[0]), measure(r[1])), abs(len(r[0]) - len(r[1]))))
    return min(([words[:i], words[i:j], words[j:]] for i in range(1, len(words) - 1) for j in range(i + 1, len(words))), key=lambda r: (max(measure(x) for x in r), max(map(len, r)) - min(map(len, r))))
def claim_rows(text, end=False):
    text = _one(text)
    if not text: return []
    words = text.split(); probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    if end:
        fs = 76; f = DR.font(fs); sw = max(4, int(round(fs * .055))); bb = probe.textbbox((0, 0), text, font=f, stroke_width=sw); nw, h = bb[2] - bb[0], bb[3] - bb[1]; scale = min(1.0, TEXT_W / max(1, nw)); w = nw * scale; return [{"text": text, "width": w, "height": h, "x": (SIZE[0] - w) / 2.0, "y": CLAIM_BOTTOM - h, "size": fs, "stroke": sw, "scale": scale, "words": [{"text": x, "yellow": False} for x in words]}]
    def measure_at(fs, sw, gs):
        f = DR.font(fs); out = []
        for g in gs:
            s = " ".join(g); bb = probe.textbbox((0, 0), s, font=f, stroke_width=sw); ag = probe.textbbox((0, 0), "Ag", font=f, stroke_width=sw); out.append((bb[2] - bb[0], max(bb[3] - bb[1], ag[3] - ag[1])))
        return out
    count = 2 if len(text) <= 60 else 3; chosen = None
    for fs in range(76, 37, -1):
        sw = max(3, int(round(fs * .055))); f = DR.font(fs); measure = lambda xs: probe.textbbox((0, 0), " ".join(xs), font=f, stroke_width=sw)[2] - probe.textbbox((0, 0), " ".join(xs), font=f, stroke_width=sw)[0]
        groups = _split(words, count, measure); vals = measure_at(fs, sw, groups)
        if len(text) <= 60 and any(h < MIN_GLYPH for _w, h in vals): continue
        gap = 6 if len(groups) == 2 else 3; total = sum(h for _w, h in vals) + gap * max(0, len(groups) - 1)
        if total <= CLAIM_BOTTOM - 150: chosen = (fs, sw, groups, vals, gap, total); break
    fs, sw, groups, vals, gap, total = chosen; scale = min(1.0, TEXT_W / max(1, max(w for w, _h in vals))); y = CLAIM_BOTTOM - total
    flat = [(gi, wi, wd) for gi, g in enumerate(groups) for wi, wd in enumerate(g)]; clean = [wd.strip(".,!?;:\"'") for _gi, _wi, wd in flat]; strong = [i for i, wd in enumerate(clean) if wd.lower() in STRONG]
    ypick = max(strong or list(range(len(flat))), key=lambda i: (len(clean[i]), -i)) if flat else -1; idx = 0; out = []
    for g, (nw, h) in zip(groups, vals):
        words_out = [{"text": wd, "yellow": idx + j == ypick} for j, wd in enumerate(g)]; idx += len(g)
        out.append({"text": " ".join(g), "width": nw * scale, "height": h, "x": (SIZE[0] - nw * scale) / 2.0, "y": y, "size": fs, "stroke": sw, "scale": scale, "words": words_out}); y += h + gap
    return out
def _overlay(text, path, size=SIZE, end=False):
    im = Image.new("RGBA", tuple(size), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    for r in claim_rows(text, end=end):
        f, sw = DR.font(r["size"]), r["stroke"]; bb = dr.textbbox((0, 0), r["text"], font=f, stroke_width=sw); nw, nh = max(1, bb[2] - bb[0]), max(1, bb[3] - bb[1]); layer = Image.new("RGBA", (nw, nh), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer); pen = -bb[0]
        for wd in r["words"]:
            ld.text((pen, -bb[1]), wd["text"], font=f, fill=(255, 214, 0, 255) if wd["yellow"] else (255, 255, 255, 255), stroke_width=sw, stroke_fill=(8, 8, 8, 255)); pen += ld.textlength(wd["text"], font=f) + ld.textlength(" ", font=f)
        w = max(1, int(round(r["width"]))); layer = layer.resize((w, nh), Image.LANCZOS) if w != nw else layer; im.alpha_composite(layer, (int(round(r["x"])), int(round(r["y"]))))
    im.save(path, "PNG"); return path
def _probe(path): r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate,duration:format=duration", "-of", "json", str(path)], capture_output=True, text=True, check=True); j = json.loads(r.stdout); vs = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {}); n, d = (vs.get("avg_frame_rate") or "25/1").split("/"); return {"w": int(vs.get("width", 0)), "h": int(vs.get("height", 0)), "fps": (float(n) / float(d)) if float(d or 0) else 25.0, "audio": any(s.get("codec_type") == "audio" for s in j.get("streams", [])), "sec": _num(j.get("format", {}).get("duration"), _num(vs.get("duration"), 0.0)) or 0.0}
def _sample_color(src, t):
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(src), "-frames:v", "1", "-vf", "scale=1:1:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True, timeout=30)
        if len(r.stdout) >= 3: return tuple(max(0, min(40, int(x * .20))) for x in r.stdout[:3])
    except Exception: pass
    return (10, 10, 12)
def _focus_expr(windows, t0, live):
    out = [(min(live, b - t0), max(0.0, min(1.0, x))) for a, b, x in windows if min(live, b - t0) > max(0.0, a - t0) + 1e-4]
    if not out: return "0.5"
    expr = f"{out[-1][1]:.5f}"
    for z, x in reversed(out): expr = f"if(lt(t,{z:.5f}),{x:.5f},{expr})"
    return expr
def render(src, out, cut, script=None, voice=None, row=None, text=None, focus=None, paper=None):
    b, pdoc = _paper(script, paper); t0, t1 = float(cut.get("t0", 0)), float(cut.get("t1", 0)); dur = t1 - t0
    if dur <= 0: raise ValueError("bait clip has no length")
    info = _probe(src); 
    if t1 > info["sec"] + .12: raise ValueError(f"bait clip needs {t1:.2f}s, film has {info['sec']:.2f}s")
    freeze = min(max(_num(cut.get("freeze"), t1 - FREEZE_S), t0 + .05), t1); live = max(.05, min(t1, freeze) - t0); frozen = max(0.0, t1 - (t0 + live)); sound_s = max(.02, min(dur, _num(cut.get("sound_end"), freeze + BREATH_S) - t0)); fps = info["fps"]
    win = focus_windows(b, voice, t0, min(t1, t0 + live), default=focus if focus is not None else .5) if b.get("painted") else [(t0, t0 + live, focus if focus is not None else .5)]
    xexpr = _focus_expr(win, t0, live); c0 = "0x%02x%02x%02x" % _sample_color(src, t0 + min(.3, live / 2)); os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True); tmp = tempfile.mkdtemp(prefix="baitrender_"); cp, ep = os.path.join(tmp, "claim.png"), os.path.join(tmp, "end.png")
    _overlay(text if text is not None else text_for(row or {}, b, pdoc), cp); _overlay(FILM_LINE, ep, end=True); fr = max(0.0, min(dur, live))
    fc = (f"[0:v]trim=end={live:.5f},setpts=PTS-STARTPTS,fps={fps:.6f},crop=w='2*trunc(ih*3/8)':h='2*trunc(ih/2)':x='max(0,min(in_w-out_w,{xexpr}*in_w-out_w/2))':y=0,scale=1080:1440:flags=lanczos,tpad=stop_mode=clone:stop_duration={frozen:.5f},trim=duration={dur:.5f},setpts=PTS-STARTPTS,format=yuv420p[film];color=c={c0}:s=1080x1920:r={fps:.6f}:d={dur:.5f}[bg];[bg][film]overlay=0:{FILM_Y}:shortest=1[base];[base][1:v]overlay=0:0:enable='lt(t,{fr:.5f})'[wc];[wc][2:v]overlay=0:0:enable='gte(t,{fr:.5f})'[v]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.3f}", "-t", f"{dur + .2:.3f}", "-i", str(src), "-loop", "1", "-framerate", f"{fps:.6f}", "-i", cp, "-loop", "1", "-framerate", f"{fps:.6f}", "-i", ep]
    if info["audio"]:
        fc += f";[0:a]atrim=duration={sound_s:.5f},asetpts=PTS-STARTPTS,afade=t=out:st={max(0.0, sound_s - .04):.5f}:d=0.04[a]"
        cmd += ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{dur:.5f}", "-c:v", "libx264", *TC.TAGS, "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "21", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
    else: cmd += ["-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.5f}", "-an", "-c:v", "libx264", *TC.TAGS, "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "21", "-movflags", "+faststart", str(out)]
    try: subprocess.run(cmd, check=True, timeout=600)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    return out
def _dare(row=None, script=None, paper=None):
    b, p = _paper(script, paper); d = p.get("dare") if isinstance(p.get("dare"), dict) else b.get("dare") if isinstance(b.get("dare"), dict) else {}
    return {"claim": _one(d.get("claim")), "ask": _one(d.get("ask")), "title": _one(b.get("title") or ((row or {}).get("title") if isinstance(row, dict) else ""))}
def text_for(row=None, script=None, paper=None): d = _dare(row, script, paper); return d["claim"] or d["title"] or FILM_LINE
def caption(row=None, script=None, paper=None, **kw):
    d = _dare(row, script, paper); parts = []
    for s in (d["ask"] or "Would you do this?", d["title"], FILM_LINE):
        s = _one(s)
        if s and all(s.casefold().strip(" .!?") != x.casefold().strip(" .!?") for x in parts): parts.append(s)
    return "\n".join(parts)
def _state(fid):
    row = next((r for r in ST.rows(KIND) if str(r.get("id")) == str(fid)), None)
    try: d = json.loads((row or {}).get("json") or "{}")
    except Exception: d = {}
    return d if isinstance(d, dict) else {}
def _keep(fid, st, now=None): SPL._row(KIND, str(fid), now or now_utc(), json=SPL._js(st))
def _spec(fid): return next((r for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None)
def films(now=None): from whatifs import scenecut as SC; return SC.films(now or now_utc())
def _ny(): from zoneinfo import ZoneInfo; return ZoneInfo("America/New_York")
def _ist(): from whatifs.notify import IST; return IST
def slots():
    try: return sorted({int(x) % 24 for x in str(S("STORY_SLOTS_ET") or "").split(",") if x.strip()})
    except Exception: return [9, 13, 18, 21]
def at_slot(now=None): now = now or now_utc(); return now.astimezone(_ny()).hour in slots()
def next_slot(now=None):
    now = now or now_utc(); ny = _ny(); here = now.astimezone(ny)
    for k in (0, 1, 2):
        d = here.date() + dt.timedelta(days=k)
        for h in slots():
            if (t := dt.datetime(d.year, d.month, d.day, h, tzinfo=ny)) >= now: return t.astimezone(dt.timezone.utc)
    return None
def _day(now): return now.astimezone(_ist()).date()
def _at_of(v):
    try: return parse_iso(v.get("at") or v.get("posted") or v.get("date") if isinstance(v, dict) else v)
    except Exception: return None
def day_reels(now=None, exclude=""):
    now = now or now_utc(); day = _day(now); out = set()
    for r in store().rows("Release_Sheet"):
        rid = str(r.get("id") or "")
        if str(r.get("platform") or "") not in ("instagram", "facebook") or not rid or rid == str(exclude) or not str(r.get("native_id") or "").strip(): continue
        sent = json.loads(r.get("sent") or "{}") if isinstance(r.get("sent"), str) else (r.get("sent") or {})
        if (at := _at_of(sent) or parse_iso(r.get("ts"))) and at.astimezone(_ist()).date() == day: out.add(rid)
    for r in store().rows("Specials"):
        rid = str(r.get("id") or "")
        if rid and rid != str(exclude) and (str(r.get("ig") or "").strip() or str(r.get("fb") or "").strip()) and (at := parse_iso(r.get("made") or r.get("ts"))) and at.astimezone(_ist()).date() == day: out.add(rid)
    for r in ST.rows(KIND):
        rid = str(r.get("id") or "")
        if not rid or rid == str(exclude): continue
        try: d = json.loads(r.get("json") or "{}")
        except Exception: d = {}
        if (at := _at_of(d.get("posted") or d.get("at") if isinstance(d, dict) else None)) and at.astimezone(_ist()).date() == day: out.add(rid)
    return out
def day_taken(now=None, exclude=""): return bool(day_reels(now, exclude))
def _back(fid, wd, what):
    if what not in SF._rows({"id": str(fid)}): return False
    try: SF._back({"id": str(fid)}, wd, what); return True
    except Exception as e: log(f"bait of {fid}: its kept {what} was not read ({scrub(e)[:120]})", "WARN", str(fid)); return False
def _load_paper(fid, wd):
    try:
        from whatifs import comicfilm as CF; p = CF.paper_of(str(fid))
        if isinstance(p, dict) and p.get("lines"): return p
    except Exception: pass
    for n in ("script.json", "comic.json"):
        if os.path.exists(fp := os.path.join(wd, n)):
            try: d = json.loads(open(fp, encoding="utf-8").read())
            except Exception: d = None
            if isinstance(d, dict) and d.get("lines"): return d
    return None
def _ensure_clip(fid, row, now=None, wd=None):
    wd = wd or os.path.join(WORK, f"{fid}_bait"); os.makedirs(wd, exist_ok=True); baked, mj = os.path.join(wd, "bait.mp4"), os.path.join(wd, "bait.json")
    if not os.path.exists(baked): _back(fid, wd, "bait")
    meta = {}
    if os.path.exists(mj):
        try: meta = json.loads(open(mj, encoding="utf-8").read())
        except Exception: pass
    paper = _load_paper(fid, wd) or {}; pp = paper.get("paper") if isinstance(paper.get("paper"), dict) else {}; c = meta.get("chosen") if isinstance(meta, dict) else None
    if not isinstance(c, dict) or "t0" not in c or "t1" not in c: c = None
    if not os.path.exists(baked):
        if not paper: return None, None, None, None
        if c is None: c = pick(paper)
        if not c: return None, None, paper, None
        src = os.path.join(wd, "film.mp4")
        if not os.path.exists(src): _back(fid, wd, "film")
        if not os.path.exists(src) and (row or {}).get("file"):
            from whatifs import publish as PUB
            try: PUB.drive_download(str(row["file"]).removeprefix("drive:"), src)
            except Exception: pass
        if not os.path.exists(src): return None, c, paper, None
        rw = row or _spec(fid) or {}; txt = text_for(rw, paper, pp); cap = caption(rw, paper, pp)
        render(src, baked, c, script=paper, row=rw, text=txt, paper=pp)
        meta = {"chosen": c, "t0": c["t0"], "t1": c["t1"], "seconds": c["seconds"], "focus": c.get("focus", .5), "text": txt, "caption": cap}
        open(mj, "w", encoding="utf-8", newline="\n").write(json.dumps(meta))
        try: SF._store({"id": str(fid)}, "bait", wd, ["bait.mp4", "bait.json"], meta)
        except Exception as e: log(f"bait of {fid}: kept copy not stored ({scrub(e)[:100]})", "WARN", str(fid))
    if not c and isinstance(meta, dict): c = meta.get("chosen") or {}
    return baked, c, paper, (meta or {}).get("caption") or None
def _public_now(row, now):
    if not isinstance(row, dict) or row.get("kind") != SF.KIND or row.get("format") != "comic" or not str(row.get("yt_id") or "").strip() or str(row.get("status") or "").upper() != "POSTED": return False
    try: from whatifs import publicdoor as DOOR; return bool(DOOR.may_go_public(str(row.get("id") or ""), "R12", kind="bait", now=now)[0])
    except Exception: return False
def _post(fid, baked, c, paper, meta, row, now):
    pp = paper.get("paper") if isinstance(paper, dict) and isinstance(paper.get("paper"), dict) else {}
    for r in REL.records(fid):      # an earlier publishing call without an answer: asked first, never sent again blind
        if r.get("kind") == "bait" and REL._ask_reel(r.get("platform"), fid, r, now).get("native_id") and r.get("state") != REL.DONE: REL._save(fid, r.get("platform"), now, state=REL.DONE, note="baitclip")
    return REL.post_bait(fid, baked, caption(row or _spec(fid) or {}, paper or {}, pp), now)
def post(fid, now=None, force=False):
    now = now or now_utc(); fid = str(fid)
    if not on(): return {"ok": False, "skipped": "off", "id": fid}
    row = _spec(fid)
    if not row: return {"ok": False, "why": f"{fid} is not on Specials", "id": fid}
    st = _state(fid); native = st.get("native") if isinstance(st.get("native"), dict) else {}
    if st.get("posted") or (native.get("instagram") and native.get("facebook")): return {"ok": True, "skipped": "already posted", "id": fid, "ig": st.get("ig"), "fb": st.get("fb")}
    if not _public_now(row, now): return {"ok": False, "waiting": "the long film is not public on YouTube yet", "id": fid}
    if not force and not at_slot(now): return {"ok": False, "waiting": "waiting for an ET slot of STORY_SLOTS_ET", "id": fid}
    if not force and day_taken(now, fid): return {"ok": False, "waiting": "a reel is already on this day", "id": fid}
    wd = os.path.join(WORK, f"{fid}_bait"); baked, c, paper, cap = _ensure_clip(fid, row, now, wd)
    if not baked or not os.path.exists(baked): return {"ok": False, "why": "no bait piece can be cut from this film", "id": fid}
    try: got = _post(fid, baked, c, paper or {}, {}, row, now)
    except Exception as e: log(f"bait of {fid}: posting failed ({scrub(e)[:160]})", "WARN", fid); return {"ok": False, "why": scrub(e)[:200], "id": fid}
    st = _state(fid); st.update({"posted": iso(now), "date": str(_day(now)), "at": iso(now), "ig": got.get("instagram"), "fb": got.get("facebook"), "native": got, "chosen": c}); _keep(fid, st, now)
    try: store().update("Specials", "id", fid, {"ig": got.get("instagram") or "", "fb": got.get("facebook") or ""})
    except Exception: pass
    return {"ok": True, "id": fid, "ig": got.get("instagram"), "fb": got.get("facebook"), "clip": c}
def _film_id(row): return str(next((row[k] for k in ("id", "film", "lid", "fid") if row.get(k)), "")) if isinstance(row, dict) else str(row or "")
def run(fid, now=None, by_hand=False, force=False):
    now = now or now_utc(); fid = (fid[0] if fid else "") if isinstance(fid, (list, tuple)) else fid; fid = _film_id(fid)
    if not on(): return {"ok": False, "skipped": "off", "id": fid}
    try: got = post(fid, now, force=force or by_hand)
    except Exception as e: log(f"bait of {fid}: the job broke ({type(e).__name__}: {scrub(e)[:160]})", "WARN", fid); got = {"ok": False, "why": scrub(e)[:200], "id": fid}
    if not got.get("ok") and got.get("why"):      # the next film's turn; this one again tomorrow, TRIES times in all
        try: st = _state(fid); st.update(tries=int(st.get("tries") or 0) + 1, tried=iso(now), why=str(got["why"])[:160]); _keep(fid, st, now)
        except Exception: pass
    return got
TRIES = 3
def due(now=None):
    now = now or now_utc()
    if not on() or not at_slot(now) or day_taken(now): return ""
    for row in films(now):
        fid = str(row.get("id") or ""); st = _state(fid) if fid else {}; native = st.get("native") if isinstance(st.get("native"), dict) else {}
        tried = parse_iso(st.get("tried")) if st.get("tried") else None
        if int(st.get("tries") or 0) >= TRIES or (tried and now - tried < dt.timedelta(hours=20)): continue
        if fid and not (st.get("posted") or (native.get("instagram") and native.get("facebook"))): return fid
    return ""
def tick(now=None):
    now = now or now_utc()
    if not on(): return {"ok": False, "skipped": "off"}
    from whatifs import judgejob as JJ
    if not JJ.can_look(): return {"ok": False, "skipped": "no ffmpeg on this machine"}      # the tick job installs none: the clip waits for a job that has it
    fid = due(now)
    return run(fid, now) if fid else {"ok": False, "skipped": "nothing due"}
