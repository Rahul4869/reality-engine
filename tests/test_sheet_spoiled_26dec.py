"""Sheet corruption tests for all 17 findings + held case on core.SheetStore (commit e68df924)."""
import copy, datetime as dt, re
import pytest
from whatifs import core, governor as G, manage as MG, notify as NT, outbook as OB, owner_view as OV, publish as PUB, release as REL


class FakeGoogleSheet(core.SheetStore):
    """In-memory Google Sheet behind core.SheetStore."""
    def __init__(self):
        self.id = "SIM"
        self.v = {t: [list(cols)] for t, cols in core.TABS.items()}
        self.w = {t: core.grid_columns(len(cols)) for t, cols in core.TABS.items()}
        self.on_write = None
        self.calls = []

    def _col_idx(self, col_letters):
        n = 0
        for ch in col_letters:
            n = n * 26 + (ord(ch) - 64)
        return n - 1

    def _req(self, method, url, **kw):
        self.calls.append((method, url, kw))
        if method != "GET":
            self._forget(url)
        if "fields=sheets.properties" in url:
            return {"sheets": [{"properties": {"title": t, "sheetId": i, "gridProperties": {"columnCount": self.w.get(t, 32)}}} for i, t in enumerate(self.v)]}
        if "/values:batchGet" in url:
            out = []
            for rng in (kw.get("params") or {}).get("ranges", []):
                t = rng.split("!")[0].strip("'")
                if t not in self.v:
                    raise RuntimeError(f"Sheets 400: Unable to parse range: {t}")
                out.append({"values": copy.deepcopy(self.v[t][:1] if "!1:1" in rng else self.v[t])})
            return {"valueRanges": out}
        if "/values:batchUpdate" in url:
            fired = set()
            for item in (kw.get("json") or {}).get("data", []):
                m = re.match(r"^([^!]+)!([A-Z]+)(\d+)$", item["range"])
                t, col, row_n = m.group(1).strip("'"), self._col_idx(m.group(2)), int(m.group(3))
                if self.on_write and (t, row_n) not in fired:
                    fired.add((t, row_n))
                    self.on_write(t, row_n)
                if t not in self.v:
                    raise RuntimeError(f"Sheets 400: Unable to parse range: {t}")
                while len(self.v[t]) < row_n:
                    self.v[t].append([])
                while len(self.v[t][row_n - 1]) <= col:
                    self.v[t][row_n - 1].append("")
                self.v[t][row_n - 1][col] = item["values"][0][0]
            return {}
        if url.endswith(":batchUpdate"):
            return {}
        m = re.match(r".*/values/([^!?:]+)(.*)", url)
        tab, rest = m.group(1).strip("'"), m.group(2)
        if tab not in self.v:
            raise RuntimeError(f"Sheets 400: Unable to parse range: {tab}")
        if method == "GET":
            rows = self.v[tab][:1] if rest.startswith("!1:1") else self.v[tab]
            return {"values": copy.deepcopy(rows)}
        if ":clear" in rest:
            del self.v[tab][1:]
            return {}
        vals = kw["json"]["values"]
        if ":append" in rest:
            self.v[tab].extend(copy.deepcopy(vals))
            return {}
        row_n = int(re.match(r"!A(\d+)", rest).group(1))
        if self.on_write:
            self.on_write(tab, row_n)
        while len(self.v[tab]) < row_n - 1 + len(vals):
            self.v[tab].append([])
        self.v[tab][row_n - 1:row_n - 1 + len(vals)] = copy.deepcopy(vals)
        return {}


@pytest.fixture
def gsheet(monkeypatch):
    sh = FakeGoogleSheet()
    monkeypatch.setattr(core, "_store", sh)
    core._settings_cache = None
    core._base["v"] = None
    core._session.clear()
    core._cost_buf.clear()
    OB.forget()
    return sh


def _add(sh, tab, **fields):
    hdr = sh.v[tab][0]
    sh.v[tab].append([str(fields.get(c, "")) for c in hdr])


# --- Finding 1 (Case 9): two runs writing the same row at once ---
def test_finding1_concurrent_update_and_update_where_use_batch_update(gsheet):
    _add(gsheet, "Release_Sheet", ts=core.iso(), id="SH1", platform="youtube", state="QUEUED", native_id="", checked="")
    injected = [False]
    def run_a_wins_first(tab, row_n):
        if tab == "Release_Sheet" and not injected[0]:
            injected[0] = True
            hdr = gsheet.v[tab][0]
            gsheet.v[tab][row_n - 1][hdr.index("native_id")] = "YT999"
            gsheet.v[tab][row_n - 1][hdr.index("state")] = "DONE"
    gsheet.on_write = run_a_wins_first
    core.store().update_where("Release_Sheet", {"id": "SH1", "platform": "youtube"}, {"checked": core.iso()})
    row = core.store().rows("Release_Sheet")[0]
    assert row["native_id"] == "YT999" and row["state"] == "DONE"
    writes = [(m, u, kw) for m, u, kw in gsheet.calls if m != "GET"]
    assert len(writes) == 1 and writes[0][0] == "POST" and writes[0][1].endswith("/values:batchUpdate")
    assert len(writes[0][2]["json"]["data"]) == 1


# --- Finding 2 (Case 2a, 2b + missing header column): a column moved or missing ---
def test_finding2a_moved_column_in_upload_hashes(gsheet):
    hdr = gsheet.v[PUB.LEDGER][0]
    i_yt, i_sha = hdr.index("yt_id"), hdr.index("file_sha")
    hdr[i_yt], hdr[i_sha] = hdr[i_sha], hdr[i_yt]
    PUB._ledger_add("YT123", "short", "deadbeef", "cafebabe")
    core.store().update(PUB.LEDGER, "yt_id", "YT123", {"public_at": core.iso()})
    with pytest.raises(PUB.ReUpload):
        PUB._published("deadbeef", "")


def test_finding2b_moved_column_in_cost_log(gsheet):
    hdr = gsheet.v["Cost_Log"][0]
    i_ts, i_ep = hdr.index("ts"), hdr.index("episode_id")
    hdr[i_ts], hdr[i_ep] = hdr[i_ep], hdr[i_ts]
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "EP1", "item": "clip", "provider": "fal", "inr": "1200", "cid": "c1"}])
    core._base["v"] = None
    assert core.month_spend() == 1200.0


def test_finding2c_missing_column_added_at_end_on_append_and_replace(gsheet):
    gsheet.v["Upload_Hashes"][0].remove("file_sha")
    core.store().append("Upload_Hashes", [{"ts": core.iso(), "yt_id": "YT1", "kind": "short", "file_sha": "sha1", "script_sha": "sc1", "public_at": ""}])
    assert gsheet.v["Upload_Hashes"][0][-1] == "file_sha"
    assert core.store().rows("Upload_Hashes")[0]["file_sha"] == "sha1"
    gsheet.v["Upload_Hashes"][0].remove("script_sha")
    gsheet._forget("")
    core.store().replace("Upload_Hashes", [{"ts": core.iso(), "yt_id": "YT2", "kind": "short", "file_sha": "sha2", "script_sha": "sc2", "public_at": ""}])
    assert gsheet.v["Upload_Hashes"][0][-1] == "script_sha"
    assert core.store().rows("Upload_Hashes")[0]["script_sha"] == "sc2"


# --- Finding 3 (Case 2c): Cost_Log inr column renamed or gone ---
def test_finding3_renamed_inr_column_in_cost_log_closes_spend_doors(gsheet):
    hdr = gsheet.v["Cost_Log"][0]
    hdr[hdr.index("inr")] = "rupees"
    _add(gsheet, "Cost_Log", ts=core.iso(), episode_id="EP1", item="clip", provider="fal", rupees="4500", cid="c1")
    core._base["v"] = None
    assert core.unread_costs() > 0 and G.remaining_inr() == 0.0


# --- Finding 4 (Case 7a): TRUE typed as yes in Localizations.ok ---
def test_finding4_yes_in_localizations_ok_does_not_pay_twice(gsheet, monkeypatch):
    from whatifs import hours as HR
    _add(gsheet, "Settings", key="SHORT_LOCALIZE_ON", value="TRUE")
    _add(gsheet, "Settings", key="LOCALIZE_AFTER_HIT_ON", value="FALSE")
    _add(gsheet, "Localizations", ts=core.iso(), episode_id="SH1", yt_id="YT1", langs="es", ok="yes")
    core._settings_cache = None
    paid = []
    monkeypatch.setattr(HR, "waits", lambda: False)
    monkeypatch.setattr(HR, "short_langs", lambda sid=None: ["es"])
    monkeypatch.setattr(HR, "translate", lambda t, d, l: paid.append((t, l)) or {"es": {"title": "t", "description": "d"}})
    monkeypatch.setattr(HR, "apply", lambda vid, loc: True)
    REL._translations("YT1", {"id": "SH1"}, {"title": "Hi", "description": "Desc", "localizations": {"es": {"title": "t"}}}, core.now_utc(), False)
    assert paid == []


# --- Finding 5 (Case 5a): Cost_Log.ts typed as 26-12-2026 or as text ---
def test_finding5a_date_dd_mm_yyyy_in_cost_log(gsheet):
    today = core.now_utc().strftime("%d-%m-%Y")
    _add(gsheet, "Cost_Log", ts=today, episode_id="EP1", item="clip", provider="fal", inr="1500", cid="c1")
    core._base["v"] = None
    assert core.month_spend() == 1500.0 and OV.money()["month_spend"] == 1500


def test_finding5b_a_cost_whose_date_cannot_be_read_counts_as_spent_this_month(gsheet):
    """Never less than the truth, and no door shut for weeks over one cell; its sum unreadable too = nobody knows: shut."""
    _add(gsheet, "Cost_Log", ts="not a date", episode_id="EP1", item="clip", provider="fal", inr="1500", cid="c1")
    core._base["v"] = None
    assert core.unread_costs() == 0 and core.month_spend() == 1500.0 and G.remaining_inr() > 0


def test_finding5b_neither_its_date_nor_its_sum_can_be_read_shuts_the_doors(gsheet):      # a test of its own: the store keeps a tab it has read
    _add(gsheet, "Cost_Log", ts="not a date", episode_id="EP1", item="clip", provider="fal", inr="#REF!", cid="c2")
    core._base["v"] = None
    assert core.unread_costs() == 1 and G.remaining_inr() == 0.0


@pytest.mark.parametrize("when", ["note to me", "", "today"])
def test_a_note_typed_into_cost_log_holds_nothing_back_and_is_named_once_with_its_row(gsheet, monkeypatch, when):
    from whatifs import dash as DS, unwatched as UNW
    monkeypatch.setattr(DS, "_kv", lambda: None)
    _add(gsheet, "Cost_Log", ts=core.iso(), episode_id="EP1", item="clip", provider="fal", inr="40", cid="c1")
    _add(gsheet, "Cost_Log", ts=core.iso() if when == "today" else when, item="ask the bank about this", inr="")
    core._base["v"] = None
    assert core.unread_costs() == 0 and core.month_spend() == 40.0 and G.remaining_inr() > 0
    UNW.check_spend("produce"); UNW.check_spend("produce")
    said = [r["text"] for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("cost_note|")]
    assert len(said) == 1 and "row 3" in said[0]


# --- Finding 6 (Case 1a): Orders_Out tab renamed ---
def test_finding6_renamed_orders_out_counts_as_unread_and_closes_doors(gsheet):
    now = core.now_utc()
    _add(gsheet, "Orders_Out", cid="other1", ts=core.iso(now), episode_id="EP1", item="clip", provider="fal", inr="900", state="out")
    assert OB.others_inr(again=True) == 900.0
    gsheet.v["Orders_Out_Old"] = gsheet.v.pop("Orders_Out")
    gsheet._forget("")
    OB.others_inr(again=True)
    assert core.unread_costs() > 0 and G.remaining_inr() == 0.0


# --- Finding 7 (Case 6a): Orders_Out.inr typed as 1,250 or Rs 1250 ---
@pytest.mark.parametrize("val", ["1,250", "Rs 1250"])
def test_finding7_formatted_number_in_orders_out(gsheet, val):
    _add(gsheet, "Orders_Out", cid="o1", ts=core.iso(), episode_id="EP1", item="clip", provider="fal", inr=val, state="out")
    assert OB.others_inr(again=True) == 1250.0 and core.unread_costs() == 0


# --- Finding 8 (Case 8a): formula error in Orders_Out.inr ---
@pytest.mark.parametrize("err", ["#REF!", "#VALUE!", "#N/A"])
def test_finding8_formula_error_in_orders_out_counts_as_unread(gsheet, err):
    _add(gsheet, "Orders_Out", cid="o1", ts=core.iso(), episode_id="EP1", item="clip", provider="fal", inr=err, state="out")
    OB.others_inr(again=True)
    assert core.unread_costs() > 0 and G.remaining_inr() == 0.0


# --- Finding 9 (Case 3a): doubled PAUSED row in Settings ---
def test_finding9_doubled_paused_row_in_settings(gsheet):
    _add(gsheet, "Settings", key="PAUSED", value="TRUE")
    _add(gsheet, "Settings", key="PAUSED", value="FALSE")
    core._settings_cache = None
    assert core.settings()["PAUSED"] == "FALSE"  # last row still wins
    core.set_setting("PAUSED", "TRUE")
    assert MG.paused() is True


# --- Finding 10 (Case 5b): PAUSED_UNTIL typed as DD-MM-YYYY or unreadable text ---
def test_finding10a_date_dd_mm_yyyy_in_paused_until(gsheet):
    future = (core.now_utc() + dt.timedelta(days=5)).strftime("%d-%m-%Y")
    _add(gsheet, "Settings", key="PAUSED_UNTIL", value=future)
    core._settings_cache = None
    assert MG.paused() is True


def test_finding10b_unreadable_paused_until_pauses_and_tells_owner_once(gsheet):
    _add(gsheet, "Settings", key="PAUSED_UNTIL", value="next week")
    core._settings_cache = None
    assert MG.paused() is True and MG.paused() is True
    rows = core.store().rows("Owner_Actions")
    assert len(rows) == 1
    assert "\n" not in rows[0]["text"] and "next week" in rows[0]["text"]


# --- Finding 11 (Case 8b): formula error in PAUSED ---
def test_finding11_formula_error_in_paused_pauses_and_tells_owner_once(gsheet):
    _add(gsheet, "Settings", key="PAUSED", value="#REF!")
    core._settings_cache = None
    assert MG.paused() is True and MG.paused() is True
    rows = core.store().rows("Owner_Actions")
    assert len(rows) == 1
    assert "\n" not in rows[0]["text"] and "#REF!" in rows[0]["text"]


def test_the_card_of_an_unreadable_pause_has_a_name_says_what_to_type_and_leaves_once_mended(gsheet):
    from whatifs import governor as G, notify as NT, plain
    _add(gsheet, "Settings", key="PAUSED_UNTIL", value="next week"); core._settings_cache = None; assert MG.paused() is True
    r, = core.store().rows("Owner_Actions"); assert r["kind"] in NT.KINDS and r["kind"] in NT.NAMES and r["kind"] in plain.TABLE and "2027-01-31" in r["text"]
    G.tell_unreadable(); assert [x["kind"] for x in NT.open_rows()] == ["paused_bad"]      # not mended yet: it stands
    core.set_setting("PAUSED_UNTIL", ""); core._settings_cache = None; assert MG.paused() is False
    G.tell_unreadable(); assert NT.open_rows() == []


# --- Finding 12 (Case 3c): doubled SCHEDULED row in Episodes ---
def test_finding12_doubled_episode_row_updates_every_copy(gsheet):
    past = core.iso(core.now_utc() - dt.timedelta(hours=2))
    _add(gsheet, "Episodes", episode_id="EP1", status="SCHEDULED", slot_et=past, yt_id="YT1")
    _add(gsheet, "Episodes", episode_id="EP1", status="SCHEDULED", slot_et=past, yt_id="YT1")
    _add(gsheet, "Episodes", episode_id="EP2", status="SCHEDULED", slot_et=past, yt_id="YT2")
    core.store().update("Episodes", "episode_id", "EP1", {"status": "LIVE"})
    eps = core.store().rows("Episodes")
    due = [e["episode_id"] for e in eps if e.get("status") == "SCHEDULED"]
    assert due == ["EP2"]


# --- Finding 13 (Case 1b): renamed Episodes tab detected by sheet_down ---
def test_finding13_renamed_episodes_alerts_owner_via_sheet_down(gsheet, monkeypatch):
    gsheet.v["Episodes_Old"] = gsheet.v.pop("Episodes")
    kv_data = {NT.SHEET_KEY: core.iso(core.now_utc() - dt.timedelta(hours=NT.SHEET_DOWN_H + 1))}
    class _KV:
        def get(self, k): return kv_data.get(k, "")
        def put(self, k, v): kv_data[k] = v; return 200
    told = []
    monkeypatch.setattr(NT, "FAKE", False)
    from whatifs import dash as D
    monkeypatch.setattr(D, "_kv", lambda: _KV())
    monkeypatch.setattr(NT, "by_github", lambda what, now=None: told.append(what) or True)
    NT.sheet_down()
    assert told == [NT.SHEET]


# --- Finding 14 (Case 7b): Voice_Check.synth_ok typed as yes ---
def test_finding14_yes_in_voice_check_synth_ok(gsheet):
    _add(gsheet, "Settings", key="TTS_ENGINE", value="gemini")
    core._settings_cache = None
    for cid, v in (("VALE", "Puck"), ("GRIMM", "Kore"), ("ROSA", "Charon"), ("ARCHIVIST", "Aoede")):
        _add(gsheet, "Characters", id=cid, gvoice=v)
        _add(gsheet, "Voice_Check", ts=core.iso(), voice=v, synth_ok="yes")
    assert MG._designed_voices_ok() is True


# --- Finding 15 (Case 3b): doubled Cost_Log row with same cid ---
def test_finding15_doubled_cost_log_row_deduped_by_cid(gsheet):
    ts = core.iso()
    _add(gsheet, "Cost_Log", ts=ts, episode_id="EP1", item="clip", provider="fal", inr="500", cid="samecid1")
    _add(gsheet, "Cost_Log", ts=ts, episode_id="EP1", item="clip", provider="fal", inr="500", cid="samecid1")
    core._base["v"] = None
    assert core.month_spend() == 500.0 and OV.money()["month_spend"] == 500


# --- Finding 16 (Case 6b): formatted number in Cost_Log for owner_view ---
@pytest.mark.parametrize("val", ["1,250", "Rs 1250"])
def test_finding16_formatted_number_in_cost_log_owner_view(gsheet, val):
    _add(gsheet, "Cost_Log", ts=core.iso(), episode_id="EP1", item="clip", provider="fal", inr=val, cid="c1")
    assert OV.money()["month_spend"] == 1250


# --- Finding 17 (Case 8c): formula error in Cost_Log for owner_view ---
def test_finding17_formula_error_in_cost_log_owner_view(gsheet):
    _add(gsheet, "Cost_Log", ts=core.iso(), episode_id="EP1", item="clip", provider="fal", inr="#REF!", cid="c1")
    m = OV.money()
    assert m.get("unread") and m.get("month_spend") is None


# --- Held case (Case 4): empty row in the middle ---
def test_held_empty_row_in_middle(gsheet):
    ts = core.iso()
    _add(gsheet, "Settings", key="PAUSED", value="FALSE")
    gsheet.v["Settings"].append([])
    _add(gsheet, "Settings", key="BUDGET_FLOOR_INR", value="5000")
    _add(gsheet, "Cost_Log", ts=ts, episode_id="EP1", item="a", provider="fal", inr="400", cid="c1")
    gsheet.v["Cost_Log"].append([])
    _add(gsheet, "Cost_Log", ts=ts, episode_id="EP2", item="b", provider="fal", inr="600", cid="c2")
    _add(gsheet, "Episodes", episode_id="EP1", status="LIVE", yt_id="YT1")
    gsheet.v["Episodes"].append(["", "", ""])
    _add(gsheet, "Episodes", episode_id="EP2", status="SCHEDULED", yt_id="YT2")
    _add(gsheet, "Upload_Hashes", ts=ts, yt_id="YT1", kind="short", file_sha="abc", public_at=ts)
    gsheet.v["Upload_Hashes"].append([])
    _add(gsheet, "Orders_Out", cid="o1", ts=ts, episode_id="EP2", item="clip", provider="fal", inr="300", state="out")
    gsheet.v["Orders_Out"].append([])

    core._settings_cache = None; core._base["v"] = None
    assert core.S("BUDGET_FLOOR_INR", float) == 5000.0
    assert core.month_spend() == 1000.0
    assert OV.money()["month_spend"] == 1000
    assert OB.others_inr(again=True) == 300.0
    assert core.store().update("Episodes", "episode_id", "EP2", {"status": "LIVE"}) is True
    assert [e["status"] for e in core.store().rows("Episodes") if e.get("episode_id") == "EP2"] == ["LIVE"]
    with pytest.raises(PUB.ReUpload):
        PUB._published("abc", "")
