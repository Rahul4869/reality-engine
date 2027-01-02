"""Instagram 'Case Files' carousel per long episode: six slides from the episode's own stills and show plan. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import glob, json, os, secrets
from whatifs.core import S, log, store, iso, now_utc, parse_iso, env, FAKE, WORK, scrub

W, H = 1080, 1350

def _pick_stills(ep, n=5):
    files = [f for f in glob.glob(os.path.join(WORK, ep, "**", "*"), recursive=True) if f.lower().endswith((".png", ".jpg", ".jpeg"))
             and "thumb" not in os.path.basename(f).lower() and os.path.getsize(f) > 20_000]
    files.sort(key=lambda f: -os.path.getsize(f))
    step = max(1, len(files) // max(1, n)); out = files[::step][:n]
    return out

def _slide(img_path, title, sub, out):
    from PIL import Image, ImageDraw, ImageFilter
    from whatifs.specials import _wrap
    from whatifs.media import font
    im = Image.open(img_path).convert("RGB") if img_path else Image.new("RGB", (W, H), (20, 22, 40))
    r = max(W / im.width, H / im.height); im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1))
    x, y = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((x, y, x + W, y + H))
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d0 = ImageDraw.Draw(shade)
    for i in range(H // 2): d0.line([(0, H - i), (W, H - i)], fill=(0, 0, 0, int(200 * (1 - i / (H / 2)))))
    im = Image.alpha_composite(im.convert("RGBA"), shade).convert("RGB"); d = ImageDraw.Draw(im)
    f1, f2 = font(64), font(40, bold=False); y = int(H * 0.62)
    for txt, f, col in ((title, f1, (255, 214, 0)), (sub, f2, (240, 240, 245))):
        for line in _wrap(d, txt, f, int(W * 0.86))[:4]:
            w = d.textlength(line, font=f); d.text(((W - w) / 2 + 2, y + 2), line, font=f, fill=(0, 0, 0)); d.text(((W - w) / 2, y), line, font=f, fill=col); y += int(f.size * 1.25)
        y += 12
    im.save(out, "JPEG", quality=90); return out

def prepare(ep, plan, title):
    """Production job: make the slides, keep them privately on Drive, record READY. Never raises."""
    if not S("CAROUSEL_ON", bool): return None
    from whatifs import publish as PUB
    if not PUB.meta_ready(): return None                               # v10.1: no slides are made while Instagram is not connected
    try:
        stills = _pick_stills(ep); ex = [x for x in (plan or {}).get("exhibits", []) if isinstance(x, dict)][:4]
        texts = [(f"CASE FILE: {str(title)[:60]}", str((plan or {}).get("charge") or "Reality is on trial")[:120])]
        for i, x in enumerate(ex):
            texts.append((f"EXHIBIT {x.get('id', chr(65 + i))}", str(x.get("what") or "")[:140] + (f"  Grimm: \"{str(x.get('objection'))[:90]}\"" if x.get("objection") else "")))
        texts.append(("THE VERDICT?", "Watch the full trial: link in bio. Take your seat on the jury: follow."))
        os.makedirs(os.path.join(WORK, ep, "carousel"), exist_ok=True); fids = []
        for i, (a, b) in enumerate(texts[:6]):
            p = _slide(stills[i % len(stills)] if stills else None, a, b, os.path.join(WORK, ep, "carousel", f"slide{i + 1}.jpg"))
            fid, _url = PUB.drive_upload(p, f"{ep}_slide{i + 1}.jpg", public=False); fids.append(fid)
        cap = f"{str(title)[:120]}\nCase files from today's trial. Which exhibit convinced you? Send this to your co-juror.\nFull trial: link in bio. AI-assisted visuals; original story."
        store().append("Carousels", [{"ts": iso(), "episode_id": ep, "files": ",".join(fids), "caption": cap[:2000], "status": "READY", "ig_id": ""}])
        return fids
    except Exception as e:
        log(f"carousel not prepared: {scrub(e)[:160]}", "WARN", ep); return None

def _public_url(fid, ep, kind="carousel"):
    """A short-lived public JPEG on the Worker (preferred), else a public Drive link."""
    from whatifs import publish as PUB, publicdoor as DOOR
    DOOR.ask(ep, "R11", None, kind)                                          # T11 of job 26: no public link of a slide without the door
    base, acc, ns, tok = str(S("WORKER_PUBLIC_URL") or "").rstrip("/"), env("CF_ACCOUNT_ID"), env("CF_KV_NAMESPACE_ID"), env("CF_KV_TOKEN")
    if base and acc and ns and tok and not FAKE:
        import requests
        path = os.path.join(WORK, ep, "carousel", f"{fid}.jpg"); os.makedirs(os.path.dirname(path), exist_ok=True)
        PUB.drive_download(fid, path); key = secrets.token_hex(16)
        r = requests.put(f"https://api.cloudflare.com/client/v4/accounts/{acc}/storage/kv/namespaces/{ns}/values/pub:{key}",
                         params={"expiration_ttl": 86400}, headers={"Authorization": f"Bearer {tok}", "Content-Type": "image/jpeg"}, data=open(path, "rb").read(), timeout=60)
        if r.status_code < 300: return f"{base}/pub/{key}.jpg", None
    fid2, url = PUB.drive_upload(os.path.join(WORK, ep, "carousel", f"{fid}.jpg"), f"{fid}.jpg", public=True) if not FAKE else (fid, f"https://example.invalid/{fid}.jpg")
    return url, fid2

# ------------------------------------------------------------------ PICTURE POSTS of the story films (2 Jan 2027, order 1218)
# From every public story long film: four to six near stills cut out of the film itself, few words, the first a question, the last the way to the film; Instagram and Facebook, each through the publish
# door, one film a day and never on the day it went public; free (ffmpeg and Pillow, no model call). One row of tab Carousels a platform (episode_id: the film, and film|fb). Switch PICTURE_POSTS_ON.
STILLS_LEAST, STILLS_MOST, STORY_DAYS = 4, 6, 14


def story_words(title, paper, ig=True):
    """[(large words, small words)] of the slides: the first is a question, the last the way to the film, between them only what the film's own paper says."""
    t = " ".join(str(title or "").split()).rstrip(".!?"); d = paper if isinstance(paper, dict) else {}
    deal = d.get("dare") if isinstance(d.get("dare"), dict) else {}
    mid = [" ".join(str(x).split()) for x in (d.get("mirror"), deal.get("claim"), deal.get("ask")) if isinstance(x, str) and 0 < len(x.split()) <= 14]
    mid = list(dict.fromkeys(mid))[:STILLS_MOST - 2]
    mid += [""] * (STILLS_LEAST - 2 - len(mid))
    last = ("THE WHOLE STORY", f"On YouTube, search: {t}") if ig else ("THE WHOLE STORY", t)
    return [(f"{t}?", ""), *(("", x) for x in mid), last]


def crop_near(im):
    """The 4:5 window of a wide picture that holds the most drawn edges (the people), as near as the picture's height allows."""
    import numpy as np
    w, h = im.size; cw = int(h * W / H)
    if w <= cw: return im
    g = np.asarray(im.convert("L"), float); e = np.abs(np.diff(g, axis=1)).sum(axis=0); c = np.concatenate(([0.0], np.cumsum(e)))
    xs = range(0, w - cw + 1, 8); x = max(xs, key=lambda i: (c[min(i + cw - 1, len(c) - 1)] - c[i], -abs(i - (w - cw) / 2)))
    return im.crop((x, 0, x + cw, h))


def stills(film, n, wd):
    """n pictures of the film, spread over its first four fifths (the end is never given away), each the sharpest of three near its place; each cut to 4:5."""
    import subprocess, numpy as np
    from PIL import Image
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", film], capture_output=True, text=True, timeout=120).stdout.strip())
    out = []; os.makedirs(wd, exist_ok=True)
    for k in range(n):
        at = dur * (0.05 + 0.75 * k / max(1, n - 1)); best = None
        for j, t in enumerate((at, at + 1.0, at + 2.0)):
            p = os.path.join(wd, f"still{k}_{j}.png")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", film, "-frames:v", "1", p], check=True, timeout=300)
            if not os.path.isfile(p): continue
            g = np.asarray(Image.open(p).convert("L"), float); score = float(np.abs(np.diff(g, axis=1)).mean()) * min(1.0, float(g.mean()) / 50.0)
            if best is None or score > best[0]: best = (score, p)
        if not best: raise ValueError(f"no picture at {at:.1f} s of the film")
        im = crop_near(Image.open(best[1]).convert("RGB")); p = os.path.join(wd, f"near{k}.png"); im.save(p); out.append(p)
    return out


def _story_captions(row):
    """(Instagram caption, Facebook text) of a film's picture post: its question and the way to it. Facebook never carries a YouTube link: our own page's film, else its name."""
    from whatifs import release as REL
    fid = str(row.get("id")); t = " ".join(str(row.get("title") or "").split()).rstrip(".!?"); q = f"{t}?"
    fb = f"The full film is on YouTube: {t}"
    for r in REL.records(fid):
        if r.get("kind") == "film" and r.get("platform") == "facebook" and r.get("state") == REL.DONE:
            link = str((REL._js(r.get("sent"), {}) or {}).get("permalink") or "").strip()
            if link.startswith("https://"): fb = f"Full film: {link}"
    return f"{q}\nWhole story on YouTube, search: {t}", f"{q}\n{fb}"


def story_make(row):
    """The slides of one public film, kept privately in Drive, and its two READY rows. Never raises. -> True = made."""
    from whatifs import publish as PUB, seo as SEO
    fid = str(row.get("id"))
    try:
        wd = os.path.join(WORK, fid, "carousel"); os.makedirs(wd, exist_ok=True); film = os.path.join(wd, "film.mp4")
        PUB.drive_download(str(row.get("file") or "").removeprefix("drive:"), film)
        paper = SEO._paper_words(fid) or {}; ig_cap, fb_cap = _story_captions(row); words = story_words(row.get("title"), paper)
        pics = stills(film, len(words), wd); fids = []
        for i, ((a, b), pic) in enumerate(zip(words, pics)):
            p = _slide(pic, a, b, os.path.join(wd, f"slide{i + 1}.jpg"))
            fids.append(PUB.drive_upload(p, f"{fid}_slide{i + 1}.jpg", public=False)[0])
        try: os.remove(film)
        except OSError: pass
        store().append("Carousels", [{"ts": iso(), "episode_id": k, "files": ",".join(fids), "caption": c[:2000], "status": "READY", "ig_id": ""} for k, c in ((fid, ig_cap), (f"{fid}|fb", fb_cap))])
        return True
    except Exception as e:
        log(f"picture post of {fid} not made: {scrub(e)[:160]}", "WARN", fid)
        store().append("Carousels", [{"ts": iso(), "episode_id": fid, "files": "", "caption": "", "status": f"FAILED: {scrub(e)[:120]}", "ig_id": ""}])
        return False


def _films(now):
    from whatifs import shown as SHOWN
    return {str(r.get("id")): (r, t) for r, t in SHOWN.long_films(now)}

def _own_day(rows, now):
    """Has no film had its picture post within the last 20 hours?"""
    return not any((now - t).total_seconds() < 20 * 3600 for r in rows if r.get("status") == "POSTED" and (t := parse_iso(r.get("ts"))))

def owed(now=None):
    """The newest public film whose slides are due and not made yet (its row), or None. Pays nothing, makes nothing."""
    from whatifs import publish as PUB
    if not S("PICTURE_POSTS_ON", bool) or not PUB.meta_ready(): return None
    now = now or now_utc(); rows = store().rows("Carousels"); films = _films(now); have = {str(r.get("episode_id") or "").split("|")[0] for r in rows}
    if not _own_day(rows, now) or any(r.get("status") == "READY" and str(r.get("episode_id") or "").split("|")[0] in films for r in rows): return None
    return next((r for fid, (r, t) in films.items() if fid not in have and 24 * 3600 <= (now - t).total_seconds() <= STORY_DAYS * 86400 and str(r.get("file") or "")), None)      # newest first

def make_owed(now=None):
    """In a job that has ffmpeg (cli: special --kind judge): the slides that are due are cut; the tick posts them. Never raises. True = made."""
    from whatifs import judgejob as JJ
    try: r = owed(now) if JJ.can_look() else None; return bool(r and story_make(r))
    except Exception as e: log(f"picture post: not made in this job: {scrub(e)[:160]}", "WARN"); return False

def story_tick(now=None):
    """Every tick: at most one film's picture post a day, of the newest public film that has none, from the day after it went public on. Returns the film's id, else None."""
    from whatifs import publish as PUB, publicdoor as DOOR, judgejob as JJ
    if not S("PICTURE_POSTS_ON", bool) or not PUB.meta_ready(): return None
    now = now or now_utc(); rows = store().rows("Carousels"); films = _films(now)
    ready = [r for r in rows if r.get("status") == "READY" and str(r.get("episode_id") or "").split("|")[0] in films]      # a story film's rows alone, and only while it is public
    if not _own_day(rows, now): return None      # its own day
    if not ready:
        if not JJ.can_look() or not (r := owed(now)): return None      # the tick's machine has no ffmpeg to cut the slides with: judgejob.start sends for the job that has it (make_owed), a try here would only write FAILED
        if not story_make(r): return None
        ready = [x for x in store().rows("Carousels") if x.get("status") == "READY" and str(x.get("episode_id")).split("|")[0] == str(r.get("id"))]
    if not ready: return None
    fid = str(ready[0]["episode_id"]).split("|")[0]
    ok, why = DOOR.may_go_public(fid, "R11", None, "bait", now)      # the publish door's question for a post that leads to a long film: that film is public, not refused, no sample
    if ok and DOOR.verdict(fid)[0] == "fail": ok, why = False, "the film judge said fail"
    if not ok: log(f"picture post of {fid} not sent: {why}", "WARN", fid); return None
    for row in [r for r in ready if str(r["episode_id"]).split("|")[0] == fid]:
        _story_send(row, now)
    return fid


def _story_send(row, now):
    """One platform's post of the READY slides. Never raises."""
    from whatifs import meta_keys as MK, publish as PUB
    key = str(row["episode_id"]); fid = key.split("|")[0]; where = "facebook" if key.endswith("|fb") else "instagram"; st = store()
    if not S("IG_USER_ID" if where == "instagram" else "FB_PAGE_ID") and not FAKE: return
    if MK.dead(MK.PAGE, platform=where): return
    def mark(status, mid=""): st.update("Carousels", "episode_id", key, {"status": status, "ig_id": str(mid), "ts": iso(now)})
    if FAKE: mark("POSTED", f"FAKE_{where.upper()}"); return
    from whatifs import publicdoor as DOOR
    ok, why = DOOR.may_go_public(fid, "R11", None, "bait", now)      # asked again right before the send: the door stands in the function that posts
    if not ok: log(f"picture post of {fid} not sent: {why}", "WARN", fid); return
    import requests
    opened = []
    try:
        urls = []
        for f in [x for x in str(row.get("files") or "").split(",") if x][:STILLS_MOST]:
            url, opened_fid = _public_url(f, fid, kind="bait")
            if opened_fid: opened.append(opened_fid)
            urls.append(url)
        if where == "instagram":
            ig = S("IG_USER_ID"); kids = []
            for url in urls:
                c = requests.post(PUB.gv() + f"{ig}/media", headers=PUB.MH(), data={"image_url": url, "is_carousel_item": "true"}, timeout=60).json()
                MK.check_reply(c)
                if "id" not in c: raise RuntimeError(f"carousel item: {str(c)[:160]}")
                kids.append(c["id"])
            data = {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": row.get("caption", "")}
            if S("META_AI_LABEL_ON", bool): data["is_ai_generated"] = "true"
            p = requests.post(PUB.gv() + f"{ig}/media", headers=PUB.MH(), data=data, timeout=60).json()
            MK.check_reply(p)
            if "id" not in p: raise RuntimeError(f"carousel parent: {str(p)[:160]}")
            mark("POSTED", PUB._ig_finish(ig, p["id"]))
        else:
            page = S("FB_PAGE_ID"); ids = []
            for url in urls:
                c = requests.post(PUB.gv() + f"{page}/photos", headers=PUB.MH(), data={"url": url, "published": "false"}, timeout=60).json()
                MK.check_reply(c)
                if "id" not in c: raise RuntimeError(f"photo: {str(c)[:160]}")
                ids.append(c["id"])
            data = {"message": row.get("caption", ""), **{f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(ids)}}
            p = requests.post(PUB.gv() + f"{page}/feed", headers=PUB.MH(), data=data, timeout=60).json()
            MK.check_reply(p)
            if "id" not in p: raise RuntimeError(f"page post: {str(p)[:160]}")
            mark("POSTED", p["id"])
    except MK.Rejected:
        MK.mark_dead(MK.PAGE, platform=where)      # the row stays READY for the next good key
    except Exception as e:
        mark(f"FAILED: {scrub(e)[:120]}"); log(f"picture post on {where} not posted: {scrub(e)[:160]}", "WARN", fid)
    finally:
        for f in opened:
            try: PUB.drive_private(f)
            except Exception: pass


def resume():
    from whatifs import release as REL, storyshort as STY
    from whatifs.manage import paused
    if not paused():
        try: story_tick()
        except Exception as e: log(f"the picture posts of the story films were left for the next tick: {scrub(e)[:160]}", "WARN")
    if not S("CAROUSEL_ON", bool) or STY.on() or paused():      # the "Case Files" carousels are of the old show
        return
    for row in store().rows("Carousels"):
        if row.get("status") == REL.CAROUSEL_WAIT:
            post(row["episode_id"], resuming=True)


def post(ep, resuming=False):
    """Release job: publish the READY carousel of this episode (at most CAROUSEL_PER_WEEK). Never raises."""
    from whatifs import storyshort as STY
    if not S("CAROUSEL_ON", bool) or STY.on(): return None      # STY.on: no old "Case Files" row goes out beside the stories
    from whatifs import meta_keys as MK, publish as PUB, release as REL
    if not PUB.meta_ready(): return None
    st = store()
    if not MK.dead(MK.PAGE):
        REL._trim_meta_backlog(now_utc())
    status = REL.CAROUSEL_WAIT if resuming else "READY"
    row = next((r for r in st.rows("Carousels")
                if r.get("episode_id") == ep and r.get("status") == status), None)
    if not row: return None
    if MK.dead(MK.PAGE, platform="instagram"):
        if row.get("status") != REL.CAROUSEL_WAIT:
            st.update("Carousels", "episode_id", ep, {"status": REL.CAROUSEL_WAIT})
        return None
    week = [r for r in st.rows("Carousels") if r.get("status") == "POSTED" and parse_iso(r.get("ts")) and (now_utc() - parse_iso(r.get("ts"))).days < 7]
    if len(week) >= S("CAROUSEL_PER_WEEK", int):
        if row.get("status") == "READY":
            st.update("Carousels", "episode_id", ep, {"status": "SKIPPED (weekly cap)"})
        return None
    from whatifs import publicdoor as DOOR
    ok, why = DOOR.may_go_public(ep, "R11", None, "carousel")             # T11 of job 26 (R11): the long video's verdict, and the long itself public, before any send
    if not ok: log(f"carousel of {ep} not sent: {why}", "WARN", ep); return None
    if FAKE:
        st.update("Carousels", "episode_id", ep, {"status": "POSTED", "ig_id": "FAKE_CAROUSEL"}); return "FAKE_CAROUSEL"
    import requests
    opened = []
    try:
        ig = S("IG_USER_ID"); kids = []
        for fid in [x for x in str(row.get("files") or "").split(",") if x][:20]:
            url, opened_fid = _public_url(fid, ep)
            if opened_fid: opened.append(opened_fid)
            c = requests.post(PUB.gv() + f"{ig}/media", headers=PUB.MH(), data={"image_url": url, "is_carousel_item": "true"}, timeout=60).json()
            MK.check_reply(c)
            if "id" not in c: raise RuntimeError(f"carousel item: {str(c)[:160]}")
            kids.append(c["id"])
        data = {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": row.get("caption", "")}
        if S("META_AI_LABEL_ON", bool): data["is_ai_generated"] = "true"      # the parent only (children error)
        p = requests.post(PUB.gv() + f"{ig}/media", headers=PUB.MH(), data=data, timeout=60).json()
        MK.check_reply(p)
        if "id" not in p: raise RuntimeError(f"carousel parent: {str(p)[:160]}")
        mid = PUB._ig_finish(ig, p["id"])
        st.update("Carousels", "episode_id", ep, {"status": "POSTED", "ig_id": str(mid)}); return mid
    except MK.Rejected:
        MK.mark_dead(MK.PAGE, platform="instagram")      # job 107 (2): a carousel is Instagram's call
        st.update("Carousels", "episode_id", ep, {"status": REL.CAROUSEL_WAIT})
        return None
    except Exception as e:
        st.update("Carousels", "episode_id", ep, {"status": f"FAILED: {scrub(e)[:120]}"}); log(f"carousel not posted: {scrub(e)[:160]}", "WARN", ep); return None
    finally:
        for f in opened:
            try: PUB.drive_private(f)
            except Exception: pass
