"""27 Dec 2026: cards that know their last day. Facts read on YouTube's help pages that day; offline."""
import pytest
import datetime as dt, json, re
from tests.test_b_years_24dec import _at
from whatifs import core, notify as NT

T0 = dt.datetime(2027, 1, 1, 9, 0, tzinfo=dt.timezone.utc)


def _setup(setting):
    setting("LASTDAY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE"); setting("QUIET_HOURS_IST", "00:00-00:00")


def _rows(kind=None):
    return [r for r in core.store().rows("Owner_Actions") if kind is None or r.get("kind") == kind]


def _sentences(text):
    return len([s for s in re.split(r"(?<=[.!?])\s+", re.sub(r"https?://\S+", "LINK", text).strip()) if s])


def _links(text):
    return re.findall(r"https?://\S+", text)


def test_the_facts_are_typed_with_their_page_and_the_reading_date():
    from whatifs import lastday as LD
    f = LD.FACTS
    assert f["claim_dispute_days"] == (5, "https://support.google.com/youtube/answer/7000961", "2026-12-27")
    assert f["ypp_appeal_days"] == (21, "https://support.google.com/youtube/answer/9235730", "2026-12-27")
    assert f["ypp_reapply_first_days"][0] == 30 and f["ypp_reapply_later_days"][0] == 90
    assert f["income_appeal_days"][0] == 7 and f["income_second_appeal_days"][0] == 21
    assert f["income_answer_days"][0] == 14 and f["income_reapply_days"][0] == 90
    assert f["income_url"] == "https://support.google.com/youtube/answer/9564590"
    assert f["strike_upload_stop_days"][0] == 7 and f["strike_expires_days"][0] == 90
    assert f["appeal_address_within_s"][0] == 30


def test_every_last_day_is_worked_out_from_its_fact(setting):
    from whatifs import lastday as LD
    assert LD.deadline(T0, 5).date() == dt.date(2027, 1, 6)
    assert LD.deadline(T0, 21).date() == dt.date(2027, 1, 22)
    assert LD.deadline(T0, 30).date() == dt.date(2027, 1, 31)
    assert LD.deadline(T0, 90).date() == dt.date(2027, 4, 1)
    assert LD.deadline(T0, 7).date() == dt.date(2027, 1, 8)
    assert LD.third_point(T0, 5) == T0 + dt.timedelta(days=10 / 3)


def test_a_claim_card_says_do_by_when_and_what_if_nothing_in_two_sentences(setting):
    from whatifs import lastday as LD, shown as SHOWN
    _setup(setting)
    with _at(T0): SHOWN.claim("ytCLAIM1", T0, "The Kettle Film")
    c, = [r for r in _rows("film_changed") if "claim" in str(r.get("dedupe_key"))]
    t = c["text"]; assert c["kind"] in NT.KINDS and _sentences(t) == 2 and len(_links(t)) == 1
    assert "6 January 2027" in t and "studio.youtube.com/video/ytCLAIM1/edit" in t
    assert "dispute" in t.lower() and "held income goes to the claimant" in t
    assert "all income since its first day" in t


def test_a_refused_partner_application_names_the_appeal_film_and_starts_it(setting, monkeypatch):
    from whatifs import lastday as LD, proof as PRF, ypp as YPP
    _setup(setting); started = []
    monkeypatch.setattr(PRF, "appeal", lambda **k: (started.append(k), {"link": "https://example.invalid/appeal_film.mp4"})[1])
    with _at(T0): YPP.refused(T0, later=False)
    c, = [r for r in _rows("ypp_tier") if "refused" in str(r.get("dedupe_key"))]
    t = c["text"]; assert _sentences(t) == 2 and started, t
    assert "22 January 2027" in t and "31 January 2027" in t and "appeal_film.mp4" in t
    with _at(T0): YPP.refused(T0, later=True)
    t2 = [r for r in _rows("ypp_tier") if "later" in str(r.get("dedupe_key"))][0]["text"]
    assert "1 April 2027" in t2 and "90 days" in t2.lower() or "1 April 2027" in t2


def test_income_stopped_cards_carry_every_date_on_their_road(setting, monkeypatch):
    from whatifs import lastday as LD, proof as PRF
    _setup(setting); started = []
    monkeypatch.setattr(PRF, "appeal", lambda **k: (started.append(k), {"link": "https://example.invalid/appeal_film.mp4"})[1])
    with _at(T0): LD.income_stop(T0, stage="warned")
    c, = [r for r in _rows("ypp_tier") if "income" in str(r.get("dedupe_key"))]; t = c["text"]
    assert _sentences(t) == 2 and "8 January 2027" in t and "stopped" in t and "appeal_film.mp4" in t and started
    with _at(T0): LD.income_stop(T0, stage="stopped")
    t = [r for r in _rows("ypp_tier") if "stopped" in str(r.get("dedupe_key"))][-1]["text"]
    assert "22 January 2027" in t and "14 days" in t.lower() and "1 April 2027" in t


def test_a_strike_card_gives_the_week_without_uploads_and_the_ninety_days(setting):
    from whatifs import lastday as LD
    from whatifs.org import risk as RISK
    _setup(setting)
    with _at(T0): RISK.strike(T0, vid="ytSTRIKE1")
    c, = [r for r in _rows("risk_lock") if "strike" in str(r.get("dedupe_key"))]; t = c["text"]
    assert _sentences(t) == 2 and "8 January 2027" in t and "1 April 2027" in t
    assert "no uploads for one week" in t.lower() and "goes after 90 days" in t.lower()


def test_each_card_is_repeated_once_when_a_third_of_its_time_is_left(setting):
    from whatifs import lastday as LD, shown as SHOWN
    _setup(setting)
    with _at(T0): SHOWN.claim("ytCLAIM2", T0, "A Film")
    mine = lambda: [r for r in _rows("film_changed") if "ytCLAIM2" in str(r.get("dedupe_key"))]
    assert len(mine()) == 1
    with _at(T0 + dt.timedelta(days=3)): LD.tick(T0 + dt.timedelta(days=3)); assert len(mine()) == 1
    with _at(T0 + dt.timedelta(days=4)): LD.tick(T0 + dt.timedelta(days=4)); assert len(mine()) == 2
    with _at(T0 + dt.timedelta(days=4, hours=1)): LD.tick(T0 + dt.timedelta(days=4, hours=1)); assert len(mine()) == 2


def test_no_new_kind_of_card_is_born_and_the_switch_still_works(setting):
    from whatifs import lastday as LD, shown as SHOWN
    _setup(setting)
    assert len(NT.KINDS) == 172      # + repair_film, own_proof (1 Jan 2027), who_watches (job 102, 1 Jan 2027: informs only, asks nothing of him), phone_lost, copyright_claim, longcold_phone, viewer_distress (joined 27 Dec), meta_key_renewal (28 Dec)
    assert {"film_changed", "ypp_tier", "risk_lock"} <= set(NT.KINDS)
    setting("LASTDAY_ON", "FALSE")
    with _at(T0): assert SHOWN.claim("ytCLAIM3", T0, "A Film") in (None, "")
    assert not [r for r in _rows() if "ytCLAIM3" in str(r.get("dedupe_key"))]


def test_the_weekly_studio_look_now_carries_the_five_day_claim_clock(setting):
    from whatifs import unwatched as UNW
    assert "5 days" in UNW.STUDIO_TEXT and len(UNW.STUDIO_TEXT) <= 220


def test_no_appeal_film_is_started_on_a_machine_without_ffmpeg(monkeypatch):
    import shutil
    from whatifs import lastday as LD, proof as PRF
    monkeypatch.setattr(PRF, "appeal", lambda *a, **k: pytest.fail("the film was started with no ffmpeg"))
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert LD._appeal_link() == ""
