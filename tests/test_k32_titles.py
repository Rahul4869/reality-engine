"""K32 (31 Dec 2026): a hundred titles with apostrophes, numbers, sums of money and names walk through every place that touches a title, a line on a cover or a description. What comes out is
never cut inside a word, never recased into You'Re, never short of its $ or its comma, and a cut title never stops on a joining word."""
import json, re

import pytest

from whatifs import clickrules as CK, core, comicfilm as CF, daytwo as DT, longlearn as LL, publish as PUB, release as REL, scenecut as SC, seo as SEO

TITLES = """What If You Could Read Minds On A First Date?
What If Your Girlfriend Could Feel Everything You Feel?
What If You Parachuted Into a Thundercloud?
What If You Started to Drown in Space?
What If Your Elevator Stopped Between Floors?
What If You Were Ten Times Taller?
What If You Sank Into a Corn Silo?
What If Your Grandmother Could Taste Every Lie You Tell Her?
What If Your Ex Got Every Message You Ever Deleted?
What If Your Phone Showed Tomorrow's Photos?
What If You Woke Up With Goku's Powers?
What If Your Boss Had To Take Your Orders?
What If You Could Double Any Part Of Your Body?
What If You Fell Into Her Dream Of Another Man?
What If Every Lie Made You Float?
What If You Could Fly Only When Nobody Looks?
What If You Woke Up 100 Feet Tall?
What If You Turned Invisible, Except One Sock?
What If Grandpa Came Back For One Day, As Your Servant?
What If You Sat On Your Sister's Violin?
What If Your Shadow Did What You Really Want?
What If She Felt Your Heart Race Before You Proposed?
What If Your Shoes Gave Away Your Crush?
What If Everyone Heard The Song In Your Head?
What If Time Stopped While You Held Your Breath?
What If You Could Take Back Any Mistake?
What If You Could Talk To Animals?
What If You Saw The Reply Before You Sent The Text?
What If The Next Three Wishes Said Near You Came True?
What If Shaking Hands Swapped Your Voices?
What If You Had Seven Superpowers And Still Couldn't Propose?
What If You Found $1,000,000 In Your Dad's Old Coat?
What If Every Lie Cost You $5?
What If You Owed $3,500 To Your Own Shadow?
What If Your Dog Could Spend Your $20?
What If You Won $2.5 Million But Couldn't Tell Mom?
What If Your Wallet Refilled To $100 Every Midnight?
What If A Stranger Paid You $1,000 To Stay Silent?
What If Your Rent Was $1 A Second?
What If You Bought Back Yesterday For $50?
What If Maya Could Hear What You Didn't Say?
What If Mr. Grubb Had To Work For You?
What If Lily Drew Things That Came True?
What If Biscuit Could Talk For 60 Seconds?
What If Sam's Ex Lived Inside His Mirror?
What If Priya Woke Up As Her Own Grandma?
What If Leo's Wish Came With 3 Rules?
What If Nina Remembered Every Day Twice?
What If Omar Could Rewind 10 Seconds?
What If Jess Saw Everyone's Bank Balance?
What If Tom's Lies Appeared On His Forehead?
What If Aunt Rosa's Recipe Made People Honest?
What If Your Best Friend's Secrets Glowed?
What If You Couldn't Stop Telling The Truth?
What If You Didn't Need To Sleep For 30 Days?
What If You Weren't Allowed To Say "No"?
What If You'd Already Lived This Day 1,000 Times?
What If Your Phone's Battery Was Your Heartbeat?
What If The World's Clocks Ran 2 Hours Fast?
What If Your Reflection Didn't Agree With You?
What If You're The Only One Who Can't Forget?
What If Nobody Could Remember Your Name?
What If Your Kisses Rewound Time By 5 Minutes?
What If Every Text You Sent Arrived 10 Years Later?
What If You Aged 1 Year Every Time You Lied?
What If Your Heart Skipped To 2040?
What If You Could Only Whisper For 24 Hours?
What If Your Mum Could See Through Your Eyes?
What If Your Wedding Ring Told The Truth?
What If You Swapped Lives With Your 8-Year-Old Self?
What If Your Crush Heard Your 3 A.M. Thoughts?
What If Your Alarm Clock Knew When You'd Die?
What If You Got A Second Chance At 17?
What If Your Door Opened To 1999?
What If Rain Fell Only On Liars?
What If Your Voice Stayed In Every Room?
What If Your Boss Could Feel Your Boredom?
What If Your Neighbour's Wi-Fi Read Your Mind?
What If Your Landlord Shrank To 6 Inches?
What If Your Fridge Judged Every Snack?
What If Your Car Refused To Drive To Work?
What If Your Teacher's Chalk Came Alive?
What If Santa Sent You A $900 Bill?
What If Your Birthday Candles Really Worked?
What If Gravity Forgot You For 7 Minutes?
What If Your Twin Got Your Memories?
What If Your Ex's Hoodie Controlled Her Mood?
What If You Could Pause One Person, Forever?
What If Your Family Spoke Only In Questions?
What If Everyone's Age Floated Above Their Head?
What If Your Dreams Were Streamed To Your Class?
What If You Could Buy One Hour For $10,000?
What If Your Laugh Made Money Fall From The Sky?
What If The Moon Followed Only You Home?
What If Your Grandpa's Violin Played By Itself?
What If You Heard Your Own Funeral A Week Early?
What If Your Diary Answered Back In Red Ink?
What If You Could Borrow Anyone's Courage For A Day?
What If Your Little Brother Ruled The House For 1 Week?
What If Your Smile Could Unlock Any Door In The City?
What If Your Haircut Cost $75 Million?
What If Every Minute You Slept Paid You $8?
What If You Were Paid $1 For Every Step You Didn't Take?
What If Your Girlfriend's Cat Kept A List Of Your Lies?
What If You Could Hear What Your Dog Really Thinks Of Your Boss And His 3 Sons?""".split("\n")
LONG = [t + " And What If It Happened Again The Very Next Morning, In Front Of Everyone You Know?" for t in TITLES[::9]]
JOINING = ("a", "an", "the", "and", "or", "but", "of", "to", "in", "on", "at", "for", "with", "from", "into", "as", "by", "your", "his", "her", "my", "our", "their", "its")


def words(s):
    return [w.strip("\"'.,;:!?()").lower() for w in str(s).split() if w.strip("\"'.,;:!?()")]


def whole_start(got, src):
    """got is the beginning of src, word for word (a mark may fall off the last word)."""
    g, s = words(got), words(src)
    return bool(g) and g == s[:len(g)]


def never_recased(got):
    return not re.search(r"[a-z]['\u2019][A-Z]", got)      # You'Re, Can'T


def test_there_are_a_hundred_titles_with_all_they_must_carry():
    assert len(TITLES) >= 100 and len(set(TITLES)) == len(TITLES)
    assert sum("'" in t for t in TITLES) >= 25 and sum("$" in t for t in TITLES) >= 14 and sum(any(c.isdigit() for c in t) for t in TITLES) >= 30


@pytest.mark.parametrize("on", ["TRUE", "FALSE"])
def test_the_words_under_a_short_keep_its_title_whole(setting, on):
    setting("STORY_ON", on)
    for i, t in enumerate(TITLES):
        row = {"id": f"SH{i:03d}", "kind": "short", "title": t, "premise": t, "script": f"{t[:-1]}, and you can't look away.\nYou pay $1,000 for it."}
        tx = REL.texts(row)
        assert tx["youtube"]["title"] == t and t in tx["instagram"]["caption"] and t in tx["facebook"]["description"], (t, tx["youtube"]["title"])
        for said in (tx["youtube"]["description"], tx["instagram"]["caption"], tx["facebook"]["description"]): assert never_recased(said), said
        title, desc, _tags = PUB.clean_meta(t, tx["youtube"]["description"], tx["youtube"]["tags"])
        assert title == t and desc == tx["youtube"]["description"].strip()
        assert PUB.ig_reel_params(tx["instagram"]["caption"])["caption"] == tx["instagram"]["caption"]
        assert PUB.fb_reel_finish(tx["facebook"]["description"], "1")["description"] == tx["facebook"]["description"]
        assert whole_start(SEO.playlist(row)[0].rstrip(" ."), SEO.playlist(row)[0])


def test_a_scene_short_is_named_with_whole_words(setting):
    for i, t in enumerate(TITLES + LONG):
        for p in ({"title": t}, {"question": t}, {"hook": t.upper().rstrip("?")}, {}, {"scene": 12}):
            got = SC.title_of(t, p); head = got.split(" - ")[0]
            assert len(got) <= 60 and never_recased(got) and whole_start(head, t), (t, p, got)
            if len(words(head)) < len(words(t)) and not p.get("hook"): assert words(head)[-1] not in JOINING, (t, got)
        other = SC.title_of("What If Something Else Happened?", {"title": t})
        assert other == (t if len(t) <= 60 else other) and len(other) <= 60
        got = SC._clean_title(t, t); assert len(got) <= 60 and whole_start(got.split(" - ")[0], t) and never_recased(got), got


def test_a_cover_and_a_hook_stand_as_whole_words(setting):
    for t in TITLES + LONG:
        got = SC.cover_words(t); g, s = words(got), words(t)
        assert g and any(s[k:k + len(g)] == g for k in range(len(s))) and never_recased(got), (t, got)
        end = words(got)[-1]
        assert got.split() == t.upper().strip(" ?!.").split()[-len(got.split()):] or end not in SC.COVER_OPEN and not end.endswith("'s"), (t, got)
        assert CF._title_words(t) == got or re.search(r"\d", t)
        hook = SC._clean_hook(t); h = words(hook)
        assert h == words(SC.BAN_RX.sub("", t))[:len(h)] and never_recased(hook), (t, hook)
        if len(words(t)) > 6: assert h[-1] not in SC.COVER_OPEN | SC.HOOK_OPEN_MORE and not h[-1].endswith("'s"), (t, hook)
        fallback = SC.wish_hook({"title": t}, [], 0, 0); f = words(fallback); core_of = words(SC.WHATIF_LEAD_RX.sub("", t))
        assert f and any(core_of[k:k + len(f)] == f for k in range(len(core_of))) and len(f) <= 6, (t, fallback)
        if len(f) < len(core_of): assert f[-1] not in SC.COVER_OPEN | SC.HOOK_OPEN_MORE or len(f) == 2, (t, fallback)
        for sum_ in re.findall(r"\$[0-9][0-9,.]*[0-9]", t)[:1]:
            if len(words(t[:t.index(sum_)])) < 6: assert sum_ in hook, (t, hook)


def test_a_new_name_for_a_film_is_cut_between_words():
    for t in TITLES + LONG:
        nxt = LL._next_title(t); end = next((e for e in LL._ends() if nxt.rstrip("?!").endswith(e)), None)      # K26: a follow-up says "Again" and the like, never "Part Two" (tests/test_k26_named_30dec.py)
        assert end and len(nxt) <= 60 and "Part Two" not in nxt and "?," not in nxt and "? " not in nxt[-20:] and whole_start(nxt.rstrip("?!")[:-len(end)], t), nxt
        second = DT._second_title({}, {"title_b": t}, "An Old Name"); assert len(second) <= 60 and (whole_start(second, t) if second else CK.title_faults(core.whole_words(t, 60))), (t, second)      # the day-two title keeps the title rules (daytwo._lawful): none, or whole words
        for most in (60, 100):
            cut = core.whole_words(t, most); assert len(cut) <= most and whole_start(cut, t) and (cut == t or words(cut)[-1] not in JOINING), cut


def test_a_long_description_loses_its_end_never_half_a_word():
    line = "You wake up at noon and your dad's old coat holds $1,000,000, and you can't tell a soul. "
    text = "\n".join([line * 9] * 12) + "\n\n#whatif #stories"
    size = lambda x: len(x.encode("utf-8"))
    for most, got in ((4900, PUB.clean_meta("t", text, [])[1]), (2100, PUB.ig_reel_params(text)["caption"]), (2000, PUB.fb_reel_finish(text, "1")["description"]),
                      (4900, core.whole_text(text + " caf\u00e9" * 900, 4900, size))):
        assert size(got) <= most and text.startswith(got[:2000]) and set(words(got)) <= set(words(text + " caf\u00e9")), (most, got[-80:])
        assert got.split()[-1] in text.split() + ["caf\u00e9"], got[-40:]
    assert core.whole_text("short and whole", 100) == "short and whole"
