READ OF res219 PATCHES (pl120 = part-0, pl122 = part-1). Base 1f006da4; git apply --check of both together: clean.
No CR, no non-ASCII in added lines. No suite run on this PC.
Checked outside the code, 28 Dec: the patch's own pure parser functions run on the saved public pages (scratchpad/dl219/,
script scratchpad/tool219/parse.py); docs.x.com (media upload, create post, pricing).
File:line = the PATCHED file.

=================== A. pl120 (sellerprices + realbill): JOIN AFTER THESE MENDS ===================

A1 SURE (money, sham). The Anthropic half reads nothing on the real page.
  sellerprices.py:6 ANTHROPIC = ".../about-claude/pricing"; :14-17 returns raw r.text (real answer: HTML, 956 KB);
  :57 _HEAD = re.compile(r"^(#{1,6})\s+(.+?)\s*$"); :65 "if any(n in low for n in names)" wants a heading per model.
  Real page: one heading "Model pricing" and one table, one row a model. anthropic_page returns None for every id
  (opus 5.5/5.6, sonnet 5.5/5.6, haiku 5.5, fable 5.1/5.2), on the HTML, on its text lines and on the .md page.
  batch_discount returns None on all of them too.
  Effect: the price of before stays for ever; daily re-read; after 3 days the owner gets the "no price" card.
  The test page (test_sellerprices_29dec.py anth_page, "## Claude Opus 5.5" + its own table) is invented: sham.
  MEND: fetch ANTHROPIC + ".md" (200 text/markdown, 41 KB). Under "## Model pricing" take the header row
  "| Model | Base input tokens | 5m cache writes | 1h cache writes | Cache hits and refreshes | Output tokens |";
  the model's row = first cell equal to "claude <name>" after cutting markdown links, "(...)" and <sup> (equal, never
  "contains": "Claude Opus 5" is inside "Claude Opus 5.5"); Haiku = the first row ("up to 100,000"). Numbers by column.
  Test with those very lines copied from the page; red first.

A2 SURE (money). Voice price is counted twice.
  sellerprices.py:202-205 _take_voice writes PRICE_ELEVEN_V4_USD_1K / TURBO; eleven.py:486 multiplies that cell by
  scout.moved(mid), and scout.prices (scout.py:80-82, manage.py:590) already reads fal's list daily for the pinned
  voice under the same laws. A doubled price becomes x4 (stops films); a halved one x0.25 (a film passes its stop).
  A3 SURE (breaks what is there). googleprices.py:238 sends every "fal_low" card of "elevenlabs/" to
  sellerprices.answer, so his tap on SCOUT's card never sets models[mid]["yes"] nor d["day"]="": the yes is lost.
  Both roads also use the same dedupe_key "fal_low|<mid>|<price>".
  MEND (A2+A3): delete the voice half (sellerprices.py:11, :48-52, :121-175 voice parts, :202-205, :296-306), the
  "fal_low" test in googleprices.py:238 and sellerprices.py:212-213; instead add EL.TTS["turbo"] to scout._bought().
  SFX and music: add them to _bought() only together with "* SC.moved(...)" in eleven.py:823.

A4 SURE (money). sellerprices.py:117-128, :288-293: any "batch ... N%" phrase sets PRICE_BATCH_DISCOUNT at once, up or
  down, no two days, no card, no telling. The cell also prices Google's flex/half pictures (sellers.py:646) and every
  batch call's booked cost and "dear" bound (models.py:1341, 1404, 1514, 1591): one stray "90% off" books at 10%.
  MEND: delete :288-294, or read batch input / base input from the "### Batch processing" table and pass it through
  googleprices._weigh (fall = two days).

A5 SURE (inert). realbill.py:31-32: _step_line (costguard.py:525-528) ALWAYS sets claude True/False, so
  "if line.get("claude") is False: return {"google": 1.0}" swallows every paid step: voices, covers, hero clips.
  fal is the only meter, and its factor reaches no film or Short line. No test sets the fal factor on a plan.
  MEND: drop line 32; decide by seller: fal = voices (tts), hero/living clips; painted_sheets/skins/covers are bought
  from comicfilm.SELLER "pic_google_wide" = google (so :34 "stage == visuals -> fal" and :39 are wrong); claude True ->
  anthropic; "x_post"/unknown -> 1.0. Test: set REALBILL_FACTOR_FAL=1.4, the voices line must grow (red today).

A6 SURE (not on the live path). The factor enters only costguard.month_lines; its one caller chain is month_plan ->
  month_money_text -> tools/gen_docs.py (docs/MONTH_MONEY.md). No tick, plan, card or door reads it. Order point 2
  ("the month's plan multiplies that provider's forecast") is not done for the plan the pipeline obeys.
  MEND: multiply where the live count forecasts: governor.plan_parts (governor.py:1127) line prices by realbill.scale;
  forecast only, never a stop, a keep or long_price's cap. Test reads shorts/long count, not month_lines.
  (A factor under 1 then raises the planned count: that is the order's 0.6 floor; no stop may move.)

A7 SURE (wrong factor). realbill.py:51-62: two readings anywhere in the month count as "the month". Joined 30 Dec,
  December = 2 days of real spend against a whole month's book = factor 0.6. A recharge between readings hides spend.
  MEND: use a month only when its first reading is on day 1-2 and its last on the last day-1; else factor 1.
A8 SURE (years). realbill.py:90-92: REALBILL_METERS gains a key a day for ever; a Sheet cell holds 50,000: after about
  6 years the write fails and the job dies every tick. Also written (and fal asked) on EVERY tick.
  MEND: keep only the last 70 days; write only when the value changed; ask once a day.
A9 SURE. realbill.py:95 "if day.day != 3": paused or missed on the 3rd = the month is skipped and old factors stand.
  MEND: "day.day < 3".
A10 SURE. sellerprices.py:238 "was = tuple(st.get("now") or was_of(...))": a price typed by hand (or by drift) after
  the first reading is ignored and overwritten, a LOWER page price at once, not on two days. MEND: was = was_of(...)
  always; keep only st["base"].
A11 SUSPECTED. sellerprices.py:187 an unreadable MODEL_PRICES is replaced by one row (all other rows lost).
  MEND: if unreadable, log and write nothing.
A12 SURE (order). realbill.py:107-111 sends a card with an OK button every month for Google/Anthropic, for ever
  (order: "one line"; item 711: a card only for what needs him). MEND: log() one line, no NT.send.
A13 SURE (order). "Reuse googleprices' functions; do not copy": due/_day (sellerprices.py:28-37), answer and the read
  loop are copies. SFX and music price pages are not read though parsers for them were written (:131-137 "s"/"min" are
  dead). sellerprices.py:310 says "may make fewer films" also when prices FELL. :14-17 has no FAKE guard (offline
  rehearsal goes to the network). No walk with module reload for sellerprices.

=================== B. pl122 (xpost + names): X half THROW AWAY; names half JOIN AFTER THESE MENDS ===========
Cells ship FALSE, so joining costs nothing until switched on. Turned on today, X cannot post at all (B1-B3).

B1 SURE. xpost.py:9 upload.twitter.com/1.1/media/upload.json with command=INIT/APPEND/FINALIZE: X sunset v1.1 media
  upload on 9 Jun 2025 (devcommunity.x.com/t/241818). v2: POST api.x.com/2/media/upload/initialize (JSON),
  /2/media/upload/{id}/append, /{id}/finalize, GET /2/media/upload?command=STATUS.
B2 SURE. xpost.py:30 signs the form fields also when :47 sends multipart (APPEND): OAuth 1.0a excludes multipart body
  fields, so X answers 401. The test's "fake X server" only looks for "oauth_signature=" in the header
  (order: a server that CHECKS the signature): sham.
B3 SURE. manage.py:638-640 runs it in the tick job: ubuntu-slim, no ffmpeg, no X_ keys in pipeline.yml env. A kept bait
  clip exists only if baitclip made one; baitclip.tick returns "no ffmpeg" there (pre-existing: the live bait clip is
  never cut from the tick either - check). So xpost.py:145 downloads the whole film each tick and fails.
B4 SURE. xpost.py:147 "no bait piece" (and "not public") records nothing; :179 picks the same first film again for
  ever: every other film is blocked. MEND: count it as a try / mark it left.
B5 SURE (money). No money door: neither monthly_cap_reached nor G.extras_allowed before the post.
B6 SURE (sent twice). :151-158 tweet first, state written after: a failed Sheet write, a killed job or a timed-out
  POST posts again next tick and books nothing. MEND: write x={date,tries,sending} before upload.
B7 SURE. :118 "or any(... SHOWN.long_films(now))" bypasses publicdoor R12 (BC._public_now) for every listed film,
  non-comic ones too. MEND: return BC._public_now(row, now) only.
B8 SURE. :77-80 keeps a bare domain ("x.com/y"): a link, and X charges 0.200 instead of 0.015. Use community.LINK.
B9 SURE. core._SECRET_ENVS has none of the four X_ keys (scrub cannot hide them); add to it, tools/repair.SECRET_ENVS,
  tools/package.SECRET_NAMES. :11 X_POST_USD has no source (true: docs.x.com/x-api/getting-started/pricing).
B10 SURE. :66-74 waits 30 x 0.5 s and ignores check_after_secs: a video still processing = a failed try; 2 = left.
  Tests also mock _public_now, _ensure_clip, upload, tweet, os.path.exists: the walk is not a walk.
MEND X: out of this join: whatifs/xpost.py, manage.py:638-640, costguard.py:640-642, the X_ cells, its 3 tests.
  Order again: v2 upload, a fake server that recomputes the HMAC, clip cut by a job with ffmpeg and posted from there.

Names and wishes:
B11 SURE. names.py:105-108 the judge is never given the dare: payload is "THE ANSWERS:" alone, system says "pick the
  best answer to a film's dare". MEND: put CF.dare_of(fid) claim + ask (and title) into the payload.
B12 SURE. comicidea.py:181 round_wishes keeps ws[:3] and :601 passes hit wishes FIRST: with 3 hit titles a viewer's
  wish never reaches the writer. MEND: viewer wishes first (at most 2 of the 3), then hits.
B13 SURE. Nothing sets a comment wish state="taken" (only IDEA rows, comicfilm.py:81): after 5 wishes none is ever
  kept again, and INVITE ("the best one becomes a film", ladder.py:669) goes on promising.
  MEND: mark it taken when a round has used it. Walk: 5 kept, one round, a 6th is kept.
B14 SURE. comicidea.py:107-125 takes "what if" anywhere (order: starting with), no 4..14 word bound, cuts to 8 words
  and prefixes "to ": "what if my shadow walked away one day and never came back" -> "to my shadow walked away one
  day". MEND: match at the start, 4..14 words, keep the line as written ("what if ..."); refuse COM.LEAVE too.
B15 SURE. names.py:151 writes read_at BEFORE the judge: money door shut, API error or cut JSON = that film's name is
  lost for ever. MEND: set read_at only after a pick or a real "none"; keep the wish_day guard.
B16 SURE (order: at most 1 rupee). names.py:100-108 sends up to 100 comments x 500 characters (about Rs 3);
  judge_inr (:15-17) assumes 1,400 tokens. MEND: at most 30 candidates, 200 characters each.
B17 SURE. Two names for one film: comicfilm.short_rec (:2138-2145) bakes next_name at WRITING time, ladder.py:717
  prefers it, describe() computes the newest at upload. Also names.py:61-68 repeats one name under every later film
  until a new one comes, and ladder.py:717 shows it with the cell FALSE. MEND: do not bake in short_rec; choose once
  at upload, keep it on the film's row with "used", comment reads that; nothing when NAMES_IN_FILM_ON is FALSE.
  names.py:75-80 also writes the winner into the SOURCE film's own record: delete.
B18 SUSPECTED. Order: the first comment "asks for the next one": only the name line is put before the old dare; no
  new ask. names.py:146-149 a film with comments off is asked and warned every tick.
  INVITE still stands only under story Shorts with STORY_3D_ON, never under the live long films.
B19 SURE (order). No walk reloads a module; test_names mocks fetch_comments, long_films, extras_allowed.

Nothing private (name, channel, Sheet id) in either patch. No key is written to a cell or an error text by either.
