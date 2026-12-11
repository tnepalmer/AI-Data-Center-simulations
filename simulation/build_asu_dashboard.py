#!/usr/bin/env python3
"""
build_asu_dashboard.py -- ASU-coloured copy of the official dark dashboard.

    python build_asu_dashboard.py            # full build (zstd level 19)
    python build_asu_dashboard.py --fast     # level 3, for checking colours only
    python build_asu_dashboard.py --light    # the light version (white pages, maroon accent, dark one-line panel)

Both versions also drop the version wording (v13, Rev numbers, results-basis line, physics hash,
drawing revision notes, the project map's version header and Change log tab).

Input  (read-only): ../Final Products/SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html
Output            : ../Final Products/Dashboard ASU/SMR_BESS_Dashboard_v13_ASU_STANDALONE.html

COLOUR ONLY.  Layout, text, structure and every run record are unchanged: the DATA line of
each explorer is hashed before and after and must not change.  Palette from the ASU brand
guide (brandguide.asu.edu, Color palette): Maroon #8C1D40, Gold #FFC627, secondary Green
#78BE20, Blue #00A3E0, Orange #FF7F32, Gray #747474, Copper #AF674B, Turquoise #4AB7C4,
Pink #E74973.  Dark surfaces are ASU's near-black with a faint maroon cast.

Chart series were checked with the dataviz palette validator on the dark surface.  ASU's
green and orange are indistinguishable for deuteranopes, so they never share a chart; the
two series that sit in the 6-8 dE floor band carry a dash pattern as a second cue.
Re-run after every rebuild of the shareable dashboard.  Needs: pip install zstandard
"""
import argparse, base64, hashlib, json, os, re
import zstandard as zs

HERE = os.path.dirname(os.path.abspath(__file__))
FP = os.path.join(os.path.dirname(HERE), "Final Products")
SRC = os.path.join(FP, "SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html")
OUT = os.path.join(FP, "Dashboard ASU", "SMR_BESS_Dashboard_v13_ASU_STANDALONE.html")
OUT_LIGHT = os.path.join(FP, "Dashboard ASU", "SMR_BESS_Dashboard_v13_ASU_LIGHT_STANDALONE.html")
HALLS = (6, 7, 8, 9, 10, 11)
WINDOW_LOG = 26          # fzstd mis-decodes 27 (see build_shareable_dashboard.py)

MAROON, GOLD = "#8C1D40", "#FFC627"
GREEN, BLUE, ORANGE, PINK, TURQ = "#78BE20", "#00A3E0", "#FF7F32", "#E74973", "#4AB7C4"
COPPER_LT = "#D9A07E"    # ASU Copper lifted for a dark surface (validator: passes normal-vision floor)

# warm near-black surfaces (ASU Gray 1 #191919 with a maroon cast)
BG, SURF, SURF2, SURF3 = "#141012", "#1D1719", "#262022", "#30292B"
LINE, LINE2 = "#3D3335", "#554548"
INK, INK2, INK3 = "#F2EDEE", "#C9C2C3", "#958B8D"


def rep(t, old, new, count=1):
    c = t.count(old)
    assert c == count, ("expected %d, found %d" % (count, c), old[:90])
    return t.replace(old, new)


# ------------------------------------------------------------------ explorer
# targeted first: series whose new colour depends on what they are, not on the old hex
EXPLORER_TARGETED = [
    ("name:'SMR output', line:{color:'#ff4488',width:1.5}", "name:'SMR output', line:{color:'%s',width:2}" % GOLD),
    ("name:'Slow storage', line:{color:'#3ddc97'}", "name:'Slow storage', line:{color:'%s'}" % BLUE),
    ("name:'Supercapacitor (fast)', line:{color:'#ffee00'}", "name:'Supercapacitor (fast)', line:{color:'%s'}" % GREEN),
    ("name:'Flywheel (fast)', line:{color:'#ff9900'}", "name:'Flywheel (fast)', line:{color:'%s',dash:'dash'}" % COPPER_LT),
    ("name:'Unmet load', line:{color:'#ff6b6b',width:2}", "name:'Unmet load', line:{color:'%s',width:2.5,dash:'dot'}" % PINK),
    ("name:'Network (480 V)', line:{color:'#97c459'}", "name:'Network (480 V)', line:{color:'%s',dash:'dash'}" % GREEN),
    ("['#3ddc97','#62a0ff','#ff9900','#c084fc'][i%4]", "['%s','%s','%s','%s'][i%%4]" % (BLUE, GOLD, GREEN, PINK)),
    # category cards: the score values in gold
    ("max: 25, color: '#62a0ff', sub: `${fmt(m.cat_power", "max: 25, color: '%s', sub: `${fmt(m.cat_power" % GOLD),
    ("max: 25, color: '#62a0ff', sub: `${fmt(m.cat_freq", "max: 25, color: '%s', sub: `${fmt(m.cat_freq" % GOLD),
    ("max: 20, color: '#62a0ff', sub: `${fmt(m.cat_volt", "max: 20, color: '%s', sub: `${fmt(m.cat_volt" % GOLD),
    ("max: 15, color: '#62a0ff', sub: `${fmt(m.cat_therm", "max: 15, color: '%s', sub: `${fmt(m.cat_therm" % GOLD),
    # one-line: SMR in an ASU maroon box with gold lettering; the main substation in copper
    ('fill="#3a1520" stroke="#ff4488"', 'fill="#4A0F22" stroke="#C2335F"'),
    ('fill="#1a1a3a" stroke="#7f77dd"', 'fill="#2E2220" stroke="#AF674B"'),
    # campus bar: selected size in gold with dark text
    ("background:#39d0d8;color:#0b0e13", "background:%s;color:#191919" % GOLD),
    # heatmap keeps the original red -> yellow -> green score scale (green good, red bad)
]

# then every remaining literal, old -> new (lower-case, as the generator writes them)
EXPLORER_MAP = [
    # theme tokens
    ("--bg: #0a0e17", "--bg: " + BG), ("--surface: #111827", "--surface: " + SURF),
    ("--surface2: #1a2236", "--surface2: " + SURF2), ("--surface3: #232e47", "--surface3: " + SURF3),
    ("--border: #263354", "--border: " + LINE), ("--border2: #334670", "--border2: " + LINE2),
    ("--text: #e4e8f1", "--text: " + INK), ("--text2: #94a3c0", "--text2: " + INK2), ("--text3: #5e6e8a", "--text3: " + INK3),
    ("--accent: #6c8cff", "--accent: " + GOLD), ("--accent2: #3b5bdb", "--accent2: " + MAROON),
    ("--good: #34d399", "--good: " + GREEN), ("rgba(52,211,153,", "rgba(120,190,32,"),
    ("--warn: #fbbf24", "--warn: " + ORANGE), ("rgba(251,191,36,", "rgba(255,127,50,"),
    ("--bad: #f87171", "--bad: " + PINK), ("rgba(248,113,113,", "rgba(231,73,115,"),
    ("--blue: #60a5fa", "--blue: " + BLUE), ("--purple: #a78bfa", "--purple: " + TURQ),
    ("--cyan: #22d3ee", "--cyan: " + TURQ), ("--pink: #f472b6", "--pink: " + PINK),
    ("rgba(108,140,255,.3)", "rgba(255,198,39,.45)"), ("rgba(108,140,255,0.05)", "rgba(255,198,39,0.06)"),
    ("rgba(6, 16, 31, 0.7)", "rgba(12, 8, 9, 0.6)"), ("rgba(10,14,23,.74)", "rgba(20,16,18,.74)"),
    ("%235e6e8a", "%23958B8D"),
    # series and status
    ("#62a0ff", BLUE), ("#3ddc97", GREEN), ("#ff6b6b", PINK), ("#ff0000", "#FF4D6D"), ("#ff9944", ORANGE),
    ("#f5b74f", GOLD), ("#fac775", GOLD), ("#ba7517", "#C99A1E"), ("#c084fc", TURQ), ("#97c459", GREEN),
    ("#b4b2a9", "#BFBFBF"), ("#5f5e5a", "#747474"), ("#6b6b60", "#9A9A9A"), ("#3a7a5a", "#6FBAC2"), ("#4a7a22", "#9CC95F"),
    ("#ff4488", "#C2335F"), ("#ff8ab0", GOLD), ("#cc6688", "#E9B8C6"), ("#5a1010", "#4A0F22"),
    ("#ffee00", GREEN), ("#ff9900", COPPER_LT),
    # one-line boxes
    ("#16243d", "#2A2224"), ("#6b7f9e", "#8E8486"), ("#a9b7d0", "#D2CACB"), ("#26385b", LINE), ("#263354", LINE),
    ("#0c2240", "#062A3A"), ("#378add", BLUE), ("#85b7eb", "#8ED8F5"), ("#5590cc", "#4FB9E3"), ("#3a5a8a", "#1F6F8F"),
    ("#08321e", "#0B2C30"), ("#1d9e75", TURQ), ("#5dcaa5", "#8FD6DE"),
    ("#3a2800", "#3A2C05"), ("#ef9f27", GOLD),
    ("#0a2810", "#1C2E08"), ("#639922", GREEN),
    ("#2a1030", "#3A1220"), ("#d4537e", PINK), ("#ed93b1", "#F49BB3"),
    ("#7f77dd", "#AF674B"), ("#afa9ec", "#E3B9A6"), ("#8882bb", "#C9937D"),
    # text and chrome
    ("#e4e8f1", INK), ("#edf2ff", INK), ("#08111f", "#191919"), ("#c9d4df", "#E2DBDC"),
    ("#101a1c", SURF), ("#0b0e13", "#191919"), ("#39d0d8", GOLD), ("#3fb950", GREEN), ("#f0883e", ORANGE),
    ("#ffb454", GOLD), ("#d29922", GOLD), ("#2a2110", "#2E2405"), ("#e3b341", "#FFD566"),
    ("#5b6680", "#6E6466"), ("#141b2b", "#1A1416"), ("#1d2b47", "#2E2426"), ("#33476e", "#4A3C3F"),
    ("#3a4356", "#4A3C3F"), ("#1a2236", SURF2),
]

EXPLORER_CSS = """<style id="asu-css">
/* ASU accents: a maroon rule over the title card, gold for focus and the selected heatmap cell */
.header{border-top:4px solid %(m)s}
.header h1 span{color:%(g)s}
select:focus-visible,button:focus-visible{outline:2px solid %(g)s;outline-offset:2px}
.heatmap-cell.selected{outline-color:%(g)s}
.table tr:hover{background:rgba(255,198,39,.05)}
</style>
""" % {"m": MAROON, "g": GOLD}


RELABEL_JS = """
/* display label: "No fast layer" -> "No fast layer (inverter only)", applied to the loaded data so
   selectors, heatmap, rankings and CSVs all agree */
(function(){
  var rx=/No fast layer(?! \\()/g, NEW='No fast layer (inverter only)';
  function walk(o){
    if(Array.isArray(o)){ if(o.length && typeof o[0]==='number') return;
      for(var i=0;i<o.length;i++){ var v=o[i]; if(typeof v==='string'){ if(v.indexOf('No fast layer')>=0) o[i]=v.replace(rx,NEW); } else if(v&&typeof v==='object') walk(v); } return; }
    for(var k in o){ var v=o[k]; if(typeof v==='string'){ if(v.indexOf('No fast layer')>=0) o[k]=v.replace(rx,NEW); } else if(v&&typeof v==='object') walk(v); }
  }
  ['A','B'].forEach(function(a){ if(DATA[a]) walk(DATA[a]); });
})();"""


def patch_explorer(t, h, light=False):
    i0 = t.index("const DATA = "); i1 = t.index("\n", i0)
    data_sha = hashlib.sha256(t[i0:i1].encode()).hexdigest()
    head, data, tail = t[:i0], t[i0:i1], t[i1:]
    for old, new in EXPLORER_TARGETED:
        if old in head:
            head = rep(head, old, new)
        else:
            tail = rep(tail, old, new)
    for old, new in EXPLORER_MAP:
        head = head.replace(old, new)
        tail = tail.replace(old, new)
    head = rep(head, "</head>", EXPLORER_CSS + "</head>")
    head = rep(head, "</head>", _light_explorer_css() + THEME_EXPLORER_CSS + "</head>")
    tail = RELABEL_JS + THEME_PLOTLY_JS + tail                       # right after the DATA line; DATA bytes untouched
    tail = rep(tail, '"No fast layer",', '"No fast layer (inverter only)",')   # fastOptions
    out = clean_explorer(head + data + tail)
    j0 = out.index("const DATA = "); j1 = out.index("\n", j0)
    assert hashlib.sha256(out[j0:j1].encode()).hexdigest() == data_sha, "DATA changed at %d halls" % h
    return out


# ------------------------------------------------------------------ the framed pages
DARK_SEL = ':root[data-theme="dark"],:root:where(:not([data-theme="light"]))'
SUB_CSS = {
    "SIZING": DARK_SEL + "{--page:%s;--surface:%s;--surface2:%s;--ink:%s;--ink2:%s;--muted:%s;--grid:%s;--axis:%s;"
              "--s1:%s;--s2:%s;--s3:%s;--accent:%s;--good:%s;--warn:%s;--serious:%s;--crit:%s}"
              % (BG, SURF, SURF2, INK, INK2, INK3, "#352C2E", "#4A3F41", GOLD, BLUE, PINK, GOLD, GREEN, GOLD, ORANGE, PINK),
    "PLOT": DARK_SEL + "{--bg:%s;--sheet:%s;--sheet2:%s;--ink:%s;--ink2:%s;--ink3:%s;--rule:%s;--rule2:%s;"
            "--smr:#D4507A;--bess:%s;--gpu:%s;--relay:#FF5A5A;--acc:%s;--tes:%s;--grid:#BFBFBF;--load:%s;--gas:%s;--on:%s;--on-ink:%s}"
            % (BG, SURF, SURF2, INK, INK2, INK3, LINE, "#2B2325", GREEN, GOLD, TURQ, COPPER_LT, BLUE, ORANGE, GOLD, "#191919"),
    "BASIS": DARK_SEL + "{--page:%s;--surface:%s;--surface2:%s;--ink:%s;--ink2:%s;--muted:%s;--s1:%s;--good:%s;--warn:%s;--serious:%s}"
             % (BG, SURF, SURF2, INK, INK2, INK3, BLUE, GREEN, GOLD, PINK),
}
SUB_EXTRA = "h1{border-left:4px solid %s;padding-left:12px}" % MAROON

MAP_CSS = ("<style id=\"asu-css\">:root{--bg:%s;--panel:%s;--panel2:%s;--line:%s;--tx:%s;--tx2:%s;--tx3:%s;"
           "--smr:%s;--grid:#BFBFBF;--bess:%s;--tes:%s;--load:%s;--gpu:#D45A82;--relay:#FF5A5A;--acc:%s}"
           "header{border-top:4px solid %s}</style>"
           % (BG, SURF, SURF2, LINE, INK, INK2, INK3, ORANGE, GREEN, COPPER_LT, BLUE, GOLD, MAROON))
MAP_MAP = [("#ff7b72", "#FF5A5A"), ("#5fd97e", GREEN), ("#79b8ff", BLUE), ("#0a0d12", "#120E10"),
           ("#12341f", "#1C2E08"), ("#3a2e12", "#3A2E08"), ("#e3b341", GOLD), ("#3c1618", "#3D1220"),
           ("#3a1616", "#3D1220"), ("#1e2a3a", "#2B2224"), ("#11161d", "#1A1416"), ("#111a1c", "#1A1416"),
           ("#101a1c", "#1A1416"), ("#242b35", "#352C2E"), ("#95a3b4", "#BFB6B8"), ("#ff8a80", "#FF5A5A"),
           ("#0b0e13", BG), ("#3d4757", "#4A3F41"), ("#39d0d8", GOLD), ("#58a6ff", BLUE), ("#3fb950", GREEN),
           ("#f0883e", ORANGE), ("#a371f7", "#D45A82"), ("#f85149", "#FF5A5A"), ("#d29922", COPPER_LT)]


def patch_sub_both(p, name):
    """SIZING / PLOT / BASIS: one copy carrying both theme token sets, switched by data-theme."""
    p = clean_sub(p, name)
    css = '<style id="asu-css">%s%s%s%s</style>' % (SUB_CSS[name], LIGHT_SUB[name], SUB_EXTRA, (L_SEL + ' body{background:%s!important}' + L_SEL + ' .wrap{background:#E8E8E8;border-left:4px solid #FFC627;border-radius:8px;padding:24px 28px 30px!important;margin-top:20px!important;margin-bottom:20px!important;box-shadow:0 1px 3px rgba(0,0,0,.08)}') % L_PAGE)
    k = p.index("</style>", p.index("<style>")) + len("</style>")
    p = p[:k] + css + p[k:]
    i = p.rindex("</body>")
    return p[:i] + THEME_SUB_JS + p[i:]


def patch_sub(p, name, light=False):
    p = clean_sub(p, name)
    if light:
        if name == "MAP":
            i = p.index("<title>SMR + BESS Project Map</title>")
            body = p[i:]
            for a, b in L_MAP_MAP:
                body = re.sub(re.escape(a), b, body, flags=re.I)
            p = p[:i] + body
            j = p.index("</style>", i) + len("</style>")
            return p[:j] + L_MAP_CSS + p[j:]
        p = rep(p, '<html lang="en" data-theme="dark">', '<html lang="en" data-theme="light">')
        css = '<style id="asu-css">%s%s</style>' % (LIGHT_SUB[name], SUB_EXTRA)
        k = p.index("</style>", p.index("<style>")) + len("</style>")
        return p[:k] + css + p[k:]
    if name == "MAP":
        i = p.index("<title>SMR + BESS Project Map</title>")
        body = p[i:]
        for a, b in MAP_MAP:
            body = re.sub(re.escape(a), b, body, flags=re.I)
        p = p[:i] + body
        j = p.index("</style>", p.index("<title>SMR + BESS Project Map</title>")) + len("</style>")
        return p[:j] + MAP_CSS + p[j:]
    css = '<style id="asu-css">%s%s</style>' % (SUB_CSS[name], SUB_EXTRA)
    k = p.index("</style>", p.index("<style>")) + len("</style>")   # right after the page's own stylesheet
    return p[:k] + css + p[k:]


def js_str(s):
    return json.dumps(s, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


# ------------------------------------------------------------------ the shell
SHELL_MAP = [
    (":root{--bg:#0b0e13;--panel:#111827;--line:#263354;--ink:#e4e8f1;--mute:#94a3c0;--acc:#39d0d8}",
     ":root{--bg:%s;--panel:%s;--line:%s;--ink:%s;--mute:%s;--acc:%s}" % (BG, SURF, LINE, INK, INK2, GOLD)),
    ("padding:10px 18px;background:var(--bg);border-bottom:1px solid var(--line);",
     "padding:10px 18px;background:%s;border-bottom:3px solid %s;" % (MAROON, GOLD)),
    ("#fpTabs .t{font:inherit;font-weight:600;color:var(--mute);background:var(--panel);border:1px solid var(--line);",
     "#fpTabs .t{font:inherit;font-weight:600;color:#F3DCE3;background:rgba(0,0,0,.18);border:1px solid rgba(255,255,255,.28);"),
    ("#fpTabs .t:hover{color:var(--ink)}", "#fpTabs .t:hover{color:#fff;border-color:%s}" % GOLD),
    ("#fpTabs .t.on{color:var(--bg);background:var(--acc);border-color:var(--acc)}",
     "#fpTabs .t.on{color:#191919;background:var(--acc);border-color:var(--acc)}"),
    ("#fpTabs .ttl{font-weight:700;margin-right:10px}", "#fpTabs .ttl{font-weight:700;margin-right:10px;color:#fff}"),
    ("color:#e3b341;font-size:12px}", "color:%s;font-size:12px}" % GOLD),
    ("background:#0d1117}", "background:%s}" % BG),
    ("min-height:100vh;background:#0d0d0d}", "min-height:100vh;background:%s}" % BG),
    ("background:#0e1116}", "background:%s}" % BG),
    ("background:rgba(11,14,19,.92);", "background:rgba(20,16,18,.92);"),
    ("#fpLoading .err{color:#f85149}", "#fpLoading .err{color:%s}" % PINK),
]


def patch_shell(s, light=False):
    a = s.index("<style>"); b = s.index("</style>", a)
    css = s[a:b]
    for old, new in SHELL_MAP:
        css = rep(css, old, new)
    css += "#fpTabs .t:focus-visible{outline:2px solid %s;outline-offset:2px}\n" % GOLD
    css += SHELL_THEME_CSS
    s = clean_shell(s[:a] + css + s[b:])
    s = rep(s, "</nav>", '<button type="button" id="thm" class="thm" role="switch" aria-checked="false" aria-label="Light theme"><i></i></button>\n</nav>\n' + SHELL_THEME_JS, 1)
    s = sub(s, r'(<button type="button" class="t on" data-fpview="explorer">.*?</button>)', r'\1\n  <button type="button" class="t" data-fpview="heatmap">Score heatmap</button>', 1, re.S)
    s = rep(s, "</nav>\n" + SHELL_THEME_JS, "</nav>\n" + SHELL_THEME_JS + SHELL_PAGES_JS)
    s = rep(s, "fr.srcdoc=window.__FP_SIZING;", "fr.srcdoc=FPTH(window.__FP_SIZING);")
    s = rep(s, "pf.srcdoc=window.__FP_PLOT;", "pf.srcdoc=FPTH(window.__FP_PLOT);")
    s = rep(s, "bf.srcdoc=window.__FP_BASIS;", "bf.srcdoc=FPTH(window.__FP_BASIS);")
    s = rep(s, "mf.srcdoc=window.__FP_MAP;", "mf.srcdoc=FPMAP();")
    s = rep(s, "var parts=[u.subarray(0,i)].concat(PLOTLY, [u.subarray(i+MARK.length)]);",
            "var parts=[u.subarray(0,i), enc.encode('<script>'+(window.FPTHEME==='light'?'document.documentElement.classList.add(\\'light\\');':'')+(window.FPMODE==='heatmap'?'document.documentElement.classList.add(\\'hm\\');':'')+'<\\/script>')].concat(PLOTLY, [u.subarray(i+MARK.length)]);")
    s = rep(s, "if(d.fp==='ready' && pendingCarry)",
            "if(d.fp==='ready'){ ef.contentWindow.postMessage({fp:'campus', html:window.__FP_PLOT_EMBED, h:cur}, '*'); ef.contentWindow.postMessage({fp:'mode', v:window.FPMODE||'explorer'}, '*'); }\n      if(d.fp==='ready' && pendingCarry)")
    return s


# ================================================================== wording: no version talk
def sub(t, pat, new, n=1, flags=0):
    out, k = re.subn(pat, new, t, flags=flags)
    assert k == n if n is not None else True, ("expected %s, found %d" % (n, k), pat[:90])
    return out

ABOUT_CSS = """<style id="asu-about">
.howto-about{margin:4px 0 14px;padding:0 0 12px;border-bottom:1px solid var(--border)}
.howto-about h1{font-size:18px;font-weight:700;margin:0 0 6px;letter-spacing:-.2px}
.howto-about h1 span{color:var(--accent)}
.howto-about .sub{margin-bottom:0;font-size:13px}
</style>
"""

SNAP_JS = """<style id="asu-snap">
#snapNote{margin:-6px 0 14px;padding:7px 12px;border-left:3px solid var(--accent);background:var(--surface2);
  border-radius:0 6px 6px 0;font-size:12.5px;color:var(--text2);transition:opacity .4s}
#snapNote[hidden]{display:none}
#snapNote b{color:var(--text)}
</style>
<script>
/* Drop-downs auto-correct to a combination that was simulated, so no selection is a dead end.
   Runs in the capture phase on document, i.e. before the page's own change handlers. */
(function(){
  var FULL='Supercapacitor + flywheel 66.5 MW', NONE='No fast layer (inverter only)';
  function ok(s,f,e){ return combos.some(function(c){ return c.smr===s && c.fast===f && c.ess===e; }); }
  function gfOf(s){ var c=combos.find(function(k){ return k.smr===s && /Grid-forming/.test(k.ess); }); return c?c.ess:null; }
  function isGF(e){ return /Grid-forming/.test(e); }
  var note=document.createElement('div'); note.id='snapNote'; note.hidden=true; note.setAttribute('role','status');
  var row=document.getElementById('smrSelect'), last=document.getElementById('scenarioSelect');
  while(row && !row.contains(last)) row=row.parentElement;
  var tmr=null;
  function say(html){ note.innerHTML=html; note.hidden=false; note.style.opacity=1; clearTimeout(tmr);
    tmr=setTimeout(function(){ note.style.opacity=0; setTimeout(function(){ note.hidden=true; },400); },6000); }
  function short(sel){ var o=sel.selectedOptions[0]; return o?o.textContent:sel.value; }
  function reactor(){ return short(smrSelect).replace(/\\s*\\(.*$/,''); }
  function snap(e){
    var id=e.target && e.target.id;
    if(['smrSelect','fastSelect','essSelect','scenarioSelect'].indexOf(id)<0) return;
    var s=smrSelect.value, f=fastSelect.value, x=essSelect.value;
    if(ok(s,f,x)) return;
    var g=gfOf(s), msg='';
    if(id==='essSelect' && !isGF(x) && f===NONE){            /* battery fleet picked while "No fast layer" */
      if(ok(s,FULL,x)){ fastSelect.value=FULL; msg='Fast layer set to <b>'+FULL+'</b> &mdash; battery fleets were only run with a fast layer.'; }
    } else if(isGF(x) && g && x!==g && ok(s,f,g)){           /* another reactor's (or size's) inverter */
      essSelect.value=g; msg='Storage set to <b>'+g+'</b>, the grid-forming inverter sized for '+reactor()+'.';
    } else if(f===NONE && g && ok(s,f,g)){                   /* "No fast layer" picked with a battery fleet */
      essSelect.value=g; msg='Storage set to <b>'+g+'</b> &mdash; "No fast layer" was only run with a grid-forming inverter.';
    }
    if(!ok(smrSelect.value,fastSelect.value,essSelect.value)){   /* fallback: nearest run for this reactor */
      var c=combos.find(function(k){ return k.smr===s && k.fast===f; }) || combos.find(function(k){ return k.smr===s; });
      if(c){ fastSelect.value=c.fast; essSelect.value=c.ess; msg='Set to the nearest simulated combination for '+reactor()+'.'; }
    }
    /* silent: no note */
  }
  document.addEventListener('change', snap, true);
})();
</script>
"""

LAYOUT_JS = """<style id="asu-layout">
.arch-bar{display:none!important}            /* its switch moves into the campus bar; the overlay option goes */
#campus-bar .cb-arch{float:right;display:inline-flex;align-items:center;gap:10px;margin-left:16px}
#campus-bar .cb-arch .arch-lbl{font-size:13px;font-weight:600}
#campus-bar .cb-arch .arch-switch{width:46px;height:24px;border-radius:12px}
#campus-bar .cb-arch .arch-switch i{top:2px;left:2px;width:18px;height:18px}
#campus-bar .cb-arch .arch-switch[aria-checked="true"] i{left:24px}
#campusPanel{margin-bottom:16px}
#campusPanel iframe{display:block;width:100%;border:0;height:640px;background:transparent}
</style>
<script>
(function(){
  /* 1. Grid-parallel / Islanded switch into the campus-size bar (nodes moved, listeners kept) */
  var bar=document.getElementById('campus-bar'), a=document.getElementById('lblA'),
      sw=document.getElementById('archSwitch'), b=document.getElementById('lblB');
  if(bar && a && sw && b){ var g=document.createElement('span'); g.className='cb-arch';
    g.appendChild(a); g.appendChild(sw); g.appendChild(b);
    var ctr0=document.querySelector('.grid.controls'); if(ctr0) ctr0.appendChild(g); else bar.insertBefore(g, bar.firstChild); }
  /* 2. the campus plot plan for the selected case, on the main page */
  var dw=document.querySelector('.diagram-wrap'); if(!dw) return;
  var row=dw.parentElement, p=document.createElement('div');
  p.className='panel'; p.id='campusPanel';
  p.innerHTML='<div class="section-title">Campus plot plan</div><iframe id="campusFrame" title="Campus plot plan for the selected case"></iframe>';
  row.parentNode.insertBefore(p, row.nextSibling);
  var fr=p.querySelector('iframe'), H=8, ready=false;
  function rx(){ var t=(smrSelect.selectedOptions[0]||{}).textContent||smrSelect.value;
    return /BWRX/i.test(t)?'BWRX-300':(/Natrium/i.test(t)?'Natrium':'NuScale'); }
  function arch(){ return sw && sw.getAttribute('aria-checked')==='true' ? 'B' : 'A'; }
  function sel(){ if(ready && fr.contentWindow) fr.contentWindow.postMessage({fp:'select', r:rx(), h:H, a:arch()}, '*'); }
  fr.addEventListener('load', function(){ ready=true; sel(); });
  addEventListener('message', function(e){
    var d=e.data; if(!d||typeof d!=='object') return;
    if(e.source===parent && d.fp==='campus' && d.html){ H=+d.h||H; if(!fr.srcdoc) fr.srcdoc=d.html.replace('data-theme=\"dark\"','data-theme=\"'+(window.__asuTheme||'dark')+'\"'); else sel(); }
    if(e.source===fr.contentWindow && d.fp==='h' && d.v>0) fr.style.height=d.v+'px';
  });
  smrSelect.addEventListener('change', sel);
  if(sw) sw.addEventListener('click', function(){ setTimeout(sel,0); });
})();
</script>
"""

EMBED_CSS = """<style id="asu-embed">
html,body{background:transparent!important}
:root[data-theme][data-theme] body{background:transparent!important}
:root[data-theme][data-theme] .wrap{background:transparent!important;padding:0!important;margin:0!important;border-radius:0!important}
.wrap{padding:0!important;margin:0!important;max-width:none!important}
.wrap>*:not(.sheet):not(.keep){display:none!important}
h2.keep{margin:18px 0 8px}
.sheet{margin:0!important}
.svgwrap svg{max-height:560px;width:auto!important;max-width:100%;margin:0 auto}
</style>"""

STUDY_CSS = """<style id="asu-study">
html,body{background:transparent!important}
:root[data-theme][data-theme] body{background:transparent!important}
:root[data-theme][data-theme] .wrap{background:transparent!important;padding:0!important;margin:0!important;border-radius:0!important}
.wrap{padding:0!important;margin:0!important;max-width:none!important}
.wrap>h1,.wrap>.lede,.wrap>.pick,.sheet,.hide{display:none!important}
#cmp tbody tr{cursor:default!important}
.wrap>h2:first-of-type,.wrap>h2:first-of-type+.scroll{display:none!important}   /* "This case" lives on the main page */
</style>"""

LAYOUT_CARD = """<div class="card"><h2>Campus layout</h2><iframe id="layoutFrame" title="Campus layout"
 style="display:block;width:100%%;border:0;height:1400px;background:transparent"></iframe></div>
<script>(function(){var f=document.getElementById('layoutFrame');f.srcdoc=(%s).replace('data-theme=\"dark\"','data-theme=\"'+document.documentElement.getAttribute('data-theme')+'\"');
addEventListener('message',function(e){var d=e.data;if(e.source===f.contentWindow&&d&&d.fp==='h'&&d.v>0)f.style.height=d.v+'px';});})();</script>
"""

def clean_explorer(t):
    t = rep(t, "Microgrid — v13 · ", "Microgrid · ", 2)                       # <title> and document.title
    t = rep(t, "Dashboard <span>v13</span> ", "Dashboard ")
    t = rep(t, "v13: 9 commercial battery fleets", "9 commercial battery fleets")
    t = sub(t, r'[ \t]*<span class="chip">v13 — Senior Design</span>\r?\n', "")
    t = rep(t, "SMR/BESS Microgrid Simulation v13 — ", "SMR / BESS Microgrid Simulation — ")
    t = sub(t, r"\d+ halls is the sweep of record\. ", "", None)
    t = sub(t, r'<br><span style="opacity:\.8">.*?</span></div>', "</div>", 1, re.S)
    t = sub(t, r' <a href="#" data-fpgo="plot"[^>]*>Plot plan &rarr;</a>', "")   # campus bar: sizes only
    t = sub(t, r" &nbsp;&middot;&nbsp; loading of each reactor&rsquo;s published rating:.*?Natrium <b>[^<]*</b>", "", 1, re.S)
    t = rep(t, "'batch_v13_all_results.csv'", "'smr_bess_all_results.csv'")
    t = rep(t, "'batch_v13_rankings.csv'", "'smr_bess_rankings.csv'")
    # the title box moves into "How to read this page"; its pills go entirely
    m = re.search(r'<div class="header">\s*(<h1>.*?</h1>)\s*(<div class="sub">.*?</div>)\s*<div class="chipbar">.*?</div>\s*</div>', t, re.S)
    assert m, "header block not found"
    t = t[:m.start()] + t[m.end():]
    t = rep(t, "<summary><b>How to read this page</b> &mdash; what a run is,",
            "<summary><b>How to read this page</b> &mdash; what was simulated, what a run is,")
    i = t.index("</summary>", t.index('<details class="panel howto"')) + len("</summary>")
    t = t[:i] + '\n  <div class="howto-about">' + m.group(1) + m.group(2) + '</div>' + t[i:]
    # architecture switch: just the two names
    t = rep(t, "Grid-parallel <small>architecture A</small>", "Grid-parallel")
    t = rep(t, "Islanded <small>architecture B</small>", "Islanded")
    t = sub(t, r'\s*<span class="arch-hint">.*?</span>', "", 1, re.S)
    t = rep(t, "</head>", ABOUT_CSS + "</head>")
    t = rep(t, "</body>", SNAP_JS + LAYOUT_JS + MINI_HM_JS + THEME_EXPLORER_JS + "</body>")
    a = t.index("function renderScoreBreakdown"); b = t.index("// ═══ DETAIL TEXT", a)
    seg = t[a:b]; k = [0]
    def _alt(m):
        k[0] += 1; return "color: 'var(--bar-%s)' }" % ("a" if k[0] % 2 else "b")
    seg = re.sub(r"color: '#[0-9A-Fa-f]{6}' \}", _alt, seg); assert k[0] == 5, k
    t = t[:a] + seg + t[b:]
    t = diagram_asu(t)
    t = sub(t, r'html = `<div class="ad-head"><b>Islanding effect for this selection \(B &minus; A\)</b>.*?<div class="ad-grid">\$\{cells\}</div>`;',
            'html = `<div class="ad-head"><span>Islanded <b style="color:${verdictColor(B.metrics.verdict)}">${fmt(B.metrics.weighted_score,1)} ${B.metrics.verdict}</b></span>'
            '<span>Grid-parallel <b style="color:${verdictColor(A.metrics.verdict)}">${fmt(A.metrics.weighted_score,1)} ${A.metrics.verdict}</b></span></div>`;', 1, re.S)
    # S7b adequacy view in the same palette as the other scenarios
    a = t.index("S7b ADEQUACY DISPLAY"); b = t.index("})();", a)
    seg = t[a:b]
    seg = sub(seg, r"color: '#00A3E0', sub:", "color: '%s', sub:" % GOLD, 3)
    k2 = [0]
    def _alt2(m):
        k2[0] += 1; return m.group(1) + "'var(--bar-%s)'" % ("a" if k2[0] % 2 else "b")
    seg = re.sub(r"(label: '(?:Served|Import|Endure)', earned: [^}]*?color: )'#[0-9A-Fa-f]{6}'", _alt2, seg); assert k2[0] == 3, k2
    t = t[:a] + seg + t[b:]
    t = sub(t, r'(<div class="small" style="color:var\(--text3\);margin:0 0 8px;">)\$\{ARCH_NAME\[ARCH\]\} &middot; <b>Avg</b> is this architecture.*?Click a column to sort\.(</div>)',
            r"\1${ARCH_NAME[ARCH]} &middot; points of 100. <b>Avg</b> is this architecture&rsquo;s own mean; <b>7-scenario mean</b> compares across both; "
            r"<b>Islanded &minus; grid</b> is the change from islanding. Click a column to sort.\2", 1, re.S)
    t = sub(t, r'(<!-- ═══ HEATMAP ═══ -->\s*<div class="panel")', r'\1 id="hmPanel"', 1)
    t = sub(t, r'(<!-- ═══ RANKINGS ═══ -->\s*<div class="panel")', r'\1 id="rkPanel"', 1)
    t = rep(t, "</body>", PAGE_MODE_JS + "</body>")
    # the six scored-term tiles go straight under the category cards
    m = re.search(r'<!-- ═══ v10 SUB-METRICS ═══ -->\r?\n(<div class="grid sub-metrics-grid"[^>]*></div>)\r?\n', t)
    assert m, "sub-metric tiles not found"
    t = t[:m.start()] + t[m.end():]
    t = rep(t, '<div class="grid metrics-grid" style="margin-bottom:10px;" id="categoryCards"></div>',
            '<div id="scoreRow"><div class="grid metrics-grid" id="categoryCards"></div>' + m.group(1) + '</div>')
    return t

# ================================================================== project map restructure
def _pane(p, pid):
    st = p.index('<section class="pane" id="%s">' % pid)
    return st, p.index("</section>", st) + len("</section>")

def _subpane(p, sid):
    st = p.index('<section class="subpane%s" id="%s">' % (" on" if sid == "ta" else "", sid))
    return st, p.index("</section>", st) + len("</section>")

WB_LINK = ("document.querySelector('.tab[data-p=&quot;wb&quot;]').click();"
           "document.querySelector('.subtab[data-s=&quot;td&quot;]').click();return false;")

def restructure_map(p):
    # --- harvest
    st, en = _pane(p, "trk"); trk = p[st:en]
    cards = dict(re.findall(r'<!-- ([A-Z]) -->\s*(<div class="trk">.*?)(?=\s*<!-- [A-Z] -->|\s*</section>)', trk, re.S))
    assert set("ABCDEFGHR") <= set(cards), sorted(cards)
    cards = {k: '<div class="wbintro" style="margin-bottom:16px">' + v + '</div>' for k, v in cards.items()}   # stays open: the fold script skips it
    st, en = _pane(p, "dsm"); dsm = p[st:en]
    dsm_inner = dsm[dsm.index(">") + 1: dsm.rindex("</section>")]
    st, en = _pane(p, "std"); std = p[st:en]
    std_tail = std[std.index("<h3>Targeted studies</h3>"): std.rindex("</section>")]
    std_tail = rep(std_tail, "document.querySelector('.tab[data-p=&quot;dsm&quot;]').click();return false;\">Track&nbsp;D sources &amp; method</a>",
                   WB_LINK + "\">Track&nbsp;D workbench</a>")
    # --- remove panes and their tabs
    for pid in ("std", "trk", "dsm", "next", "out"):
        st, en = _pane(p, pid); p = p[:st] + p[en:]
    p = sub(p, r'\s*<button class="tab" data-p="(?:std|dsm|next|trk|out)">[^<]*</button>', "", 5)
    p = rep(p, '<button class="tab" data-p="scn">The 8 scenarios</button>', '<button class="tab" data-p="scn">Scenarios &amp; studies</button>')
    # --- one Scenarios & studies tab
    p = sub(p, r'<h2>The eight scenarios &mdash;.*?</h2>\s*<p class="note">.*?</p>',
            '<h2>Scenarios and studies</h2>\n  <p class="note">Every configuration runs all eight scenarios: a minute-by-minute dispatch run '
            'and one ANDES transient window on its fastest event. Each card gives the power view, what the model does and plain English, '
            'with the result in the footer (means of the 27 configurations per reactor at 8 halls; A grid-parallel, B islanded). '
            'The targeted studies at the end each answer one question outside the sweep.</p>', 1, re.S)
    st, en = _pane(p, "scn")
    p = p[:en - len("</section>")] + "\n  " + std_tail + "\n" + p[en - len("</section>"):]
    # --- track descriptions at the top of each workbench
    for sid, k in (("ta", "A"), ("tc", "C"), ("td", "D"), ("tf", "F"), ("tg", "G"), ("trf", "R")):
        st, en = _subpane(p, sid); h = p.index("</h2>", st) + len("</h2>")
        p = p[:h] + "\n  " + cards[k] + "\n" + p[h:]
    p = sub(p, r'The &ldquo;What the tracks are&rdquo; tab explains what Track&nbsp;\w <em>is</em>\. This tab', "This tab", 4)
    for sid, k, title, before in (("tb", "B", "Track B &mdash; load profile from grid data", "tc"),
                                  ("te", "E", "Track E &mdash; second-tool validation", "tf"),
                                  ("th", "H", "Track H &mdash; water rights and usage", "tfp")):
        st = p.index('<section class="subpane" id="%s">' % before)
        p = p[:st] + '<section class="subpane" id="%s">\n  <h2>%s</h2>\n  %s\n</section>\n' % (sid, title, cards[k]) + p[st:]
    p = rep(p, '<button class="subtab on" data-s="ta" title="Track A workbench">A</button>',
            '<button class="subtab on" data-s="ta" title="Track A workbench">A</button>\n    <button class="subtab" data-s="tb" title="Track B">B</button>')
    p = rep(p, '<button class="subtab" data-s="td" title="Track D workbench">D</button>',
            '<button class="subtab" data-s="td" title="Track D workbench">D</button>\n    <button class="subtab" data-s="te" title="Track E">E</button>')
    p = rep(p, '<button class="subtab" data-s="tg" title="Track G workbench">G</button>',
            '<button class="subtab" data-s="tg" title="Track G workbench">G</button>\n    <button class="subtab" data-s="th" title="Track H">H</button>')
    # --- Track D sources and method at the end of the Track D workbench
    st, en = _subpane(p, "td")
    p = p[:en - len("</section>")] + '\n  <div style="margin-top:28px">' + dsm_inner + "</div>\n" + p[en - len("</section>"):]
    # --- the commercial question into Future ideas
    p = rep(p, "<h3>If this becomes a business</h3>",
            '<h3>If this becomes a business</h3>\n\n  <div class="card" style="border-left:4px solid var(--acc)"><p style="margin:0">'
            '<b>The commercial pitch is still open.</b> On price, on-site power loses: $275&ndash;331/MWh, 1.9&ndash;3.8&times; a firm '
            'nuclear PPA. The candidates are firm clean power without the grid interconnection queue, or a second-of-a-kind fleet.</p></div>')
    # --- links and mentions that pointed at the removed tabs
    p = rep(p, "return false;\">The 8 scenarios</a></td><td>What each test does", "return false;\">Scenarios &amp; studies</a></td><td>What each test does")
    p = sub(p, r'<a href="#" onclick="document\.querySelector\(\'\.tab\[data-p=&quot;out&quot;\]\'\)\.click\(\);return false;">Open questions</a> and (<a [^>]*>Future ideas</a></td><td>)What is still undecided and what we would do next\.',
            r"\1What we would do next, and the open commercial question.")
    p = rep(p, "document.querySelector('.tab[data-p=&quot;trk&quot;]').click();return false;\">What the tracks are</a>",
            "document.querySelector('.tab[data-p=&quot;wb&quot;]').click();return false;\">Workbenches</a>")
    p = rep(p, "Questions raised within a track; open ones are on the Open questions tab.", "Questions raised within a track.")
    p = rep(p, "and the open questions. Status &amp; next, Open questions.", "and the commercial case (Future ideas).")
    p = sub(p, r"The overrun is real, and the honest account of it is on\s+the &ldquo;Status &amp; next&rdquo; tab\. ", "")
    p = sub(p, r'<li><b>Everything still open now lives on the <a [^>]*>Open questions</a> tab</b>.*?</li>\s*', "", 1, re.S)
    st, en = _subpane(p, "trf")
    p = p[:st] + p[st:en].replace(" under Status &amp; next", " in the design basis") + p[en:]
    return p


def clean_sub(p, name):
    if name == "SIZING":
        p = rep(p, "Storage Sized to the Reactor · v13</title>", "Storage Sized to the Reactor</title>")
        p = sub(p, r"<b>Read with the records\.</b>.*?(?=<b>Limits:</b>)", "", 1, re.S)
        p = rep(p, " Source: <code>Track R/r_rescore.json</code> (<code>r_rescore.py</code>).", "")
        p = sub(p, r"const pcat=`<br><a href=\"#\" onclick=\"parent\.postMessage\(\{fp:'plot'.*?</a>`;", "const pcat=``;")
    elif name == "PLOT":
        p = sub(p, r'[ \t]*<p class="eyebrow">ECE 488 &middot; Drawing A9\.2.*?</p>\r?\n', "", 1, re.S)
        p = sub(p, r"\s+The model\s+reproduces A9\.1 Rev A when given A9\.1's inputs \(9 of 9 checks\)\.", "")
        p = sub(p, r"<h2>A9\.1 Rev A reproduced</h2>.*?(?=<h2>Carried forward</h2>)", "", 1, re.S)
        p = rep(p, "<code>smr_bess_sim_v13.py</code> still carries", "The simulation catalogue carries")
        p = rep(p, " · Rev B</em>`", "</em>`")
    elif name == "BASIS":
        p = rep(p, "<title>Design Basis · v13</title>", "<title>Design Basis</title>")
        p = rep(p, " Published results, physics <code>aee83053b6</code>.", "")
    elif name == "MAP":
        p = sub(p, r'\s*<p class="sub">Version 13 &mdash;.*?</p>', "", 1, re.S)
        p = sub(p, r'\s*<button class="tab" data-p="log">Change log</button>', "")
        p = restructure_map(p)
    return p

def clean_shell(s):
    s = rep(s, '<span class="ttl">SMR + BESS Microgrid &mdash; v13</span>', '<span class="ttl">Small Modular Reactor Utilization in AI Data Center Microgrids</span>')
    s = sub(s, r"Project map &middot; Rev \d+</button>", "Project map</button>")
    s = sub(s, r'\s*<span class="basis">.*?</span>', "", 1, re.S)
    s = sub(s, r'\s*<button type="button" class="t" data-fpview="plot">Campus plot plans &middot; 36 cases</button>', "")
    s = rep(s, "<title>SMR + BESS Microgrid Dashboard — v13 · all campus sizes</title>",
            "<title>Small Modular Reactor Utilization in AI Data Center Microgrids</title>")
    return s


# ================================================================== light layer (applied on top of the dark ASU build)
L_BG, L_SURF, L_SURF2, L_SURF3 = "#F4F2F2", "#FFFFFF", "#F7F5F5", "#E8E4E5"
L_PAGE = "#747474"   # ASU Gray page; blocks in ASU Gray 6 with a gold left edge
L_LINE, L_LINE2 = "#DDD6D7", "#BFBFBF"
L_INK, L_INK2, L_INK3 = "#191919", "#484848", "#6A6A6A"
# chart colours for white, all >= 3:1 on white; validated (maroon/blue/dark gold pass CVD all-pairs)
L_BLUE, L_GOLD, L_GREEN, L_PINK, L_TURQ, L_ORANGE = "#0079A8", "#B07C00", "#3F7A0A", "#C8325C", "#2C7F89", "#B35400"

LIGHT_TARGETED = [   # strings as the dark ASU pass left them
    ("name:'SMR output', line:{color:'%s',width:2}" % GOLD, "name:'SMR output', line:{color:'%s',width:2}" % MAROON),
    ("name:'Supercapacitor (fast)', line:{color:'%s'}" % GREEN, "name:'Supercapacitor (fast)', line:{color:'%s'}" % L_GOLD),
    ("name:'Flywheel (fast)', line:{color:'%s',dash:'dash'}" % COPPER_LT, "name:'Flywheel (fast)', line:{color:'%s',dash:'dash'}" % L_GOLD),
    ("name:'Network (480 V)', line:{color:'%s',dash:'dash'}" % GREEN, "name:'Network (480 V)', line:{color:'%s'}" % MAROON),
    ("name:'Balance of plant (480 V)', line:{color:'#BFBFBF'}", "name:'Balance of plant (480 V)', line:{color:'#747474',dash:'dash'}"),
]
LIGHT_CHART_MAP = [
    ("'%s'" % INK, "'%s'" % L_INK), ("'%s'" % LINE, "'%s'" % "#E3DEDF"),
    ("'%s'" % GOLD, "'%s'" % L_GOLD), ("'%s'" % BLUE, "'%s'" % L_BLUE), ("'%s'" % GREEN, "'%s'" % L_GREEN),
    ("'%s'" % PINK, "'%s'" % L_PINK), ("'%s'" % TURQ, "'%s'" % L_TURQ), ("'%s'" % COPPER_LT, "'%s'" % L_GOLD),
    ("'#FF4D6D'", "'#A3001C'"), ("'%s'" % ORANGE, "'%s'" % L_ORANGE), ("'#BFBFBF'", "'#747474'"),
]

LIGHT_CSS = """<style id="asu-light">
:root{--bg:%(pg)s;--surface:%(s)s;--surface2:%(s2)s;--surface3:%(s3)s;--border:%(l)s;--border2:%(l2)s;
  --text:%(i)s;--text2:%(i2)s;--text3:%(i3)s;--accent:%(m)s;--accent2:#6E1532;
  --good:%(gr)s;--good-bg:rgba(63,122,10,.08);--warn:%(or)s;--warn-bg:rgba(179,84,0,.08);--bad:%(pk)s;--bad-bg:rgba(200,50,92,.08);
  --blue:%(bl)s;--purple:%(tq)s;--cyan:%(tq)s;--pink:%(pk)s}
.panel::before{background:linear-gradient(90deg,transparent,rgba(140,29,64,.35),transparent)}
.arch-switch{background:%(s3)s;border-color:%(l2)s}
.header h1 span{color:%(m)s}
.howto-about .sub b[style]{color:%(or)s!important}
select:focus-visible,button:focus-visible{outline-color:%(m)s}
.heatmap-cell.selected{outline-color:%(i)s}
.heatmap-cell:hover{outline-color:rgba(25,25,25,.45)}
.heatmap-cell.na{background:repeating-linear-gradient(135deg,%(bg)s 0 6px,%(s3)s 6px 12px)!important;color:%(i3)s!important}
.table tr:hover{background:rgba(140,29,64,.05)}
#campus-bar{background:%(s)s!important;color:%(i2)s!important;border-bottom:1px solid %(l)s!important}
#campus-bar b{color:%(i)s!important}
#campus-bar a{color:%(m)s!important;border-color:%(m)s!important}
#campus-bar b[style*="background"]{background:#FFC627!important;color:#191919!important}
#g5-not-run{background:#FFF6DA!important;color:#5E3D00!important;border-color:%(gd)s!important}
</style>
""" % {"bg": L_BG, "s": L_SURF, "s2": L_SURF2, "s3": L_SURF3, "l": L_LINE, "l2": L_LINE2, "i": L_INK, "i2": L_INK2,
       "i3": L_INK3, "m": MAROON, "gr": L_GREEN, "or": L_ORANGE, "pk": L_PINK, "bl": L_BLUE, "tq": L_TURQ, "gd": L_GOLD, "pg": L_PAGE}

def lighten_explorer(head, tail):
    for old, new in LIGHT_TARGETED:
        tail = rep(tail, old, new)
    def region(s, a, b):
        ia = s.index(a); ib = s.index(b, ia) if b else len(s)
        seg = s[ia:ib]
        seg = seg.replace("color: '%s', sub:" % GOLD, "color: '%s', sub:" % MAROON)   # category-card values
        for o, n in LIGHT_CHART_MAP:
            seg = seg.replace(o, n)
        return s[:ia] + seg + s[ib:]
    tail = region(tail, "function renderCategoryCards", "function buildDiagramSvg")
    tail = region(tail, "// ═══ PLOTS ═══", None)
    head = rep(head, "</head>", LIGHT_CSS + "</head>")
    return head, tail

L_SEL = ':root[data-theme="light"]'
LIGHT_SUB = {
    "SIZING": L_SEL + "{--page:%s;--surface:%s;--surface2:%s;--ink:%s;--ink2:%s;--muted:%s;--grid:#E3DEDF;--axis:%s;"
              "--s1:%s;--s2:%s;--s3:%s;--accent:%s;--good:%s;--warn:%s;--serious:%s;--crit:%s}"
              % (L_BG, L_SURF, L_SURF2, L_INK, L_INK2, L_INK3, L_LINE2, MAROON, L_BLUE, L_GOLD, MAROON, L_GREEN, L_GOLD, L_ORANGE, L_PINK),
    "PLOT": L_SEL + "{--bg:%s;--sheet:%s;--sheet2:%s;--ink:%s;--ink2:%s;--ink3:%s;--rule:#CFC8C9;--rule2:#E3DEDF;"
            "--smr:%s;--bess:%s;--gpu:%s;--relay:#B3201C;--acc:%s;--tes:#8A6100;--grid:%s;--load:%s;--gas:%s;--on:%s;--on-ink:#FFFFFF}"
            % (L_BG, L_SURF, L_SURF2, L_INK, L_INK2, L_INK3, MAROON, L_GREEN, L_GOLD, L_TURQ, L_INK3, L_BLUE, L_ORANGE, MAROON),
    "BASIS": L_SEL + "{--page:%s;--surface:%s;--surface2:%s;--ink:%s;--ink2:%s;--muted:%s;--s1:%s;--good:%s;--warn:#8A6100;--serious:%s}"
             % (L_BG, L_SURF, L_SURF2, L_INK, L_INK2, L_INK3, L_BLUE, L_GREEN, L_PINK),
}
L_MAP_CSS = ("<style id=\"asu-css\">:root{--bg:%s;--panel:%s;--panel2:%s;--line:%s;--tx:%s;--tx2:%s;--tx3:%s;"
             "--smr:%s;--grid:#5A5254;--bess:%s;--tes:#8A6100;--load:%s;--gpu:%s;--relay:#B3201C;--acc:%s}"
             "header{border-top:4px solid %s}td code,code{background:%s!important}.wire{stroke:#A79FA1}"
             "body{background:#747474!important;padding:20px}header,.tabs,main{background:#E8E8E8;border-left:4px solid #FFC627}.card{background:#F2F2F2}main{max-width:none!important;border-radius:0 0 8px 8px}"
             "header{border-radius:8px 8px 0 0}main{box-shadow:0 1px 3px rgba(0,0,0,.08)}</style>"
             % (L_BG, L_SURF, L_SURF2, L_LINE, L_INK, L_INK2, L_INK3, L_ORANGE, L_GREEN, L_BLUE, MAROON, MAROON, MAROON, L_BG))
L_MAP_MAP = [("#ff7b72", "#B3201C"), ("#5fd97e", L_GREEN), ("#79b8ff", L_BLUE), ("#0a0d12", L_BG),
             ("#12341f", "#E3F0D3"), ("#3a2e12", "#FBF0D0"), ("#e3b341", "#8A6100"), ("#3c1618", "#F8E1E7"),
             ("#3a1616", "#F8E1E7"), ("#1e2a3a", "#F3E6EA"), ("#11161d", L_SURF2), ("#111a1c", L_SURF2),
             ("#101a1c", L_SURF2), ("#242b35", L_SURF3), ("#95a3b4", "#5A5254"), ("#ff8a80", "#B3201C"),
             ("#0b0e13", L_SURF), ("#3d4757", "#A79FA1"), ("#39d0d8", MAROON), ("#58a6ff", L_BLUE), ("#3fb950", L_GREEN),
             ("#f0883e", L_ORANGE), ("#a371f7", MAROON), ("#f85149", "#B3201C"), ("#d29922", "#8A6100")]

def lighten_shell_css(css):
    for o, n in [("--bg:%s" % BG, "--bg:%s" % L_BG), ("--panel:%s" % SURF, "--panel:%s" % L_SURF),
                 ("--line:%s" % LINE, "--line:%s" % L_LINE), ("--ink:%s" % INK, "--ink:%s" % L_INK),
                 ("--mute:%s" % INK2, "--mute:%s" % L_INK2), ("background:%s}" % BG, "background:%s}" % L_BG),
                 ("background:rgba(20,16,18,.92);", "background:rgba(244,242,242,.94);")]:
        css = css.replace(o, n)
    return css


# ================================================================== one file, two themes (unlabelled toggle)
def prefix_light(css):
    """Scope a plain stylesheet to html.light (':root' -> 'html.light')."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        parts = []
        for s in sel.split(","):
            s = s.strip()
            if not s: continue
            parts.append("html.light" if s == ":root" else ("html.light" + s[5:] if s.startswith(":root") else "html.light " + s))
        out.append(",".join(parts) + "{" + body.strip() + "}")
    return "\n".join(out)

def _light_explorer_css():
    inner = LIGHT_CSS[LIGHT_CSS.index(">") + 1: LIGHT_CSS.rindex("</style>")]
    extra = """
#categoryCards .metric-card:not(:first-child) .v{color:%(m)s!important}
:root{--surface:#E8E8E8;--surface2:#DEDCDC;--border:rgba(25,25,25,.10)}
.panel,#scoreRow .metric-card{background:#E8E8E8!important;border:0!important;border-left:4px solid %(g)s!important;border-radius:8px!important;
  box-shadow:0 1px 3px rgba(0,0,0,.08)}
.panel::before{display:none}
select{background-color:#FFFFFF;border-color:rgba(25,25,25,.16)}
#campus-bar{background:transparent!important;border-bottom:0!important}
#campus-bar .cb-arch .arch-lbl{color:#E8E8E8!important}
#campus-bar .cb-arch .arch-lbl.on{color:#FFFFFF!important}
#campus-bar .cb-arch .arch-switch{background:rgba(255,255,255,.25)!important;border-color:rgba(255,255,255,.45)!important}
.table tr:hover{background:rgba(140,29,64,.06)}
#subMetricCards .v{color:%(m)s!important}
#diagramSvg [fill="#2A2224" i]{fill:#FFFFFF}#diagramSvg [fill="#4A0F22" i]{fill:#F3DCE3}#diagramSvg [fill="#3A0F1E" i]{fill:#F3DCE3}#diagramSvg [fill="#2E2405" i]{fill:#FFF1C9}#diagramSvg [fill="#3A2C05" i]{fill:#FFF1C9}#diagramSvg [fill="#F2EDEE" i]{fill:#191919}#diagramSvg [fill="#BFB6B8" i]{fill:#484848}#diagramSvg [fill="#E9B8C6" i]{fill:#8C1D40}#diagramSvg [fill="#FFD566" i]{fill:#6B4E00}#diagramSvg [fill="#FFC627" i]{fill:#8A6100}#diagramSvg [fill="#C99A1E" i]{fill:#8A6100}#diagramSvg [fill="#8E8486" i]{fill:#484848}#diagramSvg [fill="#E74973" i]{fill:#C8325C}#diagramSvg [fill="#FF7F32" i]{fill:#B35400}#diagramSvg [stroke="#8E8486" i]{stroke:#747474}#diagramSvg [stroke="#C2335F" i]{stroke:#8C1D40}#diagramSvg [stroke="#FFC627" i]{stroke:#B07C00}#diagramSvg [stroke="#C99A1E" i]{stroke:#8A6100}#diagramSvg [stroke="#8A6A12" i]{stroke:#8A6100}#diagramSvg [stroke="#3D3335" i]{stroke:#BFBFBF}#diagramSvg [stroke="#E74973" i]{stroke:#C8325C}
#miniHm .mh-row{color:#191919}
""" % {"m": MAROON, "g": GOLD}
    return '<style id="asu-light">' + prefix_light(inner + extra) + "</style>\n"

THEME_EXPLORER_CSS = """<style id="asu-theme">
:root{--bar-a:#B0284F;--bar-b:%(g)s}
html.light{--bar-a:%(m)s;--bar-b:%(g)s}
/* the one-line and the score breakdown: same width, same height */
.grid.twocol:has(> .diagram-wrap){grid-template-columns:minmax(0,1fr) minmax(0,1fr);align-items:stretch}
.grid.twocol:has(> .diagram-wrap) > .panel{height:100%%}
</style>
""" % {"g": GOLD, "m": MAROON}

# Plotly colours for the light theme, applied at draw time so one page serves both themes
THEME_PLOTLY_JS = """
(function(){
  var P=window.Plotly; if(!P||P.__asu) return; P.__asu=1;
  var MAP={'#F2EDEE':'#191919','#3D3335':'#E3DEDF','#FFC627':'#B07C00','#00A3E0':'#0079A8','#78BE20':'#3F7A0A',
           '#E74973':'#C8325C','#4AB7C4':'#2C7F89','#D9A07E':'#B07C00','#FF4D6D':'#A3001C','#FF7F32':'#B35400','#BFBFBF':'#747474'};
  var NAME={'SMR output':{color:'#8C1D40'},'Supercapacitor (fast)':{color:'#B07C00'},'Flywheel (fast)':{color:'#B07C00',dash:'dash'},
            'Network (480 V)':{color:'#8C1D40',dash:'solid'},'Balance of plant (480 V)':{color:'#747474',dash:'dash'}};
  function light(){ return document.documentElement.classList.contains('light'); }
  function conv(o){
    if(typeof o==='string'){ var k=o.toUpperCase(); return MAP.hasOwnProperty(k)?MAP[k]:o; }
    if(Array.isArray(o)){ if(o.length && typeof o[0]==='number') return o; return o.map(conv); }
    if(o && typeof o==='object' && !ArrayBuffer.isView(o) && !o.nodeType){ var r={}; for(var k in o) r[k]=conv(o[k]); return r; }
    return o;
  }
  function fix(data){ return (data||[]).map(function(t){ var c=conv(t), n=NAME[t&&t.name]; if(n){ c.line=Object.assign({}, c.line||{}, n); } return c; }); }
  ['react','newPlot'].forEach(function(fn){ var F=P[fn]; P[fn]=function(div,data,layout,cfg){
    if(light()){ data=fix(data); layout=conv(layout||{}); } return F.call(P,div,data,layout,cfg); }; });
})();"""

THEME_EXPLORER_JS = """<script>
/* theme messages from the page around this one */
(function(){
  window.__asuTheme = document.documentElement.classList.contains('light') ? 'light' : 'dark';
  addEventListener('message', function(e){
    var d=e.data; if(!d||d.fp!=='theme') return;
    window.__asuTheme=d.v; document.documentElement.classList.toggle('light', d.v==='light');
    try{ updateDashboard(); }catch(err){}
    var f=document.getElementById('campusFrame'); if(f&&f.contentWindow) f.contentWindow.postMessage(d,'*');
  });
})();
</script>
"""

THEME_SUB_JS = """<script>addEventListener('message',function(e){var d=e.data;if(!d||d.fp!=='theme')return;
document.documentElement.setAttribute('data-theme',d.v);var f=document.getElementById('layoutFrame');
if(f&&f.contentWindow)f.contentWindow.postMessage(d,'*');});</script>"""

# ---------------------------------------------------------------- the one-line in maroon and gold
DIAG_BOX = {
    "d-b1": ("#4A0F22", "#C2335F", GOLD, "#E9B8C6"),
    "d-b2": ("#3A0F1E", "#C2335F", INK, "#E9B8C6"),
    "d-b3": ("#2A2224", "#8E8486", INK, "#BFB6B8"),
    "d-b4": ("#2E2405", GOLD, "#FFD566", "#C99A1E"),
    "d-b8": ("#3A2C05", GOLD, GOLD, "#C99A1E"),
    "d-b5": ("#2A2224", "#8E8486", INK, "#BFB6B8"), "d-b6": ("#2A2224", "#8E8486", INK, "#BFB6B8"),
    "d-b7": ("#2A2224", "#8E8486", INK, "#BFB6B8"), "d-b9": ("#2A2224", "#8E8486", INK, "#BFB6B8"),
    "d-fast": ("#3A0F1E", "#C2335F", INK, "#E9B8C6"),
}

def diagram_asu(t):
    a = t.index("function buildDiagramSvg"); b = t.index("// ═══ PLOTS ═══", a)
    lines = t[a:b].split("\n"); cur = None; out = []
    for ln in lines:
        m = re.search(r'<rect id="(d-b\d|d-fast)"', ln)
        if m:
            cur = m.group(1); fill, stroke, _, _ = DIAG_BOX[cur]
            ln = re.sub(r'fill="#[0-9A-Fa-f]{6}"', 'fill="%s"' % fill, ln, count=1)
            ln = re.sub(r'stroke="#[0-9A-Fa-f]{6}"', 'stroke="%s"' % stroke, ln, count=1)
        elif cur and ln.lstrip().startswith("<text"):
            _, _, title, subc = DIAG_BOX[cur]
            col = title if ('font-weight="600"' in ln or '-mw"' in ln) else subc
            ln = re.sub(r'fill="#[0-9A-Fa-f]{6}"', 'fill="%s"' % col, ln, count=1)
        elif ln.lstrip().startswith(("<line", "<circle", "<rect", "<path", "<!--")):
            cur = None
        out.append(ln)
    seg = "\n".join(out)
    seg = seg.replace('"#1F6F8F"', '"#8A6A12"')
    seg = rep(seg, '<line x1="420" y1="236" x2="640" y2="236"', '<line x1="420" y1="236" x2="580" y2="236"')
    seg = re.sub(r'(<text id="d-freq"[^>]*?)fill="#[0-9A-Fa-f]{6}"', r'\1fill="%s"' % GOLD, seg)
    seg = rep(seg, "freq < 59.5 ? '#E74973' : freq < 59.8 ? '#FFC627' : '#00A3E0'",
              "freq < 59.5 ? '#E74973' : freq < 59.8 ? '#FF7F32' : '#FFC627'")
    return t[:a] + seg + t[b:]

# ---------------------------------------------------------------- campus plot: hover to read, beside the drawing
EMBED_HOVER = """<style id="asu-hover">
.sheet{padding:12px!important}
.sheet figure{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:0 24px;align-items:start}
.sheet .svgwrap{grid-column:1}
.svgwrap svg{max-height:none!important;width:100%!important;min-width:0!important}
#side{grid-column:2;min-width:0}
.sheet .tblock,.sheet .keys,.sheet figcaption{display:none!important}
#hov{min-height:150px;padding:2px 0 14px;border-bottom:1px solid var(--rule2);font-size:13px;line-height:1.5;color:var(--ink2)}
#hov .def{margin:0 0 8px;color:var(--ink)}
#side h2.keep{margin:14px 0 6px!important}
#side table{font-size:12.5px;width:100%}
#side th,#side td{padding:5px 8px!important}
#sched tr>*:nth-child(3){display:none}
#hov .hn{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:50%;color:var(--sheet);
  font:600 12px/1 var(--f-mono,monospace);margin-right:8px;vertical-align:middle}
#hov .hl{display:flex;align-items:center;gap:8px;margin:6px 0 0;font-size:12px}
#hov .hl svg{flex:0 0 auto}
.hz{fill:transparent;cursor:help}
.hz:hover,.hz.on{fill:var(--ink);fill-opacity:.07;stroke:var(--ink);stroke-dasharray:6 4}
@media (max-width:760px){.sheet figure{grid-template-columns:1fr}.sheet .svgwrap,#side{grid-column:1}}
</style>
<script>
(function(){
  var fig=document.querySelector('.sheet figure'); if(!fig) return;
  var side=document.createElement('div'); side.id='side'; fig.appendChild(side);
  var hov=document.createElement('div'); hov.id='hov'; hov.setAttribute('aria-live','polite'); side.appendChild(hov);
  var h2=document.querySelector('h2.keep'), tb=document.querySelector('.scroll.keep');
  if(h2) side.appendChild(h2); if(tb) side.appendChild(tb);
  var base='';
  function keyHtml(n){ var k=[].find.call(document.querySelectorAll('#keys .k'), function(x){ var i=x.querySelector('i'); return i && i.textContent.trim()===n; });
    return k ? k.querySelector('span').innerHTML : ''; }
  function rest(){ hov.innerHTML=base; }
  function after(){
    var cap=document.getElementById('cap'), lines=[].filter.call(document.querySelectorAll('#keys .k'), function(x){ return x.querySelector('svg'); });
    base='<p class="def"><b>EPZ</b> (emergency planning zone): the area around the reactor, set by its licensing dose analysis, that the site must contain &mdash; the dashed red circle.</p>'+
         lines.map(function(x){ return '<div class="hl">'+x.innerHTML+'</div>'; }).join('');
    rest();
    var svg=document.getElementById('plan'), c=(typeof C==='function')?C():null; if(!svg||!c) return;
    var by={}; c.rects.forEach(function(r){ by[r.id]=r; });
    ['admin','switchyard','island','field','block','bess','fly','scap','gen'].forEach(function(id){
      var r=by[id]; if(!r||!KEY[id]) return;
      var z=document.createElementNS('http://www.w3.org/2000/svg','rect');
      ['x','y'].forEach(function(a){ z.setAttribute(a, r[a]); }); z.setAttribute('width', r.w); z.setAttribute('height', r.h);
      z.setAttribute('class','hz'); z.setAttribute('tabindex','0');
      function show(){ var t=keyHtml(KEY[id].n); if(id==='block') t+='<br><br>'+keyHtml(KEY.pads.n);
        hov.innerHTML='<span class="hn" style="background:'+KEY[id].col+'">'+KEY[id].n+'</span>'+t; z.classList.add('on'); }
      function hide(){ z.classList.remove('on'); rest(); }
      z.addEventListener('mouseenter',show); z.addEventListener('mouseleave',hide);
      z.addEventListener('focus',show); z.addEventListener('blur',hide);
      svg.appendChild(z);
    });
  }
  var R=render; render=function(){ R.apply(this, arguments); after(); };
  after();
})();
</script>"""

SHELL_THEME_CSS = """
html.light{--bg:%(pg)s;--panel:#FFFFFF;--line:%(ll)s;--ink:%(li)s;--mute:%(li2)s}
html.light #explorerFrame,html.light #mapFrame,html.light #viewSizing iframe,html.light #viewPlot iframe,html.light #viewBasis iframe{background:%(pg)s}
html.light #fpLoading{background:rgba(116,116,116,.94)}
#fpTabs .thm{margin-left:auto;position:relative;width:44px;height:24px;border-radius:12px;padding:0;cursor:pointer;flex:0 0 auto;
  border:1px solid rgba(255,255,255,.4);background:rgba(0,0,0,.28)}
#fpTabs .thm i{position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%%;background:%(g)s;transition:left .18s ease}
#fpTabs .thm[aria-checked="true"]{background:rgba(255,255,255,.22)}
#fpTabs .thm[aria-checked="true"] i{left:23px}
#fpTabs .thm:focus-visible{outline:2px solid %(g)s;outline-offset:2px}
#fpTabs{position:sticky;padding-top:14px!important;padding-right:84px!important}
#fpTabs .ttl{flex:1 0 100%%;font-size:21px;line-height:1.25;letter-spacing:-.2px;margin:0 0 8px!important;color:#fff}
#fpTabs .thm{position:absolute;right:18px;top:16px;margin:0}
#fpTabs{padding-bottom:0!important;gap:0 4px!important}
#fpTabs .t{background:none!important;border:0!important;border-radius:0!important;color:#F3DCE3!important;padding:10px 12px 11px!important;border-bottom:3px solid transparent!important}
#fpTabs .t:hover{color:#fff!important;border-bottom-color:rgba(255,198,39,.5)!important}
#fpTabs .t.on{color:#fff!important;background:none!important;border-bottom-color:#FFC627!important}
""" % {"lbg": L_BG, "ll": L_LINE, "li": L_INK, "li2": L_INK2, "g": GOLD, "pg": L_PAGE}

SHELL_THEME_JS = """<script>
(function(){
  var KEY='asu-dashboard-theme', t='dark';
  try{ var v=localStorage.getItem(KEY); if(v==='light'||v==='dark') t=v; }catch(e){}
  window.FPTHEME=t; document.documentElement.classList.toggle('light', t==='light');
  window.FPTH=function(s){ return window.FPTHEME==='light' ? s.replace('data-theme="dark"','data-theme="light"') : s; };
  window.FPMAP=function(){ return window.FPTHEME==='light' ? window.__FP_MAP_LIGHT : window.__FP_MAP; };
  var b=document.getElementById('thm');
  function sync(){ if(b) b.setAttribute('aria-checked', window.FPTHEME==='light' ? 'true' : 'false'); }
  sync();
  function apply(v){
    window.FPTHEME=v; document.documentElement.classList.toggle('light', v==='light'); sync();
    try{ localStorage.setItem(KEY, v); }catch(e){}
    ['explorerFrame','sizingFrame','plotFrame','basisFrame'].concat([].map.call(document.querySelectorAll('iframe'), function(f){ return f.id; }))
      .forEach(function(id){ var f=id&&document.getElementById(id); if(f&&f.contentWindow&&f.id!=='mapFrame') f.contentWindow.postMessage({fp:'theme', v:v}, '*'); });
    var m=document.getElementById('mapFrame'); if(m && m.getAttribute('srcdoc')!==null && m.srcdoc) m.srcdoc=window.FPMAP();
  }
  if(b) b.addEventListener('click', function(){ apply(window.FPTHEME==='light' ? 'dark' : 'light'); });
})();
</script>
"""


PAGE_MODE_JS = """<style id="asu-pages">
html:not(.hm) #hmPanel,html:not(.hm) #rkPanel{display:none}
html.hm .wrap>*:not(#hmPanel):not(#rkPanel):not(.grid.controls){display:none!important}
html.hm .grid.controls>*:not(.cs-panel):not(.cb-arch){display:none!important}
html.hm .grid.controls{grid-template-columns:minmax(0,280px) auto!important;justify-content:start}
.grid.controls{grid-template-columns:minmax(0,.7fr) minmax(0,.9fr) minmax(0,1.25fr) minmax(0,1.25fr) minmax(0,1fr) auto;
  background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:12px 16px!important;gap:14px!important;align-items:end}
.grid.controls>.panel{display:flex;flex-direction:column;justify-content:space-between;background:none!important;border:0!important;box-shadow:none!important;padding:0!important}
.grid.controls>.panel::before{display:none}
.grid.controls .cb-arch{display:flex;align-items:center;gap:8px;padding-bottom:9px;white-space:nowrap}
.grid.controls .cb-arch .arch-lbl{font-size:13px;font-weight:600;color:var(--text3)}
.grid.controls .cb-arch .arch-lbl.on{color:var(--text)}
.grid.controls .cb-arch .arch-switch{width:46px;height:24px;border-radius:12px}
.grid.controls .cb-arch .arch-switch i{top:2px;left:2px;width:18px;height:18px}
.grid.controls .cb-arch .arch-switch[aria-checked="true"] i{left:24px}
html.light .grid.controls{background:#E8E8E8!important;border:0!important;border-left:4px solid #FFC627!important;border-radius:8px!important;box-shadow:0 1px 3px rgba(0,0,0,.08)}
html.light .grid.controls>.panel{border:0!important;box-shadow:none!important;background:none!important}
#campus-bar{display:none!important}
.wrap{padding-top:20px!important}
@media (max-width:1100px){.grid.controls{grid-template-columns:repeat(2,minmax(0,1fr))}.grid.controls .cb-arch{padding-bottom:0}}
#campus-bar>:not(.cb-arch){display:none!important}
#andesBadge{display:none!important}
details.howto{display:none!important}
#selectedText,#scoreBreakdown .small{display:none!important}
#scoreRow{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:16px;margin-bottom:16px}
#scoreRow #categoryCards{display:contents}
#subMetricCards{display:contents!important}
#subMetricCards .v{color:#FFC627}
@media (max-width:1100px){#scoreRow{grid-template-columns:repeat(2,minmax(0,1fr))}}
#archDiff .ad-head{margin:0;gap:6px 28px;font-size:15px}
#archDiff .ad-head b{font-size:15px}
#archDiff{padding:14px 20px!important}
#campus-bar{min-height:40px}
</style>
<script>
(function(){
  /* campus size as the first selector; the hidden hall links still do the loading */
  var ctr=document.querySelector('.grid.controls'), bar=document.getElementById('campus-bar');
  if(ctr && bar){
    var hs=[].map.call(bar.querySelectorAll('[data-fphall]'), function(a){ return +a.dataset.fphall; });
    var curB=[].find.call(bar.querySelectorAll('b'), function(x){ return /^\\s*\\d+\\s+halls\\s*$/.test(x.textContent); });
    var cur=curB ? parseInt(curB.textContent,10) : null; if(cur!==null) hs.push(cur);
    hs=hs.filter(function(v,i,a){ return a.indexOf(v)===i; }).sort(function(a,b){ return a-b; });
    var p=document.createElement('div'); p.className='panel cs-panel';
    p.innerHTML='<label for="hallSelect">Campus size</label><select id="hallSelect">'+hs.map(function(h){
      return '<option value="'+h+'"'+(h===cur?' selected':'')+'>'+h+' halls &middot; '+(h*29.661).toFixed(0)+' MW</option>'; }).join('')+'</select>';
    ctr.insertBefore(p, ctr.firstChild);
    p.querySelector('select').addEventListener('change', function(){
      var a=bar.querySelector('[data-fphall="'+this.value+'"]'); if(a) a.click(); });
  }
  /* the six scored terms as one number */
  var smc=document.getElementById('subMetricCards');
  if(smc){ var busy=false;
    function one(){ if(busy || smc.querySelector('[data-comb]')) return; busy=true;
      var cards=[].slice.call(smc.querySelectorAll('.metric-card')), a=0, b=0, ok=cards.length>0;
      cards.forEach(function(c){ var m=(c.querySelector('.v')||{}).textContent; m=m&&m.match(/([\\d.]+)\\s*\\/\\s*([\\d.]+)/); if(m){ a+=+m[1]; b+=+m[2]; } else ok=false; });
      if(ok) smc.innerHTML='<div class="metric-card" data-comb="1"><div class="k">Detail terms, points</div><div class="v">'+a.toFixed(1)+' / '+b+'</div><div class="sub-v">six scored terms combined</div></div>';
      else if(cards.length>1){ var c0=cards[0]; c0.setAttribute('data-comb','1'); smc.innerHTML=''; smc.appendChild(c0); }
      busy=false; }
    new MutationObserver(one).observe(smc,{childList:true}); one(); }
  /* heatmap as its own page: the shell switches this document between the two modes */
  addEventListener('message', function(e){
    var d=e.data; if(!d||d.fp!=='mode') return;
    var on=d.v==='heatmap', was=document.documentElement.classList.contains('hm');
    document.documentElement.classList.toggle('hm', on); window.scrollTo(0,0);
    if(was && !on) setTimeout(function(){ window.dispatchEvent(new Event('resize')); }, 30);
  });
  document.addEventListener('click', function(e){
    if(document.documentElement.classList.contains('hm') && e.target.closest && e.target.closest('.heatmap-cell'))
      setTimeout(function(){ parent.postMessage({fp:'go', v:'explorer'}, '*'); }, 0);
  }, true);
})();
</script>
"""

SHELL_PAGES_JS = """<script>
(function(){
  window.FPMODE='explorer';
  function ef(){ return document.getElementById('explorerFrame'); }
  function tab(v){ return document.querySelector('#fpTabs [data-fpview="'+v+'"]'); }
  function setMode(v){
    window.FPMODE=v; var f=ef(); if(f&&f.contentWindow) f.contentWindow.postMessage({fp:'mode', v:v}, '*');
    if(v==='heatmap'){ tab('heatmap').classList.add('on'); tab('explorer').classList.remove('on'); }
  }
  var prog=false;
  document.addEventListener('click', function(e){
    var a=e.target.closest && e.target.closest('#fpTabs [data-fpview]'); if(!a) return;
    if(a.dataset.fpview==='heatmap'){
      e.preventDefault(); e.stopPropagation();
      prog=true; tab('explorer').click(); prog=false; setMode('heatmap');
    } else if(a.dataset.fpview==='explorer' && !prog){ setMode('explorer'); }
  }, true);
  addEventListener('message', function(e){
    var d=e.data; if(d && d.fp==='go' && d.v==='explorer' && window.FPMODE==='heatmap') setMode('explorer');
  });
})();
</script>
"""


MINI_HM_JS = """<style id="asu-minihm">
#miniHm{margin-bottom:16px}
#miniHm .mh-grid{display:grid;grid-template-columns:190px repeat(var(--n),minmax(0,1fr));gap:4px;align-items:stretch}
#miniHm .heatmap-colhdr{padding:2px 2px 4px}
#miniHm .mh-row{display:flex;flex-direction:column;justify-content:center;font-size:12.5px;font-weight:600;color:var(--text);padding-right:8px}
#miniHm .mh-row small{font-weight:400;font-size:11px;color:var(--text3)}
#miniHm .heatmap-cell{height:38px;font-size:13px;min-height:0}
#miniHm .heatmap-cell.cur{outline:2px solid var(--text);outline-offset:1px}
#miniHm .mh-sub{display:block;margin-top:4px;text-transform:none;letter-spacing:0;font-size:13px;font-weight:600;color:var(--text)}
</style>
<script>
/* one row per reactor at the selected storage, campus size and architecture; every scenario */
(function(){
  var cp=document.getElementById('campusPanel'), cc=document.getElementById('categoryCards'); if(!cc) return;
  var box=document.createElement('div'); box.className='panel'; box.id='miniHm';
  box.innerHTML='<div class="section-title" id="miniHmTitle">Each reactor with the same storage</div><div id="miniHmGrid"></div>';
  if(cp) cp.parentNode.insertBefore(box, cp); else document.querySelector('.wrap').appendChild(box);
  function gf(e){ return /Grid-forming/.test(e); }
  function comboFor(r){
    var f=fastSelect.value, e=essSelect.value;
    return combos.find(function(c){ return c.smr===r && c.fast===f && c.ess===e; }) ||
           (gf(e) ? combos.find(function(c){ return c.smr===r && c.fast===f && gf(c.ess); }) : null);
  }
  function render(){
    var idx=new Map(summary.map(function(r){ return [r.combo_label+'__'+r.scenario, r]; }));
    var rs=[].map.call(smrSelect.options, function(o){ return o.value; });
    var h='<div class="mh-grid" style="--n:'+scenarios.length+'"><div></div>';
    scenarios.forEach(function(sc){ var p=sc.split(':'), na=!scenarioApplies(ARCH, sc);
      h+='<div class="heatmap-colhdr'+(na?' na':'')+'"><div>'+p[0]+'</div><div class="sub-label">'+(na?'not applicable':(p[1]||'').trim())+'</div></div>'; });
    rs.forEach(function(r){
      var c=comboFor(r), note='';
      if(c && c.ess!==essSelect.value) note='<small>its own inverter: '+c.ess.replace(' (G2 min)','')+'</small>';
      h+='<div class="mh-row">'+r+note+'</div>';
      scenarios.forEach(function(sc){
        if(!scenarioApplies(ARCH, sc)){ h+='<div class="heatmap-cell na">n/a</div>'; return; }
        var row=c ? idx.get(c.combo_label+'__'+sc) : null, v=row ? row.weighted_score : null, has=v!=null;
        var cur=(r===smrSelect.value && sc===scenarioSelect.value) ? ' cur' : '';
        h+='<button class="heatmap-cell'+cur+'" data-rid="'+(row?row.run_id:'')+'" style="background:'+scoreColor(has?v:null)+';color:'+scoreTextColor(has?v:null)+'"'+
           ' title="'+r+' | '+sc+(has?' | '+v.toFixed(1)+' points':'')+'">'+(has?Math.round(v):'&mdash;')+'</button>';
      });
    });
    document.getElementById('miniHmGrid').innerHTML=h+'</div>';
    var hs=document.getElementById('hallSelect'), hl=hs ? hs.selectedOptions[0].textContent : '';
    document.getElementById('miniHmTitle').innerHTML='Each reactor with the same storage'+
      '<span class="mh-sub">'+fastSelect.selectedOptions[0].textContent+' &middot; '+essSelect.selectedOptions[0].textContent+(hl?' &middot; '+hl:'')+'</span>';
  }
  document.getElementById('miniHmGrid').addEventListener('click', function(e){
    var b=e.target.closest('button[data-rid]'); if(!b||!b.dataset.rid) return;
    var r=runs[b.dataset.rid] || Object.values(runs).find(function(x){ return x.run_id===b.dataset.rid; });
    if(r){ setFromRun(r); scenarioSelect.dispatchEvent(new Event('change')); }
  });
  new MutationObserver(render).observe(cc, {childList:true});
  render();
})();
</script>
"""


def payload_span(s, key):
    m = re.search(r'<script type="application/zstd;base64" id="fpz-%s">' % key, s)
    return m.end(), s.index("</script>", m.end())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--fast", action="store_true"); ap.add_argument("--light", action="store_true")
    ap.add_argument("--src", default=SRC); ap.add_argument("--out", default=None)
    a = ap.parse_args()
    a.out = a.out or (OUT_LIGHT if a.light else OUT)
    s = open(a.src, encoding="utf-8", newline="").read()
    dctx = zs.ZstdDecompressor(max_window_size=2 ** 27)
    prm = zs.ZstdCompressionParameters.from_level(3 if a.fast else 19, window_log=WINDOW_LOG,
                                                  write_content_size=True, enable_ldm=True, threads=0)
    cctx = zs.ZstdCompressor(compression_params=prm)
    sizes, shas = {}, {}
    for h in HALLS:
        st, en = payload_span(s, "h%d" % h)
        new = patch_explorer(dctx.decompress(base64.b64decode(s[st:en])).decode("utf-8"), h, a.light).encode("utf-8")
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
        pv = patch_sub(val, name, True) if name == "MAP" else patch_sub_both(val, name)
        if name == "MAP":
            pv_dark = patch_sub(val, name, False)
        if name == "BASIS":
            pv = rep(pv, "</div><script>function CONTENT_H", LAYOUT_CARD % js_str(study) + "</div><script>function CONTENT_H")
        if name == "MAP":
            s = s[:i] + js_str(pv_dark) + ";\nwindow.__FP_MAP_LIGHT = " + js_str(pv) + s[end:]
        else:
            s = s[:i] + js_str(pv) + s[end:]
        if name == "PLOT":
            k = s.index(";", i + len(js_str(pv)) - 1) + 1 if s[i + len(js_str(pv))] == ";" else i + len(js_str(pv))
            q = pv.index("</style>", pv.index("<style>")) + len("</style>")
            kp = rep(pv, "<h2>This case</h2>", '<h2 class="keep">This case</h2>')
            kp = kp[:kp.rindex("</body>")] + EMBED_HOVER + kp[kp.rindex("</body>"):]
            kp = rep(kp, '["Parcel", `${f1(c.S)} × ${f1(c.S)} m · ${f1(c.site_ha)} ha · ${f1(c.site_acres)} acres`,',
                     '["Parcel", `${f1(c.S)} × ${f1(c.S)} m · ${f1(c.site_acres)} acres · set by the ${c.binding === "EPZ" ? "EPZ" : "equipment layout"}`,')
            kp = rep(kp, '<div class="scroll"><table id="sched">', '<div class="scroll keep"><table id="sched">')
            sp = rep(pv, "<h2>How sensitive the land is to the EPZ radius</h2>", '<h2 class="hide">How sensitive the land is to the EPZ radius</h2>')
            sp = sub(sp, r'<div class="two-col">(\s*<div><p class="note">The EPZ distance)', r'<div class="two-col hide">\1')
            sp = rep(sp, "Select a row to draw it. ", "")
            emb = kp[:q] + EMBED_CSS + kp[q:]
            study = sp[:q] + STUDY_CSS + sp[q:]
            s = s[:k] + "\nwindow.__FP_PLOT_EMBED = " + js_str(emb) + ";" + s[k:]
    s = patch_shell(s, a.light)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write(s)
    with open(os.path.splitext(a.out)[0] + ".sha256.json", "w") as f:
        json.dump(shas, f)
    print("wrote %s  (%.1f MB)" % (a.out, os.path.getsize(a.out) / 1e6))


if __name__ == "__main__":
    main()
