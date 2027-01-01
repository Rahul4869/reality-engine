"""STAGE 1 D4: the ONE door a form-D Short buys a picture or a clip through - the sample-maker's kinds, the money door first, the Cost_Log row by its state. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, hashlib, os, re, threading, time
from whatifs.core import FAKE, S, cost, flush_costs, iso, log, now_utc, parse_iso, refresh_spend, scrub, store
from whatifs.models import BatchLater
from whatifs import samplekinds as SK

# The seconds a clip kind is asked for (samplekinds.BODY sends them; tests/test_s1d_sellers.py holds the two together): a clip's Cost_Log units.
SECONDS = {"clip_heygen_768_5s": 5, "clip_h3max_768_3s": 3, "clip_h3turbo_768_3s": 3, "clip_h3turbo_768_2s": 1.5, "clip_omni_720_3s": 3, "clip_omni_wide_3s": 3, "clip_omni_wide_5s": 5, "clip_omni_tall_5s": 5, "clip_omni_wide_8s": 8, "clip_omni_tall_8s": 8,
           "clip_mischief480_wide_5s": 5, "clip_longcat480_wide_5s": 5, "clip_longcat480_tall_5s": 5,
           "clip_mischief1_wide_5s": 5, "clip_longcat_wide_5s": 5, "clip_longcat_tall_5s": 5, "clip_mischief2_wide_5s": 5, "clip_mischief2_tall_5s": 5, "clip_heygen480_wide_5s": 5, "clip_heygen480_tall_5s": 5}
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
    if k["provider"] == "fal" and k["ext"] == "png" and any(flagged(j) or any(flagged({"has_nsfw_concepts": d.get("has_nsfw_concepts")}) for d in SK.dicts(j)) for j in said): return "refused"      # nested too: a new format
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
    if kind == "music_made": return "gemini_music"      # Google's bill: its monthly credit covers it (org/finance.google_cover)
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
    w, h = FAKE_SIZE[::-1] if kind in ("pic_google_wide", "pic_google_wide2k", "pic_gpt_wide") or "_wide_" in kind else FAKE_SIZE; sd = seed if seed is not None else text
    if SK.KINDS[kind]["ext"] == "png" and "THE GROUND: " in text:      # loose pieces on their flat ground (storypiece)
        from whatifs import stagefilm as SF
        return SF.fake_drawing(path, w, h, text)
    if SK.KINDS[kind]["ext"] == "png":
        MD.fake_image(path, w, h, sd, text, fine=True); MD._fake_apart(path, w, h, sd, text, True); return path
    if kind == "music_made":
        from whatifs import musicmade
        return musicmade.stand_in(path, seed if seed is not None else path)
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

def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, _half=False, model=None):
    """ONE buy of a sample-maker kind (samplekinds.KINDS) for the Short `ep`: the file is written to `path`, which is returned. Order: the money
    door (a shut door raises, nothing is sent), then samplekinds.call (it never books), then the Cost_Log row by its state - paid: what it cost;
    unsettled (it may be billed, no file came): the kind's bound, marked unsettled, and Unsettled is raised; failed (nothing billed): no row, and
    it raises. start and each of refs = a picture file (or its (bytes, mime)). Offline (WI_FAKE): a stand-in, the row at Rs 0, no call."""
    if kind not in SK.KINDS: raise ValueError(f"{kind!r} is not a kind of the sellers' table")
    k = SK.KINDS[kind]; _BOOKED.inr = None; chosen_model = model or k["model"]
    if FAKE:
        _stand_in(kind, text, path, start, seed); cost(item(kind), k["provider"], units(kind), 0.0, ep, model=chosen_model); return path
    ok, why = door(kind)
    if not ok: raise RuntimeError(why)
    from whatifs import governor as G, outbook as OB
    heard, tries = [], []
    def ask():
        heard[:] = [_Heard(OB.Numbered())]
        return SK.call(kind, text, http=heard[0], start=_pair(start) if start is not None else None, refs=[_pair(x) for x in refs], voice=voice, seed=_seed(seed), **({"model": model} if model else {}))
    def again(r, price, basis):      # a try that may be billed is BOOKED before the next one is asked, and the money door is asked again before that one
        c = OB.mine(); tries.append(1)      # an earlier try has its own number (<order>:1); the order's own number stays for its last one, so a job that dies in that one is booked (outbook.settle)
        _BOOKED.inr = cost(item(kind), k["provider"], units(kind), price, ep, model=r.get("model") or chosen_model, basis=basis, cid=f"{c}:{len(tries)}" if c else None)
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
        if r["state"] == "failed":
            from whatifs import steward as STW
            STW.tell_account("google" if k["provider"] == "google" else "fal", r.get("why"))
            _ended(kind, r.get("model") or k["model"], r.get("why"))
        if r["state"] == "failed" and SK.declined(r.get("why")): raise Declined(f"{kind}: {scrub(r['why'])[:200]} - nothing billed")
        if r["state"] == "failed": raise RuntimeError(f"{kind}: {scrub(r.get('why') or 'the seller refused')[:200]} - nothing billed")
        if heard[0].ended: r = dict(r, state="unsettled", why=f"fal: the job said COMPLETED with an error inside ({heard[0].ended}): a failed job, its result not fetched")
        mark = _marked(kind, heard[0].said) if r["state"] == "paid" else ""
        if mark == "refused":
            _BOOKED.inr = cost(item(kind), k["provider"], units(kind), float(r["usd"]) * _today(kind), ep, model=r.get("model") or chosen_model, cid=OB.mine())
            raise Refused(f"{kind}: the seller's own safety check refused the picture (a black picture, paid) - never used, ordered again as a refusal is")
        if mark == "unfinished":      # A2: still not finished after the second try: booked at its bound, then the line is asked in two halves below (or the usual road when it cannot be halved)
            _BOOKED.inr = cost(item(kind), k["provider"], units(kind), usd(kind), ep, model=r.get("model") or chosen_model, basis="unsettled", cid=OB.mine()); halve = True
        elif r["state"] != "paid" or not r.get("data"):
            _BOOKED.inr = cost(item(kind), k["provider"], units(kind), usd(kind), ep, model=r.get("model") or chosen_model, basis="unsettled", cid=OB.mine())
            raise (Declined if SK.declined(r.get("why")) else Unsettled)(f"{kind}: {scrub(r.get('why') or 'the answer holds no file')[:200]} - booked at its bound, USD {usd(kind):g}")
        else:
            OB.landed(r["data"])
            _BOOKED.inr = cost(item(kind), k["provider"], units(kind), float(r["usd"]) * _today(kind), ep, model=r.get("model") or chosen_model, cid=OB.mine())      # booked before the file is written, as media's own calls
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
    if kind.startswith("pic_google") and r.get("model") not in (None, "", k["model"]):
        if r["model"] not in SK.NEXT.values(): log(f"{kind}: drawn by {r['model']}, a newer painter taken beside {k['model']}", "INFO", ep)      # K89D: nothing was ended, nothing to tell him
        else: _new_maker(next((gone for gone, new in SK.NEXT.items() if new == r["model"] and gone != k["model"]), k["model"]), r["model"])      # named: the one that was really ended
    return path

def _ended(kind, model, why):
    """JOB K22: a seller answered that the model is gone: one line that names it, never only a WARN line while every later film is weaker. Never raises."""
    try:
        from whatifs import filmmodels as FM, notify as NT, storypics as PICS
        if kind in PICS.StandIn.CLIPS or not FM.ended([why]): return      # the story films' clip makers have their own record and line (filmmodels.clip_ended)
        if name := FM.mover_of(kind): FM.mover_ended(name); return      # one of the makers in MOVERS: the next one on that list goes on
        what = "moves your films' biggest moments" if "omni" in kind else "draws your pictures" if kind.startswith("pic_") else "speaks or plays in your films"
        NT.send("model_dead", f"{'Google' if SK.KINDS[kind]['provider'] == 'google' else 'fal'} no longer serves {model}, which {what}: films are weaker or wait until the pipeline is given its successor. "
                "Give this card to a coding assistant.", tier="now", default="every film asks it again", dedupe_key=f"seller_gone|{model}")
    except Exception as e: log(f"the ended model {model} was not told: {scrub(e)[:120]}", "WARN")

def _next_picture(gone):
    """The newest finished picture model on Google's list beside `gone`, which answered 'not found' (the pick of role gem_image: no preview, no lite); None = none. The one maker of a story's pictures is a fixed name: its end must not end the films."""
    import requests
    from whatifs import drift as DR
    try: new = next((m for m in DR.gemini_roles(SK._google_list(requests) or [])["ranked"].get("gem_image") or [] if m != gone), None)
    except Exception as e: log(f"Google's list of picture models was not read ({type(e).__name__})", "WARN"); new = None
    if new: SK.NEXT[SK.KINDS["pic_google"]["model"]] = SK.NEXT[gone] = new      # K89C: also for an order that names `gone` itself
    return new

def _new_maker(old, new):
    """Row 17c (24 Dec 2026): Google ended the picture maker and its newest one draws now: he is told once, for ever."""
    key = f"maker|{new}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return
    log(f"Google no longer serves {old}: the pictures are drawn by {new}, booked at the kind's bound", "WARN")
    from whatifs import notify as NT
    NT.send("model_switch", f"Google ended {old}, which drew our pictures. Its newest picture model, {new}, draws them now; each picture is still checked before it is used. Its price is not known here, so each is counted at USD {usd('pic_google'):.2f}. "
            "Nothing for you to do.", default="the new one draws", dedupe_key=key)


# ------------------------------------------------------------------ half-price pictures via Gemini Batch API (cell PICTURE_HALF_PRICE_ON)
PIC_LATER = "piclater|"
PIC_LATER_SLOT_H = 30.0
PIC_LATER_MOST_H = 24.0
PIC_LATER_PAINTED_H = 26.0      # a painted film's order still out after so long is bought direct, once
PIC_UNREADABLE_H = 48.0         # a paid picture still unreadable after so long is ordered once more, direct
PIC_WAIT_MOST_H = 40.0          # a painted film's picture waits, added up on its paper, before the rest goes direct
GEM_BASE = "https://generativelanguage.googleapis.com/v1beta/"


class PictureLater(BatchLater):
    """One or more half-price picture orders are out on Gemini Batch API and will be read at a later visit."""


def _pic_id(key):
    return "p" + hashlib.sha256(str(key).encode("utf-8")).hexdigest()[:40]


def _pic_rows():
    return [r for r in store().rows("Text_Batches") if str(r.get("key") or "").startswith(PIC_LATER)]


def _pic_row(key):
    rows = [r for r in _pic_rows() if r.get("key") == key and r.get("state") != "never"]
    return rows[-1] if rows else None


def pic_known(slot):
    """Did a half-price picture order of this slot ever leave and not get marked never?"""
    return bool(slot) and _pic_row(PIC_LATER + slot) is not None


def pic_declined(slot):
    """Did the maker refuse this slot's picture? Its words are then never sent again."""
    row = _pic_row(PIC_LATER + slot) if slot else None
    return bool(row) and row.get("state") == "declined"


def _pic_declines(item, resp):
    """Does this batch answer say that the maker does not want these words or pictures (a block code or refusing words, never a mere lack of a picture)?"""
    err = (item or {}).get("error") or {}; cands = [c for c in resp.get("candidates") or [] if isinstance(c, dict)]
    codes = [(resp.get("promptFeedback") or {}).get("blockReason"), err.get("status"), *(c.get("finishReason") for c in cands)]
    said = [err.get("message"), *(x.get("text") for c in cands for x in (c.get("content") or {}).get("parts") or [] if isinstance(x, dict))]
    return bool((resp.get("promptFeedback") or {}).get("blockReason")) or any(str(c or "").lower() in SK.BLOCKED for c in codes) or bool(SK._declines(" ".join(str(t) for t in said if t)))


def _pic_mark(row, **cells):
    try:
        ok = store().update_where("Text_Batches", {"key": row["key"], "batch_id": row["batch_id"], "state": row["state"]}, cells)
        row.update(cells); return bool(ok)
    except Exception as e:
        log(f"picture batch {row.get('batch_id')}: its row was not written ({scrub(e)[:120]})", "WARN")


def _pic_cid(row):
    n = sum(1 for r in _pic_rows() if r.get("key") == row["key"] and r.get("state") == "never")
    return f"pl-{_pic_id(row['key'])}-{n}"



def pic_order_rows():
    """The open half-price picture orders as order-book rows, at their USD bound in rupees, unless that charge already stands in Cost_Log."""
    booked = {str(r.get("cid")) for r in store().rows("Cost_Log") if r.get("cid")}
    rate = S("USD_INR", float)
    out = []
    for r in _pic_rows():
        t = parse_iso(r.get("ts"))
        if str(r.get("state") or "") not in ("open", "sending") or (t and (now_utc() - t).total_seconds() > 7 * 86400):
            continue      # an order nobody read in a week is an orphan: it holds no money for ever
        cid = _pic_cid(r)
        if cid in booked:
            continue
        try:
            usd_v = float(r.get("usd") or 0.0)
        except Exception:
            usd_v = usd("pic_google_wide2k")
        out.append({
            "cid": cid,
            "ts": r.get("ts") or iso(now_utc()),
            "episode_id": str(r.get("episode_id") or ""),
            "item": "image",
            "provider": "google",
            "inr": round(usd_v * rate, 2),
            "number": "batch",
            "state": "out",
        })
    return out

def pic_book_out(fid):
    """The open half-price picture orders of a film that is given up stand on the books, once, at their bound: nobody reads them any more."""
    booked = {str(r.get("cid")) for r in store().rows("Cost_Log") if r.get("cid")}
    for r in _pic_rows():
        if str(r.get("episode_id") or "").split("|")[0] == fid and r.get("state") in ("open", "sending") and (cid := _pic_cid(r)) not in booked:
            cost("image", "google", 1, float(r.get("usd") or 0), r.get("episode_id"), model=r.get("model"), basis="batch_unread", cid=cid)
    flush_costs()

def _pic_book_once(row, kind, half_usd, ep, mid):
    flush_costs()
    cid = _pic_cid(row)
    if any(r.get("cid") == cid for r in store().rows("Cost_Log")):
        return round(half_usd * S("USD_INR", float), 2)
    k = SK.KINDS[kind]
    inr = cost(item(kind), k["provider"], units(kind), half_usd, ep, model=mid, basis="measured_batch", cid=cid)
    flush_costs()
    refresh_spend()
    return inr


def _slot_time(p=None, now=None, slot_at=None):
    t_now = parse_iso(now) if isinstance(now, str) else (now or now_utc())
    raw_slot = slot_at if slot_at is not None else ((p or {}).get("slot_at") or (p or {}).get("slot") or (p or {}).get("publish_at"))
    t_slot = parse_iso(raw_slot) if isinstance(raw_slot, str) else raw_slot
    if t_slot is None and isinstance(p, dict):
        try:
            from whatifs import comicfilm as CF
            t_slot = parse_iso(CF.publish_slot(t_now, but=str(p.get("id") or "")))
        except Exception:
            t_slot = None
    return t_now, t_slot


def _waited_out(p):
    """This painted film's picture waits together have reached PIC_WAIT_MOST_H: what is still out or still to come goes direct where it fits."""
    return _painted(p) and float(p.get("pic_waited_h") or 0) >= PIC_WAIT_MOST_H


def _fits(p, pays, inr):
    """Does the direct price of one picture stand under the film's stop (the caller's own look, else the film's)."""
    if pays is not None:
        return bool(pays(inr))
    from whatifs import comicfilm as CF
    try:
        CF._pays(p, "a painted picture at full price", inr, "check" if p.get("verdict") else "pictures")
        return True
    except Exception:
        return False


def _painted(p):
    """A paper of a painted long film: its pictures are ordered at half price whatever its slot and whoever paid its writing."""
    return isinstance(p, dict) and bool(S("PAINTED_ON", bool)) and not p.get("painted_fallback")


def _slot_near(p=None, now=None, slot_at=None):
    """True only when the film's slot is KNOWN and at most 30 hours away (then open orders are cancelled and bought full price)."""
    if not isinstance(p, dict) and slot_at is None:
        return False
    t_now, t_slot = _slot_time(p, now, slot_at)
    return t_slot is not None and (t_slot - t_now).total_seconds() <= PIC_LATER_SLOT_H * 3600


def goes_half(kind):
    """Does an order of this kind really go at half price? picture_later sends Google's PNG pictures to the Batch API; every other painter's is bought directly, at the full price."""
    k = SK.KINDS.get(kind) or {}
    return k.get("provider") == "google" and k.get("ext") == "png"


def picture_later_on(p=None, now=None, slot_at=None):
    """True only when PICTURE_HALF_PRICE_ON is TRUE and paper p is a painted film (no slot makes its pictures dearer), or is written ahead with its slot more than 30 hours away."""
    if not S("PICTURE_HALF_PRICE_ON", bool) or not isinstance(p, dict):
        return False
    return (_painted(p) and not (FIRST_FULL and _first_film(p))) or _slot_far(p, now, slot_at)


FIRST_FULL = True       # the pipeline's first long film waits for no half-price order, unless its slot is far away


def _first_film(p):
    """No other long story film of ours has been made yet (one made by hand, handfilm, is none of the pipeline's). A tab that cannot be read says no: then the half price stands."""
    try: return not any(r.get("kind") == "setfilm" and r.get("format") == "comic" and str(r.get("id") or "") != str(p.get("id") or "") and not str(r.get("slate") or "").startswith("hand:") and not str(r.get("status") or "").upper().startswith(("HELD", "FILE_HELD", "FAILED")) for r in store().rows("Specials"))
    except Exception as e: log(f"whether this is the first long film could not be read ({type(e).__name__}): the half price stands", "WARN"); return False


def _slot_far(p, now=None, slot_at=None):
    """Paper p is written ahead and its slot is more than PIC_LATER_SLOT_H hours away: nobody waits for it."""
    if not (p.get("ahead") or p.get("stock") or str(p.get("step") or "") in ("writing", "ordered", "ready", "speaking", "spoken")):
        return False
    t_now, t_slot = _slot_time(p, now, slot_at)
    if t_slot is None:
        return False
    return (t_slot - t_now).total_seconds() > PIC_LATER_SLOT_H * 3600


def pic_later_active(slot, p=None, now=None, slot_at=None):
    """True when PICTURE_HALF_PRICE_ON is TRUE and either an order exists for slot or a new order may leave."""
    if not S("PICTURE_HALF_PRICE_ON", bool):
        return False
    return pic_known(slot) or picture_later_on(p, now, slot_at)


def _pic_body(kind, text, refs, custom):
    parts = [{"inlineData": {"mimeType": m, "data": base64.b64encode(b).decode("ascii")}} for b, m in refs]
    parts.append({"text": text})
    aspect = "16:9" if kind in ("pic_google_wide", "pic_google_wide2k") else "9:16"
    size = "2K" if kind == "pic_google_wide2k" else "1K"
    return {
        "batch": {
            "display_name": custom,
            "input_config": {
                "requests": {
                    "requests": [
                        {
                            "request": {
                                "contents": [{"parts": parts}],
                                "generationConfig": {
                                    "responseModalities": ["TEXT", "IMAGE"],
                                    "imageConfig": {"aspectRatio": aspect, "imageSize": size},
                                },
                            },
                            "metadata": {"key": custom},
                        }
                    ]
                }
            },
        }
    }


def _pic_state(j):
    return str(((j or {}).get("metadata") or {}).get("state") or (j or {}).get("state") or "")


def _pic_find(row, headers, http):
    """Find a batch whose id was lost between POST and saving it. '' = not found; None = list unreadable."""
    custom = _pic_id(row["key"])
    known = {str(r.get("batch_id")) for r in _pic_rows() if r.get("key") != row["key"]}
    try:
        r = http.get(GEM_BASE + "batches?pageSize=100", headers=headers, timeout=(10, 30))
        if not 200 <= r.status_code < 300:
            return None
        items = (r.json() or {}).get("batches") or []
    except Exception as e:
        log(f"picture batch: seller list was not read ({scrub(e)[:120]})", "WARN")
        return None
    for b in items:
        bid = str(b.get("name") or "")
        if not bid or bid in known:
            continue
        disp = str(b.get("displayName") or (b.get("metadata") or {}).get("displayName") or "")
        if disp == custom:
            _pic_mark(row, batch_id=bid, state="open")
            return bid
    return ""


def _pic_item(j, custom):
    """Extract the inline response item matching custom (or [0]) from a succeeded batch job JSON."""
    j = j or {}
    resp = j.get("response") or {}
    inlined = resp.get("inlinedResponses")
    if isinstance(inlined, dict):
        items = inlined.get("inlinedResponses") or []
    elif isinstance(inlined, list):
        items = inlined
    else:
        items = (j.get("dest") or {}).get("inlined_responses") or (j.get("dest") or {}).get("inlinedResponses") or []
    if not items:
        return {}
    for x in items:
        key = str((x.get("metadata") or {}).get("key") or x.get("key") or "")
        if key == custom:
            return x
    return items[0]


def _pic_bytes(item):
    """Extract decoded image bytes and response dict from a single inline response item."""
    resp = (item or {}).get("response") or {}
    data = None
    for cand in resp.get("candidates") or []:
        for part in ((cand or {}).get("content") or {}).get("parts") or []:
            if not isinstance(part, dict):
                continue
            inl = part.get("inlineData") or part.get("inline_data")
            if isinstance(inl, dict) and inl.get("data"):
                data = inl["data"]
    if not data:
        return None, resp
    try:
        return base64.b64decode(data, validate=True), resp
    except Exception:
        return None, resp


def _pic_cancel_and_reread(bid, headers, http):
    """Cancel a batch job and read its status once more. -> latest job JSON (or None if unreadable)."""
    try:
        http.post(GEM_BASE + f"{bid}:cancel", headers=headers, json={}, timeout=(10, 30))
    except Exception as e:
        log(f"picture batch {bid}: cancel failed ({scrub(e)[:120]})", "WARN")
    try:
        r = http.get(GEM_BASE + bid, headers=headers, timeout=(10, 30))
        if 200 <= r.status_code < 300:
            return r.json() or {}
    except Exception as e:
        log(f"picture batch {bid}: re-read after cancel failed ({scrub(e)[:120]})", "WARN")
    return None


def _pic_write(kind, path, raw):
    data = SK._png(raw)
    part = str(path) + ".part"
    for last in (False, True):
        try:
            with open(part, "wb") as f:
                f.write(data)
            os.replace(part, path)
            break
        except OSError as e:
            if last:
                raise Unsettled(f"{kind}: paid, but its file could not be written ({scrub(e)[:120]})")


def picture_later(kind, text, ep, path, name="", refs=(), slot="", pays=None, p=None, now=None, slot_at=None, before_full=None, model=None):
    """Order or read one Google picture via Gemini Batch API at half price when nobody waits.
    A kept order is ALWAYS recovered/read first (never ordered twice). Without one: if eligible
    (PICTURE_HALF_PRICE_ON, paper written ahead, slot > 30h away), asks pays() for the FULL price,
    writes the order row to Text_Batches BEFORE POST, sends it, and raises PictureLater; otherwise
    calls buy() directly at full price. An order >24h old, whose slot came within 30h, refused, or
    failed is cancelled, read once more, and bought once at full price."""
    import requests
    if kind not in SK.KINDS or SK.KINDS[kind]["provider"] != "google" or SK.KINDS[kind]["ext"] != "png":
        if before_full is not None: before_full()      # JOB 125 6c: bought at once, at the full price: "out" is set before the money goes, as for a single order, so a killed job never orders it again
        return buy(kind, text, ep, path, refs=refs, **({"model": model} if model else {}))
    _BOOKED.inr = None
    k = SK.KINDS[kind]
    mid = SK.NEXT.get(model or k["model"], model or k["model"])      # K89C: the film's own painter, also in the half-price order
    label = str(name or os.path.basename(str(path)))
    key = PIC_LATER + (slot or f"{ep}|{label}")
    custom = _pic_id(key)
    t_now = parse_iso(now) if isinstance(now, str) else (now or now_utc())
    headers = {"x-goog-api-key": SK._key("google"), "content-type": "application/json"}
    row = _pic_row(key)
    sheet_slot = "|sheet|" in str(slot)      # a painted sheet: a refused one is ordered in other words by its caller, never at full price in the same

    def _lost(why):      # paid and gone: the kept copy first (free), else one line for him and no further buy
        if slot and slot.endswith("|0") and pic_known(slot[:-1] + "1"):
            return path      # not lost: the first painting was judged and removed, its second try is ordered
        if name:
            from whatifs import skins as SKN
            if SKN._fetch(name, str(path)):
                return path
        if isinstance(p, dict) and p.get("id"):
            from whatifs import comicfilm as CF
            CF._away(p, "lostpic", f"The long film '{p.get('title') or p['id']}' has no file for a picture it paid for: it is not bought again. Nothing for you to do.", at_once=True)
        raise Unsettled(f"{label}: {why}")

    def _full():
        nonlocal row
        if before_full is not None:
            before_full()
        if row is None and slot and not FAKE and _painted(p) and S("PICTURE_HALF_PRICE_ON", bool):      # a painted film's direct buy is written down too
            row = {"ts": iso(t_now), "key": key, "batch_id": "-", "episode_id": str(ep or ""), "role": label, "family": "google", "model": mid, "state": "full", "usd": round(usd(kind), 6)}
            store().append("Text_Batches", [row])
        if row is not None and not _pic_mark(row, state="full"):      # written down BEFORE it is sent, or not sent (another job has it, or the Sheet refused)
            raise PictureLater(f"{label}: the full buy could not be written down: not sent")
        try:
            out = buy(kind, text, ep, path, refs=refs, **({"model": model} if model else {}))
        except (Declined, Unsettled, Refused) as e:
            if row is not None:
                _pic_mark(row, state="declined" if sheet_slot and not isinstance(e, Unsettled) else "fulled" if booked_inr() is not None else "none")
            raise
        except Exception:
            if row is not None:
                _pic_mark(row, state="fulled" if booked_inr() is not None else "dead")
            raise
        if row is not None:
            _pic_mark(row, state="fulled")
        return out

    if row and row.get("state") == "sending":
        found = _pic_find(row, headers, requests)
        if found is None:
            raise PictureLater(f"{label}: whether its picture order arrived cannot be told yet: it is not sent again")
        if not found:
            _pic_mark(row, state="never", batch_id="-")
            row = None

    if row is None:
        if not picture_later_on(p, t_now, slot_at):
            return _full()
        if _waited_out(p) and _fits(p, pays, usd(kind) * S("USD_INR", float)):
            return _full()
        if FAKE:
            return _full()
        ref_pairs = [_pair(x) for x in refs]
        why = SK._refused(kind, text, None, ref_pairs, None)
        if why:
            raise RuntimeError(f"{kind}: {scrub(why)[:200]} - nothing billed")
        ok, why = door(kind)
        if not ok:
            raise RuntimeError(why)
        full_usd = usd(kind)
        full_inr = full_usd * S("USD_INR", float)
        if pays is not None and not pays(full_inr):
            raise RuntimeError(f"{label}: the money stop said no")
        from whatifs import governor as G
        row = {
            "ts": iso(t_now),
            "key": key,
            "batch_id": "?" + custom,
            "episode_id": str(ep or ""),
            "role": label,
            "family": "google",
            "model": mid,
            "state": "sending",
            "usd": round(full_usd, 6),
        }
        with G.holding_usd(full_usd, item(kind), k["provider"], ep, says=True):
            store().append("Text_Batches", [row])
        no_batch = False
        try:
            body = _pic_body(kind, text, ref_pairs, custom)
            r = requests.post(GEM_BASE + f"models/{mid}:batchGenerateContent", headers=headers, json=body, timeout=(10, 60))
            if 300 <= r.status_code < 500:
                log(f"picture batch create {r.status_code} for {label}: {scrub(r.text)[:160]} - bought at full price", "WARN", ep)
                _pic_mark(row, state="dead")
                no_batch = True      # bought outside this try: what the direct buy raises is its own, never a "lost answer"
            elif r.status_code >= 500:
                raise ValueError(f"picture batch create {r.status_code}")
            else:
                bid = str((r.json() or {})["name"])
        except Exception as e:
            if isinstance(e, requests.exceptions.ConnectTimeout) or (isinstance(e, requests.exceptions.ConnectionError) and not isinstance(e, requests.exceptions.ReadTimeout)):
                _pic_mark(row, state="never", batch_id="-")
                raise PictureLater(f"{label}: the seller was not reached: nothing left, a later visit orders") from None
            raise PictureLater(f"{label}: the picture order was sent and its answer lost ({type(e).__name__}): a later visit looks for it") from None
        if no_batch:
            return _full()
        _pic_mark(row, batch_id=bid, state="open")
        raise PictureLater(f"{label}: picture batch {bid} ordered", bid)

    state = str(row.get("state") or "")
    if state in ("done", "fulled", "none") and os.path.exists(path):
        return path
    if state == "declined":
        raise Declined(f"{label}: the maker refused these words before: they are not sent again")
    if state == "dead":
        return _full()
    if state == "full":
        return _lost("full-price fallback was already started by a killed job: not bought twice")
    # A success can be booked before its PNG has reached this runner or Drive.
    # A completed full-price fallback has no batch charge and must never be repeated.
    cid = _pic_cid(row)
    paid_image = any(r.get("cid") == cid for r in store().rows("Cost_Log"))
    if state == "none":
        raise Declined(f"{label}: the maker declined these words before (nothing billed): they are not sent again")
    if state in ("done", "fulled") and not paid_image:
        return _lost("paid, but its file is gone")      # bought at full price once: no third buy
    # a batch-paid row is read again below: the seller keeps the answer and reading it is free

    bid = str(row["batch_id"])
    full_usd = float(row.get("usd") or usd(kind))
    age_h = (t_now - (parse_iso(row.get("ts")) or t_now)).total_seconds() / 3600.0

    painted = _painted(p)

    def _stuck(what):
        """A paid picture that stays unreadable: after PIC_UNREADABLE_H ordered once more at the direct price (its own cost id), inside the film's stop; else it waits on."""
        if row.get("state") == "fulled":
            return _lost(f"{what}: paid, file lost")
        if age_h > PIC_UNREADABLE_H and (not painted and pays is None or _fits(p, pays, full_usd * S("USD_INR", float))):
            try:      # paid already: its answer is asked for once more by its id before anything is bought again
                r2 = requests.get(GEM_BASE + bid, headers=headers, timeout=(10, 60)); j2 = (r2.json() or {}) if 200 <= r2.status_code < 300 else {}
                raw2 = _pic_bytes(_pic_item(j2, custom))[0] if _pic_state(j2) == "JOB_STATE_SUCCEEDED" else None
            except Exception: raw2 = None
            if raw2:
                log(f"picture batch {bid} for {label}: {what}, read once more after {age_h:.0f} h: its paid picture came, nothing is bought", "INFO", ep)
                _pic_write(kind, path, raw2); _pic_mark(row, state="done"); return path
            log(f"picture batch {bid} for {label}: {what} after {age_h:.0f} h: ordered once more at full price", "WARN", ep)
            return _full()
        raise PictureLater(f"{label}: {what}", bid)

    try:
        r = requests.get(GEM_BASE + bid, headers=headers, timeout=(10, 60))
        if not 200 <= r.status_code < 300:
            raise ValueError(f"status {r.status_code}")
        j = r.json() or {}
    except Exception as e:
        log(f"picture batch {bid} for {label} was not read ({scrub(e)[:120]}): it is not ordered again", "WARN", ep)
        if paid_image:
            return _stuck(f"picture batch {bid} cannot be read")
        raise PictureLater(f"{label}: picture batch {bid} cannot be read", bid) from None

    st = _pic_state(j)
    if paid_image and st != "JOB_STATE_SUCCEEDED":
        return _stuck("its paid picture is not readable yet")
    painted = _painted(p)
    urgent = not painted and _slot_near(p, t_now, slot_at)
    if st in ("JOB_STATE_PENDING", "JOB_STATE_RUNNING", ""):
        direct = age_h > (PIC_LATER_PAINTED_H if painted else PIC_LATER_MOST_H) or _waited_out(p)
        if direct and painted and not _fits(p, pays, full_usd * S("USD_INR", float)):
            direct = False      # the direct price does not fit under the film's stop: the order waits on
        if urgent or direct:
            j2 = _pic_cancel_and_reread(bid, headers, requests)
            if j2 is None:
                raise PictureLater(f"{label}: picture batch {bid} could not be re-read after cancel", bid)
            st2 = _pic_state(j2)
            if st2 == "JOB_STATE_SUCCEEDED":
                j, st = j2, st2
            elif st2 in ("JOB_STATE_PENDING", "JOB_STATE_RUNNING", ""):
                raise PictureLater(f"{label}: picture batch {bid} did not end after cancel", bid)
            else:
                _pic_mark(row, state="dead")
                return _full()
        else:
            raise PictureLater(f"{label}: picture batch {bid} is not answered yet ({st})", bid)

    if st in ("JOB_STATE_FAILED", "JOB_STATE_CANCELLED", "JOB_STATE_EXPIRED"):
        j2 = _pic_cancel_and_reread(bid, headers, requests)
        if j2 is not None and _pic_state(j2) == "JOB_STATE_SUCCEEDED":
            j, st = j2, "JOB_STATE_SUCCEEDED"
        else:
            log(f"picture batch {bid} for {label}: {st} - bought at full price", "WARN", ep)
            _pic_mark(row, state="dead")
            return _full()

    it = _pic_item(j, custom)
    raw, resp = _pic_bytes(it)
    if not raw:      # RULINGS K22-13: the paid answer in a new format is read, under the same checks, never one of our own reference pictures
        raw = SK.found(it or j, "png", [_pair(x)[0] for x in refs], lambda u: SK._fetch_google(u, requests, "png"))
    if sheet_slot and not paid_image and not raw and _pic_declines(it, resp):
        said = resp; base = SK._usd(kind, text, said)
        if base is not None:      # the answer shows what it cost: booked as any batch answer is
            _BOOKED.inr = _pic_book_once(row, kind, round(float(base) * S("PRICE_BATCH_DISCOUNT", float), 6), ep, row.get("model") or mid)
        _pic_mark(row, state="declined")
        raise Declined(f"{label}: the maker refused the order in picture batch {bid}: the same words are not sent again")
    if it.get("error") and not raw:
        if paid_image:
            return _stuck("its paid picture could not be recovered")
        log(f"picture batch {bid} for {label}: item error - bought at full price", "WARN", ep)
        _pic_mark(row, state="dead")
        return _full()
    if not raw:
        if paid_image:
            return _stuck("its paid picture has no image in the answer")
        log(f"picture batch {bid} for {label}: no image in answer - bought at full price", "WARN", ep)
        _pic_mark(row, state="dead")
        return _full()
    base_usd = SK._usd(kind, text, resp)
    if base_usd is None:
        base_usd = full_usd
    half_usd = round(float(base_usd) * S("PRICE_BATCH_DISCOUNT", float), 6)
    _BOOKED.inr = _pic_book_once(row, kind, half_usd, ep, row.get("model") or mid)
    _pic_write(kind, path, raw)
    _pic_mark(row, state="fulled" if row.get("state") == "fulled" else "done")
    return path
