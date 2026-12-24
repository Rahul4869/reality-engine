"""The story road: an ugly film of shapes and stick figures before the beautiful one; one cheap look says whether a new story is understood, before a picture is paid. See docs/CURRENT/SYSTEM.md."""
# AN UGLY FILM BEFORE THE BEAUTIFUL ONE (24 Dec 2026, board S7). Before one picture of a new story is bought, code lays its shots as coloured shapes and stick figures at 270 x 480, on the clock of its lines, and one cheap
# look says what moved, what caused it, who wanted what and what changed. What it gets wrong goes back once: the one or two pictures that should have shown it are told anew (storyview.anew). It holds nothing, and a story is
# looked at once. It says whether a film is UNDERSTOOD, never whether it wins.
# Only what a picture can show is drawn: a cause that stands in the paper alone ("he takes it back", "because he lied") is in no shape and on no label, so a story that rests on it is a riddle here too.
from __future__ import annotations
import re, zlib
from whatifs.core import S, cost_mark, log, scrub
from whatifs import storyready as READY, storyshort as ST, storyview as VIEW

W, H, PX = 270, 480, 180              # the film, and how wide one moment of it is on the sheet that is looked at
ROW, ROWS = 9, 3                      # so many moments side by side, so many rows on one sheet
MOST = 81                             # so many moments at most: three sheets
HUES = {"red": (214, 48, 40), "orange": (240, 130, 30), "yellow": (240, 200, 40), "gold": (222, 176, 60), "green": (80, 130, 70), "blue": (50, 90, 200), "teal": (20, 140, 140), "turquoise": (50, 190, 190), "purple": (130, 60, 160),
        "violet": (140, 80, 190), "pink": (240, 130, 170), "brown": (130, 85, 50), "black": (30, 30, 34), "white": (246, 246, 246), "grey": (140, 140, 145), "gray": (140, 140, 145), "cream": (238, 226, 200)}
SOME = [HUES[c] for c in ("red", "teal", "purple", "yellow", "blue", "pink", "brown")]
DO = (      # what a body or a thing is seen doing: (the words, what stands beside it, how far it goes in parts of the picture)
    (r"(?:shoots?|flies|fly|floats?|goes|rises?|jumps?|springs?|leaps?|climbs?) up|rises?|floats?|jumps?|leaps?|lifts? off", "UP", (0, -.28)), (r"falls?|drops?|sinks?|(?:goes|comes) down|tumbles?|collapses?", "FALLS", (0, .25)),
    (r"comes? back|runs? backwards?|goes back", "GOES BACK", (-.22, 0)), (r"runs?|races?|rushes?|chases?|marche?s?", "RUNS", (.4, 0)), (r"walks?|steps?|comes?|goes|moves?|slides?|glides?|rolls?|travels?|flies|fly|drives?", "MOVES", (.28, 0)),
    (r"bursts?|breaks?|cracks?|splits?|smash\w*", "BREAKS", (0, 0)), (r"grows?|swells?", "GROWS", (0, 0)), (r"shrinks?", "SHRINKS", (0, 0)), (r"vanish\w*|disappears?", "IS GONE", (0, 0)), (r"appears?", "APPEARS", (0, 0)),
    (r"laughs?", "LAUGHS", (0, 0)), (r"smiles?|grins?", "SMILES", (0, 0)), (r"cries|weeps?|sobs?", "CRIES", (0, 0)), (r"shouts?|screams?|yells?", "SHOUTS", (0, 0)), (r"kiss\w*", "KISSES", (0, 0)), (r"hugs?|embraces?", "HUGS", (0, 0)),
    (r"looks? up", "LOOKS UP", (0, 0)), (r"looks? down|lowers? (?:his|her) eyes", "LOOKS DOWN", (0, 0)), (r"looks?|stares?|watch\w*", "LOOKS", (0, 0)), (r"points?", "POINTS", (0, 0)), (r"turns?|spins?|whirls?", "TURNS", (0, 0)),
    (r"holds?|grips?|clings?|grabs?|catch\w*|takes? hold", "HOLDS", (0, 0)), (r"gives?|hands? over", "GIVES", (0, 0)), (r"knocks?", "KNOCKS", (0, 0)), (r"opens?", "OPENS", (0, 0)), (r"shuts?|closes?", "SHUTS", (0, 0)), (r"bows?|bends?", "BENDS", (0, 0)),
    (r"trembles?|shakes?|shivers?", "SHAKES", (0, 0)), (r"nods?", "NODS", (0, 0)), (r"waves?", "WAVES", (0, 0)), (r"sits?|sitting", "SITS", (0, 0)), (r"lies|lying|asleep|sleeps?", "LIES", (0, 0)))
VERB = re.compile(r"\b(?:" + "|".join(f"(?P<v{i}>{rx})" for i, (rx, _l, _d) in enumerate(DO)) + r")\b", re.I)
NOUN = re.compile(r"\b(?:the|his|her|its|their|a|an|one|two|three)\s+((?:[A-Za-z-]+\s+){0,2}[A-Za-z-]+)\s+(?:\w+ly\s+)?$", re.I)
BODY = {"head", "hand", "hands", "eyes", "eye", "face", "mouth", "fist", "fists", "arm", "arms", "leg", "legs", "foot", "feet", "finger", "fingers", "chin", "eyebrows", "hair", "body", "chest", "curl", "lips", "cheeks", "nose", "shoulders", "thumb", "heel"}
NO_THING = {"not", "the", "to", "one", "two", "last", "second", "small", "little", "others", "nothing", "stay", "do", "voice", "breath", "swings", "light", "glow", "wish"}      # what the simple grammar takes for a thing, and nobody could draw
LENS = re.compile(r"\b(?:picture|view|camera)\b", re.I)      # that is ours to move, not somebody's
STANDING = {"SMILES", "LAUGHS", "CRIES", "HOLDS", "POINTS", "LOOKS UP", "LOOKS DOWN", "SITS", "LIES", "SHOUTS"}      # what a picture shows before anything has happened in it
ALOFT = re.compile(r"\b(?:float\w*|hang\w*|hover\w*|flies|flying|pressed to the (?:plaster|ceiling)|high (?:up|above))\b", re.I)
UNSEEN = re.compile(r"\b(?:because|as if|for a|by itself)\b[^,;.]*", re.I)      # a reason is no picture
ASK = """You see a rough sketch of a short film, made before the film: coloured shapes and stick figures. The pictures are its moments in their order, row by row, sheet after sheet, each with its number and its second. {who} An arrow and a word in capitals beside somebody or something say what it does there; a shape with a word on it is that thing.
What is heard, with the number of the picture it begins on:
{heard}
Say only what this shows and says. Do not be polite, do not guess, and do not repair it: where you cannot tell, say "unclear".
Answer ONLY with this JSON: {{"moved": "what happens in it, two sentences", "cause": "what made it happen, one sentence", "wanted": "who wants what, one sentence", "changed": "what is different at the end, one sentence", "cost": "what somebody gave up or lost for it, one sentence"}}"""


def on(): return S("STORY_UGLY_ON", bool)

def clock(st):
    """([(shot, from, to)], [(second, the line)]) of the whole film before a voice is there: a beat lasts as long as its shots, or as its words at the book's pace when they need more (storyshort.seconds)."""
    shots, heard, t, k = [], [], 0.0, 0; who = {f["id"]: f["who"] for f in st["figures"]}
    for b in st["beats"]:
        long_ = max(ST.beat_s(b), ST.mute_s(b) + ST.beat_words(b) / ST.WPS); far = long_ / ST.beat_s(b); at, said = [], t
        for x in b["shots"]: k += 1; at.append(t); shots.append((k, t, t + x["seconds"] * far)); t += x["seconds"] * far
        for l in b["lines"]: said = max(said, at[l.get("shot", 1) - 1]); heard.append((said, f"{'the narrator' if l['who'] == ST.NARRATOR else who[l['who']]}: \"{l['say']}\"")); said += len(l["say"].split()) / ST.WPS
    return shots, heard

def _hues(st):
    """{figure: the colour it is drawn in}: the one it wears in capitals, and never one colour for two."""
    out = {}
    for f in st["figures"]:
        worn = [HUES[w.lower()] for w in re.findall(r"[A-Z]{3,}", f["words"]) if w.lower() in HUES and w.lower() not in ("brown", "black", "white", "grey", "cream")]; out[f["id"]] = next((c for c in (*worn, *SOME, *HUES.values()) if c not in out.values()), SOME[0])
    return out

def _things(st):
    """{the last word of its name: its name} of whatever does something in this story and is nobody of its people."""
    out = {}
    for x in ST.shots(st):
        for _who, name, *_ in _does(st, x):
            if name: out.setdefault(name.split()[-1].lower(), name)
    return out

def _does(st, x, text=None):
    """[(figure or "", thing or "", the word, (dx, dy))] of one shot: who or what is seen doing what, in the order its act (or another text of it) tells it."""
    out, last = [], x["figures"][0] if len(x["figures"]) == 1 else ""; names = {f["id"]: f["who"].split(",")[0].lower().replace("the ", "").split()[-1] for f in st["figures"]}
    for part in re.split(r"[,;.]\s*|\s+(?:so|and|while|until|then)\s+", UNSEEN.sub("", x["act"] if text is None else text)):
        m = VERB.search(part)
        if not m or LENS.search(part[:m.start()]): continue
        _rx, word, (dx, dy) = DO[int(m.lastgroup[1:])]; before = part[:m.start()].strip().lower(); who = next((i for i in x["figures"] if re.search(rf"\b{re.escape(names[i])}\b", before)), ""); thing = ""
        if not who and before and not re.search(r"\b(?:he|she|they|who|everybody|everyone|all)$|^(?:he|she|they)\b", before):
            n = NOUN.search(part[:m.start()].rstrip() + " "); limb = n.group(1).split()[-1].lower() if n else ""; thing = n.group(1).strip() if n and limb not in BODY | NO_THING else ""
            if limb in BODY: word, dx, dy = f"{limb.upper()} {word}", 0, 0      # a hand that falls takes nobody with it
        if not who and not thing: who = last or (x["figures"][0] if x["figures"] else "")
        if who: last = who
        elif not thing: continue
        if dx and re.search(r"\bleft\b", part): dx = -abs(dx)
        out.append((who, thing, word, (dx, dy)))
    return out[:4]

def moment(st, k, t, things=None):
    """Shot k of the ugly film at t (0 = it begins, 1 = it ends)."""
    from PIL import Image, ImageDraw
    from whatifs.media import font
    x = ST.shots(st)[k - 1]; place = READY._place(st, x); kind = READY._kind(place); night = re.search(r"\bnight\b|\bmidnight\b|\bdark (?!wood|blue|green|red|slate|table)", place, re.I); t = 1 - t if x.get("reverse") else t; e = t * t * (3 - 2 * t)
    wall, floor = {"out": ((176, 214, 240), (168, 196, 150)), "air": ((150, 200, 240), (150, 200, 240))}.get(kind, ((232, 222, 204), (190, 170, 150))); wall, floor = (((52, 56, 92), (38, 40, 62)) if night else (wall, floor))
    im = Image.new("RGB", (W, H), wall); d = ImageDraw.Draw(im); d.rectangle((0, 330, W, H), fill=floor); f, small = font(17), font(14); near = bool(READY.NEAR.search(x["camera"])) or bool(x.get("part")); line = (240, 240, 240) if night else (24, 24, 28); does = _does(st, x); still = [y for y in _does(st, x, x["start"]) if y[2] in STANDING]; hues, faces = _hues(st), []
    def word(px, py, s, what=f): what = small if len(s) > 18 else what; l, o, r, u = d.textbbox((0, 0), s, font=what); d.text((max(3, min(W - 3 - (r - l), px - (r - l) / 2)), max(24, min(H - 24, py))), s, font=what, fill=(255, 255, 255), stroke_width=2, stroke_fill=(20, 20, 24))
    def arrow(px, py, dx, dy):
        if abs(dx) + abs(dy) < .01: return
        a, b = (px, py), (px + dx * W * .8, py + dy * H * .5); d.line((*a, *b), fill=(255, 255, 255), width=4); s = 1 if (dx or dy) > 0 else -1; d.polygon([(b[0] + 9 * s, b[1]), (b[0], b[1] - 7), (b[0], b[1] + 7)] if dx else [(b[0], b[1] + 9 * s), (b[0] - 7, b[1]), (b[0] + 7, b[1])], fill=(255, 255, 255))
    said = f"{x['start']} {x['act']}".lower(); there = [(w, n) for w, n in (things if things is not None else _things(st)).items() if re.search(rf"\b{re.escape(w)}\b", said)][:4]; n = len(x["figures"])
    if not n and not there and (m := re.search(r"\b(?:the|a|an|his|her)\s+((?:[A-Za-z-]+\s+){0,2}?[A-Za-z-]+)(?=[\s,.;:]+(?:and|with|in|on|of|at|from|that|which|rolls?|runs?|is|are|stands?|$)|[,.;:])", x["start"], re.I)): there = [(m.group(1).split()[-1].lower(), m.group(1))]      # the thing the picture is about
    def shape(i, w, name):
        mine = [y for y in does if y[1] and y[1].split()[-1].lower() == w]; dx, dy = [sum(y[3][j] for y in mine) for j in (0, 1)]; px, py = W * ((i + 1) / (len(there) + 1) if n != 1 else (.8, .2, .8, .2)[i]) + dx * W * e, H * ((.62, .62, .78, .78)[i] if n else .45) + dy * H * e; words = " ".join(y[2] for y in mine)
        r = (26 if n else 58) * (1 + .7 * e * ("GROWS" in words) - .7 * e * ("SHRINKS" in words)); hue = next((HUES[c] for c in name.lower().split() if c in HUES), SOME[zlib.crc32(w.encode()) % len(SOME)])
        if ("IS GONE" in words and t > .5) or ("APPEARS" in words and t < .5): return
        if "BREAKS" in words and t > .5: [d.rectangle((px + a * r - 9, py + b * r - 9, px + a * r + 9, py + b * r + 9), fill=hue, outline=line) for a, b in ((-1, -.4), (.1, -1), (1, .1), (-.3, .9))]
        else: d.rounded_rectangle((px - r, py - r * .7, px + r, py + r * .7), 8, fill=hue, outline=line, width=2)
        word(px, py - 9, name.split()[-1].upper(), small)
        if mine: arrow(px, py + r, dx, dy); word(px, py + r, words[:22])
    for i, who in enumerate(x["figures"]):
        fig = next(y for y in st["figures"] if y["id"] == who); hue = hues[who]; mine = [y for y in does if y[0] == who] or [y for y in still if y[0] == who]; dx, dy = [sum(y[3][j] for y in mine) for j in (0, 1)]; words = " ".join(y[2] for y in mine)
        side = re.search(rf"on the (left|right)[^.;]{{0,30}}\b{re.escape(fig['who'].split(',')[0].split()[-1])}\b|\b{re.escape(fig['who'].split(',')[0].split()[-1])}\b[^.;,]{{0,30}} on the (left|right)", x["start"], re.I)
        spot = {"left": .25, "right": .75}[next(g for g in side.groups() if g).lower()] if side else (i + 1) / (n + 1); z = (2.1 if near else 1.0) * (.8 if n > 2 else 1) * (1 + .5 * e * ("GROWS" in words) - .5 * e * ("SHRINKS" in words)); px, py = W * spot + dx * W * e * .8, (300 if near else 250) - (70 if ALOFT.search(x["start"]) and (n == 1 or i == 0) else 0) + dy * H * e
        if ("IS GONE" in words and t > .5) or ("APPEARS" in words and t < .5): continue
        r = 20 * z; bent = 14 * e * z if "BENDS" in words else 0; shake = 4 * z * (1 if int(t * 12) % 2 else -1) if "SHAKES" in words or "LAUGHS" in words else 0; hx, hy = px + bent + shake, py - 62 * z
        if fig.get("animal"): d.ellipse((px - 30 * z, py + 20 * z, px + 24 * z, py + 48 * z), fill=hue, outline=line, width=2); [d.line((px + a * z, py + 46 * z, px + a * z, py + 70 * z), fill=line, width=4) for a in (-22, -10, 6, 16)]; hx, hy = px + 30 * z, py + 18 * z; r = 14 * z
        else:
            d.line((px, py + 30 * z, px - 16 * z, py + 78 * z), fill=line, width=round(5 * z)); d.line((px, py + 30 * z, px + 16 * z, py + 78 * z), fill=line, width=round(5 * z)); d.polygon([(px - 17 * z, py + 34 * z), (px + 17 * z, py + 34 * z), (hx + 13 * z, hy + r), (hx - 13 * z, hy + r)], fill=hue, outline=line)
            up = -34 if any(w in words for w in ("UP", "WAVES", "SHOUTS", "FALLS")) else 0; out = 34 if any(w in words for w in ("HOLDS", "POINTS", "GIVES", "KNOCKS", "HUGS")) else 20; [d.line((px + s * 13 * z, py - 30 * z, px + s * out * z, py + (up if up else (-24 if out > 20 else 14)) * z), fill=line, width=round(5 * z)) for s in (-1, 1)]
        d.ellipse((hx - r, hy - r, hx + r, hy + r), fill=(236, 200, 170) if not fig.get("animal") else hue, outline=line, width=2); look = (0, -5) if "LOOKS UP" in words else (0, 6) if "LOOKS DOWN" in words else (0, 0)
        for s in (-1, 1): d.ellipse((hx + s * r * .4 - 3 * z + look[0], hy - r * .15 - 3 * z + look[1], hx + s * r * .4 + 3 * z + look[0], hy - r * .15 + 3 * z + look[1]), fill=(20, 20, 24))
        glad, sad = any(w in words for w in ("LAUGHS", "SMILES")), "CRIES" in words; d.line((hx - r * .4, hy + r * .5, hx + r * .4, hy + r * .5), fill=(20, 20, 24), width=3) if not glad and not sad else d.arc((hx - r * .5, hy + r * (.1 if glad else .35), hx + r * .5, hy + r * (.7 if glad else .9)), 0 if glad else 180, 180 if glad else 360, fill=(20, 20, 24), width=3)
        if mine: arrow(px + 24 * z, py, dx, dy); faces.append((px, hy - r - 24, words[:26]))
    for i, (w, name) in enumerate(there): shape(i, w, name)      # in front of the people, or nobody sees it
    for at in faces: word(*at)
    if x.get("bubble"): d.ellipse((W * .5, 30, W - 8, 120), fill=(255, 255, 255), outline=line, width=2); word(W * .75, 66, " ".join(x["bubble"].split()[:3]).upper(), small)
    return im

def moments(st):
    """[(shot, second, 0 to 1)]: two of every shot, three of a long one, so that what moved is seen; fewer when there are too many for the sheets."""
    shots, _h = clock(st); out = [(k, a + (b - a) * p, p) for k, a, b in shots for p in ((.1, .5, .9) if b - a >= 3 else (.1, .9))]
    return out if len(out) <= MOST else [(k, a + (b - a) * p, p) for k, a, b in shots for p in (.1, .9)][:MOST]

def sheets(st):
    """The moments of the ugly film as few pictures, each moment with its number and its second."""
    from PIL import Image, ImageDraw
    from whatifs.media import font
    all_, th, out, h = moments(st), _things(st), [], round(PX * H / W)
    for i in range(0, len(all_), ROW * ROWS):
        some = all_[i:i + ROW * ROWS]; sh = Image.new("RGB", (ROW * PX, h * ((len(some) + ROW - 1) // ROW)), (90, 90, 90)); out.append(sh)
        for j, (k, s, t) in enumerate(some):
            im = moment(st, k, t, th); d = ImageDraw.Draw(im); d.rectangle((0, 0, W, 22), fill=(20, 20, 24)); d.text((6, 1), f"{i + j + 1}   {s:.1f} s", font=font(16), fill=(255, 255, 255)); d.rectangle((0, 0, W - 1, H - 1), outline=(20, 20, 24)); sh.paste(im.resize((PX, h), Image.LANCZOS), (PX * (j % ROW), h * (j // ROW)))
    return out

def asked(st):
    """The look's words: who is who, and what is heard at which picture."""
    all_ = moments(st); num = lambda s: next((i for i, (_k, at, _t) in enumerate(all_, 1) if at >= s - .05), len(all_))
    who = "The people: " + "; ".join(f"{f['who'].split(',')[0]} = the {'animal' if f.get('animal') else 'figure'} in {_name(_hues(st)[f['id']])}" for f in st["figures"]) + "."
    return ASK.format(who=who, heard="\n".join(f"{num(s)}. {w}" for s, w in clock(st)[1]) or "nothing")

def _name(hue): return next(n for n, c in HUES.items() if c == hue)

def look(st, ep):
    """What one look at the ugly film says, in the fields of the stranger who sees the finished one (storyview); None = nobody answered."""
    from whatifs import models as M, storypics as PICS
    try:
        with cost_mark(PICS.MARK): r = M.ask_vision("You say what a sketch of a film shows, and nothing else. You never read a word about this film.", asked(st), [PICS._b64(im, ROW * PX) for im in sheets(st)], episode=ep, roles=("gem_flash",))
    except Exception as e: log(f"Short {ep}: the ugly film was not looked at ({scrub(e)[:120]}): it holds nothing", "WARN", ep); return None
    if not isinstance(r, dict) or not all(isinstance(r.get(k), str) and r[k].strip() for k in ("moved", "cause", "wanted", "changed")): log(f"Short {ep}: the look at the ugly film gave no whole answer: it holds nothing", "WARN", ep); return None
    return {"about": f"{r['moved']} Why: {r['cause']}", "happens": [], **{k: str(r.get(k) or "") for k in ("wanted", "changed", "cost")}}

def before(st, ep):
    """THE STORY AS IT GOES TO THE PICTURE MAKER, and a note for its row. A story the desk wrote is not looked at: nobody would mend it. Never raises, holds nothing."""
    if not on() or st.get("ugly") or not VIEW.lines(st) or any(x["id"] == st.get("id") for x in ST.first_list()): return st, ""
    a = look(st, ep)
    if a is None: return st, ""
    lost = VIEW.missed(st, a, ep); st = dict(st, ugly=True)      # looked at once, also when it comes again
    if not lost: log(f"Short {ep}: the ugly film was understood" if lost is not None else f"Short {ep}: nobody set the ugly film beside its story", "INFO", ep); return st, ""
    two = VIEW.anew(st, {"answer": a, "lost": lost}, ep); log(f"Short {ep}: {len(lost)} of {len(VIEW.POINTS)} points of the ugly film were not understood; " + ("its pictures were told anew before one was paid" if two else "nobody had a better picture: it goes on as it is"), "WARN", ep)
    return two or st, "the ugly film did not show " + " and ".join(VIEW.POINTS[k] for k in lost) + (": one or two pictures told anew" if two else "")
