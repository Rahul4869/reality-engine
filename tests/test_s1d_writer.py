"""STAGE 1 D3 - THE WRITER OF A FORM-D SHORT (formats.SHORT_BRIEF["D"], shorts2.valid, shortab.story_report): 12 to 20 scenes; the first sentence
says the condition and its answer; the story runs along a COUNT that lives in the scenes' labels and never turns back; exactly two scenes are the
marked surprises ("surprise": 1, then "surprise": 2) and a script without both is not a form-D script; the title is never a question.
The plan's own name for the second test ends "..._and_the_ending_kinds": the three ending kinds are in a paper that is not in this repository,
so they are NOT typed and the test is named for what it proves. Offline, no keys."""
import json
from whatifs import fakes as FK, formats as FMT, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT


def good(fmt="D", before=""):
    return json.loads(FK.fake_reply("short_script", f"PREMISE: What if a storm moved in?\nSHORT FORMAT: {fmt}\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))

def marks(sc): return [(i, b.get("surprise")) for i, b in enumerate(sc["beats"]) if "surprise" in b]

def change(sc, i, **f):
    out = json.loads(json.dumps(sc)); b = out["beats"][i]
    for k, v in f.items():
        if v is None: b.pop(k, None)
        else: b[k] = v
    return out


def test_a_d_script_without_its_two_surprises_is_invalid():
    for before in ("", "D: something else here"):
        sc = good("D", before); (i1, m1), (i2, m2) = marks(sc)
        assert (m1, m2) == (1, 2) and 0 < i1 < i2 and SH.valid(sc, "D") == [] and SEAT.script_issues(sc, "D") == [], (before, SH.valid(sc, "D"))
        for bad in (change(sc, i1, surprise=None), change(sc, i2, surprise=None), change(change(sc, i1, surprise=None), i2, surprise=None),      # one or both marks missing
                    change(sc, i2, surprise=1), change(change(sc, i1, surprise=2), i2, surprise=1),                                             # two firsts; the second before the first
                    change(sc, i2 + 1, surprise=2), change(sc, 0, surprise=1), change(sc, i1, surprise="yes")):                                 # a third mark; one on the condition; not 1 or 2
            p = SH.valid(bad, "D"); assert len(p) == 1 and "surprise" in p[0], (marks(bad), p)
    for fmt in ("S1", "A", "B", "C"):                                          # the other forms carry no marks and need none
        assert SH.valid(good(fmt), fmt) == [] and marks(good(fmt)) == []
    assert SH.valid(change(good("A"), 2, surprise=1), "A") == []               # and a stray field on another form is not this rule's business


def test_d_brief_names_the_count_and_the_two_surprises():
    d = FMT.short_brief("D")
    assert "says the condition AND its answer" in d                                                                 # sentence 1
    assert 'carries "label": where the count stands' in d and "moving ONE way" in d                               # the counted spine, in the labels
    assert 'mark the first with "surprise": 1 and the later one with "surprise": 2' in d and '"surprise": "1 on' in d.split("JSON only:")[1]
    assert "the first SPOKEN sentence is a statement, never a question" in d and FMT.SHORTS["D"]["scenes"] == (12, 20) and "12 to 20 SCENES" in d      # JOB 56: the title asks, the first sentence never does (was: the title NEVER a question)
    for k in ("A", "B", "C"): assert '"surprise"' not in FMT.short_brief(k), k
    # the count is judged where every scenes form's labels are judged (the writers' one fix carries it): a number in every label, never turning back
    sc = good("D"); assert AB.story_report(sc, "D")["problems"] == []
    r = AB.story_report(change(sc, 4, label="soon"), "D")["problems"]; assert len(r) == 1 and "scene(s) 5 carry no count as their label" in r[0], r
    r = AB.story_report(change(sc, 4, label="Day 9"), "D")["problems"]; assert len(r) == 1 and "the count turns back" in r[0], r
    down = good("D", "D: something else here"); assert [b.get("label") for b in down["beats"][1:4]] == ["12", "11", "10"] and AB.story_report(down, "D")["problems"] == []      # a countdown is a count too
    flat = json.loads(json.dumps(sc))
    for b in flat["beats"][1:]: b["label"] = "Day 1"
    r = AB.story_report(flat, "D")["problems"]; assert len(r) == 1 and "the count never moves" in r[0], r
    assert any(x.startswith("THE STORY: ") and "the count turns back" in x for x in SEAT.script_issues(change(sc, 4, label="Day 9"), "D"))
