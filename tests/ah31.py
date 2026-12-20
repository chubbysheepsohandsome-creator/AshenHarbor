# v55 smoke: contractors pop smoke to cover a fall-back or a first-aid. On 3 phone sizes: a cloud swells, renders as ONE
# extra draw call (0 once gone), blocks sight (smokeBlocks/sightClear; AI perception loses the player behind it, regains it
# after), a thrown canister is not a frag (no grenade warning, nobody dodges it), camera inside → veil, cleared on reset; no pageerror.
import asyncio,sys,os,json
from playwright.async_api import async_playwright
U=os.environ.get('AH','http://localhost:8765/index.html')
async def main():
  fails=0
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for W,H in [(667,375),(844,390),(932,430)]:
      ctx=await b.new_context(viewport={'width':W,'height':H},device_scale_factor=2,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
      await pg.goto(U);await pg.wait_for_timeout(5000)
      await pg.evaluate("document.getElementById('btnDeploy').click()")
      await pg.wait_for_function("__ashfall.STATE.mode==='playing'",timeout=40000);await pg.wait_for_timeout(1500)
      # keep enemies away and calm so the test is deterministic
      await pg.evaluate("for(const e of __ashfall.ENEMIES){e.pos.set(e.pos.x+400,e.pos.y,e.pos.z+400);e.root&&e.root.position.copy(e.pos);}")
      calls0=await pg.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(__ashfall.renderer.info.render.calls))))")
      # a cloud 11 m ahead
      r=json.loads(await pg.evaluate("""(()=>{const A=__ashfall,P=A.PLAYER,c=A.camera.position;let fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw);
        for(let i=0;i<24;i++){const y=P.yaw+i*Math.PI/12,gx=-Math.sin(y),gz=-Math.cos(y);if(A.sightClear(c.x,c.y,c.z,c.x+gx*23,P.pos.y+1.0,c.z+gz*23)&&A.sightClear(c.x,c.y,c.z,c.x+gx*23,P.pos.y+1.6,c.z+gz*23)){fx=gx;fz=gz;P.yaw=y;break;}}
        window.__F=[fx,fz];const T=A.THREE;const p=new T.Vector3(c.x+fx*11,P.pos.y,c.z+fz*11);A.popSmoke(p);
        const far=[c.x+fx*22,c.y,c.z+fz*22], side=[c.x+fx*11-fz*14,c.y,c.z+fz*11+fx*14];
        window.__T={far,side};return JSON.stringify({n:A.SMOKE.C.length,early:A.smokeBlocks(c.x,c.y,c.z,...far)})})()"""))
      t0=await pg.evaluate("__ashfall.TIME");await pg.wait_for_function(f"__ashfall.TIME>{t0}+3.6",timeout=60000)
      await pg.screenshot(path=f'/tmp/ah31_{W}_cloud.png')
      r2=json.loads(await pg.evaluate("""new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>{const A=__ashfall,c=A.camera.position,T=window.__T;
        res(JSON.stringify({calls:A.renderer.info.render.calls,r:+A.SMOKE.C[0].r.toFixed(2),k:+A.SMOKE.C[0].k.toFixed(2),vis:A.SMOKE.im.visible,
          far:A.smokeBlocks(c.x,c.y,c.z,...T.far),side:A.smokeBlocks(c.x,c.y,c.z,...T.side),veil:A.SMOKE.veil}))})))"""))
      # AI: one contractor 22 m ahead facing us, in combat; behind the cloud he must not see us
      ai=json.loads(await pg.evaluate("""new Promise(res=>{const A=__ashfall,P=A.PLAYER,c=A.camera.position,[fx,fz]=window.__F;const e=A.ENEMIES.find(x=>!x.dead&&!x.boss&&!x.guard);
        const hold=()=>{e.pos.set(c.x+fx*22,P.pos.y,c.z+fz*22);e.vel.set(0,0,0);e.yaw=e.yawT=Math.atan2(fx,fz);e.state='combat';e.root&&e.root.position.copy(e.pos);};
        let n=0,seen=0;const iv=setInterval(()=>{hold();if(e.canSee)seen++;if(++n>=12){clearInterval(iv);const blocked=seen;
          const A2=A.SMOKE.C.splice(0);let n2=0,seen2=0;const iv2=setInterval(()=>{hold();if(e.canSee)seen2++;if(++n2>=12){clearInterval(iv2);A.SMOKE.C.push(...A2);
            e.pos.set(e.pos.x+400,e.pos.y,e.pos.z+400);e.state='patrol';res(JSON.stringify({blocked,clear:seen2,los:A.sightClear(c.x,c.y,c.z,c.x+fx*22,c.y,c.z+fz*22)}))}},100)}},100)})"""))
      # camera inside the cloud
      await pg.evaluate("(()=>{const A=__ashfall,c=A.SMOKE.C[0],P=A.PLAYER;P.pos.x=c.x;P.pos.z=c.z;})()");await pg.wait_for_timeout(600)
      await pg.screenshot(path=f'/tmp/ah31_{W}_inside.png')
      ins=await pg.evaluate("JSON.stringify({veil:+__ashfall.SMOKE.veil.toFixed(2),op:document.getElementById('smokeVeil').style.opacity})");ins=json.loads(ins)
      # an enemy canister toward us: lands, pops, no grenade warning, no dodging
      th=json.loads(await pg.evaluate("""new Promise(res=>{const A=__ashfall;A.SMOKE.C.length=0;A.SMOKE.lastT=-99;const P=A.PLAYER,[fx,fz]=window.__F;
        const e=A.ENEMIES.find(x=>!x.dead&&!x.boss&&!x.guard);e.pos.set(P.pos.x+fx*20,P.pos.y,P.pos.z+fz*20);e.smokes=1;e.nades=0;e.state='combat';
        const ok=!!A.enemyThrowSmoke(e,P.pos.x,P.pos.z,'test');const kind=A.NADES.length?A.NADES[A.NADES.length-1].kind:'';let warn=false,dodge=false;
        const iv=setInterval(()=>{if(!document.getElementById('nadeWarn').hidden)warn=true;if(A.ENEMIES.some(x=>x.nade&&x.nade.kind==='smoke'))dodge=true;},50);
        const t0=A.TIME;const w=setInterval(()=>{if(A.TIME<t0+2.6)return;clearInterval(w);clearInterval(iv);e.pos.set(e.pos.x+400,e.pos.y,e.pos.z+400);res(JSON.stringify({ok,kind,warn,dodge,clouds:A.SMOKE.C.length,left:e.smokes,log:A.SMOKE.log.slice(-2)}))},50)})"""))
      # after it thins out: gone and 0 extra draw calls
      await pg.evaluate("for(const c of __ashfall.SMOKE.C)c.t=c.life-0.05");await pg.wait_for_timeout(500)
      calls1=await pg.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(JSON.stringify([__ashfall.renderer.info.render.calls,__ashfall.SMOKE.C.length,__ashfall.SMOKE.im.visible,__ashfall.SMOKE.veil])))))");calls1=json.loads(calls1)
      ok=(r['n']==1 and not r['early'] and r2['far'] and not r2['side'] and r2['r']>4 and r2['k']>0.9 and r2['vis']
          and ai['blocked']==0 and ai['clear']>0 and not ai['los'] and ins['veil']>0.5 and float(ins['op'])>0.4
          and th['ok'] and th['kind']=='smoke' and not th['warn'] and not th['dodge'] and th['clouds']==1 and th['left']==0
          and calls1[1]==0 and not calls1[2] and calls1[3]==0 and not errs)
      print(W,'calls',calls0,r2['calls'],calls1[0],r,r2,ai,ins,th)
      if errs: print('ERR',errs[:3])
      print(W,'PASS' if ok else 'FAIL'); fails+=0 if ok else 1
      await ctx.close()
    await b.close()
  print('ALL PASS' if not fails else f'{fails} FAIL'); sys.exit(1 if fails else 0)
asyncio.run(main())
