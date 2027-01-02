"""The owner's part of putting a video on YouTube, in one place: which video waits for him, what the page's "Post this" shows of it (the snapshot's key `post`) and the words his message carries. See docs/CURRENT/SYSTEM.md."""
# An addition only: nothing here ever stops or holds back a film. A part that cannot be made is left out.
# THE ONE PLACE of a card's words: what a film needs beyond its own rows is kept once on tab Stories (kind postpage), by `keep` alone: desc, titles, covers {key: drive ref}, at (a Short's or a draft's hour), up + up_at (the video it was found as).
from __future__ import annotations
import datetime as dt, hashlib, json, os, re

from whatifs.core import S, log, store, iso, now_utc, parse_iso, scrub

KIND = "postpage"
SEP = "----------"                          # the thin line of his message: above it the page's link, below it what he needs when the page does not open
BELOW = "If the page does not open:"
UP_H = 24                                   # "It is up" stands so long
ANSWERS_MOST, ANSWERS_D = 3, 14      # ready answers to comments on the page, of videos that came up in so many days
NEXT_MOST = 3
DRIVE = "https://drive.google.com/uc?export=download&id="

def _now_clock(at): from whatifs import notify as NT; return f"{at.astimezone(NT.IST):%H:%M}"

def _paused():
    from whatifs.manage import paused
    return paused()

def schedule(at, now=None):
    """What he picks for a film that goes up as public: "Schedule 21:45" while its hour is ahead, else "Public" (no hour is true in a pause)."""
    t = parse_iso(at)
    return f"Schedule {_now_clock(t)}" if t and t > (now or now_utc()) and not _paused() else "Public"

def view_link(ref): return f"https://drive.google.com/file/d/{str(ref or '').removeprefix('drive:')}/view"

def download(ref):
    ref = str(ref or "").removeprefix("drive:")
    return DRIVE + ref if ref else ""

def thumb_id(fid):
    """The id the Worker serves this film's pictures under: its own where the Worker knows the form, else one made from it ("DRAFT9...": no dated id begins with 9)."""
    from whatifs import dash as DS
    fid = str(fid)
    return fid if DS.THUMB_RX.match(fid) else f"DRAFT9{int(hashlib.sha256(fid.encode()).hexdigest(), 16) % 10**13:013d}"

# ------------------------------------------------------------------ what is kept of one film
def kept(fid):
    from whatifs import storyshort as ST
    r = next((r for r in ST.rows(KIND) if r.get("id") == f"{fid}|post"), None)
    try: v = json.loads((r or {}).get("json") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def keep(fid, **more):
    from whatifs import setplan as SPL
    SPL._row(KIND, f"{fid}|post", json=SPL._js({**kept(fid), **more}))

def found(fid, vid, now=None):
    """A video of his is on the channel: the page says "It is up" for UP_H hours. Never raises."""
    try:
        if kept(fid).get("up") != str(vid): keep(fid, up=str(vid), up_at=iso(now or now_utc()))      # once: its day counts from the first sight
    except Exception as x: log(f"the page was not told that {fid} is up: {scrub(x)[:120]}", "WARN", str(fid))

def give_hour(row, now=None, at=""):
    """The hour a card and the page name for a Short or a draft, written down once: `at` where the sender knows it (a long draft), else for a Short the first full hour, an hour away at least, at which the queue itself would let it out
    (release._near, _same_day) and that stands apart from the hours the other waiting Shorts were given. "" = none within four days, or it could not be read: the card names no hour."""
    fid = str(row.get("id") or ""); now = now or now_utc()
    try:
        if at: at = at if isinstance(at, str) else iso(at); keep(fid, at=at); return at
        if (was := parse_iso(kept(fid).get("at"))) and was > now: return iso(was)
        if row.get("kind") != "short": return ""
        from whatifs import comicfilm as CF, release as REL, scenecut as SC
        rows = [r for r in store().rows("Specials") if r.get("kind") == "short" and str(r.get("id")) != fid and not str(r.get("yt_id") or "").strip() and not str(r.get("status") or "").startswith(("HELD", "FILE_HELD", "POSTED"))]
        given = [(str(r["id"]), t, SC.scene_of(r)) for r in rows if (t := parse_iso(kept(r["id"]).get("at"))) and t > now]; film = SC.scene_of(row); day = lambda t: t.astimezone(dt.timezone(dt.timedelta(hours=5.5))).date()
        hours = CF.hours(); films = [x for r in CF.waiting_by_hand() if (x := parse_iso(hours.get(str(r["id"]))))]; apart = lambda a, b, h: abs((a - b).total_seconds()) >= h * 3600; gap = REL._scene_gap(fid, now); most = S("SHORTS_DAY_MOST", int)
        far, h = S("LONG_SHORT_GAP_H", float), S("PUBLIC_GAP_H", float); t = now.replace(minute=0, second=0, microsecond=0) + dt.timedelta(hours=2)
        for _ in range(96):
            same = [f for _i, g, f in given if day(g) == day(t)]
            if len(same) < most and not (film and film in same) and all(apart(t, g, gap(i, h)) for i, g, _f in given) and all(apart(t, x, far) for x in films) and not REL._near(fid, t) and not REL._same_day(fid, t): keep(fid, at=iso(t)); return iso(t)
            t += dt.timedelta(hours=1)
    except Exception as x: log(f"no hour was found for the card of {fid}: {scrub(x)[:120]}", "WARN", fid)
    return ""

def picture(row):
    """The film's cover where the page asks for it (one write of a small picture). Never raises."""
    from whatifs import dash as DS, publish as PUB
    from whatifs.core import WORK
    fid = str(row.get("id") or "")
    try:
        if str(row.get("cover") or "").startswith("drive:"):
            wd = os.path.join(WORK, f"{fid}_post"); os.makedirs(wd, exist_ok=True); DS.put_thumb(thumb_id(fid), PUB.drive_download(row["cover"][6:], os.path.join(wd, "cover_a.jpg")), "A")
    except Exception as x: log(f"{fid}: the page shows it without its cover: {scrub(x)[:120]}", "WARN", fid)

# ------------------------------------------------------------------ his message
def card(head, title, at, film, chips, more=()):
    """The words of a card about a video to put on YouTube. The page's link and the long description are put in when it is sent (full): a card holds 1,500 characters and the snapshot never carries the page's address."""
    from whatifs import notify as NT
    hour = [f"Goes public {NT.his_time(at)} (India time)"] if parse_iso(at) else []      # notify.no_hour's own form: a pause takes the hour off
    return "\n".join([head, title, *hour, SEP, BELOW, film, title, ", ".join(chips), *more, "Tap Done once it is up."])

def cover_ref(row):
    """The cover he puts on himself, for nothing is written to a film he put up: every long film's, a Short's only while the cell SHORT_THUMB_ON says that Shorts get one."""
    c = str(row.get("cover") or ""); return c if c.startswith("drive:") and (row.get("kind") != "short" or S("SHORT_THUMB_ON", bool)) else ""

def by_hand_lines(row):
    """What stands on every card of a film a person puts up as it shall be."""
    c = cover_ref(row); return ["Never leave it Private.", *([f"Cover{', where YouTube offers one' if row.get('kind') == 'short' else ''}: {view_link(c)}"] if c else [])]

def is_card(row): return row.get("kind") == "post_film" and f"\n{SEP}\n" in str(row.get("text") or "")

def page_url():
    u = str(S("DASH_PAGE_URL") or "").strip()
    return u if re.fullmatch(r"https://[^\s<>\"']+", u) else ""

def _fid(row): return str(row.get("dedupe_key") or "").removeprefix("special|").removeprefix("draft|")

def desc_of(fid, row=None):
    """The description he pastes: what was kept for a long film, a Short's own words (free: built by code from its row); "" = none."""
    got = str(kept(fid).get("desc") or "")
    if got: return got
    try:
        from whatifs import release as REL
        row = row or next((r for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None)
        if not row or row.get("kind") != "short": return ""
        return REL.want_youtube(REL.texts(row))[0]["snippet"]["description"]
    except Exception as x: log(f"the description of {fid} could not be made for the page: {scrub(x)[:120]}", "WARN", str(fid)); return ""

def full(row, desc=True):
    """A card's words as they are sent: above the line the one link to the page; below it, with `desc`, the description after the title. Any other row: its text."""
    text = str(row.get("text") or "")
    if not is_card(row): return text
    head, tail = text.split(f"\n{SEP}\n", 1); head = head.split("\n"); tail = tail.split("\n"); url = page_url()
    head.append(f"Everything is ready here: {url}" if url else "Everything is ready on your dashboard, under Post this.")
    try:
        others = sum(1 for c in store().rows("Owner_Actions") if c.get("kind") == "post_film" and c.get("status") in ("OPEN", "QUEUED") and c.get("dedupe_key") != row.get("dedupe_key"))
        if others: head.append(f"{others} more {'waits' if others == 1 else 'wait'} after it.")
    except Exception: pass
    if desc and len(tail) > 2 and not any(x.startswith("Description:") for x in tail) and (d := desc_of(_fid(row))): tail[3:3] = [d]
    return "\n".join([*head, SEP, *tail])

def chat_extra(row):
    """The description as a WhatsApp message of its own, after the card (a card with buttons holds 1,024 characters); "" for any other row."""
    if not is_card(row) or any(x.startswith("Description:") for x in str(row.get("text")).split("\n")): return ""
    return desc_of(_fid(row))

def mail_html(row, answers):
    """The e-mail of a card: the page's link is its one button, a thin line, then each thing alone on its line."""
    from html import escape
    head, tail = full(row).split(f"\n{SEP}\n", 1); url = page_url(); head = head.split("\n")
    lines = lambda x: "<br>".join(escape(v, quote=False) for v in x)
    if url:
        head = [x for x in head if not x.startswith("Everything is ready here:")]
        top = f"<p>{lines(head)}</p><p data-buttons='1'></p><a data-b='1' href='{escape(url)}'>Everything is ready here</a>"
        end = f"<p>{answers}</p>" if answers else ""
    else: top = f"<p>{lines(head)}</p>"; end = f"<p data-answers='1'>{answers}</p>" if answers else ""
    return f"{top}<hr><p><br>{lines(tail.split(chr(10)))}</p>{end}"

# ------------------------------------------------------------------ the page
def _cards():
    return {_fid(c): c for c in store().rows("Owner_Actions") if c.get("kind") == "post_film" and str(c.get("dedupe_key") or "").startswith(("special|", "draft|"))}

def waiting(now=None):
    """The videos that wait for him, the one whose hour is next first (one without an hour after those with one, the oldest first)."""
    from whatifs import comicfilm as CF, handback as HB, makingof as MK, shorts2 as SH
    cards = _cards(); hands = CF.hand_records(); hours = CF.hours(); rest = _paused(); out = []
    for r in store().rows("Specials"):
        kind = r.get("kind")
        if kind not in ("short", "setfilm", MK.KIND): continue
        fid = str(r.get("id") or ""); s = str(r.get("status") or ""); h = hands.get(fid) or {}; c = cards.get(fid) or {}
        yt = str(r.get("yt_id") or "").strip()
        draft = bool(yt) and not s.startswith(("HELD", "FILE_HELD")) and HB.is_draft(fid, "long" if kind == "setfilm" else "short")      # a private draft waits for his Publish (handback keeps which, for both kinds)
        if kind == MK.KIND:      # the making-of has its card and its own note, no record of a hand-over
            if yt or s != MK.MADE or not MK._note(r).get("hand_at") or HB.program("long"): continue
            h = {"word": "public", "file": r.get("file"), "state": "wait"}
        elif not draft:
            if yt or s.startswith("HELD") or h.get("state") in ("program", "done", "found"): continue
            if not (c or h.get("state") == "wait") or s != SH.HAND_WAITS and c.get("status") not in ("OPEN", "QUEUED"): continue      # a late long film keeps its status while its card asks him
        at = "" if rest or kind == "setfilm" and not (h or draft) else str(hours.get(fid) or h.get("at") or kept(fid).get("at") or "")      # a film whose upload by code failed (release.by_phone) has none: it goes up at once
        out.append({"row": r, "hand": h, "card": c, "draft": yt if draft else "", "at": at, "since": str(r.get("made") or r.get("ts") or "")})
    return sorted(out, key=lambda x: (not x["at"], x["at"] or x["since"]))

def _clean(text):
    """The words he copies go out exactly; only a secret of the machine's own would be taken out (core.scrub's patterns would rewrite ordinary words such as "Key ...")."""
    from whatifs.core import _SECRET_ENVS
    for n in _SECRET_ENVS:
        v = os.environ.get(n, "")
        if v and len(v) >= 8: text = text.replace(v, "***")
    return text

def _video(x, now):
    from whatifs import comicfilm as CF, release as REL, shorts2 as SH
    r, h, c = x["row"], x["hand"], x["card"]; fid = str(r["id"]); short = r.get("kind") == "short"; tid = thumb_id(fid)
    v = {"id": fid, "short": short, "title": _clean(SH._hand_title(r)), "at": x["at"], "pic": f"api/thumb/{tid}/A", "card": str(c.get("id") or ""), "said": c.get("answer") == "OK"}
    if x["draft"]:
        press = schedule(x["at"], now)
        v.update(draft=f"https://studio.youtube.com/video/{x['draft']}/edit", chips=["Publish" if press == "Public" else press])
        return v
    k = kept(fid); v["film"] = download(h.get("file") or r.get("file"))
    v["chips"] = SH.chips(r, now) if short else CF.chips(r, h, now) if h else REL.phone_chips(r)
    if ref := cover_ref(r): v["cover"] = download(ref)
    if d := desc_of(fid, r): v["desc"] = _clean(d)
    if t := [_clean(str(t)) for t in k.get("titles") or [] if t and str(t) != v["title"]][:2]: v["titles"] = t
    if c2 := [{"key": key, "pic": f"api/thumb/{tid}/{key}", "cover": download(ref)} for key, ref in sorted((k.get("covers") or {}).items()) if key in ("B", "C") and ref][:2]: v["covers"] = c2
    if short or not h: v["comment"] = _clean(SH._hand_comment(r))      # the one step of theirs that has a text of its own: the first comment
    return v

def _next(films, now):
    """What comes after it, at most NEXT_MOST short lines: no title, no id."""
    from whatifs import scenecut as SC
    first = films[0]["row"]; long_ = first.get("kind") == "setfilm"; lid = str(first["id"]) if long_ else SC.scene_of(first); out = []
    listed = {str(x["row"]["id"]) for x in films}
    if long_ and any(r.get("kind") == "short" and SC.scene_of(r) == lid and str(r.get("id")) not in listed and not str(r.get("yt_id") or "").strip() and not str(r.get("status") or "").startswith(("HELD", "FILE_HELD")) for r in store().rows("Specials")):
        out.append({"what": "a Short from this film", "at": ""})
    for x in films[1:]:
        r = x["row"]
        what = "a long film" if r.get("kind") == "setfilm" else "the film of how one was made" if r.get("kind") == "making" else "a Short from this film" if lid and SC.scene_of(r) == lid else "a Short"
        out.append({"what": what, "at": x["at"]})
    return out[:NEXT_MOST]

def _up(now):
    from whatifs import storyshort as ST
    got = []
    for r in ST.rows(KIND):
        try: d = json.loads(r.get("json") or "{}")
        except ValueError: continue
        if d.get("up") and (t := parse_iso(d.get("up_at"))) and dt.timedelta(0) <= now - t < dt.timedelta(hours=UP_H): got.append((t, d["up"]))
    return {"link": f"https://youtu.be/{max(got)[1]}"} if got else None

def _answers(now):
    """Answers to comments that stand ready and that no program sends (community keeps them on the video's row: key answers, [{who, said, answer}]): the newest videos' first, ANSWERS_MOST in all, of videos found on the channel in the last ANSWERS_D days."""
    from whatifs import storyshort as ST
    got = []
    for r in ST.rows(KIND):
        try: d = json.loads(r.get("json") or "{}")
        except ValueError: continue
        t = parse_iso(d.get("up_at"))
        if not d.get("up") or not t or not dt.timedelta(0) <= now - t < dt.timedelta(days=ANSWERS_D): continue
        got += [(t, {"who": _clean(str(a.get("who") or "")), "said": _clean(str(a.get("said") or "")), "answer": _clean(str(a["answer"])), "link": f"https://youtu.be/{d['up']}"}) for a in d.get("answers") or [] if isinstance(a, dict) and a.get("answer")]
    return [a for _t, a in sorted(got, key=lambda x: x[0], reverse=True)[:ANSWERS_MOST]]

# ------------------------------------------------------------------ the hand list (2 Jan 2027)
HAND_DAYS, HAND_FILMS = 7, 2      # a public long film's block stands so long, the newest so many
HAND_HEAD = "Three minutes by hand, in this order"

def _hand_steps(r, now):
    """What only a person can do for one public long film, in the order of doing: [{do, link?, copy?}]. What the program did itself (the playlist) is not listed."""
    from whatifs import comicidea as CI, ladder as LAD, scenecut as SC, seo as SEO, digests as DG
    fid, vid = str(r["id"]), str(r.get("yt_id")); title = _clean(" ".join(str(r.get("title") or "").split())); link = f"https://youtu.be/{vid}"; edit = f"https://studio.youtube.com/video/{vid}/edit"
    k = kept(fid); out = []; paper = next((d for x, d in CI.newest(CI.REC) if x.get("id") == fid), None) or {}
    def step(do, **more): out.append({"do": do, **{a: b for a, b in more.items() if b}})
    two = [str(t) for t in k.get("titles") or [] if t and str(t) != title]; cover = download((k.get("covers") or {}).get("B"))
    if two or cover: step("Studio, Test & compare: add cover 2 and title 2." if two and cover else "Studio, Test & compare: add " + ("cover 2." if cover else "title 2."), link=cover or edit, copy=_clean(two[0]) if two else "")
    if not any(x.get("stage") == SEO.LONG_STAGE and str(x.get("episode_id")) == fid and x.get("status") == "added" for x in store().rows("Feature_Ledger")):
        step(f"Put it in the playlist '{SEO.LONG_LIST[0]}'.", link=edit)
    try: pin = LAD._long_question(r)
    except Exception as x: log(f"{fid}: no pinned comment for the hand list: {scrub(x)[:120]}", "WARN", fid); pin = ""
    if pin: step("Comment with this and pin it.", link=link, copy=_clean(pin))
    for s in [s for s in store().rows("Specials") if s.get("kind") == "short" and SC.scene_of(s) == fid and str(s.get("yt_id") or "").strip()]:
        step("On this Short set Related video to the film.", link=f"https://studio.youtube.com/video/{s['yt_id']}/edit")
    step("Add the end screen: best for viewer, the playlist, Subscribe.", link=edit)
    step("Studio, Languages: publish the automatic dubs it offers.", link=f"https://studio.youtube.com/video/{vid}/translations")
    step("Share it to your Instagram story.", link=link)
    step("Share it in one group.", copy=_clean(f"{title}\n{link}"))
    deal = paper.get("dare") if isinstance(paper.get("dare"), dict) else {}
    ask = " ".join(str(deal.get("ask") or "").split())
    step("Share it in a second group.", copy=_clean(f"{ask or 'What would you do here?'}\n{link}"))
    got = [a for a in k.get("answers") or [] if isinstance(a, dict) and a.get("answer")][:2]
    for a in got: step(f"Answer {_clean(str(a.get('who') or 'this comment'))}.", link=link, copy=_clean(str(a["answer"])))
    if not got: step("Answer two comments, each with one line.", link=link)
    post = DG.community_post(now); q = post.split("\n")[-1] if post else ""
    if q:
        answers = [" ".join(str(deal.get(x) or "").split()) for x in ("a", "b")]
        step("Once a week: a community post with a two-answer poll." + (f" Answers: {answers[0]} / {answers[1]}" if all(answers) else ""), link="https://www.youtube.com/", copy=_clean(q))
    return out

def hand_list(now=None):
    """[{id, title, head, steps}] of the newest public long films: one block a film."""
    from whatifs import shown as SHOWN
    now = now or now_utc(); out = []
    if not S("HAND_LIST_ON", bool): return out
    for r, t in SHOWN.long_films(now):
        if not str(r.get("yt_id") or "").strip() or now - t > dt.timedelta(days=HAND_DAYS): continue
        out.append({"id": str(r["id"]), "title": _clean(" ".join(str(r.get("title") or "").split())), "head": HAND_HEAD, "steps": _hand_steps(r, now)})
        if len(out) >= HAND_FILMS: break
    return out

def snapshot(now=None):
    """The snapshot's key `post`: {video, next, left, until, cards, up, answers, hand}; None = nothing waits, nothing was found in the last day and no answer stands ready."""
    now = now or now_utc(); out = {}
    if up := _up(now): out["up"] = up
    try:
        if said := _answers(now): out["answers"] = said
    except Exception as x: log(f"the page's 'answers' line was left out: {scrub(x)[:120]}", "WARN")
    try:
        if todo := hand_list(now): out["hand"] = todo
    except Exception as x: log(f"the page's hand list was left out: {scrub(x)[:120]}", "WARN")
    if films := waiting(now):
        out["video"] = _video(films[0], now)
        out["cards"] = [str(x["card"]["id"]) for x in films if x["card"].get("id")]
        for key, make in (("next", lambda: _next(films, now)), ("left", _left), ("until", lambda: _until(now))):
            try:
                if v := make(): out[key] = v
            except Exception as x: log(f"the page's '{key}' line was left out: {scrub(x)[:120]}", "WARN")
    return out or None

def _until(now):
    from whatifs import handback as HB
    return HB.until(now)

def _left():
    from whatifs import handback as HB
    return HB.left()
