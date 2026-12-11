import sys, json, re
dash_p, siz_p, plot_p, out_p = sys.argv[1:5]
import os
# Design basis tab (28 Oct 2026): gen_design_basis.py's page, optional 5th argument
basis_p = sys.argv[5] if len(sys.argv) > 5 else os.path.join(os.path.dirname(os.path.abspath(siz_p)), "dashboard_v13_design_basis.html")
s = open(dash_p, encoding='utf-8').read()
z = open(siz_p, encoding='utf-8').read()
pp = open(plot_p, encoding='utf-8').read()
bp = open(basis_p, encoding='utf-8').read()

def rep(t, old, new, count=1):
    c = t.count(old)
    assert c == count, (old[:90], c)
    return t.replace(old, new)

def opt(t, old, new):
    return t.replace(old, new) if old in t else t

# ---------------- sizing page, adapted to live inside the dashboard ----------------
z = rep(z, '<html lang="en">', '<html lang="en" data-theme="dark">')
# stale prose from before the A1.9 basis (the numbers themselves are already on it)
z = opt(z, 'A hall is 31.25&nbsp;MW of facility load.', 'A hall is 29.66&nbsp;MW of facility load.')
z = opt(z, 'The 250&nbsp;MW results of record are unchanged.', 'The 8-hall sweep of record (237.29&nbsp;MW) is unchanged.')
z = opt(z, 'at the 250&nbsp;MW record configuration', 'at the 8-hall record configuration')
z = opt(z, '" — the 250 MW record"', '" — the 8-hall record"')
z = opt(z, '□ = 8 halls, the 250 MW record', '□ = 8 halls, the record')
z = rep(z, 'const cat=p.catalogue?`<a href="${p.catalogue}">open the ${S.h}-hall dashboard (catalogue + grid-forming) →</a>`:"";',
        'const cat=S.h===8?`<a href="#" onclick="parent.postMessage({fp:\'explorer\'},\'*\');return false;">open the 8-hall explorer tab of this dashboard (catalogue + grid-forming) →</a>`'
        ':(p.catalogue?`<a href="../Current V13/${p.catalogue}" target="_top">open the ${S.h}-hall dashboard (a separate file in Current V13) →</a>`:"");'
        'const pcat=`<br><a href="#" onclick="parent.postMessage({fp:\'plot\',r:\'${S.r}\',h:${S.h},a:\'${S.a}\'},\'*\');return false;">see the plot plan for this case →</a>`;')
z = rep(z, '${reco}<br>${cat}`]', '${reco}<br>${cat}${pcat}`]')
# report its height to the parent so the frame never scrolls on its own
z = rep(z, '</body>', '<script>(function(){function h(){parent.postMessage({fp:"h",v:document.documentElement.scrollHeight},"*")}'
        'addEventListener("load",h);addEventListener("resize",h);try{new ResizeObserver(h).observe(document.body)}catch(e){}setTimeout(h,300);})();</script>\n</body>')

# ---------------- design basis, adapted to live inside the dashboard ----------------
bp = rep(bp, '<html lang="en">', '<html lang="en" data-theme="dark">')
bp = rep(bp, '</body>', '<script>(function(){function h(){parent.postMessage({fp:"h",v:document.documentElement.scrollHeight},"*")}'
        'addEventListener("load",h);addEventListener("resize",h);try{new ResizeObserver(h).observe(document.body)}catch(e){}setTimeout(h,300);})();</script>\n</body>')

# ---------------- plot plans, wrapped for the frame ----------------
PLOT = ('<!doctype html>\n<html lang="en" data-theme="dark">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n</head>\n<body>\n' + pp +
        '\n<script>(function(){function h(){parent.postMessage({fp:"h",v:document.documentElement.scrollHeight},"*")}'
        'addEventListener("load",h);addEventListener("resize",h);try{new ResizeObserver(h).observe(document.body)}catch(e){}setTimeout(h,300);'
        'addEventListener("message",function(e){var d=e.data;if(!d||d.fp!=="select")return;var k=d.r+"|"+d.h+"|"+d.a;'
        'if(D.cases[k]){S={r:d.r,h:+d.h,a:d.a};render();}});})();</script>\n</body>\n</html>\n')
assert "function render()" in pp and "let S =" in pp

# ---------------- dashboard ----------------
s = rep(s, '<title>[8 halls] SMR / BESS AI Data Center Microgrid — v13 · grid-parallel ⇄ islanded</title>',
        '<title>SMR + BESS Microgrid Dashboard — v13 Final</title>')

bar_end = s.index('<div class="wrap">')
bar = s[:bar_end]; rest = s[bar_end:]
for n in (6, 7, 9, 10, 11):
    bar = rep(bar, f'<a href="dashboard_v13_combined_h{n}_STANDALONE.html" style=',
              f'<a href="../Current V13/dashboard_v13_combined_h{n}_STANDALONE.html" title="Separate file in Current V13 &mdash; not part of this page" style=')
bar = rep(bar, '<a href="dashboard_v13_trackG_sizing.html" style=', '<a href="#sizing" data-fpview="sizing" style=')
bar = rep(bar, 'Track&nbsp;G sizing &rarr;</a>', 'Track&nbsp;G sizing &rarr;</a> <a href="#plot" data-fpview="plot" style="padding:3px 9px;border-radius:5px;border:1px solid #f0883e;color:#f0883e;text-decoration:none">Plot plan &rarr;</a>')
bar = rep(bar, '8 halls is the sweep of record (unchanged; its own page is <a href="dashboard_v13_combined.html" style="color:#39d0d8">dashboard_v13_combined.html</a>).',
          '8 halls is the sweep of record; this page adds the grid-forming option to it. The other campus sizes are separate files in <code>Current V13/</code> and are not part of this page; their results across sizes are on the <a href="#sizing" data-fpview="sizing" style="color:#3fb950">Track&nbsp;G sizing</a> tab.')
s = bar + rest

TABS = '''<style>
#fpTabs{position:sticky;top:0;z-index:50;display:flex;gap:6px;flex-wrap:wrap;align-items:center;
  padding:10px 18px;background:#0b0e13;border-bottom:1px solid #263354;font:13px/1.4 -apple-system,"Segoe UI",sans-serif}
#fpTabs .t{width:auto;flex:0 0 auto;font:inherit;font-weight:600;color:#94a3c0;background:#111827;border:1px solid #263354;border-radius:16px;padding:6px 14px;cursor:pointer}
#fpTabs .t:hover{color:#e4e8f1}
#fpTabs .t.on{color:#0b0e13;background:#39d0d8;border-color:#39d0d8}
#fpTabs .ttl{color:#e4e8f1;font-weight:700;margin-right:10px}
#viewSizing iframe,#viewPlot iframe,#viewBasis iframe{display:block;width:100%;border:0;min-height:100vh;background:#0d0d0d}
</style>
<nav id="fpTabs" aria-label="Dashboard views">
  <span class="ttl">SMR + BESS Microgrid &mdash; v13</span>
  <button type="button" class="t on" data-fpview="explorer">Configuration explorer &middot; 8 halls</button>
  <button type="button" class="t" data-fpview="sizing">Track&nbsp;G &middot; storage sizing, 6&ndash;11 halls</button>
  <button type="button" class="t" data-fpview="plot">Campus plot plans &middot; 36 cases</button>
  <button type="button" class="t" data-fpview="basis">Design basis</button>
</nav>
<div id="viewExplorer">
'''
s = rep(s, '<body>\n', '<body>\n' + TABS)

SIZING_JS = json.dumps(z).replace('</', '<\\/')
END = '''</div><!-- #viewExplorer -->
<div id="viewSizing" hidden><iframe id="sizingFrame" title="Track G storage sizing"></iframe></div>
<div id="viewPlot" hidden><iframe id="plotFrame" title="Campus plot plans"></iframe></div>
<div id="viewBasis" hidden><iframe id="basisFrame" title="Design basis"></iframe></div>
<script>
window.__FP_SIZING = ''' + SIZING_JS + ''';
window.__FP_PLOT = ''' + json.dumps(PLOT).replace('</', '<\\/') + ''';
window.__FP_BASIS = ''' + json.dumps(bp).replace('</', '<\\/') + ''';
(function(){
  var V={explorer:document.getElementById('viewExplorer'), sizing:document.getElementById('viewSizing'), plot:document.getElementById('viewPlot'), basis:document.getElementById('viewBasis')},
      fr=document.getElementById('sizingFrame'), pf=document.getElementById('plotFrame'), bf=document.getElementById('basisFrame'), bloaded=false, loaded=false, ploaded=false, pready=false, pending=null;
  // the explorer's current reactor and architecture, at its 8 halls
  function explorerCase(){
    var t=((document.getElementById('smrSelect')||{}).selectedOptions||[{}])[0];
    t=(t&&t.textContent)||'';
    var r=/BWRX/i.test(t)?'BWRX-300':(/Natrium/i.test(t)?'Natrium':'NuScale');
    var sw=document.getElementById('archSwitch');
    return {r:r, h:8, a:(sw&&sw.getAttribute('aria-checked')==='true')?'B':'A'};
  }
  function selectPlot(c){
    if(!c) return;
    if(pready) pf.contentWindow.postMessage({fp:'select',r:c.r,h:c.h,a:c.a},'*');
    else pending=c;
  }
  pf.addEventListener('load',function(){ pready=true; if(pending){ pf.contentWindow.postMessage({fp:'select',r:pending.r,h:pending.h,a:pending.a},'*'); pending=null; } });
  function show(v, plotCase){
    Object.keys(V).forEach(function(k){V[k].hidden=(k!==v)});
    document.querySelectorAll('#fpTabs .t').forEach(function(b){b.classList.toggle('on',b.dataset.fpview===v)});
    if(v==='sizing'&&!loaded){fr.srcdoc=window.__FP_SIZING;loaded=true}
    if(v==='plot'){ if(!ploaded){pf.srcdoc=window.__FP_PLOT;ploaded=true} selectPlot(plotCase); }
    if(v==='basis'&&!bloaded){bf.srcdoc=window.__FP_BASIS;bloaded=true}
    if(v==='explorer'){setTimeout(function(){window.dispatchEvent(new Event('resize'))},30)}
    try{history.replaceState(null,'',v==='explorer'?location.pathname+location.search:'#'+v)}catch(e){}
    window.scrollTo(0,0);
  }
  document.addEventListener('click',function(e){
    var a=e.target.closest('[data-fpview]'); if(!a) return;
    e.preventDefault(); var v=a.dataset.fpview;
    show(v, v==='plot' && !V.plot.hidden ? null : (v==='plot' ? explorerCase() : null));
  });
  window.addEventListener('message',function(e){
    var d=e.data; if(!d||typeof d!=='object') return;
    var f=(e.source===fr.contentWindow)?fr:((e.source===pf.contentWindow)?pf:((e.source===bf.contentWindow)?bf:null)); if(!f) return;
    if(d.fp==='h'&&d.v>0) f.style.height=(d.v+4)+'px';
    if(d.fp==='explorer') show('explorer');
    if(d.fp==='plot'&&f===fr) show('plot',{r:d.r,h:+d.h,a:d.a});
  });
  // open on a framed tab only after the explorer has drawn its plots at full size
  if(location.hash==='#sizing'||location.hash==='#plot'||location.hash==='#basis'){var h0=location.hash.slice(1); window.addEventListener('load',function(){show(h0, h0==='plot'?explorerCase():null)});}
})();
</script>
'''
s = rep(s, '</div><!-- .wrap -->\n', '</div><!-- .wrap -->\n' + END)
open(out_p, 'w', encoding='utf-8', newline='\n').write(s)
print('ok', len(s))
