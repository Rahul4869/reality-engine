"""STAGE 1 D4: the ONE door a form-D Short buys a picture or a clip through - the sample-maker's kinds, the money door first, the Cost_Log row by its state. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, os, re, threading, time
from whatifs.core import FAKE, cost, log, scrub, store
from whatifs import samplekinds as SK

# The seconds a clip kind is asked for (samplekinds.BODY sends them; tests/test_s1d_sellers.py holds the two together): a clip's Cost_Log units.
SECONDS = {"clip_heygen_768_5s": 5, "clip_h3max_768_3s": 3, "clip_h3turbo_768_3s": 3, "clip_h3turbo_768_2s": 1.5, "clip_omni_720_3s": 3}
ITEMS = {"png": "image", "mp4": "hero_clip"}      # the Cost_Log items costguard.reconcile reads as a Short's pictures and clips
FAKE_SIZE = (720, 1280)                           # the offline stand-in of a picture: upright, the size the plain kind is asked for


class Unsettled(RuntimeError):
    """The seller took the request and may bill it, but gave no file: its row is written at the kind's bound and the Short fails."""

class Refused(RuntimeError):
    """JOB 65 (1a): the seller made the picture, billed it and marked it refused itself (fal's has_nsfw_concepts, its page's output schema): booked at what it cost, never written, never looked at; its caller takes a refusal's road."""

class _Heard:
    """JOB 65 (1): `http` as samplekinds.call uses it, but every JSON answer is kept, so a seller's mark the table's reader leaves aside is read here. A fal
    status that says COMPLETED with an error inside (fal's queue page: a failed request is COMPLETED too, with error or error_type) is handed on as FAILED:
    the job is a failed one and its result is never fetched as a file."""
    def __init__(self, http): self.http, self.said, self.ended = http, [], ""
    def __getattr__(self, k): return getattr(self.http, k)
    def post(self, *a, **k): return self._keep(self.http.post(*a, **k), k)
    def get(self, *a, **k): return self._keep(self.http.get(*a, **k), k)
    def _keep(self, r, k):
        if k.get("stream"): return r                    # a file read in pieces: never read whole here
        try: j = r.json()
        except Exception: return r
        if not isinstance(j, dict): return r
        self.said.append(j)
        if j.get("status") == "COMPLETED" and (j.get("error") or j.get("error_type") or j.get("errors")
                or (isinstance(j.get("detail"), str) and re.search(r"\b[45]\d\d\b", j["detail"]))):
            self.ended = str(j.get("error_type") or "error")[:60]; f = dict(j, status="FAILED")
            class _Ended:
                def __getattr__(s, n): return getattr(r, n)
                def json(s): return f
            return _Ended()
        return r

def flagged(j):
    """A seller's own refusal mark on a picture answer: fal's has_nsfw_concepts (its page's output schema - a list holding true, or a plain true),
    or a content-policy field that says the picture was blocked, refused or unsafe. Only what the seller itself marked; "" never."""
    if not isinstance(j, dict): return False
    v = j.get("has_nsfw_concepts")
    if v is True or (isinstance(v, list) and True in v): return True
    for f in ("nsfw", "content_policy", "blocked", "refused", "safety"):
        x = j.get(f)
        if x is True or (isinstance(x, list) and True in x): return True
        if isinstance(x, str) and x.strip().lower() in ("true", "blocked", "block", "refused", "nsfw", "unsafe"): return True
    return False

def _marked(kind, said):
    """JOB 65 (1a, 1b): what the seller marked in its own answer that the table's reader does not read: "refused" (fal's safety flag on a picture),
    "unfinished" (Google's voice: an Interactions answer whose status is not completed - the Interactions API page names no finish reason; a
    generateContent-shaped one whose finishReason is not STOP), else ""."""
    k = SK.KINDS[kind]
    if k["provider"] == "fal" and k["ext"] == "png" and any(flagged(j) for j in said): return "refused"
    if kind == "voice_google":
        for j in said:
            if "status" in j and str(j.get("status")).lower() != "completed": return "unfinished"
            if any(isinstance(c, dict) and c.get("finishReason") not in (None, "STOP") for c in j.get("candidates") or []): return "unfinished"
    return ""


class Declined(RuntimeError):
    """The maker does not want to draw this order (its filter, "interests of third-party content providers"): asked again in the same words it says the same. It may have been billed or not (booked_inr says which)."""


def item(kind):
    """The Cost_Log item a kind is booked under (a picture: image; a clip: hero_clip, in seconds; a voice or music: its seller's own item)."""
    k = SK.KINDS[kind]
    return ITEMS.get(k["ext"]) or ("eleven_sound" if kind == "music_1min" else "gemini_tts" if k["provider"] == "google" else "eleven_tts")

def units(kind): return SECONDS.get(kind, 1)

def _today(kind):
    """What the seller asks today against the day our price was typed (scout.moved: fal's own list, read once a day; Google's price page, once a week)."""
    from whatifs import scout as SC
    return SC.moved(SK.KINDS[kind]["model"])

def usd(kind):
    """USD one piece of the kind is counted at before it is bought: its bound, at today's price."""
    return float(SK.KINDS[kind]["bound"]) * _today(kind)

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
    w, h = FAKE_SIZE[::-1] if kind in ("pic_google_wide", "pic_google_wide2k") else FAKE_SIZE; sd = seed if seed is not None else text
    if SK.KINDS[kind]["ext"] == "png" and "THE GROUND: " in text:      # loose pieces on their flat ground (storypiece)
        from whatifs import stagefilm as SF
        return SF.fake_drawing(path, w, h, text)
    if SK.KINDS[kind]["ext"] == "png":
        MD.fake_image(path, w, h, sd, text, fine=True); MD._fake_apart(path, w, h, sd, text, True); return path
    if SK.KINDS[kind]["ext"] != "mp4": raise ValueError(f"{kind} has no offline stand-in: a form-D Short's voice is spoken by the voice job")
    first = MD._fake_start(start if isinstance(start, str) else MD.fake_image(path + ".src.jpg", w, h, sd), w, h, path + ".start.jpg")
    try: return MD._fake_push(path, w, h, first, SECONDS[kind])
    finally:
        for p in (first, path + ".src.jpg"):
            if os.path.exists(p): os.remove(p)

BUSY = re.compile(r"\(429\)|answered 5\d\d$|no connection$")      # samplekinds' words for a seller that is crowded and has billed nothing ...
BUSY_S = (5, 20)                                                 # ... it is asked again after so many seconds each, inside the same held money (24 Dec 2026)
_BOOKED = threading.local()      # .inr: what the last buy of this thread put on the books
def booked_inr(): return getattr(_BOOKED, "inr", None)

def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, _half=False):
    """ONE buy of a sample-maker kind (samplekinds.KINDS) for the Short `ep`: the file is written to `path`, which is returned. Order: the money
    door (a shut door raises, nothing is sent), then samplekinds.call (it never books), then the Cost_Log row by its state - paid: what it cost;
    unsettled (it may be billed, no file came): the kind's bound, marked unsettled, and Unsettled is raised; failed (nothing billed): no row, and
    it raises. start and each of refs = a picture file (or its (bytes, mime)). Offline (WI_FAKE): a stand-in, the row at Rs 0, no call."""
    if kind not in SK.KINDS: raise ValueError(f"{kind!r} is not a kind of the sellers' table")
    k = SK.KINDS[kind]; _BOOKED.inr = None
    if FAKE:
        _stand_in(kind, text, path, start, seed); cost(item(kind), k["provider"], units(kind), 0.0, ep, model=k["model"]); return path
    ok, why = door(kind)
    if not ok: raise RuntimeError(why)
    from whatifs import governor as G, outbook as OB
    heard = []
    def ask():
        heard[:] = [_Heard(OB.Numbered())]
        return SK.call(kind, text, http=heard[0], start=_pair(start) if start is not None else None, refs=[_pair(x) for x in refs], voice=voice, seed=_seed(seed))
    def again(r, price, basis):      # a try that may be billed is BOOKED before the next one is asked, and the money door is asked again before that one
        cost(item(kind), k["provider"], units(kind), price, ep, model=r.get("model") or k["model"], basis=basis, cid=OB.mine())
        ok, why = door(kind)
        if not ok: raise RuntimeError(why)
        return ask()
    halve = False
    with G.holding_usd(usd(kind), item(kind), k["provider"], ep, says=True):      # its money is held until its charge stands in the ledger: a second worker cannot spend it in between
        r = ask()
        if kind.startswith("pic_google") and r["state"] == "failed" and str(r.get("why")).endswith("(404)") and _next_picture(r["model"]): r = ask()      # nothing was billed: asked once more, of the maker that is there
        for s in BUSY_S:
            if r["state"] != "failed" or not BUSY.search(str(r.get("why"))): break
            time.sleep(s); r = ask()
        if heard[0].ended or (k["provider"] == "fal" and r["state"] == "unsettled" and "holds no file" in str(r.get("why"))): r = again(r, usd(kind), "unsettled")      # A4: a fal queue job finished as failed (COMPLETED with an error inside) or a result with no file: never "done" - tried once more as a new job
        if kind == "voice_google" and r["state"] == "paid" and _marked(kind, heard[0].said) == "unfinished": r = again(r, float(r["usd"]) * _today(kind), "")      # A2: a Google voice answer not finished is not a whole take: one more try
        if r["state"] == "failed" and SK.declined(r.get("why")): raise Declined(f"{kind}: {scrub(r['why'])[:200]} - nothing billed")
        if r["state"] == "failed": raise RuntimeError(f"{kind}: {scrub(r.get('why') or 'the seller refused')[:200]} - nothing billed")
        if heard[0].ended: r = dict(r, state="unsettled", why=f"fal: the job said COMPLETED with an error inside ({heard[0].ended}): a failed job, its result not fetched")
        mark = _marked(kind, heard[0].said) if r["state"] == "paid" else ""
        if mark == "refused":
            _BOOKED.inr = cost(item(kind), k["provider"], units(kind), float(r["usd"]) * _today(kind), ep, model=r.get("model") or k["model"], cid=OB.mine())
            raise Refused(f"{kind}: the seller's own safety check refused the picture (a black picture, paid) - never used, ordered again as a refusal is")
        if mark == "unfinished":      # A2: still not finished after the second try: booked at its bound, then the line is asked in two halves below (or the usual road when it cannot be halved)
            _BOOKED.inr = cost(item(kind), k["provider"], units(kind), usd(kind), ep, model=r.get("model") or k["model"], basis="unsettled", cid=OB.mine()); halve = True
        elif r["state"] != "paid" or not r.get("data"):
            _BOOKED.inr = cost(item(kind), k["provider"], units(kind), usd(kind), ep, model=r.get("model") or k["model"], basis="unsettled", cid=OB.mine())
            raise (Declined if SK.declined(r.get("why")) else Unsettled)(f"{kind}: {scrub(r.get('why') or 'the answer holds no file')[:200]} - booked at its bound, USD {usd(kind):g}")
        else:
            OB.landed(r["data"])
            _BOOKED.inr = cost(item(kind), k["provider"], units(kind), float(r["usd"]) * _today(kind), ep, model=r.get("model") or k["model"], cid=OB.mine())      # booked before the file is written, as media's own calls
    if halve:
        ws = str(text or "").split()
        if len(ws) < 4 or _half: raise Unsettled(f"{kind}: Google marked its answer as not finished: no answer - booked at its bound, USD {usd(kind):g}")
        m = len(ws) // 2; pa, pb = str(path) + ".h1.wav", str(path) + ".h2.wav"
        buy(kind, " ".join(ws[:m]), ep, pa, voice=voice, seed=(f"{seed}|h1" if seed is not None else None), _half=True)
        buy(kind, " ".join(ws[m:]), ep, pb, voice=voice, seed=(f"{seed}|h2" if seed is not None else None), _half=True)
        import io as _io, wave as _wave
        with _wave.open(pa) as a, _wave.open(pb) as b: pa_, frames = a.getparams(), a.readframes(a.getnframes()) + b.readframes(b.getnframes())
        with _wave.open(str(path), "wb") as w: w.setparams(pa_); w.writeframes(frames)
        for p in (pa, pb):
            if os.path.exists(p): os.remove(p)
        return path
    for last in (False, True):      # it is paid: written once more, and never called "nothing billed" (it would be bought again)
        try:
            with open(path, "wb") as f: f.write(r["data"])
            break
        except OSError as e:
            if last: raise Unsettled(f"{kind}: paid, but its file could not be written ({scrub(e)[:120]})")
    if kind.startswith("pic_google") and r.get("model") not in (None, "", k["model"]): _new_maker(k["model"], r["model"])
    return path

def _next_picture(gone):
    """The newest finished picture model on Google's list beside `gone`, which answered 'not found' (the pick of role gem_image: no preview, no lite); None = none. The one maker of a story's pictures is a fixed name: its end must not end the films."""
    import requests
    from whatifs import drift as DR
    try: new = next((m for m in DR.gemini_roles(SK._google_list(requests) or [])["ranked"].get("gem_image") or [] if m != gone), None)
    except Exception as e: log(f"Google's list of picture models was not read ({type(e).__name__})", "WARN"); new = None
    if new: SK.NEXT[SK.KINDS["pic_google"]["model"]] = new
    return new

def _new_maker(old, new):
    """Row 17c (24 Dec 2026): Google ended the picture maker and its newest one draws now: he is told once, for ever."""
    key = f"maker|{new}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return
    log(f"Google no longer serves {old}: the pictures are drawn by {new}, booked at the kind's bound", "WARN")
    from whatifs import notify as NT
    NT.send("model_switch", f"Google ended {old}, which drew our pictures. Its newest picture model, {new}, draws them now; each picture is still checked before it is used. Its price is not known here, so each is counted at USD {usd('pic_google'):.2f}. "
            "Nothing for you to do.", default="the new one draws", dedupe_key=key)
