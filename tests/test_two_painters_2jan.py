"""THE CHEAPER PAINTER AT HALF PRICE, AND TWO PAINTERS IN ONE FILM (2 Jan 2027; cells PAINT_SHEET_KIND, PICTURE_HALF_PRICE_ON, PAINT_FINE_PAGES). One film is played from its voice to its last page on a clock of its own:
the orders leave, are out for so many hours, are read at a later visit, looked at, mended on one page. No key, no network: the sellers, the eye and the director are invented."""
import base64, collections, datetime as dt, io, re

import numpy as np
import pytest
from PIL import Image

from tests.test_flowplan_30dec import LINES, answer, film
from whatifs import comicfilm as CF, core, costguard as CG, flowplan as FP, governor as G, paintbuy as PB, paintfilm as PF, paintpage as PG, sellers as SL

START, GOOGLE = dt.datetime(2027, 1, 12, 6, tzinfo=dt.timezone.utc), "pic_google_wide2k"


class Rsp:
    def __init__(self, js, code=200): self._js, self.status_code, self.text = js, code, str(js)[:200]
    def json(self): return self._js


class Batches:
    """Google's half-price counter: an order is ready `hours` after it came (None = never)."""
    def __init__(self, hours): self.hours, self.now, self.out, self.cancelled = hours, START, {}, 0
    def post(self, url, headers=None, json=None, timeout=None, **k):
        if url.endswith(":cancel"):
            b = self.out[url.split("/v1beta/")[1][:-7]]; self.cancelled += 1; b["off"] = self.state(b) != "JOB_STATE_SUCCEEDED"; return Rsp({})
        req = json["batch"]["input_config"]["requests"]["requests"][0]; n = f"batches/b{len(self.out) + 1}"; self.out[n] = {"at": self.now, "key": req["metadata"]["key"], "n": len(self.out)}; return Rsp({"name": n})
    def state(self, b): return "JOB_STATE_CANCELLED" if b.get("off") else "JOB_STATE_SUCCEEDED" if self.hours is not None and self.now - b["at"] >= dt.timedelta(hours=self.hours) else "JOB_STATE_RUNNING"
    def get(self, url, headers=None, timeout=None, **k):
        name = url.split("/v1beta/")[1]; b = self.out[name]; st = self.state(b); out = {"name": name, "metadata": {"state": st}}
        if st == "JOB_STATE_SUCCEEDED":
            f = io.BytesIO(); Image.fromarray(np.random.default_rng(900 + b["n"]).integers(40, 215, (27, 48, 3), np.uint8)).resize((2752, 1536), Image.BICUBIC).save(f, "PNG")
            out["response"] = {"inlinedResponses": {"inlinedResponses": [{"metadata": {"key": b["key"]}, "response": {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": base64.b64encode(f.getvalue()).decode()}}]}}],
                                                                                                                    "usageMetadata": {"promptTokenCount": 500, "candidatesTokenCount": 1680, "thoughtsTokenCount": 200}}}]}}
        return Rsp(out)


@pytest.fixture
def play(tmp_path, monkeypatch, setting):
    def go(hours, mixed=False, dies=0, lines=LINES * 3):
        """-> (the film's paper, its paintings, the counter, what was bought at once, the hours it took, its visits)."""
        looks = []
        def eye(prompt):
            looks.append(prompt); n = int(m[1]) if (m := re.search(r"The (\d+) (?:pictures|fields) are the fields", prompt)) else 4; miss = len(looks) == 4      # two pictures of one page are broken: a mending page
            return {"ok": not miss, "fault": "field 1 and field 2 have a hand that melts" if miss else "", "faces": [[[.5, .4]]] * n, "wrong": [miss and k < 2 for k in range(n)], "deed": [True] * n, "missing": [""] * n}
        def ask(role, prompt, step="", **k): return answer(prompt)
        p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask, lines=lines, looks=eye); desk = Batches(hours)
        for k, x in {"PAINT_SHEET_KIND": GOOGLE, "PICTURE_HALF_PRICE_ON": "TRUE", "PAINT_FINE_PAGES": "TRUE" if mixed else "FALSE", "COMIC_FILM_MAX_INR": "1500", "FAL_BILL_ON": "FALSE"}.items(): setting(k, x)
        import requests
        from whatifs import samplekinds as SAMPLE, setfilm as SF, paintletters as LT
        for o, n, x in ((SL, "FAKE", False), (SL, "FIRST_FULL", False), (SL, "now_utc", lambda: desk.now), (SL, "door", lambda kind: (True, "")), (SAMPLE, "_key", lambda who: "none"), (requests, "post", desk.post), (requests, "get", desk.get),
                        (PB, "_enlarge", lambda *a, **k: None), (LT, "clean_sheet", lambda *a, **k: False)): monkeypatch.setattr(o, n, x)
        if dies:      # the job is killed just after its order left, before it could be written down that it did
            real = desk.post
            def post(url, **k):
                got = real(url, **k)
                if len(desk.out) == dies and not url.endswith(":cancel") and not getattr(desk, "died", 0): desk.died = 1; raise KeyboardInterrupt()
                return got
            monkeypatch.setattr(requests, "post", post); find = desk.get
            monkeypatch.setattr(requests, "get", lambda url, **k: Rsp({"batches": [{"name": n, "displayName": b["key"]} for n, b in desk.out.items()]}) if "batches?" in url else find(url, **k))
        for visit in range(1, 60):
            try: got = PF.prepare(p, script, v, wd); break
            except SL.PictureLater: pass
            except KeyboardInterrupt: continue
            desk.now += dt.timedelta(hours=CF.ORDER_REST_H); p["pic_waited_h"] = float(p.get("pic_waited_h") or 0) + CF.ORDER_REST_H      # as comicfilm._film counts a film's waits
        else: raise AssertionError("the film never came to its last page")
        return p, got["painted"], desk, bought, (desk.now - START).total_seconds() / 3600, visit
    return go


def paid(desk, bought):
    """{page: how often it was ordered, at half price or at once}"""
    half = collections.Counter(str(r["role"]) for r in core.store().rows("Text_Batches") if str(r.get("batch_id", "")).startswith("batches/")); return half, collections.Counter(b["file"] for b in bought)


# ------------------------------------------------------------------ one film, all its pages by the cheaper painter at half price
@pytest.mark.parametrize("hours, longest", [(1, 9), (11, 36), (24, 50)])
def test_every_page_is_ordered_once_at_half_price_and_the_film_comes_to_its_end(play, hours, longest):
    p, painted, desk, bought, took, visits = play(hours); pages = painted["sheets"]; half, full = paid(desk, bought)
    assert all(s.get("ready") and s["layout"] == "grid" for s in pages) and [s["id"] for s in pages if s.get("mends")] == ["mend_01"] and not p.get("painted_twice")
    home = [b for b in desk.out.values() if not b.get("off")]; assert len(home) + len(bought) == len(pages) == len(desk.out) + len(bought) - desk.cancelled and max(half.values()) == 1, (half, full, desk.cancelled)      # a page is paid once: what was called off is bought at once, never both
    assert hours >= 24 or not full; core.flush_costs(); rows = [r for r in core.store().rows("Cost_Log") if r["basis"] == "measured_batch"]; assert len(rows) == len(home) == len({r["cid"] for r in rows}) and took <= longest, (took, visits)
    print(f"PLAY google {hours}h: {len(pages)} pages, {len(home)} at half, {len(bought)} at once, {desk.cancelled} called off, {took:.0f} hours, {visits} visits")


@pytest.mark.parametrize("mixed", [False, True])
def test_orders_that_hang_for_ever_are_called_off_and_bought_at_once_and_the_film_goes_on(play, mixed):
    p, painted, desk, bought, took, visits = play(None, mixed); assert all(s.get("ready") for s in painted["sheets"]) and desk.cancelled == len(desk.out) and took <= 48, took
    assert len(bought) == len(painted["sheets"]) == len({b["file"] for b in bought}); print(f"PLAY hang mixed={mixed}: {len(desk.out)} called off, {took:.0f} hours, {visits} visits")


def test_a_job_killed_over_an_order_finds_it_again_and_never_orders_twice(play):
    _p, painted, desk, bought, _t, _v = play(1, dies=3); assert desk.died and len(desk.out) == len(painted["sheets"]) and not bought


# ------------------------------------------------------------------ two painters
def test_the_finer_painter_makes_the_pages_that_decide_and_the_other_all_others(play):
    p, painted, desk, bought, took, visits = play(1, mixed=True); by = {s["id"]: s for s in painted["sheets"]}; fine = {i for i, s in by.items() if s.get("hand") == "fine"}; wide = [i for i in by if i.startswith("flow_0")]
    assert {"flow_cast_1", wide[0], wide[1]} <= fine and len(fine - {"mend_01"}) <= 4 and painted["hands"] == sorted(fine - {"mend_01"}) and len(by) - len(fine) == len(desk.out)
    assert {b["file"] for b in bought} == {f"paint_flowfilm_{i}.png" for i in fine} and all(b["kind"].startswith(PB.FINE_KIND) for b in bought) and [b["kind"] for b in bought][1:3] == ["pic_gpt_wide_4x"] * 2
    assert all(s.get("ready") for s in by.values()) and not p.get("painted_twice"); print(f"PLAY mixed 1h: {len(by)} pages, {len(desk.out)} at half, {len(bought)} at once, {took:.0f} hours, {visits} visits")


def test_who_paints_a_page_is_written_once_and_the_cell_changed_later_changes_nothing_of_it(setting):
    setting("PAINT_SHEET_KIND", GOOGLE); setting("PAINT_FINE_PAGES", "TRUE"); S_ = [{"id": "flow_cast_1", "flow": "cast", "ready": True}] + [{"id": f"flow_0{k}", "flow": "wide", "layout": "grid"} for k in range(1, 7)]; paper = {"painted": {"sheets": S_}}
    assert PG.hands({"id": "X"}, paper, ["flow_02", "flow_05"]) and [s["id"] for s in S_ if s.get("hand")] == ["flow_01", "flow_02", "flow_05"] and not PG.hands({"id": "X"}, paper, ["flow_06"])      # what is home stays as it is
    setting("PAINT_FINE_PAGES", "FALSE"); assert PB.kind_of(S_[1]) == PB.FINE_KIND and PB.kind_of(S_[3]) == GOOGLE
    setting("PAINT_FINE_PAGES", "TRUE"); setting("PAINT_SHEET_KIND", PB.FINE_KIND); assert not PG.mixed() and not PG.hands({"id": "Y"}, {"painted": {"sheets": [dict(s) for s in S_[1:]]}})      # the finer painter for all: nothing to share out


# ------------------------------------------------------------------ the money: each page by its own painter
def test_each_page_is_reckoned_at_its_own_painters_price(setting, monkeypatch):
    setting("USD_INR", "118"); setting("PAINT_SHEETS_MAX", "20"); setting("PAINTED_ON", "TRUE"); setting("PAINT_FLOW_ON", "TRUE"); setting("MOVERS", "own"); setting("PAINT_PAGE_SAID", ""); setting("PICTURE_HALF_PRICE_ON", "TRUE"); monkeypatch.setattr(SL, "FIRST_FULL", False); got = {}
    from whatifs import storyrun as STR
    for name, kind, fine in (("fine", PB.FINE_KIND, "FALSE"), ("mixed", GOOGLE, "TRUE"), ("google", GOOGLE, "FALSE")):
        setting("PAINT_SHEET_KIND", kind); setting("PAINT_FINE_PAGES", fine); got[name] = (FP.pages_inr(94, .5), next(x for x in CG.paid_steps("long", half=True) if x["key"] == "painted_sheets"), G._fal_usd(CG.paid_steps("long")))
    look = float(STR.page_look_inr()); setting("PAINT_FINE_PAGES", "FALSE"); pages = len(PG.sizes(94, 4)) + 2; one = PB.sheet_inr()
    assert got["google"][0] == pytest.approx(pages * (one / 2 + look)) and got["google"][0] < got["mixed"][0] < got["fine"][0]      # the painting at half, its look never
    fine4, fine4x = PB.sheet_inr({"layout": "grid", "hand": "fine"}), PB.sheet_inr({"layout": "grid", "hand": "fine", "level": "xhigh"}); assert got["mixed"][0] == pytest.approx(pages * look + 3 * fine4 + 2 * fine4x + (pages - 5) * one / 2)
    assert got["google"][1]["usual_inr"] < got["mixed"][1]["usual_inr"] < got["fine"][1]["usual_inr"] and got["google"][1]["most_inr"] >= pages * (one / 2 + look) - 1 and got["google"][2] < got["mixed"][2]      # what fal is kept for
    assert PB.part({"layout": "grid", "hand": "fine"}, .5) == 1.0 and PB.part({"layout": "grid"}, .5) == .5
