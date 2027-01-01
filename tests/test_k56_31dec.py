"""K56 (31 Dec 2026): every wrong or stale word a viewer or the owner sees, one test a point. Offline, made-up films only."""
import datetime as dt, json, os, re
import pytest
from whatifs import carousel as CAR, caretaker as CT, clickrules as CK, comicfilm as CF, core, dash as DS, digests as DG, launch as LA, makingof as MK, notify as NT, preflight as PF_, publicdoor as DOOR
from whatifs import release as REL, scenecut as SC, seo as SEO, setplan as SPL, sheets as SH, steward as STW, storyshort as STY, unwatched as U
from whatifs.core import now_utc, iso
from tests.test_sellerprices_29dec import seller, anth_page, look, MON, NEXT_MON      # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = dt.timedelta(days=1)


def src(path): return open(os.path.join(ROOT, path), encoding="utf-8").read()


@pytest.fixture
def now_live(setting):
    """The settings the films we make now are made under."""
    for k in ("STORY_ON", "COMIC_ON", "PAINTED_ON", "PAINT_FLOW_ON", "PAINT_ALIVE_ON"): setting(k, "TRUE")


@pytest.fixture
def mails(monkeypatch):
    got = []
    monkeypatch.setattr(NT, "send", lambda kind, text="", buttons=(), *a, **k: got.append((kind, str(text), list(k.get("buttons", buttons) or []))) or "a1")
    monkeypatch.setattr(NT, "mail", lambda kind, subject, *a, **k: got.append((kind, str(k.get("html") or ""), list(k.get("buttons") or []))) or "a1")
    return got


def film(fid, days_ago, status="POSTED", hour=None, title="What If You Stopped The Rain"):
    core.store().append("Specials", [{"ts": iso(now_utc() - days_ago * DAY), "id": fid, "kind": "setfilm", "format": "comic", "title": title, "status": status, "yt_id": "yt_" + fid, "premise": "to be seen", "sec": 500}])
    if hour is not None: CF._try(fid, {"at": iso(now_utc() + hour * DAY)}, now_utc())


REC = {"id": "A", "title": "What If You Stopped The Rain", "wish": "to be seen", "chapters": [(0, "Start")]}


def test_01_the_next_film_named_under_a_film_is_public_now(now_live):
    film("A", 9, hour=-9); film("HIDDEN", 7, status="PRIVATE (the desk looks at it and opens it)"); film("LATER", 6, hour=5); film("PUBLIC", 5, hour=-4); film("NEWER", 3, hour=-2)
    desc, _tags = CF._words(next(r for r in core.store().rows("Specials") if r["id"] == "A"), REC)
    assert "The next film: https://www.youtube.com/watch?v=yt_PUBLIC" in desc and "yt_HIDDEN" not in desc and "yt_LATER" not in desc
    core.store().replace("Specials", [r for r in core.store().rows("Specials") if r["id"] not in ("PUBLIC", "NEWER")])
    assert "The next film" not in CF._words(next(r for r in core.store().rows("Specials") if r["id"] == "A"), REC)[0]


def test_02_the_first_comment_promises_only_a_film_with_a_public_hour(now_live, monkeypatch):
    monkeypatch.setattr(CF, "dare_of", lambda fid: {"claim": "You would run.", "ask": "Run or stay?"}); monkeypatch.setattr(CF, "current", lambda: None); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [None] if y]); monkeypatch.setattr(CF, "_ready", lambda: [])
    film("A", 9, hour=-9); film("MADE", 2, status=DOOR.NO_VERDICT)
    core.store().update("Specials", "id", "MADE", {"yt_id": ""})
    assert CF.coming_ask("A") == {}
    CF._try("MADE", {"at": iso(now_utc() + 2 * DAY)}, now_utc())
    assert CF.coming_ask("A")["film"] == "MADE"


def test_03_a_cover_with_nothing_to_say_takes_its_own_films_words():
    title = "What If You Stopped The Rain"; lines = [{"say": "It falls.", "who": "ada"}]
    assert not hasattr(CK, "SPARE_WORDS") and CK._words_of(lines, [0.0], title, "", []) == ""
    order, _ = CK.mend_order(None, lines, {"words": [{"w": "It", "t0": 0.0, "t1": 1.0}], "lines": [{"first": 0, "last": 0}]}, {"ada", "ben"}, title)
    assert order["a"]["words"] == CF._title_words(title).upper() != "" and order["a"]["words"] != "NOT AGAIN"


def test_04_a_shorts_own_hook_keeps_who_does_it():
    assert "SHE" in SC.cover_words("She can fly now").split()
    assert SC.cover_words("What If You Could Stop The Rain") == "STOP THE RAIN" and not SC.cover_words("What happens when time stops").startswith("WHAT")


def test_05_the_weekly_question_is_of_the_film_we_make_next_and_reads_as_english(now_live):
    core.store().append("Episodes", [{"episode_id": "EP1", "premise": "What happens if the sun went out", "slot_et": iso(now_utc() + 3 * DAY), "status": "PLANNED"}])
    SPL._row(CF.IDEA, "CI1", now_utc(), title="What Happens If You Never Sleep", json=json.dumps({"title": "What Happens If You Never Sleep", "state": "waiting", "pitch": "You never sleep again."}))
    assert DG.community_post().endswith("\nWhat would you do first if you never sleep?"), DG.community_post()
    core.store().replace("Stories", [])
    SPL._row(CF.IDEA, "CI2", now_utc(), title="What If You Woke Up On Mars", json=json.dumps({"title": "What If You Woke Up On Mars", "state": "waiting", "pitch": "One morning you wake up on Mars."}))
    assert DG.community_post().endswith("\nWhat would you do first if you woke up on Mars?"), DG.community_post()


def test_06_no_old_case_files_row_goes_out_beside_the_stories(now_live, setting, monkeypatch):
    from whatifs import meta_keys as MKY, publish as PUB
    setting("CAROUSEL_ON", "TRUE"); monkeypatch.setattr(PUB, "meta_ready", lambda: True); monkeypatch.setattr(MKY, "dead", lambda *a: False); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    core.store().append("Carousels", [{"ts": iso(), "episode_id": "EP1", "status": "READY", "files": "f", "caption": "'s trial"}])
    assert CAR.post("EP1") is None and CAR.resume() is None and core.store().rows("Carousels")[0]["status"] == "READY"


@pytest.mark.parametrize("title", ["What If You Fly!", "What If You Fly.", "What If You Fly?", "What If You Fly"])
@pytest.mark.parametrize("wish", ["to be heard", "To fly.", "a kettle that flies", "a man wants a quiet cup of tea.", "What if your shadow talked?", "the sea obeys!"])
def test_07_the_words_under_a_film_read_as_english(title, wish):
    text = CF.under_words({"id": "A", "title": title, "wish": wish})["description"]
    assert not re.search(r"\?\.|\.!|!\?|\?\?|!\.|\.\?", text) and "One wish starts it" not in text, text
    assert re.search(r"It starts with a wish to |The wish behind it: \"", text), text


def test_08_the_search_words_and_captions_say_our_own_and_a_title_once():
    rx = next(rx for name, rx, _a in SEO.PLAYLISTS if "girlfriend" in name)
    assert re.search(rx, "what if your girlfriend could fly") and not re.search(rx, "what if your wife could fly")
    assert "survival story animated" not in SEO.KEYWORD_PHRASES
    row = {"id": "S1", "slate": "story:x", "title": "What If You Stopped The Rain", "script": ""}
    assert REL.texts(row)["facebook"]["description"].count("What If You Stopped The Rain") == 1
    assert REL.texts(row)["instagram"]["caption"].count("What If You Stopped The Rain") == 1


def test_09_the_typed_sentences_are_one_natural_sentence_each():
    rows = {r["twin"]: r["frames"] for r in SEO.stock()}
    said = [f for frames in rows.values() for f in frames]
    assert not [f for f in said if "No one can promise you how to" in f or "People search how to" in f or "study effectively" in f]
    for twin in ("how to know if someone has a crush on you", "how to know if someone likes you", "how do you know if he loves you", "what does it feel like to be in love", "can you live forever",
                 "how to get superpowers", "how to lucid dream", "how to be smarter", "how to fall asleep fast", "how to stop overthinking", "how to get rich"):
        for f in rows[twin]: assert len(re.findall(r"[.?!](?:\s|$)", f)) == 1 and f.lower().count(twin) == 1, f


def test_10_the_making_of_says_what_is_true():
    said = MK.words_of("To be heard", ())
    words = " ".join(x for v in said.values() for x in v)
    assert "this idea: to be heard." in words and "People decide" not in words + MK.description({}) and "AI tools" in MK.description(said) and "checked before it goes out" in MK.description(said)
    title = MK.title_of("What If Every Single Door In Your Whole Old Town Suddenly Opened Into The Very Same Quiet Room At Night", ())
    assert title.startswith('How we made "What If') and title.endswith('"') and len(title) <= 100 and "At Night" not in title


def test_11_no_whole_day_film_calls_itself_a_short():
    assert "#shorts" not in src("whatifs/data/hand_films.json").lower()


def test_12_what_stops_is_said_in_one_place_from_the_live_settings(now_live, setting):
    setting("SHORT_VOICE_D", "voice_el_v4|Darian"); setting("PAINT_SHEET_KIND", "pic_google_wide2k")
    assert "voice" in STW.what_stops("fal", names=True) and "painted pages" in STW.what_stops("google", names=True) and "painted pages" not in STW.what_stops("fal", names=True)
    setting("PAINT_SHEET_KIND", "pic_gpt_wide"); setting("SHORT_VOICE_D", "voice_google|Kore")
    assert "painted pages" in STW.what_stops("fal", names=True) and "voice" in STW.what_stops("google", names=True)
    assert STW.effect("fal") == STW.what_stops("fal") and STW.what_stops("fal").startswith("No new ")
    assert not hasattr(STW, "_EFFECT") and all(v[1] == "" for v in DS.RECHARGE.values())
    assert STW.what_stops("google", names=True) in DOOR.GOOGLE_LINE.format(left=1, need=2, url="u", what=STW.what_stops("google", names=True))
    for f in ("whatifs/publicdoor.py", "whatifs/manage.py", "whatifs/org/finance.py", "whatifs/dash.py"): assert "what_stops(" in src(f), f


def test_13_he_types_the_paid_balance_without_the_free_credit(mails, monkeypatch, setting):
    from whatifs.org import finance as FIN
    now = dt.datetime(2027, 1, 5, 9, tzinfo=dt.timezone.utc)
    monkeypatch.setattr(FIN, "lines", lambda now=None: [{"from": "2026-12-01"}]); monkeypatch.setattr(FIN, "free_until", lambda now=None: "2027-01-08")
    monkeypatch.setattr(U, "bought_usd", lambda: 0.0); monkeypatch.setattr(U, "month_need_usd", lambda: 20); monkeypatch.setattr(U, "long_planned", lambda: 4); monkeypatch.setattr(U, "month_films", lambda: 9)
    U.claude_card(now)
    assert "type the paid balance the page shows, without the free credit" in mails[-1][1] and "only what you bought" not in mails[-1][1]


def test_14_no_dead_undo_button():
    page = src("mission_control/mission_control.html")
    assert "data-undo" not in page and "Undo the last change" not in page and "Undo is under Controls" not in page


def test_15_no_card_asks_him_to_discuss_what_nothing_answers(mails, setting):
    for f in ("whatifs/steward.py", "whatifs/caretaker.py", "whatifs/facts_watch.py", "whatifs/drift.py"):
        assert "(Discuss)" not in src(f) and '("Discuss"' not in src(f), f
    assert "<a href" not in src("whatifs/facts_watch.py")
    STW.switch("hero", {"id": "maker/new-clip", "usd": 0.1}, "the old one retired")
    assert mails and "Discuss" not in mails[-1][1] and [b[0] for b in mails[-1][2]] == ["OK"]


def test_16_the_upload_lock_speaks_of_settled_controls(mails):
    LA.lock_detected("vid1", ["privacy came back private"])
    said = next(t for k, t, _b in mails if k == "uploads_private")
    assert "Settled, Controls" in said and "audit" not in said.lower() and "More," not in said
    page = src("mission_control/mission_control.html")
    lock = next(l for l in page.splitlines() if 'tg("upload_lock"' in l)
    assert "audit" not in lock and "switches off by itself" in lock


def test_17_a_price_fall_means_more_films(seller):
    look(MON); seller["anth"] = anth_page(opus=(3.0, 15.0, 3.75, 6.0, .15))
    said = [look(NEXT_MON, NEXT_MON), look(NEXT_MON + 7 * DAY, NEXT_MON + 7 * DAY)]
    said = [s for s in said if s]
    assert said and "may make more films" in said[0], said


def test_18_the_money_tab_names_moving_scenes_and_true_modes(now_live):
    core.store().append("Cost_Log", [{"ts": iso(), "episode_id": "A", "item": "clip_omni_wide_5s", "role": "", "inr": 40}, {"ts": iso(), "episode_id": "A", "item": "x", "role": "faces", "inr": 0},
                                     {"ts": iso(), "episode_id": "A", "item": "y", "role": "shorts_lab", "inr": 0}])
    money = DS._money(); labels = [x["label"] for x in money["lines"]]
    assert "Moving scenes" in labels and not {"Kling clips", "Faces", "Shorts Lab"} & set(labels)
    text = " ".join(m["text"] for m in money["modes"])
    assert "long films" in text and "Shorts Lab" not in text and "long videos" not in text


def test_19_the_old_judge_line_is_silent_while_stories_are_made(now_live, setting):
    setting("STAGE1_FORM_D_ON", "TRUE")
    assert DS._judge_line() == ""


def test_20_the_advisor_counts_the_long_films_and_gives_no_old_advice(now_live, mails, monkeypatch):
    from whatifs import governor as G, shown as SHOWN
    monkeypatch.setattr(G, "own_spend_inr", lambda *a: 900.0); monkeypatch.setattr(SHOWN, "long_films", lambda now=None: [({"id": "A"}, now_utc()), ({"id": "B"}, now_utc())])
    core.store().append("Slop_Scores", [{"slop": 99}] * 3)
    core.store().append("Specials", [{"id": f"s{i}", "views_7d": v} for i, v in enumerate((900, 900, 900, 10, 10))])
    CT.advisor()
    text = mails[-1][1]
    assert "about Rs 450 per long film" in text and "Lab" not in text and "special" not in text and [b[0] for b in mails[-1][2]] == ["OK"]


def test_21_no_character_sheet_mail_while_stories_are_made(now_live, mails, setting):
    setting("SHEETS_DEFAULT_LOCK_H", "1"); setting("CHARACTER_THEATER_ON", "FALSE")
    core.store().append("Character_Sheets", [{"ts": iso(now_utc() - 2 * DAY), "character": "ada", "expression": "smug", "hash": "h1", "file": "drive:x", "status": "DRAFT"}])
    assert SH.auto_lock() == 1 and not [k for k, _t, _b in mails if k.startswith("sheets")]
    assert "if made and not STY.on()" in src("whatifs/sheets.py")


def test_22_every_row_title_fits_whatsapp():
    assert not {k: v for k, v in NT.NAMES.items() if len(v) > 24}


def test_23_the_old_words_that_were_live_are_gone(now_live, mails, setting):
    from whatifs import manage as MG
    setting("UPLOAD_LOCK", "on"); MG.audit_nudge([{"episode_id": "E1", "yt_id": "v1"}]); assert not mails, mails
    assert "Kokoro" not in src("whatifs/org/finance.py") and "Kokoro will voice" not in src("whatifs/preflight.py") and "next episode (not written yet)" not in src("whatifs/dash.py")
    assert "seen and not STY.on()" in src("whatifs/drift.py")
