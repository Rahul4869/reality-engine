import subprocess,shutil
shutil.copy('oc/bait/baitclip.py','whatifs/baitclip.py'); shutil.copy('oc/bait/test_baitclip_28dec.py','tests/test_baitclip_28dec.py')
def ap(f,*x): print(f,x,subprocess.run(['git','apply','--recount','--whitespace=nowarn',*x,f],capture_output=True,text=True))
ap('oc/bait/bait_rest.diff','--exclude=whatifs/release.py','--exclude=docs/*'); ap('oc/bait/bait_release.diff')
p='whatifs/publicdoor.py'; s=open(p,encoding='utf-8',newline='').read()
a='''r.get("format") == "comic" and str(r.get("yt_id") or "").strip() and str(r.get("status") or "").upper() == "POSTED")'''
b='''r.get("format") == "comic" and str(r.get("yt_id") or "").strip()
                  and str(r.get("status") or "").upper() == "POSTED" and t is not None and t <= now)'''
assert s.count(a)==1; s=s.replace(a,b)
k='''    if kind == "bait":\n'''; assert s.count(k)==1; s=s.replace(k,k+'        from whatifs import shown as SHOWN\n        now = now or now_utc()\n')
i=s.index(k); j=s.index('        ok = bool(r and r.get("kind") == SETFILM',i); s=s[:j]+'        t = SHOWN.public_hour(r, now) if r else None\n'+s[j:]
open(p,'w',encoding='utf-8',newline='').write(s)
