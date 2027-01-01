"""Meta renewal instructions and the last known state of the two publishing keys. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import html

from whatifs.core import env, iso, now_utc, parse_iso, store

PAGE, WA = "META_PAGE_KEY", "WA_TOKEN"
NAMES = {PAGE: "Facebook and Instagram", WA: "WhatsApp"}
APP_ACCESS = {PAGE: "META_PAGE_APP_ACCESS", WA: "WA_APP_ACCESS"}
ITEMS = {PAGE: "Meta Page key (META_PAGE_KEY)", WA: "Meta WhatsApp token (WA_TOKEN)"}
EXPLORER = "https://developers.facebook.com/tools/explorer/"
DEBUGGER = "https://developers.facebook.com/tools/debug/accesstoken/"
BUSINESS = "https://business.facebook.com/latest/settings"
STEPS = {      # job 97 (2): the Page key is taught the way that never ends
    PAGE: f"The way that lasts: open Meta Business Settings ({BUSINESS}). Tap Users > System users and choose your system user (or tap Add and make one with the Admin role). "
          "Tap Assign assets and give it your Page and its Instagram account, with full control. "
          "Tap Generate token, pick your app, and set the token's expiry to Never. "
          "Select pages_show_list, pages_read_engagement, pages_manage_posts, read_insights, instagram_basic, instagram_content_publish and instagram_manage_insights, tap Generate token and copy it. "
          f"Then open Meta's Graph API Explorer ({EXPLORER}), paste that key in Access Token, choose GET, enter /me/accounts in the request box and tap Submit. "
          "Copy the access_token beside your Page's name: that is your Page's own key, and it has no end date.",
    WA: f"Open Meta Business Settings ({BUSINESS}). Tap System users, select the user for WhatsApp, then tap Generate token. "
        "Pick your app, choose Never if available, and select business_management, whatsapp_business_messaging and whatsapp_business_management. "
        "Tap Generate token and copy the new key.",
}
REMIND_DAYS = (3, 10, 21)
KIND = "meta_key_renewal"
DEAD = "meta-dead"
END = "meta-end:"


def instructions(key):
    repo = env("GITHUB_REPOSITORY")
    link = f" (https://github.com/{repo}/settings/secrets/actions)" if repo else ""
    return (STEPS[key] + f" In your GitHub repository{link}, go to Settings > Secrets and variables > Actions. "
            f"Tap the pencil next to {key}, paste the new key and tap Update secret.")


def tags(row):
    return str(row.get("reminded") or "").split(",")


def ends_at(row):
    exact = next((parse_iso(t[len(END):]) for t in tags(row) if t.startswith(END)), None)
    # Old calendar rows know the date but do not know the hour.
    return exact or parse_iso(str(row.get("expires") or "")[:10] + "T00:00:00Z")


def row_for(key):
    return next((r for r in store().rows("Expiry_Calendar") if r.get("item") == ITEMS[key]), {})


PLATFORMS = ("instagram", "facebook")      # job 107 (2): a Page key refused on ONE platform's call waits on that platform alone (tag meta-dead:<platform>)


def dead(key, now=None, platform=None):
    """Is the key dead (marked, or past its end)? platform = is it dead for that platform's calls (job 107 (2)): the whole key, or that platform alone."""
    row = row_for(key)
    end = ends_at(row)
    return DEAD in tags(row) or bool(end and end <= (now or now_utc())) or bool(platform) and f"{DEAD}:{platform}" in tags(row)


def dead_on(row):
    """Job 107 (2): the platforms whose own call was refused while the key itself is not marked dead."""
    return [p for p in PLATFORMS if f"{DEAD}:{p}" in tags(row)]


class Rejected(RuntimeError):
    """Meta refused the publishing key."""


def rejected(reply):
    """The Graph error code for an invalid or expired sign-in."""
    error = reply.get("error") if isinstance(reply, dict) else None
    return isinstance(error, dict) and str(error.get("code")) == "190"


def check_reply(reply):
    if rejected(reply):
        raise Rejected("Meta refused the key")


def mark_dead(key, row=None, platform=None):
    """The key is refused: on every call (platform None), or on one platform's call only (job 107 (2): Instagram's 190 stops Instagram, never Facebook)."""
    row = row or row_for(key)
    if not row:
        from whatifs import caretaker as CT
        CT.ensure_expiry_seed()
        row = row_for(key)
    mark = f"{DEAD}:{platform}" if platform else DEAD
    if mark not in tags(row):
        store().update("Expiry_Calendar", "item", row["item"],
                       {"reminded": ",".join([t for t in tags(row) if t] + [mark])})


ASKED = "meta-asked:"


def _get(url, token):
    from whatifs.core import FAKE
    if FAKE:
        raise RuntimeError("fake mode: no live look")
    import requests
    return requests.get(url, params={"fields": "id"}, headers={"Authorization": f"Bearer {token}"}, timeout=30)


def ask_again(key, row, now):
    """While a key is marked dead, Meta is asked once a day with the key itself (free), so a renewed key is seen without any app access key. True = Meta
    answered: the key works. A refusal keeps it dead; anything else is unknown and asked again tomorrow."""
    end = ends_at(row)
    mark = f"{ASKED}{now:%Y-%m-%d}"
    whole = DEAD in tags(row) or bool(end and end <= now); parts = dead_on(row) if key == PAGE else []
    if not (whole or parts) or mark in tags(row) or not env(key) or (key == WA and not env("WA_PHONE_ID")):
        return False
    from whatifs.core import S
    version, who = (S("META_GRAPH_VERSION"), "me") if key == PAGE else (S("WA_GRAPH_VERSION"), env("WA_PHONE_ID"))
    row = dict(row, reminded=",".join([t for t in tags(row) if t and not t.startswith(ASKED)] + [mark]))
    store().update("Expiry_Calendar", "item", row["item"], {"reminded": row["reminded"]})
    def answers(what):
        try:
            reply = _get(f"https://graph.facebook.com/{version}/{what}", env(key)); body = reply.json()
            return reply.status_code == 200 and isinstance(body, dict) and bool(body.get("id"))
        except Exception:
            return False
    if parts and not whole:      # job 107 (2): the same KIND of call that was refused, a free reading one (the account's own id), never a post; /me answers for a key Instagram refuses
        back = [p for p in parts if (acc := str(S("IG_USER_ID" if p == "instagram" else "FB_PAGE_ID") or "").strip()) and answers(acc)]
        if not back: return False
        row = dict(row, reminded=",".join(t for t in tags(row) if t not in {f"{DEAD}:{p}" for p in back}))
        store().update("Expiry_Calendar", "item", row["item"], {"reminded": row["reminded"]})
        if dead_on(row): return False      # the other platform still waits: its one alarm stays
        observed(key, dict(row, reminded=row["reminded"] + "," + DEAD), None); return True
    answered = answers(who)
    if answered:
        observed(key, row, None)
    return answered


def observed(key, row, end):
    """Record a successful check, and close the owner's card when Meta gives a later end."""
    from whatifs import caretaker as CT, notify as NT
    st = store()
    previous = ends_at(row)
    old_tags = tags(row)
    restored = DEAD in old_tags and (not end or end > now_utc())
    if not end or (previous and end > previous) or restored:
        NT.close_key(f"{KIND}|{key}", "Meta confirmed the replacement key works")
        NT.close_key(f"expiry|{row['item']}|", "Meta confirmed the replacement key works", prefix=True)
    kept = [t for t in old_tags if t and t not in (DEAD, "noend") and not t.startswith(END)]
    if restored:
        kept = [t for t in kept if not t.startswith("meta-stopped:")]
    if end:
        changes = {"expires": end.date().isoformat(), "reminded": ",".join(kept + [END + iso(end)]),
                   "renew": instructions(key)}
        if any(str(row.get(k) or "") != v for k, v in changes.items()):
            st.update("Expiry_Calendar", "item", row["item"], changes)
    elif "noend" not in tags(row) or DEAD in tags(row):
        CT.mark_noend(st, dict(row, reminded=",".join(kept), renew=instructions(key)))


def remind(key, row, now):
    """Keep one card per key and send one copy of each reminder by email."""
    from whatifs import notify as NT
    end = ends_at(row)
    parts = dead_on(row) if key == PAGE else []
    stopped = DEAD in tags(row) or bool(end and end <= now) or bool(parts)      # job 107 (2): one platform refused = ONE alarm too
    if not end and not stopped:
        return []
    left = (end.date() - now.date()).days if end else 0
    band = "stopped" if stopped else next((str(days) for days in REMIND_DAYS if left <= days), "")
    if not band:
        return []
    mark = f"meta-{band}:{iso(end) if end else 'unknown'}"
    if mark in tags(row):
        return []
    name = NAMES[key] if not parts or DEAD in tags(row) or (end and end <= now) else " and ".join(p.capitalize() for p in parts)
    if stopped:
        opening = (f"Your key for {name} has stopped working. Posts on {name} wait while YouTube carries on."
                   if key == PAGE else "Your WhatsApp key has stopped working. WhatsApp messages wait while YouTube carries on.")
    else:
        opening = f"Your key for {name} ends on {end:%d %b %Y}."
    text = opening + " " + instructions(key)
    dedupe = f"{KIND}|{key}"
    st = store()
    card = next((r for r in NT.open_rows() if r.get("dedupe_key") == dedupe), None)
    if not card:
        aid = NT.send("meta_key_renewal", text, dedupe_key=dedupe, default="this closes when Meta confirms your new key")
        card = next((r for r in NT.open_rows() if r.get("id") == aid), {})
    if not card:
        return []
    if card.get("text") != text:
        st.update("Owner_Actions", "id", card["id"], {"text": text})
    if NT.mail("meta_key_renewal", NT.subject(opening), f"<p>{html.escape(text)}</p>", screens=False):
        st.update("Expiry_Calendar", "item", row["item"],
                  {"reminded": ",".join([t for t in tags(row) if t] + [mark])})
        return [f"{row['item']}:{band}"]
    return []
