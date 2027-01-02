import re,subprocess
f="whatifs/stage/lightcheck.js"; s=open(f,encoding="utf-8").read()
a=s.index("      const batch = mode =>"); b=s.index("      ctx.shot('lit', false); await grab(`lightcheck_timing_")
new="""      const buf = new Uint8Array(4), one = m => { if (m === 'plain') R.render(ctx.sc, ctx.cam); else lit(R, ctx.sc, ctx.cam, { state: ctx.K.state, on: true }); };
      const B = (m, n) => { const t = performance.now(); for (let i = 0; i < n; i++) one(m); gl.finish(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, buf); return ((performance.now() - t) / n).toFixed(0); };
      const T = (w, x) => say(true, `TIME-${name}-${w}`, x.join(' '));
      T('old', ['plain', B('plain', 5), 'lit', B('lit', 5), 'plain', B('plain', 5), 'lit', B('lit', 5)]);
      const t2 = []; for (let k = 0; k < 3; k++) t2.push('p' + B('plain', 2), 'l' + B('lit', 2)); T('turns2', t2);
      const t5 = []; for (let k = 0; k < 2; k++) t5.push('p' + B('plain', 5), 'l' + B('lit', 5)); T('turns5', t5);
      const t1 = []; for (let k = 0; k < 6; k++) t1.push('p' + B('plain', 1)); for (let k = 0; k < 6; k++) t1.push('l' + B('lit', 1)); T('ones', t1);
"""
open(f,"w",encoding="utf-8").write(s[:a]+new+s[b:])
r=subprocess.run(["node","run.mjs","scene=lightcheck","out=../../out/d","limit=1500","w=1600","h=900","timing=1"],capture_output=True,text=True,cwd="whatifs/stage"); t=r.stdout+r.stderr
print("DIAG",r.returncode); print("\n".join("DIAG "+l[:400] for l in t.splitlines() if "TIME-" in l or "rror" in l))
