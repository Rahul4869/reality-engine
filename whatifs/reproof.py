"""The paid proofs of the film judge and the stills look follow their models by themselves: a newer model is proven beside the one in use, a retired one's successor at once. See docs/CURRENT/SYSTEM.md."""
# Desk, 22 Dec 2026 (models, point 3). The proofs hash the model's id (drift.PROOFS), so a move of the model shuts the door until a new proof is paid for, and that run
# was started by hand alone. Two roads, both started by the tick (tick), one run at a time, through builds.dispatch:
#   newer: the candidate passed its shadow test while the proven model is still served (TEXT_MODEL_STATE state "proof"). calibrate.yml runs with its id (input `model`), its
#          rows stand under a name of their own (CAND) that no door reads; a pass moves the model and the proof together (carry, drift.switch_text), a fail changes nothing.
#   gone:  the maker stopped serving the proven model (drift._fell marks the role: "reproof"). The successor's proof is started once; failed, the next candidate's, once;
#          then one card. A model that comes into use later by the ordinary road gets its own proof, at most one in AGAIN_DAYS.
#   topic: the topic gate (asked by the film judge's model) was proven once and is not in force now: its own step alone (mode "topic"), once for each model in use (_topic).
# The record is tab Model_Changes (kind proof_start / proof_paused) and the runs' own rows on Feature_Ledger; no money bound is set here (fits, money_says read them).
import contextlib, datetime as dt, json, os
from whatifs.core import S, log, now_utc, parse_iso, scrub, store

CAND = "_cand"            # a candidate's row on Feature_Ledger: the proof's feature + this
WF = "calibrate.yml"
LOST_H = 4                # a run that wrote no row this long after its start (its job ends after 2 hours at most) counts as failed
ASK_AGAIN_H = 24          # a run that stopped at Rs 0, before any look: asked once more after a day; twice = failed
JUST_SENT_MIN = 50        # a run started this recently may not stand in GitHub's list yet (as judgejob)
TRIES = 2                 # models tried by themselves after one maker's retirement: the successor and the next candidate
AGAIN_DAYS = 28           # after those, a model that came into use later: at most one proof in this many days


def on(): return S("DRIFT_ON", bool) and S("PROOF_SELF_ON", bool)


# ---- THE RUN'S SIDE (calibrate.yml) ------------------------------------------------------------------------------------------------------------------
def begin(kind):
    """Asked by each step of calibrate.yml before its run (kind: film_judge, stills_look, topic_gate). True = run. JUDGE_MODEL (the input `model`; empty = the hand start, as
    ever) names the model to prove: one that is not in use answers for its role in this process alone (models.PROVING) and the run's rows stand apart (CAND). False = no
    look, no row: not a model id, no known price, a pause that came after the pipeline's own start, or the topic gate of a candidate where that gate is not in force."""
    from whatifs import builds as BLD, drift as DR, manage as MG, models as M
    mid = str(os.environ.get("JUDGE_MODEL") or "").strip(); role = "gem_flash" if kind == "stills_look" else "gem_pro"
    if not mid: return True
    if not BLD._MODEL_ID.match(mid) or not DR.price_known(mid):
        log("a judge's proof was not run: the name given is no model with a known price", "WARN"); return False
    alone = kind == "topic_gate" and os.environ.get("JUDGE_MODE") == "topic"; who = "board_g" if alone else role      # desk 22 Dec (A2): the topic gate's own run (_topic); else it is a step of the film judge's
    if MG.paused() and _open_start(who, mid):
        if alone or kind != "topic_gate": DR.log_change(who, M.model(role), mid, "proof_paused", "the pipeline was paused after this proof was started: nothing was looked at; it is started again after the pause")
        log("a judge's proof was not run: the pipeline is paused", "WARN"); return False
    if mid == M.model(role): return True
    if kind == "topic_gate":
        from whatifs import topicgate as TG
        if not TG.in_force(): return False
    M.PROVING[role] = mid; return True


@contextlib.contextmanager
def _as(role, mid):
    """`mid` stands for the role inside this block: the proofs' own version() and price lines then read it."""
    from whatifs import models as M
    was = dict(M.PROVING); M.PROVING[role] = mid
    try: yield
    finally: M.PROVING.clear(); M.PROVING.update(was)


# ---- WHAT THE RECORD SAYS ----------------------------------------------------------------------------------------------------------------------------
def _rows_for(role, version):
    """The proof rows of this role written for exactly this version of its judge, the door's and the candidates', in the order written."""
    from whatifs import publicdoor as DOOR
    feature = DOOR.CALIBRATED if role == "gem_pro" else DOOR.STILLS_PROOF
    return [r for r in store().rows("Feature_Ledger") if r.get("stage") == DOOR.STAGE and r.get("feature") in (feature, feature + CAND) and version and str(DOOR._ev(r).get("version") or "") == version]


def _version(role):
    from whatifs import filmjudge as FJ, stillsproof as SPF
    return FJ.version() if role == "gem_pro" else SPF.version()


def _good(role, r):
    """A row the door would take: a pass, or the film judge's fail on the design part alone (publicdoor.judge_ready)."""
    from whatifs import filmjudge as FJ, publicdoor as DOOR
    return str(r.get("status") or "").strip().lower() == "pass" or (role == "gem_pro" and FJ.door_minus_design(DOOR._ev(r)))


def _topic_ok(row):
    """The topic gate is asked by the same model: where it is in force, the run that proves a NEWER film judge beside the one in use must pass it too. For the model in use it is no
    question (desk, 22 Dec, A2): a topic gate that did not pass on it gives its word only, it never keeps a proven film judge out."""
    from whatifs import publicdoor as DOOR, topicgate as TG
    if not str(row.get("feature") or "").endswith(CAND) or not TG.in_force(): return True
    run = DOOR._ev(row).get("run"); mine = [r for r in TG._rows(TG.CALIBRATED + CAND) if DOOR._ev(r).get("run") == run and str(r.get("ts") or "") <= str(row.get("ts") or "")]
    return bool(mine) and str(mine[-1].get("status") or "").lower() == "pass"


def _starts(role=None):
    """The proofs the pipeline started ({role, to, ts, why}), oldest first; one its job gave back in a pause is not counted."""
    out = []
    for r in store().rows("Model_Changes"):
        if role and r.get("role") != role: continue
        if r.get("kind") == "proof_start": out.append({"role": r.get("role"), "to": r.get("to"), "ts": parse_iso(r.get("ts") or ""), "why": str(r.get("detail") or "")})
        elif r.get("kind") == "proof_paused":
            i = next((i for i in range(len(out) - 1, -1, -1) if (out[i]["role"], out[i]["to"]) == (r.get("role"), r.get("to"))), None)
            if i is not None: out.pop(i)
    return out


def _open_start(role, mid): return next((s for s in reversed(_starts(role)) if s["to"] == mid), None)


def asked(role, mid, now=None):
    """(word, when) of the proof of `mid` for the role: "" never asked, "running", "pass", "fail", or "refused" (it stopped once at Rs 0, before any look)."""
    from whatifs import publicdoor as DOOR
    now = now or now_utc(); s = _open_start(role, mid)
    with _as(role, mid): rows = _rows_for(role, _version(role))
    if s and s["ts"] and not any((parse_iso(r.get("ts") or "") or s["ts"]) >= s["ts"] for r in rows): return ("running" if now - s["ts"] < dt.timedelta(hours=LOST_H) else "fail"), s["ts"]
    if not rows: return "", None
    last = rows[-1]; at = parse_iso(last.get("ts") or "")
    if _good(role, last): return ("pass" if role != "gem_pro" or _topic_ok(last) else "fail"), at
    free = [r for r in rows if float(DOOR._ev(r).get("rupees") or 0) <= 0]
    return ("refused" if len(free) == len(rows) == 1 else "fail"), at


def carry(role):
    """The model in use has a proof of its own (made beside the older one, or from before): its row becomes the door's newest. Called by every move of a model
    (drift.switch_text, drift.roll_back), so a proven model and its proof change together, forward and back. A later failed proof of the same version stands."""
    from whatifs import drift as DR, models as M, publicdoor as DOOR
    if role not in DR.PROOFS: return False
    M._models = None; done = False; feature = DOOR.CALIBRATED if role == "gem_pro" else DOOR.STILLS_PROOF; newest = {}
    for r in _rows_for(role, _version(role)): newest[str(r.get("episode_id") or "")] = r
    for ep, r in newest.items():
        door = [x for x in store().rows("Feature_Ledger") if x.get("stage") == DOOR.STAGE and x.get("feature") == feature and str(x.get("episode_id") or "") == ep]
        if _good(role, r) and (not door or door[-1] != r):
            store().append("Feature_Ledger", [dict({k: r.get(k, "") for k in ("episode_id", "stage", "status", "promise")}, ts=DR.iso(), feature=feature,
                                                   evidence=json.dumps(dict(DOOR._ev(r), proven_at=r.get("ts")), sort_keys=True))]); done = True
    return done


# ---- THE MONEY: the bounds that stand in the proofs and the month's door, asked before a start -----------------------------------------------------------
def fits(role, mid, room):
    """Does the whole proof, at this model's price, fit `room`? The run's own sizing (filmjudge.size_set, stillsproof.size). None = it could not be read."""
    from whatifs import filmjudge as FJ, stillsproof as SPF
    try:
        if role == "board_g":
            from whatifs import topicgate as TG
            return (2 * len(TG.PAIRS) + len(TG.REJECTED)) * TG.EST_INR <= room
        with _as(role, mid):
            if role == "gem_flash":
                srcs = {**{v: v for v in SPF.POSITIVES + SPF.NEGATIVES}, **{f"plant {i}": [""] * FJ.DESIGN_SHOTS for i in range(len(FJ.DESIGN_PLANTS))}, **{n: [""] * 6 for n, _r, _s in SPF.OWN_SETS}}
                return SPF.size(srcs, room) is not None
            js = FJ.load_set(); tops = {t["id"] for t in js["tops"]}; design = {t["id"] for t in js.get("design_tops", [])}; films = {i for p in js["pairs"] for i in (p["hit"], p["flop"])}
            ours, clips = len({o[0] for o in FJ._ours(store())}), len(FJ.bases()); plants = min(FJ.PLANTED, ours + clips)
            return FJ.size_set(room, FJ._look_inr(), FJ._pair_inr(), ours=ours, tops=len(tops), design=len(design), clips=clips, plants=plants, pairs=len(js["pairs"]), pair_films=len(films - tops - design),
                               spare=max(0.0, FJ._worst_inr(2 * FJ.SECONDS) - FJ._pair_inr())) is not None
    except Exception as e: log(f"the size of a judge's proof could not be read: {type(e).__name__}: {scrub(e)[:120]}", "WARN"); return None


def bound(role):
    """The bound that stands in the code for this proof (Rs)."""
    from whatifs import drift as DR
    return float(DR._proof_inr(role))


def money_says(role, mid):
    """(ok, why) - free: the same questions the run asks before its first look (its room, its set, the money door), so a run that would stop at Rs 0 is not started."""
    from whatifs import filmjudge as FJ, governor as G
    room = FJ.run_bound(); most = min(room, bound(role))
    if role == "gem_flash" and room < bound(role): return False, "the month's growth room is under the bound of the proof"
    if not fits(role, mid, most): return False, "the proof does not fit the money it may use"
    return G.extras_allowed(most, kind="precondition" if role == "gem_flash" else "extra")


# ---- MAY A NEWER MODEL BE PROVEN ---------------------------------------------------------------------------------------------------------------------
def may_upgrade(role, cand, now=None):
    """(ok, why): the proof of a NEWER model beside the proven one may be paid for - asked before its shadow test is (drift.hold) and before its start. Only once
    PROOF_AFTER_SHORTS Shorts are public, at most one such proof in a calendar month over both judges, never while a judge is without its proof, and inside the money."""
    from whatifs import drift as DR, publicdoor as DOOR
    now = now or now_utc()
    if not on(): return False, "the pipeline starts no proof (PROOF_SELF_ON)"
    if any((DR._tstate().get(r) or {}).get("reproof") for r in DR.PROOFS): return False, "a judge waits for its own proof first"
    n = DOOR._shorts_public("")
    if n < S("PROOF_AFTER_SHORTS", int): return False, f"{n} Shorts are public so far"
    if any(s["why"] == "newer" and s["ts"] and s["ts"].strftime("%Y-%m") == now.strftime("%Y-%m") for s in _starts()): return False, "this month's one proof of a newer model was made"
    return money_says(role, cand)


# ---- THE TICK ----------------------------------------------------------------------------------------------------------------------------------------
def tick(now=None):
    """From manage.tick, outside a pause (every 30 minutes; a role with nothing to prove costs one read of a cell). Returns what it did, "" = nothing."""
    from whatifs import drift as DR, manage as MG, models as M
    now = now or now_utc()
    if not on() or MG.paused(): return ""
    from whatifs import stillsproof as SPF; SPF.bounds_up(store())             # desk 22 Dec: its bound is read below, before the run that used to move it
    for role in DR.PROOFS:                                                    # a look met 'not found' (models._gemini): asked once more, then replaced on the road every other call takes
        mid = (DR._tstate().get(role) or {}).get("suspect")
        if mid:
            DR._put(role, suspect="")
            if mid == DR._current().get(role) and DR.proofs_on(role): M._refresh_models(role)
    for role in DR.PROOFS:
        s = DR._tstate().get(role) or {}
        word = _gone(role, s, now) if s.get("reproof") else _newer(role, s, now) if s.get("state") == "proof" else ""
        if word: return word
    return _topic(now)


def _topic(now):
    """Desk, 22 Dec (A2): the topic gate was proven once and is not in force now - its word is advice meanwhile and nothing stops. One run of its own step (mode "topic") for the model
    in use: a model it did not pass on is not asked again, one no run judged (the money, a lost job) after ASK_AGAIN_H or AGAIN_DAYS. Never before the film judge is ready:
    its own run proves both. He is told what the run found (topicgate._tell), not that it started."""
    from whatifs import drift as DR, publicdoor as DOOR, topicgate as TG
    if not TG.proven() or TG.in_force() or not DOOR.judge_ready()[0]: return ""
    cur = TG.asked_model(); mine = [r for r in TG.rows_of(cur) if str(DOOR._ev(r).get("version") or "") == TG.version() and DOOR._ev(r).get("model")]; last = mine[-1] if mine else {}
    if not cur or last.get("status") == "fail": return ""
    st = [s["ts"] for s in _starts("board_g") if s["ts"]]
    if st and now - st[-1] < (dt.timedelta(hours=ASK_AGAIN_H) if last and (parse_iso(last.get("ts") or "") or st[-1]) >= st[-1] else dt.timedelta(days=AGAIN_DAYS)): return ""
    if not DR.free_price(cur, "google"): return ""                                         # begin() lets no model without a known price look: such a run would find nothing
    return _start("board_g", "", cur, "topic", now)


def _newer(role, s, now):
    from whatifs import drift as DR
    cur, cand = DR._current().get(role) or "", s.get("cand") or ""; word, _t = asked(role, cand, now)
    if word == "running": return word
    from whatifs import changes as CH
    if word != "fail":                                                            # SAFECHANGE: one change at a time - asked before the proof is paid for, and again before the move
        free, wait = CH.may_start(role, now)
        if not free: log(f"{cand} for {role} waits: {wait}"); return ""
    if word == "pass":
        DR.switch_text(role, cand, "it did better in its shadow test and passed the same paid proof beside the model in use"); return "switched"
    if word == "fail":
        DR._put(role, state="rejected", rejected=sorted(set(s.get("rejected") or []) | {cand})); DR.log_change(role, cur, cand, "proof_failed", f"{cand} did not pass the proof of {DR.PROOFS[role][1]}: {cur} stays")
        return "failed"
    if not DR.proofs_on(role): DR._put(role, state="canary"); return ""         # no proof stands on the model in use any more: the role moves as ever (drift.advance)
    ok, why = may_upgrade(role, cand, now)
    if not ok: log(f"the proof of {cand} for {role} waits: {why}", public=f"the proof of a newer model for {role} waits (the reason is in the run log)"); return ""
    return _start(role, cur, cand, "newer", now)


def _gone(role, s, now):
    """The role's model was replaced because its maker stopped serving it, and no proof stands on the new one."""
    from whatifs import drift as DR
    cur = DR._current().get(role) or ""; since = parse_iso(s.get("reproof") or ""); word, t = asked(role, cur, now)
    if word == "running": return word
    if word == "pass": carry(role); DR._put(role, reproof=""); return "proven"
    if word == "refused" and t and now - t < dt.timedelta(hours=ASK_AGAIN_H): return ""
    mine = [x for x in _starts(role) if x["why"] == "gone" and x["ts"] and (since is None or x["ts"] >= since)]; tried = list(dict.fromkeys(x["to"] for x in mine)); can = fits(role, cur, bound(role))
    if can is None: return ""                                                    # its size could not be read: no model is blamed for that, the next tick asks again
    if word == "fail" or not can:
        if len(tried) >= TRIES: return _card(role, s, tried)
        rest = _others(role, cur)
        if rest is None: return ""                                              # the maker's list could not be read: the next tick
        new = next((m for m in rest if fits(role, m, bound(role)) and DR._answers(role, m)[0]), None)
        if not new: return _card(role, s, tried)
        DR._put(role, rejected=sorted(set((DR._tstate().get(role) or {}).get("rejected") or []) | {cur}))
        DR.switch_text(role, new, f"{cur} " + (f"did not pass the proof of {DR.PROOFS[role][1]}" if word == "fail" else f"costs too much for the proof of {DR.PROOFS[role][1]} (at most Rs {bound(role):.0f})")); cur = new
    elif len(tried) >= TRIES and cur not in tried and now - mine[-1]["ts"] < dt.timedelta(days=AGAIN_DAYS): return ""
    return _start(role, s.get("lost") or "", cur, "gone", now)


def _others(role, cur):
    """The other priced models the role could run on, best first, from its maker's list read now (free); None = the list could not be read."""
    from whatifs import drift as DR
    found = DR.discover(); got = found.get("gemini") or {}
    if "roles" not in got: return None
    found["dead"] = dict(found.get("dead") or {}, **{role: cur}); DR._offer(found, DR._current(), "google", "gemini"); s = DR._tstate().get(role) or {}
    no = {cur} | set(s.get("rejected") or ()) | set(s.get("not_found") or ())
    return [m for m in (got.get("ranked") or {}).get(role) or [] if m not in no and DR.price_known(m)]


def _start(role, frm, mid, why, now):
    """One run of calibrate.yml for `mid`, by the road and the token every other start takes (builds.dispatch). Never beside a live or a just started one; GitHub's list
    unread = not started (the next tick asks again). The start is written down only when GitHub took it."""
    from whatifs import builds as BLD, drift as DR, manage as MG, notify as NT
    ok, said = money_says(role, mid)
    if not ok: log(f"a judge's proof waits for its money: {said}", "WARN", public="a judge's proof waits for its money (the reason is in the run log)"); return ""
    if any(s["ts"] and now - s["ts"] < dt.timedelta(minutes=JUST_SENT_MIN) for s in _starts()): return ""
    try: runs = (MG._gh(f"/actions/workflows/{WF}/runs?per_page=20") or {}).get("workflow_runs") or []
    except Exception as e: log(f"a judge's proof was not started: GitHub's list of runs could not be read: {scrub(e)[:120]}", "WARN"); return ""
    if any(r.get("status") != "completed" for r in runs): return ""
    if not BLD.dispatch(WF, {"form": "D", "mode": DR.PROOFS[role][2], "model": mid}): return ""
    DR.log_change(role, frm, mid, "proof_start", f"the proof of {DR.PROOFS[role][1]} on {mid} was started by the pipeline (at most Rs {bound(role):.0f})", why)
    if why == "gone":
        NT.send("judge_void", f"The check of {DR.PROOFS[role][1]} on its new model ({mid}) has started by itself, at most Rs {bound(role):.0f}"
                + (f", because {frm} is no longer offered by its maker" if frm else "") + ". No Short or video is made until it has passed; that takes a few hours. Nothing for you to do.", dedupe_key=f"reproof|{role}|{mid}")
    return "started"


def _card(role, s, tried):
    """His one card, once for each set of models tried: nothing the pipeline may do by itself is left for now."""
    from whatifs import drift as DR, notify as NT
    cur = DR._current().get(role) or ""; names = tried or [cur]; key = f"reproof_card|{role}|{'|'.join(names)}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return ""
    what = DR.PROOFS[role][1]
    how = (f"{what[:1].upper()}{what[1:]} could not be proven on {' nor on '.join(tried)}" if tried else f"{what[:1].upper()}{what[1:]} can be proven on no model on offer now: at the price of {cur} the check costs more than its limit of Rs {bound(role):.0f}")
    NT.send("model_dead", f"{how}" + (f", after {s['lost']} was withdrawn by its maker" if s.get("lost") else "") + ". No Short or video is made until it is. The pipeline looks for new models every week and checks the next one by itself.",
            default="the pipeline goes on looking every week", dedupe_key=key, tier="now")
    return "told"
