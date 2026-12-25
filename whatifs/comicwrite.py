"""The comic film's writer (JOB 71): the spine, the strangers, the words, the readers and the shot table, each step counted and paid for under one money stop. See docs/CURRENT/SYSTEM.md."""
import re

# ------------------------------------------------------------------ part 1: the counts (Rs 0, before any picture)
WPS = 2.8                       # words a second of the voice, for the clock that stands in before there is a voice
LINE_MOST = 14                  # words in one line
ALL_WORDS = (1700, 2000)        # words in all
VOICE_S = (540, 840)            # the voice's length, 9 to 14 minutes (the arc)
NEW_GAP_S = 9.0                 # the most seconds between two "new" lines (aim 4 to 8)
BEAT_GAP_S = 12.0               # the most seconds without a joke, a hurt or a fact
PLACE_MOST_S, PLACE_MEAN_S = 35.0, 20.0
NAMES_MOST, NAMES_S = 4, 180.0  # the most names said in any three minutes
JOKE_KINDS = (1, 2, 3, 4)       # 1 a giant answer to a tiny wish; 2 a flat word after a big build-up; 3 praised or cursed to the face (the secret); 4 an earlier joke returns, changed
JOKE_SHARE = 0.40               # the most share of all jokes one kind may have
ASK_AT = (1 / 3, 1 / 2)         # the one ask stands between a third and a half of the time
ANSWER_LAST_S = 120.0           # the title's answer only in the last so many seconds


def _say(l): return " ".join(str((l or {}).get("say") or "").split())
def _int(v):
    try: return int(v or 0)
    except (TypeError, ValueError): return 0


def estimate(lines):
    """A clock at WPS words a second, for the time before there is a voice: {"words": [{"w","t0","t1"}], "lines": [{"first","last","who"}]}."""
    words, out = [], []
    for l in lines:
        first = len(words)
        for w in _say(l).split(): k = len(words); words.append({"w": w, "t0": round(k / WPS, 3), "t1": round((k + 1) / WPS, 3)})
        out.append({"first": first, "last": len(words) - 1, "who": str((l or {}).get("who") or "")})
    return {"words": words, "lines": out}


def times(clock):
    """[(t0, t1)] of each line of a clock; a line without words stands at the moment it would begin."""
    W = clock.get("words") or []; end = W[-1]["t1"] if W else 0.0; out = []
    for c in clock.get("lines") or []:
        f, la = _int(c.get("first")), _int(c.get("last"))
        t0 = float(W[f]["t0"]) if 0 <= f < len(W) else (out[-1][1] if out else 0.0)
        out.append((t0, float(W[la]["t1"]) if f <= la < len(W) else t0))
    return out, end


def _gaps(points, most, say):
    return [(a, f"{say} for {b - a:.0f} s") for a, b in zip(points, points[1:]) if b - a > most]


def counts(lines, clock, rows=()):
    """Every count the lines break, each as "at 83 s: ..." (empty = fine). rows = the shot table, whose words on the picture are looked at too."""
    from whatifs import storyshort as SS, wordcheck as WC
    if len(lines) != len(clock.get("lines") or []): return [f"at 0 s: {len(lines)} lines but the clock has {len(clock.get('lines') or [])}"]
    T, end = times(clock); F = []
    at = lambda i: T[i][0]
    F += _gaps([at(i) for i, l in enumerate(lines) if l.get("new")], NEW_GAP_S, "no new line")
    F += _gaps([0.0] + [at(i) for i, l in enumerate(lines) if _int(l.get("joke")) or l.get("hurt") or l.get("fact")] + [end], BEAT_GAP_S, "no joke, hurt or fact")
    runs = []
    for i, l in enumerate(lines):
        p = str(l.get("place") or "")
        if runs and runs[-1][0] == p: runs[-1][2] = T[i][1]
        else: runs.append([p, T[i][0], T[i][1]])
    F += [(a, f"one place ({p}) for {b - a:.0f} s") for p, a, b in runs if b - a > PLACE_MOST_S]
    if runs and end / len(runs) < PLACE_MEAN_S: F.append((0.0, f"places last {end / len(runs):.0f} s on average, under {PLACE_MEAN_S:.0f}"))
    said = [(at(i), str(n).strip().lower()) for i, l in enumerate(lines) for n in (l.get("name") or []) if str(n).strip()]
    for t, _n in said:
        near = {n for u, n in said if t <= u < t + NAMES_S}
        if len(near) > NAMES_MOST: F.append((t, f"{len(near)} names in three minutes: {', '.join(sorted(near))}")); break
    planted, paid = {}, {}
    for i, l in enumerate(lines):
        pay, plant = str(l.get("pay") or "").strip(), str(l.get("plant") or "").strip()
        if pay:
            if pay in planted: paid[pay] = paid.get(pay, 0) + 1
            else: F.append((at(i), f"the pay '{pay}' has no plant before it"))
        if plant and plant not in planted: planted[plant] = at(i)
    F += [(t, f"the plant '{p}' is never paid") for p, t in planted.items() if not paid.get(p)]
    if not any(n >= 2 for n in paid.values()): F.append((0.0, "no plant is paid twice"))
    jokes = [_int(l.get("joke")) for l in lines if _int(l.get("joke"))]
    F += [(0.0, f"the joke kind {k} is never used") for k in JOKE_KINDS if k not in jokes]
    F += [(0.0, f"the joke kind {k} is {100 * jokes.count(k) / len(jokes):.0f}% of the jokes") for k in JOKE_KINDS if jokes and jokes.count(k) / len(jokes) > JOKE_SHARE]
    F += [(at(i), "a joke while somebody can be lost") for i, l in enumerate(lines) if _int(l.get("joke")) and l.get("danger")]
    facts = [at(i) for i, l in enumerate(lines) if l.get("fact")]
    if not [t for t in facts if t < end / 2]: F.append((0.0, "no fact in the first half"))
    if not [t for t in facts if t >= end / 2]: F.append((end / 2, "no fact in the second half"))
    F += [(at(i), "a fact without a source") for i, l in enumerate(lines) if l.get("fact") and not str(l.get("source") or "").strip()]
    asks = [i for i, l in enumerate(lines) if l.get("ask")]
    if len(asks) != 1: F.append((at(asks[1]) if len(asks) > 1 else 0.0, f"{len(asks)} asks, not one"))
    else:
        i = asks[0]
        if not _int(lines[i].get("joke")): F.append((at(i), "the ask is no joke inside the story"))
        if end and not ASK_AT[0] <= at(i) / end <= ASK_AT[1]: F.append((at(i), f"the ask comes at {100 * at(i) / end:.0f}% of the time, not between a third and a half"))
    F += [(at(i), f"the answer comes before the last {ANSWER_LAST_S:.0f} s") for i, l in enumerate(lines) if l.get("answer") and at(i) < end - ANSWER_LAST_S]
    F += [(at(i), f"{len(_say(l).split())} words in one line, over {LINE_MOST}") for i, l in enumerate(lines) if len(_say(l).split()) > LINE_MOST]
    F += [(at(i), f"slop: '{w}'") for i, l in enumerate(lines) for w in SS.slop(_say(l))]
    for kind, where in WC.hard({"title": "", "beats": [{"line": _say(l)} for l in lines]}):
        m = re.search(r"'(.+)'", where); i = next((i for i, l in enumerate(lines) if m and m.group(1).lower() in _say(l).lower()), None)
        F.append((at(i) if i is not None else 0.0, f"unsafe: {kind}, {where}"))
    for r in rows or ():
        m = SS.UNSAFE_PICTURE.search(SS.HARMLESS.sub("", str((r or {}).get("words") or "")))
        if m: i = _int(r.get("line")); F.append((at(i) if 0 <= i < len(T) else 0.0, f"unsafe: a picture says '{m.group(0)}'"))
    n = sum(len(_say(l).split()) for l in lines)
    if not ALL_WORDS[0] <= n <= ALL_WORDS[1]: F.append((0.0, f"{n} words in all, not {ALL_WORDS[0]} to {ALL_WORDS[1]}"))
    if not VOICE_S[0] <= end <= VOICE_S[1]: F.append((end, f"the voice lasts {end:.0f} s, not {VOICE_S[0]} to {VOICE_S[1]}"))
    return [f"at {t:.0f} s: {say}" for t, say in sorted(F, key=lambda x: x[0])]


# ------------------------------------------------------------------ part 2: the price and the money stop
KEEP_INR, STOP_INR = 185.0, 450.0      # what the voice, the pictures and the looks still need after the words; the most one film may cost
STEP_INR = {"spine": 28, "strangers": 7, "mend": 18, "words": 60, "weak": 14, "readers": 10, "bored": 14, "shots": 31, "reshoot": 7}      # the usual rupees of each step (steps 2 to 10)
ROLE = {"spine": ("story_writer",), "strangers": ("gem_pro", "story_reader"), "mend": ("story_writer",), "words": ("story_writer",), "weak": ("story_writer",),
        "readers": ("gem_pro", "story_reader"), "bored": ("story_writer",), "shots": ("story_reader",), "reshoot": ("story_reader",)}
CALLS = {"strangers": 2, "words": 3, "readers": 2, "shots": 3}      # calls a step makes; each is sized at its share of the step's rupees
LEFT_OUT = ("bored",)                   # the only step that is left out, not held, when the money has no room for it
MIN_TOKENS = 1000                       # no step is asked for a shorter answer than this, whatever its rupees say


class Held(RuntimeError):
    """The writing stops here: the money has no room for the next call, a reply could not be read twice, or the story does not hold."""


def answers(role):
    """(provider "c" or "g", the family or Google model) that would really answer a role: the first of the chain models.route gives it."""
    from whatifs import models as M
    chain = M.route(role)[0]
    if chain in M.CHAINS: return M.CHAINS[chain][0]
    return ("g", chain) if chain.startswith("gem") else ("c", chain)


def _usd_m(role):
    from whatifs import models as M
    prov, r = answers(role)
    if prov == "c": p = M.prices(r); return float(p["in"]), float(p["out"])
    pin, pout, _pro = M._gem_prices(r, M.model(r)); return float(pin), float(pout)


def price(route, tokens=None):
    """Rupees of a call of a role: tokens = (input, output); None = a million of each. The price is that of the model that would really answer (models.route),
    read from models.prices or models._gem_prices, times the cell USD_INR. No model is named here."""
    from whatifs.core import S
    i, o = (1e6, 1e6) if tokens is None else tokens; pin, pout = _usd_m(route)
    return (float(i) * pin + float(o) * pout) / 1e6 * S("USD_INR", float)


def _in(system, prompt):
    from whatifs import models as M
    return M.est_tokens(system) + M.est_tokens(prompt)


def think(role):
    """The thinking room a call of the role may fill on top of its answer (models: think_cap for Claude, THINK_ROOM for Gemini); it is paid like the answer."""
    from whatifs import models as M
    prov, _r = answers(role)
    return M.think_cap(role, M.effort_for(role, M.route(role)[1])) if prov == "c" else M.THINK_ROOM


def sized(role, rs, system, prompt):
    """The max_tokens at which a call's usual cost (its input and a full answer) is rs rupees; never under MIN_TOKENS."""
    per = price(role, (0, 1))
    return max(MIN_TOKENS, int((rs - price(role, (_in(system, prompt), 0))) / per)) if per > 0 else MIN_TOKENS


def most(role, system, prompt, max_tokens):
    """The most a call can cost: its input, its max_tokens full and its thinking room full."""
    return price(role, (_in(system, prompt), int(max_tokens) + think(role)))


def _spent(ep):
    from whatifs import setfilm as SF
    from whatifs.core import flush_costs
    flush_costs(); return SF._spent(ep)


class Purse:
    """The money stop of one film's writing: before each call, what the film has cost + the most this call can cost + keep must stay at most stop.
    No room: step 8 ("bored") is left out (None); any other step raises Held and the ask is not called."""
    def __init__(self, ep, spent=None, keep=KEEP_INR, stop=STOP_INR):
        self.ep, self.spent, self.keep, self.stop = ep, spent or _spent, float(keep), float(stop); self.usual = self.top = 0.0; self.left = []

    def call(self, ask, step, system, prompt, role=None):
        role = role or ROLE[step][0]; mt = sized(role, STEP_INR[step] / CALLS.get(step, 1), system, prompt); need = most(role, system, prompt, mt); had = float(self.spent(self.ep) or 0)
        if had + need + self.keep > self.stop:
            why = f"Rs {had:.0f} spent + Rs {need:.0f} at most for {step} + Rs {self.keep:.0f} kept is over Rs {self.stop:.0f}"
            if step in LEFT_OUT: self.left.append(f"{step} left out: {why}"); return None
            raise Held(f"money: {why}")
        self.usual += price(role, (_in(system, prompt), mt)); self.top += need
        return ask(role, prompt, system=system, max_tokens=mt, episode=self.ep, step=step)
