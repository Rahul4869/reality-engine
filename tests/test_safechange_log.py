"""SAFECHANGE point 6 (22 Dec 2026): a change log he can read - one line a change on his page: the day, what, why, what it costs, and kept or went back. From the one book; no message."""
import json
from whatifs import changes as CH, core, dash as DS, drift as DR, steward as STW
from tests import safechange_kit as K
from tests.safechange_kit import T0, D, OLD, NEW, G
from tests.test_v12_owner_face import _render


def row(days, role, frm, to, why="a test", kind="switch", state="", inr="", closed=""):
    core.store().append("Model_Changes", [{"ts": core.iso(T0 + days * D), "role": role, "from": frm, "to": to, "why": why, "kind": kind, "detail": "", "state": state, "closed": closed, "inr": inr}])


def test_one_line_a_change_newest_first_in_plain_words(fresh_store):
    row(0, "opus", OLD, NEW, "its shadow test passed", state="went back", inr="0"); row(1, "opus", NEW, OLD, "the watch", kind="rollback"); row(2, "gem_pro", G + "a", G + "b", kind="candidate"); row(3, "gem_pro", "a", "b", kind="canary")
    row(20, "hero", "m/a", "m/b", "tested better", kind="", state="kept", inr="-340"); row(40, "SHORT_SHARE_S1", "10", "20", "more of what people watch", kind="lever", inr="120"); row(41, "gem_flash", "f1", "f2", inr="")
    L = CH.lines(T0 + 42 * D); assert [(x["at"][:10], x["how"]) for x in L] == [("2027-02-14", "on trial"), ("2027-02-13", "on trial"), ("2027-01-24", "kept"), ("2027-01-04", "went back")], L
    flash, lever, hero, opus = L
    assert opus["what"].startswith("The writer") and OLD in opus["what"] and NEW in opus["what"] and opus["cost"] == "no more money" and opus["why"] == "Its shadow test passed."
    assert hero["what"].startswith("The clip maker") and hero["cost"] == "about Rs 340 less a month" and "The second it changed" in lever["what"] and lever["cost"] == "about Rs 120 more a month" and flash["cost"] == "its cost was not counted"


def test_every_setting_of_a_short_and_every_role_has_a_plain_name():
    from whatifs.org import levers as LV
    for k in [k for k in LV.LEVERS if CH.reaches_a_short(k)] + list(STW.ROLE_SETTINGS) + ["opus", "sonnet", "haiku", "fable", "gem_pro", "gem_flash", "gem_image", "gem_tts"]: n = CH.name(k); assert n[0].isupper() and "_" not in n and n != k, k


def test_a_change_from_before_this_book_kept_its_own_end_is_kept(fresh_store):
    row(0, "opus", OLD, NEW); assert CH.lines(T0 + 5 * D)[0]["how"] == "on trial" and CH.lines(T0 + 60 * D)[0]["how"] == "kept"


def test_the_switches_themselves_write_what_they_cost(fresh_store, monkeypatch):
    K.tab(opus=OLD); monkeypatch.setattr(DR, "extra_month_inr", lambda role, cur, cand: 210.4); DR.switch_text("opus", NEW, "won outright"); assert K.changes("opus")[0]["inr"] == "210"
    core.set_setting("FAL_HERO_MODEL", "m/a"); core.set_setting("PRICE_KLING_USD", "0.42"); STW.switch("hero", {"id": "m/b", "usd": 0.30}, "tested better"); a = float(K.changes("hero")[-1]["inr"]); assert a < 0
    STW.switch("hero", {"id": "m/c", "usd": 0.60}, "the other one died"); b = float(K.changes("hero")[-1]["inr"]); assert b > -a > 0
    assert core.FOR_RUN == {} and core.S("PRICE_KLING_USD", float) == 0.60


def test_a_price_nobody_knows_never_stops_a_switch(fresh_store, monkeypatch):
    K.tab(opus=OLD); monkeypatch.setattr(DR, "extra_month_inr", lambda *a: (_ for _ in ()).throw(KeyError("no price"))); DR.switch_text("opus", NEW, "the old one died"); assert K.in_use("opus") == NEW and K.changes("opus")[0]["inr"] == ""


def test_his_page_shows_them_and_no_message_is_sent(fresh_store, tmp_path):
    row(0, "opus", OLD, NEW, "its <b>shadow</b> test passed", state="went back", inr="0"); s = json.loads(json.dumps(DS.build_snapshot())); assert s["changes"][0]["how"] == "went back" and K.cards() == []
    views = _render(s, tmp_path, "changes"); html = views["more"] + views["settled"]
    i = html.find("What the pipeline changed by itself"); part = html[i:i + 700]; assert i > 0 and "The writer" in part and "went back" in part and "No more money" in part and "<b>shadow</b>" not in html, part
    none = _render(dict(s, changes=[]), tmp_path, "nochanges"); assert "Nothing was changed by itself yet" in none["more"] + none["settled"]
