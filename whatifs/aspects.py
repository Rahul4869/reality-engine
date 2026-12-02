"""The aspect map: every aspect of a release and of the channel as one list of data - its owner department, its measure, its checks or the reason it has none - and the Observatory's sheet on the same rows. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json, statistics
from whatifs.core import S, store, now_utc, parse_iso
from whatifs.org import DEPARTMENTS

# TABLE A of the V5 memo: 24 rows; every show check of the contract sits on exactly one row. A08 holds the three judges of the whole film
# (owners_cut, self_review, breakout_bar) because a film is first its story - the row is not "story only".
ASPECTS = [
    {"id": "A01", "name": "idea", "owner": "D4", "measure": "the premise's evidence and the research behind it", "checks": ("idea_evidence", "research", "brain_playbook", "no_retired"), "advisory": ""},
    {"id": "A02", "name": "title", "owner": "D5", "measure": "the title's own check", "checks": ("titles",), "advisory": ""},
    {"id": "A03", "name": "thumbnail", "owner": "D5", "measure": "the thumbnail's check and the one story of thumbnail and opening", "checks": ("thumbnails", "one_story"), "advisory": ""},
    {"id": "A04", "name": "the first 3 seconds", "owner": "D13", "measure": "what the viewer sees and hears before second 3", "checks": ("cold_open", "hook_lab", "short_open", "opening_footage", "opening_shown"), "advisory": ""},
    {"id": "A05", "name": "the first 30 seconds", "owner": "D13", "measure": "re-hooks and the judged first minute", "checks": ("retention", "viewer_floor"), "advisory": ""},
    {"id": "A06", "name": "the promise kept", "owner": "D13", "measure": "the promise shown early and paid", "checks": ("viewer_promise", "promise_paid"), "advisory": ""},
    {"id": "A07", "name": "plain words", "owner": "D13", "measure": "words a layman knows", "checks": ("viewer_plain", "viewer_probe", "short_plain"), "advisory": ""},
    {"id": "A08", "name": "story shape", "owner": "D4", "measure": "the format's shape, its beats, and the three judges of the whole film", "checks": ("format_kept", "short_shape", "time_ladder", "emotion_beat", "send_and_awe", "grimm_prototype", "owners_cut", "self_review", "breakout_bar"), "advisory": ""},
    {"id": "A09", "name": "pace and pauses", "owner": "D13", "measure": "breath, punch lines and the spacing of impacts", "checks": ("viewer_breath", "joke_density", "impact_map"), "advisory": ""},
    {"id": "A10", "name": "voice", "owner": "D7", "measure": "the designed voices and the maker's line", "checks": ("designed_voices", "makers_line"), "advisory": ""},
    {"id": "A11", "name": "sound and music", "owner": "D7", "measure": "the music bed and a Short's first sound", "checks": ("music_bed", "short_sound"), "advisory": ""},
    {"id": "A12", "name": "pictures and place", "owner": "D6", "measure": "picture quality, change, real footage and the viewer inside the place", "checks": ("slop_guard", "visual_change", "stock_share", "viewer_inside"), "advisory": ""},
    {"id": "A13", "name": "camera", "owner": "D6", "measure": "the camera's path as planned and as shown", "checks": ("camera_path", "camera_shown"), "advisory": ""},
    {"id": "A14", "name": "animation", "owner": "D6", "measure": "motion that is real, alive, and drawn where it explains", "checks": ("animation", "real_motion", "no_frozen_frames", "living_characters", "aliveness", "moving_share", "short_moving", "drawn_plan", "drawn_shown"), "advisory": ""},
    {"id": "A15", "name": "captions", "owner": "D6", "measure": "the words burned into the picture", "checks": (), "advisory": "no check reads the words burned into the picture yet; the Observatory's sheet counts them in others' videos (traits t07, t35, t36)"},
    {"id": "A16", "name": "numbers", "owner": "D13", "measure": "numbers a viewer can hold and claims with a source", "checks": ("viewer_numbers", "exhibits", "evidence_first"), "advisory": ""},
    {"id": "A17", "name": "the ending and the pull to the next video", "owner": "D4", "measure": "the format's ending, the verdict line, the tease and the asks", "checks": ("end_tease", "format_ending", "verdict_line", "audience_asks"), "advisory": ""},
    {"id": "A18", "name": "length", "owner": "D1", "measure": "the seconds of the finished film", "checks": (), "advisory": "the length is set by the format and RUNTIME_MAX_SEC; whether it is the right length only our own viewers' numbers say (D10), no check judges it"},
    {"id": "A19", "name": "description and chapters", "owner": "D5", "measure": "chapters and every field of the release sheet that code sets", "checks": ("chapters", "release_sheet"), "advisory": ""},
    {"id": "A20", "name": "the pinned comment", "owner": "D9", "measure": "the first comment under the video", "checks": (), "advisory": "code posts the comment; nothing reads back whether it is pinned or what it earned"},
    {"id": "A21", "name": "the Short and its link", "owner": "D10", "measure": "every long video grows from a Short the promote rule took", "checks": ("topic_ladder",), "advisory": ""},
    {"id": "A22", "name": "upload day and cadence", "owner": "D1", "measure": "the days and the number a month", "checks": (), "advisory": "the days are the owner's own cell (PUBLISH_DAYS); the number a month is Strategy's rule SLOTS, judged on the scoreboard and not by a check"},
    {"id": "A23", "name": "the channel page", "owner": "D9", "measure": "banner, description, sections, the trailer", "checks": (), "advisory": "set by hand at the launch (B10's runbook); nothing reads the page back yet"},
    {"id": "A24", "name": "variety across uploads", "owner": "D4", "measure": "no script, no Short and no verdict like the last ten", "checks": ("originality", "short_kept", "verdict_style", "look_variety", "short_variety"), "advisory": ""},
]

# TABLE Q of the V5 memo: the Observatory's sheet - 22 closed questions (kind enum, num or yn); nobody types free text
QUESTIONS = {
    "q01": {"ask": "What fills the picture in the first second?", "kind": "enum", "values": ("face", "person_far", "hands", "object", "place", "text_only", "animation", "screen_recording", "other")},
    "q02": {"ask": "Are words written on the picture in the first second?", "kind": "yn"},
    "q03": {"ask": "Is the picture already moving in the first second?", "kind": "yn"},
    "q04": {"ask": "At which second is the first spoken word heard? 61 if none in the part you see.", "kind": "num", "lo": 0, "hi": 61},
    "q05": {"ask": "Who speaks first?", "kind": "enum", "values": ("narrator_unseen", "person_on_screen", "character", "many", "none")},
    "q06": {"ask": "Whom is the first sentence about: the viewer (you), someone else (they), we, I, or nobody?", "kind": "enum", "values": ("you", "they", "we", "i", "none")},
    "q07": {"ask": "Is the first spoken sentence a question?", "kind": "yn"},
    "q08": {"ask": "At which second is the first number said or shown? 61 if none.", "kind": "num", "lo": 0, "hi": 61},
    "q09": {"ask": "How is the video's promise made in the first 15 seconds?", "kind": "enum", "values": ("said", "text", "shown_in_picture", "said_and_shown", "none")},
    "q10": {"ask": "At which second is the promise clear? 61 if never in the part you see.", "kind": "num", "lo": 0, "hi": 61},
    "q11": {"ask": "How many different places are shown?", "kind": "enum", "values": ("one", "two_to_three", "many")},
    "q12": {"ask": "How many cuts are there in the first 30 seconds?", "kind": "num", "lo": 0, "hi": 60},
    "q13": {"ask": "How many seconds does the longest unbroken shot last?", "kind": "num", "lo": 0, "hi": 60},
    "q14": {"ask": "Does the camera stand still, move, or both?", "kind": "enum", "values": ("still", "moving", "both")},
    "q15": {"ask": "Is the opening seen through the viewer's own eyes (first person)?", "kind": "yn"},
    "q16": {"ask": "What kind of picture is it?", "kind": "enum", "values": ("live_action", "animation_2d", "animation_3d", "stop_motion", "screen_or_game", "mixed")},
    "q17": {"ask": "Are captions burned into the picture, and how do they appear?", "kind": "enum", "values": ("none", "sentence", "word_by_word")},
    "q18": {"ask": "Is there music under the voice?", "kind": "yn"},
    "q19": {"ask": "Is there a sound effect in the first 3 seconds?", "kind": "yn"},
    "q20": {"ask": "Is a number shown on screen in the first 10 seconds?", "kind": "yn"},
    "q21": {"ask": "How many people are seen?", "kind": "enum", "values": ("none", "one", "two", "many")},
    "q22": {"ask": "If the video ends inside the part you see, how does it end?", "kind": "enum", "values": ("loop_back", "question", "cliffhanger", "payoff_then_stop", "call_to_action", "not_seen")},
}

# TABLE T of the V5 memo: 42 yes / no traits, each computed by code from one question and placed on a row of the map; a trait with rule "" has no
# sentence of ours (a pattern on it is filed and parked). The two ending traits are for a Short: the watcher sees the first 60 seconds.
TRAITS = [
    {"id": "t01", "name": "open_face", "q": "q01", "test": ("in", ("face",)), "aspect": "A04", "for": "", "dept": "", "metric": "", "rule": ""},
    {"id": "t02", "name": "open_hands", "q": "q01", "test": ("in", ("hands",)), "aspect": "A04", "for": "", "dept": "director", "metric": "open", "rule": "Open on hands doing the thing the video is about, close enough to fill the frame."},
    {"id": "t03", "name": "open_object", "q": "q01", "test": ("in", ("object",)), "aspect": "A04", "for": "", "dept": "director", "metric": "open", "rule": "Open on the one object the story turns on, filling the frame, before any person is seen."},
    {"id": "t04", "name": "open_place", "q": "q01", "test": ("in", ("place",)), "aspect": "A04", "for": "", "dept": "director", "metric": "open", "rule": "Open on the place itself, wide, so the viewer knows where they are before a word is said."},
    {"id": "t05", "name": "open_text_only", "q": "q01", "test": ("in", ("text_only",)), "aspect": "A04", "for": "", "dept": "", "metric": "", "rule": ""},
    {"id": "t06", "name": "open_animation", "q": "q01", "test": ("in", ("animation",)), "aspect": "A14", "for": "", "dept": "", "metric": "", "rule": ""},
    {"id": "t07", "name": "text_at_0", "q": "q02", "test": ("yes",), "aspect": "A15", "for": "", "dept": "packager", "metric": "open", "rule": "Put the video's promise on screen as a few large words in the first second."},
    {"id": "t08", "name": "moving_at_0", "q": "q03", "test": ("yes",), "aspect": "A04", "for": "", "dept": "director", "metric": "open", "rule": "Let the first picture already be in motion when the video starts; never open on a still."},
    {"id": "t09", "name": "voice_in_1s", "q": "q04", "test": ("le", 1), "aspect": "A10", "for": "", "dept": "writer", "metric": "open", "rule": "Start the first spoken sentence inside the first second, with no silent lead-in."},
    {"id": "t10", "name": "voice_after_3s", "q": "q04", "test": ("ge", 3), "aspect": "A09", "for": "", "dept": "director", "metric": "open", "rule": "Hold the first three seconds without speech and let the picture and its sound make the promise."},
    {"id": "t11", "name": "narrator_unseen", "q": "q05", "test": ("in", ("narrator_unseen",)), "aspect": "A10", "for": "", "dept": "", "metric": "", "rule": ""},
    {"id": "t12", "name": "speaker_on_screen", "q": "q05", "test": ("in", ("person_on_screen",)), "aspect": "A10", "for": "", "dept": "", "metric": "", "rule": ""},
    {"id": "t13", "name": "character_speaks", "q": "q05", "test": ("in", ("character",)), "aspect": "A10", "for": "", "dept": "showrunner", "metric": "hold", "rule": "Let a character of the cast speak the first line in their own voice, not the narrator."},
    {"id": "t14", "name": "says_you", "q": "q06", "test": ("in", ("you",)), "aspect": "A07", "for": "", "dept": "writer", "metric": "open", "rule": "Speak to the viewer as \"you\" in the first sentence and keep \"you\" as its subject."},
    {"id": "t15", "name": "says_they", "q": "q06", "test": ("in", ("they",)), "aspect": "A07", "for": "", "dept": "writer", "metric": "open", "rule": "Tell the first sentence about a named someone else, in the third person, and bring in \"you\" only later."},
    {"id": "t16", "name": "says_i_or_we", "q": "q06", "test": ("in", ("i", "we")), "aspect": "A07", "for": "", "dept": "writer", "metric": "open", "rule": "Tell the first sentence in the first person, as something \"I\" or \"we\" are doing right now."},
    {"id": "t17", "name": "opens_on_question", "q": "q07", "test": ("yes",), "aspect": "A04", "for": "", "dept": "writer", "metric": "open", "rule": "Make the first spoken sentence a question the video then answers."},
    {"id": "t18", "name": "number_in_5s", "q": "q08", "test": ("le", 5), "aspect": "A16", "for": "", "dept": "writer", "metric": "open", "rule": "Say or show one concrete number inside the first five seconds."},
    {"id": "t19", "name": "no_number_in_60s", "q": "q08", "test": ("eq", 61), "aspect": "A16", "for": "", "dept": "writer", "metric": "hold", "rule": "Keep every number out of the first minute and let pictures carry the scale."},
    {"id": "t20", "name": "promise_in_picture", "q": "q09", "test": ("in", ("shown_in_picture", "said_and_shown")), "aspect": "A06", "for": "", "dept": "director", "metric": "open", "rule": "Show the video's promise as a picture in the first seconds instead of only saying it."},
    {"id": "t21", "name": "promise_only_said", "q": "q09", "test": ("in", ("said",)), "aspect": "A06", "for": "", "dept": "", "metric": "", "rule": ""},
    {"id": "t22", "name": "promise_as_text", "q": "q09", "test": ("in", ("text",)), "aspect": "A06", "for": "", "dept": "packager", "metric": "open", "rule": "Write the video's promise on screen as text in the opening and let the voice say something else."},
    {"id": "t23", "name": "promise_by_5s", "q": "q10", "test": ("le", 5), "aspect": "A06", "for": "", "dept": "writer", "metric": "open", "rule": "Make the video's promise clear before second five."},
    {"id": "t24", "name": "one_place", "q": "q11", "test": ("in", ("one",)), "aspect": "A12", "for": "", "dept": "director", "metric": "hold", "rule": "Keep the whole first minute in one place and let the camera explore it."},
    {"id": "t25", "name": "many_places", "q": "q11", "test": ("in", ("many",)), "aspect": "A12", "for": "", "dept": "director", "metric": "hold", "rule": "Move through at least four different places in the first minute."},
    {"id": "t26", "name": "cuts_fast", "q": "q12", "test": ("ge", 10), "aspect": "A09", "for": "", "dept": "director", "metric": "hold", "rule": "Cut at least every three seconds through the first half minute."},
    {"id": "t27", "name": "cuts_slow", "q": "q12", "test": ("le", 3), "aspect": "A09", "for": "", "dept": "director", "metric": "hold", "rule": "Use at most three cuts in the first half minute and let the shots run."},
    {"id": "t28", "name": "long_first_take", "q": "q13", "test": ("ge", 15), "aspect": "A13", "for": "", "dept": "director", "metric": "hold", "rule": "Let one unbroken shot of at least fifteen seconds carry the opening."},
    {"id": "t29", "name": "camera_moving", "q": "q14", "test": ("in", ("moving", "both")), "aspect": "A13", "for": "", "dept": "director", "metric": "open", "rule": "Keep the camera travelling through the opening shot; it never stands still."},
    {"id": "t30", "name": "camera_still", "q": "q14", "test": ("in", ("still",)), "aspect": "A13", "for": "", "dept": "director", "metric": "open", "rule": "Lock the camera off in the opening; only what is in the frame moves."},
    {"id": "t31", "name": "first_person", "q": "q15", "test": ("yes",), "aspect": "A13", "for": "", "dept": "director", "metric": "open", "rule": "Shoot the opening as the viewer's own eyes: first person, at eye height."},
    {"id": "t32", "name": "live_action", "q": "q16", "test": ("in", ("live_action",)), "aspect": "A12", "for": "", "dept": "", "metric": "", "rule": ""},
    {"id": "t33", "name": "animation", "q": "q16", "test": ("in", ("animation_2d", "animation_3d", "stop_motion")), "aspect": "A14", "for": "", "dept": "", "metric": "", "rule": ""},
    {"id": "t34", "name": "screen_or_game", "q": "q16", "test": ("in", ("screen_or_game",)), "aspect": "A12", "for": "", "dept": "", "metric": "", "rule": ""},
    {"id": "t35", "name": "captions_word_by_word", "q": "q17", "test": ("in", ("word_by_word",)), "aspect": "A15", "for": "", "dept": "packager", "metric": "hold", "rule": "Burn in captions that appear word by word with the voice."},
    {"id": "t36", "name": "captions_none", "q": "q17", "test": ("in", ("none",)), "aspect": "A15", "for": "", "dept": "packager", "metric": "hold", "rule": "Show no burned-in captions and keep the picture clean."},
    {"id": "t37", "name": "music_under_voice", "q": "q18", "test": ("yes",), "aspect": "A11", "for": "", "dept": "director", "metric": "hold", "rule": "Keep music under the voice from the first second."},
    {"id": "t38", "name": "sound_hit_in_3s", "q": "q19", "test": ("yes",), "aspect": "A11", "for": "", "dept": "director", "metric": "open", "rule": "Place one clear sound effect inside the first three seconds, on the picture's first change."},
    {"id": "t39", "name": "number_on_screen_10s", "q": "q20", "test": ("yes",), "aspect": "A16", "for": "", "dept": "packager", "metric": "open", "rule": "Show one number on screen, large, inside the first ten seconds."},
    {"id": "t40", "name": "no_person_seen", "q": "q21", "test": ("in", ("none",)), "aspect": "A12", "for": "", "dept": "director", "metric": "hold", "rule": "Show no person in the first minute; the place and the things in it are the subject."},
    {"id": "t41", "name": "ends_on_loop", "q": "q22", "test": ("in", ("loop_back",)), "aspect": "A17", "for": "short", "dept": "writer", "metric": "shorts", "rule": "End the Short so that its last line leads straight back into its first picture."},
    {"id": "t42", "name": "ends_open", "q": "q22", "test": ("in", ("question", "cliffhanger")), "aspect": "A17", "for": "short", "dept": "writer", "metric": "shorts", "rule": "End the Short on a new question, after its own promise is paid."},
]
# WHY 42 AND NEVER MORE THAN 51: the bar of step 7 multiplies the fluke chance by the number of traits. With ten pairs all one way that chance is
# 0.5 ** 10 = 0.000977; times 42 it is 0.041, under 0.05; times 52 it would be 0.0508 - ten pairs could then never be a pattern and the
# redesign's "at least 10 pairs" would be a lie.
T_MAX = 51


def on():
    """The aspect map is on (ASPECT_MAP_ON); FALSE = the check aspect_map is not applicable, no row asks, no line is written."""
    return S("ASPECT_MAP_ON", bool)

def placed():
    """The set of every check named on a row of the map."""
    return {c for a in ASPECTS for c in a["checks"]}

def unplaced():
    """The show checks of the contract on no row of the map (a later batch's new check). It fails nothing: check aspect_map names them in its PASS
    words until a design puts each on a row."""
    from whatifs import contract as CON
    from whatifs.org import rnd as RND
    have = placed()
    return tuple(f[0] for f in CON.FEATURES if f[0] not in RND.ORG_CHECKS and f[0] not in have)

def issues():
    """The problems of the map: a row without an owner department, a row with neither a check nor a written reason, a check the contract does not
    have, fewer than 24 distinct rows, a check on two rows; and of the sheet: more than T_MAX traits, a trait on no row or asking a missing
    question, a trial sentence the rulebook's own gate would refuse, a question that is not closed."""
    from whatifs import contract as CON
    known = {f[0] for f in CON.FEATURES}; p = []
    for a in ASPECTS:
        if a["owner"] not in DEPARTMENTS: p.append(f"aspect {a['id']} ({a['name']}) has no owner department")
        if not a["checks"] and len(str(a.get("advisory") or "").strip()) < 20: p.append(f"aspect {a['id']} ({a['name']}) has neither a check nor a reason")
        p += [f"aspect {a['id']} names check '{c}', which the contract does not have" for c in a["checks"] if c not in known]
    if len(ASPECTS) < 24 or len({a["id"] for a in ASPECTS}) != len(ASPECTS): p.append(f"the aspect map has {len(ASPECTS)} rows: 24 distinct rows are the floor")
    seen = {}
    for a in ASPECTS:
        for c in a["checks"]: seen[c] = seen.get(c, 0) + 1
    p += [f"check '{c}' sits on {n} rows: one row each" for c, n in seen.items() if n > 1]
    from whatifs import playbook as PB
    ids = {a["id"] for a in ASPECTS}
    if len(TRAITS) > T_MAX: p.append(f"the sheet has {len(TRAITS)} traits: above {T_MAX}, ten pairs can never be a pattern")
    p += [f"trait {t['id']} sits on aspect '{t['aspect']}', which the map does not have" for t in TRAITS if t["aspect"] not in ids]
    p += [f"trait {t['id']} asks question '{t['q']}', which the sheet does not have" for t in TRAITS if t["q"] not in QUESTIONS]
    bad = [t["id"] for t in TRAITS if t["rule"] and (not 20 <= len(t["rule"]) <= 240 or t["dept"] not in PB.DEPTS or t["metric"] not in PB.METRICS or PB.BAD.search(t["rule"]))]
    if bad: p.append("the rulebook's own gate would refuse the sentence of: " + ", ".join(bad))
    if any(q["kind"] not in ("enum", "num", "yn") for q in QUESTIONS.values()): p.append("a question of the sheet is not closed: every answer is a listed value, a number or yes / no")
    return p

# ------------------------------------------------------------------ evidence dates: a stale row asks for itself
GAPS_MAX = 2          # at most two rows ask at once, a row without evidence first: five rows have no check on day 1, and all five at once would take the whole week's questions

REOPENED = "asked again: the gap is still there"          # FIX-V5a (CR 5): the note rnd.refresh leaves on an ANSWERED question it opens again; a failed or died one it reopens is no evidence

def _answered(r, a):
    """FIX-V5c (CODEREVIEW_V5_2 3 b, RULINGS_U2j 3: None cells count for nothing): a watched pair is evidence for row `a` only when a question of
    one of a's traits is answered on both its sheets."""
    def sheet(s):
        try: d = json.loads(str(s or "") or "{}")
        except ValueError: return {}
        return d if isinstance(d, dict) else {}
    h, s = sheet(r.get("sheet_hit")), sheet(r.get("sheet_sib"))
    return any(h.get(t["q"]) is not None and s.get(t["q"]) is not None for t in TRAITS if t["aspect"] == a["id"])

def evidence_date(a, st=None, now=None):
    """The date of a row's newest evidence, computed, never typed: a check of the row judged on a film of ours (a PASS or a FAIL - "not applicable"
    is no evidence), or a research question about the row that was answered (it stays evidence when rnd.refresh opens it again), or a pair the Observatory watched when one of
    TABLE T's traits sits on the row (v12 V5 step 6). None when there is none."""
    st = st or store()
    led = [str(r.get("ts") or "") for r in st.rows("Feature_Ledger") if r.get("feature") in a["checks"] and r.get("status") in ("PASS", "FAIL")]
    asked = [str(r.get("asked_at") or "") for r in st.rows("Research_Agenda") if r.get("source") == "aspect" and r.get("ref") == a["id"] and r.get("asked_at")
             and (r.get("status") == "answered" or (r.get("status") == "open" and str(r.get("note") or "").startswith(REOPENED)))]
    seen = [str(r.get("collected") or "") for r in st.rows("Obs_Pairs") if r.get("state") == "watched" and _answered(r, a)] if any(t["aspect"] == a["id"] for t in TRAITS) else []
    ds = [d for d in (parse_iso(x) for x in led + asked + seen) if d is not None]
    return max(ds) if ds else None

def stale(st=None, now=None):
    """The rows whose newest evidence is older than ASPECT_STALE_DAYS, or that have none: [(row, age in days or None)], at most GAPS_MAX, a row
    without evidence first, then the oldest. [] with the map off."""
    if not on(): return []
    st = st or store(); now = now or now_utc(); lim = S("ASPECT_STALE_DAYS", int); out = []
    for a in ASPECTS:
        d = evidence_date(a, st, now)
        if d is None or (now - d).days > lim: out.append((a, None if d is None else (now - d).days))
    return sorted(out, key=lambda x: -(10 ** 6 if x[1] is None else x[1]))[:GAPS_MAX]

def question(a, age):
    """A stale row's research question, in our own words only (the row's name and measure; never a title or any outside text)."""
    head = f"We hold no evidence yet on '{a['name']}'" if age is None else f"Our newest evidence on '{a['name']}' is {age} days old"
    return head + f" ({a['measure']}). What do the channels that grew fastest in the last 90 days do on it, with measured results, and what one change should we try first?"

# ------------------------------------------------------------------ the weakest aspect in every film's line
COMPONENT_ROW = {"idea": "A01", "packaging": "A03", "hook": "A04", "retention": "A05", "story": "A08", "visual": "A12", "share": "A17",
                 "sound": "A11"}          # the eight graded parts of the Breakout Score (the keys of breakout.WEIGHTS) on their rows of the map

def _parts(v):
    try: d = json.loads(v) if isinstance(v, str) else (v or {})
    except Exception: return {}
    return d if isinstance(d, dict) else {}

def weakest(ep, st=None):
    """A film's weakest aspect against our own last ten: the part of its newest Breakout Score with the largest shortfall against the mean of the up to
    ten rows before it (other films, older ts); with fewer than three earlier numbers for every part, the film's own weakest part. -> (row id,
    part, value, mean or None), or None when the film has no row or the part is on no row."""
    st = st or store(); rows = st.rows("Breakout_Scores")
    mine_rows = [r for r in rows if str(r.get("episode_id") or "") == ep]
    if not mine_rows: return None
    row = max(mine_rows, key=lambda r: str(r.get("ts") or "")); mine = _parts(row.get("components")); t0 = str(row.get("ts") or "")
    older = sorted((r for r in rows if str(r.get("episode_id") or "") != ep and str(r.get("ts") or "") < t0), key=lambda r: str(r.get("ts") or ""))[-10:]
    prev = {}
    for r in older:
        for c, v in _parts(r.get("components")).items():
            if isinstance(v, (int, float)): prev.setdefault(c, []).append(v)
    gaps = {c: v - statistics.mean(prev[c]) for c, v in mine.items() if isinstance(v, (int, float)) and len(prev.get(c, [])) >= 3}
    comp = min(gaps, key=gaps.get) if gaps else str(row.get("weakest") or "")
    if comp not in COMPONENT_ROW: return None
    return (COMPONENT_ROW[comp], comp, mine.get(comp), statistics.mean(prev[comp]) if comp in gaps else None)

def open_item(aid, comp, st):
    """The research agenda's row for this part (source "breakout", as rnd.gaps writes it) or for this aspect (source "aspect"), when it is open,
    asked or answered; None when there is none."""
    from whatifs.org import rnd as RND
    return next((x for x in st.rows("Research_Agenda") if x.get("signature") in (RND._sig("breakout", comp), RND._sig("aspect", aid)) and x.get("status") in ("open", "asked", "answered")), None)

def release_lines(now=None, st=None):
    """One line for each film scored since the brief that went last (the older path), or in the last 24 hours (two screens: the dashboard's
    plan; and before any brief went), for the part "Decisions" of the brief: its weakest aspect against our own last ten and what is open for
    it. [] with the map off."""
    if not on(): return []
    st = st or store(); now = now or now_utc(); out = []
    at = None if S("TWO_SCREENS_ON", bool) else parse_iso(S("STRATEGY_BRIEFED_AT"))
    new = [r for r in st.rows("Breakout_Scores") if (parse_iso(r.get("ts")) or now) > (at or now - dt.timedelta(hours=24))]
    for ep in dict.fromkeys(str(r.get("episode_id") or "") for r in new):
        w = weakest(ep, st) if ep else None
        if not w: continue
        aid, comp, v, m = w; name = next((a["name"] for a in ASPECTS if a["id"] == aid), aid); it = open_item(aid, comp, st)
        why = f"({comp} {v:.2f} against {m:.2f}). " if m is not None else f"({comp} is its own lowest part; fewer than three earlier films to compare). "
        out.append(f"{ep}: weakest against our last ten: {name} " + why + (f"Open for it: {it['id']} ({it['status']})." if it else
                   "Nothing is open for it yet: it joins the research agenda when it is the weakest part most often."))
    return out
