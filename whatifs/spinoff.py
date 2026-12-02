"""The 'Case Files' countdown spin-off: a long video built from past episodes, with originality gates. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os, re, subprocess
from whatifs.core import S, log, store, iso, now_utc, FAKE, WORK, scrub, channel_name

def _assets(v):
    """The Episodes 'assets' cell as a dict, whether the store hands back a dict, JSON text or a Python-style dict string (audit fix)."""
    if isinstance(v, dict): return v
    s = str(v or "").strip()
    if not s: return {}
    try: return json.loads(s)
    except Exception:
        import ast
        try: r = ast.literal_eval(s); return r if isinstance(r, dict) else {}
        except Exception: return {}

def eligible(now=None):
    """Past episodes that have an archived master (Drive) and a public video, newest first."""
    out = []
    for e in store().rows("Episodes"):
        a = _assets(e.get("assets"))
        if a.get("_master.mp4") and e.get("yt_id"): out.append(dict(e, master_id=a["_master.mp4"]))
    return out[::-1]

def _views(e):
    try: return float(next((r.get("views") for r in store().rows("Analytics") if r.get("yt_id") == e.get("yt_id")), 0) or 0)
    except Exception: return 0.0

def pick_cases(n):
    eps = eligible()
    if len(eps) < n: return []
    ranked = sorted(eps[: max(n, S("CASEFILES_POOL", int))], key=_views)          # countdown order: weakest first, #1 = most watched
    return ranked[-n:]

def _gate_variety(cases):
    styles = [str(c.get("verdict_style") or c.get("verdict") or "").lower() for c in cases]
    probs = [f"cases {i} and {i + 1} share the verdict style '{styles[i]}'" for i in range(len(styles) - 1) if styles[i] and styles[i] == styles[i + 1]]
    grimm = sum(1 for c in cases if "grimm" in str(c.get("ending") or "").lower() and "fail" in str(c.get("ending") or "").lower())
    if cases and grimm / len(cases) > 0.4: probs.append(f"{grimm} of {len(cases)} cases end with Grimm's device failing (max 40%)")
    return probs

FWD = re.compile(r"(?i)\b(still to come|coming up|before #?1|wait (until|till)|later|next|but first|number one|#\s?1)\b")

def _gate_narrative(plan):
    probs = []
    if len(str(plan.get("theme", "")).split()) < 4: probs.append("no stated theme")
    br = [str(b) for b in plan.get("bridges") or []]
    if any(not FWD.search(b) for b in br[:-1]): probs.append("a bridge opens no loop (no forward reference)")
    if len(set(x.lower() for x in br)) < len(br): probs.append("two bridges are identical")
    return probs

def write(cases, ep):
    from whatifs.models import ask
    brief = [{"case": i + 1, "rank": len(cases) - i, "title": c.get("title"), "premise": c.get("premise")} for i, c in enumerate(cases)]
    return ask("punchup", "You write NEW material for a 'Case Files' countdown of an animated courtroom-comedy science show (cast: Inspector Vale, "
               "Dr. Grimm, Nana Rosa, the Archivist). One theme ties every case together. Write: a cold open (30-45 s, the most surprising moment "
               "teased without revealing #1), one Archivist bridge per case (20-40 s; every bridge except the last opens a loop toward a later case, e.g. "
               "'...and #3 is why Nana banned Grimm from the building'), a NEW 5-10 s Nana Rosa verdict per case (different style each time), and a closing "
               "jury vote. JSON only: {\"theme\": \"...\", \"title\": \"<= 70 chars\", \"cold_open\": \"...\", \"bridges\": [\"...\"], \"verdicts\": [\"...\"], "
               "\"vote\": \"...\"}", "CASES (countdown order, weakest first): " + json.dumps(brief, ensure_ascii=False), episode=ep, fake_key="casefiles", max_tokens=4000)

def _say(text, who, path, ep):
    from whatifs import specials as SP
    return SP._voice_line(who, text, "", path, ep)

def _segment(src, start, dur, out, W, H):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.2f}", "-i", src, "-t", f"{dur:.2f}", "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-ar", "48000", "-ac", "2", out], check=True, timeout=900)
    return out

def _card_clip(text, sub, wav, sec, out, W, H, wd, k):
    from whatifs import specials as SP
    png = SP._card_png(text, sub, os.path.join(wd, f"card{k}.png"), W, H)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", f"{sec:.2f}", "-i", png, "-i", wav, "-vf", "fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", out], check=True, timeout=300)
    return out

def _dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip() or 0)

def run(force=False, publish=True):
    """Make one Case Files countdown. Returns a record (ok False + why when a gate stops it)."""
    from whatifs import publish as PUB, governor as G
    ep = f"CF{now_utc():%Y%m%d%H%M}"
    n = S("CASEFILES_CASES", int); cases = pick_cases(n)
    if not cases: return {"ok": False, "why": f"needs {n} archived episodes (have {len(eligible())})"}
    est = 6.0 + n * 3.0
    if est > S("SPINOFF_CAP_INR", float): return {"ok": False, "why": "G0 cost"}
    ok, why = G.extras_allowed(est, kind="spinoff")
    if not ok and not force: return {"ok": False, "why": why}
    probs = _gate_variety(cases)
    plan = write(cases, ep)
    probs += _gate_narrative(plan)
    if len(plan.get("bridges") or []) != n or len(plan.get("verdicts") or []) != n: probs.append("the writer did not give one bridge and one verdict per case")
    if probs: log(f"Case Files stopped by its gates: {'; '.join(probs)}", "WARN", ep); return {"ok": False, "why": "; ".join(probs)}
    from whatifs.specials import _vsize
    W, H = (1920, 1080) if not os.environ.get("WI_SMALL") else (640, 360)
    wd = os.path.join(WORK, ep); os.makedirs(wd, exist_ok=True)
    parts, new_sec, chapters, t = [], 0.0, [], 0.0
    def add(p, new):
        nonlocal new_sec, t
        d = _dur(p); parts.append(p); t += d
        if new: new_sec += d
    wav, s = _say(plan["cold_open"], "ARCHIVIST", os.path.join(wd, "cold.wav"), ep)
    add(_card_clip(plan.get("title", ""), "Case Files", wav, s + 0.4, os.path.join(wd, "p_cold.mp4"), W, H, wd, "c"), True)
    for i, c in enumerate(cases):
        chapters.append((t, f"#{n - i}: {c.get('title', '')}"))
        wav, s = _say(plan["bridges"][i], "ARCHIVIST", os.path.join(wd, f"b{i}.wav"), ep)
        add(_card_clip(f"#{n - i}", c.get("title", ""), wav, s + 0.3, os.path.join(wd, f"p_b{i}.mp4"), W, H, wd, f"b{i}"), True)
        src = os.path.join(wd, f"m{i}.mp4")
        if not os.path.exists(src): PUB.drive_download(c["master_id"], src)
        L = _dur(src); seg = min(S("CASEFILES_SEG_SEC", float), max(10.0, L * 0.3))
        add(_segment(src, max(0.0, L * 0.57 - seg / 2), seg, os.path.join(wd, f"p_s{i}.mp4"), W, H), False)
        wav, s = _say(plan["verdicts"][i], "ROSA", os.path.join(wd, f"v{i}.wav"), ep)
        add(_card_clip("NEW VERDICT", c.get("title", ""), wav, s + 0.3, os.path.join(wd, f"p_v{i}.mp4"), W, H, wd, f"v{i}"), True)
    wav, s = _say(plan["vote"], "VALE", os.path.join(wd, "vote.wav"), ep)
    add(_card_clip("YOU ARE THE JURY", "Vote in the pinned comment", wav, s + 0.6, os.path.join(wd, "p_vote.mp4"), W, H, wd, "vote"), True)
    share = new_sec / max(1.0, t)
    if share < S("CASEFILES_MIN_NEW_SHARE", float):
        log(f"Case Files stopped: only {share:.0%} new material (needs {S('CASEFILES_MIN_NEW_SHARE', float):.0%})", "WARN", ep)
        return {"ok": False, "why": f"G1 originality {share:.0%}"}
    lst = os.path.join(wd, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    out = os.path.join(wd, f"{ep}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True, timeout=1800)
    desc = (f"{plan.get('theme', '')}\n\nThis countdown contains NEW scenes, a new verdict for every case and a jury vote.\n\nChapters:\n"
            + "\n".join(f"{int(a // 60):d}:{int(a % 60):02d} {lbl}" for a, lbl in [(0, 'Cold open')] + chapters)
            + "\n\nSource episodes: " + ", ".join(f"https://youtu.be/{c['yt_id']}" for c in cases))
    rec = {"ts": iso(), "id": ep, "kind": "casefiles", "title": plan.get("title", ""), "format": "countdown", "status": "MADE", "premise": plan.get("theme", ""),
           "yt_id": "", "file": ""}
    if publish:
        try: rec.update(_publish_long(out, plan.get("title", ""), desc, ep))
        except Exception as e: rec["status"] = "FAILED"; log(f"Case Files upload failed: {scrub(e)[:160]}", "WARN", ep)
    store().append("Specials", [rec])
    log(f"Case Files {ep}: {n} cases, {share:.0%} new material, {t / 60:.1f} min -> {rec['status']}", episode=ep)
    return dict(rec, ok=True, path=out, new_share=round(share, 3), minutes=round(t / 60, 1))

def _publish_long(path, title, desc, ep):
    from whatifs import publish as PUB
    if FAKE: return {"status": "POSTED", "yt_id": "fake" + ep}
    vid = PUB.yt_upload(path, title, desc, [channel_name(), "science", "what if", "countdown"], publish_at=None, ai_label=True)      # v12 B-OWNER (R17 (3 b)): no privacy argument - the body's default is public, so the HD gate takes it like every direct upload
    return {"status": "POSTED", "yt_id": vid}

# ------------------------------------------------------------------ v12 F301: the month's compilation (last month's cases + a new commentary; checked by code before upload)
COMP_KIND = "compilation"
NUM = re.compile(r"\d[\d,.]*\d|\d")

def month_before(now):
    y, m = (now.year, now.month - 1) if now.month > 1 else (now.year - 1, 12)
    return f"{y:04d}-{m:02d}"

def month_cases(now=None):
    """v12 F301: last month's cases - archived, public, watched at least once - the most watched FIRST."""
    mk = month_before(now or now_utc())
    return sorted([e for e in eligible() if str(e.get("slot_et") or "")[:7] == mk and _views(e) > 0], key=_views, reverse=True)

def due(now=None):
    """v12 F301: 'from the second month' is this rule - the film needs LAST month's cases, so the first month has none."""
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    if not S("COMPILATION_ON", bool) or now.day < S("COMPILATION_DAY", int): return False
    if str(S("COMPILATION_LAST_DISPATCH") or "")[:7] == mk: return False
    if any(r.get("kind") == COMP_KIND and str(r.get("ts", "")).startswith(mk) for r in store().rows("Specials")): return False
    return len(month_cases(now)) >= S("COMPILATION_CASES_MIN", int)

def srt_text(s):
    return " ".join(l.strip() for l in str(s or "").splitlines() if l.strip() and "-->" not in l and not l.strip().isdigit())

def word_plan(n):
    need = S("COMPILATION_MIN_S", float) * (S("COMPILATION_NEW_MIN", float) + 0.02) * 1.1 * S("COMPILATION_WPS", float)
    return {"open": 90, "before": int((need - 200) / (2 * n)), "after": int((need - 200) / (2 * n)), "end": 110}

def script_issues(plan, texts, words):
    n, probs = len(texts), []
    bef, aft = [str(x) for x in plan.get("before") or []], [str(x) for x in plan.get("after") or []]
    if len(bef) != n or len(aft) != n: return ["the writer did not give one 'before' and one 'after' per case"]
    if not str(plan.get("question", "")).strip().endswith("?"): probs.append("the month's question is not a question")
    first = re.split(r"(?<=[.!?])\s+", str(plan.get("open", "")).strip())[0]
    if not re.search(r"(?i)\byour?\b", first) or len(first.split()) > 20: probs.append("the first sentence does not speak to 'you' in 20 words or fewer")
    for name, lst in (("before", bef), ("after", aft)):
        probs += [f"case {i + 1}: the '{name}' comment is too short ({len(t.split())} of {words[name]} words)" for i, t in enumerate(lst) if len(t.split()) < 0.6 * words[name]]
    if any(not FWD.search(a) for a in aft[:-1]): probs.append("an 'after' comment does not open the next case")
    if len(set(x.lower() for x in bef + aft)) < 2 * n: probs.append("two comments are identical")
    for i in range(n):
        new = [m for m in NUM.findall(bef[i] + " " + aft[i]) if m not in texts[i]]
        if new: probs.append(f"case {i + 1}: a number the film did not say ({', '.join(new[:3])})")
    if [m for m in NUM.findall(str(plan.get("open", "")) + " " + str(plan.get("end", ""))) if m not in " ".join(texts)]: probs.append("the opening or the ending says a number no film said")
    tot = sum(len(str(plan.get(k, "")).split()) for k in ("open", "end")) + sum(len(t.split()) for t in bef + aft)
    if tot < S("COMPILATION_MIN_S", float) * (S("COMPILATION_NEW_MIN", float) + 0.02) * S("COMPILATION_WPS", float): probs.append(f"the commentary is too short to fill the film ({tot} words)")
    return probs

def layout(lengths, before_s, after_s):
    """v12 F301: per case (b, start, x, a) - b seconds of comment over the film's first pictures, x seconds of its middle with its own sound from `start`, a seconds of comment over its last pictures. Pure. The middle is cut so the new speech keeps its share (two points of margin: the finished file is measured). None when the film cannot be made."""
    share = S("COMPILATION_NEW_MIN", float) + 0.02
    new = sum(before_s) + sum(after_s); left = new * (1.0 - share) / share
    mid = [L - b - a for L, b, a in zip(lengths, before_s, after_s)]
    if min(mid) < 10.0: return None
    take, order = [0.0] * len(mid), sorted(range(len(mid)), key=lambda i: mid[i])
    for k, i in enumerate(order):
        take[i] = min(mid[i], left / (len(order) - k)); left -= take[i]
    if min(take) < 10.0 or new + sum(take) < S("COMPILATION_MIN_S", float): return None
    return [(round(b, 2), round(min(max(b, L * 0.57 - x / 2), L - a - x), 2), round(x, 2), round(a, 2)) for L, b, a, x in zip(lengths, before_s, after_s, take)]

def new_report(parts, file_s):
    new, rec = sum(p["s"] for p in parts if p["kind"] == "comment" and p.get("voiced")), sum(p["s"] for p in parts)
    if file_s <= 0 or abs(rec - file_s) > 0.02 * file_s: return [f"the record ({rec:.0f} s) is not the file ({file_s:.0f} s)"]
    return [] if new / file_s >= S("COMPILATION_NEW_MIN", float) else [f"new commentary is {new / file_s:.0%} of the film (needs {S('COMPILATION_NEW_MIN', float):.0%})"]

def shape_report(parts, file_s):
    probs, ids = [], [p["case"] for p in parts if p["kind"] == "case"]
    if file_s < S("COMPILATION_MIN_S", float): probs.append(f"the film runs {file_s / 60:.1f} min (needs {S('COMPILATION_MIN_S', float) / 60:.0f})")
    if len(ids) < S("COMPILATION_CASES_MIN", int): probs.append(f"{len(ids)} cases (needs {S('COMPILATION_CASES_MIN', int)})")
    if len(set(ids)) < len(ids): probs.append("a case is shown twice")
    if [(p["case"], p["kind"]) for p in parts] != [(c, k) for c in ids for k in ("comment", "case", "comment")]: probs.append("a case is not framed by a comment before and after it")
    return probs

def write_month(cases, texts, words, ep):
    """v12 F301: the month's new words - ONE paid call (the writer of the countdown's role). The guide speaks alone to 'you'; the user text carries per case its title, premise and the words of its captions (9,000 characters of them: a long video runs about 7,500)."""
    from whatifs.models import ask
    brief = [{"case": i + 1, "title": c.get("title"), "premise": c.get("premise"), "captions": str(texts[i])[:9000]} for i, c in enumerate(cases)]
    return ask("punchup", "You write the NEW spoken commentary of a monthly compilation film for an animated science channel. One guide speaks alone, to 'you', in the present tense; "
               "nobody else is on screen. Choose ONE question that the cases answer between them. For every case write a 'before' comment (what to watch for) and an 'after' comment "
               "(what the case means for the question; every 'after' except the last opens the next case, e.g. 'the next case shows...'). Say nothing as fact that the case's own words do not say, "
               "and no number they do not say. Keep to the word counts of the WORDS line. JSON only: {\"question\": \"...?\", \"title\": \"<= 70 chars\", \"open\": \"...\", "
               "\"before\": [\"...\"], \"after\": [\"...\"], \"end\": \"...\"}",
               f"WORDS: before {words['before']}, after {words['after']}, open {words['open']}, end {words['end']}\nCASES (most watched first): " + json.dumps(brief, ensure_ascii=False),
               episode=ep, fake_key="compilation", max_tokens=5000)

def _comment(src, start, sec, wav, out, W, H):
    """v12 F301: `sec` seconds of a film from `start` under a NEW comment - the film's own sound ducked by COMPILATION_DUCK_DB and mixed with the voice file; same pictures chain and codecs as `_segment`."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.2f}", "-i", src, "-i", wav, "-t", f"{sec:.2f}", "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p",
                    "-filter_complex", f"[0:a]volume={S('COMPILATION_DUCK_DB')}dB[o];[o][1:a]amix=inputs=2:duration=first:normalize=0[a]", "-map", "0:v", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-ar", "48000", "-ac", "2", out], check=True, timeout=900)
    return out

def compile_month(force=False, publish=True):
    """v12 F301: make the month's compilation - last month's cases with a NEW commentary, 30+ minutes, checked by code before upload. Returns a record (ok False + why when a gate stops it)."""
    from whatifs import publish as PUB, governor as G, contract as CON, costguard as CG, formats as FMT
    if not S("COMPILATION_ON", bool) and not force: return {"ok": False, "why": "switched off"}
    ep = f"CM{now_utc():%Y%m%d%H%M}"
    cases = month_cases(); n = len(cases)
    if n < S("COMPILATION_CASES_MIN", int): return {"ok": False, "why": f"needs {S('COMPILATION_CASES_MIN', int)} of last month's cases (have {n})"}
    words = word_plan(n)
    est = CG.total(CG.lines("compilation", seconds=(words["open"] + words["end"] + n * (words["before"] + words["after"])) / S("COMPILATION_WPS", float), cases=n))
    if est > S("SPINOFF_CAP_INR", float): return {"ok": False, "why": "G0 cost"}
    ok, why = G.extras_allowed(est, kind="spinoff")      # v12 F301 (b): the money door, asked before any paid call
    if not ok and not force: return {"ok": False, "why": why}
    wd = os.path.join(WORK, ep); os.makedirs(wd, exist_ok=True)
    srcs, texts = [], []
    for i, c in enumerate(cases):
        src = os.path.join(wd, f"m{i}.mp4")
        if not os.path.exists(src): PUB.drive_download(c["master_id"], src)
        srt, cap = "", _assets(c.get("assets")).get("_captions.srt")
        if cap:
            sp = os.path.join(wd, f"c{i}.srt")
            try:
                if not os.path.exists(sp): PUB.drive_download(cap, sp)
                srt = open(sp, encoding="utf-8", errors="replace").read()
            except Exception as e: log(f"Compilation: captions of case {i + 1} not read ({scrub(e)[:120]}): its premise stands in", "WARN", ep)
        srcs.append(src); texts.append(srt_text(srt) or str(c.get("premise") or ""))
    lengths = [_dur(p) for p in srcs]
    if sum(lengths) < S("COMPILATION_MIN_S", float) + 30: return {"ok": False, "why": "the cases together are shorter than the film"}
    plan = write_month(cases, texts, words, ep)
    probs = script_issues(plan if isinstance(plan, dict) else {}, texts, words)
    if probs: log(f"Compilation stopped by its script gates: {'; '.join(probs)}", "WARN", ep); return {"ok": False, "why": "; ".join(probs)}
    bef = [str(x) for x in plan["before"]]; aft = [str(x) for x in plan["after"]]
    bef[0] = str(plan["open"]).strip() + " " + bef[0]; aft[-1] = aft[-1] + " " + str(plan["end"]).strip()          # the opening heads case 1's 'before', the ending tails the last 'after'
    wavs, secs = [], []
    for i in range(n):
        row = []
        for k, text in (("b", bef[i]), ("a", aft[i])):
            wav, s = _say(text, FMT.SHORT_VOICE, os.path.join(wd, f"{k}{i}.wav"), ep); row.append((wav, float(s) + 0.3))
            if i == 0 and k == "b":      # RUL-GJ J6-4: the guide's REAL rate, read on the first part - before the rest of the voice is bought
                from whatifs.core import set_setting
                rate, cell = len(text.split()) / max(0.1, float(s)), S("COMPILATION_WPS", float)
                if abs(rate - cell) >= 0.05: set_setting("COMPILATION_WPS", f"{rate:.2f}"); log(f"Compilation: the guide speaks {rate:.2f} words a second (the cell said {cell:g}) - COMPILATION_WPS set", "WARN", ep)
                if sum(len(x.split()) for x in bef + aft) / rate + 0.6 * n < S("COMPILATION_MIN_S", float) * (S("COMPILATION_NEW_MIN", float) + 0.02):
                    return {"ok": False, "why": f"the guide speaks {rate:.1f} words a second, not {cell:g}: the commentary cannot fill the film - next month plans at the measured rate"}
        wavs.append((row[0][0], row[1][0])); secs.append((row[0][1], row[1][1]))
    lay = layout(lengths, [s[0] for s in secs], [s[1] for s in secs])
    if lay is None: return {"ok": False, "why": "the cases cannot fill the film"}
    W, H = (1920, 1080) if not os.environ.get("WI_SMALL") else (640, 360)
    parts, files, chapters, t = [], [], [], 0.0
    def cut(p, i, kind, voiced):
        nonlocal t
        d = _dur(p); files.append(p); parts.append({"case": i, "kind": kind, "s": d, "voiced": voiced}); t += d
    for i, c in enumerate(cases):
        b, start, x, a = lay[i]; chapters.append((t, str(c.get("title") or f"Case {i + 1}")))
        cut(_comment(srcs[i], 0.0, b, wavs[i][0], os.path.join(wd, f"p_b{i}.mp4"), W, H), i, "comment", secs[i][0] > 0.3)
        cut(_segment(srcs[i], start, x, os.path.join(wd, f"p_s{i}.mp4"), W, H), i, "case", False)
        cut(_comment(srcs[i], lengths[i] - a, a, wavs[i][1], os.path.join(wd, f"p_a{i}.mp4"), W, H), i, "comment", secs[i][1] > 0.3)
    lst = os.path.join(wd, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in files))
    out = os.path.join(wd, f"{ep}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True, timeout=1800)
    ctx = {"parts": parts, "file_s": _dur(out)}
    res = CON.run("compilation", ctx, ep)
    title = str(plan.get("title") or "")[:70]
    rec = {"ts": iso(), "id": ep, "kind": COMP_KIND, "title": title, "format": "compilation", "status": "MADE", "premise": str(plan.get("question") or ""), "yt_id": "", "file": ""}
    if not res["ok"]:
        rec["status"] = "HELD"; rec["premise"] = "; ".join(f"{f}: {ev}" for f, ev in res["failed"])[:400]
        log(f"Compilation {ep} held, not uploaded: {rec['premise']}", "WARN", ep); store().append("Specials", [rec])
        return dict(rec, ok=False, why=rec["premise"], path=out)
    share = sum(p["s"] for p in parts if p["kind"] == "comment" and p["voiced"]) / max(1.0, ctx["file_s"])
    desc = (f"{plan.get('question', '')}\n\nEvery case here has a NEW commentary.\n\nChapters:\n"
            + "\n".join(f"{int(a_ // 60):d}:{int(a_ % 60):02d} {lbl}" for a_, lbl in chapters)
            + "\n\nSource episodes: " + ", ".join(f"https://youtu.be/{c['yt_id']}" for c in cases))
    if publish:
        try: rec.update(_publish_long(out, title, desc, ep))
        except Exception as e: rec["status"] = "FAILED"; log(f"Compilation upload failed: {scrub(e)[:160]}", "WARN", ep)
    store().append("Specials", [rec])
    log(f"Compilation {ep}: {n} cases, {share:.0%} new commentary, {ctx['file_s'] / 60:.1f} min -> {rec['status']}", episode=ep)
    return dict(rec, ok=True, path=out, new_share=round(share, 3), minutes=round(ctx["file_s"] / 60, 1))
