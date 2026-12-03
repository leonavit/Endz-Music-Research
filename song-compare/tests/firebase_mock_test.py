"""Shared Firebase archive (no sign-in), with a fake Firebase SDK served locally.

Checks: shared mode is used without sign-in, writes go to public_comparisons,
saved comparisons appear in the list, and a write the server never confirms
(weak connection) still reports 'will sync' instead of hanging.
"""
import os, pathlib, sys
from playwright.sync_api import sync_playwright

URL = (pathlib.Path(__file__).resolve().parent.parent / "index.html").as_uri()
APP = "export const initializeApp=()=>({});"
AUTH = """export const getAuth=()=>({}); export const getRedirectResult=async()=>null;
export class GoogleAuthProvider{}; export const signInWithPopup=async()=>{}; export const signInWithRedirect=async()=>{}; export const signOut=async()=>{};
export const onAuthStateChanged=(a,cb)=>{ setTimeout(()=>cb(null),20); return ()=>{}; };"""
FS = """const store=new Map(); const subs=[]; window.__fbWrites=[];
const emit=()=>{ const docs=[...store.entries()].map(([id,d])=>({id,data:()=>d})).sort((a,b)=>b.data().createdAt-a.data().createdAt); subs.forEach(f=>f({docs})); };
export const getFirestore=()=>({});
export const collection=(db,...p)=>({path:p.join('/')});
export const doc=(c,id)=>({path:c.path+'/'+id,id});
export const setDoc=(r,d)=>{ window.__fbWrites.push(r.path); store.set(r.id,d); emit(); return window.__fbHang? new Promise(()=>{}) : Promise.resolve(); };
export const deleteDoc=async(r)=>{ store.delete(r.id); emit(); };
export const query=(c)=>c; export const orderBy=()=>0; export const limit=()=>0;
export const onSnapshot=(q,next)=>{ subs.push(next); if(!window.__fbNoServer) setTimeout(emit,10); return ()=>{}; };"""

def serve(route):
    u = route.request.url
    body = APP if "firebase-app" in u else AUTH if "firebase-auth" in u else FS
    route.fulfill(status=200, content_type="application/javascript", body=body, headers={"Access-Control-Allow-Origin": "*"})

if __name__ == "__main__":
    fails = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--no-sandbox"])
        for hang in (False, True):
            ctx = b.new_context(); pg = ctx.new_page(); pg.route("**/firebasejs/**", serve)
            if hang: pg.add_init_script("window.__fbHang=true")
            pg.goto(URL); pg.wait_for_function("window.archive && archive.mode==='fb'", timeout=5000)
            pg.click("#sampleBtn"); pg.click("#compareBtn")
            want = "תסונכרן" if hang else "נשמרה בארכיון"
            pg.wait_for_selector(f"#savedNote:has-text('{want}')", timeout=10000)
            writes = pg.evaluate("window.__fbWrites")
            if not writes or not all(w.startswith("public_comparisons/") for w in writes): fails.append(f"hang={hang}: wrong write path {writes}")
            if pg.inner_text("#archCount") != "1": fails.append(f"hang={hang}: archive list not updated")
            pg.evaluate("document.querySelector('details[data-sec=archive]').open=true")
            if "ארכיון משותף" not in pg.inner_text("#acct"): fails.append(f"hang={hang}: shared-archive label missing")
            ctx.close()
        # server never answers: after 10s the page explains and falls back to the browser
        ctx = b.new_context(); pg = ctx.new_page(); pg.route("**/firebasejs/**", serve)
        pg.add_init_script("window.__fbNoServer=true"); pg.goto(URL)
        pg.wait_for_function("archive.mode==='local'", timeout=15000)
        if "אין חיבור לארכיון" not in pg.evaluate("document.getElementById('archNote').textContent"): fails.append("no-server: missing explanation")
        ctx.close()
        b.close()
    print("FAILS:", fails if fails else "none")
    sys.exit(1 if fails else 0)
