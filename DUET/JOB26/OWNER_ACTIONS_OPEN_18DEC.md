# Owner_Actions - open cards, read-only listing

Read Fri Dec 18 01:46 UTC 2026 (date -u, then the two range reads); 127 data rows (sheet rows 2-128); header: id, created, tier, kind, episode_id, text, buttons, default_action, expires_at, status, answered_at, answer, channel, delivered_at, dedupe_key, urgent, count, last_at, last_text

## Status counts
| status | rows |
|---|---|
| OPEN | 45 |
| DEFAULTED | 56 |
| ANSWERED | 24 |
| WITHDRAWN | 1 |
| EXPIRED | 1 |
| total | 127 |

Counts were tallied by hand from the read output, not by a script. The OPEN value was taken as the marker of a card still open.

## OPEN rows
Format: row | created | dedupe_key | kind | first 90 chars of text | expires_at (the "due" column; blank = none)

27 | 2026-12-05T05:05:15Z | drift|known|sampling|claude-sonnet-5-5 | api_drift | claude-sonnet-5-5 refused the temperature setting; the call was sent again without it. Kno | -
28 | 2026-12-05T05:05:23Z | drift|known|sampling|claude-opus-5-5 | api_drift | claude-opus-5-5 refused the temperature setting; the call was sent again without it. Known | -
55 | 2026-12-06T18:24:19Z | advice|2026-12|1 | advice | Recharge advice for the month - fal: Rs 3,382 left, runway about 205 days; anthropic: Rs 9 | 2026-12-20T18:24:19Z
56 | 2026-12-06T18:25:18Z | strategy|DEC-f2c17f64cb | strategy | Strategy decided: DOCTOR_SHARE_PCT from 100 to 50 (DOCTOR_SHARE_PCT 100 -> 50). Why: the  | -
64 | 2026-12-07T02:11:47Z | machine_time|2026-12|50 | machine_time | Machine time: 50% of this month's USD 24 used. Machine time (GitHub): USD 13.68 of 24.00  | 2026-12-21T02:11:47Z
65 | 2026-12-07T02:11:48Z | machine_time|2026-12|pace | machine_time | Machine time runs out on 9 Dec at this pace. Machine time (GitHub): USD 13.68 of 24.00 us | 2026-12-21T02:11:48Z
73 | 2026-12-07T18:31:24Z | verdict|SH202612070132 | owner_verdict | Your verdict on the new Short 'The Cave Where Your Skin Fogs Up': [LINK] - one tap. If you | 2026-12-21T18:31:24Z
74 | 2026-12-07T18:31:25Z | makerline|SH202612070132 | maker_line | Your own last words for 'The Cave Where Your Skin Fogs Up' (optional): add ONE sentence af | 2026-12-21T18:31:25Z
75 | 2026-12-07T23:49:28Z | strategy|DEC-71899e17df | strategy | Strategy decided: GOLD_PAIRS_PER_CARD from 30 to 20 (GOLD_PAIRS_PER_CARD 30 -> 20). Why:  | -
76 | 2026-12-08T01:12:22Z | machine_time|2026-12|75 | machine_time | Machine time: 75% of this month's USD 24 used. Machine time (GitHub): USD 18.01 of 24.00  | 2026-12-22T01:12:22Z
77 | 2026-12-08T02:01:30Z | org_stuck|M-73C94153BB42|0 | org_stuck | Stuck past its deadline: Savings hunt: bench read 0% of its input from the cache (under 50 | -
78 | 2026-12-08T02:52:20Z | pipeline_stop|machine|2026-12 | pipeline_stop | Held for machine time. The next long video is held for machine time: USD 4.05 of machine t | -
79 | 2026-12-08T02:53:20Z | machine_time|2026-12|held|produce | machine_time | The next long video is held for machine time. The next long video is held for machine time | 2026-12-22T02:53:20Z
80 | 2026-12-09T21:22:11Z | org_stuck|M-DD0FA72FC081|1 | org_stuck | Stuck past its deadline: Savings hunt: read 0% of its input from the cache (under 50%) (pr | -
81 | 2026-12-10T00:42:43Z | credit_line|2026-12-10|2027-01-10|0 | credit_line | Has your Claude credit arrived?. Your Claude plan's API credit of USD 200 is due from 2026 | 2026-12-24T00:42:43Z
84 | 2026-12-10T04:02:47Z | org_stuck|M-E44F288A7924|1 | org_stuck | Stuck past its deadline: Look bar void: the judge could not be calibrated on this film (pr | -
86 | 2026-12-11T20:51:54Z | pipeline_stop|machine_base|2026-12 | pipeline_stop | Machine time is nearly used. Only USD 1.11 of machine time is left this month, and the clo | -
87 | 2026-12-11T22:31:45Z | machine_time|2026-12|90 | machine_time | Machine time: 90% of this month's USD 24 used. Machine time (GitHub): USD 22.99 of 24.00  | 2026-12-25T22:31:45Z
89 | 2026-12-12T15:41:38Z | machine_time|2026-12|over | machine_time | More machine time is used than the pipeline's limit. GitHub still runs jobs, so nothing is | 2026-12-26T15:41:38Z
93 | 2026-12-13T01:44:33Z | strategy|job3_short_formats | strategy | From today your Shorts come in two new shapes: 'If this happened to you' and 'Your first d | 2026-12-27T01:44:33Z
95 | 2026-12-13T01:48:26Z | linkpack|2026-W50 | linkpack | This week's winning Shorts: link each to its full episode (Studio, about 3 taps each):<br> | 2026-12-19T01:48:26Z
96 | 2026-12-13T01:52:25Z | advisor|2026-W50 | advisor | This week: spend Rs 644 of Rs 5800 (standard mode).  | 2026-12-19T01:52:25Z
97 | 2026-12-13T01:53:50Z | clip_family|happy-wan | clip_family_new | A clip model family the build does not know appeared: happy-wan/prime/image-to-video; it i | 2026-12-20T01:53:50Z
98 | 2026-12-13T01:55:36Z | scout|2026-W50 | model_new | Model scout this week: found 25 new image-to-video model(s). Skipped: alibaba/happy-wan/i | 2026-12-19T01:55:36Z
100 | 2026-12-13T18:40:56Z | week_pick|2026-W51|0 | week_pick | The Short topics coming up - tap Topic 1 to Topic 8 for any you would watch (optional: wit | 2026-12-20T18:30:01Z
103 | 2026-12-14T03:01:15Z | duty_late|2026-12-12|read the duration of the first weekly run... | duty | LATE - a duty of yours was due on 2026-12-12 and is not done: read the duration of the fir | -
104 | 2026-12-14T03:01:18Z | duty_late|2026-12-12|Claude API credit: the line API credit (Max)... | duty | LATE - a duty of yours was due on 2026-12-12 and is not done: Claude API credit: the line  | -
106 | 2026-12-14T03:04:05Z | pipeline_stop|stall|2026-11-10T14:50:00Z | pipeline_stop | No long video was made in 7 days: the one due on Sat 12 Dec, 9:45 pm was not made, and no | -
107 | 2026-12-14T03:08:10Z | drift|known|sampling|claude-fable-5-2 | api_drift | claude-fable-5-2 refused the temperature setting; the call was sent again without it. Know | 2026-12-28T03:08:10Z
108 | 2026-12-14T03:14:49Z | push|on | push_on | Push on until 31 Jan: Rs 821 spent of Rs 7,775 this month (winner Shorts Rs 0 of Rs 550). | 2027-02-01T18:30:02Z
111 | 2026-12-14T18:50:58Z | verdict|SH202612100222 | owner_verdict | Your verdict on the new Short 'Your Sink Drains Into Space. What Would You Do?': [LINK] -  | 2026-12-28T18:50:58Z
112 | 2026-12-14T18:51:00Z | makerline|SH202612100222 | maker_line | Your last words for 'Your Sink Drains Into Space. What Would You Do?', if you like: a long | 2026-12-28T18:51:00Z
113 | 2026-12-14T22:52:11Z | drift|price|gemini-nano-banana-3 | text_model_price | The price of gemini-nano-banana-3 (gem_image) is not known: no price page was read for it. | 2026-12-21T22:52:11Z
114 | 2026-12-14T22:53:19Z | drift|avnew|gem_image|gemini-nano-banana-3 | model_new | A newer picture model is listed for gem_image: gemini-nano-banana-3 (in use: gemini-3.1-f | 2026-12-21T22:53:19Z
115 | 2026-12-15T03:16:16Z | voice_missed|2026-12 | voice_month | The new voice is back. This month Google's stand-by voice spoke 4 of your videos while the | 2026-12-29T03:16:16Z
116 | 2026-12-15T03:26:59Z | clip_sound_missed|2026-12 | voice_month | This month a video got none of its clips' own sounds (the sound service did not answer), s | 2026-12-29T03:26:59Z
117 | 2026-12-15T03:29:06Z | special|SH202612150312 | special_held | Your new Short is made and kept; it is not posted. it did not pass these checks: every pla | 2026-12-29T03:29:06Z
118 | 2026-12-15T03:30:39Z | voice_blind|2026-12-15T03:30:39Z | voice_trial | Your videos' voice: the same lines said the same way three times - tap a link to hear it,  | 2026-12-18T03:30:39Z
119 | 2026-12-15T07:08:42Z | strategy|mix_c_move | strategy | From today your Shorts come in three shapes: 'If this happened to you', 'Your first day'  | 2026-12-29T07:08:42Z
120 | 2026-12-15T07:15:01Z | strategy|DEC-aab53f635a | strategy | Strategy decided: DOCTOR_SHARE_PCT from 50 to 100. Why: the line is behind its curve and D | -
122 | 2026-12-16T04:46:25Z | strategy|DEC-9132b5b4c2 | strategy | Strategy decided: 2 more scripts for every Short instead of 0. Why: the credit paid Rs 268 | -
123 | 2026-12-16T04:47:07Z | drift|closing|gem_pro|gemini-3.1-pro-preview | watch_blind | The closing look of gemini-3.1-pro-preview for gem_pro could not judge twice. gem_pro stay | 2026-12-30T04:47:07Z
124 | 2026-12-16T04:50:51Z | shorts_kept|SH202612140304 | shorts_kept | Shorts are being kept: 1 of the last 3 Shorts were made and kept, not posted. The last one | 2026-12-19T04:50:51Z
127 | 2026-12-17T16:13:56Z | strategy|DEC-7817e14fef | strategy | Strategy decided: 4 more scripts for every Short instead of 2. Why: the credit paid Rs 279 | -
128 | 2026-12-17T16:52:20Z | budget|2026-12|clip_sound,short_music,voice_long,voice_short|short|7775 | budget | Rs 7,775 this month is Rs 167 short of the plan; all 12 Shorts and 4 long videos are still | 2027-01-01T16:52:20Z

## OPEN rows by family (key with trailing dates/ids cut)
| family | open | oldest created | newest created |
|---|---|---|---|
| strategy | 7 | 2026-12-06T18:25:18Z | 2026-12-17T16:13:56Z |
| machine_time | 6 | 2026-12-07T02:11:47Z | 2026-12-12T15:41:38Z |
| pipeline_stop | 3 | 2026-12-08T02:52:20Z | 2026-12-14T03:04:05Z |
| org_stuck | 3 | 2026-12-08T02:01:30Z | 2026-12-10T04:02:47Z |
| drift|known|sampling (api_drift) | 3 | 2026-12-05T05:05:15Z | 2026-12-14T03:08:10Z |
| owner_verdict | 2 | 2026-12-07T18:31:24Z | 2026-12-14T18:50:58Z |
| makerline | 2 | 2026-12-07T18:31:25Z | 2026-12-14T18:51:00Z |
| duty_late | 2 | 2026-12-14T03:01:15Z | 2026-12-14T03:01:18Z |
| voice_month (voice_missed, clip_sound_missed) | 2 | 2026-12-15T03:16:16Z | 2026-12-15T03:26:59Z |
| advice | 1 | 2026-12-06T18:24:19Z | 2026-12-06T18:24:19Z |
| credit_line | 1 | 2026-12-10T00:42:43Z | 2026-12-10T00:42:43Z |
| linkpack | 1 | 2026-12-13T01:48:26Z | 2026-12-13T01:48:26Z |
| advisor | 1 | 2026-12-13T01:52:25Z | 2026-12-13T01:52:25Z |
| clip_family | 1 | 2026-12-13T01:53:50Z | 2026-12-13T01:53:50Z |
| scout | 1 | 2026-12-13T01:55:36Z | 2026-12-13T01:55:36Z |
| week_pick | 1 | 2026-12-13T18:40:56Z | 2026-12-13T18:40:56Z |
| push|on | 1 | 2026-12-14T03:14:49Z | 2026-12-14T03:14:49Z |
| drift|price | 1 | 2026-12-14T22:52:11Z | 2026-12-14T22:52:11Z |
| drift|avnew | 1 | 2026-12-14T22:53:19Z | 2026-12-14T22:53:19Z |
| drift|closing | 1 | 2026-12-16T04:47:07Z | 2026-12-16T04:47:07Z |
| special (held) | 1 | 2026-12-15T03:29:06Z | 2026-12-15T03:29:06Z |
| voice_blind | 1 | 2026-12-15T03:30:39Z | 2026-12-15T03:30:39Z |
| shorts_kept | 1 | 2026-12-16T04:50:51Z | 2026-12-16T04:50:51Z |
| budget | 1 | 2026-12-17T16:52:20Z | 2026-12-17T16:52:20Z |
