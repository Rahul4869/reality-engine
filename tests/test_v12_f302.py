"""v12 F302 (steps 1-3): a Short's title and description in other languages - the write that deletes nothing, the gate on what is sent, the read that shows it.
Fake mode only: no keys, no network. Steps 4-5 (the release row, the switches, the money, the docs) add their own tests to this file."""
import json
import pytest
from whatifs import hours as HR, publish as PUB, models as M_, maker as MK

TITLE = "Your Phone Weighs 400,000 Kilos"
DESC = "What happens next. #Science #Space\nMore at https://example.org/phone and the chapters below.\n0:00 Start"

@pytest.fixture(autouse=True)
def _no_faults(monkeypatch):
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {})

def _ask_with(monkeypatch, answers, seen=None):
    def ask(task, system, prompt, **k):
        x = json.loads(prompt)
        if seen is not None: seen.append(x)
        return answers(x) if callable(answers) else answers
    monkeypatch.setattr(M_, "ask", ask)

def test_the_write_gives_back_every_field_it_read():
    item = {"id": "V1", "kind": "youtube#video", "etag": "e",
            "snippet": {"publishedAt": "2026-11-01T00:00:00Z", "channelId": "C1", "title": "Old title", "description": "Old description",
                        "thumbnails": {"default": {"url": "u"}}, "channelTitle": "A channel", "tags": ["a", "b", "c"], "categoryId": "28",
                        "liveBroadcastContent": "none", "defaultLanguage": "en", "defaultAudioLanguage": "en", "localized": {"title": "t", "description": "d"}},
            "localizations": {"de": {"title": "Alter Titel", "description": "Alte Beschreibung"}}}
    body = HR.body_for(item, {"es": {"title": "Titulo viejo", "description": "Descripcion"}})
    sn = body["snippet"]
    assert body["id"] == "V1" and set(body) == {"id", "snippet", "localizations"}
    assert sn["defaultAudioLanguage"] == "en" and sn["tags"] == ["a", "b", "c"] and sn["title"] == "Old title" and sn["description"] == "Old description" and sn["categoryId"] == "28"
    assert set(sn) <= set(HR.WRITABLE) and not {"publishedAt", "channelId", "thumbnails", "localized", "channelTitle", "liveBroadcastContent"} & set(sn)
    assert set(body["localizations"]) == {"de", "es"} and body["localizations"]["de"]["title"] == "Alter Titel"          # the German he already had stays
    bare = HR.body_for({"id": "V2", "snippet": {"title": "t"}}, {"es": {"title": "x", "description": ""}})["snippet"]
    assert bare == {"title": "t", "defaultLanguage": "en", "categoryId": "27"}                                            # what was not read is never invented but the two defaults

def test_apply_answers_true_false_or_none(monkeypatch):
    loc = {"es": {"title": "T", "description": "D"}}
    assert HR.apply("NEVER_SEEN", loc) is True and HR.apply("NEVER_SEEN", {}) is False                                    # as before: a video the stand-in never saw is accepted
    PUB.FAKE_FAULTS["youtube"] = {"localize": True}; assert HR.apply("NEVER_SEEN", loc) is False                         # refused
    PUB.FAKE_FAULTS["youtube"] = {"localize_down": True}; assert HR.apply("NEVER_SEEN", loc) is None                     # could not be asked
    PUB.FAKE_FAULTS["youtube"] = {"localize": True, "localize_down": True}; assert HR.apply("NEVER_SEEN", loc) is None   # down wins: nothing was asked
    PUB.FAKE_FAULTS.clear()
    # the real road, with the requests of the module stood in for
    import requests
    class Rep:
        def __init__(s, code, text="", js=None): s.status_code, s.text, s._js = code, text, js
        def json(s): return s._js
    monkeypatch.setattr(HR, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
    from whatifs import drift as DR
    monkeypatch.setattr(DR, "yt_spend", lambda *a, **k: 0); monkeypatch.setattr(DR, "yt_seen", lambda *a, **k: False)
    got = {"items": [{"id": "V9", "snippet": {"title": "T0", "defaultAudioLanguage": "en", "tags": ["x"]}}]}; sent = []; put = {"r": Rep(200)}
    def rget(url, **k): return Rep(200, js=got)
    def rput(url, **k): sent.append(k["json"]); return put["r"]
    monkeypatch.setattr(requests, "get", rget); monkeypatch.setattr(requests, "put", rput)
    assert HR.apply("V9", loc) is True and sent[-1]["snippet"]["defaultAudioLanguage"] == "en" and sent[-1]["snippet"]["tags"] == ["x"] and "es" in sent[-1]["localizations"]
    for code, text, want in ((400, "bad request", False), (403, "forbidden", False), (403, "The request cannot be completed: quotaExceeded - Quota used", None),
                             (400, "quota", None), (500, "boom", None), (503, "", None), (404, "gone", None)):
        put["r"] = Rep(code, text); assert HR.apply("V9", loc) is want, (code, text)
    got["items"] = []; n = len(sent); assert HR.apply("V9", loc) is None and len(sent) == n                                 # no items: nothing sent, could not be asked
    def boom(url, **k): raise requests.ConnectionError("down")
    got["items"] = [{"id": "V9", "snippet": {"title": "T0"}}]; monkeypatch.setattr(requests, "put", boom); assert HR.apply("V9", loc) is None

def test_a_translation_that_is_not_one_is_never_sent(monkeypatch):
    src = {"title": TITLE, "description": DESC}
    good = {"title": "Dein Handy wiegt 400.000 Kilo", "description": DESC}
    ans = {"es": {"title": TITLE, "description": DESC},                                                                   # the English one, copied
           "pt": {"title": "Seu telefone pesa 40,000 quilos", "description": DESC},                                      # 400 turned into 40
           "fr": {"title": "Votre telephone pese 400,000 kilos", "description": DESC.replace("#Space", "")},             # a hashtag dropped
           "id": {"title": "Ponselmu seberat 400,000 kilo", "description": DESC + "\nhttps://spam.example/win"},         # a link added
           "hi": {"title": "Your phone weighs 400,000 kilos in Hindi", "description": DESC},                             # "hi" in Latin letters
           "it": {"title": "", "description": DESC},                                                                     # an empty title
           "de": good}                                                                                                   # German 400.000 against English 400,000: the same number
    want = {"es": ["the title is the English one"], "pt": ["the title's numbers changed"], "fr": ["the hashtags changed"], "id": ["a link was added"],
            "hi": ["the title is not written in Hindi"], "it": ["no title", "the title's numbers changed"], "de": []}
    for l, why in want.items(): assert HR.sound(l, src, ans[l]) == why, (l, HR.sound(l, src, ans[l]))
    _ask_with(monkeypatch, ans)
    loc = HR.translate(TITLE, DESC, langs=list(ans))
    assert set(loc) == {"de"} and loc["de"]["title"] == good["title"], loc                                                # six dropped, the sound seventh present
    for l in ("ja", "ar"):                                                                                                # the other scripts: 3 letters of the block, not half the title
        own = {"ja": "ケーブルにほんご 400,000", "ar": "هاتفك عربي 400,000"}[l]
        assert HR.sound(l, src, {"title": own, "description": DESC}) == [] and HR.sound(l, src, {"title": TITLE, "description": DESC}) == [f"the title is not written in {HR.LANG_NAMES[l]}"]
    assert HR.sound("hi", src, {"title": "DNA का रहस्य 400,000", "description": DESC}) == []        # a true Hindi title keeps its English word
    assert HR.sound("es", src, {"title": good["title"], "description": DESC.replace("https://example.org/phone", "https://example.org/phone.")}) == []   # the same link with a full stop after it is the same link
    assert HR.sound("es", src, {"title": "x", "description": DESC.replace("https://example.org/phone", "www.other.example/a")}) == ["the title's numbers changed", "a link was added", "a link was lost"]      # moved by R6: the link of the source is gone too

def test_a_lost_link_a_long_body_and_a_kanji_title(monkeypatch):
    src = {"title": TITLE, "description": DESC}; de = "Dein Handy wiegt 400.000 Kilo"
    assert HR.sound("es", src, {"title": de, "description": DESC.replace("https://example.org/phone", "")}) == ["a link was lost"]                    # R6: the model dropped a link
    room = 4900 - len(DESC.encode("utf-8")) - 1
    assert HR.sound("es", src, {"title": de, "description": DESC + " " + "x" * room}) == [] and len((DESC + " " + "x" * room).encode("utf-8")) == 4900      # exactly 4,900 bytes may go
    assert HR.sound("es", src, {"title": de, "description": DESC + " " + "x" * (room + 1)}) == ["the description is too long for YouTube"]                  # R4: one byte more is refused
    assert HR.sound("hi", src, {"title": "DNA का रहस्य 400,000", "description": DESC + "\n" + "\u0939" * 1700}) == ["the description is too long for YouTube"]      # BYTES, not characters: 1,700 Hindi letters are 5,100 bytes
    assert HR.sound("ja", src, {"title": "月面探査 400,000", "description": DESC}) == []                                                                  # R7 (TG12): a title led by kanji, no kana, is Japanese
    assert HR.sound("ja", src, {"title": "Phone 400,000", "description": DESC}) == ["the title is not written in Japanese"]

def test_his_line_and_a_cut_description_are_judged_on_what_was_sent(monkeypatch):
    line = "Cafe owners would keep it, 3 days a week."
    full = "Hook #Science " + "x " * 2300 + "#Late"                                                                      # a hashtag AFTER the 4000 the model is sent
    d = full + "\n\n" + MK.paragraph(line)
    seen = []
    _ask_with(monkeypatch, lambda x: {l: {"title": x["title"] + " " + l, "description": x["description"]} for l in x["langs"]}, seen)       # the model hands back what it was sent
    loc = HR.translate("Hook", d, langs=["es", "de"])
    assert 3990 <= len(seen[0]["description"]) <= 4000 and "The maker's answer" not in seen[0]["description"] and "#Late" not in seen[0]["description"]
    assert set(loc) == {"es", "de"}, loc                                                                                  # judged on the 4000 sent, not on the whole description
    for v in loc.values(): assert v["description"].endswith("\n\n" + MK.paragraph(line)) and v["description"].count(MK.paragraph(line)) == 1 and len(v["description"]) <= 4500

def test_the_byte_limit_judges_the_description_that_is_sent(monkeypatch):
    """F302d (R4 on the final text): his paragraph is put back AFTER sound(), so the 4,900-byte refusal is made again on what is really sent."""
    line = "Cafe owners would keep it, 3 days a week, and the rest of the town would pay for it with a small tax on every coffee."
    big ="é" * 2400                                                                                                 # 2,400 letters, 4,800 UTF-8 bytes: under the limit alone
    assert len(big.encode("utf-8")) == 4800 and len(MK.paragraph(line).encode("utf-8")) > 100
    assert HR.sound("es", {"title": "Hook", "description": "Hook."}, {"title": "Hook es", "description": big}) == []              # sound alone: 4,800 bytes may go
    _ask_with(monkeypatch, lambda x: {l: {"title": x["title"] + " " + l, "description": big if l == "es" else "Short."} for l in x["langs"]})
    assert set(HR.translate("Hook", "Hook.", langs=["es", "de"])) == {"es", "de"}                                        # no paragraph: both sent
    loc = HR.translate("Hook", "Hook.\n\n" + MK.paragraph(line), langs=["es", "de"])
    assert set(loc) == {"de"} and loc["de"]["description"].endswith("\n\n" + MK.paragraph(line)), loc                     # his paragraph pushes Spanish over 4,900 bytes: not sent; German goes
    assert all(len(v["description"].encode("utf-8")) <= HR.DESC_MAX_BYTES for v in loc.values())

def test_the_read_shows_the_translated_titles(tmp_path):
    vid = "FAKE_F302_" + tmp_path.name                                                                                    # one upload of this test alone: the stand-in keeps its files for the whole run
    PUB._fake_put("youtube", vid, sent={"snippet": {"title": "T", "description": "D", "tags": ["a"]}, "status": {"privacyStatus": "public"}})
    assert not PUB.yt_read(vid).get("localizations")                                                                       # before the write: none
    assert HR.apply(vid, {"es": {"title": "Titulo", "description": "d"}, "de": {"title": "Titel", "description": "d"}}) is True
    got = PUB.yt_read(vid)
    assert got["localizations"] == {"es": "Titulo", "de": "Titel"} and got["title"] == "T" and got["tags"] == ["a"]
    assert HR.apply(vid, {"fr": {"title": "Titre", "description": "d"}}) is True                                          # a later write keeps the earlier ones
    assert PUB.yt_read(vid)["localizations"] == {"es": "Titulo", "de": "Titel", "fr": "Titre"}
    assert PUB.yt_set_label(vid, True) and PUB.yt_read(vid)["localizations"]["fr"] == "Titre" and PUB.yt_read(vid)["ai"] is True      # another repair does not forget them

def test_the_real_read_asks_for_the_translations(monkeypatch):
    import requests
    asked = []
    class Rep:
        def json(s): return {"items": [{"snippet": {"title": "T", "defaultAudioLanguage": "en"}, "status": {"privacyStatus": "public"},
                                        "localizations": {"es": {"title": "Titulo", "description": "d"}, "de": None}}]}
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
    monkeypatch.setattr(requests, "get", lambda url, **k: asked.append(url) or Rep())
    got = PUB.yt_read("V7")
    assert "localizations" in asked[0].split("part=")[1].split("&")[0].split(",") and "processingDetails" in asked[0]
    assert got["localizations"] == {"es": "Titulo"} and got["audio_language"] == "en" and got["title"] == "T"      # moved by R8: a value that is not an object (None here) is skipped
    monkeypatch.setattr(requests, "get", lambda url, **k: type("R", (), {"json": lambda s: {"items": [{"snippet": {"title": "T"}}]}})())
    assert PUB.yt_read("V7")["localizations"] == {}                                                                         # none shown: none, never missing
    monkeypatch.setattr(requests, "get", lambda url, **k: type("R", (), {"json": lambda s: {"items": [{"snippet": {"title": "T"}, "localizations": {"fr": "oops", "ja": ["x"], "es": {"title": "Titulo"}}}]}})())
    got = PUB.yt_read("V7"); assert got["localizations"] == {"es": "Titulo"} and got["title"] == "T"                       # R8: one odd value never loses the whole read

# ------------------------------------------------------------------ steps 4-5: the release row, its receipt, its purse (a Short's own release, offline)
import os, datetime as dt
from whatifs import release as REL, costguard as CG, core
from tests.test_v12_release import _short, _recs, _rc, _row, NOW, H

def _localize_is(monkeypatch, answer=None):
    """Every call of the route `localize` is counted (prompts in the list returned); `answer` None = the stand-in answers, else its value (or its function of the prompt)."""
    seen = []; real = M_.ask
    def ask(*a, **k):
        if (a[0] if a else k.get("task")) != "localize": return real(*a, **k)
        seen.append(json.loads(a[2] if len(a) > 2 else k["prompt"]))
        return real(*a, **k) if answer is None else answer(seen[-1]) if callable(answer) else answer
    monkeypatch.setattr(M_, "ask", ask); return seen

def _loc_rows(vid=None): return [r for r in core.store().rows("Localizations") if vid is None or r.get("yt_id") == vid]
def _vid(sid): return _recs(sid)["youtube"]["native_id"]
def _drop(sid):
    try: os.remove(os.path.join(PUB._fake_drive(), sid + ".mp4"))
    except OSError: pass

def test_translations_is_a_row_code_sets_and_reads_back():
    assert REL.rows_of("youtube")[-1] == "translations" and "translations" not in REL.rows_of("youtube", "later")
    r = next(x for x in REL.SHEET if x[:2] == ("youtube", "translations"))
    assert r[2:4] == ("code", "read") and "SHORT_LOCALIZE_ON" in r[4] and REL.not_ours() == {"hand": 1, "once": 1}

def test_a_short_goes_out_translated_and_youtube_shows_it(monkeypatch, setting):
    seen = _localize_is(monkeypatch); _short(monkeypatch, setting, "SHF301"); sid = "SHF301"; vid = _vid(sid)
    assert _rc(sid, "youtube", "translations") == [REL.KEPT, "Hindi, Portuguese (Brazil), Spanish"] and len(seen) == 1       # the first 3 of the 6 languages, one call
    assert [(r["ok"], r["langs"], r["episode_id"]) for r in _loc_rows(vid)] == [("TRUE", "hi,es,pt", sid)]
    shown = PUB.yt_read(vid)["localizations"]; assert set(shown) == {"es", "pt", "hi"} and all(shown.values())
    ok, why = REL.report(sid); assert ok, why
    _drop(sid)

def test_switched_off_it_costs_nothing(monkeypatch, setting):
    setting("SHORT_LOCALIZE_ON", "FALSE"); seen = _localize_is(monkeypatch); _short(monkeypatch, setting, "SHF302"); sid = "SHF302"
    assert _rc(sid, "youtube", "translations")[0] == REL.OFF and not seen and not _loc_rows() and "localizations" not in PUB.yt_read(_vid(sid))
    ok, why = REL.report(sid); assert ok, why
    _drop(sid)

def test_a_refusal_is_told_and_never_called_kept(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"localize": True}; seen = _localize_is(monkeypatch); _short(monkeypatch, setting, "SHF303"); sid = "SHF303"; vid = _vid(sid)
    assert _rc(sid, "youtube", "translations")[0] == REL.REFUSED and [r["ok"] for r in _loc_rows(vid)] == ["REFUSED"] and len(seen) == 1
    ok, why = REL.report(sid); assert not ok and "translations" in why
    REL.short(sid, now=NOW + H); assert len(seen) == 1                                                                  # a second pass makes no model call
    assert REL._translations(vid, _row(sid), PUB.yt_read(vid), False, NOW + H)[0] == REL.REFUSED and len(seen) == 1      # nor does the receipt, asked again from the tab alone
    _drop(sid)

def test_a_short_is_paid_for_twice_at_most(monkeypatch, setting):
    seen = _localize_is(monkeypatch, {}); _short(monkeypatch, setting, "SHF304"); sid = "SHF304"; vid = _vid(sid)
    assert _rc(sid, "youtube", "translations")[0] == REL.WAITING and len(seen) == 1
    for k in range(1, 5): REL.short(sid, now=NOW + k * H)                                                               # five passes in all
    assert len(seen) == 2 and [r["ok"] for r in _loc_rows(vid)] == ["FALSE", "FALSE"]
    assert _rc(sid, "youtube", "translations")[0] == REL.SKIPPED and "2 tries" in _rc(sid, "youtube", "translations")[1]
    ok, why = REL.report(sid); assert ok, why
    _drop(sid)

def test_two_refusals_stop_the_paying(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"localize": True}; seen = _localize_is(monkeypatch)
    for k, sid in enumerate(("SHF305", "SHF306")): _short(monkeypatch, setting, sid, now=NOW + 48 * k * H, premise=f"What if the Moon left tonight, take {k}?")
    assert len(seen) == 2 and [r["ok"] for r in _loc_rows()] == ["REFUSED", "REFUSED"]
    t2 = NOW + 48 * H; _short(monkeypatch, setting, "SHF307", now=t2 + 48 * H, premise="What if the Moon left tonight, take 9?")
    assert _rc("SHF307", "youtube", "translations")[0] == REL.OFF and len(seen) == 2                                    # the third pays nothing
    vid, row = _vid("SHF307"), _row("SHF307"); got = PUB.yt_read(vid)
    assert REL._translations(vid, row, got, False, t2 + dt.timedelta(days=6))[0] == REL.OFF and len(seen) == 2          # six days after the newest refusal: still stopped
    assert _rc("SHF307", "youtube", "translations")[1] == "YouTube refused the last 2 translations: no translation was paid for this Short; it stays in English"      # R4: no promise of a retry
    PUB.FAKE_FAULTS.clear(); assert REL._translations(vid, row, got, False, t2 + dt.timedelta(days=8))[0] == REL.KEPT and len(seen) == 3      # eight days: it pays again
    for sid in ("SHF305", "SHF306", "SHF307"): _drop(sid)

def test_a_lost_translation_is_drift(monkeypatch, setting):
    real = PUB.yt_read
    def read(v):
        out = dict(real(v))
        if out: out["localizations"] = {l: t for l, t in (out.get("localizations") or {}).items() if l != "hi"}      # YouTube shows every language but Hindi
        return out
    seen = _localize_is(monkeypatch); monkeypatch.setattr(PUB, "yt_read", read); _short(monkeypatch, setting, "SHF308"); sid = "SHF308"
    rc = _rc(sid, "youtube", "translations"); assert rc[0] == REL.DRIFT and rc[1] == "YouTube shows no title in Hindi"
    vid = _vid(sid); REL.short(sid, now=NOW + H); assert len(seen) == 1 and len(_loc_rows(vid)) == 1 and _rc(sid, "youtube", "translations")[0] == REL.DRIFT      # TG2: the TRUE row is the memory: no second payment
    assert REL._translations(vid, _row(sid), PUB.yt_read(vid), False, NOW + H) == [REL.DRIFT, "YouTube shows no title in Hindi"] and len(seen) == 1 and len(_loc_rows(vid)) == 1      # the receipt asked again from the tab alone (a closed record is not passed again, so the pass alone proves nothing)
    ok, why = REL.report(sid); assert not ok and "translations DRIFT" in why
    _drop(sid)

def test_a_failure_is_not_a_refusal(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"localize_down": True}; seen = _localize_is(monkeypatch); _short(monkeypatch, setting, "SHF309"); sid = "SHF309"; vid = _vid(sid)
    assert _rc(sid, "youtube", "translations") == [REL.WAITING, "YouTube could not be asked: tried once more"] and len(seen) == 1
    REL.short(sid, now=NOW + H); assert _rc(sid, "youtube", "translations")[0] == REL.WAITING and len(seen) == 2
    REL.short(sid, now=NOW + 2 * H); rc = _rc(sid, "youtube", "translations"); assert len(seen) == 2                    # the purse of two ends it
    assert rc == [REL.DRIFT, "YouTube could not be asked after 2 tries: the translation was paid for; whether it went out is not known"]      # moved by R2: a Short YouTube never answered for is not "off"; moved by RULING_U3J J6: the words say what is known
    assert [r["ok"] for r in _loc_rows(vid)] == ["DOWN", "DOWN"]                                                       # no REFUSED row, no FALSE row
    ok, why = REL.report(sid); assert not ok and "translations DRIFT" in why                                           # the release sheet is red, and says why
    PUB.FAKE_FAULTS.clear(); _short(monkeypatch, setting, "SHF310", now=NOW + 48 * H, premise="What if the Moon left tonight, take 7?")
    assert _rc("SHF310", "youtube", "translations")[0] == REL.KEPT                                                      # the weekly stop was not tripped
    for sid in ("SHF309", "SHF310"): _drop(sid)

def test_the_translation_has_its_line(monkeypatch, setting):
    from whatifs import hours as HR_
    keys = lambda: [l["key"] for l in CG.lines("short", fmt="S1")]
    L = next(l for l in CG.lines("short", fmt="S1") if l["key"] == "short_localize")
    assert L["calls"] == {"text:localize": REL.PAID_MAX} and L["n"] == REL.PAID_MAX == 2 and L["inr"] == REL.PAID_MAX * core.S("SHORT_LOCALIZE_EST_INR", float) == 4.0 and L["stage"] == "ai_writing"      # moved by R10: a ceiling of the paid tries
    monkeypatch.setattr(REL, "PAID_MAX", 3); L3 = next(l for l in CG.lines("short", fmt="S1") if l["key"] == "short_localize"); assert L3["n"] == 3 and L3["calls"] == {"text:localize": 3}; monkeypatch.setattr(REL, "PAID_MAX", 2)      # the line follows the purse, never a figure of its own
    setting("SHORT_LOCALIZE_MAX", "0"); assert "short_localize" not in keys(); setting("SHORT_LOCALIZE_MAX", "3")        # no language: no line
    setting("SHORT_LOCALIZE_MAX", "-1"); assert HR_.short_langs() == [] and "short_localize" not in keys(); setting("SHORT_LOCALIZE_MAX", "3")      # TG11: a negative cell is no language, never "all but the last"
    setting("SHORT_LOCALIZE_ON", "FALSE"); assert "short_localize" not in keys()                                       # switched off: the line is gone
    monkeypatch.setattr(HR_, "short_langs", lambda sid=None: ["es"]); assert "short_localize" not in keys()           # the line obeys its own switch, whatever the languages say
    setting("SHORT_LOCALIZE_ON", "TRUE"); assert "short_localize" in keys()

# ------------------------------------------------------------------ the fix row F302c (RULING_U3H R1-R10)
def test_a_call_that_raises_is_one_of_the_two_tries(monkeypatch, setting):
    def boom(x): raise RuntimeError("all models failed for localize")
    seen = _localize_is(monkeypatch, boom); _short(monkeypatch, setting, "SHF311"); sid = "SHF311"; vid = _vid(sid)
    for k in range(1, 5): REL.short(sid, now=NOW + k * H)                                                                # five passes in all
    assert len(seen) == 2 and [r["ok"] for r in _loc_rows(vid)] == ["ERROR", "ERROR"]      # moved by RULING_U3J J1: a call that RAISED is a try told as what it is (was FALSE, FALSE)
    assert _rc(sid, "youtube", "translations") == [REL.DRIFT, "the translation call failed 2 times (all models failed for localize): the Short stays in English"]      # moved by RULING_U3J J1: DRIFT with the error words, never the green SKIPPED 'no translation that keeps the numbers'
    ok, why = REL.report(sid); assert not ok and "translations DRIFT" in why                                           # the release sheet is red, and says why
    _drop(sid)

def test_a_send_that_raises_is_one_of_the_two_tries(monkeypatch, setting):
    def boom(vid, loc): raise RuntimeError("the sign-in could not be renewed")
    seen = _localize_is(monkeypatch); monkeypatch.setattr(HR, "apply", boom); _short(monkeypatch, setting, "SHF316"); sid = "SHF316"; vid = _vid(sid)
    assert _rc(sid, "youtube", "translations")[0] == REL.WAITING and len(seen) == 1 and [r["ok"] for r in _loc_rows(vid)] == ["DOWN"]       # the paid call left its row; moved by F302d (R1/R2): a send that raised is a try YouTube could not be asked for, not a FALSE
    for k in range(1, 5): REL.short(sid, now=NOW + k * H)
    assert len(seen) == 2 and [r["ok"] for r in _loc_rows(vid)] == ["DOWN", "DOWN"]       # TG1: never more than the purse
    assert _rc(sid, "youtube", "translations") == [REL.DRIFT, "YouTube could not be asked after 2 tries: the translation was paid for; whether it went out is not known"]      # moved by F302d: not SKIPPED - the Short was never answered for; moved by RULING_U3J J6: the words say what is known
    ok, why = REL.report(sid); assert not ok and "translations DRIFT" in why                                           # the release sheet is red, and says why
    _drop(sid)

def test_a_row_that_cannot_be_written_is_told_and_waits(monkeypatch, setting):
    seen = _localize_is(monkeypatch); real = REL.store; row = {"id": "SHF317"}; got = {"title": TITLE, "description": DESC}
    class Down:
        def rows(s, tab): return real().rows(tab)
        def append(s, tab, rows): raise OSError("sheet down")
    monkeypatch.setattr(REL, "store", lambda: Down())
    rc = REL._translations("V_F302_ROW", row, got, False, NOW); assert rc == [REL.WAITING, REL._UNWRITTEN] and len(seen) == 1          # R1: the paid call, the row that failed: said, never silent
    monkeypatch.setattr(HR, "translate", lambda *a, **k: {}); rc = REL._translations("V_F302_ROW2", row, got, False, NOW); assert rc == [REL.WAITING, REL._UNWRITTEN]

def test_a_failed_translation_keeps_the_other_rows(monkeypatch, setting):
    def boom(*a, **k): raise RuntimeError("the model is down")
    monkeypatch.setattr(HR, "translate", boom); _short(monkeypatch, setting, "SHF318"); sid = "SHF318"        # TG8: a raise in the translation never costs the Short's other rows
    assert _rc(sid, "youtube", "translations")[0] == REL.WAITING and _rc(sid, "youtube", "playlist")[0] == REL.SENT and _rc(sid, "youtube", "thumbnail")[0] in (REL.SENT, REL.OFF)
    real = HR.short_langs; monkeypatch.setattr(HR, "short_langs", lambda sid=None: boom() if sid else real(sid)); _short(monkeypatch, setting, "SHF319", premise="What if the Moon left tonight, take 5?")
    assert _rc("SHF319", "youtube", "translations")[1].startswith("the translation could not be done") and _rc("SHF319", "youtube", "playlist")[0] == REL.SENT      # the net under the whole row
    for x in ("SHF318", "SHF319"): _drop(x)

def test_kept_names_the_languages_not_sent(monkeypatch, setting):
    hi = "\u0939\u093f\u0902\u0926\u0940 "
    seen = _localize_is(monkeypatch, lambda x: {l: {"title": f"[{l}] {hi if l == 'hi' else ''}{x['title']}", "description": x["description"]} for l in x["langs"] if l != "pt"})
    _short(monkeypatch, setting, "SHF312"); sid = "SHF312"
    assert _rc(sid, "youtube", "translations") == [REL.KEPT, "Hindi, Spanish (not sent: Portuguese (Brazil))"] and len(seen) == 1
    _drop(sid)

def test_a_dropped_language_is_named_not_drift(monkeypatch, setting):
    seen = _localize_is(monkeypatch, lambda x: {l: {"title": f"[{l}] {x['title']}", "description": x["description"]} for l in x["langs"]})       # Hindi in Latin letters: sound drops it
    _short(monkeypatch, setting, "SHF320"); sid = "SHF320"; vid = _vid(sid)
    assert _rc(sid, "youtube", "translations") == [REL.KEPT, "Portuguese (Brazil), Spanish (not sent: Hindi)"] and [(r["ok"], r["langs"]) for r in _loc_rows(vid)] == [("TRUE", "es,pt")]
    _drop(sid)

def test_an_unread_purse_or_upload_pays_nothing(monkeypatch, setting):
    seen = _localize_is(monkeypatch); real = REL.store
    monkeypatch.setattr(REL, "store", lambda: type("S", (), {"rows": lambda s, tab: (_ for _ in ()).throw(OSError("tab down"))})())
    rc = REL._translations("V9", {"id": "SHF313"}, {"title": TITLE, "description": DESC}, False, NOW); assert rc[0] == REL.WAITING and "could not be read" in rc[1] and not seen
    monkeypatch.setattr(REL, "store", real)
    assert REL._translations("V9", {"id": "SHF313"}, {}, False, NOW)[0] == REL.WAITING and not seen                      # R3: not late, not read: waits
    rc = REL._translations("V9", {"id": "SHF313"}, {}, True, NOW); assert rc[0] == REL.DRIFT and "never tried" in rc[1] and not seen and not _loc_rows("V9")      # late and never read: DRIFT, no call, no row
    assert REL._shown(["es"], ["es", "pt"], {}, False)[0] == REL.WAITING and REL._shown(["es"], ["es", "pt"], {}, True)[0] == REL.DRIFT

def test_a_failed_read_after_the_write_waits(monkeypatch, setting):
    seen = _localize_is(monkeypatch); monkeypatch.setattr(PUB, "yt_read", lambda v: {})
    rc = REL._translations("V_F302_TG5", {"id": "SHF314"}, {"title": TITLE, "description": DESC}, False, NOW)
    assert rc[0] == REL.WAITING and len(seen) == 1 and [r["ok"] for r in _loc_rows("V_F302_TG5")] == ["TRUE"]               # TG5: written, not yet read back: waits
    assert REL._translations("V_F302_TG5", {"id": "SHF314"}, {}, True, NOW + H)[0] == REL.DRIFT and len(seen) == 1         # late: DRIFT, and no second payment

def test_an_accepted_translation_resets_the_stop(monkeypatch, setting):
    for k, ok in ((3, "REFUSED"), (2, "TRUE"), (1, "REFUSED")):
        core.store().append("Localizations", [{"ts": core.iso(NOW - dt.timedelta(days=k)), "episode_id": f"X{k}", "yt_id": f"OTHER{k}", "langs": "es", "ok": ok}])
    seen = _localize_is(monkeypatch); _short(monkeypatch, setting, "SHF315"); sid = "SHF315"                               # TG7: refused, accepted, refused: the stop needs the newest TWO refused
    assert _rc(sid, "youtube", "translations")[0] == REL.KEPT and len(seen) == 1
    _drop(sid)

def test_tick_tries_a_long_video_again_after_could_not_be_asked(setting):
    st = core.store(); st.append("Episodes", [{"episode_id": "E9", "yt_id": "vTG9", "slot_et": "2099-01-01T15:00:00Z", "status": "SCHEDULED", "title": "A"}])
    PUB.FAKE_FAULTS["youtube"] = {"localize_down": True}
    assert HR.tick() is None and not [r for r in st.rows("Localizations") if r.get("yt_id") == "vTG9"]                    # R5 (TG9): YouTube could not be asked: no row
    PUB.FAKE_FAULTS.clear()
    assert HR.tick() is True and [r["ok"] for r in st.rows("Localizations") if r.get("yt_id") == "vTG9"] == ["TRUE"]       # the next tick asks again

# ------------------------------------------------------------------ the last fix row F302e (RULING_U3J J1-J5)
def _good(x):
    hi = "\u0939\u093f\u0902\u0926\u0940 "
    return {l: {"title": f"[{l}] {hi if l == 'hi' else ''}{x['title']}", "description": x["description"]} for l in x["langs"]}

def test_a_budget_cap_raise_is_no_try_and_no_row(monkeypatch, setting):
    """J1: a raise that starts "monthly budget cap reached" stopped the call before it was made: WAITING, no row, nothing paid - and the Short is translated when the cap lifts."""
    state = {"cap": True}
    def answer(x):
        if state["cap"]: raise RuntimeError("monthly budget cap reached; no new paid model calls will be started")
        return _good(x)
    seen = _localize_is(monkeypatch, answer); _short(monkeypatch, setting, "SHF321"); sid = "SHF321"; vid = _vid(sid)
    for k in range(1, 5): REL.short(sid, now=NOW + k * H)                                                                # five passes in all
    rc = _rc(sid, "youtube", "translations")
    assert rc[0] == REL.WAITING and "monthly budget cap is reached" in rc[1] and len(seen) == 5 and not _loc_rows(vid)      # asked each pass (the cap may lift), never a row, never SKIPPED
    state["cap"] = False; REL.short(sid, now=NOW + 5 * H)
    assert _rc(sid, "youtube", "translations")[0] == REL.KEPT and [r["ok"] for r in _loc_rows(vid)] == ["TRUE"] and len(seen) == 6      # the cap lifted: the Short is translated, one row
    _drop(sid)

def test_a_false_and_an_error_make_a_drift_with_the_error_words(monkeypatch, setting):
    """J1: any ERROR row at the cap is DRIFT (red sheet), the scrubbed error cut at 80 characters; a FALSE beside it changes nothing."""
    n = {"k": 0}; boom = "all models failed for localize: " + "x" * 200
    def answer(x):
        n["k"] += 1
        if n["k"] == 1: return {}                                                                                       # the first try: an answer with nothing that may be sent (FALSE)
        raise RuntimeError(boom)                                                                                          # the second: the call RAISED (ERROR)
    seen = _localize_is(monkeypatch, answer); _short(monkeypatch, setting, "SHF322"); sid = "SHF322"; vid = _vid(sid)
    for k in range(1, 5): REL.short(sid, now=NOW + k * H)
    assert len(seen) == 2 and [r["ok"] for r in _loc_rows(vid)] == ["FALSE", "ERROR"]
    assert _rc(sid, "youtube", "translations") == [REL.DRIFT, f"the translation call failed 1 time ({boom[:80]}): the Short stays in English"]
    ok, why = REL.report(sid); assert not ok and "translations DRIFT" in why
    _drop(sid)

def test_a_false_and_a_down_make_a_drift_not_a_skip(monkeypatch, setting):
    """J5 (TG G2): one FALSE try and one DOWN try at the cap: DRIFT with the J6 words (any DOWN decides), never the green SKIPPED."""
    n = {"k": 0}
    def answer(x):
        n["k"] += 1
        return {} if n["k"] == 1 else _good(x)                                                                           # the first try gives nothing (FALSE), the second is sound
    PUB.FAKE_FAULTS["youtube"] = {"localize_down": True}; seen = _localize_is(monkeypatch, answer); _short(monkeypatch, setting, "SHF323"); sid = "SHF323"; vid = _vid(sid)
    for k in range(1, 5): REL.short(sid, now=NOW + k * H)
    assert len(seen) == 2 and [r["ok"] for r in _loc_rows(vid)] == ["FALSE", "DOWN"]
    assert _rc(sid, "youtube", "translations") == [REL.DRIFT, "YouTube could not be asked after 2 tries: the translation was paid for; whether it went out is not known"]
    ok, why = REL.report(sid); assert not ok and "translations DRIFT" in why
    _drop(sid)

def test_a_lane_asked_twice_never_leaves_a_short_untranslated(monkeypatch, setting):
    """J2 (CR-U3J F4): held_out reads False at the lane check, then True inside short_langs(id): the Short is translated, never 'no language is set' under a final green OFF."""
    seen = _localize_is(monkeypatch); answers = iter([False, True, True, True])
    monkeypatch.setattr(HR, "held_out", lambda sid: next(answers))
    rc = REL._translations("V_F314_TWICE", {"id": "SHF319b"}, {"title": TITLE, "description": DESC}, False, NOW)
    assert rc[0] != REL.OFF and len(seen) == 1 and [r["ok"] for r in _loc_rows("V_F314_TWICE")] == ["TRUE"]

def test_a_second_read_that_fails_pays_nothing(monkeypatch, setting):
    """J3 (CR-U3J F1, TG G1): the Short's own rows (two FALSE) are read, then the read of every Short's rows fails - nothing paid, nothing written (the guard that keeps PAID_MAX)."""
    seen = _localize_is(monkeypatch); n = {"rows": 0}
    two = [{"ts": core.iso(NOW), "episode_id": "SHF313b", "yt_id": "V9b", "langs": "", "ok": "FALSE"}] * 2
    class _Once:
        def rows(self, tab):
            n["rows"] += 1
            if n["rows"] > 1: raise OSError("tab down")
            return list(two)
        def append(self, tab, rows): raise AssertionError("nothing may be written")
    monkeypatch.setattr(REL, "store", lambda: _Once())
    rc = REL._translations("V9b", {"id": "SHF313b"}, {"title": TITLE, "description": DESC}, False, NOW)
    assert rc == [REL.WAITING, "tab Localizations could not be read: nothing is paid for until it can"] and not seen and n["rows"] == 2
