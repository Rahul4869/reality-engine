"""v12 V4c step 16 - B-FEATURES: the watch that classifies (owner's item 154): a changed platform page is classed by the organisation, never handed to him to read;
the model reads only the new sentences, kept as hashes on their own tab; one call a week inside R&D's cap; a claim of more reach needs a dated official source or our own
result; every adoption is an experiment arm. Switch: FEATURE_WATCH_ON. No clock: NOW is a fixed past Tuesday and the model's answer is planted."""
import datetime as dt, json, re
import pytest
from whatifs import core, dash as DS, facts_watch as FW, models as M, publish as PUB
from whatifs.org import levers as LV

NOW = dt.datetime(2026, 11, 3, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Tuesday
U1 = "https://support.google.com/youtube/answer/1"                 # an official host (FEATURE_OFFICIAL_HOSTS)
U2 = "https://news.example/blog"                                    # not an official host
U3 = "https://about.instagram.com/blog"                             # an official host
OLD = "Alpha one is the first sentence here. Beta two is the second sentence here. Gamma three is the third sentence here."

@pytest.fixture(autouse=True)
def _on(monkeypatch):
    for k, v in (("FEATURE_WATCH_ON", "TRUE"), ("FACTS_WATCH_ON", "TRUE"), ("FEATURES_WEEK", ""), ("ORG_CAPS_INR", "{}")): core.set_setting(k, v)
    monkeypatch.setattr(FW, "now_utc", lambda: NOW)

class Ask:
    """The model's answer for the role `features`, planted; counts the calls and keeps each prompt."""
    def __init__(self, monkeypatch, changes=None):
        self.calls = []; self.changes = changes if changes is not None else [{"i": 0, "class": "D", "what": "a wording change on the page", "source_date": "", "claim": "", "lever": ""}]
        monkeypatch.setattr(M, "ask", self)
    def __call__(self, key, system, prompt, **kw):
        assert key == "features"; self.calls.append(prompt); return {"changes": self.changes}

def reader(pages): return lambda u: pages[u]

def baseline(urls, text=OLD):
    """A page READ BEFORE (no call is made), then the pages as a dict to change. JOB 38 (G12a, BY DESIGN): a page's FIRST read now goes to R&D's
    classification once, so these tests plant the page as read before - its sentence hashes on its tab - and the next read finds nothing new."""
    core.set_setting("FACTS_WATCH_URLS", ",".join(urls)); pages = {u: text for u in urls}
    st = core.store(); rows = {r.get("url"): r for r in st.rows(FW.PAGES)}
    for u in urls if core.S("FEATURE_WATCH_ON", bool) else (): FW._store_page(st, u, FW._sentences(text), rows, NOW); rows = {r.get("url"): r for r in st.rows(FW.PAGES)}
    assert FW.run(fetch=reader(pages)) == []; return pages

def changed(urls, answer, monkeypatch):
    ask = Ask(monkeypatch, answer); pages = baseline(urls)
    for k, u in enumerate(urls): pages[u] = OLD + f" Delta {k} is a brand new sentence on page {k}."
    return ask, FW.run(fetch=reader(pages))

def feat(url): return [r for r in core.store().rows("Features") if r["url"] == url]
def page(url): return [r for r in core.store().rows("Watch_Pages") if r["url"] == url]
def item(i, cls="D", what="a wording change", **kw): return {"i": i, "class": cls, "what": what, "source_date": "", "claim": "", "lever": "", **kw}

def test_a_changed_page_is_classified_not_handed_to_him(monkeypatch):
    ask, done = changed([U1], [item(0)], monkeypatch)
    assert done == [U1] and len(ask.calls) == 1
    assert [r for r in core.store().rows("Owner_Actions") if r["kind"] == "platform_change"] == []
    rows = feat(U1); assert len(rows) == 1 and rows[0]["class"] == "D" and rows[0]["week"] == FW._week(NOW) and rows[0]["what"] == "a wording change"

def test_the_model_reads_the_new_sentences_only(monkeypatch):
    ask, _ = changed([U1], [item(0)], monkeypatch)
    p = ask.calls[0]
    assert "Delta 0 is a brand new sentence" in p and not any(w in p for w in ("Alpha one", "Beta two", "Gamma three"))
    core.set_setting("FEATURES_WEEK", ""); ask2 = Ask(monkeypatch); pages = baseline([U3]); pages[U3] = OLD + "".join(f" New number {n} is a fresh sentence here." for n in range(60))
    assert FW.run(fetch=reader(pages)) == [U3] and ask2.calls[0].count("\n- ") == 40          # at most 40 sentences are read

def test_the_sentence_hashes_sit_on_their_tab_never_in_the_state_cell(monkeypatch):
    pages = baseline([U1]); state = json.loads(core.S("FACTS_WATCH_STATE"))
    assert set(state[U1]) == {"hash", "checked", "blind"} and state[U1]["blind"] == 0      # K1: the one hash a page, as built; re-pinned (RUL-U3A): v12 DRIFT S9 (facts_watch.py:166) keeps the unread-look count beside it - 0 after a good read
    row = page(U1)[0]; hs = row["hashes"].split(",")
    assert hs == [FW._h8(s) for s in FW._sentences(OLD)] and all(re.fullmatch(r"[0-9a-f]{8}", h) for h in hs)
    assert "Alpha one" not in json.dumps(row) and "Alpha one" not in core.S("FACTS_WATCH_STATE") and len(page(U1)) == 1
    Ask(monkeypatch); pages[U1] = OLD + " Delta is a brand new sentence here."; FW.run(fetch=reader(pages))
    assert len(page(U1)) == 1 and len(page(U1)[0]["hashes"].split(",")) == 4          # written over each run: still one row

def test_a_first_read_makes_one_call_with_the_pages_own_sentences(monkeypatch):      # JOB 38 (G12a, BY DESIGN): was test_a_first_read_makes_no_call - the rules already on a page reach R&D once
    ask = Ask(monkeypatch); core.set_setting("FACTS_WATCH_URLS", U1); pages = {U1: OLD, U2: OLD}
    assert FW.run(fetch=reader(pages)) == [U1] and len(ask.calls) == 1 and "Alpha one" in ask.calls[0] and len(page(U1)) == 1          # classed once, then its row is written
    core.set_setting("FEATURE_WATCH_URLS", U2); core.set_setting("FEATURES_WEEK", "")      # a page that joins later (a later week) is classed once too; U1, read before, is not
    assert FW.run(fetch=reader(pages)) == [U2] and len(ask.calls) == 2 and U2 in ask.calls[1] and U1 not in ask.calls[1] and len(page(U2)) == 1

def test_one_call_a_week_inside_d2s_cap(monkeypatch):
    ask = Ask(monkeypatch); pages = baseline([U1]); pages[U1] = OLD + " Delta is the first new sentence here."
    assert FW.run(fetch=reader(pages)) == [U1] and len(ask.calls) == 1
    kept = page(U1)[0]["hashes"]; pages[U1] += " Epsilon is the second new sentence here."
    assert FW.run(fetch=reader(pages)) == [] and len(ask.calls) == 1 and page(U1)[0]["hashes"] == kept          # the same week: no second call, the change is seen again
    monkeypatch.setattr(FW, "now_utc", lambda: NOW + dt.timedelta(days=7))
    core.set_setting("ORG_CAPS_INR", json.dumps({"D2": 1})); before = core.store().rows("Features")
    assert FW.run(fetch=reader(pages)) == [] and len(ask.calls) == 1 and core.store().rows("Features") == before and page(U1)[0]["hashes"] == kept          # R&D's cap leaves no room
    core.set_setting("ORG_CAPS_INR", "{}")
    assert FW.run(fetch=reader(pages)) == [U1] and len(ask.calls) == 2                # the cap read from the cell, then the call
    monkeypatch.setattr(FW, "now_utc", lambda: NOW + dt.timedelta(days=14)); pages[U1] += " Zeta is the third new sentence here."
    core.set_setting("ORG_CAPS_INR", json.dumps({"D2": 10})); row = {c: "" for c in core.TABS["Cost_Log"]}
    row.update(ts=core.iso(NOW + dt.timedelta(days=14)), item="x", role="features", inr="5", basis="measured"); core.store().append("Cost_Log", [row])
    assert FW.run(fetch=reader(pages)) == [] and len(ask.calls) == 2                  # 5 spent on this role + the estimate 8 > 10
    core.set_setting("ORG_CAPS_INR", json.dumps({"D2": 20}))
    assert FW.run(fetch=reader(pages)) == [U1] and len(ask.calls) == 3

def test_more_reach_needs_a_dated_official_source_or_our_own_result(monkeypatch):
    answer = [item(0, claim="reach 30% more", source_date="2026-10-20"),
              item(1, claim="reach 40% more", source_date="2026-10-20", source_url="https://www.youtube.com/watch?v=x"),      # the model names youtube.com; the page was read on U2
              item(2, claim="reach 50% more", source_date="")]                                                                # an official host but no date
    ask, done = changed([U1, U2, U3], answer, monkeypatch)
    assert len(done) == 3 and len(ask.calls) == 1
    assert feat(U1)[0]["claim"] == "reach 30% more" and feat(U1)[0]["source_date"] == "2026-10-20"
    assert feat(U2)[0]["claim"] == "unconfirmed" and feat(U3)[0]["claim"] == "unconfirmed"
    core.store().append("Analytics", [{**{c: "" for c in core.TABS["Analytics"]}, "episode_id": "EXP-1"}])          # CR-2C F9: an own result is a measured row; this plant keeps the assert as it was
    Ask(monkeypatch, [item(0, claim="reach 20% more", source_date="not a date", own_result="EXP-1")])
    c = FW.classify([{"url": U2, "sentences": ["Some new sentence about reach here."]}])[0]
    assert c["source_date"] == "" and c["source_url"] == U2 and c["claim"] == "reach 20% more"          # an unparsable date is emptied; our own result stands on any page

def test_others_footage_is_refused_by_code(monkeypatch):
    answer = [item(0, "A", "Use others' footage in a Short", lever="RESEARCH_PER_WEEK"), item(1, "A", "Remove the AI label from our Shorts"), item(2, "C", "A green-screen look from our own footage")]
    ask, done = changed([U1, U2, U3], answer, monkeypatch)
    for u in (U1, U2):
        r = feat(u)[0]; assert r["class"] == "D" and r["action"].startswith("refused: ")
    assert feat(U3)[0]["class"] == "C" and not feat(U3)[0]["action"].startswith("refused")

def test_a_hand_only_feature_is_a_row_with_a_default_and_holds_no_post(monkeypatch):
    answer = [item(0, "B", "A setting only a person can switch", claim="reach 30% more", source_date="2026-10-20"),
              item(1, "B", "Another hand-only setting", claim="reach 40% more", source_date="2026-10-20"), item(2, "B", "A third hand-only setting")]
    ask, done = changed([U1, U2, U3], answer, monkeypatch)
    assert sorted(r["kind"] for r in core.store().rows("Owner_Actions")) == ["feature_b", "feature_b"]      # R16.3: one 18:00-list row per class B change a post is not held for (U1, U3; U2 is unconfirmed: none) - no other card, no ask
    a1, a2, a3 = (feat(u)[0]["action"] for u in (U1, U2, U3))
    assert a1.startswith("18:00 list: leave it (default), expires in 7 days") and "holds no post" in a1 and "per-post click is offered" in a1          # claim confirmed
    assert "per-post" not in a2 and a2.startswith("watched")                         # claim unconfirmed: opens nothing
    assert a3.startswith("18:00 list: leave it (default), expires in 7 days") and "per-post" not in a3

def test_an_adoption_is_an_arm_with_a_holdout(monkeypatch):
    assert "RESEARCH_PER_WEEK" in LV.LEVERS
    answer = [item(0, "A", "A setting our code can set", lever="RESEARCH_PER_WEEK"), item(1, "A", "A setting with no lever of ours", lever="NO_SUCH_LEVER"), item(2, "C", "A format we could make")]
    ask, done = changed([U1, U2, U3], answer, monkeypatch)
    assert feat(U1)[0]["action"] == "research question to R&D (rnd.gaps; an adoption is an experiment with a holdout): RESEARCH_PER_WEEK"          # re-pinned AF-L5 (RULING_AUDIT 1d): the words say what is done
    assert feat(U2)[0]["action"] == "research question to R&D (rnd.gaps; no lever of ours: a build waits while ORG_BUILDS_ON is FALSE)"
    assert feat(U3)[0]["action"] == "research question to R&D (rnd.gaps; a format or look, for D14)"
    assert [r for r in core.store().rows("Owner_Actions") if r["kind"] == "feature_b"] == []      # R16.3: only a class B change writes the 18:00-list row

def test_a_class_b_change_writes_one_feature_b_row_and_holds_no_post(monkeypatch):
    """CODEREVIEW_2C_1 R16.3: the 18:00-list row of a class B change - kind feature_b, a card with the default "leave it" and 7 days; no hold of any kind on a post."""
    from whatifs import notify as NT
    monkeypatch.setattr(NT, "now_utc", lambda: NOW); ask, done = changed([U1], [item(0, "B", "A setting only a person can switch")], monkeypatch)
    rows = core.store().rows("Owner_Actions"); assert [r["kind"] for r in rows] == ["feature_b"]
    r = rows[0]; assert NT.klass("feature_b") == NT.CARD and r["default_action"] == "leave it" and not r["episode_id"] and r["kind"] not in NT.HOLD_KINDS + NT.ALARM_KINDS
    assert r["expires_at"] == "2026-11-10T12:00:00Z" and "A setting only a person can switch" in r["text"] and json.loads(r["buttons"]) == [["Leave it", "OK"]]

def test_the_first_queue_is_seeded(monkeypatch):
    Ask(monkeypatch); baseline([U1]); seeds = [r for r in core.store().rows("Features") if r["url"] == ""]
    assert len(seeds) == 3 and {r["id"] for r in seeds} == {i for i, *_ in FW.SEEDS}
    by = {r["id"]: r for r in seeds}
    assert by["FT-seed-instagram-dubbing"]["action"] == "watched" and by["FT-seed-edits"]["action"] == "watched" and by["FT-seed-green-screen"]["action"] == "creative memo to D14"
    FW.run(fetch=reader({U1: OLD})); assert len([r for r in core.store().rows("Features") if r["url"] == ""]) == 3          # seeded once

def test_the_switch_off_sends_the_card_as_built(monkeypatch):
    box = []; monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append((subj, html)) or True)
    core.set_setting("FEATURE_WATCH_ON", "FALSE"); ask = Ask(monkeypatch); pages = baseline([U1]); pages[U1] = OLD + " Delta is a changed sentence here."
    assert FW.run(fetch=reader(pages)) == [U1] and ask.calls == []
    cards = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "platform_change"]
    assert len(cards) == 1 and cards[0]["tier"] == "week" and core.store().rows("Features") == [] and core.store().rows("Watch_Pages") == []

def test_the_snapshot_carries_what_the_watch_classed(monkeypatch):
    ask, done = changed([U1], [item(0, "C", "A format we could make")], monkeypatch)
    f = DS._learning(True, [])["features"]; rows = f["rows"]
    assert f["src"] == "Features" and f["note"] and any(r["what"] == "A format we could make" and r["class"] == "C" for r in rows) and any(r["id"] == "FT-seed-edits" for r in rows)
    assert "after the launch" not in f["note"]          # CR-2C F11: the ON note no longer says the watch is still to come
    core.set_setting("FEATURE_WATCH_ON", "FALSE"); assert "rows" not in DS._learning(True, [])["features"]          # the switch off: the note only, as built

def test_an_unreadable_or_partial_reply_leaves_the_change_unseen(monkeypatch):
    Ask(monkeypatch, "x"); pages = baseline([U1]); pages[U1] = OLD + " Delta is a brand new sentence here."; kept = page(U1)[0]["hashes"]
    assert FW.run(fetch=reader(pages)) == [] and page(U1)[0]["hashes"] == kept and core.S("FEATURES_WEEK") == FW._week(NOW)          # one paid call a week holds
    core.set_setting("FEATURES_WEEK", ""); Ask(monkeypatch, [item(0)]); pages = baseline([U2, U3])
    pages[U2] = OLD + " Delta two is a brand new sentence here."; pages[U3] = OLD + " Delta three is a brand new sentence here."; kept3 = page(U3)[0]["hashes"]
    assert FW.run(fetch=reader(pages)) == [U2] and page(U3)[0]["hashes"] == kept3          # an answer for index 0 only: the second page stays unseen
    monkeypatch.setattr(FW, "now_utc", lambda: NOW + dt.timedelta(days=7)); Ask(monkeypatch, [item(0)])
    assert FW.run(fetch=reader(pages)) == [U3]          # read again next week, and classed

def test_the_cadence_cell_spaces_the_calls(monkeypatch):
    core.set_setting("FEATURES_EVERY_D", "14"); ask = Ask(monkeypatch); pages = baseline([U1]); pages[U1] = OLD + " Delta is the first new sentence here."
    assert FW.run(fetch=reader(pages)) == [U1] and len(ask.calls) == 1
    pages[U1] += " Epsilon is the second new sentence here."
    monkeypatch.setattr(FW, "now_utc", lambda: NOW + dt.timedelta(days=7))
    assert FW.run(fetch=reader(pages)) == [] and len(ask.calls) == 1
    monkeypatch.setattr(FW, "now_utc", lambda: NOW + dt.timedelta(days=14))
    assert FW.run(fetch=reader(pages)) == [U1] and len(ask.calls) == 2

def test_the_call_takes_one_question_for_seven_days():
    core.set_setting("FEATURES_WEEK", "2026-W45"); d = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc)
    assert FW.took_a_question(d("2026-11-09")) and not FW.took_a_question(d("2026-11-16")) and not FW.took_a_question(d("2026-11-07"))
    assert FW.took_a_question(d("2026-11-15")) and not FW.took_a_question(d("2026-11-08"))          # RR-2C: the next Sunday's deep run (before the watch) counts; the call's own Sunday does not

def test_our_own_result_must_be_a_measured_row(monkeypatch):
    Ask(monkeypatch, [item(0, claim="reach 20% more", source_date="", own_result="EP-none")])
    c = FW.classify([{"url": U2, "sentences": ["Some new sentence about reach here."]}])[0]
    assert c["claim"] == "unconfirmed"          # no such measured row: not our own result
    core.store().append("Analytics", [{**{k: "" for k in core.TABS["Analytics"]}, "episode_id": "EP1"}])
    Ask(monkeypatch, [item(0, claim="reach 20% more", source_date="", own_result="EP1")])
    c = FW.classify([{"url": U2, "sentences": ["Some new sentence about reach here."]}])[0]
    assert c["claim"] == "reach 20% more"

def test_a_failed_call_leaves_the_page_unseen(monkeypatch):
    pages = baseline([U1]); pages[U1] = OLD + " Delta is a brand new sentence here."; kept = page(U1)[0]["hashes"]
    monkeypatch.setattr(M, "ask", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x")))
    assert FW.run(fetch=reader(pages)) == [] and page(U1)[0]["hashes"] == kept and core.S("FEATURES_WEEK") == ""
    Ask(monkeypatch); assert FW.run(fetch=reader(pages)) == [U1]
