"""THE TOOLS JOIN, PART B - the month's money plan (NOTES/LIVE_AUDIT/TOOLS_PARTB_MONEY_BRIEF.md, rulings h1-h9). Every new tool on (the new voice,
the clips' own sound, the Shorts' bought music) inside his ceiling: the plan is priced at the month's REAL limit (h1); what yields when a limit is
too small goes in governor.YIELD_STEPS' order and never takes a video, a Short or a hero second (h2); the month's sound line is the library's real
need (h7); the figures - the standing need is the seed, the budget card offers the month's need and never more than Rs 6,375 (h8). Fake mode only:
FAL_KEY is made up; nothing is bought (eleven._buy is counted, never run)."""
import datetime as dt, sys
import pytest
from whatifs import core, governor as G, clips as CL, costguard as CG, notify as NT, eleven as EL

MADE_UP = "pbm-made-up-not-a-key-0000"
DEC = dt.datetime(2026, 12, 15, 12, tzinfo=dt.timezone.utc)
JAN = dt.datetime(2027, 1, 1, 12, tzinfo=dt.timezone.utc)
ALL5 = ["clip_sound", "short_music", "sound_variety", "voice_long", "voice_short"]
REAL_NOW = core.now_utc


def _forget(): getattr(G, "_YMEMO", {}).clear()      # the yields' short memo (governor.YIELD_MEMO_S) is read again


@pytest.fixture(autouse=True)
def _real_clock_after():
    """A module first imported while _clock held the time bound that planted clock (from whatifs.core import now_utc) - monkeypatch never set it,
    so it would keep it for every later test in the process (found: tests/test_roles_o.py's WhatsApp window read 1 Jan 2027). Put back here."""
    yield
    for name, m in list(sys.modules.items()):
        if name.startswith("whatifs") and getattr(getattr(m, "now_utc", None), "_pbm", False): setattr(m, "now_utc", REAL_NOW)


def _shipped(setting, monkeypatch, ab=True):
    """Every cell as it ships (tests/conftest.py pins older prices and switches the clips' own sound off), fal's key there (made up): every tool on.
    ab = his Sheet after Setup's JOB 3 switch (manage.j3_short_formats): formats A 50 / B 50.
    TWO cells not as they ship: LOCALIZE_AFTER_HIT_ON FALSE - these figures hold a translation for every Short (23 Dec 2026: none is bought before the first hit), and SHORT_SCRIPT_INR 0 - a Short's writing at the written allowance these figures were measured with (the open rows, row 6, 23 Dec 2026:
    the shipped price is the one real bill's). The month at the shipped price has its own test: tests/test_ow6_bill.py."""
    monkeypatch.setenv("FAL_KEY", MADE_UP)
    for k, (v, desc) in core.DEFAULTS.items():
        if str(desc).lower().startswith("auto"): continue
        if str(core.S(k)) != str(v): setting(k, v)
    setting("SHORT_SCRIPT_INR", "0"); setting("LOCALIZE_AFTER_HIT_ON", "FALSE")
    if ab:
        for k, v in (("SHORT_SHARE_S1", "0"), ("SHORT_SHARE_S2", "0"), ("SHORT_SHARE_S3", "0"), ("SHORT_SHARE_A", "50"), ("SHORT_SHARE_B", "50")): setting(k, v)
    _forget()


def _clock(monkeypatch, when):
    f = lambda *a, **k: when
    f._pbm = True
    for name, m in list(sys.modules.items()):
        n = getattr(m, "now_utc", None)
        if name.startswith("whatifs") and (n is REAL_NOW or getattr(n, "_pbm", False)): monkeypatch.setattr(m, "now_utc", f)
    _forget()


def _cap(setting, c):
    setting("BUDGET_FLOOR_INR", str(c)); setting("BUDGET_CEILING_INR", str(c)); _forget()


def _fill(n=3, kinds=("music", "rise", "hit"), every=True):
    """n pieces of each kind, format (A, B) and length on file (Sound_Library rows; a full library is ELEVEN_SOUND_VARIANTS of each). THIRD PR T11:
    `every` = every music length the format's band reaches (B's 50-64 s: a 60 s and a 120 s bed); every=False = the band's middle only (the old fill)."""
    from whatifs import shortab as AB, formats as FMT
    rows = []
    for f in ("A", "B"):
        sec = CG.short_shots(f)[3]; lo, hi = FMT.short_len(f)
        mus = sorted({EL._bucket("music", sec)} | ({EL._bucket("music", lo), EL._bucket("music", hi)} if every else set()))
        for kind, b in [("music", m) for m in mus] + [("rise", EL._bucket("rise", AB.RISE_S)), ("hit", EL._bucket("hit", AB.HIT_S))]:
            if kind not in kinds: continue
            for i in range(n):
                rows.append({"ts": f"2026-11-0{i + 1}T00:00:00Z", "kind": kind, "mood": f, "bucket": b, "file": f"drive:pbm{f}{kind}{i}", "seconds": 1,
                             "usd": round(EL._price(kind, b), 4), "model": "m", "prompt": "p"})
    core.safe_append("Sound_Library", rows); _forget()


def _hero_paid():
    p = CL.choice()
    return bool(p and p["fits"] and p["row"]["id"] == core.S("FAL_HERO_MODEL")), p


def _tap(monkeypatch, when):
    """JOB 34 Z2: his Rs 20,000 tap, made as a tap is made - the one card, then his answer on the dashboard. At Rs 117 a dollar the fit of a
    month is checked against the tap's own figures; no test raises a limit of its own for it. JOB 34A A1: it is his ONE tap - no second tap."""
    import json
    from whatifs import allin as AI
    _clock(monkeypatch, when); monkeypatch.setattr(AI, "now_utc", lambda: when)
    AI.card(when)
    row = next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "budget_all" and r.get("status") in ("OPEN", "QUEUED"))
    out = NT.answer(row["id"], json.loads(row["buttons"])[0][1], who="dash")
    assert not out.startswith(NT.UNDONE), out
    _forget()


# ------------------------------------------------------------------ h3 / h4: the rehearsal's money with the tools on (Duet's test idea, re-typed)
@pytest.mark.parametrize("pick", ["google", "eleven"])
def test_h3_every_cell_as_shipped_with_fals_key_the_clip_market_pays_the_hero(setting, monkeypatch, pick):
    """Duet job 11's soak (re-typed): every cell as it ships with fal's key present - the control with Google's voice and the shipped pick, the new
    voice: the clip market still picks the hero model and the month's plan pays it (tools/rehearsal.py's THE MONEY). On head 8015d81 the new voice
    put the line under the hero (the seed limit Rs 5,350, 8 Shorts) and the month made fewer Shorts.
    MOVED BY JOB 34 Z2 (E4: a dollar is Rs 117; this test pinned that the seed limit pays the hero with the new voice at Rs 99): at the seed
    limit the control still pays the hero; with the new voice the plan is short there, no Short leaves it, and the fit is his Rs 20,000 tap's -
    after it the hero is paid in December, January and February with either voice. No limit is raised by code."""
    _shipped(setting, monkeypatch, ab=False); setting("VOICE_ENGINE_PICK", pick); _forget(); _clock(monkeypatch, DEC)
    ok, p = _hero_paid()
    assert ok is (pick == "google") and G.split()["fit"] == core.S("SHORTS_PER_MONTH", int) == 12, (pick, G.line_usd_s(), p and p["why"])
    _tap(monkeypatch, DEC)
    for when in (DEC, JAN, dt.datetime(2027, 2, 1, 12, tzinfo=dt.timezone.utc)):
        _clock(monkeypatch, when); ok, p = _hero_paid()
        assert ok and G.line_usd_s() >= CL.hero_usd_s() - 1e-9, (pick, when, G.line_usd_s(), p and p["why"])
        assert G.split()["fit"] == core.S("SHORTS_PER_MONTH", int) == 12


# ------------------------------------------------------------------ h2: what yields, in its order - never a video, a Short or a hero second
def test_h2_his_5800_the_tools_yield_in_order_and_every_short_is_made(setting, monkeypatch):
    """MOVED BY JOB 30 E3 (T24b, ruled by the desk on 18 Dec 2026): WHAT HE HEARS IS NEVER TURNED OFF TO BUY MOTION. This test held the old order -
    at Rs 5,800 all five tools yielded, at Rs 6,000 the long videos' voice and the variety - so the hero's 25 s were paid. Now no tool he hears
    yields at any limit, and the moving seconds give way first: the reserve, then fewer seconds of moving clip a Short, never under the floor.
    Every Short and long video stays planned at every limit; under the limit where the floor fits the rupees that stay uncovered are counted.
    MOVED BY JOB 34 Z2 (E4: a dollar is Rs 117; the figures were Rs 99's): the floor fits from Rs 6,960 (it was the seed, Rs 6,370), so his old
    most Rs 6,375 is under it too; 15 s of moving clip from Rs 7,460 (Rs 7,000); the plan's own need is Rs 8,270 (Rs 7,520) - and his tap's
    Rs 10,710 (the cells of his tap, JOB 34A A1) pays all of it. The limits above Rs 6,375 are this test's own Sheet: no cell is raised by code."""
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, DEC)
    floor = float(CL.buy(0.1)[1]); seen = {}
    for c in (5800, 5850, 5900, 6000, 6200, 6370, 6375, 6960, 7460, 8270, 10710):
        _cap(setting, c); y = G.yields(); br = y["bridge"]
        assert y["off"] == frozenset() and all(G.tool_on(i) for i in ALL5), (c, sorted(y["off"]))                        # what he hears: ON at every limit
        assert G.split()["fit"] == 12 and G.max_long_videos() == 4, c                                                      # never a Short, never a long video
        ok, p = _hero_paid(); assert ok is bool(y["fits"]), (c, y, p and p["why"])                                       # the hero is paid exactly where the plan fits
        seen[c] = (y["fits"], br["clip_s_max"] if br else None, br["short_inr"] if br else None)
    under = [seen[c] for c in (5800, 5850, 5900, 6000, 6200, 6370, 6375)]                                                  # under the floor's limit: the floor kept, the rest counted
    assert all(f is False and clip == floor and unc > 0 for f, clip, unc in under) and [u for _f, _c, u in under] == sorted((u for _f, _c, u in under), reverse=True), under
    assert seen[6960] == (True, floor, 0.0) and seen[7460] == (True, 15.0, 0.0) and seen[8270] == seen[10710] == (True, None, None), seen      # more money = more moving seconds; at the plan's own need no bridge at all
    order = [i for s in G.YIELD_STEPS for i in s]
    assert order == ["sound_variety", "voice_long", "voice_short", "short_music", "clip_sound"]                           # the names of what he hears (yields takes none of these steps any more)
    _cap(setting, 6000)                                                     # what stays on is what the cost model prices and what make time does
    long_voice = next(l for l in CG.lines("long") if l["key"] == "voice"); short_voice = next(l for l in CG.lines("short", fmt="A") if l["key"] == "voice")
    assert long_voice["item"] == short_voice["item"] == "eleven_tts" and G.tool_on("voice_long") and G.tool_on("voice_short")
    from whatifs import clipsound as CS, voice as V
    assert CS.on()
    monkeypatch.setattr(V, "_gemini_wanted", lambda *a: True)
    assert V._eleven_wanted(None, None, "EP1") is True and V._eleven_wanted(None, None, "SH1|short") is True
    _cap(setting, 5800); assert CS.on() and V._eleven_wanted(None, None, "EP1") is True and V._eleven_wanted(None, None, "SH1|short") is True      # at his Rs 5,800 too


def test_h2_one_plain_line_names_the_tap_and_leaves_by_itself(setting, monkeypatch):
    """MOVED BY JOB 30 E3: the line no longer says that a tool waits (none does). It says the gap, that every Short and long video stays planned,
    the rupees that stay uncovered under the floor, the moving seconds a Short has meanwhile, the tap and what that tap REALLY covers.
    MOVED BY JOB 34 Z2 (E4: a dollar is Rs 117; this test pinned that his most pays the floor at Rs 99): at his old most Rs 6,375 the floor is
    still Rs 576 short, so the second line says the rupees too and offers no tap; the line leaves at the plan's need, Rs 8,270 (it was 7,520)."""
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, DEC); _cap(setting, 5800)
    aid = G.yield_tell(DEC); br = G.yields()["bridge"]
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert row["kind"] == "budget" and NT.klass("budget") == NT.CARD and NT.group("budget") == "money" and len(NT.name("budget")) <= 24
    t = row["text"]
    assert "Google's voice" not in t and "so these wait" not in t and "it also brings back" not in t, t                    # nothing he hears waits, so nothing is said to wait
    assert f"Rs 5,800 this month is Rs {br['gap_inr']:,.0f} short of the plan; all 12 Shorts and 4 long videos are still planned, but Rs {br['short_inr']:,.0f} stays uncovered" in t, t
    assert "Until you tap, the reserve and shorter clips cover the rest: at most 5 s of moving clip in every Short, not 25." in t, t
    assert "Tap Set Rs 6,375 to cover Rs 575 of it" in t and "to cover it" not in t and "Sheet" not in t, t                # JOINB J3: ONE figure - governor.budget_figure; E3: the tap covers Rs 575 of the gap, and the line says so
    assert '["Set Rs 6,375", "BUDGETSET 6375"]' in row["buttons"], row["buttons"]
    lines, _cut = NT.phone_lines(t)
    assert "Tap Set Rs 6,375" in " ".join(lines) and all(len(l) <= NT.PHONE_LINE_CHARS for l in lines), lines      # the tap is on his phone, not only on the dashboard
    assert G.yield_tell(DEC) == aid                                         # once: the same gap, the same row
    NT.answer(aid, "BUDGETSET 6375")                                        # his one tap: the cells, and the answered line leaves
    assert core.S("BUDGET_FLOOR_INR") == core.S("BUDGET_CEILING_INR") == "6375" and G.yields()["off"] == frozenset()
    left = [r["id"] for r in NT.open_rows() if str(r.get("dedupe_key") or "").startswith("budget|")]
    assert len(left) == 1 and left != [aid], left                           # ... and the tap's own tick wrote the ONE line of the new limit in its place
    aid2 = G.yield_tell(DEC); t2 = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid2)["text"]         # at his old most the floor of motion is still short at Rs 117: said plainly, no tap to offer
    assert [aid2] == left and "all 12 Shorts and 4 long videos are still planned, but Rs 577 stays uncovered and the month's money stop holds the last of them. The reserve and shorter clips cover the rest: at most 5 s of moving clip in every Short, not 25." in t2, t2      # RULES 15 (V1): the one direction heads every ask and is priced, a few paise a Short
    assert "Until you tap" not in t2 and "Tap Set" not in t2 and "It is the most until your Rs 20,000 a month is set." in t2, t2      # MONEY SCREEN (his item 1014): never "Your all-in Rs 6,500"
    _cap(setting, 8270)                                                     # a limit that pays the plan: the line leaves by itself
    assert G.yield_tell(DEC) is None and not [r for r in NT.open_rows() if str(r.get("dedupe_key") or "").startswith("budget|")]


# ------------------------------------------------------------------ h7: the sound line is the library's real need and comes after the hero
def test_h7_the_sound_line_is_what_the_library_still_lacks(setting, monkeypatch):
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 6375)
    sp = G.sound_plan()
    m120 = EL._price("music", 120)                                                                         # THIRD PR T11: B's 120 s bed is in the plan (moved BY DESIGN)
    assert sp["first_usd"] == pytest.approx(1.214 + m120, abs=0.01) and sp["variety_usd"] == pytest.approx(2 * sp["first_usd"], abs=0.01) and sp["line_usd"] == 1.5      # empty: the stop
    _fill(1); sp = G.sound_plan(); assert sp["first_usd"] == 0 and sp["line_usd"] == 1.5                  # the first pieces are no line; the 2nd and 3rd are
    _fill(1); sp = G.sound_plan(); assert sp["variety_usd"] == pytest.approx(1.214 + m120, abs=0.01) and sp["line_usd"] == 1.5      # T11: still past the month's most
    _fill(1); sp = G.sound_plan(); assert sp == {"first_usd": 0.0, "variety_usd": 0.0, "bought_usd": 0.0, "line_usd": 0.0}
    assert not [l for l in CG.lines("short", fmt="A") if l["key"] == "sound"]                              # a full library charges no Short for ever


def test_t11_the_plan_counts_every_music_length_a_formats_band_reaches(setting, monkeypatch):
    """THIRD PR T11 (the desk, 12 Dec 2026: a money gap of the "no silly gap" kind): a B Short runs 50-64 s, and fal bills music by the started minute,
    so its bed is a 60 s OR a 120 s piece. The plan counts EVERY music length a format's band reaches: the first 120 s piece is a first piece (from
    the room MONTH_RESERVE_INR keeps, once), its 2nd and 3rd follow the variety rule of every other piece; B's length is never shortened. A standing
    month (the library full) is planned with nothing he hears yielding (JOB 30 E3: the moving seconds give way; before, the sound
    variety gave way while the library filled). MOVED BY JOB 34 Z2 (E4: a dollar is Rs 117; this test pinned that Rs 6,375 pays a standing
    month at Rs 99): Rs 6,375 leaves Rs 576 uncovered at the floor of motion; from Rs 6,960 the month is paid with fewer moving seconds."""
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 6375)
    from whatifs import formats as FMT
    assert FMT.short_len("B") == (50.0, 64.0) and EL._bucket("music", 64) == 120 and EL._bucket("music", CG.short_shots("B")[3]) == 60
    have = {(f, k, b) for f, k, b, _u, _h in G._sound_pieces()}; m120 = EL._price("music", 120)
    assert {("A", "music", 60), ("B", "music", 60), ("B", "music", 120)} <= have and ("A", "music", 120) not in have
    sp = G.sound_plan(); assert sp["first_usd"] == pytest.approx(1.214 + m120, abs=0.01) and sp["variety_usd"] == pytest.approx(2 * sp["first_usd"], abs=0.01)
    _fill(3, every=False); sp = G.sound_plan()                                                             # every middle piece on file, no 120 s bed yet:
    assert sp["first_usd"] == pytest.approx(m120, abs=1e-4) and sp["variety_usd"] == pytest.approx(2 * m120, abs=1e-4) and sp["line_usd"] == 1.5      # still a line
    assert [l for l in CG.lines("short", fmt="B") if l["key"] == "sound"] and not [l for l in CG.lines("short", fmt="A") if l["key"] == "sound"]      # B carries it
    got = _buys(monkeypatch); assert EL.piece("music", "B", 120, "SHT11a") is not None and got == [("music", "B", 120)]      # a 62 s B Short: its first bed
    _fill(3); sp = G.sound_plan(); assert sp == {"first_usd": 0.0, "variety_usd": 0.0, "bought_usd": 0.0, "line_usd": 0.0}      # the library full
    assert not [l for l in CG.lines("short", fmt="B") if l["key"] == "sound"]
    need = G.month_need_inr(full_library=True); assert need == G.month_need_inr(), need                                        # the standing need: unmoved by the 120 s bed
    _cap(setting, need); y = G.yields(); assert y["off"] == frozenset() and y["bridge"] is None and y["fits"]                  # at it nothing gives way at all
    _cap(setting, 6375); y = G.yields()                                     # MOVED BY JOB 30 E3: at the true clip price (T24a) the need with 25 s of moving clip is above Rs 6,375 -
    assert y["off"] == frozenset() and y["fits"] is False and y["bridge"]["clip_s_max"] == CL.buy(0.1)[1] and y["bridge"]["short_inr"] == pytest.approx(576.77, abs=0.01), (need, y)      # JOB 34 Z2: at Rs 117 even the floor is short there; everything he hears stays on      # RULES 15 (V1): the one direction heads every ask and is priced, a few paise a Short
    _cap(setting, 6960); y = G.yields()
    assert y["off"] == frozenset() and y["fits"] and CL.buy(0.1)[1] <= y["bridge"]["clip_s_max"] < core.S("SHORT_CLIP_S_MAX", float), (need, y)      # where the floor fits everything he hears stays on and the moving seconds give way


def test_h7_the_variety_yields_only_as_far_as_the_hero_needs(setting, monkeypatch):
    """MOVED BY JOB 30 E3: the sound library's variety no longer yields at all (before: at Rs 6,375 with an empty library it kept only what the
    hero left it). Its line stays the library's whole need at every limit; what the month cannot pay is taken from the moving seconds.
    MOVED BY JOB 34 Z2 (E4: a dollar is Rs 117; this test pinned that what the floor leaves uncovered at Rs 6,375 is less than the sound line):
    Rs 752 stays uncovered there now, more than the sound line's Rs 176 - and the line still does not yield; the floor fits from Rs 7,130 (it
    was 6,520) and the month's need is Rs 8,440 (7,670)."""
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 6375)                        # an EMPTY library: the month's need is Rs 8,440
    most = core.S("ELEVEN_SOUND_USD_MONTH", float); y = G.yields(); b = y["bridge"]
    assert y["off"] == frozenset() and y["variety_usd"] == most == 1.5 and G.variety_left_usd() == pytest.approx(most, abs=1e-4)
    assert y["fits"] is False and b["clip_s_max"] == CL.buy(0.1)[1] and b["short_inr"] == pytest.approx(752.21, abs=0.01) and b["short_inr"] > most * core.S("USD_INR", float) and not _hero_paid()[0], y      # RULES 15 (V1): the one direction heads every ask and is priced, a few paise a Short
    _cap(setting, 7130); y = G.yields()                                                                  # more: the floor fits with the whole sound line in the plan
    assert y["variety_usd"] == most and y["fits"] and G.line_usd_s() == pytest.approx(CL.hero_usd_s(), abs=1e-9) and _hero_paid()[0], y
    _cap(setting, 7120); assert G.yields()["fits"] is False and G.yields()["variety_usd"] == most        # Rs 10 less: short again, and the sound line is whole
    _cap(setting, 8440); y = G.yields(); assert y["variety_usd"] == most and y["bridge"] is None and G.month_need_inr() == 8440


def _buys(monkeypatch):
    got = []
    monkeypatch.setattr(EL, "_buy", lambda kind, mood, bucket, seed, sr: (got.append((kind, mood, bucket)), __import__("numpy").ones(48000, dtype="float32"))[1])
    monkeypatch.setattr(EL, "_load", lambda r, sr: __import__("numpy").full(48000, 0.5, dtype="float32"))
    return got


def test_h7_a_yield_stops_buying_never_playing_a_kept_piece(setting, monkeypatch):
    """The desk's correction: music yielded with a piece on file = the bed plays (the kept piece) and nothing is bought. MOVED BY JOB 30 E3: the
    month's plan no longer has the Shorts' music yield, so at Rs 5,800 a variety piece is still bought; the rule itself (a refused buy never
    silences a kept piece) is held where the plan's own arithmetic assumes the yield (governor.assume)."""
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _fill(1, kinds=("music",)); _cap(setting, 5800)
    assert G.tool_on("short_music") and G.tool_on("sound_variety") and EL.sound_on()                      # E3: on at his Rs 5,800
    got = _buys(monkeypatch); b = EL._bucket("music", CG.short_shots("A")[3])
    assert EL.piece("music", "A", b, "SHX1") is not None and got == [("music", "A", b)]                 # ... so the library's second piece is bought
    got.clear()
    with G.assume(("short_music",), None):                                                                # the yield as assumed: only a buy is refused
        assert not G.tool_on("short_music") and EL.sound_on() and EL.piece("music", "A", b, "SHX1b") is not None and got == []


def test_h7_music_yielded_with_an_empty_library_no_bed_no_buy_and_the_line_says_so(setting, monkeypatch):
    """MOVED BY JOB 30 E3: at Rs 5,800 with an empty library the Shorts' music is ON - the first bed is bought, and his line names no music that
    waits; it says the rupees that stay uncovered and the tap. The old case (no bed, no buy) is held where the arithmetic assumes the yield."""
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 5800)
    got = _buys(monkeypatch); b = EL._bucket("music", CG.short_shots("A")[3])
    assert EL.piece("music", "A", b, "SHX2") is not None and got == [("music", "A", b)]
    aid = G.yield_tell(DEC); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]
    assert "music for Shorts" not in t and "code-made sound" not in t and "stays uncovered" in t and "Tap Set Rs 6,375" in t, t
    got.clear()
    with G.assume(("short_music",), None): assert EL.piece("music", "A", b, "SHX2b") is None and got == []


def test_h7_a_variety_piece_is_bought_only_while_the_sound_line_holds_its_price(setting, monkeypatch):
    """MOVED BY JOB 30 E3: a smaller limit takes nothing from the sound line any more (before: at Rs 6,000 the variety yielded). A variety piece
    is bought while the line holds its price - and only then: once this month's buys have used the line, a kept piece plays and nothing is bought."""
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _fill(1, kinds=("music",)); _cap(setting, 6520)
    got = _buys(monkeypatch); b = EL._bucket("music", CG.short_shots("A")[3]); price = EL._price("music", b)
    assert G.variety_left_usd() >= price and EL.piece("music", "A", b, "SHX3") is not None and got == [("music", "A", b)]
    _cap(setting, 6000); got.clear()                                                                      # E3: the line is whole at Rs 6,000 too
    assert G.variety_left_usd() == pytest.approx(core.S("ELEVEN_SOUND_USD_MONTH", float), abs=1e-4) and EL.piece("music", "A", b, "SHX4") is not None and got == [("music", "A", b)]
    spent = round(core.S("ELEVEN_SOUND_USD_MONTH", float) - price + 0.1, 4)                              # this month's variety buys leave less than one piece's price
    core.safe_append("Sound_Library", [{"ts": "2026-12-02T00:00:00Z", "kind": "music", "mood": "B", "bucket": b, "file": "drive:pbmBspent", "seconds": 1, "usd": spent, "model": "m", "prompt": "p"}])
    _forget(); got.clear()
    assert 0 < G.variety_left_usd() < price and EL.piece("music", "A", b, "SHX5") is not None and got == []      # the kept piece plays


# ------------------------------------------------------------------ h8: the figures
def test_h8_the_standing_need_is_the_seed_and_under_his_ceiling(setting, monkeypatch):
    """MOVED BY JOB 30 E3 (with T24a's true clip price): the seed is the smallest limit (to Rs 10) at which a standing month - the library full,
    EVERYTHING HE HEARS ON - pays the hero clip with the moving seconds at the floor; Rs 10 less and rupees stay uncovered (before: a tool
    yielded). The plan with all 25 s of moving clip in every Short needs more than his all-in allows; at that need nothing gives way at all.
    MOVED BY JOB 34 Z2 (E4: a dollar is Rs 117; this test pinned that the seed IS that smallest limit at Rs 99 - its name is kept, the matrix
    names it): the seed and his old ceiling are NOT raised, so at Rs 117 the seed is Rs 590 under the standing need (Rs 6,960) and Rs 581 stay
    uncovered at it; the plan's own need is Rs 8,270. Both lie inside the cells his Rs 20,000 tap writes (Rs 10,710, JOB 34A A1): the fit is his tap's."""
    from whatifs import allin as AI
    _shipped(setting, monkeypatch); _fill()
    seed = int(core.DEFAULTS["BUDGET_FLOOR_INR"][0]); floor = float(CL.buy(0.1)[1]); stand = 6960
    for when in (DEC, JAN):
        _clock(monkeypatch, when); _cap(setting, 5800)
        assert seed == int(core.DEFAULTS["BUDGET_CEILING_INR"][0]) == 6370 <= G.cells_most_inr() == 6375, when
        need = G.month_need_inr(full_library=True); assert need == G.month_need_inr() == 8270 > G.cells_most_inr(), (when, need)
        _cap(setting, seed); y = G.yields()                                                              # the seed, not raised: at Rs 117 the floor is short at it
        # from January a Short's two small Flash looks are planned at the 2027 price (K37: costguard uses models._flash_cells)
        assert y["off"] == frozenset() and y["fits"] is False and y["bridge"]["clip_s_max"] == floor and y["bridge"]["short_inr"] == pytest.approx(581.77 if when == DEC else 588.13, abs=0.01) and not _hero_paid()[0], (when, y)      # RULES 15 (V1): the one direction heads every ask and is priced, a few paise a Short
        assert seed < stand <= need <= int(dict(AI.cells(False))["BUDGET_FLOOR_INR"]) == 11500                 # the standing need and the plan's need: inside his tap's cells
        _cap(setting, stand); y = G.yields(); assert y["off"] == frozenset() and y["fits"] and y["bridge"]["clip_s_max"] == floor and _hero_paid()[0], (when, y)
        _cap(setting, stand - 10); y = G.yields()                                                        # the smallest: Rs 10 less and the floor itself is not paid
        assert y["off"] == frozenset() and y["fits"] is False and y["bridge"]["clip_s_max"] == floor and y["bridge"]["short_inr"] > 0 and not _hero_paid()[0], (when, y)
        _cap(setting, need); y = G.yields(); assert y["off"] == frozenset() and y["bridge"] is None and _hero_paid()[0]
        _cap(setting, need - 10); y = G.yields(); assert y["off"] == frozenset() and y["bridge"] and y["fits"]      # Rs 10 less: the reserve bridges it, no tool yields
    assert core.DEFAULTS["SHORTS_PER_MONTH"][0] == "12" and "ELEVEN_BUDGET_OFFER_INR" not in core.DEFAULTS
    assert (core.DEFAULTS["BUDGET_ALL_IN_INR"][0], core.DEFAULTS["GITHUB_MONTH_MOST_INR"][0]) == ("6500", "125")


def test_h8_at_6375_with_an_empty_library_in_a_full_month_everything_is_paid(setting, monkeypatch):
    """MOVED BY JOB 30 E3 (with T24a's true clip price): at Rs 6,375 in a full month everything he hears is ON and every Short and long video is
    planned. While the library is EMPTY its sound line is in the plan too, and even the floor of motion leaves a little uncovered (less than that
    sound line; his line says so) - before, the variety gave way. With the library full the same Rs 6,375 pays everything at the floor.
    MOVED BY JOB 34 Z2 (E4: a dollar is Rs 117; this test pinned that Rs 6,375 pays everything at the floor at Rs 99 - its name is kept): at
    Rs 6,375 everything he hears is still ON and every video planned, but Rs 752 stay uncovered with the library empty and Rs 576 with it full;
    the month's need is Rs 8,440 (it was 7,670). At the cells his Rs 20,000 tap writes (Rs 10,710, JOB 34A A1) everything is paid with no bridge at all."""
    _shipped(setting, monkeypatch); _clock(monkeypatch, JAN); _cap(setting, 6375)
    from whatifs import clipsound as CS
    y = G.yields(); ok, p = _hero_paid(); b = y["bridge"]
    assert y["off"] == frozenset() and EL.picked() and EL.sound_on() and CS.on() and G.split()["fit"] == 12 == G.split()["plan"] and G.max_long_videos() == 4, (y, p["why"])
    # from January a Short's two small Flash looks are planned at the 2027 price (K37: costguard uses models._flash_cells)
    assert not ok and y["fits"] is False and b["clip_s_max"] == CL.buy(0.1)[1] and b["short_inr"] == pytest.approx(758.57, abs=0.01), (y, p["why"])      # RULES 15 (V1): the one direction heads every ask and is priced, a few paise a Short
    got = _buys(monkeypatch); bk = EL._bucket("music", CG.short_shots("A")[3])
    assert EL.piece("music", "A", bk, "SHX5") is not None and got == [("music", "A", bk)]               # the first piece is bought (the reserve's room)
    assert G.month_need_inr() == 8450 and G.budget_figure() == 6375                                       # the month's need; the card never offers more than Rs 6,375
    _fill(); y = G.yields()                                                                               # the library full: Rs 576 short at the floor, nothing he hears yields, 12 Shorts planned
    assert y["off"] == frozenset() and y["fits"] is False and y["bridge"]["short_inr"] == pytest.approx(583.13, abs=0.01) and not _hero_paid()[0] and G.split()["fit"] == 12, y      # RULES 15 (V1): the one direction heads every ask and is priced, a few paise a Short
    _cap(setting, 10710); y = G.yields(); assert y["off"] == frozenset() and y["fits"] and y["bridge"] is None and _hero_paid()[0] and G.split()["fit"] == 12, y      # his tap's cells: paid


def test_h8_the_budget_card_says_the_figure_what_it_buys_what_was_done_and_the_all_in(setting, monkeypatch):
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 5800)
    aid = EL.budget_card(); row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    t = row["text"]
    for w in ("Set Rs 6,375 a month for AI and services", "the new voice on all 4 long videos and 12 Shorts", "real sound on the clips", "music on the Shorts",
              "music reused from a library", "two old monthly agents off", "Your Rs 20,000 for December: AI and services Rs 6,375, GitHub's machines at most Rs 4,797", "the present voice speaks"):
        assert w in t, (w, t)
    lines, _cut = NT.phone_lines(t)
    assert "Your Rs 20,000 for December: AI and services Rs 6,375," in " ".join(lines) and all(len(l) <= NT.PHONE_LINE_CHARS for l in lines), lines
    assert row["buttons"] == '[["Set Rs 6,375", "BUDGETSET 6375"], ["Keep Rs 5,800", "BUDGETSET KEEP"]]', row["buttons"]
    assert EL._budget_answer(row, "BUDGETSET 6500") == NT.UNDONE + "that is not the offered budget" and core.S("BUDGET_CEILING_INR") == "5800"      # never above Rs 6,375
    NT.answer(aid, "BUDGETSET 6375"); assert core.S("BUDGET_FLOOR_INR") == core.S("BUDGET_CEILING_INR") == "6375"


def test_w5_the_budget_reached_alarm_carries_the_cards_tap_never_the_sheet(setting, monkeypatch):
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 5800)
    from whatifs import manage as MG
    monkeypatch.setattr(MG.G, "can_start_episode", lambda: (False, "the month's cap is reached")); assert MG._produce_slot([]) is None
    row = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "money_stop")
    assert "Set Rs 6,375" in row["buttons"] and "Settings tab" not in row["text"] and "Your Rs 20,000 for December: AI and services Rs 6,375," in row["text"], row
    NT.answer(row["id"], "BUDGETSET 6375"); assert core.S("BUDGET_CEILING_INR") == "6375"
    assert MG._produce_slot([]) is None and len([r for r in core.store().rows("Owner_Actions") if r["kind"] == "money_stop"]) == 1      # once a month


def test_h8_the_push_january_is_9000_all_in_and_its_shorts_are_priced(setting, monkeypatch):
    """THE PUSH after his Start: January's Rs 9,000 all-in = Rs 8,875 for the cap cells (GitHub's most kept out); the plan prices the Shorts the
    push makes and keeps the winner's part out; with every tool on and the library full nothing he hears yields and the hero is paid.
    MOVED BY JOB 30 E3: the push makes 27 Shorts from the 1st (job 26's P4: 6 a week in January; this pin read 23), and at the true clip price
    (T24a) the month's need with 25 s of moving clip in each is above the push's limit - the moving seconds give way, never what he hears.
    MOVED BY JOB 34 Z2 (E4: a dollar is Rs 117; this test pinned that the push's January pays the hero at the floor at Rs 99): the need is
    Rs 12,030 (it was 10,970) and at Rs 8,875 the floor itself leaves Rs 576 uncovered - nothing he hears yields, the 27 stay planned, the
    month's money stop holds the last of them. No limit is raised by code (DUET/FIT_JOB_34.md has the month's figures after his tap).
    MOVED BY JOB 53 item 2: January counts 23 until December's first tries earn 27 - with nothing measured here, 23 Shorts and Rs 11,270.
    25 Dec 2026: the code no longer decides 23 or 27: January is 27 by its rate, Rs 12,030 and Rs 576 uncovered.
    26 Dec 2026 (ruling 28): the push's money and counts end with December. His Start as shipped writes December alone and January is the plain month: the first block. The rest holds the push's January, for the month it was written with."""
    from whatifs import push as PU
    _shipped(setting, monkeypatch); _fill(); _cap(setting, 5800)
    start = dt.datetime(2026, 12, 13, 6, tzinfo=dt.timezone.utc); _clock(monkeypatch, start); assert PU.start(start)
    _clock(monkeypatch, JAN); y = G.yields()
    # January as shipped: the cap is his cells' 5,800, the count 12, no winner's part. Left for the hero's seconds: 5,800 - the maintenance 100 - the earmark 200 - the thinking caps 610 = 4,890, less the reserve 300,
    # 4 long films x 639.84 x 1.1 and 12 Shorts x 88.535 = 712.28. The seconds (4 x 108 x 1.1 + 12 x 25 = 775.2 at USD 0.035 and Rs 117) cost 3,174.44: need = 5,800 + 3,174.44 - 712.28 = 8,262.16, up to the next ten.
    # Uncovered: what the standing test reads at the seed 6,370 (581.28) and the 570 this cap is under it.
    # from January a Short's two small Flash looks are planned at the 2027 price (K37: costguard uses models._flash_cells)
    assert G.cap_inr() == 5800 and G.push_shorts(12) == 12 and PU.winner_part() == 0 and G.month_need_inr() == 8270 and y["off"] == frozenset() and y["bridge"]["short_inr"] == pytest.approx(588.13 + 570, abs=0.01), y      # RULES 15 (V1): the one direction heads every ask and is priced, a few paise a Short
    PU.stop("the walk again", start); monkeypatch.setattr(PU, "LAST_MONTH", "2027-01"); _clock(monkeypatch, start); assert PU.start(start)
    _clock(monkeypatch, JAN)
    assert G.cap_inr() == 8875 and G.push_shorts(12) == 27 and PU.winner_part() == 900
    with G.assume((), None): p = G.plan_parts()
    y = G.yields(); b = y["bridge"]
    assert p["n_short"] == 27 and y["off"] == frozenset() and all(G.tool_on(i) for i in ALL5) and y["fits"] is False and not _hero_paid()[0], y
    assert G.month_need_inr() == 12050 > G.cap_inr() and b["clip_s_max"] == CL.buy(0.1)[1] and b["short_inr"] == pytest.approx(591.58, abs=0.01) and b["reserve_inr"] == core.S("MONTH_RESERVE_INR", float), (G.month_need_inr(), b)      # MOVED BY JOB 53 item 2 (his item 873): January counts 23 until December's first tries earn 27 (nothing is measured here) - 23 Shorts, need Rs 11,270 (was 27, Rs 12,030), Rs 149.65 uncovered (was 577.41)


# ------------------------------------------------------------------ the desk's ruling: THE COUNT IS NEVER REDUCED (on head governor.split made 11 of 12)
def test_count_never_reduced_his_5800_in_january_the_reserve_bridges_and_the_card_goes_once(setting, monkeypatch):
    """MOVED BY JOB 30 E3 (with T24a's true clip price): at his Rs 5,800 the gap is past the reserve and past the floor of motion - the count is
    still never reduced: 12 Shorts and 4 long videos stay planned, everything he hears stays on, the whole reserve and the shortest clips bridge
    what they can, and his one line says the rupees that stay uncovered. The reserve ALONE bridges a gap under its Rs 300 (here: Rs 200 under the
    plan's need), and the card still goes once. Before: at Rs 5,800 the tools yielded and the reserve alone bridged the rest."""
    from whatifs import shorts2 as SH
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, JAN); _cap(setting, 5800)
    y = G.yields(); br = y["bridge"]; sp = G.split(JAN); res = core.S("MONTH_RESERVE_INR", float)
    assert y["off"] == frozenset() and not y["fits"] and br and br["reserve_inr"] == res < br["gap_inr"] and br["clip_s_max"] == CL.buy(0.1)[1] and br["short_inr"] > 0, y
    assert sp["fit"] == sp["plan"] == 12 and sp["fits"] and sp["reserve_bridge_inr"] == round(br["reserve_inr"]) and sp["bridge"] == br, sp      # the count: never fewer for want of the plan's money
    assert "money pays" not in SH.cadence(JAN, skip_wait=True)[1]
    aid = G.yield_tell(JAN); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]
    assert f"Rs 5,800 this month is Rs {br['gap_inr']:,.0f} short of the plan" in t and f"all 12 Shorts and 4 long videos are still planned, but Rs {br['short_inr']:,.0f} stays uncovered" in t, t
    assert "it also brings back" not in t and "Tap Set Rs 6,375 to cover Rs 575 of it" in t and "Your Rs 20,000 for January: AI and services Rs 6,375," in t and "Rs 13,500 of your Rs 20,000 are the pipeline's; the rest is yours." in t, t
    need = G.month_need_inr(); _cap(setting, need - 200)                                                 # a gap under the reserve: the reserve alone, no cut
    y = G.yields(); br = y["bridge"]; sp = G.split(JAN)
    assert y["fits"] and br and 0 < br["reserve_inr"] == br["gap_inr"] < res and br["cut_s"] == 0 and br["clip_s_max"] is None and br["short_inr"] == 0, y
    assert sp["fit"] == sp["plan"] == 12 and sp["fits"] and sp["reserve_bridge_inr"] == round(br["reserve_inr"]) and sp["bridge"] == br, sp      # the reserve's read-out shows the bridge
    from whatifs import dash as D
    assert D._money()["reserve_line"] == f"Month's reserve: Rs {br['reserve_inr']:,.0f} of Rs 300 holds this month's plan until your budget tap", D._money()
    assert _hero_paid()[0] and G.line_usd_s() >= CL.hero_usd_s() and "money pays" not in SH.cadence(JAN, skip_wait=True)[1]      # E3: the line is the hero's price itself (no margin needed)
    aid = G.yield_tell(JAN); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]
    assert f"Rs {need - 200:,.0f} this month is Rs {br['gap_inr']:,.0f} short of the plan" in t and "all 12 Shorts and 4 long videos are still made" in t, t
    assert "The month's reserve covers the gap." in t and "Tap Set" not in t and "It is the most until your Rs 20,000 a month is set." in t, t      # above his most already: no tap is offered, said so
    lines, cut = NT.phone_lines(t); assert lines[0].endswith("still made.") and all(len(l) <= NT.PHONE_LINE_CHARS for l in lines), lines
    assert G.yield_tell(JAN) == aid                                                                       # once
    _cap(setting, need)                                                                                   # raised to the plan's need: no card, no bridge, every tool on
    assert G.yield_tell(JAN) is None and not [r for r in NT.open_rows() if str(r.get("dedupe_key") or "").startswith("budget|")]
    y = G.yields(); assert y["bridge"] is None and y["off"] == frozenset() and y["fits"] and G.split(JAN)["reserve_bridge_inr"] == 0 and D._money()["reserve_line"] is None


def test_count_never_reduced_a_gap_past_the_reserve_shrinks_every_shorts_clip_seconds_never_the_count(setting, monkeypatch):
    """MOVED BY JOB 30 E3 (with T24a's true clip price): the gap past the reserve is met at the seed Rs 6,370 now (this test read Rs 5,350, where
    the tools had yielded first): every Short's clip seconds shrink, the count never; the hero is paid; a long video's plan is not touched.
    MOVED BY JOB 34 Z2 (E4: a dollar is Rs 117; this test pinned the seed as the limit where the floor fits): that limit is Rs 6,960 now, in
    this test's own Sheet (the seed stays Rs 6,370), and the plan's own need is Rs 8,270 (it was 7,520)."""
    from whatifs.org import shortseat as SEAT
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, JAN); _cap(setting, 8270)                # the plan's own need: nothing bridged
    n0, long0 = SEAT.clip_count(), [l["n"] for l in CG.lines("long") if l["key"] == "hero_clips"]
    assert G.yields()["bridge"] is None
    _cap(setting, 6960)
    y = G.yields(); br = y["bridge"]; sp = G.split(JAN)
    assert y["off"] == frozenset() and br["gap_inr"] > core.S("MONTH_RESERVE_INR", float) >= br["reserve_inr"] > 0 and br["cut_s"] > 0 and br["short_inr"] == 0 and br["clip_s_max"] < br["clip_s_was"] <= core.S("SHORT_CLIP_S_MAX", float), br      # whole clips: the cut may leave part of the reserve free
    assert br["clip_s_max"] >= int(CL.buy(0.1)[1]) and 1 <= SEAT.clip_count() < n0 and G.short_clip_s_max() == br["clip_s_max"], (br, SEAT.clip_count(), n0)      # never under the first sight's clip
    assert sp["fit"] == sp["plan"] == 12, sp                                                              # 12 Shorts with fewer clip seconds each, never 11
    from whatifs import dash as D
    assert D._money()["reserve_line"].endswith(f"until your budget tap; every Short has at most {br['clip_s_max']:.0f} s of moving clip, not {br['clip_s_was']:.0f}"), D._money()
    assert [l["n"] for l in CG.lines("long") if l["key"] == "hero_clips"] == long0                        # a long video's plan is not touched
    assert _hero_paid()[0]
    aid = G.yield_tell(JAN); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]
    assert f"The reserve and shorter clips cover the gap: at most {br['clip_s_max']:.0f} s of moving clip in every Short, not {br['clip_s_was']:.0f}." in t and "Rs 6,960 this month is" in t and "all 12 Shorts" in t, t
    assert "Until you tap" not in t and "Tap Set" not in t, t                                             # JOB 34 Z2: this limit is above his old most already - no tap of the old cells is offered
    _cap(setting, 6370); aid = G.yield_tell(JAN); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]      # at the seed itself (not raised): the floor is short, and the old cells' tap says what it covers
    assert "Until you tap, the reserve and shorter clips cover the rest: at most 5 s of moving clip in every Short, not 25." in t and "Rs 6,370 this month is" in t and "all 12 Shorts" in t, t
    assert "Tap Set Rs 6,375 to cover Rs 5 of it" in t, t                                                 # E3: his most is Rs 5 above the seed - the tap's sentence says what it covers
    lines, cut = NT.phone_lines(t); assert lines[2].startswith("Tap Set Rs") and all(len(l) <= NT.PHONE_LINE_CHARS for l in lines), lines


