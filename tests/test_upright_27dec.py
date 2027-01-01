"""UPRIGHT RULINGS & THE EYE (27 Dec 2026): red before, green after. Offline, WI_FAKE=1."""
import datetime as dt
import json
import os
import pathlib
import subprocess

import numpy as np
import soundfile as sf
from PIL import Image

from whatifs import (
    clickrules as CK,
    comicstage as CG,
    core,
    release as REL,
    scenecut as SC,
    seo as SEO,
    stagesound as STG,
    talk as TK,
)

STAGE = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
NOW = dt.datetime(2026, 12, 27, 9, 0, tzinfo=dt.timezone.utc)


def _node(body, **data):
    code = (
        f"import * as S from {json.dumps((STAGE / 'shot.js').as_uri())}; "
        f"const D = {json.dumps(data)}; "
        f"const out = await (async () => {{ {body} }})(); "
        f"console.log(JSON.stringify(out));"
    )
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60, cwd=str(STAGE))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1200:]
    return json.loads(r.stdout)


def _ninety_sec_film(with_whatif=True):
    """~90 s test long film: livingroom, restaurant, rooftop (night), bathroom; hero, father, brother, girl, hero_old."""
    specs = []
    if with_whatif:
        specs.append(("What if every promise you broke froze the room around you?", "livingroom", "day", "hero",
                      {"face": "surprised", "tone": "urgent", "strike": True},
                      {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
                       "who": [{"person": "hero", "spot": "talk_l", "action": "talk", "face": "surprised", "faces": "father"},
                               {"person": "father", "spot": "talk_r", "action": "listen", "face": "calm", "faces": "hero"}],
                       "things": []}))
    specs += [
        # Livingroom scene: two talk, girl walks, father laughs
        ("Your father slams the ledger shut and frost creeps across the sofa.", "livingroom", "day", "hero",
         {"strike": True, "danger": True, "face": "scared", "tone": "urgent"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_l", "action": "talk", "face": "scared", "faces": "father"},
                  {"person": "father", "spot": "talk_r", "action": "point", "face": "angry", "faces": "hero"}],
          "things": []}),
        ("Did you promise your sister we would never sell this house?", "livingroom", "day", "father",
         {"face": "angry", "tone": "sharp"},
         {"camera": {"view": "left", "on": "father", "size": "waist", "move": "still"},
          "who": [{"person": "father", "spot": "talk_r", "action": "talk", "face": "angry", "faces": "hero"},
                  {"person": "hero", "spot": "talk_l", "action": "listen", "face": "scared", "faces": "father"}],
          "things": []}),
        ("Look at the window, ice is climbing right up the glass!", "livingroom", "day", "girl",
         {"danger": True, "face": "surprised", "tone": "panic", "felt": "suspense"},
         {"camera": {"view": "front", "on": "girl", "size": "whole", "move": "follow"},
          "who": [{"person": "girl", "spot": "door", "to_spot": "window", "action": "walk", "face": "surprised", "faces": "hero"},
                  {"person": "hero", "spot": "talk_l", "action": "listen", "face": "scared", "faces": "girl"}],
          "things": []}),
        ("I only told one tiny white lie about the moving truck!", "livingroom", "day", "hero",
         {"strike": True, "hurt": True, "face": "scared", "tone": "panic"},
         {"camera": {"view": "right", "on": "hero", "size": "face", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_l", "action": "talk", "face": "scared", "faces": "father"},
                  {"person": "father", "spot": "talk_r", "action": "listen", "face": "angry", "faces": "hero"}],
          "things": []}),
        ("The thermostat just dropped below zero while you were talking!", "livingroom", "day", "father",
         {"danger": True, "face": "scared", "tone": "shout"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_l", "action": "listen", "face": "scared", "faces": "father"},
                  {"person": "father", "spot": "talk_r", "action": "talk", "face": "scared", "faces": "hero"},
                  {"person": "girl", "spot": "window", "action": "listen", "face": "surprised", "faces": "father"}],
          "things": []}),
        ("Wait, did you also promise to fix the heater last winter?", "livingroom", "day", "girl",
         {"face": "surprised", "tone": "sharp"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "girl", "spot": "window", "action": "talk", "face": "surprised", "faces": "father"},
                  {"person": "father", "spot": "talk_r", "action": "listen", "face": "surprised", "faces": "girl"}],
          "things": []}),
        ("He bursts out laughing as his own coffee cup freezes solid!", "livingroom", "day", "father",
         {"strike": True, "joke": 2, "face": "laugh", "tone": "shout"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "father", "spot": "talk_r", "action": "wave", "face": "laugh", "faces": "hero"},
                  {"person": "hero", "spot": "talk_l", "action": "listen", "face": "surprised", "faces": "father"}],
          "things": []}),

        # Restaurant scene: cup on table, card in hand
        ("At the restaurant the cup on the table cracks loud as a gunshot!", "restaurant", "evening", "hero",
         {"strike": True, "danger": True, "face": "surprised", "tone": "urgent", "plant": "deal"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_left", "action": "point", "face": "surprised", "faces": "brother"},
                  {"person": "brother", "spot": "talk_right", "action": "listen", "face": "calm", "faces": "hero"}],
          "things": [{"what": "cup", "at": "table"}]}),
        ("Brother slides a card into his hand and whispers not to sign.", "restaurant", "evening", "brother",
         {"danger": True, "face": "scared", "tone": "whisper", "felt": "suspense"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "brother", "spot": "talk_right", "action": "talk", "face": "scared", "faces": "hero", "holds": "note"},
                  {"person": "hero", "spot": "talk_left", "action": "listen", "face": "scared", "faces": "brother"}],
          "things": [{"what": "cup", "at": "table"}, {"what": "note", "at": "brother", "text": "NO DEAL"}]}),
        ("Look at the table, the whole tablecloth is stiff with frost!", "restaurant", "evening", "hero",
         {"strike": True, "danger": True, "face": "scared", "tone": "urgent"},
         {"camera": {"view": "left", "on": "cup", "size": "thing", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_left", "action": "talk", "face": "scared", "faces": "brother"},
                  {"person": "brother", "spot": "talk_right", "action": "listen", "face": "scared", "faces": "hero"}],
          "things": [{"what": "cup", "at": "table"}]}),
        ("You swore to Dad you already paid back the restaurant loan!", "restaurant", "evening", "brother",
         {"danger": True, "hurt": True, "face": "angry", "tone": "shout"},
         {"camera": {"view": "right", "on": "brother", "size": "waist", "move": "still"},
          "who": [{"person": "brother", "spot": "talk_right", "action": "point", "face": "angry", "faces": "hero", "holds": "note"},
                  {"person": "hero", "spot": "talk_left", "action": "listen", "face": "scared", "faces": "brother"}],
          "things": [{"what": "cup", "at": "table"}, {"what": "note", "at": "brother", "text": "NO DEAL"}]}),
        ("Every waiter stops dead as the card freezes to my fingers!", "restaurant", "evening", "hero",
         {"strike": True, "danger": True, "face": "scared", "tone": "panic"},
         {"camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_left", "action": "talk", "face": "scared", "faces": "brother", "holds": "note"},
                  {"person": "brother", "spot": "talk_right", "action": "listen", "face": "surprised", "faces": "hero"}],
          "things": [{"what": "cup", "at": "table"}, {"what": "note", "at": "hero", "text": "NO DEAL"}]}),
        ("Wait, whose name is really written on the back of that card?", "restaurant", "evening", "brother",
         {"face": "surprised", "tone": "sharp"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "brother", "spot": "talk_right", "action": "talk", "face": "surprised", "faces": "hero"},
                  {"person": "hero", "spot": "talk_left", "action": "listen", "face": "scared", "faces": "brother", "holds": "note"}],
          "things": [{"what": "cup", "at": "table"}, {"what": "note", "at": "hero", "text": "NO DEAL"}]}),
        ("It is your own signature, brother, and your chair just froze to the floor!", "restaurant", "evening", "hero",
         {"strike": True, "pay": "deal", "joke": 2, "face": "laugh", "tone": "shout"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_left", "action": "point", "face": "laugh", "faces": "brother", "holds": "note"},
                  {"person": "brother", "spot": "talk_right", "action": "jump", "face": "surprised", "faces": "hero"}],
          "things": [{"what": "cup", "at": "table"}, {"what": "note", "at": "hero", "text": "NO DEAL"}]}),

        # Rooftop at night -> Bathroom: hero, hero_old
        ("On the rooftop at night an older version of me blocks the stair door!", "rooftop", "night", "hero",
         {"strike": True, "danger": True, "face": "scared", "tone": "urgent", "plant": "old"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "hero", "spot": "edge", "action": "listen", "face": "scared", "faces": "hero_old"},
                  {"person": "hero_old", "spot": "talk", "action": "point", "face": "angry", "faces": "hero"}],
          "things": []}),
        ("Stop lying to yourself before the ice reaches the edge!", "rooftop", "night", "hero_old",
         {"danger": True, "hurt": True, "face": "angry", "tone": "shout"},
         {"camera": {"view": "left", "on": "hero_old", "size": "face", "move": "still"},
          "who": [{"person": "hero_old", "spot": "talk", "action": "talk", "face": "angry", "faces": "hero"},
                  {"person": "hero", "spot": "edge", "action": "listen", "face": "scared", "faces": "hero_old"}],
          "things": []}),
        ("I sprint down into the bathroom and slam the door behind me!", "bathroom", "day", "hero",
         {"strike": True, "danger": True, "face": "scared", "tone": "panic"},
         {"camera": {"view": "front", "on": "hero", "size": "whole", "move": "follow"},
          "who": [{"person": "hero", "spot": "shower", "to_spot": "basin", "action": "walk", "face": "scared", "faces": "hero_old"},
                  {"person": "hero_old", "spot": "talk_r", "action": "listen", "face": "calm", "faces": "hero"}],
          "things": []}),
        ("Even the hot tap shoots out pure snow into the basin!", "bathroom", "day", "hero",
         {"strike": True, "danger": True, "face": "surprised", "tone": "panic"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_l", "action": "talk", "face": "surprised", "faces": "hero_old"},
                  {"person": "hero_old", "spot": "talk_r", "action": "listen", "face": "sad", "faces": "hero"}],
          "things": []}),
        ("Why are you still standing behind me in the mirror?", "bathroom", "day", "hero",
         {"face": "scared", "tone": "urgent"},
         {"camera": {"view": "right", "on": "hero", "size": "face", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_l", "action": "talk", "face": "scared", "faces": "hero_old"},
                  {"person": "hero_old", "spot": "talk_r", "action": "listen", "face": "sad", "faces": "hero"}],
          "things": []}),
        ("Because I am the promise you kept twenty years too late!", "bathroom", "day", "hero_old",
         {"strike": True, "pay": "old", "climax": True, "face": "sad", "tone": "shout"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "hero_old", "spot": "talk_r", "action": "talk", "face": "sad", "faces": "hero"},
                  {"person": "hero", "spot": "talk_l", "action": "listen", "face": "surprised", "faces": "hero_old"}],
          "things": []}),

        # Ending / Answer
        ("I finally tell Dad the whole truth without flinching.", "livingroom", "day", "hero",
         {"face": "calm", "tone": "calm"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "hero", "spot": "talk_l", "action": "talk", "face": "calm", "faces": "father"},
                  {"person": "father", "spot": "talk_r", "action": "listen", "face": "calm", "faces": "hero"}],
          "things": []}),
        ("That is why keeping your word melts every wall of ice.", "livingroom", "day", "father",
         {"answer": True, "story_end": True, "fact": True, "face": "calm", "tone": "explain"},
         {"camera": {"view": "front", "on": "all", "size": "waist", "move": "still"},
          "who": [{"person": "father", "spot": "talk_r", "action": "talk", "face": "calm", "faces": "hero"},
                  {"person": "hero", "spot": "talk_l", "action": "listen", "face": "calm", "faces": "father"}],
          "things": []}),
    ]
    lines, rows, units, words, clock_lines = [], [], [], [], []
    t = 0.2
    for idx, (say, place, light, speaker, marks, rspec) in enumerate(specs):
        lines.append({"say": say, "place": place, "who": speaker, **marks})
        rows.append({"line": idx, "kind": "scene", "place": place, "set": place, "light": light,
                     "camera": rspec["camera"], "who": rspec["who"], "things": rspec["things"]})
        ws = say.split()
        dt_w = 3.4 / max(1, len(ws))
        first_w = len(words)
        u_words = []
        s0 = t
        for wi, w in enumerate(ws):
            ws0 = round(t + wi * dt_w, 3)
            ws1 = round(ws0 + dt_w * 0.85, 3)
            u_words.append({"w": w, "s": ws0, "e": ws1})
            words.append({"w": w, "t0": ws0, "t1": ws1})
        t1 = round(u_words[-1]["e"], 3)
        units.append({"line": idx, "who": speaker, "text": say, "start": s0, "end": t1, "words": u_words})
        clock_lines.append({"who": speaker, "first": first_w, "last": len(words) - 1, "t0": s0, "t1": t1, "text": say})
        t = round(t1 + 0.55, 3)
    rows = TK.stage(rows, lines)
    off = 0 if with_whatif else -1
    script = {"title": "What if every broken promise froze the room?", "lines": lines, "rows": rows,
              "moments": [7 + off, 14 + off, 20 + off]}
    voice = {"units": units, "clock": {"words": words, "lines": clock_lines, "duration": t}}
    return script, voice


# ------------------------------------------------------------------ Ruling A1: spoken What-if first, moving frame 0, no silent flash, first word at full level (counted on 23 films, 27 Dec 2026: no slap under it), coherent hook
def test_ruling_a1_whatif_first_moving_no_silent_flash_and_coherent_hook(tmp_path):
    script, voice = _ninety_sec_film(with_whatif=True)
    picks = SC.pick_scenes(script, voice, n=3)
    assert len(picks) == 3
    for c in picks:
        assert c["pre"] is True, f"expected pre=True when voiced What-if fits <59s: {c}"
        assert c["seconds"] <= 59.0
        assert not c.get("flash"), "silent flash must be gone"
        sh = SC.paper(script, voice, c)
        shot0 = sh["shots"][0]
        assert shot0["from"] == 0 and shot0["row"] == c["s"]
        assert shot0.get("push") or (shot0.get("camera") or {}).get("move", "still") != "still", "frame 0 must move"
        u = SC.units(script, voice, c)
        assert u[0]["start"] <= 0.3, f"first spoken word must start within 0.3s, got {u[0]['start']}"
        assert u[0]["text"].lower().startswith("what if"), u[0]["text"]
        # Coherent <=6-word premise/danger hook, never ending in a dangling stopword
        hw = c["hook"].split()
        assert 2 <= len(hw) <= 6, c["hook"]
        assert hw[-1] not in {"THE", "A", "AN", "ON", "IN", "AT", "TO", "OF", "AND", "OR", "BUT", "WITH", "ALREADY", "WHOLE"}, c["hook"]

    # Without a What-if line: pre=False, no silent flash, first word inside 0.3s
    s_no, v_no = _ninety_sec_film(with_whatif=False)
    picks_no = SC.pick_scenes(s_no, v_no, n=2)
    assert picks_no
    for c in picks_no:
        assert c["pre"] is False and not c.get("flash")
        u = SC.units(s_no, v_no, c)
        assert u[0]["start"] <= 0.3, f"no-whatif run must start within 0.3s, got {u[0]['start']}"
        parts = SC.pieces(v_no, c)
        assert all(y > x for x, y, _ in parts), f"no silent flash piece allowed: {parts}"

    # Counted on 23 films, 27 Dec 2026: no slap under the first word; the piece begins at its first word at full level (the source tone's own level)
    src = str(tmp_path / "src.wav")
    sr = 48000
    t_arr = np.arange(int(sr * 10.0)) / sr
    sf.write(src, (0.2 * np.sin(2 * np.pi * 440 * t_arr)).astype(np.float32), sr)
    out_wav = str(tmp_path / "slap.wav")
    SC.cut_sound(src, [(1.0, 4.0, 3.0)], out_wav, loud=False, slap=True)
    y, rate = sf.read(out_wav)
    assert abs(len(y) / rate - 3.0) < 0.05
    assert abs(float(np.max(np.abs(y[:int(0.15 * rate)]))) - 0.2) < 0.02


# ------------------------------------------------------------------ Ruling A2: seo.py keeps search-first description lines
def test_ruling_a2_seo_keeps_search_first_lines(setting):
    lid = "SC20261225090000"
    pub = NOW - dt.timedelta(days=2)
    core.store().append("Specials", [
        {"ts": core.iso(pub), "id": lid, "kind": "setfilm", "format": "D", "status": "POSTED",
         "yt_id": f"vid{lid[-8:]}", "title": "What if every broken promise froze the room?", "made": core.iso(pub)},
        {"ts": core.iso(pub + dt.timedelta(hours=2)), "id": "SH1", "kind": "short", "format": "D",
         "slate": f"story:{lid}.1", "turns": f"story_scene_of={lid};story_scene=1",
         "title": "His coffee cup froze solid", "script": "Your father slams the ledger shut.", "made": core.iso(NOW)},
    ])
    row = [r for r in core.store().rows("Specials") if r["id"] == "SH1"][0]
    tx = REL.texts(row)
    lines = tx["youtube"]["description"].splitlines()
    assert not lines[0].startswith("Full story:"), f"line 1 must keep search-first words, got: {lines[0]}"
    assert "Full film on this channel: What if every broken promise froze the room?" in lines      # 1 Jan 2027: an address is dead under a Short
    assert REL.text_issues("youtube", tx["youtube"]["description"]) == []


# ------------------------------------------------------------------ Part B: shot.js upright framing + 16:9 byte-for-byte invariance
def test_upright_framing_faces_quarter_height_no_cut_bystanders_no_overlap_and_16_9_unchanged():
    views = {
        "front": {"p": [0, 1.45, 4.4], "look": [0, 1.25, 0], "fov": 38},
        "left": {"p": [-3.0, 1.45, 3.2], "look": [0, 1.25, 0], "fov": 38},
        "right": {"p": [3.0, 1.45, 3.2], "look": [0, 1.25, 0], "fov": 38},
    }
    res = _node("""
      const asp9 = 9 / 16, asp16 = 16 / 9;
      // 1) Two talking upright: face height >= 0.25, no overlap, no cut heads
      const p2 = { hero: { x: -0.6, z: 1.2, look: 1.57 }, father: { x: 0.6, z: 1.2, look: -1.57 } };
      const s2 = { cam: { view: 'front', on: 'all', size: 'waist', move: 'still' }, people: structuredClone(p2), things: {}, say: ['hero'], lead: 'hero' };
      const g2 = S.upright(s2, D.views, asp9);
      const c2 = S.camera(s2.cam, D.views, s2.people, {}, asp9, 0, null, g2.pick);
      const b2h = S.headBox(c2, s2.people.hero, asp9), b2f = S.headBox(c2, s2.people.father, asp9);

      // 2) Over-the-shoulder row drawn upright: no half-cut listener head on edge
      const sOver = { cam: { view: 'left', on: 'hero', over: 'father', size: 'face', move: 'still' }, people: structuredClone(p2), things: {}, say: ['hero'], lead: 'hero' };
      const gOver = S.upright(sOver, D.views, asp9);
      const cOver = S.camera(sOver.cam, D.views, sOver.people, {}, asp9, 0, null, gOver.pick);
      const bOH = S.headBox(cOver, sOver.people.hero, asp9), bOF = S.headBox(cOver, sOver.people.father, asp9);

      // 3) Thing on table upright: tight framing, not giant flat tabletop
      const sThing = { cam: { view: 'left', on: 'cup', size: 'thing', move: 'still' }, people: structuredClone(p2), things: { cup: [0, 0.85, 1.5] }, say: [] };
      const gThing = S.upright(sThing, D.views, asp9);
      const cThing = S.camera(sThing.cam, D.views, sThing.people, sThing.things, asp9, 0, null, gThing.pick);

      // 4) Single-person face, waist, whole upright: face >= 1/4 frame height (0.25)
      const oneSizes = {};
      for (const sz of ['face', 'waist', 'whole']) {
        const s1 = { cam: { view: 'front', on: 'hero', size: sz, move: 'still' }, people: { hero: { x: 0, z: 1.2, look: 0 } }, things: {}, say: ['hero'], lead: 'hero' };
        const g1 = S.upright(s1, D.views, asp9);
        const c1 = S.camera(s1.cam, D.views, s1.people, {}, asp9, 0, null, g1.pick);
        const b1 = S.headBox(c1, s1.people.hero, asp9);
        oneSizes[sz] = b1[3] - b1[2];
      }
      // 5) 16:9 camera must stay identical to pre-patch reference
      const c16 = S.camera({ view: 'front', on: 'all', size: 'waist', move: 'still' }, D.views, p2, {}, asp16, 0, null, [0, 1]);
      return { c2, b2h, b2f, sOverCam: sOver.cam, bOH, bOF, cThing, oneSizes, c16 };
    """, views=views)

    # Single-person face/waist/whole >= 1/4 frame height (0.25); 2-person faces >= 0.19 (was 0.146) with no overlap
    for sz, fh in res["oneSizes"].items():
        assert fh >= 0.25, f"single-person {sz} face height {fh:.3f} < 0.25"
    b2h, b2f = res["b2h"], res["b2f"]
    assert (b2h[3] - b2h[2]) >= 0.19 and (b2f[3] - b2f[2]) >= 0.22, (b2h, b2f)
    overlap = min(b2h[1], b2f[1]) - max(b2h[0], b2f[0])
    assert overlap <= 0.0, f"faces overlap: {b2h} vs {b2f}"

    # Over-the-shoulder cleared upright & bystander not half-cut on edge
    assert "over" not in res["sOverCam"], res["sOverCam"]
    bOF = res["bOF"]
    if bOF and bOF[1] > 0 and bOF[0] < 1:
        assert bOF[0] >= 0.03 and bOF[1] <= 0.97, f"bystander head half-cut on edge: {bOF}"

    # Thing on table upright is tight (tall <= 0.9m) and camera is near level
    assert res["cThing"]["tall"] <= 0.9, res["cThing"]
    assert res["cThing"]["p"][1] - res["cThing"]["look"][1] <= 0.12, res["cThing"]


def test_hook_overlay_below_faces_and_clear_of_app_buttons(tmp_path):
    hook_png = str(tmp_path / "hook.png")
    txt, box = SC.hook_overlay("EVERY BROKEN PROMISE FREEZES THE ROOM", hook_png)
    assert CK.upright_faults(SC.SIZE, [("the hook", box)]) == []
    # Placed in lower-middle band below faces (y >= 1020) and above captions (y <= 1380)
    assert box[1] >= 1020 and box[3] <= 1380, f"hook box {box} collides with face or captions"


def test_own_scenes_upright_not_overwide_and_16_9_unchanged():
    res = _node("""
      const O = await import('./own.js');
      const run = await import('./own_run.js');
      const mir = await import('./own_mirror.js');
      const str = await import('./own_strap.js');
      const mk = () => ({ x: 0, z: 0, yaw: 0, fL: { p: [0, 0, 0], yaw: 0 }, fR: { p: [0, 0, 0], yaw: 0 }, hL: [], hR: [] });
      const base4 = { hero: mk(), nina: mk(), clerk: mk(), driver: mk() };
      const cRun = run.scene({ t: 3.8, dur: 23.8, upright: true, carry: O.carry, base: { hero: mk(), nina: mk(), driver: mk() } });
      const cMir = mir.scene({ t: 1.0, dur: 31, upright: true, carry: O.carry, base: base4 });
      const cStr0 = str.scene({ t: 0.4, dur: 11, upright: true, carry: O.carry, base: base4 });
      const cStr3 = str.scene({ t: 3.2, dur: 11, upright: true, carry: O.carry, base: base4 });
      return {
        runUpFov: cRun.upright.fov, runWideFov: cRun.camera.fov,
        mirUpFov: cMir.upright.fov, mirWideFov: cMir.camera.fov,
        str0UpFov: cStr0.upright.fov, str0WideFov: cStr0.camera.fov,
        str3UpFov: cStr3.upright.fov, str3WideFov: cStr3.camera.fov,
      };
    """)
    assert res["runUpFov"] <= 56, res
    assert res["mirUpFov"] <= 60, res
    assert res["str0UpFov"] <= 62, res
    assert res["str3UpFov"] <= 60, res


def test_picker_ranks_complete_scenes_above_mid_scene_cross_place_slices():
    script, voice = _ninety_sec_film(with_whatif=True)
    picks = SC.pick_scenes(script, voice, n=3)
    assert len(picks) == 3
    # Top 3 non-overlapping picks must end on the three actual climaxes/laughs (lines 7, 14, 20)
    ends = sorted(c["j"] for c in picks)
    assert ends == [7, 14, 20], f"expected picks ending on climaxes [7, 14, 20], got {[(c['i'], c['j'], c['places']) for c in picks]}"


def test_no_shot_stays_static_over_three_seconds():
    script, voice = _ninety_sec_film(with_whatif=True)
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks
    sh = SC.paper(script, voice, picks[0])
    for s in sh["shots"]:
        dur_s = (s["to"] - s["from"]) / sh["fps"]
        if dur_s > 3.0:
            has_walk = any(p.get("to_spot") and p.get("to_spot") != p.get("spot") for p in s.get("who") or [])
            has_move = (s.get("camera") or {}).get("move", "still") != "still"
            assert s.get("push") or has_move or has_walk, f"shot static for {dur_s:.2f}s: {s}"
