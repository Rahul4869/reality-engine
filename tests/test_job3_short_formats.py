"""JOB 3 (Fable desk e60af892, 10 Dec 2026; NOTES/STEP1_WHAT_WINS/DECISION.md and the owner's verdict on the present Shorts) - the two formats of a
Short that win at this channel's size. FORMAT A "If this happened to you", with a clock: about eight scenes, each under the time passed, every
scene showing the thing the title asks about, big words, a music bed with an accent on every scene change, and a check that reads the MADE file
for each point. Every rule is proven both ways: it passes when kept and fails when broken. S1, S2 and S3 are untouched (their tests are theirs)."""
import json
from whatifs import core, contract as CON, formats as FMT, shorts2 as SH, fakes as FK, shortab as AB
from whatifs.org import shortseat as SEAT


def script(fmt="A", premise="What if the Moon left tonight?", before=""):
    """The offline writer's Short in a format (its second script when `before` names an earlier Short of the format)."""
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))


def story(sc, fmt="A"):
    return CON.p_short_story({"ep": "SHJ3", "short": {"script": sc, "format": fmt}})


# ------------------------------------------------------------------ A1: format A is data; its writer is told the clock; the story check
def test_format_a_is_data_and_its_writer_is_told_the_scenes_the_clock_and_the_verdict():
    a = FMT.SHORTS["A"]
    assert (a["camera"], a["scenes"], a["caption_words"], a["ending"], a["label"]) == ("scenes", (7, 10), 2, "unfinished", "clock") and FMT.short_len("A") == (28.0, 35.0)
    assert "A" not in FMT.short_shares()                                                    # behind its cell until the pick is switched (piece A4)
    b = FMT.short_brief("A")
    for want in ("TIME PASSED", "exactly two words", '"label"', '"subject"', '"verdict"', "IF THIS"): assert want in b, want
    sc, other = script(), script(before="A: this tiny moon")
    for s in (sc, other):
        assert 7 <= len(s["beats"]) <= 10 and SH.valid(s, "A") == [] and FMT.short_kept_report(s, "A")["problems"] == [], s
        assert AB.story_report(s, "A")["problems"] == [] and SEAT.script_issues(s, "A") == [], (AB.story_report(s, "A"), SEAT.script_issues(s, "A"))
    assert FMT.likeness("\n".join(FMT.short_lines(sc)), "\n".join(FMT.short_lines(other))) < core.S("SHORT_SIMILAR_MAX", float)      # two A Shorts in a row are not alike
    assert SH.valid(sc) != [] and SH.valid(script("S1"), "S1") == []                         # eight beats are not the shape of S1-S3; S1's own shape is as before


def test_every_scene_follows_from_the_title_and_the_clock_climbs_or_the_short_gate_holds_it():
    sc = script(); st, ev = story(sc)
    assert st == CON.PASS and "8 scenes" in ev and "climbs" in ev, ev
    def broken(fn):
        s = json.loads(json.dumps(sc)); fn(s); return s
    rev = broken(lambda s: s["beats"][2].update(label="3 days"))                            # the clock runs backwards at scene 4
    away = broken(lambda s: s["beats"][4].update(picture="a quiet beach at sunset"))         # scene 5 does not show what the title asks about
    for s, needle in ((rev, "does not climb"), (away, "scene(s) 5 do not show the subject"), (broken(lambda s: s.update(verdict="the end of everything")), "exactly two words"),
                      (broken(lambda s: s["beats"][-1].update(line=s["beats"][-1]["line"].rstrip(".") + ".")), "left unfinished"),
                      (broken(lambda s: s["beats"][3].update(label="soon")), "carry no time passed"), (broken(lambda s: s.update(beats=s["beats"][:5])), "5 scenes (format A: 7 to 10)")):
        st, ev = story(s); assert st == CON.FAIL and needle in ev, (needle, ev)
        assert any(i.startswith("THE STORY: ") and needle in i for i in SEAT.script_issues(s, "A")), needle      # the writers' one fix is told exactly that
    st, ev = story(script("S1"), "S1"); assert st == CON.NA and ev.startswith("not part of format S1"), ev
    rows = [{"feature": "short_story", "status": st, "evidence": ev}]                        # an S1 Short: the row is no check of it - it stays a checked video
    assert SH._not_checked([{"rows": rows + [{"feature": "short_open", "status": CON.PASS, "evidence": "ok"}]}, {"rows": [{"feature": "short_moving", "status": CON.PASS, "evidence": "ok"}]}]) == ""
    assert ("short_story", "short") in [(f[0], f[1]) for f in CON.FEATURES]
    assert AB.clock_s("0.3 ms") == 0.0003 and AB.clock_s("3 minutes") == 180 and AB.clock_s("6 days") == 518400 and AB.clock_s("2 million years") > AB.clock_s("40 days") and AB.clock_s("soon") is None
