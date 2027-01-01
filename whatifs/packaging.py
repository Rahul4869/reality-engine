"""Title and thumbnail pairs per video, the owner pick, rotation in the first 48 hours, hook shapes and the ad-risk check. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, re
import datetime as dt
from whatifs.core import S, log, store, iso, now_utc, parse_iso, env, FAKE, set_setting, scrub
from whatifs import notify as NT

# Hook shapes adapted (ideas only, not installed) from the MIT-licensed open-source YouTube agent skill pack; credited in docs/ARCHIVE/CHANGES.md (history).
HOOK_SHAPES = {"statistic": "The Statistic (a number with its stated source)", "contrarian": "Contrarian Flip", "reveal": "The Reveal", "clock": "The Clock",
               "question": "The Question", "impossible": "The Impossible Claim", "comparison": "The Comparison", "list": "The List", "superlative": "The Superlative"}

TITLE_BRIEF = ("TITLES (v9.2): every title must STOP THE SCROLL in under a second. Use these shapes across the three titles: "
               "(1) BOLD CLAIM + QUESTION - a shocking statement, then a dare ('Your Reflection Is 1.4 Seconds Late. Is It Still You?'); "
               "(2) IMPOSSIBLE CLAIM - one flat sentence that sounds wrong ('Light Just Lost a Race to Your Cat'); "
               "(3) CONTRARIAN / SHOCK DETAIL - a concrete number or image that pierces ('In This Apartment, Your Toothbrush Arrives Before You Do'). "
               "Natural, grammatical English (no 'What Happens If Light Walked'), 5-10 words, 'you/your' where it fits, a concrete number or image, "
               "no clickbait words (shocking, insane, you won't believe), no gore / injury / profanity words (imply the danger - 'Your Blood Starts Boiling in "
               "90 Seconds' - advertisers limit ads on titles that describe harm). Lead with the WEIRDEST, most jarring angle you can defend: a plain promise statement "
               "('What Would Happen If...', 'Here's Why...') is the LAST resort, never the first title. Every claim must be one the video puts on trial and answers "
               "(true OR false) - never a promise the video does not keep (YouTube treats misleading titles as spam, and viewers who feel tricked leave in seconds).")

def hook_shape_brief(recent=()):
    """Text for the packager / writer: pick ONE shape, never the last two used; a statistic needs its source."""
    allowed = [k for k in HOOK_SHAPES if k not in list(recent)[-2:]]
    return ("HOOK SHAPE: open with ONE of " + "; ".join(HOOK_SHAPES[k] for k in allowed) + ". Name it in the JSON as \"hook_shape\" (" + "|".join(allowed) +
            "). A Statistic must name its source in the same line.")

def _words(t): return {w for w in re.findall(r"[a-z0-9']+", str(t or "").lower()) if len(w) > 2}

def coherent(title, thumb):
    """Pair coherence: the thumbnail words ADD to the title (at most one shared word) and are 1-4 words."""
    tw = str(thumb or "").split()
    return 1 <= len(tw) <= 4 and len(_words(title) & _words(thumb)) <= 1

def _challenger_titles(pkg, spine, episode):
    """v12 V4b step 8b (memo 3.8 B5, CARD TITLE; DQ 2): ONE second title set from role challenger joins the packager's set BEFORE the ordering and the
    validation of titles (nothing after that point changes). [] without an episode, when the card is not drawn, or when the call failed (logged)."""
    from whatifs import models as M
    from whatifs.core import log, scrub
    if not episode or not M.challenger("title", episode): return []
    try:
        out = M.ask(M.challenger_role(), "Write up to 3 YouTube titles for the SAME video, each a different angle of its premise. " + TITLE_BRIEF + ' Return JSON only: {"titles": ["...", "..."]}',
                    "PREMISE: " + str((spine or {}).get("premise") or "")[:300] + "\nTHE CURRENT TITLE: " + str(pkg.get("title") or "")[:120], episode=episode, fake_key="challenger_title", max_tokens=800, temperature=0.9)
    except Exception as e: log(f"title challenger skipped: {scrub(e)}", "WARN", episode); return []
    th = pkg.get("thumb_text_c") or pkg.get("thumb_text")
    return [(str(t).strip(), th) for t in ((out.get("titles") if isinstance(out, dict) else None) or [])[:3] if str(t or "").strip()]

def variants(pkg, spine=None, episode=None):
    """Up to PKG_VARIANTS (title, thumb_text) pairs: A = the chosen package, B = its rescue title, C = the best other candidate that passes the title linter
    and the pair-coherence check. Never the source title of an outlier (demand) premise."""
    from whatifs import growth as GR
    spine = spine or {}; n = max(1, min(3, S("PKG_VARIANTS", int)))
    src = str((spine.get("show_plan") or {}).get("demand_evidence", {}).get("title") or "")
    cands = [(pkg.get("title"), pkg.get("thumb_text"))]
    cands += [(pkg.get("title_b"), pkg.get("thumb_text_b") or pkg.get("thumb_text"))]
    for t in (pkg.get("titles") or []) + (spine.get("title_candidates") or []):
        cands.append((t, pkg.get("thumb_text_c") or pkg.get("thumb_text")))
    n_w = len(cands); chal = _challenger_titles(pkg, spine, episode)
    cands += chal                                                     # v12 V4b step 8b: before the ordering and the validation below
    duel_of = [c for c in cands if str(c[0] or "").strip()]      # v12 B8b step 2 point 3: the candidates as they were MADE (the packager's first, the challenger's after), before any ordering; RUL-GJ J9-3: every run files its row
    makers = [("w" if i < n_w else "c") for i, c in enumerate(cands) if str(c[0] or "").strip()]
    from whatifs import v91 as V91
    live = bool(str(pkg.get("title") or "").strip())                 # v9.3 (fix): A is the pair already LIVE on YouTube (episode.py uploads pkg["title"]);
    if V91.on("TITLE_SHOCK_ON"):                                      # v9.2: natural English first, then the strongest scroll-stopper; v9.3: only B / C are re-ranked
        order = {t: i for i, t in enumerate(rank_titles([c[0] for c in cands]))}
        cands = cands[:1] + sorted(cands[1:], key=lambda c: order.get(c[0], 99)) if live else sorted(cands, key=lambda c: order.get(c[0], 99))
    out, seen = [], set()
    for j, (t, th) in enumerate(cands):
        t = str(t or "").strip(); th = str(th or "").strip(); pin = live and j == 0      # the live pair is recorded as A as it is (never dropped or re-ranked)
        if not t or t.lower() in seen: continue
        if not pin and GR.title_issues(t, th): continue
        if not pin and V91.on("TITLE_SHOCK_ON") and natural_issues(t): continue         # v9.2: never a clunky title
        if not pin and src and len(_words(t) & _words(src)) / max(1, len(_words(t))) > 0.5: continue
        if not coherent(t, th): th = " ".join(GR.thumb_words(th or t, 3).split()[:3]) if hasattr(GR, "thumb_words") else th
        if not coherent(t, th) and not pin: continue
        seen.add(t.lower()); out.append({"key": "ABC"[len(out)], "title": t, "thumb_text": th})
        if len(out) >= n: break
    _title_duel(duel_of, makers, out, episode)
    return out or [{"key": "A", "title": str(pkg.get("title") or ""), "thumb_text": str(pkg.get("thumb_text") or "")}]

def _title_duel(js, makers, out, episode):
    """v12 B8b step 2 point 3 (CARD TITLE): the duel of the packager's titles and the challenger's. Card TITLE has no jury - its judge is CODE: `rank_titles`' own key
    (natural first, then the shock score; higher = better, equal keys = a tie, never "the title listed first"). `win` = the title APPLIED: variant A
    (RUL-GJ J9-2: the live pair, or the ranking's first when nothing is live) - never a B / C test title. Every run files its row (a run with no challenger = one maker = the no-duel row)."""
    from whatifs import models as M
    from whatifs.core import log, scrub
    try:
        from whatifs.org import learning as LRN
        wk, ck = M.route(M.WRITER_OF["title"])[0], M.route("challenger")[0]; titles = [str(c[0]).strip() for c in js]
        scores = [(not natural_issues(t), shock_score(t)) for t in titles]
        first = out[0]["title"] if out else None      # RUL-GJ J9-2: the title APPLIED is variant A (the live pair, or the ranking's first when nothing is live)
        LRN.duel("title", episode, [wk if m == "w" else ck for m in makers], {"scores": scores}, titles, win=(titles.index(first) if first in titles else None), judge="rank_titles")
    except Exception as e: log(f"title duel not written: {scrub(e)}", "WARN", episode)

def approval_due():
    """True while fewer than THUMB_APPROVAL_FIRST_N videos have been scheduled."""
    eps = [e for e in store().rows("Episodes") if e.get("yt_id")]
    return len(eps) < S("THUMB_APPROVAL_FIRST_N", int)

def pick_link(ep, key):
    from urllib.parse import quote
    repo = env("GH_REPO")
    return f"https://github.com/{repo}/issues/new?title={quote(f'PICK {ep} {key}')}&body={quote('Press Submit new issue. The robot applies your pick.')}" if repo else ""

def record(ep, vid, vs, thumbs):
    """Store the variants with the episode (Packaging_Tests rows, status READY) and, while approvals are due, email the owner ONE message with one-click picks.
    The video is already uploaded with A, so nothing waits on the owner; a pick arriving after THUMB_APPROVAL_HOURS is ignored."""
    rows = [{"episode_id": ep, "yt_id": vid, "variant": v["key"], "title": v["title"], "thumb_text": v["thumb_text"], "thumb_file": thumbs.get(v["key"], ""),
             "status": "LIVE" if v["key"] == "A" else "READY", "window_start": "", "window_end": "", "views_start": "", "views_end": "", "views_per_hour": "",
             "ctr": "", "picked_by": "", "created": iso()} for v in vs]
    store().append("Packaging_Tests", rows)
    if approval_due() and len(vs) > 1 and S("THUMB_APPROVAL_ON", bool):
        from whatifs import publish as PUB
        li = "".join(f"<li><b>{v['key']}</b>: {v['title']} — thumbnail text “{v['thumb_text']}” <a href='{pick_link(ep, v['key'])}'>Pick {v['key']}</a></li>" for v in vs)
        dl = pick_deadline(ep); when = NT.his_time(dl) if dl else f"{S('THUMB_APPROVAL_HOURS')} hours"
        btns = [("Keep A" if v["key"] == "A" else f"Pick {v['key']}", f"PICK {ep} {v['key']}") for v in vs]      # v12 B-OWNER: the mail's own picks, one tap each
        hrs = max(0.01, (dl - now_utc()).total_seconds() / 3600) if dl else S("THUMB_APPROVAL_HOURS", float)        # the card expires at the pick deadline
        try: NT.mail("title_pick", "Pick the title + thumbnail of your next long video", buttons=btns, episode=ep, default="A goes out", expires_h=hrs, html="<p>The video is scheduled with A: Keep A leaves it so; " + " or ".join(f"Pick {v['key']}" for v in vs if v["key"] != "A") + f", tapped before <b>{when}</b> (2 hours before release), "
                       f"switches it to that one before release; no pick = A stays.</p><ul>{li}</ul>"
                       f"<p>Optional, after release: YouTube's own A/B test (Studio on a computer, or Chrome on your phone with Desktop site): "
                       f"<a href='https://studio.youtube.com/video/{vid}/edit'>open this video in Studio</a> → A/B Testing.</p>")
        except Exception as e: log(f"packaging pick email not sent: {str(e)[:120]}", "WARN", ep)
    return rows

def native_test(ep):
    """v9.3.1 (L5): the owner chose YouTube's own Test & Compare for this video (Studio, desktop site). The rescue stands aside for it. Returns the link."""
    st = store(); e = next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), None)
    if not e:      # a drawn long film: its row of the click rules holds the mark (clickrules.after_posting leaves it alone)
        from whatifs import clickrules as CK
        vid = CK.row(ep).get("vid")
        if not vid:
            sf = next((r for r in st.rows("Specials") if str(r.get("id")) == ep), {})
            vid = str(sf.get("yt_id") or "")
        if vid: CK.note(ep, own_test=True, own_test_at=iso(), **({} if CK.row(ep).get("vid") else {"vid": vid}))
        return f"https://studio.youtube.com/video/{vid}/edit" if vid else ""
    if not e.get("yt_id"): return ""
    st.update("Episodes", "episode_id", ep, {"pkg_check": {"action": "native test: YouTube A/B Testing (the rescue stands aside)", "at": iso()}})
    return f"https://studio.youtube.com/video/{e['yt_id']}/edit"

def may_edit(e, now=None, clock=True):
    """v12 V4b step 2 (B4 the doors, ALGORITHM A5, A6): may code change this public video's title or thumbnail now? (ok, why) for an Episodes row.
    Refused (a) while its pkg_check holds a YouTube Test & Compare mark younger than PKG_TEST_DAYS, (b) while the video is younger than
    VERDICT_EDIT_DAYS_LONG days from its slot. A mark whose time, or a slot that cannot be read, is refused (its clock is unknown). WHO NEVER ASKS:
    his own pick before release (apply_pick) and the first thumbnails. ANTI_MYTH_ON FALSE: (True, ""). clock=False (v12 V4b step 6c, act c:
    Part 2's link in the flagship's description at its first hours) asks rule (a) alone."""
    from whatifs import handback as HB
    if why := HB.hands_off(e.get("slot_et"), now): return False, why      # 2 Jan 2027
    if not S("ANTI_MYTH_ON", bool): return True, ""
    now = now or now_utc(); pk = e.get("pkg_check")
    try: pk = pk if isinstance(pk, dict) else (json.loads(pk) if str(pk or "").strip() else {})
    except Exception: pk = {}
    if str((pk or {}).get("action") or "").startswith("native test"):
        t = parse_iso(pk.get("at")); days = S("PKG_TEST_DAYS", float)
        if not t or now - t < dt.timedelta(days=days): return False, f"his YouTube A/B Testing runs ({days:g} days from its start): nothing is edited inside a test"
    if not clock: return True, ""
    t = parse_iso(e.get("slot_et")); days = S("VERDICT_EDIT_DAYS_LONG", float)
    if not t: return False, "its slot cannot be read, so its clock is unknown"
    if now - t < dt.timedelta(days=days): return False, f"it is younger than {days:g} days: nothing is edited before its clock"
    return True, ""

def pick_deadline(ep):
    """v9.3.1 (L4): the last moment a pick is applied = the episode's slot minus PICK_DEADLINE_BEFORE_SLOT_H. None when the slot is unknown."""
    e = next((r for r in store().rows("Episodes") if r.get("episode_id") == ep), None)
    slot = parse_iso((e or {}).get("slot_et"))
    return slot - dt.timedelta(hours=S("PICK_DEADLINE_BEFORE_SLOT_H", float)) if slot else None

def taste_brief():
    """v9.3.1 (L4): the owner's own picks become a taste signal for the Packager (same idea as the premise taste examples, K81)."""
    try: picks = json.loads(S("TASTE_TITLES") or "[]")
    except Exception: picks = []
    if not picks: return ""
    lines = "; ".join(f'chose "{p.get("chose", "")}" over "{p.get("over", "")}"' for p in picks[-8:])
    return "OWNER TASTE (the owner's own picks over the machine's first choice; lean toward what they chose, never copy): " + lines

def _remember_pick(rows, key):
    a = next((r for r in rows if r.get("variant") == "A"), {}); c = next((r for r in rows if r.get("variant") == key), {})
    if key == "A" or not c.get("title"): return
    try: picks = json.loads(S("TASTE_TITLES") or "[]")
    except Exception: picks = []
    picks = (picks + [{"chose": str(c.get("title"))[:90], "over": str(a.get("title", ""))[:90], "thumb": str(c.get("thumb_text", ""))[:30]}])[-12:]
    set_setting("TASTE_TITLES", json.dumps(picks, ensure_ascii=False))

def _pick_reply(ep, text):
    try:
        from whatifs import publish as PUB
        t = next((str(x.get("title")) for x in store().rows("Episodes") if x.get("episode_id") == ep and x.get("title")), "")      # TOOLS PART B W6: its title, never its id
        NT.mail("pick_ack", f"Your pick for {repr(t) if t else 'your next long video'}: {text}", "<p>Nothing to do.</p>", episode=ep, dedupe_key=NT.said_key("pick_ack", ep, text))      # TOOLS PART B W1: never "applied: B. applied: B"
    except Exception as e: log(f"pick reply not sent: {str(e)[:120]}", "WARN", ep)

def apply_pick(title):
    """'PICK EP<id> B' from the owner's one-click issue (and later WhatsApp / Mission Control). v9.3.1 (L4): applied until PICK_DEADLINE_BEFORE_SLOT_H
    before the slot (was: THUMB_APPROVAL_HOURS after the rows were created, which silently refused picks sent later the same day); every pick gets a reply."""
    from whatifs import publish as PUB
    m = re.match(r"^PICK (EP\d{6,14}) ([ABC])$", str(title or "").strip())
    if not m: raise SystemExit("usage: python -m whatifs.cli pkgpick 'PICK EP<id> B'")
    ep, key = m.groups(); st = store()
    rows = [r for r in st.rows("Packaging_Tests") if r.get("episode_id") == ep]
    row = next((r for r in rows if r.get("variant") == key), None)
    if not row: return f"no variant {key} for {ep}"
    dl = pick_deadline(ep)
    if dl is None:
        t0 = parse_iso(row.get("created"))
        late = not t0 or (now_utc() - t0).total_seconds() > S("THUMB_APPROVAL_HOURS", float) * 3600
    else: late = now_utc() > dl
    if late:
        msg = "too late: A is live (picks close 2 hours before release)"; _pick_reply(ep, msg); return msg
    _switch(row)
    _remember_pick(rows, key)
    for r in rows: st.update_where("Packaging_Tests", {"episode_id": ep, "variant": r["variant"]}, {"status": "LIVE" if r["variant"] == key else "READY",
                                                                                                      "picked_by": "owner" if r["variant"] == key else r.get("picked_by", "")})
    for r in NT.open_rows():                                      # FINISHED BY FABLE (CA2-6): a pick made on any road (the dashboard, the e-mail's link) closes its card - no stale "Keep A" on WhatsApp
        if r.get("kind") == "title_pick" and r.get("episode_id") == ep: st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": f"PICK {ep} {key}"})
    _pick_reply(ep, f"applied: {key}")
    return f"{ep}: variant {key} applied"

def _switch(row):
    from whatifs import publish as PUB
    import os, tempfile
    PUB.yt_set_title(row["yt_id"], row["title"])
    tf = str(row.get("thumb_file") or "")
    if tf:
        try:
            if tf.startswith("drive:"):
                p = os.path.join(tempfile.mkdtemp(), "thumb.jpg"); PUB.drive_download(tf[6:], p); tf = p
            PUB.yt_thumbnail(row["yt_id"], tf)
        except Exception as e: log(f"thumbnail switch failed: {str(e)[:120]}", "WARN", row.get("episode_id"))

def rotate_tick():
    """Called by every tick: inside PKG_ROTATE_HOURS after release, each variant gets an equal window; views per hour (and CTR if available) per window
    are recorded; at the end the best one is put back for good. Bounded: one switch per window, at most 3 windows per video."""
    if not S("PKG_ROTATE_ON", bool): return 0
    from whatifs import publish as PUB, ypp as YPP, handback as HB
    if YPP.in_review(): return 0
    st = store(); n = 0; hours = S("PKG_ROTATE_HOURS", float)
    by = {}
    for r in st.rows("Packaging_Tests"): by.setdefault(r.get("episode_id"), []).append(r)
    eps = {e["episode_id"]: e for e in st.rows("Episodes") if e.get("yt_id")}
    for ep, rows in by.items():
        e = eps.get(ep); rel = parse_iso((e or {}).get("slot_et"))
        if not e or not rel or len(rows) < 2 or any(r.get("status") in ("WINNER", "NO_TEST") for r in rows) or any(r.get("picked_by") == "owner" for r in rows): continue
        age = (now_utc() - rel).total_seconds() / 3600 - max(0.0, S("PKG_ROTATE_START_H", float))      # v9.3: A keeps the launch window; the test clock starts later
        if age < 0 or HB.hands_off(rel): continue
        win = hours / len(rows); k = min(len(rows) - 1, int(age // win)) if age < hours else len(rows)
        live = next((r for r in rows if r.get("status") == "LIVE"), rows[0])
        try: v_now = float(PUB.yt_views(e["yt_id"]) or 0)
        except Exception: v_now = None
        if not any(r.get("window_start") for r in rows) and v_now is not None and v_now < S("PKG_ROTATE_MIN_VIEWS", float):
            for r_ in rows:                                                                                               # v9.3: too few views = noise; decided once.
                if r_["variant"] != live["variant"]: st.update_where("Packaging_Tests", {"episode_id": ep, "variant": r_["variant"]}, {"status": "NO_TEST"})      # A stays LIVE
            st.update("Episodes", "episode_id", ep, {"pkg_check": ""})                                                    # the v8.5 rescue may act again
            log(f"packaging test {ep}: not run ({v_now:.0f} views at its start, below PKG_ROTATE_MIN_VIEWS) - A stays", episode=ep); continue
        def close(r):
            t1 = parse_iso(r.get("window_start")) or rel; h = max(0.1, (now_utc() - t1).total_seconds() / 3600)
            vph = (v_now - float(r.get("views_start") or 0)) / h if v_now is not None and r.get("views_start") not in ("", None) else ""
            st.update_where("Packaging_Tests", {"episode_id": ep, "variant": r["variant"]}, {"window_end": iso(), "views_end": v_now if v_now is not None else "", "views_per_hour": vph,
                                                                                          "status": "TESTED"})
        if k >= len(rows):                                            # the test is over: the best window wins
            ok, why = may_edit(e)                                      # v12 V4b step 2: asked before the switch, and before any window is closed
            if not ok: log(f"packaging test {ep}: the winner is not switched yet - {why}", episode=ep); continue
            if live.get("status") == "LIVE": close(live)
            done = [r for r in st.rows("Packaging_Tests") if r.get("episode_id") == ep]
            best = max(done, key=lambda r: float(r.get("views_per_hour") or 0)); _switch(best)
            st.update_where("Packaging_Tests", {"episode_id": ep, "variant": best["variant"]}, {"status": "WINNER"}); n += 1
            log(f"packaging test {ep}: variant {best['variant']} wins ({best.get('views_per_hour')} views/hour)", episode=ep); continue
        want = rows[k]
        if live.get("variant") != want["variant"] or not live.get("window_start"):
            if live.get("variant") != want["variant"]:
                ok, why = may_edit(e)                                  # v12 V4b step 2: asked before the switch, and before the window is closed
                if not ok: log(f"packaging test {ep}: variant {want['variant']} is not switched in yet - {why}", episode=ep); continue
            if live.get("window_start"): close(live)
            if live.get("variant") != want["variant"]: _switch(want)
            st.update_where("Packaging_Tests", {"episode_id": ep, "variant": want["variant"]}, {"status": "LIVE", "window_start": iso(), "views_start": v_now if v_now is not None else ""})
            n += 1
    return n


# ---------------------------------------------------------------- v9.2: natural English + the "stop-scrolling" score (K109)
_PAST = r"(?:walked|moved|stopped|happened|became|turned|went|froze|melted|vanished|disappeared|doubled|slowed|flipped)"
STALE = [r"^everyone is wrong about", r"\byou won'?t believe\b", r"\bshocking\b", r"\bgone wrong\b", r"\bmust see\b", r"\binsane\b"]

AD_HARD = re.compile(r"\b(blood(?:y|ied|bath)?|gore|gory|guts|corpses?|dead bod(?:y|ies)|murder\w*|suicid\w*|self[- ]harm|tortur\w*|massacre\w*|dismember\w*|decapitat\w*|"
                     r"mutilat\w*|behead\w*|slaughter\w*|bleed(?:s|ing)? out|entrails|severed|f+u+c+k\w*|sh[i1]t\w*|bitch\w*|nsfw|graphic content)\b", re.I)

def ad_risk(text):
    """v9.3 (AD_SAFE_ON): words that pull advertiser limits when they DESCRIBE harm (gore, injury detail, profanity). Plain stakes words (danger, survive,
    deadly, boiling, crushed, die) are allowed: the channel implies danger, it never shows it. Returns the hits ([] = safe)."""
    try:
        if not S("AD_SAFE_ON", bool): return []
    except Exception: pass
    return sorted({m.group(0).lower() for m in AD_HARD.finditer(str(text or ""))})

def natural_issues(title):
    """Odd English a viewer trips over (code only): present 'What Happens If' + past verb, 'If X Walked' after a present clause, a doubled 'what if',
    a dangling 'if' / 'about', clickbait clichés. Empty list = reads naturally."""
    t = " " + str(title or "").strip().lower() + " "; out = []
    if re.search(r"\bwhat happens if\b[^?]*\b" + _PAST + r"\b", t): out.append("tense clash: 'What Happens If ... <past verb>' (use 'What Would Happen If' or the present tense)")
    if re.search(r"\b(is|are|happens)\b[^?]*\bif\b[^?]*\b" + _PAST + r"\b", t) and "would" not in t: out.append("tense clash: a present clause with a past 'if' clause")
    if t.count("what if") > 1: out.append("'what if' twice")
    if re.search(r"\b(if|about|of|the|a|and|to)\s*[?!.]?\s*$", t): out.append("ends on a dangling word")
    for rx in STALE:
        if re.search(rx, t): out.append("cliche opener / clickbait word"); break
    return out

def shock_score(title):
    """0-10: how hard a title stops a scroll, by its SHAPE (code only): a bold claim, a question that dares the viewer, a concrete number or unit,
    'you / your', a contradiction or an impossible pairing, short and punchy. Accuracy is the writers' job (the video answers every claim)."""
    t = str(title or ""); tl = t.lower(); w = re.findall(r"[A-Za-z0-9.']+", t); sc = 0.0
    if re.search(r"\b(is|are|was|will|can|just|already|never|always|every|nobody|no one)\b", tl) and "?" not in t[:-1]: sc += 1.5      # a bold statement
    if t.rstrip().endswith("?"): sc += 1.5
    if re.search(r"\?\s*\S", t) or re.search(r"[.,:\-–—]\s+(and|but|so)?\s*\w+.*\?$", t): sc += 1.0                    # claim + question (two beats)
    if re.search(r"\d", t): sc += 1.5
    if re.search(r"\b(you|your|you're)\b", tl): sc += 1.0
    if re.search(r"\b(alive|late|backward|backwards|frozen|wrong|impossible|faster than|slower than|disappear|vanish|eat|swallow|breathe|survive|seconds)\b", tl): sc += 1.5      # v9.3: no bonus for 'dead' / 'scream'
    if ad_risk(t): sc -= 3.0                                                                                         # v9.3: an advertiser-risk title ranks last
    if re.search(r"\b(but|actually|already|still|never)\b", tl): sc += 0.5
    if 5 <= len(w) <= 10: sc += 1.0
    if re.match(r"\s*(what would happen if|what happens if|here'?s why|why does|how does|the science of)\b", tl): sc -= 1.5      # v9.2: a plain promise opener ranks last
    if natural_issues(t): sc -= 3.0
    return round(max(0.0, min(10.0, sc)), 2)

def rank_titles(titles):
    """Natural first, then the highest stop-scrolling score; ties keep the packager's order."""
    return sorted([t for t in titles if str(t or "").strip()], key=lambda t: (bool(natural_issues(t)), -shock_score(t)))

# ---------------------------------------------------------------- JOB 4 (c): his optional one-tap - YouTube's own A/B test, kept ready (switch NATIVE_TEST_REMINDER_ON)
AB_READY_DAYS = 14        # K8 (MEND list): YouTube's Test & Compare is told only for a long video out in the last this many days
AB_FIRST_TICK_MAX = 2     # K8: the first tick (no A/B row ever told) tells at most this many, the newest - never a flood of old videos

def _films_due(now, told):
    """JOB K45: (when public, id, YouTube's id) of each drawn long film of tab Specials, public in the last AB_READY_DAYS with its covers kept, whose test
    was never offered. One whose end-screen card (hdgate.film_cards) is still to come waits for it: that card carries the offer, one visit for him."""
    from whatifs import clickrules as CK, hdgate as HG, setfilm as SF, shown as SHOWN, storyshort as ST
    kept = {str(r.get("id")) for r in ST.rows(SF.MADE)}
    sent = {str(r.get("dedupe_key")) for r in store().rows("Owner_Actions") if r.get("kind") == "end_screen"}
    cards_run = S("HD_GATE_ON", bool) or S("TWO_SCREENS_ON", bool)      # hdgate.long_tick sends them only then
    due = []
    for r, at in SHOWN.long_films(now):
        fid = str(r.get("id")); made = parse_iso(str(r.get("ts")))
        if fid in told or f"{fid}|covers" not in kept or (now - at).total_seconds() > AB_READY_DAYS * 86400: continue
        if cards_run and f"end_screen|{fid}" not in sent and (not made or now - made <= dt.timedelta(days=HG.FILM_CARD_DAYS)): continue
        if CK._test_offered(fid) or CK.row(fid).get("own_test"): continue
        due.append((at, fid, str(r.get("yt_id"))))
    return due

def _film_card(fid, vid, now):
    """The click rules' own test card (the Studio link, the titles, both thumbnails). 1 = sent. A film that cannot be offered is looked at once a day."""
    from whatifs import clickrules as CK
    if str(CK.row(fid).get("test_tried") or "")[:10] == iso(now)[:10]: return 0
    CK.note(fid, now, test_tried=iso(now))
    try: return 1 if CK._test_card(fid, vid, now) else 0
    except Exception as x: log(f"long film {fid}: its A/B test card was not sent: {scrub(x)[:120]}", "WARN", fid); return 0

def ab_ready(now=None):
    """Every tick: once a long video with two or more title and thumbnail pairs (Packaging_Tests) is out (its slot passed), ONE optional row tells
    him YouTube's own Test & Compare is ready (Studio on a computer; Shorts are not eligible): the Studio link, each title and its thumbnail in his
    Drive. His tap "I started it" marks the test (`native_test`), so code edits nothing of the video inside it (`may_edit`). Nothing waits for him.
    JOB K45: a drawn long film of tab Specials gets the same one card (`_films_due`). Returns how many were told."""
    if not S("NATIVE_TEST_REMINDER_ON", bool): return 0
    from whatifs.dash import PUBLIC_LONG                                      # REVIEW1 A3: the one list of a long video's statuses once it is public
    now = now or now_utc(); st = store(); n = 0
    told = {r.get("episode_id") for r in st.rows("Owner_Actions") if r.get("kind") == "ab_ready"}
    by = {}; due = []
    for r in st.rows("Packaging_Tests"): by.setdefault(r.get("episode_id"), []).append(r)
    for e in st.rows("Episodes"):
        ep = e.get("episode_id"); rows = sorted(by.get(ep, []), key=lambda r: str(r.get("variant") or "")); rel = parse_iso(e.get("slot_et"))
        if ep in told or not e.get("yt_id") or len(rows) < 2 or not rel or rel > now: continue
        if str(e.get("status") or "").upper() not in PUBLIC_LONG: continue      # REVIEW1 A3: only a film that is really public (never killed, held, taken down or stuck private)
        if (now - rel).total_seconds() > AB_READY_DAYS * 86400: continue      # K8 (MEND list, review 10): a long video out in the last AB_READY_DAYS only
        due.append((rel, e, rows))
    due += [(at, {"episode_id": fid, "yt_id": vid}, None) for at, fid, vid in _films_due(now, told)]
    due.sort(key=lambda x: x[0], reverse=True)
    for rel, e, rows in (due if told else due[:AB_FIRST_TICK_MAX]):           # K8: its first tick tells at most AB_FIRST_TICK_MAX, the newest
        ep = e.get("episode_id")
        if rows is None: n += _film_card(ep, e["yt_id"], now); continue
        pairs = " ".join(f"{r.get('variant')}: {str(r.get('title') or '')[:100]}" + (f" (thumbnail https://drive.google.com/file/d/{str(r.get('thumb_file'))[6:]}/view)"
                         if str(r.get("thumb_file") or "").startswith("drive:") else "") + "." for r in rows)
        NT.send("ab_ready", f"Optional: YouTube's own A/B test is ready for \"{str(e.get('title') or ep)[:80]}\" - {len(rows)} titles and thumbnails. "
                f"On your phone: open https://studio.youtube.com/video/{e['yt_id']}/edit in Chrome, tick Desktop site in Chrome's menu, then choose A/B Testing (or open it on a computer). "
                f"Tap I started it and the pipeline changes nothing of this video while the test runs; Leave it closes this note. {pairs}",
                [("I started it", f"NATIVETEST {ep}"), ("Leave it", "OK")], episode=ep, tier="week", dedupe_key=f"ab_ready|{ep}")
        n += 1
    return n

def _ab_answer(row, choice):
    p = str(choice).split()
    if len(p) >= 2 and p[0].upper() == "NATIVETEST":
        return f"noted: the pipeline changes nothing of this video for {S('PKG_TEST_DAYS', float):g} days" if native_test(p[1]) else "that video is not on record"
    return "recorded"

# ---------------------------------------------------------------- JOB 4B F3: his optional title pick for a Short (switch SHORT_TITLE_PICK_ON)
SHORT_TITLE_STATES = ("AWAITING_APPROVAL", "APPROVED", "QUEUED", "POSTED", "UPLOAD_WAITING")      # a Short on its way out or out (never a held one); K8 (MEND list, review 11): never "MADE" - a Short not handed over, or kept, never goes out with title 1

def short_titles(row):
    """Up to three titles of a Short from what its record already holds (no paid call): 1 its own title (it goes out with it), then its premise and
    its first spoken line where each reads as a title (at most 60 characters - the Short's own title rule - natural, not the same as another)."""
    first = " ".join(str(row.get("title") or "").split())
    if not first: return []
    lines = [l.strip() for l in str(row.get("script") or "").splitlines() if l.strip()]
    seen = {first.lower()}; out = [first]
    cands = [" ".join(str(x or "").split()) for x in (row.get("premise"), lines[0] if lines else "")]
    if str(row.get("format") or "").upper() == "D": cands = [c for c in cands if "?" not in c]      # STAGE 1 D1: a form-D title is never a question (its premise is one)
    for t in rank_titles([c for c in cands if c and len(c) <= 60 and not natural_issues(c)]):
        if t.lower() not in seen: seen.add(t.lower()); out.append(t)
    return out[:3]

def short_title_ready(now=None):
    """Every tick and after each Short job: ONE optional card for a Short made in the last SHORT_TITLE_PICK_HOURS with two or three titles at hand -
    Keep 1 / Use 2 / Use 3. The Short goes out with title 1 and waits for nothing; his silence keeps it. Returns how many were told."""
    if not S("SHORT_TITLE_PICK_ON", bool): return 0
    now = now or now_utc(); st = store(); n = 0; hrs = S("SHORT_TITLE_PICK_HOURS", float)
    told = {r.get("episode_id") for r in st.rows("Owner_Actions") if r.get("kind") == "short_title"}
    for r in st.rows("Specials"):
        sid = r.get("id"); t0 = parse_iso(r.get("made"))
        if r.get("kind") != "short" or not sid or sid in told or not t0 or (now - t0).total_seconds() > hrs * 3600: continue
        if not str(r.get("status") or "").upper().startswith(SHORT_TITLE_STATES): continue
        if str(r.get("format") or "").upper() == "B": continue      # REVIEW1 A1 (area 1 no. 8): a format B title carries its series and day - no other title keeps them
        ts = short_titles(r)
        if len(ts) < 2: continue
        left = max(0.01, hrs - (now - t0).total_seconds() / 3600)
        NT.send("short_title", f'Title 1 "{ts[0]}", or tap 2 "{ts[1]}".' + (f' Or 3 "{ts[2]}".' if len(ts) > 2 else "")      # on his phone: two lines carry the three
                + " It goes out with 1 and nothing waits for you; a later tap switches it.",
                [("Keep 1", f"STITLE {sid} 1")] + [(f"Use {k}", f"STITLE {sid} {k}") for k in range(2, len(ts) + 1)],
                episode=sid, tier="now", default="title 1 stays", expires_h=left, dedupe_key=f"short_title|{sid}")
        n += 1
    return n

def apply_short_title(sid, k, now=None):
    """His tap Use 2 / Use 3: the Short's record carries the title (the upload reads it); a Short already on YouTube gets it there too."""
    st = store(); r = next((x for x in st.rows("Specials") if x.get("id") == sid), None)
    if not r: return f"{sid} is not on record"
    ts = short_titles(r)
    try: t = ts[int(k) - 1]
    except (ValueError, IndexError): return f"no title {k} for this Short"
    if int(k) == 1: return "kept: the Short keeps its title"
    t0 = parse_iso(r.get("made")); now = now or now_utc()
    if not t0 or (now - t0).total_seconds() > S("SHORT_TITLE_PICK_HOURS", float) * 3600: return "too late: the Short keeps its first title"
    vid = str(r.get("yt_id") or "")
    if vid:
        from whatifs import publish as PUB
        if not PUB.yt_set_title(vid, t): return "YouTube did not take the new title: the Short keeps its first title"
    st.update("Specials", "id", sid, {"title": t})
    return f'done: the Short\'s title is now "{t}"'

def _short_title_answer(row, choice):
    p = str(choice).split()
    if len(p) == 3 and p[0].upper() == "STITLE": return apply_short_title(p[1], p[2])
    return "recorded"

def register():
    NT.register("ab_ready", on_answer=_ab_answer)
    NT.register("end_screen", on_answer=_ab_answer)
    NT.register("short_title", on_answer=_short_title_answer)
