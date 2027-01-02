"""Hours engine: more watch hours without new videos (localised titles and descriptions, and related helpers). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, hashlib, json, re, statistics
from whatifs.core import S, log, store, iso, FAKE, scrub, now_utc, parse_iso, set_setting, whole_text, whole_words

RUNS_ALONE_D = 7      # a film YouTube pushes on is not translated in its first days: a translated title is shown to people who do not follow the English film
LANG_NAMES = {"es": "Spanish", "pt": "Portuguese (Brazil)", "hi": "Hindi", "de": "German", "fr": "French", "id": "Indonesian", "ja": "Japanese", "ar": "Arabic", "it": "Italian"}

def _langs(): return [x.strip() for x in str(S("LOCALIZE_LANGS") or "").split(",") if x.strip() in LANG_NAMES]

def hits(st=None):
    """[(video_key, yt_id)] of our own Shorts at HIT_VIEWS public views or more (lifetime.shorts_at)."""
    from whatifs import lifetime as LIFE
    return LIFE.shorts_at(S("HIT_VIEWS", float) or 20000.0, st)

def waits():
    """23 Dec 2026 (help desk 4; cell LOCALIZE_AFTER_HIT_ON): True while nothing is translated - no film of ours, Short or long (1 Jan 2027), has reached HIT_VIEWS yet. YouTube shows a translated title to people who do
    not follow the English film, and a new film's first viewers decide whether it is shown on."""
    from whatifs import lifetime as LIFE
    return S("LOCALIZE_AFTER_HIT_ON", bool) and not LIFE.shorts_at(S("HIT_VIEWS", float) or 20000.0, kinds=("short", "long"))

def _read(v): return v is not None and str(v).strip() != ""

def _measured(r):
    """v12 F314 (RULING_U3I D1): a reading the lane counts - a Short with watch time above 0 minutes. A reading of 0 (or none) is no reading for the lane, as for the language line (_shares)."""
    try: return float(r.get("minutes")) > 0
    except Exception: return False

def held_out(sid):
    """v12 F314: True when this Short stays in English so the gain of translation is measured against it. The Short's id decides (one in SHORT_LOCALIZE_HOLDOUT, by
    its sha256) - no person and no clock. The lane ends itself once LANGUAGE_WATCH_MIN held-out Shorts have been MEASURED (tab LanguageWatch, minutes above 0 - the language line counts the same way), and never holds out more than
    twice that many (tab Localizations, ok HOLDOUT). A tab that cannot be read holds nothing back."""
    n = S("SHORT_LOCALIZE_HOLDOUT", int)
    if n <= 0: return False
    if S("LOCALIZE_AFTER_HIT_ON", bool) and str(sid) in [k for k, _y in hits()]: return False      # a hit is never held out
    cap = S("LANGUAGE_WATCH_MIN", int)
    try:
        if sum(1 for r in store().rows("LanguageWatch") if str(r.get("arm") or "").strip().lower() == "held out" and _measured(r)) >= cap: return False
        if sum(1 for r in store().rows("Localizations") if str(r.get("ok") or "").strip().upper() == "HOLDOUT") >= 2 * cap: return False
    except Exception as e: log(f"hours: the held-out lane could not read its tabs ({scrub(e)[:100]}): nothing is held back", "WARN"); return False
    return int(hashlib.sha256(str(sid).encode()).hexdigest(), 16) % n == 0

def short_langs(sid=None):
    """v12 F302: the languages a Short's title and description go out in - the first SHORT_LOCALIZE_MAX of LOCALIZE_LANGS, none when SHORT_LOCALIZE_ON is FALSE
    or before the first hit (`waits`).
    v12 F314: none for a held-out Short (`sid` given): no caller can translate it by another door."""
    if not S("SHORT_LOCALIZE_ON", bool) or waits(): return []
    if sid and held_out(sid): return []
    return _langs()[:max(0, S("SHORT_LOCALIZE_MAX", int))]

SCRIPTS = {"hi": ((0x0900, 0x097F),), "ar": ((0x0600, 0x06FF),), "ja": ((0x3040, 0x30FF), (0x4E00, 0x9FFF))}      # v12 F302: the letters a title in that language is written in (the Unicode blocks; Japanese: kana and kanji)
DESC_MAX_BYTES = 4900                                                                       # YouTube refuses a description over 5,000 bytes (not characters) with a 400: our own body must never be the cause
COUNTRIES = {"hi": ("IN",), "es": ("ES", "MX", "AR", "CO", "CL", "PE", "VE", "EC", "GT", "CU", "BO", "DO", "HN", "PY", "SV", "NI", "CR", "PA", "UY", "PR"), "pt": ("BR", "PT"), "de": ("DE", "AT"), "fr": ("FR",), "id": ("ID",), "ja": ("JP",), "ar": ("SA", "EG", "AE"), "it": ("IT",)}      # v12 F314: only countries where the language is the main one; a mixed country (Switzerland, Belgium, Canada) counts for none
WHERE = {"hi": "India", "es": "Spain and Latin America", "pt": "Brazil and Portugal", "de": "Germany and Austria", "fr": "France", "id": "Indonesia", "ja": "Japan", "ar": "Saudi Arabia, Egypt and the UAE", "it": "Italy"}      # the words of the language line for COUNTRIES
FAKE_COUNTRY = {}                                          # fake mode: {yt_id: {country: minutes}} filled by a test; an id not here (or with {}) gets the stand-in below

def by_country(vid, start, end):
    """v12 F314: the watch time of one video by country, start..end (YYYY-MM-DD): {country: minutes}. {} = YouTube shows no rows (yet); None = the call failed (one WARN).
    YouTube Analytics has no language dimension - country is the nearest reading code can take (Analytics v2 reports, `dimensions=country`)."""
    if FAKE: return dict(FAKE_COUNTRY.get(vid) or {"US": 60.0, "IN": 20.0, "BR": 5.0})
    try:
        import requests
        from whatifs.publish import gheaders
        p = {"ids": "channel==MINE", "startDate": start, "endDate": end, "metrics": "estimatedMinutesWatched", "dimensions": "country", "filters": f"video=={vid}", "sort": "-estimatedMinutesWatched", "maxResults": 50}
        a = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
        if a.get("error"): raise RuntimeError(str((a.get("error") or {}).get("message") or a.get("error"))[:100])
        return {str(r[0]): float(r[1]) for r in (a.get("rows") or []) if r and len(r) > 1 and r[1] is not None}
    except Exception as e: log(f"hours: the watch time by country of {vid} could not be read ({scrub(e)[:100]})", "WARN"); return None

FAKE_WHO = {}                                              # fake mode: {yt_id: [[country, status, views]]} filled by a test; an id not here has no answer
NAMES = {"US": "the US", "IN": "India", "GB": "the UK", "CA": "Canada", "AU": "Australia", "PH": "the Philippines", "PK": "Pakistan", "BD": "Bangladesh", "NG": "Nigeria", "ID": "Indonesia",
         "BR": "Brazil", "MX": "Mexico", "DE": "Germany", "FR": "France", "ES": "Spain", "ZA": "South Africa"}      # a country not here is shown by its code

def who(vid, start, end):
    """23 Dec 2026: [[country, "SUBSCRIBED" or "UNSUBSCRIBED", views]] of one video, start..end - ONE request for both (Analytics v2, "Playback details by country", read 23 Dec 2026).
    It is followers against strangers: YouTube's API has no "new or returning viewer". [] = nothing shown yet, or the call failed (one WARN)."""
    if FAKE: return FAKE_WHO.get(vid) or []
    try:
        import requests
        from whatifs.publish import gheaders
        p = {"ids": "channel==MINE", "startDate": start, "endDate": end, "metrics": "views", "dimensions": "country,subscribedStatus", "filters": f"video=={vid}"}
        a = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
        if a.get("error"): raise RuntimeError(str((a.get("error") or {}).get("message") or a.get("error"))[:100])
        return [[str(c), str(s).upper(), int(n)] for c, s, n in a.get("rows") or []]
    except Exception as e: log(f"hours: who watched {vid} could not be read ({scrub(e)[:100]})", "WARN"); return []

def who_words(rows):
    """The one sentence of `who` beside a film's verdict: how many of its views came from people who do not follow the channel, and its three first countries; "" = nothing read."""
    total = sum(n for _c, _s, n in rows or [])
    if total <= 0: return ""
    by = {}
    for c, _s, n in rows: by[c] = by.get(c, 0) + n
    top = ", ".join(f"{NAMES.get(c, c)} {100 * n / total:.0f}%" for c, n in sorted(by.items(), key=lambda x: -x[1])[:3])
    return f"Who watched: {100 * sum(n for _c, s, n in rows if s == 'UNSUBSCRIBED') / total:.0f}% do not follow the channel; from {top}"

def watch_tick(now=None):
    """v12 F314: once a UTC day, read the watch time by country of the oldest Shorts (LANGUAGE_WATCH_PER_DAY at most) that went through the translation step at least
    LANGUAGE_WATCH_DAYS + LANGUAGE_WATCH_LAG_DAYS days ago (YouTube Analytics needs about the lag before a day's numbers are whole) and have no row on tab LanguageWatch -
    translated ones and held-out ones alike - over their first LANGUAGE_WATCH_DAYS days. An unripe reading (no rows, or an error) is NEVER written as 0: the Short is asked
    again tomorrow; one that still shows nothing LANGUAGE_WATCH_GIVE_UP_DAYS after its reading was due gets ONE row with `minutes` "" so it cannot block the queue, and one
    whose call has failed for a month more gets ONE such row too. The translated arm's row names the languages that were sent (note "sent: hi,es"). Returns the rows written;
    never raises."""
    try:
        if not S("LANGUAGE_WATCH_ON", bool): return 0
        now = now or now_utc(); today = now.strftime("%Y-%m-%d"); per = S("LANGUAGE_WATCH_PER_DAY", int)
        if str(S("LANGUAGE_WATCH_DAY") or "") == today or per <= 0: return 0
        st = store(); days, give_up = S("LANGUAGE_WATCH_DAYS", int), S("LANGUAGE_WATCH_GIVE_UP_DAYS", int); lag = max(0, S("LANGUAGE_WATCH_LAG_DAYS", int))
        shorts = {str(r.get("id")) for r in st.rows("Specials") if str(r.get("kind") or "").strip().lower() == "short"}
        seen = {str(r.get("yt_id")) for r in st.rows("LanguageWatch")}; due = []
        for r in sorted(st.rows("Localizations"), key=lambda x: str(x.get("ts"))):                 # oldest first
            vid, t = str(r.get("yt_id") or "").strip(), parse_iso(r.get("ts"))
            if str(r.get("ok") or "").strip().upper() not in ("TRUE", "HOLDOUT") or str(r.get("episode_id")) not in shorts or not vid or t is None: continue
            if (now - t) < dt.timedelta(days=days + lag): continue                                 # ripe: the first `days` days are over and Analytics has had `lag` days more
            if vid in seen: continue
            seen.add(vid); due.append((r, vid, t))
            if len(due) >= per: break
        wrote = 0
        for r, vid, t in due:
            d0 = t.date(); got = by_country(vid, d0.isoformat(), (d0 + dt.timedelta(days=days - 1)).isoformat())      # its first `days` days: d0 .. d0 + days - 1
            arm = "held out" if str(r.get("ok") or "").strip().upper() == "HOLDOUT" else "translated"; sent = str(r.get("langs") or "").strip()
            def put(minutes, by_lang, note): st.append("LanguageWatch", [{"ts": iso(now), "id": r.get("episode_id"), "yt_id": vid, "arm": arm, "days": days, "minutes": minutes, "by_lang": by_lang, "note": note}]); return 1
            if got is None:                                                                       # an error never writes - but a call that fails for a month past the give-up age gives ONE row, so the Short frees its slot
                if (now - t) > dt.timedelta(days=days + lag + give_up + 14): wrote += put("", "", "the reading failed for a month")
                continue
            if got == {} and (now - t) > dt.timedelta(days=days + lag + give_up): wrote += put("", "", "no country data"); continue
            if not got: continue
            wrote += put(round(sum(got.values()), 2), json.dumps({l: round(sum(got.get(c, 0.0) for c in COUNTRIES.get(l, ())), 2) for l in LANG_NAMES}, sort_keys=True), f"sent: {sent}" if arm == "translated" and sent else "")      # the translated arm names the languages that were sent: _shares counts it only for those
        set_setting("LANGUAGE_WATCH_DAY", today)
        line = language_line()
        if line: log(line)
        return wrote
    except Exception as x:
        log(f"language watch skipped: {scrub(x)}", "WARN"); return 0

def _sent_without(r, lang):
    """v12 F314: True when this reading's note names the languages that were SENT ("sent: hi,es") and `lang` is not one of them: that Short never carried `lang`, so it is no
    'translated into lang' Short. A row without such a note (an older row, a held-out one) is never skipped."""
    n = str(r.get("note") or "").strip()
    return n.lower().startswith("sent:") and lang not in {x.strip() for x in n[5:].split(",") if x.strip()}

def _shares(rows, lang):
    """v12 F314: each Short's OWN share of its watch time that came from the countries of `lang` - rows with minutes above 0 only (a Short of 10,000 minutes counts once);
    a translated row whose note names a sent list without `lang` is skipped."""
    out = []
    for r in rows:
        try:
            m = float(r.get("minutes"))
            if m > 0 and not _sent_without(r, lang): out.append(float(json.loads(r.get("by_lang") or "{}").get(lang, 0.0)) / m)
        except Exception: continue
    return out

def _median_pct(xs): return int(100 * statistics.median(xs) + 0.5) if xs else None

def language_line(st=None):
    """v12 F314: the honest line about the language lane. It says what it is - a reading BY COUNTRY, since YouTube's API gives none by language - and compares the
    translated Shorts with the held-out ones (the median of each Short's own share, the same weeks) only once each side has LANGUAGE_WATCH_MIN Shorts. '' when no
    language is switched on or on a failure. `st` = the sheet to read (the caller's own; the shared one when none)."""
    try:
        st = st or store(); langs = short_langs()
        rows = [r for r in st.rows("LanguageWatch") if _read(r.get("minutes"))]
        if not langs: return ""
        if not rows: return "no Short has been read by country yet"
        ho = [r for r in rows if str(r.get("arm") or "").strip().lower() == "held out"]
        last = max((t for t in (parse_iso(r.get("ts")) for r in ho) if t), default=None)           # the newest held-out reading: the translated side counts only the same weeks
        tr = [r for r in rows if str(r.get("arm") or "").strip().lower() == "translated" and (last is None or (parse_iso(r.get("ts")) or last) <= last)]
        need, parts = S("LANGUAGE_WATCH_MIN", int), []
        for lang in langs:
            a, b = _shares(tr, lang), _shares(ho, lang); pa, pb = _median_pct(a), _median_pct(b); n, m = len(a), len(b); head = f"{LANG_NAMES[lang].split(' (')[0]} ({WHERE.get(lang, lang)}): "
            if min(n, m) < S("LANGUAGE_WATCH_MIN", int):
                parts.append(head + (f"a median {pa}% of a Short's watch time" if pa is not None else "no watch time yet") + f" on {n} translated Shorts; {m} of {need} untranslated Shorts read - too few to compare")
            else:
                parts.append(head + (f"a median {pa}% of a Short's watch time on {n} translated Shorts" if pa is not None else f"no watch time yet on {n} translated Shorts")
                             + " against " + (f"{pb}% on {m} untranslated ones" if pb is not None else f"no watch time yet on {m} untranslated ones") + " of the same weeks")
        return ". ".join(parts) + " - read by country: YouTube's API gives no reading by language"
    except Exception as x:
        log(f"hours: the language line could not be written ({scrub(x)[:100]})", "WARN"); return ""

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
    if _links(str(src.get("title") or "") + "\n" + d_src) - _links(title + "\n" + d_out): why.append("a link was lost")
    if len(d_out.encode("utf-8")) > DESC_MAX_BYTES: why.append("the description is too long for YouTube")
    if lang in SCRIPTS:
        # 3 letters of the block, not half the title: a true Hindi title keeps English words such as "DNA"
        if sum(1 for c in title if any(lo <= ord(c) <= hi for lo, hi in SCRIPTS[lang])) < 3: why.append(f"the title is not written in {LANG_NAMES.get(lang, lang)}")
    elif title.strip().casefold() == str(src.get("title") or "").strip().casefold(): why.append("the title is the English one")
    return why

def translate(title, description, langs=None):
    """{lang: {title, description}} for LOCALIZE_LANGS (or `langs`). Titles keep the hook's punch (not word-for-word); <=100 chars; descriptions <=4500.
    v12 F302: an answer is kept only when `sound` finds its numbers, hashtags, links and language true; a dropped language costs nothing more."""
    from whatifs.models import ask
    langs = _langs() if langs is None else [l for l in langs if l in LANG_NAMES]
    if not langs: return {}
    sysm = ("You localize YouTube titles and descriptions for a 'what if' story channel. Keep the hook's punch and meaning (not word-for-word), "
            "keep numbers, keep links and chapter timestamps exactly, keep the AI-disclosure sentence. Return JSON only: {lang: {title, description}}."
            " Keep hashtags exactly; keep every number exactly as written, in Western digits (never lakh or crore). Hindi: everyday spoken Hindi in Devanagari, "
            "as an Indian story channel titles a video; English words Indians say in English stay.")
    from whatifs import maker as MAKER                      # v12 V1c: his line is NEVER translated - taken out before the model, put back as he typed it in every language
    from whatifs import seo as SEO
    description = SEO.without_next_line(description); par = MAKER.find(description)
    if par: description = description.replace("\n\n" + par, "", 1) if ("\n\n" + par) in description else description.replace(par, "", 1)
    src = {"title": title, "description": whole_text(description, 4000)}      # exactly what the model is sent: `sound` judges the answer against this
    out = ask("localize", sysm, json.dumps({"langs": {l: LANG_NAMES[l] for l in langs}, **src}, ensure_ascii=False),
              want_json=True, max_tokens=6000, fake_key="localize")
    res = {}
    for l in langs:
        v = (out or {}).get(l) if isinstance(out, dict) else None
        if isinstance(v, dict) and str(v.get("title") or "").strip():
            cand = {"title": whole_words(v["title"], 100), "description": whole_text(str(v.get("description") or "").strip(), 4500)}
            bad = sound(l, src, cand)                       # BEFORE his line is put back: his line is not in what was sent
            if bad: log(f"translation {l} dropped: {'; '.join(bad)}", "WARN"); continue
            final = whole_text(cand["description"], 4500 - len(par) - 2) + "\n\n" + par if par else cand["description"]      # F302d (R4): the description that is really SENT - his line is back
            if DESC_MAX_BYTES < len(final.encode("utf-8")): log(f"translation {l} dropped: the description is too long for YouTube once his line is back", "WARN"); continue
            res[l] = {**cand, "description": final}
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
    from whatifs import publish as PUB
    if not PUB.may_send(vid, "translated titles and descriptions"): return None      # the door: None = not sent, nothing is recorded as refused
    if FAKE:
        if PUB._fault("youtube", "localize_down"): log(f"localizations not set for {vid} (offline fault: YouTube could not be asked)", "WARN"); return None
        if PUB._fault("youtube", "localize"): log(f"localizations not set for {vid} (offline fault: refused)", "WARN"); return False
        rec = PUB._fake_get("youtube", vid)
        if rec.get("sent"): PUB._fake_put("youtube", vid, fixed={**(rec.get("fixed") or {}), "localizations": {**((rec.get("fixed") or {}).get("localizations") or {}), **{l: (v or {}).get("title") for l, v in loc.items()}}})      # as yt_set_label stores a repair: YouTube's own answer (yt_read) then shows the titles
        return True
    import requests
    from whatifs.publish import YT, gheaders, fresh
    fresh(vid)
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

def hit_tick(now=None):
    """23 Dec 2026: a Short that became a hit gets its languages though its own record is closed (it went out before the first hit, in English) - through the release step's own
    door (release._translations: its money, its tries, its rows). One that has its row, or its tries, is not asked again. Returns how many were asked."""
    if not S("LOCALIZE_AFTER_HIT_ON", bool) or not S("SHORT_LOCALIZE_ON", bool): return 0
    got = hits()
    if not got: return 0
    from whatifs import publish as PUB, release as REL
    now = now or now_utc(); rows = store().rows("Localizations"); n = 0
    from whatifs import handback as HB
    for key, y in got:
        if HB.hands_off(): continue
        mine = [str(r.get("ok") or "").strip().upper() for r in rows if r.get("yt_id") == y]
        if len(mine) >= REL.PAID_MAX or {"TRUE", "REFUSED", "HOLDOUT"} & set(mine): continue
        rc = REL._translations(y, {"id": key}, PUB.yt_read(y), True, now); n += 1; log(f"hours: the hit {key} in other languages: {rc[0]} - {rc[1]}")
    return n

def tick():
    """One long video per run: the newest uploaded one without localizations, one that ran (lifetime.runs) before all others once it is RUNS_ALONE_D days old, not before. Never raises. None before the first hit (`waits`)."""
    if not S("LOCALIZATIONS_ON", bool) or not _langs() or waits(): return None
    try:
        st = store(); done = {r.get("yt_id") for r in st.rows("Localizations")}
        eps = [e for e in st.rows("Episodes") if e.get("yt_id") and e.get("yt_id") not in done and str(e.get("status", "")).upper() not in ("KILLED", "FAILED")]
        from whatifs import publish as PUB, shown as SHOWN      # 30 Dec 2026: the long story films are rows of Specials: each public one gets its languages too, never one a person posted
        eps += [{"episode_id": r["id"], "yt_id": r["yt_id"], "title": r.get("title"), "slot_et": iso(t)} for r, t in SHOWN.long_films() if r["yt_id"] not in done and not PUB.by_person(r["yt_id"])]
        from whatifs import lifetime as LIFE, handback as HB
        if HB.hands_off():      # QUIET1: a posted film gets no more words, so none are paid for: ours get theirs while they wait for their hour, the long story films too
            from whatifs import comicfilm as CF
            at = CF.hours(); eps += [{"episode_id": r["id"], "yt_id": r["yt_id"], "title": r.get("title"), "slot_et": at[r["id"]]} for r in st.rows("Specials") if r.get("kind") == CF.KIND and at.get(r["id"]) and r.get("yt_id") and r["yt_id"] not in done]
            eps = [e for e in eps if (t := parse_iso(e.get("slot_et"))) and t > now_utc() and PUB.may_send(e["yt_id"], "translated titles and descriptions")]
        run = {e["yt_id"] for e in eps if LIFE.runs(e["yt_id"], st)}; week = now_utc() - dt.timedelta(days=RUNS_ALONE_D)
        eps = [e for e in eps if not (e["yt_id"] in run and (t := parse_iso(e.get("slot_et"))) and t > week)]      # 1 Jan 2027: nothing is changed on a film while it climbs
        if not eps: return None
        e = sorted(eps, key=lambda x: (x["yt_id"] in run, str(x.get("slot_et", ""))))[-1]
        from whatifs.publish import yt_status_full
        title = str(e.get("title") or "")
        desc = ""
        if not FAKE:
            from whatifs.publish import _videos
            it = _videos(e["yt_id"], "snippet").get("items") or []
            if it: title, desc = it[0]["snippet"]["title"], it[0]["snippet"].get("description", "")
        loc = translate(title, desc)
        ok = apply(e["yt_id"], loc)
        if ok is None: log(f"localizations not set for {e.get('episode_id')}: YouTube could not be asked - no row, tried again at the next run", "WARN"); return None      # v12 F302 (R5): as before F302 - a network error leaves no row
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
