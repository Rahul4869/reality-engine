"""v9.1 paid-call counter: produces ONE episode with the fakes and counts every call that is paid in real life (text-model calls by role, vision checks,
images, image-to-video, TTS requests, batch submissions). Frozen clock + fixed slot, so the count is reproducible."""
import collections, datetime as dt

FROZEN = dt.datetime(2026, 11, 5, 9, 30, 7, tzinfo=dt.timezone.utc)

def watch(monkeypatch):
    """Count every call that is paid in real life from here on (the returned Counter fills as production runs)."""
    from whatifs import models as M, media as MD
    c = collections.Counter()
    ra = M.ask
    def ask(role, *a, **k): c["text:" + str(role)] += 1; return ra(role, *a, **k)
    monkeypatch.setattr(M, "ask", ask)
    for mod in __import__("sys").modules.values():
        if getattr(mod, "__name__", "").startswith("whatifs.") and getattr(mod, "ask", None) is ra: monkeypatch.setattr(mod, "ask", ask)
    rv = M.ask_vision; monkeypatch.setattr(M, "ask_vision", lambda *a, **k: (c.update(["vision"]), rv(*a, **k))[1])
    rs = MD.still; monkeypatch.setattr(MD, "still", lambda *a, **k: (c.update(["image_premium" if k.get("premium") else "image"]), rs(*a, **k))[1])
    rn = MD.animate; monkeypatch.setattr(MD, "animate", lambda *a, **k: (c.update(["clip_kling" if k.get("hero") else "clip"]), rn(*a, **k))[1])
    rr = MD.restyle; monkeypatch.setattr(MD, "restyle", lambda *a, **k: (c.update(["restyle"]), rr(*a, **k))[1])      # v12 DRAWN-b (3.5): every restyled piece bought
    from whatifs import anim as AN                                   # v10.2: reference-locked start frames from Google's image model are a paid call too
    rg = AN.gemini_image; monkeypatch.setattr(AN, "gemini_image", lambda *a, **k: (c.update(["image_ref"]), rg(*a, **k))[1])
    if hasattr(M, "ask_batch"):
        rb = M.ask_batch; monkeypatch.setattr(M, "ask_batch", lambda *a, **k: (c.update(["batch"]), rb(*a, **k))[1])
    rw = M.ask_watch                                                 # v12 V1c: the judged floor's doorway - a look of a first-time viewer is a paid call (a judge's file changed BY DESIGN)
    monkeypatch.setattr(M, "ask_watch", lambda role, *a, **k: (c.update(["watch:" + str(role)]), rw(role, *a, **k))[1])
    rvv = M.ask_video                                                # Duet job 8 B3 (the tools join part B): the stranger's look and hearing are paid calls - counted as video:<role>
    def ask_video_(*a, **k): c["video:" + str(k.get("role", a[5] if len(a) > 5 else "gem_flash"))] += 1; return rvv(*a, **k)
    monkeypatch.setattr(M, "ask_video", ask_video_)
    # v12 V2c-b2b: two kinds of paid call the counter never saw, because other modules hold their own name for the function - the key art (the thumbnail,
    # its runner-up; until this batch also two reel covers) and a voice job (the narration; until this batch also one per cut-down reel).
    import sys
    from whatifs import voice as V
    def still_(*a, **k): c["image_premium" if k.get("premium") else "image"] += 1; return rs(*a, **k)
    rv_ = V.narrate
    def narrate_(*a, **k): c["voice_job"] += 1; return rv_(*a, **k)
    for mod in list(sys.modules.values()):
        if not getattr(mod, "__name__", "").startswith("whatifs.") or mod is MD: continue
        if getattr(mod, "still", None) is rs: monkeypatch.setattr(mod, "still", still_)
        if getattr(mod, "narrate", None) is rv_: monkeypatch.setattr(mod, "narrate", narrate_)
        if getattr(mod, "ask_video", None) is rvv: monkeypatch.setattr(mod, "ask_video", ask_video_)
    return c

def count(monkeypatch, tmp_path):
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import core, manage as MG, episode as EP
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    monkeypatch.setattr(EP, "now_utc", lambda: FROZEN)
    c = watch(monkeypatch)
    slot = (FROZEN + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = EP.produce(slot)
    return dict(c), r

# v10.2 (owner decision 9 Nov 2026, option C + the Feature Contract): the ONLY paid calls allowed beyond the v9 baseline.
V102_ADDED = {"clip_kling": 1,      # 4 animated scenes instead of 3 (Kling on fal)
              "image_ref": 4,       # one reference-locked start frame per animated scene (Google image model)
              "text:critic": 1,     # the 6-point creative self-review (Gemini judge)
              "image": 3,           # the 4 scenes sit at the retention cliffs, so up to 3 more shots carry their own picture (FLUX, about Rs 0.6 each)
              "clip": 1}            # one more living still where a scene slot displaced the opening layout (about Rs 2)

# v11 Stage B (room v2, owner-approved 9 Nov 2026): role memos + objections are gone (fewer calls); these are the ONLY additions.
def V11_ADDED():
    from whatifs.core import S
    j = S("JURY_ORDERINGS", int); slots = S("JOKE_SLOTS", int)
    return {"text:writer": S("ROOM_V2_DRAFTS", int) - 1,      # 3 diverse drafts instead of 1 (Opus)
            "text:rewrite": 1,                                # the one checklist revision
            "text:punchup": 1,                                # one call writes every joke slot's alternatives (Sonnet)
            "text:jury": j + slots,                           # Gemini Pro: drafts (both orders) + one ranking per joke slot
            "text:jury_flash": j,                             # Gemini Flash: drafts only
            "text:jury_claude": j + slots,                    # Claude Sonnet (never the writer): drafts + joke slots
            "image": 1}                                       # a v2 script can plan one more shot than the v1 fake (+Rs 0.5)

# v11.1 (hard enforcement): ONE mandatory rewrite when retention / marker problems remain after the last rewrite (enforce.fix_all, ~Rs 2).
V111_ADDED = {"text:rewrite": 1}

# v12 V1 (the viewer's seat): number graphics that leave the opening become pictures. Where the opening or the repetition guard wants a fresh one it is
# a paid still (under Rs 1): 2 in the fake episode. No text call is added (the numbers problem rides on the ONE mandatory rewrite that already exists).
V12V1_ADDED = {"image": 2}

# v12 V1b (the layman test): the promise line-up - one small call to a cheap reader of each model family, once per video (saved with the plan).
V12V1B_ADDED = {"text:probe_gemini": 1, "text:probe_claude": 1}

# v12 V4b (step 3b): the launch flagship's sequel record - ONE call (salvo.seal; route "sequel"; costguard line salvo_sequel), only in the flagship's production.
V4B_FLAGSHIP_ADDED = {"text:sequel": 1}

# v12 V4b (step 7): the psyche tags - ONE call a long video and ONE a Short (psyche.tag; route "psyche"; costguard line psyche_tags), only with
# PSYCHE_TAGS_ON (the older tests run with it FALSE: conftest's OLD_V4B); the early tag of step 7b is a second call only when a drive led 2 of the last 4.
V4B_PSYCHE_ADDED = {"text:psyche": 1}
V4B_DEPTH_ADDED = {"text:depth": 1}          # v12 V4b step 8a: the depth pass (a launch pair video while the lane is open; documented, no test reads the V4B_ dicts)
V4B_CHALLENGER_ADDED = {"text:challenger": 1}          # v12 V4b step 8b: per card drawn (hook, title: a long video; short: a Short) while the lane is open; a Short adds the second jury (short_first_line_jury: two judges x JURY_ORDERINGS orders on two sentences)

# v12 V2c-b2b1 (the opening): what a long video that opens on its Short's footage NO LONGER pays, against one that opens on pictures of its own (a video
# under an override; every video of the older tests, which run with the ladder off - so the baseline above is unchanged). tests/test_v12_opening_e2e.py
# makes both and compares.
V12V2CB2B_REMOVED = {"clip_kling": 1,     # the animated scene at second 0: the Short's footage is there, already paid (about Rs 39)
                     "image_ref": 1,      # ... and its reference-locked start frame (about Rs 6)
                     "text:hooks": 1,     # the hook lab's ten lines: the first line is the Short's own hook (measured where the Short's hook holds a question or a 'you'; on V4's C25 road the lab runs - the estimate carries its line as a ceiling, V4b step 0b)
                     "text:critic": 1}    # ... and the judge of those ten lines

# v12 V2c-b2b (the cut-downs): since this batch the counter also sees the key art and the voice jobs (always paid, never counted: other modules hold their
# own name for the function). As the code made them BEFORE this batch - measured on the accepted code of V2c-b2b1 with this counter:
V12V2CB2C_COUNTED = {"image_premium": 4,     # the thumbnail, its runner-up and two reel covers
                     "voice_job": 5}         # the narration and one voice job per cut-down reel
# ... and what a long video NO LONGER pays, because it makes no cut-down reels (measured: every other count is unchanged):
V12V2CB2C_REMOVED = {"text:reels": 1,        # the cut-downs' planning call (the editing model)
                     "image_premium": 2,     # two reel covers of premium key art
                     "voice_job": 4}         # four reels spoken again by the voices

# v12 V2d (the money and the model): NO paid call is added and none is removed. What changed is what a call BUYS and what the estimate says about it:
# a hero clip is bought by the second (its Cost_Log units are seconds), and every key this counter counts is named by a line of the one cost model
# (`whatifs/costguard.py:lines`, field `calls`) - `tests/test_v12_money.py` makes whole productions and compares the two call by call: clip_kling,
# image_ref, image_premium and voice_job must be EQUAL to their lines (4 / 4 / 2 / 1 for a long video on its own pictures, 3 / 3 / 2 / 1 for one about a
# promoted Short), image and clip may not exceed theirs, and every text call needs the writing line.
# v12 V2d-b (the ladder's rules): a shot of real footage that breaks the stock rules becomes a PICTURE OF OUR OWN (never first, never two in a row, only on
# a line of 2 to 4 seconds, a tenth of the film at most). The offline Director asks for real footage on every seventh line; in the fake episode two of them
# sit on lines too long for an anchor (up to 3 more paid stills). And A CHARACTER IS DRAWN OR ABSENT: the tiny line of a character without approved art is
# no longer a free cutaway with a drawn shape - it is a picture line like any other and may get a picture of its own (up to 7 more in the fake episode,
# which has no approved cast). Under Rs 1 each, about Rs 6 a video at most; a still is a ceiling of the estimate's stills line. Counted with this counter:
# 26 before, 36 now; every other count is unchanged. (Letting such a line re-use the picture before instead - no picture bought - was tried while
# building and raised the flash-safety check on one offline episode: BUILD_STATE, open issue 164.)
V12V2DB_ADDED = {"image": 10}

# v12 V1c (the judged floor): ONE session per long video - each of the two first-time viewers looks twice (the openings in one order, then reversed). Counted
# by this counter on the offline long video with the floor on (tests/test_v12_floor.py, a whole production): watch:floor_gemini 2, watch:floor_claude 2,
# nothing else new. Its money is the line "floor" of the cost model. (The older tests run with the floor off: tests/conftest.py, OLD_VIEW.)
V12V1C_ADDED = {"watch:floor_gemini": 2, "watch:floor_claude": 2}

# v12 DRAWN-b (the look bar): ONE session per finished film - one strong judge (the Board's Claude chain) sees twelve pictures of the film beside the
# owner's reference sheets, its flattened twin and the rejected video's; at most two in one production pass (a first fail, then the session after its free
# fix). Its money is the line "look" of the cost model (calls {"watch:look_claude": 2}, a ceiling). The older tests run with the bar off: tests/conftest.py, OLD_LOOK.
V12DRAWNB_ADDED = {"watch:look_claude": 2}
# v12 B8 step 16 (R1 101, 117): the drawn scenes' blind judge looks through the same doorway (models.ask_watch, role scene_judge) - counted here as
# watch:scene_judge, at most DRAWN_JUDGE_MAX (6) a video of the drawn arm; its money is the line "drawn_judge" of the cost model. The older tests run with it off
# (tests/conftest.py, OLD_LEARN); its own tests: tests/test_v12_learn_16.py.
V12B8_JUDGE_ADDED = {"watch:scene_judge": 6}
# v12 F305: the same judge's second look at a free-written scene (role scene_turn, the same doorway) - counted here as watch:scene_turn, at most
# DRAWN_TURN_MAX (2) a video of the drawn arm; its money is the line "drawn_turn" of the cost model. MEASURED on the offline production of
# tests/test_v12_f305.py (test_offline_a_free_scene_survives_both_looks): 1 (TYPED_GJ_J5). The older tests run with it off (tests/conftest.py, OLD_TURN).
V12F305_TURN_ADDED = {"watch:scene_turn": 1}

# v12 V4 (Finance, the boost that ends by itself): while the Claude credit's lane is open and THINK_BOOST_VARIANTS is 2, a Short asks two more scripts of
# its writers (the blind jury sees five). Counted on a Short with the lane open (tests/test_v12_strategy.py); a long video is unchanged, and with the lane
# closed - the older tests, the default - a Short is unchanged too. Its money is the line "boost_variants" of the cost model.
V12V4_ADDED = {"text:short_writer": 2}

# The tools join part B (the desk's word, 12 Dec): the stranger's look and hearing of a finished long film are two calls of models.ask_video on the Pro
# route (whatifs/stranger.py:114, the same on 8015d81: OLD calls). 0bdf990 began counting ask_video as video:<role> (above) without recording them here;
# their money is the cost model's long stranger lines (whatifs/costguard.py:324-326, {"video:gem_pro": 1} each, the look and the hearing).
V12_TOOLS_B_COUNTED = {"video:gem_pro": 2}

# C1a (the turn map, 22 Dec 2026): a plan with a fault in its turn or its chapter names is asked for ONCE more (turnmap.plan); a good plan costs nothing more, and a script
# whose turn lies outside its range is mended inside the ONE mandatory rewrite that already exists (enforce.fix_all). Its money is part of the writing line of the cost
# model (role bible). NOT in the allowed base: the offline plan is a good one, so a default run makes none. tests/test_c1a_turn_map.py makes both films and compares.
C1A_ADDED = {"text:bible": 1}

def allowed_base(base):
    out = dict(base)
    for k, v in V12V2CB2C_COUNTED.items(): out[k] = out.get(k, 0) + v
    for k, v in V12V2CB2C_REMOVED.items(): out[k] = out.get(k, 0) - v
    for k, v in V102_ADDED.items(): out[k] = out.get(k, 0) + v
    for k, v in V11_ADDED().items(): out[k] = out.get(k, 0) + v
    for k, v in V111_ADDED.items(): out[k] = out.get(k, 0) + v
    for k, v in V12V1_ADDED.items(): out[k] = out.get(k, 0) + v
    for k, v in V12V1B_ADDED.items(): out[k] = out.get(k, 0) + v
    for k, v in V12V2DB_ADDED.items(): out[k] = out.get(k, 0) + v
    for k, v in V12V1C_ADDED.items(): out[k] = out.get(k, 0) + v
    for k, v in V12DRAWNB_ADDED.items(): out[k] = out.get(k, 0) + v
    for k, v in V12_TOOLS_B_COUNTED.items(): out[k] = out.get(k, 0) + v      # the tools join part B: counted, not new
    return out

