"""VERSION 10 (24 Dec 2026): the fifteen films told after SHOES, each in its own file of whatifs/data/story/first/. The paper's seconds and spoken words stand frozen here, row by row: a row is one shot."""
import json, os
import pytest
from whatifs import freemotion as FM, samplekinds as SK, storypics as SP, storyrun as STR, storyshort as ST, storysound as SS
from whatifs.storyshort import cast, first_list      # as they ship (tests/conftest.py)

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list)

PAPER = {      # id: the paper's rows, (seconds, the words said in that row; "" = none), American spelling; DOUBLE's rows 2 and 15 are his own words
    "stop-time": [
        (3.0, "You hold your breath. The whole street stops."),
        (3.6, "One breath. You carry your dog off like a surfboard."),
        (2.8, "You breathe out. He has no idea."),
        (3.0, "The truck misses him. And finds a ladder."),
        (2.0, "Breath in."),
        (3.5, "Too high to catch. So you borrow a wedding cake."),
        (1.8, "Out. Splat. He's fine."),
        (3.9, "But there's cake in the road. Your little sister's bus swerves."),
        (2.2, "Breath in! Hold it."),
        (4.7, "You can't lift a bus. So you carry them out, seats and all."),
        (2.6, "You're purple. One seat left. Hers."),
        (2.6, ""),
        (2.4, "It was HIM! My brother!"),
        (2.3, "Here they come. All of them."),
        (2.4, "You breathe in. Just to keep it."),
        (1.5, ""),
        (2.6, "So you let it go."),
    ],
    "float": [
        (3.0, "How do you like my soup? Mmm! Delicious!"),
        (2.4, "I'm fine! I'm not floating!"),
        (3.9, "Every lie lifts you up. Only the truth brings you down."),
        (4.9, "Sunday dinner at your parents'. Your father has never once said he misses you."),
        (3.2, "Sorry. It tastes like old socks. I knew it."),
        (2.6, "Lovely curtains! ... I hate curtains. Great dog!"),
        (2.4, "Sorry, buddy."),
        (3.0, "I'm not offended at all. I love soup."),
        (1.8, "And I'm forty-five."),
        (1.5, ""),
        (3.5, "So you ask him. Here. Now. In front of everybody."),
        (2.4, "Dad. Do you miss me?"),
        (2.4, "...No."),
        (1.6, ""),
        (2.6, "I don't miss you either."),
        (4.3, "Not even a little. Me neither. You have never been this high."),
        (2.2, "Forty-six!"),
    ],
    "invisible": [
        (2.6, "You're invisible. All but one sock."),
        (4.5, "Your bus. Your seat. And the girl you never dared say hello to."),
        (3.5, "Then a lady sits down on you. You say sorry."),
        (2.8, "She runs. Her hat lands on your head."),
        (2.8, "On your bench, pigeons come for the cherries."),
        (4.2, "She sits down beside you again. To draw the statue. A gust."),
        (2.4, "In you go. ...Thank you?"),
        (2.7, "But water sticks. Now you have legs."),
        (2.6, "Then it rains. Belly. Arms. A nose."),
        (2.4, "You wave hello. Everybody runs."),
        (2.9, "She doesn't. She holds her umbrella over you."),
        (2.5, "Dry again. Gone again. Just the sock."),
        (2.2, "Nice sock."),
        (3.3, "You could walk away now. Nobody would ever know."),
        (1.3, ""),
        (2.4, "...Hello."),
        (2.6, ""),
    ],
    "the-reply": [
        (4.2, "You type: I want a raise. Your phone shows his reply first."),
        (3.4, "One catch. Looking at the reply sends the text."),
        (3.2, "One preview for each person. Your boss: used up."),
        (3.4, "Your brother: three years of silence. You type hello."),
        (3.6, "Hello is safe. Hello wastes the only look you get."),
        (3.0, "So you delete hello. And send the truth."),
        (4.0, "Your thumb won't go down. So you peek through your fingers."),
        (2.0, "Peeking counts."),
        (3.2, "Your brother looks at it. A long time."),
        (2.6, "Then he's gone."),
        (2.4, "No reply. No text. All night."),
        (2.6, ""),
        (2.2, "Hello."),
        (1.5, ""),
        (4.2, "No more previews with your brother. From now on, you just call."),
    ],
    "repair": [
        (3.5, "You smash your toaster. Your neighbor's car is whole again."),
        (3.5, "The damage moves over. For good. Dearer thing, bigger repair."),
        (3.1, "Your umbrella, for a bridge. You walk home wet."),
        (4.2, "Then you sit on Lily's violin. An hour before her first concert."),
        (3.2, "Your watch. Your phone. Your bike. Not dear enough."),
        (3.6, "Only one thing you own is that dear. Grandpa's violin."),
        (2.0, ""),
        (2.4, "Hers is whole."),
        (2.6, "She plays. Not one wrong note."),
        (3.2, "Then the lady beside you sees your open case."),
        (1.3, ""),
        (3.4, "A pencil. A button. A comb. Somebody's walking stick."),
        (3.0, "It runs through the whole hall. Like rain."),
        (4.2, "And splinter by splinter, grandpa's violin..."),
        (3.4, "Not one whole pencil left in the hall."),
    ],
    "double": [
        (2.6, "You tap your nose. It doubles."),
        (5.0, "Whatever you tap doubles. Don't imagine too much, I know what you're thinking!"),
        (3.2, "Maya likes smart people. So you tap your head."),
        (1.8, "Now you know everything."),
        (1.8, ""),
        (3.2, "So you tap your arms. Up she goes."),
        (3.2, "Those arms don't bend. You can't put Maya down."),
        (3.2, "She's shouting something. One finger just reaches your ear."),
        (2.6, "Big ears catch the wind."),
        (3.3, "You land in the fountain. Cold water shrinks everything."),
        (4.0, "One more tap could save this. You keep your finger still."),
        (2.4, "Then she taps you. Here."),
        (2.4, "Your heart doubles."),
        (2.6, "The whole park hears it."),
        (4.2, "Don't use this power to impress your girlfriend or boyfriend though!"),
    ],
    "take-back": [
        (2.5, "You drop your mother's birthday cake."),
        (2.7, "So you take it back. Nobody saw a thing."),
        (2.9, "Now her day must be perfect. Broken window?"),
        (1.7, "Take it back. Easy."),
        (3.5, "Then her door. Happy birthday comes out as a squeak."),
        (2.2, "She laughs. Really laughs."),
        (2.6, "Embarrassing. Take it back."),
        (2.5, "Take two, deep voice: thank you, sir."),
        (3.8, "Take nine, roses in your teeth: she checks you for fever."),
        (2.2, "Take thirty-one. Perfect still isn't working."),
        (3.8, "You didn't just undo the squeak. You erased her laugh."),
        (1.6, "One last try."),
        (3.5, "Happy birthday, Mom! And you drop the cake. On purpose."),
        (2.6, "Oh! There you are!"),
        (1.5, ""),
        (3.6, "This one stays broken."),
    ],
    "deleted": [
        (3.2, "Tonight, every message you ever deleted gets sent."),
        (3.4, "Two hundred of them. All to Maya, who left."),
        (3.0, "You run in one shoe. You catch two."),
        (5.0, "The gray one flies low. The night you never came. You let it pass."),
        (3.2, "The rest land on her bed. She laughs."),
        (3.1, "Then the gray one lands on her knee."),
        (2.8, "She waited two hours in the rain."),
        (4.9, "Your mother was in hospital. It sounded like an excuse. So you deleted it."),
        (2.8, "Maya reads it twice."),
        (2.4, "On her doorstep, you wait. Nothing."),
        (1.5, ""),
        (3.0, "It isn't yours. Tonight works both ways."),
        (3.6, "She deleted more than you did."),
        (2.8, "You should have sent it."),
        (1.8, ""),
    ],
    "read-minds": [
        (3.0, "You can see what your dog thinks."),
        (3.3, "To him, you're a king. And to everybody else?"),
        (4.6, "Coffee on your cardigan. The whole bus is staring. So you read one."),
        (2.8, "She's thinking of a cheese sandwich."),
        (3.0, "The scariest man on the bus? Kittens."),
        (4.0, "Nobody is thinking about your stain. Nobody is thinking about you."),
        (4.5, "You try one more head. A small boy. Only a red kite."),
        (3.5, "You're late for work. The kite is up that tree."),
        (3.4, "You climb. There goes your sleeve. And your bus."),
        (2.8, "You read him again. Still only the kite."),
        (2.8, "Fine. You didn't climb for that."),
        (3.6, "So you walk off. And miss what's in it now."),
        (1.5, ""),
        (3.0, "Two heads now. You only know about one."),
    ],
    "three-wishes": [
        (4.6, "Today the next three wishes said near you come true. Lily's was first."),
        (4.3, "Biscuit still thinks he is small. He sits on your boss's car."),
        (2.2, "Your boss takes a deep breath."),
        (2.6, "I wish that dog would... Bread. Quick."),
        (3.0, "A wish only counts when finished."),
        (3.2, "I wish he was little again. Two gone."),
        (4.5, "One wish left. Yours was always a snowball fight. You could whisper it."),
        (3.0, "You carry it to a lonely bench."),
        (2.6, "You can't tell her what to wish."),
        (3.8, "I wish it would snow. Like when I was a girl."),
        (1.2, ""),
        (3.2, "In July."),
        (2.4, "That was the last one."),
        (2.4, "And then your ear goes cold."),
        (4.0, "And you never said it out loud."),
    ],
    "photo-of-tomorrow": [
        (3.8, "Midnight. Your phone shows tomorrow's three photos. You, hugging your boss."),
        (2.8, "Swipe. A gold cup. And a stranger's kiss."),
        (2.4, "Swipe. The last one: black."),
        (3.4, "So you skip work. Your boss comes looking."),
        (2.8, "He falls in. Somebody has to jump."),
        (3.6, "He hugs you so hard your phone takes it."),
        (3.8, "You're wet and covered in bread. Pigeons land. You freeze."),
        (4.3, "The fair thinks you're a statue. First prize: the mayor's kiss."),
        (4.6, "The black one is left. Your house is dark. You could stay outside."),
        (3.0, "You go in. Something breathes. Your thumb slips."),
        (1.2, ""),
        (2.6, "Then thirty candles."),
        (3.0, "You forgot your birthday. Tomorrow didn't."),
        (4.0, "Midnight again. Three new photos. You, your boss, one horse."),
    ],
    "one-day-back": [
        (3.4, "You ring a small bell. Your grandfather walks in."),
        (2.6, "Back until sunset. As your servant."),
        (4.3, "By the river your hat blows off. You only think: oh no."),
        (2.8, "Grandpa serves every wish. Even a thought."),
        (3.6, "Then he ties your shoe. Like when you were six."),
        (3.3, "So you sit on your hands. And want nothing."),
        (3.6, "It works. He rests. A whole hour."),
        (3.3, "The sun touches the hill. You want one thing."),
        (2.8, "That one, I can't do."),
        (2.8, "So you ring the bell. For him."),
        (3.6, "You pour his tea. Your coat goes over his knees."),
        (3.6, "The sun goes. His cup is still warm."),
        (1.5, ""),
        (3.6, "His knot holds. Even the dog can't undo it."),
    ],
    "hundred-feet-tall": [
        (3.0, "You sit up. Your roof comes with you."),
        (3.7, "Your sister's balloon ride. For once, you're eye to eye."),
        (2.4, "You wave back. Her balloon rocks."),
        (3.6, "One step toward her. Your sock is stuck in traffic."),
        (4.2, "You walk face first into a cloud. It goes up your nose."),
        (3.5, "You sneeze. Out goes her flame. Her balloon leaves town."),
        (2.9, "You run after her. The whole town jumps."),
        (3.3, "So you tiptoe. Your shoelace becomes a level crossing."),
        (3.0, "Too slow. She's coming down over the sea."),
        (1.5, ""),
        (4.2, "You hold out one hand. She lands like a ladybug."),
        (3.0, "You tiptoe her home. Where will you sleep?"),
        (2.0, "Again! AGAIN!"),
        (4.2, "Tomorrow. Tonight you put the roof back. Your feet sleep next door."),
    ],
    "boss": [
        (3.9, "The man who shouted at you for years brings your coffee."),
        (3.9, "Today, whatever you order gets done. Your dog leads the meeting."),
        (3.0, "In a pool. Your old boss takes notes."),
        (3.0, "Everybody goes home at three. They love it."),
        (4.0, "At four, a client calls. He wants his boxes by morning."),
        (4.0, "One order would bring them all back. You don't give it."),
        (4.5, "So you pack alone. Box twelve. Box forty. Then you tape yourself in."),
        (3.4, "One lamp still burns. Across town, somebody sees it."),
        (3.8, "Your people come back. In pajamas. Nobody called them."),
        (2.8, "By sunrise, every last box rolls out."),
        (3.6, "And the man who shouted at you for years..."),
        (2.4, "Careful. It's hot."),
        (1.5, ""),
        (3.8, "Nobody ordered this coffee."),
    ],
    "the-powers": [
        (3.6, "You jump out of bed. And you don't come down."),
        (3.2, "No wings. No cape. So how strong are you?"),
        (3.4, "Up here it's freezing. One loop, because you can."),
        (4.2, "Your hands glow. You aim at the empty sea. And let go."),
        (3.2, "Your light runs to the edge of the world."),
        (2.8, "Then you remember. The world is round."),
        (3.4, "Your light is coming back. Straight at Maya's house."),
        (2.6, "You race your own light home."),
        (3.6, "Both hands out. You catch it."),
        (3.0, "It shoves you back over every roof."),
        (3.8, "Then you throw it up. Fingers wide, to spread it thin."),
        (2.6, "The whole town looks up."),
        (1.5, ""),
        (3.4, "Socks come in pairs."),
    ],
}
FIFTEEN = list(PAPER)

def raw(n): return json.loads(ST._file(os.path.join("first", n + ".json")))
def tale(n): return ST.read(raw(n))

@pytest.mark.parametrize("n", FIFTEEN)
def test_it_reads_whole_and_nothing_in_it_is_broken(n):
    st = tale(n); assert st["id"] == n and ST.broken(ST.faults(st)) == [], ST.faults(st)
    assert len(ST.pictures(st)) <= 8 and len(ST.filmed(st)) <= 7 and ST.shots(st)[0]["seconds"] >= 2.5 > ST.FIRST_S and ST.shots(st)[0]["hero"] and SP._other_opening(st) and st["own_question"]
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

def test_the_list_is_shoes_and_then_the_fifteen_in_the_order_of_showing_and_none_waits():
    d = json.loads(ST._file("first.json")); order = ["shoes", "float", "stop-time"] + FIFTEEN[2:] + ["shadow", "fly-unseen"]; assert d["stories"] == [n + ".json" for n in order] and d["waiting"] == [] and [st["id"] for st in first_list()] == order
    assert d["note"].endswith("dreams.json and she-feels-it.json are not told.")
