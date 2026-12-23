"""The free looks at the tools a Short lives on: the voice, the makers, fal's money, the dollar, the downloads, GitHub, Drive, Gmail and YouTube's numbers. See docs/CURRENT/SYSTEM.md."""
# TOOLS 2 (22 Dec 2026; the list: DUET/TOOLS_LIST.md): each function is the live look of ONE row of the watch book (drift.PROBES) and is called by drift.run,
# weekly or - the voice and the money, whose silent death costs films - daily. Free: no look buys anything. ("ok" | "changed" | "blind", a note): "changed" only
# when the provider itself says so; an answer that cannot be read is "blind", never "gone". `ask(url, params, headers)` -> (status code, reply); tests plant their own.
from __future__ import annotations
import functools, math, os, re
from whatifs.core import S, env, log, now_utc, set_setting, store

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GONE = (404, 410)
TO_DO = "Open Claude, paste this message and ask it to {what}."
FAL_BILL = "https://api.fal.ai/v1/account/billing"            # fal's own page of 22 Dec 2026: needs the key's right billing:usage:read (kinds BILLING, READONLY, FULL)
DOWNLOADS = ("https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf", "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf",      # what a job fetches before it works (.github/workflows/special.yml)
             "https://download.pytorch.org/whl/cpu/torch/", "https://pypi.org/simple/kokoro/", "https://huggingface.co/facebook/wav2vec2-base-960h/resolve/main/config.json",      # tts_gemini._ctc_load: when each word stands
             "https://huggingface.co/hexgrad/Kokoro-82M/resolve/main/config.json", "https://fonts.googleapis.com/css2?family=Inter")      # the last: the letters of his dashboard (mission_control/worker.js; its files on https://fonts.gstatic.com)


class Blind(RuntimeError):
    """The answer says nothing about the tool: the look is blind."""

class Refused(RuntimeError):
    def __init__(self, code): super().__init__(f"answered {code}"); self.response = type("Answer", (), {"status_code": code})()

def _look(fn):
    @functools.wraps(fn)
    def run(*a, **k):
        try: return fn(*a, **k)
        except (Blind, Refused) as e: return "blind", f"{e}"
    return run

def _live():
    from whatifs.core import FAKE
    if FAKE: raise RuntimeError("fake mode: no live look")
    import requests
    return requests

def _ask(url, params=None, headers=None):
    r = _live().get(url, params=params, headers=headers or {}, timeout=30)
    try: return r.status_code, r.json()
    except ValueError: return r.status_code, r.text

def _head(url): return _live().head(url, allow_redirects=True, timeout=30).status_code

def _sign(drive=False):
    """The Google sign-in's header; offline none is asked for."""
    from whatifs import core as C
    return {} if C.FAKE else C.gdrive_headers() if drive else C.gheaders()

def _good(code, what):
    """True = 200, False = the provider says it is gone; anything else says nothing."""
    if code == 200: return True
    if code in GONE: return False
    raise Blind(f"{what} answered {code}")

def _listed(ids, ask, extra=()):
    """{model id: its entry on fal's listing, None = fal does not know it} (scout.fal_listed through this look's own `ask`)."""
    from whatifs import scout as SC
    def get(url, params=None, headers=None):
        code, j = ask(url, params, headers)
        if code != 200: raise Refused(code)
        return j
    try: return SC.fal_listed(list(ids), extra, get)
    except Refused as e: raise Blind(f"fal's list {e}")
    except (KeyError, TypeError, AttributeError): raise Blind("fal's list came back in another shape")

def _alive(m): return bool(m) and str((m.get("metadata") or {}).get("status") or "active") == "active"


# ------------------------------------------------------------------ the ready-made steps the workflows name
def actions(root=None):
    """{(owner/name, version)} of every ready-made step (`uses:`) of the workflows."""
    out = set()
    for dp, _, fs in os.walk(os.path.join(root or ROOT, ".github")):
        for f in fs:
            if f.endswith((".yml", ".yaml")):
                with open(os.path.join(dp, f), encoding="utf-8") as fh: out.update(re.findall(r"uses:\s*([\w.-]+/[\w.-]+)@(\S+)", fh.read()))
    return out


# ------------------------------------------------------------------ E1, E2, M1, M2: what a Short is made with
def george(ask=None):
    """(state, note) of the Shorts' voice on fal's listing: there | gone (the version in use, and no newer one) | newer (gone, but a newer one is listed) |
    left (the version stands without the voice of cell SHORT_VOICE_D, and nobody follows it) | leaving (its last day is known) | unread. A LASTING voice is
    asked by its id and stands on no list (the join of 23 Dec 2026): only its model can be gone here; the seller's own refusal is told by eleven.voice_card."""
    from whatifs import eleven as EL, looks as LK, scout as SC
    ask = ask or _ask; kind, name = LK.voice_pick(); eng, line = LK.VOICE_KINDS.get(kind) or ("", None)
    if eng != "eleven": return "there", "the Shorts do not speak with ElevenLabs"
    mid = EL.model_id(line)
    try: m = _listed([mid], ask, [("expand", "openapi-3.0")])[mid]
    except Blind as e: return "unread", f"{e}"
    if not _alive(m):
        code, j = ask(f"{SC.FAL}/models", [("q", "elevenlabs"), ("limit", "50")], SC.fal_key()); tail = "-turbo" if line == "turbo" else ""
        new = [x["endpoint_id"] for x in (j.get("models") or [] if code == 200 and isinstance(j, dict) else []) if _alive(x) and re.fullmatch(r"elevenlabs/tts/eleven-v[\d.]+" + tail, str(x.get("endpoint_id"))) and x["endpoint_id"] != mid]
        if new: return "newer", f"{mid} is gone; {new[0]} is listed"
        return "gone", f"fal, its seller, no longer offers it ({mid})"
    if m.get("retires_at"): return "leaving", f"fal stops {mid} on {str(m['retires_at'])[:10]}" + (f"; its successor there: {m['replacement']}" if m.get("replacement") else "")
    name = EL.voice_name(name)
    if name in EL.LASTING: return "there", f"{mid} is on fal's list; {name} is asked there by its own id"
    p = next((v.get("properties", {}).get("voice") for k, v in (((m.get("openapi") or {}).get("components") or {}).get("schemas") or {}).items() if k.endswith("Input")), None)
    names = [str(x) for x in ((p or {}).get("examples") or []) + ((p or {}).get("enum") or [])]
    if not names: return "unread", f"{mid} is on fal's list, but its voices could not be read"
    if name not in names and not re.search(rf"\b{re.escape(name)}\b", str(p.get("description") or "")):
        nxt = EL.stand_in([name], True)                                               # his ear, item 1057: a voice the seller refuses gives its place to the next of the three
        return ("there", f"{name} is no longer among the voices of {mid}: refused there, {nxt} speaks") if nxt else ("left", f"{name} is no longer among the voices of {mid}")
    return "there", f"{name} is on {mid}"

def _lost_words(note):
    from whatifs import looks as LK
    return f"{note}. " + TO_DO.format(what=f"find the voice {LK.voice_pick()[1]} again") + " Until then the Shorts wait; no other voice is taken."

@_look
def probe_george(ask=None):
    """Book row E1 (daily, free): the voice of the Shorts. A version that is gone while a newer one is listed is no alarm: the next Short tests that one by
    itself (eleven.prove_new)."""
    state, note = george(ask)
    if state == "unread": raise Blind(note)
    if state in ("gone", "left"): return "changed", _lost_words(note)
    if state == "leaving": return "changed", f"{note}. " + TO_DO.format(what="move the voice to the version that follows it") + " Until that day nothing changes."
    return "ok", note + ("; the next Short tests it with one line" if state == "newer" else "")

def looks_live():
    from whatifs.core import FAKE
    return not FAKE

def tell(row_id, note):
    """The watch book's own card of a row, now (one a week, whoever finds it: the daily look or the start of a Short)."""
    from whatifs import drift as DR
    return DR.alarm(next(r for r in DR.BOOK if r["id"] == row_id), "changed", note)

def voice_lost(tested=None):
    """'' or why no Short may be started: its voice is off fal's list, so its script would be paid for nothing (free; asked by the tick and again by the Short).
    tested = what eleven.prove_new said a moment ago (None: not asked): a newer version that did not pass speaks no Short. Never raises."""
    if not looks_live(): return ""
    try:
        from whatifs import eleven as EL
        state, note = george()
        if state == "newer":
            bad = next((str(v.get("why")) for v in EL._proven().values() if not v.get("ok")), "")
            if (tested is None and not bad) or tested == "passed": return ""
            note += f", but it did not pass its test line ({bad or tested or 'not tested'})"
        elif state not in ("gone", "left"): return ""
        tell("E1", _lost_words(note)); return "the voice of your Shorts: " + note
    except Exception as e: log(f"the Shorts' voice was not looked up: {e.__class__.__name__}", "WARN"); return ""

def short_waits(now=None):
    """(word, why) when a tool a form-D Short lives on is out, ("", "") = start. Asked by the tick before a machine is started and by shorts2.run before anything is paid."""
    from whatifs import steward as STW
    ok, why = STW.fal_ready(now)
    if not ok: return "fal_money", why
    why = voice_lost()
    return ("voice_gone", why) if why else ("", "")

@_look
def probe_sounds(ask=None):
    """Book row E2 (weekly, free): the bought music, the effects and the clips' own sound. A lost one costs no film: the code makes that sound."""
    from whatifs import clipsound as CS, eleven as EL
    ids = [i for i in dict.fromkeys((EL.SFX, EL.MUSIC, CS.model())) if i]; got = _listed(ids, ask or _ask); bad = [i for i in ids if not _alive(got[i])]
    if bad: return "changed", f"{', '.join(bad)}: no longer sold on fal. That sound is made by code from now on; no Short waits. " + TO_DO.format(what="put its successor in")
    return "ok", f"{len(ids)} sound models are on fal's list"

@_look
def probe_makers(ask=None):
    """Book row M1 (weekly, free): EVERY picture and clip maker of the sellers' table (samplekinds.KINDS), the stand-ins too. One its seller no longer has is
    marked (makers.gone: the next maker takes over; he is told only when a Short used it). "changed" = a job is left without a stand-in, said before it is needed."""
    from whatifs import makers as MK, samplekinds as SK
    ask = ask or _ask; kinds = {k: v for k, v in SK.KINDS.items() if v["ext"] in ("png", "mp4")}
    fal = [v["model"] for v in kinds.values() if v["provider"] == "fal"]; got = _listed(dict.fromkeys(fal), ask); dead = []
    for k, v in kinds.items():
        lives = _alive(got[v["model"]]) if v["provider"] == "fal" else _good(ask(f"{SK.GEM_MODELS}/{v['model']}", None, {"x-goog-api-key": env("GEMINI_KEY")})[0], "Google's list")
        if not lives: dead.append(v["model"]); MK.gone(k, "its seller does not list it any more")
    bare = [MK.JOBS[j] for j, k in MK.used() if MK.next_kind(j, k) is None]
    note = f"{len(set(dead))} of {len({v['model'] for v in kinds.values()})} makers are gone" + (": " + ", ".join(dict.fromkeys(dead)) if dead else "")
    if bare: return "changed", f"{' and '.join(bare)} of your Shorts have no second maker left ({note}). " + TO_DO.format(what="add one") + " The one in use still works."
    return "ok", note

DEAD_KEY = "fal, where your voice, pictures and clips are bought, no longer takes the pipeline's key. " + TO_DO.format(what="make a new one with you on fal.ai and to put it into GitHub as FAL_KEY")

def fal_left(ask=None):
    """(state, USD): money (fal's own balance) | hidden (the key may not see it) | dead (fal takes the key nowhere) | unread. The reply also names the
    account: never its username, only the balance and its currency are read."""
    from whatifs import eleven as EL, scout as SC
    ask = ask or _ask; code, j = ask(FAL_BILL, [("expand", "credits")], SC.fal_key())
    if code in (401, 403):                                                           # the key lacks this one right, or it is dead: the price list takes every living key
        alive, _ = ask(f"{SC.FAL}/models/pricing", [("endpoint_id", EL.model_id("v4"))], SC.fal_key())
        return ("dead" if alive in (401, 403) else "hidden" if alive == 200 else "unread"), 0.0
    c = j.get("credits") if code == 200 and isinstance(j, dict) else None
    ok = isinstance(c, dict) and not isinstance(c.get("current_balance"), bool) and isinstance(c.get("current_balance"), (int, float)) and c.get("currency") == "USD"
    return ("money", float(c["current_balance"])) if ok else ("unread", 0.0)

@_look
def probe_fal_money(ask=None):
    """Book row M2 (daily, free): fal's own balance sets our count straight (cell FAL_FUNDED_USD, as his "I have recharged" does) - so a recharge he told nobody
    never keeps a Short waiting, and an empty account is ONE recharge card before a Short runs into it. A key without the right to see it: our own count stands."""
    from whatifs import governor as G, steward as STW
    from whatifs.core import lifetime_spend_usd
    state, left = fal_left(ask)
    if state == "dead": return "changed", DEAD_KEY
    if state == "hidden": return "ok", "fal does not show its balance to our key: our own count stands"
    if state == "unread": raise Blind("fal's balance could not be read")
    ours = G._balance("fal")
    if ours is None or abs(ours - left) > 0.05: set_setting("FAL_FUNDED_USD", f"{lifetime_spend_usd('fal') + left:.2f}"); log(f"fal shows USD {left:.2f}, our count said {'nothing' if ours is None else f'USD {ours:.2f}'}: the count follows fal")
    if left <= 0.4: STW.tell_account("fal", f"exhausted balance: fal shows USD {left:.2f}")
    elif left > 1: STW.account_ok("fal")
    return "ok", f"fal shows USD {left:.2f}"


# ------------------------------------------------------------------ V7, V11, V12, V13, O1, D1: what publishes, tells and learns
@_look
def probe_yt_numbers(ask=None):
    """Book row V7 (weekly, free): the learner's own question to YouTube Analytics (brain.SHORT_METRICS) is still answered with every number it names, and
    the report type of the impressions (reach.REPORT) still exists without a last day."""
    import datetime as dt
    from whatifs import brain as BR, reach as RE
    ask = ask or _ask; h = _sign(); day = now_utc().date()
    code, j = ask("https://youtubeanalytics.googleapis.com/v2/reports", {"ids": "channel==MINE", "startDate": str(day - dt.timedelta(days=10)), "endDate": str(day - dt.timedelta(days=3)), "dimensions": "day", "metrics": BR.SHORT_METRICS}, h)
    say = str(((j.get("error") or {}) if isinstance(j, dict) else {}).get("message") or "")[:140]
    if code == 400 and "nknown identifier" in say: return "changed", f"YouTube no longer knows a number the learner asks for: {say}"
    if not _good(code, "YouTube Analytics"): return "changed", f"YouTube Analytics v2 is gone ({code})"
    heads = {str(c.get("name")) for c in (j.get("columnHeaders") or [])} if isinstance(j, dict) else set(); miss = [m for m in BR.SHORT_METRICS.split(",") if m not in heads]
    if miss: return "changed", f"YouTube's answer no longer holds {', '.join(miss)}"
    code, j = ask(f"{RE.YR}/reportTypes", {"pageSize": 100}, h)
    if not _good(code, "YouTube Reporting"): return "changed", f"YouTube Reporting v1 is gone ({code})"
    if not isinstance(j, dict) or not isinstance(j.get("reportTypes"), list): raise Blind("YouTube Reporting came back in another shape")
    r = next((x for x in j["reportTypes"] if x.get("id") == RE.REPORT), None)
    if not r or r.get("deprecateTime"): return "changed", f"the report {RE.REPORT} (impressions) " + (f"ends on {r['deprecateTime'][:10]}" if r else "is gone")
    return "ok", "the learner's question and the impressions report are answered"

@_look
def probe_drive(ask=None):
    """Book row V11 (weekly, free): Drive v3 answers our own key, and the address Instagram and Facebook fetch a finished file from still stands (asked for a
    file that does not exist: 404 is its healthy answer)."""
    ask = ask or _ask; code, j = ask("https://www.googleapis.com/drive/v3/about", {"fields": "storageQuota"}, _sign(True))
    if not _good(code, "Google Drive"): return "changed", f"Google Drive v3 is gone ({code}): a finished film can no longer wait there"
    if not isinstance(j, dict) or "storageQuota" not in j: raise Blind("Drive came back in another shape")
    code, _ = ask("https://drive.usercontent.google.com/download", {"id": "0", "export": "download", "confirm": "t"}, None)
    if code == 410: return "changed", "the public address of a Drive file is gone (410): Instagram and Facebook can no longer fetch a film from it"
    if code >= 500 or code == 429: raise Blind(f"Drive's download address answered {code}")
    return "ok", "Drive v3 and its download address answer"

@_look
def probe_gmail(ask=None):
    """Book row V12 (weekly, free, no key): Google's own description of Gmail v1 still holds the one call we make (send a message)."""
    code, j = (ask or _ask)("https://gmail.googleapis.com/$discovery/rest", {"version": "v1"}, None)
    if not _good(code, "Gmail"): return "changed", f"Gmail v1 is gone ({code}): no e-mail reaches you; WhatsApp and the dashboard still do"
    try: m = j["resources"]["users"]["resources"]["messages"]["methods"]
    except (KeyError, TypeError): raise Blind("Gmail's description came back in another shape")
    if (m.get("send") or {}).get("path") != "gmail/v1/users/{userId}/messages/send" or m["send"].get("deprecated"): return "changed", "Gmail v1 no longer sends as we ask it to: no e-mail may reach you; WhatsApp and the dashboard still do"
    return "ok", "Gmail v1 sends as before"

BEHIND = 2      # a ready-made step this many versions behind its newest is said, once in half a year

@_look
def probe_github(ask=None):
    """Book row V13 (weekly, free): the version of GitHub's API we ask for is still served, and every ready-made step of the workflows (read from the files
    themselves) still exists at our version. One that is BEHIND versions old is told once in half a year, never as an alarm."""
    from whatifs import builds as BLD, notify as NT
    ask = ask or _ask; h = {k: v for k, v in BLD._h().items() if k != "Authorization" or v.split(" ", 1)[-1].strip()}; ours = h["X-GitHub-Api-Version"]
    code, j = ask(f"{BLD.API}/versions", None, h)
    if not _good(code, "GitHub") or not isinstance(j, list): raise Blind(f"GitHub's list of versions could not be read ({code})")
    if ours not in j: return "changed", f"GitHub no longer serves version {ours} of its API (served: {', '.join(map(str, j[-3:]))}): no run can be started once it is off"
    gone, old = [], []
    for who, ref in sorted(actions()):
        code, refs = ask(f"{BLD.API}/repos/{who}/git/matching-refs/tags/v", None, h)
        tags = {str(r.get("ref") or "").rsplit("/", 1)[-1] for r in refs} if _good(code, who) and isinstance(refs, list) else set()
        if ref not in tags: gone.append(f"{who}@{ref}"); continue
        mine = re.match(r"v(\d+)", ref); top = max((int(t[1:]) for t in tags if re.fullmatch(r"v\d+", t)), default=0)
        if mine and top - int(mine[1]) >= BEHIND: old.append(f"{who} (in use v{mine[1]}, newest v{top})")
    if gone: return "changed", f"{', '.join(gone)}: this ready-made step is gone from GitHub, every run that uses it stops. " + TO_DO.format(what="put its successor into the workflows")
    if old:
        now = now_utc(); key = f"tools|action|{now:%Y}-{1 if now.month < 7 else 2}"
        if not any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")):
            NT.send("api_drift", f"GitHub's ready-made steps the runs are built from are getting old: {', '.join(old)}. " + TO_DO.format(what="raise them in the workflows") + " They still work today.",
                    [("OK", "OK")], tier="week", default="nothing changes: they work until GitHub stops them", expires_h=24 * 7, dedupe_key=key)
    return "ok", f"version {ours} is served, {len(actions())} ready-made steps are there" + (f", {len(old)} old" if old else "")

@_look
def probe_trends(ask=None):
    """Book row O1 (weekly, free): the Google Trends feed still holds trends with their traffic, as research.collect_trends and the trend scout read it."""
    code, t = (ask or _ask)("https://trends.google.com/trending/rss", {"geo": "US"}, None)
    if not _good(code, "Google Trends"): return "changed", f"the Google Trends feed is gone ({code}): topics come from YouTube alone"
    n = min(len(re.findall(r"<title>[^<]+</title>", str(t))), str(t).count("approx_traffic>") // 2)
    return ("ok", f"{n} trends read") if n >= 3 else ("changed", "the Google Trends feed changed its form: no trend can be read from it; topics come from YouTube alone")

@_look
def probe_downloads(head=None):
    """Book row D1 (weekly, free): the addresses a job fetches its fonts, packages and the word-timing model from. The runs keep copies (GitHub's cache),
    so a lost address is known before the copy is."""
    codes = {u: (head or _head)(u) for u in DOWNLOADS}; gone = [u for u, c in codes.items() if c in GONE]; busy = [u for u, c in codes.items() if c >= 400 and c not in GONE + (405,)]
    def short(us): return ", ".join(u.split("//", 1)[1] for u in us)
    if gone: return "changed", f"{short(gone)}: gone. The runs work from their kept copy until GitHub drops it. " + TO_DO.format(what="mend that address in the workflows")
    if len(busy) == len(codes): raise Blind("no download address answered")
    return "ok", f"{len(codes) - len(busy)} of {len(codes)} download addresses answer" + (f"; not today: {short(busy)}" if busy else "")


# ------------------------------------------------------------------ O3: what a dollar and a WhatsApp message cost
CARD_PCT, GST = 1.0413, 1.18      # core.DEFAULTS["USD_INR"]: the card's own share and India's tax on a foreign online service (18 Dec 2026)
RATES = (("https://api.frankfurter.dev/v1/latest", {"base": "USD", "symbols": "INR"}), ("https://open.er-api.com/v6/latest/USD", None))      # two free public lists, no key: the European Central Bank's day rate; the open list of exchangerate-api.com

def _price_up(cell, to, why, key):
    """A dearer price is counted from today: the cell, and one line to him. A cheaper one never lowers a count by itself."""
    from whatifs import notify as NT
    was = S(cell, float); set_setting(cell, f"{to:g}"); log(f"{cell}: {was:g} -> {to:g} ({why})", "WARN")
    NT.send("scout_price", f"{why} The month's plan counts with it from today; your money limit stays as it is, so it may buy a little less. Nothing for you to do.", [("OK", "OK")], tier="week",
            default="the plan counts with the new price", expires_h=24 * 6, dedupe_key=key)

def _wa_price(ask):
    """What Meta charged this account a message in the last 30 days (its own pricing_analytics; page read 22 Dec 2026) against the typed ceilings."""
    if not (env("WA_TOKEN") and env("WA_WABA_ID")): return "WhatsApp's price: no key here"
    t = int(now_utc().timestamp()); code, j = ask(f"https://graph.facebook.com/{S('WA_GRAPH_VERSION')}/{env('WA_WABA_ID')}", {"fields": f"currency,pricing_analytics.start({t - 30 * 86400}).end({t}).granularity(MONTHLY).dimensions(PRICING_CATEGORY)"},
                                                  {"Authorization": f"Bearer {env('WA_TOKEN')}"})
    try:
        pts = [p for d in (j.get("pricing_analytics") or {}).get("data") or [] for p in d.get("data_points") or []]; fx = {"INR": GST, "USD": S("USD_INR", float)}[j["currency"]]      # both with the tax, as the cells count
        assert code == 200
        for cat, cell in (("UTILITY", "PRICE_WA_UTILITY_INR"), ("SERVICE", "PRICE_WA_SERVICE_INR")):
            n, c = (sum(float(p.get(f) or 0) for p in pts if p.get("pricing_category") == cat) for f in ("volume", "cost"))
            each = math.ceil(100 * c * fx / n - 1e-6) / 100 if n else 0.0
            if each > S(cell, float) * 1.25: _price_up(cell, each, f"A WhatsApp message to you now costs Rs {each:.2f}.", f"rate|{cell}|{each}")
        return "WhatsApp's price is read"
    except Exception: return f"WhatsApp's price could not be read ({code})"

@_look
def probe_rate(ask=None):
    """Book row O3 (weekly, free): rupees a dollar from two public lists. Dearer than cell USD_INR carries (with the card's share and the tax) and both agree =
    the cell is raised that day and he is told once. Never lowered; one list alone, or two that differ, moves nothing."""
    ask = ask or _ask; seen = []
    for url, p in RATES:
        code, j = ask(url, p, None)
        try: v = float(j["rates"]["INR"]) if code == 200 else 0.0
        except (KeyError, TypeError, ValueError): v = 0.0
        if 40 < v < 400: seen.append(v)
    if not seen: raise Blind("no list of exchange rates could be read")
    need = math.ceil(max(seen) * CARD_PCT * GST * 10) / 10; now = S("USD_INR", float)
    if need > now:
        if len(seen) < 2 or max(seen) / min(seen) > 1.03: raise Blind(f"a dearer dollar (Rs {max(seen):g}) is not confirmed by a second list")
        _price_up("USD_INR", need, f"A dollar now costs Rs {max(seen):.1f}, with the card and the tax about Rs {need:g} (counted before: Rs {now:g}).", f"rate|USD_INR|{need:g}")
    return "ok", f"a dollar costs Rs {max(seen):.2f}, counted at Rs {S('USD_INR', float):g}; {_wa_price(ask)}"
