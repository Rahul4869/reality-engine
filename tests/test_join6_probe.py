"""JOIN6 (12 Dec 2026): the promise line-up's offline lottery. PR 15's paid check (run 2) went red on EP202612120423: viewer_probe FAILED, the
script gate dropped the episode for its one rewrite, and the rehearsal (tools/rehearsal.py, the first long video after the trial) asserted it made.
The line-up's decoys and their places are drawn from the D13 probe run's session id, a hash of the episode id - so the clock minute decides. Two
stand-in artefacts let a decoy title win the offline reader on some of those seeds, for nothing a real reader would do:
(i) the stand-in writer's filler says a decoy's word: 'At hour 1 the tide clock stalls' -> 'What If Clocks Ran Backward After Midnight?'
    (measured on d76e3fc: 164 of 420 seeds FAIL the F2 shadow film);
(ii) the stand-in's continuity callback, put in the middle of a WI_SMALL script (about 12 lines), lands on the 30-s edge (71-74 words in,
    28.0-33.5 s on 28 saved films) and names the rehearsal's last topic, which is a decoy word for word ('Remember the last case: if rain fell
    upward for an hour.'): 167 of 420 seeds FAIL the F1 shadow film, EP202612120423's own seed among them - the paid run's red.
The real decoys, the real reader and the product's gate are not touched."""
import datetime as dt, json, re
from whatifs import fakes as FK, formats as FMT
from whatifs.core import S
from whatifs.growth import _stems
from whatifs.org import layman as LAY
from whatifs.org.runner import _sid

SHADOW = "What If Your Shadow Arrived One Second Late?"
DEC = set().union(*(_stems(d) for d in LAY.DECOYS))
def U(lines): return [{"start": t, "end": t + 2.0, "text": x} for t, x in lines]
F2_SHADOW = U([(0.3, "Your shadow is gone this morning."), (3.1, "Your First Days Without the Shadow (Day 1)."), (5.9, "YOU wake up."), (7.0, "Something is wrong."),
               (9.2, "Right now, you and about eight billion people are doing something ordinary."), (14.0, "At hour 1 the tide clock stalls."),
               (16.3, "But at exactly noon, all of you do it at once."), (20.5, "That adds up to a number nobody has ever written down for you."),
               (24.3, "By day 1 the beaches are strange."), (26.6, "The court notes your jaw dropped."), (28.8, "A like makes it official."), (30.8, "Mm.")])      # the first 30 s of the F2 shadow film (EP202612112345, a green 8015d81 rehearsal), unit by unit
def minutes(n=420, start="202612120400"):
    t0 = dt.datetime.strptime(start, "%Y%m%d%H%M")
    return ["EP" + (t0 + dt.timedelta(minutes=k)).strftime("%Y%m%d%H%M") for k in range(n)]
def seed(ep): return _sid("D13", "probe", ep, "", 1)          # the D13 probe run's session id (runner.run: no key, first attempt) - the line-up's seed

def said(line): return 0 if line.startswith(("## BEAT", "[pause")) else len(re.sub(r"^[A-Z]+:\s*", "", re.sub(r"\[[^\]]*\]", " ", line).strip()).split())
def opening_words(): return S("PLAIN_OPENING_SEC", float) / 60.0 * S("WPM_ESTIMATE", float)

def test_join6_a_decoy_word_of_the_stand_in_filler_never_takes_the_line_up(setting):
    assert seed("EP202612112307") == "S-A0CA63058595" and seed("EP202612112308") == "S-5812DF4825ED"      # the seeds two saved films' probes were drawn with (as measured)
    bad = [ep for ep in minutes() if LAY.probe(seed(ep), SHADOW, F2_SHADOW)["status"] != "pass"]
    assert not bad, (f"{len(bad)} of 420 line-up seeds FAIL the F2 shadow film", bad[:4])

def test_join6_the_reader_discounts_only_decoy_words_that_the_filler_alone_says(setting):
    """The topic's words always count, and so do the filler's words of no decoy: the pillow film's 4th word 'once' comes only from the filler
    ('all of you do it at once') and must stay - without it the callback's rain title (4 of 4) would beat ours (3 of 4), the case RULING_B10N rules."""
    assert FK._filler_only("At hour 1 the tide clock stalls.") == {"hour", "clock"}
    assert FK._filler_only("The tide clock of the harbour. At hour 1 the tide clock stalls.") == {"hour"}          # 'clock' is said outside the filler too: it counts
    assert FK._filler_only("Remember the last case: if rain fell upward for an hour.") == set()                     # the callback is no filler (RULING_B10N)
    assert FK._filler_only("But at exactly noon, all of you do it at once.") == set()                               # no decoy word: nothing is discounted

def test_join6_every_decoy_word_the_stand_in_writer_says_is_filler_the_reader_discounts(setting):
    """Pins (i) whole: whatever the stand-in writer answers - each format, the voice rule on or off, a retention fix - no word of a decoy title in it
    reaches the offline reader. A new stand-in line that says a decoy's word is red here before it can be red on a paid run."""
    seen = 0
    for inside in ("FALSE", "TRUE"):
        setting("INSIDE_ON", inside)
        for fmt in ("", "F1", "F2", "F3"):
            for prompt in ("Write the narration, ~154 words.", "RETENTION FIX. Title: What If Every Pillow Floated Away? | write ~154 words."):
                with FMT.using(fmt):
                    body = json.loads(FK.fake_reply("writer", prompt))["script"]
                spoken = " ".join(re.sub(r"\[[^\]]*\]", " ", l) for l in body.split("\n") if not l.startswith(("## BEAT", "[pause")))
                left = (_stems(spoken) & DEC) - FK._filler_only(spoken); seen += bool(_stems(spoken) & DEC)
                assert not left, (fmt, inside, prompt[:14], sorted(left))
    assert seen, "the stand-in writer said no decoy word at all: this test proves nothing"

def test_join6_the_stand_in_callback_is_never_said_inside_the_opening_the_line_up_reads(setting):
    script = json.loads(FK.fake_reply("writer", "Write the narration, ~154 words."))["script"]
    system = ("PALACE CITATIONS: cite what you use.\nMUST CITE (continuity): [PI-0123456789]\n"
              "- [PI-0123456789] ACCEPTED: Case 3 (rain): What if rain fell upward for an hour?")
    for k in (0, 1):
        if k: script = "\n".join(l for l in script.split("\n") if not l.startswith("## BEAT"))          # no beat lines: another middle, the same words
        lines = FK.fake_cite({"script": script}, system)["script"].split("\n")
        at = next(i for i, l in enumerate(lines) if "Remember the last case: " in l)
        before = sum(said(l) for l in lines[:at])
        assert before >= 1.5 * opening_words(), (k, before, lines[at])
        assert sum(said(l) for l in lines[at + 1:]) >= 0.15 * sum(said(l) for l in lines), (k, "the callback was pushed into the ending")
    kept = FK._keep_given_callback(script.split("\n"), "NARRATION:\n[DIRECTOR] [calm] Remember the last case: if rain fell upward for an hour.\n")
    at = next(i for i, l in enumerate(kept) if "Remember the last case: " in l)
    assert sum(said(l) for l in kept[:at]) >= 1.5 * opening_words(), "a rewrite put the callback back inside the opening"
