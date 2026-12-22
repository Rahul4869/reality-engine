"""Desk P2, 22 Dec 2026, mend 2 (his item 874: "Switch to George" - his ear chose the Shorts' voice). On main a Short's second voice failure, a refusal
of the money door and the month's stop (USD 10) each gave the WHOLE Short to Google's voice, and a voice fal did not list was changed for the closest
one. Now no other voice ever speaks a Short: it waits, is tried again, and after the last try is set aside - its place is made again by the month's
make-up. Long videos keep their stand-by. LASTING VOICES (22 Dec 2026, BY DESIGN): George ends on 31 December 2026, so the cell ships Darian (his ear, item 1057),
and the place of a voice the seller REFUSES - no other failure - is taken by the next of the three (tests/test_lasting_voices_22dec.py). Offline: FAL_KEY is a dummy, nothing is bought."""
import datetime as dt, json, os
import pytest
from whatifs import core, eleven as EL, fakes as FK, formats as FMT, shorts2 as SH, voice as VO
from tests.test_tools_v_eleven import DUMMY, LONG, long_blends, script, tts, voice_of

T0 = dt.datetime(2026, 12, 3, 6, 0, tzinfo=dt.timezone.utc)
MOON = "What if the Moon left tonight?"


@pytest.fixture
def fal(monkeypatch, setting):
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("TTS_CACHE_ON", "FALSE"); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    seen = []; real = EL._fake; b = {"seen": seen, "fail": None}
    def fake(mid, args):
        seen.append((mid, dict(args)))
        if b["fail"] and "/tts/" in mid: raise RuntimeError(b["fail"])
        return real(mid, args)
    monkeypatch.setattr(EL, "_fake", fake); return b


def spent(usd): core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "EPOLD", "item": "eleven_tts", "provider": "fal", "inr": usd * core.S("USD_INR", float), "basis": "characters"}])


@pytest.mark.parametrize("fmt", ["A", "B"])
def test_every_short_speaks_with_the_one_voice_of_the_cell(fal, tmp_path, fmt):
    v = voice_of(script(fmt), f"SHG{fmt}", tmp_path, fmt)
    assert v["timeline"]["engine"] == "eleven" and {a["voice"] for m, a in tts(fal["seen"])} == {EL._voice_id("Darian")}
    assert EL.speakers(None, {"DIRECTOR": None}, "voice_trial|x") != {"DIRECTOR": "Darian", "NARRATOR": "Darian"}      # the voice trial keeps its own voices


@pytest.mark.parametrize("why", ["fal result 503: busy (fake)", "fal submit 401: no access (fake)", "fal submit 403: exhausted balance (fake)"])
def test_a_failed_voice_never_gives_a_short_to_another_voice(fal, tmp_path, why):
    fal["fail"] = why
    for k in range(3):
        with pytest.raises(VO.NewVoiceOnce): voice_of(script("A"), "SHGF", tmp_path)      # its first try and every later one
    assert {a["voice"] for m, a in tts(fal["seen"])} == {EL._voice_id("Darian")}
    core.flush_costs(); assert not [r for r in core.store().rows("Cost_Log") if "gemini_tts" in str(r.get("item"))]


def test_a_voice_the_listing_does_not_name_is_asked_all_the_same(fal, tmp_path, monkeypatch):
    monkeypatch.setattr(EL, "live_voices", lambda mid: ("Brian", "Daniel"))
    assert voice_of(script("A"), "SHGL", tmp_path)["timeline"]["engine"] == "eleven" and {a["voice"] for m, a in tts(fal["seen"])} == {EL._voice_id("Darian")}


def test_the_shorts_stop_is_the_months_plan_and_the_long_videos_stop_never_closes_it(fal, tmp_path, setting):
    setting("ELEVEN_MONTH_USD", "10"); plan = EL.short_stop_usd(); assert plan > 10
    spent(10.05); d, sb = long_blends()
    tl = json.load(open(VO.narrate(LONG, d, str(tmp_path / "l"), seed="EPG", speaker_blends=sb).timeline_path, encoding="utf-8"))
    note, = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "voice_month"]
    assert tl["engine"] == "gemini" and "your long videos are voiced by Google's voice" in note["text"] and "Shorts keep their own voice" in note["text"], note["text"]
    assert voice_of(script("A"), "SHGM", tmp_path)["timeline"]["engine"] == "eleven"      # the month is closed for the long videos only
    spent(plan); n = len(fal["seen"])
    with pytest.raises(VO.NewVoiceOnce): voice_of(script("A"), "SHGN", tmp_path)          # past the plan's own figure: it waits, nothing is sent
    assert len(fal["seen"]) == n


def test_the_stop_follows_the_months_count(setting, monkeypatch):
    from whatifs import governor as G
    monkeypatch.setenv("FAL_KEY", DUMMY)
    monkeypatch.setattr(G, "push_shorts", lambda n, now=None: 23); a = EL.short_stop_usd()
    monkeypatch.setattr(G, "push_shorts", lambda n, now=None: 46); assert EL.short_stop_usd() > a
    setting("ELEVEN_MONTH_USD", "99"); assert EL.short_stop_usd() == 99                    # never under his own cell


@pytest.fixture
def one(monkeypatch, setting):
    from whatifs import notify as NT, publicdoor as DOOR, publish as PUB
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    setting("SHORT_FORMAT_FORCE", "S1"); setting("PSYCHE_TAGS_ON", "FALSE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.store().append("Premise_Bench", [{"bench_id": "B9", "premise": MOON, "status": "READY", "combined": 9}])
    b = {"write": 0, "tries": []}; real = SH.write
    monkeypatch.setattr(SH, "write", lambda *a, **k: (b.__setitem__("write", b["write"] + 1), real(*a, **k))[1])
    def voice(sc, ep, wd, sub="voice"): b["tries"].append(sc["title"]); raise VO.NewVoiceOnce("503 (fake)")
    monkeypatch.setattr(SH, "voice", voice); return b


def row(): return next(r for r in core.store().rows("Specials") if r.get("kind") == "short")


def test_a_short_waits_longer_after_each_failure_on_its_kept_script(one):
    now = T0; r = SH.run(force=True, publish=False, now=now); assert r["skipped"] == "voice"
    for k, h in enumerate(SH.VOICE_WAIT_H, 1):
        assert row()["status"].startswith(SH.VOICE_WAITING) and int(float(row()["voice_tries"])) == k and len(one["tries"]) == k
        assert SH.voice_waiting(now + dt.timedelta(hours=h, minutes=-5)) is None           # its wait first: no paid try on every tick
        now += dt.timedelta(hours=h); assert SH.voice_waiting(now)["id"] == r["id"] and SH.due(now)
        last = SH.run(force=True, publish=False, now=now)
    assert one["write"] == 1 and len(set(one["tries"])) == 1 and len(one["tries"]) == len(SH.VOICE_WAIT_H) + 1
    assert last["ok"] is False and row()["status"].startswith("FAILED") and SH.voice_waiting(now + dt.timedelta(days=9)) is None
    from whatifs import makeup as MU
    assert MU.short_lost("2026-12") == 1                                                          # its place is owed: the month's make-up makes it again
    told, = [a for a in core.store().rows("Owner_Actions") if a.get("kind") == "voice_month"]
    assert "no other voice spoke" in told["text"] and told["buttons"] == "[]"


def test_the_kept_first_version_stays_with_the_waiting_short(one, monkeypatch):
    SH.run(force=True, publish=False, now=T0); d = json.loads(row()["draft"]); d["fallback"] = {"title": "the passing first version"}
    core.store().update("Specials", "id", row()["id"], {"draft": json.dumps(d)})
    SH.run(force=True, publish=False, now=T0 + dt.timedelta(hours=2))
    assert json.loads(row()["draft"])["fallback"] == {"title": "the passing first version"}
