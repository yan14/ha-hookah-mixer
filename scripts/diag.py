import sys,traceback; sys.path.insert(0,"scripts")
from pathlib import Path
from browser_test import *
import browser_test as B
tz,slow,site=sys.argv[1],int(sys.argv[2]),sys.argv[3]
with served(Path(site)) as url, sync_playwright() as p:
    b=p.chromium.launch()
    for name,(w,h,l,dark,touch) in SCREENS.items():
        c=b.new_context(viewport={"width":w,"height":h},locale="de-DE" if l=="de" else "en-US",has_touch=touch,is_mobile=touch,timezone_id=tz)
        d=Dashboard(c.new_page(),url)
        if slow>1: c.new_cdp_session(d.page).send("Emulation.setCPUThrottlingRate",{"rate":slow})
        d.open()
        try: B.compact_mixes(d); print(name,"ok")
        except Exception: print(name,traceback.format_exc()[-900:]); print(d.ask("[e._s.mixOpen, e._s.tab, e._s.imOpen, document.documentElement.scrollWidth, innerWidth, [...e.shadowRoot.querySelectorAll(\".mxr\")].map((x)=>x.innerText.slice(0,60))]"), d.el("[data-a=imToggle]").bounding_box() if d.el("[data-a=imToggle]").count() else None)
        c.close()
