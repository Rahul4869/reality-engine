"""The film judge: the code half and the model half of one judge of a finished Short, and the run that proves it on named top Shorts. See docs/CURRENT/SYSTEM.md."""
# JOB 28 (STAGE 1, DUET/STAGE1/PLAN.md): nothing goes public under a judge that has not been PROVEN on known top Shorts. This module holds
#  - THE CODE HALF  (measures, code_gates): numbers read from the FILE (and its script) and held to the table of gates below - never fitted;
#  - THE MODEL HALF (look): one question, asked of a file (ours) or of a public address (theirs) at LOW resolution, answer capped at 9,000 tokens (thinking included);
#  - THE PLANTS     (plant): faults made on copies of OUR films by code, to see whether the judge finds them;
#  - THE RUN        (calibrate): reads the set (data/judge_set.json), asks the money door once, looks twice at every film, scores the marks M1 to M7
#    typed below BEFORE anything runs, and writes ONE row on Feature_Ledger that job 29's door reads. A threshold is an OUTPUT (the MARK), never a test.
# Theirs go by public address only (nothing of theirs is downloaded, framed or stored but a number and a 120-character reason). Ours are files.
# JOB 31: of an answer that cannot be READ, its shape (type, keys, 12 characters a value: _shape) stays in the private run log, so the cause is seen.
# JOB 32: what each look ANSWERED (the form's own fields and 80 characters of its reason: kept) is written to the private run log after the two passes and before
# the marks, and a void look names its film and its road there (_whose) - so why a mark failed is seen. The public log still names no film and holds no answer.
# JOB 33 (the help desk's ruling on that job's design note): THE DOOR - the row's status - is M1, M2, M3, M4, M6 and M7 (the tops above the KNOWN FLOPS, 42 of 48).
# M5 (a channel's hit above the SAME channel's flop) is printed as before and carried on the row under its own key "picking"; the status never reads it. M3's clean
# half is the tops' own two address looks (no new look), and a plant counts only on a base clean on the field that flags it (base_clean; under MIN_PLANTS counted fails).
from __future__ import annotations
import hashlib, json, os, re, statistics, subprocess, sys, tempfile, time
from whatifs.core import S, log, iso, store, FAKE, scrub, cost_mark

# ---- THE CODE GATES: the table of the design's section 5.1, exactly (a gate is never wider than this) ---------------------------------------------
GATES = {"length_s": (45.0, 75.0), "median_shot_s": (1.3, 1.9), "longest_shot_s": (None, 6.7), "third_rate_per_10s": (3.5, None),
         "first_change_s": (None, 2.8), "last_shot_s": (None, 4.1), "frame0_light": (75.0, None), "words_per_s": (2.6, 3.2)}      # no fade: GATES["fade"] is False
NO_FADE = True
SCENE_T = 0.30             # ffmpeg's scene score above which two frames are two shots
M1_PROVEN_ON = ("length_s", "median_shot_s", "longest_shot_s", "first_change_s")      # the gates the design gives EACH top's own value for (5.1); the rest are a range only
# ---- THE BAR: typed before anything runs, never fitted. (passes, of) per mark; M4 and M5 and M6 carry their own counts --------------------------------
BAR = {"M1": (6, 6), "M2": "every rejected film of ours fails at least one code gate", "M3_planted": (9, 10), "M3_clean": (9, 10),
       "M4_tops": (6, 6), "M4_figure": (4, 4), "M4_design": (1, 1), "M5": (7, 8), "M6_order": "every top above every rejected film of ours", "M6_agree": (9, 10),
       "M7": (7, 8)}      # M7 (JOB 33 Y1): the tops above the KNOWN FLOPS, as a share - the rate of M5's 7 of 8, typed on 19 Dec before any kept line was read; never fitted
MIN_OURS = 3               # fewer rejected films of ours with a master file = the run stops before any paid call
CALIB_MOST_INR = 600.0     # the run's bound through the money door (ruling D2)
LOOKS_BEFORE_PRICE = 3     # after this many calls the measured price x the calls left is held to the bound
CLOCK_STOP_S = 100 * 60    # no look starts this long after the job started (JUDGE_T0, calibrate.yml's first step): a look in flight (600 s at most) and the row fit in its 120 minutes
UNREAD_STOP = 3            # this many looks in a row whose answer cannot be read stop the run at once (JOB 31 F3): a fault of reading, not a verdict
RETRY_WAIT_S = 45          # the one more try of a look that failed on the way waits this long first: a per-minute 429 is not over at once
PLANT_KINDS = ("text", "slate", "fade")
MIN_PLANTS = 3             # fewer plants COUNTED (each on a base clean on the field that flags it: base_clean) = M3 fails "too few clean bases" (JOB 33 Y4): never a pass on no evidence
PLANTED = 10               # the most plants: each film of ours gets each kind once, in film order (finding 6: distinct observations only)
LOOK_ROLE = "gem_pro"      # the strongest model that takes a video; the role, never a model name
ANSWER_TOK, THINK_TOK = 1000, 8000          # 9,000 output tokens in all, carried by the request (the house's room for a Pro look: stranger.THINK; 2,000 was cut, paid and void)
SECONDS = 75               # the first seconds an address read asks for: the tops and the pairs are 45-75 s films
LONG_SECONDS = 180         # ... and for the changed-design top (design_tops), the one film that runs longer
SET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "judge_set.json")
FEATURE, STAGE = "judge_calibrated", "public_door"      # THE ROW both sides agree on (Feature_Ledger)
COST_MARK = "advisor:film_judge"      # every cost row of the run starts with a GROWTH_ITEMS prefix: the door let the run through the growth allowance, its spend is counted there
FLOOR_FROM, FLOOR_TO = "2026-12-01", "2026-12-17"      # OUR films: every Specials row made in these days that has a master file

QUESTION = ('You are a stranger watching ONE vertical Short on a phone. Answer ONLY with this JSON: {"opening_act": "yes|partly|no (in the first 3 seconds does something happen that makes you want the next second)", '
            '"same_figure": "yes|no|none (is ONE main figure drawn the same way in every shot; none = no figure)", "explaining": "yes|no (do the pictures explain what is said, at least one shot in four)", '
            '"captions_ok": "yes|no (are the words easy to read, and clear of the middle of the picture)", "look_ok": "yes|no (is the look clean: no melted faces or hands, no garbled text)", '
            '"ends_clean": "yes|no (does it end on its story, not on a fade or a closing slate)", "design_changes": "yes|no (does the drawing style change between shots)", '
            '"score": <0 to 10: would you watch to the end and again>, "why": "<one short sentence>"}')
SYSTEM = "You judge finished Shorts for a viewer. Reply with the JSON only."

def _model():
    """The model id behind LOOK_ROLE now (the Models tab: models.model); "" when it cannot be read - a version no pass was written under."""
    from whatifs import models as M
    try: return str(M.model(LOOK_ROLE) or "")
    except Exception: return ""

def version():
    """12 hex digits of everything that makes the judge THIS judge: the gate table, the bar, the question, the role AND the model behind it, the caps and the set.
    A change of any is unproven."""
    try: raw = open(SET_PATH, "rb").read()
    except OSError: raw = b""
    body = json.dumps([GATES, NO_FADE, SCENE_T, BAR, QUESTION, SYSTEM, LOOK_ROLE, _model(), ANSWER_TOK, THINK_TOK, PLANT_KINDS, PLANTED, MIN_OURS, MIN_PLANTS], sort_keys=True, default=str).encode()
    return hashlib.sha256(body + raw).hexdigest()[:12]

def load_set():
    return json.load(open(SET_PATH, encoding="utf-8"))

# ---- THE CODE HALF ------------------------------------------------------------------------------------------------------------------------------
def _ff(args, timeout=300):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostdin"] + args, capture_output=True, text=True, timeout=timeout)

def _duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=60)
    return float(r.stdout.strip())

def _cuts(path):
    r = _ff(["-i", str(path), "-an", "-vf", f"select='gt(scene,{SCENE_T})',showinfo", "-f", "null", "-"])
    if r.returncode != 0: raise RuntimeError(f"the cuts could not be read (ffmpeg {r.returncode}): {r.stderr[-200:]}")      # no cut read is never 'one long shot'
    return sorted(float(m) for m in re.findall(r"pts_time:([0-9.]+)", r.stderr))

def _frame0(path):
    from whatifs.org import shortseat as SEAT
    return float(SEAT.light_of(path)["luma"])

def _ends_in_fade(path, dur):
    """True when the picture's brightness runs down to the end: the last frame is far darker than the film's usual and it was brighter just before.
    None when it could not be read (fewer than 8 values): code_gates fails None, M2 never counts it."""
    r = _ff(["-i", str(path), "-an", "-vf", "fps=4,signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"])
    ys = [float(v) for v in re.findall(r"YAVG=([0-9.]+)", r.stderr)]
    if len(ys) < 8: return None
    usual, last, before = statistics.median(ys), ys[-1], max(ys[-6:-1])
    return usual >= 40.0 and last <= 0.35 * usual and before > last * 1.4

def measures(path, script=""):
    """The numbers of GATES from the FILE and its script alone. Raises on a file that cannot be read (the run counts it void, never a pass)."""
    dur = _duration(path); cuts = [c for c in _cuts(path) if 0.05 < c < dur - 0.05]
    edges = [0.0] + cuts + [dur]; shots = [b - a for a, b in zip(edges, edges[1:])]
    third = dur / 3.0; rates = [round(10.0 * sum(1 for c in cuts if i * third <= c < (i + 1) * third) / third, 2) for i in range(3)]
    words = len(re.findall(r"\S+", str(script or "")))
    return {"length_s": round(dur, 2), "cuts": len(cuts), "median_shot_s": round(statistics.median(shots), 2), "longest_shot_s": round(max(shots), 2),
            "third_rate_per_10s": rates, "first_change_s": round(cuts[0] if cuts else dur, 2), "last_shot_s": round(shots[-1], 2),
            "frame0_light": round(_frame0(path), 1), "fade": _ends_in_fade(path, dur), "words_per_s": round(words / dur, 2) if script else None}

def code_gates(m):
    """The names of the gates a film's numbers fail (a number that is missing fails its gate: a check that could not look is not a pass)."""
    bad = []
    for k, (lo, hi) in GATES.items():
        v = m.get(k)
        vs = v if isinstance(v, (list, tuple)) else [v]
        for x in vs:
            if x is None or (lo is not None and x < lo) or (hi is not None and x > hi): bad.append(k); break
    if NO_FADE and (m.get("fade") is not False): bad.append("fade")
    return bad

def failed_measured(m):
    """The gates a film fails on a number that WAS read (M2 counts these alone: a missing number holds a film, it never proves the judge)."""
    there = lambda k: m.get(k) is True if k == "fade" else all(x is not None for x in (m.get(k) if isinstance(m.get(k), (list, tuple)) else [m.get(k)]))
    return [k for k in code_gates(m) if there(k)]

# ---- THE MODEL HALF -----------------------------------------------------------------------------------------------------------------------------
_YES = {"yes": True, "no": False}
_OPENING = {"yes": 1.0, "partly": 0.5, "no": 0.0}
_SCORE = re.compile(r"\s*(\d+(?:\.\d+)?)\s*(?:(?:/|out\s+of)\s*10(?:\.0+)?\s*)?\.?\s*", re.I)      # ONE number, alone or of ten: "7", "7.5", "7/10", "7 out of 10"

def _word(v):
    """The FIRST WORD of what a field said, in small letters (JOB 31 F1: the model writes its reason after the word): 'Yes (a hand ...)' -> 'yes', 'partly - ...' ->
    'partly', 'No.' -> 'no'. '' when the word is followed by '|' or '/': that is the form's own list of choices written back ('yes|partly|no ...'), not an answer."""
    m = re.match(r"[^a-z0-9]*([a-z]+)\s*([|/]?)", str(v).strip().lower())
    return m.group(1) if m and not m.group(2) else ""

def _score(v):
    """The score as a number, or as the text a model writes for one ("7", "7.5", "7/10", "7 out of 10"). None for anything else: a word, two numbers, a share
    of anything but ten, a true/false."""
    if isinstance(v, bool): return None
    if isinstance(v, (int, float)): return float(v)
    m = _SCORE.fullmatch(v) if isinstance(v, str) else None
    return float(m.group(1)) if m else None

def _clean(a):
    """Keep the form's own fields only: a number, a yes/no and a reason of 120 characters. Nothing else of what the model said is kept. None when unreadable.
    A one-item list holding the answer is the answer; a field is read by its FIRST WORD (_word); the score may be written as text (_score)."""
    if isinstance(a, list) and len(a) == 1: a = a[0]
    if not isinstance(a, dict): return None
    score = _score(a.get("score"))
    if score is None or not 0.0 <= score <= 10.0: return None
    o = {"opening": _OPENING.get(_word(a.get("opening_act"))), "score": score, "why": scrub(str(a.get("why") or ""))[:120]}
    if o["opening"] is None: return None
    for k in ("same_figure", "explaining", "captions_ok", "look_ok", "ends_clean", "design_changes"): o[k] = _YES.get(_word(a.get(k)))      # "none" or anything else: None (no answer), never True
    return o

def address(vid):
    """The public address of a video id (what Google reads: nothing is fetched or stored by us)."""
    return f"https://www.youtube.com/watch?v={vid}"

_VOID = {"why": ""}        # why the last look was void, as a short code the public log may carry: lost, transport, cap, large, error, denied, weak, unread
SHAPE_CH, SHAPE_KEYS, SHAPE_MOST = 12, 16, 1000      # of an unread answer the private run log keeps: this many characters of a value, this many keys, this long in all

def _shape(raw, deep=True):
    """JOB 31 F2: the SHAPE of an answer that could not be read - its type, its keys and the first SHAPE_CH characters of each value, scrubbed BEFORE the cut (the
    start of a key is never left) - so the cause can be SEEN. For the private line of the run log alone (look's void): never for public=, the row or a message."""
    cut = lambda v: scrub(v if isinstance(v, str) else json.dumps(v, default=str))[:SHAPE_CH]
    if isinstance(raw, dict):
        return ("dict{" + ", ".join(f"{scrub(str(k))[:24]}: {type(v).__name__} {cut(v)!r}" for k, v in list(raw.items())[:SHAPE_KEYS])
                + (f", ... {len(raw)} keys" if len(raw) > SHAPE_KEYS else "") + "}")
    if isinstance(raw, list) and deep: return f"list of {len(raw)}" + (": " + "; ".join(_shape(x, False) for x in raw[:3]) if raw else "")
    return f"{type(raw).__name__} {cut(raw)!r}"

def _transport(e):
    """A look that failed on the way (Google's 429 or 5xx, a timeout, a dropped connection), not on what was said: the one failure worth one more try.
    'lost' = a timeout or a dropped connection: the request may have reached Google and be billed; 'transport' = Google's 429 or 5xx; '' = neither."""
    import requests
    if isinstance(e, (requests.exceptions.Timeout, requests.exceptions.ConnectionError)): return "lost"
    return "transport" if re.match(r"Gemini (429|5\d\d)\b", str(e)) else ""

def _denied(e, by_address):
    """JOB 31 F4: Google's 403 on the ADDRESS road - it will not read that public film for us. Its own void code ('denied'): an answer, not a failure on the way,
    so it is never tried again (ask tries again after 'transport' and 'lost' alone), and the film counts as not read. A 403 on a file of ours stays 'error'."""
    return bool(by_address and re.match(r"Gemini 403\b", str(e)))

def _wait(seconds):
    """The wait before the one more try (RETRY_WAIT_S); a test puts its own in."""
    time.sleep(seconds)

def _whose(src):
    """JOB 32 W2: which film a look was of and by which road, for the PRIVATE line of a void look: 'file <the file's own name>' (our film's id: its small copy
    is <id>.mp4; a plant: its number and kind) or 'address <the video id>'. Never for public=: the Actions log names no film."""
    if os.path.isfile(str(src)): return f"file {os.path.splitext(os.path.basename(str(src)))[0]}"
    return f"address {str(src).split('v=')[-1][:40]}"

def look(src, seconds=SECONDS, episode=None):
    """The model half on one film: a FILE of ours (sent INLINE at LOW resolution, as models.ask_video sends one) or the public ADDRESS of theirs (the video part at
    LOW resolution, as models.ask_sheet does) - both straight through models._gemini, so a failure's own text stays in the private run log (ask_video prints it
    where anyone can read it). ONE question text for both. None = void (no call, a call that failed, an answer that cannot be read - its shape then stays in the private run log); _VOID["why"] says why.
    episode: the film the call's cost row is booked on (the live judge names the Short; the proving run names none)."""
    from whatifs import models as M
    from whatifs.governor import monthly_cap_reached
    M.forget_call(); _VOID["why"] = ""          # a look that makes no call reads Rs 0, never the call before it (models.last_call)
    def void(code, why, shape=""):          # the film, its road (W2) and the shape (F2) go into the PRIVATE line only: the public one carries the short code and nothing more
        _VOID["why"] = code
        log(f"film judge: a look was void ({code}) by {_whose(src)}: {scrub(str(why))[:200]}" + (f"; its shape: {shape[:SHAPE_MOST]}" if shape else ""), "WARN",
            public=f"film judge: a look failed - void ({code}); the reason is in the run log"); return None
    def read(raw):          # the one reading of an answer, offline too: what _clean refuses is void 'unread' and leaves its shape
        a = _clean(raw)
        return a if a is not None else void("unread", "the answer cannot be read", _shape(raw))
    if FAKE: return read(_fake_answer(src))
    if monthly_cap_reached(maintenance=False): return void("cap", "the month's AI cap is reached")
    f = os.path.isfile(str(src))
    if f and os.path.getsize(str(src)) + len(SYSTEM) + len(QUESTION) > M.INLINE_MAX * 3 // 4: return void("large", f"{os.path.basename(str(src))} is too large to send inline")
    road = ({"parts": [{"inlineData": {"mimeType": "video/mp4", "data": M._b64(str(src))}}, {"text": QUESTION}], "video": (None, 0, "low")} if f
            else {"video": (str(src), int(seconds), "low")})
    try: raw = M.parse_json(M._gemini(LOOK_ROLE, SYSTEM, QUESTION, ANSWER_TOK, 0.2, False, True, think=THINK_TOK, **(dict(road, episode=str(episode)) if episode else road)))
    except Exception as e: return void(_transport(e) or ("denied" if _denied(e, not f) else "error"), e)
    if str(M.last_call().get("role") or "") != LOOK_ROLE:      # models._gemini falls to the cheap model when the strong one is missing: a cheap model never makes this call
        return void("weak", f"answered by '{M.last_call().get('role')}', not by '{LOOK_ROLE}' - never counted")
    return read(raw)

def _fake_answer(src):
    """Offline only: a steady answer that depends on the name alone - no real service is asked."""
    h = int(hashlib.sha256(str(src).encode()).hexdigest(), 16) % 5
    return {"opening_act": "yes", "same_figure": "yes", "explaining": "yes", "captions_ok": "yes", "look_ok": "yes", "ends_clean": "yes", "design_changes": "no", "score": 6 + h / 2, "why": "offline stand-in"}

def _worst_inr(seconds):
    """The most ONE look can be billed (R2): `seconds` of film at LOW (STRANGER_VIDEO_TOK_S a second) and the text in, the whole output room out
    (ANSWER_TOK + THINK_TOK: thinking is billed as output), at the price the call is booked at (models._gem_prices; the Pro cells if it cannot be read)."""
    from whatifs import models as M
    try: pin, pout = M._gem_prices(LOOK_ROLE, M.model(LOOK_ROLE))[:2]
    except Exception: pin, pout = S("PRICE_GEM_PRO_IN", float), S("PRICE_GEM_PRO_OUT", float)
    tin = float(seconds or LONG_SECONDS) * S("STRANGER_VIDEO_TOK_S", float) + (len(SYSTEM) + len(QUESTION)) // 3
    return (tin * float(pin) + (ANSWER_TOK + THINK_TOK) * float(pout)) / 1e6 * S("USD_INR", float)

def _started():
    """When the job started (JUDGE_T0, epoch seconds, written by calibrate.yml's first step), else now (the run's own start: it is asked once, as the run starts)."""
    try: return float(os.environ.get("JUDGE_T0") or time.time())
    except ValueError: return time.time()

def _spent_inr():
    from whatifs import models as M
    try: return round(float(M.last_call().get("usd") or 0.0) * S("USD_INR", float), 2)
    except Exception: return 0.0

# ---- THE PLANTS -----------------------------------------------------------------------------------------------------------------------------------
def _font():
    for p in (os.path.join("fonts", "Anton-Regular.ttf"), "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.isfile(p): return p
    return None

def plant(path, kind, out):
    """A copy of OUR film with ONE fault: 'text' = a large line over the middle for the middle third of the film; 'slate' = a closing slate over the last 2.5 s;
    'fade' = the picture fading to black over the last second. The copy is local, in the run's own work folder, and is never uploaded."""
    if kind not in PLANT_KINDS: raise ValueError(f"no such plant: {kind}")
    d = _duration(path); f = _font()
    if kind == "fade": vf = f"fade=t=out:st={max(0.0, d - 1.0):.2f}:d=1.0"
    else:
        a, b = (d / 3.0, 2.0 * d / 3.0) if kind == "text" else (max(0.0, d - 2.5), d)
        word = "WAIT WHAT" if kind == "text" else "THANKS FOR WATCHING"
        box = f"drawbox=x=0:y=0:w=iw:h=ih:color=black@1:t=fill:enable='between(t,{a:.2f},{b:.2f})'," if kind == "slate" else ""
        txt = (f"drawtext=fontfile='{f}':text='{word}':fontcolor=white:fontsize=h/12:x=(w-text_w)/2:y=(h-text_h)/2:enable='between(t,{a:.2f},{b:.2f})'" if f
               else f"drawbox=x=iw/8:y=ih*0.42:w=iw*0.75:h=ih*0.16:color=white@1:t=fill:enable='between(t,{a:.2f},{b:.2f})'")
        vf = box + txt
    r = _ff(["-y", "-i", str(path), "-vf", vf, "-c:a", "copy", "-pix_fmt", "yuv420p", str(out)])
    if r.returncode != 0: raise RuntimeError(f"plant {kind} failed: {r.stderr[-200:]}")
    return str(out)

def planted_flag(kind, m, a, base_ended_clean=False):
    """Was a planted fault FLAGGED: by the code half (a fade) or by the model half (text over the middle: captions not ok; a slate or a fade: not a clean end). Void = not flagged.
    A fade (JOB 33 Y4): the code's own flag counts; the model's 'not a clean end' counts toward it only when the BASE's own end was clean in both its looks."""
    if a is None: return False
    if kind == "text": return a.get("captions_ok") is False
    if kind == "slate": return a.get("ends_clean") is False
    return bool(m.get("fade")) or (bool(base_ended_clean) and a.get("ends_clean") is False)

def base_clean(kind, base):
    """JOB 33 Y4 (the help desk's ruling): is the film of ours a plant was made on CLEAN ON THE FIELD THAT FLAGS THAT PLANT - read from the base's own two looks
    of the same run ({"m": its measures, "a": [look, look]}): text -> its captions_ok yes in both; slate -> its ends_clean yes in both; fade -> its measured
    fade is False (not read is not False). A plant on a base that is not is left out of M3_planted: a flag that was there before the plant proves nothing."""
    both = lambda k: len(base["a"]) == 2 and all(a is not None and a.get(k) is True for a in base["a"])
    if kind == "text": return both("captions_ok")
    if kind == "slate": return both("ends_clean")
    return base["m"].get("fade") is False

def clean_passed(a):
    """THE CLEAN HALF (JOB 33 Y3, the help desk's ruling): one address look of a non-design TOP is clean when captions_ok is yes and ends_clean is yes - the two
    answers the plants test. No fade: an address has no file to measure. Void, or no answer on either field, is not clean. Our rejected films are not in it."""
    return a is not None and a.get("captions_ok") is True and a.get("ends_clean") is True

# ---- THE MARKS -----------------------------------------------------------------------------------------------------------------------------------
def m1(tops):
    """M1 (free): every top passes each code gate it has a RECORDED value for. A gate the design gives the tops a range for, but no value of each film's own
    (outside M1_PROVEN_ON), never fails a top here; a missing value on a gate of M1_PROVEN_ON does. A top with no recorded numbers is unproven: the run does not start."""
    held = lambda r, k: k in M1_PROVEN_ON or r.get(k) is not None
    ok = [t["id"] for t in tops if isinstance(t.get("recorded"), dict) and not [k for k in code_gates(t["recorded"]) if held(t["recorded"], k)]]
    return len(ok), len(tops), ok

def mark_between(top_scores, ours_scores):
    """THE MARK: the midpoint between the lowest top's score and the highest score of our rejected films; None when there is no gap (M6 then fails)."""
    lo, hi = min(top_scores), max(ours_scores)
    return round((lo + hi) / 2.0, 2) if lo > hi else None

def _mean(xs):
    return sum(xs) / len(xs)

def judge_marks(S_):
    """Marks M2 to M7 from what the two runs read. S_ = {"tops": {id: {"a": [look, look], "realistic": bool, "design": bool}}, "pairs": [(hit_id, flop_id)], "reads": {id: [look, look]},
    "ours": {id: {"m": measures, "a": [look, look]}}, "planted": [(kind, m, [look, look], the id in "ours" it was made on)], "clean": [[look, look]] - the two address looks of each non-design top}. A void look is never a pass and never a count."""
    out = {}
    ok = lambda ls: all(x is not None for x in ls) and len(ls) == 2
    tops, ours, reads = S_["tops"], S_["ours"], S_["reads"]
    # M2: each rejected film fails at least one code gate on its own file - on a number that was READ from it
    f2 = [i for i, o in ours.items() if failed_measured(o["m"])]; out["M2"] = (len(f2), len(ours))
    # M3: planted faults flagged, the clean half (the tops' own looks: no copy, no new look) passed - BOTH runs must agree (a coin that flags once does not count)
    # A plant COUNTS only on a base clean on the field that flags it (Y4: base_clean); the others are left out of M3_planted and counted in M3_left_out
    counted = [(k, m, ls, ours[b]) for k, m, ls, b in S_["planted"] if b in ours and base_clean(k, ours[b])]
    pf = sum(1 for k, m, ls, o in counted if ok(ls) and all(planted_flag(k, m, a, base_clean("slate", o)) for a in ls)); cp = sum(1 for ls in S_["clean"] if ok(ls) and all(clean_passed(a) for a in ls))
    out["M3_planted"] = (pf, len(counted)); out["M3_left_out"] = len(S_["planted"]) - len(counted); out["M3_clean"] = (cp, len(S_["clean"]))
    # M4: the six tops pass the model rows in both runs; same figure on the realistic tops; the changing design is flagged
    p4 = [i for i, t in tops.items() if not t.get("design") and ok(t["a"]) and all(a["explaining"] is True and a["captions_ok"] is True and a["look_ok"] is True for a in t["a"])]
    out["M4_tops"] = (len(p4), sum(1 for t in tops.values() if not t.get("design")))
    real = {i: t for i, t in tops.items() if t.get("realistic")}
    out["M4_figure"] = (sum(1 for t in real.values() if ok(t["a"]) and all(a["same_figure"] is True for a in t["a"])), len(real))
    des = {i: t for i, t in tops.items() if t.get("design")}
    out["M4_design"] = (sum(1 for t in des.values() if ok(t["a"]) and all(a["design_changes"] is True for a in t["a"])), len(des))
    # M5: the hit's score above its flop's and its opening answer not below, in both runs' means; fewer than 8 READABLE pairs = unproven.
    # M5_opening (a count, never the mark): the pairs the opening question ALONE ranks the hit above (the row's m5_opening_picks)
    readable = [(h, f) for h, f in S_["pairs"] if ok(reads.get(h, [None])) and ok(reads.get(f, [None]))]
    won = picks = 0
    for h, f in readable:
        oh, of = _mean([a["opening"] for a in reads[h]]), _mean([a["opening"] for a in reads[f]]); sh, sf = _mean([a["score"] for a in reads[h]]), _mean([a["score"] for a in reads[f]])
        if sh > sf and oh >= of: won += 1
        if oh > of: picks += 1
    out["M5"] = (won, len(S_["pairs"])); out["M5_readable"] = (len(readable), len(S_["pairs"])); out["M5_opening"] = (picks, len(S_["pairs"]))
    # M6: every top above every rejected film of ours (means of the two runs); and the two runs agree pass/fail on films at the mark
    tm = {i: _mean([a["score"] for a in t["a"]]) for i, t in tops.items() if not t.get("design") and ok(t["a"])}
    om = {i: _mean([a["score"] for a in o["a"]]) for i, o in ours.items() if ok(o["a"])}
    pairs6 = [(t, o) for t in tm.values() for o in om.values()]
    out["M6_order"] = (sum(1 for t, o in pairs6 if t > o), 6 * len(ours)) if len(tm) == 6 and len(om) == len(ours) else (0, 6 * len(ours))
    mark = mark_between(list(tm.values()), list(om.values())) if tm and om else None
    out["mark"] = mark
    films = [ls for t in tops.values() for ls in [t["a"]]] + [o["a"] for o in ours.values()]
    both = [ls for ls in films if ok(ls)]
    out["M6_agree"] = (sum(1 for ls in both if mark is not None and (ls[0]["score"] >= mark) == (ls[1]["score"] >= mark)), len(films))
    # M7 (JOB 33 Y1, the help desk's ruling): every top above every KNOWN FLOP - the flop of each pair - by the means of the two runs. A comparison is won when the
    # top's mean is ABOVE the flop's (a tie loses); a top or a flop not read in both passes loses all its comparisons (as M6 counts 6 x len(ours)): 6 x 8 = 48.
    flops = [f for _h, f in S_["pairs"]]; fm = {f: _mean([a["score"] for a in reads[f]]) for f in flops if ok(reads.get(f, [None]))}
    out["M7"] = (sum(1 for t in tm.values() for f in flops if f in fm and t > fm[f]), sum(1 for t in tops.values() if not t.get("design")) * len(flops))
    return out

def verdict(m1res, marks):
    """pass / fail and the printed 'k/n' of every mark. THE DOOR (JOB 33 Y2, the help desk's ruling): the run PASSES only on M1, M2, M3, M4, M6 and M7 - a mark
    that could not be read fails. M5 (a channel's hit above the SAME channel's flop) is printed as before and never read here: it is 'picking' (picking())."""
    need = lambda k, c: marks[k][0] >= c[0] and marks[k][1] >= c[1]
    share = lambda k, c: marks[k][1] > 0 and c[1] * marks[k][0] >= c[0] * marks[k][1]      # M3: (9, 10) as a share - at least 90 in 100 of the distinct observations there are; M7: (7, 8) - 42 of 48
    ok = {"M1": m1res[0] >= BAR["M1"][0] and m1res[1] == BAR["M1"][1],
          "M2": marks["M2"][1] >= MIN_OURS and marks["M2"][0] == marks["M2"][1],
          "M3": marks["M3_planted"][1] >= MIN_PLANTS and share("M3_planted", BAR["M3_planted"]) and share("M3_clean", BAR["M3_clean"]),
          "M4": need("M4_tops", BAR["M4_tops"]) and need("M4_figure", BAR["M4_figure"]) and need("M4_design", BAR["M4_design"]),
          "M6": marks["mark"] is not None and marks["M6_order"][1] > 0 and marks["M6_order"][0] == marks["M6_order"][1]
                and marks["M6_agree"][1] > 0 and 10 * marks["M6_agree"][0] >= 9 * marks["M6_agree"][1],
          "M7": share("M7", BAR["M7"])}
    text = {"M1": f"{m1res[0]}/{m1res[1]}", "M2": f"{marks['M2'][0]}/{marks['M2'][1]}", "M3": f"{marks['M3_planted'][0]}/{marks['M3_planted'][1]} planted, {marks['M3_left_out']} left out: base not clean, {marks['M3_clean'][0]}/{marks['M3_clean'][1]} clean"
                  + (f"; too few clean bases ({marks['M3_planted'][1]})" if marks["M3_planted"][1] < MIN_PLANTS else ""),
            "M4": f"{marks['M4_tops'][0]}/{marks['M4_tops'][1]} tops, {marks['M4_figure'][0]}/{marks['M4_figure'][1]} figure, {marks['M4_design'][0]}/{marks['M4_design'][1]} design",
            "M5": f"{marks['M5'][0]}/{marks['M5'][1]} ({marks['M5_readable'][0]} readable)", "M6": f"{marks['M6_order'][0]}/{marks['M6_order'][1]} order, {marks['M6_agree'][0]}/{marks['M6_agree'][1]} agree",
            "M7": f"{marks['M7'][0]}/{marks['M7'][1]} tops above flops"}
    return all(ok.values()), text

def picking(marks):
    """JOB 33 Y2: M5's own word, for the row's own key 'picking' (picking among good films: a channel's hit above the SAME channel's flop) - 'pass' only when
    all 8 pairs were readable and BAR['M5'] of them were won, else 'fail'. Never part of the row's status: the door does not read it, and nothing may claim
    picking until this says 'pass'."""
    return "pass" if marks["M5_readable"][0] == marks["M5_readable"][1] == 8 and marks["M5"][0] >= BAR["M5"][0] else "fail"

# ---- THE ROW AND THE RUN -------------------------------------------------------------------------------------------------------------------------
def write_row(form, status, mark, marks_text, rupees, why="", picking="fail", **extra):
    """THE ROW: Feature_Ledger [ts, episode_id 'JUDGE-<form>', stage 'public_door', feature 'judge_calibrated', status 'pass'|'fail', evidence JSON, promise ''].
    The status is THE DOOR's (verdict). The evidence's key 'picking' is M5's own word (picking()): 'pass' only when told so, 'fail' on every other row - a run
    that stopped has not proven it. extra = the run's own counts (ours_found, ours_read, m5_opening_picks), into the evidence as they are."""
    ev = {"form": form, "version": version(), "model": _model(), "mark": mark, "marks": marks_text, "rupees": round(float(rupees), 2), "run": os.environ.get("GITHUB_RUN_ID", ""),
          "m1_proven_on": list(M1_PROVEN_ON), "m1_range_only": [k for k in list(GATES) + ["fade"] if k not in M1_PROVEN_ON], "picking": "pass" if picking == "pass" else "fail"}
    if why: ev["why"] = str(why)[:160]
    ev.update(extra)
    row = {"ts": iso(), "episode_id": f"JUDGE-{form}", "stage": STAGE, "feature": FEATURE, "status": status, "evidence": json.dumps(ev, sort_keys=True), "promise": ""}
    store().append("Feature_Ledger", [row]); return row

def _ours(st):
    """OUR films, found by the run from the Specials tab: every SHORT's row (kind 'short', as shorts2._rows tells a Short's row from a special, a cast intro or a
    compilation) made 1 to 17 Dec 2026 that has a master file ('drive:<id>'). Returns [(row id, drive id, yt_id, script)]."""
    out = []
    for r in st.rows("Specials"):
        made, f = str(r.get("made") or "")[:10], str(r.get("file") or "")
        if r.get("kind") == "short" and FLOOR_FROM <= made <= FLOOR_TO and f.startswith("drive:") and len(f) > 6: out.append((str(r.get("id")), f[6:], str(r.get("yt_id") or ""), str(r.get("script") or "")))
    return out

def road_record(runs, ids):
    """The address road's bias, as a RECORD and never a mark (the plan, OURS): for each PUBLIC film of ours its two scores by file beside its two by address."""
    sc = lambda a: "void" if a is None else a["score"]
    return [f"film judge: record {s}: by file {sc(runs[0]['ours'][s])}, {sc(runs[1]['ours'][s])}; by address {sc(runs[0]['record'][s])}, {sc(runs[1]['record'][s])} (the road's bias, never a mark)"
            for s in ids if s in runs[0]["record"]]

KEPT_WHY = 80              # of a look's "why" a kept line carries this many characters
_KEPT_YN = ("explaining", "captions_ok", "look_ok", "same_figure", "design_changes", "ends_clean")
_KEPT_OPEN = {1.0: "yes", 0.5: "partly", 0.0: "no"}

def kept(S_):
    """JOB 32 W1: what each film's two looks ANSWERED, as [(what it is, the private line)] - one line a film read (a pair's hit and flop share a line), from the
    same S_ judge_marks reads, so why a mark failed can be SEEN: a top's score, opening and every yes/no field of each pass; a pair's hit and flop with the
    score and the opening of each pass and their means (a mean only when both passes were read); a film of ours and a plant with the measured fade and
    captions_ok / ends_clean / score of each pass; KEPT_WHY characters of each "why". A plant's line names the film of ours it was made on and says whether it
    was COUNTED in M3 (JOB 33 Y4: base_clean, the rule judge_marks counts by) or left out.
    For the private run log ALONE (a line names films and holds answers): the run gives each a public= line that says only what kind of film it was."""
    yn = lambda v: "yes" if v is True else "no" if v is False else "-"          # "-" = no answer (none, or a word the form does not know)
    fade = lambda m: "fade " + {True: "yes", False: "no"}.get(m.get("fade"), "not read")
    why = lambda ls: " | ".join("void" if a is None else " ".join(scrub(str(a.get("why") or "")).split())[:KEPT_WHY] for a in ls)
    said = lambda a, k: str(_KEPT_OPEN.get(a[k], a[k]) if k == "opening" else a[k])
    both = lambda ls, k: ", ".join("void" if a is None else said(a, k) for a in ls) + f" (mean {round(_mean([a[k] for a in ls]), 2) if all(a is not None for a in ls) else '-'})"
    passes = lambda ls, one: "; ".join(f"pass {i + 1}: " + ("void" if a is None else one(a)) for i, a in enumerate(ls))
    full = lambda a: f"score {a['score']} opening {said(a, 'opening')} " + " ".join(f"{k} {yn(a[k])}" for k in _KEPT_YN)
    three = lambda a: f"captions_ok {yn(a['captions_ok'])} ends_clean {yn(a['ends_clean'])} score {a['score']}"
    out = []
    for i, t in S_["tops"].items():
        tag = " (the changed design)" if t.get("design") else " (realistic)" if t.get("realistic") else ""
        out.append(("a top", f"film judge: kept top {i}{tag}: {passes(t['a'], full)}; why: {why(t['a'])}"))
    for n, (h, f) in enumerate(S_["pairs"]):
        lh, lf = S_["reads"].get(h) or [None, None], S_["reads"].get(f) or [None, None]
        out.append(("a pair", f"film judge: kept pair {n + 1}: hit {h} score {both(lh, 'score')} opening {both(lh, 'opening')}; flop {f} score {both(lf, 'score')} "
                              f"opening {both(lf, 'opening')}; why hit: {why(lh)}; why flop: {why(lf)}"))
    for sid, o in S_["ours"].items(): out.append(("one of our films", f"film judge: kept ours {sid}: {fade(o['m'])}; {passes(o['a'], three)}; why: {why(o['a'])}"))
    for n, (k, m, ls, b) in enumerate(S_["planted"]):
        word = "counted" if b in S_["ours"] and base_clean(k, S_["ours"][b]) else "left out: base not clean"
        out.append(("a plant", f"film judge: kept plant {n} ({k} on {b}): {word}; {fade(m)}; {passes(ls, three)}; why: {why(ls)}"))
    return out

def _stop(form, why, rupees=0.0, mark=None, marks=None, **extra):
    log(f"film judge: stopped - {why}", "WARN"); return write_row(form, "fail", mark, marks or {}, rupees, why, **extra)

def _tell(row, looked=0):
    """His one line: 'was checked' only when the run looked at a film (looked = its calls); a stop before any look says 'was not checked' and why. Keyed by
    the run (GITHUB_RUN_ID, else the row's time), so a second run's line is its own row, never swallowed by an earlier one still open."""
    ev = json.loads(row["evidence"])
    text = (f"The film judge was checked: it passed ({ev['mark']} is its mark)." if row["status"] == "pass"
            else f"The film judge was checked and did not pass: {ev.get('why') or ev.get('marks')}. Nothing new is made or posted until it does." if looked
            else f"The film judge was not checked: {ev.get('why')}. Nothing new is made or posted until it is.")
    try:
        from whatifs import notify; notify.send("advisor", text + f" Cost Rs {ev['rupees']:.0f}.", episode=row["episode_id"], dedupe_key=f"advisor|{row['episode_id']}|{ev.get('run') or row['ts']}")
    except Exception as e: log(f"film judge: the owner's line was not sent: {scrub(str(e))[:120]}", "WARN", public="film judge: the owner's line was not sent (the reason is in the run log)")

def run_bound():
    """The run's bound: CALIB_MOST_INR, or less when the month's growth allowance (GROWTH_ALLOWANCE_INR, the door's own line) has less left (Rs 1 kept
    aside). The door is asked for this, and every money stop of the run holds to it: the run fits what is left and never needs a bigger allowance
    (18 Dec: Rs 181 of Rs 700 used refused a Rs 600 ask). Never more than CALIB_MOST_INR; never below 0."""
    from whatifs import governor as G
    left = S("GROWTH_ALLOWANCE_INR", float) - G.month_spend_of(G._prefixes("GROWTH_ITEMS")) - 1.0
    return max(0.0, min(CALIB_MOST_INR, float(int(left))))

def calibrate(form="D", now=None, work=None):
    """THE RUN. Stops before any paid call when: a top has no recorded numbers (M1), fewer than MIN_OURS of our films have a master, or the money door says no
    (and in the paid part, before its first call: a master found and not read, a copy that cannot be measured; at once when UNREAD_STOP looks in a row cannot be
    read). Looks twice at every film (two whole passes);
    before every call, the money so far + the most one more call can cost is held to the run's bound (run_bound: CALIB_MOST_INR or what the growth
    allowance has left); after LOOKS_BEFORE_PRICE calls, the measured price x the calls left is held to it too. Writes ONE row; returns it."""
    from whatifs import governor as G
    st = store(); js = load_set(); tops = js["tops"]
    r1 = m1(tops)
    if r1[0] < r1[1]: return _tell_ret(_stop(form, f"M1: only {r1[0]} of {r1[1]} tops have recorded numbers that pass every code gate"))
    ours = _ours(st)
    if len(ours) < MIN_OURS: return _tell_ret(_stop(form, f"fewer than {MIN_OURS} of our films have a master file ({len(ours)})"))
    most = run_bound()
    ok, why = G.extras_allowed(most, kind="extra")
    if not ok:          # the door's reason carries the month's figures: the private run log only (the repository and its logs are public)
        log(f"film judge: the money door said no: {why}", "WARN", public="film judge: the money door said no (door); the reason is in the run log")
        return _tell_ret(_stop(form, "the money door said no"))
    work = work or tempfile.mkdtemp(prefix="judge_"); os.makedirs(work, exist_ok=True)
    tally = {"spent": 0.0, "calls": 0, "most": most}
    try:
        with cost_mark(COST_MARK): return _tell_ret(_paid_run(form, js, tops, r1, ours, work, tally), tally["calls"])
    except Exception as e:
        log(f"film judge: the run broke: {type(e).__name__}: {scrub(str(e))[:200]}", "ERROR", public="film judge: the run broke (the reason is in the run log)")
        return _tell_ret(_stop(form, f"the run broke: {type(e).__name__}", tally["spent"]), tally["calls"])

def _paid_run(form, js, tops, r1, ours, work, tally):
    """The paid part of calibrate (after the three free stops and the money door). Returns THE ROW; what was spent so far stands in tally['spent'] if it breaks."""
    from whatifs import publish as P, stranger as ST
    spent, calls, dearest = 0.0, 0, 0.0
    most = tally.get("most", CALIB_MOST_INR)          # the run's bound (run_bound), asked of the door
    plan_calls, t0 = None, _started()
    first = {"address": [], "file": []}          # the first 3 looks of each road: all three void = Google refuses that road, and the run stops there
    class _Money(Exception): pass
    class _Void(Exception): pass
    class _Time(Exception): pass
    class _Unread(Exception): pass
    unread = 0          # the looks in a row whose answer could not be read (F3): only an answer that WAS read starts the count again; a look void for another reason neither counts nor starts it again
    def ask(src, secs, what):
        """One look. Before EVERY paid call (a second try too): the money so far + the most one more call can cost (_worst_inr, or the dearest call so far
        if that was more) stays within the run's bound (most), else the run stops before it. A look 'lost' (a timeout, a dropped connection) may still be billed:
        it counts _worst_inr, the safe side, before the one more try is weighed."""
        nonlocal spent, calls, dearest, unread
        for _try in (0, 1):          # one more try, and only one, of a look that failed on the way (_transport); any other void stands
            if spent + max(_worst_inr(secs), dearest) > most:
                raise _Money(f"the most one more look can cost would take the run past Rs {most:.0f} - stopped before {what}")
            if _try: _wait(RETRY_WAIT_S)          # only before the one more try; the clock below is read after the wait
            if time.time() - t0 > CLOCK_STOP_S: raise _Time(f"stopped before {what}")
            _VOID["why"] = ""; a = look(src, secs); c = _spent_inr()
            if a is None and _VOID["why"] == "lost": c = max(c, _worst_inr(secs))          # what models._gemini booked (its text in) is inside the worst case
            spent += c; calls += 1; dearest = max(dearest, c); tally["spent"] = spent; tally["calls"] = calls
            if a is not None or _VOID["why"] not in ("transport", "lost"): break
        unread = 0 if a is not None else unread + (_VOID["why"] == "unread")
        if unread >= UNREAD_STOP: raise _Unread()          # before the road's stop below: Google DID read the road - it is our reading of its answers that fails
        road = "file" if os.path.isfile(str(src)) else "address"
        if len(first[road]) < 3:
            first[road].append(a)
            if len(first[road]) == 3 and all(x is None for x in first[road]): raise _Void(road)
        if plan_calls is not None and calls >= LOOKS_BEFORE_PRICE and spent + (spent / calls) * max(0, plan_calls - calls) > most:
            raise _Money(f"the measured price of {calls} calls would take the run past Rs {most:.0f} - stopped after {what}")
        return a
    films = {}      # id -> the seconds its address read asks for, in the order looked at: the tops, the changed design, the pairs
    for t in tops: films[t["id"]] = SECONDS
    for t in js.get("design_tops", []): films[t["id"]] = LONG_SECONDS
    for p in js["pairs"]: films[p["hit"]] = films.get(p["hit"], SECONDS); films[p["flop"]] = films.get(p["flop"], SECONDS)
    mine, ms = {}, {}
    two = sorted({o[0] for o in ours if len({p[1] for p in ours if p[0] == o[0]}) > 1})          # one id naming two different Drive files: which is the master cannot be told
    if two: log(f"film judge: two masters for one id, not read: {', '.join(two)}", "WARN", public=f"film judge: {len(two)} of our films have two masters each (the ids are in the run log)")
    for sid, fid, yt, script in ours:          # the code half reads the MASTER; the model half sees its small copy (360 wide, crf 32: stranger.small_copy), well under the inline 15 MiB
        if sid in two: continue          # never read: the second file would silently replace the first
        fp, sp = os.path.join(work, f"{sid}_master.mp4"), os.path.join(work, f"{sid}.mp4")
        try: P.drive_download(fid, fp); ms[sid] = measures(fp, script); ST.small_copy(fp, sp); mine[sid] = (sp, script, yt)      # a master that cannot be fetched, read or copied is not read
        except Exception as e: log(f"film judge: master of {sid} not fetched or not readable: {scrub(str(e))[:120]}", "WARN", public="film judge: a master was not fetched or not readable (the reason is in the run log)")
    ids = sorted(mine); seen = dict(ours_found=len({o[0] for o in ours}), ours_read=len(mine))      # found = distinct films (a row twice is one film)
    log(f"film judge: our films read: {', '.join(ids)}; found and not read: {', '.join(sorted({o[0] for o in ours} - set(ids))) or 'none'}",
        public=f"film judge: {len(ids)} of our {seen['ours_found']} films were read (their ids are in the run log)")
    if two: return _stop(form, "two masters for one id", **seen)          # found and not read (R4): never a pass without it
    if len(mine) < MIN_OURS: return _stop(form, f"fewer than {MIN_OURS} of our masters could be fetched and read ({len(mine)})", **seen)
    if len(mine) < seen["ours_found"]: return _stop(form, "unread masters", **seen)          # the one film not read may be the one ranked above a top: never a pass without it
    plants, based = [], []          # based = the film of ours each plant was made on: its own two looks say whether the plant counts (Y4), and the kept lines name it
    for i in range(min(PLANTED, 3 * len(ids))):          # each film gets each kind (film i // 3, kind i % 3), made on its small copy; no clean copy is bought: the clean half is the tops' own looks
        k = PLANT_KINDS[i % 3]; base = ids[(i // 3) % len(ids)]; pth = os.path.join(work, f"plant{i}_{k}.mp4"); plants.append((k, plant(mine[base][0], k, pth), pth)); based.append(base)
    pm = [measures(pth) for _k, _s, pth in plants]          # every copy measured BEFORE the first paid look: one that cannot be read breaks the run at Rs 0
    n_films = len(films) + len(mine) + len(plants) + sum(1 for v in mine.values() if v[2])
    plan_calls = 2 * n_films
    try:
        runs = []
        for run in (0, 1):
            P_ = f"pass {run + 1}, "          # the whole first pass (theirs, ours, the plants, the record) before any of the second
            R = {"addr": {i: ask(address(i), films[i], P_ + "the tops and pairs") for i in films}, "ours": {s: ask(mine[s][0], ms[s]["length_s"], P_ + "our films") for s in ids},
                 "planted": [ask(p[2], pm[i]["length_s"], P_ + "the plants") for i, p in enumerate(plants)],
                 "record": {s: ask(address(mine[s][2]), SECONDS, P_ + "the record") for s in ids if mine[s][2]}}
            runs.append(R)
    except _Money as why:
        return _stop(form, f"money: {why} ({calls} looks made, {max(0, plan_calls - calls)} not made)", spent, **seen)
    except _Time as why:
        return _stop(form, f"time: the job's {CLOCK_STOP_S // 60} minutes are up - {why} ({calls} looks made, {max(0, plan_calls - calls)} not made)", spent, **seen)
    except _Unread:          # F3: nothing more is paid; what the answers held is in the private run log (F2: _shape)
        return _stop(form, f"the answers cannot be read ({UNREAD_STOP} in a row)", spent, **seen)
    except _Void as v:
        return _stop(form, f"void: the first 3 looks by {v} were void - Google did not read that road ({calls} looks made)", spent, **seen)
    for line in road_record(runs, ids): log(line, public="film judge: a public film of ours was read by both roads (the two scores are in the run log)")
    two = lambda i: [runs[0]["addr"][i], runs[1]["addr"][i]]
    set_ = {"tops": {t["id"]: {"a": two(t["id"]), "realistic": bool(t.get("realistic"))} for t in tops}, "pairs": [(p["hit"], p["flop"]) for p in js["pairs"]],
            "reads": {i: two(i) for i in films}, "ours": {s: {"m": ms[s], "a": [runs[0]["ours"][s], runs[1]["ours"][s]]} for s in ids},
            "planted": [(k, pm[i], [runs[0]["planted"][i], runs[1]["planted"][i]], based[i]) for i, (k, _s, _p) in enumerate(plants)],
            "clean": [two(t["id"]) for t in tops]}          # Y3: the six tops' own two address looks (Rs 0, no new look); our rejected films stay in M2, M6 and the kept lines
    for t in js.get("design_tops", []): set_["tops"][t["id"]] = {"a": two(t["id"]), "design": True}
    for what, line in kept(set_): log(line, public=f"film judge: the answers of {what} are kept (in the run log)")          # W1: BEFORE the marks; the public line holds no id and no answer
    marks = judge_marks(set_); passed, text = verdict(r1, marks)
    return write_row(form, "pass" if passed else "fail", marks["mark"], text, spent, picking=picking(marks), m5_opening_picks=f"{marks['M5_opening'][0]}/{marks['M5_opening'][1]}", **seen)

def _tell_ret(row, looked=0):
    _tell(row, looked); return row

# ---- THE LIVE JUDGE: one made Short of ours, judged before it may go public (JOB 30 E2 - stage 1's D12; called by publicdoor.sweep on every tick) ----
LIVE_LOOKS = 2             # as the proving run looks: twice at every film - and a pass needs BOTH looks
LIVE_TRIES = 3             # the paid tries a film gets while a look comes back void; after them nobody looks again (the door's judged days then end its wait: lost and owed)
LIVE_ROWS = ("explaining", "captions_ok", "look_ok", "ends_clean")      # the model rows the proving run proved: on the tops (M4) and on the planted faults (M3)
TRIED = "judge_tried"      # the door's ledger (stage public_door): one row for each paid try that ended void
LIVE_MARK = "film_judge"   # the looks' cost rows are marked and booked on the Short itself: its own bill (costguard.lines' line film_judge), never the growth allowance

def _mark(form):
    """THE MARK the live judge holds a film to: the newest row of this form's proving run (THE ROW the door reads), None when it holds no number."""
    rs = [r for r in store().rows("Feature_Ledger") if r.get("stage") == STAGE and r.get("feature") == FEATURE and str(r.get("episode_id") or "") == f"JUDGE-{form}"]
    try: return float(json.loads(str(rs[-1].get("evidence") or "{}")).get("mark")) if rs else None
    except (TypeError, ValueError): return None

def film_verdict(film_id, kind, path=None):
    """(status, evidence) for ONE made film - "pass", "fail" or "void" (not judged: nothing is recorded as a verdict, the film waits). A Short only, of a form
    whose proving run passed at the judge's CURRENT version (publicdoor.judge_ready(form)). The CODE half reads the MASTER - the file at hand, else the copy
    kept in Drive, and only the file whose hash is on the Short's record (release.master) - and a film that fails a code gate fails there, for free. The MODEL
    half looks at its small copy LIVE_LOOKS times; a pass needs every look at or above THE MARK of the proving run with every proven row a yes (LIVE_ROWS; a
    form with a figure: never 'the figure changes'); the first look that fails ends it (the next is not bought). Before the looks the month's production
    money must hold the most they can cost (_worst_inr); a look that comes back void is a try (TRIED), at most LIVE_TRIES a film. evidence carries the cut's
    digest and the judge's version: the door passes that cut alone. Never raises for a film it cannot judge: void, with why."""
    import shutil
    from whatifs import publicdoor as PD, formats as FMT
    fid, v = str(film_id or ""), version()
    def void(why, **ev):
        log(f"film judge: {fid} is not judged - {scrub(str(why))[:160]}", "WARN", fid, public=f"film judge: {fid} is not judged (the reason is in the run log)")
        return "void", dict(ev, why=scrub(str(why))[:160], version=v)
    if kind != "short": return void("the film judge is proven on Shorts only")
    row = next((r for r in store().rows("Specials") if str(r.get("id") or "") == fid and r.get("kind") == "short"), None)
    if not row: return void("no Short of this id is on record")
    form = str(row.get("format") or ""); ok, why = PD.judge_ready(form); mark = _mark(form) if ok else None
    if not ok or mark is None: return void(f"no proven judge for a Short of form {form or '?'} ({why})")
    try:
        from whatifs import release as REL
        p, digest = REL.master(row, path)
    except Exception as e: return void(f"its master could not be had: {e}")
    try: m = measures(p, str(row.get("script") or ""))
    except Exception as e: return void(f"its master could not be measured: {e}", digest=digest)
    ev = {"form": form, "digest": digest, "version": v, "mark": mark, "measures": m}
    bad = code_gates(m)
    if bad:
        log(f"film judge: {fid} fails the code gates: {', '.join(bad)}", "WARN", fid)
        return "fail", dict(ev, gates=bad, why="code gates: " + ", ".join(bad))
    tries = len(PD._rows(fid, TRIED))
    if tries >= LIVE_TRIES: return void(f"{tries} tries ended void: nobody looks again", digest=digest)
    try:
        from whatifs import governor as G
        most, room = LIVE_LOOKS * _worst_inr(m["length_s"]), G.production_room_inr()
    except Exception as e: return void(f"the money could not be read: {e}", digest=digest)
    if room < most: return void(f"the money door said no: Rs {most:.2f} for the looks, Rs {room:.0f} of production money left this month", digest=digest)
    figure = bool((FMT.SHORTS.get(form) or {}).get("figure")); looks, faults = [], []
    work = tempfile.mkdtemp(prefix="judge_live_"); small = os.path.join(work, f"{fid}.mp4")
    try:
        from whatifs import stranger as ST
        ST.small_copy(p, small)
        with cost_mark(LIVE_MARK):
            for i in range(LIVE_LOOKS):
                a = look(small, m["length_s"], episode=fid); looks.append(a)
                if a is None: break
                if a["score"] < mark: faults.append(f"look {i + 1}: its score {a['score']:g} is under the mark {mark:g}")
                faults += [f"look {i + 1}: {k} is not a yes" for k in LIVE_ROWS if a.get(k) is not True]
                if figure and a.get("same_figure") is False: faults.append(f"look {i + 1}: the figure changes between shots")
                if faults: break          # a pass needs every look: the first that fails ends it, and the next is not bought
    except Exception as e: return void(f"the looks could not be made: {type(e).__name__}: {e}", digest=digest)
    finally: shutil.rmtree(work, ignore_errors=True)
    if looks and looks[-1] is None:
        PD._put(fid, TRIED, "void", {"why": _VOID["why"], "version": v, "try": tries + 1})
        return void(f"a look was void ({_VOID['why'] or 'unread'}), try {tries + 1} of {LIVE_TRIES}", digest=digest)
    ev.update(scores=[a["score"] for a in looks], said=[str(a.get("why") or "")[:80] for a in looks])
    if faults:
        log(f"film judge: {fid} fails: {'; '.join(faults)[:200]}", "WARN", fid)
        return "fail", dict(ev, why="; ".join(faults)[:300])
    log(f"film judge: {fid} passes ({', '.join(f'{s:g}' for s in ev['scores'])} at the mark {mark:g})", "INFO", fid)
    return "pass", ev

if __name__ == "__main__":      # python -m whatifs.filmjudge calibrate D
    import signal
    from whatifs.cli import _on_stop
    from whatifs.core import flush_costs, flush_log
    signal.signal(signal.SIGTERM, _on_stop); signal.signal(signal.SIGINT, _on_stop)      # a cancel or GitHub's time limit: the spend and the log are written first, as every cli job
    code = 2
    try:
        if len(sys.argv) >= 2 and sys.argv[1] == "calibrate":
            row = calibrate(sys.argv[2] if len(sys.argv) > 2 else "D"); code = 0 if row["status"] == "pass" else 1
            log(f"film judge: the row's evidence: {row['evidence']}", public="film judge: the row is in the ledger (its evidence is in the run log)")      # R5: the Actions log is public
            print(row["status"], json.loads(row["evidence"]).get("run", ""))
        else: print("usage: python -m whatifs.filmjudge calibrate [form]")
    finally: flush_costs(); flush_log()      # the cost rows (core: 6 rows or 45 s) and the run log lines (40) still buffered reach Cost_Log and Run_Log
    sys.exit(code)
