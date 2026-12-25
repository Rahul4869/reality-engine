"""FLOAT and STOP TIME as they were directed by hand on 24 Dec 2026 (36.0 s with one clip, 37.0 s with two), told in the writer's own JSON: the measure of our own rules (tests/test_directed_24dec.py). What code moves in layers says take "picture" here;
their finished files with their pieces are the desk's (data/story/first)."""
import json, os

from whatifs import storyshort as ST

def _raw(name): return json.load(open(os.path.join(os.path.dirname(__file__), "data", "two_films_24dec.json"), encoding="utf-8"))[name]      # the two stories as they stood when they were directed by hand (24 Dec 2026): a later mend of a story moves nothing here

def _shots(rows, place, clips):
    """[(seconds, same, start, end, act, figures)] -> the shots of the film; clips = {shot: its take, "" = a clip of its own}; every other one is moved by code."""
    out = []
    for k, (sec, same, start, end, act, figs) in enumerate(rows, 1):
        take = clips.get(k, "picture"); out.append({"seconds": sec, "start": start, "end": end, "act": act, "camera": "near, from the front", "hero": k in HERO, "figures": figs, "place": place(k), **({"same": same} if same else {}), **({"take": take} if take else {})})
    return out

def _film(name, rows, beats, place, clips, **more):
    x = _raw(name); shots = _shots(rows, place, clips); x["beats"] = []; k = 0
    for feeling, n, lines, hits, question, because, kind, what in beats:
        mine = shots[k:k + n]; k += n
        x["beats"].append({"feeling": feeling, "place": mine[0]["place"], "figures": sorted({f for s in mine for f in s["figures"]}), "lines": [{"who": w, "tone": t, "say": s, **({"shot": at} if at > 1 else {})} for w, t, s, at in lines], "shots": mine,
                           "sound": {"room": "the living room" if name == "float" and k < 16 else "the night street" if name == "float" else "the street", "music": "bed", "hits": [{"what": w, "shot": at, "at": a} for w, at, a in hits]},
                           "question": question, "because": because, "carry": {"kind": kind, "what": what}})
    x.update(more); return x

HERO = (16,)
FLOAT = [
    (1.0, 0, "A warm dining room at Sunday dinner, the whole family round the table: the young man grins with one watery eye, the spoon just out of his mouth, his trousers a hand above his chair.", "He hangs higher, the chair has slid away and a checked slipper has stopped it.", "The lie lifts him, so his seat leaves the chair and his feet come after.", ["YOU", "MOTHER", "LILY", "GRANDMOTHER", "FATHER"]),
    (1.4, 1, "The young man over the table grabs for its edge and misses.", "He is pressed flat under the ceiling beside the swinging lamp.", "He lies once more, so he shoots up and his head meets the plaster.", ["YOU", "MOTHER"]),
    (2.6, 0, "Close under the white ceiling the young man lies on the plaster, both fists on his cardigan.", "He has tugged it straight, a crumb of plaster in his hair, and looks down.", "He will not be seen like this, so he tugs his cardigan down and lifts his chin.", ["YOU"]),
    (3.2, 0, "Along the table faces are tipped up: the mother, the little sister, the grandmother; at the end the father with his gray moustache looks into his soup.", "The father scrapes round his bowl and has not looked up.", "Everybody looks up but him, so the picture moves along the faces and stops at his spoon.", ["MOTHER", "LILY", "GRANDMOTHER", "FATHER"]),
    (2.7, 1, "The young man hangs over the table, hands folded, sorry.", "He sits on his chair with a bump and the mother tips the ladle.", "He says what is true, so he falls on his chair, and the mother nods.", ["YOU", "MOTHER"]),
    (1.7, 0, "Under the table a brown puppy with a gray soup moustache; above it the young man looks away, a red lead in his fist.", "The young man is up again and the red lead has gone tight.", "The mother has seen the moustache and he lies, so he rises.", ["YOU", "MOTHER"]),
    (2.1, 6, "The young man in the air, under him the puppy on the tight red lead.", "Both stand on the floor again, the puppy first.", "The lead pulls the puppy up; he gives it away, so both come down.", ["YOU"]),
    (2.8, 0, "The mother with folded arms and the little sister beside her over their chairs, the grandmother between them still on hers.", "The little sister hangs higher than the mother.", "The mother lies and rises; the sister lies more and passes her.", ["MOTHER", "LILY", "GRANDMOTHER"]),
    (1.8, 8, "The grandmother with her high bun sits very straight.", "Her bun has pushed the roof window open.", "She lies most of all, so she shoots up and her bun opens the window.", ["GRANDMOTHER"]),
    (1.3, 8, "Slippers of the whole family dangle in the air over the table.", "At the bottom two checked slippers stand flat on the floor.", "Everybody hangs but one, so the picture drops to the father's slippers.", ["FATHER"]),
    (1.6, 4, "The father looks into his bowl and scrapes with his spoon.", "He has glanced at the young man and looks down again.", "The young man sits down beside him, so he glances and scrapes on.", ["FATHER", "YOU"]),
    (2.3, 0, "Very near: the father over his bowl, his spoon on its way round, his other hand on the tablecloth.", "The spoon stands still and his hand has gathered the cloth.", "He is asked, so his spoon stops and his hand closes on the cloth.", ["FATHER"]),
    (1.7, 12, "The father with his eyes down, his hand in the cloth.", "He looks straight at us and his hand grips harder.", "He looks up, says it and holds the cloth tighter.", ["FATHER"]),
    (1.4, 0, "Under the table: the father's two checked slippers flat on the boards beside an orange sock and a brown shoe.", "The slippers are gone upward; the orange sock has not moved.", "He has lied, so his heels leave the floor, seven dots first, then all of him.", [], ),
    (2.6, 3, "The young man looks up after him, his lips pressed together.", "He rises with a smile toward the roof window.", "He wants to be with him, so he lies too and goes up.", ["YOU"]),
    (4.3, 0, "The night sky over small dark roofs, a huge pale moon: the father and the young man side by side in the air.", "They float higher, the father's hand on the young man's shoulder.", "Each lies once more, so each lifts the other a little higher.", ["FATHER", "YOU"]),
    (1.5, 16, "Small before the moon the grandmother with her high bun.", "She has shot up past the moon and it stands alone, round as the lamp.", "She puts her age right, so she shoots up past the moon.", ["GRANDMOTHER"])]
FLOAT_BEATS = [
    ("caught", 3, [("YOU", "stiff", "Delicious!", 1), ("YOU", "breathless", "I'm not floating!", 2), ("NARRATOR", "amused", "Only your own truth brings you down.", 3)], [("chair_creak", 1, 0.2), ("plop", 2, 0.7), ("thud_soft", 2, 1.0), ("cloth_flap", 3, 0.9)], "How does he get down?", "", "", ""),
    ("quiet", 1, [("NARRATOR", "quiet", "Dad's never said he misses you.", 1)], [("spoons", 1, 1.5)], "Why does the father not look?", "BECAUSE everybody else looks up", "figure", "mother"),
    ("shame", 1, [("YOU", "low", "Sorry. Tastes like old socks.", 1), ("MOTHER", "calm", "I knew it.", 1)], [("chair", 1, 1.7), ("cutlery", 1, 1.9)], "Has he learned it now?", "BECAUSE only the truth lets him down", "figure", "mother"),
    ("mischief", 2, [("YOU", "stiff", "I didn't give him any.", 1), ("YOU", "low", "Okay. He had mine.", 2)], [("dog_lick", 1, 0.3), ("rope_snap", 2, 0.2), ("thud_soft", 2, 1.9)], "Who lies next?", "BECAUSE the soup had to go somewhere", "figure", "mother"),
    ("laughter", 2, [("MOTHER", "stiff", "I'm not offended.", 1), ("LILY", "quick", "I love it!", 1), ("GRANDMOTHER", "smile", "And I'm forty-five.", 2)], [("chair_creak", 1, 0.9), ("latch", 2, 1.3)], "Who still sits?", "BECAUSE now everybody at the table lies", "figure", "mother"),
    ("doubt", 2, [], [("slippers", 1, 0.3), ("spoons", 2, 0.4)], "Will he dare to ask him?", "BECAUSE one pair of slippers never left the floor", "object", "table"),
    ("fear", 2, [("YOU", "whisper", "Dad. Do you miss me?", 1), ("FATHER", "low", "...No.", 2)], [("spoons", 1, 1.0)], "Is that the truth?", "BECAUSE he is the only one who has said nothing", "figure", "father"),
    ("wonder", 2, [("YOU", "soft", "I don't miss you either.", 2)], [("chair_creak", 1, 1.0)], "Where are the two going?", "BECAUSE a lie lifts, and his slippers leave the floor", "figure", "father"),
    ("joy", 2, [("FATHER", "warm", "Not even a little.", 1), ("YOU", "warm", "Me neither.", 1), ("GRANDMOTHER", "rising", "Forty-six!", 2)], [("wind_whistle", 2, 0.9)], "Which lie of yours would go through the roof?", "BECAUSE both lie so that they stay up together", "figure", "young man")]
STOP = [
    (2.6, 0, "A bright street: a blue truck, a hand from its bumper the brown puppy in the middle of a leap after a red ball; the young man bends to him, one cheek filling with air.", "All stands still but him; he has lifted the stiff puppy to his ribs.", "He holds his breath, so the truck and the puppy stop and he alone goes on.", ["YOU", "BISCUIT"]),
    (2.4, 0, "The young man from the side, the stiff puppy under his arm like a surfboard, on his way to the kerb.", "He has set the puppy down on the kerb.", "The puppy is stiff and heavy, so he goes sideways in two big steps.", ["YOU", "BISCUIT"]),
    (2.0, 2, "The young man bent over on the kerb, cheeks full.", "The puppy licks his face and he tugs his cardigan straight.", "He breathes out, so the truck rushes by and the puppy ends its leap.", ["YOU", "BISCUIT"]),
    (1.6, 0, "A tall house front with a ladder: the painter high on it, the corner of the blue truck at its foot.", "The painter hangs in the air, his paint in an arc over him.", "The truck knocks the ladder away, so the painter falls.", ["PAINTER"]),
    (1.1, 4, "The painter in the air, the paint in its arc.", "Below, the young man's head with full cheeks looks up, then to the side.", "He has breathed in, so all hangs still and he looks for something soft.", ["PAINTER", "YOU"]),
    (3.1, 0, "The young man leans on a trolley with a tall white wedding cake under the hanging boots of the painter.", "The cake stands under the boots and the young man jumps clear.", "He pushes with his whole weight, rolls too far and drags it back.", ["YOU", "PAINTER"]),
    (1.7, 6, "The boots of the painter over the cake.", "The painter sits in the cake with his thumb up; a lump of cream flies to the road.", "He breathes out, so the painter lands in the cream.", ["PAINTER"]),
    (2.4, 0, "A stone bridge: cream on the road, a yellow school bus before it.", "The nose of the yellow bus hangs over the river through the broken rail.", "The wheels slip on the cream, so the bus breaks through the rail.", []),
    (2.2, 0, "The yellow bus hangs still over the river; in its near window the little sister.", "The young man's head with full cheeks has come into the corner and looks from her to the bus.", "He sees who sits there, so his shoulders sink.", ["LILY", "YOU"]),
    (3.7, 0, "The green river bank: school seats with stiff children in rows on the grass, the young man with one more seat in his arms.", "All rows stand like a classroom and he runs back.", "He cannot lift the bus, so he sets down one seat after the other.", ["YOU"]),
    (1.8, 9, "The little sister at the window, her hand on the glass.", "His hand reaches for hers.", "Only her seat is left, so he goes back for her.", ["LILY", "YOU"]),
    (2.8, 10, "The young man on the grass with the last seat in his arms, the little sister on it, his face purple.", "She looks into his face; behind them the bus falls into the river.", "His breath gives out while he still carries her, so she comes alive in his arms and sees him.", ["YOU", "LILY"]),
    (1.9, 12, "The little sister on her seat before him.", "She points at him with shining eyes.", "She has seen who carried her, so she calls it out.", ["YOU", "LILY"]),
    (2.0, 0, "The young man sits on the grass; the little sister runs to him with open arms, the puppy and the painter behind her.", "She is a hand away and he draws in his breath.", "All of them run to him, so he wants to keep it.", ["YOU", "LILY", "BISCUIT", "PAINTER"]),
    (1.5, 14, "All stand still, her open arms a hand from his shoulders.", "His face is near and he smiles at her.", "He holds his breath, so nothing moves but his head.", ["YOU", "LILY"]),
    (1.6, 14, "Her open arms that do not close.", "He has shut his eyes.", "He waits for the arms, and they stay open, so he understands.", ["LILY", "YOU"]),
    (2.6, 14, "He breathes out before her open arms.", "All of them lie on him in one heap; the red ball rolls out of it.", "He lets go, so her arms close round him and all the others fall on them.", ["YOU", "LILY", "BISCUIT", "PAINTER"])]
STOP_BEATS = [
    ("fright", 1, [("NARRATOR", "breathless", "You hold your breath. The whole street stops.", 1)], [("stop", 1, 0.2), ("breath_in_deep", 1, 0.0)], "How long can he hold it?", "", "", ""),
    ("mischief", 2, [("NARRATOR", "amused", "You carry Biscuit like a surfboard.", 1), ("NARRATOR", "smile", "He has no idea.", 2)], [("shoes_scuff", 1, 0.4), ("go", 2, 0.1), ("truck_by", 2, 0.2), ("dog_lick", 2, 0.8)], "Where does the truck go?", "BECAUSE the truck still comes when he breathes", "figure", "young man"),
    ("alarm", 2, [("NARRATOR", "low", "The truck finds a ladder.", 1)], [("ladder_hit", 1, 0.2), ("stop", 2, 0.0)], "How does he catch a man?", "BECAUSE the truck he let go rushes on", "object", "truck"),
    ("laughter", 2, [("NARRATOR", "quick", "Too high. So you borrow a wedding cake.", 1), ("NARRATOR", "amused", "He's fine.", 2)], [("trolley", 1, 0.4), ("splat", 2, 0.3)], "Where does the cream fly?", "BECAUSE the painter hangs too high for his arms", "figure", "painter"),
    ("panic", 1, [("NARRATOR", "breathless", "Your little sister's bus swerves.", 1)], [("bus_horn", 1, 0.3), ("wood_break", 1, 1.5)], "Who sits in the bus?", "BECAUSE the cream lies on the road", "object", "cream"),
    ("despair", 1, [("NARRATOR", "quiet", "You can't lift a bus.", 1)], [("stop", 1, 0.0)], "What can one man do?", "BECAUSE the bus hangs over the river", "object", "bus"),
    ("courage", 2, [("NARRATOR", "rising", "So you carry them out. Seats and all.", 1), ("NARRATOR", "whisper", "One left. Hers.", 2)], [("thud", 1, 0.7), ("thud", 1, 1.8)], "Does his breath last for her?", "BECAUSE the bus is too heavy and a seat is not", "object", "bus"),
    ("relief", 2, [("LILY", "laughing", "It was HIM! My brother!", 2)], [("gasp_out", 1, 0.7), ("splash_bus", 1, 1.7)], "What do they do with him now?", "BECAUSE time comes back while he still carries her", "figure", "little sister"),
    ("longing", 3, [("NARRATOR", "soft", "You want to keep this.", 2)], [("steps_grass", 1, 0.3), ("stop", 2, 0.0)], "Why do her arms not close?", "BECAUSE she has told them all who it was", "figure", "little sister"),
    ("joy", 1, [], [("breathe_out", 1, 0.0), ("hug_cloth", 1, 0.4), ("ball_bounce", 1, 1.4)], "Which moment would you hold your breath for?", "BECAUSE a hug needs time to go on", "figure", "little sister")]

def float_():
    return _film("float", FLOAT, FLOAT_BEATS, lambda k: "TABLE" if k < 16 else "ROOF", {12: "", 13: "on"}, plant={"what": "the checked slippers", "first": "one of them has stopped his chair", "pays": 6}, seeds=[], thumb={"shot": 1, "words": ""}, one_question={"question": "Your father has never said he misses you: how will you ever know?", "asked": 2, "answered": 8})

def stop_time():
    return _film("stop-time", STOP, STOP_BEATS, lambda k: "STREET" if k < 4 else "HOUSE" if k < 8 else "BRIDGE" if k in (8, 9, 11) else "BANK", {12: "", 13: "on", 14: "", 15: "held", 16: "held", 17: "on"}, plant={}, thumb={"shot": 1, "words": ""},
                 mood={"main": "EPIC", "second": "TENDER", "turn_beat": 9, "back_beat": 0}, seeds=[{"what": "little sister", "first_beat": 5, "matters_beat": 6}, {"what": "painter", "first_beat": 3, "matters_beat": 4}])
