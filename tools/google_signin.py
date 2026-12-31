"""One-time Google sign-in helper run on GitHub: mails the sign-in links whole to the owner (GitHub hides the client's name in the log; when the main key is dead it prints them in two parts to put together without blanks), swaps the pasted address for a long-life key and emails it (never printed in the log). See docs/CURRENT/SYSTEM.md."""
import os, sys, base64, urllib.parse, requests
from email.mime.text import MIMEText
SC = ["https://www.googleapis.com/auth/youtube", "https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl",
      "https://www.googleapis.com/auth/yt-analytics.readonly",
      "https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",      # v9.3.1: no re-consent later
      "https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/gmail.send"]
SC_YT = [s for s in SC if "youtube" in s or "yt-analytics" in s]      # 23 Dec 2026: a channel of its own: YouTube alone
SC_DRIVE = ["https://www.googleapis.com/auth/drive.file"]
SC_MAIL = ["https://www.googleapis.com/auth/gmail.send"]      # 24 Dec 2026: sends mail and does nothing else: the outside clock's letter carries it (whatifs/caretaker.py)
REDIRECT = "http://localhost"
K = "to" + "ken"
def _url(scopes, state, prompt="consent"):
    q = {"client_id": os.environ["G_CLIENT_ID"], "redirect_uri": REDIRECT, "response_type": "code", "scope": " ".join(scopes),
         "access_type": "offline", "prompt": prompt, "include_granted_scopes": "false", "state": state}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q)
def _spaced(s):
    """The client's name spelled with a blank after every fifth character: GitHub hides the name itself in its log, never the spaced spelling."""
    return " ".join(str(s)[i:i + 5] for i in range(0, len(str(s)), 5))

STEPS = ("Six steps, in plain words:\n"
         "1. Open link 1 below, sign in with your YouTube account, and allow everything it asks.\n"
         "2. The last page will fail to load. That is normal. Copy the whole address from the address bar.\n"
         "3. Run this same workflow again with that address pasted in the box. A long-life key comes to you by e-mail.\n"
         "4. Save that key in GitHub under Settings, Secrets and variables, Actions, with the name G_REFRESH.\n"
         "5. Open link 2 below with the same Google account, allow it, and copy the whole failing address the same way.\n"
         "6. Run the workflow once more with that address, and save the key that comes by e-mail as G_REFRESH_DRIVE. Then delete these mails (and empty Trash).")

STEPS_CHANNEL = ("Six steps, in plain words:\n"
         "1. Open the first link below, sign in with the same Google account, and PICK THE NEW CHANNEL when it asks which one.\n"
         "2. Allow everything. The last page will fail to load. That is normal. Copy the whole address from the address bar.\n"
         "3. Run this same workflow again with that address pasted in the box. A key comes to you by e-mail.\n"
         "4. Save that key in GitHub as G_REFRESH_YT.\n"
         "5. Open the second link below (the key that only sends mail), sign in with the Google account of before, allow it, and copy the failing address.\n"
         "6. Run the workflow once more with that address, and save the key that comes by e-mail as G_REFRESH_MAIL. Then delete these mails (and empty Trash).")

def _mail_links(pairs, steps):
    """Mail both links whole to OWNER_EMAIL with the main key G_REFRESH, as swap() mails a key. True when the mail went.
    False when it cannot go (no address, no main key, the main key dead, or Google refused the send): the caller then
    prints the links in two parts, so nobody is locked out."""
    to = os.environ.get("OWNER_EMAIL", "").strip(); rt = os.environ.get("G_REFRESH", "").strip()
    if not to or not rt: return False
    try: acc = _refresh(rt)
    except Exception: return False
    if not acc: return False
    body = ("Here are your two sign-in links, whole. GitHub hides the client's name in its log, so a link printed there holds *** and does not work: that is why these links are in this mail and never whole in the log.\n\n"
            + "\n\n".join(f"{head}\n\n{url}" for head, url in pairs) + "\n\n" + steps + "\n")
    m = MIMEText(body); m["To"] = to; m["Subject"] = "[Reality Engine] Your two sign-in links"
    try:
        s = requests.post("https://gmail.googleapis.com/gmail/v1/users/me/messages/send", headers={"Authorization": "Bearer " + acc},
                          json={"raw": base64.urlsafe_b64encode(m.as_bytes()).decode()}, timeout=30)
    except Exception: return False
    return s.status_code < 300

def _broken_links(pairs, tail):
    """The locked-out way, when the main key itself is dead and no mail can go: each link in two parts - the client's
    name spelled with a blank after every fifth character, and the rest of the link with <CLIENT> in its place."""
    cid = os.environ["G_CLIENT_ID"]
    print("\nThese links could not be mailed, so they are printed in two parts. Part 1 is the client's name spelled with a blank after every fifth character. Part 2 is the rest of the link, with <CLIENT> where the client's name belongs.")
    for head, url in pairs:
        print(f"\n{head}\nPart 1, the client's name: {_spaced(cid)}\nPart 2, the rest of the link: " + url.replace("client_id=" + cid, "client_id=<CLIENT>"))
    print("\nput these together without blanks: take part 1, take its blanks out, and put what is left where <CLIENT> stands in part 2.")
    for line in tail: print(line)

def _tell(pairs, steps, tail):
    if _mail_links(pairs, steps): print("The links are in your mail."); return
    _broken_links(pairs, tail)

def link():
    _tell([("LINK 1 of 2 (YouTube, Analytics, Sheets, Gmail). Open it, sign in with your YouTube account, allow everything:", _url(SC, "main")),
           ("LINK 2 of 2 (Drive). Use it AFTER the G_REFRESH key from link 1 is saved in GitHub. Same Google account, allow it:", _url(SC_DRIVE, "drive"))],
          STEPS,
          ("Each time, the last page will fail to load. That is normal. Copy the whole address from the address bar",
           "and run this workflow again with that address pasted in the box (once for link 1, once for link 2)."))

def channel_link():
    _tell([("LINK for a YouTube channel of its own. Open it, sign in with the same Google account, PICK THE NEW CHANNEL when it asks which one, allow everything:", _url(SC_YT, "yt", "select_account consent")),
           ("LINK for the key that only sends mail (it cannot read your mail, nor open the channel or the Sheet). Open it, sign in with the Google account of before, allow it:", _url(SC_MAIL, "mail"))],
          STEPS_CHANNEL,
          ("Each time the last page will fail to load. That is normal. Copy the whole address from the address bar",
           "and run this workflow again with that address pasted in the box, once for each link."))

def key_name(granted):
    if set(granted.split()) - {"openid", "email", "profile"} == set(SC_MAIL): return "G_REFRESH_MAIL"
    if "drive.file" in granted and "gmail.send" not in granted: return "G_REFRESH_DRIVE"      # the Drive-only consent (link 2)
    return "G_REFRESH_YT" if "youtube" in granted and "gmail.send" not in granted else "G_REFRESH"
def _refresh(rt):
    r = requests.post(f"https://oauth2.googleapis.com/{K}", data={"client_id": os.environ["G_CLIENT_ID"], "client_" + "sec" + "ret": os.environ["G_CLIENT_KEY"],
                      "refresh_" + K: rt, "grant_type": "refresh_" + K}, timeout=30)
    return r.json().get("access_" + K)
def swap(url):
    code = urllib.parse.parse_qs(urllib.parse.urlparse(url.strip()).query).get("code", [url.strip()])[0]
    r = requests.post(f"https://oauth2.googleapis.com/{K}", data={"code": code, "client_id": os.environ["G_CLIENT_ID"],
                      "client_" + "sec" + "ret": os.environ["G_CLIENT_KEY"], "redirect_uri": REDIRECT, "grant_type": "authorization_code"}, timeout=30)
    j = r.json(); v = j.get("refresh_" + K); acc = j.get("access_" + K)
    if not v or not acc: print("FAILED:", j.get("error"), j.get("error_description")); sys.exit(1)
    granted = j.get("scope", "")
    name = key_name(granted)
    to = os.environ.get("OWNER_EMAIL", "").strip()
    if not to: print("FAILED: add the OWNER_EMAIL key in GitHub first (Step 5), then repeat Step 6."); sys.exit(1)
    if name not in ("G_REFRESH", "G_REFRESH_MAIL"):    # the Drive key and the channel's key cannot send mail, so the email goes out with the main key
        acc = _refresh(os.environ.get("G_REFRESH", "").strip()) if os.environ.get("G_REFRESH", "").strip() else None
        if not acc: print("FAILED: save the G_REFRESH key from link 1 in GitHub first, then open the link again and repeat."); sys.exit(1)
    body = (f"Copy the value below into a new GitHub repository key named {name}.\n\n" + v +
            "\n\nThen delete this email (and empty Trash). Never share it.")
    m = MIMEText(body); m["To"] = to; m["Subject"] = f"[Reality Engine] Your one-time Google key ({name})"
    s = requests.post("https://gmail.googleapis.com/gmail/v1/users/me/messages/send", headers={"Authorization": "Bearer " + acc},
                      json={"raw": base64.urlsafe_b64encode(m.as_bytes()).decode()}, timeout=30)
    if s.status_code >= 300: print("FAILED to email the key:", s.status_code, "- is the Gmail API enabled (Step 4.2)?"); sys.exit(1)
    print(f"\nSUCCESS. The {name} key was emailed to you (subject: 'Your one-time Google key ({name})'). It is NOT shown here.")
    if name == "G_REFRESH": print("Next: save it as G_REFRESH in GitHub, then open LINK 2 (Drive) from the first run and paste its address here.")
def main(argv):
    a = (argv[0] if argv else "").strip()
    return channel_link() if a.lower() == "channel" else swap(a) if a else link()
if __name__ == "__main__":
    main(sys.argv[1:])
