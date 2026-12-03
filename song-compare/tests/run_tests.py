import sys, json, re, unicodedata
from playwright.sync_api import sync_playwright

import pathlib
PAGE = (pathlib.Path(__file__).resolve().parent.parent / "index.html").as_uri()

HE_WAIT = """השארתי לך אור במסדרון
ואת המפתח מתחת לעציץ
אם תבואי מאוחר בלילה
אל תדאגי, הכול עוד פתוח

מאז שעזבת הבית שקט מדי
הכיסא שלך עדיין ליד החלון
אני לא מכבה את המנורה
כי אולי מחר תחזרי

השארתי לך אור במסדרון
ואת המפתח מתחת לעציץ"""

HE_WAIT2 = """כל ערב אני עומדת בחלון
וסופרת את המכוניות בכביש
אמרת שתחזור לפני החורף
והחורף כבר כאן, ואין אותך

הצלחת שלך עוד על השולחן
אני מתגעגעת ולא מספרת לאף אחד
הדלת פתוחה כמו שהשארת
מחכה שתחזור הביתה

כל ערב אני עומדת בחלון
מחכה שתחזור הביתה"""

EN_A = """The train pulled out at seven
your suitcase in the rain
I stood there on the platform
and never felt the same

Now every station whistle
reminds me of that day
I'm sorry for the things I said
I'm sorry that you went away

Goodbye was just a word then
now it's the only one I know
the train pulled out at seven
and I just let you go"""

EN_B = """Highway lights and empty miles
I drove until the dawn
the radio was playing low
the song we danced upon

I keep a picture on the dash
of you in summer sun
I remember how you laughed
before the leaving had begun

Highway lights and empty miles
the road that took you home
I miss you more at every mile
I'm driving on alone"""

EN_TABLE = """I still set the table for two
your plate beside my own
the kettle sings at half past six
like you were never gone

Your coat still hangs behind the door
your keys are in the bowl
I leave the porch light on at night
in case you're coming home

I still set the table for two
I still set the table for two"""

MIXED = """Summer נגמר אבל אנחנו עוד כאן
turn it up, the DJ plays our song
על החוף עד הבוקר, sand between our toes
dance with me, we're never going home

כולם קופצים, hands up in the air
הים שר איתנו, the waves don't care
Turn it up, turn it up
אנחנו רוקדים עד שהשמש תעלה

Summer נגמר אבל אנחנו עוד כאן
dance with me, dance with me all night long"""

HE_PARTY = """הבאס עולה והמועדון מתמלא
כולם רוקדים, אף אחד לא עייף
שמים את השיר הכי חזק שיש
והלילה הזה רק מתחיל

ידיים למעלה, צועקים את המילים
מחר יש עבודה, אבל עכשיו מסיבה
הדיג'יי מעלה את הווליום
ואנחנו רוקדים עד הזריחה"""

EN_WORK = """Clock in at six, the factory hums
my hands are tired, the paycheck comes
too small to cover rent this month
I punch the time and swallow once

The foreman yells across the floor
I've heard it all a hundred times before
but I'll be back tomorrow at the gate
because the bills will never wait"""

CASES = [
    ("he_he",     HE_WAIT, HE_WAIT2),
    ("en_en",     EN_A, EN_B),
    ("he_en_same",HE_WAIT, EN_TABLE),
    ("mixed",     MIXED, HE_PARTY),
    ("different", HE_WAIT, EN_WORK),
]

def norm(s):
    s = re.sub(r"[֑-ׇ]", "", s.lower())
    s = re.sub(r"[’'`]", "", s)
    return re.sub(r"\s+", " ", s).strip()

fails = []
results = {}
with sync_playwright() as p:
    import os
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--no-sandbox"])
    pg = b.new_page()
    pg.route("**/firebasejs/**", lambda r: r.abort())  # never touch the live Firebase archive
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(PAGE)
    # sections closed by default, toggle opens, open state kept across comparisons
    pg.click("#sampleBtn")
    cnt = pg.evaluate("[getComputedStyle(document.querySelector('#countA .cw')).color, !!document.querySelector('#countA .cl')]")
    results["counter_colors"]=cnt
    if cnt[0] != "rgb(103, 232, 249)" or not cnt[1]: fails.append(f"counter colors wrong {cnt}")
    pg.click("#compareBtn"); pg.wait_for_selector("#scoreCard")
    st = pg.evaluate("[...document.querySelectorAll('details.sec')].map(d=>[d.dataset.sec,d.open])")
    results["sections_default"]=st
    if len(st)!=6 or any(o for _,o in st): fails.append(f"sections not closed by default {st}")
    if pg.is_visible("#sharedTable"): fails.append("shared table visible while closed")
    pg.click("details[data-sec=writer] > summary")
    if not pg.is_visible("#writer"): fails.append("toggle did not open writer")
    pg.click("#compareBtn"); pg.wait_for_selector("#savedNote")
    st2 = dict(pg.evaluate("[...document.querySelectorAll('details.sec')].map(d=>[d.dataset.sec,d.open])"))
    if not st2.get("writer") or st2.get("shared"): fails.append(f"open state not kept {st2}")
    pg.evaluate("localStorage.clear()"); pg.reload()
    OPENALL = lambda: pg.evaluate("document.querySelectorAll('details.sec').forEach(d=>d.open=true)")
    for name, a, bb in CASES:
        pg.fill("#songA", a); pg.fill("#songB", bb)
        ca = pg.inner_text("#countA"); cb = pg.inner_text("#countB")
        pg.click("#compareBtn")
        pg.wait_for_selector("#scoreCard, #errorBox", timeout=5000); OPENALL()
        if pg.query_selector("#errorBox"):
            fails.append(f"{name}: error box shown"); continue
        pct = pg.inner_text("#pct").strip()
        expl = pg.inner_text("#explanation").strip()
        quotes = pg.eval_on_selector_all("[data-song]", "els=>els.map(e=>[e.dataset.song,e.textContent])")
        lines = {"A":[norm(l) for l in a.split("\n") if l.strip()], "B":[norm(l) for l in bb.split("\n") if l.strip()]}
        bad = [q for s,q in quotes if norm(q) not in lines[s]]
        if bad: fails.append(f"{name}: quotes not in song: {bad}")
        if not expl: fails.append(f"{name}: empty explanation")
        nsugg = len(pg.query_selector_all("#suggestions > li"))
        rows = pg.eval_on_selector_all("#sharedTable tbody tr", "rs=>rs.map(r=>r.cells[0].innerText.split('\\n')[0])")
        m = re.match(r"(\d+)%", pct)
        results[name] = {"pct": pct, "score": int(m.group(1)) if m else None, "rows": rows, "sugg": nsugg,
                         "quotes": len(quotes), "counts": [ca, cb], "expl": expl}
        if nsugg > 3: fails.append(f"{name}: more than 3 suggestions")
        wcards = pg.eval_on_selector_all("#writer > .card", "cs=>cs.map(c=>({m:c.querySelectorAll('.m').length, t:c.querySelectorAll('ol.wtips > li').length, titles:[...c.querySelectorAll('ol.wtips > li > strong')].map(x=>x.textContent)}))")
        results[name]["writer"] = wcards
        if len(wcards)!=2 or any(c["m"]!=4 or c["t"]>4 for c in wcards): fails.append(f"{name}: writer section malformed {wcards}")
        if m is None: fails.append(f"{name}: no percent ({pct})")

    # ordering: close pair (same meaning, different words/languages) > different topics
    if results["he_en_same"]["score"] is not None and results["different"]["score"] is not None:
        if not results["he_en_same"]["score"] > results["different"]["score"]:
            fails.append("he_en_same not above different")
        if not results["he_he"]["score"] > results["different"]["score"]:
            fails.append("he_he not above different")

    # empty field
    pg.fill("#songA", ""); pg.fill("#songB", EN_A); pg.click("#compareBtn")
    pg.wait_for_selector("#inputNotice"); results["empty"] = pg.inner_text("#countA")

    # too short -> insufficient evidence, not 0%
    pg.fill("#songA", "שלום"); pg.fill("#songB", "hello there"); pg.click("#compareBtn")
    pg.wait_for_selector("#pct"); results["short"] = pg.inner_text("#pct")
    if "%" in results["short"]: fails.append("short input produced a percent")

    # technical failure -> error + retry, never 0%
    pg.evaluate("window.__forceEngineError = true")
    pg.fill("#songA", HE_WAIT); pg.fill("#songB", EN_TABLE); pg.click("#compareBtn")
    pg.wait_for_selector("#errorBox"); txt = pg.inner_text("#errorBox")
    if "0%" in txt.replace("זו לא תוצאה של 0% דמיון", ""): fails.append("error shows 0%")
    pg.evaluate("window.__forceEngineError = false")
    pg.click("#retryBtn"); pg.wait_for_selector("#scoreCard", timeout=5000); OPENALL()
    results["retry"] = pg.inner_text("#pct")

    # song sections (intro/verse/pre-chorus/chorus/bridge/outro)
    cases = {"[פזמון]":"chorus","[Chorus: Someone]":"chorus","(גשר)":"bridge","Verse 2:":"verse","[Pre-Chorus]":"pre",
             "[קדם פזמון]":"pre","פתיחה":"intro","[Outro]":"outro","בית":"verse","[Hook]":"chorus","סיום:":"outro",
             "ביתי שלי":None,"the chorus line goes here":None,"I built a bridge":None,"[גשר 2]":"bridge"}
    got = pg.evaluate("c=>Object.fromEntries(Object.keys(c).map(k=>[k,(SongEngine.sectionTag(k)||{}).type||null]))", cases)
    bad = {k:(v,got[k]) for k,v in cases.items() if got[k]!=v}
    if bad: fails.append(f"section tag parsing: {bad}")
    TAGGED = "[פתיחה]\nשקט בחדר\n\n[בית]\nאני הולך לאט\nבדרך שלי\n[קדם פזמון]\nועוד רגע\nזה מגיע\n[פזמון]\nתחזרי אליי\nתחזרי אליי\n\n[גשר]\nאולי מחר\n\n[סיום]\nשקט בחדר"
    pg.fill("#songA", TAGGED); pg.fill("#songB", EN_TABLE)
    if "6 תגיות" not in pg.inner_text("#countA") or "9 שורות" not in pg.inner_text("#countA"): fails.append(f"tag lines counted as lyrics: {pg.inner_text('#countA')}")
    pg.click("#compareBtn"); pg.wait_for_selector("#scoreCard"); OPENALL()
    flowA = pg.eval_on_selector_all("#svA .flow .secl", "x=>x.map(e=>e.textContent)")
    flowB = pg.eval_on_selector_all("#svB .flow .secl", "x=>x.map(e=>e.textContent)")
    results["sections"]={"A":flowA,"B":flowB}
    if flowA != ["פתיחה","בית 1","קדם פזמון","פזמון","גשר","סיום"]: fails.append(f"section flow A wrong {flowA}")
    if "פזמון" not in flowB: fails.append(f"auto chorus not detected in B {flowB}")
    if "[Chorus]" not in pg.input_value("#songB"): fails.append("song B was not auto-wrapped on compare")
    # paste wraps immediately; undo restores the original
    pg.evaluate("t=>{const a=document.getElementById('songB'); a.value=t; a.dataset.nowrap=''; a.dispatchEvent(new Event('input')); a.dispatchEvent(new Event('paste'));}", EN_TABLE)
    pg.wait_for_function("document.getElementById('songB').value.startsWith('[')")
    wrapped = pg.input_value("#songB")
    struct = pg.inner_text("#structB")
    results["wrap_on_paste"]={"head":wrapped.split("\n")[:3], "struct":struct}
    if "פזמון" not in struct: fails.append(f"structure strip missing: {struct}")
    pg.click("#structB button[data-undo]")
    if pg.input_value("#songB") != EN_TABLE: fails.append("undo wrap did not restore original")
    pg.click("#compareBtn"); pg.wait_for_selector("#scoreCard")
    if pg.input_value("#songB") != EN_TABLE: fails.append("compare re-wrapped after undo")
    refs = pg.eval_on_selector_all("[data-song=A] + .ref", "x=>x.map(e=>e.textContent)")
    if refs and not any(r.split(",")[0] in ("פתיחה","בית 1","קדם פזמון","פזמון","גשר","סיום") for r in refs): fails.append(f"refs not using section labels {refs}")
    # automatic structure detection (no tags)
    songs = {
    "pop_full": """שקט בחדר
    רק אני והחלון
    
    אני קם בבוקר
    והכוס שלך עוד כאן
    אני שותה לאט
    כאילו יש זמן
    
    ועוד רגע זה בא
    אני מרגיש את זה
    
    תחזרי אליי הלילה
    האור עוד דולק
    תחזרי אליי הלילה
    הדלת פתוחה
    
    אני יוצא לרחוב
    כל פנים מזכירות
    את הדרך שהלכנו
    בין הבתים הישנים
    
    ועוד רגע זה בא
    אני מרגיש את זה
    
    תחזרי אליי הלילה
    האור עוד דולק
    תחזרי אליי הלילה
    הדלת פתוחה
    
    אולי זה לא יקרה
    אולי רק אני מחכה
    אבל השמיים זזים
    ומשהו מתחיל
    
    תחזרי אליי הלילה
    האור עוד דולק
    תחזרי אליי הלילה
    הדלת פתוחה
    
    האור עוד דולק""",
    "no_blanks": """I wake up at seven
    the kettle starts to sing
    your cup is on the counter
    I don't touch a thing
    come back home tonight
    the porch light's burning bright
    come back home tonight
    I left the door unlocked
    I drive the empty highway
    the radio is low
    I count the passing mile signs
    there's nowhere else to go
    come back home tonight
    the porch light's burning bright
    come back home tonight
    I left the door unlocked""",
    "chorus_variation": """We ran through the rain
    laughing at the sky
    
    Hold on, hold on to me
    don't let the night end
    hold on, hold on to me
    my only friend
    
    Years went by so fast
    we never said goodbye
    
    Hold on, hold on to me
    don't let the morning end
    hold on, hold on to me
    my only friend""",
    "no_structure": """Line one of a poem
    line two of a poem
    
    Another stanza here
    with nothing that repeats
    
    And a final thought
    that ends the piece""",
    }
    expect = {"pop_full":["פתיחה","בית 1","קדם פזמון","פזמון","בית 2","קדם פזמון","פזמון","גשר","פזמון","סיום"],
              "no_blanks":["בית 1","פזמון","בית 2","פזמון"],
              "chorus_variation":["בית 1","פזמון","בית 2","פזמון"],
              "no_structure":None}
    for k,v in songs.items():
        r=pg.evaluate("t=>{const p=SongEngine.parseSong(t);return {plain:p.sections.plain, s:p.sections.map(x=>x.label)}}", v)
        if expect[k] is None:
            if not r["plain"]: fails.append(f"structure {k}: expected no labels, got {r['s']}")
        elif r["plain"] or r["s"]!=expect[k]: fails.append(f"structure {k}: {r['s']}")
    results["structure_auto"]="checked"
    # toolbar inserts a tag at the start of the caret line
    pg.fill("#songA", "שורה אחת\nשורה שתיים")
    pg.evaluate("()=>{const t=document.getElementById('songA'); t.focus(); t.setSelectionRange(12,12);}")
    if pg.is_visible("#tagbarA"): fails.append("manual tag bar should be hidden by default")
    pg.click(".tagtoggle[data-bar=tagbarA]")
    if not pg.is_visible("#tagbarA") or pg.get_attribute(".tagtoggle[data-bar=tagbarA]","aria-expanded")!="true": fails.append("tag toggle did not open the bar")
    pg.evaluate("()=>{const t=document.getElementById('songA'); t.focus(); t.setSelectionRange(12,12);}")
    pg.click(".tagbar[data-for=songA] button[data-tag='פזמון']")
    v = pg.input_value("#songA")
    results["tag_insert"]=v
    if v != "שורה אחת\n\n[פזמון]\nשורה שתיים": fails.append(f"tag insert wrong: {v!r}")

    # highlighting + archive
    pg.evaluate("localStorage.clear()"); pg.reload()
    pg.fill("#songA", HE_WAIT); pg.fill("#songB", HE_WAIT2); pg.click("#compareBtn")
    pg.wait_for_selector("#savedNote:has-text('נשמרה')", timeout=5000); OPENALL()
    hl = pg.evaluate("""()=>({c:document.querySelectorAll('#svA .w.c').length,
      rh:document.querySelectorAll('.sv .w.rh').length, sh:document.querySelectorAll('.sv .w.sh').length,
      rp:document.querySelectorAll('.sv .w.rp').length, lg:document.querySelectorAll('#legend .lg').length,
      shWords:[...document.querySelectorAll('#svA .w.sh')].map(e=>e.textContent),
      rhymes:[...document.querySelectorAll('#svA .ln')].filter(l=>l.querySelector('.rb')).map(l=>l.textContent)})""")
    results["highlight"]=hl
    if hl["c"]==0 or hl["sh"]==0 or hl["lg"]==0: fails.append("highlight layers missing")
    pg.uncheck("#layers input[data-layer=themes]")
    if pg.evaluate("document.getElementById('svA').classList.contains('on-themes')"): fails.append("toggle failed")
    pg.fill("#songA", MIXED); pg.fill("#songB", HE_PARTY); pg.click("#compareBtn")
    pg.wait_for_selector("#savedNote:has-text('נשמרה')", timeout=5000); OPENALL()
    n = pg.eval_on_selector_all("#archList .arow", "r=>r.length")
    results["archive_count"]=n
    if n!=2: fails.append(f"archive count {n}")
    rh = pg.evaluate("""()=>({row:[...document.querySelectorAll('#archList .rg')].map(g=>g.innerText.replace(/\\s+/g,' ')),
       bank:[...document.querySelectorAll('#rhymeBankList .rg')].map(g=>g.innerText.replace(/\\s+/g,' '))})""")
    results["archive_rhymes"]=rh
    if not rh["row"] or not rh["bank"]: fails.append("rhyme chips missing in archive")
    # every rhyme word shown must be the last word of a real line in that archive's songs
    words = pg.eval_on_selector_all("#archList .rw", "w=>w.map(x=>x.firstChild.textContent)")
    alltext = HE_WAIT+"\n"+HE_WAIT2+"\n"+MIXED+"\n"+HE_PARTY
    ends = {l.strip().split()[-1].strip(",.!?") for l in alltext.split("\n") if l.strip()}
    bad=[w for w in words if w.strip(",.!?") not in ends]
    if bad: fails.append(f"rhyme words not line endings: {bad}")
    pg.reload(); pg.wait_for_selector("#archList .arow", state="attached"); OPENALL()
    if pg.eval_on_selector_all("#archList .arow", "r=>r.length")!=2: fails.append("archive not persisted")
    pg.click("#archList .arow:nth-child(2) button[data-act=open]")
    pg.wait_for_selector("#scoreCard"); OPENALL()
    if pg.input_value("#songA")!=pg.evaluate("t=>SongEngine.autoWrap(t)", HE_WAIT): fails.append("open from archive did not restore")
    results["reopened"]=pg.inner_text("#pct")
    pg.fill("#archSearch","DJ")
    results["search"]=pg.eval_on_selector_all("#archList .arow", "r=>r.length")
    pg.fill("#archSearch","")
    pg.click("#archList .arow:nth-child(1) button[data-act=del]")
    pg.click("#archList .arow:nth-child(1) button[data-act=del]")
    results["after_delete"]=pg.eval_on_selector_all("#archList .arow", "r=>r.length")
    if results["after_delete"]!=1: fails.append("delete failed")

    # song names
    pg.fill("#nameA", "אור במסדרון"); pg.fill("#nameB", "Table <for> Two")
    pg.fill("#songA", HE_WAIT); pg.fill("#songB", EN_TABLE); pg.click("#compareBtn")
    pg.wait_for_selector("#savedNote:has-text('נשמרה')", timeout=5000); OPENALL()
    th = pg.eval_on_selector_all("#sharedTable th", "t=>t.map(x=>x.textContent)")
    sv = pg.inner_text("#songsView")
    arch = pg.inner_text("#archList")
    results["names"] = {"th": th, "arch_has": "Table <for> Two" in arch}
    if "אור במסדרון" not in th or "Table <for> Two" not in th: fails.append(f"names missing in table header {th}")
    if "Table <for> Two" not in sv: fails.append("name missing in songs view (or not escaped as text)")
    if not results["names"]["arch_has"]: fails.append("name missing in archive")
    pg.fill("#archSearch", "table <for>")
    if pg.eval_on_selector_all("#archList .arow", "r=>r.length") != 1: fails.append("archive search by name failed")
    pg.fill("#archSearch", "")
    pg.fill("#nameA", ""); pg.fill("#nameB", "")
    pg.click("#archList .arow:nth-child(1) button[data-act=open]"); pg.wait_for_selector("#scoreCard"); OPENALL()
    if pg.input_value("#nameB") != "Table <for> Two": fails.append("name not restored from archive")
    pg.fill("#nameA", ""); pg.fill("#nameB", "")

    pg.fill("#songA", HE_WAIT); pg.fill("#songB", EN_TABLE); pg.click("#compareBtn")
    pg.wait_for_selector("#scoreCard"); OPENALL()
    pg.set_viewport_size({"width": 1200, "height": 1800})
    pg.screenshot(path=str(pathlib.Path(__file__).resolve().parent / "he_en.png"), full_page=True)
    if errors: fails.append(f"page errors: {errors}")
    b.close()

print(json.dumps(results, ensure_ascii=False, indent=1))
print("FAILS:", fails if fails else "none")
