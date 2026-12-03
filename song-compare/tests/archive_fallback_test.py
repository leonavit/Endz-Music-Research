"""Archive must never lose a comparison silently.

1. A slow account database that refuses writes: comparing before it is ready
   must still save the comparison in the browser.
2. A browser that blocks storage: the comparison is kept for the session and
   the page says so.
"""
import os, pathlib, sys
from playwright.sync_api import sync_playwright

URL = (pathlib.Path(__file__).resolve().parent.parent / "index.html").as_uri()
FAKE_DB = """
window.claude={use:(name)=>new Promise(r=>setTimeout(()=>{
  if(name==='db') r({collection:()=>({orderBy:()=>({limit:()=>({onSnapshot:(n)=>{setTimeout(()=>n({docs:[],metadata:{fromCache:false}}),50);return()=>{}}})}),
     doc:()=>({set:()=>Promise.reject({code:'invalid_argument',message:'no write'}),delete:()=>Promise.resolve()})})});
  else if(name==='user') r({id:async()=>'u1',can:async()=>null});
  else r(null);
},1500))};
"""
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--no-sandbox"])
    ctx = b.new_context(); ctx.add_init_script(FAKE_DB); pg = ctx.new_page(); pg.route("**/firebasejs/**", lambda r: r.abort()); pg.goto(URL)
    pg.click("#sampleBtn"); pg.click("#compareBtn")
    pg.wait_for_selector("#savedNote:has-text('נשמרה')", timeout=8000)
    if pg.inner_text("#archCount") != "1": fails.append("refused db write: not in archive list")
    if pg.evaluate("JSON.parse(localStorage.getItem('song-compare-archive-v1')||'[]').length") != 1: fails.append("refused db write: not saved locally")
    ctx2 = b.new_context(); ctx2.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('blocked','SecurityError')}})")
    pg2 = ctx2.new_page(); pg2.route("**/firebasejs/**", lambda r: r.abort()); pg2.goto(URL); pg2.click("#sampleBtn"); pg2.click("#compareBtn")
    pg2.wait_for_selector("#savedNote:has-text('נשמרה')", timeout=5000)
    if pg2.inner_text("#archCount") != "1": fails.append("blocked storage: not kept in memory")
    if "חוסם" not in pg2.evaluate("document.getElementById('archNote').textContent"): fails.append("blocked storage: no warning")
    b.close()
print("FAILS:", fails if fails else "none")
sys.exit(1 if fails else 0)
