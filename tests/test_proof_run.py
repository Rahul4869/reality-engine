"""The door of the five proofs (tools/proof_run.py): nothing but money rows under the proof's own name leaves, no seller is asked in the dry form, one stop over every order."""
import json, re
import pytest, requests
from tools import proof_run as PR
from whatifs import core, governor as G, outbook as OB

URL = "https://sheets.googleapis.com/v4/spreadsheets/"
TAB = {t: list(c) for t, c in core.TABS.items()}


@pytest.fixture
def net(monkeypatch):
    sent = []
    def send(self, method, url, **k):
        sent.append((method.upper(), url, k.get("json"))); r = requests.Response(); r.status_code = 200
        m = re.search(r"/values/(\w+)", url); tab = m[1] if m and m[1] in TAB else ""; body = {"values": [TAB[tab], ["x"] * len(TAB[tab])]} if tab else {"sheets": [{"properties": {"title": t, "sheetId": 1, "gridProperties": {"columnCount": 26}}} for t in TAB]}
        r._content = json.dumps(body).encode(); return r
    monkeypatch.setattr(requests.sessions.Session, "request", send); monkeypatch.setattr(core.SheetStore, "append", core.SheetStore.append)
    monkeypatch.setattr(core, "gheaders", lambda: {}); monkeypatch.setattr(core, "gmain_headers", lambda: {}); monkeypatch.setattr(core, "_store", core.SheetStore("SHEET")); monkeypatch.setattr(core, "SHEET_PER_MIN", 10 ** 6); PR.COUNT.update(refused=0, money_rows=0, stray=0, asked=0)
    return sent


def writes(sent): return [s for s in sent if s[0] != "GET"]


def test_every_other_write_to_the_sheet_is_held_back(net):
    PR.shut("deed", True); PR.named("deed", core.SheetStore); st = core.store(); tab = lambda t: TAB[t][0]
    does = [lambda: core.set_setting("PAUSED", "FALSE"), lambda: st.ensure_tabs(), lambda: st.fit_tabs(), lambda: st.widen("Ideas", 99)]
    for t in TAB:
        if t not in PR.TABS: does.append(lambda t=t: st.append(t, [{tab(t): "x"}]))
        does += [lambda t=t: st.replace(t, [{tab(t): "x"}]), lambda t=t: st.cut_top(t, 1, [])]
        if t != "Orders_Out": does += [lambda t=t: st.update(t, tab(t), "x", {TAB[t][-1]: "y"}), lambda t=t: st.update_many(t, tab(t), {"x": {TAB[t][-1]: "y"}}), lambda t=t: st.update_where(t, {tab(t): "x"}, {TAB[t][-1]: "y"})]
    missed = []
    for k, do in enumerate(does):
        n = PR.COUNT["refused"]
        try: do()
        except Exception: pass
        assert not writes(net), k
        if (k == 0 or k > 3) and PR.COUNT["refused"] == n: missed.append(k)
    assert not missed


@pytest.mark.parametrize("method,url", [("POST", "https://www.googleapis.com/upload/drive/v3/files"), ("DELETE", "https://www.googleapis.com/drive/v3/files/x"), ("POST", "https://www.googleapis.com/upload/youtube/v3/videos"), ("PUT", "https://www.googleapis.com/youtube/v3/videos"),
    ("POST", "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"), ("POST", "https://graph.facebook.com/v20.0/1/messages"), ("POST", "https://api.github.com/repos/a/b/issues"), ("GET", "https://example.com/"), ("POST", "https://queue.fal.run.example.com/x"), ("POST", "http://queue.fal.run/x")])
def test_no_post_no_upload_no_word_leaves(net, method, url):
    PR.shut("deed", True)
    with pytest.raises(PermissionError): requests.request(method, url)
    assert not net


def test_the_dry_form_asks_no_seller_and_the_paid_one_may(net):
    PR.shut("deed", False)
    for h in PR.SELLERS:
        with pytest.raises(PermissionError): requests.post(f"https://{h}/x")
    assert not net and PR.judge("POST", "https://queue.fal.run/x", None, True) == "go"


def test_a_money_row_stands_under_the_proofs_own_name(net):
    PR.shut("told", True); PR.named("told", core.SheetStore); core.cost("llm", "gemini", 1, .01, "FILM-7", role="telling_reader"); core.flush_costs()
    (m, url, body), = writes(net); row = dict(zip(TAB["Cost_Log"], body["values"][0]))
    assert url.startswith(URL + "SHEET/values/Cost_Log!A1:append") and row["episode_id"] == "TOLD-PROOF" and row["role"].startswith("proof:") and PR.COUNT["stray"] == 1


def test_an_order_is_written_and_closed(net):
    PR.shut("ear", True); PR.named("ear", core.SheetStore); cid = OB.write(9, "a voice", "fal", "EARPROOF"); OB.back(cid); core.flush_costs()
    TAB_ = [u for _m, u, _b in writes(net)]; assert cid and "Orders_Out!A1:append" in TAB_[0]


def test_one_stop_over_every_order(monkeypatch):
    monkeypatch.setattr(G, "fits", lambda inr: True); monkeypatch.setattr(core, "COST_TAPS", []); monkeypatch.setitem(G._OUT, "inr", 0.0); gone = PR.purse(15)
    assert G.fits(15) and not G.fits(15.1)
    core.COST_TAPS[0](9, "fal", "x"); assert gone["inr"] == 9 and G.fits(6) and not G.fits(7)
    with G.holding(4): assert G.fits(2) and not G.fits(3)


def test_the_books_of_the_five_are_added_up_without_films():
    assert PR.booked([{"episode_id": "EARPROOF|short", "inr": "3"}, {"episode_id": "EARPROOF", "inr": 2}, {"episode_id": "FILM-7", "inr": 99}, {"episode_id": "PROOF", "inr": 1, "basis": "summary"}]) == {"EARPROOF": 5.0}


def test_the_public_line_holds_figures_alone():
    said = PR.summary("listener", "a secret sentence\n1. untouched: yes; told anew would be nothing\n4. dull minute: NO; told anew would be [3], planted in {2}\n5. end told early: NO ANSWER\nuntouched 3 of 3, planted 1 of 3: NO VERDICT")
    assert said == ["1. untouched: yes", "4. dull minute: NO", "5. end told early: NO ANSWER", "untouched 3 of 3, planted 1 of 3: NO VERDICT"]
    row = lambda k, **r: f"{k} " + json.dumps(dict(dict(expect="no", planted="", read="", code=True, ok=False, deed="no", why="a secret"), **r))
    rows = "\n".join([row(1), row(2, ok=True, deed="weak"), row(3, planted="ring"), row(4, expect="pass", ok=True, deed="yes")]); said = PR.summary("deed", rows + "\nfaults caught 2 of 3, sound ones refused 0 of 1")
    assert said == ["2/3/0/1", "planted caught 1 of 1", "real caught 1 of 2", "sound refused 0 of 1", "weak refused 0 of 0"] and PR.summary("deed", rows + "\nNO VERDICT: nobody answered for [1]") == ["NO VERDICT"]
