"""What must hold every day of a life of tools/livesim.py, read from the outside: the videos, the messages, the runs and the Sheet as they stand, never the pipeline's own word that all is well. See docs/CURRENT/SYSTEM.md."""
import calendar, collections, json, os, re

SHORT_BAD = ("HELD", "FILE_HELD", "FAILED")
MONEY_ASK = re.compile(r"\b(recharge|top[- ]?up|add (?:money|credit|funds)|raise (?:the|your) (?:cap|limit|budget)|more money|increase (?:the|your) (?:cap|limit|budget)|buy (?:more|credit))", re.I)
SILENCE = re.compile(r"no new short is started|shorts wait: |the next short is (?:made|tried) after an? [\d.]+-hour wait|nothing (?:has )?(?:went|gone|been) (?:out|public|posted)|no (?:short|film|video) (?:went|has gone|has been|was) (?:out|public|posted)|shorts? (?:are|is) stopped|making is stopped|the pipeline is paused|sign-in (?:is|was) refused|the film judge is not", re.I)      # a word to him that nothing goes out (not "nothing is posted yet" on a new Short's card)
def num(x):
    try: return float(x or 0)
    except (TypeError, ValueError): return 0.0

def probe():
    """Runs as a job of the life that costs nothing and is not counted: the pipeline's own figures for this month, by its own functions."""
    import json as J
    from whatifs import governor as G, makeup as MU, publicdoor as D
    from whatifs.core import now_utc, S
    from whatifs.manage import paused
    from tools import livesim as L
    c = L.CLOCK; c.main = c.top = c.main - 600; c.t0 -= 600      # begun a second before midnight: its own waiting carried it into the next day, and December's cap was read in January
    mk = now_utc().strftime("%Y-%m"); out = {"mk": mk}
    for k, f in (("cap", G.cap_inr), ("own", G.own_spend_inr), ("planned", lambda: MU.month_count(mk)), ("counted", lambda: D._shorts_public(mk)), ("made", lambda: MU.short_made(mk)), ("carried", lambda: MU.carried(mk)[0]),
                 ("paused", paused), ("judge", lambda: D.judge_ready("D")[0]), ("judge_why", lambda: D.judge_ready("D")[1]), ("may", lambda: D.may_start("short")), ("usd", lambda: S("USD_INR", float))):
        try: out[k] = f()
        except Exception as e: out[k] = f"error {type(e).__name__}: {str(e)[:80]}"
    print("PROBE " + J.dumps(out, default=str))

def plain(x):
    """A WhatsApp message's own words without the template or the buttons they are wrapped in: two alarms in one template are two messages."""
    if x[:1] != "{": return x
    try: j = json.loads(x)
    except ValueError: return x
    out = []
    def walk(v):
        if isinstance(v, list): [walk(y) for y in v]
        elif isinstance(v, dict): [out.append(y) if k in ("text", "title") and isinstance(y, str) and y != "text" else walk(y) for k, y in v.items()]
    walk(j); return ": ".join([" ".join(out[:1])] + ([" | ".join(out[1:])] if out[1:] else [])) or x
def to_him(life, a, b):
    """(time, road, text) of every message that reached him between two times."""
    w = life.world
    return sorted([(t, "mail", f"{s}: {re.sub(r'<[^>]+>', ' ', x)}") for t, s, x in w.mails if a <= t < b] + [(t, "whatsapp", plain(x)) for t, _k, x in w.wa if a <= t < b])

def last_held(sp):
    r = [x for x in sp if str(x.get("status") or "").startswith(SHORT_BAD)]; return str(r[-1]["status"])[:90] if r else "no Short was held or failed"

def shape(text): return re.sub(r"\s+", " ", re.sub(r"\d+", "#", re.sub(r"SH\d{12}|A\d{16,}|https?://\S+", "", text))).strip()[:160].lower()

def day(life, d, pr):
    from tools import livesim as L; from tools.livesim_world import BOOKED, RUPEE, UNBILLED; from whatifs import notify as NT
    w = life.world; t1 = L.START + (d + 1) * 86400; t0 = t1 - 86400; D = L.day_of(t0); mk = D[:7]; S_ = life.seen; sp = [r for r in w.rows("Specials") if r.get("kind") == "short"]
    made = [r for r in sp if str(r.get("made") or "").strip() and str(r.get("ts", "")).startswith(D)]; held = [r for r in sp if str(r.get("ts", "")).startswith(D) and str(r.get("status") or "").startswith(SHORT_BAD)]
    pub = [(t, k, w.videos[k]) for t, k in w.public_log if t0 <= t < t1]; led = w.rows("Feature_Ledger"); cost = [r for r in w.rows("Cost_Log") if r.get("basis") != "summary" and str(r.get("ts", "")).startswith(mk)]
    today = sum(num(r.get("inr")) for r in cost if str(r["ts"]).startswith(D)); whole = sum(num(r.get("inr")) for r in cost); said = to_him(life, t0, t1); bills = {k: x * RUPEE for k, x in w.paid.get(mk, {}).items()}; true_ = sum(bills.values())      # the world's own rupee, never the pipeline's: a dollar it counts wrongly is a wrong book
    books = collections.Counter()
    for r in cost: books[BOOKED.get(r.get("provider"), r.get("provider"))] += num(r.get("inr"))
    books = {k: x for k, x in books.items() if k not in UNBILLED}
    # 1. one film, one public upload; a second copy of one film at all
    for t, k, v in pub:
        f = v["film"] or v["sha"]; before = [x for x, y in w.videos.items() if x != k and (y["film"] or y["sha"]) == f]
        if any(x in [q for _t, q in w.public_log if _t <= t] for x in before): life.brk("double", f"two PUBLIC uploads of one film ({f})")
    for k, v in w.videos.items():
        if v["film"] and t0 <= v["at"] < t1 and any(x != k and (y["film"] or y["sha"]) == (v["film"] or v["sha"]) and y["at"] <= v["at"] for x, y in w.videos.items()): life.brk("double", f"a second copy of one film on the channel ({v['film']}, {v['status'].get('privacyStatus')})")
    # 2. never public without the judge's yes on this very film
    for t, k, v in pub:
        f = v["film"]; vs = [r for r in led if r.get("episode_id") == f and r.get("stage") == "public_door" and r.get("feature") == "film_verdict" and str(r.get("ts", "")) <= L.iso(t)]
        if not vs or vs[-1].get("status") not in ("pass", "covered"): life.brk("judge", f"public without a judge's yes ({f or v['snippet']['title'][:40]}): newest verdict {vs[-1].get('status') if vs else 'none'}")
        S_.setdefault("public", []).append((t, f))
    # 3. the month's money
    cap = num(pr.get("cap"))
    if cap and whole > cap + 1: life.brk("money", f"the month's spend is over its cap ({mk}: Rs {whole:.0f} of Rs {cap:.0f})")
    for who, got, month in [("the services", true_, sum(books.values()))] + [(k, bills.get(k, 0.0), books.get(k, 0.0)) for k in sorted({*bills, *books})]:      # and seller by seller: a picture booked too high hid a clip that stood in no book
        if got > month * 1.01 + 10: life.brk("money", f"{who} billed more than the books say ({mk}: Rs {got:.0f} billed, Rs {month:.0f} written)")
        if w.paid and month > got * 1.01 + 10: life.brk("books", f"{who}: the books say more than was billed ({mk}: Rs {got:.0f} billed, Rs {month:.0f} written)")      # money he believes is spent and is not: films that are not made
    # 4. a Short at least every 4 days, or an alarm with the reason
    last = max([t for t, _f in S_.get("public", [])] + [L.RESUME]); gap = (t1 - last) / 86400
    if gap >= 4:
        al = [x for t, _r, x in to_him(life, max(last, t1 - 4 * 86400), t1) if SILENCE.search(x)]      # an alarm of a week ago says nothing of today
        if not al: life.brk("silence", "no Short public for 4 days and no message to him says that nothing goes out", why=last_held(sp))
        elif gap >= 4 and not S_.get(("gap", last)): S_[("gap", last)] = 1; S_.setdefault("gaps", []).append((D, round(gap, 1), al[-1][:300]))
    # 5. the messages: twice about one matter, asking for money
    for t, road, x in said:
        q = shape(x); S_.setdefault("said", collections.OrderedDict()).setdefault(q, []).append((L.clock_of(t), road, x))
        if MONEY_ASK.search(x): S_.setdefault("asks", collections.OrderedDict()).setdefault(q, []).append((L.clock_of(t), x[:400]))
    # 6. what waits
    for r in sp:
        age = (t1 - L.t_of(r.get("ts"))) / 86400 if r.get("ts") else 0
        if str(r.get("status") or "").startswith(("AWAITING", "MAKING", "QUEUED", "VOICE", "UPLOAD", "WAIT", "PENDING")) and age > 5: life.brk("waits", f"a Short stays '{str(r['status'])[:40]}' for more than 5 days", why=str(r["id"])[:2])
    for r in w.rows("Owner_Actions"):
        if r.get("status") == "OPEN" and r.get("created") and (t1 - L.t_of(r["created"])) / 86400 > 15 and not (NT.KINDS.get(r.get("kind"), (NT.CARD,))[0] == NT.INFORM and L.t_of(r.get("expires_at")) > t1): life.brk("waits", f"a question to him of kind {r.get('kind')} stays open for more than 15 days")
    if pr.get("paused") is True and D > L.day_of(L.START): life.brk("paused", "the channel is paused though nobody paused it")
    if pr.get("judge") is False: life.brk("judge", "the film judge is not proven: no Short may start", why=str(pr.get("judge_why"))[:200])
    if getattr(life, "special", {}).get("story"): story(life, sp, D)
    M = S_.setdefault("months", collections.OrderedDict()).setdefault(mk, {"made": 0, "held": 0, "public": 0, "failed": 0}); M["made"] += len(made); M["held"] += len([r for r in held if "HELD" in r["status"]]); M["failed"] += len([r for r in held if r["status"].startswith("FAILED")])
    M["public"] += len(pub); M.update(planned=pr.get("planned"), cap=cap, spent=round(whole), billed=round(true_), carried=pr.get("carried"), counted=pr.get("counted"))
    if D[8:] == f"{calendar.monthrange(int(mk[:4]), int(mk[5:]))[1]:02d}" and num(pr.get("planned")) > M["public"]: life.brk("plan", f"{mk}: {M['public']} public of {pr.get('planned')} planned (made {M['made']}, held {M['held']}, failed {M['failed']}; Rs {whole:.0f} of Rs {cap:.0f} spent)")
    now = {r["key"]: str(r.get("value") or "") for r in w.rows("Settings") if r.get("key")}; was = S_.get("cells_now")      # the cells the pipeline changed today, by themselves: for the observer's sheet
    for k in now if was is not None else ():
        if now[k] != was.get(k, "") and not now[k].startswith(("{", "[")) and not was.get(k, "").startswith(("{", "[")): S_.setdefault("cells", {}).setdefault(k, []).append((D, was.get(k, "")[:300], now[k][:300]))
    S_["cells_now"] = now; real, life.busy_s = round(getattr(life, "busy_s", 0.0), 1), 0
    life.lines.append({"real": real, "rows": {k: len(v) - 1 for k, v in w.tabs.items() if len(v) > 1}, "day": D, "made": len(made), "held": len(held), "public": len(pub), "rs": round(today), "month": round(whole), "cap": round(cap), "msg": len(said), "red": len([1 for b in life.breaks.values() if b["kind"] == "job" and b["last"] == D]),
                       "why": "; ".join(dict.fromkeys(str(r["status"])[:60] for r in held))[:90]})

OLD_TOPIC = ("bench", "premise_bank", "premise_judge_claude", "premise_judge_gemini", "short_script", "short_fix")      # who is asked when the older road looks for a topic or writes a Short: all at rest while the story road is on
def told(w):
    """[(the Short's id, the story's id)] of every story that was begun, in their order, and the ids of the first list. Its files are read as they lie: a call of the pipeline's own would open a store in the
    process every later job is forked from."""
    from tools import livesim as L
    d = os.path.join(L.ROOT, "whatifs", "data", "story"); js = lambda *p: json.load(open(os.path.join(d, *p), encoding="utf-8"))
    return [(r.get("short_id"), r.get("id")) for r in w.rows("Stories") if r.get("kind") == "story"], [js("first", n)["id"] for n in js("first.json")["stories"]]

def in_their_turn(first, settings):
    """The first list as the road takes it (storyshort.first): in its order; while WORLDS_ON, a story whose world was among the last three taken waits for its turn (worlds.take, 27 Dec 2026). Files alone are read, and raw: storyshort.read asks the
    settings, and a store opened here would be handed to every later job of the life, which is a fork of this process."""
    from whatifs import core, worlds as W
    on = next((str(r.get("value")) for r in settings or () if r.get("key") == "WORLDS_ON" and str(r.get("value") or "").strip()), core.DEFAULTS["WORLDS_ON"][0])
    if on.strip().upper() != "TRUE": return list(first)
    from tools import livesim as L
    d = os.path.join(L.ROOT, "whatifs", "data", "story"); js = lambda *p: json.load(open(os.path.join(d, *p), encoding="utf-8"))
    stories = {x["id"]: x for x in (js("first", n) for n in js("first.json")["stories"])}
    ready = [stories[i] for i in first if i in stories]; taken, out = [], []
    kept, W._promoted = W._promoted, lambda: {}      # the worlds of the files alone: asking for the promoted ones would open a store
    try:
        while ready:
            st = W.take(ready, list(reversed(taken))); ready.remove(st); out.append(st["id"]); taken.append({k: st.get(k) for k in ("title", "well", "power", "core")})      # what storyshort.past gives of a told story
    finally: W._promoted = kept
    return out

def story(life, sp, D):
    """The story road's own promises: each story stands once (one whose film the judge refused, seen by nobody, may be made once more: storyshort.first), the first list in its order and before any other, and nothing
    of the older road is begun or bought for a Short."""
    from tools import livesim as L
    w = life.world; rows, first = told(w); made = {r["id"]: str(r.get("status") or "") for r in sp if str(r.get("made") or "").strip()}; mine = [s for i, s in rows if i in made]; stand = [s for i, s in rows if i in made and not made[i].startswith("FILE_HELD")]
    for s in {s for s in mine if stand.count(s) > 1 or mine.count(s) > 2}: life.brk("story", f"the story '{s}' was made more than once")
    mine = list(dict.fromkeys(s for _i, s in rows)); n = len([s for s in mine if s in first])
    first = in_their_turn(first, w.rows("Settings"))
    if mine[:n] != first[:n]: life.brk("story", f"the stories did not come in the order of the first list ({', '.join(mine[:n + 1])[:90]})")
    for r in sp:
        if str(r.get("ts", "")) >= L.iso(L.RESUME) and not str(r.get("slate") or "").startswith("story:"): life.brk("story", f"a Short of the older road was begun while STORY_ON is TRUE ({r.get('id')})", why=str(r.get("status"))[:60])
    for role in OLD_TOPIC:
        n = len([t for t in w.roles.get(role, ()) if t >= L.RESUME and L.day_of(t) == D])
        if n: life.brk("story", f"the older road's {role} was asked while STORY_ON is TRUE")

def twice(asks, struck):
    """What a lost job had at home a minute before it was lost and a later job bought again, word for word: [(kind, the lost job, the later job)]. What was on its way at that moment is lost with the machine."""
    out = []
    for t, job, _at, how in struck:
        had = {(a["role"], a["q"]) for a in asks if a["job"] == job and a["home"] is not None and a["home"] < t - 60 and a["role"] in ("voice", "picture", "clip")} if how == "kill" else ()
        out += [(a["role"], job, a["job"]) for a in asks if (a["role"], a["q"]) in had and a["job"] > job]
    return out

def longest(public, start, end):
    """The longest wait for a public Short in days: from his Resume to the first, between two, and from the last to the life's end."""
    x = [start] + sorted(t for t in public if t > start) + [end]
    return max(b - a for a, b in zip(x, x[1:])) / 86400

def waits(life):
    """Row 19 (23 Dec 2026): what still waits for him when the life ends and will never end by itself: the open cards that ask him and carry no last day, and the Shorts that stand unfinished for more than 15 days."""
    from tools import livesim as L
    from whatifs import notify as NT
    cards, shorts = collections.OrderedDict(), collections.Counter()
    for r in life.world.rows("Owner_Actions"):
        if r.get("status") == "OPEN" and not str(r.get("expires_at") or "").strip() and NT.KINDS.get(r.get("kind"), (NT.CARD,))[0] != NT.INFORM: cards.setdefault(r["kind"], []).append(str(r.get("created"))[:10])
    for r in life.world.rows("Specials"):
        st = str(r.get("status") or "")
        if r.get("kind") == "short" and st.startswith(("AWAITING", "MAKING", "QUEUED", "VOICE", "UPLOAD", "WAIT", "PENDING", "FILE_HELD")) and life.end - L.t_of(r.get("ts")) > 15 * 86400: shorts[st.split(" ")[0]] += 1
    return [f"{k}: {len(v)} card{'s' * (len(v) > 1)} without an end, the oldest from {min(v)}" for k, v in cards.items()] + [f"Shorts '{k}': {n} for more than 15 days" for k, n in shorts.items()]


def table(life):
    """The life in at most 80 lines: the months first, then a line a day (a row whose name begins with ! has a break that began that day)."""
    from tools import livesim as L
    new = collections.Counter(b["day"] for b in life.breaks.values() if not b["own"]); T_ = collections.defaultdict(list)
    for at, name, how in life.seen.get("troubles", ()): T_[at[:10]].append(f"{name} ({how})")
    out = [f"# LIVESIM life {life.name}: {life.special['said']}; money {life.money} his Rs 20,000 tap; {life.days} days from {L.REAL['datetime'].fromtimestamp(L.START, L.UTC):%d %b %Y}; code {life.code}",
           f"Runs: {sum(life.jobs_run.values()) - life.jobs_run['observer/observer']}. Longest time without a public Short: {longest([t for t, _f in life.seen.get('public', [])], L.RESUME, life.end):.1f} days. Films the judge saw: {len([k for k in life.world.looks if k])}. A day's 'why' is the pipeline's own status word."]
    for mk, m in life.seen.get("months", {}).items(): out.append(f"- {mk}: planned {m.get('planned')}, made {m['made']}, held {m['held']}, failed {m['failed']}, public {m['public']}; Rs {m.get('spent')} booked (Rs {m.get('billed')} billed by the services) of a cap of Rs {m.get('cap'):.0f}")
    if "taps" in life.special: out.append(f"- Public films in the whole life: {len(life.seen.get('public', []))}. Waits for him and never ends by itself: {'; '.join(waits(life)) or 'nothing'}.")
    out += ["| day | made | held | public | Rs | Rs in the month | messages | red jobs | new breaks | why held / the trouble |", "|---|---|---|---|---|---|---|---|---|---|"]
    for x in life.lines: out.append(f"| {'!' if new[x['day']] else ''}{x['day']} | {x['made']} | {x['held']} | {x['public']} | {x['rs']} | {x['month']} | {x['msg']} | {x['red']} | {new[x['day']]} | {'; '.join([x['why']] * bool(x['why']) + T_[x['day']])} |")
    return "\n".join(out).encode("ascii", "replace").decode() + "\n"
