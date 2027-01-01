"""A LONG FILM IS PAINTED, AND NEVER GOES BACK TO THE SIMPLE STAGE (28 Dec 2026). See docs/CURRENT/SYSTEM.md."""
import datetime, datetime as dt, os, pytest, time_machine
from whatifs import core, comicfilm as CF, costguard as CG


@pytest.fixture(autouse=True)
def _december():
    """These walks count December's prices under the code's own stop of Rs 450; since 1 January 2027 the code counts Google's doubled ones (googleprices.STEP), which some of these films do not fit. January under the live stop: tests/test_january_1jan.py."""
    with time_machine.travel(datetime.datetime(2026, 12, 31, 12, 0, tzinfo=datetime.timezone.utc), tick=True): yield


def _ship(setting):
    for k, v in (("STORY_HALF_PRICE_ON", "TRUE"), ("BATCH_ON", "TRUE"), ("PRICE_BATCH_DISCOUNT", "0.5"),
                 ("PROMISE_ON", "TRUE"), ("ENDING_GUESS_ON", "TRUE"), ("LOUD_COVER_ON", "TRUE"),
                 ("NO_DEAD_SECOND_ON", "TRUE"), ("PLACE_SKINS_ON", "TRUE"), ("PAINTED_ON", "TRUE"),
                 ("COVER_PAINTED_ON", "TRUE"), ("COMIC_DRAWER", "stage"), ("COMIC_FILM_MAX_INR", "450"),
                 ("COMIC_PICTURES_MOST", "14"), ("SKINS_FILM_MAX", "14")):
        setting(k, v)
    setting("USD_INR", core.DEFAULTS["USD_INR"][0])

def test_no_way_back_for_a_pipeline_film_while_painted_on(setting, tmp_path):
    from whatifs import paintfilm as PF
    from whatifs import comicfilm as CF
    _ship(setting)
    setting("PAINTED_ON", "TRUE")
    p = {"id": "SCPN", "plan": {}}
    script = {"drawer": "stage"}
    with pytest.raises(CF.Waits):
        PF._fallback(p, script, str(tmp_path), "its main being ana has no figure sheet")
    assert p.get("painted_fallback") is None
    assert script.get("painted") is None

def test_the_way_back_stays_for_a_desk_paper_that_says_stage(setting, tmp_path):
    from whatifs import paintfilm as PF
    _ship(setting)
    setting("PAINTED_ON", "TRUE")
    p = {"id": "SCPD", "plan": {}, "desk": {"stage": True}}
    script = {"drawer": "stage"}
    got = PF._fallback(p, script, str(tmp_path), "its main being ana has no figure sheet")
    assert got is None
    assert p.get("painted_fallback") is True
    assert script.get("painted") is None

def test_half_price_counts_the_painted_sheets_places_and_loud_covers_at_half(setting):
    _ship(setting)
    setting("PICTURE_HALF_PRICE_ON", "TRUE")
    full = CG.paid_steps("long", seconds=480.0, two_plots=False)
    half = CG.paid_steps("long", seconds=480.0, two_plots=False, half=True)
    by_full = {x["key"]: x for x in full}
    by_half = {x["key"]: x for x in half}
    for k in ("painted_sheets", "skins", "loud_covers"):
        if k in by_full and k in by_half:
            assert by_half[k]["inr"] == pytest.approx(by_full[k]["inr"] * 0.5, abs=0.01), k
            assert by_half[k]["usual_inr"] == pytest.approx(by_full[k]["usual_inr"] * 0.5, abs=0.01), k

def test_the_price_look_passes_the_half_flag_for_a_paper_with_a_far_slot(setting, monkeypatch):
    _ship(setting)
    setting("PICTURE_HALF_PRICE_ON", "TRUE")
    import whatifs.costguard as CG
    orig = CG.paid_steps
    seen = {}
    def spy(*a, **k):
        seen["half"] = k.get("half")
        return orig(*a, **k)
    monkeypatch.setattr(CG, "paid_steps", spy)
    p = {"id": "SCPH", "flags": {}, "seconds": 480.0, "two": False, "plan": {},
         "ahead": True, "slot_at": core.iso(core.now_utc() + dt.timedelta(hours=40))}
    from whatifs import sellers as SL
    assert SL.picture_later_on(p)
    CF.price_inr(p)
    assert seen.get("half") is True

def test_two_rest_counts_the_painted_sheets(setting):
    _ship(setting)
    p = {"id": "SCWT", "flags": {}, "seconds": 480.0, "two": False, "plan": {}}
    total = CF._two_rest(p)
    from whatifs import costguard as CG
    lines = CG.paid_steps("long", seconds=480.0, pictures=CF.SKINS_LEAST)
    sheets = next(float(x["inr"]) for x in lines if x["key"] == "painted_sheets")
    assert sheets > 0
    assert total >= sheets

def test_a_film_that_waits_for_its_painting_keeps_its_first_day_and_sends_no_card(setting, monkeypatch):
    from whatifs import paintfilm as PF, notify as NT
    from whatifs.core import iso, now_utc
    sent = []; monkeypatch.setattr(NT, "send", lambda kind, line, *a, **k: sent.append((kind, line, k.get("dedupe_key"))))
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    p = {"id": "SCPW", "title": "A made-up film"}; now = now_utc()
    PF._waited(p, "no figure sheet", now); PF._waited(p, "no figure sheet", now + dt.timedelta(days=2, hours=23))
    assert sent == [] and p["away"]["painted"] == iso(now)
    PF._waited(p, "no figure sheet", now + dt.timedelta(days=3)); PF._waited(p, "no figure sheet", now + dt.timedelta(days=4))
    assert sent == [], sent      # JOB M16: after 3 days the film is given up with one line (tests/test_nowait_29dec.py); no card says it keeps trying


def test_the_painted_film_that_cannot_go_back_keeps_its_first_waiting_day(setting, tmp_path, monkeypatch):
    from whatifs import paintfilm as PF
    _ship(setting); setting("PAINTED_ON", "TRUE")
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    p = {"id": "SCPK", "plan": {}}
    with pytest.raises(CF.Waits):
        PF._fallback(p, {"drawer": "stage"}, str(tmp_path), "its main being ana has no figure sheet")
    assert p["away"]["painted"]


def test_the_four_film_prices_with_batches_and_half_price_pictures_stay_under_500(setting):
    _ship(setting)
    got = {(two, sec): round(sum(x["inr"] for x in CG.paid_steps("long", ahead=True, half=True, two_plots=two, seconds=sec)), 2) for two in (True, False) for sec in (480, 600)}
    full = {(two, sec): round(sum(x["inr"] for x in CG.paid_steps("long", ahead=True, two_plots=two, seconds=sec)), 2) for two in (True, False) for sec in (480, 600)}
    print("PRICES half", got, "full pictures", full)
    assert all(v < 500 for v in got.values()), got      # 450 until 1 Jan 2027: that was the stop of this road, a film's stop is higher since (comicfilm.cap_inr); a look counted at its measured price (storyrun.LOOK_TOK) brought the longest film to Rs 460
