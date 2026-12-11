# Design basis on the dashboard, and Track H closed — 28 Oct 2026

## Design basis tab
- **Where it is.** Both final dashboards now have a fourth tab, **Design basis**:
  - `Final Products/SMR_BESS_Dashboard_v13_STANDALONE.html`
  - `Final Products/SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html`
- **What it holds.** 33 items in seven groups:
  - site, scale and architecture;
  - IT and facility load;
  - electrical system;
  - protection and control;
  - generation and storage;
  - power quality;
  - water and siting.
- **How each item is marked.** Every item carries its decision or study code and one of four statuses: *decided*, *required by the results*, *stated assumption*, or *open — vendor*.
- **Also on the tab.** A table of the minimum grid-forming inverter (MW / MWh) by reactor and campus size, plus a list of what lies outside the basis:
  - life safety and nuclear siting (R-15);
  - transformer N-1 (R-14);
  - unplanned islanding (R-16b);
  - water rights (Track H);
  - protection studies (FP-17) and EMT studies.

## Files (all in `Current V13`)
- `gen_design_basis.py` → `dashboard_v13_design_basis.html`. The content lives in the `SECTIONS` list. The inverter minima are read from `Track G/gen_trackG_dash.build_data()`, so they match the campus-size tab.
- `build_final_dashboard.py` takes the page as an optional 5th argument; by default it uses `dashboard_v13_design_basis.html` beside the sizing page.
- `build_shareable_dashboard.py` embeds the page via `basis_page()`.
- Backups of the earlier versions:
  - `_backup_pre_R_20261024/build_*_pre_DB.py`
  - `Final Products/_pre_DB_20261028/`

## To rebuild after editing the content
```
python gen_design_basis.py
python build_final_dashboard.py dashboard_v13_combined_h8_STANDALONE.html dashboard_v13_trackG_sizing.html "Track A\a9_2_site_plans.html" "..\Final Products\SMR_BESS_Dashboard_v13_STANDALONE.html"
python build_shareable_dashboard.py
```

## Testing
Both final dashboards were tested in headless Chromium:
- the Design basis tab renders and sizes its frame;
- the campus-size tab still shows the Operator view;
- the explorer still loads;
- there are no script errors at 1300 or 400 px.

## Track H
Closed as out of scope. The earlier water findings stay in the design basis:
- adiabatic cooling, about 313 acre-ft/yr;
- dry-only cooling as a site option;
- the reactor condenser's water as a siting criterion (FAIL 2).

Map: Rev 99.
