"""K32 (30 Dec 2026): nothing old, nothing stale. Each test holds one class of fault that was mended, not the one word: how a viewer's line is cased and cut, what the orders to a model may still name,
which figures the owner reads, which papers a note may name, and which pictures a proof sends out."""
import ast, glob, json, os, re

from whatifs import core, clickrules as CK, craft as CR, freemotion as FM, owner_brief as OB, scenecut as SC
from whatifs.org import council as CO

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RETIRED_SHOW = re.compile(r"(?i)\bscience\b|courtroom|inspector vale|dr\.? grimm|nana rosa|trial grammar|recurring cast|recurring characters")


def _source(name):
    with open(os.path.join(ROOT, "whatifs", name), encoding="utf-8") as f: return f.read()


def _titles():
    out = []
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "title" and isinstance(v, str): out.append(v)
                walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    for path in glob.glob(os.path.join(ROOT, "whatifs", "data", "**", "*.json"), recursive=True):
        with open(path, encoding="utf-8") as f: walk(json.load(f))
    return [t for t in dict.fromkeys(out) if t.lower().startswith("what ")]


def test_no_viewer_text_is_cased_with_str_title():
    for name in ("scenecut.py", "publish.py", "release.py", "seo.py", "daytwo.py", "longlearn.py", "shorts2.py", "comicfilm.py", "paintfilm.py", "community.py"):
        bad = [n.lineno for n in ast.walk(ast.parse(_source(name))) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "title" and not n.args]
        assert bad == [], (name, bad)
    assert core.cap_words("YOU CAN'T SEE WHAT'S THERE") == "You Can't See What's There"


def test_a_title_is_cut_between_words_and_never_left_on_a_joining_word():
    long = "What if your grandmother could taste every single lie that you have ever told to her at the dinner table"
    words = long.split()
    for most in range(20, len(long)):
        got = core.whole_words(long, most)
        assert len(got) <= most and got.split() == words[:len(got.split())] and got.split()[-1].lower() not in ("a", "the", "to", "of", "at", "your", "her"), (most, got)
    cut = SC.title_of(long, {})
    assert len(cut) <= 60 and cut.split() == words[:len(cut.split())] and cut.split()[-1].lower() not in ("a", "the", "to", "of", "at", "your", "her"), cut
    short = "What if your grandmother could taste every lie you told"      # fits as it is; with the scene's number behind it, it no longer does
    for n in (1, 2, 12):
        head, tail = SC.title_of(short, {"scene": n}).split(" - ")
        assert len(head) + len(tail) + 3 <= 60 and tail == f"scene {n}" and head.split() == short.split()[:len(head.split())], (head, tail)


def test_cover_words_never_stop_in_mid_phrase():
    titles = _titles(); assert len(titles) > 20
    for t in titles + ["YOUR DOG CAN HEAR EVERY THOUGHT"]:
        got = SC.cover_words(t).split()
        whole = got == t.upper().strip(" ?!.").split()[-len(got):]
        assert got and (whole or got[-1].lower() not in SC.COVER_OPEN and not got[-1].endswith("'S")), (t, got)


def test_the_drawn_words_keep_a_price_and_a_share_whole():
    assert SC._clean_hook("You owe $1,000, a 3.5% share.") == "YOU OWE $1,000 A 3.5% SHARE"


def test_no_order_to_a_model_names_the_retired_show(setting):
    orders = {"craft": CR.INTAKE_PROMPT.split("Return JSON:")[0], "owner brief": OB.COACH, "council": CO.COUNCIL_SYSTEM, "titles": CK.TITLE_ASK}
    for painted in ("FALSE", "TRUE"):
        setting("PAINTED_ON", painted); orders[f"channel {painted}"] = core.channel_is()
    for name, text in orders.items(): assert not RETIRED_SHOW.search(text), (name, RETIRED_SHOW.search(text).group(0))
    assert "painted" in orders["channel TRUE"] and "stage" not in orders["channel TRUE"]
    for name, start in (("hours.py", "You localize YouTube titles"), ("insights.py", "You classify viewer suggestions"), ("caretaker.py", '"policy_rescue", ')):
        text = _source(name); at = text.find(start); assert at >= 0, (name, start)
        assert not re.search(r"(?i)science (channel|'what if'|premise|youtube)", text[at:at + 900]), name


def test_no_note_of_a_setting_names_a_paper_that_is_not_there():
    for key, value in core.DEFAULTS.items():
        note = value[1]
        assert "SETUP_CHECKLIST" not in note, key
        for path in re.findall(r"\b(docs/[A-Za-z0-9_/]+\.md)", note): assert os.path.isfile(os.path.join(ROOT, path)), (key, path)


def test_a_proof_sends_out_our_own_painted_pictures_only():
    assert [p for p, _words in FM.PROOF_STILLS if not p.startswith("data/story/style/")] == []
    said = " ".join(w for _p, w in FM.PROOF_STILLS) + FM.FELT_MOVE
    assert not re.search(r"(?i)photograph|photoreal|realistic|tornado", said)
