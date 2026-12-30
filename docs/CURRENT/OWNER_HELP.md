# OWNER HELP
Heavy print is something to touch. Words like `PAUSED` are boxes on the page `Settings` of your Google Sheet, or names of keys.
A key is a long password the program uses. GitHub is the website where the program lives; a job you start there is called a workflow.
"The controls": on your dashboard open **Settled**, then **Health and controls**. A helper is anyone good with computers.
## 1. My phone is lost
Takes 10 minutes. Meanwhile films go on as before.
1. In your Sheet write FALSE in `WA_ANSWERS_ON`. WhatsApp on the lost phone can then order nothing.
2. On another phone or computer, sign the lost phone out of Google and GitHub (look for "security" or "devices").
3. Open your dashboard there. In the controls touch **New PIN**: old PIN, then the new one twice. Every phone is signed out within a minute.
4. You do not have the dashboard's address? Ask a helper. Changed your Google password too? Do part 2.
## 2. My Google password was changed
Takes 30 minutes. Meanwhile nothing new is made; films that already have a date on YouTube still go public.
1. On GitHub, under Actions, open the workflow **Google Sign-in (one time)**. Touch **Run workflow** and leave its box empty.
2. Open the finished job and read it. Link 1 stands there in two pieces: join them as it says. Too hard? Ask a helper.
3. Open the link and allow all. The last page will not load: that is right. Copy its address, start the job again with it in the box. Save the key you get by mail on GitHub (Settings, then Secrets) as `G_REFRESH`.
4. Start it again with the word channel in the box. Do the same with both links in the mail: save the first key as `G_REFRESH_YT`, the second as `G_REFRESH_MAIL`.
## 3. My bank card changed or was refused
Takes 10 minutes. Meanwhile films go on while money is left; then they wait and try again by themselves.
1. On your dashboard open **Money**, then look under **Balances**. Do the next two steps for each company that card pays, the empty one first.
2. Touch **Recharge** (for GitHub: **Raise budget**). Put in the new card there and pay. If Meta bills you, change the card there too.
3. Back on the dashboard touch **I have recharged**, type the money that company now shows, touch **Save**, then **Yes, record it**. (GitHub: **I raised it**, type the dollars you added.)
## 4. I forgot the dashboard PIN
Takes 10 minutes with a helper. Meanwhile everything goes on.
1. It says locked for 15 minutes? Wait, then try again.
2. Still forgotten? There is no button. A helper must remove `pin_hash` in Cloudflare, the website that holds your dashboard.
3. Open the dashboard, type a new PIN twice, touch **Save PIN**. Every phone is signed out.
## 5. A mail says a permission has ended
Takes 20 minutes. Meanwhile: an ended Google sign-in stops new films; most other keys stop only one part.
1. It is about the Google sign-in: do part 2.
2. It names `GH_DISPATCH_TOKEN`: ask a helper (the new key goes into Cloudflare).
3. Any other: the mail says where to get the new key and where on GitHub to save it. Do that.
4. Then touch **Done** on the dashboard, if the card has it.
## 6. YouTube or another site asks me to prove who I am
Takes as long as they take. Meanwhile films are still made; what that site refuses is not posted there.
1. Only you can do this. Open that site's own app (not a link in a mail) and do what it asks.
2. If YouTube refuses our films on two days, your dashboard shows **A part stands still** with YouTube's words. Open YouTube Studio on your phone.
3. Do the same for a card **Uploads locked**, **Uploads kept private** or **Replace a Meta key**: it says what.
## 7. I want to stop everything
Takes 1 minute (written in the Sheet: up to an hour). Meanwhile it still reads and mails you; public films stay up.
1. In the controls touch **Pause**, then **Pause** again. Or write TRUE in `PAUSED`.
2. A pause holds every film that is not public yet. A film you uploaded or dated yourself stays as you set it.
3. A card says YouTube did not take a date off? Do what the card says.
4. To stop paying: on each company's own page switch off automatic recharge and end paid plans.
## 8. I want to start again
Takes 1 minute; work starts within an hour. Meanwhile held films get new days by themselves, one a day.
1. In the controls touch **Resume**, then **Resume** again. Or write FALSE in `PAUSED` and empty `PAUSED_UNTIL`.
2. Under **Money** pay in what is empty (part 3).
3. Still stopped and something stands in `CHANNEL_SHUT_AT`? Open YouTube Studio and do what YouTube asks.
## 9. Nothing has come for three days
Takes 10 minutes to look. Meanwhile the program tries again by itself.
1. On your dashboard read **Needs you**, above all **A part stands still**. It says why and what to do.
2. It says paused? Part 8. A mail about the Google sign-in? Part 2.
3. It says your pipeline (the program) stands still? On GitHub, under Actions, open the workflow **Pipeline** and touch **Run workflow**. See too if GitHub wants money.
4. No cure? At **Write to the pipeline** copy in the card's words, touch **Send**, then **Build it** on the answer. Or give a helper `docs/CURRENT/START_HERE.md`.
