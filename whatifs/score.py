"""THE MUSIC FOLLOWS THE STORY: a long film's score, part by part (borders, moods, pieces, joins, tension, one silence, the bed's level). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import re
import numpy as np

from whatifs import storysound as SS

FPS = 30
LONG_S = 120.0
PART_MIN_S, PART_MAX_S, CUT_S, TARGET_S = 30.0, 75.0, 80.0, 52.5
FADE_OUT_S, JOIN_RAMP_S, RESET_BLEND_S, QUIET_EDGE_S, SILENCE_EDGE_S, MOMENT_EDGE_S = 0.6, 0.025, 0.25, 0.05, 0.3, 0.2
RISE_DB, RESET_DB, QUIET_DB = 2.5, 2.0, 2.0
MOODS = ("EPIC", "MYSTERY", "TENDER", "PLAYFUL")          # in this order, ties and second choices fall this way
EPIC_TOKENS = {"run", "running", "run2", "panic", "fall", "falling", "jump_back", "chase", "chasing", "chased", "urgent", "defiant", "triumphant", "awed"}      # K19: and the narrator's own words (telling.DIVIDE)
MYSTERY_TOKENS = {"scared", "surprised", "stiff", "freeze", "frozen", "low", "afraid", "stunned", "dread"}
PLAYFUL_TOKENS = {"happy", "laugh", "laughing", "sly", "amused", "smile", "wicked", "quick", "friend", "celebrate", "sly_look", "clap", "delighted"}
CHASES = ("run", "tow", "strap", "stop")          # the hand-made scenes in which somebody is chased or swept along (whatifs/stage/own_NAME.js)
TENDER_TOKENS = {"sad", "comfort", "hug", "warm", "warmly", "soft", "softly", "breaking", "break", "cry", "tender", "troubled"}
RUN_TOKENS = {"run", "running", "run2"}
GOING = ("run", "walk_rec", "walk", "sneak", "dive", "push")
QUIET_TONES = {"quiet", "soft", "low", "whisper"}
HAPPY_FACES = {"happy", "laugh"}
END_FADE_S = 0.6       # K19: the film's last music is let go, not chopped at its last frame


def _tok(v):
    return str(v or "").strip().lower()


def _words_of(v):
    return re.findall(r"[a-z]+(?:_[a-z]+)?", str(v or "").lower())


def _token_mood(tok):
    if tok in EPIC_TOKENS:
        return "EPIC"
    if tok in MYSTERY_TOKENS:
        return "MYSTERY"
    if tok in TENDER_TOKENS:
        return "TENDER"
    if tok in PLAYFUL_TOKENS:
        return "PLAYFUL"
    return ""


def _deed_mood(tok, kind=""):
    if tok == "jump" and kind == "crowd":
        return "EPIC"
    return _token_mood(tok)


def _frame(t):
    return round(float(t) * FPS) / FPS


def _clock_lines(clock):
    """[(start, end)] of the clock's lines, [] = no clock to read."""
    try:
        words, lines = (clock or {}).get("words") or [], (clock or {}).get("lines") or []
        out = []
        for ln in lines:
            a, b = int(ln["first"]), int(ln["last"])
            if 0 <= a <= b < len(words):
                out.append((float(words[a]["t0"]), float(words[b]["t1"])))
        if not out and words:
            out = [(float(words[0]["t0"]), float(words[-1]["t1"]))]
        return out
    except (KeyError, IndexError, TypeError, ValueError):
        return []


def _line_spans(script, clock, total):
    """[(start, end, its line dict)] for the film's lines, on the clock."""
    lines = script.get("lines") or ((script.get("paper") or {}).get("lines") if isinstance(script.get("paper"), dict) else None) or []
    spans = _clock_lines(clock)
    out = []
    for i in range(max(len(lines), len(spans))):
        if i < len(spans):
            a, b = spans[i]
        elif lines:
            a, b = i * total / len(lines), (i + 1) * total / len(lines)
        else:
            break
        out.append((a, b, lines[i] if i < len(lines) and isinstance(lines[i], dict) else {}))
    return out


def _row_spans(script, clock, total, line_spans):
    """[(start, end, row)] in seconds: the shots' own spans where they can be read, else one row a line on the clock."""
    rows = script.get("rows") or []
    if not rows:
        return []
    try:
        from whatifs.comicshots import spans
        got = [(a / FPS, b / FPS, r) for r, (a, b) in zip(rows, spans(rows, clock, FPS))]
        if len(got) == len(rows) and all(b > a >= 0 for a, b, _r in got):
            return got
    except Exception:
        pass
    starts = []
    for i, r in enumerate(rows):
        try:
            li = int(r.get("line"))
            starts.append(line_spans[li][0] if 0 <= li < len(line_spans) else i * total / len(rows))
        except (TypeError, ValueError):
            starts.append(i * total / len(rows))
    starts[0] = 0.0
    return [(a, starts[i + 1] if i + 1 < len(starts) else total, r) for i, (a, r) in enumerate(zip(starts, rows))]


def _place_of(row):
    return _tok(row.get("place") or row.get("set"))


def _place_changes(rows_spans):
    out, prev = [], ""
    for a, _b, r in rows_spans:
        p = _place_of(r)
        if p and prev and p != prev:
            out.append(float(a))
        if p:
            prev = p
    return out


def _chapter_times(script, total, line_spans):
    paper = script.get("paper") if isinstance(script.get("paper"), dict) else {}
    chapters = script.get("chapters") or paper.get("chapters") or []
    out = []
    for c in chapters:
        if not isinstance(c, dict) or isinstance(c.get("line"), bool):
            continue
        try:
            li = int(c.get("line"))
        except (TypeError, ValueError):
            continue
        if 0 <= li < len(line_spans):
            t = _frame(line_spans[li][0])
            if 0.0 <= t < total:
                out.append(t)
    out = sorted(set(out))
    if out and out[0] > 0.0:
        out = [0.0] + out
    return out


def _place_borders(changes, total):
    """Borders at changes of place so that each part lasts 30 to 75 s where the places allow it."""
    cand, borders, start = sorted(set(changes)), [0.0], 0.0
    while total - start > PART_MAX_S + 1e-9:
        inside = [t for t in cand if start + PART_MIN_S - 1e-9 <= t <= start + PART_MAX_S + 1e-9]
        if inside:
            nxt = min(inside, key=lambda t: (abs(t - (start + TARGET_S)), t))
        else:
            future = [t for t in cand if t > start + 1e-9]
            if not future:
                break
            nxt = min(future, key=lambda t: (abs(t - (start + TARGET_S)), t))
        if nxt <= start + 1e-9 or nxt >= total - 1e-9 or total - nxt < PART_MIN_S - 1e-9:
            break
        borders.append(float(nxt)); start = float(nxt)
    return borders


def _cut_long(borders, total, changes):
    """Every part over 80 s is cut at the change of place nearest its middle, again and again."""
    borders = list(borders)
    for _ in range(200):
        pts, cut = borders + [total], None
        for a, b in zip(pts, pts[1:]):
            if b - a > CUT_S + 1e-9:
                inside = [t for t in changes if a + 1e-9 < t < b - 1e-9]
                if inside:
                    cut = min(inside, key=lambda t: (abs(t - (a + b) / 2), t)); break
        if cut is None:
            break
        borders.append(float(cut)); borders.sort()
    return borders


def _borders(script, clock, total, rows_spans, line_spans):
    changes = _place_changes(rows_spans)
    borders = _chapter_times(script, total, line_spans) or _place_borders(changes, total)
    return _cut_long(borders, total, changes)


def _deeds_of(row):
    """Every deed word a row carries: its people's poses and actions, its move, its beats' and its crowd's deeds."""
    out = []
    for p in row.get("who") or []:
        if isinstance(p, dict):
            out += [_tok(p.get(k)) for k in ("pose", "action", "deed", "move")]
    out.append(_tok(row.get("move")))
    for b in row.get("beats") or []:
        if isinstance(b, dict):
            out += [_tok(b.get(k)) for k in ("pose", "action", "deed")]
    for c in row.get("crowd") or []:
        if isinstance(c, dict):
            out += [_tok(c.get(k)) for k in ("deed", "action")]
    return [t for t in out if t]


def _weights(a, b, rows_spans, line_spans):
    """(seconds a part's moods are voted for, its faces): the rows' faces and deeds and the lines' tones, by weight of seconds."""
    w = {m: 0.0 for m in MOODS}
    faces = []
    def add(mood, dur):
        if mood and dur > 0:
            w[mood] += dur
    for ra, rb, r in rows_spans:
        dur = min(b, rb) - max(a, ra)
        if dur <= 0:
            continue
        kind = _tok(r.get("kind"))
        for p in r.get("who") or []:
            if isinstance(p, dict) and _tok(p.get("face")):
                faces.append((_tok(p.get("face")), dur)); add(_token_mood(_tok(p.get("face"))), dur)
        for bt in r.get("beats") or []:
            if isinstance(bt, dict) and _tok(bt.get("face")):
                faces.append((_tok(bt.get("face")), dur)); add(_token_mood(_tok(bt.get("face"))), dur)
        for tok in _deeds_of(r):
            add(_deed_mood(tok, kind), dur)
        if kind == "scene":
            if str(r.get("own") or "") in CHASES or isinstance(r.get("own"), dict) and str(r["own"].get("name") or "") in CHASES:
                add("EPIC", 2 * dur)                               # a hand-made scene somebody is chased in
            goers = sum(1 for p in r.get("who") or [] if isinstance(p, dict) and _tok(p.get("action")) in GOING and p.get("to_spot"))
            if goers >= 2:
                add("EPIC", dur)                                   # a hand-made scene of a chase: two or more going somewhere
            try:
                li = int(r.get("line"))
                said = str((line_spans[li][2] or {}).get("say") or "") if 0 <= li < len(line_spans) else ""
            except (TypeError, ValueError):
                said = ""
            if re.search(r"\bchas(?:e|es|ed|ing)\b", f"{r.get('wants') or ''} {said}".lower()):
                add("EPIC", dur)
    from whatifs import stagesound as SO      # K19: what the writer marked on a line is the story's turn; a tone stands only where the narrator's feeling turns
    for la, lb, ld in line_spans:
        dur = min(b, lb) - max(a, la)
        if dur <= 0:
            continue
        if _tok(ld.get("face")):
            faces.append((_tok(ld.get("face")), dur)); add(_token_mood(_tok(ld.get("face"))), dur)
        for tok in _words_of(ld.get("tone")):
            add(_token_mood(tok), dur)
        if SO._truthy(ld.get("danger")) or ld.get("felt") == "suspense": add("MYSTERY", dur)
        if SO._truthy(ld.get("sad")) or ld.get("felt") == "warm": add("TENDER", dur)
        if ld.get("strike") and la >= a + 2 * (b - a) / 3 - 1e-9:
            add("MYSTERY", dur)
    return w, faces


def _raw(w, none="PLAYFUL"):
    best, bestw = "", 0.0
    for m in MOODS:
        if w.get(m, 0.0) > bestw + 1e-12:
            best, bestw = m, w[m]
    return best or none


def _second(w, raw):
    best, bestw = "", -1.0
    for m in MOODS:
        if m != raw and w.get(m, 0.0) > bestw + 1e-12:
            best, bestw = m, w.get(m, 0.0)
    return best or "EPIC"


def _levels(parts, strikes):
    """A part's starting level: the bed's own, RESET_DB lower where a strike stands on its first frame; what follows a strike inside a part: _part_gain_db. Never added up: a film with ten strikes must not fade away."""
    return [-RESET_DB if any(abs(t - a) < 1e-9 for t in strikes) else 0.0 for a, _b in parts]


def _deep_of(script, clock, total=None):
    """(when the one biggest deed lands, its silence from, to) of the film (RULES 39), or None."""
    try:
        from whatifs import stagesound as SO
        every = SO.moments(script); k = SO.deep_index(every, SO._lines_of(script))
        m = every[k]; h = SO.lands(m, clock)
        short = (total is not None and total < SO.SHORT_S) or str((script or {}).get("kind") or "").strip().lower() == "short"
        return None if h is None else (float(h), *(float(x) for x in SO.hush_window(h, m, True, short)))
    except Exception:
        return None


def _moment_landings(script, clock, total=None):
    """[(when it lands, its silence [from, to])] of the film's big moments, shortened as stagesound plays them (one deep, the rest breaths; counted on 23 films, 27 Dec 2026); [] = none that can be placed."""
    try:
        from whatifs import stagesound as SO
        out = []; every = SO.moments(script); deep = SO.deep_index(every, SO._lines_of(script)); short = (total is not None and total < SO.SHORT_S) or str((script or {}).get("kind") or "").strip().lower() == "short"
        for k, m in enumerate(every):
            h = SO.lands(m, clock)
            if h is None:
                continue
            try:
                s, e = SO.hush_window(h, m, k == deep, short)
            except (TypeError, ValueError):
                s = e = h
            out.append((float(h), (float(s), float(e))))
        return out
    except Exception:
        return []


def _overlaps(spans, a, b):
    return any(s < b - 1e-9 and a < e - 1e-9 for s, e in spans)


def _silent(script, clock, total, rows_spans, line_spans, landings):
    """One stretch of no music, 6 to 10 s, right before the last big moment (else the last strike), never while somebody runs."""
    strikes = [a for a, _b, d in line_spans if d.get("strike")]
    anchor = max((h for h, _s in landings), default=None)
    if anchor is None:
        anchor = max(strikes, default=None)
    if anchor is None or anchor <= 0:
        return None
    runs = [(a, b) for a, b, r in rows_spans if any(t in RUN_TOKENS for t in _deeds_of(r))]
    ends = sorted({float(anchor)} | {s for s, _e in runs if s < anchor}, reverse=True)
    for end in ends:
        end = min(end, total)
        for dur in (8.0, 7.0, 6.0):
            start = end - dur
            if start >= -1e-9 and not _overlaps(runs, start, end):
                return [round(start, 3), round(end, 3)]
    return None


# ------------------------------------------------------------------ no comedy music (PLAY_MUSIC_ON FALSE, 1 Jan 2027; told painted films only)
FUNNY_TOKENS = {"laugh", "laughing", "amused", "teases", "teasing", "comic", "deadpan"}      # a joke's own words; gladness is a feeling, no joke
DRY_S, DRY_SLACK_S, DRY_SHARE = 20.0, 4.0, 1 / 3      # so long a funny place stands without music, and so much of a film at most
LOW_DB, NEAR_DB = 6.0, 1.5      # a bed nobody asked for lies so much lower; the rooms and the deeds of a funny place stand so much nearer
GAP_S, LATE_S, END_KEPT_S, RETURN_S = 3.0, 6.0, 8.0, 1.2      # two jokes so near are one place; so long the music waits for the next feeling; the film's last seconds keep theirs; within so long the music finds its stroke


def grown(script):
    """Is this a told film of our painters or of our own 3D kit under the new way: no comedy music anywhere, a funny place without any?"""
    from whatifs import kit3d as KT, paintfilm as PF
    from whatifs.core import S
    return (PF.is_painted(script) or KT.is_kit(script)) and not S("PLAY_MUSIC_ON", bool)


def plain_mood(script, mood):
    """The mood as it may be laid: the comedy pieces never in such a film."""
    return ("TENDER" if mood == "PLAYFUL" else mood or "MYSTERY") if grown(script) else mood or "PLAYFUL"


def _without_comedy(w):
    """(mood, second mood, low) of a part's or a Short's votes: gladness is warm, nothing said is a low mystery."""
    glad, rest = w.get("PLAYFUL", 0.0) > 0, dict(w, PLAYFUL=0.0)
    mood = _raw(rest, "TENDER" if glad else "MYSTERY"); second = _second(rest, mood)
    if rest.get(second, 0.0) <= 0: second = "TENDER" if mood != "TENDER" else "MYSTERY"
    return mood, second, not any(rest.values())


def one_mood(script, clock, total, known):
    """(the one mood of a film that is not scored, its level in dB): its palette's, else its own lines' and deeds', else MYSTERY, low."""
    if not grown(script): return known or "PLAYFUL", 0.0
    if known: return plain_mood(script, known), 0.0
    lines = _line_spans(script, clock, float(total)); mood, _second_mood, low = _without_comedy(_weights(0.0, float(total), _row_spans(script, clock, float(total), lines), lines)[0])
    return mood, -LOW_DB if low else 0.0


def _felt(ld):
    """Does this line ask for music: danger, size or a feeling?"""
    from whatifs import stagesound as SO
    return bool(any(SO._truthy(ld.get(k)) for k in ("danger", "sad", "strike", "climax", "hurt", "still")) or _tok(ld.get("felt")) or any(_token_mood(t) in ("EPIC", "MYSTERY", "TENDER") for t in [_tok(ld.get("face"))] + _words_of(ld.get("tone"))))


def _funny(ld):
    """A joke, and nobody in danger or hurt in it."""
    from whatifs import stagesound as SO
    if any(SO._truthy(ld.get(k)) for k in ("danger", "sad", "strike", "climax", "hurt", "still")) or _tok(ld.get("felt")) == "suspense": return False
    return SO._truthy(ld.get("joke")) or any(t in FUNNY_TOKENS for t in [_tok(ld.get("face"))] + _words_of(ld.get("tone")))


def funny_places(script, clock, total, back=()):
    """[(from, to)] of the funny places, each from its first joke's first word to the line the music comes back on; back = seconds it must be there again (the great blow)."""
    lines = _line_spans(script, clock, float(total)); out = []; end = float(total) - END_KEPT_S
    for i, (a, _b, ld) in enumerate(lines):
        if not _funny(ld): continue
        b = lines[i + 1][0] if i + 1 < len(lines) else float(total)
        if out and a - out[-1][1] <= GAP_S and not any(_felt(x) and not _funny(x) for s, _e, x in lines if out[-1][1] - 1e-9 <= s < a - 1e-9): out[-1][1] = b
        else: out.append([a, b])
    for x in out:
        nxt = next((s for s, _e, ld in lines if s >= x[1] - 1e-9 and _felt(ld) and not _funny(ld)), None)
        if nxt is not None and nxt - x[1] <= LATE_S: x[1] = nxt
        x[1] = min([x[1], end] + [float(t) for t in back if x[0] < float(t) < x[1]])
    return [(round(a, 3), round(b, 3)) for a, b in out if b - a >= 2.0]


def _dry_and_low(places, room):
    """([(from, to)] without music, [(from, to)] with a low bed): each place DRY_S at most, all together no more than `room` seconds; a rest too short for a bed of its own gives the music back."""
    lens = [b - a for a, b in places]; most = lambda x: x if x <= DRY_S + DRY_SLACK_S else DRY_S
    allow = DRY_S + DRY_SLACK_S
    while allow > 0 and sum(min(most(x), allow) for x in lens) > room: allow -= 0.5
    dry, low = [], []
    for (a, b), x in zip(places, lens):
        d = min(most(x), allow)
        if d >= 2.0: dry.append((a, b if d == x else a + d))      # the whole place: its own end, to the sample
        else: d = 0.0
        if b - a - d >= DRY_SLACK_S: low.append((a + d, b))
    return dry, low


def _stroke_after(y, t):
    """The second within RETURN_S after `t` at which the music itself strikes hardest: its clean entry; `t` where it only flows."""
    sr = SS._SR; w = int(0.02 * sr); i = max(0, int(t * sr)); seg = np.asarray(y[i:i + int(RETURN_S * sr)], dtype=np.float64); k = len(seg) // w
    if k < 6: return t
    env = np.sqrt(np.mean(seg[:k * w].reshape(k, w) ** 2, axis=1)); rise = env[1:] - env[:-1]; j = int(np.argmax(rise))
    return t + (j + 1) * w / sr if rise[j] > 0.5 * float(env.mean()) > 0 else t


def rests(script, clock, total, name, y, heard=(), rooms=None, back=()):
    """(music, hits, rooms) with the funny places as they are heard by a grown-up: no piece of music, the place's own sound and the deeds a little nearer; a long one gets a low bed after DRY_S; the music comes back on its own stroke."""
    heard = list(heard)
    places = funny_places(script, clock, total, back) if grown(script) else []
    if not places: return y, heard, rooms
    sr = SS._SR; y = np.array(y, dtype=np.float64); n = len(y); w = int(0.1 * sr)
    still = sum(w / sr for i in range(0, n - w, w) if not np.any(np.abs(y[i:i + w]) > 1e-6) and not any(a <= i / sr < b for a, b in places))      # what is silent already counts
    dry, low = _dry_and_low(places, max(0.0, float(total) * DRY_SHARE - still - RETURN_S / 2 * len(places)))      # the music waits a moment for its stroke: that counts too
    def level(x, a, b, to, out_s, in_s):
        """`x` at `to` of itself from a to b, reached in out_s before, left in in_s after."""
        t = np.arange(max(0, int((a - out_s) * sr)), min(n, int((b + in_s) * sr) + 1)); x[t] = x[t] * np.interp(t / sr, [a - out_s, a, b, b + in_s], [1.0, to, to, 1.0])
    src = y.copy(); ends = {b: _stroke_after(src, b) for _a, b in places}; begun = {a for a, _b in low}
    for a, b in dry: level(y, a, ends.get(b) or (b if b in begun else _stroke_after(src, b)), 0.0, 0.5, 0.02)
    lines = _line_spans(script, clock, float(total))
    for a, b in low:
        b2 = ends.get(b, b); i, j = int(a * sr), min(n, int(b2 * sr)); level(y, a, b2, 0.0, 0.02 if any(abs(a - e) < 1e-6 for _s, e in dry) else 0.5, 0.02)
        mood = "TENDER" if any(_tok(ld.get("felt")) == "warm" or _token_mood(_tok(ld.get("face"))) == "PLAYFUL" for s, e, ld in lines if s < b and e > a) else "MYSTERY"
        m = j - i + 4 * sr; x = SS.piece(mood, m, name); x = np.asarray(x if x is not None else SS.tune(mood, m, SS._rng(name, mood, "low")), dtype=np.float64)
        first = np.abs(x[:4 * sr]) > 0.25 * float(np.sqrt(np.mean(x ** 2)) + 1e-12); x = x[int(np.argmax(first)) if first.any() else 0:][:j - i]; x = np.pad(x, (0, j - i - len(x)))      # from its first tone: no more silence than is meant
        k = np.arange(j - i) / sr; y[i:j] += x * 10 ** (-LOW_DB / 20) * np.minimum(1.0, np.minimum(k / 0.8, k[::-1] / 0.6))
    near = 10 ** (NEAR_DB / 20)
    if rooms is not None:
        rooms = np.array(rooms, dtype=np.float64); t = np.arange(len(rooms)) / sr; up = np.ones(len(rooms))
        for a, b in places: up = np.maximum(up, np.interp(t, [a - 0.5, a, b, b + 0.5], [1.0, near, near, 1.0]))
        rooms = rooms * up
    return y, [dict(h, gain=h.get("gain", 1.0) * near) if any(a <= h["t"] < b for a, b in places) else h for h in heard], rooms


LIVELY = ("EPIC", "PLAYFUL")      # these come in at their strongest clean entry ("enter_at", measured, on the piece's line); a quiet scene keeps the quiet run-up
LEAN = 0.25      # of a part's seconds: the share its story's kind has in the choice of its music


def plan(script, clock, total):
    """The film's score as one plan: {"parts": [[from, to, mood, level_db]], "weights", "silent", "strikes", "moments", ...}."""
    script, total = script or {}, float(total or 0)
    if total <= 0:
        return {"parts": [], "weights": [], "faces": [], "silent": None, "strikes": [], "moments": [], "silences": [], "total": total}
    line_spans = _line_spans(script, clock, total)
    rows_spans = _row_spans(script, clock, total, line_spans)
    borders = _borders(script, clock, total, rows_spans, line_spans)
    pts = list(zip(borders, borders[1:] + [total]))
    weights, faces, moods, seconds = [], [], [], []
    from whatifs import tellkind as TK
    lean = TK.MOOD.get(TK.of(script.get("paper")), ""); own, low = grown(script), []
    if own and lean == "PLAYFUL": lean = ""
    for a, b in pts:
        w, f = _weights(a, b, rows_spans, line_spans)
        if own: low.append(_without_comedy(w)[2])
        if lean: w[lean] += LEAN * (b - a)      # the kind of the story decides where the part's own faces and deeds nearly tie
        m, second = _without_comedy(w)[:2] if own else (_raw(w), None)
        weights.append(w); faces.append(f); moods.append(m); seconds.append(second or _second(w, m))
    if moods and moods[-1] == "PLAYFUL":
        seen = [f for f, d in faces[-1] if d > 0]
        if not (seen and all(f in HAPPY_FACES for f in seen)):                    # the last part: tender or epic, unless every face is happy
            w = weights[-1]
            moods[-1] = "TENDER" if w.get("TENDER", 0.0) > w.get("EPIC", 0.0) else "EPIC"
    for i in range(1, len(moods) - 1):                                            # never the same mood three parts running
        if moods[i - 1] == moods[i] == moods[i + 1]:
            moods[i] = seconds[i]
    strikes = [a for a, _b, d in line_spans if d.get("strike")]
    levels = _levels(pts, strikes)
    landings = _moment_landings(script, clock, total)
    from whatifs import stagesound as SO
    still, i = [], 0
    while i < len(rows_spans):
        if not (isinstance(rows_spans[i][2], dict) and rows_spans[i][2].get("still_world") is True):
            i += 1; continue
        j = i
        while j + 1 < len(rows_spans) and isinstance(rows_spans[j + 1][2], dict) and rows_spans[j + 1][2].get("still_world") is True:
            j += 1
        start, end = float(rows_spans[i][0]), float(rows_spans[j][1])
        cand = [h for h, _s in landings if end - 1.5 - 1e-9 <= h <= end + 1e-9]
        still.append([round(SO.stops_at(start, [h for h, _s in landings]), 3), round(end, 3), round(max(cand) if cand else end, 3)])
        i = j + 1
    return {"parts": [[a, b, m, lv] for (a, b), m, lv in zip(pts, moods, levels)], "weights": weights, "faces": faces, "low": [i for i, x in enumerate(low) if x],
            "silent": _silent(script, clock, total, rows_spans, line_spans, landings), "strikes": strikes,
            "moments": [h for h, _s in landings], "silences": [(h, s[0], s[1]) for h, s in landings], "deep": _deep_of(script, clock, total), "still": still,
            "rows_spans": rows_spans, "line_spans": line_spans, "total": total}


def sections(script, clock, total):
    """[[from, to, mood, level_db]] covering the whole film: the borders, the mood of each part and the level it begins at."""
    return [[round(a, 3), round(b, 3), m, round(float(lv), 3)] for a, b, m, lv in plan(script, clock, total)["parts"]]


def silent_stretch(script, clock, total):
    """[from, to] of the one stretch of no music at all (rooms only), or None where there is nowhere to put it."""
    return plan(script, clock, total)["silent"]


def on(script, total):
    """Is this film scored: the switch on, over 120 s, with rows. A Short and a film without rows are never scored."""
    if not (script or {}).get("rows") or float(total or 0) <= LONG_S:
        return False
    from whatifs.core import S
    return bool(S("SCORE_ON", bool))


def _piece_readable(piece):
    """True when `piece` is a dict without a file path (synthetic tests) or its audio file exists and can be opened."""
    if not isinstance(piece, dict) or not piece.get("file"):
        return True
    try:
        import os, soundfile as sf
        path = os.path.join(SS.PIECES, str(piece["file"]))
        return os.path.exists(path) and sf.info(path).frames > 0
    except Exception:
        return False


def _piece_duration(piece):
    if isinstance(piece, dict):
        dur = piece.get("duration")
        if isinstance(dur, (int, float)) and dur > 0:
            return float(dur)
        if piece.get("file"):
            try:
                import os, soundfile as sf
                return float(sf.info(os.path.join(SS.PIECES, str(piece["file"]))).duration)
            except Exception:
                return None
    return None


def _break_offset(piece, delta):
    """Where in `piece` a part begins so that its breaks_at lands `delta` seconds into the part (the loop of fetch_piece overlaps its ends)."""
    breaks, dur = float(piece["breaks_at"]), _piece_duration(piece)
    if delta <= breaks or not dur:
        return max(0.0, breaks - delta)
    return (breaks - delta) % (dur - min(1.5, dur / 3))


def _pick_piece(mood, name, prev, used, moments=(), part_start=0.0, part_end=0.0, calm=False):
    """(its piece dict or None, its name, where in it this part begins): no piece twice in one film unless the mood has no other;
    a piece used again begins at another place of it; an EPIC piece's breaks_at lands on the part's marked big moment where known;
    unreadable files are skipped; none we have = tune() ("tune")."""
    try:
        choices = [x for x in SS._choices(mood, name) if _piece_readable(x)]
    except Exception:
        choices = []
    if calm: choices = [x for x in choices if x.get("name") not in SS.GREAT] or choices      # K19: a quiet kind is no boss battle, also not by chance
    # Prefer a piece not yet used anywhere in this film; fall back to != prev, then choices[0].
    picked = next((x for x in choices if not used.get(str(x.get("name") or ""))), None)
    if picked is None:
        picked = next((x for x in choices if str(x.get("name") or "") != prev), choices[0] if choices else None)
    pname = str((picked or {}).get("name") or "tune")
    offset = float((picked or {}).get("enter_at") or 0) if mood in LIVELY and not calm else 0.0
    if used.get(pname): offset = float(SS._rng(name, pname, used[pname]).uniform(8.0, 24.0))
    breaks_at = (picked or {}).get("breaks_at") if mood == "EPIC" else None
    if isinstance(breaks_at, (int, float)) and breaks_at >= 0 and moments:
        inside = [float(h) for h in moments if float(part_start) < float(h) <= float(part_end)]
        if inside:
            offset = _break_offset(picked, inside[0] - float(part_start))
    return picked, pname, offset


def _tune_slice(mood, n, offset, seed):
    off = int(round(offset * SS._SR))
    y = np.asarray(SS.tune(mood, n + off, SS._rng(seed, mood, "tune")), dtype=np.float64)
    if len(y) < off + n:
        y = np.pad(y, (0, off + n - len(y)))
    return y[off:off + n]


def fetch_piece(piece, mood, n, offset, seed):
    """`n` samples of `piece` (a row of storysound's list) begun `offset` seconds into it, wrapping with a short crossfade
    where the piece runs out; no piece, or one that cannot be read = the mood's tune begun there."""
    if piece is None:
        return _tune_slice(mood, n, offset, seed)
    try:
        import os, soundfile as sf
        y, r = sf.read(os.path.join(SS.PIECES, str(piece.get("file") or "")), dtype="float64")
        y = y.mean(1) if y.ndim > 1 else y
        if r != SS._SR and len(y):
            y = np.interp(np.linspace(0, len(y) - 1, int(len(y) * SS._SR / r)), np.arange(len(y)), y)
    except Exception:
        return _tune_slice(mood, n, offset, seed)
    if not len(y):
        return _tune_slice(mood, n, offset, seed)
    start = int(round(offset * SS._SR)) % len(y)
    if start + n <= len(y):
        return np.array(y[start:start + n], dtype=np.float64)
    out = np.array(y[start:], dtype=np.float64)
    fade = max(1, min(int(1.5 * SS._SR), len(y) // 3, len(out)))
    while len(out) < n:
        need = n - len(out)
        seg = y[:need + fade] if len(y) >= need + fade else np.resize(y, need + fade)
        k = min(fade, len(out), len(seg))
        if k > 0:
            u = np.linspace(0, np.pi / 2, k)
            out[-k:] = out[-k:] * np.cos(u) + seg[:k] * np.sin(u)
            out = np.concatenate([out, seg[k:]])
        else:
            out = np.concatenate([out, seg])
    return out[:n]


def _part_gain_db(a, b, level, i0, i1, pl):
    """The tension of one part, sample by sample in dB: risen evenly by 2.5 dB to its strike or its last line, begun again
    2 dB lower after a strike (blended over a quarter second, so no step), and 2 dB less under a quiet, soft, low or whispered line."""
    sr = SS._SR
    t = np.arange(i0, i1) / sr
    db = np.full(len(t), float(level))
    strikes = [s for s in pl["strikes"] if a + 1e-9 < s < b - 1e-9]
    bounds = [a] + strikes + [b]
    starts = [float(level)]
    for _s in strikes:
        starts.append(-RESET_DB)      # 2 dB under the bed after every strike, never added up
    last_end = max([lb for la, lb, _d in pl["line_spans"] if lb > a + 1e-9 and la < b - 1e-9], default=b)
    last_end = min(last_end, b)
    for j, (sa, sb) in enumerate(zip(bounds, bounds[1:])):
        rise_end = sb if j < len(strikes) else min(sb, last_end)
        m = (t >= sa) & ((t < sb) | (j == len(bounds) - 2))
        if rise_end > sa:
            db[m] = starts[j] + RISE_DB * np.clip((t[m] - sa) / (rise_end - sa), 0.0, 1.0)
        elif m.any():
            db[m] = starts[j] + RISE_DB
    for s, before in zip(strikes, starts):
        w0, w1 = int(round(s * sr)), min(i1, int(round(s * sr)) + int(RESET_BLEND_S * sr))
        if w1 > w0:
            u = np.linspace(0.0, 1.0, w1 - w0)
            db[w0 - i0:w1 - i0] = (1 - u) * (before + RISE_DB) + u * db[w0 - i0:w1 - i0]
    edge = max(1, int(round(QUIET_EDGE_S * sr)))
    for la, lb, ld in pl["line_spans"]:
        if not any(tok in QUIET_TONES for tok in _words_of(ld.get("tone"))):
            continue
        x0, x1 = max(a, la), min(b, lb)
        j0, j1 = int(round(x0 * sr)) - i0, int(round(x1 * sr)) - i0
        j0, j1 = max(0, j0), min(len(db), j1)
        if j1 <= j0:
            continue
        win = np.ones(j1 - j0)
        k = min(edge, (j1 - j0) // 2)
        if k > 0:
            u = np.linspace(0.0, 1.0, k)
            win[:k] = 0.5 - 0.5 * np.cos(np.pi * u); win[-k:] = win[:k][::-1]
        db[j0:j1] -= QUIET_DB * win
    return db


def _apply_silence(out, a, b, edge_s):
    """`out` to nothing between a and b, reached and left in `edge_s` seconds (no step at either edge)."""
    sr = SS._SR
    i0, i1 = max(0, int(round(a * sr))), min(len(out), int(round(b * sr)))
    if i1 <= i0:
        return
    j0 = max(0, i0 - int(round(edge_s * sr)))
    if j0 < i0:
        u = np.linspace(0.0, 1.0, i0 - j0); out[j0:i0] *= 0.5 + 0.5 * np.cos(np.pi * u)
    out[i0:i1] = 0.0
    j1 = min(len(out), i1 + int(round(edge_s * sr)))
    if i1 < j1:
        u = np.linspace(0.0, 1.0, j1 - i1); out[i1:j1] *= 0.5 - 0.5 * np.cos(np.pi * u)


def _silence_before(out, deep):
    """RULES 39: nothing of the music from the deep hush's start (none written: its usual least) to the blow, where it is back at once. Returns (from, to)."""
    from whatifs import stagesound as SO
    h, s, e = deep
    s = max(0.0, min(s, h) if e > s else h - SO.DEEP_OUT_S[0])
    sr = SS._SR
    i0, i1 = max(0, int(round(s * sr))), min(len(out), int(round(h * sr)))
    if i1 <= i0:
        return None
    j0 = max(0, i0 - int(round(SO.FALL_S * sr)))
    out[j0:i0] *= np.linspace(1.0, 0.0, i0 - j0)
    out[i0:i1] = 0.0
    return (s, h)


def wave(script, clock, total, name="film", blow=None):
    """The scored music of the whole film at storysound's rate: (wave, [[second, "music: MOOD piece"], ...])."""
    from whatifs.shortab import BED_RMS
    pl = plan(script, clock, total)
    from whatifs import tellkind as TK
    sr = SS._SR
    n_total = max(0, int(float(total) * sr))
    out = np.zeros(n_total)
    from whatifs import musicmade as MM
    made, last_db = MM.track(name, n_total), None      # this film's own music, already cut to its moments: its parts play it in place of the library's pieces, one theme straight through
    parts = pl["parts"]
    joins = {}                                                     # part index -> the moment silences that join it to the next part
    for idx in range(len(parts) - 1):
        border = parts[idx][1]
        for h, s, e in pl["silences"]:
            if abs(h - border) <= 1.5 or (s <= border + 1.5 and e >= border - 1.5):
                joins.setdefault(idx, []).append((s, e))
    laid, prev, used = [], None, {}
    deep, great, held = blow or pl.get("deep"), None, None      # RULES 39: the part that holds the biggest deed takes a great piece (blow: where the mixer really strikes it)
    if deep and made is None:
        held = next((i for i, (a, b, _m, _l) in enumerate(parts) if a - 1e-9 <= deep[0] < b - 1e-9), len(parts) - 1 if parts else None)
        great = SS.deed_piece(name, _piece_readable) if held is not None and TK.forceful((script or {}).get("paper")) else None
        if great:
            used[great["name"]] = 1; SS.remember(name, "EPIC", great["name"], deed=True)
    top = max((float(lv) for *_x, lv in parts), default=0.0)
    for idx, (a, b, mood, level) in enumerate(parts):
        i0 = int(round(a * sr)); i1 = n_total if idx == len(parts) - 1 else int(round(b * sr))
        i0, i1 = max(0, min(i0, n_total)), max(i0, min(i1, n_total))
        if i1 <= i0:
            continue
        if made is not None:
            piece, pname, offset = None, "made", 0.0
        elif great and idx == held:
            piece, pname, mood, level = great, great["name"], "EPIC", top
            offset = _break_offset(great, deep[0] - a) if isinstance(great.get("breaks_at"), (int, float)) else 0.0
        else:
            piece, pname, offset = _pick_piece(mood, name, prev, used, moments=pl.get("moments") or (), part_start=a, part_end=b, calm=not TK.forceful((script or {}).get("paper")))
            if piece is not None and pname != "tune":
                SS.remember(name, mood, pname)
        seg = np.asarray(made[i0:i1] if made is not None else fetch_piece(piece, mood, i1 - i0, offset, name), dtype=np.float64)
        seg = np.pad(seg[:i1 - i0], (0, max(0, (i1 - i0) - len(seg))))
        db = _part_gain_db(a, b, level, i0, i1, pl)
        if made is None and idx in (pl.get("low") or ()) and not (great and idx == held): db = db - LOW_DB      # a part nobody gave a feeling lies low
        if great and idx == held:      # from the blow on it is as loud as any part of this film gets
            db = np.where(np.arange(i0, i1) >= int(round(deep[0] * sr)), np.maximum(db, top + RISE_DB), db)
        if made is not None and last_db is not None and (k := min(len(db), int(RESET_BLEND_S * sr))) > 1:      # one piece goes on over a border: its level slides there, it never steps
            db[:k] = np.linspace(last_db, db[k - 1], k)
        last_db = float(db[-1]) if len(db) else last_db
        g = 10 ** (db / 20.0)
        fi = min(len(g), int(round(JOIN_RAMP_S * sr))) if made is None or not idx else 0
        if fi > 1:
            u = np.linspace(0.0, 1.0, fi); g[:fi] *= 0.5 - 0.5 * np.cos(np.pi * u)
        if idx < len(parts) - 1 and idx not in joins and made is None:
            fo = min(len(g), int(round(FADE_OUT_S * sr)))
            if fo > 1:
                g[-fo:] *= np.linspace(1.0, 0.0, fo)
        if idx == len(parts) - 1 and (fo := min(len(g), int(round(END_FADE_S * sr)))) > 1: g[-fo:] *= np.linspace(1.0, 0.0, fo)
        out[i0:i1] += seg * g
        laid.append([round(float(a), 2), f"music: {mood} {pname}"])
        used[pname] = used.get(pname, 0) + 1; prev = pname
    seen = set()
    for idx in sorted(joins):
        for s, e in joins[idx]:
            if (round(s, 3), round(e, 3)) not in seen:
                seen.add((round(s, 3), round(e, 3))); _apply_silence(out, s, e, MOMENT_EDGE_S)
    quiet = silent_stretch(script, clock, total)
    if quiet and deep and quiet[0] < deep[0] < quiet[1]:
        quiet = [quiet[0], deep[0]]      # RULES 39: the silence before a later moment ends where the biggest deed breaks out
    if quiet:
        _apply_silence(out, quiet[0], quiet[1], SILENCE_EDGE_S)
    hushed = _silence_before(out, deep) if deep else None
    still_gain = None
    if pl.get("still"):
        from whatifs import stagesound as SO
        still_gain = SO._still_music_gain(n_total, [tuple(x) for x in pl["still"]])
        if still_gain is not None:
            out = out * still_gain
    mask = np.ones(n_total, bool)
    if still_gain is not None:
        mask &= still_gain >= 0.999
    if quiet:
        mask[int(quiet[0] * sr):int(quiet[1] * sr)] = False
    if hushed:
        mask[int(hushed[0] * sr):int(hushed[1] * sr)] = False
    if mask.any():
        level = float(np.sqrt(np.mean(out[mask] ** 2)))
        if level > 1e-12:
            out *= BED_RMS / level
    return out, laid
