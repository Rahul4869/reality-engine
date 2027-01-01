"""THE JOINED FILM: each time twelve finished story Shorts stand that are in no joined film yet, one wide long film of them, made by code, best first, with an opening, links, chapters, an ending, title and thumbnail of its own. See docs/CURRENT/SYSTEM.md."""
# Job 61 (24 Dec 2026). A row of tab Specials of the long films' kind (setjudge.KIND) with format "joined": the door judges it with the code check below (its Shorts were each judged already: what is new are the joins, the opening,
# the end, its loudness and its length), a pass goes public by itself (setfilm.send), a fail is mended once (its loudness) or held with one plain card. Its pictures are the Shorts' own KEPT masters (release.master: only the
# file whose hash is on the Short's record), shown wide: the upright film in the middle over a soft, darker copy of itself, and its last frame held under each spoken link. Nothing is drawn or filmed; what is paid is one call of
# the writer and the narrator's voice, MOST_INR at the most. Its line_map {"shorts": [ids, best first], "key": the join, "chapters": [[s, title]], "joins": [s], "shots": [...]} says which Shorts it holds: no Short is in two.
from __future__ import annotations
import contextlib, hashlib, json, math, os, re, subprocess

from whatifs.core import S, WORK, iso, log, now_utc, scrub, store
from whatifs import setjudge as SJ, setplan as SPL, storyshort as ST, truecolour as TC

KIND, FORMAT = SJ.KIND, "joined"
UNUSABLE = "join_unusable"
N = 12                          # so many finished story Shorts make one joined film, as often as there are so many new ones (the desk, 24 Dec 2026: not once a month)
MOST_INR = 150.0                # the most one joined film may cost, every price line together
W, H, FPS = 1920, 1080, 30
WORDS = {"opening": (8, 30), "link": (5, 24), "ending": (8, 30)}      # a spoken line's words, at the narrator's pace
WRITE_TOK = (9000, 2500)        # tokens in and out of the one call of the writer: an ESTIMATE (twelve Shorts told in a few lines each)
LENGTH_S = (6 * 60.0, 16 * 60.0)      # the film's length: twelve Shorts of 30 to 59 s and their links
LUFS = (-17.0, -11.0)           # how loud the finished film may be (shortab.LUFS_BAND, a little wider: a long film is heard as a whole)
JOIN_BLACK_S, JOIN_FROZEN_S = 0.4, 3.5      # at a join: no black so long, and no picture that stands so long while nothing is said
LINK_HOLD_S = 0.5               # a link's picture stays so much longer than its words

class Held(RuntimeError): pass


# ------------------------------------------------------------------ which Shorts
def joined():
    """The joined films on record: [(row, its Shorts' ids, its key)]."""
    out = []
    for r in store().rows("Specials"):
        if r.get("kind") != KIND or str(r.get("format") or "") != FORMAT: continue
        try: m = json.loads(r.get("line_map") or "{}")
        except ValueError: m = {}
        out.append((r, [str(x) for x in m.get("shorts") or []], str(m.get("key") or "")))
    return out

def key(ids): return hashlib.sha256("|".join(sorted(ids)).encode()).hexdigest()[:16]

def finished():
    """The story Shorts that are made, passed by the film judge, public on YouTube and kept in his Drive, and in no joined film yet: best first (the most views of their first week, then the newest)."""
    from whatifs import publicdoor as DOOR, shorts2 as SH, shown as SHOWN
    told = {str(r.get("short_id")) for r in ST.rows()}; used = {i for _r, ids, _k in joined() for i in ids}; out = []
    unusable = {str(r.get("id")): r.get("json") for r in ST.rows(UNUSABLE)}
    for r in store().rows("Specials"):
        sid = str(r.get("id") or "")
        if r.get("kind") != "short" or sid not in told or sid in used or not SH._made(r) or not str(r.get("yt_id") or "").strip() or not str(r.get("file") or "").startswith("drive:") or DOOR.his_refusal(sid, str(r.get("status") or "")) or SHOWN.scene_mark(r)[0]: continue      # row 72: a scene of a long film is not joined into a film again
        if unusable.get(sid) == _master_ref(r): continue
        if DOOR.verdict(sid)[0] != "pass": continue
        out.append(r)
    def views(r):
        try: return float(re.sub(r"[^\d.]", "", str(r.get("views_7d") or "")) or 0)
        except ValueError: return 0.0
    out.sort(key=lambda r: str(r.get("made") or ""), reverse=True); return sorted(out, key=views, reverse=True)      # the most seen first; of two alike, the newer

def _master_ref(row):
    return SPL._js([str(row.get("file") or ""), str(row.get("sha") or "")])

def story_of(sid):
    """The story a Short told, as the road keeps it; {} = none kept."""
    for r in reversed(ST.rows()):
        if str(r.get("short_id")) == str(sid):
            try: return json.loads(r.get("json") or "{}")
            except ValueError: return {}
    return {}

def due(now=None):
    """Is a joined film to be made now: the sets are on and its own switch JOINED_ON is, nobody paused the engine, and N new finished Shorts stand (never a join made before)."""
    from whatifs.manage import paused
    if not SPL.on() or not S("JOINED_ON", bool) or paused() or S("CHANNEL_SHUT_AT"): return False
    got = finished()
    return len(got) >= N and key([str(r["id"]) for r in got[:N]]) not in {k for _r, _i, k in joined()}


# ------------------------------------------------------------------ its words: one call of the writer
FORM = """HAND IN one JSON object and nothing else: {"title": "the film's title, at most 70 characters, a question that makes one want all of them", "opening": "the narrator's first line, @@OPENING@@ words: something NEW that none of the stories says, never the opening of the first one",
 "links": [@@LINKS@@ lines, one between each two stories in their order, @@LINK@@ words each: the narrator hands over from the story before to the next one, naming one thing of each],
 "ending": "the narrator's last line, @@ENDING@@ words: its own ending, never the last line of a story", "thumb": {"story": <the number of the story whose first picture is the thumbnail>, "words": "TWO OR THREE WORDS on it"}}
The voice tells it as one tells a friend. It asks the viewer for nothing (no subscribe, like, comment or share). No word of a courtroom, a verdict or a jury. Write plain ASCII.
THE STORIES, in the order the film shows them (the best first):"""

def _fill(n):
    t = FORM
    for k, v in (("OPENING", "{} to {}".format(*WORDS["opening"])), ("LINK", "{} to {}".format(*WORDS["link"])), ("ENDING", "{} to {}".format(*WORDS["ending"])), ("LINKS", n - 1)): t = t.replace(f"@@{k}@@", str(v))
    return t

def told(stories):
    """What the writer is told of each Short: its number, title, first line, what happens and how it ends."""
    out = []
    for n, (row, st) in enumerate(stories, 1):
        lines = [l["say"] for b in st.get("beats") or [] for l in b.get("lines") or [] if l.get("say")]
        out.append(f"STORY {n}: '{row.get('title') or st.get('title') or ''}'. Its first line: \"{(lines or [''])[0]}\". What happens: {st.get('moment') or ''} {st.get('power') or ''} Its last line: \"{(lines or [''])[-1]}\".")
    return "\n".join(out)

def words(raw, n):
    """The writer's answer as the film uses it; raises Held with the first thing that is wrong."""
    try: w = raw if isinstance(raw, dict) else json.loads(raw)
    except (TypeError, ValueError): raise Held("the writer's answer could not be read")
    out = {"title": " ".join(str(w.get("title") or "").split())[:70], "opening": " ".join(str(w.get("opening") or "").split()), "ending": " ".join(str(w.get("ending") or "").split()), "links": [" ".join(str(x or "").split()) for x in w.get("links") or []]}
    t = w.get("thumb") if isinstance(w.get("thumb"), dict) else {}; out["thumb"] = {"story": t["story"] if isinstance(t.get("story"), int) and 1 <= t["story"] <= n else 1, "words": " ".join(str(t.get("words") or "").split()[:3]) or "WHAT IF"}
    from whatifs import publish as PUB
    if not out["title"] or PUB.raw(out["title"]): raise Held("the writer gave no title")      # row L109: order text is none
    if len(out["links"]) != n - 1: raise Held(f"the writer gave {len(out['links'])} links for {n} stories; {n - 1}")
    for what, say in [("opening", out["opening"]), ("ending", out["ending"])] + [("link", x) for x in out["links"]]:
        lo, hi = WORDS[what]; c = len(say.split())
        if not lo <= c <= hi: raise Held(f"a {what} of {c} words ('{say[:60]}'); {lo} to {hi}")
    every = [out["title"], out["opening"], out["ending"], out["thumb"]["words"], *out["links"]]
    if bad := SPL.old_show(*every): raise Held(f"its words name the old show: {', '.join(bad)}")
    if any(ST.NO_ASK.search(x) for x in every): raise Held("its words ask the viewer for something")
    if any(ord(c) > 127 for x in every for c in x): raise Held("its words are not plain ASCII")
    return out

def price(spoken_s):
    """What a joined film costs, by line: {"inr", "lines"}. Nothing is drawn or filmed; its check is code (Rs 0)."""
    from whatifs import comicwrite as CW, costguard as CG, storyrun as STR
    L = {"script": CW.price("story_writer", WRITE_TOK), "voices": CG._voice_line(STR.FORM, spoken_s)["inr"], "check": 0.0, "pictures": 0.0, "clips": 0.0}
    return {"inr": round(sum(L.values()), 1), "lines": {k: round(v, 1) for k, v in L.items()}}


# ------------------------------------------------------------------ the film
def _probe_s(path): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60).stdout.strip() or 0)

WIDE = (f"[0:v]split=2[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=28:2,eq=brightness=-0.12:saturation=0.8[bg];[b]scale=-2:{H}:flags=lanczos[fg];"
        f"[bg][fg]overlay=(W-w)/2:0,setsar=1,fps={FPS},format=yuv420p[v]")      # the upright Short in the middle of the wide frame, over a soft darker copy of itself: no bars
AUDIO = ("-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2")
VIDEO = ("-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-video_track_timescale", "15360", *TC.TAGS)

def _run(*a, timeout=900): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True, timeout=timeout)

def wide(master, out):
    """A Short's kept master as a piece of the wide film, its own sound with it."""
    _run("-i", master, "-filter_complex", WIDE.replace("[0:v]", f"[0:v]{TC.lead(master)},", 1), "-map", "[v]", "-map", "0:a?", *VIDEO, *AUDIO, "-shortest", out); return out

def still(master, at, out):
    """One frame of a Short (at second `at`, from its end when negative) in the wide frame, as a picture."""
    tmp = out[:-4] + "_f.png"; _run(*(["-sseof", f"{at:.2f}"] if at < 0 else ["-ss", f"{at:.2f}"]), "-i", master, "-frames:v", "1", tmp)
    _run("-i", tmp, "-filter_complex", WIDE.replace(f",fps={FPS},format=yuv420p", ""), "-map", "[v]", "-frames:v", "1", out); os.remove(tmp); return out

def spoken(png, wav, secs, out, k):
    """A picture of the film under a spoken line: the camera breathes on it (setfilm.moved), the voice over it."""
    from whatifs import setfilm as SF
    mv = SF.moved(png, out[:-4] + "_m.mp4", secs, ["whole", "middle"] if k % 2 else ["middle", "whole"], k)
    _run("-i", mv, "-i", wav, "-map", "0:v", "-map", "1:a", "-vf", TC.lead(mv), *VIDEO, *AUDIO, "-af", f"apad=whole_dur={secs:.3f}", "-t", f"{secs:.3f}", out); os.remove(mv); return out

def _voice(w, ep, wd):
    """The narrator's lines spoken by the story road's voice, read once as a story of one line a beat, spoken one beat at a time (as setfilm.speak: storyvoice.speak holds a Short's length):
    [(wav, seconds)] in the order opening, links, ending."""
    from whatifs import storyvoice as SV
    cast = {c["id"]: c for c in ST.cast()}; say = [w["opening"], *w["links"], w["ending"]]
    raw = {"id": "joined", "title": w["title"], "moment": "the stories of a week, one after another", "well": ST.WELLS[0], "power": "none", "rule": "none", "mood": {"main": "PLAYFUL"}, "one_question": {"question": w["title"], "asked": 1, "answered": len(say)},
           "figures": [{k: v for k, v in cast["YOU"].items() if k in ("id", "who", "voice", "words")}], "places": [{"id": "HOME", "words": "our films"}],
           "beats": [{"feeling": "warm", "place": "HOME", "figures": [], "lines": [{"who": ST.NARRATOR, "tone": "warm", "say": x}], "shots": [{"seconds": max(1.0, len(x.split()) / ST.WPS), "start": "the film", "end": "the film", "act": "the film", "camera": "still"}]} for x in say]}
    st = ST.read(raw); out = []
    for i, b in enumerate(st["beats"]):
        v = SV.speak(dict(st, beats=[b]), ep, os.path.join(wd, f"voice{i:02d}"))
        if v["left_out"]: raise Held(f"the line '{say[i][:50]}' was not spoken")
        out.append((v["wav"], float(v["seconds"])))
    return out

def make(stories, w, ep, wd, masters=None):
    """The finished file: opening, then each Short with the link to the next after it, then the ending; chapters at each Short. {"path", "cover", "seconds", "chapters", "joins", "shots"}."""
    from whatifs import art as ART, release as REL
    os.makedirs(wd, exist_ok=True)
    if masters is None: masters = [REL.master(row, None)[0] for row, _st in stories]
    lines = _voice(w, ep, wd); pieces, ch, joins, shots, t = [], [], [], [], 0.0
    def put(path, name=None, short=""):
        nonlocal t
        s = _probe_s(path); pieces.append(path); shots.append([round(t, 2), round(t + s, 2), short, len(shots) + 1])
        if name: ch.append([round(t, 2), name])
        t += s
    op = os.path.join(wd, "open.png"); still(masters[0], 0.5, op); put(spoken(op, lines[0][0], lines[0][1] + LINK_HOLD_S, os.path.join(wd, "p00.mp4"), 0))
    for i, ((row, st), m) in enumerate(zip(stories, masters)):
        name = str(row.get("title") or st.get("title") or f"Story {i + 1}")[:60]
        if i == 0: ch.append([0.0, name])
        put(wide(m, os.path.join(wd, f"s{i:02d}.mp4")), None if i == 0 else name, str(row["id"]))
        if i + 1 < len(stories): png = os.path.join(wd, f"l{i:02d}.png"); still(m, -0.2, png); put(spoken(png, lines[i + 1][0], lines[i + 1][1] + LINK_HOLD_S, os.path.join(wd, f"k{i:02d}.mp4"), i + 1))
    end = os.path.join(wd, "end.png"); still(masters[-1], -0.2, end); put(spoken(end, lines[-1][0], lines[-1][1] + 1.2, os.path.join(wd, "pzz.mp4"), 99))
    with open(os.path.join(wd, "list.txt"), "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x)}'\n".replace("\\", "/") for x in pieces))
    raw = os.path.join(wd, "joined_raw.mp4"); from whatifs import filefix as FIX; FIX.join(pieces, raw, os.path.join(wd, "list.txt"), sound=True)
    out = os.path.join(wd, f"{ep}.mp4"); loud(raw, out); os.remove(raw)
    k = w["thumb"]["story"]; cov = os.path.join(wd, "thumb.png"); still(masters[k - 1], 0.5, cov)
    try: cover = ART.compose_thumbnail(cov, wd, w["thumb"]["words"])[0]
    except Exception as x: cover = ""; log(f"joined film {ep}: its thumbnail was not drawn ({scrub(x)[:100]})", "WARN", ep)
    return {"path": out, "cover": cover, "seconds": round(_probe_s(out), 2), "chapters": ch, "joins": [a for a, _b, _s, _n in shots[1:]], "shots": shots}

def loud(src, out, lufs=-14.0):
    """The whole film to one loudness, the pictures untouched."""
    _run("-i", src, "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11", *AUDIO, "-movflags", "+faststart", out)
    from whatifs import shortab as AB
    AB.level(out, ("-movflags", "+faststart"))
    from whatifs import filefix as FIX
    FIX.finish(out); return out      # K86      # RULES 7: one pass of loudnorm misses by more than 1


# ------------------------------------------------------------------ its check: code alone (its Shorts were each judged)
def measure(path, rec):
    """(faults in plain words, measures) of a finished joined film: its size, its length, its loudness, its chapters, its opening and its end, and every join: no black, no picture that stands."""
    from whatifs import shortab as AB
    ch, joins = rec.get("chapters") or [], rec.get("joins") or []; sec = _probe_s(path); lu = AB.loudness(path)[0]; bad = []
    size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", path], capture_output=True, text=True, timeout=60).stdout.strip()
    if size != SJ.SIZE: bad.append(f"it is {size or 'no picture'}; {SJ.SIZE}")
    pr = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", f"blackdetect=d={JOIN_BLACK_S / 2}:pix_th=0.08,freezedetect=n=0.003:d={JOIN_FROZEN_S}", "-an", "-f", "null", "-"], capture_output=True, text=True, timeout=1200).stderr
    blacks = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", pr)]; frozen = [float(a) for a in re.findall(r"freeze_start: ([\d.]+)", pr)]
    if not LENGTH_S[0] <= sec <= LENGTH_S[1]: bad.append(f"it runs {sec:.0f} s; {LENGTH_S[0]:.0f} to {LENGTH_S[1]:.0f}")
    if lu is None or not LUFS[0] <= lu <= LUFS[1]: bad.append(f"it is {lu if lu is not None else 'not'} LUFS loud; {LUFS[0]:g} to {LUFS[1]:g}")
    if bad_ch := SJ.chapters(ch, sec): bad += bad_ch
    for j in joins:
        if any(b - a >= JOIN_BLACK_S and a - 1.0 <= j <= b + 1.0 for a, b in blacks): bad.append(f"the join at {j:.0f} s goes black")
        if any(j - 1.0 <= f <= j + 1.0 for f in frozen): bad.append(f"the picture stands at the join at {j:.0f} s")
    if any(a < 1.0 for a, _b in blacks): bad.append("it opens on black")
    if any(b > sec - 0.5 and b - a >= JOIN_BLACK_S for a, b in blacks): bad.append("it ends on black")
    return bad, {"seconds": round(sec, 2), "lufs": lu, "size": size, "joins": len(joins), "blacks": blacks[:6], "frozen": frozen[:6]}

def verdict(row, path=None):
    """(status, evidence) of a joined film: pass or fail by the code check alone, Rs 0; void when its master cannot be had."""
    from whatifs import release as REL
    fid = str(row.get("id") or "")
    try: p, digest = REL.master(row, path)
    except Exception as e: return "void", {"why": scrub(f"its master could not be had: {e}")[:160], "version": SJ.version()}
    try: bad, m = measure(p, json.loads(row.get("line_map") or "{}"))
    except Exception as e: return "void", {"why": scrub(f"its master could not be measured: {type(e).__name__}: {e}")[:160], "version": SJ.version(), "digest": digest}
    ev = {"digest": digest, "version": SJ.version(), "measures": m, "check": "code: joins, opening, end, loudness, length"}
    if bad: log(f"joined film {fid} fails: {'; '.join(bad)}", "WARN", fid); return "fail", dict(ev, why="; ".join(bad)[:240])
    return "pass", ev

def again(row, why):
    """The one mend of a joined film its check refused: when the no is about its loudness, its sound is brought to the film's loudness once more; else "" and the no stands."""
    if "mended" in str(row.get("checks") or "") or "LUFS" not in str(why): return ""
    from whatifs import release as REL, shorts2 as SH
    sid = str(row["id"]); wd = os.path.join(WORK, sid); os.makedirs(wd, exist_ok=True); src, _d = REL.master(row); out = os.path.join(wd, f"{sid}_again.mp4"); loud(src, out)
    store().update("Specials", "id", sid, dict(SH._keep_master(sid, out, "", now_utc()), checks=(str(row.get("checks") or "") + " | mended: its loudness once more").strip(" |"))); return out


# ------------------------------------------------------------------ one job
def describe(stories, rec):
    """The words under the film: its chapters and its Shorts."""
    return "\n".join(["Twelve of our stories, the best first.", "", *[f"{int(t // 60)}:{int(t % 60):02d} {name}" for t, name in rec["chapters"]], "", "The Shorts:", *[f"https://www.youtube.com/shorts/{row.get('yt_id')}" for row, _st in stories]])

def run(now=None):
    """Make the next joined film when it is due: its words (one call), its money asked, its voice, its file, kept in his Drive and on record, for the door to judge. Never raises."""
    from whatifs import governor as G, notify as NT, publicdoor as DOOR, release as REL, setfilm as SF, shorts2 as SH
    now = now or now_utc(); fetched = []      # every master this job brought to the machine: off it again when the job ends, used or not
    try:
        if not due(now): return {"ok": False, "skipped": "nothing is due"}
        ep = f"SJ{now:%Y%m%d%H%M}"; most = price(sum(WORDS[w][1] for w in ("opening", "ending")) / ST.WPS + (N - 1) * WORDS["link"][1] / ST.WPS)
        if most["inr"] > MOST_INR: raise Held(f"it would cost Rs {most['inr']:.0f}; Rs {MOST_INR:.0f} is the most")
        ok, why = G.extras_allowed(most["inr"], kind="film")
        if not ok: log(f"joined film: waits for money ({why})", "INFO"); return {"ok": False, "waits": f"money: {why}"}
        rows, masters = [], []
        for row in finished():
            fetched.append(os.path.join(WORK, str(row["id"]), f"{row['id']}.mp4"))
            try: master, _ = REL.master(row)
            except REL.Unread: raise      # Drive did not answer: no Short is struck off for it, the next job asks again
            except RuntimeError as e:      # gone from Drive, or another file than the record names
                SPL._row(UNUSABLE, row["id"], now, json=_master_ref(row))
                log(f"joined film: skipping {row['id']} because its master is unusable: {scrub(e)[:160]}", "WARN")
                NT.send("slot_skipped", f"The joined film leaves out '{row['title']}' because its master in Drive is missing or is another file. It can be included once its master is restored on the film's row.",
                        episode=row["id"], dedupe_key=f"join_master|{row['id']}")
                continue
            rows.append(row); masters.append(master)
            if len(rows) == N: break
        if len(rows) < N: return {"ok": False, "waits": f"only {len(rows)} of {N} masters can be used"}
        stories = [(r, story_of(r["id"])) for r in rows]
        from whatifs import comicwrite as CW
        from whatifs.models import ask
        system, prompt = _fill(N), told(stories)
        bound = CW.most("story_writer", system, prompt, ST.MOST_TOKENS) + most["lines"]["voices"]
        if bound > MOST_INR: raise Held(f"the writer and voices could cost Rs {bound:.2f}; Rs {MOST_INR:.0f} is the most")
        ok, why = G.extras_allowed(bound, kind="film")
        if not ok: return {"ok": False, "waits": f"money: {why}"}
        w = words(ask("story_writer", system, prompt, max_tokens=ST.MOST_TOKENS, temperature=0.9, episode=ep, fake_key="join_writer"), N)
        made = make(stories, w, ep, os.path.join(WORK, ep), masters=masters); rec = {"shorts": [str(r["id"]) for r in rows], "key": key([str(r["id"]) for r in rows]), "chapters": made["chapters"], "joins": made["joins"], "shots": made["shots"]}
        row = {"ts": iso(now), "id": ep, "kind": KIND, "format": FORMAT, "title": w["title"], "status": DOOR.NO_VERDICT, "checks": "code: joins, opening, end, loudness, length", "premise": describe(stories, rec), "sec": made["seconds"], "line_map": SPL._js(rec), "yt_id": "",
               "script": "\n".join([w["opening"], *w["links"], w["ending"]]), **SH._keep_master(ep, made["path"], made["cover"], now)}
        store().append("Specials", [row]); log(f"joined film {ep}: {made['seconds']:.0f} s of {N} Shorts, made", "INFO", ep); return dict(row, ok=True, path=made["path"])
    except (Held, ST.Unread, SF.Held) as x: log(f"joined film: not made: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200]}
    except Exception as x: log(f"joined film: the job broke: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200]}
    finally:
        for f in fetched:
            with contextlib.suppress(OSError): os.remove(f)
