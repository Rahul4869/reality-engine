"""T6 of the mends plan of 18 Dec (M5, F8, F4): a failed voice road carries its own script out.
On the base a road's new voice that fails its first try (voice.NewVoiceOnce) is swallowed by the road's catch-all: the opening retry and the gate
mend lose their rewritten script and the Short is HELD; after the ear road the version that FAILED the ear goes on to its pictures. MENDED: the
road's NewVoiceOnce carries the road's own script out; the Short waits for its voice (VOICE_WAITING) on THAT script, and nothing is paid for a picture.
No keys, no network: fake mode, the offline stand-ins of the tests (tests/conftest.py); the harness of tests/test_qc_mend_15dec.py."""
import json
from whatifs import core
from tests.test_qc_mend_15dec import _a, _short, _specials, _ep, MOON, T0, SHORTER

PAID_ITEMS = ("image", "image_premium", "hero_clip", "living_clip", "restyle_clip")      # media.py's Cost_Log items of a picture or a clip


def _road_voice_fails(monkeypatch, spy):
    """The first voice (folder "voice") speaks as the harness makes it; every road's voice (its own folder) fails its first try, as voice.narrate
    raises it (eleven_once on the Short's first run)."""
    from whatifs import shorts2 as SH, voice as VO
    inner = SH.voice; spy["failed"] = []
    def voice(sc, ep, wd, sub="voice"):
        if sub != "voice":
            spy["failed"].append((sub, json.loads(json.dumps(sc, default=str))))
            raise VO.NewVoiceOnce("the new voice failed its first try: fal result 503: busy (fake)")
        return inner(sc, ep, wd, sub)
    monkeypatch.setattr(SH, "voice", voice)


def _waits_on(ep, spy):
    """The Short's one row waits for its voice on a kept draft; nothing of a picture or a clip was asked or logged."""
    from whatifs import shorts2 as SH
    rows = _specials(ep); assert len(rows) == 1, rows
    row = rows[0]
    assert str(row["status"]).startswith(SH.VOICE_WAITING), row["status"]
    assert not str(row.get("made") or "").strip() and int(float(row["voice_tries"])) == 1
    assert spy["paid"] == [], spy["paid"]
    core.flush_costs()
    assert not [c for c in core.store().rows("Cost_Log") if c.get("episode_id") == ep and c.get("item") in PAID_ITEMS]
    d = json.loads(row["draft"]); assert d["topic"]["premise"] == MOON
    return d["sc"]


def test_open_retry_voice_failure_keeps_the_shortened_script(monkeypatch):
    """Held for short_open alone; the writer shortens the opening line and the road's voice fails its first try: the Short waits for its voice on the
    SHORTENED line (never the line the gate held), no picture paid."""
    from whatifs import shorts2 as SH, fakes as FK, shorthook as SHH
    monkeypatch.setattr(SHH, "free_text", lambda *a, **k: [])            # T10 (job 26): the free check would hold this script before any voice (its own tests: test_m_t10_free_first.py); this test is about the road's voice
    first = json.loads(FK.fake_reply("short_script", f"PREMISE: {MOON}\nSHORT FORMAT: S1\n"))
    first["beats"][0]["line"] = "Tonight your moon quietly changed its mind about you and told nobody. You reach out, and it answers a moment late."
    spy = _short(monkeypatch, first, fixes=[first], mends=[first], fmt="S1"); core.set_setting("SHORT_OPEN_RETRY_ON", "TRUE")
    real_fr = FK.fake_reply
    monkeypatch.setattr(FK, "fake_reply", lambda key, prompt: json.dumps({"line": SHORTER}) if key == "short_open_line" else real_fr(key, prompt))
    _road_voice_fails(monkeypatch, spy); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert spy["failed"] and spy["failed"][0][0] == "voice_open_retry" and spy["failed"][0][1]["beats"][0]["line"] == SHORTER, spy["failed"]
    assert r["ok"] is False and r.get("skipped") == "voice", r
    sc = _waits_on(ep, spy)
    assert sc["beats"][0]["line"] == SHORTER and sc["beats"][0]["line"] != first["beats"][0]["line"], sc["beats"][0]


def test_gate_mend_voice_failure_keeps_its_script(monkeypatch):
    """Held for short_story; the writer mends exactly that and the road's voice fails its first try: the Short waits for its voice on the MENDED
    script (its scene shows the subject), never the held one, no picture paid."""
    from whatifs import shorts2 as SH, shorthook as SHH
    from tests.test_qc_mend_15dec import OFF
    monkeypatch.setattr(SHH, "free_text", lambda *a, **k: [])            # T10 (job 26): the free check would hold this script before any voice (its own tests: test_m_t10_free_first.py); this test is about the road's voice
    want = _a()["beats"][0]["picture"]                                                       # read before the harness plants the held script as the writer's
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a(mark="mend")]); _road_voice_fails(monkeypatch, spy); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert spy["failed"] and spy["failed"][0][0] == "voice_gate_mend_1", spy["failed"]
    assert r["ok"] is False and r.get("skipped") == "voice", r
    sc = _waits_on(ep, spy)
    assert sc.get("mark") == "mend" and sc["beats"][0]["picture"] != OFF and sc["beats"][0]["picture"] == want, sc["beats"][0]


MISS = {"status": "fail", "why": "it understood the topic only at 9 s (by 5 s)", "line": "x",
        "answer": {"about": "Something about the sky.", "understood_at_s": 9, "watch": 4, "watch_why": "I lost the thread",
                   "voice": {"clear": "yes", "person": "yes", "same_tone": "yes", "why": "flat"}}}      # the shape tests/test_mend_11dec.py plants for the ear


def test_ear_voice_failure_never_sends_the_failed_version_to_pictures(monkeypatch):
    """The first version passes the short gate, the stranger's ear misses it, the writer rewrites it once and the rewrite's voice fails its first try:
    the version that FAILED the ear never goes on to its pictures; the Short waits for its voice on the ear's rewrite, no picture paid."""
    from whatifs import shorts2 as SH, stranger as STRG
    monkeypatch.setattr(SH, "_EAR_HEARD", set())
    spy = _short(monkeypatch, _a(mark="first"), fixes=[_a(mark="first"), _a(mark="ear")])      # the writer's own fix round keeps "first"; the ear's rewrite is "ear"
    monkeypatch.setattr(STRG, "hear", lambda wav, premise, title, e: dict(MISS, heard=wav))
    _road_voice_fails(monkeypatch, spy); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert spy["gates"][:1] == [("short", [])], spy["gates"]                                                          # the first version passed the gate
    assert spy["failed"] and spy["failed"][0][0] == "voice_ear" and spy["failed"][0][1].get("mark") == "ear", spy["failed"]
    assert not [l for l in spy["log"] if "the first version is made" in l], spy["log"]
    sc = _waits_on(ep, spy)
    assert sc.get("mark") == "ear", sc.get("mark")                                                                    # the ear's rewrite, never the version that failed the ear
