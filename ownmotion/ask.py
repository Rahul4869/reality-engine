"""ask.py: the one question about a painting, asked once of a picture-reading model (Claude): who is where, in numbers, and which tested movement carries the deed. python ask.py PAINTING.png WORDS.json OUT_FOLDER writes the picture as it is sent (1280 x 720) and the question."""
import sys, os, json, cv2
W, H = 1280, 720
KINDS = {"look": "turns the head or the eyes to something, slowly or suddenly", "lean_in": "leans or bends the upper body forward or to one side", "lean_back": "leans back, pulls the upper body away", "rise": "straightens up, pushes the shoulders up, lifts the chest; the feet, knees or the waterline stay where they are",
         "sink": "the shoulders drop, the body sinks a little into itself", "raise_hand": "one free arm or hand goes up, a fist is pumped, a hand points; it ends less than a forearm's length from where it is painted", "lower_hand": "one free arm or hand goes down by less than a forearm's length", "hold": "strains, holds firm, trembles, shakes, holds on with the whole weight, without going anywhere",
         "talk": "speaks, shouts, laughs or cries", "still": "the scene's deed is the weather, the light, the sea or the quiet itself: the people only breathe and feel"}
ASK = """This is one finished painting of a hand-drawn film, %d pixels wide and %d high. A program will make it move: it cuts out the people and bends, tilts and redraws them. It needs to know who is where, in numbers. All points are [x, y] and all boxes [left, top, right, bottom] in pixels of this picture. Measure carefully, above all eyes, brows and mouths: to within 4 pixels. Left and right mean the side of the PICTURE.

WHAT SHOULD HAPPEN NEXT IN THIS SHOT: %s

Answer with JSON only, in this form:
{"people": [{"who": "three words", "near": 1, "box": [..], "seen": "front" | "side" | "back", "head": [..], "eyes": [[..], [..]], "brows": [[..], [..]], "mouth": [..] or null, "open": true, "hair_over_face": false, "neck": [..], "hip": [..], "arms": [{"shoulder": [..], "elbow": [..], "wrist": [..], "hand": [..], "free": true, "holds": ""}], "low": "feet" | "water" | "edge" | "sits" | "kneels" | "hangs" | "lies", "touches": [], "feels": "calm"}],
 "crowd": null, "water": null, "lamps": [], "glow": null, "swings": [], "flying": [], "deed": {"who": 0, "kind": "look", "to": [..], "arm": null, "why": "..."}}

people: everybody who can be told apart and is taller than a fifth of the picture, at most five, and nobody of a crowd. near: 1 for the one nearest to us, 2 for the next one behind and so on, no two alike. box: the whole visible figure with hair, hat and clothes. head: the head with hair or hat, without the neck. eyes: a tight box round each black eye that can be seen. brows: a tight box round each eyebrow. mouth: a tight box round the mouth, its inside and its outline, without a beard or moustache. hair_over_face: true when hair, a brim or a beard lies over an eye or an eyebrow. neck: where the head sits on the body. hip: the middle of the belt line; when it cannot be seen, the lowest middle point of the visible body. arms: only arms of which at least elbow and hand are seen, at most two; hand = the middle of the hand; free: false when the hand holds, grips, leans on or touches anything or anybody, or lies in front of the own body. low: what holds the figure at the bottom; "edge" = the picture cuts it off. touches: the "who" of every other person whose body it touches, holds or is held by. feels: one of calm, angry, afraid, amazed, sad, happy, strain.
crowd: the box of a group of people who are not in "people", or null. water: the box of water in which waves could move, or null. lamps: the middle and radius [x, y, r] of each burning lamp, flame or lit window, at most eight. glow: the box of a magic or electric light that could pulse, or null. swings: things that hang and could swing, each {"what": "..", "box": [..], "top": [..]}, top = where it is fixed; only whole things that touch nobody. flying: boxes of single things that fly or fall through the air, at most twelve.
deed: who = the entry of people, counted from 0, who does it; kind = the one of these that carries it WHOLE:
%s
"none" = anything else, above all when a body steps, wades, runs, climbs, jumps, falls, throws, catches, hits, hangs and swings, turns round, when one body pulls, lifts, carries, hugs or pushes another, when a hand closes, opens, grips something new or lets go, or when a solid thing bends, opens or breaks. Be strict: a wrong yes gives an ugly picture, a no costs nothing. to: where it goes: for look the point that is looked at, for a hand the place where the hand ends, for the others the place where the head ends. arm: 0 or 1 = which entry of arms moves, or null. why: one short sentence, and for "none" what is missing."""
def frame(im):
    """the painting as the film shows it: 16 to 9, cut evenly above and below or at the sides"""
    h, w = im.shape[:2]
    if w / h < W / H: k = round(w * H / W); y = (h - k) // 2; im = im[y:y + k]
    elif w / h > W / H: k = round(h * W / H); x = (w - k) // 2; im = im[:, x:x + k]
    return im
def text(words): return ASK % (W, H, words, "\n".join(f'"{k}" = {v}' for k, v in KINDS.items()))
if __name__ == "__main__":
    n = os.path.splitext(os.path.basename(sys.argv[1]))[0]; im = frame(cv2.imread(sys.argv[1])); cv2.imwrite(f"{sys.argv[3]}/{n}.ask.png", cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC if im.shape[1] < W else cv2.INTER_AREA)); open(f"{sys.argv[3]}/{n}.ask.txt", "w", encoding="utf-8", newline="\n").write(text(json.load(open(sys.argv[2], encoding="utf-8"))["words"]))
