"""Row L43: a hit's next film with the same want, choice and ending as the hit is the same story again; one with its own is not."""
from whatifs import storyshort as ST
from tests.test_story_write import raw

def test_a_follow_up_has_a_twist_of_its_own():
    st = ST.read(raw()); c = st["core"]; assert all(c.get(k) for k in ("want", "choice", "ending"))
    hit = {"title": "x", "well": "NONE", "power": "", "text": "", "core": c, "kin": True}
    other = dict(hit, core={"want": "a giant blue whale sings", "choice": "leaves tomorrow morning", "ending": "nobody hears bells"})
    assert ST.again(st, [hit]) and ST.again(st, [other]) == "" and ST.again(st, [hit] + [dict(other)] * 12)
