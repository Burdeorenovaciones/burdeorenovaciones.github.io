"""Real Chrome gallery checks using the runner's preinstalled ChromeDriver (no packages).
Serves the checkout on loopback, blocks external DNS and never submits any form.
"""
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
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SEL = ".gallery-grid img[data-full-src]"


def wait(fn, label, seconds=15):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = fn()
        if result:
            return result
        time.sleep(.1)
    raise AssertionError(label)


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
        for mode in ("desktop", "mobile"):
            for page, count in (
                ("cocinas/proyecto-katya.html", 18),
                ("cocinas/proyecto-william.html", 6),
                ("cocinas/proyecto-luigi.html", 3),
                ("cocinas/proyecto-chacana.html", 2),
                ("cocinas/proyecto-frutillar.html", 2),
                ("cocinas/proyecto-ft.html", 8),
                ("cocinas/proyecto-las-quemas.html", 1),
                ("quinchos/ft-alerce.html", 2),
                ("quinchos/soldeoriente.html", 4),
            ):
                project = Path(page).stem
                options = {"args": ["--headless=new", "--disable-dev-shm-usage",
                                    "--window-size=1440,900", "--no-proxy-server",
                                    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost"]}
                if mode == "mobile":
                    options["mobileEmulation"] = {"deviceMetrics": {"width": 390, "height": 844, "pixelRatio": 2, "mobile": True, "touch": True}}
                session = call("/session", {"capabilities": {"alwaysMatch": {"browserName": "chrome",
                               "goog:chromeOptions": options, "pageLoadStrategy": "eager"}}})
                prefix = "/session/" + session["sessionId"]

                def js(script, *args):
                    return call(prefix + "/execute/sync", {"script": script, "args": args})

                def click(selector, index=None):
                    if index is None:
                        elem = call(prefix + "/element", {"using": "css selector", "value": selector})
                    else:
                        elem = call(prefix + "/elements", {"using": "css selector", "value": selector})[index]
                    call(prefix + "/element/" + elem["element-6066-11e4-a52e-4f735466cecf"] + "/click", {})

                def gallery_screenshot(state):
                    directory = os.getenv("SEO_SMOKE_SCREENSHOTS")
                    if directory:
                        path = Path(directory)
                        path.mkdir(parents=True, exist_ok=True)
                        (path / f"{mode}-{project}-{state}.png").write_bytes(
                            base64.b64decode(call(prefix + "/screenshot")))

                try:
                    call(prefix + "/url", {"url": origin + "/" + page})
                    wait(lambda: js("return document.readyState==='complete' && document.fonts.status==='loaded'"), f"{project} load")
                    assert js("return innerWidth") >= (300 if mode == "mobile" else 1000)
                    assert js("return innerWidth") <= (450 if mode == "mobile" else 1600)
                    originals = js("return [...document.querySelectorAll(arguments[0])].map(i=>new URL(i.dataset.fullSrc,location.href).href)", SEL)
                    assert len(originals) == count, (project, len(originals))
                    all_gallery = ".gallery-grid img"
                    total = js("return document.querySelectorAll(arguments[0]).length", all_gallery)
                    # Scroll every gallery item into view, including existing images.
                    for i in range(total):
                        js("document.querySelectorAll(arguments[0])[arguments[1]].scrollIntoView({block:'center',behavior:'instant'})", all_gallery, i)
                        wait(lambda: js("const i=document.querySelectorAll(arguments[0])[arguments[1]];return i.complete && i.naturalWidth>0", all_gallery, i), f"{project} gallery image {i}")
                    assert js("return [...document.querySelectorAll(arguments[0])].every(i=>i.currentSrc.includes('/optimizadas/'))", SEL)
                    # complete/naturalWidth alone do not guarantee painted pixels.
                    # Decode all images and let Chrome paint before capturing.
                    def settle_gallery():
                        ready = call(prefix + "/execute/async", {"script": """
                            const selector=arguments[0], done=arguments[arguments.length-1];
                            Promise.all([...document.querySelectorAll(selector)].map(i=>i.decode()))
                              .then(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))
                              .catch(()=>done(false));
                            """, "args": [all_gallery]})
                        assert ready, f"{project} gallery decode and paint"
                    settle_gallery()
                    assert not js("return performance.getEntriesByType('resource').some(e=>arguments[0].includes(e.name))", originals), "Original loaded before modal"
                    modal_selector = "#img01" if project == "proyecto-frutillar" else (
                        "#modalImage" if project == "proyecto-las-quemas" else "#modalImg")
                    def check_modal(expected, alt):
                        wait(lambda: js("""const m=document.querySelector(arguments[0]);
                            return m.complete && m.naturalWidth>0 && m.src===arguments[1] &&
                            getComputedStyle(document.querySelector('#imageModal')).display!=='none'""", modal_selector, expected),
                             f"{project} modal {expected}")
                        assert js("return document.querySelector(arguments[0]).alt===arguments[1]", modal_selector, alt), project

                    for i in range(count):
                        js("document.querySelectorAll(arguments[0])[arguments[1]].scrollIntoView({block:'center',behavior:'instant'})", SEL, i)
                        alt = js("return document.querySelectorAll(arguments[0])[arguments[1]].alt", SEL, i)
                        if i == 0:
                            settle_gallery()
                            gallery_screenshot("thumbnail")
                        click(SEL, i)
                        check_modal(originals[i], alt)
                        if i == 0:
                            gallery_screenshot("original")
                            if project != "proyecto-frutillar":
                                # Neighbours can be optimized or untouched; check actual original in both cases.
                                neighbors = js("""const all=[...document.querySelectorAll(arguments[0])];
                                    const idx=all.indexOf(document.querySelector(arguments[1]));
                                    const item=all[(idx+1)%all.length];
                                    return [new URL(item.dataset.fullSrc||item.src,location.href).href,item.alt]""", all_gallery, SEL)
                                next_button = ".lightbox-next" if project == "proyecto-las-quemas" else ".modal-next"
                                prev_button = ".lightbox-prev" if project == "proyecto-las-quemas" else ".modal-prev"
                                click(next_button)
                                check_modal(*neighbors)
                                click(prev_button)
                                check_modal(originals[i], alt)
                        click("#imageModal .close")
                        assert js("return getComputedStyle(document.querySelector('#imageModal')).display==='none'"), project
                    print(f"PASS {mode} {project}: {total} gallery images decoded ({count} optimized WebP), all originals deferred and restored, modal ALT and navigation", flush=True)
                    if project == "proyecto-luigi":
                        call(prefix + "/url", {"url": origin + "/remodelaciones-puerto-montt.html"})
                        link = 'a[href="muebles-a-medida-puerto-montt.html#closets"]'
                        wait(lambda: js("return !!document.querySelector(arguments[0])", link), "Closets link missing")
                        js("document.querySelector(arguments[0]).scrollIntoView({block:'center',behavior:'instant'})", link)
                        click(link)
                        wait(lambda: js("return location.hash==='#closets' && !!document.querySelector('#closets')"), "Closets anchor navigation")
                        # Confirm the destination is fully loaded before measuring it.
                        wait(lambda: js("return document.readyState==='complete' && document.fonts.status==='loaded'"),
                             "Closets document not settled")
                        assert js("return document.querySelectorAll('#closets').length===1")
                        if mode == "mobile":
                            viewport = js("""return {layout:document.documentElement.clientWidth,
                                inner:innerWidth, visual:visualViewport.width, scale:visualViewport.scale,
                                scroll:document.documentElement.scrollWidth}""")
                            assert 389 <= viewport["layout"] <= 391 and 389 <= viewport["inner"] <= 391, viewport
                            assert 389 <= viewport["visual"] <= 391 and abs(viewport["scale"] - 1) < .01, viewport
                            assert viewport["scroll"] <= viewport["layout"] + 1, viewport
                            assert js("""return getComputedStyle(document.querySelector('.nav-links')).display==='none' &&
                                getComputedStyle(document.querySelector('#menuToggle')).display!=='none'"""), "Mobile navigation"
                        assert js("return document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"), "Horizontal overflow"
                        assert js("""const s=document.querySelector('#closets'), r=s.getBoundingClientRect(),
                            h=s.querySelector('h2').getBoundingClientRect(), header=document.querySelector('header').getBoundingClientRect();
                            return r.width>0 && r.bottom>0 && r.top<innerHeight &&
                            h.top>=header.bottom && h.bottom<=innerHeight &&
                            [...s.querySelectorAll('.feature')].length===3 &&
                            [...s.querySelectorAll('.feature')].every(e=>{const b=e.getBoundingClientRect();return b.width>0 && b.left>=-1 && b.right<=document.documentElement.clientWidth+1})"""), "Closets layout and anchor title"
                        cta = '#closets a[href="cotizacion.html"]'

                        def screenshot(state):
                            directory = os.getenv("SEO_SMOKE_SCREENSHOTS")
                            if directory:
                                path = Path(directory)
                                path.mkdir(parents=True, exist_ok=True)
                                (path / f"{mode}-closets-{state}.png").write_bytes(
                                    base64.b64decode(call(prefix + "/screenshot")))

                        screenshot("anchor")
                        js("document.querySelector(arguments[0]).scrollIntoView({block:'center',behavior:'instant'})", cta)
                        last = None
                        stable = 0

                        def cta_hit_test():
                            nonlocal last, stable
                            point = js("""const e=document.querySelector(arguments[0]), r=e.getBoundingClientRect();
                                const x=Math.floor(r.left+r.width/2), y=Math.floor(r.top+r.height/2);
                                const v=visualViewport;
                                if(x<0 || x>=innerWidth || y<0 || y>=innerHeight ||
                                    !e.contains(document.elementFromPoint(x,y))) return null;
                                return [x,y,scrollX,scrollY,v.offsetLeft,v.offsetTop,v.scale]""", cta)
                            stable = stable + 1 if point is not None and point == last else 0
                            last = point
                            return point if stable >= 3 else None

                        x, y, *_ = wait(cta_hit_test, "Quote CTA center never settled")
                        screenshot("cta")
                        x, y, *_ = wait(cta_hit_test, "Quote CTA center never settled after capture")
                        # Record the actual trusted input target (not a JS-triggered click).
                        js("""sessionStorage.removeItem('seo360-quote-click');
                            document.addEventListener('click',event=>{
                                const target=event.target.closest('a');
                                sessionStorage.setItem('seo360-quote-click',JSON.stringify({
                                    href:target?.getAttribute('href'),trusted:event.isTrusted,
                                    inside:!!target?.closest('#closets')}));
                            },{capture:true,once:true})""")
                        if mode == "mobile":
                            # Send a native touch pointer at the checked viewport point.
                            # Element.click may scroll again during mobile emulation.
                            call(prefix + "/actions", {"actions": [{
                                "type": "pointer", "id": "closets-touch",
                                "parameters": {"pointerType": "touch"}, "actions": [
                                    {"type": "pointerMove", "duration": 0, "origin": "viewport", "x": x, "y": y},
                                    {"type": "pointerDown", "button": 0},
                                    {"type": "pointerUp", "button": 0}
                                ]}]})
                        else:
                            click(cta)
                        try:
                            wait(lambda: js("return location.pathname.endsWith('/cotizacion.html') && !!document.querySelector('#quoteForm')"),
                                 "Quote navigation and form")
                            assert js("""const record=JSON.parse(sessionStorage.getItem('seo360-quote-click'));
                                return record?.href==='cotizacion.html' && record.trusted && record.inside"""), "Unexpected click target"
                        except AssertionError:
                            print("Quote navigation diagnostic:", js("""return {url:location.href,
                                actualClick:sessionStorage.getItem('seo360-quote-click'),
                                viewport:[innerWidth,innerHeight],scrollY:scrollY}"""), flush=True)
                            raise
                        screenshot("quote")
                        print(f"PASS {mode} closets: anchor, layout bounds, quote navigation", flush=True)

                finally:
                    call(prefix, method="DELETE")
    finally:
        site.shutdown()
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    main()

