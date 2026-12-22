# ah34: rain weather (v58). Forced rain + forced clear raids at 3 phone sizes: overcast dome, streaks, puddle rain uniform,
# fog/light change, perception scaling, roof map (streaks stop on roofs), audio bed muffled indoors, seed picks ~35%, no pageerror.
import asyncio,sys,os,json
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah34'
async def main():
  os.makedirs(OUT,exist_ok=True); bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required'])
    for name,w,h in [('667',667,375),('844',844,390),('932',932,430)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(URL);await pg.wait_for_timeout(6000)
      # seed distribution
      frac=await pg.evaluate("(()=>{const A=__ashfall;let n=0;A.WX.force=null;for(let i=0;i<2000;i++){A.wxSet(i*7919+13);if(A.WX.on)n++}A.wxSet(1);return n/2000})()")
      if not (0.28<frac<0.42): bad.append(f'{name} rain fraction {frac}')
      res={}
      for wx in ['rain','clear']:
        await pg.evaluate(f"__ashfall.WX.force={'true' if wx=='rain' else 'false'}")
        await pg.evaluate("__ashfall.ENEMIES.forEach(e=>{});document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(5000)
        await pg.evaluate("(()=>{const A=__ashfall;A.ENEMIES.forEach(e=>{e.dead=true;e.root.visible=false});})()")
        # open quay, look along the street
        st=await pg.evaluate("""(()=>{const A=__ashfall,W=A.WX,P=A.PLAYER;const r=W.rain,d=W.dome;
          return {on:W.on,rainVis:!!(r&&r.visible),domeVis:!!(d&&d.visible),fog:A.scene.fog.density,view:W.view,hear:W.hear,
            pud:(()=>{const m=A.scene.children.find(o=>o.material&&o.material.uniforms&&o.material.uniforms.uRain);return m?m.material.uniforms.uRain.value:-1})(),
            banner:document.querySelector('#banner .small').textContent}})()""")
        res[wx]=st
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=f'{OUT}/{name}_{wx}.png')
        if wx=='rain':
          # roof map: some cells must be covered (buildings), open quay not
          rf=await pg.evaluate("(()=>{const A=__ashfall;let cov=0,n=0;for(let x=-120;x<108;x+=3)for(let z=-120;z<120;z+=3){n++;if(A.wxRoofAt(x,z)>2.5)cov++}return [cov,n]})()")
          if not (rf[0]>40 and rf[0]<rf[1]*0.6): bad.append(f'{name} roof map {rf}')
          # inside a roofed cell: find one, stand under it, rain bed muffles
          await pg.evaluate("""(()=>{const A=__ashfall,P=A.PLAYER;for(let x=-100;x<100;x+=1.5)for(let z=-100;z<100;z+=1.5){const t=A.wxRoofAt(x,z);if(t>3.5&&t<12&&Math.abs(x)<95&&Math.abs(z)<95&&A.wxRoofAt(x+1.5,z)>3&&A.wxRoofAt(x-1.5,z)>3&&A.wxRoofAt(x,z+1.5)>3&&A.wxRoofAt(x,z-1.5)>3&&!A.COLLIDERS.some(c=>!c.pass&&x>c.x0-0.5&&x<c.x1+0.5&&z>c.z0-0.5&&z<c.z1+0.5&&c.y0<1.9&&c.y1>0.15)){window.__in=[x,z,t];return}}})()""")
          inn=await pg.evaluate("window.__in")
          au=await pg.evaluate("(()=>{const W=__ashfall.WX;return {au:!!W.au,g:W.auG?W.auG.gain.value:-1,cover:W.cover}})()")
          if not au['au'] or au['g']<0.02: bad.append(f'{name} rain bed missing outdoors {au}')
          if inn:
            await pg.evaluate(f"(()=>{{const P=__ashfall.PLAYER;P.pos.set({inn[0]},0,{inn[1]});P.vel.set(0,0,0)}})()")
            await pg.wait_for_timeout(3500)
            pp=await pg.evaluate("[__ashfall.PLAYER.pos.x,__ashfall.PLAYER.pos.z]");print(name,'inside',inn,pp)
            au2=await pg.evaluate("(()=>{const W=__ashfall.WX;return {g:W.auG.gain.value,cover:W.cover,f:W.auF.frequency.value}})()")
            if not (au2['cover']>0.5 and au2['f']<3000): bad.append(f'{name} indoor muffle {au2} at {inn}')
            await pg.screenshot(path=f'{OUT}/{name}_rain_inside.png')
          # pause → rain bed off
          await pg.evaluate("__ashfall.pause()");await pg.wait_for_timeout(1500)
          gp=await pg.evaluate("__ashfall.WX.auG.gain.value")
          if gp>0.01: bad.append(f'{name} rain audible in pause {gp}')
          await pg.evaluate("__ashfall.resume()")
          # perception: enemy at 65 m in clear view sees, in rain view 59 m → not
        await pg.evaluate("__ashfall.endRaid('mia')");await pg.wait_for_timeout(2500)
        await pg.evaluate("(()=>{const r=document.getElementById('resBack');if(r)r.click()})()");await pg.wait_for_timeout(1500)
      r,c=res['rain'],res['clear']
      if not (r['on'] and r['rainVis'] and r['domeVis'] and r['fog']>0.006 and r['view']<0.9 and r['hear']<0.8 and r['pud']==1 and '阴雨' in r['banner']): bad.append(f'{name} rain state {r}')
      if not ((not c['on']) and not c['rainVis'] and not c['domeVis'] and c['fog']<0.004 and c['view']==1 and c['hear']==1 and c['pud']==0 and '阴雨' not in c['banner']): bad.append(f'{name} clear state {c}')
      if errs: bad.append(f'{name} pageerror {errs[:3]}')
      print(name,'frac',frac,json.dumps(res,ensure_ascii=False))
      await ctx.close()
    await b.close()
  print('FAIL' if bad else 'PASS',bad)
asyncio.run(main())
