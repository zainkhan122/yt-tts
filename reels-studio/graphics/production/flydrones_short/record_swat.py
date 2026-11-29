import json, time
from pathlib import Path
from playwright.sync_api import sync_playwright
D = Path(__file__).resolve().parent
RAW = D / "captures" / "raw-swat"
RAW.mkdir(parents=True, exist_ok=True)
events = []
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    ctx = b.new_context(viewport={"width": 1600, "height": 900}, record_video_dir=str(RAW), record_video_size={"width": 1600, "height": 900})
    page = ctx.new_page()
    t0 = time.time()
    def mark(k, d=""):
        events.append({"t": round(time.time()-t0,2), "kind": k, "detail": d}); print(f"[{events[-1]['t']:6.2f}s] {k} {d}", flush=True)
    page.goto("https://spikecalls.github.io/FlyDrones/?scene=game&autoswat", wait_until="networkidle", timeout=90000)
    mark("loaded", "scene=game autoswat")
    for _ in range(40):
        g = page.evaluate("() => document.querySelector('#gname').textContent")
        if "WARMING" not in g: break
        page.wait_for_timeout(1500)
    mark("flight", page.evaluate("() => document.querySelector('#gname').textContent"))
    for i in range(6):
        page.wait_for_timeout(5000)
        sc = page.evaluate("() => [document.querySelector('#scDodge').textContent, document.querySelector('#scHit').textContent, document.querySelector('#scReact').textContent]")
        mark("score", f"dodged={sc[0]} swatted={sc[1]} GFlead={sc[2]}")
    page.click("#bSwat"); mark("swat", "manual SWAT IT"); page.wait_for_timeout(6000)
    mark("end")
    ctx.close(); b.close()
(D / "captures" / "events-swat.json").write_text(json.dumps(events, indent=2))
print("done")
