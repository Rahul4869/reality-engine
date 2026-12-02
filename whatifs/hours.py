"""Hours engine: more watch hours without new videos (localised titles and descriptions, and related helpers). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, re
from whatifs.core import S, log, store, iso, FAKE, scrub

LANG_NAMES = {"es": "Spanish", "pt": "Portuguese (Brazil)", "hi": "Hindi", "de": "German", "fr": "French", "id": "Indonesian", "ja": "Japanese", "ar": "Arabic", "it": "Italian"}

def _langs(): return [x.strip() for x in str(S("LOCALIZE_LANGS") or "").split(",") if x.strip() in LANG_NAMES]

def _read(v): return v is not None and str(v).strip() != ""

def held_out(sid):
    """v12 F314: True when this Short stays in English so the gain of translation is measured against it. The Short's id decides (one in SHORT_LOCALIZE_HOLDOUT, by
    its sha256) - no person and no clock. The lane ends itself once LANGUAGE_WATCH_MIN held-out Shorts have been READ (tab LanguageWatch), and never holds out more than
    twice that many (tab Localizations, ok HOLDOUT). A tab that cannot be read holds nothing back."""
    n = S("SHORT_LOCALIZE_HOLDOUT", int)
    if n <= 0: return False
    cap = S("LANGUAGE_WATCH_MIN", int)
    try:
        if sum(1 for r in store().rows("LanguageWatch") if str(r.get("arm") or "").strip().lower() == "held out" and _read(r.get("minutes"))) >= cap: return False
        if sum(1 for r in store().rows("Localizations") if str(r.get("ok") or "").strip().upper() == "HOLDOUT") >= 2 * cap: return False
    except Exception as e: log(f"hours: the held-out lane could not read its tabs ({scrub(e)[:100]}): nothing is held back", "WARN"); return False
    return int(hashlib.sha256(str(sid).encode()).hexdigest(), 16) % n == 0

def short_langs(sid=None):
    """v12 F302: the languages a Short's title and description go out in - the first SHORT_LOCALIZE_MAX of LOCALIZE_LANGS (Hindi first, F314), none when SHORT_LOCALIZE_ON is FALSE.
    v12 F314: none for a held-out Short (`sid` given): no caller can translate it by another door."""
    if not S("SHORT_LOCALIZE_ON", bool): return []
    if sid and held_out(sid): return []
    return _langs()[:max(0, S("SHORT_LOCALIZE_MAX", int))]

SCRIPTS = {"hi": (0x0900, 0x097F), "ar": (0x0600, 0x06FF), "ja": (0x3040, 0x30FF)}      # v12 F302: the letters a title in that language is written in (the Unicode block)
_LINK = r"https?://\S+|www\.\S+"

def _numbers(t): return sorted(re.sub(r"[.,\s]", "", x) for x in re.findall(r"\d+(?:[.,]\d+)*", str(t or "")))        # 400,000 and 400.000 are the same number
def _links(t): return {u.rstrip(".,;:!?)]}>\"'\u3002\u3001\uff01\uff1f\uff09\u300d") for u in re.findall(_LINK, str(t or ""))}

def sound(lang, src, out):
    """v12 F302: the reasons a translation may NOT be sent ([] = it may). Code decides, never the model's word. `src` = {title, description} as sent to the
    model (his line already out, the description cut at 4000); `out` = {title, description} as the model answered for `lang` (his line not yet back)."""
    why = []; title = str(out.get("title") or "").strip(); d_out = str(out.get("description") or ""); d_src = str(src.get("description") or "")
    if not title: why.append("no title")
    if _numbers(src.get("title")) != _numbers(title): why.append("the title's numbers changed")
    if set(re.findall(r"#\w+", d_out)) != set(re.findall(r"#\w+", d_src)): why.append("the hashtags changed")
    if _links(title + "\n" + d_out) - _links(str(src.get("title") or "") + "\n" + d_src): why.append("a link was added")
    if lang in SCRIPTS:
        lo, hi = SCRIPTS[lang]                                  # 3 letters of the block, not half the title: a true Hindi title keeps English words such as "DNA"
        if sum(1 for c in title if lo <= ord(c) <= hi) < 3: why.append(f"the title is not written in {LANG_NAMES.get(lang, lang)}")
    elif title.strip().casefold() == str(src.get("title") or "").strip().casefold(): why.append("the title is the English one")
    return why

def translate(title, description, langs=None):
    """{lang: {title, description}} for LOCALIZE_LANGS (or `langs`). Titles keep the hook's punch (not word-for-word); <=100 chars; descriptions <=4500.
    v12 F302: an answer is kept only when `sound` finds its numbers, hashtags, links and language true; a dropped language costs nothing more."""
    from whatifs.models import ask
    langs = _langs() if langs is None else [l for l in langs if l in LANG_NAMES]
    if not langs: return {}
    sysm = ("You localize YouTube titles and descriptions for a science 'what if' channel. Keep the hook's punch and meaning (not word-for-word), "
            "keep numbers, keep links and chapter timestamps exactly, keep the AI-disclosure sentence. Return JSON only: {lang: {title, description}}."
            " Keep hashtags exactly; keep every number exactly as written, in Western digits (never lakh or crore). Hindi: everyday spoken Hindi in Devanagari, "
            "as an Indian science channel titles a video; English words Indians say in English stay.")
    from whatifs import maker as MAKER                      # v12 V1c: his line is NEVER translated - taken out before the model, put back as he typed it in every language
    par = MAKER.find(description)
    if par: description = description.replace("\n\n" + par, "", 1) if ("\n\n" + par) in description else description.replace(par, "", 1)
    src = {"title": title, "description": description[:4000]}      # exactly what the model is sent: `sound` judges the answer against this
    out = ask("localize", sysm, json.dumps({"langs": {l: LANG_NAMES[l] for l in langs}, **src}, ensure_ascii=False),
              want_json=True, max_tokens=6000, fake_key="localize")
    res = {}
    for l in langs:
        v = (out or {}).get(l) if isinstance(out, dict) else None
        if isinstance(v, dict) and str(v.get("title") or "").strip():
            cand = {"title": str(v["title"]).strip()[:100], "description": str(v.get("description") or "").strip()[:4500]}
            bad = sound(l, src, cand)                       # BEFORE his line is put back: his line is not in what was sent
            if bad: log(f"translation {l} dropped: {'; '.join(bad)}", "WARN"); continue
            res[l] = cand
            if par: res[l]["description"] = res[l]["description"][:4500 - len(par) - 2] + "\n\n" + par
    return res

WRITABLE = ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage")      # v12 F302: the fields of a snippet videos.update accepts back

def body_for(item, loc):
    """v12 F302: the one write of translations, giving back every writable field YouTube showed (an update that leaves one out DELETES it): the snippet
    as read, the translations the video already had (German stays when Spanish is added) and `loc`. Read-only keys (publishedAt, channelId, thumbnails ...) are never sent."""
    sn = item.get("snippet") or {}
    snippet = {k: sn[k] for k in WRITABLE if k in sn}
    snippet.setdefault("defaultLanguage", "en"); snippet.setdefault("categoryId", "27")
    return {"id": item.get("id"), "snippet": snippet, "localizations": {**(item.get("localizations") or {}), **loc}}

def apply(vid, loc):
    """Set localizations on a video. v12 F302: answers three ways - True (YouTube accepted them); False (YouTube REFUSED: status 400 or 403 and not a spent
    quota); None (it could not be asked: no items, any other status, a spent quota, or a network error - each one WARN line; try again later)."""
    if not loc: return False
    if FAKE:
        from whatifs import publish as PUB
        if PUB._fault("youtube", "localize_down"): log(f"localizations not set for {vid} (offline fault: YouTube could not be asked)", "WARN"); return None
        if PUB._fault("youtube", "localize"): log(f"localizations not set for {vid} (offline fault: refused)", "WARN"); return False
        rec = PUB._fake_get("youtube", vid)
        if rec.get("sent"): PUB._fake_put("youtube", vid, fixed={**(rec.get("fixed") or {}), "localizations": {**((rec.get("fixed") or {}).get("localizations") or {}), **{l: (v or {}).get("title") for l, v in loc.items()}}})      # as yt_set_label stores a repair: YouTube's own answer (yt_read) then shows the titles
        return True
    import requests
    from whatifs.publish import YT, gheaders
    try:
        r = requests.get(YT + f"videos?part=snippet,localizations&id={vid}", headers=gheaders(), timeout=30).json()
        if not r.get("items"): log(f"localizations not set for {vid}: YouTube shows no such video", "WARN"); return None
        body = body_for(r["items"][0], loc)
        from whatifs import drift as DR; DR.yt_spend("main", None, "update")      # v12 DRIFT S7 step 21: counted one line before the request (the request text is not touched)
        rr = requests.put(YT + "videos?part=snippet,localizations", headers=gheaders(), json=body, timeout=30)
        DR.yt_seen(rr, "main")
    except (requests.RequestException, ValueError) as x: log(f"localizations not set for {vid}: YouTube could not be asked ({scrub(x)})", "WARN"); return None
    if rr.status_code >= 300:
        log(f"localizations not set ({rr.status_code}): {rr.text[:160]}", "WARN")
        return False if (rr.status_code in (400, 403) and "quota" not in rr.text.lower()) else None
    return True

def tick():
    """One long video per run: the newest uploaded one without localizations. Never raises."""
    if not S("LOCALIZATIONS_ON", bool) or not _langs(): return None
    try:
        st = store(); done = {r.get("yt_id") for r in st.rows("Localizations")}
        eps = [e for e in st.rows("Episodes") if e.get("yt_id") and e.get("yt_id") not in done and str(e.get("status", "")).upper() not in ("KILLED", "FAILED")]
        if not eps: return None
        e = sorted(eps, key=lambda x: str(x.get("slot_et", "")))[-1]
        from whatifs.publish import yt_status_full
        title = str(e.get("title") or "")
        desc = ""
        if not FAKE:
            import requests
            from whatifs.publish import YT, gheaders
            it = requests.get(YT + f"videos?part=snippet&id={e['yt_id']}", headers=gheaders(), timeout=30).json().get("items") or []
            if it: title, desc = it[0]["snippet"]["title"], it[0]["snippet"].get("description", "")
        loc = translate(title, desc)
        ok = apply(e["yt_id"], loc)
        st.append("Localizations", [{"ts": iso(), "episode_id": e.get("episode_id"), "yt_id": e["yt_id"], "langs": ",".join(sorted(loc)), "ok": "TRUE" if ok else "FALSE"}])
        log(f"localizations {'set' if ok else 'not set'} for {e.get('episode_id')} ({len(loc)} languages)"); return ok
    except Exception as x:
        log(f"localizations skipped: {scrub(x)}", "WARN"); return None

def affiliate_block(premise_text=""):
    """The description block: one topic-matched affiliate link + the disclosure. '' when off or no links."""
    if not S("AFFILIATE_ON", bool): return ""
    try: links = json.loads(S("AFFILIATE_LINKS") or "[]")
    except Exception: return ""
    links = [l for l in links if isinstance(l, dict) and str(l.get("url", "")).startswith("https://")]
    if not links: return ""
    words = set(re.findall(r"[a-z]{4,}", str(premise_text).lower()))
    best = max(links, key=lambda l: len(words & set(str(t).lower() for t in (l.get("topics") or []))))
    line = str(best.get("line") or f"Learn the science behind this with {best.get('name', 'this course')}").strip()
    return f"{line}: {best['url']}\n{S('AFFILIATE_DISCLOSURE')}"
