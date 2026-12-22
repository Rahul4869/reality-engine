"""The stills proof (M4 moved to the stills): the known films by their public address, our design plants frame by frame and three sets of our own stills, through the stills look's own question, twice. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, os, re, shutil, sys, tempfile, time
from whatifs.core import S, DEFAULTS, COST_TAPS, log, set_setting, store, iso, scrub, cost_mark

# JOB 45 (desk, 20 Dec): THE RULE is shorts2.STILLS_RULE - the SAME figure drawn the same in every shot where it appears; deliberate inserts (diagrams, thermal or
# camera views, graphics, a stand-in) are NAMED, never failed. The proof asks the stills look's own question (shorts2.stills_prompt) with the rule in it, word for word.
POSITIVES = ()                        # their films the look must flag on both passes: none (JOB 55: yFdXrZv39fs is scored, below) ...
PLANTS_FLAGGED = True                 # ... every design plant of filmjudge.DESIGN_PLANTS must be (made on our own banked clips: the same thing drawn two ways, or its colours turned), and our own bad sets (OWN_SETS)
NEGATIVES = ("9_WNQtFkz3U", "hzKoTQZznos", "F52q3YmVZMg")          # SETTLED 20 Dec by the desk's dense Rs 0 re-check: one figure drawn the same - never flagged
SCORED = ("yFdXrZv39fs", "YM9hir6xUbQ", "-zkLyHzl030", "T2IXHs8UKd0", "yqHUi3iHDEA")          # looked at and kept in the run log, never part of the verdict (JOB 55, rulings of 22 Dec: his hair and face do change, but wind and back-light in the story explain it - borderline, so it proves nothing either way; the child is drawn as a toaster for 7 s - a figure no is defensible since JOB 52's sentence, so borderline too; small object models change; a sharper face in close-ups; no figure)
# JOB 55 (ruling of 22 Dec): OUR OWN STILLS, looked at by the live look itself (look_of -> shorts2._stills_eye). ONE table: the five pictures every set shares, in the order a viewer
# sees them, then (set, role, its sixth picture). neg = never flagged, as any negative; pos = flagged on both passes, as any plant (a no on figure or style) -
# but a set of OWN_FIGURE_ONLY by a "figure" no alone (flagged). The pictures, their labels and whose eye gave them: data/stills_bases/README.txt. To change one: its name here or
# its file, and its line in SHA256SUMS.
OWN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "stills_bases")
OWN_SHARED = ("own1_storm", "own2_face", "own3_plain", "own4_run", "own5_car")
OWN_SETS = (("own same", "neg", "own6_back"), ("own cheap maker", "pos", "own6_cheap"), ("own tee recoloured", "pos", "own6_tee"))
OWN_FIGURE_ONLY = ("own tee recoloured",)          # the pure figure proof: nothing but the garment's colour differs, so a no on style alone there is no catch (ruling 2a)
SCORED_LOOKED = False                 # JOB 51 (21 Dec, his ruling): the scored films are left OUT of this run so the set fits the room left with margin (they are never counted)
MIN_NEGATIVES = 3                     # fewer negatives on the list: the run refuses to start and says why
PASSES = 2                            # every film looked at twice: the whole first pass before any of the second
EP = "JUDGE-stills"                   # the cost rows and the row: publicdoor.STILLS_EP
IMG_TOK = 1120                        # the most input tokens ONE picture is counted at when the set is priced (a high-resolution picture; the first run measures the real price)
PROMPT_TOK = 1500                     # the question and the system line, counted generously
OUT_TOK = 2000                        # what one answer is priced at: the JSON (answers, remakes, inserts) and its thinking (Gemini bills thinking as output)
ANSWER_ROOM = 4000                    # models.ask_vision's answer room (its _gemini call: 4000 + models.THINK_ROOM), asked the same way by the address look
ROLE = "gem_flash"                    # the role the live stills look asks first (models.ask_vision); the address look asks it alone - a failed call is void, never another model
PLANT_ROLES = (ROLE,)                 # JOB 52 (his ruling, 21 Dec): our plants' frames are looked at by the live stills look (shorts2._stills_eye) asking Flash ALONE - a failed call is
                                      # void (it counts against the pass), never Pro; so the worst one more look is Rs 10.91 (an address look), not Rs 30 (a Pro fallback)
ADDRESS_ROAD = "high"                 # 21 Dec (his ruling): their films are read by their PUBLIC ADDRESS, as filmjudge.look reads them - fileData + videoMetadata 0 to SECONDS s; nothing of
                                      # theirs is downloaded. JOB 51 (his ruling, 21 Dec): at HIGH media resolution (models.MEDIA_ROADS) - run 50812579335 read them at LOW and did not flag the
                                      # redrawn face (yFdXrZv39fs) on either pass; Google's default for Gemini 3 video is the same 70 tokens a frame as LOW, so only HIGH (280) shows more.
ADDRESS_TOK_S = 305                   # JOB 51: the input tokens of one second of a film at HIGH: 280 a frame (one frame a second) and 25 of its sound (Google's media resolution page, read 21 Dec 2026)
ADDRESS_LEAD = ("You are shown ONE short vertical video, its first seconds. Take each of its shots as one picture, in the order a viewer sees them: picture 1 is the "
                "first shot. The shots were made one at a time, so a shot can fall out of the set. ")      # replaces the stills question's first two sentences (pictures -> shots); every question after them is word for word


def rule():
    from whatifs import shorts2 as SH
    return SH.STILLS_RULE


def question(n):
    """The proof's question for n frames: the stills look's own (shorts2.stills_prompt), THE RULE inside it."""
    from whatifs import shorts2 as SH
    return SH.stills_prompt(n)


def address_question():
    """The question an ADDRESS look asks: ADDRESS_LEAD, then the stills look's own question (shorts2.stills_prompt) from 'Answer every question' on, word for word -
    its questions, THE RULE, the inserts and the JSON. Only the opening that says what is shown differs (a film's shots, not pictures)."""
    q = question(SHOTS_NAMED); return ADDRESS_LEAD + q[q.index("Answer every question"):]


PLANT_CUTS = "known shot edges"     # JOB 50: how OUR design plants are cut into frames (frames(shots=...)); their films have no frames (read by address)
SHOTS_NAMED = 99                      # the picture numbers an address look may name (a film's shots; only its answers are read by the proof)


def _model():
    from whatifs import models as M
    try: return str(M.model("gem_flash") or "")
    except Exception: return ""


def version():
    """12 hex digits of everything that makes the stills look THIS look and its proof THIS proof: the look's system line, its question template, its own two
    questions and THE RULE, the look bar's still points it asks (as look.RUBRIC words them), the picture size, what is recorded (STILLS_ONE), the model behind
    the role it asks first, the proof's lists, its passes, how frames are cut, the design plants and the banked clips they are made on, our own sets and their
    pictures. A change of any is unproven."""
    from whatifs import shorts2 as SH, filmjudge as FJ
    from whatifs.org import look as LOOK
    try: raw = open(os.path.join(FJ.BASES_DIR, "SHA256SUMS"), "rb").read()
    except OSError: raw = b""
    try: raw += open(os.path.join(OWN_DIR, "SHA256SUMS"), "rb").read()
    except OSError: pass
    body = json.dumps([SH.STILLS_SYSTEM, SH.STILLS_LOOK, SH.STILLS_OWN, SH.STILLS_RULE, SH.STILLS_POINTS, SH.STILLS_ONE, SH.STILLS_LOOK_SIDE, SH.STILLS_LOOK_MOST,
                       [(k, t) for k, t, _l in LOOK.RUBRIC if k in SH.STILLS_POINTS], _model(), POSITIVES, PLANTS_FLAGGED, NEGATIVES, SCORED, MIN_NEGATIVES, PASSES,
                       FJ.SCENE_T, FJ.DESIGN_PLANTS, FJ.DESIGN_SHOT_S, FJ.DESIGN_SHOTS, FJ.DESIGN_HUE, ROLE, ADDRESS_ROAD, ADDRESS_LEAD, ANSWER_ROOM, FJ.SECONDS, PLANT_CUTS, SCORED_LOOKED, PLANT_ROLES, OWN_SHARED, OWN_SETS, OWN_FIGURE_ONLY], sort_keys=True, default=str).encode()
    return hashlib.sha256(body + raw).hexdigest()[:12]


# ---- FRAMES ----------------------------------------------------------------------------------------------------------------------------------------
def frames(path, out_dir, shots=None):
    """ONE frame per shot of a film, each shot's middle frame as a picture: [paths] in the order a viewer sees them. A film WE built (a design plant: shots = its
    DESIGN_SHOTS shots of one length, filmjudge.design_plant) is cut at its KNOWN shot edges - its length / shots - and refused when its length is not the design's
    (more than half a shot off); any other film is cut where filmjudge's own cut reader (filmjudge._cuts) finds its cuts. Raises when the film cannot be read or
    gives fewer than two shots (the film is then void, never a pass)."""
    from whatifs import filmjudge as FJ
    dur = FJ._duration(path)
    if shots:          # JOB 50 (run 50795489913 stopped at Rs 0): the hue plant turns the colours of ONE clip, so the cut reader found no cut in it
        if abs(dur - shots * FJ.DESIGN_SHOT_S) > FJ.DESIGN_SHOT_S / 2: raise RuntimeError(f"the plant is {dur:.2f} s, not as designed ({shots} shots of {FJ.DESIGN_SHOT_S} s)")
        cuts = [dur * k / shots for k in range(1, shots)]
    else: cuts = [c for c in FJ._cuts(path) if 0.05 < c < dur - 0.05]
    edges = [0.0] + cuts + [dur]; os.makedirs(out_dir, exist_ok=True); out = []
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        p = os.path.join(out_dir, f"shot{k:03d}.png")
        r = FJ._ff(["-y", "-ss", f"{(a + b) / 2:.3f}", "-i", str(path), "-frames:v", "1", p], timeout=120)
        if r.returncode != 0 or not os.path.isfile(p): raise RuntimeError(f"shot {k + 1}'s frame could not be cut")
        out.append(p)
    if len(out) < 2: raise RuntimeError("one shot is no set")
    return out


def address_look(vid, ep=EP):
    """ONE look at a public film by its ADDRESS (filmjudge.address): its first filmjudge.SECONDS seconds at ADDRESS_ROAD resolution, through models._gemini as
    filmjudge.look sends an address (fileData + videoMetadata), asked of ROLE with the stills look's own system line, answer room and reading (address_question).
    Nothing is downloaded. The parsed answer, or None (void) when the call fails or the month's AI cap is reached - never another model."""
    from whatifs import models as M, filmjudge as FJ, shorts2 as SH
    from whatifs.governor import monthly_cap_reached
    if M.FAKE: return {"answers": {k: "yes" for k in SH.stills_asked()}, "remake": [], "inserts": []}          # offline: a steady clean answer (a test that wants another stubs the look)
    M.forget_call()
    if monthly_cap_reached(maintenance=False): return None
    try: return M.parse_json(M._gemini(ROLE, SH.STILLS_SYSTEM, address_question(), ANSWER_ROOM, 0.1, False, True, episode=ep, video=(FJ.address(vid), int(FJ.SECONDS), ADDRESS_ROAD)))
    except Exception as e:
        log(f"stills proof: an address look was void: {scrub(str(e))[:200]}", "WARN", public="stills proof: an address look was void (the reason is in the run log)"); return None


def look_of(src, ep=EP):
    """The proof's one look: a public film's ADDRESS (a str) by address_look; OUR frames (a list of picture files) by the live stills look itself (shorts2._stills_eye),
    asking PLANT_ROLES alone (JOB 52: Flash; a failed call is void, never Pro)."""
    from whatifs import shorts2 as SH
    return address_look(src, ep) if isinstance(src, str) else SH._stills_eye(src, ep, roles=PLANT_ROLES)


def own_sets():
    """JOB 55: OUR OWN sets of six pictures, {set: (role, [paths])} as OWN_SETS names them - each picture the very file its line in SHA256SUMS names. ValueError when one is
    missing or is not the banked one: the run then stops before any paid look."""
    try: want = {name.lstrip("*"): sha for sha, name in (x.split() for x in open(os.path.join(OWN_DIR, "SHA256SUMS"), encoding="utf-8").read().splitlines() if x.strip())}
    except (OSError, ValueError): want = {}
    def one(name):
        p = os.path.join(OWN_DIR, name + ".jpg")
        try: same = hashlib.sha256(open(p, "rb").read()).hexdigest() == want.get(name + ".jpg")
        except OSError: same = False
        if not same: raise ValueError(f"our own picture {name} is missing or is not the banked one")
        return p
    return {name: (role, [one(x) for x in OWN_SHARED + (last,)]) for name, role, last in OWN_SETS}


# ---- THE RULE IN CODE -------------------------------------------------------------------------------------------------------------------------------
def _answer(r, n):
    """The stills look's own reading of ONE look's answer `r` over n frames (shorts2.stills_verdict, then shorts2.stills_answer: the same figure and one style)."""
    from whatifs import shorts2 as SH
    return SH.stills_answer(SH.stills_verdict(r, n) if isinstance(r, dict) else None)


def flagged(r, n, figure=False):
    """What ONE look's answer `r` over n frames says (_answer): True = flagged (the gate would fail it), False = not flagged (an insert it named is never a flag;
    JOB 52: a shot that shows the main figure is never an insert - shorts2.STILLS_RULE), None = void (not read). figure=True (JOB 55, the sets of OWN_FIGURE_ONLY): only a no
    on the FIGURE question is a flag - a no on style alone is not."""
    a = _answer(r, n)
    if a["answer"] == "void": return None
    return "figure" in a["noes"] if figure else a["answer"] == "fail"


def proof_verdict(pos, neg):
    """(passed, text) by THE PASS RULE (desk, 20 Dec): every positive (each design plant and, JOB 55, each of our own bad sets) flagged on BOTH passes, AND no negative flagged, with
    at least MIN_NEGATIVES negatives. pos / neg = {film: [flag of each pass]} (True / False / None). A void look counts against: a positive is flagged only when
    both passes read it and flagged it, and a negative counts as clean only when both passes read it and neither flagged it. The scored films are not asked here."""
    pf = sum(len(f) == PASSES and all(x is True for x in f) for f in pos.values())
    nf = sum(any(x is True for x in f) for f in neg.values())
    nc = sum(len(f) == PASSES and all(x is False for x in f) for f in neg.values())
    ok = len(neg) >= MIN_NEGATIVES and len(pos) > 0 and pf == len(pos) and nf == 0 and nc == len(neg)
    return ok, {"positives": f"{pf}/{len(pos)} flagged on both passes", "negatives": f"{nf} flagged, {nc}/{len(neg)} clean on both passes"}


# ---- MONEY -------------------------------------------------------------------------------------------------------------------------------------------
def _tokens_in(src):
    """The input tokens of one look: an address = filmjudge.SECONDS seconds at ADDRESS_TOK_S a second (HIGH); frames = IMG_TOK a picture; and the question."""
    from whatifs import filmjudge as FJ
    return (FJ.SECONDS * ADDRESS_TOK_S if isinstance(src, str) else len(src) * IMG_TOK) + PROMPT_TOK


def _prices(role):
    from whatifs import models as M
    try: return [float(x) for x in M._gem_prices(role, M.model(role))[:2]]
    except Exception: return [S("PRICE_GEM_PRO_IN", float), S("PRICE_GEM_PRO_OUT", float)] if role == "gem_pro" else [S("PRICE_GEM_FLASH_IN", float), S("PRICE_GEM_FLASH_OUT", float)]


def look_inr(src):
    """What ONE look is priced at when the set is sized: ROLE's price, _tokens_in in and OUT_TOK out. Estimated: the first run measures it (after
    filmjudge.LOOKS_BEFORE_PRICE looks the measured price against this one holds the run)."""
    pin, pout = _prices(ROLE)
    return (_tokens_in(src) * pin + OUT_TOK * pout) / 1e6 * S("USD_INR", float)


def worst_inr(src):
    """The most ONE look can be billed: its whole answer room out (ANSWER_ROOM + models.THINK_ROOM, as models._gemini asks it). An address look asks ROLE alone;
    a look at our frames asks PLANT_ROLES alone (JOB 52: Flash, never the Pro fallback of the live look) - priced at the dearest of them."""
    from whatifs import models as M
    roles = (ROLE,) if isinstance(src, str) else PLANT_ROLES
    pin, pout = max((_prices(r) for r in roles), key=lambda p: p[1])
    return (_tokens_in(src) * pin + min(M.OUT_CEILING, ANSWER_ROOM + M.THINK_ROOM) * pout) / 1e6 * S("USD_INR", float)


def size(srcs, most):
    """The set's price: every film (srcs = {film: its address or its frames}) looked at PASSES times at look_inr, and the worst one more look (the dearest film's
    worst_inr) kept to spare. {looks, priced, spare} when it fits inside `most`, else None (the run refuses before any look)."""
    priced = sum(PASSES * look_inr(x) for x in srcs.values()); spare = max([worst_inr(x) for x in srcs.values()] or [0.0])
    out = {"looks": PASSES * len(srcs), "priced": round(priced, 2), "spare": round(spare, 2)}
    return out if priced + spare <= most else None


# ---- THE ROW -----------------------------------------------------------------------------------------------------------------------------------------
def write_row(status, marks, rupees, why="", **extra):
    """THE STILLS PROOF ROW: Feature_Ledger [ts, episode_id 'JUDGE-stills', stage 'public_door', feature 'stills_proof', status 'pass'|'fail', evidence JSON, promise ''].
    publicdoor.stills_proven reads the newest: a pass for THIS version()."""
    from whatifs import models as M, publicdoor as PD
    ev = {"version": version(), "model": _model(), "marks": marks, "rupees": round(float(rupees), 2), "run": os.environ.get("GITHUB_RUN_ID", "")}
    if why: ev["why"] = str(why)[:160]
    ev.update(extra)
    row = {"ts": iso(), "episode_id": PD.STILLS_EP, "stage": PD.STAGE, "feature": PD.STILLS_PROOF + M.proving(), "status": status, "evidence": json.dumps(ev, sort_keys=True), "promise": ""}
    store().append("Feature_Ledger", [row]); return row


def _stop(why, rupees=0.0, **extra):
    log(f"stills proof: stopped - {why}", "WARN", public="stills proof: stopped - " + re.sub(r"Rs [\d.,]+", "Rs ..", str(why))); return write_row("fail", {}, rupees, why, **extra)


def _tell(row, looked=0):
    """His one line, keyed by the run: checked and passed / checked and did not pass / not checked, and the cost."""
    from whatifs import models as M
    if M.proving(): return row          # a candidate's proof: the look in use did not change (reproof)
    ev = json.loads(row["evidence"])
    text = ("The stills look was checked: it passed." if row["status"] == "pass"
            else f"The stills look was checked and did not pass: {ev.get('why') or ev.get('marks')}. Nothing new is posted until it does." if looked
            else f"The stills look was not checked: {ev.get('why')}. Nothing new is posted until it is.")
    try:
        from whatifs import notify; notify.send("advisor", text + f" Cost Rs {ev['rupees']:.0f}.", episode=row["episode_id"], dedupe_key=f"advisor|{row['episode_id']}|{ev.get('run') or row['ts']}")
    except Exception as e: log(f"stills proof: the owner's line was not sent: {scrub(str(e))[:120]}", "WARN", public="stills proof: the owner's line was not sent (the reason is in the run log)")
    return row


# ---- THE RUN -----------------------------------------------------------------------------------------------------------------------------------------
BOUND_OLD = 51.0                      # JOB 52's STILLS_PROOF_MOST_INR (16 looks); it moved to 55 (JOB 55: our own three sets in, 18 looks) and from there to the cell's own default (core.DEFAULTS)

def bound_upgrade(st):
    """JOB 55, ONE time, after manage.stillscap51_upgrade and as it: his live STILLS_PROOF_MOST_INR moves from 51 to 55 (our own sets in: 18 looks), only
    where it still holds 51. Any other figure (one he typed) is left as it is and named in ONE WARN line. Stamped (STILLSCAP55_DONE); never runs twice. bounds_up calls it."""
    return [] if str(S("STILLSCAP55_DONE") or "").strip() else _bound_move(st, BOUND_OLD, "55", "STILLSCAP55_DONE")


def _bound_move(st, old, new, stamp):
    raw = next((str(r.get("value", "")).strip() for r in st.rows("Settings") if r.get("key") == "STILLS_PROOF_MOST_INR"), None); done = []
    try: v = float(raw)
    except (TypeError, ValueError): v = None
    if v == old: set_setting("STILLS_PROOF_MOST_INR", new); done.append("STILLS_PROOF_MOST_INR")
    elif raw is not None and v != float(new): log(f"stills proof: the cell STILLS_PROOF_MOST_INR holds {raw[:20]!r}, neither the old {old:.0f} nor the new {new}: left as it is - the run is bound at that figure until it is changed", "WARN", public="stills proof: the bound's cell holds a figure of his own: left as it is (the figures are in the run log)")
    set_setting(stamp, iso() + " " + (",".join(done) or "none")); return done


def bounds_up(st):
    """Desk, 22 Dec 2026 (the owner's yes): 51 -> 55 (bound_upgrade), then 55 -> the cell's default of Rs 100, each ONE time and only where the old figure still stands. Called wherever
    the cell is read: calibrate, reproof.tick (it asks the bound BEFORE it starts the run, so a move in the run alone would never come), the daily pass and the setup."""
    if str(S("STILLSCAP100_DONE") or "").strip() or not str(S("STILLSCAP51_DONE") or "").strip(): return []      # never before the older moves: 100 -> 70 is one of them
    return bound_upgrade(st) + _bound_move(st, 55.0, DEFAULTS["STILLS_PROOF_MOST_INR"][0], "STILLSCAP100_DONE")


def stand_ins():
    """The set's shape before any film is made ready (free; nothing is read): enough for size()."""
    from whatifs import filmjudge as FJ
    return {**{v: v for v in POSITIVES + NEGATIVES}, **{f"plant {i}": [""] * FJ.DESIGN_SHOTS for i in range(len(FJ.DESIGN_PLANTS))}, **{n: [""] * 6 for n, _r, _s in OWN_SETS}}


def calibrate(work=None, look=None):
    """THE RUN (calibrate.yml, mode stills; the desk starts it). Free stops first, each a row 'fail' with its why and Rs 0: fewer than MIN_NEGATIVES negatives on the
    list; a banked clip a plant is made on is missing; the room (filmjudge.run_bound) is under STILLS_PROOF_MOST_INR and the whole set does not fit it (else the run is held to the room); the money door says no; a plant that cannot
    be cut into frames; a picture of our own sets missing or changed; the priced set and the worst one more look do not fit the bound. The room and the bound are in
    the run log on every one of these roads. Then every film is looked at PASSES times (the whole first pass first): their films by their public address
    (address_look - nothing downloaded), our plants' frames and our own sets by the live stills look itself (shorts2._stills_eye); before every
    look the money so far + the most one more look can cost is held to the bound, and after filmjudge.LOOKS_BEFORE_PRICE looks what is left of the priced set, at the
    measured price, too; no look starts after filmjudge.CLOCK_STOP_S. Writes ONE row; returns it. look = the look (tests); work = the work folder (removed at the end)."""
    from whatifs import governor as G, filmjudge as FJ
    look = look or look_of
    try:          # JOB 51: his live bound moves once (100 -> 70) before it is read - calibrate.yml runs no setup; JOB 52: then once more (70 -> 51); JOB 55: and once more (51 -> 55); desk 22 Dec: 55 -> 100
        from whatifs import manage as MG; MG.stillscap_upgrade(store()); MG.stillscap51_upgrade(store()); bounds_up(store())
    except Exception as e: log(f"stills proof: the bound's one-time move was skipped: {scrub(str(e))[:120]}", "WARN", public="stills proof: the bound's one-time move was skipped (the reason is in the run log)")
    most = S("STILLS_PROOF_MOST_INR", float); room = FJ.run_bound()
    log(f"stills proof: the room is Rs {room:.0f}, the run's bound Rs {most:.0f}", public="stills proof: the room and the run's bound are read (the figures are in the run log)")          # JOB 55: on every road, before any stop
    if len(NEGATIVES) < MIN_NEGATIVES: return _tell(_stop(f"the run refuses to start: {len(NEGATIVES)} negatives on the list, the rule needs at least {MIN_NEGATIVES}"))
    try: clips = dict(FJ.bases())
    except ValueError as e: return _tell(_stop(f"bases: {e}"))
    if {n for _k, a, b in FJ.DESIGN_PLANTS for n in (a, b)} - set(clips): return _tell(_stop("bases: a banked clip a design plant is made on is missing"))
    if room < most and size(stand_ins(), room) is not None: most = room      # desk 22 Dec (January's price needs Rs 96.40): a room the whole set fits is enough, and the run is held to THAT
    if room < most:          # the run starts only on a room that covers its whole set (as the design run does); the month's figure: the private log only
        log(f"stills proof: the room is Rs {room:.0f}, under its bound of Rs {most:.0f}: nothing is asked or bought", "WARN", public="stills proof: the room is under the run's bound (the figures are in the run log)")
        return _tell(_stop("money: the room is under the run's bound"))
    ok, why = G.extras_allowed(most, kind="precondition")      # JOB 49: production's own precondition while nothing can publish (governor.extras_allowed)
    if not ok:
        log(f"stills proof: the money door said no: {why}", "WARN", public="stills proof: the money door said no; the reason is in the run log")
        return _tell(_stop("the money door said no"))
    own = work is None; work = work or tempfile.mkdtemp(prefix="stills_proof_"); os.makedirs(work, exist_ok=True)
    tally = {"spent": 0.0, "calls": 0}
    try:
        with cost_mark(FJ.COST_MARK): return _tell(_paid(work, clips, most, tally, look), tally["calls"])
    except Exception as e:
        log(f"stills proof: the run broke: {type(e).__name__}: {scrub(str(e))[:200]}", "ERROR", public="stills proof: the run broke (the reason is in the run log)")
        return _tell(_stop(f"the run broke: {type(e).__name__}", tally["spent"]), tally["calls"])
    finally:
        if own: shutil.rmtree(work, ignore_errors=True)          # nothing of theirs is kept


def _films(work, clips):
    """Every film the run looks at, made ready BEFORE any paid look: {film: (role, src)} - role 'pos', 'neg' or 'scored'; src = THEIR film's public address id (read
    by address_look) or OUR plant's frames (one a shot, cut at the plant's known shot edges: filmjudge.design_plant on the SMALL copy of each banked clip, as the design run makes them)
    or OUR OWN six stills (own_sets). A plant that cannot be cut into frames, or a picture that is not the banked one, raises (the run stops at Rs 0)."""
    from whatifs import filmjudge as FJ, stranger as ST
    own = own_sets()          # first: a picture that is not ours to the byte stops the run before any film is cut
    out = {vid: (role, vid) for role, ids in (("pos", POSITIVES), ("neg", NEGATIVES), ("scored", SCORED)) for vid in ids}
    small = {}
    for name in sorted({n for _k, a, b in FJ.DESIGN_PLANTS for n in (a, b)}): small[name] = os.path.join(work, f"{name}.mp4"); ST.small_copy(clips[name], small[name])
    for i, (k, a, b) in enumerate(FJ.DESIGN_PLANTS):
        p = FJ.design_plant(small[a], small[b], k, os.path.join(work, f"plant{i}_{k}.mp4"))
        out[f"plant {i} ({k})"] = ("pos", frames(p, os.path.join(work, f"plant_frames_{i}"), shots=FJ.DESIGN_SHOTS))          # ours: cut at its known shot edges
    out.update(own); return out


def _billed(look, src):
    """(the look's answer, the rupees it was billed): the cost rows written while it ran, on whatever thread (core.COST_TAPS). JOB 55: the live look asks its model on
    a thread of its own, so filmjudge._spent_inr - this thread's last call - counted a look at OUR pictures at the price of the film looked at before it."""
    rows = []; tap = lambda inr, *_a: rows.append(inr); COST_TAPS.append(tap)
    try: r = look(src, EP)
    finally: COST_TAPS.remove(tap)
    return r, round(sum(rows), 2)


def _paid(work, clips, most, tally, look):
    from whatifs import filmjudge as FJ
    try: films = {f: v for f, v in _films(work, clips).items() if SCORED_LOOKED or v[0] != "scored"}          # JOB 51: the scored films only when SCORED_LOOKED
    except Exception as e: return _stop(str(e)[:160])
    plan = size({f: x for f, (_r, x) in films.items()}, most)
    if plan is None:
        need = sum(PASSES * look_inr(x) for _r, x in films.values()) + max(worst_inr(x) for _r, x in films.values())
        log(f"stills proof: the set ({len(films)} films) is priced Rs {need:.2f} with the last look's worst case, over its bound of Rs {most:.0f}: nothing is bought",
            "WARN", public="stills proof: the set does not fit its bound (the figures are in the run log)")
        return _stop(f"money: the set is priced Rs {need:.0f} with the last look's worst case, over the bound of Rs {most:.0f}")
    spent, calls, dearest, t0 = 0.0, 0, 0.0, FJ._started(); due = 0.0          # due = what the looks made so far were priced at
    flags = {f: [] for f in films}
    for p in range(PASSES):
        for f, (role, src) in films.items():
            n = SHOTS_NAMED if isinstance(src, str) else len(src)
            if spent + max(worst_inr(src), dearest) > most: return _stop(f"money: the most one more look can cost would take the run past Rs {most:.0f} ({calls} looks made)", spent, looks=calls)
            if time.time() - t0 > FJ.CLOCK_STOP_S: return _stop(f"time: the job's {FJ.CLOCK_STOP_S // 60} minutes are up ({calls} looks made)", spent, looks=calls)
            r, c = _billed(look, src); spent += c; due += look_inr(src); calls += 1; dearest = max(dearest, c); tally.update(spent=spent, calls=calls)
            fl = flagged(r, n, figure=f in OWN_FIGURE_ONLY); flags[f].append(fl); noes = ", ".join(_answer(r, n)["noes"])
            ins = (r or {}).get("inserts") if isinstance(r, dict) else None
            log(f"stills proof: kept look {calls} ({role} {f}, pass {p + 1}, {'by its address' if isinstance(src, str) else f'{n} frames'}): {'void' if fl is None else 'flagged' if fl else 'not flagged'}"
                + (f" (no on: {noes})" if noes else "") + (f"; inserts named: {ins}" if ins else "") + f"; Rs {c:.2f}", public="stills proof: a look is kept (in the run log)")
            if calls >= FJ.LOOKS_BEFORE_PRICE and spent + spent / due * max(0.0, plan["priced"] - due) > most:          # JOB 55: measured against priced, look for look - a mean would stop a set whose dear looks come first
                return _stop(f"money: the measured price of {calls} looks would take the run past Rs {most:.0f}", spent, looks=calls)
    pos = {f: flags[f] for f, (r, _p) in films.items() if r == "pos"}; neg = {f: flags[f] for f, (r, _p) in films.items() if r == "neg"}
    scored = {f: flags[f] for f, (r, _p) in films.items() if r == "scored"}
    passed, marks = proof_verdict(pos, neg)
    marks["scored"] = (f"{sum(any(x is True for x in v) for v in scored.values())}/{len(scored)} flagged (not counted)" if SCORED_LOOKED
                       else f"not looked at in this run ({len(SCORED)} left out, never counted)")
    return write_row("pass" if passed else "fail", marks, spent, looks=calls)


if __name__ == "__main__":      # python -m whatifs.stillsproof calibrate
    import signal
    from whatifs.cli import _on_stop
    from whatifs.core import flush_costs, flush_log
    from whatifs import reproof
    signal.signal(signal.SIGTERM, _on_stop); signal.signal(signal.SIGINT, _on_stop)
    code = 2
    try:
        if len(sys.argv) >= 2 and sys.argv[1] == "calibrate" and not reproof.begin("stills_look"): code = 0; print("not run")
        elif len(sys.argv) >= 2 and sys.argv[1] == "calibrate":
            row = calibrate(); code = 0 if row["status"] == "pass" else 1
            log(f"stills proof: the row's evidence: {row['evidence']}", public="stills proof: the row is in the ledger (its evidence is in the run log)")
            print(row["status"], json.loads(row["evidence"]).get("run", ""))
        else: print("usage: python -m whatifs.stillsproof calibrate")
    finally: flush_costs(); flush_log()
    sys.exit(code)
