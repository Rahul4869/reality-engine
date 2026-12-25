"""VERSION 10 (24 Dec 2026): the fifteen films told after SHOES, each in its own file of whatifs/data/story/first/. The paper's seconds and spoken words stand frozen here, row by row: a row is one shot."""
import json, os
import pytest
from whatifs import freemotion as FM, samplekinds as SK, storypics as SP, storyrun as STR, storyshort as ST, storysound as SS
from whatifs.storyshort import cast, first_list      # as they ship (tests/conftest.py)

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list)

PAPER = {      # float, stop-time, invisible, the-reply and repair as mended on 25 Dec 2026 (right after the opening something new goes wrong). id: the paper's rows, (seconds, the words said in that row; "" = none), American spelling; DOUBLE's rows 2 and 15 are his own words
    "stop-time": [
        (2.8, "You hold your breath. The whole street stops."),
        (2.9, "So you carry your dog off like a surfboard."),
        (2.4, "You breathe out. He licks your face."),
        (2.6, "But the truck still swerves. Into a ladder."),
        (1.8, "Breath in."),
        (3.7, "Too high to catch. So you borrow the baker's wedding cake."),
        (1.6, "Out. Splat. He's fine."),
        (3.6, "But now there's cake on the road. And your sister's bus."),
        (2.4, "Breath in! But with every breath out, the bus slips."),
        (3.0, "You carry them out. Lily last."),
        (2.6, "One more step..."),
        (2.0, "It was HIM! My brother!"),
        (1.6, ""),
        (2.4, "You breathe in. Just to keep it."),
        (2.6, "But held still, nobody can hug you back."),
        (2.6, "So you let it go."),
    ],
    "float": [
        (2.6, "Mmm! Delicious!"),
        (2.0, "Are you floating? No!"),
        (4.8, "I'm not offended at all. I love soup! And I'm forty-five."),
        (4.0, "Only your father stays down. He's never once said he misses you."),
        (3.0, "Dad! I only come home hoping you'll look up."),
        (2.0, "Oh. The truth drops you."),
        (2.4, "Dad. Do you miss me?"),
        (2.2, "...No."),
        (3.2, "His slippers stay down. So it's true. ...Wait."),
        (2.4, ""),
        (2.4, "I don't miss you either."),
        (3.4, "Not even a little. Me neither."),
        (1.8, "Thirty-nine!"),
    ],
    "invisible": [
        (2.9, "You're invisible. Clothes and all. Except one sock you missed."),
        (2.5, "You never said hello to her."),
        (3.0, "Then a lady sits down on you. Sorry!"),
        (2.6, "She runs. Her hat stays. On your head."),
        (3.0, "You hide. Pigeons find the hat. So does she."),
        (2.6, "She draws the man who isn't there."),
        (2.4, "In you go. ...Thank you?"),
        (2.4, "But water sticks. Now you have legs."),
        (3.6, "Then it rains. And everybody sees you. And runs."),
        (2.9, "She doesn't. She holds her umbrella over you."),
        (2.2, "So you dry. And you're gone again."),
        (1.8, "Nice sock."),
        (1.8, "What sock? ...Oh. Oh no."),
        (2.0, ""),
        (1.6, "...Hello."),
        (2.0, "Took you long enough."),
        (1.8, ""),
    ],
    "repair": [
        (3.0, "You break your toaster. Your neighbor's dent pops out."),
        (2.4, "He rips a button off for you."),
        (1.9, "Then you sit on Lily's violin."),
        (1.8, "An hour before her concert."),
        (3.0, "Your watch? One splinter. You have to love it."),
        (2.6, "One thing you'd never break. Grandpa's violin."),
        (1.2, ""),
        (1.3, "Sorry, grandpa."),
        (1.3, ""),
        (0.7, ""),
        (2.0, "Hers is whole."),
        (2.4, "She plays. Not one wrong note."),
        (0.9, "My brother broke his, so I could play."),
        (2.0, ""),
        (1.0, "There. That's for his."),
        (1.0, ""),
        (2.7, "A button. A comb. Somebody's walking stick."),
        (2.3, "Then the whole hall. Like rain."),
        (0.7, "And splinter by splinter, grandpa's violin is back."),
        (2.1, ""),
        (2.1, "So you play it."),
        (1.8, "Not one right note."),
    ],
    "double": [
        (2.6, "You tap your nose. It doubles."),
        (3.0, "Biscuit's tail too. I know what you're thinking. Don't!"),
        (3.0, "Maya likes smart people. So you tap your head."),
        (1.8, "Big brain. Thin neck."),
        (2.0, "Water turns you back."),
        (3.0, "Not smart? Then strong! Up she goes!"),
        (3.4, "But strong arms don't bend. You can't put her down."),
        (3.0, "She's shouting something. So she taps your ears!"),
        (2.6, "All you hear is wind!"),
        (2.2, "The fountain! Splash. Just you again."),
        (3.4, "What did you shout? I said, I liked you already!"),
        (2.4, "Then she taps you. Here."),
        (3.0, "Your heart doubles. No water turns that back."),
        (2.6, "So you tap hers."),
    ],
    "the-reply": [
        (3.3, "Before you text your brother, you see his reply."),
        (1.8, "Three years without a word,"),
        (1.3, "and he looks away."),
        (3.6, "So you try forty jokes. He yawns at every one."),
        (1.4, "Then, the true one:"),
        (1.2, "I miss you."),
        (1.2, "You peek."),
        (2.0, "He covers his face. Turns off the light."),
        (0.9, ""),
        (1.7, "So you send nothing."),
        (2.1, "Midnight. Now HE types to you:"),
        (1.9, "I miss you."),
        (1.4, "And he deletes it!"),
        (2.2, "Three years. Three streets. You run!"),
        (1.6, "You knock. He jumps."),
        (2.2, "I miss you too."),
        (1.5, "But... I never sent it!"),
        (1.9, "I know."),
        (0.4, ""),
        (1.5, ""),
    ],
    "take-back": [
        (1.7, "You drop Mom's birthday cake."),
        (1.0, "Take it back!"),
        (2.2, "Nobody saw a thing."),
        (3.3, "The door opens. Happy birthday comes out as a squeak!"),
        (2.0, "She laughs. Really laughs."),
        (1.8, "Embarrassing. Take it back."),
        (2.8, "Take two, deep voice. Thank you, sir."),
        (3.4, "Take nine, roses in your teeth. She checks you for fever."),
        (2.4, "Take thirty-one is perfect. No laugh."),
        (2.5, "So you squeak on purpose. Bless you."),
        (2.5, "She can tell. On purpose isn't funny."),
        (3.0, "You give up. You turn. You trip."),
        (2.8, "One snap would save it. Your hand goes up..."),
        (2.4, "Oh! There you are!"),
        (3.2, "This one stays broken."),
    ],
    "read-minds": [
        (3.4, "You can see what your dog thinks. You're his king."),
        (2.6, "On the bus you're wearing your coffee."),
        (2.2, "Everybody stares. So you read them."),
        (2.2, "The angry lady? A cheese sandwich."),
        (2.6, "The scariest man on the bus? Kittens."),
        (2.8, "Nobody sees your stain. ...Nobody thinks of you."),
        (3.6, "At the stop, a small boy. One kite in his head."),
        (2.4, "The doors are closing. You jump out!"),
        (3.2, "You climb. There goes your sleeve. And your bus."),
        (4.0, "You read him again. Just the kite. Not even a thank you."),
        (3.4, "So you walk off. And miss who's riding it now."),
        (3.3, "That's two heads where you're king. You only know one."),
    ],
    "three-wishes": [
        (4.0, "The next three wishes said near you come true. Never your own."),
        (1.6, "Lily wished Biscuit HUGE!"),
        (3.4, "Biscuit still thinks he's small. That's your boss's car."),
        (1.8, "Your boss breathes in."),
        (2.8, "I wish that dog would... Tie! Quick!"),
        (2.2, "Not finished, so it doesn't count."),
        (2.3, "I wish he was little again!"),
        (2.7, "One left. And you want a snowball fight."),
        (3.4, "But the whole park is about to waste it!"),
        (2.8, "Oh, I wish..."),
        (2.3, "You could stop her. You don't."),
        (3.4, "...that it would snow. Like when I was a girl."),
        (3.0, "In July!"),
        (2.4, "And then your ear goes cold."),
        (3.2, "You never even said it out loud."),
    ],
    "photo-of-tomorrow": [
        (2.6, "Midnight. Your phone shows tomorrow. Hugging your boss."),
        (1.3, "Kissed by the mayor."),
        (1.1, "The last: black."),
        (3.0, "So you skip work. And your boss comes looking."),
        (2.4, "He falls in. You jump after him."),
        (3.0, "And there's your hug. You ran straight into it."),
        (3.2, "So now you don't move at all. Gray with mud."),
        (3.2, "Best statue at the fair! The mayor kisses you."),
        (4.2, "Only the black one is left. You hide under the brightest lamp in town."),
        (1.6, "Click."),
        (3.0, "There you are! I looked everywhere!"),
        (3.4, "Black. That's what a hug looks like from the inside."),
        (3.4, "Midnight. Three new ones. You, your boss... and a horse?"),
    ],
    "one-day-back": [
        (3.2, "Grandpa died years ago. You ring his old bell."),
        (2.4, "In he walks. With tea. Until sunset."),
        (4.0, "Your hat blows into the river. You only think it. He's in!"),
        (3.2, "You look at an apple. No! Grandpa! He's eighty!"),
        (2.3, "So you sit still and want nothing."),
        (2.1, "Your stomach growls. He's up!"),
        (3.4, "He kneels and ties your shoe. That, you never wished."),
        (1.5, ""),
        (3.0, "The sun touches the hill. You want one thing."),
        (2.2, "That one, I can't do."),
        (3.7, "So you ring the bell. For him. And pour his tea."),
        (3.0, "The sun goes. His cup is still warm."),
        (3.4, "His knot holds. Even the dog can't undo it."),
    ],
    "deleted": [
        (3.0, "Tonight, every message you ever deleted gets sent."),
        (2.4, "All two hundred. To Maya, who left."),
        (3.0, "You catch one. I still sing into your toothbrush."),
        (1.8, "One hundred ninety-nine to go."),
        (3.4, "The rest land on her bed. She's crying with laughter."),
        (2.2, "Then a gray one. She stops."),
        (2.4, "The night she waited in the rain."),
        (4.3, "Mom's in the hospital. Sorry. You typed why. Then you deleted it."),
        (2.0, "You reach her door."),
        (1.6, "Her light goes out."),
        (1.2, "Too late."),
        (3.4, "Then something pink hits your head. Tonight works both ways!"),
        (3.4, "I went back the next night. And waited again."),
        (2.8, "You should have sent it."),
        (2.2, "So should you."),
    ],
    "hundred-feet-tall": [
        (3.0, "You sit up. Your roof comes with you."),
        (3.2, "Your sister's balloon ride. You're eye to eye."),
        (2.4, "You wave. Her rope snaps!"),
        (3.8, "One step after her. That blows her further! Not the STREET!"),
        (3.7, "Then you walk face first into a cloud. Not the CLOUD!"),
        (1.1, ""),
        (2.2, "Out goes her flame!"),
        (1.8, "I'm falling!"),
        (2.6, "So you breathe in. Back she comes!"),
        (2.2, "Not the NOSE!"),
        (2.8, "Don't sneeze. Don't breathe. One hand. Slowly."),
        (2.8, "She lands like a ladybug."),
        (1.6, "Again! AGAIN!"),
        (4.0, "But a sneeze has to come out. Now everyone's roof is off."),
    ],
    "boss": [
        (3.9, "The man who shouted at you for years brings your coffee."),
        (4.4, "Sir. Use the voice you use with clients. Of course, sir."),
        (1.2, "Pool. Now."),
        (2.6, "Today, whatever you order gets done."),
        (1.8, "Nobody sees the leak."),
        (3.2, "Everybody, go home! At three o'clock. Even him."),
        (3.0, "The parcels! Soaked. They ship at sunrise."),
        (4.4, "One word would bring everybody back. So you tape your mouth shut."),
        (3.6, "You pack all night. Alone. Now you're taped in too."),
        (2.6, "One lamp still burns. Somebody sees it."),
        (3.4, "Nobody called. Your old boss comes first. Then everybody else."),
        (1.8, "Careful. It's hot."),
        (0.7, "Mmmph!"),
        (0.8, ""),
        (1.9, "Was that an order?"),
        (0.8, ""),
        (2.6, "Same coffee. This time, nobody ordered it."),
    ],
    "the-powers": [
        (4.7, "You woke up with a hero's powers. You jump. And you don't come down."),
        (3.6, "Maya's on her balcony. So of course, you show off."),
        (3.0, "Bigger! Both hands. It cuts the sea in two."),
        (2.4, "Then you remember. The world is round."),
        (1.2, ""),
        (3.4, "At sunset it comes back. Behind her. Do it again!"),
        (2.0, "She doesn't see it. Fly!"),
        (3.4, "You catch it. It shoves you back over every roof..."),
        (2.0, "Right up to her railing."),
        (2.8, "Two hands on your back. Hers."),
        (2.8, "So you turn it up. Into the sky."),
        (3.6, "Your sock goes out. Guess where all that light went."),
    ],
}
FIFTEEN = list(PAPER)

def raw(n): return json.loads(ST._file(os.path.join("first", n + ".json")))
def tale(n): return ST.read(raw(n))

@pytest.mark.parametrize("n", FIFTEEN)
def test_it_reads_whole_and_nothing_in_it_is_broken(n):
    st = tale(n); assert st["id"] == n and ST.broken(ST.faults(st)) == [], ST.faults(st)
    assert len(ST.pictures(st)) <= 8 and len(ST.filmed(st)) <= 7 and ST.shots(st)[0]["seconds"] >= {"take-back": 1.7}.get(n, 2.5) > ST.FIRST_S and ST.shots(st)[0]["hero"] and SP._other_opening(st) and st["own_question"]
    a = ST.shots(st)[0]["start"]; o = st["openings"]; assert len(o) == 2 and o[0]["say"] == o[1]["say"] == ST.spoken(st)[0]["say"] and o[0]["picture"] == a and o[1]["picture"] != a

@pytest.mark.parametrize("n", FIFTEEN)
def test_the_seconds_the_shots_and_the_words_are_the_papers(n):
    st = tale(n); rows = PAPER[n]; assert [x["seconds"] for x in ST.shots(st)] == [s for s, _w in rows] and ST.seconds(st) == round(sum(s for s, _w in rows), 1)
    said = []; k = 0
    for b in st["beats"]:
        mine = [""] * len(b["shots"])
        for l in b["lines"]: i = l.get("shot", 1) - 1; mine[i] = (mine[i] + " " + l["say"]).strip()
        said += mine; k += len(mine)
    assert said == [w for _s, w in rows]      # each line is heard on the shot of its row

@pytest.mark.parametrize("n", FIFTEEN)
def test_every_sound_and_room_is_a_recording_and_all_text_is_plain(n):
    f, st = raw(n), tale(n); assert {h["what"] for b in st["beats"] for h in b["sound"]["hits"]} <= set(SS.placed())
    assert all(len(b["sound"]["hits"]) <= 6 and all(0 <= h["at"] < b["shots"][h["shot"] - 1]["seconds"] for h in b["sound"]["hits"]) and not any("whoosh" in h["what"] for h in b["sound"]["hits"]) for b in st["beats"])
    for b in f["beats"]:
        if b["sound"]["room"]: assert SS.library().get(SS.place(b["sound"]["room"]), {}).get("place"), b["sound"]["room"]
    m = [b["sound"]["music"] for b in st["beats"]]; k = m.index("bed"); assert set(m[:k]) <= {"out"} and set(m[k:]) == {"bed"} and sum(bool(b["sound"]["silence"]) for b in st["beats"]) == 1
    assert ST._file(os.path.join("first", n + ".json")).isascii() and all(t.isascii() for t in json.dumps(f, ensure_ascii=False).split())

@pytest.mark.parametrize("n", FIFTEEN)
def test_every_word_that_goes_to_a_maker_passes_its_door(n):
    st = tale(n)
    for k, x in enumerate(ST.shots(st), 1):
        w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k); assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.text_most("pic_google") and (k not in ST.filmed(st) or x["act"].rstrip(".") in c), (n, k)
        assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (n, k)

@pytest.mark.parametrize("n", FIFTEEN)
def test_its_small_line_is_the_first_frame_and_its_cover_is_the_thumb(n):
    f, st = raw(n), tale(n); assert STR.topic_line(st) == " ".join(f["first_frame"].replace("/", " ").split())
    assert STR.cover_of(st) == (ST.base(st, f["thumb"]["shot"]), f["thumb"]["words"]) and STR.cover_of(st)[0] in ST.pictures(st) and 1 <= f["other_sock"]["shot"] <= len(ST.shots(st)) and f["other_sock"]["where"]

def test_no_two_films_share_a_title_a_question_or_a_power():
    films = [tale(n) for n in FIFTEEN]
    for key in ("title", "own_question", "power"): assert len({st[key] for st in films}) == len(films), key

def test_the_list_is_the_order_of_the_strangers_and_what_is_not_told_says_why():
    """25 Dec 2026: two strangers read each story on paper; what they found dull is told no more, or is written anew first."""
    from tests.test_stage1_first import ORDER
    d = json.loads(ST._file("first.json")); assert d["stories"] == [n + ".json" for n in ORDER] and d["waiting"] == [] and [st["id"] for st in first_list()] == ORDER and len(set(ORDER)) == len(ORDER)
    away = {n[:-5] for n in os.listdir(os.path.join(ST.DATA, "first"))} - set(ORDER); assert all(n + ".json" in d["note"].split("NOT TOLD: ")[1] for n in away), away
