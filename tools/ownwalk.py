"""THE MONTH'S WALK WITH OUR OWN MOVEMENT. See docs/CURRENT/SYSTEM.md."""
# how many long films and Shorts January (from the 2nd) and February carry, asked of the planner itself (governor.long_kept, costguard.month_counted), then laid on days. python tools/ownwalk.py [OUT.md]; one alone: --one ROW MONTH KIND.
# Nothing is bought, no key, no network. A reckoning for the desk: the running code never reads it. What the planner cannot know is an assumption, named below.
from __future__ import annotations
import concurrent.futures as cf, datetime as dt, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
ROWS = ["today's code", "+ half-price looks", "+ half-price paintings"]
CREDIT_USD = 147      # of the free Claude credit on 1 January, by the desk's word; it ends on 10 January
# A BAD MONTH, a film: the voice at the one real bill (99 in place of 75), three painted pages ordered again, every film mended after the viewer's no in place of every second, its two last looks asked twice; and two films given up after their paintings
BAD_VOICE, BAD_PAGES, LOST = 24.0, 3, 2
# THE DAYS of one film, in hours (assumptions, but for the minutes that were measured): story and directing lie ready; paintings at full price 3, at half price up to 24; movement 2; cut, sound and looks 4; covers, check and door 6
HOURS = {"full": 15, "half": 36}; SLOT_H = 24      # one public long film a day at most
MIN_A_FILM = 80      # machine minutes of its movement (the coordinator's figure)


def one(row, month, kind):
    os.environ.update(WI_FAKE="1", WI_WORK=tempfile.mkdtemp())
    import gen_docs as GD, staircase as ST
    from whatifs import core, models as M, realprice
    now = dt.datetime(2027, month, 2 if month == 1 else 1, 6, tzinfo=dt.timezone.utc)
    cells = {k: v[0] for k, v in core.DEFAULTS.items()}; cells.update(GD.MONTH_START_CELLS); cells.update(ST.LIVE)
    for k in ("COMIC_FILMS_MONTH", "COMIC_WEEK_FIRST", "COMIC_WEEK_THEN", "PAINT_GREAT_CLIPS"): cells[k] = core.DEFAULTS[k][0]
    cells.update(MOVERS="own", PAINT_PAGE_SAID="6 yes", COMIC_FILMS_MONTH="28", SHORTS_BESIDE_LONG="84", SCENE_SHORTS_MONTH="84", FLEX_LOOKS_ON="TRUE" if row >= 1 else "FALSE", MIX_LONG="", MIX_SHORT="", CLAUDE_CREDIT_LINES=json.dumps([{"usd": CREDIT_USD, "from": "2027-01-01", "until": "2027-01-10"}]))
    core.settings = lambda refresh=False: cells; core.now_utc = lambda: now; realprice.usual = lambda s, g: float(g or 0); M._models = None
    core._store = core.LocalStore(os.path.join(tempfile.mkdtemp(), "x.json")); core._store.ensure_tabs(); core._base["v"] = None
    from whatifs import comicfilm as CF, costguard as CG, flowplan as FP, governor as G, paintalive as PA, samplekinds as SK, sellers as SL
    for m in list(sys.modules.values()):
        if getattr(m, "__name__", "").startswith("whatifs") and hasattr(m, "now_utc"): m.now_utc = core.now_utc
    SL.door = lambda k: (True, ""); SK._key = lambda p: "k"; PA.ready = lambda: True      # every seller's door stands open: money alone is asked
    assert PA.own_only(), "MOVERS = own does not stand in this tree"
    if row >= 2: CF.half_picture_on = lambda p=None: True
    price = G.long_price()
    if kind == "bad":
        from whatifs import comiccheck as CC, eyemend as EYE, paintbuy as PB, storyrun as STR
        price += BAD_VOICE + BAD_PAGES * (PB.sheet_inr() + STR.look_inr()) + EYE.usual_inr({}, CF.ORDER_S[1]) + 2 * CC.watch_inr(CF.ORDER_S[1], usual=True)
        room = G.production_room_inr; lost = LOST * (price - G.story_inr() - G.direct_inr()) * .6; G.production_room_inr = lambda: room() - lost
    price = round(price, 2); G.long_price = lambda *a, **k: price
    shelf = int(os.environ.get("OWNWALK_SHELF", "0"))
    if month == 2: CF._ready = lambda: [{"id": f"w{i}"} for i in range(shelf)]
    m = CG.month_counted(now=now); n = m["n_long"]; cash = m["planned_inr"]
    story, direct = G.stories_free(n, now), G.directed_free(n, now)
    return {"price": price, "story": G.story_inr(), "direct": G.direct_inr(), "films": n, "shorts": m["n_short"], "left": round(m["left_inr"]), "room": round(G.production_room_inr()), "stories_free": story, "directed_free": direct,
            "cash_a_film": round(price - (G.story_inr() if story else 0) - (G.direct_inr() if direct else 0), 1), "credit_inr": round(2 * (story * G.story_inr() * (month == 1) + direct * G.direct_inr())), "stock_most": CF.stock_most(now), "others": {x["key"]: round(x["usual_inr"]) for x in m["lines"] if x["key"] not in ("long_films", "shorts", "stories_written")}, "planned": round(cash)}


def days(films, month, half, first=None):
    """Films begun, finished and public by the month's end, their Shorts public, the most open at once and the hours each waits: begun as evenly as the week's pace (7) and the month's days allow, never more than one public a day."""
    start = dt.datetime(2027, month, 2 if month == 1 else 1, 6); end = dt.datetime(2027, month + 1, 1); total = (end - start).total_seconds() / 3600
    step = max(SLOT_H, total / max(1, films)); make = HOURS["half" if half else "full"]; slot = None; begun = finished = public = shorts = 0; spans = []
    for k in range(films):
        b = k * step
        if b >= total: break
        begun += 1; f = b + make; finished += f < total; p = f + 12 if slot is None else max(f + 12, slot + SLOT_H); slot = p; public += p < total; spans.append((b, f))      # half a day from finished to its hour
        shorts += sum(p + 24 * d < total for d in (1, 3, 5))
    return {"begun": begun, "finished": finished, "public": public, "shorts_public": shorts, "a_film_every_h": round(step, 1), "made_in_h": make, "open_at_once": max(sum(a <= x < b for a, b in spans) for x, _ in spans) if spans else 0}


def main(to=""):
    def go(r, m, k, shelf=0):
        x = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", str(r), str(m), k], capture_output=True, text=True, timeout=900, cwd=ROOT, env=dict(os.environ, OWNWALK_SHELF=str(shelf)))
        line = next((l for l in x.stdout.splitlines() if l.startswith("WALK ")), "")
        if not line: raise SystemExit((x.stderr or x.stdout)[-1500:])
        return json.loads(line[5:])
    keys = [(r, k) for r in range(len(ROWS)) for k in ("usual", "bad")]; out = ["| the code | month | kind | price of a film | of it in cash | films | Shorts | left Rs | begun / finished / public | Shorts public | one every | open at once | machine minutes |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]; raw = {}
    with cf.ThreadPoolExecutor(2) as ex:
        jan = dict(zip(keys, ex.map(lambda x: go(x[0], 1, x[1]), keys)))
        feb = dict(zip(keys, ex.map(lambda x: go(x[0], 2, x[1], max(0, jan[x]["stock_most"] - jan[x]["films"])), keys)))      # the shelf the credit filled, less January's films
    for r, k in keys:
        for m, res in ((1, jan[r, k]), (2, feb[r, k])):
            d = days(res["films"], m, r >= 2); raw[f"{r}|{m}|{k}"] = dict(res, days=d)
            out.append(f"| {ROWS[r]} | {'January' if m == 1 else 'February'} | {k} | {res['price']:.0f} | {res['cash_a_film']:.0f} | {res['films']} | {res['shorts']} | {res['left']} | {d['begun']} / {d['finished']} / {d['public']} | {d['shorts_public']} | {d['a_film_every_h']} h | {d['open_at_once']} | {res['films'] * MIN_A_FILM} |")
    text = "\n".join(out) + "\n\n" + json.dumps(raw, indent=1) + "\n"
    if to: open(to, "w", encoding="utf-8", newline="\n").write(text)
    print(text)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]: print("WALK " + json.dumps(one(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])))
    else: main(*sys.argv[1:2])
