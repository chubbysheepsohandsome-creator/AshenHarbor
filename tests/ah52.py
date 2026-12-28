# ashen-v76: gunsmith on short landscape phones — preview pinned left, info/attachments scroll right; menu header no wrap
import asyncio,json,os
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
URL=os.environ.get('AH','http://localhost:8765/index.html')
M="""(()=>{const q=s=>{const e=document.querySelector(s);if(!e)return null;const r=e.getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom,w:r.width,h:r.height}};const cv=document.getElementById('smCv');return JSON.stringify({grid:q('#armGrid'),cv:q('#smCv'),info:q('.smInfo'),slots:q('.smSlots'),opt:q('.smSlots .smOpt'),bw:cv.width,bh:cv.height})})()"""
async def main():
  ok=True
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for w,h in [(667,375),(844,390),(932,430),(390,844)]:
      land=w>h
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(URL);await pg.wait_for_timeout(4000)
      if land:
        hd=await pg.evaluate("(()=>{const a=document.getElementById('streakTag').getBoundingClientRect();const c=document.querySelector('.contractBox .ctHead').getBoundingClientRect();return [a.height,c.height]})()")
        print(w,'menu badge/ctHead h',hd)
        if hd[0]>26 or hd[1]>30: ok=False;print('FAIL header wraps')
      await pg.evaluate("(()=>{const s=__ashfall.stash();s.value=500000;__ashfall.store.set('stash',s)})()")
      await pg.evaluate("document.getElementById('btnSmith').click()");await pg.wait_for_timeout(1800)
      m=json.loads(await pg.evaluate(M));g,cv,inf,sl=m['grid'],m['cv'],m['info'],m['slots']
      if land:
        side=cv['r']<=inf['l']+1
        inview=cv['t']>=g['t']-1 and cv['b']<=g['b']+1
        slotVis=sl['t']<g['b']-30
        ar=(cv['w']/cv['h'])/(m['bw']/m['bh'])
        print(w,h,'side',side,'cv in view',inview,'slots top',round(sl['t']),'grid bottom',round(g['b']),'cv',round(cv['w']),'x',round(cv['h']),'stretch',round(ar,3))
        if not(side and inview and slotVis and abs(ar-1)<0.04): ok=False;print('FAIL layout')
        await pg.screenshot(path=f'/tmp/ah52_{w}_top.png')
        # tap an attachment that is not in use
        tapped=await pg.evaluate("(()=>{const bs=[...document.querySelectorAll('.smSlots button[data-act=att]:not([disabled])')];const b=bs[bs.length-1];if(!b)return null;b.scrollIntoView({block:'center'});const r=b.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,b.dataset.slot,b.dataset.id]})()")
        await pg.wait_for_timeout(400)
        if tapped:
          await pg.touchscreen.tap(tapped[0],tapped[1]);await pg.wait_for_timeout(1200)
          on=await pg.evaluate(f"(()=>{{const g=__ashfall.getGear();return JSON.stringify(g.att&&g.att[__ashfall.getGear().primary]||null)}})()")
          print(w,'tapped',tapped[2],tapped[3],'att now',on)
        await pg.evaluate("document.getElementById('armGrid').scrollTop=1e5");await pg.wait_for_timeout(1200)
        m2=json.loads(await pg.evaluate(M));cv2,g2=m2['cv'],m2['grid']
        pinned=cv2['t']>=g2['t']-1 and cv2['b']<=g2['b']+1
        print(w,'after scroll to bottom: canvas still in view',pinned,round(cv2['t']),round(cv2['b']),round(g2['t']),round(g2['b']))
        if not pinned: ok=False;print('FAIL not pinned')
        await pg.screenshot(path=f'/tmp/ah52_{w}_bottom.png')
      else:
        stacked=sl['t']>=cv['b']-1 and inf['t']>=cv['b']-1
        print(w,h,'portrait stacked',stacked)
        if not stacked: ok=False;print('FAIL portrait')
        await pg.screenshot(path=f'/tmp/ah52_{w}_top.png')
      if errs: ok=False;print('pageerror',errs[:3])
      await ctx.close()
    await b.close()
  print('PASS' if ok else 'FAIL')
asyncio.run(main())
