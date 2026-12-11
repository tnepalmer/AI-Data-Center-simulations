#!/usr/bin/env python3
"""verify_asu.py <file> -- offline: decode every campus size with the page's own decoder (fzstd),
compare SHA-256 with the build, and check that charts, the one-line and the heatmap draw."""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
F = os.path.abspath(sys.argv[1]); want = json.load(open(os.path.splitext(F)[0] + ".sha256.json"))
JS = """async h=>{var s=document.getElementById('fpz-h'+h).textContent,bin=atob(s),u=new Uint8Array(bin.length);
for(var i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);var d=fzstd.decompress(u);
var x=await crypto.subtle.digest('SHA-256',d);return [...new Uint8Array(x)].map(b=>b.toString(16).padStart(2,'0')).join('')}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1440,'height':900})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'blob:', 'data:', 'about:')) else r.abort())
        await pg.goto('file://' + F); await pg.wait_for_timeout(9000)
        ok = True
        for h, sha in want.items():
            got = await pg.evaluate(JS, int(h)); ok &= (got == sha)
            print(h, 'halls', 'byte-exact' if got == sha else 'MISMATCH')
        fr = pg.frames[1]
        st = await fr.evaluate("""()=>({plots:document.querySelectorAll('.js-plotly-plot').length,
            oneline:!!document.querySelector('#d-b1'), heat:document.querySelectorAll('.heatmap-cell').length,
            rank:document.querySelectorAll('table tbody tr').length, plotly:(window.Plotly||{}).version})""")
        print(st, 'errors:', errs)
        await pg.screenshot(path=os.path.splitext(F)[0] + '_preview.png')
        await b.close(); sys.exit(0 if ok and not errs else 1)
asyncio.run(main())
