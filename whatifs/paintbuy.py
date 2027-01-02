"""PAINTED SHEETS: buy one wide picture of a sheet's fields through the sellers door, cut it by its layout, check and key each field, and measure its points; a bad sheet is ordered once more, then given up. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, hashlib, json, math, os, re, shutil, unicodedata

from whatifs import beside as BS, paintletters as LT
from whatifs.core import S, WORK, log, scrub

KIND = "pic_google_wide2k"               # the seller kind a sheet is bought with by default (cell PAINT_SHEET_KIND; sellers / samplekinds)
FALLBACK_KIND = "pic_google_wide"        # the 1K wide kind: bought only where the cell names it (K30 M1: never as a way back)
MONEY_NO = re.compile(r"money stop|budget cap", re.I)      # a refusal for the month's or the film's money: no painter is asked after it
SHEET_KINDS = ("figure", "faces", "place", "things", "move", "back", "force")
FINE_KIND = "pic_gpt_wide"              # the finer painter of beings and thumbnails (cell PAINT_FINE_ON), paid out of the film's leftover
FINE_COVERS = 2                          # so many fine thumbnails are kept free while the sheets are bought
SHEET_REF_PX = 1280                      # K30 M2: a sheet's picture for the finer painter: a sheet of four people is not made smaller than that
FINE_REF_PX, FINE_LEAVES_USD = 1024, 4.0      # a reference at most so long; so much of fal's balance stays for the voices (about five films)
FIGURE_KINDS = ("figure", "faces", "move", "back")   # the kinds whose fields carry a figure to measure (body, stand, points, same being)
LAYOUTS = {"row": (4, 1), "row6": (6, 1), "grid": (2, 2), "six": (3, 2), "page6": (3, 2), "page9": (3, 3)}   # (columns, rows) of a sheet's fields, by its "layout"
REF_SENTENCE = "exactly this character, same face, armour or clothes, colours and proportions"
STYLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "style")      # our own picture: how people and places are drawn
STYLE_SENTENCE = ("The FIRST attached picture is the drawing style and nothing else: the same bold black outline, the same flat colours with one hard-edged shadow, the same grown-up proportions, faces and eyes, the same muted world with one warm light. "
                  "Take over only how it is drawn: not its people, not their clothes, not its things, not its poses.")
FOOD = re.compile(r"\b(?:eats?|eating|ate|bites?|chews?|food|cakes?|pies?|sauce|ketchup|jam|soup|stew|chocolate|pizza|tomato(?:es)?|berr(?:y|ies)|cherr(?:y|ies)|feast|crumbs?|burgers?|noodles|meat|bread)\b", re.I)
FOOD_SAY = "Food on a face is a pale orange-brown smear, never red, never a drop."      # 1 Jan 2027: a red drop on a cheek was read as blood
FLOW_SENTENCE = "The first attached picture shows only how we draw; nobody and nothing in it is in this film, not its light, colours or any corner mark."      # K30 L: with flow.jpg, on every flowing sheet and its thumbnail
# said to the painter at the door (never part of a sheet's key). Only what is wanted is named: a thing named is painted
LEGS_SAY = "Where a standing person's legs are apart, the gap shows only the place behind."
SKIN_SAY = "The skin round every mouth is clean and of one even colour."
MIDWAY_SAY = "A blow or a change that a field tells is painted while it happens; a fall as it begins or lands."      # 2 Jan 2027: nothing hangs stopped in mid-air in a picture that is held
OWNER_SAY = "Each hat, crown and thing is its owner's alone."
SPLASH_SAY = "A fall into water is painted at the splash, the whole body still seen."
WET = re.compile(r"\bsplash|\b(?:falls?|falling|fell|drops?|plunges?|topples?|tumbles?)\b[^.]{0,50}\b(?:water|sea|river|lake|pond|pool|waves?)\b", re.I)


def flow_rules(sheet, text, most):
    """The order of a flowing film's sheet as it leaves, with our rules behind it, each only while it fits in `most` letters: no picture of the order is ever shortened for one."""
    flow = isinstance(sheet, dict) and sheet.get("flow")
    if not flow or not text or flow == "act": return text
    say = [LEGS_SAY, SKIN_SAY] if flow == "cast" else ([SPLASH_SAY] if WET.search(text) else []) + [MIDWAY_SAY, LEGS_SAY, OWNER_SAY, SKIN_SAY]
    for line in say:
        if line not in text and len(text) + 1 + len(line) <= most: text = f"{text}\n{line}"
    return text
INDEX = "painted_index.json"             # in a film's sheet folder: which sheet of which being was bought first, and its cut fields
EDGES_MIN, GROUND_MIN, GROUND_MAX, BODY_MIN = 0.97, 0.25, 0.92, 0.85
FACES_GROUND_MIN = 0.06      # RULES 68 (30 Dec 2026): a close-up is ordered to fill its field, so little ground is no fault of it; one good sheet of four faces had 13 percent in one field and was refused whole
SHEET_INSET = 4                            # RULES 8: every field of a sheet is cut so many pixels inside its borders
CLOSE_LINE = 2                             # RULES 8: the close force field is measured on the 3rd pixel line from its border
WIDE_MIN = 1920                          # a non-figure field narrower than this is enlarged (storylarge), as a skin is
FIG_MIN = 1300                           # a figure field is enlarged until the sheet's tallest figure is at least this many points high
PLACE_FLAT_MAX, BLACK_MEAN = 0.60, 16.0
POINTS_SYSTEM = "You measure points on painted cartoon figures. Answer with JSON only."


def on():
    """The painted sheets switch (cell PAINTED_ON)."""
    return bool(S("PAINTED_ON", bool))


def _is_moment(sheet):
    return isinstance(sheet, dict) and str(sheet.get("kind") or "") == "place" and sheet.get("moment") is True


def style_picture(sheet):
    """Our own style picture for this sheet (flow.jpg, the one look, for every sheet), or None while it is not there or its cell is off."""
    if isinstance(sheet, dict) and sheet.get("flow") == "act": return None      # its first picture is the guide page, its second the person
    try:
        if not S("PAINT_STYLE_PICTURE_ON", bool): return None
    except Exception: return None
    p = os.path.join(STYLE_DIR, "flow.jpg")
    return p if os.path.exists(p) else None


def _slug(x):
    return re.sub(r"[^a-z0-9]+", "_", str(x or "").lower()).strip("_") or "x"


def _ep(fid):
    return str(fid.get("id") or "") if isinstance(fid, dict) else str(fid or "")


def _sid(sheet):
    return str(sheet.get("id") or "") if isinstance(sheet, dict) else str(sheet or "")


def sheet_name(fid, sheet):
    """The sheet's file name for ever: paint_<film>_<sheet>.png (kept by film and sheet id)."""
    return f"paint_{_slug(_ep(fid))}_{_slug(_sid(sheet))}.png"


def field_name(fid, sheet, field):
    """A cut field's file name for ever: paint_<film>_<sheet>_<field>.png."""
    name = str(field.get("name") or "") if isinstance(field, dict) else str(field or "")
    return f"paint_{_slug(_ep(fid))}_{_slug(_sid(sheet))}_{_slug(name)}.png"


def order_key(sheet, refs=()):
    """K30 M3: a short hash of a sheet's order and of the pictures handed with it (not our own style picture): what was painted from another order is another sheet. A second painting of an order (the fault
    named, or a refusal said in other words) is that order's."""
    if sheet.get("order_key"): return str(sheet["order_key"])
    from whatifs import firsttry as FT, flowplan as FP
    text = str(sheet.get("text") or "").split(AGAIN_SAY)[0]; said = re.sub(rf"\n(?:{re.escape(FT.SEE)}|{re.escape(FP.SHOWS)}|{re.escape(FP.CHANGED)})[^\n]*", "", text)
    said = FP.unshortened(sheet, said)      # a sheet painted before its fields began with their deed, or before they gave the last line room, is still the same sheet
    h = hashlib.md5(said.replace(FP.NONE, FP.NONE_KEY).strip().encode("utf-8"))
    for v in (refs, sheet.get("ref"), sheet.get("reference"), sheet.get("refs")):
        for x in v if isinstance(v, (list, tuple)) else [v]:
            x = x[1] if isinstance(x, (list, tuple)) and len(x) == 2 else x
            if isinstance(x, str) and os.path.isfile(x):
                with open(x, "rb") as f: h.update(hashlib.md5(f.read()).digest())
    return h.hexdigest()[:8]


def kept_name(fid, sheet, key):
    """The sheet's name in the store: paint_<film>_<sheet>_<order>.png."""
    return f"paint_{_slug(_ep(fid))}_{_slug(_sid(sheet))}_{key}.png"


def _key_of(path):
    """The order a sheet's picture on this machine was painted from; "" = not written beside it."""
    try:
        with open(path + ".order", encoding="utf-8") as f: return f.read().strip()
    except OSError: return ""


def _keep_order_beside(path, key):
    try:
        with open(path + ".order", "w", encoding="utf-8", newline="\n") as f: f.write(key)
    except OSError: pass


def _keep_order(name, path, key):
    """A bought sheet into the store under its order's name, the order written beside it on this machine."""
    _keep_order_beside(path, key)
    from whatifs import skins as SK
    return SK._keep(name, path)


RECEIPTS = "paint_receipts.json"
RECEIPTS_EVERY = 4      # K89C: the receipts file goes to Drive after every fourth page and at the film's last, not after each


def film_painter(fid, kind):
    """K89D: the model the film `fid` keeps for an order of `kind`, for its Shorts. Never the one taken since: a film with no name kept was painted by the seller's own."""
    from whatifs import samplekinds as SAMPLE
    base = SAMPLE.KINDS[kind]["model"]
    return str(((_paper(fid) or {}).get("painter_models") or {}).get(base) or base)


def _painter_model(p_obj, kind):
    """The model id an order of `kind` carries. A film's pages come from two painters, so it keeps one name per seller's model (KINDS[kind]["model"]), in painter_models."""
    from whatifs import samplekinds as SAMPLE
    base = SAMPLE.KINDS[kind]["model"]
    kept = p_obj.get("painter_models") if isinstance(p_obj, dict) else None
    if isinstance(kept, dict) and kept.get(base): return str(kept[base])
    try:
        from whatifs import newpainter as NP
        name = NP.active_model(base, kind=kind)
    except Exception:
        name = base
    if isinstance(p_obj, dict) and p_obj.get("id"):
        p_obj.setdefault("painter_models", {})[base] = name
        try:
            from whatifs import comicfilm as CF
            CF._keep(p_obj)
        except Exception as e: log(f"the painter of film {p_obj['id']} was not written on its paper ({scrub(e)[:80]})", "WARN", p_obj["id"])
    return name


def receipts_name(fid):
    """The Drive name of a film's sheet-order receipts (used by newpainter.gather_orders)."""
    return f"paint_receipts_{_slug(_ep(fid))}.json"


def _save_receipt(ep, sheet, words, pics, kept, key, folder, p_obj=None, again=False):
    """Persist the exact words, kept PNG name, and kept reference pictures of a bought sheet."""
    sid = _sid(sheet)
    if not sid or not words or not kept:
        return
    try:
        from whatifs import skins as SK
        rpath = os.path.join(folder, RECEIPTS)
        if not os.path.isfile(rpath):      # K89C: a later job on another machine goes on with the film's receipts, never over them
            os.makedirs(folder, exist_ok=True)
            try: SK._fetch(receipts_name(ep), rpath)
            except Exception as e: log(f"painted sheet {sid}: the film's receipts were not fetched ({scrub(e)[:80]})", "INFO", ep)
        try:
            with open(rpath, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        refs_out = []
        paper = p_obj if isinstance(p_obj, dict) and p_obj.get("id") else None
        there = set(data.get("_refs") or ()) | set((paper or {}).get("paint_refs_kept") or ())      # the pictures of this film that lie in Drive
        had_refs = len(there)
        style_abs = os.path.abspath(os.path.join(STYLE_DIR, "flow.jpg"))
        for i, rp in enumerate(pics or ()):
            if not isinstance(rp, str) or not os.path.isfile(rp):
                continue
            if os.path.abspath(rp) == style_abs:
                refs_out.append({"style": True, "path": "flow.jpg"})
            else:
                try:      # K89C: named by what is in it: the same picture under many pages goes to Drive once a film
                    with open(rp, "rb") as f: rname = f"paintref_{hashlib.sha256(f.read()).hexdigest()[:12]}{os.path.splitext(rp)[1] or '.png'}"
                    if rname not in there:
                        if not SK._keep(rname, rp): continue
                        there.add(rname)
                    refs_out.append({"style": False, "kept": rname})
                except Exception:
                    pass
        kind = str(sheet.get("kind") or "")
        people = int(sheet["people"]) if isinstance(sheet.get("people"), int) else (len(sheet.get("fields") or ()) if kind in FIGURE_KINDS else (1 if _is_moment(sheet) else 0))
        data[sid] = {
            "sid": sid,
            "ep": _ep(ep),
            "kind": kind,
            "moment": _is_moment(sheet),
            "people": people,
            "text": str(words),
            "kept": str(kept),
            "order_key": str(key),
            "refs": refs_out,
        }
        data["_refs"] = sorted(there)      # the entries beside the sheets' own are no dicts: newpainter.gather_orders reads the dicts alone
        data["_new"] = int(data.get("_new") or 0) + 1
        left = (paper or {}).get("sheets_left")
        last = left == 0 and data.get("_last") in (None, sid) and (not again or data.get("_last") == sid)
        send = last or data["_new"] >= RECEIPTS_EVERY
        if last: data["_last"] = sid
        if send: data["_new"] = 0
        os.makedirs(folder, exist_ok=True)
        tmp = rpath + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, separators=(",", ":"))
        os.replace(tmp, rpath)
        if send and not SK._keep(receipts_name(ep), rpath):
            log(f"painted sheet {sid}: the receipts did not reach Drive: the next page sends them", "WARN", ep)
        if paper is not None and len(there) != had_refs:
            from whatifs import comicfilm as CF
            paper["paint_refs_kept"] = sorted(there); CF._keep(paper)
    except Exception as e:
        log(f"painted sheet {sid}: receipt not saved ({scrub(e)[:80]})", "WARN", ep)


def fine_inr():
    """One picture of the finer painter at today's price, in rupees."""
    from whatifs import sellers as SL
    return float(SL.usd(FINE_KIND)) * S("USD_INR", float)


def _small(path, folder, most=FINE_REF_PX):
    """A reference picture at most `most` long, its copy in the film's own folder: a reference is billed by its size, and a face is known at that size."""
    from PIL import Image
    try:
        with Image.open(path) as im:
            if max(im.size) <= most: return path
            im = im.convert("RGB"); im.thumbnail((most, most), Image.LANCZOS)
        out = os.path.join(folder, os.path.splitext(os.path.basename(str(path)))[0] + ".small.jpg"); im.save(out, "JPEG", quality=93); return out
    except Exception:
        return path


def great_kept_inr():
    """What a finer sheet leaves alone: one great moment that really moves (paintalive.great) is worth more to a viewer than one finer figure."""
    from whatifs import paintalive as PA
    return PA.great_inr() if PA.great_most() else 0.0


def _fine_fits(p, inr, cover):
    """Does one finer picture fit under the film's own stop, with everything still to come: for a thumbnail the steps after the check with the door's look at its most; for a sheet everything from the
    sheets on (comicfilm._painter_rest, what may never fall at its most), the sheets not yet bought counted plain with one in five again, and two finer thumbnails kept free."""
    from whatifs import comicfilm as CF, storyrun as STR
    sec = float(p.get("seconds") or CF.ORDER_S[1]); g = CF.sheet_half(p)
    if cover: return CF._fits(p, inr + CF.door_inr(sec, own=True) - CF.door_inr(sec), "check")
    if not isinstance(p.get("sheets_left"), int): return False
    from whatifs import costguard as CG
    planned = next((float(x["inr"]) for x in CG.paid_steps("long", seconds=sec, pictures=CF.pictures_most(p), half=CF.half_picture_on(p)) if x["key"] == "painted_sheets"), 0.0)
    rest = CF._painter_rest(p, sec, gate=True) - planned + 1.2 * p["sheets_left"] * (sheet_inr() * g + STR.page_look_inr()) + STR.page_look_inr() + FINE_COVERS * max(0.0, inr - CF.picture_inr() * (0.5 if CF.half_picture_on(p) else 1.0)) + great_kept_inr()
    return CF._had(p["id"]) + inr + rest <= CF.stop(p, "pictures") + 1e-9


def fine_room(p, slot, cover=False):
    """May this one picture come from the finer painter? Only while the film's own stop holds (_fine_fits), the month's door is open and fal's balance is told, with the voices' money left in it.
    Nothing falls for it (no cuts) and a slot is asked once."""
    if not isinstance(p, dict) or not p.get("id") or not S("PAINT_FINE_ON", bool) or p.get("fine_off") or slot in (p.get("fine_asked") or []): return False
    from whatifs import comicfilm as CF
    if CF.second_telling(p): return False      # the first to give way for a film whose story was told twice
    from whatifs import governor as G, samplekinds as SK, sellers as SL
    if not SK._key("fal"): return False
    try:
        left = G._balance("fal"); inr = fine_inr()
        if left is None or left < FINE_LEAVES_USD + SL.usd(FINE_KIND) or not SL.door(FINE_KIND)[0]: return False
        return _fine_fits(p, inr, cover) and bool(G.extras_allowed(inr, kind="film", ref=p["id"])[0])
    except Exception as e:
        log(f"the finer painter was not asked ({scrub(e)[:100]})", "INFO", p.get("id")); return False


def fine(p, slot, part, text, path, refs=(), cover=False):
    """ONE picture by the finer painter, or None: then Google's road goes on exactly as before. Billed without a file (sellers.Unsettled) goes up: nobody else is paid for it. The paper says first that this slot was asked, so a job killed in the buy never asks it again; one lost
    answer (paid, no file) and this film asks the finer painter no more."""
    refs = [r for r in refs or () if r][:3]
    if not refs or not fine_room(p, slot, cover): return None
    from whatifs import comicfilm as CF, sellers as SL
    refs = [_small(r, os.path.dirname(os.path.abspath(path))) for r in refs]
    p.setdefault("fine_asked", []).append(slot); CF._keep(p)
    try:
        SL.buy(FINE_KIND, text, p["id"], path, refs=refs)
        if os.path.exists(path):
            p.setdefault("fine_bought", []).append(slot); CF._keep(p); return path
    except Exception as e:
        if isinstance(e, SL.Unsettled):      # billed, no file came: no other painter is paid for this slot
            p["fine_off"] = True; CF._keep(p); raise
        if SL.booked_inr() is not None: p["fine_off"] = True
        log(f"the finer painter gave no {part} ({scrub(e)[:120]}): Google's painter is asked", "WARN", p["id"])
        try:
            if os.path.exists(path): os.remove(path)
        except OSError: pass
    CF._keep(p); return None


def _seller_kind():
    """The kind a sheet is bought with: the cell PAINT_SHEET_KIND when it names a kind of the sellers'
    table, else the default above (pic_google_wide2k)."""
    try:
        from whatifs import samplekinds as SK
        k = str(S("PAINT_SHEET_KIND", str) or "").strip()
        return k if k in SK.KINDS else KIND
    except Exception:
        return KIND


LARGE = {"page6": "_6", "page9": "_9", "row6": "_6"}      # the pages that only the finer painter can make: he alone takes their shape (paintpage)


def kind_of(sheet):
    """The kind this very sheet is bought with: a larger page, and a page of the finer level, have their own."""
    s = sheet if isinstance(sheet, dict) else {}
    if s.get("flow") == "act":      # 2 Jan 2027: the page of somebody who acts has one painter, whatever paints the scenes
        from whatifs import acting as AC
        return AC.PAGE_KIND
    base = _seller_kind(); large = LARGE.get(str(s.get("layout")), ""); fine_ = s.get("level") == "xhigh"
    if not large and not (fine_ and base == FINE_KIND): return base
    from whatifs import samplekinds as SK
    k = FINE_KIND + (large or "_4") + ("x" if fine_ else ""); return k if k in SK.KINDS else FINE_KIND + (large or "")


def sheet_inr(sheet=None):
    """One sheet at today's price: the kind in use at its bound (sellers.usd, as a picture is counted). sheet = this one, by its own kind."""
    try:
        from whatifs import sellers as SL
        return float(SL.usd(kind_of(sheet))) * S("USD_INR", float)
    except Exception:
        return 0.0


def _of(sheet):
    """The being (or place) a sheet is of: its "of" (paintplan's word), or "being" where a caller used that."""
    if not isinstance(sheet, dict):
        return ""
    return str(sheet.get("of") or sheet.get("being") or "").strip()


def _index_read(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _remember(folder, ep, sheet, fields):
    """Write down, in the sheet folder, that this sheet was bought for its being and where its cut fields
    lie, in buying order: the first sheet of a being is the reference for every later one (buy_sheet)."""
    sid, of = _sid(sheet), _of(sheet)
    if not sid or not of or not fields:
        return
    try:
        os.makedirs(folder, exist_ok=True); path = os.path.join(folder, INDEX)
        d = _index_read(path)
        d[sid] = {"of": of, "kind": str(sheet.get("kind") or ""), "ep": str(ep or ""),
                  "fields": [{"name": str(f.get("name") or ""), "file": str(f.get("file") or "")}
                             for f in fields if isinstance(f, dict) and f.get("file")], **({"moment": True} if _is_moment(sheet) else {})}
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f)
        os.replace(tmp, path)
    except Exception:
        pass


def _ref_field_of(folder, of, sid="", ep=""):
    of, cur_ep = str(of or "").strip(), _ep(ep)
    if not of:
        return None
    for osid, ent in _index_read(os.path.join(folder, INDEX)).items():
        if osid == sid or not isinstance(ent, dict) or ent.get("moment") or str(ent.get("of") or "").strip().lower() != of.lower():      # a moment field has beings in it: never a reference picture
            continue
        ent_ep = str(ent.get("ep") or "").strip()
        if cur_ep and ent_ep and ent_ep != cur_ep:
            continue
        for f in ent.get("fields") or []:
            fp = str(f.get("file") or "") if isinstance(f, dict) else ""
            if fp and os.path.exists(fp):
                return fp
        break
    return None


def _moment_refs(folder, sheet, refs=(), ep=""):
    """For a moment sheet: [(name, path)] for each of its beings (at most three) whose first bought sheet has a cut field on disk."""
    raw_refs = refs
    if not raw_refs and isinstance(sheet, dict) and sheet.get("refs"):
        raw_refs = sheet["refs"]
    if raw_refs:
        given = []
        for item in (raw_refs if isinstance(raw_refs, (list, tuple)) else [raw_refs]):
            if isinstance(item, (list, tuple)) and len(item) == 2 and item[1] and os.path.exists(str(item[1])):
                given.append((str(item[0]).strip(), str(item[1])))
            elif isinstance(item, str) and os.path.exists(item):
                given.append(("", item))
        if given:
            return given[:8 if isinstance(sheet, dict) and sheet.get("flow") else 3]      # 2 Jan 2027: a flowing page brings its places too
    if isinstance(sheet, dict) and sheet.get("flow"): return []
    out, sid = [], _sid(sheet)
    beings = [str(b).strip() for b in (sheet.get("beings") or []) if isinstance(b, str) and str(b).strip()][:3]
    for b in beings:
        fp = _ref_field_of(folder, b, sid=sid, ep=ep)
        if fp:
            out.append((b, fp))
    return out


def _ref_field(folder, sheet, refs=(), ep=""):
    """ONE reference picture for this sheet, as the seller door takes them (comicfilm.buy hands its
    people's pictures as refs): a handed-in reference first (the refs argument, then the sheet's own
    "ref" / "reference" / "refs"), else the first cut field of the first sheet bought for the same
    being in this folder (its index, accepted sheets of this film only). None = this is the first."""
    if refs:
        one = refs[0] if isinstance(refs, (list, tuple)) else refs
        if one:
            return one
    if isinstance(sheet, dict):
        for key in ("ref", "reference"):
            if sheet.get(key):
                return sheet[key]
        own = sheet.get("refs")
        if isinstance(own, (list, tuple)) and own and own[0]:
            return own[0]
        if isinstance(own, str) and own:
            return own
    return _ref_field_of(folder, _of(sheet), sid=_sid(sheet), ep=ep)


def _wd(fid, wd=None):
    out = str(wd or os.path.join(WORK, _slug(_ep(fid)), "painted_sheets"))
    os.makedirs(out, exist_ok=True)
    return out


def _paper(fid):
    if isinstance(fid, dict):
        return fid if fid.get("id") else None
    try:
        from whatifs import comicfilm as CF
        return next((d for _r, d in CF.papers() if str(d.get("id")) == _ep(fid)), None)
    except Exception:
        return None


def _pays(fid, need_inr, pays=None):
    """The film's money stop before a buy, exactly as a painted skin asks it (skins._default_pays /
    comicfilm._pays, with the month's door inside); an injected pays(need_inr) is the test's purse."""
    if pays is not None:
        try:
            return bool(pays(float(need_inr)))
        except Exception as e:
            log(f"the painted sheet's purse could not be asked ({scrub(e)[:100]})", "WARN", _ep(fid)); return False
    p = _paper(fid)
    if not isinstance(p, dict) or not p.get("id"):
        log("no painted sheet is bought: no film paper, so no purse", "WARN", _ep(fid)); return False
    try:
        from whatifs import skins as SK
        return bool(SK._default_pays(p, float(need_inr)))
    except Exception as e:
        log(f"no painted sheet is bought: {scrub(e)[:120]}", "WARN", _ep(fid)); return False


def _cut_words(text, most):
    """The order within `most` letters: its longest lines are shortened at a word, no line is dropped."""
    L = text.split("\n")
    while (over := len("\n".join(L)) - most) > 0:
        k = max(range(len(L)), key=lambda i: len(L[i]))
        if not L[k]: break
        short = L[k][:max(len(L[k]) - over, len(L[k]) // 2)]; L[k] = short.rsplit(" ", 1)[0] if " " in short else short
    return "\n".join(L)[:most]


def _mended(kind, sheet, text, refs, folder):
    """(order, pictures) as this painter takes them: what it would refuse for a reason of our own is put right here (the picture added, the pictures and words cut)."""
    from whatifs import samplekinds as SAMPLE
    refs = [r for r in refs if r][:SAMPLE.KINDS[kind]["max_refs"]]
    if kind.startswith(FINE_KIND) and not refs:      # it works from a picture: our own goes, whatever the style cell says
        how = os.path.join(STYLE_DIR, "flow.jpg")
        if os.path.exists(how): refs = [how]; text = text if FLOW_SENTENCE in text else f"{FLOW_SENTENCE}\n{text}"
    if not text.isascii(): text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    if kind.startswith(FINE_KIND): refs = [_small(r, folder, SHEET_REF_PX) for r in refs]      # K30 M2: billed by their size
    return _cut_words(text, SAMPLE.text_most(kind)), refs


def _unfit(kind, text, refs):
    """Why this painter would still refuse the order for a reason of our own; "" = it would not."""
    from whatifs import samplekinds as SAMPLE
    if not text.strip(): return "the order has no words"
    if kind.startswith(FINE_KIND) and not refs: return "this painter works from a picture and there is none to hand it"
    return ""


def _old_taken(ep, sid, key):
    from whatifs import setplan as SPL
    SPL._row("oldpaint", f"{ep}|{sid}", None, json=SPL._js({"key": key}))


def _old_paid(ep, sid, key, dest):
    """JOB K33 d: a painting the code before the update paid for lies in the store under the sheet's name, with no order: it counts as this order's, once (the row says whose it became)."""
    from whatifs import setplan as SPL, skins as SK
    try:
        row = next((r for r in SPL.ST.rows("oldpaint") if r["id"] == f"{ep}|{sid}"), None)
        if row and json.loads(row.get("json") or "{}").get("key") != key: return False
        if not SK._fetch(sheet_name(ep, sid), dest): return False
        _old_taken(ep, sid, key); _keep_order(kept_name(ep, sid, key), dest, key); return True
    except Exception as e:
        log(f"painted sheet {sid}: its file from before the update was not looked for ({scrub(e)[:80]})", "WARN", ep); return False


def buy_sheet(fid, sheet, wd=None, buy=None, pays=None, force=False, refs=(), paper=None, skip_pays=False, before_full=None, kept=None, tally=None, again_for="fault"):
    """ONE sheet bought through the sellers door (cell PAINT_SHEET_KIND, pic_google_wide2k by default;
    a seller that is down gives way to the other painter at 2K, never to 1K), kept by film
    and sheet id in Drive (skins._keep/_fetch) so it is never bought twice. A later sheet of a being is
    ordered with ONE cut field of its first sheet as the reference picture (refs, as comicfilm.buy hands
    them to sellers.buy) and the sentence naming exactly this character; the first sheet of a being
    carries no reference. The money stop is asked before the seller, as for a painted place. Returns
    the file, or None when nothing was bought (the caller goes the stage way; this never stops a film)."""
    ep, sid = _ep(fid), _sid(sheet)
    text = str(sheet.get("text") or "").strip() if isinstance(sheet, dict) else ""
    if FOOD.search(text) and FOOD_SAY not in text: text = f"{text} {FOOD_SAY}"      # said at the door, not in the order: no painting that is there gets another key by it
    if not sid or not text:
        log("no painted sheet is bought: the sheet has no id or no order", "WARN", ep); return None
    folder = _wd(fid, wd); key = order_key(sheet, refs); name = kept_name(ep, sid, key); dest = os.path.join(folder, sheet_name(ep, sid))
    from whatifs import paintplan as PP, skins as SK
    text = PP.stain_rule(text)      # job 117 lesson 8: said as the order leaves and never part of its key, so that a sheet painted or ordered before the rule is still the same sheet
    from whatifs import samplekinds as SAMPLE
    text = flow_rules(sheet, text, SAMPLE.text_most(kind_of(sheet)))
    if not force:
        if os.path.exists(dest):
            if _key_of(dest) in ("", key):
                return dest
            try: os.remove(dest); os.remove(dest + ".order")      # K30 M3: an old page of another order; it stays in the store under its own name
            except OSError: pass
        try:
            if SK._fetch(name, dest):
                _keep_order_beside(dest, key); return dest
        except Exception:
            pass
        if _old_paid(ep, sid, key, dest): return dest      # JOB K33 d
    slot = f"{ep}|sheet|{sid}|{int(bool(force))}"
    p_obj = paper if isinstance(paper, dict) else _paper(fid)
    use_later, SL = False, None
    if buy is None and S("PICTURE_HALF_PRICE_ON", bool):
        from whatifs import sellers as SL
        use_later = SL.pic_later_active(slot, p_obj)
    ordered = bool(use_later and SL.pic_known(slot))      # already out at half price: read, never asked of another painter
    rec, save = _tally(paper, tally); mine, marked = f"{sid}|{key}", False
    if rec is not None and mine in (rec.get("painted_twice") or {}) and not (force and ordered):      # K33 e: this order was painted again already, in whatever job: what is kept of it serves
        log(f"no painted sheet is bought for {sid}: it has had its second painting", "INFO", ep); return None
    if not skip_pays and not ordered:
        if not _pays(fid, sheet_inr(sheet), pays):
            log(f"no painted sheet is bought for {sid}: the money stop said no", "WARN", ep); return None
    if force:
        try:
            from whatifs import setplan as SPL
            SPL._row("sheetagain", f"{ep}|{sid}", None, json=SPL._js({"inr": sheet_inr(sheet), "why": scrub(" ".join((text.partition(AGAIN_SAY)[2] or ("its maker refused the first order" if REFUSED_SAY in text else "")).split()))[:160].strip()}))
        except Exception as e: log(f"second sheet not counted ({scrub(e)[:80]})", "WARN", ep)
    bare = bool(sheet.get("bare"))
    style = None if bare and not sheet.get("flow") else style_picture(sheet)      # our own drawing goes with a flowing sheet even when its maker refused the first order
    if bare:
        refs_list = [style] if style else []
    elif _is_moment(sheet):
        mrefs = _moment_refs(folder, sheet, refs, ep=ep)
        refs_list = [_shown(fp) for _nm, fp in mrefs]
        words = ("second", "third", "fourth")      # a flowing page says its own pictures
        notes = []
        for idx, (nm, _fp) in enumerate(mrefs):
            which = words[idx] if style and idx < len(words) else ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth")[idx]
            notes.append(f"The {which} attached picture is {nm}: exactly this face, hair and clothes." if nm else f"The {which} attached picture is a being of this moment: exactly this face, hair and clothes.")
        if notes and not sheet.get("flow"):      # a flowing sheet's order says itself who stands where in the attached pictures
            text = f"{text} {' '.join(notes)}"
        if style:
            refs_list = [style] + refs_list
            if not sheet.get("flow"): text = f"{STYLE_SENTENCE}\n{text}"      # a flowing sheet's order says itself what flow.jpg is (FLOW_SENTENCE)
    else:
        ref = _ref_field(folder, sheet, refs, ep=ep)
        refs_list = [_shown(ref)] if ref else []
        if ref and REF_SENTENCE not in text:
            text = f"{text} Use the {'SECOND attached' if style else 'reference'} picture: {REF_SENTENCE}."
        if style:
            refs_list = [style] + refs_list; text = f"{STYLE_SENTENCE}\n{text}"
    def keep():      # K30 M5: what is paid and kept is no longer "out": a job stopped over the look at it loses nothing
        try:
            if _keep_order(name, dest, key) and kept is not None: kept()
        except Exception: pass

    if buy is None and not ordered and (str(sheet.get("kind") or "") in FIGURE_KINDS or _is_moment(sheet)) and not sheet.get("flow"):
        if before_full is not None and fine_room(p_obj, slot): before_full()
        if fine(p_obj, slot, f"paint-{sid}", text, dest, refs_list):
            keep(); return dest
    from whatifs import samplekinds as SAMPLE
    kind = kind_of(sheet)
    if ordered and SAMPLE.KINDS[kind]["provider"] != "google": kind = KIND      # an order out is read from the painter it went to
    kinds = [kind] if ordered or sheet.get("layout") in LARGE or sheet.get("flow") == "act" else [kind, KIND if SAMPLE.KINDS[kind]["provider"] == "fal" else FINE_KIND]      # K30 M1: a seller that is down gives way to the other painter at 2K, never to 1K
    if isinstance(p_obj, dict) and (p_obj.get("fine_off") or slot in (p_obj.get("fine_asked") or [])):      # the finer painter is not asked a second time by the back door
        kinds = [k for k in kinds if not k.startswith(FINE_KIND)]
    err = None; sent_words = sent_pics = None
    for k in kinds:
        words, pics = _mended(k, sheet, text, refs_list, folder)
        if why := _unfit(k, words, pics):      # our own fault: never answered by another painter in silence
            log(f"the painted sheet {name} cannot be ordered as {k}, a fault of our code: {why}", "ERROR", ep)
            if not (isinstance(p_obj, dict) and p_obj.get("id")): return None
            from whatifs import comicfilm as CF
            CF._away(p_obj, "painter_fault", f"The long film '{p_obj.get('title') or p_obj['id']}' waits: a fault in our own program stops one of its paintings ({why}). Give this card to a coding assistant.", at_once=True)
            raise CF.Waits(f"{CF.OUR_WAIT}: the painted sheet {sid}: {why}")
        if k != kind:
            from whatifs import sellers as SL
            dearer = float(SL.usd(k)) - float(SL.usd(kind))
            if dearer > 0 and not _pays(fid, float(SL.usd(k)) * S("USD_INR", float), pays): break
        painter_model = _painter_model(p_obj, k)      # K89B (5), K89C: the film keeps the painter it began with, to its last repaint
        try:
            if force and rec is not None and mine not in (rec.get("painted_twice") or {}):      # K33 e: written before the money goes, so a job killed here never buys a third
                rec.setdefault("painted_twice", {})[mine] = again_for; marked = True; save()
                log(f"SECOND PAINTING no. {len(rec['painted_twice'])} of this film: sheet {sid}, for {again_for}: {scrub(str(sheet.get('text') or '').partition(AGAIN_SAY)[2].strip() or 'its maker refused the first words')[:160]}", "INFO", ep)      # the month reckons one sheet in five: this says the real number and the cause
            if before_full is not None and (buy is not None or not use_later): before_full()      # K30 M5: "out" is set just before money goes out (picture_later asks it itself)
            if buy is not None:
                buy(k, words, ep, dest, refs=pics)      # K89C: once
            elif use_later:
                SL.picture_later(k, words, ep, dest, name=name, refs=pics, slot=slot, p=p_obj, before_full=before_full, model=painter_model)
            else:
                from whatifs import sellers as SL
                SL.buy(k, words, ep, dest, refs=pics, model=painter_model)      # K89C: once. A TypeError after the money went is a fault like any other, never a second order
        except Exception as e:
            from whatifs import sellers as SL
            if isinstance(e, (SL.PictureLater, SL.Unsettled)):
                if isinstance(e, SL.Unsettled) and isinstance(p_obj, dict) and p_obj.get("id"):
                    p_obj["paint_unreadable"] = int(p_obj.get("paint_unreadable") or 0) + 1
                    try:
                        from whatifs import comicfilm as CF
                        CF._keep(p_obj)
                    except Exception:
                        pass
                raise
            err = e
            try:
                if os.path.exists(dest): os.remove(dest)
            except OSError:
                pass
            if type(e).__name__ in ("Refused", "Declined"):
                REFUSED.add(f"{fid}|{sid}")
                if isinstance(p_obj, dict) and p_obj.get("id"):
                    p_obj["paint_refusals"] = int(p_obj.get("paint_refusals") or 0) + 1
                    try:
                        from whatifs import comicfilm as CF
                        CF._keep(p_obj)
                    except Exception:
                        pass
            if type(e).__name__ in ("Unsettled", "Refused", "Declined", "TypeError") or k == kinds[-1] or MONEY_NO.search(str(e)):      # K89C: a fault of our code is never bought again at the other painter
                break
            log(f"the painted sheet {name} was not drawn as {k} ({scrub(e)[:100]}): the other painter is asked", "WARN", ep)
            continue
        err = None; sent_words, sent_pics = words, pics
        if k != kind and isinstance(p_obj, dict) and p_obj.get("id"):      # the film's record says which sheets came from the other painter
            from whatifs import comicfilm as CF
            p_obj.setdefault("painted_by", {})[sid] = k; CF._keep(p_obj)
        break
    if err is not None:
        if marked: rec["painted_twice"].pop(mine, None); save()      # the seller said no: nothing was painted, so nothing counts
        log(f"the painted sheet {name} was not drawn ({scrub(err)[:120]}): the stage way is taken", "WARN", ep)
        return None
    if not os.path.exists(dest):
        if isinstance(p_obj, dict) and p_obj.get("id"):
            p_obj["paint_unreadable"] = int(p_obj.get("paint_unreadable") or 0) + 1
            try:
                from whatifs import comicfilm as CF
                CF._keep(p_obj)
            except Exception:
                pass
        log(f"the painted sheet {name} brought no file: the stage way is taken", "WARN", ep); return None
    keep()
    if sent_words:
        _save_receipt(ep, sheet, sent_words, sent_pics, name, key, folder, p_obj=p_obj, again=force)
    return dest


# ------------------------------------------------------------------ cut and check

def _ground_mask(rgb, ground):
    """Ground-colour dots of an RGB array: the ground's own channels far ahead of the rest (the rule
    cutout.ground_of reads a green or magenta ground by)."""
    import numpy as np
    a = rgb.astype(np.int16); r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    if ground == "green":
        return (g - np.maximum(r, b) > 70) & (g > 45)
    if ground == "magenta":
        return (np.minimum(r, b) - g > 70) & (np.minimum(r, b) > 45)
    return np.zeros(rgb.shape[:2], bool)


def _rim_bad(line):
    """Is one rim row or column the ground colour or a separator: at least half its dots ground-coloured (green or magenta), or nine tenths of it one flat colour (a separator line)?"""
    import numpy as np
    a = np.asarray(line)
    if a.ndim != 2 or not len(a) or a.shape[1] < 3:
        return False
    ai = a[:, :3].astype(np.int16); r, g, b = ai[:, 0], ai[:, 1], ai[:, 2]
    if float((((g - np.maximum(r, b) > 70) & (g > 45)).mean())) >= 0.5:
        return True
    if float((((np.minimum(r, b) - g > 70) & (np.minimum(r, b) > 45)).mean())) >= 0.5:
        return True
    _v, counts = np.unique(ai.reshape(-1, 3), axis=0, return_counts=True)
    return float(counts.max() / len(ai)) >= 0.9


def _trim_place(rgb):
    """A place field trimmed inward until no rim row or column is the ground colour or a separator, at most 2 percent a side; still bad there, the field is not usable. Returns (trimmed, faults)."""
    import numpy as np
    out = np.asarray(rgb); faults = []
    if out.ndim != 3 or out.shape[0] < 3 or out.shape[1] < 3:
        return out, faults
    sides = (("top", 0), ("bottom", 1), ("left", 2), ("right", 3))
    trimmed = {name: 0 for name, _k in sides}
    for name, kind in sides:
        limit = int(0.02 * (out.shape[0] if kind < 2 else out.shape[1]))
        while trimmed[name] < limit and out.shape[0] > 2 and out.shape[1] > 2:
            line = out[0] if kind == 0 else out[-1] if kind == 1 else out[:, 0] if kind == 2 else out[:, -1]
            if not _rim_bad(line):
                break
            out = out[1:] if kind == 0 else out[:-1] if kind == 1 else out[:, 1:] if kind == 2 else out[:, :-1]
            trimmed[name] += 1
        line = out[0] if kind == 0 else out[-1] if kind == 1 else out[:, 0] if kind == 2 else out[:, -1]
        if _rim_bad(line):
            faults.append(f"the place field is not usable: its {name} rim is still the ground colour or a separator after trimming {trimmed[name]} row(s) or column(s) (at most 2 percent a side).")
    return out, faults


def _off_frame(rgb):
    """A full picture cut out of its sheet without the sheet's own frame (RULES 58): a white or black line round a field, and the sliver of the neighbour outside it, at most 4 of 100 a side. In the wide film they
    stood just outside the frame; upright they were a white bar down the picture. A night sky that is dark all the way in is no frame."""
    import numpy as np
    out = np.asarray(rgb)
    if out.ndim != 3 or min(out.shape[:2]) < 80: return out
    def frame(line, inner):
        m = np.median(line[:, :3], axis=0); near = (np.abs(line[:, :3].astype(np.int16) - m).max(axis=1) <= 30).mean() >= .8; lum, inn = float(m.mean()), float(inner[:, :3].mean())
        return near and ((lum >= 222 and inn < 205) or (lum <= 16 and inn > 24))
    for axis, end in ((0, 0), (0, 1), (1, 0), (1, 1)):
        a = out if axis == 0 else out.transpose(1, 0, 2)
        if end: a = a[::-1]
        n = max(3, int(.04 * len(a))); deep = a[n + 2:n + 8].reshape(-1, a.shape[2]); hit = [i for i in range(n) if frame(a[i], deep)]
        if hit:
            k = min(max(hit) + 3, n + 3); out = (out[k:] if not end else out[:-k]) if axis == 0 else (out[:, k:] if not end else out[:, :-k])
    return out


def _faces_fill():
    """PAINT_FACES_FILL: a faces field is a film close-up, as wide as its field (paintplan.order asks for it, the shot lets its lower edge run out of the frame)."""
    try: return on() and S("PAINT_FACES_FILL", bool)
    except Exception: return False


def _checks(rgb, name, kind, ground):
    """A field's faults as sentences ("" list = it passes): for a green or magenta ground the four outer
    edges are ground, the ground is 25 to 92 percent, and the figure is one body of at least 85 percent
    of all that is not ground; for a place, no flat ground and not nearly black. A figure field also
    records its figure: "body" the box of its largest piece as parts of the field and "stand" its
    lowest point (the box's bottom), so a row or six sheet keeps every pose's size and footing."""
    import cv2, numpy as np
    faults, info = [], {"body": None, "stand": None}
    h, w = rgb.shape[:2]
    if kind == "place":
        codes = (rgb[:, :, 0].astype(np.int32) << 16) | (rgb[:, :, 1].astype(np.int32) << 8) | rgb[:, :, 2].astype(np.int32)
        _v, counts = np.unique(codes, return_counts=True); flat = float(counts.max() / codes.size); mean = float(rgb.mean())
        info.update(flat_share=round(flat, 4), mean=round(mean, 2))
        if flat > PLACE_FLAT_MAX:
            faults.append(f"the place in field '{name}' is one flat colour with no painted ground in it.")
        if mean < BLACK_MEAN:
            faults.append(f"the place in field '{name}' is nearly black.")
        return faults, info
    if kind == "force":
        if ground not in ("green", "magenta"):
            return faults, info
        mask = _ground_mask(rgb, ground); non = ~mask
        info["ground_share"] = round(float(mask.mean()), 4)
        if not non.any():
            faults.append(f"the force field '{name}' is only ground.")
            return faults, info
        if name == "close":
            k = min(CLOSE_LINE, (min(non.shape) - 1) // 2)      # not the outermost line: one soft column there refused a good sheet (29 Dec 2026)
            edges = [float(non[k].mean()), float(non[-1 - k].mean()), float(non[:, k].mean()), float(non[:, -1 - k].mean())]
            if min(edges) < EDGES_MIN:
                faults.append("the close force field does not fill its field to every border.")
            return faults, info
        if name == "front":
            if not non[:, 0].any():
                faults.append("the front of the force does not touch the left border of its field.")
            return faults, info
        if name == "body":
            if not non[:, 0].any() or not non[:, -1].any():
                faults.append("the body of the force does not touch both the left and right borders of its field.")
            return faults, info
        return faults, info
    if ground not in ("green", "magenta"):
        return faults, info
    mask = _ground_mask(rgb, ground); share = float(mask.mean())
    edges = [float(mask[0].mean()), float(mask[-1].mean()), float(mask[:, 0].mean()), float(mask[:, -1].mean())]
    info.update(ground_share=round(share, 4), edge_min=round(min(edges), 4))
    close_up = kind == "faces" and _faces_fill()
    if close_up:      # a close-up fills its field: the shoulders run out below and at the sides, hair may touch the top, half a head may not
        up = max(1, int(0.6 * h))      # RULES 68: beside the head, not beside the shoulders: a coat, a hand, a rope low at the side refused a good sheet (30 Dec 2026)
        if min(edges[0], float(mask[:up, 0].mean()), float(mask[:up, -1].mean())) < 0.5: faults.append(f"the figure in field '{name}' crosses its field edge and touches the border.")
    elif min(edges) < EDGES_MIN:
        faults.append(f"the figure in field '{name}' crosses its field edge and touches the border.")
    if share < (FACES_GROUND_MIN if close_up else GROUND_MIN) or share > GROUND_MAX:
        faults.append(f"the ground in field '{name}' covers the wrong share of the field, so nothing can be cut cleanly from it.")
    non = ~mask; total = int(non.sum())
    if total == 0:
        faults.append(f"there is no figure in field '{name}', only ground.")
    else:
        n, _lab, st, _c = cv2.connectedComponentsWithStats(np.uint8(non))
        largest = int(st[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0
        info["body_share"] = round(largest / total, 4)
        if n > 1:
            comp = st[1 + int(st[1:, cv2.CC_STAT_AREA].argmax())]
            x0, y0, bw, bh = (int(comp[cv2.CC_STAT_LEFT]), int(comp[cv2.CC_STAT_TOP]),
                              int(comp[cv2.CC_STAT_WIDTH]), int(comp[cv2.CC_STAT_HEIGHT]))
            info["body"] = [round(x0 / w, 4), round(y0 / h, 4), round((x0 + bw) / w, 4), round((y0 + bh) / h, 4)]
            info["stand"] = info["body"][3]
            info["_box_px"] = [x0, y0, x0 + bw, y0 + bh]
        if largest / total < BODY_MIN:
            faults.append(f"the figure in field '{name}' is broken into pieces and is not one body.")
    return faults, info


SMALL = {}      # {film: {file}}: the fields that stayed as fine as they were cut, though the enlarger runs (the film's record says so)

def _enlarge(path, ep="", do=True):
    """A field made fine by storylarge where cut says it must be (only where it runs: offline nothing
    is enlarged by itself), as a kept skin is made finer; the enlarger keeps the field's own shape,
    never stretching it; a broken enlarger stops nothing."""
    if not do:
        return path
    why = None
    for _try in range(2):      # K37: once more before the field stays small
        try:
            from whatifs import storylarge as LG
            if not LG.on():
                return path
            out = path + ".big.png"; LG.larger(path, out); os.replace(out, path); return path
        except Exception as e: why = e
    SMALL.setdefault(str(ep), set()).add(os.path.basename(path))
    log(f"a painted field stays as fine as it was cut ({scrub(why)[:100]})", "WARN", ep); return path


def _breath(rgba, bgr, ground):
    """RULES 69: breath, steam and mist are painted as white one can see through, so the ground shines in them: a green cloud before a mouth. Where a thick patch is white mixed with the ground, it becomes white again, as clear as it was painted."""
    import cv2
    import numpy as np
    b, g, r = [bgr[..., i].astype(np.int16) for i in range(3)]
    own, other = (g, (np.minimum(r, b), np.maximum(r, b))) if ground == "green" else (np.minimum(r, b), (g, g))
    m = (own > 200) & (other[0] > 40) & (own - other[1] > 25) & ((np.abs(r - b) < 45) if ground == "green" else (np.abs(r - b) < 45))
    k = max(3, int(.008 * bgr.shape[0]) | 1); core = cv2.morphologyEx(np.uint8(m), cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    if not core.any(): return rgba
    m &= cv2.dilate(core, np.ones((2 * k + 1, 2 * k + 1), np.uint8)) > 0
    rgba[m, 3] = np.clip(other[0][m] / 245.0, 0, 1) * 255; rgba[m, :3] = (238, 243, 248)
    return rgba


def _keyed(raw, ground, kind, out, ep="", name=""):
    """The field with its ground out (cutout.matte: soft edge, no shine of the ground on the rim) as a
    PNG with alpha; a place (or a field on no ground, or a force's close field) is written whole with its alpha full."""
    from PIL import Image
    if ground in ("green", "magenta") and kind != "place" and not (kind == "force" and name == "close"):
        try:
            import cv2
            from whatifs import cutout as CUT
            im = cv2.imread(raw)
            if im is not None:
                bgra = CUT.matte(im, ground)
                rgba = bgra[:, :, [2, 1, 0, 3]].copy()
                try: rgba = _breath(rgba, im, ground)
                except Exception as e: log(f"the breath in a painted field stays as it was keyed ({scrub(e)[:100]})", "WARN", ep)
                import numpy as np
                Image.fromarray(np.clip(rgba, 0, 255).astype("uint8"), "RGBA").save(out, "PNG"); return out
        except Exception as e:
            log(f"a painted field could not be keyed by the matte ({scrub(e)[:100]}): the plain key is used", "WARN", ep)
        import numpy as np
        with Image.open(raw) as im:
            rgb = np.array(im.convert("RGB")).astype(np.float32)
        g = np.array([0, 255, 0] if ground == "green" else [255, 0, 255], np.float32)
        d = np.linalg.norm(rgb - g, axis=2); a = np.clip(d / 90.0, 0, 1)
        keyed = rgb.copy()
        if ground == "green":
            keyed[:, :, 1] = np.minimum(keyed[:, :, 1], np.maximum(keyed[:, :, 0], keyed[:, :, 2]) + 30 * (1 - a))
        else:
            keyed[:, :, 0] = np.minimum(keyed[:, :, 0], keyed[:, :, 1] + 30 * (1 - a)); keyed[:, :, 2] = np.minimum(keyed[:, :, 2], keyed[:, :, 1] + 30 * (1 - a))
        rgba = np.dstack([keyed, a * 255]).clip(0, 255).astype("uint8")
        Image.fromarray(rgba, "RGBA").save(out, "PNG"); return out
    with Image.open(raw) as im:
        im.convert("RGBA").save(out, "PNG")
    return out


def _defaults(layout):
    return {"grid": ["front", "three", "side", "back"], "row": ["front", "three", "side", "back"],
            "six": [f"field{i + 1}" for i in range(6)]}.get(layout, ["front", "three", "side", "back"])


def _own_fields(whole, boxes, kind, ground, six=False):
    """Wide deeds reach over their field's line. Where every field holds one body of its own on the flat ground, each field is cut round that body and the pieces that belong to it, and what is a neighbour's is painted over with the ground. None = nothing crosses, or two bodies touch: the plain cut (and its faults) stands."""
    if kind not in FIGURE_KINDS or ground not in ("green", "magenta"): return None
    import cv2
    import numpy as np
    rgb = np.array(whole); h, w = rgb.shape[:2]
    solid = (~_ground_mask(rgb, ground)).astype(np.uint8)
    solid = cv2.morphologyEx(solid, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, mid = cv2.connectedComponentsWithStats(solid, connectivity=8)
    if n < 2: return None
    size = st[:, cv2.CC_STAT_AREA]; big = [i for i in range(1, n) if size[i] >= 0.12 * max(size[1:])]
    at = lambda x, y: next((k for k, b in enumerate(boxes) if b[0] <= x < b[2] and b[1] <= y < b[3]), None)
    body = {}
    for i in sorted(big, key=lambda i: -size[i]):
        k = at(*mid[i])
        if k is not None: body.setdefault(k, i)
    if len(body) != len(boxes): return None
    rect = lambda i: (st[i, 0], st[i, 1], st[i, 0] + st[i, 2], st[i, 1] + st[i, 3])
    gap = lambda a, b: max(0, a[0] - b[2], b[0] - a[2]) + max(0, a[1] - b[3], b[1] - a[3])
    mine = {k: [i] for k, i in body.items()}; taken = set(body.values())
    for i in range(1, n):
        if i in taken or size[i] < 12: continue
        k = min(mine, key=lambda k: (gap(rect(i), rect(body[k])), abs(mid[i][0] - mid[body[k]][0]) + abs(mid[i][1] - mid[body[k]][1]))); mine[k].append(i)
    out = []; crosses = False; pad = max(6, round(0.012 * w)); flat = (0, 255, 0) if ground == "green" else (255, 0, 255)
    for k, b in enumerate(boxes):
        R = [rect(i) for i in mine[k]]; x0, y0, x1, y1 = min(q[0] for q in R), min(q[1] for q in R), max(q[2] for q in R), max(q[3] for q in R)
        over = x0 < b[0] + 2 or x1 > b[2] - 2 or (not six and (y0 < b[1] + 2 or y1 > b[3] - 2)); crosses = crosses or over
        B = (max(0, min(b[0], x0 - pad)), b[1] if six else max(0, min(b[1], y0 - pad)), min(w, max(b[2], x1 + pad)), b[3] if six else min(h, max(b[3], y1 + pad)))
        B = tuple(int(v) for v in B); other = np.isin(lab, [i for j in mine if j != k for i in mine[j]]).astype(np.uint8)
        crop = rgb[B[1]:B[3], B[0]:B[2]].copy(); crop[((cv2.dilate(other, np.ones((7, 7), np.uint8)) > 0) & ~np.isin(lab, mine[k]))[B[1]:B[3], B[0]:B[2]]] = flat
        out.append((B, crop))
    return out if crosses else None


def _straight_ends(rgb, ground, xs, ys):
    """Where a figure's spray, chain or cloth ends in a straight line because the painter stopped at a field line or the picture's border. xs and ys = those lines inside this crop. Returns [(axis, line as part of the crop, +1 the figure lies behind the line / -1 before it, [the rows or columns that end there])]."""
    import numpy as np
    body = ~_ground_mask(rgb, ground); out = []
    for axis, lines in (("x", xs), ("y", ys)):
        m = body if axis == "x" else body.T; n = m.shape[1]
        for at in sorted({max(0, min(n, int(v))) for v in lines}):
            for side in (1, -1):
                near = m[:, min(n - 1, at + 2)] if side > 0 else m[:, max(0, at - 3)]
                far = m[:, max(0, at - 3)] if side > 0 else m[:, min(n - 1, at + 2)]
                if (side > 0 and at >= n - 3) or (side < 0 and at <= 2): continue
                ends = near & (~far if 2 < at < n - 3 else True)
                if int(ends.sum()) >= max(8, int(0.012 * m.shape[0])): out.append((axis, at / n, side, ends))
    return out


def _crown(path, cols):
    """RULES 69: hair that runs out of the top of a close-up's field ends in a drawn curve with its ink line, not in a straight cut: in the upright film the head has air above it and the cut showed. cols = where the body touches the top."""
    import cv2
    import numpy as np
    from PIL import Image
    with Image.open(path) as im: a = np.array(im.convert("RGBA")).astype(np.float32)
    h, w = a.shape[:2]; on_top = cv2.resize(np.asarray(cols, np.float32)[None, :], (w, 1), interpolation=cv2.INTER_NEAREST)[0] > .5
    edge = np.flatnonzero(np.diff(np.concatenate([[0], on_top.astype(np.int8), [0]]))); line = max(2.0, .008 * h); yy = np.arange(h, dtype=np.float32)[:, None]; xx = np.arange(w, dtype=np.float32) + .5; d = np.zeros(w, np.float32)
    solid = a[..., 3] > 128; own = np.where(solid.any(0), solid.argmax(0), h).astype(np.float32)      # where the drawing itself begins, column by column
    for x0, x1 in zip(edge[::2], edge[1::2]):
        half = (x1 - x0) / 2
        if half < 2: continue
        reach = max(half, .22 * w); u = np.abs(xx - (x0 + x1) / 2) / reach; bow = 1 + np.minimum(.07 * h * u * u, .3 * h)      # over the crown a bow; beside it the bow goes on down until it meets the drawing's own edge: no post, no spike, no straight side
        rng = np.random.default_rng(7); x = x0 - w; locks = np.zeros(w, np.float32); joint = float(rng.uniform(.4, 1.0))
        while x < x1 + w:      # the edge of hair is made of a few broad soft locks, not of one smooth line (a cap)
            wide = float(rng.uniform(.07, .15)) * w; k = np.clip((xx - x) / wide, 0, 1); then = float(rng.uniform(.4, 1.0)); locks = np.where((xx >= x) & (xx < x + wide), (joint + (then - joint) * k) * .028 * h * (1 - np.sin(np.pi * k)), locks); x += wide; joint = then      # one height where two locks meet: two made a square step in the ink line
        whole = bow + locks; free = own >= whole; lo, hi = int(x0), int(np.ceil(x1))
        while lo > 0 and not free[lo - 1]: lo -= 1
        while hi < w and not free[hi]: hi += 1
        d[lo:hi] = np.maximum(d[lo:hi], whole[lo:hi])
    d = d[None, :]
    ink = np.clip((d + line - yy) / 1.5, 0, 1) * (a[..., 3] > 0) * (d > 0); a[..., :3] = a[..., :3] * (1 - ink[..., None]) + np.array([30, 20, 18], np.float32) * ink[..., None]
    a[..., 3] *= np.where(d > 0, np.clip((yy - d) / 1.5 + .5, 0, 1), 1)
    Image.fromarray(np.clip(a, 0, 255).astype("uint8"), "RGBA").save(path, "PNG")


def _soften(path, ends, wide=0.05):
    """The straight ends fade out over a twentieth of the field, so that no figure in the film ends as if cut with scissors."""
    if not ends: return
    import cv2
    import numpy as np
    from PIL import Image
    with Image.open(path) as im: a = np.array(im.convert("RGBA")).astype(np.float32)
    for axis, at, side, rows in ends:
        A = a[..., 3] if axis == "x" else a[..., 3].T; h, w = A.shape
        how = cv2.resize(rows.astype(np.float32)[:, None], (1, h), interpolation=cv2.INTER_LINEAR); how = np.clip(2.0 * cv2.GaussianBlur(how, (1, 0), sigmaX=0.1, sigmaY=max(1.0, 0.008 * h)), 0, 1).reshape(h, 1)
        x = np.arange(w, dtype=np.float32)[None, :]; ramp = np.clip(side * (x - at * w) / max(2.0, wide * w), 0, 1); ramp = ramp * ramp * (3 - 2 * ramp)
        near = np.where(side * (x - at * w) >= -3, 1.0, 0.0)
        A *= 1 - near * how * (1 - ramp)
    Image.fromarray(np.clip(a, 0, 255).astype("uint8"), "RGBA").save(path, "PNG")


def cut(pic, sheet=None, out_dir=None, fid="", last=False):
    """Cut a sheet picture by its layout into equal fields ("row" four side by side, each a quarter of
    the width and the full height; "grid" 2 by 2, the sheet's default; "six" 3 by 2): each field
    checked as a field always is, enlarged where it runs and written keyed as a PNG with alpha in
    out_dir under its field name. A figure sheet is enlarged as one sheet (storylarge on every field
    when its tallest figure is under FIG_MIN points high, so a kneeling figure keeps its smaller
    size: the scale comes from the sheet, never from one box) and no field is ever stretched. Each
    figure field records "body" and "stand"; a move sheet (kind "move" or layout "six") also carries
    one "ground_line" in every field and at the top: the median stand of its standing fields (those
    at least 80 percent as tall as its tallest figure). Returns {ok, faults, fields: [{name, file,
    ok, faults, shares, body, stand}], pic, sheet, kind, ground, layout, ground_line}; a field that
    fails is still written (its fault is named), and nothing here raises for a bad picture. last = the
    second and last order: a chain or spray that touches a border on under a third of its side then
    fades out there and is a note, for one torn end must not cost a film its whole figure."""
    sheet = sheet or {}
    kind = str(sheet.get("kind") or "figure"); ground = str(sheet.get("ground") or "green")
    layout = str(sheet.get("layout") or "grid").lower()
    if layout not in LAYOUTS:
        layout = "grid"
    cols, rows = LAYOUTS[layout]; expected = cols * rows
    sid = _sid(sheet) or "sheet"
    spec = sheet.get("fields") or []
    defaults = _defaults(layout)
    names = [(str(f.get("name") or "") if isinstance(f, dict) else str(f)) or (defaults[i] if i < len(defaults) else f"field{i + 1}")
             for i, f in enumerate(spec)]
    names += [defaults[i] if i < len(defaults) else f"field{i + 1}" for i in range(len(names), expected)]
    pic = str(pic)
    try:
        from PIL import Image
        with Image.open(pic) as im:
            im.load(); size = im.size; whole = im.convert("RGB")
    except Exception as e:
        log(f"a painted sheet could not be read ({scrub(e)[:100]})", "WARN", _ep(fid))
        return {"ok": False, "faults": ["the sheet picture could not be read."], "fields": [], "pic": pic, "sheet": sid,
                "kind": kind, "ground": ground, "layout": layout, "ground_line": None}
    folder = str(out_dir or os.path.dirname(os.path.abspath(pic))); os.makedirs(folder, exist_ok=True)
    w, h = size
    xs = [round(i * w / cols) for i in range(cols + 1)]; ys = [round(i * h / rows) for i in range(rows + 1)]
    boxes = [(xs[c], ys[r], xs[c + 1], ys[r + 1]) for r in range(rows) for c in range(cols)]
    ep = _ep(fid); faults_all = []
    import numpy as np
    staged, widths = [], []
    try: own = _own_fields(whole, boxes, kind, ground, six=(kind == "move" or layout == "six"))
    except Exception as e: own = None; log(f"a painted sheet is cut by its plain lines ({scrub(e)[:100]})", "WARN", ep)
    for i, box in enumerate(boxes):
        name = names[i]
        crop = whole.crop(box); rgb = np.array(crop)
        if own:
            box, rgb = own[i]; crop = Image.fromarray(rgb)
        wide = box[2] - box[0]
        if min(wide, box[3] - box[1]) > 4 * SHEET_INSET:      # RULES 8: the seam between two fields never goes into one of them
            d = SHEET_INSET; box = (box[0] + d, box[1] + d, box[2] - d, box[3] - d); rgb = rgb[d:-d, d:-d]; crop = Image.fromarray(np.ascontiguousarray(rgb))
        widths.append(wide); inside = rgb
        trim_faults = []
        if kind == "place" and on():      # a place field is trimmed of the green ground and separator at its rim before it is checked or kept (PAINTED_ON FALSE: cut exactly as before)
            rgb, trim_faults = _trim_place(rgb)
        if on() and (kind in ("place", "moment", "moments") or ground == "none"): rgb = _off_frame(rgb)
        if on() and (kind in ("place", "moment", "moments") or ground == "none"):
            from PIL import Image as _Im
            crop = _Im.fromarray(np.ascontiguousarray(rgb))
        faults, info = _checks(rgb, name, kind, ground)
        faults = trim_faults + faults
        off = LT.lies(inside, rgb)
        if off: info["_at"] = [box[0] + off[0], box[1] + off[1], rgb.shape[1], rgb.shape[0]]
        if kind in FIGURE_KINDS + ("things",) and ground in ("green", "magenta"):
            plain = boxes[i]
            try: info["_ends"] = _straight_ends(rgb, ground, [0, plain[0] - box[0], plain[2] - box[0], box[2] - box[0]], [0, plain[1] - box[1], plain[3] - box[1], box[3] - box[1]])
            except Exception as e: log(f"painted sheet {sid}, field {name}: its rim could not be measured ({type(e).__name__}), it is taken as it is", "WARN", ep)
            torn = 0.67 if last and kind != "things" else 0.0 if last else 0.5 if kind == "things" else 2.0      # a hand that reaches in from outside, a ship on its piece of sea: a thing may touch a border at once
            if faults and all("crosses its field edge" in f for f in faults) and float(info.get("edge_min") or 0) >= torn:
                log(f"painted sheet {sid}, field {name}: what touches the border fades out there and is taken", "INFO", ep); faults = []
        raw = os.path.join(folder, f".{_slug(sid)}_{_slug(name)}.raw.png"); crop.save(raw)
        staged.append((name, box, raw, faults, info)); faults_all += faults
    heights = []
    for _name, _box, _raw, _faults, info in staged:
        px = info.get("_box_px")
        heights.append(float(px[3] - px[1]) if px else 0.0)
    if kind in FIGURE_KINDS:
        do = [bool(heights) and max(heights) < FIG_MIN] * len(staged)
    else:
        do = [wide < WIDE_MIN and sheet.get("flow") != "tall" for wide in widths]      # the width as the painter gave it: the 8 pixels cut away make no field count as small
    is_move = kind == "move" or layout == "six"
    line = None
    if is_move:
        measured = [(float(info["_box_px"][3]) / float(box[3] - box[1]), heights[i])
                    for i, (_n, box, _r, _f, info) in enumerate(staged) if info.get("_box_px")]
        if measured:
            top = max(hh for _s, hh in measured)
            standing = sorted(s for s, hh in measured if top and hh >= 0.8 * top)
            if standing:
                mid = len(standing) // 2
                line = round(standing[mid] if len(standing) % 2 else (standing[mid - 1] + standing[mid]) / 2, 4)
    records = []
    for (name, _box, raw, faults, info), enlarge in zip(staged, do):
        final = os.path.join(folder, field_name(ep, sid, name))
        if sheet.get("flow") in ("wide", "tall"): BS.keep(raw, final)      # as it was painted, before anything writes over it
        _enlarge(raw, ep, do=enlarge)
        _keyed(raw, ground, kind, final, ep, name)
        if kind == "faces" and _faces_fill() and info.get("_ends"):
            tops = [e for e in info["_ends"] if e[0] == "y" and e[1] <= .02 and e[2] > 0]; info["_ends"] = [e for e in info["_ends"] if not any(e is t for t in tops)]
            try:
                for t in tops: _crown(final, t[3])
            except Exception as e: log(f"the hair of a close-up stays as it was cut ({scrub(e)[:100]})", "WARN", ep)
        try: kind == "force" or _soften(final, info.get("_ends"), 0.10 if kind == "things" else 0.05)
        except Exception as e: log(f"a straight end stays as it was cut ({scrub(e)[:100]})", "WARN", ep)
        try: os.remove(raw)
        except OSError: pass
        shown = {k: v for k, v in info.items() if not k.startswith("_")}
        rec = dict({"name": name, "file": final, "ok": not faults, "faults": faults}, **shown)
        rec.setdefault("body", None); rec.setdefault("stand", None)
        if "_at" in info: rec["at"] = info["_at"]      # where in the sheet this field lies (paintletters.clean_sheet)
        if is_move:
            rec["ground_line"] = line
        records.append(rec)
    out = {"ok": not faults_all and len(records) == expected, "faults": faults_all, "fields": records,
           "pic": pic, "sheet": sid, "kind": kind, "ground": ground, "layout": layout, "ground_line": line}
    if out["ok"]:
        _remember(folder, ep, sheet, records)
    return out


# ------------------------------------------------------------------ points

def _detect_ground(path):
    try:
        import numpy as np
        from PIL import Image
        with Image.open(path) as im:
            rgb = np.array(im.convert("RGB"))
        shares = {g: float(_ground_mask(rgb, g).mean()) for g in ("green", "magenta")}
        best = max(shares, key=shares.get); return best if shares[best] > 0.4 else "none"
    except Exception:
        return "none"


def _body(path, ground):
    """(body mask, width, height) of a field picture: its alpha where it was keyed, else all that is
    not its ground."""
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size; arr = np.array(im)
    if arr.ndim == 3 and arr.shape[2] == 4 and int(arr[:, :, 3].min()) < 250:
        return arr[:, :, 3] > 128, w, h
    rgb = arr[:, :, :3]
    if ground in ("green", "magenta"):
        return ~_ground_mask(rgb, ground), w, h
    return np.ones((h, w), bool), w, h


def _pt(v):
    if isinstance(v, (list, tuple)) and len(v) >= 2:
        x, y = v[0], v[1]
    elif isinstance(v, dict):
        x, y = v.get("x", v.get("X")), v.get("y", v.get("Y"))
    else:
        return None
    try:
        x, y = float(x), float(y)
    except (TypeError, ValueError):
        return None
    return [round(x, 4), round(y, 4)] if math.isfinite(x) and math.isfinite(y) and 0 <= x <= 1 and 0 <= y <= 1 else None


def _lid(v, *keys):
    if isinstance(v, dict):
        for k in keys:
            if v.get(k) is not None:
                return _pt(v[k])
    return None


def _eye(v):
    if not isinstance(v, dict):
        return None
    up = _lid(v, "upper", "upper_lid", "up", "top"); low = _lid(v, "lower", "lower_lid", "low", "bottom")
    return {"upper": up, "lower": low} if up and low else None


def _mouth(v):
    if isinstance(v, dict):
        def pick(*keys):
            for k in keys:
                if v.get(k) is not None:
                    try: return float(v[k])
                    except (TypeError, ValueError): return None
            return None
        vals = [pick("x0", "x_min", "left", "min_x"), pick("y0", "y_min", "top", "min_y"),
                pick("x1", "x_max", "right", "max_x"), pick("y1", "y_max", "bottom", "max_y")]
    elif isinstance(v, (list, tuple)) and len(v) == 4:
        try: vals = [float(x) for x in v]
        except (TypeError, ValueError): return None
    elif isinstance(v, (list, tuple)) and len(v) == 2 and all(_pt(p) for p in v):
        a, b = _pt(v[0]), _pt(v[1]); vals = [a[0], a[1], b[0], b[1]]
    else:
        return None
    if any(x is None or not math.isfinite(x) or not 0 <= x <= 1 for x in vals) or not (vals[0] < vals[2] and vals[1] < vals[3]):
        return None
    return {"x0": vals[0], "y0": vals[1], "x1": vals[2], "y1": vals[3]}


def _clean(ans, path, kind, ground):
    """The measured points that pass the checks, and only those: every kept point lies in the figure's
    body, the eyes lie above the mouth, the mouth above the chest, and the hair touches the head."""
    import cv2, numpy as np
    out = {}
    if not isinstance(ans, dict):
        return out
    try:
        body, w, h = _body(path, ground)
    except Exception:
        return out
    k = max(3, (round(min(w, h) * 0.01) | 1))
    dil = cv2.dilate(np.uint8(body), np.ones((k, k), np.uint8)) > 0
    def inside(p):
        if not p: return False
        x, y = min(w - 1, max(0, round(p[0] * (w - 1)))), min(h - 1, max(0, round(p[1] * (h - 1))))
        return bool(dil[y, x])
    mouth = _mouth(ans.get("mouth"))
    if mouth:
        centre = [(mouth["x0"] + mouth["x1"]) / 2, (mouth["y0"] + mouth["y1"]) / 2]
        corners = [[mouth["x0"], mouth["y0"]], [mouth["x1"], mouth["y0"]], [mouth["x0"], mouth["y1"]], [mouth["x1"], mouth["y1"]]]
        if inside(centre) and sum(inside(c) for c in corners) >= 3:
            # the hand-in's measured-mouth check (skins.mouth_fault): without it the face is still
            # used, but no mouth point leaves here, so it is never a speaking one
            try:
                from PIL import Image as _Im
                from whatifs import skins as SK
                with _Im.open(path) as im:
                    pic = im.convert("RGBA").copy()
                fault = SK.mouth_fault({"mouth": mouth}, pic)
            except Exception:
                fault = ""
            if fault:
                mouth = None
            else:
                out["mouth"] = mouth
        else:
            mouth = None
    else:
        mouth = None
    eyes_raw = ans.get("eyes") if isinstance(ans.get("eyes"), dict) else {}
    eyes = {}
    for side in ("left", "right"):
        e = _eye(eyes_raw.get(side))
        if e is None:      # flat keys the looker may have used instead
            e = _eye({"upper": ans.get(f"{side}_eye_upper") or ans.get(f"eye_{side}_upper"),
                      "lower": ans.get(f"{side}_eye_lower") or ans.get(f"eye_{side}_lower")})
        if e is None or not (inside(e["upper"]) and inside(e["lower"])):
            continue
        if mouth and not ((e["upper"][1] + e["lower"][1]) / 2 < mouth["y0"]):
            continue
        eyes[side] = e
    if eyes:
        out["eyes"] = eyes
    chest = _pt(ans.get("chest"))
    if chest and inside(chest) and (not mouth or chest[1] > mouth["y1"]):
        out["chest"] = chest
    hair = ans.get("hair")
    if isinstance(hair, (list, tuple)) and 3 <= len(hair) <= 14:
        pts = [_pt(p) for p in hair]
        if all(pts):
            ys, _xs = np.where(body)
            if len(ys):
                zone = float(ys.min()) + 0.4 * (float(ys.max()) - float(ys.min()) + 1)
                if any(inside(p) and p[1] * (h - 1) <= zone for p in pts):
                    out["hair"] = pts
    if kind in FIGURE_KINDS and isinstance(ans.get("same"), bool):
        out["same"] = ans["same"]
    for k in ("called", "call"):
        v = ans.get(k)
        if isinstance(v, str) and v.strip(): out["called"] = " ".join(v.split()); break
    return out


def _shown(path):
    """A cut figure as other eyes get it: its clear part plain light grey (under alpha 0 lie leftover colours, which a looking or painting model takes for a dirty backdrop). A picture without alpha is handed on as it is."""
    from PIL import Image
    try:
        with Image.open(path) as im:
            if "A" not in im.getbands(): return path
            im = im.convert("RGBA"); flat = Image.new("RGB", im.size, (226, 226, 226)); flat.paste(im, mask=im.getchannel("A"))
        out = os.path.splitext(str(path))[0] + ".shown.jpg"; flat.save(out, "JPEG", quality=94); return out
    except Exception:
        return path


def _images(paths):
    out = []
    for p in map(_shown, paths):
        with open(p, "rb") as f:
            raw = f.read()
        mime = "image/png" if str(p).lower().endswith(".png") else "image/jpeg"
        out.append((mime, base64.b64encode(raw).decode("ascii")))
    return out


def _ask(look, system, prompt, images, episode):
    if look is not None:
        for fn in (lambda: look(system, prompt, images, episode=episode), lambda: look(system, prompt, images),
                   lambda: look(prompt, images), lambda: look(images)):
            try:
                return fn()
            except TypeError:
                continue
        return None
    from whatifs import models as M
    try:
        from whatifs import sidebyside as SB
        with SB.apart(), M.cost_as(M.FLEX_COUNTED): return M.ask_vision(system, prompt, images, episode=episode or None)
    except Exception as e:
        log(f"the painted sheet points were not asked ({scrub(e)[:120]})", "WARN", str(episode or "")); return None


def _parsed(ans):
    """The look's answer as a table, else None; its form is put right by code (M15: a fenced reply, "true" written as a string)."""
    from whatifs import models as M, paintform as PF
    if isinstance(ans, str):
        try: ans = M.parse_json(ans)
        except ValueError: return None
    return PF.bools(ans) if isinstance(ans, dict) else None


def points(field, kind="figure", ground=None, look=None, episode=None):
    """Measure one field's points in ONE ask of the reading model (models.ask_vision, the door the
    looks use): eyes (each upper and lower lid middle), mouth (box), chest (point), hair (polygon of
    at most 14), all parts of 1. What fails the checks is left out, never guessed. Returns only the
    points that passed (and "same" where the answer gave it for a figure or faces)."""
    if isinstance(field, dict):
        path = str(field.get("file") or field.get("path") or ""); kind = str(field.get("kind") or kind)
        if ground is None: ground = field.get("ground")
    else:
        path = str(field)
    if ground is None:
        ground = _detect_ground(path)
    prompt = ("PAINTED SHEET POINTS. This picture is one field of a painted sheet. All coordinates are parts of 1: "
              "x from the left edge, y from the top edge, each from 0 to 1. Answer with JSON only in exactly this shape: "
              '{"eyes": {"left": {"upper": [x, y], "lower": [x, y]}, "right": {"upper": [x, y], "lower": [x, y]}}, '
              '"mouth": {"x0": 0, "y0": 0, "x1": 0, "y1": 0}, "chest": [x, y], "hair": [[x, y], ...]}. '
              "Each eye's upper is the middle of its upper lid and its lower the middle of its lower lid; the mouth is a box; "
              "the hair is a polygon of at most 14 points around the hair.")
    if kind in FIGURE_KINDS:
        prompt += ' Also answer "same": true or false - is it the same being in every field of its sheet?'
    try:
        images = _images([path])
    except OSError as e:
        log(f"a painted field could not be read for its points ({scrub(e)[:100]})", "WARN", str(episode or "")); return {}
    return _clean(_parsed(_ask(look, POINTS_SYSTEM, prompt, images, episode)), path, kind, ground)


def _called_is_name(name, called):
    """Does the look's "called" answer still name the being? It counts when a word of the name
    with 3 or more letters is in the answer."""
    if not isinstance(name, str) or not name.strip() or not isinstance(called, str): return False
    c = " ".join(called.lower().split())
    for w in str(name).split():
        if len(w) >= 3 and w.lower() in c: return True
    return False


def _says_its_kind(name):
    """Does the name say what the being is (a storm, a dragon)? A being known only by its own name can never be called by it from its picture alone."""
    from whatifs import paintplan as PP
    return bool(PP._NONORDINARY.search(str(name or "")))


def _points_sheet(field_files, sheet, look, episode):
    """ONE ask with the sheet's field pictures: the points of each field, "same" (the same
    being in every field) and "called" (the look's answer without the name, what it would call
    the being). Returns ([cleaned points, one a field], same or None, called or None)."""
    kind, ground = str(sheet.get("kind") or "figure"), str(sheet.get("ground") or "green")
    n = len(field_files)
    prompt = (f"PAINTED SHEET POINTS. The {n} pictures are the fields of one painted sheet, in order. "
              "All coordinates are parts of 1 within their own picture: x from the left edge, y from the top edge. "
              'Answer with JSON only: {"fields": [{"eyes": {"left": {"upper": [x, y], "lower": [x, y]}, "right": '
              '{"upper": [x, y], "lower": [x, y]}}, "mouth": {"x0": 0, "y0": 0, "x1": 0, "y1": 0}, "chest": [x, y], '
              f'"hair": [[x, y], ...]}}, ...], "same": true or false}}. "same" is true only if it is the same being in all {n} pictures. '
              "Each eye's upper is the middle of its upper lid and its lower the middle of its lower lid; the mouth is a box; "
              "the hair is a polygon of at most 14 points around the hair.")
    try:
        if S("CAUSE_SEEN_ON", bool):
            prompt += ' Also answer "called": without its name, what would you call this being?'
    except Exception:
        pass
    always = [str(x).strip() for x in sheet.get("expects") or [] if str(x).strip()] if on() and kind in ("figure", "faces") and isinstance(sheet.get("expects"), (list, tuple)) else []
    if always:      # RULES 60: each picture is held against what this being always has, in the same look
        prompt += (" This being always has: " + "; ".join(f"{i + 1}) {x}" for i, x in enumerate(always)) + '. Also answer "lacks": one list for each picture, in order, with the numbers of those that are plainly WRONG in it '
                   "(hair on a bald head, another coat, a beard that is gone); what the pose, the turn or the edge only hides is not wrong; an empty list where all is right.")
    grown = isinstance(sheet.get("grown"), list)
    from whatifs import tellkind as TK
    if TK.one(): prompt += " " + TK.one(be=True) + ' Also answer "kids": true or false: would somebody of 25 think this figure is made for children (a stubby body, big baby eyes, cute)?' + (TK.wanted(sheet, False) if kind in ("figure", "faces") else "")
    if grown:
        prompt += TK.eye(sheet["grown"], each=False)
    prompt += LT.ASK + LT.RED_ASK
    try:
        images = _images(field_files)
    except OSError:
        return [{} for _ in field_files], None, None
    ans = _parsed(_ask(look, POINTS_SYSTEM, prompt, images, episode))
    if not isinstance(ans, dict):
        return [{} for _ in field_files], None, None
    same = ans.get("same") if isinstance(ans.get("same"), bool) else None
    if grown: sheet["_child"] = ans.get("child")
    sheet["_kids"] = ans.get("kids") is True and bool(TK.one()); sheet["_plain"] = ans.get("wanted") is False and bool(TK.people(sheet))
    called = None
    for k in ("called", "call"):
        v = ans.get(k)
        if isinstance(v, str) and v.strip(): called = " ".join(v.split()); break
    raw = ans.get("fields") or ans.get("points") or []; wrong = ans.get("lacks") if always and isinstance(ans.get("lacks"), list) else []
    sheet["_lacks"] = [[always[k - 1] for k in w if isinstance(k, int) and not isinstance(k, bool) and 1 <= k <= len(always)] if isinstance(w, list) else [] for w in wrong[:len(field_files)]] if len(wrong) == len(field_files) else []
    cleaned = []
    for i, path in enumerate(field_files):
        one = raw[i] if isinstance(raw, list) and i < len(raw) else {}
        cleaned.append(_clean(one, path, kind, ground))
    sheet["_filled"] = LT.clean(field_files, ans.get("letters"), [_face_box(raw[i]) if isinstance(raw, list) and i < len(raw) else () for i in range(n)], _sid(sheet), episode or "", red=ans.get("red"))
    return cleaned, same, called


def _face_box(one):
    """Where the face of a measured figure lies, from the eyes and mouth the look named (checked or not): [(x0, y0, x1, y1)] with room round them, or []."""
    one = one if isinstance(one, dict) else {}
    eyes = one.get("eyes") if isinstance(one.get("eyes"), dict) else {}
    pts = [_pt(q) for e in eyes.values() if isinstance(e, dict) for q in e.values()]
    m = _mouth(one.get("mouth"))
    pts = [q for q in pts if q] + ([[m["x0"], m["y0"]], [m["x1"], m["y1"]]] if m else [])
    if not pts: return []
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]; rx, ry = max(.03, .5 * (max(xs) - min(xs))), max(.03, .5 * (max(ys) - min(ys)))
    return [(min(xs) - rx, min(ys) - ry, max(xs) + rx, max(ys) + ry)]


# ------------------------------------------------------------------ the sheet, whole

def _marks(sheet):
    """How each being of a moment looks and what each picture is meant to show, as the sheet's own order says it (RULES 66)."""
    looks = sheet.get("looks") if isinstance(sheet.get("looks"), dict) else {}
    who = [f"{k}: {str(v).strip()[:420]}" for k, v in looks.items() if str(v).strip()][:(6 if sheet.get("layout") in LARGE else 4) if sheet.get("flow") else 3]
    what = [f"{i + 1}) {str(f.get('deed') or f.get('text') or f.get('name') or '').strip()[:300 if f.get('deed') else 170]}" + (f" {f['worn']}" if f.get("worn") else "") for i, f in enumerate(x for x in sheet.get("fields") or [] if isinstance(x, dict))]
    return who, what


def _beside(sheet, folder):
    """The pictures a scene's fields are held against, and what is said of them: the sheets of its people, as the painter had them, and for an upright sheet the wide film's own paintings of the same scenes."""
    if sheet.get("flow") not in ("wide", "tall"): return [], ""
    cast = [str(x[1] if isinstance(x, (list, tuple)) else x) for x in sheet.get("refs") or ()]; pics, said = [], []
    try:
        cast = [x for x in cast if os.path.isfile(x)]; pics = _images([_small(x, folder, SHEET_REF_PX) for x in cast])
        if pics: said.append(f"The first {len(pics)} picture(s) are no fields: they are the film's own SHEETS OF ITS PEOPLE. Hold every person beside them: another head, hair, beard, build or other clothes than there is SOMEBODY ELSE, also where the words would fit both"
                             " (only what a field's own words say has changed may differ).")
        if known := "; ".join(STILL[x] for x in cast if STILL.get(x)): said.append(f"KNOWN TO BE WRONG in these sheets themselves: {known}. There THE WORDS count and not the sheet: a field that copies that fault is wrong, one that has it right is not somebody else.")
        wide = [x if x and os.path.isfile(x) else None for x in sheet.get("beside") or ()]
        if any(wide): pics.append(BS.four(wide)); said.append(f"{'The next' if said else 'The first'} picture shows the WIDE film's paintings of the same scenes, top left, top right, bottom left, bottom right as the fields are counted (grey: none): the upright one is staged anew, its people, their clothes, the place and its light are the same; where they are not, it is wrong.")
    except Exception as e: log(f"painted sheet {_sid(sheet)}: its people's sheets were not laid beside it ({scrub(e)[:100]})", "WARN"); return [], ""
    return pics, (" ".join(said) + " " if said else "")


STILL = {}      # {a people's sheet on this machine: what is still wrong in it}, filled where the sheet is taken along as a picture (flowplan.refs)
PEOPLE_ASK = ("PEOPLE'S SHEETS A AND B. The first picture is sheet A, the second is sheet B: two paintings of the same people of one film, in four equal fields, painted from the same words. Every face of the film is painted after the one that is kept. "
              "THE WORDS: {}. Which one is kept: where everybody is as the words say, with whole faces and hands, real grown-up proportions, a jaw, a nose and small, natural eyes drawn the same way for everybody, a grown-up one likes to look at, and where nobody is made for children? "
              'Say also in wrong what is still plainly wrong in each, in a few words, or "" where nothing is. Answer with JSON only: {{"better": "A" or "B", "wrong": {{"A": "", "B": ""}}}}')


def _better_people(sheet, first, second, folder, look, episode):
    """Both paintings of a people's sheet side by side, once, without saying which came first: (the first is the better one: True or False, None = no answer; what is still wrong in the first; in the second)."""
    swap = int(hashlib.sha256(str(sheet.get("order_key") or _sid(sheet)).encode()).hexdigest(), 16) % 2; pair = [second, first] if swap else [first, second]
    try: ans = _parsed(_ask(look, POINTS_SYSTEM, PEOPLE_ASK.format(" | ".join(f"{k}: {v}" for k, v in (sheet.get("looks") or {}).items())), _images([_small(x, folder, SHEET_REF_PX) for x in pair]), episode))
    except Exception as e: log(f"painted sheet {_sid(sheet)}: its two paintings were not compared ({type(e).__name__}: {scrub(e)[:80]})", "WARN", episode or ""); return None, "", ""
    ans = ans if isinstance(ans, dict) else {}; said = ans.get("wrong") if isinstance(ans.get("wrong"), dict) else {}; side = str(ans.get("better") or "").strip().upper()
    wrong = [" ".join(str(said.get(k) or "").encode("ascii", "ignore").decode().split())[:160] for k in ("BA" if swap else "AB")]
    return ((side == "A") != bool(swap) if side in ("A", "B") else None), wrong[0], wrong[1]


def _judge_places(places, ep, sid, look, pays):
    """One look at places cut out beside their source. places = [(picture's name, final file, source file, spot)]; each has its own number in the question and in the answer. A no lays that source back; no answer = UNJUDGED.
    Returns the numbers of the places the answer speaks of; None = no answer."""
    from whatifs import storyrun as STR
    names = ", ".join(dict.fromkeys(p[0] for p in places)); k = len(places)
    try:
        a = _parsed(_ask(look, "You compare places of one painting. Answer with JSON only.", BS.ASK.format(k=k).strip(), [BS.picture(BS.piece(x, src, q, n + 1)) for n, (_name, x, src, q) in enumerate(places)], ep)) if pays is None or _pays(ep, float(STR.look_inr()), pays) else None
        no = BS.said_no(a, k)
        if no is None: log(f"painted sheet {sid}: {names}: its {k} changed place(s) are UNJUDGED", "WARN", ep)
        for n in sorted(no or ()):
            name, x, src, q = places[n - 1]; BS.back(x, src, q); log(f"painted sheet {sid}: {name}: what we had cleaned there was worse than the painting: the painting is back", "WARN", ep)
        return None if no is None else BS.said_no({"changed": [dict(x, same=False) for x in a["changed"] if isinstance(x, dict) and isinstance(x.get("same"), bool)]}, k)      # every place it spoke of, read as a no: the places heard
    except Exception as e: log(f"painted sheet {sid}: {names}: its {k} changed place(s) are UNJUDGED ({scrub(e)[:80]})", "WARN", ep)


def _changed(sheet, files, ep, sid, look=None, pays=None):
    """Each painting beside its source, once everything has written on it: the places that differ much are noted on its field for the early look, and only then is the source kept. An upright painting, which no early look sees, is judged here: the whole page in one look (cell CHANGED_ONE_LOOK_ON), else a look a picture."""
    named = {str(f.get("name")): f for f in sheet.get("fields") or [] if isinstance(f, dict)}
    one = bool(S("CHANGED_ONE_LOOK_ON", bool)); places, sources = [], []
    for x in files:
        f, src = named.get(str(x.get("name"))), BS.source_name(x["file"])
        if f is not None: f.pop("changed", None)
        if f is None or not os.path.isfile(src): continue
        at = BS.spots(x["file"], src, [q for q in (f.get("face"), f.get("face2")) if isinstance(q, (list, tuple)) and len(q) >= 2])
        if at and sheet.get("flow") == "tall":
            mine = [(x["name"], x["file"], src, q) for q in at]
            if one: places += mine; sources.append(src); continue
            _judge_places(mine, ep, sid, look, pays)
        elif at:
            from whatifs import skins as SK
            f["changed"] = at
            try: SK._keep(os.path.basename(src), src)
            except Exception: pass
            continue
        try: os.remove(src)
        except OSError: pass
    for a in range(0, len(places), BS.MOST):      # never more places a look than the early look is shown at once
        part = places[a:a + BS.MOST]; heard = _judge_places(part, ep, sid, look, pays)
        for name in dict.fromkeys(x[0] for x in part):      # a picture the answer says nothing of: its own look, as the old way asked it
            if heard and not any(n + 1 in heard for n, x in enumerate(part) if x[0] == name): _judge_places([x for x in part if x[0] == name], ep, sid, look, pays)
    for src in sources:
        try: os.remove(src)
        except OSError: pass


FACE_FAULT = "every grown person has real proportions, a jaw, a nose and small, natural eyes, all drawn the same way"


BROKEN = re.compile(r"\b(?:broken|deform\w*|malform\w*|melt\w*|mangled|severed|fused|(?:extra|third|sixth|missing|no) (?:\w+ )?(?:hand|arm|leg|foot|finger|thumb|head|face|eye)s?|(?:six|seven|eight) fingers|two heads)\b", re.I)


def _missing_who(text, beings):
    """Does a look say that one of the beings is not there at all? (What one of them only lacks, or does not do, is a deed that is not seen.)"""
    who = "|".join(re.escape(b) for b in beings)
    return bool(who and re.search(rf"\b(?:no|without|missing|lacks|lacking) (?:the )?(?:{who})\b(?!'s?\b| \w+ing\b)|\b(?:{who}) (?:is |are )?(?:missing|absent|not (?:there|present|visible|painted|shown|seen))\b(?= *(?:$|[.,;:]|(?:in|from|at all)\b))", str(text or ""), re.I))


def _wrong_by_words(fault, missing, beings, n):
    """2 Jan 2027: a look that refuses a page while its list of wrong pictures names none: the pictures its words call broken or without their being. Words that name no picture count for none."""
    out = {i for i, x in enumerate(missing[:n]) if isinstance(x, str) and _missing_who(x, beings)}
    for part in re.split(r"[;.]", str(fault or "")):
        if not (BROKEN.search(part) or _missing_who(part, beings)): continue
        for run in re.findall(r"\b(?:fields?|pictures?|panels?) (\d+(?:(?: *(?:,|-|&|and|to) *)+\d+)*)", part, re.I):
            out |= {int(x) - 1 for x in re.findall(r"\d+", run)}; out |= {i - 1 for a, b in re.findall(r"(\d+) *(?:-|to) *(\d+)", run) for i in range(int(a), int(b) + 1)}
    return {i for i in out if 0 <= i < n}


def _check_moment(field_files, sheet, look, episode):
    """ONE vision ask on a bought moment sheet's cut fields: asks that the named beings are in their fields, with whole faces and five fingers (not nobody in it). Returns (ok, fault); ok None = the look could not say."""
    beings = [str(b).strip() for b in (sheet.get("beings") or []) if isinstance(b, str) and str(b).strip()][:8 if sheet.get("flow") else 3]
    who = ", ".join(beings) if beings else "the named beings"
    n = len(field_files); marks, meant = _marks(sheet) if on() else ([], [])
    from whatifs import tellkind as TK
    grown = TK.eye(sheet["grown"]) if isinstance(sheet.get("grown"), list) else ""; cast = sheet.get("flow") == "cast"
    kids = (" " + TK.one(be=True) + ' Also answer "kids": one true or false for each picture, in order: would somebody of 25 think this is made for children (a stubby body, big baby eyes, cute, candy colours)?') if TK.one() else ""
    drawn = (' Also answer "drawn": one true or false for each picture, in order: true when every grown person there has real adult proportions, a jaw, a nose and small, natural eyes with dark irises, all drawn by the same hand'      # K30 L5, in the same paid look
             + (" (the two who love may keep their lids)" if isinstance(sheet.get("grown"), list) else "") + "; true where no person's face shows.") if sheet.get("flow") else ""
    deed = (' Also answer "deed": one true or false for each picture, in order: is what it is meant to show really done in it, seen at one look, whole and unmistakable (whoever hangs has nothing under the feet and is seen '
            'to be held)? Only the deed counts here, never a colour or a small thing. And "missing": for each picture "", or in a few plain words what of it is not seen. And "eyeless": for each picture "", or in a few words who of its people turns the chest to us while the head shows no clear eye '
            '(whoever the picture is meant to show from behind or with a hidden or faceless head is right so). And "cannot": for each picture "", or in a few words what stands in it that cannot be there and nobody meant: '
            'windows, a wall or a pattern painted over a person, a visible joint where two walls or two pictures meet, half a thing that ends in nothing (an impossible thing it is meant to show is right so).') if meant and sheet.get("flow") in ("wide", "tall") else ""      # part N, in the same paid look
    from whatifs import scenerules as SR
    odd = SR.on() and sheet.get("flow") in ("wide", "tall"); deed += SR.LOOK if odd else ""
    held, beside = _beside(sheet, os.path.dirname(os.path.abspath(str(field_files[0]))) if field_files else ".") if on() else ([], "")
    prompt = (f"MOMENT SHEET CHECK. " + (f"{beside}THE FIELDS are the last {n} pictures; every list in your answer has one entry for each of these {n} and none for the pictures before them. " if beside else "") + f"The {n} {'fields' if beside else 'pictures'} are the fields of one painted moment sheet, in order. "
              f"The beings ARE painted in the place (do not ask that nobody is in it). "
              f"Check each field: are the named beings ({who}) present in their fields, with whole faces, and hands whole at a glance: four or five fingers are both right, six or a hand that melts is wrong? "
              "Say also for each picture where the middle of the face is that matters most in it, the one a viewer must see (no face in it: the thing it is about), and, only if a second one plays a part there, where that one is, "
              "each as [x, y] in parts of 1 from the left and the top. "
              "Say in eyes, for each picture, EVERY face in it that has eyes, of giants, gods, monsters and animals too, the largest first, eight at most: each as [x, y, r], its middle and half its height, in parts of 1. "
              "Say in shape, for each picture, what in it a viewer could at a glance take by accident for a naked body part or an indecent act (a hand, a limb, a fold, a shadow or a thing that stands so), in a few plain words, else \"\". "
              + (("How they look: " + " | ".join(marks) + ". ") if marks else "") + (("What each picture is meant to show (a being it does not speak of need not be in it): " + " ".join(meant) + ". ") if meant else "") +
              "Say in wrong, one true or false for each picture, whether that picture cannot be used: whoever it is about is missing, a face or a hand in it is plainly broken, or a viewer would take a being in it for somebody else (a small difference of hair or cloth is not that). "
              'Answer with JSON only: {"ok": true or false, "fault": "short plain reason when false, else empty", "faces": [[[x, y]] or [[x, y], [x, y]], one entry for each picture], "eyes": [[[x, y, r]], one entry for each picture], "shape": ["" or a few words, one for each picture], "wrong": [true or false, one for each picture]}.' + kids + drawn + deed + (TK.wanted(sheet) if cast else "") + grown + LT.ASK + LT.RED_ASK)
    try:
        images = held + _images(field_files)
    except OSError:
        return None, "a moment field could not be read for its check."
    ans = _parsed(_ask(look, POINTS_SYSTEM, prompt, images, episode))
    if not isinstance(ans, dict) or not isinstance(ans.get("ok"), bool):
        return None, "the look gave no answer on the moment sheet check."
    for f in sheet.get("fields") or []:
        if isinstance(f, dict): f.pop("nose", None)      # of an earlier painting
    spots = ans.get("faces") if isinstance(ans.get("faces"), list) else []      # RULES 58: the upright picture is cut round this face, never round the densest detail
    for f, at in zip([x for x in sheet.get("fields") or [] if isinstance(x, dict)], spots):
        both = [_pt(q) for q in at[:2]] if isinstance(at, list) and at and isinstance(at[0], (list, dict)) else [_pt(at)]
        if both[0]: f["face"] = both[0]
        if both[0] and len(both) > 1 and both[1]: f["face2"] = both[1]
    for f, at in zip([x for x in sheet.get("fields") or [] if isinstance(x, dict)], ans.get("eyes") if isinstance(ans.get("eyes"), list) else []):      # 1 Jan 2027: every face, so that a loud word lies on none
        got = [[*_pt(q), round(min(.6, max(.02, float(q[2]))), 3) if len(q) > 2 and isinstance(q[2], (int, float)) else .13] for q in (at if isinstance(at, list) else []) if isinstance(q, list) and _pt(q)]
        if got: f["eyes"] = got[:12]
    shape = ans.get("shape") if isinstance(ans.get("shape"), list) and len(ans["shape"]) == n else []
    if shaped := [(i, " ".join(str(x).encode("ascii", "ignore").decode().split())[:120]) for i, x in enumerate(shape) if isinstance(x, str) and x.strip(" .-").lower() not in ("", "none", "no", "nothing", "empty")]: sheet["_shape"] = shaped      # 1 Jan 2027: what nobody meant and everybody would see
    sheet["_filled"] = LT.clean(field_files, ans.get("letters"), [[q for q in ([_pt(v) for v in at[:2]] if isinstance(at, list) and at and isinstance(at[0], (list, dict)) else [_pt(at)]) if q] for at in spots], _sid(sheet), episode or "", red=ans.get("red"))
    bad = ans.get("wrong") if on() and isinstance(ans.get("wrong"), list) and len(ans["wrong"]) == n else []
    if not ans["ok"] and (LT.only_letters(ans.get("fault"), beings) or LT.only_red(ans.get("fault"))): ans["ok"], ans["fault"], bad = True, "", []      # writing alone, or a red spot on skin alone, never costs a picture (filled or made pale, free)
    if kids and isinstance(ans.get("kids"), list) and len(ans["kids"]) == n and any(x is True for x in ans["kids"]):      # his eye: such a picture goes like a wrong one, never in silence
        bad = [x is True or (bool(bad) and bad[i] is True) for i, x in enumerate(ans["kids"])]; ans["ok"] = False; ans["fault"] = "; ".join(x for x in (str(ans.get("fault") or "").strip(), TK.KIDS_FAULT) if x)
    if cast and isinstance(ans.get("wanted"), list) and any(x is False for x in ans["wanted"]) and TK.people(sheet): sheet["_plain"] = True
    if deed and isinstance(ans.get("deed"), list) and len(ans["deed"]) == n:
        why = ans.get("missing") if isinstance(ans.get("missing"), list) else []
        sheet["_deed"] = [(i, " ".join(str(why[i] if i < len(why) else "").encode("ascii", "ignore").decode().split())[:160] or "the deed is not seen") for i, x in enumerate(ans["deed"]) if x is False]
    if odd and (false := [(i, k) for i, k in SR.misread(ans.get("misread"), n) if k != "faces"]):      # 1 Jan 2027 (K83: two faces that nearly touch are no second painting): what a viewer sees in a second and nobody painted: such a picture is painted once more like one without its deed; a child's face at a grown-up's never stays
        had = dict(sheet.get("_deed") or []); had.update({i: "; ".join(x for x in (had.get(i), SR.MISREAD[k]) if x) for i, k in false}); sheet["_deed"] = sorted(had.items()); near = {i for i, k in false if k == "child"}
        if near: bad = [i in near or (bool(bad) and bad[i] is True) for i in range(n)]; ans["ok"] = False; ans["fault"] = "; ".join(x for x in (str(ans.get("fault") or "").strip(), SR.MISREAD["child"]) if x)
    blind = ans.get("eyeless") if deed and isinstance(ans.get("eyeless"), list) and len(ans["eyeless"]) == n else []      # 1 Jan 2027: a body turned to us under a head without an eye is an empty ball on a phone: mended as a deed that is not seen, within the same share of repaints, then a note
    if got := [(i, " ".join(str(x).encode("ascii", "ignore").decode().split())[:60]) for i, x in enumerate(blind) if isinstance(x, str) and x.strip(" .-").lower() not in ("", "none", "no", "no one", "nobody", "nothing", "empty")]:
        had = dict(sheet.get("_deed") or []); had.update({i: "; ".join(x for x in (had.get(i), f"{w}: the face is seen from the side, brow and eye both clear") if x) for i, w in got}); sheet["_deed"] = sorted(had.items())
    from whatifs import paintpage as PG
    stray = ans.get("cannot") if deed and isinstance(ans.get("cannot"), list) and len(ans["cannot"]) == n else []      # 2 Jan 2027: what cannot be there goes the way of a missing prop: to the mending page, never a whole page again; where there is none, a note
    if got := [(i, " ".join(str(x).encode("ascii", "ignore").decode().split())[:80]) for i, x in enumerate(stray) if isinstance(x, str) and x.strip(" .-").lower() not in ("", "none", "no", "nothing", "empty")]:
        if PG.mends(sheet) or sheet.get("mends"): had = dict(sheet.get("_deed") or []); had.update({i: "; ".join(x for x in (had.get(i), f"{w}: this cannot be there, every wall, person and thing is whole and one") if x) for i, w in got}); sheet["_deed"] = sorted(had.items())
        else: log(f"painted sheet {_sid(sheet)}: what cannot be there, a note: " + "; ".join(f"{i + 1} ({w})" for i, w in got)[:200], "WARN", episode or "")
    if not ans["ok"] and deed and bad and all(x is False for x in bad):      # 2 Jan 2027: what its words call broken or gone counts, though its list names none (what is only missing keeps the page, below)
        hit = _wrong_by_words(ans.get("fault"), ans["missing"] if isinstance(ans.get("missing"), list) else [], beings, n)
        if hit: bad = [i in hit for i in range(n)]
    if drawn and isinstance(ans.get("drawn"), list) and any(x is False for x in ans["drawn"]):
        if cast: log(f"painted sheet {_sid(sheet)}: {FACE_FAULT}: not so on the people's sheet, a note", "WARN", episode or "")      # K83: a nose sends nobody away
        else:
            log(f"painted sheet {_sid(sheet)}: a head that is too large or round, or big or dotted eyes, a note", "WARN", episode or "")
            for f, x in zip([x for x in sheet.get("fields") or [] if isinstance(x, dict)], ans["drawn"] if len(ans["drawn"]) == n else ()):      # the early look paints it once more
                if x is False: f["nose"] = True
    if grown:      # a lover who could be a child is never used: that picture goes, or the whole sheet; an eye that did not say it has not looked
        young = ans.get("child")
        if not (isinstance(young, list) and len(young) == n and all(isinstance(x, bool) for x in young)): return None, TK.NOT_LOOKED
        if any(young):
            if sheet.get("flow") == "cast" or sum(not (y or (bad and b is True)) for y, b in zip(young, bad or young)) < 2: return False, TK.CHILD_FAULT
            sheet["_wrong"] = [i for i, y in enumerate(young) if y or (bad and bad[i] is True)]; return True, TK.CHILD_FAULT
    if bad and any(x is True for x in bad) and sum(x is not True for x in bad) >= 2 and sheet.get("flow") != "cast":      # RULES 66: the wrong pictures go, the right ones stay: no second sheet is bought for one being drawn wrong
        sheet["_wrong"] = [i for i, x in enumerate(bad) if x is True]; return True, str(ans.get("fault") or "").strip()
    if ans["ok"]:
        return True, ""
    if PG.mends(sheet) and isinstance(ans.get("wrong"), list) and len(ans["wrong"]) == n and not any(x is True for x in bad):      # 2 Jan 2027: every picture of it can be used: what it lacks goes to the mending page, the whole page is not bought again for it
        if not sheet.get("_deed"): log(f"painted sheet {_sid(sheet)}: {str(ans.get('fault') or '')[:160]}: no picture of it is wrong, it is kept, a note", "WARN", episode or "")
        return True, ""
    why = str(ans.get("fault") or "").strip() or f"the named beings ({who}) were missing, or a face or hand was broken."
    return False, why


# ------------------------------------------------------------------ K33 e: one second painting a sheet, a third of a film's sheets for the deed

def _tally(paper, tally=None):
    """Where a film keeps which sheet has had its second painting: (its record, how the record is saved); (None, None) = nowhere."""
    if tally: return tally
    if not (isinstance(paper, dict) and paper.get("id")): return None, None
    from whatifs import comicfilm as CF
    return paper, lambda: CF._keep(paper)


def deed_share(rec, sheets, great):
    """At most one in three of a film's scene sheets, rounded down (one or two sheets: none), is painted again for its deed alone; great = the sheets still to be looked at that hold a great scene: their
    part of the share is kept for them."""
    had = {k.split("|")[0] for k in rec.get("painted_twice") or ()}
    rec["deed_most"], rec["deed_first"] = len(sheets) // 3, [x for x in great if x not in had]


def _deed_room(rec, sid):
    """Asked once, at a sheet's first look: may it be painted again for its deed alone? A great sheet's kept part is free from then on."""
    if rec is None or "deed_most" not in rec: return True
    first = list(rec.get("deed_first") or ()); used = sum(1 for x in (rec.get("painted_twice") or {}).values() if x == "deed")
    great = sid in first
    if great: rec["deed_first"] = [x for x in first if x != sid]
    return used + (0 if great else len(first)) < rec["deed_most"]


def _first_look(folder, ep, sid, key, keep=None):
    """Part N: what the look said of a first painting that was sound but for a deed, kept beside it, on a fresh machine too."""
    from whatifs import skins as SK
    name = kept_name(ep, f"{sid}_first_look", key)[:-4] + ".json"; path = os.path.join(folder, name)
    try:
        if keep:
            with open(path, "w", encoding="utf-8", newline="\n") as f: json.dump(keep, f)
            SK._keep(name, path); return keep
        if not (os.path.exists(path) or SK._fetch(name, path)): return None
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception: return keep


def _first(folder, ep, sid, key, keep=None):
    """The first painting of a sheet that is ordered again: laid aside (keep = its file) and found again, on a fresh machine too."""
    from whatifs import skins as SK
    name = kept_name(ep, f"{sid}_first", key); path = os.path.join(folder, name)
    try:
        if keep: shutil.copy(keep, path); SK._keep(name, path); return path
        return path if os.path.exists(path) or SK._fetch(name, path) or _old_paid(ep, f"{sid}_first", key, path) else None
    except Exception: return path if os.path.exists(path) else None


AGAIN_SAY = " In the last painting this was wrong and must not happen again:"


def _again(sheet, fault):
    """The second order: the first order and, said as a fault and not as a wish, what was wrong (a bare "the chain touches the border" was painted once more, 28 Dec 2026)."""
    return f"{str(sheet.get('text') or '').strip()}{AGAIN_SAY} {fault}"


REFUSED = set()      # "film|sheet" whose order the picture maker refused in this job: ordered once more in other words
REFUSED_SAY = "An order like this was refused: paint it gently, nothing hurts."
GENTLY = tuple((re.compile(rf"\b(?:{a})\b", re.I), b) for a, b in (      # words a picture maker refuses, said gently and no longer than need be
    ("guns?|pistols?|rifles?", "rod"), ("blood(?:y|ied)?", "red"), ("bleed(?:s|ing)?", "ache"), ("weapons?", "tool"), ("swords?|blades?|knife|knives", "staff"), ("bombs?", "box"),
    ("dead", "still"), ("death", "loss"), ("corpses?", "figure"), ("die[sd]?", "fall"), ("dying", "fading"), ("kill(?:s|ed|ing)?", "stop"), ("murder(?:s|ed|ing)?", "harm"), ("wounds?|wounded", "hurt"),
    ("strikes", "touches"), ("striking", "touching"), ("strike|struck", "touch"), ("stab(?:s|bed|bing)?", "poke"), ("shoot(?:s|ing)?", "aim"), ("attack(?:s|ed|ing)?", "rush"), ("explo(?:de[sd]?|sions?|ding)", "burst")))
PICTURE_LINE = re.compile(r"(?m)^The (?:first|second|third|fourth) attached picture (?!shows only how).*\n?")      # flowplan.order names the cast's pictures in a line each; the style picture's stays

def reworded(sheet):
    """The sheet with the words a maker refuses said another way (GENTLY and storypics.CLIP_SAYS)."""
    from whatifs import storypics as PICS
    def soft(t):
        for rx, to in (*PICS.CLIP_SAYS, *GENTLY): t = rx.sub(to, t)
        return t
    return dict(sheet, text=soft(str(sheet.get("text") or "")), **({"fields": [dict(x, text=soft(str(x["text"]))) if isinstance(x, dict) and x.get("text") else x for x in sheet["fields"]]} if isinstance(sheet.get("fields"), list) else {}))


def second_order(sheet):
    """The second order of a sheet its maker refused: a new dict (the caller's sheet is never written on), in other words and without any
    reference or style picture ("bare"), for the refusal can come from one of them (storypics.unlike)."""
    out = {k: v for k, v in reworded(sheet).items() if k not in ("ref", "reference", "refs")}
    return dict(out, order_key=order_key(sheet), bare=True, text=f"{PICTURE_LINE.sub('', str(out.get('text') or '')).strip()} {REFUSED_SAY}")


def refused_now(fid, sheet):
    """Did the maker refuse the order of this sheet that was just sent? Read once."""
    key = f"{fid}|{_sid(sheet)}"
    if key not in REFUSED: return False
    REFUSED.discard(key); return True


def sheet_ready(fid, sheet, wd=None, buy=None, pays=None, look=None, vision=None, refs=(), paper=None, skip_pays=False, before_full=None, defer_retry=None, second=False, kept=None, tally=None):
    """Buy a sheet (its first sheet of a being first: every later sheet of it is ordered with one cut
    field of the first as its reference picture, see buy_sheet), cut and check it by its layout, and
    (for a figure, faces, back or move sheet) measure its points and ask whether it is the same being
    in every field. A sheet that fails the cut checks or "same" is ordered ONCE more with one
    sentence added that names the fault; then it is given up. Returns {ready, fault, sheet_file,
    fields, points, same, used, inr, layout, ground_line}: ready False means the caller goes the
    stage way. Never raises, never stops a film. A ready record's "used" names are the field files
    kept in the store: put them in script["skins"]["used"] and skins.lay (comicstage, on the drawing
    machines) lays them in <stage>/painted, as a painted place travels."""
    look = look if look is not None else vision
    from whatifs import acting as AC, sellers as SL
    if isinstance(sheet, dict) and sheet.get("flow") == "act": return AC.sheet_ready(fid, sheet, wd, buy, pays, paper, skip_pays, before_full, defer_retry, second, kept, tally)
    ep, sid = _ep(fid), _sid(sheet)
    kind = str(sheet.get("kind") or "") if isinstance(sheet, dict) else ""
    ground = str(sheet.get("ground") or "") if isinstance(sheet, dict) else ""
    layout = str(sheet.get("layout") or "grid").lower() if isinstance(sheet, dict) else "grid"
    fields = sheet.get("fields") if isinstance(sheet, dict) else None
    expected = LAYOUTS.get(layout, (0, 0))[0] * LAYOUTS.get(layout, (0, 0))[1]
    if kind not in SHEET_KINDS or ground not in ("green", "magenta", "none") or layout not in LAYOUTS or not isinstance(fields, list) or len(fields) != expected or not sid:
        fault = "the painted sheet order itself is not whole, so nothing was bought."
        return {"ready": False, "fault": fault, "sheet_file": None, "fields": [], "points": None, "same": None, "used": [], "inr": 0.0,
                "layout": layout if layout in LAYOUTS else "grid", "ground_line": None}
    folder = _wd(fid, wd); fault, spent, last = "", 0.0, {}
    all_fields, all_beside = list(sheet["fields"]), list(sheet.get("beside") or ())      # the order as it was: a sheet is cut by the places of all its fields
    use_batch = buy is None and S("PICTURE_HALF_PRICE_ON", bool)
    other = False     # the maker refused the first order: the second is said in other words
    key = order_key(sheet, refs); in_store = {"order": key, "kept": kept_name(ep, sid, key)}
    rec, save = _tally(paper, tally); why = "fault"; mend = []      # mend: the pictures of a scene page that go to the film's mending page (paintpage)
    from whatifs import paintpage as PG
    again = rec is not None and f"{sid}|{key}" in (rec.get("painted_twice") or {})      # K33 e: an earlier job painted it again: what is kept now is judged as that second painting

    def whole_order():
        """K96 2: the sheet as it was ordered, before a cut field was left out: another painting of it is ordered and cut with all its fields."""
        if len(sheet["fields"]) == len(all_fields): return
        sheet["fields"] = list(all_fields)
        if all_beside: sheet["beside"] = list(all_beside)

    def first_stays():
        """Part N: the second painting was not bought, not usable or misses more: the first, sound but for a deed, is taken and the film goes on."""
        held = _first_look(folder, ep, sid, key) if _is_moment(sheet) else None; one = _first(folder, ep, sid, key) if held else None
        if not one: return None
        path = os.path.join(folder, sheet_name(ep, sid)); shutil.copy(one, path); _keep_order_beside(path, key)
        named = {str(f.get("name")) for f in held["fields"]}
        back = cut(path, dict(sheet, fields=all_fields), os.path.join(folder, "fields"), fid=ep, last=True)      # K96 2: by the places of all its fields
        back["fields"] = [f for f in back["fields"] if str(f.get("name")) in named]
        if len(back["fields"]) != len(named) or any(f["faults"] for f in back["fields"]): return None
        sheet["fields"][:] = [dict(f) for f in held["fields"]]      # as the look left them: its faces, none left out yet
        cut_off = [str(f.get("name")) for f in all_fields if str(f.get("name")) not in named]
        for f in back["fields"]:
            try: LT.fill(f["file"], held["filled"].get(os.path.basename(f["file"])))
            except Exception as e: log(f"painted sheet {sid}: its letters stay ({scrub(e)[:80]})", "WARN", ep)
        gone = {str(back["fields"][i].get("name")) for i in held["gone"] if i < len(back["fields"])}
        back["fields"] = [f for f in back["fields"] if str(f.get("name")) not in gone]; sheet["fields"][:] = [f for f in sheet["fields"] if str(f.get("name")) not in gone]
        log(f"painted sheet {sid}: the first painting is the better of the two and stays", "WARN", ep)
        from whatifs import skins as SK
        used = [os.path.basename(f["file"]) for f in back["fields"]]; _changed(sheet, back["fields"], ep, sid, look, pays)
        for f in back["fields"]:
            try: SK._keep(os.path.basename(f["file"]), f["file"])
            except Exception: pass
        _remember(folder, ep, sheet, back["fields"]); keep_clean(path, back["fields"], held["filled"]); _keep_order(kept_name(ep, sid, key), path, key)
        return {**in_store, "ready": True, "fault": "", "sheet_file": path, "fields": back["fields"], "points": None, "same": None, "used": used, "inr": round(spent, 2), "layout": layout, "ground_line": back.get("ground_line"), **({"cut": cut_off} if cut_off else {})}

    def keep_clean(path, back, filled):
        """The sheet's own picture without its letters too, kept under its name (the newest of a name is the one fetched)."""
        if not LT.clean_sheet(path, back, filled, sid, ep): return
        _keep_order(kept_name(ep, sid, key), path, key)

    def people_kept(path, fault, filled):
        """The second picture of the people is faulty too: both lie side by side once and the better one stays, with what is still wrong in it noted for the eye that checks the scenes. -> the letters filled in the one that is kept.
        No first one, no room, no answer = the second, as it came. Where two love, the first is never brought back: it may be the one in which somebody was taken for a child."""
        from whatifs import storyrun as STR
        held = None if isinstance(sheet.get("grown"), list) else _first_look(folder, ep, f"{sid}_people", key); one = _first(folder, ep, sid, key) if held else None; first, was, now = None, "", ""
        if one and _pays(fid, float(STR.look_inr()), pays): first, was, now = _better_people(dict(sheet, order_key=key), one, path, folder, look, ep)
        if first:
            fields_ = [dict(f) for f in held["fields"]]; named = {str(f.get("name")) for f in fields_}; back = cut(one, dict(sheet, fields=all_fields), os.path.join(folder, "fields_first"), fid=ep, last=True)
            if any(f["faults"] for f in back["fields"] if str(f.get("name")) in named): first = False
            else:
                shutil.copy(one, path); _keep_order(kept_name(ep, sid, key), path, key); last.clear(); last.update(cut(path, dict(sheet, fields=all_fields), os.path.join(folder, "fields"), fid=ep, last=True)); filled = held.get("filled") or {}
                last.update(fields=[f for f in last["fields"] if str(f.get("name")) in named], faults=[], cut=[str(f.get("name")) for f in all_fields if str(f.get("name")) not in named]); sheet["fields"][:] = fields_
                for f in last["fields"]:
                    try: LT.fill(f["file"], filled.get(os.path.basename(f["file"])))
                    except Exception as e: log(f"painted sheet {sid}: its letters stay ({scrub(e)[:80]})", "WARN", ep)
        still = (was or held["fault"]) if first else now or fault
        for f in sheet["fields"]: f.pop("still", None)
        if still and sheet["fields"]: sheet["fields"][0]["still"] = still
        log(f"painted sheet {sid}: both pictures of the people have a fault: the {'first' if first else 'second'} is taken{'' if first is not None else ', nobody compared them'}, a note: {still[:160]}", "WARN", ep); return filled

    for attempt in range(2):
        filled = {}
        if use_batch and attempt == 0:
            from whatifs import sellers as _SL
            if _SL.pic_known(f"{ep}|sheet|{sid}|1"):
                other = _SL.pic_declined(f"{ep}|sheet|{sid}|0")      # read (or bought) in the words it was ordered in
                continue
        if (second or again) and attempt == 0:
            continue
        trial = dict(sheet)
        if other:
            trial = second_order(sheet)
        elif fault:
            trial["text"] = _again(sheet, fault)
        trial["order_key"] = key
        try:
            read = second or again and not (use_batch and SL.pic_known(f"{ep}|sheet|{sid}|1"))      # it lies here or in the store; a second half-price order that is out is read from the painter
            path = buy_sheet(fid, trial, folder, buy=buy, pays=pays, force=attempt > 0 and not read, refs=() if other else refs,
                             paper=paper, skip_pays=skip_pays and attempt == 0, before_full=before_full, kept=kept, tally=tally, again_for=why)      # the caller asked for the first order only
        except SL.Unsettled as e:
            return first_stays() or {"ready": False, "fault": f"the painted sheet {sid} was paid, but its file is gone: {scrub(e)[:120]}",
                    "sheet_file": None, "fields": last.get("fields") or [], "points": last.get("points"), "same": last.get("same"),
                    "used": [], "inr": round(spent, 2), "layout": layout, "ground_line": last.get("ground_line")}
        if not path and refused_now(fid, sheet):
            if attempt == 0:
                other, fault = True, REFUSED_SAY
                if defer_retry is not None:
                    defer_retry.append((sheet, dict(second_order(sheet), order_key=key), 1, fault)); return None
                continue
        if not path:
            return first_stays() or {"ready": False, "fault": f"the painted sheet {sid} was not bought: the seller or the money stop said no.",
                    "sheet_file": None, "fields": last.get("fields") or [], "points": last.get("points"), "same": last.get("same"),
                    "used": [], "inr": round(spent, 2), "layout": layout, "ground_line": last.get("ground_line")}
        if use_batch:
            from whatifs import sellers as _SL
            spent += (_SL.booked_inr() if _SL.booked_inr() is not None else sheet_inr(sheet))
        else:
            spent += sheet_inr(sheet)
        last = cut(path, sheet, os.path.join(folder, "fields"), fid=ep, last=attempt > 0)
        if last["faults"] and attempt > 0 and (held := first_stays()): return held
        if last["faults"] and attempt > 0:      # the second painting is not always the better one: the first is looked at once more by the second order's rule
            one = _first(folder, ep, sid, key)
            again = cut(one, sheet, os.path.join(folder, "fields_first"), fid=ep, last=True) if one else None      # looked at aside: a first painting that fails again leaves the second's cut fields alone
            if again and not again["faults"]:
                shutil.copy(one, path); last = cut(path, sheet, os.path.join(folder, "fields"), fid=ep, last=True); log(f"painted sheet {sid}: the first painting is taken, the second was worse", "INFO", ep)
        one_cut = attempt == 0 and sum(not f.get("ok") for f in last["fields"]) == 1      # K96 2: one cut field in the first painting never buys a whole second sheet either
        if last["faults"] and (attempt > 0 or one_cut or PG.mends(sheet) or sheet.get("mends")) and kind not in ("force", "move") and layout != "six":      # RULES 68: after the second painting the fields that can be cut are used: one bad field never costs the whole paid sheet
            good = [f for f in last["fields"] if f.get("ok")]
            if len(good) >= 2:
                gone = {str(f.get("name")) for f in last["fields"] if not f.get("ok")}
                if PG.mends(sheet): mend += [{"name": str(f.get("name")), "why": str((f.get("faults") or ["it could not be cut out"])[0])[:200], "lost": True, "cut": True} for f in last["fields"] if not f.get("ok")]
                elif attempt == 0 and not sheet.get("mends"):
                    from whatifs import firsttry as FT
                    FT.sheet(ep, sid, [last["faults"][0]], names=sheet.get("beings") or ())      # the painter's book still hears of it
                log(f"painted sheet {sid}: {len(gone)} of its pictures cannot be cut and are left out ({str(last['faults'][0])[:160]})", "WARN", ep)
                last["fields"], last["faults"], last["cut"] = good, [], sorted(gone)
                kept_i = [i for i, f in enumerate(sheet["fields"]) if not (isinstance(f, dict) and str(f.get("name")) in gone)]
                if len(sheet.get("beside") or ()) == len(sheet["fields"]): sheet["beside"] = [sheet["beside"][i] for i in kept_i]      # the wide paintings laid beside it keep their fields' places
                sheet["fields"] = [sheet["fields"][i] for i in kept_i]
        if last["faults"]:
            fault = last["faults"][0]
            if attempt == 0 and not sheet.get("mends"):      # the one mending page of a film is painted once
                from whatifs import firsttry as FT
                FT.sheet(ep, sid, [fault], names=sheet.get("beings") or ())
                _first(folder, ep, sid, key, path)
                if use_batch:
                    try:
                        if os.path.exists(path): os.remove(path)
                    except OSError:
                        pass
                if defer_retry is not None:
                    retry_trial = dict(sheet, order_key=key)
                    retry_trial["text"] = _again(sheet, fault)
                    defer_retry.append((sheet, retry_trial, 1, fault))
                    return None
                continue
            break
        points_list, same = None, None
        if kind in FIGURE_KINDS:
            if pays is not None:
                from whatifs import storyrun as STR
                if not _pays(fid, float(STR.look_inr()), pays):
                    fault = f"the painted sheet {sid} could not be measured: the money stop said no."
                    last.update(points=None, same=None)
                    break
            points_list, same, called = _points_sheet([f["file"] for f in last["fields"]], sheet, look, ep); filled = sheet.pop("_filled", None) or {}
            if same is None and (pays is None or _pays(fid, float(STR.look_inr()), pays)):      # Job 125: no answer is asked once more before the painting is kept unlooked
                points_list, same, called = _points_sheet([f["file"] for f in last["fields"]], sheet, look, ep); filled = sheet.pop("_filled", None) or filled
            fault = None
            if same is False:
                fault = f"the {expected} fields do not show the same being."
            elif same is not True:      # K83: no answer is no fault of the painting: no second one is bought for it
                sheet["unlooked"] = True; same = True
                log(f"painted sheet {sid}: the look gave no answer on whether the {expected} fields show the same being: kept, a note", "WARN", ep)
            elif called is not None and kind == "figure" and sheet.get("expects") and _says_its_kind(sheet.get("of")) and not _called_is_name(str(sheet.get("of") or ""), called):
                log(f"painted sheet {sid}: the look calls it '{called}', not '{sheet.get('of')}': kept, a note", "WARN", ep)      # K83: a name is no reason to paint again
            lacks = sheet.pop("_lacks", None) or []; bad = [i for i, x in enumerate(lacks) if x]
            if not fault and bad and len(lacks) == len(last["fields"]):      # RULES 60: a picture in which the being is not itself is not used; the sheet falls only when fewer than two are right
                what = "; ".join(f"{last['fields'][i].get('name')}: not {', '.join(lacks[i])}" for i in bad)
                if len(lacks) - len(bad) >= 2:
                    keep = [i for i in range(len(lacks)) if i not in bad]; gone = {str(last["fields"][i].get("name")) for i in bad}
                    last["fields"] = [last["fields"][i] for i in keep]; points_list = [points_list[i] for i in keep]
                    if isinstance(sheet.get("fields"), list): sheet["fields"] = [f for f in sheet["fields"] if not (isinstance(f, dict) and str(f.get("name")) in gone)]
                    log(f"painted sheet {sid}: {len(bad)} of its pictures are left out, the being is not itself there ({what[:160]})", "WARN", ep)
                elif attempt == 0: fault = f"in most of the {expected} fields this being is not itself ({what[:200]})."
                else: log(f"painted sheet {sid}: the being is not itself in most of its pictures ({what[:160]}): the second painting is kept, a note", "WARN", ep)
            if not fault:
                from whatifs import firsttry as FT
                FT.sheet(ep, sid, [])      # K83: good: it counts among the sheets painted
            from whatifs import tellkind as TK
            for mark, what in (("_kids", TK.KIDS_FAULT), ("_plain", TK.PLAIN_FAULT)):      # his eye: once more with the fault named, then a note
                if not sheet.pop(mark, False): continue
                if attempt == 0 and mark == "_kids": fault = fault or what + "."
                else: log(f"painted sheet {sid}: {what}: the painting is kept, a note", "WARN", ep)      # K83: a plain face is a note
            if isinstance(sheet.get("grown"), list) and (young := sheet.pop("_child", None)) is not False:      # love is between grown-ups: no second try, no note and no first painting lets a child through
                from whatifs import tellkind as TK
                if young is not True:
                    last.update(points=None, same=None); fault = TK.NOT_LOOKED; break
                fault = TK.CHILD_FAULT + "."
            if fault:
                last.update(points=points_list, same=same)
                from whatifs import firsttry as FT
                FT.sheet(ep, sid, [fault], "second" if attempt == 0 else "fallback", names=[sheet.get("of") or ""])
                if attempt == 0:
                    whole_order()
                    if use_batch:
                        try:
                            if os.path.exists(path): os.remove(path)
                        except OSError:
                            pass
                    if defer_retry is not None:
                        retry_trial = dict(sheet, order_key=key)
                        retry_trial["text"] = _again(sheet, fault)
                        defer_retry.append((sheet, retry_trial, 1, fault))
                        return None
                    continue
                break
        elif _is_moment(sheet):
            ok_m, fault_m = None, "the money stop said no to its look"
            from whatifs import storyrun as STR
            if pays is None or _pays(fid, STR.page_look_inr(sheet), pays):
                ok_m, fault_m = _check_moment([f["file"] for f in last["fields"]], sheet, look, ep); filled = sheet.pop("_filled", None) or {}
                if ok_m is None and (pays is None or _pays(fid, STR.page_look_inr(sheet), pays)):      # Job 125, here too: no answer is asked once more before the page is kept unlooked
                    ok_m, fault_m = _check_moment([f["file"] for f in last["fields"]], sheet, look, ep); filled = sheet.pop("_filled", None) or filled
            gone_i = sheet.pop("_wrong", None) or []
            if sheet.pop("_plain", False):
                from whatifs import tellkind as TK
                if ok_m: log(f"painted sheet {sid}: {TK.PLAIN_FAULT}: the painting is kept, a note", "WARN", ep)      # K83: a plain face is a note
            missed = sheet.pop("_deed", None) or []; odd = sheet.pop("_shape", None) or []
            if ok_m is not None:      # K83: what the look refused of this page goes to the painter's book, whatever mends it
                from whatifs import firsttry as FT
                FT.sheet(ep, sid, ([str(fault_m)] if fault_m and (not ok_m or gone_i) else []) + [f"does not show its deed: {w}" for _i, w in missed] + (["something indecent could be seen in it"] if odd else []), "second" if attempt == 0 else "fallback", names=sheet.get("beings") or ())
            if ok_m and odd and (PG.mends(sheet) or sheet.get("mends")):      # what somebody could take for something indecent: that picture goes and is painted once more on the mending page, its scene begins from the nearest one meanwhile; never so many that no scene is left (the mending page's own always goes: the first one stands)
                out = sorted({*gone_i, *(i for i, _w in odd)}); gone_i = out if sheet.get("mends") or len(last["fields"]) - len(out) >= 2 else gone_i; say = dict(missed)
                for i, _w in odd: say[i] = "; ".join(x for x in ("its outline can be misread: paint hands, limbs, folds and what is held plainly and apart, so that each reads at once as what it is", say.get(i)) if x)      # goes into the order of the whole mending page: said so that its painter paints it; what was seen stands in the log
                log(f"painted sheet {sid}: {len(odd)} of its pictures could be taken for something indecent: " + "; ".join(f"{i + 1} ({w})" for i, w in odd)[:200] + ("" if sheet.get("mends") or gone_i == out else "; too many to take them all out: they stand until the mending page is painted"), "WARN", ep)
                missed, odd = sorted(say.items()), []
            if ok_m and PG.mends(sheet):      # one wrong picture never has its whole page painted again: it is named, and painted once more with the film's others
                named_ = [str(f.get("name")) for f in last["fields"]]; say = dict(missed); mend += [{"name": named_[i], "why": "; ".join(x for x in (say.get(i, ""), fault_m if i in gone_i or i not in say else "") if x)[:260], "lost": i in gone_i} for i in sorted({*say, *gone_i}) if i < len(named_)]; missed = []
            elif ok_m and sheet.get("mends"):      # on the mending page: where the first picture can be used, only a better one takes its place
                gone_i = sorted({*gone_i, *(i for i, _w in missed if i < len(sheet["fields"]) and sheet["fields"][i].get("stands"))}); missed = []
            bad_n = len({i for i, _w in missed} | set(gone_i))
            if odd:      # a page that is painted again whole (upright, or without a mending page)
                told = "; ".join(f"picture {i + 1} could be taken by accident for something indecent ({w}): paint that part so that nobody can" for i, w in odd)
                out = sorted(set(gone_i) | {i for i, _w in odd}) if sheet.get("flow") != "cast" and len(last["fields"]) - len(set(gone_i) | {i for i, _w in odd}) >= 2 else gone_i      # still so: that picture goes, its scene begins from the nearest one; never so many that no scene is left
                if ok_m and attempt == 0:
                    _first_look(folder, ep, sid, key, {"fields": [dict(f) for f in sheet["fields"]], "gone": out, "bad": max(bad_n, len(out), 1), "filled": filled}); ok_m, fault_m, gone_i = False, told, []      # sound but for this: a second painting that is worse never costs the film the first
                elif ok_m:
                    if out != gone_i: gone_i, fault_m, bad_n = out, told, max(bad_n, len(out))
                    log(f"painted sheet {sid}: {told[:200]}: the second painting is kept, a note", "WARN", ep)
            from whatifs import flowplan as FP
            places = FP._spots(sheet); said = "; ".join(f"field {i + 1} ({places[i % len(places)]}) does not show its deed: {w}" for i, w in missed)      # a page of the scenes that is painted again whole: its fields by their place
            room = _deed_room(rec, sid) if attempt == 0 and ok_m is not None and sheet.get("flow") in ("wide", "tall") else True      # K33 e: a film's share of repaints for a deed
            if missed and attempt == 0 and (room or not ok_m) and not sheet.get("mends"):      # part N: a deed that is not seen counts like a wrong person; the second order names it
                if ok_m: why = "deed"; _first_look(folder, ep, sid, key, {"fields": [dict(f) for f in sheet["fields"]], "gone": gone_i, "bad": bad_n, "filled": filled})
                ok_m, fault_m, gone_i = False, said if ok_m else f"{fault_m}; {said}", []
            elif attempt > 0 and (held := _first_look(folder, ep, sid, key)) and (ok_m is None or not ok_m or bad_n > held["bad"]) and (first := first_stays()):      # nobody could look at the second: the checked first stays
                return first
            elif missed: log(f"painted sheet {sid}: {said[:200]}: the better painting is kept, the film goes on", "WARN", ep)
            if ok_m and gone_i:
                gone = {str(last["fields"][i].get("name")) for i in gone_i if i < len(last["fields"])}
                last["fields"] = [f for i, f in enumerate(last["fields"]) if i not in gone_i]
                if isinstance(sheet.get("fields"), list): sheet["fields"] = [f for f in sheet["fields"] if not (isinstance(f, dict) and str(f.get("name")) in gone)]
                log(f"painted sheet {sid}: {len(gone_i)} of its moments are left out ({', '.join(sorted(gone))}: {fault_m[:160]})", "WARN", ep)
            if ok_m is None and isinstance(sheet.get("grown"), list):
                from whatifs import tellkind as TK
                fault = TK.NOT_LOOKED; last.update(points=None, same=False); break
            if ok_m is None:
                sheet["unlooked"] = True
                log(f"painted sheet {sid}: its beings were NOT CHECKED ({fault_m}): the bought sheet is kept", "WARN", ep)
            elif not ok_m:
                fault = fault_m
                last.update(points=None, same=False)
                if attempt == 0 and not sheet.get("mends"):
                    _first(folder, ep, sid, key, path)
                    if sheet.get("flow") == "cast": _first_look(folder, ep, f"{sid}_people", key, {"fields": [dict(f) for f in sheet["fields"]], "filled": filled, "fault": str(fault)[:160]})
                    whole_order()
                    if use_batch:
                        try:
                            if os.path.exists(path): os.remove(path)
                        except OSError:
                            pass
                    if defer_retry is not None and not missed:      # a deed's second painting is asked here: if none comes, the first stays
                        retry_trial = dict(sheet, order_key=key)
                        retry_trial["text"] = _again(sheet, fault)
                        defer_retry.append((sheet, retry_trial, 1, fault))
                        return None
                    continue
                if sheet.get("flow") != "cast" or isinstance(sheet.get("grown"), list) and "taken for a child" in fault: break
                filled = people_kept(path, str(fault)[:160], filled)      # every other sheet needs it: it never costs the film its look
        from whatifs import skins as SK
        used = []
        if _is_moment(sheet): _changed(sheet, last["fields"], ep, sid, look, pays)
        for f in last["fields"]:
            name = os.path.basename(f["file"]); used.append(name)
            try:
                SK._keep(name, f["file"])
            except Exception:
                pass
        _remember(folder, ep, sheet, last["fields"]); keep_clean(path, last["fields"], filled)
        return {**in_store, "ready": True, "fault": "", "sheet_file": path, "fields": last["fields"], "points": points_list,
                "same": same, "used": used, "inr": round(spent, 2), "layout": layout, "ground_line": last.get("ground_line"), **({"unlooked": True} if sheet.pop("unlooked", None) else {}), **({"mend": mend} if mend else {}), **({"cut": last["cut"]} if last.get("cut") else {})}
    return {"ready": False, "fault": fault, "sheet_file": last.get("pic"), "fields": last.get("fields") or [],
            "points": last.get("points"), "same": last.get("same"), "used": [], "inr": round(spent, 2),
            "layout": layout, "ground_line": last.get("ground_line")}
