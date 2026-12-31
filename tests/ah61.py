# static sun shadows on 'low' quality (ashen-v85, SSHAD). Harbour + desert, 667/844/932 landscape, phone UA (low is
# the phone default), compared with ?ssh=0 (v84: no shadows on low) in the same browser:
#  - low: shadow map on, BasicShadowMap with the 2x2 bilinear patch, autoUpdate off; ?ssh=0: shadow map off;
#  - standing still for 40 frames: no shadow pass at all; moving 25 m: exactly one more bake; moving 5 m: none;
#  - after a bake every soldier mesh that cast a shadow before still casts one (the temporary caster switch-off is undone);
#  - dry weather, same 8 positions x 4 headings: average draw calls within +3% of ?ssh=0, frames not more than 20% slower
#    (swiftshader);
#  - a ground spot whose sun ray is blocked by a building (open sky overhead) is >= 15% darker than with ?ssh=0, and a
#    spot in open sun is unchanged (within 6%);
#  - switching to medium and back to low in settings works (PCFSoft <-> Basic), no pageerror anywhere.
import asyncio, json, sys
from playwright.async_api import async_playwright
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
BASE = 'http://localhost:8765/index.html'
MEASURE = r"""(async()=>{const A=__ashfall,P=A.PLAYER,r=A.renderer,T=A.THREE,S=A.SSHAD;P.hp=P.maxHp=1e6;A.WX.force=0;A.wxSet(1);
const wait=(k=4)=>new Promise(res=>{let i=0;const f=()=>{if(++i>=k)res();else requestAnimationFrame(f)};requestAnimationFrame(f)});
let passes=0;const sm=r.shadowMap,o=sm.render.bind(sm);sm.render=(...a)=>{if(sm.enabled&&(sm.autoUpdate||sm.needsUpdate))passes++;return o(...a)};
for(const e of A.ENEMIES){e.pos.set(900,0,900);e.root.position.copy(e.pos);}
const out={q:A.SETTINGS.quality,en:sm.enabled,type:sm.type,auto:sm.autoUpdate,baked:!!S.baked};
P.pos.x=0;P.pos.z=0;await wait(6);const p0=passes,n0=S.n;await wait(40);out.still=passes-p0;
const e0=A.ENEMIES[0];if(e0){e0.pos.set(28,A.groundAt?A.groundAt(28,3,5):0,3);e0.root.position.copy(e0.pos);}await wait(3);
const before=[];if(e0)e0.root.traverse(m=>{if(m.isMesh)before.push(m.castShadow)});
P.pos.x=25;await wait(4);const after=[];if(e0)e0.root.traverse(m=>{if(m.isMesh)after.push(m.castShadow)});out.move25=passes-p0;out.bakes25=S.n-n0;P.pos.x=30;await wait(4);out.move5=passes-p0;
out.soldierCast=[before.filter(Boolean).length,after.filter(Boolean).length,before.length===after.length&&before.every((v,i)=>v===after[i])];
if(e0){e0.pos.set(900,0,900);e0.root.position.copy(e0.pos);}out.pend=S.pend;
const pts=[[-112,108],[-114,-48],[102,-114],[-60,112],[0,0],[40,40],[-40,-80],[60,-30]];
let C=0,n=0,ms=0;for(const [x,z] of pts)for(let h=0;h<4;h++){P.pos.x=x;P.pos.z=z;P.yaw=h*Math.PI/2+0.3;await wait(4);
 const t0=performance.now();await wait(6);ms+=(performance.now()-t0)/6;C+=r.info.render.calls;n++;}
// a ground spot in a building's shadow and one in open sun (found by casting toward the sun), looked at straight down
let sun;A.scene.traverse(o=>{if(o.isDirectionalLight&&o.castShadow!==undefined&&o.intensity>2&&!sun)sun=o});
const sd=sun.position.clone().sub(sun.target.position).normalize(),H=window.__hit;
const occ=(x,z,m)=>{const y=A.groundAt(x,z,0.5)+0.06;return H.bulletcast(x,y,z,sd.x,sd.y,sd.z,m)};
const up=(x,z)=>{const y=A.groundAt(x,z,0.5)+0.06;return H.bulletcast(x,y,z,0,1,0,40)===Infinity};
let sh=null,li=null;for(let i=0;i<4000&&(!sh||!li);i++){const a=i*2.399,rr=6+i*0.03,x=Math.sin(a)*rr,z=Math.cos(a)*rr;if(Math.abs(A.groundAt(x,z,0.5))>0.3||!up(x,z))continue;
 if(!sh&&occ(x,z,22)<22&&[[0.8,0],[-0.8,0],[0,0.8],[0,-0.8]].every(([u,v])=>occ(x+u,z+v,22)<22&&up(x+u,z+v)))sh=[x,z];
 if(!li&&occ(x,z,80)===Infinity&&[[1.5,0],[-1.5,0],[0,1.5],[0,-1.5]].every(([u,v])=>occ(x+u,z+v,80)===Infinity))li=[x,z];}
const cv=document.createElement('canvas');cv.width=16;cv.height=16;const g=cv.getContext('2d',{willReadFrequently:true});
const look=async([x,z])=>{P.pos.x=x;P.pos.z=z+0.12;P.yaw=0;P.pitch=-1.5;await wait(8);const c=r.domElement,W=c.width,Hh=c.height;g.drawImage(c,W*0.42,Hh*0.36,W*0.1,Hh*0.12,0,0,16,16);const d=g.getImageData(0,0,16,16).data;let l=0;for(let i=0;i<d.length;i+=4)l+=0.2126*d[i]+0.7152*d[i+1]+0.0722*d[i+2];return l/(d.length/4)};
out.spots=[sh,li];out.lumShade=sh?await look(sh):-1;out.lumLit=li?await look(li):-1;P.pitch=0;
out.calls=C/n;out.ms=ms/n;return JSON.stringify(out)})()"""
SWITCH = r"""(async()=>{const A=__ashfall,r=A.renderer;const wait=()=>new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(res)));
const seg=document.getElementById('qualSeg');const t=[];const click=v=>seg.querySelector(`button[data-v="${v}"]`).click();
click('medium');await wait();await wait();t.push([r.shadowMap.type,r.shadowMap.enabled,!!A.SSHAD.baked]);click('low');await wait();await wait();t.push([r.shadowMap.type,r.shadowMap.enabled,!!A.SSHAD.baked]);return JSON.stringify(t)})()"""
async def run(b, q, w, h, shot=None):
    ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
    await pg.goto(BASE + q)
    await pg.wait_for_function("window.__ashfall&&__ashfall.STATE.mode==='menu'", timeout=60000)
    await pg.wait_for_timeout(500)
    await pg.evaluate("document.getElementById('btnDeploy').click()"); await pg.wait_for_timeout(5000)
    d = json.loads(await pg.evaluate(MEASURE))
    if shot:
        for i, (x, z, yaw) in enumerate(shot):
            await pg.evaluate(f"(()=>{{const P=__ashfall.PLAYER;P.pos.x={x};P.pos.z={z};P.yaw={yaw};}})()"); await pg.wait_for_timeout(700)
            await pg.screenshot(path=f'/tmp/ah61_{w}_{"d" if "desert" in q else "h"}_{"old" if "ssh=0" in q else "new"}_{i}.png')
    sw = None
    if 'ssh=0' not in q and w == 844:
        await pg.evaluate("__ashfall.pause&&__ashfall.pause()")
        sw = json.loads(await pg.evaluate(SWITCH))
    await ctx.close()
    return d, errs, sw
async def main():
    ok = True
    shots = {'harbor': [(-40, -80, 0.3), (40, 40, 2.0)], 'desert': [(0, 0, 0.3), (60, -30, 3.5)]}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        for m in ['harbor', 'desert']:
            for (w, h) in [(667, 375), (844, 390), (932, 430)] if not __import__('os').environ.get('ONLY') else [(844, 390)]:
                sh = shots[m] if w == 844 else None
                old, e0, _ = await run(b, f'?map={m}&ssh=0', w, h, sh)
                new, e1, sw = await run(b, f'?map={m}', w, h, sh)
                print(m, w, 'old', {k: old[k] for k in ['q', 'en', 'baked', 'still', 'calls', 'spots', 'lumShade', 'lumLit', 'ms']}, e0)
                print(m, w, 'new', new, e1, 'switch', sw)
                f = []
                if old['en'] or old['baked'] or e0: f.append('old state')
                if new['q'] != 'low' or not new['en'] or new['type'] != 0 or new['auto'] or not new['baked']: f.append('new state')
                if new['still'] != 0 or new['bakes25'] != 1 or new['move25'] != 1 or new['move5'] != 1: f.append('bake count')
                if not new['soldierCast'][2] or new['soldierCast'][0] < 3 or new['pend']: f.append('casters not restored')
                if new['calls'] > old['calls'] * 1.03: f.append('calls')
                if new['ms'] > old['ms'] * 1.2: f.append('slower')
                if not new['spots'][0] or not new['spots'][1] or new['spots'] != old['spots']: f.append('spots')
                elif new['lumShade'] > old['lumShade'] * 0.85: f.append('shade not darker')
                elif abs(new['lumLit'] / old['lumLit'] - 1) > 0.06: f.append('lit spot changed')
                if sw is not None and sw != [[2, True, False], [0, True, True]]: f.append('switch')
                if e1: f.append('pageerror')
                if f: print('  FAIL', f); ok = False
        await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
