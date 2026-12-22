"""FORM E (22 Dec 2026), the other side of the bargain: form D is not touched - every word a form-D Short is ordered with (its writer's brief, its pictures', its clips') and
every number its judge is hashed over is the same, byte for byte, as on main bf92bdd8, before form E existed."""
import hashlib, json, os
from whatifs import core, formats as FMT, looks as LK

PINNED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "form_d_words_22dec.json")
SLATE = {"slate_id": "s1", "title": "What If Your Street Lost Its Air?", "first_sentence": "If your street loses its air, you have ten seconds to think.", "first_picture": "the street, dust lying still",
         "count_from": "10 seconds", "count_to": "2 minutes", "clothes": "a grey coat", "facts": "about ten seconds of thinking"}
SHOTS = ({"picture": "the man on his street, holding a lamp post", "doing": "the wind lifts the man", "figure": True}, {"picture": "a glass of water, close and bright", "doing": "the water climbs out", "figure": False},
         {"picture": "the man in his kitchen", "figure": True, "clothes": "a grey coat"}, {"picture": "a street with a person", "figure": False})


def d_words():
    """Every text a form-D Short is ordered with, by name."""
    out = {f"brief {h}": FMT.short_brief("D", h, ["If your house floats"], outcome="survives") for h in FMT.short_hooks("D")}
    out["brief slate"] = FMT.short_brief("D", "if_flip", [], fixed=SLATE); out["brief bare"] = FMT.short_brief("D")
    for look in ("A", "B"):
        core.set_setting("SHORT_LOOK", look)
        for i, s in enumerate(SHOTS): out[f"picture {look}{i}"] = LK.words(s, "Clear daylight."); out[f"clip {i}"] = LK.clip_words(s)
    return out


def test_form_d_is_ordered_word_for_word_as_before_form_e():
    want = json.load(open(PINNED, encoding="utf-8")); got = {k: v.replace(core.channel_name(), "{CHANNEL}") for k, v in d_words().items()}      # the channel's own name stays out of the packed files (tools/package.py)
    assert sorted(got) == sorted(want)
    for k in want: assert got[k] == want[k], k                                             # the first name that moved is the one said


def test_the_three_judges_fingerprints_are_those_of_main():
    """Any other value shuts form D's public door until a paid proof is run again."""
    from whatifs import filmjudge as FJ, stillsproof as SP, topicgate as TG
    assert (FJ.version(), SP.version(), TG.version()) == ("6c6385c10ac3", "08c469298573", "fd6dc0647683")
