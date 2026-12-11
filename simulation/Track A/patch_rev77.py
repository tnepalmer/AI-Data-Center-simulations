#!/usr/bin/env python3
"""Rev 77: add the 'Track D sources & method' tab to the project map.
usage: python patch_rev77.py IN.html OUT.html   (works on the published source and the STANDALONE copy)"""
import sys

def L(url, text):
    return f'<a href="{url}" target="_blank" rel="noopener">{text}</a>'

def pill(cls):
    c = cls.lower()
    k = "p-warn" if "assumed" in c else "p-def" if "derived" in c else "p-todo" if "project" in c else "p-ok"
    return f'<span class="pill {k}">{cls}</span>'

def grp(t):
    return f'<tr><td colspan="4" style="background:rgba(57,208,216,.06);font-weight:600">{t}</td></tr>'

U = dict(
    nreca="https://www.cooperative.com/programs-services/bts/Documents/Advisories/Advisory-NuScale-and-UAMPS-End-SMR-Project-CFPP-Dec-2023.pdf",
    opg="https://www.powermag.com/ontario-authorizes-opg-to-start-construction-of-first-commercial-nuclear-smr",
    kem="https://www.powermag.com/terrapowers-kemmerer-1-enters-construction-timeline-of-the-natrium-projects-road-to-first-power/",
    inl="https://gain.inl.gov/advancedreactorcost_gain_2024",
    eia="https://www.eia.gov/outlooks/aeo/assumptions/pdf/EMM_Assumptions.pdf",
    nia="https://nuclearinnovationalliance.org/sites/default/files/2023-12/NIA%20HALEU%20Cost%20Report%20SPM%20%2812_15_23%29.pdf",
    nrel="https://docs.nrel.gov/docs/fy25osti/93281.pdf",
    pnnl="https://psecommunity.org/wp-content/plugins/wpor/includes/file/2303/LAPSE-2023.23910-1v1.pdf",
    tse="https://thundersaidenergy.com/2024/12/04/grid-forming-inverters-islands-in-the-sun/",
    bnef="https://www.energy-storage.news/?p=92133",
    fade="https://www.solarpowerworldonline.com/2026/09/op-ed-energy-storage-is-cheap-to-build-expensive-to-run/",
    femp="https://www.govinfo.gov/content/pkg/GOVPUB-E-PURL-LPS99205/pdf/GOVPUB-E-PURL-LPS99205.pdf",
    drups="https://www.datacentres.com/news/diesel-duty-cycles-and-dollars-inside-the-2-8m-per-mw-backup-power-stack-powerin-slot3-2026-09-03",
    cor="https://www.coradvisors.net/2026/06/ai-data-center-development-costs-2026.html",
    cw="https://www.cushmanwakefield.com/en/united-states/insights/data-center-development-cost-guide",
    dayton="https://www.pjm.com/-/media/DotCom/committees-groups/committees/teac/2026/20260203/20260203-item-06---dayton-supplemental-projects.pdf",
    mtep="https://interchange.puc.texas.gov/Documents/53601_1_1208306.PDF",
    cnp="https://interchange.puc.texas.gov/Documents/57477_14_1457999.PDF",
    dla="https://www.dlapiper.com/en-us/insights/publications/2026/03/texas-proposes-new-interconnection-standards-for-large-electrical-loads",
    bisnow="https://www.bisnow.com/national/news/data-center/the-great-gold-rush-power-ready-land-is-a-hot-commodity-as-data-center-developers-swarm-128832",
    oilp="https://oilprice.com/Energy/Energy-General/West-Texas-Cowboys-Are-Cashing-In-on-the-AI-Land-Rush.amp.html",
    qts="https://www.datacenterdynamics.com/en/news/qts-acquires-1700-acres-of-land-in-pennsylvania-for-data-center-development/",
    nrg="https://www.nrg.com/assets/documents/energy-policy/nrg-comments-on-transmission-cost-recovery-puct-staff-rfc-1-090925.pdf",
    nits="https://www.pjm.com/-/media/DotCom/markets-ops/settlements/network-integration-trans-service-june-2025.pdf",
    bra29="https://www.pjm.com/-/media/DotCom/about-pjm/newsroom/2026-releases/20260714-pjm-capacity-auction-procures-138318-mw-of-generation-resources.pdf",
    bra28="https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2027-2028/2027-2028-bra-report.pdf",
    enel="https://www.enelnorthamerica.com/insights/blogs/pjm-2025-2026-BRA-results",
    pot="https://www.potomaceconomics.com/wp-content/uploads/2026/06/2025-State-of-the-Market-Report-for-ERCOT.pdf",
    imm="https://www.pjm.com/-/media/DotCom/committees-groups/committees/mc/2026/20260424-special/2025-annual-state-of-the-market-report-for-pjm.pdf",
    lazard="https://www.lazard.com/media/uounhon4/lazards-lcoeplus-june-2025.pdf",
    idaho="https://docs.idahopower.com/pdfs/AboutUs/PlanningForFuture/DRAFT2025IRPSupplySideResourceCosts.pdf",
    lange="https://puc.sd.gov/commission/dockets/electric/2026/EL26-003/Vol2Section6/Exh2MLux.pdf",
    geneva="https://www.geneva.il.us/Archive.aspx?ADID=3692",
    arxiv="https://arxiv.org/pdf/2504.02599",
    gev="https://www.gevernova.com/content/dam/gevernova-nuclear/global/en_us/documents/carbon-free-power/005N9751-BWRX-300-General-Description.pdf",
    udeia="https://www.utilitydive.com/news/data-center-demand-spike-could-drive-79-ercot-price-hike-in-2027-eia/814804/",
    ercotll="https://www.ercot.com/files/docs/2026/04/01/ERCOT_LargeLoad_Update_April2026_B-C_-Hearing.pdf",
    talen="https://www.powermag.com/talen-amazon-launch-18b-nuclear-ppa-a-grid-connected-ipp-model-for-the-data-center-era/",
    ceg="https://www.utilitydive.com/news/meta-constellation-ppa-could-be-first-of-many-deals-for-existing-reactors/750567/",
    crane="https://investing.com/news/stock-market-news/microsoft-may-pay-constellation-premium-in-three-mile-island-power-agreement-jefferies-says-3628908",
    lazv19="https://www.utilitydive.com/news/renewables-remain-cheapest-lcoe-rising-lazard/825443/",
    wing="https://www.wing.vc/content/how-much-does-an-nvidia-nvl72-cost",
)

def row(name, rng, cls, src):
    return f"<tr><td><b>{name}</b></td><td>{rng}</td><td>{pill(cls)}</td><td>{src}</td></tr>"

INPUTS = "\n".join([
    grp("Reactor capital and running cost"),
    row("NuScale VOYGR-4, overnight", "$14,000&ndash;17,000 /kWe", "assumed",
        f"The only published NuScale cost is the cancelled UAMPS plant: $9.3&nbsp;B &divide; 462&nbsp;MWe = $20,130/kWe, <b>including financing</b> ({L(U['nreca'],'NRECA advisory, Dec 2023')}). The 8&nbsp;% capital charge already pays for financing, so the model uses an overnight band, taken as 0.70&ndash;0.85 of the all-in figure. No split is published, and no NuScale cost after 2023 is public."),
    row("BWRX-300 (one unit)", "$14,000&ndash;19,000 /kWe", "derived",
        f"OPG Darlington: C$20.9&nbsp;B for four units; unit&nbsp;1 C$7.7&nbsp;B including C$1.6&nbsp;B of shared site systems ({L(U['opg'],'POWER, 8 May 2025')}). Low = follow-on unit C$4.4&nbsp;B + the site systems C$1.6&nbsp;B, &divide; 300&nbsp;MWe &times; 0.70 US$/C$. High = unit&nbsp;1 C$7.7&nbsp;B &times; 0.74. A one-unit campus pays for its own site systems."),
    row("Natrium", "$11,600&ndash;17,400 /kWe", "derived / assumed",
        f"Low: Kemmerer ~$4&nbsp;B &divide; 345&nbsp;MWe ({L(U['kem'],'POWER, 2025')}); DOE pays half of Kemmerer, a commercial buyer would not. High: +50&nbsp;% first-of-a-kind allowance (assumed)."),
    row("Reactor fixed O&amp;M", "$118&ndash;216 /kW-yr", "sourced",
        f"{L(U['inl'],'INL advanced-reactor cost meta-analysis, 2024')}; {L(U['eia'],'EIA AEO2026 assumptions')} ($127.62) and {L(U['idaho'],'Idaho Power draft 2025 IRP')} fall inside."),
    row("Reactor variable O&amp;M", "$2.2&ndash;3.3 /MWh", "sourced / assumed",
        f"{L(U['inl'],'INL 2024')} gives 2.2&ndash;2.8; the top is widened to 3.3."),
    row("LEU fuel (NuScale, BWRX-300)", "$10.0&ndash;12.1 /MWh", "sourced", L(U['inl'], 'INL 2024, LEU SMR')),
    row("HALEU fuel (Natrium)", "$19&ndash;36 /MWh", "derived",
        f"{L(U['nia'],'Nuclear Innovation Alliance HALEU cost report, Dec 2023')}, at an assumed burnup of 100&ndash;150&nbsp;MWd/kg and fabrication of $2&ndash;10k/kgHM."),
    grp("Storage, fast layer and shed"),
    row("Inverter (PCS), grid-following", "$176&ndash;288 /kW", "sourced / derived",
        f"{L(U['nrel'],'NREL 2025 battery cost study')} ($176) to {L(U['pnnl'],'PNNL / Mongird')} ($211&ndash;288)."),
    row("Grid-forming premium", "$0&ndash;100 /kW", "sourced",
        f"Parity (Modo, Australian NEM) to +$100/kW ({L(U['tse'],'Thunder Said Energy, Dec 2024')})."),
    row("Battery energy installed", "200&ndash;750 MWh", "project / assumed",
        "Low: right-sized from Track&nbsp;C (13.2&nbsp;MWh to reach safe shutdown plus ~10&nbsp;h holding the network). High: 749&nbsp;MWh, the configuration as simulated. The plot-plan basis, 551&nbsp;MWh, sits inside."),
    row("Battery DC block", "$175&ndash;241 /kWh", "derived",
        f"Low: BNEF US turnkey $219/kWh ({L(U['bnef'],'Energy-Storage.news, Dec 2025')}) less ~$44/kWh of inverter. High: NREL energy-scaling term $241/kWh ({L(U['nrel'],'NREL 2025')}). US tariffs push it toward the high end."),
    row("Battery fixed O&amp;M (excluding augmentation)", "$10&ndash;20 /kW-yr", "sourced / assumed",
        f"Low {L(U['nrel'],'NREL 2025')}; high assumed. Augmentation is the separate fade line, so it is not counted twice."),
    row("Battery capacity fade", "1&ndash;2.5 %/yr", "sourced",
        f"LFP at about one cycle a day ({L(U['fade'],'Solar Power World, Sep 2026')}). Priced as augmentation: fade &times; MWh &times; $/kWh each year."),
    row("Flywheel", "$392&ndash;600 /kW", "derived / sourced",
        f"{L(U['femp'],'DOE FEMP flywheel UPS technology alert')} $230&ndash;240/kW (2003), escalated by CPI-U to 2024&nbsp;$; high: rotary UPS comparator $400&ndash;600/kW ({L(U['drups'],'datacentres.com, Sep 2026')})."),
    row("Solid-state shed breakers, count", "60&ndash;90 devices", "derived",
        "The shed MW &divide; ~2&nbsp;MW per 1000&nbsp;VDC device on the 800&nbsp;VDC bus, with grouping slack (shed-mechanism research, D0-c)."),
    row("Solid-state shed breakers, unit price", "$20&ndash;150 k each", "assumed",
        "Placeholder until a vendor quotes: 2&ndash;5&times; a mechanical DC breaker."),
    row("Transfer-trip system", "$1&ndash;4 M", "assumed",
        "Placeholder: redundant trip relays, a PRP GOOSE network and row I/O."),
    grp("Data-center building, land and grid connection"),
    row("Data-center build, excluding IT and land", "$15&ndash;20 M per MW of IT", "sourced (secondary)",
        f"AI-optimised liquid-cooled build ({L(U['cor'],'COR Advisors, Jun 2026, citing Goldman Sachs')}); {L(U['cw'],'Cushman &amp; Wakefield US 2026')} $17.6&nbsp;M sits inside. It includes conventional UPS and generators that this design replaces; no credit is taken."),
    row("138 kV substation", "$14.4&ndash;25.8 M", "sourced",
        f"A new 138&nbsp;kV breaker-and-a-half station for a 300&nbsp;MW customer, Dayton &lsquo;Union&rsquo; ({L(U['dayton'],'PJM TEAC, Feb 2026')})."),
    row("138 kV line length", "1&ndash;5 miles", "assumed", "Tap to the nearest 138&nbsp;kV circuit."),
    row("138 kV line cost", "$2.1&ndash;6.5 M /mile", "sourced / derived",
        f"MISO MTEP21 cost guide ({L(U['mtep'],'PUCT filing 53601')}), escalated, to the CenterPoint Weinbrenner short tap in ERCOT ({L(U['cnp'],'PUCT filing 57477')})."),
    row("Network upgrades, ERCOT", "$0&ndash;120 /kW", "assumed",
        "ERCOT recovers most upgrades through transmission rates; the high end allows for SB&nbsp;6 shifting cost to large loads."),
    row("Network upgrades, PJM", "$86&ndash;296 /kW", "derived",
        f"Three PJM data-center interconnections, per kW of load (e.g. {L(U['dayton'],'PJM TEAC, Feb 2026')})."),
    row("SB 6 study fee and security (ERCOT)", "$100 k fee; $50 k/MW security held 1&ndash;4 yr", "sourced / assumed",
        f"PUCT Project 58481 (16 TAC &sect;25.194, adopted 18 Sep 2026; {L(U['dla'],'DLA Piper summary')}). The $50k/MW is refundable security, so only the cost of the capital tied up is charged: 237.29&nbsp;MW &times; $50k &times; (1 &minus; 1.08<sup>&minus;t</sup>), t = 1&ndash;4&nbsp;yr (assumed)."),
    row("Land, ERCOT", "$2,500&ndash;11,000 /acre", "sourced",
        f"Rural Texas, not power-ready ({L(U['bisnow'],'Bisnow, Apr 2025')}; {L(U['oilp'],'OilPrice, Jul 2026')}). 89 acres, set by the 300&nbsp;m EPZ (A9)."),
    row("Land, PJM", "$294&ndash;330 k /acre", "derived",
        f"QTS Salem Township, beside the Susquehanna nuclear plant ({L(U['qts'],'DCD, Mar 2026')})."),
    grp("Grid service while the reactor is out (architectures A and C)"),
    row("Firm service, ERCOT", "$0&ndash;68.55 /kW-yr", "sourced / assumed",
        f"Low: the campus avoids all four 4CP intervals (assumed: the reactor is rarely out at peak). High: the ERCOT postage-stamp rate billed on the withdrawal limit ({L(U['nrg'],'NRG comments, PUCT 58484')})."),
    row("Firm service, PJM", "$195&ndash;295 /kW-yr", "derived",
        f"Dominion NITS $76.4/kW-yr ({L(U['nits'],'PJM NITS rates, Jun 2025')}) + capacity at $325/MW-day = $118.6/kW-yr ({L(U['bra29'],'PJM 2028/29 auction')}); high with the Dominion zone at $444/MW-day ({L(U['enel'],'Enel, 2025/26 results')})."),
    row("Energy imported during outages, ERCOT", "$37&ndash;65 /MWh", "sourced / assumed",
        f"Low: 2025 North load-zone average $36.73 ({L(U['pot'],'Potomac Economics, 2025 State of the Market')}); high assumed."),
    row("Energy imported during outages, PJM", "$50&ndash;68 /MWh", "sourced / assumed",
        f"Low: 2025 load-weighted LMP $50.73 ({L(U['imm'],'Monitoring Analytics, 2025 State of the Market')}); high assumed."),
    grp("Gas backup (single-unit reactors, islanded only)"),
    row("Gas plant capital", "$1,150&ndash;2,500 /kW", "sourced",
        f"Frame or peaking CT ({L(U['lazard'],'Lazard LCOE+ 2025')}) to reciprocating engines ({L(U['idaho'],'Idaho Power draft 2025 IRP')}, $2,460)."),
    row("Gas fixed O&amp;M", "$7.2&ndash;36.8 /kW-yr", "derived", f"CT ({L(U['lazard'],'Lazard')}) to engine ({L(U['idaho'],'Idaho Power')}) envelope."),
    row("Heat rate", "8.3&ndash;11.2 MMBtu/MWh", "sourced",
        f"Engines 8,295&nbsp;Btu/kWh ({L(U['lange'],'Black Hills Lange, SD PUC EL26-003')}) to simple-cycle CT 11,175 ({L(U['eia'],'EIA AEO2026')}), HHV."),
    row("Gas price", "$2.5&ndash;5.0 /MMBtu", "assumed", "Henry Hub band."),
    grp("Operations and the value of GPU time"),
    row("Campus load factor", "0.80&ndash;0.95", "assumed", "Average campus load &divide; the 237.29&nbsp;MW full-campus load."),
    row("Price of a GPU-hour", "$2.25&ndash;10.50", "sourced",
        "B200 on a 36-month commitment to GB200 NVL72 on demand (IntuitionLabs, <i>Data center GPU pricing 2026</i>). The low end is the base case."),
    row("Checkpoint interval", "0.5&ndash;4 h", "assumed", "Rollback after a dark event = half an interval of the whole cluster."),
    row("Cluster restart", "0.5&ndash;2 h", "assumed", "After a campus-dark event."),
    row("Architecture C interim", "0&ndash;24 months", "project / assumed", "Islanded months before the tie arrives; the Track&nbsp;F point is 10 months (NuScale, PJM)."),
    row("Hall transformer, installed", "$75.9&ndash;218.1 k each", "derived / assumed",
        f"3000&nbsp;kVA pad-mount $50.6&ndash;109.1k ({L(U['geneva'],'City of Geneva IL bids, 2025')}) &times; 1.5&ndash;2.0 for installation (assumed). Used only for the transformer loss-of-life line."),
])

PANE = f"""
<!-- ============ TRACK D SOURCES AND METHOD ============ -->
<section class="pane" id="dsm">
  <style>#dsm a{{color:var(--acc)}} #dsm td.eq{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11.5px;color:var(--tx);white-space:normal}}</style>
  <h2>Track&nbsp;D &mdash; sources and method</h2>
  <p class="note">How every economic number on this map is produced: the method, the equations, every input with its range, where it came from and how solid it is, and the choices that are set rather than found. Basis: the 8-hall campus, <b>237.29&nbsp;MW</b> at full load, 199.9&nbsp;MW of IT in 1,408 racks, 101,376 GPUs; three reactors; architecture A (grid-tied, import-only) and C (island first, tie later); ERCOT and PJM. Track&nbsp;G runs the same model at every campus size.</p>

  <div class="grid2" style="margin-bottom:14px;grid-template-columns:repeat(auto-fit,minmax(230px,1fr))">
    <div class="stat"><div class="big">41</div><span>ranged inputs in the model, each with a low, a high and a provenance class</span></div>
    <div class="stat"><div class="big">124</div><span>rows in the unit-cost database behind them: <b>79 sourced &middot; 41 derived &middot; 4 assumed</b>, each with its URL and date</span></div>
    <div class="stat"><div class="big">4,000</div><span>Monte Carlo draws; every range on the map is the P10&ndash;P90 of those draws</span></div>
    <div class="stat"><div class="big">$277/MWh</div><span>NuScale, A, ERCOT, every input at mid &mdash; rebuilt line by line below</span></div>
  </div>

  <h3>How each figure is labelled</h3>
  <div class="card">
    <div class="kv"><span>{pill('sourced')}&nbsp; read from the cited document</span><span>the number is in the source</span></div>
    <div class="kv"><span>{pill('derived')}&nbsp; arithmetic on sourced figures</span><span>the arithmetic is shown in the row</span></div>
    <div class="kv"><span>{pill('assumed')}&nbsp; engineering judgement, not retrieved</span><span>a vendor quote or a better source would replace it</span></div>
    <div class="kv"><span>{pill('project')}&nbsp; an output of another track of this project</span><span>the record is named</span></div>
    <div class="kv"><span><b>secondary</b>&nbsp; trade press or a consultant summary rather than the primary document</span><span>marked where it applies</span></div>
  </div>

  <h3>The method</h3>
  <div class="card">
    <div class="flow seven">
      <div class="step"><b>1 &middot; Inputs</b><span>41 inputs, each a low&ndash;high range with its source</span></div>
      <div class="arw">&rarr;</div>
      <div class="step"><b>2 &middot; CAPEX</b><span>reactor, storage, fast layer, shed, building, land, grid tie; IT excluded</span></div>
      <div class="arw">&rarr;</div>
      <div class="step"><b>3 &middot; Annualise</b><span>each capital line &times; its capital recovery factor, plus O&amp;M, fuel and grid charges</span></div>
      <div class="arw">&rarr;</div>
      <div class="step"><b>4 &middot; Per MWh</b><span>all-in cost &divide; the MWh the campus uses; the reactor&rsquo;s LCOE two ways</span></div>
      <div class="arw">&rarr;</div>
      <div class="step"><b>5 &middot; Lost GPU time</b><span>dark hours and events priced at the GPU-hour</span></div>
      <div class="arw">&rarr;</div>
      <div class="step"><b>6 &middot; Compare</b><span>against grid supply and a firm nuclear PPA, per region</span></div>
      <div class="arw">&rarr;</div>
      <div class="step" style="border-color:var(--acc)"><b>7 &middot; Range</b><span>4,000 draws &rarr; P10&ndash;P90; one-at-a-time tornado</span></div>
    </div>
  </div>

  <div class="card">
    <table>
      <tr><th style="width:190px">Quantity</th><th>Equation</th><th style="width:300px">Notes</th></tr>
      <tr><td><b>Capital recovery factor</b></td><td class="eq">CRF(r, n) = r(1+r)<sup>n</sup> / ((1+r)<sup>n</sup> &minus; 1)</td><td>At 8&nbsp;%: 60&nbsp;yr 0.0808 &middot; 40&nbsp;yr 0.0839 &middot; 20&nbsp;yr 0.1019 &middot; 15&nbsp;yr 0.1168</td></tr>
      <tr><td><b>Reactor CAPEX</b></td><td class="eq">MWe &times; 1000 &times; $/kWe</td><td>Overnight basis; financing is carried by the CRF</td></tr>
      <tr><td><b>Storage CAPEX</b></td><td class="eq">275 MW &times; (PCS + grid-forming premium) + MWh &times; DC block</td><td>275&nbsp;MW is the D-1 inverter (Track&nbsp;C)</td></tr>
      <tr><td><b>Fast layer and shed</b></td><td class="eq">42.5 MW &times; flywheel $/kW + breakers &times; unit price + transfer-trip system</td><td></td></tr>
      <tr><td><b>Building and land</b></td><td class="eq">199.9 MW IT &times; $/MW + 89 acres &times; $/acre</td><td>The building is in CAPEX, not in the cost of power</td></tr>
      <tr><td><b>Grid tie</b></td><td class="eq">substation + miles &times; $/mile + 237.29 MW &times; upgrades $/kW [+ ERCOT: study fee + 237.29 MW &times; $50k &times; (1 &minus; 1.08<sup>&minus;t</sup>)]</td><td>Same nominal cost in A and C; C pays it later</td></tr>
      <tr><td><b>Campus load</b></td><td class="eq">L = 237.29 MW &times; load factor</td><td>0.80&ndash;0.95</td></tr>
      <tr><td><b>Reactor energy used</b></td><td class="eq">L &times; (8760 &minus; dark h) &minus; shortfall MW &times; partial h</td><td>No export (D-5): MW above the campus load earn nothing</td></tr>
      <tr><td><b>Annual cost</b></td><td class="eq">&Sigma; CAPEX<sub>i</sub> &times; CRF(8&nbsp;%, life<sub>i</sub>) + reactor fixed O&amp;M &times; MWe + (VOM + fuel) &times; reactor MWh + battery O&amp;M + fade &times; MWh &times; $/kWh + flywheel O&amp;M 1.5&nbsp;% + firm service &times; 237.29 MW + import $/MWh &times; L &times; outage h + transformer ageing</td><td>Firm service and imports in A and C only</td></tr>
      <tr><td><b>All-in cost of power</b></td><td class="eq">annual cost &divide; (L &times; 8760)</td><td>Energy only: building and IT are excluded</td></tr>
      <tr><td><b>Nameplate LCOE</b></td><td class="eq">(reactor capital + fixed O&amp;M + MWe &times; 8760 &times; CF &times; (VOM + fuel)) &divide; (MWe &times; 8760 &times; CF)</td><td>As if every MWh were sold; comparable with Lazard. CF: NuScale 0.95, Natrium 0.90 (vendor), BWRX-300 0.93 (assumed)</td></tr>
      <tr><td><b>Delivered LCOE</b></td><td class="eq">(reactor capital + fixed O&amp;M + (VOM + fuel) &times; MWh used) &divide; MWh used</td><td>What the no-export decision costs; 1.32&ndash;1.70&times; nameplate</td></tr>
      <tr><td><b>Dark hours, grid-tied</b></td><td class="eq">islanded dark h &times; (1 &minus; c),&nbsp; c = 1 &minus; u<sub>phys</sub> &minus; &kappa; &middot; h<sub>curt</sub> / 8760</td><td>c = 0.9956 ERCOT &middot; 0.9984 PJM firm &middot; 0.9077 PJM interim (Track&nbsp;F, F-11)</td></tr>
      <tr><td><b>Lost GPU time</b></td><td class="eq">dark h &times; 101,376 &times; $/GPU-h + events &times; (rollback + restart h) &times; 101,376 &times; $/GPU-h</td><td>Rollback is half a checkpoint interval, zero when the checkpoint is held</td></tr>
      <tr><td><b>Architecture C, net</b></td><td class="eq">extra lost GPU time over the interim &minus; PV(paying the tie later) &minus; firm service not paid</td><td>Interim hours are scram-only: the first refuelling falls 18&ndash;24 months after start-up</td></tr>
      <tr><td><b>Cost per GPU-hour</b></td><td class="eq">$/MWh &divide; 427 GPU-h per MWh</td><td>101,376 GPUs &divide; 237.29&nbsp;MW. At average load the true figure is 450&ndash;534, so these costs are 5&ndash;25&nbsp;% high</td></tr>
      <tr><td><b>Ride-through, per extra minute</b></td><td class="eq">(held facility MW / 60) &times; 1000 &times; $/kWh &divide; 0.855</td><td>Held = held GPU MW + 17.10 network + 14.0 cooling; 0.855 = 0.90 depth of discharge &times; 0.95 efficiency (assumed)</td></tr>
      <tr><td><b>Shed latency</b></td><td class="eq">140 MW per 20 ms &times; inverter $/kW</td><td>$1.2&ndash;2.7&nbsp;M per millisecond; 140&nbsp;MW/20&nbsp;ms from Track&nbsp;C (C2.4)</td></tr>
      <tr><td><b>Hall transformer ageing</b></td><td class="eq">V = 2<sup>(&theta;<sub>h</sub> &minus; 98)/6</sup>; &theta;<sub>h</sub> = 20 + 60((1+5K&sup2;)/6)<sup>0.8</sup> + 23K<sup>1.6</sup> at K = 1.10 &rarr; 115&nbsp;&deg;C, V = 7.2; life = 180,000 / (8760 + extra h)</td><td>IEC 60076-7 method; ONAN parameters assumed; an upper bound (a 1.8-minute event never reaches steady state). S6 hourly: 20.5 &rarr; 17.3 years</td></tr>
    </table>
  </div>

  <h3>Worked example &mdash; NuScale, architecture A, ERCOT, every input at mid</h3>
  <div class="grid2">
    <div class="card">
      <h3 style="margin-top:0">CAPEX &mdash; $8.53&nbsp;B</h3>
      <div class="kv"><span>Reactor: 308&nbsp;MWe &times; $15,500/kWe</span><span>$4,774&nbsp;M</span></div>
      <div class="kv"><span>Building: 199.9&nbsp;MW &times; $17.5&nbsp;M</span><span>$3,498&nbsp;M</span></div>
      <div class="kv"><span>Battery energy: 475&nbsp;MWh &times; $208/kWh</span><span>$99&nbsp;M</span></div>
      <div class="kv"><span>Inverter: 275&nbsp;MW &times; ($232 + $50)/kW</span><span>$78&nbsp;M</span></div>
      <div class="kv"><span>Grid tie (incl. SB&nbsp;6)</span><span>$49&nbsp;M</span></div>
      <div class="kv"><span>Flywheel: 42.5&nbsp;MW &times; $496/kW</span><span>$21&nbsp;M</span></div>
      <div class="kv"><span>Shed system</span><span>$9&nbsp;M</span></div>
      <div class="kv"><span>Land: 89 acres</span><span>$0.6&nbsp;M</span></div>
    </div>
    <div class="card">
      <h3 style="margin-top:0">Cost of power &mdash; $504.7&nbsp;M/yr &divide; 1,818,828&nbsp;MWh = <span style="color:var(--acc)">$277.5/MWh</span></h3>
      <div class="kv"><span>Reactor capital: $4,774&nbsp;M &times; 0.0808</span><span>$385.7&nbsp;M</span></div>
      <div class="kv"><span>Reactor fixed O&amp;M: 308&nbsp;MW &times; $167/kW-yr</span><span>$51.4&nbsp;M</span></div>
      <div class="kv"><span>Reactor VOM + fuel on 1.81&nbsp;TWh</span><span>$25.0&nbsp;M</span></div>
      <div class="kv"><span>Battery capital (15&nbsp;yr) + O&amp;M + fade</span><span>$26.5&nbsp;M</span></div>
      <div class="kv"><span>Firm service: 237.29&nbsp;MW &times; $34.3/kW-yr</span><span>$8.1&nbsp;M</span></div>
      <div class="kv"><span>Grid tie capital (40&nbsp;yr)</span><span>$4.1&nbsp;M</span></div>
      <div class="kv"><span>Flywheel, shed, imports, transformer ageing</span><span>$3.7&nbsp;M</span></div>
      <p class="note" style="margin:10px 0 0">Campus energy = 237.29&nbsp;MW &times; 0.875 &times; 8,760&nbsp;h. Reactor capital alone is <b>$212</b> of the $277. The published range, <b>$253&ndash;304</b>, is the P10&ndash;P90 of 4,000 draws around this point.</p>
    </div>
  </div>

  <h3>Choices that are set, not found</h3>
  <div class="card">
    <p class="note" style="margin:0 0 10px">These are policy, not results. Each moves the answer, and each is stated so it can be challenged.</p>
    <table>
      <tr><th style="width:230px">Choice</th><th style="width:170px">Value</th><th>Why, and its sensitivity</th></tr>
      <tr><td><b>Discount rate</b></td><td>8&nbsp;%</td><td>Run again at 6&nbsp;% and 10&nbsp;%: NuScale delivered LCOE $187&ndash;225 and $279&ndash;337/MWh against $232&ndash;280 at 8&nbsp;%.</td></tr>
      <tr><td><b>Asset lives</b></td><td>reactor 60 &middot; tie 40 &middot; gas 30 &middot; flywheel, shed 20 &middot; battery 15&nbsp;yr</td><td>Reactor: the vendor design life for all three ({L(U['gev'],'GE Vernova BWRX-300 General Description')}; NuScale technical specifications; {L(U['arxiv'],'SMR survey, arXiv 2504.02599')}). Natrium&rsquo;s &ldquo;up to 80 years&rdquo; is a sensitivity at &minus;$1.6/MWh. The rest are assumed.</td></tr>
      <tr><td><b>No export</b></td><td>import-only tie (D-5)</td><td>The reactor&rsquo;s MW above the campus earn nothing. This is why delivered LCOE is 1.32&ndash;1.70&times; nameplate.</td></tr>
      <tr><td><b>Value of a lost MWh</b></td><td>GPU time (D-3)</td><td>Priced at the GPU-hour, low end as the base case.</td></tr>
      <tr><td><b>Training &harr; inference switching</b></td><td>hourly</td><td>Sets the transformer ageing line; daily would make it negligible.</td></tr>
      <tr><td><b>Region of record for the tie credit</b></td><td>ERCOT, c = 0.9956</td><td>The lowest-credit firm service among the regions studied.</td></tr>
      <tr><td><b>Dollar year</b></td><td>mixed 2024&ndash;2026 nominal</td><td>Not escalated to one year: CPI understates power-equipment inflation (EIA raised simple-cycle turbine costs about 40&nbsp;% in AEO2026).</td></tr>
      <tr><td><b>IT equipment</b></td><td>excluded</td><td>Shown for scale only: 1,408 NVL72 racks are $3.9&ndash;4.8&nbsp;B (GB200) or $7.0&ndash;9.2&nbsp;B (GB300) ({L(U['wing'],'Wing VC, Aug 2026')}).</td></tr>
    </table>
  </div>

  <h3>Every input, its range and its source</h3>
  <div class="card">
    <table>
      <tr><th style="width:200px">Input</th><th style="width:150px">Range</th><th style="width:110px">Class</th><th>Source and basis</th></tr>
{INPUTS}
    </table>
  </div>

  <h3>Inputs taken from the rest of the project</h3>
  <div class="card">
    <table>
      <tr><th style="width:220px">Input</th><th style="width:190px">Value</th><th>Where it comes from</th></tr>
      <tr><td><b>Campus load</b></td><td>237.29&nbsp;MW full; 199.9&nbsp;MW IT</td><td>Track&nbsp;A (A1.9): 1,408 GB300 NVL72 racks &times; 142&nbsp;kW; 101,376 GPUs</td></tr>
      <tr><td><b>Grid-forming inverter</b></td><td>275&nbsp;MW</td><td>Decision D-1, from Track&nbsp;C&rsquo;s ladder: holds the 58.7&nbsp;MW checkpoint at +58.0&nbsp;mHz against &plusmn;22.0</td></tr>
      <tr><td><b>Flywheel; shed</b></td><td>42.5&nbsp;MW; 141.2&nbsp;MW</td><td>Configuration of record; shed = 199.9 &minus; 58.7&nbsp;MW checkpoint</td></tr>
      <tr><td><b>Land</b></td><td>89 acres</td><td>Plot plan (A9): set by the 300&nbsp;m emergency planning zone, not the equipment</td></tr>
      <tr><td><b>Reactor ratings</b></td><td>308 / 300 / 345&nbsp;MWe</td><td>NuScale VOYGR-4 (4 &times; 77) / BWRX-300 / Natrium continuous rating</td></tr>
      <tr><td><b>Scram rate</b></td><td>0.40 per unit-year, ~11 days back to full power</td><td>Track&nbsp;F (F0-a): NRC Power Reactor Status Reports 2021&ndash;25, 323 outages over 495 unit-years</td></tr>
      <tr><td><b>Islanded dark hours</b></td><td>NuScale 25.6&nbsp;h/yr; single units 465</td><td>Single units: 360&nbsp;h refuelling + 105&nbsp;h scram (F1). NuScale: only site-wide events go dark, 4 modules &times; 0.40 &times; a 4.2&ndash;8&nbsp;% common-cause share (F5) = 0.067&ndash;0.128 events/yr &times; 262.5&nbsp;h</td></tr>
      <tr><td><b>NuScale refuelling</b></td><td>641&nbsp;h/yr at 231&nbsp;MWe</td><td>Staggered refuelling (F1); costs nothing unless the campus draws more than 231&nbsp;MW, i.e. a load factor above 0.97</td></tr>
      <tr><td><b>Tie credit c</b></td><td>see the equation table</td><td>Track&nbsp;F (F-11): physical unavailability 0.001 and a weather common-cause factor &kappa; = 10 are assumed; ERCOT&rsquo;s curtailment hours come from SB&nbsp;6 and the four rotating outages in its history</td></tr>
      <tr><td><b>Inverter ladder</b></td><td>212 / 250 / 275 / 300 / 350&nbsp;MW</td><td>Track&nbsp;C (C2.4) and Track&nbsp;G (G2): what each size holds through a scram</td></tr>
    </table>
  </div>

  <h3>The comparator: grid supply and a firm nuclear PPA</h3>
  <div class="card">
    <p class="note" style="margin:0 0 10px"><b>Delivered cost</b> = energy + capacity (where a market exists) + transmission + ancillary, uplift and admin + supplier margin + customer charges + annualised interconnection. <b>Case G</b> buys at market; <b>Case N</b> replaces energy and capacity with a 24/7 nuclear PPA and keeps the wires. Basis: a 250&nbsp;MW load at 95&nbsp;% load factor. Demand charges convert as $/kW-yr &times; 1000 &divide; (8760 &times; 0.95); capacity as $/MW-day &times; 365 &divide; (8760 &times; 0.95) &times; k, k = 0.94&ndash;1.10 (assumed).</p>
    <table>
      <tr><th style="width:150px">Region</th><th style="width:150px">Result</th><th>Main components and sources</th></tr>
      <tr><td><b>ERCOT, Case G</b></td><td>$47&ndash;94/MWh</td><td>Energy $37&ndash;65 ({L(U['pot'],'Potomac Economics')}; {L(U['udeia'],'EIA outlook via Utility Dive')}); 4CP transmission $4.9&ndash;10 ({L(U['nrg'],'NRG, PUCT 58484')}); interconnection and SB&nbsp;6 $1.2&ndash;5.5 ({L(U['ercotll'],'ERCOT large-load update, Apr 2026')}); retail margin $2&ndash;8 (assumed)</td></tr>
      <tr><td><b>ERCOT, Case N</b></td><td>$88&ndash;144/MWh</td><td>No ERCOT nuclear PPA price is public; PPA $80&ndash;115 from other markets: Constellation&rsquo;s guidance $80&ndash;88 ({L(U['ceg'],'Utility Dive')}), Crane estimated at $110&ndash;115 ({L(U['crane'],'Jefferies via Investing.com')})</td></tr>
      <tr><td><b>PJM (Dominion), Case G</b></td><td>$80&ndash;130/MWh</td><td>Energy $50&ndash;68 ({L(U['imm'],'Monitoring Analytics')}); capacity $13.4&ndash;21 ({L(U['bra28'],'2027/28')} and {L(U['bra29'],'2028/29')} auctions); NITS $9.2&ndash;16 ({L(U['nits'],'PJM rates')}); ancillary and admin $4&ndash;6</td></tr>
      <tr><td><b>PJM (Dominion), Case N</b></td><td>$94&ndash;161/MWh</td><td>Talen&ndash;Amazon implies $83&ndash;93 ({L(U['talen'],'POWER')}: up to $1.4&nbsp;B/yr on 1,920&nbsp;MW)</td></tr>
      <tr><td><b>Outside check</b></td><td>$175&ndash;255/MWh</td><td>Unsubsidised new nuclear, Lazard v19, Jul 2026 ({L(U['lazv19'],'Utility Dive')}): the reactor&rsquo;s nameplate LCOE falls inside it</td></tr>
    </table>
    <p class="note" style="margin:10px 0 0"><b>The cost multiples</b> (2.2&ndash;7.4&times; against grid supply, 1.7&ndash;4.0&times; against a nuclear PPA) are the full P10&ndash;P90 envelope across all three reactors, each region against its own comparator: lowest on-site P10 &divide; highest comparator, to highest on-site P90 &divide; lowest comparator. MISO South is in the research note but not in the model.</p>
  </div>

  <h3>How the ranges are made</h3>
  <div class="card">
    <ul style="margin:0">
      <li><b>P10&ndash;P90:</b> 4,000 draws with every input independent and uniform across its range (fixed seed). Independent and uniform are themselves assumptions. This is the range quoted everywhere.</li>
      <li><b>Mid:</b> every input at the middle of its range &mdash; the worked example above.</li>
      <li><b>Stack-low / stack-high:</b> every input at one end at once. Not an envelope: some inputs lower cost at their high end (load factor), so a stack range can fall inside P10&ndash;P90.</li>
      <li><b>Tornado:</b> each input moved across its range with the rest at mid. On CAPEX the building ($1.0&nbsp;B swing) and the reactor $/kWe ($0.92&nbsp;B) dominate; on the cost of power, the load factor ($257&ndash;302) then the reactor $/kWe ($257&ndash;298).</li>
    </ul>
  </div>

  <h3>Where the numbers are weakest</h3>
  <div class="card">
    <ul style="margin:0">
      <li><b>Reactor $/kWe</b> &mdash; the second-largest swing. No NuScale cost after 2023 is public and its overnight band is assumed; BWRX-300 and Natrium rest on one project each.</li>
      <li><b>No nuclear PPA price has ever been disclosed.</b> Case N rests on analyst estimates and one derivation from public deal terms.</li>
      <li><b>Forced outages.</b> 105&nbsp;h per unit-year is scram-only; large-LWR fleet data put the real burden 135&ndash;285&nbsp;h higher. Priced separately: +$45&ndash;95/MWh islanded for the single units, $0&ndash;1 grid-tied (Track&nbsp;F, F-m3). None of the three reactors has run, so every availability figure is a projection.</li>
      <li><b>Placeholders awaiting vendors:</b> the shed breakers and transfer-trip system ($2&ndash;18&nbsp;M together).</li>
      <li><b>Secondary sources</b> carry the building benchmark, land and the PPA estimates. EIA tables were read through secondary reporting because the direct downloads were blocked.</li>
      <li><b>Conservative by construction:</b> the building benchmark includes UPS and generators this design replaces; no credit is taken.</li>
    </ul>
  </div>

  <h3>Where it lives</h3>
  <div class="card">
    <table>
      <tr><th style="width:290px">File (in <code>Track D/</code>)</th><th>What it holds</th></tr>
      <tr><td><code>trackd_model.py</code></td><td>The model: inputs, equations, Monte Carlo, tornado</td></tr>
      <tr><td><code>trackd_model.xlsx</code> &middot; <code>trackd_results.json</code></td><td>The workbook (15 sheets) and raw results</td></tr>
      <tr><td><code>D1a_unit_cost_database.csv</code></td><td>124 rows: line, range, dollar year, provenance, URL, source date, note</td></tr>
      <tr><td><code>research/D1a_costs_*.md</code></td><td>The arithmetic behind every database row</td></tr>
      <tr><td><code>research/D2b_grid_ppa_research.md</code></td><td>The comparator, component by component, with conversions</td></tr>
      <tr><td><code>research/D0c_*</code> &middot; <code>D0d_*</code></td><td>Shed mechanism and no-export research</td></tr>
      <tr><td><code>D1_capex.md</code> &middot; <code>D2_cost_of_power.md</code> &middot; <code>D3_ride_through_cost.md</code></td><td>The results</td></tr>
      <tr><td><code>D_audit_20261014.md</code></td><td>The independent re-check of every arithmetic line</td></tr>
    </table>
  </div>
</section>

"""

TAB_OLD = '<button class="tab" data-p="find">Findings</button>'
TAB_NEW = TAB_OLD + '\n  <button class="tab" data-p="dsm">Track D sources &amp; method</button>'
PANE_ANCHOR = '<!-- ============ FILES ============ -->'
HDR_OLD = 'Rev 76 &middot; 2026-10-17'
HDR_NEW = 'Rev 77 &middot; 2026-10-18'
ECON_OLD = '1.7&ndash;4.0&times; to a firm nuclear PPA.</td>'
ECON_NEW = ('1.7&ndash;4.0&times; to a firm nuclear PPA. Every input, source and equation: '
            '<a href="#" onclick="document.querySelector(\'.tab[data-p=&quot;dsm&quot;]\').click();return false;">Track&nbsp;D sources &amp; method</a>.</td>')
LOG_ANCHOR = '<tr><td><b>Rev 76</b><br>17 Oct 2026</td>'
LOG_ROW = ('<tr><td><b>Rev 77</b><br>18 Oct 2026</td><td><b>New tab &mdash; Track&nbsp;D sources &amp; method.</b> '
           'The method in seven steps; every equation the cost model uses; a worked example that rebuilds the $277/MWh '
           'NuScale mid line by line; the choices that are set rather than found; all 41 inputs with range, provenance '
           'class and linked source; the inputs taken from other tracks; the grid and nuclear-PPA comparator and its '
           'sources; how the ranges are made; and where the numbers are weakest. The Economics row on Scenarios &amp; '
           'studies links to it. No result or figure changed.</td></tr>\n      ')


def sub(s, old, new, n=1):
    c = s.count(old)
    if c != n:
        raise SystemExit(f"anchor found {c}x (want {n}): {old[:70]!r}")
    return s.replace(old, new)


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    if 'id="dsm"' in s:
        raise SystemExit("already patched")
    s = sub(s, TAB_OLD, TAB_NEW)
    s = sub(s, PANE_ANCHOR, PANE + PANE_ANCHOR)
    s = sub(s, HDR_OLD, HDR_NEW)
    s = sub(s, ECON_OLD, ECON_NEW)
    s = sub(s, LOG_ANCHOR, LOG_ROW + LOG_ANCHOR)
    open(dst, "w", encoding="utf-8", newline="").write(s)
    print("wrote", dst, len(s))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
