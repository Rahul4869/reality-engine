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

