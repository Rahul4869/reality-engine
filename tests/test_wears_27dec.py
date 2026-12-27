"""27 Dec 2026: WHAT SOMEBODY WEARS, by a word in his row (stagerows.WEARS): "apron" and "shaved_stripe" in a person's "wears", read by stagewrite.norm (an unknown word dropped with a note, never a fault), carried by comicstage.paper and shot.js deeds to people.js/figure.js, kept for the whole row and gone in the next without it. Without the word every figure is drawn bit for bit as before: the hashes below were taken before the word existed."""
import json, pathlib, shutil, subprocess
import pytest
from whatifs import comicstage as CG, comicwrite as CW, stagerows as SR, stagewrite as ST
from tests.test_stagewrite import a_row, paper, plain, rooms

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
BASELINE = {"grubb": "1720eb1c00cfabfecc6fbf58", "you": "d489fdd8e9a13c49311ac11c", "driver": "46d3f11847f777a563cd4086", "nina": "6cf413f7b1fa39ace3533363"}      # you, driver, nina pinned anew: the hair is closed at the back of every head now (bald grubb unchanged); first taken on the code before "wears": geometry of each figure at the same pose, node only (a canvas that only takes notes)


def worn(line, wears, who="hero"):
    return plain(line, who=[dict(a_row(line, 0, paper()[line])["who"][0], person=who, wears=wears)])


# ------------------------------------------------------------------ the word in the row (Python)
def test_the_word_travels_from_the_row_through_norm_to_the_paper():
    lines = paper()
    r = worn(0, "apron")
    assert r["who"][0]["wears"] == ["apron"] and tuple(r["who"][0]) == SR.PERSON + ("wears",)
    nxt = plain(1)
    got = CG.paper([r, nxt], CW.estimate(lines), 0)["shots"]
    assert got[0]["who"][0]["wears"] == ["apron"], "the paper the drawer reads carries the word"
    assert "wears" not in got[1]["who"][0], "the same person in the next row without the word has not got it, and no key is added"


def test_without_the_word_nothing_changes_in_the_row():
    r = plain(0)
    assert tuple(r["who"][0]) == SR.PERSON and "wears" not in r["who"][0]
    assert CG.paper([r], CW.estimate(paper()), 0)["shots"][0]["who"][0] == r["who"][0]


def test_an_unknown_wears_word_is_dropped_with_a_note_and_is_never_a_fault():
    lines, rooms_ = paper(), rooms()
    raw = [a_row(0, 0, lines[0], who=[dict(a_row(0, 0, lines[0])["who"][0], wears=["cape", "apron", 7])])]
    r = ST.norm(raw[0], lines, rooms_, {"hero"})
    assert r["who"][0]["wears"] == ["apron"]
    assert ST.wears_notes(raw) == ["row 0: wears 'cape' is not one the stage has; left out"]
    assert all("wears" not in f for f in ST.row_faults(r, lines, {"hero"}, rooms_))
    assert SR.wears_of(["shaved_stripe", "cape", "apron", "apron"]) == ("apron", "shaved_stripe") and SR.wears_dropped("cape") == ["cape"]
    assert SR.clean({"who": [{"person": "hero", "wears": ["cape"]}]}) == {"who": [{"person": "hero"}]}


def test_both_words_together_and_the_writer_is_told_them_in_one_line():
    r = worn(0, ["shaved_stripe", "apron"])
    assert r["who"][0]["wears"] == ["apron", "shaved_stripe"]
    system = ST.shots_system({"hero", "grubb"})
    line = [x for x in system.splitlines() if '"wears":' in x]
    assert len(line) == 1 and '"wears": "apron|shaved_stripe or null"' in line[0]


# ------------------------------------------------------------------ the word in the drawing (node)
def node(code):
    if not shutil.which("node") or not (S / "node_modules" / "three").is_dir(): pytest.skip("node/three is not there: the stage figures are NOT checked")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=180, cwd=str(S))
    assert r.returncode == 0, r.stderr[-1200:]
    return json.loads(r.stdout.strip().splitlines()[-1])


HEAD = """
const stub = () => new Proxy(function(){}, { get:(t,k)=> k==='width'?1 : k==='height'?1 : k==='measureText'?()=>({width:10}) : k===Symbol.toPrimitive?()=>0 : stub(), set:()=>true, apply:()=>stub() });
globalThis.document = { createElement: () => stub(), fonts: { add(){}, load: async()=>{} } };
const crypto = await import('node:crypto');
const stripe = %r, people = %r, shot = %r;
const { person, normWears } = await import(people);
const { V } = await import(stripe);
const snap = fig => { fig.root.updateMatrixWorld(true); const seen = new Set(), chunks = []; let tris = 0;
  fig.root.traverse(o => { if (!o.isMesh) return; const g = o.geometry; if (!g || seen.has(g.uuid)) return; seen.add(g.uuid);
    const p = g.getAttribute('position'); if (!p) return;
    const b = new Float32Array(p.array.length); for (let i = 0; i < p.array.length; i++) b[i] = Math.round(p.array[i] * 1e5) / 1e5;
    chunks.push(Buffer.from(b.buffer.slice(0)), Buffer.from(String(g.index ? g.index.count : p.count) + ';')); tris += (g.index ? g.index.count : p.count) / 3;
    const c = g.getAttribute('aCol'); if (c) { const d = new Float32Array(c.array.length); for (let i = 0; i < c.array.length; i++) d[i] = Math.round(c.array[i] * 1e4) / 1e4; chunks.push(Buffer.from(d.buffer.slice(0))); } });
  const h = crypto.createHash('sha256'); for (const c of chunks) h.update(c); return { hash: h.digest('hex').slice(0, 24), tris: Math.round(tris) }; };
const POSE = {x:0,z:0,yaw:0,dy:-0.004,fL:{p:[0.085,0,0.1],yaw:0.22,pitch:0,toe:0},fR:{p:[-0.085,0,0.1],yaw:-0.22,pitch:0,toe:0},aL:{sw:0.06,out:0.16,el:0.32},aR:{sw:0,out:0.16,el:0.4},hr:0.03,lean:0.03,roll:0.03,side:-0.02,face:{}};
const fig = (name, wears, pose) => { const f = person(name, wears); f.eye = V(0, 1.5, 4); f.seed = 0.4; f.reset(); f.apply(JSON.parse(JSON.stringify(pose || POSE))); return f; };
const info = f => ({ ...snap(f), wears: f.wearsList, apron: f.apronOn, tie: !!f.lofts.tie, stripe: !!f.stripeMesh, bald: !!f.stripeBald, notes: f.wearsNotes || [] });
""" % ((S / "shapes.js").as_uri(), (S / "people.js").as_uri(), (S / "shot.js").as_uri())

JS = HEAD + """
const out = {};
for (const n of ['grubb', 'you', 'driver', 'nina']) out[n] = info(fig(n));
out.grubbApron = info(fig('grubb', ['apron']));
out.grubbStripe = info(fig('grubb', ['shaved_stripe']));
out.grubbBoth = info(fig('grubb', ['apron', 'shaved_stripe']));
out.youStripe = info(fig('you', ['shaved_stripe']));
out.youBoth = info(fig('you', ['apron', 'shaved_stripe']));
out.driverStripe = info(fig('driver', ['shaved_stripe']));
const finite = f => { let ok = true; f.apron.main.geo.getAttribute('position').array.forEach(v => { if (!Number.isFinite(v)) ok = false; }); return ok; };
out.bent = finite(fig('grubb', ['apron'], { ...POSE, lean: 0.55, pitch: 0.3 }));
out.sitting = finite(fig('grubb', ['apron'], { ...POSE, sit: { h: 0.45, k: 1 } }));
out.armUp = finite(fig('grubb', ['apron'], { ...POSE, aR: { sw: -2.4, out: 0.3, el: 0.5 } }));
out.norm = [normWears('apron'), normWears(['cape', 'shaved_stripe']), normWears(null)];
console.log(JSON.stringify(out));
"""

SHOT = HEAD + """
const { deeds } = await import(shot);
const who = wears => [{ person: 'grubb', spot: 'back', to_spot: null, action: 'idle', target: null, faces: 'you', face: 'calm', holds: null, ...(wears ? { wears } : {}) }];
const plan = deeds([{ from: 0, to: 50, who: who(['apron']), beats: [] }, { from: 50, to: 100, who: who(null), beats: [] }, { from: 100, to: 150, who: who(['apron']), beats: [] }], 25);
console.log(JSON.stringify({ t0: plan.map(s => s[0][0].t0), wears: plan.map(s => s[0][0].wears || null) }));
"""


def test_without_the_word_every_figure_is_bit_for_bit_as_before():
    got = node(JS)
    for n, h in BASELINE.items(): assert got[n]["hash"] == h and got[n]["wears"] == [] and not got[n]["apron"] and not got[n]["stripe"], n


def test_the_word_reaches_the_figure_and_the_tie_goes_under_the_bib():
    got = node(JS)
    assert got["grubbApron"]["apron"] and got["grubbApron"]["tie"] is False and got["grubbApron"]["hash"] != BASELINE["grubb"]
    assert got["youStripe"]["stripe"] and got["youStripe"]["hash"] != BASELINE["you"] and got["driverStripe"]["stripe"]
    assert got["youBoth"]["apron"] and got["youBoth"]["stripe"]
    assert got["norm"] == [["apron"], ["shaved_stripe"], []]
    assert got["bent"] and got["sitting"] and got["armUp"], "the apron lies on him bent, sitting and with an arm up without breaking"


def test_both_words_together_on_a_bald_head_the_apron_stays_and_the_stripe_says_so():
    got = node(JS)
    assert got["grubbStripe"]["hash"] == BASELINE["grubb"] and got["grubbStripe"]["bald"] and got["grubbStripe"]["notes"] == ["shaved_stripe: no hair to shave on a bald head"]
    assert got["grubbBoth"]["hash"] == got["grubbApron"]["hash"] and got["grubbBoth"]["apron"] and got["grubbBoth"]["bald"] and not got["grubbBoth"]["stripe"]
    assert "shaved_stripe on a bald head, nothing to shave" in (S / "paper.js").read_text(encoding="utf-8")      # and the scene's notes say it too, where the drawer looks


def test_shot_js_carries_the_word_and_a_change_of_clothes_starts_a_new_piece():
    got = node(SHOT)
    assert got["wears"] == [["apron"], None, ["apron"]]
    assert got["t0"] == [0, 2.0, 4.0], "the same deed with other clothes is not the deed going on over the cut"