"""finish-7dec-b (BRIEF2, desk e60af892, 7 Dec 2026; 02 item 596 "I don't have any card on dashboard"): the owner's card, the rest of it.
11 a card that asks him is on his dashboard in the run that made it - every job that can write one carries the dashboard's three lines and
publishes right after the card (the tick once, at its own end); 12 an e-mail subject is cut at a sentence or a word, never into the
opposite, and a special's subject names the thing and his tap first; 15 preview.yml closes his issue with true words for the kind it answered;
13 a Needs-you row shows one or two answers on the row itself; 14 the money and plan rows keep their taps on the page; 19 a picture on
each Recent row (the jobs store it once where the Worker serves it)."""
import os, re, sys
import yaml
import pytest
from whatifs import core, notify as NT, publish as PUB

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CF = ("CF_ACCOUNT_ID", "CF_KV_NAMESPACE_ID", "CF_KV_TOKEN")
TWO = [("Approve", "SPECIAL APPROVE SPB1"), ("Remake", "SPECIAL REMAKE short")]


def _wf(name): return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8"))


@pytest.fixture
def cf(monkeypatch):
    """The dashboard set up (the three Cloudflare lines a job carries) and its publish recorded: each call notes the open rows that ask him."""
    from whatifs import dash as DS
    for k in CF: monkeypatch.setenv(k, "planted")
    seen = []; monkeypatch.setattr(DS, "publish", lambda: seen.append([r["id"] for r in NT.open_rows() if r in NT.needs() or NT.optional(r)]) or True)      # G2 (22 Dec 2026): his optional taps are published at once too
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    del NT._ASKED[:]; yield seen; del NT._ASKED[:]


# ------------------------------------------------------------------ item 11: the card is on his dashboard in the run that made it
def test_11_a_card_that_asks_is_published_right_after_it_is_written_and_an_inform_row_is_not(cf, setting):
    """BROKEN (02 item 596): the Short's run wrote its card and ended; the dashboard showed it only at the next tick (up to 50 minutes). MENDED: the
    row that asks him (`notify.needs`) is written, then the snapshot is published once - with the row in it."""
    setting("TWO_SCREENS_ON", "TRUE")
    aid = NT.send("special_ready", "Your new Short waits for your Approve (nothing is posted yet).", TWO, tier="now", urgent=True, episode="SPB1",
                  default="posted after 72 hours when its checks passed", expires_h=72, dedupe_key="special|SPB1")
    assert cf == [[aid]], cf
    NT.send("special_ready", "the same card again", TWO, tier="now", urgent=True, episode="SPB1", default="x", expires_h=72, dedupe_key="special|SPB1")
    NT.send("scheduled", "A video is scheduled.", tier="week", episode="EPB1")                       # an inform row: nothing to tap, no publish
    assert cf == [[aid]], cf                                                                     # the same open card is not written twice: no second publish


def test_11_the_special_runs_card_reaches_the_dashboard_in_its_own_run(cf, setting, monkeypatch):
    """The Short's real call (`specials._await_review`, from `shorts2._hand_over`): its card is on the published snapshot of the same run."""
    from whatifs import specials as SP
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(PUB, "drive_upload", lambda path, name, public=False: ("FID", None))
    SP._await_review("x/SPB2.mp4", {"title": "T"}, "short", "SPB2", [{"who": "GUIDE", "line": "What if the Moon stopped?"}], checks="pass")
    card = [r["id"] for r in core.store().rows("Owner_Actions") if r.get("episode_id") == "SPB2"]
    assert len(card) == 1 and cf == [card], (card, cf)


def test_11_a_failed_publish_never_fails_the_job_and_no_dashboard_means_no_publish(cf, setting, monkeypatch):
    """Its own try: a publish that raises is one WARN line and the card's id is returned (the tick publishes it). A job without the three lines
    publishes nothing (the dashboard is not set up there)."""
    from whatifs import dash as DS
    said = []; monkeypatch.setattr(NT, "log", lambda m, level="INFO", *a, **k: said.append((level, str(m))))
    def down(): raise RuntimeError("Cloudflare answered 503")
    monkeypatch.setattr(DS, "publish", down)
    aid = NT.send("creative_review", "A film waits for your review.", [("Approve", "APPROVE EPB3"), ("Hold", "HOLDREVIEW EPB3")], tier="week",
                  episode="EPB3", default="held", expires_h=24)
    assert aid and [l for l, m in said if "dashboard" in m and "503" in m] == ["WARN"], said
    for k in CF: monkeypatch.delenv(k)
    calls = []; monkeypatch.setattr(DS, "publish", lambda: calls.append(1))
    NT.send("creative_review", "Another film waits.", [("Approve", "APPROVE EPB4")], tier="week", episode="EPB4", default="held", expires_h=24)
    assert calls == [] and NT._ASKED == [], calls


def test_11_the_tick_publishes_once_at_its_end(cf, monkeypatch, tmp_path):
    """The tick publishes the snapshot itself (manage.tick); a card it writes after that step is published once when the tick returns - never one
    publish a card inside the tick (the 1-core machine, 15 minutes)."""
    from whatifs import cli, manage as MG, dash as DS
    def tick():
        for n in (1, 2): NT.send("creative_review", f"Film {n} waits.", [("Approve", f"APPROVE EPT{n}")], tier="week", episode=f"EPT{n}", default="held", expires_h=24)
        assert cf == [] and NT.DEFER[0], cf                                                     # inside the tick: no publish yet
        return {"action": "idle"}
    monkeypatch.setattr(MG, "tick", tick); monkeypatch.setattr(DS, "kept", lambda: 0)
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out")); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "tick"])
    cli.main()
    assert len(cf) == 1 and len(cf[0]) == 2 and not NT.DEFER[0], cf


ASKS = {"tick", "dash_drain", "dash_action", "wa_inbound", "produce", "$RELEASE_ACTION", "special", "learn", "trends", "research", "bakeoff", "voices",
        "sheets", "fixheld", "preview", "previewdecide", "build_ready", "prready", "floorkit", "$CMD", "upload_check"}
NEVER = {"handfilm": "a film a person made and put up is written into the books or taken out again, by hand; no owner row", "check_road": "M11: claude-build.yml asks which road Checks takes and reads one word; no owner row", "ownpart": "one machine's share of our own moved scenes; no seller's key and no owner row", "kit3dpart": "one machine's share of a film of our own 3D kit, or the week's own trial, which writes one inform row, shown at the next tick", "kit3d": "after the last machine the film's own job is started; that job writes the cards", "stagepart": "one machine's share of a film's scenes; it holds no key and writes no row", "stage": "draws scenes and starts the film's own job; that job writes the cards (a refused start is told by the tick, which starts it again)", "brief": "the monthly brief is an inform row (nothing to tap)", "preprod": "drafts only; preprod.py writes no owner row",
         "setup": "writes the Sheet's tabs; no owner row", "wa_templates": "WhatsApp's templates; no owner row",
         "freepics": "pictures drawn free outside are laid in or looked at, by hand; no owner row", "remix": "another sound for a made film nobody can see yet, by hand; no owner row", "build_paid": "a build's cost row takes its true price; no owner row", "build_used": "a build's minutes on its ticket (an inform row)", "rehearsal": "fake mode in Checks: no key, no dashboard"}


def test_11_every_job_that_can_write_a_card_that_asks_carries_the_dashboards_three_lines():
    """BROKEN: special.yml (and produce, release, learn, preview, the build's report ...) held no Cloudflare line, so their dashboard publish was a
    quiet no-op. MENDED: every step that runs a command that can write a row that asks him carries CF_ACCOUNT_ID, CF_KV_NAMESPACE_ID and
    CF_KV_TOKEN (its own env or its job's); every command a workflow runs is in ASKS or NEVER (a new one is classified, never missed)."""
    bad, unknown = [], []
    for f in sorted(os.listdir(os.path.join(ROOT, ".github", "workflows"))):
        for jn, job in (_wf(f).get("jobs") or {}).items():
            for s in job.get("steps") or []:
                for line in str(s.get("run") or "").splitlines():
                    for cmd in re.findall(r"python -m whatifs\.cli\s+\"?(\$?\w+)", line):
                        if "--check" in line: continue                                          # the 1-core looks make nothing
                        if cmd not in ASKS and cmd not in NEVER: unknown.append((f, jn, cmd)); continue
                        env = dict(job.get("env") or {}, **(s.get("env") or {}))
                        if cmd in ASKS and any(env.get(k) != "${{ secrets.%s }}" % k for k in CF): bad.append((f, jn, cmd))
    assert not unknown and not bad, (unknown, bad)
    assert list(_wf("special.yml")["jobs"]) == ["special"]          # K32_2: the daily look left with the reels (tests/test_pr10_machine_time.py)


# ------------------------------------------------------------------ item 12: the e-mail's subject says the thing
OLD = ("New short ready for your review (nothing is posted yet). If you do nothing it stays unposted for good: while the line TWO_SCREENS_ON in your "
       "Sheet's Settings tab is FALSE, your silence posts nothing.")


def test_12_a_subject_is_cut_at_a_sentence_or_a_word_never_inside_one():
    """BROKEN (02 item 596): the 70-character cut made "If you do nothing" read "If you do not" - the opposite. MENDED (`notify.subject`): the whole
    sentences that fit; a first sentence longer than the room ends at its last whole word, with "..."; a short text is kept as it is."""
    assert OLD[:70].endswith("If you do not")                                                     # the cut of today, the opposite of the card
    assert NT.subject(OLD) == "New short ready for your review (nothing is posted yet)."
    long = "The fal balance runs out in about nine days at the pace of this month's videos and pictures, recharge it."
    s = NT.subject(long); assert len(s) <= 70 and s.endswith("...") and long.startswith(s[:-3]) and long[len(s) - 3] == " ", s
    assert NT.subject("YouTube marked a video as made for kids") == "YouTube marked a video as made for kids"
    assert NT.subject("A Short was made and is HELD - nothing is posted. Its finished file failed a check: loud.") == "A Short was made and is HELD - nothing is posted."
    assert NT.subject("Version 4.5 of the model is out: https://example.com/a.b is its page and the price is lower than before today.").endswith("...")


def test_12_a_specials_subject_names_the_short_and_his_tap_first(setting, monkeypatch):
    """The Short's card as he gets it in his inbox: "[Reality Engine] URGENT: Your new Short waits for your Approve (nothing is posted yet)." - the
    thing and his tap in its first words, whole, on both settings of TWO_SCREENS_ON."""
    setting("MESSAGES_FEW_ON", "FALSE")      # the older mails, before the law of few messages (1 Jan 2027)
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): a checked Short posts itself, so its card is no mail of its own (notify.OWN_BY); this pins the words of the older mail
    from whatifs import specials as SP
    box = []; monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append(str(subj)) or True)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(PUB, "drive_upload", lambda path, name, public=False: ("FID", None))
    for i, on in enumerate(("TRUE", "FALSE")):
        setting("TWO_SCREENS_ON", on)
        SP._await_review(f"x/SPC{i}.mp4", {"title": "T"}, "short", f"SPC{i}", [{"who": "GUIDE", "line": "What if the Moon stopped?"}], checks="pass")
    assert box == ["URGENT: Your new Short waits for your Approve (nothing is posted yet)."] * 2, box
    assert PUB.email_mime("me@example.com", box[0], "<p>x</p>")["Subject"] == "[Reality Engine] URGENT: Your new Short waits for your Approve (nothing is posted yet)."
    SP._await_review("x/SPC9.mp4", {"title": "T"}, "cast_intro", "SPC9", [{"who": "GRIMM", "line": "Hello"}], checks="pass")
    assert box[-1] == "URGENT: Your new cast intro waits for your Approve (nothing is posted yet).", box


def test_12_an_alarms_subject_is_cut_the_same_way(setting, monkeypatch):
    """The alarm's mail (TWO_SCREENS_ON: `notify._alarm`) took the row's first 70 characters too: it is cut by the same rule."""
    box = []; monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append(str(subj)) or True)
    setting("TWO_SCREENS_ON", "TRUE")
    NT.send("pipeline_stop", "The pipeline stopped: the Sheet did not answer three times in a row. Nothing is posted until it answers again.", tier="now")
    assert box == ["URGENT: The pipeline stopped: the Sheet did not answer three times in a row."], box


# ------------------------------------------------------------------ item 15: preview.yml closes his issue with true words
def test_15_the_closing_words_are_true_for_the_kind_he_answered(setting):
    """BROKEN: every issue preview.yml closed - a Short's Approve included - said "Recorded. The Script_Previews tab shows the decision.", and said
    it even when the record step had failed. MENDED (`preview.closing`): the words name what he answered and what happened."""
    from whatifs import preview as PV
    assert PV.closing("APPROVE DRAFT20261207", "APPROVE") == "Recorded. The Script_Previews tab shows the decision."
    assert PV.closing("REDO SHEET GRIMM happy", "cleared; the next sheets run remakes it") == "Recorded: cleared; the next sheets run remakes it. The Character_Sheets tab shows it."
    assert PV.closing("mode runway", "runway") == "Recorded. Your budget mode is now Runway."
    assert PV.closing("PICK EP1 B", "EP1: variant B applied") == "Recorded: EP1: variant B applied."
    setting("TWO_SCREENS_ON", "TRUE")
    aid = NT.send("special_ready", "Your new Short waits for your Approve (nothing is posted yet).", TWO, tier="week", episode="SPB1",
                  default="posted after 72 hours when its checks passed", expires_h=72, dedupe_key="special|SPB1")
    out = NT.answer(aid, "SPECIAL APPROVE SPB1")
    words = PV.closing(f"ACT {aid} SPECIAL APPROVE SPB1", out)
    assert words.startswith(f'Recorded: Approve on "{NT.name("special_ready")}".') and "Script_Previews" not in words, words
    again = PV.closing(f"ACT {aid} SPECIAL APPROVE SPB1", NT.answer(aid, "SPECIAL APPROVE SPB1"))
    assert again.startswith("Not recorded again: this question was already answered") and "Recorded:" not in again, again


def test_15_preview_yml_closes_with_the_words_of_the_run_and_a_failed_run_never_says_recorded():
    """The record step writes `close` to its outputs (cli previewdecide); the close step comments those words, and when the step failed before
    writing them, words that do not say "Recorded"."""
    job = _wf("preview.yml")["jobs"]["decide"]; steps = {s.get("name"): s for s in job["steps"]}
    rec, close = steps["Record the decision"], steps["Close the request"]
    assert rec["id"] == "rec" and close["if"] == "always()" and close["run"] == 'gh issue close "$ISSUE_NUMBER" --repo "$GH_REPO" --comment "$CLOSE_WORDS" || true'
    m = re.fullmatch(r"\$\{\{ steps\.rec\.outputs\.close \|\| '([^']+)' \}\}", close["env"]["CLOSE_WORDS"]); assert m and "Recorded" not in m.group(1), close["env"]


def test_15_cli_previewdecide_writes_the_closing_words_to_the_steps_outputs(monkeypatch, tmp_path):
    from whatifs import cli
    core.store().append("Script_Previews", [{"draft_id": "DRAFT20261207", "status": "DRAFT"}])
    out = tmp_path / "gh_out"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "previewdecide", "APPROVE DRAFT20261207"])
    cli.main()
    assert out.read_text(encoding="utf-8") == "close=Recorded. The Script_Previews tab shows the decision.\n"


# ------------------------------------------------------------------ items 13 and 14: the page shows his taps where the row is
def _views(snap, tmp_path, name):
    """Each view's HTML as the page draws it from `snap` (mission_control/render_check.mjs --dump, as tests/test_dash_panel.py reads it)."""
    import json, shutil, subprocess
    if not shutil.which("node"): pytest.skip("node not installed")
    p = tmp_path / f"{name}.json"; p.write_text(json.dumps(snap, default=str), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], capture_output=True, text=True,
                         encoding="utf-8", timeout=60, cwd=ROOT)
    lines = run.stdout.strip().splitlines()
    assert run.returncode == 0 and lines and lines[0] == "ALL TABS RENDERED", (run.stdout[-600:], run.stderr[-300:])
    return json.loads(lines[-1])


def _snap(monkeypatch):
    import json
    from whatifs import dash as DS, caretaker as CT
    monkeypatch.setattr(CT, "last_runs", lambda: [])
    return json.loads(json.dumps(DS.build_snapshot(), default=str))


def _taps(html, cid):
    """The answers drawn for row or card `cid` (its data-label words, in order)."""
    return re.findall(r'data-verb="[^"]*" data-case="%s" data-label="([^"]+)"' % re.escape(cid), html)


def _row(home, cid):
    i = home.index(f'id="row-{cid}"'); ends = [j for j in (home.find('class="nrow', i + 10), home.find('<div class="blk', i)) if j > 0]
    return home[home.rindex("<div", 0, i):min(ends) if ends else len(home)]


def test_13_a_needs_you_row_shows_one_or_two_answers_on_the_row(monkeypatch, setting, tmp_path):
    """BROKEN (item 596's card): a card with two answers (the Short's Approve, Remake) showed none on its row - two taps to answer. MENDED: one or
    two answers sit on the row itself (two: side by side under the title); three or more open the card, as before; the cover pick stays a picker."""
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): this pins the rows of the older Home; a Short's taps sit on its own row now (dash._optional_list, tests/test_asks_22dec.py)
    setting("TWO_SCREENS_ON", "TRUE"); setting("NEEDS_LIST_ON", "FALSE")      # JOB 23: this pins the older Home's rows; the one list's rows are pinned in tests/test_job23_needs.py
    two = NT.send("special_ready", "Your new Short waits for your Approve (nothing is posted yet).", TWO, tier="week", episode="SPD1",
                  default="posted after 72 hours when its checks passed", expires_h=72, dedupe_key="special|SPD1")
    one = NT.send("creative_review", "A film waits for your review.", [("Approve", "APPROVE EPD1")], tier="week", episode="EPD1", default="held", expires_h=24)
    three = NT.send("creative_review", "Another film waits.", [("Approve", "APPROVE EPD2"), ("Hold", "HOLDREVIEW EPD2"), ("Remake", "REMAKE EPD2")],
                    tier="week", episode="EPD2", default="held", expires_h=24)
    home = _views(_snap(monkeypatch), tmp_path, "t13")["home"]
    assert _taps(_row(home, two), two) == ["Approve", "Remake"] and re.search(r'class="nrow[^"]*\btwo\b[^"]*" id="row-%s"' % two, home), _row(home, two)
    assert _taps(_row(home, one), one) == ["Approve"] and _taps(_row(home, three), three) == [], (_row(home, one), _row(home, three))


def test_14_machine_times_budget_taps_and_the_plan_groups_rows_are_on_the_page(monkeypatch, setting, tmp_path):
    """BROKEN: (a) a machine_time row (Budget +5 USD / Budget -5 USD in his e-mail; rows 64-65 OPEN on 7 Dec) showed on the page as text with no
    button; (b) the plan group's rows (`notify.GROUPS` "plan": a department's budget used, a build held ...) were in the snapshot and drawn nowhere.
    MENDED: an open money row with taps shows them (More about money); the plan group's rows are under The plan (a card that asks is in Needs you
    already, not twice); the page's tap finds both. The taps are the e-mail's own: Budget +5 USD moves the pipeline's counted limit, spends nothing."""
    from whatifs import dash as DS, machine_time as MT
    setting("TWO_SCREENS_ON", "TRUE")
    mt = NT.send("machine_time", "Machine time: 75% of this month's USD 12 used.", MT.BUTTONS, tier="week", dedupe_key="machine_time|2026-12|75")
    pl = NT.send("org_cap", "Research has used its thinking budget for this month (Rs 300). Urgent work continues.", tier="week", dedupe_key="org_cap|research|2026-12")
    snap = _snap(monkeypatch); views = _views(snap, tmp_path, "t14")
    assert _taps(views["money"], mt) == ["Budget +5 USD", "Budget -5 USD"] * 2, views["money"][-1500:]      # the dump holds the view twice (as it shows, every card opened)
    assert "Research has used its thinking budget" in views["more"] + views["videos"] and pl in [r["id"] for r in snap["groups"]["plan"]], snap["groups"]["plan"]      # JOB 23 Part 2: The plan is under Videos (More on the older page)
    page = open(os.path.join(ROOT, "mission_control", "mission_control.html"), encoding="utf-8").read()
    tap = next(x for x in page.splitlines() if "async function tapVerb" in x); body = page[page.index(tap):page.index(tap) + 600]
    assert "g.money" in body and "g.plan" in body, body
    before = core.S("MACHINE_LIMIT_USD", float)
    verb = snap["groups"]["money"][[r["id"] for r in snap["groups"]["money"]].index(mt)]["verbs"]["Budget +5 USD"]
    ok, said = DS.route(verb); assert ok and core.S("MACHINE_LIMIT_USD", float) == before + 5, (ok, said)


# ------------------------------------------------------------------ item 19: thumbnails on the Recent rows
class _KV:
    """Cloudflare KV as the jobs write it (`dash._CFKV`): every put recorded; nothing else held."""
    def __init__(s): s.puts = []
    def put(s, key, data, ctype="text/plain"): s.puts.append((key, data, ctype)); return 200
    def get(s, key): return None
    def keys(s, prefix): return []
    def delete(s, key): pass


def test_19_put_thumb_stores_one_small_jpeg_where_the_worker_serves_it(monkeypatch, tmp_path):
    """BROKEN (item 9b): no job stored a picture for the Worker's /api/thumb route, so every Recent row was a grey box. MENDED (`dash.put_thumb`):
    the picture as KV `thumb:<id>:A`, a JPEG at most 480 px on its long side; nothing for an id the Worker does not serve, a file that is not
    there, or a job without the dashboard; a Cloudflare error is one WARN line, never a failed video."""
    import io
    from PIL import Image
    from whatifs import dash as DS
    kv = _KV(); monkeypatch.setattr(DS, "_kv", lambda: kv)
    p = tmp_path / "thumb.jpg"; Image.new("RGB", (1280, 720), (200, 40, 40)).save(p)
    f0 = tmp_path / "f0.png"; Image.new("RGB", (1080, 1920), (20, 40, 200)).save(f0)
    assert DS.put_thumb("EP202612121400", str(p)) is True and DS.put_thumb("SH202612070132", str(f0)) is True
    assert [(k, c, Image.open(io.BytesIO(d)).size) for k, d, c in kv.puts] == [("thumb:EP202612121400:A", "image/jpeg", (480, 270)),
                                                                                ("thumb:SH202612070132:A", "image/jpeg", (270, 480))], kv.puts
    assert DS.put_thumb("S1", str(p)) is False and DS.put_thumb("EP202612121401", str(tmp_path / "none.jpg")) is False and len(kv.puts) == 2
    monkeypatch.setattr(DS, "_kv", lambda: None); assert DS.put_thumb("EP202612121400", str(p)) is False
    class Down(_KV):
        def put(s, *a, **k): raise RuntimeError("Cloudflare answered 503")
    said = []; monkeypatch.setattr(DS, "log", lambda m, level="INFO", *a, **k: said.append((level, str(m))))
    monkeypatch.setattr(DS, "_kv", lambda: Down()); assert DS.put_thumb("EP202612121400", str(p)) is False
    assert [l for l, _ in said] == ["WARN"] and "503" in said[0][1], said


def test_19_the_worker_serves_the_ids_the_jobs_store_a_shorts_too():
    """worker.js's /api/thumb route takes exactly the ids `dash.THUMB_RX` stores - a Short's SH and BRK ids too (live after the Worker's deploy)."""
    from whatifs import dash as DS
    js = open(os.path.join(ROOT, "mission_control", "worker.js"), encoding="utf-8").read()
    line = next(x for x in js.splitlines() if "const thumb = rel.match(" in x)
    ids = line.split("thumb\\/(", 1)[1].split(")\\/([ABC])", 1)[0]
    assert ids == DS.THUMB_RX.pattern[2:-2] and "SH[0-9]{6,14}" in ids and "BRK[0-9]{6,14}" in ids, (ids, DS.THUMB_RX.pattern)
    assert DS.THUMB_RX.match("SH202612070132") and DS.THUMB_RX.match("BRK202612070132") and not DS.THUMB_RX.match("S1")
    import shutil, subprocess
    if not shutil.which("node"): pytest.skip("node not installed")
    r = subprocess.run(["node", "--test", "--test-reporter=tap", "--test-name-pattern", "thumb route", "mission_control/test_worker.mjs"], capture_output=True,
                       text=True, encoding="utf-8", timeout=120, cwd=ROOT)
    assert r.returncode == 0 and "# pass 1" in r.stdout and "# fail 0" in r.stdout, r.stdout[-800:]      # the Worker itself answers a Short's id (its node test)


def test_19_the_recent_rows_carry_the_picture_and_the_page_draws_it_or_nothing(tmp_path):
    """`dash._videos`: a Recent row of an id the Worker serves carries `api/thumb/<id>/A`; the page draws it, and draws nothing for a row without
    one; a picture that is not there is dropped by the page (its data-thumb error handler), never shown broken."""
    import datetime as dt, json, shutil, subprocess
    from whatifs import dash as DS
    now = core.now_utc(); st = core.store()
    st.append("Episodes", [{"episode_id": "EP202612011930", "yt_id": "v1", "slot_et": core.iso(now - dt.timedelta(hours=5)), "status": "LIVE", "title": "Long one"}])
    st.append("Specials", [{"ts": core.iso(now - dt.timedelta(hours=2)), "id": "SH202612070132", "kind": "short", "title": "Moon", "yt_id": "s1", "status": "POSTED"},
                           {"ts": core.iso(now - dt.timedelta(hours=3)), "id": "S1", "kind": "short", "title": "An old id", "yt_id": "s2", "status": "POSTED"}])
    vids = DS._videos(); rec = {r["id"]: r["thumb"] for r in vids["recent"]}
    assert rec == {"EP202612011930": "api/thumb/EP202612011930/A", "SH202612070132": "api/thumb/SH202612070132/A", "S1": ""}, rec
    page = open(os.path.join(ROOT, "mission_control", "mission_control.html"), encoding="utf-8").read()
    assert 'querySelectorAll("img[data-thumb]").forEach(i => i.addEventListener("error", () => i.remove(), { once: true }))' in page
    if not shutil.which("node"): pytest.skip("node not installed")
    p = tmp_path / "snap.json"; p.write_text(json.dumps({"videos": json.loads(json.dumps(vids, default=str))}), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], capture_output=True, text=True,
                         encoding="utf-8", timeout=60, cwd=ROOT)
    views = json.loads(run.stdout.strip().splitlines()[-1]); html = "".join(views.values())
    assert '<img src="api/thumb/SH202612070132/A"' in html and '<img src="api/thumb/EP202612011930/A"' in html and "api/thumb/S1" not in html, run.stdout[-600:]


def test_19_each_job_stores_its_videos_picture_once(monkeypatch, setting):
    """The Short's job: one write of its cover right after its master is kept (a whole offline Short, `shorts2.run`). The long video's job: one
    write of the thumbnail YouTube just took (episode.py, the line after `PUB.yt_thumbnail`)."""
    from whatifs import dash as DS, shorts2 as SH2
    kv = _KV(); monkeypatch.setattr(DS, "_kv", lambda: kv)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.store().append("Premise_Bench", [{"bench_id": "B0", "premise": "What if the Moon left tonight?", "status": "READY", "combined": 9}])
    r = SH2.run(force=True); assert r["ok"], r
    assert [k for k, _d, c in kv.puts if k.startswith("thumb:")] == [f"thumb:{r['id']}:A"], kv.puts
    src = open(os.path.join(ROOT, "whatifs", "episode.py"), encoding="utf-8").read()
    i = src.index("PUB.yt_thumbnail(vid, thumb)"); j = src.index("_DS.put_thumb(ep, thumb)")
    assert 0 < j - i < 300 and src.count("put_thumb(") == 1, (i, j)
