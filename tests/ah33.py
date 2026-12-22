# touch weapon panel (ashen-v57): tap the weapon panel to switch fire mode, tap a slot chip to equip that gun.
# 667/844/932 landscape with real CDP touch events:
#  - pad shown over #weaponInfo in a raid, on screen, overlaps no visible touch button (contextual ones shown too);
#  - tap on the mode line: K7 全自动 → 单发 → 全自动, centre tag shows the mode; mode chip (⇄) only on guns with 2 modes;
#  - tap on slot chip 2 / 3 equips that gun; tap on mode with a single-mode gun keeps the mode, tag "仅半自动";
#  - a drag that starts on the pad turns the view and does not switch anything;
#  - a tap on 开火 next to it still fires (pad does not steal it); pause hides the touch layer;
#  - touch guide labels the weapon panel with no overlaps; keyboard B also shows the tag; no pageerror.
import asyncio,os,sys,math,json
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/wp'
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;});})()"
PAD="""(()=>{const p=document.getElementById('wPad'),r=p.getBoundingClientRect(),wi=document.getElementById('weaponInfo').getBoundingClientRect();const bad=[];let gap=1e9;
 for(const b of document.querySelectorAll('#touch .tbtn')){const q=b.getBoundingClientRect();if(!q.width||getComputedStyle(b).display==='none'||getComputedStyle(b).visibility==='hidden')continue;
  if(q.left<r.right&&q.right>r.left&&q.top<r.bottom&&q.bottom>r.top)bad.push(b.id);
  const dx=Math.max(0,q.left-r.right,r.left-q.right),dy=Math.max(0,q.top-r.bottom,r.top-q.bottom);gap=Math.min(gap,Math.hypot(dx,dy));}
 const m=document.getElementById('wMode').getBoundingClientRect(),c=[...document.getElementById('wSlots').children].map(x=>{const q=x.getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2,q.width,q.height]});
 return {hid:p.hidden,r:[r.left,r.top,r.right,r.bottom],cov:r.left<=wi.left&&r.top<=wi.top&&r.right>=wi.right&&r.bottom>=wi.bottom,bad,gap:Math.round(gap),mode:[m.left+m.width/2,m.top+m.height/2],chips:c,W:innerWidth,H:innerHeight}})()"""
ST="(()=>{const A=window.__ashfall,w=A.WEAPON.cur,t=document.getElementById('modeTag');return {idx:A.WEAPON.idx,id:w.def.id,mode:w.def.modes[w.mode],modes:w.def.modes.length,tag:t.textContent,tagOn:t.classList.contains('on'),chip:!!document.querySelector('#wMode .mt'),yaw:A.PLAYER.yaw,taps:A.WPAD.taps,mag:w.mag}})()"
async def wait_game(pg,s):
  t0=await pg.evaluate("window.__ashfall.TIME")
  for _ in range(800):
    await pg.wait_for_timeout(50)
    if await pg.evaluate("window.__ashfall.TIME")-t0>=s: return
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    def chk(c,msg):
      nonlocal ok
      print('  ','ok ' if c else 'FAIL',msg)
      if not c: ok=False
    for (w,h) in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      cdp=await ctx.new_cdp_session(pg)
      async def touch(kind,x,y):
        await cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[] if kind in('touchEnd','touchCancel') else [{'x':x,'y':y,'id':1}]})
      async def tap(x,y):
        await touch('touchStart',x,y); await pg.wait_for_timeout(60); await touch('touchEnd',0,0); await pg.wait_for_timeout(120)
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()")
      for _ in range(120):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("window.__ashfall.STATE.mode==='playing'"): break
      await pg.wait_for_timeout(1500)
      print(w,h)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.SETTINGS.autoFire=false;A.WPAD.tapMs=8000;})()")  # swiftshader frames take ~1 s, so the real 450 ms tap window is widened here
      await pg.evaluate(PARK); await wait_game(pg,0.3)
      await pg.evaluate("for(const id of ['tInteract','tTakedown','tPlate','tSmoke']){const e=document.getElementById(id);e.dataset.sv=e.style.display;e.dataset.sh=e.hidden?'1':'';e.style.setProperty('display','flex','important');e.hidden=false;}")
      o=await pg.evaluate(PAD)
      await pg.evaluate("for(const id of ['tInteract','tTakedown','tPlate','tSmoke']){const e=document.getElementById(id);e.style.display=e.dataset.sv||'';e.hidden=!!e.dataset.sh;}")
      R=o['r']
      chk(not o['hid'] and o['cov'] and R[0]>=0 and R[1]>=0 and R[2]<=o['W'] and R[3]<=o['H'],f'pad shown over the weapon panel, on screen {[round(x) for x in R]}')
      chk(not o['bad'] and o['gap']>=2,f'pad overlaps no touch button {o["bad"]}, gap {o["gap"]} px')
      chk(len(o['chips'])>=2 and min(c[3] for c in o['chips'])>=20,f'slot chips {len(o["chips"])}, min height {min(c[3] for c in o["chips"]):.0f} px')
      s=await pg.evaluate(ST)
      chk(s['id']=='ar' and s['mode']=='全自动' and s['chip'],f'start: K7 全自动 with mode chip ({s["id"]} {s["mode"]} chip={s["chip"]})')
      await tap(*o['mode']); s=await pg.evaluate(ST)
      chk(s['mode']=='单发' and s['tagOn'] and s['tag']=='单发',f'tap mode → 单发, tag "{s["tag"]}" on={s["tagOn"]}')
      await pg.screenshot(path=f'{OUT}/mode_{w}.png')
      await tap(*o['mode']); s=await pg.evaluate(ST)
      chk(s['mode']=='全自动',f'tap again → {s["mode"]}')
      # drag starting on the pad: look, no switch
      y0=s['yaw']; mx,my=o['mode']
      await touch('touchStart',mx,my)
      for k in range(1,9): await touch('touchMove',mx-k*10,my+k*2); await pg.wait_for_timeout(30)
      await touch('touchEnd',0,0); await wait_game(pg,0.2); s2=await pg.evaluate(ST)
      chk(abs(s2['yaw']-y0)>0.02 and s2['mode']=='全自动' and s2['idx']==0 and s2['taps']==s['taps'],f'drag from pad turns view (Δyaw {s2["yaw"]-y0:.3f}), no switch')
      # slot chips
      await tap(o['chips'][1][0],o['chips'][1][1]); t1=await pg.evaluate(ST); await wait_game(pg,0.8); s=await pg.evaluate(ST)
      chk(s['idx']==1 and t1['tagOn'] and t1['tag'].startswith('2'),f'tap chip 2 → slot {s["idx"]} {s["id"]}, tag "{t1["tag"]}"')
      o2=await pg.evaluate(PAD)
      chk(not o2['hid'] and o2['cov'] and not o2['bad'],f'pad follows the panel after the swap {o2["bad"]}')
      await pg.screenshot(path=f'{OUT}/slot_{w}.png')
      if s['modes']==1:
        m0=s['mode']; await tap(*o2['mode']); s3=await pg.evaluate(ST)
        chk(s3['mode']==m0 and '仅' in s3['tag'] and not s3['chip'],f'single-mode gun: mode kept, tag "{s3["tag"]}", no chip')
      if len(o2['chips'])>2:
        await tap(o2['chips'][2][0],o2['chips'][2][1]); await wait_game(pg,0.8); s=await pg.evaluate(ST)
        chk(s['idx']==2,f'tap chip 3 → slot {s["idx"]} {s["id"]}')
      o3=await pg.evaluate(PAD)
      await tap(o3['chips'][0][0],o3['chips'][0][1]); await wait_game(pg,0.8); s=await pg.evaluate(ST)
      chk(s['idx']==0,f'tap chip 1 → back to slot {s["idx"]}')
      # 开火 still fires
      fb=await pg.evaluate("(()=>{const r=document.getElementById('tFire').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
      m0=s['mag']; await touch('touchStart',*fb); await wait_game(pg,0.3); await touch('touchEnd',0,0); await wait_game(pg,0.2); s=await pg.evaluate(ST)
      chk(s['mag']<m0,f'开火 still fires ({m0} → {s["mag"]})')
      # keyboard B
      await pg.keyboard.press('KeyB'); await pg.wait_for_timeout(100); s=await pg.evaluate(ST)
      chk(s['mode']=='单发' and s['tagOn'],f'key B → {s["mode"]}, tag shown')
      await pg.keyboard.press('KeyB')
      # pause hides the layer; guide labels the panel
      await pg.evaluate("(()=>{document.getElementById('tPause').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));})()"); await pg.wait_for_timeout(400)
      th=await pg.evaluate("document.getElementById('touch').hidden")
      chk(th,'pause hides the touch layer (pad too)')
      await pg.evaluate("window.__ashfall.tgOpen()"); await pg.wait_for_timeout(500)
      g=await pg.evaluate("""(()=>{const o=window.__ashfall.TGUIDE.last;const z=o.zone.find(x=>x.id==='weaponInfo');const boxes=[...o.lab.map(x=>['lab:'+x.id,x]),...o.zone.map(x=>['zone:'+x.id,x]),['title',o.title]];const bad=[];
        if(z){for(const [n,q] of boxes){if(n==='zone:weaponInfo')continue;if(z.l<q.r&&z.r>q.l&&z.t<q.b&&z.b>q.t)bad.push(n)}for(const q of o.btn){if(z.l<q.r&&z.r>q.l&&z.t<q.b&&z.b>q.t)bad.push(q.id)}
        const wi=document.getElementById('weaponInfo').getBoundingClientRect();if(z.l<wi.right&&z.r>wi.left&&z.t<wi.bottom&&z.b>wi.top)bad.push('panel');}
        return {z,bad,pad:getComputedStyle(document.getElementById('wPad')).display,W:innerWidth,H:innerHeight}})()""")
      await pg.screenshot(path=f'{OUT}/guide_{w}.png')
      z=g['z']
      chk(z and not g['bad'] and z['l']>=0 and z['t']>=0 and z['r']<=g['W'] and z['b']<=g['H'] and g['pad']=='none',f'guide labels the weapon panel, no overlap {g["bad"]}')
      await pg.evaluate("window.__ashfall.tgClose()"); await pg.wait_for_timeout(300)
      chk(not errs,f'no pageerror {errs[:3]}')
      await ctx.close()
    await b.close()
  print('ALL PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
asyncio.run(main())
