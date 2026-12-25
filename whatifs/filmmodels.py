"""Every paid model a story film cannot be made without, and what the pipeline does the day its maker ends one. See docs/CURRENT/SYSTEM.md."""
# JOB 66 (24 Dec 2026). Part 3: a clip maker whose address answers that its model is gone is remembered (cell CLIP_GONE), so the next film starts with the other maker
# for all its clips; the weekly tool scout looks both makers up on fal's own list and empties the cell when one is back. Part 4: TABLE, below.
import json, re
from whatifs.core import S, log, now_utc, scrub, set_setting

ENDED = re.compile(r"\((?:404|410)\)|\bresult (?:404|410)\b|\b(?:model|endpoint|application) (?:was )?not found\b|no longer (?:available|served|supported)", re.I)      # the answer of a model that is gone


def ended(whys):
    """Pure: does one of these answers of a maker say that its model is gone (404 or 410 on the order or the result, "not found", "no longer available")?
    A busy or broken seller (429, 5xx, no connection), a refusal of one shot's words and an empty purse are not an end."""
    return any(ENDED.search(str(w or "")) for w in (whys or ()))


def clip_gone():
    """{clip kind: the day its address answered that the model is gone} (cell CLIP_GONE); an unreadable cell = nothing gone."""
    try: v = json.loads(S("CLIP_GONE") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}


def _makers():
    from whatifs import storypics as PICS
    return tuple(PICS.StandIn.CLIPS)


def clip_order(clips=None):
    """The clip makers a film asks, in their order, without one that is gone ([] = both are gone)."""
    gone = clip_gone(); return [k for k in (clips or _makers()) if k not in gone]


def clip_maker():
    """THE maker a film's money plan counts with: the first one that is not gone (while nothing has ended, the first, to the last paisa as before)."""
    return (clip_order() or list(_makers()))[0]


def _name(kind):
    from whatifs import samplekinds as SK
    m = str(SK.KINDS.get(kind, {}).get("model") or kind)
    return "HeyGen" if "heygen" in m else "MiniMax" if "minimax" in m else m.split("/")[0]


def clip_ended(kind, now=None):
    """The address of `kind` answered that its model is gone: kept with the day. The first time: ONE line (which ended, which makes the films now, what a
    film costs more or less) - or, when the other is gone too, ONE card. Returns True when it was new."""
    from whatifs import notify as NT, sellers as SL, storyshort as SS
    gone = clip_gone()
    if kind in gone: return False
    gone[kind] = (now or now_utc()).strftime("%Y-%m-%d"); set_setting("CLIP_GONE", json.dumps(gone, sort_keys=True))
    log(f"clip maker {kind} answered that its model is gone: no film asks it again until fal lists it again", "WARN")
    left = clip_order()
    if not left: both_gone(); return True
    d = (SL.usd(left[0]) - SL.usd(kind)) * S("USD_INR", float) * SS.most_clips()
    cost = f"a film costs about Rs {abs(d):.0f} {'more' if d > 0 else 'less'}" if abs(d) >= 0.5 else "a film costs about the same"
    NT.send("text_model_new", f"The clip maker {_name(kind)} stopped making clips. Your films' clips are made by {_name(left[0])} from now on: {cost}. Nothing for you to do.",
            default="the other maker makes the clips", dedupe_key=f"clip_gone|{kind}|{gone[kind]}")
    return True


def both_gone():
    """Both clip makers are gone: no clip is ordered, the films wait with their pictures kept, and he gets ONE card."""
    from whatifs import notify as NT
    names = " and ".join(_name(k) for k in _makers())
    NT.close_key("clip_gone|clip_", "both clip makers are gone", prefix=True)      # the line that named the other maker no longer holds
    return NT.send("model_ended", f"Both makers of your films' moving clips have stopped ({names}). No film goes out until one of them is back or a new maker is "
                   "chosen; the pictures already made are kept, and nothing more is paid for meanwhile. The pipeline looks them up every week.",
                   default="the films wait with their pictures kept", dedupe_key="clip_gone|both")


def clip_back(kind):
    """fal lists the maker again: the cell forgets it, and the next film may ask it."""
    gone = clip_gone()
    if kind not in gone: return False
    gone.pop(kind); set_setting("CLIP_GONE", json.dumps(gone, sort_keys=True))
    from whatifs import notify as NT
    NT.close_key("clip_gone|both", f"{kind} is listed again", prefix=True)
    log(f"clip maker {kind} is listed again on fal: films may ask it", "WARN"); return True
