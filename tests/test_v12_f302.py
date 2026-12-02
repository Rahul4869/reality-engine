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
