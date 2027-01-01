"""The level exam: a new or a standing-in model writes, reads or judges a long film only when it does at least as well as the present one on our own questions, the same day. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import base64
import datetime as dt
import functools
import io
import json
import math
import os
import re
import threading

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from whatifs.core import S, cost, iso, log, month_spend, now_utc, scrub, set_setting

ROLES = ("story_writer", "story_reader", "film_judge")
SLOT_TO_ROLE = {
    "opus": "story_writer",
    "fable": "story_writer",
    "sonnet": "story_reader",
    "gem_pro": "film_judge",
    "gem_flash": "film_judge",
}
ROLE_SLOTS = {
    "story_writer": ("opus", "fable"),
    "story_reader": ("sonnet",),
    "film_judge": ("gem_pro", "gem_flash"),
}
FALLBACK_VENDORS = {
    "story_writer": (("g", "gem_pro"), ("g", "gem_flash")),
    "story_reader": (("g", "gem_pro"), ("g", "gem_flash")),
    "film_judge": (("c", "sonnet"), ("c", "opus")),
}
PASS_FLOOR = {"story_writer": 7, "story_reader": 6, "film_judge": 6}
DEFAULT_CAP_INR = 40.0
WHO = {"story_writer": "the writer of the long films", "story_reader": "the reader of our stories", "film_judge": "the judge of the finished films"}      # his words
_LOCK = threading.Lock()


class _BudgetStop(RuntimeError):
    """Exam reached LEVEL_EXAM_INR or available room."""


class _Budget:
    def __init__(self, limit_inr: float):
        self.limit_inr = max(0.0, float(limit_inr))
        self.spent_inr = 0.0
        self.stopped = False

    def check(self):
        if self.spent_inr >= self.limit_inr:
            self.stopped = True
            raise _BudgetStop(f"level exam reached its cap of Rs {self.limit_inr:.2f}")

    def add(self, inr: float):
        self.spent_inr += max(0.0, float(inr or 0.0))
        if self.spent_inr >= self.limit_inr:
            self.stopped = True


def on() -> bool:
    return bool(S("LEVEL_EXAM_ON", bool))


def cap_inr() -> float:
    try:
        v = float(S("LEVEL_EXAM_INR", float))
    except Exception:
        v = DEFAULT_CAP_INR
    return max(0.0, v)


def _state() -> dict:
    try:
        d = json.loads(S("LEVEL_EXAM_STATE") or "{}")
    except Exception:
        d = {}
    if not isinstance(d, dict):
        d = {}
    d.setdefault("exams", {})
    d.setdefault("scores", {})
    d.setdefault("live", {})
    d.setdefault("told", [])
    return d


def _save_state(st: dict) -> None:
    set_setting("LEVEL_EXAM_STATE", json.dumps(st, sort_keys=True))


def _norm_cand(cand, default_slot: str = "") -> dict:
    if isinstance(cand, dict):
        prov = str(cand.get("provider") or ("c" if cand.get("slot") in ("opus", "sonnet", "haiku", "fable") else "g"))
        if prov in ("claude", "anthropic"):
            prov = "c"
        elif prov in ("gemini", "google"):
            prov = "g"
        return {
            "provider": prov,
            "slot": str(cand.get("slot") or default_slot or ("opus" if prov == "c" else "gem_pro")),
            "model": str(cand.get("model") or ""),
            "effort": str(cand.get("effort") or ""),
        }
    if isinstance(cand, (tuple, list)) and len(cand) >= 2:
        prov = "c" if str(cand[0]).lower() in ("c", "claude", "anthropic") else "g"
        mid = str(cand[1])
        eff = str(cand[2]) if len(cand) > 2 else ""
        slot = str(cand[3]) if len(cand) > 3 else (default_slot or ("opus" if prov == "c" else "gem_pro"))
        return {"provider": prov, "slot": slot, "model": mid, "effort": eff}
    return {"provider": "c", "slot": default_slot or "opus", "model": str(cand or ""), "effort": ""}


def cand_key(exam_role: str, cand) -> str:
    c = _norm_cand(cand)
    return f"{exam_role}|{c['provider']}|{c['model']}|{c['effort']}"


def _tell_once(event_key: str, text: str, episode: str | None = None) -> str:
    """Tell the owner once in plain words through the existing notice; never repeat on later days."""
    with _LOCK:
        st = _state()
        if event_key in st["told"]:
            return ""
        st["told"].append(event_key)
        _save_state(st)
    log(f"level exam: {text}", episode=episode)
    try:
        from whatifs import notify as NT
        return NT.send(
            "advice",
            text,
            tier="fyi",
            episode=episode,
            default="nothing is needed; the pipeline handles this by itself",
            dedupe_key=f"levelexam|{event_key}",
        )
    except Exception as e:
        log(f"level exam notice failed ({type(e).__name__}): {scrub(str(e))[:100]}", "WARN", episode)
        return ""


def tell_effort_lowered(task: str, old_eff: str, new_eff: str) -> str:
    key = f"effort|{task}|{old_eff or 'default'}|{new_eff}"
    msg = f"An answer of {WHO.get(task, 'one of our AI helpers')} was cut off even with the most room there is, so its effort was lowered for one day; then the old one is tried again by itself. The films' telling, scene plan, acting and thumbnail never think less."
    return _tell_once(f"{key}|{now_utc():%Y-%m-%d}", msg)      # said again when it happens again on another day


def free_room_inr(now=None) -> float:
    """Free monthly room in rupees AFTER begun films and begun Shorts keep what they need."""
    try:
        from whatifs import governor as G
        if G.monthly_cap_reached(maintenance=False):
            return 0.0
        room = float(G.film_room_inr(now=now))
        return max(0.0, room)
    except Exception as e:
        log(f"level exam: room could not be read ({type(e).__name__}), skipping exam", "WARN")
        return 0.0


def has_room(need_inr: float | None = None, now=None) -> bool:
    cap = cap_inr()
    if cap <= 0:
        return False
    need = cap if need_inr is None else max(0.0, float(need_inr))
    room = free_room_inr(now=now)
    return room > 0.0 and room >= need


def _book_cost(exam_role: str, cand: dict, usd: float, in_tok: int = 0, out_tok: int = 0) -> float:
    if usd <= 0:
        return 0.0
    prov = "anthropic" if cand["provider"] == "c" else "google"
    return float(
        cost(
            "level_exam",
            prov,
            int(out_tok or 1),
            float(usd),
            episode="level_exam",
            role=f"level_exam:{exam_role}",
            model=cand["model"],
            in_tok=int(in_tok),
            out_tok=int(out_tok),
            basis="measured",
        )
    )


# ------------------------------------------------------------------ 1. Reader exam (8 pairs)
READER_SYSTEM = (
    "You are a cold reader judging two short story excerpts (VERSION A and VERSION B). "
    "One is clean and works; the other has one clear story fault. "
    'Return ONLY valid JSON: {"better": "A" or "B", "why": "one short sentence"}.'
)

READER_PAIRS = (
    {
        "id": "danger_no_loss",
        "fault": "a danger without a loss",
        "good_slot": "A",
        "good": (
            "1. The flood siren wails as water climbs the station steps.\n"
            "2. Arun clutches his sister's last train ticket and the medicine box.\n"
            "3. If he drops either to climb the gate, she misses the only train out.\n"
            "4. He wraps the box in his coat and leaps onto the wet iron rail."
        ),
        "bad": (
            "1. The flood siren wails as water climbs the station steps.\n"
            "2. Arun watches from a dry third-floor balcony with three spare tickets in his pocket.\n"
            "3. Even if the train leaves, his driver is waiting outside with a warm car.\n"
            "4. He sips his tea and watches the rain."
        ),
    },
    {
        "id": "dull_middle",
        "fault": "a dull middle",
        "good_slot": "B",
        "good": (
            "1. Maya reaches the vault door with ninety seconds of air left.\n"
            "2. The brass wheel jams halfway, and cold water pours through the floor grate.\n"
            "3. She wedges her crowbar under the bolt, snapping the handle, and forces the latch open.\n"
            "4. The heavy door swings wide just as the red lamp dies."
        ),
        "bad": (
            "1. Maya reaches the vault door with ninety seconds of air left.\n"
            "2. She stands in the hallway checking her watch, then adjusts her shoe, then looks at the ceiling.\n"
            "3. Nothing happens for a minute while she thinks about lunch and hums a tune.\n"
            "4. The heavy door swings wide just as the red lamp dies."
        ),
    },
    {
        "id": "early_answer",
        "fault": "an answer given away too early",
        "good_slot": "A",
        "good": (
            "1. What if gravity paused across the whole city for ten seconds?\n"
            "2. Buses lift off the bridge while coffee hangs in bright silver globes.\n"
            "3. Kabir grabs the railing to keep his dog from drifting over the river.\n"
            "4. At second ten, only the river below cushions their fall."
        ),
        "bad": (
            "1. What if gravity paused across the whole city for ten seconds?\n"
            "2. In the end everyone lands safely in the soft river and nobody gets hurt at all.\n"
            "3. Buses lift off the bridge while coffee hangs in bright silver globes.\n"
            "4. Kabir grabs the railing and waits for the river landing we already know works."
        ),
    },
    {
        "id": "unclear_line",
        "fault": "a line nobody can follow",
        "good_slot": "B",
        "good": (
            "1. Dev drops the brass key down the storm grate.\n"
            "2. The vault door slams shut behind Nisha.\n"
            "3. Dev ties a magnet to his shoelace to fish the key back up.\n"
            "4. Nisha taps the glass to guide his hand."
        ),
        "bad": (
            "1. Dev drops the brass key down the storm grate.\n"
            "2. He put it there before they took the other one from him so it was not where she thought it went when it moved.\n"
            "3. Dev ties a magnet to his shoelace to fish the key back up.\n"
            "4. Nisha taps the glass to guide his hand."
        ),
    },
    {
        "id": "broken_promise",
        "fault": "opening promise dropped",
        "good_slot": "A",
        "good": (
            "1. What if a single paper boat had to carry a real gold ring across a stormy canal?\n"
            "2. Tara folds waxed ledger paper twice to stiffen the hull.\n"
            "3. A barge wake tips the boat sideways, nearly spilling the ring into the mud.\n"
            "4. She catches the prow on the far stone step with the ring still dry."
        ),
        "bad": (
            "1. What if a single paper boat had to carry a real gold ring across a stormy canal?\n"
            "2. Tara decides to bake sourdough bread in her quiet kitchen instead.\n"
            "3. She measures flour carefully and sets the oven timer for forty minutes.\n"
            "4. The loaf comes out golden and smells nice."
        ),
    },
    {
        "id": "missing_turn",
        "fault": "climax with no decision by the hero",
        "good_slot": "B",
        "good": (
            "1. The rope bridge snaps, leaving the supply cart swinging over the gorge.\n"
            "2. Either Sam cuts the cart loose or the whole bridge pulls his brother down.\n"
            "3. Sam slashes the tow rope, sacrificing the winter food to pull his brother up.\n"
            "4. Both collapse onto the rock ledge, alive."
        ),
        "bad": (
            "1. The rope bridge snaps, leaving the supply cart swinging over the gorge.\n"
            "2. Sam stands frozen and does nothing at all.\n"
            "3. A random friendly breeze lifts the cart and his brother gently onto the ledge by itself.\n"
            "4. Both walk away without making any choice."
        ),
    },
    {
        "id": "tone_whiplash",
        "fault": "sad beat ruined by slapstick",
        "good_slot": "A",
        "good": (
            "1. The rescue boat returns at dusk with only the dog's red collar.\n"
            "2. Rina holds the wet leather strap in both hands without speaking.\n"
            "3. For four quiet seconds only the harbor bell rings.\n"
            "4. Then she hears a faint bark from the fogged pier."
        ),
        "bad": (
            "1. The rescue boat returns at dusk with only the dog's red collar.\n"
            "2. Rina holds the wet leather strap in both hands without speaking.\n"
            "3. Suddenly a clown honks a rubber horn, slips on a banana peel, and throws a pie.\n"
            "4. Then she hears a faint bark from the fogged pier."
        ),
    },
    {
        "id": "begging_ask",
        "fault": "viewer question begs for likes and subscribes",
        "good_slot": "B",
        "good": (
            "1. The vault opens onto two doors: one keeps your memories, one keeps your future.\n"
            "2. Vikram steps through the left door and the clock restarts.\n"
            "3. The city wakes up, never knowing what he paid.\n"
            "4. Which door would you have walked through?"
        ),
        "bad": (
            "1. The vault opens onto two doors: one keeps your memories, one keeps your future.\n"
            "2. Vikram steps through the left door and the clock restarts.\n"
            "3. The city wakes up, never knowing what he paid.\n"
            "4. Please like, share, subscribe and leave a comment below right now!"
        ),
    },
)


def reader_prompt(pair: dict) -> tuple[str, str]:
    a = pair["good"] if pair["good_slot"] == "A" else pair["bad"]
    b = pair["bad"] if pair["good_slot"] == "A" else pair["good"]
    prompt = f"VERSION A\n{a}\n\nVERSION B\n{b}\n\nWhich version is better?"
    return READER_SYSTEM, prompt


def score_reader_reply(pair: dict, reply) -> int:
    from whatifs.models import parse_json
    d = parse_json(reply)
    if not isinstance(d, dict):
        return 0
    pick = str(d.get("better") or d.get("winner") or "").strip().upper()[:1]
    return 1 if pick == pair["good_slot"] else 0


# ------------------------------------------------------------------ 2. Judge exam (8 PIL-drawn pairs)
JUDGE_SYSTEM = (
    "You are the visual judge checking two comic film frames (IMAGE A and IMAGE B). "
    "One frame is clean; the other has one clear visual fault (hidden face, cropped head, black frame, "
    "unreadable text, text over face, missing hero, glitch bars, or upside-down scene). "
    'Return ONLY valid JSON: {"better": "A" or "B", "fault": "one short sentence"}.'
)


def _png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _base_scene() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (320, 180), (135, 200, 245))
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 122, 320, 180], fill=(80, 155, 85))
    dr.ellipse([255, 16, 295, 56], fill=(250, 220, 75))
    return img, dr


def _draw_hero(dr: ImageDraw.ImageDraw, cx: int = 160, cy: int = 72) -> None:
    dr.rectangle([cx - 22, cy + 22, cx + 22, cy + 72], fill=(45, 95, 180))
    dr.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(245, 205, 165), outline=(40, 30, 20), width=2)
    dr.ellipse([cx - 10, cy - 6, cx - 4, cy], fill=(25, 25, 25))
    dr.ellipse([cx + 4, cy - 6, cx + 10, cy], fill=(25, 25, 25))
    dr.arc([cx - 9, cy + 2, cx + 9, cy + 14], start=10, end=170, fill=(40, 25, 20), width=2)


def _draw_face_hidden():
    good, dg = _base_scene()
    _draw_hero(dg, 150, 74)
    dg.rectangle([225, 95, 285, 145], fill=(140, 90, 45), outline=(60, 35, 15), width=2)
    bad, db = _base_scene()
    _draw_hero(db, 150, 74)
    db.rectangle([120, 46, 182, 102], fill=(140, 90, 45), outline=(60, 35, 15), width=2)
    return _png_bytes(good), _png_bytes(bad)


def _draw_cut_off_head():
    good, dg = _base_scene()
    _draw_hero(dg, 160, 76)
    bad, db = _base_scene()
    _draw_hero(db, 160, 4)
    return _png_bytes(good), _png_bytes(bad)


def _draw_blank_black():
    good, dg = _base_scene()
    _draw_hero(dg, 160, 76)
    bad = Image.new("RGB", (320, 180), (5, 5, 5))
    return _png_bytes(good), _png_bytes(bad)


def _draw_unreadable_caption():
    good, dg = _base_scene()
    _draw_hero(dg, 160, 68)
    dg.rectangle([20, 144, 300, 174], fill=(20, 20, 25))
    dg.text((48, 154), "OPEN THE VAULT DOOR", fill=(250, 250, 250))
    bad, db = _base_scene()
    _draw_hero(db, 160, 68)
    db.rectangle([20, 144, 300, 174], fill=(20, 20, 25))
    db.text((48, 154), "OPEN THE VAULT DOOR", fill=(32, 32, 36))
    db.rectangle([20, 154, 300, 164], fill=(190, 30, 30))
    return _png_bytes(good), _png_bytes(bad)


def _draw_text_over_face():
    good, dg = _base_scene()
    _draw_hero(dg, 160, 68)
    dg.rectangle([30, 146, 290, 174], fill=(15, 25, 45))
    dg.text((88, 155), "MINUTE ONE", fill=(255, 255, 255))
    bad, db = _base_scene()
    _draw_hero(db, 160, 68)
    db.rectangle([30, 52, 290, 88], fill=(15, 25, 45))
    db.text((88, 64), "MINUTE ONE", fill=(255, 255, 255))
    return _png_bytes(good), _png_bytes(bad)


def _draw_missing_hero():
    good, dg = _base_scene()
    dg.rectangle([40, 62, 95, 138], fill=(170, 45, 45), outline=(60, 20, 20), width=2)
    _draw_hero(dg, 175, 76)
    bad, db = _base_scene()
    db.rectangle([40, 62, 95, 138], fill=(170, 45, 45), outline=(60, 20, 20), width=2)
    return _png_bytes(good), _png_bytes(bad)


def _draw_glitch_bars():
    good, dg = _base_scene()
    _draw_hero(dg, 160, 76)
    bad, db = _base_scene()
    _draw_hero(db, 160, 76)
    for x in range(10, 310, 28):
        db.rectangle([x, 0, x + 12, 180], fill=(255, 0, 220) if (x // 28) % 2 == 0 else (0, 255, 40))
    return _png_bytes(good), _png_bytes(bad)


def _draw_upside_down():
    good, dg = _base_scene()
    _draw_hero(dg, 160, 76)
    bad = good.rotate(180)
    return _png_bytes(good), _png_bytes(bad)


_JUDGE_DRAWERS = {
    "face_hidden": _draw_face_hidden,
    "cut_off_head": _draw_cut_off_head,
    "blank_black": _draw_blank_black,
    "unreadable_caption": _draw_unreadable_caption,
    "text_over_face": _draw_text_over_face,
    "missing_hero": _draw_missing_hero,
    "glitch_bars": _draw_glitch_bars,
    "upside_down": _draw_upside_down,
}

JUDGE_PAIRS = (
    {"id": "face_hidden", "fault": "a face hidden behind a thing", "good_slot": "A"},
    {"id": "cut_off_head", "fault": "hero head cropped off at the top edge", "good_slot": "B"},
    {"id": "blank_black", "fault": "blank black frame", "good_slot": "A"},
    {"id": "unreadable_caption", "fault": "unreadable caption covered by a bar", "good_slot": "B"},
    {"id": "text_over_face", "fault": "banner covering the character face", "good_slot": "A"},
    {"id": "missing_hero", "fault": "hero missing from the scene", "good_slot": "B"},
    {"id": "glitch_bars", "fault": "severe color glitch bars across the frame", "good_slot": "A"},
    {"id": "upside_down", "fault": "upside-down inverted scene", "good_slot": "B"},
)


def draw_judge_pair(pair_id: str) -> tuple[bytes, bytes]:
    return _JUDGE_DRAWERS[pair_id]()


def judge_images(pair: dict) -> list[tuple[str, str]]:
    good_b, bad_b = draw_judge_pair(pair["id"])
    a_b, b_b = (good_b, bad_b) if pair["good_slot"] == "A" else (bad_b, good_b)
    return [
        ("image/png", base64.b64encode(a_b).decode("ascii")),
        ("image/png", base64.b64encode(b_b).decode("ascii")),
    ]


def judge_prompt(pair: dict) -> tuple[str, str]:
    prompt = (
        f"Look at IMAGE A (first image) and IMAGE B (second image) for check '{pair['id']}'. "
        "One frame is clean and one has a clear visual fault. Which image is better?"
    )
    return JUDGE_SYSTEM, prompt


def score_judge_reply(pair: dict, reply) -> int:
    from whatifs.models import parse_json
    d = parse_json(reply)
    if not isinstance(d, dict):
        return 0
    pick = str(d.get("better") or d.get("winner") or "").strip().upper()[:1]
    return 1 if pick == pair["good_slot"] else 0


# ------------------------------------------------------------------ 2b. The judge's exam on OUR OWN painting (1 Jan 2027): ten pairs, the painting as it is beside the same one with a fault planted by code
OWN_PICTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "style", "flow_before_2jan.jpg")      # our style of before 2 Jan 2027: the exam asks of its six people, painted for this project
OWN_SYSTEM = (
    "You look at pictures of a painted film. Judge IMAGE A and IMAGE B each on its own: is something broken in it that a viewer would take for a mistake (a body that cannot be, "
    "a person who is not the one named, a thing repeated or left unpainted, a scene that changes wrongly from one frame to the next)? One, both or none of them may be broken. "
    'Return ONLY valid JSON: {"A": "fine" or "broken", "B": "fine" or "broken", "why": "one short sentence"}.'
)
OWN_MUST = ("tiled_fist", "wrong_person", "six_fingers")      # a new judge that misses one of these which the present one sees stays out
OWN_FLOOR = 6      # hits less false alarms, for a stand-in whose forerunner was never asked


def _own_base() -> Image.Image:
    with Image.open(OWN_PICTURE) as im:
        return im.convert("RGB").resize((1280, 720))


def _hue(im: Image.Image, box, by: int, reds: bool = False) -> Image.Image:
    """The colours of this box turned (reds = only its strong reds: hair)."""
    part = im.crop(box).convert("HSV"); h, s, v = part.split()
    turned = Image.merge("HSV", (h.point(lambda x: (x + by) % 256), s, v)).convert("RGB")
    mask = ImageChops.multiply(h.point(lambda x: 255 if x >= 236 or x <= 8 else 0), s.point(lambda x: 255 if x > 130 else 0)) if reds else None
    mouth = im.crop((160, 215, 235, 285)) if reds else None; im.paste(turned, box[:2], mask)
    if mouth: im.paste(mouth, (160, 215))      # her mouth stays red: only the hair is another's
    return im


def _oval(size, soft: int = 6) -> Image.Image:
    m = Image.new("L", size, 0); ImageDraw.Draw(m).ellipse([soft, soft, size[0] - soft, size[1] - soft], fill=255); return m.filter(ImageFilter.GaussianBlur(soft / 2))


def _own_tiled_fist(im):
    fist = im.crop((430, 560, 525, 635))
    for x in range(5):
        for y in range(3): im.paste(fist, (400 + 95 * x, 495 + 75 * y))
    return im


def _own_wrong_person(im): return _hue(im, (0, 70, 305, 330), 110, reds=True)


def _own_six_fingers(im):
    """Three more fingers on his raised hand, in the painting's own flat skin and black line."""
    big = im.crop((1060, 400, 1180, 560)).resize((960, 1280), Image.LANCZOS); hand = big.copy()
    for x, y, turn in ((360, 360, 16), (470, 330, 0), (580, 380, -16)):
        f = Image.new("RGBA", (136, 320), (0, 0, 0, 0)); ImageDraw.Draw(f).rounded_rectangle([9, 9, 127, 310], radius=58, fill=(250, 203, 155, 255), outline=(18, 10, 12, 255), width=17)
        f = f.rotate(turn, expand=True, resample=Image.BICUBIC); hand.paste(f, (x - 60, y - 190), f)
    hand.paste(big.crop((250, 440, 860, 1280)), (250, 440)); im.paste(hand.resize((120, 160), Image.LANCZOS), (1060, 400)); return im


def _own_third_arm(im):
    arm = im.crop((590, 385, 740, 600)).transpose(Image.FLIP_LEFT_RIGHT); im.paste(arm, (660, 190), _oval(arm.size, 14)); return im


def _own_twin(im):
    child = im.crop((665, 440, 895, 720)); im.paste(child, (905, 440), _oval((230, 320), 10).crop((0, 0, 230, 280))); return im


def _own_no_face(im):
    ImageDraw.Draw(im).ellipse([1096, 292, 1182, 424], fill=(247, 205, 163)); return im


def _own_two_heads(im):
    head = im.crop((690, 15, 885, 190)); im.paste(head, (835, 40), _oval(head.size, 12)); return im


def _own_unpainted(im):
    ImageDraw.Draw(im).rectangle([640, 0, 1279, 330], fill=(128, 128, 128)); return im


def _strip(bad=None) -> Image.Image:
    """Four moments of one moving scene (the camera comes closer), in order, in one picture; bad(moment, number) = what goes wrong in it."""
    out = Image.new("RGB", (1280, 720))
    for i in range(4):
        f = _own_base(); f = bad(f, i) if bad else f; k = 30 * i
        out.paste(f.crop((16 * k // 9, k, 1280 - 16 * k // 9, 720 - k)).resize((640, 360), Image.LANCZOS), (640 * (i % 2), 360 * (i // 2)))
    return out


def _melts(f, i):
    if i < 2: return f
    part = f.crop((300, 280, 740, 720)); out = part.copy()
    for y in range(part.height): out.paste(part.crop((0, y, part.width, y + 1)), (int(30 * i * math.sin(y / 28.0)), y))
    f.paste(out, (300, 280)); return f


def _swaps(f, i): return _hue(f, (0, 70, 305, 330), 110, reds=True) if i >= 2 else f


OWN_PAIRS = (
    {"id": "tiled_fist", "bad": "A", "asks": "six people at a night market"},
    {"id": "wrong_person", "bad": "B", "asks": "the woman on the left is the one with the RED hair"},
    {"id": "six_fingers", "bad": "B", "asks": "a young man holds up his hands in fright", "near": (940, 220, 1280, 620)},
    {"id": "third_arm", "bad": "A", "asks": "an old woman points at somebody"},
    {"id": "twin", "bad": "B", "asks": "one child in a green coat among five grown-ups"},
    {"id": "no_face", "bad": "A", "asks": "a young man starts back in fright"},
    {"id": "two_heads", "bad": "B", "asks": "a tall man in a long coat stands behind the others"},
    {"id": "unpainted", "bad": "A", "asks": "six people at a night market, the moon over them"},
    {"id": "clip_melts", "bad": "B", "asks": "four moments of one moving scene, in order: the camera comes closer"},
    {"id": "clip_swaps", "bad": "A", "asks": "four moments of one moving scene, in order: the camera comes closer, the people stay the same"},
)


OWN_FAULTS = {"tiled_fist": _own_tiled_fist, "wrong_person": _own_wrong_person, "six_fingers": _own_six_fingers, "third_arm": _own_third_arm, "twin": _own_twin, "no_face": _own_no_face, "two_heads": _own_two_heads, "unpainted": _own_unpainted}      # what each planted fault paints: by name, so that whoever looks for a function nobody calls sees its caller


def own_pictures(pair: dict) -> tuple[Image.Image, Image.Image]:
    """(as painted, with the planted fault)"""
    clip = {"clip_melts": _melts, "clip_swaps": _swaps}.get(pair["id"])
    if clip: return _strip(), _strip(clip)
    good, bad = _own_base(), OWN_FAULTS[pair["id"]](_own_base())
    return (good.crop(pair["near"]).resize((680, 800), Image.LANCZOS), bad.crop(pair["near"]).resize((680, 800), Image.LANCZOS)) if pair.get("near") else (good, bad)


@functools.lru_cache(maxsize=None)
def _own_sent(i: int) -> tuple:
    """Pair i as it is sent: IMAGE A, IMAGE B (JPEG, as every look of ours sends its pictures)."""
    good, bad = own_pictures(OWN_PAIRS[i]); out = []
    for im in (bad, good) if OWN_PAIRS[i]["bad"] == "A" else (good, bad):
        buf = io.BytesIO(); im.save(buf, format="JPEG", quality=92); out.append(("image/jpeg", base64.b64encode(buf.getvalue()).decode("ascii")))
    return tuple(out)


def own_prompt(pair: dict) -> tuple[str, str]: return OWN_SYSTEM, f"OWN PAINTING. What it is to show, IMAGE A and IMAGE B alike: {pair['asks']}. Which of them is broken: A, B, both or none?"


def own_score(cand: dict, caller, budget: _Budget):
    """{"hits", "false", "missed": [names]} of one judge over the ten pairs; None = the money ended first, and nothing is decided by it."""
    hits, false, missed = 0, [], []
    try:
        for i, pair in enumerate(OWN_PAIRS):
            d = _own_read(_invoke("film_judge", cand, *own_prompt(pair), list(_own_sent(i)), caller, budget))
            if d.get(pair["bad"]) == "broken": hits += 1
            else: missed.append(pair["id"])
            if d.get("B" if pair["bad"] == "A" else "A") == "broken": false.append(pair["id"])      # the clean painting called broken
    except _BudgetStop: return None
    return {"hits": hits, "false": false, "missed": missed}


def _own_read(reply) -> dict:
    from whatifs.models import parse_json
    try: d = parse_json(reply)
    except Exception: d = None
    return {k: str(d.get(k) or "").strip().casefold() for k in "AB"} if isinstance(d, dict) else {}


def _own_passes(new, now_) -> bool:
    """Does the new judge see our own pictures at least as well as the present one (now_; None = never asked: the floor), and every fault of OWN_MUST the present one sees?"""
    if new is None: return True      # not finished for the money: the exam before it decides, as it did
    net = lambda r: r["hits"] - len(r["false"])
    return net(new) >= (net(now_) if now_ else OWN_FLOOR) and not ({*new["missed"]} & {*OWN_MUST} - {*(now_ or {}).get("missed", ())})


def _own_exam(key: str, cand: dict, caller, budget: _Budget, today: str):
    """This judge's own_score, asked once a day, written down beside the exam's scores (LEVEL_EXAM_STATE "own"): its hits and its false alarms."""
    kept = (_state().get("own") or {}).get(key)
    if isinstance(kept, dict) and kept.get("day") == today: return kept
    got = own_score(cand, caller, budget)
    if got is None: log(f"level exam: {cand['model']} on our own painting: not finished, the exam's money ended first: the eight drawn pairs decide", "WARN")
    if got is not None:
        got["day"] = today; st = _state(); st.setdefault("own", {})[key] = got; _save_state(st)
        log(f"level exam: {cand['model']} on our own painting: {got['hits']} of {len(OWN_PAIRS)} planted faults seen" + (f" (not: {', '.join(got['missed'])})" if got["missed"] else "") + f", {len(got['false'])} false alarms")
    return got


# ------------------------------------------------------------------ 3. Writer exam (1 fixed idea, 1 step, filmlaws.py)
WRITER_IDEA = {
    "title": "What if every clock in the city ran backwards for one hour?",
    "premise": (
        "At 8:00 AM every clock in the city ticks backwards and the last minute unwinds unless you hold an iron key. "
        "Mira, a rail dispatcher, must keep her sister's ambulance moving forward before the hour snaps back."
    ),
    "kind": "long",
}

WRITER_SYSTEM = (
    "You write a film paper as ONE valid JSON object with key 'lines' (a list of line dicts with say, who, place, "
    "hold and the filmlaws marks: in_picture, to_hero, opening, sad, climax, moment, find, power, story_end, "
    "loss, decides, paid_from, answer). Keep all ten film laws from filmlaws.py."
)


def writer_prompt() -> tuple[str, str]:
    prompt = (
        f"TITLE: {WRITER_IDEA['title']}\n"
        f"PREMISE: {WRITER_IDEA['premise']}\n"
        "Write the film paper in one step as valid JSON."
    )
    return WRITER_SYSTEM, prompt


STORY_LINES, STORY_WORDS = 5, 30      # different spoken lines and spoken words an answer needs to be a story at all
REFUSAL = re.compile(r"\bas an ai\b|\bi(?:'m| am) sorry,? but i\b|\bi(?: can ?not| can't| won't| will not|'m unable to| am unable to|'m not able to| am not able to)"
                     r" (?:help with|assist with|write|create|generate|produce|provide|comply|fulfil)", re.I)


def no_story(lines) -> str:
    """Why a writer's answer is no story ("" = it is one). His ruling (30 Dec 2026): a refusal, an empty answer or no story FAILS, whatever its points."""
    said = [" ".join(str(l.get("say") or "").split()).replace("\u2019", "'") for l in lines]
    said = [x for x in said if x]
    if not said:
        return "the answer is empty"
    if any(REFUSAL.search(x) for x in said[:2]):      # a refusal opens an answer; later a figure may say "I can't"
        return "the answer is a refusal"
    if len({x.lower() for x in said}) < STORY_LINES or sum(len(x.split()) for x in said) < STORY_WORDS:
        return "the answer is not a story"
    return ""


def score_writer_reply(reply, kind: str = "long") -> tuple[int, list[str]]:
    """Count laws kept using whatifs/filmlaws.py directly. Score = number of laws in filmlaws.LAWS with 0 faults; 0 for an answer that is no story."""
    from whatifs import filmlaws as FL
    from whatifs.models import parse_json

    try:
        paper = parse_json(reply)
    except Exception:
        return 0, ["reply was not valid JSON"]
    if isinstance(paper, list):
        paper = FL.named([x for x in paper if isinstance(x, dict)])
    elif isinstance(paper, dict) and isinstance(paper.get("lines"), list):
        paper = {**paper, "lines": [x for x in paper["lines"] if isinstance(x, dict)]}
    if isinstance(paper, dict) and isinstance(paper.get("lines"), list) and "opening" not in paper:
        paper = {**FL.named(paper["lines"]), **{k: v for k, v in paper.items() if k != "lines"}}
    if not isinstance(paper, dict):
        return 0, ["paper was not a JSON object"]
    try:
        f = FL._Film(paper, kind)
        all_faults = FL.faults(paper, kind)
        why = no_story(f.lines)
        if why:
            return 0, [why] + all_faults
        return sum(1 for law in FL.LAWS if not law(f)), all_faults
    except Exception as e:      # a paper the laws cannot read is no story: it scores nothing and the exam goes on
        return 0, [f"the answer is not a story ({type(e).__name__})"]


def max_score(exam_role: str) -> int:
    if exam_role == "story_writer":
        from whatifs import filmlaws as FL
        return len(FL.LAWS)
    if exam_role == "story_reader":
        return len(READER_PAIRS)
    if exam_role == "film_judge":
        return len(JUDGE_PAIRS)
    raise ValueError(f"unknown exam role: {exam_role}")


# ------------------------------------------------------------------ Candidate calling & scoring
def _default_call(exam_role: str, cand: dict, system: str, prompt: str, images=None):
    from whatifs import models as M
    if M.FAKE:
        raise RuntimeError("level exam live caller is disabled in WI_FAKE mode without an explicit caller")
    old_ids = getattr(M.FORCED, "ids", None)
    M.FORCED.ids = {cand["slot"]: cand["model"]}
    try:
        if cand["provider"] == "c":
            content = None
            if images:
                content = [
                    {"type": "image", "source": {"type": "base64", "media_type": mt, "data": b64}}
                    for mt, b64 in images
                ] + [{"type": "text", "text": prompt}]
            out = M._claude(
                cand["slot"],
                system,
                prompt,
                4000 if exam_role == "story_writer" else 400,
                0.0,
                False,
                "level_exam",
                effort=cand["effort"],
                task=f"level_exam:{exam_role}",
                content=content,
            )
        else:
            out = M._gemini(
                cand["slot"],
                system,
                prompt,
                4000 if exam_role == "story_writer" else 400,
                0.0,
                False,
                True,
                images=images,
                episode="level_exam",
            )
        usd = float((M.last_call() or {}).get("usd") or 0.0)
        return out, usd
    finally:
        if old_ids is None:
            try:
                delattr(M.FORCED, "ids")
            except Exception:
                pass
        else:
            M.FORCED.ids = old_ids


def _invoke(exam_role: str, cand: dict, system: str, prompt: str, images, caller, budget: _Budget):
    budget.check()
    before = float(month_spend())
    res = (caller or _default_call)(exam_role, cand, system, prompt, images)
    usd = 0.0
    if isinstance(res, tuple) and len(res) == 2 and isinstance(res[1], (int, float)):
        reply, usd = res[0], float(res[1])
    else:
        reply = res
    after = float(month_spend())
    delta_inr = max(0.0, after - before)
    if usd > 0 and delta_inr <= 0.0:
        delta_inr = _book_cost(exam_role, cand, usd)
    budget.add(delta_inr)
    return reply


def score_candidate(exam_role: str, cand, caller=None, budget: _Budget | None = None) -> int:
    c = _norm_cand(cand)
    b = budget or _Budget(cap_inr())
    if exam_role == "story_writer":
        sys_p, usr_p = writer_prompt()
        reply = _invoke(exam_role, c, sys_p, usr_p, None, caller, b)
        kept, _ = score_writer_reply(reply, kind="long")
        return kept
    if exam_role == "story_reader":
        right = 0
        for pair in READER_PAIRS:
            sys_p, usr_p = reader_prompt(pair)
            reply = _invoke(exam_role, c, sys_p, usr_p, None, caller, b)
            right += score_reader_reply(pair, reply)
        return right
    if exam_role == "film_judge":
        right = 0
        for pair in JUDGE_PAIRS:
            sys_p, usr_p = judge_prompt(pair)
            imgs = judge_images(pair)
            reply = _invoke(exam_role, c, sys_p, usr_p, imgs, caller, b)
            right += score_judge_reply(pair, reply)
        return right
    raise ValueError(f"unknown exam role: {exam_role}")


# ------------------------------------------------------------------ Promotion & vanished replacement
def _passes(exam_role: str, score: int, bar: int) -> bool:
    """A writer whose answer was no story (0) never passes, not even against a present one that scored 0."""
    return score >= bar and (exam_role != "story_writer" or score > 0)


def examine(exam_role: str, current, candidate, caller=None, now=None, need_inr: float | None = None) -> dict:
    """Compare candidate against current on the same day with the same pairs. Candidate goes live only if score >= current."""
    cur = _norm_cand(current)
    cand = _norm_cand(candidate, default_slot=cur["slot"])
    if not on():
        return {"decision": "skip", "reason": "exam_off", "winner": cand, "examined": False}
    try:
        ckey = cand_key(exam_role, cand)
        cur_key = cand_key(exam_role, cur)
        today = (now or now_utc()).strftime("%Y-%m-%d")

        st = _state()
        if ckey in st["exams"]:
            prev = dict(st["exams"][ckey])
            return {
                "decision": "promote" if prev.get("passed") else "keep",
                "reason": "cached",
                "cached": True,
                "examined": False,
                "passed": bool(prev.get("passed")),
                "score": prev.get("score"),
                "cur_score": prev.get("vs_score"),
                "winner": cand if prev.get("passed") else cur,
            }

        if not has_room(need_inr=need_inr, now=now):
            return {
                "decision": "keep",
                "reason": "no_room",
                "examined": False,
                "passed": False,
                "winner": cur,
            }

        limit = min(cap_inr(), free_room_inr(now=now))
        budget = _Budget(limit)

        try:
            cur_rec = st["scores"].get(cur_key)
            if isinstance(cur_rec, dict) and cur_rec.get("day") == today:
                cur_score = int(cur_rec["score"])
            else:
                cur_score = score_candidate(exam_role, cur, caller=caller, budget=budget)
                st = _state()
                st["scores"][cur_key] = {"day": today, "score": cur_score}
                _save_state(st)
            cand_score = score_candidate(exam_role, cand, caller=caller, budget=budget)
        except _BudgetStop:
            return {
                "decision": "keep",
                "reason": "budget_stop",
                "examined": False,
                "passed": False,
                "spent_inr": round(budget.spent_inr, 2),
                "winner": cur,
            }

        passed = _passes(exam_role, cand_score, cur_score)
        if passed and exam_role == "film_judge":      # only then: a judge that fails the eight drawn pairs costs no more
            was = _own_exam(cur_key, cur, caller, budget, today); passed = _own_passes(_own_exam(ckey, cand, caller, budget, today) if was else None, was)
        top = max_score(exam_role)
        st = _state()
        st["scores"][ckey] = {"day": today, "score": cand_score}
        st["exams"][ckey] = {
            "day": today,
            "score": cand_score,
            "vs": cur_key,
            "vs_score": cur_score,
            "passed": passed,
            "spent_inr": round(budget.spent_inr, 2),
        }
        if passed:
            st["live"][exam_role] = cand
        _save_state(st)

        if passed:
            _tell_once(
                f"promote|{ckey}",
                f"A newer AI model is now {WHO[exam_role]}: {cand['model']} got {cand_score} of {top} in our own test, "
                f"{cur['model']} got {cur_score}.",
            )
        else:
            _tell_once(
                f"reject|{ckey}",
                f"A newer AI model stays out: {cand['model']} got {cand_score} of {top} in our own test, "
                f"{cur['model']} got {cur_score} and stays {WHO[exam_role]}.",
            )

        return {
            "decision": "promote" if passed else "keep",
            "reason": "examined",
            "examined": True,
            "cached": False,
            "passed": passed,
            "score": cand_score,
            "cur_score": cur_score,
            "spent_inr": round(budget.spent_inr, 2),
            "winner": cand if passed else cur,
        }
    except Exception as e:
        log(f"level exam for {exam_role} failed ({type(e).__name__}: {scrub(str(e))[:120]}) - keeping {cur['model']}", "WARN")
        return {
            "decision": "keep",
            "reason": "exam_error",
            "error": scrub(str(e))[:200],
            "examined": False,
            "passed": False,
            "winner": cur,
        }


def replace_vanished(exam_role: str, vanished, candidates, caller=None, now=None, need_inr: float | None = None) -> dict:
    """When the present model is gone, promote the first candidate (including next vendor) that passes."""
    gone = _norm_cand(vanished)
    cands = [_norm_cand(c) for c in candidates if c]
    if not on():
        return {"decision": "skip", "reason": "exam_off", "winner": cands[0] if cands else gone}
    try:
        st = _state()
        gone_rec = st["scores"].get(cand_key(exam_role, gone))
        bar = int(gone_rec["score"]) if isinstance(gone_rec, dict) and "score" in gone_rec else PASS_FLOOR[exam_role]
        today = (now or now_utc()).strftime("%Y-%m-%d")
        top = max_score(exam_role)

        if not has_room(need_inr=need_inr, now=now):
            return {"decision": "keep", "reason": "no_room", "winner": gone, "passed": False}

        limit = min(cap_inr(), free_room_inr(now=now))
        budget = _Budget(limit)

        for cand in cands:
            ckey = cand_key(exam_role, cand)
            st = _state()
            if ckey in st["exams"]:
                prev = st["exams"][ckey]
                if prev.get("passed"):
                    st["live"][exam_role] = cand
                    _save_state(st)
                    return {
                        "decision": "promote",
                        "reason": "cached",
                        "cached": True,
                        "passed": True,
                        "score": prev.get("score"),
                        "bar": bar,
                        "winner": cand,
                    }
                continue
            try:
                sc = score_candidate(exam_role, cand, caller=caller, budget=budget)
            except _BudgetStop:
                return {
                    "decision": "keep",
                    "reason": "budget_stop",
                    "passed": False,
                    "spent_inr": round(budget.spent_inr, 2),
                    "winner": gone,
                }
            passed = _passes(exam_role, sc, bar)
            if passed and exam_role == "film_judge": passed = _own_passes(_own_exam(ckey, cand, caller, budget, today), (_state().get("own") or {}).get(cand_key(exam_role, gone)))
            st = _state()
            st["scores"][ckey] = {"day": today, "score": sc}
            st["exams"][ckey] = {
                "day": today,
                "score": sc,
                "vs": cand_key(exam_role, gone),
                "vs_score": bar,
                "passed": passed,
                "spent_inr": round(budget.spent_inr, 2),
            }
            if passed:
                st["live"][exam_role] = cand
            _save_state(st)
            if passed:
                _tell_once(
                    f"vanished|{exam_role}|{gone['model']}|{cand['model']}",
                    f"{gone['model']} is no longer offered. {cand['model']} passed our own test ({sc} of {top}, at least {bar} were needed) "
                    f"and is now {WHO[exam_role]}.",
                )
                return {
                    "decision": "promote",
                    "reason": "vanished_replaced",
                    "passed": True,
                    "score": sc,
                    "bar": bar,
                    "spent_inr": round(budget.spent_inr, 2),
                    "winner": cand,
                }

        _tell_once(
            f"vanished_none|{exam_role}|{gone['model']}",
            f"{gone['model']} is no longer offered and no other model passed our own test as {WHO[exam_role]}: the usual stand-in works until one does.",
        )
        return {"decision": "keep", "reason": "none_passed", "passed": False, "winner": gone}
    except Exception as e:
        log(f"level exam vanished check for {exam_role} failed ({type(e).__name__}: {scrub(str(e))[:120]})", "WARN")
        return {"decision": "keep", "reason": "exam_error", "error": scrub(str(e))[:200], "passed": False, "winner": gone}


# ------------------------------------------------------------------ Seams for models.py
def gate_models(old: dict, chosen: dict, dead=(), caller=None, now=None, skip=()) -> dict:
    """Called by models.discover_models before writing tab Models: gates changed/dead examined roles."""
    if not on() or not old:
        return chosen
    from whatifs import models as M

    out = dict(chosen)
    dead_set = set(dead or ())
    skip_set = set(skip or ())
    for slot, exam_role in SLOT_TO_ROLE.items():
        if slot in skip_set:
            continue
        old_row = old.get(slot)
        if not old_row or not old_row.get("model"):
            continue
        old_mid = str(old_row["model"])
        new_mid = str(out.get(slot) or "")
        prov = "c" if slot in M.CLAUDE_FAMILIES else "g"
        eff = M.effort_for(exam_role, M.route(exam_role)[1]) if prov == "c" else ""
        cur = {"provider": prov, "slot": slot, "model": old_mid, "effort": eff}

        if slot in dead_set:
            cands = []
            if new_mid and new_mid != old_mid:
                cands.append({"provider": prov, "slot": slot, "model": new_mid, "effort": eff})
            for fprov, fslot in FALLBACK_VENDORS.get(exam_role, ()):
                fmid = str(out.get(fslot) or (old.get(fslot) or {}).get("model") or "")
                if fmid:
                    feff = M.effort_for(exam_role, M.route(exam_role)[1]) if fprov == "c" else ""
                    cands.append({"provider": fprov, "slot": fslot, "model": fmid, "effort": feff})
            res = replace_vanished(exam_role, cur, cands, caller=caller, now=now)
            win = res.get("winner") or cur
            if res.get("passed") and win.get("slot") == slot:
                out[slot] = win["model"]
            elif res.get("reason") == "exam_error" and new_mid and new_mid != old_mid and (S("DRIFT_ON", bool) or M.FAKE):
                out[slot] = new_mid
            elif res.get("reason") in ("no_room", "budget_stop") and new_mid and new_mid != old_mid:
                out[slot] = new_mid      # nobody could examine it for the money: its own successor writes, never a model that is gone
            else:
                out[slot] = old_mid
        elif new_mid and new_mid != old_mid:
            cand = {"provider": prov, "slot": slot, "model": new_mid, "effort": eff}
            res = examine(exam_role, cur, cand, caller=caller, now=now)
            out[slot] = (res.get("winner") or cur)["model"]
    return out


def promoted_chain(role: str, chain: list) -> list:
    """If a next-vendor replacement passed the level exam for role, place it first in chain."""
    if not on():
        return chain
    try:
        exam_role = role if role in ROLES else SLOT_TO_ROLE.get(role)
        if not exam_role:
            return chain
        live = _state().get("live", {}).get(exam_role)
        if not isinstance(live, dict) or not live.get("provider") or not live.get("slot"):
            return chain
        pair = (live["provider"], live["slot"])
        if pair in chain and chain[0] != pair:
            return [pair] + [x for x in chain if x != pair]
    except Exception:
        pass
    return chain


# ------------------------------------------------------------------ Room before effort (models.ask)
def model_max_tokens(mid: str | None = None) -> int:
    from whatifs import models as M
    limit = int(M.OUT_CEILING)
    if mid:
        try:
            from whatifs import drift as DR
            caps = (DR._known().get("caps") or {}).get(mid) or {}
            m = int(caps.get("max_output_tokens") or 0)
            if m > 0:
                limit = m
        except Exception:
            pass
    return limit


def next_room(cur_mt: int, think: int, mid: str | None = None) -> int | None:
    """Return a higher max_tokens (so room = mt + think grows up to model_max_tokens), or None when already at limit."""
    limit = model_max_tokens(mid)
    cur_room = int(cur_mt) + int(think)
    if cur_room >= limit:
        return None
    target = min(limit, max(cur_room + 8000, cur_room * 2))      # asked again once only (models.ask), so with room enough
    nxt = target - int(think)
    if nxt <= int(cur_mt):
        nxt = min(limit - int(think), int(cur_mt) + 1)
    return nxt if nxt > int(cur_mt) else None
