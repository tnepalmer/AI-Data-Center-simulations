"""g4_plot.py -- Track G G4 figure: all-in $/MWh vs campus fraction (reads g4_results.json)."""
import json, os, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'g4_results.json')))
col = {'NuScale': '#1D5FA6', 'BWRX-300': '#A33A34', 'Natrium': '#2F7D4F'}
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for ax, (k, t) in zip(axs, [('allin_A_ERCOT', 'A - grid-parallel (ERCOT)'), ('allin_B', 'B - permanently islanded')]):
    for d in col:
        ps = [p for p in R['points'] if p['reactor'] == d]
        x = [p['fraction'] * 100 for p in ps]
        ax.fill_between(x, [p[k]['p10'] for p in ps], [p[k]['p90'] for p in ps], color=col[d], alpha=.12, lw=0)
        ax.plot(x, [p[k]['mid'] for p in ps], '-o', color=col[d], label=d, ms=4)
    ax.axvline(100, ls='--', c='#888', lw=1)
    ax.axhspan(88, 144, color='#999', alpha=.15, lw=0)
    ax.text(62, 116, 'grid + nuclear PPA, ERCOT $88-144', fontsize=8, color='#555', va='center')
    ax.set_title(t, fontsize=10); ax.set_xlabel('campus peak / reactor rating, %'); ax.grid(alpha=.25)
axs[0].set_ylabel('all-in $/MWh (energy + lost GPU time)'); axs[0].legend(fontsize=8, frameon=False)
fig.suptitle('Track G G4 - cost of power vs campus size, with G2 minimum storage (P10-P90 band, mid line)', fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'g4_cost_vs_size.png'), dpi=150)
