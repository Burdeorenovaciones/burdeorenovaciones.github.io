"""Real Chrome consent controls, with external DNS blocked and no production events."""
import base64
import functools
import http.server
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import threading
import urllib.request
import urllib.error
from browser_gallery_smoke import wait

ROOT = Path(__file__).resolve().parents[1]
PAGES = ('index.html','cotizacion.html','conectemos.html','gracias-cotizacion.html',
         'blog/index.html','remodelaciones/proyecto-san-francisco-puerto-varas.html')
KEY = 'burdeo.analytics-consent.v1'
ID = 'G-9KVSLHEYNJ'

def main():
    driver = shutil.which('chromedriver')
    if not driver and os.getenv('CHROMEWEBDRIVER'):
        driver = str(Path(os.environ['CHROMEWEBDRIVER'])/'chromedriver')
    if not driver:
        raise RuntimeError('ChromeDriver unavailable')
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*_): pass
    site = http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=site.serve_forever,daemon=True).start()
    origin = f'http://127.0.0.1:{site.server_port}'
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    endpoint=f'http://127.0.0.1:{port}'
    proc=subprocess.Popen([driver,f'--port={port}'],stdout=subprocess.DEVNULL)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def call(path,data=None,method=None):
        req=urllib.request.Request(endpoint+path,data=None if data is None else json.dumps(data).encode(),
            headers={'Content-Type':'application/json'},method=method)
        try:
            with opener.open(req,timeout=45) as resp: return json.load(resp)['value']
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f'WebDriver {method or req.get_method()} {path}: {exc.code} {exc.read().decode(errors="replace")}') from exc
    def ready():
        try: return call('/status')['ready']
        except OSError: return False
    try:
        wait(ready,'ChromeDriver startup')
        for mode,width,height in (('desktop',1440,900),('mobile',390,844)):
            opts={'args':['--headless=new','--disable-dev-shm-usage','--no-proxy-server',
              f'--window-size={width},{height}',
              '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost']}
            if mode=='mobile': opts['mobileEmulation']={'deviceMetrics':{'width':width,'height':height,'pixelRatio':2,'mobile':True,'touch':True}}
            session=call('/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','goog:chromeOptions':opts,'pageLoadStrategy':'eager'}}})
            prefix='/session/'+session['sessionId']
            def js(script,*args): return call(prefix+'/execute/sync',{'script':script,'args':args})
            def click(sel):
                # The quote page uses smooth scrolling. Position the actual control
                # and wait until its centre is genuinely hittable before native click.
                # Do not use JavaScript click: overlays and layout defects must fail.
                def hit_test():
                    return js("""const el=document.querySelector(arguments[0]);
                        if (!el || !el.getClientRects().length) return false;
                        const r=el.getBoundingClientRect();
                        const l=Math.max(0,r.left), t=Math.max(0,r.top);
                        const right=Math.min(innerWidth,r.right), bottom=Math.min(innerHeight,r.bottom);
                        if(right<=l || bottom<=t) return false;
                        const hit=document.elementFromPoint((l+right)/2,(t+bottom)/2);
                        return !!hit && (hit===el || el.contains(hit));""",sel)
                js("document.querySelector(arguments[0]).scrollIntoView({behavior:'instant',block:'center',inline:'nearest'})",sel)
                try:
                    wait(hit_test,f'{mode}: visible, unobstructed {sel}')
                    e=call(prefix+'/element',{'using':'css selector','value':sel})
                    call(prefix+'/element/'+e['element-6066-11e4-a52e-4f735466cecf']+'/click',{})
                except Exception:
                    print(f'{mode}: click failed {sel}:',js("""const el=document.querySelector(arguments[0]);
                        const r=el.getBoundingClientRect();
                        const hit=document.elementFromPoint(Math.max(0,r.left)+Math.max(0,Math.min(innerWidth,r.right)-Math.max(0,r.left))/2,
                            Math.max(0,r.top)+Math.max(0,Math.min(innerHeight,r.bottom)-Math.max(0,r.top))/2);
                        return {url:location.pathname,rect:r.toJSON(),hit:hit?.outerHTML?.slice(0,250),scrollY,viewport:[innerWidth,innerHeight]};""",sel),flush=True)
                    shot=os.getenv('SEO_SMOKE_SCREENSHOTS')
                    if shot:
                        Path(shot).mkdir(parents=True,exist_ok=True)
                        (Path(shot)/f'consent-{mode}-{sel[1:]}-failed.png').write_bytes(base64.b64decode(call(prefix+'/screenshot')))
                    raise
            def open_page(page):
                call(prefix+'/url',{'url':origin+'/'+page})
                wait(lambda:js("return document.readyState==='complete' && !!document.getElementById('burdeo-consent-panel')"),f'{mode}: consent panel')
            def state():
                return js("""return {hidden:document.getElementById('burdeo-consent-panel').hidden,
                    tag:document.querySelectorAll('#burdeo-analytics-tag').length,
                    disabled:window['ga-disable-G-9KVSLHEYNJ'],
                    queue:window.dataLayer.map(x=>Array.from(x)),
                    external:performance.getEntriesByType('resource').filter(x=>/googletagmanager|google-analytics/.test(x.name)).map(x=>x.name),
                    overflow:document.documentElement.scrollWidth>document.documentElement.clientWidth+1,
                    choice:JSON.parse(localStorage.getItem(arguments[0]))?.choice??null}""",KEY)
            def compact_geometry():
                return js("""const card=document.querySelector('body > .link-container, body > main.card');
                    const panel=document.getElementById('burdeo-consent-panel');
                    const settings=document.getElementById('burdeo-consent-settings');
                    const c=card.getBoundingClientRect(), link=card.querySelector('a').getBoundingClientRect();
                    return {inside:panel.parentElement===card && card.contains(settings),
                         cardWidth:c.width, viewport:document.documentElement.clientWidth,
                         linkWidth:link.width, centered:Math.abs(c.left+c.width/2-document.documentElement.clientWidth/2)<3}""")
            try:
                # Independently verify all representative layouts and a clean first visit.
                for page in PAGES:
                    open_page(page); js('localStorage.removeItem(arguments[0])',KEY); open_page(page)
                    a=state(); assert not a['hidden'] and a['tag']==0 and a['disabled'] and not a['external'] and not a['overflow'],(mode,page,a)
                    assert a['queue'][0][0:2]==['consent','default'],(mode,page,a)
                    geometry=js("""const a=document.querySelector('#burdeo-consent-accept'), b=document.querySelector('#burdeo-consent-reject');
                       const r=a.getBoundingClientRect(), s=b.getBoundingClientRect();
                       return {a:r.height,b:s.height,w1:r.width,w2:s.width,style1:getComputedStyle(a).backgroundColor,style2:getComputedStyle(b).backgroundColor}""")
                    assert geometry['a']>=44 and geometry['b']>=44 and geometry['style1']==geometry['style2'],(mode,page,geometry)
                    if page in ('conectemos.html','gracias-cotizacion.html'):
                        before=compact_geometry()
                        assert before['inside'] and before['centered'] and before['cardWidth']>=min(300,before['viewport']-48),(mode,page,before)
                    if page in ('index.html','conectemos.html','gracias-cotizacion.html'):
                        shot=os.getenv('SEO_SMOKE_SCREENSHOTS')
                        if shot:
                            Path(shot).mkdir(parents=True,exist_ok=True)
                            (Path(shot)/f'consent-{mode}-{page}.png').write_bytes(base64.b64decode(call(prefix+'/screenshot')))
                    click('#burdeo-consent-reject'); a=state()
                    assert a['hidden'] and a['choice']=='reject' and a['tag']==0 and a['disabled'] and not a['external'],(mode,page,a)
                    if page in ('conectemos.html','gracias-cotizacion.html'):
                        after=compact_geometry()
                        assert after['inside'] and after['centered'] and abs(after['cardWidth']-before['cardWidth'])<=1 and abs(after['linkWidth']-before['linkWidth'])<=1,(mode,page,before,after)
                open_page('cotizacion.html'); a=state(); assert a['hidden'] and a['tag']==0
                click('#burdeo-consent-settings'); assert not state()['hidden']
                click('#burdeo-consent-accept'); a=state()
                assert a['hidden'] and a['choice']=='accept' and a['tag']==1 and not a['disabled'],a
                assert a['queue'][0][2]['analytics_storage']=='denied' and a['queue'][1][2]['analytics_storage']=='granted',a
                assert all(a['queue'][1][2][k]=='denied' for k in ('ad_storage','ad_user_data','ad_personalization')),a
                open_page('blog/index.html'); a=state(); assert a['hidden'] and a['tag']==1 and a['choice']=='accept',a
                click('#burdeo-consent-settings'); click('#burdeo-consent-reject'); a=state()
                assert a['hidden'] and a['disabled'] and a['choice']=='reject',a
                count=len(a['queue'])
                js("gtag('event','synthetic_local_probe')")
                assert len(state()['queue'])==count
                open_page('cotizacion.html'); a=state()
                assert a['hidden'] and a['tag']==0 and a['disabled'] and not a['external'],a
                print(f'{mode}: {len(PAGES)} clean/deny layouts, accept, persistence, revocation PASS')
            finally:
                call(prefix,method='DELETE')
    finally:
        proc.terminate(); proc.wait(timeout=10); site.shutdown()

if __name__=='__main__': main()
