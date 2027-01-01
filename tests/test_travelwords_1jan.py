"""1 Jan 2027: words that travel. A film's paper names the person everybody knows, the message its line answers and a deal with two true sides; its little stories, its poll and its first comment say them. Offline, made-up stories only."""
import datetime as dt, json, re
import pytest
from tests import test_comicwrite as TC
from whatifs import comicfilm as CF, comicidea as CI, comicwrite as CW, core, filmlaws as FL, ladder as LAD, publicdoor as DOOR, publish as PUB, release as REL, seo as SEO, setplan as SPL

NOW = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc)
LID, TITLE = "TRLONG00000001", "What if your kettle heard every lie?"
MIRROR = "You know who says 'on my way' with wet hair."
SEND = {"line": "The kettle heard that.", "who": "she lifts the lid", "why": "everybody has lied about it", "answers": "Only one beer, I swear."}
DEAL = {"claim": "You would throw out a kettle that sings at every lie.", "ask": "Which goes first in your house?", "a": "the kettle", "b": "the lies",
        "for": "It ended a marriage.", "against": "His daughter believes him."}
OLD = {k: DEAL[k] for k in ("claim", "ask")}
QUESTION = "Which goes first in your house: the kettle or the lies?"
PEOPLE = [{"name": "Nell", "sex": "she"}, {"name": "you"}]
NEVER = re.compile(r"https?:|www\.|youtu\.be|\btag\b|send this", re.I)


@pytest.fixture(autouse=True)
def _clean(setting):
    PUB.FAKE_FAULTS.clear(); setting("PAUSED", "FALSE"); setting("COMIC_DRAWER", "cutout"); yield; PUB.FAKE_FAULTS.clear()


def paper(**more): return dict({"people": PEOPLE, "mirror": MIRROR, "send_on": SEND, "dare": DEAL}, **more)


def film(rec=None, lid=LID, days=9):
    """A public long film whose short record is what comicfilm.short_rec keeps of its paper."""
    at = core.iso(NOW - dt.timedelta(days=days))
    core.store().append("Specials", [{"ts": at, "id": lid, "kind": "setfilm", "format": "comic", "title": TITLE, "yt_id": "yt" + lid, "status": "POSTED", "posted": at}])
    if rec is None:
        rec = CF.short_rec({"title": TITLE}, {k: "x" for k in ("engine", "palette", "opening", "ending")}, {"lines": [{"say": "The kettle sings."}], "paper": paper()})
    SPL._row(CI.REC, lid, NOW - dt.timedelta(days=days), title=TITLE, json=json.dumps(rec)); return rec


def scene(n, lid=LID):
    row = {"ts": core.iso(NOW - dt.timedelta(days=8 - n)), "id": f"SHTR0{n}", "kind": "short", "format": "D", "slate": f"story:{lid}.{n}", "turns": f"story_scene_of={lid};story_scene={n}", "title": "So who will pour the tea now?",
           "premise": TITLE, "hook": "story", "script": "The kettle sings over the garden.\nThe cat pours the tea.", "made": core.iso(NOW - dt.timedelta(days=8 - n))}
    core.store().append("Specials", [row]); return row


def caps(row): tx = REL.texts(row); return tx["instagram"], tx["facebook"]["description"]


# ------------------------------------------------------------------ (a) the paper
def test_the_writer_is_asked_for_the_person_the_reply_and_the_two_sides():
    for k in ('"mirror"', '"answers"', '"for"', '"against"', '"a"', '"b"'): assert k in CW.SPINE and k in CW.kind_step(CW.SPINE) and k in CW.plot_step(CW.SPINE), k
    assert "at most 14 words, no name" in CW.SPINE and "at most 12 words" in CW.SPINE and "at most 25 letters" in CW.SPINE
    made = {"mirror": MIRROR, "people": [], "send_on": dict(SEND, answers="Only one beer, I swear")}
    shown = {"mirror": "You know who says 'I'm fine' with both fists shut.", "send_on": {"line": "Third time today.", "who": "x", "why": "y", "answers": "All good, don't worry"}}; deal = {"claim": "He was happier not knowing.", "ask": "Would you switch it off again?", "a": "leave it on", "b": "switch it off", "for": "One of them meant every kind word.", "against": "Only one did."}
    assert FL.travel(shown) == {"mirror": shown["mirror"], "reply": {"to": "All good, don't worry", "line": "Third time today."}} and FL.deal_of(deal) == deal and all(x in CW.SPINE for x in (shown["mirror"], "All good, don't worry", "Third time today.", *[v for k, v in deal.items() if k != "claim"]))      # the made-up example keeps the form it teaches
    assert "kettle" not in CW.SPINE and FL.travel(made)["reply"]["to"]
    assert FL.deal_of(DEAL) == DEAL and FL.dare_faults({"lines": [{"say": "x"}], "dare": DEAL}) == []


def test_no_waiting_paper_counts_as_old_because_of_the_new_fields():
    law = CW.law() + __import__("whatifs.telling", fromlist=["law"]).law()
    assert not any(w in law for w in ("mirror\"", "\"answers\"", "\"against\"")), "the laws whose marks a paper carries hold none of the new words"
    assert not {"mirror", "answers"} & set(CW.SPINE_KEYS)


def test_an_old_paper_is_still_valid_and_leaves_as_it_left_before(tmp_path):
    sp = TC.spine(); assert "mirror" not in sp and CW.read_spine(sp, strict=True)
    w = TC.Writer(); got = CW.run(TC.IDEA, "TROLD", ask=w, spent=lambda ep: 0.0, work=str(tmp_path)); assert "mirror" not in got["paper"]
    assert FL.deal_of(OLD) == OLD and FL.travel({}) == {} and FL.travel({"send_on": {"line": "x", "who": "y", "why": "z"}}) == {} and not FL.two_sided(OLD)
    assert FL.dare_kept([OLD], {"people": PEOPLE, "lines": [{"say": "The kettle sings."}]}, "WISH") == OLD


@pytest.mark.parametrize("field, bad", [("a", "a" * 26), ("b", "The Kettle."), ("a", "tag a friend"), ("a", "Nell")])
def test_an_answer_that_does_not_fit_takes_the_pair_away_and_never_the_dare(field, bad):
    got = FL.deal_of(dict(DEAL, **{field: bad}), FL.people_names({"people": PEOPLE}))
    assert "a" not in got and "b" not in got and got["claim"] == DEAL["claim"] and FL.two_sided(got)


@pytest.mark.parametrize("bad", ["You know Nell, who is always late.", " ".join(["word"] * 15), "Tag the one who is always late.", "Send this to your late friend.", "", None, 7])
def test_a_person_with_a_name_too_long_or_an_advert_is_left_out(bad): assert "mirror" not in FL.travel(paper(mirror=bad)) and "reply" in FL.travel(paper(mirror=bad))


def test_the_kept_dare_brings_its_two_sides_and_goes_before_a_bare_one():
    p = {"people": PEOPLE, "lines": [{"say": "The kettle sings."}]}; bare = {"claim": "Nobody needs a kettle.", "ask": "What would you boil first?"}
    assert FL.dare_kept([bare, DEAL], p, "WISH") == DEAL and FL.dare_kept([bare, OLD], p, "WISH") == bare
    named = dict(DEAL, claim="Nell should have kept it."); assert FL.dare_kept([named], p, "WISH") == dict(DEAL, claim="She should have kept it.")


# ------------------------------------------------------------------ (b) the two strangers take a side
def _write(tmp_path, sides, leave=0, sp=None, n=[0]):
    n[0] += 1; ans = {"retell": "a man, a kettle and a lie", "rule": TC.RULE, "loss": TC.LOSS, "leave": leave, "next": ""}; seen = []
    sp = sp or dict(TC.spine(), mirror=MIRROR, dare=dict(DEAL)); turn = iter(sides + sides)
    def stranger(prompt): seen.append(prompt); s = next(turn, ""); return dict(ans, **({"side": s} if s else {}))
    def mend(prompt): seen.append("MEND " + prompt); return {k: v for k, v in sp.items() if k != "mirror"}
    w = TC.Writer(spine=lambda p: json.loads(json.dumps(sp)), strangers=stranger, mend=mend)
    got = CW.run(TC.IDEA, f"TRSIDE{n[0]}", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / str(n[0]))); return got, w, seen


def test_both_strangers_on_one_side_give_the_mend_that_runs_one_line_and_refuse_nothing(tmp_path):
    got, w, seen = _write(tmp_path, ["A: it wrecks every dinner", "a, because I need my sleep"], leave=3)
    mend = next(s for s in seen if s.startswith("MEND ")); told = [l for l in mend.splitlines() if "splits nobody" in l]
    assert len(told) == 1 and '"the kettle"' in told[0] and 'Make the side of "the lies" stronger' in told[0] and '"against"' in told[0]
    assert "THE DEAL\n" in seen[0] and "A: the kettle\nB: the lies" in seen[0] and TC.steps(w).count("mend") == 1
    assert got["paper"]["mirror"] == MIRROR and got["paper"]["dare"] == DEAL      # the mend forgot the person: it is not lost
    for sides in (["A: one", "B: two"], ["A kettle is fun", "A kettle is fun"], ["", ""]):
        seen = _write(tmp_path, sides, leave=3)[2]; assert not any("splits nobody" in s for s in seen), sides


def test_one_side_alone_buys_no_mend_and_the_number_of_calls_is_the_same(tmp_path):
    old = TC.steps(_write(tmp_path, ["", ""], sp=TC.spine())[1])
    for sides in (["A: one", "A: two"], ["A: one", "B: two"]):
        got, w, seen = _write(tmp_path, sides); assert TC.steps(w) == old and "mend" not in old and got["paper"]["dare"] == DEAL
    assert "THE DEAL" not in _write(tmp_path, ["", ""], sp=TC.spine())[2][0]


# ------------------------------------------------------------------ (c) three little stories, three kinds of caption
def test_the_three_little_stories_open_with_the_person_the_reply_and_the_deal():
    film(); one, two, three, four = [scene(n) for n in (1, 2, 3, 4)]
    ig, fb = zip(*(caps(r) for r in (one, two, three, four)))
    assert ig[0]["caption"].startswith(MIRROR + "\n\n") and fb[0].startswith(MIRROR + "\n\n") and "poll" not in ig[0]
    reply = 'When they write "Only one beer, I swear":\n"The kettle heard that."\n\n'
    assert ig[2]["caption"].startswith(reply) and fb[2].startswith(reply) and "poll" not in ig[2]
    assert ig[1] == {"caption": f"{QUESTION}\n{DEAL['claim']}", "poll": ["The kettle", "The lies"]} and fb[1].startswith(f"{DEAL['claim']}\n{QUESTION}\n\n")
    assert not any(w in ig[3]["caption"] for w in (MIRROR, "kettle heard that", QUESTION))
    for c in [x["caption"] for x in ig] + [f.split("\n\n")[0] for f in fb[:3]]: assert not NEVER.search(c) and REL.text_issues("instagram", c) == [], c


def test_the_plain_line_under_the_question_names_the_film_when_that_line_is_due(monkeypatch):
    from whatifs import scenecut as SC
    film(); scene(1); monkeypatch.setattr(SC, "ig_search_line", lambda row, now=None: SC.IG_LINE_PREFIX + "What if your kettle heard every lie")
    assert caps(scene(2))[0]["caption"] == f"{QUESTION}\nWhole story on YouTube, search: What if your kettle heard every lie"


def test_an_old_film_and_a_story_of_its_own_keep_their_captions():
    film({"title": TITLE, "dare": OLD}); rows = [scene(n) for n in (1, 2, 3)]
    for r in rows: ig, fb = caps(r); assert ig["caption"].startswith("The kettle sings over the garden.") and "poll" not in ig and fb.startswith(r["title"])
    alone = dict(rows[0], id="SHOWN1", slate="", turns=""); assert SEO.travels(alone) == [] and SEO.under(alone, "Words.\n#a") == "Words.\n#a"


def test_the_cell_off_keeps_the_deal_in_the_caption_alone(setting):
    assert core.DEFAULTS["IG_POLL_ON"][0] == "TRUE"; setting("IG_POLL_ON", "FALSE"); film(); scene(1); ig, _fb = caps(scene(2))
    assert "poll" not in ig and ig["caption"].startswith(f"{DEAL['claim']}\n{QUESTION}\n\n")


# ------------------------------------------------------------------ (d) the poll
def test_the_poll_goes_as_meta_takes_it_and_an_answer_of_26_letters_never_reaches_it():
    assert json.loads(PUB.ig_reel_params("Which?", poll=("The kettle", "The lies"))["poll_attachment"]) == {"option_a": "The kettle", "option_b": "The lies"}
    assert "poll_attachment" in PUB.ig_reel_params("Which?", poll=("a" * 25, "\u00e9" * 25)) and len(PUB.ig_reel_params("Which?", poll=("a" * 25, "\u00e9" * 25))["poll_attachment"]) <= 200
    for poll in (("a" * 26, "b"), ("", "b"), ("One", "one"), ("a",), None, ('"' * 25 + "", "\\" * 25 + "x")): assert "poll_attachment" not in PUB.ig_reel_params("Which?", poll=poll), poll
    assert "poll_attachment" not in PUB.ig_reel_params("", poll=("a", "b"))
    assert "poll_attachment" in PUB.ig_reel_params(PUB.Asked("Which?", ("a", "b"))) and PUB.ig_reel_params("Which?") == PUB.ig_reel_params(str(PUB.Asked("Which?", ("a", "b"))))


@pytest.fixture
def post(monkeypatch, tmp_path):
    monkeypatch.setattr(DOOR, "ask", lambda *a, **k: None); monkeypatch.setattr(DOOR, "record_sent", lambda *a, **k: None); f = tmp_path / "m.mp4"; f.write_bytes(b"x")
    def go(rec=None):
        if not getattr(go, "row", None): film(); scene(1); go.row = scene(2)
        mid, sent, got, rc = REL._instagram(go.row, str(f), "digest", "", REL.texts(go.row), rec or {}, NOW)
        REL._save(go.row["id"], "instagram", NOW, native_id=mid, state=REL.state_of(rc), sent=sent, got=got, receipts=rc); return mid, sent, rc
    return go


def _rec(): return next(r for r in REL.records("SHTR02") if r["platform"] == "instagram")


def test_the_second_story_goes_out_with_its_poll(post):
    mid, sent, rc = post(); assert mid and json.loads(sent["poll_attachment"])["option_b"] == "The lies" and rc["poll"] == [REL.KEPT, "The kettle / The lies"] and rc["caption"][0] == REL.KEPT


@pytest.mark.parametrize("words", ["IG container: {'error': {'code': 100, 'error_subcode': 2207103}}", "IG container: not for this account"])
def test_a_poll_instagram_refuses_leaves_the_post_up_and_is_written_down(post, monkeypatch, words):
    real, tried = PUB.ig_reel, []
    def reel(url, cap, *a, **k):
        tried.append(getattr(cap, "poll", None))
        if tried[-1]: raise RuntimeError(words)
        return real(url, cap, *a, **k)
    monkeypatch.setattr(PUB, "ig_reel", reel); mid, sent, rc = post()
    assert mid and tried == [("The kettle", "The lies"), None] and "poll_attachment" not in sent and sent["caption"].startswith(QUESTION)
    assert rc["poll"][0] == REL.SKIPPED and "refused" in rc["poll"][1] and REL.state_of(rc) == REL.DONE


def test_a_poll_that_did_not_attach_is_written_down_and_the_post_stays(post):
    PUB.FAKE_FAULTS["instagram"] = {"poll": {}}; mid, sent, rc = post()
    assert mid and "no poll" in rc["poll"][1] and REL.state_of(rc) == REL.DONE and REL.polls(NOW + dt.timedelta(hours=73)) == []
    assert _rec()["receipts"]["poll"][0] == REL.SKIPPED and _rec()["native_id"] == mid


def votes(n, a, **more): return {"option_a": "The kettle", "option_b": "The lies", "option_a_votes_percentage": a, "option_b_votes_percentage": round(1 - a, 2), "total_votes": n, **more}


def test_on_day_three_the_votes_stand_on_the_reels_row_and_a_hundred_make_a_wish(post):
    post(); ask = {"poll": votes(240, 0.3)}; PUB.FAKE_FAULTS["instagram"] = ask
    assert REL.polls(NOW + dt.timedelta(hours=71)) == [] and REL.polls(NOW + dt.timedelta(hours=73)) == ["SHTR02"]
    assert _rec()["receipts"]["poll"] == [REL.KEPT, "240 votes: The kettle 30%, The lies 70%"]
    wish = [d["wish"] for _r, d in CI.newest(CI.WISH)]; assert len(wish) == 1 and 'choose "The lies" over "The kettle"' in wish[0] and QUESTION in wish[0]
    ask["poll"] = votes(900, 0.9); assert REL.polls(NOW + dt.timedelta(hours=80)) == [] and len(CI.newest(CI.WISH)) == 1      # read once
    mid, sent, rc = post(_rec()); assert rc["poll"][1].startswith("240 votes") and rc["caption"][0] == REL.KEPT      # a later pass over the row keeps it


@pytest.mark.parametrize("n, a", [(99, 0.2), (400, 0.5)])
def test_few_votes_or_a_draw_make_no_wish(post, n, a):
    post(); PUB.FAKE_FAULTS["instagram"] = {"poll": votes(n, a)}; assert REL.polls(NOW + dt.timedelta(hours=73)) == ["SHTR02"] and CI.newest(CI.WISH) == []


def test_a_poll_still_open_or_not_answered_is_asked_again_later_and_not_at_every_tick(post, monkeypatch):
    post(); n = []; ans = [(None, "Instagram did not answer: x"), (votes(5, 0.2, expiration_timestamp=core.iso(NOW + dt.timedelta(hours=100))), ""), (votes(150, 0.2), "")]
    monkeypatch.setattr(PUB, "ig_poll", lambda mid: n.append(1) or ans[len(n) - 1])
    for h, asked in ((73, 1), (80, 1), (98, 2), (99, 2), (101, 3), (120, 3)): REL.polls(NOW + dt.timedelta(hours=h)); assert len(n) == asked, h
    assert _rec()["receipts"]["poll"][1].startswith("150 votes")


def test_ig_poll_reads_metas_answer(monkeypatch):
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "MH", lambda: {}); got = {}; asked = []
    class R:
        def json(self): return got["r"]
    monkeypatch.setattr(PUB.requests, "get", lambda u, **k: asked.append(u) or R())
    for r, want in (({"poll_attachment": votes(3, 0.5)}, (votes(3, 0.5), "")), ({"poll_attachment": None}, ({}, ""))): got["r"] = r; assert PUB.ig_poll("77") == want
    got["r"] = {"error": {"message": "no right"}}; assert PUB.ig_poll("77")[0] is None and "no right" in PUB.ig_poll("77")[1] and asked[0].endswith("/77/poll_attachment")


# ------------------------------------------------------------------ (e) the deal is the long film's first comment
def test_the_deal_is_the_films_first_comment_and_ends_on_its_question(monkeypatch, setting):
    said = []; monkeypatch.setattr(PUB, "yt_comment", lambda v, t: said.append(t) or f"c{len(said)}"); setting("SHORT_OWN_COMMENT_ON", "TRUE")
    monkeypatch.setattr(CF, "coming_ask", lambda *a, **k: {"claim": "Next one", "ask": "Who comes?", "film": "X"})
    core.set_setting("OWN_COMMENT_STATE", json.dumps([{"long": "BEFORE", "turn": "dare"}]))      # the hidden thing's turn: the deal goes first all the same
    film(days=0.2); assert LAD.own_comment(NOW) == 1
    assert said[0] == f"{DEAL['claim']}\n{DEAL['for']}\n{DEAL['against']}\n{QUESTION}" and not NEVER.search(said[0])
    assert LAD.turn_of_film(LID) == "dare" and LAD.WISH_ASK in LAD.with_wish_ask(LID, "The story.")


def test_a_film_with_the_old_dare_keeps_its_comment():
    film({"title": TITLE, "dare": OLD}); assert LAD._long_question({"id": LID, "title": TITLE}, nxt={}) == f"{OLD['claim']} {OLD['ask']}"
