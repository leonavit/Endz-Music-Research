"""Ideas bot: floating round button, chat window, ideas saved and listed."""
import os, pathlib, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from firebase_mock_test import serve  # fake Firebase SDK

URL = (pathlib.Path(__file__).resolve().parent.parent / "index.html").as_uri()
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--no-sandbox"])
    # local (no Firebase)
    ctx = b.new_context(viewport={"width":1200,"height":900}, reduced_motion="reduce"); pg = ctx.new_page(); pg.route("**/firebasejs/**", lambda r: r.abort())
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    r = pg.evaluate("(()=>{const f=document.getElementById('botFab'),i=f.querySelector('img'),cs=getComputedStyle(f),ci=getComputedStyle(i);return {pos:cs.position,br:ci.borderRadius,w:i.naturalWidth}})()")
    if r["pos"]!="fixed" or r["br"]!="50%" or r["w"]==0: fails.append(f"fab not round/fixed/image {r}")
    pg.click("#botFab")
    if not pg.is_visible("#botPanel"): fails.append("panel did not open")
    pg.fill("#botInput", "להוסיף ייצוא ל-PDF"); pg.keyboard.press("Enter")
    pg.fill("#botInput", "Dark/light toggle"); pg.click("#botSend")
    pg.wait_for_function("document.querySelectorAll('#botMsgs .bm.me').length===2")
    txt = pg.inner_text("#botMsgs")
    if "רעיון מספר 2" not in txt: fails.append("bot did not acknowledge")
    pg.keyboard.press("Escape")
    if pg.is_visible("#botPanel"): fails.append("Escape did not close")
    if pg.inner_text("#botBadge")!="2" or not pg.is_visible("#botBadge"): fails.append("badge count wrong")
    pg.reload(); pg.click("#botFab")
    items = pg.eval_on_selector_all("#botMsgs .bm.me", "x=>x.map(e=>e.childNodes[0].textContent)")
    if items != ["להוסיף ייצוא ל-PDF","Dark/light toggle"]: fails.append(f"ideas not persisted {items}")
    pg.click("#botMsgs button[data-del]"); pg.click("#botMsgs button[data-del]")
    if pg.eval_on_selector_all("#botMsgs .bm.me","x=>x.length")!=1: fails.append("delete failed")
    pg.evaluate("document.getElementById('botInput').value='<img src=x onerror=alert(1)>'"); pg.click("#botSend")
    if pg.eval_on_selector_all("#botMsgs img","x=>x.length")!=0: fails.append("idea text rendered as HTML")
    if errs: fails.append(f"page errors {errs}")
    ctx.close()
    # shared Firebase
    ctx = b.new_context(reduced_motion="reduce"); pg = ctx.new_page(); pg.route("**/firebasejs/**", serve); pg.goto(URL)
    pg.wait_for_function("ideas.mode==='fb'", timeout=8000)
    pg.click("#botFab"); pg.fill("#botInput","רעיון משותף"); pg.keyboard.press("Enter")
    pg.wait_for_function("document.querySelectorAll('#botMsgs .bm.me').length===1")
    w = pg.evaluate("window.__fbWrites")
    if not any(x.startswith("suggestions/") for x in w): fails.append(f"idea not written to suggestions {w}")
    ctx.close()
    # #ideas opens the bot directly
    ctx = b.new_context(reduced_motion="reduce"); pg = ctx.new_page(); pg.route("**/firebasejs/**", lambda r: r.abort()); pg.goto(URL+"#ideas")
    pg.wait_for_timeout(300)
    if not pg.is_visible("#botPanel"): fails.append("#ideas did not open the bot")
    ctx.close()
    # inside Claude: the bot points to the shared site instead of keeping a separate list
    ctx = b.new_context(reduced_motion="reduce"); ctx.add_init_script("window.claude={use:async()=>null}")
    pg = ctx.new_page(); pg.goto(URL); pg.click("#botFab")
    href = pg.get_attribute("#botMsgs a.golink","href") if pg.query_selector("#botMsgs a.golink") else None
    if href != "https://leonavit.github.io/Endz-Music-Research/#ideas" or pg.is_visible("#botForm"): fails.append(f"Claude page bot should link to shared site ({href})")
    ctx.close(); b.close()
print("FAILS:", fails if fails else "none")
sys.exit(1 if fails else 0)
