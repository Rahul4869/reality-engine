"""JOB K38d: the pocket never falls to zero, the long films have the free dollars first, films never leave the plan in pairs, and the January page counts the plan that runs. See docs/CURRENT/SYSTEM.md."""
import json, re
import cv2, numpy as np, pytest
from whatifs import comicfilm as CF, core, costguard as CG, governor as G, models as M, paintalive as PA, setfilm as SF
from tests.test_k23_month_money import JAN1, jan, january_cells, machine, pay      # jan is a fixture


def test_the_pocket_never_falls_to_zero_after_an_idle_month(jan, setting, monkeypatch):
    setting("RING_FENCE_ON", "TRUE")
    assert G.maint_inr() == G.MAINT_FLOOR_INR == 100      # nothing was spent on builds or overhead last month
    M._ring_fence("brief")      # a role with no cap of its own is not refused
    setting("BUDGET_MAINT_RESERVE_INR", "60")
    assert G.maint_inr() == 60      # never past its cell


def paid_for(k, usd, inr=0.0):
    fid = f"SC{k}"; core.store().append(CF.ST.TAB, [{"ts": core.iso(JAN1), "kind": CF.PAPER, "id": fid, "short_id": "", "json": json.dumps({"id": fid, "machine_share_inr": 115.0})}])
    if inr: pay(fid, inr, JAN1, provider="modal", item="rented_machine")
    return fid


def test_a_films_stop_counts_its_even_share_of_the_paid_machine_whatever_its_place_in_the_month(jan):
    core.set_setting("COMIC_FILM_MAX_INR", "1500")
    for k in range(1, 5): paid_for(k, 0.0); pay(f"SC{k}", 1000.0, JAN1)      # K38e: earlier films had the free dollars and left their shares and room
    fid = paid_for(8, 4.3, 506.0); pay(fid, 1000.0, JAN1)
    assert CF._had(fid) == pytest.approx(1000.0 + 115.0)      # the rest is what the earlier ones left: the books still hold all of it
    assert sum(float(r["inr"]) for r in core.store().rows("Cost_Log") if r.get("episode_id") == fid) == pytest.approx(1506.0)
    assert CF._had(paid_for(9, 0.0)) == 0


@pytest.mark.parametrize("price", [1384.0])
def test_films_never_leave_the_plan_in_pairs(jan, setting, monkeypatch, price):
    """Before: the films past the free dollars each paid the whole machine, so Rs 34 more on a film took two of them out at once."""
    january_cells(setting); setting("FREE_MOTION_USD_MONTH", "30"); setting("COMIC_FILM_MAX_INR", "1500"); monkeypatch.setattr(PA, "_stop_for_moving", lambda: 1500.0)
    counts = []
    for bare in range(900, 1521, 2):
        monkeypatch.setattr(PA, "bare_film_inr", lambda b=bare: float(b))
        counts.append(next((n for n in range(9, 0, -1) if PA.stop_holds(n, price)), 0))
    assert counts[0] == 9 and all(0 <= a - b <= 1 for a, b in zip(counts, counts[1:]) if b) and counts == sorted(counts, reverse=True), sorted(set(counts))


def test_a_short_asks_no_clip_of_its_own_while_a_long_film_needs_the_free_dollars(jan, setting, monkeypatch):
    january_cells(setting); setting("FREE_MOTION_USD_MONTH", "30")
    assert G.long_kept(JAN1) >= 7 and PA.spare_usd() == PA.SHORT_USD      # 1 Jan 2027: a film and its first Short are one: what the Short takes, the month's rupees buy back in scenes, and every film keeps its whole price
    with monkeypatch.context() as m: m.setattr(PA, "bare_film_inr", lambda: PA._stop_for_moving()); m.setattr(G, "long_price", lambda *a, **k: PA._stop_for_moving()); m.setattr(G, "long_kept", lambda now=None, **k: 10); assert PA.spare_usd() == 0      # no film's own stop holds the scenes bought back
    with monkeypatch.context() as m: m.setattr(G, "production_room_inr", lambda *a, **k: 0.0); m.setattr(G, "long_kept", lambda now=None, **k: 10); assert PA.spare_usd() == 0      # nor are they bought where the month has no rupee left for them
    machine(0.0); monkeypatch.setattr(G, "long_kept", lambda now=None, **k: 2)
    assert PA.spare_usd() == pytest.approx(PA.month_usd_left()[1] - 2 * PA.FILM_USD)      # what no film of the month needs, paid dollars too (K38e: Shorts move by the machine)


def test_a_short_moves_by_the_scenes_its_film_already_moves(jan, tmp_path):
    (tmp_path / "fields").mkdir()
    for name in ("clip.mp4", "still.png"): (tmp_path / "fields" / name).write_bytes(b"x")
    wide = {"w": 1920, "h": 1080, "fps": 30, "secs": 4.0, "layers": [{"pic": "fields/a.png", "flow": "s1", "fields": []}], "cam": {"push": [1, 1]}}
    up = dict(wide, w=1080, h=1920, layers=[{"pic": "fields/u.png", "flow": "u1", "fields": []}], at=0)
    script = {"painted": {"plans": [wide], "shots": [{"flow": {"who": []}}], "alive": {"views": {PA.name_of(wide): {"pic": "fields/clip.mp4", "still": "fields/still.png", "secs": 4.0, "head": 0.0}}}}}
    got = PA.lent([up], script, str(tmp_path))
    assert list(got) == [PA.name_of(up)] and got[PA.name_of(up)]["lent"]
    ups = [up]; assert PA.lay(ups, {"pics": {}, "views": got}) == 1 and ups[0]["layers"][0]["film"]["pic"] == "fields/clip.mp4"


def test_the_january_page_counts_the_films_the_plan_really_runs(setting):
    from tools import gen_docs as GEN
    setting("SCRIPT_SUPERVISOR_ON", "TRUE")      # K52: the page as it ships, the script supervisor in the film's price (up to Rs 1,475, his order)
    text = GEN.render_month_money(); month = text.split("## A month: ")[1].split("## What gives way")[0]
    n = int(month.split(" long films")[0]); price = float(re.search(r"moving film costs \(Rs ([0-9,]+) each\)", month)[1].replace(",", ""))
    left = float(re.search(r"\| left under the top \| \| (-?[0-9,.]+) \|", month)[1].replace(",", ""))
    assert 1300 <= price <= 1480 and left >= 0 and n == 8 and "| 14,750 |" in month, month      # K38e: 8 with the stranger's look in the price; 1,480 with the script supervisor (his rule of 31 Dec), the stop of 1,500 unchanged


def test_a_film_told_twice_with_everything_on_still_fits_its_stop_and_is_finished(setting, monkeypatch):
    """A telling far off its length is told once more; with Rs 1,500 and everything on, that second telling and its voices still fit (what is optional gives way, the film goes on)."""
    from whatifs import paintplan as PP
    for k, v in (("COMIC_FILM_MAX_INR", "1500"), ("PAINTED_ON", "TRUE"), ("PAINT_FLOW_ON", "TRUE"), ("PAINT_SHEET_KIND", "pic_gpt_wide"), ("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("USD_INR", "118.9")): setting(k, v)
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "F", "item": "llm", "provider": "anthropic", "inr": CF.writing_inr() + CF.voice_inr(510.0), "basis": "logged"}]); core._base["v"] = None
    assert CF._retell_fits({"id": "F", "seconds": 510.0, "flags": {}, "step": "spoken", "plan": {}, "ahead": True})
