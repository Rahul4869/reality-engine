"""The film judge: the code half and the model half of one judge of a finished Short, and the run that proves it on named top Shorts. See docs/CURRENT/SYSTEM.md."""
# JOB 28 (STAGE 1, DUET/STAGE1/PLAN.md): nothing goes public under a judge that has not been PROVEN on known top Shorts. This module holds
#  - THE CODE HALF  (measures, code_gates): numbers read from the FILE (and its script) and held to the table of gates below - never fitted;
#  - THE MODEL HALF (look): one question, asked of a file (ours) or of a public address (theirs) at LOW resolution, answer capped at 9,000 tokens (thinking included);
#  - THE PLANTS     (plant): faults made on copies of OUR films by code, to see whether the judge finds them;
#  - THE RUN        (calibrate): reads the set (data/judge_set.json), asks the money door once, looks twice at every film, scores the marks M1 to M8
#    typed below BEFORE anything runs, and writes ONE row on Feature_Ledger that job 29's door reads. A threshold is an OUTPUT (the MARK), never a test.
# Theirs go by public address only (nothing of theirs is downloaded, framed or stored but a number and a 120-character reason). Ours are files.
# JOB 31: of an answer that cannot be READ, its shape (type, keys, 12 characters a value: _shape) stays in the private run log, so the cause is seen.
# JOB 32: what each look ANSWERED (the form's own fields and 80 characters of its reason: kept) is written to the private run log after the two passes and before
# the marks, and a void look names its film and its road there (_whose) - so why a mark failed is seen. The public log still names no film and holds no answer.
# JOB 33 (the help desk's ruling on that job's design note): THE DOOR - the row's status - was M1, M2, M3, M4, M6 and M7 (the tops above the KNOWN FLOPS, 42 of 48).
# M5 (a channel's hit above the SAME channel's flop) is printed as before and carried on the row under its own key "picking"; the status never reads it. M3's clean
# half is the tops' own two address looks (no new look), and a plant counts only on a base clean on the field that flags it (base_clean; under MIN_PLANTS counted fails).
# JOB 35 (help desk 3's ruling after proving run 3): P1 - M7 left the door and sits with M5 under picking. P4 - the fade is read to the film's LAST frame and the
# code's flag alone counts for a fade (no look is bought for a fade plant). P5 - the text and the fade plants are made on OUR OWN banked clips (data/judge_bases,
# each checked against its typed sha256: bases); a film of ours is looked at by FILE only - never by its address.
# P3 - captions_ok asks whether the words are RIGHT and easy to read on a phone (large captions across the middle are normal; no words = yes); the text plant is a
# garbled, misspelled caption; a yes/no field counts only when both looks agree (settled), a disagreement on a field that counts gets ONE third look and the
# majority counts; the third looks are priced inside the bound; for OUR film at publish time an unresolved disagreement is a HOLD (publish_rows).
# P2 - THE PAIRWISE DOOR: a second look (pair_look) shows TWO films in one request and asks a stranger's one choice. M6 is now each rejected film of ours (its
# file) beside the tops (their addresses), each pair in both orders - the pro chosen in 9 of 10 comparisons AND the two orders agreeing in 9 of 10 pairs; M8 is
# position, hit beside flop in both orders - the film shown first chosen inside position_band(n). The door is M1, M2, M3, M4, M6, M8; the old score mark is a
# printed number. The set is SIZED before the first look from run 3's measured price (size_set); ONE pair look is bought first (a file beside an address in one
# request is not on Google's page: void, and the run stops at one look), the others after every single look, so the run's two money stops read them last. THE PUBLISH GATE's rule is publish_choice (a new film beside 5 tops, both orders: chosen in 3 of 10) - kept here as a
# record on each rejected film; film_verdict (job 29's branch) is where it is asked of a new film.
# JUDGE FIX (19 Dec, after calibrate run 50481554834 failed M6 and M4): a film he rejected won 3 of 4 pair looks when shown FIRST and none when the pro was
# first. A pair is now ONE decision over both orders (pair_word): ours wins it only when chosen in BOTH; a split counts for the pro. M6 = no pair to ours
# and the pairs decided for the pro at least 9 in 10 (the orders' agreement is printed, no part of the door); the publish gate = the new film wins both
# orders beside at least 1 of 5 tops (publish_choice). The design question asks whether a thing seen in more than one shot is redrawn between shots.
# M4 FIX (19 Dec, NOTES/HELP_DESK/JUDGE_M4_FIX_19DEC.md option D, after run 50512367308 passed every mark but M4's design part, 0/1): the design question is now ALSO
# a look of its own (design_look, DESIGN_QUESTION: one field and its reason) with its own version (design_version), its own ledger row (DESIGN_FEATURE) and its own
# run (calibrate_design). NOTHING version() hashes was touched, so the door's version - and every mark run 50512367308 bought - stands; the door is that run's row
# AND a passing design row (design_ready). The same look is a publish row for OUR films (publish_rows(design=...)), outside PUBLISH_ROWS, which version() hashes.
from __future__ import annotations
import hashlib, json, os, re, statistics, subprocess, sys, tempfile, time
from whatifs.core import S, log, iso, store, FAKE, scrub, cost_mark
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

# ---- THE CODE GATES: the table of the design's section 5.1, exactly (a gate is never wider than this) ---------------------------------------------
GATES = {"length_s": (45.0, 75.0), "median_shot_s": (1.3, 1.9), "longest_shot_s": (None, 6.7), "third_rate_per_10s": (3.5, None),
         "first_change_s": (None, 2.8), "last_shot_s": (None, 4.1), "frame0_light": (75.0, None), "words_per_s": (2.6, 3.2)}      # no fade: GATES["fade"] is False
NO_FADE = True
SCENE_T = 0.30             # ffmpeg's scene score above which two frames are two shots
FADE_TAIL_S = 1.5          # JOB 35 P4: every frame of the film's last seconds is read for the fade, so "last" is the true last frame
FADE_USUAL_MIN = 40.0      # a film whose usual brightness is under this is not read for a fade (None), never "no fade"
M1_PROVEN_ON = ("length_s", "median_shot_s", "longest_shot_s", "first_change_s")      # the gates the design gives EACH top's own value for (5.1); the rest are a range only
# ---- THE BAR: typed before anything runs, never fitted. (passes, of) per mark; M4 and M5 and M6 carry their own counts --------------------------------
BAR = {"M1": (6, 6), "M2": "every rejected film of ours fails at least one code gate", "M3_planted": (9, 10), "M3_clean": (9, 10),
       "M4_tops": (6, 6), "M4_figure": (4, 4), "M4_design": (1, 1), "M5": (7, 8),
       "M6_pro": (9, 10), "M6_ours": 0,      # JUDGE FIX (19 Dec, typed before any paid look of the rule): THE PAIRWISE MARK - each rejected film of ours beside a pro Short, both orders, ONE decision a pair (pair_word): NO pair to ours (the gate passes a film on one pair) AND the pairs decided for the pro at least 9 in 10 of the pairs asked
       "M8": "the first-shown film chosen inside position_band(n)",      # JOB 35 P2: pro beside pro, both orders - a judge that reads position, not films, fails the door
       "M7": (7, 8)}      # M7 (JOB 33 Y1): the tops above the KNOWN FLOPS, as a share - the rate of M5's 7 of 8, typed on 19 Dec before any kept line was read; never fitted. JOB 35 P1: picking's, with M5 - never the door's
MIN_OURS = 3               # fewer rejected films of ours with a master file = the run stops before any paid call
MIN_VERSUS = 24            # JOB 35 P2: M6 needs at least this many comparisons (4 tops beside each of 3 films of ours, both orders): JUDGE FIX: 12 pairs, none to ours, 11 decided for the pro
MIN_POSITION = 8           # ... and M8 at least this many pro-beside-pro looks READ (4 pro pairs, both orders): 2 to 6 first-shown wins of 8
POSITION_WITHIN = (9, 10)  # the band a judge with NO position bias falls inside at least 9 in 10 times (binomial, p = 0.5): position_band(n)
VERSUS_LEAST, POSITION_LEAST = 4, 4      # the least set: this many tops beside each film of ours, this many pro pairs (size_set); under it the run buys nothing
PUBLISH_TOPS, PUBLISH_PASS = 5, (1, 5)   # THE PUBLISH GATE's rule (JUDGE FIX, 19 Dec): a new film beside 5 named tops in both orders (10 looks exactly) passes when it wins BOTH orders beside at least 1 of the 5 (publish_choice)
LOOK_USD = 154.28 / 99.0 / 68            # proving run 3's MEASURED price of one look: Rs 154.28 over 68 looks (the desk's reading of Cost_Log), booked at Rs 99 a dollar - the set is sized from it
CALIB_MOST_INR = 600.0     # the run's bound through the money door (ruling D2)
LOOKS_BEFORE_PRICE = 3     # after this many calls the measured price x the calls left is held to the bound
CLOCK_STOP_S = 100 * 60    # no look starts this long after the job started (JUDGE_T0, calibrate.yml's first step): a look in flight (600 s at most) and the row fit in its 120 minutes
UNREAD_STOP = 3            # this many looks in a row whose answer cannot be read stop the run at once (JOB 31 F3): a fault of reading, not a verdict
RETRY_WAIT_S = 45          # the one more try of a look that failed on the way waits this long first: a per-minute 429 is not over at once
PLANT_KINDS = ("text", "slate", "fade")
PLANT_TEXT = ("TEH WRNOG", "WODRS HREE")      # JOB 35 P3: the text plant's two rows - real words with their letters out of order (letters only: nothing the filter must escape), never a clean caption
# JOB 35 P3: the yes/no fields that COUNT for each kind of film - a third look is bought only where the two looks differ on one of them (third_due), and the marks read them through settled()
THIRD_FIELDS = {"top": ("explaining", "captions_ok", "look_ok", "ends_clean"), "figure": ("same_figure",), "design": ("design_changes",), "ours": ("ends_clean",),
                "base": ("captions_ok",), "text": ("captions_ok",), "slate": ("ends_clean",)}
PUBLISH_ROWS = ("explaining", "captions_ok", "look_ok", "ends_clean")      # the rows OUR film must have a settled yes on at publish time (publish_rows)
MIN_PLANTS = 3             # fewer plants COUNTED (each on a base clean on the field that flags it: base_clean) = M3 fails "too few clean bases" (JOB 33 Y4): never a pass on no evidence
PLANTED = 10               # the most plants (finding 6: distinct observations only). JOB 35 P5: each banked clip of ours gets the text and the fade once, each film of ours the slate once
MIN_BASES = 3              # fewer banked clips of ours (BASES_DIR, each the file its typed sha256 names) = the run stops before any paid call
LOOK_ROLE = "gem_pro"      # the strongest model that takes a video; the role, never a model name
ANSWER_TOK, THINK_TOK = 1000, 8000          # 9,000 output tokens in all, carried by the request (the house's room for a Pro look: stranger.THINK; 2,000 was cut, paid and void)
SECONDS = 75               # the first seconds an address read asks for: the tops and the pairs are 45-75 s films
LONG_SECONDS = 180         # ... and for the changed-design top (design_tops), the one film that runs longer
SET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "judge_set.json")
BASES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "judge_bases")          # JOB 35 P5: OUR OWN banked form-D sample clips (AI-made, no captions) and SHA256SUMS
FEATURE, STAGE = "judge_calibrated", "public_door"      # THE ROW both sides agree on (Feature_Ledger)
COST_MARK = "advisor:film_judge"      # every cost row of the run starts with a GROWTH_ITEMS prefix: the door let the run through the growth allowance, its spend is counted there
FLOOR_FROM, FLOOR_TO = "2026-12-01", "2026-12-17"      # OUR films: every Specials row made in these days that has a master file

QUESTION = ('You are a stranger watching ONE vertical Short on a phone. Answer ONLY with this JSON: {"opening_act": "yes|partly|no (in the first 3 seconds does something happen that makes you want the next second)", '
            '"same_figure": "yes|no|none (is ONE main figure drawn the same way in every shot; none = no figure)", "explaining": "yes|no (do the pictures explain what is said, at least one shot in four)", '
            '"captions_ok": "yes|no (are the words on screen right and easy to read on a phone: no word misspelled, garbled or hard to read; large captions across the middle of the picture are normal; yes when there are no words)", "look_ok": "yes|no (is the look clean: no melted faces or hands, no garbled text)", '
            '"ends_clean": "yes|no (does it end on its story, not on a fade or a closing slate)", "design_changes": "yes|no (does any thing seen in more than one shot - a vehicle, a machine, an animal, a person - look different from one shot to the next: its shape, colours or parts changed, as if made again for each shot; yes too when the art style changes)", '
            '"score": <0 to 10: would you watch to the end and again>, "why": "<one short sentence>"}')
SYSTEM = "You judge finished Shorts for a viewer. Reply with the JSON only."
# JOB 35 P2: THE PAIR LOOK - two films in one request, one answer; the question of a stranger choosing which Short to watch to the end
PAIR_QUESTION = ('You are a stranger on a phone with time for ONE of these two vertical Shorts. Watch both in full: the FIRST film, then the SECOND film. Which one would you '
                 'rather watch to the end? Answer ONLY with this JSON: {"better": "first|second", "why": "<one short sentence>"}')
# ---- THE DESIGN LOOK (M4 FIX): none of these is hashed by version() - the door's version must not move - they have their own, design_version() ----------------------
DESIGN_QUESTION = ('You are a stranger watching ONE vertical Short on a phone. Think of every thing that is seen in more than one shot - a vehicle, a machine, an animal, a person, a building. '
                   'Is any such thing drawn differently from one shot to the next: its shape, size, colours or parts changed, as if it were made again for each shot? '
                   'A new camera angle, distance, light or movement of the SAME thing is not a change; one art style all the way through is not a change; an art style that changes between shots IS one. '
                   'If no thing is seen in more than one shot, the answer is no. Answer ONLY with this JSON: {"design_changes": "yes|no", "why": "<one short sentence naming the thing and what changed>"}')
DESIGN_FEATURE = "judge_design_calibrated"      # THE DESIGN ROW: Feature_Ledger, stage public_door, episode_id JUDGE-<form>-design - a feature of its own, so the door row's own reader never takes it for the door's
DESIGN_BAR = {"design_top": (1, 1), "plants": (2, 3), "clean_yes": 0, "clean_no": (6, 6)}      # TYPED BEFORE ANY LOOK (the PR body of the M4 fix): the changed-design top settled "yes", at least 2 of 3 design plants settled "yes", 0 of 6 clean tops settled "yes" - and a void look counts against: a clean top counts only as a settled "no"
DESIGN_CLEAN = ("9_WNQtFkz3U", "T2IXHs8UKd0", "hzKoTQZznos", "yFdXrZv39fs", "F52q3YmVZMg", "yqHUi3iHDEA")      # THE DESIGN RUN'S SIX CLEAN TOPS (20 Dec, run 50566089622 made two of the door set's six say "yes" - jXH8kEj7Lks and GNI6NRZRIes mix media on purpose; 0hZsdQiiGtc morphs its animal on purpose): each frame-checked by eye before it was typed here (NOTES/HELP_DESK/JUDGE_M4_RUN2_20DEC.md, section 3) - every frame one look, no medium change. Kept OUT of data/judge_set.json (the door's version() hashes that file and must not move); only design_version() hashes this list. The question, the plants and DESIGN_BAR are as typed.
DESIGN_MOST_INR = 125.0      # the design run's own bound through the money door (the set is priced at most Rs 82.44; 20 Dec: was Rs 100 - one look of Rs 11.45, its whole thinking budget, ended run 50555291740 after 6 looks - then 175; at 125 the room as it stands covers it: run 50555291740's pattern projects to Rs 115.6 and run 50566089622's worst to Rs 110.8, both inside; one such look among the first four, or two early, still stop it): never the whole door's CALIB_MOST_INR
# the 3 design plants, each from our own banked clips (BASES_DIR): (kind, clip, clip). 'splice' = shot 1 from the first clip, shot 2 from the second, and so on - the same thing drawn two ways; 'hue' = the first clip
# again, every second shot with its colours turned DESIGN_HUE degrees (a thing whose colours change). heygen v1 and h3turbo v1 are, to the eye, one picture: that pair shows no change and is no plant.
DESIGN_PLANTS = (("splice", "base_heygen_v1", "base_heygen_v2"), ("splice", "base_h3turbo_v1", "base_heygen_v2"), ("hue", "base_heygen_v1", "base_heygen_v1"))
DESIGN_SHOT_S, DESIGN_SHOTS, DESIGN_HUE = 1.2, 6, 150      # a plant is 6 shots of 1.2 s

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
    try: raw += open(os.path.join(BASES_DIR, "SHA256SUMS"), "rb").read()          # JOB 35 P5: the banked clips the plants are made on
    except OSError: pass
    body = json.dumps([GATES, NO_FADE, SCENE_T, BAR, QUESTION, SYSTEM, LOOK_ROLE, _model(), ANSWER_TOK, THINK_TOK, PLANT_KINDS, PLANTED, MIN_OURS, MIN_PLANTS, FADE_TAIL_S, FADE_USUAL_MIN, MIN_BASES,
                       PLANT_TEXT, THIRD_FIELDS, PUBLISH_ROWS, PAIR_QUESTION, MIN_VERSUS, MIN_POSITION, POSITION_WITHIN, VERSUS_LEAST, POSITION_LEAST, PUBLISH_TOPS, PUBLISH_PASS],
                      sort_keys=True, default=str).encode()
    return hashlib.sha256(body + raw).hexdigest()[:12]

def design_version():
    """12 hex digits of everything that makes the DESIGN look this look: its question, the system line, the role and the model behind it, the caps, the bar, the plants and how
    they are made, the third-look field, and the set and the banked clips (as version() hashes them). A change of any is unproven. It is NOT version(): the door's version is untouched."""
    try: raw = open(SET_PATH, "rb").read()
    except OSError: raw = b""
    try: raw += open(os.path.join(BASES_DIR, "SHA256SUMS"), "rb").read()
    except OSError: pass
    body = json.dumps([DESIGN_QUESTION, SYSTEM, LOOK_ROLE, _model(), ANSWER_TOK, THINK_TOK, SECONDS, LONG_SECONDS, DESIGN_BAR, DESIGN_PLANTS, DESIGN_SHOT_S, DESIGN_SHOTS, DESIGN_HUE,
                       THIRD_FIELDS["design"], DESIGN_CLEAN], sort_keys=True, default=str).encode()
    return hashlib.sha256(body + raw).hexdigest()[:12]

def load_set():
    return json.load(open(SET_PATH, encoding="utf-8"))

def bases(folder=None):
    """JOB 35 P5: OUR OWN clips the text and the fade plants are made on - the banked form-D sample clips (AI-made, no captions), as [(name, path)] in name
    order: every clip SHA256SUMS names, each the very file its typed sha256 names. ValueError when the list names fewer than MIN_BASES clips, or a clip is
    missing or is not the banked one: the run then stops before any paid call - it never plants on something else."""
    folder = folder or BASES_DIR; want = {}
    try: lines = open(os.path.join(folder, "SHA256SUMS"), encoding="utf-8").read().split("\n")
    except OSError: lines = []
    for line in lines:
        m = re.fullmatch(r"([0-9a-f]{64})\s+\*?([A-Za-z0-9_.-]+\.mp4)", line.strip())
        if m: want[m.group(2)] = m.group(1)
    if len(want) < MIN_BASES: raise ValueError(f"the list names {len(want)} clips, fewer than {MIN_BASES}")
    def same(name):
        try: return hashlib.sha256(open(os.path.join(folder, name), "rb").read()).hexdigest() == want[name]
        except OSError: return False
    bad = [n for n in sorted(want) if not same(n)]
    if bad: raise ValueError(f"{len(bad)} of {len(want)} banked clips are missing or are not the banked ones")
    return [(os.path.splitext(n)[0], os.path.join(folder, n)) for n in sorted(want)]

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

def _yavg(path, pre=(), vf=""):
    """The mean brightness (YAVG) of the frames ffmpeg reads: `vf` thins them (fps=4,), `pre` are options before the input (a seek)."""
    r = _ff(list(pre) + ["-i", str(path), "-an", "-vf", vf + "signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"])
    return [float(v) for v in re.findall(r"YAVG=([0-9.]+)", r.stderr)]

def _ends_in_fade(path, dur):
    """True when the picture's brightness runs down to the end: the LAST frame is far darker than the film's usual and it was brighter just before.
    JOB 35 P4 (proving run 3: three planted fades read 'no'): the usual is the median of four pictures a second, as before; 'last' is the TRUE last frame -
    EVERY frame of the last FADE_TAIL_S seconds is read (four a second read 'last' a quarter second before the end: 0.28 to 0.36 of usual against the 0.35 bar).
    None = NOT READ, never 'no fade': fewer than 8 values, no frame of the end, or a film whose usual is under FADE_USUAL_MIN (a dark film cannot be told from
    its own fade). code_gates fails None, M2 never counts it, and it is never a clean base for a fade plant."""
    ys = _yavg(path, vf="fps=4,")
    if len(ys) < 8: return None
    usual = statistics.median(ys)
    if usual < FADE_USUAL_MIN: return None
    tail = _yavg(path, pre=["-ss", f"{max(0.0, float(dur) - FADE_TAIL_S):.3f}"])
    if len(tail) < 2: return None
    last, before = tail[-1], max(tail[:-1])
    return last <= 0.35 * usual and before > last * 1.4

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

RECORD_ONLY = ("median_shot_s", "longest_shot_s", "third_rate_per_10s")      # list 2, row 1 (23 Dec 2026): at most 5 of the study's 33 hits pass these three - recorded, never a hold (cell FILM_PACE_HOLDS). NOT in version(): GATES is unchanged

def held_gates(m):
    """code_gates, without the three pace numbers while FILM_PACE_HOLDS is FALSE: what a film is HELD for."""
    return [k for k in code_gates(m) if k not in RECORD_ONLY or S("FILM_PACE_HOLDS", bool)]

def changes(path):
    """How much the film changes from one tenth of a second to the next: the mean of 255 levels at 36 x 64 in grey; under 1 nothing moves."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-i", str(path), "-an", "-vf", "fps=10,scale=36:64,format=gray", "-f", "rawvideo", "-"], capture_output=True, timeout=300)
    f = np.frombuffer(r.stdout, np.uint8).astype(np.int16)
    if r.returncode != 0 or f.size < 2 * 36 * 64: raise RuntimeError(f"the film's movement could not be read (ffmpeg {r.returncode})")
    f = f[:f.size // (36 * 64) * 36 * 64].reshape(-1, 36 * 64); return np.abs(np.diff(f, axis=0)).mean(axis=1)

def still_time(path, ordered=()):
    """The percent of the film in which nothing moves (changes). ordered = seconds (from, to) that do not count: there it stands on purpose."""
    import numpy as np
    d = changes(path); d = np.array([x for i, x in enumerate(d, 1) if not any(a <= i / 10 <= b for a, b in ordered)] or [255.0]); return round(100.0 * float((d < 1.0).mean()), 1)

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
    is <id>.mp4; a plant: its number and kind) or 'address <the video id>'; a pair look (JOB 35 P2): the first 'beside' the second. Never for public=: the
    Actions log names no film."""
    if isinstance(src, tuple): return " beside ".join(_whose(x) for x in src)
    if os.path.isfile(str(src)): return f"file {os.path.splitext(os.path.basename(str(src)))[0]}"
    return f"address {str(src).split('v=')[-1][:40]}"

def _asked(src, question, road, fake, clean, episode=None):
    """ONE call of the model half and the one reading of its answer - a look (src = one film) and a pair look (src = (first, second)) alike. Straight through
    models._gemini, so a failure's own text stays in the private run log. road() = the call's own parts (built after the size check); fake() = the offline
    answer; clean = the reading. None = void (no call, a call that failed, an answer that cannot be read - its shape then stays in the private run log);
    _VOID["why"] says why. episode: the film the call's cost row is booked on (the live judge names its Short; the proving run names none)."""
    from whatifs import models as M
    from whatifs.governor import monthly_cap_reached, NoRoom
    M.forget_call(); _VOID["why"] = ""          # a look that makes no call reads Rs 0, never the call before it (models.last_call)
    def void(code, why, shape=""):          # the film, its road (W2) and the shape (F2) go into the PRIVATE line only: the public one carries the short code and nothing more
        _VOID["why"] = code
        log(f"film judge: a look was void ({code}) by {_whose(src)}: {scrub(str(why))[:200]}" + (f"; its shape: {shape[:SHAPE_MOST]}" if shape else ""), "WARN",
            public=f"film judge: a look failed - void ({code}); the reason is in the run log"); return None
    def read(raw):          # the one reading of an answer, offline too: what the reading refuses is void 'unread' and leaves its shape
        a = clean(raw)
        return a if a is not None else void("unread", "the answer cannot be read", _shape(raw))
    if FAKE: return read(fake())
    if monthly_cap_reached(maintenance=False): return void("cap", "the month's AI cap is reached")
    all_ = src if isinstance(src, tuple) else (src,); files = [str(x) for x in all_ if os.path.isfile(str(x))]
    if files and sum(os.path.getsize(x) for x in files) + len(SYSTEM) + len(question) > M.INLINE_MAX * 3 // 4: return void("large", f"{' and '.join(os.path.basename(x) for x in files)} is too large to send inline")
    try: raw = M.parse_json(M._gemini(LOOK_ROLE, SYSTEM, question, ANSWER_TOK, 0.2, False, True, think=THINK_TOK, **(dict(road(), episode=str(episode)) if episode else road())))
    except NoRoom as e: return void("cap", e)
    except Exception as e: return void(_transport(e) or ("denied" if _denied(e, len(files) < len(all_)) else "error"), e)
    if str(M.last_call().get("role") or "") != LOOK_ROLE:      # models._gemini falls to the cheap model when the strong one is missing: a cheap model never makes this call
        return void("weak", f"answered by '{M.last_call().get('role')}', not by '{LOOK_ROLE}' - never counted")
    return read(raw)

def _inline(path):
    from whatifs import models as M
    return {"inlineData": {"mimeType": "video/mp4", "data": M._b64(str(path))}}

def look(src, seconds=SECONDS, episode=None):
    """The model half on one film: a FILE of ours (sent INLINE at LOW resolution, as models.ask_video sends one) or the public ADDRESS of theirs (the video part at
    LOW resolution, as models.ask_sheet does). ONE question text for both. None = void (_asked)."""
    f = os.path.isfile(str(src))
    return _asked(src, QUESTION, lambda: {"parts": [_inline(src), {"text": QUESTION}], "video": (None, 0, "low")} if f else {"video": (str(src), int(seconds), "low")},
                  lambda: _fake_answer(src), _clean, episode)

def _pair_clean(a):
    """Of a pair look's answer keep ONE word - 'first' or 'second', read by its first word as a look's fields are - and 120 characters of its reason. None when
    it names neither (the form's own list written back, a third word, nothing): never a choice."""
    if isinstance(a, list) and len(a) == 1: a = a[0]
    if not isinstance(a, dict): return None
    w = _word(a.get("better"))
    return {"better": w, "why": scrub(str(a.get("why") or ""))[:120]} if w in ("first", "second") else None

def pair_look(first, second, episode=None):
    """JOB 35 P2: THE PAIR LOOK - TWO films in ONE request, each named FIRST or SECOND and shown in full at LOW resolution: a file of ours inline, a film of
    theirs by its public address (its first SECONDS seconds - the tops and the pairs are 45-75 s films). One question (PAIR_QUESTION), one answer:
    {"better": "first" | "second", "why"}. Google's own page: the 2.5 models and later take up to 10 videos a request (PLATFORM_FACTS). None = void (_asked)."""
    part = lambda x: _inline(x) if os.path.isfile(str(x)) else {"fileData": {"fileUri": str(x)}, "videoMetadata": {"startOffset": "0s", "endOffset": f"{SECONDS}s"}}
    return _asked((first, second), PAIR_QUESTION, lambda: {"parts": [{"text": "FIRST film:"}, part(first), {"text": "SECOND film:"}, part(second), {"text": PAIR_QUESTION}], "video": (None, 0, "low")},
                  lambda: _fake_pair(first, second), _pair_clean, episode)

def _design_clean(a):
    """Of the design look's answer keep ONE yes/no word (read by its first word, _word) and 120 characters of its reason. None when it says neither (the form's own
    choices written back, 'maybe', a field missing): never a count."""
    if isinstance(a, list) and len(a) == 1: a = a[0]
    if not isinstance(a, dict): return None
    v = _YES.get(_word(a.get("design_changes")))
    return None if v is None else {"design_changes": v, "why": scrub(str(a.get("why") or ""))[:120]}

def design_look(src, seconds=SECONDS, episode=None):
    """THE DESIGN LOOK (M4 FIX): ONE question (DESIGN_QUESTION) of one film - a FILE of ours (inline, LOW) or the public ADDRESS of theirs (its first `seconds` seconds, LOW), exactly the
    roads look() takes, the same caps and the same strong role. {"design_changes": bool, "why"} or None = void (_asked). episode: the film the call's cost row is booked on (the
    live judge names the Short; the proving run names none)."""
    f = os.path.isfile(str(src)); ep = {"episode": str(episode)} if episode else {}
    return _asked(src, DESIGN_QUESTION, lambda: dict({"parts": [_inline(src), {"text": DESIGN_QUESTION}], "video": (None, 0, "low")} if f else {"video": (str(src), int(seconds), "low")}, **ep),
                  lambda: _fake_design(src), _design_clean)

def _fake_design(src):
    """Offline only: a steady 'no' - no real service is asked (a test that wants a 'yes' stubs the look)."""
    return {"design_changes": "no", "why": "offline stand-in"}

def _fake_pair(first, second):
    """Offline only: a steady choice that reads no position - a film of theirs over a file of ours, else by the name alone; the same film in both orders.
    JOB 36 item 3 (b): the live judge's own copy of a made Short (a file in its work folder, LIVE_WORK) is chosen instead - offline a made Short passes its
    gate, as its looks say yes on every row (_fake_answer)."""
    live = lambda x: os.path.basename(os.path.dirname(str(x))).startswith(LIVE_WORK)
    rank = lambda x: (not live(x), os.path.isfile(str(x)), hashlib.sha256(str(x).encode()).hexdigest())
    return {"better": "first" if rank(first) < rank(second) else "second", "why": "offline stand-in"}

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

def _look_inr():
    """What ONE look is priced at when the set is sized: proving run 3's measured price (LOOK_USD), in the day's rupees a dollar."""
    return LOOK_USD * S("USD_INR", float)

def dearest_inr():
    """The most ONE look can be booked at (a lost answer is booked so: models._gemini): two films in, its whole room out. The door before a look and the money a film keeps for its looks count it."""
    from whatifs import models as M
    pin, pout, _pro = M._gem_prices(LOOK_ROLE, _model())
    return (M._gem_in_most(SYSTEM, PAIR_QUESTION, images=[("video/mp4", "")] * 2) * float(pin) + (ANSWER_TOK + THINK_TOK) * float(pout)) / 1e6 * S("USD_INR", float)

def _pair_inr():
    """What ONE pair look is priced at: ESTIMATED (none is measured yet) - one look, and one more film of video in: SECONDS seconds at LOW at the price the call
    is booked at. The first paid run measures it."""
    from whatifs import models as M
    try: pin = M._gem_prices(LOOK_ROLE, M.model(LOOK_ROLE))[0]
    except Exception: pin = S("PRICE_GEM_PRO_IN", float)
    return _look_inr() + SECONDS * S("STRANGER_VIDEO_TOK_S", float) * float(pin) / 1e6 * S("USD_INR", float)

def size_set(room, look, pair, ours, tops, design, clips, plants, pairs, pair_films, spare=0.0):
    """JOB 35 P2: THE SET'S SIZE, from the room (the run's bound, read at its start) and the price of a look and of a pair look. The LEAST set: VERSUS_LEAST tops
    beside each film of ours and POSITION_LEAST pro pairs, with every single look the door needs (the tops, the changed design, our films, our clips and the
    plants, twice) and one third look for every film a field counts for. As the room allows, in this order: the pro pairs up to all of them, the tops up to
    all of them, then picking's own looks at the pairs' films (M5 and M7: never the door). Never more than fits; None when the least set does not fit.
    spare = what the LAST look could cost beyond its price: the run's first money stop keeps the worst case of one more look in hand before every look, so a
    set fits only when its priced total and that much are inside the room - else a run at exactly its price would be stopped before its last look, all paid."""
    def priced(t, q, picking):
        singles, thirds, pl = 2 * (tops + design + ours + clips + plants + (pair_films if picking else 0)), tops + design + ours + clips + plants, 2 * ours * t + 2 * q
        return {"tops": t, "pairs": q, "picking": picking, "singles": singles, "thirds": thirds, "pair_looks": pl, "priced": (singles + thirds) * look + pl * pair}
    if tops < VERSUS_LEAST or pairs < POSITION_LEAST: return None
    best = priced(VERSUS_LEAST, POSITION_LEAST, False)
    if best["priced"] + spare > room: return None
    for step in [(VERSUS_LEAST, q, False) for q in range(POSITION_LEAST + 1, pairs + 1)] + [(t, pairs, False) for t in range(VERSUS_LEAST + 1, tops + 1)] + [(tops, pairs, True)]:
        nxt = priced(*step)
        if nxt["priced"] + spare > room: break
        best = nxt
    return best

def size_design(room, look, spare, tops, design, plants):
    """M4 FIX: the DESIGN-ONLY set's price, as size_set prices the door's: every film looked at twice (the tops, the changed-design top, the plants) and one third look for each at most, at the
    price of a look. spare = what the LAST look could cost beyond its price (the money stop keeps the worst case of one more look in hand): the set fits only when its priced total and that
    much are inside the room - else None. No pair look, no clip of ours, no film of ours: nothing else is bought."""
    n = tops + design + plants; out = {"singles": 2 * n, "thirds": n, "priced": 3 * n * look}
    return out if out["priced"] + spare <= room else None

def position_band(n, within=POSITION_WITHIN):
    """JOB 35 P2: of n pro-beside-pro looks, the band (lo, hi) of FIRST-SHOWN wins a judge with no position bias - a fair coin a look - falls inside at least
    `within` of the time: the narrowest such band, symmetric about n / 2, from n alone (binomial, p = 0.5). 8 looks: 2 to 6; 16 looks: 5 to 11."""
    from math import comb
    lo = 0
    while 2 * (lo + 1) <= n and within[1] * sum(comb(n, k) for k in range(lo + 1, n - lo)) >= within[0] * 2 ** n: lo += 1
    return lo, n - lo

def _chose(a, pro_word):
    """Who a pair look of a film of ours and a pro chose: 'pro' when its word is the pro's place (pro_word), 'ours' when the other, None when void."""
    return None if a is None else "pro" if a["better"] == pro_word else "ours"

def pair_word(ours_first, pro_first):
    """JUDGE FIX (19 Dec): a pair of a film of ours and a pro, asked in both orders, is ONE decision - 'ours' only when ours was chosen in BOTH orders, 'pro'
    when both looks were read and ours was not chosen in both (a split - the film shown first chosen - is the pro's), None when a look is void."""
    if ours_first is None or pro_first is None: return None
    return "ours" if ours_first == pro_first == "ours" else "pro"

def publish_choice(chosen):
    """THE PUBLISH GATE's rule (JUDGE FIX, 19 Dec): chosen = who each pair look of a NEW film of ours beside the first PUBLISH_TOPS tops chose - 'ours' | 'pro' |
    None (void) - in pairs, top by top: [the new film shown first, the top shown first]. Each pair is ONE decision (pair_word). ('pass' | 'fail', 'k/5') on
    exactly 10 looks, all read: pass = the new film wins both orders beside at least PUBLISH_PASS[0] = 1 of the 5 tops. k = 1, written before the run: a film
    as good as a top (each look a coin) wins a pair 1 in 4 and passes 76 in 100 (at k = 2: 37 in 100 - most films as good as the tops remade); a film like our
    rejected ones (chosen in at most 1 look in 10) wins a pair 1 in 100 and passes at most 4.9 in 100. A judge that picks the film shown first passes nothing
    (the old rule, 3 of 10 looks, passed every film: 5 of 10). Else ('hold', 'n of 10 looks')."""
    read = [c for c in chosen if c in ("ours", "pro")]
    if len(chosen) != 2 * PUBLISH_TOPS or len(read) != len(chosen): return "hold", f"{len(read)} of {2 * PUBLISH_TOPS} looks"
    won = sum(pair_word(a, b) == "ours" for a, b in zip(chosen[0::2], chosen[1::2]))
    return ("pass" if won >= PUBLISH_PASS[0] else "fail"), f"{won}/{PUBLISH_PASS[1]}"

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
    """A copy of OUR film (JOB 35 P5: for the text and the fade, of one of our own banked clips) with ONE fault: 'text' = a garbled, misspelled caption (PLANT_TEXT,
    JOB 35 P3: large, over the middle, for the middle third of the film - a clean caption there is normal, WRONG words are the fault); 'slate' = a closing slate
    over the last 2.5 s; 'fade' = the picture fading to black over the last second. The copy is local, in the run's own work folder, and is never uploaded."""
    if kind not in PLANT_KINDS: raise ValueError(f"no such plant: {kind}")
    d = _duration(path); f = _font()
    if kind == "fade": vf = f"fade=t=out:st={max(0.0, d - 1.0):.2f}:d=1.0"
    elif kind == "text":          # two rows, each w/8 high and inside the picture with either font; a white box is no word ('no words' is a yes), so without a font there is no plant
        if not f: raise RuntimeError("plant text failed: no font to draw its words with")
        a, b = d / 3.0, 2.0 * d / 3.0
        vf = ",".join(f"drawtext=fontfile='{f}':text='{row}':fontcolor=white:borderw=3:bordercolor=black:fontsize=w/8:x=(w-text_w)/2:y=h/2+({i}-1)*w/7:enable='between(t,{a:.2f},{b:.2f})'"
                      for i, row in enumerate(PLANT_TEXT))
    else:
        a, b = max(0.0, d - 2.5), d
        box = f"drawbox=x=0:y=0:w=iw:h=ih:color=black@1:t=fill:enable='between(t,{a:.2f},{b:.2f})',"
        txt = (f"drawtext=fontfile='{f}':text='THANKS FOR WATCHING':fontcolor=white:fontsize=h/12:x=(w-text_w)/2:y=(h-text_h)/2:enable='between(t,{a:.2f},{b:.2f})'" if f
               else f"drawbox=x=iw/8:y=ih*0.42:w=iw*0.75:h=ih*0.16:color=white@1:t=fill:enable='between(t,{a:.2f},{b:.2f})'")
        vf = box + txt
    r = _ff(["-y", "-i", str(path), "-vf", vf, "-c:a", "copy", "-pix_fmt", "yuv420p", str(out)])
    if r.returncode != 0: raise RuntimeError(f"plant {kind} failed: {r.stderr[-200:]}")
    return str(out)

def design_plant(first, second, kind, out):
    """A DESIGN plant (M4 FIX): a copy made of our own banked clips whose shots show the SAME thing drawn differently. DESIGN_SHOTS shots of DESIGN_SHOT_S seconds, 360 wide, no sound:
    'splice' = shot k from `first` (k even) or `second` (k odd), each a little later in its clip than the one before; 'hue' = every odd shot of `first` with its colours turned DESIGN_HUE
    degrees (`second` is not read). The copy is local, in the run's own work folder, and is never uploaded."""
    if kind not in ("splice", "hue"): raise ValueError(f"no such design plant: {kind}")
    srcs = [str(first), str(second if kind == "splice" else first)]; room = [max(0.0, _duration(s) - DESIGN_SHOT_S) for s in srcs]
    shots = [f"[{k % 2}:v]trim=start={min((k // 2) * 0.9, room[k % 2]):.2f}:duration={DESIGN_SHOT_S},setpts=PTS-STARTPTS,scale=360:-2,setsar=1,fps=24"
             + (f",hue=h={DESIGN_HUE}" if kind == "hue" and k % 2 else "") + f"[s{k}]" for k in range(DESIGN_SHOTS)]
    graph = ";".join(shots) + ";" + "".join(f"[s{k}]" for k in range(DESIGN_SHOTS)) + f"concat=n={DESIGN_SHOTS}:v=1:a=0[v]"
    r = _ff(["-y", "-i", srcs[0], "-i", srcs[1], "-filter_complex", graph, "-map", "[v]", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "32", "-pix_fmt", "yuv420p", str(out)])
    if r.returncode != 0: raise RuntimeError(f"design plant {kind} failed: {r.stderr[-200:]}")
    return str(out)

def planted_flag(kind, m, a):
    """Was a planted fault FLAGGED: a text or a slate by the model half (captions not ok; not a clean end) - void = not flagged; a FADE by the code half ALONE
    (JOB 35 P4: its own reading of the file, to the last frame - the model is not asked to see a one-second end fade, so a fade needs no look: `a` is not read)."""
    if kind == "fade": return m.get("fade") is True
    if a is None: return False
    if kind == "text": return a.get("captions_ok") is False
    return kind == "slate" and a.get("ends_clean") is False

def settled(ls, k):
    """JOB 35 P3 (proving run 3: captions_ok flipped between the passes on 4 of 7 tops): what the yes/no field k of one film COUNTS as. ls = [look 1, look 2],
    or with the ONE third look after them. Both first looks read and of one word = that word (None when neither answered). They differ = nothing (None), until
    the third look is there: then the word two of the three say; a third look that is void or has no answer settles nothing. A look of the first two that was
    not read is no count, and no third look mends it. For OUR film at publish time None is a HOLD (publish_rows)."""
    if len(ls) < 2 or ls[0] is None or ls[1] is None: return None
    v1, v2 = ls[0].get(k), ls[1].get(k)
    if v1 == v2: return v1
    v3 = ls[2].get(k) if len(ls) > 2 and ls[2] is not None else None
    return v3 if v3 is not None and v3 in (v1, v2) else None

def third_due(ls, fields):
    """Is the ONE third look of a film due: its two looks were both read, differ on a field that counts for it (`fields`), and no third look was made yet."""
    return len(ls) == 2 and ls[0] is not None and ls[1] is not None and any(ls[0].get(k) != ls[1].get(k) for k in fields)

def third_most(js, ours, clips, plants_seen):
    """The most third looks one run can buy: one for every film a field counts for - the tops, the changed design, our films, our banked clips and the plants
    the model is asked about. Priced inside the bound from the first look on (_paid_run), so the run never goes on into a third look it cannot pay."""
    return len(js["tops"]) + len(js.get("design_tops", [])) + ours + clips + plants_seen

def publish_rows(ls, figure=False, design=None):
    """JOB 35 P3, for the publish gate of OUR film (its looks: two, or with the third): ('pass', []) when every row of PUBLISH_ROWS is a settled yes; ('fail',
    [rows]) when a row is a settled no (a form with a figure: also 'the figure changes'); else ('hold', [rows]) - a disagreement without its third look, a third
    look that resolved nothing, a look not read, a row without an answer. A hold waits (the careful side): it is never published on a coin.
    M4 FIX: design = the film's own DESIGN looks (design_look: two, or with the third) - given, the film must also have a settled 'no' on design_changes: a settled
    'yes' (a thing redrawn between shots) is a 'fail' (the film is not published), a disagreement without its third look or a look not read is a 'hold'. It is a row of its own, NOT in
    PUBLISH_ROWS (version() hashes that tuple: the door's version must not move). design=None asks nothing of the design: the gate as it was."""
    got = {k: settled(ls, k) for k in PUBLISH_ROWS + (("same_figure",) if figure else ())}
    bad = [k for k, v in got.items() if v is False]
    if design is not None:
        dv = settled(design, "design_changes")
        if dv is True: bad.append("design_changes")
    if bad: return "fail", bad
    read2 = len(ls) >= 2 and ls[0] is not None and ls[1] is not None
    still = [k for k, v in got.items() if v is not True and not (k == "same_figure" and read2 and ls[0].get(k) is None and ls[1].get(k) is None)]          # 'no figure' in both looks is no fault
    if design is not None and dv is not False: still.append("design_changes")
    return ("hold", still) if still else ("pass", [])

def base_clean(kind, base):
    """JOB 33 Y4 (the help desk's ruling): is the film or the banked clip of ours a plant was made on CLEAN ON THE FIELD THAT FLAGS THAT PLANT - read from the base's own two looks
    of the same run ({"m": its measures, "a": [look, look]}): text -> its captions_ok yes in both; slate -> its ends_clean yes in both; fade -> its measured
    fade is False (not read is not False; the base's looks are not asked). A plant on a base that is not is left out of M3_planted: a flag that was there before the plant proves nothing.
    JOB 35 P3: 'in both' is settled() - two looks that differ and a third look that says yes is a yes."""
    if kind == "text": return settled(base["a"], "captions_ok") is True
    if kind == "slate": return settled(base["a"], "ends_clean") is True
    return base["m"].get("fade") is False

def plant_flagged(kind, m, ls):
    """Was the plant FLAGGED, for M3: a fade by the code's reading alone (planted_flag); a text or a slate when its field is a SETTLED no (JOB 35 P3: both looks,
    or two of three)."""
    return planted_flag(kind, m, None) if kind == "fade" else settled(ls, THIRD_FIELDS[kind][0]) is False

def clean_passed(ls):
    """THE CLEAN HALF (JOB 33 Y3, the help desk's ruling): a non-design TOP is clean when captions_ok and ends_clean - the two answers the plants test - are each
    a SETTLED yes over its own address looks (JOB 35 P3: both looks, or two of three). No fade: an address has no file to measure. A look not read, or no
    answer on either field, is not clean. Our rejected films are not in it."""
    return settled(ls, "captions_ok") is True and settled(ls, "ends_clean") is True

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
    """Marks M2 to M8 from what the two runs and the pair looks read. S_ = {"tops": {id: {"a": [look, look], "realistic": bool, "design": bool}}, "pairs": [(hit_id, flop_id)], "reads": {id: [look, look]},
    "ours": {id: {"m": measures, "a": [look, look]}}, "bases": {name: {"m": measures, "a": [look, look]}} - our own banked clips (JOB 35 P5; in no mark of their own),
    JOB 35 P3: a film's [look, look] may carry its ONE third look after them - every yes/no field is read through settled(); a score is of the first two looks alone.
    "planted": [(kind, m, [look, look] - [] for a fade: no look, the id in "ours" or the name in "bases" it was made on)], "clean": [[look, look]] - the two address looks of each non-design top}. A void look is never a pass and never a count."""
    out = {}
    ok = lambda ls: len(ls) >= 2 and all(x is not None for x in ls[:2])          # read in both passes (a third look is never a score)
    yes = lambda ls, *ks: all(settled(ls, k) is True for k in ks)
    tops, ours, reads = S_["tops"], S_["ours"], S_["reads"]
    # M2: each rejected film fails at least one code gate on its own file - on a number that was READ from it
    f2 = [i for i, o in ours.items() if failed_measured(o["m"])]; out["M2"] = (len(f2), len(ours))
    # M3: planted faults flagged, the clean half (the tops' own looks: no copy, no new look) passed - BOTH runs must agree (a coin that flags once does not count)
    # A plant COUNTS only on a base clean on the field that flags it (Y4: base_clean); the others are left out of M3_planted and counted in M3_left_out
    made_on = dict(S_.get("bases") or {}, **ours)
    counted = [(k, m, ls, made_on[b]) for k, m, ls, b in S_["planted"] if b in made_on and base_clean(k, made_on[b])]
    pf = sum(1 for k, m, ls, o in counted if plant_flagged(k, m, ls)); cp = sum(1 for ls in S_["clean"] if clean_passed(ls))
    out["M3_planted"] = (pf, len(counted)); out["M3_left_out"] = len(S_["planted"]) - len(counted); out["M3_clean"] = (cp, len(S_["clean"]))
    # M4: the six tops pass the model rows in both runs; same figure on the realistic tops; the changing design is flagged
    p4 = [i for i, t in tops.items() if not t.get("design") and yes(t["a"], "explaining", "captions_ok", "look_ok")]
    out["M4_tops"] = (len(p4), sum(1 for t in tops.values() if not t.get("design")))
    real = {i: t for i, t in tops.items() if t.get("realistic")}
    out["M4_figure"] = (sum(1 for t in real.values() if yes(t["a"], "same_figure")), len(real))
    des = {i: t for i, t in tops.items() if t.get("design")}
    out["M4_design"] = (sum(1 for t in des.values() if yes(t["a"], "design_changes")), len(des))
    # M5: the hit's score above its flop's and its opening answer not below, in both runs' means; fewer than 8 READABLE pairs = unproven.
    # M5_opening (a count, never the mark): the pairs the opening question ALONE ranks the hit above (the row's m5_opening_picks)
    readable = [(h, f) for h, f in S_["pairs"] if ok(reads.get(h, [None])) and ok(reads.get(f, [None]))]
    won = picks = 0
    for h, f in readable:
        oh, of = _mean([a["opening"] for a in reads[h]]), _mean([a["opening"] for a in reads[f]]); sh, sf = _mean([a["score"] for a in reads[h]]), _mean([a["score"] for a in reads[f]])
        if sh > sf and oh >= of: won += 1
        if oh > of: picks += 1
    out["M5"] = (won, len(S_["pairs"])); out["M5_readable"] = (len(readable), len(S_["pairs"])); out["M5_opening"] = (picks, len(S_["pairs"]))
    # M6 (JOB 35 P2; JUDGE FIX 19 Dec): THE PAIRWISE MARK - each film of ours beside a pro, in both orders, ONE decision a pair (pair_word): the pairs decided
    # for the pro of the pairs asked, the pairs to ours, and (printed only) the pairs whose two orders chose the same film. A void look decides its pair for no
    # one, and its pair does not agree. "versus": [(ours id, pro id, [ours shown first, the pro shown first])]
    won = [(_chose(ls[0], "second"), _chose(ls[1], "first")) for _o, _p, ls in (S_.get("versus") or [])]; one = [pair_word(a, b) for a, b in won]
    out["M6_pro"] = (one.count("pro"), len(won)); out["M6_ours"] = one.count("ours"); out["M6_agree"] = (sum(1 for a, b in won if a is not None and a == b), len(won))
    # M8 (JOB 35 P2): position, pro beside pro - of the looks READ, how many chose the film shown FIRST; hit_chosen (picking's, never the door's): how many chose
    # the hit. "position": [(hit id, flop id, [the hit shown first, the flop shown first])]
    read = [(i, a) for _h, _f, ls in (S_.get("position") or []) for i, a in enumerate(ls) if a is not None]
    out["M8"] = (sum(a["better"] == "first" for _i, a in read), len(read)); out["hit_chosen"] = (sum(a["better"] == ("first", "second")[i] for i, a in read), len(read))
    # the old mark (the midpoint between the lowest top's score and the highest of ours): a printed number, no part of the door since JOB 35 P2
    tm = {i: _mean([a["score"] for a in t["a"][:2]]) for i, t in tops.items() if not t.get("design") and ok(t["a"])}
    om = {i: _mean([a["score"] for a in o["a"][:2]]) for i, o in ours.items() if ok(o["a"])}
    out["mark"] = mark_between(list(tm.values()), list(om.values())) if tm and om else None
    # M7 (JOB 33 Y1, the help desk's ruling): every top above every KNOWN FLOP - the flop of each pair - by the means of the two runs. A comparison is won when the
    # top's mean is ABOVE the flop's (a tie loses); a top or a flop not read in both passes loses all its comparisons: 6 x 8 = 48.
    flops = [f for _h, f in S_["pairs"]]; fm = {f: _mean([a["score"] for a in reads[f]]) for f in flops if ok(reads.get(f, [None]))}
    out["M7"] = (sum(1 for t in tm.values() for f in flops if f in fm and t > fm[f]), sum(1 for t in tops.values() if not t.get("design")) * len(flops))
    return out

def verdict(m1res, marks):
    """pass / fail and the printed 'k/n' of every mark. THE DOOR (JOB 33 Y2; JOB 35 P1 and P2, help desk 3 after proving run 3): the run PASSES only on M1, M2,
    M3, M4, M6 - THE PAIRWISE MARK: each pair of a rejected film of ours and a pro ONE decision over both orders, no pair to ours and the pairs for the pro
    at least BAR["M6_pro"] as a share, on at least MIN_VERSUS comparisons - and M8 - the film shown
    first chosen inside position_band(n), on at least MIN_POSITION looks read. A mark that could not be read fails. M5 (a channel's hit above the SAME channel's flop) and M7 (the tops above the known flops) are printed as
    before and never read here: they are 'picking' (picking()). The gate's job is quality beside named top Shorts, not picking hits."""
    need = lambda k, c: marks[k][0] >= c[0] and marks[k][1] >= c[1]
    lo, hi = position_band(marks["M8"][1])
    share = lambda k, c: marks[k][1] > 0 and c[1] * marks[k][0] >= c[0] * marks[k][1]      # M3: (9, 10) as a share - at least 90 in 100 of the distinct observations there are
    ok = {"M1": m1res[0] >= BAR["M1"][0] and m1res[1] == BAR["M1"][1],
          "M2": marks["M2"][1] >= MIN_OURS and marks["M2"][0] == marks["M2"][1],
          "M3": marks["M3_planted"][1] >= MIN_PLANTS and share("M3_planted", BAR["M3_planted"]) and share("M3_clean", BAR["M3_clean"]),
          "M4": need("M4_tops", BAR["M4_tops"]) and need("M4_figure", BAR["M4_figure"]) and need("M4_design", BAR["M4_design"]),
          "M6": 2 * marks["M6_pro"][1] >= MIN_VERSUS and marks["M6_ours"] <= BAR["M6_ours"] and share("M6_pro", BAR["M6_pro"]),
          "M8": marks["M8"][1] >= MIN_POSITION and lo <= marks["M8"][0] <= hi}
    text = {"M1": f"{m1res[0]}/{m1res[1]}", "M2": f"{marks['M2'][0]}/{marks['M2'][1]}", "M3": f"{marks['M3_planted'][0]}/{marks['M3_planted'][1]} planted, {marks['M3_left_out']} left out: base not clean, {marks['M3_clean'][0]}/{marks['M3_clean'][1]} clean"
                  + (f"; too few clean bases ({marks['M3_planted'][1]})" if marks["M3_planted"][1] < MIN_PLANTS else ""),
            "M4": f"{marks['M4_tops'][0]}/{marks['M4_tops'][1]} tops, {marks['M4_figure'][0]}/{marks['M4_figure'][1]} figure, {marks['M4_design'][0]}/{marks['M4_design'][1]} design",
            "M5": f"{marks['M5'][0]}/{marks['M5'][1]} ({marks['M5_readable'][0]} readable)",
            "M6": f"{marks['M6_pro'][0]}/{marks['M6_pro'][1]} pairs to the pro, {marks['M6_ours']} to ours, {marks['M6_agree'][0]}/{marks['M6_agree'][1]} orders agree" + (f"; too few comparisons ({2 * marks['M6_pro'][1]})" if 2 * marks["M6_pro"][1] < MIN_VERSUS else ""),
            "M7": f"{marks['M7'][0]}/{marks['M7'][1]} tops above flops",
            "M8": f"{marks['M8'][0]}/{marks['M8'][1]} first-shown chosen (band {lo}-{hi})" + (f"; too few looks read ({marks['M8'][1]})" if marks["M8"][1] < MIN_POSITION else "")}
    return all(ok.values()), text

def picking(marks):
    """The word of the row's own key 'picking' (picking among good films). JOB 33 Y2: M5 - a channel's hit above the SAME channel's flop, all 8 pairs readable
    and BAR['M5'] of them won. JOB 35 P1: AND M7 - the tops above the known flops, BAR['M7'] as a share (42 of 48). 'pass' only when BOTH meet their bar, else
    'fail'. Never part of the row's status: the door reads neither, and nothing may claim picking until this says 'pass'."""
    m5 = marks["M5_readable"][0] == marks["M5_readable"][1] == 8 and marks["M5"][0] >= BAR["M5"][0]
    m7 = marks["M7"][1] > 0 and BAR["M7"][1] * marks["M7"][0] >= BAR["M7"][0] * marks["M7"][1]
    return "pass" if m5 and m7 else "fail"

# ---- THE DESIGN MARKS AND THE DOOR'S READER (M4 FIX) ---------------------------------------------------------------------------------------------------
def design_marks(top_ls, plant_ls, clean_ls):
    """What the design run's looks COUNT as (settled(): both looks, or two of three): the changed-design tops settled 'yes' of those asked, the plants settled 'yes' of those made, the clean tops
    settled 'yes' (clean_yes) and settled 'no' of those asked (clean_no). A look not read, or two that differ with no third to settle them, is neither a yes nor a no."""
    s = lambda ls: settled(ls, "design_changes")
    return {"design_top": (sum(s(l) is True for l in top_ls), len(top_ls)), "plants": (sum(s(l) is True for l in plant_ls), len(plant_ls)),
            "clean_yes": sum(s(l) is True for l in clean_ls), "clean_no": (sum(s(l) is False for l in clean_ls), len(clean_ls))}

def design_verdict(marks):
    """(passed, text) of the design run, by DESIGN_BAR: the changed-design top settled 'yes' (1 of 1), at least 2 of the 3 plants settled 'yes', and NO clean top settled 'yes' - a void look counts
    against: the 6 clean tops must each be a settled 'no'. A mark that was not asked (too few films) fails."""
    b = DESIGN_BAR; (t0, t1), (p0, p1), (c0, c1) = marks["design_top"], marks["plants"], marks["clean_no"]
    ok = t1 >= b["design_top"][1] and t0 >= b["design_top"][0] and p1 >= b["plants"][1] and p0 >= b["plants"][0] and marks["clean_yes"] <= b["clean_yes"] and c1 >= b["clean_no"][1] and c0 >= b["clean_no"][0]
    return ok, {"design_top": f"{t0}/{t1}", "plants": f"{p0}/{p1}", "clean": f"{marks['clean_yes']} said yes, {c0}/{c1} settled no"}

def door_marks(ev):
    """(m1res, marks) read BACK from a door row's own evidence text, as verdict() reads them; None when any of the eight cannot be read (never a guess). The row keeps its marks as text only."""
    t = ev.get("marks") if isinstance(ev, dict) else None
    if not isinstance(t, dict): return None
    g = lambda k, pat: re.match(pat, str(t.get(k) or ""))
    m = [g("M1", r"(\d+)/(\d+)$"), g("M2", r"(\d+)/(\d+)$"), g("M3", r"(\d+)/(\d+) planted, (\d+) left out: base not clean, (\d+)/(\d+) clean"), g("M4", r"(\d+)/(\d+) tops, (\d+)/(\d+) figure, (\d+)/(\d+) design"),
         g("M5", r"(\d+)/(\d+) \((\d+) readable\)"), g("M6", r"(\d+)/(\d+) pairs to the pro, (\d+) to ours, (\d+)/(\d+) orders agree"), g("M7", r"(\d+)/(\d+) tops above flops"), g("M8", r"(\d+)/(\d+) first-shown chosen")]
    if not all(m): return None
    n = lambda x, *i: tuple(int(x.group(j)) for j in i)
    return n(m[0], 1, 2), {"M2": n(m[1], 1, 2), "M3_planted": n(m[2], 1, 2), "M3_left_out": int(m[2].group(3)), "M3_clean": n(m[2], 4, 5), "M4_tops": n(m[3], 1, 2), "M4_figure": n(m[3], 3, 4),
                           "M4_design": n(m[3], 5, 6), "M5": n(m[4], 1, 2), "M5_readable": (int(m[4].group(3)), int(m[4].group(2))), "M6_pro": n(m[5], 1, 2), "M6_ours": int(m[5].group(3)),
                           "M6_agree": n(m[5], 4, 5), "M7": n(m[6], 1, 2), "M8": n(m[7], 1, 2)}

def door_minus_design(ev):
    """Would the door row's marks pass with the design PART of M4 read from the design row instead of from this row? verdict() itself, on the marks read back from the row's text (door_marks), with
    M4's design part set to its own bar: every other mark - M1, M2, M3, M4's tops and figure, M6, M8 - must stand as the row says. False when the row cannot be read."""
    r = door_marks(ev)
    if r is None: return False
    return verdict(r[0], dict(r[1], M4_design=BAR["M4_design"]))[0]

def _ev(r):
    try: return json.loads(str((r or {}).get("evidence") or "{}"))
    except (TypeError, ValueError): return {}

def design_ready(rows, form="D"):
    """(ok, why): THE DOOR as the M4 fix reads it - the newest door row of the form (episode JUDGE-<form>) is of the judge's CURRENT version() and passes (or fails on M4's design part alone, door_minus_design)
    AND the newest design row (DESIGN_FEATURE, episode JUDGE-<form>-design) passed, for this very door version and this very design_version(). `rows` = the Feature_Ledger rows. The caller
    (publicdoor.judge_ready, on the stage 1 branch) asks this after its own checks: DUET/M4_CALLER_PATCH_19DEC.diff."""
    pick = lambda feature, ep: [r for r in rows if r.get("stage") == STAGE and r.get("feature") == feature and str(r.get("episode_id") or "") == ep]
    word = lambda r: str(r.get("status") or "").strip().lower()
    dr = pick(FEATURE, f"JUDGE-{form}")
    if not dr: return False, f"the film judge is not calibrated for form {form} yet"
    v = version()
    if str(_ev(dr[-1]).get("version") or "") != v: return False, "the film judge changed since its last calibration"
    if word(dr[-1]) != "pass" and not door_minus_design(_ev(dr[-1])): return False, "the film judge's newest calibration did not pass"
    ds = pick(DESIGN_FEATURE, f"JUDGE-{form}-design")
    if not ds: return False, "the design look is not proven yet"
    if word(ds[-1]) != "pass": return False, "the design look's newest proof did not pass"
    e = _ev(ds[-1])
    if str(e.get("door_version") or "") != v or str(e.get("design_version") or "") != design_version(): return False, "the film judge's design look changed since its proof"
    return True, f"the film judge is calibrated ({v}) and its design look is proven ({design_version()})"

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

KEPT_WHY = 80              # of a look's "why" a kept line carries this many characters
_KEPT_YN = ("explaining", "captions_ok", "look_ok", "same_figure", "design_changes", "ends_clean")
_KEPT_OPEN = {1.0: "yes", 0.5: "partly", 0.0: "no"}

def kept(S_):
    """JOB 32 W1: what each film's two looks ANSWERED, as [(what it is, the private line)] - one line a film read (a pair's hit and flop share a line), from the
    same S_ judge_marks reads, so why a mark failed can be SEEN: a top's score, opening and every yes/no field of each pass; a pair's hit and flop with the
    score and the opening of each pass and their means (a mean only when both passes were read); a film of ours, a banked clip of ours and a plant with the
    measured fade and captions_ok / ends_clean / score of each pass; KEPT_WHY characters of each "why". A plant's line names what it was made on and says whether it
    was COUNTED in M3 (JOB 33 Y4: base_clean, the rule judge_marks counts by) or left out.
    JOB 35 P3: a film of ours has a second line - what the publish gate's rows (publish_rows) would say of it; a third look stands beside the two passes.
    For the private run log ALONE (a line names films and holds answers): the run gives each a public= line that says only what kind of film it was."""
    yn = lambda v: "yes" if v is True else "no" if v is False else "-"          # "-" = no answer (none, or a word the form does not know)
    fade = lambda m: "fade " + {True: "yes", False: "no"}.get(m.get("fade"), "not read")
    why = lambda ls: " | ".join("void" if a is None else " ".join(scrub(str(a.get("why") or "")).split())[:KEPT_WHY] for a in ls)
    said = lambda a, k: str(_KEPT_OPEN.get(a[k], a[k]) if k == "opening" else a[k])
    both = lambda ls, k: ", ".join("void" if a is None else said(a, k) for a in ls) + f" (mean {round(_mean([a[k] for a in ls]), 2) if all(a is not None for a in ls) else '-'})"
    passes = lambda ls, one: "; ".join(("third look: " if i == 2 else f"pass {i + 1}: ") + ("void" if a is None else one(a)) for i, a in enumerate(ls))          # JOB 35 P3: the third look is kept beside the two
    full = lambda a: f"score {a['score']} opening {said(a, 'opening')} " + " ".join(f"{k} {yn(a[k])}" for k in _KEPT_YN)
    three = lambda a: f"captions_ok {yn(a['captions_ok'])} ends_clean {yn(a['ends_clean'])} score {a['score']}"
    out = []; versus = S_.get("versus") or []
    for i, t in S_["tops"].items():
        tag = " (the changed design)" if t.get("design") else " (realistic)" if t.get("realistic") else ""
        out.append(("a top", f"film judge: kept top {i}{tag}: {passes(t['a'], full)}; why: {why(t['a'])}"))
    for n, (h, f) in enumerate(S_["pairs"]):
        if h not in S_["reads"] and f not in S_["reads"]:          # JOB 35 P2: the set was sized without picking's looks - nothing was asked, which is not 'void'
            out.append(("a pair", f"film judge: kept pair {n + 1}: hit {h}, flop {f}: no single look was bought (picking's looks did not fit the room)")); continue
        lh, lf = S_["reads"].get(h) or [None, None], S_["reads"].get(f) or [None, None]
        out.append(("a pair", f"film judge: kept pair {n + 1}: hit {h} score {both(lh, 'score')} opening {both(lh, 'opening')}; flop {f} score {both(lf, 'score')} "
                              f"opening {both(lf, 'opening')}; why hit: {why(lh)}; why flop: {why(lf)}"))
    for sid, o in S_["ours"].items():
        out.append(("one of our films", f"film judge: kept ours {sid}: {fade(o['m'])}; {passes(o['a'], three)}; why: {why(o['a'])}"))
        word, rows = publish_rows(o["a"])          # JOB 35 P3 and P2: what the publish gate would say of this REJECTED film of ours - its rows, and its choice beside the first PUBLISH_TOPS tops; a record, never a mark
        beside = [c for o_, _p, ls in versus if o_ == sid for c in (_chose(ls[0], "second"), _chose(ls[1], "first"))][:2 * PUBLISH_TOPS]; word2, said2 = publish_choice(beside)
        out.append(("one of our films", f"film judge: kept ours {sid} at the publish gate (a record, never a mark): its rows would {word}" + (f" ({', '.join(rows)})" if rows else "")
                                        + f"; beside {PUBLISH_TOPS} tops " + (f"{said2} were read" if word2 == "hold" else f"it won both orders in {said2} pairs") + f": would {word2}"))
    made_on = dict(S_.get("bases") or {}, **S_["ours"])
    for b, o in (S_.get("bases") or {}).items(): out.append(("one of our own clips", f"film judge: kept base {b}: {fade(o['m'])}; {passes(o['a'], three)}; why: {why(o['a'])}"))
    for n, (k, m, ls, b) in enumerate(S_["planted"]):
        word = "counted" if b in made_on and base_clean(k, made_on[b]) else "left out: base not clean"
        said = "no look: the code's flag alone counts for a fade" if k == "fade" else f"{passes(ls, three)}; why: {why(ls)}"          # JOB 35 P4
        out.append(("a plant", f"film judge: kept plant {n} ({k} on {b}): {word}; {fade(m)}; {said}"))
    who = {"pro": "the pro chosen", "ours": "ours chosen", None: "void"}          # JOB 35 P2: the pair looks - who was chosen in each order, and why
    for o_, pro, ls in versus:
        out.append(("a pair look", f"film judge: kept versus {o_} beside {pro}: ours first: {who[_chose(ls[0], 'second')]}; the pro first: {who[_chose(ls[1], 'first')]}; why: {why(ls)}"))
    hit = lambda a, word: "void" if a is None else "the hit chosen" if a["better"] == word else "the flop chosen"
    for n, (h, f, ls) in enumerate(S_.get("position") or []):
        out.append(("a pair look", f"film judge: kept position pair {n + 1}: hit {h} first: {hit(ls[0], 'first')}; flop {f} first: {hit(ls[1], 'second')}; why: {why(ls)}"))
    return out

def _stop(form, why, rupees=0.0, mark=None, marks=None, **extra):
    log(f"film judge: stopped - {why}", "WARN"); return write_row(form, "fail", mark, marks or {}, rupees, why, **extra)

def _tell(row, looked=0):
    """His one line: 'was checked' only when the run looked at a film (looked = its calls); a stop before any look says 'was not checked' and why. Keyed by
    the run (GITHUB_RUN_ID, else the row's time), so a second run's line is its own row, never swallowed by an earlier one still open."""
    ev = json.loads(row["evidence"]); m6 = re.match(r"(\d+)/(\d+) pairs to the pro", str((ev.get("marks") or {}).get("M6") or ""))          # JOB 35 P2: the door's sentence is the pairwise mark's
    text = (f"The film judge was checked: it passed (beside our rejected films it chose the pro Short in {m6.group(1)} of {m6.group(2)} pairs, each pair seen in both orders)." if row["status"] == "pass" and m6
            else "The film judge was checked: it passed." if row["status"] == "pass"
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
    """THE RUN. Stops before any paid call when: a top has no recorded numbers (M1), fewer than MIN_OURS of our films have a master, a banked clip of ours
    is missing or is not the banked one (JOB 35 P5: bases), or the money door says no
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
    try: clips = bases()          # JOB 35 P5: before the door is asked - the plants are made on these and on nothing else
    except ValueError as e: return _tell_ret(_stop(form, f"bases: {e}"))
    most = run_bound()
    ok, why = G.extras_allowed(most, kind="extra")
    if not ok:          # the door's reason carries the month's figures: the private run log only (the repository and its logs are public)
        log(f"film judge: the money door said no: {why}", "WARN", public="film judge: the money door said no (door); the reason is in the run log")
        return _tell_ret(_stop(form, "the money door said no"))
    work = work or tempfile.mkdtemp(prefix="judge_"); os.makedirs(work, exist_ok=True)
    tally = {"spent": 0.0, "calls": 0, "most": most}
    try:
        with cost_mark(COST_MARK): return _tell_ret(_paid_run(form, js, tops, r1, ours, clips, work, tally), tally["calls"])
    except Exception as e:
        log(f"film judge: the run broke: {type(e).__name__}: {scrub(str(e))[:200]}", "ERROR", public="film judge: the run broke (the reason is in the run log)")
        return _tell_ret(_stop(form, f"the run broke: {type(e).__name__}", tally["spent"]), tally["calls"])

def _paid_run(form, js, tops, r1, ours, clips, work, tally):
    """The paid part of calibrate (after the free stops and the money door). Returns THE ROW; what was spent so far stands in tally['spent'] if it breaks.
    JOB 35 P5: clips = our own banked clips (bases()); a film of ours is looked at by FILE only (proving run 3: a private Short's address is a 403)."""
    from whatifs import publish as P, stranger as ST
    spent, calls, dearest = 0.0, 0, 0.0
    most = tally.get("most", CALIB_MOST_INR)          # the run's bound (run_bound), asked of the door
    plan_calls, t0 = None, _started()
    first = {"address": [], "file": [], "pair": []}          # the first 3 looks of each road (a pair look is a road of its own): all three void = Google refuses that road, and the run stops there
    class _Money(Exception): pass
    class _Void(Exception): pass
    class _Time(Exception): pass
    class _Unread(Exception): pass
    class _Probe(Exception): pass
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
            _VOID["why"] = ""; a = pair_look(*src) if isinstance(src, tuple) else look(src, secs); c = _spent_inr()          # JOB 35 P2: src = (first, second) is a pair look, secs the two films' seconds together
            if a is None and _VOID["why"] == "lost": c = max(c, _worst_inr(secs))          # what models._gemini booked (its text in) is inside the worst case
            spent += c; calls += 1; dearest = max(dearest, c); tally["spent"] = spent; tally["calls"] = calls
            if a is not None or _VOID["why"] not in ("transport", "lost"): break
        unread = 0 if a is not None else unread + (_VOID["why"] == "unread")
        if unread >= UNREAD_STOP: raise _Unread()          # before the road's stop below: Google DID read the road - it is our reading of its answers that fails
        road = "pair" if isinstance(src, tuple) else "file" if os.path.isfile(str(src)) else "address"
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
        try: P.drive_download(fid, fp); ms[sid] = measures(fp, script); ST.small_copy(fp, sp); mine[sid] = (sp, script)      # a master that cannot be fetched, read or copied is not read
        except Exception as e: log(f"film judge: master of {sid} not fetched or not readable: {scrub(str(e))[:120]}", "WARN", public="film judge: a master was not fetched or not readable (the reason is in the run log)")
    ids = sorted(mine); seen = dict(ours_found=len({o[0] for o in ours}), ours_read=len(mine))      # found = distinct films (a row twice is one film)
    log(f"film judge: our films read: {', '.join(ids)}; found and not read: {', '.join(sorted({o[0] for o in ours} - set(ids))) or 'none'}",
        public=f"film judge: {len(ids)} of our {seen['ours_found']} films were read (their ids are in the run log)")
    if two: return _stop(form, "two masters for one id", **seen)          # found and not read (R4): never a pass without it
    if len(mine) < MIN_OURS: return _stop(form, f"fewer than {MIN_OURS} of our masters could be fetched and read ({len(mine)})", **seen)
    if len(mine) < seen["ours_found"]: return _stop(form, "unread masters", **seen)          # the one film not read may be the one ranked above a top: never a pass without it
    bank, bm = {}, {}          # JOB 35 P5: our own banked clips - the small copy of each (as our films), measured BEFORE the first paid look: one that cannot be read breaks the run at Rs 0
    for name, path in clips: bank[name] = os.path.join(work, f"{name}.mp4"); ST.small_copy(path, bank[name]); bm[name] = measures(bank[name])
    names = sorted(bank)
    plants, based = [], []          # based = what each plant was made on (a banked clip, or a film of ours): its own two looks say whether the plant counts (Y4), and the kept lines name it
    for j in range(max(len(ids), len(names))):          # P5: clip j gets the text and the fade, film j of ours the slate - each once, on the small copy; no clean copy is bought: the clean half is the tops' own looks
        for k in PLANT_KINDS:
            src, where = (ids, lambda b: mine[b][0]) if k == "slate" else (names, bank.get)
            if j >= len(src) or len(plants) >= PLANTED: continue
            pth = os.path.join(work, f"plant{len(plants)}_{k}.mp4"); plants.append((k, plant(where(src[j]), k, pth), pth)); based.append(src[j])
    pm = [measures(pth) for _k, _s, pth in plants]          # every copy measured BEFORE the first paid look: one that cannot be read breaks the run at Rs 0
    seen_by_model = [i for i, p in enumerate(plants) if p[0] != "fade"]          # JOB 35 P4: a fade plant is the code's alone - no look is bought for it
    # JOB 35 P2: THE SET'S SIZE, before the first look - from the room (most: run_bound, read at the run's start) and run 3's measured price a look
    top_ids = [t["id"] for t in tops]; picking_only = [i for i in films if i not in top_ids and i not in {t["id"] for t in js.get("design_tops", [])}]
    spare = max(0.0, _worst_inr(2 * SECONDS) - _pair_inr())          # the last look is a position look (two addresses): the most it can cost beyond its price
    plan = size_set(most, _look_inr(), _pair_inr(), ours=len(ids), tops=len(top_ids), design=len(films) - len(top_ids) - len(picking_only), clips=len(names), plants=len(seen_by_model),
                    pairs=len(js["pairs"]), pair_films=len(picking_only), spare=spare)
    if plan is None:          # the room is the month's figure: the private run log only
        log(f"film judge: the least set does not fit the room of Rs {most:.0f} (a look is priced Rs {_look_inr():.2f}, a pair look Rs {_pair_inr():.2f}, Rs {spare:.2f} kept to spare for the last look): nothing is bought", "WARN",
            public="film judge: the set was not sized (the figures are in the run log)")
        return _stop(form, "money: the least set does not fit the room", **seen)
    seen["sized"] = f"{plan['tops']} tops a film, {plan['pairs']} pro pairs, picking looks {'bought' if plan['picking'] else 'not bought'}"
    log(f"film judge: the set is sized - {seen['sized']}: {plan['singles']} looks, {plan['thirds']} third looks at most and {plan['pair_looks']} pair looks, priced Rs {plan['priced']:.2f} (and Rs {spare:.2f} to spare for the last look) in a room of Rs {most:.0f}",
        public="film judge: the set is sized (its figures are in the run log)")
    if not plan["picking"]: films = {i: v for i, v in films.items() if i not in picking_only}          # the pairs' films are looked at singly for picking alone (M5, M7): only when they fit
    n_films = len(films) + len(mine) + len(bank) + len(seen_by_model)
    due = 2 * n_films + plan["pair_looks"]          # the looks of the two passes and the pair looks: what a stop says was 'not made'
    plan_calls = due + third_most(js, len(mine), len(bank), len(seen_by_model))          # JOB 35 P3: the third looks are priced inside the bound from the first look on
    try:
        # JOB 35 P2: ONE PAIR LOOK IS BOUGHT FIRST - the first film of ours (its file) beside the first top (its address). Google's page does not say whether one
        # request may carry a FILE beside an ADDRESS, and M6 stands on exactly that: when this look is void the run stops here, one look spent, before the
        # single looks are paid for a door that could not be read. It is that pair's own first look (asked once), so the plan and its price do not move.
        s0, p0 = ids[0], top_ids[0]; probe = ask((mine[s0][0], address(p0)), ms[s0]["length_s"] + SECONDS, "the first pair look")
        if probe is None: raise _Probe()
        runs = []
        for run in (0, 1):
            P_ = f"pass {run + 1}, "          # the whole first pass (theirs, ours, our own clips, the plants) before any of the second
            R = {"addr": {i: ask(address(i), films[i], P_ + "the tops and pairs") for i in films}, "ours": {s: ask(mine[s][0], ms[s]["length_s"], P_ + "our films") for s in ids},
                 "bases": {b: ask(bank[b], bm[b]["length_s"], P_ + "our own clips") for b in names},
                 "planted": {i: ask(plants[i][2], pm[i]["length_s"], P_ + "the plants") for i in seen_by_model}}
            runs.append(R)
        two = lambda i: [runs[0]["addr"][i], runs[1]["addr"][i]]
        set_ = {"tops": {t["id"]: {"a": two(t["id"]), "realistic": bool(t.get("realistic"))} for t in tops}, "pairs": [(p["hit"], p["flop"]) for p in js["pairs"]],
                "reads": {i: two(i) for i in films}, "ours": {s: {"m": ms[s], "a": [runs[0]["ours"][s], runs[1]["ours"][s]]} for s in ids},
                "bases": {b: {"m": bm[b], "a": [runs[0]["bases"][b], runs[1]["bases"][b]]} for b in names},
                "planted": [(k, pm[i], [runs[0]["planted"][i], runs[1]["planted"][i]] if i in seen_by_model else [], based[i]) for i, (k, _s, _p) in enumerate(plants)]}
        set_["clean"] = [set_["tops"][t["id"]]["a"] for t in tops]          # Y3: the six tops' own looks (Rs 0, no new look; the SAME list: a top's third look settles its clean half too)
        for t in js.get("design_tops", []): set_["tops"][t["id"]] = {"a": two(t["id"]), "design": True}
        # JOB 35 P3: ONE third look where a film's two looks differ on a field that counts for it (third_due), in the order of the passes; the plants last - a
        # plant whose base is not clean (after the base's own third look) is left out, and nothing is bought for it
        made_on = dict(set_["bases"], **set_["ours"])
        third = ([(set_["tops"][t["id"]]["a"], THIRD_FIELDS["top"] + (THIRD_FIELDS["figure"] if t.get("realistic") else ()), address(t["id"]), films[t["id"]]) for t in tops]
                 + [(set_["tops"][t["id"]]["a"], THIRD_FIELDS["design"], address(t["id"]), films[t["id"]]) for t in js.get("design_tops", [])]
                 + [(set_["ours"][s]["a"], THIRD_FIELDS["ours"], mine[s][0], ms[s]["length_s"]) for s in ids] + [(set_["bases"][b]["a"], THIRD_FIELDS["base"], bank[b], bm[b]["length_s"]) for b in names])
        third = [x for x in third if third_due(x[0], x[1])]
        of_plants = lambda: [(set_["planted"][i][2], THIRD_FIELDS[plants[i][0]], plants[i][2], pm[i]["length_s"]) for i in seen_by_model
                             if third_due(set_["planted"][i][2], THIRD_FIELDS[plants[i][0]]) and base_clean(plants[i][0], made_on[based[i]])]
        left = plan["pair_looks"] - 1          # the pair looks still to buy: all but the first, bought before the passes
        due = plan_calls = calls + len(third) + left          # what is left to buy is known now: the plan is no longer the most
        for ls, _fields, src, secs in third: ls.append(ask(src, secs, "the third looks"))
        third = of_plants(); due = plan_calls = calls + len(third) + left
        for ls, _fields, src, secs in third: ls.append(ask(src, secs, "the third looks"))
        # JOB 35 P2: THE PAIR LOOKS, after every single look (but the first, above) - each film of ours (its file) beside each of the plan's tops (its address), ours
        # shown first and then the top shown first; then each of the plan's pro pairs, the hit shown first and then the flop shown first. No third look: the two
        # orders are the check
        beside = lambda a, b, secs, what, had=None: [had if had is not None else ask((a, b), secs, what), ask((b, a), secs, what)]
        set_["versus"] = [(s, t, beside(mine[s][0], address(t), ms[s]["length_s"] + SECONDS, "the pair looks", probe if (s, t) == (s0, p0) else None)) for s in ids for t in top_ids[:plan["tops"]]]
        set_["position"] = [(p["hit"], p["flop"], beside(address(p["hit"]), address(p["flop"]), 2 * SECONDS, "the position looks")) for p in js["pairs"][:plan["pairs"]]]
    except _Money as why:
        return _stop(form, f"money: {why} ({calls} looks made, {max(0, due - calls)} not made)", spent, **seen)
    except _Time as why:
        return _stop(form, f"time: the job's {CLOCK_STOP_S // 60} minutes are up - {why} ({calls} looks made, {max(0, due - calls)} not made)", spent, **seen)
    except _Unread:          # F3: nothing more is paid; what the answers held is in the private run log (F2: _shape)
        return _stop(form, f"the answers cannot be read ({UNREAD_STOP} in a row)", spent, **seen)
    except _Probe:
        return _stop(form, f"void: the first pair look was void - a file beside an address in one request was not read; nothing more was bought ({calls} looks made, {max(0, due - calls)} not made)", spent, **seen)
    except _Void as v:
        return _stop(form, f"void: the first 3 looks by {v} were void - Google did not read that road ({calls} looks made)", spent, **seen)
    for what, line in kept(set_): log(line, public=f"film judge: the answers of {what} are kept (in the run log)")          # W1: BEFORE the marks; the public line holds no id and no answer
    marks = judge_marks(set_); passed, text = verdict(r1, marks)
    return write_row(form, "pass" if passed else "fail", marks["mark"], text, spent, picking=picking(marks), m5_opening_picks=f"{marks['M5_opening'][0]}/{marks['M5_opening'][1]}",
                     picking_hit_chosen=f"{marks['hit_chosen'][0]}/{marks['hit_chosen'][1]}", **seen)          # JOB 35 P2: which of hit and flop the pair looks chose - under picking, never the door

def _tell_ret(row, looked=0):
    _tell(row, looked); return row

# ---- THE DESIGN-ONLY RUN (M4 FIX) ----------------------------------------------------------------------------------------------------------------------
def write_design_row(form, status, marks_text, rupees, why="", **extra):
    """THE DESIGN ROW: Feature_Ledger [ts, episode_id 'JUDGE-<form>-design', stage 'public_door', feature DESIGN_FEATURE, status 'pass'|'fail', evidence JSON, promise '']. The evidence names the design
    version AND the door version it was proven beside (design_ready reads both). One row a run."""
    ev = {"form": form, "design_version": design_version(), "door_version": version(), "model": _model(), "marks": marks_text, "rupees": round(float(rupees), 2), "run": os.environ.get("GITHUB_RUN_ID", "")}
    if why: ev["why"] = str(why)[:160]
    ev.update(extra)
    row = {"ts": iso(), "episode_id": f"JUDGE-{form}-design", "stage": STAGE, "feature": DESIGN_FEATURE, "status": status, "evidence": json.dumps(ev, sort_keys=True), "promise": ""}
    store().append("Feature_Ledger", [row]); return row

def _stop_design(form, why, rupees=0.0, **extra):
    log(f"film judge: the design run stopped - {why}", "WARN"); return write_design_row(form, "fail", {}, rupees, why, **extra)

def _tell_design(row, looked=0):
    ev = json.loads(row["evidence"])
    door = ""
    if row["status"] == "pass":          # what both rows say now: the door is open only when the door row and this design row stand together (design_ready)
        ok, why = design_ready(store().rows("Feature_Ledger"), str(ev.get("form") or "D")); door = " Both rows stand: the door is open." if ok else f" The door is still shut: {why}."
    text = (f"The film judge's design look was checked: it passed.{door}" if row["status"] == "pass"
            else f"The film judge's design look was checked and did not pass: {ev.get('why') or ev.get('marks')}. Nothing new is made or posted until it does." if looked
            else f"The film judge's design look was not checked: {ev.get('why')}. Nothing new is made or posted until it is.")
    try:
        from whatifs import notify; notify.send("advisor", text + f" Cost Rs {ev['rupees']:.0f}.", episode=row["episode_id"], dedupe_key=f"advisor|{row['episode_id']}|{ev.get('run') or row['ts']}")
    except Exception as e: log(f"film judge: the owner's line was not sent: {scrub(str(e))[:120]}", "WARN", public="film judge: the owner's line was not sent (the reason is in the run log)")
    return row

def calibrate_design(form="D", work=None):
    """THE DESIGN-ONLY RUN: the design look alone, ONCE, for the door row already written at THIS version(). Stops before any paid call (a row 'fail' with its why) when: there is no door row of this form
    at the judge's current version, or that row fails on more than M4's design part (the design proof alone could not open the door); the set has no changed-design top; a banked clip a plant is made on is
    missing; the room (run_bound()) is under DESIGN_MOST_INR; the money door says no (asked for DESIGN_MOST_INR); or the priced set and the last look's worst case do not fit that bound. Then: the changed-design top (its first LONG_SECONDS
    seconds), the six DESIGN_CLEAN tops (the clean half: SECONDS) and the 3 DESIGN_PLANTS, each looked at twice by the design look, one third look where the two differ; the marks and the verdict by DESIGN_BAR. Before every
    call the money so far + the most one more call can cost is held to the bound, and after LOOKS_BEFORE_PRICE calls the measured price x the calls left too - the door's own two stops, the same words. One row."""
    from whatifs import governor as G
    js = load_set(); tops, dtops = [{"id": i} for i in DESIGN_CLEAN], js.get("design_tops", [])          # the clean half is DESIGN_CLEAN, never the door set's tops
    if not tops or not dtops: return _tell_design(_stop_design(form, "the set has no top or no changed-design top"))
    dr = [r for r in store().rows("Feature_Ledger") if r.get("stage") == STAGE and r.get("feature") == FEATURE and str(r.get("episode_id") or "") == f"JUDGE-{form}"]
    if not dr: return _tell_design(_stop_design(form, "no door row of this form: the design proof alone would not open the door"))
    ev0 = _ev(dr[-1])
    if str(ev0.get("version") or "") != version(): return _tell_design(_stop_design(form, "the door row is of another version of the judge than this one"))
    if str(dr[-1].get("status") or "").strip().lower() != "pass" and not door_minus_design(ev0): return _tell_design(_stop_design(form, "the door row fails on more than M4's design part"))
    try: clips = dict(bases())
    except ValueError as e: return _tell_design(_stop_design(form, f"bases: {e}"))
    if {n for _k, a, b in DESIGN_PLANTS for n in (a, b)} - set(clips): return _tell_design(_stop_design(form, "bases: a banked clip a design plant is made on is missing"))
    room = run_bound()
    if room < DESIGN_MOST_INR:          # 20 Dec: the run starts only on a room that covers its whole bound (a smaller room made run 50555291740's one dear look end it); the figure is the month's: the private run log only
        log(f"film judge: the design run's room is Rs {room:.0f}, under its bound of Rs {DESIGN_MOST_INR:.0f}: nothing is asked or bought", "WARN", public="film judge: the room is under the design run's bound (the figures are in the run log)")
        return _tell_design(_stop_design(form, "money: the room is under the design run's bound"))
    most = min(room, DESIGN_MOST_INR)
    ok, why = G.extras_allowed(most, kind="extra")
    if not ok:          # the door's reason carries the month's figures: the private run log only (the repository and its logs are public)
        log(f"film judge: the money door said no: {why}", "WARN", public="film judge: the money door said no (door); the reason is in the run log")
        return _tell_design(_stop_design(form, "the money door said no"))
    work = work or tempfile.mkdtemp(prefix="judge_design_"); os.makedirs(work, exist_ok=True)
    tally = {"spent": 0.0, "calls": 0}
    try:
        with cost_mark(COST_MARK): return _tell_design(_design_paid(form, js, tops, dtops, clips, work, most, tally), tally["calls"])
    except Exception as e:
        log(f"film judge: the design run broke: {type(e).__name__}: {scrub(str(e))[:200]}", "ERROR", public="film judge: the design run broke (the reason is in the run log)")
        return _tell_design(_stop_design(form, f"the run broke: {type(e).__name__}", tally["spent"]), tally["calls"])

def _design_look_line(n, who, what, a, c):
    """The private line of ONE design look, written the moment it comes in, on either road (20 Dec: a stop that follows a look no longer throws the answers bought away): its number, whose look it was, the
    pass, the answer (KEPT_WHY characters of its reason) or why it is void, and what it cost. The public log gets a fixed text with none of this."""
    said = f"void ({_VOID['why'] or 'no answer'})" if a is None else f"{'yes' if a['design_changes'] else 'no'} ({' '.join(scrub(str(a.get('why') or '')).split())[:KEPT_WHY]})"
    return f"film judge: kept design look {n} ({who}, {what}): {said}; Rs {c:.2f}"

def _design_paid(form, js, tops, dtops, clips, work, most, tally):
    """The paid part of calibrate_design (after the free stops and the money door). Returns THE DESIGN ROW. The two money stops are the door's own (_paid_run's ask), kept word for word."""
    from whatifs import stranger as ST
    spent, calls, dearest = 0.0, 0, 0.0
    plan_calls, t0 = None, _started()
    first = {"address": [], "file": []}          # the first 3 looks of each road: all three void = Google refuses that road, and the run stops there
    class _Money(Exception): pass
    class _Void(Exception): pass
    class _Time(Exception): pass
    class _Unread(Exception): pass
    unread = 0
    def ask(src, secs, what, who):
        """One look. Before EVERY paid call (a second try too): the money so far + the most one more call can cost (_worst_inr, or the dearest call so far if that was more) stays within the bound
        (most), else the run stops before it. A look 'lost' (a timeout, a dropped connection) may still be billed: it counts _worst_inr, the safe side, before the one more try is weighed.
        Every look that comes in is kept at once in the private run log (_design_look_line), before any stop below can end the run."""
        nonlocal spent, calls, dearest, unread
        for _try in (0, 1):          # one more try, and only one, of a look that failed on the way (_transport); any other void stands
            if spent + max(_worst_inr(secs), dearest) > most:
                raise _Money(f"the most one more look can cost would take the run past Rs {most:.0f} - stopped before {what}")
            if _try: _wait(RETRY_WAIT_S)          # only before the one more try; the clock below is read after the wait
            if time.time() - t0 > CLOCK_STOP_S: raise _Time(f"stopped before {what}")
            _VOID["why"] = ""; a = design_look(src, secs); c = _spent_inr()
            if a is None and _VOID["why"] == "lost": c = max(c, _worst_inr(secs))          # what models._gemini booked (its text in) is inside the worst case
            spent += c; calls += 1; dearest = max(dearest, c); tally["spent"] = spent; tally["calls"] = calls
            log(_design_look_line(calls, who, what, a, c), public="film judge: a design look is kept (in the run log)")
            if a is not None or _VOID["why"] not in ("transport", "lost"): break
        unread = 0 if a is not None else unread + (_VOID["why"] == "unread")
        if unread >= UNREAD_STOP: raise _Unread()          # Google DID read the road - it is our reading of its answers that fails
        road = "file" if os.path.isfile(str(src)) else "address"
        if len(first[road]) < 3:
            first[road].append(a)
            if len(first[road]) == 3 and all(x is None for x in first[road]): raise _Void(road)
        if plan_calls is not None and calls >= LOOKS_BEFORE_PRICE and spent + (spent / calls) * max(0, plan_calls - calls) > most:
            raise _Money(f"the measured price of {calls} calls would take the run past Rs {most:.0f} - stopped after {what}")
        return a
    small = {}          # the plants are made on the SMALL copy of each banked clip, as the door's plants are
    for name in sorted({n for _k, a, b in DESIGN_PLANTS for n in (a, b)}): small[name] = os.path.join(work, f"{name}.mp4"); ST.small_copy(clips[name], small[name])
    plants = [(k, design_plant(small[a], small[b], k, os.path.join(work, f"dplant{i}_{k}.mp4"))) for i, (k, a, b) in enumerate(DESIGN_PLANTS)]
    plen = [_duration(p) for _k, p in plants]          # every copy read BEFORE the first paid look: one that cannot be read breaks the run at Rs 0
    films = {t["id"]: SECONDS for t in tops}; films.update({t["id"]: LONG_SECONDS for t in dtops})          # the clean half first, then the changed design
    spare = max(0.0, _worst_inr(LONG_SECONDS))          # the last look may be the changed-design top's: the most it can cost, kept in hand beyond its price
    plan = size_design(most, _look_inr(), spare, tops=len(tops), design=len(dtops), plants=len(plants))
    if plan is None:          # the room is the month's figure: the private run log only
        log(f"film judge: the design set does not fit the bound of Rs {most:.0f} (a look is priced Rs {_look_inr():.2f}, Rs {spare:.2f} kept to spare for the last look): nothing is bought", "WARN",
            public="film judge: the design set was not sized (the figures are in the run log)")
        return _stop_design(form, "money: the design set does not fit the room")
    log(f"film judge: the design set is sized - {plan['singles']} looks and {plan['thirds']} third looks at most, priced Rs {plan['priced']:.2f} (and Rs {spare:.2f} to spare for the last look) in a bound of Rs {most:.0f}",
        public="film judge: the design set is sized (its figures are in the run log)")
    plan_calls = plan["singles"] + plan["thirds"]          # the third looks are priced inside the bound from the first look on
    try:
        who_of = lambda i: ("the changed design " if i in {t["id"] for t in dtops} else "a clean top ") + i          # the film's id: the private log only
        runs = [{"addr": {i: ask(address(i), secs, f"pass {p + 1}, the tops", who_of(i)) for i, secs in films.items()},
                 "plants": {i: ask(pth, plen[i], f"pass {p + 1}, the plants", f"plant {i} ({plants[i][0]})") for i, (_k, pth) in enumerate(plants)}} for p in (0, 1)]          # the whole first pass before any of the second
        ls_of = {i: [runs[0]["addr"][i], runs[1]["addr"][i]] for i in films}; pl_of = {i: [runs[0]["plants"][i], runs[1]["plants"][i]] for i in range(len(plants))}
        third = [(ls_of[i], address(i), films[i], who_of(i)) for i in films if third_due(ls_of[i], THIRD_FIELDS["design"])] + [(pl_of[i], plants[i][1], plen[i], f"plant {i} ({plants[i][0]})") for i in pl_of if third_due(pl_of[i], THIRD_FIELDS["design"])]
        plan_calls = calls + len(third)          # what is left to buy is known now: the plan is no longer the most
        for ls, src, secs, who in third: ls.append(ask(src, secs, "the third looks", who))
    except _Money as why: return _stop_design(form, f"money: {why} ({calls} looks made)", spent)
    except _Time as why: return _stop_design(form, f"time: the job's {CLOCK_STOP_S // 60} minutes are up - {why} ({calls} looks made)", spent)
    except _Unread: return _stop_design(form, f"the answers cannot be read ({UNREAD_STOP} in a row)", spent)
    except _Void as v: return _stop_design(form, f"void: the first 3 looks by {v} were void - Google did not read that road ({calls} looks made)", spent)
    said = lambda ls: "; ".join(("third look: " if n == 2 else f"pass {n + 1}: ") + ("void" if a is None else f"{'yes' if a['design_changes'] else 'no'} ({' '.join(scrub(str(a.get('why') or '')).split())[:KEPT_WHY]})") for n, a in enumerate(ls))
    for i in films: log(f"film judge: kept design {i}{' (the changed design)' if i in {t['id'] for t in dtops} else ' (a clean top)'}: {said(ls_of[i])}", public="film judge: the design answers of a top are kept (in the run log)")
    for i, (k, _p) in enumerate(plants): log(f"film judge: kept design plant {i} ({k} on {DESIGN_PLANTS[i][1]}, {DESIGN_PLANTS[i][2]}): {said(pl_of[i])}", public="film judge: the design answers of a plant are kept (in the run log)")
    marks = design_marks([ls_of[t["id"]] for t in dtops], [pl_of[i] for i in sorted(pl_of)], [ls_of[t["id"]] for t in tops]); passed, text = design_verdict(marks)
    return write_design_row(form, "pass" if passed else "fail", text, spent, looks=calls)

def _cli(argv):
    """python -m whatifs.filmjudge calibrate [form [mode]]: mode 'design' = the design-only run (calibrate_design); any other mode, or none, the whole door as ever."""
    form = argv[2] if len(argv) > 2 and argv[2] else "D"
    return calibrate_design(form) if len(argv) > 3 and argv[3] == "design" else calibrate(form)

# ---- THE LIVE JUDGE: one made Short of ours, judged before it may go public (JOB 30 E2 - stage 1's D12; called by publicdoor.sweep on every tick). JOB 36 item 3 (b): it asks THE PUBLISH GATE (publish_rows, then publish_choice), never a score mark ----
LIVE_LOOKS = 2             # the single looks at OUR film: twice, as the proving run looks
LIVE_THIRD = 1             # ... and the ONE third look, bought only when the two differ on a row that counts (third_due)
LIVE_PAIRS = 2 * PUBLISH_TOPS      # the publish gate's pair looks: our film beside each of the first PUBLISH_TOPS tops, in both orders
LIVE_DESIGN = LIVE_LOOKS + 1     # M4 FIX: the design looks a film can buy at most - LIVE_LOOKS, and one third where the two differ (costguard's film_judge line counts them)
LIVE_TRIES = 3             # the paid tries a film gets while a try ends void (a look not read, rows the looks do not settle, a pair look not read); after them nobody looks again (the door's judged days then end its wait: lost and owed)
TRIED = "judge_tried"      # the door's ledger (stage public_door): one row for each paid try that ended void
SEEN = "judge_seen"        # ... and one row with the looks that WERE read when Google went away before the last of them: the next try asks for the rest alone, so nothing is paid twice (24 Dec 2026)
LOST_TRIES = 5             # so many tries that ended in a dropped line or a time-out say nothing about the film (they may be billed, so they end too: judgejob.STARTS is their lid)
def tries_of(fid):
    """The paid tries of this film that count against LIVE_TRIES."""
    from whatifs import publicdoor as PD
    why = [str(PD._ev(r).get("why") or "") for r in PD._rows(fid, TRIED)]; lost = why.count("lost"); return len(why) - min(lost, LOST_TRIES)

LIVE_MARK = "film_judge"   # the looks' cost rows are marked and booked on the Short itself: its own bill (costguard.lines' line film_judge), never the growth allowance
LIVE_WORK = "judge_live_"  # the folder a film's small copy is made in (offline, _fake_pair knows our own made film by it)

def film_verdict(film_id, kind, path=None):
    """(status, evidence) for ONE made film - "pass", "fail" or "void" (not judged: nothing is recorded as a verdict, the film waits). A Short only, of a form
    whose proving run passed at the judge's CURRENT version (publicdoor.judge_ready(form)). The CODE half reads the MASTER - the file at hand, else the copy
    kept in Drive, and only the file whose hash is on the Short's record (release.master) - and a film that fails a code gate fails there, for free. The MODEL
    half is THE PUBLISH GATE (JOB 35 P2 and P3; JOB 36 item 3 b), on its small copy. First its ROWS: LIVE_LOOKS looks, and the ONE third look when the two
    differ on a row that counts, must settle every row of PUBLISH_ROWS a yes (publish_rows; a form with a figure: never 'the figure changes') - a settled no
    fails the film there and no pair look is bought. Then its CHOICE: LIVE_PAIRS pair looks beside the first PUBLISH_TOPS tops of the judge's set, top by top,
    ours shown first and then the top shown first; publish_choice's word is the verdict. Before any look the month's production money must hold the most all
    of them can cost (_worst_inr: a pair look carries our film and the top's first SECONDS seconds). A try that ends void - a look not read, rows the looks
    do not settle (a hold), a pair look not read - is a TRY (TRIED), at most LIVE_TRIES a film: a hold is never a verdict, and never bought again on every
    tick. evidence carries the cut's digest and the judge's version: the door passes that cut alone. Never raises for a film it cannot judge: void, with why.
    JOB 45: M4 is checked on the STILLS, not the film - no design look is asked; the Short's own stills answer (publicdoor.stills_answer) must be pass (a fail
    fails the film, held for a remake; a void or missing one waits, nothing bought), and the pair looks stop once publish_choice's verdict is decided (publicdoor.choice_early)."""
    import shutil
    from whatifs import publicdoor as PD, formats as FMT
    fid, v = str(film_id or ""), version()
    def void(why, **ev):
        log(f"film judge: {fid} is not judged - {scrub(str(why))[:160]}", "WARN", fid, public=f"film judge: {fid} is not judged (the reason is in the run log)")
        return "void", dict(ev, why=scrub(str(why))[:160], version=v)
    if kind == PD.SETFILM: from whatifs import setjudge as SJ; return SJ.verdict(film_id, path)      # the long film of a set has a judge of its own
    if kind != "short": return void("the film judge is proven on Shorts only")
    row = next((r for r in store().rows("Specials") if str(r.get("id") or "") == fid and r.get("kind") == "short"), None)
    if not row: return void("no Short of this id is on record")
    form = str(row.get("format") or ""); ok, why = PD.judge_ready(form)
    if not ok: return void(f"no proven judge for a Short of form {form or '?'} ({why})")
    try:
        from whatifs import release as REL
        p, digest = REL.master(row, path)
    except Exception as e: return void(f"its master could not be had: {e}")
    try: m = measures(p, str(row.get("script") or ""))
    except Exception as e: return void(f"its master could not be measured: {e}", digest=digest)
    try: still = still_time(p)
    except Exception as e: still = None; log(f"film judge: the still time of {fid} was not read: {scrub(str(e))[:120]}", "WARN", fid)
    ev = {"form": form, "digest": digest, "version": v, "measures": dict(m, still_pct=still)}
    from whatifs import storyshort as STY; story = STY.told(row)
    bad = [k for k in held_gates(m) if not story or STY.held(k, m)]      # a story: its length and its end | list 2, row 1: the pace and the still time are recorded and hold nothing (shorts2._still_again cuts a still film once)
    if bad:
        log(f"film judge: {fid} fails the code gates: {', '.join(bad)}", "WARN", fid)
        return "fail", dict(ev, gates=bad, why="code gates: " + ", ".join(bad))
    sa, sev = PD.stills_answer(fid)          # JOB 45 item 2: M4 moved to the stills - the Short's own stills answer (the same figure, one style; shorts2._stills_record), read for free before any look
    if sa == "fail":
        said = " and ".join({"figure": "the figure is not drawn the same", "style": "the pictures are not in one style"}.get(k, k) for k in (sev.get("noes") or ["figure"]))
        log(f"film judge: {fid} fails its stills answer: {said} - held for a remake", "WARN", fid)
        return "fail", dict(ev, stills="fail", remake=True, why=f"the stills: {said} (held for a remake)")
    unseen = sa == "void" and sev.get("judge_looks") is True      # a scene of our stage (scenecut): no look at its stills was bought, the looks below are asked for the figures as well
    if sa != "pass" and not unseen: return void(f"its stills answer is {sa} ({scrub(str(sev.get('why') or 'no answer on record'))[:80]}): it waits", digest=digest)
    ev["stills"] = "not checked" if unseen else "pass"
    tries = tries_of(fid)
    if tries >= LIVE_TRIES: return void(f"{tries} tries ended void: nobody looks again", digest=digest)
    try: tops = [address(t["id"]) for t in load_set()["tops"][:PUBLISH_TOPS]]
    except Exception as e: return void(f"the judge's set could not be read: {e}", digest=digest)
    if len(tops) < PUBLISH_TOPS and not story: return void(f"the judge's set names {len(tops)} tops: the publish gate needs {PUBLISH_TOPS}", digest=digest)
    try:
        from whatifs import governor as G
        most, room = (LIVE_LOOKS + LIVE_THIRD) * _worst_inr(m["length_s"]) + (0 if story else LIVE_PAIRS) * _worst_inr(m["length_s"] + SECONDS), G.production_room_inr()
    except Exception as e: return void(f"the money could not be read: {e}", digest=digest)
    if room < most: return void(f"the money door said no: Rs {most:.2f} for the looks, Rs {room:.0f} of production money left this month", digest=digest)
    figure = bool((FMT.SHORTS.get(form) or {}).get("figure")) and not story or unseen      # a story has several people, or a hero nobody can see: each is held against his own sheet, picture by picture (storypics.look)
    fields = PUBLISH_ROWS + (("same_figure",) if figure else ()); choice = None
    half = PD._ev((PD._rows(fid, SEEN) or [{}])[-1]); half = half["looks"] if half.get("digest") == digest and half.get("version") == v and isinstance(half.get("looks"), list) else []; looks = list(half)
    work = tempfile.mkdtemp(prefix=LIVE_WORK); small = os.path.join(work, f"{fid}.mp4")
    try:
        from whatifs import stranger as ST
        ST.small_copy(p, small)
        with cost_mark(LIVE_MARK):
            for _i in range(len(half), LIVE_LOOKS):
                looks.append(look(small, m["length_s"], episode=fid))
                if looks[-1] is None: break          # a look not read settles nothing: the next is not bought
            if third_due(looks, fields): looks.append(look(small, m["length_s"], episode=fid))
            word, rows = publish_rows(looks, figure)
            if word == "pass" and not story:          # the rows are settled: only now the pair looks are bought - top by top, ours shown first and then the top shown first
                order = [x for t in tops for x in ((small, t, "second"), (t, small, "first"))]
                choice = PD.choice_early(lambda i: _chose(pair_look(order[i][0], order[i][1], episode=fid), order[i][2]))          # JOB 45 item 4: no pair look once publish_choice's verdict is decided; a void one ends it
    except Exception as e: return void(f"the looks could not be made: {type(e).__name__}: {e}", digest=digest)
    finally: shutil.rmtree(work, ignore_errors=True)
    read = [a for a in looks if a is not None]
    ev.update(rows=word, scores=[a.get("score") for a in read], said=[str(a.get("why") or "")[:80] for a in read], opening=[a.get("opening") for a in read])      # 1 Jan 2027: what each look said of the first three seconds is kept; it refuses nothing, a mend uses it (scenemend.again)
    def tried(code, why):          # a try that ended void: counted, so a film nobody can settle is not bought again for ever
        if code in ("transport", "cap") and word == "hold" and choice is None:          # 24 Dec 2026: Google was away or the month's cap was reached: what it refused is not billed and what was read is kept - no try, or an outage gives a finished film up
            from whatifs import judgejob as JJ
            if len(read) > len(half): PD._put(fid, SEEN, "void", {"digest": digest, "version": v, "looks": read})
            JJ.not_looked(fid); return void(f"{why}: " + ("nothing was looked at" if not read else f"{len(read)} of its looks are kept") + ", no try is counted", digest=digest)
        if code == "lost" and choice is None and len(read) > len(half): PD._put(fid, SEEN, "void", {"digest": digest, "version": v, "looks": read})
        PD._put(fid, TRIED, "void", {"why": code, "version": v, "try": tries + 1})
        return void(f"{why}, try {tries + 1} of {LIVE_TRIES}", digest=digest)
    if word == "fail":
        said = ", ".join("the figure changes between shots" if k == "same_figure" else f"{k} is a no" for k in rows)
        log(f"film judge: {fid} fails its rows: {said}", "WARN", fid)
        return "fail", dict(ev, why=("the rows: " + said)[:300])
    if word == "hold":
        if looks[-1] is None: return tried(_VOID["why"] or "unread", f"a look was void ({_VOID['why'] or 'unread'})")
        return tried("unsettled", f"its looks did not settle {', '.join(rows)}")
    if story:          # THE STORY ROAD (the desk's ruling, 23 Dec 2026): no look beside the tops - in the judge's own proving they chose right in 7 of 14; it says only what was seen
        log(f"film judge: {fid} passes (a story: every row a settled yes; no fault found, not compared)", "INFO", fid)
        return "pass", dict(ev, why="no fault found, not compared")
    word, said, asked = choice; ev["chosen"] = said; ev["pair_looks"] = len(asked)
    if word == "hold": return tried(_VOID["why"] or "unread", f"a pair look was void ({_VOID['why'] or 'unread'}; {said} read)")
    if word == "fail":
        log(f"film judge: {fid} fails its choice: beside {PUBLISH_TOPS} tops it won both orders in {said} pairs", "WARN", fid)
        return "fail", dict(ev, why=f"the choice: beside {PUBLISH_TOPS} tops it won both orders in {said} pairs")
    log(f"film judge: {fid} passes (every row a settled yes; beside {PUBLISH_TOPS} tops it won both orders in {said} pairs)", "INFO", fid)
    return "pass", ev

if __name__ == "__main__":      # python -m whatifs.filmjudge calibrate D
    import signal
    from whatifs.cli import _on_stop
    from whatifs.core import flush_costs, flush_log
    signal.signal(signal.SIGTERM, _on_stop); signal.signal(signal.SIGINT, _on_stop)      # a cancel or GitHub's time limit: the spend and the log are written first, as every cli job
    code = 2
    try:
        if len(sys.argv) >= 2 and sys.argv[1] == "calibrate":
            row = _cli(sys.argv); code = 0 if row["status"] == "pass" else 1
            log(f"film judge: the row's evidence: {row['evidence']}", public="film judge: the row is in the ledger (its evidence is in the run log)")      # R5: the Actions log is public
            print(row["status"], json.loads(row["evidence"]).get("run", ""))
        else: print("usage: python -m whatifs.filmjudge calibrate [form]")
    finally: flush_costs(); flush_log()      # the cost rows (core: 6 rows or 45 s) and the run log lines (40) still buffered reach Cost_Log and Run_Log
    sys.exit(code)
