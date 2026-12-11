#!/usr/bin/env python3
"""verify_redesign.py <file> -- decode every campus size with the page's own decoder (fzstd) in a
headless browser, offline, and compare SHA-256 with what the build wrote.  pip install playwright"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
F = os.path.abspath(sys.argv[1]); want = json.load(open(os.path.splitext(F)[0] + ".sha256.json"))
JS = """async h=>{var s=document.getElementById('fpz-h'+h).textContent,bin=atob(s),u=new Uint8Array(bin.length);
for(var i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);var d=fzstd.decompress(u);
var x=await crypto.subtle.digest('SHA-256',d);return [...new Uint8Array(x)].map(b=>b.toString(16).padStart(2,'0')).join('')}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(('file:', 'blob:', 'data:', 'about:')) else r.abort())
        await pg.goto('file://' + F if not F.startswith('/') else 'file://' + F); await pg.wait_for_timeout(6000)
        ok = True
        for h, sha in want.items():
            got = await pg.evaluate(JS, int(h)); ok &= (got == sha)
            print(h, 'halls', 'byte-exact' if got == sha else 'MISMATCH')
        await b.close(); sys.exit(0 if ok else 1)
asyncio.run(main())
