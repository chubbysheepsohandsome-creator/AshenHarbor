import asyncio,sys
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    ctx=await b.new_context(viewport={'width':844,'height':390},device_scale_factor=3,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('**/*', lambda r: r.abort() if not r.request.url.startswith('http://localhost') and not r.request.url.startswith('data:') and not r.request.url.startswith('blob:') else r.continue_())
    await pg.goto(''+__import__('os').environ.get('AH','http://localhost:8765/index.html')+'');await pg.wait_for_timeout(6000)
    await pg.evaluate("document.getElementById('btnDeploy').click()");await pg.wait_for_timeout(9000)
    await pg.evaluate("(()=>{const r=__ashfall.renderer;const o=r.render.bind(r);r.render=(s,c)=>{window.__S=s;window.__C=c;return o(s,c)}})()");await pg.wait_for_timeout(500)
    print(await pg.evaluate("""(()=>{const S=__S,C=__C,T=__ashfall.THREE;const fr=new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(C.projectionMatrix,C.matrixWorldInverse));const agg={};S.traverseVisible(o=>{if(!o.isMesh)return;const g=o.geometry;const t=(g.index?g.index.count:g.attributes.position.count)/3*(o.isInstancedMesh?o.count:1);let p=o;let nm=o.name;while(!nm&&p.parent){p=p.parent;nm=p.name}let q=o;while(q.parent&&q.parent!==S)q=q.parent;nm=q===o?'(direct)':(q.type+':'+(q.name||q.uuid.slice(0,4))+':'+Math.round(q.position.distanceTo(C.position)));agg[nm]=agg[nm]||[0,0];agg[nm][0]++;agg[nm][1]+=t});return JSON.stringify(Object.entries(agg).sort((a,b)=>b[1][1]-a[1][1]).slice(0,20).map(([k,v])=>[k,v[0],v[1]|0]))+' far '+C.far+' fog '+(S.fog&&(S.fog.far||S.fog.density))})()"""))
    print(await pg.evaluate("(()=>{const r=__ashfall.renderer;const i=r.info;let n=0,v=0,mats=new Set(),lights=0;__ashfall.THREE&&r;const sc=r.__sc;return JSON.stringify({calls:i.render.calls,tris:i.render.triangles,geos:i.memory.geometries,tex:i.memory.textures,progs:i.programs.length,pr:r.getPixelRatio()})})()"))
    print(errs[:3]);await b.close()
asyncio.run(main())
