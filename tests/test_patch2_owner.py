"""PATCH2 lane O (the owner's face, NOTES/PATCH2/TYPED_O.md). O1/O2: an idea card's tap builds ONE text, the very words the card shows - on the
BUILD road and on the ACT road the page really sends (and WhatsApp shares). O3: one unread record never throws away the other. O4: a kept tap is
deleted, and an unread message's alarm counted as told, only when the alarm is known to have reached him. O6: the older docket's idea card and
episode.py's adoption / no-row alarm (PREDICT_BREAKS F4, F5). O7: cli.main names no `pilot`. Fake mode only; no keys, no network."""
import json, os, types
from whatifs import core, dash as DS, notify as NT, wa as WA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINE = ("Show the case clock in the corner of every cold open and make its first second louder. " * 7)[:500]      # 500 characters of his line
TAPS = [("Build it", "BUILD"), ("Not now", "PARK")]


def _desk_idea(n):
    """An idea row as the desk writes it (whatifs/org/desk.py 517): 300 characters of his line in its text, 500 in its key."""
    return NT.send("idea", f"Build this? {LINE[:300]}", TAPS, tier="week", dedupe_key=f"idea|desk{n}|" + json.dumps({"spec": LINE, "kind": "feature"}))

def _tap(aid):
    """DASH1 B1: the plain line a card offered with its taps carries AFTER the words the tap builds (what each tap does, costs, and what no tap means)."""
    return " " + NT.tap_words(next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid))

def _build_calls(monkeypatch):
    """Every build a tap starts, as (kind, words) - whatever road starts it (route's own, or the row's handler: both import builds.request_build)."""
    import whatifs.builds as BD
    calls = []; monkeypatch.setattr(BD, "request_build", lambda spec, kind="tweak": calls.append((kind, spec)) or True); return calls


# ------------------------------------------------------------------ O2: the page's idea card (ACT road) shows the words its tap builds
def test_an_idea_card_on_the_page_shows_the_words_its_tap_builds(monkeypatch, setting):
    """The page draws an idea row under "Open from your inputs" (snapshot groups.inputs) and its "Build it" sends ACT|<id>|0 - the road WhatsApp's
    own card shares (wa.py 440): notify.answer -> wa._idea_answer builds the words kept in the row's key. Before, the card showed 300 characters of
    the row's text while the tap built 500 of the key. Now the card shows the very words the tap builds, whole, and the tap is ONE build of them."""
    setting("TWO_SCREENS_ON", "TRUE")
    aid = _desk_idea(7)
    card = next(c for c in DS._groups(True)["inputs"] if c["id"] == aid)
    assert card["text"] == f"Build this? {LINE}{_tap(aid)}" and card["verbs"] == {"Build it": f"ACT|{aid}|0", "Not now": f"ACT|{aid}|1"}, card      # DASH1 B1: the words, whole, then the tap line
    calls = _build_calls(monkeypatch)
    assert DS.route(card["verbs"]["Build it"]) == (True, "build started")
    assert calls == [("feature", LINE)] and card["text"] == f"Build this? {calls[0][1]}{_tap(aid)}", calls
    assert all(c["id"] != aid for c in DS._groups(True)["inputs"])                                          # answered: the card is gone


# ------------------------------------------------------------------ O6 (F4, dash.py 82) with O2: the older docket road
def test_the_older_docket_shows_the_words_its_idea_tap_builds(monkeypatch, setting):
    """With TWO_SCREENS_ON FALSE the docket is the older road. Before, an idea card there showed 400 characters of the row's text whatever line 82
    cut (line 83), and its tap (ACT) built the words kept in the key. Now (a) a row whose key keeps a spec shows exactly those words, whole; (b) a
    row whose key keeps none builds its own text, and the card shows all of it - line 82's 1,500 cut, never cut again at 400. Each tap is ONE build
    of exactly what its card shows."""
    setting("TWO_SCREENS_ON", "FALSE")
    keyed = _desk_idea(8)
    own = NT.send("idea", "Make every Short end on the case number. " * 30, TAPS, tier="week", dedupe_key="planted-own-text")      # 1,230 characters
    cards = {c["id"]: c for c in DS._docket()}
    calls = _build_calls(monkeypatch)
    for aid in (keyed, own):
        card = cards[aid]; calls.clear()
        assert card["verbs"]["Build it"] == f"ACT|{aid}|0" and card["title"] == card["why"][:90], card
        assert DS.route(card["verbs"]["Build it"]) == (True, "build started") and len(calls) == 1, calls
        words = card["why"][:len(card["why"]) - len(_tap(aid))]; assert card["why"].endswith(_tap(aid))      # DASH1 B1: the words, whole, then the tap line
        assert words in (calls[0][1], f"Build this? {calls[0][1]}"), (len(words), len(calls[0][1]))
    assert cards[keyed]["why"] == f"Build this? {LINE}{_tap(keyed)}" and len(cards[keyed]["why"]) == 512 + len(_tap(keyed))
    assert cards[own]["why"] == calls[0][1] + _tap(own) and len(cards[own]["why"]) == 1230 + len(_tap(own))


# ------------------------------------------------------------------ O3: one unread record keeps the other; the unknown one is neither done nor told
def test_one_unread_record_keeps_the_other_and_never_acts_twice(monkeypatch, setting):
    """Dash_Acks cannot be read, WA_Chat can. A WhatsApp message older than a day that its own run handled (its id in WA_Chat) is never told as
    NOT done - it goes to its handler, which knows it. A dashboard tap older than a day whose record cannot be read is neither done (too late) nor
    told NOT done (he would give it again: twice) - its key stays for the next run. Before, both sets were thrown away and both were told NOT done."""
    from tests.test_v12_owner_face import _inbox
    kept, KV = _inbox(monkeypatch); setting("TWO_SCREENS_ON", "TRUE")
    now = core.now_utc(); now_ms = now.timestamp() * 1000
    wa_done = {"messages": [{"id": "wamid.DONE", "ts": str(int(now.timestamp()) - 30 * 3600), "type": "text", "text": "hi"}], "statuses": []}
    tap = {"id": "M-UNKNOWN", "verb": "PAUSE", "ts": int(now_ms - 30 * 3.6e6), "src": "dash"}
    core.store().append("WA_Chat", [{"ts": core.iso(), "msg_id": "wamid.DONE", "who": "owner", "text": "hi"}])      # handled by its own run
    v_wa, v_tap = kept(wa_done), kept(tap)
    kv = KV({"inbox:wa:wamid.DONE": v_wa, "inbox:unknown": v_tap})
    seen, wa_seen = [], []
    monkeypatch.setattr(DS, "handle_action", lambda val: seen.append(val) or True)
    monkeypatch.setattr(WA, "handle_inbound", lambda val: wa_seen.append(val) or 1)
    st = core.store(); real_rows = st.rows
    def rows(tab):
        if tab == "Dash_Acks": raise RuntimeError("planted: Dash_Acks could not be read")
        return real_rows(tab)
    monkeypatch.setattr(st, "rows", rows)
    assert DS.drain(kv, now=now) == 1 and set(kv.d) == {"inbox:unknown"}, kv.d
    monkeypatch.setattr(st, "rows", real_rows)
    assert wa_seen == [v_wa] and seen == [], (len(wa_seen), len(seen))
    assert [r["dedupe_key"] for r in core.store().rows("Owner_Actions") if r["kind"] == "input_unread"] == []      # nobody was told NOT done


# ------------------------------------------------------------------ O4: deleted / counted only when the alarm is known to have reached him
def _refused_rows(monkeypatch):
    """The Sheet refuses every Owner_Actions row (notify._alarm logs it and goes on); the other tabs are written. Returns the real `append`."""
    st = core.store(); real_append = st.append
    def append(tab, rows):
        if tab == "Owner_Actions": raise RuntimeError("planted: the Sheet refused the alarm's row")
        return real_append(tab, rows)
    monkeypatch.setattr(st, "append", append); return real_append

def test_an_old_tap_is_deleted_only_when_its_alarm_reached_him(monkeypatch, setting):
    """With TWO_SCREENS_ON the alarm for a kept tap too old to act on goes through notify._alarm, which never raises - a row the Sheet refused and a
    push WhatsApp did not take are only logged. Before, the key was deleted all the same. Now: no row and no push -> the key stays; the push went
    (a WA_Outbox row with its id) -> deleted; the row reads back -> deleted. The tap itself is never done."""
    from tests.test_v12_owner_face import _inbox
    kept, KV = _inbox(monkeypatch); setting("TWO_SCREENS_ON", "TRUE")
    now = core.now_utc(); now_ms = now.timestamp() * 1000
    seen = []; monkeypatch.setattr(DS, "handle_action", lambda val: seen.append(val) or True)
    kv = KV({"inbox:old3": kept({"id": "M-OLD3", "verb": "PAUSE", "ts": int(now_ms - 30 * 3.6e6), "src": "dash"})})
    real_append, real_push = _refused_rows(monkeypatch), WA.push
    monkeypatch.setattr(WA, "push", lambda *a, **k: "")                                                     # WhatsApp did not take it
    assert DS.drain(kv, now=now) == 0 and set(kv.d) == {"inbox:old3"}, kv.d                                 # nothing reached him: kept
    monkeypatch.setattr(WA, "push", real_push)                                                              # the push goes (the stand-in wire); the row still does not
    assert DS.drain(kv, now=now) == 0 and kv.d == {}, kv.d
    assert any(r["kind"] == "alarm" and r["wamid"] for r in core.store().rows("WA_Outbox"))
    monkeypatch.setattr(core.store(), "append", real_append)
    kv = KV({"inbox:old4": kept({"id": "M-OLD4", "verb": "PAUSE", "ts": int(now_ms - 30 * 3.6e6), "src": "dash"})})
    assert DS.drain(kv, now=now) == 0 and kv.d == {}, kv.d                                                  # the row reads back: told, deleted
    assert "input_unread|old|inbox:old4" in [r["dedupe_key"] for r in core.store().rows("Owner_Actions")]
    assert seen == [] and core.S("PAUSED", bool) is False

def test_the_unread_message_alarm_is_owed_until_it_reached_him(monkeypatch, setting):
    """The drain's other alarm (U1b finding 2: the count reaches DRAIN_TRIES only when the alarm was SENT). With TWO_SCREENS_ON notify._alarm never
    raises, so a third failed run whose alarm row the Sheet refused and whose push WhatsApp did not take stored the count as told - and the alarm
    was never sent again. Now the count stays owed; the next run tells him once and only then counts it."""
    from tests.test_v12_u1fix_237 import _a_bad_key, _alarms, _cell
    kv = _a_bad_key(monkeypatch, setting)
    assert DS.drain(kv) == 0 and DS.drain(kv) == 0 and _alarms() == []
    real_append, real_push = _refused_rows(monkeypatch), WA.push
    monkeypatch.setattr(WA, "push", lambda *a, **k: "")
    assert DS.drain(kv) == 1 and set(kv.d) == {"inbox:x-bad"} and _alarms() == []                          # run 3: passed, the later one handled, the alarm reached nobody
    assert _cell() == {"inbox:x-bad": DS.DRAIN_TRIES - 1}, _cell()                                          # owed
    monkeypatch.setattr(core.store(), "append", real_append); monkeypatch.setattr(WA, "push", real_push)
    assert DS.drain(kv) == 0 and len(_alarms()) == 1 and _cell() == {"inbox:x-bad": DS.DRAIN_TRIES}, _cell()      # run 4: told once, now counted


# ------------------------------------------------------------------ O6 (F5): episode.py's adoption and its no-row alarm, run as written
def _lines_of_episode(pick):
    """Statements of whatifs/episode.py chosen by `pick(tree)`, compiled from the file as it stands: the test runs those very lines with stand-ins,
    never a copy of them (they sit inside `_finish`, a whole production away)."""
    import ast
    path = os.path.join(ROOT, "whatifs", "episode.py")
    with open(path, encoding="utf-8") as f: tree = ast.parse(f.read())
    body = pick(tree)
    assert body, "the lines this test runs are no longer in whatifs/episode.py"
    return compile(ast.Module(body=body, type_ignores=[]), path, "exec")

def _after_orphan(tree):
    """The statement right after `vid = PUB.orphan(...)`: the adoption of an upload no row holds (PATCH1 B4)."""
    import ast
    for n in ast.walk(tree):
        stmts = getattr(n, "body", None)
        if not isinstance(stmts, list): continue
        for i, s in enumerate(stmts[:-1]):
            if isinstance(s, ast.Assign) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Attribute) and s.value.func.attr == "orphan":
                return [stmts[i + 1]]
    return []

def _no_row_handler(tree):
    """The `except` that holds `if not _row:` (PATCH1 B4 / E4) without its closing bare `raise`: the set-private, then the one alarm."""
    import ast
    for n in ast.walk(tree):
        if isinstance(n, ast.ExceptHandler) and any(isinstance(s, ast.If) and isinstance(s.test, ast.UnaryOp) and isinstance(s.test.op, ast.Not)
                                                    and isinstance(s.test.operand, ast.Name) and s.test.operand.id == "_row" for s in n.body):
            return [s for s in n.body if not isinstance(s, ast.Raise)]
    return []

NO_ROW = "Case 7 was uploaded as VNOROW but its row could not be written. "

def test_an_adopted_upload_is_set_private_and_the_no_row_alarm_says_what_is_true(setting):
    """PREDICT_BREAKS F5: (a) an upload the ledger names and no row holds is adopted on the review road and set private - YouTube's refusal and a
    raise are each logged, the review gate asks again; (b) an upload whose row could not be written: ONE pipeline_stop alarm that says whether
    YouTube took the change to private and whether the upload ledger is on. The one whole-production test (tests/test_patch1_publish.py) sees
    only an accepting YouTube with the ledger on."""
    adopt = _lines_of_episode(_after_orphan)
    for answer, said in ((True, []), (False, ["EPO6: YouTube did not accept private for the adopted VADOPT - the review gate asks again"]),
                         (RuntimeError("planted: YouTube did not answer"), ["EPO6: the adopted VADOPT could not be set private: planted: YouTube did not answer"])):
        asked, logs = [], []
        def privacy(vid, how, answer=answer):
            asked.append((vid, how))
            if isinstance(answer, Exception): raise answer
            return answer
        ns = {"vid": "VADOPT", "ep": "EPO6", "rev": False, "PUB": types.SimpleNamespace(yt_set_privacy=privacy), "log": lambda msg, *a, **k: logs.append(msg), "scrub": str}
        exec(adopt, ns)
        assert asked == [("VADOPT", "private")] and ns["rev"] is True and [m for m in logs if "private" in m] == said, (answer, asked, logs)
    handler = _lines_of_episode(_no_row_handler)
    for accepted, ledger, words in ((False, "FALSE", "YouTube did NOT accept the change to private - it can go public on its slot: set it to Private in YouTube Studio. "
                                                     "The upload ledger is off (ANTI_MYTH_ON is FALSE): a retry of this slot can upload it a second time."),
                                    (True, "TRUE", "It is private on YouTube now. It will not be uploaded again: the upload ledger knows it.")):
        setting("ANTI_MYTH_ON", ledger); sent, asked = [], []
        ns = {"_row": False, "title": "Case 7", "ep": "EPO6", "vid": "VNOROW", "S": core.S, "scrub": str, "log": lambda msg, *a, **k: None,
              "PUB": types.SimpleNamespace(yt_set_privacy=lambda v, how, ok=accepted: asked.append((v, how)) or ok),
              "NT": types.SimpleNamespace(send=lambda kind, text, **k: sent.append((kind, text, k)) or "A1")}
        exec(handler, ns)
        assert asked == [("VNOROW", "private")] and sent == [("pipeline_stop", NO_ROW + words, {"tier": "now", "urgent": True, "episode": "EPO6",
                                                                                                 "dedupe_key": "norow|EPO6"})], sent
    ns["_row"] = True; sent.clear(); exec(handler, ns)
    assert sent == []                                                                                       # the row WAS written: no alarm here


# ------------------------------------------------------------------ O7: cli.main names no `pilot`
def test_the_cli_names_no_pilot_command():
    """PREDICT_TESTS_3 N4: cli.main has no `pilot` branch since its dead step was dropped, so no comparison of `cmd` may name it - the guide check
    (tools/guide_check.py, read with ast) then refuses a guide that says `cli pilot`. `preprod` and `special` are still commands."""
    from tools import guide_check as GC
    cmds = GC._cli_commands(ROOT)
    assert "pilot" not in cmds and {"preprod", "special"} <= cmds, sorted(cmds)
