"""RIGHT FIRST TIME 1 (22 Dec 2026, his item 1054): what the checks ask of a form-D Short after money was spent already stands in the order to its maker -
the man's body and face in every picture of him, the room a picture's words have, the seconds its first sentence takes. Fake mode, no keys, no network."""
import json
import re
from whatifs import fakes as FK, formats as FMT, looks as LK

OTHERS = ("S1", "S2", "S3", "A", "B", "C")
FACE = re.compile(r"\b(mouth|eyes|teeth|jaw|brow|frown\w*|smil\w+|grin\w*|face)\b")


def _script(before=""):
    return json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: D\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))


# ------------------------------------------------------------------ 1. his body and his face
def test_form_ds_writer_is_told_what_his_body_does_and_what_his_face_shows():
    """SEEN on 22 Dec: five first pictures were bought in which he stood calm in every danger - the order named the scene and said "never describe his face"."""
    d = FMT.short_brief("D", "if_flip"); pics = d.split("\nPICTURES.")[1].split("\nMOVE.")[0]; field = d.rsplit("JSON only:", 1)[1].split('"picture": "')[1].split('"')[0]
    assert "what his BODY does" in pics and "what his FACE shows" in pics and "both answering that scene's sentence" in pics and "never calm" in pics, pics
    assert "body" in field and "face" in field, field                                                    # ... and in the field he fills
    assert "never describe his face" not in d                                                            # the two would pull in different directions
    looks = next(x for x in pics.split(". ") if "never describe them" in x); assert all(w in looks for w in ("features", "hair", "build", "clothes", "sheet")), looks      # his LOOKS stay the sheet's
    for f in OTHERS: assert "his BODY" not in FMT.short_brief(f) and "his FACE" not in FMT.short_brief(f), f


def test_the_move_goes_on_from_the_picture_and_orders_no_other_action():
    """The picture names an action now, and so does the move: the brief says how they fit, or the clip is asked for two different ones."""
    move = FMT.short_brief("D", "if_flip").split("\nMOVE.")[1].split("\n")[0]
    assert "going on" in move and "never one the picture has not begun" in move, move


def test_the_offline_writer_gives_him_a_body_and_a_face_in_every_picture_of_him():
    for sc in (_script(), _script("D: your house just")):
        his = [b["picture"] for b in sc["beats"] if b.get("figure") is not False]; assert len(his) >= 6
        for p in his: assert "the man" in p and FACE.search(p), p
        for b in sc["beats"]: assert b in [x for x in sc["beats"] if x["picture"] in his] or not LK.PERSON.search(b["picture"]), b      # the others: nobody in them
