"""JOB K45 4: a drawn long film of tab Specials gets his one optional card for YouTube's own test, with the Studio link, the titles and the thumbnails. Offline, WI_FAKE=1."""
import datetime as dt, json, os

import pytest, time_machine

from whatifs import clickrules as CK, comicfilm as CF, core, hdgate as HG, packaging as PK, publish as PUB, setfilm as SF, setplan as SPL

NOW = dt.datetime(2026, 12, 31, 9, 0, tzinfo=dt.timezone.utc)
H = lambda h: dt.timedelta(hours=h)
FID, VID, TITLE = "F31", "vidF31", "What If You Could Stop The Kettle"
THREE = [TITLE, "What If Your Kettle Obeyed You", "What If One Word Froze The Kitchen"]


@pytest.fixture(autouse=True)
def _clock():
    with time_machine.travel(NOW):
        PUB.FAKE_FAULTS.clear()
        yield
        PUB.FAKE_FAULTS.clear()


@pytest.fixture
def world(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    setting("NATIVE_TEST_REMINDER_ON", "TRUE")
    setting("CLICK_RULES_ON", "TRUE")
    state = {"covers": ("cover1.jpg", "cover2.jpg")}
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "public"})
    monkeypatch.setattr(PUB, "yt_playlist", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "yt_status", lambda v: "public")

    def back(p, wd, *what):
        for n in os.listdir(wd): os.remove(os.path.join(wd, n))
        for n in state["covers"]:
            with open(os.path.join(wd, n), "wb") as f: f.write(b"x")
        return {"covers"}
    monkeypatch.setattr(SF, "_back", back)
    return state


def film(fid=FID, vid=VID, age_h=72.0, **row):
    core.store().append("Specials", [dict({"ts": core.iso(NOW - H(age_h)), "id": fid, "kind": "setfilm", "format": "comic", "title": TITLE, "status": "POSTED", "yt_id": vid}, **row)])
    SPL._row(SF.MADE, f"{fid}|covers", short_id="x", json="{}")


def cards(kind="ab_ready"):
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


def end_screen_went_without_the_test(world, fid=FID):
    world["covers"] = ()
    HG.film_cards(NOW)
    world["covers"] = ("cover1.jpg", "cover2.jpg")
    c, = cards("end_screen")
    assert "NATIVETEST" not in c["buttons"]


def test_a_public_drawn_film_that_was_never_offered_the_test_gets_one_card(world):
    film()
    end_screen_went_without_the_test(world)
    assert PK.ab_ready(NOW) == 1
    c, = cards()
    assert c["dedupe_key"] == f"ab_ready|{FID}" and c["episode_id"] == FID
    t = c["text"]
    assert f"https://studio.youtube.com/video/{VID}/edit" in t and TITLE in t and t.count("https://drive.google.com/file/d/") == 2
    assert json.loads(c["buttons"]) == [["I started it", f"NATIVETEST {FID}"], ["Leave it", "OK"]]
    assert PK.ab_ready(NOW + H(1)) == 0 and CK.after_posting(NOW + H(1)) == [] and len(cards()) == 1
    assert PK._ab_answer(c, f"NATIVETEST {FID}").startswith("noted") and CK.row(FID)["own_test"] is True


def test_the_one_visit_card_holds_the_two_more_titles_and_no_second_card_follows(world):
    film(age_h=2)
    CK.note(FID, more_titles=THREE[1:])
    assert PK.ab_ready(NOW) == 0 and cards() == []      # its end-screen card is still to come: that card carries the offer
    HG.film_cards(NOW)
    c, = cards("end_screen")
    assert f"\n{CK.TITLES_HEAD}\n{THREE[1]}\n{THREE[2]}\n" in c["text"] and TITLE in c["text"] and f"NATIVETEST {FID}" in c["buttons"]
    assert PK.ab_ready(NOW + H(1)) == 0 and CK.after_posting(NOW + H(1)) == [] and cards() == []


def test_with_the_film_cards_switched_off_the_card_still_comes(world, setting):
    setting("TWO_SCREENS_ON", "FALSE")
    setting("HD_GATE_ON", "FALSE")
    film(age_h=72)
    assert PK.ab_ready(NOW) == 1 and len(cards()) == 1


def test_nothing_for_an_old_a_private_or_a_one_cover_film(world, setting, monkeypatch):
    setting("TWO_SCREENS_ON", "FALSE")
    setting("HD_GATE_ON", "FALSE")
    film("OLD", "vidOLD", age_h=24 * (PK.AB_READY_DAYS + 1))
    film("HELD", "vidHELD", status="HANDED")
    film("ONE", "vidONE")
    world["covers"] = ("cover1.jpg",)
    assert PK.ab_ready(NOW) == 0 and cards() == []
    downloads = []
    monkeypatch.setattr(CK, "_both_covers", lambda fid: downloads.append(fid) or False)
    assert PK.ab_ready(NOW + H(1)) == 0 and downloads == []      # a film that cannot be offered is looked at once a day, not at every tick
    setting("NATIVE_TEST_REMINDER_ON", "FALSE")
    assert PK.ab_ready(NOW + H(30)) == 0 and cards() == []


def test_the_two_more_titles_of_k40_reach_the_card(world, monkeypatch, tmp_path):
    """From K40b's title writer to the card: the writer's answer is kept on the click row and the test card shows it, once, in K40b's lines."""
    from whatifs import comicwrite as CW
    asked, more = [], ["What If You Had To Pay A Night For Every Wish", "What If Your Sister Kept The Only Key To The Sun"]      # no word of them stands on the covers
    def ask(role, prompt, system="", max_tokens=0, episode=None, step=""):
        asked.append(step)
        return {"titles": more}
    monkeypatch.setattr(CW, "_door", ask)
    film()
    paper = {"id": FID, "title": TITLE, "flags": {}, "seconds": 500.0}
    CF._keep(paper, NOW)
    script = {"drawer": "stage", "painted": {}, "lines": [{"say": "You speak, and the kettle stands still."}], "paper": {"bill": "a morning of tea"}}
    assert CF._more_titles(paper, script, str(tmp_path)) == more and asked == ["more_titles"]
    end_screen_went_without_the_test(world)
    assert PK.ab_ready(NOW) == 1
    c, = cards()
    assert f"\n{CK.TITLES_HEAD}\n{more[0]}\n{more[1]}\n" in c["text"] and c["text"].count(more[0]) == 1 and "Titles to try with them" not in c["text"]
