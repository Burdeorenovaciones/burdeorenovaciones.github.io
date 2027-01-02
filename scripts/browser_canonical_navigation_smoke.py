"""Click the normalized contextual links in Chrome, without sending any form."""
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
CATEGORY_PAGES = {
    "cocinas": (
        "proyecto-edificio-puerto-montt.html", "proyecto-las-quemas.html",
        "proyecto-deptos-pv.html", "proyecto-ft.html", "proyecto-frutillar.html",
        "proyecto-chacana.html", "proyecto-katya.html", "proyecto-katya-2.html",
        "proyecto-luigi.html", "proyecto-william.html",
    ),
    "banos": ("proyecto-valle-volcanes.html",),
    "quinchos": ("ft-alerce.html", "soldeoriente.html"),
}
QUOTE_PAGES = {
    "cocinas/proyecto-edificio-puerto-montt.html",
    "cocinas/proyecto-las-quemas.html",
    "banos/proyecto-valle-volcanes.html",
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

    site = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=site.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{site.server_port}"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    endpoint = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen([driver, f"--port={port}"], stdout=subprocess.DEVNULL)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(path, data=None, method=None):
        req = urllib.request.Request(
            endpoint + path, data=None if data is None else json.dumps(data).encode(),
            headers={"Content-Type": "application/json"}, method=method)
        with opener.open(req, timeout=45) as response:
            return json.load(response)["value"]

    def ready():
        try:
            return call("/status")["ready"]
        except OSError:
            return False

    try:
        wait(ready, "ChromeDriver startup")
        for mode in ("desktop", "mobile"):
            options = {"args": ["--headless=new", "--disable-dev-shm-usage",
                                "--window-size=1440,900", "--no-proxy-server",
                                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost"]}
            if mode == "mobile":
                options["mobileEmulation"] = {"deviceMetrics": {
                    "width": 390, "height": 844, "pixelRatio": 2,
                    "mobile": True, "touch": True}}
            session = call("/session", {"capabilities": {"alwaysMatch": {
                "browserName": "chrome", "goog:chromeOptions": options,
                "pageLoadStrategy": "eager"}}})
            prefix = "/session/" + session["sessionId"]

            def js(script, *args):
                return call(prefix + "/execute/sync", {"script": script, "args": args})

            def check(source, selector, destination, quote=False, open_menu=False):
                call(prefix + "/url", {"url": origin + "/" + source})
                wait(lambda: js("return document.readyState==='complete' && document.fonts.status==='loaded'"),
                     f"{mode} {source} not settled", seconds=25)
                if open_menu:
                    item = call(prefix + "/element", {"using": "css selector", "value": "#menuToggle"})
                    call(prefix + "/element/" + item["element-6066-11e4-a52e-4f735466cecf"] + "/value", {"text": "\ue007"})
                    wait(lambda: js("return document.querySelector('#menuToggle').getAttribute('aria-expanded')==='true' && getComputedStyle(document.querySelector('#mobileMenu')).display!=='none'"), f"{mode} {source}: blog menu did not open")
                assert js("return document.querySelectorAll(arguments[0]).length", selector) == 1, (source, selector)
                js("document.querySelector(arguments[0]).scrollIntoView({block:'center',behavior:'instant'})", selector)
                last = None
                stable = 0

                def hit_test():
                    nonlocal last, stable
                    point = js("""const e=document.querySelector(arguments[0]), r=e.getBoundingClientRect();
                        const x=Math.floor(r.left+r.width/2), y=Math.floor(r.top+r.height/2);
                        if(x<0 || x>=innerWidth || y<0 || y>=innerHeight ||
                           !e.contains(document.elementFromPoint(x,y))) return null;
                        return [x,y,scrollX,scrollY,visualViewport.scale]""", selector)
                    stable = stable + 1 if point is not None and point == last else 0
                    last = point
                    return point if stable >= 2 else None

                x, y, *_ = wait(hit_test, f"{mode} {source} link not hittable: {selector}")
                if mode == "mobile":
                    for event, points in (("touchStart", [{"x": x, "y": y}]), ("touchEnd", [])):
                        call(prefix + "/goog/cdp/execute", {"cmd": "Input.dispatchTouchEvent",
                             "params": {"type": event, "touchPoints": points}})
                else:
                    element = call(prefix + "/element", {"using": "css selector", "value": selector})
                    call(prefix + "/element/" + element["element-6066-11e4-a52e-4f735466cecf"] + "/click", {})
                wait(lambda: js("return location.origin===arguments[0] && location.pathname===arguments[1] && document.readyState!=='loading'",
                                origin, destination), f"{mode} {source} did not reach {destination}")
                if quote:
                    assert js("return !!document.querySelector('form#quoteForm')"), source
                else:
                    assert js("return !!document.querySelector('h1')"), source
                print(f"PASS {mode} {source} -> {destination}", flush=True)

            try:
                for category, pages in CATEGORY_PAGES.items():
                    destination = f"/{category}/index.html"
                    for name in pages:
                        source = f"{category}/{name}"
                        selector = (f'.cta a[href="{destination}"]' if source in QUOTE_PAGES
                                    else f'a.btn-back[href="{destination}"]')
                        check(source, selector, destination)
                        if source in QUOTE_PAGES:
                            check(source, '.cta a.btn[href="/cotizacion.html"]',
                                  "/cotizacion.html", quote=True)
                # P0-1: real desktop clicks and mobile touch on both blog pages, all seven repaired paths.
                blog_destinations = ("/remodelaciones-puerto-montt.html", "/proyectos.html", "/cotizacion.html",
                                     "/muebles-a-medida-puerto-montt.html", "/cocinas/index.html",
                                     "/banos/index.html", "/quinchos/index.html")
                for source in ("blog/", "blog/casa-katya-cocina-con-isla-puerto-varas.html"):
                    for destination in blog_destinations:
                        if mode == "mobile":
                            selector = f'#mobileMenu a[href="{destination}"]'
                        elif destination in blog_destinations[:3]:
                            selector = f'.nav-links a[href="{destination}"]'
                        else:
                            selector = f'footer a[href="{destination}"]'
                        check(source, selector, destination, quote=destination == "/cotizacion.html",
                              open_menu=mode == "mobile")
                project = "/remodelaciones/proyecto-san-francisco-puerto-varas.html"
                article = "/blog/remodelacion-san-francisco-puerto-varas.html"
                for source, selector, destination in (
                    ("proyectos.html", f'#remodelaciones .pf-project-link[href="{project}"]', project),
                    ("proyectos.html", f'#remodelaciones .pf-story[href="{article}"]', article),
                    ("blog/", f'.inspire-featured-actions a[href="{article}"]', article),
                    ("remodelaciones-puerto-montt.html", f'.projects a[href="{project}"]', project),
                    (project.lstrip("/"), f'.sf-hero-copy a[href="{article}"]', article),
                    (article.lstrip("/"), f'.sf-hero-copy a[href="{project}"]', project),
                ):
                    check(source, selector, destination)
            finally:
                call(prefix, method="DELETE")
    finally:
        proc.terminate()
        proc.wait(timeout=15)
        site.shutdown()
        site.server_close()


if __name__ == "__main__":
    main()
