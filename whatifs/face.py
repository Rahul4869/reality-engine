"""The five answers of his dashboard's first screen and of the Sunday message: what went up, who stays, what comes next, the month's rupees, what it learned. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027, his item 1882 (fewer messages, a better dashboard). One function an answer, every figure with its source and the hour it was read. The first screen (dash.build_snapshot, field `home`) and the Sunday
# message (digests.week_text) are both written from them, so the two can never say different things. Reads rows and cells only: no model call, no cost, never raises through `home`.
from __future__ import annotations
import datetime as dt, re
from whatifs.core import S, log, store, now_utc, parse_iso, iso, scrub, safe_rows

NEWEST, LEARNED_MOST, STAY_DAYS = 3, 5, 28
STAGES = {      # the steps of a film in the making (comicfilm), in his words, in their order
    "writing": "its story is being written", "ordered": "its story is being written", "ready": "its story is written", "speaking": "its voice is being spoken", "spoken": "its voice is ready", "script": "its story is being read and mended",
    "door": "its story is being checked", "check": "its story is being checked", "voice": "its voice is being spoken", "pictures": "its pictures are being painted", "scenes": "its scenes are being brought to life", "sound": "its sound is being mixed"}
ROAD = (("story", ("writing", "ordered", "ready", "script", "door", "check")), ("voice", ("speaking", "spoken", "voice")), ("pictures", ("pictures",)), ("scenes", ("scenes",)), ("sound", ("sound",)), ("out", ()))
GROUPS = (("Moving scenes", ("hero_clip", "clip_h3", "clip_heygen", "clip_omni", "clip_kling", "kling", "clip")), ("Pictures", ("image", "pic_", "still", "flux", "fal_img", "thumb", "faces")), ("Music and sounds", ("clip_sound", "music", "eleven_sound", "sfx")),
          ("Voices", ("eleven", "voice", "gemini_tts", "tts")), ("Stories, writing and checks", ("claude", "gemini", "gpt", "openai", "grok", "writer", "memo", "objection", "critic", "bible", "showrunner", "punchup", "editor", "hook", "rewrite", "humanize", "research", "outlier", "advisor", "trend", "scout", "drift", "owner_chat")), ("Messages to you", ("whatsapp",)))

def group(item):
    """Which part of the work a row of Cost_Log paid for, in his words."""
    k = str(item or "").lower().strip(); k = k[7:] if k.startswith("sample_") else k
    if any(k.startswith(x) for x in GROUPS[2][1]): return GROUPS[2][0]      # "clip_sound" and "eleven_sound_music" are sound, not clips and not voices
    return next((g for g, ps in GROUPS if any(p in k for p in ps)), "Other")

def channel_from():
    """The hour our present YouTube channel took the place of an older one, None = it never did. What was public or read before it speaks of another channel."""
    return parse_iso(S("YT_CHANNEL_REPLACED_AT"))

def ours(at):
    """Was this on our present channel?"""
    c = channel_from(); t = parse_iso(at)
    return not c or bool(t and t >= c)

# ------------------------------------------------------------------ what went up, and do people stay
def _length(vid):
    r = next((r for r in safe_rows("Specials") if str(r.get("id")) == str(vid)), {})
    try: return float(r.get("sec") or 0)
    except ValueError: return 0.0

def _clock(s):
    s = int(round(s)); return f"{s} seconds" if s < 90 else f"{s // 60} min {s % 60:02d} s" if s < 600 else f"{round(s / 60)} minutes"

def watched(vid):
    """How much of a film its viewers watched, from YouTube's own daily numbers: {"pct", "views", "subs", "sec", "read", "src"}; {} while too few people saw it to say (lifetime.share_ok)."""
    from whatifs import lifetime as LIFE
    row = next((r for r in store().rows(LIFE.TAB) if str(vid) and str(vid) in (str(r.get("video_key")), str(r.get("yt_id")))), None)
    if not row: return {}
    days = (LIFE.life(vid) or {}).get("days") or []; n = sum(LIFE._n(d["views"]) for d in days); subs = int(sum(LIFE._n(d["subs"]) for d in days))
    out = {"subs": subs, "seen": int(n), "read": str(row.get("read_at") or ""), "src": "YouTube Analytics"}
    if n > 0 and LIFE.share_ok(n):
        pct = sum(LIFE._n(d["views"]) * d["watched_pct"] for d in days) / n
        out.update(pct=round(pct), views=int(n), sec=round(_length(row.get("video_key")) * pct / 100))
    return out

def views(vid):
    """The views YouTube's own daily numbers hold for a film; None while none were read. The Sunday message and the first screen say the same figure."""
    return watched(vid).get("seen") or None

def went(videos=None, now=None):
    """The newest public films of our channel, each with its views, how much of it people watched and the subscribers it brought."""
    from whatifs import dash as DS
    now = now or now_utc(); rows = sorted((r for r in ((videos or DS._videos()).get("recent") or []) if r.get("at") and ours(r["at"])), key=lambda r: str(r["at"]), reverse=True)[:NEWEST]; out = []
    for r in rows:
        w = watched(r["id"]); say = f"{w['pct']}% watched" + (f", about {_clock(w['sec'])}" if w.get("sec") else "") if "pct" in w else ""
        out.append({"id": r["id"], "kind": r["kind"], "title": r["title"], "at": r["at"], "views": r.get("views"), "verdict": r.get("verdict") or "", "thumb": r.get("thumb") or "", "pct": w.get("pct"), "stay": say, "subs": w.get("subs"), "read": w.get("read") or "", "src": r.get("src") or "YouTube Analytics"})
    return {"rows": out, "empty": "" if out else "No film is public on this channel yet. Each one stands here with its views as soon as it is out."}

def stay(now=None):
    """Do people stay? The long films and the Shorts of the last STAY_DAYS days apart: the share of a film its viewers watched, weighed by views, against the aim (cell LONG_COLD_WATCH_PCT for long films)."""
    from whatifs import dash as DS
    now = now or now_utc(); since = now - dt.timedelta(days=STAY_DAYS); out = []
    for kind, films in (("long", DS._released_long(now)), ("short", DS._released_shorts())):
        got = [(w, f) for f in films if ours(f["at"]) and (parse_iso(f["at"]) or since) > since and "pct" in (w := watched(f["id"]))]
        if not got: continue
        n = sum(w["views"] for w, _f in got); pct = round(sum(w["views"] * w["pct"] for w, _f in got) / n); sec = [w["sec"] for w, _f in got if w["sec"]]
        aim = S("LONG_COLD_WATCH_PCT", float) if kind == "long" else 0
        out.append({"kind": kind, "label": "Long films" if kind == "long" else "Shorts", "pct": pct, "aim": round(aim), "sec": round(sum(sec) / len(sec)) if sec else 0, "films": len(got), "views": n, "read": max(w["read"] for w, _f in got), "src": "YouTube Analytics",
                    "say": f"People watch {pct} percent of {'a long film' if kind == 'long' else 'a Short'}" + (f", about {_clock(sum(sec) / len(sec))}" if sec else "") + "."})
    return {"rows": out, "empty": "" if out else "How long people watch stands here about two days after the first film is out and enough people have seen it: YouTube counts that late."}

# ------------------------------------------------------------------ what comes next, and when
def coming(now=None):
    """What comes next: a film that has its hour, the film in the making with its step and the earliest hour it can open, else the next one of the plan; then the next Short. [{"what", "title", "when", "say", "steps"}]."""
    from whatifs import comicfilm as CF, governor as G, manage as MG, notify as NT, owner_view as OV
    now = now or now_utc(); held = MG.paused(); out = []
    name = {str(r.get("id")): " ".join(str(r.get("title") or "").split()) for r in safe_rows("Specials")}
    for fid, at in sorted(CF.hours().items(), key=lambda x: str(x[1])):
        t = parse_iso(at)
        if t and t > now: out.append({"what": "Long film", "title": name.get(fid) or "A finished film", "when": iso(t), "say": f"Finished. It opens {NT.his_time(t)}.", "steps": [], "src": "Stories"})
    p = CF.current()
    if p:
        step = str(p.get("step") or ""); at = next((i for i, (_n, ks) in enumerate(ROAD) if step in ks), 0); t = None if held else CF.publish_slot(now)
        out.append({"what": "Long film", "title": " ".join(str(p.get("title") or "A new film").split()), "when": "", "src": "Stories", "steps": [{"name": n, "state": "done" if i < at else "now" if i == at else ""} for i, (n, _k) in enumerate(ROAD)],
                    "say": f"Now {STAGES.get(step, 'it is being made')}." + (" It goes on when the pipeline is resumed." if held else f" It can open {NT.his_time(t)} at the earliest." if t else "")})
    if not out and G.long_first():
        ready = CF._ready(); title = " ".join(str((ready[0] if ready else {}).get("title") or "").split())
        out.append({"what": "Long film", "title": title or "The next film", "when": "", "steps": [], "src": "Stories", "say": ("Its story is written. " if ready else "Its story is not written yet. ") + ("It begins when the pipeline is resumed." if held else "It begins as soon as the plan and the money have room.")})
    short = OV.next_story(now)
    if short: out.append({"what": "Short", "title": short[:1].upper() + short[1:], "when": "", "steps": [], "src": "Stories", "say": "It is made after the long film and leads to it." if G.long_first() else ""})
    return {"rows": out[:3], "empty": "" if out else "Nothing is planned at this moment. The pipeline chooses its next film by itself."}

# ------------------------------------------------------------------ the month's rupees
def spent_on(now=None):
    """The month's rows of Cost_Log by what they paid for, the largest first: [(label, rupees)]."""
    mk = (now or now_utc()).strftime("%Y-%m"); by = {}
    for r in store().rows("Cost_Log"):
        if r.get("basis") == "summary" or not str(r.get("ts", "")).startswith(mk): continue
        g = group(f"{r.get('role') or ''} {r.get('item') or ''}".strip())
        try: by[g] = by.get(g, 0.0) + float(r.get("inr") or 0)
        except ValueError: pass
    return sorted(((k, v) for k, v in by.items() if round(v)), key=lambda x: -x[1])

def money(now=None):
    """The month: spent and left of the pipeline's own part, by what it paid for, and the whole month with GitHub's machines and his plan."""
    from whatifs import allin as AI, governor as G
    now = now or now_utc(); m = AI.month_parts(now); cap = round(G.cap_inr()); spent = round(G.own_spend_inr())
    rows = spent_on(now); free = round(sum(v for _k, v in rows)) - spent
    return {"month": m["month"], "spent": spent, "cap": cap, "left": max(0, cap - spent), "rows": [{"label": k, "inr": round(v), "src": "Cost_Log"} for k, v in rows], "free": free if free > 1 else 0, "all_spent": m["spent"], "all": m["total"],
            "parts": [{"label": p["label"], "show": p["show"]} for p in m["parts"] if p["id"] not in ("ai", "rest", "yours")], "read": iso(now), "src": "Cost_Log and the bills"}

# ------------------------------------------------------------------ what it learned and changed by itself this week
_MARKS = re.compile(r"\s*\[[^\]]*\]|\s*\(their own counts?[^)]*\)|\*")

def learned(now=None):
    """At most LEARNED_MOST plain lines of the last seven days: what viewers taught it, what it changed in its films by itself, and how many of its own repairs went in. [] is said in one line."""
    from whatifs import digests as DG, notify as NT
    now = now or now_utc(); out = [x for x in DG.own_lines(now) if not x.startswith("Who stayed")]; since = now - dt.timedelta(days=7)
    for r in sorted(safe_rows("Playbook"), key=lambda r: str(r.get("since") or r.get("added") or ""), reverse=True):
        t = parse_iso(r.get("since") or r.get("added"))
        if t and since < t <= now and r.get("status") in ("active", "retired") and str(r.get("rule") or "").strip(): out.append(("Kept as a rule, because films with it did better: " if r["status"] == "active" else "Given up, because it did not help: ") + str(r["rule"]).strip())
    did = [x for x in NT.done_by_itself(now) if not x.startswith("A small change of the pipeline")]
    n = sum(1 for r in safe_rows("Owner_Actions") if r.get("kind") == "build_ready" and str(r.get("answer") or "").startswith("merged") and (t := parse_iso(r.get("answered_at"))) and since < t <= now)
    out += did + ([f"{n} improvement{'s' if n != 1 else ''} of its own work went in after every check was green."] if n else [])
    def took_off(x):      # longcold.week_lines: "12,400 views: the winner's follow-up ..." or "Shown to 90,000, clicked by 1 in 12: the winner's ..."
        m = re.match(r"^(.*): the winner's follow-up takes the next place", x)
        return x if not m else f"A film reached {m[1]}, so its follow-up is made next." if m[1].endswith(" views") else f"A film took off ({m[1][:1].lower() + m[1][1:]}), so its follow-up is made next."
    out = [took_off(str(x)) for x in out]
    clean = [NT.subject(_MARKS.sub("", " ".join(str(x).split())), 220) for x in out]
    return {"rows": list(dict.fromkeys(x for x in clean if x))[:LEARNED_MOST], "empty": "" if clean else "Nothing new this week. It learns from real viewers: the first lessons come about three days after the first film is out."}

def found(now=None):
    """What its own monthly check of the numbers found (org/audit.py): the last audit's sentences."""
    from whatifs.org import audit as AUD
    return {"rows": AUD.found(now)[:3], "empty": ""}

PARTS = (("went", went), ("stay", stay), ("next", coming), ("money", money), ("learned", learned), ("found", found))

def home(videos=None, now=None):
    """The field `home` of the dashboard's snapshot. A part that cannot be read says so in one line; the others stand."""
    now = now or now_utc(); out = {"at": iso(now)}
    for name, fn in PARTS:
        try: out[name] = fn(videos, now) if name == "went" else fn(now)
        except Exception as e: log(f"dashboard: the part '{name}' of the first screen was not read: {scrub(e)[:140]}", "WARN"); out[name] = {"rows": [], "empty": "This could not be read just now. It is read again at the next run."}
    return out
