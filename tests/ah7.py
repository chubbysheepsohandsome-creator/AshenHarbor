# death recap: an enemy shoots the player dead (plus bleed / grenade variants); result screen recap must fit 3 phone sizes
import asyncio,os,sys
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
KILL={
 'shot':"""(()=>{const A=__ashfall,P=A.PLAYER;const es=A.ENEMIES.filter(e=>!e.dead);es.sort((a,b)=>a.pos.distanceTo(P.pos)-b.pos.distanceTo(P.pos));const e=es[0],e2=es[1];
   for(let i=0;i<6&&P.alive;i++){A.damagePlayer(14,e2.pos,'bullet',false,e2);}
   e.hp=e.maxHp*0.27;for(let i=0;i<40&&P.alive;i++){A.damagePlayer(16,e.pos,'bullet',i%3==0,e);}return [P.alive,A.DLOG.recap&&A.DLOG.recap.line]})()""",
 'bleed':"""(()=>{const A=__ashfall,P=A.PLAYER;const e=A.ENEMIES.find(e=>!e.dead);A.damagePlayer(30,e.pos,'bullet',false,e);P.bleed=3;P.hp=Math.min(P.hp,1.2);return 1})()""",
 'nade':"""(()=>{const A=__ashfall,P=A.PLAYER;const e=A.ENEMIES.find(e=>!e.dead);const p=P.pos.clone();p.x+=1.5;P.armor=0;for(let i=0;i<4&&P.alive;i++)A.damagePlayer(60,p,'blast',false,e);return 1})()""",
}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    bad=0
    for name,w,h,mode in [('667',667,375,'shot'),('844',844,390,'bleed'),('932',932,430,'nade'),('932s',932,430,'shot')]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(os.environ.get('AH','http://localhost:8765/index.html'));await pg.wait_for_timeout(6000)
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(9000)
      print(name,'kill',await pg.evaluate(KILL[mode]))
      await pg.wait_for_timeout(1200 if mode!='bleed' else 4500)
      await pg.screenshot(path=f'/tmp/rc/{name}_death.png')
      for _ in range(40):
        if await pg.evaluate("!document.getElementById('result').hidden"): break
        await pg.wait_for_timeout(500)
      await pg.wait_for_timeout(600)
      info=await pg.evaluate("""(()=>{const r=document.getElementById('resRecap');const res=document.getElementById('result');const b=r.getBoundingClientRect();
        const out=[...r.querySelectorAll('span,strong,p,small')].filter(e=>{const q=e.getBoundingClientRect();return q.right>b.right+1||q.left<b.left-1||e.scrollWidth>e.clientWidth+1}).map(e=>e.textContent);
        return {shown:!res.hidden,recap:!r.hidden,w:b.width|0,h:b.height|0,overflow:out,line:__ashfall.DLOG.recap&&__ashfall.DLOG.recap.line,text:r.innerText.slice(0,400)}})()""")
      print(name,info)
      if not info['shown'] or not info['recap'] or info['overflow']: bad+=1
      await pg.screenshot(path=f'/tmp/rc/{name}_result.png')
      await pg.evaluate("document.querySelector('#result .dialog').scrollTop=200")
      await pg.screenshot(path=f'/tmp/rc/{name}_result2.png')
      print(name,'errs',errs[:4]); bad+=len(errs)
      await ctx.close()
    await b.close()
    print('FAIL' if bad else 'PASS')
asyncio.run(main())
