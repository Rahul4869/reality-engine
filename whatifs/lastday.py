"""Cards that know their last day: a claim, a refused or stopped income and a strike, each with its date worked out from YouTube's help pages read 27 Dec 2026. See docs/CURRENT/SYSTEM.md."""
# Facts, read 27 Dec 2026: (a) a copyright claim is disputed within 5 days, all income since its first day is then held, later only from the dispute day, and after 5 days of nothing the held income goes to the claimant
# (support.google.com/youtube/answer/7000961); (b) a refused Partner Program application is appealed within 21 days, else applied for again 30 days after a first refusal and 90 days after a later one
# (support.google.com/youtube/answer/9235730); (c) warned that income will be stopped: appeal within 7 days else it is stopped, then appeal within 21 days, an answer within 14, a new application after 90
# (support.google.com/youtube/answer/9564590); (e) a first Community Guidelines strike stops uploads for one week and goes after 90 days (support.google.com/youtube/answer/2802032).
from __future__ import annotations
import datetime as dt, json
from whatifs.core import S, iso, log, now_utc, parse_iso, scrub, set_setting

READ = "2026-12-27"
FACTS = {
    "claim_dispute_days": (5, "https://support.google.com/youtube/answer/7000961", READ),
    "ypp_appeal_days": (21, "https://support.google.com/youtube/answer/9235730", READ),
    "ypp_reapply_first_days": (30, "https://support.google.com/youtube/answer/9235730", READ),
    "ypp_reapply_later_days": (90, "https://support.google.com/youtube/answer/9235730", READ),
    "income_appeal_days": (7, "https://support.google.com/youtube/answer/9564590", READ),
    "income_second_appeal_days": (21, "https://support.google.com/youtube/answer/9564590", READ),
    "income_answer_days": (14, "https://support.google.com/youtube/answer/9564590", READ),
    "income_reapply_days": (90, "https://support.google.com/youtube/answer/9564590", READ),
    "income_url": "https://support.google.com/youtube/answer/9564590",
    "strike_upload_stop_days": (7, "https://support.google.com/youtube/answer/2802032", READ),
    "strike_expires_days": (90, "https://support.google.com/youtube/answer/2802032", READ),
    "appeal_address_within_s": (30, "https://support.google.com/youtube/answer/9235730", READ),
}
APPEAL_LINE = "upload it as unlisted, then Studio, Earn, Start appeal, paste its link, and delete no film before the appeal"   # the pipeline never uploads the appeal film by itself: one tap by him, and no film is deleted before an appeal (help page 9564590, read 27 Dec 2026)


def _at(when):
    if isinstance(when, dt.datetime): return when if when.tzinfo else when.replace(tzinfo=dt.timezone.utc)
    if isinstance(when, dt.date): return dt.datetime(when.year, when.month, when.day, tzinfo=dt.timezone.utc)
    p = parse_iso(str(when))
    if p: return p
    d = dt.date.fromisoformat(str(when)[:10]); return dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc)


def deadline(when, days):
    """The last day: when plus so many days, worked out and never written as soon."""
    return _at(when) + dt.timedelta(days=float(days))


def third_point(when, days):
    """When a third of the time is left: two thirds of the window have run."""
    return _at(when) + dt.timedelta(seconds=float(days) * 86400 * 2 / 3)


def day_words(when):
    d = _at(when); return f"{d.day} {d:%B} {d.year}"


def on():
    return S("LASTDAY_ON", bool)


def _matters():
    try: d = json.loads(S("LASTDAY") or "{}"); return d if isinstance(d, dict) else {}
    except (TypeError, ValueError): return {}


def _save(m):
    set_setting("LASTDAY", json.dumps(m, separators=(",", ":")))


def _hours_until(dl, now):
    return max(1.0, (_at(dl) - _at(now)).total_seconds() / 3600.0)


def _appeal_link():
    """The appeal film's link in Drive: the one already made, else start making it now from the saved proofs (never sent anywhere)."""
    try:
        old = json.loads(S("APPEAL_FILM") or "{}")
        if old.get("link"): return str(old["link"])
    except (TypeError, ValueError):
        pass
    from whatifs import judgejob as JJ
    if not JJ.can_look():      # no ffmpeg: nothing is bought on a machine that cannot make the film
        log("lastday: the appeal film could not be made yet (no ffmpeg on this machine)", "WARN"); return ""
    try:
        from whatifs import proof as PRF
        return str((PRF.appeal() or {}).get("link") or "")
    except Exception as e:
        log(f"lastday: the appeal film could not be made yet ({scrub(e)[:120]})", "WARN"); return ""


def _send(mid, kind, text, dedupe, default, dl, days, when, now, buttons=()):
    from whatifs import notify as NT
    if not on(): return None
    aid = NT.send(kind, text, list(buttons), tier="now", urgent=True, default=default,
                  expires_h=_hours_until(dl, now), dedupe_key=dedupe)
    if aid:
        m = _matters(); m[mid] = {"kind": kind, "text": text, "dedupe": dedupe, "default": default, "buttons": [list(b) for b in buttons],
                                  "at": iso(_at(when)), "deadline": iso(_at(dl)), "days": float(days), "repeated": False}
        _save(m)
    return aid


def send_claim(vid, when, title="", now=None):
    """(a) A copyright claim found on a film: dispute within 5 days. One card of the kind film_changed, as shown.py has always sent it."""
    now = now or _at(when); dl = deadline(when, FACTS["claim_dispute_days"][0]); name = str(title or vid)
    text = (f"Dispute the copyright claim on \"{name}\" in Studio by {day_words(dl)}: open https://studio.youtube.com/video/{vid}/edit and choose Dispute. "
            f"If you do nothing, the held income goes to the claimant after that date; dispute within {FACTS['claim_dispute_days'][0]} days keeps all income since its first day.")
    return _send(f"claim|{vid}|{iso(_at(when))[:10]}", "film_changed", text, f"film_changed|{vid}|claim",
                 "the held income goes to the claimant", dl, FACTS["claim_dispute_days"][0], when, now, [("Seen", "SEEN")])


def send_ypp_refused(when, later=False, now=None):
    """(b) Partner Program application refused: appeal within 21 days with the appeal film, else apply again after 30 days (90 after a later refusal). Kind ypp_tier, as ypp.py has always sent."""
    now = now or _at(when); appeal_dl = deadline(when, FACTS["ypp_appeal_days"][0])
    again_days = FACTS["ypp_reapply_later_days"][0] if later else FACTS["ypp_reapply_first_days"][0]
    reapply = deadline(when, again_days); link = _appeal_link()
    film = f"the appeal film that shows how our films are made is at {link}" if link else "no appeal film could be made yet from the saved proofs"
    text = (f"Appeal the Partner Program refusal by {day_words(appeal_dl)} in Studio, Earn, with the appeal film that shows how our films are made. "
            f"If you do nothing, you can apply again from {day_words(reapply)} ({again_days} days after this refusal) and no income starts before then; {film}; {APPEAL_LINE}.")
    return _send(f"ypp_refused|{iso(_at(when))[:10]}|{'later' if later else 'first'}", "ypp_tier", text,
                 f"ypp_tier|refused|{iso(_at(when))[:10]}|{'later' if later else 'first'}",
                 f"apply again from {day_words(reapply)}", appeal_dl, FACTS["ypp_appeal_days"][0], when, now)


def income_stop(when, stage="warned", now=None):
    """(c) Warned that income will be stopped (appeal within 7 days), or stopped already (appeal within 21 days, an answer within 14, a new application after 90). Kind ypp_tier, as ypp.py has always sent the Partner Program cards."""
    now = now or _at(when); link = _appeal_link(); when_s = iso(_at(when))[:10]
    if stage == "warned":
        dl = deadline(when, FACTS["income_appeal_days"][0])
        text = (f"Appeal the warning that income will be stopped by {day_words(dl)} in Studio, Earn, with the appeal film that shows how our films are made. "
                f"If you do nothing, income is stopped after that date; {'the appeal film is at ' + link if link else 'no appeal film could be made yet from the saved proofs'}; {APPEAL_LINE}.")
        return _send(f"income|{when_s}|warned", "ypp_tier", text, f"ypp_tier|income|{when_s}|warned",
                     "income is stopped", dl, FACTS["income_appeal_days"][0], when, now)
    if stage != "stopped": raise ValueError(f"unknown income stage {stage!r}")
    dl = deadline(when, FACTS["income_second_appeal_days"][0]); reapply = deadline(when, FACTS["income_reapply_days"][0]); answer = deadline(dl, FACTS["income_answer_days"][0])
    text = (f"Appeal the stopped income by {day_words(dl)} in Studio, Earn, with the appeal film that shows how our films are made. "
            f"If you do nothing, a new application is possible only from {day_words(reapply)} ({FACTS['income_reapply_days'][0]} days after the stop), and YouTube answers an appeal within {FACTS['income_answer_days'][0]} days, by {day_words(answer)}; {'the appeal film is at ' + link if link else 'no appeal film could be made yet from the saved proofs'}; {APPEAL_LINE}.")
    return _send(f"income|{when_s}|stopped", "ypp_tier", text, f"ypp_tier|income|{when_s}|stopped",
                 f"a new application from {day_words(reapply)}", dl, FACTS["income_second_appeal_days"][0], when, now)


def send_strike(when, vid="", now=None):
    """(e) A Community Guidelines strike: no uploads for one week, and it goes after 90 days. Kind risk_lock, as risk.py has always sent its lock."""
    now = now or _at(when); stop_dl = deadline(when, FACTS["strike_upload_stop_days"][0]); gone = deadline(when, FACTS["strike_expires_days"][0])
    text = (f"Do not upload while the strike lasts (no uploads for one week): uploads are closed until {day_words(stop_dl)} and the strike goes after {FACTS['strike_expires_days'][0]} days, on {day_words(gone)}. "
            f"If you do nothing, nothing else happens and the upload ban ends on {day_words(stop_dl)}; look at the reason in Studio at https://studio.youtube.com/ .")
    return _send(f"strike|{vid or iso(_at(when))[:10]}", "risk_lock", text, f"risk_lock|strike|{vid or iso(_at(when))[:10]}",
                 f"uploads open again on {day_words(stop_dl)}", stop_dl, FACTS["strike_upload_stop_days"][0], when, now)


def strike_until(now=None):
    """When an active YouTube strike upload stop ends, or None."""
    now = _at(now or now_utc()); ends = []
    for k, x in _matters().items():
        if str(k).startswith("strike|"):
            dl = parse_iso(x.get("deadline"))
            if dl and now < dl: ends.append(dl)
    return max(ends) if ends else None


def tick(now=None):
    """Each still-open matter is repeated once, when a third of its time is left, never twice. Rs 0; nothing while LASTDAY_ON is off."""
    if not on(): return 0
    from whatifs import notify as NT
    now = now or now_utc(); m = _matters(); sent = 0
    for mid, x in list(m.items()):
        if x.get("repeated"): continue
        at, dl, days = parse_iso(x.get("at")), parse_iso(x.get("deadline")), float(x.get("days") or 0)
        if not at or not dl or now < third_point(at, days): continue
        try:
            aid = NT.send(x["kind"], x["text"], [tuple(b) for b in (x.get("buttons") or [])], tier="now", urgent=True,
                          default=x.get("default") or "", expires_h=_hours_until(dl, now), dedupe_key=str(x["dedupe"]) + "|again")
        except Exception as e:
            log(f"lastday: the repeat of {mid} was not sent ({scrub(e)[:120]})", "WARN"); continue
        if aid: m[mid] = dict(x, repeated=True); sent += 1
    if sent: _save(m)
    return sent
