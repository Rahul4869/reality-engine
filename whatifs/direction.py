"""ONE DIRECTION, ONE PATH, ONE VIEWER (V1): the direction every question that invents, chooses or judges a film begins with, the send-on moment, the viewer's one thing. See docs/CURRENT/SYSTEM.md."""
import os, re

from whatifs.core import iso, log, safe_rows, scrub, store

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "DIRECTION.md")
BLIND = ("strangers", "guess", "retell_a", "retell_b", "retell_c", "retell_judge", "retell_judge2", "telling_reader", "telling_kind", "openings_pick")      # readers who must not know what the film is meant to be, and checks of what is true
NAMELESS = "the biggest hit of its kind that you know"
TASK = ("MIND", "DETECTIVE", "ESCAPE", "THRONE", "RISE")      # their impossible thing is the task, not a gift: they do not receive the line that gives one (31 Dec 2026)
_GIFT = "You suddenly have"


def text():
    """The direction; "" when its file cannot be read (one line, and every question goes out as it was)."""
    try:
        with open(PATH, encoding="utf-8") as f: return f.read().strip()
    except OSError as e:
        log(f"the direction could not be read ({scrub(e)[:80]}): the questions go without it", "WARN"); return ""


def _tasked(d): return "\n".join(line for line in d.split("\n") if not line.startswith(_GIFT))


def for_kind(system, kind):
    """The text with the direction as a film of this kind hears it: a task kind without the line of the gift."""
    d, s = text(), str(system or "")
    return s.replace(d, _tasked(d), 1) if d and kind in TASK else s


def head(system):
    """A question's system text with the direction at its head, once."""
    d, s = text(), str(system or "")
    return s if not d or d in s or _tasked(d) in s else (f"{d}\n\n{s}" if s else d)


def tokens():
    """What the direction adds to a question's input, counted as models.est_tokens counts (4 letters a token)."""
    d = text(); return len(d) // 4 + 1 if d else 0


# ------------------------------------------------------------------ the send-on moment
def moment(paper):
    """The paper's send-on moment {"line", "who", "why"}, or None when one of the three is not named."""
    m = paper.get("send_on") if isinstance(paper, dict) else None
    return m if isinstance(m, dict) and all(isinstance(m.get(k), str) and m[k].strip() for k in ("line", "who", "why")) else None


def mark_send(lines, m):
    """The lines with the one that says the moment marked "send": the line that shares the most words with it. None shares one: none is marked."""
    if not m: return lines
    words = lambda t: set(re.findall(r"[a-z0-9']+", str(t or "").lower()))
    want = words(m.get("line"))
    share = [len(want & words(l.get("say"))) / max(1, len(want | words(l.get("say")))) for l in lines]
    if not share or max(share) <= 0:
        log("comic writing: no line says the send-on moment: it is carried on the paper alone", "WARN"); return lines
    k = share.index(max(share))
    return [dict(l, send=True) if i == k else l for i, l in enumerate(lines)]


def planner_note(rows):
    """What a shot planner is told when a row carries the moment; "" for a paper without one."""
    row = next((r for r in rows or [] if isinstance(r, dict) and r.get("send")), None)
    if not row: return ""
    return f"\nTHE ROW MARKED \"send\" IS THE SEND-ON MOMENT (\"{' '.join(str(row.get('say') or '').split())[:200]}\"): give it the biggest picture of the whole film.\n"


# ------------------------------------------------------------------ the one viewer
def hit_name(short, video_id=""):
    """The title of the named hit of its kind: the film's own source hit where its title is stored, else the known hit (a long film: the beside-hit's; a Short: the strongest watched Short); else NAMELESS."""
    try:
        from whatifs import besidehit as BH
        if short:
            rows = [r for r in safe_rows("Small_Watch") if str(r.get("title") or "").strip() and not r.get("purged") and 0 < BH._num(r.get("length_s")) <= 180]
            best = max(rows, key=lambda r: (BH._num(r.get("multiple")), BH._num(r.get("views"))), default=None)
            title = BH._title(best.get("title")) if best else ""
        else:
            from whatifs.core import now_utc
            own = next((c for c in BH._candidates(now_utc()) if video_id and c["video_id"] == video_id and c.get("title")), None)
            title = (own or BH.hit() or {}).get("title") or ""
        return " ".join(str(title).split())[:120] or NAMELESS
    except Exception as e:
        log(f"the hit of its kind could not be named ({scrub(e)[:80]})", "WARN"); return NAMELESS


def viewer_no(answer):
    """The viewer's one thing when he said NO to "viral-worthy beside the hit", else ""."""
    a = answer if isinstance(answer, dict) else {}
    no = a.get("viral") is False or str(a.get("viral") or "").strip().lower() == "no"
    return " ".join(str(a.get("thing") or "").split())[:200] if no else ""


def not_his(s):
    """Where the one viewer was no longer in the film, and where a stretch gave him nothing new, as a line; "" = he was in it to the end, or nobody asked."""
    if not isinstance(s, dict): return ""
    said = [f"nothing new at second {x['second']}" + (f": {x['why']}" if x.get("why") else "") for x in s.get("empty") or []]
    if "me" in s and not s["me"]: said.insert(0, "he never saw himself in it: it was somebody else's story")
    elif s.get("others_from") is not None: said.insert(0, f"from second {s['others_from']} it was somebody else's story")
    return "; ".join(said)

def note_next(fid, thing, real=False):
    """A no that stands is a note for the next plan (tab Lessons, the writer's): it holds nothing. 1 Jan 2027: while the one viewer is no better than chance (badrule.viewer_advises) his word is not handed on; the place real
    viewers left (real) is."""
    try:
        from whatifs import badrule as BR
        if not real and BR.viewer_advises(): return log("the one viewer is no better than chance now: his note does not go to the next plan", "INFO", fid)
        store().append("Lessons", [{"ts": iso(), "lesson": f"VIEWER: not viral-worthy beside the hit of its kind; the one thing that decides it: {thing}"[:400], "evidence": str(fid)[:80], "applies_to": "writer"}])
    except Exception as e: log(f"the viewer's note for the next plan was not kept ({scrub(e)[:80]})", "WARN", fid)
