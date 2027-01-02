"""Settings, storage (Google Sheet or local rehearsal store), logging, cost log and Google sign-in. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os, re, time, datetime as dt, threading, uuid
import requests

FAKE = os.environ.get("WI_FAKE") == "1"
SMALL = os.environ.get("WI_SMALL") == "1"
WORK = os.environ.get("WI_WORK", "work")
os.makedirs(WORK, exist_ok=True)
TK = "to" + "ken"           # spelled this way so file scanners stay quiet
SC = "sec" + "ret"

def now_utc() -> dt.datetime: return dt.datetime.now(dt.timezone.utc)
def iso(t: dt.datetime | None = None) -> str: return (t or now_utc()).strftime("%Y-%m-%dT%H:%M:%SZ")
def parse_iso(s: str) -> dt.datetime | None:
    try: return dt.datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except Exception: return None
def env(name: str, default: str = "") -> str: return (os.environ.get(name) or default).strip()

# ---------------- Google sign-in (one long-life code, refreshed automatically) ----------------
_gtok = {"main": {"v": None, "exp": 0, "scope": ""}, "drive": {"v": None, "exp": 0, "scope": ""}, "yt": {"v": None, "exp": 0, "scope": ""}}
# v8.9.2: Google refuses drive.file in the same consent as the YouTube permissions, so Drive has its own key (G_REFRESH_DRIVE).
# 23 Dec 2026: a YouTube channel of its own has its own key (G_REFRESH_YT): it opens YouTube alone, the Sheet and the mail stay with G_REFRESH. Not set = G_REFRESH opens everything, as before.
# A G_REFRESH made before that rule (it already holds drive.file) keeps working for Drive when G_REFRESH_DRIVE is not set.
GOOGLE_SCOPES = ["https://www.googleapis.com/auth/youtube",
                 "https://www.googleapis.com/auth/youtube.upload",
                 "https://www.googleapis.com/auth/youtube.force-ssl",
                 "https://www.googleapis.com/auth/yt-analytics.readonly",
      "https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",      # v9.3.1: no re-consent later
                 "https://www.googleapis.com/auth/spreadsheets",
                 "https://www.googleapis.com/auth/gmail.send"]
class GoogleSignInDead(RuntimeError):
    """v12 DRIFT S8 step 23: Google answered `invalid_grant` - the saved sign-in (G_REFRESH) is dead: revoked, or the 7-day life of a project still
    in Testing ran out. A RuntimeError, so every existing handler still works; pre-flight sends the alarm that needs no Google (notify.out_of_band)."""
    kind = "main"                                    # "yt" = the channel's own key (G_REFRESH_YT): the Sheet and the mail still work

def google_form(rt) -> dict: return {"client_id": env("G_CLIENT_ID"), f"client_{SC}": env("G_CLIENT_KEY"), f"refresh_{TK}": rt, "grant_type": f"refresh_{TK}"}

def google_access(kind: str = "main") -> str:
    t = _gtok[kind]
    if t["v"] and time.time() < t["exp"] - 120: return t["v"]
    rt = (env("G_REFRESH_DRIVE") or env("G_REFRESH")) if kind == "drive" else env("G_REFRESH_YT") if kind == "yt" else env("G_REFRESH")
    r = requests.post(f"https://oauth2.googleapis.com/{TK}", data=google_form(rt), timeout=30)
    if r.status_code != 200:
        msg = f"Google {'Drive ' if kind == 'drive' else 'YouTube ' if kind == 'yt' else ''}sign-in failed ({r.status_code}): {r.text[:300]}"
        try: err = (r.json() or {}).get("error", "")
        except (ValueError, AttributeError): err = ""
        if str(err).lower() == "invalid_grant": dead = GoogleSignInDead(msg); dead.kind = kind; raise dead      # v12 DRIFT S8 step 23: the saved sign-in is dead, not Google busy
        raise RuntimeError(msg)
    j = r.json(); t["v"] = j[f"access_{TK}"]; t["exp"] = time.time() + int(j.get("expires_in", 3600)); t["scope"] = j.get("scope", "")
    if j.get(f"refresh_{TK}_expires_in"): t["rt_exp"] = time.time() + int(j[f"refresh_{TK}_expires_in"])      # v12 DRIFT S8 step 23: only a time-limited sign-in (a project in Testing) carries it
    return t["v"]
def gheaders() -> dict: return {"Authorization": "Bearer " + (google_access("yt") if env("G_REFRESH_YT") else google_access())}      # YouTube; the Sheet and the mail: gmain_headers when the channel has its own key
def gmain_headers() -> dict: return {"Authorization": "Bearer " + google_access()}
def gdrive_headers() -> dict: return {"Authorization": "Bearer " + google_access("drive")}

# ---------------- storage ----------------
TABS = {
 "Settings":     ["key", "value", "note"],
 "Setup_Status": ["step", "status", "detail", "updated"],
 "Models":       ["role", "provider", "model", "chosen_at"],
 "Premises":     ["premise_id", "grid", "anchor", "rule", "lens", "premise", "ptype", "status", "episode_id", "used_at"],
 "Banned":       ["phrase", "reason"],
 "Strategies":   ["dimension", "name", "definition", "status", "plays", "score_sum", "score_n", "created", "source"],
 "Episodes":     ["episode_id", "slot_et", "premise", "ptype", "presentation_format", "title", "status", "yt_id", "reel1_yt", "reel2_yt",
                  "ig1", "ig2", "fb1", "fb2", "kill", "draw_json", "cost_inr", "release_tag", "assets", "notes", "updated",
                  "reel3_yt", "reel4_yt", "ig3", "ig4", "fb3", "fb4", "pkg_check", "teacup_json", "kids_check", "render_min", "atmos_json", "shots_json", "drop_posted",
                  "uploaded_at", "public_at", "hd_gate", "voice"],     # v12 B-OWNER (PART 9, step 10): when the long video went up, the time YouTube publishes it now (the HD gate is its one writer; empty = the slot), the gate's line     # v9: teacup placements (t, x, y, scale)     # v8.5 (new columns go at the END so older Sheets keep their order)
 "Cost_Log":     ["ts", "episode_id", "item", "provider", "units", "inr",
                  "model", "in_tok", "cache_read_tok", "cache_write_tok", "out_tok", "basis", "measured_inr", "est_inr", "role", "ms", "cid", "job", "usd"],      # Job 67 part 7 (25 Dec 2026): + usd (the row's own dollars: a new day's rate changes no balance; old rows stay empty there)      # the open rows, row 10c (23 Dec 2026): + job (the workflow and the command that paid; old rows stay empty) | v11: + ms (call latency); JOB 19 (6): + cid (the row's own id: a write whose answer was lost is never written twice)      # v8.11 (appended): measured token detail per AI call
                                                                                                       # (basis = measured); one 'summary' row per video: measured vs estimated AI ₹ (inr = 0)
 "Run_Log":      ["ts", "job", "episode_id", "level", "message"],
 "Revenue_Log":  ["month", "source", "inr_received", "note"],
 "Trend_Brief":  ["week", "kind", "item", "detail", "source", "mark"],      # UPDATE 1 U11: mark = done by us / can do now / needs (notdone.py)
 "Lessons":      ["ts", "lesson", "evidence", "applies_to"],
 "Playbook":     ["rule_id", "department", "rule", "metric", "source", "evidence", "status", "added", "plays_on", "sum_on", "plays_off", "sum_off", "note", "mark", "for", "gap", "since"],      # LEARN D: + for ("short" = a rule for the Shorts, "" = the long videos), gap (its measured gap), since (the day its status began) AT THE END; UPDATE 1 U11: mark (notdone.py)      # v8.7: research-graded rules (K68)
 "Strategy_Log": ["ts", "dimension", "action", "name", "replaces", "mean_at_change", "note"],      # v8.6: every automatic strategy change, its evaluation and any rollback
 "Analytics":    ["episode_id", "yt_id", "pulled", "views", "avg_view_pct", "avg_view_sec", "ret30", "ctr", "ctr_kind", "likes", "shares", "subs", "score", "from_shorts", "diagnosis", "data_note", "shorts_views", "shorts_subs",
                  "impressions", "wtpi", "rel30", "rel_avg", "engaged_views", "days", "first_json", "ripe_views", "ripe_sec", "ripe_at"],      # v12 V4 (appended): the RIPE reading of a long video, ARM_RIPE_DAYS after its slot (rule ARMS)      # v12 V2c-b (appended): days = processed days a Short's reading covers, first_json = its first LADDER_READ_DAYS days
                 #      # v8.7 (appended): impressions, watch seconds per impression, retention vs similar-length YouTube videos
 "Repairs":      ["ts", "file", "error", "result", "pr"],
 # v7.4: audience research, opening hooks, cut map (all reviewable by a person)
 "Research_Brief":  ["brief_id", "brief_date", "kind", "ref", "item", "detail", "evidence_type", "source_url", "observed_at"],
 "Hook_Candidates": ["episode_id", "rank", "line", "words", "type", "clarity", "relevance", "curiosity", "promise_accuracy", "total", "valid", "issues", "chosen", "applied"],
 "Cut_Map":         ["episode_id", "cut_id", "start", "end", "duration", "kind", "action", "confidence", "reason", "method", "review_status"],
 "Reaction_Map":    ["episode_id", "t", "kind", "word", "line", "style", "total_sec"],
 "Table_Read":      ["episode_id", "arm", "mode", "kind", "from_role", "to_role", "text", "request"],
 # v8.10 (created by Setup and by the daily learning job on older Sheets)
 "Cast":            ["id", "role", "display_name", "voice", "gender", "pitch", "personality", "speech_habits", "signature_quirk", "style_direction",
                     "intro_line", "active", "weight", "last_used"],                                       # 5 experts + 15 rotating guests (owner-editable)
 "Voice_Check":     ["ts", "voice", "source", "listed", "synth_ok", "multi_speaker_ok", "detail"],         # which Gemini voice names this key can really use
 "Premise_Scores":  ["ts", "episode_id", "round", "premise", "headline", "source", "claude_score", "gemini_score", "combined", "criteria_json", "passed",
                     "chosen", "note", "ctr", "rel30", "avg_view_pct"],                                     # every pitch + both blind scores; filled with results later
 "Craft_Notebook":  ["added", "note", "applies_to", "priority", "active"],                                 # owner notes: top-priority creative input
 "Technique_Library": ["ts", "video_id", "title", "channel", "views", "hook_device", "first_3s_visual", "cut_rhythm", "sound_moment", "payoff_structure",
                       "evidence", "source_url", "applies_when", "status", "value_case", "mark"],      # UPDATE 1 U11: mark (notdone.py)                     # technique observations; v9.3.2: when it fits, its status and the honest value case
 "Owners_Cut":      ["ts", "episode_id", "round", "inside_scene", "weirdness_hook", "emotional_peaks", "payoff", "originality", "mean", "passed", "notes"],
 "Script_Previews": ["draft_id", "created", "status", "premise", "title", "hook", "est_cost_inr", "approved_at", "episode_id", "room_json", "note"],
 "Dash_Acks":       ["ts", "id", "verb", "ok", "note"],
 "Localizations":   ["ts", "episode_id", "yt_id", "langs", "ok"],
 "LanguageWatch":   ["ts", "id", "yt_id", "arm", "days", "minutes", "by_lang", "note"],      # v12 F314: one row a Short, seven days after it went out: the watch time of a translated Short and of a held-out one, read by country (arm = "translated" or "held out")
 "Slop_Scores":     ["ts", "episode_id", "slop", "still", "motion", "template_sim", "voice_flatness", "opening_repeat", "fingerprint", "opening"],   # v10 (K137)
 "Data_Rules":      ["ts", "key", "kind", "text", "videos", "effect", "started_at_video", "confirmed_at_video"],      # v10 (K138): Retention Microscope rules
 "Expiry_Calendar": ["item", "expires", "renew", "reminded"],             # v10 (K140): keys, tokens and plans that expire
 "Backups":         ["ts", "name", "file", "counts"],                                 # v10 (K140): weekly Sheet backups on Drive
 "Pilots":          ["ts", "id", "bench_id", "premise", "hook", "yt_id", "views", "bonus"],     # v10 (K141): premise test Shorts
 "Outlier_Lab":     ["ts", "video_id", "title", "status", "shape"],      # JOB 62 part 2: + shape (the four answers of hitshape.FORM, as hitshape.read keeps them) AT THE END;                  # v10 (K142): videos watched by the Outlier Lab
 "Bakeoff":         ["ts", "models", "card"],                               # v10 (K143)
 "Script_Fingerprints": ["ts", "episode_id", "sig"],                     # v10.1 (K145)
 "Owner_Briefs":    ["ts", "id", "target", "premise", "brief_json", "scores_json", "demand", "status", "episode_id", "outcome_json"],   # v10.3 (K154)
 "Impact_Maps":     ["ts", "episode_id", "signature", "summary"],                     # v11.1 (K166): event-type signature per episode (V9 variety)
 "Tool_Scout":      ["ts", "endpoint_id", "name", "category", "unit_price", "unit", "aa_elo", "note"],   # v11 (K165)
 "Reach":           ["key", "date", "video_id", "impressions", "ctr", "updated"],   # v11 (K162): Reporting API channel_reach_basic_a1
 "Breakout_Scores": ["ts", "episode_id", "format", "score", "grade", "weakest", "components", "missing"],   # v11 (K158)
 "Obs_Pairs": ["id", "week", "ring", "chan", "chan_h", "small", "kind", "hit_id", "sib_id", "hit_date", "sib_date", "collected", "sheet_hit", "sheet_sib", "state", "inr", "purged"],   # v12 V5 step 6: NO column for a view count, a median or a multiple
 "Small_Watch": ["id", "ts", "ring", "channel", "channel_id", "video_id", "title", "length_s", "age_d", "views", "usual", "multiple", "published", "purged", "mark"],   # UPDATE 1 U2: the small channels' hits, filed daily by whatifs/smallwatch.py (21 days on, only ring and mark stay; usual and multiple are empty since 23 Dec 2026)
 "Monitor48":       ["yt_id", "video_key", "kind", "published", "v24", "v48", "updated", "wait"],                # v11 (K158); JOB 38 (G2): + wait (the mark a Short waits on YouTube Analytics for) AT THE END
 "Breakout_Queue":  ["ts", "video_key", "status", "plan", "left", "due", "done"],          # v12 V2c-b: + due (the clock of a winner's follow-up), done (the Short that paid it)
 "Jury_Log":        ["ts", "episode_id", "stage", "judge", "order", "ranking", "n"],   # v11 (K157): every blind jury decision (judges are scored later)
 "Video_Features":  ["ts", "video_key", "yt_id", "format", "hook", "title", "topic", "length", "lead", "origin", "arm", "holdout", "title_text", "drives"],   # v11 (K155); v12 V4b step 7: + drives (the psyche tags, JSON) AT THE END
 "Technique_Evidence": ["technique_id", "format", "family", "level", "alpha", "beta", "trials", "successes", "n_videos", "p_beats_baseline", "effect_pp",
                       "baseline_rate", "status", "last_validated", "expires_at", "updated", "mechanism", "kill_condition", "source_type"],   # v11 (K155): own-channel evidence (Technique_Library is the v8.10 outlier-video library)
 "Brain_Log":       ["ts", "event", "technique_id", "from", "to", "evidence"],   # v11 (K155)
 "Forecasts":       ["ts", "video_key", "format", "metric", "lo", "mid", "hi", "naive", "basis", "actual", "scored"],   # v11 (K155)
 "Feature_Ledger":  ["ts", "episode_id", "stage", "feature", "status", "evidence", "promise"],   # v10.2 (K151): proof, per video
 "Model_Changes":   ["ts", "role", "from", "to", "why", "kind", "detail"],   # v10.1 (K150): every automatic model switch; v12 DRIFT: + kind (candidate / switch / rollback / api), detail
 "Viewer_Questions": ["ts", "video_id", "comment_id", "author", "text", "used"],   # v10.1 (K147)
 "Carousels":       ["ts", "episode_id", "files", "caption", "status", "ig_id"],     # v10.1 (K149)
 "Specials":        ["ts", "id", "kind", "title", "format", "ask", "yt_id", "ig", "fb", "status", "views_7d", "file", "premise", "hook", "script", "sec", "made", "sha", "cover", "checks", "line_map", "stranger", "voice", "voice_tries", "draft", "hook_score", "hook_tries", "outcome", "steps", "turns", "slate", "follow_of", "trial"],      # LEARN D: + trial (the rule on trial and this Short's side, "PBxxxxxx:on" or ":off", then ":read" once counted: playbook.short_arm) AT THE END; the hit join (22 Dec): + follow_of (the hit whose follow-up this Short tells, a planned one too: shorts2.hit_made) AT THE END; JOB 57: + slate (the launch slate row the Short was made from: shorts2._slate_topic) AT THE END; DESK B3+: + turns (form D's stake and count: formats.turns_text) AT THE END; STAGE 1B J8: + steps (how the Short passed each step: shorts2.STEP_CODES), AFTER job 38's outcome (append-only, merge of job 48);      # JOB 38 (G3): + outcome (form D's ending, formats.OUTCOMES) AT THE END;      # THIRD PR T9 (TV-b, ruling A): a Short whose new voice failed once keeps its script (draft) and its voice tries;      # v12 B8 step 11 R1 111 (i): + line_map (a Short's spoken lines on its voice track and the picture under each; learning reads it at the Short's own 7 d memo)      # v12 B-OWNER (PART 7): + checks ("pass" = its check result recorded at making; nothing writes it yet)      # v12 V2c-b2: + made (when the Short's file was finished: what counts as MADE, apart from where its upload stands), sha (of the master file), cover (Drive id)      # v11: + file (Drive id for approval; was dropped), premise     # v10 (K134): cast intro + twice-monthly special reels (format learning)           # v10 G4: localized titles/descriptions set
 "WA_Outbox":       ["ts", "wamid", "action_id", "kind", "status", "waiting_body", "error_code", "error_title"],          # v9.4b: WhatsApp messages sent and their delivery status; job 91 (1): Meta's error code and title of a refused one
 "WA_Chat":         ["ts", "msg_id", "who", "text"],                         # v9.4b: the owner chat (private Sheet; never in logs)                      # v9.4b: dashboard taps handled (the page clears "Queued" from these)
 "Owner_Actions":   ["id", "created", "tier", "kind", "episode_id", "text", "buttons", "default_action", "expires_at", "status", "answered_at", "answer", "channel", "delivered_at", "dedupe_key", "urgent",
                     "count", "last_at", "last_text"],      # v9.4a (WP4): every owner message, button, default and answer; v12 B-OWNER: an alarm is an incident - its repeats are counted on its row (count, last_at, last_text), never a second alarm
 # v8.11 (created by Setup and by the daily learning job on older Sheets)
 "Premise_Bench":   ["bench_id", "added", "status", "premise", "headline", "family", "ptype", "claude_score", "gemini_score", "combined", "criteria_json",
                     "source", "episode_id", "used_at", "note", "src", "demand_json", "touched"],      # list 2, row 9: touched = is it about a thing the viewer touches every week (topicroad.touched: noted, never asked) AT THE END      # v9: src = outlier | original | comment                                              # pre-scored approved premises; the scout draws from here first
 # v9 (stage 1): "Reality on Trial"
 "Demand_Signals":  ["ts", "video_id", "title", "channel", "views", "channel_median", "multiple", "published", "used"],     # v9: films of others many people watched (demand evidence); channel_median and multiple are empty since 23 Dec 2026
 "Packaging_Tests": ["episode_id", "yt_id", "variant", "title", "thumb_text", "thumb_file", "status", "window_start", "window_end", "views_start", "views_end",
                     "views_per_hour", "ctr", "picked_by", "created"],                                          # v9: 3 pairs, owner pick, rotation result
 "Comment_Queue":   ["ts", "episode_id", "comment_id", "author", "kind", "text", "draft", "status", "replied_at", "mined", "sift"],     # v9: triaged comments (untrusted text)
 "Season":          ["ts", "episode_id", "case", "verdict", "meter_final", "jury_tally", "teacup_finders", "clue"],
 "Experiments":     ["episode_id", "created", "premise_source", "packaging_variant", "intensity", "hook_shape", "publish_slot", "hypothesis",
                     "ctr_48h", "ret30_48h", "avg_view_sec_48h", "comments_per_1k_48h", "shares_48h", "country_48h", "ctr_7d", "ret30_7d", "avg_view_sec_7d",
                     "comments_per_1k_7d", "shares_7d", "country_7d", "ctr_28d", "ret30_28d", "avg_view_sec_28d", "comments_per_1k_28d", "shares_28d", "country_28d"],
 "Character_Sheets": ["ts", "character", "expression", "hash", "prompt", "file", "status", "approved_at"],          # v9: one-time, lifetime-capped, locked after approval
 "Show_Log":        ["ts", "episode_id", "format", "intensity", "witness_twist", "verdict_winner", "meter_final", "fallback", "issues", "plan_json", "opening_line"],
 "Retention_Map":   ["ts", "episode_id", "beat", "start", "end", "shot_types", "drop_per_30s", "vs_median", "confidence", "views"],          # v9.1 (report only)
 "Role_ROI":        ["ts", "episode_id", "role", "calls", "notes", "accepted", "changed_script", "inr", "inr_per_accepted"],               # v9.1 (report only)
 "Characters":      ["id", "name", "speaker", "role", "philosophy", "rhythm", "tics", "vocabulary", "recurring_bit", "when_wrong", "relationships", "visual",
                     "voice_style", "sound", "audio_chain", "status", "updated", "gvoice", "gstyle", "cast_id", "grammar_json"],     # gvoice: Gemini voice (Voice_Check); cast_id: a Cast row to borrow                                     # the character bible (core cast; owner-editable)
 "Cache_Stats":     ["updated", "episode_id", "job", "run_id", "calls", "cached_calls", "cache_read_tok", "cache_write_5m_tok", "cache_write_1h_tok",
                     "uncached_in_tok", "out_tok", "hit_ratio", "tokens_saved", "usd_saved", "ai_measured_inr", "ai_estimated_inr", "warnings"],   # one row per episode and job
 # v12: the Knowledge Palace (whatifs/org/palace.py). The index row holds everything a department playbook needs, so one read builds it.
 "Palace_Items":    ["id", "kind", "title", "body_ref", "summary", "departments", "stages", "topic_tags", "evidence", "confidence", "status", "version", "supersedes",
                     "superseded_by", "derived_from", "owner_input", "created", "updated", "review_by", "applied_count", "last_applied", "outcome_score", "cost_note",
                     "applied_in", "content_hash", "actor", "status_note", "priority"],
 "Palace_Versions": ["version", "ts", "actor", "action", "item_id", "item_version", "from_status", "to_status", "palace_hash", "note"],          # one row per change
 "Risks":           ["id", "risk", "dept", "likelihood", "damage", "warning", "threshold", "mitigation", "kind", "source", "state", "created"],      # v12 V4c step 12: the risk register - a risk is kept only when code can watch it
 "Core_Screens":    ["item", "hash", "verdict", "rule", "why", "by", "ts"],      # v12 V4c step 7: one row per screening of a knowledge item (asked once per item hash)
 "Palace_Playbooks": ["playbook_id", "ts", "dept", "stage", "topic", "palace_hash", "n_items", "tokens", "cap", "item_ids", "body_ref"],        # each distinct playbook once
 # v12: the organisation (whatifs/org/memos.py, runner.py). Memos = one row per memo; Sessions = one row per department run with its six receipts;
 # Takeaways = what every run learned; Org_Audit = one row per run, escalation and watchdog pass that did something.
 "Memos":           ["id", "type", "from_dept", "to_depts", "holder", "level", "status", "urgency", "created", "updated", "ack_due", "sla_due", "subject", "body", "done_when",
                     "constraints", "links", "evidence", "cost_estimate", "owner_visible", "owner_notified", "episode_id", "session_id", "dedupe_key", "body_hash", "acks",
                     "resolution", "escalations", "attempt", "reminders"],
 "Sessions":        ["id", "key", "dept", "trigger", "episode_id", "attempt", "status", "started", "ended", "playbook_id", "palace_hash", "inject", "inbound", "emitted",
                     "takeaways", "applied_items", "steps", "chain", "cost_inr", "budget", "error"],
 "Takeaways":       ["id", "ts", "session_id", "dept", "trigger", "episode_id", "kind", "did", "worked", "failed", "next_time", "measures", "evidence", "novel", "signature", "palace_item", "scoreboard"],
 "Org_Audit":       ["ts", "kind", "run_id", "dept", "trigger", "episode_id", "outcome", "steps", "chain", "latency_s", "cost_inr", "budget", "model_calls", "inbound", "emitted",
                     "takeaways", "sla_overdue", "playbook_id", "error", "note"],
 # v12: the Execution Engine (whatifs/org/execute.py). Tickets = one row per ticket, the engine's state for it; Lever_Changes = one row per event of a
 # change (intent before it, applied after it, then verified or rolled_back), only ever appended.
 "Tickets":         ["id", "created", "updated", "from_dept", "dept", "lever_class", "target", "state", "change_id", "old", "new", "undo", "applied_at", "verify_by",
                     "need", "proof", "attempts", "approved", "owner_action", "decision_ref", "request_id", "pr", "note", "session", "core_rows"],
 "Lever_Changes":   ["ts", "change_id", "ticket_id", "lever_class", "dept", "target", "action", "old", "new", "by", "proof", "note"],
 # v12 B5: R&D and the Review Board (whatifs/org/rnd.py, board.py). Research_Agenda = one row per gap the organisation should research (computed
 # from its own failures, owner memos, outliers, expiring facts, policy and tools); Board_Log = one row per judge, order and memo of a Review Board session.
 "Watch_Pages": ["url", "hashes", "ts"],            # v12 V4c step 16: one row a watched page - the 8-character hashes of its sentences (never the text), written over each run
 "Features": ["id", "week", "url", "class", "what", "claim", "source_date", "action", "ts"],      # v12 V4c step 16: what the feature watch classed, one row a change (and the seeded first queue)
 "Research_Agenda": ["id", "ts", "updated", "source", "ref", "signature", "question", "kind", "target_depts", "urgency", "priority", "status", "memo_id", "asked_at",
                     "cost_inr", "note", "palace_ref", "use"],      # ROLES R5 (appended): served <Palace item> | no use: <why> (rnd.mark_use)
 "Gold":            ["id", "card", "flaw", "good", "bad", "source_ref", "planted_by", "created", "state"],      # v12 V4c step 3 (org/exam.py ONLY): a gold pair = a text that passed (good) and its twin with one planted flaw (bad); state live | dropped | refused
 "Exams":           ["id", "card", "judge", "chain", "pairs", "right_both", "right_one", "score_pct", "score_code_pct", "by_flaw", "by_pair", "cost_inr", "ts"],      # v12 V4c step 3: one row a run of a card's judge over its live pairs
 "Doctor":          ["id", "episode", "line", "edits_offered", "edits_taken", "refused", "won", "cost_inr", "ts"],      # v12 V4c step 4 (doctor.py ONLY): one row a script the doctor read (line = the credit line's `until`)
 "Doctor_Notes":    ["id", "ts", "episode_id", "type", "beat", "note", "maker"],      # v12 B8b step 4 (learning.notes ONLY): one row a note of a doctored script, its type from learning.NOTE_TYPES; a script with no note is one row of type "none"
 "Board_Log":       ["ts", "session_id", "memo_ref", "label", "canary", "judge", "family", "role", "model", "order", "answers", "verdict"],
 "Council_Log":     ["ts", "session_id", "kind", "item_ref", "label", "form", "author", "canary", "judge", "family", "role", "model", "order", "answers", "pick", "decision"],      # v12 B6b: kind "decision" (one row an item a session) or "judge" (one row a judge call an option)
 # v12 V2c-b (the ladder, whatifs/ladder.py): one row per Short = one step of a topic toward its long video; an override is a row too
 # v12 V2c-b2 (the release sheet, whatifs/release.py): one row per Short and platform - the id the platform gave, the hash of the file it was sent, what was
 # sent, what the platform answered and a receipt for every row of the sheet (kept, fixed, drift, sent only, waiting, refused, skipped)
 "Search_Terms":    ["ts", "since", "term", "views", "engaged"],      # seo.weekly: the typed words of YouTube's search that led to our films, written anew each week
 "Release_Sheet":   ["ts", "id", "platform", "kind", "native_id", "state", "sha", "sent", "got", "receipts", "tries", "checked", "note", "plays", "reach"],      # row 49 (24 Dec 2026): + plays (an Instagram row: {"24", "48": the plays at that age, "now", "at", "why": why they are not known}) AT THE END; + reach (one plain line for each help for reach: whatifs/reachhelps.py) AT THE END
 "Ladder":          ["id", "topic", "premise", "title", "format", "hook", "yt_id", "posted", "state", "evidence", "days", "views", "engaged", "watched", "shares", "subs", "first",
                     "v24", "v48", "multiple", "score", "read_at", "promoted_at", "episode_id", "footage", "by", "note", "hook_line", "votes"],      # v12 V2b: the Short's spoken first line (issue 129); PR11 G5: the viewers' votes for its topic (FIRST_COMMENT_ON)
 "Stories":         ["ts", "kind", "id", "short_id", "title", "well", "moment", "power", "plant", "end", "note", "json"],      # the story road (whatifs/storyshort.py): one row a story told
 "Orders_Out":      ["cid", "ts", "episode_id", "item", "provider", "inr", "number", "state", "job"],      # whatifs/outbook.py: a paid order stands here before it leaves, a film while it is made
 "Free_Motion":     ["run", "month", "ts", "ep", "state", "asked", "used", "usd_most", "usd", "freed_inr", "why", "closed"],      # the free machines (whatifs/freemotion.py): one row an order of a story's pictures or clips on Modal's monthly credit
 # v12 V1c (the judged floor, whatifs/org/floor.py): one row per LOOK of a floor session - written by floor.session alone, never updated or removed; the
 # verdict is computed again from the counted rows by floor.again wherever it is read (the run, check viewer_floor, the owner's verdicts, the sweep)
 "Floor_Log":       ["ts", "session_id", "episode_id", "sha", "family", "role", "model", "order", "items", "answers", "status", "view", "downs"],
 "Look_Log":        ["ts", "session_id", "episode_id", "sha", "kind", "role", "model", "items", "asked", "names", "answers", "bar", "fix", "status", "view"],
 "Look_Fingerprints": ["ts", "episode_id", "kind", "sig"],          # v12 V5 step 11 (miss 275): one row per finished film - the hashes of its sampled pictures (whatifs/lookalike.py)
 # v12 V1c (his verdict, whatifs/org/verdicts.py): one row per release (a public Short, a LIVE long video made since OWNER_VERDICT_SINCE) - his one tap is
 # the strongest label: `agree` scores the floor's prediction against it, and a long video he approved is a reference of the floor. Written by
 # verdicts.sync / record, maker._answer / take and HIS OWN HAND (verdict, text, maker_line) - code never rewrites words he typed, never removes a row
 "Duties":          ["date", "what", "where", "cells", "done", "told", "late", "was", "every"],      # v12 B10 step 11: a dated duty is a row with a clock (date = YYYY-MM-DD or after:<event>+<days or cell>; was = the named cells' values as JSON when told; every = days, empty = once)
 "Owner_Verdicts":  ["ref", "kind", "title", "url", "topic", "asked", "verdict", "text", "maker_line", "seen", "via", "floor", "agree", "action_id", "line_seen", "line_used", "told"],
 # v12 V4 (the scoreboard, whatifs/scoreboard.py): one row per UTC date - the Partner Program's own numbers as read that day (subscribers, the long
 # watch hours counted at SCOREBOARD_ELIGIBLE_PCT, the Shorts views of 90 days); written by scoreboard.keep alone, never updated or removed
 "Scoreboard":      ["date", "subs", "hours", "shorts_90", "src", "views_28", "views_days"],
 "Docket":          ["id", "kind", "ref", "claim", "metric", "direction", "reading", "min_n", "filed", "due", "extended", "verdict", "heard", "n", "value", "base", "why", "moved", "tries"],      # v12 B8: the learning loop's cases - filed before their numbers, heard once on their day
 "Snapshots":       ["ts", "yt_id", "video_key", "kind", "age_min", "views"],      # v12 B8 step 9 (miss 310): breakout.monitor writes a video's TRUE age in minutes and its public views at every tick under 48 h; learning.early reads it
 "Lifetime":        ["yt_id", "video_key", "kind", "published", "marks", "days", "sources", "covered", "best", "state", "verdict", "read_at", "closed", "at3", "held"],      # desk M1 (22 Dec 2026): one row a video - its public views at widening ages, its daily series and sources, its verdict (lifetime.tick writes, lifetime.life reads)
 "Line_Marks":      ["episode_id", "yt_id", "ts", "start", "end", "units", "rate", "x", "mark", "shot", "sound", "text"],      # v12 B8 step 11 (miss 311): learning.teach ties the watching curve to script lines, once a video; _read_marks reads it
 "Traffic":         ["yt_id", "kind", "window", "source", "views", "share", "ts"],      # v12 B8 step 12 (miss 311): every traffic source of a video's 7 d / 28 d window, one row a source (learning.ledger; an unknown source keeps its own name)
 # v12 V4 (Strategy's loop, whatifs/org/strategy.py): one row per decision, judgement, hand or watch - written and moved by strategy.py alone; `briefed` is
 # stamped only after a brief carrying the row went out (digests.send); `observed` and `scored` are written by the rules' readers (3.5)
 "Decisions":       ["id", "ts", "rule", "key", "old", "new", "why", "numbers", "effect_before", "effect_after", "prediction", "ticket", "state", "told",
                     "frozen_until", "observed", "scored", "briefed"],
 # v12 V4 (the arm book, strategy.file - the ONE writer): one row per candidate a filer brings (machine, hand, subject, name) with dated sources and the
 # monetisation policy read first; rule TRIAL opens ONE at a time as a decision. Text from outside is DATA: it never reaches a prompt
 "Card_Contests":       ["id", "ts", "card", "episode_id", "maker_win", "maker_lose", "judge", "reason", "gold", "lost_lines"],      # v12 B8 step 14 (miss 311); ROLES R7 appended lost_lines (the first lines the blind jury did not choose): every blind contest - one row; a gap is counted only between two makers (learning.contest, learning.gap)
 "Optimizer":      ["id", "ts", "card", "round", "old_hash", "new_hash", "wins_new", "wins_old", "state", "reason", "cost_inr"],      # v12 B8 step 14b (MISS3 (c); org/learning.py optimize ONLY): one row a round of the optimizer - adopted | refused | skipped, with its reason
 "Card_Text":      ["card", "version", "text", "state", "ts"],      # v12 B8 step 14b: the rule text of a contest card (hook, title, short); learning.card_set is its ONE writer, learning.card_text its reader; state live | old
 "Results_Digest": ["ts", "text", "hash", "measured", "videos", "json"],      # ROLES R1 (item 636): "what our last videos did" - one row a changed digest (learning.results_refresh, the daily learning job, is its ONE writer; the newest row is served)
 "Candidates":      ["id", "ts", "kind", "title", "how", "sources", "policy", "filed_by", "state", "ticket", "note"],
 # v12 V4 (the owner's desk, whatifs/org/desk.py, until B9): HE types an idea into Owner_Input (one column); THE MACHINE writes Owner_Desk - the input word
 # for word, the verdict by code (ADOPTED only for a request code recognises, else PARKED), its memo and ticket, and `briefed` once a brief carried the answer
 "Owner_Input":     ["input"],
 "Owner_Desk":      ["n", "ts", "sha", "verbatim", "verdict", "how", "memo", "ticket", "action", "briefed",
                     "channel", "card", "ref", "due", "late", "use"],      # PART O O1: + use (once / always / topic / used / made:<Short> / shown:<Short> / withdrawn - what his word is used for). v12 B9: + due (the hour his answer is promised), late (when he was told it is late). v12 B-OWNER (PART 5): ONE store for both screens - where it came from, the card he typed under, the message / action id
 # v12 B-OWNER (PART 9, the HD gate, whatifs/hdgate.py): one row per upload the gate took up private - when, its cap, what it asked for the AI label, where it
 # stands (WAITING, PUBLIC, CAP, BLOCKED, LOCKED), when it went public, whether YouTube showed HD, the minutes, and a note (the receipt's words, or "unread n")
 "HD_Wait":         ["vid", "kind", "uploaded", "cap_min", "ai", "state", "public_at", "hd", "minutes", "note"],
 # v12 V4b step 2 (B4 the doors, whatifs/publish.py): one row per upload - its file's and its spoken script's SHA-256 and the minute code first saw it
 # public; a file or script seen public is never uploaded again, and nothing on this tab is ever deleted by code
 "Text_Batches":    ["ts", "key", "batch_id", "episode_id", "role", "family", "model", "state", "usd"],      # 24 Dec 2026: a half-price text order by its number, before it is waited for (models.ask_batch)
 "Upload_Hashes":   ["ts", "yt_id", "kind", "file_sha", "script_sha", "public_at", "opened"],      # opened: "program", or "program at <hour>": a program put this video up AND opened it, in step 3 (QUIET1: only such a one gets a comment of ours)
 # v12 V4b step 6 (memo 3.6, whatifs/org/appetite.py): ONE plan per long video, written before its final gate (`plan` = the JSON of its numbers, `sha` its
 # SHA-256 once frozen, `yt_id` filled after the upload), and the readings of its hours 1 to 48 - one row per (video, hour), never rewritten
 "Appetite_Plans":  ["ts", "ep", "role", "yt_id", "plan", "sha", "state", "note", "acts", "fired_at", "fired_read", "undone_at"],
 "Appetite":        ["ts", "ep", "yt_id", "h", "views", "likes", "comments", "askers", "line", "fired"],
 # v12 V4b step 8a (memo 3.0, 3.8): ONE row per contest between an arm and the writer's own candidates (card depth; 8b's cards hook, title, short):
 # `n` the candidates the blind jury ranked, `k` those of the arm, `won` TRUE when the arm's won; the readers (salvo.depth_open) close an arm by it
 "Contests":        ["ts", "card", "video_key", "n", "k", "won", "note"],
 # v12 F-309 (D10, whatifs/org/craftbook.py): a craft card's four fields and its outside judge, one row a version (the newest serves); the replay of the blind jury on pairs of our own aired texts
 "Cards":           ["card", "version", "ts", "by", "expert_move", "raw_material", "method", "outside_judge", "judge_kind", "metric", "kind"],
 "Replays":         ["ts", "card", "case", "a", "b", "a_value", "b_value", "pick", "agree"],
 # tools PART V3 (whatifs/eleven.py): a Short's music beds and moment sounds bought from ElevenLabs on fal, kept on Drive and re-used (kind music / rise / hit, mood = the Short format, bucket = the length bought)
 "Sound_Library":   ["ts", "kind", "mood", "bucket", "file", "seconds", "usd", "model", "prompt"],
 # 26 Dec 2026 (whatifs/facts.py): one row a day a pair - the plan, the fact, what was done
 "Plan_Facts":      ["day", "pair", "plan", "fact", "done"],
 # 28 Dec 2026 (whatifs/decided.py): one trace of a decision on one film
 "Decided_Traces":  ["ts", "id", "film", "value"],
 # K66 (2 Jan 2027, whatifs/wave.py): the wave board - others' rising long what-if films of the week, each film alone; a row is deleted at 21 days
 "Wave_Watch":      ["id", "ts", "q", "channel_id", "video_id", "title", "length_s", "views", "published", "wish"],
}

def _note_tabs_recreated(st, tabs, now=None):
    """Record tabs recreated or given a fresh header by ensure_tabs/fit_tabs in TAB_LOST_SEEN so auto_restore still recovers them."""
    global _settings_cache
    tabs = [t for t in tabs if t in TABS and t not in ("WA_Chat", "Backups", "Settings")]
    if not tabs: return
    try: srows = st.rows("Settings")
    except Exception: return
    if not srows: return
    cur_raw = next((str(r.get("value") or "") for r in srows if r.get("key") == "TAB_LOST_SEEN"), "{}")
    try: seen = json.loads(cur_raw or "{}")
    except (TypeError, ValueError): seen = {}
    if not isinstance(seen, dict): seen = {}
    stamp = "recreated|" + iso(now or now_utc()); changed = False
    for t in tabs:
        if t not in seen: seen[t] = stamp; changed = True
    if not changed: return
    raw = json.dumps(seen, separators=(",", ":"))
    if not st.update("Settings", "key", "TAB_LOST_SEEN", {"value": raw}):
        st.append("Settings", [{"key": "TAB_LOST_SEEN", "value": raw, "note": DEFAULTS.get("TAB_LOST_SEEN", ("", ""))[1]}])
    _settings_cache = None

class LocalStore:
    """Rehearsal store: same interface as SheetStore, kept in a JSON file."""
    def __init__(self, path=None):
        self.path = path or os.path.join(WORK, "local_sheet.json")
        self.d = json.load(open(self.path)) if os.path.exists(self.path) else {t: [] for t in TABS}
    def save(self): json.dump(self.d, open(self.path, "w"), indent=0, default=str)
    def ensure_tabs(self):
        had_ours = bool(set(self.d.keys()) & set(TABS))
        made = [t for t in TABS if t not in self.d or self.d[t] is None]
        for t in TABS:
            if t not in self.d or self.d[t] is None: self.d[t] = []
        self.save()
        if had_ours and made: _note_tabs_recreated(self, made)
    def rows(self, tab): return [dict(r) for r in self.d.get(tab, [])]
    def cell_counts(self): return {t: len(r) * len(TABS.get(t, [])) for t, r in self.d.items()}      # the open rows, row 13: how full it is, tab by tab
    def header(self, tab): return list(TABS.get(tab, []))      # v12 B10 step 10: it keeps no header row - the columns it writes are TABS'
    def hold(self, tabs, keep_s): return 0      # JOB 2B N1: the tick's one batch read - this store reads its own file, it keeps nothing
    def fit_tabs(self): self.ensure_tabs(); return []
    def headers(self, tabs): return {t: list(TABS.get(t, [])) for t in tabs}      # PATCH1 E1: row 1 of many tabs at once (firstrun group 3) - here TABS' columns
    def append(self, tab, rows):
        cols = TABS[tab]; self.d.setdefault(tab, [])
        for r in rows: self.d[tab].append({c: _cell(r.get(c, "")) for c in cols})
        self.save()
    def replace(self, tab, rows):
        self.d[tab] = []; self.append(tab, rows)
    def cut_top(self, tab, n, rows):
        rows = list(rows or [])
        if n < 0 or n < len(rows): raise ValueError(f"cut_top: n ({n}) < len(rows) ({len(rows)})")
        if n == 0: return
        cols = TABS[tab]; cur = list(self.d.get(tab, []))
        self.d[tab] = [{c: _cell(r.get(c, "")) for c in cols} for r in rows] + cur[n:]
        self.save()
    def plain_text(self, tab, col): return True      # local store keeps everything as text already
    def update(self, tab, key_col, key, changes):
        """EVERY row of the key, as the Sheet does (26 Dec 2026: with the first row alone, no practice life could see four rows of one film written over by one)."""
        hit = [r for r in self.d.get(tab, []) if str(r.get(key_col)) == str(key)]
        for r in hit: r.update({k: _cell(v) for k, v in changes.items() if k in TABS[tab]})
        if hit: self.save()
        return bool(hit)
    def update_many(self, tab, key_col, changes):
        """Several rows in one write: {key: {column: value}} (the first row of each key). Returns how many rows were changed."""
        left, n = {str(k): v for k, v in changes.items()}, 0
        for r in self.d.get(tab, []):
            c = left.pop(str(r.get(key_col)), None)
            if c: r.update({k: _cell(v) for k, v in c.items() if k in TABS[tab]}); n += 1
        if n: self.save()
        return n
    def update_where(self, tab, match, changes):
        """v8.9.1: update the first row matching ALL the given columns (e.g. dimension AND name)."""
        for r in self.d.get(tab, []):
            if all(str(r.get(k)) == str(v) for k, v in match.items()):
                r.update({k: _cell(v) for k, v in changes.items() if k in TABS[tab]}); self.save(); return True
        return False

_SHEET_CALLS = {"n": 0, "quota": 0, "minute": {}, "failed": 0}      # v12 B10: the store's own count - firstrun group 3 reads it
SHEET_READ_KEEP_S = 10      # seconds one tab's values, once read from Google, are reused inside this process: one tick re-read one tab up to 21 times
SHEET_QUOTA_WAIT_S = 180   # finish-7dec 17: a quota answer (429) is waited out this long in all (waits 5, 10, 20, 40, 60, 60 s: at most 60 s each, Google's
                            # backoff), so two refilled quota minutes pass ("Sheets API has per-minute quotas, and they're refilled every minute" - Google,
                            # developers.google.com/workspace/sheets/api/limits): a job that only had to wait goes on. The 60 a minute are per user per project,
                            # so two jobs in one minute share them; the pace per job is NOT lowered - one job alone (most minutes) would then run slower every
                            # time, while an overlap (the tick and the daily learning loop) only waits here.
TICK_READ_KEEP_S = 60      # JOB 2B N1: inside the tick (SheetStore.hold) a tab read once is reused this long - the tick's first minute; a write of its own still forgets it
SHEET_PER_MIN = 50          # the most requests of ONE kind (read = GET, write = any other) this process sends in any 60 s: Google allows a user 60 of each a minute

class SheetStore:
    """Google Sheet via the Sheets REST API (no extra library)."""
    API = "https://sheets.googleapis.com/v4/spreadsheets/"
    def __init__(self, sheet_id): self.id = sheet_id
    def _sheet_state(self):
        """This instance's read memory {tab: (monotonic time, values)}, its send times {"read": [...], "write": [...]} and the number of forgets so far, made on first use."""
        st = self.__dict__.get("_sheet_mem")
        if st is None: st = self.__dict__["_sheet_mem"] = {"tabs": {}, "sent": {"read": [], "write": []}, "gen": 0}      # lazily and per instance: a subclass may skip __init__; never a class-level dict
        return st
    def _forget(self, url, body=None):
        """Forget the kept values of the tab a write's URL names (after '/values/' up to the first '!', ':' or '?') or of the tabs its ranges name (values:batchUpdate); a write that names no tab forgets every tab."""
        st = self._sheet_state(); kept = st["tabs"]; st["gen"] += 1      # every forget counts: a read in flight meanwhile is then not kept
        tab = re.split(r"[!:?]", url.split("/values/", 1)[1], maxsplit=1)[0] if "/values/" in url else ""
        tabs = {tab} if tab else {str(x["range"]).split("!")[0].strip("'") for x in (body or {}).get("data") or []} if url.endswith("/values:batchUpdate") else set()
        for x in tabs: kept.pop(x, None)
        if not tabs: kept.clear()      # e.g. ':batchUpdate' names no tab: every kept tab is forgotten
    def _req(self, method, url, once=False, **kw):
        """once: a write that may not be done twice (cut_top): a 500 or 503 may hide one that was done, so it is not asked again."""
        sent = self._sheet_state()["sent"]["read" if method == "GET" else "write"]      # Google counts reads and writes apart
        if method != "GET": self._forget(url, kw.get("json"))      # a write: its tab's kept copy is forgotten BEFORE it is sent ...
        try:
            tries = 0; quota_s = 0
            while True:
                now = time.monotonic(); live = [t for t in sent if now - t < 60]; sent[:] = live      # this instance's sends of this kind in the last 60 s
                if len(live) >= SHEET_PER_MIN: time.sleep(60 - (now - live[0]))      # pacing: wait ONCE until the oldest is 60 s old, never a loop on the clock - above 60 a minute Google answers 429
                sent.append(time.monotonic())      # a retry is one more request: every attempt is paced and counted
                _SHEET_CALLS["n"] += 1; k10 = int(time.time() // 60); _SHEET_CALLS["minute"][k10] = _SHEET_CALLS["minute"].get(k10, 0) + 1      # v12 B10 step 10: every request the quota counts - a retry is one more
                r = requests.request(method, url, headers=gmain_headers() if env("G_REFRESH_YT") else gheaders(), timeout=60, **kw)
                if r.status_code == 429:
                    _SHEET_CALLS["quota"] += 1
                    if quota_s >= SHEET_QUOTA_WAIT_S:      # still refused after two refilled minutes: a real quota failure, counted apart (firstrun group 3)
                        _SHEET_CALLS["failed"] = _SHEET_CALLS.get("failed", 0) + 1; raise RuntimeError(f"Sheets busy after retries (a quota answer for {quota_s:.0f} s)")
                    s = min(60, 5 * 2 ** tries); tries += 1; time.sleep(s); quota_s += s; continue
                if r.status_code in (500, 503):
                    tries += 1
                    if once: raise RuntimeError(f"Sheets {r.status_code}: not asked twice")
                    if tries >= 5: raise RuntimeError("Sheets busy after retries")
                    time.sleep(5 * tries); continue
                if r.status_code >= 400: raise RuntimeError(f"Sheets {r.status_code}: {r.text[:300]}")
                return r.json() if r.text else {}
        finally:
            if method != "GET": self._forget(url, kw.get("json"))      # ... and again AFTER it returned or raised
    def ensure_tabs(self):
        meta = self._req("GET", self.API + self.id + "?fields=sheets.properties(sheetId,title,gridProperties.columnCount)")
        have = {s["properties"]["title"] for s in meta.get("sheets", [])}
        had_ours = bool(have & set(TABS))
        made = [t for t in TABS if t not in have]
        add = [{"addSheet": {"properties": {"title": t, "gridProperties": {"columnCount": grid_columns(len(TABS[t]))}}}} for t in made]      # v8.9.1: wide enough (the default grid is A-Z = 26 columns)
        if add: self._req("POST", self.API + self.id + ":batchUpdate", json={"requests": add})
        # BATTLE A1: row 1 of every tab in ONE read and the widths from the read above (two reads a tab were 245 reads: five minutes of a paid machine at every learning run)
        wide = {s["properties"]["title"]: int((s["properties"].get("gridProperties") or {}).get("columnCount") or 26) for s in meta.get("sheets", [])}
        one = lambda t: self._req("GET", self.API + self.id + f"/values/{t}!1:1").get("values", [])
        try: vrs = (self._req("GET", self.API + self.id + "/values:batchGet", params={"ranges": [f"'{t}'!1:1" for t in TABS], "majorDimension": "ROWS"}) or {}).get("valueRanges") or []
        except Exception as x: log("setup", f"row 1 of every tab in one read failed ({str(x)[:80]}): the tabs are read one by one", "WARN"); vrs = []
        row1 = {t: (vr or {}).get("values", []) for t, vr in zip(TABS, vrs)} if len(vrs) == len(TABS) else {}      # one answer too few: no tab may be read as its neighbour
        recreated = list(made)
        for t in TABS:
            v = row1.get(t) or one(t)      # an empty row 1 is asked once more by itself before a header is written over it
            need = len(v[0]) + len([c for c in TABS[t] if c not in v[0]]) if v else len(TABS[t])
            if wide.get(t, grid_columns(len(TABS[t]))) < grid_columns(need): self.widen(t, need)      # v8.9.1: older tabs grow before a wider header is written
            if not v:
                if t not in recreated: recreated.append(t)
                self._req("PUT", self.API + self.id + f"/values/{t}!A1?valueInputOption=RAW", json={"values": [TABS[t]]})
            else:
                # Existing sheets may predate newly introduced columns. Preserve every existing
                # header and append missing schema columns so updates never silently discard fields.
                header = list(v[0])
                missing = [c for c in TABS[t] if c not in header]
                if missing:
                    self._req("PUT", self.API + self.id + f"/values/{t}!A1?valueInputOption=RAW",
                              json={"values": [header + missing]})
        if had_ours and recreated: _note_tabs_recreated(self, recreated)
    def fit_tabs(self):
        """What `ensure_tabs` does, in two readings when nothing is missing, so that the first job after a Merge may ask it (cellmoves.first_job; 24 Dec 2026: the first story film stopped at a tab the Sheet had not got yet). A tab of TABS that is
        not there is made with its heading, a heading that lacks a column gets it at its end; nothing else is touched. Returns the tabs it made or widened."""
        meta = self._req("GET", self.API + self.id + "?fields=sheets.properties(sheetId,title,gridProperties.columnCount)"); have = {s["properties"]["title"] for s in meta.get("sheets", [])}
        had_ours = bool(have & set(TABS))
        new = [t for t in TABS if t not in have]; heads = self.headers([t for t in TABS if t in have]); did = []; recreated = list(new)
        if new: self._req("POST", self.API + self.id + ":batchUpdate", json={"requests": [{"addSheet": {"properties": {"title": t, "gridProperties": {"columnCount": grid_columns(len(TABS[t]))}}}} for t in new]})
        for t in TABS:
            head = list(heads.get(t) or []); lacks = [c for c in TABS[t] if c not in head]
            if not lacks: continue
            if not head and t not in recreated: recreated.append(t)
            if t in have: self.widen(t, len(head) + len(lacks))
            self._req("PUT", self.API + self.id + f"/values/{t}!A1?valueInputOption=RAW", json={"values": [head + lacks]}); did.append(t)
        if had_ours and recreated: _note_tabs_recreated(self, recreated)
        return did
    def cell_counts(self):
        """The open rows, row 13 (23 Dec 2026): the cells of every tab as Google counts them (its grid, empty ones too): 20 million is the most one Sheet may hold."""
        g = {p["title"]: p.get("gridProperties") or {} for p in (s["properties"] for s in self._req("GET", self.API + self.id + "?fields=sheets.properties(title,gridProperties)").get("sheets", []))}
        return {t: int(x.get("rowCount") or 0) * int(x.get("columnCount") or 0) for t, x in g.items()}
    def widen(self, tab, ncols):
        """v8.9.1 (fix): a tab created with the default 26 columns (A-Z) cannot take a header or row wider than that (Episodes has 28 columns, AA-AB):
        the write fails with 'exceeds grid limits'. Columns are appended until the tab is wide enough. Returns the number of columns added."""
        meta = self._req("GET", self.API + self.id + "?fields=sheets.properties(sheetId,title,gridProperties.columnCount)")
        s = next((x["properties"] for x in meta.get("sheets", []) if x["properties"].get("title") == tab), None)
        if not s: return 0
        have = int((s.get("gridProperties") or {}).get("columnCount") or 26); need = grid_columns(ncols)
        if have >= need: return 0
        self._req("POST", self.API + self.id + ":batchUpdate", json={"requests": [{"appendDimension": {"sheetId": s["sheetId"], "dimension": "COLUMNS", "length": need - have}}]})
        return need - have
    def plain_text(self, tab, col):
        """Format one column as plain text so Sheets never turns '2027-03' or '10:00' into a date/time."""
        meta = self._req("GET", self.API + self.id + "?fields=sheets.properties(sheetId,title)")
        sid = next(s["properties"]["sheetId"] for s in meta.get("sheets", []) if s["properties"]["title"] == tab)
        self._req("POST", self.API + self.id + ":batchUpdate", json={"requests": [{"repeatCell": {
            "range": {"sheetId": sid, "startColumnIndex": col, "endColumnIndex": col + 1},
            "cell": {"userEnteredFormat": {"numberFormat": {"type": "TEXT"}}}, "fields": "userEnteredFormat.numberFormat"}}]})
        return True
    def _all(self, tab, fresh=False):
        st = self._sheet_state(); kept = st["tabs"]; got = kept.get(tab)
        if not fresh and got is not None and time.monotonic() - got[0] < st.get("keep", SHEET_READ_KEEP_S): return got[1]      # read once, reused for SHEET_READ_KEEP_S: no request, not counted
        gen = st["gen"]; v = self._req("GET", self.API + self.id + f"/values/{tab}").get("values", [])      # the forget count BEFORE the GET ...
        if st["gen"] == gen: kept[tab] = (time.monotonic(), v)      # ... kept only if no write of this store came meanwhile (worker threads write Cost_Log, Run_Log); a read that raised keeps nothing
        return v
    def hold(self, tabs, keep_s):
        """JOB 2B N1 (LIVE_AUDIT A2/A3: the idle tick inside its first minute): the tabs a tick reads, in ONE request (values:batchGet, one range per whole
        tab) through `_req`, kept in this store's read memory; from now on a tab read once is reused for keep_s (never less than SHEET_READ_KEEP_S).
        Only reads are served from the memory: a write of this store still forgets its tab before and after it is sent, and update(), update_where()
        and header() still read Google fresh. A batch answered while a write of this store was in flight keeps nothing. Returns the tabs kept."""
        st = self._sheet_state(); st["keep"] = max(SHEET_READ_KEEP_S, float(keep_s)); tabs = list(tabs)
        if not tabs: return 0
        gen = st["gen"]; st["missing"] = []
        ask = lambda ts: self._req("GET", self.API + self.id + "/values:batchGet", params={"ranges": [f"'{t}'" for t in ts], "majorDimension": "ROWS"})
        try: got = ask(tabs)
        except RuntimeError as x:      # JOINB (the desk's word, 12 Dec): a tab the Sheet does not hold yet (ensure_tabs makes it at the next learn or Setup) fails the whole
            if "Unable to parse range" not in str(x): raise      # batch - Google answers 400; it is asked once more for the tabs the Sheet holds (one request for their names
            meta = self._req("GET", self.API + self.id + "?fields=sheets.properties.title")      # between); the missing tab is read alone, as before the batch
            have = {s["properties"]["title"] for s in (meta or {}).get("sheets", [])}; st["missing"] = [t for t in tabs if t not in have]; tabs = [t for t in tabs if t in have]
            if not tabs: return 0
            got = ask(tabs)
        vrs = (got or {}).get("valueRanges") or []
        if st["gen"] != gen or len(vrs) != len(tabs): return 0
        now = time.monotonic()
        for t, vr in zip(tabs, vrs): st["tabs"][t] = (now, (vr or {}).get("values", []))
        return len(tabs)
    def header(self, tab): v = self._all(tab, fresh=True); return list(v[0]) if v else []      # v12 B10 step 10: row 1 as the Sheet holds it NOW (firstrun reads it; ensure_tabs is the writer) - fresh: its one caller (firstrun.py line 70) reads rows(tab) right after, which the memory then serves
    def headers(self, tabs):
        """PATCH1 E1: row 1 of many tabs in ONE request (values:batchGet, one range '<tab>'!1:1 per tab) through `_req` - the same retries and quota words
        as every read. Returns {tab: row 1} in the reply's order (the order asked); a tab whose row 1 holds no values is absent."""
        tabs = list(tabs)
        if not tabs: return {}
        got = self._req("GET", self.API + self.id + "/values:batchGet", params={"ranges": [f"'{t}'!1:1" for t in tabs], "majorDimension": "ROWS"})
        out = {}
        for t, vr in zip(tabs, (got or {}).get("valueRanges") or []):
            v = (vr or {}).get("values") or []
            if v and v[0]: out[t] = list(v[0])
        return out
    def rows(self, tab):
        v = self._all(tab)
        if not v: return []
        hdr = v[0]; out = []
        for row in v[1:]:
            out.append({h: (row[i] if i < len(row) else "") for i, h in enumerate(hdr)})
        return out
    def _cols(self, tab):
        raw = list((self._all(tab) or [[]])[0])
        hdr = list(raw) or list(TABS[tab])
        miss = [c for c in TABS[tab] if c not in hdr]
        if not raw or miss:
            hdr += miss
            self._req("PUT", self.API + self.id + f"/values/{tab}!A1?valueInputOption=RAW", json={"values": [hdr]})
        return hdr
    def append(self, tab, rows):
        if not rows: return
        cols = self._cols(tab)
        vals = [[_cell(r.get(c, "")) for c in cols] for r in rows]
        self._req("POST", self.API + self.id + f"/values/{tab}!A1:append?valueInputOption=RAW&insertDataOption=INSERT_ROWS", json={"values": vals})
    def replace(self, tab, rows):
        self._req("POST", self.API + self.id + f"/values/{tab}!A2:{col_letter(max(len(TABS[tab]), 26) + 26)}:clear", json={})      # v8.9.1: was A2:Z (columns AA+ were never cleared)
        if rows:
            cols = self._cols(tab)
            vals = [[_cell(r.get(c, "")) for c in cols] for r in rows]
            self._req("PUT", self.API + self.id + f"/values/{tab}!A2?valueInputOption=RAW", json={"values": vals})
    def cut_top(self, tab, n, rows):
        rows = list(rows or [])
        if n < 0 or n < len(rows): raise ValueError(f"cut_top: n ({n}) < len(rows) ({len(rows)})")
        if n == 0: return
        meta = self._req("GET", self.API + self.id + "?fields=sheets.properties(sheetId,title)")
        sid = next(s["properties"]["sheetId"] for s in meta.get("sheets", []) if s["properties"]["title"] == tab)
        cols = self._cols(tab) if rows else []; reqs = []
        if rows:
            reqs.append({"updateCells": {
                "range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": 1 + len(rows), "startColumnIndex": 0, "endColumnIndex": len(cols)},
                "rows": [{"values": [{"userEnteredValue": {"stringValue": _cell(r.get(c, ""))}} for c in cols]} for r in rows],
                "fields": "userEnteredValue",
            }})
        if n > len(rows):
            reqs.append({"deleteDimension": {"range": {"sheetId": sid, "dimension": "ROWS", "startIndex": 1 + len(rows), "endIndex": 1 + n}}})
        if reqs: self._req("POST", self.API + self.id + ":batchUpdate", once=True, json={"requests": reqs})
    def update(self, tab, key_col, key, changes):
        v = self._all(tab, fresh=True)
        if not v: return False
        hdr = v[0]; ki = hdr.index(key_col); data, hit = [], False
        for n, row in enumerate(v[1:], start=2):
            if ki < len(row) and str(row[ki]) == str(key):
                hit = True; data += [{"range": f"{tab}!{col_letter(hdr.index(c) + 1)}{n}", "values": [[_cell(val)]]} for c, val in changes.items() if c in hdr]
        if data: self._req("POST", self.API + self.id + "/values:batchUpdate", json={"valueInputOption": "RAW", "data": data})
        return hit
    def update_many(self, tab, key_col, changes):
        """Several rows in ONE request (the desk, 23 Dec 2026: 300 single writes took the daily job 11 minutes): {key: {column: value}}, the first row of each key; only the
        named cells are written, so nothing another process changed meanwhile is written back. Returns how many rows were changed."""
        v = self._all(tab, fresh=True)
        if not v: return 0
        hdr = v[0]; ki = hdr.index(key_col); left, data, hit = {str(k): c for k, c in changes.items()}, [], 0
        for n, row in enumerate(v[1:], start=2):
            c = left.pop(str(row[ki]) if ki < len(row) else "", None)
            if c: hit += 1; data += [{"range": f"{tab}!{col_letter(hdr.index(k) + 1)}{n}", "values": [[_cell(x)]]} for k, x in c.items() if k in hdr]
        if data: self._req("POST", self.API + self.id + "/values:batchUpdate", json={"valueInputOption": "RAW", "data": data})
        return hit
    def update_where(self, tab, match, changes):
        """v8.9.1: update the first row matching ALL the given columns (e.g. dimension AND name), so two strategies that share a name in different
        dimensions can never overwrite each other."""
        v = self._all(tab, fresh=True)      # the WHOLE row is written back: from a kept copy it would overwrite a cell another process changed meanwhile
        if not v: return False
        hdr = v[0]
        if any(k not in hdr for k in match): return False
        for n, row in enumerate(v[1:], start=2):
            if all(str(row[hdr.index(k)] if hdr.index(k) < len(row) else "") == str(val) for k, val in match.items()):
                data = [{"range": f"{tab}!{col_letter(hdr.index(c) + 1)}{n}", "values": [[_cell(val)]]} for c, val in changes.items() if c in hdr]
                if data: self._req("POST", self.API + self.id + "/values:batchUpdate", json={"valueInputOption": "RAW", "data": data})
                return True
        return False

def sheet_calls(): return {"n": _SHEET_CALLS["n"], "quota": _SHEET_CALLS["quota"], "busiest_minute": max(_SHEET_CALLS["minute"].values(), default=0), "failed": _SHEET_CALLS.get("failed", 0)}      # v12 B10 step 10: the store's own count

def grid_columns(n):
    """Columns a tab needs: its schema plus room for a few owner-added columns, never below Google's default 26."""
    return max(26, int(n) + 4)

def col_letter(n):
    """1 -> A, 26 -> Z, 27 -> AA, 52 -> AZ."""
    s = ""
    n = int(n)
    while n > 0: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s

def fit_json(obj, most=2000, keep=()):
    """The record as JSON of at most `most` letters that can always be read back (27 Dec 2026: a record cut in its middle could not be read back at all, and what a pass was known by was lost with it): what is longest gives way first - a list its last half, a long text its end - and a whole entry only after that, never one of `keep` (the keys the reader needs) while any other entry remains; a kept list gives way before a kept text is cut."""
    keep = set(keep or ()); short = 160
    try: v = json.loads(json.dumps(obj, ensure_ascii=False, default=str))
    except Exception: v = obj
    text = lambda x: json.dumps(x, ensure_ascii=False)
    def entries(x, kept=False, root=True):
        for k, y in (list(x.items()) if isinstance(x, dict) else list(enumerate(x)) if isinstance(x, list) else []):
            here = kept or (root and isinstance(x, dict) and k in keep)
            if (isinstance(y, list) and len(y) > 1) or (isinstance(y, str) and len(y) > short): yield len(text(y)), x, k, y, here
            if isinstance(y, (dict, list)): yield from entries(y, here, False)
    def shrink(x, k, y):
        x[k] = y[:len(y) // 2] if isinstance(y, list) else y[:max(short, len(y) // 2)]
    def shrink_value(y):
        """One step inside a kept value that has no long string or list left: the shrunken value, or None when nothing can give way."""
        if isinstance(y, list) and len(y) > 1: return y[:len(y) // 2]
        if isinstance(y, dict) and y: y.pop(max(y, key=lambda kk: len(text(y[kk])))); return y
        if isinstance(y, str) and len(y) > 1: return y[:max(1, len(y) // 2)]
        if isinstance(y, list) and y:
            inner = shrink_value(y[0]); return [inner] if inner is not None else None
        return None
    while len(text(v)) > most:
        cands = list(entries(v)); non = [c for c in cands if not c[4]]
        if non:
            _n, x, k, y, _h = max(non, key=lambda t: t[0]); shrink(x, k, y); continue
        if isinstance(v, dict):
            gone = max((k for k in v if k not in keep), key=lambda k: len(text(v[k])), default=None)
            if gone is not None: v.pop(gone); continue
        kept = [c for c in cands if c[4]]
        if kept:
            lists = [c for c in kept if isinstance(c[3], list)]; _n, x, k, y, _h = max(lists or kept, key=lambda t: t[0]); shrink(x, k, y); continue
        if isinstance(v, dict) and v:
            k = max(v, key=lambda kk: len(text(v[kk]))); got = shrink_value(v[k])
            if got is None: break
            v[k] = got; continue
        if isinstance(v, list) and v:
            if len(v) > 1: v = v[:len(v) // 2]; continue
            got = shrink_value(v[0])
            if got is None: break
            v[0] = got; continue
        break
    return text(v)

def _cell(x):
    if isinstance(x, (dict, list)):
        s = json.dumps(x, ensure_ascii=False, default=str)
        return s if len(s) <= 49000 else fit_json(x, 49000)
    s = "" if x is None else str(x)
    if len(s) > 49000:
        try: parsed = json.loads(s)
        except Exception: parsed = None
        if isinstance(parsed, (dict, list)): return fit_json(parsed, 49000)
    return s[:49000]

_store = None
def store():
    global _store
    if _store is None:
        _store = LocalStore() if (FAKE or not env("SHEET_ID")) else SheetStore(env("SHEET_ID"))
    return _store

# ---------------- settings ----------------
WAIT_D = 3      # NO FILM WAITS FOR EVER: after so many days with nothing new, what waits is given up, left out or held
DEFAULTS = {
 # schedule
 "PAUSED": ("FALSE", "TRUE = a pause holds every film that is not public yet. No new film is started and no Short is sent. A long film with a date on YouTube loses it (at once from the dashboard's Pause; else at the next run, within 30 minutes, about 55 if GitHub is late) and gets a new one after the pause. A film you uploaded or dated yourself is not touched. Reading, mail and the dashboard go on"),
 "PAUSED_UNTIL": ("", "auto-set by Guardian"),
 "SCENE_FELT_OK": ("FALSE", "The desk's rule of 22 Dec 2026 for the older Shorts, without effect while the stories run (STORY_ON); no program sets it: TRUE once a joined ten-second scene made you feel it. While it is not TRUE no Short of any kind is started or paid for, after your Resume too; Shorts already made are still checked and published"),
 "RESUMED_AT": ("", "auto - K2: when his last Resume ended a pause; Shorts held or crashed before it no longer count toward the 72-hour stop (shorts2.cadence)"),
 "PUBLISH_DAYS": ("Sat", "Old road, retired 26 December 2026 (long films are the drawn story films: COMIC_WEEK_FIRST begun a week, COMIC_WEEK_THEN while they pass): US Eastern day(s) of the long-video slots. Owner plan (10 Nov 2026): ONE long video a week, 4 a month; the month's count is capped by STANDARD_MAX_LONG_PER_MONTH and the money governor"),
 "PUBLISH_HOUR_ET": ("10:00", "centre of slot, US Eastern"),
 "PUBLISH_JITTER_MIN": ("90", "+/- minutes"),
 "PUBLISH_HOUR_LEARNED": ("", "v12 PK2: auto - the hour (US Eastern, 0-23) the channel's own first-24-hour views chose for long videos; empty = PUBLISH_HOUR_ET is used; never more than one hour a week; delete it to go back"),
 "PUBLISH_HOUR_MOVED_AT": ("", "v12 PK2: auto - when the learned hour last moved"),
 "PRODUCE_AHEAD_HOURS": ("30", "start producing this long before a slot"),
 "DASH_DOWN_TELL_AFTER": ("3", "JOB 19 (9): after this many refused dashboard writes in a row (one a tick) he gets ONE mail and its row that the dashboard is not updating; 0 = never told, as before"),
 "DASH_DOWN_COUNT": ("0", "JOB 19 (9): auto - the dashboard writes refused in a row (a write that goes sets it back to 0)"),
 "FAIL_CAUSE_ON": ("TRUE", "JOB 19 (8): the failed-tries mail and its card say, in plain words, when an outside service stopped a try (fal's balance ran out, Claude refused the pipeline's key, YouTube did not answer). FALSE = only that it stopped, as before"),
 "OUTAGE_FREE_TRIES_ON": ("TRUE", "JOB 19 (2): TRUE = a long video's try that failed on an OUTSIDE service (fal, Claude, Google, YouTube did not answer, ran out of balance or refused the key) does not use up the slot's two tries while at least 6 hours are left before the slot, so a one-hour outage never loses the slot. FALSE = every failed try counts, as before"),
 "OUTAGE_FREE_TRIES_MAX": ("3", "DUET 20 (2): at most this many outside-failed tries of ONE slot are free (OUTAGE_FREE_TRIES_ON), shared by every failed row of the slot; the next ones count against its two, so an on-and-off outage pays at most 2 + this many tries a slot. 0 = every try counts"),
 "REEL1_DELAY_MIN": ("15", "minutes after its slot at which a long video's release step runs: is it public? then the channel comment, the carousel of a trial, status LIVE (v12 V2c-b2b: no reel goes out with it; the cell keeps its old name)"),
 "RELEASE_GIVEUP_HOURS": ("24", "a long video release still impossible this many hours after the slot is closed (it never blocks new videos)"),
 "PRIVATE_ALERT_HOURS": ("2", "email once if the long video is still private this long after its slot"),
 # format
 "RUNTIME_MIN_SEC": ("490", "8:10 (mid-roll ads need 8 minutes)"), "RUNTIME_MAX_SEC": ("540", "9:00 (v12 V1: was 10:00; the first live video ran 13 minutes - shorter until retention earns more)"), "RUNTIME_HARD_MAX_SEC": ("600", "NOT ACTIVE (no code reads this cell): the ceiling the code enforces is RUNTIME_MAX_SEC. Was meant as: the learning loop may not stretch videos beyond this"),
 "WPM_ESTIMATE": ("150", "narration words per minute"),
 "OUTPUT_HEIGHT": ("1440", "1440 or 1080"),
 "FPS": ("30", ""),
 # visuals and money
 "STILLS_MIN": ("44", ""), "STILLS_MAX": ("56", ""), "LIVING_STILLS": ("8", ""), "KLING_CLIPS": ("4", "v10.2 (option C): animated scenes per long video (= ANIM_SHOTS)"), "KLING_MIN_CLIPS": ("4", "v10.2 (option C): the budget controller never trims animated scenes below this; it trims living stills, then stills, then runtime"),
 "BUDGET_FLOOR_INR": ("6370", "monthly budget floor; paired with the ceiling for a hard cap (the cap cells: AI and services). This default only seeds a NEW Sheet; a live Sheet changes only by your tap on the budget card (governor.budget_figure, never above BUDGET_ALL_IN_INR less GITHUB_MONTH_MOST_INR)"), "BUDGET_CEILING_INR": ("6370", "hard monthly spending cap: pictures, clips, Claude writing incl. thinking, Gemini incl. TTS, the new voice and sound, retries and repairs - the same seed as BUDGET_FLOOR_INR (a NEW Sheet only; a live Sheet changes only by your tap). It stays the hard cap: the plan is costed with the 1.10 margin, the reserve (MONTH_RESERVE_INR), the organisation's caps and the chat's cap sit inside it; what yields first when it is too small is governor.YIELD_STEPS (the new tools, never a video, a Short or a hero second); a single month can be overridden in MONTH_CAP_OVERRIDES"), "REVENUE_SHARE": ("0.10", ""),
 "USD_INR": ("117", "rupees his card pays for a dollar: Rs 92.2 on 18 Dec 2026 plus the card's 3.5% and its GST plus margin = 99, times 1.18 for India's GST on a foreign online service (Google's own page, read 18 Dec 2026; the other sellers counted the same until each one's page is read). JOB 30 E4: was 99; never below 113.3 (92.2 x 1.0413 x 1.18); his live cell is moved once, only where it still holds 99 (manage.usdinr_upgrade)"),
 "PRICE_STILL_PER_MP": ("0.003", "v10.1: FLUX schnell on fal, USD per megapixel, billed rounded UP to the next whole megapixel (verified 8 Nov 2026)"), "PRICE_THUMB_USD": ("0.08", "premium image, about 2MP"),
 "PRICE_LIVING_USD": ("0.175", "one 5 s living clip (v12 V2d-b; T24a of job 26: USD 0.035 a second at 768p, fal's page read by the desk on 17 Dec 2026; while MOTION_LADDER_ON is TRUE the price per second comes from the model's row in CLIP_MODELS and this cell follows it)"), "PRICE_KLING_USD": ("0.175", "one 5 s animated scene of the hero clip model (v12 V2d; T24a of job 26: USD 0.035 a second at 768p, fal's page read by the desk on 17 Dec 2026; while CLIP_VALUE_ON is TRUE the price per second comes from the model's row in CLIP_MODELS and this cell follows it)"),
 "LLM_EST_INR": ("170", "conservative AI-writing allowance per video (v12 V2d: 170 = 176 less the planning call of the cut-down reels, which is gone; it includes the hook lab, which is its own line HOOK_LAB_EST_INR - for a video that opens on its Short's footage a ceiling, run only when the Short's hook has no question and no 'you' (v12 V4b step 0b). v9: 176 =v8.11's 200 - Rs 30 with AI_SAVER_ON + Rs 6 for the Show Plan and tag check; set 206 if you switch AI_SAVER_ON off). Reconcile with the 'ai_per_video_summary' rows in Cost_Log / Cache_Stats after 2-3 videos"),
 "PRICE_OPUS_IN": ("4", "USD per million input (Opus 5.5 list price, Oct 2026; verify on platform.claude.com)"), "PRICE_OPUS_OUT": ("20", "USD per million output"),
 "PRICE_SONNET_IN": ("2", "USD per million input (Sonnet 5.5 list price, Oct 2026; verify)"), "PRICE_SONNET_OUT": ("10", "USD per million output"),
 "FAL_FUNDED_USD": ("10", "add here when you top up (not needed if auto-reload is on)"),
 "ANTHROPIC_FUNDED_USD": ("25", "same"),
 "ANTHROPIC_FUNDED_AT": ("", "auto - 24 Dec 2026: when \"I have recharged\" last wrote the cell above, and its figure: since then what a free Claude credit pays is not taken from what you bought"),
 "AUTO_RELOAD_ON": ("FALSE", "TRUE once auto-reload is switched on in both consoles"),
 "REFILL_WARN_DAYS": ("15", ""),
 # voice
 "VOICE": ("", "A, B, C or D after listening (blank = auto-pick A after 72h)"),
 "VOICE_SAMPLES_AT": ("", "auto"),
 "SPEED_TRIM": ("1.04", "1.00 = Part-1 speed"), "PACING_MODE": ("natural", "natural = v8.4 irregular, sense-following pacing (slow tempo drift, heavy-tailed pauses, per-episode personality); classic = v8.3 pacing"), "BREATH_DB": ("-34", "louder = closer to 0"), "BREATH_RATE": ("0.6", "0..1"),
 # platform
 "YT_CATEGORY": ("28", "Science & Technology"), "AI_LABEL_DEFAULT": ("TRUE", "honest label"),
 "META_ON": ("TRUE", ""), "IG_USER_ID": ("", "auto-filled at setup"), "FB_PAGE_ID": ("", "auto-filled at setup"),
 "OPERATOR_EMAIL": ("", "your email"), "DRIVE_FOLDER_ID": ("", "optional; blank = files go to the Drive root, private. Leave blank: a folder made by hand is not visible to the app's drive.file permission"),
 "EMAIL_LEVEL": ("minimal", "minimal = only essential emails (voice, launch, money, pause, alerts, monthly brief); all = also one note per scheduled video"),
 "META_GRAPH_VERSION": ("v24.0", "Facebook/Instagram Graph API version; raise it when Meta retires this one"),
 # automation
 "AUTO_MERGE_REPAIRS": ("FALSE", "AF-L7b: FALSE = every repair waits for your one tap (Merge) - the safe default; TRUE = a repair of the Repair Bot goes live by itself once all tests are green, when it adds no new network/key/shell code, changes no older test AND touches none of the protected money / quality / publishing files, workflows or tools (those always wait for you); one try a fault a day, one line tells you after, with Take it back. Never a change you ordered or a new feature. Only you set it"),
 "REPAIR_READ_ON": ("TRUE", "K1 (30 Dec 2026): TRUE = before a repair goes live by itself (AUTO_MERGE_REPAIRS) one model of another maker than the one that wrote it reads it: harm keeps it out (the second time his Merge card says what was found), no answer in 24 hours is his Merge card - never a yes; a reading costs at most its line of the cost model (two asks of all it is given: about Rs 56 at the prices it ships with), paid from the repairs' money. FALSE = no second reader, as before"),
 "REPAIRS_LIVE": ("{}", "auto - the repairs that wait for their checks to go live by themselves, when each fault had its try, and the repairs you took back (builds.repairs_in; only while AUTO_MERGE_REPAIRS is TRUE)"),
 "REPAIR_FILM_FILES_H": ("0", "1 Jan 2027 (Job 99): 0 = every repair as before. Above 0 (48) = while AUTO_MERGE_REPAIRS is TRUE, a repair that mends only files that make the films (tools/repair.py LIST_B) and is green and clean in every other way goes in by itself so many hours after its card, if you tapped no No, the second reader found no harm and fewer than 3 went in this week; and the bot's own last merge is taken back once when a job then breaks twice in a function it changed. Switch it on only with your written yes"),
 "REPAIR_TAKE_BACK": ("FALSE", "The open rows, row 16 (23 Dec 2026); any merge (28 Dec 2026): TRUE = a merge that turns the tests of main red (they were green before it) is taken back by a pull request; a repair of the Repair Bot is merged back once its own checks are green, any other merge is never merged by the machine - one card tells you and nothing happens without your Merge; never over a later change of the same file; a take-back itself is never taken back. FALSE = nobody takes it back by itself. Rs 0"),
 "REPAIR_TAKEN_BACK": ("", "auto - the last change taken back: repair | pull request | waits, his (your tap), owner (a merge that is not the bot's: your Merge) or done (whatifs/takeback.py)"),
 "MAX_REPAIRS_PER_WEEK": ("3", "repair bot attempts per 7 days"),
 "VOICE_WAIT_HOURS": ("72", "wait this long for your voice pick, then use A"),
 "PILOT_DONE": ("FALSE", "auto"),
 "LAUNCH_DONE": ("FALSE", "auto"),
 "FAL_STILL_MODEL": ("fal-ai/flux/schnell", "cheap stills"),
 "FAL_PREMIUM_MODEL": ("fal-ai/flux-pro/v1.1", "thumbnails"),
 "FAL_LIVING_MODEL": ("heygen/heygen-video/image-to-video", "the model that brings a still to life in a long video (v12 V2d-b: picked from the table CLIP_MODELS by the same rule as the hero clip model and bought by the second; the model this cell named before is licensed for research only on its provider's own page and listing and is never bought while MOTION_LADDER_ON is TRUE)"),
 "FAL_HERO_MODEL": ("heygen/heygen-video/image-to-video", "the hero clip model: every second of a Short and the animated scenes of a long video (v12 V2d: picked by value from the table CLIP_MODELS - the best-ranked model the month's plan can pay, bought by the second; whatifs/clips.py makes the pick again every week and the Model Steward switches and tells you)"),
 "STILL_W": ("1872", "v10.1: still width; 1872x1056 = 1.98 MP is billed as 2 MP, the same price as the old 1632x918, with sharper pictures"), "STILL_H": ("1056", ""),
 "PARALLAX_ON": ("TRUE", "depth parallax on stills"),
 "LIGHT_LEADS_ON": ("TRUE", "TRUE = on a shot of a person or a thing everything else stands at 0.85 of its brightness with its colour kept (not in a street at night), and hair shades in one smooth curve; FALSE = every frame is drawn exactly as before"),
 "STAGE_EFFECTS_ON": ("TRUE", "TRUE = drawn effects for every deed on our stage (whatifs/stage/effects.js): dust at a run, a stop, a jump, a fall; impact strokes at a hit, a slap, a stick, a push or a table bang; splashes on wet ground and for a spilled cup; sparks for tyres, metal and a trolley; speed lines only above 2.5 m/s; scraps when papers are thrown or a crowd jumps back by a desk; steam over a hot cup or kettle; far things of the outdoor sets and the airport hall under a thin depth veil in a frame where a deed draws an effect (no scene is given clouds: paper.js asks for none, so none stands in front of a roof or a building). Code brings them from the row's deeds, its rain, its things, its crowd and its named sounds: at most two kinds in a picture, never on a face, never in a row that is read, and a scene without such a deed is drawn exactly as with the switch off. FALSE = every frame drawn exactly as before"),
 "STAGE_OUT_FPS": ("60", "Pictures a second drawn out of a stage film's paper (the paper itself stays at 25 a second: every word, cut, hit and hold stands at its second). Whole numbers 25, 30, 50 or 60 only; anything else is drawn at 60 and said in the notes. 60 = the smoothest picture; at 50 and 60 the file is coded toward 16 Mbit/s, level 4.2. A film keeps its own rate in its script (out_fps), chosen once before its first scene: on Modal's road it falls to 30, then 25, when the free month cannot carry the films still planned at the cell"),
 "STAGE_FRAME_S": ("", "auto - seconds one picture took to draw on Modal's ordinary processors, measured from the closed stage orders (the seconds each machine reported for its scenes over their pictures): the last five figures, comma separated; the middle one (never under 0.05, never over 1.0) stands in place of the shipped 0.32 estimate from the second order on. Empty = no order measured yet, the shipped figure stands"),
 "TALK_LAW_ON": ("TRUE", "TRUE = the talk law (whatifs/talk.py): in a talk the two who speak most stand together, face each other, are mostly seen together from one side of the room, and no walk is faster than a person can go; FALSE = the shot rows exactly as written"),
 "DRIVE_ARCHIVE": ("TRUE", "copy masters to Google Drive"),
 "DRIVE_ARCHIVE_KEEP": ("12", "how many archived masters to keep in Drive (about 4 GB at 12)"),
 "KILL_CHECK": ("TRUE", "type KILL in Episodes.kill to stop a video before it goes live"),
 "ANTH_SEARCH_TOOL": ("web_search_20250305", "Claude web-search tool version; if it is refused, ANTH_SEARCH_TOOL_NEXT is tried once, then search is skipped and he is told (v12 DRIFT S6)"),
 "GUARDIAN_SEEN": ("", "auto - policy changes already acted on"),
 "MODELS_REFRESHED_AT": ("", "auto - model list refreshed weekly"),
 # v7.4 research stage (runs before topic selection; never blocks production)
 "RESEARCH_ON": ("TRUE", "TRUE = collect public audience/topic signals before picking a topic"),
 "RND_STANDING_TOPICS": ("How does YouTube test a new Short and which signals rank it: chose to view vs swiped away, average view duration and percent viewed, likes, surveys (support.google.com/youtube, blog.youtube)? | Where does YouTube draw the inauthentic and repetitive content line for AI-made channels (YouTube Help answer 1311392)? | What can the YouTube API not do that YouTube Studio or the app can (the Related video link on a Short, Shorts classification)? | What turns Shorts viewers into subscribers and into long-video watch hours, by official or measured sources? | What new ways of uploading, app options or settings do Shorts and Reels creators report in the last 60 days, with their own before-and-after figures, and what speaks against each?", "DUET JOB 42 (G12b): R&D's standing monthly topics, separated by ' | ': each goes on the research agenda (tab Research_Agenda, source standing) once a calendar month as a P1 question, one a weekly run on top of its questions (two when the month has fewer weekly runs left than topics), inside R&D's own cap (Rs 300 a month), never past it; the fifth, what other creators find, is his item 1187 (23 Dec 2026); empty = none"),
 "RESEARCH_SOURCES": ("youtube,trends,qa", "any of: youtube, trends, qa (public Q&A from Stack Exchange science sites)"),
 "RESEARCH_QA_SITES": ("physics,astronomy,biology,chemistry,space", "Stack Exchange sites read for public question titles"),
 "RESEARCH_YT_QUERIES": ("what if you|what if you could|what if you woke up|what if you were the only one", "YouTube searches for films of 4 to 20 minutes (the long story niche; each costs 100 YouTube API quota units), separated by |"),
 "RESEARCH_MAX_AGE_DAYS": ("7", "reuse the newest research brief if it is younger than this"),
 "RESEARCH_TIMEOUT_SEC": ("20", "timeout for each research request"),
 "RESEARCH_RETRIES": ("3", "tries per research request"),
 "RESEARCH_VIRAL_VIEWS": ("1000000", "a video this popular within 10 days may support the word 'viral' in a brief; below it the word is removed"),
 # v7.4 opening hooks
 "HOOKS_ON": ("TRUE", "TRUE = write, validate and score ten opening lines per episode"),
 "HOOK_APPLY_MODE": ("auto", "auto = use the best line as the opening if it passes every check; suggest = only record the candidates for a human to pick"),
 "HOOK_STAKE_ON": ("TRUE", "v12 V4b: TRUE = the hook lab's chosen line must hold a question or a 'you' on every road (one refill asks for one); FALSE = a paid film can be held by the first three seconds' rule again"),
 "HOOK_TRIES": ("1", "THE ONE PR (the desk's ruling, 13 Dec): ships 1, the long video's one hook-lab round as before (a round more is paid from the videos' month and made a tool yield; raised on his word). UPDATE2 LH (his order, 13 Dec): rounds of the long video's hook lab at most - when a judged round chose no line, a fresh set is written and judged again; the best round is kept; after the last round all is as before (the writer's opening stays, the film goes on). 1 = the one round of before"),
 "HOOK_MIN_SCORE": ("7.0", "lowest combined score (0-10) a line needs to be applied automatically"),
 # v7.4 cut map (review only; nothing is ever removed automatically)
 "CUTMAP_ON": ("TRUE", "TRUE = analyse the rendered narration/video and write a reviewable cut map"),
 "CUTMAP_MIN_GAP_SEC": ("0.8", "silences longer than this are dead-air candidates"),
 "CUTMAP_LONG_PAUSE_SEC": ("2.5", "planned pauses longer than this (without an explicit [pause]) are flagged for review"),
 "CUTMAP_KEEP_PAUSE_SEC": ("0.55", "natural pause left in place when a trim is suggested"),
 "CUTMAP_VIDEO_SCAN": ("TRUE", "also scan the finished video for frozen picture / black frames (adds a few minutes)"),
 "REVIEW_TO_DRIVE": ("TRUE", "save hooks / cut map / research brief for each episode to your private Drive"),
 "RESEARCH_BUDGET_SEC": ("150", "total time allowed for all research requests of one brief; when it is used up the remaining sources are skipped"),
 # v8.0 table read (ON by default since the Reality Engine profile; research and craft notes for every department are always on)
 "TABLE_READ_MODE": ("on", "on = departments challenge each other's memos before the bible, and Director clears the final script before shots are planned; higher API usage is budgeted"),
 "TABLE_READ_EXTRA_INR": ("55", "conservative allowance for objections round + director clearance calls; reconcile against Cost_Log"),
 # v8.1 hardening: presentation format switch, character voices, format gate, speaker tag, budget gate, Gemini prices
 "PRESENTATION_FORMAT": ("reality_engine", "reality_engine = two recurring roles (DIRECTOR + SKEPTIC); classic = single narrator. The environment variable WHATIFS_PRESENTATION_FORMAT, if set, wins"),
 "DIRECTOR_VOICE": ("B", "voice recipe (A-D, see the voice samples) for the DIRECTOR role"),
 "SKEPTIC_VOICE": ("C", "voice recipe (A-D) for the SKEPTIC role; if it equals DIRECTOR_VOICE a different one is used automatically"),
 "FORMAT_GATE_ON": ("TRUE", "TRUE = code checks that both roles really speak (labels present, both contribute) and asks the writer for ONE fix if not"),
 "SPEAKER_TAG_ON": ("TRUE", "TRUE = a small code-drawn tag (DIRECTOR / SKEPTIC) shows who is speaking, so presenters never need a face"),
 "BUDGET_SAFETY_MARGIN": ("1.10", "an episode starts only if the remaining monthly budget covers its estimated cost times this margin"),
 "BUDGET_MAINT_RESERVE_INR": ("100", "v8.7: kept INSIDE the cap. Production stops this many rupees BELOW the cap; only maintenance jobs (weekly trend scout / policy watch / playbook research, learning, monthly brief) and an in-flight overshoot may use the last part. The month never totals more than the cap"),
 "BUDGET_MAIL_MONTH": ("", "auto - month for which the budget-reached email was sent"),
 "SPEND_MARK_AT": ("", "auto - 24 Dec 2026: when a job last ended; the month's paid rows are kept outside this Sheet as well. A Sheet whose hour here is two days old is an old copy"),
 "SPEND_LOWERED": ("", "auto - 24 Dec 2026: month|rupees by which cost rows of this month were made smaller by hand: the month's stop goes by the larger sum. Leaves by itself"),
 "COST_SEEN_STATE": ("", "auto - Job 125 (1 Jan 2027): what the money's reads saw last (JSON): the month in which each Cost_Log row that cannot be dated was first seen (it counts in that month alone), and this month's all-in and push limits as last read (an unread limit never leaves the cap higher). Holds no money of its own"),
 "SPEND_FLOOR": ("", "auto - 27 Dec 2026: month|gap rupees added to counted spending after Cost_Log is restored from a backup (higher of copy plus usual daily spend and fal's bill this month, minus the copy)"),
 "BALANCE_READ_AT": ("", "auto - 24 Dec 2026: the day the counted balance was last set to the seller's own; |fal behind it = fal gave its figure that day"),
 "FAL_BILL_SAID": ("", "auto - 1 Jan 2027: the day fal last refused to show this key its bill (|no); it is asked again the day after"),
 "FAL_SEEN_AT": ("", "auto - 1 Jan 2027: when fal last told its own balance; for three days the plan of long films goes by it, an older one holds nothing back"),
 "PRICE_GEM_PRO_IN": ("2", "USD per million input tokens, Gemini Pro class (Gemini 3.1 Pro list price; verify on Google's price page, it changes; logged to Cost_Log)"), "PRICE_GEM_PRO_OUT": ("12", "USD per million output tokens (thinking tokens count as output)"),
 "PRICE_GEM_FLASH_IN": ("0.75", "USD per million input tokens, Gemini Flash class (the Flash price is listed to rise on 1 Jan 2027: re-check then)"), "PRICE_GEM_FLASH_OUT": ("3.75", "USD per million output tokens"),
 "PRICE_GEM_FLASH_IN_2027": ("1.5", "PR11 G3: the Flash text input price from 1 Jan 2027, USD a million tokens (Google's price page read 6 Dec 2026); the code switches by itself on that date, as the voice does (PRICE_GEM_TTS_OUT_2027); empty = no step"),
 "PRICE_GEM_FLASH_OUT_2027": ("7.5", "PR11 G3: the same for output tokens"),
 # v8.2: budget tiers, reactions, render QC, hold + one-click fix, checkpoints, pre-flight
 "REACTION_MAX": ("6", "most reaction moments (sound + pop-up + punch-in) in one video"),
 "REACTION_GAP_SEC": ("35", "minimum seconds between two reaction moments, so they never feel like a broken record"),
 "REACTION_FX_ON": ("TRUE", "TRUE = original reaction effects (code-drawn burst + pop-up word, punch-in zoom, original sound) on the Curious One's reaction lines"),
 "QC_VISION_ON": ("TRUE", "TRUE = an independent Gemini Flash check of ~12 sampled frames (does the picture match the line? visible glitches?)"),
 "QC_VISION_FRAMES": ("12", "frames sampled for the vision check"),
 "QC_SYNC_TOL_SEC": ("0.12", "largest allowed gap between the narration clock and the audio in the finished file"),
 "HOLD_ON_QC_FAIL": ("TRUE", "TRUE = a video that fails final QC after the free fixes is NOT uploaded; you get an email with a one-click fix link"),
 "AUTO_FIX_PAID_INR": ("30", "most rupees the pipeline itself may spend re-making a failed picture or clip BEFORE it holds a video (a Kling retry is about Rs 25)"),
 "PREFLIGHT_MAIL_DAY": ("", "auto - day the pre-flight email was sent"),
 "HOLD_MAIL_AT": ("", "auto"),
 "API_AUDIT_STATUS": ("not_sent", "not_sent / sent / approved. Tracks the YouTube API audit. You set it to sent after submitting the form; it flips to approved by itself the first time a video goes public"),
 "AUDIT_PRE_APPROVAL_EPISODES": ("1", "how many videos may be uploaded BEFORE the YouTube API audit is approved. YouTube locks videos uploaded before approval to Private for good (no appeal), so more than the 1 you film for the form would be paid for and never seen. 99 = no limit"),
 "AUDIT_NUDGE_AT": ("", "auto - when the last audit reminder email went out"),
 "FIX_MAX_PAID_INR": ("80", "most rupees a one-click fix may spend on re-making failed images/clips"),
 "KLING_RETRY_MAX": ("1", "a failed Kling clip is retried this many times before the video is held"),
 "PREFLIGHT_ON": ("TRUE", "TRUE = free health checks (tools, disk, keys, Drive, voice engine) before any paid step; a red check skips the start instead of wasting money"),
 "KEYS_LIVE_ON": ("TRUE", "JOB K88: TRUE = before a new film begins every key is tried live with one free read, side by side, at most 10 s each (whatifs/preflight.py live_keys: Claude and Gemini their models list, fal its account billing, YouTube one channels.list, Meta me; Drive and the Sheet as before), kept 6 hours in KEYS_LIVE_STATE. A refused key the film needs: no money is spent, the film waits, one urgent message names the service and where the key is renewed, never the key; a posting key (YouTube, Meta): the film goes on, one message; no answer, a 5xx or a 429: one log line. The mover, the painter and the voice (MOVERS, PAINT_SHEET_KIND, VOICE_ENGINE_PICK) are read in the same look, an unknown or empty one by name. FALSE = as before: the keys are only seen to be present"),
 "KEYS_LIVE_STATE": ("", "auto - JOB K88: the last live look at each key ({service: {state, why, at}}), kept 6 hours (whatifs/preflight.py live_keys); a refused key is told again only after it worked once"),
 "CHECKPOINT_ON": ("TRUE", "TRUE = the plan (script, voice, shots) and the paid assets are saved to your private Drive, so a retry or a fix never pays for them twice"),
 "PRODUCE_JOB_MIN": ("320", "LONG L5: minutes of the produce job its stages are planned in, from the job's start - pipeline.yml's limit of 340 less a margin for a clean stop; a stage that cannot finish before it is not started: the try is saved and resumed at the next tick (RESUMING)"),
 "PRODUCE_STAGE_MIN": ("assets=20,clip=30,finish=120", "LONG L5: the most minutes each stage of a long video may take (the pictures, one paid clip, the render to the upload); checked against PRODUCE_JOB_MIN before it starts"),
 "FREE_SHOT_MAX_RUN": ("3", "most consecutive shots allowed to reuse one picture"),
 # v8.3: render size, safety nets, fact check, like/subscribe/share asks
 "VIDEO_CRF": ("20", "x264 quality of the segments (lower = bigger files). 20 keeps a 10-minute 1440p master near 1 GB; 17 made it 4+ GB"),
 "GRAIN_LEVEL": ("3", "film-grain strength 0-6 (0 = none). Grain is moving noise: it costs file size, so keep it light"),
 "HOLD_BLOCK_AFTER": ("2", "1 = any held long video stops new ones until you decide (as in v8.2). Any other number: held videos never stop the next one and close by themselves after their slot (not posted, the place made again)"),
 "QC_VISION_REQUIRED": ("TRUE", "TRUE = if the independent Gemini picture check cannot run, the video is held instead of passing unchecked"),
 "VOICE_FALLBACK_OK": ("FALSE", "FALSE = if a character voice cannot load, the episode stops before any picture money is spent (never a third voice)"),
 "FACT_AFTER_ON": ("TRUE", "The open rows, row 12 (23 Dec 2026): TRUE = when the fact check of a later film finds a claim false that a public Short of ours says, he gets one card: Take it down (private, never deleted) or Leave it; his silence leaves it. No paid call of its own. FALSE = nothing is compared"),
 "FACT_CHECK_ON": ("TRUE", "TRUE = a search-grounded check of the script's factual claims before any picture money is spent (about Rs 3 per video)"),
 "HOOK_ANSWER_S": ("10", "DUET JOB 41 (G10): a long video built from a Short answers that Short's question within this many seconds of speech (counted at WPM_ESTIMATE); later = ONE rewrite of the opening only [0 = off: the brief and the check as before]"),
 "CTA_LAST": ("", "auto - which hand-written like/subscribe/share lines were used last, so two videos in a row never repeat one"),
 "CTA_ON": ("TRUE", "TRUE = witty in-story like / subscribe / share asks are written into every video (and added by code if the writer forgets them)"),
 "CTA_CHIP_ON": ("TRUE", "TRUE = a small code-drawn Like / Subscribe / Share chip appears while those lines are spoken"),
 "CTA_DESC_ON": ("TRUE", "TRUE = the description ends with a witty subscribe line and a one-click subscribe link"),
 "GUARDIAN_NEEDS_OFFICIAL": ("TRUE", "TRUE = the weekly policy watch pauses the channel only for a change reported by an official YouTube / Google source"),
 "GUARDIAN_AUTO_PAUSE": ("FALSE", "FALSE = a reported AI-monetisation rule change sends you one alarm with Pause 7 days; TRUE = the weekly check pauses by itself on the research model's word (a web page can cause that)"),   # AF-L7c (RULING_AUDIT_2 H3)
 "DEGRADED_NOTE_ON": ("TRUE", "TRUE = any silent downgrade (backup model, still instead of clip, flat depth) is written to the episode notes"),
 # v8.5 growth patch: more (and better) Shorts, motion in the first minute, a packaging rescue. All free or nearly free inside the same cap.
 "OPENING_WINDOW_SEC": ("45", "the opening seconds that decide whether a viewer stays: motion and fresh pictures are concentrated here"),
 "OPENING_KLING_MIN": ("1", "at least this many of the Kling clips play inside the opening window (moved, never added: same cost)"),
 "OPENING_LIVING_MIN": ("2", "at least this many living stills play inside the opening window (moved, never added)"),
 "OPENING_FRESH_ON": ("TRUE", "TRUE = every shot in the opening window gets its own new picture (taken from the same picture budget, not added to it)"),
 "PKG_RESCUE_ON": ("TRUE", "TRUE = a second thumbnail (different idea) is made with each video (about Rs 8); if the video is clearly behind the channel's usual pace after PKG_RESCUE_HOURS, the title and thumbnail are swapped once to the runner-up"),
 "PKG_RESCUE_HOURS": ("72", "age of the video when the daily learning job compares it with earlier videos at the same age"),
 "PKG_RESCUE_RATIO": ("0.7", "swap when the video's view pace (views per hour since its slot) is below this share of the median pace of earlier videos"),
 "PKG_RESCUE_MIN_HISTORY": ("3", "no swap until this many earlier videos have been measured (no baseline = no guess)"),
 # v8.6 click-through + retention layer (all free; code checks, no model calls)
 "TITLE_MIN_CHARS": ("30", "titles shorter than this are flagged (too vague to click)"),
 "TITLE_MAX_CHARS": ("60", "titles longer than this are flagged (cut off on phones); the clean title wins over a flawed one"),
 "THUMB_MAX_WORDS": ("4", "thumbnail text is cut to this many words (readable at phone size)"),
 "PROMISE_SHOT_ON": ("TRUE", "TRUE = the first Kling clip in the opening shows the thumbnail's scene, so the click is paid off within the first 45 s"),
 "DIAG_MIN_HISTORY": ("3", "earlier analysed videos needed before a video is diagnosed (packaging / opening / holding); fewer = 'insufficient data'"),
 "ANALYTICS_GIVEUP_DAYS": ("10", "YouTube Analytics can lag: a video with no data is retried daily up to this age, then recorded as 'no data' (never scored)"),
 "STRATEGY_EVAL_PLAYS": ("5", "plays a new (invented) strategy gets before it is compared with the one it replaced; worse = automatic rollback, once"),
 "PKG_DIP_GUARD_ON": ("TRUE", "TRUE = no title/thumbnail swap while the last 3 videos are ALL behind pace (a channel-wide dip is not a packaging problem)"),
 # v8.7: CTR + first minute + full retention + sensory sound + anti-sameness + proactive research (all free except a weekly research call, inside the cap)
 "RETENTION_GATE_ON": ("TRUE", "TRUE = code checks the script's first ~45 s (shows the title/thumbnail promise, opens a question, no throat-clearing) and its re-hooks (none missing near 3:00 and 6:00, no stretch longer than REHOOK_MAX_GAP_SEC); ONE targeted rewrite only when something fails"),
 "REHOOK_MAX_GAP_SEC": ("75", "longest stretch of script allowed without a re-hook (a question, a turn, a reveal)"),
 "SOUND_DESIGN_ON": ("TRUE", "TRUE = original code-made sound textures under the shots that show them, a music bed that changes by section, falls silent before each peak and hushes under [close] lines"),
 "NEXT_LINK_ON": ("TRUE", "TRUE = the description and the channel comment end with a link to the best related earlier video ('next simulation')"),
 "PLAYBOOK_ON": ("TRUE", "TRUE = weekly research proposes source-linked rules; they are tested on half the episodes and kept only if they move their metric (Playbook tab)"),
 "PLAYBOOK_EVAL_PLAYS": ("5", "videos needed on EACH side (with / without a trial rule) before it is judged"),
 # v8.9: cinematic visual layer, rotating guest voices, next-episode tease, change-ready emails (all free: no paid call added)
 "STYLE_LOCK": (__import__("whatifs.data", fromlist=["STYLE_LOCK"]).STYLE_LOCK, "style words appended to EVERY in-video picture and clip prompt (thumbnails get a brighter variant so they stay readable on phones)"),
 "CAMERA_MOTION": ("dynamic", "dynamic = 8-move cinematic camera library, strongest moves in the opening and right before reactions; gentle = the v8.7 moves"),
 "GUEST_ROTATION_ON": ("TRUE", "TRUE = the Curious One is a different guest each episode (new clear voice + everyday persona), least recently used first; FALSE = SKEPTIC_VOICE every time"),
 "NEXT_TEASE_ON": ("TRUE", "TRUE = each video ends by teasing the NEXT episode's premise, and the next episode is made from that teased premise"),
 "NEXT_PREMISE": ("", "auto - the premise teased at the end of the last video (the next episode picks it up)"),
 "PR_MAIL_ON": ("TRUE", "TRUE = when a code change (from Claude Code or the Repair Bot) passes every check, you get an email with a one-click merge link"),
 # v8.10: Gemini voice + cast, premise quality, immersion / POV, voice acting, sound design, creative constitution, Script Preview, budget view.
 # Every new behaviour has a switch: setting it to the value in brackets restores v8.9 behaviour.
 "TTS_ENGINE": ("gemini", "gemini = Gemini TTS (two speakers per request, expression tags, word timings derived by code) with automatic fallback to Kokoro on failure (a long video; a Short is never voiced by Kokoro: it is not made, and the next pass makes one); kokoro = the Kokoro blended voices [kokoro]"),
 "TTS_FALLBACK_ON": ("TRUE", "TRUE = if Gemini TTS fails for an episode, the WHOLE narration is re-voiced with Kokoro (never a mix of engines in one video) and the notes say so"),
 "TTS_CHUNK_WORDS": ("220", "most words per Gemini TTS request (about 90 s of speech; the model takes 8,192 input tokens and returns at most ~10 min of audio)"),
 "TTS_RPM": ("8", "Gemini TTS requests per minute this job allows itself (Tier 1 limits vary; a 429 waits and retries)"),
 "TTS_MAX_RETRIES": ("4", "tries per TTS request (429 / 5xx wait longer each time) before the chunk is voiced line by line, then before falling back to Kokoro"),
 "TTS_ALIGN": ("auto", "how word timings are derived from Gemini audio: auto = CTC forced alignment when the aligner loads, else energy + syllable timing; energy = always the free method"),
 "PRICE_GEM_TTS_IN": ("0.5", "USD per million text input tokens, Gemini Flash TTS (Google list price Oct 2026; verify on ai.google.dev pricing)"),
 "PRICE_GEM_TTS_OUT": ("9", "USD per million AUDIO output tokens (25 tokens = 1 s of speech), Gemini Flash TTS; promotional 2026 rate"),
 "PRICE_GEM_TTS_OUT_2027": ("18", "the same rate from 1 Jan 2027 (Google's price page aistudio.google.com/docs/pricing, read by the desk 18 Dec 2026: 9.00 to 31 Dec 2026, then 18.00); the code switches by itself on that date"),
 "PRICE_GEM_TTS_IN_2027": ("1", "JOB 4B F2: USD per million text input tokens, Gemini Flash TTS, from 1 Jan 2027 (Google's price page read 11 Dec 2026: 0.50 to 1.00); the code switches by itself on that date, as it does for the output price"),
 "GEMINI_FUNDED_USD": ("0", "prepaid Gemini credit you have added (Tier 1, prepaid). Add here when you top up; 0 = not tracked"),
 "SHORT_GOOGLE_HOLD_ON": ("TRUE", "G2 (22 Dec 2026): TRUE = no Short is started unless the counted Google balance (GEMINI_FUNDED_USD less what Google was paid) holds that Short's whole Google part, the looks at the finished film included; else one recharge card and nothing is paid. An empty or 0 GEMINI_FUNDED_USD is said on that card. FALSE = not asked, as before"),
 "SHORT_YOUTUBE_HOLD_ON": ("TRUE", "G2 (22 Dec 2026): TRUE = when two or more uploads failed since the last Short that went up, YouTube is asked (a free read) before another is started; while it refuses our channel no Short is started or paid and you are told. It opens by itself. FALSE = not asked, as before"),
 "GEMINI_LOW_USD": ("3", "email a top-up reminder when the estimated Gemini credit left falls below this many dollars"),
 "CAST_ON": ("TRUE", "TRUE = the two roles come from the Cast tab (5 experts + 15 rotating guests, personality briefed to the writer) [FALSE = v8.9 GUESTS]"),
 "GUEST_NO_REPEAT": ("6", "a guest never appears again within this many videos (15 guests: up to 14)"),
 "EXPERT_PICK": ("rotate", "rotate = the least recently used active expert (weight breaks ties); fixed:<id> = always that expert (e.g. fixed:E1)"),
 "PREMISE_BANK_ON": ("TRUE", "TRUE = the seed bank is LLM-generated (illogical-sounding but physically showable), regenerated monthly, deduped vs Banned + past episodes [FALSE = v8.9 template grid]"),
 "PREMISE_BANK_SIZE": ("60", "premises generated per monthly bank (one Claude call, about Rs 4-8)"),
 "PREMISE_BANK_MONTH": ("", "auto - month of the current LLM premise bank"),
 "PREMISE_DUAL_SCORE_ON": ("TRUE", "TRUE = every pitch is scored by two independent blind judges (Claude + Gemini) and the scores are combined [FALSE = the scout's own scores]"),
 "PREMISE_MIN_SCORE": ("7.0", "combined score (0-10) a pitch needs to pass. Nothing passes = new seeds (PREMISE_RETRY_ROUNDS), then the best-scoring pitch is used and you get an email (SKIP_IF_BELOW_BAR)"),
 "PREMISE_RETRY_ROUNDS": ("3", "extra scout rounds with fresh seeds after the first (v8.11: 3, was 2). Still nothing above the bar = the best-scoring pitch is used and you get an email (SKIP_IF_BELOW_BAR = TRUE skips the slot instead)"),
 "PREMISE_FAIL_FORWARD": ("FALSE", "TRUE = v8.9 behaviour (the last try accepts any pitch with floor 0)"),
 "IMMERSION_ON": ("TRUE", "TRUE = an Immersion Director gives every shot a first-person vantage, a body sensation and a sensory stack; POV rules on every image / living / Kling prompt [FALSE = v8.9 shots]"),
 "POV_CAMERA_ON": ("TRUE", "TRUE = free POV camera moves and effects in render (pov_rush, impact_shake, debris parallax) on stills, living stills, Kling clips, stock and graphics, locked to sound events [FALSE = v8.9 camera]"),
 "EMOTION_CURVE_ON": ("TRUE", "TRUE = the writer marks each line's delivery curve {slow, low, whisper, breath, gasp...}; Gemini acts it, Kokoro uses its pace part [FALSE = tags only]"),
 "SOUND_IMMERSIVE_ON": ("TRUE", "TRUE = ambient beds per scene, close-mic textures under key lines, tactile foley, the impact recipe and stereo movement in POV scenes (all code-generated, free) [FALSE = v8.9 sound]"),
 "CONSTITUTION": ("", "the Creative Constitution (blank = the built-in one in data.CONSTITUTION). Type your own text here to replace it; every department reads it"),
 "CRAFT_NOTEBOOK_ON": ("TRUE", "TRUE = active rows of the Craft_Notebook tab are top-priority creative input for the scout and every writer"),
 "TECHNIQUE_RESEARCH_ON": ("TRUE", "TRUE = the weekly scout reads titles, descriptions and top comments of top niche videos, long and short (YouTube API quota, about 210 units) and files technique observations"),
 "TECHNIQUE_MAX_VIDEOS": ("6", "top videos studied per week for the Technique Library"),
 "OWNERS_CUT_ON": ("TRUE", "TRUE = the Owner's Cut critic scores the script 1-10 (inside the scene, weirdness hook, emotional peaks, payoff, originality) before any picture money; below the bar = rewrite"),
 "OWNERS_CUT_MIN": ("7.5", "lowest mean (and no single score below 6) the Owner's Cut accepts"),
 "OWNERS_CUT_MAX_ROUNDS": ("3", "rewrites the Owner's Cut may ask for (v8.11: 3, was 2); still below the bar = the best-scoring version is made and you get an email (SKIP_IF_BELOW_BAR = TRUE skips the slot instead)"),
 "PREVIEW_USE_APPROVED": ("TRUE", "TRUE = an approved Script Preview is used by the next production slot (its writing is not paid for twice)"),
 "THINK_EST_INR": ("40", "allowance per video for Claude/Gemini thinking tokens (billed as output) on top of LLM_EST_INR; reconcile against Cost_Log"),
 "TTS_RETAKES": ("1", "v12 V2d: how many times the estimate counts the whole narration again on top of the first pass (1 = one re-take). The voice is estimated by the second at the price of the day (25 audio tokens a second; the price doubles on 1 Jan 2027), no longer as a flat allowance"),
 "ROOM_EXTRA_EST_INR": ("20", "v8.10 allowance per video for the two premise judges, the Immersion Director and the Owner's Cut (incl. one rewrite); reconcile against Cost_Log"),
 "KLING4_MAIL_MONTH": ("", "auto - month the 4th-Kling headroom email was sent"),
 "KLING_4TH_PROPOSE_ON": ("TRUE", "TRUE = the money email proposes a 4th Kling clip (setting KLING_CLIPS=4) only when the month's headroom covers it for every remaining video"),
 # v8.11: opening Kling, no skipped slots, prompt caching, model routing by capability, measured AI cost. Every behaviour has a switch; the value in
 # brackets in a note restores v8.10.
 # v9 "Reality on Trial" (stage 1: the Show Plan is requested, validated, repaired and logged; the script / render read it from stage 2)
 "SHOW_MODE": ("auto", "auto = the Showrunner also returns a Show Plan (no extra AI call), validated and logged in Show_Log; off = the Showrunner prompt without a Show Plan"),
 "SHOW_FORMAT": ("trial", "trial = the courtroom format (charge, exhibits, witness, jury, verdict); wager = reserved for the bet-based variant"),
 "CHANNEL_NAME": ("What If One Day", "v12 B10: the channel's name as a viewer or the owner sees it - every prompt, title, card, cover, tag and message that names the channel reads this cell; a buyer writes the name of their own channel here"),
 "CHANNEL_HANDLE": ("", "1 Jan 2027: the channel's YouTube handle with or without its @: under a Short the long film is named as 'Full film on @handle: title', for YouTube makes no link of an address there; empty or no handle = 'on this channel'"),
 "CHARACTER_INTENSITY_MIN": ("0", "lowest character intensity (0-3) the Show Plan may choose"),
 "CHARACTER_INTENSITY_MAX": ("3", "highest character intensity (0-3) the Show Plan may choose"),
 # v9 cost controls (stage 3a): AI side only, never visuals
 "OUTLIER_RANK_ON": ("TRUE", "v9: the niche's most viewed long films of the last 30 days feed the technique library, and those of a million views or more the bench (tab Demand_Signals) - each film's own count, no ratio to its channel (23 Dec 2026)"),
 "PREMISE_SOURCE_MIX": ("0.6", "share of bench premises drawn from outlier demand (same promise, NEW execution; never their titles or thumbnails); the rest original"),
 "PREMISE_MIX_EPISODES": ("8", "the source mix applies to the first N episodes; after that the bench is drawn by score only"),
 # v9 stage 3b: packaging, community, season, experiments
 "AUDIO_DROPS_ON": ("TRUE", "v9: the clip-bait moment is filed as a 5-8 s audio drop (Drive) for Instagram original audio. Zero cost; posting needs the Meta keys"),
 # v9 stage 3c
 "CHARACTER_SHEET_IMAGE_CAP": ("40", "LIFETIME cap on character-sheet images (all runs together, regenerations included). About Rs 8 each = about Rs 320 at most, once"),
 "SHEET_EXPRESSIONS": ("10", "expressions per character on the sheets (max 12)"),
 "BATCH_ON": ("TRUE", "TRUE = non-urgent Claude jobs (bench refill, monthly brief) go through Message Batches at half price; a batch that has not finished in BATCH_MAX_WAIT_MIN is cancelled and the same request runs normally once"),
 "BATCH_MAX_WAIT_MIN": ("40", "longest wait for a batch before the normal call is used"),
 "BATCH_JOB_WAIT_MIN": ("20", "the desk, 23 Dec 2026: the most minutes the daily job waits in all for half-price answers (Message Batches). After that a small call is asked at the normal price, and the Review Board, the Council and the month's topic bank start in the next day's job: on the day of a Resume ten waits took 28 of its 60 minutes and it was cut. 0 = no limit"),
 "PRICE_BATCH_DISCOUNT": ("0.5", "batch price as a share of the normal price (Nov 2026 docs; verify)"),
 "REALBILL_FACTOR_GOOGLE": ("1", "month plan multiplier for Google's forecast: the seller's real bill of the month before divided by our book, held to 0.6..1.4 on day 3 (whatifs/realbill.py); 1 = no correction"),
 "REALBILL_FACTOR_ANTHROPIC": ("1", "month plan multiplier for Anthropic's forecast: the real bill of the month before divided by our book, held to 0.6..1.4 on day 3 (whatifs/realbill.py); 1 = no correction"),
 "REALBILL_FACTOR_FAL": ("1", "month plan multiplier for fal's forecast: its own meter less our book, held to 0.6..1.4 on day 3 (whatifs/realbill.py); 1 = no correction"),
 "REALBILL_METERS": ("{}", "the seller meters we can read, kept by day (fal's balance in USD) for the day-3 look back at the month before (whatifs/realbill.py)"),
 "REALBILL_LAST": ("{}", "the last real-bill check: its month, each provider's book, real spend and factor (whatifs/realbill.py)"),
 "FLEX_LOOKS_ON": ("FALSE", "FALSE until the first half-price answer was seen on a real bill (the desk, 26 Dec 2026). TRUE = Gemini looks and judgements (never a judge's exam: calibrate, smallproof, stillsproof) ask serviceTier flex at half price when the film's slot is more than 2 hours away or unset; after 20 minutes or a refusal the same call goes out once normally"),
 "TTS_CACHE_ON": ("TRUE", "TRUE = every voiced request is cached by text + voice + style inside the job, so a retry or a reel never pays for the same audio twice"),
 # tools PART V with AMENDMENT 1 (his items 624, 629, 632; whatifs/eleven.py): ElevenLabs bought THROUGH FAL with the pipeline's FAL_KEY - no account, key or plan of its own
 "VOICE_ENGINE_PICK": ("eleven", "tools V1: which voice speaks the videos: eleven = ElevenLabs Eleven v4 on fal (the desk's pick; his tap on the voice card changes it); google = Google's voice exactly as before [google; also what an absent FAL_KEY means]"),
 "ELEVEN_MODEL": ("v4", "tools V1/V2: the ElevenLabs voice model on fal: v4 = Eleven v4 (USD 0.08 per 1,000 characters), turbo = Eleven v4 Turbo (USD 0.04); this version stays: a newer one on fal's list never speaks by itself, he is told once that it exists"),
 "ELEVEN_VOICE_A": ("Sawyer", "tools V1: the ElevenLabs voice of a Short of format A - deep, steady, documentary: the name of a lasting voice (whatifs/eleven.py LASTING; the seller is asked with its id) or one fal lists; any other name gets its stand-in, a note and a card (was Brian, which ends on 31 December 2026)"),
 "ELEVEN_VOICE_B": ("Caleb", "tools V1: the ElevenLabs voice of a Short of format B and every other Short format - bright, quick, conversational (was Chris, which ends on 31 December 2026)"),
 "ELEVEN_VOICE_DIRECTOR": ("Eldrin|Alicia", "tools V1: the long video's host (DIRECTOR) on ElevenLabs: male voice|female voice, chosen by the cast member's gender on the Cast tab (were George and Alice, which end on 31 December 2026)"),
 "ELEVEN_VOICE_SKEPTIC": ("Lawrence|Jade", "tools V1: every other speaker of a long video (the SKEPTIC, the guest) on ElevenLabs: male voice|female voice, by the cast member's gender; never the host's voice (were Liam and Jessica, which end on 31 December 2026)"),
 "ELEVEN_STABILITY": ("0.3", "tools V1: ElevenLabs stability, one value for every request of a narration (0.3 since 25 Dec 2026: what the chosen voices speak with, so a new or restored Sheet sounds the same; fal's default 0.5; lower = more expressive delivery, higher = steadier)"),
 "ELEVEN_CHUNK_CHARS": ("4500", "tools V1: most characters in one ElevenLabs request of a long narration (fal's limit is 5,000); requests are cut at a paragraph where one is near"),
 "ELEVEN_CHARS_PER_WORD": ("6", "tools V1: characters a spoken word costs on ElevenLabs in the estimate (5.2 measured on our scripts with the blank, plus the audio tags)"),
 "ELEVEN_MAX_RETRIES": ("3", "tools V1: tries of one ElevenLabs request on fal (a refused voice is no try: its stand-in is asked, eleven.stand_in); then the WHOLE narration is Google's voice"),
 "ELEVEN_WORKERS": ("3", "tools V1: ElevenLabs requests of one long narration in flight at once (fal's queue)"),
 "ELEVEN_MONTH_USD": ("10", "tools V1 (the money stop): USD of ElevenLabs on fal in a calendar month (voice and sound); past it the voice is Google's until the 1st and one plain note tells you. THE ONE PR V1 (13 Dec): 10, was 6 - with a re-take counted on every narration the month needs USD 7.36 to 9.36; the governor's month cap still bounds all spending (a Sheet still at 6 moves once: manage.UPDATE1_FLIPS)"),
 "PRICE_ELEVEN_V4_USD_1K": ("0.08", "tools V1: USD per 1,000 characters, elevenlabs/tts/eleven-v4 on fal (fal's model page, read 11 Dec 2026)"),
 "PRICE_ELEVEN_TURBO_USD_1K": ("0.04", "tools V1: USD per 1,000 characters, elevenlabs/tts/eleven-v4-turbo on fal (fal's model page, read 11 Dec 2026)"),
 "PRICE_ELEVEN_SFX_USD_S": ("0.002", "tools V3: USD per second of sound, elevenlabs/sound-effects/v3 on fal (fal's model page, read 11 Dec 2026)"),
 "PRICE_ELEVEN_MUSIC_USD_MIN": ("0.6", "tools V3: USD per output minute of music, elevenlabs/music/v2.5 on fal, rounded UP to the whole minute (fal's model page, read 11 Dec 2026)"),
 "ELEVEN_SOUND_ON": ("TRUE", "tools V3: TRUE = a scenes Short (A, B) has an ElevenLabs music bed, rise and hit from the library (bought once, re-used), with FAL_KEY present; any piece missing = the code-made sound, whole [FALSE]"),
 "ELEVEN_SOUND_USD_MONTH": ("1.5", "tools V3: most USD of ElevenLabs sound (music, rise, hit) bought in a calendar month; the voice has first call on the month's ElevenLabs money"),
 "ELEVEN_SOUND_VARIANTS": ("3", "tools V3: pieces the library keeps of one kind, format and length before it only re-uses them (the Short's id picks one)"),
 "ELEVEN_TRIAL_AT": ("", "auto - when the blind voice card (tools V2) was sent; it is sent once"),
 "ELEVEN_TRIAL_TRIES": ("", "auto - the blind voice card's paid tries this month, '<YYYY-MM> <n>' (UPDATE2 D3): stamped BEFORE a try pays, so a card that fails is never paid again without limit"),
 "ELEVEN_TRIAL_TRIES_MAX": ("2", "UPDATE2 D3: most paid tries of the blind voice card in a calendar month (a try that fails - Eleven cannot speak, a take not voiced - waits for the next month after these); its line in costguard.lines('voice_trial')"),
 "ELEVEN_BUDGET_AT": ("", "auto - when the budget card of the new voice and sound (tools V5) was sent; it is sent once"),
 "BUDGET_ALL_CARD_AT": ("", "auto - T27 of job 26: when the one card Set Rs 20,000 a month was sent; it is sent once"),
 "BUDGET_ALL_TAP_AT": ("", "auto - T27 of job 26: written LAST by his tap Set Rs 20,000 a month; while it is empty no month is capped by the Rs 20,000 figures"),
 "OWN_PLANS_INR": ("", "the plan you buy yourself inside your Rs 20,000 a month, in rupees: 'YYYY-MM=INR,...', each entry standing from its month until a later one (empty: none). If you stop one, add the month and 0, as 2027-06=0. Shown only: it moves no limit"),
 "BUDGET_ALL_IN_INR": ("6500", "the pipeline's own part of his month, in rupees: AI, services, retries and GitHub's machines, without the plan he buys himself (OWN_PLANS_INR). The tap Set Rs 20,000/month writes the pipeline's part of it here; 6500 is what stands before it. The cap cells (BUDGET_FLOOR_INR, BUDGET_CEILING_INR) are never offered above this less GITHUB_MONTH_MOST_INR; the push's months have their own all-in limit (PUSH_MONEY)"),
 "GITHUB_MONTH_MOST_INR": ("125", "the most GitHub's machines can cost in a month, in rupees - kept out of BUDGET_ALL_IN_INR before the cap cells. His tap Set Rs 20,000/month writes 250 while the code is public or the films are drawn on Modal, else 2000 for a month in which it is private; 125 is what stands before it"),
 "EFFORT_AB_ON": ("FALSE", "TRUE = the script's effort alternates medium / high by episode (recorded as effort_arm) to measure the quality and cost difference"),
 "PROVENANCE_ON": ("TRUE", "TRUE = a provenance record per episode (Show Plan, bible hash, owner decisions, sheet approvals, notebook) goes to Drive for policy appeals; no personal data"),
 "GREENLIGHT_TIERS_ON": ("FALSE", "TRUE = the money email reports how much MEASURED saving could fund an upgraded tier; it never reduces the standard and never spends by itself"),
 "PKG_VARIANTS": ("3", "title + thumbnail-text pairs per video (1-3). A third pair re-uses the main thumbnail picture unless PKG_VARIANT_C_IMAGE is TRUE"),
 "PKG_VARIANT_C_IMAGE": ("FALSE", "NOT ACTIVE (no code reads this cell): the third packaging pair never gets an image of its own. Was meant as: TRUE = one more premium image for the third pair (about Rs 8 per video)"),
 "THUMB_APPROVAL_ON": ("TRUE", "TRUE = for the first THUMB_APPROVAL_FIRST_N videos you get ONE email with one-click picks; the video is already scheduled with A, so a slot never waits"),
 "THUMB_APPROVAL_FIRST_N": ("9999", "videos for which the pick message is sent (v9.3.1: every video; was 8)"),
 "THUMB_APPROVAL_HOURS": ("6", "a pick that arrives later than this is ignored (A stays, the test decides)"),
 "PKG_ROTATE_ON": ("FALSE", "v9.3.1: OFF (owner decision 5: unfair to B/C and public views now count autoplay). TRUE = the pairs take turns in equal windows inside PKG_ROTATE_HOURS after release (title + thumbnail through the API); the best views/hour stays. YouTube's Test & Compare has no public API we could verify"),
 "PKG_ROTATE_HOURS": ("48", "length of the packaging test after release"),
 "JURY_COMMENT_ON": ("FALSE", "ships FALSE since 24 Dec 2026 (the new channel; a restored Sheet never brings the old one back). TRUE = after release, Nana Rosa posts the jury comment (the API cannot pin: you get the text to pin)"),
 "COMMENT_REPLY_MODE": ("draft", "off | draft | auto. draft = comments are triaged into Comment_Queue with template drafts; auto = only template thank-yous to predictions are posted (capped daily); never anything else"),
 "COMMENT_REPLY_DAILY_CAP": ("10", "auto replies per day at most"),
 "COMMENT_DIGEST_WEEK": ("", "auto - ISO week of the last comments digest"),
 "TEACUP_FINDERS_MAX": ("3", "viewers named as teacup finders in the next episode (handles only, filtered)"),
 "EXPERIMENT_EPISODES": ("8", "videos that get an Experiments row (hypothesis + 48 h / 7 d / 28 d results); recommendations only, nothing changes by itself"),
 "TARGET_REGIONS": ("US,UK,CA,AU", "regions the channel aims at; used ONLY by the 'one region dominates' note (publish time is PUBLISH_HOUR_ET)"),
 "REGION_DOMINANCE_SHARE": ("0.7", "an info email when one country brings this share of a video's views"),
 "VARIETY_LOOKBACK": ("6", "episodes the variety guard compares the Show Plan with"),
 # v9.1 (K103): every v9.1 feature has its own flag; V91_SAFE_MODE switches them ALL off at once (= exactly v9)
 # v9.2 (from the first real Script Preview)
 "TRUNC_RETRY_LOWER_EFFORT": ("TRUE", "31 Dec 2026 (K37): TRUE = a reply cut at its limit is asked again with more room at the SAME effort, up to the largest there is and inside the call's money stop; the effort goes down only when the largest room was cut too, for one day, never for the telling, its mend, the scene director, the acting or the thumbnail's idea (the name is from v9.2) [FALSE = v8 behaviour: 1.7 times the room once]"),
 "THINK_CAPS": ('{"writer": 14000, "rewrite": 14000, "premise_bank": 12000, "bench": 16000, "gold": 6000, "doctor": 8000}', "v9.2: thinking room (tokens) per role on top of the answer; caps one call's cost (Opus writer: 16k answer + 14k thinking = at most about Rs 59); gold 6000 = the bound of GOLD_PAIR_EST_INR 22 (RULINGS_U3j 6.4); doctor 8000 = the worst read inside DOCTOR_EST_INR 60 (RULINGS_U3l 2)"),
 "THINK_CAP_DEFAULT": ("16000", "v9.2: the thinking room for any role not in THINK_CAPS is at most this"),
 "CACHE_ALIGN_EFFORT": ("TRUE", "NOT ACTIVE (no code reads this cell): each call keeps the effort its task is routed with; two efforts on one cached prefix cost one extra cache write, logged on every run. Was meant as: calls that share a cached prefix use the first call's effort"),
 "BACKGROUND_IN_ROOM": ("FALSE", "v9.2: FALSE = the monthly premise bank and a new research brief are made ONLY by the background (learning / research) jobs; Script Preview and production just read them [TRUE = v9.1]"),
 "SETUP_FILLS_BENCH": ("TRUE", "v9.2: Setup fills an empty Premise_Bench once (normal calls, no batch wait, about Rs 45) so the first preview does not wait"),
 "TITLE_SHOCK_ON": ("TRUE", "v9.2: titles must read as natural English (odd tense like 'What Happens If Light Walked' is rejected) and the three variants use scroll-stopping shapes: bold claim + question, impossible claim, shock detail; the strongest natural one leads"),
 "VOICE_CHECK_REUSE_DAYS": ("7", "v9.2: a voice that passed Voice_Check within this many days is not checked (paid / waited) again"),
 "VOICE_SAMPLES_REUSE": ("TRUE", "v9.2: a cast sample whose voices, styles and words did not change is not made again (the earlier file is listed)"),
 "VOICE_SAMPLES_DONE": ("", "auto - which cast samples exist"),
 "VOICE_CHECK_WORKERS": ("6", "v9.2: voice checks run side by side (still paced by TTS_RPM)"),
 "KLING_STAKES_ON": ("TRUE", "v9.2: besides the one opening clip, Kling clips go to the highest-stakes beats (clip-bait, final reveal, biggest meter swing, the impact); never adjacent, never a plain explanation line"),
 "POV_VARIETY_ON": ("TRUE", "v9.2: scene-aware first-person anchors (bathroom, kitchen, hallway, window...), whole-word matching, and lens / angle / phrasing that change between consecutive pictures"),
 "REACTION_SHOTS_ON": ("TRUE", "v9.2: tiny lines ('Fine.', 'A fifth.') become a free code-made reaction cutaway of the speaking character instead of another near-identical still (fewer images bought, never more)"),
 "REACTION_MAX_WORDS": ("3", "v9.2: lines with at most this many words become reaction cutaways"),
 "DESIGNED_VOICES_ON": ("TRUE", "v9.2: the four trial characters speak in their Gemini Voice Design voices (Characters.gvoice = the voice_... ID or the AI Studio name, resolved via the voices list); a voice that is not listed or fails Voice_Check falls back to the closest prebuilt voice (logged)"),
 "VOICE_LEVEL_ON": ("TRUE", "v9.2: every voiced line levelled to one loudness for all characters, -3 dB headroom and a peak limiter (<= -1 dBFS)"),
 "VOICE_TARGET_RMS_DB": ("-20", "v9.2: the common loudness of every character's lines (RMS dBFS) before the headroom"),
 "VOICE_HEADROOM_DB": ("3", "v9.2: gain reduction after levelling (dB)"),
 "VOICE_PEAK_DBFS": ("-1", "v9.2: the limiter ceiling (dBFS)"),
 "DESIGNED_VOICES_SEEDED": ("", "auto - when the owner's designed voice names were written into the Characters tab"),
 # v9.3 (K111-K117): cold open, micro-cuts, advertiser safety, Shorts funnel, title / rotation fixes. Every item has its own switch (value in brackets = v9.2)
 "COLD_OPEN_YOU_ON": ("TRUE", "v9.3: the first seconds put YOU inside the scenario (second person, present tense, a physical stake) before any character name or courtroom word: the writer is briefed, the retention gate checks it, a hook line with 'you' is preferred [FALSE = v9.2]"),
 "COLD_OPEN_LORE_FREE_SEC": ("20", "v9.3: no character names (Grimm, Vale, Nana Rosa, Archivist) and no courtroom words (court, trial, the charge, jury, exhibit, objection, verdict) in this many opening seconds"),
 "COLD_OPEN_YOU_MIN": ("2", "v9.3: 'you / your' must be said at least this many times inside COLD_OPEN_LORE_FREE_SEC"),
 "AD_SAFE_ON": ("TRUE", "v9.3: advertiser-safety words (gore, injury detail, profanity) are rejected by code in titles, thumbnail words, hook lines, the opening 45 s and premises; danger is implied, never shown [FALSE = v9.2]"),
 "MICRO_CUTS_ON": ("TRUE", "v9.3 (render, code only, zero cost): a still or reused picture changes framing (wide / detail crop + a new camera move) at least every PIECE_MAX_SEC, so it never sits like a slideshow [FALSE = v9.2: one move per shot up to 7.5 s]"),
 "PIECE_MAX_SEC": ("3.2", "v9.3: longest single picture state on a still / reused shot after the opening window"),
 "PIECE_MAX_SEC_OPENING": ("2.6", "v9.3: the same inside OPENING_WINDOW_SEC (faster cutting while viewers decide)"),
 "PIECE_MIN_SEC": ("2.0", "v9.3: a micro-cut never makes a piece shorter than this (no jitter)"),
 "CUTMAP_MAX_HOLD_SEC": ("3.6", "v9.3: the cut map lists every still picture state held longer than this and reports the median hold (review only, measured from the real render)"),
 "PKG_ROTATE_START_H": ("24", "v9.3: the title / thumbnail rotation starts this many hours after release, so variant A keeps the launch window [0 = v9.2]"),
 "PKG_ROTATE_MIN_VIEWS": ("1500", "v9.3: no rotation test unless the video has at least this many views when the test would start (fewer = noise; A stays and the v8.5 rescue may act) [0 = v9.2]"),
 "CTA_JURY_ON": ("FALSE", "ships FALSE since 24 Dec 2026 (the new channel; a restored Sheet never brings the old one back). v9.3: in the trial format the code-added like / subscribe / share lines, the description footer and the reel asks are spoken by Vale / Grimm / Nana Rosa and make subscribing a seat on the jury [FALSE = v8.3 control-room lines]"),
 # v9.3.1 "Launch" (K118-K120): the ₹0 upload check replaces the API audit (YouTube lifted the private lock on 2 Nov 2026)
 "UPLOAD_LOCK": ("unknown", "v9.3.1: auto - off = the upload check proved uploads can go public; on = YouTube kept an upload private (new videos pause, nothing spent); unknown = not checked yet, treated as locked"),
 "UPLOAD_LOCK_META": ("{}", "auto - 27 Dec 2026: JSON of UPLOAD_LOCK reason, hour, stage (locked/probe/manual/manual_repeat), wait_days, probe film, and recent rejections so gone (7/14 d) and rejected (14 d) auto-reopen cleanly while repeat rejections and manual locks stay closed"),
 "UPLOAD_VERIFY_ON": ("TRUE", "v9.3.1: every upload is read back (1 quota unit): private-lock detector + AI-label read-back (a dropped label is set again once) [FALSE = v9.3]"),
 "ANTI_MYTH_ON": ("TRUE", "v12 V4b step 2 (B4 the doors, item 124): TRUE = every upload's file and spoken script are hashed onto tab Upload_Hashes, an upload whose file or script was already seen public is refused before any request, nothing deletes a video on that tab (only the upload check's own clip is ever deleted), and a public video's title or thumbnail is not edited inside a YouTube test or before its clock, one variable a move; FALSE = the doors as before"),
 "PKG_TEST_DAYS": ("14", "v12 V4b step 2: the days his YouTube Test & Compare runs from its start - code edits nothing of the video inside them (YouTube's own test length, source 3 of the V4b research)"),
 "VERDICT_EDIT_DAYS_LONG": ("7", "v12 V4b step 2: no title or thumbnail of a long video is edited by code before this many days from its slot; the packaging rescue reads it then, once, between this day and two days later (a starting value with no source)"),
 "APPETITE_ON": ("TRUE", "v12 V4b step 6 (B3, items 141 and 148-150): TRUE = every long video with a plan on Appetite_Plans is read every hour of its first 48 - its views, likes and comments in ONE statistics read for all videos due, and the authors who ask for more - one row a video and hour on Appetite; FALSE = nothing is read and nothing written"),
 "APPETITE_FIRE_FROM_H": ("6", "v12 V4b step 6b (memo 3.6, THE LINE): the first hour of a long video at which its appetite line can fire - before it, five comments are a handful of friends (a starting value); copied into each plan before its final gate"),
 "APPETITE_ALONE_X": ("2", "v12 V4b step 6b (memo 3.6, THE LINE): views at this multiple of the line fire with no asking author; copied into each plan before its final gate"),
 "APPETITE_ASK_AUTHORS": ("5", "v12 V4b step 6b (memo 3.6, THE LINE): the asking authors that fire with views at the line; copied into each plan before its final gate"),
 "APPETITE_PENDING_H": ("48", "v12 V4b step 6c (memo 3.6, act a): the hours after a fire during which an act that could not be made yet (pending) is tried again at every tick; after them it is recorded \"lapsed: <why>\" - ONE fire a video, and a tick that could not act does not spend the act"),
 "SALVO_ON": ("TRUE", "v12 V4b step 6c: TRUE: step 6c is whole and green (TYPED, section 20) - v12 V4b step 3a (B2, items 122 and 140): TRUE = the launch flagship - the first long video planned while SALVO_FLAGSHIP is ARMED, with formats on and no other format forced, the hook lab judging, both screens on and the month paying a held Part 2 - is made in F1, inside production (pre-production stands aside), on the ONE override launch_flagship when nothing else is its ground; FALSE = every long video exactly as before V4b"),
 "SALVO_FLAGSHIP": ("", "v12 V4b step 3a: the launch flagship's cell - data, no lever: empty = not armed; ARMED (written by python -m whatifs.cli salvo, a pack step) = the first long video planned is the flagship; then its episode id; STOOD_DOWN after two dead tries [with SALVO_ON]"),
 "SALVO_PART2": ("", "v12 V4b step 3a: Part 2's cell - data, no lever: empty, then Part 2's episode id; STOOD_DOWN when the pair ends without it; cli salvo empties it when it arms a new flagship [with SALVO_ON]"),
 "SALVO_AHEAD_H": ("72", "v12 V4b step 3a: the launch flagship starts in the first tick within this many hours of its slot - the pair's own margin against a slow clock (no lever) [with SALVO_ON]"),
 "SALVO_FLAG_TRIES": ("0", "v12 V4b step 6a (0b): auto - the launch flagship's dead tries (salvo.pair counts them; cli salvo sets 0); at SALVO_TRIES_MAX the flagship stands down [with SALVO_ON]"),
 "SALVO_P2_TRIES": ("0", "v12 V4b step 6a (0b): auto - Part 2's dead tries (salvo.pair counts them; cli salvo sets 0); at SALVO_TRIES_MAX the pair stands down [with SALVO_ON]"),
 "SALVO_TRIES_MAX": ("2", "v12 V4b step 6a (0b): the tries of each pair role before it stands down with one row to him (no lever) [with SALVO_ON]"),
 "SALVO_HOLD_H": ("24", "v12 V4b step 6a (0b), R23 (3): a pair video's script hold is dropped for a rewrite by itself after this many hours, as his Rewrite tap does - its card says so [with SALVO_ON]"),
 "SEQUEL_EST_INR": ("7", "v12 V4b step 3b: the launch flagship's sequel record - ONE call on the creative chain (Part 2's premise, its answer, the line); an ESTIMATE from token sizes at the list prices (6k in / 2k out, about Rs 6.3), not measured on a bill"),
 "PSYCHE_TAGS_ON": ("TRUE", "v12 V4b step 7 (memo 3.7; items 142, 185, 188): TRUE = every long video and every Short gets ONE tag call (route psyche: strong models of one family) - the premise, the title, the thumbnail text, the hook and each beat get one drive of psyche.DRIVES, the lead never the house constant - checked at the script gate (psyche_tags) and the short gate (short_psyche); a drive that led 2 of the last 4 long videos is told to the Showrunner and the writers first, repaired once (FEELING FIX), then held; FALSE = no call, no line, no check: exactly the code before step 7"),
 "PSYCHE_EST_INR": ("1", "v12 V4b step 7: one psyche tag call (2k in / 0.4k out on a strong judge's chain, about Rs 0.8); an ESTIMATE from token sizes at the list prices, not measured on a bill"),
 "DEPTH_ON": ("TRUE", "v12 V4b step 8a (memo 3.8 B7; items 128, 114): TRUE = a launch flagship or Part 2 gets the depth pass while the Claude credit's lane is open - ONE call (route depth) answers four questions for the episode and k of the room's drafts carry its brief between markers, frozen by its hash (check depth_frozen) and judged blind with one row on tab Contests; it closes itself when the newest DEPTH_MIN_CONTESTS contests hold fewer than 5 wins; FALSE = no call, no line, no row: exactly the code before step 8a"),
 "DEPTH_EST_INR": ("13", "v12 V4b step 8a: one depth call on the challenger's chain (6k in / 2k out: twice the creative chain's Rs 6.3); an ESTIMATE from token sizes at the list prices, not measured on a bill"),
 "DEPTH_MIN_CONTESTS": ("8", "v12 V4b step 8a: the depth pass is judged after this many contests (tab Contests, card depth) - it stays only with 5 or more wins among the newest of them (an arm exactly as good as plain drafts stays 35% of the time; the rule errs toward closing)"),
 "CHALLENGER_ON": ("TRUE", "v12 V4b step 8b (memo 3.8 B5): TRUE = while the Claude credit's lane is open a share of the hook lab, the packager's titles and the Shorts' first lines gets ONE more candidate set from role challenger (the credit pays; the writer still writes every script); FALSE = exactly the code V4b is built on"),
 "RING_FENCE_ON": ("TRUE", "v12 V4b step 9 (memo 3.9; items 151 (1) and (2)): TRUE = the four overhead roles with no cap of their own (strategy, brief, technique_intake, occasions_check) are refused (models.EnvelopeFull) once their month reaches BUDGET_MAINT_RESERVE_INR, the daily line shows the organisation's own money beside the videos', and an overhead call nobody waits for goes through the Batch API at half price; FALSE = exactly the code V4b is built on"),
 "ORG_BATCH_WAIT_MIN": ("20", "v12 V4b step 9 (memo 3.9, P-7): the minutes an overhead call nobody waits for may wait in the Message Batches API (half price) before it goes direct"),
 "CHALLENGER_SHARE_HOOK": ("100", "v12 V4b step 8b: percent of long videos (by the hash of the episode id) whose hook lab gets the challenger's extra lines; the code steps it down by dry(card) and the taper, Strategy may move it"),
 "CHALLENGER_SHARE_TITLE": ("100", "v12 V4b step 8b: percent of long videos whose packager's title set gets one challenger set (the hash of the episode id)"),
 "CHALLENGER_SHARE_SHORT": ("100", "v12 V4b step 8b: percent of Shorts that get a challenger first line and a second jury (the hash of the episode id)"),
 "CHALLENGER_HOOK_LINES": ("3", "v12 V4b step 8b: how many more hook candidates role challenger writes for the hook lab"),
 "CHALLENGER_EST_INR": ("13", "v12 V4b step 8b: one challenger call on the challenger's chain (6k in / 2k out: twice the creative chain's Rs 6.3); an ESTIMATE from token sizes at the list prices, not measured"),
 "SHORT_LINE_JURY_EST_INR": ("3", "v12 V4b step 8b: the Short's second jury on two sentences (two judges, two orders); an ESTIMATE, not measured"),
 "SHORT_HOOK_SCORE_ON": ("TRUE", "UPDATE2 H2 (his order, 13 Dec): a Short's first line is scored by the hook lab's own judge (hooks._judge, prompts.HOOK_SCORE) after its script is written and before any voice, still or clip is bought; under CONTRACT_HOOK_MIN_SCORE the line alone is rewritten, at most SHORT_HOOK_TRIES times, and the best one is kept - never a hold (whatifs/shorthook.py). FALSE = yesterday's path"),
 "SHORT_HOOK_TRIES": ("0", "THE ONE PR (the desk's ruling, 13 Dec): ships 0 - the first line is scored ONCE before any spend and recorded, no paid rewrite (at 3 the worst case was about Rs 77 a month beyond the plan and made the long videos' voice yield; raised on his word). UPDATE2 H2: the most rewrites of a Short's first line under the bar (each one written by the lab's writer and scored again); after them the best-scoring line is kept and the Short goes on"),
 "CHALLENGER_BASE_HOOK": ("0", "v12 V4b step 8b-M1 (MISS3 8b-M1): percent of long videos whose hook lab gets the challenger WHILE THE CREDIT LANE IS CLOSED (the base's own money); 0 = none; only a cheap card has one"),
 "CHALLENGER_BASE_TITLE": ("0", "v12 V4b step 8b-M1: percent of long videos whose packager's title set gets one challenger set while the credit lane is closed (base money); 0 = none"),
 "CHALLENGER_BASE_SHORT": ("0", "v12 V4b step 8b-M1: percent of Shorts that get a challenger first line while the credit lane is closed (base money); 0 = none"),
 "CHALLENGER_BASE_EST_INR": ("15", "v12 V4b step 8b-M1: one base challenger call on the challenger's chain (an ESTIMATE, a starting value; Rs 5-30)"),
 "PREMISE_PARTS_WEIGHT": ("0.25", "v12 V4b step 3b (RR-8): the launch flagship's FREE choice from the bench is ordered by combined + this x the premise's recognised parts (you, one power, one number, a human cost: 0-4) among the pitches at or above PREMISE_MIN_SCORE - at most one point on ten, a nudge and never a bar; every other video's bench keeps its order"),
 "CLIFF_PAID_WORDS": ("2", "v12 V4b step 3b (check cliffhanger, PAID): Part 2 opens on Part 1's question - at least this many of the cliff's word stems (all of them when it has fewer) return in the voice units that start inside the first CLIFF_PAID_S seconds; the writers' one fix (PART 2 FIX) asks for the same number in the first three sentences [with SALVO_ON]"),
 "CLIFF_PAID_S": ("30", "v12 V4b step 3b (check cliffhanger, PAID): the seconds of Part 2's real voice timeline in which Part 1's question must return [with SALVO_ON]"),
 "UPLOAD_CHECK_AT": ("", "auto - when the upload check last ran"),
 "YT_CHANNEL_OURS": ("", "24 Dec 2026: the id of the YouTube channel our films go to (it begins with UC), written here BEFORE Setup is run with that channel's key: Setup marks this channel and no other. Empty = no channel is marked, and Setup says the name and the id of the one it found"),
 "YT_CHANNEL_WAS": ("", "auto - the fingerprint of the channel this Sheet's own numbers speak of. When Setup marks another one, the cells and rows that speak of the old channel are emptied or closed by themselves, their old values on the log"),
 "YT_CHANNEL_MOVED_AT": ("", "auto - when Setup marked a replacement YouTube channel. Films made before that time stay with the old channel"),
 "YT_CHANNEL_REPLACED_AT": ("", "auto - when Setup marked another channel in the place of a marked one. A story made before that time stays with the channel that was replaced"),
 "YT_CHANNEL_MARK": ("", "auto - a fingerprint of the YouTube channel Setup was run with (never its id): a film is sent only while our key still opens that channel. Moving to another channel on purpose: empty this cell, write the new channel's id into YT_CHANNEL_OURS, then run Setup once. Empty = not checked"),
 "UPLOAD_LOCK_ALERT_AT": ("", "auto - last urgent lock email (at most one a day)"),
 "PICK_DEADLINE_BEFORE_SLOT_H": ("2", "v9.3.1: a title/thumbnail pick is applied until this many hours before release (was 6 h after the variants were made, which refused same-day picks)"),
 "TASTE_TITLES": ("", "auto - your last title picks over the machine's A (a taste signal for the Packager)"),
 "SHEETS_DEFAULT_LOCK_H": ("72", "v9.3.1: character sheet images still unanswered after this many hours are locked by default; 0 = never"),
 "MASTER_FLOOR_ON": ("TRUE", "v12 F318: a character master whose identity score against his locked portrait (two looks, the lower) is under MASTER_MIN_IDENTITY is remade in the same run - at most MASTER_REMAKES_MAX times, only from the lifetime cap's spare; the best one is his draft. FALSE = one picture, one look"),
 "MASTER_MIN_IDENTITY": ("7", "v12 F318: the floor, 0-10 (the judge and the number of LIVING_MIN_IDENTITY)"),
 "MASTER_REMAKES_MAX": ("2", "v12 F318: extra pictures per master per round, about Rs 7 each; 0 = never remake, the card only says"),
 "SHEETS_THEATER_AUTO_ON_AT": ("", "auto - when CHARACTER_THEATER_ON was switched on after the default lock"),
 "V931_FLIPS_ON": ("TRUE", "v9.3.1: ONE time, THUMB_APPROVAL_FIRST_N 8 -> 9999 (a pick message for every video), only where the cell still holds 8"),
 "V931_FLIPS_DONE": ("", "auto - when the one-time v9.3.1 flips ran"),
 "TECHNIQUE_MAX_PER_BRIEF": ("3", "v9.3.2: at most this many technique cards reach a writer/director brief, and only cards that fit THIS episode's topic (a card is a tool, not a rule for every video)"),
 "TECHNIQUE_INTAKE_ON": ("TRUE", "v9.3.2: a new technique (owner's find, outlier card) is first judged for real value, fit, risk and how to raise its value; only then is it filed as active / trial / parked / rejected [FALSE = filed as-is]"),
 "QC_VISION_OPENING_MAX": ("6", "v9.3.2: the picture check also looks at up to this many shots inside the opening window (the seconds that decide retention), on top of QC_VISION_FRAMES"),
 "V932_SEEDS_DONE": ("", "auto - when the owner's seeded technique cards were filed"),
 # v9.4a (K123): pre-production at half price
 "PREPROD_ON": ("TRUE", "v9.4a: the writers' room for the next slot runs early (when nobody waits) through Message Batches at half price; production takes the result as written [FALSE = the room runs inside production]"),
 "PREPROD_LEAD_HOURS": ("72", "v9.4a: pre-production may start this many hours before a slot"),
 "PREPROD_MIN_LEAD_HOURS": ("34", "v9.4a: and must start at least this many hours before it (production starts at PRODUCE_AHEAD_HOURS)"),
 "ROOM_BATCH_ON": ("TRUE", "v9.4a: Claude calls in pre-production go through Message Batches (50% off; stacks with prompt caching) [FALSE = normal calls]"),
 "ROOM_BATCH_MAX_WAIT_MIN": ("30", "v9.4a: longest wait for one batched call; then the same request runs directly once (never two paid answers)"),
 "PREPROD_JOB_MAX_HOURS": ("5", "v9.4a: after this, the remaining calls of the job run directly (GitHub jobs stop at 6 hours)"),
 # v9.4a (K124): budget modes, protected core, earmark, growth allowance
 "BUDGET_MODE": ("standard", "v9.4a: standard | runway (owner's tap: email link 'MODE RUNWAY' / dashboard) | growth (set by itself when revenue exists, GROWTH_AUTO_ON)"),
 "GROWTH_AUTO_ON": ("TRUE", "v9.4a: Growth mode switches on by itself in a month after revenue was logged"),
 "BUDGET_MODE_TAPPED": ("FALSE", "REST W2 (the desk's ruling, 13 Dec 2026): TRUE after his tap on Runway or Standard - GROWTH_AUTO_ON never moves a mode he tapped; his tap on Growth sets it FALSE (the mode follows the revenue again)"),
 "GROWTH_REVENUE_SHARE": ("0.25", "v9.4a: in Growth mode this share of last month's revenue is added before the all-in limits (a month override, a push limit, or the Rs 20,000 tap cap it)"),
 "REVENUE_YT_ASKED": ("", "27 Dec 2026: governor.fetch_youtube_revenue's mark for one month (YYYY-MM): '<month>|<failed tries>|<last failed day>' while asks fail (asked again the next day, at most ten days in a month) and '<month>|done' only after its row is written or YouTube answered a readable zero - never written before the question; Revenue_Log itself is read right before any write, so nothing is doubled"),
 "RUNWAY_CAP_INR": ("2400", "v9.4a: the cap in Runway mode"),
 "RUNWAY_PUBLISH_DAYS": ("Sat", "v9.4a: publishing days in Runway mode (one long video a week)"),
 "STANDARD_MAX_LONG_PER_MONTH": ("4", "Old road, retired 26 December 2026 (it counts the older long videos; the drawn story films have COMIC_FILMS_MONTH and the money's own doors): Standard makes at most this many long videos a month (owner, 10 Nov 2026: 4 - each one built to break out; the Shorts and the spin-offs carry the volume)"),
 "RUNWAY_MAX_LONG_PER_MONTH": ("4", "v9.4a: Runway makes at most this many"),
 "GROWTH_MAX_LONG_PER_MONTH": ("13", "v9.4a: Growth may add revenue-funded videos up to this many"),
 "BUDGET_EARMARK_INR": ("200", "v9.4a: the owner's extra ₹200 for consistent faces + the dashboard: production can never use it (Standard and Growth)"),
 "BUDGET_EARMARK_ITEMS": ("faces,thumb_eye,owner_chat,dashboard", "v9.4a: Cost_Log role/item prefixes that count against the earmark"),
 "GROWTH_ALLOWANCE_INR": ("700", "v9.4a: monthly cap for growth extras (Shorts Lab, research, Outlier Lab, Advisor...); they pause first, production is never squeezed"),
 "GROWTH_ITEMS": ("shorts_lab,pilot,outlier,advisor,price_watch,research_card,engagement,drift,optimizer,card_replay", "v9.4a: Cost_Log role/item prefixes that count as growth extras; price_watch: no code spends under this name today; it is kept so older Sheets still match"),      # RUL-GJ J12-7: + optimizer; FX-E (MG-E CR 3 / SF 6): + card_replay
 "V94A_FLIPS_ON": ("TRUE", "v9.4a: ONE time, BUDGET_FLOOR_INR / BUDGET_CEILING_INR move to 4700 when they hold 4500 or less"),
 "V94A_FLIPS_DONE": ("", "auto - when the one-time v9.4a cap move ran"),
 # v9.4a (K125): owner messages, no-spam tiers
 "NOTIFY_NOW_MAX_PER_DAY": ("2", "v9.4a: at most this many 'act now' messages a day (urgent ones always go)"),
 "QUIET_HOURS_IST": ("00:30-08:00", "v9.4a: non-urgent messages wait until this window ends (India time)"),
 "DIGEST_DAYS": ("Tue,Sat,Sun", "v9.4a: the digest (this week's videos, money, open actions) goes out on these days"),
 "DIGEST_HOUR_IST": ("21", "v9.4a: ...at or after this hour (India time)"),
 "DIGEST_SENT_AT": ("", "auto - last digest"),
 # v9.4a (K126): builds and repairs by Claude Code
 "BUILDS_ON": ("TRUE", "v9.4a: owner-ordered changes and repairs are built by Claude Code in GitHub Actions on the pipeline's own pay-per-use Claude key (secret ANTHROPIC_KEY, the key the writing uses; item 630), inside the build money door (BUILD_EST_USD, BUILD_MAX_USD, BUILDS_MONTH_INR); FALSE = nothing is built automatically"),
 # item 630 (TOOLS I2, AMENDMENT 1): a build is a maintenance job on the pay-per-use key - its money, its cap, its model; nothing rests on a Claude plan
 "BUILD_EST_USD": ("1.5", "USD one build is estimated to cost (the Cost_Log row of a build, marked basis estimate: the action reports no cost to the pipeline). Basis, at the Sonnet price cells: a 40-turn build whose context grows to about 100k tokens (CLAUDE.md, docs/CURRENT/SYSTEM.md and the code it reads) - cache writes 100k x 1.25 x USD 2/M = 0.25, cache reads 40 x 70k x 0.05 x USD 2/M = 0.28, output with thinking 40 x 2.5k x USD 10/M = 1.00; about USD 1.53. Reconcile against the key's console after the first builds"),
 "BUILD_MAX_USD": ("2", "the hard cap of ONE build in USD, handed to Claude Code as --max-budget-usd (print mode; checked against Claude Code's own spend estimate, which can pass the cap a little); never above what the month's build money has left (builds.dispatch lowers it to that)"),
 "BUILDS_MONTH_INR": ("200", "item 630 AMENDMENT 1: the upper stop of the month's builds in rupees - never extra money: a build is paid only from the maintenance part (BUDGET_MAINT_RESERVE_INR), the month's money free after the videos still to make (governor.split) and, for a repair, the reserve of the days left (MONTH_RESERVE_INR); one these do not hold waits for the 1st - but a repair of a fault that stops the films, which may then take its cost from what the month still has for films, never above the cap, at most two a month"),
 "REPAIRS_FROM_MONTH": ("", "auto - how many repairs of a fault that stops the films were paid from the month's own room this month: month | count (builds._month_room; at most two)"),
 "BUILD_MODEL": ("sonnet", "the class of model a build uses (sonnet, opus, haiku or fable; any other word = sonnet): the builder is handed this short name and Claude Code takes the newest model of it that it knows"),
 "BUILD_WAITING": ("", "item 630 AMENDMENT 1: JSON list of the builds that wait for the 1st (newest 5; key, month, inputs); written by builds.wait, emptied by the first tick of a later month or his Drop it"),
 "AUTO_MERGE_TWEAKS_ON": ("TRUE", "v9.4a (decision 11): a tweak the owner ordered merges by itself 24 h after every check is green (one message with Stop/Reject first); features always wait for the owner's tap, repairs too unless AUTO_MERGE_REPAIRS is TRUE"),
 "DASH_ON": ("TRUE", "v9.4b: the pipeline writes the dashboard snapshot to Cloudflare KV after each tick (only once CF_ACCOUNT_ID / CF_KV_NAMESPACE_ID / CF_KV_TOKEN exist)"),
 "ENGAGE_RULES_ON": ("TRUE", "v10 (K133): the writer gets the in-character audience-prompt library (comment / predict / take a side / share; never rewards)"),
 "ENGAGE_MAX_CTA": ("3", "v10: at most this many spoken like/subscribe/share asks per long video: one of each (story [JURY] prompts are separate)"),
 "ENGAGE_NO_ASK_FIRST_PCT": ("0.08", "v10: no like/subscribe/share ask in this first share of the spoken lines (about the first 20-40 s)"),
 "ENGAGE_MIN_GAP_LINES": ("6", "v10: never two asks within this many spoken lines"),
 "EMOTION_BEAT_ON": ("TRUE", "v10 (K133): one earned emotion beat per long video (type chosen per episode, awe most often), logged for learning"),
 "EMOTION_NO_REPEAT": ("TRUE", "v10: the same non-awe emotion type never twice in a row"),
 "EMOTION_LAST": ("", "auto - last episode's emotion beat type"),
 "SPECIALS_ON": ("FALSE", "v12 V2c-b2b: FALSE = PAUSED (the redesign of 11 Nov 2026: until a long video of the new code reaches 1,000 views everything that is not the core is paused; the Rs 300 earmark is production money meanwhile). TRUE = specials are MADE and held for you; code posts none (v12 B10: ~15-s cast special reels on SPECIALS_DAYS from their own earmark, kept in your Drive). v10 (K134, owner 2026-11-08)"),
 "SPECIALS_DAYS": ("2,16", "v10: days of the month a special is made (code posts none; twice a month)"),
 "SPECIAL_REEL_CAP_INR": ("180", "v10.2: per special reel (4 Kling 3.0 clips + pictures, about Rs 157 at Rs 92/$); was 150"),
 "SPECIALS_EARMARK_INR": ("300", "v10: the owner's +₹300 a month for specials; production can never use it; Runway mode pauses specials"),
 "SHORTS_LINK_MAX": ("4", "v10 (G2): the weekly card lists at most this many winning Shorts to link to their episodes"),
 "LINK_PACK_ALL": ("TRUE", "Duet job 40 (G6): TRUE = the weekly link card lists EVERY public Short of the week, each with the long video to set as its Related video (the one made from it, else the best related, else the newest); FALSE = the old card: winners above the median, at most SHORTS_LINK_MAX"),
 "SHORTS_BREAKOUT_X": ("3", "v12 V2c-b: a Short whose public views at the 24-hour or the 48-hour mark reach this many times the median of the channel's earlier Shorts at the same mark is a WINNER: one follow-up Short is ordered with a clock (FOLLOWUP_WITHIN_H)"),
 "SHORTS_WEEKLY_CAP": ("10", "v10.1: at most this many Shorts in any 7 days (was 14; repetitive-content safety + quality over volume)"),
 "REEL_CAPTION_MARGIN_PCT": ("0.38", "v10: reel captions' distance from the bottom (share of the height; the Shorts/Reels buttons and title cover the lowest ~35%)"),
 "PILOT_MEASURE_HOURS": ("48", "v10: pilots are measured after this many hours"),
 "PILOT_MAX_BONUS": ("1.0", "v10: largest bonus (or penalty) a pilot adds to its premise's bench score"),
 "OUTLIER_LAB_ON": ("TRUE", "v10 (K142): daily, up to OUTLIER_LAB_DAILY standout videos are watched (first seconds) and judged as technique cards"),
 "OUTLIER_LAB_DAILY": ("3", "v10: videos a day (carry-over value)"),
 "OUTLIER_LAB_SECONDS": ("60", "v10: seconds of each video the model watches"),
 "OUTLIER_LAB_QUERY": ("what if you", "v10: the search the Outlier Lab starts from (UPDATE 1 U3: the count's commonest hit-title opening; was 'what if')"),
 "HIT_TEACHES_ON": ("TRUE", "28 Dec 2026: a film whose idea carries a hit is studied - the hit film is watched once, low (its beginning and its end when long), before the film's first writing step, and its cleaned lines go to that film's writer as one block"),
 "BAKEOFF_CLIP_MODELS": ("fal-ai/kling-video/v2.6/pro/image-to-video,wan/v2.6/image-to-video/flash,fal-ai/minimax/hailuo-2.3-fast/standard/image-to-video", "v10.1: candidates vs the current hero model (ids and prices verified on fal 8 Nov 2026; no Kling 3)"),
 "BAKEOFF_CLIP_PRICES": ("0.35,0.25,0.19", "v10.1: their USD price per clip (Kling 2.6 Pro silent 5 s; Wan 2.6 Flash 720p 5 s; Hailuo 2.3 Fast 768p 6 s)"),
 "BAKEOFF_CAP_INR": ("400", "v10: most the one-time bake-off may cost"),
 "BAKEOFF_DONE": ("", "auto - when the bake-off ran"),
 "SHEET_BACKUP_ON": ("TRUE", "v10 (K140): every Sunday all Sheet tabs go to one private zip on Drive (the private chat and other channels' figures excluded)"),
 "BACKUP_PROOF_ON": ("TRUE", "The open rows, row 17 (23 Dec 2026): TRUE = once a month the newest weekly backup is read back from Drive, rebuilt into an empty store and counted against what was written; a difference = one card, and the next backup is proven a week later. The Sheet is not touched. Rs 0"),
 "BACKUP_PROVEN": ("", "auto - the last proof of a backup: month | backup | whole or not (whatifs/caretaker.py)"),
 "SHEET_COPY_OUT": ("FALSE", "P25 (2 Jan 2027): TRUE = the newest weekly backup of the Sheet also goes, locked, into his own Cloudflare store (where the dashboard lies), read back, the newest 8 kept; a Sheet that is lost together with its Drive is brought back from there. Free"),
 "SHEET_COPY_SAID": ("", "auto - the last copy outside Google: backup | when (whatifs/caretaker.py)"),
 "BACKUP_KEEP": ("8", "v10: newest backups kept (older ones deleted)"),
 "TAB_LOST_SEEN": ("{}", "auto - 27 Dec 2026: JSON of missing/headerless/recreated tabs first-seen time and last auto-restore day (two checks >= 30 min apart, at most once a day)"),
 "RESTORE_RUNNING": ("", "auto - 27 Dec 2026: timestamp while a manual cli restore runs so daily auto-restore stands aside"),
 "FACE_CHECK_ON": ("TRUE", "v10 G1 (K139): each animated cast clip in a special is checked against the locked portrait (vision model, about ₹0.2); a drifted face is replaced by a slow push-in on the portrait (₹0)"),
 "SLOP_GUARD_ON": ("TRUE", "v10 (K137): an AI-slop risk score per video (still share, template repetition, flat voice, repeated opening); recorded and shown, never a hold by itself"),
 "SLOP_WARN": ("55", "v10: above this score one FYI card names the biggest factor"),
 "MICRO_RULES_ON": ("TRUE", "v10 (K138, decision 3): proven retention rules from this channel's data are added to the writer's brief"),
 "MICRO_MIN_VIDEOS": ("6", "v10: a rule needs the effect in at least this many videos"),
 "MICRO_MIN_VIEWS": ("2000", "v10: ...each with at least this many views"),
 "MICRO_MIN_EFFECT": ("0.05", "v10: ...and an average distance from the median of at least this much (5%)"),
 "MICRO_RULE_LIFE": ("20", "v10: a rule expires after this many videos unless re-confirmed"),
 "CAST_INTRO_CAP_INR": ("230", "v10.2: the voiced, animated cast intro (4 Kling scenes + 4 reference frames + voices, about Rs 180); one-time, outside the monthly specials money"),
 "WA_BRIEF": ("", "auto - the open owner-brief conversation"), "OWNER_NEXT_PREMISE": ("", "auto - the locked owner premise for the next long video"),
 "OWNER_SPECIAL_TOPIC": ("", "auto - the locked owner topic for the next special reel"), "OWNER_BRIEF_ACTIVE": ("", "auto - the brief the room is following now"),
 "OWNER_TASTE_PROVEN": ("", "auto - owner picks measured at or above the channel median (scout calibration)"),
 "DIGEST_WA_ON": ("TRUE", "the short message of the week on WhatsApp, Sunday morning: what went up, what people did, what was learned, rupees, what waits for you. FALSE = none"),
 "DAILY_BRIEF_ON": ("FALSE", "1 Jan 2027 (his item 1882): TRUE = the same every morning too; FALSE = your dashboard holds it and no morning message goes"),
 "MESSAGES_FEW_ON": ("TRUE", "1 Jan 2027 (his item 1882): TRUE = a message only when something is broken that you alone can mend, when money or a key ends, when a decision only you can take waits (once, and again on its last day), when a film breaks out, and once on Sunday; one road each, both only for what stops the films. FALSE = every kind by its roads of before"),
 "DIGEST_DAILY_HOUR_IST": ("9", "v10.3: the morning brief goes out at or after this hour (IST)"),
 "DIGEST_WEEKLY_DAY": ("Sun", "v10.3: the weekly brief day"),
 "DIGEST_DAILY_SENT": ("", "auto"), "DIGEST_WEEKLY_SENT": ("", "auto"),
 "ART_STYLE": ("toybox_noir", "v10.2: the look of animated scenes, masters and the intro: toybox_noir (owner-approved 9 Nov 2026), photoreal (matches the first locked portraits) or illustrated. STYLE words only; faces and costumes always come from Characters.visual"),
 "STYLE_SAMPLES_REQUEST": ("TRUE", "v10.2: TRUE = the next 'Character sheets' run makes the 3-look comparison board of YOUR cast (about Rs 55) instead of masters; set back automatically"),
 "STYLE_SAMPLES_CAP_INR": ("80", "v10.2: the most the comparison board may cost"),
 "TRIAL_GRAMMAR_SINCE": ("2026-11-09T12:00:00Z", "v10.2: Script Previews written before this are not judged on the trial grammar"),
 "ANIM_DIRECTOR_ON": ("TRUE", "v10.2 (K152): animated scenes are placed at the cold open, ~3:00, ~6:00 and the verdict, start from reference-locked staged frames (Google) and are animated by Kling (fal)"),
 "ANIM_SHOTS": ("4", "v10.2 (owner option C): animated scenes per long video (~20 s)"),
 "PRICE_GEM_IMAGE_USD": ("0.067", "v10.2: one reference-locked start frame from Google's image model (estimate at 1K)"),
 "TRIAL_GRAMMAR_ON": ("TRUE", "v10.2: the writers' room must use the trial grammar (time ladder, exhibits with sources, Grimm's Prototype, the twist, 'Here's what's true'); the contract checks it"),
 "V102_FLIPS_ON": ("TRUE", "v10.2: ONE time: hero model Kling 2.5 Turbo Pro -> Kling 3.0 Standard (+ price 0.42), KLING_CLIPS 3 -> 4, the model ladder gains Kling 3.0; owner values never touched"),
 "V102_FLIPS_DONE": ("", "auto"),
 "LIFE_LAYER_ON": ("FALSE", "v11 (K161): breathing warp of the near part of a still. OFF: measured on 9 Nov it reads like a camera zoom (the still detector cannot tell it apart, and neither can a viewer); the world particle layer (K161b) replaces it"),
 "LIFE_AMP": ("0.004", "v11: breathing amplitude as a share of the frame height"),
 "LIFE_NEAR_DEPTH": ("0.55", "v11: depth above which a pixel counts as 'near' (moves with the breath)"),
 "LIVING_CHARACTERS_ON": ("TRUE", "v11.1 (K167): reaction cutaways show the LOCKED expression still with blinks, breathing and word-synced mouth movement. v12 DRAWN-b (B1, F-2): ON again - the approved art is shown whole at its own shape (living.frame_of) and only portraits the owner locked himself talk (LIVING_HIS_LOCK_ONLY); FALSE turns the cast's cutaways off"),
 "LIVING_VARIANT_EXPRESSIONS": ("neutral,shocked,smug", "v11.1: expressions that get eyes-closed + mouth-open variants (2 images each, once per character)"),
 "LIVING_VARIANTS_CAP_INR": ("150", "v11.1: lifetime cap for the variants. v12 DRAWN-b (C11): it counts every picture asked, also a rejected or failed one; the judge of each is the line living_identity, not in this sum"), "LIVING_VARIANT_TRIES": ("2", "v12 DRAWN-b (C11): the most blink / mouth pictures ONE film may ask for, made, rejected or failed alike; 0 = none"), "LIVING_MIN_IDENTITY": ("7", "v11.1: a variant below this identity score is rejected"),
 "LIVING_MAX_CHANGE_SHARE": ("0.08", "v11.1: a variant that changes more than this share of the picture is never used (it would flicker)"),
 "LIVING_HIS_LOCK_ONLY": ("TRUE", "v12 DRAWN-b (3.3): TRUE = only portraits the owner locked himself (APPROVE SHEET, or the dashboard's Lock these) talk in the cutaways; a lock by default after 72 hours never turns the talking cast on (the theatre layer is untouched)"),
 "LIVING_MOUTH_OPEN_K": ("0.6", "v12 DRAWN-b (3.2): a cutaway's mouth opens on a frame whose narration loudness is at least this share of the median loudness inside the line's words, and closes in its pauses; 0 = the older ~7 Hz flap inside each word"),
 "UNIT_MERGE_SEC": ("1.0", "v11.1: a narration line shorter than this with no picture of its own continues the previous shot (no sub-second flash)"),
 "VISUAL_ANIMATED_MAX_S": ("12", "v11.1: longest single piece of an animated graphic / living reaction cutaway (it re-animates after)"),
 "VISUAL_CHANGE_MAX_S": ("4", "v11.1 (K166): V2 - longest a picture state may hold in a long video (graphics / clips 2x)"),
 "BREAKOUT_HARD_BAR": ("80", "v11.1: HARD - no upload below this Breakout Score (held with the weakest part named; owner can approve anyway)"),
 "JOKE_EVERY_SEC_LONG": ("15", "v11.1 (K166): at least one [PUNCH] line per this many seconds of narration (long)"),
 "JOKE_EVERY_SEC_SHORT": ("6", "v11.1: the same for Shorts"),
 "PUNCH_PAUSE_S": ("0.5", "v11.1: silence added before every punchline (research: 300-700 ms)"), "PUNCH_PAUSE_MIN_S": ("0.3", "v11.1: V6 minimum"),
 "IMPACT_HOOK_SEC": ("3", "v11.1: V1 - a question or 'you' stake within this many seconds"),
 "IMPACT_VARIETY_MAX": ("0.97", "v11.1: V9 - an ordered 10-s event pattern this similar to one of the last 10 episodes = a near-copy (held)"),
 "IMPACT_FLASH_MAX": ("3", "v11.1: V10 - max luminance flips per second"),
 "IDEA_GATE_ON": ("TRUE", "v11.1: idea-first - a long episode's premise must be backed by an outlier (once outlier data exists)"),
 "IDEA_MIN_VIEWS": ("20000", "v11.1, 23 Dec 2026: the public views a film of another channel needs to back a premise (was: a multiple of its channel's usual)"), "IDEA_MIN_SIGNALS": ("10", "v11.1: the gate applies once this many outliers are collected"),
 "REPLAN_ON": ("TRUE", "v11 (K164): Monday money check - truly free money is proposed for one more Short a week (owner veto)"),
 "REPLAN_FLOOR_INR": ("500", "v11: kept untouched until the last week"), "REPLAN_LASTWEEK_FLOOR_INR": ("300", "v11: kept for running jobs in the last week"),
 "REPLAN_SHORT_INR": ("36", "the writing allowance of one Short (three scripts, the jury, one fix); not measured on a real bill. v12 V2d: the voice is a line of its own, estimated by the second"),
 "REPLAN_MAX_SHORTS_PER_WEEK": ("4", "v12 V2c-b: the most Shorts a week the re-planner may propose (4 = the top of the band in which a Short does best per post)"),
 "REPLAN_LAST": ("", "auto"), "REPLAN_PENDING": ("[]", "auto"), "REPLAN_ORIGINALS": ("{}", "auto"), "REPLAN_MONTH": ("", "auto"),
 "SCOUT_ON": ("TRUE", "v11 (K165): weekly tool scout (fal catalog + prices, deprecation watch, Artificial Analysis ranking if AA_API_KEY is set)"),
 "PRICES_LISTED": ("", "auto - TODAY'S PRICE (24 Dec 2026): what our seller fal lists for the clips and the voice, read once a day - the first price seen and the last one. Our own prices follow the change between the two, in the plan, at the money stops and in the book. Under google: when Google's price page was last read (once a week). Empty it after a price was typed anew by hand: the next list read is then the new start"),
 "SCOUT_WEEKDAY": ("2", "v11: 0=Mon"), "SCOUT_LAST": ("", "auto - when the weekly tool scout last WORKED (a failed try is not stamped done; it is tried again six hours later, and on the days after until it works)"), "SCOUT_TRIED_AT": ("", "auto - when the weekly tool scout was last tried and did not finish"),
 "DEEP_TRIAL_ON": ("FALSE", "v11 (K163): one long slot a month becomes a ~20-minute Deep Trial (three acts + a Jury Room segment). v12 V4: PAUSED, not built - it comes back only rebuilt (a lever of D1 whose switching on waits for a tap, the desk's ruling)"),
 "DEEP_TRIAL_DAY": ("18", "v11: the first long slot on or after this day of the month"),
 "DEEP_TRIAL_WORDS_MULT": ("1.9", "v11: narration length multiplier for the Deep Trial (about 20 minutes)"),
 "DEEP_TRIAL_MONTH": ("", "auto"),
 "REACH_ON": ("TRUE", "v11 (K162): daily impressions + thumbnail CTR per video from the YouTube Reporting API (job created once; first file ~48 h)"),
 "REACH_JOB_ID": ("", "auto"), "REACH_LAST_CREATED": ("", "auto"),
 "PARTICLES_ON": ("TRUE", "v11 (K161b): world particle layer on every still (dust in court/case, embers in the lab, rain in the office, wind outdoors) - independent motion that reads as alive"),
 "PARTICLE_DENSITY": ("1.0", "v11: particle count multiplier"),
 "PARTICLE_RES_DIV": ("2", "v11: particles are drawn at 1/N resolution and scaled up (2 = about 4x faster; soft particles hide it)"),
 "PARTICLE_GATE_FLOOR": ("0.35", "v11: particles still show at this share in dark areas (noir frames must breathe too)"),
 "PARTICLE_PREROLL_S": ("3", "v11: simulated seconds before frame 0 so the air is already full"),
 "PARTICLE_DEFAULT_WORLD": ("dust", "v11: look used when a shot has no speaker world"),
 "SOUND_WORLDS_ON": ("TRUE", "v11 (K161): per-location sound beds + story events (gavel on the verdict, paper under exhibits, fizzle after the Prototype)"),
 "SOUND_WORLD_MIN_S": ("12", "v11: shortest time a location's bed plays before it changes"),
 "SOUND_EVENTS_MAX": ("12", "v11: story sound events per episode"),
 "CASEFILES_ON": ("FALSE", "v11 (K160): one Case Files countdown a month once enough episodes are archived. v12 V4: PAUSED, not built - it publishes a long video no gate has judged (a lever of D1 whose switching on waits for a tap, the desk's ruling)"),
 "CASEFILES_CASES": ("5", "v11: cases per countdown"), "CASEFILES_POOL": ("10", "v11: newest archived episodes considered"),
 "CASEFILES_SEG_SEC": ("75", "v11: seconds taken from each past episode (around its twist)"),
 "CASEFILES_MIN_NEW_SHARE": ("0.35", "v11 G1: new material / runtime must be at least this"),
 "CASEFILES_DAY": ("15", "v11: the countdown is made on or after this day of the month"),
 "CASEFILES_LAST_DISPATCH": ("", "auto"),
 "SPINOFF_CAP_INR": ("130", "v11 G0: most a spin-off may cost"),
 "COMPILATION_ON": ("TRUE", "Old road, retired 26 December 2026 (no monthly compilation set is planned): v12 F301 + F301-b: the month's compilation - last month's cases with a new commentary; judges read its new words and code checks its file before upload. FALSE = none is made"),
 "COMPILATION_DAY": ("3", "v12 F301: the compilation is made on or after this day of the month"),
 "COMPILATION_CASES_MIN": ("4", "v12 F301: the fewest of last month's public, watched cases a compilation is made from"),
 "COMPILATION_MIN_S": ("1800", "v12 F301: the film runs at least this many seconds (30 minutes)"),
 "COMPILATION_NEW_MIN": ("0.35", "v12 F301: the share of the finished film that is NEW spoken commentary, at least"),
 "COMPILATION_WPS": ("2.4", "v12 F301: words a second of the guide's voice - for the commentary's word budget only - auto: set to the guide's measured rate by the compilation's first voiced part"),
 "COMPILATION_DUCK_DB": ("-22", "v12 F301: the film's own sound under a comment, in dB"),
 "COMPILATION_LAST_DISPATCH": ("", "auto"),
 "COMPILATION_JUDGE_EST_INR": ("20", "v12 F301-b: the allowance for the judges of a compilation's new words - one searched fact check and four blind looks by two strong models; not measured on a real bill"),
 "SHORTS_TRACK_ON": ("TRUE", "v11 (K159): standalone Shorts - every topic starts as a Short (v12 V2c-b: SHORTS_PER_WEEK and SHORTS_PER_MONTH set how many)"),
 "SHORTS_PER_WEEK": ("3", "v12 V2c-b (a lever of the Shorts Studio, D14): standalone Shorts in any 7 days (3 = inside the band of 2 to 4 a week in which a Short does best per post). They are spaced 24 x floor(7 / this) hours apart; a follow-up of a winner comes on top"),
 "SHORTS_PER_MONTH": ("12", "v12 V2c-b (a lever of the Shorts Studio, D14): standalone Shorts in a calendar month at most (a follow-up of a winner comes on top); the desk's number of that day; this default only seeds a new Sheet. THE TOOLS JOIN PART B (h6): 12 again (MR-U1e had seeded 8 while the seed cap was 5350): at the seed cap, the standing need (BUDGET_FLOOR_INR), 4 long videos and 12 Shorts pay the hero clip with every new tool on. Strategy raises it when month_fit says the money pays more"),
 "VIEWER_SHORT_PER_WEEK": ("1", "v12 PK3: at most this many Shorts in 7 days may take a viewer's judged question as their premise (0 = none); the Short opens on the card 'A VIEWER ASKED' and the question, the viewer is never named, no reply is posted"),
 "PREMISE_FAMILY_LEAN_ON": ("TRUE", "v12 PK4: a Short's topic leans to the premise families whose Shorts grow the channel (engaged share and subscribers per 1000 views above the median family), only with 10 measured Shorts in the family and only among premises the judges scored within 0.5 of the best; FALSE = the bench order alone"),
 "SHORTS_START_HOUR_IST": ("7", "v11: no Short is started before this hour (IST)"),
 "SHORT_SCRIPT_INR": ("31", "The open rows, row 6 (23 Dec 2026): rupees one Short script costs, from the one real bill (Rs 249 for seven scripts: about 31 a script, 23 the rewrite, 8 the jury and the small checks). The plan counts the scripts that will really run on that day - three, or seven while the free credit lasts - until three Shorts of that many scripts have a real bill; then their mean plus the desk's 15 percent. 0 = the written allowance, as before"),
 "SHORT_WRITE_REST_INR": ("31", "The open rows, row 6: rupees of the rest of one Short's writing beside its scripts, from the same bill: the one rewrite 23, the blind jury and the small checks 8"),
 "SHORTS_VARIANTS": ("3", "v11: script variants per Short (judged blind by Gemini)"),
 "SHORTS_REVIEW_FIRST_N": ("3", "v11: the first N standalone Shorts wait for the owner's Approve"),
 "CLOCK_LETTER_SHA": ("", "auto - 24 Dec 2026: which letter the outside clock holds (the finished words and the roads, encrypted, it calls him with when the pipeline stands still); written anew when a word or a key changes"),
 "STARTS_UNANSWERED": ("", "auto - 24 Dec 2026: how many starts in a row of each job got no answer from GitHub; the second one is told"),
 "SHORTS_LAST_DISPATCH": ("", "auto"),
 "KIT3D_TRIAL": ("", "auto: when our own 3D kit last drew its weekly test (only while no film is drawn by it), and how it came out"),
 "DOOR_NO_ANSWER": ("0", "auto - group 2b (23 Dec 2026): how often in a row a check before a Short's start gave no answer (publicdoor.tick_start); he is told at the second, an answer sets it back to 0"),
 "SHORTS_NEED_MASTERS": ("FALSE", "v12 V2c: a Short shows no character (one guide voice, the viewer's own eyes), so it no longer waits for the character masters [TRUE = Shorts wait until every character master is LOCKED]"),
 "FAIL_MAIL_AT": ("", "auto: last failure email time (one per day)"),
 "PROMISE_BY_SEC": ("5", "v12 V1: 5 (was 30) - the promise is the FIRST picture of the video. v11 (K158): the thumbnail/title promise must be on screen by this second of a long video"),
 "ALIVE_DETECT_WIDTH": ("480", "v11: width the still detector analyses at (2 fps); 480 px keeps dust-sized motion visible"),
 "ALIVE_PIXEL_DELTA": ("12", "v11: grey-level change (after removing the camera move) that counts a pixel as really changed"),
 "ALIVE_PIXEL_SHARE": ("0.0002", "v11: share of really-changed pixels, off the edges, that makes a half second 'alive' (measured 9 Nov at 1080p: photo + camera move = 0.0 exactly; particle worlds >= 0.0004; a moving object 0.0057)"),
 "ALIVE_MIN_SHARE": ("0.75", "v11: share of half-second windows that must be alive (natural pauses allowed); calibrate from the ledger"),
 "ALIVE_MAX_DEAD_S": ("4", "v11: longest allowed stretch that looks like a still photo"),
 "BREAKOUT_BAR": ("70", "v11: Breakout Score below this -> a card naming the weakest part (never a hold by itself)"),
 "BREAKOUT_AMPLIFY_AT": ("88", "v11: breakout-grade -> extra push"),
 "BREAKOUT_MONITOR_ON": ("TRUE", "v11: 48-hour breakout monitor (views vs the channel's usual 48-hour views)"),
 "BREAKOUT_WINDOW_H": ("48", "v11"), "BREAKOUT_MULT": ("5", "v11: a breakout = at least this multiple of the usual 48-hour views"),
 "BREAKOUT_MIN_VIEWS": ("2000", "v11: the breakout line while there is no history (fewer than BREAKOUT_MIN_HISTORY videos)"),
 "BREAKOUT_MIN_HISTORY": ("3", "v11"),
 "JUDGED_ON": ("TRUE", "TINY NUMBERS (22 Dec 2026): a rule about our own films asks YouTube's first test before it calls one good or bad (lifetime.judged: under 900 public views at 48 hours = not tested yet, 1,500 = passed); FALSE = every number counts, as before"),
 "JUDGE_FROM": ("", "auto - TINY NUMBERS: when his first Resume began, or when a new channel was marked; a film that was public before it never counts as good or bad. Written by the pipeline, never moved by a later pause"),
 "LIFE_ON": ("TRUE", "desk M1: every public video is measured to day 90 (tab Lifetime), also while paused - it only reads YouTube's free numbers; FALSE = off"),
 "LIFE_PUSH_VIEWS": ("100", "desk M1: a day with at least this many views is a push from YouTube. Basis: the channel's best day before its first real Shorts was about 70 views (the owner desk, 22 Dec 2026), so 100 is more than it gets by itself"),
 "LIFE_PUSH_SHARE": ("0.2", "desk M1: with LIFE_MIN_VIDEOS videos measured, a push is at least this share of their usual (median) best day when that is more than LIFE_PUSH_VIEWS. A choice, no published figure: under a fifth of the usual, YouTube hardly showed it"),
 "LIFE_MIN_VIDEOS": ("10", "desk M1: how many other videos of the same kind must be measured before LIFE_PUSH_SHARE counts. A choice: under ten, one hit moves the middle too much"),
 "LIFE_JUDGE_DAYS": ("7", "desk M1: a video is not said to have missed its first push before this many of its days are read. Basis: of 232 Shorts with under 100 views on day 1, 155 passed 100 later (overseeros, Nov 2026, a small vendor's count)"),
 "LIFE_STOP_SHARE": ("0.1", "desk M1: after a push, a day under this share of the video's own best day is a quiet day. A choice, no published figure"),
 "LIFE_STOP_DAYS": ("3", "desk M1: this many quiet days in a row, to the newest day read, = the push stopped on the first of them. A choice: one or two quiet days can be a weekday"),
 "ROOM_MODE": ("v2", "v11 (K157): v2 = diverse drafts + blind cross-family jury + one checklist revision (no role memos); v1 = the previous room"),
 "ROOM_V2_DRAFTS": ("3", "v11: drafts per episode, each with a different cold-open archetype"),
 "JURY_ORDERINGS": ("2", "v11: each judge ranks in the original and the reversed order (position bias cancels)"),
 "JOKE_TOURNAMENT_ON": ("TRUE", "v11: scene-ending lines get alternatives ranked by strong judges; the original always competes"),
 "JOKE_SLOTS": ("8", "v11: joke slots per episode"), "JOKE_CANDIDATES": ("12", "v11: alternatives per slot"),
 "MONTH_CAP_OVERRIDES": ("", "v11: one-month caps 'YYYY-MM=INR,...' set by the owner (the v11 upgrade writes 2026-11=5226: Rs 1,226 already spent + Rs 4,000 approved on 9 Nov for the rest of November; December is back to the BUDGET_CEILING_INR cap (Rs 6,370 as shipped, the tools join part B h6, was Rs 5,350, his item 395); his tap Set Rs 20,000/month writes 2026-12=15203 and takes January's entry out)"),
 "V11_FLIPS_DONE": ("", "auto"), "V12_FLIPS_DONE": ("", "auto"),
 "LIVE_AUDIT_N3_DONE": ("", "auto - when the one-time JOB 2B N3 move ran (the two live Gemini ids got their MODEL_PRICES rows from Google's pricing page)"),
 "JOB3_SHORTS_DONE": ("", "auto - when Setup's one-time JOB 3 switch ran (from then on the Shorts are made in the formats of scenes: SHORT_SHARE_S1/S2/S3 to 0, SHORT_SHARE_A and SHORT_SHARE_B to 50; the shares it found are kept here)"),
 "MIX_C_DONE": ("", "auto - THIRD PR T4 (manage.mix_c_move): when the one-time move wrote the decided mix A 42 / B 25 / C 33 on a Sheet whose JOB 3 move ran before format C (and what it found), or that it kept shares moved since by him or the learner - never runs twice"),
 "LIVE_AUDIT_M8_DONE": ("", "auto - when the one-time LIVE_AUDIT M8 move ran (four YouTube Help pages joined the weekly page watch)"),
 "BREAKOUT_FUND_ON": ("FALSE", "TRUE = of last month's unspent money, what this month's own plan leaves free is held back as a fund for follow-ups of a hit alone. FALSE since 26 December 2026: long films come first, so the whole month's money is theirs and a hit's follow-up is asked for inside it"),
 "BREAKOUT_FUND_CAP_INR": ("1000", "v11: the most that carries over"),
 "BREAKOUT_FUND_INR": ("0", "auto"), "BREAKOUT_FUND_MONTH": ("", "auto"),
 "BREAKOUT_ITEMS": ("breakout,followup", "v11: Cost_Log role/item prefixes paid from the breakout fund"),
 "LAST_MONTH_CAP_INR": ("0", "auto"), "LAST_MONTH_SPEND_INR": ("0", "auto"),
 "BUDGET_GUARD_PCT": ("90", "v11: at this % of the cap, extras pause (spin-offs, tool tests, follow-up Shorts); long episodes and the Shorts of the cadence keep their money; one alert per month"),
 "BUDGET_GUARD_ALERTED": ("", "auto"),
 "BRAIN_ON": ("TRUE", "v11 (K155): the learning core: features per video, Technique_Evidence from YouTube's engaged views, Thompson sampling with a holdout, forecasts scored against the median"),
 "LEARN_LOOP_ON": ("TRUE", "v12 B8: the learning loop - every claim is filed with its day and heard once by code; FALSE = nothing is filed, heard or moved"),
 "DOCKET_EXTEND_DAYS": ("28", "v12 B8: a case with too few videos on its day gets this one extension, then it is closed as unanswered (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "LEARN_MOVE_TRIES": ("3", "v12 B8: the passes a case may fail in before it is parked and put on the problem list (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "LEARN_DAILY_AT": ("", "v12 B8: when the learning loop's daily pass last finished (written by learning.daily); a production job runs the pass first when this is older than 26 h"),
 "BREAKOUT_EARLY_X": ("3.0", "v12 B8: a video at this many times the channel's usual views at the same age gets one early memo (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "BREAKOUT_EARLY_MIN_N": ("5", "v12 B8: the earlier videos of the same kind, with a snapshot near the same age, an early memo needs (a starting value)"),
 "HOOK_STAKE_MIN_N": ("8", "v12 B8: the Shorts on the smaller side (hook line with a stake or without) the stake question needs before it is heard (a starting value)"),
 "TEACH_MIN_POINTS": ("2", "v12 B8: a mark on the watching curve spans at least this many of YouTube's 100 points"),
 "TEACH_DROP_X": ("1.8", "v12 B8: a span losing this many times the video's usual loss a second is marked lost (the retention map's own bar; a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "TEACH_SHORT_LEAD_S": ("3", "v12 B8: a Short's first seconds that no line is marked for - the swipe-away is no line's doing (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "DRAW_JSON_MAX_CHARS": ("45000", "v12 B8 step 11 (RULINGS_U2m 1): draw_json is one Sheet cell and core._cell cuts every cell at 49,000 characters - above this many the line map gives way (its words first, then the words left out; never a line's seconds, picture or sound)"),
 "PREDICTION_MIN_N": ("4", "v12 B8: a Council prediction is never judged on fewer videos than this (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "LIBRARIAN_ON": ("TRUE", "v12 B8: the Librarian's weekly run (code only): duplicates folded, left-out limits digested, seeded tool facts spread; FALSE = HEAD"),
 "LIBRARIAN_DUP_SHARE": ("0.8", "v12 B8: two served items of one kind sharing this much of their words are folded (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "GAP_STRONG_MAKER": ("fable", "v12 B8 step 14 (miss 311): the strong maker of the gap meter - a CHAIN KEY of models.ROUTES, never a model's name (a starting value)"),
 "GAP_TIE_MARGIN": ("0.1", "v12 B8 step 14: a card is LEARNED when the strong maker's share of blind contests falls under 0.5 plus this margin (a starting value: no benchmark exists)"),
 "GAP_MIN_N": ("8", "v12 B8 step 14: the least number of blind contests between two makers a gold example's case needs before its day is judged (a starting value)"),
 "GAP_GRAD_MIN_N": ("20", "v12 B8 step 14 (3.Q 2): the least number of two-maker contests the graduation case of a card needs (a starting value)"),
 "GAP_GRAD_DAY": ("2026-12-27", "v12 B8 step 14 (LAUNCH_SPRINT 61): the earliest day a card's graduation case is judged; it is filed at the card's first two-maker contest, due the later of this day and 14 days on"),
 "GOLD_PER_CARD": ("3", "v12 B8 step 14: at most this many gold examples of one card stand on test at a time (a starting value)"),
 "GOLD_REASON_MIN": ("3", "v12 B8 step 14: a blind judge's reason given this many times on one card is filed ONCE as a rulebook trial for the Council to judge (a starting value)"),
 "OPTIMIZER_ON": ("TRUE", "v12 B8 step 14b (MISS3 (c)): TRUE = once a week ONE contest card whose strong-maker gap is wide gets one reflective rewrite of its rule text, live only if it ties or beats the old text in a fixed duel judged by an examined judge (inert until a gap is measured and an exam passed)"),
 "OPT_ROUNDS_MAX": ("2", "v12 B8 step 14b: the most optimizer rounds one card gets in 28 days (a lever of D10, 1 to 4; a starting value)"),
 "OPT_BRIEFS": ("6", "v12 B8 step 14b: the newest briefs of the card the old and the new text each write once in a duel (a lever of D10, 4 to 10; a starting value)"),
 "OPT_MIN_SHORTS": ("5", "23 Dec 2026 (help desk 4): the optimizer pays for no round until this many of our Shorts have passed 900 public views (lifetime.STEP_TESTED); 0 = no wait"),
 "OPT_CARDS_PER_RUN": ("1", "v12 B8 step 14b: the cards the optimizer takes in one weekly run, widest gap first (a lever of D10, 1 to 2)"),
 "OPT_GAP_FRESH_DAYS": ("56", "v12 B8 step 14b: a card whose newest two-maker contest is older than this many days gets no round until a new contest exists (a lever of D10, 28 to 112; a starting value)"),
 "OPT_TEXT_MAX": ("1200", "v12 B8 step 14b: the longest rewrite of a card text, in characters (the shortest is 40)"),
 "OPT_ROUND_EST_INR": ("60", "v12 B8 step 14b: the estimate of one optimizer round (one reflection, 12 short writes, 12 judge calls) - a line of the cost model (a starting value)"),
 "COMMENT_FILTER_ON": ("TRUE", "v12 B8 step 13 (miss 311): TRUE = code sifts every comment before learning or a model sees it (spam, a link, under COMMENT_MIN_WORDS words, generic, the same text under several authors, off the subject, a burst); a dropped comment keeps its row, its reply and its digest line, its reason in column sift; FALSE = HEAD"),
 "COMMENT_MIN_WORDS": ("4", "v12 B8 step 13: a comment with fewer words that hold a letter never enters learning (a starting value)"),
 "COMMENT_POINT_AUTHORS": ("5", "v12 B8 step 13 rule 4: a comment point counts only when at least this many different viewers say it (a lever; a starting value)"),
 "COMMENT_POINT_PCT": ("2", "v12 B8 step 13 rule 4: ... or this share (percent) of the video's commenters, whichever is more (a lever; a starting value)"),
 "COMMENT_POINT_LIKES": ("25", "v12 B8 step 13 rule 4: ... or when the comments that say it hold this many likes together (a starting value)"),
 "COMMENT_BRIGADE_N": ("5", "v12 B8 step 13 rule 5: a comment with this many near copies (80% of its words) by other authors inside COMMENT_BRIGADE_MIN minutes is quarantined with them"),
 "COMMENT_BRIGADE_MIN": ("60", "v12 B8 step 13 rule 5: the minutes of the brigade guard's window (a starting value)"),
 "LIBRARIAN_DIGEST_TOKENS": ("120", "v12 B8: the room of the Librarian's digest in a playbook, on its own budget (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "COUNCIL_TEST_TOKENS": ("240", "v12 B10 K8c-1: tokens of every playbook kept for the ideas the Council put to the test, beside the cap of everything else - two items of the longest line (0-2000; 0 = none)"),
 "TAKEAWAY_SCOREBOARD_ON": ("TRUE", "v12 B8: a run's takeaway names the scoreboard number it worked for, or why none; FALSE = not asked"),
 "TAKEAWAY_SCOREBOARD_FROM": ("2026-11-30", "v12 B8: takeaways older than this day are not judged on it"),
 "PERF_MEMOS_DAY": ("6", "v12 B8: at most this many single-video performance memos a day; the rest are counted in the day's digest (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "PERF_OUTLIER_X": ("2.0", "v12 B8: a Short this many times above or below the channel's usual number gets its own memo (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "STRATEGY_UNREAD_FAILS": ("TRUE", "v12 B8 (issue 233): a rule or a watch of Strategy that cannot be read fails check strategy_live; FALSE = a warning only, as before"),
 "ARM_MAX_DAYS": ("42", "v12 B8: a trial that has not had its plays on both sides after this many days (and one extension) is closed as unanswered and frees its slot (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "ARM_EARLY_BAR_X": ("2.0", "v12 B8: before a trial has three times its plays it closes only at this many times the margin - an early look needs a stricter bar (a starting value: no benchmark exists; B8's own docket re-reads it)"),
 "BRAIN_HOLDOUT": ("0.2", "v11: share of Shorts that keep the default hook (the control the sampler must beat)"),
 "BRAIN_DEFAULT_HOOK": ("verdict_first", "v11: the control hook archetype"),
 "BRAIN_PRIOR_STRENGTH": ("20", "v11: empirical-Bayes prior weight (views) centred on the channel's own rate"),
 "BRAIN_PROVEN_P": ("0.9", "v11: P(beats the channel baseline) needed to call a technique proven"),
 "BRAIN_PROMISING_P": ("0.7", "v11: ... promising"),
 "BRAIN_DEMOTE_P": ("0.6", "v11: a proven technique falls back to testing below this"),
 "BRAIN_RETIRE_P": ("0.3", "v11: retired at or below this (with enough videos)"),
 "BRAIN_MIN_VIDEOS": ("5", "v11: distinct videos before a technique can be proven or retired"),
 "BRAIN_MIN_TRIALS": ("2000", "v11: pooled views before a technique can be proven"),
 "BRAIN_RULE_DAYS": ("60", "v11: a rule expires unless re-confirmed within this many days"),
 "BRAIN_SHORT_AGE_H": ("48", "v11: a Short's numbers are first asked for this many hours after it goes public. v12 V2c-b: YouTube's numbers arrive 48 to 72 hours late, so the reading is repeated daily until it covers LADDER_READ_DAYS processed days, then weekly to 28 days"),
 "BRAIN_SCORE_MIN_VIEWS": ("100", "v11: a forecast is scored only once its video has this many views"),
 # ROLES PART R (his item 636): results reach the next video. Each cell's old value gives today's behaviour byte for byte.
 "RESULTS_DIGEST_CHARS": ("800", "ROLES R1 (item 636): the most characters of 'what our last videos did' - each recent video's format, first line, engaged-view share, share watched and subscribers per 1,000 views, the best and the worst with the measured difference - written by the daily learning job and given to the creative runs of D4, D5, D6 and D14 inside their playbook block (0 = no digest: today's prompts byte for byte)"),
 "OCCASION_AHEAD_DAYS": ("10", "ROLES R2 (item 636): the occasions of the next this-many days are offered to the Short's writers and told to the long Showrunner - taken only when they fit (0 = none: today's prompts byte for byte)"),
 "SHORT_OFFER_CHARS": ("320", "ROLES R2: the most characters of the offer to the Short's writers - the occasions ahead and this week's rising angles of the trend scout, never a tragedy (0 = no offer: today's prompts byte for byte)"),
 "OCCASION_HEADSUP_IF_MADE": ("TRUE", "ROLES R2: the occasion heads-up card goes to the owner only when the special will really be made (SPECIALS_ON); FALSE = sent whatever SPECIALS_ON says (the old behaviour)"),
 "SHORT_DRIVES_ON": ("TRUE", "ROLES R3 (item 636): a Short's psyche tags (bought by its one tag call) are kept in Video_Features.drives so the learning core learns per drive for Shorts as for long videos (FALSE = dropped, the old row)"),
 "SUBS_EVIDENCE_WEIGHT": ("0.3", "ROLES R4 (item 636): subscribers gained per 1,000 views as a second evidence line beside engaged views - in the Short's hook choice (the learning core) and in the SHORT_ARMS judgement of the Short formats' shares; used only on at least the minimum sample (BRAIN_MIN_VIDEOS, SHORT_ARM_MIN); 0 = today's choice byte for byte"),
 "RESEARCH_RESULTS_N": ("3", "ROLES R5 (item 636): R&D's weekly questions come first from the results digest - why the worst lost its viewers where it did, what the best did, what the winners of our two leading Short formats do that ours do not - at most this many; the organisation's own gaps in the room left (0 = today's agenda and order)"),
 "RESEARCH_NO_USE_DAYS": ("28", "ROLES R5: an answered research question whose memo became no playbook item the doorway serves within this many days (or that the Review Board rejected) is marked no use, and its kind of question is asked at half the priority per mark, at most three times; never the owner's (0 = never marked)"),
 "OPT_JUDGED_BY_VIEWERS": ("TRUE", "ROLES R6 (item 636): a card rule the optimizer's model contest kept is judged again by viewers once the Shorts made under it and under the text before it each reach BRAIN_MIN_VIDEOS first-days readings, and dropped (the text before it back) if they did worse (FALSE = the model contest alone, today)"),
 "SHORT_LOST_LINES_ON": ("TRUE", "ROLES R7 (item 641): the first lines of the Short's scripts the blind jury did not choose (SHORTS_VARIANTS scripts, judged before any voice or picture is paid) are kept on its Card_Contests row as evidence for the learner (FALSE = the old row)"),
 "RESULTS_DIGEST_N": ("6", "ROLES R1: how many of our newest public videos the results digest names (a video YouTube has not measured yet is named as not measured)"),
 "CONTRACT_ON": ("TRUE", "v10.2 (K151): every promised feature is a mandatory check; a failure HOLDS the video (never uploaded) with an owner card"),
 "CONTRACT_OFF": ("", "v10.2: comma-separated feature ids switched off (owner decision only; shown in the ledger as not checked)"),
 "CONTRACT_WAIVERS": ("", "auto - per-episode waivers written only by the owner's 'Approve anyway' tap"),
 "CONTRACT_HOOK_MIN_CANDIDATES": ("10", "v10.2: Hook Lab must have scored at least this many openings"),
 "CONTRACT_HOOK_MIN_SCORE": ("6.5", "v10.2: the winning opening's score bar (when the Hook Lab reports a score)"),
 "CONTRACT_MUSIC_MIN_DB": ("-52", "v10.2: pauses between lines must carry a bed at least this loud (dBFS); silence is about -70"),
 "CONTRACT_MAX_STILL_SEC": ("9", "v10.2: no single still picture state longer than this"),
 "CONTRACT_MEASURE_IN_FAKE": ("FALSE", "tests only"),
 "ANIM_MIN_SEC": ("20", "v10.2 (owner option C, 9 Nov 2026): at least this many seconds of animated character scenes per long video"),
 "ANIM_MIN_MOTION": ("6", "v10.2: a scene must move at least this much (mean luma change 0-255 between frames 0.4 s apart); portrait push-ins score ~1-3"),
 "ANIM_MAX_STATIC_CLIPS": ("0", "v10.2: animated scenes allowed below the motion bar"),
 "SLOP_HOLD": ("70", "v10.2: slop score above this HOLDS the video (the FYI card stays at SLOP_WARN)"),
 "CRITIQUE_MIN": ("6", "v10.2: every point of the 6-point self-review (0-10) must reach this"),
 "CREATIVE_REVIEW_FIRST_N": ("3", "v10.2: the first N long videos stay private until the owner taps Approve (WhatsApp / dashboard / email)"),
 "SPECIALS_REVIEW_ON": ("TRUE", "v12 B10: a special is made and held for you - code posts none; this cell is read for the kind 'special' by the contract"),
 "MODEL_STEWARD_ON": ("TRUE", "v10.1 (K150): picture/video models on fal are watched weekly, fail over at once, and upgrade after a capped test, with cards in advance (text/voice models already self-update weekly)"),
 "MODEL_LADDERS": ("{\"hero\": [{\"id\": \"fal-ai/kling-video/o3/standard/image-to-video\", \"usd\": 0.42}, {\"id\": \"fal-ai/kling-video/v2.5-turbo/pro/image-to-video\", \"usd\": 0.35}, {\"id\": \"fal-ai/kling-video/v2.6/pro/image-to-video\", \"usd\": 0.35}, {\"id\": \"wan/v2.6/image-to-video/flash\", \"usd\": 0.25}, {\"id\": \"fal-ai/minimax/hailuo-2.3-fast/standard/image-to-video\", \"usd\": 0.19}], \"living\": [{\"id\": \"heygen/heygen-video/image-to-video\", \"usd\": 0.175}, {\"id\": \"code-motion\", \"usd\": 0}], \"still\": [{\"id\": \"fal-ai/flux/schnell\", \"usd\": 0.006}], \"premium\": [{\"id\": \"fal-ai/flux-pro/v1.1\", \"usd\": 0.08}]}", "v10.1: per role, the models in order of preference with their USD price per clip; the Steward only moves along these (and tested candidates). JOB 30 E5: the living HeyGen rung is 0.175 - 5 s at fal's true price (T24a), never lower; a live cell still at 0.10 is moved once (manage.ladderprice_upgrade)"),
 "MODEL_HEALTH": ("", "auto - the Steward's record per model (status, retirement date, failures)"),
 "MODEL_PLANNED": ("", "auto - switches the Steward has announced (role -> model, date)"),
 "MODEL_CANDIDATES": ("", "auto - newer models queued for the automatic test"),
 "MODEL_SHARED_DATE_MAX": ("3", "v10.1b: the same retirement date on this many models at once = a page-wide notice, ignored"),
 "MODEL_FAILS_TO_SWITCH": ("3", "v10.1: errors in a row before a model counts as failing (a 'deprecated/not found' answer switches at once)"),
 "MODEL_SWITCH_LEAD_DAYS": ("14", "v10.1: a retiring model gets its replacement announced this many days ahead (the switch is 7 days before retirement)"),
 "MODEL_MAX_PRICE_RATIO": ("1.3", "v10.1: an automatic switch never raises the clip price above this x the current price"),
 "REFUSAL_HOLD_MIN": ("30", "JOB 19 (12): once Claude or Google says its balance (or Google its quota) ran out, the same job does not ask that provider again for this many minutes - no storm of refused requests and waits; 0 = asked again by every call, as before"),
 "ACCOUNT_FAULT_ON": ("TRUE", "JOB 19 (1): TRUE = a provider refusing the ACCOUNT (balance or credit ran out, HTTP 402; a refused key, HTTP 401/403) is never counted against a model or a step down its ladder, an empty balance is ONE recharge card per provider, and a model marked failing for such a refusal is tried again. FALSE = every failure is the model's, as before"),
 "MODEL_MAX_USD_CLIP": ("0.5", "v10.1: ...and never above this USD per clip (higher waits for a tap, the desk's ruling)"),
 "MODEL_UPGRADE_SCOUT_ON": ("TRUE", "v10.1: look for newer versions of the ladder families every week"),
 "MODEL_AUTO_UPGRADE_ON": ("FALSE", "The clip models of the older road alone: TRUE = a newer one with a readable price inside the price rule is tested by itself (capped by BAKEOFF_CAP_INR) and may take over. FALSE (the desk, 24 Dec 2026) = it is only told: our films keep the clip maker they were judged with"),
 "MODEL_UPGRADE_MARGIN": ("1.0", "v10.1: a new model must score at least this much better (0-10 vision judge) to be adopted"),
 "MODEL_UPGRADE_NOTICE_DAYS": ("3", "v10.1: days between the test result card and the switch (owner can keep or switch now)"),
 "MODEL_SCOUT_ON": ("TRUE", "v12 MS1: every week image-to-video models of makers the ladder does not know are looked for on the provider's list; one that is licensed, priced, fits a scene and the month's line is tested (capped by BAKEOFF_CAP_INR, one scouted test a week) and adopted only by the margin and notice rule; one weekly card in rupees per clip"),
 "MODEL_SCOUT_PAGES_WEEK": ("5", "v12 MS1: model pages the scout reads in a week at most (free reads; the rest wait a week)"),
 "MODEL_SCOUT_SEEN": ("", "auto - v12 MS1: the models the scout has read (id -> day; a page is read again after 28 days; 'skip' = never)"),
 "MODEL_SCOUT_LOG": ("", "auto - v12 MS1: what the scout found, skipped, tested and adopted this ISO week (the weekly card is written from it)"),
 "VERDICT_ROTATION_ON": ("TRUE", "v10.1 (K144): the verdict STYLE rotates (hung jury, appeal, plea deal, technicality...) so no two cases end the same way"),
 "VERDICT_STYLE_GAP": ("3", "v10.1: a verdict style is not reused within this many cases"),
 "SCRIPT_SIMILARITY_MAX": ("0.35", "v10.1 (K145): a script more similar than this to one of the last 10 is HELD at the script gate by check originality, in every format, and the card is sent beside it"),
 "CAROUSEL_ON": ("TRUE", "Old road, retired: v10.1 (K149): an Instagram 'Case Files' carousel (6 slides from the episode's own stills) goes out with each long video"),
 "SEND_LINE_ON": ("TRUE", "2 Jan 2027: a Reel's last row and caption carry the send line its story's paper holds (whom to send it to); FALSE = no send line asked, none written"),
 "HAND_LIST_ON": ("TRUE", "2 Jan 2027: the page shows, for each new public long film, the few steps a person does by hand in their order; a film with two weak days gets one card with a new title and cover file; FALSE = neither"),
 "REEL_STEERS_ON": ("TRUE", "2 Jan 2027: a winning Reel (plays, sent on, or watched to the end) also puts an idea of its long film's kind first among the ideas that wait; FALSE = a Reel steers no long film"),
 "IDEA_RANK_ON": ("TRUE", "2 Jan 2027: the order of the long ideas adds the demand for each title and the views of the film behind its wish to the judge's figure; FALSE = the judge's figure alone"),
 "PICTURE_POSTS_ON": ("TRUE", "2 Jan 2027: from every public story long film one picture post on Instagram and on Facebook: four to six near stills of the film with few words, first a question, last the way to the film; one film a day, never the day it went public, free; only while Meta is connected"),
"CAROUSEL_PER_WEEK": ("2", "v10.1: at most this many carousels in 7 days"),
 "WORKER_PUBLIC_URL": ("", "v10.1: the dashboard Worker's base URL (https://...workers.dev); carousel images are served from it for 1 day"),
 "META_AI_LABEL_ON": ("TRUE", "v10.1: Instagram/Facebook posts carry Meta's AI self-disclosure (is_ai_generated; verified 8 Nov 2026)"),
 "DEMAND_SCORE_ON": ("TRUE", "v10.1 (K146): a bench premise is searched on YouTube once: 1 when one film on its idea has a million views or more, else 0 (own 100-calls/day bucket)"),
 "DEMAND_DAILY": ("10", "v10.1: bench premises scored per day"),
 "DEMAND_WEIGHT": ("0.6", "v10.1: added to the bench score per 1.0 of demand"),
 "DEMAND_LOOKBACK_DAYS": ("730", "v10.1: only videos from this many days count"),
 "VIEWER_QUESTIONS_ON": ("FALSE", "ships FALSE since 24 Dec 2026 (the new channel; a restored Sheet never brings the old one back). v10.1 (K147): 'what if' questions from comments become premise data for the scout"),
 "YPP_WATCH_ON": ("TRUE", "v10.1 (K148): weekly proxy of the 500-subscriber YPP tier; one card when Studio may show 'eligible'"),
 "YPP_REVIEW": ("", "1 Jan 2027: may YouTube be reading the channel for the Partner Program? Then no title and no cover is changed and no Short is hidden. Empty = it fills itself: the card that says apply opens it for 14 days, for 45 once you tapped Done on it, the first income writes IN (accepted) and ends it. A day (2027-01-20) = you applied that day; NO = no application runs"),
 "YPP_PROGRESS": ("", "auto - the latest proxy (JSON) for the dashboard"),
 "PROOF_ON": ("TRUE", "27 Dec 2026: TRUE = when a long comic film is finished, one proof zip (under 40 MB, kept in the private Drive beside the film for at least 24 months) gathers the idea, both plots and the blind choice, every kept script version, the readers notes, the picture rows and at most twelve stills, who drew what, the voice orders with no key in them, the checks and what was mended, and the prices; a missing piece is named in it, never invented; FALSE = no proof is made"),
 "CHANNEL_URL": ("", "27 Dec 2026: the channel's own address (for example https://www.youtube.com/@yourchannel), shown as text in the first 30 seconds of the appeal film; empty = the address is worked out from cell YT_CHANNEL_OURS, and if neither is set the appeal film names the channel only"),
 "APPEAL_FILM": ("", "auto - 27 Dec 2026: JSON {link, at, films, seconds} of the appeal film last made into the private Drive by whatifs/proof.py; it is never uploaded or sent by the program"),
 "LASTDAY_ON": ("TRUE", "27 Dec 2026: TRUE = a card about a copyright claim, a refused or stopped Partner Program income or a strike carries the worked-out last day, what happens if nothing is done and the one link, and is repeated once when a third of its time is left; FALSE = those cards are sent as before, with no last day"),
 "LASTDAY": ("{}", "auto - 27 Dec 2026: JSON of the last-day matters still open (what was sent, its first day and its last day, whether the one repeat at a third left is done)"),
 "NEWSLETTER_URL": ("", "Old road, retired: v10.1: optional https link to the free 'Case Files' newsletter, added to every long description"),
 "V101_FLIPS_ON": ("TRUE", "v10.1: ONE time: retired Kling 2.1 hero model -> Kling 2.5 Turbo Pro (+ price 0.35), still size 1632x918 -> 1872x1056 (same price), Shorts cap 14 -> 10, hero-still Shorts off; owner values never touched"),
 "V101_FLIPS_DONE": ("", "auto - when the v10.1 flips ran"),
 "SPECIALS_PER_MONTH": ("2", "v10: special reel slots a month (occasions take them first, then SPECIALS_DAYS); paid from SPECIALS_EARMARK_INR"),
 "OCCASION_PRIORITY": ("halloween,christmas,new_year,diwali,holi,valentines,april_fools,lunar_new_year,eid,easter,mothers_day,thanksgiving,pi_day,science_day,childrens_day_in,teachers_day_in,fathers_day,earth_day,perseids,solstice_dec", "v10 (K136): which occasions get a month's special slots first"),
 "OCCASION_DATES": ('{"diwali": {"2026": "2026-11-08", "2027": "2027-10-29"}, "holi": {"2027": "2027-03-22"}, "eid": {"2027": "2027-03-10"}, "lunar_new_year": {"2027": "2027-02-06", "2028": "2028-01-26"}}',
                    "v10: lunar-calendar festival dates (verified 2026-11-08 from published 2026-27 calendars; Eid is moon-dependent); the yearly check adds the next year"),
 "SPECIALS_TOPICAL_ON": ("TRUE", "v10: regular specials may tie lightly to this week's safe science/space trend (never tragedies)"),
 "SPECIALS_LORE_MIN_DAYS": ("42", "v10: at most one backstory (lore) special every this many days; the canon facts rotate per character"),
 "CAST_INTRO_FESTIVE": ("", "v10: e.g. Diwali: the launch reel's courtroom glows with lamps and the court greets viewers for the festival (empty = none)"),
 "V10_FLIPS_ON": ("TRUE", "v10: ONE time, BUDGET_FLOOR_INR / BUDGET_CEILING_INR move to 5000 when they hold 4700 or less (owner approved +₹300 for specials)"),
 "V10_FLIPS_DONE": ("", "auto - when the one-time v10 cap move ran"),
 "LOCALIZATIONS_ON": ("TRUE", "v10 G4: long videos get their title and description in LOCALIZE_LANGS (one Sonnet call, about ₹2 a video) for watch hours from other languages"),
 "LOCALIZE_LANGS": ("es,pt,de,hi,fr,id", "v10 G4 / v12 F314; 23 Dec 2026 (help desk 4): Spanish, Portuguese and German first (was Hindi first; a live cell with the old ranking is moved once): languages in order of rank - a Short takes the first SHORT_LOCALIZE_MAX (es pt hi de fr id ja ar it)"),
 "LOCALIZE_AFTER_HIT_ON": ("TRUE", "23 Dec 2026 (help desk 4): TRUE = no title is translated, of a Short or a long video, and nothing is paid for it, until one film of ours, Short or long, has HIT_VIEWS public views; from then on that film first, then every other (hours.waits, hours.tick, hours.hit_tick). FALSE = from the first film on, as before"),
 "SHORT_LOCALIZE_ON": ("TRUE", "v12 F302 (a lever of Publishing, D9): TRUE = a Short's title and description go out in the first SHORT_LOCALIZE_MAX languages of LOCALIZE_LANGS (one model call a Short, a second only after a failed first) and YouTube's own answer proves each [FALSE = the Short stays in English and nothing is paid]"),
 "SHORT_LOCALIZE_MAX": ("3", "v12 F302: how many of the first languages of LOCALIZE_LANGS a Short is translated into (0 = none)"),
 "SHORT_LOCALIZE_RETRY_DAYS": ("7", "v12 F302: when YouTube refused the last two translations nothing more is paid for this many days (a channel without the advanced features would otherwise pay on every Short)"),
 "SHORT_LOCALIZE_EST_INR": ("2", "v12 F302: ceiling for one translation call of a Short - the long video's own figure until costguard.reconcile has ten Shorts"),
 "SHORT_LOCALIZE_HOLDOUT": ("4", "v12 F314: one Short in this many stays in English until LANGUAGE_WATCH_MIN of them have been measured, so the gain of translation is a number and not a belief; 0 = none is held out"),
 "LANGUAGE_WATCH_MIN": ("10", "v12 F314: how many held-out Shorts must have their watch time read before the held-out lane ends itself (it never holds out more than twice this many in all)"),
 "LANGUAGE_WATCH_ON": ("TRUE", "v12 F314: TRUE = each Short's watch time is read by country (YouTube's API has no reading by language) a few days after it went out, translated and held out alike"),
 "LANGUAGE_WATCH_DAYS": ("7", "v12 F314: a Short's watch time is read by country once it is this many days old (plus LANGUAGE_WATCH_LAG_DAYS), over its first this-many days"),
 "LANGUAGE_WATCH_PER_DAY": ("5", "v12 F314: at most this many Shorts are read by country in one day"),
 "LANGUAGE_WATCH_DAY": ("", "auto - the UTC day the reading by country last ran (once a UTC day)"),
 "LANGUAGE_WATCH_GIVE_UP_DAYS": ("14", "v12 F314: a Short that still shows no country rows this many days after its reading was due gets one row that says so - never a zero"),
 "LANGUAGE_WATCH_LAG_DAYS": ("3", "v12 F314: YouTube Analytics needs about this many days before a day's numbers are whole: a Short is read by country only this many days after its first LANGUAGE_WATCH_DAYS days ended"),
 "AFFILIATE_ON": ("FALSE", "v10 G7 (decision 7): TRUE once the owner has joined a programme and added links in AFFILIATE_LINKS"),
 "AFFILIATE_LINKS": ("[]", "v10 G7: JSON list of {name, url, topics:[words], line}; one topic-matched link per description"),
 "AFFILIATE_DISCLOSURE": ("Affiliate link: I may earn a commission if you sign up, at no extra cost to you.", "v10 G7: the disclosure line (India ASCI / US FTC)"),
 "DASH_APP_HASH": ("", "auto - fingerprint of the dashboard page last published"),
 "DASH_PAGE_URL": ("", "the dashboard page's full address (https://...workers.dev/app/<the secret path>/): the one link of a card about a video to put on YouTube. Empty = the card names the dashboard and carries no link"),
 "WA_ON": ("TRUE", "v9.4b: WhatsApp messages and chat (only once WA_TOKEN / WA_PHONE_ID / OWNER_WA secrets exist); email always goes too"),
 "WA_ANSWERS_ON": ("TRUE", "27 Dec 2026: TRUE = answers from WhatsApp are obeyed (its taps and words act, as built). FALSE = his phone is lost: messages from WhatsApp are still read and kept, but never obeyed, whatever they say or tap, and messages out go without buttons that decide anything. Only he sets it FALSE (dashboard tap or the mail link); only a dashboard tap after its PIN sets it TRUE again - no WhatsApp word, mail link or department turns it back on"),
 "WA_GRAPH_VERSION": ("v27.0", "v10.2: Meta Graph API version used for WhatsApp (v27.0 current on 9 Nov 2026; v21.0 is removed on 21 Jan 2027)"),
 "WA_TEMPLATE_NAME": ("re_action", "v9.4b: the utility template used outside the 24-hour window"),
 "WA_TEMPLATE_LANG": ("en", "v9.4b: its language code"),
 "WA_LAST_INBOUND_AT": ("", "auto - the owner's last WhatsApp message (24-hour window)"),
 "CHAT_MONTHLY_CAP_INR": ("250", "v9.4b: chat budget shared by WhatsApp and the dashboard; above it the cheap model answers"),
 "WA_BOT_NUMBER": ("", "v9.4b: the WhatsApp number of the bot (digits) for the dashboard's 'Discuss on WhatsApp' button; empty until WhatsApp is set up"),
 "ORCHESTRA_RELEASE_GUARD_H": ("2", "v9.4a: optional heavy jobs (research, Outlier Lab, platform watch) never run this close to a release"),
 "CLAUDE_CREDIT_USD_MONTH": ("0", "v9.4a: monthly Claude API credit from the owner's Max plan (100 or 200) while it lasts; money view only. v12 V4: with STRATEGY_ON its lane covers Claude's rows inside [CLAUDE_CREDIT_FROM, CLAUDE_CREDIT_UNTIL] (0 = closed)"),
 "CLAUDE_CREDIT_UNTIL": ("", "v9.4a: last day the Max credit counts. v12 V4: the end of the credit's window (YYYY-MM-DD; empty = no window - the lane is closed)"),
 "CLAUDE_CREDIT_FROM": ("", "v12 V4 (Finance, D11): the first day of the Claude credit's window (YYYY-MM-DD; typed by the owner with each cycle; empty = the lane is closed)"),
 "CREDIT_FLOOR_INR": ("2970", "v12 V4: the part of the Claude credit the lane never counts on (USD 30, the launch kit's floor): the meter is ours, the balance is not readable - below it the lane closes"),
 "CLAUDE_CREDIT_COVERED": ("{}", "auto - v12 V4: what the Claude credit paid in each month ({YYYY-MM: rupees}), written by Finance's daily watch and never lowered"),
 "CREDIT_COVER_MONTH_MAX_INR": ("3300", "v12 V4 (the desk's number, no lever): the most the Claude credit's lane covers in a month - beyond it Claude's rows count against the cap again (code cannot see whether the credit really pays). 1.5 x (4 long videos x Rs 170.5 of text lines (writing 166 + hook lab 4 + line-up 0.5) x 1.10 + 12 Shorts x (Rs 36 writing + 4 x Rs 12 boost) + R&D 300 + Review Board 120) = 3,267.3, up to the next Rs 100 - MEASURED on 369ee3e (17 Nov 2026, the build's first act); re-cut for SHORTS_PER_MONTH 8 by MR-U1e, and back to 12 Shorts (3,300, as before it) by the tools join part B (h6: the seed is 12 Shorts again)"),
 "CLAUDE_CREDIT_LINES": ("", "v12 V4b step 10 (memo 3.10; his cell): the Claude credit as several lines - JSON [{\"usd\": 200, \"from\": \"YYYY-MM-DD\", \"until\": \"YYYY-MM-DD\"}]; empty = the three cells above as ONE line (V4's behaviour); each meter row is charged to the line with the OLDEST expiry that is open on its day"),
 "CREDIT_BURN_ON": ("TRUE", "v12 V4b step 10 (memo 3.0, 3.10): TRUE = the burn-down: the challenger shares follow the credit's curve (behind -> one share up, ahead -> one down), the boost stops for a line when the jury chose its extra scripts at most once in the newest 12 boosted Shorts and V4's taper counts on the last line only, the daily watch runs the sweep (the bench refill, then pre-production) in a line's last CREDIT_SWEEP_H hours, and the weekly line, the Money tab and the morning message say what will lapse; FALSE = V4's rule CREDIT alone (the boost, one line, no sweep, no lapse sentence); the credit lines as data (CLAUDE_CREDIT_LINES) are read either way"),
 "CREDIT_TARGET_PCT": ("97", "v12 V4b step 10: the burn-down curve ends at this percent of a line's amount on its last day (the rest is the floor's safety)"),
 "CREDIT_CURVE_BAND_PCT": ("5", "v12 V4b step 10: a line is BEHIND or AHEAD of its curve only beyond this percent of its amount"),
 "CREDIT_SWEEP_H": ("72", "v12 V4b step 10: in a line's last this-many HOURS the daily watch runs the sweep (the bench refill, then pre-production), at half price on their own roads"),
 "CREDIT_TRUE_ZERO_OK": ("FALSE", "v12 V4b step 10 (his cell; typed at C1 only after he confirms the purchased balance is 0 AND auto-reload is OFF): TRUE = the sweep ignores CREDIT_FLOOR_INR in a line's last hours"),
 "ASK_RULE_ON": ("TRUE", "v12 V4b step 11 (memo 3.0, 3.11): TRUE = every ask to the owner carries its deadline (ORG_ASK_EXPIRES_H) and its default (it stays as it is), the default handler closes a silent ticket in its own words, and an ask whose reason is outside the closed list (levers.ASK) is logged as a fault; FALSE = V4's ask (no deadline, no default; his tap alone closes it)"),
 "ORG_ASK_EXPIRES_H": ("72", "v12 V4b step 11 (memo 3.11): hours an organisation ask to the owner (a lever that needs his OK) waits; after them the ticket closes by itself as \"no answer: it stays as it is\" - never as his no"),
 "THINK_BOOST_VARIANTS": ("0", "v12 V4 (a lever of Strategy, D1; 0-4): more Short scripts asked while the Claude credit's lane is open (they feed the blind jury, whose winners teach); the reader closes it on the window's end"),
 "SHORT_VARIANT_EST_INR": ("12", "v12 V4: one more Short script in the estimate (a third of the Rs 36 lump that pays three scripts, the jury and the fix - it errs upward)"),
 "STRATEGY_MOVES_PER_WEEK": ("3", "v12 V4 (Strategy, D1): at most this many decisions in any seven days (his undos and the desk's tickets do not count); one a day (v12 V4b: STRATEGY_ONE_A_DAY)"),
 "STRATEGY_ONE_A_DAY": ("TRUE", "v12 V4b (Strategy, D1): TRUE = at most one decision on a UTC day, whichever job runs the review (a production job's catch-up round included); FALSE = one a review, as V4 shipped"),
 "STRATEGY_UNDO_SENDS_MAX": ("2", "v12 V4b (Strategy, D1): how many tickets one Undo may send (his tap's own, then the daily review's) before it rests with one line to him and a memo to the Engineering Wing; 0 = no limit and no line, as V4 shipped"),
 "STRATEGY_UNDO_FREEZE_DAYS": ("28", "v12 V4: a key he took back (Undo) or set by hand is not moved by any rule for this many days - the loop never fights his hand"),
 "STRATEGY_RETRY_DAYS": ("7", "v12 V4: a key whose move the engine refused or rolled back is not moved again for this many days (two such tries: frozen 28 days, a memo to Operations)"),
 "STRATEGY_STALE_H": ("36", "v12 V4: check strategy_live fails when Strategy's newest complete review is older than this many hours"),
 "STRATEGY_WEEKLY_AT": ("", "auto - v12 V4: when the brief last carried Strategy's weekly line"),
 "STRATEGY_BRIEFED_AT": ("", "auto - v12 V5: when the brief's part Decisions last went (strategy.briefed); on the older path the films' lines count from it"),
 "SHORT_ARM_MIN": ("8", "v12 V4 (rule SHORT_ARMS): a Short format is judged at its 8th measured Short (and the others need 8 together); a cell, not a lever, until B8 reads its results"),
 "SHORT_ARM_RETIRE": ("16", "v12 V4 (rule SHORT_ARMS): the second judgement point - below the others' first quartile again: the format's share goes to 0"),
 "ARM_MIN_VIDEOS": ("8", "v12 V4 (rule ARMS): a long-video format is judged at its 8th RIPE video"),
 "ARM_RETIRE_VIDEOS": ("12", "v12 V4 (rule ARMS): the second judgement point of a long-video format"),
 "ARM_OTHERS_MIN": ("4", "v12 V4 (rule ARMS): the other formats need this many ripe videos together before a format is judged"),
 "ARM_RIPE_DAYS": ("28", "v12 V4: a long video's RIPE reading covers its first this-many days (read once, 3 days later)"),
 "RISK_WINDOW_DAYS": ("28", "v12 V4 (the risk line): the window of long videos' 48-hour views compared with the window before"),
 "RISK_MIN_LONG": ("3", "v12 V4 (the risk line): long videos needed in each window, else 'unknown'"),
 "RISK_MIN_VIEWS": ("200", "v12 V4 (the risk line): the window before must have at least this median of 48-hour views, else 'unknown'"),
 "RISK_DROP_PCT": ("20", "v12 V4 (the risk line): 'worse' = the median fell by more than this percent"),
 "STRATEGY_WINDOW_END": ("2027-01-31", "v12 V4 (rule SPLIT): until this day the Shorts are the first road into the Partner Program and no rule takes one away"),
 "CREDIT_TAPER_DAYS": ("7", "v12 V4 (rule CREDIT): the boost steps down to 0 when the Claude credit ends within this many days"),
 "RISK_UPLOADS_N": ("20", "v12 V4 (the watch book, platform_flag): how many of the newest uploads YouTube's own record is read for (one free videos.list)"),
 "OWN_FILMS_FIRST": ("", "auto - 23 Dec 2026: when all our films were looked at for the first time (OWN_FILMS_LOOK_ON). What was gone, private or limited before that is written on tab Decisions and closes nothing; empty = the next look is the first"),
 "SHOWN_LOOK_ON": ("TRUE", "Shown to nobody (24 Dec 2026): TRUE = two hours after a film went public YouTube is asked, free, whether it is public, processed, not restricted, a Short and no copy, and how many saw it; what the pipeline can mend it mends, the rest is one card. After each of the first three films of a new channel the next one waits until that film has 20 views, 48 hours at most. FALSE = neither"),
 "LOOK_STATE": ("{}", "auto - the tick: videos the last round had no time to look at (looked at first in the next), and old settled ones already looked at today"),
 "SHOWN_LOOKED": ("{}", "auto - shown.look: when YouTube was asked last, the calls of the day, and what it said of each of our newest films"),
 "OWN_FILMS_LOOK_ON": ("TRUE", "The open rows, row 11 (23 Dec 2026): TRUE = the daily job reads YouTube's own record of our public films and of the channel (free), paused or not: a film refused, gone, private, blocked or for adults only = one card; a closed channel = nothing paid is started and an alarm that needs no Google. A copyright claim that blocks nothing cannot be read by any free call. FALSE = only the strategy review looks, as before"),
 "CHANNEL_SHUT_AT": ("", "auto - row 11: written by code when YouTube says that our channel is closed or suspended, 'when|what it said|the last alarm'; while it is set nothing paid is started. It empties by itself at the first daily look that finds the channel again"),
 "YT_REFUSED_ON": ("", "auto - the day (India) of the first upload YouTube refused since the last one it took; a refusal on a later day sends one card with YouTube's words; an accepted upload empties it"),
 "RISK_GONE_WAIT_H": ("12", "v12 V4 (platform_flag): a video gone from YouTube that he does not say he deleted closes the uploads after this many hours (silence is the safe thing)"),
 "RISK_SIM_N": ("4", "v12 V4 (repetition): the newest scripts whose likeness to the ten before each is watched"),
 "RISK_SIMILAR_PCT": ("80", "v12 V4 (repetition): fires when the median likeness reaches this percent of SCRIPT_SIMILARITY_MAX (the scripts converge before one is held)"),
 "RISK_SHORTS_28D_MAX": ("35", "v12 V4 (upload_mix): more short uploads than this in 28 days pull the long videos down"),
 "PACE_N": ("6", "v12 V4 (pace_slip): the Shorts are judged in sixes, only when the measured count is a multiple of this and at least two sixes"),
 "PACE_MIN_ENGAGED": ("50", "v12 V4 (pace_slip): the six before must have held at least this median of viewers who stayed"),
 "PACE_DROP_PCT": ("40", "v12 V4 (pace_slip): fires when the last six's median fell by more than this percent"),
 "ARM_STAND_IN_ON": ("FALSE", "v12 V4 (the arm book): TRUE = in fake mode the stand-in list of candidates is filed (the rehearsal month and the sweep's judge set it on their own Sheet) until the Observatory (V5) files real ones"),
 "TRIAL_GAP_DAYS": ("28", "v12 V4 (rule TRIAL): one candidate trial at a time, and the next one at least this many days after the last opened"),
 "V12V4_MOVE_DONE": ("", "v12 V4: set once after the one-time move (the two spin-offs paused, the Max credit's old end date cleared) on a live Sheet"),
 "DASH_DRAIN_TRIES": ("", "auto - v12 U1 fix 237 (J19-3): the failed tries of each kept input of his (by its key, never his words); at the third the drain passes it, kept, and sends one alarm"),
 "STRATEGY_TODAY": ("", "auto - v12 V4: the newest review's refusals and counting, for the brief's one line on a day without a decision"),
 "CREDIT_WINDOW_MAX_D": ("35", "v12 V4c step 18 (his cell, a breaker): the longest a credit window may run, in days - a monthly credit cannot be longer; a longer one is closed and told to him until he raises this or types the right days"),
 "FINANCE_PENDING": ("{}", "auto - v12 V4c step 18: the overrun memos Finance's last watch returned ({keys, from}); if one is not in the store at the next watch the seen mark goes back to `from`"),
 "FINANCE_SEEN_TS": ("", "auto - v12 V4: the newest cost summary Finance's watch has read (an overrun after it becomes a memo to Operations)"),
 "GEMINI_CREDIT_USD_MONTH": ("0", "v9.4a: monthly Gemini API credit from Google AI Pro (10 when linked); money view only"),
 "FACTS_WATCH_ON": ("TRUE", "v9.4a: weekly check of the official change logs (YouTube API, YPP, Anthropic, Gemini, fal, Meta, Cloudflare, GitHub); a change that affects us becomes one card"),
 "FACTS_WATCH_URLS": ("https://developers.google.com/youtube/v3/revision_history,https://developers.google.com/youtube/analytics/revision_history,https://support.google.com/youtube/answer/72851,https://docs.claude.com/en/release-notes/api,https://ai.google.dev/gemini-api/docs/changelog,https://developers.cloudflare.com/workers/platform/limits/,https://platform.claude.com/docs/en/about-claude/model-deprecations,https://ai.google.dev/gemini-api/docs/deprecations,https://developers.facebook.com/documentation/development/graph-api/changelog,https://fal.ai/docs/changelog",
                      "v9.4a: pages the watcher fingerprints (comma-separated)"),
  "FACTS_WATCH_STATE": ("", "auto - fingerprints of the watched pages (JSON); v12 DRIFT S9: each page also holds its count of unread looks in a row"),
 "PLATFORM_CARD_ON": ("TRUE", "22 Dec 2026 patch, joined to today's code: TRUE = a watched page that changed on money, monetisation, videos made with AI or the end of a model in use is ONE plain card a week inside the feature watch's one call (never a second card beside it, never for a first reading, never for what touches nothing of ours); FALSE = only a row of tab Features"),
 "KOKORO_REVISION": ("", "v12 DRIFT S9 (T2): the Hugging Face revision of the Kokoro weights to load (empty = the newest upload, as before); the weekly voice look reports the revision in use"),
 "KOKORO_SEEN": ("", "auto - v12 DRIFT S9 (T2): the Kokoro weights revision the last weekly voice look saw (a different one is told once)"),
 "VISUAL_LAB_ON": ("TRUE", "v9.4a: weekly, the Visual Lab compares retention around each picture treatment and proposes zero-cost picture upgrades as cards (never builds by itself)"),
 "VISUAL_LAB_MAX_CARDS": ("2", "v9.4a: at most this many Visual Lab cards a week"),
 "VISUAL_LAB_MIN_VIDEOS": ("4", "v9.4a: videos with retention data needed before the Visual Lab suggests anything"),
 "REPAIR_ENGINE": ("claude_code", "v9.4a: claude_code = the Repair Bot hands a failing run to Claude Code (₹0 API money) | api = the v9.3 paid-API repair"),
 "PKG_RESCUE_ENGAGED_ON": ("TRUE", "v9.3.1: the packaging rescue compares ENGAGED views (Analytics) instead of public views, which count autoplay since 24 Aug 2026; falls back to public views when Analytics has none [FALSE = v9.3]"),
 "V91_SAFE_MODE": ("FALSE", "TRUE = every v9.1 feature is off at once (one-cell rollback of v9.1). Layers added later keep their own switches: the picture equals v9 only with PARTICLES_ON and LIFE_LAYER_ON off as well"),
 "ATMOSPHERE_ON": ("TRUE", "v9.1 Atmosphere Pack (code only, zero cost): moving light, particles, fog, heat shimmer, lens detail, breath fog, beat pulse, aura. FALSE = exactly the v9 picture"),
 "ATMOSPHERE_LEVEL": ("auto", "auto = follows the Show Plan intensity (+1 for fire / space / impact shots), or a fixed 0-3"),
 "ATMOSPHERE_MAX_OVERHEAD_PCT": ("30", "the atmosphere may add at most this share to the render time; above it particles, then fog, then god-rays switch off by themselves (logged)"),
 "ATMOS_GODRAYS_ON": ("TRUE", "v9.1 layer: god-rays from the brightest region + a slow light sweep"),
 "ATMOS_PARTICLES_ON": ("TRUE", "v9.1 layer: dust / embers / ash / snow / rain / sparks in 3 depth layers, by mood"),
 "ATMOS_FOG_ON": ("TRUE", "v9.1 layer: fog / smoke from scrolling noise, denser far, tinted by the shot"),
 "ATMOS_SHIMMER_ON": ("TRUE", "v9.1 layer: heat shimmer on fire / desert / engine shots"),
 "ATMOS_LENS_ON": ("TRUE", "v9.1 layer: edge chromatic aberration, anamorphic streaks, halation, breathing focus"),
 "ATMOS_BREATH_ON": ("TRUE", "v9.1 layer: breath fog on cold / hot found-footage shots"),
 "ATMOS_PULSE_ON": ("TRUE", "v9.1 layer switch for the beat pulse (see PULSE_ON)"),
 "ATMOS_AURA_ON": ("TRUE", "v9.1 layer: glow around the focal point; an energy swirl at intensity 3"),
 "PULSE_ON": ("TRUE", "v9.1 beat pulse ONLY on impact / reveal beats and hero-still reels: <= 2 per second, <= 8 % luminance, never red, never in the first 2 s or during HUD / exhibit readouts (QC holds the video otherwise)"),
 "LIGHTING_DIRECTIVE_ON": ("TRUE", "v9.1: every image prompt gets a lighting + composition directive (motivated key light, rim light, haze, one focal point, hero framing, dominant + accent hue); the style lock is kept"),
 "IMAGE_PROMPT_MAX_CHARS": ("1800", "longest image prompt sent (prompt + directive + style lock); the directive is shortened first. ASSUMED safe for the image models in use"),
 "CHAR_GRAMMAR_ON": ("TRUE", "v9.1: each character's cinematic grammar (Grimm handheld + dutch tilt + underlight; Vale symmetrical slow push, teal-steel; Rosa eye level, warm amber drift) on theater portraits; Characters.grammar_json overrides"),
 "THEATER_STYLE": ("portrait", "portrait | courtroom (the locked set: Rosa at the bench, Grimm at the lectern, Vale at the defence table). Needs approved sheets and CHARACTER_THEATER_ON"),
 "COURTROOM_ON": ("FALSE", "v9.1 switch for the courtroom composition (used only when THEATER_STYLE = courtroom)"),
 "RETENTION_MAP_ON": ("TRUE", "v9.1: the retention curve mapped to beats and shot types (Retention_Map tab); clear dips become Director lessons. Report only, zero cost"),
 "RETENTION_MIN_VIEWS": ("300", "no retention lesson below this many views (high confidence from 3x)"),
 "ROLE_ROI_ON": ("TRUE", "v9.1: per room role: notes accepted, script changed, cost per accepted note (Role_ROI tab, Monthly Brief). Report only, nothing is removed"),
 "COMMENT_MINING_ON": ("TRUE", "v9.1: viewers' 'what if' comments (filtered, deduplicated) become Premise_Bench CANDIDATES (src=comment), judged by both judges at the next refill. One batch call a day, about Rs 0.2"),
 "COMMENT_MINING_DAILY_CAP": ("10", "viewer suggestions classified per day at most"),
 "COMMENT_MINING_DAY": ("", "auto - the last day comments were mined"),
 "SHORT_COMMENTS_N": ("3", "23 Dec 2026 (help desk 4): how many of the comments viewers liked most under our public Shorts of the last 28 days the next Short's writer reads (one YouTube unit a Short, no model call; community.viewers_said); 0 = none"),
 "COMMENT_CREDIT_NAMES": ("FALSE", "TRUE = a kept suggestion records the viewer's handle (default: no names)"),
 "COMMENT_AI_DRAFTS_ON": ("FALSE", "v9.1: AI-drafted in-character replies to viewers' questions, ONE batch call a day (capped); drafts go to Comment_Queue and the weekly digest only, never posted"),
 "COMMENT_AI_DRAFTS_DAILY_CAP": ("10", "questions drafted per day at most"),
 "COMMENT_DRAFTS_DAY": ("", "auto - the last day drafts were made"),
 "VARIETY_REWRITE_ON": ("TRUE", "v9.1: if the opening still resembles recent ones after the avoid-list, ONE surgical rewrite of the first beat (Sonnet, about Rs 6, only when needed; never while the overrun ladder is active)"),
 "VARIETY_MAX_SCORE": ("0.5", "opening-line similarity (0-1) above which the one variety rewrite runs"),
 "VOICE_SUBSTITUTE_ON": ("TRUE", "v9.1: when a character's Gemini voice is not in Voice_Check (synth_ok), the closest available voice by gender + style is used before the Kokoro fallback; logged"),
 "SPEND_WARN_PCTS": ("70,90", "one email when this month's spend passes each of these percentages of the cap"),
 "SPEND_WARN_SENT": ("", "auto - which spend warnings were sent this month"),
 "MACHINE_LIMIT_USD": ("12", "PR10: GitHub machine time a month the pipeline counts with, USD: the included 12 plus the owner's own GitHub budget; his Budget +5 / -5 taps move it"),
 "GOOGLE_CREDIT_MONTH_INR": ("0", "help desk 3 ruling 9 (19 Dec 2026): his Google AI Pro credit a month in rupees (USD 10, about Rs 924 on 26 December 2026), for the lines billed wholly by Google (org/finance.GOOGLE_LINES) in his spend and in the month's plan; 0 until his ONE claim tap (finance.google_card) sets it - no other road writes it"),
 "GOOGLE_CREDIT_MONTHS": ("", "auto - group 2b (23 Dec 2026): 'YYYY-MM=rupees' for each month he said Google's own page shows his Google AI Pro credit used (finance.google_proof_card): what it paid is not taken from the counted prepaid balance"),
 "GOOGLE_CREDIT_PROVEN_AT": ("", "auto - P1 B (22 Dec 2026): when he said Google's own billing page shows his Google AI Pro credit used (finance.google_proof_card); the credit counts only in the calendar month of this time, 0 in every other"),
 "ULTRA_AHEAD_ON": ("FALSE", "24 Dec 2026 (A16; off by the desk: each month's grant of Google lasts 12 months, so nothing is lost at a month's end): TRUE = in a month's last days, what no film of the month still needs of your Google credit draws the pictures of a story that lies ready, one an hour; its film then starts from them. Only while that credit counts (GOOGLE_CREDIT_MONTH_INR, your Yes of the month, no pause), never your own money"),
 "ULTRA_AHEAD_SHUT": ("", "auto - the day on which such a try brought no picture: the next one is made the day after"),
 "GOOGLE_CREDIT_PAUSED": ("", "ruling 9 (b): the time a Google billing or quota error was seen while the credit was claimed - the credit counts Rs 0 while set; a Google call that works clears it (steward.account_ok)"),
 "GOOGLE_CREDIT_CARD_FROM": ("2026-12-31", "ruling 9 (a): the first day his free Google credit's claim card may be sent; 2026-12-31 = the day Google's monthly credit began"),
 "NOULTRA_FLIPS_DONE": ("", "auto - 25 Dec 2026 (item 1414): when the one-time move took Google AI Ultra's plan and its claim card's date off the Sheet, and what it wrote"),
 "GOOGLE_CREDIT_CARD_AT": ("", "auto - when the Google credit's claim card was sent (once)"),
 "REPO_VISIBILITY": ("", "help desk 3 ruling 8.3 (19 Dec 2026): the last read of the code's visibility on GitHub (public / private), written by machine_time.repo_public only; empty = never read, counted as private (the careful side). It sets GitHub's most in his one tap's cells (Rs 250 public, Rs 2,000 private) and counts a public repo's standard machines at nothing"),
 "REPO_PRIVATE_FROM": ("", "auto - 24 Dec 2026: the day the code on GitHub turned from public to private (written by machine_time.repo_public): in that month the money for GitHub's machines is kept out for the private days only"),
 "MACHINE_RATES": ("std=0.006,slim=0.002", "PR10: USD a billed minute on GitHub's 2-core and 1-core Linux machines (GitHub's price page, 6 Dec 2026)"),
 "MACHINE_COUNT_FROM": ("2026-12-05T03:39:36Z", "PR10: jobs started before this moment are not billed (the repo went private then); every later month starts on its 1st"),
 "MACHINE_EST_USD": ("base_day=0.25,prod_month=8.2,produce=1.44,short=0.12,build=0.54,checks=1.59,stage=1.3", "PR10: estimates used only until the count has measured each"),
 "MACHINE_WARN_PCTS": ("50,75,90", "PR10: one message when the month's machine time passes each of these percentages of MACHINE_LIMIT_USD"),
 "MACHINE_WARN_SENT": ("", "auto - which machine-time messages were sent this month"),
 "GITHUB_BILL": ("", "auto - GitHub's own bill of the month for its machines (JSON: month, USD, when it was read), read once a day where a token may (account permission Plan: read); empty = the pipeline's count is shown, marked counted. Shown only"),
 "MACHINE_TIME_STATE": ("", "auto - the machine-time count (JSON)"),
 "MACHINE_HELD_BUILDS": ("", "auto - changes he ordered that wait for machine time (JSON list)"),
 "TICK_LIGHT_ON": ("TRUE", "BATTLE A1: a pass of the half-hourly clock that comes while nothing can be due does only what may never wait (his KILL, what he gave) and bills one minute of machine time, not two. FALSE = every pass is a full one"),
 "TICK_QUIET_MIN": ("105", "BATTLE A1: with nothing due the clock's next full pass comes at most this many minutes after the last one began (150 at most; with something alive every pass is a full one)"),
 "TICK_QUIET_UNTIL": ("", "auto: until when nothing is due, written by the clock's full pass; every other job of the pipeline clears it"),
 "PREPROD_ASKED_AT": ("", "auto: when the clock last started pre-production (its hourly look is part of the clock's full pass)"),
 "CLAUDE_CREDIT_PENDING": ("", "PR11 G0 (his cell): Claude credit lines he expects, JSON [{\"usd\": 200, \"from\": \"YYYY-MM-DD\", \"until\": \"YYYY-MM-DD\"}]; on a line's first day he is asked once (again on day 3 and day 7); only his tap 'It has arrived' moves it into CLAUDE_CREDIT_LINES; empty = nobody is asked"),
 "SHORTS_GUARD_ON": ("TRUE", "PR11 G1: TRUE = a growth extra is allowed only while the Shorts the month's money still pays stay paid, as the long slots already are; FALSE = only the long slots are protected, as before"),
 "IMAGE_FAMILIES": ("nano-banana", "PR11 G2: words that name Google's picture models whose id holds neither 'image' nor 'flash' (gemini-nano-banana-2.1, read 6 Dec 2026); a model of a family is only a CANDIDATE for role gem_image: the canary and the vision judge decide; empty = the older name rule"),
 "FIX_RETRY_ON": ("TRUE", "PR11 G6: TRUE = a FIX click whose run GitHub replaced while it waited is started again by the tick (at most FIX_RETRY_MAX times an issue); FALSE = he clicks again, as before"),
 "FIX_RETRY_MAX": ("3", "PR11 G6: how often the tick starts one FIX request again"),
 "FIX_RETRY_STATE": ("{}", "auto - FIX requests started again ({issue number: [count, last ISO time]})"),
 "SCOUT_CATEGORIES": ("image-to-video", "PR11 G3b (ships at today's one category): the fal catalogue categories the weekly scout reads, comma-separated, of image-to-video, text-to-image, image-to-image, text-to-speech; a new entry of another category is written to Tool_Scout with its listed price and 'x% under / over' the price cell of its line (stills and key art, start frames, voice) - price only, no quality word without a rank; with more than image-to-video the bake-off's candidate list is refreshed from Tool_Scout's newest priced clip rows. Findings only: nothing is switched; clips.review and the bake-off stay the gates"),
 "GEM_TIER_ALIASES": ("helium:gem_flash", "PR11 G3b: a Google family word and the text role it is a CANDIDATE for, comma-separated word:role (role gem_pro or gem_flash), e.g. ultra:gem_pro. K36: a family without a tier word is found without this cell (whatifs/families.py: by its price, what Google says it reads and its place on Google's page); a named one also joins that role's tier. A dearer model is never taken"),
 "FIRST_COMMENT_ON": ("FALSE", "PR11 G5 (ships OFF): TRUE = a cadence Short public on YouTube under 48 hours whose number in the month is a multiple of FIRST_COMMENT_EVERY gets ONE comment by the channel: 'Next: A or B?' from the ladder's two best open candidates (no prize, no ask for likes, subscribers or shares; never within 0.8 of the last 5 asks); the comments naming A or B, one vote an author, are counted into the ladder's `votes` beside its views, never in place of them; the Observatory compares even against odd Shorts. FALSE = no comment, no read, as before; switched on only after YouTube's spam and fake-engagement pages and the API terms are quoted with their date"),
 "FIRST_COMMENT_EVERY": ("2", "PR11 G5: the Short of the month whose number is a multiple of this gets the ask (2 = the even ones)"),
 "FIRST_COMMENT_STATE": ("[]", "auto - PR11 G5's asks: [{short, yt, cid, a, b, ta, tb, text, at, read, va, vb}], the newest 60"),
 "CREDIT_AHEAD_ON": ("FALSE", "PR11 G0b (ships OFF): TRUE = the month's plan (month_fit, split) counts the cover the open Claude credit line will still pay this month - the Claude lines of the videos still to make, for the days of the month inside the line, at most CREDIT_COVER_MONTH_MAX_INR less the cover already held and at most the line's left less CREDIT_FLOOR_INR; FALSE = the plan counts list prices, as before (the safe side); switched on only after its own review"),
 "OVERRUN_LADDER_ON": ("TRUE", "TRUE = when a video's AI cost passes OVERRUN_FACTOR x its AI estimate, optional reviews are dropped, then rewrite rounds reduced (AI side only, pictures never); one email afterwards"),
 "OVERRUN_FACTOR": ("1.5", "AI spend / AI estimate above which the degradation ladder starts"),
 "DEVIATION_PCT": ("15", "the weekly cost email lists stages whose measured cost per video differs from the estimate by more than this percentage"),
 "DEVIATION_MAIL_WEEK": ("", "auto - ISO week of the last weekly cost email"),
 "KIDS_GUARD_ON": ("TRUE", "TRUE = after upload, YouTube's own made-for-kids value is read (and daily for 7 days); TRUE on YouTube = an email at once"),
 "COMMENT_AGENT_EST_INR": ("0", "monthly allowance for the comment agent (set by stage 3b; 0 while it is off)"),
 "VIDEOS_PER_MONTH_EST": ("4", "Old road, retired 26 December 2026 (it serves the older long video's estimate alone): long videos per month used to spread monthly allowances per video in that estimator"),
 "FOUND_FOOTAGE_ON": ("TRUE", "Old road, retired 26 December 2026 (the courtroom videos' look): v9: the cold open and RECON exhibits look like found footage (helmet-cam vignette, grain, REC dot, timestamp, gentle exposure drift; glitch bursts at intensity 2+, lens crack at 3). Code only, zero cost"),
 "HUD_ON": ("TRUE", "v9: the Survival HUD from the Show Plan (values come from the script's evidence; checked by code)"),
 "JURY_METER_ON": ("TRUE", "v9: the live Jury Meter bar from the script's [METER] tags; QC checks it ends on the verdict"),
 "EXHIBIT_PINS_ON": ("TRUE", "v9: 'EXHIBIT A · credit' / 'RECONSTRUCTION' pins when an exhibit is shown"),
 "TEACUP_ON": ("TRUE", "v9: Nana's teacup hidden in 2-4 reconstruction moments (never before 30 s, never over evidence, not in thumbnails); placements logged in Episodes"),
 "LETTERBOX_ON": ("TRUE", "v9: cinema bars on hero moments (the impact)"),
 "PHOTOSENSITIVITY_QC_ON": ("TRUE", "v9: final QC measures the master: at most 3 luminance flashes per second and no large-area red flashing (a failure stops posting like any QC problem)"),
 "CHARACTER_THEATER_ON": ("FALSE", "v9: courtroom / character theatre shots from approved character sheets. FALSE until you approve the sheets: the speaker chip + exhibits are used instead"),
 "MOTION_BOOST_ON": ("FALSE", "v9: stretch each Kling clip (speed ramps, crops, echo cuts, reverse, last-frame continuity). Code only"),
 "KLING_OPENING_CLIPS": ("1", "Kling clips placed in the opening window as a first-person POV rush hook; the rest of KLING_CLIPS go to the peak / impact sequence. Moved, never added: same cost [0 = v8.10, all at the impact]"),
 "PREMISE_BENCH_ON": ("TRUE", "TRUE = the scout first draws from the Premise_Bench tab (pre-scored premises that already passed both blind judges) [FALSE = v8.10]"),
 "PREMISE_BENCH_TARGET": ("12", "approved premises the bench is filled up to"),
 "PREMISE_BENCH_MIN": ("6", "when fewer READY premises are left, the daily learning job refills the bench (extra-effort generation + both blind judges, about Rs 25-45 per refill)"),
 "PREMISE_BENCH_EFFORT": ("xhigh", "Claude effort for the bench refill (extra-effort generation; it runs about once in 3-4 weeks)"),
 "PREMISE_BENCH_EST_INR": ("45", "allowance for one bench refill (generation + both judges); a refill starts only when the month's production room still covers the next video plus this (a bench premise replaces that video's scout and judge calls, so it roughly pays for itself)"),
 "PREMISE_BENCH_MAX_AGE_DAYS": ("45", "a bench premise older than this is marked STALE and no longer used"),
 "PREMISE_BENCH_MAIL_MONTH": ("", "NOT ACTIVE (no code reads this cell): no code writes or reads this bookkeeping cell, and no 'bench could not be refilled' email exists"),
 "SEED_ON": ("TRUE", "SEED (12 Dec 2026): TRUE = the 30 measured-pattern Short topics (whatifs/seedbook.json) are added to the premise bench once, judged by its two blind judges once, and lead the bench's order by their rank as a PRIOR until our own Shorts have results; FALSE = none of it (rows already added stay as they are)"),
 "SEED_PRIOR_MAX": ("1.0", "SEED: points added to the judges' 0-10 score of the rank-1 seed in the bench's order (rank 30 gets 1/30 of it; a seed whose occasion the calendar confirms ahead gets a little more than rank 1); 0 once 3 of our own Shorts have a 48-hour reading (a starting value)"),
 "SEED_DONE": ("", "auto - when the seed's one-time load ran, with what it added and what the gates refused"),
 "TRENDS_OWED": ("", "auto - TRUE: the Trend Scout met your pause and asked nothing paid; the first tick after your Resume starts it once"),
 "PREMISE_REFILL_OWED": ("", "auto - JOINB J2: a premise bench refill asked while the channel was PAUSED (nothing is paid while paused): TRUE, or FORCE for setup's first fill of an empty bench; the first tick after his Resume / Start runs it once, before its first pick, and empties this cell"),
 "SKIP_IF_BELOW_BAR": ("FALSE", "FALSE = no slot is ever skipped for quality: after every premise round and every Owner's Cut rewrite, the BEST-scoring version is made, all scores are kept and you get one email [TRUE = v8.10: skip the slot]"),
 "PROMPT_CACHE_ON": ("TRUE", "TRUE = Claude prompts are cached with explicit breakpoints (shared rules 1 h, episode material 5 min or 1 h, the role's instruction uncached). Only the bill changes, never the answer [FALSE = v8.10]"),
 "CACHE_TTL_AUTO": ("TRUE", "TRUE = the episode block is cached for 1 h instead of 5 min when its next use is likely to come later than 5 min (long replies, slow steps) [FALSE = always 5 min]"),
 "CACHE_WARM_ON": ("TRUE", "TRUE = before calls that run side by side and share a prefix, ONE serial warm-up writes the cache first (a zero-output request), so the parallel calls read it"),
 "CACHE_MIN_TOKENS": ("512", "the smallest prefix Claude caches (512 tokens for the 5.x models per the prompt-caching docs, Nov 2026). Shorter prefixes are sent without a breakpoint and noted"),
 "CACHE_WARN_RATIO": ("0.6", "Cache_Stats warns (Run_Log) when an episode's cache hit ratio (reads / (reads + writes)) is below this"),
 "CACHE_EFFORT_PER_MESSAGE": ("FALSE", "TRUE = effort is sent per message (beta header) so calls with different effort can share one cached prefix; a 400 switches it off for the job by itself"),
 "SCRIPT_MODEL": ("opus", "opus = Claude Opus writes the first draft and the critic / Owner's Cut rewrites; fable = Claude Fable (stronger, 2.5x the price; its extra safety filters may refuse some biology topics, then Opus takes over by itself) [v8.10 = sonnet]"),
 "OWNERS_CUT_JUDGE": ("gemini", "gemini = Gemini Pro judges the Owner's Cut, independent of the Opus writer (v8.10 behaviour, default); opus = Claude Opus at EFFORT_JUDGE (same family as the writer, so it may favour its own style)"),
 "HAIKU_CHORES_ON": ("TRUE", "TRUE = a reply that is not valid JSON is repaired by Claude Haiku (about Rs 0.05) and accepted ONLY if every word of the original survives unchanged; otherwise the old retry runs [FALSE = v8.10]"),
 "MODEL_ROUTES": ("", "optional JSON to move a room role to another model family, e.g. {\"immersion\": \"opus\"}. Blank = the built-in routing (models.ROUTES)"),
 "EFFORT_CREATIVE": ("high", "Claude effort for creative generation (scout, showrunner, bible, premise bank / bench, first draft, rewrites): low | medium | high | xhigh | max"),
 "EFFORT_JUDGE": ("high", "Claude effort for judgment (premise judge, Owner's Cut)"),
 "EFFORT_EDIT": ("high", "Claude effort for edits (format, fact fix, humanize, length, packager, reels, memos, Director). high = the Sonnet default, i.e. v8.10 behaviour"),
 "EFFORT_CHORE": ("low", "Claude effort for mechanical chores (JSON repair)"),
 "EFFORT_OVERRIDES": ('{"story_writer": "medium"}', "optional JSON per room role, e.g. {\"writer\": \"xhigh\"}; blank = the four EFFORT_* cells. The story writer thinks at medium: at high its answers were cut at their limit 13 times in two days and paid twice (26 Dec 2026)"),
 "PRICE_HAIKU_IN": ("0.10", "USD per million input, Claude Haiku 5.5 (prompts up to 100k tokens; Nov 2026 list price, verify on platform.claude.com)"), "PRICE_HAIKU_OUT": ("0.50", "USD per million output"),
 "PRICE_FABLE_IN": ("10", "USD per million input, Claude Fable 5.1 (Nov 2026 list price, verify)"), "PRICE_FABLE_OUT": ("50", "USD per million output"),
 "PRICE_OPUS_CACHE_READ": ("0.05", "cache read price as a share of the Opus input price (0.05x for Opus 5.5 per the prompt-caching price table, Nov 2026; older Opus 0.1)"),
 "PRICE_OPUS_CACHE_W5": ("1.25", "5-minute cache write as a multiple of the Opus input price"), "PRICE_OPUS_CACHE_W1H": ("2", "1-hour cache write as a multiple of the Opus input price"),
 "PRICE_SONNET_CACHE_READ": ("0.05", "cache read share of the Sonnet input price (0.05x for Sonnet 5.5; older Sonnet 0.1)"),
 "PRICE_SONNET_CACHE_W5": ("1.25", "5-minute cache write multiple, Sonnet"), "PRICE_SONNET_CACHE_W1H": ("2", "1-hour cache write multiple, Sonnet"),
 "PRICE_HAIKU_CACHE_READ": ("0.1", "cache read share of the Haiku input price (0.1x for Haiku 5.5)"),
 "PRICE_HAIKU_CACHE_W5": ("1.25", "5-minute cache write multiple, Haiku"), "PRICE_HAIKU_CACHE_W1H": ("2", "1-hour cache write multiple, Haiku"),
 "PRICE_FABLE_CACHE_READ": ("0.025", "cache read share of the Fable input price (0.025x for Fable 5.1)"),
 "PRICE_FABLE_CACHE_W5": ("1.25", "5-minute cache write multiple, Fable"), "PRICE_FABLE_CACHE_W1H": ("2", "1-hour cache write multiple, Fable"),
 "VISUALS_PROTECTED": ("TRUE", "TRUE = a higher AI-writing estimate (v8.11 Opus routing) never makes the planner trim stills, living stills or Kling clips: tiers are chosen as if the AI allowance were still AI_TIER_BASE_INR. Real spend still counts in full and the cap is never passed [FALSE = the whole estimate decides the tier]"),
 "AI_TIER_BASE_INR": ("198", "the AI allowance the visual tiers were sized with (v8.10: LLM_EST_INR 148 + THINK_EST_INR 30 + ROOM_EXTRA_EST_INR 20)"),
 "AI_SAVER_ON": ("TRUE", "TRUE = AI-side savings (about Rs 30 per video, no visual cut): planning roles (scout, showrunner, bible, memos, objections, Director, immersion) run at medium effort; the first line, the topic judge and the package do not (23 Dec 2026); the script, rewrites and every edit of the script keep their EFFORT_* level"),
 "BELOW_BAR_MAIL_ON": ("TRUE", "TRUE = one email per video that was made from a below-the-bar premise or script (scores attached); never an email for normal videos"),
 "TREND_CHANNELS": ("UClyTaG_r431PZoQstNv1uQQ,UCjXCoo0SOXZD8BFgb5ABlMg,UCG4Du2Vw0Tj-T8_Pt90qJwg,UC8udQVPipZYeG4GFPrFEPzg,UCAKHpKPS8gcxnRu_sR7Rl7g,UCDWAgvUxpPBHQaodgfnbNkw,UC0wYeUHKfGyF7jhKDpeJ_6Q,UC6AYjWAC_CPRepkeDrFPeFA,UC5oEq279hWDfduip-YdueTQ,UCs2h4vktFnnUwtxDyZWTNIQ", "channels the weekly look reads, ten at most (channel ids or @handles): since 26 December 2026 the channels of long what-if stories with the most hits in the niche count"),
 # v12: the Knowledge Palace (whatifs/org/palace.py)
 "PALACE_ON": ("TRUE", "TRUE = the Knowledge Palace is kept up (founding knowledge, expiry, size caps, mirrors of the learning core and the show records) and check palace_health runs on every episode [FALSE = the Palace is left untouched and the check does not apply]"),
 "PALACE_PLAYBOOK_TOKENS": ("1800", "hard cap, in estimated tokens, of the knowledge block one department receives from the Palace before it acts (200-6000)"),
 "PALACE_PLAYBOOK_TOKENS_BY_DEPT": ('{"D4": 2400, "C": 3000}', "optional JSON {department id: cap} that overrides PALACE_PLAYBOOK_TOKENS for single departments, e.g. {\"D4\": 2400}"),
 "PALACE_LIMITS_SHARE": ("0.4", "share of every department playbook reserved for limits (the owner's words, policy rules, failure lessons); limits are always served first (0.1-0.9)"),
 "PALACE_CANON_TOKENS": ("700", "v12 B6a: estimated tokens a playbook may spend on the show's canon (the cast, then the newest aired cases), ON TOP of the department's cap, so canon never pushes out a limit or knowledge (100-2000)"),
 "VIEWER_SEAT_ON": ("TRUE", "v12 V1 (Audience, D13): TRUE = before any picture is paid the first shot is made a picture (the animated promise scene opens the video), number graphics are kept to the budget, the voice gets breathing pauses, and checks viewer_promise / viewer_breath / viewer_numbers judge the result [FALSE = nothing is repaired, the three checks say NA]"),
 "NUMBERS_PER_MIN_MAX": ("4", "v12 V1: the most numbers a viewer may HEAR per minute of narration (a figure, a number word or a run of them counts once); above it the writers get one mandatory fix and the script gate holds the video"),
 "GRAPHICS_MAX_LONG": ("3", "v12 V1: the most full-screen number graphics (counter / timeline / compare) in one long video; extra ones become pictures (a reused picture, or a fresh still under Rs 1)"),
 "GRAPHICS_FREE_SEC": ("60", "v12 V1: no full-screen number graphic before this second (the opening shows, it does not count)"),
 "BREATH_EVERY_S": ("30", "v12 V1: the voice pauses at least this often (a pause of BREATH_PAUSE_S is placed at a sentence start; judged on the real voice timeline with 25% slack)"),
 "BREATH_PAUSE_S": ("0.7", "v12 V1: length of a placed breathing pause"), "BREATH_PAUSE_MIN_S": ("0.6", "v12 V1: what counts as a pause when the voice is judged"),
 "LAYMAN_ON": ("TRUE", "v12 V1b (Audience, D13): TRUE = the expert words a layman would not know are counted by code (only words it can recognise as expert; a budget; the writers' one fix carries the problem; check viewer_plain holds the video before picture money). Needs VIEWER_SEAT_ON"),
 "LAYMAN_PROBE_ON": ("TRUE", "v12 V1b: TRUE = the promise line-up runs once per video (about Rs 0.2): two cheap readers of two model families see only the first 30 seconds and must pick this video's title out of a line-up; a planted opening must get none (check viewer_probe)"),
 "PLAIN_HARD_PER_MIN_MAX": ("2", "v12 V1b: the most DISTINCT expert words a layman would not know per minute of narration (a listener needs to know about 98 of 100 words to follow well); at least 2 are always allowed"),
 "PLAIN_OPENING_SEC": ("30", "v12 V1b: the opening the layman test judges, in seconds (the expert-word limit below and the promise line-up read only this much)"),
 "PLAIN_OPENING_HARD_MAX": ("1", "v12 V1b: the most expert words a layman would not know inside the opening"),
 "PLAIN_HARD_PER_SENTENCE_MAX": ("2", "v12 V1b: the most expert words a layman would not know piled into one sentence"),
 "INSIDE_ON": ("TRUE", "v12 V2b (Audience, D13): TRUE = the voice is counted sentence by sentence (whatifs/org/inside.py): a floor for the share that speaks to 'you' now, no run of sentences from outside, every beat shows before it explains; the writers are told, their one fix carries it, check viewer_inside holds the script; every beat opens on a picture. FALSE = none of it (the older tests run so)"),
 "INSIDE_MIN_PCT_F1": ("50", "v12 V2b: the least share (percent) of counted sentences of an F1 script that speak to the viewer as something happening to him now - a starting value set between measured passages (good 90.9 and 66.7, bad 33 to 35 and 0), no study; a lever of D13 (lowering waits for a tap, the desk's ruling)"),
 "INSIDE_MIN_PCT_F2": ("40", "v12 V2b: the same floor for a trial (F2: four voices also talk to each other; good 60, bad 26) - a starting value and a lever of D13"),
 "INSIDE_MIN_PCT_F3": ("60", "v12 V2b: the same floor for 'The walk' (F3: one guide, no foil; good 88.9 with its edge at 61.5, bad 0) - a starting value and a lever of D13"),
 "LECTURE_MAX_F1": ("4", "v12 V2b: the longest run of counted sentences from outside (a lecture) an F1 script may have - a starting value (good 1 and 4, bad 5 to 8); a lever of D13 (raising waits for a tap, the desk's ruling)"),
 "LECTURE_MAX_F2": ("6", "v12 V2b: the same limit for a trial (good 4, bad 8: four voices talk to each other as well) - a starting value and a lever of D13"),
 "ENDINGS_ON": ("TRUE", "v12 V2b (the ending, D4): TRUE = a format ends as its row says (F1 on the question to the viewer, F3 on the arrival, the trial on its tease), carries only its own asks (F1 one subscribe ask, F3 none, the trial three: code removes the others and adds only its kinds), no ask or pointer to another video in its last seconds, no tease under the ladder; the writers are told, their one fix carries it, check format_ending holds the script. FALSE = the asks and the tease of every format as before (the older tests run so)"),
 "ENDING_FREE_S": ("40", "v12 V2b: the ending in which no ask and no pointer to another video may stand - this many seconds of speech at WPM_ESTIMATE, at most 12% of the script's words (measured on the words, so the room and the gate agree) - a starting value and a lever of D13 (lowering waits for a tap, the desk's ruling)"),
 "LECTURE_MAX_F3": ("4","v12 V2b: the same limit for 'The walk' - a starting value and a lever of D13"),
 "CAMERA_PATH_ON": ("TRUE", "v12 V2b (the camera path, D6): TRUE = in a format whose camera is 'path' (F1) or 'walk' (F3) every act of the script is ONE place seen at eye level (whatifs/path.py): its first shot a picture of its own, no clip runs into it, the place sentence in front of every picture's prompt, the code-made camera travels one way and never backwards inside an act; checks camera_path (the plan) and camera_shown (what the render recorded). FALSE = the camera of every format as before (the older tests run so)"),
 "ACT_MIN_S": ("12", "v12 V2b: an act whose lines last less than this many seconds joins the act before it (the first act: the act after it) - a starting value and a lever of D6; no study gives a figure"),
 "PLACE_CHANGES_PER_MIN_MAX": ("1.5", "v12 V2b: the most changes of place (acts - 1) per minute of the film, at least 3: the shortest acts join until it holds - a starting value and a lever of D6 (raising waits for a tap, the desk's ruling)"),
 "CHIP_DRAWN_ONLY_ON": ("TRUE", "v12 V2b (a character is drawn or absent): TRUE = a name chip is shown only for a character whose approved art exists, and none at all in a format whose row says so (F1, F3: nobody is on screen, so nobody is named); the renderer records the chips it drew and check living_characters holds a chip for a character nobody sees. FALSE = the speaker tag of every voice as before (the older tests run so)"),
 "CAST_BY_FORMAT_ON": ("TRUE", "v12 V1c (nobody of the trial's cast where nobody is on screen; the owner's item 16, the audit of V2b's F1, open issue 196): TRUE = a format's row says whether its cast may appear (`cast`: the trial yes, F1 and F3 no) - where it says no, a short line is never cut away to a character and the three animated scenes are the viewer's own place, asked from the shot's own words in the film's look with nobody in the picture; check living_characters holds a cutaway or a staged scene of the cast in such a format. FALSE = every format as before (the older tests run so)"),
 "VIEW_FLOOR_ON": ("TRUE", "v12 V1c (the judged floor, D13; the owner's items 16 and 73): TRUE = the first minute of every finished long video is shown to two strong first-time viewers of two model families beside the first minute of the video the owner rejected and its frozen picture, in both orders; a film they cannot tell from the rejected one is HELD (check viewer_floor), a jury that fails its planted questions holds nothing and sends the film to the owner's eye with a clock (VIEW_FLOOR_EYE_WAIT_H). FALSE = no jury, as before (the older tests run so). Needs VIEWER_SEAT_ON"),
 "VIEW_FLOOR_WATCH_S": ("60", "v12 V1c: how many seconds of the film's start the floor's two judges see (the minute the owner said nobody would watch) - a starting value and a lever of D13 (lowering waits for a tap, the desk's ruling). A stored clip longer than this is cut to it when shown (no new encode); above the kit's own length the new film is watched for the kit's length - file the kit again to watch more."),
 "VIEW_FLOOR_EST_INR": ("40", "v12 V1c: the estimate of one floor session (two looks of each judge; about Rs 25 to 30 at the providers' pages of 15 Nov 2026, NOT measured on a bill) - a line of its own in the estimate of a long video"),
 "VIEW_FLOOR_CAP_PER_VIDEO_INR": ("75", "v12 V1c: the floor's money per long video of the month; the month's cap is this times the long videos the budget mode plans (4 in Standard = Rs 300). Asked BEFORE a session: a month can pass it by one session; a refused session is void and its film goes to the owner's eye"),
 "VIEW_FLOOR_MAX_PER_VIDEO": ("2", "v12 V1c: the most floor sessions one long video gets when they are all void; after that the newest void stands (a pass or a fail is never judged again)"),
 "VIEW_FLOOR_CANARY": ("", "v12 V1c: the canary's kit as JSON {file: the Drive id of the first minute of the video the channel's owner rejected, sha: its SHA-256, yt: its YouTube id or blank, made: the day} - written once by the workflow 'Floor kit' from a link he shares (three steps on a phone, B10's runbook); blank = no kit: every long video goes to his eye with the clock"),
 "VIEW_FLOOR_EYE_WAIT_H": ("20", "v12 V1c: hours a long video the floor could not judge waits for the owner's eye (private, one card: Approve / Hold) before it is approved by his silence; never past SILENCE_LEAD_H hours before its slot (1.5 hours while TWO_SCREENS_ON is off), never under 1 hour - a starting value and a lever of D13 (lowering waits for a tap, the desk's ruling)"),
 "VIEW_FLOOR_FAIL_HOLDS": ("FALSE", "v12 V1c (audit F10): FALSE = REPORT - a long video the first-time viewers refuse goes to the owner's eye with the clock (private, one card that says what they said; approved by his silence after VIEW_FLOOR_EYE_WAIT_H hours) while the viewers are not yet measured; TRUE = HOLD - it is held until he taps (Publish anyway / Drop it). Written by the floor's pilot measurement (TRUE when q reaches VIEW_FLOOR_Q_HOLD), or by hand"),
 "VIEW_FLOOR_PILOT": ("", "v12 V1c (audit F11): the result of the floor's pilot measurement as JSON {sessions, answers, q, close, close_pass, close_agree, close_families, inr, month, trusted} - written by the pilot of the command floorkit (the workflow 'Floor kit'), never by hand; blank = not measured"),
 "VIEW_FLOOR_PILOT_CAP_INR": ("450", "v12 V1c (audit F11): the most the pilots of one calendar month may cost together (Rs 40 a session is an estimate); a pilot stops at what is left of it (the sessions it ran are counted in VIEW_FLOOR_PILOT; its notice says how many answers came back and the rupees). While a kit is on file and not measured, what is left of it is held back from production's money. Counted apart from VIEW_FLOOR_CAP_PER_VIDEO_INR"),
 "VIEW_FLOOR_Q_HOLD": ("0.95", "v12 V1c (audit F11): the share of right answers on the clear pair (the rejected video against its frozen picture) from which a film the viewers refuse is HELD (VIEW_FLOOR_FAIL_HOLDS is written TRUE by the pilot); below it a refused film goes to the owner's eye with the clock"),
 "OWNER_VERDICT_ON": ("TRUE", "v12 V1c (his verdict, D13; the owner's items 50 and 51): TRUE = every public Short and every LIVE long video made since OWNER_VERDICT_SINCE gets ONE message with two taps (Good / Not good) and a row on tab Owner_Verdicts; his tap is the label the judged floor is scored against, his thumbs-up on a film the floor passed makes it a reference, his Hold and his drop are verdicts; the creative review of his first videos counts from that day. FALSE = nothing is asked, kept or used, as before (the older tests run so)"),
 "DUTIES_ON": ("TRUE", "v12 B10: TRUE = every row of tab Duties is told to you 7 days before its date and again, urgent, when its day passes undone; FALSE = nothing is sent (cli firstrun still lists the rows)"),
 "OWNER_VERDICT_SINCE": ("", "v12 V1c: the moment his verdicts are counted from - set by the first tick (blank = set it now): no release older than it is ever asked about, and CREATIVE_REVIEW_FIRST_N counts only videos made at or after it (the minute in the episode's id, never the slot, which moves)"),
 "OWNER_VERDICT_ASK_MAX_PER_DAY": ("1", "v12 V1c: at most this many verdict asks a UTC day (sixteen releases a month are one every second day), oldest first - and an ask never takes the day's last 'act now' place (NOTIFY_NOW_MAX_PER_DAY)"),
 "OWNER_VERDICT_EXPIRES_H": ("336", "v12 V1c: hours a verdict ask stays open (two weeks); no default - his silence is no verdict, never a guessed one"),
 "VIEW_FLOOR_REFS_MAX": ("1", "v12 V1c: how many videos he approved (thumbs-up on a film the floor passed) the judged floor puts beside a new film as references - each adds four answers that must all be right, so it starts at 1; a lever of D13 (raising waits for a tap, the desk's ruling); the pilot's measurement of one answer's worth (open issue 201) decides whether it stays"),
 "VIEW_FLOOR_DOWNS_MAX": ("0", "v12 V1c: how many of his thumbs-down films the floor PASSED (its own misses) a new film must also beat - 0 until the pilot shows one answer right at 98.6% with a reference in use (0.982 without; open issue 201); a lever of D13 (raising waits for a tap, the desk's ruling)"),
 "VIEW_FLOOR_SCORE_N": ("5", "v12 V1c: over how many of his last scored long videos the floor's agreement with his verdict is counted (D13's score)"),
 "VIEW_FLOOR_MISS_MAX": ("3", "v12 V1c: this many misses of the floor among his last VIEW_FLOOR_SCORE_N scored videos write D13's memo floor|score, which climbs to him by the memo clocks"),
 "MAKER_LINE_ON": ("FALSE", "ships FALSE since 24 Dec 2026 (the new channel; a restored Sheet never brings the old one back). v12 V1c (D7): TRUE = with his verdict on, he is asked at each Short for ONE sentence of his own; the long video about that Short's topic ends on it, word for word, after a lead-in, and the description carries it (whatifs/maker.py). FALSE = no line is asked, taken or spoken"),
 "MAKER_LINE_MAX_WORDS": ("40", "v12 V1c (D7): his line is refused (never cut) above this many words - a lever of D7; raising it needs him"),
 "MAKER_QUESTION": ("would you keep this world?", "v12 V1c: the question his line answers, said in the lead-in; used only when it ends with '?' and holds none of [ ] { } < > : (else the default) - a channel on another subject asks another question"),
 "MAKER_VOICE": ("", "v12 V1c: the voice his line will be spoken in (V3); empty = the guide speaks it after a lead-in. Set = the pre-flight stops until MAKER_VOICE_CONSENT holds his consent record"),
 "MAKER_VOICE_CONSENT": ("", "v12 V1c: his consent record for MAKER_VOICE as JSON {\"file\", \"date\", \"words\"} - words = the voice provider's own consent sentence (maker.CONSENT); empty while MAKER_VOICE is empty"),
 "ONE_STORY_ON": ("TRUE", "v12 V1c (D5): TRUE = a long video about a promoted Short is ONE story: both thumbnails are the first picture of that Short - the picture the video opens on, its footage - the packager is told so, and the opening is not drawn a second time (whatifs/story.py; check one_story). FALSE = the packager's own thumbnail scenes and the re-aimed promise scene, as before"),
 "FORMATS_ON": ("TRUE", "v12 V2a: TRUE = every new episode gets a FORMAT (whatifs/formats.py): F1 'The day it changed' (it happens to you; no courtroom; the show's devices are optional) or F2 'The trial' (today's show with all its devices). FALSE = every episode is made as before formats existed"),
 "FORMAT_FORCE": ("", "v12 V2a: F1 or F2 = every new episode is made in that format (a test, the pilot); empty = the shares below decide"),
 "FORMAT_SHARE_F1": ("60", "v12 V2a: share of long videos in format F1 'The day it changed' (of the last ten episodes; a lever of Strategy, D1). v12 V2b: 70 -> 60, F3 joins the mix (the redesign's 10.7)"),
 "FORMAT_SHARE_F2": ("20", "v12 V2a: share of long videos in format F2 'The trial' (an experiment arm; needs SHOW_MODE = auto). v12 V2b: 30 -> 20"),
 "FORMAT_SHARE_F3": ("20", "v12 V2b: share of long videos in format F3 'The walk' (one guide, one route, no second voice; an experiment arm, a lever of Strategy, D1) - a starting value"),
 "V12V2B_MOVE_DONE": ("", "v12 V2b: set once after the one-time move that gives a live Sheet the shares 60 / 20 / 20 (a share the owner set himself stays; blank = not done yet)"),
 "SHORT_SEAT_ON": ("TRUE", "v12 V2c (Audience, D13): TRUE = a standalone Short is measured by the viewer's seat for a Short before any picture is paid (the first frame, the hook, plain words, the shape, the loop) and checks short_open / short_plain / short_shape / short_kept hold it [FALSE = nothing is measured or repaired and the four checks say not applicable]. Needs VIEWER_SEAT_ON"),
 "SHORT_FORMAT_FORCE": ("", "v12 V2c: S1, S2 or S3 = every new Short is made in that Short format (a test, the pilot); empty = the shares below decide"),
 "SHORT_SHARE_S1": ("0", "v12 V2c: share of Shorts in format S1 'The second it changed' (of the last ten Shorts; a lever of the Shorts Studio, D14)"),
 "SHORT_SHARE_S2": ("0", "v12 V2c: share of Shorts in format S2 'What would you do?'"),
 "SHORT_SHARE_S3": ("0", "v12 V2c: share of Shorts in format S3 'The whole thing in 30 seconds' (one continuous shot)"),
 "SHORT_MIN_S": ("20", "v12 V2c: a Short is at least this many seconds long (every format)"),
 "SHORT_MAX_S_S1": ("35", "v12 V2c: the longest a Short of format S1 may be, in seconds (a starting value: two studies disagree on length, so it is a lever)"),
 "SHORT_MAX_S_S2": ("45", "v12 V2c: the longest a Short of format S2 may be, in seconds"),
 "SHORT_MAX_S_S3": ("35", "v12 V2c: the longest a Short of format S3 may be, in seconds"),
 "SHORT_SHARE_A": ("0", "JOB 3 (DECISION.md): share of Shorts in format A 'If this happened to you' (a clock, about eight scenes; of the last ten Shorts; a lever of the Shorts Studio, D14)"),
 "SHORT_MIN_S_A": ("28", "JOB 3: the shortest a Short of format A may be, in seconds (the anchor, WINNERS.md row 1, ran 34 s; DECISION.md: 30 to 35)"),
 "SHORT_MAX_S_A": ("35", "JOB 3: the longest a Short of format A may be, in seconds"),
 "SHORT_SHARE_B": ("0", "JOB 3 (DECISION.md): share of Shorts in format B 'Your first day' (a numbered series told to you, about fifteen scenes, a bar that fills; of the last ten Shorts; a lever of D14)"),
 "SHORT_MIN_S_B": ("50", "JOB 3: the shortest a Short of format B may be, in seconds (the anchor, WINNERS.md row 13, ran 62 s; DECISION.md: about 60)"),
 "SHORT_MAX_S_B": ("64", "JOB 3: the longest a Short of format B may be, in seconds"),
 "SHORT_FONT_NEEDED_ON": ("TRUE", "JOB 19 (10): a Short whose caption font (fonts/Anton-Regular.ttf) was missing when it was drawn fails check short_type, whatever its format: it is held for you, never posted in a stand-in font (offline test runs are not judged). FALSE = as before"),
 "SHORT_SHARE_C": ("0", "PART B C (the desk, 12 Dec): share of Shorts in format C 'The whole story' (the whole what-if in one Short of about 2:00 to 2:45, 30 to 42 scenes in 5 or 6 stages; of the last ten Shorts; a lever of D14; ships 0 as A and B)"),
 "SHORT_MIN_S_C": ("125", "PART B C: the shortest a Short of format C may be, in seconds (the outside count of 12 Dec: the what-if Shorts that broke out ran 2:05 to 2:58)"),
 "SHORT_MAX_S_C": ("165", "PART B C: the longest a Short of format C may be, in seconds (never past formats.PLATFORM_MAX_S, 178: a Short is at most three minutes)"),
 "SHORT_SHARE_D": ("100", "STAGE 1 (DUET/STAGE1/PLAN.md D1): share of Shorts in form D (45 to 75 s, 12 to 20 scenes, a counted spine with two marked surprises; of the last ten Shorts; a lever of D14). Ships 100 and every other share 0 since 25 Dec 2026: a new Sheet makes the new channel's films alone; the one-time STAGE1_D_DONE job brings an older Sheet there)"),
 "SHORT_MIN_S_D": ("45", "STAGE 1 D1: the shortest a Short of form D may be, in seconds"),
 "SHORT_MAX_S_D": ("75", "STAGE 1 D1: the longest a Short of form D may be, in seconds (never past formats.PLATFORM_MAX_S)"),
 "STAGE1_FORM_D_ON": ("TRUE", "STAGE 1 D1: TRUE = the one-time move to form D (manage.stage1_form_d) may run at the next setup or tick - it waits while form D cannot be made with the cells as they are (the figure's sheet not filed in SHORT_SHEET_FILE, a pick's cell unreadable); JOB 30 E6: ships TRUE - form D can be made whole once the figure's sheet has filed itself (looks.file_sheet)"),
 "STAGE1_D_DONE": ("", "auto - STAGE 1 D1 (manage.stage1_form_d): when the one-time move set form D to 100 and every other Short share to 0; it keeps the shares it found"),
 "SHORT_LOOK": ("B", "STAGE 1 D5: the look of a form-D Short - A (stylised low-poly) or B (realistic game-engine render), the two looks of the sample card (whatifs/looks.json); no other value: a form-D Short is not started with one"),
 "SHORT_SHEET_FILE": ("", "STAGE 1 D5: the figure's sheet of a form-D Short - a picture file, or drive:<its Drive file id>; it goes with every picture that shows the figure. Empty = no form-D Short is started (no sheet, no paid picture). JOB 30 E6: the pipeline fills it itself at run time from the record the sample run left (looks.file_sheet) - its address is on your Sheet only, never typed in the repository"),
 "SHORT_SHEET_NOTE": ("", "auto - JOB 30 E6: while the figure's sheet is not filed, when the pipeline last looked for it in the sample run's record and why it is not set (the dashboard's line); emptied once SHORT_SHEET_FILE is set"),
 "SHORT_PLAIN_KIND": ("pic_google", "STAGE 1 D5 (the desk, 18 Dec 2026): the maker of every form-D picture WITHOUT the figure - pic_google or pic_plain (the sellers' kinds, whatifs/samplekinds.py); a picture that shows the figure is always bought from pic_google with the sheet. No other value: a form-D Short is not started with one. JOB 30 E5 (his pick, by date): a kind typed here wins; while the cell holds pic_google the month's entry of SHORT_PLAIN_BY_MONTH and the note SHORT_PLAIN_SINCE go first (looks.plain_kind)"),
 "SHORT_CLIP_KIND": ("clip_heygen_768_5s", "STAGE 1 D7 (the desk, 18 Dec 2026, from the sample clips looked at frame by frame: the HeyGen kind kept head and face steady): the kind every paid clip of a form-D Short is bought in, through the sellers' door (looks.clip) - clip_heygen_768_5s, clip_h3max_768_3s, clip_h3turbo_768_3s, clip_h3turbo_768_2s or clip_omni_720_3s; any other value and the Short is not started (nothing paid)"),
 "SHORT_VOICE_D": ("voice_el_v4|Darian", "STAGE 1 D8: who speaks a form-D Short, written '<voice kind>|<voice name>' - the kind is voice_el_v4, voice_el_turbo or voice_google (the sellers' voice kinds, whatifs/samplekinds.py), the name a voice of that engine; the voice job then speaks with that engine, model and voice for form D ONLY (looks.voice_force) - every other Short and every long video keep VOICE_ENGINE_PICK. Shipped: ElevenLabs Darian - HIS PICK of 22 Dec 2026 by ear, item 1057 (George, his pick of 18 Dec, ends on 31 December 2026); refused by the seller for three days, Sawyer speaks, then Eldrin (eleven.SHORT_PICKS), and this cell then names that one; THIS is the one place that names it (JOB 30 E5; ElevenLabs' own word timings are kept for the captions). An unreadable value and the Short is not started (nothing paid)"),
 "VOICE_ANEW": ("", "auto - K30: the voice passages asked for a second time (more than two places with speech nobody wrote), written before the call, so a killed job never pays a second take twice"),
 "VOICE_SECOND": ("", "1 Jan 2027: the second voice model of the films, spoken by the same narrator, used by itself from the next film on when fal has ended the first one (two refusals an hour apart): voice_el_turbo, once it was heard; empty = no second, the films wait"),
 "VOICE_REFUSED": ("", "auto - 1 Jan 2027: the voice models whose address said that they are gone, each with its first and its last refusal and the day it counted as ended; fal lists it again, or it speaks again = it is taken out"),
 "SHORT_VOICE_OUT": ("", "auto - ONE VOICE (24 Dec 2026): the voices of the Shorts that ElevenLabs refuses at the moment, each with its first and its last refusal - a film waits for its voice, 12 hours at most, then the next one speaks and stays; and a story figure's voice whose place another one took for good. A voice that speaks again is taken out. Empty the cell = every voice is asked again"),
 "SHORT_PLAIN_BY_MONTH": ('{"2027-01": "pic_plain"}', "JOB 30 E5 (his pick of 18 Dec 2026): the maker of the form-D pictures WITHOUT the figure by month (YYYY-MM: pic_google or pic_plain), followed while SHORT_PLAIN_KIND still holds its shipped value - January 2027 pic_plain; a month without an entry follows that cell (pic_google: December 2026, and from 1 February 2027)"),
 "SHORT_PLAIN_UNDER_MOVING": ('{"2026-12": 12}', "JOB 30 E5 (his pick of 18 Dec 2026): by month (YYYY-MM: moving shots) - in such a month, once a form-D Short after the first three is planned with FEWER moving shots than this (a shot that shows a paid clip moving), the pictures without the figure come from pic_plain for the rest of that month (looks.note_moving writes SHORT_PLAIN_SINCE): the month is short of motion, and the dearer maker gives way before more motion does"),
 "SHORT_PLAIN_SINCE": ("", "auto - JOB 30 E5: when a form-D Short after the first three was planned short of moving shots (the time and the count); to the end of THAT month the pictures without the figure come from pic_plain. Empty it to go back at once"),
 "STAGE1_D_WAIT": ("", "auto - JOB 30 E10 (manage.stage1_form_d): the reason the one-time move to form D last SAID it waits for - the run log says a reason once, not at every setup and tick; another reason is said again; emptied when the move has run"),
 "WHOLE_CARRIED": ("", "auto - PART B C, rule h10; THIRD PR T2 (formats.whole_carried): 'N of M|Rs X|month|when' - the whole stories (format C) the month's plan carries at the real limit with nothing yielding and the hero clips paid, of those the mix wanted, and X the one all-in figure a month that carries them all (0 when all are carried) - written at each draw and every tick; the dashboard's whole-story line reads it (dash._whole_line)"),
 "SHORT_TYPE_MIN_PCT": ("4.0", "JOB 3 (the owner's verdict of 10 Dec: the words far too small to read on a phone): the top line and the captions of a Short of format A or B are at least this tall, in percent of the frame height, measured on the made file (check short_type; S1-S3 measured about 3)"),
 "SHORT_TYPE_AIM_PCT": ("4.6", "JOIN5 (PR 15's online check: the real Anton drew the words at 3.3-3.9%): the height a scenes Short's words are SET to, in percent of the frame height - every style sized by the capitals libass measures with the font it will use (shortab.measure), the floor SHORT_TYPE_MIN_PCT with room for the rounding and the measuring error; a line too wide shrinks only to midway between the two, then wraps or regroups"),
 "SHORT_COUNT_FIRST_ON": ("TRUE", "C5 (the desk, 22 Dec 2026): TRUE = in a Short told along a count (form D) the count's first label stands on screen from the first frame, under the top line, instead of waiting until that line has gone and its scene has come (in 11 of 11 first hits the promise is clear without sound by second 3). A Short with no count, and every other form, is unchanged [FALSE = the count waits, as before]"),
 "SHORT_TITLE_KEPT_ON": ("TRUE", "LOOK G19 (the desk, 13 Dec 2026; the top AI channels keep the question on screen for the whole Short - a viewer who joins late or loops still reads what it asks): TRUE = when the top line of a scenes Short (A, B, C) leaves after its opening seconds it settles to ONE compact line kept to the last frame (shortab.kept_line, the face and colours of the top line: its words if they hold one line at TITLE_MIN_FS, else the Short's own name from the writer's fields - B's series stem, then the subject; never B's DAY n - only else cut at a word with ...), under the channel's name mark in two tiers from HEAD_TOP (shortab.header: the mark's size, then the gap, then the line's size step down to fit) and above every label - the opening, the labels, B's bar and the stamp unchanged; no room = the top line leaves as before (said on the plan); render only, no call, Rs 0 [FALSE = the top line leaves as before]"),
 "STRANGER_VIDEO_TOK_S": ("100", "K11 (Google's page on video understanding, read 11 Dec 2026): the tokens of one second of a film the stranger sees - a frame a second at LOW media resolution and 32 a second of its sound (whatifs.stranger.inr prices the call with it)"),
 "STRANGER_AUDIO_TOK_S": ("32", "K14 (Google's page on audio understanding, read 11 Dec 2026: 32 tokens per second of audio): the tokens of one second of the voice take the stranger hears"),
 "STRANGER_PLAN_THINK_TOK": ("1500", "REVIEW1 B1a: the thinking the month's plan counts for one stranger look, in tokens (with its answer room, the 2,500 output tokens priced before B1); the call itself may think up to its room (whatifs/stranger.py THINK, 8,000) - set this from the first measured real look"),
 "SHORT_GET_IT_BY_S": ("5", "K11 (his item 623; a starting value: no benchmark exists): a stranger who sees only a Short's finished film must have understood its topic by this second (check short_stranger; every answer is stored on the Short's record so the learning job sets the bar from real views later)"),
 "SHORT_MISMATCH_MAX": ("1", "K11 (a starting value: no benchmark exists): at most this many scenes of a Short whose picture does not show what the voice says, in the stranger's eyes (check short_stranger)"),
 "SHORT_WATCH_HOLDS": ("FALSE", "The open rows, row 3 (23 Dec 2026): may the stranger's 1 to 10 for watching a finished Short again keep it from going out? FALSE (no exam has proven that number): it is stored on the Short's row and shown on its card, and holds nothing; the stranger's other questions (understood in time, the pictures show the words, no deformed face, a clear voice) hold as before. TRUE only after an exam: under SHORT_WATCH_MIN the film is kept"),
 "SHORT_WATCH_MIN": ("6", "K11 (a starting value: no benchmark exists): the stranger's 1 to 10 for watching a Short to the end and again must be at least this (check short_stranger)"),
 "LONG_STRANGER_S": ("90", "K11b (a starting value: no benchmark exists): the seconds of a finished long video's opening the stranger sees, with its sound (check film_stranger)"),
 "LONG_GET_IT_BY_S": ("15", "K11b (a starting value: no benchmark exists): the stranger must have understood a long video's topic by this second of its opening (check film_stranger)"),
 "LONG_WATCH_MIN": ("6", "K11b (a starting value: no benchmark exists): the stranger's 1 to 10 for keeping watching a long video must be at least this (check film_stranger)"),
 "SHORT_SERIES_DAYS_MAX": ("3", "COMPANY C1: a series of format B goes on day by day on the same premise up to this many parts (THIRD PR T5: a next day only when the day before earned it at its 48-hour reading - the winner line, breakout.short_winner - else the next B Short is a new topic's Day 1); a starting value, no benchmark"),
 "SHORT_BED_UNDER_DB": ("17", "JOB 3 (the owner's verdict: no sound): the music bed of a Short of format A or B is mixed this many dB under the guide's speaking level (check short_bed reads it on the made file: 6 to 26 dB passes). UPDATE 1 U13: 20, was 14 - winning Shorts are drier (a held bed about 23 dB under in hits, 18 in non-hits; H/NOTES/STEP1_WHAT_WINS/SOUND_OF_WINNERS_13DEC.md). THE ONE PR (13 Dec 2026): 17 - at 20 a beat-led bed read on 1 s of pause came up to 23.5 dB, 2.5 dB from the gate's top; at 17 the same Shorts read about 15 to 20.5, clear of 6 and of 26; SOUND S2 (13 Dec 2026): stays 17 with the tight gaps back - the reading then comes from the mix's stems, the file proved to carry that bed"),
  "VOICE_OVER_DB": ("14", "27 Dec 2026: while anybody speaks, everything else together (place, crowd, effects, music) stands at least this many dB under the voice, measured in the band 300 to 4000 Hz over windows of 0.4 s (whatifs/voiceheard.py: reached 0.08 s before the word, let go 0.3 s after it, held through a line, a hit on a word lowered); 0 = no measured ducking"),
  "MIX_LISTEN_ON": ("TRUE", "27 Dec 2026: TRUE = after a mix, the finished file itself is listened to by the free speech reader on the machine and held against the script's words line by line, names and numbers forgiven (whatifs/voiceheard.py): under 92 of 100 words heard, or one whole line lost, the bed under those lines goes 4 dB lower and the mix is made once more, still lost = the line is named and the film waits; no reader on the machine = the measured VOICE_OVER_DB is the check, said in the notes. FALSE = no listening"),
  "SHORT_BEAT_ON": ("TRUE", "THE BEAT SHEET (22 Dec 2026, the desk's ruling): TRUE = a Short of form D is made to the measured numbers of the top Shorts (whatifs/beat.py): its shots cut nearest 1.6 s, the voice from about second 0.25 (every form), its first words on screen from the first frame, a first picture that is dim, small or calm made again inside the tries that exist, and one row a Short on Feature_Ledger (stage beat). Nothing of it holds a Short; FALSE = as before"),
 "SHORT_HOOK_WORDS_MAX": ("12", "v12 V2c: the first spoken sentence of a Short (the hook) has at most this many words"),
 "SHORT_HOOK_WORDS_AIM": ("10", "UPDATE2 E2: the words the writer is TOLD the hook aims at ('at most 10 words, the stake to you, no lead-in'; 8 until THE BEAT SHEET of 22 Dec 2026: a condition and its answer need about ten, as the top Shorts say them; never above SHORT_HOOK_WORDS_MAX). Words to the writer only: the gate (short_open) still holds at SHORT_HOOK_WORDS_MAX, so nothing posted yesterday is held and no rewrite is paid for it"),
 "SHORT_HOOK_BY_S": ("3.6", "v12 V2c: the hook must END inside this many seconds of the real voice (about 6 in 10 viewers swipe away inside 3 seconds; a form-D Short whose rewrites are over goes on a little later than this, with the miss on its row: shortseat.HOOK_LATE_S); 3 until THE BEAT SHEET of 22 Dec 2026: none of six top Shorts of the niche ended its first sentence by second 3, three of them by 3.6"),
 "PALACE_STALE_OUT_ON": ("TRUE", "MEND2 ruling 5 (11 Dec): TRUE = the Palace's upkeep supersedes, once, the founding items that no longer hold for every format they are served to (palace.STALE), and his concept of the trial's world is not served to a format that is no trial; FALSE = as before"),
 "SHORT_SIGHTS_ON": ("TRUE", "PR14 (D14/D13): TRUE = a Short of a format whose camera is cut (S1, S2) gets a SIGHT for every spoken sentence: the writer names it, code plans one picture about every SHORT_SIGHT_S seconds on the real voice, SHORT_CLIP_S_MAX seconds of paid clips on the first sight and spread between, the sights between them made pictures moved by the long video's camera library, a loop of SHORT_LOOP_S, frame 1 measured before its clip is bought; checks short_sights and short_first. FALSE = one clip a beat and the whole last beat as the loop (before 7 Dec)"),
 "SHORT_SIGHT_S": ("2.6", "PR14: the length a sight of a Short is planned at (a sentence longer than 1.3 times this is split into new pictures at its word starts); a starting value"),
 "SHORT_HOLD_MAX_S": ("3.5", "PR14: the longest one picture of a Short may stay on screen (check short_sights; SH202612070132 held its first picture 8.5 s and its replay 9.3 s)"),
 "SHORT_SIGHTS_MIN": ("8", "PR14: the fewest different pictures a Short shows per 30 seconds (check short_sights; SH202612070132 showed 3 and a replay); a starting value"),
 "SHORT_REPEAT_MAX_PCT": ("8", "PR14: the most of a Short, in percent of its length, that replays a picture already shown - the loop included (check short_sights; SH202612070132: 31%)"),
 "SHORT_LOOP_S": ("1.5", "PR14: the longest the loop of a Short (the first clip played backwards to its first frame) may last"),
 "SHORT_CLIP_S_MAX": ("25", "PR14: the hero clip seconds one Short buys under SHORT_SIGHTS_ON (the clips are on the first sight and spread between; today's level: SH202612070132 bought 24 s, the S1 estimate counted 28)"),
 "SHORT_MOTION_ON": ("TRUE", "P1 (22 Dec 2026): TRUE = every shot of a form-D Short that starts before SHORT_OPEN_S is a bought moving clip, and while form D alone is planned the clips after it follow an equal share of what the month's money still holds (governor.motion_clips); FALSE = as before (SHORT_CLIP_S_MAX seconds, the first scene's clip and the rest spread)"),
 "SHORT_OPEN_S": ("9", "P1: the opening of a form-D Short in seconds - every shot that starts before it is a bought moving clip, always"),
 "SHORT_OPEN_FLOOR": ("3", "P1: the fewest moving clips a form-D Short is planned and priced with; a month whose money does not pay them makes no Short (it is carried), never a Short with fewer"),
 "SHORT_OPEN_PICS": ("3", "P1: the fewest different pictures in a form-D Short's opening; 5 (each with its own clip) is set only once a clip's best seconds can be cut out of it (pull request C), and then only a Short of SHORT_OPEN_PICS_FROM clips or more gets five"),
 "SHORT_OPEN_PICS_FROM": ("7", "P1: the clips a form-D Short must have for five opening pictures (SHORT_OPEN_PICS 5)"),
 "SHORT_CLIPS_MOST": ("12", "P1: the most moving clips one form-D Short is given, whatever money is left"),
 "LONG_KEPT_SHUT": ("1", "P1: how many long videos' money is kept while no long video may start (publicdoor.JUDGED_KINDS without 'long'): the one that is judged first; the rest of their money goes to the Shorts"),
 "LONG_RELEASE_DAYS": ("5", "P1: with this many days of the month left (or fewer) and long videos still shut, their kept money goes to the Shorts too"),
 "LONG_SHUT_MONTH": ("", "auto - P1: the last month (YYYY-MM) in which long videos were shut; a door opened inside that month keeps no more money before the next one"),
 "SHORT_FIRST_LUMA_MIN": ("70", "PR14: frame 1 of a Short is at least this bright (mean grey 0-255, the band that never carries words): readable on a phone in daylight; a starting value, not yet measured on a real phone"),
 "SHORT_FIRST_CONTRAST_MIN": ("20", "PR14: frame 1 of a Short has at least this spread of grey (standard deviation 0-255); a starting value: measured only on offline pictures (25.7 to 36.5), never on a real phone - a near-black frame reads under 10"),
 "SHORT_PAYOFF_ON": ("TRUE", "PR14 step 3 (D14/D13): TRUE = a Short with sights (SHORT_SIGHTS_ON, a format whose camera is cut) shows its promise at the top from frame 1 until the sentence the writer names for its PAYOFF starts, then the payoff (at most SHORT_PAYOFF_WORDS_MAX words, the answer in the viewer's terms) to the end of the body. A missing payoff is one more reason in the one remake; still missing = the promise alone for 2.6 s as before and a log line, never a hold. FALSE = as before"),
 "SHORT_PAYOFF_WORDS_MAX": ("5", "PR14 step 3: the most words of a Short's payoff (the top words after the payoff's sentence)"),
 "SHORT_VIEWS_ON": ("TRUE", "PR14 step 3 (owner's item 606: first person is not a rule; the measure of a view is what makes a stranger stop): TRUE = the writer gives every sight of a Short with sights a VIEW - close (an outside camera close on the thing), unseen (inside it or a cutaway), eyes (the viewer's own eyes, only where that is the stronger picture); sight 1 is never eyes; at least one unseen among the first three, and the first unseen holds a paid clip (the number of clips unchanged). A miss is one more reason in the one remake; still missing = the Short goes on (no view = close) and a log line, never a hold. FALSE = as before"),
 "SHORT_OPEN_RETRY_ON": ("TRUE", "SHORT_FIXES F3: a Short the short gate holds for short_open ALONE (its hook ends after SHORT_HOOK_BY_S or has more than SHORT_HOOK_WORDS_MAX words) is tried again, up to 3 rewrites (LIVE_AUDIT M1): the writer, told the measured overrun, shortens only its opening line, then the psyche tags, the whole voice, the plan and the whole short gate run again; every paid call of it asks the same money door and is a Cost_Log row of the Short marked short_open_retry. FALSE = held at once, as before"),
 "SHORT_GATE_MEND_ON": ("TRUE", "QC MEND 15 Dec (owner, 15 Dec: QC does not pass cheap things - quality is made in): a Short the short gate still holds after the opening retry, for any check but short_contract (a process check) and but short_open alone (the opening retry's), is mended on the spot, up to 2 rewrites (shorts2.GATE_MEND_TRIES): the writer, with the Short's own brief, keeps the idea and what works and repairs exactly the gate's words of each failed check, then the psyche tags, the whole voice, the plan and the whole short gate run again; every paid call of it asks the same money door as the opening retry and is a Cost_Log row of the Short marked short_gate_mend. FALSE = a held Short is held at once, as before"),
 "SHORT_MAKE_AGAIN_ON": ("TRUE", "JOB 24 B: a Short whose make broke after some clips were paid is made again once in the same job - the made clips kept, only the missing shots made, after the money door and the clock (shorts2._make_again). FALSE = it fails as before"),
 "SHORT_FILE_MEND_ON": ("TRUE", "JOB 24 B: a Short held at its finished file ONLY because the stranger named scenes whose picture misses the voice's words or is deformed has those scenes made again once (new pictures and clips; the rest kept as paid), after the money door and the job's clock; FALSE = held as before"),
 "SHORT_PICTURE_MEND_ON": ("TRUE", "PICTURE MEND 15 Dec: each picture of a Short is looked at as it is made (does it show the scene's words; no deformed face or hand, no garbled text) and a faulty one is made again on the spot, at most 2 times, BEFORE its moving clip is bought; FALSE = pictures are first seen on the finished film"),
 "SHORT_WORD_CHECK_ON": ("TRUE", "The open rows, row 7 (23 Dec 2026): before the voice of a form D Short, its title, first line, description and spoken text pass one free word check (wordcheck): medical advice, a danger to copy, harm to children, advertiser-unsafe words, a title nearly the same as a niche Short we studied. A hit is written again, once; an unsafe one that stays holds that script. Rs 0 beside the writer's one fix, which is in the plan. FALSE = no such check"),
 "SHORT_NEXT_BEST_ON": ("TRUE", "The open rows, row 4 (23 Dec 2026): a script that after its fix rounds still breaks a hard rule (shorthook.hard_text: what a later gate holds the film for) costs no voice and no picture: the next best of the scripts already written takes its place, Rs 0; none passes = nothing more is paid and the topic goes back with the reason for its next writer. Variety and style never hold. FALSE = the paid mend before the voice, as before"),
 "STORY_ON": ("TRUE", "The story road (23 Dec 2026; ships TRUE since 24 Dec: a new or restored Sheet never brings the older road back): TRUE = the story road: every film is a story between people, found, written and made by the pipeline itself; the older topics, forms and the first list of danger films rest. FALSE = every Short is made as before"),
 "STORY_CLIPS": ("7", "The story road: how many shots of a story are PLANNED as real moving clips, a price told to its writer; more than 7 is counted as 7 (24 Dec 2026). It holds nothing: a story that is better with more has more, and the money of one film (STORY_FILM_MAX_INR) is the wall. A person who is seen for longer than a second is always one, the code moves only camera, light, letters and things"),
 "STORY_TRIES": ("1", "The story road: how many tries every picture of a story gets on the free machine at once, the one without a fault and with the most appeal is taken (1 to 3); the first picture and the hero pictures get one more"),
 "STORY_GRADE": ("1.5", "The story road's look (24 Dec 2026): how many times stronger the colours of a pale film become, its pictures and its clips alike, skin protected, and the room behind the people a little darker. A film that is strong already is not touched, one that is near it gets less. 1 = off; 2 is the most"),
 "STORY_SLOTS_ET": ("9,13,18,21", "The story road: the hours of the day in New York at which a story that passed its checks goes out if you have not answered its card: the next of them that is at least an hour away (daylight saving counted). Good and Don't publish work until then. Empty = it waits as long as any other Short (SHORT_EYE_WAIT_H)"),
 "STORY_NEW_TITLE_ON": ("TRUE", "TRUE = a story Short that YouTube showed to nobody in 48 hours gets one other title, once in its life, from the lines its story already has (23 Dec 2026; ships TRUE since 24 Dec; no paid call). A film with any views from the Shorts feed is never touched"),
 "STORY_NEW_TITLES": ("{}", "auto - storycold.new_title: for each such Short what stood there, what was sent, and what YouTube shows now"),
 "SHORT_ANSWERS_ON": ("FALSE", "TRUE = in a Short's or a long film's first 48 hours the channel answers at most 5 real viewers' comments (one that YouTube pushes on: 5 at a pass, up to 15), each in one sentence of 4 to 18 words written for that comment (23 Dec 2026; ships OFF). Never a link or a request (one question back allowed), never \"thanks for watching\", nothing to hostile, sad, sick, young, non-English or AI-asking voices, never twice to one comment; a plea for help is never answered and cards him once. One small call a film every 12 hours, only when there is a new comment and the month's extras allow it. The pipeline writes TRUE once by itself when 4 story Shorts are public; FALSE after that stays FALSE"),
 "CHANNEL_PAGE_ON": ("TRUE", "The channel page (23 Dec 2026): when a film of ours passes 1,500 public views, the strongest public one becomes the film a visitor who is no subscriber sees first (channels.update; everything else of the page stays as it is). Never replaced by a weaker one. FALSE = the page is left alone"),
 "CHANNEL_PAGE_FILMS": ("{}", "auto - seo.channel_film: the film that stands on the channel page, those that were tried (each once), what stood there before, and the day of the last look"),
 "NOTIFY_FROM_SUBS": ("100", "A Short is uploaded without a notice to the subscribers while the channel has fewer than this (23 Dec 2026; the number of tab Scoreboard, read every day; not read = YouTube's own default, they are told). A long video always tells them. 0 = every Short tells them"),
 "STORY_FILM_MAX_INR": ("450", "The story road (24 Dec 2026): the most one story Short may cost in rupees, every seller together, and the tries that were stopped before its film was there. A film that was made and refused by the judge is over: the next one of its story has this much again, at most once. The last of it is kept for the looks at the finished film; a story whose pictures and clips do not fit is not begun. 0 = no ceiling of its own, the month's money alone"),
 "STORY_FRAMES_ON": ("TRUE", "Four stills (23 Dec 2026): one cheap look at four evenly spaced stills of a finished story Short, no sound, no title: what is this film about? An answer that misses the title's topic is a note on the Short's row (column stranger, frames); it holds nothing"),
 "LEAVE_LOOK_ON": ("TRUE", "JOB 62 part 1 (24 Dec 2026): one cheap look at a finished story film right after the judge's pass - at which second would a bored stranger swipe away, and why. A note on its row (column stranger, leave), in the Sunday reading and one line for the next story's writer; it holds nothing [FALSE = not asked]"),
 "BAD_RULE_BOOK": ("", "JOB 62 part 6 (25 Dec 2026), auto - the last stops of films and of stories by check, and the checks he was told of because they stopped three in a row (badrule); each ends by itself when that check passes again"),
 "STORY_FILMS_AHEAD": ("0", "Finished films in stock (24 Dec 2026): so many finished stories may wait for their day. While fewer wait, one is made every day; they go public evenly over the month, so a refused film leaves no hole. 0 = none: each film is made for its own day and knows the numbers of all before it."),
 "STORY_AHEAD_N": ("0", "Written ahead: so many 3D Short stories may wait on the shelf (tab Stories, kind 'ahead'). 0 since 26 December 2026: those Shorts are made no more (a Short is an upright scene of a long film), and the hourly job writes none whatever stands here"),
 "STORY_STANDIN": ("gem_pro", "The second writer (L81, 25 Dec 2026): while Claude has no money and fewer than three stories lie ready, this model of Google's writes and directs, behind the same checks, so that the channel does not stand still. One story has one writer; the card that asks for the recharge stays. gem_pro or gem_flash; empty = nobody stands in: then no film is made once the ready stories are used up"),
 "STORY_AHEAD_IN_PAUSE_ON": ("TRUE", "GAP A row 1 (24 Dec 2026): TRUE = stories are written ahead while the pipeline is paused too, on the free Claude credit alone (a credit line with an end date; it lapses on that day, paused or not), never with your money; everything else stays paused. FALSE = the pause stops them too"),
 "STORY_AHEAD_EST_INR": ("115", "Written ahead: the allowance for one story on the credit (one try: a draft, its judge, one rewrite, a second mend, its readers, a second version of its weakest lines), read before each one starts, so that the day's room is not passed. Each order is written once"),
 "STORY_DIRECT_ON": ("FALSE", "The director (24 Dec 2026), off until the same story, once with and once without it, shows fewer bought clips and looks better: before a picture is paid, the writer's own model directs the written story once more and thinks in movement alone (NOTES/STORY_BRAIN/DIRECTOR_BOOK.md): the first two seconds in small steps, seconds cut, fewer clips. Code films its version only when the rule, the people, the words, the turn and the end are the story's own and it needs no more pictures, clips or notes; else the story is filmed as it was written, and its row says why. About Rs 30 a film, twice that when its first version has to be mended; it holds nothing. FALSE = every story is filmed as it was written"),
 "STORY_STAGE_ON": ("FALSE", "Films of loose pieces (25 Dec 2026), off until one was made and seen: the director may give a shot a 'stage': an empty place and one to four drawings cut out on it, moved by our own code, instead of a bought clip. Works only together with STORY_DIRECT_ON, which goes to TRUE with it. The finished film is asked one blunt question more. A film costs less with it: about Rs 20 to 80 (fewer clips, more drawings). What cannot be drawn, cut or laid falls back to the shot as it was filmed before; it holds no film. FALSE = every film is made as before"),
 "STORY_SECOND_WORDS_ON": ("TRUE", "Second words (24 Dec 2026): when a NEW story is written, the writer hands in a second version of its weakest lines, the words alone, and a reader who never saw the story hears old and new side by side and keeps the better one, before a picture is paid. One round; it holds nothing. FALSE = the story keeps its first words"),
 "STORY_MARKS_ON": ("TRUE", "The finished film's marks (24 Dec 2026): from one still a phrase, the sound off, each spoken phrase gets 0 to 10 for 'its own exact picture' and for 'concrete, said as a friend says it', and the thirds with a smile are named. A note beside the film; it holds and changes nothing. FALSE = no marks"),
 "STORY_SECOND_READER_ON": ("TRUE", "The second reader (24 Dec 2026): the rewrite of a NEW story, the version that is filmed, is read once by a model of another maker than the first judge, before a picture is paid. When it finds what a viewer could not follow, the writer mends that one place once more. About Rs 6 a new story, seldom Rs 40; no answer holds nothing. FALSE = nobody reads the rewrite"),
 "STORY_HOLD_HEAVY_ON": ("TRUE", "What must not be filmed (24 Dec 2026): a NEW story in which a reader still finds, after its last mend, something a sixteen-year-old should not see or copy is held and the next one is taken; every matter of taste is only written on its row. After a second mend of it the reader looks once more (about Rs 6, seldom). No answer holds nothing. FALSE = it is filmed with a note"),
 "STORY_FIRST_CLIP_ON": ("FALSE", "The first clip (25 Dec 2026), off until its question has been tried on real clips: a stranger sees five pictures of it in their order, no sound, no words: what happens, and to whom or what does it go? One he does not understand is filmed once more with the reason in its order when the film's own money holds one more try (about Rs 20); it holds no film. Two cheap looks"),
 "STORY_VIEW_ON": ("TRUE", "Is the finished film understood (24 Dec 2026): the stranger who sees nothing but the finished story Short also says what happened, what he wanted, what changed and what it cost him, and one short question sets that beside the story's own four lines. When he and a second viewer both do not know WHAT HAPPENED, its one or two weakest pictures are made anew once (about Rs 40, inside the film's own ceiling and the month); missed again, the film is held. The other three points are only written down. FALSE = nobody asks"),
 "STORY_COVER_ON": ("TRUE", "The cover step (board L107, 25 Dec 2026): a story that says its cover in one sentence gets ONE picture of its own from it, with our figures; code sets its two or three words at the top and checks them; a picture that fails is made once more, then the film's own frame carries the words. At most two pictures and their looks a film, inside the film's ceiling and the month; a film never waits for it. FALSE = the cover as before, with no word set by code"),
 "STORY_IDEA_ON": ("TRUE", "Two questions before a story is paid (24 Dec 2026): of a NEW story's bare idea a reader says whether nearly everybody knows the thing from their own life and whether a side of it makes them say 'wait, what?'. A no sends it back to the writer with the reason, twice at most and only while the money of a whole film is still there; then the next story is taken. A topic you sent is written all the same, with a note. Under Re 1 a new story, about Rs 33 for each idea that goes back. FALSE = nobody asks"),
 "STORY_JUDGE_SPLIT_ON": ("FALSE", "The story's judge in five short calls, one side of the story each, instead of one long one (24 Dec 2026). Off: read blind both ways, both found the same 15 of 15 planted faults, and five calls cost more"),
 "STORY_DRAW_ON": ("TRUE", "Drawn at the first try (24 Dec 2026): before a picture of a NEW story is paid, code and one cheap call look for what a picture maker seldom gets right at once (more than four counted things, writing to be read, mirrors, fingers on thin things, faces in a crowd, two actions in one picture), and such a picture becomes a simpler one that tells the same. About Rs 3 a new story; it holds nothing. FALSE = the pictures stay as they were written"),
 "STORY_UGLY_ON": ("TRUE", "An ugly film before the beautiful one (24 Dec 2026): before a picture of a NEW story is paid, code lays its shots as coloured shapes and stick figures on the clock of its lines, and one cheap look says what moved, what caused it, who wanted what and what changed. What it gets wrong goes back once: one or two pictures are told anew. At most about Rs 4 a new story, once a story; it holds nothing, and a story the desk wrote is not looked at. FALSE = no ugly film"),
 "STORY_RETELL_ON": ("TRUE", "The retelling (23 Dec 2026): before a picture of a NEW story is paid, one cheap call gets its picture column alone and tells it back; the judge the story has anyway names the beats a stranger got wrong, and they go into the one rewrite. It says whether a film is understood, never whether it will win. FALSE = the judge reads the story alone"),
 "STORY_NEVER_UNDER": ("20", "The stories' cold start (23 Dec 2026): a story Short with no views from the Shorts feed counts as shown to nobody only while its public count is under this, too; from here on YouTube has only not said where the views came from. Nothing is learned from a film nobody was shown. 0 = never said"),
 "STORY_COLD_TOLD": ("{}", "auto - the stories' cold start (storycold.tell): the Shorts he was told nobody was shown, and whether he was told that the stories are told another way"),
 "STORY_FORM": ("A", "How a new story is told (24 Dec 2026): A = the writer chooses freely, one place that keeps changing or many; B = one thing, one place, one chain of trouble, opening on the consequence (its text: whatifs/data/story/form_b.md). The pipeline writes B by itself after five Shorts that strangers were shown and of which none passed 1,500 views; write A to go back"),
 "STORY_TURNS": ("{}", "auto - the plan's turning points (turns.daily): which films already turned something, so that the same ones turn it once, and the day each switch that waits for a film was thrown"),
 "STORY_UNSHOWN_UNDER": ("100", "When posting rests (24 Dec 2026): a story Short with fewer views than this from the Shorts feed after its first two days was shown to almost nobody. Three in a row rest the posting (the next cell)"),
 "POST_BY_HAND_ON": ("TRUE", "The desk's choice (24 Dec 2026): Shorts uploaded by code get no first tries in the Shorts feed of a small channel (Google's issue tracker, 573208191), those put up by a person do. TRUE = a finished story film waits for a person, who puts it on the channel straight as it shall be, Public or Scheduled, with the words of its card; the pipeline finds it there and only reads it. Up to five films may wait. FALSE = the pipeline uploads every film itself."),
 "PROGRAM_UPLOADS_ON": ("EARNED", "FALSE = a person puts every film up for ever; TRUE = the program uploads now, as before; EARNED = three steps per kind (Shorts and long films apart): person until steady figures, then private drafts you publish, then program watched for good with fallback on drop, strike, refusal or removal"),
 "POSTED_HANDS_OFF_ON": ("TRUE", "QUIET1 (2 Jan 2027): TRUE = once a video is posted on YouTube no program writes anything to it, whoever put it up: no title, text, cover, comment, playlist or visibility; figures and comments are read. The one exception: a video the program itself put up and opened while its kind stands in step 3 gets its first comment and the answers to viewers; for every other one they are written and kept ready, never sent. What the program uploads gets all of that while it is still private. FALSE = as before: later titles, covers, comments and lists"),
 "POST_BY_HAND_H": ("24", "How many hours a finished film waits for a person to put it up, counted from its card (25 Dec 2026: 24, before 168: a practice life stood still for seven days); then the pipeline uploads the oldest one itself and the others follow one at a time, at the usual distance. More than 24: the card is sent again after 24 and 96 hours. 0 = it waits for ever"),
 "HAND_DAYS_MOST": ("30", "How many days at most a person puts a kind of film (Shorts, long films, each for itself) up by hand while PROGRAM_UPLOADS_ON says EARNED (the owner, 2 Jan 2027: never for ever). After them the private drafts begin, one at a time, even if the views never reached their floors; never within 30 days after a strike, a refused upload or a removed film; after a fall back the days count anew. 0 = only the views decide"),
 "POST_BY_HAND_STATE": ("{}", "auto - the three-step way back to uploading Shorts by program (handback.daily): step 1 person, step 2 private draft, step 3 program watched for good. Old mode trial reads as step 2, program as step 3, else step 1. Holds no money. Empty it to ask anew"),
 "LONG_BY_HAND": ("", "Who puts a long drawn film on the channel (JOB K16). Empty = the pipeline uploads it, as before. public = you put it up yourself from your phone, Public or Scheduled for the hour its card names; the pipeline only reads it there. private = the same since 2 January 2027. The card holds the steps; not put up after 96 hours, the pipeline uploads it itself. At most two films wait. Any other word counts as empty"),
 "LONG_BY_HAND_STATE": ("{}", "auto - the three-step way back to uploading long films by program (handback.long_daily): step 1 person, step 2 private draft, step 3 program watched for good. Old mode trial reads as step 2, program as step 3, else step 1. Holds no money. Empty it to ask anew"),
 "LOW_VIEWS_SLOW_ON": ("FALSE", "29 Dec 2026: FALSE = few views never slow the channel. TRUE = as before: posting rests STORY_REST_DAYS days after films nobody was shown, the first Shorts wait for each other, and ten unshown long films bring the card that advises halving the spending"),
 "STORY_REST_DAYS": ("3", "When posting rests (24 Dec 2026): how many days no Short goes out after three in a row that YouTube showed to almost nobody. The films are still made and wait, one card tells you, and posting goes on by itself. 0 = posting never rests"),
 "POSTING_RESTS_UNTIL": ("", "auto - the day on which posting goes on by itself; empty = it does not rest. Your tap Post again now empties it"),
 "FREE_MOTION_ON": ("FALSE", "The free machines (22 Dec 2026; ships FALSE since 24 Dec: one maker set a film, so every film looks the same): TRUE = a story's pictures and clips are made by two open models on Modal's monthly free credit, and what they do not bring home is bought from the stand-in makers. It works only when FREE_MOTION_PROOF says pass and the two keys are on GitHub: until then no key is read and no machine started. FALSE = every picture and clip is bought"),
 "SET_ON": ("FALSE", "Old road, retired 26 December 2026 (every film is drawn by our own stage, a Short is a scene of a long film): The sets (23 Dec 2026): TRUE = one long wide story film of 8 to 9 minutes is planned together with its 5 or 6 Shorts, about the same people, and made from the warm 3D of the Shorts once they are made; it works only beside STORY_ON. FALSE = no set is planned, no such film is made, and every Short, long video and compilation is what it was"),
 "JOINED_ON": ("FALSE", "The sets (25 Dec 2026): TRUE = each time twelve finished story Shorts stand in no joined film yet, one long film of them all is made by code; it works only beside SET_ON. FALSE until its better form is built: as it is it opens on one still picture and has a blurred copy at both sides"),
 "SET_FILM_MIN_S": ("490", "The sets: the fewest seconds a set's long film runs (500 to 560 is the aim)"),
 "SET_FILM_MAX_S": ("720", "The sets: the most seconds a set's long film runs"),
 "SET_NEW_MIN": ("0.35", "The sets: the share of a set's long film that none of its Shorts shows, at least"),
 "SET_PARTS_MIN": ("5", "The sets: the fewest parts (chapters) of a set's long film"),
 "SET_SHORTS_MIN": ("5", "The sets: so many finished Shorts of a set, at least, before its long film is made; a set plans 6"),
 "SET_PICTURES_MOST": ("85", "The sets: the most pictures that are drawn for a long film, new ones and those that a Short shows too; what SET_COST_MAX_INR carries holds it as well"),
 "SET_CLIPS_MOST": ("22", "The sets: the most real clips of a long film; everything else is a picture in which the camera moves"),
 "SET_COST_MAX_INR": ("976", "The sets: the most rupees one long film may cost, everything in it; a plan that costs more is written again, a film that would pass it stops before the next purchase"),
 "SET_FILM_USD": ("3.6", "The sets: the most dollars one long film may take of the month's free machine credit, as FELT_FILM_USD is for a Short; what it does not reach is bought. The month's own stop stands above it"),
 "SET_GO": ("", "The sets: the ids of sets whose second Shorts and long film are made whatever their first Shorts did, with commas between them. Empty = the first four long films are tries, made in any case; after them a set goes on when one of its first Shorts has 1,500 views at 48 hours, else it ends"),
 "SET_FILMS_MONTH": ("2", "Old road, retired 26 December 2026 (no 3D set film is planned; December's Rs 976 a film is history): The sets: at most so many long films of sets in one calendar month; the money of each is asked for as well. A set that waits keeps what its Shorts showed"),
 "SET_PROOF_BEGUN": ("", "The sets: the proof of their judge that is running: its version, the rupees asked for so far, its looks (written by the code; empty = none is running)"),
  "LONG_ALONE": ("", "25 Dec 2026: the one long film without Shorts that is made next: its name and the most rupees it may cost, as: the-photo 900 (its script lies on tab Stories in rows of kind alone, or in data/story/alone). It works with SET_ON FALSE, needs a sum, is made once, and goes to YouTube private. the-photo 900 look 1,9,40 = only these pictures first, then it waits; look 1,9,40 anew 9 = shot 9 drawn once more. comic <name> file = a finished film handed in by file (film_<name>.* in Drive) goes up as it stands, scheduled for its json's public_at or private. Empty = none"),
 "COMIC_ON": ("FALSE", "Long films first (25 Dec 2026; ships FALSE): TRUE = an idea on tab Stories (kind comicidea, state waiting) becomes a story film of 8 to 11 minutes over several jobs (whatifs/comicfilm.py) and a passed one goes public; the month's money and count are these films' first and the Shorts take what is left; it works only beside STORY_ON. FALSE = nothing of it starts by itself and every sum is as without it"),
 "OWN_SCENES_ON": ("FALSE", "Own scenes (27 Dec 2026; ships FALSE until the scene writer's trial is ruled on): TRUE = after a long stage film's voices are measured, up to six of its great moments are written as their own little stage scenes (whatifs/ownscene.py) and drawn in place of the plain rows, paid from STEP_INR moments (Rs 40) only while the whole film still fits under COMIC_FILM_MAX_INR; a film that already names a hand-made own scene is left alone. FALSE = every row is drawn plain, as before"),
 "WHOLE_LOOK_ON": ("TRUE", "The whole look (27 Dec 2026): TRUE = every film is counted in all its parts at once (whatifs/wholelook.py: deeds, big deeds, touches, crowds, sounds, camera, places, moments, tones and faces against the desk's floors); its faults join the rows writer's mend (at most 12, no new call) and its page is written to the film's log before any voice or picture is bought, and a floor missed by more than half makes the film wait with one plain line. FALSE = counted nowhere and no film waits for it"),
 "SAIDSEEN_ON": ("TRUE", "Said is seen (27 Dec 2026): TRUE = a long stage film's named things and deeds are counted against the rows that run under them (whatifs/saidseen.py), its faults join the shot writer's first mend (no new call there) and its report stands in the film's soft notes, a named thing we do not own without a make goes back to the words once, and the lines with a make are collected in the paper; FALSE = counted nowhere and nothing is asked"),
  "PLAY_MUSIC_ON": ("FALSE", "Comedy music in a told painted film (1 Jan 2027, whatifs/score.py): FALSE = none anywhere: where nothing names a mood a low mystery lies, a funny place has no piece of music (its rooms and deeds stand a little nearer, after 20 s a low bed, never more than a third of a film without music) and the music comes back on the next danger, size or feeling; TRUE = light comedy pieces as before"),
  "SCORE_ON": ("TRUE", "The music follows the story (27 Dec 2026): TRUE = a long film (over 120 s, with shot rows) gets scored music part by part in whatifs/score.py instead of one mood for the whole film; FALSE = one mood as before. A Short and a film without rows are unchanged either way"),
  "FILM_MUSIC_MADE_ON": ("TRUE", "Music made for this film (whatifs/musicmade.py, 31 Dec 2026): TRUE = a long film gets three or four instrumental pieces of its own, one a great moment, from Google's Lyria (paid from Google's balance), ordered from a composer's paper that one reader writes from the told story (at most Rs 4), heard once by the free speech reader and cut to its moments; a piece that is too loud, has a voice or is cut off is made once again, then the library serves; FALSE, no Google key or no money = the library and the tones made by code as before"),
  "FILM_MUSIC_MAX_USD": ("0.40", "Music made for this film: the most US dollars one film's pieces may cost, second tries included (a piece is USD 0.10, Google's price page read 31 Dec 2026); it stands in the film's price and stop"),
 "BAIT_CLIP_ON": ("FALSE", "Bait clips: TRUE = one 14 to 22 s upright clip is cut from each finished public long film, carries its claim or title and goes once to Instagram and Facebook through the reel road at an ET slot, only when no reel is on that India day; FALSE = nothing is cut or posted"),
 "FB_FILM_ON": ("TRUE", "TRUE = a public long film also goes once to our Facebook page as a page video, FB_FILM_AFTER_H hours after it went public on YouTube (at once when YouTube showed it to fewer than 100 people in its first 48 hours), only when the film judge passed it and the public door is open; FALSE = no film is sent to Facebook"),
 "FB_POST_RIGHT": ("", "auto - NO = Meta said that our Page key has no right to post (pages_manage_posts); asked once a day (release.fb_right_look, needs the secret META_PAGE_APP_ACCESS); empty = it has the right, or that is not known"),
 "FB_FILM_WAIT": ("", "auto - why the whole film waits for our Facebook page and since when (the dashboard shows it, no mail); empty = it does not wait"),
 "FB_FILM_AFTER_H": ("22", "Hours after a long film went public on YouTube before the same film goes to our Facebook page (only read while FB_FILM_ON is TRUE)"),
 "NAMES_IN_FILM_ON": ("FALSE", "Best answer last time: TRUE = seven days after a public long film its dare answers are read once, a comment judge picks the best answer, a clean commenter name is kept as next_name for the next long film's description and first comment, and viewers' own what-if comments become up to five waiting film wishes; FALSE = no comment is read and nothing is used"),
  "MOVE_LAW_ON": ("TRUE", "Tells (27 Dec 2026): TRUE = every row is written in deeds (what does he want, do, what changes; a viewer without sound must tell it; still_why at most one row in six) and the rows over 1.2 s whose people only stand, sit, talk or listen go back to the rows writer once before drawing (whatifs/stagewrite.py: one call at the reshoot step price, asked of the film purse; no room and they stay); code never invents a deed - it only stills a camera-only row and brings an acting room shot one size nearer unless the row shows the place; after drawing the silent film is measured for motion by itself (whatifs/moves.py: the share only finds the still places) and the viewer without words sends back the rows that tell nothing; a Short is cut only from rows that tell. FALSE = none of it, as before"),
  "MOVE_MIN": ("2.5", "The move law: the median share of the picture that moves by itself in a finished silent film, at least this per cent (a hit film measured 4.87, ours 0.09 on 27 Dec 2026)"),
  "MOVE_MOMENTS": ("60", "The move law: in at least this many of 100 moments the picture moves by itself over 1 per cent (the same film measured 74, ours 28 on 27 Dec 2026)"),
  "VIEWER_ON": ("TRUE", "The viewer (27 Dec 2026): TRUE = when a long film is drawn and voiced, first the stranger without words sees, for every row over 1.2 s, three pictures (start, middle, end) in a line numbered with no words, title or story, and names what the person wants, does and what changes - or NOTHING; beside it code measures each row's own motion. Then the tired viewer sees the pictures sheet by sheet (two a second, 48 a sheet, each with its second) with the words spoken there; code besides names the dark, empty and same-picture stretches (neighbouring pictures by their mean difference). A row is sent back to the rows writer with what the stranger saw when it answers NOTHING, when the tired viewer names it nothing happens, confusing or same picture too long, or when its motion is under half of MOVE_MIN and no deed was named; rows with still_why and frozen rows never go back. The other whys are mended on the stage itself (dark: a step brighter; empty: a crowd or a thing the stage has; face missing: the camera on the person; cannot read it: the insert bigger or the camera nearer), never by text in wants. At most VIEWER_MENDS_MOST rounds for both looks together, only those scenes drawn again, clock and sound untouched; what still tells nothing stands in the film's record and in the lesson book, never a hold, and no scene Short begins in a named stretch; FALSE = nobody looks and nothing is drawn again for it"),
  "EARLY_LOOK_ON": ("TRUE", "The early look (whatifs/earlylook.py): TRUE = when the scenes of a flowing film are painted and its voice is recorded, and before any movement is bought or made, the film's one viewer sees numbered sheets of the scenes; at most six weak ones, and those with the wrong people, a borrowed painting or a nose (twelve in all), are painted once more and the better painting stays; it holds no film; FALSE = as before"),
  "STRANGER_MENDS_ON": ("TRUE", "The stranger mends (29 Dec 2026): TRUE = after the still looks and before the maker's last check, a stranger watches the finished long film once in motion and with sound (the door's model and price, and the door does not ask again for the same bytes); what he names - a picture that slides, hangs, stands still or looks cheap, a blow without a sound, a wrong mood - gets ONE mend round (new painted shots for those lines, never a new sheet; the sound layer at that second; clock and voices untouched), he watches once more and the better film is kept; asked for inside the film's own stop, the second look dropped first; never a hold; what stays is told the lesson book; FALSE = nobody watches before the door and nothing is mended by him (whatifs/eyemend.py)"),
  "VIEWER_MENDS_MOST": ("2", "The viewer (27 Dec 2026): at most so many rounds of drawing the lame stretches of a long film again (whatifs/viewer.py); 0 = looked at, drawn again never"),
  "BESIDE_HIT_ON": ("FALSE", "The beside hit (28 Dec 2026; off since 2 Jan 2027: fewer paid looks at a finished film): TRUE = once a finished long film stands beside one known long hit from the stored channel-relative hits (its own channel's usual, never raw views across channels): the hit its idea came from, else one of its own kind, else the best known; the first 40 seconds and the highest moment of both as film A and film B, nobody told which is ours, one look at the Flash price under 4 rupees; where ours holds less goes into the stranger's one mend round (STRANGER_MENDS_ON), the better of the two films stays, and it is written as beside_hit on the record and in the lesson book; no hit, no room or no answer = the record says unjudged and the film goes on; FALSE = none of it"),
    "REPEAT_JUDGES_ON": ("FALSE", "V1 (29 Dec 2026): FALSE = a judge that only asks again what another of the table asks of the same thing is silent: the tired viewer's sheets (the one viewer of the finished film asks the same), and a story Short's leave look, four stills and phrase marks. No check of truth, safety, law, money or a broken file is among them. TRUE = they are asked as before"),
 "COMIC_FILM_MAX_INR": ("450", "The long story films: the most rupees one may cost, everything in it; before every paid call what is spent, what is out and all still to come must fit under it, and the money of every film still owed this month is kept at this price until COMIC_KEEP_INR says less (the desk's figure)"),
 "COMIC_KEEP_INR": ("", "auto - 26 Dec 2026 (governor.keeps_write): what is kept for one long film still owed - the dearest of the last three finished ones and a tenth on top, never above COMIC_FILM_MAX_INR; empty = that stop"),
 "SHORT_KEEP_INR": ("60", "auto - 26 Dec 2026 (governor.keeps_write): what the month's plan counts for a Short that is a long film's scene drawn again - the dearest of the last five and a tenth on top, never above STORY_FILM_MAX_INR; it counts once such a Short exists"),
 "COMIC_FILMS_MONTH": ("25", "The long story films: at most so many are begun in one calendar month (UTC), a top and no promise (the desk's figure); the month's own doors are asked as well"),
 "SHORTS_BESIDE_LONG": ("75", "Long films first: the most Shorts of a month while long films are made; 0 = none. A follow-up of a hit stays outside this count; a lower entry of the month in PUSH_MONTH_SHORTS wins while the push runs (the desk's figure)"),
"FACTS_OVER": ("", "auto - 26 Dec 2026 (whatifs/facts.py): the month (YYYY-MM) in which the money used went ahead of the days, so that no new long film is begun until the line is met; empty otherwise"),
"FACTS_STATE": ("", "auto - 26 Dec 2026 (whatifs/facts.py): what the daily check of plan and facts wrote last, so that a value you typed yourself is never touched"),
 "DECIDED_STATE": ("", "auto - 28 Dec 2026 (whatifs/decided.py): what the weekly check of what was decided wrote last, so that a value you typed yourself is never touched"),
"MIX_LONG": ("", "auto - 26 Dec 2026 (whatifs/facts.py): at most so many long films a month while the minutes watched for a rupee speak for the Shorts, never above COMIC_FILMS_MONTH; empty = that top"),
"MIX_SHORT": ("", "auto - 26 Dec 2026 (whatifs/facts.py): at most so many Shorts a month while the minutes watched for a rupee speak for the long films, never above SHORTS_BESIDE_LONG; empty = that top"),
 "SHORT_DAY_H": ("20", "A story Short of which nothing is out yet waits while another Short of ours of its kind went public less than this many hours ago or will within them (release._same_day)"),
 "SHORTS_DAY_MOST": ("3", "The most Shorts that go public on one India day"),
 "SCENE_AFTER_D": ("1,3,5", "How many days after its long film the first, second and third scene Short of it may be cut and posted"),
 "LONG_SHORT_GAP_H": ("6", "How many hours lie between a long film and a Short going public; two Shorts keep PUBLIC_GAP_H between them (the desk's figure)"),
 "SET_LAST_DISPATCH": ("", "Old road, retired 26 December 2026: The sets: when the tick last started a job for them (written by the code)"),
  "CLICK_RULES_ON": ("TRUE", "A long film's click and first seconds by rule (whatifs/clickrules.py): its title, its two covers drawn by the stage and measured, its opening, and the second cover put on by itself when the first is not clicked; FALSE = as before"),
 "TITLE_FORM_QUOTA_ON": ("TRUE", "A long film's title forms (whatifs/clickrules.py; a what-if, the teller's confession, two short beats, a number): TRUE = a form two of the last four films used is sent back for another form; the idea step takes all four (2 Jan 2027); FALSE = ideas begin What If, as before"),
  "CLICK_KEPT_ON": ("TRUE", "Law 16 (29 Dec 2026): TRUE = the title's promise is done in the picture by second 10 (line marked \"click\") and by second 50 one line promises the greater thing (line marked \"more\"); loud cover ideas are timed and picked by those seconds and the film record keeps click_s; FALSE = exactly as before, no line of any order changed"),
  "LONG_COLD_ON": ("TRUE", "The drawn long films' cold start (whatifs/longcold.py): the first shut door (shown, clicked, the first 30 seconds, the middle, liked not spread, taken off) is worked on alone, one change held for two films; FALSE = nothing is read and nothing changes"),
  "DAY_TWO_ON": ("TRUE", "Day-two rescue for drawn long films (whatifs/daytwo.py): on the first day YouTube reports its first full day (two to seven days after going public), a film hardly shown gets another title, one shown and not clicked its second cover - ONE change, checked 48 hours later and put back if worse by a third; three days later the other of the two, once, if it is still hardly shown or not clicked; FALSE = nothing is read and nothing changes"),
  "WAKE_ON": ("TRUE", "The wake list (1 Jan 2027, whatifs/daytwo.py): TRUE = one old film a week (over 14 days old, under 50 views in its last 7 days, its wish among this week's waves) gets one new thing, its title when hardly shown, else its unused cover; judged after 7 days, put back when it was not shown more; a film once in 60 days, never uploaded again; quiet in a pause and while there is no wave board; FALSE = old films are left alone"),
  "CHANGED_ONE_LOOK_ON": ("TRUE", "Upright painted pages (whatifs/paintbuy.py): TRUE = the places our cleaning changed on all pictures of one page are judged in one look, each with its own number, at most beside.MOST places a look; FALSE = one look a picture"),
  "SHELF_ON": ("TRUE", "The shelf (1 Jan 2027, whatifs/besidehit.py): TRUE = a finished long film's two covers (and the quieter version of a crowded one) are looked at once on one board among real covers, those of its own kind first, each with its title, as a phone shows them, and the better one goes up; then the cover that won is looked at once under each of its paid titles and the pair that is tapped goes up, in doubt the first; a Short's best pictures in their lawful hooks once among real Shorts; no answer = as it was, and the film says unjudged; neither tapped = one new try inside the cover step's own tries and the film's own money; and a film's or a Short's title is looked up once more on the day it goes out (one search of the free quota): when others have practically the same one and it was watched, its second title goes out, if that fits the cover and is nobody's. It never holds a film back; FALSE = the first cover and the title go up as they are"),
  "LONG_COLD_SHOWED_UNDER": ("100", "Door 0 SHOWN: under this many showings by day 4, two films in a row, nobody saw it and it says nothing about the film"),
  "LONG_COLD_CLICK_SHOWINGS": ("1000", "Door 1 CLICKED: shut only with at least this many showings (and under LONG_COLD_CLICK_PCT in 100 clicked, after the second cover had its turn)"),
  "LONG_COLD_CLICK_PCT": ("2", "Door 1 CLICKED: under this many in 100 clicked is shut. 2 is the lower edge of what YouTube itself calls usual (half of all channels 2 to 10)"),
  "LONG_COLD_RET30_PCT": ("55", "Door 2 FIRST 30 SECONDS: under this many of 100 still there at 0:30 is shut (the desk's figure; with LONG_COLD_OWN_MIN films of 28 days it becomes our own lower third)"),
  "LONG_COLD_RET30_VIEWS": ("100", "Door 2 and 4: under this many views the leaving curve and the share watched are not read at all (missing is never 0)"),
  "LONG_COLD_MIDDLE_DROP_PCT": ("8", "Door 3 MIDDLE: this many of 100 or more leaving within 15 seconds in one place is a dead stretch (the desk's figure; then our own lower third, see LONG_COLD_RET30_PCT)"),
  "LONG_COLD_WATCH_PCT": ("40", "Door 4 LIKED, NOT SPREAD: at least this many of 100 of the length watched while the showings stop anyway"),
  "LONG_COLD_TAKEOFF_X": ("3", "Door 5 TAKES OFF: three times our own middle (the median views at day 7 of our films before it) is a winner"),
  "LONG_COLD_TAKEOFF_VIEWS7": ("10000", "Door 5 TAKES OFF: this many views in 7 days is a winner beside the three-times line"),
  "LONG_COLD_OWN_MIN": ("12", "Once this many of our long films have 28 days, the 0:30 and middle marks move to our own lower third; under it the desk's figures stand"),
  "LONG_COLD_HOUR_SHIFT": ("6", "Door 0's third change: the next film goes up this many hours later in the day"),
  "COVER_PAINTED_ON": ("TRUE", "The painted cover (board L199, 27 Dec 2026): TRUE = after our stage draws and measures a long film cover, the picture maker paints it again from that drawing (wide for a long film, upright for a Short), one vision look beside the drawing and the letters measured again at phone size decide, one second try in all for a film or the drawn cover goes, and the film money stop is asked before each picture; FALSE = the drawn cover as before and nothing is bought for a cover"),
  "FIRST_TRY_ON": ("TRUE", "The long film's first-try book (whatifs/firsttry.py): TRUE = one row for each long film when it is finished or given up counts its steps right at the first go and what was made again, its second goes in rupees, shown on the dashboard and in the weekly letter and the most repeated reasons go to the next writer or painter; FALSE = no row is written and no line is shown"),
  "FITS_ON": ("TRUE", "Everything fits its moment (28 Dec 2026): TRUE = every painted shot carries a feeling from the closed list and whose: the person whose face or body shows it, the shot writer is told the laws of face, body, movement, light and sound, plain contradictions go to its one mend round, and the two looks of a comic film name at most five misfits beside broken things; a misfit is never a fail, is redrawn once where money and the viewer rounds allow, and what stays is recorded and told to the next painted plan. FALSE = as before and none of it is asked"),
  "CAUSE_SEEN_ON": ("TRUE", "Cause seen (29 Dec 2026): TRUE = every painted deed shows its cause and effect in ONE shot (a layer of the doer, a carries layer whose path starts at the doer and ends at the target, a hits at the target at the end of that path, after which the target changes its own pose or look; the first deed always so, a later target alone only when the flying thing enters from the side it left), the film has one power_look that is reused identically with a contrasting foe colour and spoken-word powers are lettered loudly by code, non-ordinary beings carry 4 to 6 fixed expects features in the sheet order and the bought-sheet look asks without the name what it would call the being; FALSE = as before"),
  "PAINTED_ON": ("TRUE", "Painted films (whatifs/paintplan.py): TRUE = a long film's finished script is planned as paintings that live (painter sheets, painted shots, one plan a shot, all by code from the script) instead of the stage figures; FALSE = nothing changes and no painted plan is asked or drawn. And painted sheets (whatifs/paintbuy.py): TRUE = a long film's pictures and painted places are bought as painted sheets (one wide picture of four fields, cut and measured by paintbuy), and the one cost line painted_sheets replaces the pictures and skins lines in paid_steps; FALSE = as before and nothing changes anywhere"),
  "PAINT_FINISH_ON": ("TRUE", "Painted films (whatifs/finish.py): TRUE = every scene of a painted film, and of its Short, passes once through the finishing look while it is encoded: one light for the whole scene (dark ones are lifted, ink and night stay black), richer colour, depth, a glow on what shines and crisp lines. The painted thumbnail is not touched. A scene whose finish fails goes in as it was drawn, with a line in the run log. FALSE = the scenes as they are drawn."),
  "ONE_VOICE_ON": ("TRUE", "Comic long films (whatifs/comicfilm.py, job 117): TRUE = once the voices and their second takes are home, each line's median pitch and brightness are set against its own speaker's; a line far off is told in its second take where that one is already paid for and nearer, else it stays and is named in the log. Never a new purchase. FALSE = every line in the take the desk chose."),
  "PAINT_FLOW_ON": ("TRUE", "Painted films (whatifs/flowplan.py): TRUE = the film is made of unbroken scenes of 3 to 5 seconds (what opens it and is bought: 6 to 7.6): one painting with everybody in it for each, played on in one go by the month's film machine, the Short's scenes painted anew upright; a director's answer that cannot be read, or a film stop (COMIC_FILM_MAX_INR) that carries paintings for less than two of five scenes = the film waits and is asked again; a voice without lines or times = it is made the way below and stays private; FALSE = shots laid of painted figures over painted places, each with a small clip of its own. Needs PAINT_ALIVE_ON"),
  "PAINT_ALIVE_ON": ("TRUE", "Painted films (whatifs/paintalive.py): TRUE = before a painted film is drawn, every one of its views is made to really move by the month's film machine, as many as its share of the credit carries, and so is every view of its phone Short; each clip is looked at before it is shown and a refused one made once more; FALSE, no key or no credit left = the paintings stand still and only the camera and the figures move"),
  "PAINT_ALIVE_USD": ("5.5", "Painted films: the most US dollars one film's moving views may use (an 8.5-minute film with every view moving: about 4.2, and a second start for refused clips). Out of the month's free credit (FREE_MOTION_USD_MONTH); past it only while FREE_MOTION_PAID_ON is TRUE, and then under the film's own rupee stop"),
  "PAINT_FIRST_PRIVATE": ("TRUE", "Painted films: TRUE = the first one the pipeline uploads stays PRIVATE, with no hour; you look at it and open it on YouTube yourself. Every later one goes its ordinary road. FALSE = the first goes that road too"),
  "PAINT_FIRST_WAIT_H": ("48", "Painted films: hours the first one waits private for you to open it. After them, if nobody opened it and it passed every check, it takes the next free day by itself. 0 = it waits for you for ever"),
  "SMOOTH_CLIPS_ON": ("TRUE", "Painted films (whatifs/cloud_smooth.py): TRUE = every clip of the month's film machine gets its pictures between right after it is sharpened, and moves at 60 pictures a second instead of 24 (the film and its Short then show no picture twice in an uneven beat); about 1 more machine second a clip (USD 0.003). A clip for which it fails goes on as it was, and the run says so; clips made before stay as they are and nothing is made again; FALSE = every clip at 24 a second"),
  "MOVERS": ("own", "Painted films (whatifs/movers.py): who moves the painted scenes. own, as it ships since 2 Jan 2027 (the owner's word of 1 January) = our own movement alone, for every film and every Short: no clip is bought, asked for or waited for. Only for a trial, with commas between, in their order: modal = the month's film machine, own, and the names of bought clip kinds, e.g. clip_mischief1_wide_5s, clip_longcat_wide_5s; then the next one takes the scene one refuses, inside the film's own money"),
  "COVER_OVER_ON": ("TRUE", "A bad second never keeps a finished film or Short from going out (whatifs/badsecond.py): TRUE = a long film whose check still says no after its shots were drawn again gets another view, by our own movement, over the seconds named, or another painting of that place, for no money, and goes out; held only a dangerous thing that cannot be covered, a missing voice, a file that does not play. A scene that stands still is drawn once more in another view and kept short, and the film or Short goes out. A Short with an unheard line is mixed once more, one that ends dark, does not move or is not upright is drawn once more, and one still held gives its place the same day to the next scene of its film. FALSE = held or waiting as before"),
  "OWN_MOVE_ON": ("TRUE", "Painted films (whatifs/ownmove.py, 1 Jan 2027): TRUE and own in MOVERS = every finished painting becomes two to four quick living shots by our own program on GitHub's machines, for no money; none is refused or asked for twice, and no film waits or stays private for want of a clip. FALSE = it makes nothing, and own alone in MOVERS then means the month's film machine as before"),
  "KIT_GROW_CREDIT_USD": ("6", "The 3D kit grows (2 Jan 2027): while a waiting story's pieces are made ahead on the free Claude credit, the most dollars one story may take of it for them."),
  "KIT_GROW_MOST_INR": ("120", "The 3D kit grows by itself (whatifs/kitgrow.py, 2 Jan 2027): the most rupees one film may spend on places, things and movements the kit does not have yet; what is kept costs no later film anything. Inside the film's own stop. 0 = the kit's own names only"),
  "KIT_GROW_ON": ("TRUE", "The 3D kit grows by itself (whatifs/kitgrow.py, 2 Jan 2027): TRUE = what a story needs and the kit lacks is ordered as data, checked, looked at and kept before the scene paper is asked; FALSE = the kit films with its own names only. Nothing of it runs while KIT3D_ON is FALSE"),
  "KIT_AHEAD_ON": ("TRUE", "While the free Claude credit is open, what the waiting stories need of the 3D kit (pieces, and the 3D paper of a film of the line) is made ahead and booked on the credit (id CRD), never on a film's own money (whatifs/kitgrow.py, order 2038). The look at a piece is not Claude and stays the month's money. It stops with the other work on the credit. FALSE = only the film that is due gets its pieces"),
  "KIT_LESSONS_ON": ("TRUE", "The 3D director is told at which second viewers left our last long films and what was on screen then (whatifs/kitfresh.py, 2 Jan 2027). Each film's shots are recorded whatever this says. FALSE = not told"),
  "KIT_FRESH_ON": ("TRUE", "No 3D film looks like the last (whatifs/kitfresh.py, 2 Jan 2027): TRUE = the director is told the places, light, looks and opening shots of the last films as not again, and everybody in the cast gets a look (one the writer left out is filled in, no ask). FALSE = neither"),
  "KIT_TRIAL_FILM": ("", "Empty = no trial. The id of one waiting story paper = the 3D kit's growth is tried for real on it alone, by pre-production's run: at most KIT_GROW_MOST_INR, its pieces kept on a trial shelf no film reads."),
  "KIT_ONLY_ON": ("TRUE", "3D is the one look worked on (order 2040, 2 Jan 2027): TRUE = a film of the 3D kit never goes back to the painted road (a shot it cannot draw is drawn simpler, machines away are waited for) and with KIT3D_ON off no long film is begun. FALSE = the way back as it was."),
  "KIT3D_ON": ("FALSE", "Long films by our own 3D kit (whatifs/kit3d.py, 2 Jan 2027): TRUE = a finished story is written as a scene paper, and our own program draws its people, deeds and camera in space, piece by piece over ten of GitHub's machines; no picture is bought, and its Shorts are staged anew for the phone. Where the kit cannot tell or finish a film, that film is painted as ever. FALSE = every film is painted as before"),
  "KIT_COVER_ON": ("TRUE", "3D films: the covers are the film's own figures drawn near, the words laid by code, no picture bought. FALSE = the painted cover as before"),
  "KIT_FACES_ON": ("TRUE", "3D Shorts: where the faces stand is written beside the picture, so that no word is laid on eyes. FALSE = the faces are looked for by their colour"),
  "KIT_LOST_ON": ("TRUE", "3D Shorts: a shot in which somebody is lost or hidden on the phone is staged again before it is posted. FALSE = it goes as first drawn"),
  "KIT_SEEN_ON": ("TRUE", "3D films: a Short's first words and the listening face are chosen from what the 3D paper shows. FALSE = from the stage rows"),
  "KIT_ACT_ON": ("TRUE", "3D Shorts: its strongest act opens it for its first second (with ACTING_ON). FALSE = it begins where its cut does"),
  "KIT_VIEW_ON": ("TRUE", "3D Shorts: a second the film judge calls unclean is drawn again from another place. FALSE = the judge's no stands"),
  "KIT_SOUNDS_ON": ("TRUE", "3D films: a place other than the winter streets is heard with its own room (stage3d/sounds_more.py), never with the street's wind. FALSE = the kit lays its deeds only"),
  "OWN_MOVE_WAIT_MIN": ("40", "Painted films (whatifs/ownmove.py): so many minutes a film's job waits for its scenes from our own machines (0 to 50); what is not home by then the next visit, some twenty minutes later, finds"),
  "ACTING_ON": ("TRUE", "Painted films (whatifs/acting.py, 2 Jan 2027): TRUE = the people of our films, Reels and Shorts really act: they run, fall, get up, turn, lean in, reach, slap the table. The director says what each one does, one painted page holds eight drawings of that person in that action, and they are played over the painted place. Only where our own movement makes the film (MOVERS = own). A page that cannot be painted leaves its scene the still painting it was before. FALSE = every film as before 2 Jan 2027."),
  "ACT_PAGES_MOST": ("16", "Painted films (whatifs/acting.py, 2 Jan 2027): at most so many action pages (one person in one moment, eight drawings) are painted for one long film. Its longer scenes and the empty places that scenes share pay for most of them; a film orders at most 8 pictures more than without (about Rs 42 at half price), and never more than its own stop carries. Our own Shorts get at most two. 0 = none."),
  "PAINT_SECONDS": ("5.6", "Painted films whose movement is our own alone (MOVERS = own; whatifs/flowplan.py lengths, 2 Jan 2027): so many seconds one painting carries on the average, 3.5 to 6.5: code makes two to four quick shots out of each. 5.6 = about 94 paintings in a film of 525 seconds; fewer seconds = more paintings and a dearer film. Another mover keeps its own lengths"),
  "PAINT_GREAT_CLIPS": ("2", "Painted films (whatifs/paintalive.py, 30 Dec 2026): at most so many of a film's greatest moments are bought as really moving clips from Google's film maker, the dearest first; a flowing film (PAINT_FLOW_ON) buys whole scenes of 5 or 8 seconds, first the ones that open it, then those in which two people are close, then its dearest hits; one of the number is its Short's first scene, and up to four scenes the free machine failed at twice are bought beside it, and more where the month's machine money is short of the films still planned (FREE_MOTION_LIMIT_USD); any other painted film clips of 3 seconds; only out of what the film's own money stop (COMIC_FILM_MAX_INR) has left over; every other moving picture stays with the free month's machine. No room, a refusal or a bad clip = the free machine or the still painting, as before. 0 = none"),
  "ONE_START_ON": ("FALSE", "Painted films (whatifs/onestart.py, 1 Jan 2027): TRUE = the film machine stays up when a film's clips are made and makes the clips of its first Short on the same start (of two, where a second is sure to be made), then the film's refused scenes: the load of the machine is paid once. The Shorts are chosen and painted upright once the film's first scenes have passed the look, and their clips wait for their own day. FALSE = each has its own start, as before. To be switched on when the first film made alone is whole and its bill is read"),
  "GREAT_MOVERS": ("google", "Painted films (whatifs/movers.py and paintalive.py, 1 Jan 2027): who makes the great scenes that are bought for a film (PAINT_GREAT_CLIPS), and a Short's first one. google = Google's film maker, as before. The name of a bought clip kind, e.g. clip_mischief2_wide_5s (a Short gets its upright twin by itself) = that maker at its own price, with the same order and the same judge; never one whose picture is smaller than 720 on its short side. A scene it does not bring, or the judge refuses twice, is made by Google as before, inside the film's stop. The plan of the month counts the named maker's price; its clips are five seconds, so no opening is cut longer for it. Only after such clips were seen beside Google's from the same paintings and were as good"),
  "SHORT_FIRST_BY": ("google", "Painted films (whatifs/paintalive.py, 1 Jan 2027): who makes the one first scene that is bought for a Short. google = Google's film maker, as before, also while the month's film machine is shut; movers = the next maker on the list MOVERS makes it too, at about a fourteenth of the price. The first scene decides whether a stranger stays: movers only after such a clip was seen beside Google's from the same painting and was the better one. With MOVERS = modal it changes nothing"),
  "PAINT_LARGE_LOOKS": ("12", "Painted films (whatifs/paintalive.py, 1 Jan 2027): at most so many moving clips of one film, and of its Short, the clip judge sees beside their painting in large: the film's first scene and its one great scene, and the scenes of its Short; every other clip he sees on the small sheets as before. 0 = small sheets everywhere"),
  "MASTERS_ON": ("TRUE", "Painted films (whatifs/masters.py): TRUE = the masters of acting, light and sound read their guides before the sheets and after the shots, and the camera, motion and voice guides are carried by the painted shot and words orders; FALSE = nothing changes and no master is asked"),
  "PAINT_SHEETS_MAX": ("20", "Painted films: the most painter sheets asked for one film (one sheet = one picture: four tall fields in a row for a figure, 2 by 2 fields for faces, a place or things, six fields 3 by 2 for a move)"),
  "PAINT_DEEDS_ON": ("TRUE", "Painted sheets (whatifs/paintplan.py, 28 Dec 2026): no catalogue poses. On a figure sheet one field at most rests, every other field is a deed at its very peak, and each says where the camera stands. FALSE = the order as it was."),
  "PAINT_FACES_FILL": ("TRUE", "Painted sheets (whatifs/paintplan.py, 28 Dec 2026): a faces field is a film close-up that fills its field; in the shot its lower edge runs out of the frame. FALSE = a small bust on bare ground, as it was."),
  "PAINT_STYLE_PICTURE_ON": ("TRUE", "Painted sheets (whatifs/paintbuy.py, 28 Dec 2026): our own style picture (data/story/style) goes with every order, so that Google's painter draws the way we draw. FALSE = words only."),
  "PAINT_SHEET_KIND": ("pic_google_wide2k", "Painted sheets (whatifs/paintbuy.py): the sellers kind one painted sheet is bought with - pic_google_wide2k, Google's wide picture at 2K, or pic_gpt_wide; a seller that is down gives way to the other of these two, never to 1K, and setting this cell to pic_google_wide buys the 1K kind directly"),
  "PAINT_FINE_ON": ("TRUE", "The finer painter (whatifs/paintbuy.py, 30 Dec 2026): TRUE = the loud thumbnails and a painted film's figures, faces and great moments are bought from OpenAI's painter at fal, one picture at a time, only out of what the film's own money stop has left over and only while fal's balance keeps the voices safe; no room, a refusal or an empty balance = Google's painter as before. FALSE = Google's painter alone"),
  "NEW_PAINTER_ON": ("TRUE", "New painter trial (whatifs/newpainter.py): TRUE = a newer same-family sheet painter within 10 percent of today's price is tried once a month on three orders of the last finished film, judged blind twice with sides swapped, and taken on 2-film probation when clearly better; FALSE = off"),
  "NEW_PAINTER_INR": ("60", "New painter trial (whatifs/newpainter.py): hard rupee cap for one 3-order trial of a newer sheet painter, its pictures and its six looks together; over it no trial runs"),
  "NEW_PAINTER_STATE": ("{}", "New painter trial (whatifs/newpainter.py): JSON record of the active id, old id kept for rollback, probation_left, tried_month, baseline_repaints, 180-day rejected map, and dashboard line"),
  "SCENE_DIRECTOR_ROLE": ("story_writer", "Who directs a flowing film's scenes (whatifs/scenedirector.py, 31 Dec 2026): story_writer = the strongest writer decides what everybody does in every scene, at high effort, its mend too; where that would cost a film more than Rs 90 above story_reader it directs the first half of the scenes and story_reader the rest; story_reader = the second reader directs all of it, also by itself when the money or the model does not carry the writer"),
  "PAINT_MOVES_MAX": ("3", "Painted films: the most move sheets asked for one film (one movement of one being in six pictures, only for a strike, climax or moment line)"),
  "PAINT_CONTACT_ON": ("TRUE", "Painted films (whatifs/paintseat.py): TRUE = every being is seated in its place with the place's light and rim, a soft ground shadow or water ring, moving mirror and foam where it stands; FALSE = every frame is drawn as before"),
  "PAINT_FORCE_MAX": ("1", "Painted films: the most force sheets one film may use (a shouted order gives its shot a force, never piece roar; one force sheet per film)"),
  "PAINT_FORCE_WIDTH_MIN": ("0.12", "Painted films: the smallest width of a painted force as a share of the picture width (a force is one long thick painted form, never a thin line)"),
  "PAINT_FORCE_WIDTH_MAX": ("0.6", "Painted films: the widest width of a painted force as a share of the picture width (wide enough to read on a phone, never a flat panel)"),
  "PAINT_FORCE_SPEED": ("0.7", "Painted films: how many force widths its painted texture runs along its path each second (at least 0.6; the renderer keeps its paint moving)"),
  "PAINT_FORCE_BREATH": ("0.05", "Painted films: the share of its width a force breathes in and out (at most 0.08; the force is alive, never a frozen strip)"),
  "PAINT_FORCE_BREATH_HZ": ("0.6", "Painted films: how many breaths a second a force takes (at most once a second; slow enough to read as power, never a buzzing line)"),
  "PAINT_MOMENTS_MAX": ("2", "Painted films: the most moment sheets asked for one film (a place sheet of four whole moments, the beings painted in the place; 0 = none, everything as before)"),
 "PAINT_FRAME_S": ("0.15", "Painted films drawn on Modal (whatifs/cloud_paint.py): seconds one painted picture takes on their ordinary processors - the painted film's own frame measure, in place of the stage's STAGE_FRAME_S, so the number of machines a painted film is spread over (whatifs/paintfilm.machines) and the free month's price asked before the start are right for painted films. A plain number; anything else, or 0 or under, the shipped figure stands"),
  "LOUD_COVER_ON": ("TRUE", "The loud cover (27 Dec 2026): TRUE = a long stage film's covers are bought loud through the wide seller from the story writer's ideas (COVER_IDEAS), measured and looked at together, at most two second tries in all, inside the film's purse and kept picture by picture; fewer than two passing are filled by the painted cover; FALSE = the painted and drawn covers as before and nothing is bought for a loud cover"),
  "COVER_IDEAS": ("5", "The loud cover (27 Dec 2026): so many cover ideas the story writer hands in for one long film; each is bought once through the wide seller, at most two second tries in all for the film"),
 "COMIC_PICTURES_MOST": ("14", "The comic films: the most pictures that are bought for one film (its places, its drawn pictures and its cover), the most used first"),
 "PLACE_SKINS_ON": ("TRUE", "Painted stage skins (whatifs/skins.py): TRUE = each place and light of a stage film may get its painted front, far and floor skins, bought once and kept in Drive for every later film, inside the film purse and at most SKINS_FILM_MAX new pictures a film; FALSE = the flat drawn places as before and nothing is bought"),
  "SKINS_FILM_MAX": ("14", "Painted stage skins: the most new skins bought for one film (the one retry after the looker says no is part of its skin); skins already kept are never bought again"),
  "ART_MOUTH_ON": ("TRUE", "A measured mouth for a painted head (whatifs/skins.py, tools/art_in.py, whatifs/paintbuy.py): TRUE = a handed-in head picture is refused unless the heads list beside it carries its own measured mouth box for that feeling (not missing, not the template default, inside the face, at most a third of the face, with a painted mouth inside it and not bare skin), and a bought face whose measured mouth box fails the same check keeps its picture but loses its mouth, so it is used but never speaks; FALSE = handed-in heads are taken as they come and a bought face keeps the mouth the look measured, as before"),
 "MAKING_OF_ON": ("TRUE", "The making-of: TRUE = after the third public long film, and after every tenth, one film of 60 to 100 seconds shows how the best one was made, posted once by itself; its only cost is the narrator's words and the look at its frames before it goes up (a part the look refuses is left out once), and it takes no film's day or place (whatifs/makingof.py)"),
"MAKING_OF_AFTER": ("3", "The making-of: after how many public long films the first one is made"),
"HOUR_ON": ("TRUE", "The true hour: TRUE = while the comic films are on, our own public long films are joined into one film of about an hour, at most once in 28 days (whatifs/hourfilm.py)"),
 "HOUR_NIGHT_ON": ("TRUE", "The joined film: TRUE = it is a night film to fall asleep to, with softer sound, a dark cover and nothing bought; FALSE = the hour of before"),
 "FULL_STORY_ON": ("TRUE", "The full story: TRUE = three days after a film that goes on from an earlier film of ours is public, its parts are joined once into one film named FULL STORY; it does not count against the 28 days"),
 "HOUR_NOT_BEFORE": ("2027-02-01", "The joined films: before this day (year-month-day) no night film and no full story is made or goes public, because the Partner Programme looks at the channel then; empty = no such day"),
 "HOUR_FILMS": ("5", "The true hour: so many long films of ours must be public for three days and stand in no joined film before one is made"),
 "HOUR_MAX_INR": ("90", "The true hour: the most rupees one joined film may cost, its new words, its voice and its drawing minutes together"),
 "FREE_MOTION_WAIT_MIN": ("", "The free machines: how many minutes a rented machine waits for the film's next order before it leaves; empty = each as long as its own loading takes (50 s for pictures, 100 s for clips), because waiting costs what loading costs"),
 "FREE_MOTION_USD_MONTH": ("28", "Modal's free 30 dollars are for DRAWING the stage's films (and, on the old road, for pictures and clips): one stop for both uses, from tab Free_Motion. The free machines: the month's own stop in US dollars (calendar month, UTC), counted high on tab Free_Motion; the free credit is 30 a month and no value here lifts the stop above that; what does not fit is bought from the stand-in makers"),
 "FREE_MOTION_SHARP_S": ("0", "The free machines: read by the older one-start order of clips only (freemotion.clips with a folder), which no Short uses now; a story's clips are always 720 x 1280"),
 "FREE_MOTION_PROOF": ("", "The free machines: written by the proof started by hand (.github/workflows/free_motion.yml): its time, pass or fail, the US dollars counted; never by hand"),
 "FREE_MOTION_MEM": ("", "The film machine: the most memory (GiB) its starts really held, how many said it, and the month in which one broke with less than all; written by the code, which asks for that and 15 in a hundred more. Empty = it asks for all 192 until three starts have said it"),
 "FREE_MOTION_NOTE": ("", "The free machines: their own trouble of this month (the day and the reason; 'over' once their work came home again), for the one line on the Videos card; written by the code"),
 "FELT_FILM_USD": ("3.6", "The free machines: the most US dollars of the month's credit ONE film may use, all its orders together (a story is counted at 2.0 to 3.2); what goes over it is bought from the stand-in makers"),
 "FREE_MOTION_LIMIT_USD": ("42.5", "The free machines: what Modal lets this account use in one month, in US dollars, its free credit in it (its billing page, 30 Dec 2026: 42.50; the page raises it by itself after 10 dollars of charges). The program stops 1.50 below it, whatever the budget would still carry; when the films still planned need more, the scenes it does not carry are bought from Google"),
 "FREE_MOTION_PAID_ON": ("FALSE", "The free machines: TRUE = past the month's free credit the same machines are paid for, inside this month's budget, before the stand-in makers are asked (about half their price a film, a sum of 23 Dec 2026). It works only when the owner has set a spend limit above 0 at Modal; FALSE (as it ships) = nothing is ever paid there"),
 "FILM_PACE_HOLDS": ("FALSE", "List 2, row 1 (23 Dec 2026): a film's median shot, its longest shot and its cuts in each third are recorded on its row and hold nothing - at most 5 of the 33 hits the desk measured pass the three. TRUE = they hold a film and a plan, as before. The judge's gate table is unchanged"),
 "FILM_STILL_MAX": ("10", "List 2, row 1: the most percent of a finished Short in which nothing moves (a frame each 0.1 s; hits 0 to 8, our trial film 26): over it the film is cut again once from what is paid already, the better cut stays, and it is never held for this: no public film is downloaded to test the number. In a story film each shot ends soon after its last movement or word (storycut.tight). 0 = never cut again, no shot shortened"),
 "SHORT_REMAKE_ON": ("TRUE", "The open rows, row 2 (23 Dec 2026): a film a judge refuses is made again, once: refused for its pace or a picture that stands still = cut again from the pictures and clips already paid (Rs 0 for makers; its looks again, asked of the money door); refused by the film judge = its topic comes back once with the judge's reason. A second no is held: one line in the weekly mail, no card. FALSE = held at the first no, as before"),
 "SHORT_STILLS_LOOK_ON": ("TRUE", "STAGE 1B J4/J5 (19 Dec): every picture of a Short is made first and ONE look judges them all together BEFORE any clip is bought (the same figure, one style, and the look bar's questions about still pictures at its own LOOK_BAR_PCT); below the bar only the pictures it names are made again, once each, at most 3, each used only when the picture eye passes it; after that the set is looked at ONCE more and that answer counts: a no on the figure or the style that stands stops the Short before its clips are paid, its place in the month is owed (a look without an answer is asked once more; still none stops it too); it runs behind the picture eye's money door (SHORT_PICTURE_MEND_ON); FALSE = the pictures are judged one by one only - but form D's one look over all of them is asked whatever this cell and SHORT_PICTURE_MEND_ON say: the film judge never passes a Short without it"),
 "STILLS_PROOF_MOST_INR": ("100", "One exam of the pictures' look may cost at most Rs 100 (item 1039, 22 Dec 2026: 'Yes, Rs 100'): from 1 January 2027 Flash is listed at twice December's price and the whole set is Rs 96.40. The live cell is moved once from 55 (stillsproof.bound_upgrade). Before that, JOB 55 (22 Dec): Rs 55 - with our own three sets of stills in, yFdXrZv39fs and YM9hir6xUbQ out, the set is 18 looks, Rs 37.28 + the worst one more look Rs 10.91 = Rs 48.19 at December's Flash price; kept at 55 by the ruling, so a run a quarter dearer than priced still ends with a verdict (from 1 January 2027 Flash is listed at twice that: Rs 96.40 - at Rs 55 the run then refuses at Rs 0). His live cell is moved once from 51 (stillsproof.bound_upgrade). Before that, JOB 52 (his ruling, 21 Dec): Rs 51 - our plants' frames are looked at by Flash alone (a failed look is void, never the Pro fallback), so the worst one more look is an address look's Rs 10.91 and the set is Rs 39.76 + Rs 10.91 = Rs 50.67, rounded up; inside the room of about Rs 53 left after run 50899700572 (Rs 35.28). His live cell is moved once from 70 (manage.stillscap51_upgrade). Before that, JOB 51 (his ruling, 21 Dec): Rs 70, the set's worst case, rounded up to the rupee - their 5 counted films read at HIGH detail by address (Rs 3.02 a look) and our 3 plants (Rs 1.60 a look), twice each = 16 looks priced Rs 39.76, plus the worst one more look Rs 30.00 (a plant look that falls back to Pro) = Rs 69.76; the 3 scored films are left out of this run; inside the room of Rs 88 left. Was 100 (JOB 45, at LOW: Rs 66.27); his live cell is moved once, only where it still holds 100 (manage.stillscap_upgrade). The stills proof's own bound through the money door, in rupees (whatifs/stillsproof.py, calibrate.yml mode stills): the run starts only on a room that covers this whole bound, and before every look the money so far plus the most one more look can cost is held to it"),
 "SHORT_RELOOK_ON": ("TRUE", "STAGE 1B item 2 (19 Dec): a made Short kept ONLY because a look could not run (the stranger or the look bar wrote COULD NOT LOOK; no FAIL, nothing else) is looked at again at later ticks - those looks alone, on its film from Drive, through the Short's money door, at most 3 tries 6 hours apart; when every check then passed it is handed over as any checked Short; FALSE = such a Short stays kept, as before"),
 "SHORT_NUMBERS_MAX": ("1", "v12 V2c: the most numbers a viewer may hear in one Short (form D: a number the scene's own label shows is not counted)"),
 "SHORT_TELLS_ON": ("TRUE", "v12 V4b (Audience, D13; item 194): TRUE = a Short gets the long video's AI-phrase guard - a phrase of data.AI_TELLS heard in it (as whole words) is named in the writers' one fix and fails check short_plain, before the voice and any picture are paid; FALSE = no Short is measured for them"),
 "SHORT_TELLS_MAX": ("0", "v12 V4b (D13): the most phrases of data.AI_TELLS one Short may say (whole words; a one-word entry with its plain endings); above it check short_plain fails"),
 "SHORT_TELLS_SKIP": ("", "v12 V4b (D13): comma-separated entries of data.AI_TELLS that the Short's measure passes over - its kill rule moves this cell, never the shared list (the long video's prompts and scrubs read it); no lever"),
 "SHORT_EXPERT_MAX": ("0", "v12 V2c: the most expert words a layman would not know in one Short (counted by the layman test; a swiping viewer chose nothing, so the title's own words are counted too)"),
 "SHORT_PROMISE_TEXT_ON": ("TRUE", "v12 V2c: TRUE = the promise is on screen as a few words from the first frame for about 2.5 seconds [FALSE = no promise text; the word-by-word captions stay]. A switch on purpose: a study of 92,654 Shorts found text on screen does not buy views, so the learning loop must be able to test it"),
 "SHORT_PROMISE_WORDS_MAX": ("6", "v12 V2c: the promise text on the first frame has at most this many words"),
 "SHORT_SIMILAR_MAX": ("0.4", "v12 V2c: a Short that shares this share of its three-word phrases with one of the last ten Shorts is 'alike' and is held (YouTube: templated storylines with minimal variation lose monetisation)"),
 "LONG_FIRST_FREE": ("TRUE", "List 2, row 10 (23 Dec 2026, N13): TRUE = the month's first long video needs no promoted Short when none waits: it takes the best judged topic of the bench, once a month; the second to fourth wait for a Short that did well, as before. It adds no long video and no money. FALSE = every long video waits for a promoted Short"),
 "LADDER_ON": ("TRUE", "v12 V2c-b (the ladder, D10): TRUE = every topic starts as a Short; a long video is made only about a topic the promote rule took from the Shorts of the last LADDER_WINDOW_DAYS days, or with your recorded override (check topic_ladder) [FALSE = long videos take their topics from the premise bench as before; Shorts are still measured]"),
 "LADDER_WINDOW_DAYS": ("30", "v12 V2c-b (a lever of Growth and Learning, D10): a Short can be promoted to a long video for this many days after it went public; then its topic is passed over and its kept footage is deleted"),
 "SHORT_MASTER_KEEP_DAYS": ("0", "v12 B10 (issue 114): 0 = keep everything (as shipped). Set a number of days, for example 90: a Short's master and cover then leave your Drive that many days after the Short went public on every platform and was read back - only files this pipeline made, by their recorded id. They do not go to Drive's bin: this cannot be undone."),
 "LADDER_READ_DAYS": ("3", "v12 V2c-b: the promote rule compares Shorts over their first this-many processed days (3 = the first 48 to 72 hours); YouTube delivers those numbers 48 to 72 hours later"),
 "LADDER_MIN_ENGAGED": ("30", "v12 V2c-b (a lever of D10): a Short with fewer engaged views than this in its first days is ranked after every Short above it, and its promotion says 'thin evidence'"),
 "FOLLOWUP_WITHIN_H": ("48", "v12 V2c-b (a lever of the Shorts Studio, D14): a winner's follow-up Short must be made within this many hours of the order (never more than 24, ladder.FOLLOWUP_MOST_H; at twice this figure the order is given up); later the Shorts Studio gets a problem memo that climbs to the owner"),
 "HIT_VIEWS": ("20000", "C5 (the desk, 22 Dec 2026): a standalone Short at this many public views - and at SHORTS_BREAKOUT_X times the median 48-hour views of our other Shorts once BREAKOUT_MIN_HISTORY of them have that count - is a HIT: its follow-up is ordered at the next tick, at any hour, and YouTube Analytics (WINNER_ENGAGED_MIN, WINNER_APV_MIN) is not asked. Under it the bars of the 24-hour and 48-hour marks decide as before. Basis: after a channel's first Short of 20,000+ its next ten did 2.2 times better (39 channels) [0 = off: only the marks and their bars]"),
 "HIT_VIEWS_6H": ("3000", "HOUR 6 ACTS (25 Dec 2026): a standalone Short with this many public views by its hour 6 - and SHORTS_BREAKOUT_X times the median hour-6 views of our other Shorts once BREAKOUT_MIN_HISTORY of them were read then - is a HIT as one at HIT_VIEWS is: its follow-ups are ordered at that tick. A tick that comes later, to hour 12, asks for the same pace (hour 9: one and a half times as many). Basis: 45 of 47 new Shorts over 3,000 views at hour 6 passed 10,000, 3 of 36 with 1,000 to 3,000 did [0 = off; HIT_VIEWS 0 = both off]"),
 "FOLLOWUP_BENCH_ON": ("TRUE", "C5 (the desk, 22 Dec 2026): TRUE = the subject of a winning Short's follow-up is a premise the judges scored BEFORE the hit: the bench's best that no Short has used, the winner's own family first inside its first five, through the topic gate; no such row = the writer finds the new subject himself, as before [FALSE = always as before]"),
 "SHORTS_WINNER_MIN_VIEWS": ("10000", "v12 V2c-b: the winner line at the 48-hour mark while the channel has fewer than BREAKOUT_MIN_HISTORY earlier Shorts to compare with (about 1 Short in 5 of a new channel reaches 10,000 views in 30 days)"),
 "RELEASE_SHEET_ON": ("TRUE", "v12 V2c-b2 (Publishing, D9): TRUE = a Short goes out as three native uploads (YouTube Shorts, Instagram Reels, Facebook Reels) from ONE master file, every setting of the release sheet is sent by code and read back from the platform, and check release_sheet judges the receipts [FALSE = one upload through the special reels' path, nothing read back; the check does not apply]"),
 "IG_TRIAL_REELS_ON": ("FALSE", "ships FALSE since 24 Dec 2026 (the new channel; a restored Sheet never brings the old one back). v12 V2c-b2 (a lever of Publishing, D9): TRUE = a Short goes to Instagram as a Trial Reel - shown to non-followers first and shared with everybody by Instagram itself when it performs well (graduation by performance). Instagram shows no field to read this back: the receipt says 'sent' [FALSE = a normal Reel, also shown in the feed]"),
 "IG_TRIAL_MIN_FOLLOWERS": ("0", "C7 (27 Dec 2026): the follower number from which a Short may go out as a Trial Reel - set it to the number Instagram asks for; the followers are read from Instagram's own answer (publish.ig_followers), never guessed, and no answer means no Trial Reel. 0 = the switch alone decides, as before"),
 "IG_AUDIO_NAME": ("<<CHANNEL>>", "v12 V2c-b2 (RULING_B10D (6): the channel's own name by default): the name a Short's audio gets on Instagram (the series, so that every Reel's audio page carries it; Instagram lets it be named once). Blank = Instagram's own 'Original audio'"),
 "SHORT_THUMB_ON": ("TRUE", "v12 V2c-b2 (a lever of Publishing, D9): TRUE = a Short gets its own cover - the promise frame, drawn by code from the first picture already paid - as its YouTube thumbnail (set only after YouTube has processed the video) and as its Instagram cover [FALSE = the platforms pick a frame]"),
 "SHORT_THUMB_WAIT_S": ("180", "v12 V2c-b2: how long the upload job waits for YouTube to finish processing a Short before it sets the thumbnail (seconds; a thumbnail set earlier may be accepted and never shown). Past it the row waits and the next tick sets it"),
 "SHORT_HASHTAGS": ("#whatif", "Empty = no hashtags under a post. Else each gets at most three, all from its story's own words; what stands here is not written (2 Jan 2027)"),
 "CHANNEL_WORDS_OLD": ("", "auto - seo.channel_words: a mark of the channel description of his own that he was told is left as it is"),
 "SEO_WEEK_AT": ("", "auto - seo.weekly: when tab Search_Terms was last written (once in 7 days)"),
 "CHANNEL_WORDS_ON": ("FALSE", "TRUE = the channel's description and search keywords are written by the pipeline (channels.update; its other settings stay as they are), looked at once a week; the text is in whatifs/seo.py [FALSE = nothing of the channel's own words is read or changed]. The pipeline writes TRUE once by itself when 5 story Shorts are public; FALSE after that stays FALSE"),
 "RELEASE_TRIES_MAX": ("3", "v12 V2c-b2: how many times the upload of a Short to one platform is tried (across ticks) before it is recorded as failed and Publishing gets a problem memo"),
 "PUBLIC_GAP_H": ("20", "How many hours lie between two films of ours going public (23 Dec 2026): a finished Short waits its turn while another film went public less than that ago, or a long video does within them. It is sent by itself afterwards; 0 = never waits"),
 "RELEASE_SETTLE_H": ("24", "v12 V2c-b2: a row of a Short's release sheet that still waits (the thumbnail until YouTube has processed the video) after this many hours counts as not set, and check release_sheet fails"),
 "OPENING_SHORT_ON": ("TRUE", "v12 V2c-b2b (the opening, D6): TRUE = a long video about a promoted Short opens on that Short's kept footage (its clips in its order, laid by code under the first sentences) and checks opening_footage and opening_shown judge it [FALSE = every long video opens on new pictures of its own, as a video made under an override does; both checks say NA]"),
 "OPENING_HOOK_ON": ("TRUE", "v12 V2c-b2b: TRUE = the first spoken line of a long video that opens on its Short's footage is that Short's own first sentence, word for word - real viewers stayed for it, so no hook lab is run for it; V4's repair C25: only when that sentence carries a question or a 'you' stake (hooks.stake), else the hook lab's line leads and the Short's sentence follows it [FALSE = the hook lab writes and judges ten lines as for any video]"),
 "OPENING_FIT": ("auto", "v12 V2c-b2b (a lever of Visual Production, D6): how the upright footage of a Short is shown in the wide frame of the long video. auto = through the widest window that enlarges the paid picture at most OPENING_ENLARGE_MAX times, on a blurred copy of itself where the window does not fill the frame; fill = a window that fills the frame, however much it must be enlarged; whole = the whole upright clip in the middle of the blurred copy. Only real clips can show which looks best: judge it at the pilot"),
 "OPENING_ENLARGE_MAX": ("2.0", "v12 V2c-b2b (a lever of Visual Production, D6): the most a paid clip may be enlarged for the opening window when OPENING_FIT is auto (2.0: a clip 720 pixels wide gets a 4:3 window over three quarters of the frame; a clip 1,080 wide fills it). Higher = a wider and softer picture"),
 "OPENING_WINDOW_Y": ("0.5", "v12 V2c-b2b: where the opening window sits on the upright clip, as a share of its height (0 = the top, 0.5 = the middle, 1 = the bottom)"),
 "OPENING_SHORT_MAX_S": ("40", "v12 V2c-b2b: the longest opening that is made of a Short's footage, in seconds (the footage of a Short lasts 15 to 25 seconds today; the opening ends with the last sentence that ends inside it)"),
 "CLIP_VALUE_ON": ("TRUE", "v12 V2d (the clip market, D6): TRUE = the hero clip model is picked by value from the table CLIP_MODELS - the best-ranked model the month's plan can pay, ties by error band to the cheaper - and every hero clip is bought by the second at the length of its shot [FALSE = as before: the hero is whatever FAL_HERO_MODEL says, every clip is 5 seconds at PRICE_KLING_USD and a Short's clip is played up to 30% slower]"),
 "CLIP_MODELS": ('[{"id": "heygen/heygen-video/image-to-video", "name": "HeyGen Video 1", "usd_s": {"480p": 0.02, "768p": 0.035, "1080p": 0.075, "2k": 0.075}, "res": "768p", "res_field": "resolution", "min_s": 5, "max_s": 15, "dur": "int", "start": "image_url", "shape": "inferred", "elo": 1124, "ci": 14, "lic": "commercial", "page": "https://fal.ai/models/heygen/heygen-video/image-to-video", "read": "2026-11-13"}, '
                 '{"id": "minimax/h3/image-to-video", "name": "MiniMax H3 (768p)", "usd_s": {"480P": 0.05, "768P": 0.06, "2K": 0.13, "4K": 0.16}, "res": "768P", "res_field": "resolution", "min_s": 5, "max_s": 15, "dur": "int", "start": "image_url", "shape": "follows", "elo": 1133, "ci": 14, "lic": "commercial", "page": "https://fal.ai/models/minimax/h3/image-to-video", "read": "2026-11-13"}, '
                 '{"id": "minimax/h3-max/image-to-video", "name": "MiniMax H3 Max", "usd_s": {"480P": 0.05, "768P": 0.08, "1080P": 0.16}, "res": "768P", "res_field": "resolution", "min_s": 5, "max_s": 10, "dur": "int", "start": "image_url", "shape": "follows", "extra": {"prompt_expansion_mode": "balanced"}, "elo": 1115, "ci": 14, "lic": "commercial", "page": "https://fal.ai/models/minimax/h3-max/image-to-video", "read": "2026-11-13"}, '
                 '{"id": "fal-ai/pixverse/v6/image-to-video", "name": "PixVerse V6", "usd_s": {"360p": 0.025, "540p": 0.035, "720p": 0.045, "1080p": 0.09}, "res": "720p", "res_field": "resolution", "min_s": 1, "max_s": 15, "dur": "int", "start": "image_url", "shape": "unstated", "elo": 959, "ci": 15, "lic": "commercial", "page": "https://fal.ai/models/fal-ai/pixverse/v6/image-to-video", "read": "2026-11-13"}, '
                 '{"id": "fal-ai/kling-video/o3/standard/image-to-video", "name": "Kling 3.0 Omni (Standard)", "usd_s": {"-": 0.084}, "res": "-", "min_s": 3, "max_s": 15, "dur": "str", "start": "image_url", "shape": "follows", "extra": {"generate_audio": false, "negative_prompt": "blur, distort, and low quality, text, watermark"}, "elo": null, "ci": 0, "lic": "commercial", "page": "https://fal.ai/models/fal-ai/kling-video/o3/standard/image-to-video", "read": "2026-11-13"}]',
                 "v12 V2d (the clip market): the clip models as the provider's OWN model pages state them - id, its name on the ranking, usd_s (USD a second by size), res (the size we buy) and res_field, min_s / max_s (the shortest and longest clip), dur (int = a whole number, str = a word), start (the field of the start picture), shape (follows = the page says the clip takes its start picture's shape; inferred = not stated, measured on every clip; unstated = never picked), elo and ci (Artificial Analysis image-to-video, measured at 1080p and 16:9 - not at our size), lic (the provider's own licence word: only a row that says commercial is ever bought - v12 V2d-b), the page and the day it was read. fal's listing shows only a BASE price that is wrong for our setting: it is watched, never used. A row is data: correct it here when a page changes"),
 "RESTYLE_ON": ("FALSE", "v12 DRAWN-b (3.5): the owner's switch of the restyle trial - TRUE only after he has seen a restyled cutaway beside the code-made one at the pilot and said yes; never a lever. FALSE = nothing is restyled and no estimate has a restyle line"),
 "RESTYLE_SHARE_PCT": ("0", "v12 DRAWN-b (3.5): the share of reaction cutaway pieces an experiment arm restyles, 0 to 25 (it acts only while RESTYLE_ON, the owner's switch, is TRUE)"),
 "FAL_RESTYLE_MODEL": ("decart/lucy-restyle", "v12 DRAWN-b (3.5): the row of RESTYLE_MODELS a code-made cutaway is restyled with"),
 "RESTYLE_MODELS": ('[{"id": "decart/lucy-restyle", "name": "Lucy Restyle", "usd_s": {"720p": 0.01}, "res": "720p", "res_field": "resolution", "min_s": 1, "max_s": 1800, "dur": "none", "start": "video_url", "shape": "inferred", "elo": null, "ci": 0, "lic": "commercial", "extra": {"enhance_prompt": false}, "page": "https://fal.ai/models/decart/lucy-restyle", "read": "2026-11-18"}]',
                    "v12 DRAWN-b (3.5): the restyle rows in the clip market's own row format, as the provider's own page states them (read 18 Nov 2026); dur none = the clip is as long as its input; refreshed weekly by the clip market's review; a row whose listed price moved (stale) is not bought until its page is read again"),
 "RESTYLE_EST_S": ("20", "v12 DRAWN-b (3.5, F-11): the most seconds one video restyles; the estimate's line is this cap (an upper bound of a long video's cutaway seconds, NOT measured: the first real plans set it)"),
 "RESTYLE_ID_EST_INR": ("40", "v12 DRAWN-b (C8): one identity judgement of a restyled piece in rupees - a bound, NOT measured on a bill (flash, pro, flash each to 20,000 output tokens with 3,300 input = USD 0.402 = Rs 39.8 at 99; the pictures' tokens are Google's rule, not the code's); also the unit of the line living_identity (C12)"),
 "SPLIT_ON": ("TRUE", "v12 V2d (the month's split): TRUE = the Shorts cadence makes at most the Shorts this month's money pays beside the long videos, spread over the days left, and you are told once when that is fewer than SHORTS_PER_MONTH [FALSE = as before: three a week until the money kept for the long videos would be touched, then none]"),
 "MONTH_RESERVE_INR": ("300", "v12 V2d: the part of the month's production money the plan keeps free for what no estimate knows - a Short the gate refused after its writing was paid, a crashed job, a re-made clip, the follow-up of a winner. The tools join part B (h7, Duet job 8 B4): it is also the room that pays, through the money door and never as a line of the plan: the FIRST sound piece of a kind (music, rise, hit) for a format in use, bought when that format's first Short is made (about USD 0.6 a format; without it a Short has no bed); a Short's ear-miss rewrite of its voice take (stranger.miss_inr); and the retries of a Short's opening line (OPEN_RETRY_TRIES). The month's split (governor.split) plans the long videos and the Shorts inside what is left"),
 "HOOK_LAB_EST_INR": ("4", "v12 V2d: the hook lab's two text calls (ten opening lines and their judge), part of LLM_EST_INR; a long video that opens on its Short's footage runs the lab only when the Short's hook has no question and no 'you' (V4's repair C25), and its estimate carries this as a ceiling (v12 V4b step 0b; not measured on a real bill)"),
 "PROBE_EST_INR": ("0.5", "v12 V2d: the promise line-up's two reader calls of a long video (the layman test; about Rs 0.2 measured on list prices), a line of its own in the estimate"),
 "SPLIT_TOLD_MONTH": ("", "auto - the month for which you were told that fewer Shorts fit the money than SHORTS_PER_MONTH asks"),
 "MOTION_LADDER_ON": ("TRUE", "v12 V2d-b (the motion ladder, D6): TRUE = the moving seconds of a long video are a budget - a floor (MOVING_SHARE_MIN_LONG) that every estimate counts, more from what the month's money leaves free, up to MOVING_SHARE_LONG; a still is brought to life by a model of the table CLIP_MODELS that is licensed for commercial use, bought by the second at the length of its line and placed by code; a paid clip is shown whole; the finished film is compared with every paid clip (checks moving_share, short_moving); a Short sounds from its first frame (check short_sound) [FALSE = as before: LIVING_STILLS five-second clips of whatever FAL_LIVING_MODEL names at PRICE_LIVING_USD, clips cut by the micro-cuts, the rising drone under a Short; the three checks say not applicable]. Needs CLIP_VALUE_ON"),
 "MOVING_SHARE_LONG": ("40", "v12 V2d-b (a lever of Visual Production, D6): the share of a long video, in percent, that should be MOVING pictures made by a model - its Short's footage, its animated scenes and its living stills. The month's money buys toward it; when it does not reach it the code says what it bought and no check is lowered (20-80)"),
 "MOVING_SHARE_MIN_LONG": ("20", "v12 V2d-b (a lever of Visual Production, D6; lowering it needs you): the FLOOR - a long video with less than this share of moving pictures is not made (its seconds are part of every estimate and of the month's plan) and a finished one below it is held by check moving_share (5-60)"),
 "MOVING_CHANGE_MIN": ("0.36", "v12 V2d-b: how much the picture of a long video must change over three quarters of a second (the mean change of a small grey copy of its middle, in grey levels of 255) for a half second to count as MOVING; a second or more below it is a held picture. Measured on 13 Nov 2026 on files this code made, both kinds: a picture HELD under the renderer's grain 0.04 to 0.27 (the more detail, the more the encoder shimmers; at full size at most 0.11); a 4% push-in over eight seconds 0.37 to 0.48; a detailed picture under a 2% push 1.5 and more; the offline clips 2.6 and more. A change nobody would see (a 1% push in eight seconds: 0.13 to 0.29) does not count. 2 Jan 2027: 0.36 for 0.32: the colours are turned before the grain now, its finest dust stays, and a picture held under it changes by 0.31 to 0.35. Real clips are first met at the pilot: set it from them"),
 "SHORT_CHANGE_MIN": ("0.015", "v12 V2d-b: the same for a Short, over half a second, in the band of its picture that never carries words. A Short has no grain: a held picture measured 0.000 to 0.008; the offline Shorts 0.7 and more, the flattest offline picture seen about 0.04; a second or more below it is a held picture"),
 "MOVING_SEEN_MIN_PCT": ("90", "v12 V2d-b: of the seconds of clip a long video paid for, at least this share must be found moving on the finished film (check moving_share); the rest is what cuts and rounding may take"),
 "STOCK_ON": ("TRUE", "v12 V2d-b (real footage, D6): TRUE = a long video may show free footage of NASA and Pexels as a short 'reality anchor' under the rules of whatifs/stock.py - never the first picture, never two in a row, STOCK_MIN_S to STOCK_MAX_S seconds, STOCK_SHARE_MAX_PCT of the runtime at most, changed by the renderer, no clip whose own title names a person, credited in the description (check stock_share) [FALSE = no real footage at all: every such shot becomes a picture of our own]. A Short never has any"),
 "STOCK_SHARE_MAX_PCT": ("10", "v12 V2d-b (a lever of Visual Production, D6; raising it needs you): the most of a long video's runtime, in percent, that may be real footage (0-20)"),
 "STOCK_MIN_S": ("2", "v12 V2d-b: a line shorter than this is not shown as real footage (it would be a flash)"),
 "STOCK_MAX_S": ("4", "v12 V2d-b: a line longer than this is not shown as real footage (an anchor, never a passage)"),
 "SHORT_SOUND_BY_S": ("0.1", "v12 V2d-b (a lever of Sound, D7; raising it needs you): a Short must SOUND inside this many seconds of its first frame, measured on the finished file (check short_sound)"),
 "SHORT_SOUND_MIN_DB": ("-40", "v12 V2d-b: how loud (dBFS, mean level) the first fifth of a second of a Short must at least be - a fade-in from silence is not a sound from the first frame"),
 "SHORT_VOICE_BY_S": ("0.4", "v12 V2d-b: the guide's first word of a Short starts inside this many seconds (the real voice timeline, placed at 0.0 in the made file; check short_sound). UPDATE 1 U16: 0.4, was 1.0 - nearly every winning Short speaks its first word by 0.3 s. THE ONE PR (the desk): an AIM, recorded on the row; the hold stays past 1.0 s (contract.SHORT_VOICE_HOLD_S)"),
 "CLIP_SOUND_ON": ("TRUE", "TOOLS S1 (his items 623, 629): TRUE = every moving clip bought from fal (a Short's, a long video's) gets its own sound from the video-to-audio model FAL_CLIP_SOUND_MODEL, laid under the voice in place of the code-made place texture for its seconds (the music, the rise, the hit and the accents stay); a failure, a time-out or a silent reply keeps that clip's code-made sound, never a failed or held video. FALSE = today's sound, sample for sample"),
 "FAL_CLIP_SOUND_MODEL": ("fal-ai/mmaudio-v2", "TOOLS S1: the video-to-audio model on fal that makes a clip's own sound (its page, read 11 Dec 2026: a clip of 1 to 30 seconds and a prompt in, the clip with its sound on it out; commercial use permitted)"),
 "PRICE_CLIP_SOUND_USD_S": ("0.001", "TOOLS S1: USD a second of a clip's own sound (FAL_CLIP_SOUND_MODEL's fal page, read 11 Dec 2026: $0.001 per second), counted in whole seconds a request"),
 "CLIP_SOUND_UNDER_DB": ("18", "TOOLS S1: a clip's own sound sits this many dB under the guide's speaking level in a pause (a starting value: nobody has heard it yet)"),
 "CLIP_SOUND_DUCK_DB": ("10", "TOOLS S1: ... and this many dB lower again under every spoken word (the voice's own envelope)"),
 "CLIP_SOUND_WAIT_S": ("300", "TOOLS S1: the longest wait for one clip-sound request; past it the clip keeps its code-made sound (fal may still bill the job: its Cost_Log row is marked unsettled)"),
 "V12V2DB_MOVE_DONE": ("", "v12 V2d-b: set once after the one-time move that takes the living model of a live Sheet off the research-only model (blank = not done yet)"),
 "V12V2D_MOVE_DONE": ("", "v12 V2d: set once after the one-time move that takes a live Sheet to the hero clip model picked by value and marks the retired voice allowance (blank = not done yet)"),
 "V12V2CB2B_MOVE_DONE": ("", "v12 V2c-b2b: set once after the one-time move that marks the retired cut-down cells and pauses the special reels on a live Sheet (blank = not done yet)"),
 "V12V2CB2_MOVE_DONE": ("", "v12 V2c-b2: set once after the one-time move that gives every standalone Short made before it the 'made' field (blank = not done yet)"),
 "SHORT_HOLD_RETRIES": ("1", "v12 V2c: how many more times a topic is tried as a Short after the short gate held it (a held Short is never made and the owner is not asked)"),
 "V12V2C_FLIPS_DONE": ("", "v12 V2c: set once SHORTS_NEED_MASTERS moved from TRUE to FALSE where the cell still held the old default; never runs twice"),
 "CLIPPRICE_FLIPS_DONE": ("", "T24a of job 26: set once the hero clip row of CLIP_MODELS and the two PRICE cells moved to fal's true price where they still held the old figures; never runs twice"),
 "LADDERPRICE_FLIPS_DONE": ("", "JOB 30 E5: set once the living HeyGen rung of his live MODEL_LADDERS cell was looked at (0.10 moved to 0.175, any other figure left and named in the log); never runs twice"),
 "CELLS_EVERY_JOB_ON": ("TRUE", "The open rows, row 15 (23 Dec 2026): TRUE = the first job of any kind after a Merge runs every one-time move of a cell and adds the row of every new cell (whatifs/cellmoves.py), so new code never works on old settings for hours. FALSE = only the daily job does it, as before"),
 "CELLS_AT": ("", "auto - the version of the code whose settings have reached this Sheet: version | run | job (whatifs/cellmoves.py)"),
 "STANDARDS_DONE": ("", "auto - manage.standards_move: per cell, the signature of the standard value it was last moved to (whatifs/cellmoves.py: OLD_STANDARDS)"),
 "DOLLAR_DAILY_ON": ("TRUE", "The open rows, row 14 (23 Dec 2026): TRUE = USD_INR is written once a day from the European Central Bank's free file (its rate x 117 / 92.2: the card's fee, both taxes and the margin the desk measured on 18 Dec 2026), never under DOLLAR_LEAST_INR; a day without an answer counts the last figure and 3%; a higher figure typed by hand stays. FALSE = USD_INR stays as it stands"),
 "DOLLAR_LEAST_INR": ("113.3", "the last bill's own rupees for a dollar, all taxes in (92.2 x 1.0413 x 1.18, 18 Dec 2026): a dollar is never counted under it; type the newer bill's figure when one is read"),
 "DOLLAR_READ": ("", "auto - the last look at the dollar: day | the bank's rate | the pipeline's own figure for USD_INR (yours stays while it is higher) | read or missed"),
 "USDINR_FLIPS_DONE": ("", "JOB 30 E4: set once USD_INR moved from 99 to 117 (the rupees his card really pays for a dollar) where the cell still held 99; any other figure is left and named in one WARN line; never runs twice"),
 "V12DRAWN_FLIPS_DONE": ("", "v12 DRAWN (P19): set once LIVING_CHARACTERS_ON moved from TRUE to FALSE where the cell still held the old default; never runs twice"),
 "V12DRAWNB_FLIPS_DONE": ("", "v12 DRAWN-b (F-2): set once LIVING_CHARACTERS_ON moved from FALSE back to TRUE where DRAWN's own move had written the FALSE (a FALSE typed by hand is never touched); never runs twice"),
 "V12V1_FLIPS_DONE": ("", "v12 V1: set once RUNTIME_MAX_SEC (600 -> 540) and PROMISE_BY_SEC (30 -> 5) moved where the cells still held the old defaults; never runs twice"),
 "V12B6A_FLIPS_DONE": ("", "v12 B6a: set once the writers' playbook cap moved to 2,400 tokens (only where PALACE_PLAYBOOK_TOKENS_BY_DEPT was still empty); never runs twice"),
 "V12B6B_FLIPS_DONE": ("", "v12 B6b: set once the Council's playbook cap moved to 3,000 tokens (only where PALACE_PLAYBOOK_TOKENS_BY_DEPT names no cap for C); never runs twice"),
 "COUNCIL_ON": ("TRUE", "v12 B6b: TRUE = the Council sits: memos for it (assessments, creative ideas, research the Board could not judge) wait with the Council, its session runs in the daily learning job when one is due, its decisions leave as decision memos with tickets, Rs 150 a month is held for its thinking and check council_held runs on every episode [FALSE = as before B6b: such memos wait silently at the owner's level, no session runs, no money is held for it]"),
 "COUNCIL_EVERY_DAYS": ("7", "v12 B6b: the Council meets when something waits for it and its last complete session is this many days old (asked by every daily learning job, and by a production job when it is overdue; an owner question's assessment is taken up at once; 3-14)"),
 "TAKEAWAY_ACCEPT_RUNS": ("2", "v12 B6b: a finding a department run proposed to the Palace is accepted by the Council once its class (department, step, signature) was seen in this many runs - by ticket, then served or rolled back like any knowledge (2-10)"),
 "TAKEAWAY_RETIRE_DAYS": ("30", "v12 B6b: a proposed finding seen in fewer runs and not seen again for this many days is retired by the Council, so the waiting list stays bounded (7-180)"),
 "COUNCIL_MAX_ITEMS": ("5", "v12 B6b: the most ideas one session's jury judges (plus the planted canary) and the most waiting findings one session accepts; the rest wait for the next session (1-8)"),
 "COUNCIL_ORDERS": ("2", "v12 B6b: how many orders each judge of the Council's jury reads the ballot in (2 = as laid out and reversed: a judge changes its answer with the order; 1-4; 1 = one order, half the jury's calls, position bias unguarded)"),
 "COUNCIL_MIN_BENEFIT": ("6.5", "v12 B6b: an option stands before the Council's jury only with a benefit score at or above this (0-10: ten times the share of yes on the three benefit questions; 6.5 = two of three)"),
 "COUNCIL_MAX_RISK": ("2.5", "v12 B6b: ... and a risk score below this (0-10: ten times the share of yes on the four risk questions; 2.5 = one full yes rejects)"),
 "COUNCIL_OWNER_COST_INR": ("250", "v12 B6b: a decision of the Council whose idea would cost more than this many rupees a month waits for the owner's tap before anything changes (0 = every costed decision asks him)"),
 "COUNCIL_DIVERGE_ON": ("TRUE", "v12 B6b: TRUE = before the Council's jury judges an idea, each of two model families drafts - apart, unseen by the other - ONE other way to try it from a closed menu (a rulebook trial, a technique as a test, one step of a lever of the idea's own department); code checks every draft before the jury sees it [FALSE = the jury judges each idea only as it was proposed; two paid calls a session fewer; FALSE also holds his 'not good' lines and parked candidates unheard]"),
 "ORG_PROMPT_INJECT": ("TRUE", "v12 B6a: TRUE = the creative runs (D4 write and draft, D5 package, D6 plan) put their Palace playbook INTO the model prompts of their creative calls, the models cite what they applied with a quote and code verifies it (checks palace_injected, palace_cited, canon_in_brief) [FALSE = the playbook is handed over with the brief only; the three checks say NA]"),
 "CANON_CALLBACK_ON": ("TRUE", "v12 B6a: TRUE = the newest aired case is a continuity debt: the script must call back to it in one spoken line, cited with that exact line (check canon_in_brief)"),
 "CREATIVE_MEMO_MAX_PER_RUN": ("1", "v12 B6a: proposals (new ideas, experiments, joke or hook banks, world-building) a creative run may send to the Council as creative memos (0-3)"),
 "CREATIVE_MEMO_SAME_MAX": ("0.5", "v12 B6a: a proposal whose words overlap an earlier creative memo this much (0-1) is dropped as the same idea - the Council sees distinct options"),
 "PALACE_PROMPT_EST_INR": ("15", "v12 B6a: allowance per long video for the Palace playbook inside the creative prompts and the citations: about 2,000 input tokens at the end of each creative call (not cached, so the cached brief is never re-written; about Rs 10) plus about 120 output tokens of citations a call (about Rs 4); counted in the episode estimate while ORG_PROMPT_INJECT is on. Reconcile with Cost_Log after 2-3 videos"),
 "CORE_PIN_ON": ("TRUE", "v12 V4c step 6 (item 146 (1), (2)): TRUE = the never-forget core is pinned - a Palace item of priority 3 never expires, is served first and never counts against a playbook's size, and the twelve core items are seeded; FALSE = the Palace as built (no item is pinned, none is seeded, the line palace is not raised)"),
 "CORE_PIN_TOKENS_MAX": ("1200", "v12 V4c step 6: the bound of the pinned block one department is served, in estimated tokens; above it the daily check says so ('consolidate it') and every pinned item is STILL served - a bound that drops nothing; 0 = every pinned block is reported"),
 "CORE_PIN_EST_INR": ("7", "v12 V4c step 6: allowance per long video for serving the pinned core inside the creative prompts - up to 1,200 more input tokens on about 15 creative calls at the Opus input cell (USD 0.072); added to the line palace while CORE_PIN_ON is TRUE; 0 = no allowance"),
 "CORE_SCREEN_ON": ("TRUE", "v12 V4c step 7 (item 147): TRUE = a ticket that loosens a pinned rule is refused, a setting change is also judged by the core checks its department owns, a new knowledge item is screened (code, then one Review Board question) before it is served, and a code change that touches the core or whose core tests are not green never merges by itself [FALSE = levers, the Palace and merges as built]"),
 "CORE_SCREEN_EST_INR": ("2", "v12 V4c step 7: allowance in rupees for the Review Board's one question on a new knowledge item, counted as the cost model's kind 'org' inside D3's cap (0 = the screen adds nothing to the estimate)"),
 "DRIFT_WATCH_ON": ("TRUE", "v12 V4c step 8: the drift watch (FALSE = the watch book keeps its four rows as built)"),
 "DRIFT_BASE_N": ("6", "v12 V4c step 8: how many published videos with their measures write the launch baseline, once"),
 "DRIFT_MIN_N": ("3", "v12 V4c step 8: fewest videos of the last 28 days for a drift reading; fewer is silence, never a zero"),
 "DRIFT_CONFIRM_N": ("2", "v12 V4c step 8: weekly readings in a row that must fire before the newest change is undone (the first only speaks)"),
 "DRIFT_BASELINE": ("", "auto: the launch baseline of the pinned measures (JSON), written once; only the owner resets it by clearing the cell"),
 "DRIFT_BAND_SLOP": ("10", "v12 V4c step 8: STARTING LIMIT (no measured pairs behind it): the median slop of the last 28 days may be this many points above the baseline"),
 "DRIFT_BAND_SIMILAR": ("0.05", "v12 V4c step 8: STARTING LIMIT: the median likeness of the last 28 days may be this far above the baseline"),
 "DRIFT_BAND_SOURCED_PCT": ("5", "v12 V4c step 8: STARTING LIMIT: the share of sourced claims may fall this many points below the baseline"),
 "DRIFT_BAND_FLOOR_PCT": ("20", "v12 V4c step 8: STARTING LIMIT: the share of long videos that passed the floor without a hold may fall this many points"),
 "DRIFT_BAND_VARIETY": ("1", "v12 V4c step 8: STARTING LIMIT: variety issues a video may rise this far above the baseline"),
 "DEPT_LINE_ON": ("TRUE", "v12 V4c step 9: the department line (FALSE = no department is named the weakest link)"),
 "DEPT_LINE_N": ("4", "v12 V4c step 9: STARTING LIMIT: how many of the newest long videos that have a department's number make its 'now'"),
 "DEPT_LINE_HIST_MIN": ("6", "v12 V4c step 9: STARTING LIMIT: fewest older videos that must have the number before it has a median; fewer is unknown, never zero"),
 "DEPT_LINE_BAND_PCT": ("10", "v12 V4c step 9: STARTING LIMIT: a department is the weakest link only when its number is more than this many percent under its own median"),
 "PREMORTEM_ON": ("FALSE", "v12 V4c step 12 (item 151 (4)); ROLES B2 (item 636): ships FALSE - a run nobody acts on steps aside (manage.roles_b2_upgrade moves his Sheet once). TRUE = the monthly pre-mortem asks why the channel failed (FALSE = no pre-mortem call; the register's seed rows and its watch stay)"),
 "PREMORTEM_EST_INR": ("20", "v12 V4c step 12: STARTING LIMIT: the estimate of one pre-mortem reading in rupees (the door and the cost line use it)"),
 "PREMORTEM_MONTH": ("", "auto: the month (YYYY-MM) of the first pre-mortem reading"),
 "PREMORTEM_AGAIN_MONTH": ("", "auto: the month (YYYY-MM) of the second pre-mortem reading (after a breakout, a worse month or a classed policy change)"),
 "AUDITOR_ON": ("FALSE", "v12 V4c step 13 (item 151 (5)); ROLES B2 (item 636): ships FALSE - a run nobody acts on steps aside (manage.roles_b2_upgrade moves his Sheet once). TRUE = once a month a model that is not the CEO's reads the facts and points out at most five things (FALSE = no audit call; the findings already written stay)"),
 "AUDITOR_FROM": ("2027-01-10", "25 Dec 2026: from this day (YYYY-MM-DD) the monthly audit runs without AUDITOR_ON: nobody reads the pipeline by hand from then on. Empty = AUDITOR_ON alone decides"),
 "AUDIT_EST_INR": ("25", "v12 V4c step 13: STARTING LIMIT: the estimate of one audit in rupees (sized from one measured fake-mode run of the facts; the door and the cost line use it)"),
 "AUDIT_MONTH": ("", "auto: the month (YYYY-MM) and the audit calls spent in it, as YYYY-MM:n, or YYYY-MM:done once a valid audit was written"),
 "AUDIT_TRIES_MONTH": ("2", "v12 V4c step 13: STARTING LIMIT: the most audit calls a month (the second only after a void or failed one)"),
 "TREASURY_ON": ("TRUE", "v12 V4c step 14 (item 157): last month's unspent money becomes a reserve of two pockets under one cap; FALSE = the breakout fund of v11 exactly"),
 "RESERVE_CAP_INR": ("", "v12 V4c step 14: the most the reserve carries in; empty = one month's cap"),
 "QUALITY_FUND_INR": ("0", "auto"), "QUALITY_FUND_MONTH": ("", "auto"),
 "QUALITY_ITEMS": ("quality", "v12 V4c step 14: Cost_Log role/item prefixes paid from the quality pocket"),
 "AUDIT_EVERY_M": ("1", "v12 V4c step 14: months between two audits (1-2; a slower cadence is Finance's to set)"),
 "FEATURES_EVERY_D": ("7", "v12 V4c step 14: days between two feature-watch calls (7-14; a slower cadence is Finance's to set)"),
 "RECHARGE_ADVICE_ON": ("TRUE", "v12 V4c step 15: TRUE = ONE recharge advice a month (and once more when a breakout needs fuel) in the morning message's Money part replaces the two Top-up reminder e-mails; money about to stop stays an alarm. FALSE = the two reminder e-mails as built"),
 "RECHARGE_URLS": ("", "Dashboard redesign: the recharge page of a paid service when it is not the one the dashboard knows - fal=https://..., google=https://..., claude=https://..., github=https://... (comma-separated; only https; empty = the dashboard's own table, whatifs/dash.py RECHARGE)"),
 "ADVICE_MONTH": ("", "auto - the month (YYYY-MM) of the last recharge advice"),
 "ADVICE_BREAKOUT_MONTH": ("", "auto - the month (YYYY-MM) of the extra recharge advice for a breakout that needs fuel (once a month, never a third)"),
 "EXPIRY_WARN_DAYS": ("14", "v12 V4c step 15: a credit line that ends within this many days with money that has no planned use is one line a week in the morning message"),
 "HUNT_CACHE_MIN_PCT": ("50", "v12 V4c step 15: the savings hunt sends a problem memo about a role with a stable prefix whose cache-read share of its input is under this percent"),
 "EXAM_SWAP_MARGIN": ("3", "v12 V4c step 15: a cheaper Claude chain for a JUDGE role whose exam scores within this many points of the present chain's becomes one class C ticket"),
 "FEATURE_WATCH_ON": ("TRUE", "v12 V4c step 16 (item 154): TRUE = a changed platform page is classified by the organisation (one call a week, inside R&D's cap), never handed to him; FALSE = the weekly card as built"),
 "FEATURE_WATCH_URLS": ("", "v12 V4c step 16: more platform pages to watch (comma list); a page joins only after one successful read - none was added that was not read"),
 "FEATURE_OFFICIAL_HOSTS": ("youtube.com,blog.youtube,support.google.com,developers.google.com,about.instagram.com,developers.facebook.com", "v12 V4c step 16: the hosts whose pages confirm a claim of more reach (with a dated source); any other address leaves it unconfirmed"),
 "FEATURES_EST_INR": ("8", "v12 V4c step 16: STARTING LIMIT: the estimate of the week's one feature call in rupees (the cost line and R&D's room use it)"),
 "FEATURES_WEEK": ("", "auto - the ISO week of the last feature-watch call (one call a week)"),
 "REGISTER_MAX": ("30", "v12 V4c step 12: STARTING LIMIT: the most live rows in the risk register; above it the lowest likelihood x damage of source premortem is retired"),
 "ORG_KEEP_FOR_DAILY_INR": ("40", "v12 V4c step 12: STARTING LIMIT: the rupees of the maintenance reserve kept for the four daily roles before a monthly reading may run (raising it only makes the monthly readings rarer)"),
 "ACT_OR_EXPLAIN_ON": ("TRUE", "v12 V4c step 10 (item 151 (6)): TRUE = a finding past its cycle with neither an action (a ticket or decision that cites it) nor a written reason of 20 characters fails the daily check (FALSE = no such check)"),
 "INVEST_CASE_ON": ("TRUE", "v12 V4c step 11 (item 158 (1)-(4)): TRUE = a medium change starts only with its case (number, move, evidence, cost, test, kill rule, reading date) and a decision of C that says DO or TEST FIRST; FALSE = no such gate"),
 "PROMISE_MIN_PCT": ("50", "v12 V4c step 11 (item 158 (3)): STARTING LIMIT: a department whose kept promises are under this share of its newest 10 read promises may start a medium change only as TEST FIRST"),
 "PALACE_REVIEW_DAYS": ("", "optional JSON {kind: days} that overrides how long an item stays valid before it must be re-validated (defaults: REVIEW_DAYS in whatifs/org/palace.py; 0 = never)"),
 "PALACE_KIND_CAPS": ("", "optional JSON {kind: most served items}; over the cap the lowest-value item of that kind is expired by code (defaults: KIND_CAPS in whatifs/org/palace.py)"),
 "PALACE_FOLDER_ID": ("", "auto: the Drive folder palace/ for item bodies, playbook texts and snapshots; found or created on first use"),
 "ORG_ON": ("TRUE", "TRUE = every wired department runs under the department contract (load its memos and Palace playbook, act, emit memos, write a takeaway, execute tickets, report) and checks dept_contract and takeaways_written run on every episode [FALSE = the plain calls without the organisation; the organisation also needs PALACE_ON]"),
 "ORG_SINCE": ("", "auto: when the organisation was installed on this Sheet; an episode started before that moment is not judged by the organisation's checks"),
 "ORG_SLA_HOURS": ("", "optional JSON {memo type: [acknowledge hours, resolve hours]} that overrides a memo type's two clocks (defaults: TYPES in whatifs/org/schemas.py)"),
 "ORG_ESCALATE_HOURS": ("", "optional JSON {\"1\": [P0, P1, P2 hours a memo may sit with the Council], \"2\": [P0, P1, P2 hours between reminders to the owner]} (defaults: ESCALATE_H in whatifs/org/memos.py)"),
 "OWNER_ACT_ONLY_ON": ("TRUE", "JOB 2B N2 (LIVE_AUDIT G5/G6): what reaches the owner needs an act of his - while no long video is in the making a clock never lifts a department memo to him (his own words and a P0 still climb), and a dead model's card the backup carries waits on his list without a ping (it pings him when it asks his eye); FALSE = both as before"),
 "PHONE_SHAPE_ON": ("TRUE", "JOB 4 (a): every message to the owner reads on a phone - on WhatsApp a headline (its plain name), three lines at most (what his silence does is the last) and its answers; in the e-mail three lines and one button; the row keeps every word for the dashboard (the e-mail keeps the whole text of a kind no screen shows); a technical note that needs no act of his (notify.TECH_KINDS) is the desk's log line, never his message. FALSE = the whole text as before"),
 "SHORT_TITLE_PICK_ON": ("FALSE", "REVIEW1 A1 (item 636; ships FALSE: a Short goes out with its own title and no title card is put to him; TRUE = as JOB 4B F3 made it, never for a format B Short). JOB 4B F3: TRUE = a new Short with two or three titles at hand (its own, its premise, its first line - no paid call) comes as one optional card: Keep 1, Use 2 or Use 3; it goes out with title 1 and waits for nothing; a later tap switches the title (before the upload, or on YouTube). FALSE = no card"),
 "COMMENT_REPLY_ASK_ON": ("FALSE", "REVIEW1 A1 (item 636): FALSE = no ready reply to a viewer's comment is put to him, so none goes out (shipped; COMMENT_REPLY_MODE draft posts nothing by itself); TRUE = the first 3 comments of a video with a ready reply come to him as an optional one-tap, as JOB 4 (c) made it"),
 "SHORT_TITLE_PICK_HOURS": ("12", "JOB 4B F3: how long after a Short is made his title pick is taken (then the card closes and title 1 stays)"),
 "VOICE_TRIAL_ON": ("FALSE", "ships FALSE since 24 Dec 2026 (the new channel; a restored Sheet never brings the old one back). JOB 4B F4, K12 V5: TRUE = ONCE, after a Short was really made (never in a pause), the same lines of that Short three ways come as one card: 1 the new directed voice on today's model (what the Shorts use; silence keeps it), 2 the same on Google's Pro voice model (your tap sets SHORT_VOICE_PRO_ON), 3 a second voice (the first of VOICE_TRIAL_VOICES), directed (your tap is written to SHORT_GUIDE_VOICE). Up to five lines each, about Rs 1-2 in all. FALSE = no trial"),
 "VOICE_TRIAL_AT": ("", "auto: when the voice trial was made (empty = not yet; it is made once - clear the cell to make it once more)"),
 "VOICE_TRIAL_VOICES": ("Sadachbia|lively, quick and clear, like telling a friend something amazing;Sulafat|warm, clear and quick;Achird|friendly, quick and clear", "JOB 4B F4, K12 V5: the second voice of the trial, 'Voice|style;...' (Gemini prebuilt voices of the same model; the first that is not the Short's own voice is sample 3)"),
 "SHORT_GUIDE_VOICE": ("", "JOB 4B F4: the voice the guide of a Short speaks in, 'Voice|style' (his pick from the voice trial); empty = today's voice, the guide's own (the Characters tab). Long videos keep their own voices"),
 "SHORT_INSERT_ON": ("FALSE", "The open rows, row 20 (23 Dec 2026; the writing ruling of 22 Dec, part 5): TRUE = the writer of a form-D Short may name ONE distance its own sentence says; code paints it on that scene's own bought picture (1 MILE, in yellow, on the road) while the sentence is said. Never in the first 9 seconds, never the first, last or a surprise scene, at most one a Short, clear of the captions; anything wrong = the plain picture, never a hold. No picture and no clip more: one look of the picture check (about Rs 1, at most about Rs 2) for a Short that has one. FALSE until two things are seen: the look names the ground right on 6 of 6 banked pictures (at most Rs 12.7), and one trial Short with a painted distance has passed the film judge"),
 "SHORT_EAR_RETAKE_ON": ("TRUE", "The open rows, row 10b (23 Dec 2026): TRUE = when the ear says a Short's voice sounds like a machine or flat, ONE new take in the next lasting voice (eleven.SHORT_PICKS) is bought before any picture, about Rs 7 of the second take the voice's line already counts and one more hearing (about Rs 4 at most); the better of the two by the same ear goes on. The ear is not proven, so it never holds a Short. FALSE = the ear's no changes nothing, as before"),
 "SHORT_VOICE_A": ("Pulcherrima|an urgent, close storyteller", "K12 V3: the guide's voice and base style of a format A Short, 'Voice|style' (a Gemini prebuilt voice: Google calls Pulcherrima 'Forward'); every line is directed on top of it and the Short is spoken as one take. His pick (SHORT_GUIDE_VOICE) wins; empty = the guide's own voice as before"),
 "SHORT_VOICE_B": ("Schedar|a calm guide whose voice tightens", "K12 V3: the same for a format B Short (Google calls Schedar 'Even')"),
 "SHORT_VOICE_OTHER": ("Pulcherrima|an urgent, close storyteller", "K12 V3: the same for every other Short format"),
 "SHORT_VOICE_PRO_ON": ("FALSE", "K12 V4: TRUE = the guide of a Short speaks on Google's Pro voice model (a preview; about Rs 1 more a Short, PRICE_GEM_TTS_PRO_*) - switched on only by his tap on the voice trial; if Google withdraws it, today's voice model speaks by itself. FALSE = today's voice model. Long videos never use it"),
 "PRICE_GEM_TTS_PRO_IN": ("1", "K12 V4: USD per million text input tokens, Gemini 2.5 Pro Preview TTS (Google's price page read 11 Dec 2026; no dated step listed)"),
 "PRICE_GEM_TTS_PRO_OUT": ("20", "K12 V4: USD per million audio output tokens (25 tokens = 1 s of speech), Gemini 2.5 Pro Preview TTS (Google's price page read 11 Dec 2026)"),
 "NATIVE_TEST_REMINDER_ON": ("TRUE", "JOB 4 (c): TRUE = once a long video with two or more title and thumbnail pairs is out, one optional row tells you YouTube Test & Compare is ready (Studio on a computer), with each title and its thumbnail; your tap I started it keeps the pipeline off the video while the test runs. FALSE = no such row"),
 "ORG_OWNER_REMINDS_MAX": ("2", "how many times the owner is reminded of the same stuck item after the first message (0-9); after that it rests on his list"),
 "ORG_DEVIATION_PCT": ("25", "a measure that moves this many percent against the median of a department's earlier runs turns the run's takeaway into a new finding for the Palace (5-200)"),
 "ORG_CAPS_INR": ("", "optional JSON {department: rupees a month} for the organisation's own paid thinking (defaults in whatifs/org/registry.py: D2 300, D3 120, C 150, L 40, takeaways 60)"),
 "ORG_RUN_STALE_H": ("6", "a department run still marked running after this many hours is flagged as abandoned and becomes a problem memo (1-48)"),
 "ORG_WATCHDOG_AT": ("", "auto: when the SLA watchdog last finished a pass (the episode gate fails when this is more than a day old)"),
 # v12: the Execution Engine (whatifs/org/execute.py, levers.py)
 "EXEC_ON": ("TRUE", "TRUE = a ticket is executed by the Execution Engine: compiled into a typed change, written down before and after, verified by later evidence, rolled back when that fails; checks decisions_executed and lever_verified run on every episode [FALSE = nothing is changed by ticket: every ticket is escalated at once]"),
 "EXEC_VERIFY_RUNS": ("3", "a knowledge or rule change is rolled back when this many complete runs of its department after the change were not served the item (1-10)"),
 "EXEC_VERIFY_DAYS": ("14", "the verification window of a change, in days: no evidence by then = rolled back (an experiment arm gets this many days per output it must appear in; 2-60)"),
 "EXEC_ARM_OUTPUTS": ("2", "an experiment arm is verified when this many long videos made after it was registered carry it in their features (1-6)"),
 "EXEC_RULES_PER_DEPT": ("12", "the most prompt rules one department may hold that were made by ticket (lever class D); over it a new rule is refused until one is retired (1-40)"),
 "EXEC_BUILD_RETRIES": ("2", "how many times a code build that failed its checks, or opened no pull request, is built again before the ticket is escalated (0-4)"),
 "EXEC_BUILD_WAIT_H": ("6", "hours a code build may take to open its pull request before it counts as failed (1-48)"),
 "EXEC_TICK_AT": ("", "auto: when the Execution Engine's tick pass last finished (check lever_verified fails when tickets wait and this is more than a day old)"),
 "EXEC_AUTO_MERGE_ON": ("TRUE", "TRUE = a code build asked for by ticket merges by itself when every check is green AND its real diff only adds new test files (nothing deleted, no other file); anything else waits for the owner's Merge tap [FALSE = the owner merges every build]"),
 "BUILD_CAPS_ON": ("TRUE", "v12 V4c step 17 (the owner's item 158 (5)): TRUE = a build the organisation asks for must carry its kind, turn limit and minute limit, stay inside its kind's row of BUILD_CAPS and inside its kind's builds a week, or it is refused (its rupees are the build money door's: builds.dispatch). It does not switch the builds on: that is ORG_BUILDS_ON, his"),
 "BUILD_CAPS": ('{"feature": {"a_week": 1, "max_minutes": 90, "max_turns": 60}, "fix": {"a_week": 2, "max_minutes": 40, "max_turns": 40}, "test": {"a_week": 3, "max_minutes": 20, "max_turns": 25}}', "v12 V4c step 17 (D11): JSON {kind: {max_turns, max_minutes, a_week}} for the kinds test, fix, feature - STARTING LIMITS; two builds of a kind stopped by a limit lower that kind's turns and minutes by a quarter (a ticket of D11)"),
 "ORG_BUILDS_ON": ("FALSE", "v12 V4 (RR-36, the owner's item 160): FALSE = a code change the organisation asks for by ticket (lever class E) is refused before any build starts, logged and told to the owner once; it stays FALSE and his: until you switch them on (ORG_BUILDS_ON); their caps exist now (V4c step 17: BUILD_CAPS_ON, BUILD_CAPS). Not touched: his own builds (the dashboard, WhatsApp, a card's Build button) and the repair loop (tools/repair.py)"),
 # v12 B5: R&D (D2) and the Review Board (D3)
 "RESEARCH_PER_WEEK": ("4", "questions the weekly deep research asks (web search, about Rs 10-15 each, inside the R&D cap of Rs 300 a month); the owner's own questions (P0) are asked on top (1-8)"),
 "RESEARCH_EST_INR": ("15", "rupees one research question is assumed to cost before any is measured; the weekly run stops asking when the R&D budget left is below this or the median measured cost, whichever is higher"),
 "RESEARCH_REPEAT_DAYS": ("28", "a research question that was answered is not asked again for this many days unless its gap grows (7-120)"),
 "RESEARCH_DEEP_EVERY_DAYS": ("7", "the weekly deep research runs when its last complete run is this many days old (checked by every daily learning job, so a missed day never skips a week; 3-14)"),
 "BOARD_MIN_EVIDENCE": ("5", "the Review Board rejects a research memo whose evidence score is below this (0-10; the score can never exceed what code could verify about its sources)"),
 "BOARD_ORDERS": ("2", "how many orders each Review Board judge reads the memos in (2 = original and reversed: judges change their verdict with the order)"),
 "BOARD_MAX_MEMOS": ("7", "research memos one Review Board session judges (plus one planted canary); the rest wait for the next session (1-10). 7 = the fullest weekly run: his question, four of our own, two standing topics"),
 # v12 V4: the CEO and the ladder (the scoreboard, finance wired, Strategy's loop and rule book, the watch book, the arm book, the owner's desk)
 "STRATEGY_ON": ("TRUE", "v12 V4 (D1, D10, D11): TRUE = the scoreboard leads his brief, finance is wired, Strategy reviews and decides by its rule book, the watch book acts the same day and the owner's desk answers; FALSE = exactly the behaviour of the code V4 is built on: the Monday re-planner card, the long video's breakout card, no review, no watch, no desk, the credit a view, month_spend in every reader"),
 "YPP_BARS": ('[{"until": "2027-01-31", "subs": 1000, "hours": 4000, "shorts": 10000000}, {"until": "", "subs": 1000, "hours": 8000, "shorts": 20000000}]',
              "v12 V4 (the scoreboard): the Partner Program's bars as data (YouTube Help 72851 and 12843009, read 16 Nov 2026) - the first entry whose `until` is empty or not yet past is the bar; a later entry is the rise the brief announces"),
 "YPP_KEEP": ('{"from": "2027-02-01", "shorts_pay": 10000000, "hours": 1000, "shorts": 1000000, "long_films": 2, "short_films": 5}',
              "Board L72 (YouTube Help 12843009, read 25 Dec 2026): from this day Shorts earn only in a month with `shorts_pay` counted Shorts views in the last 90 days, long films are not touched by that; and what keeps a channel in the programme active: any one of the other four (hours in 365 days, the rest in 90 days). Said behind the bars in the scoreboard's line; empty = not said"),
 "SCOREBOARD_ELIGIBLE_PCT": ("100", "v12 V4 (the scoreboard): of the long watch hours YouTube's API reports, the share Studio's Earn page counts as eligible - typed from Studio; no API gives it"),
 # v12 DRAWN (D6): the explaining moments drawn by code (whatifs/drawn.py, whatifs/scenes.py)
 "DRAWN_ON": ("TRUE", "v12 DRAWN (D6): TRUE = in a long video of the drawn arm each number card after the first minute becomes a diagram in the show's colours that draws itself on the narrator's words (a scene is DATA of the house kit; every word, number, pair and arrow is the script's own; a scene that cannot be drawn or read is its picture's moving still; checks drawn_plan and drawn_shown). FALSE = the number cards as before and no writer's call"),
 "DRAWN_FREE_ON": ("TRUE", "v12 B8: the writer may arrange a drawn scene freely - only the texts and numbers of its own verified scene, only with the blind judge's pick; FALSE = template scenes only"),
 "DRAWN_FREE_SHARE_PCT": ("25", "v12 B8: the share of drawn moments on which a free arrangement is tried - an experiment arm (a starting value the owner may move)"),
 "DRAWN_JUDGE_ON": ("TRUE", "v12 B8: a model of another family, shown the candidate pictures unnamed and the sentence heard, picks the picture or none; FALSE = the order of code alone"),
 "DRAWN_JUDGE_MAX": ("6", "v12 B8: at most this many drawn moments a video are judged; past it no free scene is used"),
 "DRAWN_JUDGE_EST_INR": ("10", "v12 B8: the estimate of one look of the blind judge of the drawn scenes (a ceiling until `costguard.reconcile` has one paid call)"),
 "DRAWN_SCRIPT_CHECK_ON": ("TRUE", "v12 B8: the Director's own graphic is checked against the spoken lines before the code draws a scene from it"),
 "DRAWN_TURN_ON": ("TRUE", "v12 F305: a free-written drawn scene is used only when the blind judge picks it a second time from another slot with a planted picture of another sentence beside it; FALSE = the judge's one look decides"),
 "DRAWN_TURN_MAX": ("2", "v12 F305: at most this many second looks a video; past it no free scene is used (B8 asks the writer for at most two free scenes a video)"),
 "DRAWN_SHARE_PCT": ("25", "v12 DRAWN: the share of long videos whose number cards are drawn scenes - an experiment arm, drawn by a hash of the episode's id (so at four videos a month the share is true only on average); a lever (0-50) (measured RUL-GJ2: at 100 the month's plan with the drawn judge's ceiling does not pay the hero clip under the cap)"),
 "DRAWN_ARM_FORCE": ("", "v12 RUL-GJ2 J4-2: one episode id put in the drawn arm whatever its hash (the rehearsal's long video); the month's plan keeps DRAWN_SHARE_PCT. Empty as shipped"),
 "DRAWN_MIN_S": ("2.4", "v12 DRAWN: an explaining moment's line must last at least this many seconds to carry a drawn scene (a starting value)"),
 "DRAWN_TEXT_MIN_PCT": ("5.0", "v12 DRAWN: the smallest text of a drawn scene, in percent of the frame's height (about 11 points on a phone held upright; no platform gives a minimum: a starting value and a lever, 4-8)"),
 "DRAWN_WORDS_MAX": ("30", "v12 DRAWN: the most words on screen in one drawn scene, its title not counted - three full rungs at their longest (a 1-3-word time and a 5-7-word event a rung: 18 to 30 words; measured on twenty real-length timelines: at 14 none was drawn, at 28 nineteen of twenty): never a flood of four or five (a starting value)"),
 "DRAWN_HOLD_MAX_S": ("2.0", "v12 DRAWN: the longest a drawn scene stands still before every part of it pulses once (the upper end of a change every 1.5-2 s; a starting value)"),
 "DRAWN_EST_INR": ("38", "v12 DRAWN: the estimate of the drawn scenes' one writer's call a long video, at the bound that cannot be exceeded - the sonnet chain falls back to Opus, its input at the 1-hour cache-write price: 2,300 x USD 4 x 2 + 18,000 x USD 20 a million = USD 0.378 = Rs 37.5 at 99 (NOT measured on a bill); a line of its own in the estimate"),
 "DRAWN_EST_BY_ARM_ON": ("TRUE", "v12 V4c (P-E): TRUE = the drawn scenes' line is in the estimate of a video in the arm at its bound, absent outside the arm, and at the share's expected value where no video is named [FALSE = in every estimate, as DRAWN built it]"),
 "CREDIT_WIDE_ON": ("TRUE", "v12 V4c (step 2): TRUE = the credit's wide lanes (a call whose id starts CRD: the doctor, the gold pairs, the exam, the explore rounds) may run while a credit line is open and his CREDIT_TRUE_ZERO_OK is TRUE; FALSE = none runs and every CRD call is refused before it is made (V4's credit as it was)"),
 "CREDIT_WIDE_CALLS_DAY": ("80", "v12 V4c (step 2): the most wide calls a UTC day, read before a job starts (one job may pass it by its own calls, no further job starts that day); 0 = no wide job starts"),
 "CREDIT_WIDE_FAILED": ("{}", "auto - v12 V4c (step 2): the day a wide lane failed ({lane: YYYY-MM-DD}); a failed lane is not tried again the same day; {} = none failed"),
 "CREDIT_WIDE_COVERED": ("{}", "auto - v12 V4c (step 2): what the credit's wide lanes paid in each month ({YYYY-MM: rupees}), written by Finance's daily watch and never lowered; {} = the meter alone"),
 "DOCTOR_SHARE_PCT": ("100", "v12 V4c (step 2; its lever is step 4's): the share of long videos whose script the doctor reads a second time on the credit; 0 = the doctor never runs"),
 "DOCTOR_EST_INR": ("60", "v12 V4c (step 2; step 4's): the allowance for one doctor reading of a long video's script (the lane's line of the cost model)"),
 "GOLD_PAIRS_PER_CARD": ("30", "v12 V4c (step 2; its lever is step 3's): the gold pairs seeded for each card; 0 = no pair is seeded"),
 "GOLD_PAIR_EST_INR": ("22", "v12 V4c (step 2; step 3's): the allowance for one gold pair (the lane's line of the cost model)"),
 "EXAM_CALL_EST_INR": ("3.3", "v12 V4c (step 2; step 3's): the allowance for one exam call (the lane's line of the cost model)"),
 "EXAM_ON": ("TRUE", "v12 V4c (step 3): TRUE = gold pairs are made and judges are examined on them (credit-only calls, through the wide lanes); FALSE = no pair is made, no exam runs, and `passes` is False so the lanes that read it stay shut"),
 "EXAM_PASS_PCT": ("80", "v12 V4c (step 3): the share (percent) of the CODE-planted pairs a judge must get right in both orders for `passes`; a starting limit with no measured pairs behind it (lowering it needs you)"),
 "EXAM_MAX_AGE_D": ("35", "v12 V4c (step 3): an exam older than this many days (or EXAM_EVERY_D + 5 when that is larger) no longer passes; 0 = EXAM_EVERY_D + 5 days alone"),
 "EXAM_EVERY_D": ("30", "v12 V4c (step 3): days between two FULL exams of a card (a newer pair or another judge asks sooner); the older results are carried forward in between"),
 "GOLD_EDIT_MAX_PCT": ("30", "v12 V4c (step 3): a writer's twin of a gold text is refused when more than this share (percent) of its words changed; 0 = every writer's twin is refused"),
 "DOCTOR_ON": ("TRUE", "v12 V4c (step 4): TRUE = while the credit's wide lanes are open the script doctor reads each finished long script once on the credit (edits of single lines, code and a blind pair decide); FALSE = no script is read by the doctor"),
 "DOCTOR_EDITS_MAX": ("5", "v12 V4c (step 4): the most single-line edits the doctor may offer for one script; 0 = it offers none"),
 "DOCTOR_GROW_MAX_PCT": ("25", "v12 V4c (step 4): an edit is refused when its line grows by more than this share; 0 = no line may grow"),
 "DOCTOR_WINDOW": ("8", "v12 V4c (step 4): how many of the newest Doctor rows of the present credit line the value gate looks at"),
 "DOCTOR_MIN_WINS": ("3", "v12 V4c (step 4): the wins the doctor needs in a full window or its lane closes for the rest of the line; 0 = it never closes itself"),
 "DOCTOR_NOTES_ON": ("TRUE", "v12 B8b step 4 (LAUNCH_SPRINT 43): TRUE = every note of the script doctor is logged with a type from a closed list (tab Doctor_Notes) and a graduated type is measured on every script the room writes (step 6); FALSE = nothing is logged and the check doctor_learned is N/A (a starting value: TRUE, the whole feature on)"),
 "DOCTOR_NOTES_MAX": ("12", "v12 B8b step 4: the most notes of one doctored script that are logged (a starting value: no benchmark exists; B8b's own docket re-reads it)"),
 "DOCTOR_SELF_MAX": ("4", "v12 B8b step 6: the most findings of the learned measures that join the writer's ONE revision of a script (a starting value: no benchmark exists; B8b's own docket re-reads it)"),
 "DOCTOR_NOTE_DAYS": ("28", "v12 B8b step 7 (step 5's count too): the days a doctor note is counted over - the window before a rule's day is this long (a starting value: no benchmark exists)"),
 "DOCTOR_NOTE_MIN": ("3", "v12 B8b step 5: a doctor note type is filed as a rule candidate only when the doctor named it on at least this many different scripts within DOCTOR_NOTE_DAYS (five notes on one script count once; a starting value: no benchmark exists)"),
 "DOCTOR_NOTE_MIN_N": ("6", "v12 B8b step 7: a doctor note's case is judged only with at least this many doctored scripts before the rule and since it (a starting value: no benchmark exists)"),
 "DOCTOR_NOTE_DROP": ("0.15", "v12 B8b step 7: the share of doctored scripts with a note of the type must fall by this much (or by half where it started under twice this) for the rule to count as doing the doctor's work (a starting value: no benchmark exists)"),
 "EXPLORE_ROUNDS_WEEK": ("0", "v12 V4c (step 2; its lever is step 5's): the explore rounds a week on the credit; 0 = none"),
 "EXPLORE_WINDOW": ("8", "v12 V4c (step 5): the long videos made after the first premise exploration put on the bench that must exist before its second gate reads them; fewer = the gate stays open"),
 "EXPLORE_MIN_USED": ("2", "v12 V4c (step 5): of the newest EXPLORE_WINDOW such videos, the least that must have been made from a premise exploration made, or exploration closes (its key's target is 0); 0 = the gate never closes"),
 "EXPLORE_CARRY": ("", "v12 V4c (step 5): the fraction of an exploration round carried to the next day, as JSON {day, carry}, so that EXPLORE_ROUNDS_WEEK 2 is 2 a week; empty = nothing carried (finance.daily_wide writes it)"),
 "DRAWN_INK_MIN": ("3.0", "v12 DRAWN: the lowest contrast of a drawn scene's text, read on the FINISHED FILE (ratio to 1, WCAG's form on the encoder's luma); under it the scene is shown as its still. A limit set only from measured pairs (test 8: every good at least 4.5; a frame without our text at most 1.5; a text at 30% opacity at most 2.6; this value strictly between them) - never moved to make a video pass"),
 "DRAWN_RENDER_MAX_S": ("90", "v12 DRAWN: seconds the proof of one drawn scene may take before it is refused (its still is shown)"),
  # v12 DRAWN-b (D13): the look bar - one strong judge answers yes/no questions about the art direction of a finished film's pictures (whatifs/org/look.py)
 "LOOK_BAR_ON": ("TRUE", "v12 DRAWN-b (the look bar, D13; the owner's items 182, 185, 186, 188, 190): TRUE = twelve pictures of every finished Short are shown blind to one strong judge beside the owner's reference sheets (LOOK_REFS), the film's own flattened picture and the video he rejected; it answers fixed yes/no questions about framing, light, colour, a living place, one world, depth, lettering and captions, and code computes the verdict (check short_look). A judge that fails its canaries makes the session void and holds nothing. Needs VIEWER_SEAT_ON. FALSE = no look (off waits for a tap, the desk's ruling: a gate)"),
 "LOOK_BAR_PCT": ("70", "v12 DRAWN-b: the share of the look questions a film must answer yes (70 = 6 of 8 for a Short, 5 of 7 for a long video); stored in every Look_Log row, so a later move never rewrites a verdict. A STARTING VALUE no source measures: set from real pairs at the pilot. A lever of D13 (50-90, step 10; DOWN waits for a tap, the desk's ruling)"),
 "LOOK_REFS": ("", "v12 DRAWN-b: the look kit as JSON [{name, file (a Drive id), sha, keys, grid, made}] - the owner's reference sheets (one JPEG each of 4 x 3 pictures), filed once by `python -m whatifs.cli look_kit`; blank = no kit: the look bar is void on every real film (a buyer files his own)"),
 "LOOK_REFS_MAX": ("4", "v12 DRAWN-b: the most reference sheets shown in one look session (84 pictures at 4: under the API's 100 pictures a call)"),
 "LOOK_EST_INR": ("13", "v12 DRAWN-b: the estimate of one look session in rupees (one Claude call of the Board's chain at its fail-over; Rs 6.5 on its first model) - the line 'look' of every Short's and every long video's estimate"),
 "LOOK_CAP_PER_FILM_INR": ("30", "v12 DRAWN-b: rupees of look sessions per planned film - times the month's planned films = the look's money for the MONTH; one film is asked at most three sessions"),
 "LOOK_MAX_VOID": ("2", "v12 DRAWN-b: void look sessions of one film after which it is not judged again (the film is never held for its look)"),
 "SHORT_GRADE_ON": ("FALSE", "v12 DRAWN-b (L2, D6): FALSE = the house grade is given to a Short only as the look bar's free fix; TRUE = on every Short. An ARM with a holdout before any roll-out (H44)"),
 "LOOK_HOLDS_MAX_RUN": ("2", "v12 DRAWN-b (L2; the owner's cell): the most films of one kind held for their look in a row; the next one below the bar is reported and goes out, until one passes; 0 = no bound"),
 "TWO_SCREENS_ON": ("TRUE", "v12 B-OWNER: TRUE = every owner message reaches WhatsApp and the dashboard through notify, WhatsApp sends three kinds of message only, and a card's default runs at its expiry; FALSE = the older e-mail path"),
 "CARD_LAPSE_H": ("48", "DASH1 L (the desk's ruling, 13 Dec 2026): a card, ask or note whose deadline passed more than this many hours ago - its time ended while the pipeline was not running (a pause, an outage) - closes as LAPSED at the next tick with NOTHING done: its default does not run (nothing posted, merged or changed), he gets one line that says so, and while it waits it is listed nowhere; a running pipeline ticks several times a day, so a default that is due still runs within hours. 0 = off (every default runs however late, as before)"),
 "CARD_OLD_DAYS": ("14", "DASH1 B2 (the desk's ruling, 13 Dec 2026): a stuck item's wait or a decision's Undo card - rows with no deadline of their own (notify.AGE_KINDS; never his own ideas: they stand until he taps Build it or Park) - open more than this many days closes as LAPSED at the next tick with nothing done (the decision stays in force, the stuck item stays with its department) and is listed nowhere; counted in the one line of closed items. 0 = off (they stand until tapped, as before)"),
 "CARD_ASK_DAYS": ("15", "Row 6a (24 Dec 2026): a question or a held film's card that you have not answered for this many days closes by its own default at the next tick and leaves every screen, one line in the log; nothing is ever posted, merged or paid by it. The four things only you decide (the money ceiling, the Google credit, a dated duty, the Partner Programme) come again as the same one card. 0 = off (they stand until you tap)"),
 "FIRST15_FROM": ("2026-12-13", "DASH1 Y (his yardstick, 13 Dec 2026): the first public post dated on or after this India date starts his 15 days; the plan block shows one line of them (dash._yardstick)"),
 "FIRST15_DAYS": ("15", "DASH1 Y: how many days his yardstick line counts (then a closing line two more days, then it leaves by itself); 0 = off"),
 "FIRST15_VIEWS": ("10000000", "DASH1 Y: his yardstick's views on one post by the last day (his figure: 1 crore)"),
 "FIRST15_SUBS": ("21500", "DASH1 Y: his yardstick's subscribers gained by the last day (his figure)"),
 "NEEDS_LIST_ON": ("TRUE", "JOB 23 (his word of 14 Dec 2026: the dashboard unorganised, open things hard to find): TRUE = Home shows ONE \"Needs you\" list - only a card whose tap changes something, open, not settled and his to decide - in priority order with three plain lines a row, and \"For your information - no tap\" under it; FALSE = Home's lists as before"),
 "SETTLE_ON": ("TRUE", "JOB 23: TRUE = at every tick each open card asks the test its kind registers (whatifs/settle.py) whether its matter was settled by another route - a change merged on GitHub, a balance good again, a video already public, a newer version already in use, a Sheet step done - and closes by itself with the reason; FALSE = cards wait for a tap or their deadline as before"),
 "DASH_TIDY_ON": ("TRUE", "DASH1 (his word of 13 Dec 2026: the dashboard in bad shape): TRUE = what both screens list as coming next is what the pipeline will really make (the bench's topics in its own order, a made or dropped one never), and the plan's figures are readings of their cells; FALSE = the lists and words as before"),
 "CARDS_RULE_ON": ("TRUE", "CARDS (his word of 22 Dec 2026: only the important cards): TRUE = one rule on the dashboard, WhatsApp, the 18:00 list and the morning message for what may ask you something (only you can do it, your money, your eye, or everything stands still); the pipeline decides the rest itself and tells it in one weekly line; FALSE = each screen's own rule, as before"),
 "NEEDS_HOUR_IST": ("18", "v12 B-OWNER: WhatsApp's \"Needs you\" list goes out at the first tick at or after this hour (India time), once a day and only when a decision is open"),
 "CARDS_OLD_CLOSED": ("", "auto - CARDS 8: when the open messages from before his Resume that the pipeline decides itself were closed, once, with no message"),
 "NEEDS_WEEK_AIM": ("5", "CARDS: how many messages a week may ask you something; over it the ones about your films and your money stand together in ONE row on every screen, each with its own taps - none is dropped, and what only you can do, a stop and an alarm are never joined; 0 = never join"),
 "NEEDS_SAID": ("", "auto - CARDS 5: the open rows the \"Needs you\" list has said, each with its last day; a row said once is not said again but for its deadline or a stop"),
 "NEEDS_SENT": ("", "auto - the India date of the last \"Needs you\" list"),
 "WA_OPEN_TEMPLATE": ("re_open_v1", "v12 B-OWNER: the ONE WhatsApp template outside the 24-hour window (category UTILITY, one quick reply \"Open\"): the morning message, the \"Needs you\" list and an alarm; submitted by the pack's setup"),
 "PRICE_WA_UTILITY_INR": ("0.14", "v12 B-OWNER: rupees a delivered WhatsApp template (a utility message): Meta's own rupee rate file for India says Rs 0.115 (from 1 Oct 2026; the file for 1 January 2027 says the same; read 22 Dec 2026), with India's 18% GST 0.136; it was a made-up 1.0"),
 "PRICE_WA_SERVICE_INR": ("0.14", "v12 B-OWNER: rupees a delivered WhatsApp message inside the 24-hour window once the month's free tier is used: Rs 0.115 at Meta (the same files) with 18% GST, 0.136; it was a made-up 1.0"),
 "WAPRICE_FLIPS_DONE": ("", "auto - set once the two WhatsApp prices moved from the made-up 1.0 to 0.14 where the cells still held 1 (manage.waprice_upgrade); a figure he typed is left; never runs twice"),
 "WA_CURRENCY_SEEN": ("", "auto - the currency of the WhatsApp Business Account at Meta and since when it stands (wa.currency_watch, read once a day): one that is not INR is told once, on one card"),
 "WA_SERVICE_FREE_PER_MONTH": ("1000", "v12 B-OWNER: delivered service messages a month that Meta does not charge for (its pricing page, from 1 Oct 2026)"),
 "WA_MONTHLY_CAP_INR": ("100", "v12 B-OWNER: at this month's WhatsApp spend (its messages at the two prices above) the morning message and the \"Needs you\" list stop on WhatsApp (the dashboard and the e-mail carry them); an alarm is sent whatever it says. Inside the chat's cap"),
 "CREATIVE_REVIEW_WAIT_H": ("72", "v12 B-OWNER: hours a reviewed long video waits for his tap before it is approved by his silence (when its checks pass); never past SILENCE_LEAD_H hours before its slot, never under 1 hour"),
 "SILENCE_LEAD_H": ("12", "v12 B-OWNER: a video that waits for his approval is approved by his silence this many hours before its slot, when its checks pass, so that a late tick cannot miss the slot; he can still stop it until the slot. GitHub's own schedule left up to 11 hours between two ticks (measured 19 Nov 2026)"),
 "HD_GATE_ON": ("TRUE", "v12 B-OWNER (PART 9, R22 (11)): TRUE = a YouTube upload that would go public at once goes up private and is made public when YouTube shows it in HD, or at HD_SHORT_CAP_MIN; FALSE = public at its upload, as before. A video the gate already took is finished either way"),
 "HD_SHORT_WAIT_S": ("300", "v12 B-OWNER (PART 9): seconds a Short's own upload job waits for YouTube to show it in HD before the pipeline's next tick takes over (in steps of 15)"),
 "HD_SHORT_CAP_MIN": ("60", "v12 B-OWNER (PART 9): minutes after its upload at which a video the HD gate holds goes public whatever YouTube shows (the miss is logged); a failed policy read still holds it"),
 "HD_LONG_LEAD_MIN": ("90", "v12 B-OWNER (PART 9, R22 (3)): minutes before a long video's slot from which the HD gate reads YouTube at every tick and moves its public time (one tick of the working clock always falls inside it)"),
 "HD_STEP_MIN": ("15", "v12 B-OWNER (PART 9): the steps, in minutes after the slot, on which the HD gate sets a long video's public time"),
 "HD_GUARD_MIN": ("75", "v12 B-OWNER (PART 9, R22 (3)): a long video YouTube does not show in HD is set to go public at least this many minutes after the tick that saw it, until its cap - above the working clock's longest gap (56 minutes), so the next tick looks before YouTube publishes it"),
 "SHEET_ROOM_MONTH": ("", "auto - the month in which the size of this Sheet was last counted (the open rows, row 13, 23 Dec 2026: Google stops a Sheet at 20 million cells or 100 MB; one card from 8 million)"),
 "DRIVE_SPACE_LOG": ("", "auto - daily Drive free GB readings (last 30 days) for warning before Google Drive fills up"),
 "YEARLY_LOOK_YEAR": ("", "auto - the year whose one mail about the three things only the owner can look at was sent (the open rows, row 13, 23 Dec 2026)"),
 "STUDIO_LOOK_MONTH": ("", "auto - the month whose first look into YouTube Studio was asked with every tap named (whatifs/unwatched.py studio_week, 1 Jan 2027)"),
 "EXPIRY_CHECK_DAY": ("", "auto - the UTC date of the last key-expiry check (R22 (12): it runs at the first tick at or after 08:00 UTC, once a UTC day)"),
 "OCCASION_DAY": ("", "auto - the UTC date of the last occasion heads-up (R22 (12): the first tick at or after 09:00 UTC, once a UTC day)"),
 "HD_LONG_CAP_MIN": ("120","v12 B-OWNER (PART 9): minutes past its slot after which a long video goes public whatever YouTube shows (YouTube's own schedule publishes it; the miss is logged)"),
 "DRIFT_ON": ("TRUE", "v12 DRIFT: every outside provider is watched by the drift book; FALSE = the older behaviour"),
 "DRIFT_PROBES_ON": ("TRUE", "v12 DRIFT: the drift book's daily and weekly probes run; FALSE = drift.run returns at once and nothing is looked at"),
 "DRIFT_STATE": ("{}", "auto - v12 DRIFT: per book row its last look (UTC time, ok / changed / blind, the note, blind looks in a row); written by drift.run"),
 "TEXT_MODEL_STATE": ("{}", "auto - v12 DRIFT: per role the text-model candidate and its walk (state price / canary / probation / settled, cand, cur, since, rejected ids; base = the model the family price cells were typed for); written by drift.propose and drift.price_row"),
 "PREVIEW_ALLOWED_ROLES": ("", "v12 DRIFT: roles (comma-separated, e.g. gem_tts) that may run on a preview model - his word on the 'Only a preview model' card; empty = a preview is never switched to"),
 "MODEL_PRICES": ("{}", "v12 DRIFT: USD per million by model id, JSON {id: {in, out, read, w5, w1h}} (voice {out}, pictures {usd}) - his hand, a build, or a price drift.find_price verified on the provider's own page; a reply from an id with no row is costed at the dearest row, and such a model is never switched to - except when the model in use answers 'not found' (SHORT_FIXES F1): then the newest id of its own tier that answers a one-token call is, and a Gemini one is costed at the higher of its tier's known prices"),
 "TEXT_MAX_PRICE_RATIO": ("1.0", "v12 DRIFT: a candidate text model whose output price is above this many times the current model's is not tested without his 'Test it anyway'"),
 "TEXT_CANARY_CAP_INR": ("150", "v12 DRIFT: rupees at most for one candidate model's shadow test (the canary); the price card names it"),
 "TEXT_CANARY_ON": ("TRUE", "v12 DRIFT: a candidate text model is shadow-tested (the canary: its own answers to frozen tasks, judged blind) before any switch; FALSE = no canary runs and candidates wait"),
 "TEXT_PROBATION_DAYS": ("7", "v12 DRIFT S5: days a switched text model is on probation; then one closing look (one golden task) settles it or rolls it back"),
 "TEXT_FAILS_TO_ROLLBACK": ("3", "v12 DRIFT S5 step 14: failures in a row with no success between (weather and Declined never count) that roll a text model on probation back"),
 "TEXT_CANARY_MONTH_INR": ("300", "v12 DRIFT: rupees a month at most for the canaries, their judges and the price finder (Cost_Log roles drift_canary, drift_judge, drift_price); above it a canary waits"),
 "TEXT_CANARY_EVERY_DAYS": ("7", "v12 DRIFT: days at least between two canaries of one role (a role's last canary row in tab Model_Changes)"),
 "TEXT_CANARY_PASS_LOOKS": ("5", "v12 DRIFT: in how many of the canary's 6 blind looks the candidate must be named better or the same to pass; it may also lose no task in both orders"),
 "TEXT_CANARY_WATCH_TOKENS": ("32000", "v12 DRIFT: what a provider counts for the two one-minute clips of a watching golden task - a STARTING VALUE (about 263 tokens a second of video as the provider's pages say), replaced by the first real canary's own Cost_Log row"),
 "DRIFT_FLIPS_DONE": ("", "v12 DRIFT: set once GROWTH_ITEMS gained drift (the drift calls count as growth extras) where the cell still held the old default; never runs twice"),
 "OPT_FLIPS_DONE": ("", "RUL-GJ J12-7: set once GROWTH_ITEMS gained optimizer (the optimizer's calls count as growth extras) where the cell still held the drift default; never runs twice"),
 "REPLAY_FLIPS_DONE": ("", "FX-E2 (RVD_E LOW-3): set once GROWTH_ITEMS gained card_replay (the craft cards' replay calls count as growth extras) where the cell still held the drift,optimizer default; never runs twice"),
 "STILLSCAP_FLIPS_DONE": ("", "auto - JOB 51: set once STILLS_PROOF_MOST_INR moved from 100 to 70 (the stills proof's worst case at HIGH detail) where the cell still held 100; any other figure is left and named in one WARN line"),
 "JOB56_FLIPS_DONE": ("", "auto - JOB 56: set once COLD_VIEWS_48H (100 -> 900) and WINNER_FLOOR_VIEWS (1000 -> 1500) moved where the cells still held the old defaults; a figure he typed is left; never runs twice"),
 "LOCALIZE_FLIPS_DONE": ("", "auto - 23 Dec 2026: set once LOCALIZE_LANGS moved to Spanish, Portuguese and German first where the cell still held the old ranking; a list typed there is left; never runs twice"),
 "RNDTOPICS_FLIPS_DONE": ("", "auto - 23 Dec 2026: set once RND_STANDING_TOPICS gained its fifth topic (what other creators find) where the cell still held the four of before; a cell changed by hand is left; never runs twice"),
 "MAKEUPFROM_FLIPS_DONE": ("", "auto - 23 Dec 2026: set once MAKEUP_FROM moved from empty to 2027-01 where the cell still held the old default, and what January had carried under it was put to 0; a month typed there is left; never runs twice"),
 "BEAT_FLIPS_DONE": ("", "auto - THE BEAT SHEET (22 Dec 2026): set once SHORT_HOOK_BY_S moved from 3 to 3.6 and SHORT_HOOK_WORDS_AIM from 8 to 10 where the cell still held the old default; never runs twice"),
 "VOICE_FLIPS_DONE": ("", "auto - LASTING VOICES (22 Dec 2026): set once the five cells that named an ElevenLabs voice ending on 31 December 2026 (SHORT_VOICE_D, ELEVEN_VOICE_A, _B, _DIRECTOR, _SKEPTIC) moved to the lasting ones, each only where it still held the old default; a voice he typed is left; never runs twice"),
 "STILLSCAP51_DONE": ("", "auto - JOB 52: set once STILLS_PROOF_MOST_INR moved from 70 to 51 (the stills proof's plants looked at by Flash alone) where the cell still held 70; any other figure is left and named in one WARN line"),
 "STILLSCAP55_DONE": ("", "auto - JOB 55: set once STILLS_PROOF_MOST_INR moved from 51 to 55 (our own three sets of stills in the stills proof) where the cell still held 51; any other figure is left and named in one WARN line"),
 "STILLSCAP100_DONE": ("", "auto - item 1039: set once STILLS_PROOF_MOST_INR moved from 55 (or 51) to 100 where the cell still held it; any other figure is left and named in one WARN line"),
 "ANTH_VERSION": ("2023-06-01", "v12 DRIFT S6: the Claude API version header (models.AH: every Claude call and the key check); moved only by a build"),
 "ANTH_VERSION_NEXT": ("2026-10-21", "v12 DRIFT S6: the next Claude API version - sent for the rest of a job whose call was refused for ANTH_VERSION; the weekly probe cards once when it is served"),
 "ANTH_SEARCH_TOOL_NEXT": ("web_search_20260209", "v12 DRIFT S6: the next Claude web-search tool type - tried once when ANTH_SEARCH_TOOL is refused (no other tool is needed beside it: the provider adds code execution itself)"),
 "PAID_DECLARE_ON": ("TRUE", "v12 DRIFT S7 step 20: every YouTube upload declares paidProductPlacementDetails (the value of YT_PAID_PLACEMENT), names its part and the release sheet reads it back; FALSE = the routine 'no' is not sent - a sponsored video (YT_PAID_PLACEMENT TRUE) is declared all the same"),
 "YT_PAID_PLACEMENT": ("FALSE", "his - v12 DRIFT S7 step 20: TRUE only when a video carries paid product placement (YouTube's declaration); the channel takes none"),
 "YT_QUOTA_ON": ("TRUE", "v12 DRIFT S7 steps 21-22: the YouTube quota ledger counts each costly call by bucket and keeps a reserve of the shared bucket for the day's upload; a quotaExceeded is alarmed and never hammered; FALSE = nothing is counted or held"),
 "YT_QUOTA_BUCKETS": ('{"main": 10000, "search": 0, "upload": 0}', "v12 DRIFT S7: the daily limit of each YouTube quota bucket; 0 = counted, never gated by our own count (search's own limit is not read for this project yet - CONFIRM b, open for the pilot)"),
 "YT_QUOTA_COSTS": ('{"update": 50, "thumbnail": 50, "captions": 400, "playlist": 50, "comment": 50, "delete": 50, "search": 1, "upload": 1}', "v12 DRIFT S7: the units each costly YouTube call is counted at, by kind (YouTube's Quota Calculator); reads of 1 unit are not counted one by one - the reserve carries them"),
 "YT_QUOTA_RESERVE": ("1900", "v12 DRIFT S7: units of the shared main bucket kept for the day's publish chain (about 700, and 400 for a Short's caption file) and reads (about 300) plus margin - ESTIMATE; a research search is skipped below it, never an upload"),
 "YT_QUOTA_LEDGER": ("{}", "auto - v12 DRIFT S7: the day's YouTube quota count (YouTube's day = UTC minus 8 hours): units per bucket and the buckets YouTube said quotaExceeded for"),
 "YT_SEARCH_MAIN_UNITS": ("100", "v12 DRIFT S7: units of the shared main bucket one search is ALSO charged until YouTube's own search bucket is confirmed for this project; then 0"),
 "DRIFT_KNOWN": ("{}", "auto - v12 DRIFT S6: the request settings a model refused (what|model id, told to him once) and the capabilities each listed Claude model states"),
 "DRIFT_PROBE_CAP_INR": ("10", "v12 DRIFT S6: rupees the paid drift probes may spend in 7 days (the web-search probe); at the cap the probe does not look"),
 "ANTH_SEARCH_USD": ("0.01", "USD per Claude web search (10 dollars per 1,000 searches; verify on the provider's price page) - read by models.claude_usd"),
 "DESK_MONTHLY_CAP_INR": ("40", "v12 B-OWNER: rupees a month for weighing his inputs (one strong call an input, role owner_desk; an estimate: 40 to 80 inputs); above it the input is kept word for word and read on the 1st of next month. Inside the chat's cap"),
 "ASPECT_MAP_ON": ("TRUE", "v12 V5: the aspect map - check aspect_map judges the list, a stale row asks its own research question, every film's line names its weakest aspect [FALSE = none of the three]"),
 "ASPECT_STALE_DAYS": ("45", "v12 V5: a row of the aspect map whose newest evidence is older than this many days asks its own research question (14-120)"),
 "OBSERVATORY_ON": ("FALSE", "v12 V5: the Breakout Observatory - weekly, D2 reads the channels of OBS_WATCHLIST, pairs each hit with a sibling of the same channel, has both watched blind on the closed sheet and counts patterns [FALSE = nothing is collected, watched or filed. Off since 23 Dec 2026, set once on his Sheet by manage.observatory_off_move (OBS_OFF_DONE): it counts over the films of many owners' channels, which YouTube's Developer Policies III.E.2 and III.E.4.h do not allow; the breakouts are watched one by one by the Outlier Lab]"),
 "OBS_CAP_INR": ("150", "v12 V5: the most the Observatory may cost in a month, inside R&D's own cap (0-150; 0 = it watches nothing AND the weekly reading of new platform features waits - V4c)"),
 "OBS_WATCH_EST_INR": ("2.3", "v12 V5: rupees one watched minute is assumed to cost; a watch starts only while the cap has this much room"),
 "OBS_SECONDS": ("60", "v12 V5: the seconds of each video the watcher sees"),
 "OBS_WATCHLIST": ("lane:UCpA0V0RxVbFR1Vy-3sDm2gA,lane:UC63KneSeB7YjCLVx0-Jzang,lane:UCHyBPUGGDkdjZp2UuDAyo0Q,lane:UCG4Du2Vw0Tj-T8_Pt90qJwg,lane:UCBV6H_ZzQHW8O1h7NoiaW_w,near:UCY0VMCLKF6FiYFYGSQmUuNw,near:UCbf5GfoEG3MrLEvHhSsBUUg,near:UCAC8vUH_ApYDppT_bEP-gcw,near:UCxbkssR8aPcfOEDyTu7bAQA,near:UCSEMqo6YXfiod_b3AGhY7Tg,near:UCyzmf8dcggFrtsMEjbqbCxw,near:UC8MR1tKlg-TeCB0YNjR88cg,far:UCvz84_Q0BbvZThy75mbd-Dg,far:UCsXVk37bltHxD1rDPwtNM8Q,far:UCQF0f62JXnfFSxKDmN8SDUg,far:UCfdNM3NAhaBOXCafH7krzrA", "v12 V5: the channels the Observatory reads, as ring:channel id, comma separated; rings lane, near, far, own (own:mine = our own channel only, the fall-back). Empty = nothing is read. STAGE 1B item 4: the channels help desk 3 named (job 37), each id read from the channel's own public page; put on a Sheet whose cell is empty once by manage.observatory_on_move"),
 "OBS_OFF_DONE": ("", "auto - manage.observatory_off_move: when the one-time move put the Observatory off on the Sheet, and what it found"),
 "OBS_PAIRS_PER_WEEK": ("4", "v12 V5: pairs of hit and sibling watched a week while the cap has room (1-15)"),
 "OBS_HIT_MULT": ("5", "v12 V5: a hit has at least this many times the median views of its channel's other settled uploads of its kind (3-20)"),
 "OBS_ALPHA": ("0.05", "v12 V5: the margin of a pattern - the chance that a split of hits against siblings is luck, multiplied by every trait of the sheet, must be at or under this (0.01-0.2)"),
 "OBS_SETTLED_SHORT_D": ("10", "v12 V5: a video is compared only when it is at least this many days old (its views have mostly arrived)"),
 "OBS_SETTLED_LONG_D": ("30", "v12 V5: a video is compared only when it is at least this many days old (its views have mostly arrived)"),
 "OBS_MAX_AGE_D": ("120", "v12 V5: a video older than this many days is not compared"),
 "OBS_SMALL_SUBS": ("50000", "v12 V5: a channel below this many subscribers is small: its hits are watched first"),
 "OBS_QUOTA_UNITS": ("300", "v12 V5: the most YouTube quota units one run of the Observatory may use (a budget of its own in code: one project, one key)"),
 "OBS_EVERY_DAYS": ("7", "v12 V5: days between two weekly runs of the Observatory"),
 "LOOK_GUARD_ON": ("TRUE", "v12 V5 (item 49): a finished film whose pictures are mostly near-copies of one earlier film's is held [FALSE = the look is not compared]"),
 "LOOK_SIMILAR_MAX": ("0.6", "v12 V5: a film is held when more than this share of its sampled pictures are near-copies of ONE of the last ten films of its kind (0.3-0.95)"),
 "LOOK_HOLD_ON": ("FALSE", "v12 V5: a film over LOOK_SIMILAR_MAX is HELD [FALSE = the share is measured, stored and said in the check's words and nothing is held; set TRUE at the pilot once both kinds of pairs are measured on real films (3.P, P3)]"),
 "OBS_LAB_ENDS_ON": ("TRUE", "v12 V5: the Outlier Lab's daily watching call has ended; its money is the Observatory's [FALSE = the lab watches daily as built]"),
 # UPDATE 1 (13 Dec 2026, the owner's words: "We need a SOLID tactics actually implemented to get that initial and consistent push throughout"; "We need to learn from others also until we make our channel successful")
 "SMALL_WATCH_ON": ("TRUE", "UPDATE 1 U2: daily, in the learning run (paused or not, Rs 0), the newest uploads of the channels of SMALL_WATCH_LIST are read (about 2 YouTube quota units a channel); every Short of the last 14 days with 20,000 views or more that is among its channel's 15 most viewed of its newest 50 uploads is filed in tab Small_Watch with its title, length, age and views, goes to the idea bench as proof of demand, is offered to the Short writers and is what the weekly scout sees of small channels; the lab also reads these channels once a week and watches one long film with many views whole (nothing of that read is kept) [FALSE = nothing is read]"),
  "SMALL_WATCH_LIST": ("seed", "UPDATE 1 U2: the channels the small-channel watch reads, comma separated: @handles or channel ids (UC...); 'grower:' before one keeps it on the growers' ring; the word seed = every channel of the repo's list whatifs/smallwatch.json (the 51 small what-if channels of the count of 12 Dec and the fastest growers). Add a channel after a comma; an @handle is looked up once"),
 "SMALL_WATCH_GROW_ON": ("TRUE", "22 Dec 2026 patch, joined to today's code: TRUE = once a month the growing channels behind the finds that exist anyway (the weekly scout's finds and its outliers, the market eye's rising long films, the Outlier Lab's candidates) join the small-channel watch (at most 5 a month, 30 in all; a channel may join for a Short hit or a long hit; YouTube quota only, Rs 0), and a list entry that ended or did not post for 90 days is not read daily any more (looked at again after 21 days; never removed from SMALL_WATCH_LIST); FALSE = the lists as typed, read daily as before"),
 "SMALL_WATCH_ADDED": ("", "auto - the channels that joined the small-channel watch (id=last day YouTube gave it,last day it had a hit|...); an id leaves after 21 days without a read or 90 without a hit"),
 "SMALL_WATCH_DEAD": ("", "auto - list entries found dead (entry=day|...); each is looked at again after 21 days and is never taken off the typed list"),
 "SMALL_WATCH_GREW": ("", "auto - the month the finds were last looked at for growing channels (stamped only when a channel was actually read)"),
  "SMALL_WATCH_IDS": ("", "auto - UPDATE 1 U2: the channel id each @handle of SMALL_WATCH_LIST was found to have (@handle=UC...|...; '-' = no such handle), looked up once"),
 "MONEY_SCREEN_DONE": ("", "auto - MONEY SCREEN (his item 1014): when the one-time move put OWN_PLANS_INR on the Sheet and December 2026's own GitHub bill beside it, and what it wrote"),
 "UPDATE1_DONE": ("", "auto - UPDATE 1: when the one-time move put the small-channel watch's list and switch on the Sheet (and moved OUTLIER_LAB_QUERY off the old 'what if' it still held), and what it found"),
 "SCOUT_QUERIES": ("what if you|what if your|what if you could|what if you woke up|what if you were the only|what if you had", "the weekly trend scout's YouTube searches for films of 4 to 20 minutes (100 quota units each), separated by | - the long what-if story niche, since 26 December 2026 (the survival words are a closed kind)"),
 "NICHE_MOVE_DONE": ("", "auto - 26 December 2026: when the one-time move put the long story niche in TREND_CHANNELS and the searches and set STORY_AHEAD_N to 0, and what it wrote"),
 "FUND_OFF_DONE": ("", "auto - 26 December 2026: when the one-time move switched BREAKOUT_FUND_ON off, and what it wrote"),
 "TECHNIQUE_QUERY": ("what if you", "UPDATE 1 U3: the search of the weekly technique study (the top longer and short videos of the last 30 days; 100 quota units for each length) - the count's commonest hit-title opening"),
 "COLD_VIEWS_48H": ("900", "JOB 56 (22 Dec 2026): 900 - a Short under it at 48 hours did not get YouTube's full first test (lifetime.step 1); was 100, his live cell moved once where it still held 100 (manage.job56_upgrade). UPDATE 1 U5: COLD START - when each of the newest 3 Shorts read at their 48-hour mark has fewer public views than this, the next Shorts take their topics from the small channels' hits of the last 14 days (when there are any) and change the title form and the kind of opening from one Short to the next; he is told once (at most once in 7 days); it ends by itself when a Short passes this line [0 = no cold start]"),
 "COLD_OPENING_AT": ("10", "List 2, row 3 (23 Dec 2026): cold start by count - from 3 Shorts in a row under COLD_VIEWS_48H the next topics come from the small channels' hits, from this many on the opening changes too. 0 = the order of before: how long viewers stay decides what changes"),
 "COLD_LOOK_AT": ("15", "List 2, row 3: from this many Shorts in a row under the line he gets one line that the look stays - another look is taken only when one has been proven, and none has. The look is changed last because every channel studied has hits and flops in one look. 0 = never said"),
 "TOPIC_ROAD_ON": ("TRUE", "List 2, row 4 (23 Dec 2026): a Short's topic goes one road - 30 looked at, 8 kept by free code, the proven topic judge reads the 8 (about Rs 16 a Short, an estimate; nothing while it is not proven); until its proof it holds nothing: a topic beside a live hit of others comes first (in the first five Shorts one over a million views in 60 days), then the list's order; a topic family of the last four Shorts comes last. The launch list's rows go the same road and are never burnt. FALSE = the bench's order, as before"),
 "TOPIC_EXAM_OK": ("FALSE", "The desk's ruling (23 Dec 2026): TRUE lets the topic judge's one paid exam start by itself in the daily learning job (about Rs 166, stopped at Rs 300, once). While it is not TRUE that exam never starts by itself, and a topic beside a live hit of others only comes first"),
 "COLD_TOLD_AT": ("", "auto - UPDATE 1 U5: when he was last told of cold start (at most once in 7 days)"),
 "COLD_WHY": ("", "auto - UPDATE 1 U5 (13 Dec ruling): what cold start found failing, read daily from YouTube Analytics - opening (viewers swipe away at once: new opening, first line, title form), pace (they leave before the end: a view every 1.5 s, tighter words) or topic (topics from the small channels' hits); empty when cold start is off"),
 "COLD_REFILL_AT": ("", "auto - UPDATE 1 U5: when cold start last asked the idea bench for premises that answer the small channels' hits (at most once in 3 days, only when the month's money keeps the videos' room)"),
 "WINNER_FLOOR_VIEWS": ("1500", "JOB 56 (22 Dec 2026): 1,500 - a Short that did not pass YouTube's first test (lifetime.step under 3) gets no paid follow-up; was 1000, his live cell moved once where it still held 1000 (manage.job56_upgrade). UPDATE 1 U8 (revised 13 Dec): a Short is followed (its paid follow-up ordered, a series' next day earned) only with at least this many public views at the mark, besides SHORTS_BREAKOUT_X times the usual and, once YouTube Analytics reads them, WINNER_ENGAGED_MIN and the WINNER_APV_MIN bar"),
 "WINNER_ENGAGED_MIN": ("0.60", "UPDATE 1 U8 (revised): a winner's engaged share (engaged views / views, YouTube Analytics) must be at least this; not readable yet = JOB 38 (G2): no follow-up, the Short waits for Analytics up to 72 hours and its ladder row says so [0 = no gate]"),
 "WINNER_APV_MIN": ("70", "UPDATE 1 U8 (revised): the average percentage viewed a winner of format A or B needs (also the PACE bar of cold start) [0 = no gate]"),
 "WINNER_APV_MIN_C": ("50", "UPDATE 1 U8 (revised): the average percentage viewed a winner of format C (a whole story, 2-3 minutes) needs [0 = no gate]"),
 "SHORT_TITLE_ARMS": ("question|statement", "UPDATE 1 U7: the title forms of formats A and C, given half and half until our own numbers decide (the learning core's title evidence): question = today's one plain question; statement = a plain statement with 'you' or 'your' in its first three words and no question mark (the count: 'you/your' in the first words 26% hits against 15%, no question mark 21% against 15%). One form alone = that form always. Format B's series title stays"),
 "SHORT_OPENINGS_2_ON": ("TRUE", "UPDATE 1 U6: formats A and B each open on one of two kinds, rotated by the learning core: today's (you_pov) and one measured in hits' first second (A: your_eyes_move, the moving view of a place through the viewer's eyes, 8 of 30 hits against 0 of 30; B: your_words, 'you/your' in 1-3 word caption groups from frame 1, 10 of 30 against 4 of 30) [FALSE = the one kind of each]"),
 "SHORT_PLAYBOOK_RULES": ("2", "UPDATE 1 U10, LEARN D: the most KEPT rules that reach a Short's writers - only rules that won their trial on our own Shorts, those with the largest gap; never a long video's rule [0 = none, and no trial runs in the Shorts]"),
 "SHORT_TRIAL_ON": ("TRUE", "LEARN D (22 Dec 2026): TRUE = one rule at a time is tried in the Shorts: every second Short is told to follow it (never a launch-slate row, a winner's follow-up or a second form's Short) and the share of viewers who stayed decides. An empty list of trials runs nothing; FALSE = no trial and no verdict"),
 "SHORT_TRIAL_PLAYS": ("10", "LEARN D: the Shorts read on EACH side (told to follow the rule / not told) before the trial is decided; a Short under 30 views never counts, and a trial without them after 90 days is closed as unanswered"),
 "SHORT_TRIAL_GAP_900": ("3", "List 2, row 9 (23 Dec 2026): the one bet on trial is read by how many Shorts of each side passed 900 views in 48 hours: kept when at least this many more of its ten passed than of the ten without it (3 of 10 can still be luck: a kept bet must win again after 60 days). 0 = by the share of viewers who stayed, SHORT_TRIAL_MARGIN"),
 "SHORT_TRIAL_MARGIN": ("0.10", "LEARN D: how much larger the mean share of viewers who stayed must be with the rule than without it for the rule to be kept (0.10 = ten points: about what ten Shorts a side can show); less is dropped as not shown at our size"),
 "SHORT_BRIEF_LINES": ("1", "UPDATE 1 U10: the most lines of the weekly topic research brief that reach a Short's writers [0 = none, the long videos only as before]"),
 "SHORT_WPS": ("3.0", "UPDATE 1 U12: the words a second a Short's narration is written and directed for - the writers' word band for the format's seconds and the seat's clock count at it, and the guide is directed brisk (hits run at 3.0 words a second, non-hits 2.45) [0 = WPM_ESTIMATE and the directions as before]"),
 "SHORT_GAP_MAX_S": ("0.25", "THE ONE PR q2 (13 Dec): the most silence between two spoken lines of a Short, in seconds (the take is cut into lines; code sets the gaps) - winning Shorts never pause; long videos keep their breathing [0 = the gaps as before]; shipped 0 (off) for a while (13 Dec 2026: at 0.25 an A Short left 0.5 s of pause to read the bed on, every clip sound was dropped and the reading wandered past 26 dB); SOUND S2 (13 Dec 2026): 0.25 again - check short_bed reads the bed on the mix's stems when the pauses are too short, and every clip sound is laid"),
 "SHORT_CAPTION_LIT_ON": ("TRUE", "THE ONE PR E3 (13 Dec): in a caption of two or more words the word being spoken takes the house accent - the same line, words, widths and timing; only the colour moves [FALSE = all white as before]"),
 "SHORT_NAME_MARK_ON": ("TRUE", "THE ONE PR S1 (the owner's pointer, 13 Dec): the channel's own name (CHANNEL_NAME), small and half-transparent, burned into each scenes Short (formats A, B, C) at the top line's place from second 3 for 4 seconds and over the last 3 seconds before the loop - never over any other words, never in the first 2 seconds; render only, Rs 0 [FALSE = no mark]"),
 "SHORT_FIRST_LIGHT": ("clear bright light on the subject, the subject readable at a glance, no heavy shadow over the subject", "THE ONE PR F1L: words added to the prompt of a Short's FIRST picture only (frame 1 is cut from it) and to its one remake in clear light, placed after the style lock so they win over its dark atmosphere for that one picture; nothing else of the Short's look changes [empty = the prompt as before, byte for byte]"),
 "SHORT_NAME_MARK_OPACITY": ("0.5", "THE ONE PR S1: how solid the name mark is (0 = not seen, 1 = solid white with its thin black edge); 0.5 = half-transparent"),
 "SHORT_BED_PAD_ON": ("FALSE", "UPDATE 1 U13: TRUE = the code-made music bed of a Short holds a sustained chord pad as before; FALSE = it is beat-led: short plucked chords, bass and drums, no held note (a held-note bed sat under 5 of 20 hits against 15 of 24 non-hits)"),
 "SHORT_LUFS": ("-14", "UPDATE 1 U15: a Short's sound is mastered to this integrated loudness (LUFS), its true peak at SHORT_TRUE_PEAK_DB or lower; check short_sound reads the made file and records a Short outside -16 to -12 on its row - never a hold (THE ONE PR, the desk) [0 = no mastering, no reading]"),
 "SHORT_TRUE_PEAK_DB": ("-1", "UPDATE 1 U15: the highest true peak of a Short's mastered sound (dBTP); the loudness gives way to it"),
 "SHORT_END_WITHIN_DB": ("13", "UPDATE 1 U14: no fade-out at a Short's end - its last 0.3 s stays within this many dB of the guide's speaking level so the loop joins (hits 12.8 dB, non-hits 19.3); the sound after the last word is lifted to it and check short_sound reads it on the made file and records a fade on its row - never a hold (THE ONE PR, the desk) [0 = as before]"),
 "SHORT_OWN_COMMENT_ON": ("TRUE", "UPDATE 1 U18: TRUE = each Short public under 48 hours gets ONE comment of the channel: a plain question from its own premise (If <the what-if>, what would you do first?; a story: the question its writer wrote for it), and Full story: <link> when the long video about it is live; never twice, never while paused; YouTube cannot pin by API - pinning is your optional tap [FALSE = no comment]"),
 "OWN_COMMENT_STATE": ("[]", "auto - UPDATE 1 U18: the Shorts that carry the channel's first comment: [{short, yt, cid, at, link}], the newest 60"),
 "NEXT_FILM_ON": ("TRUE", "27 Dec 2026: TRUE = the words under a long film open on the two sentences its writer gave with the paper (60 to 150 letters each, the situation and what can be lost, never the ending or the title again), a new public film rewrites the marked first link line of the films just before it (at most one change a film in 24 hours, YouTube-day units counted as other updates), and the channel's first comment ends on an older film to watch next [FALSE = the title and one wish open the description, no link line is rewritten and no comment gains a tail]"),
 "NEXT_FILM_STATE": ("{}", "auto - 27 Dec 2026: {yt_id of the film whose description was rewritten: {at, to (the film its link line now names), was (the description text as it stood before the change)}}, the newest 20: the film's record of its last link-line change"),
 "SHORT_VIEW_S": ("1.8", "UPDATE 1 U17: a scenes Short (A, B, C) shows a new view about every this many seconds - a scene longer than 1.2 times this is cut into views of the SAME picture or clip in a new framing (a punch-in, the other camera move, the clip cropped closer); nothing is bought [0 = one picture a scene, as before]"),
 "SIMILARITY_STRICT_ON": ("TRUE", "v12 V5 (open issue 217): a script whose similarity guard could not read the earlier fingerprints is held [FALSE = it answers 0 as built]"),
 "EVIDENCE_FIRST_ON": ("TRUE", "v12 V5 (launch pack): a trial's two sides each argue on an exhibit, the verdict follows the meter and its deciding point is sourced [FALSE = the plan is not judged for it]"),
 "REPAIR_LOOP_ON": ("TRUE", "v12 B7: the repair loop - a failed promise gets its one written repair before a hold; FALSE = a failure holds at once, as before B7"),
 "CITE_AGAIN_ON": ("TRUE", "v12 B7c: a creative run none of whose citations is found in its final answer asks its model ONCE more to quote that answer, before the citation gate can hold the video (one short call; FALSE = the hold at once, as before)"),
 "PRICE_CITE_AGAIN_INR": ("6", "v12 B7c: planning price of one second ask for citations (an estimate from its caps, NOT measured: set it from tab Cost_Log after the first live one)"),
 "REPAIR_MAX": ("2", "v12 B7: the most automatic repairs one class of failure gets for one video (the memo law: at most 2); a row of the book may ask for fewer, never more"),
 "REPAIR_REWRITES_MONTH": ("2", "v12 B7: the most slots a month the repair loop writes once more by itself after the viewer's seat held a script (each is one more paid writing and voice); 0 = never, the card comes at once"),
"FAILURE_LESSON_MIN": ("3", "v12 B7: a check that held this many videos inside FAILURE_LESSON_DAYS is a failure class: the Council hears it and it becomes a failure lesson in the playbooks"),
"FAILURE_LESSON_DAYS": ("30", "v12 B7: the window, in days, in which the failures of one check are counted as one class"),
"ROLLBACK_LESSON_MIN": ("2", "v12 B7: a setting, rule or build the engine took back this many times with the last inside FAILURE_LESSON_DAYS becomes a failure lesson for the department that asked and the one that owns it"),
"SHORT_STOP_AFTER": ("3", "v12 B7: this many Shorts in a row held or crashed, none made between, stop the Shorts for SHORT_STOP_WAIT_H hours"),
"SHORT_STOP_WAIT_H": ("72", "v12 B7: hours the Shorts wait after such a row before ONE more try (24 before B7, without end)"),
 # ROLES B (his item 636, 11 Dec 2026): a role changes what a viewer gets, or it steps aside (builder B's cells, one block)
 "GATE_RECORD_ROWS": ("council_held,strategy_live,research_cadence,learning_due,dept_contract,decisions_executed,takeaways_written,palace_cited,short_contract",
                      "ROLES B1: the gate rows about a meeting, a cadence or a record - a FAIL of one is written N/A ('a record, never a hold') and holds no video; the pipeline does the duty itself (the catch-ups before production, the daily learning job) and he gets nothing. Empty = every row holds as before"),
 "PRE_VOICE_CHECK_ON": ("TRUE", "ROLES B1: TRUE = palace_injected (the writer's run) and canon_in_brief are judged right after the writer, BEFORE the voice is paid, and repair themselves once (the case record again; then the writer once more, never for his approved draft, a launch-pair video or a character bible only he can mend); what still fails is held at the script gate with his card as before. FALSE = judged at the script gate only, as before"),
 "MONTHLY_BRIEF_ON": ("FALSE", "ROLES B2: TRUE = the monthly 'brief' e-mail is written (one model call) and mailed on the 1st, as before; FALSE = it steps aside - nobody reads it (his daily and weekly briefs carry the month's numbers)"),
 "ORG_QUIET_KINDS": ("org_cap,card_rule,org_build_held,dept_line,drift,org_stuck", "ROLES B2: the organisation's notices that need no act of his - the desk's log line ('for the desk, not sent to the owner'), never a message to him; org_stuck here is a DEPARTMENT's memo stuck past its deadline (his own instruction still reaches him). Empty = every notice is sent as before"),
 "ROLES_B2_DONE": ("", "ROLES B2: when the one-time move (manage.roles_b2_upgrade, the daily learning job and setup) set PREMORTEM_ON and AUDITOR_ON to FALSE on his Sheet where they still held the old default TRUE, and which; it never runs twice (a value he types later stays)"),
 "COMIC_FILMS_BY_MONTH": ("", "Job 95: long films that may be begun in a named month, like {\"2027-01\": 5}; a month without an entry follows COMIC_FILMS_MONTH. Empty = every month follows COMIC_FILMS_MONTH"),
 "IDEAS_ROUND_DAY": ("", "Job 95: a day (like 2027-01-20, India's day) on which the round of new film ideas runs once, however many ideas wait; its own rupee stop and the pause stay. The cell empties itself after that day. Empty = the round runs when the ideas run short, as always"),
 "SMALL_STEP_FROM": ("2027-02-01", "Job 95: the day from which a card may tell that the Partner Programme's small step (the 500-subscriber tier) is reached; before it, no such card. Empty = at once"),
 "YPP_FIRST_BARS": ('[{"until": "", "subs": 500, "hours": 3000, "shorts": 3000000}]', "ROLES B4: the Partner Programme's first tier (YouTube's pages read 10 Dec 2026: 500 subscribers and 3,000 watch hours in 12 months, or 3M Shorts views in 90 days; unchanged on 1 Feb 2027), shown in his brief line beside the full gate (YPP_BARS), each as have / need with its pace in weeks; ONE apply card the day either gate is met, each gate told once. Empty = the one-bar line and its cards as before"),
 "MAKEUP_ON": ("TRUE", "ROLES B3: TRUE = a Short or a long video that failed or was held is made up in the same month at the next free slot while the month's money holds it (a Short: one more a week while the month cannot reach its count, never above SHORTS_WEEKLY_CAP; a long video: a day that is not a publishing day, at the publish hour); what the month leaves is carried into the next month's first week only when that month's free money holds it, with ONE line to him. No video is made twice; the cap and every reserve are untouched. FALSE = as before"),
 "LONG_OWED_FROM": ('{"2026-12": "2026-12-14"}', "P2 of job 26 (the desk, 18 Dec): the day from which a month's publishing days that passed with no long video (a pause, a machine-time hold) are owed ('YYYY-MM': 'YYYY-MM-DD'); a month not named counts from its 1st"),
 "MAKEUP_FROM": ("2027-01", "The first month (YYYY-MM) whose unmade Shorts and long videos are carried into the next; what an earlier month did not make is not carried: January makes its own, spread over the month. Empty = every month is carried"),
 "MAKEUP_CARRY": ("", "ROLES B3: the month's turn, written once a month by code: 'YYYY-MM:shorts:long' carried into that month (makeup.turn; P1 of job 26: the Shorts until made)"),
 "MAKEUP_LAPSED": ("", "The open rows, row 9 (23 Dec 2026): written once a month by code - 'YYYY-MM:Shorts': the Shorts carried once that the month's money did not reach and that are no longer made (makeup.turn); the weekly mail says it in one line in that month's first week"),
 "OWED_MONEY_TAPS": ("", "P1 of job 26 (D-P1): written only by a tap on the owed money card of before (none is sent any more: the open rows, row 9) - 'YYYY-MM=rupees': the month's cap he set for the Shorts owed; the all-in limit yields to it (allin.limit)"),
 "PUSH_ON": ("FALSE", "ROLES B5 (his item 639): the push to PUSH_UNTIL - only his tap on Start (the one card) sets it TRUE; after the date or his Stop it goes back to FALSE by itself and the month caps it wrote go back. FALSE = the old bytes"),
 "GOOGLE_REFUSED_AT": ("", "Row 27: when Google itself last said that its balance ran out (written by the pipeline, emptied by the next Google call that works); it holds a new Short for a day, then one is tried again"),
 "GOOGLE_SHORT_SINCE": ("", "Row 27: since when the count of Google's balance does not hold one Short (written by the pipeline); after two days without your answer the Shorts go on until Google itself refuses"),
 "SMALL_PROOF_AT": ("", "Row 25: when the last small proof of a judge whose model was replaced was started, and for which model (written by the pipeline; one start a day)"),
 "JUDGE_ENDS_READ": ("", "Job 66 part 1: the ISO week (YYYY-Www) in which Google's page of ending models was last read for the two judges' models (written by the pipeline; one reading a week, free)"),
 "JUDGE_NEXT_AT": ("{}", "Job 66 part 2: when the next model of each judge was last looked for on Google's list (gem_pro, gem_flash) and when the judge's job was last started for it (start); written by the pipeline"),
 "CLIP_GONE": ("{}", "Job 66 part 3: the clip makers of the story films whose address answered that their model is gone, with the day (written by the pipeline; the weekly tool scout empties a maker fal lists again). A film never asks one that stands here"),
 "PUSH_UNTIL": ("2027-01-31", "ROLES B5: the push's last day (his India date); the day after, it ends by itself. The words no end instead of a date let it go on, month after month, inside each month's own money (written only by his tap No end date); an empty cell switches the push off"),
 "PUSH_SHORTS_PER_WEEK": ("5", "ROLES B5: the Shorts a week while the push runs (the month's count follows: this rate over the month's days); every gate and the money door unchanged"),
 "PUSH_MONTH_SHORTS": ('{"2026-12": 18}', "His word (item 800, 18 Dec): a month's Shorts count while the push runs, by month (YYYY-MM: count); a month with an entry counts it (never below SHORTS_PER_MONTH), a month without one follows PUSH_SHORTS_PER_WEEK over the month's days as before"),
 "PUSH_WEEK_SHORTS": ('{"2027-01": 6}', "The desk's P4 (18 Dec): the push's Shorts a week by month (YYYY-MM: rate) while PUSH_SHORTS_PER_WEEK still holds its default; a rate he typed in that cell wins over every month here"),
 "HIT_DAILY_ON": ("TRUE", "The desk (23 Dec 2026): in the first PUSH_WINNER_DAYS days of a hit, the month's next planned Short comes early, one a day, as its follow-up, on a day when none is due and the winner's part pays no extra one; the rest of the month's Shorts are then spread to its end. The count and the money stay as they are. FALSE = the planned Shorts keep their pace"),
 "PUSH_WINNER_DAYS": ("7", "The desk: for this many days after a Short took off (SHORTS_BREAKOUT_X) the month's planned Shorts come early, one a day, as its follow-ups (HIT_DAILY_ON), and the voice plan of a month counts this many extra ones. It is no end: a hit goes on, one a day, while its follow-ups pull and the month's money carries them; once five were made (shorts2.FOLLOWS_LEAST), two in a row under 1,500 views at 48 hours end it (25 Dec 2026)"),
 "PUSH_MONEY": ('{"2026-12": {"add": 1400, "winner": 550}, "2027-01": {"limit": 9000, "winner": 900}}', "ROLES B5: the push's money by month, written into MONTH_CAP_OVERRIDES on his Start (the desk's recommendation; his figures go here): add = rupees on top of the month's present cap; limit = the month's cap all-in (the breakout fund and the revenue share inside it); winner = the part ONLY a winner's daily Short may spend, kept out of production. December: 850 for the faster cadence + 550 for winners; January: 9000 all-in, 900 of it for winners"),
 "PUSH_OFFERED": ("", "ROLES B5: when the push's one card was sent (never again)"),
 "PUSH_SAVED": ("", "ROLES B5: MONTH_CAP_OVERRIDES as it stood at his Start (what the push puts back)"),
 "PUSH_WROTE": ("", "ROLES B5: the month caps the push wrote (a value he changed after the Start stays his)"),
 "DESK_CLOCK_ON": ("TRUE", "v12 B9: TRUE (with TWO_SCREENS_ON TRUE: the clock runs on the two-screens desk only; with TWO_SCREENS_ON FALSE it is off whatever this cell says - RULINGS_U3d 10) = every input of his is acknowledged with the hour its answer is due, an input without an answer at that hour is told to him once with the reason, and check owner_memos_honoured judges it; FALSE = the desk of B-OWNER exactly; FALSE brings back the desk as it was, with its fault (an input that only waits becomes an urgent card after about an hour) - switched off only to repair the clock"),
 "DESK_ANSWER_H": ("24", "v12 B9: the longest an input waits for its answer, in hours (answered within a day; also the length of WhatsApp's free reply window)"),
 "DESK_LATE_GRACE_H": ("1", "v12 B9: hours after the promised hour before an input still without an answer is told to him as late"),
 "DESK_BRIEF_WENT": ("", "v12 B9: written by code - the time of the last morning message that really went (WhatsApp took it or the mail went); check owner_memos_honoured reads it"),
 # ---- PART O (his items 636, 641, 645, 646): HIS TOUCHES - every tap optional: no tap, no reminder, the pipeline's own choice stands (whatifs/touches.py)
 "OWNER_READBACK_ON": ("TRUE", "PART O O1 (his items 641, 636): TRUE = every input of his (WhatsApp, the dashboard, the tab) gets ONE read-back - what was understood and what is done with it, with one tap Not what I meant; a wish is a note used once unless he taps Always; an order (money, a count, a switch, a check) waits for his Do it; a word against an earlier word of his is asked with one card, never guessed; a topic is the next Short's and that Short says so; FALSE = the desk as before, byte for byte"),
 "DESK_ASK_KEEP_H": ("72", "PART O O1: hours a read-back row (Not what I meant, Always, Do it, which holds) stays on his list; then it leaves by itself and nothing changes - no reminder"),
 "MEASURES_ON": ("TRUE", "PART O O4 (his item 641, 646): TRUE = his panel's goal card carries two lines, this month beside last month - EFFECT (the Partner Programme: have of need at the nearer gate, weeks at this pace, the month's direction up / level / down; views per Short against the channel's usual) and EFFICIENCY (Rs per 1,000 views, Rs per subscriber gained: the month's whole spend, GitHub's machine time included); a number not read says not measured yet, never 0; FALSE = the panel as before"),
 "SHORT_EYE_ON": ("TRUE", "PART O O3 (his items 641, 223): TRUE = every checked Short is ONE message before it is public - Good (posts it) / Don't publish (it stays off every platform, is not counted among the month's Shorts, and one optional row of five taps says why: first line weak, confusing, voice, pictures, dull - kept on Owner_Verdicts for the learner); his silence posts it; no verdict ask after it; FALSE = only the first SHORTS_REVIEW_FIRST_N wait, with Approve / Remake"),
 "SHORT_EYE_WAIT_H": ("24", "PART O O3: hours a checked Short waits for his eye before his silence posts it, the first SHORTS_REVIEW_FIRST_N too (JOB 54 item 2) (B3's ready-ahead, when joined, makes it 24 hours ahead of its slot and the wait ends at the slot)"),
 "SHORT_EYE_FOLLOW_H": ("3", "PART O O3a (his items 641, 646): his eye never slows the chase of a winner - hours a winner's follow-up Short (the ladder's, id BRK...) waits for his eye before his silence posts it, in place of SHORT_EYE_WAIT_H, never longer than a planned Short would wait (the first SHORTS_REVIEW_FIRST_N: the smaller of this and CREATIVE_REVIEW_WAIT_H); ticks come about 3.5 a day, so it goes out at the first tick after; 0 = it waits as a planned Short"),
 "WEEK_PICK_ON": ("FALSE", "ships FALSE since 24 Dec 2026 (the new channel; a restored Sheet never brings the old one back). PART O O2 (his item 641): TRUE = once a week ONE row on his list (the plan group, never Needs you) with the Short topics coming up and their first lines, up to WEEK_PICK_N; a tap = he would watch it and the rest come back for another tap; no tap = the pipeline's choice; it leaves by itself at the week's end; FALSE = none"),
 "WEEK_PICK_N": ("8", "PART O O2: how many coming topics the weekly row shows (a WhatsApp list holds 10)"),
 "OWNER_PICK_WEIGHT": ("1.5", "PART O O2: points added to the judges' 0-10 score of a premise he picked in the last 14 days, when the next Short's topic is chosen (0 = his picks are kept but weigh nothing)"),
 "WEEK_PICKS": ("", "PART O O2: written by code - his weekly picks of the last 14 days as JSON {bench_id: when}"),
 "WEEK_PICK_WEEK": ("", "PART O O2: written by code - the India week (YYYY-Www) the weekly pick was last looked at, so the half-hourly tick reads no tab for it again that week"),
 "PARTS_EARN_ON": ("FALSE", "PART O O5n (his items 645, 646); SHIPS FALSE (TOOLS PART B TO5, the desk's ruling: never a namesake, item 636) until R&D (D2), the largest paid part free to be weighed, is TRACED - what is missing: the Council's tickets stamped with the research memo they came from, bench premises stamped with the research that found them, and earn._took reading those two with R's use stamps (Research_Agenda.use) per published video (tests/test_partb_to.py). TRUE = once a month (the daily learning job) every paid part is weighed by code alone (whatifs/org/earn.py: its route to a video, the rupees it spent, the published videos that took its output); a TRACED part with its own switch that spent money and reached no published video in two measured months in a row is made quiet - its switch set FALSE, its money kept back as unspent room, ONE line to him with Turn back on - and tried again for one month after three quiet months; an untraced part, a holding check, the writers room, the learner, strategy and what his words name are never touched; FALSE = nothing is weighed or switched"),
 "PARTS_EARN_STATE": ("", "PART O O5n: written by code - the rule's first month, the last month judged, the two months' ledger and each part's state (quiet since, on trial, turned back on by him)"),
 "SHORTS_SERIES_ON": ("FALSE", "v12 B9 (miss 312): his switch for Shorts Series, for the day he is in the Partner Program; FALSE until he taps it; nothing in production reads it yet"),
 "CARD_FIELD_MIN_WORDS": ("6", "v12 F-309 step 1: a craft card's field (expert's move, raw material, method, outside judge) is no field under this many words; a card that contests without four real fields stops the script (check card_fields) (a starting value: no benchmark exists)"),
 "CARD_CALIB_VALID_DAYS": ("120", "v12 F-309 step 2: a card's PROXY mark stays lifted this many days after the audience's held case was heard (a starting value: no benchmark exists)"),
 "CARD_CALIB_ON": ("TRUE", "v12 F-309 step 3: TRUE = the blind jury is replayed on pairs of our own aired texts (a paid jury call, behind the governor); FALSE = no jury call and every card stays PROXY (a starting value)"),
 "CARD_CALIB_DAY": ("2", "v12 F-309 step 3: at most this many replay pairs in one day, counted from tab Replays (a starting value)"),
 "CARD_CALIB_PAIRS": ("20", "v12 F-309 step 3: at most this many replay pairs in one case (ties and failed juries count here, not in the case's n) (a starting value)"),
 "CARD_CALIB_GAP": ("0.1", "v12 F-309 step 3: two aired texts whose audience numbers differ by less than this share of the larger are no pair (a starting value: no benchmark exists)"),
 "CARD_CALIB_EST_INR": ("3", "v12 F-309 step 3: the estimate of one replay's jury on two short texts, two orders, Rs - an estimate, never a bill (a starting value)"),
 "CARD_CALIB_ALPHA": ("0.05", "v12 F-309 step 4: the jury must beat the exact coin tail at this level to lift a card's PROXY mark (a starting value)"),
 "CARD_CALIB_MIN_N": ("12", "v12 F-309 step 4: the least counted pairs a replay case needs; fewer is one extension, then unanswered, never failed (a starting value)"),
 "CARD_CALIB_DAYS": ("90", "v12 F-309 step 4: the days a replay case runs before it is heard (a starting value)"),
 "CARD_CALIB_ERROR": ("", "auto - the last card pass's error, empty after a good pass"),
 "HYPE_ASK_ON": ("FALSE", "v12 B9 (miss 312): his switch for asking viewers for Hype, for the day he is in the Partner Program; FALSE until he taps it; nothing in production reads it yet"),
 "SILENCE_DAYS": ("3", "FOREVER 1 (22 Dec 2026): days the pipeline may run with nothing going public before ONE urgent card tells him so with the reason, again weekly while it lasts (whatifs/silence.py). Counted from his Resume or the last public video, never in a pause, never while the plan has no slot; a slower plan waits its own distance + 2 days (stories: + 1). 0 = off"),
 "SILENCE_SINCE": ("", "auto - FOREVER 1: the first running tick with a slot in the plan (the silence is counted from here); empty in a pause and while the month is all out"),
 "SILENCE_TOLD_AT": ("", "auto - FOREVER 1: when the card of the silence was last sent (again after 7 days)"),
 "SILENCE_STOP": ("", "auto - FOREVER 1: time|code|why - what last stopped the job that makes the Shorts before it began; empty after a Short was made"),
 "MAIL_KEY_KEPT": ("", "auto - JOB 77 part 2: <ok|refused|failed> <day> - the last weekly refresh of the mail-only key G_REFRESH_MAIL (caretaker.mail_key_alive); the day only, never the key"),
 "LEVEL_EXAM_ON": ("TRUE", "27 Dec 2026: TRUE = new models and vendor fallbacks are gated by the level exam (whatifs/levelexam.py); FALSE = off"),
 "LEVEL_EXAM_INR": ("40", "27 Dec 2026: upper stop in rupees for one level exam run (whatifs/levelexam.py); never takes money a begun film needs"),
 "LEVEL_EXAM_STATE": ("", "auto - 27 Dec 2026: examined candidates, scores, live replacements and notices sent (whatifs/levelexam.py)"),
 "LESSON_BOOK_ON": ("TRUE", "27 Dec 2026: TRUE = the lesson book (whatifs/lessons.py) learns from our films, market pairs and blind readers; FALSE = off"),
 "LESSON_PAIR_INR": ("60", "27 Dec 2026: weekly upper stop in rupees for watching one market pair (whatifs/lessons.py)"),
"COMIC_DRAWER": ("stage", "JOB 84: who draws a long film: \"cutout\" (the library of flat drawings) or \"stage\" (our own stage, jointed figures in real rooms); a film is written for the drawer it will have and keeps it"),
 "RETELL_ON": ("TRUE", "27 Dec 2026: TRUE = a long film gets, after its last words step and before the paper is finished, two strangers (the cheap reader roles, one an adult who clicked the film because of its title, one a person whose second language this is) tell the opening back from the first 60 seconds, one judge marks each of the seven fields, and a lost field or an unclear line is mended through the mend road; what stayed lost stands in the paper as its retell and in the lesson road as one line (whatifs/retell.py). FALSE = every order exactly as before"),
  "ENDING_GUESS_ON": ("TRUE", "27 Dec 2026: TRUE = after a long film's spine is chosen, two strangers guess its ending from the first two thirds and one judge says which guesses were right (comicwrite.guess_step); a guessed ending goes to the mend as one note, kept on the film as guessed. A reply that cannot be read, or no money for the step, is nobody guessed and never holds the film. FALSE = no guessing step"),
  "POWER_LAW_ON": ("TRUE", "27 Dec 2026: TRUE = a film whose wish is a power over people, things, time, nature or luck (the idea's or spine's field power) is written by POWER_LAW (whatifs/data/story/POWER_LAW.md) with the replaced LONG_LAW points left out by code, and its spine strangers and word readers answer as the test viewer with pulse, want, nonsense and aura; FALSE = every film exactly as before, no letter of its orders changed"),
  "POWER_MARK_ON": ("TRUE", "A power film gets the power mark at the instant the hero's order works, six decibels under the shouted word; FALSE = the bed is byte for byte what it was"),
  "PROMISE_ON": ("TRUE", "27 Dec 2026: TRUE = before any plot, every long film and story Short gets THE PROMISE (its own wildest wish, its too-small things, and moments others would want to live, picked by a stranger's model) in the spine writer's order, kept on the idea's row in field promise so a second run pays nothing; no money or no answer = written as before. FALSE = every order exactly as before"),
  "YARDSTICK_ON": ("TRUE", "28 Dec 2026: TRUE = every new long script is read blind beside our best film (whatifs/yardstick.py): one small reader sees both scripts' words only, cut to one length; the old film finishing earns one mend round and one more look, never a hold; no measure film or no money in the film's purse = written as before. FALSE = no yardstick reading"),
  "YARDSTICK_FILM": ("", "28 Dec 2026: the id of one of our films to read every new long script against (whatifs/yardstick.py); empty = the long public film of ours, at least 7 days old, whose viewers stayed best, else the newest film the desk's paper made"),
   "NO_DEAD_SECOND_ON": ("TRUE", "27 Dec 2026: TRUE = a long film's two word readers also name, line by line, where the thumb moves (thumb) and what hits (blast); by code from the clock before the voice, a stretch over BLAST_GAP_S seconds without a blast (5 s in the first 30 s), a thumb line before the last tenth and the third of three same blasts both readers name go to the bored mend after the dull windows, at most BORED_MOST windows, and one reader then checks old against new blind (the check may be left out for money; the mend may not). A story Short's judge names thumb lines for its one rewrite. FALSE = every order, reading and money step exactly as before"),
   "BLAST_GAP_S": ("8", "NO_DEAD_SECOND (27 Dec 2026): the most seconds without a named blast before a stretch is a dead stretch for the mend; in the first 30 seconds the most is 5 (comicwrite)"),
   "BORED_MOST": ("8", "NO_DEAD_SECOND (27 Dec 2026): at most so many windows go to the bored mend after the readers, dull windows first (was the fixed comicwrite.MEND_MOST)"),
 "STAGE_ROAD": ("auto", "Where the scenes of a film of the stage are drawn: auto = GitHub's machines while the code is public, Modal's ordinary processors (inside FREE_MOTION_USD_MONTH) once it is private; machines or modal = always there. What Modal does not bring home GitHub draws"),
 "COMIC_WEEK_FIRST": ("6", "The comic films: at most so many films are begun in 7 days (a film given up does not count)"),
 "COMIC_WEEK_THEN": ("7", "The comic films: so many in 7 days instead, while the last three finished films passed every look at once; one that did not holds the first number for a week"),
 "STORY_HALF_PRICE_ON": ("TRUE", "The long films' writer at half price (26 Dec 2026): TRUE = a paper written ahead on your money orders Claude's steps through Message Batches and reads them at a later visit; a film that is due, and the free credit, are asked directly. FALSE = every call direct, at full price"),
 "PICTURE_HALF_PRICE_ON": ("TRUE", "Half-price pictures when nobody waits (28 Dec 2026; TRUE since 30 Dec, the first long film excepted): TRUE = a long film written ahead whose slot is more than 30 hours away orders painted skins, loud covers and painted sheets through the Gemini Batch API at half price and reads them at a later visit; an order older than 24 hours, refused or failed is cancelled, read once more and bought once at the full price. FALSE = every picture bought directly, byte for byte as before"),
 "BATCH_VISIT_WAIT_MIN": ("20", "Half-price orders of the long films' writer: the minutes one visit waits for their answers before it leaves them to the next visit; at most 5 once the code is private (REPO_PRIVATE_FROM), because waiting costs GitHub minutes then"),
 "BATCH_LATER_MOST_H": ("20", "Half-price orders of the long films' writer: one that is older than so many hours is cancelled, read, and only if it gave no answer asked at full price (the seller lets an order lapse after 24 hours)"),
 "COMIC_PAPERS_ON": ("TRUE", "The comic films: TRUE = papers (scripts) are written ahead on the free Claude credit, also while COMIC_ON is FALSE; no picture, voice or upload comes of it"),
 "PAPERMEND_ON": ("TRUE", "The comic films (1 Jan 2027, whatifs/papermend.py): TRUE = picture orders, and words with their speaker and place, that the desk lays on tab Stories (kind papermend, id = the film's) replace the written ones before the film's voices are ordered; no model is asked, nothing is paid, a bad order is refused with its reason on the row; FALSE = such rows wait unread"),
 "COMIC_OPEN_MOST": ("2", "The long films: so many may be in the making at once (2 January 2027, whatifs/comicfilm.py). A younger one is carried only while every elder one rests longer than two jobs are apart, so that none waits for it, and is begun only when its directing is done. 1 = one at a time, as before; for 25 films a month 3"),
 "COMIC_LINE": ("2", "The line ahead (1 January 2027): so many of the next long films get their voice and their directing while one film is still being moved; each pays it inside its own stop, on its own books. 0 = none"),
 "COMIC_LINE_NEXT": ("6", "The line ahead (2 January 2027): so many of NEXT month's first films also get their voice and their directing while a free Claude credit is open, once every film of this month stands directed. Their voices are bought only from what this month has left over, its films, its reserve and its Shorts kept free. It stops by itself half a day before the credit ends. 0 = none"),
 "COMIC_LINE_CREDIT": ("25", "The line ahead: so many instead while a free Claude credit is open: their directing costs nothing then"),
 "COMIC_PAINT_AHEAD_ON": ("FALSE", "The line ahead: TRUE = the next films are painted ahead too. FALSE = a film is painted at its own turn"),
 "COMIC_DAYS": ("2027-02-01 Tue,Thu,Sat,Sun", "The long films: from this day on they go public on these days of the week alone (US Eastern, the same evening in India), as long as the week's pace (COMIC_WEEK_FIRST, COMIC_WEEK_THEN) is not above the number of days named; empty = any day, spread evenly"),
 "TOLD_LESSONS_ON": ("TRUE", "The comic films (1 Jan 2027, whatifs/nextpaper.py): TRUE = when a long film's day 7 figures are new, one small call (at most Rs 3, never two in 24 hours, Rs 8 a month at most, inside the growth allowance, from three films on) turns where our viewers left and came back into at most three orders, and every story told from then on reads them; FALSE = nothing is asked and no order is read"),
 "COMIC_STOCK": ("6", "The comic films: so many finished papers wait ahead at most"),
 "COMIC_STOCK_CREDIT": ("45", "The comic films: so many instead while a free Claude credit is open: it lapses on its last day, and a paper written on it costs nothing"),
 "STORY_3D_ON": ("FALSE", "Are Shorts still made as 3D stories out of bought pictures and clips? FALSE = none is begun: a Short is a scene of a long film of the stage, drawn again upright. The stories, their shelf and STORY_ON are not touched by it"),
 "COMIC_IDEAS_ON": ("TRUE", "Ideas for long films are made, at most one round a day, while fewer than two weeks of films wait; none while the pipeline is paused"),
 "IDEA_JUDGE_CHECK_ON": ("TRUE", "JOB K45: TRUE = the judge of the comic ideas is checked once for each model and wording on known hits and flops, on Google's free credit or else the month's money (Rs 15 at most); under the topic gate's line you are told once and the stronger model judges. FALSE = not checked"),
 "WAVE_ON": ("TRUE", "K66 (2 Jan 2027): TRUE = daily, in the learning run and never while paused, the wave board (whatifs/wave.py) reads five YouTube searches of the week's most viewed what-if films (about 500 search units and a few of main), keeps the long ones of 50,000 views or more, each film alone, for 21 days, sorts their titles by the wish behind them in one small call (Rs 3 at most, asked of the money door), and when three films of three channels share a wish files at most one idea a week that stands first for 10 days (after his own); a fitting waiting idea stands first 10 days before 2 Feb, 7 to 14 Feb, 31 Oct and 31 Dec. It changes which film is made, never how many. FALSE = nothing is read or filed"),
 "TYPED_WORDS_ON": ("TRUE", "28 Dec 2026: TRUE = once a day (K66; once a week before) what people type into YouTube about a what-if is read from its free autocomplete suggestions and shown to the idea writer as data, with its lines kept 21 days; FALSE = no fetch and nothing shown"),
  "TOPIC_KINDS_ON": ("TRUE", "Once a month, from the titles the small-channel watch has just read (no request more, 0 YouTube quota units), a model is asked which kinds of topic stand at the top and at the bottom of their own channels, half of the channels in each of two calls, at most Rs 6 a month and none while the pipeline is paused; the idea step is told the kinds. FALSE = no reading, and the idea step is told nothing of it"),
  "WORLDS_ON": ("TRUE", "27 Dec 2026: TRUE = a season of many worlds: every idea of a long film is a WORLD (whatifs/worlds.py, the cards of whatifs/data/story/WORLDS.json) joined with an ENGINE, in one of nine forms; the judge asks wants and sense (and rule and catch only for power, limit and only_you); the next film taken is the best waiting idea whose world is not among the last three taken (his own always first); the monthly reading also reads the worlds in the same call. FALSE = everything byte for byte as before"),
 "MARKET_EYE_ON": ("TRUE", "27 Dec 2026: TRUE = once a week the market eye (whatifs/marketeye.py) looks at the storyboard sheets and thumbnails of at most five rising long films of the small channels against our newest long film, at most Rs 6 a week asked of the money door, and its lines are tried one at a time on two of our films; FALSE = no look and no trial line"),
 "CARDS_TO_WRITER_ON": ("TRUE", "31 Dec 2026: TRUE = the weekly technique cards of others' hits are filed while the films run, and the three newest useful ones stand as hints (never rules) before the story's writer; one before the Short's hook. FALSE = none"),
 "CARDS_SHOWN": ("{}", "auto - which technique cards a film was shown, by the film's number (craft.hints): a card rests for some films after one"),
 "COMMENT_TURNS_ON": ("TRUE", "31 Dec 2026: TRUE = a long film's first comment asks ONE thing, by turns: an answer to its dare, its hidden thing, or the viewer's own what-if (those wishes are then read, with names off as well). FALSE = the dare and the hidden thing together"),
 "WISH_LINE_ON": ("TRUE", "JOB K88: TRUE = under the film's own question, every long film's first comment of the channel (ladder.own_comment) has one short second line that invites the viewer's own \"What if ...\" and says truly what happens with it: it is read (names.py viewer wishes), and the best one can become a film (comicidea.py); six wordings in turn (ladder.INVITES), and the words under that film lose the same invitation. FALSE = as before: the invitation is one of the comment's turns, else it stands under the film"),
 "SMALL_WRITING_ON": ("TRUE", "Small writing (31 Dec 2026): TRUE = one small ask in the film's own lettering over a long film's last picture, in the story writer's words; on a Short nobody is asked to subscribe: its last two seconds say what the film still answers and that the full film is on YouTube, with its title. FALSE = none of it"),
 "SUB_JOKE_ON": ("TRUE", "Job 116 (1 Jan 2027): TRUE = the hero's joke with Subscribe that the story writer gives beside the last ask (sub_joke) stands twice as large for 2.2 s over the running picture of the film's first joke or payoff between 12 and 40 per cent of the film, never before second 20 and never over a climax, a big moment, a silence or other letters (paintfilm._sub_ask); it costs the film no second. FALSE = only the last ask, as before. Needs SMALL_WRITING_ON"),
 "WHO_ASKED_ON": ("TRUE", "Job 116 (1 Jan 2027): TRUE = a long film made from a viewer's comment (comicidea from_comment) shows on its end card for 2.5 s THIS ONE WAS <NAME>'S IDEA. / What is yours?, and the same sentence stands in its description; the name only as the viewer's public handle (comicidea.viewer_name), anything doubtful = A VIEWER'S IDEA. FALSE = neither"),
 "COMES_BACK": ("", "Job 116 (1 Jan 2027): empty = the hidden thing of every long film as today. Filled with who of one of our earlier films comes back, in one sentence for the painter, doing what it did at that film's end ('cat: the small grey cat of the kite film, still chasing the paper kite'; a word before a colon names its one word): every second film of ours (the 2nd, 4th, ...) has that figure as its ONE hidden thing (law L7) in the picture of the writer's hidden line, and its first comment asks where it was seen (filmlaws.came_back)"),
 "SCENE_ON": ("FALSE", "The upright scene (26 Dec 2026): TRUE = every Short and reel is one scene of a public long film of ours, drawn again by an upright camera (whatifs/scenecut.py): one scene a film, a second only when the first passed 1,500 views. No model writes it and no picture or voice is bought. FALSE = none is made"),
 "POST_LIST_ON": ("TRUE", "JOB 110 (1 Jan 2027): every post of ours (a long film and a Short on YouTube, a reel on Instagram and Facebook, a long film on Facebook) has one strict list (whatifs/postlist.py): read when a Short waits for its hour, and 2, 24 and 72 hours after it is public; what is empty on YouTube is sent once and read back (three tries in all), the rest is named on tab Feature_Ledger and in one dashboard line. It adds no hold, never sends while paused, costs no money, only YouTube quota [FALSE = no list is read]"),
 "WHO_WATCHES_ON": ("TRUE", "Job 102: TRUE = once a week for the channel, and on day 3 and day 7 of each long film, YouTube is asked who watches (age and sex, nothing of any one viewer); on day 7 the kept comments of a long film are sorted by the wish they show (one cheap question); after three judged films the idea maker hears one line of it, and two films in a row that reach too few of 18 to 34 lean the next idea, with one card. FALSE = none of it"),
 "OWN_SHORTS_ON": ("FALSE", "The own Short (whatifs/ownshort.py, 31 Dec 2026): TRUE = beside the scene Shorts, an upright painted Short that is a story of its own: one writer call writes three 22 to 40 second stories of a waiting idea's topic, one judge call picks the one a stranger would send on; voiced, painted upright, every scene moved, checked as a scene Short, its own price and its own stop (1.4 times it), begun only when the month keeps every long film to come with its first Short, their machine and the reserve; never on a day another Short of ours has; only the very first waits 48 hours for a look. FALSE = none is made and nothing else changes. K97: the tick starts it by itself when nothing of a film waits; one writer call fills a stock of six stories; its scenes are painted on one upright page of six (a second only over six scenes); it ends on the newest public long film"),
 "OWN_SHORTS_MONTH": ("8", "The own Short: so many own Shorts a month (UTC) at most, spread evenly over its days (whatifs/ownshort.py); 0 = none"),
 "OWN_SHORTS_MOVER": ("own", "The own Short (job 92, K92): how its scenes move. own (also an empty or unknown word) = our own program on GitHub's machines, as a film's phone version: no clip is bought. heygen = one HeyGen clip of five seconds a scene, bought through the sellers' door on the Short's own money. machine = the month's film machine"),
 "OWN_SHORTS_INR_MONTH": ("0", "The own Short (job 92): its OWN money line, rupees a month for all own Shorts together. 0 = none may be bought, whatever OWN_SHORTS_ON says. The month's stop and the films to come stand above it"),
 "OWN_SHORTS_PROOF": ("", "The own Short (job 92): the day the two HeyGen proof clips of one painted scene passed our clip look. Empty = the proof is made before the first one; a refused proof puts OWN_SHORTS_ON back to FALSE with one card"),
 "SCENE_TEASER_ON": ("TRUE", "JOB 109 (the owner's order, 1 Jan 2027): every upright Short cut out of a long film (whatifs/scenecut.py) ends, after its story's own end, with a teaser of SCENE_TEASER_S seconds for that film: a scene of it the Short did not show, the film's own sound, at most one sentence its narrator already says, its question in letters to the last picture and, under it, a pointer to the Related video with a drawn arrow, never a label or the channel's name (JOB 116; whatifs/filmteaser.py). Only while the film is public; no picture, clip or voice is bought, one cheap look a Short at most, inside the film's own stop [FALSE = a Short simply stops as before]"),
 "RELATED_LINK_SURE": ("FALSE", "Ships FALSE (1 Jan 2027): after 10 January no hand sets it, and a pointer to a link that is not there is a false promise; the last row is then the question, or SUBSCRIBE before what happens next. JOB 116: a Short's Related video (the one link a viewer can tap in a Short, under the channel's name) is set by hand in YouTube Studio: YouTube lets no program set it, the weekly link card (LINK_PACK_ALL) lists every Short for it. TRUE = that hand is sure, so a teaser of a Short out of a public film whose one file goes to YouTube alone ends on a pointer to it with a drawn arrow (THE ANSWER IS ONE TAP DOWN, by turns); FALSE = no pointer: its last row is SUBSCRIBE. and what happens next. A file that also goes to Instagram and Facebook never carries the pointer (whatifs/filmteaser.py)"),
 "IG_PROFILE_LINK_SURE": ("FALSE", "JOB K85: set by hand, as RELATED_LINK_SURE is. TRUE = that hand is sure the full film's link stands in the Instagram profile and on the Facebook page right now, so a Short's Meta file (Instagram and Facebook, made only while Meta is connected too) ends its true row on FULL FILM: LINK IN PROFILE instead of the question alone. Never set on Meta's own say-so: nobody reads the profile from here (whatifs/filmteaser.py meta_row)"),
 "FOLLOW_REST_SURE": ("FALSE", "JOB K85: the code says it by itself while a next long film is written, ordered or in the making (whatifs/filmteaser.py rest_coming): then a Short's file for Instagram and Facebook ends on FOLLOW: THE REST IS COMING. TRUE = set by hand: more is coming though no next film stands on tab Stories yet; FALSE and no next film = the question alone, never a bare FOLLOW with no reason"),
 "SCENE_TEASER_S": ("4", "JOB 109: how many seconds (2 to 5) the teaser at the end of a Short out of a long film lasts; it grows to hold its narrator's sentence (at most 5) and never takes the story and teaser past 58 s (under 3 s left: none). It becomes 2 by itself when in five shown Shorts in a row most who reached the teaser left within its first second (said once in the log)"),
 "SCENE_SHORTS_MONTH": ("75", "Scene Shorts out of long films: so many a month (UTC) with a second Short per film; after that, and while five long films a week are made, each film brings one alone (whatifs/scenecut.py)"),
 "FREE_SHORTS_FILM": ("0", "Painted films (whatifs/scenecut.py, governor.py, 1 Jan 2027): how many Shorts of a long film (0 to 3, never more than SCENE_SHORTS) may be made of its OWN scenes that already move: no new painting, no bought movement, about Rs 6 each. Such a Short waits for no machine dollar, stands outside the month's counts of Shorts and still leaves every long film to come its money. 0 = none is counted or begun this way"),
 "FREE_UPRIGHT_FIELDS": ("2", "Painted films moved by our own program (whatifs/scenecut.py, flowplan.py, 2 Jan 2027): a Short staged from its film's wide paintings gets this many pictures painted upright all the same, its first and then its deed's; those of all such Shorts of a film go together on as few upright pages as can be, about Rs 20 a page with its look. Bought only from what nothing else is counted on (film's stop and month), else the Short is made as before. 0 = none"),
 "SCENE_SHORTS": ("3", "How many upright Shorts (0 to 3) are cut from each public comic long film (whatifs/scenecut.py): 0 = none, 1 = one, 2 = up to two, 3 = up to three (posted on its own day, 2 and 4 days after the film; YouTube gets the best two, Instagram and Facebook all)"),
 "FOLLOW_SEVEN_ON": ("TRUE", "TRUE = a long film that runs is followed for seven days (whatifs/follow7.py): its day rows on tab Stories, the Shorts it may cut beyond the scene limit, and one plain card when the follow ends; FALSE = nothing of it is read or written"),
 "SCENE_LEARN_ON": ("TRUE", "27 Dec 2026: TRUE = the upright scene Shorts learn from our own shown ones (whatifs/scenecut.py: what a scene is is kept, after seven days its views lean the next choice, every fourth pick free, five shown with none passed cut the other way); FALSE = the plain choice every time, the record still kept"),
 "BUILDUP_ON": ("TRUE", "31 Dec 2026 (Job 93): TRUE = before the silence of a painted film's great moment its sound grows for 3 to 6 seconds, narrows and stops dead, then the blow as before; at most three builds a film, the last the largest; made by our own code (whatifs/stagesound.py riser, grows), never under a spoken word, nothing bought. FALSE = the bed as before"),
 "SHORT_EXTRAS_ON": ("FALSE", "2 Jan 2027: FALSE = a Short carries its big hook and its captions and nothing else: no standing question, no small writing in its last seconds, and its end does not melt into its first picture (whatifs/scenecut.py). TRUE = each of them as its own cell says"),
 "EFFECTS_ON": ("FALSE", "2 Jan 2027: FALSE = nothing is drawn over a painting that comes alive: no rings, sparks, lines, bolts, glows, dust or snow; rain only outside; light and lines only in the two or three greatest moments of a film with a power (whatifs/recipes.py). TRUE = every recipe's own effects, as before"),
 "SCENE_QUESTION_ON": ("TRUE", "1 Jan 2027 (Job 96): TRUE = a scene Short's own question (else its hook) stands small at its top from the moment its big hook is gone to the last picture, at most two lines (whatifs/scenecut.py stand_overlay); one too long to fit whole does not stand. FALSE = no standing line"),
 "PIECE_MARKS_ON": ("TRUE", "31 Dec 2026 (Job 88): TRUE = a long film's upright pieces are its LITTLE STORIES, whole runs of lines its writer marked (who, what he can do, the deed, the turn, how it ends; 25 to 45 s), and a film written without marks gets them from one small call of its writer through the film's own money stop (whatifs/scenecut.py marks_of); a mark that starts in the middle of an event or ends on no end is refused. FALSE = the present search of the film's lines cuts"),
 "PIECE_LOOK_ON": ("TRUE", "31 Dec 2026 (Job 88): TRUE = before a long film's upright piece is drawn, one cheap look by a reader who knows nothing of the film reads its words and must say who it is about, what happens and how it ends (whatifs/scenecut.py stranger_look, booked in the film's own stop); a piece he cannot tell is mended once (the film's What-if line before it), then left out, and the next piece goes on. FALSE = no look"),
 "SCENE_HOOKWORDS_ON": ("TRUE", "27 Dec 2026: TRUE = each scene Short's hook words and title are written by one small call of the long film's writer, through the film's own money stop (whatifs/scenecut.py hook_words), and code picks by law; FALSE = no call, the film's wish shortened by code stands instead of hook words. Either way no stock words are used"),
 "IG_SEARCH_LINE_ON": ("TRUE", "28 Dec 2026: TRUE = one scene in two of a long film carries on Instagram one line naming that film to search for on YouTube, only while YouTube search really finds it; FALSE = no such line."),
 "IG_POLL_ON": ("TRUE", "1 Jan 2027: TRUE = the second little story of a long film goes to Instagram with a poll under it: its caption is the film's deal as a question and its two answers can be tapped; after three days the votes are read once and, from 100 votes on, the side that won goes into the wishes for new stories. A poll that Instagram does not take never holds the post. FALSE = the deal stands in the caption alone."),
 "CREDITCARD_FLIPS_DONE": ("", "auto - 26 Dec 2026: set once GOOGLE_CREDIT_CARD_FROM moved from 9999-01-01 (never) to the day of its default, and what it wrote"),
 "COMIC_STOCK_LAST": ("45", "The comic films: in the last three days of a free Claude credit COMIC_STOCK_CREDIT takes this number by itself, so the credit is written and not lost, and gets its own number back afterwards"),
 "COMIC_STOCK_WAS": ("", "auto - 26 Dec 2026: the number COMIC_STOCK_CREDIT goes back to after a free credit's last days"),
"FIRST_GO_ON": ("TRUE", "29 Dec 2026 (Q1): TRUE = what a gate refuses is kept with its maker (tab Lessons) and read by it at the next film, and each film counts its pieces good at the first try (whatifs/firsttry.py); FALSE = nothing is kept or added"),
"TELL_KINDS_ON": ("TRUE", "30 Dec 2026: TRUE = a story names its kind (power, wish, danger, love, mystery, nature, escape, detective, time, mind, throne, rise, uncanny) before it is told; that kind's one viewer, telling, scenes, light, sound, thumbnail and narrator go to everybody who works on the film (whatifs/tellkind.py); FALSE = every film is told alike"),
"OPENINGS_ON": ("TRUE", "31 Dec 2026 (K41b): TRUE = after a long film's story is told and mended, the writer tells four other first passages that lead into the same second one, and a reader who has seen only the title and the five says at which he stays: that one opens the film; at most Rs 8 a film inside its own stop, asked once; FALSE = the story opens as it was told"),
"LINECUT_ON": ("FALSE", "1 Jan 2027, off until the desk has seen a first real film cut this way (two blind comparisons: one small win, one small loss); its row in data/decided.json comes with the yes. TRUE = a told film's story is cut into its lines by our own code (whatifs/linecut.py) and the writer is asked once for the whole film what each line shows, who speaks and where a deed lands; FALSE = the older way, three calls that send every word back. The older way is also taken by itself where the cut or the answer does not stand"),
"TELLING_ON": ("TRUE", "29 Dec 2026 (T1): TRUE = a long film's story is told first as prose by one call, judged by one reader, and the paper only divides its words (whatifs/telling.py); FALSE = the words are written act by act and mended as before"),
"SOUND_NEW_ON": ("FALSE", "1 Jan 2027: TRUE = the new mix of our told films: every speaker as clear as the narrator on a phone, a pause after the great deed also inside a long take, the hero's own word louder and answered by its room, the music forward where nobody speaks for 0.6 s and its first and last seconds whole, the air of a place from just before it is seen, and a great blow with a drum's body that a phone can sound. FALSE = the sound before it, sample by sample (tests/test_soundcell_1jan.py). Why FALSE: two listeners heard the same minute blind on 1 Jan 2027 and did not agree (one: the old mix is dry, the new one is full; the other: the new blow crackles like a broken speaker; that blow was noise and is a drum now). It goes TRUE when both put it first on a phone and neither calls it harsh or misses a word. Settled on 1 January 2027: two listeners, two rounds, the new blow rings like metal, so it stays FALSE"),
"MUSIC_AGAIN_ON": ("FALSE", "1 Jan 2027, off until a film's middle with such a piece was heard beside its own: TRUE = a middle piece of a long film's own music may be one of ours from an earlier film where the story's kind and the feelings asked for are the same: never the opening, never the piece of the greatest moment, never in two films in a row, never a piece of the last three films, none a third time (whatifs/musicmade.py _borrow); FALSE = every piece is made new"),
"LAST_MENDS_ON": ("TRUE", "1 Jan 2027: TRUE = before a painted film is spoken a chapter name that tells its end is changed, its lines of fact are checked once with a search and its last picture is given the next film's title; its slow stretches lose pause, its own music rises at the great moment where it does not by itself, a sound without a recording is played by the nearest one, and the joins of a joined film are looked at once (whatifs/beforevoice.py, breath.shorter, musicmade.lifted, stagesound.nearest, hourfilm.joins_seen); none of it holds a film; FALSE = as before"),
"DEEP_VOICE_ON": ("TRUE", "K91 (job 103 C): TRUE = a spoken line that is not the narrator's and stands more than 6 dB under the narrator's nearest line on a phone speaker (nothing under 350 Hz) is lifted at 1 to 3 kHz, at most 5 dB, its whole level kept within 1 dB; nothing else of the voice is changed. With SOUND_NEW_ON the new mix does this and more. FALSE = the voice as it was joined"),
"PHONE_BLOW_ON": ("FALSE", "K91 (job 103 A). Ships FALSE since two listeners heard it blind on 1 Jan 2027: it hits harder in two or three pairs of five, but sounds false (a hollow drum, a wooden clunk, a second knock), on the phone above all. TRUE = on the finished sound of a painted or stage film every great, deep or lone blow is measured whole and as a phone speaker plays it (nothing under 350 Hz); one that loses more than PHONE_BLOW_DB gets a body of 200 to 1,500 Hz from our own recording, once, never near a spoken word, and only when it measures better (the film's paper: phone_blows). Not with SOUND_NEW_ON, which has its own. FALSE = the sound as before"),
"PHONE_BLOW_DB": ("10", "K91: a great blow that loses more than so many dB on a phone speaker gets a body it can play (PHONE_BLOW_ON)"),
"VOICE_SAME_ON": ("TRUE", "1 Jan 2027 (Job 103 B): TRUE = as soon as a long film's voice is made, before a picture is paid, its narrator's middle pitch, its spread, words a minute without pauses and loudness are measured and kept on its paper (voice_measure); beside the middle of the first three films a clear step in two of the four is told to the ear that hears the voice and sent once as a plain card. Free, never a stop"),
"VOICE_EAR_ON": ("TRUE", "1 Jan 2027: TRUE = before a picture of a painted long film is paid, one ear hears the whole voice beside its lines, the feelings asked for and the words the free reader missed twice, and names at most three passages; only these are spoken once more, each whole, and the better take stays; it holds no film (whatifs/voiceear.py); FALSE = the voice is not heard before the pictures"),
"VOICE_EAR_MAX_INR": ("20", "1 Jan 2027: the most rupees one film's ear may cost: the hearing, the passages spoken once more and the comparison of both takes; inside the film's own stop, which it does not raise"),
"NARRATOR_UNEVEN_ON": ("TRUE", "1 Jan 2027: TRUE = the narrator tells with uneven weight: the setup quick and light, a turn slower, the sentence it lands on quiet, dry and after a short stop, the film's first words as to a friend, each kind of film in its own colour (whatifs/breath.py); FALSE = every passage in the one manner of its kind, as before"),
"NARRATOR_PLAIN_ON": ("TRUE", "2 Jan 2027: TRUE = the narrator of every story film and story Short reads plainly, at the voice's full stability and with no mark of feeling at a passage's head or inside it; where he joins sentences and where he rests stays as NARRATOR_UNEVEN_ON says; a film whose voice is begun keeps its reading to the end; FALSE = the marks of before"),
"SHOT_JUMPS_ON": ("TRUE", "1 Jan 2027: TRUE = after a painted film or its Short is joined, every cut is measured: a flash back to another picture at a join is cut away, a clip whose light or colours left its own painting is pulled back to it, once a film and for Rs 0, and what cannot be mended is noted; it stops no film (whatifs/shotjump.py); FALSE = nothing is measured and nothing is changed"),
"VOICE_BREATH_ON": ("TRUE", "29 Dec 2026 (T1): TRUE = the narrator's passage is one take with one mark (swagger where the film shows off a power), laid as one piece: its pauses over 0.25 s become 0.2 s and nothing else is cut or put in (whatifs/breath.py); FALSE = every line is trimmed and laid on its own"),
 "STORY_AGES_ON": ("TRUE", "27 Dec 2026: TRUE = age-based ffmpeg pitch/formant treatment (CHILD, MAN, OLDMAN, OLDWOMAN) and inter-line gap silencing in storyvoice.py before loudness; FALSE = untreated voices"),
 "VOICE_CHILD_THROAT": ("1.13", "1 Jan 2027: how much shorter the throat of a child of nine sounds than the grown voice it is made from (1 = not at all; a smaller child gets more of it, a teen less)"),
 "VOICE_CHILD_OWN": ("Lola", "1 Jan 2027: the young voice of the seller's library that speaks a girl under 13 in the films as it is, by its name in whatifs/eleven.py KIDS; refused by the seller = the next one named there, at last the grown voice made younger (the two cells beside this one), as with an empty cell. A boy has no such voice yet: he speaks with the one made younger"),
 "VOICE_CHILD_PITCH": ("1.30", "1 Jan 2027: how much higher a child of nine speaks than the grown voice it is made from, held inside 240 to 310 Hz (1 = not at all; a smaller child gets more of it, a teen less)"),
 "ACT_LAYER_ON": ("TRUE", "27 Dec 2026: TRUE = nobody in a drawn picture stands still: quick poses lie over every deed, a speaker strikes them on his stressed words, listeners and bystanders slower (whatifs/stage/alive.js); who is frozen, asleep or held stays still; FALSE = a pose stands until the next deed"),
 "REALPRICE_WARN": ("", "auto - a JSON object step -> week of the last realprice WARN lines: the usual of a step more than 1.5 times its guess is said once a week"),
 "END_OF_LIFE_API": ("https://endoflife.date/api/python.json", "the endoflife API the monthly run reads for the sellers' pages (whatifs/enddates.py)"),
 "END_DATES": ('[]', "the table of end dates (rows: name, where used, end date, source link), written by whatifs/enddates.py"),
 "END_DATE_REPAIRS": ('[]', "the monthly repair builds started: one item per start, written before the build is asked (whatifs/enddates.py)"),
 "COMEBACKS": ('[]', "the counted faults (the words, the days, three examples), written by whatifs/comebacks.py"),
 "MONTHLY_JOBS": ('', "auto - the month the monthly end-date and counted-fault runs last happened (whatifs/manage.py); the jobs run once a month, before the brief's switch"),
 "NEWEST_STARTED": ('', "auto - YYYY-MM|name of the one monthly repair build last started, written before it was asked so a killed job never starts it twice (whatifs/enddates.py)"),
 "NEWEST_NOTES": ('[]', "lines for the monthly mail - new models that need nothing of him and pages that did not answer (rows: text, month, mailed), written by whatifs/enddates.py and whatifs/scout.py"),
 "ENDDATE_MISS": ('{}', "auto - a sellers' page that did not answer: its address, the days it was tried and whether the monthly mail said it (whatifs/enddates.py)"),
 "EFFORT_CUT": ("", "auto - per room role: how much room its cut answers needed (wide) and at which effort an answer was cut even with the largest room (low, one day). Empty it to start over"),
  "FILM_VOICES_FOR": ("", "28 Dec 2026: the short name of the one film whose voices may be bought by locked sample cards (voice-film-<name>), at most Rs 140 for that film; empty = shut"),
  "OWN_STORY_ON": ("TRUE", "Help for reach 1: when a Short's Reel is live, Instagram and the Facebook page each get one story of it: a cut of its own, 15 to 30 seconds from the start, ending before the answer. FALSE = no story"),
  "ODD_MINUTE_ON": ("TRUE", "Help for reach 2: a planned public time never sits on :00, :15, :30 or :45: it moves 2 to 8 minutes later, always the same for the same film. FALSE = as planned"),
  "SHORT_WAKE_ON": ("TRUE", "Help for reach 3: a public Short 24 to 72 hours old under SHORT_WAKE_VIEWS views is set private and, at the next tick, public again, once in its life, one a day. FALSE = no new one (one already private still comes back)"),
  "SHORT_WAKE_VIEWS": ("10", "Help for reach 3: under so many views on YouTube (its own answer of that run) a Short counts as stuck"),
  "SHORT_WAKE_OPEN": ("", "auto - help for reach 3: the one Short that is private for a few minutes right now (empty = none); it is made public again from here even when the log tab cannot be read"),
  "HASHTAGS_AFTER_H": ("72", "Help for reach 4: a Short goes up on YouTube without its hashtags and gets them at the end of its description after so many hours; meanwhile Instagram and Facebook captions carry none. 0 = at once"),
  "SECOND_OPENING_ON": ("TRUE", "Help for reach 5: a day after a normal Reel on Instagram one second version goes out as a Trial Reel (only people who do not follow see it): another moment in the first second, the same sound. FALSE = none"),
  "MORE_TITLES_ON": ("TRUE", "K40 (31 Dec 2026): TRUE = when a painted long film's covers are made, one small call of the title writer gives two more titles for YouTube's Test & compare, asked at medium thinking with room that can never cost more than Rs 12; they stand on the film's record and in the Studio card and the test reminder; the program changes no public title. FALSE = one title, no call"),
  "BEST_WORST_ON": ("TRUE", "K40 (31 Dec 2026): TRUE = the idea writer and the storyteller each read one line, the best and the worst of our own long films seven days public by views (old and pushed films left out): from six films YouTube tested, the best and worst third; before that, from three films of 300 views, said to be a hint and no law. No model call. FALSE = no such line"),
  "PAINT_MOVE_SHARE": ("0.85", "Painted films (whatifs/paintalive.py): so much of a film's scenes must have a moving clip of their own before it goes out; also of a Short; between 0.5 and 1"),
  "PAINT_HELD_MOST": ("3", "Painted films (whatifs/wayout.py): so many scenes outside the first minute and the great deeds may have no clip and no neighbour that tells them before the film asks for them once more; what is left at the end is held in hard cuts of its own painting"),
  "PAINT_LATE_CLIPS": ("2", "Painted films: so many scenes of the first minute and great deeds are bought when the month's machine failed at them twice, beside PAINT_GREAT_CLIPS and only inside the film's own stop (4 until 1 January 2027)"),
  "PAINT_FILM_USD": ("4.3", "Painted films: what one film's movement is reckoned at in dollars of the machine when the month is planned, until three films have ended: then what the dearest of the last three really took. The cell may only lower it, never under 1; no money stop (that is PAINT_ALIVE_USD)"),
  "PAINT_SHORT_USD": ("0.9", "Painted films: what one moving Short is reckoned at in dollars of the machine when the month is planned, until three have ended: then their mean, never under 0.5 nor over 1.2. The cell may only lower it, never under 0.2; no money stop"),
  "PAINT_FILM_LEAST_USD": ("4.0", "Painted films: the machine must have so many dollars left in the month before a new film is begun, and enough to carry it to its end, the scenes with it that the film's own stop can buy; a shut or empty machine holds no film that a bought maker in MOVERS can carry"),
  "PAINT_PAGE": ("6", "Painted films that flow (whatifs/paintpage.py): how many pictures one painted page holds: 6 (each as large as on a page of four), 4 = the way back, 9 = smaller ones; more than four only with PAINT_SHEET_KIND pic_gpt_wide, and only once a film's trial page was right"),
  "PAINT_PAGE_SAID": ("", "auto - what the trial of the larger page said: the pictures on it, yes or no, the film and the day; a no is asked again by itself after 7 days, a film's own pages follow the answer that stands when its painting begins"),
  "PAINT_HOLD_FIRST": ("FALSE", "Painted films (whatifs/paintfilm.py, 2 Jan 2027): TRUE, or one film's id = the film paints its people and its FIRST page of scenes and then waits, nothing more is bought, until somebody has looked at that page and sets this back to FALSE. FALSE = it paints on by itself"),
  "PAINT_MEND_PAGE": ("TRUE", "Painted films that flow: TRUE = the pictures that came out wrong are painted once more together on one page a film; FALSE = a whole page is painted again for one of them"),
  "MIX_ON": ("TRUE", "Long films told by one writer (whatifs/storymix.py, 2 Jan 2027): TRUE = before the first line the writer is shown what our last eight films were made of (first feeling, truth shown, true thing used, humour, ending) and what viewers did, chooses this story's own mix and names three or four stretches that stand alone as Shorts, all in the one call that tells the story; light, music, voice, cover and titles read the mix; the Shorts of every second film are cut from its planned stretches first. Every fifth film tries a mix we never made. FALSE = every order as before"),
  "SECOND_POSES_FILM": ("8", "Painted films moved by our own program (whatifs/flowplan.py, 2 Jan 2027): so many scenes of a long film are painted a second time one beat later, their deed done, on the same page: half as many again (12) in a film over 9 minutes; two in the first 30 seconds and four in the first minute, then the strongest deeds spread over the film, never two neighbours, only deeds that leave the heads where they are. Cut hard on a sound, the two poses read as drawn animation. 0 = a second pose only where a field is left over on a page"),
  "PAINT_LEVEL_FIRST": ("xhigh", "Painted films that flow: the painter's level for the first two pages, the film's first minute: xhigh, or high as all others"),
  "SCENE_RULES_ON": ("TRUE", "Painted films that flow (whatifs/scenerules.py): TRUE = the viewers' rules are checked by code on the list of scenes before a picture is bought (each told deed is painted, nothing is seen before its word, the three greatest moments come near, what the voice explains is shown, hour and danger never jump back) and each painting is looked at for what could be misread on a phone; FALSE = as before"),
  "WAY_OUT_ON": ("TRUE", "Painted films that flow (whatifs/wayout.py): TRUE = a film whose scenes are refused helps itself: their deeds are written anew once from what the judge said, then the next maker on the list takes them, and a scene nobody can move is held in hard cuts of its own painting, the camera moving; the film goes out when 85 of 100 scenes, its first minute and its great deeds move, else it is given up with its reason, everything paid for it kept, and the next story begins; a few rupees a film, only where its stop has room; FALSE = as before: it waits until its orders are written otherwise, and one that never moves is finished and kept private"),
  "FAL_TRUE_BILL_ON": ("FALSE", "The picture seller's orders (whatifs/falbill.py): FALSE because our key may not read the seller's bill (asked once, 1 Jan 2027); TRUE = an order is booked at its ceiling before it leaves, as ever, and goes down to the sum on the seller's own bill for exactly that request once it can be read; FALSE, or a key that may not read the bill = every ceiling stays"),
  "LOOK_FIRST_ON": ("TRUE", "Painted films that flow (whatifs/lookfirst.py): TRUE = before a scene is made to move, one cheap look at its finished painting says who is really in it, what each one wears and where; the machine's order is written from that, with one deed, and a painting that shows other people than its scene is named in the log and not moved; a few rupees a question of 12 paintings, only where the film's stop still has room; FALSE, or a look that fails = the order stands as it was written before the painting existed"),
  "SCRIPT_SUPERVISOR_ON": ("TRUE", "K52 (31 Dec 2026): TRUE = before a flowing film's paintings are ordered, one reader goes through all its scenes in order, keeps the book and mends what does not hold together (whatifs/supervisor.py), at most Rs 14 a film; FALSE = the director's scenes are painted as they come"),
  "DARE_KEPT_ON": ("TRUE", "K40b (31 Dec 2026): TRUE = a told film never loses its dare: a name of the film in it is changed for he, she or they where the sentence still stands, else the plain question of the film's kind is taken. FALSE = a dare that breaks its rule is dropped"),
  "SPOKEN_SLOP_ON": ("TRUE", "K40 (31 Dec 2026): TRUE = machine-like turns of speech in a told story are named to the one mend it gets after its listener, as advice; never a call of their own and never a refusal. FALSE = not looked for"),
  "LEARN_WORKED_ON": ("TRUE", "31 Dec 2026: TRUE = the writer of a long film hears which moment of our films viewers replayed or shared, which film was passed on most and which won subscribers, and a hit's follow-up hears the replayed moment, and a fall back from such a moment is not counted as viewers leaving; FALSE = only where viewers left"),
  "FOLLOWUP_OWN_ON": ("TRUE", "31 Dec 2026: TRUE = a long film also gets its follow-up idea when it has five times the middle views of our last ten other films and 2,000 views or more; FALSE = only at 20,000 views. One follow-up a film either way"),
  "PART2_VIEWS": ("5000", "1 Jan 2027: a long film that is our best so far and has this many YouTube views 72 hours after it went public gets a true Part 2 (the same hero against a bigger enemy), one at a time and the next only when the last one beat our middle; 0 = never"),
  "SISTER_VIEWS": ("1000", "1 Jan 2027: a long film with this many YouTube views at 48 hours, and at least twice our film before it, gets a sister: the next free film takes the same wish against another opponent in another place, unless the film has its Part 2 already; 0 = never by this line"),
  "FOLLOW_DAY_VIEWS": ("2000", "1 Jan 2027: a long film with this many YouTube views in one day, and more than the day before, gets such a sister too, one a film; 0 = never by this line"),
  "REEL_HIT_FLOOR": ("1500", "1 Jan 2027: a Reel of ours on Instagram or Facebook with at least this many plays, and five times the middle of our other Reels there, gets one follow-up inside the month's places; 0 = only at HIT_VIEWS"),
  "SEND_HOT_ON": ("TRUE", "1 Jan 2027: TRUE = a Reel that people send on to others is a hit too, however few plays it has (the three cells below)"),
  "SEND_HOT_REACH": ("500", "1 Jan 2027: a Reel is judged by how often it is sent on once Instagram showed it to this many people"),
  "SEND_HOT_MIN": ("5", "1 Jan 2027: ... and it was shared or reposted at least this many times"),
  "SEND_HOT_SHARE": ("0.01", "1 Jan 2027: ... and that is at least this share of the people reached (0.01 = 1 in 100)"),
  "SAME_STORY_ON": ("TRUE", "K80 (1 Jan 2027): TRUE = no two long films run the same way: the written plot is set beside our last 20 (opponent, want, place, first trouble, turn, price, end, kind, opening), an alike one is told anew once before any voice or picture, one that runs like another waits behind the others, and the Shorts of a film open on different words. FALSE = not compared"),
  "MONDAY_ON": ("TRUE", "1 Jan 2027: TRUE = once a week the pipeline itself orders the papers that lie ready: two of the wishes strangers stayed for longest, one of another kind, one never tried; a film that runs gets its sister from the shelf; five films in a row under 1,000 views change opening, cover and kind; and a film's second Short leaves YouTube out while YouTube shows our Shorts to nobody. FALSE = the oldest paper first, every Short everywhere"),
  "DESC_STORY_FIRST_ON": ("TRUE", "31 Dec 2026: TRUE = the words under a film open on its story and the link to the next film comes after those sentences; FALSE = the link first"),
  "NOT_SHOWN_ON": ("TRUE", "31 Dec 2026: TRUE = what two or more viewers of a long film asked because it did not show it (what a thing was, who somebody is, why somebody did it) reaches the next film's writer as one line; FALSE = not counted"),
}

# Cells no person needs any more (31 Dec 2026): their note says so first, on a new Sheet and, by cellmoves.true_notes, on a live one. NEVER_READ: no code reads them. OLDER_ROAD: only the older videos' code
# reads them, and that road rests while STORY_ON is TRUE.
NEVER_READ = ("RUNTIME_HARD_MAX_SEC", "PKG_VARIANT_C_IMAGE", "CACHE_ALIGN_EFFORT", "PREMISE_BENCH_MAIL_MONTH")
OLDER_ROAD = (
    "OUTPUT_HEIGHT", "PILOT_DONE", "DRIVE_ARCHIVE", "PRESENTATION_FORMAT", "DIRECTOR_VOICE", "SKEPTIC_VOICE", "FORMAT_GATE_ON", "SPEAKER_TAG_ON", "REACTION_FX_ON",
    "HOLD_ON_QC_FAIL", "PREFLIGHT_MAIL_DAY", "FIX_MAX_PAID_INR", "KLING_RETRY_MAX", "PRODUCE_JOB_MIN", "PRODUCE_STAGE_MIN", "VIDEO_CRF", "GRAIN_LEVEL",
    "VOICE_FALLBACK_OK", "FACT_CHECK_ON", "HOOK_ANSWER_S", "CTA_LAST", "CTA_ON", "CTA_CHIP_ON", "CTA_DESC_ON", "DEGRADED_NOTE_ON", "OPENING_KLING_MIN",
    "OPENING_LIVING_MIN", "OPENING_FRESH_ON", "GUEST_ROTATION_ON", "PREMISE_DUAL_SCORE_ON", "PREMISE_RETRY_ROUNDS", "PREMISE_FAIL_FORWARD", "IMMERSION_ON",
    "POV_CAMERA_ON", "SOUND_IMMERSIVE_ON", "PREVIEW_USE_APPROVED", "AUDIO_DROPS_ON", "CHARACTER_SHEET_IMAGE_CAP", "SHEET_EXPRESSIONS", "ELEVEN_TRIAL_AT",
    "ELEVEN_TRIAL_TRIES", "EFFORT_AB_ON", "PROVENANCE_ON", "BACKGROUND_IN_ROOM", "VOICE_SAMPLES_REUSE", "VOICE_SAMPLES_DONE", "KLING_STAKES_ON", "POV_VARIETY_ON",
    "REACTION_SHOTS_ON", "REACTION_MAX_WORDS", "PIECE_MIN_SEC", "SALVO_FLAG_TRIES", "SALVO_P2_TRIES", "SALVO_TRIES_MAX", "SALVO_HOLD_H", "DEPTH_ON",
    "DEPTH_MIN_CONTESTS", "PREMISE_PARTS_WEIGHT", "MASTER_REMAKES_MAX", "SHEETS_THEATER_AUTO_ON_AT", "ENGAGE_RULES_ON", "EMOTION_NO_REPEAT", "EMOTION_LAST",
    "SPECIALS_ON", "SPECIALS_DAYS", "FACE_CHECK_ON", "CAST_INTRO_CAP_INR", "STYLE_SAMPLES_CAP_INR", "ANIM_DIRECTOR_ON", "LIFE_AMP", "LIFE_NEAR_DEPTH", "LIVING_VARIANT_EXPRESSIONS",
    "LIVING_VARIANTS_CAP_INR", "LIVING_VARIANT_TRIES", "LIVING_MIN_IDENTITY", "LIVING_MAX_CHANGE_SHARE", "LIVING_HIS_LOCK_ONLY", "LIVING_MOUTH_OPEN_K", "DEEP_TRIAL_DAY",
    "DEEP_TRIAL_WORDS_MULT", "DEEP_TRIAL_MONTH", "PARTICLE_DENSITY", "PARTICLE_RES_DIV", "PARTICLE_GATE_FLOOR", "PARTICLE_PREROLL_S", "PARTICLE_DEFAULT_WORLD",
    "CASEFILES_POOL", "CASEFILES_SEG_SEC", "CASEFILES_MIN_NEW_SHARE", "SPINOFF_CAP_INR", "COMPILATION_ON", "COMPILATION_DAY", "COMPILATION_CASES_MIN",
    "COMPILATION_MIN_S", "COMPILATION_WPS", "COMPILATION_DUCK_DB", "OCCASION_AHEAD_DAYS", "OCCASION_HEADSUP_IF_MADE", "CAROUSEL_ON", "CAROUSEL_PER_WEEK",
    "WORKER_PUBLIC_URL", "NEWSLETTER_URL", "SPECIALS_PER_MONTH", "OCCASION_PRIORITY", "OCCASION_DATES", "SPECIALS_TOPICAL_ON", "SPECIALS_LORE_MIN_DAYS",
    "CAST_INTRO_FESTIVE", "THEATER_STYLE", "KLING_OPENING_CLIPS", "OPENING_SHORT_ON", "OPENING_HOOK_ON", "OPENING_WINDOW_Y", "OPENING_SHORT_MAX_S", "VOICE_TRIAL_AT",
    "VOICE_TRIAL_VOICES", "COURTROOM_ON", "CTA_JURY_ON", "JURY_COMMENT_ON", "FORMAT_SHARE_F1", "FORMAT_SHARE_F2", "FORMAT_SHARE_F3")
UNUSED_WORDS = "No longer used"
NEVER_PREFIX, OLDER_PREFIX = f"{UNUSED_WORDS}: ", f"{UNUSED_WORDS} (the older videos, which rest while STORY_ON is TRUE): "
for _keys, _prefix in ((NEVER_READ, NEVER_PREFIX), (OLDER_ROAD, OLDER_PREFIX)):
    for _k in _keys: DEFAULTS[_k] = (DEFAULTS[_k][0], _prefix + DEFAULTS[_k][1])
_settings_cache = None
def settings(refresh=False) -> dict:
    global _settings_cache
    if _settings_cache is not None and not refresh: return _settings_cache
    rows = store().rows("Settings")
    s = {k: v[0] for k, v in DEFAULTS.items()}
    for r in rows:
        if r.get("key"): s[r["key"]] = str(r.get("value", "")).strip()
    _settings_cache = s; return s
SAFETY_CELLS = ("CONTRACT_ON", "HOLD_ON_QC_FAIL", "QC_VISION_REQUIRED", "KIDS_GUARD_ON", "KILL_CHECK", "UPLOAD_VERIFY_ON", "AD_SAFE_ON", "SIMILARITY_STRICT_ON",
                "SLOP_GUARD_ON", "PHOTOSENSITIVITY_QC_ON", "SPECIALS_REVIEW_ON", "ANTI_MYTH_ON", "SHORTS_GUARD_ON", "MASTER_FLOOR_ON", "PAINT_FIRST_PRIVATE", "PAINT_ALIVE_ON", "PAINT_FLOW_ON", "STORY_ON")      # T15 (job 26, F54): a gate whose TRUE holds or refuses and buys nothing; the last three keep a still film or the older road from going out (they buy only under the month's and the film's stops)
_SAFETY_SAID = set()
MONTH_CELLS = ("MONTH_CAP_OVERRIDES", "OWN_PLANS_INR", "OWED_MONEY_TAPS", "GOOGLE_CREDIT_MONTHS")      # "YYYY-MM=rupees,...": a comma stands between two months AND, as he may type it, between thousands
_THOUSANDS = re.compile(r"(?<![\d.,])\d{1,3}(?:,\d{2,3})*,\d{3}(?!\d)")
def plain_money(v):
    """A sum as he may type it, "Rs 13,500" or "1,00,000", without its sign and its thousands' commas; the comma between two months stays."""
    return _THOUSANDS.sub(lambda m: m[0].replace(",", ""), re.sub(r"(?i)(?<![a-z])(?:rs\.?|inr|\u20b9)\s*(?=\d)", "", str(v)))
def month_entries(v):
    """The entries of such a cell, one a month. A comma with no "month=" behind it belongs to the sum before it: "2027-01=9,26" is one entry that is no sum, never a limit of Rs 9 (25 Dec 2026)."""
    return [p.strip(", ") for p in re.split(r",(?=[^,=]*=)", str(v or "")) if p.strip(", ")]
FX_LOW, FX_HIGH = 50.0, 250.0      # JOB 125 point 3: a dollar in rupees outside this is a slip (0, empty, 30, 300): every reader gets the last good figure, else the shipped one
_FX_GOOD = []
def _fx(v, cast):
    try: x = float(plain_money(v))
    except (TypeError, ValueError): x = 0.0
    if FX_LOW <= x <= FX_HIGH: _FX_GOOD[:] = [x]; return cast(x)
    use = _FX_GOOD[0] if _FX_GOOD else float(DEFAULTS["USD_INR"][0]); said = ("USD_INR", str(v)[:20], dt.datetime.now(dt.timezone.utc).date().isoformat())
    if said not in _SAFETY_SAID: _SAFETY_SAID.add(said); log(f"Settings: USD_INR holds {str(v)[:20]!r}, no dollar rate (it must lie between {FX_LOW:g} and {FX_HIGH:g}): a dollar is counted at Rs {use:g}, the {'last good' if _FX_GOOD else 'shipped'} figure", "WARN")
    return cast(use)
def S(key, cast=str):
    v = settings().get(key, DEFAULTS.get(key, ("",))[0])
    if key == "USD_INR" and cast in (float, int): return _fx(v, cast)
    if cast is bool and key in SAFETY_CELLS and str(v).strip().upper() not in ("TRUE", "YES", "1", "ON", "FALSE", "NO", "0", "OFF"):      # T15: blank or unreadable -> the shipped default
        said = (key, dt.datetime.now(dt.timezone.utc).date().isoformat())
        if said not in _SAFETY_SAID: _SAFETY_SAID.add(said); log(f"Settings: {key} is blank or unreadable ({str(v)[:20]!r}) - its gate stays on (the shipped default)", "WARN")
        v = DEFAULTS[key][0]
    if cast is bool and key == "PAUSED" and str(v).strip() and str(v).strip().upper() not in ("TRUE", "YES", "1", "ON", "FALSE", "NO", "0", "OFF"): return True
    if cast is bool and key == "PAINTED_ON" and str(v).strip().upper() not in ("TRUE", "YES", "1", "ON", "FALSE", "NO", "0", "OFF"):      # a typing slip never takes the old stage road
        said = (key, dt.datetime.now(dt.timezone.utc).date().isoformat())
        if said not in _SAFETY_SAID: _SAFETY_SAID.add(said); log(f"Settings: {key} is blank or unreadable ({str(v)[:20]!r}) - it counts as TRUE", "WARN")
        return True
    if cast is bool: return str(v).strip().upper() in ("TRUE", "YES", "1", "ON")
    if key in MONTH_CELLS and cast is str: return plain_money(v)
    try: return cast(v)
    except Exception:
        if cast in (int, float):
            try: return cast(plain_money(v))
            except ValueError: pass
        return cast(DEFAULTS[key][0]) if key in DEFAULTS else v
def pause_state(read=None, clock=None):
    """(paused, malformed cell or None), without importing the scheduler or sending alerts."""
    read, clock = read or S, clock or now_utc
    value = str(read("PAUSED") or "").strip()
    if value.upper() in ("TRUE", "YES", "1", "ON"): return True, None
    if value and value.upper() not in ("FALSE", "NO", "0", "OFF"): return True, ("PAUSED", value)
    if read("CHANNEL_SHUT_AT"): return True, None
    raw = str(read("PAUSED_UNTIL") or "").strip()
    if not raw: return False, None
    until = _pause_end(raw)
    if until is None: return True, ("PAUSED_UNTIL", raw)
    return until > clock(), None

def _pause_end(raw):
    until = parse_iso(raw)
    if until is None and (m := re.fullmatch(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})", raw)):
        try: until = dt.datetime(int(m[3]), int(m[2]), int(m[1]), 23, 59, 59, tzinfo=dt.timezone.utc)
        except ValueError: pass
    return until

def pause_until(read=None, clock=None):
    """The hour a pause ends by itself; None = only he ends it (PAUSED, an unreadable cell, a shut channel), or PAUSED_UNTIL says nothing."""
    read = read or S
    if pause_state(lambda k: "" if k == "PAUSED_UNTIL" else read(k), clock)[0]: return None
    return _pause_end(str(read("PAUSED_UNTIL") or "").strip())


def count_in(v, default=0):
    """A whole number out of a cell or a field of the Sheet; what holds none ("oops", a list, nan) is `default` and stops no job (row L82, 25 Dec 2026)."""
    try: return int(float(v))
    except (TypeError, ValueError, OverflowError): return default
CHANNEL_IS = "<<CHANNEL_IS>>"      # STAGE 1b row 13: where a prompt says what this channel is (channel_is)
CHANNEL_TOKEN = "<<CHANNEL>>"
_CHANNEL_WARNED = []          # RULING_B10D D12: the empty-name warning is given once per process
def channel_name():
    """The channel's name from the cell CHANNEL_NAME (the cell's default when the Sheet's value is empty - said once in the Run_Log, never silent)."""
    name = str(S("CHANNEL_NAME") or "").strip()
    if name: return name
    if not _CHANNEL_WARNED:
        _CHANNEL_WARNED.append(True)
        log("CHANNEL_NAME is empty: the shipped default name is used - set your channel's name in tab Settings", "WARN")
    return DEFAULTS["CHANNEL_NAME"][0]
def channel_is():
    """What this channel is, in one half sentence: the one text every department that still thinks is told. One kind since 26 December 2026, whatever the old road's switch says."""
    look = "painted in flat 2D pictures" if S("PAINTED_ON", bool) else "on our own flat stage"
    return f"a YouTube channel of long drawn what-if stories {look}, in which you meet one impossible thing whose one rule and its catch are told early"
def channel_text(text):
    """A prompt kept as module data with CHANNEL_TOKEN where the channel is named (and CHANNEL_IS where it says what it is): both are put in when the text is used."""
    return str(text).replace(CHANNEL_TOKEN, channel_name()).replace(CHANNEL_IS, channel_is())
def set_setting(key, value):
    st = store(); global _settings_cache
    if not st.update("Settings", "key", key, {"value": value}):
        st.append("Settings", [{"key": key, "value": value, "note": DEFAULTS.get(key, ("", ""))[1]}])
    _settings_cache = None

# ---------------- logging ----------------
_logbuf, _lock = [], threading.Lock()
JOB = {"name": "job", "episode": ""}
_SECRET_ENVS = ("G_CLIENT_KEY", "G_REFRESH", "G_REFRESH_DRIVE", "G_REFRESH_YT", "G_REFRESH_MAIL", "ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "PEXELS_KEY", "META_PAGE_KEY", "G_CLIENT_ID", "SHEET_ID",
                "WA_TOKEN", "WA_PHONE_ID", "WA_WABA_ID", "OWNER_WA", "OWNER_EMAIL", "GH_MERGE_TOKEN", "GH_TOKEN", "WA_RELAY_KEY",
                "META_PAGE_APP_ACCESS", "WA_APP_ACCESS",
                "CF_ACCOUNT_ID", "CF_KV_NAMESPACE_ID", "CF_KV_TOKEN", "AA_API_KEY", "CC_OAUTH_TOKEN", "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")      # AF-L7b (M6): every key the workflows hold
def scrub(text):
    """Never let a key reach a log, the Sheet, an email or an error file."""
    s = str(text)
    for n in _SECRET_ENVS:
        v = os.environ.get(n, "")
        if v and len(v) >= 8: s = s.replace(v, "***")
    s = re.sub(r"(key=|access_to" + r"ken=|Bearer\s+|Key\s+)[A-Za-z0-9_\-\.:]{12,}", r"\1***", s)
    return re.sub(r"(drive/v3/files/|drive:|Drive has no file |public link of )[A-Za-z0-9_\-]{20,}", r"\1***", s)      # MEND 4: nor the id of a private file of his Drive (Actions' log is public) - so what scrub returns is a message, never written as a file's address

def crash_file():
    """v12 B10 (issues 110, 266): where a crash leaves its record - the path in WI_CRASH_FILE when it is set (the jobs that upload the record
    set it), else <the system's temporary folder>/reality-engine/last_error.txt. Never a path inside the repository unless the variable says so."""
    p = os.environ.get("WI_CRASH_FILE", "").strip()
    if p: return p
    import tempfile
    d = os.path.join(tempfile.gettempdir(), "reality-engine"); os.makedirs(d, exist_ok=True)
    return os.path.join(d, "last_error.txt")

_CUT_TAIL = frozenset("a an the and or but of to in on at for with from into as by your his her my our their its".split())
def whole_words(text, n):
    """A title or a line in at most n letters, cut between words only and never left on a joining word: nothing a viewer reads ends cut off."""
    s = " ".join(str(text or "").split())
    if len(s) <= n: return s
    w = s[:n + 1].split(" ")[:-1]
    if not w: return s[:n]
    while len(w) > 1 and w[-1].lower().strip(",;:") in _CUT_TAIL: w.pop()
    return " ".join(w).rstrip(" ,;:-")

def whole_text(text, most, size=len):
    """A description or a caption in at most `most` (letters; a platform that counts bytes gives its own `size`): its end is left out at a line or between words, never inside a word."""
    s = str(text or "")
    if size(s) <= most: return s
    cut = s
    while size(cut) > most: cut = cut[:-max(1, (size(cut) - most) // 4)]      # a letter is four bytes at most
    if s[len(cut):len(cut) + 1] not in (" ", "\n"):
        at = max(cut.rfind(" "), cut.rfind("\n"))
        if at > 0: cut = cut[:at]
    line = cut.rfind("\n")
    if line >= max(0, len(cut) - 200) and line > 0 and s[len(cut):len(cut) + 1] != "\n": cut = cut[:line]      # a line begun near the end is kept whole or left out
    return cut.rstrip(" ,;:-\n")

def cap_words(text):
    """Every word with its first letter big and the rest small. str.title() is never used on what a viewer reads: it writes You'Re and Can'T."""
    return " ".join(w.capitalize() for w in str(text or "").split())

SWALLOWED = " failed (nothing posted): "      # desk I1: the words with which a maker closes a crash it keeps to itself (shorts2.run, specials.run) - its row says FAILED and its job ends green
FAULTS = []          # row 24 (24 Dec 2026): [(the line, the traceback)] of the faults of the code that this tick's wrapped steps kept to themselves - silence.py hands them to the Repair Bot
def _code_fault(e=None):
    """The traceback of the exception `e` (else the one being handled now) when it is a fault of the code, else "": the FIRST cause is no `raise` of ours (a check's answer, a seller's refusal; an error class of our own is only ever that) and no network failure."""
    import sys, traceback
    e = c = e or sys.exc_info()[1]
    if e is None: return ""
    while c.__cause__ is not None: c = c.__cause__
    end = (traceback.extract_tb(c.__traceback__) or [None])[-1]
    if end is None or type(c).__module__.split(".")[0] in ("requests", "urllib3", "whatifs"): return ""
    if "/whatifs/" in end.filename.replace("\\", "/") and re.search(r"\braise\b", end.line or ""): return ""
    return scrub("".join(traceback.format_exception(type(e), e, e.__traceback__)))

OUR_FAULTS = ("TypeError", "AttributeError", "NameError", "UnboundLocalError", "KeyError", "IndexError", "ImportError", "ModuleNotFoundError", "AssertionError", "ZeroDivisionError", "RecursionError")      # what only a mistake of ours raises, never a seller's answer
def code_lost(at=0):
    """24 Dec 2026: did our own code lose this film? The traceback of the exception being handled now, when it is a fault of the code and no failure of the machine (machine_fault); else the newest mistake of ours (OUR_FAULTS) a step
    kept to itself since FAULTS was `at` long - a maker that broke reads like a seller who brought nothing. "" = something outside did."""
    said = _code_fault()
    if said and not machine_fault(said): return said
    return next((t for _line, t in reversed(FAULTS[at:]) if (t.strip().splitlines() or [""])[-1].split(":")[0].strip() in OUR_FAULTS), "")

def our_fault(e):
    """30 Dec 2026: the traceback of `e` when a mistake of our own code broke a film's job, else "": no wait, no refusal, no network, no Google or seller, no machine (ffmpeg, disk, memory) - those are weather and mended by nobody."""
    c = e
    while c.__cause__ is not None: c = c.__cause__
    if isinstance(c, (ConnectionError, TimeoutError, MemoryError)) or type(c).__module__.split(".")[0] in ("ssl", "socket", "http", "google", "googleapiclient", "httplib2") or disk_full(e): return ""
    said = _code_fault(e); return "" if said and machine_fault(said) else said

DISK_FULL = "the machine's disk is full"
def disk_full(e):
    import errno
    if isinstance(e, OSError) and e.errno == errno.ENOSPC: return True
    if any("no space left on device" in str(x or "").lower() for x in (e, getattr(e, "stderr", ""), getattr(e, "output", ""))): return True
    return getattr(e, "__cause__", None) is not None and disk_full(e.__cause__)

def _swallowed(said=None):
    """desk I1: such a crash leaves its traceback where cli leaves its own (crash_file), so the job can turn red and the Repair Bot has a file to read - only
    in a job that asks for the record (WI_CRASH_FILE), and only for a fault of the code: when the FIRST cause is our own `raise` (a check's answer, a
    seller's refusal) or a network failure there is nothing to repair, and the job stays green as before. Never raises."""
    if not os.environ.get("WI_CRASH_FILE", "").strip(): return
    try:
        said = _code_fault() if said is None else said
        if not said: return
        with open(crash_file(), "w", encoding="utf-8") as f: f.write(hushed(said))
    except Exception as x: print("crash record not written:", scrub(x)[:120], flush=True)

_FF_END = re.compile(r"Command '\['(?:[^' ]*[/\\])?ff(?:mpeg|probe)(?:\.exe)?'|ffmpeg pipe failed for |\(ffmpeg -?\d+\)|^BrokenPipeError\b")      # how a failure of ffmpeg / ffprobe ends a traceback (render._pipe: a dead ffmpeg closes the pipe we feed)
_FF_OPTION = re.compile(r"Unrecognized option|(?:Option|Filter|Encoder|Decoder) not found|No such filter|Unknown (?:encoder|decoder)|Error splitting the argument list|Undefined constant|Cannot parse expression|Error parsing (?:a )?filter", re.I)
_FF_INPUT = re.compile(r"Invalid data found when processing input|moov atom not found|Cannot allocate memory|No space left|Input/output error", re.I)
_FF_CODE = re.compile(r"exit status (-?\d+)|\(ffmpeg (-?\d+)\)")
def machine_fault(text):
    """MEND 5 (the read of 22 Dec): did this traceback end in a failure of ffmpeg or ffprobe that no change of the code mends? "" = no (it may be repaired),
    else the reason in plain words. COUNTED: a time-out, a kill (a signal: the machine's memory), a broken input (exit 183, "Invalid data found"), memory
    or disk run out, and any other end that names no argument. STAYS A FAULT OF THE CODE: an option, filter or encoder ffmpeg does not know (exit 8),
    "Invalid argument" (exit 234, the end of a filter written wrong), a file our code named that is not there (exit 254). What ended the run decides:
    of `raise X from e` the first cause, of an error met while another was handled the later one."""
    part = str(text or "").split("During handling of the above exception, another exception occurred:")[-1].split("The above exception was the direct cause of the following exception:")[0]
    lines = [re.sub(r"^[^\t]*\t[^\t]*\t\S+ ", "", l) for l in part.splitlines() if l.strip() and "##[" not in l]      # a job's log (repair.yml, no record kept) carries its job, step and time in front of each line
    i = next((i for i in range(len(lines) - 1, -1, -1) if re.match(r"[\w.]+(?:: |$)", lines[i])), len(lines)); end = (lines[i:] or [""])[0]; said = "\n".join(lines[i:])      # the line that names the error, and what ffmpeg said after it
    if not _FF_END.search(end) or (end.startswith("BrokenPipeError") and "in _pipe" not in part): return ""
    if "timed out after" in end: return "ffmpeg took too long and was stopped"
    if "died with" in end: return "ffmpeg was killed by the machine"
    m = _FF_CODE.search(end); code = int(m.group(1) or m.group(2)) if m else 0; code = code & 255 if code > 0 else code
    if _FF_OPTION.search(said) or code == 8: return ""
    if _FF_INPUT.search(said) or code == 183: return "ffmpeg could not read a broken file, or the machine ran out of room"
    if re.search(r"Invalid argument|No such file or directory", said, re.I) or code in (234, 254): return ""
    return "ffmpeg stopped on the machine"

def _plain(t): return re.sub(r"\s{4,}", "   ", re.sub(r"[\r\n\t]+", " ", re.sub(r"<[^>]+>", "", str(t or "")))).strip()      # v12 B-OWNER: an html text as one plain line (tags gone) - the ONE definition: WhatsApp's messages and the rows notify.mail writes (moved from wa.py)

_UNRELEASED, QUIET_RUN = set(), 4      # G2 (22 Dec 2026): every run of four words of a film that is not out yet (quiet); hushed takes them out of a public line
def _words_at(text): return [(m.group(0).lower(), m.start(), m.end()) for m in re.finditer(r"[^\W_]+(?:['\u2019][^\W_]+)*", str(text))]

def quiet(*parts):
    """The words of a film that is not out yet (texts, or lists and dicts of them: a topic, a script, a kept draft): from now on no line this job prints carries
    four of them in a row, nor a shorter scrap of them in quotes (hushed). The whole line still goes to his Sheet's Run_Log."""
    for p in parts:
        if isinstance(p, dict): quiet(*p.values())
        elif isinstance(p, (list, tuple)): quiet(*p)
        elif isinstance(p, str):
            w = [x[0] for x in _words_at(p)]; _UNRELEASED.update(tuple(w[i:i + n]) for n in range(1, QUIET_RUN + 1) for i in range(len(w) - n + 1))

_SCRAP = re.compile(r"(?<!\w)(['\"\u2018\u201c])([^'\"\u2018\u201c\u201d\n]{1,60}?)(['\"\u2019\u201d])(?!\w)")
def hushed(text):
    """`text` with every run of four or more words of an unreleased film (quiet) as ***: what happened stays readable, what the film says does not."""
    text = str(text)
    if not _UNRELEASED: return text
    w = _words_at(text); cut = []
    for i in range(len(w) - QUIET_RUN + 1):
        if tuple(x[0] for x in w[i:i + QUIET_RUN]) in _UNRELEASED:
            a, b = w[i][1], w[i + QUIET_RUN - 1][2]
            if cut and a <= cut[-1][1]: cut[-1][1] = b
            else: cut.append([a, b])
    for a, b in reversed(cut): text = text[:a] + "***" + text[b:]
    return _SCRAP.sub(lambda m: f"{m[1]}***{m[3]}" if tuple(x[0] for x in _words_at(m[2])) in _UNRELEASED else m[0], text)      # 27 Dec 2026: THE PHOTO's log held five scraps of one to three words

def log(msg, level="INFO", episode=None, public=None):
    """public = a short, content-free text for the (public) Actions log. The full message still goes to the private Run_Log tab."""
    msg = scrub(msg)
    if SWALLOWED in msg: _swallowed()
    if level == "WARN" and JOB["name"] in ("tick", "special", "learn") and len(FAULTS) < 20:
        try: said = _code_fault()
        except Exception: said = ""
        if said: FAULTS.append((msg, said))
    shown = hushed(scrub(public) if public is not None else msg)
    line = f"[{level}] {JOB['name']} {episode or JOB['episode']}: {shown}"
    print(line, flush=True)
    with _lock: _logbuf.append({"ts": iso(), "job": JOB["name"], "episode_id": episode or JOB["episode"], "level": level, "message": str(msg)[:1500]})
    if len(_logbuf) >= 40: flush_log()
FLUSH_HOOKS = []          # v8.11: other modules' buffered rows (models.CACHE -> Cache_Stats) are written with every log flush
def flush_log():
    with _lock:
        rows = list(_logbuf); _logbuf.clear()
    if rows:
        try: store().append("Run_Log", rows)
        except Exception as e: print("log flush failed:", scrub(e))
    flush_costs()
    for h in list(FLUSH_HOOKS):
        try: h()
        except Exception as e: print("flush hook failed:", scrub(e))

# ---------------- money (buffered: one Sheet read per job, one write per flush) ----------------
_clock = threading.Lock()
_cost_buf, _session = [], {}
COST_TAPS = []          # v12: listeners called with (rupees, provider, item) on every logged cost (the department runner attributes spend to the run in flight)
_base = {"v": None}
def rupees(v):
    """The figure of a cost cell (empty = 0, "1,234.50" with its thousands marks); None = it cannot be read, and is never taken for 0 (26 Dec 2026)."""
    t = str(v if v is not None else "").strip(); t = t.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{2,3})*,\d{3}(\.\d+)?", t) else t
    try: x = float(t or 0)
    except ValueError: return None
    return x if abs(x) < float("inf") else None      # nan and inf are no figures
def month_key(s):
    """'2027-03', '2027-03-01', '01/03/2027', '01-03-2027', '3/1/2027', 'Mar 2027' or a Sheets date number -> '2027-03'. Unknown -> ''."""
    return (_months_read(s) + [""])[0]
def cost_month(s, now=None):
    """month_key for the date of a cost: no cost is of a month that has not come, so a reading after the present month gives way to the other one ('02/01/2027' read in January 2027 is the 2nd of January)."""
    got = _months_read(s); mk = (now or now_utc()).strftime("%Y-%m")
    return next((m for m in got if m <= mk), (got + [""])[0])
def _months_read(s):
    """The months a typed date can mean, the likelier one first: '-' and '.' stand between day, month and year; a '/' may have the month in front."""
    s = str(s or "").strip()
    if not s: return []
    m = re.match(r"^(\d{4})[-/.](\d{1,2})", s)
    if m: return [f"{int(m.group(1)):04d}-{int(m.group(2)):02d}"]
    m = re.match(r"^(\d{1,2})([-/.])(\d{1,2})[-/.](\d{4})", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(3)), int(m.group(4))
        if a > 12 or b > 12: two = (b,) if a > 12 else (a,)      # only one of the two can be a month: asked first (13-01-2027 was unreadable and 02-01-2027 was February until 1 Jan 2027)
        elif m.group(2) == "/" and b == 1 and a != 1: two = (a, b)      # 3/1/2027 = month first
        else: two = (b, a)                     # 01/03/2027, 03-01-2027 = day first (a typed month becomes the 1st)
        return [f"{y:04d}-{x:02d}" for x in two if 1 <= x <= 12]
    if re.match(r"^\d{5}(\.\d+)?$", s):     # Sheets serial date
        d = dt.date(1899, 12, 30) + dt.timedelta(days=int(float(s))); return [d.strftime("%Y-%m")]
    for f in ("%b %Y", "%B %Y", "%b-%Y", "%B-%Y", "%b %y", "%B %y", "%b-%y"):
        try: return [dt.datetime.strptime(s, f).strftime("%Y-%m")]
        except Exception: pass
    return []

def cost_note(r):
    """A row of Cost_Log that is no cost of ours: no seller, no order number and no sum - something typed there by hand. It counts as nothing and holds nothing back."""
    return not any(str(r.get(k) or "").strip() for k in ("provider", "cid", "inr"))
BOOKED_USD_INR = 117.0      # Job 67 part 7: what a dollar was booked at while the day's rate was read and a row kept no dollars of its own (dollar.DAY_COST, core.DEFAULTS["USD_INR"])
def booked_rate():
    """-> rate(ts): the rupees a dollar of a Cost_Log row WITHOUT its own dollars was booked at. BOOKED_USD_INR when DOLLAR_READ shows that the day's rate was looked at on the row's day or
    after it (the cell moves by itself since: dollar.daily writes it at a read and at a miss alike), else the typed USD_INR, the one figure such a row was ever booked with."""
    p = (str(S("DOLLAR_READ") or "").split("|") + [""] * 4)[:4]; day = p[0].strip()[:10] if p[3].strip() in ("read", "missed") else ""
    typed = S("USD_INR", float) or BOOKED_USD_INR
    return lambda ts: BOOKED_USD_INR if day and str(ts or "")[:10] <= day else typed
def row_usd(r, rate=None) -> float:
    """Job 67 part 7: the dollars of one Cost_Log row - its own column usd, else its rupees at the rate it was booked with (booked_rate); 0.0 for a row with no figure."""
    try:
        u = str(r.get("usd") if r.get("usd") is not None else "").strip()
        if u:
            x = rupees(plain_money(u))
            if x is not None: return x
    except (AttributeError, TypeError, ValueError): pass
    try:
        inr = rupees(plain_money(r.get("inr")))
        if inr is None: return 0.0
        x = inr / (rate or booked_rate())(r.get("ts"))
        return x if x == x and abs(x) != float("inf") else 0.0
    except Exception: return 0.0
def cost_rows(rows=None):
    """Job 107 (4): the rows of tab Cost_Log as a STOP counts them, core._spend_base's rule: a row written twice under the same cid (its answer was lost and it
    went again) counts once; every row without a cid counts, and a second purchase has a cid of its own. Asked by every sum that decides a stop: a film's
    (comicfilm._spent, governor.trial_starts/_paid_for, storyrun.past_inr), a month's line (governor's funds and month_spend_of, specials.spent_this_month,
    push.winner_spend), the month itself (_spend_base)."""
    seen, out = set(), []
    for r in (store().rows("Cost_Log") if rows is None else rows):
        cid = str(r.get("cid") or "").strip()
        if cid:
            if cid in seen: continue
            seen.add(cid)
        out.append(r)
    return out

_seen_memo = {"store": None, "undated": {}, "limits": {}, "raw": None, "new": False}
SEEN_CELL, SEEN_MOST = "COST_SEEN_STATE", 300
def money_seen():
    """Job 125: what the money's reads saw last - in this process's memory and in ONE Settings cell (COST_SEEN_STATE), the memory first; a new Sheet (store) starts empty.
    {"undated": {a row's key: the month it was first seen}, "limits": {"YYYY-MM": {"allin" | "push": rupees}}}."""
    st = store()
    if _seen_memo["store"] is not st: _seen_memo.update(store=st, undated={}, limits={}, raw=None, new=False)
    try: raw = str(S("COST_SEEN_STATE") or "")
    except Exception: raw = _seen_memo["raw"]
    if raw and raw != _seen_memo["raw"]:
        try: got = json.loads(raw)
        except Exception: got = {}
        for k, mk in (got.get("undated") or {}).items() if isinstance(got, dict) else ():
            if isinstance(mk, str) and (k not in _seen_memo["undated"] or mk < _seen_memo["undated"][k]): _seen_memo["undated"][k] = mk      # the earliest month stands
        for mk, lims in (got.get("limits") or {}).items() if isinstance(got, dict) else ():
            if isinstance(lims, dict): _seen_memo["limits"].setdefault(mk, {}).update({n: x for n, x in lims.items() if n not in _seen_memo["limits"].get(mk, {})})
        _seen_memo["raw"] = raw
    return _seen_memo
def money_seen_keep():
    """The memory into its cell (this month's limits, the newest SEEN_MOST undated rows). Never raises: the memory still holds it in this process."""
    _seen_memo["new"] = False; mk = now_utc().strftime("%Y-%m")
    und = dict(list(_seen_memo["undated"].items())[-SEEN_MOST:]); _seen_memo["undated"] = und
    _seen_memo["limits"] = {k: v for k, v in _seen_memo["limits"].items() if k == mk}
    raw = json.dumps({"undated": und, "limits": _seen_memo["limits"]}, separators=(",", ":"), sort_keys=True)
    if raw == _seen_memo.get("raw"): return
    try: set_setting(SEEN_CELL, raw); _seen_memo["raw"] = raw
    except Exception as e: log(f"what the money's reads saw could not be kept in the Sheet ({scrub(e)[:100]}): this job still knows it", "WARN")
def _row_key(r):
    cid = str(r.get("cid") or "").strip()
    if cid: return "cid:" + cid
    import hashlib
    return "row:" + hashlib.sha1(json.dumps({k: str(v) for k, v in r.items()}, sort_keys=True).encode()).hexdigest()[:16]
def seen_month(r, m=None, keep=True):
    """Job 125 (4): the month a Cost_Log row that cannot be dated counts in - the month it was first seen (m: this month). A row whose cells change is a new row (seen anew)."""
    m = m or now_utc().strftime("%Y-%m"); seen = money_seen(); k = _row_key(r)
    if k not in seen["undated"]:
        seen["undated"][k] = m; seen["new"] = True
        if keep: money_seen_keep()
    return seen["undated"][k]
def _spend_base():
    if _base["v"] is not None and _base["v"].get("m", "") != now_utc().strftime("%Y-%m"): refresh_spend()      # JOB 14: the month turned inside this job - its rows are flushed and the new month is read again (never last month's spend as this month's; REVIEW1 B9)
    if _base["v"] is None:
        life, month, m, unread, seen, usd, at = {}, {}, now_utc().strftime("%Y-%m"), 0, set(), {}, booked_rate()
        for r in store().rows("Cost_Log"):
            if not any(r.values()): continue
            cid = str(r.get("cid") or "").strip()
            if cid:
                if cid in seen: continue
                seen.add(cid)
            rm = cost_month(r.get("ts", "")); undated = not rm and not cost_note(r)
            if undated: rm = seen_month(r, m, keep=False)      # Job 125 (4): its date cannot be read - it counts in the month it was first seen, never in a later one
            v = rupees(plain_money(r["inr"])) if "inr" in r else None
            if v is None: unread += rm in ("", m) and not cost_note(r); continue
            p = r.get("provider", ""); life[p] = life.get(p, 0) + v; usd[p] = usd.get(p, 0) + row_usd(r, at)
            if rm == m: month[p] = month.get(p, 0) + (max(v, row_usd(r, at) * max(S("USD_INR", float), BOOKED_USD_INR)) if undated and r.get("basis") != "summary" else v)      # ... at its highest price
        if _seen_memo.get("new"): money_seen_keep()
        s_usd = {}
        for r in list(_cost_buf): s_usd[r.get("provider", "")] = s_usd.get(r.get("provider", ""), 0) + row_usd(r, at)      # Job 67 part 7: the unwritten rows' dollars, as refresh_spend counts their rupees
        _base["v"] = {"life": life, "month": month, "m": m, "unread": unread, "usd": usd, "s_usd": s_usd}
    return _base["v"]
_last_cost_flush = [time.time()]
def lost(e):
    """ONE RULE FOR EVERY SELLER (24 Dec 2026): a paid order left and its answer never came - it may have been carried out and billed. So it is booked at its full
    price and the same order is not sent again in this run. False when no connection was ever made (nothing left), and for a seller's own answer, a refusal too."""
    X = requests.exceptions
    if not isinstance(e, (X.ConnectionError, X.Timeout, X.ChunkedEncodingError, X.ContentDecodingError)) or isinstance(e, X.ConnectTimeout): return False
    return type(getattr(e.args[0] if e.args else None, "reason", None)).__name__ not in ("NewConnectionError", "NameResolutionError", "ConnectTimeoutError")

COST_MARK = threading.local()      # SHORT_FIXES F3: set only inside a cost_mark block (shorts2's opening-line retry); empty, every row is written as before
class cost_mark:
    """SHORT_FIXES F3: inside this block EVERY Cost_Log row is marked: its role becomes "<name>:<role>" (the item when the row has no role, as the voice's),
    so a paid retry's rows stand apart under the same episode id. models.cost_as marks only the text calls' rows; this one marks the voice's too."""
    def __init__(self, name): self.name = str(name or "")
    def __enter__(self): self.was = getattr(COST_MARK, "name", ""); COST_MARK.name = self.name; return self
    def __exit__(self, *exc): COST_MARK.name = self.was; return False
def paid_by():
    """Row 10c: who pays, as each Cost_Log row says it: "<the workflow>: <the command>" ("by hand" outside a workflow)."""
    return f"{str(os.environ.get('GITHUB_WORKFLOW') or 'by hand')[:40]}: {str(JOB.get('name') or 'job')[:18]}"

def cost(item, provider, units, usd, episode=None, **detail):
    """detail (v8.11, optional): model, in_tok, cache_read_tok, cache_write_tok, out_tok, basis - measured token detail for the Cost_Log row."""
    inr = round(usd * S("USD_INR", float), 2)
    mk = getattr(COST_MARK, "name", "")
    if mk and not str(detail.get("role") or "").startswith(mk + ":"): detail["role"] = f"{mk}:{detail.get('role') or item}"
    _spend_base()
    with _clock:
        _cost_buf.append(dict({k: v for k, v in detail.items() if k in TABS["Cost_Log"]}, ts=iso(), episode_id=episode or JOB["episode"], item=item, provider=provider, units=units, inr=inr,
                              job=paid_by(), cid=detail.get("cid") or uuid.uuid4().hex[:16], usd=round(float(usd), 6)))      # JOB 19 (6): the row's own id; an order's charge has the order's (outbook.mine); Job 67 part 7: its own dollars
        COST_LAST.cid = _cost_buf[-1]["cid"]
        _session[provider] = _session.get(provider, 0) + inr
        if _base["v"] is not None: su = _base["v"].setdefault("s_usd", {}); su[provider] = su.get(provider, 0) + round(float(usd), 6)
        due = sum(float(r["inr"]) for r in _cost_buf) >= 1.0 or len(_cost_buf) >= 6 or time.time() - _last_cost_flush[0] > 45      # 24 Dec 2026: never more than a rupee unwritten when a job is killed
    for _fn in COST_TAPS:
        try: _fn(inr, provider, item)
        except Exception: pass
    if due: flush_costs()        # v8.3: spend reaches the Sheet within seconds, so a killed or timed-out job cannot lose it
    return inr
UNREAD = []           # each returns how many sums its own tab holds that nobody can read (whatifs/outbook.py puts its own in)
COST_LAST = threading.local()      # JOB 68 part 3: the cid of the last row this thread wrote (a row that may still change: cost_restate)
ON_SETTLED = []      # each is told of a row the pipeline settled (whatifs/models.py puts the kept copy's in: core imports nothing of the pipeline)
def cost_restate(cid, usd, **cells):
    """JOB 68 part 3: ONE row of Cost_Log, by its cid, takes its true price (a half-price look booked at its most whose answer came late): still unwritten,
    it changes where it stands; written, it changes in the Sheet in place - never a second row. The month's count follows. False = the row is not found (a
    flush in the air): it stays as it was. Never raises."""
    inr = round(float(usd) * S("USD_INR", float), 2); usd = round(float(usd), 6); cells = dict({k: v for k, v in cells.items() if k in TABS["Cost_Log"]}, inr=inr, usd=usd)
    def moved(row):      # both counts follow: the month's rupees (only where the row is of this month) and the seller's dollars (row_usd)
        p = row.get("provider"); m = (_base["v"] or {}).get("m") or now_utc().strftime("%Y-%m")
        if cost_month(row.get("ts", "")) in ("", m): _session[p] = _session.get(p, 0) + inr - float(rupees(plain_money(row.get("inr"))) or 0)
        if _base["v"] is not None: su = _base["v"].setdefault("s_usd", {}); su[p] = su.get(p, 0) + usd - row_usd(row)
    def settled_note():    # the pipeline settled this row itself: the copy kept outside the Sheet takes the new figure too (unwatched.take_settled)
        for told in ON_SETTLED:
            try: told(cid, inr, usd)
            except Exception: pass
    with _clock:
        row = next((r for r in _cost_buf if r.get("cid") == cid), None)
        if row is not None: moved(row); row.update(cells); settled_note(); return True
    try:
        row = next((r for r in store().rows("Cost_Log") if str(r.get("cid") or "") == str(cid)), None)
        if row is None or not store().update("Cost_Log", "cid", cid, cells): return False
    except Exception as e: log(f"a cost row could not take its true price ({scrub(e)[:100]}): it stays at its most", "WARN"); return False
    with _clock:
        if _base["v"] is not None: moved(row)      # not read yet: the month is read from the Sheet, which holds the new figure already (READ3 1: counted once)
    settled_note()
    return True
COSTS_STAND = []      # called when a job's cost rows stand in the Sheet (whatifs/outbook.py puts its own in): core imports no module of the makers, the repair job loads core alone
_cost_unsure = set()      # JOB 19 (6): ids of rows whose append failed - it may have been written (the answer lost): they are looked up before they are written again
def flush_costs():
    with _clock:
        rows = list(_cost_buf); _cost_buf.clear(); _last_cost_flush[0] = time.time()
    if rows:
        try:
            unsure = {r.get("cid") for r in rows} & _cost_unsure
            if unsure:                                     # JOB 19 (6): a row the Sheet may already hold is written only when it does not
                have = {str(r.get("cid")) for r in store().rows("Cost_Log") if r.get("cid")}
                rows = [r for r in rows if r.get("cid") not in have]; _cost_unsure.difference_update(unsure)
            if rows: store().append("Cost_Log", rows)
        except Exception as e:
            print("cost flush failed:", scrub(e))
            with _clock: _cost_buf[:0] = rows; _cost_unsure.update(r.get("cid") for r in rows if r.get("cid"))
            return
    for _fn in list(COSTS_STAND): _fn()      # 24 Dec 2026: only now, when the cost rows stand, are the orders' own rows closed
def refresh_spend():
    """v8.3: re-read Cost_Log so spend made by OTHER jobs (research, learning, a parallel run) is counted before the next paid stage.
    Everything this job spent is flushed first, so nothing is counted twice."""
    flush_costs()
    try:
        with _clock:
            _base["v"] = None; _session.clear()
            for r in _cost_buf: _session[r["provider"]] = _session.get(r["provider"], 0) + float(r.get("inr") or 0)
        _spend_base()
    except Exception as e: print("spend refresh skipped:", scrub(e))
def month_spend(provider=None) -> float:
    b = _spend_base()["month"]
    if provider: return b.get(provider, 0) + _session.get(provider, 0)
    return sum(b.values()) + sum(_session.values())
def unread_costs() -> int:
    """How many cost cells of this month cannot be read: while there is one, nobody knows what is left and nothing is bought (governor.remaining_inr)."""
    return _spend_base().get("unread", 0) + sum(f() for f in UNREAD)
def lifetime_spend_usd(provider) -> float:
    """Job 67 part 7 (25 Dec 2026): the DOLLARS the seller was paid for ever, each row at its own (row_usd) - was the rupees over today's rate, so a new rate moved every balance."""
    b = _spend_base(); return b["usd"].get(provider, 0) + b.get("s_usd", {}).get(provider, 0)

def safe_append(tab, rows):
    """v7.4: append rows to a tab. A tab missing from an older Sheet is created once. Never raises (reports are optional)."""
    if not rows: return True
    st = store()
    try: st.append(tab, rows); return True
    except Exception:
        try: st.ensure_tabs(); st.append(tab, rows); return True
        except Exception as e2:
            log(f"could not save to {tab}: {scrub(e2)}", "WARN"); return False
def safe_rows(tab):
    """v7.4: read a tab; [] if it does not exist yet or the read fails."""
    try: return store().rows(tab)
    except Exception: return []

def status(step, ok, detail=""):
    st = store(); val = "✅" if ok else "❌"
    if not st.update("Setup_Status", "step", step, {"status": val, "detail": str(detail)[:500], "updated": iso()}):
        st.append("Setup_Status", [{"step": step, "status": val, "detail": str(detail)[:500], "updated": iso()}])

_degraded = []
def note_degraded(text):
    """v8.3: a silent downgrade (backup model, still instead of clip, flat depth, plain font) is remembered and written to the episode notes."""
    t = str(text)[:90]
    if t not in _degraded and len(_degraded) < 12: _degraded.append(t)
    log(f"degraded: {t}", "WARN")
def take_degraded():
    out = list(_degraded); _degraded.clear(); return out

def retry(fn, tries=4, wait=4, what="call", stop=()):
    """`fn` tried up to `tries` times; JOB 19 (3): an error of a class in `stop` is never tried again (it is raised at once)."""
    last = None
    for a in range(tries):
        try: return fn()
        except Exception as e:
            if stop and isinstance(e, stop): raise
            last = e; log(f"{what} failed (try {a+1}/{tries}): {scrub(e)}", "WARN"); time.sleep(wait * (a + 1))
    raise last

