"""The one door to the public: a film goes public only on the film judge's recorded pass for its own cut, never his refused ones, inside the month's count. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import contextlib, datetime as dt, json
from whatifs.core import S, fit_json, log, store, iso, now_utc, parse_iso, scrub

STAGE = "public_door"                    # T11 of job 26: the door's rows on tab Feature_Ledger (episode_id = the film's id)
VERDICT, SENT, TAKEN, CALIBRATED, WAITED = "film_verdict", "sent", "taken_private", "judge_calibrated", "waited_h"
STILLS = "stills_look"                   # JOB 45 item 1: a Short's stills answer (the same figure, one style), one row a make (shorts2._stills_record); the newest is read
STILLS_PROOF, STILLS_EP = "stills_proof", "JUDGE-stills"      # JOB 45 item 3: the stills proof's row (whatifs/stillsproof.py) - one a run, for every form (the look is the same for every Short)
COVERED = "covered"                      # K82, a film verdict's fourth word: the judge said no to small things, each is covered or noted, nobody looked again; the door opens for it as for a pass, and its row keeps the judge's no
STATES = ("pass", "fail", "void")        # a film with no verdict row is "void": nothing defaults to pass
SAMPLE = "SMP"                           # a sample film (samples.SAMPLE_EP): never public, whatever a row says
REFUSALS = ("HELD_BY_OWNER", "KILLED")   # HIS refusals (and a Short whose status starts "HELD (his word"): refused for ever, a pass included
HIS_WORD = "HELD (his word"
NO_VERDICT = "HELD (no film verdict)"    # a long video taken off its clock, or a film held at the door, for want of a pass
LEGACY = False                           # tests/conftest.py sets it for the test files of LEGACY_DOOR_FILES only: a film with NO door row passes there
ROADS = {"R1": "YouTube Short", "R2": "Instagram Reel", "R3": "Facebook Reel", "R4": "the HD gate", "R5": "the long video's upload", "R6": "his Approve",
         "R7": "the re-schedule after a pause", "R8": "the HD gate's new time", "R9": "the compilation's upload", "R11": "the Instagram carousel", "R12": "the bait clip",
         "R13": "the whole film on the Facebook page"}


class Refused(RuntimeError):
    """The door said no: the film stays where it is (never public)."""


def _ev(r):
    try: v = json.loads(str(r.get("evidence") or "{}")); return v if isinstance(v, dict) else {}
    except ValueError: return {}


def _rows(film_id, feature):
    fid = str(film_id or "")
    return [r for r in store().rows("Feature_Ledger") if str(r.get("episode_id") or "") == fid and r.get("stage") == STAGE and r.get("feature") == feature]


EV_MOST, SHORT = 2000, 160               # the letters of a row's evidence; a text this short is never cut (a digest, an id, a version)
NEVER = ("digest", "version", "judge_version", "door_version", "design_version", "vid")

def fit(ev, most=EV_MOST):
    """The record as JSON of at most `most` letters that can always be read back: core.fit_json, keeping what a pass is known by (NEVER)."""
    return fit_json(ev, most, NEVER)

def _put(film_id, feature, status, ev):
    store().append("Feature_Ledger", [{"ts": iso(), "episode_id": str(film_id), "stage": STAGE, "feature": feature, "status": status, "evidence": fit(ev), "promise": ""}])


def verdict(film_id):
    """(status, digest) of the newest film verdict of this film, as the door acts on it: "pass", "fail" or "void" (no row = "void"); "covered" opens it too and is "pass" here (word() says which). The digest is the SHA-256 of the cut judged."""
    rs = _rows(film_id, VERDICT)
    if not rs: return "void", ""
    r = rs[-1]; s = str(r.get("status") or "").strip().lower()
    return ("pass" if s == COVERED else s if s in STATES else "void"), str(_ev(r).get("digest") or "")


def word(film_id):
    """The newest film verdict as it is written: "pass" = the judge's own yes, "covered" = its no to small things, each covered or noted (whatifs/badsecond.py), "fail", "void"."""
    rs = _rows(film_id, VERDICT); s = str(rs[-1].get("status") or "").strip().lower() if rs else ""
    return s if s in (*STATES, COVERED) else "void"


def record(film_id, status, evidence=None, digest="", judge_version=""):
    """The film judge's verdict on ONE cut of a film (its digest). Only "pass", "fail", "void" or "covered" (never a pass the judge did not say); one that opens the door passes no cut without a digest."""
    s = str(status or "").strip().lower()
    if s not in (*STATES, COVERED): raise ValueError(f"a film verdict is pass, fail or void, not {status!r}")
    _put(film_id, VERDICT, s, dict(evidence or {}, digest=str(digest or ""), judge_version=str(judge_version or "")))


def judge_making(row, path=None):
    """(status, evidence) of the making-of: its check is code alone (makingof.verdict), and the door writes what it says. No other row is judged here."""
    from whatifs import makingof as MK
    if str((row or {}).get("kind") or "") != MK.KIND: return "void", {"why": "not the making-of"}
    st, ev = MK.verdict(row, path); record(row["id"], st, ev, ev.get("digest", ""), ev.get("version", ""))
    return st, ev


def record_stills(film_id, answer, evidence=None):
    """JOB 45 item 1: the stills look's same-figure / one-style answer of a Short's make: "pass", "fail" or "void" (anything else is refused)."""
    a = str(answer or "").strip().lower()
    if a not in STATES: raise ValueError(f"a stills answer is pass, fail or void, not {answer!r}")
    _put(film_id, STILLS, a, dict(evidence or {}))


def stills_answer(film_id):
    """(answer, evidence) of the newest stills answer of this Short; no row = ("void", {}): nothing defaults to pass."""
    rs = _rows(film_id, STILLS)
    if not rs: return "void", {}
    s = str(rs[-1].get("status") or "").strip().lower()
    return (s if s in STATES else "void"), _ev(rs[-1])


def stills_proven():
    """(ok, why) - JOB 45 item 3: the NEWEST stills proof row passed, for the stills look's CURRENT version (stillsproof.version(): its question, its set, its rule and the model behind it)."""
    rs = [r for r in store().rows("Feature_Ledger") if r.get("stage") == STAGE and r.get("feature") == STILLS_PROOF and str(r.get("episode_id") or "") == STILLS_EP]
    if not rs: return False, "the stills look is not proven yet"
    if str(rs[-1].get("status") or "").strip().lower() != "pass": return False, "the stills look's newest proof did not pass"
    try:
        from whatifs import stillsproof as SPF
        cur = SPF.version()
    except Exception: return False, "the stills look's version could not be read"
    from whatifs import smallproof as SMP
    if str(_ev(rs[-1]).get("version") or "") != cur and not SMP.counts("gem_flash", rs[-1]): return False, "the stills look changed since its proof"      # row 25: its model alone was retired, and the new one passed the small proof
    return True, f"the stills look is proven ({cur})"


def choice_early(ask, n=None):
    """JOB 45 item 4: THE PUBLISH GATE's pair looks, asked in filmjudge's order (top by top, ours shown first, then the top shown first), stopping the moment
    the gate's verdict is DECIDED under its own rule - filmjudge.publish_choice, never changed and never copied: every way the looks not yet asked could answer
    is tried on it. Before each look: when every completion of the looks left gives ONE verdict, that is the verdict and no more is bought; a look whose
    answer changes the verdict in no completion is not bought (a pair already lost by its first look). ask(i) -> 'ours' | 'pro' | None (void). A void look
    ends it at once - ('hold', ...), as a void look did before. Returns (word, said, asked): word 'pass' | 'fail' | 'hold'; said 'k/5' (pairs won both orders)
    or 'n of 10 looks' on a hold; asked = [(i, answer)] of the looks bought."""
    from whatifs import filmjudge as FJ
    n = 2 * FJ.PUBLISH_TOPS if n is None else n
    known, asked = {}, []
    for i in range(n):
        w = _choice_words(n, known)
        if len(w) == 1: break          # decided: no more looks are bought
        if not _look_matters(n, known, i): continue          # its answer changes nothing: not bought
        a = ask(i); asked.append((i, a))
        if a not in ("ours", "pro"): return "hold", f"{len(asked) - 1} of {n} looks", asked
        known[i] = a
    w = _choice_words(n, known)
    if len(w) != 1: raise RuntimeError("the publish gate's verdict is not decided after every look that matters")          # never: a look left undecided would have been asked
    won = sum(known.get(k) == known.get(k + 1) == "ours" for k in range(0, n - 1, 2))
    return next(iter(w)), f"{won}/{FJ.PUBLISH_PASS[1]}", asked


_CHOICE_SEEN = {}

def _choice_words(n, known):
    """The set of verdicts publish_choice gives over every completion (each look left 'ours' or 'pro') of the looks known so far; remembered by the state."""
    import itertools
    from whatifs import filmjudge as FJ
    key = (n, FJ.PUBLISH_TOPS, tuple(FJ.PUBLISH_PASS), tuple(sorted(known.items())))
    if key not in _CHOICE_SEEN:
        left = [j for j in range(n) if j not in known]; out = set()
        for combo in itertools.product(("ours", "pro"), repeat=len(left)):
            seq = {**known, **dict(zip(left, combo))}; out.add(FJ.publish_choice([seq[j] for j in range(n)])[0])
        _CHOICE_SEEN[key] = frozenset(out)
    return _CHOICE_SEEN[key]


def _look_matters(n, known, i):
    """True when look i's answer can change the gate's verdict: some completion of the OTHER looks left gives one verdict with i 'ours' and another with i 'pro'."""
    import itertools
    from whatifs import filmjudge as FJ
    key = ("matters", n, FJ.PUBLISH_TOPS, tuple(FJ.PUBLISH_PASS), tuple(sorted(known.items())), i)
    if key not in _CHOICE_SEEN:
        left = [j for j in range(n) if j not in known and j != i]; hit = False
        for combo in itertools.product(("ours", "pro"), repeat=len(left)):
            base = {**known, **dict(zip(left, combo))}
            if FJ.publish_choice([{**base, i: "ours"}[j] for j in range(n)])[0] != FJ.publish_choice([{**base, i: "pro"}[j] for j in range(n)])[0]: hit = True; break
        _CHOICE_SEEN[key] = hit
    return _CHOICE_SEEN[key]


def record_sent(film_id, digest, vid=""):
    """What was sent to a platform (any privacy): the digest of the file, so a later door with no file in hand knows which cut is up."""
    _put(film_id, SENT, "sent", {"digest": str(digest or ""), "vid": str(vid or "")})


def record_adopted(film_id, vid):
    """K2: the sent row of a video that a job uploaded and was cut off before recording (publish.orphan found it on tab Upload_Hashes): the hash of the
    file that REALLY went up, read from that very row - never the file at hand, which may be another cut. No hash on file: nothing is recorded, so the
    door stays shut, and he is told once. A read that fails raises (the caller decides): never a guess."""
    from whatifs import publish as PUB, notify as NT
    sha = next((str(r.get("file_sha") or "").strip() for r in reversed(store().rows(PUB.LEDGER)) if str(r.get("yt_id") or "") == str(vid)), "")
    if sha: return record_sent(film_id, sha, vid)
    key = f"adopted|{vid}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return None
    NT.send("ledger_miss", f"The video {vid} reached YouTube, but the job ended before it was written down and no record says which cut it is. It stays private: the pipeline "
            f"opens nothing it cannot check. You can look at it in YouTube Studio: https://studio.youtube.com/video/{vid}/edit", episode=film_id, tier="now", dedupe_key=key)


def record_hand(film_id, vid, own=False):
    """Row L36: the ONE private video that is this film on the channel; the release queue takes it instead of an upload. A person put it up, or (own) the pipeline did after its days were over."""
    _put(film_id, "by_hand", "own" if own else "in", {"vid": str(vid)})


def hand_vid(film_id):
    """That video, or ""."""
    rs = _rows(film_id, "by_hand"); return str(_ev(rs[-1]).get("vid") or "") if rs else ""


def hand_in(film_id):
    """That video when a person put it up, "" when the pipeline did or there is none."""
    rs = _rows(film_id, "by_hand"); return hand_vid(film_id) if rs and rs[-1].get("status") == "in" else ""


def sent_digest(film_id, vid=""):
    """The digest of the newest cut sent; with `vid`, only a row of that very video is read (K2: Instagram's and Facebook's own rows never vouch for what is on
    YouTube; 24 Dec 2026: nor does a row that names none)."""
    rs = [r for r in _rows(film_id, SENT) if not vid or str(_ev(r).get("vid") or "") == str(vid)]
    return str(_ev(rs[-1]).get("digest") or "") if rs else ""


def taken(film_id):
    """True once a take-private of this film's video was CONFIRMED (one is enough: the call pops publishAt)."""
    return any(r.get("status") == "confirmed" for r in _rows(film_id, TAKEN))


def record_taken(film_id, vid):
    _put(film_id, TAKEN, "confirmed", {"vid": str(vid or "")})


def _status_of(film_id, strict=False):
    """strict: a tab that cannot be read raises - for the one who must not take "not read" for "no refusal"."""
    fid = str(film_id or ""); st = store()
    for tab, key in (("Episodes", "episode_id"), ("Specials", "id")):
        try: r = next((x for x in st.rows(tab) if str(x.get(key) or "") == fid), None)
        except Exception:
            if strict: raise
            r = None
        if r: return str(r.get("status") or "")
    return ""


def his_refusal(film_id, status=None, strict=False):
    """True for a film HE refused: HELD_BY_OWNER, KILLED or a Short whose status starts "HELD (his word". Never renamed, never judged, never posted."""
    s = str(_status_of(film_id, strict) if status is None else status or "")
    if s.upper() == "HELD_BY_OWNER" and str(film_id or "") in _HIS_BACK: return False      # JOB 34 Z6: his own hold, taken back by his own tap (his_back)
    return s.upper() in REFUSALS or s.startswith(HIS_WORD)


_HIS_BACK = set()                        # JOB 34 Z6: the films HE is bringing back at this moment, by his own tap (his_back)


@contextlib.contextmanager
def his_back(film_id):
    """JOB 34 Z6: HIS OWN WAY BACK. While it is open, his hold on this ONE film (status HELD_BY_OWNER, written by his own Take it down or by his Undo
    of an early Part 2) does not refuse it at the door: he is taking that hold back himself, by the tap the product offered him for it - his Approve on
    the row his take-down wrote (contract._answer, key decided|<ep>|down|) or his Bring it back while his Undo stands (salvo.back). Opened by those
    two alone (tests/test_z6_his_back.py). Everything else the door asks is asked as ever (the judge's pass for this cut, the month's count); KILLED
    and a Short held by his word stay refused inside it; no other film is touched; it closes when the tap's road ends, raised or not."""
    fid = str(film_id or ""); new = fid not in _HIS_BACK
    _HIS_BACK.add(fid)
    try: yield
    finally:
        if new: _HIS_BACK.discard(fid)


def _shorts_public(mk, but=""):
    """The Shorts SEEN public in month mk: a gated one when the HD gate made it public (state PUBLIC or CAP, public_at), an ungated one when its
    YouTube copy was sent public (its record's privacy). The word POSTED is never read: the gate keeps a POSTED Short private until it goes public. A hit's
    EXTRA follow-up (BRK, PSH) is outside the month's planned count here as it is where Shorts are made (makeup.month_count, shorts2.made_this_month)."""
    from whatifs import shorts2 as SH
    st = store(); n = set()
    try: gate = {str(r.get("vid") or ""): r for r in st.rows("HD_Wait")}
    except Exception: gate = {}
    try: recs = [r for r in st.rows("Release_Sheet") if r.get("platform") == "youtube" and str(r.get("native_id") or "").strip()]
    except Exception: recs = []
    try: born = {str(r.get("id") or ""): str(r.get("ts") or "")[:7] or mk for r in st.rows("Specials")}
    except Exception: born = {}
    for r in recs:
        sid, vid = str(r.get("id") or ""), str(r.get("native_id") or "")
        if sid == but or sid.startswith(SAMPLE) or SH._followup({"id": sid}) or born.get(sid, mk) < mk: continue      # K2 (S2): a Short made last month is last month's (its make date, as makeup counts), whatever day it goes public
        g = gate.get(vid)
        if g is not None:
            if g.get("state") in ("PUBLIC", "CAP") and str(g.get("public_at") or "").startswith(mk): n.add(sid)
            continue
        try: sent = json.loads(str(r.get("sent") or "{}"))
        except ValueError: sent = {}
        if ((sent.get("status") or {}) if isinstance(sent, dict) else {}).get("privacyStatus", "public") != "private" and str(r.get("ts") or "").startswith(mk): n.add(sid)
    return len(n)


def _longs_public(mk, but=""):
    """Long videos of month mk that are public or on YouTube's clock (a slot in mk, a video, a status that is not lost, held or refused)."""
    from whatifs.makeup import MADE_LONG_BAD
    out = 0
    for e in store().rows("Episodes"):
        s = str(e.get("status") or "")
        if str(e.get("episode_id") or "") == but or not str(e.get("yt_id") or "").strip() or not str(e.get("slot_et") or "").startswith(mk): continue
        if s.upper() in MADE_LONG_BAD + REFUSALS + ("HELD", "HOLD_QC", "AWAITING_APPROVAL") or s.startswith("HELD ("): continue
        out += 1
    return out


def _comps_public(mk, kind, but="", fmt=None):
    from whatifs import comicfilm as CF, governor as G
    return sum(1 for r in store().rows("Specials") if r.get("kind") == kind and not G.by_hand(r) and (fmt is None or r.get("format") == fmt) and str(r.get("id") or "") != but and str(r.get("yt_id") or "").strip()
               and str(r.get("ts") or "").startswith(mk) and (str(r.get("status") or "").upper() == "POSTED" or r.get("status") in (CF.PAUSE_HELD, CF.FIRST_DATED)))      # job 104 (5): a dated first film keeps it too; M9c: a held film keeps its place in the month


def month_full(kind, film_id, now=None):
    """"" while the month's PUBLIC count for this kind is not reached (the film itself left out), else why not."""
    from whatifs import makeup as MU, governor as G
    from whatifs import shorts2 as SH
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    if kind == "short" and SH._followup({"id": film_id}): return ""      # ONE COUNT (the desk, 22 Dec, point 7): what was made outside the planned count goes out outside it - seven for a hit and the winner's part bounded it where it was made
    if kind in ("long", SETFILM) and G.long_first():      # long films first: the month's public comic films - the ones governor.long_videos_this_month counts; a set's film has SET_FILMS_MONTH and takes none of their places (26 Dec 2026)
        if any(r.get("id") == film_id and r.get("format") != "comic" for r in store().rows("Specials")): return ""
        have, most = _comps_public(mk, SETFILM, film_id, "comic"), G.max_long_videos()
    elif kind == "short":
        have, most = _shorts_public(mk, film_id), MU.month_count(mk, now)
    elif kind == "long":
        have, most = _longs_public(mk, film_id), G.max_long_videos()
    elif kind in ("compilation", "casefiles"):
        have, most = _comps_public(mk, kind, film_id), 1
    else: return ""
    return f"the month's {kind}s are all out ({have} of {most} public in {mk})" if have >= most else ""


def _long_public(ep):
    e = next((x for x in store().rows("Episodes") if str(x.get("episode_id") or "") == str(ep)), {})
    return str(e.get("status") or "").upper() in ("LIVE", "LIVE1") and bool(str(e.get("yt_id") or "").strip())


def may_go_public(film_id, road, path=None, kind="short", now=None, vid=""):
    """(ok, why) - THE question every road to the public asks first. ok only when the film judge's newest verdict on this film is "pass" AND that
    verdict's digest is the digest of the cut about to go out (`path`, else the newest one sent - as the video `vid`, when it is named) AND the film is not one HE refused AND the month's
    public count for its kind is not reached. A sample film never passes. A carousel asks the long video's verdict and that the long is public."""
    from whatifs import release as REL
    fid = str(film_id or ""); where = ROADS.get(road, road)
    if not fid: return False, f"{where}: no film named"
    if fid.startswith(SAMPLE): return False, f"{where}: a sample film never goes public"
    if his_refusal(fid): return False, f"{where}: the owner refused this film"
    if kind == "bait":
        from whatifs import shown as SHOWN
        now = now or now_utc()
        r = next((x for x in store().rows("Specials") if str(x.get("id") or "") == fid), None)
        t = SHOWN.public_hour(r, now) if r else None
        ok = bool(r and r.get("kind") == SETFILM and r.get("format") == "comic" and str(r.get("yt_id") or "").strip()
                  and str(r.get("status") or "").upper() == "POSTED" and t is not None and t <= now)
        return (True, "the long film is public") if ok else (False, f"{where}: the long film is not public")
    if LEGACY and not _rows(fid, VERDICT): return True, "legacy test: no verdict row"
    v, digest = verdict(fid)
    if v != "pass": return False, f"{where}: " + ("the film judge said fail" if v == "fail" else "no film verdict")
    if kind == "carousel":
        return (True, "the long video passed and is public") if _long_public(fid) else (False, f"{where}: the long video is not public")
    try: have = REL.sha(path) if path else sent_digest(fid, vid)
    except Exception as e: return False, f"{where}: the cut could not be read ({scrub(e)[:80]})"
    if not digest or have != digest and not (road in ("R2", "R3") and kind == "short" and _meta_of(fid, have, digest)): return False, f"{where}: the pass is for another cut"
    full = "" if kind == "fbfilm" else month_full(kind, fid, now)      # K65: a film already public on YouTube takes no place of the month's count on Facebook
    if full: return False, f"{where}: {full}"
    return True, "pass"


def _meta_of(fid, have, digest):
    """K85: is `have` the file for Instagram and Facebook of the very master the judge passed (`digest`)? Both stand on the Short's one row, written by the job that made them from one picture and one sound."""
    r = next((x for x in store().rows("Specials") if str(x.get("id") or "") == fid), None) or {}
    return bool(have) and str(r.get("sha") or "") == digest and f";meta_sha={have};" in f"{r.get('turns') or ''};"


def ask(film_id, road, path=None, kind="short", now=None):
    """may_go_public that raises Refused - for a road whose caller stops on any exception (the film stays where it is)."""
    ok, why = may_go_public(film_id, road, path, kind, now)
    if not ok: log(f"the door to the public refused {film_id}: {why}", "WARN", str(film_id)); raise Refused(why)
    return why


def film_of(vid):
    """(film id, kind) of a YouTube video id: a long video's Episodes row, else a Short's record, else ("", "")."""
    v = str(vid or "")
    if not v: return "", ""
    st = store()
    e = next((x for x in st.rows("Episodes") if str(x.get("yt_id") or "") == v), None)
    if e: return str(e.get("episode_id") or ""), "long"
    r = next((x for x in st.rows("Specials") if str(x.get("yt_id") or "") == v), None)
    if r: return str(r.get("id") or ""), ("short" if r.get("kind") == "short" else str(r.get("kind") or ""))
    try: r = next((x for x in st.rows("Release_Sheet") if str(x.get("native_id") or "") == v), None)
    except Exception: r = None
    return (str(r.get("id") or ""), "short") if r else ("", "")


def sweep_private(now=None):
    """R10 (every tick, paused or not): every long video with a video and a slot still ahead whose verdict is not "pass" is taken private ONCE
    (a confirmed take is recorded and never asked again; a refused one is asked every tick and told once, with its Studio link). Its status becomes
    "HELD (no film verdict)" unless it is lost (FAILED, DROPPED, SKIPPED) or HIS refusal (never renamed). Returns the ids taken this tick."""
    from whatifs import publish as PUB, notify as NT
    now = now or now_utc(); st = store(); out = []
    for e in st.rows("Episodes"):
        ep, vid, s = str(e.get("episode_id") or ""), str(e.get("yt_id") or "").strip(), str(e.get("status") or "")
        t = parse_iso(e.get("slot_et"))
        if not ep or not vid or not t or t <= now: continue
        if LEGACY and not _rows(ep, VERDICT): continue
        if verdict(ep)[0] == "pass" and not his_refusal(ep, s): continue
        if not taken(ep):
            try: ok = PUB.yt_set_privacy(vid, "private") is not False
            except Exception as x: ok = False; log(f"the door could not take {vid} private: {scrub(x)[:120]}", "WARN", ep)
            if not ok:
                try: NT.send("door_private", f"{e.get('title') or ep} has no pass from the film judge and YouTube did not take it private: it can go public on "
                             f"its time. Set it to Private in YouTube Studio: https://studio.youtube.com/video/{vid}/edit", tier="now", urgent=True, episode=ep,
                             dedupe_key=f"doorprivate|{ep}")
                except Exception as x: log(f"the door's line for {ep} was not sent: {scrub(x)[:120]}", "WARN", ep)
                continue
            record_taken(ep, vid); out.append(ep)
            try: NT.close_key(f"doorprivate|{ep}", "YouTube took it private")
            except Exception: pass
        if s.upper() in ("FAILED", "DROPPED", "SKIPPED") or his_refusal(ep, s) or s == NO_VERDICT: continue
        st.update("Episodes", "episode_id", ep, {"status": NO_VERDICT, "updated": iso()})
        log(f"{ep}: taken off YouTube's clock - no pass from the film judge for it", "WARN", ep)
    from whatifs import comicfilm as CF
    scheduled = {r["id"].removesuffix("|send"): CF._js(r) for r in CF.ST.rows(CF.SENDS)}
    for r in st.rows("Specials"):
        fid, vid = str(r.get("id") or ""), str(r.get("yt_id") or "").strip()
        attempt = scheduled.get(fid, {}); at = parse_iso(attempt.get("at"))
        if not vid or r.get("status") != "POSTED" or not at or now < at + dt.timedelta(hours=1) or attempt.get("seen_public"): continue
        key = f"doorprivate|scheduled|{fid}"
        try:
            if now >= at + dt.timedelta(hours=24):      # a day after its hour a film that stays hidden is asked for every six hours only: one unit each, for ever
                asked = parse_iso(attempt.get("asked"))
                if asked and now < asked + dt.timedelta(hours=6): continue
                attempt = dict(attempt, asked=iso(now)); CF._try(fid, attempt, now)
            privacy = (PUB.yt_status_full(vid) or {}).get("privacyStatus")
            if privacy == "public":
                CF._try(fid, dict(attempt, seen_public=True), now)
                NT.close_key(key, "YouTube shows the film as public")
            elif privacy == "private":
                NT.send("door_private", f"'{r.get('title') or fid}' is still private after its scheduled hour. Check its visibility in YouTube Studio: https://studio.youtube.com/video/{vid}/edit",
                        tier="now", urgent=True, episode=fid, dedupe_key=key)
        except Exception as x:
            log(f"the scheduled release of {fid} could not be checked: {scrub(x)[:120]}", "WARN", fid)
    return out


# ------------------------------------------------------------------ T12 of job 26: every paid start asks ONE function; a film with no verdict has an end
VOID_KEY = "judgevoid"
VOID_LINE = ("No Short or video is made or paid for meanwhile: the film judge cannot pass a film yet ({why}). "
             "What is not made is owed afterwards within the month's number.")
VOID_FORM_LINE = ("No Short is made or paid for meanwhile: the film judge cannot pass a Short of the kind now made yet ({why}). "
                  "What is not made is owed afterwards within the month's number.")      # STAGE 1 D12: a Short asked the judge of its own form
SETFILM = "setfilm"                        # the long film of a set (whatifs/setjudge.py KIND), and a joined film of our Shorts too (its row's format "joined"): a kind of its own, not one of OLD_LONGS
JUDGED_KINDS = ("short", SETFILM)          # C2 (desk, 22 Dec): THE kinds filmjudge.film_verdict can pass; no other kind is started (may_start), for its film could never go public. Job 61: the story road's long films (setjudge). The
#                                          long-video judge, when it is built, opens "long" by this one change (tests/test_c2_long_stop.py ties the list to film_verdict)
OLD_LONGS = ("long", "compilation", "casefiles")      # STAGE 1b row 13: these three rest while the story road is on, judged or not; the long film of a set of stories is another road
OLD_LONGS_REST = "the old long videos rest while the story road makes the films (STORY_ON)"
LONG_KEY = f"{VOID_KEY}|long"
LONG_LINE = ("Long videos (the month's compilation too) wait until the film judge is proven on them: none is made or paid for meanwhile. "
             "This does not stop the Shorts.")
TOPIC_KINDS = ("short", "long")            # JOB 30 E9: the kinds that voice a new first line - the topic gate's (a compilation and Case Files voice none)
TOPIC_VOID_LINE = ("No Short or long video is made or paid for meanwhile: the topic gate cannot pass a topic yet ({why}). "
                   "What is not made is owed afterwards within the month's number.")
FELT_KEY = "feltscene"                     # the desk's rule after item 1081: no Short is paid before a joined ten-second scene made him feel it - told once for the whole wait
FELT_LINE = ("No Short is made or paid for yet: first a joined ten-second scene must make you feel it. When one does, set the cell SCENE_FELT_OK to TRUE on your Sheet. "
             "Shorts already made are still checked and published.")
LOST_DAYS_CELL = "CARD_OLD_DAYS"           # days a film may wait for its verdict, counted only while a calibrated judge could look (B5)


def judge_ready(form=None):
    """(ok, why): ok when the newest row stage "public_door", feature "judge_calibrated" (written only by the judge's calibration run) is of the judge's CURRENT
    version and passes on everything except design (a pass, or filmjudge.door_minus_design), AND the newest stills proof row passed (stills_proven).
    STAGE 1 D12: the run proves the judge for ONE form, so with a `form` only that form's own rows are read (episode_id "JUDGE-<form>"); without one, the
    newest row of any form. JOB 45 item 2 (desk, 20 Dec): M4 moved to the stills - the film-level design row (filmjudge.design_ready) is no longer asked."""
    rs = [r for r in store().rows("Feature_Ledger") if r.get("stage") == STAGE and r.get("feature") == CALIBRATED
          and (form is None or str(r.get("episode_id") or "") == f"JUDGE-{form}")]
    if not rs:
        if LEGACY: return True, "legacy test: no calibration row"
        return False, "the film judge is not calibrated yet" if form is None else f"the film judge is not calibrated for form {form} yet"
    r = rs[-1]
    v, cur = str(_ev(r).get("version") or ""), _judge_version()
    try:
        from whatifs import filmjudge as FJ
        minus = FJ.door_minus_design(_ev(r))      # a row that fails on M4's design part ALONE passes everything the door now reads from it
    except Exception: minus = False
    if str(r.get("status") or "").strip().lower() != "pass" and not minus: return False, "the film judge's newest calibration did not pass"
    from whatifs import smallproof as SMP
    if cur and v != cur and not SMP.counts("gem_pro", r): return False, "the film judge changed since its last calibration"      # a pass counts for the judge's CURRENT version only | row 25: or its model alone was retired, and the new one passed the small proof
    ok_s, why_s = stills_proven()
    if not ok_s: return False, why_s
    return True, f"the film judge is calibrated ({v or 'no version named'}) and the {why_s[4:]}"


def _judge_version():
    """The film judge's current version (whatifs.filmjudge.version(), job 28), or "" while that module is not in this code."""
    try:
        from whatifs import filmjudge as FJ
        return str(FJ.version() or "")
    except Exception: return ""


def felt_lock():
    """Why no Short may be paid for now, in one plain sentence, or "" (he felt the scene): his cell SCENE_FELT_OK, FALSE as it ships and set by him alone.
    A story is not asked it (the desk, 23 Dec 2026): the cell is about a scene of the older road, which makes nothing while STORY_ON is TRUE."""
    from whatifs import storyshort as STY
    return "" if S("SCENE_FELT_OK", bool) or STY.on() else "no Short is started until a joined ten-second scene has made the owner feel it (the cell SCENE_FELT_OK is not TRUE)"


GOOGLE_KEY = "recharge|google"             # the ONE card about Google's money (steward.tell_account writes it too, when Google itself refuses)
GOOGLE_WHY = "Google's balance"
GOOGLE_LINE = ("Recharge Google: no new Short is started. The pipeline counts USD {left:.2f} left with Google, and one Short needs about USD {need:.2f} of it (for the {what}: "
               "without them it could never go out). Nothing is paid for meanwhile. Recharge Google: {url} - then tap I have recharged on your dashboard's Money tab and type the "
               "balance Google's own page shows now, in US dollars. If that page shows more already, typing it is enough.")
GOOGLE_UNTOLD = ("Recharge Google: no new Short is started. Google itself said that its balance ran out, and one Short needs about USD {need:.2f} of it (for the {what}: "
                 "without them it could never go out). Nothing is paid for meanwhile. Recharge Google: {url} - then tap I have recharged on your dashboard's Money tab and type the "
                 "balance that page shows now, in US dollars. It is tried again by itself every day.")
GOOGLE_WAIT_H, GOOGLE_TRY_H = 48, 24       # row 27: how long his word about a short count is waited for; how long Google's own refusal holds before it is tried again


def _since(cell, hours, now=None):
    """Is the time in this cell less than `hours` ago ("" = no)?"""
    from whatifs.core import S
    t = parse_iso(S(cell)); return bool(t) and ((now or now_utc()) - t).total_seconds() < hours * 3600


def _google_counts(form=None):
    """(left, need) in dollars: what the count says is left with Google (None = he never told an amount) and one Short's whole Google part."""
    from whatifs.core import S
    from whatifs import costguard as CG, formats as FMT, governor as G
    from whatifs.org import finance as FIN
    need = min(FIN.google_part_inr(CG.lines("short", fmt=f)) for f in ([form] if form else list(FMT.short_shares()) or ["D"])) / (S("USD_INR", float) or 117.0)
    return (G.gemini_left_usd() if G.fund_told("GEMINI_FUNDED_USD") else None), need


def google_short(form=None):
    """"" when Google's counted balance (GEMINI_FUNDED_USD less what Cost_Log says Google was paid) holds ONE Short's whole Google part (finance.google_part_inr:
    every look at the finished film included), else the card's words. form None = the cheapest form that can be picked now: the run asks again with its own.
    Row 27 (24 Dec 2026): his silence never means no film at all - an amount he never told, or a short count he did not answer for GOOGLE_WAIT_H hours, holds nothing by itself: then Google's
    own refusal does (GOOGLE_REFUSED_AT: steward.tell_account), a day at a time. SHORT_GOOGLE_HOLD_ON FALSE: never asked, as before."""
    from whatifs.core import S
    if not S("SHORT_GOOGLE_HOLD_ON", bool): return ""
    from whatifs import dash as DS
    left, need = _google_counts(form)
    if left is not None and left >= need: return ""
    by_him = left is None or S("GOOGLE_SHORT_SINCE") and not _since("GOOGLE_SHORT_SINCE", GOOGLE_WAIT_H)
    if by_him and not _since("GOOGLE_REFUSED_AT", GOOGLE_TRY_H): return ""
    from whatifs import steward as STW
    return (GOOGLE_UNTOLD if by_him else GOOGLE_LINE).format(left=max(0.0, left or 0.0), need=need, url=DS.recharge_urls()["google"], what=STW.what_stops("google", names=True))


YOUTUBE_KEY, YOUTUBE_WHY = "uploads_private|youtube_refuses", "YouTube refuses our channel"
YOUTUBE_MUTE, NO_ANSWER_KEY = "YouTube could not be asked about our channel", "door_no_answer"      # group 2b, c and d (23 Dec 2026)
YOUTUBE_LINE = ("YouTube refuses our channel, so no new Short is started and none goes out (its answer: {said}). Nothing is paid for meanwhile. Open YouTube Studio with the channel's own account "
                "and do the step it names: https://studio.youtube.com - the pipeline asks again by itself and goes on when YouTube answers.")

def youtube_refuses():
    """G2 (22 Dec 2026): what YouTube says against our channel ("" = nothing, so a Short may start; YOUTUBE_MUTE = it gave no answer, which is no yes). Asked ONLY when two or more tries
    failed since the last Short that went up there (tab Release_Sheet): a wait at our own door or for the quota is no try. SHORT_YOUTUBE_HOLD_ON FALSE: never asked, as before."""
    from whatifs.core import S
    if not S("SHORT_YOUTUBE_HOLD_ON", bool): return ""
    from whatifs import publish as PUB, release as REL
    went = lambda r: bool(str(r.get("native_id") or "").strip()); at = lambda r: str(r.get("ts") or ""); rows = [r for r in store().rows(REL.TAB) if r.get("platform") == "youtube"]
    last = max([at(r) for r in rows if went(r)] or [""])
    if sum(int(float(r.get("tries") or 0)) for r in rows if not went(r) and at(r) > last) < 2: return ""
    return PUB.yt_account(unknown=YOUTUBE_MUTE)


BY_HAND_WHY = "finished films wait to be put up by hand"
FIRST_PUSH_WHY = "two finished films wait, and none of this channel had 900 views at 48 hours yet"

FEED_WHY = "YouTube's Shorts feed shows the Shorts we upload to almost nobody, so no story Short is made and the money stays for the long films"

def skipped(why):
    """The word a Short's run gives when the door said no (`may_start`): whose door it was."""
    if why in (BY_HAND_WHY, FIRST_PUSH_WHY): return "by_hand"
    if why == FEED_WHY: return "feed"
    if why == felt_lock(): return "scene_not_felt"
    return "google_balance" if why.startswith(GOOGLE_WHY) else "youtube" if why.startswith((YOUTUBE_WHY, YOUTUBE_MUTE)) else "judge_void"


def tick_start(kind):
    """Group 2b, c (23 Dec 2026): may_start as the tick asks it. A check that crashes, or a YouTube that gives no answer, starts nothing; the first time that is one log line, the second
    time in a row (cell DOOR_NO_ANSWER) he is told once and a crash leaves its record, on which the tick's job turns red for the Repair Bot. The next answer, yes or no, ends both."""
    from whatifs import notify as NT
    from whatifs.core import S, SWALLOWED, set_setting
    n = S("DOOR_NO_ANSWER", int) + 1
    try: ok, why = may_start(kind); mute = why == YOUTUBE_MUTE
    except Exception as e:
        ok, why, mute = False, f"a check before the start stopped with {type(e).__name__}", True
        log(f"{kind}: the check before its start" + (SWALLOWED if n == 2 else " stopped: ") + scrub(str(e))[:200], "WARN")      # these words leave the record (core._swallowed), once an outage
    if not mute:
        if n > 1: set_setting("DOOR_NO_ANSWER", "0"); NT.close_key(NO_ANSWER_KEY, "the check answers again")
        return ok, why
    set_setting("DOOR_NO_ANSWER", str(n))
    if n == 2: NT.send("judge_void", f"A check before the next Short gave no answer twice in a row, so no new Short is started and nothing is paid for: {why}. It is asked again at every check and "
                       "goes on by itself; a fault of the code goes to the Repair Bot. Nothing to do.", dedupe_key=NO_ANSWER_KEY)
    return ok, why


def may_start(kind, now=None, form=None, follow=False, scene=False):
    """(ok, why) - THE question every paid start (a Short, a long video, a compilation, Case Files, the produce job's catch-ups) asks FIRST. Today it
    is judge_ready() alone. Not ready: nothing starts, and the owner is told once an outage (the line is closed when the judge is ready again).
    STAGE 1 D12: a Short asks again once its form is known, with `form` - the judge of its OWN form; that outage has its own line and key, so the
    first question's yes never closes it and its words stay true of a Short.
    C2 (desk, 22 Dec): judge_ready is earned on Shorts, so a kind outside JUDGED_KINDS is refused after it - the owner is told once that long videos
    wait (one line for ever, open or closed), and that line closes when "long" is in the list.
    follow = the start is the next film of a hit (shorts2.hand_full).
    THE DESK'S RULE (after item 1081; for every Short since the order of 22 Dec): a Short of any kind asks felt_lock before the judge; that line too is told once."""
    from whatifs import notify as NT
    from whatifs.core import S
    if S("CHANNEL_SHUT_AT"): return False, "YouTube says that our channel is closed"      # the open rows, row 11: also for a start he forces by hand
    from whatifs import shorts2 as SH
    full = SH.hand_full(follow, now)
    if full: return False, full      # row B22: no card, the films' own cards stand
    from whatifs import storyshort as STY
    if kind == "short" and not scene and STY.on():
        from whatifs import handback as HB
        if HB.feed_shut(): return False, FEED_WHY      # 1 Jan 2027: no card, handback told it at the turn; the scene Shorts go on
    if kind in OLD_LONGS and STY.on(): return False, OLD_LONGS_REST      # no card: nothing is wrong and nothing waits for him
    if kind == SETFILM:                                                 # the long film of a set (23 Dec 2026): its own judge and its own proof; every other long film is asked below, as before
        from whatifs import setjudge as SJ; return SJ.may_start(now)
    if kind == "short":
        from whatifs import unwatched as UNW
        why_c = "" if scene else UNW.claude_waits(now)
        if why_c: log(f"short: not started - {why_c}", "WARN"); return False, why_c      # C11: with its recharge card, never half made
        why_f = felt_lock()
        if why_f:
            log(f"short: not started - {why_f}", "WARN")
            try:
                if not any(r.get("dedupe_key") == FELT_KEY for r in store().rows("Owner_Actions")): NT.send("scene_wait", FELT_LINE, dedupe_key=FELT_KEY)
            except Exception as x: log(f"the line that Shorts wait for a scene he feels was not sent: {scrub(x)[:120]}", "WARN")
            return False, why_f
        try: NT.close_key(FELT_KEY, "you felt a scene")
        except Exception: pass
    ok, why = judge_ready(form); key = VOID_KEY if form is None else f"{VOID_KEY}|{form}"
    if ok:
        try: NT.close_key(key, "the film judge is ready")
        except Exception: pass
        if kind not in JUDGED_KINDS and not LEGACY:                     # C2: no proven judge can pass this kind - nothing is bought for it
            why = f"no proven film judge can pass a film of the kind '{kind}' yet"
            log(f"{kind}: not started - {why}", "WARN")
            try:
                if "long" not in JUDGED_KINDS and not any(r.get("dedupe_key") == LONG_KEY for r in store().rows("Owner_Actions")): NT.send("judge_void", LONG_LINE, dedupe_key=LONG_KEY)
            except Exception as x: log(f"the line that long videos wait was not sent: {scrub(x)[:120]}", "WARN")
            return False, why
        if kind == "long":
            try: NT.close_key(LONG_KEY, "the film judge is proven on long videos")
            except Exception: pass
        if kind in TOPIC_KINDS and not STY.on():                        # (row 25: a story never asks the topic gate, so its judge's retired model holds none) JOB 30 E9 (D-TG, D5): the topic gate is asked only once it has been proven
            from whatifs import topicgate as TPG
            if TPG.proven():
                ok_t, why_t = TPG.ready()
                if not ok_t:
                    log(f"{kind}: not started - {why_t}", "WARN")
                    try: NT.send("judge_void", TOPIC_VOID_LINE.format(why=why_t), dedupe_key=f"{VOID_KEY}|topic")
                    except Exception as x: log(f"the line that nothing is made was not sent: {scrub(x)[:120]}", "WARN")
                    return False, why_t
                try: NT.close_key(f"{VOID_KEY}|topic", "the topic gate is ready")
                except Exception: pass
        if kind == "short":
            left_g, need_g = _google_counts(form); short_g = left_g is not None and left_g < need_g      # row 27: since when the count is short and he has not answered
            from whatifs.core import set_setting
            if short_g != bool(S("GOOGLE_SHORT_SINCE")): set_setting("GOOGLE_SHORT_SINCE", iso(now or now_utc()) if short_g else "")
        words = google_short(form) if kind == "short" else ""           # G2 (22 Dec 2026): a Short begun on an empty Google balance paid its clips and was never judged
        if words:
            log(f"short: not started - {words.split('is started. ', 1)[1].split(' (its')[0]}", "WARN", public=f"short: not started - {GOOGLE_WHY} does not hold one Short")
            try: NT.send("recharge", words, tier="now", default="no new Short is started; the work goes on by itself once the balance is told", expires_h=72, dedupe_key=GOOGLE_KEY)
            except Exception as x: log(f"Google's recharge card was not sent: {scrub(x)[:120]}", "WARN")
            return False, f"{GOOGLE_WHY} does not hold one Short with the looks at its finished film"
        said = youtube_refuses() if kind == "short" else ""             # G2, break 3 of the test life: Shorts were made and paid for ten days while YouTube refused every one
        if said == YOUTUBE_MUTE: log(f"short: not started - {YOUTUBE_MUTE}, after two tries that failed; it is asked again at the next check", "WARN"); return False, YOUTUBE_MUTE
        if said:
            log(f"short: not started - {YOUTUBE_WHY} ({said})", "WARN")
            try: NT.send("uploads_private", YOUTUBE_LINE.format(said=said), tier="now", urgent=True, default="no new Short is started; the pipeline asks YouTube again at every check", dedupe_key=YOUTUBE_KEY)
            except Exception as x: log(f"the alarm that YouTube refuses was not sent: {scrub(x)[:120]}", "WARN")
            return False, f"{YOUTUBE_WHY} ({said})"
        if kind == "short":
            try: NT.close_key(YOUTUBE_KEY, "YouTube takes our Shorts again")
            except Exception: pass
        return True, why
    log(f"{kind}: not started - {why}", "WARN")
    try: NT.send("judge_void", (VOID_LINE if form is None else VOID_FORM_LINE).format(why=why), dedupe_key=key)
    except Exception as x: log(f"the line that nothing is made was not sent: {scrub(x)[:120]}", "WARN")
    return False, why


def waited_h(film_id):
    """The hours this film has waited for its verdict while a calibrated judge could look."""
    rs = _rows(film_id, WAITED)
    try: return float(_ev(rs[-1]).get("hours") or 0) if rs else 0.0
    except (TypeError, ValueError): return 0.0


def _keep(film_id, feature, ev):
    """ONE row a film for a running count (never a row a tick): the first such row is updated, or written once."""
    if _rows(film_id, feature):
        store().update_where("Feature_Ledger", {"episode_id": str(film_id), "stage": STAGE, "feature": feature}, {"evidence": json.dumps(ev), "ts": iso()})
    else: _put(film_id, feature, "counting", ev)


def _add_wait(film_id, hours, now):
    h = round(waited_h(film_id) + max(0.0, hours), 3); _keep(film_id, WAITED, {"hours": h, "at": iso(now)}); return h


def _last_sweep(now):
    """Hours since the sweep last ran (0 the first time); its stamp is one row of its own."""
    rs = _rows("SWEEP", WAITED); at = _ev(rs[-1]).get("at") if rs else ""; t = parse_iso(at) if at else None
    _keep("SWEEP", WAITED, {"at": iso(now)})
    return max(0.0, (now - t).total_seconds() / 3600.0) if t else 0.0


def _judge():
    """The per-film judge (job 29's): whatifs.filmjudge.film_verdict(film_id, kind, path) -> (status, evidence). None while it is not built."""
    try:
        from whatifs import filmjudge as FJ
    except ImportError: return None
    return getattr(FJ, "film_verdict", None)


def _trial(row):
    """The trial film (shorts2.TRIAL_KEPT): it is judged like any other and its place in the month is no question."""
    from whatifs import shorts2 as SH
    return str((row or {}).get("status") or "") == SH.TRIAL_KEPT

def waiting(now=None):
    """Made-not-public films with no verdict, never his refusals: Shorts that wait at the door or for his Approve, long videos held for want of a
    pass or waiting for his Approve. [(film id, kind, path or None)]."""
    from whatifs import shorts2 as SH
    st = store(); out = []
    for r in st.rows("Specials"):
        sid, s = str(r.get("id") or ""), str(r.get("status") or "")
        if r.get("kind") not in ("short", SETFILM) or r.get("format") == "alone" or not sid or sid.startswith(SAMPLE) or his_refusal(sid, s): continue      # alone: the long film without Shorts that the desk itself looks at (setfilm._alone_may)
        if (s == NO_VERDICT or s == "AWAITING_APPROVAL" or _trial(r) or s == SH.HAND_WAITS) and verdict(sid)[0] == "void": out.append((sid, r["kind"], None))
    for e in st.rows("Episodes"):
        ep, s = str(e.get("episode_id") or ""), str(e.get("status") or "")
        if not ep or ep.startswith(SAMPLE) or his_refusal(ep, s) or not str(e.get("yt_id") or "").strip(): continue
        if s in (NO_VERDICT, "AWAITING_APPROVAL") and verdict(ep)[0] == "void": out.append((ep, "long", None))
    return out


def _lose(film_id, kind, now):
    """A film that waited CARD_OLD_DAYS judged days with no verdict is LOST and owed: a Short in the FILE_HELD family, a long video "SKIPPED"."""
    st = store()
    if kind in ("short", SETFILM): st.update("Specials", "id", film_id, {"status": "FILE_HELD (no film verdict)"})
    else:
        e = next((x for x in st.rows("Episodes") if str(x.get("episode_id") or "") == film_id), {})
        from whatifs import makeup as MU
        note = (str(e.get("notes") or "") + " | " + MU.NO_VERDICT_NOTE).strip(" |")
        st.update("Episodes", "episode_id", film_id, {"status": "SKIPPED", "notes": note, "updated": iso(now)})


NOT_PASSED = "the film judge did not pass it, so a new Short is made in its place this month if the money holds"

def _not_passed(sid, now):
    """K2 (S3): the judge said no to a Short that waits - its card closes at once in plain words, it no longer counts as made, and its place is owed
    (one it held in an ended month is carried: makeup.lost_late). Never raises: the verdict is on record already, and the door holds the film."""
    from whatifs import notify as NT, makeup as MU
    st = store()
    try:
        row = next((r for r in st.rows("Specials") if str(r.get("id") or "") == sid), {})
        if _trial(row): NT.send("special_held", "The film judge did not pass the trial film. It stays where it is and is posted nowhere. Nothing for you to do.", (), episode=sid, dedupe_key=f"special|{sid}|judged"); return
        st.update("Specials", "id", sid, {"status": "FILE_HELD (film_verdict)"})
        MU.lost_late(row, now)
        NT.close_key(f"special|{sid}", NOT_PASSED)
    except Exception as x: log(f"Short {sid}: the judge said no, but its card or its place was not settled ({scrub(x)[:120]})", "WARN", sid)


def _set_failed(sid):
    """The judge said no to the long film of a set: its row says so and he is told once. Its Shorts stand by themselves, and no other film is owed for it."""
    from whatifs import notify as NT
    try:
        store().update("Specials", "id", sid, {"status": "FILE_HELD (film_verdict)"})
        row = next((r for r in store().rows("Specials") if str(r.get("id") or "") == str(sid)), {})
        if row.get("format") == "comic":      # a long story film is drawn again after a no: he is told only when that is over
            from whatifs import comicfilm as CF
            if not CF.goes_on(sid, _ev(_rows(sid, VERDICT)[-1])): NT.send("slot_skipped", f"The long film '{row.get('title') or sid}' is finished and stays private: its check found a fault that could not be mended.", episode=sid, dedupe_key=f"setfilm|{sid}")
            return
        if row.get("format") == "hour": NT.send("slot_skipped", "The joined film of our long films is finished and stays private: its check found a fault in it. It is kept in your Drive, and the films in it stand as they are.", episode=sid, dedupe_key=f"setfilm|{sid}"); return
        joined = str(sid).startswith("SJ")      # Job 61: a joined film of our Shorts (joinfilm.run names it so)
        NT.send("slot_skipped", "A joined film of our Shorts is finished and stays private: its check found a fault in it. The Shorts in it stand as they are." if joined else "The long film of a set is finished and stays private: its check found a fault in it. Its Shorts stand as they are.", episode=sid, dedupe_key=f"setfilm|{sid}")
    except Exception as x: log(f"set film {sid}: the judge said no, but its row or its line was not written ({scrub(x)[:120]})", "WARN", sid)


def _mended(sid, ev, kind="short"):
    """The new file of a story film whose one fault was mended after the judge's no (storyrun.again; a set's long film: setfilm.again); "" for every other film. Never raises: the no stands then."""
    try:
        if kind == SETFILM: from whatifs import setfilm as SF; return SF.again(sid, (ev or {}).get("why") or "")
        from whatifs import storyrun as STR
        return STR.again(sid, (ev or {}).get("why") or "", ev)
    except Exception as x: log(f"Short {sid} was not mended after the judge's no ({scrub(x)[:160]})", "WARN", sid); return ""


def _leave(sid, path, now):
    """JOB 62 part 1: the one look at a story film the judge passed - where would a bored stranger swipe away (leavelook.after_pass). Never raises; holds nothing."""
    try:
        from whatifs import leavelook as LL
        LL.after_pass(sid, path, now)
    except Exception as x: log(f"Short {sid}: where a stranger would leave was not asked ({scrub(x)[:120]})", "WARN", sid)


def sweep(now=None, paused=False, only=""):
    """Every tick (paused: only the stamp): nothing while the judge is not ready (those hours never count). Ready: every waiting film is judged ONCE (its verdict
    recorded; a pass goes out by the door, a fail is owed) and, while the judge gives none, its judged hours grow; past CARD_OLD_DAYS x 24 it is
    lost and owed, with one grouped line. only = the one film asked about (the trial Short of a pause: judgejob.here). Returns {"judged": [...], "lost": [...]}."""
    from whatifs.core import S
    from whatifs import notify as NT
    now = now or now_utc(); out = {"judged": [], "lost": []}
    films = [f for f in waiting(now) if not only or f[0] == only]
    if not films:                                              # JOB 26 T12 follow-up (test_third_t13): with no film waiting the hours count for none - no stamp is written every
        rs = _rows("SWEEP", WAITED)                            # idle tick; it is cleared ONCE, so the next film that waits starts from its own first sweep
        if rs and _ev(rs[-1]).get("at"): _keep("SWEEP", WAITED, {"at": ""})
        return out
    gap = _last_sweep(now)                                     # stamped on EVERY tick a film waits: an hour paused or void is never counted later
    if paused: return out
    if not judge_ready()[0]:
        own = {str(r.get("id") or "") for r in store().rows("Specials") if r.get("kind") == SETFILM and str(r.get("format") or "") in ("comic", "joined", "hour")}      # they have a judge of their own (setjudge.verdict): the Shorts' judge is not asked
        films = [f for f in films if f[1] == SETFILM and f[0] in own]
        if not films: return out
    days = S(LOST_DAYS_CELL, int); fn = _judge(); most = days * 24.0 if days > 0 else float("inf")      # the cell's 0 = off (its own note): nothing lapses
    for fid, kind, path in films:
        if fn:
            try: status, ev = fn(fid, kind, path)
            except Exception as x: status, ev = "void", {"error": scrub(x)[:120]}
            if status == "fail" and kind in ("short", SETFILM) and (new := _mended(fid, ev, kind)):      # the desk, 24 Dec 2026: one thing that can be mended is mended once and judged again, before a paid film is given up
                first = str((ev or {}).get("why") or "")
                try: status, ev = fn(fid, kind, new)
                except Exception as x: status, ev = "void", {"error": scrub(x)[:120]}
                ev = dict(ev or {}, first_no=first)
            if status in ("pass", "fail"):
                record(fid, status, ev, (ev or {}).get("digest") or sent_digest(fid), (ev or {}).get("version") or "")
                if status == "fail" and kind == "short": _not_passed(fid, now)
                if status == "pass" and kind == "short": _leave(fid, path, now)      # JOB 62 part 1: where would a bored stranger leave - one look a story film, a note
                if status == "fail" and kind == SETFILM: _set_failed(fid)
                out["judged"].append(fid); continue
        if _add_wait(fid, gap, now) >= most and not (kind == "short" and _trial(next((r for r in store().rows("Specials") if str(r.get("id") or "") == fid), {}))):
            if kind == SETFILM:      # a finished long film is never thrown away for a judge that gave no answer: it stays private and waits
                try: NT.send("slot_skipped", f"A long film has waited {days} days with no answer from the film judge. It stays private and keeps waiting; nothing is lost.", episode=fid, dedupe_key=f"doorwait|{fid}")
                except Exception as x: log(f"the line about the long film that waits at the door was not sent: {scrub(x)[:120]}", "WARN")
                continue
            _lose(fid, kind, now); out["lost"].append(fid)
    if out["lost"]:
        try: NT.send("slot_skipped", f"{len(out['lost'])} made film(s) waited {days} days with a ready film judge and no verdict: they are not posted, "
                     "and their places are owed this month if the money holds.", dedupe_key="doorlost|" + ",".join(sorted(out["lost"])))
        except Exception as x: log(f"the line about films lost at the door was not sent: {scrub(x)[:120]}", "WARN")
    return out
