#!/usr/bin/env python3
"""
build_redesign_dashboard.py -- the "drawing sheet" redesign of the shareable dashboard.

    python build_redesign_dashboard.py            # full build (level 19, ~25 s per campus size)
    python build_redesign_dashboard.py --fast     # level 3, for checking layout only

Input  (read-only): ../Final Products/SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html
Output            : ../Final Products/Dashboard redesign/SMR_BESS_Dashboard_v13_REDESIGN_STANDALONE.html

It is a PRESENTATION layer only.  Every run record, score and trace is carried over byte for
byte: the DATA line of each explorer is hashed before and after patching and must not change.
What changes:
  * the shell: a left rail (views, campus size, results basis) replaces the top pill bar
  * the explorer: light theme, one sticky case bar (architecture + the four selectors),
    a verdict strip, the prose header folded into "About this model" at the foot; the live
    one-line stays dark, as a control-room mimic panel
  * chart colours re-chosen for a white surface (validated for colour-vision deficiency)
  * the campus-size, plot-plan and design-basis pages switch to the light theme they already
    carry; the project map gets light tokens
Re-run after every rebuild of the shareable dashboard.  Needs: pip install zstandard
"""
import argparse, base64, hashlib, json, os, re, sys
import zstandard as zs

HERE = os.path.dirname(os.path.abspath(__file__))
FP = os.path.join(os.path.dirname(HERE), "Final Products")
SRC = os.path.join(FP, "SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html")
OUT = os.path.join(FP, "Dashboard redesign", "SMR_BESS_Dashboard_v13_REDESIGN_STANDALONE.html")
HALLS = (6, 7, 8, 9, 10, 11)
MW_PER_HALL = 237.29 / 8
WINDOW_LOG = 26          # fzstd 0.1.1 mis-decodes 27 (see build_shareable_dashboard.py)

FONTS = ('--f-disp:Bahnschrift,"DIN Alternate","Roboto Condensed","Arial Narrow",sans-serif;'
         '--f-body:"Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif;')


def rep(t, old, new, count=1):
    c = t.count(old)
    assert c == count, ("expected %d, found %d" % (count, c), old[:90])
    return t.replace(old, new)


# ------------------------------------------------------------------ explorer
EXPLORER_CSS = """<style id="rd-css">
:root{
  --bg:#EEF1F4; --surface:#FFFFFF; --surface2:#F5F7F9; --surface3:#E4E8ED;
  --border:#D5DBE2; --border2:#B9C2CD;
  --text:#17202B; --text2:#55606E; --text3:#6F7A88;
  --accent:#8C1D40; --accent2:#6E1532;
  --good:#157F4A; --good-bg:rgba(21,127,74,.08);
  --warn:#A86400; --warn-bg:rgba(168,100,0,.09);
  --bad:#C4302B;  --bad-bg:rgba(196,48,43,.08);
  --blue:#2A78D6; --purple:#7A4FD0; --cyan:#0E7F8F; --pink:#A02650;
  --radius:6px; --radius-sm:5px; --radius-xs:3px;
  %(fonts)s
}
body{font-family:var(--f-body)}
.mono,.metric-card .v,.time-label,.heatmap-cell,.score-bar-value,.arch-diff .ad-cell b,.arch-diff .ad-cell em{
  font-family:var(--f-disp);font-variant-numeric:tabular-nums}
.panel::before{display:none}
.wrap{max-width:1560px;padding:0 24px 24px}
#campus-bar{display:none}

/* one sticky case bar: architecture + the four selectors */
#rdCase{position:sticky;top:0;z-index:40;margin:0 -24px 18px;padding:12px 24px 10px;background:var(--surface);
  border-bottom:1px solid var(--border2);display:flex;flex-wrap:wrap;gap:10px 22px;align-items:flex-end}
#rdCase .arch-bar{flex:0 0 auto;border:0;border-radius:0;padding:0 0 4px;margin:0!important;background:none;overflow:visible;gap:6px 10px}
#rdCase .arch-hint{display:none}
#rdCase .arch-lbl{font-family:var(--f-disp);font-size:15px}
#rdCase .grid.controls{flex:1 1 640px;margin:0!important;gap:10px}
#rdCase .grid.controls .panel{border:0;border-radius:0;padding:0;background:none;overflow:visible}
#rdCase label{text-transform:none;letter-spacing:0;font-size:11.5px;font-weight:600;color:var(--text2);margin-bottom:4px}
#rdCase select{background-color:var(--surface);border-color:var(--border2);padding:7px 30px 7px 10px;font-family:var(--f-body)}
#rdCase select:focus-visible,.arch-switch:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
#rdFoot{flex:1 0 100%%;display:flex;flex-wrap:wrap;gap:6px 22px;align-items:center;font-size:12px;color:var(--text2)}
#rdFoot b{color:var(--text);font-weight:600}
#rdFoot .arch-ov{margin:0 0 0 auto;display:flex;text-transform:none;letter-spacing:0;font-size:12px;font-weight:400;color:var(--text2)}
#rdFoot a{color:var(--accent);font-weight:600;cursor:pointer;text-decoration:underline;text-underline-offset:2px}
.arch-switch{background:var(--surface3);border-color:var(--border2)}
.arch-switch i{background:var(--accent)}
.arch-switch[aria-checked="true"] i{background:var(--text)}
.arch-lbl.on small{color:var(--accent)}
#g5-not-run{background:#FFF6E0!important;color:#5E3D00!important;border-color:#D9A53A!important;margin:0 0 16px!important}

/* verdict strip: one ruled band, the overall score leads */
#categoryCards{grid-template-columns:1.5fr repeat(4,minmax(0,1fr));gap:0;background:var(--surface);
  border:1px solid var(--border);border-radius:var(--radius);overflow:hidden}
#categoryCards .metric-card{background:none;border:0;border-left:1px solid var(--border);border-radius:0;text-align:left;padding:14px 18px 13px}
#categoryCards .metric-card:first-child{border-left:0;border-top:4px solid var(--accent);padding-top:10px}
#categoryCards .metric-card:first-child .v{font-size:46px;letter-spacing:-.5px}
#categoryCards .metric-card:not(:first-child) .v{color:var(--text)!important}
.metric-card{background:var(--surface);text-align:left}
.metric-card .k{text-transform:none;letter-spacing:0;font-size:12px;font-weight:600;color:var(--text2)}
.metric-card .v{font-weight:600}
.plot{min-height:440px}
.section-title{text-transform:none;letter-spacing:0;font-family:var(--f-disp);font-size:16px;font-weight:600;color:var(--text)}
.table th{text-transform:none;letter-spacing:0;font-size:11.5px;color:var(--text2)}
.table tr:hover{background:rgba(140,29,64,.05)}
.heatmap-metric-select{width:auto;padding:5px 30px 5px 10px;background-color:var(--surface)}
.heatmap-cell:hover{outline-color:rgba(23,32,43,.45)}
.heatmap-cell.selected{outline-color:var(--text)}
.heatmap-cell.na{background:repeating-linear-gradient(135deg,#EEF1F4 0 6px,#E4E8ED 6px 12px)!important;color:#7B8794!important}
select option:disabled{color:#9AA4B0}
.howto h4{text-transform:none;letter-spacing:0;font-size:13px;color:var(--text)}
.chip{color:var(--text2)}
.arch-diff .ad-cell span{text-transform:none;letter-spacing:0}

/* the live one-line stays dark: a control-room mimic panel set into the sheet */
.diagram-wrap{background:#0F1722;border-color:#0F1722}
.diagram-wrap .section-title{color:#E6EDF3}
.diagram-legend{color:#8FA0B5}
.diagram-legend b{color:#C9D4DF}
.diagram-wrap .time-label{color:#C9D4DF}
.diagram-wrap .small{color:#8FA0B5!important}
.diagram-wrap .time-controls button{background:#1B2636;border-color:#33435A;color:#E6EDF3}
.diagram-wrap input[type=range]{accent-color:#FFC627}

/* the prose header now lives in "About this model" */
#rdAbout .header{border:0;border-radius:0;padding:0;margin:0;background:none}
#rdAbout .header h1{display:none}
#rdAbout .sub{max-width:1100px}
#rdAbout .sub b[style]{color:var(--warn)!important}
#rdAbout .rd-size-note{font-size:13px;color:var(--text2);margin:10px 0 0;max-width:1100px}
@media (max-width:820px){
  #categoryCards{grid-template-columns:1fr 1fr}
  #categoryCards .metric-card:first-child{grid-column:1/-1}
  #categoryCards .metric-card{border-top:1px solid var(--border)}
}
</style>
""" % {"fonts": FONTS}

EXPLORER_JS = r"""<script>
/* redesign: regroup the page.  Nodes are MOVED, never rebuilt, so every id the page's own
   code looks up is still there. */
(function(){
  var wrap=document.querySelector('.wrap'), arch=document.querySelector('.arch-bar'),
      ctr=document.querySelector('.grid.controls'), hdr=document.querySelector('.header'),
      how=document.querySelector('details.howto'), cb=document.getElementById('campus-bar');
  if(!wrap||!arch||!ctr) return;
  var bar=document.createElement('div'); bar.id='rdCase';
  wrap.insertBefore(bar, wrap.firstChild);
  bar.appendChild(arch); bar.appendChild(ctr);
  var foot=document.createElement('div'); foot.id='rdFoot'; bar.appendChild(foot);
  var note='';
  if(cb){
    var t=cb.innerHTML, i=t.indexOf('<a '), sp=cb.querySelector('span');
    var s=document.createElement('span'); s.innerHTML=(i>0?t.slice(0,i):'').replace(/(&nbsp;|\s|&middot;|\u00b7)+$/,'');
    Array.prototype.forEach.call(s.querySelectorAll('[style]'),function(e){e.removeAttribute('style');});
    foot.appendChild(s);
    if(sp){ Array.prototype.forEach.call(sp.querySelectorAll('[style]'),function(e){e.removeAttribute('style');}); note=sp.innerHTML; }
  }
  var help=document.createElement('a'); help.textContent='How to read this page'; help.setAttribute('role','button'); help.tabIndex=0;
  foot.appendChild(help);
  var ov=arch.querySelector('.arch-ov'); if(ov) foot.appendChild(ov);
  var g5=document.getElementById('g5-not-run'); if(g5) bar.parentNode.insertBefore(g5, bar.nextSibling);

  var about=document.createElement('details'); about.className='panel howto'; about.id='rdAbout'; about.style.marginBottom='16px';
  about.innerHTML='<summary><b>About this model</b> &mdash; what was simulated, and how the two architectures are scored</summary>';
  if(hdr) about.appendChild(hdr);
  if(note){ var p=document.createElement('p'); p.className='rd-size-note'; p.innerHTML=note; about.appendChild(p); }
  var kids=wrap.children, last=kids[kids.length-1];
  if(how) wrap.insertBefore(how, last);
  wrap.insertBefore(about, last);
  function openHelp(){ if(how){ how.open=true; how.scrollIntoView({behavior:'smooth',block:'start'}); } }
  help.addEventListener('click', openHelp);
  help.addEventListener('keydown', function(e){ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); openHelp(); } });
  window.dispatchEvent(new Event('resize'));
})();
</script>
"""

# dark-surface chart colours -> light-surface ones.  The four categorical hues
# (#A02650 #0E9F6E #2A78D6 #E8590C) pass the dataviz validator on white, all pairs.
CHART_MAP = [
    ("'#e4e8f1'", "'#17202B'"), ("'#263354'", "'#E1E5EA'"), ("'#26385b'", "'#E1E5EA'"),
    ("'#edf2ff'", "'#17202B'"), ("'#ffffff'", "'#55606E'"), ("'#fff'", "'#55606E'"),
    ("'#62a0ff'", "'#2A78D6'"), ("'#3ddc97'", "'#0E9F6E'"), ("'#ff6b6b'", "'#D03B3B'"),
    ("'#c084fc'", "'#7A4FD0'"), ("'#f5b74f'", "'#A86400'"), ("'#fac775'", "'#B26A00'"),
    ("'#ff4488'", "'#A02650'"), ("'#ffee00'", "'#2A78D6'"), ("'#ff9900'", "'#E8590C'"),
    ("'#ff9944'", "'#C2620A'"), ("'#ff0000'", "'#A3001C'"), ("'#97c459'", "'#5E9B1F'"),
    ("'#b4b2a9'", "'#7D7A72'"), ("rgba(255,0,0,0.03)", "rgba(208,59,59,0.06)"),
    ("family: 'DM Sans, sans-serif'", "family: 'Segoe UI, system-ui, sans-serif'"),
]


def recolor(seg):
    for a, b in CHART_MAP:
        seg = seg.replace(a, b)
    return seg


def patch_explorer(t, h):
    i0 = t.index("const DATA = "); i1 = t.index("\n", i0)
    data_sha = hashlib.sha256(t[i0:i1].encode()).hexdigest()
    head, data, tail = t[:i0], t[i0:i1], t[i1:]

    def region(s, a, b):
        ia = s.index(a); ib = s.index(b, ia) if b else len(s)
        return s[:ia] + recolor(s[ia:ib]) + s[ib:]
    # everything except the one-line builder/updater (the mimic panel keeps its dark colours)
    # and scoreTextColor (which chooses text for the heatmap's own cell colours)
    tail = region(tail, "function renderCategoryCards", "function buildDiagramSvg")
    tail = region(tail, "// ═══ PLOTS ═══", None)
    # score-breakdown bars: one slate for every category (a red "Thermal" bar read as a failure);
    # the total keeps the verdict colour
    tail, n = re.subn(r"(earned: [\w.]+, max: \d+, color: )'#[0-9A-Fa-f]{6}'", r"\1'#3F5873'", tail)
    assert n == 8, n
    tail = rep(tail, "name:'Unmet load', line:{color:'#D03B3B',width:2}",
               "name:'Unmet load', line:{color:'#D03B3B',width:2.5,dash:'dot'}")
    # room for a three-row legend (the overlay adds a row)
    tail = rep(tail, "margin: { l: 62, r: 62, t: 42, b: 96 }", "margin: { l: 62, r: 62, t: 42, b: 112 }")
    head = rep(head, "</head>", EXPLORER_CSS + "</head>")
    tail = rep(tail, "</body>", EXPLORER_JS + "</body>")
    out = head + data + tail
    j0 = out.index("const DATA = "); j1 = out.index("\n", j0)
    assert hashlib.sha256(out[j0:j1].encode()).hexdigest() == data_sha, "DATA changed at %d halls" % h
    return out


# ------------------------------------------------------------------ the framed pages
SUB_CSS = """<style id="rd-css">
:root{%s}
:root[data-theme="light"]{--page:#EEF1F4;--surface:#FFFFFF;--surface2:#F5F7F9;--bg:#EEF1F4;--sheet:#FFFFFF;--sheet2:#F5F7F9;
  --ink:#17202B;--accent:#8C1D40;--acc:#8C1D40;--muted:#6F7A88;--ink3:#6F7A88;--serious:#BF4A1F}
body{font-family:var(--f-body)}
h1,h2{font-family:var(--f-disp);letter-spacing:0}
</style>""" % FONTS

MAP_CSS = """<style id="rd-css">
:root{--bg:#EEF1F4;--panel:#FFFFFF;--panel2:#F5F7F9;--line:#D5DBE2;--tx:#17202B;--tx2:#55606E;--tx3:#6F7A88;
  --smr:#B4530D;--grid:#5D6773;--bess:#15803D;--tes:#96620A;--load:#1D4ED8;--gpu:#6D28D9;--relay:#B3201C;--acc:#8C1D40;%s}
body{font-family:var(--f-body)}
h1,h2{font-family:var(--f-disp);letter-spacing:0}
td code,code{background:#EEF1F4!important}
.wire{stroke:#9AA4B0}
</style>""" % FONTS

# the map's remaining hard-coded dark-theme colours
MAP_MAP = [("#ff7b72", "#B3201C"), ("#5fd97e", "#15803D"), ("#79b8ff", "#1D4ED8"), ("#0a0d12", "#EEF1F4"),
           ("#12341f", "#DDF3E4"), ("#3a2e12", "#FBF0D0"), ("#e3b341", "#96620A"), ("#3c1618", "#FBE3E1"),
           ("#3a1616", "#FBE3E1"), ("#1e2a3a", "#E4ECF7"), ("#11161d", "#F5F7F9"), ("#111a1c", "#F5F7F9"),
           ("#101a1c", "#F5F7F9"), ("#242b35", "#E4E8ED"), ("#95a3b4", "#55606E"), ("#ff8a80", "#B3201C"),
           ("#0b0e13", "#FFFFFF"), ("#3d4757", "#9AA4B0")]


def patch_sub(p, name):
    if name == "MAP":
        i = p.index("<title>SMR + BESS Project Map</title>")
        body = p[i:]
        for a, b in MAP_MAP:
            body = re.sub(re.escape(a), b, body, flags=re.I)
        p = p[:i] + body
        j = p.index("</style>", p.index("--bg:#0e1116")) + len("</style>")
        return p[:j] + MAP_CSS + p[j:]
    p = rep(p, '<html lang="en" data-theme="dark">', '<html lang="en" data-theme="light">')
    assert "</head>" in p
    return p.replace("</head>", SUB_CSS + "</head>", 1)     # the first one: a page may quote another


def js_str(s):
    return json.dumps(s, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


# ------------------------------------------------------------------ the shell
SHELL_CSS = """<style>
:root{--paper:#EEF1F4;--sheet:#FFFFFF;--ink:#17202B;--ink2:#55606E;--rule:#D5DBE2;--maroon:#8C1D40;--gold:#FFC627;
  --rail:#17202B;--rail2:#222D3B;--railink:#DDE3EA;--railmute:#93A0B0;--railw:244px;%s}
*{box-sizing:border-box}
html,body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--f-body)}
body{display:grid;grid-template-columns:var(--railw) minmax(0,1fr);min-height:100vh}
#fpTabs{position:sticky;top:0;height:100vh;overflow-y:auto;background:var(--rail);color:var(--railink);
  display:flex;flex-direction:column;font-size:13px;line-height:1.4}
#fpTabs .tb{background:var(--maroon);padding:20px 20px 18px;border-bottom:3px solid var(--gold)}
#fpTabs .tb .ttl{display:block;font:600 21px/1.15 var(--f-disp);color:#fff}
#fpTabs .tb .who{display:block;margin-top:6px;font-size:12px;color:#F0D7DF}
#fpTabs .grp{padding:16px 12px 4px}
#fpTabs .cap{display:block;padding:0 8px 6px;font-size:11.5px;font-weight:600;color:var(--railmute)}
#fpTabs .t{display:block;width:100%%;text-align:left;font:inherit;color:var(--railink);background:none;border:0;
  border-left:3px solid transparent;border-radius:0 5px 5px 0;padding:8px 10px 8px 9px;cursor:pointer}
#fpTabs .t small{display:block;font-size:11.5px;color:var(--railmute)}
#fpTabs .t:hover{background:var(--rail2)}
#fpTabs .t.on{background:var(--rail2);border-left-color:var(--gold);color:#fff;font-weight:600}
#fpTabs .t.on small{font-weight:400}
#fpTabs .halls{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;padding:0 8px}
#fpTabs .hb{font:inherit;color:var(--railink);background:var(--rail2);border:1px solid #33435A;border-radius:5px;
  padding:7px 4px 6px;cursor:pointer;text-align:center}
#fpTabs .hb b{display:block;font:600 17px/1.1 var(--f-disp);font-variant-numeric:tabular-nums}
#fpTabs .hb small{display:block;font-size:10.5px;color:var(--railmute);font-variant-numeric:tabular-nums}
#fpTabs .hb:hover{border-color:var(--gold)}
#fpTabs .hb.on{background:var(--gold);border-color:var(--gold);color:#17202B}
#fpTabs .hb.on small{color:#4A3A00}
#fpTabs .hint{padding:8px 8px 0;font-size:11.5px;color:var(--railmute)}
#fpTabs .basis{margin-top:auto;padding:16px 20px 18px;font-size:11.5px;line-height:1.5;color:var(--railmute);border-top:1px solid #2C394A}
#fpTabs button:focus-visible{outline:2px solid var(--gold);outline-offset:1px}
#rdMain{min-width:0}
#viewExplorer{position:relative}
#explorerFrame,#mapFrame{display:block;width:100%%;border:0;height:calc(100vh - var(--navh,0px));background:var(--paper)}
#viewSizing iframe,#viewPlot iframe,#viewBasis iframe{display:block;width:100%%;border:0;min-height:100vh;background:var(--paper)}
#fpLoading{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:rgba(238,241,244,.94);
  font-size:15px;line-height:1.5;color:var(--ink);z-index:5}
#fpLoading[hidden]{display:none}
#fpLoading .box{padding:18px 24px;border:1px solid var(--rule);border-left:4px solid var(--maroon);border-radius:6px;background:var(--sheet);max-width:520px}
#fpLoading .err{color:#C4302B}
@media (max-width:900px){
  body{display:block}
  #fpTabs{position:sticky;height:auto;z-index:50;flex-direction:row;flex-wrap:wrap;align-items:center;overflow:visible}
  #fpTabs .tb{flex:1 0 100%%;padding:10px 14px;border-bottom-width:2px}
  #fpTabs .tb .ttl{font-size:16px} #fpTabs .tb .who,#fpTabs .basis,#fpTabs .cap,#fpTabs .hint,#fpTabs .t small,#fpTabs .hb small{display:none}
  #fpTabs .grp{display:flex;flex-wrap:wrap;gap:4px;padding:6px 8px}
  #fpTabs .t{width:auto;border-left:0;border-bottom:3px solid transparent;border-radius:0;padding:6px 8px}
  #fpTabs .t.on{border-bottom-color:var(--gold)}
  #fpTabs .halls{display:flex;gap:4px;padding:0}
  #fpTabs .hb{padding:4px 9px} #fpTabs .hb b{font-size:14px}
}
</style>""" % FONTS


def shell_nav(rev, basis):
    hb = "".join('<button type="button" class="hb" data-railhall="%d" title="%d halls, %.2f MW of facility load">'
                 '<b>%d</b><small>%.0f&nbsp;MW</small></button>' % (h, h, h * MW_PER_HALL, h, h * MW_PER_HALL)
                 for h in HALLS)
    return ('<nav id="fpTabs" aria-label="Dashboard views">\n'
            '  <div class="tb"><span class="ttl">SMR + BESS microgrid</span>'
            '<span class="who">Reactor-powered AI data center campus. Team 22 senior design, v13.</span></div>\n'
            '  <div class="grp"><span class="cap">Views</span>\n'
            '  <button type="button" class="t on" data-fpview="explorer">Configuration explorer'
            '<small><span id="hallLbl">8</span> halls, both architectures</small></button>\n'
            '  <button type="button" class="t" data-fpview="sizing">Data center campus size<small>storage sized to the reactor, 6 to 11 halls</small></button>\n'
            '  <button type="button" class="t" data-fpview="plot">Campus plot plans<small>36 cases, to scale</small></button>\n'
            '  <button type="button" class="t" data-fpview="basis">Design basis<small>the numbers the model is built on</small></button>\n'
            '  <button type="button" class="t" data-fpview="map">Project map<small>Rev %s</small></button></div>\n'
            '  <div class="grp"><span class="cap">Campus size in the explorer, halls</span>\n'
            '  <div class="halls">%s</div>\n'
            '  <div class="hint">One hall is 29.66&nbsp;MW of facility load. Your reactor, storage and scenario stay selected when you change size.</div></div>\n'
            '  <div class="basis">%s</div>\n'
            '</nav>\n<main id="rdMain">\n' % (rev, hb, basis))


def patch_shell(s):
    a = s.index("<style>"); b = s.index("</style>", a) + len("</style>")
    s = s[:a] + SHELL_CSS + s[b:]
    a = s.index('<nav id="fpTabs"'); b = s.index("</nav>", a) + len("</nav>")
    nav = s[a:b]
    rev = re.search(r"Project map &middot; Rev (\d+)", nav).group(1)
    basis = re.search(r'<span class="basis">(.*?)</span>', nav, re.S).group(1)
    s = s[:a] + shell_nav(rev, basis) + s[b:]
    k = s.index("<script>", a)                       # the first script after the views (fzstd)
    s = s[:k] + "</main>\n" + s[k:]
    s = rep(s, "<title>SMR + BESS Microgrid Dashboard — v13 · all campus sizes</title>",
            "<title>SMR + BESS microgrid dashboard, v13</title>")
    s = rep(s, "function navH(){ document.documentElement.style.setProperty('--navh', nav.offsetHeight+'px'); }",
            "function navH(){ document.documentElement.style.setProperty('--navh', "
            "(matchMedia('(max-width:900px)').matches ? nav.offsetHeight : 0)+'px'); }")
    s = rep(s, "cur=h; hallLbl.textContent=h;",
            "cur=h; hallLbl.textContent=h; document.querySelectorAll('[data-railhall]').forEach(function(b){ "
            "var on=(+b.dataset.railhall===h); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on?'true':'false'); });")
    s = rep(s, "var a=e.target.closest('[data-fpview]'); if(!a) return;",
            "var rh=e.target.closest('[data-railhall]');\n"
            "    if(rh){ e.preventDefault(); if(view!=='explorer') show('explorer'); loadHall(+rh.dataset.railhall, lastCase); return; }\n"
            "    var a=e.target.closest('[data-fpview]'); if(!a) return;")
    return s


def payload_span(s, key):
    m = re.search(r'<script type="application/zstd;base64" id="fpz-%s">' % key, s)
    return m.end(), s.index("</script>", m.end())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--fast", action="store_true")
    ap.add_argument("--src", default=SRC); ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    s = open(a.src, encoding="utf-8", newline="").read()
    dctx = zs.ZstdDecompressor(max_window_size=2 ** 27)
    prm = zs.ZstdCompressionParameters.from_level(3 if a.fast else 19, window_log=WINDOW_LOG,
                                                  write_content_size=True, enable_ldm=True, threads=0)
    # long-distance matching at a 64 MB window: a third smaller, and the page's own decoder
    # (fzstd) reads it byte-exact -- verify_redesign.py checks every size's SHA-256 in a browser
    cctx = zs.ZstdCompressor(compression_params=prm)
    sizes, shas = {}, {}
    for h in HALLS:
        st, en = payload_span(s, "h%d" % h)
        new = patch_explorer(dctx.decompress(base64.b64decode(s[st:en])).decode("utf-8"), h).encode("utf-8")
        z = cctx.compress(new)
        assert dctx.decompress(z) == new
        sizes[h] = len(new); shas[h] = hashlib.sha256(new).hexdigest()
        s = s[:st] + base64.b64encode(z).decode() + s[en:]
        print("  %2d halls  %6.1f MB -> %5.2f MB  data unchanged" % (h, len(new) / 1e6, len(z) / 1e6), flush=True)
    raw = re.search(r"RAW=(\{[^}]*\})", s)
    s = s[:raw.start(1)] + json.dumps({str(h): sizes[h] for h in HALLS}) + s[raw.end(1):]
    for name in ("SIZING", "PLOT", "BASIS", "MAP"):
        key = "window.__FP_%s = " % name
        i = s.index(key) + len(key)
        val, end = json.JSONDecoder().raw_decode(s, i)
        s = s[:i] + js_str(patch_sub(val, name)) + s[end:]
    s = patch_shell(s)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write(s)
    with open(os.path.splitext(a.out)[0] + ".sha256.json", "w") as f:
        json.dump(shas, f)
    print("wrote %s  (%.1f MB)" % (a.out, os.path.getsize(a.out) / 1e6))


if __name__ == "__main__":
    main()
