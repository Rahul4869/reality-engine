"""THE STAIRCASE: how many long films and Shorts a month carries, step upon step, asked of the planner itself (governor.long_kept, costguard.month_counted). See docs/CURRENT/SYSTEM.md."""
# python tools/staircase.py [OUT.md]; one walk alone: --one LADDER MONTH STEP.
# Every step lays cells, or what they will have done, over the start day's; nothing is bought, no key, no network. A reckoning for the desk: the running code never reads it.
from __future__ import annotations
import concurrent.futures as cf, datetime as dt, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
LIVE = {"COMIC_FILMS_MONTH": "15", "COMIC_WEEK_FIRST": "4", "COMIC_WEEK_THEN": "4", "CREDIT_FLOOR_INR": "990", "CREDIT_COVER_MONTH_MAX_INR": "22390", "FREE_MOTION_USD_MONTH": "28", "USD_INR": "118.7", "STRATEGY_ON": "TRUE", "CREDIT_WIDE_ON": "TRUE",
        "CREDIT_TRUE_ZERO_OK": "TRUE", "PAUSED": "FALSE", "PAINTED_ON": "TRUE", "PAINT_ALIVE_ON": "TRUE", "PAINT_FLOW_ON": "TRUE", "PAINT_GREAT_CLIPS": "2", "FLEX_LOOKS_ON": "FALSE", "MOVERS": "modal", "GREAT_MOVERS": "google", "PAINT_PAGE_SAID": "", "COMIC_KEEP_INR": ""}      # the cells of the start day as the desk read them on 1 Jan 2027, where they differ from the code's
CREDIT_USD = 147      # of the free Claude credit, by the desk's word of 1 Jan 2027; it ends on 10 January
STOCK_FEB = 16        # papers written on it that still wait on 1 February: the shelf of its last days (COMIC_STOCK_LAST 36) less what January films
MACHINE = 4.3         # dollars a film is reckoned at (PAINT_FILM_USD)
LOOKS = .85           # of the looks' price once Google's half-price lane takes the part of them it can wait for: about Rs 45 of 300 a film, until a bill says it
AHEAD = 6             # films of February directed and voiced in January
# (name, cells, hooks); each stands on all before it
COMMON = [("as the cells stand, every story paid", {}, {}),
          ("the stories on the free Claude credit", {"CLAUDE_CREDIT_LINES": "credit"}, {"stock": STOCK_FEB}),
          ("the looks that can wait, at half price (Rs 45 a film)", {"FLEX_LOOKS_ON": "TRUE", "OBS_WATCH_EST_INR": "less"}, {"looks": LOOKS}),
          ("the Google credit proven", {"GOOGLE_CREDIT_MONTH_INR": "924", "GOOGLE_CREDIT_PROVEN_AT": "now"}, {}),
          ("five films directed on the credit", {}, {"line": 5}),
          ("... as many as the month films", {"COMIC_LINE_CREDIT": "16"}, {"line": 16}),
          ("six pictures a page from the second film on", {"PAINT_PAGE_SAID": "6 yes"}, {"first": 1})]
GREAT = [("the great scene from the second maker", {"GREAT_MOVERS": "clip_mischief2_wide_5s"}, {})]
def ours(new, name):
    """The steps behind the films' own: what a Short costs that shows its film's moved scenes again and has `new` pictures painted and moved anew."""
    return [(f"a Short with {new} new pictures, the rest its film's own scenes ({name})", {}, {"new": new}),
            ("the machine's true memory", {"PAINT_FILM_USD": f"{MACHINE * .93:.2f}"}, {}),
            ("six films of February directed and voiced in January", {}, {"ahead": AHEAD}),
            ("the month's top of films at 18, as many as four a week can be", {"COMIC_FILMS_MONTH": "18"}, {})]
NEXT = ("the next maker behind the free credit", {"MOVERS": "clip_mischief480_wide_5s"}, {})
LADDERS = {"(b) EXPECTED: the next maker passes, five new pictures a Short": COMMON[:1] + [NEXT] + COMMON[1:] + GREAT + ours(5, "expected"), "(a) what it can become: two new pictures a Short": COMMON[:1] + [NEXT] + COMMON[1:] + GREAT + ours(2, "at best"),
           "(b) EXPECTED, the machine alone": COMMON + GREAT + ours(5, "expected")}


def one(ladder, month, step):
    """One walk: every step up to this one laid on, and the planner asked once."""
    os.environ.update(WI_FAKE="1", WI_WORK=tempfile.mkdtemp())
    import gen_docs as GD
    from whatifs import core, models as M, realprice
    now = dt.datetime(2027, month, 1, 6, tzinfo=dt.timezone.utc); cells = {k: v[0] for k, v in core.DEFAULTS.items()}; cells.update(GD.MONTH_START_CELLS); cells.update(LIVE); hooks = {}
    for _n, c, h in LADDERS[ladder][:step + 1]: cells.update(c); hooks.update(h)
    if cells["OBS_WATCH_EST_INR"] == "less": cells["OBS_WATCH_EST_INR"] = str(float(core.DEFAULTS["OBS_WATCH_EST_INR"][0]) * LOOKS)
    if cells["CLAUDE_CREDIT_LINES"] == "credit": cells["CLAUDE_CREDIT_LINES"] = json.dumps([{"usd": CREDIT_USD, "from": "2027-01-01", "until": "2027-01-10"}])
    if cells["GOOGLE_CREDIT_PROVEN_AT"] == "now": cells["GOOGLE_CREDIT_PROVEN_AT"] = core.iso(now)
    core.settings = lambda refresh=False: cells; core.now_utc = lambda: now; realprice.usual = lambda s, g: float(g or 0); M._models = None
    core._store = core.LocalStore(os.path.join(tempfile.mkdtemp(), "x.json")); core._store.ensure_tabs(); core._base["v"] = None
    from whatifs import comiccheck as CC, comicfilm as CF, costguard as CG, flowplan as FP, governor as G, movers as MV, paintalive as PA, paintfilm as PF, paintpage as PG, paintplan as PP, samplekinds as SK, sellers as SL, storyrun as STR, viewer as VW
    for m in list(sys.modules.values()):
        if getattr(m, "__name__", "").startswith("whatifs") and hasattr(m, "now_utc"): m.now_utc = core.now_utc
    SL.door = lambda k: (True, ""); SK._key = lambda p: "k"; PA.ready = lambda: True      # every seller's door stands open: money alone is asked
    if x := hooks.get("looks"):
        for mod, name in ((CC, "watch_inr"), (VW, "look_inr"), (STR, "look_inr")): old = getattr(mod, name); setattr(mod, name, lambda *a, _o=old, **k: _o(*a, **k) * x)
    if hooks.get("stock") and month == 2: CF._ready = lambda: [{"id": f"w{i}"} for i in range(hooks["stock"] - hooks.get("ahead", 0))]
    if k := hooks.get("new"):      # one start of the machine, k clips of five seconds with their second tries; the painted pages of four they stand on, and the look at them
        from whatifs import cloud_motion as CM, paintbuy as PB
        clip = CM.take_s({"n": CM.grid(5.0 + PA.BREATH_S), "w": PA.CLIP_H, "h": PA.CLIP_W, "sharp": True}); cells["PAINT_SHORT_USD"] = f"{(CM.takes_s([], False) + k * clip * (1 + PA.AGAIN_SHARE)) * CM.RATE:.3f}"
        FP.short_inr = lambda usual=False: FP.math.ceil(k / 4) * 1.2 * (PB.sheet_inr() + float(STR.look_inr())) + PA.looks_inr(1, True, usual)
    price = G.long_price(); voice = next((x["ahead_usual_inr"] for x in CG.paid_steps("long") if x["key"] in ("voices", "voice")), 0.0); story = G.story_inr(); direct = FP.math.ceil(FP.math.ceil(CF.ORDER_S[1] / FP.BEST_S) / FP.PART) * PF.ask_usual(PP.SHOTS_STEP)
    out = {"price": round(price, 1), "story": story, "direct": round(direct, 1), "room": round(G.production_room_inr()), "google_a_film": G._long_google(), "usd": PA.month_usd_left(), "film_usd": PA.FILM_USD, "short_usd": PA.SHORT_USD, "short_paint": round(FP.short_inr(True), 1)}
    extra = 0.0
    if hooks.get("first"):      # the month's first film still paints four a page
        said, PG.said = PG.said, lambda n: False; extra = G.long_price() - price; PG.said = said; out["page_saves"] = round(extra, 1)
        room = G.production_room_inr; G.production_room_inr = lambda: room() - (extra if month == 1 else 0.0)
    G.long_price = lambda *a, **k: price      # it is slow, and nothing below changes it
    if (k := hooks.get("line")) and month == 1:      # the films that stand directed: story and directing are on their books, and the credit paid them
        n = max(0, min(k, G.long_kept(now) - 1)); had = [story + direct] * n; G._had_ahead = lambda: had; G.line_free_inr = lambda now=None: sum(had); G._line_ids = lambda: ["l"] * n; out["line"] = n
    if (k := hooks.get("ahead")) and month == 2:      # story and directing came on January's credit, the voice from what January had over
        had = [story + direct + voice] * k; G._had_ahead = lambda: had; G.line_free_inr = lambda now=None: sum(had); G._line_ids = lambda: ["l"] * k
    if (k := hooks.get("ahead")) and month == 1: out["january_pays_for_february"] = round(k * voice, 1)
    m = CG.month_counted(now=now); n = G.long_kept(now); lacks = G.film_lacks(now, 19)
    out.update(films=m["n_long"], planner=n, shorts=m["n_short"], left=round(m["left_inr"]), lacks={i: lacks(i) for i in range(n + 1, 20)}, off=round(G.stories_off_inr(n, now)), google=G.google_room_inr(now, n), lines={x["key"]: x["usual_inr"] for x in m["lines"]})
    out["costs"] = sorted(((round(x["ahead_usual_inr"], 1), x["key"]) for x in CG.paid_steps("long")), reverse=True)[:9]
    if step == 0: out["long"] = {x["key"]: [x["usual_inr"], x["ahead_usual_inr"]] for x in CG.paid_steps("long")}; out["held"] = {f: round(getattr(G, f)(), 1) for f in ("remaining_inr", "maint_inr", "earmark_left_inr", "specials_left_inr", "breakout_fund_left_inr", "quality_fund_left_inr", "org_left_inr", "_push_winner_left", "pilot_held_inr")}; out["pages"] = round(FP.pages_inr(FP.math.ceil(CF.ORDER_S[1] / FP.BEST_S), 1.0, True), 1); out["greats"] = FP.greats_inr(2, 2); out["short"] = round(FP.short_inr(True), 1); out["usual_usd"] = FP.usual_usd()
    return out


def main(to=""):
    jobs = [(l, m, s) for l in LADDERS for m in (1, 2) for s in range(len(LADDERS[l]))]
    def go(j):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", j[0], str(j[1]), str(j[2])], capture_output=True, text=True, timeout=1500, cwd=ROOT)
        line = next((x for x in r.stdout.splitlines() if x.startswith("WALK ")), ""); return json.loads(line[5:]) if line else {"error": (r.stderr or r.stdout)[-900:]}
    with cf.ThreadPoolExecutor(os.cpu_count() or 2) as ex: got = dict(zip(jobs, ex.map(go, jobs)))
    L = []
    for l, steps in LADDERS.items():
        L += [f"## {l}", "", "| step | Jan films | Jan Shorts | Jan left Rs | next film lacks | Feb films | Feb Shorts | Feb left Rs | next film lacks | a film Rs |", "|---|---|---|---|---|---|---|---|---|---|"]
        for s, (name, _c, _h) in enumerate(steps):
            row = [f"{s} {name}"]
            for m in (1, 2):
                g = got[l, m, s]; row += ["ERROR", "", "", ""] if "error" in g else [g["films"] if g["films"] == g["planner"] else f"{g['films']} (planner {g['planner']})", g["shorts"], g["left"], str(next(iter(g["lacks"].values()), ""))]
            L.append("| " + " | ".join(str(x) for x in row + [got[l, 1, s].get("price", "")]) + " |")
        L.append("")
    L += ["## every walk", ""] + [f"{j}: {json.dumps(g)}" for j, g in got.items()]; text = "\n".join(L) + "\n"; print(text)
    if to:
        with open(to, "w", encoding="utf-8", newline="\n") as f: f.write(text)
    return int(any("error" in g for g in got.values()))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]: print("WALK " + json.dumps(one(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))))
    else: sys.exit(main(*sys.argv[1:2]))
