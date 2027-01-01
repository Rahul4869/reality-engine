"""JOB K88: three things decided long ago that the code did only in name. Offline, WI_FAKE=1, no real key, made-up names and answers.
1. every long film's first comment invites the viewer's own what-if (whatifs/ladder.py); 2. every key is tried live and free before a film (whatifs/preflight.py, whatifs/comicfilm.py);
3. a failed Own movement run is heard (.github/workflows/repair.yml, tools/repair.py)."""
import datetime as dt
import json
import os
import re

import pytest

from whatifs import preflight as PRE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows")


# ------------------------------------------------------------------ 3. every workflow is heard by the Repair Bot or stands in NOT_HEARD with its reason
def _name(path):
    """A workflow's name, read without PyYAML: tests/test_k45_stage_repair.py reads it with yaml, and a machine without that package never collects that file, so its guard never runs there."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if m := re.match(r"name:\s*(.+?)\s*$", line): return m[1].strip("'\"")
    return ""


def _heard():
    with open(os.path.join(WF, "repair.yml"), encoding="utf-8") as f: text = f.read()
    m = re.search(r"^\s*workflows:\s*\[([^\]]*)\]", text, re.M)
    return {x.strip().strip("'\"") for x in m[1].split(",") if x.strip()}


def test_every_workflow_file_is_heard_or_left_out_with_its_reason_read_without_yaml():
    import tools.repair as RP
    names = {_name(os.path.join(WF, f)) for f in os.listdir(WF) if f.endswith((".yml", ".yaml"))}
    assert "" not in names
    heard = _heard()
    assert not heard & set(RP.NOT_HEARD), sorted(heard & set(RP.NOT_HEARD))      # never both
    assert names - heard - set(RP.NOT_HEARD) == set(), sorted(names - heard - set(RP.NOT_HEARD))
    assert heard <= names and set(RP.NOT_HEARD) <= names, (sorted(heard - names), sorted(set(RP.NOT_HEARD) - names))


def test_a_failed_own_movement_run_is_heard():
    assert _name(os.path.join(WF, "ownmove.yml")) == "Own movement" and "Own movement" in _heard()


# ------------------------------------------------------------------ 1. every long film's first comment invites the viewer's own what-if, under its own question; the words under it say it no more
NOW = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc)
DARE = {"claim": "Nobody can whistle at this kettle", "ask": "Who would you send to try?"}


def _iso(t):
    from whatifs import core
    return core.iso(t)


def _long(fid, ago=10, hidden="Did you spot the spoon?", dare=DARE, fmt=""):
    from whatifs import comicidea as CI, core, setplan as SPL
    at = _iso(NOW - dt.timedelta(hours=ago))
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "status": "POSTED", "yt_id": "yt" + fid, "title": "What if " + fid, "ts": at, "posted": at, **({"format": fmt} if fmt else {})}])
    SPL._row(CI.REC, fid, NOW - dt.timedelta(hours=ago), title=fid, json=json.dumps({"id": fid, **({"dare": dare} if dare else {}), **({"hidden": hidden} if hidden else {})}))


@pytest.fixture
def posted(monkeypatch, setting):
    from whatifs import publish as PUB
    got = []; monkeypatch.setattr(PUB, "yt_comment", lambda v, t: got.append((v, t)) or f"c{len(got)}")
    for k, v in (("PAUSED", "FALSE"), ("SHORT_OWN_COMMENT_ON", "TRUE"), ("COMMENT_TURNS_ON", "TRUE"), ("WISH_LINE_ON", "TRUE"), ("NEXT_FILM_ON", "FALSE"), ("NAMES_IN_FILM_ON", "FALSE")): setting(k, v)
    return got


def test_the_six_invitations_are_short_plain_true_and_lead_to_a_wish_that_is_kept():
    from whatifs import comicidea as CI, ladder as LAD
    assert len(LAD.INVITES) == 6 and len(set(LAD.INVITES)) == 6
    for w in LAD.INVITES:
        low = w.lower()
        assert len(w) <= 110 and "\n" not in w and '"what if' in low and "can become a film" in low and " read" in low, w
        assert not re.search(r"\b(will|like|likes|tag|tags|yes|please|subscribe|comment)\b", low), w
    assert CI.wish_from_comment("What if my cat could vote for one day?")      # the reply each one asks for is a wish the road keeps


def test_every_long_film_gets_its_own_question_first_and_one_invitation_under_it_in_turn(posted):
    from whatifs import ladder as LAD
    for i, ago in enumerate((14, 12, 10, 8, 6, 4, 2)):
        _long(f"F{i}", ago); assert LAD.own_comment(NOW) == 1
    texts = [t for _v, t in posted]
    assert len(texts) == 7
    for t in texts:
        lines = t.split("\n")
        assert len(lines) == 2 and lines[1] in LAD.INVITES and LAD.WISH_ASK not in t, t      # the question, then the one invitation: never the old what-if instead of the question
        assert DARE["ask"] in lines[0] or "spoon" in lines[0], t
    seen = [LAD.INVITES.index(t.split("\n")[1]) for t in texts]
    assert seen == [0, 1, 2, 3, 4, 5, 0], seen      # six wordings in turn


def test_a_film_with_a_two_sided_deal_keeps_its_deal_first_and_gets_the_invitation_under_it(posted, monkeypatch):
    from whatifs import ladder as LAD
    monkeypatch.setattr(LAD, "_deal", lambda d: "You may fly for one day, but the kettle forgets your name. Would you take it?")
    _long("D1"); assert LAD.own_comment(NOW) == 1
    first, second = posted[0][1].split("\n")
    assert first == "You may fly for one day, but the kettle forgets your name. Would you take it?" and second in LAD.INVITES


def test_the_comment_and_its_card_say_the_same_invitation_settled_once(posted):
    from whatifs import ladder as LAD
    _long("F0"); r = {"id": "F0", "title": "What if F0", "kind": "setfilm"}
    card = LAD._long_question(r, nxt={}, turn=LAD.turn_of_film("F0")); again = LAD._long_question(r, nxt={}, turn=LAD.turn_of_film("F0"))
    LAD.own_comment(NOW)
    assert card == again and card.split("\n")[1] == posted[0][1].split("\n")[1]


def test_the_words_under_the_film_lose_the_invitation_the_comment_now_has(posted):
    from whatifs import ladder as LAD
    _long("F0")
    desc = "A kettle learns to fly.\n\n" + LAD.WISH_ASK + "\n\n#kettle #whatif"
    out = LAD.with_wish_ask("F0", desc)
    assert LAD.WISH_ASK not in out and not any(w in out for w in LAD.INVITES) and out == "A kettle learns to fly.\n\n#kettle #whatif"
    assert LAD.with_wish_ask("F0", "A kettle learns to fly.") == "A kettle learns to fly."      # nothing is added where the comment has it


def test_where_no_comment_invites_the_words_under_the_film_keep_it(posted, setting):
    from whatifs import ladder as LAD
    _long("J1", fmt="joined")      # a film joined of others gets no comment of its own (own_comment): its words keep the invitation
    assert LAD.WISH_ASK in LAD.with_wish_ask("J1", "Three kettles in one film.")
    setting("WISH_LINE_ON", "FALSE"); setting("COMMENT_TURNS_ON", "FALSE"); _long("F5")      # switched off: as before, the words under the film carry it
    assert LAD.invite_line("F5") == "" and LAD.WISH_ASK in LAD.with_wish_ask("F5", "A kettle learns to fly.")


def test_the_shorts_comments_stay_as_they_are(posted, monkeypatch):
    """A guard of what must not change: green on the base by its nature."""
    from whatifs import ladder as LAD
    monkeypatch.setattr(LAD, "own_text", lambda r, *a: "If your kettle could fly, what would you do first?")
    monkeypatch.setattr(LAD, "rows", lambda: [{"id": "SH1", "yt_id": "ytSH1", "posted": _iso(NOW - dt.timedelta(hours=2)), "title": "Kettle"}])
    monkeypatch.setattr(LAD, "_long_link", lambda r, st, now: ("", ""))
    monkeypatch.setattr(LAD, "_named", lambda r, link, word, now: ())
    assert LAD.own_comment(NOW) == 1
    assert posted == [("ytSH1", "If your kettle could fly, what would you do first?")]


# ------------------------------------------------------------------ 2. before a film begins every key is tried live and free, side by side; what follows a refusal, weather, and the switches
import threading

MADE_UP = {"ANTHROPIC_" + "KEY": "sk-" + "ant-madeup-0001", "GEMINI_" + "KEY": "AIza" + "-madeup-0002", "FAL_KEY": "fal-madeup-0003", "META_PAGE_KEY": "EAA-madeup-0004"}


class _R:
    def __init__(self, code, text=""): self.status_code, self.text = code, text


@pytest.fixture
def keys(monkeypatch, setting):
    for k, v in MADE_UP.items(): monkeypatch.setenv(k, v)
    for k, v in (("KEYS_LIVE_ON", "TRUE"), ("KEYS_LIVE_STATE", ""), ("STORY_STANDIN", ""), ("OWNERS_CUT_JUDGE", "gemini"), ("META_ON", "TRUE"),
                 ("MOVERS", "own"), ("PAINT_SHEET_KIND", "pic_google_wide2k"), ("VOICE_ENGINE_PICK", "eleven")): setting(k, v)
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "yt_account", lambda unknown="": "")


def _answers(**codes):
    """A stand-in for requests.get: each service answers the code given (an Exception = no answer); every call is kept with its timeout."""
    calls = []
    def get(url, headers=None, params=None, timeout=None):
        calls.append((url, timeout))
        svc = "claude" if "anthropic" in url else "gemini" if "generativelanguage" in url else "fal" if "fal.ai" in url else "meta" if "facebook" in url else "?"
        c = codes.get(svc, 200)
        if isinstance(c, Exception): raise c
        return c if isinstance(c, _R) else _R(c)
    return get, calls


def _told(svc):
    from whatifs import notify as NT
    return [r for r in NT.open_rows() if r.get("dedupe_key") == f"key_refused|{svc}"]      # open: closed ones are ANSWERED (notify.close_key)


def test_each_key_is_tried_by_one_free_read_side_by_side_at_most_ten_seconds(keys, monkeypatch):
    import requests
    from whatifs import preflight as PRE, publish as PUB
    together = threading.Barrier(5, timeout=5)      # the five reads are in flight at once, or this one breaks: one after another would never meet
    def get(url, headers=None, params=None, timeout=None):
        together.wait(); calls.append((url, timeout)); return _R(200)
    calls = []; monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(PUB, "yt_account", lambda unknown="": together.wait() and "" or "")
    got = PRE.live_keys(NOW)
    assert {k: v["state"] for k, v in got.items()} == {"claude": "ok", "gemini": "ok", "fal": "ok", "youtube": "ok", "meta": "ok"}, got
    assert sorted(u.split("?")[0] for u, _t in calls) == sorted(["https://api.anthropic.com/v1/models", "https://generativelanguage.googleapis.com/v1beta/models",
                                                                "https://api.fal.ai/v1/account/billing", PUB.gv() + "me"])
    assert all(t == 10.0 for _u, t in calls)


def test_a_refused_key_the_film_needs_stops_the_film_and_is_told_once_by_name_never_the_key(keys):
    from whatifs import preflight as PRE
    get, _c = _answers(fal=401); rows = []
    PRE.key_rows(lambda n, ok, d="", critical=True: rows.append((n, ok, d, critical)), NOW, get)
    bad = [r for r in rows if not r[1]]
    assert bad == [("key fal", False, "fal: refused (401)", True)], rows      # critical: PRE.check is not ok, comicfilm._unsound begins no film and spends nothing
    told = _told("fal"); assert len(told) == 1
    text = told[0]["text"]; assert "fal" in text and "https://fal.ai/dashboard/keys" in text and "FAL_KEY" in text
    assert not any(v in text or v[:8] in text for v in MADE_UP.values())      # never the key or a part of it
    PRE.live_keys(NOW + dt.timedelta(hours=7), get); assert len(_told("fal")) == 1      # asked again after 6 hours, still refused: not told again
    PRE.live_keys(NOW + dt.timedelta(hours=14), _answers()[0]); assert _told("fal") == []      # it works again: the message closes
    PRE.live_keys(NOW + dt.timedelta(hours=21), get); assert len(_told("fal")) == 1      # refused once more: told once more


def test_claude_is_no_film_key_while_a_stand_in_may_write(keys, setting):
    from whatifs import preflight as PRE
    setting("STORY_STANDIN", "gem_pro"); rows = []
    PRE.key_rows(lambda n, ok, d="", critical=True: rows.append((n, ok, d, critical)), NOW, _answers(claude=401)[0])
    assert [r for r in rows if not r[1]] == [("key claude", False, "Claude (Anthropic): refused (401)", False)]


def test_a_refused_posting_key_lets_the_film_go_on_with_one_message(keys):
    from whatifs import preflight as PRE
    rows = []; get, _c = _answers(meta=_R(400, '{"error": {"message": "Error validating access token", "type": "OAuthException", "code": 190}}'))
    PRE.key_rows(lambda n, ok, d="", critical=True: rows.append((n, ok, d, critical)), NOW, get)
    assert [r for r in rows if not r[1]] == [("key meta", False, "Meta (Instagram and Facebook): refused (400 code 190)", False)]      # no critical row: the film goes on
    told = _told("meta"); assert len(told) == 1 and "films go on" in told[0]["text"] and "business.facebook.com" in told[0]["text"]


def test_no_answer_a_5xx_or_a_429_is_weather_one_log_line_and_the_film_goes_on(keys, monkeypatch):
    from whatifs import preflight as PRE
    lines = []; monkeypatch.setattr(PRE, "log", lambda m, *a, **k: lines.append(m))
    get, _c = _answers(claude=529, gemini=429, fal=TimeoutError("no answer"), meta=503); rows = []
    PRE.key_rows(lambda n, ok, d="", critical=True: rows.append((n, ok, d, critical)), NOW, get)
    assert all(ok for _n, ok, _d, _c2 in rows), rows
    assert sum("weather" in m for m in lines) == 4 and all(_told(s) == [] for s in PRE.KEYS)


def test_a_result_is_kept_six_hours_so_that_a_tick_does_not_ask_again(keys):
    from whatifs import preflight as PRE
    get, calls = _answers(); PRE.live_keys(NOW, get); n = len(calls); assert n == 4
    PRE.live_keys(NOW + dt.timedelta(hours=5, minutes=59), get); assert len(calls) == n
    PRE.live_keys(NOW + dt.timedelta(hours=6, minutes=1), get); assert len(calls) == 2 * n


@pytest.mark.parametrize("cell, value", [("MOVERS", ""), ("MOVERS", "own, the_neighbour"), ("PAINT_SHEET_KIND", "pic_nobody"), ("VOICE_ENGINE_PICK", "")])
def test_an_unknown_or_empty_switch_a_film_stands_on_is_told_by_name(keys, setting, cell, value):
    from whatifs import preflight as PRE
    setting(cell, value); rows = []
    PRE.key_rows(lambda n, ok, d="", critical=True: rows.append((n, ok, d, critical)), NOW, _answers()[0])
    bad = [r for r in rows if not r[1]]
    assert len(bad) == 1 and bad[0][0] == f"switch {cell}" and cell in bad[0][2] and bad[0][3], rows
    setting(cell, {"MOVERS": "modal, own, clip_longcat_wide_5s", "PAINT_SHEET_KIND": "pic_gpt_wide", "VOICE_ENGINE_PICK": "google"}[cell]); assert PRE.switch_fault(cell) == ""


def test_every_picture_kind_a_sheet_can_be_bought_with_and_every_mover_of_the_sellers_table_is_known(setting):
    """1 Jan 2027: a typed list of two painters would have stopped every new film on the day the cell names the page of six."""
    from whatifs import samplekinds as SK
    sheets = [k for k, v in SK.KINDS.items() if k.startswith("pic_") and v["max_refs"]]; clips = [k for k, v in SK.KINDS.items() if v["ext"] == "mp4" and v["start"]]
    assert "pic_gpt_wide_6" in sheets and len(clips) > 5
    for k in sheets: setting("PAINT_SHEET_KIND", k); assert PRE.switch_fault("PAINT_SHEET_KIND") == "", k
    for k in clips + ["own", "modal"]: setting("MOVERS", f"own,{k}"); assert PRE.switch_fault("MOVERS") == "", k
    for cell, bad in (("PAINT_SHEET_KIND", "voice_google"), ("PAINT_SHEET_KIND", "pic_plain"), ("MOVERS", "own, clip_of_nobody")): setting(cell, bad); assert bad.split(", ")[-1] in PRE.switch_fault(cell)
