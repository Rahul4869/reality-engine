"""28 December 2026: one optional Studio card a public drawn long film (end screen A/B Testing, own comment), his taps, and the old name gone. Offline, WI_FAKE=1."""
import datetime as dt, json, os

import pytest, time_machine

from whatifs import core, hdgate as HG, notify as NT, packaging as PK, publish as PUB, clickrules as CK, setfilm as SF, seo as SEO, shortslab as SL

NOW = dt.datetime(2026, 12, 28, 9, 0, tzinfo=dt.timezone.utc)
H = lambda h: dt.timedelta(hours=h)
FID, VID, TITLE = "F28", "vidF28", "What If You Could Stop The Kettle"


@pytest.fixture(autouse=True)
def _clock():
    with time_machine.travel(NOW):
        PUB.FAKE_FAULTS.clear()
        yield
        PUB.FAKE_FAULTS.clear()


@pytest.fixture
def film(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    setting("NATIVE_TEST_REMINDER_ON", "TRUE")
    setting("CLICK_RULES_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "public"})
    monkeypatch.setattr(PUB, "yt_playlist", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "yt_status", lambda v: "public")
    put = []
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda vid, path: put.append((vid, os.path.basename(path))) or True)
    state = {"covers": ("cover1.jpg", "cover2.jpg")}
    def back(p, wd, *what):
        for n in os.listdir(wd):
            try: os.remove(os.path.join(wd, n))
            except OSError: pass
        for n in state["covers"]:
            with open(os.path.join(wd, n), "wb") as f: f.write(b"x")
        return {"covers"}
    monkeypatch.setattr(SF, "_back", back)
    core.store().append("Specials", [{"ts": core.iso(NOW - H(2)), "id": FID, "kind": "setfilm", "format": "comic", "title": TITLE, "status": "POSTED", "yt_id": VID}])
    CK.posted(FID, VID, NOW - H(5))
    return {"covers": state, "put": put}


def cards(kind):
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


def test_a_public_film_with_both_covers_gets_one_optional_studio_card(film, setting):
    setting("PHONE_SHAPE_ON", "TRUE")
    HG.film_cards(NOW)
    CK.after_posting(NOW)
    c, = cards("end_screen")
    assert cards("ab_ready") == [] and c["dedupe_key"] == f"end_screen|{FID}"
    t = c["text"]
    assert "Optional" in t and "about two minutes" in t and f"https://studio.youtube.com/video/{VID}/edit" in t
    assert "1. Add an end screen" in t and all(x in t for x in ("best for viewer", SEO.LONG_LIST[0], "Subscribe")) and "next film" not in t      # 1 Jan 2027: three choices that keep themselves up to date, never one fixed film
    assert "2. " in t and "A/B Testing" in t and "add these thumbnails: https://drive.google.com/file/d/" in t and t.count("/view") == 2 and "cover" not in t.lower() and "picture" not in t.lower()
    assert "if A/B Testing is not shown there yet, leave it out" in t
    assert "3. Pin the channel's own comment if there is one." in t
    assert "All done" in t and "Only the end screen" in t and "Doing nothing is fine" in t
    assert "Test & Compare" not in t and "Test and Compare" not in t
    assert json.loads(c["buttons"]) == [["All done", f"NATIVETEST {FID}"], ["Only the end screen", "DONE"]]
    assert c["default_action"] and "without an end screen" in c["default_action"]
    assert NT.optional(c) and all(x in NT.phone(c) for x in ("1. Add an end screen", "2. ", "3. Pin", "Doing nothing is fine"))
    HG.film_cards(NOW + H(1)); CK.after_posting(NOW + H(1))
    assert len(cards("end_screen")) == 1 and cards("ab_ready") == []


def test_all_done_closes_the_end_screen_and_marks_youtubes_own_test(film):
    HG.film_cards(NOW)
    c, = cards("end_screen")
    all_done = json.loads(c["buttons"])[0][1]
    NT.answer(c["id"], all_done)
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == c["id"])
    assert row["status"] == "ANSWERED" and row["answer"] == all_done
    assert CK.row(FID).get("own_test") is True and CK.row(FID).get("own_test_at")
    assert FID in SL._done_sets(core.store(), "linkpack|2026-W53")[0]
    core.store().append("Reach", [{"key": f"2026-12-2{d}|{VID}", "date": f"2026-12-2{d}", "video_id": VID, "impressions": 400, "ctr": 0.015} for d in (4, 5)])
    assert CK.after_posting(NOW + H(60)) == [] and CK.after_posting(NOW + dt.timedelta(days=13)) == [] and film["put"] == [], "his test keeps the cover for 14 days"
    assert CK.after_posting(NOW + dt.timedelta(days=14, hours=1)) == [] and film["put"] == [] and CK.row(FID)["swap"] == {"step": "done", "kept": "YouTube's own test"}


def test_only_the_end_screen_closes_without_marking_a_test(film):
    HG.film_cards(NOW)
    c, = cards("end_screen")
    only = json.loads(c["buttons"])[1][1]
    NT.answer(c["id"], only)
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == c["id"])
    assert row["status"] == "ANSWERED" and row["answer"] == only
    assert not CK.row(FID).get("own_test") and not CK.row(FID).get("own_test_at")
    assert FID in SL._done_sets(core.store(), "linkpack|2026-W53")[0]


@pytest.mark.parametrize("case", ["one cover", "switch off"])
def test_without_both_covers_or_the_switch_the_end_screen_card_stays_as_today(film, setting, case):
    if case == "one cover": film["covers"]["covers"] = ("cover1.jpg",)
    else: setting("NATIVE_TEST_REMINDER_ON", "FALSE")
    HG.film_cards(NOW); CK.after_posting(NOW)
    c, = cards("end_screen")
    assert "about 30 seconds" in c["text"] and "A/B Testing" not in c["text"]
    assert json.loads(c["buttons"]) == [["Done", "DONE"]]
    assert cards("ab_ready") == []


def test_an_old_end_screen_card_does_not_silence_the_separate_test_card_when_covers_are_kept(film):
    film["covers"]["covers"] = ("cover1.jpg",)
    HG.film_cards(NOW)
    assert cards("ab_ready") == []
    film["covers"]["covers"] = ("cover1.jpg", "cover2.jpg")
    CK.after_posting(NOW)
    c, = cards("ab_ready")
    assert "A/B Testing" in c["text"] and "Test & Compare" not in c["text"]
    assert "Tap 'I started it', else the pipeline may change the thumbnail later and that ends YouTube's test." in c["text"]


def test_owner_read_test_words_are_current_everywhere(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("NATIVE_TEST_REMINDER_ON", "TRUE")
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    now = NOW
    st = core.store()
    st.append("Episodes", [{"episode_id": "EP28", "yt_id": "vid28", "slot_et": core.iso(now - dt.timedelta(days=1)), "status": "LIVE", "title": "A Film"}])
    st.append("Packaging_Tests", [{"episode_id": "EP28", "yt_id": "vid28", "variant": k, "title": f"T {k}", "thumb_file": ""} for k in "AB"])
    assert PK.ab_ready(now) == 1
    c, = cards("ab_ready")
    assert "A/B Testing" in c["text"] and "Test & Compare" not in c["text"]
    setting("ANTI_MYTH_ON", "TRUE")
    mark = {"pkg_check": json.dumps({"action": "native test: YouTube A/B Testing", "at": core.iso(now)})}
    ok, why = PK.may_edit(mark, now)
    assert not ok and "A/B Testing" in why and "Test & Compare" not in why
