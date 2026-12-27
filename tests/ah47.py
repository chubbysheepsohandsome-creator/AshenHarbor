# ah47: laser on/off (v71). 667/844/932 harbour:
#  A. K7 + laser: red 激光 chip in the weapon panel (left of the gun name), inside #wPad, not covering other buttons; dot on.
#  B. real touch tap on the chip → SETTINGS.laser false, chip .off, dot/beam gone, hip spread back to raw; tap again → on.
#  C. tap on the ammo/mode part still cycles fire mode, tap on a slot chip still equips (chip does not steal those taps).
#  D. reload page → off state remembered; keyboard L toggles; gun without laser → no chip, L says 未装. No pageerror.
import asyncio,os
from playwright.async_api import async_playwright
URL=os.environ.get('AH','http://localhost:8765/index.html')
OUT='/tmp/ah47';os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SETLASER="""(on)=>{const A=__ashfall,G=A.getGear();G.att=G.att||{};G.att[G.primary]=Object.assign({},G.att[G.primary]||{},{grip:on?'laser':'none'});
 A.saveGear(G);A.applyLoadout();A.equip(0,true);const w=A.WEAPON.cur;return {laser:!!w.def.laser,hip:w.def.hip,raw:w.def.hipRaw||null}}"""
ST="""(()=>{const A=__ashfall,L=A.LASER,m=L.mesh,lz=document.querySelector('#wName .lz');const r=lz&&lz.getBoundingClientRect();
 return {set:A.SETTINGS.laser,on:L.on,dot:!!(m&&m.dot.visible),chip:!!lz,off:!!(lz&&lz.classList.contains('off')),r:r?[r.left,r.top,r.width,r.height]:null,
 hip:A.hipOf(A.WEAPON.cur.def),mode:A.WEAPON.cur.mode,idx:A.WEAPON.idx,last:A.WPAD.last&&A.WPAD.last.kind,pad:!document.getElementById('wPad').hidden}})()"""
async def start(pg):
  await pg.goto(URL);await pg.wait_for_timeout(6000)
  await pg.evaluate("__ashfall.WX.force=false;document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(6000)
  await pg.evaluate("(()=>{const A=__ashfall;A.PLAYER.hp=A.PLAYER.maxHp=1e6;A.ENEMIES.forEach((e,i)=>{e.pos.set(e.pos.x>0?150+i*3:-150-i*3,0,e.pos.z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.perceT=1e9});A.PLAYER.pitch=-0.15})()")
async def main():
  bad=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for name,w,h in [('667',667,375),('844',844,390),('932',932,430)]:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await start(pg)
      r=await pg.evaluate(SETLASER,True);await pg.wait_for_timeout(1500)
      s=await pg.evaluate(ST);print(name,'A',r,s)
      if not (r['laser'] and s['chip'] and not s['off'] and s['on'] and s['pad'] and s['set']!=False): bad.append((name,'A',s))
      # chip must not sit under another button
      ov=await pg.evaluate("""(()=>{const q=document.querySelector('#wName .lz').getBoundingClientRect();const o=[];document.querySelectorAll('#touch .tbtn,#touch button,#hud button').forEach(b=>{if(b.offsetParent===null)return;const r=b.getBoundingClientRect();if(r.width<2)return;if(r.left<q.right&&r.right>q.left&&r.top<q.bottom&&r.bottom>q.top)o.push(b.id)});return o})()""")
      if ov: bad.append((name,'overlap',ov))
      await pg.screenshot(path=f'{OUT}/{name}_on.png')
      cx=s['r'][0]+s['r'][2]/2;cy=s['r'][1]+s['r'][3]/2
      await pg.touchscreen.tap(cx,cy);await pg.wait_for_timeout(900)
      s2=await pg.evaluate(ST);print(name,'B off',s2)
      if not (s2['set']==False and s2['off'] and not s2['on'] and not s2['dot'] and abs(s2['hip']-r['raw'])<1e-9 and s2['last']=='laser' and s2['mode']==s['mode']): bad.append((name,'B off',s2))
      await pg.wait_for_timeout(500);await pg.screenshot(path=f'{OUT}/{name}_off.png')
      # tap slightly outside the chip (slop) turns it back on
      await pg.touchscreen.tap(cx,s2['r'][1]-6);await pg.wait_for_timeout(1500)
      s3=await pg.evaluate(ST);print(name,'B on',s3)
      if not (s3['set']==True and not s3['off'] and s3['on'] and abs(s3['hip']-r['hip'])<1e-9): bad.append((name,'B on',s3))
      # C: ammo tap → mode cycles, laser untouched
      bb=await pg.locator('#wAmmo').bounding_box();await pg.touchscreen.tap(bb['x']+bb['width']*0.7,bb['y']+bb['height']/2);await pg.wait_for_timeout(900)
      s4=await pg.evaluate(ST);print(name,'C mode',s4['mode'],s4['last'],s4['set'])
      if not (s4['last']=='mode' and s4['mode']!=s3['mode'] and s4['set']==True): bad.append((name,'C mode',s4))
      chips=await pg.locator('#wSlots span').all();bb=await chips[1].bounding_box();await pg.touchscreen.tap(bb['x']+bb['width']/2,bb['y']+bb['height']/2);await pg.wait_for_timeout(1500)
      s5=await pg.evaluate(ST);print(name,'C slot',s5['idx'],s5['chip'],s5['on'])
      if not (s5['idx']==1 and not s5['chip'] and not s5['on']): bad.append((name,'C slot',s5))
      t=await pg.evaluate("(()=>{const A=__ashfall;const ok=A.laserToggle();return [ok,document.getElementById('modeTag').textContent,A.SETTINGS.laser]})()")
      if t[0] or '未装' not in t[1] or t[2]!=True: bad.append((name,'no-laser toggle',t))
      if name=='844':
        await pg.evaluate("__ashfall.equip(0,true)");await pg.wait_for_timeout(800)
        await pg.keyboard.press('KeyL');await pg.wait_for_timeout(600)
        k=await pg.evaluate(ST);print(name,'D key',k['set'],k['off'])
        if not (k['set']==False and k['off']): bad.append((name,'D key',k))
        await start(pg);await pg.evaluate(SETLASER,True);await pg.wait_for_timeout(1500)
        k2=await pg.evaluate(ST);print(name,'D reload',k2)
        if not (k2['set']==False and k2['off'] and not k2['on']): bad.append((name,'D reload',k2))
        await pg.evaluate("__ashfall.laserToggle()")
      print(name,'errs',errs[:3])
      if errs: bad.append((name,'pageerror',errs[:3]))
      await ctx.close()
    await b.close()
  print('BAD',bad) if bad else print('PASS')
asyncio.run(main())
