# gyro aiming (ashen-v51). 667/844/932 landscape:
#  A. settings: 陀螺仪瞄准 seg + slider present, inside the panel, no overlap with neighbouring fields; picking 始终 turns the listener on
#  B. in a raid, synthetic devicemotion: beta +30 deg/s for 0.5 s at screen angle 90 → view turns LEFT (yaw +) by ~ 0.5*30*1.5 deg;
#     gamma -20 at angle 90 → looks UP; angle 270 inverts; slider 2x doubles the turn
#  C. dead zone (0.5 deg/s) → no turn; mode 开镜时 without ADS → no turn, with ADS → turns (scaled by adsSens);
#     settings panel open (uiBlock) → no turn; 关闭 → listener removed, no turn; setting persisted. No pageerror.
import asyncio,os,sys,math
from playwright.async_api import async_playwright
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
SIZES=[(667,375),(844,390),(932,430)]
if len(sys.argv)>1: SIZES=[SIZES[int(sys.argv[1])]]
OUT='/tmp/gyro'
PARK="(()=>{const A=window.__ashfall,P=A.PLAYER;A.ENEMIES.forEach((e,i)=>{if(e.dead)return;e.pos.set(P.pos.x+500+i*4,P.pos.y,P.pos.z+500);e.root.position.copy(e.pos);e.state='patrol';e.tgt=null;e.cover=null;e.perceT=1e9;});})()"
# feed `n` motion events of rate (beta,gamma) at 16 ms intervals, one per animation frame; return yaw/pitch change
FEED="""async([b,g,n,ang])=>{const A=window.__ashfall,P=A.PLAYER;A.GYRO.angleOverride=ang;P.pitch=0;
 await new Promise(q=>requestAnimationFrame(()=>requestAnimationFrame(q)));
 const y0=P.yaw,p0=P.pitch;
 for(let i=0;i<n;i++){window.dispatchEvent(new DeviceMotionEvent('devicemotion',{rotationRate:{alpha:0,beta:b,gamma:g},interval:16}));
  if(i%2)await new Promise(q=>requestAnimationFrame(q));}
 await new Promise(q=>requestAnimationFrame(()=>requestAnimationFrame(q)));
 return {dy:P.yaw-y0,dp:P.pitch-p0,got:A.GYRO.got,ap:A.GYRO.applied,li:A.GYRO.listening,m:A.SETTINGS.gyro,tm:A.UI&&A.UI.panelOpen}}"""
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ok=True
    def chk(c,msg):
      nonlocal ok
      if not c: ok=False;print('  FAIL',msg)
    for w,h in SIZES:
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent=UA)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(5000)
      # A: settings
      await pg.evaluate("document.getElementById('btnSettings').click()");await pg.wait_for_timeout(400)
      await pg.evaluate("document.getElementById('gySeg').scrollIntoView({block:'center'})");await pg.wait_for_timeout(200)
      await pg.screenshot(path=f'{OUT}/{w}_A_off.png')
      await pg.tap('#gySeg button[data-v="on"]');await pg.wait_for_timeout(700)
      await pg.screenshot(path=f'{OUT}/{w}_A_on.png')
      r=await pg.evaluate("""()=>{const A=window.__ashfall,f=document.getElementById('gySeg').closest('.field'),R=f.getBoundingClientRect(),pan=document.getElementById('settingsPanel').firstElementChild.getBoundingClientRect();
        const sib=[...f.parentElement.children].filter(x=>x!==f).map(x=>x.getBoundingClientRect());
        const ov=sib.filter(o=>o.left<R.right-1&&o.right>R.left+1&&o.top<R.bottom-1&&o.bottom>R.top+1).length;
        const bt=[...document.querySelectorAll('#gySeg button')].map(x=>x.getBoundingClientRect()).map(q=>[q.width|0,q.height|0]);
        const sl=document.getElementById('sGyro').getBoundingClientRect();
        return {ov,inside:R.left>=pan.left-1&&R.right<=pan.right+1,bt,sl:[sl.width|0,sl.height|0],mode:A.SETTINGS.gyro,listen:A.GYRO.listening,perm:A.GYRO.perm,hint:document.getElementById('gyHint').textContent}}""")
      print(w,h,'A',r)
      chk(r['ov']==0 and r['inside'],'settings field overlaps / outside')
      chk(all(x[1]>=30 for x in r['bt']),'seg buttons too small')
      chk(r['mode']=='on' and r['listen'] and r['perm']=='granted','listener not on')
      await pg.evaluate("document.getElementById('settingsClose').click()")
      await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(8000)
      await pg.evaluate("(()=>{const A=window.__ashfall,P=A.PLAYER;P.hp=P.maxHp=1e6;A.SETTINGS.autoFire=false;A.SETTINGS.aimAssist=false;})()")
      await pg.evaluate(PARK); await pg.wait_for_timeout(300)
      # B
      exp=0.5*30*1.5*math.pi/180
      r=await pg.evaluate(FEED,[30,0,32,90]); print(' B yaw',r,'exp',round(exp,3))
      chk(abs(r['dy']-exp)<exp*0.15 and abs(r['dp'])<0.01,'beta at 90 → yaw left')
      await pg.screenshot(path=f'{OUT}/{w}_B_turn.png')
      r=await pg.evaluate(FEED,[0,-20,32,90]); print(' B pitch',r)
      chk(r['dp']>0.2 and abs(r['dy'])<0.01,'gamma -20 at 90 → look up')
      r=await pg.evaluate(FEED,[30,-20,32,270]); print(' B 270',r)
      chk(r['dy']<-0.3 and r['dp']<-0.2,'270 inverts')
      await pg.evaluate("window.__ashfall.SETTINGS.gyroSens=2")
      r=await pg.evaluate(FEED,[30,0,32,90]); print(' B 2x',r); chk(abs(r['dy']-2*exp)<exp*0.3,'sens 2x')
      await pg.evaluate("window.__ashfall.SETTINGS.gyroSens=1")
      # C
      r=await pg.evaluate(FEED,[0.5,0.5,32,90]); print(' C dead',r); chk(abs(r['dy'])<1e-6 and abs(r['dp'])<1e-6,'dead zone')
      await pg.evaluate("window.__ashfall.SETTINGS.gyro='ads'")
      r=await pg.evaluate(FEED,[30,0,32,90]); print(' C ads no-ads',r); chk(abs(r['dy'])<1e-6,'ads mode turned without ADS')
      await pg.evaluate("(()=>{const A=window.__ashfall;A.INPUT.tAds=true})()"); await pg.wait_for_timeout(900)
      at=await pg.evaluate("window.__ashfall.WEAPON.adsT")
      r=await pg.evaluate(FEED,[30,0,32,90]); print(' C ads on',r,'adsT',at); chk(at>0.5 and r['dy']>exp*0.2,'ads mode did not turn while ADS')
      await pg.screenshot(path=f'{OUT}/{w}_C_ads.png')
      await pg.evaluate("(()=>{const A=window.__ashfall;A.INPUT.tAds=false;A.SETTINGS.gyro='on'})()"); await pg.wait_for_timeout(600)
      await pg.evaluate("window.__ashfall.pause()"); await pg.wait_for_timeout(200)
      await pg.evaluate("document.getElementById('btnSettings2').click()"); await pg.wait_for_timeout(300)
      r=await pg.evaluate(FEED,[30,0,32,90]); print(' C paused',r); chk(abs(r['dy'])<1e-6,'turned while paused')
      await pg.screenshot(path=f'{OUT}/{w}_C_pausesettings.png')
      await pg.evaluate("document.getElementById('settingsClose').click()"); await pg.evaluate("window.__ashfall.resume()"); await pg.wait_for_timeout(400)
      r=await pg.evaluate("(async()=>{const A=window.__ashfall,P=A.PLAYER;const y0=P.yaw;await new Promise(q=>requestAnimationFrame(()=>requestAnimationFrame(q)));return P.yaw-y0})()")
      print(' C resume jump',r); chk(abs(r)<1e-6,'view jumped on resume')
      r=await pg.evaluate(FEED,[30,0,32,90]); print(' C after resume',r); chk(r['dy']>exp*0.8,'gyro dead after resume')
      await pg.evaluate("window.__ashfall.pause()"); await pg.evaluate("document.getElementById('btnSettings2').click()"); await pg.wait_for_timeout(300)
      await pg.tap('#gySeg button[data-v="off"]'); await pg.wait_for_timeout(300)
      await pg.evaluate("document.getElementById('settingsClose').click()"); await pg.wait_for_timeout(300)
      await pg.evaluate("window.__ashfall.resume()"); await pg.wait_for_timeout(500)
      r=await pg.evaluate(FEED,[30,0,32,90]); l=await pg.evaluate("window.__ashfall.GYRO.listening"); print(' C off',r,l)
      chk(abs(r['dy'])<1e-6 and not l,'off still turns / listening')
      r=await pg.evaluate("""async()=>{const A=window.__ashfall,P=A.PLAYER;A.SETTINGS.aimAssist=true;A.INPUT.tAds=false;
        const e=A.ENEMIES.find(x=>!x.dead&&!x.puppet);if(!e)return null;
        for(let k=0;k<60;k++){const a=P.yaw+(k%2?1:-1)*Math.floor((k+1)/2)*0.2,gx=-Math.sin(a),gz=-Math.cos(a),d=12,x=P.pos.x+gx*d,z=P.pos.z+gz*d,y=A.groundAt(x,z,P.pos.y+1.5);
          if(Math.abs(y-P.pos.y)>0.3||A.raycast(P.pos.x,P.pos.y+1.4,P.pos.z,gx,0.0,gz,d+2)!==Infinity)continue;
          e.pos.set(x,y,z);e.root.position.copy(e.pos);e.vel.set(0,0,0);e.state='patrol';e.tgt=null;e.perceT=1e9;P.yaw=a+0.07;P.pitch=0.02;
          await new Promise(q=>setTimeout(q,400));const err0=Math.abs(P.yaw-a);A.INPUT.tAds=true;await new Promise(q=>setTimeout(q,500));
          const r={t:!!A.AIM.t,err0,err1:Math.abs(P.yaw-a)};A.INPUT.tAds=false;return r}return null}""")
      print(' aim assist',r); chk(r and r['t'] and r['err1']<r['err0']*0.6,'aim assist does not pull on ADS')
      print(' errs',errs[:3]); chk(not errs,'pageerror')
      await ctx.close()
    await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
