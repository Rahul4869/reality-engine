"""28 Dec 2026: every new long story knows which real hit proved its wish. A wish row keeps the
film's own public id, its own view number as read and the day ("hit", "views", "at") - never its
title, its channel or any figure over several channels; the idea step names the wish by number
("from") and code turns that number into the hit; among ideas the judge rates alike the proven
one stands first and none is thrown away for having no hit; the film's record (kind REC) carries
the hit on. Invented films only; no request leaves the machine."""
import datetime as dt
import json

from whatifs import core, comicidea as CI, smallwatch as SW

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)
HIT_A, HIT_B = "hitAAA111xx", "hitBBB222yy"


def asker(*replies):
    calls, left = [], list(replies)

    def ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        calls.append({"role": role, "prompt": prompt, "system": system, "max_tokens": max_tokens, "step": step})
        r = left.pop(0) if left else {}
        if isinstance(r, Exception):
            raise r
        return r

    ask.calls = calls
    return ask


def idea(title, wish, **kw):
    d = {"title": title, "wish": wish, "engine": "grows", "palette": "warm", "opening": "thing", "ending": "gift",
         "rule": "every wave is answered", "catch": "one wave a day is lost", "stakes": "your home"}
    d.update(kw)
    return d


def wish_rows():
    return [json.loads(r["json"]) for r in core.store().rows("Stories") if r.get("kind") == CI.WISH]


def idea_rows(state="waiting"):
    return [d for d in CI.ideas(state)]


# ------------------------------------------------------------------ 1: the proof is kept, and only the proof
def test_a_wish_row_keeps_its_films_id_views_and_day_and_nothing_of_the_film():
    CI.file_wishes([{"wish": "to never be late", "hit": HIT_A, "views": 900000, "at": "2026-12-20",
                     "title": "I Fixed Every Clock In Town", "channel": "UCsecretchannel", "channel_id": "UCsecretchannel"}], NOW)
    rows = wish_rows()
    assert rows == [{"wish": "to never be late", "hit": HIT_A, "views": 900000, "at": "2026-12-20"}], rows
    text = repr(core.store().rows("Stories")).lower()
    assert "fixed every clock" not in text and "ucsecretchannel" not in text, text   # never a title, never a channel


def test_a_wish_without_proof_is_filed_as_before_and_an_old_row_stays_valid():
    CI.file_wishes(["to never be late"], NOW)
    assert wish_rows() == [{"wish": "to never be late"}]
    core.store().append("Stories", [{"ts": core.iso(NOW - dt.timedelta(days=1)), "kind": CI.WISH, "id": "CWold1",
                                     "json": json.dumps({"wish": "to be noticed kindly"})}])
    got = CI.round_wishes([d for _r, d in CI.newest(CI.WISH)], NOW)
    by_wish = {d["wish"]: d for d in got if isinstance(d, dict)}
    assert by_wish["to be noticed kindly"] == {"wish": "to be noticed kindly"} and by_wish["to never be late"] == {"wish": "to never be late"}


def test_the_views_go_after_the_purges_days_and_the_id_stays():
    CI.file_wishes([{"wish": "to never be late", "hit": HIT_A, "views": 900000, "at": "2026-12-20"}], NOW)
    SW.purge(core.store(), NOW + dt.timedelta(days=SW.PURGE_AT - 1))
    assert wish_rows()[0].get("views") == 900000, wish_rows()
    SW.purge(core.store(), NOW + dt.timedelta(days=SW.PURGE_AT + 1))
    got = wish_rows()[0]
    assert "views" not in got and got["hit"] == HIT_A and got["wish"] == "to never be late", got


# ------------------------------------------------------------------ 2: the idea names its wish by number
WISHES = [{"wish": "to never be late", "hit": HIT_A, "views": 777000, "at": "2026-12-20"},
          {"wish": "to be chosen first", "hit": HIT_B, "views": 555000, "at": "2026-12-20"},
          "to be heard by everyone"]


def test_make_numbers_the_wishes_and_code_turns_from_into_the_hit():
    replies = {"ideas": [
        idea("What If You Hummed To Every Kettle For Years", "to notice the kettle", **{"from": 2}),
        idea("What If You Waved At Every Bus For Years", "to notice the bus", **{"from": 99}),
        idea("What If You Thanked Every Door For Years", "to notice the door"),
        idea("What If You Counted Every Cloud For Years", "to notice the cloud", **{"from": 1, "hit": "modeltyped99"}),
        idea("What If You Fed Every Pigeon For Years", "to notice the pigeon", **{"from": "3"}),
    ]}
    ask = asker(replies)
    stand, out = CI.make(WISHES, ask)
    assert len(stand) == 5, out
    by_title = {i["title"]: i for i in stand}
    assert by_title["What If You Hummed To Every Kettle For Years"]["hit"] == HIT_B      # wish 2, by code
    assert by_title["What If You Counted Every Cloud For Years"]["hit"] == HIT_A        # wish 1; a model's own typed id is never taken
    for t in ("What If You Waved At Every Bus For Years", "What If You Thanked Every Door For Years", "What If You Fed Every Pigeon For Years"):
        assert "hit" not in by_title[t], by_title[t]                                     # out of the list, none, and a wish with no hit: no hit, never a stop
    c = ask.calls[0]
    assert "1. to never be late" in c["prompt"] and "2. to be chosen first" in c["prompt"] and "3. to be heard by everyone" in c["prompt"], c["prompt"]
    assert '"from"' in c["system"] and "exactly 12 ideas" in c["system"], c["system"]    # the one field; the count asked for does not move
    shown = c["prompt"] + c["system"]
    assert HIT_A not in shown and HIT_B not in shown and "777000" not in shown and "555000" not in shown, shown   # views and ids are never shown


def test_make_with_plain_wish_strings_carries_no_hit_and_stands_as_before():
    ask = asker({"ideas": [idea("What If You Hummed To Every Kettle For Years", "to notice the kettle", **{"from": 1})]})
    stand, out = CI.make(["to a", "to b"], ask)
    assert len(stand) == 1 and "hit" not in stand[0], out
    assert "1. to a" in ask.calls[0]["prompt"] and "2. to b" in ask.calls[0]["prompt"]


def _world_idea(title, wish, world, form, **kw):
    d = {"title": title, "wish": wish, "engine": "grows", "palette": "warm", "opening": "thing", "ending": "gift",
         "world": world, "form": form, "stakes": "your home and ten years", "power": form == "power"}
    if form in ("power", "limit", "only_you"):
        d.update(rule="it holds only while the bell rings", catch="one bell a day is lost for ever")
    else:
        d.update(force="the storm and the rival crew that should win", price="the last boat home")
    d.update(kw)
    return d


def test_under_worlds_the_from_field_is_asked_and_the_worlds_rule_stays_above():
    from whatifs import core as C
    C.set_setting("WORLDS_ON", "TRUE")
    batch = [_world_idea("What If You Were Stranded Alone In The Desert", "to live through the desert", "survival", "survive", **{"from": 1}),
             _world_idea("What If You Escaped The Prison Nobody Ever Left", "to outwit the guards", "escape", "plan", **{"from": 2}),
             _world_idea("What If You Held A Throne Nobody Should Want", "to hold a country together", "throne", "rule"),
             _world_idea("What If Your School Exam Answered Itself", "to walk in unafraid", "school", "power"),
             _world_idea("What If You Trained Ten Years In Secret", "to become unbeaten", "fight", "rise"),
             _world_idea("What If You Loved Someone From The Other Side", "to be wanted by her", "love", "limit")]
    ask = asker({"ideas": batch})
    stand, out = CI.make(WISHES, ask)
    assert len(stand) == 6, out
    by_title = {i["title"]: i for i in stand}
    assert by_title[batch[0]["title"]]["hit"] == HIT_A and by_title[batch[1]["title"]]["hit"] == HIT_B
    assert '"from"' in ask.calls[0]["system"] and "at least five worlds" in ask.calls[0]["system"] and "at least three forms" in ask.calls[0]["system"]
    assert "1. to never be late" in ask.calls[0]["prompt"]
    one_world = [_world_idea(f"What If You Were Stranded Alone In {p}", f"to live through the {p.lower()} alone", "survival", f, **{"from": 1})
                 for p, f in (("Desert", "survive"), ("Forest", "rise"), ("Snow", "known"), ("Island", "free"), ("Canyon", "plan"), ("Tundra", "survive"))]
    stand2, out2 = CI.make(WISHES, asker({"ideas": one_world}))
    assert len(stand2) >= 5 and not any("five worlds" in w for _t, w in out2), out2   # K34d: the worlds rule asks once more and throws nothing away


# ------------------------------------------------------------------ 3: proven first among equals, never a stop
def _judged(n, best, hit=None):
    d = idea(f"What If You Odd Thing {n} For Years", f"to notice thing {n}")
    d["pitch"] = "Its rule: every wave is answered."
    if hit:
        d["hit"] = hit
    return d


def test_the_judge_puts_a_proven_idea_first_only_among_equals_and_keeps_the_rest():
    got = [_judged(1, 7), _judged(2, 7, HIT_A), _judged(3, 9), _judged(4, 7, HIT_B), _judged(5, 10)]
    yes = {"friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "rule": "yes", "catch": "yes"}
    ask = asker({"ideas": [dict(yes, n=1, best=7), dict(yes, n=2, best=7), dict(yes, n=3, best=9), dict(yes, n=4, best=7),
                             dict(yes, n=5, best=10, friend="no")]})
    order = [i["title"] for i in CI.judge(got, ask)]
    assert order == [got[2]["title"], got[1]["title"], got[3]["title"], got[0]["title"], got[4]["title"]], order      # K46b: an idea with one no is kept, behind every other
    # best still rules: the unproven 9 stands before every proven 7; the unproven 7 is kept, last among equals, not thrown away


def test_with_no_hit_anywhere_the_judge_reads_as_before():
    got = [_judged(1, 7), _judged(2, 7), _judged(3, 7)]
    yes = {"friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "rule": "yes", "catch": "yes"}
    ask = asker({"ideas": [dict(yes, n=n, best=7) for n in (1, 2, 3)]})
    assert [i["title"] for i in CI.judge(got, ask)] == [i["title"] for i in got]


# ------------------------------------------------------------------ 4: the film's record carries the hit on
def test_the_paper_and_the_short_record_carry_the_ideas_hit():
    from whatifs import comicfilm as CF
    d = idea("What If You Hummed To Every Kettle", "to notice the kettle", hit=HIT_A)
    paper = CF._paper([({"id": "CIproven1"}, d)], NOW)
    assert paper["plan"].get("hit") == HIT_A, paper["plan"]
    rec = {"engine": "grows", "palette": "warm", "opening": "thing", "ending": "gift"}
    got = CF.short_rec(paper, rec, {"lines": [], "paper": {}})
    assert got["hit"] == HIT_A, got
    plain = CF.short_rec({"title": "T"}, rec, {"lines": [], "paper": {}})
    assert "hit" not in plain, plain


# ------------------------------------------------------------------ the round whole: long hits -> wish rows -> proven ideas kept
def test_a_round_files_the_proof_and_keeps_proven_ideas(monkeypatch, setting):
    from whatifs import comicwrite as CWR, demand as DM, governor as GOV
    setting("COMIC_ON", "TRUE")
    monkeypatch.setattr(GOV, "extras_allowed", lambda inr, kind="extra", ref=None: (True, "room"))
    monkeypatch.setattr(DM, "_views_for", lambda q: [])
    taken = {"n": 0}

    def ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        if step == "wish":
            taken["n"] += 1
            return {"wish": "to never be late"} if taken["n"] == 1 else {"wish": "to be chosen first"}
        if step == "ideas":
            pairs = [("Hummed To", "Kettle"), ("Waved At", "Bus"), ("Thanked", "Door"), ("Counted", "Cloud"),
                     ("Fed", "Pigeon"), ("Folded", "Napkin"), ("Polished", "Spoon"), ("Whistled At", "Lantern")]
            return {"ideas": [idea(f"What If You {v} Every {o} For Years", f"to notice every {o.lower()}",
                                   **({"from": 1} if k == 0 else {"from": 2} if k == 1 else {"from": 99} if k == 2 else {}))
                              for k, (v, o) in enumerate(pairs)]}
        return {"ideas": [{"n": n, "friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes",
                           "rule": "yes", "catch": "yes", "best": 5} for n in range(1, 9)]}

    monkeypatch.setattr(CWR, "_door", ask)
    longs = [{"video_id": "filmAAA111", "title": "I Made Up A Film About Clocks", "length_s": 600,
              "published": core.iso(NOW - dt.timedelta(days=5)), "views": 900000},
             {"video_id": "filmBBB222", "title": "Another Made Up Film About Doors", "length_s": 600,
              "published": core.iso(NOW - dt.timedelta(days=9)), "views": 700000}]
    out = CI.weekly(longs, NOW)
    assert out and out["wishes"] == 2 and out["ideas"] >= 1, out
    rows = {d["wish"]: d for d in wish_rows()}
    assert rows["to never be late"] == {"wish": "to never be late", "hit": "filmAAA111", "views": 900000, "at": "2026-12-20"}, rows
    assert rows["to be chosen first"]["hit"] == "filmBBB222" and rows["to be chosen first"]["views"] == 700000, rows
    stories = repr(core.store().rows("Stories"))
    assert "I Made Up A Film About Clocks" not in stories and "Another Made Up Film About Doors" not in stories
    kept = idea_rows()
    by_title = {d["title"]: d for d in kept}
    assert by_title["What If You Hummed To Every Kettle For Years"].get("hit") == "filmAAA111", kept
    assert by_title["What If You Waved At Every Bus For Years"].get("hit") == "filmBBB222", kept
    assert "hit" not in by_title["What If You Thanked Every Door For Years"], kept   # from out of the list: kept, without a hit
