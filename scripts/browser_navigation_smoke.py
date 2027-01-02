"""Real Chrome checks for navigation and footers, on loopback only."""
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

from browser_gallery_smoke import wait

ROOT = Path(__file__).resolve().parents[1]
PAGES = ("index.html", "proyectos.html", "cocinas/index.html",
         "cocinas/proyecto-las-quemas.html", "banos/proyecto-valle-volcanes.html",
         "remodelaciones-puerto-montt.html", "muebles-a-medida-puerto-montt.html",
         "cotizacion.html", "blog/index.html",
         "remodelaciones/proyecto-san-francisco-puerto-varas.html",
         "blog/remodelacion-san-francisco-puerto-varas.html")
SOCIAL_URLS = {
    "https://www.instagram.com/burdeorenovaciones/",
    "https://www.facebook.com/burdeorenueva/",
    "https://www.youtube.com/@BurdeoRenovaciones",
    "https://www.tiktok.com/@burdeorenovaciones",
}

def main():
    driver = shutil.which("chromedriver")
    if not driver and os.getenv("CHROMEWEBDRIVER"):
        driver = str(Path(os.environ["CHROMEWEBDRIVER"]) / "chromedriver")
    if not driver:
        raise RuntimeError("ChromeDriver unavailable")
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=site.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{site.server_port}"
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    endpoint = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen([driver, f"--port={port}"], stdout=subprocess.DEVNULL)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(path, data=None, method=None):
        req = urllib.request.Request(endpoint + path, data=None if data is None else json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"}, method=method)
        with opener.open(req, timeout=45) as resp:
            return json.load(resp)["value"]

    def ready():
        try:
            return call("/status")["ready"]
        except OSError:
            return False

    try:
        wait(ready, "ChromeDriver startup")
        for mode, width, height in (("desktop", 1440, 900), ("tablet", 800, 700), ("mobile", 390, 844)):
            options = {"args": ["--headless=new", "--disable-dev-shm-usage", "--no-proxy-server",
                                f"--window-size={width},{height}",
                                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost"]}
            if mode == "mobile":
                options["mobileEmulation"] = {"deviceMetrics": {"width": width, "height": height,
                                                                   "pixelRatio": 2, "mobile": True, "touch": True}}
            session = call("/session", {"capabilities": {"alwaysMatch": {"browserName": "chrome",
                            "goog:chromeOptions": options, "pageLoadStrategy": "eager"}}})
            prefix = "/session/" + session["sessionId"]

            def js(script, *args):
                return call(prefix + "/execute/sync", {"script": script, "args": args})

            def keyboard_toggle():
                item = call(prefix + "/element", {"using": "css selector", "value": "#menuToggle,#brMenuToggle"})
                element = item["element-6066-11e4-a52e-4f735466cecf"]
                # Native keyboard activation of the real button; no form or external link is activated.
                call(prefix + "/element/" + element + "/value", {"text": "\ue007"})

            def screenshot(page, state):
                directory = os.getenv("SEO_SMOKE_SCREENSHOTS")
                if directory and (page in ("proyectos.html", "cocinas/proyecto-las-quemas.html") or "san-francisco" in page):
                    path = Path(directory)
                    path.mkdir(parents=True, exist_ok=True)
                    (path / f"nav-{mode}-{Path(page).stem}-{state}.png").write_bytes(
                        base64.b64decode(call(prefix + "/screenshot")))

            try:
                for page in PAGES:
                    call(prefix + "/url", {"url": origin + "/" + page})
                    wait(lambda: js("return document.readyState==='complete' && document.fonts.status==='loaded'"),
                         f"{mode} {page}: document not settled", seconds=25)
                    viewport = js("return {width:document.documentElement.clientWidth,inner:innerWidth,scroll:document.documentElement.scrollWidth}")
                    assert abs(viewport["width"] - width) <= 22, (mode, page, viewport)
                    assert viewport["scroll"] <= viewport["width"] + 1, (mode, page, "overflow", viewport)
                    if page == "proyectos.html":
                        # Exercise the actual progressive-enhancement UI at all three viewports.
                        js("""for(const i of document.querySelectorAll('.pf-image img')) i.loading='eager'""")
                        wait(lambda: js("""return [...document.querySelectorAll('.pf-image img')].length===14 &&
                            [...document.querySelectorAll('.pf-image img')].every(i=>i.complete&&i.naturalWidth>0)"""),
                            f"{mode} portfolio: all covers decoded", seconds=25)
                        assert js("""return !document.querySelector('#pf-controls').hidden &&
                            document.querySelectorAll('.pf-project:not([hidden])').length===14 &&
                            [...document.querySelectorAll('.pf-image img')].every(i=>getComputedStyle(i).objectFit==='contain') &&
                            [...document.querySelectorAll('.pf-project-link')].every(a=>a.getBoundingClientRect().width>0)"""), (mode, "initial portfolio")
                        def painted_portfolio():
                            js("""window.__portfolioPainted=false;
                                const visible=[...document.querySelectorAll('.pf-project:not([hidden]) img')].filter(i=>{
                                    const r=i.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight});
                                Promise.all(visible.map(i=>i.decode())).then(()=>requestAnimationFrame(
                                    ()=>requestAnimationFrame(()=>{window.__portfolioPainted=true})))""")
                            wait(lambda: js("return window.__portfolioPainted===true"), f"{mode}: portfolio painting", seconds=25)
                        painted_portfolio()
                        screenshot(page, "portfolio-all")
                        # Capture the actual gallery, independently of the initial consent position.
                        js("""const g=document.querySelector('#pf-grid');
                            window.scrollTo({top:g.getBoundingClientRect().top+scrollY-document.querySelector('header').offsetHeight-14,behavior:'instant'})""")
                        painted_portfolio()
                        screenshot(page, "portfolio-grid")
                        js("""const g=document.querySelector('#remodelaciones');
                            window.scrollTo({top:g.getBoundingClientRect().top+scrollY-document.querySelector('header').offsetHeight-14,behavior:'instant'})""")
                        painted_portfolio()
                        screenshot(page, "portfolio-san-francisco")
                        js("window.scrollTo(0,0)")
                        search_element = call(prefix + "/element", {"using": "css selector", "value": "#pf-search"})["element-6066-11e4-a52e-4f735466cecf"]
                        category_element = call(prefix + "/element", {"using": "css selector", "value": "[data-filter=banos]"})["element-6066-11e4-a52e-4f735466cecf"]
                        reset_element = call(prefix + "/element", {"using": "css selector", "value": "#pf-reset"})["element-6066-11e4-a52e-4f735466cecf"]
                        # Native keyboard activation, not a synthetic JS click.
                        call(prefix + "/element/" + category_element + "/value", {"text": "\ue007"})
                        assert js("""return document.querySelectorAll('.pf-project:not([hidden])').length===1 &&
                            document.querySelector('.pf-project:not([hidden])').dataset.category==='banos' &&
                            document.querySelector('#pf-count').textContent==='1 ficha de proyecto'"""), (mode, "bath filter")
                        call(prefix + "/element/" + search_element + "/value", {"text": "no-existe"})
                        assert js("""return !document.querySelector('#pf-empty').hidden &&
                            document.querySelectorAll('.pf-project:not([hidden])').length===0"""), (mode, "empty search")
                        screenshot(page, "portfolio-empty")
                        call(prefix + "/element/" + reset_element + "/value", {"text": "\ue007"})
                        assert js("""return document.activeElement.id==='pf-search' &&
                            document.querySelectorAll('.pf-project:not([hidden])').length===14"""), (mode, "reset")
                        call(prefix + "/element/" + search_element + "/value", {"text": "PUERTO VARAS cocina"})
                        assert js("""return document.querySelectorAll('.pf-project:not([hidden])').length===3 &&
                            [...document.querySelectorAll('.pf-project:not([hidden])')].every(a=>a.dataset.category==='cocinas')"""), (mode, "combined search")
                        painted_portfolio()
                        screenshot(page, "portfolio-search")
                        js("location.hash='remodelaciones'")
                        wait(lambda: js("return !document.querySelector('#remodelaciones').hidden"), f"{mode} portfolio: legacy anchor")
                        assert js("""return document.querySelector('#remodelaciones a.pf-project-link').getAttribute('href')===
                            '/remodelaciones/proyecto-san-francisco-puerto-varas.html'""")
                        js("history.replaceState(null,'',location.pathname); window.scrollTo(0,0)")
                        print(f"PASS {mode} portfolio: photos, category, keyboard, search, empty state, reset and anchor", flush=True)
                    if "san-francisco" in page:
                        # Real responsive resource decoding in Chrome, not just file existence.
                        js("""for(const i of document.querySelectorAll('main img')) i.loading='eager'""")
                        wait(lambda: js("""return [...document.querySelectorAll('main img')].length>0 &&
                            [...document.querySelectorAll('main img')].every(i=>i.complete&&i.naturalWidth>0&&i.alt&&
                            i.currentSrc.includes('/san-francisco/'))"""), f"{mode} {page}: images not decoded", seconds=25)
                        assert js("""return [...document.querySelectorAll('main img')].every(i=>{
                            const r=i.getBoundingClientRect();return r.width>0&&r.left>=-1&&r.right<=document.documentElement.clientWidth+1})"""), (mode,page,"image geometry")
                        # Decoding and compositing can lag behind naturalWidth/complete.
                        # Wait on decode plus two paint frames for the images actually in view.
                        def painted():
                            js("""window.__sfPainted=false;
                                const visible=[...document.querySelectorAll('main img')].filter(i=>{
                                  const r=i.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight});
                                Promise.all(visible.map(i=>i.decode())).then(()=>requestAnimationFrame(
                                  ()=>requestAnimationFrame(()=>{window.__sfPainted=true})))""")
                            wait(lambda: js("return window.__sfPainted===true"), f"{mode} {page}: gallery image decoding/paint", seconds=25)
                        painted()
                        screenshot(page,"hero")
                        js("""const g=document.querySelector('.sf-grid');
                            window.scrollTo({top:g.getBoundingClientRect().top+scrollY-document.querySelector('header').offsetHeight-16,behavior:'instant'})""")
                        painted()
                        screenshot(page,"gallery")
                        if page.startswith("remodelaciones/"):
                            for grid_index in (1, 2):
                                js(f"""const g=document.querySelectorAll('#galeria>.sf-grid')[{grid_index}];
                                    window.scrollTo({{top:g.getBoundingClientRect().top+scrollY-document.querySelector('header').offsetHeight-16,behavior:'instant'}})""")
                                painted()
                                screenshot(page,f"gallery-{grid_index+1}")
                        js("window.scrollTo({top:0,behavior:'instant'})")
                        if page.startswith("blog/"):
                            assert js("""const a=document.querySelector('.whatsapp-float'), i=a?.querySelector('svg');
                                return !!i&&i.getBoundingClientRect().width>=24&&i.getAttribute('aria-hidden')==='true'
                                    && a.getAttribute('aria-label')&&Number(getComputedStyle(a).zIndex)<Number(getComputedStyle(document.querySelector('header')).zIndex)"""), (mode,page,"floating contact icon")

                    state = js("""const nav=document.querySelector('.nav-links,.br-nav-links');
                        const button=document.querySelector('#menuToggle,#brMenuToggle');
                        const menu=document.querySelector('#mobileMenu,#brMobileMenu');
                        return {nav:getComputedStyle(nav).display, button:getComputedStyle(button).display,
                        menu:getComputedStyle(menu).display, links:[...nav.querySelectorAll('a')].length}""")
                    assert state["menu"] == "none", (mode, page, state)
                    if mode == "desktop":
                        assert state["nav"] != "none" and state["button"] == "none" and state["links"] == 7, (mode, page, state)
                        assert js("""return [...document.querySelectorAll('.nav-links a,.br-nav-links a')].every(a=>{
                            const r=a.getBoundingClientRect();return r.width>0 && r.left>=-1 && r.right<=document.documentElement.clientWidth+1})"""), (mode, page, "desktop links")
                        socials = js("""return [...document.querySelectorAll('.burdeo-social-nav a')].map(a=>{
                            const r=a.getBoundingClientRect(), i=a.querySelector('svg').getBoundingClientRect(), s=getComputedStyle(a);
                            return {href:a.href,protocol:new URL(a.href).protocol,label:a.getAttribute('aria-label'),
                                icon:a.querySelector('svg')?.getAttribute('viewBox'),text:a.innerText.trim(),
                                width:r.width,height:r.height,iconWidth:i.width,iconHeight:i.height,color:s.color,
                                centered:Math.abs(r.left+r.width/2-i.left-i.width/2)<1 &&
                                    Math.abs(r.top+r.height/2-i.top-i.height/2)<1};
                        })""")
                        assert len(socials) == 4 and all(
                            a["protocol"] == "https:" and a["label"] and a["icon"] == "0 0 24 24"
                            and not a["text"] and 34 <= a["width"] <= 36 and 34 <= a["height"] <= 36
                            and a["iconWidth"] == 14 and a["iconHeight"] == 14
                            and a["color"] == "rgb(128, 0, 32)" and a["centered"]
                            for a in socials
                        ) and {a["href"] for a in socials} == SOCIAL_URLS, (mode, page, socials)
                    else:
                        assert state["nav"] == "none" and state["button"] != "none", (mode, page, state)
                        if page == "proyectos.html" or "san-francisco" in page:
                            icon = js("""const b=document.querySelector('#menuToggle');
                                const i=b.querySelector('svg'), p=i?.querySelector('path');
                                if(!i || !p) return null;
                                const r=i.getBoundingClientRect(), s=getComputedStyle(i), ps=getComputedStyle(p);
                                return {width:r.width,height:r.height,visibility:s.visibility,display:s.display,
                                    stroke:ps.stroke,strokeWidth:parseFloat(ps.strokeWidth),opacity:Number(s.opacity),
                                    path:p.getAttribute('d'),hidden:i.getAttribute('aria-hidden')};""")
                            assert icon and icon["width"] >= 16 and icon["height"] >= 16 and icon["visibility"] == "visible" and icon["display"] != "none" and icon["stroke"] not in ("none", "transparent") and icon["strokeWidth"] > 0 and icon["opacity"] > 0 and icon["path"] and icon["hidden"] == "true", (mode,page,icon)
                        keyboard_toggle()
                        wait(lambda: js("""return document.querySelector('#menuToggle,#brMenuToggle').getAttribute('aria-expanded')==='true'
                            && getComputedStyle(document.querySelector('#mobileMenu,#brMobileMenu')).display!=='none'"""), f"{mode} {page}: menu did not open")
                        geometry = js("""const m=document.querySelector('#mobileMenu,#brMobileMenu');
                            m.scrollTop=m.scrollHeight;
                            const r=m.getBoundingClientRect(), a=m.querySelector('a:last-child').getBoundingClientRect();
                            return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,
                              height:innerHeight,width:document.documentElement.clientWidth,
                              lastTop:a.top,lastBottom:a.bottom,scrollTop:m.scrollTop,
                              client:m.clientHeight,scroll:m.scrollHeight,
                              links:[...m.querySelectorAll('a')].filter(a=>!a.closest('.burdeo-social-mobile')).length,
                              socials:[...m.querySelectorAll('.burdeo-social-mobile a')].map(a=>{
                                const r=a.getBoundingClientRect(), i=a.querySelector('svg').getBoundingClientRect(), s=getComputedStyle(a);
                                return {href:a.href,protocol:new URL(a.href).protocol,label:a.getAttribute('aria-label'),
                                  visible:r.width>0 && r.height>0,icon:a.querySelector('svg')?.getAttribute('viewBox'),
                                  text:a.innerText.trim(),fontIcon:!!a.querySelector('i'),width:r.width,height:r.height,
                                  iconWidth:i.width,iconHeight:i.height,color:s.color,
                                  centered:Math.abs(r.left+r.width/2-i.left-i.width/2)<1 &&
                                    Math.abs(r.top+r.height/2-i.top-i.height/2)<1};
                              })}""")
                        assert geometry["links"] == 12, (mode,page,geometry)
                        assert {a["href"] for a in geometry["socials"]} == SOCIAL_URLS, (mode,page,geometry)
                        assert len(geometry["socials"]) == 4 and all(
                            a["protocol"] == "https:" and a["label"] and a["visible"]
                            and a["icon"] == "0 0 24 24" and not a["text"] and not a["fontIcon"]
                            and 38 <= a["width"] <= 40 and 38 <= a["height"] <= 40
                            and a["iconWidth"] == 15 and a["iconHeight"] == 15
                            and a["color"] == "rgb(128, 0, 32)" and a["centered"]
                            for a in geometry["socials"]
                        ), (mode,page,geometry)
                        assert geometry["top"] >= -1 and geometry["bottom"] <= geometry["height"] + 1, (mode,page,geometry)
                        assert geometry["left"] >= -1 and geometry["right"] <= geometry["width"] + 1, (mode,page,geometry)
                        assert geometry["lastTop"] >= geometry["top"] - 1 and geometry["lastBottom"] <= geometry["bottom"] + 1, (mode,page,geometry)
                        screenshot(page, "menu")
                        keyboard_toggle()
                        wait(lambda: js("""return document.querySelector('#menuToggle,#brMenuToggle').getAttribute('aria-expanded')==='false'
                            && getComputedStyle(document.querySelector('#mobileMenu,#brMobileMenu')).display==='none'"""), f"{mode} {page}: menu did not close")
                    footer = js("""const f=document.querySelector('footer'), r=f.getBoundingClientRect();
                        const links=[...f.querySelectorAll('a')];
                        return {count:document.querySelectorAll('footer').length, width:r.width, left:r.left,right:r.right,
                          viewport:document.documentElement.clientWidth, height:r.height,
                          common:f.classList.contains('br-common-footer'), background:getComputedStyle(f).backgroundColor,
                          instagram:links.some(a=>a.href==='https://www.instagram.com/burdeorenovaciones/'),
                          clipped:links.map(a=>a.getBoundingClientRect()).some(b=>b.width<=0 || b.left<-1 || b.right>document.documentElement.clientWidth+1),
                          clippedLinks:links.flatMap(a=>{const b=a.getBoundingClientRect();return (b.width<=0 || b.left<-1 || b.right>document.documentElement.clientWidth+1) ? [{href:a.getAttribute('href'),text:a.textContent.trim(),width:b.width,height:b.height,left:b.left,right:b.right,display:getComputedStyle(a).display,icon:a.querySelector('i')?.className||null}] : []})}""")
                    assert footer["count"] == 1 and footer["height"] > 0 and footer["instagram"] and not footer["clipped"], (mode,page,footer)
                    assert footer["left"] >= -1 and footer["right"] <= footer["viewport"] + 1, (mode,page,footer)
                    if footer["common"]:
                        assert footer["background"] == "rgb(26, 26, 26)", (mode,page,footer)
                    js("document.querySelector('footer').scrollIntoView({block:'start',behavior:'instant'})")
                    screenshot(page, "footer")
                    print(f"PASS {mode} {page}: navigation, keyboard toggle, footer and Instagram link", flush=True)
            finally:
                call(prefix, method="DELETE")
    finally:
        site.shutdown()
        proc.terminate()
        proc.wait(timeout=10)

if __name__ == "__main__":
    main()

