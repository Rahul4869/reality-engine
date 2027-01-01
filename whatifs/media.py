"""fal.ai images and clips, free NASA/Pexels footage, depth maps, motion graphics and fake assets for rehearsal. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, time, json, hashlib, random, subprocess
import numpy as np, requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from whatifs.core import env, log, cost, S, FAKE, note_degraded, DEFAULTS, lost
from whatifs.governor import fal_allowed
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

FAL = "https://queue.fal.run/"
def FH(): return {"Authorization": "Key " + env("FAL_KEY"), "Content-Type": "application/json"}

class FalUnsettled(RuntimeError):
    """PATCH1 A1 (M4): fal took the job and may bill it; we hold no result (a timeout with the job still queued, or a finished job whose result cannot be fetched)."""

def fal_buy(usd, model_id, args, **k):
    """fal_run for an order of at most `usd`: it leaves only when that still fits (governor.holding)."""
    from whatifs import governor as G
    with G.holding_usd(usd, model_id, "fal", says=True): return fal_run(model_id, args, **k)

def fal_run(model_id, args, timeout=900):
    from whatifs import outbook as OB; OB.sent()
    try: r = requests.post(FAL + model_id, headers=FH(), json=args, timeout=60)
    except requests.exceptions.RequestException as e:                  # PATCH2 P2: the buyer writes its row, marked unsettled; 24 Dec 2026: a line cut after the order left as well (core.lost)
        if lost(e): raise FalUnsettled(f"fal submit unread: the job was sent and may be queued and billed ({str(e)[:120]})")
        raise
    if r.status_code >= 400:
        err = RuntimeError(f"fal submit {r.status_code}: {r.text[:300]}"); err.body = r.text[:6000]
        from whatifs import steward as STW; STW.tell_account("fal", err)      # JOB 19 (1): fal's balance ran out - one recharge card, never a model's fault
        raise err
    try: j = r.json(); st_url, res_url = j.get("status_url"), j.get("response_url")
    except (ValueError, AttributeError) as e: raise FalUnsettled(f"fal submit answer unreadable: fal took the job and bills it ({str(e)[:120]})")      # PATCH2 P2: a 2xx answer that cannot be read
    if not all(isinstance(u, str) and u.startswith("http") for u in (st_url, res_url)):      # JOB 19 (12, job 15 F8): no job address - never 15 minutes of asking the status of nothing
        raise FalUnsettled("fal submit answer names no job address: fal took the job and may bill it")
    OB.number(st_url)
    t0 = time.time()
    while time.time() - t0 < timeout:
        try: s = requests.get(st_url, headers=FH(), timeout=30).json()
        except (requests.RequestException, ValueError) as e:          # v8.9.3: one bad status answer no longer abandons a job that is already paid for
            log(f"fal status check failed ({str(e)[:120]}) - asking again", "WARN"); time.sleep(5); continue
        if s.get("status") == "COMPLETED" and (s.get("error") or s.get("error_type")): raise RuntimeError(f"fal failed: the job said COMPLETED with an error inside ({str(s.get('error_type') or 'error')[:60]})")      # JOB 65 (1d): fal's queue page - a failed request is COMPLETED too, with error or error_type: a failed job, its result never fetched
        if s.get("status") == "COMPLETED": break
        if s.get("status") in ("FAILED", "ERROR"): raise RuntimeError(f"fal failed: {s}")
        time.sleep(3)
    else:
        u = FalUnsettled("fal timeout: the job stays in fal's queue and is billed when it finishes"); u.poll = (st_url, res_url); raise u      # PATCH1 A1 (M4): the buyer writes its row, marked unsettled; JOB 19 (4): with the job's addresses, so it is asked again, never bought again
    res = None
    for a in range(3):
        try:
            res = requests.get(res_url, headers=FH(), timeout=60)
            if res.status_code < 500: break
        except requests.RequestException as e: log(f"fal result fetch failed ({str(e)[:120]})", "WARN")
        time.sleep(5 * (a + 1))
    if res is None or res.status_code >= 500:                          # PATCH1 A1 (M4): a COMPLETED job whose result cannot be fetched is billed all the same
        u = FalUnsettled(f"fal result {getattr(res, 'status_code', 'unreachable')}: {(res.text if res is not None else '')[:300]}"); u.poll = (st_url, res_url); raise u
    if res.status_code >= 400:                                         # v8.9.3: a failed generation answers here with an error, not with images (not billed)
        err = RuntimeError(f"fal result {res.status_code}: {res.text[:300]}"); err.body = res.text[:6000]; raise err      # the whole answer: its reason may stand behind our own words (flagged.names)
    try: j = res.json()
    except ValueError as e: raise FalUnsettled(f"fal reply unreadable: the job is finished and billed ({str(e)[:120]})")      # PATCH2 P2: a COMPLETED job whose answer cannot be read is billed all the same
    if isinstance(j, dict) and (j.get("error") or j.get("error_type") or j.get("errors")):      # A4: a finished job whose result carries an error inside is a failed job, never a file
        raise RuntimeError(f"fal failed: the job's result carries an error inside ({str((j.get('error') or {}).get('code') if isinstance(j.get('error'), dict) else j.get('error_type') or 'error')[:60]})")
    return j

def fal_settle(err, timeout=600):
    """JOB 19 (4): a job fal TOOK (FalUnsettled with its addresses) asked again - its status until it is COMPLETED, then its result - with no new
    submit: nothing is bought. The result, or None when it still holds none (failed, not finished in `timeout`, unreadable)."""
    st_url, res_url = getattr(err, "poll", None) or (None, None)
    if not (st_url and res_url) or FAKE: return None
    t0 = time.time()
    while time.time() - t0 < timeout:
        try: s = requests.get(st_url, headers=FH(), timeout=30).json()
        except (requests.RequestException, ValueError) as e: log(f"fal status check failed ({str(e)[:120]}) - asking again", "WARN"); time.sleep(5); continue
        if s.get("status") == "COMPLETED" and (s.get("error") or s.get("error_type")): return None      # JOB 65 (1d): a failed job, as fal_run reads it
        if s.get("status") == "COMPLETED": break
        if s.get("status") in ("FAILED", "ERROR"): return None
        time.sleep(3)
    else: return None
    try:
        res = requests.get(res_url, headers=FH(), timeout=60); j = res.json() if res.status_code < 400 else None
        return None if isinstance(j, dict) and (j.get("error") or j.get("error_type") or j.get("errors")) else j      # A4: as fal_run reads it
    except (requests.RequestException, ValueError): return None

def settled(err):
    """JOB 19 (4): what the buyer that raised `err` would have returned, from the job fal already took (`err.settle`, set by `still` and
    `_fal_video`), or None. Never buys, never raises."""
    try: return err.settle() if callable(getattr(err, "settle", None)) else None
    except Exception as e: log(f"a job fal took could not be read again: {str(e)[:120]}", "WARN"); return None

def _dl(url, path):
    """One download, one try (PATCH2 P3): free footage (NASA, Pexels) - a dead link fails at once and its caller takes the next one. A PAID file
    goes through `_paid_dl`."""
    with requests.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for c in r.iter_content(1 << 20): f.write(c)
    return path

def _paid_dl(url, path):
    """PATCH1 A1 (M4): a paid file is fetched again (three tries), never bought again. PATCH2 P3: only a PAID file (a picture or clip fal made) -
    free footage keeps `_dl`'s one try."""
    last = None
    for a in range(3):
        try: return _dl(url, path)
        except (requests.RequestException, OSError) as e:
            last = e; log(f"download of a paid file failed (try {a + 1}/3): {str(e)[:120]}", "WARN")
            if a < 2: time.sleep(0 if FAKE else 5 * (a + 1))
    raise last

# ---------------- fake assets (rehearsal) ----------------
FAKE_FINE = (500, 200, 60, 24, 40)   # PR14 step 4: an offline SHORT picture's fine detail - this many small spots, h/200 to h/60 across, each 24 to 40 grey levels lighter or darker than what lies under it

def fake_image(path, w, h, seed, label="", fine=False, tone=None):
    """An offline picture: a gradient and 18 large soft shapes. fine = True (a Short's picture, PR14 step 4): small spots on top as well, so that
    any part of it has detail as a real picture does - the long video's opening window cuts the middle of a Short's upright picture and enlarges
    it 1.78 times, and the large shapes alone can leave that window almost bare (check opening_shown then reads the film's grade, not the picture).
    tone = (lo, hi) grey levels (SOUND S1, _fake_apart): every colour of the gradient and the shapes inside them; None = as before, byte for byte."""
    rng = random.Random(seed); img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    def col(*rg): return tuple(rng.randint(*(tone or r)) for r in rg)
    c1 = col((0, 60), (20, 90), (60, 140)); c2 = col((150, 255), (80, 180), (20, 90))
    for y in range(h):
        k = y / h; d.line([(0, y), (w, y)], fill=tuple(int(c1[i] * (1 - k) + c2[i] * k) for i in range(3)))
    for _ in range(18):
        x, y, r = rng.randint(0, w), rng.randint(0, h), rng.randint(h // 30, h // 6)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col((0, 255), (0, 255), (0, 255)))
    if fine:                                                   # drawn after the shapes from the same seed: the shapes and the gradient are as before
        px = img.load(); n, a, b, k0, k1 = FAKE_FINE
        for _ in range(n):
            x, y, r = rng.randrange(w), rng.randrange(h), rng.randint(max(2, h // a), max(3, h // b)); k = rng.choice((-1, 1)) * rng.randint(k0, k1)
            d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(max(0, min(255, v + k)) for v in px[x, y]))
    img = img.filter(ImageFilter.GaussianBlur(2))
    if label: ImageDraw.Draw(img).text((20, 20), label[:60], fill=(255, 255, 255))
    img.save(path, quality=92); return path

FAKE_APART = 0.20            # SOUND S1 (the desk's ruling, 13 Dec 2026): an offline Short's picture sits at least this far from the one before it in check short_scenes' band (mean change, share of 255; other pairs read 0.26 to 0.28)


def _band(path):
    """The band check short_scenes reads a picture in (shortab.cuts_of: 0.30 to 0.52 of the height, 64 x 24, grey), shares of 255."""
    im = Image.open(path).convert("L"); w, h = im.size
    return np.asarray(im.crop((0, int(h * 0.30), w, int(h * 0.30) + max(1, int(h * 0.22)))).resize((64, 24), Image.BOX), np.float32) / 255.0


def _fake_apart(path, w, h, seed, label, fine):
    """SOUND S1 (fake mode only): a Short's picture (f<i>.png, seed '<ep>|<i>') drawn too near the picture before it in its folder (less than
    FAKE_APART in the band) is drawn again in the opposite tone: every colour at least FAKE_APART darker than a light neighbour's band mean, or
    lighter than a dark one's - their band means, and so their mean change, then lie at least FAKE_APART apart by construction. Returns `path`."""
    import re
    m = re.fullmatch(r"f(\d+)\.png", os.path.basename(str(path))); dr = os.path.dirname(os.path.abspath(str(path)))
    if not m or not str(seed).endswith(f"|{m.group(1)}"): return path
    before = [int(q[1:-4]) for q in os.listdir(dr) if re.fullmatch(r"f\d+\.png", q) and int(q[1:-4]) < int(m.group(1))]
    if not before: return path
    prev = _band(os.path.join(dr, f"f{max(before)}.png"))
    if float(np.mean(np.abs(_band(path) - prev))) >= FAKE_APART: return path
    mp = float(np.mean(prev)); a = int(255 * FAKE_APART) + 8
    tone = (0, max(8, int(255 * mp) - a)) if mp >= 0.5 else (min(247, int(255 * mp) + a), 255)
    return fake_image(path, w, h, seed, label, fine=fine, tone=tone)


FAKE_DRIFT_S = 16.0          # an offline clip crosses its picture once in this many seconds (longer than the longest clip any model sells)
FAKE_ZOOM = 1.3              # an offline clip shows its picture this much larger than its frame (the room it travels in)

def fake_clip(path, w, h, seed, sec=5):
    """An offline clip: one made picture under a camera that never stops. v12 V2d-b: it travels at ONE steady speed (before: a slow swing that stood
    still twice in five seconds - a rule about what really moves could not tell such a clip from a frozen one). PR14: `seed` may be a picture FILE -
    then the clip is made from that picture file (it is kept); else from a picture drawn from `seed`, as always."""
    own = not (isinstance(seed, str) and os.path.isfile(seed))
    img = fake_image(path + ".jpg", w, h, seed) if own else seed
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", img, "-t", str(sec), "-vf",
                    f"scale={w*FAKE_ZOOM:.0f}:-2,crop={w}:{h}:'(iw-ow)*min(1,t/{FAKE_DRIFT_S})':'(ih-oh)*(0.5+0.4*min(1,t/{FAKE_DRIFT_S}))',format=yuv420p", "-r", "30", path], check=True)
    if own: os.remove(img)
    return path

def _fake_start(pic, w, h, out):
    """PR14: the first picture of an offline Short clip, in the offline clip's own w x h frame: the given picture WHOLE, at the full height of the
    frame and in its middle, so an upright window cut from the middle of frame 1 is that picture; around it the same picture, blurred.
    J2 (the join): _fake_push's camera pushes in on that middle, so the window never leaves the picture."""
    with Image.open(pic) as im: im = im.convert("RGB")
    k = max(w / im.width, h / im.height); bw, bh = max(w, round(im.width * k)), max(h, round(im.height * k))
    bg = im.resize((bw, bh), Image.LANCZOS).crop(((bw - w) // 2, (bh - h) // 2, (bw - w) // 2 + w, (bh - h) // 2 + h)).filter(ImageFilter.GaussianBlur(max(2, h // 40)))
    fh = h; fw = min(w, round(im.width * fh / im.height))
    bg.paste(im.resize((fw, fh), Image.LANCZOS), ((w - fw) // 2, 0))
    bg.save(out, quality=95); return out

def _fake_push(path, w, h, start, sec):
    """J2 (the join): an offline SHORT clip - its start picture (_fake_start) under a camera that pushes in on the picture's middle at one steady
    speed (FAKE_ZOOM - 1 more of the frame every FAKE_DRIFT_S seconds), so the upright window a Short cuts from the middle shows the picture on
    every frame - as a real clip does, bought in its start picture's own shape (clips.shape_ok) and moving inside it. Before, the offline camera
    travelled sideways over the blurred copy and the made Short showed a band of blur at its edge (the desk's finding of 10 Dec)."""
    k = (FAKE_ZOOM - 1.0) / FAKE_DRIFT_S / 30.0
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", start, "-t", str(sec), "-vf",
                    f"zoompan=z='1+{k:.6f}*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={w}x{h}:fps=30,format=yuv420p", "-r", "30", path], check=True)
    return path

# ---------------- images ----------------
def still_usd(w, h):
    """v10.1: FLUX schnell on fal bills per megapixel rounded UP (verified 8 Nov 2026)."""
    import math
    return S("PRICE_STILL_PER_MP", float) * max(1, math.ceil((w * h) / 1e6))

def video_args(model, image_url, prompt, hero=False):
    """v10.1: each fal video model names its inputs differently (verified 8 Nov 2026): Kling 2.6 Pro wants start_image_url and has audio ON by
    default; Wan 2.6 wants a resolution; Kling 2.5 Turbo Pro takes cfg_scale. Unknown models get the plain prompt + image_url."""
    m = str(model or "")
    neg = "blur, distort, and low quality, text, watermark"
    if "kling-video/o3" in m:                                 # v11 fix: Kling O3 takes image_url (verified on fal's model page); audio off
        return {"prompt": prompt, "image_url": image_url, "duration": "5", "negative_prompt": neg, "generate_audio": False}
    if "kling-video/v3" in m:                                 # v10.2: Kling 3.0 (fal) takes start_image_url; audio off (our own mix)
        return {"prompt": prompt, "start_image_url": image_url, "duration": "5", "negative_prompt": neg, "generate_audio": False}
    if "kling-video/v2.6" in m: return {"prompt": prompt, "start_image_url": image_url, "duration": "5", "negative_prompt": neg, "generate_audio": False}
    if "kling-video/v2.5-turbo" in m: return {"prompt": prompt, "image_url": image_url, "duration": "5", "negative_prompt": neg, "cfg_scale": 0.5}
    if m.startswith("wan/v2.6"): return {"prompt": prompt, "image_url": image_url, "resolution": "720p", "duration": "5"}
    if "hailuo" in m: return {"prompt": prompt, "image_url": image_url, "duration": "6"}
    args = {"prompt": prompt, "image_url": image_url}
    if hero: args.update({"duration": "5", "negative_prompt": neg})
    return args

RETIRED_MODELS = ("fal-ai/veo3.1", "fal-ai/kling-video/v2.1/")          # v10.1: retired or being retired on fal (Nov 2026)

def still(prompt, path, episode, seed=None, w=None, h=None, premium=False, model=None, tail=""):      # tail: THE ONE PR F1L - words that go LAST, after the style lock (a Short's first picture)
    w = w or S("STILL_W", int); h = h or S("STILL_H", int)
    from whatifs import v91 as V91
    if V91.on("LIGHTING_DIRECTIVE_ON"):                      # v9.1: lighting + composition directive (the style lock is added after it, never cut)
        with V91.guard("LIGHTING_DIRECTIVE_ON"):
            from whatifs.atmosphere import with_directive
            lock_ = str(S("STYLE_LOCK") or "").strip()
            try:
                from whatifs.anim import style_words as _sw; sw_len = len(_sw()) + 2      # v10.2: room for the show's look words
            except Exception: sw_len = 0
            try: from whatifs.anim import NOBODY as _nb
            except Exception as e: _nb = ""; log(f"image prompt: the no-face guard could not be loaded ({type(e).__name__})", "WARN")      # RUL-MU2fix 26
            prompt = with_directive(prompt, S("IMAGE_PROMPT_MAX_CHARS", int) - (len(lock_) + 2 if lock_ and not premium else 0) - sw_len, vertical=h > w, keep=_nb)
    if FAKE:
        cost("image_premium" if premium else "image", "fal", 1, 0.0, episode)      # v12 V2d: offline, what WOULD be paid is on record without a rupee - the estimate is checked against it (costguard.reconcile)
        fake_image(path, w, h, seed or prompt, prompt, fine=str(episode or "").startswith("SH"))      # PR14 step 4: a Short's picture carries fine detail; a long video's is byte for byte as before
        return _fake_apart(path, w, h, seed or prompt, prompt, str(episode or "").startswith("SH")), None      # SOUND S1: a Short's scene never looks like the one before it
    if not fal_allowed(): raise RuntimeError("fal credit exhausted")
    watched = model is None and S("MODEL_STEWARD_ON", bool)         # AF-L4 (audit e): a picture model's failure is told to the Model Steward like a clip's; never the bake-off's explicit model
    model = model or (S("FAL_PREMIUM_MODEL") if premium else S("FAL_STILL_MODEL"))      # v10: an explicit model only for the bake-off
    lock = str(S("STYLE_LOCK") or "").strip()
    if not premium and lock and lock not in prompt: prompt = prompt.rstrip(". ") + ". " + lock      # v8.9: repair stills keep the same look
    try:                                                     # v10.2: the show's ONE look (ART_STYLE) on every picture, thumbnails included
        from whatifs.anim import style_words
        sw = style_words()
        if sw and sw not in prompt: prompt = prompt.rstrip(". ") + ". " + sw
    except Exception: pass
    if str(tail or "").strip() and not premium: prompt = prompt.rstrip(". ") + ". " + str(tail).strip()      # THE ONE PR F1L: after the lock and the look, so they win for this picture
    args = {"prompt": prompt, "image_size": {"width": w, "height": h}, "num_images": 1, "enable_safety_checker": True}
    if not premium: args["num_inference_steps"] = 4
    else: args["safety_tolerance"] = "2"
    if seed is not None: args["seed"] = int(hashlib.md5(str(seed).encode()).hexdigest()[:7], 16)
    def _run(m):                                             # PATCH1 A1 (M4): a job fal took and may bill leaves its row (marked unsettled), then the error goes on
        usd = S("PRICE_THUMB_USD", float) if premium else still_usd(w, h)
        try: o = fal_buy(usd, m, args)
        except FalUnsettled as u:
            cost("image_premium" if premium else "image", "fal", 1, usd, episode, basis="unsettled")
            def _settle(u=u):                                # JOB 19 (4): the same job, asked again - its picture fetched, nothing bought (its row is the one above; u is bound now: the except's name is gone after it)
                o = fal_settle(u)
                if not o: return None
                url_ = o["images"][0]["url"]; _paid_dl(url_, path); return path, url_
            u.settle = _settle; raise
        if isinstance(o, dict) and (o.get("error") or o.get("error_type") or o.get("errors")):      # A4: the result carries an error inside: a failed job, booked at its price, never a picture
            cost("image_premium" if premium else "image", "fal", 1, usd, episode)
            raise RuntimeError(f"{m}: fal failed: the job's result carries an error inside (paid, never used)")
        from whatifs import sellers as _SL
        if isinstance(o, dict) and _SL.flagged(o):      # JOB 65 (1a): fal's own safety flag (its page's output schema): paid, a black picture -
            cost("image_premium" if premium else "image", "fal", 1, usd, episode)                                     # booked, never fetched or looked at; the steward's next maker draws it, as after a refusal
            raise RuntimeError(f"{m}: fal's own safety check refused the picture (paid, never used)")
        return o
    if not watched: out = _run(model)
    else:
        from whatifs import steward as STW
        try: out = _run(model)
        except FalUnsettled: raise                           # it may be billed: no other model is paid for the same picture
        except Exception as e:
            nxt = STW.report_failure("premium" if premium else "still", model, e)      # marks it dead / failing; a model_dead card when no replacement fits
            if not nxt or nxt == model: raise
            log(f"picture model {model} failed, retrying with {nxt}: {str(e)[:120]}", "WARN", episode); model = nxt
            out = _run(model)
        STW.report_success(model)
    mp = w * h / 1e6
    cost("image_premium" if premium else "image", "fal", 1, (S("PRICE_THUMB_USD", float) if premium else still_usd(w, h)), episode)   # v10.1: real megapixel rounding(it is billed), before the download can fail
    url = out["images"][0]["url"]; _paid_dl(url, path)
    return path, url

def _data_uri(image_path):
    """v8.9.1: a picture we already own, as a base64 data URI (fal accepts data URIs for file inputs), so a restored picture whose URL was lost
    can still be animated without buying it again."""
    import base64
    with open(image_path, "rb") as f: b = f.read()
    mime = "image/png" if str(image_path).lower().endswith(".png") else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(b).decode("ascii")

def animate(image_url, image_path, prompt, path, episode, hero=False, model=None, price_usd=None, seconds=None):
    """One clip from a picture. v12 V2d: a hero clip is bought BY THE SECOND - `seconds` is what its shot needs (None = a scene of a long video); the
    clip market (whatifs/clips.py) rounds it up inside the model's shortest and longest clip, and the cost row says the seconds."""
    from whatifs import clips as CL
    lr = None if (hero or model is not None) else CL.living()          # v12 V2d-b: a still is brought to life by a row of the SAME table, bought by the second (None = the older way)
    n = CL.buy(seconds)[1] if hero else (CL.secs(lr, CL.SCENE_S if seconds is None else seconds) if lr else int(CL.OLD_CLIP_S))
    if FAKE:
        rq = (CL.buy(seconds)[0] if hero else lr) if CL.on() else None                                 # JOB 24 part C: the stand-in reads the body the real call would send
        if rq is not None and CL.usd_s(rq) is not None and model is None:                              # (media._fal_video: the row's own args) and refuses it as fal does,
            why = CL.refused(rq, CL.args(rq, "start.jpg", prompt, n))          # before any row is written
            if why: raise RuntimeError(why)
        cost("hero_clip" if hero else "living_clip", "fal", n if (hero or lr) else 1, 0.0, episode)      # offline: the seconds that WOULD be paid, without a rupee (costguard.reconcile reads them)
        if image_path and os.path.isfile(image_path):                                            # PR14: an offline SHORT clip starts on the picture it is given (frame 1 is the picture
            with Image.open(image_path) as im: lo, hi = im.convert("L").getextrema(); upright = im.height > im.width      # measured before the buy), in the offline clip's own frame
            if (str(episode).startswith("SH") or upright) and hi - lo > 8:                     # as before; a one-grey card has nothing a camera could move: it keeps a drawn picture.
                # K0 (MEND list): a Short is known by its upright picture (shorts2._still_size), not only by an "SH" id - the sweep's Short under test carries its
                # EP id, and its offline clip was drawn from the PROMPT instead (frame 1 of its film was not the picture measured before the buy). Long videos'
                # pictures are landscape (STILL_W x STILL_H): as always.
                w, h = S("STILL_W", int), S("STILL_H", int); start = _fake_start(image_path, w, h, path + ".start.jpg")
                try: return _fake_push(path, w, h, start, n)
                finally: os.remove(start)
        return fake_clip(path, S("STILL_W", int), S("STILL_H", int), prompt, n)
    if not image_url:              # v8.9.1 (fix): a missing URL in production used to return the offline TEST clip; now the real picture is sent, or it fails loudly
        if not image_path or not os.path.exists(image_path): raise RuntimeError("no picture to animate (no URL and no file)")
        image_url = _data_uri(image_path)
    if not fal_allowed(): raise RuntimeError("fal credit exhausted")
    explicit = model is not None
    role = "hero" if hero else "living"
    model = model or (S("FAL_HERO_MODEL") if hero else (lr["id"] if lr else S("FAL_LIVING_MODEL")))          # v10: an explicit model only for the bake-off
    if lr is not None and str(lr.get("id")) != str(S("FAL_LIVING_MODEL") or ""):
        log(f"the living model {S('FAL_LIVING_MODEL')} has no row that can be bought (licence, price or status): this clip is bought from {lr['id']}", "WARN", episode)
    if hero and any(str(model).startswith(r) for r in RETIRED_MODELS):
        log(f"video model {model} is retired on fal; using {DEFAULTS['FAL_HERO_MODEL'][0]}", "WARN", episode); model = DEFAULTS["FAL_HERO_MODEL"][0]
    from whatifs import steward as STW
    if not explicit and S("MODEL_STEWARD_ON", bool): model = STW.ensure(role, model)
    if model == STW.CODE_MOTION: return _code_motion(image_path, path)
    try:
        out = _fal_video(model, image_url, image_path, prompt, path, episode, hero, price_usd, seconds, market=hero or lr is not None)
        if (hero or lr is not None) and not explicit and CL.on() and image_path and os.path.exists(image_path):      # v12 V2d: a measured guard - one model's page does not say where its clip's shape comes from
            same, words = CL.shape_ok(out, image_path)
            if not same: raise RuntimeError(f"the clip came back in another shape than its start picture ({words})")
        STW.report_success(model); return out
    except FalUnsettled: raise                               # as for a picture: never a second order while the first may be billed
    except Exception as e:
        if explicit or not S("MODEL_STEWARD_ON", bool): raise
        nxt = STW.report_failure(role, model, e)
        if not nxt or nxt == model: raise
        log(f"retrying with {nxt} after: {str(e)[:120]}", "WARN", episode)
        if nxt == STW.CODE_MOTION: return _code_motion(image_path, path)
        return _fal_video(nxt, image_url, image_path, prompt, path, episode, hero, None, seconds, market=hero or lr is not None)

def _code_motion(image_path, path, sec=5.0):
    """v10.1 (K150): the ₹0 last rung for living stills: a slow push-in on the picture we already own."""
    if not image_path or not os.path.exists(image_path): raise RuntimeError("code motion needs the picture file")
    from whatifs.specials import _portrait_motion
    W, H = S("STILL_W", int), S("STILL_H", int)
    return _portrait_motion(image_path, path, sec, W - W % 2, H - H % 2)

URL_EXT = ".url"           # THIRD PR T9 (TV-e): beside a clip fal made, the address it was fetched from (one line)

def keep_url(path, url):
    """THIRD PR T9 (TV-e): the fal address of a clip just fetched, kept beside it (<clip>.url): clipsound sends that address first, before it uploads
    the clip itself. Never raises (a clip without it is uploaded as before)."""
    try:
        u = str(url or "").strip()
        if u.startswith("https://"):
            with open(str(path) + URL_EXT, "w", encoding="utf-8", newline="\n") as f: f.write(u + "\n")
    except OSError as e: log(f"the fal address of {os.path.basename(str(path))} was not kept ({str(e)[:80]}): its sound uploads the clip", "WARN")

def kept_url(path):
    """THIRD PR T9 (TV-e): the fal address kept beside a clip ('' = none)."""
    try:
        with open(str(path) + URL_EXT, encoding="utf-8") as f: u = f.read().strip()
        return u if u.startswith("https://") else ""
    except OSError: return ""

def _fal_video(model, image_url, image_path, prompt, path, episode, hero, price_usd, seconds=None, market=None):
    market = hero if market is None else market                   # v12 V2d-b: a living clip of the motion ladder is a clip of the market too (its row, its seconds)
    if not image_url:
        image_url = _data_uri(image_path)
    from whatifs import clips as CL
    r = CL.row(model) if (market and CL.on()) else None              # v12 V2d: the request and the price come from the MODEL'S OWN ROW (after a fail-over that is another row than the hero's)
    if r is not None and CL.usd_s(r) is not None:
        n = CL.secs(r, CL.SCENE_S if seconds is None else seconds); args = CL.args(r, image_url, prompt, n)
        usd = CL.usd_s(r) * n if price_usd is None else price_usd
    else:
        n = int(CL.OLD_CLIP_S); args = video_args(model, image_url, prompt, hero)
        usd = price_usd if price_usd is not None else (S("PRICE_KLING_USD", float) if hero else S("PRICE_LIVING_USD", float))
    units = n if (hero or (market and r is not None and CL.usd_s(r) is not None)) else 1
    try: out = fal_buy(usd, model, args, timeout=1500)
    except FalUnsettled as u:                                        # PATCH1 A1 (M4): a job fal took and may bill leaves its row (marked unsettled), then the error goes on
        cost("hero_clip" if hero else "living_clip", "fal", units, usd, episode, basis="unsettled")
        def _settle(u=u):                                            # JOB 19 (4): the same job, asked again - its clip fetched, nothing bought (u bound now)
            o = fal_settle(u, timeout=900)
            url_ = ((o or {}).get("video") or {}).get("url")
            if not url_: return None
            _paid_dl(url_, path); keep_url(path, url_)
            if market and CL.on() and image_path and os.path.exists(image_path):      # the same measured guard as a clip bought now (animate)
                same, words = CL.shape_ok(path, image_path)
                if not same: raise RuntimeError(f"the clip came back in another shape than its start picture ({words})")
            return path
        u.settle = _settle; raise
    if isinstance(out, dict) and (out.get("error") or out.get("error_type") or out.get("errors")):      # A4: a failed job, booked at its price, never "done"
        cost("hero_clip" if hero else "living_clip", "fal", units, usd, episode)
        raise RuntimeError(f"fal failed: the job's result carries an error inside (paid, never used)")
    cost("hero_clip" if hero else "living_clip", "fal", units, usd, episode)      # v8.3: logged before the download; v12 V2d: a clip of the market is logged in SECONDS
    url = (out.get("video") or {}).get("url")
    if not url: raise RuntimeError(f"no video in fal reply: {str(out)[:200]}")
    _paid_dl(url, path); keep_url(path, url)      # THIRD PR T9 (TV-e): its fal address kept - the clip's sound sends it first
    return path

def restyle(video_path, prompt, path, episode, seconds):
    """v12 DRAWN-b (3.5, F-10): ONE restyled copy of a code-made cutaway, bought by the second from the clip market's restyle row (clips.restyle());
    its cost row is written before the download, in seconds. Offline: a stand-in made from the cutaway itself - same length, colour turned. The
    reply is written to path + ".part" and put on `path` only when its shape AND its length are the cutaway's; on any failure the part is removed
    and it raises: the caller keeps the code-made cutaway."""
    import base64, math
    from whatifs import clips as CL
    r = CL.restyle()
    if r is None: raise RuntimeError("no restyle row can be bought")
    n = max(1, int(math.ceil(float(seconds) - 1e-6)))
    if n < int(r.get("min_s") or 1) or n > int(r.get("max_s") or 0): raise RuntimeError(f"a {float(seconds):.1f}-second cutaway is outside the row's clip lengths")
    part = path + ".part"
    try:
        if FAKE:
            cost("restyle_clip", "fal", n, 0.0, episode)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path, "-vf", TC.lead(video_path) + "," + "hue=h=40:s=1.15,format=yuv420p", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast",
                            "-crf", "20", "-f", "mp4", part], check=True, timeout=300)
        else:
            if not fal_allowed(): raise RuntimeError("fal credit exhausted")
            small = path + ".src.mp4"                                 # the source at the row's size, sent as a data URI
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path, "-vf", TC.lead(video_path) + "," + "scale=-2:720", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "23", small],
                           check=True, timeout=300)
            url = "data:video/mp4;base64," + base64.b64encode(open(small, "rb").read()).decode()
            try: out = fal_buy(CL.usd_s(r) * n, r["id"], CL.args(r, url, prompt, n), timeout=1500)
            except FalUnsettled:                                      # PATCH1 A1 (M4): a job fal took and may bill leaves its row (marked unsettled), then the error goes on
                cost("restyle_clip", "fal", n, CL.usd_s(r) * n, episode, basis="unsettled"); raise
            cost("restyle_clip", "fal", n, CL.usd_s(r) * n, episode)      # logged before the download, in seconds
            v = (out.get("video") or {}).get("url")
            if not v: raise RuntimeError(f"no video in fal reply: {str(out)[:200]}")
            _paid_dl(v, part)
        from whatifs.render import probe_dur
        same, words = CL.shape_ok(part, video_path)
        if not same: raise RuntimeError(f"the restyled cutaway came back in another shape ({words})")
        if not (abs(probe_dur(part) - probe_dur(video_path)) <= 0.1): raise RuntimeError("the restyled cutaway came back at another length: it is not played")
        os.replace(part, path)
    except Exception:
        if os.path.exists(part): os.remove(part)
        raise
    return path

# ---------------- free real footage ----------------
def stock(query, path, episode, need_s=None):
    """One clip of free real footage (NASA first, then Pexels) with its RECORD beside the file (whatifs/stock.py: where it came from, how it is credited).
    v12 V2d-b: a clip whose own title names a person is not taken, and neither is one shorter than the line it must cover (`need_s`). None = nothing fit."""
    from whatifs import stock as STK
    need = float(need_s or S("STOCK_MAX_S", float))
    if FAKE:
        fake_clip(path, 1280, 720, query, 6)
        STK.write_record(path, {"provider": "nasa", "id": "offline-" + hashlib.md5(str(query).encode()).hexdigest()[:8], "title": str(query)[:80], "page": "https://images.nasa.gov/",
                                "maker": "", "credit": "NASA", "people": False, "seconds": 6.0}); return path
    for fn in (_nasa, _pexels):
        try:
            rec = fn(query, path, need)
            if rec: STK.write_record(path, dict(rec, people=False, seconds=round(STK.seconds(path), 1))); return path
        except Exception as e: log(f"stock {fn.__name__} failed: {e}", "WARN", episode)
    return None

def _nasa(q, path, need=0.0):
    from whatifs import stock as STK
    r = requests.get("https://images-api.nasa.gov/search", params={"q": q, "media_type": "video"}, timeout=30).json()
    for it in r.get("collection", {}).get("items", [])[:8]:
        d = (it.get("data") or [{}])[0]
        if "copyright" in json.dumps(d).lower(): continue
        if STK.names_person(f"{d.get('title') or ''} {' '.join(map(str, d.get('keywords') or []))} {str(d.get('description') or '')[:200]}"): continue      # v12 V2d-b: no recognisable people
        files = requests.get(it["href"], timeout=30).json()
        mp4 = [f for f in files if f.endswith(".mp4")]
        pick = next((f for f in mp4 if "~medium" in f), None) or next((f for f in mp4 if "~mobile" in f), None) or (mp4[0] if mp4 else None)
        if pick:
            _dl(pick.replace("http://", "https://").replace(" ", "%20"), path)
            if os.path.getsize(path) > 200_000 and STK.seconds(path) >= need:
                nid = str(d.get("nasa_id") or "")
                return {"provider": "nasa", "id": nid or pick.rsplit("/", 1)[-1], "title": str(d.get("title") or "")[:120], "page": f"https://images.nasa.gov/details/{nid}" if nid else pick, "maker": str(d.get("center") or ""), "credit": "NASA"}
    return None

def _pexels(q, path, need=0.0):
    from whatifs import stock as STK
    k = env("PEXELS_KEY")
    if not k: return None
    r = requests.get("https://api.pexels.com/videos/search", params={"query": q, "per_page": 15, "orientation": "landscape"}, headers={"Authorization": k}, timeout=30).json()
    for v in r.get("videos", []):
        if float(v.get("duration") or 0) < need or STK.names_person(v.get("url") or ""): continue      # v12 V2d-b: long enough for its line; its page address spells its title - no recognisable people
        files = sorted([f for f in v.get("video_files", []) if (f.get("width") or 0) >= 1280], key=lambda f: f.get("width") or 0)
        if files:
            _dl(files[0]["link"], path); who = str((v.get("user") or {}).get("name") or "")
            return {"provider": "pexels", "id": str(v.get("id") or ""), "title": str(v.get("url") or "").rstrip("/").rsplit("/", 1)[-1][:120], "page": str(v.get("url") or ""), "maker": who,
                    "credit": f"Video by {who} on Pexels" if who else "Pexels"}
    return None

# ---------------- depth ----------------
_depth = None
def depth_map(img_path):
    """Depth-Anything-V2-Small (Apache-2.0). Falls back to a centre-weighted map."""
    global _depth
    im = Image.open(img_path).convert("RGB")
    if not FAKE and S("PARALLAX_ON", bool):
        try:
            if _depth is None:
                from transformers import pipeline
                _depth = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device=-1)
            d = np.asarray(_depth(im)["depth"].resize(im.size), dtype=np.float32)
            d = (d - d.min()) / (d.max() - d.min() + 1e-6); return d
        except Exception as e:
            note_degraded("flat depth map instead of the depth model"); log(f"depth model unavailable, using simple depth: {e}", "WARN"); _depth = False if _depth is None else _depth
    w, h = im.size; yy, xx = np.mgrid[0:h, 0:w]
    return (1 - np.sqrt(((xx - w / 2) / w) ** 2 + ((yy - h * 0.55) / h) ** 2) * 1.4).clip(0, 1).astype(np.float32)

# ---------------- motion graphics ----------------
def font(size, bold=True):
    want = (["fonts/Anton-Regular.ttf"] if bold else []) + ["fonts/Inter-Bold.ttf"]
    for f in want + ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(f):
            if f != want[0]: _plain_font(want[0], f)                # LONG L6 (G3): a film drawn with a fallback font says so on its record
            ft = ImageFont.truetype(f, size)
            if "Inter" in f:   # the downloaded Inter file is the variable font: select its Bold instance
                try: ft.set_variation_by_name("Bold")
                except Exception:
                    try: ft.set_variation_by_axes([min(size, 32), 700])
                    except Exception: pass
            return ft
    _plain_font(want[0], "the built-in bitmap font")
    return ImageFont.load_default()

LONG_CAPS_MIN_PCT = 4.0      # THIRD PR T7 (C-i): the long video's capital letters are at least this share of the frame's height on every font (the Shorts' floor)
_CAPS = {}

def caps_ratio(bold=True, fnt=None):
    """THIRD PR T7: the capitals' height per pixel of font size of the font that draws here (`fnt`: a sizer px -> font; media.font by default) -
    Anton, Inter or a fallback each has its own (at the old 5 % floor: Anton 3.98 %, Inter 3.61 %, fallbacks 3.52-3.61 % of the height). Measured
    once a process on 'HXEZ' at 200 px; a font that cannot be sized (the bitmap default) counts 0.70."""
    want = (["fonts/Anton-Regular.ttf"] if bold else []) + ["fonts/Inter-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    key = (bool(bold), fnt, next((f for f in want if os.path.exists(f)), None))      # the file font() takes on this machine now (as font() picks it)
    if key not in _CAPS:
        try:
            f = (fnt or font)(200, bold); b = f.getbbox("HXEZ") if getattr(f, "size", None) == 200 else None
            _CAPS[key] = (b[3] - b[1]) / 200.0 if b and b[3] > b[1] else 0.70
        except Exception: _CAPS[key] = 0.70
    return _CAPS[key]

def caps_px(H, bold=True, pct=None, fnt=None):
    """THIRD PR T7: the smallest font size (px) whose capitals are at least `pct` (LONG_CAPS_MIN_PCT) of a frame `H` tall, on the font that draws -
    started from the measured ratio (caps_ratio), then MEASURED at the size itself and grown a pixel at a time until the capitals drawn reach the
    floor (a font's small sizes are hinted to whole pixels: the ratio alone left Anton at 3.98 %). Kept for the process, as caps_ratio."""
    import math
    want = float(LONG_CAPS_MIN_PCT if pct is None else pct) * float(H) / 100.0; r = caps_ratio(bold, fnt)
    key = ("px", float(H), bool(bold), fnt, round(want, 6), r)
    if key not in _CAPS:
        px = max(1, int(math.ceil(want / r - 1e-9)))
        for _ in range(12):
            try:
                f = (fnt or font)(px, bold); b = f.getbbox("HXEZ") if getattr(f, "size", None) == px else None
            except Exception: b = None
            if not b or b[3] - b[1] >= want - 1e-9: break
            px += 1
        _CAPS[key] = px
    return _CAPS[key]

def font_h(H, share, bold=True):
    """THIRD PR T7: the long video's words at `share` of the frame's height, never under the capitals floor (caps_px)."""
    return font(max(int(H * share), caps_px(H, bold)), bold)

def _plain_font(wanted, used):
    """LONG L6 (G3): the house font was not on this machine although its folder was made (the job's download failed): the episode's notes say which
    font drew the text (core.note_degraded, once a kind - the drawing asks for a font many times)."""
    from whatifs import core as _c
    if not os.path.isdir("fonts"): return                       # a machine the house fonts were never fetched to (the unit tests, a laptop): nothing failed
    t = f"plain font: {os.path.basename(wanted)} missing, {os.path.basename(used) if used.startswith(('/', 'fonts')) else used} used"[:90]
    if t not in _c._degraded and len(_c._degraded) < 12: _c.note_degraded(t)

def _fmt(v, unit):
    a = abs(v)
    s = f"{v/1e9:.2f} billion" if a >= 1e9 else f"{v/1e6:.1f} million" if a >= 1e6 else f"{v:,.1f}" if 0 < a < 10 else f"{v:,.0f}"
    return (s + (" " + unit if unit else "")).strip()

def _cut(s, n):
    """A director's text bounded at n characters AT A WORD (open issue 248): the last space inside the bound, never mid-word; a text whose word ends at the
    bound is kept to it. v12 U1 (J 217): a first word longer than the bound (no space to cut at) is never hard-cut - ValueError, and clean_graphic refuses
    the graphic (the shot then becomes a normal still). v12 U1b (finding 6 (c)): the text is stripped FIRST, then measured - a leading space never
    cuts inside the first word nor leaves an empty text. UPDATE2 D7 (Duet 20D finding 13): a number never loses its unit - when the cut would end on a
    number (a word with a digit) and drop the word after it (its unit; not when the word before is its unit: "Day 3", "Second 9"), the text kept is
    the run of whole words inside the bound that holds the number WITH its unit, from as near the start as fits ("After 1 minute" at 12 characters
    is "1 minute", never "After 1"); a number and its unit alone over the bound - ValueError: the graphic is refused, never a bare number."""
    s = str(s if s is not None else "").strip()
    if len(s) <= n: return s
    if s[n] == " ": c = s[:n].rstrip()
    else:
        sp = s[:n].rfind(" ")
        if sp <= 0: raise ValueError(f"a first word longer than {n} characters: refused, never cut mid-word")
        c = s[:sp].rstrip()
    w = s.split(); k = len(c.split())
    if _keeps_unit(w, k): return c
    for a in range(k):                                                   # UPDATE2 D7: the number with its unit, from as near the start as fits
        for b in range(len(w), k, -1):
            t = " ".join(w[a:b])
            if len(t) <= n: return t
    raise ValueError(f"a number and its unit longer than {n} characters: refused, never a number without its unit")

UNIT_FIRST = ("second", "minute", "hour", "day", "night", "week", "month", "year", "decade", "century", "stage", "step", "phase", "level", "part", "round")

def _keeps_unit(w, k):
    """UPDATE2 D7: do the first k of the words w keep their last number with its unit? A number that ends the kept words with a word after it lost its
    unit - unless the word before the number is its unit (UNIT_FIRST, singular or plural: "Day 3", "Year 2050")."""
    if k <= 0 or k >= len(w) or not any(ch.isdigit() for ch in w[k - 1]): return True
    if k < 2: return False
    x = w[k - 2].lower().strip(".,:;")
    return x in UNIT_FIRST or (x.endswith("s") and x[:-1] in UNIT_FIRST)

def clean_graphic(g):
    """Validate a Director graphic. Returns a safe dict (kind counter | timeline | compare) or None when it cannot be drawn (the shot then becomes a normal still)."""
    if not isinstance(g, dict): return None
    kind = str(g.get("kind") or "counter").lower()
    # THIRD PR T7 (the desk's ruling (a)): cut to drawn.BOUND, the one place of the numbers - a cleaned graphic is never over the kit's bound;
    # a compare's unit over the kit's unit_cmp is still refused there: the number card stays
    from whatifs.drawn import BOUND as B
    try:
        if kind == "timeline":
            ev = [{"t": _cut(x.get("t", ""), B["t"]), "text": _cut(x.get("text", ""), B["text"])} for x in (g.get("events") or []) if isinstance(x, dict) and str(x.get("text") or "").strip()][:5]
            return {"kind": "timeline", "label": _cut(g.get("label", ""), B["label"]), "events": ev} if len(ev) >= 2 else None
        if kind == "compare":
            a, b = g.get("a") or {}, g.get("b") or {}
            av, bv = float(a.get("value")), float(b.get("value"))
            if av <= 0 or bv <= 0: return None
            return {"kind": "compare", "label": _cut(g.get("label", ""), B["label"]), "unit": _cut(g.get("unit", ""), B["unit"]),
                    "a": {"name": _cut(a.get("name", "A"), B["name"]), "value": av}, "b": {"name": _cut(b.get("name", "B"), B["name"]), "value": bv}}
        float(g.get("from", 0)); float(g.get("to", 100))
        return dict(g, kind="counter", **({"label": _cut(g["label"], B["label"])} if "label" in g else {}))       # U1b finding 5: its label at a word, like the others
    except Exception: return None

def _wrap(d, text, f, maxw):
    """THIRD PR T7 (the desk's ruling): a number card's text as the fewest lines of at most `maxw` pixels at its OWN size - never shrunk below the
    capitals floor (font_h) - balanced (the narrowest width that keeps that many lines: no one-word last line); a word wider than `maxw` stays whole."""
    words = str(text).split()
    if not words: return [""]
    def lines(w):
        out = []
        for x in words:
            if out and d.textlength(out[-1] + " " + x, font=f) <= w: out[-1] += " " + x
            else: out.append(x)
        return out
    n = len(lines(maxw)); lo, hi = max(d.textlength(x, font=f) for x in words), float(maxw)
    if n == 1 or lo >= hi: return lines(maxw)
    for _ in range(16):
        mid = (lo + hi) / 2
        if len(lines(mid)) <= n: hi = mid
        else: lo = mid
    return lines(hi)

def _adv(f, H, share):
    """THIRD PR T7: the step from one line of a number card to the next - the card's own step at its old size, grown with the font (the floor)."""
    return max(H * share, getattr(f, "size", H * share) * 1.13)

def _event_col(xs, W, gap):
    """THIRD PR T7: the widest column an event's lines may take so that no two events on the same side of the line (every second one) touch, each
    column centred on its dot and kept inside 3-97 % of the width as the text is."""
    def box(px, c): lx = min(max(px - c / 2, W * 0.03), W * 0.97 - c); return lx, lx + c
    lo, hi = W * 0.05, W * 0.84
    if len(xs) < 3: return hi
    for _ in range(24):
        c = (lo + hi) / 2
        if all(box(xs[k], c)[1] + gap <= box(xs[k + 2], c)[0] for k in range(len(xs) - 2)): lo = c
        else: hi = c
    return lo

def _timeline_frame(g, t, W, H, img, d, ov):
    e = 1 - (1 - min(1, t * 1.15)) ** 3; ev = g["events"]; n = len(ev)
    lab = font_h(H, 0.05); big = font_h(H, 0.075); small = font_h(H, 0.04, bold=False)      # THIRD PR T7: never under the capitals floor
    yl = H * 0.14
    for ln in _wrap(d, str(g.get("label", "")).upper(), lab, W * 0.84):                       # THIRD PR T7: a long label takes a second line, never a smaller size
        d.text((W * 0.08, yl), ln, font=lab, fill=(120, 220, 255, 255)); yl += _adv(lab, H, 0.065)
    y = H * 0.55; x0, x1 = W * 0.1, W * 0.9
    d.rectangle([x0, y, x1, y + H * 0.008], fill=(255, 255, 255, 70)); d.rectangle([x0, y, x0 + (x1 - x0) * e, y + H * 0.008], fill=(120, 220, 255, 255))
    xs = [x0 + (x1 - x0) * (k / max(1, n - 1)) for k in range(n)]; col = _event_col(xs, W, W * 0.02)
    for k, x in enumerate(ev):
        px = xs[k]; shown = e * (n - 1) + 0.05 >= k
        if not shown: continue
        d.ellipse([px - H * 0.014, y - H * 0.011, px + H * 0.014, y + H * 0.019], fill=(255, 255, 255, 255))
        tl, xl = _wrap(d, x["t"], big, col), _wrap(d, x["text"], small, col); ab, asm = _adv(big, H, 0.085), _adv(small, H, 0.05)      # THIRD PR T7: an event's
        up = k % 2 == 0; ty = (y - H * 0.19 - (len(tl) - 1) * ab - (len(xl) - 1) * asm) if up else y + H * 0.06                        # lines inside its column,
        bw = max([d.textlength(ln, font=big) for ln in tl] + [d.textlength(ln, font=small) for ln in xl])                              # one block centred on its
        bx = min(max(px - bw / 2, W * 0.03), W * 0.97 - bw)                                                                             # dot, each line centred in
        for ln in tl:                                                                                                                   # it; above the line the
            tw = d.textlength(ln, font=big); d.text((bx + (bw - tw) / 2, ty), ln, font=big, fill=(255, 255, 255, 255)); ty += ab        # block grows upward
        for ln in xl:
            sw = d.textlength(ln, font=small); d.text((bx + (bw - sw) / 2, ty), ln, font=small, fill=(215, 225, 235, 255)); ty += asm

def _compare_frame(g, t, W, H, img, d, ov):
    e = 1 - (1 - min(1, t * 1.2)) ** 3; a, b = g["a"], g["b"]; hi = max(a["value"], b["value"]); lo = min(a["value"], b["value"])
    ratio = hi / lo; logscale = ratio > 20
    def frac(v): return (np.log10(v) - np.log10(lo) + 0.35) / (np.log10(hi) - np.log10(lo) + 0.35) if logscale else v / hi
    lab = font_h(H, 0.05); big = font_h(H, 0.07); small = font_h(H, 0.045, bold=False)      # THIRD PR T7: never under the capitals floor
    yl = H * 0.12
    for ln in _wrap(d, str(g.get("label", "")).upper(), lab, W * 0.84):                       # THIRD PR T7: a long label takes a second line, never a smaller size
        d.text((W * 0.08, yl), ln, font=lab, fill=(120, 220, 255, 255)); yl += _adv(lab, H, 0.065)
    for k, (r, col) in enumerate(((a, (120, 220, 255, 255)), (b, (255, 190, 70, 255)))):
        y = H * (0.35 + 0.26 * k); wmax = W * 0.62 * frac(r["value"]) * e
        d.text((W * 0.1, y - H * 0.075), r["name"].upper(), font=small, fill=(230, 235, 240, 255))
        bb = d.textbbox((0, 0), _fmt(r["value"], g.get("unit", "")), font=big); ink = bb[3] - bb[1]      # THIRD PR T7 (the frames looked at): the bar holds its value's
        bh = max(H * 0.07, ink + 2 * H * 0.008); ty = y + (bh - ink) / 2 - bb[1]                          # words whole, centred in it (dark words inside it never run past it)
        d.rectangle([W * 0.1, y, W * 0.1 + max(4, wmax), y + bh], fill=col)
        vt = _fmt(r["value"] * e, g.get("unit", "")); vw = d.textlength(vt, font=big); vx = W * 0.1 + max(4, wmax) + W * 0.015
        if vx + vw > W * 0.97 and wmax >= vw + W * 0.03: d.text((W * 0.1 + wmax - W * 0.015 - vw, ty), vt, font=big, fill=(8, 12, 18, 255))      # THIRD PR T7: a
        else: d.text((min(vx, W * 0.97 - vw), ty), vt, font=big, fill=(255, 255, 255, 255))          # value too long for the room right of its bar goes inside the bar's end
    if e > 0.9: d.text((W * 0.1, H * 0.86), f"{ratio:,.0f}x" if ratio >= 10 else f"{ratio:.1f}x", font=big, fill=(255, 255, 255, 255))

def graphic_frame(g, t, W, H, bg=None):
    """Counter + gauge bar (default), timeline or compare. Eased. t in 0..1. All drawn by code: a free shot type."""
    if g.get("kind") in ("timeline", "compare"):
        img = bg.copy() if bg is not None else Image.new("RGB", (W, H), (8, 12, 18))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); d.rectangle([0, 0, W, H], fill=(0, 0, 0, 150))
        (_timeline_frame if g["kind"] == "timeline" else _compare_frame)(g, t, W, H, img, d, ov)
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    e = 1 - (1 - min(1, t * 1.25)) ** 3
    img = bg.copy() if bg is not None else Image.new("RGB", (W, H), (8, 12, 18))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rectangle([0, 0, W, H], fill=(0, 0, 0, 140))
    try: a, b = float(g.get("from", 0)), float(g.get("to", 100))
    except Exception: a, b = 0.0, 100.0
    v = a + (b - a) * e
    big = font_h(H, 0.16); small = font_h(H, 0.045, bold=False)      # THIRD PR T7: never under the capitals floor
    txt = _fmt(v, g.get("unit", ""))
    tw = d.textlength(txt, font=big); d.text(((W - tw) / 2, H * 0.34), txt, font=big, fill=(255, 255, 255, 255))
    labs = _wrap(d, str(g.get("label", ""))[:48].upper(), small, W * 0.84); ad = _adv(small, H, 0.055); yl = H * 0.25 - (len(labs) - 1) * ad      # THIRD PR T7: a long
    for ln in labs:                                                                                                                                # label takes a line above,
        lw = d.textlength(ln, font=small); d.text(((W - lw) / 2, yl), ln, font=small, fill=(120, 220, 255, 255)); yl += ad                       # never a smaller size
    x0, x1, y = W * 0.2, W * 0.8, H * 0.62
    d.rectangle([x0, y, x1, y + H * 0.012], fill=(255, 255, 255, 60))
    d.rectangle([x0, y, x0 + (x1 - x0) * e, y + H * 0.012], fill=(120, 220, 255, 255))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

