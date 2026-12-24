"""STAGE 1 D4: the ONE door a form-D Short buys a picture or a clip through - the sample-maker's kinds, the money door first, the Cost_Log row by its state. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, os, threading
from whatifs.core import FAKE, cost, scrub
from whatifs import samplekinds as SK

# The seconds a clip kind is asked for (samplekinds.BODY sends them; tests/test_s1d_sellers.py holds the two together): a clip's Cost_Log units.
SECONDS = {"clip_heygen_768_5s": 5, "clip_h3max_768_3s": 3, "clip_h3turbo_768_3s": 3, "clip_h3turbo_768_2s": 1.5, "clip_omni_720_3s": 3}
ITEMS = {"png": "image", "mp4": "hero_clip"}      # the Cost_Log items costguard.reconcile reads as a Short's pictures and clips
FAKE_SIZE = (720, 1280)                           # the offline stand-in of a picture: upright, the size the plain kind is asked for


class NoMaker(RuntimeError):
    """Google ended the picture model and no other one has passed our two test scenes (newpicture): nothing is billed, the film waits."""


class Unsettled(RuntimeError):
    """The seller took the request and may bill it, but gave no file: its row is written at the kind's bound and the Short fails."""


def item(kind):
    """The Cost_Log item a kind is booked under (a picture: image; a clip: hero_clip, in seconds; a voice or music: its seller's own item)."""
    k = SK.KINDS[kind]
    return ITEMS.get(k["ext"]) or ("eleven_sound" if kind == "music_1min" else "gemini_tts" if k["provider"] == "google" else "eleven_tts")

def units(kind): return SECONDS.get(kind, 1)

def _today(kind, model=None):
    """What the seller asks today against the day our price was typed (scout.moved: fal's own list, read once a day; a picture model of Google's: the price on its page when it was taken)."""
    from whatifs import newpicture as NP, scout as SC
    if kind == "pic_google": return NP.rate(model)
    return SC.moved(SK.KINDS[kind]["model"]) if SK.KINDS[kind]["provider"] == "fal" else 1.0

def usd(kind, model=None):
    """USD one piece of the kind is counted at before it is bought: its bound, at today's price."""
    return float(SK.KINDS[kind]["bound"]) * _today(kind, model)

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

_BOOKED = threading.local()      # .inr: what the last buy of this thread put on the books
def booked_inr(): return getattr(_BOOKED, "inr", None)

def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None, stay=False):
    """ONE buy of a sample-maker kind (samplekinds.KINDS) for the Short `ep`: the file is written to `path`, which is returned. Order: the money
    door (a shut door raises, nothing is sent), then samplekinds.call (it never books), then the Cost_Log row by its state - paid: what it cost;
    unsettled (it may be billed, no file came): the kind's bound, marked unsettled, and Unsettled is raised; failed (nothing billed): no row, and
    it raises. model = the picture model the film began with (None = the one in use), stay = this one or none (newpicture's test scenes). start and each of refs = a picture file (or its (bytes, mime)). Offline (WI_FAKE): a stand-in, the row at Rs 0, no call."""
    if kind not in SK.KINDS: raise ValueError(f"{kind!r} is not a kind of the sellers' table")
    k = SK.KINDS[kind]; _BOOKED.inr = None
    if FAKE:
        _stand_in(kind, text, path, start, seed); cost(item(kind), k["provider"], units(kind), 0.0, ep, model=k["model"]); return path
    ok, why = door(kind)
    if not ok: raise RuntimeError(why)
    from whatifs import governor as G, newpicture as NP, outbook as OB
    google = kind == "pic_google"; mid = (model or NP.maker()) if google else k["model"]
    def ask():
        with G.holding_usd(usd(kind, mid), item(kind), k["provider"], ep): return SK.call(kind, text, http=OB.Numbered(), start=_pair(start) if start is not None else None, refs=[_pair(x) for x in refs], voice=voice, seed=_seed(seed), **({"model": mid} if mid != k["model"] else {}))
    r = ask()
    if google and not stay and r["state"] == "failed" and str(r.get("why")).endswith("(404)"):      # row 17c: Google no longer serves it, nothing was billed: asked once more, of the maker that has passed
        mid = NP.successor(mid)
        if not mid: raise NoMaker("Google ended the maker of our pictures and no other one has passed yet - nothing billed")
        r = ask()
    if r["state"] == "failed": raise RuntimeError(f"{kind}: {scrub(r.get('why') or 'the seller refused')[:200]} - nothing billed")
    if r["state"] != "paid" or not r.get("data"):
        _BOOKED.inr = cost(item(kind), k["provider"], units(kind), usd(kind, mid), ep, model=r.get("model") or k["model"], basis="unsettled")
        raise Unsettled(f"{kind}: {scrub(r.get('why') or 'the answer holds no file')[:200]} - booked at its bound, USD {usd(kind, mid):g}")
    _BOOKED.inr = cost(item(kind), k["provider"], units(kind), float(r["usd"]) * _today(kind, mid), ep, model=r.get("model") or k["model"])      # booked before the file is written, as media's own calls
    with open(path, "wb") as f: f.write(r["data"])
    if google: NP.alive(mid)
    return path
