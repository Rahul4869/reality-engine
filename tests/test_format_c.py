"""PART B LIST C (the desk, 12 Dec 2026; NOTES/LIVE_AUDIT/TOOLS_PARTB_FORMATC_BRIEF.md) - FORMAT C "The whole story": the whole what-if inside one Short
of about 2:00 to 2:45, built on the machinery of the scenes formats A and B. Every rule is proven both ways: it passes when kept and fails when broken."""
import json, os, re
from whatifs import core, contract as CON, formats as FMT, shorts2 as SH, fakes as FK, shortab as AB, costguard as CG
from whatifs.org import shortseat as SEAT


def script(fmt="C", premise="What if the Moon left tonight?", before=""):
    """The offline writer's Short in a format."""
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))


# ------------------------------------------------------------------ C1: the format is data, its cells as A's, ships off
def test_c1_format_c_is_data_with_its_own_cells_and_ships_off(setting):
    c = FMT.SHORTS["C"]
    assert (c["name"], c["camera"], c["label"], c["ending"], c["scenes"], c["caption_words"], c["top_s"], c["hooks"]) == ("The whole story", "scenes", "clock", "whole", (30, 42), 2, 3.0, ("you_pov",))
    assert c["turn"] == FMT.SHORTS["B"]["turn"] and set(c["fits"]) == set(FMT.SHORTS["A"]["fits"]) | set(FMT.SHORTS["B"]["fits"])      # every family A or B fits
    assert (core.DEFAULTS["SHORT_SHARE_C"][0], core.DEFAULTS["SHORT_MIN_S_C"][0], core.DEFAULTS["SHORT_MAX_S_C"][0]) == ("0", "125", "165")
    assert FMT.scenes_cells("C") == (0, 125.0, 165.0) and FMT.short_len("C") == (125.0, 165.0) and "C" not in FMT.short_shares()      # ships 0, as A and B
    setting("SHORT_SHARE_C", "40"); assert FMT.short_shares().get("C") == 40
    setting("SHORT_MAX_S_C", "200"); assert FMT.short_len("C") == (125.0, FMT.PLATFORM_MAX_S) == (125.0, 178.0)      # never past the platform's three minutes
    assert FMT.short_len("A") == (28.0, 35.0) and FMT.short_len("B") == (50.0, 64.0)                                    # A and B as before
    assert FMT.short_scale("A") == FMT.short_scale("B") == FMT.short_scale("S1") == 1.0 and FMT.short_scale("C") == 42 / 16
    assert FMT.short_tokens("A") == FMT.short_tokens("B") == 1500 and FMT.short_tokens("C") == 3938


# ------------------------------------------------------------------ C5: the money - C's writing priced honestly; the mix yields before any tool (rule h10)
def mix(setting, a=33, b=33, c=34, n=12):
    for k in ("S1", "S2", "S3"): setting("SHORT_SHARE_" + k, "0")
    setting("SHORT_SHARE_A", str(a)); setting("SHORT_SHARE_B", str(b)); setting("SHORT_SHARE_C", str(c)); setting("SHORTS_PER_MONTH", str(n))


def test_c5_a_whole_story_is_priced_from_the_same_cells_its_writing_for_its_scenes(setting):
    L = {f: {l["key"]: l for l in CG.lines("short", fmt=f)} for f in ("A", "B", "C")}
    w = core.S("REPLAN_SHORT_INR", float)
    assert L["A"]["writing"]["inr"] == L["B"]["writing"]["inr"] == w and abs(L["C"]["writing"]["inr"] - w * 42 / 16) < 0.01      # A and B as before
    assert L["C"]["hero_clips"]["n"] == L["A"]["hero_clips"]["n"] and L["C"]["hero_clips"]["unit_inr"] == L["A"]["hero_clips"]["unit_inr"]      # the same paid seconds
    assert L["C"]["pictures"]["n"] > L["A"]["pictures"]["n"] and L["C"]["voice"]["inr"] > L["A"]["voice"]["inr"]                  # a still a scene, the voice by the second
    assert "sound" not in L["C"]                                                                                                   # a whole story never buys a sound
    assert CG.total(CG.lines("short", fmt="C")) > CG.total(CG.lines("short", fmt="B")) > CG.total(CG.lines("short", fmt="A"))


def drawn(monkeypatch, setting, free_for):
    """Twelve Shorts drawn one after another in a month whose money leaves room for `free_for` more whole stories (the month's free money set so)."""
    from whatifs import governor as G
    made = []
    monkeypatch.setattr(SH, "_rows", lambda: list(made))
    monkeypatch.setattr(SH, "_made", lambda r: True); monkeypatch.setattr(SH, "_kept", lambda r: False)
    mix(setting); w0 = FMT.whole_carried(); extra = w0["c_inr"] - w0["other_inr"]; assert extra > 0, w0
    real = G.month_fit
    monkeypatch.setattr(G, "month_fit", lambda nl, ns, extra_inr=0.0, now=None: dict(real(nl, ns, extra_inr, now), free_inr=round((free_for - sum(r["format"] == "C" for r in made)) * extra + 1.0), short_left=12 - len(made)))      # a C made has spent its extra
    hist = []
    for i in range(12):
        f = FMT.short_pick(f"SH{i:03d}", hist); hist.insert(0, f)
        made.append({"id": f"SH{i:03d}", "format": f, "ts": core.iso()})
    return hist


def test_c5_rule_h10_the_mix_yields_before_any_tool(setting, monkeypatch):
    h = drawn(monkeypatch, setting, 2)
    assert len(h) == 12 and h.count("C") == 2 and set(h) <= {"A", "B", "C"}, h                              # room for two more: two whole stories, then A and B
    assert FMT.whole_carried()["wanted"] == 4 and FMT.whole_note() == "the plan carries 2 whole stories this month; 4 were wanted" + FMT.whole_note().split("4 were wanted")[1]
    assert core.S("WHOLE_CARRIED").startswith("2 of 4|")


def test_c5_rule_h10_no_room_no_whole_story_and_twelve_shorts_still(setting, monkeypatch):
    from whatifs import governor as G
    h = drawn(monkeypatch, setting, 0)
    assert len(h) == 12 and "C" not in h and h.count("A") == 6 and h.count("B") == 6, h                       # 12 Shorts, none of them C
    w = FMT.whole_carried(); assert (w["carried"], w["wanted"]) == (0, 4)
    note = FMT.whole_note(); assert note.startswith("the plan carries 0 whole stories this month; 4 were wanted"), note
    a_b = (CG.total(CG.lines("short", fmt="A")) + CG.total(CG.lines("short", fmt="B"))) / 2
    assert abs(G.short_inr() - a_b) < 0.05                                                                    # the month's plan counts the Shorts it will make: A and B


def test_c5_c_at_zero_changes_nothing(setting):
    from whatifs import governor as G
    sh = FMT.short_shares(); assert "C" not in sh and FMT.plan_shares() == sh and FMT.whole_carried()["wanted"] == 0 and FMT.whole_note() == ""
    assert FMT.short_pick("SH1", ["S1", "S2"]) in ("S1", "S2", "S3") and G.short_inr() > 0
