"""The WhatsApp control room: interactive buttons inside the 24-hour window, the approved template outside it, and inbound owner messages. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os, re, tempfile, uuid
from whatifs import meta_keys as MK
from whatifs.core import S, log, store, iso, now_utc, parse_iso, env, set_setting, scrub, FAKE, _plain      # v12 B-OWNER: _plain lives in core (one definition)

def configured():
    return bool(S("WA_ON", bool) and env("WA_TOKEN") and env("WA_PHONE_ID") and env("OWNER_WA"))

def answers_on():
    """27 Dec 2026: are answers from WhatsApp obeyed? TRUE as shipped; FALSE once he tapped stop (his phone is lost) - messages are then still read and kept, but never obeyed, by any word or tap."""
    return S("WA_ANSWERS_ON", bool)

def phone_row():
    """The one standing card whose tap stops WhatsApp answers (kind phone_lost): sent by the digest mail, answered by the mail link or the dashboard. None while answers are stopped (then only his dashboard tap turns them back on)."""
    if not answers_on(): return None
    from whatifs import notify as NT
    register()
    aid = NT.send("phone_lost", "If your phone is lost, stop WhatsApp answers here or on your dashboard: messages from WhatsApp are then read but not obeyed, whatever they say or tap, and only a tap on your dashboard after its PIN turns them back on.",
                  [("My phone is lost: stop WhatsApp", "WALOST")], tier="week", default="WhatsApp answers stay on", dedupe_key="phone_lost|stop")
    return next((r for r in store().rows("Owner_Actions") if r.get("id") == aid), None)

def stop_answers():
    """His tap, from the dashboard or the mail link: WhatsApp answers stop at once. Said by mail (no card of its own: the screens=False road of notify.mail). True when this tap stopped them."""
    if not answers_on(): return False
    set_setting("WA_ANSWERS_ON", "FALSE")
    try:
        from whatifs import notify as NT
        NT.close_key("phone_lost|stop", "WhatsApp answers are stopped")
        NT.mail("phone_lost", "WhatsApp answers stopped",
                "<p>Your WhatsApp answers are stopped: messages from WhatsApp are read but not obeyed, whatever they say or tap. Messages out still go, without buttons that decide anything. "
                "To turn answers back on, tap your dashboard after its PIN.</p>", screens=False)
    except Exception as e: log(f"the stop of WhatsApp answers was written but its mail was not sent: {scrub(e)[:120]}", "WARN")
    log("WhatsApp answers stopped: his phone may be lost - messages are read but not obeyed until his dashboard tap")
    return True

def start_answers():
    """Only his dashboard tap (after its PIN, the road handle_action takes) calls this: answers on again, said by mail, the standing stop card back. True when this tap turned them on."""
    if answers_on(): return False
    set_setting("WA_ANSWERS_ON", "TRUE")
    try:
        from whatifs import notify as NT
        NT.mail("phone_lost", "WhatsApp answers are on again",
                "<p>Your WhatsApp answers are on again: taps and words from WhatsApp act as before. The stop tap is on your dashboard's Controls and in your regular mail.</p>", screens=False)
    except Exception as e: log(f"WhatsApp answers are on but their mail was not sent: {scrub(e)[:120]}", "WARN")
    phone_row()
    return True

def _phone_lost_answer(row, choice):
    """The stop card's answer, by the mail link or any screen: WALOST stops WhatsApp answers; nothing else turns them on - a WABACK here is refused, only his dashboard tap after its PIN resumes them."""
    from whatifs import notify as NT
    c = str(choice or "").strip().upper()
    if c == "WALOST":
        stop_answers(); return "WhatsApp answers are stopped: messages are read but not obeyed until you tap your dashboard after its PIN"
    if c == "WABACK": return NT.UNDONE + "WhatsApp answers come back on only with a tap on your dashboard, after its PIN"
    return "recorded"

def in_window(now=None):
    t = parse_iso(S("WA_LAST_INBOUND_AT")); now = now or now_utc()
    return bool(t and (now - t).total_seconds() < 23.5 * 3600)

def _on(): return S("TWO_SCREENS_ON", bool)

def _post(body, kind="reply", now=None, queue=True):
    """POST one message. Returns the WhatsApp message id or ''.
    v12 B-OWNER (switch TWO_SCREENS_ON): THE 24-HOUR WINDOW AT THE WIRE - outside the window nothing but a template is posted (Meta refuses free
    text there, error 131047, and the stand-in refuses it too): a WA_Outbox row "refused_window" is written and '' returned. A message that went is
    billed (`_bill`). `kind` is the push kind (morning, needs, alarm) or "reply"; the older senders call `_post(body)`."""
    if MK.dead(MK.WA, now):
        if queue: _wait_message(body, kind, now)
        return ""
    if _on() and body.get("type") != "template" and not in_window(now):
        _outbox("", "", kind, "refused_window"); log(f"WhatsApp: a {kind} message outside the 24-hour window was not sent (only the template may go there)", "WARN"); return ""
    try:
        wamid = _wire(body)
    except MK.Rejected:
        MK.mark_dead(MK.WA)
        if queue: _wait_message(body, kind, now)
        return ""
    if wamid and _on(): _bill(body, kind)
    elif _on() and body.get("type") == "template":                    # U3Q-319 (R1-109, CR-4-2): Meta refused the one template - said on the dashboard (dash._health)
        _outbox("", "", kind, "refused_template"); log(f"WhatsApp: Meta refused the template ({kind}) - outside the 24-hour window WhatsApp is silent; the e-mail and the dashboard carry every alarm", "WARN")
    elif _on() and (configured() or FAKE) and not wamid:              # 24 Dec 2026: any other message Meta refused (an account it blocked, error 131042) is a row too: said on the dashboard, counted by notify.alarm_retry
        _outbox("", "", kind, "refused_send"); log(f"WhatsApp: Meta refused a {kind} message; the e-mail and the dashboard carry every alarm", "WARN")
    return wamid

def _wire(body):
    """The wire itself: one POST to Meta (the stand-in answers in fake mode). Returns the message id or ''."""
    return wire_raw(S('WA_GRAPH_VERSION'), body, check_key=True)

WA_LIMITS = {"buttons": 3, "button_title": 20, "rows": 10, "row_title": 24, "row_desc": 72, "interactive_body": 1024}      # JOB 24 part C: WhatsApp's limits as
                                                                                                                       # this file records them (send_buttons, send_list, LIST_DESC, line 501)
def _wa_refusal(body):
    """JOB 24 part C: THE OFFLINE STAND-IN REFUSES AS META DOES - the reason WhatsApp's 400 would give for this message body ("" = taken): more than
    three reply buttons or a title over 20 characters, more than ten list rows or a row title over 24 / description over 72 characters, an interactive
    body over 1,024 characters, a template parameter holding a line break, a tab or more than four spaces in a row (_one_line). Reads the body as sent."""
    L = WA_LIMITS
    if body.get("type") == "interactive":
        it = body.get("interactive") or {}; act = it.get("action") or {}
        if len(str((it.get("body") or {}).get("text") or "")) > L["interactive_body"]: return f"(#131009) interactive body over {L['interactive_body']} characters"
        bs = act.get("buttons") or []
        if len(bs) > L["buttons"]: return f"(#131009) more than {L['buttons']} reply buttons"
        if any(not 1 <= len(str((b.get("reply") or {}).get("title") or "")) <= L["button_title"] for b in bs): return f"(#131009) a button title is empty or over {L['button_title']} characters"
        rows = [r for sec in act.get("sections") or [] for r in sec.get("rows") or []]
        if len(rows) > L["rows"]: return f"(#131009) more than {L['rows']} list rows"
        if any(not 1 <= len(str(r.get("title") or "")) <= L["row_title"] for r in rows): return f"(#131009) a row title is empty or over {L['row_title']} characters"
        if any(len(str(r.get("description") or "")) > L["row_desc"] for r in rows): return f"(#131009) a row description over {L['row_desc']} characters"
    if body.get("type") == "template":
        for c in (body.get("template") or {}).get("components") or []:
            for p in c.get("parameters") or []:
                if p.get("type") == "text" and re.search(r"[\n\t]| {5,}", str(p.get("text") or "")):
                    return "(#132018) a template parameter holds a new line, a tab or more than 4 consecutive spaces"
    return ""

def wire_raw(version, body, check_key=False):
    """v12 DRIFT S8 step 23: the wire with its Graph version passed in - it reads no Setting, so the alarm that must not need Google
    (notify.out_of_band) posts through it while the Sheet is gone. Returns the message id or ''."""
    if FAKE:
        why = _wa_refusal(body)                                                   # JOB 24 part C: refused as WhatsApp refuses it
        if why: log(f"WhatsApp send failed 400: {why} (offline stand-in)", "WARN"); return ""
        return "wamid.FAKE." + now_utc().strftime("%H%M%S%f")
    import requests
    url = f"https://graph.facebook.com/{version}/{env('WA_PHONE_ID')}/messages"
    r = requests.post(url, headers={"Authorization": f"Bearer {env('WA_TOKEN')}"}, json={"messaging_product": "whatsapp", "to": env("OWNER_WA"), **body}, timeout=30)
    if check_key and r.status_code >= 300:
        try: reply = r.json()
        except ValueError: reply = {}
        MK.check_reply(reply)
    if r.status_code >= 300: log(f"WhatsApp send failed {r.status_code}: {meta_why(r)}", "WARN"); return ""
    try: return r.json()["messages"][0]["id"]
    except Exception: return ""

def meta_why(r):
    """Meta's own reason for a refused call, short: "code 131047/2494010: <details>" from the Graph error body (its `details`, else its message).
    Never a token (core.scrub) and never a phone number whole: in the reason a run of seven or more digits keeps only its last two. '' when Meta
    sent no error body."""
    try:
        er = (r.json() or {}).get("error") or {}
        if not er: return ""
        said = str((er.get("error_data") or {}).get("details") or er.get("error_user_msg") or er.get("message") or "")
        said = re.sub(r"\+?\d[\d \-]{5,}\d", lambda m: "***" + re.sub(r"\D", "", m.group())[-2:], scrub(said))
        return scrub(f"code {er.get('code')}/{er.get('error_subcode') or '-'}: {said}")[:200]
    except Exception: return ""

def _go(body, kind=None, now=None):
    """v12 B-OWNER: a push passes its kind and its clock to the wire; every other sender calls `_post(body)` as before."""
    return _post(body) if kind is None else _post(body, kind=kind, now=now)

def _bill(body, kind):
    """v12 B-OWNER (PART 8; item 151: overhead, never a video's money): every delivered message is a Cost_Log row of item "whatsapp", episode "owner"
    (off every video) - a template at PRICE_WA_UTILITY_INR, a message inside the window free while the month's service messages are under
    WA_SERVICE_FREE_PER_MONTH and at PRICE_WA_SERVICE_INR after it. Both prices are Meta's rupee rates for India with GST. Never raises."""
    try:
        from whatifs import core as C, costguard as CG
        tpl = body.get("type") == "template"
        inr = S("PRICE_WA_UTILITY_INR", float) if tpl else (0.0 if CG.owner_messages()["replies"] < S("WA_SERVICE_FREE_PER_MONTH", int) else S("PRICE_WA_SERVICE_INR", float))
        C.cost("whatsapp", "meta", 1, inr / (S("USD_INR", float) or 117.0), episode="owner", role=kind, basis="template" if tpl else "service")
        C.flush_costs()                                           # on the Sheet at once: the cap and the free tier read it
    except Exception as e: log(f"WhatsApp message not billed: {scrub(e)[:120]}", "WARN")

def over_cap():
    """v12 B-OWNER: this month's WhatsApp spend has reached WA_MONTHLY_CAP_INR - the morning message and the "Needs you" list then stop on WhatsApp
    (the dashboard and the mail carry everything). An alarm never asks this."""
    from whatifs import costguard as CG
    m = CG.owner_messages(); return m["spent"] >= m["cap"]

def _body(text, n, buttons=()):
    """TOOLS PART B W13: the words of a message type that shows line breaks (a text message's body, an interactive message's body): his card's
    lines stay lines - tags go, a <br> or a paragraph's end is a line break, the spaces of a line run together, at most one empty line in a row
    (Meta refuses none of these there; only a template's parameter refuses a line break: `_one_line`). Over `n` characters (the type's limit) it
    ends with whole sentences (notify.fit): never half a sentence, never half an address."""
    from whatifs import notify as NT
    t = re.sub(r"<br\s*/?>|</(?:p|div|li|tr)\s*>", "\n", str(text or ""), flags=re.I).replace("\r", "\n")
    t = re.sub(r"\n{3,}", "\n\n", "\n".join(" ".join(_plain(p).split()) for p in t.split("\n"))).strip()
    return t if len(t) <= n else NT.fit(t, n - 4, buttons)

def send_text(text, kind=None, now=None):
    return _go({"type": "text", "text": {"body": _body(text, 4000)}}, kind, now)

def send_buttons(text, buttons, kind=None, now=None):
    """Up to 3 reply buttons [(title, id)]; titles are cut to 20 characters (WhatsApp limit). More than three choices go out as a list (`send_list`,
    "Choose"; RUL-U1h 1) of at most ten rows: up to ten choices all reach WhatsApp; past the tenth they are dropped there (send_list keeps
    rows[:10]). The masters card stays within ten (tests/test_v12_f318.py::test_the_masters_card_never_outgrows_a_whatsapp_list).
    27 Dec 2026: while WhatsApp answers are stopped (his phone lost) the message still goes, as plain text without buttons that decide anything."""
    if not answers_on(): return send_text(text, kind=kind, now=now)
    if len(buttons) > 3: return send_list(text, "Choose", [(i, t, "") for t, i in buttons], kind=kind, now=now)
    bs = [{"type": "reply", "reply": {"id": str(i)[:256], "title": str(t)[:20]}} for t, i in buttons[:3]]
    return _go({"type": "interactive", "interactive": {"type": "button", "body": {"text": _body(text, 1024, [str(t) for t, _i in buttons[:3]])}, "action": {"buttons": bs}}}, kind, now)

MENU_ROWS = [("today", "Today", "next slot, what's being made"), ("numbers", "Numbers", "views, retention, subs + chart"),
             ("hot_topics", "Hot topics", "cited signals this week"), ("recommendations", "What to post", "next films + Shorts ideas"),
             ("observations", "Observations", "what the engine noticed"), ("strategy", "Strategy", "the plan and why"),
             ("experiments", "Experiments", "tests running"), ("money", "Spend", "money vs cap + chart")]

LIST_DESC = 72          # a list row's description: at most 72 characters (WhatsApp)

def send_list(text, button, rows, header="Reality Engine", kind=None, now=None):
    """Interactive list (max 10 rows; title <= 24, description <= 72 characters). rows = [(id, title, description)].
    While WhatsApp answers are stopped: plain text without deciding buttons (27 Dec 2026)."""
    if not answers_on(): return send_text(text, kind=kind, now=now)
    if len(rows) > 10: log(f"WhatsApp list cut to 10 of {len(rows)} choices: {_plain(text)[:60]}", "WARN")      # RUL-U3k U1-3: the cut is never silent
    sec = [{"title": "Menu", "rows": [{"id": str(i)[:200], "title": str(t)[:24], "description": str(dd)[:LIST_DESC]} for i, t, dd in rows[:10]]}]
    return _go({"type": "interactive", "interactive": {"type": "list", "header": {"type": "text", "text": header[:60]}, "body": {"text": _body(text, 1024)},
                                                       "action": {"button": str(button)[:20], "sections": sec}}}, kind, now)

def send_image(path, caption=""):
    """Send a chart, keeping a private copy if the WhatsApp key has stopped."""
    if not path or not os.path.exists(path):
        return ""
    caption = _plain(caption)[:1000]
    if not MK.dead(MK.WA):
        wamid = _send_image(path, caption)
        if wamid or not MK.dead(MK.WA):
            return wamid
    from whatifs import publish as PUB
    fid, _ = PUB.drive_upload(path, "waiting-whatsapp-" + uuid.uuid4().hex + ".png", public=False)
    _wait_message({"type": "saved_image", "file": fid, "caption": caption}, "reply", None)
    return ""


def _send_image(path, caption):
    if FAKE:
        return _post({"type": "image", "image": {"id": "FAKE_MEDIA_" + os.path.basename(path), "caption": caption}}, queue=False)
    import requests
    with open(path, "rb") as f:
        up = requests.post(f"https://graph.facebook.com/{S('WA_GRAPH_VERSION')}/{env('WA_PHONE_ID')}/media",
                           headers={"Authorization": f"Bearer {env('WA_TOKEN')}"},
                           data={"messaging_product": "whatsapp", "type": "image/png"},
                           files={"file": (os.path.basename(path), f, "image/png")}, timeout=60)
    if up.status_code >= 300:
        try: reply = up.json()
        except ValueError: reply = {}
        if MK.rejected(reply): MK.mark_dead(MK.WA)
        log(f"WhatsApp image upload failed {up.status_code}: {meta_why(up)}", "WARN")
        return ""
    return _post({"type": "image", "image": {"id": up.json().get("id"), "caption": caption}}, queue=False)


def _saved_image(body):
    from whatifs import publish as PUB
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "chart.png")
        PUB.drive_download(body["file"], path)
        return _send_image(path, body["caption"])


def send_menu(text="What do you want to see?"):
    return send_list(text, "Menu", [(f"MENU|{k}", t, dd) for k, t, dd in MENU_ROWS])

def send_section(name, demo=False):
    """One section: the text (with sources), a chart for Numbers/Spend, and 3 buttons to move on. Returns what was sent (for the log)."""
    from whatifs import owner_view as OV, charts as CH
    view = OV.build(demo=demo)
    txt = OV.render(name, view)
    chart = CH.numbers_chart(view) if name == "numbers" else (CH.money_chart(view) if name == "money" else None)
    if chart: send_image(chart, OV.TITLES.get(name, name) + (" (DEMO)" if demo else ""))
    nxt = {"today": "numbers", "numbers": "observations", "observations": "recommendations", "recommendations": "hot_topics", "hot_topics": "strategy",
           "strategy": "experiments", "experiments": "money", "money": "today"}.get(name, "today")
    from whatifs.manage import paused                                     # FACE2 F3: the true state - a timed pause (PAUSED_UNTIL) offers Resume too
    held = paused()
    send_buttons(txt, [("Menu", "MENU|menu"), (OV.TITLES[nxt][:20], f"MENU|{nxt}"), ("Pause" if not held else "Resume", "PAUSE" if not held else "RESUME")])
    return txt + (f"\n[chart: {os.path.basename(chart)}]" if chart else "")

def send_template(text, options, payloads):
    """The approved utility template: {{1}} = the text, {{2}} = '1) A  2) B  3) C'; quick replies 1/2/3 carry the payloads.
    While WhatsApp answers are stopped: plain text, no deciding buttons (27 Dec 2026)."""
    if not answers_on(): return send_text(text)
    from whatifs import notify as NT                                     # TOOLS PART B W1/W13: a template's parameter is one line, whole sentences
    comps = [{"type": "body", "parameters": [{"type": "text", "text": NT.fit(_one_line(text), 900)}, {"type": "text", "text": _plain("  ".join(f"{i + 1}) {o}" for i, o in enumerate(options)))[:200] or "-"}]}]
    for i, p in enumerate(payloads[:3]):
        comps.append({"type": "button", "sub_type": "quick_reply", "index": str(i), "parameters": [{"type": "payload", "payload": str(p)[:256]}]})
    return _post({"type": "template", "template": {"name": S("WA_TEMPLATE_NAME"), "language": {"code": S("WA_TEMPLATE_LANG")}, "components": comps}})

def _outbox(wamid, aid, kind, status="sent"):
    store().append("WA_Outbox", [{"ts": iso(), "wamid": wamid, "action_id": aid or "", "kind": kind or "", "status": status}])

WAITING_KEY = "waiting_key"


def _wait_message(body, kind, now):
    """Keep the message body only. Its recipient and authorisation are supplied at send time."""
    st = store()
    saved = scrub(json.dumps(body, sort_keys=True))
    if any(r.get("waiting_body") == saved and r.get("kind") == kind
           and r.get("status") == WAITING_KEY for r in st.rows("WA_Outbox")):
        return
    st.append("WA_Outbox", [{"ts": iso(now), "action_id": "wa-wait-" + uuid.uuid4().hex,
                             "kind": kind, "status": WAITING_KEY, "waiting_body": saved}])


def resume_waiting(now=None):
    """Called by the regular check. Trim the backlog before sending any of it."""
    now = now or now_utc()
    if not (configured() or FAKE) or MK.dead(MK.WA, now):
        return
    from whatifs import publish as PUB
    st = store()
    waiting = sorted((r for r in st.rows("WA_Outbox") if r.get("status") == WAITING_KEY),
                     key=lambda r: r.get("ts") or "")
    for row in waiting[:-2]:
        body = json.loads(row["waiting_body"])
        st.update("WA_Outbox", "action_id", row["action_id"], {"status": "skipped_key", "waiting_body": ""})
        if body["type"] == "saved_image": PUB.drive_delete(body["file"])
    if len(waiting) > 2:
        log(f"WhatsApp: {len(waiting) - 2} older waiting messages left out after the key was replaced.")
    for row in waiting[-2:]:
        body = json.loads(row["waiting_body"])
        kind = row["kind"]
        # Keep the original message until Meta lets it through.
        if body["type"] != "template" and not in_window(now):
            continue
        if body["type"] == "saved_image":
            wamid = _saved_image(body)
        else:
            if body["type"] == "interactive" and not answers_on():
                body = {"type": "text", "text": {"body": body["interactive"]["body"]["text"]}}
            wamid = _post(body, kind=kind, now=now, queue=False)
        if not wamid:
            break
        st.update("WA_Outbox", "action_id", row["action_id"],
                  {"status": "sent", "wamid": wamid, "waiting_body": ""})
        if body["type"] == "saved_image": PUB.drive_delete(body["file"])


# ------------------------------------------------------------------ v12 B-OWNER (PART 4, item 150): WhatsApp starts THREE kinds of message only
PUSH_KINDS = ("morning", "needs", "alarm")
OPEN_LABELS = {"morning": "Morning message", "needs": "Needs you", "alarm": "ALARM", "hit": "Good news", "week": "Your week"}
OPEN_BODY = "Reality Engine - {{1}}. {{2}} Tap Open to see everything and to answer."      # THE ONE TEMPLATE, as the pack's C0b submits it (WA_OPEN_TEMPLATE)
MENU_GROUPS = (("needs", "Needs you"), ("posted", "Posted and next"), ("learned", "What we learned"), ("research", "Research & observations"),
               ("plan", "Plan and changes"), ("inputs", "Your inputs"), ("money", "Money"), ("decided", "Decided for you"))      # the eight groups (notify.GROUPS)
SECTIONS = {"posted": ("today", "numbers"), "learned": ("experiments", "learned"), "research": ("hot_topics", "observations"),
            "plan": ("strategy", "recommendations"), "money": ("money",)}      # R18 (7 g): each group opens with the older sections it replaces

def _one_line(text):
    """A template's parameter holds no line break, tab or run of spaces (Meta refuses them). TOOLS PART B W1: its lines are joined so that each
    ends in its own stop or " -" (notify.one_line) - no two lines run together."""
    from whatifs import notify as NT
    return re.sub(r"\s+", " ", NT.one_line(text)).strip()

def open_template():
    """The Open template as `ensure_templates` submits it (category UTILITY; {{1}} the label, {{2}} the head; ONE quick reply "Open")."""
    return {"name": S("WA_OPEN_TEMPLATE"), "language": S("WA_TEMPLATE_LANG"), "category": "UTILITY",
            "components": [{"type": "BODY", "text": OPEN_BODY, "example": {"body_text": [["Needs you", "2 decisions wait; the first closes at 18:30 (A goes out)."]]}},
                           {"type": "BUTTONS", "buttons": [{"type": "QUICK_REPLY", "text": "Open"}]}]}

def open_body(label, line, payload):
    """What send_open sends: the one template, filled in."""
    from whatifs import notify as NT                                     # FINISHED BY FABLE (CA-7b, R1-55): the template's line never holds half an address
    # TOOLS PART B W1: one line (_one_line, never glued); its 700 cut stays R1-55's `whole` - an address whole or not there (test_a_groups_line_...)
    comps = [{"type": "body", "parameters": [{"type": "text", "text": _one_line(label)[:60]}, {"type": "text", "text": NT.whole(_one_line(line), 700) or "-"}]},
             {"type": "button", "sub_type": "quick_reply", "index": "0", "parameters": [{"type": "payload", "payload": str(payload)[:256]}]}]
    return {"type": "template", "template": {"name": S("WA_OPEN_TEMPLATE"), "language": {"code": S("WA_TEMPLATE_LANG")}, "components": comps}}

def send_open(label, line, payload, kind="reply", now=None):
    """THE ONE TEMPLATE outside the 24-hour window: {{1}} = the label, {{2}} = one line (an alarm's whole text, cut at 700 characters); the quick reply
    "Open" carries `payload` (OPEN|morning, OPEN|needs, OPEN|alarm|<id>, OPEN|alarms). His tap is a message of his: it opens the window, and the list comes as a reply."""
    return _post(open_body(label, line, payload), kind=kind, now=now)

def _hhmm(ts):
    from whatifs import notify as NT                                     # TOOLS PART B W7: his India clock words ("Sat 12 Dec, 9:58 am"), never a bare "09:58"
    t = parse_iso(ts); return NT.his_time(t) if t else ""

def _decision(r):
    """A decision's list row: (CARD|<id>, its plain name, "<default> at <his time>") - India time; a hold waits for his tap. THIRD PR (Duet's F10):
    the time is always whole - a default too long for the row (LIST_DESC) is shortened at a word, with "...", never the time."""
    from whatifs import notify as NT
    d = str(r.get("default_action") or "it waits for your tap"); at = _hhmm(NT.deadline(r))
    if NT.overdue(r): return (f"CARD|{r['id']}", NT.headline(r), "Its time ended: " + d[:LIST_DESC - 16].rstrip(" ,;:-"))      # DASH1 L (4): never a past time as if it were ahead
    if not at: return (f"CARD|{r['id']}", NT.headline(r), d)
    tail = f" at {at}"; room = LIST_DESC - len(tail)
    if len(d) > room:
        c = d[:room - 3]
        if d[room - 3:room - 2] != " ": c = c.rsplit(" ", 1)[0]
        d = c.rstrip(" ,;:-") + "..."
    return (f"CARD|{r['id']}", NT.headline(r), d + tail)

def _decisions():
    from whatifs import notify as NT
    return sorted(NT.waiting(), key=lambda r: (str(r.get("expires_at") or "9999"), str(r.get("created") or "")))      # the earliest expiry first

def _menu_rows():
    from whatifs import notify as NT
    n = {g: len(NT.group_rows(g)) for g, _t in MENU_GROUPS}
    return [(f"MENU|{g}", t, (f"{n[g]} to decide" if g == "needs" else f"{n[g]} open")) for g, t in MENU_GROUPS]

def push(kind, row=None, now=None, text="", label=""):
    """v12 B-OWNER (item 150): THE ONLY FUNCTION THAT STARTS A MESSAGE TO HIM, and only of three kinds - "morning" (one list: the head `text` and the
    eight groups), "needs" (one list: a row a decision, the earliest expiry first) and "alarm" (`row`: its text and its buttons; DESK Q1: a list of rows =
    one message for them all, an outbox row each). Inside the window
    the message itself; outside it THE ONE TEMPLATE with "Open". Everything else WhatsApp sends is a reply to a message of his. Returns the message
    id or ''. Acts when WhatsApp is set up (or in fake mode); every push that went is a WA_Outbox row of its kind and a Cost_Log row."""
    if kind not in PUSH_KINDS: raise ValueError(f"WhatsApp starts three kinds of message only, never '{kind}'")
    if not (configured() or FAKE): return ""
    now = now or now_utc()
    many = isinstance(row, list)
    wamid = _push_alarms(row, now) if many else _push_alarm(row, now) if kind == "alarm" else _push_list(kind, now, text, label)
    for r in (row if many else [row]) if wamid else []: _outbox(wamid, (r or {}).get("id"), kind)
    return wamid

def _push_alarm(row, now):
    """The alarm (item 180): its text with its buttons, or the template with the whole text. It reads NO quiet hours, NO daily cap, NO WhatsApp
    money cap, NO lever, NO Palace item and calls no model."""
    from whatifs import notify as NT
    if row.get("id") == NT.BELL: return send_text(row["text"], kind="alarm", now=now) if in_window(now) else send_open("Test", row["text"], "OPEN|needs", kind="alarm", now=now)      # the test bell, by the alarm's own road
    text = NT.phone(row) if NT.phone_on() else str(row.get("text") or "") + (f" If you do nothing: {row['default_action']}." if row.get("default_action") else "")      # JOB 4 (a): a headline, three lines
    if in_window(now):
        btns = json.loads(row.get("buttons") or "[]")
        pairs = [(str(lbl), f"ACT|{row['id']}|{i}") for i, (lbl, _v) in enumerate(btns)]
        out = send_buttons(text, pairs, kind="alarm", now=now) if pairs else send_text(text, kind="alarm", now=now)
        from whatifs import postpage as PP
        if out and (d := PP.chat_extra(row)): send_text(d, kind="alarm", now=now)      # HAND1: the description to copy, a message of its own
        return out
    from whatifs import notify as NT                                     # FINISHED BY FABLE (CA-7b, R1-55): cut whole here, or send_open would get half an address
    label = "alarm" if not NT.few_on() or NT.klass(row.get("kind")) == NT.ALARM else "hit" if row.get("kind") in NT.TOLD_ONCE else "needs"      # 1 Jan 2027: a hit or a card is no ALARM
    return send_open(OPEN_LABELS[label], text, f"OPEN|alarm|{row['id']}", kind="alarm", now=now)      # TOOLS PART B W13: send_open fits it in whole sentences

def _alarm_list(rows):
    """Alarms as list rows: each opens its own card, with its buttons (WhatsApp takes ten)."""
    from whatifs import notify as NT
    return [(f"CARD|{r['id']}", NT.headline(r), "") for r in rows[:10]]

def _push_alarms(rows, now):
    """DESK Q1 (22 Dec 2026; his items 570, 638): several alarms as ONE message - how many, then each by its name and its first sentence. Inside the window a
    list (a row opens its card); outside it the template, whose "Open" brings the same list. Like `_push_alarm` it reads no quiet hours, no cap and no lever."""
    from whatifs import notify as NT
    shown = rows[:10]; room = 600 // len(shown) - 30
    said = [f"{NT.headline(r)}: {(NT.phone_lines(r.get('text'), 1, room)[0] or ['-'])[0]}" for r in shown]
    text = f"{len(rows)} alarms: " + " ".join(f"{i}. {s}" for i, s in enumerate(said, start=1)) + (f" And {len(rows) - 10} more on the dashboard." if len(rows) > 10 else "")
    if in_window(now): return send_list(text, "Open", _alarm_list(rows), kind="alarm", now=now)
    return send_open(OPEN_LABELS["alarm"], text, "OPEN|alarms", kind="alarm", now=now)

def _push_list(kind, now, text, label=""):
    """The morning message and the "Needs you" list. Over WA_MONTHLY_CAP_INR they stop on WhatsApp, and one `wa_cap` row says so."""
    from whatifs import notify as NT
    if over_cap():
        NT.send("wa_cap", f"WhatsApp reached its monthly cap of Rs {S('WA_MONTHLY_CAP_INR', float):.0f}: the {OPEN_LABELS[kind].lower()} went to the dashboard and your e-mail only.", tier="week")
        return ""
    rows = _decisions()
    if kind == "needs":
        if not rows: return ""                                   # no decision open = no message
        more = len(rows) - 10
        line = f"Needs you: {len(rows)} decision{'s' if len(rows) != 1 else ''}." + (f" And {more} more on the dashboard." if more > 0 else "")
        if in_window(now): return send_list(line, "Open", [_decision(r) for r in rows[:10]], kind="needs", now=now)
        first = next((r for r in rows if not NT.overdue(r) and (NT.deadline(r) or not r.get("expires_at"))), {})      # DASH1 L (4): "the first closes on" names a time still ahead
        head = line + (f" The first closes on {_hhmm(first.get('expires_at'))}: {first.get('default_action')}." if first.get("expires_at") and first.get("default_action") else "")
        return send_open(OPEN_LABELS["needs"], head, "OPEN|needs", kind="needs", now=now)
    if in_window(now): return send_list(text or OPEN_LABELS["morning"], "Open", _menu_rows(), kind="morning", now=now)
    return send_open(label or OPEN_LABELS["morning"], text, "OPEN|morning", kind="morning", now=now)

def group_text(g, view=None, now=None, cut=1024):
    """One group as text: its title, the older sections it replaces (`owner_view.render`, R18 (7 g)), then its own rows. Cut at a line within `cut`
    characters, ending "more on the dashboard" (`cut` None = whole: the morning mail)."""
    from whatifs import notify as NT, owner_view as OV, digests as DG
    title = dict(MENU_GROUPS)[g]; parts = [f"*{title}*"]
    secs = SECTIONS.get(g, ())
    if secs:
        view = view or OV.build()
        parts += [DG.learned() if s == "learned" else OV.render(s, view) for s in secs]
    rows = NT.group_rows(g, now)
    # TOOLS PART B W1: a row's lines on one line, never glued (one_line); the 300 cut stays R1-55's `whole` (an address whole or not there):
    # a whole-sentence cut here dropped the top-up link that fits (tests/test_v12_owner.py test_a_groups_line_never_holds_half_an_address)
    parts.append("\n".join(f"- {NT.whole(NT.one_line(r.get('text') or ''), 300)}" + (f" ({NT.closed_label(r)})" if r.get("channel") == "self" else f" ({NT.ran_label(r)})" if r.get("status") == "DEFAULTED" else "") for r in rows) if rows else "Nothing here now.")
    out = "\n\n".join(p for p in parts if p)
    if cut and len(out) > cut:
        tail = "\n... more on the dashboard"; keep = out[:cut - len(tail)]
        out = keep[:keep.rfind("\n")] + tail if "\n" in keep else keep + tail
    return out

def _group_action(g):
    """A group's own button: "needs" opens the list; "decided" opens the newest row of the group that carries a button (Undo, Take it down)."""
    from whatifs import notify as NT
    if g == "needs": return ("Open the list", "OPEN|needs")
    if g == "decided":
        r = next((x for x in NT.group_rows("decided") if x.get("status") in ("OPEN", "QUEUED") and json.loads(x.get("buttons") or "[]")), None)
        if r: return ("Undo or take down", f"CARD|{r['id']}")
    return None

def _button(title):
    """A group's title as a reply button (20 characters, S4): whole, or its first part ("Research & observations" -> "Research") - never cut mid-word."""
    return title if len(title) <= 20 else title.split(" & ")[0][:20]

def send_group(g, demo=False):
    """A reply: one group - its chart first where the older section had one (numbers before Posted, money before Money), its text, and up to three
    buttons: Menu, the next group, the group's own action."""
    from whatifs import owner_view as OV, charts as CH
    view = OV.build(demo=demo)
    chart = CH.numbers_chart(view) if g == "posted" else (CH.money_chart(view) if g == "money" else None)
    if chart: send_image(chart, dict(MENU_GROUPS)[g])
    txt = group_text(g, view)
    names = [x for x, _t in MENU_GROUPS]; nxt = names[(names.index(g) + 1) % len(names)]
    btns = [("Menu", "MENU|menu"), (_button(dict(MENU_GROUPS)[nxt]), f"MENU|{nxt}")] + ([_group_action(g)] if _group_action(g) else [])
    send_buttons(txt, btns)
    return txt + (f"\n[chart: {os.path.basename(chart)}]" if chart else "")

def _own_line(row, lbl):
    """TOOLS PART B W2: a choice of a list says its own line - "Topic 3" carries the card's numbered line "3. ..." (at most 72 characters), so a
    topic the phone's three lines left out is still read where he taps it; "" when the card numbers none."""
    from whatifs import notify as NT
    m = re.search(r"(\d+)$", str(lbl))
    ln = next((x for x in NT.lines_of(row.get("text")) if m and re.match(rf"{m.group(1)}\.\s", x)), "") if m else ""
    return ln.split(None, 1)[1][:72] if " " in ln else ""

def send_card(aid):
    """A reply: one row - its text, what his silence does, and its buttons (more than three: a list whose rows are ACT|<id>|<i>)."""
    row = next((r for r in store().rows("Owner_Actions") if r.get("id") == aid), None)
    if not row and str(aid) == "joined":                                 # CARDS 7: a busy week's decisions stand in one row; it opens as their list
        from whatifs import notify as NT
        rows = next((r["rows"] for r in NT.waiting() if r.get("rows")), [])
        if not rows: send_text("Nothing needs you now."); return "(nothing needs you)"
        send_list(f"Your films and your money: {len(rows)} decisions." + (f" And {len(rows) - 10} more on the dashboard." if len(rows) > 10 else ""), "Open", [_decision(r) for r in rows[:10]]); return "(the joined list)"
    if not row and str(aid).startswith("bal:"):                          # CARDS 1: a balance that is empty or low is no row of the Sheet
        from whatifs import dash as DS
        row = next((r for r in DS.low_rows() if r["id"] == aid), None)
    if not row: send_text("That message is no longer open."); return "(no such row)"
    from whatifs import notify as NT
    btns = json.loads(row.get("buttons") or "[]"); at = _hhmm(NT.deadline(row))      # JOB 4 (a): on his phone a headline, three lines at most (what his silence does the last), his answers
    late = row.get("status") in ("OPEN", "QUEUED") and NT.overdue(row)      # DASH1 L (4): past its deadline - what happens in words, and no live tap
    tail = NT.overdue_words(row) if late else f"If you do nothing: {row['default_action']}" + (f" (from {at})" if at else "") + "." if row.get("default_action") else ""
    shut = late and NT.tap_gone(row)                                      # REST W3: a protective row keeps its taps while open
    tap = "" if shut or row.get("status") not in ("OPEN", "QUEUED") else NT.tap_words(row)      # DASH1 B1: what each tap changes and costs - its sentences name the buttons, so the phone's lines keep them
    shown = dict(row, text=f"{row.get('text') or ''} {tap}".strip()) if tap else row
    text = NT.phone(shown, tail) if NT.phone_on() else str(shown.get("text") or "") + ("\n" + tail if tail else "")
    pairs = [(str(lbl), f"ACT|{aid}|{i}") for i, (lbl, _v) in enumerate(btns)] if row.get("status") in ("OPEN", "QUEUED") and not shut else []
    if len(pairs) > 3: send_list(text, "Choose", [(p, lbl, _own_line(row, lbl)) for lbl, p in pairs])
    elif pairs: send_buttons(text, pairs)
    elif btns and row.get("status") not in ("OPEN", "QUEUED"): text = NT.settled(row); send_text(text)      # TOOLS JOIN list R (job 16 T4; Duet's 4bb2f7a, on REVIEW1 A11's words): a settled question is never asked again - he reads what happened to it
    else: send_text(text + ("" if row.get("status") in ("OPEN", "QUEUED") else f"\n({str(row.get('status')).lower()})"))
    from whatifs import postpage as PP
    if row.get("status") in ("OPEN", "QUEUED") and (d := PP.chat_extra(row)): send_text(d)      # HAND1: the description to copy, a message of its own
    return text

def send_menu_groups(text="What do you want to see?"):
    """A reply: the eight groups as one list - the menu IS the eight groups (item 150)."""
    return send_list(text, "Open", _menu_rows())

def _warning_room(row, now=None):
    """Job 91 (1): a balance, a key or a credit that ends (notify.PAUSE_TELLS) may start a message too - at most ONE a day (India's day) for all of
    them together; an alarm among them keeps its own road and is not counted here."""
    from whatifs import notify as NT
    if row.get("kind") not in NT.PAUSE_TELLS or NT.klass(row.get("kind")) == NT.ALARM: return False
    st = store(); ids = {r.get("id") for r in st.rows("Owner_Actions") if r.get("kind") in NT.PAUSE_TELLS and NT.klass(r.get("kind")) != NT.ALARM}
    day = (now or now_utc()).astimezone(NT.IST).date()
    for r in st.rows("WA_Outbox"):
        t = parse_iso(r.get("ts"))
        if r.get("action_id") in ids and r.get("wamid") and t and t.astimezone(NT.IST).date() == day: return False
    return True

def send_action(row):
    """notify hook for 'now' messages. Never raises.
    v12 B-OWNER: with TWO_SCREENS_ON only an ALARM row and a hit (notify.TOLD_ONCE) start a message (`push("alarm")`); every other row waits for the two lists."""
    if _on():
        from whatifs import notify as NT
        try: return push("alarm", row) if NT.klass(row["kind"]) == NT.ALARM or NT.cards_on() and row["kind"] in NT.TOLD_ONCE or (NT.road(row) != NT.BOARD if NT.few_on() else _warning_room(row)) else ""
        except Exception as e: log(f"WhatsApp alarm not sent ({type(e).__name__})", "WARN"); return ""
    if not configured(): return ""
    try:
        btns = json.loads(row.get("buttons") or "[]")
        if row.get("kind") == "build_ready":
            m = re.search(r"#(\d+)", row.get("text", "")); n = m.group(1) if m else ""
            pairs = [("Merge", f"MERGE|{n}"), ("Reject", f"REJECT|{n}")]
        else:
            pairs = [(str(lbl), f"ACT|{row['id']}|{i}") for i, (lbl, _v) in enumerate(btns)]
        text = row.get("text", "") + (f"  (If you do nothing: {row['default_action']})" if row.get("default_action") else "")
        wamid = send_buttons(text, pairs) if (in_window() and pairs) else (send_template(text, [p[0] for p in pairs], [p[1] for p in pairs]) if pairs else send_text(text))
        if wamid: _outbox(wamid, row.get("id"), row.get("kind"))
        return wamid
    except Exception as e:
        log(f"WhatsApp message not sent ({type(e).__name__}); the email copy went", "WARN"); return ""

# ------------------------------------------------------------------ inbound
def _chat_spend():
    from whatifs.governor import month_spend_of
    if _on(): return month_spend_of(["owner_chat", "owner_desk", "whatsapp"])      # v12 B-OWNER (R17 (9 b)): WhatsApp and the desk live INSIDE the chat's cap
    return month_spend_of(["owner_chat"])

def _history(n=12):
    rows = store().rows("WA_Chat")[-n:]
    return "\n".join(f"{r.get('who')}: {str(r.get('text'))[:600]}" for r in rows)

CHAT_SYSTEM = ("You are the Reality Engine's assistant on the owner's WhatsApp. The owner is not technical and reads on a phone: plain short sentences, "
               "brutally honest, no flattery. You know the channel only from the CONTEXT JSON. Never invent numbers. You cannot change the budget cap, "
               "quality gates or secrets; say which Settings cell the owner would change instead. When the owner proposes a concrete change and agrees to it, "
               "end your reply with ONE line 'SPEC: <what to build, plain words, with the switch to turn it off>' and 'KIND: tweak' or 'KIND: feature'. "
               "Otherwise no SPEC line.")

def chat(text, deep=False):
    """One chat turn. Returns (reply_text, spec, kind)."""
    from whatifs.models import ask
    from whatifs import dash as DS
    cap = S("CHAT_MONTHLY_CAP_INR", float); spent = _chat_spend()
    role = "owner_chat_deep" if deep else ("owner_chat_cheap" if spent >= cap else "owner_chat")
    snap = DS.build_snapshot()
    ctx = {"engine": snap.get("engine"), "money": {k: snap["money"].get(k) for k in ("month_spend", "cap", "credit_cover")}, "open_items": len(snap.get("docket", [])),
           "progress": snap.get("progress", {}).get("kpis"), "learned": snap.get("learned")}
    try:                                                         # v10.3: the same sections as the dashboard (numbers, hot topics, recommendations...)
        from whatifs import owner_view as OV
        ov = OV.build(); ctx["owner_view"] = {k: ov.get(k) for k in ("today", "numbers", "hot_topics", "recommendations", "observations", "strategy", "experiments", "money")}
    except Exception: pass
    prompt = (f"CONTEXT (every number has a src; cite the src when you use a number; say 'no data yet' when a section is empty; label guesses as interpretation): "
              f"{json.dumps(ctx, ensure_ascii=False, default=str)[:12000]}\nRECENT CHAT:\n{_history()}\nOWNER: {text}")
    reply = ask(role, CHAT_SYSTEM, prompt, want_json=False, max_tokens=1200 if not deep else 3000, fake_key="owner_chat")
    reply = str(reply or "").strip()
    m = re.search(r"^SPEC:\s*(.+)$", reply, re.M); k = re.search(r"^KIND:\s*(tweak|feature)", reply, re.M | re.I)
    spec = m.group(1).strip()[:300] if m else ""; kind = (k.group(1).lower() if k else "feature")      # PATCH1 R2-M9b: the spec fits whole on his "Build it" card
    clean = re.sub(r"^(SPEC|KIND):.*$", "", reply, flags=re.M).strip()
    meter = f"(chat this month: Rs {_chat_spend():.0f} of Rs {cap:.0f}{'; cheap model now' if role == 'owner_chat_cheap' else ''})"
    return f"{clean}\n{meter}", spec, kind

def _idea_spec(row):
    """PATCH1 R2-M9b: (words, kind) a "Build it" tap on an idea row builds - the spec kept in its key, else its text. His WhatsApp card shows these words."""
    meta = json.loads(row.get("dedupe_key", "").split("|", 2)[2] or "{}") if row.get("dedupe_key", "").startswith("idea|") else {}
    return meta.get("spec") or row.get("text", ""), meta.get("kind", "feature")

def _idea_answer(row, choice):
    if str(choice).upper().startswith("DESK "):                     # PART O O1: "Not what I meant" on the desk's idea row is the desk's tap
        from whatifs.org import desk as DESK
        return DESK._do(row, choice)
    if str(choice).upper().startswith("BUILD"):
        from whatifs.builds import request_build
        spec = json.loads(row.get("buttons") or "[]")
        ok = request_build(*_idea_spec(row))
        from whatifs.builds import said
        return said(ok)
    return "parked"

def register():
    from whatifs import notify as NT
    NT.register("idea", on_answer=_idea_answer)
    NT.register("wa_set", on_answer=lambda row, choice: __import__("whatifs.dash", fromlist=["route"]).route(choice)[1])
    NT.register("phone_lost", on_answer=_phone_lost_answer)      # 27 Dec 2026: the stop card's tap, by mail link or dashboard

def _reply(text): send_text(text)

def reply_answer(text, now=None):
    """v12 B-OWNER (PART 5): the desk's answer, weighed at a tick, as a REPLY while his 24-hour window is still open - never a new message (outside the
    window, and in his quiet hours, it waits for the morning message). Returns the message id or ''."""
    from whatifs import notify as NT
    if not in_window(now) or NT.in_quiet_hours(now): return ""      # FINISHED BY FABLE (CB-4): never in his quiet hours - the morning message carries the answer
    return send_text(text, kind="reply", now=now)                   # the wire's guard and the bill read the caller's clock (`_go` drops `now` when no kind is passed)

def _why(s):
    """Job 91 (1): Meta's own reason for a refused message, as the Worker passes it on (errors[0].code and .title only); {} when it gave none."""
    code, title = str(s.get("code") or "").strip(), scrub(str(s.get("title") or "")).strip()
    return {"error_code": code[:12], "error_title": title[:80]} if code or title else {}

def handle_inbound(payload_json):
    """repository_dispatch 'wa_inbound' entry point. Returns the number of messages handled."""
    from whatifs import dash as DS, notify as NT
    register()
    try: msg = DS.decrypt(json.loads(payload_json) if isinstance(payload_json, str) else payload_json)
    except Exception as e: log(f"WhatsApp payload not readable ({type(e).__name__})", "WARN"); return 0
    st = store(); seen = {r.get("msg_id") for r in st.rows("WA_Chat")}; n = 0
    for s in msg.get("statuses", []) or []:
        for r in st.rows("WA_Outbox"):
            if r.get("wamid") == s.get("id"): st.update_where("WA_Outbox", {"wamid": s["id"], "action_id": r.get("action_id")}, {"status": str(s.get("status"))[:20], **_why(s)})      # DESK Q1: one message may stand for several alarms - each row reads its fate
        if _why(s): log(f"WhatsApp marked a message {str(s.get('status'))[:20]}: code {_why(s)['error_code']}, {_why(s)['error_title']}", "WARN")      # job 91 (1): the one line of why
    for m in msg.get("messages", []) or []:
        mid = str(m.get("id") or "")
        if not mid or mid in seen: continue
        seen.add(mid); n += 1; set_setting("WA_LAST_INBOUND_AT", iso())
        payload, text = str(m.get("payload") or ""), str(m.get("text") or "").strip(); _n = 0      # FINISHED BY FABLE (CA5-2): the desk's number, once it took this line
        st.append("WA_Chat", [{"ts": iso(), "msg_id": mid, "who": "owner", "text": (payload or text)[:1500]}])
        if not answers_on():                        # 27 Dec 2026 (his phone is lost): read and kept above, never obeyed - no tap, word, menu or chat acts, whatever it says
            out = "WhatsApp answers are stopped: your message is read but not obeyed. To turn answers back on, tap your dashboard after its PIN."
            try: send_text(out)
            except Exception as e: log(f"the stopped-WhatsApp reply was not sent ({type(e).__name__})", "WARN")
            st.append("WA_Chat", [{"ts": iso(), "msg_id": mid + ".r", "who": "assistant", "text": out[:1500]}]); continue
        try:
            if payload.startswith("BRIEF|") or (not payload):               # v10.3 (K154): the owner-brief conversation (start, continue, lock)
                from whatifs import owner_brief as OB
                r = OB.button(payload) if payload.startswith("BRIEF|") else OB.handle(text)
                if r:
                    out, btns = r; send_buttons(out[-1020:], btns)
                    st.append("WA_Chat", [{"ts": iso(), "msg_id": mid + ".r", "who": "assistant", "text": out[:1500]}]); continue
            if _on() and (payload.startswith("OPEN|") or payload.startswith("CARD|")):      # v12 B-OWNER: his tap on "Open", or on a row of a list
                p = payload.split("|")
                if p[0] == "CARD" or p[1:2] == ["alarm"]: out = send_card(p[-1])
                elif p[1:2] == ["needs"]:
                    rows = _decisions(); out = "(the needs list)"
                    if rows: send_list(f"Needs you: {len(rows)}.", "Open", [_decision(r) for r in rows[:10]])
                    else: send_text("Nothing needs you now."); out = "(nothing needs you)"
                elif p[1:2] == ["alarms"]:                                # DESK Q1: the one message for several alarms - the ones still open
                    rows = [r for r in NT.open_rows() if NT.klass(r.get("kind")) == NT.ALARM]; out = "(the open alarms)"
                    if rows: send_list(f"Open alarms: {len(rows)}.", "Open", _alarm_list(rows))
                    else: send_text("No alarm is open now."); out = "(no alarm is open)"
                else: send_menu_groups(); out = "(the eight groups)"
                st.append("WA_Chat", [{"ts": iso(), "msg_id": mid + ".r", "who": "assistant", "text": out[:1500]}]); continue
            if payload.startswith("MENU|"):                              # v10.3: the menu system (list rows and buttons carry MENU|<section>)
                sec = payload.split("|", 1)[1]
                if _on() and sec == "menu": send_menu_groups(); out = "(the eight groups)"       # v12 B-OWNER (R18 (7 f)): the menu IS the eight groups
                elif _on() and sec in dict(MENU_GROUPS): out = send_group(sec)
                elif sec == "menu": send_menu(); out = "(menu sent)"
                else: out = send_section(sec)
                st.append("WA_Chat", [{"ts": iso(), "msg_id": mid + ".r", "who": "assistant", "text": out[:1500]}]); continue
            if not payload and text.lower() in ("menu", "hi", "start", "options"):
                if _on(): send_menu_groups()
                else: send_menu("Hi. What do you want to see?")
                st.append("WA_Chat", [{"ts": iso(), "msg_id": mid + ".r", "who": "assistant", "text": "(menu sent)"}]); continue
            if not payload and text.lower().startswith("demo"):
                parts = text.lower().split(); sec = parts[1] if len(parts) > 1 and parts[1] in dict((k, 1) for k, _, _ in MENU_ROWS) else "numbers"
                out = send_section(sec, demo=True); st.append("WA_Chat", [{"ts": iso(), "msg_id": mid + ".r", "who": "assistant", "text": out[:1500]}]); continue
            if payload and re.match(r"^[A-Z]{2,12}(\|[A-Za-z0-9_.:+\-]{0,80}){0,3}$", payload):
                ok, note = DS.route(payload); out = ("Done: " if ok else "Not done: ") + str(note)
            elif m.get("type") in ("image", "video", "document"):
                out = "I can read text and links here. Screenshots and videos: send the link, or describe what you liked."
            else:
                low = text.lower()
                if low in ("status", "stats", "how are we doing"):
                    snap = DS.build_snapshot(); mo = snap["money"]; nr = (snap["engine"] or {}).get("next_release") or {}
                    out = (f"Engine {snap['engine']['status']} ({snap['engine']['mode']}). Spend Rs {mo['month_spend']} of Rs {mo['cap']}. "
                           f"Next: {nr.get('title') or '-'} at {_his_time(nr.get('slot_iso')) or '-'}. Waiting for you: {len(snap['docket'])}.")
                elif low in ("pause", "resume"):
                    ok, note = DS.route(low.upper()); out = ("Done: " if ok else "Not done: ") + note
                else:
                    deep = low.startswith("think hard"); line = ""
                    if _on():                                    # v12 B-OWNER (PART 5, R17 (10 a)): ONE place - a typed line that is not a fixed word is his input,
                        from whatifs.org import desk as DESK      # taken BEFORE the chat answers; a bare acknowledgement is talk (R17 ADDS (D))
                        if not DESK.talk(text): _n, line = DESK.take(text, "whatsapp", ref=mid)
                    try: out, spec, kind = chat(re.sub(r"^think hard:?\s*", "", text, flags=re.I) if deep else text, deep=deep)
                    except Exception as e:                       # FINISHED BY FABLE (CA5-2, R1-128): a failed chat never drops the desk's line nor marks his question answered
                        if not _n: raise                         # no input of his was taken (talk, the switch off): today's words, below
                        out, spec, kind = f"I could not answer just now ({type(e).__name__}).", "", "feature"
                        if not line: line = f"Your question is kept as input {_n}; its answer comes in a later message here, or in the morning message."
                    else:
                        d = next((x for x in st.rows("Owner_Desk") if str(x.get("ref") or "") == mid), None) if _n and not line else None
                        if d is not None and not d.get("verdict"):      # his question, answered by THIS reply: stamped now, never before (a tick answers it otherwise)
                            st.update("Owner_Desk", "ref", mid, {"verdict": "ANSWERED", "how": "answered in the chat", "briefed": iso()})
                    if line: out = f"{out}\n\n{line}"                # the desk's verdict ends the chat's reply
                    if spec:
                        never_parked = _on(); aid = ""; shown = spec      # v12 B-OWNER: his idea is never parked by silence - no default, no expiry, open until he taps
                        if never_parked:                         # FINISHED BY FABLE (CB-1): ONE card a line - where the desk made its own `idea` row for this message, that row is the card
                            d = next((x for x in st.rows("Owner_Desk") if str(x.get("ref") or "") == mid), None)
                            a = next((x for x in st.rows("Owner_Actions") if x.get("id") == d.get("action")), None) if d and d.get("action") else None
                            if a and a.get("kind") == "idea" and a.get("status") in ("OPEN", "QUEUED"): aid, kind, shown = a["id"], "feature", _idea_spec(a)[0]
                        if not aid:
                            aid = NT.send("idea", f"Build this? {spec}", [("Build it", "BUILD"), ("Park", "PARK")], tier="fyi", default=None if never_parked else "parked",
                                          expires_h=None if never_parked else 24 * 7, dedupe_key="idea|" + mid + "|" + json.dumps({"spec": spec, "kind": kind}))
                        from whatifs.builds import est_inr
                        tail = f"\n\nBuild this? {shown}\n\nBuild it ({kind}, about Rs {est_inr():,.0f} from the month's build money)?"      # PATCH1 R2-M9b: his tap shows the very words it builds; item 630 (TOOLS I3): its rupees, never a plan
                        keep = min(560, 1000 - len(tail))                 # the whole message stays under WhatsApp's 1,024 characters
                        from whatifs import touches as TO      # PART O O1: the desk's idea row carries Not what I meant as its third tap
                        send_buttons((out[-keep:] if keep > 0 else "") + tail, [("Build it", f"ACT|{aid}|0"), ("Park", f"ACT|{aid}|1")] + TO.meant_button(aid))
                        st.append("WA_Chat", [{"ts": iso(), "msg_id": mid + ".r", "who": "assistant", "text": out[:1500]}]); continue
        except Exception as e:                                   # FINISHED BY FABLE (CA5-2, R1-128): once the desk took his line, never "Nothing was changed"
            out = f"Something failed on my side ({type(e).__name__}). " + (f"Your words are kept as input {_n}." if _n else "Nothing was changed.")
        st.append("WA_Chat", [{"ts": iso(), "msg_id": mid + ".r", "who": "assistant", "text": out[:1500]}])
        if not ((_n and _readback(out, _n)) or (payload and _follow(payload))): _reply(out)      # PART O O1: a read-back goes out with its own buttons as the ONE reply; O3: Don't publish -> the why row
    log(f"WhatsApp: {n} message(s) handled"); return n

def _follow(payload):
    """PART O O3 / O2: True when the answer to his tap went out as its follow-up row (Don't publish -> the why row; a weekly pick -> the rest)."""
    from whatifs import touches as TO
    aid = TO.wa_follow(payload)
    if aid: send_card(aid)
    return bool(aid)

def _readback(text, n):
    """PART O O1: True when his typed line's read-back went out with its row's buttons (Not what I meant, Always, Do it)."""
    from whatifs import touches as TO
    r = TO.wa_reply(text, n)
    return bool(r and send_buttons(*r))

def ensure_templates():
    """Create the utility template once (Meta approves it in minutes to hours). Returns True when it exists or was submitted."""
    if not (env("WA_TOKEN") and env("WA_WABA_ID")) or FAKE: return False
    import requests
    base = f"https://graph.facebook.com/{S('WA_GRAPH_VERSION')}/{env('WA_WABA_ID')}/message_templates"
    h = {"Authorization": f"Bearer {env('WA_TOKEN')}"}
    have = requests.get(base, headers=h, params={"name": S("WA_OPEN_TEMPLATE") if _on() else S("WA_TEMPLATE_NAME")}, timeout=30).json().get("data", [])
    if have: return True
    body = {"name": S("WA_TEMPLATE_NAME"), "language": S("WA_TEMPLATE_LANG"), "category": "UTILITY",
            "components": [{"type": "BODY", "text": "Reality Engine update: {{1}} Your options: {{2}} Tap a button to reply.", "example": {"body_text": [["Video EP12 is held after the quality check.", "1) Fix and post  2) Skip"]]}},
                           {"type": "BUTTONS", "buttons": [{"type": "QUICK_REPLY", "text": "1"}, {"type": "QUICK_REPLY", "text": "2"}, {"type": "QUICK_REPLY", "text": "3"}]}]}
    if _on(): body = open_template()                             # v12 B-OWNER (item 150): the ONE template, "Open"
    r = requests.post(base, headers=h, json=body, timeout=30)
    if r.status_code >= 300:                                     # v10.2 (#10): Meta's reason is logged (code/subcode/message; never the token)
        try: er = r.json().get("error", {}); why = f"code {er.get('code')}/{er.get('error_subcode')}: {er.get('error_user_msg') or er.get('message')}"
        except Exception: why = r.text[:200]
        log(f"WhatsApp template REJECTED ({r.status_code}): {why}", "ERROR"); return False
    log(f"WhatsApp template submitted ({r.status_code})"); return True

def template_status():
    """v12 B-OWNER (PART 8): the Open template's status at Meta (APPROVED, PENDING, REJECTED), "" when it cannot be read; the stand-in answers APPROVED."""
    if FAKE: return "APPROVED"
    if not (env("WA_TOKEN") and env("WA_WABA_ID")): return ""
    try:
        import requests
        d = requests.get(f"https://graph.facebook.com/{S('WA_GRAPH_VERSION')}/{env('WA_WABA_ID')}/message_templates", headers={"Authorization": f"Bearer {env('WA_TOKEN')}"},
                         params={"name": S("WA_OPEN_TEMPLATE")}, timeout=30).json().get("data", [])
        return str((d[0] if d else {}).get("status") or "")
    except Exception as e: log(f"WhatsApp template status not read: {scrub(e)[:120]}", "WARN"); return ""

def currency_watch(get=None):
    """22 Dec 2026: the currency of his WhatsApp Business Account, read once each daily learning job, in a pause too - one free GET of the account's field
    `currency` (developers.facebook.com/docs/graph-api/reference/whats-app-business-account). Meta: from 1 January 2027 it no longer delivers for accounts of
    businesses in India that are not in rupees. Not INR = ONE card, never said again while that currency stands (cell WA_CURRENCY_SEEN); INR = nothing, and an
    open card closes itself (settle.currency_settled). Not readable = one log line without the account's id (the repository's logs are public), no card. Nothing
    is ever sent to Meta here: a move to a rupee account needs his typed yes."""
    if FAKE and get is None: return ""
    cur, why = "", "WA_TOKEN or WA_WABA_ID is not set"
    if env("WA_TOKEN") and env("WA_WABA_ID"):
        try:
            import requests
            r = (get or requests.get)(f"https://graph.facebook.com/{S('WA_GRAPH_VERSION')}/{env('WA_WABA_ID')}", headers={"Authorization": f"Bearer {env('WA_TOKEN')}"},
                                      params={"fields": "currency"}, timeout=30)
            d = r.json(); cur = str(d.get("currency") or "").strip().upper(); why = f"Meta's answer {r.status_code} (code {(d.get('error') or {}).get('code')}) holds no currency"
        except Exception as e: why = type(e).__name__             # its name only: its words hold the address with the account's id
    if not re.fullmatch(r"[A-Z]{3}", cur): log(f"WhatsApp: the account's currency was not read: {why}", "WARN"); return ""
    if cur == str(S("WA_CURRENCY_SEEN") or "").split(" ")[0]: return cur
    if cur != "INR":
        from whatifs import notify as NT
        NT.send("wa_currency", f"WhatsApp may not deliver from 1 January 2027: its account at Meta is billed in {cur}, not in rupees. The way out is a rupee account under the same number: say yes in your chat with "
                "Claude (it is there until 10 January) and it is made with you there; you add your card yourself. The way is not in this message's button: the pipeline cannot do it. Meta names the accounts of businesses in India; whether one paid by card is meant is not known. Nothing was changed: your dashboard "
                "and your e-mail carry everything meanwhile.",
                [("Done", "OK")], tier="now", default="nothing is changed; your dashboard and your e-mail carry everything", dedupe_key=f"wa_currency|{cur}")
    set_setting("WA_CURRENCY_SEEN", f"{cur} {iso()}"); return cur

def ensure_subscribed():
    """v10.2 (#11): Meta only delivers inbound messages after the app is subscribed to the WhatsApp Business Account (POST subscribed_apps)."""
    if not (env("WA_TOKEN") and env("WA_WABA_ID")) or FAKE: return False
    import requests
    base = f"https://graph.facebook.com/{S('WA_GRAPH_VERSION')}/{env('WA_WABA_ID')}/subscribed_apps"
    h = {"Authorization": f"Bearer {env('WA_TOKEN')}"}
    r = requests.post(base, headers=h, timeout=30)
    ok = r.status_code < 300 and bool((r.json() or {}).get("success", True))
    log(f"WhatsApp app subscription to the business account: {'OK' if ok else 'FAILED ' + r.text[:160]}", "INFO" if ok else "ERROR"); return ok


def _his_time(t):
    """JOIN3 P3 (his item 638): a clock time in his time, never a UTC clock (notify.his_time; imported here, notify imports this module)."""
    from whatifs.notify import his_time
    return his_time(t)
