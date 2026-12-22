"""YEARS K3 (22 Dec 2026): subjects for years. A what-if is a THING and a CHANGE; the same pair is never made twice, however it is worded; the writer sees every subject used, whole;
the families least made come first; a hit's thing comes back with another change; the moving feasts have their dates to 2035. Offline, planted days."""
import datetime as dt, json
import pytest
from whatifs import core, premise as PR, occasions as OC, shorts2 as SH, years as Y
from whatifs.data import FAMILIES
from tests.years_kit import DAYS, make, z, T


@pytest.fixture
def year(setting, monkeypatch):
    y = make(setting, monkeypatch); setting("PREMISE_BENCH_ON", "TRUE"); monkeypatch.setattr(SH, "launch_slate", lambda path=None: []); yield y; y.stop()

def bench(premise, thing="", change="", family="F01_body", status="READY", combined=8.5, i=None, added=None, **kw):
    n = i or f"B{len(core.store().rows('Premise_Bench')):05d}"
    core.store().append("Premise_Bench", [dict({"bench_id": n, "added": z(added or core.now_utc()), "status": status, "premise": premise, "headline": premise[:80], "family": family, "ptype": "body", "combined": combined,
                                                "criteria_json": "{}", "src": "original", "thing": thing, "change": change}, **kw)]); return n

def short(i, premise, made, v48=None):
    core.store().append("Specials", [{"id": i, "kind": "short", "premise": premise, "title": premise, "made": z(made), "ts": z(made), "status": "POSTED", "yt_id": f"y{i}", "format": "D"}])
    if v48 is not None: core.store().append("Monitor48", [{"yt_id": f"y{i}", "episode_id": i, "v48": v48}])

class Writer:
    """The bench writer and its two judges: `batches` of (premise, thing, change, family), one a call; what it was told is kept."""
    def __init__(self, mp, *batches):
        from whatifs import models as M
        self.batches, self.told, self.judged = list(batches), [], []
        real = M.ask
        def ask(role, system, prompt, **k):
            if k.get("fake_key") == "bench":
                self.told.append(str(system) + "\n" + str(prompt)); b = self.batches.pop(0) if self.batches else []
                return {"premises": [{"premise": p, "headline": "Your Body Just Changed Tonight", "family": f, "ptype": "body", "thing": t, "change": c} for p, t, c, f in b]}
            if k.get("fake_key") in ("premise_judge_claude", "premise_judge_gemini"): self.judged.append(str(prompt))
            return real(role, system, prompt, **k)
        mp.setattr(M, "ask", ask)


# ------------------------------------------------------------------ the key
def test_a_key_is_the_thing_and_its_change_lower_case_and_plural_folded():
    k = PR.subject_key
    assert k("Your Bones", "matter") == k("bone", "Matter") == "bone|matter" and k("the cherries", "size") == "cherry|size" and k("glass", "heat") == "glass|heat" and k("wolves", "many") == "wolf|many"
    assert k("bones", "turned to glass") == "" and k("", "size") == "" and k("a very long name of a thing", "size") == ""      # outside the list, empty, over three words: no key
    assert len(PR.CHANGES) == 16 and len(set(PR.CHANGES)) == 16


def test_code_reads_a_key_from_an_old_line_or_says_nothing():
    r = PR.read_key
    assert r("What if your bones turned to glass for 24 hours?") == "bone|matter" and r("What if the ocean vanished from Earth?") == "ocean|vanish" and r("What if gravity stopped for one second?") == "gravity|stop"
    assert r("What if you could hear every Wi-Fi signal?") == "wi-fi signal|sense" and r("What if a single ant were the size of New York?") == "ant|size" and r("What if trees became intelligent?") == "tree|alive"
    for no in ("Your first day on Mars", "What if you parachuted into a thundercloud?", "What if you started to drown in space?", "What if everything changed?", ""): assert r(no) == "", no


# ------------------------------------------------------------------ never twice
def test_the_same_thing_and_change_in_other_words_is_dropped_before_any_judge(year, monkeypatch):
    year.at("2027-06-10"); bench("What if your bones turned to glass?", "bones", "matter", status="USED")
    w = Writer(monkeypatch, [("What if your skeleton became glass overnight?", "bones", "matter", "F01_body"), ("What if your bones grew without stopping?", "bone", "size", "F01_body"), ("What if your tongue froze solid at noon today?", "tongue", "heat", "F01_body")])
    PR.refill_bench(force=True); ready = {r["premise"]: (r["thing"], r["change"]) for r in core.store().rows("Premise_Bench") if r["status"] == "READY"}
    assert ready == {"What if your bones grew without stopping?": ("bone", "size"), "What if your tongue froze solid at noon today?": ("tongue", "heat")}, ready
    assert w.judged and all("skeleton" not in j for j in w.judged)                                      # dropped free: no judge read it


def test_two_of_one_batch_with_one_key_are_one(year, monkeypatch):
    year.at("2027-06-10"); Writer(monkeypatch, [("What if your bones turned to glass?", "bones", "matter", "F01_body"), ("What if your skeleton became crystal overnight?", "bone", "matter", "F01_body")])
    PR.refill_bench(force=True); assert len(core.store().rows("Premise_Bench")) == 1


def test_a_made_shorts_line_gives_its_key_by_code_and_no_key_stays_under_the_word_check(year, monkeypatch):
    now = year.at("2027-06-10"); short("SH1", "What if your bones turned to glass for 24 hours?", now - dt.timedelta(days=200)); bench("What if you parachuted into a thundercloud over town?", status="USED")
    Writer(monkeypatch, [("What if your skeleton became glass overnight?", "bones", "matter", "F01_body"), ("What if you parachuted into a thundercloud near town?", "", "", "F06_nature"), ("What if sound turned solid at noon?", "", "no such change", "F04_senses")])
    PR.refill_bench(force=True); assert [r["premise"] for r in core.store().rows("Premise_Bench") if r["status"] == "READY"] == ["What if sound turned solid at noon?"]


def test_a_bench_row_whose_pair_was_made_is_passed_over_and_leaves_the_bench(year, monkeypatch):
    now = year.at("2027-06-10"); short("SH1", "What if your bones turned to glass for 24 hours?", now - dt.timedelta(days=30))
    bench("What if your skeleton became glass overnight?", "bones", "matter", combined=9.5, i="BX"); bench("What if your tongue froze?", "tongue", "heat", combined=8.0, i="BY")
    assert SH.pick_topic(now=now, fmt="D")["bench_id"] == "BY"
    bench("What if his own bones turned to glass?", "bones", "matter", i="BZ", src="owner", source="owner_input|7"); assert SH.pick_topic(now=now, fmt="D")["bench_id"] == "BZ"      # what he sends is made
    monkeypatch.setattr(PR, "_bench_make", lambda *a, **k: None); PR.refill_bench()
    by = {r["bench_id"]: r["status"] for r in core.store().rows("Premise_Bench")}; assert by == {"BX": "REPEAT", "BY": "READY", "BZ": "READY"}, by      # so the count of ready rows is true and the refill comes in time


def test_the_switch_gives_the_old_way_back(year, monkeypatch, setting):
    now = year.at("2027-06-10"); setting("SUBJECT_KEY_ON", "FALSE"); short("SH1", "What if your bones turned to glass for 24 hours?", now - dt.timedelta(days=30)); bench("What if your skeleton became glass overnight?", "bones", "matter", i="BX")
    assert SH.pick_topic(now=now, fmt="D")["bench_id"] == "BX"


# ------------------------------------------------------------------ what the writer is told
def test_four_hundred_used_subjects_all_stand_in_the_avoid_text(year, monkeypatch):
    now = year.at("2028-02-29"); fams = list(FAMILIES)
    core.store().append("Premise_Bench", [{"bench_id": f"B{i}", "added": z(now - dt.timedelta(days=60 + i)), "status": "USED", "premise": f"What if thing{i} changed at noon number {i}?", "family": fams[i % 12], "thing": f"thing{i}", "change": PR.CHANGES[i % 16]} for i in range(400)])
    w = Writer(monkeypatch, []); PR.refill_bench(force=True); t = w.told[0]
    assert all(f"thing{i} ({PR.CHANGES[i % 16]})" in t for i in range(400)) and len(PR.subjects_text(fams[:2])) <= PR.SUBJECTS_MAX
    core.store().append("Premise_Bench", [{"bench_id": f"C{i}", "added": z(now), "status": "USED", "premise": f"What if object{i} changed?", "family": fams[i % 12], "thing": f"object{i}", "change": "size"} for i in range(1500)])
    s = PR.subjects_text(fams[3:5]); assert len(s) <= PR.SUBJECTS_MAX and all(f"object{i} (size)" in s for i in range(1500) if fams[i % 12] in fams[3:5])      # three years: the asked families whole, the others while there is room


def test_the_refill_asks_first_for_the_two_families_least_made_in_ninety_days(year, monkeypatch):
    now = year.at("2027-06-10"); fams = list(FAMILIES)
    for i, f in enumerate(fams):
        for n in range(0 if f in ("F07_places", "F10_food") else 2): p = f"What if place {i} number {n} moved?"; bench(p, f"t{i}{n}", "size", f, "USED"); short(f"SH{i}{n}", p, now - dt.timedelta(days=20))
    p = "What if coffee vanished?"; bench(p, "coffee", "vanish", "F10_food", "USED"); short("SHold", p, now - dt.timedelta(days=120))                             # older than 90 days: not counted
    assert set(PR.least_made(now)) == {"F07_places", "F10_food"}; w = Writer(monkeypatch, []); PR.refill_bench(force=True)
    assert "at least half of them from these two families" in w.told[0] and "F07_places" in w.told[0].split("at least half of them from these two families")[1][:60]


def test_the_writer_is_asked_for_the_two_fields(): 
    from whatifs import prompts as P
    assert '"thing":' in P.PREMISE_BANK and '"change":' in P.PREMISE_BANK and all(c in P.PREMISE_BANK for c in PR.CHANGES)


# ------------------------------------------------------------------ a hit's thing comes back
def test_a_hits_thing_comes_back_after_ninety_days_with_another_change_and_goes_first(year, monkeypatch):
    now = year.at("2027-12-31"); short("SH1", "What if your bones turned to glass?", now - dt.timedelta(days=91), v48=2400); short("SH2", "What if trees became intelligent?", now - dt.timedelta(days=91), v48=700); short("SH3", "What if the ocean vanished?", now - dt.timedelta(days=60), v48=9000)
    assert PR.back_things(now) == {"bone"}
    bench("What if trees screamed when hurt?", "trees", "sense", "F06_nature", combined=8.9, i="B1"); bench("What if your bones doubled in size?", "bones", "size", combined=8.7, i="B2"); bench("What if your bones weighed nothing at all?", "bones", "gravity", combined=5.0, i="B3")
    assert SH.pick_topic(now=now, fmt="D")["bench_id"] == "B2"                                            # inside the judges' band of the best; B3 is far under it and keeps its place
    w = Writer(monkeypatch, []); PR.refill_bench(force=True); assert "due back with a NEW change: bone" in w.told[0]


# ------------------------------------------------------------------ years: the writer returns year one; the bench runs empty
def test_year_two_the_writer_pitches_year_one_again_and_nothing_is_made_twice(year, monkeypatch):
    now = year.at("2028-02-29"); fams = list(FAMILIES); old = [(f"What if thing{i} turned another way?", f"thing{i}", PR.CHANGES[i % 16], fams[i % 12]) for i in range(600)]
    core.store().append("Premise_Bench", [{"bench_id": f"B{i}", "added": z(now - dt.timedelta(days=400)), "status": "USED", "premise": p, "family": f, "thing": t, "change": c} for i, (p, t, c, f) in enumerate(old)])
    again = [(f"Would you survive if a {t} did its trick once more today {i}?", t + "s", c, f) for i, (p, t, c, f) in enumerate(old[:6])]
    new = [(f"What if {t} {w}?", t, c, "F06_nature") for t, w, c in (("lightning", "stood still over your house", "stop"), ("snow", "burned your open hand", "heat"), ("rivers", "ran uphill past your door", "reverse"), ("sand", "swallowed sound around you", "sense"))]
    w = Writer(monkeypatch, again + new, again, [("What if echoes answered back first?", "echoes", "time", "F04_senses")])
    assert PR.refill_bench() == 4 and PR.refill_bench() == 0 and PR.refill_bench() == 1                      # a refill of repeats only fills nothing and pays no judge; the next one fills
    keys = [PR.key_of(r) for r in core.store().rows("Premise_Bench")]; assert len(keys) == len(set(keys)) == 605


# ------------------------------------------------------------------ the moving feasts
def test_every_year_to_2035_has_its_moving_feasts(year, setting):
    year.at("2027-01-05"); lunar = [k for k, (_n, rule, _b) in OC.OCCASIONS.items() if rule == "lunar"]
    for y in range(2027, 2036): d = OC.dates_for_year(y); assert all(k in d and d[k].year == y for k in lunar), y
    assert OC.dates_for_year(2029)["diwali"] == dt.date(2029, 11, 5) and OC.dates_for_year(2028)["lunar_new_year"] == dt.date(2028, 1, 26) and OC.missing(2029) == []
    setting("OCCASION_DATES", '{"diwali": {"2029": "2029-11-06"}}'); assert OC.dates_for_year(2029)["diwali"] == dt.date(2029, 11, 6)      # what stands in his cell wins


def test_the_yearly_paid_look_for_dates_is_not_made_while_the_table_holds_them(year, monkeypatch):
    from whatifs import models as M
    year.at("2028-12-05"); monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("a paid call for dates that are known")); assert OC.refresh_lunar_dates() is False


def test_a_year_without_dates_is_said_in_january_only(year):
    assert OC.missing(2036) == ["Diwali", "Holi", "Eid al-Fitr", "Lunar New Year"]
    now = year.at("2036-01-09"); assert "No date is known this year for Diwali, Holi, Eid al-Fitr and Lunar New Year, so nothing is planned for them." in Y.line_keep(now)
    now = year.at("2036-02-09"); assert "No date is known" not in Y.line_keep(now)
    now = year.at("2029-01-09"); assert "No date is known" not in Y.line_keep(now)
