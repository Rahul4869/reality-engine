p='whatifs/paintfilm.py'
s=open(p,encoding='utf-8').read()
s=s.replace('        _safe_stop(p, "safe_draws", bad)\n','        print("DBG", safe_shots, script["painted"].get("safe"), [(x["shot"], x.get("from"), x.get("to")) for x in segs], kept, flush=True)\n        _safe_stop(p, "safe_draws", bad)\n')
open(p,'w',encoding='utf-8').write(s)
