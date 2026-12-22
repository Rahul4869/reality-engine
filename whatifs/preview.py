"""Script Preview: scout and writers' room only, then one email with title, hook, script, shot list and estimated cost. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, html, json, re, zlib
from whatifs.core import S, store, log, iso, now_utc, env, JOB, flush_log, set_setting, scrub, safe_rows
from whatifs import notify as NT

def _pack(obj):
    return "z:" + base64.b64encode(zlib.compress(json.dumps(obj, ensure_ascii=False, default=str).encode(), 9)).decode()
def _unpack(s):
    s = str(s or "")
    if s.startswith("z:"): return json.loads(zlib.decompress(base64.b64decode(s[2:])).decode())
    return json.loads(s or "{}")

def _link(action, draft):
    from urllib.parse import quote
    repo = env("GH_REPO")
    if not repo: return ""
    return f"https://github.com/{repo}/issues/new?title={quote(action + ' ' + draft)}&body={quote('Press Submit new issue. The robot records your decision.')}"

def approx_units(script_text):
    """Narration units with ESTIMATED times (words / WPM + small gaps): enough for the Director to plan a preview shot list. Production re-times everything."""
    from whatifs.voice import parse_script
    wpm = S("WPM_ESTIMATE", float); t = 0.35; out = []
    for i, u in enumerate(parse_script(script_text)):
        d = max(0.6, len(u.text.split()) / wpm * 60); t += 0.35 + u.gap_before
        out.append({"i": i, "text": u.text, "tag": u.tag, "speaker": u.speaker, "start": round(t, 2), "end": round(t + d, 2), "curve": (u.curve or []) + (u.events or [])}); t += d
    return out

def estimate(d, plan):
    from whatifs.episode import est_cost_inr
    return round(est_cost_inr(d), 0)

def run(mode="preview"):
    """python -m whatifs.cli preview  (workflow 'Script Preview'). Never publishes, never buys a picture.
    v9.4a (WP2): mode='preprod' = the same writing, run early at half price by preprod.run(); the draft is saved APPROVED (production takes it as written)
    and nobody is emailed (the owner can still read it in Script_Previews / Mission Control)."""
    pre = mode == "preprod"
    JOB["name"] = "preprod" if pre else "preview"
    from whatifs.sampler import draw as DRAW
    from whatifs import governor as G, room as ROOM, premise as PR, craft as CR
    from whatifs.episode import _apply_tier, _strip_beats, est_cost_inr
    from whatifs import publish as PUB
    from whatifs import ladder as LAD                              # v12 V2c-b: a draft is written only about a topic that climbed the ladder (or under the owner's override)
    ok_l, why_l, _lrow = LAD.gate()
    if not ok_l:
        log(f"{'pre-production' if pre else 'preview'}: no draft is written - {why_l} (nothing spent)", "WARN"); flush_log()
        return {"ok": False, "why": why_l, "skipped": "ladder"}
    draft = "DRAFT" + now_utc().strftime("%Y%m%d%H%M"); JOB["episode"] = draft
    d = DRAW(draft, "collective")
    plan = G.plan_for_episode(est_cost_inr(d), G.episodes_left_this_month())
    if plan.get("hold"): raise RuntimeError(plan["reason"] + " - no preview written (nothing spent)")
    d["kling"], d["living"] = plan["kling"], plan["living"]; _apply_tier(d, plan)
    if G.production_room_inr() < S("LLM_EST_INR", float) + S("THINK_EST_INR", float):
        raise RuntimeError("not enough budget left this month for a preview (nothing spent)")
    from whatifs.org import runner as ORG, wraps as WR
    try:                                                          # v12 B6a: the writing is a D4 department run (playbook in the creative prompts, citations verified)
        from whatifs import formats as FMT
        if "format" not in d: d["format"] = FMT.pick(draft, d)      # v12 V2b (issue 77): the format is known when D4 loads its playbook (run_room finds it in the draw and picks nothing)
        with FMT.using(d["format"]):
            room = ORG.work("D4", "draft", draft, lambda b: ROOM.run_room(d, draft), measure=WR.m_room, topic=str(d.get("ptype") or ""))
        sid = ORG.last_session("D4", "draft", draft) if ORG.on() else ""
        if sid: room["org_session"] = sid                         # production adopts this draft only with this run's proof (runner.work adopt=)
        d["ladder"] = str(room["spine"].get("ladder") or LAD.claim() or "")      # v12 V2c-b: the draft carries where its topic comes from; production uses the row up when it adopts the draft
    except (PR.SkipSlot, CR.BelowBar) as e:
        if not pre: NT.mail("preview_none", "Script Preview: nothing reached the bar", f"<p>No draft was saved. {html.escape(str(e))}</p><p>Every pitch and its score is kept in your Sheet.</p>", dedupe_key=f"preview_none|{draft}")
        log(f"preview: {e}", "WARN"); flush_log(); return {"ok": False, "why": str(e)[:300]}
    from whatifs import doctor as DOC                              # v12 V4c step 4: the script doctor reads the finished script once (credit only); any failure keeps the original
    room["script"]["script"] = DOC.run(room["script"]["script"], draft)
    clean, _, _b = _strip_beats(room["script"]["script"]); units = approx_units(clean)      # v12 V2b: _strip_beats also returns the beat of every line
    import time as _t9; t_sp = _t9.time()
    try: shots = ROOM.plan_shots(room, units, d, plan, draft)
    except Exception as e: log(f"preview shot list failed: {scrub(e)[:160]}", "WARN"); shots = []
    room.setdefault("stage_times", d.get("stage_times") or {})["shot plan"] = round(_t9.time() - t_sp, 1)      # v9.2
    est = estimate(d, plan); spine = room["spine"]
    title = str((spine.get("promise") or {}).get("title") or spine.get("headline") or spine.get("premise"))
    hook = " ".join(u["text"] for u in units[:3])[:400]
    store().append("Script_Previews", [{"draft_id": draft, "created": iso(), "status": "APPROVED" if pre else "DRAFT", "premise": spine.get("premise", "")[:200], "title": title[:120],
                                         "hook": hook, "est_cost_inr": est, "approved_at": iso() if pre else "", "episode_id": "", "room_json": _pack({"d": d, "room": room}),
                                         "note": ("pre-production (auto, half-price batch); " if pre else "") + f"premise score {spine.get('premise_score', '')}; Owner's Cut {d.get('owners_cut', {}).get('mean', '')}"}])
    if pre:
        log(f"pre-production {draft} saved (APPROVED for the next production slot; written at batch price)"); flush_log()
        return {"ok": True, "draft": draft, "est_cost_inr": est, "shots": len(shots), "mode": "preprod"}
    rows = "".join(f"<tr><td>{i}</td><td>{html.escape(s.get('type', ''))}</td><td>{html.escape(str((s.get('pov') or {}).get('vantage', '')))} "
                   f"{html.escape(str(s.get('pov_fx') or ''))}</td><td>{html.escape(str(units[i]['text'])[:90])}</td><td>{html.escape(str(s.get('prompt') or s.get('search') or '')[:180])}</td></tr>"
                   for i, s in enumerate(shots[:80]) if i < len(units))
    body = (f"<h2>{html.escape(title)}</h2><p><b>Premise:</b> {html.escape(spine.get('premise', ''))}<br><b>Hook:</b> {html.escape(hook)}<br>"
            f"<b>Estimated cost of the full video:</b> about Rs {est:.0f} (this preview cost only its writing). <b>Month left for production:</b> about Rs {G.production_room_inr():.0f}</p>"
            f"<p><a href='{_link('APPROVE', draft)}'>APPROVE (the next slot makes this video)</a> &nbsp; | &nbsp; <a href='{_link('REJECT', draft)}'>REJECT</a></p>"
            f"<h3>Script</h3><pre style='white-space:pre-wrap;font-family:sans-serif'>{html.escape(room['script']['script'])}</pre>"
            f"<h3>Shot list (POV notes)</h3><table border=1 cellpadding=3><tr><th>#</th><th>type</th><th>POV</th><th>line</th><th>prompt</th></tr>{rows}</table>")
    try:                                                          # v9: the full projected cost, and a flag when this preview's writing ran >10 % over
        from whatifs import costguard as CG
        cf = CG.preview_cost_flags(draft)
        body += ("<h3>Projected cost per line</h3><ul>" + "".join(f"<li>{k}: about Rs {v:.0f}</li>" for k, v in cf["lines"].items()) + "</ul>"
                 + (f"<p><b>Flag:</b> the writing cost Rs {cf['ai_measured']:.0f}, more than 10% over its estimate (Rs {cf['ai_estimate']:.0f}).</p>" if cf["flag"] else ""))
    except Exception as e: log(f"preview cost lines skipped: {scrub(e)[:120]}", "WARN")
    try:                                                          # v9.2: where the writing money and the time went (per role, per stage)
        from whatifs.core import flush_costs
        flush_costs(); per = {}
        for r_ in store().rows("Cost_Log"):
            if r_.get("episode_id") == draft and r_.get("basis") != "summary":
                k_ = r_.get("role") or r_.get("item") or "?"
                try: per[k_] = per.get(k_, 0.0) + float(r_.get("inr") or 0)
                except Exception: pass
        tt = (room.get("stage_times") if isinstance(room, dict) else None) or (d.get("stage_times") or {})
        body += ("<h3>Writing cost by role (this preview only; background jobs are not included)</h3><ul>" +
                 "".join(f"<li>{html.escape(k)}: Rs {v:.1f}</li>" for k, v in sorted(per.items(), key=lambda kv: -kv[1])) + f"</ul><p>Total Rs {sum(per.values()):.0f}</p>"
                 "<h3>Time by stage</h3><ul>" + "".join(f"<li>{html.escape(k)}: {v / 60:.1f} min</li>" for k, v in tt.items()) + f"</ul><p>Total {sum(tt.values()) / 60:.1f} min</p>")
    except Exception as e: log(f"preview breakdown skipped: {scrub(e)[:120]}", "WARN")
    NT.mail("script_preview", f"Script Preview: {title[:60]}", body, buttons=[("Approve", f"APPROVE {draft}"), ("Reject", f"REJECT {draft}")],      # v12 B-OWNER: the mail's own two links
            default="the draft is not used: the next slot writes its own script", expires_h=72, dedupe_key=f"preview|{draft}",
            text=card_words(title, units, spine))                                                   # the title is an unreleased premise: the dashboard shows the card's plain name only (notify.DASH_PRIVATE)
    log(f"preview {draft} saved as DRAFT (premise not used up)"); flush_log()
    return {"ok": True, "draft": draft, "est_cost_inr": est, "shots": len(shots)}

def card_words(title, units, spine):
    """TOOLS PART B W2 (ruling A5): his WhatsApp card ITSELF carries what he decides on - the script's title, its opening line and its one-line promise
    - and says what each button does in the sentence that names them (notify.phone_lines keeps that sentence whole). The dashboard shows the kind's
    plain name only (DASH_PRIVATE): the privacy choice stays."""
    opening = " ".join(str((units[0] or {}).get("text") if units else "").split())
    promise = " ".join(str((spine.get("promise") or {}).get("text") or "").split()).rstrip(".")
    said = " and ".join(([f"opens \"{opening}\""] if opening else []) + ([f"promises {promise}"] if promise else []))
    return "A script for your next long video is ready" + (f": '{title}'. " if str(title or "").strip() else ". ") + (f"It {said}: " if said else "") + "Approve makes it your next long video; Reject drops it."

def decide(title):
    """'APPROVE DRAFT...' / 'REJECT DRAFT...' from the owner's one-click issue. v9: 'PICK EP<id> B' applies a packaging pick."""
    if re.match(r"^(APPROVE|REDO) SHEET ", str(title or "").strip()):
        from whatifs import sheets as SH
        return SH.decide(title)
    if str(title or "").strip().startswith("PICK "):
        from whatifs import packaging as PK
        return PK.apply_pick(title)
    ma = re.match(r"^ACT (A\d{17,24}) (.+)$", str(title or "").strip())
    if ma:                                                         # v9.4a (WP4): an owner answer to an Owner_Actions row (NT: the module's own import - a local one here would hide it from the MODE branch)
        return NT.answer(ma.group(1), ma.group(2).strip())
    mm = re.match(r"^MODE (STANDARD|RUNWAY)$", str(title or "").strip().upper())
    if mm:                                                         # v9.4a (decision 8): the owner's one tap switches the budget mode
        set_setting("BUDGET_MODE", mm.group(1).lower()); set_setting("BUDGET_MODE_TAPPED", "TRUE")      # REST W2: his tap wins - growth never moves it by itself
        try:
            from whatifs import publish as PUB, governor as G
            NT.mail("mode_ack", f"Budget mode: {mm.group(1).title()}", f"<p>Now {mm.group(1).title()}: about Rs {G.cap_inr():,.0f} this month for AI and services, at most {G.max_long_videos()} long videos, publishing {G.publish_days()}.</p>", dedupe_key=NT.said_key("mode_ack", "budget", mm.group(1)))
        except Exception as e: log(f"mode reply not sent: {scrub(e)[:120]}", "WARN")
        log(f"budget mode set to {mm.group(1).lower()} by the owner"); flush_log(); return mm.group(1).lower()
    m = re.match(r"^(APPROVE|REJECT) (DRAFT\d{8,14})$", str(title or "").strip())
    if not m: raise SystemExit("usage: python -m whatifs.cli previewdecide 'APPROVE DRAFT<id>'")
    act, draft = m.groups(); st = store()
    row = next((r for r in st.rows("Script_Previews") if r.get("draft_id") == draft), None)
    if not row or row.get("status") not in ("DRAFT", "APPROVED", "REJECTED"): raise RuntimeError(f"{draft} is not an open draft")
    st.update("Script_Previews", "draft_id", draft, {"status": "APPROVED" if act == "APPROVE" else "REJECTED", "approved_at": iso() if act == "APPROVE" else ""})
    log(f"preview {draft} {act.lower()}d by the owner"); flush_log(); return act

def closing(title, out):
    """finish-7dec 15: the words preview.yml closes his one-tap issue with - true for the kind he answered (every issue said "The Script_Previews
    tab shows the decision", a Short's Approve included). A record step that failed before writing them closes with the workflow's own words,
    which never say "Recorded"."""
    t, o = str(title or "").strip(), scrub(" ".join(str(out or "").split()))[:200].rstrip(".")
    if re.match(r"^(APPROVE|REJECT) DRAFT", t): return "Recorded. The Script_Previews tab shows the decision."
    if re.match(r"^(APPROVE|REDO) SHEET ", t): return f"Recorded: {o}. The Character_Sheets tab shows it."
    if t.upper().startswith("MODE "): return f"Recorded. Your budget mode is now {o.title()}."
    ma = re.match(r"^ACT (A\d{17,24}) (.+)$", t)
    if not ma: return f"Recorded: {o}."
    aid, verb = ma.group(1), ma.group(2).strip()
    if o.startswith(NT.SETTLED.strip()):      # REVIEW1 A11: a late tap is answered "That was already settled: <what happened>"
        return f"Not recorded again: this question was already answered or closed ({o[len(NT.SETTLED):]}). Your dashboard shows what was decided."
    if o.startswith(f"{aid} already"):
        return f"Not recorded again: this question was already answered or closed ({o.split()[-1].lower()}). Your dashboard shows what was decided."
    row = next((r for r in store().rows("Owner_Actions") if r.get("id") == aid), {})
    try: label = next((str(l) for l, v in json.loads(row.get("buttons") or "[]") if str(v) == verb), verb)
    except Exception: label = verb
    return f'Recorded: {label} on "{NT.name(row.get("kind"))}".' + ("" if o.lower() in ("", "recorded") else f" What happened: {o}.")

def _palace_in_prompts():
    """Do the creative runs put the Palace into the model prompts right now (organisation on, ORG_PROMPT_INJECT)?"""
    try:
        from whatifs.org import runner as ORG, cite as CITE
        return ORG.on() and CITE.prompt_on()
    except Exception: return False

def take_approved(ep):
    """The oldest APPROVED draft for this production (marked USED with the episode id), or None. Returns (saved draw, room)."""
    use_owner, use_pre = S("PREVIEW_USE_APPROVED", bool), S("PREPROD_ON", bool)      # v9.4a: owner-approved previews and pre-production drafts are switched apart
    if not (use_owner or use_pre): return None
    st = store()
    for r in st.rows("Script_Previews"):
        if r.get("status") != "APPROVED": continue
        is_pre = str(r.get("note") or "").startswith("pre-production")
        if (is_pre and not use_pre) or (not is_pre and not use_owner): continue
        try: data = _unpack(r.get("room_json"))
        except Exception as e:
            log(f"approved draft {r.get('draft_id')} unreadable ({scrub(e)[:80]}) - skipped", "WARN"); st.update("Script_Previews", "draft_id", r["draft_id"], {"status": "BROKEN"}); continue
        from whatifs import flat2d as FL
        if FL.on() and str((data.get("d") or {}).get("format") or "F1") not in FL.FORMATS_2D:      # C7: a courtroom draft waits - it is not used up - while long videos are drawn flat
            log(f"approved draft {r.get('draft_id')} is a courtroom story: it waits while long videos are drawn flat", "WARN"); continue
        if not ((data.get("room") or {}).get("org_session")) and _palace_in_prompts():    # v12 B6a: written before the Palace reached the writers
            if is_pre:                                                                  # an automatic draft is written again, with the Palace
                log(f"pre-production draft {r.get('draft_id')} was written without the Palace in its prompts - not adopted (production writes the script under D4)", "WARN")
                st.update("Script_Previews", "draft_id", r["draft_id"], {"status": "SUPERSEDED", "note": (str(r.get("note") or "") + "; superseded: written before the Palace reached the writers")[:300]}); continue
            data.setdefault("room", {})["_legacy_draft"] = r["draft_id"]                # the owner's own approval stands: adopted, judged as written before B6a
        st.update("Script_Previews", "draft_id", r["draft_id"], {"status": "USED", "episode_id": ep})
        log(f"using the approved Script Preview {r['draft_id']} (its writing is not paid for again)", episode=ep)
        return data.get("d") or {}, data.get("room") or {}
    return None
