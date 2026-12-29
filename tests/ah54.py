# fewer static draw calls (ashen-v78). Light map materials (lamps, glass, cables, trim steel, brick, plaster…, under
# MSTAT.one (9000) triangles over the whole map) are merged into one mesh per material instead of one per 64 m tile.
# Harbour + desert, 667/844/932 landscape, compared with ?mo=0 (old per-tile merge) in the same browser:
#  - MSTAT.whole lists the merged materials (non-empty), ?mo=0 lists none;
#  - same 8 positions x 4 headings, dry weather: average draw calls >= 15% lower, max calls lower, average triangles <= +15%;
#  - 240 fixed bullet rays (bulletcast, the same function every shot uses) hit at the same distances (±1 mm) and the same
#    surface kind as the old merge, i.e. hit detection is unchanged;
#  - deploy tapped while still loading does nothing (no pageerror); no pageerror anywhere.
import asyncio, json, sys
from playwright.async_api import async_playwright
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
BASE = 'http://localhost:8765/index.html'
MEASURE = r"""(async()=>{const A=__ashfall,P=A.PLAYER,r=A.renderer,H=window.__hit;P.hp=P.maxHp=1e6;A.WX.force=0;A.wxSet(1);
for(const e of A.ENEMIES){e.pos.set(900,0,900);e.root.position.copy(e.pos);}
const pts=[[-112,108],[-114,-48],[102,-114],[-60,112],[0,0],[40,40],[-40,-80],[60,-30]];
const wait=()=>new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(res)))));
let C=0,T=0,n=0,mx=0;for(const [x,z] of pts)for(let h=0;h<4;h++){P.pos.x=x;P.pos.z=z;P.yaw=h*Math.PI/2+0.3;await wait();const i=r.info.render;C+=i.calls;T+=i.triangles;n++;mx=Math.max(mx,i.calls);}
const rays=[];for(let k=0;k<240;k++){const [x,z]=pts[k%8];const a=k*2.399,el=((k*37)%11-6)*0.03;const dx=Math.sin(a)*Math.cos(el),dz=Math.cos(a)*Math.cos(el),dy=Math.sin(el);
 const t=H.bulletcast(x,1.5,z,dx,dy,dz,150);const c=H.HIT&&H.HIT.c;rays.push([t===Infinity?-1:Math.round(t*1000),c&&c.kind?c.kind:(t===Infinity?'none':'mesh')]);}
return JSON.stringify({calls:C/n,max:mx,tris:T/n,whole:A.MSTAT.whole,rays})})()"""
async def run(b, q, w, h, early=False):
    ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
    await pg.goto(BASE + q)
    if early:
        await pg.wait_for_timeout(300)
        await pg.evaluate("document.getElementById('btnDeploy').click()")
    await pg.wait_for_function("window.__ashfall&&__ashfall.STATE.mode==='menu'", timeout=60000)
    await pg.wait_for_timeout(500)
    await pg.evaluate("document.getElementById('btnDeploy').click()"); await pg.wait_for_timeout(5000)
    d = json.loads(await pg.evaluate(MEASURE))
    if early or (w == 844 and 'mo=0' not in q):
        await pg.screenshot(path=f'/tmp/ah54_{w}_{"d" if "desert" in q else "h"}.png')
    await ctx.close()
    return d, errs
async def main():
    ok = True
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        for m in ['harbor', 'desert']:
            for (w, h) in [(667, 375), (844, 390), (932, 430)]:
                old, e0 = await run(b, f'?map={m}&mo=0', w, h)
                print(m, w, 'old', round(old['calls'], 1), old['max'], int(old['tris']), 'whole', old['whole'], e0)
                if old['whole'] or e0: print('  FAIL old'); ok = False
                new, e1 = await run(b, f'?map={m}', w, h, early=(w == 667))
                dc = 1 - new['calls'] / old['calls']; dt = new['tris'] / old['tris'] - 1
                bad = [(i, a, c) for i, (a, c) in enumerate(zip(old['rays'], new['rays'])) if abs(a[0] - c[0]) > 1 or a[1] != c[1]]
                print(m, w, 'calls', round(new['calls'], 1), f'(-{dc*100:.1f}%)', 'max', new['max'], 'tris', int(new['tris']), f'({dt*100:+.1f}%)', 'whole', len(new['whole']), 'ray mismatches', len(bad), bad[:3], e1)
                hits = sum(1 for r in new['rays'] if r[0] >= 0)
                if not new['whole'] or dc < 0.15 or new['max'] >= old['max'] or dt > 0.15 or bad or e1 or hits < 60:
                    print('  FAIL', m, w, 'hits', hits); ok = False
        await b.close()
    print('PASS' if ok else 'FAIL')
asyncio.run(main())
