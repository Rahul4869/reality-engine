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
    ab = his Sheet after Setup's JOB 3 switch (manage.j3_short_formats): formats A 50 / B 50."""
    monkeypatch.setenv("FAL_KEY", MADE_UP)
    for k, (v, desc) in core.DEFAULTS.items():
        if str(desc).lower().startswith("auto"): continue
        if str(core.S(k)) != str(v): setting(k, v)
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


# ------------------------------------------------------------------ h3 / h4: the rehearsal's money with the tools on (Duet's test idea, re-typed)
@pytest.mark.parametrize("pick", ["google", "eleven"])
def test_h3_every_cell_as_shipped_with_fals_key_the_clip_market_pays_the_hero(setting, monkeypatch, pick):
    """Duet job 11's soak (re-typed): every cell as it ships with fal's key present - the control with Google's voice and the shipped pick, the new
    voice: the clip market still picks the hero model and the month's plan pays it (tools/rehearsal.py's THE MONEY). On head 8015d81 the new voice
    put the line under the hero (the seed limit Rs 5,350, 8 Shorts) and the month made fewer Shorts."""
    _shipped(setting, monkeypatch, ab=False); setting("VOICE_ENGINE_PICK", pick); _forget()
    ok, p = _hero_paid()
    assert ok and G.line_usd_s() >= CL.hero_usd_s() - 1e-9, (pick, G.line_usd_s(), p and p["why"])
    assert G.split()["fit"] == core.S("SHORTS_PER_MONTH", int) == 12


# ------------------------------------------------------------------ h2: what yields, in its order - never a video, a Short or a hero second
def test_h2_his_5800_the_tools_yield_in_order_and_every_short_is_made(setting, monkeypatch):
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, DEC)
    seen = {}
    for c in (5800, 5850, 5900, 6000, 6200, 6370, 6375):
        _cap(setting, c); y = G.yields(); seen[c] = sorted(y["off"])
        ok, p = _hero_paid()
        assert ok and y["fits"] and G.split()["fit"] == 12 and G.max_long_videos() == 4, (c, seen[c], p and p["why"])      # never a Short, never the hero
    assert seen[5800] == ALL5 and seen[5900] == ["short_music", "sound_variety", "voice_long", "voice_short"]      # (3) the clips' own sound came back first at Rs 5,810
    assert seen[6000] == seen[6200] == ["sound_variety", "voice_long"] and seen[6370] == seen[6375] == []                # (2) the Shorts' voice and music at Rs 5,910
    order = [i for s in G.YIELD_STEPS for i in s]
    assert order == ["sound_variety", "voice_long", "voice_short", "short_music", "clip_sound"]
    _cap(setting, 6000)                                                     # what yields is what the cost model prices and what make time does
    long_voice = next(l for l in CG.lines("long") if l["key"] == "voice"); short_voice = next(l for l in CG.lines("short", fmt="A") if l["key"] == "voice")
    assert long_voice["item"] == "gemini_tts" and short_voice["item"] == "eleven_tts" and not G.tool_on("voice_long") and G.tool_on("voice_short")
    from whatifs import clipsound as CS, voice as V
    assert CS.on()
    monkeypatch.setattr(V, "_gemini_wanted", lambda *a: True)
    assert V._eleven_wanted(None, None, "EP1") is False and V._eleven_wanted(None, None, "SH1|short") is True
    _cap(setting, 5800); assert not CS.on() and V._eleven_wanted(None, None, "SH1|short") is False


def test_h2_one_plain_line_names_the_tap_and_leaves_by_itself(setting, monkeypatch):
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, DEC); _cap(setting, 5800)
    aid = G.yield_tell(DEC)
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert row["kind"] == "budget" and NT.klass("budget") == NT.CARD and NT.group("budget") == "money" and len(NT.name("budget")) <= 24
    t = row["text"]
    assert "Google's voice" in t and "Tap Set Rs 6,375" in t and "all 4 long videos and 12 Shorts are made either way" in t and "Sheet" not in t, t      # JOINB J3: ONE figure - governor.budget_figure (the need with the month's sound, never above Rs 6,375)
    assert '["Set Rs 6,375", "BUDGETSET 6375"]' in row["buttons"], row["buttons"]
    lines, _cut = NT.phone_lines(t)
    assert "Tap Set Rs 6,375" in " ".join(lines) and all(len(l) <= NT.PHONE_LINE_CHARS for l in lines), lines      # the tap is on his phone, not only on the dashboard
    assert G.yield_tell(DEC) == aid                                         # once: the same yields, the same row
    NT.answer(aid, "BUDGETSET 6375")                                        # his one tap: the cells, then the line leaves by itself
    assert core.S("BUDGET_FLOOR_INR") == core.S("BUDGET_CEILING_INR") == "6375" and G.yields()["off"] == frozenset()
    assert not [r for r in NT.open_rows() if str(r.get("dedupe_key") or "").startswith("budget|")]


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
    month (the library full) still needs the seed, under Rs 6,375, with nothing yielding; while it fills, the sound variety alone gives way."""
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
    need = G.month_need_inr(full_library=True); assert need == G.month_need_inr() <= 6375, need                                # the standing need: unmoved
    _cap(setting, need); assert G.yields()["off"] == frozenset()


def test_h7_the_variety_yields_only_as_far_as_the_hero_needs(setting, monkeypatch):
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 6375)                        # an EMPTY library: the month's need is Rs 6,520
    y = G.yields()
    assert y["off"] == frozenset() and 0 < y["variety_usd"] < 1.5 and G.line_usd_s() == pytest.approx(CL.hero_usd_s(), abs=1e-4)
    assert G.variety_left_usd() == pytest.approx(y["variety_usd"], abs=1e-4) and _hero_paid()[0]
    _cap(setting, 6520); assert G.yields()["variety_usd"] == 1.5


def _buys(monkeypatch):
    got = []
    monkeypatch.setattr(EL, "_buy", lambda kind, mood, bucket, seed, sr: (got.append((kind, mood, bucket)), __import__("numpy").ones(48000, dtype="float32"))[1])
    monkeypatch.setattr(EL, "_load", lambda r, sr: __import__("numpy").full(48000, 0.5, dtype="float32"))
    return got


def test_h7_a_yield_stops_buying_never_playing_a_kept_piece(setting, monkeypatch):
    """The desk's correction: music yielded with a piece on file = the bed plays (the kept piece) and nothing is bought."""
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _fill(1, kinds=("music",)); _cap(setting, 5800)
    assert not G.tool_on("short_music") and EL.sound_on()                                                  # the sound stays on: only a buy is refused
    got = _buys(monkeypatch); b = EL._bucket("music", CG.short_shots("A")[3])
    assert EL.piece("music", "A", b, "SHX1") is not None and got == []


def test_h7_music_yielded_with_an_empty_library_no_bed_no_buy_and_the_line_says_so(setting, monkeypatch):
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 5800)
    got = _buys(monkeypatch); b = EL._bucket("music", CG.short_shots("A")[3])
    assert EL.piece("music", "A", b, "SHX2") is None and got == []
    aid = G.yield_tell(DEC); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]
    assert "music for Shorts (none on file yet: the code-made sound plays)" in t and "Tap Set Rs 6,375" in t, t


def test_h7_a_variety_piece_is_bought_only_while_the_sound_line_holds_its_price(setting, monkeypatch):
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _fill(1, kinds=("music",)); _cap(setting, 6520)
    got = _buys(monkeypatch); b = EL._bucket("music", CG.short_shots("A")[3])
    assert G.variety_left_usd() >= EL._price("music", b) and EL.piece("music", "A", b, "SHX3") is not None and got == [("music", "A", b)]
    _cap(setting, 6000); got.clear()                                                                      # the variety yielded: a kept piece plays
    assert G.variety_left_usd() == 0 and EL.piece("music", "A", b, "SHX4") is not None and got == []


# ------------------------------------------------------------------ h8: the figures
def test_h8_the_standing_need_is_the_seed_and_under_his_ceiling(setting, monkeypatch):
    _shipped(setting, monkeypatch); _fill()
    for when in (DEC, JAN):
        _clock(monkeypatch, when); _cap(setting, 5800)
        need = G.month_need_inr(full_library=True)
        assert need == int(core.DEFAULTS["BUDGET_FLOOR_INR"][0]) == int(core.DEFAULTS["BUDGET_CEILING_INR"][0]) == 6370 <= G.cells_most_inr() == 6375, (when, need)
        _cap(setting, need); assert G.yields()["off"] == frozenset() and _hero_paid()[0]
        _cap(setting, need - 10); assert G.yields()["off"]                                               # the smallest: Rs 10 less and a tool yields
    assert core.DEFAULTS["SHORTS_PER_MONTH"][0] == "12" and "ELEVEN_BUDGET_OFFER_INR" not in core.DEFAULTS
    assert (core.DEFAULTS["BUDGET_ALL_IN_INR"][0], core.DEFAULTS["GITHUB_MONTH_MOST_INR"][0]) == ("6500", "125")


def test_h8_at_6375_with_an_empty_library_in_a_full_month_everything_is_paid(setting, monkeypatch):
    _shipped(setting, monkeypatch); _clock(monkeypatch, JAN); _cap(setting, 6375)
    from whatifs import clipsound as CS
    y = G.yields(); ok, p = _hero_paid()
    assert ok and y["off"] == frozenset() and EL.picked() and EL.sound_on() and CS.on() and G.split()["fit"] == 12 == G.split()["plan"] and G.max_long_videos() == 4, (y, p["why"])
    got = _buys(monkeypatch); b = EL._bucket("music", CG.short_shots("A")[3])
    assert EL.piece("music", "A", b, "SHX5") is not None and got == [("music", "A", b)]                 # the first piece is bought (the reserve's room)
    assert G.month_need_inr() == 6520 and G.budget_figure() == 6375                                       # the month's need; the card never offers more than Rs 6,375


def test_h8_the_budget_card_says_the_figure_what_it_buys_what_was_done_and_the_all_in(setting, monkeypatch):
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 5800)
    aid = EL.budget_card(); row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    t = row["text"]
    for w in ("Set Rs 6,375 a month for AI and services", "the new voice on all 4 long videos and 12 Shorts", "real sound on the clips", "music on the Shorts",
              "music reused from a library", "two old monthly agents off", "Rs 6,375 + GitHub's machines = your Rs 6,500", "the present voice speaks"):
        assert w in t, (w, t)
    lines, _cut = NT.phone_lines(t)
    assert "Rs 6,375 + GitHub's machines = your Rs 6,500" in " ".join(lines) and all(len(l) <= NT.PHONE_LINE_CHARS for l in lines), lines
    assert row["buttons"] == '[["Set Rs 6,375", "BUDGETSET 6375"], ["Keep Rs 5,800", "BUDGETSET KEEP"]]', row["buttons"]
    assert EL._budget_answer(row, "BUDGETSET 6500") == NT.UNDONE + "that is not the offered budget" and core.S("BUDGET_CEILING_INR") == "5800"      # never above Rs 6,375
    NT.answer(aid, "BUDGETSET 6375"); assert core.S("BUDGET_FLOOR_INR") == core.S("BUDGET_CEILING_INR") == "6375"


def test_w5_the_budget_reached_alarm_carries_the_cards_tap_never_the_sheet(setting, monkeypatch):
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, 5800)
    from whatifs import manage as MG
    monkeypatch.setattr(MG.G, "can_start_episode", lambda: (False, "the month's cap is reached")); assert MG._produce_slot([]) is None
    row = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "money_stop")
    assert "Set Rs 6,375" in row["buttons"] and "Settings tab" not in row["text"] and "Rs 6,375 + GitHub's machines = your Rs 6,500" in row["text"], row
    NT.answer(row["id"], "BUDGETSET 6375"); assert core.S("BUDGET_CEILING_INR") == "6375"
    assert MG._produce_slot([]) is None and len([r for r in core.store().rows("Owner_Actions") if r["kind"] == "money_stop"]) == 1      # once a month


def test_h8_the_push_january_is_9000_all_in_and_its_shorts_are_priced(setting, monkeypatch):
    """THE PUSH after his Start: January's Rs 9,000 all-in = Rs 8,875 for the cap cells (GitHub's most kept out); the plan prices the Shorts the
    push makes (23 from the 1st) and keeps the winner's part out; with every tool on and the library full nothing yields and the hero is paid."""
    from whatifs import push as PU
    _shipped(setting, monkeypatch); _fill(); _cap(setting, 5800)
    start = dt.datetime(2026, 12, 13, 6, tzinfo=dt.timezone.utc); _clock(monkeypatch, start); assert PU.start(start)
    _clock(monkeypatch, JAN)
    assert G.cap_inr() == 8875 and G.push_shorts(12) == 23 and PU.winner_part() == 900
    with G.assume((), None): p = G.plan_parts()
    from whatifs import costguard as CG                                                   # THE ONE PR (the desk's ruling (b)): each Short's first line is judged once on Flash
    assert p["n_short"] == 23 and G.yields()["off"] == frozenset() and _hero_paid()[0] and G.month_need_inr() == round(8720 + 23 * CG.hook_call_inr("judge"))      # 8730: a pin moved by design


# ------------------------------------------------------------------ the desk's ruling: THE COUNT IS NEVER REDUCED (on head governor.split made 11 of 12)
def test_count_never_reduced_his_5800_in_january_the_reserve_bridges_and_the_card_goes_once(setting, monkeypatch):
    from whatifs import shorts2 as SH
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, JAN); _cap(setting, 5800)
    y = G.yields(); br = y["bridge"]; sp = G.split(JAN)
    assert not y["fits"] and br and 0 < br["reserve_inr"] == br["gap_inr"] < core.S("MONTH_RESERVE_INR", float) and br["cut_s"] == 0 and br["short_inr"] == 0, y
    assert sp["fit"] == sp["plan"] == 12 and sp["fits"] and sp["reserve_bridge_inr"] == round(br["reserve_inr"]) and sp["bridge"] == br, sp      # the reserve's read-out shows the bridge
    from whatifs import dash as D
    assert D._money()["reserve_line"] == f"Month's reserve: Rs {br['reserve_inr']:,.0f} of Rs 300 holds this month's plan until your budget tap", D._money()
    assert _hero_paid()[0] and G.line_usd_s() >= CL.hero_usd_s() - 1e-9 and "money pays" not in SH.cadence(JAN, skip_wait=True)[1]
    aid = G.yield_tell(JAN); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]
    assert f"Rs 5,800 this month is Rs {br['gap_inr']:,.0f} short of the plan" in t and "all 12 Shorts and 4 long videos are still made" in t, t
    assert "Until you tap, the month's reserve covers the gap." in t and "Tap Set Rs 6,375 to cover it; it also brings back the new voice" in t and "Rs 6,375 + GitHub's machines = your Rs 6,500" in t, t      # the library full: the month's need
    lines, cut = NT.phone_lines(t); assert lines[0].endswith("still made.") and lines[2].startswith("Tap Set Rs 6,375") and all(len(l) <= NT.PHONE_LINE_CHARS for l in lines), lines
    assert G.yield_tell(JAN) == aid                                                                       # once
    _cap(setting, 6375)                                                                                   # raised: no card, no bridge, every tool on
    assert G.yield_tell(JAN) is None and not [r for r in NT.open_rows() if str(r.get("dedupe_key") or "").startswith("budget|")]
    y = G.yields(); assert y["bridge"] is None and y["off"] == frozenset() and y["fits"] and G.split(JAN)["reserve_bridge_inr"] == 0 and D._money()["reserve_line"] is None


def test_count_never_reduced_a_gap_past_the_reserve_shrinks_every_shorts_clip_seconds_never_the_count(setting, monkeypatch):
    from whatifs.org import shortseat as SEAT
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, JAN); _cap(setting, 6375)
    n0, long0 = SEAT.clip_count(), [l["n"] for l in CG.lines("long") if l["key"] == "hero_clips"]
    _cap(setting, 5350)
    y = G.yields(); br = y["bridge"]; sp = G.split(JAN)
    assert br["gap_inr"] > core.S("MONTH_RESERVE_INR", float) >= br["reserve_inr"] > 0 and br["cut_s"] > 0 and br["short_inr"] == 0 and br["clip_s_max"] < br["clip_s_was"] <= core.S("SHORT_CLIP_S_MAX", float), br      # whole clips: the cut may leave part of the reserve free
    assert br["clip_s_max"] >= int(CL.buy(0.1)[1]) and 1 <= SEAT.clip_count() < n0 and G.short_clip_s_max() == br["clip_s_max"], (br, SEAT.clip_count(), n0)      # never under the first sight's clip
    assert sp["fit"] == sp["plan"] == 12, sp                                                              # 12 Shorts with fewer clip seconds each, never 11
    from whatifs import dash as D
    assert D._money()["reserve_line"].endswith(f"until your budget tap; every Short has at most {br['clip_s_max']:.0f} s of moving clip, not {br['clip_s_was']:.0f}"), D._money()
    assert [l["n"] for l in CG.lines("long") if l["key"] == "hero_clips"] == long0                        # a long video's plan is not touched
    assert _hero_paid()[0]
    aid = G.yield_tell(JAN); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]
    assert f"Until you tap, the reserve and shorter clips cover the gap: at most {br['clip_s_max']:.0f} s of moving clip in every Short, not {br['clip_s_was']:.0f}." in t and "Rs 5,350 this month is" in t and "all 12 Shorts" in t, t
    lines, cut = NT.phone_lines(t); assert lines[2].startswith("Tap Set Rs") and all(len(l) <= NT.PHONE_LINE_CHARS for l in lines), lines
