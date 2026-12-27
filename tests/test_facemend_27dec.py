"""Three faults of the stage's drawer that every film could have (seen on 27 Dec in a hand-made scene): white eyes while speaking, a sitting person filmed at the wrong spot, a lid that falls though the scene says none does."""
import os
from tests.test_ownscene_27dec import js, S
STAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage")
read = lambda name: open(os.path.join(STAGE, name), encoding="utf-8").read()

def test_a_hand_made_face_that_speaks_keeps_its_pupils():
    out = js("""const O = await import(D.own); return [O.spoken({base: 'calm'}, {o: 1, px: 0.2}), O.spoken({base: 'calm'}, {o: 1}), O.spoken({px: -0.4}, {o: 1, px: 0})].map(f => ['px' in f, f.px ?? null]);""", own=(S / "own.js").as_uri())
    assert out == [[True, 0.2], [False, None], [True, -0.4]]
    assert "OWN.spoken(Q.face, talkFace(" in read("paper.js")

def test_who_sits_is_filmed_where_the_seat_is():
    s = read("paper.js"); at = s.index("const marks = s =>")
    assert "a.seat && !b ? a.seat[0] : a.x" in s[at:at + 400] and "a.seat && !b ? a.seat[2] : a.z" in s[at:at + 400]
