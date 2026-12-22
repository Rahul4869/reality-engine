"""STAGE 1 D4: the ONE door a form-D Short buys a picture or a clip through - the sample-maker's kinds, the money door first, the Cost_Log row by its state. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, os, re, time
from whatifs.core import FAKE, cost, scrub
from whatifs import samplekinds as SK

# The seconds a clip kind is asked for (samplekinds.BODY sends them; tests/test_s1d_sellers.py holds the two together): a clip's Cost_Log units.
SECONDS = {"clip_heygen_768_5s": 5, "clip_h3max_768_3s": 3, "clip_h3turbo_768_3s": 3, "clip_h3turbo_768_2s": 1.5, "clip_omni_720_3s": 3}
ITEMS = {"png": "image", "mp4": "hero_clip"}      # the Cost_Log items costguard.reconcile reads as a Short's pictures and clips
FAKE_SIZE = (720, 1280)                           # the offline stand-in of a picture: upright, the size the plain kind is asked for


class Unsettled(RuntimeError):
    """The seller took the request and may bill it, but gave no file: its row is written at the kind's bound and the Short fails."""


class Gone(RuntimeError):
    """FOREVER 2: the seller no longer has the model (404, 410 or its own words); nothing was billed. whatifs/makers.py takes the next fitting maker."""


class Busy(RuntimeError):
    """TOOLS 3: the seller refuses every order for now (429) or cannot be reached - asked again over BUSY_WAITS; nothing was billed. The Short keeps its script and waits."""

BUSY_WAITS = (30, 90, 180)                        # seconds before a refused order is sent again: a refusal (429, no connection) bills nothing, so the piece is still paid once
def _sleep(s): time.sleep(s)

def _ask(kind, **a):
    """samplekinds.call, sent again while the seller is only busy and the job has time; busy to the end: Busy."""
    from whatifs import shorts2 as SH
    for w in BUSY_WAITS + (None,):
        r = SK.call(kind, **a)
        if r["state"] != "failed" or not re.search(r"(\(429\)|no connection)$", str(r.get("why") or "")): return r
        left = SH.time_left_min()
        if w is None or (left is not None and left * 60 < w + SH.MAKE_MIN * 60): raise Busy(f"{kind}: {scrub(r['why'])[:160]} - nothing billed")
        _sleep(w)

def item(kind):
    """The Cost_Log item a kind is booked under (a picture: image; a clip: hero_clip, in seconds; a voice or music: its seller's own item)."""
    k = SK.KINDS[kind]
    return ITEMS.get(k["ext"]) or ("eleven_sound" if kind == "music_1min" else "gemini_tts" if k["provider"] == "google" else "eleven_tts")

def units(kind): return SECONDS.get(kind, 1)

def door(kind):
    """(ok, why) BEFORE the seller is asked - the door media's own calls ask: fal's (the month's cap, fal's balance) for a kind fal sells, the
    month's cap for a kind Google sells."""
    from whatifs import governor as G
    if SK.KINDS[kind]["provider"] == "fal": return (True, "") if G.fal_allowed() else (False, "fal credit exhausted")
    return (False, "monthly budget cap reached; no new paid model calls will be started") if G.monthly_cap_reached() or G.makers_shut() else (True, "")

def _pair(p):
    """A picture file as the seller takes it: (bytes, 'image/png' or 'image/jpeg'); any other picture is sent as a PNG."""
    if isinstance(p, tuple): return p
    with open(p, "rb") as f: raw = f.read()
    if raw[:8] == b"\x89PNG\r\n\x1a\n": return raw, "image/png"
    if raw[:3] == b"\xff\xd8\xff": return raw, "image/jpeg"
    return SK._png(raw), "image/png"

def _seed(seed):
    """The seed as the seller takes it (a whole number 0 to 4294967295): a text seed (the Short's id and its shot) is hashed to one."""
    if seed is None or (isinstance(seed, int) and not isinstance(seed, bool)): return seed
    return int(hashlib.md5(str(seed).encode()).hexdigest()[:8], 16)

def _stand_in(kind, text, path, start, seed):
    """Offline: the picture or the clip a kind would give, drawn by code (media's own stand-ins) - no seller is asked."""
    from whatifs import media as MD
    w, h = FAKE_SIZE; sd = seed if seed is not None else text
    if SK.KINDS[kind]["ext"] == "png":
        MD.fake_image(path, w, h, sd, text, fine=True); MD._fake_apart(path, w, h, sd, text, True); return path
    if SK.KINDS[kind]["ext"] != "mp4": raise ValueError(f"{kind} has no offline stand-in: a form-D Short's voice is spoken by the voice job")
    first = MD._fake_start(start if isinstance(start, str) else MD.fake_image(path + ".src.jpg", w, h, sd), w, h, path + ".start.jpg")
    try: return MD._fake_push(path, w, h, first, SECONDS[kind])
    finally:
        for p in (first, path + ".src.jpg"):
            if os.path.exists(p): os.remove(p)

def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None):
    """ONE buy of a sample-maker kind (samplekinds.KINDS) for the Short `ep`: the file is written to `path`, which is returned. Order: the money
    door (a shut door raises, nothing is sent), then samplekinds.call (it never books), then the Cost_Log row by its state - paid: what it cost;
    unsettled (it may be billed, no file came): the kind's bound, marked unsettled, and Unsettled is raised; failed (nothing billed): no row, and
    it raises. start and each of refs = a picture file (or its (bytes, mime)). Offline (WI_FAKE): a stand-in, the row at Rs 0, no call."""
    if kind not in SK.KINDS: raise ValueError(f"{kind!r} is not a kind of the sellers' table")
    if FAKE:
        k = SK.KINDS[kind]; _stand_in(kind, text, path, start, seed); cost(item(kind), k["provider"], units(kind), 0.0, ep, model=k["model"]); return path
    return paid(kind, text, ep, path, start, refs, voice, seed)

def paid(kind, text, ep, path, start=None, refs=(), voice=None, seed=None):
    """buy's paid half: the door, the one call, its row, the file. steward.fal_ready asks it by itself: the tick's machine draws no stand-in (no ffmpeg there)."""
    k = SK.KINDS[kind]; ok, why = door(kind)
    if not ok: raise RuntimeError(why)
    r = _ask(kind, text=text, start=_pair(start) if start is not None else None, refs=[_pair(x) for x in refs], voice=voice, seed=_seed(seed))
    if k["provider"] == "fal" and r["state"] in ("failed", "paid"):      # TOOLS 3: fal's money at zero is one card and stops the next Short before its script; a paid answer ends that
        from whatifs import steward as STW
        STW.tell_account("fal", r.get("why")) if r["state"] == "failed" else STW.account_ok("fal")
    if r["state"] == "failed": raise (Gone if SK.GONE in str(r.get("why")) else RuntimeError)(f"{kind}: {scrub(r.get('why') or 'the seller refused')[:200]} - nothing billed")
    from whatifs import makers as MK
    up = max(1.0, MK.times(kind))                      # FOREVER 6: the seller's list is dearer than the typed price - the books count what is paid
    if r["state"] != "paid" or not r.get("data"):
        cost(item(kind), k["provider"], units(kind), k["bound"] * up, ep, model=r.get("model") or k["model"], basis="unsettled")
        raise Unsettled(f"{kind}: {scrub(r.get('why') or 'the answer holds no file')[:200]} - booked at its bound, USD {k['bound']:g}")
    cost(item(kind), k["provider"], units(kind), float(r["usd"]) * (up if kind in SK.FIXED_USD else 1.0), ep, model=r.get("model") or k["model"])      # booked before the file is written, as media's own calls
    with open(path, "wb") as f: f.write(r["data"])
    return path
