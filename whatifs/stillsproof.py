"""The stills proof (M4 moved to the stills): one frame per shot of the known films, side by side, through the stills look's own question, twice. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, sys, tempfile, time
from whatifs.core import S, log, store, iso, scrub, cost_mark

# JOB 45 (desk, 20 Dec): THE RULE is shorts2.STILLS_RULE - the SAME figure drawn the same in every shot where it appears; deliberate inserts (diagrams, thermal or
# camera views, graphics, a stand-in) are NAMED, never failed. The proof asks the stills look's own question (shorts2.stills_prompt) with the rule in it, word for word.
POSITIVES = ("yFdXrZv39fs",)          # the man's face and hair redrawn shot to shot: the look must flag it on both passes ...
PLANTS_FLAGGED = True                 # ... and every design plant of filmjudge.DESIGN_PLANTS (made on our own banked clips: the same thing drawn two ways, or its colours turned)
NEGATIVES = ("9_WNQtFkz3U", "hzKoTQZznos", "F52q3YmVZMg", "YM9hir6xUbQ")          # SETTLED 20 Dec by the desk's dense Rs 0 re-check: one figure drawn the same - never flagged
SCORED = ("-zkLyHzl030", "T2IXHs8UKd0", "yqHUi3iHDEA")          # looked at and kept in the run log, never part of the verdict (small object models change; a sharper face in close-ups; no figure)
MIN_NEGATIVES = 3                     # fewer negatives on the list: the run refuses to start and says why
PASSES = 2                            # every film looked at twice: the whole first pass before any of the second
EP = "JUDGE-stills"                   # the cost rows and the row: publicdoor.STILLS_EP
IMG_TOK = 1120                        # the most input tokens ONE picture is counted at when the set is priced (a high-resolution picture; the first run measures the real price)
PROMPT_TOK = 1500                     # the question and the system line, counted generously
OUT_TOK = 600                         # what one answer is priced at (the JSON of answers, the remakes, the inserts)
OUT_MOST = 4000                       # ... and the most it can be billed: models.ask_vision's own answer room
FETCH_TIMEOUT_S = 240                 # one film's fetch by its public address
FRAME_SIDE = 768                      # shorts2.STILLS_LOOK_SIDE: the copy the look is shown (it makes the copy itself)


def rule():
    from whatifs import shorts2 as SH
    return SH.STILLS_RULE


def question(n):
    """The proof's question for n frames: the stills look's own (shorts2.stills_prompt), THE RULE inside it."""
    from whatifs import shorts2 as SH
    return SH.stills_prompt(n)


def _model():
    from whatifs import models as M
    try: return str(M.model("gem_flash") or "")
    except Exception: return ""


def version():
    """12 hex digits of everything that makes the stills look THIS look and its proof THIS proof: the look's system line, its question template, its own two
    questions and THE RULE, the look bar's still points it asks (as look.RUBRIC words them), the picture size, what is recorded (STILLS_ONE), the model behind
    the role it asks first, the proof's lists, its passes, how frames are cut, the design plants and the banked clips they are made on. A change of any is unproven."""
    from whatifs import shorts2 as SH, filmjudge as FJ
    from whatifs.org import look as LOOK
    try: raw = open(os.path.join(FJ.BASES_DIR, "SHA256SUMS"), "rb").read()
    except OSError: raw = b""
    body = json.dumps([SH.STILLS_SYSTEM, SH.STILLS_LOOK, SH.STILLS_OWN, SH.STILLS_RULE, SH.STILLS_POINTS, SH.STILLS_ONE, SH.STILLS_LOOK_SIDE, SH.STILLS_LOOK_MOST,
                       [(k, t) for k, t, _l in LOOK.RUBRIC if k in SH.STILLS_POINTS], _model(), POSITIVES, PLANTS_FLAGGED, NEGATIVES, SCORED, MIN_NEGATIVES, PASSES,
                       FJ.SCENE_T, FJ.DESIGN_PLANTS, FJ.DESIGN_SHOT_S, FJ.DESIGN_SHOTS, FJ.DESIGN_HUE], sort_keys=True, default=str).encode()
    return hashlib.sha256(body + raw).hexdigest()[:12]


# ---- FRAMES ----------------------------------------------------------------------------------------------------------------------------------------
def frames(path, out_dir):
    """ONE frame per shot of a film: the shots as filmjudge reads them (its own cut reader, filmjudge._cuts), each shot's middle frame as a picture. [paths]
    in the order a viewer sees them. Raises when the film cannot be read (the film is then void, never a pass)."""
    from whatifs import filmjudge as FJ
    dur = FJ._duration(path); cuts = [c for c in FJ._cuts(path) if 0.05 < c < dur - 0.05]
    edges = [0.0] + cuts + [dur]; os.makedirs(out_dir, exist_ok=True); out = []
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        p = os.path.join(out_dir, f"shot{k:03d}.png")
        r = FJ._ff(["-y", "-ss", f"{(a + b) / 2:.3f}", "-i", str(path), "-frames:v", "1", p], timeout=120)
        if r.returncode != 0 or not os.path.isfile(p): raise RuntimeError(f"shot {k + 1}'s frame could not be cut")
        out.append(p)
    if len(out) < 2: raise RuntimeError("one shot is no set")
    return out


def fetch(vid, seconds, out):
    """A public film's first `seconds` seconds by its public address, into the run's own work folder - for its frames only: nothing of theirs is kept (the
    folder is removed when the run ends) and nothing is uploaded. Uses the yt-dlp tool calibrate.yml installs for this mode alone; raises when it cannot."""
    from whatifs import filmjudge as FJ
    cmd = [sys.executable, "-m", "yt_dlp", "-q", "--no-playlist", "--no-warnings", "-f", "worst[ext=mp4][height>=360]/worst[ext=mp4]/worst",
           "--download-sections", f"*0-{int(seconds)}", "-o", str(out), FJ.address(vid)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=FETCH_TIMEOUT_S)
    if r.returncode != 0 or not os.path.isfile(out): raise RuntimeError(f"the film could not be fetched (yt-dlp {r.returncode}): {scrub(r.stderr)[-160:]}")
    return out


# ---- THE RULE IN CODE -------------------------------------------------------------------------------------------------------------------------------
def flagged(r, n):
    """What ONE look's answer `r` over n frames says under the stills look's own reading (shorts2.stills_verdict, then shorts2.stills_answer: the same figure
    and one style): True = flagged (the gate would fail it), False = not flagged (an insert it named is never a flag), None = void (not read)."""
    from whatifs import shorts2 as SH
    if not isinstance(r, dict): return None
    a = SH.stills_answer(SH.stills_verdict(r, n))["answer"]
    return None if a == "void" else a == "fail"


def proof_verdict(pos, neg):
    """(passed, text) by THE PASS RULE (desk, 20 Dec): every positive (yFdXrZv39fs and each design plant) flagged on BOTH passes, AND no negative flagged, with
    at least MIN_NEGATIVES negatives. pos / neg = {film: [flag of each pass]} (True / False / None). A void look counts against: a positive is flagged only when
    both passes read it and flagged it, and a negative counts as clean only when both passes read it and neither flagged it. The scored films are not asked here."""
    pf = sum(len(f) == PASSES and all(x is True for x in f) for f in pos.values())
    nf = sum(any(x is True for x in f) for f in neg.values())
    nc = sum(len(f) == PASSES and all(x is False for x in f) for f in neg.values())
    ok = len(neg) >= MIN_NEGATIVES and len(pos) > 0 and pf == len(pos) and nf == 0 and nc == len(neg)
    return ok, {"positives": f"{pf}/{len(pos)} flagged on both passes", "negatives": f"{nf} flagged, {nc}/{len(neg)} clean on both passes"}


# ---- MONEY -------------------------------------------------------------------------------------------------------------------------------------------
def look_inr(n):
    """What ONE look at n frames is priced at when the set is sized: the role the look asks first (gem_flash), n pictures at IMG_TOK and the question in,
    OUT_TOK out. Estimated: the first run measures it (after filmjudge.LOOKS_BEFORE_PRICE looks the measured price holds the run)."""
    return ((n * IMG_TOK + PROMPT_TOK) * S("PRICE_GEM_FLASH_IN", float) + OUT_TOK * S("PRICE_GEM_FLASH_OUT", float)) / 1e6 * S("USD_INR", float)


def worst_inr(n):
    """The most ONE look at n frames can be billed: at the strongest role models.ask_vision may fall back to (the Pro cells), its whole answer room out."""
    return ((n * IMG_TOK + PROMPT_TOK) * S("PRICE_GEM_PRO_IN", float) + OUT_MOST * S("PRICE_GEM_PRO_OUT", float)) / 1e6 * S("USD_INR", float)


def size(counts, most):
    """The set's price: every film (counts = {film: frames}) looked at PASSES times at look_inr, and the worst one more look (the dearest film's worst_inr) kept to
    spare. {looks, priced, spare} when it fits inside `most`, else None (the run refuses before any look)."""
    priced = sum(PASSES * look_inr(n) for n in counts.values()); spare = max([worst_inr(n) for n in counts.values()] or [0.0])
    out = {"looks": PASSES * len(counts), "priced": round(priced, 2), "spare": round(spare, 2)}
    return out if priced + spare <= most else None


# ---- THE ROW -----------------------------------------------------------------------------------------------------------------------------------------
def write_row(status, marks, rupees, why="", **extra):
    """THE STILLS PROOF ROW: Feature_Ledger [ts, episode_id 'JUDGE-stills', stage 'public_door', feature 'stills_proof', status 'pass'|'fail', evidence JSON, promise ''].
    publicdoor.stills_proven reads the newest: a pass for THIS version()."""
    from whatifs import publicdoor as PD
    ev = {"version": version(), "model": _model(), "marks": marks, "rupees": round(float(rupees), 2), "run": os.environ.get("GITHUB_RUN_ID", "")}
    if why: ev["why"] = str(why)[:160]
    ev.update(extra)
    row = {"ts": iso(), "episode_id": PD.STILLS_EP, "stage": PD.STAGE, "feature": PD.STILLS_PROOF, "status": status, "evidence": json.dumps(ev, sort_keys=True), "promise": ""}
    store().append("Feature_Ledger", [row]); return row


def _stop(why, rupees=0.0, **extra):
    log(f"stills proof: stopped - {why}", "WARN"); return write_row("fail", {}, rupees, why, **extra)


def _tell(row, looked=0):
    """His one line, keyed by the run: checked and passed / checked and did not pass / not checked, and the cost."""
    ev = json.loads(row["evidence"])
    text = ("The stills look was checked: it passed." if row["status"] == "pass"
            else f"The stills look was checked and did not pass: {ev.get('why') or ev.get('marks')}. Nothing new is posted until it does." if looked
            else f"The stills look was not checked: {ev.get('why')}. Nothing new is posted until it is.")
    try:
        from whatifs import notify; notify.send("advisor", text + f" Cost Rs {ev['rupees']:.0f}.", episode=row["episode_id"], dedupe_key=f"advisor|{row['episode_id']}|{ev.get('run') or row['ts']}")
    except Exception as e: log(f"stills proof: the owner's line was not sent: {scrub(str(e))[:120]}", "WARN", public="stills proof: the owner's line was not sent (the reason is in the run log)")
    return row


# ---- THE RUN -----------------------------------------------------------------------------------------------------------------------------------------
def calibrate(work=None, look=None):
    """THE RUN (calibrate.yml, mode stills; the desk starts it). Free stops first, each a row 'fail' with its why and Rs 0: fewer than MIN_NEGATIVES negatives on the
    list; a banked clip a plant is made on is missing; the room (filmjudge.run_bound) is under STILLS_PROOF_MOST_INR; the money door says no; a positive or a
    negative that cannot be fetched or cut into frames; the priced set and the worst one more look do not fit the bound. Then every film's frames are looked at
    PASSES times (the whole first pass first) by the stills look itself (shorts2._stills_eye); before every look the money so far + the most one more look can cost
    is held to the bound, and after filmjudge.LOOKS_BEFORE_PRICE looks the measured price x the looks left too; no look starts after filmjudge.CLOCK_STOP_S.
    Writes ONE row; returns it. look = the look (tests); work = the work folder (removed at the end, with every fetched film)."""
    from whatifs import governor as G, filmjudge as FJ, shorts2 as SH, stranger as ST
    look = look or SH._stills_eye
    if len(NEGATIVES) < MIN_NEGATIVES: return _tell(_stop(f"the run refuses to start: {len(NEGATIVES)} negatives on the list, the rule needs at least {MIN_NEGATIVES}"))
    try: clips = dict(FJ.bases())
    except ValueError as e: return _tell(_stop(f"bases: {e}"))
    if {n for _k, a, b in FJ.DESIGN_PLANTS for n in (a, b)} - set(clips): return _tell(_stop("bases: a banked clip a design plant is made on is missing"))
    most = S("STILLS_PROOF_MOST_INR", float); room = FJ.run_bound()
    if room < most:          # the run starts only on a room that covers its whole bound (as the design run does); the month's figure: the private log only
        log(f"stills proof: the room is Rs {room:.0f}, under its bound of Rs {most:.0f}: nothing is asked or bought", "WARN", public="stills proof: the room is under the run's bound (the figures are in the run log)")
        return _tell(_stop("money: the room is under the run's bound"))
    ok, why = G.extras_allowed(most, kind="extra")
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
    """Every film's frames, made BEFORE any paid look: {film: (role, [frame paths])} - role 'pos', 'neg' or 'scored'. The plants are made on the SMALL copy of each
    banked clip, as the design run makes them. A positive or a negative that cannot be had raises (the run stops at Rs 0); a scored film that cannot is left out."""
    from whatifs import filmjudge as FJ, stranger as ST
    long_ids = {t.get("id") for t in (FJ.load_set().get("design_tops") or [])}
    out = {}
    for role, ids in (("pos", POSITIVES), ("neg", NEGATIVES), ("scored", SCORED)):
        for vid in ids:
            try:
                f = fetch(vid, FJ.LONG_SECONDS if vid in long_ids else FJ.SECONDS, os.path.join(work, f"film_{len(out)}.mp4"))
                out[vid] = (role, frames(f, os.path.join(work, f"frames_{len(out)}")))
            except Exception as e:
                log(f"stills proof: {vid} could not be had: {scrub(str(e))[:160]}", "WARN", public="stills proof: a film could not be had (the reason is in the run log)")
                if role != "scored": raise RuntimeError(f"a {'positive' if role == 'pos' else 'negative'} film could not be fetched or cut into frames")
    small = {}
    for name in sorted({n for _k, a, b in FJ.DESIGN_PLANTS for n in (a, b)}): small[name] = os.path.join(work, f"{name}.mp4"); ST.small_copy(clips[name], small[name])
    for i, (k, a, b) in enumerate(FJ.DESIGN_PLANTS):
        p = FJ.design_plant(small[a], small[b], k, os.path.join(work, f"plant{i}_{k}.mp4"))
        out[f"plant {i} ({k})"] = ("pos", frames(p, os.path.join(work, f"plant_frames_{i}")))
    return out


def _paid(work, clips, most, tally, look):
    from whatifs import filmjudge as FJ
    try: films = _films(work, clips)
    except Exception as e: return _stop(str(e)[:160])
    plan = size({f: len(p) for f, (_r, p) in films.items()}, most)
    if plan is None:
        need = sum(PASSES * look_inr(len(p)) for _r, p in films.values()) + max(worst_inr(len(p)) for _r, p in films.values())
        log(f"stills proof: the set ({len(films)} films, {sum(len(p) for _r, p in films.values())} frames) is priced Rs {need:.2f} with the last look's worst case, over its bound of Rs {most:.0f}: nothing is bought",
            "WARN", public="stills proof: the set does not fit its bound (the figures are in the run log)")
        return _stop(f"money: the set is priced Rs {need:.0f} with the last look's worst case, over the bound of Rs {most:.0f}")
    spent, calls, dearest, t0 = 0.0, 0, 0.0, FJ._started(); plan_calls = plan["looks"]
    flags = {f: [] for f in films}
    for p in range(PASSES):
        for f, (role, paths) in films.items():
            n = len(paths)
            if spent + max(worst_inr(n), dearest) > most: return _stop(f"money: the most one more look can cost would take the run past Rs {most:.0f} ({calls} looks made)", spent, looks=calls)
            if time.time() - t0 > FJ.CLOCK_STOP_S: return _stop(f"time: the job's {FJ.CLOCK_STOP_S // 60} minutes are up ({calls} looks made)", spent, looks=calls)
            r = look(paths, EP); c = FJ._spent_inr(); spent += c; calls += 1; dearest = max(dearest, c); tally.update(spent=spent, calls=calls)
            fl = flagged(r, n); flags[f].append(fl)
            ins = (r or {}).get("inserts") if isinstance(r, dict) else None
            log(f"stills proof: kept look {calls} ({role} {f}, pass {p + 1}, {n} frames): {'void' if fl is None else 'flagged' if fl else 'not flagged'}"
                + (f"; inserts named: {ins}" if ins else "") + f"; Rs {c:.2f}", public="stills proof: a look is kept (in the run log)")
            if calls >= FJ.LOOKS_BEFORE_PRICE and spent + (spent / calls) * max(0, plan_calls - calls) > most:
                return _stop(f"money: the measured price of {calls} looks would take the run past Rs {most:.0f}", spent, looks=calls)
    pos = {f: flags[f] for f, (r, _p) in films.items() if r == "pos"}; neg = {f: flags[f] for f, (r, _p) in films.items() if r == "neg"}
    scored = {f: flags[f] for f, (r, _p) in films.items() if r == "scored"}
    passed, marks = proof_verdict(pos, neg)
    marks["scored"] = f"{sum(any(x is True for x in v) for v in scored.values())}/{len(scored)} flagged (not counted)"
    return write_row("pass" if passed else "fail", marks, spent, looks=calls)


if __name__ == "__main__":      # python -m whatifs.stillsproof calibrate
    import signal
    from whatifs.cli import _on_stop
    from whatifs.core import flush_costs, flush_log
    signal.signal(signal.SIGTERM, _on_stop); signal.signal(signal.SIGINT, _on_stop)
    code = 2
    try:
        if len(sys.argv) >= 2 and sys.argv[1] == "calibrate":
            row = calibrate(); code = 0 if row["status"] == "pass" else 1
            log(f"stills proof: the row's evidence: {row['evidence']}", public="stills proof: the row is in the ledger (its evidence is in the run log)")
            print(row["status"], json.loads(row["evidence"]).get("run", ""))
        else: print("usage: python -m whatifs.stillsproof calibrate")
    finally: flush_costs(); flush_log()
    sys.exit(code)
