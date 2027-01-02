"""A Short out of a long film: told back before it is chosen, mended once after a no of the film judge. See docs/CURRENT/SYSTEM.md."""
import copy, json, os, re, subprocess, tempfile

from whatifs import setfilm as SF, storyshort as ST
from whatifs.core import WORK, log, now_utc, parse_iso, scrub, store

MENDS = frozenset(("captions_ok", "look_ok", "ends_clean"))      # the noes that can be made again from what is kept; any other one stands
AFTER_S = 0.3             # a mended Short ends so long after its last word
SEEK_S, HUSH_S = 1.2, 0.12      # the true end of its last word is sought so far after the clock's own end: the first so long stretch without a voice
LEAST_S = 26.0            # no mend makes it shorter: the door holds a story under this
CUT_MOST = 1 / 3          # a later beginning leaves out at most this much of it
KEPT_D = 14               # a Short no judge has spoken about in so many days keeps its picture without sound no longer
QUESTION_S, QUESTION_PX = 2.0, 52      # the film's open question at the very end: how long, how large
FILM_LINE, FILM_PX, TITLE_PX = "Full film on YouTube:", 48, (76, 34)      # where the whole story is, and the film's name under it: the largest and the smallest it stands in, by its length
TELL = ("\nRead each scene as somebody who never heard of the film: you have its words, what is seen in it and, where a board is sent, three pictures of it from left to right (board 1 is scene 0). "
        "For each scene say what happens in it in one sentence, from these alone (told); the one fact without which a stranger does not understand it, in at most 14 words, \"\" when none is missing (missing); "
        "and whether it is a whole little story, with its own beginning and its own end (alone). Pick among those that are whole first.\n"
        'Answer with this JSON: {"picks": [{"index": 0}], "scenes": [{"index": 0, "told": "...", "missing": "", "alone": true}]}')


# ------------------------------------------------------------------ before it is chosen
def boards(cands, film, wd):
    """One board a candidate: three pictures of the finished film, from its beginning, its middle and its end, side by side. [] = they could not be had, and the scenes are read alone."""
    import cv2, numpy as np
    out = []
    try:
        for n, c in enumerate(cands):
            row = []
            for share in (.06, .5, .94):
                f = os.path.join(wd, f"tell_{n}.jpg")
                if os.path.exists(f): os.remove(f)
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{c['t0'] + (c['t1'] - c['t0']) * share:.3f}", "-i", film, "-frames:v", "1", "-vf", "scale=512:288:force_original_aspect_ratio=decrease,pad=512:288:-1:-1", f], check=True, timeout=120)
                im = cv2.imread(f)
                if im is None: raise RuntimeError("a picture could not be read")
                row.append(im)
            p = os.path.join(wd, f"board_{n}.jpg"); cv2.imwrite(p, np.hstack(row), [cv2.IMWRITE_JPEG_QUALITY, 85]); out.append(p)
    except Exception as x: log(f"the three pictures of each scene could not be had ({type(x).__name__}: {scrub(x)[:100]}): the scenes are read without them", "WARN"); return []
    return out

def told_of(data, n):
    """{index: {"told", "missing", "alone"}} of what the chooser told back; what cannot be read is left out."""
    out = {}
    for r in (data.get("scenes") if isinstance(data, dict) and isinstance(data.get("scenes"), list) else []):
        if not isinstance(r, dict) or isinstance(r.get("index"), bool) or not isinstance(r.get("index"), int) or not 0 <= r["index"] < n or not isinstance(r.get("alone"), bool): continue
        line = lambda k, most: " ".join(scrub(str(r.get(k) or "")).split())[:most]
        miss = line("missing", 120); out[r["index"]] = {"told": line("told", 240), "missing": "" if re.fullmatch(r"(?i)\W*(none|nothing|no|n/?a)?\W*", miss) else miss, "alone": r["alone"]}
    return out

def held_to_film(question, script, own=""):
    """The film's open question as the last second of a Short may show it: 3 to 9 words, at most 48 letters, a real question, every word of weight in it from the film's own words, and not one this Short asks itself. "" = no."""
    from whatifs import scenecut as SC, wordcheck as WC
    s = " ".join(str(question or "").split()).strip(" \"'"); film = " ".join([str(script.get("title") or ""), SC.wish_text(script), *(SC._said(l) for l in script.get("lines") or [])])
    if not s.endswith("?") or not 3 <= len(s.split()) <= 9 or len(s) > 48 or not s.isascii() or re.search(r"[{}\\]", s) or re.search(r"\b(subscribe|like|share|comment|follow|watch|video|film|short|channel)\b", s, re.I): return ""
    weight = SC._content_stems(s)
    if not weight or not weight <= SC._content_stems(film) or own and " ".join(SC._norm_words(s)) in " ".join(SC._norm_words(own)): return ""
    return "" if WC.hard({"title": "", "beats": [{"line": s}]}) else s[0].upper() + s[1:]

def last_words(script, p, long_title):
    """What stands on the last second of this Short: the question its writer named, else the film's own title where that asks what if."""
    title = str(long_title or "").strip(); title += "?" if re.match(r"(?i)what if\b", title) and not title.endswith("?") else ""
    return str((p or {}).get("open") or "") or held_to_film(title, script)


def end_rows(long_title, opens=""):
    """The rows over the last seconds of a Short: the film's open question, then that the full film is on YouTube, and its title in at most two rows. A question that is the title stands once, as the title. "" = the film has no title."""
    from whatifs import scenecut as SC
    rows = lambda s, one: s if len(s) <= one or " " not in s else SC._two_rows(s); bare = lambda s: re.sub(r"\W+", " ", str(s or "")).strip().lower()
    title = " ".join(re.sub(r"[{}\\]", " ", str(long_title or "")).split()); out = [f"{{\\fs{QUESTION_PX}\\b1}}{rows(opens, 26)}"] if opens and bare(opens) != bare(title) else []
    if title:
        name = rows(title, 26); px = max(TITLE_PX[1], min(TITLE_PX[0], int((SC.SIZE[0] - 2 * SC.EDGE) / .5 / max(len(x) for x in name.split("\\N")))))
        out.append(f"{{\\fs{FILM_PX}\\b1\\1a&H00&}}{FILM_LINE}\\N{{\\fs{px}\\b1}}{name}")
    return "\\N".join(out)


# ------------------------------------------------------------------ after a no
def true_end(wav, end, most):
    """The second at which the voice that ends at about `end` is really still: the clock can end a word before its sound does."""
    import numpy as np, soundfile as sf
    rate = sf.info(wav).samplerate; x, _r = sf.read(wav, start=int(max(0.0, end - 1.0) * rate), stop=int((end + SEEK_S) * rate), dtype="float64", always_2d=True); x = x.mean(1); step = max(1, int(.02 * rate))
    db = [10 * np.log10(np.mean(x[i:i + step] ** 2) + 1e-12) for i in range(0, max(1, len(x) - step + 1), step)]
    loud = max(db) - 35.0; first = int(round(min(1.0, end) / .02)); need = round(HUSH_S / .02)
    at = next((k for k in range(first, len(db)) if all(d < loud for d in db[k:k + need])), len(db))
    return round(min(most, max(end, max(0.0, end - 1.0) + at * .02)), 3)

def clean_end(script, voice, p, wav):
    """The Short ended on its last whole word, and nothing blended over it."""
    from whatifs import scenecut as SC
    at = SC.times(voice); end = at[p["j"]][1]; most = max(end, min((v[0] for k, v in at.items() if k > p["j"]), default=end + SEEK_S + AFTER_S) - .05)      # never into the next line
    q = dict(p, t1=round(min(most, true_end(wav, end, most) + AFTER_S), 3), loops=max(1, int(p.get("loops") or 0)))
    return q if secs(voice, q) >= LEAST_S else dict(q, t1=max(float(p["t1"]), q["t1"]))

def secs(voice, p):
    from whatifs import scenecut as SC
    return sum(n for _a, _b, n in SC.pieces(voice, p))

def later(script, voice, p):
    """The Short begun on its strongest later line, None = no such line: whole lines, at least LEAST_S left, at most CUT_MOST of it left out, and the line starts on a deed or a threat by itself."""
    from whatifs import scenecut as SC
    if p.get("pre"): return None
    at, rows, by = SC.times(voice), script.get("rows") or [], {}; big = SC.moments(script); best = None
    for k, r in enumerate(rows): by.setdefault(int(r.get("line", k)), []).append(k)
    for k in range(p["i"] + 1, p["j"]):
        if k not in at or not SC._strong_start(script["lines"][k], [rows[x] for x in by.get(k, ())]): continue
        q = dict(p, i=k, t0=round(at[k][0], 3))
        if secs(voice, q) < LEAST_S or q["t0"] - p["t0"] > CUT_MOST * (p["t1"] - p["t0"]): continue
        worth = SC._line_tension(script["lines"][k], [rows[x] for x in by.get(k, ())], False, k in big)
        if best is None or worth > best[0]: best = worth, q
    return best and best[1]

def captions_anew(said):
    """The spoken words written as the script writes them: the clock's own spelling is given up, its times stay where the two count the same words."""
    out = []
    for u in said:
        words = re.sub(r"\[[^\]]*\]|\*", " ", u["text"]).split(); old = u["words"]
        if not words: out.append(u); continue
        if len(words) == len(old): new = [dict(o, w=w) for o, w in zip(old, words)]
        else:
            total = sum(map(len, words)); new, t = [], float(u["start"])
            for w in words: d = (float(u["end"]) - float(u["start"])) * len(w) / total; new.append({"w": w, "s": round(t, 3), "e": round(t + d, 3)}); t += d
        out.append(dict(u, words=new))
    return out

def where(silent, seconds, said, ep, room):
    """The seconds of the picture that are not clean: what the question of the numbered stills (comiccheck) finds in this Short, else the seconds the judge named. room(rupees) = may that be asked."""
    from whatifs import comiccheck as CC, stagefilm as SGF
    got = None
    if not room(CC.stills_inr(True)): log(f"Short {ep}: no room in its film's money to see where its picture is not clean", "WARN", ep)
    else:
        with tempfile.TemporaryDirectory(prefix="scene_page_") as d:
            got = CC.read_look(CC._see(CC.page(silent, seconds, os.path.join(d, "page.jpg")), CC.STILLS_Q, ep), "still", CC.STILLS)
    if got: return [CC.still_s(k, seconds) for k, _what in got[:3]]
    return [t for t in (float(a or b) for a, b in SGF.SECONDS.findall(str(said))) if 0 <= t < seconds][:3]

def other_view(lid, script, voice, p, src, wd, seconds, silent):
    """The Short's picture drawn again with the views at these seconds shown another way: the film's own wide scene where nobody is lost in it, else the views beside it tell their words. Nothing is bought. False = neither can be."""
    from whatifs import flowplan as FP, paintalive as PA, paintcut as PC, scenecut as SC
    from whatifs import kit3d as KT
    if KT.is_kit(script) and KT.S("KIT_VIEW_ON", bool): return KT.other_camera(script, voice, SC.pieces(voice, p), seconds, silent, act=not p.get("pre"))      # a 3D Short: the same deeds from another place
    if not SC._painted(script): return False
    ups, lost = SC._upright_views(lid, script, voice, p, src); ups, lost = FP.short(lid, script, p, ups, src, lost, lambda: None, lambda inr: False)
    if lost: return False
    one = {"id": p["ep"]}; note = json.loads((SF._rows(one).get("alive") or {}).get("json") or "{}").get("alive") or {}
    if note: SF._back(one, src, "alive")
    begins, t = [], 0.0
    for x in ups: begins.append(t); t += float(x.get("secs") or 0)
    V = [(i, x) for i, _j, x in PA.views(ups)]; bad = {i for i, x in V if any(begins[i] <= s < begins[i] + float(x.get("secs") or 0) for s in seconds)}
    if not bad or len(bad) == len(V): return False
    names = {PA.name_of(x) for i, x in V if i in bad}; here = lambda c: all(c.get(k) and os.path.isfile(os.path.join(src, c[k])) for k in ("pic", "still"))
    own = {n: c for n, c in (note.get("views") or {}).items() if n not in names and here(c)}
    lent = PA.lent(ups, script, src, lid, {PA.name_of(x) for _i, x in V} - set(own))
    for i, x in V:
        if i in bad and PA.name_of(x) not in lent: x["grave"] = True      # never shown again: the views beside it tell its words
    laid = {"pics": ((script.get("painted") or {}).get("alive") or {}).get("pics") or {}, "views": {**lent, **own}}
    PA.lay(ups, laid, retime=False)
    if PA.cover(ups, laid) and any(x.get("grave") and not x.get("cover") for _i, x in V): return False
    PC.draw([z for x in ups for y in [PA.covered(x)] for z in (y if isinstance(y, list) else [y])], src, wd, silent)
    return True

def fitted(silent, skip, seconds, out):
    """The picture from its second `skip` on, `seconds` long: its last frame is held where it ends sooner."""
    from whatifs import truecolour as TC      # job 117 lesson 7
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0.0, skip):.3f}", "-i", silent, "-vf", TC.lead(silent) + "," + f"tpad=stop_mode=clone:stop_duration={SEEK_S + AFTER_S + 1:.2f}", "-t", f"{seconds:.3f}", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True, timeout=600)
    from whatifs import facewhole as FW
    if os.path.exists(silent + FW.SEEN):      # where its faces stand goes along, moved as the picture is
        with open(silent + FW.SEEN, encoding="utf-8") as f: got = json.load(f)
        with open(out + FW.SEEN, "w", encoding="utf-8", newline="\n") as f: json.dump([[t - skip, *q] for t, *q in got if 0 <= t - skip <= seconds], f)
    return out

def again(rec, why, ev=None):
    """THE FILM JUDGE SAID NO to a Short out of a long film nobody can see yet: only what he named is made again from the picture that was kept, once, and the new file takes the old one's place. Its path for his second look, "" = it stays as it is."""
    from whatifs import comicfilm as CF, filmteaser as FT, release as REL, remake as RMK, scenecut as SC, shorts2 as SH, storyrun as STR
    ep = str(rec["id"]); noes = set(re.findall(r"(\w+) is a no", str(why))); lid = SC.scene_of(rec); st = SC._state(lid); ev = ev or {}
    p = next((x["kept"] for x in st["made"] if x.get("ep") == ep and isinstance(x.get("kept"), dict)), None); left = SH.time_left_min()
    if not p or not noes or not noes <= MENDS or "changes between shots" in str(why) or "silent" not in SF._rows({"id": ep}) or left is not None and left < SH.MAKE_MIN: return ""
    steps = {**RMK._steps(rec), **(SH._STEPS_SEEN.get(ep) or {})}
    if steps.get("remake"): log(f"Short {ep}: the film judge said no, and it was mended once already", "WARN", ep); return ""
    SH._STEPS_SEEN[ep] = steps; os.makedirs(WORK, exist_ok=True); wd = tempfile.mkdtemp(prefix=ep + "_mend_", dir=WORK); src = os.path.join(wd, "film"); os.makedirs(src); film = {"id": lid}
    for what in ("script", "voice", "film"): SF._back(film, src, what)
    SF._back({"id": ep}, wd, "silent"); script, voice = SC._load(os.path.join(src, "script.json")), SC._load(os.path.join(src, "voice.json")); silent = os.path.join(wd, "silent.mp4"); q = copy.deepcopy(p); did = []
    RMK.note(ep, "begun: " + str(why)[:120]); SH._put({"id": ep})      # a job that is cut off here does not mend it a second time
    def nothing(said): SH._STEPS_SEEN[ep].pop("remake", None); SH._put({"id": ep}); log(f"Short {ep}: {said}: the judge's no stands", "WARN", ep); return ""
    if noes & {"look_ok", "captions_ok"}:
        spots = where(silent, secs(voice, p), " ".join(map(str, ev.get("said") or [])) if "look_ok" in noes else "", ep, lambda inr: CF._had(lid) + inr <= SC._film_stop(lid) + 1e-9)
        if spots and other_view(lid, script, voice, q, src, wd, spots, silent): did.append("another view where its picture was not clean")
        elif "look_ok" in noes: return nothing("nobody could say where its picture is not clean" if not spots else "no other view can stand in for the one that is not clean")
    if "captions_ok" in noes:
        from whatifs import firsttry as FIRST
        FIRST.learn("captions", "captions", ep); q["anew"] = True; did.append("its captions written anew")      # K83: the next Short writes them so at once
    if "ends_clean" in noes: q = clean_end(script, voice, q, os.path.join(src, "voice.wav")); did.append("its end on its last whole word")
    opens = ev.get("opening") or []
    if len(opens) >= 2 and max(opens) <= 0 and (sooner := later(script, voice, q)): q = sooner; did.append("its beginning on a stronger line")
    new_silent = fitted(silent, q["t0"] - p["t0"], secs(voice, q), os.path.join(wd, "silent_mended.mp4"))
    long_ = next((r for r in store().rows("Specials") if str(r.get("id")) == lid), {"id": lid, "title": ""})
    out, said, text, lost, bad = SC._finish(lid, st, q, long_, script, voice, wd, src, new_silent, now_utc(), joined=True)
    if bad or lost or SC._shape(out) != f"{SC.SIZE[0]},{SC.SIZE[1]}": return nothing(f"the mended file is not whole ({bad or ('lines ' + str(lost) + ' are not heard' if lost else 'not upright')})")
    new = {k: x for k, x in SH._keep_master(ep, out, None, now_utc()).items() if k in ("file", "sha")}
    if "file" not in new: return nothing("Drive took no copy of the mended file")
    RMK.note(ep, "; ".join(did)); SH._put({"id": ep, "sec": round(secs(voice, q) + float(q.get("close_s") or 0) + FT.extra(q), 2), "script": text, "line_map": SC._line_map(said), "turns": FT.turns_again(rec.get("turns"), q), **new}); STR._card_shows(ep, rec.get("file"), new["file"])
    log(f"Short {ep}: {'; '.join(did)}; the film judge looks once more", "INFO", ep)
    return out


# ------------------------------------------------------------------ what was kept for it goes
def tidy(now=None):
    """A Short the judge has passed or refused, or nobody has spoken about in KEPT_D days, needs its picture without sound no longer: it leaves the Drive. How many went. Never raises."""
    from whatifs import publicdoor as DOOR, scenecut as SC
    now = now or now_utc(); gone = 0
    for r in ST.rows(SC.KIND):
        try:
            st = SC._state(str(r.get("id"))); went = False
            for x in st["made"]:
                if not isinstance(x.get("kept"), dict): continue
                spoken = any(v.get("status") in ("pass", "fail", DOOR.COVERED) for v in DOOR._rows(x["ep"], DOOR.VERDICT)); at = parse_iso(x.get("at"))
                if spoken or at and (now - at).days >= KEPT_D: SF.clean(x["ep"]); x.pop("kept"); gone += 1; went = True
            if went: SC._keep(str(r.get("id")), st, now)
        except Exception as x: log(f"scene Shorts: a kept picture was not cleared away ({type(x).__name__}: {scrub(x)[:100]})", "WARN")
    return gone
