"""A better painter is tried and taken by the pipeline itself. See docs/CURRENT/SYSTEM.md."""
# Follows PAINT_SHEET_KIND for both sellers (Google via drift.list_gemini + MODEL_PRICES;
# fal via scout.unknown + seller price). Never touches the narrator's voice.
# Cell NEW_PAINTER_ON ships TRUE; trial stop NEW_PAINTER_INR ("60").
from __future__ import annotations

import base64
import contextlib
import datetime as dt
import json
import os
import re

from whatifs.core import S, WORK, cost, log, now_utc, scrub, set_setting

STATE_CELL = "NEW_PAINTER_STATE"
ON_CELL = "NEW_PAINTER_ON"
CAP_CELL = "NEW_PAINTER_INR"

PRICE_MOST_OVER = 1.10     # candidate price at most 10% above today's
MIN_MONTH_FILMS = 2.0      # never in a month whose room is under two films
TRIAL_ORDERS = 3           # most people, great scene, letters or hands
REJECT_DAYS = 180          # refused/unclear/reverted id waits 180 days
PROBATION_FILMS = 2        # two films on probation after taking
EXTRA_REPAINTS_FAIL = 2    # two repaints more than usual in one film reverts
MIN_BETTER_LOOKS = 4       # at least 4 of the 6 blind looks (3 pairs x 2 passes)
HISTORY_LEN = 5            # usual repaints = mean of last 5 finished painted films

CRITERIA = ("people", "deed", "depth", "hands_letters")
VOICE_KINDS = frozenset(("voice_google", "voice_el_v4", "voice_el_turbo", "gem_tts"))
LETTERS_OR_HANDS = re.compile(r"\b(letters?|words?|sign|text|writing|written|hands?|fingers?)\b", re.I)
AHEAD_STEPS = frozenset(("writing", "ordered", "ready", "speaking", "spoken", "lined", "voiced", "directed", "painted"))


def on():
    return bool(S("NEW_PAINTER_ON", bool))


def _cap_inr():
    try:
        v = float(S("NEW_PAINTER_INR", float) or 60.0)
        return v if v > 0 else 60.0
    except Exception:
        return 60.0


def _read_state():
    try:
        d = json.loads(str(S("NEW_PAINTER_STATE") or "{}"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _write_state(st):
    set_setting(STATE_CELL, json.dumps(st, sort_keys=True, separators=(",", ":")))
    return st


def _today(now=None):
    return (now or now_utc()).date()


def _month_key(now=None):
    return (now or now_utc()).strftime("%Y-%m")


def _slug(x):
    return re.sub(r"[^a-z0-9]+", "_", str(x or "").lower()).strip("_") or "x"


def _sheet_kind():
    try:
        k = str(S("PAINT_SHEET_KIND") or "").strip()
        return k if k else "pic_google_wide2k"
    except Exception:
        return "pic_google_wide2k"


def painter_kinds():
    """The seller kind named by PAINT_SHEET_KIND (and its size/level variants), never a voice kind."""
    base = _sheet_kind()
    out = set()
    if base and base not in VOICE_KINDS:
        out.add(base)
        if base.startswith("pic_gpt_wide"):
            out.update(("pic_gpt_wide", "pic_gpt_wide_4x", "pic_gpt_wide_6", "pic_gpt_wide_6x", "pic_gpt_wide_9"))
        elif base.startswith("pic_google"):
            out.update(("pic_google_wide2k", "pic_google_wide", "pic_google"))
    return frozenset(out - VOICE_KINDS)


def _current_info(seller_kind=None):
    """(kind, provider, model_id, usd_bound) for the sheet painter in use today."""
    from whatifs import samplekinds as SK
    kind = seller_kind or _sheet_kind()
    info = SK.KINDS.get(kind) or SK.KINDS.get("pic_google_wide2k") or {}
    return kind, str(info.get("provider") or "google"), str(info.get("model") or ""), float(info.get("bound") or 0.09)


def _family_of(model_id):
    """Family prefix: e.g. 'gemini-nano-banana-3' -> 'gemini-nano-banana', 'openai/gpt-image-2.6/flare/edit' -> 'openai/gpt-image'."""
    mid = str(model_id or "").strip()
    if "/" in mid:
        parts = mid.split("/")
        if len(parts) >= 2:
            head = re.sub(r"-\d+(?:\.\d+)*$", "", parts[1])
            return f"{parts[0]}/{head}"
    return re.sub(r"-\d+(?:\.\d+)*$", "", mid)


def _version_tuple(model_id):
    nums = re.findall(r"\d+", str(model_id or ""))
    return tuple(int(n) for n in nums) if nums else (0,)


def known_price(mid):
    """Known USD-per-picture price for model id `mid` from drift's MODEL_PRICES table or active/trial state; None if unknown."""
    mid = str(mid or "").strip()
    if not mid:
        return None
    try:
        from whatifs import drift as DR
        row = DR._row_of(mid)
        if isinstance(row, dict) and row.get("usd") is not None:
            v = float(row["usd"])
            if v > 0:
                return v
    except Exception:
        pass
    st = _read_state()
    if st.get("active") == mid and st.get("active_usd"):
        try:
            v = float(st["active_usd"])
            if v > 0:
                return v
        except (TypeError, ValueError):
            pass
    if st.get("trial_mid") == mid and st.get("trial_usd"):
        try:
            v = float(st["trial_usd"])
            if v > 0:
                return v
        except (TypeError, ValueError):
            pass
    return None


def _is_rejected(st, mid, today):
    raw = (st.get("rejected") or {}).get(mid)
    if not raw:
        return False
    try:
        when = dt.date.fromisoformat(str(raw)[:10])
    except ValueError:
        return False
    return (today - when).days < REJECT_DAYS


def _parse_paper(row):
    raw = row.get("json")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            d = json.loads(raw)
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}
    return {}


def _comic_papers():
    """Return [(row, paper_dict), ...] for tab Stories rows of kind 'comicfilm'. Raises if store cannot be read."""
    from whatifs.core import store
    rows = store().rows("Stories")
    if not isinstance(rows, (list, tuple)):
        raise RuntimeError("Stories tab unreadable")
    out = []
    for r in rows:
        if isinstance(r, dict) and str(r.get("kind") or "") == "comicfilm":
            out.append((r, _parse_paper(r)))
    return out


def _is_half_painted():
    """True when a comicfilm row in tab Stories is still in the making, or when Stories cannot be read (no answer = wait)."""
    try:
        for r, d in _comic_papers():
            short_id = str(r.get("short_id") or "").strip()
            step = str(d.get("step") or "").strip().lower()
            if not short_id and step not in AHEAD_STEPS and step not in ("done", "posted") and not d.get("yt_id"):
                return True
    except Exception as e:
        log(f"newpainter: Stories unreadable ({scrub(e)[:80]}): waiting", "WARN")
        return True
    return False


def _room_inr():
    try:
        from whatifs import governor as G
        return float(G.production_room_inr())
    except Exception:
        return 0.0


def _films_need_inr(now=None):
    """The rupees the films still planned this month keep (ownshort._films_still_need: long films with their Shorts). Not read = no trial."""
    try:
        from whatifs import ownshort as OWN
        return float(OWN._films_still_need(now or now_utc())[0])
    except Exception as e:
        log(f"newpainter: what the films still planned need was not read ({scrub(e)[:80]}): no trial", "WARN")
        return float("inf")


def _looks_inr():
    """The trial's looks, in rupees: TRIAL_ORDERS pairs, each seen twice."""
    from whatifs import storyrun as STR
    return 2 * TRIAL_ORDERS * float(STR.look_inr())


def _film_inr():
    try:
        from whatifs import costguard as CG
        return max(1.0, float(CG.episode_inr("long")))
    except Exception:
        return 300.0


def _google_list():
    """Read Google's own models list via drift.py and normalize entries."""
    from whatifs import drift as DR
    out = []
    for m in DR.list_gemini(DR._get) or ():
        if not isinstance(m, dict):
            continue
        raw = str(m.get("name") or m.get("mid") or "").strip()
        mid = raw.split("/", 1)[1] if raw.startswith("models/") else raw
        if not mid:
            continue
        status = str((m.get("lifecycle") or "") or "active").lower()
        if status in ("retired", "deprecated"):
            continue
        out.append({
            "mid": mid,
            "name": str(m.get("displayName") or mid)[:60],
            "provider": "google",
            "category": "image-to-image",
            "date": str(m.get("date") or "")[:10],
            "unit_price": m.get("unit_price"),
            "unit": str(m.get("unit") or "image"),
        })
    return out


def _fal_list():
    """Read fal's own list via scout.unknown() (normalized with provider='fal')."""
    from whatifs import scout as SC
    out = []
    for m in SC.unknown() or ():
        if not isinstance(m, dict):
            continue
        mid = str(m.get("mid") or m.get("endpoint_id") or "").strip()
        if not mid:
            continue
        out.append(dict(m, mid=mid, provider=str(m.get("provider") or m.get("seller") or "fal").lower()))
    return out


def _default_list(provider):
    if provider == "google":
        return _google_list()
    return _fal_list()


# ------------------------------------------------------------------ Point 1: candidate selection
def candidate(list_fn=None, current_usd=None, now=None, half_painted=None, room_inr=None, film_inr=None, seller_kind=None):
    """Pick the newest eligible same-family painter candidate, or None.

    Serves whichever seller PAINT_SHEET_KIND uses: Google (drift.list_gemini + MODEL_PRICES)
    or fal (scout.unknown + listed price).
    """
    if not on():
        return None
    now = now or now_utc()
    today = _today(now)
    mk = _month_key(now)
    st = _read_state()

    if st.get("tried_month") == mk:
        return None
    if half_painted if half_painted is not None else _is_half_painted():
        return None
    room = float(room_inr) if room_inr is not None else _room_inr()
    film = float(film_inr) if film_inr is not None else _film_inr()
    if film <= 0 or room < MIN_MONTH_FILMS * film:
        return None

    kind, provider, cur_model, cur_bound = _current_info(seller_kind)
    cur_fam = _family_of(cur_model)
    cur_ver = _version_tuple(cur_model)
    cur_price = float(current_usd) if current_usd is not None else (known_price(cur_model) or cur_bound)
    active = str(st.get("active") or "")

    try:
        items = list_fn() if list_fn is not None else _default_list(provider)
    except Exception as e:
        log(f"newpainter: seller list unread ({scrub(e)[:80]})", "WARN")
        return None

    best = None
    for item in items or ():
        if not isinstance(item, dict):
            continue
        raw_mid = str(item.get("mid") or item.get("endpoint_id") or item.get("name") or "").strip()
        mid = raw_mid.split("/", 1)[1] if raw_mid.startswith("models/") else raw_mid
        if not mid or mid == cur_model or mid == active:
            continue
        cat = str(item.get("category") or "").lower()
        if cat and cat not in ("image-to-image", "text-to-image"):
            continue
        prov = str(item.get("provider") or item.get("seller") or "").lower()
        if prov and prov != provider:
            continue
        if _family_of(mid) != cur_fam:
            continue
        if _version_tuple(mid) <= cur_ver:
            continue
        if _is_rejected(st, mid, today):
            continue
        up_raw = item.get("unit_price")
        if up_raw in (None, ""):
            up_raw = known_price(mid)
            if up_raw is None:
                log(f"newpainter: candidate {mid} has no known price: no trial", "INFO")
                continue
        try:
            up = float(up_raw)
        except (TypeError, ValueError):
            continue
        if up <= 0 or up > cur_price * PRICE_MOST_OVER + 1e-9:
            continue
        cand = dict(item, mid=mid, unit_price=up, current_model=cur_model, seller_kind=kind, provider=provider)
        key = (str(item.get("date") or ""), _version_tuple(mid))
        if best is None or key > best[0]:
            best = (key, cand)
    return best[1] if best else None


# ------------------------------------------------------------------ Point 2: three-order trial & gathering
def pick_orders(orders):
    """Pick the 3 trial orders: most people, great scene, and letters or hands."""
    items = [o for o in (orders or ()) if isinstance(o, dict) and o.get("text") and o.get("old_path")]
    if len(items) < TRIAL_ORDERS:
        return []
    chosen = []
    used = set()

    def _take(idx):
        used.add(idx)
        chosen.append(items[idx])

    by_people = sorted(range(len(items)), key=lambda i: int(items[i].get("people") or 0), reverse=True)
    _take(by_people[0])

    rem = [i for i in range(len(items)) if i not in used]
    great = next(
        (i for i in rem if items[i].get("moment") or "great" in str(items[i].get("text") or "").lower() or "climax" in str(items[i].get("name") or "").lower()),
        None,
    )
    if great is not None:
        _take(great)

    rem = [i for i in range(len(items)) if i not in used]
    lh = next((i for i in rem if LETTERS_OR_HANDS.search(str(items[i].get("text") or ""))), None)
    if lh is not None:
        _take(lh)

    for i in range(len(items)):
        if len(chosen) >= TRIAL_ORDERS:
            break
        if i not in used:
            _take(i)
    return chosen[:TRIAL_ORDERS]


def _last_finished_film():
    """Return (row, paper_dict) of the newest finished comicfilm in tab Stories, or (None, None)."""
    try:
        from whatifs.core import store
        posted_ids = set()
        try:
            for s in store().rows("Specials"):
                if isinstance(s, dict) and str(s.get("status") or "").upper() == "POSTED" and str(s.get("yt_id") or "").strip():
                    posted_ids.add(str(s.get("id") or ""))
        except Exception:
            pass
        done = []
        for r, d in _comic_papers():
            ep = str(d.get("id") or r.get("id") or "").strip()
            short_id = str(r.get("short_id") or "").strip()
            step = str(d.get("step") or "").lower()
            if ep and (short_id.startswith("made") or step in ("done", "posted") or d.get("yt_id") or ep in posted_ids):
                stamp = str(d.get("closed") or r.get("ts") or "")
                done.append((stamp, r, d))
        if not done:
            return None, None
        done.sort(key=lambda x: x[0], reverse=True)
        return done[0][1], done[0][2]
    except Exception:
        return None, None


def _note_missing_once(ep):
    st = _read_state()
    if st.get("waited_for_film") == ep:
        return
    st["waited_for_film"] = ep
    _write_state(st)
    log(f"newpainter: last finished painted film {ep} pictures are no longer there: waiting for the next finished film", "INFO")


def _fetch_refs(raw_refs, dest_dir, PB, SK, ep):
    """Resolve reference picture entries (dict with style/kept, or bare filename/path) via Drive or STYLE_DIR."""
    refs = []
    for rf in raw_refs or ():
        if isinstance(rf, dict):
            if rf.get("style"):
                sp = os.path.join(PB.STYLE_DIR, str(rf.get("path") or "flow.jpg"))
                if os.path.isfile(sp):
                    refs.append(sp)
            elif rf.get("kept"):
                rp = os.path.join(dest_dir, str(rf["kept"]))
                if not os.path.isfile(rp):
                    if not SK._fetch(str(rf["kept"]), rp):
                        return None
                refs.append(rp)
        elif isinstance(rf, str) and rf:
            if os.path.isfile(rf):
                refs.append(rf)
            else:
                rp = os.path.join(dest_dir, os.path.basename(rf))
                if not os.path.isfile(rp):
                    if not SK._fetch(rf, rp):
                        return None
                refs.append(rp)
    return refs


def _entries_from_paper(paper, PB, ep):
    """Extract raw sheet order entries from paper['painted']['sheets']."""
    sheets = ((paper or {}).get("painted") or {}).get("sheets") or []
    out = []
    for sh in sheets:
        if not isinstance(sh, dict):
            continue
        sid = str(sh.get("id") or "").strip()
        text = str(sh.get("text") or "").strip()
        if not sid or not text:
            continue
        kept = str(sh.get("kept") or "")
        if not kept and sh.get("order_key"):
            kept = PB.kept_name(ep, sid, sh["order_key"])
        elif not kept:
            kept = PB.sheet_name(ep, sid)
        kind = str(sh.get("kind") or "")
        people = int(sh["people"]) if isinstance(sh.get("people"), int) else (
            len(sh.get("fields") or ()) if kind in PB.FIGURE_KINDS else (1 if sh.get("moment") else 0)
        )
        raw_refs = sh.get("refs")
        if raw_refs is None and sh.get("ref"):
            raw_refs = [sh["ref"]]
        out.append({
            "sid": sid,
            "kind": kind,
            "moment": bool(sh.get("moment")),
            "people": people,
            "text": text,
            "kept": kept,
            "refs": list(raw_refs or ()),
        })
    return out


def gather_orders(now=None, work_dir=None):
    """Fetch 3 sheet orders, reference pictures and old pictures from the last finished comicfilm in tab Stories."""
    from whatifs import paintbuy as PB, skins as SK
    row, paper = _last_finished_film()
    if not row:
        return []
    ep = str((paper or {}).get("id") or row.get("id") or "")
    dest_dir = work_dir or os.path.join(WORK, "newpainter_old", _slug(ep))
    os.makedirs(dest_dir, exist_ok=True)

    entries = []
    # Prefer the film's exact receipts (exact sent words + kept refs + kept PNG name) when present.
    rec_name = PB.receipts_name(ep)
    rec_path = os.path.join(dest_dir, rec_name)
    if not os.path.isfile(rec_path):
        try:
            SK._fetch(rec_name, rec_path)
        except Exception:
            pass
    if not os.path.isfile(rec_path):
        local = os.path.join(PB._wd(ep), PB.RECEIPTS)
        if os.path.isfile(local):
            rec_path = local
    if os.path.isfile(rec_path):
        try:
            with open(rec_path, encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                entries = [e for e in raw.values() if isinstance(e, dict)]
        except Exception:
            entries = []
    # Otherwise read directly from the film's paper painted["sheets"] (tab Stories, kind comicfilm).
    if len(entries) < TRIAL_ORDERS:
        entries = _entries_from_paper(paper, PB, ep)
    if len(entries) < TRIAL_ORDERS:
        _note_missing_once(ep)
        return []

    orders = []
    for e in entries:
        if not e.get("text") or not e.get("kept"):
            continue
        old_p = os.path.join(dest_dir, str(e["kept"]))
        if not os.path.isfile(old_p):
            try:
                if not SK._fetch(str(e["kept"]), old_p):
                    _note_missing_once(ep)
                    return []
            except Exception:
                _note_missing_once(ep)
                return []
        try:
            refs = _fetch_refs(e.get("refs"), dest_dir, PB, SK, ep)
        except Exception:
            refs = None
        if refs is None:
            _note_missing_once(ep)
            return []
        orders.append({
            "name": str(e.get("sid") or "sheet"),
            "kind": str(e.get("kind") or ""),
            "moment": bool(e.get("moment")),
            "people": int(e.get("people") or 0),
            "text": str(e["text"]),
            "refs": refs,
            "old_path": old_p,
        })
    picked = pick_orders(orders)
    if len(picked) < TRIAL_ORDERS:
        _note_missing_once(ep)
        return []
    return picked


def _default_send(mid, text, refs, out_path, seller_kind="pic_google_wide2k", ep="newpainter_trial"):
    """Ordinary buying road of the painter (sellers.buy): books Cost_Log and enforces the month's money stop."""
    from whatifs import sellers as SL
    return SL.buy(seller_kind, text, ep, out_path, refs=list(refs or ()), model=mid)


def run_trial(cand, orders=None, send=None, now=None, cap_inr=None, room_inr=None, work_dir=None, need_inr=None):
    """Send 3 orders word for word with the same refs to cand via the ordinary buying road (sellers.buy).

    Stamps tried_month BEFORE the first paid call, stops above NEW_PAINTER_INR,
    never re-buys old pictures, and lets the month's stop refuse the buy.
    """
    if not isinstance(cand, dict) or not cand.get("mid"):
        return {"ok": False, "why": "no_candidate", "pairs": [], "cost_inr": 0.0}
    picked = pick_orders(orders)
    if len(picked) < TRIAL_ORDERS:
        return {"ok": False, "why": "not_enough_orders", "pairs": [], "cost_inr": 0.0}
    try:
        usd_each = float(cand["unit_price"])
    except (TypeError, ValueError):
        return {"ok": False, "why": "unknown_price", "pairs": [], "cost_inr": 0.0}
    usd_inr = float(S("USD_INR", float) or 117.0)
    est_inr = usd_each * usd_inr * len(picked) + _looks_inr()      # K89C: the stop covers the pictures and the six looks
    cap = float(cap_inr) if cap_inr is not None else _cap_inr()
    if est_inr > cap + 1e-9:
        return {"ok": False, "why": "over_cap", "pairs": [], "cost_inr": 0.0, "est_inr": round(est_inr, 2)}
    room = float(room_inr) if room_inr is not None else _room_inr()
    if room < est_inr:
        return {"ok": False, "why": "no_room", "pairs": [], "cost_inr": 0.0, "est_inr": round(est_inr, 2)}
    need = float(need_inr) if need_inr is not None else _films_need_inr(now)
    if need > 0 and room - est_inr < need:      # K89C: never out of the money of a film still planned
        return {"ok": False, "why": "films_need_the_room", "pairs": [], "cost_inr": 0.0, "est_inr": round(est_inr, 2)}

    now = now or now_utc()
    mk = _month_key(now)
    mid = cand["mid"]
    prov = str(cand.get("provider") or "google")
    seller_kind = str(cand.get("seller_kind") or _sheet_kind())
    ep = f"newpainter_trial|{mid}|{mk}"

    # Stamp tried_month and known trial price BEFORE the first paid call so a crash never pays twice.
    st = _read_state()
    st["tried_month"] = mk
    st["trial_mid"] = mid
    st["trial_usd"] = usd_each
    _write_state(st)

    out_dir = work_dir or os.path.join(WORK, "newpainter_trial")
    os.makedirs(out_dir, exist_ok=True)
    use_ordinary = send is None
    fn = send or (lambda m, t, r, p: _default_send(m, t, r, p, seller_kind=seller_kind, ep=ep))
    pairs = []
    spent_usd = 0.0
    for idx, o in enumerate(picked):
        nm = str(o.get("name") or f"order_{idx + 1}")
        new_path = os.path.join(out_dir, f"new_{idx + 1}_{_slug(nm)}.png")
        try:
            got = fn(mid, o["text"], list(o.get("refs") or ()), new_path)
            if not got or not os.path.exists(got):
                return {"ok": False, "why": f"missing_output:{nm}", "pairs": [], "cost_inr": round(spent_usd * usd_inr, 2)}
            spent_usd += usd_each
            # Ordinary road (sellers.buy) already books Cost_Log; only book here for injected non-seller fakes.
            if not use_ordinary:
                try:
                    cost("newpainter_trial", prov, 1, usd_each, ep, model=mid, cid=f"newpainter|{mid}|{mk}|{idx + 1}")
                except Exception as e:
                    log(f"newpainter: trial picture {idx + 1} cost not booked ({scrub(e)[:60]})", "WARN")
        except Exception as e:
            why = scrub(e)[:80]
            if re.search(r"budget cap|money stop|credit exhausted|makers_shut|shut", why, re.I):
                return {"ok": False, "why": f"money_stop:{why}", "pairs": [], "cost_inr": round(spent_usd * usd_inr, 2)}
            return {"ok": False, "why": f"send_failed:{why}", "pairs": [], "cost_inr": round(spent_usd * usd_inr, 2)}
        pairs.append({"name": nm, "order": o["text"], "old_path": o["old_path"], "new_path": got})

    return {"ok": True, "why": "", "pairs": pairs, "cost_inr": round(spent_usd * usd_inr, 2)}


def active_model(default_model, kind=None):
    """Return the taken model id for PAINT_SHEET_KIND and its variants (never for voices)."""
    if kind is not None and (kind in VOICE_KINDS or kind not in painter_kinds()):
        return default_model
    if not on():
        return default_model
    active = str(_read_state().get("active") or "").strip()
    if not active or _family_of(active) != _family_of(default_model):      # K89C: taken for one seller, never ordered at the other
        return default_model
    from whatifs import samplekinds as SK
    return SK.NEXT.get(active) or active      # K89D: the seller ended the taken one: what draws in its place


# ------------------------------------------------------------------ Point 3: blind swapped judge
_JUDGE_SYSTEM = (
    "You compare two painted cartoon film images side by side: Image A and Image B. "
    "Neither is named. Answer JSON only with keys people, deed, depth, hands_letters; "
    "each value must be 'A', 'B', 'tie', or 'unclear'."
)
_JUDGE_PROMPT = (
    "Judge Image A vs Image B on four looks:\n"
    "1. people: same people as in our films (grown-up proportions, a jaw, a nose, small natural eyes)\n"
    "2. deed: the deed read at one look\n"
    "3. depth: depth, light and glow\n"
    "4. hands_letters: hands and letters right\n"
    "Answer JSON only: {\"people\": \"A|B|tie|unclear\", \"deed\": ..., \"depth\": ..., \"hands_letters\": ...}."
)


def _img_pair(path):
    mime = "image/jpeg" if str(path).lower().endswith((".jpg", ".jpeg")) else "image/png"
    with open(path, "rb") as f:
        return (mime, base64.b64encode(f.read()).decode("ascii"))


def _default_judge(pair_name, img_a, img_b):
    from whatifs import models as M
    images = [_img_pair(img_a), _img_pair(img_b)]
    return M.ask_vision(_JUDGE_SYSTEM, _JUDGE_PROMPT, images, episode="newpainter_trial")


def _score_look(ans, a_is_old):
    """Map one raw judge answer to {'new_wins', 'old_wins', 'people_worse', 'deed_worse', 'unclear'}."""
    if not isinstance(ans, dict):
        return {"unclear": True, "why": "not_a_dict"}
    new_side = "B" if a_is_old else "A"
    old_side = "A" if a_is_old else "B"
    new_wins = 0
    old_wins = 0
    people_worse = False
    deed_worse = False
    for key in CRITERIA:
        val = str(ans.get(key) or "").strip().upper()
        if val not in ("A", "B", "TIE"):
            return {"unclear": True, "why": f"unclear:{key}"}
        if val == new_side:
            new_wins += 1
        elif val == old_side:
            old_wins += 1
            if key == "people":
                people_worse = True
            elif key == "deed":
                deed_worse = True
    return {
        "unclear": False,
        "new_wins": new_wins,
        "old_wins": old_wins,
        "people_worse": people_worse,
        "deed_worse": deed_worse,
        "better": (new_wins > old_wins) and not people_worse and not deed_worse,
    }


def blind_judge(pairs, judge=None):
    """Judge 3 pairs twice each (sides swapped on pass 2) = 6 looks.

    Taken only if: no look is unclear, never worse on people or deed, and better in >= 4 of the 6 looks.
    """
    if len(pairs or ()) < TRIAL_ORDERS:
        return {"taken": False, "why": "not_enough_pairs", "better": 0, "looks": 0}
    fn = judge or _default_judge
    better = 0
    looks = 0
    for p in pairs[:TRIAL_ORDERS]:
        name = str(p.get("name") or "pair")
        old_p, new_p = p["old_path"], p["new_path"]
        for a_is_old, img_a, img_b in ((True, old_p, new_p), (False, new_p, old_p)):
            looks += 1
            try:
                ans = fn(name, img_a, img_b)
            except Exception as e:
                return {"taken": False, "why": f"judge_error:{scrub(e)[:60]}", "better": better, "looks": looks}
            sc = _score_look(ans, a_is_old)
            if sc.get("unclear"):
                return {"taken": False, "why": sc["why"], "better": better, "looks": looks}
            if sc["people_worse"]:
                return {"taken": False, "why": "worse_on_people", "better": better, "looks": looks}
            if sc["deed_worse"]:
                return {"taken": False, "why": "worse_on_deed", "better": better, "looks": looks}
            if sc["better"]:
                better += 1
    taken = better >= MIN_BETTER_LOOKS
    return {"taken": taken, "why": "" if taken else f"only_{better}_of_{looks}_better", "better": better, "looks": looks}


# ------------------------------------------------------------------ Point 4: taken, probation, rollback, notes
def _note_line(text, now=None):
    try:
        from whatifs import enddates as ED
        ED.note(text, now)
    except Exception as e:
        log(f"newpainter: monthly note skipped ({scrub(e)[:60]})", "WARN")
    log(text)


def take(cand_id, old_id, now=None, baseline_repaints=None, active_usd=None):
    """Switch future painted sheets to cand_id on 2-film probation; keep old_id named in the store. No card, no tap."""
    now = now or now_utc()
    st = _read_state()
    hist = [float(x) for x in (st.get("repaint_history") or ())][-HISTORY_LEN:]
    if baseline_repaints is None:
        base = (sum(hist) / len(hist)) if hist else 0.0
    else:
        base = float(baseline_repaints)
    usd = float(active_usd) if active_usd is not None else known_price(cand_id)
    line = f"New painter taken on 2-film probation: {cand_id} replaces {old_id} from the next film (old id kept)."
    st.update({
        "active": str(cand_id),
        "old": str(old_id),
        "since_month": _month_key(now),
        "tried_month": _month_key(now),
        "probation_left": PROBATION_FILMS,
        "baseline_repaints": round(base, 3),
        "line": line,
    })
    if usd:
        st["active_usd"] = round(usd, 6)
    _write_state(st)
    _note_line(line, now)
    return st


def reject(cand_id, why="", now=None):
    """Mark cand_id rejected for 180 days."""
    now = now or now_utc()
    st = _read_state()
    rej = dict(st.get("rejected") or {})
    rej[str(cand_id)] = _today(now).isoformat()
    st["rejected"] = rej
    st["tried_month"] = _month_key(now)
    line = f"New painter {cand_id} stayed out ({why or 'not clearly better'}); not tried again for {REJECT_DAYS} days."
    st["line"] = line
    _write_state(st)
    _note_line(line, now)
    return st


def record_film(refused=False, unreadable=False, repaints=0, now=None, film_id=""):
    """Check one finished painted film against probation and update last-5 repaint history.

    Returns 'idle' | 'probation' | 'passed' | 'reverted' | 'already'.
    """
    st = _read_state()
    fid = str(film_id or "").strip()
    seen = list(st.get("recorded_films") or ())
    if fid and fid in seen:
        return "already"

    now = now or now_utc()
    active = str(st.get("active") or "")
    left = int(st.get("probation_left") or 0)
    hist = [float(x) for x in (st.get("repaint_history") or ())][-HISTORY_LEN:]
    base = float(st["baseline_repaints"]) if st.get("baseline_repaints") is not None else ((sum(hist) / len(hist)) if hist else 0.0)

    if fid:
        seen = (seen + [fid])[-20:]
        st["recorded_films"] = seen
    hist = (hist + [int(repaints)])[-HISTORY_LEN:]
    st["repaint_history"] = hist

    if not active or left <= 0:
        _write_state(st)
        return "idle"

    if refused or unreadable or int(repaints) >= base + EXTRA_REPAINTS_FAIL - 1e-9:
        old_id = str(st.get("old") or _current_info()[2])
        why = "refusal" if refused else "unreadable answer" if unreadable else f"{int(repaints)} repaints vs {base:g} usual"
        rej = dict(st.get("rejected") or {})
        rej[active] = _today(now).isoformat()
        line = f"New painter {active} reverted to {old_id} after probation fault ({why}); old id restored."
        st.update({"active": "", "old": old_id, "probation_left": 0, "rejected": rej, "line": line})
        st.pop("active_usd", None)
        _write_state(st)
        _note_line(line, now)
        return "reverted"

    left -= 1
    st["probation_left"] = left
    if left == 0:
        st["line"] = f"New painter {active} passed its 2-film probation (old id {st.get('old') or ''} kept)."
        _write_state(st)
        _note_line(st["line"], now)
        return "passed"
    _write_state(st)
    return "probation"


def record_film_paper(row, paper=None, now=None):
    """Pull real repaint, refusal, and unreadable counts from a finished painted film's paper and call record_film()."""
    if not isinstance(row, dict) or not row.get("id"):
        return "idle"
    fid = str(row["id"])
    p = paper
    if p is None:
        try:
            from whatifs import comicfilm as CF
            p = next((d for _r, d in CF.papers() if str(d.get("id")) == fid), None)
        except Exception:
            p = None
    if not isinstance(p, dict):
        return "idle"
    if p.get("newpainter_recorded"):
        return "already"
    repaints = len(p.get("painted_twice") or {})
    refused = bool(p.get("paint_refusals"))
    unreadable = bool(p.get("paint_unreadable"))
    res = record_film(refused=refused, unreadable=unreadable, repaints=repaints, now=now, film_id=fid)
    try:
        p["newpainter_recorded"] = True
        from whatifs import comicfilm as CF
        CF._keep(p)
    except Exception:
        pass
    return res


def dashboard_line():
    """One plain line for the dashboard (owner_view), or '' when nothing happened."""
    return str(_read_state().get("line") or "")


def maybe_run(list_fn=None, current_usd=None, orders=None, send=None, judge=None, now=None,
              half_painted=None, room_inr=None, film_inr=None, work_dir=None, baseline_repaints=None):
    """Run candidate -> gather_orders -> 3-order trial -> blind swapped judge -> take or reject (180 days)."""
    if not on():
        return {"status": "off"}
    now = now or now_utc()
    cand = candidate(list_fn=list_fn, current_usd=current_usd, now=now,
                     half_painted=half_painted, room_inr=room_inr, film_inr=film_inr)
    if cand is None:
        return {"status": "none"}
    if orders is None:
        orders = gather_orders(now=now, work_dir=work_dir)
    if len(orders or ()) < TRIAL_ORDERS:
        return {"status": "skipped", "why": "not_enough_orders"}
    trial = run_trial(cand, orders=orders, send=send, now=now, room_inr=room_inr, work_dir=work_dir)
    if not trial["ok"]:
        return {"status": "skipped", "why": trial["why"]}
    verdict = blind_judge(trial["pairs"], judge=judge)
    if verdict["taken"]:
        take(cand["mid"], cand["current_model"], now=now, baseline_repaints=baseline_repaints, active_usd=cand["unit_price"])
        return {"status": "taken", "mid": cand["mid"], "verdict": verdict, "cost_inr": trial["cost_inr"]}
    reject(cand["mid"], why=verdict["why"], now=now)
    return {"status": "refused", "mid": cand["mid"], "verdict": verdict, "cost_inr": trial["cost_inr"]}
