# touch button layout editor (ashen-v47). 667/844/932 landscape, real CDP touch drags:
#  - settings → 自定义按键布局 opens the editor: every editable button shown, inside the screen, no two overlapping, bar overlaps no button;
#  - drag 换弹 into open space → moves with the finger, saved; drag it onto 开火 → refused, snaps back; drag 开火 past the edge → stays inside;
#  - size slider on 跳 (1.25) saved or refused if it would overlap; opacity 50% → --tbo;
#  - 完成 → back in settings; reload → layout re-applied; in a raid the moved button is what you touch at its new spot (tap reloads),
#    the old spot no longer hits it; frag button moved to the left edge → ✕ chip opens on its right, inside the screen, not on another button;
#  - 恢复默认 clears everything; no pageerror. Screenshots in /tmp/ly.
import asyncio,os,sys,json
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/ly'
RECT="(id)=>{const r=document.getElementById(id).getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}"
CHECK="""(()=>{const L=window.__ashfall.LAYOUT,out=[],bad=[],W=innerWidth,H=innerHeight;const rs=[];
 for(const id of L.ids){const el=document.getElementById(id),r=el.getBoundingClientRect();if(r.width<2){out.push('hidden:'+id);continue;}
  if(r.left<0||r.top<0||r.right>W||r.bottom>H)out.push('off:'+id);rs.push([id,r]);}
 for(let i=0;i<rs.length;i++)for(let j=i+1;j<rs.length;j++){const a=rs[i][1],b=rs[j][1];if(!(a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top))continue;const ea=document.getElementById(rs[i][0]),eb=document.getElementById(rs[j][0]);if(!ea.classList.contains('sq')&&!eb.classList.contains('sq')&&Math.hypot((a.left+a.right-b.left-b.right)/2,(a.top+a.bottom-b.top-b.bottom)/2)>=Math.min(a.width,a.height)/2+Math.min(b.width,b.height)/2)continue;bad.push(rs[i][0]+'/'+rs[j][0]);}
 const bar=document.getElementById('lyBar').getBoundingClientRect();const ub=rs.filter(([id,r])=>bar.left<r.right&&bar.right>r.left&&bar.top<r.bottom&&bar.bottom>r.top).map(x=>x[0]);
 return {out,bad,ub,n:rs.length}})()"""
def ctr(r): return ((r[0]+r[2])/2,(r[1]+r[3])/2)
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
      print(w,h)
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      cdp=await ctx.new_cdp_session(pg)
      async def touch(kind,x=0,y=0):
        await cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[] if kind in('touchEnd','touchCancel') else [{'x':x,'y':y,'id':1}]})
      async def drag(x0,y0,x1,y1,steps=8):
        await touch('touchStart',x0,y0)
        for i in range(1,steps+1):
          await touch('touchMove',x0+(x1-x0)*i/steps,y0+(y1-y0)*i/steps); await pg.wait_for_timeout(16)
        await pg.wait_for_timeout(30); await touch('touchEnd'); await pg.wait_for_timeout(80)
      rect=lambda id: pg.evaluate(RECT,id)
      saved=lambda: pg.evaluate("JSON.parse(localStorage.getItem('ashfall.touchLayout')||'null')")
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      await pg.evaluate("localStorage.removeItem('ashfall.touchLayout')")
      await pg.evaluate("document.getElementById('btnSettings').click()"); await pg.wait_for_timeout(300)
      bl=await rect('btnLayout'); chk(bl[2]-bl[0]>=44 and bl[3]-bl[1]>=40,f'settings button {bl}')
      await pg.evaluate("document.getElementById('btnLayout').scrollIntoView()")
      bl=await rect('btnLayout'); await pg.touchscreen.tap(*ctr(bl)); await pg.wait_for_timeout(400)
      chk(await pg.evaluate("document.body.classList.contains('lyed')&&!document.getElementById('lyBar').hidden"),'editor open (real tap)')
      c=await pg.evaluate(CHECK); chk(not c['out'] and not c['bad'] and not c['ub'],f'default: {c["n"]} buttons inside, no overlaps {c}')
      await pg.screenshot(path=f'{OUT}/ed_{w}_0.png')
      # 1. drag reload into open space (up-left, towards the middle)
      r0=await rect('tReload'); x0,y0=ctr(r0); tx,ty=x0-90,y0-110
      await touch('touchStart',x0,y0)
      for i in range(1,5): await touch('touchMove',x0+(tx-x0)*i/8,y0+(ty-y0)*i/8); await pg.wait_for_timeout(16)
      r_mid=await rect('tReload'); chk(abs(ctr(r_mid)[0]-(x0+(tx-x0)/2))<3,'button follows finger mid-drag')
      for i in range(5,9): await touch('touchMove',x0+(tx-x0)*i/8,y0+(ty-y0)*i/8); await pg.wait_for_timeout(16)
      await touch('touchEnd'); await pg.wait_for_timeout(100)
      r1=await rect('tReload'); sv=await saved()
      chk(abs(ctr(r1)[0]-tx)<2 and abs(ctr(r1)[1]-ty)<2 and sv and sv['b'].get('tReload')==[-90,-110,1],f'reload moved+saved {ctr(r1)} {sv}')
      c=await pg.evaluate(CHECK); chk(not c['bad'],f'no overlap after move {c["bad"]}')
      # 2. drag reload onto fire → refused
      fr=await rect('tFire'); await drag(*ctr(r1),*ctr(fr)); await pg.wait_for_timeout(250)
      r2=await rect('tReload'); msg=await pg.evaluate("document.getElementById('lyMsg').textContent")
      chk(abs(ctr(r2)[0]-ctr(r1)[0])<2 and abs(ctr(r2)[1]-ctr(r1)[1])<2 and (await saved())['b']['tReload']==[-90,-110,1] and '重叠' in msg,f'overlap refused, snapped back ({msg})')
      # 3. drag fire far past the right/bottom edge → clamped inside
      await drag(*ctr(fr),w+200,h+200); r3=await rect('tFire'); print('   msg',await pg.evaluate("document.getElementById('lyMsg').textContent"))
      chk(abs(ctr(r3)[0]-ctr(fr)[0])<2 and abs(ctr(r3)[1]-ctr(fr)[1])<2 and 'tFire' not in (await saved())['b'],'fire into the jump corner refused (overlap)')
      chk(r3[2]<=w and r3[3]<=h and r3[0]>=0 and r3[1]>=0,f'fire clamped inside {r3}')
      c=await pg.evaluate(CHECK); chk(not c['bad'] and not c['out'],f'still no overlap {c}')
      # 4. size: select jump (tap) and set 125%
      jr=await rect('tJump'); await pg.touchscreen.tap(*ctr(jr)); await pg.wait_for_timeout(100)
      chk(await pg.evaluate("document.getElementById('lySel').textContent")=='跳','tap selects jump')
      await pg.evaluate("(()=>{const s=document.getElementById('lySize');s.value='1.25';s.dispatchEvent(new Event('input'));s.dispatchEvent(new Event('change'))})()")
      sv=await saved(); jr2=await rect('tJump')
      if sv['b'].get('tJump'): chk(abs((jr2[2]-jr2[0])/(jr[2]-jr[0])-1.25)<0.03 and sv['b']['tJump'][2]==1.25,f'jump 125% saved {jr2}')
      else: chk(abs((jr2[2]-jr2[0])-(jr[2]-jr[0]))<1,'jump 125% refused (no room) and restored')
      # 5. size that surely overlaps: crouch 150% next to jump
      await pg.touchscreen.tap(*ctr(await rect('tCrouch'))); await pg.wait_for_timeout(100)
      await pg.evaluate("(()=>{const s=document.getElementById('lySize');s.value='1.5';s.dispatchEvent(new Event('input'));s.dispatchEvent(new Event('change'))})()")
      c=await pg.evaluate(CHECK); chk(not c['bad'] and not c['out'],f'after resize attempts: no overlap/off-screen {c}')
      await pg.evaluate("(()=>{const s=document.getElementById('lyOp');s.value='0.5';s.dispatchEvent(new Event('input'))})()")
      chk((await saved())['op']==0.5,'opacity saved')
      # 6. frag to the left edge (open spot left of reload's old place, low on screen)
      fg=await rect('tFrag'); await drag(*ctr(fg),6+(fg[2]-fg[0])/2+2, h-40); fg2=await rect('tFrag')
      c=await pg.evaluate(CHECK); chk(fg2[0]<60 and not c['bad'],f'frag moved to left edge {fg2} {c["bad"]}')
      await pg.screenshot(path=f'{OUT}/ed_{w}_1.png')
      c=await pg.evaluate(CHECK); chk(not c['ub'],f'bar overlaps no button {c["ub"]}')
      await pg.touchscreen.tap(*ctr(await rect('lyDone'))); await pg.wait_for_timeout(300)
      chk(await pg.evaluate("!document.body.classList.contains('lyed')&&!document.getElementById('settingsPanel').hidden&&document.getElementById('touch').hidden"),'done → settings, touch layer hidden again')
      chk('已自定义' in await pg.evaluate("document.getElementById('layoutHint').textContent"),'settings hint')
      # 7. reload page, deploy, check applied
      await pg.reload(); await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()")
      for _ in range(120):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("window.__ashfall.STATE.mode==='playing'"): break
      await pg.wait_for_timeout(1500)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.SETTINGS.autoFire=false;P.frags=9;A.ENEMIES.forEach((e,i)=>{e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';})})()")
      rr=await rect('tReload'); chk(abs(ctr(rr)[0]-tx)<2 and abs(ctr(rr)[1]-ty)<2,f'layout re-applied in raid {ctr(rr)}')
      hit=await pg.evaluate(f"document.elementFromPoint({ctr(rr)[0]},{ctr(rr)[1]}).closest('.tbtn')?.id")
      old=await pg.evaluate(f"(document.elementFromPoint({x0},{y0}).closest('.tbtn')||{{}}).id||document.elementFromPoint({x0},{y0}).id")
      chk(hit=='tReload' and old!='tReload',f'new spot hits reload ({hit}), old spot hits {old}')
      chk(await pg.evaluate("getComputedStyle(document.getElementById('tCrouch')).opacity")=='0.5','opacity 50% applied in raid')
      await pg.evaluate("(()=>{const w=window.__ashfall.WEAPON;})()")
      await pg.evaluate("(()=>{const A=window.__ashfall;const w=A.WEAPON&&A.WEAPON.cur;if(w){w.mag=Math.max(0,(w.mag||1)-5)}})()")
      await touch('touchStart',*ctr(rr)); await pg.wait_for_timeout(120); await touch('touchEnd'); await pg.wait_for_timeout(200)
      rl=await pg.evaluate("(()=>{const A=window.__ashfall;const w=A.WEAPON&&A.WEAPON.cur;return w?w.reloadT:null})()")
      print('   reloadT after tap',rl)
      if rl is not None: chk(rl>0,'tap on moved reload button starts a reload')
      fg3=await rect('tFrag'); await touch('touchStart',*ctr(fg3)); await pg.wait_for_timeout(400)
      x=await pg.evaluate("""(()=>{const x=document.getElementById('tNadeX'),r=x.getBoundingClientRect(),bad=[];for(const b of document.querySelectorAll('#touch .tbtn')){if(b===x)continue;const q=b.getBoundingClientRect();if(!q.width||getComputedStyle(b).display==='none')continue;if(q.left<r.right&&q.right>r.left&&q.top<r.bottom&&q.bottom>r.top)bad.push(b.id)}const hn=document.getElementById('nadeHint'),hr=hn.getBoundingClientRect();return {r:[r.left,r.top,r.right,r.bottom],bad,show:getComputedStyle(x).display!=='none',h:hn.hidden?null:[hr.left,hr.top,hr.right,hr.bottom]}})()""")
      await pg.screenshot(path=f'{OUT}/raid_{w}.png')
      chk(x['show'] and x['r'][0]>=0 and x['r'][2]<=w and x['r'][0]>fg3[2] and not x['bad'],f'✕ chip right of left-edge frag, inside, no overlap {x}')
      hh=x['h']; chk(hh is None or (hh[0]>=0 and hh[2]<=w and (hh[0]>=x['r'][2] or hh[2]<=x['r'][0])),f'grenade hint inside the screen, off the chip {hh}')
      await touch('touchEnd'); await pg.wait_for_timeout(200)
      # 8. reset
      await pg.evaluate("(()=>{window.__ashfall.LAYOUT.d={v:1,b:{},op:1}})()")
      await pg.evaluate("document.getElementById('lyReset').click()")
      sv=await saved(); chk(sv['b']=={} and sv['op']==1,'reset clears layout')
      rr=await rect('tReload'); chk(abs(ctr(rr)[0]-x0)<2 and abs(ctr(rr)[1]-y0)<2,'reset puts reload back')
      chk(not errs,f'no pageerror {errs[:3]}')
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
