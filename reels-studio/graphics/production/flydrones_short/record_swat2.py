import json, time
from pathlib import Path
from playwright.sync_api import sync_playwright
D = Path(__file__).resolve().parent
RAW = D / "captures" / "raw-swat2"
RAW.mkdir(parents=True, exist_ok=True)
events = []
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    ctx = b.new_context(viewport={"width": 1600, "height": 900}, record_video_dir=str(RAW), record_video_size={"width": 1600, "height": 900})
    page = ctx.new_page()
    t0 = time.time()
    def mark(k, d=""):
        events.append({"t": round(time.time()-t0,2), "kind": k, "detail": d}); print(f"[{events[-1]['t']:6.2f}s] {k} {d}", flush=True)
    page.goto("https://spikecalls.github.io/FlyDrones/?scene=game", wait_until="networkidle", timeout=90000)
    mark("loaded", "scene=game manual")
    for _ in range(40):
        g = page.evaluate("() => document.querySelector('#gname').textContent")
        if "WARMING" not in g: break
        page.wait_for_timeout(1500)
    mark("flight", page.evaluate("() => document.querySelector('#gname').textContent"))
    page.wait_for_timeout(3000)
    for i in range(8):
        page.click("#bSwat"); mark("swat_click", f"#{i+1}")
        for _ in range(10):
            page.wait_for_timeout(1000)
            sc = page.evaluate("() => [document.querySelector('#scDodge').textContent, document.querySelector('#scHit').textContent]")
            if sc[0] != "0" or sc[1] != "0":
                mark("score_change", f"dodged={sc[0]} swatted={sc[1]}"); break
        sc = page.evaluate("() => [document.querySelector('#scDodge').textContent, document.querySelector('#scHit').textContent, document.querySelector('#scReact').textContent]")
        mark("score", f"dodged={sc[0]} swatted={sc[1]} GFlead={sc[2]}")
        if sc[0] != "0":
            page.wait_for_timeout(3000); break
    mark("end")
    ctx.close(); b.close()
(D / "captures" / "events-swat2.json").write_text(json.dumps(events, indent=2))
print("done")
