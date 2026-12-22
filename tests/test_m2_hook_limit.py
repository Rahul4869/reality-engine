"""T2 (job 26): ONE hook number - the words the writer is told, the words the one fix asks for and the words the offline writer writes are the
same number, computed from the pace and the hook's deadline (never above the aim or the gate's limit)."""
import json
from whatifs import formats as FMT, fakes as FK
from whatifs.core import S
from whatifs.org import shortseat as SEAT


def _script(fmt, premise="What if the Moon left tonight?", before=""):
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))


def _pace(setting):
    setting("SHORT_WPS", "3.0"); setting("SHORT_HOOK_WORDS_AIM", "10"); setting("COLD_WHY", "")


def test_the_writer_the_lint_and_the_gate_share_one_number(setting):
    _pace(setting)
    br = FMT.short_brief("A")
    assert "at most 10 words" in br and "(about 10 words" in br, br[br.index("hook"):][:300]      # THE BEAT SHEET (22 Dec 2026): 7 words by 3 s before; the aim is 10 and the voice may take 3.6 s from its start at 0.25
    assert SEAT.hook_words() == 10 == min(10, 12, int((3.6 - SEAT.LEAD_S) * 3.0))


def test_a_hook_sentence_one_word_over_is_caught_before_the_voice(setting):
    _pace(setting)
    sc = _script("A"); sc["beats"][0]["line"] = "A tiny moon landed on your kitchen table and hummed quietly. The cups slide."
    assert len(SEAT.hook(sc).split()) == 11
    assert [x for x in SEAT.script_issues(sc, "A") if x.startswith("THE HOOK")], SEAT.script_issues(sc, "A")


def test_every_fake_hook_is_inside_the_number(setting):
    for fmt in ("A", "B", "C"):
        for before in ("", f"{fmt}:x"):
            for premise in ("What if the Moon left tonight?", "What if rain fell upward for an hour?", "What if a black hole appeared on your table?"):
                sc = _script(fmt, premise, before)
                n = min(S("SHORT_HOOK_WORDS_AIM", int), S("SHORT_HOOK_WORDS_MAX", int), int((S("SHORT_HOOK_BY_S", float) - SEAT.LEAD_S) * SEAT._wps()))      # the one number, by hand
                assert len(SEAT.hook(sc).split()) <= n, (fmt, before, n, SEAT.hook(sc))
                assert not [x for x in SEAT.script_issues(sc, fmt) if x.startswith("THE HOOK")], (fmt, before, premise, SEAT.script_issues(sc, fmt))
