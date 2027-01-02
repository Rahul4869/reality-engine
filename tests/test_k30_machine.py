"""JOB K30, the machine's points (K30_LIST E, F, C; JOB_K30 4f second half, 4i; K30_LIST I and J are told in their own tests). No key, no network, no money. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, glob, json, os, subprocess, sys, textwrap, time
import pytest
from whatifs import cloud_motion as CM, core, freemotion as FM
from tests.test_freemotion import KEYS, ROOT, _rows, _starts, _still, cloud      # noqa: F401 - fixture
from tests.test_free_takes import _clip, _scene, free                           # noqa: F401 - fixture


# ------------------------------------------------------------------ E: a job killed while the machine works (K30_LIST E)
JOB = """
import json, os, sys, time
sys.path.insert(0, {root!r}); os.environ.update({keys!r}); os.environ.update(WI_FAKE="1", WI_WORK={work!r}, TMPDIR={tmp!r})
from whatifs import core, freemotion as FM
core.DEFAULTS["FREE_MOTION_ON"] = ("TRUE", "")
env = json.loads({env!r}); FM._env = lambda: env; FM._py = lambda: sys.executable; FM.SIFT = {sift!r}; FM.WAIT_S = dict(scene=20, edit=20, clip=20)
os.makedirs({work!r}, exist_ok=True); jobs = json.loads({jobs!r})
{how}
print("ALIVE", flush=True); time.sleep(60)
"""
FILM = 'FM.Film("SHKILL", {wd!r}, 4.0).clips(jobs)'
ONE = 'FM.takes("clip", jobs, "SHKILL", film=4.0)'


def _killed(c, tmp_path, how):
    """A job of its own asks the machine for one quick clip and four slow ones and is killed once the first has come home to the client."""
    c.on(meter=1.0); work, tmp = str(tmp_path / "work30"), str(tmp_path / "tmp30"); os.makedirs(tmp, exist_ok=True)
    jobs = [_clip(tmp_path, "a", tries=1, looked=True)] + [_clip(tmp_path, k, "SLOWCLIP", tries=1, looked=True) for k in "bcde"]
    src = textwrap.dedent(JOB).format(root=str(ROOT), env=json.dumps(FM._env()), keys=KEYS, work=work, tmp=tmp, sift=FM.SIFT, jobs=json.dumps(jobs), how=how.format(wd=str(tmp_path / "wd30")))
    out = tmp_path / "job30.txt"
    with open(out, "w") as f: p = subprocess.Popen([sys.executable, "-c", src], stdout=f, stderr=subprocess.STDOUT, cwd=str(ROOT))
    came, t = None, time.time()
    try:
        while not came and time.time() - t < 40:
            assert p.poll() is None and "ALIVE" not in out.read_text(), out.read_text()[-2000:]
            for r in glob.glob(os.path.join(tmp, "f*", "report.json")):
                with open(r) as f: came = json.load(f).get("takes") or came
            time.sleep(0.05)
        assert came, "no clip came home: " + out.read_text()[-2000:]
        time.sleep(0.7); assert p.poll() is None
    finally: p.kill(); p.wait()
    sheet = os.path.join(work, "local_sheet.json"); rows = []
    if os.path.isfile(sheet):
        with open(sheet) as f: rows = [r for r in json.load(f)["Free_Motion"] if r.get("ep") == "SHKILL"]
    return work, rows


def test_a_film_killed_while_its_machine_works_leaves_its_highest_price_on_the_tab(free, tmp_path):
    work, rows = _killed(free, tmp_path, FILM)
    assert len(rows) == 1 and rows[0]["state"] == "open" and float(rows[0]["usd"]) == float(rows[0]["usd_most"]) > 0.05 and int(rows[0]["asked"]) == 5, rows


def test_a_clip_that_came_home_lies_in_its_place_when_the_job_is_killed(free, tmp_path):
    _killed(free, tmp_path, FILM); got = os.listdir(tmp_path / "wd30" / "takes")
    assert got == ["clip1__a_s1.mp4"] and FM._shape(str(tmp_path / "wd30" / "takes" / got[0]), "clip")[2] >= 45, got


def test_a_clip_of_one_start_lies_in_its_place_when_the_job_is_killed(free, tmp_path):
    work, rows = _killed(free, tmp_path, ONE); got = sorted(os.listdir(os.path.join(work, "free_takes", "SHKILL")))
    assert got == ["SHKILL-clip-1__a_s1.mp4"] and rows[0]["state"] == "open", (got, rows)


@pytest.mark.parametrize("no", [True, False])
def test_the_first_clip_is_looked_at_while_the_machine_works_and_a_no_ends_its_order(free, tmp_path, no):
    """1 Jan 2027: one start for a whole film. Who looks at its first clips gets them while the next are made; a no closes the machine there, and the row says what it really cost."""
    free.on(meter=1.0); jobs = [_clip(tmp_path, "a", tries=1, looked=True)] + [_clip(tmp_path, k, *(["SLOWCLIP"] if no else []), tries=1, looked=True) for k in "bcde"]; seen, t = [], time.time()
    got = FM.takes("clip", jobs, "SHLOOK", film=4.0, watch=lambda made: seen.append({k: [os.path.isfile(f) for f in v] for k, v in made.items()}) or no); r = [x for x in _rows() if x["ep"] == "SHLOOK"]
    assert seen[0].get("a") == [True] and len(_starts(free)) == 1 and len(r) == 1 and r[0]["state"] == "closed", (seen, r)
    if no: assert len(seen) == 1 and "a" in got and len(got) < 5 and r[0]["why"] == "look" and float(r[0]["usd"]) < float(r[0]["usd_most"]) and time.time() - t < 40, (got, r)
    else: assert sorted(got) == list("abcde") and r[0]["why"] == "", (got, r)


@pytest.mark.parametrize("look_s", [0.0, 4.0])
def test_a_no_ends_the_machine_at_once_and_no_further_scene_is_begun(free, tmp_path, look_s):
    """1 Jan 2027 (the desk: the brake must really save money). Each clip takes this machine three seconds: while the look lasts it goes on, at the no it is ended, its scene in hand with it; what it cost stands in the one row."""
    begun = tmp_path / "begun.txt"; free.on(meter=1.0, begun=str(begun)); jobs = [_clip(tmp_path, k, "SLOWCLIP " + k, tries=1, looked=True) for k in "abcdefgh"]; at_no = []; count = lambda: len(begun.read_text().splitlines())
    def watch(made): time.sleep(look_s); at_no.append(count()); return True
    got = FM.takes("clip", jobs, "SHEND", film=4.0, watch=watch); after = count(); time.sleep(5); r = [x for x in _rows() if x["ep"] == "SHEND"]
    assert len(at_no) == 1 and at_no[0] <= after <= at_no[0] + 1 and after <= 2 + look_s / 3 + 1 < len(jobs) and count() == after, (at_no, after, count())      # five seconds later it has begun nothing more: the machine is gone
    assert list(got)[0] == "a" and len(_starts(free)) == 1 and len(r) == 1 and r[0]["state"] == "closed" and r[0]["why"] == "look" and (3 + look_s) * CM.RATE <= float(r[0]["usd"]) < float(r[0]["usd_most"]), (got, r)      # the first clip's three seconds and the look's are in the count


@pytest.fixture
def tabbed(free, monkeypatch, tmp_path):
    """A film's machines with a Sheet and a short wait."""
    monkeypatch.setattr(FM, "WAIT_S", {"scene": 2, "edit": 2, "clip": 2}); monkeypatch.setattr(FM, "SEEN", {}); made = []; free.on(meter=1.0)
    def make(left=4.0): f = FM.Film("SHROW", str(tmp_path / f"wd{len(made)}"), left); made.append(f); return f
    yield free, make
    for f in made: f.close()


def test_the_open_row_is_corrected_to_the_count_and_is_one_row_an_ask(tabbed, monkeypatch):
    c, make = tabbed; f = make(); seen = []; real = FM._Up.ask
    def ask(u, order, allow, limit): seen.append([dict(r) for r in _rows()]); return real(u, order, allow, limit)
    monkeypatch.setattr(FM._Up, "ask", ask); a = f.pictures([_scene("a", n=1)])
    assert a["ok"] and len(seen[0]) == 1 and seen[0][0]["state"] == "open" and float(seen[0][0]["usd"]) == float(seen[0][0]["usd_most"]) > a["usd"], (a, seen)      # written BEFORE the machine
    r = _rows(); assert len(r) == 1 and r[0]["state"] == "closed" and float(r[0]["usd"]) == pytest.approx(a["usd"], abs=1e-4) and (int(r[0]["asked"]), int(r[0]["used"])) == (1, 1), r


def test_a_machine_that_left_before_the_order_leaves_one_row_and_no_second_price(tabbed, monkeypatch):
    c, make = tabbed; f = make(); real = FM._Up.ask; left = [1]
    def ask(u, order, allow, limit):
        if left.pop() if left else 0: return None, True, ""
        return real(u, order, allow, limit)
    monkeypatch.setattr(FM._Up, "ask", ask); a = f.pictures([_scene("a", n=1)]); r = _rows()
    assert a["ok"] and len(r) == 1 and r[0]["state"] == "closed" and float(r[0]["usd"]) == pytest.approx(a["usd"], abs=1e-4), (a, r)


def test_an_ask_whose_row_cannot_be_written_starts_nothing_where_the_tab_counts(tabbed, monkeypatch):
    c, make = tabbed; FM.book("BEFORE", 0.5); st = core.store(); real = type(st).append
    monkeypatch.setattr(type(st), "append", lambda self, tab, rows: (_ for _ in ()).throw(RuntimeError("quota")) if tab == "Free_Motion" else real(self, tab, rows))
    a = make().pictures([_scene("a", n=1)]); assert not a["ok"] and "row" in a["note"] and _starts(c) == [], a


# ------------------------------------------------------------------ F: nothing of the old look on the machine's proofs (K30_LIST F)
def _data(name): return os.path.join(str(ROOT), "whatifs", *name.split("/"))


def test_the_proofs_three_stills_are_our_painted_ones_and_say_what_their_people_do():
    """31 Dec 2026 (his 1691, 1740): the machine is proved with our own painting; the old children's-book pictures are gone. 2 Jan 2027 (the movement): the look's own flow.jpg is a new painting, the proof keeps the one its three sentences tell of."""
    names, words = zip(*FM.PROOF_STILLS)
    assert names == ("data/story/style/flow_until_2jan_0930.jpg",) * 3 and len(set(words)) == 3, names
    assert "long braid" in words[0] and "long dark coat" in words[0] and "red scarf" in words[1] and "long dark coat" in words[2] and not any(w in t for t in words for w in ("soldier", "now blows", "bearded", "tornado", "underpass", "the car"))      # 2 Jan 2027: the new style picture; in its upright middle stand the woman at the rope and the man with the scarf


def test_the_felt_proof_orders_drawings_of_our_own_painted_man(monkeypatch, tmp_path):
    asked = []
    def takes(what, jobs, ep, proof=False):
        asked.extend(jobs); out = {}
        for j in jobs: p = tmp_path / f"o__{j['key']}.jpg"; p.write_bytes(b"x"); out[j["key"]] = [str(p)]
        return out
    monkeypatch.setattr(FM, "takes", takes); monkeypatch.chdir(tmp_path); FM.proof_felt(); said = " ".join(j["words"] for j in asked).lower(); refs = [r for j in asked for r in j.get("refs") or []]
    assert len(asked) == 5 and "photograph" not in said and "realistic" not in said, said
    assert not any("stills_bases" in r for r in refs) and _data("data/story/style/flow_until_2jan_0930.jpg") in refs, refs


# ------------------------------------------------------------------ C: January's figure holds after the join (K30_LIST C)
from tests.test_k23_month_money import jan      # noqa: F401,E402 - fixture


def test_januarys_14750_holds_one_minute_into_the_year_with_decembers_entry_beside_it(jan, setting):      # noqa: F811
    from whatifs import allin as AI, costguard as CG, governor as G
    jan[0] = dt.datetime(2027, 1, 1, 0, 1, tzinfo=dt.timezone.utc); setting("MONTH_CAP_OVERRIDES", "2026-12=15203,2027-01=14750"); setting("REPO_VISIBILITY", "public")      # an unread visibility counts as private: GitHub's share would come out of it
    assert G.cap_inr() == 14750 == CG.month_top(jan[0]) and G.production_room_inr() == 14750 - G.MAINT_FLOOR_INR == G.month_room_inr()      # K38d: the maintenance pocket keeps its floor inside the cap
    assert {p["id"]: p["most"] for p in AI.month_parts(jan[0])["parts"]}["ai"] == 14750 and AI.follow(jan[0]) == () and G.cap_inr() == 14750
    assert AI._overrides_after(core.S("MONTH_CAP_OVERRIDES")) == "2026-12=15203,2027-01=14750"


# ------------------------------------------------------------------ 4i: no covers, the end screen card still leads to the hit (JOB_K30 4i)
@pytest.mark.parametrize("how", ["the fetch fails", "the Drive takes none", "none was kept"])
def test_the_end_screen_card_keeps_the_link_to_the_hit_without_covers(setting, monkeypatch, how):
    from whatifs import clickrules as CK, core, hdgate as HD, setfilm as SF
    from tests.test_click_k21 import DAY, plant
    setting("YT_QUOTA_ON", "TRUE"); setting("NATIVE_TEST_REMINDER_ON", "TRUE"); t0 = core.now_utc().replace(microsecond=0) - 9 * DAY
    plant("SCHIT", "VIDHIT", t0, "A hit", "a word stops anyone"); plant("SCSIB", "VIDSIB", t0 + 3 * DAY, "Its sibling", "a word stops anyone", hit="SCHIT")
    def gone(*a, **k): raise RuntimeError("Drive 503")
    if how == "the fetch fails": monkeypatch.setattr(SF, "_back", gone)
    if how == "the Drive takes none": monkeypatch.setattr(CK, "_both_covers", lambda fid: True); monkeypatch.setattr(CK, "_thumb_links", lambda fid: None)
    if how == "none was kept": monkeypatch.setattr(CK, "_both_covers", lambda fid: False)
    HD.film_cards(t0 + 3 * DAY + dt.timedelta(hours=1))
    card = next(str(r.get("text")) for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "end_screen|SCSIB")
    assert "https://studio.youtube.com/video/VIDHIT/edit" in card and "A/B Testing" not in card, card


# ------------------------------------------------------------------ 4f second half: the small helper model that is retired
def _retired(monkeypatch, living):
    """models.ask with real routing: every model whose class is not in `living` answers 404."""
    from whatifs import governor as G, models as M
    asked = []

    def answer(role):
        asked.append(role)
        if role not in living:
            raise RuntimeError(f"Claude 404: not_found_error: model of {role} is retired")
        M._note_call("gemini" if role.startswith("gem_") else "claude", role, f"m-{role}")
        return '{"ok": 1}'

    monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(M, "_claude", lambda role, *a, **k: answer(role))
    monkeypatch.setattr(M, "_gemini", lambda role, *a, **k: answer(role))
    monkeypatch.setattr(M, "model", lambda r: f"m-{r}")
    monkeypatch.setattr(M, "_refresh_models", lambda role=None: None)
    monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda **k: False)
    monkeypatch.setattr(G, "claude_allowed", lambda: True)
    monkeypatch.setattr(G, "opus_allowed", lambda: True)
    return asked


def test_every_check_of_a_retired_helper_is_made_by_the_next_living_one(monkeypatch):
    from whatifs import models as M
    tasks = sorted(t for t, (chain, _c) in M.ROUTES.items() if chain == "haiku")
    assert {"story_retell", "probe_claude", "occasions_check", "owner_chat_cheap", "json_repair"} <= set(tasks)
    _retired(monkeypatch, {"sonnet", "gem_flash"})
    for task in tasks:
        assert M.ask(task, "s", "p") == {"ok": 1}, task
        assert M.last_call()["provider"] == ("gemini" if task == "owner_chat_cheap" else "claude"), task      # the promise line-up counts its Claude reader still
    assert M.haiku_repair('{"ok": 1,}') == {"ok": 1}      # the mending of a broken reply too
    _retired(monkeypatch, {"gem_flash"})
    assert M.ask("story_retell", "s", "p") == {"ok": 1} and M.last_call()["role"] == "gem_flash"


def test_a_helper_that_only_stumbles_is_not_replaced(monkeypatch):
    import pytest
    from whatifs import models as M
    asked = _retired(monkeypatch, set())
    monkeypatch.setattr(M, "_claude", lambda role, *a, **k: (asked.append(role), (_ for _ in ()).throw(RuntimeError("Claude 529: overloaded")))[1])
    with pytest.raises(RuntimeError):
        M.ask("owner_chat_cheap", "s", "p")
    assert set(asked) == {"haiku"}


def test_no_living_helper_is_told_to_him_once(monkeypatch):
    import pytest
    from whatifs import models as M, notify as NT
    sent = []
    monkeypatch.setattr(NT, "send", lambda kind, text, **k: (sent.append((kind, text, k.get("tier"), k.get("dedupe_key"))), "A1")[1])
    _retired(monkeypatch, set())
    with pytest.raises(RuntimeError):
        M.ask("story_retell", "s", "p")
    assert [s[0] for s in sent] == ["model_dead"] and sent[0][2] == "now" and "helper" in sent[0][1] and "not made" in sent[0][1]


def test_the_card_of_a_gone_helper_says_who_stands_in(monkeypatch):
    from whatifs import drift as DR, notify as NT
    sent = []
    monkeypatch.setattr(NT, "send", lambda kind, text, **k: (sent.append(text), "A1")[1])
    DR.gone("haiku", "the-old-helper")
    assert "Claude Sonnet" in sent[0] and "That work still goes on" not in sent[0]


def test_an_exam_of_the_helpers_own_chain_is_never_answered_by_its_stand_in(monkeypatch):
    import pytest
    from whatifs import models as M, notify as NT
    sent = []
    monkeypatch.setattr(NT, "send", lambda kind, text, **k: (sent.append(kind), "A1")[1])
    asked = _retired(monkeypatch, {"sonnet", "gem_flash"})
    with pytest.raises(RuntimeError):
        M.ask("haiku", "s", "p")      # org/exam.run(chain="haiku") asks the chain by its name: another model's score would be written as Haiku's
    assert set(asked) == {"haiku"} and not sent


def test_the_cheap_chat_past_its_cap_goes_to_googles_quick_model_not_to_sonnet(monkeypatch):
    from whatifs import models as M
    asked = _retired(monkeypatch, {"sonnet", "gem_flash"})
    assert M.ask("owner_chat_cheap", "s", "p") == {"ok": 1} and M.last_call()["role"] == "gem_flash" and "sonnet" not in asked
