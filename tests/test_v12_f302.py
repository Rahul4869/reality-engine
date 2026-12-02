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
                        "thumbnails": {"default": {"url": "u"}}, "channelTitle": "Reality on Trial", "tags": ["a", "b", "c"], "categoryId": "28",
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
    assert HR.sound("es", src, {"title": "x", "description": DESC.replace("https://example.org/phone", "www.other.example/a")}) == ["the title's numbers changed", "a link was added"]

def test_his_line_and_a_cut_description_are_judged_on_what_was_sent(monkeypatch):
    line = "Cafe owners would keep it, 3 days a week."
    full = "Hook #Science " + "x" * 4600 + " #Late"                                                                      # a hashtag AFTER the 4000 the model is sent
    d = full + "\n\n" + MK.paragraph(line)
    seen = []
    _ask_with(monkeypatch, lambda x: {l: {"title": x["title"] + " " + l, "description": x["description"]} for l in x["langs"]}, seen)       # the model hands back what it was sent
    loc = HR.translate("Hook", d, langs=["es", "de"])
    assert len(seen[0]["description"]) == 4000 and "The maker's answer" not in seen[0]["description"] and "#Late" not in seen[0]["description"]
    assert set(loc) == {"es", "de"}, loc                                                                                  # judged on the 4000 sent, not on the whole description
    for v in loc.values(): assert v["description"].endswith("\n\n" + MK.paragraph(line)) and v["description"].count(MK.paragraph(line)) == 1 and len(v["description"]) <= 4500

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
    assert got["localizations"] == {"es": "Titulo", "de": None} and got["audio_language"] == "en" and got["title"] == "T"
    monkeypatch.setattr(requests, "get", lambda url, **k: type("R", (), {"json": lambda s: {"items": [{"snippet": {"title": "T"}}]}})())
    assert PUB.yt_read("V7")["localizations"] == {}                                                                         # none shown: none, never missing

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
    PUB.FAKE_FAULTS.clear(); assert REL._translations(vid, row, got, False, t2 + dt.timedelta(days=8))[0] == REL.KEPT and len(seen) == 3      # eight days: it pays again
    for sid in ("SHF305", "SHF306", "SHF307"): _drop(sid)

def test_a_lost_translation_is_drift(monkeypatch, setting):
    real = PUB.yt_read
    def read(v):
        out = dict(real(v))
        if out: out["localizations"] = {l: t for l, t in (out.get("localizations") or {}).items() if l != "hi"}      # YouTube shows every language but Hindi
        return out
    monkeypatch.setattr(PUB, "yt_read", read); _short(monkeypatch, setting, "SHF308"); sid = "SHF308"
    rc = _rc(sid, "youtube", "translations"); assert rc[0] == REL.DRIFT and rc[1] == "YouTube shows no title in Hindi"
    ok, why = REL.report(sid); assert not ok and "translations DRIFT" in why
    _drop(sid)

def test_a_failure_is_not_a_refusal(monkeypatch, setting):
    PUB.FAKE_FAULTS["youtube"] = {"localize_down": True}; seen = _localize_is(monkeypatch); _short(monkeypatch, setting, "SHF309"); sid = "SHF309"; vid = _vid(sid)
    assert _rc(sid, "youtube", "translations") == [REL.WAITING, "YouTube could not be asked: tried once more"] and len(seen) == 1
    REL.short(sid, now=NOW + H); assert _rc(sid, "youtube", "translations")[0] == REL.WAITING and len(seen) == 2
    REL.short(sid, now=NOW + 2 * H); assert _rc(sid, "youtube", "translations")[0] == REL.SKIPPED and len(seen) == 2    # the purse of two ends it
    assert [r["ok"] for r in _loc_rows(vid)] == ["FALSE", "FALSE"]                                                     # no REFUSED row
    PUB.FAKE_FAULTS.clear(); _short(monkeypatch, setting, "SHF310", now=NOW + 48 * H, premise="What if the Moon left tonight, take 7?")
    assert _rc("SHF310", "youtube", "translations")[0] == REL.KEPT                                                      # the weekly stop was not tripped
    for sid in ("SHF309", "SHF310"): _drop(sid)

def test_the_translation_has_its_line(monkeypatch, setting):
    from whatifs import hours as HR_
    keys = lambda: [l["key"] for l in CG.lines("short", fmt="S1")]
    L = next(l for l in CG.lines("short", fmt="S1") if l["key"] == "short_localize")
    assert L["calls"] == {"text:localize": 1} and L["inr"] == core.S("SHORT_LOCALIZE_EST_INR", float) == 2.0 and L["stage"] == "ai_writing"
    setting("SHORT_LOCALIZE_MAX", "0"); assert "short_localize" not in keys(); setting("SHORT_LOCALIZE_MAX", "3")        # no language: no line
    setting("SHORT_LOCALIZE_ON", "FALSE"); assert "short_localize" not in keys()                                       # switched off: the line is gone
    monkeypatch.setattr(HR_, "short_langs", lambda sid=None: ["es"]); assert "short_localize" not in keys()           # the line obeys its own switch, whatever the languages say
    setting("SHORT_LOCALIZE_ON", "TRUE"); assert "short_localize" in keys()
