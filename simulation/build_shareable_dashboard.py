#!/usr/bin/env python3
"""
build_shareable_dashboard.py -- ONE standalone dashboard for the team, every campus size clickable.

Nathan, 18 Oct 2026: "a standalone version of the dashboard that has the track G sizing that is
clickable so I can share it with the team", with the Track G part renamed to the data center
campus size.

    python build_shareable_dashboard.py               # build (packs any size whose source changed)
    python build_shareable_dashboard.py --only 9      # pack one size into the cache and stop
                                                      # (each pack is ~25 s; use this where a
                                                      #  command is time-limited)

  -> ../Final Products/SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html   (~8 MB, works offline)

Inputs (read-only):
  dashboard_v13_combined_h{6..11}.html     the six per-size explorers (same code, own data)
  dashboard_v13_trackG_sizing.html         the campus-size page (Track G)
  ../Final Products/SMR_BESS_Campus_Plot_Plans_A9_2_STANDALONE.html
  full/plotly-2.35.2.min.js                the exact plotly the explorer targets
  full/fzstd-0.1.1.umd.js                  zstd decoder, pure JS, 8 kB, MIT (Arjun Barrett)

Why it is small: each explorer is ~95 MB, but its run records repeat heavily, so zstd with
long-distance matching packs each one to under 1 MB (gzip's 32 kB window only reaches 4:1).
The page carries the six packed explorers as base64 and unpacks ONE at a time in the browser
into a blob iframe, so memory holds one size, never six.

Byte-exact: every payload is decompressed here and its SHA-256 checked against the patched
source before the page is written.  It is a COPY -- re-run after every dashboard rebuild.

Compression backend: the `zstandard` package (pip install zstandard) or, failing that, the
`zstd` command-line tool.  Packed payloads are cached in _build_shareable/ keyed by the
SHA-256 of the patched source, so an unchanged size is never re-packed.
"""
import argparse, base64, glob, hashlib, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FP = os.path.join(os.path.dirname(HERE), "Final Products")
WINDOW_LOG = 26   # see zpack(): fzstd 0.1.1 mis-decodes 27
_SHA = {}         # n -> sha256 of the patched source, for js_verify()
CACHE = os.path.join(HERE, "_build_shareable_w26")   # new key: the old cache holds w27 payloads
HALLS = (6, 7, 8, 9, 10, 11)
sys.path.insert(0, HERE)
import team_edits as TE   # 29 Oct 2026: team-copy presentation edits (see that file)
DEFAULT_HALL = 8
OUT = os.path.join(FP, "SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html")
BASIS = ("Final results: the Track&nbsp;R re-sweep of 26&nbsp;Oct&nbsp;2026 "
         "(9,018 records, physics aee83053b6, the expert panel&rsquo;s model fixes in). Scores are points of 100.")


# 29 Oct 2026: the framed pages reported document.scrollHeight, which can never be less than the
# frame itself; the parent then set the frame 4 px taller, the page reported that, and so on --
# every framed tab grew without end and the page "kept scrolling".  Report the content's own
# bottom edge instead, and let the parent ignore changes under 3 px.
CONTENT_H_JS = ("function CONTENT_H(){var b=document.body,m=0,k=b.children;for(var i=0;i<k.length;i++){var e=k[i];"
                "if(e.tagName==='SCRIPT'||e.tagName==='STYLE')continue;var r=e.getBoundingClientRect();"
                "m=Math.max(m,r.bottom+window.pageYOffset+(parseFloat(getComputedStyle(e).marginBottom)||0));}"
                "var bs=getComputedStyle(b);return Math.ceil(m+(parseFloat(bs.paddingBottom)||0)+(parseFloat(bs.marginBottom)||0));}")


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        return f.read()


def rep(t, old, new, count=1):
    c = t.count(old)
    assert c == count, ("expected %d, found %d" % (count, c), old[:100])
    return t.replace(old, new)


def rsub(t, pat, new, count):
    out, n = re.subn(pat, new, t)
    assert n == count, ("expected %d, found %d" % (count, n), pat[:100])
    return out


def opt(t, old, new):
    return t.replace(old, new) if old in t else t


# ---------------------------------------------------------------- compression backend
try:
    import zstandard as _zs
except ImportError:
    _zs = None


def zpack(b):
    if _zs is not None:
        # 29 Oct 2026: window_log 26, no long-distance mode.  fzstd 0.1.1 (the browser
        # decoder this page ships) silently CORRUPTS frames with a 128 MB window: the
        # 27/LDM build decoded wrong at 7, 8, 9 and 11 halls (the explorer's data script
        # broke, so its dropdowns were empty).  Python's round-trip check could not see it.
        # 64 MB windows decode byte-exact in fzstd; js_verify() below now checks that.
        prm = _zs.ZstdCompressionParameters.from_level(19, window_log=WINDOW_LOG,
                                                       write_content_size=True, threads=-1)
        return _zs.ZstdCompressor(compression_params=prm).compress(b)
    if not shutil.which("zstd"):
        sys.exit("need the zstandard package (pip install zstandard) or the zstd tool")
    # --stream-size puts the decompressed size in the frame header.  Without it (stdin input)
    # the browser decoder has to grow its buffer as it goes: 24 s per size instead of ~1 s.
    return subprocess.run(["zstd", "-19", f"--long={WINDOW_LOG}", "-T0", "-q", "-c", f"--stream-size={len(b)}"],
                          input=b, stdout=subprocess.PIPE, check=True).stdout


def has_content_size(z):
    """True when the zstd frame header records the decompressed size (RFC 8878 s3.1.1.1)."""
    assert z[:4] == b"\x28\xb5\x2f\xfd", "not a zstd frame"
    fhd = z[4]
    return (fhd >> 6) != 0 or bool(fhd & 0x20)


def zunpack(b):
    if _zs is not None:
        return _zs.ZstdDecompressor(max_window_size=2 ** 27).decompress(b)
    return subprocess.run(["zstd", "-d", "--long=27", "-q", "-c"], input=b,
                          stdout=subprocess.PIPE, check=True).stdout


# ---------------------------------------------------------------- one explorer, patched
HELPER = r"""<script>
/* shareable build: links between sizes and tabs go to the parent page; selection carries over */
(function(){
  function P(m){ try{ parent.postMessage(m,'*'); }catch(e){} }
  var sw=document.getElementById('archSwitch');
  function arch(){ return sw && sw.getAttribute('aria-checked')==='true' ? 'B' : 'A'; }
  function cur(){
    var o=smrSelect.selectedOptions[0];
    return {smr:smrSelect.value, smrText:o?o.textContent:'', fast:fastSelect.value,
            ess:essSelect.value, scen:scenarioSelect.value, arch:arch()};
  }
  document.addEventListener('click', function(e){
    var a=e.target.closest('[data-fphall],[data-fpgo]'); if(!a) return;
    e.preventDefault();
    if(a.dataset.fphall) P({fp:'hall', h:+a.dataset.fphall, c:cur()});
    else P({fp:'go', v:a.dataset.fpgo, c:cur()});
  });
  function report(){ P({fp:'case', c:cur()}); }
  ['smrSelect','fastSelect','essSelect','scenarioSelect'].forEach(function(id){
    document.getElementById(id).addEventListener('change', report); });
  if(sw) sw.addEventListener('click', function(){ setTimeout(report,0); });
  function has(sel,v){ return Array.prototype.some.call(sel.options,function(o){ return o.value===v && !o.disabled; }); }
  window.addEventListener('message', function(e){
    var d=e.data; if(!d||d.fp!=='carry'||!d.c) return; var c=d.c;
    if(c.arch && arch()!==c.arch && sw) sw.click();
    if(c.smr && has(smrSelect,c.smr)) smrSelect.value=c.smr;
    else if(c.r){ var rx=new RegExp(c.r.split('-')[0],'i');
      Array.prototype.some.call(smrSelect.options,function(o){ if(rx.test(o.value)||rx.test(o.textContent)){ smrSelect.value=o.value; return true; } }); }
    if(c.fast && has(fastSelect,c.fast)) fastSelect.value=c.fast;
    var ess=c.ess;
    if(ess && /Grid-forming/.test(ess)){   /* each size has its own minimum inverter */
      var g=combos.filter(function(k){ return k.smr===smrSelect.value && /Grid-forming/.test(k.ess); });
      if(g.length) ess=g[0].ess; }
    if(ess && has(essSelect,ess)) essSelect.value=ess;
    if(c.scen && has(scenarioSelect,c.scen)) scenarioSelect.value=c.scen;
    scenarioSelect.dispatchEvent(new Event('change'));
  });
  P({fp:'ready', c:cur()});
})();
</script>
"""

CHIP_PLOT = ('<a href="#" data-fpgo="plot" style="padding:3px 9px;border-radius:5px;'
             'border:1px solid #f0883e;color:#f0883e;text-decoration:none">Plot plan &rarr;</a>')


def patch_hall(n):
    s = read(os.path.join(HERE, f"dashboard_v13_combined_h{n}.html"))
    # plotly is unpacked once by the parent and spliced in at this marker
    s = rsub(s, r'<script src="https://cdn\.jsdelivr\.net/npm/plotly\.js@2\.35\.2/dist/plotly\.min\.js"[^>]*></script>',
             "<!--__FP_PLOTLY__-->", 1)
    # the size chips switch sizes inside this one page
    s = rsub(s, r'<a href="dashboard_v13_combined_h(\d+)\.html" style="([^"]*)">(\d+) halls</a>',
             r'<a href="#" data-fphall="\1" style="\2">\3 halls</a>', 5)
    s = rsub(s, r'<a href="dashboard_v13_trackG_sizing\.html" style="([^"]*)">Track&nbsp;G sizing &rarr;</a>',
             r'<a href="#" data-fpgo="sizing" style="\1">Campus size &rarr;</a> ' + CHIP_PLOT, 1)
    if n == 8:
        s = rep(s, '8 halls is the sweep of record (unchanged; its own page is <a href="dashboard_v13_combined.html" '
                   'style="color:#39d0d8">dashboard_v13_combined.html</a>).',
                '8 halls is the sweep of record. How the results change with campus size is on the '
                '<a href="#" data-fpgo="sizing" style="color:#3fb950">Data center campus size</a> tab.')
    else:
        s = rep(s, "Track&nbsp;G catalogue sweep:", "Campus-size catalogue sweep:")
    s = TE.explorer(s, n)
    i = s.rindex("</body>")
    s = s[:i] + HELPER + s[i:]
    assert "Track&nbsp;G sizing" not in s
    return s.encode("utf-8")


def packed(n, force=False):
    """(base64 payload, raw size) for one size, from the cache when the source is unchanged."""
    raw = patch_hall(n)
    sha = hashlib.sha256(raw).hexdigest()
    os.makedirs(CACHE, exist_ok=True)
    zp, sp = os.path.join(CACHE, f"h{n}.zst"), os.path.join(CACHE, f"h{n}.sha256")
    z = None
    if not force and os.path.isfile(zp) and os.path.isfile(sp) and open(sp).read().strip() == sha:
        z = open(zp, "rb").read()
        if not has_content_size(z):
            z = None
    if z is None:
        z = zpack(raw)
        open(zp, "wb").write(z)
        open(sp, "w").write(sha)
    assert has_content_size(z), f"h{n}: frame header lacks the decompressed size"
    assert hashlib.sha256(zunpack(z)).hexdigest() == sha, f"h{n}: payload does not round-trip"
    _SHA[n] = sha
    print(f"  {n:>2} halls  {len(raw)/1e6:6.1f} MB -> {len(z)/1e6:5.2f} MB  sha {sha[:12]}  round-trip ok")
    return base64.b64encode(z).decode("ascii"), len(raw)


# ---------------------------------------------------------------- campus-size page
def sizing_page():
    z = read(os.path.join(HERE, "dashboard_v13_trackG_sizing.html"))
    z = rep(z, '<html lang="en">', '<html lang="en" data-theme="dark">')
    z = rep(z, "<title>Track G — Storage Sized to the Reactor · v13</title>",
            "<title>Data Center Campus Size — Storage Sized to the Reactor · v13</title>")
    z = rep(z, "<h1>Track G — storage sized to the reactor</h1>",
            "<h1>Data center campus size — storage sized to the reactor</h1>")
    # stale prose from before the A1.9 basis (as in build_final_dashboard.py)
    z = opt(z, "A hall is 31.25&nbsp;MW of facility load.", "A hall is 29.66&nbsp;MW of facility load.")
    z = opt(z, "The 250&nbsp;MW results of record are unchanged.", "The 8-hall sweep of record (237.29&nbsp;MW) is unchanged.")
    z = opt(z, "at the 250&nbsp;MW record configuration", "at the 8-hall record configuration")
    z = opt(z, '" — the 250 MW record"', '" — the 8-hall record"')
    z = opt(z, "□ = 8 halls, the 250 MW record", "□ = 8 halls, the record")
    # every size now opens inside this page, carrying the reactor and architecture across
    z = rep(z, 'const cat=p.catalogue?`<a href="${p.catalogue}">open the ${S.h}-hall dashboard (catalogue + grid-forming) →</a>`:"";',
            "const cat=`<a href=\"#\" onclick=\"parent.postMessage({fp:'hall',h:${S.h},c:{r:'${S.r}',arch:'${S.a}'}},'*');return false;\">"
            "open the ${S.h}-hall configuration explorer (catalogue + grid-forming) →</a>`;"
            "const pcat=`<br><a href=\"#\" onclick=\"parent.postMessage({fp:'plot',r:'${S.r}',h:${S.h},a:'${S.a}'},'*');return false;\">"
            "see the plot plan for this case →</a>`;")
    z = rep(z, "${reco}<br>${cat}`]", "${reco}<br>${cat}${pcat}`]")
    # Nathan, 13 Oct 2026: no single campus size is chosen -- all sizes stay on the dashboard.
    # Drop the leftover "recommended" marks (tile badge and cost-chart label).
    z = rep(z, 'const RECO = {"NuScale":9};', "const RECO = {};")
    z = opt(z, 'const reco=RECO[S.r]===S.h?` <span class="st" style="color:var(--good)">✔ recommended</span>`:"";',
            'const reco="";')
    z = opt(z, 'const nu9=D.points["NuScale|9"]; el(s,"text",{x:X(nu9.frac*100),y:Y(nu9[k][1])-14,'
               '"text-anchor":"middle",class:"lab"},"recommended");', "")
    assert "recommended" not in z.lower()
    z = TE.sizing(z)
    z = rep(z, "</body>", '<script>' + CONTENT_H_JS + '(function(){function h(){parent.postMessage({fp:"h",v:CONTENT_H()},"*")}'
            'addEventListener("load",h);addEventListener("resize",h);try{new ResizeObserver(h).observe(document.body)}catch(e){}setTimeout(h,300);})();</script>\n</body>')
    return z


def plot_page():
    pp = read(os.path.join(FP, "SMR_BESS_Campus_Plot_Plans_A9_2_STANDALONE.html"))
    assert "function render()" in pp and "let S =" in pp
    pp = TE.plot(pp)
    return ('<!doctype html>\n<html lang="en" data-theme="dark">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n</head>\n<body>\n' + pp +
            '\n<script>' + CONTENT_H_JS + '(function(){function h(){parent.postMessage({fp:"h",v:CONTENT_H()},"*")}'
            'addEventListener("load",h);addEventListener("resize",h);try{new ResizeObserver(h).observe(document.body)}catch(e){}setTimeout(h,300);'
            'addEventListener("message",function(e){var d=e.data;if(!d||d.fp!=="select")return;var k=d.r+"|"+d.h+"|"+d.a;'
            'if(D.cases[k]){S={r:d.r,h:+d.h,a:d.a};render();}});})();</script>\n</body>\n</html>\n')


def map_page():
    """Project map tab (29 Oct 2026): the newest Final Products/SMR_BESS_Project_Map_RevNN_STANDALONE.html."""
    maps = glob.glob(os.path.join(FP, "SMR_BESS_Project_Map_Rev*_STANDALONE.html"))
    rev = lambda p: int(re.search(r"_Rev(\d+)_", p).group(1))
    p = max(maps, key=rev)
    print("project map:", os.path.basename(p))
    return read(p), rev(p)


def basis_page():
    """Design basis tab (28 Oct 2026): gen_design_basis.py's page, framed."""
    b = read(os.path.join(HERE, "dashboard_v13_design_basis.html"))
    b = rep(b, '<html lang="en">', '<html lang="en" data-theme="dark">')
    return rep(b, "</body>", '<script>' + CONTENT_H_JS + '(function(){function h(){parent.postMessage({fp:"h",v:CONTENT_H()},"*")}'
               'addEventListener("load",h);addEventListener("resize",h);try{new ResizeObserver(h).observe(document.body)}catch(e){}setTimeout(h,300);})();</script>\n</body>')


def js_str(t):
    return json.dumps(t).replace("</", "<\\/")


# ---------------------------------------------------------------- the page
PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SMR + BESS Microgrid Dashboard — v13 · all campus sizes</title>
<style>
:root{--bg:#0b0e13;--panel:#111827;--line:#263354;--ink:#e4e8f1;--mute:#94a3c0;--acc:#39d0d8}
html,body{margin:0;background:var(--bg);color:var(--ink)}
#fpTabs{position:sticky;top:0;z-index:50;display:flex;gap:6px;flex-wrap:wrap;align-items:center;
  padding:10px 18px;background:var(--bg);border-bottom:1px solid var(--line);font:13px/1.4 -apple-system,"Segoe UI",sans-serif}
#fpTabs .t{font:inherit;font-weight:600;color:var(--mute);background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:6px 14px;cursor:pointer}
#fpTabs .t:hover{color:var(--ink)}
#fpTabs .t.on{color:var(--bg);background:var(--acc);border-color:var(--acc)}
#fpTabs .ttl{font-weight:700;margin-right:10px}
#fpTabs .basis{flex:1 1 260px;text-align:right;color:#e3b341;font-size:12px}
#viewExplorer{position:relative}
#explorerFrame{display:block;width:100%;border:0;height:calc(100vh - var(--navh,52px));background:#0d1117}
#viewSizing iframe,#viewPlot iframe,#viewBasis iframe{display:block;width:100%;border:0;min-height:100vh;background:#0d0d0d}
#mapFrame{display:block;width:100%;border:0;height:calc(100vh - var(--navh,52px));background:#0e1116}
#fpLoading{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:rgba(11,14,19,.92);
  font:15px/1.5 -apple-system,"Segoe UI",sans-serif;color:var(--ink);z-index:5}
#fpLoading[hidden]{display:none}
#fpLoading .box{padding:18px 24px;border:1px solid var(--line);border-radius:10px;background:var(--panel);max-width:520px}
#fpLoading .err{color:#f85149}
</style>
</head>
<body>
<nav id="fpTabs" aria-label="Dashboard views">
  <span class="ttl">SMR + BESS Microgrid &mdash; v13</span>
  <button type="button" class="t on" data-fpview="explorer">Configuration explorer &middot; <span id="hallLbl">8</span> halls</button>
  <button type="button" class="t" data-fpview="sizing">Data center campus size &middot; 6&ndash;11 halls</button>
  <button type="button" class="t" data-fpview="plot">Campus plot plans &middot; 36 cases</button>
  <button type="button" class="t" data-fpview="basis">Design basis</button>
  <button type="button" class="t" data-fpview="map">Project map &middot; Rev __MAPREV__</button>
  <span class="basis">__BASIS__</span>
</nav>
<div id="viewExplorer">
  <iframe id="explorerFrame" title="Configuration explorer"></iframe>
  <div id="fpLoading"><div class="box" id="fpLoadingMsg">Unpacking the results&hellip;</div></div>
</div>
<div id="viewSizing" hidden><iframe id="sizingFrame" title="Data center campus size"></iframe></div>
<div id="viewPlot" hidden><iframe id="plotFrame" title="Campus plot plans"></iframe></div>
<div id="viewBasis" hidden><iframe id="basisFrame" title="Design basis"></iframe></div>
<div id="viewMap" hidden><iframe id="mapFrame" title="Project map"></iframe></div>

<script>__FZSTD__</script>
__PAYLOADS__
<script>
window.__FP_SIZING = __SIZING__;
window.__FP_PLOT = __PLOT__;
window.__FP_BASIS = __BASISPAGE__;
window.__FP_MAP = __MAP__;
(function(){
  var HALLS=__HALLS__, RAW=__RAW__, DEF=__DEF__;
  var V={explorer:document.getElementById('viewExplorer'), sizing:document.getElementById('viewSizing'), plot:document.getElementById('viewPlot'), basis:document.getElementById('viewBasis'), map:document.getElementById('viewMap')};
  var ef=document.getElementById('explorerFrame'), fr=document.getElementById('sizingFrame'), pf=document.getElementById('plotFrame'), bf=document.getElementById('basisFrame'), bLoaded=false, mf=document.getElementById('mapFrame'), mLoaded=false;
  var load=document.getElementById('fpLoading'), loadMsg=document.getElementById('fpLoadingMsg');
  var nav=document.getElementById('fpTabs'), hallLbl=document.getElementById('hallLbl');
  var cur=null, curUrl=null, busy=false, lastCase=null, pendingCarry=null, view='explorer';
  var sLoaded=false, pLoaded=false, pReady=false, pPending=null, PLOTLY=null;

  function navH(){ document.documentElement.style.setProperty('--navh', nav.offsetHeight+'px'); }
  addEventListener('resize', navH); navH();

  function b64(id){
    var s=document.getElementById(id).textContent, bin=atob(s), u=new Uint8Array(bin.length);
    for(var i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
    return u;
  }
  function find(hay, needle){
    outer: for(var i=0, n=hay.length-needle.length; i<=n; i++){
      for(var j=0;j<needle.length;j++) if(hay[i+j]!==needle[j]) continue outer;
      return i;
    }
    return -1;
  }
  var enc=new TextEncoder(), MARK=enc.encode('<!--__FP_PLOTLY__-->');

  function setHash(){
    var h = view==='explorer' ? '#explorer-'+cur : '#'+view;
    try{ history.replaceState(null,'',h); }catch(e){}
  }

  function loadHall(h, carry){
    if(h===cur && !busy){ if(carry) ef.contentWindow.postMessage({fp:'carry', c:carry}, '*'); return; }
    if(busy) return;
    busy=true; pendingCarry=carry||lastCase;
    loadMsg.innerHTML='Unpacking the <b>'+h+'-hall</b> results ('+Math.round(RAW[h]/1e6)+'&nbsp;MB)&hellip;';
    load.hidden=false;
    setTimeout(function(){
      try{
        if(!PLOTLY){
          PLOTLY=[enc.encode('<script>'), fzstd.decompress(b64('fpz-plotly')), enc.encode('<\/script>')];
        }
        var u=fzstd.decompress(b64('fpz-h'+h)), i=find(u, MARK);
        if(i<0) throw new Error('plotly marker missing');
        var parts=[u.subarray(0,i)].concat(PLOTLY, [u.subarray(i+MARK.length)]);
        var url=URL.createObjectURL(new Blob(parts, {type:'text/html;charset=utf-8'}));
        var old=curUrl; curUrl=url; cur=h; hallLbl.textContent=h;
        ef.src=url;
        if(old) setTimeout(function(){ URL.revokeObjectURL(old); }, 5000);
        setHash();
      }catch(err){
        loadMsg.innerHTML='<span class="err">Could not unpack the '+h+'-hall results: '+String(err&&err.message||err)+
          '</span><br>Open this file in a current Chrome, Edge, Firefox or Safari.';
        busy=false;
      }
    }, 30);
  }
  ef.addEventListener('load', function(){ if(cur!==null){ busy=false; load.hidden=true; } });

  function plotCase(c){
    c=c||lastCase||{};
    var t=(c.smrText||'')+' '+(c.smr||'')+' '+(c.r||'');
    var r=/BWRX/i.test(t)?'BWRX-300':(/Natrium/i.test(t)?'Natrium':'NuScale');
    return {r:r, h:cur||DEF, a:c.arch||c.a||'A'};
  }
  function selectPlot(c){
    if(!c) return;
    if(pReady) pf.contentWindow.postMessage({fp:'select', r:c.r, h:c.h, a:c.a}, '*'); else pPending=c;
  }
  pf.addEventListener('load', function(){ pReady=true; if(pPending){ selectPlot(pPending); pPending=null; } });

  function show(v, plotSel){
    view=v;
    Object.keys(V).forEach(function(k){ V[k].hidden=(k!==v); });
    document.querySelectorAll('#fpTabs .t').forEach(function(b){ b.classList.toggle('on', b.dataset.fpview===v); });
    if(v==='sizing' && !sLoaded){ fr.srcdoc=window.__FP_SIZING; sLoaded=true; }
    if(v==='plot'){ if(!pLoaded){ pf.srcdoc=window.__FP_PLOT; pLoaded=true; } selectPlot(plotSel); }
    if(v==='basis' && !bLoaded){ bf.srcdoc=window.__FP_BASIS; bLoaded=true; }
    if(v==='map'){ navH(); if(!mLoaded){ mf.srcdoc=window.__FP_MAP; mLoaded=true; } }
    if(v==='explorer'){ navH(); if(cur===null) loadHall(DEF); }
    setHash();
    window.scrollTo(0,0);
  }

  document.addEventListener('click', function(e){
    var a=e.target.closest('[data-fpview]'); if(!a) return;
    e.preventDefault();
    var v=a.dataset.fpview;
    show(v, v==='plot' ? plotCase() : null);
  });

  addEventListener('message', function(e){
    var d=e.data; if(!d || typeof d!=='object') return;
    if(e.source===ef.contentWindow){
      if(d.c) lastCase=d.c;
      if(d.fp==='ready' && pendingCarry){ ef.contentWindow.postMessage({fp:'carry', c:pendingCarry}, '*'); pendingCarry=null; }
      if(d.fp==='hall' && HALLS.indexOf(d.h)>=0) loadHall(d.h, d.c);
      if(d.fp==='go') show(d.v, d.v==='plot' ? plotCase(d.c) : null);
      return;
    }
    var f = e.source===fr.contentWindow ? fr : (e.source===pf.contentWindow ? pf : (e.source===bf.contentWindow ? bf : null));
    if(!f) return;
    if(d.fp==='h' && d.v>0 && Math.abs(f.offsetHeight-d.v)>2) f.style.height=d.v+'px';
    if(f===fr && d.fp==='hall' && HALLS.indexOf(d.h)>=0){ show('explorer'); loadHall(d.h, d.c); }
    if(f===fr && d.fp==='plot') show('plot', {r:d.r, h:+d.h, a:d.a});
  });

  var m=/^#(explorer(?:-(\d+))?|sizing|plot|basis|map)$/.exec(location.hash||'');
  var h0 = m && m[2] && HALLS.indexOf(+m[2])>=0 ? +m[2] : DEF;
  loadHall(h0);
  if(m && (m[1]==='sizing' || m[1]==='plot' || m[1]==='basis' || m[1]==='map')) show(m[1], m[1]==='plot' ? plotCase() : null);
})();
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, choices=HALLS, help="pack one size into the cache and stop")
    ap.add_argument("--force", action="store_true", help="re-pack even when the cache matches")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    print("backend:", "zstandard" if _zs is not None else "zstd CLI")
    if a.only:
        packed(a.only, a.force)
        return
    pays, raw = [], {}
    for n in HALLS:
        b, raw[n] = packed(n, a.force)
        pays.append(f'<script type="application/zstd;base64" id="fpz-h{n}">{b}</script>')
    pl = open(os.path.join(HERE, "full", "plotly-2.35.2.min.js"), "rb").read()
    assert b"</script" not in pl.lower()
    plz = zpack(pl)
    assert has_content_size(plz) and zunpack(plz) == pl
    pays.insert(0, f'<script type="application/zstd;base64" id="fpz-plotly">{base64.b64encode(plz).decode()}</script>')
    fz = read(os.path.join(HERE, "full", "fzstd-0.1.1.umd.js"))
    assert "</script" not in fz.lower()
    mp, mrev = map_page()
    page = PAGE
    for k, v in (("__BASIS__", BASIS), ("__FZSTD__", fz), ("__SIZING__", js_str(sizing_page())),
                 ("__PLOT__", js_str(plot_page())), ("__BASISPAGE__", js_str(basis_page())), ("__MAP__", js_str(mp)), ("__MAPREV__", str(mrev)), ("__HALLS__", json.dumps(list(HALLS))),
                 ("__RAW__", json.dumps({str(k): v for k, v in raw.items()})), ("__DEF__", str(DEFAULT_HALL)),
                 ("__PAYLOADS__", "\n".join(pays))):
        page = rep(page, k, v)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    js_verify(tmp, raw, pl)          # exits before the rename if the browser would decode it wrong
    os.replace(tmp, a.out)
    print("wrote", a.out, round(os.path.getsize(a.out) / 1e6, 2), "MB")


def js_verify(out, raw, pl):
    """Decode every payload in the written page with the SAME fzstd the browser runs (29 Oct 2026).
    Python's own round-trip passed while the browser decoded garbage, so this is the check that
    counts.  Needs node; without it, says so loudly rather than passing silently."""
    if not shutil.which("node"):
        print("WARNING: node not found -- payloads NOT verified with the browser decoder")
        return
    want = {"plotly": hashlib.sha256(pl).hexdigest()}
    want.update({f"h{n}": _SHA[n] for n in HALLS})
    js = r"""
const fs=require('fs'),crypto=require('crypto'),fz=require(process.argv[1]);
const s=fs.readFileSync(process.argv[2],'utf8'),out={};
for(const m of s.matchAll(/<script type="application\/zstd;base64" id="fpz-([^"]+)">([^<]*)<\/script>/g)){
  out[m[1]]=crypto.createHash('sha256').update(fz.decompress(new Uint8Array(Buffer.from(m[2],'base64')))).digest('hex');}
console.log(JSON.stringify(out));"""
    r = subprocess.run(["node", "--max-old-space-size=6000", "-e", js, "--",
                        os.path.join(HERE, "full", "fzstd-0.1.1.umd.js"), out],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit("browser-decoder check FAILED to run:\n" + r.stderr[-800:])
    got = json.loads(r.stdout)
    bad = [k for k in want if got.get(k) != want[k]]
    if bad:
        sys.exit(f"browser decoder (fzstd) output differs for {bad} -- do NOT share this file")
    print("browser-decoder check: all", len(got), "payloads byte-exact in fzstd")



if __name__ == "__main__":
    main()
