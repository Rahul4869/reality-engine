"""The public door's answers over a grid of records, for tests/test_first3_his_look.py: BEFORE was recorded on the code BEFORE FIRST3_BY_LOOK existed
(commit e950cc1, 22 Dec 2026) by running this file there (python -m tests.first3_grid); a run on this code with the cell FALSE must give the same bytes.
A wanted later change of the door's words or rows is recorded again the same way. No keys, no network."""
import datetime as dt, hashlib, json, os, sys, tempfile
from whatifs import core, publicdoor as PD, stillsproof as SPF

T0 = dt.datetime(2026, 12, 21, 6, 0, tzinfo=dt.timezone.utc); H = dt.timedelta(hours=1); SHA, OTHER = "a" * 64, "b" * 64
JUDGE = {"none": (), "fail": (("fail", "JV"),), "old": (("pass", "J0"),), "pass": (("pass", "JV"),)}                     # the film judge's rows for form D
PROOF = {"none": (), "fail": (("fail", "SV"),), "fail, pass": (("fail", "SV"), ("pass", "SV")), "pass, fail": (("pass", "SV"), ("fail", "SV")),
         "fail, old pass": (("fail", "S0"), ("pass", "S0"))}                                                              # the stills proof's rows, oldest first
CUTS = {"no row": None, "pass": ("pass", SHA), "pass of another cut": ("pass", OTHER), "pass with no cut": ("pass", ""), "fail": ("fail", SHA), "void": ("void", ""), "ok": ("ok", SHA)}
STATUS = ("AWAITING_APPROVAL", "HELD (no film verdict)", "HELD_BY_OWNER", "HELD (his word: not published)")


def _fresh(cell):
    core._store = core.LocalStore(os.path.join(tempfile.mkdtemp(), "sheet.json")); core._store.ensure_tabs(); core._settings_cache = None
    core.set_setting("TWO_SCREENS_ON", "TRUE"); core.set_setting("FIRST3_BY_LOOK", cell)

def _films(status="AWAITING_APPROVAL"):
    for sid, form in (("SHW", "D"), ("SHA", "A")):
        core.store().append("Specials", [{"ts": core.iso(T0), "id": sid, "kind": "short", "format": form, "status": status, "made": core.iso(T0), "title": "t"}]); PD.record_sent(sid, SHA)
    core.store().append("Episodes", [{"episode_id": "EPW", "title": "t", "status": status, "yt_id": "VW", "slot_et": core.iso(T0 + 30 * H), "updated": core.iso(T0)}]); PD.record_sent("EPW", SHA)

def _told(): return [[r.get("kind"), r.get("dedupe_key"), r.get("status"), r.get("text"), r.get("answer")] for r in core.store().rows("Owner_Actions")]

def _ledger(): return [[r.get("episode_id"), r.get("feature"), r.get("status"), r.get("evidence")] for r in core.store().rows("Feature_Ledger")]

def answers(cell):
    """{the records' name: every answer of the door over them}. Versions, the judge itself and YouTube are stood in, so nothing here moves with the date or a model."""
    was = PD._judge_version, PD._judge, SPF.version, PD.LEGACY, core._store; out = {}
    PD._judge_version, SPF.version, PD.LEGACY = (lambda: "JV"), (lambda: "SV"), False
    PD._judge = lambda: (lambda fid, kind, path=None: ("pass", {"digest": SHA, "version": "JV"}) if fid == "SHW" else ("void", {}))
    try:
        for j, js in JUDGE.items():
            for p, ps in PROOF.items():
                _fresh(cell); a = []
                for st, v in js: PD._put("JUDGE-D", PD.CALIBRATED, st, {"form": "D", "version": v})
                for st, v in ps: PD._put(PD.STILLS_EP, PD.STILLS_PROOF, st, {"version": v})
                a += [["stills_proven", PD.stills_proven()]] + [["judge_ready", f, PD.judge_ready(f)] for f in (None, "D", "A")]
                for kind, form in (("short", None), ("short", "D"), ("short", "A"), ("long", None), ("compilation", None), ("casefiles", None), ("short", None)):
                    a.append(["may_start", kind, form, PD.may_start(kind, T0, form), _told()])
                _films()
                for h in (0, 1, 2): a.append(["sweep", h, PD.sweep(T0 + h * H), PD.waited_h("SHW"), PD.waited_h("SHA"), PD.waited_h("EPW"), [PD.verdict(x) for x in ("SHW", "SHA", "EPW")]])
                a.append(["ledger", _ledger()]); out[f"judge {j}; proof {p}"] = a
        for c, row in CUTS.items():
            for s in STATUS:
                _fresh(cell); _films(s); a = []
                for x in ("SHW", "EPW", "SMP1"):
                    if row: PD._put(x, PD.VERDICT, row[0], {"digest": row[1], "judge_version": "JV"})
                    a.append(["verdict", x, PD.verdict(x)])
                    a += [["door", x, road, kind, PD.may_go_public(x, road, None, kind, T0)] for road, kind in (("R1", "short"), ("R2", "short"), ("R3", "short"), ("R4", "short"),
                          ("R4", "long"), ("R5", "long"), ("R6", "long"), ("R7", "long"), ("R9", "compilation"), ("R11", "carousel"))]
                a.append(["waiting", PD.waiting(T0)]); out[f"cut {c}; status {s}"] = a
    finally: PD._judge_version, PD._judge, SPF.version, PD.LEGACY, core._store = was; core._settings_cache = None
    return out

def marks(cell):
    """{the records' name: 16 hex digits of the answers' bytes}."""
    return {k: hashlib.sha256(json.dumps(v, ensure_ascii=True, default=str).encode()).hexdigest()[:16] for k, v in answers(cell).items()}


BEFORE = {
    'judge none; proof none': '7661de053de36a04',
    'judge none; proof fail': '9be6460335c7f40b',
    'judge none; proof fail, pass': '1d053b569c5b8a4b',
    'judge none; proof pass, fail': 'fed5a0605a6cedcf',
    'judge none; proof fail, old pass': 'abcbfb4aa8c70366',
    'judge fail; proof none': '984d890210636994',
    'judge fail; proof fail': 'bbf2ae05b0a4b793',
    'judge fail; proof fail, pass': '0c0619bd0c4504e7',
    'judge fail; proof pass, fail': 'ba21213e67ce2f1e',
    'judge fail; proof fail, old pass': '4c30bf8ec9a5d634',
    'judge old; proof none': 'cc68b7a22b7b30cb',
    'judge old; proof fail': '51e428244675c6c7',
    'judge old; proof fail, pass': 'f91f4078dead41fe',
    'judge old; proof pass, fail': '6558a512fcb1ccc9',
    'judge old; proof fail, old pass': '0f2e0754952b76c8',
    'judge pass; proof none': '5009eea62b5f6695',
    'judge pass; proof fail': 'ca70ebb0e10477d4',
    'judge pass; proof fail, pass': '100c62b75460b69b',
    'judge pass; proof pass, fail': 'baf0d5a513b8a5a4',
    'judge pass; proof fail, old pass': 'aac955296161f339',
    'cut no row; status AWAITING_APPROVAL': '49b64c04cf5ef981',
    'cut no row; status HELD (no film verdict)': '49b64c04cf5ef981',
    'cut no row; status HELD_BY_OWNER': '183df1ed1b460fbd',
    'cut no row; status HELD (his word: not published)': '183df1ed1b460fbd',
    'cut pass; status AWAITING_APPROVAL': 'c5fb4392a9f0a2dd',
    'cut pass; status HELD (no film verdict)': 'c5fb4392a9f0a2dd',
    'cut pass; status HELD_BY_OWNER': '264dee339d11a6e2',
    'cut pass; status HELD (his word: not published)': '264dee339d11a6e2',
    'cut pass of another cut; status AWAITING_APPROVAL': '0e5772666262a023',
    'cut pass of another cut; status HELD (no film verdict)': '0e5772666262a023',
    'cut pass of another cut; status HELD_BY_OWNER': '2c865f00a811605d',
    'cut pass of another cut; status HELD (his word: not published)': '2c865f00a811605d',
    'cut pass with no cut; status AWAITING_APPROVAL': '8e191e204487cbea',
    'cut pass with no cut; status HELD (no film verdict)': '8e191e204487cbea',
    'cut pass with no cut; status HELD_BY_OWNER': 'ceefb5e69f639529',
    'cut pass with no cut; status HELD (his word: not published)': 'ceefb5e69f639529',
    'cut fail; status AWAITING_APPROVAL': '0901b5cbb1c4dc37',
    'cut fail; status HELD (no film verdict)': '0901b5cbb1c4dc37',
    'cut fail; status HELD_BY_OWNER': '6041a886f89c3334',
    'cut fail; status HELD (his word: not published)': '6041a886f89c3334',
    'cut void; status AWAITING_APPROVAL': '49b64c04cf5ef981',
    'cut void; status HELD (no film verdict)': '49b64c04cf5ef981',
    'cut void; status HELD_BY_OWNER': '183df1ed1b460fbd',
    'cut void; status HELD (his word: not published)': '183df1ed1b460fbd',
    'cut ok; status AWAITING_APPROVAL': '3edf3190a9aea5ed',
    'cut ok; status HELD (no film verdict)': '3edf3190a9aea5ed',
    'cut ok; status HELD_BY_OWNER': '93310e9691d37901',
    'cut ok; status HELD (his word: not published)': '93310e9691d37901',
}


if __name__ == "__main__":
    print("BEFORE = {"); [print(f"    {k!r}: {v!r},") for k, v in marks("FALSE").items()]; print("}")
