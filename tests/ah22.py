# compass extract labels never overlap each other or another marker's icon (667/844/932 landscape)
import asyncio,sys
from playwright.async_api import async_playwright
CHECK = r"""(W)=>{const A=window.__ashfall, cv=document.createElement('canvas').getContext('2d'); cv.font='700 10px monospace';
 const meas=(t)=>cv.measureText(t).width, mk=4.5; let bad=0, miss=0, n=0;
 for(let k=0;k<3000;k++){ const c=2+Math.floor(Math.random()*3), mks=[];
  for(let i=0;i<c;i++){ const e=Math.random()<0.15?(Math.random()<0.5?-1:1):0; const x=e>0?W-6*W/120-1:e<0?6*W/120+1:W*(0.08+Math.random()*0.84);
   mks.push({x,edge:e,txt:(5+Math.floor(Math.random()*240))+'m'}); }
  for(const s of [-1,1]){const ed=mks.filter(m=>m.edge===s); if(ed.length>1){const ds=ed.map(m=>parseInt(m.txt)).sort((a,b)=>a-b); for(const m of ed) mks.splice(mks.indexOf(m),1); mks.push({x:ed[0].x,edge:s,txt:ds.join('·')+'m'});}}
  mks.sort((a,b)=>a.x-b.x);
  const L=A.cmpLayout(mks,W,mk,meas); n++;
  for(let i=0;i<L.length;i++){ if(L[i].l<0||L[i].r>W) bad++; for(let j=i+1;j<L.length;j++) if(L[i].l<L[j].r+2&&L[i].r>L[j].l-2) bad++; }
  // label vs icons not in its own group: icons inside a label's span count as overlap unless that label carries them
  const sum=L.reduce((a,l)=>a+l.n,0); if(sum!==mks.length) miss++;
  let gi=0; for(const l of L){ const own=new Set(); for(let q=0;q<l.n;q++) own.add(gi+q); gi+=l.n;
   mks.forEach((m,i)=>{ if(own.has(i)) return; const s=m.edge>0?[m.x-mk*.6,m.x+mk*1.2]:m.edge<0?[m.x-mk*1.2,m.x+mk*.6]:[m.x-mk*.8,m.x+mk*.8]; if(l.l<s[1]&&l.r>s[0]) bad++; }); }
 } return {n,bad,miss}; }"""
async def main():
  ok=True
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for w,h in [(667,375),(844,390),(932,430)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      res={}
      for name,ex in [('close',[(3,-16),(40,-140)]),('three',[(10,-30),(14,-32),(60,-100)]),('mix',[(80,-20),(100,-40),(5,-50)])]:
        await pg.evaluate("""(ex)=>{const A=window.__ashfall;A.PLAYER.yaw=0;const P=A.PLAYER.pos;
          A.STATE.extracts=ex.map((d,i)=>({id:'t'+i,name:'T'+i,x:P.x+d[0],z:P.z+d[1],y:0}));}""",ex)
        await pg.wait_for_timeout(700); await pg.evaluate("window.__ashfall.PLAYER.yaw=0"); await pg.wait_for_timeout(400)
        L=await pg.evaluate("window.__ashfall.CMPL.last.map(l=>[l.txt,l.l,l.r,l.n])")
        o=all(not(L[i][1]<L[j][2]+2 and L[i][2]>L[j][1]-2) for i in range(len(L)) for j in range(i+1,len(L)))
        cnt=sum(len(l[0].split('·')) for l in L)
        res[name]=(L,o)
        if not o or cnt!=len(ex): ok=False
        await (await pg.query_selector('#compass')).screenshot(path=f'/tmp/ah22_{w}_{name}.png')
      W=await pg.evaluate("window.__ashfall.CMPL.W")
      r=await pg.evaluate(CHECK,W)
      if r['bad'] or r['miss']: ok=False
      if errs: ok=False
      print(w,{k:[x[0] for x in v[0]] for k,v in res.items()},r,errs[:3])
      await ctx.close()
    await b.close()
  print('PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
asyncio.run(main())
