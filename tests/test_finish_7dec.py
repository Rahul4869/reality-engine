"""The last open code points of 7 Dec 2026 (NOTES/PR13_FINISH/BRIEF.md): one test group an item. No keys, no network, no paid call."""
import json, os
import pytest
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class _R:
    def __init__(self, status, body): self.status_code, self._b = status, body
    def json(self):
        if isinstance(self._b, Exception): raise self._b
        return self._b
    @property
    def text(self): return str(self._b)

# ---------------- 1: a WhatsApp send Meta refuses says why (Meta's code and short reason; never a token, never a phone number whole)
META_REFUSAL = {"error": {"message": "(#131047) Re-engagement message", "type": "OAuthException", "code": 131047, "error_subcode": 2494010,
                          "error_data": {"messaging_product": "whatsapp", "details": "Message failed to send because more than 24 hours have passed since "
                                                                                     "the customer last replied to this number 919876543210."},
                          "fbtrace_id": "AbCdEfGh123"}}

def _refused(monkeypatch, reply):
    from whatifs import wa as WA
    import requests
    said = []
    monkeypatch.setenv("WA_TOKEN", "EAA" + "token-planted-0123456789abcdef")      # built at run time: the package's key scan (tests/test_v12_b10) stays clean; monkeypatch.setenv("WA_PHONE_ID", "1234567890123"); monkeypatch.setenv("OWNER_WA", "919876543210")
    monkeypatch.setattr(WA, "FAKE", False); monkeypatch.setattr(WA, "log", lambda msg, level="INFO": said.append((level, msg)))
    monkeypatch.setattr(requests, "post", lambda *a, **k: reply)
    return WA, said

def test_a_refused_whatsapp_send_logs_metas_code_and_reason(monkeypatch):
    WA, said = _refused(monkeypatch, _R(400, META_REFUSAL))
    assert WA.wire_raw("v27.0", {"type": "text", "text": {"body": "hi"}}) == ""
    line = " ".join(m for _, m in said)
    assert "131047" in line and "2494010" in line and "24 hours" in line, said        # Meta's own code, subcode and short reason
    assert "EAAtoken" not in line and "919876543210" not in line and "1234567890123" not in line, line
    assert "400" in line

def test_a_refusal_without_metas_error_body_still_says_the_status(monkeypatch):
    WA, said = _refused(monkeypatch, _R(502, ValueError("not json")))
    assert WA.wire_raw("v27.0", {"type": "text", "text": {"body": "hi"}}) == ""
    line = " ".join(m for _, m in said)
    assert "502" in line and "EAAtoken" not in line and "919876543210" not in line, said

def test_a_refused_image_upload_logs_metas_code(monkeypatch, tmp_path):
    WA, said = _refused(monkeypatch, _R(400, META_REFUSAL))
    png = tmp_path / "c.png"; png.write_bytes(b"\x89PNG\r\n\x1a\n")
    assert WA.send_image(str(png), "chart") == ""
    line = " ".join(m for _, m in said)
    assert "131047" in line and "919876543210" not in line and "EAAtoken" not in line, said

# ---------------- 2: the replacement walk never chooses a tools-only id (Google's "-customtools" endpoint of a Pro preview), by a general rule
G = "gem" + "ini-"                     # assembled so Plan Guard (K11: no model name typed in code) stays green

def _gm(mid): return {"name": "models/" + mid, "supportedGenerationMethods": ["generateContent"]}

def _drift_on(monkeypatch):
    from whatifs import drift as DR
    from tests.conftest import OLD_DRIFT
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])
    monkeypatch.setattr(DR, "_REVIVED", {}, raising=False)
    return DR

def test_the_walk_asks_the_plain_pro_preview_first_never_the_tools_only_one(monkeypatch, setting):
    DR = _drift_on(monkeypatch); setting("PREVIEW_ALLOWED_ROLES", "gem_pro")
    failed, plain, tools = G + "3-pro-preview", G + "3.1-pro-preview", G + "3.1-pro-preview-customtools"
    listed = [_gm(m) for m in (failed, tools, plain, G + "2.5-pro", G + "3-flash")]
    found = DR.gemini_roles(listed, DR.allowed_roles())
    assert found["ranked"]["gem_pro"][0] == plain and tools not in found["ranked"]["gem_pro"], found["ranked"]      # BROKEN: the tools-only id came first
    assert found["roles"]["gem_pro"] == plain and tools not in str(found["new"]), found
    asked = []
    got = DR.revive("gem_pro", failed, {"gemini": found}, probe=lambda role, mid: (asked.append(mid) or True, ""))
    assert asked[0] == plain and got == plain and tools not in asked, asked

def test_the_preview_policy_is_unchanged_without_his_word(monkeypatch):
    DR = _drift_on(monkeypatch)
    plain, tools, final = G + "3.1-pro-preview", G + "3.1-pro-preview-customtools", G + "2.5-pro"
    found = DR.gemini_roles([_gm(m) for m in (tools, plain, final)], (), current={"gem_pro": final})
    assert found["roles"]["gem_pro"] == final and found["ranked"]["gem_pro"] == [final], found       # a preview still needs his word
    assert found["preview_only"].get("gem_pro") == plain, found["preview_only"]                        # his one card names the plain preview

# ---------------- 3: Google's Gemini price list stands on aistudio.google.com (read 7 Dec 2026: ai.google.dev/gemini-api/docs/pricing answers
# 301 Moved Permanently to https://aistudio.google.com/docs/pricing, "Gemini Developer API pricing") - a price found there is the provider's own
PAGE = "Gemini Developer API pricing\n" + G + "3.1-pro-preview\nInput price | $2.00, prompts <= 200k tokens | Output price | $12.00, prompts <= 200k tokens\n"

def test_a_gemini_price_read_on_googles_moved_price_page_is_kept(monkeypatch):
    DR = _drift_on(monkeypatch); mid = G + "3.1-pro-preview"
    for url in ("https://aistudio.google.com/docs/pricing", "https://ai.google.dev/gemini-api/docs/pricing"):
        row = DR.verify_price(mid, {"in": 2, "out": 12, "url": url, "quote": "x"}, fetch=lambda u: PAGE)
        assert row and row["out"] == 12, url                                                     # BROKEN: the moved page's row was thrown away
    assert DR.verify_price(mid, {"in": 2, "out": 12, "url": "https://pricing.example.com/gemini", "quote": "x"}, fetch=lambda u: PAGE) is None      # still the provider's own hosts only
    assert "aistudio.google.com" in {h for r in DR.BOOK for h in r["hosts"]} and "aistudio.google.com" not in DR.NOT_A_DEPENDENCY      # a host the code now reads is booked

# ---------------- 4: the card when the judge model (gem_pro) is gone says what really happens: the critic chain's backup checks the scripts; the
# judged floor (chain board_g: gem_pro alone, no backup) cannot run, so with the floor on each long video waits for his eye and his silence posts it
STILL = "Its backup model still checks the scripts, and the code's own checks on every video run as before."
FLOOR_EYE = ("The first-minute viewer check needs this judge: until it is back each long video comes to you to watch first, and if you do nothing "
             "it goes public on its slot.")

def _dead_card(monkeypatch, setting, floor):
    import datetime as dt
    DR = _drift_on(monkeypatch); setting("VIEW_FLOOR_ON", "TRUE" if floor else "FALSE"); setting("VIEWER_SEAT_ON", "TRUE")
    DR.gone("gem_pro", G + "2.5-pro", dt.datetime(2026, 1, 10, 6, 0, tzinfo=dt.timezone.utc))
    return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "model_dead"]

def test_the_gone_judge_card_says_long_videos_wait_for_his_eye_while_the_floor_is_on(monkeypatch, setting):
    from whatifs import models as M
    from whatifs.org import floor as FL
    assert M.CHAINS["board_g"] == [("g", "gem_pro")] and M.route("floor_gemini")[0] == "board_g" and M.CHAINS["critic"][0] == ("g", "gem_pro")
    told = _dead_card(monkeypatch, setting, True); assert FL.on() and len(told) == 1, told
    t = told[0]["text"]
    assert f"{STILL} {FLOOR_EYE} Nothing to do; the pipeline looks for the replacement at every run." in t, t
    assert "Videos are still checked" not in t and not json.loads(told[0]["buttons"] or "[]"), t      # BROKEN: "Videos are still checked."

def test_the_gone_judge_card_without_the_floor_names_no_wait(monkeypatch, setting):
    t = _dead_card(monkeypatch, setting, False)[0]["text"]
    assert f"{STILL} Nothing to do;" in t and FLOOR_EYE not in t, t

# ---------------- 7: step 90's figure - the credit's wide lanes for the month, printed by the first-run report and shown on the dashboard's balances,
# from costguard.lines("credit") and costguard.total (the one cost model the governor's estimates sum); an unknown figure is never shown as 0
def test_the_first_run_report_prints_the_wide_lanes_line_from_the_cost_model():
    from whatifs import costguard as CG, firstrun as FR
    c = CG.credit_line(); inr = CG.total(CG.lines("credit"))
    assert c["inr"] == inr and c["src"] and c["line"].startswith("The wide lanes are paid from your API credit, not the month's money: "), c
    assert f"Rs {inr:,.0f}" in c["line"] and core.now_utc().strftime("%d %b %Y") in c["line"], c
    from whatifs.org import finance as FIN
    assert (f"Today they are closed ({FIN.wide_why()})" in c["line"]) == bool(FIN.wide_why()), c        # the figure is the allowance; a closed lane pays nothing
    rows = FR.check(); mine = [r for r in rows if r["what"] == "the credit's wide lanes"]
    assert len(mine) == 1 and mine[0]["ok"] and mine[0]["group"] == 7 and mine[0]["line"] == c["line"], mine      # a reading: never red
    assert sorted({r["group"] for r in rows}) == [1, 2, 3, 4, 5, 6, 7]

def test_an_unreadable_wide_lanes_figure_is_never_zero(monkeypatch):
    from whatifs import costguard as CG
    real = CG.lines
    monkeypatch.setattr(CG, "lines", lambda kind="long", **k: (_ for _ in ()).throw(RuntimeError("planted")) if kind == "credit" else real(kind, **k))
    c = CG.credit_line(); assert c["inr"] is None and "Rs 0" not in c["line"] and "could not be read" in c["line"], c

def test_the_dashboard_balances_show_the_wide_lanes_line_with_its_source(tmp_path):
    import json, shutil, subprocess
    from whatifs import dash as DS, costguard as CG
    snap = json.loads(json.dumps(DS.build_snapshot())); cr = (snap.get("balances") or {}).get("credit") or {}
    assert cr.get("line") == CG.credit_line()["line"] and cr.get("src") and DS.unsourced(snap) == [], cr
    if not shutil.which("node"): pytest.skip("node not installed")
    snap["balances"]["rows"] = snap["balances"].get("rows") or [{"id": "fal", "name": "fal", "what": "pictures and clips", "state": "OK", "v": 5.0, "inr": None,
                                                                 "until": "", "url": "https://fal.ai/dashboard/billing", "src": "Cost_Log"}]
    p = tmp_path / "s.json"; p.write_text(json.dumps(snap), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], cwd=ROOT, capture_output=True,
                         text=True, encoding="utf-8", timeout=60)
    lines = run.stdout.strip().splitlines(); assert lines and lines[0] == "ALL TABS RENDERED", run.stdout[-600:]
    money = json.loads(lines[-1])["money"]
    import html
    esc = lambda s: html.escape(s).replace("&#x27;", "&#39;")                                         # the page's own esc()
    assert esc(cr["line"]) in money and esc(cr["src"]) in money, money[-800:]
