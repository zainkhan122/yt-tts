"""Genuine FlyDrones browser recording: real interactions on the live demo.

Logs every interaction with wall-clock timestamps so the edit can cut to the
exact moments. Nothing is fabricated: autoplay, gesture keys 1-6, a Brain
panel click-poke, SWAT IT swings and CHAIR RUN are all performed live.
"""
import json, time
from pathlib import Path
from playwright.sync_api import sync_playwright

D = Path(__file__).resolve().parent
RAW = D / "captures" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
URL = "https://spikecalls.github.io/FlyDrones/"
events = []

with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    ctx = b.new_context(viewport={"width": 1600, "height": 900},
                        record_video_dir=str(RAW), record_video_size={"width": 1600, "height": 900})
    page = ctx.new_page()
    t0 = time.time()
    def mark(kind, detail=""):
        events.append({"t": round(time.time() - t0, 2), "kind": kind, "detail": detail})
        print(f"[{events[-1]['t']:6.2f}s] {kind} {detail}", flush=True)
    page.goto(URL, wait_until="networkidle", timeout=90000)
    mark("loaded")
    # element geometry for later crops (CSS px == video px at 1600x900)
    boxes = {}
    for name, sel in [("scene", "#scene"), ("brand", ".brand"), ("eyes", "#eyes"),
                      ("brain", "#brain"), ("raster", "#raster"), ("path", ".path"),
                      ("dock", "#dock"), ("score", "#score")]:
        el = page.query_selector(sel)
        if el:
            bb = el.bounding_box()
            if bb: boxes[name] = {k: round(v, 1) for k, v in bb.items()}
    (D / "captures" / "boxes.json").write_text(json.dumps(boxes, indent=2))
    print("boxes:", json.dumps(boxes), flush=True)
    # wait for warmup to finish and flight to begin
    for _ in range(40):
        g = page.evaluate("() => document.querySelector('#gname').textContent")
        if "WARMING" not in g:
            break
        page.wait_for_timeout(1500)
    mark("flight", page.evaluate("() => document.querySelector('#gname').textContent"))
    page.wait_for_timeout(6000); mark("autoplay_watch")
    page.keyboard.press("1"); mark("key", "1 PALM climb"); page.wait_for_timeout(4000)
    page.keyboard.press("3"); mark("key", "3 LEFT"); page.wait_for_timeout(3000)
    page.keyboard.press("4"); mark("key", "4 RIGHT"); page.wait_for_timeout(3000)
    page.keyboard.press("5"); mark("key", "5 RUSH escape"); page.wait_for_timeout(4000)
    page.keyboard.press("2"); mark("key", "2 FIST hold"); page.wait_for_timeout(2000)
    page.keyboard.press("6"); mark("key", "6 DROP descend"); page.wait_for_timeout(3000)
    # poke a neuron group in the Brain panel (real click on the canvas)
    bb = boxes.get("brain", {"x": 1300, "y": 350, "width": 260, "height": 180})
    page.mouse.click(bb["x"] + bb["width"] * 0.30, bb["y"] + bb["height"] * 0.55)
    mark("brain_poke", "click Brain panel"); page.wait_for_timeout(3000)
    page.click("#bSwat"); mark("swat", "SWAT IT #1"); page.wait_for_timeout(5000)
    page.click("#bSwat"); mark("swat", "SWAT IT #2 swing"); page.wait_for_timeout(5000)
    page.click("#bChair"); mark("chair", "CHAIR RUN"); page.wait_for_timeout(8000)
    page.keyboard.press(" "); mark("autoplay", "restart autoplay"); page.wait_for_timeout(4000)
    mark("end", page.evaluate("() => document.querySelector('#gname').textContent"))
    ctx.close()
    b.close()

(D / "captures" / "events.json").write_text(json.dumps(events, indent=2))
print("events saved:", len(events))
