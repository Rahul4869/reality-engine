import io
t=io.open("tools/sweep.py",encoding="utf-8").read(); a="{len(wr)} watch row(s)\")"; assert t.count(a)==1
t=t.replace(a,"{len(wr)} watch row(s) {[{k: r.get(k) for k in ('id','ts','new','state','why','numbers')} for r in wr]} first {core.S('OWN_FILMS_FIRST')}\")"); io.open("tools/sweep.py","w",encoding="utf-8").write(t)
