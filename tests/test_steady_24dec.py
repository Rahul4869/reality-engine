"""24 Dec 2026, THE STEADY RECIPE: one clip maker a film, one ceiling a film, a writer that never falls to a smaller model. Stand-in makers and an offline seller only: no key, no network, no money."""
import json, os
import pytest
from whatifs import core, publish as PUB, sellers as SL, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST
from tests import test_story_pics as TP
from tests.test_story_pics import Maker, bad, eye, first, scene      # noqa: F401 - fixture

HEY, H3 = SP.StandIn.CLIPS

# ------------------------------------------------------------------ a. ONE CLIP MAKER A FILM
@pytest.fixture
def shop(monkeypatch, tmp_path, eye, setting):
    """The REAL bought maker before an offline seller. go(st, day, no={kind: shots it does not bring}, machine) makes one try of the film on its own disk; shop.clips = [(kind, shot)] of that try, shop.asked = what the month was asked for."""
    setting("STORY_ON", "TRUE"); monkeypatch.setattr(SP, "_FILM", {}); disk = {}
    monkeypatch.setattr(SP, "frames", lambda path, n=5: [TP.Image.new("RGB", (9, 16), (i, i, i)) for i in range(n)]); monkeypatch.setattr(SP, "moved", lambda img, out, secs, k, fps=30: open(out, "wb").write(b"code") and out)
    def up(p, n, **k): disk[f"D{len(disk)}"] = open(p, "rb").read(); return f"D{len(disk) - 1}", ""
    monkeypatch.setattr(PUB, "drive_upload", up); monkeypatch.setattr(PUB, "drive_download", lambda fid, p: open(p, "wb").write(disk[fid]))
    def go(st, day=1, no=None, machine=None, may=True):
        go.clips, go.pics, go.asked = [], [], []; ep = f"SHD{day}"; wd = tmp_path / f"d{day}"; wd.mkdir()
        def buy(kind, text, ep_, path, start=None, refs=(), voice=None, seed=None):
            k = os.path.basename(path).split("_", 1)[1].rsplit("_", 1)[0]
            if path.endswith("png"): go.pics.append(k); return TP._pic(path, len(go.pics))      # a picture, or the sheet of a new person
            k = int(k)
            if k in (no or {}).get(kind, ()): raise RuntimeError("the seller did not answer")
            go.clips.append((kind, k)); open(path, "wb").write(b"clip"); return path
        monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(STR, "_pays", lambda ep_, est, now: go.asked.append(est) or (may, "Rs 90 left"))
        monkeypatch.setattr(SP, "makers", lambda ep_, wd_: ([machine] if machine else []) + [SP.StandIn(ep, str(wd))]); SP.back(st, str(wd))
        try: return SP.make(st, [2.0] * len(ST.shots(st)), ep, str(wd))
        except SP.Held: SP.save(st, ep, str(wd)); raise
    return go

def kinds(shop): return {k for k, _s in shop.clips}
def three(st): return ST.filmed(st)[2:5]

def test_a_maker_that_is_away_leaves_the_whole_film_to_the_other_one(shop): st = first(); r = shop(st, no={HEY: range(99)}); assert kinds(shop) == {H3} and sorted(k for _m, k in shop.clips) == ST.filmed(st) and r["stood_in"] == []

def test_a_film_half_made_is_never_finished_by_another_maker_it_waits_a_day(shop):
    st = first(); lack = three(st)
    with pytest.raises(SP.Held, match=SH.WAITS): shop(st, no={HEY: lack})
    assert kinds(shop) == {HEY}
    shop(st, 2); assert shop.pics == [] and sorted(shop.clips) == [(HEY, k) for k in lack]      # the next day its maker brings what was missing: nothing else is paid again

def test_a_maker_that_brings_them_on_no_day_gives_way_with_the_whole_film(shop):
    st = first(); lack = three(st)
    with pytest.raises(SP.Held, match=SH.WAITS): shop(st, no={HEY: lack})
    r = shop(st, 2, no={HEY: lack}); assert shop.pics == [] and sorted(shop.clips) == [(H3, k) for k in ST.filmed(st)] and r["stood_in"] == []
    price = 0.175 * core.S("USD_INR", float) * len(ST.filmed(st)); assert len(shop.asked) == 1 and shop.asked[0] >= price      # the month is asked for all of them before one is ordered

def test_the_whole_film_anew_is_ordered_only_when_the_month_holds_it(shop):
    st = first()
    with pytest.raises(SP.Held): shop(st, no={HEY: three(st)})
    with pytest.raises(SP.Held, match=SH.WAITS): shop(st, 2, no={HEY: three(st)}, may=False)
    assert shop.clips == []

def test_when_the_other_one_fails_too_it_is_a_failed_try_and_no_third_day_of_waiting(shop):
    st = first()
    with pytest.raises(SP.Held): shop(st, no={HEY: three(st)})
    with pytest.raises(SP.Held) as e: shop(st, 2, no={HEY: three(st), H3: three(st)})
    assert SH.WAITS not in str(e.value) and "no maker gave a clip" in str(e.value)

def test_two_shots_without_a_clip_are_moved_by_code_and_no_second_maker_is_asked(shop):
    st = first(); f = ST.filmed(st); one = next(k for k in f[1:]); two = next(k for k in f if k > one + 1); r = shop(st, no={HEY: [one, two]}); assert kinds(shop) == {HEY} and r["stood_in"] == [one, two]

def test_a_free_machine_that_leaves_a_film_half_made_leaves_none_of_its_clips_in_it(shop, tmp_path):
    st = first(); m = Maker("machine", tmp_path, gone={("c", k) for k in three(st)}); r = shop(st, machine=m); assert sorted(shop.clips) == [(HEY, k) for k in ST.filmed(st)] and r["stood_in"] == [] and shop.pics == []
    assert all(k in r["by_code"] for k in range(1, len(ST.shots(st)) + 1) if k not in ST.filmed(st))

def test_he_is_told_about_the_wait_in_its_own_words(monkeypatch):
    from whatifs import notify as NT
    said = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: said.append(text)); STR._told("SH1", f"{SH.WAITS}: its clips did not all come: no maker gave a clip for shot 4", False); STR._told("SH1", f"{SH.WAITS}: the free machine did not bring everything, Rs 90 left", False)
    assert "tomorrow" in said[0] and "money" not in said[0] and "free machine" not in said[0] and "free machine" in said[1]


# ------------------------------------------------------------------ d. ONE CEILING A FILM
from whatifs import governor as G      # noqa: E402
from tests import test_story_run as TR      # noqa: E402
from tests.test_story_run import quick, road, spoken      # noqa: E402,F401 - fixture

@pytest.fixture(autouse=True)
def _ceiling(setting): setting("STORY_FILM_MAX_INR", "450")      # as it ships: the older tests run without it (conftest)

def _spend(ep, inr): core.cost("clips", "fal", 1, inr / core.S("USD_INR", float), episode=ep)

def test_a_film_has_a_ceiling_of_its_own_that_counts_every_seller_and_ends_with_it(setting):
    assert core.DEFAULTS["STORY_FILM_MAX_INR"][0] == "450" and G.trial_left_inr() is None
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "RE7", "item": "clips", "provider": "fal", "inr": 700, "units": 1}]); G.film_starts(); assert G.trial_left_inr() == 445.0      # what a long video uses in another job meanwhile is not this film's
    _spend("SH1", 300); core.cost("story", "anthropic", 1, 100 / core.S("USD_INR", float), episode="SH1"); assert G.trial_left_inr() == pytest.approx(45, abs=0.05) and not G.monthly_cap_reached()
    assert G.makers_shut()                                        # no further picture or clip: what is left is for the looks at the finished film
    _spend("SH1", 46); assert G.monthly_cap_reached(); G.film_over(); assert not G.monthly_cap_reached() and G.trial_left_inr() is None; _spend("RE8", 900); assert G.trial_left_inr() is None

def test_what_an_earlier_try_of_the_same_story_cost_counts_and_a_trial_keeps_its_own_stop(setting):
    _spend("SHOLD", 200); core.flush_costs(); G.film_starts({"SHOLD"}); assert G.trial_left_inr() == pytest.approx(245, abs=0.05); G.film_over()
    setting("STORY_FILM_MAX_INR", "0"); G.film_starts(); assert G.trial_left_inr() is None
    setting("STORY_FILM_MAX_INR", "450"); setting("STORY_ON", "TRUE"); G.trial_starts(); most = G.trial_left_inr(); G.film_starts(); assert G.trial_left_inr() == most > 500; G.film_over(); assert G.trial_left_inr() == most

def test_a_film_the_judge_refused_leaves_the_next_one_its_whole_ceiling(quick, setting, monkeypatch):
    """24 Dec 2026, two simulated lives of 14 days: each refused film's second try was stopped by what the first one had cost, and its story was lost after that. A film that was made is paid and over; only what a STOPPED try cost counts, for
    its pictures are taken over. At most FIRST_TRIES films a story, so a story never costs more than twice the ceiling."""
    setting("STORY_FILM_MAX_INR", "2000"); seen = []; starts = G.film_starts; monkeypatch.setattr(G, "film_starts", lambda ids=(): seen.append(set(ids)) or starts(ids)); r = TR.go(); assert r["ok"]
    core.store().update("Specials", "id", r["id"], {"status": "FILE_HELD (film_verdict)"}); from whatifs import publicdoor as PD; PD._put(r["id"], "film_verdict", "fail", {}); _spend(r["id"], 1900); core.flush_costs(); n = len(seen); b = TR.go(now=TR.NOW + TR.H(30)); slate = lambda x: next(q["slate"] for q in core.store().rows("Specials") if q["id"] == x["id"])
    assert b["ok"] and slate(b) == slate(r) and not any(r["id"] in s for s in seen[n:]), (b, seen)
    from whatifs import storyrun as RUN, storyshort as ST
    core.store().append("Specials", [dict(ts=core.iso(TR.NOW), id="SHSTOP", kind="short", status="FAILED (time)", slate=slate(r))]); core.store().append(ST.TAB, [{"ts": core.iso(TR.NOW), "kind": "story", "id": slate(r)[len(ST.MARK):], "short_id": "SHSTOP", "json": "{}"}])
    assert RUN.stopped_tries(slate(r)[len(ST.MARK):], "SHNEW") == {"SHSTOP"} and ST.FIRST_TRIES == 2

def test_a_film_whose_pictures_would_break_its_ceiling_is_stopped_before_one_is_paid(quick, setting, monkeypatch):
    setting("STORY_FILM_MAX_INR", "2000"); seen = []; make = SP.make; monkeypatch.setattr(SP, "make", lambda *a: seen.append(G.trial_left_inr()) or make(*a)); assert TR.go()["ok"] and 1800 < seen[0] <= 1995 and G.trial_left_inr() is None
    setting("STORY_FILM_MAX_INR", "150"); n = len(quick); r = TR.go(now=TR.NOW + TR.H(24)); assert not r["ok"] and r["skipped"] == "film_money" and "ceiling" in r["why"] and "pictures" not in [d[0] for d in quick[n:]] and G.trial_left_inr() is None

def test_a_story_that_waited_twice_lets_the_others_go_first(quick, monkeypatch, setting):
    setting("STORY_FILM_MAX_INR", "0"); make = SP.make; monkeypatch.setattr(SP, "save", lambda *a, **k: None); title = lambda r: next(x["title"] for x in core.store().rows("Specials") if x["id"] == r["id"])
    monkeypatch.setattr(SP, "make", lambda *a: (_ for _ in ()).throw(SP.Held(f"{SH.WAITS}: its clips did not all come"))); names = [title(TR.go(now=TR.NOW + TR.H(24 * i))) for i in range(3)]
    assert names[0] == names[1] == first()["title"] and names[2] == first(1)["title"]
    monkeypatch.setattr(SP, "make", make); done = [title(TR.go(now=TR.NOW + TR.H(24 * i))) for i in range(3, 3 + len(ST.first_list()))]; assert first()["title"] in done      # it is made after them, never dropped


# ------------------------------------------------------------------ f. THE WRITER NEVER FALLS
from whatifs import models as M, storycold as COLD      # noqa: E402

def test_the_story_writer_asks_opus_and_no_smaller_model_and_no_other_maker(monkeypatch):
    tried = []
    def away(r, *a, **k): tried.append(r); raise RuntimeError("529 overloaded")
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_claude", away); monkeypatch.setattr(M, "_gemini", away); monkeypatch.setattr(M.time, "sleep", lambda s: None)
    for n in ("claude_allowed", "opus_allowed"): monkeypatch.setattr(G, n, lambda *a, **k: True)
    with pytest.raises(RuntimeError, match="story_writer"): M.ask("story_writer", "s", "p", episode="SHW")
    assert set(tried) == {"opus"}
    tried.clear(); monkeypatch.setattr(G, "opus_allowed", lambda *a, **k: False)
    with pytest.raises(RuntimeError, match="story_writer"): M.ask("story_writer", "s", "p", episode="SHW")
    assert tried == []; tried.clear()
    with pytest.raises(RuntimeError): M.ask("short_writer", "s", "p", episode="SHW")
    assert set(tried) - {"opus"}      # every other role keeps its chain

def test_when_the_writer_does_not_answer_a_ready_story_is_made_and_with_none_the_film_is_held(monkeypatch):
    monkeypatch.setattr(COLD, "plan", lambda *a, **k: {"left": True, "well": ""}); monkeypatch.setattr(COLD, "missed", lambda *a: []); monkeypatch.setattr(ST, "write", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("all models failed for story_writer: 529")))
    sc = ST.story("SHW"); assert sc["story"]["title"] == first()["title"] and any("did not answer" in n for n in sc["story_notes"])
    monkeypatch.setattr(ST, "first", lambda now=None: None)
    with pytest.raises(ST.Held, match="did not answer"): ST.story("SHX")
    monkeypatch.setattr(ST, "write", lambda *a, **k: (_ for _ in ()).throw(KeyError("a fault of ours")))
    with pytest.raises(KeyError): ST.story("SHY")      # a fault in the code is no silent writer

def test_fewer_than_three_ready_stories_are_filled_up_with_the_months_money_one_a_day(monkeypatch, setting):
    from whatifs import manage as MG
    from whatifs.org import finance as FIN
    from tests.test_story_write import raw
    setting("STORY_ON", "TRUE"); paid = []; one = ST.read(raw()); monkeypatch.setattr(FIN, "wide_run", lambda *a, **k: ("shut", "the credit has ended")); monkeypatch.setattr(ST, "write", lambda ep, *a, **k: paid.append(ep) or (dict(one, id=f"new-{len(paid)}", title=f"New {len(paid)}"), []))
    assert not ST.ahead_due(TR.NOW)                               # five wait: nothing is paid
    monkeypatch.setattr(ST, "first_list", lambda: []); assert ST.ready_n() == 0 and ST.ahead_due(TR.NOW)
    assert ST.write_ahead(TR.NOW)["written"] == 1 and len(paid) == 1 and not paid[0].startswith(FIN.WIDE_PREFIX); assert not ST.ahead_due(TR.NOW) and ST.write_ahead(TR.NOW)["written"] == 0      # one a day
    for i in (1, 2, 3): ST.write_ahead(TR.NOW + TR.H(24 * i))
    assert ST.ready_n() == 3 == len(paid)
    monkeypatch.setattr(ST, "ready_n", lambda now=None: 0); monkeypatch.setattr(MG, "paused", lambda: True); assert not ST.ahead_due(TR.NOW + TR.H(240)); monkeypatch.setattr(MG, "paused", lambda: False)
    monkeypatch.setattr(STR, "_pays", lambda *a: (False, "the month is full")); assert not ST.ahead_due(TR.NOW + TR.H(240))


# ------------------------------------------------------------------ f. A GRAVE FAULT COMES FIRST (SHOES, 24 Dec 2026: seven of seven clips had a fault at the first try, the plan's money held one second try, and two grave ones in a row held the film)
@pytest.fixture
def faulty(monkeypatch):
    """faulty.clips = {shot: [the kind of fault each try has, "" = none]}: what the look says of the clips; its pictures are whole."""
    from whatifs import models as M
    said = type("Said", (), {"clips": {}})()
    def look(system, prompt, images, episode=None, roles=None):
        if "tries of ONE person" in prompt: return {"best": 1}
        k = next((k for k in said.clips if "one clip" in prompt and ST.seen(ST.shots(said.st)[k - 1]).replace('"', "'") in prompt), 0); line = said.clips.get(k) or [""]; kind = line.pop(0) if len(line) > 1 else line[0]
        return TP.bad(kind) if kind else TP.fine()
    monkeypatch.setattr(M, "ask_vision", look); return said

def _tries(shop): return {k: sum(1 for _m, x in shop.clips if x == k) for _m, k in shop.clips}

def test_the_second_try_goes_to_the_grave_fault_and_not_to_the_small_one_before_it(shop, faulty):
    faulty.st = st = first(); film = ST.filmed(st); a, b = film[-2:]; faulty.clips = {**{k: ["scene"] for k in film[:-2]}, a: ["leg", ""], b: ["face", ""]}; r = shop(st)
    assert _tries(shop)[a] == _tries(shop)[b] == 2 and r["stood_in"] == [] and all(_tries(shop)[k] == 1 for k in film[2:-2])      # the small ones stand as they are when the plan's money is used

def test_grave_faults_past_the_plans_money_are_paid_out_of_the_films_own_ceiling_and_small_ones_never(shop, faulty, monkeypatch):
    from whatifs import governor as G
    faulty.st = st = first(); film = ST.filmed(st); faulty.clips = {k: ["leg", ""] for k in film}; left = [200.0]; monkeypatch.setattr(G, "trial_left_inr", lambda making=False: left[0])
    assert shop(st)["stood_in"] == [] and set(_tries(shop).values()) == {2}
    faulty.clips = {k: ["scene"] for k in film}; n = len(film); shop(dict(st, id="another"), 2); assert n < len(shop.clips) < 2 * n

def test_with_the_ceiling_used_up_a_film_with_two_grave_ones_side_by_side_is_held_and_its_whole_clips_are_kept(shop, faulty, monkeypatch):
    from whatifs import governor as G
    faulty.st = st = first(); film = ST.filmed(st); a = next(k for k in film if k > 1 and k + 1 in film); faulty.clips = {**{k: ["scene"] for k in film}, a: ["leg"], a + 1: ["face"]}; monkeypatch.setattr(G, "trial_left_inr", lambda making=False: 0.0)
    with pytest.raises(SP.Held, match="a fault stays"): shop(st)
    faulty.clips = {}; shop(st, 2); assert sorted(k for _m, k in shop.clips) == [a, a + 1] and shop.pics == []      # the next day only the two are bought

def test_a_grave_fault_is_asked_about_once_more_and_counts_only_when_it_is_so(shop, faulty, monkeypatch):
    """The first real film: seven of seven clips "had a fault", two of them held it. One look that is mistaken costs a clip or the film; a doubt, or no answer, leaves the fault standing."""
    from whatifs import models as M
    faulty.st = st = first(); a, b = ST.filmed(st)[-2:]; inner = M.ask_vision; asked = []; so = {"leg": False, "face": True}
    def look(system, prompt, images, episode=None, roles=None):
        if "Somebody says" not in prompt: return inner(system, prompt, images, episode, roles)
        asked.append(len(images)); return {"so": next(v for k, v in so.items() if k in prompt), "why": "the leg of the chair"}
    monkeypatch.setattr(M, "ask_vision", look); faulty.clips = {a: ["leg"], b: ["face", ""]}; r = shop(st)
    assert _tries(shop)[a] == 1 and _tries(shop)[b] == 2 and r["stood_in"] == [] and len(asked) == 2 and min(asked) >= 1
