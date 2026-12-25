"""Row Q5, the rest (help desk 4, for update 3): a refused voice is waited for 12 hours and not three days; the weekly look watches the channels whose wish stories broke out, not eight science channels; the auditor comes on by itself on 10 January; no line calls the desk's own pick his."""
import datetime as dt, json, os
from whatifs import core, costguard as CG, eleven as EL, shorts2 as SH, storyshort as ST
from whatifs.org import audit as AUD

def test_the_next_voice_speaks_at_the_try_after_twelve_hours():
    tried = [sum(SH.VOICE_WAIT_H[:k]) for k in range(1, len(SH.VOICE_WAIT_H) + 1)]; assert EL.REFUSED_H == 12 and 12 in tried and sum(h < 12 for h in tried) >= 2 and tried[-1] >= 72      # a seller nobody reaches is waited for three days as before: no film is set aside for one bad night

def test_the_weekly_look_watches_the_channels_our_story_shapes_came_from():
    seen = [x.strip().lower() for x in core.DEFAULTS["TREND_CHANNELS"][0].split(",")]; assert 0 < len(seen) <= 10 == len(set(seen)), "the look reads ten at most"
    from_ = {x["source"]["channel"].lower() for x in json.loads(ST._file("shapes.json")) if x["source"]["channel"].startswith("@")}; assert from_ <= set(seen) and not {"@kurzgesagt", "@veritasium", "@vsauce", "@reallifelore", "@mrbeast"} & set(seen)

def test_the_auditor_comes_on_by_itself_on_the_tenth_of_january(setting):
    setting("AUDITOR_FROM", core.DEFAULTS["AUDITOR_FROM"][0]); at = lambda d, m=1: dt.datetime(2027, m, d, 12, tzinfo=dt.timezone.utc)
    assert not core.S("AUDITOR_ON", bool) and not AUD.on(at(9)) and AUD.on(at(10)) and AUD.on(at(1, 3))
    setting("AUDITOR_FROM", ""); assert not AUD.on(at(20)); setting("AUDITOR_ON", "TRUE"); assert AUD.on(at(1))      # the day emptied: the switch alone

def test_an_audit_that_is_on_by_its_day_is_counted_in_the_months_money(setting, monkeypatch):
    has = lambda: [x for x in CG._org_lines() if x["key"] == "auditor"]; setting("AUDITOR_FROM", "2027-01-10")
    monkeypatch.setattr(AUD, "now_utc", lambda: dt.datetime(2027, 1, 9, tzinfo=dt.timezone.utc)); assert not has()
    monkeypatch.setattr(AUD, "now_utc", lambda: dt.datetime(2027, 1, 11, tzinfo=dt.timezone.utc)); assert has()

def test_no_note_calls_the_desks_pick_his():
    n = lambda k: core.DEFAULTS[k][1]; assert "his plan" not in n("SHORTS_PER_MONTH") and "owner's cell" not in n("CREDIT_COVER_MONTH_MAX_INR") and "YOURS ALONE" not in n("SCENE_FELT_OK")
    with open(os.path.join(os.path.dirname(core.__file__), "publicdoor.py"), encoding="utf-8") as f: t = f.read(); assert "HIS RULE (item 1081" not in t and "# his rule (item 1081)" not in t
