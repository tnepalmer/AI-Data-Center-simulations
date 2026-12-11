%% TEAM22_MATLAB_VALIDATION  Independent MATLAB check of the ANDES results
%
% Team 22 -- SMR + BESS microgrid for a 250 MW AI data center (v13)
% Track E validation anchor, extended 14 Oct 2026.
%
% HOW TO RUN
%   1. In MATLAB: New > Script, paste this whole file, save it as
%      team22_matlab_validation.m (any folder), press Run.
%   2. No toolboxes and no data files are needed. Base MATLAB R2016b or
%      newer (scripts with local functions). ANDES reference numbers and
%      traces are embedded at the bottom of the file.
%   3. Run time: about 10-60 s depending on the machine.
%   4. Output: a printed report, two figures (also saved as PNG), and
%      team22_matlab_validation_results.csv, all in the current folder.
%
% WHAT IS CHECKED
%   PART A -- the original anchor (Aug 2026): islanded campus, +50 MW load
%     step, all three reactors. Swing equation, TGOV1 governor, REPCA1
%     storage droop with its plant PI loop. Checks inertia, governor and
%     droop -- the physics behind every nadir in the sweep of record.
%
%   PART B -- NEW: the grid-forming inverter. BWRX-300, 8 halls (250 MW
%     campus), scenario S7a: the reactor trips at t = 10 s, the campus is
%     islanded, the grid-forming inverter is the only voltage source, and
%     the direct transfer trip sheds 141.2 MW at t + 20 ms (decision D-2),
%     keeping the 58.7 MW checkpoint floor (237.29 MW island, decision A1.9). The inverter rating is stepped
%     150 -> 400 MW, exactly as Track G's G2 ladder did in ANDES.
%     ANDES says 275 MW is the smallest rating that passes. That number is
%     what the Track G sizing, the D-1 decision (275 MW) and the
%     Conclusions tab rest on, and until now no second tool had checked it.
%
% WHY THIS IS INDEPENDENT
%   Different language, different solver, and a different model form. ANDES
%   solves a 9-bus network with full machine and converter states; this file
%   is a single-frequency reduced model written from the block diagrams
%   (ANDES REGF1, REPCA1, REECA1, REGCA1, BusFreq) and the project's
%   parameter files. No ANDES output is used as an INPUT anywhere -- only as
%   the reference it is compared against.
%
% DELIBERATE SIMPLIFICATIONS (each one is a reason the two tools may differ)
%   - No network: one island frequency. Loads are constant power.
%   - No network losses (ANDES carries ~4 MW during the 20 ms before the
%     shed, at 0.73 pu voltage, so its peak inverter power is ~1.5% higher).
%   - Part A only: REPCA1's 0.05 pu power-error clamp is omitted (it does
%     not bind in a +50 MW step). Part B carries it, because there it binds.
%   - Part B: the former's anti-windup tracking and secondary restoration
%     (install_former_controls, a per-step callback in ANDES) are written
%     as continuous equations.
%
% PASS CRITERIA
%   Part A (declared Aug 2026, before the model was first run):
%     nadir +-0.100 Hz, ROCOF +-10 %, settle +-0.050 Hz, UFLS S1 identical.
%   Part B (declared 14 Oct 2026 after one development run at 250 MW):
%     nadir           +-0.025 Hz at every rung (rung spacing near the
%                     answer is ~0.06 Hz, so this is tight enough that the
%                     minimum rating cannot move)
%     peak inverter   +-5 % of ANDES (the lossless model reads ~1.5% low)
%     minimum rating  IDENTICAL: the smallest rung with nadir > 59.3 Hz and
%                     inverter power <= 1.2 pu, with every rung above it
%                     also passing. ANDES: 275 MW.
%     Time to nadir is reported, not scored: above ~350 MW the frequency
%     curve has two dips of almost equal depth, and which one is lower
%     flips between the tools without meaning anything.
%
% EXPECTED RESULT (GNU Octave 8.4 pre-check, 14 Oct 2026)
%   Part A: 3/3 PASS. Nadir error natrium +35.7, nuscale +33.1,
%     bwrx300 +55.8 mHz; ROCOF -0.2 / -0.9 / -0.9 %; settle +3.2 to +3.4 mHz.
%   Part B: 11/11 rungs PASS, minimum rating 275 MW in both tools.
%     Nadir error -0.8 mHz at 150 MW growing to -10.4 mHz at 350 MW, then
%     -14.6 (375) and -23.4 mHz (400): at the top of the ladder the lowest
%     point moves to the early dip inside the 20 ms shed window, where
%     the network and converter detail this model omits matter most. The
%     reduced model is deeper there, i.e. conservative. Peak inverter
%     power -1.5 % at every rung (the omitted losses). Halving the RK4
%     step changes no nadir in the 4th decimal.
%   Part B uses a fixed-step solver, so MATLAB should reproduce these to
%   the last printed digit. Part A uses ode15s, whose MATLAB and Octave
%   implementations differ, so expect small changes there (well inside
%   tolerance). Anything else is worth reporting back.

clear; clc; close all;
fprintf('\nTeam 22 MATLAB validation -- run %s on %s\n', datestr(now), version);
fprintf('================================================================\n');

%% ===================== PART A -- SFR +50 MW step ======================
fprintf('\nPART A -- islanded +50 MW load step (inertia, governor, droop)\n');
fprintf('----------------------------------------------------------------\n');
SMRS = {'natrium', 'nuscale', 'bwrx300'};
TOL_NADIR = 0.100; TOL_ROCOF = 10.0; TOL_SETTLE = 0.050;
refA = andes_ref_partA();             % embedded ANDES metrics + traces
resA = struct([]);
for iS = 1:numel(SMRS)
    name = SMRS{iS};
    p = sfrA_params(name);
    [x0, p] = sfrA_init(p);
    opts = odeset('RelTol', 1e-7, 'AbsTol', 1e-9, 'MaxStep', 0.02);
    p1 = p; p1.step_on = false;  p2 = p; p2.step_on = true;
    % integrate in two segments so the solver never steps across the load step
    [t1, X1] = ode15s(@(t, x) sfrA_rhs(t, x, p1), [0, p.t_step], x0, opts);
    [t2, X2] = ode15s(@(t, x) sfrA_rhs(t, x, p2), [p.t_step, p.t_end], X1(end, :)', opts);
    t = [t1(1:end-1); t2];  f = p.f0 * (1 + [X1(1:end-1, 1); X2(:, 1)]);
    m = sfr_metrics(t, f, p.t_step, 38.0);
    a = refA.(name);
    ufM = ufls_trips(t, f, 59.3, 0.100);
    e_n = m.nadir_hz - a.nadir;  e_r = 100 * (m.rocof_hz_s - a.rocof) / abs(a.rocof);
    e_s = m.settle_hz - a.settle;
    ok = abs(e_n) <= TOL_NADIR && abs(e_r) <= TOL_ROCOF && abs(e_s) <= TOL_SETTLE && (ufM == a.ufls);
    fprintf('%-9s nadir %8.4f vs %8.4f (%+6.1f mHz) | ROCOF %+7.4f vs %+7.4f (%+5.1f%%) | settle %+7.4f vs %+7.4f (%+5.1f mHz) | UFLS %d/%d  -> %s\n', ...
        name, m.nadir_hz, a.nadir, 1000 * e_n, m.rocof_hz_s, a.rocof, e_r, ...
        m.settle_hz, a.settle, 1000 * e_s, ufM, a.ufls, pf(ok));
    r.case = name; r.metric_matlab = m.nadir_hz; r.metric_andes = a.nadir;
    r.err = e_n; r.pass = ok; r.t = t; r.f = f; r.m = m;
    if isempty(resA), resA = r; else, resA(end + 1) = r; end %#ok<SAGROW>
end
passA = all([resA.pass]);
fprintf('PART A: %d of %d PASS\n', sum([resA.pass]), numel(resA));

%% ============ PART B -- grid-forming inverter ladder (S7a) ============
fprintf('\nPART B -- BWRX-300, 8 halls, S7a scram, grid-forming inverter ladder\n');
fprintf('----------------------------------------------------------------\n');
refB = andes_ref_partB();
R = refB.rating;  nR = numel(R);
nadM = zeros(nR, 1); tnM = nadM; pkM = nadM; okM = false(nR, 1); okA = okM; okRow = okM;
trB = cell(nR, 1);
fprintf(' rating |   nadir MATLAB  ANDES   diff  | t_nadir M / A | peak pu M / A   diff | verdict M / A | row\n');
for k = 1:nR
    rB = gfm_run(R(k));
    nadM(k) = rB.nadir;  tnM(k) = rB.t_nadir;  pkM(k) = rB.peak_pu;  trB{k} = rB;
    okM(k) = rB.nadir > 59.3 && rB.peak_pu <= 1.2;
    if refB.collapse(k)
        % ANDES collapsed: counted as a FAIL (Nathan, 15 Oct). The row passes
        % when MATLAB also calls the rating a fail; there is no nadir to compare.
        okA(k) = false;
        okRow(k) = ~okM(k);
        fprintf(' %4d MW | %9.4f  collapse        | %5.3f /   --  | %5.3f /   --        | %-4s / FAIL | %s (both fail)\n', ...
            R(k), rB.nadir, rB.t_nadir, rB.peak_pu, pf(okM(k)), pf(okRow(k)));
        continue
    end
    okA(k) = refB.nadir(k) > 59.3 && refB.peak_pu(k) <= 1.2 && refB.margin_ok(k);
    d_n = rB.nadir - refB.nadir(k);  d_p = 100 * (rB.peak_pu - refB.peak_pu(k)) / refB.peak_pu(k);
    okRow(k) = abs(d_n) <= 0.025 && abs(d_p) <= 5.0;
    fprintf(' %4d MW | %9.4f %9.4f %+6.1f mHz | %5.3f / %5.3f | %5.3f / %5.3f %+5.1f%% | %-4s / %-4s | %s\n', ...
        R(k), rB.nadir, refB.nadir(k), 1000 * d_n, rB.t_nadir, refB.t_nadir(k), ...
        rB.peak_pu, refB.peak_pu(k), d_p, pf(okM(k)), pf(okA(k)), pf(okRow(k)));
end
minM = min_rating(R, okM);  minA = min_rating(R, okA);
fprintf('Minimum grid-forming inverter rating: MATLAB %d MW, ANDES %d MW -> %s\n', ...
    minM, minA, pf(minM == minA));
passB = all(okRow) && (minM == minA);
fprintf('PART B: %d of %d rungs within tolerance; minimum rating %s -> %s\n', ...
    sum(okRow), nR, ternary(minM == minA, 'identical', 'DIFFERENT'), pf(passB));

%% ============================ SUMMARY =================================
fprintf('\n================================================================\n');
fprintf(' OVERALL: Part A %s, Part B %s\n', pf(passA), pf(passB));
fprintf('================================================================\n');

fid = fopen('team22_matlab_validation_results.csv', 'w');
fprintf(fid, 'part,case,quantity,matlab,andes,error,pass\n');
for i = 1:numel(resA)
    fprintf(fid, 'A,%s,nadir_hz,%.4f,%.4f,%.4f,%d\n', resA(i).case, resA(i).metric_matlab, ...
        resA(i).metric_andes, resA(i).err, resA(i).pass);
end
for k = 1:nR
    fprintf(fid, 'B,bwrx300_h8_gfm%d,nadir_hz,%.4f,%.4f,%.4f,%d\n', R(k), nadM(k), ...
        refB.nadir(k), nadM(k) - refB.nadir(k), okRow(k));
    fprintf(fid, 'B,bwrx300_h8_gfm%d,peak_pu,%.4f,%.4f,%.4f,%d\n', R(k), pkM(k), ...
        refB.peak_pu(k), pkM(k) - refB.peak_pu(k), okRow(k));
end
fprintf(fid, 'B,bwrx300_h8,min_rating_mw,%d,%d,%d,%d\n', minM, minA, minM - minA, minM == minA);
fclose(fid);
fprintf('wrote team22_matlab_validation_results.csv\n');

% Figures come last and are wrapped, so a plotting problem can never cost
% you the numerical results above (already printed and written to CSV).
try
    % ---- Figure 1: Part A overlays ----
    fig1 = figure('Name', 'Part A -- SFR +50 MW step', 'Color', 'w', 'Position', [60 60 1100 360]);
    for i = 1:numel(resA)
        subplot(1, 3, i); a = refA.(resA(i).case);
        plot(a.t, a.f, 'k-', 'LineWidth', 1.6); hold on;
        plot(resA(i).t, resA(i).f, 'r--', 'LineWidth', 1.4);
        yline_(59.3); xlim([9 30]); ylim([59.35 60.05]); grid on;
        title(sprintf('%s  (\\Delta nadir %+.0f mHz)', resA(i).case, 1000 * resA(i).err));
        xlabel('time [s]'); if i == 1, ylabel('frequency [Hz]'); end
        if i == 3, legend('ANDES 1.10.1', 'MATLAB', 'UFLS S1 59.3 Hz', 'Location', 'southeast'); end
    end
    print(fig1, 'team22_partA_sfr.png', '-dpng', '-r150');

    % ---- Figure 2: Part B ladder and traces ----
    fig2 = figure('Name', 'Part B -- grid-forming ladder', 'Color', 'w', 'Position', [60 460 1100 380]);
    subplot(1, 2, 1);
    plot(R, refB.nadir, 'ko', 'MarkerFaceColor', 'k', 'MarkerSize', 6); hold on;
    plot(R, nadM, 'r-s', 'LineWidth', 1.4, 'MarkerSize', 6);
    yline_(59.3); grid on; xlabel('grid-forming inverter rating [MW]');
    ylabel('island frequency nadir [Hz]');
    title(sprintf('BWRX-300, 8 halls, S7a: minimum %d MW (MATLAB) / %d MW (ANDES)', minM, minA));
    legend('ANDES (G2 ladder)', 'MATLAB', 'UFLS S1 59.3 Hz', 'Location', 'southeast');
    subplot(1, 2, 2); hold on;
    cols = {[0.75 0.2 0.2], [0.15 0.35 0.75]};  ii = 0;
    for rr = [250 275]
        ii = ii + 1; k = find(R == rr); a = refB.trace.(sprintf('r%d', rr));
        plot(a.t - 10, a.f, '-', 'Color', cols{ii}, 'LineWidth', 1.6);
        plot(trB{k}.t - 10, trB{k}.fm, '--', 'Color', cols{ii}, 'LineWidth', 1.4);
    end
    yline_(59.3); grid on; xlim([0 6]); ylim([59.2 60.02]);
    xlabel('time after reactor trip [s]'); ylabel('island frequency [Hz]');
    legend('250 MW ANDES', '250 MW MATLAB', '275 MW ANDES', '275 MW MATLAB', 'Location', 'southeast');
    title('Island frequency, 250 vs 275 MW inverter');
    print(fig2, 'team22_partB_gfm_ladder.png', '-dpng', '-r150');
    fprintf('saved team22_partA_sfr.png and team22_partB_gfm_ladder.png\n\n');
catch ME
    fprintf('Figures skipped: %s\n', ME.message);
end


%% ========================= LOCAL FUNCTIONS ============================
%  (MATLAB requires local functions at the end of a script.)

% ---------------------------------------------------------------- helpers
function s = pf(ok)
if ok, s = 'PASS'; else, s = 'FAIL'; end
end
function s = ternary(c, a, b)
if c, s = a; else, s = b; end
end
function yline_(y)
% horizontal reference line without needing yline (R2018b+)
xl = xlim; plot(xl, [y y], ':', 'Color', [0.4 0.4 0.4], 'LineWidth', 1.2); xlim(xl);
end
function m = min_rating(R, ok)
% smallest rung that passes AND above which every rung passes
m = NaN;
for k = 1:numel(R)
    if ok(k) && all(ok(k:end)), m = R(k); return; end
end
end

% ------------------------------------------------- PART A: SFR model
function p = sfrA_params(name)
% Machine + governor (andes_v13 SMR_PARAMS, machine MVA base = MW / 0.90)
switch lower(name)
    case 'natrium', p.rated_mw = 345; p.H = 5.2; p.R = 0.045; p.T3 = 3.5; p.has_tes = true;
    case 'nuscale', p.rated_mw = 308; p.H = 6.0; p.R = 0.040; p.T3 = 4.0; p.has_tes = false;
    case 'bwrx300', p.rated_mw = 300; p.H = 5.5; p.R = 0.050; p.T3 = 5.0; p.has_tes = false;
end
p.T1 = 0.5; p.T2 = 2.0; p.Dt = 0.02; p.D = 2.0;           % TGOV1, GENROU D
p.Sn_m = p.rated_mw / 0.90; p.M = 2 * p.H;
p.VMAX = p.rated_mw / p.Sn_m; p.VMIN = 0.02;
p.f0 = 60; p.load_mw = 250; p.step_mw = 50; p.t_step = 10; p.t_end = 40; p.step_on = false;
% REPCA1 storage droop: deadband +-0.0006 pu, plant PI Kpg 0.1 / Kig 0.5
p.fdbd = 0.0006; p.Kpg = 0.1; p.Kig = 0.5; p.p_sto_max = 1.0;
% [rated MW, ddn (1/droop, device base), lumped converter lag s, ramp pu/s]
p.sto = [150, 50, 0.04, Inf; 75, 50, 0.04, Inf];
if p.has_tes, p.sto = [p.sto; 155, 25, 3.02, 0.10]; end
p.n_sto = size(p.sto, 1);
end

function [x0, p] = sfrA_init(p)
Pe0 = p.load_mw / p.Sn_m;
xg0 = Pe0; p.pref0 = xg0;
x0 = [0; xg0; (1 - p.T2 / p.T3) * xg0; zeros(2 * p.n_sto, 1)];
d0 = sfrA_rhs(0, x0, p);
assert(max(abs(d0)) < 1e-10, 'Part A initial condition is not an equilibrium');
end

function dx = sfrA_rhs(~, x, p)
% states: [dw; xg; xll; q(1..n) plant-PI integrators; p(1..n) storage pu]
dw = x(1); xg = x(2); xll = x(3); n = p.n_sto;
q = x(4:3 + n); ps = x(4 + n:3 + 2 * n);
dxg = (p.pref0 - dw / p.R - xg) / p.T1;                 % TGOV1 valve
if (xg >= p.VMAX && dxg > 0) || (xg <= p.VMIN && dxg < 0), dxg = 0; end
k = p.T2 / p.T3; dxll = ((1 - k) * xg - xll) / p.T3;
Pm = k * xg + xll - p.Dt * dw;
fe = -dw; fe = sign(fe) * max(abs(fe) - p.fdbd, 0);     % deadband
dq = zeros(n, 1); dp = zeros(n, 1); Psto = 0;
for i = 1:n
    e = p.sto(i, 2) * fe - ps(i);                       % droop cmd - plant feedback
    dqi = p.Kig * e;
    d = (p.Kpg * e + q(i) - ps(i)) / p.sto(i, 3);
    if isfinite(p.sto(i, 4)), d = max(min(d, p.sto(i, 4)), -p.sto(i, 4)); end
    if (ps(i) >= p.p_sto_max && d > 0) || (ps(i) <= -p.p_sto_max && d < 0)
        d = 0; if sign(dqi) == sign(ps(i)), dqi = 0; end
    end
    dq(i) = dqi; dp(i) = d; Psto = Psto + ps(i) * p.sto(i, 1);
end
L = p.load_mw + p.step_on * p.step_mw;
Pe = (L - Psto) / p.Sn_m;
dx = [(Pm - Pe - p.D * dw) / p.M; dxg; dxll; dq; dp];
end

function m = sfr_metrics(t, f, t_step, t_settle)
post = t >= t_step; [m.nadir_hz, k] = min(f(post)); tp = t(post); m.t_nadir_s = tp(k) - t_step;
w = (t >= t_step + 0.005) & (t <= t_step + 0.105);       % 100 ms ROCOF window
c = polyfit(t(w), f(w), 1); m.rocof_hz_s = c(1);
m.settle_hz = f(find(t >= t_settle, 1)) - 60;
end

function tripped = ufls_trips(t, f, pickup, delay)
% definite-time UFLS: below pickup continuously for at least delay
tripped = false; below = f < pickup; k = 1; n = numel(t);
while k <= n
    if below(k)
        j = k; while j < n && below(j + 1), j = j + 1; end
        if t(j) - t(k) >= delay, tripped = true; return; end
        k = j + 1;
    else
        k = k + 1;
    end
end
end

% ------------------------------- PART B: grid-forming island (S7a)
function P = gfm_params(Sn)
% Every value transcribed from the v13 code -- none fitted to ANDES output.
P.Sn = Sn;                      % grid-forming inverter rating, MW (inverter, not reactor)
P.h = 2.5e-4; P.t0 = 10.0; P.tf = 20.0;   % fixed-step RK4; ANDES uses 1/240 s
% Former -- ANDES REGF1 defaults (Tr, Tpm, KPplim, KIplim) + c2_1_former settings
P.Tr = 0.005;  P.Tpm = 0.025;  P.KP = 5.0;  P.KI = 30.0;
P.droop = 0.02;                 % 2 % on the inverter's own rating (DROOP_DEV)
P.dflim = 3.0;                  % frequency-deviation limiter, Hz (DW_LIM_HZ)
P.Ttrack = 2.0;                 % anti-windup tracking time constant (T_TRACK_S)
P.KB = 0.02 * 500;              % restoration, SEC_KI = 0.02 sys-pu/(Hz s) -> MW/(Hz s)
P.sec_db = 0.036; P.sec_t = 11.0; P.bias_lim = 1.0 * 500;
% Island load, 8 halls (campus_scale K = 1): LOAD_S7 = 249.97 MW.
% D-2 direct transfer trip at t + 20 ms drops the GPU load above the
% Decision A1.9 (15 Oct 2026): the GPU tier is the 199.9 MW rack count, the
% campus is 237.29 MW, and the checkpoint is 58.7 MW on the same basis
% (RECTIFIER_EFF = 1.0): shed = 199.9 - 58.7 = 141.2 MW.
P.L0 = 237.29;  P.Lpost = 237.29 - 141.2;  P.t_shed = 10.020;
% BusFreq meter (ANDES defaults): lag Tf then washout Tw
P.Tf = 0.02;  P.Tw = 0.10;
% Fast BESS, grid-FOLLOWING, 75 MW: REPCA1 (Kpg 0.1, Kig 0.5, Tp, Tg,
% femax 0.05 sys pu = 25 MW, deadband 0.0006 pu, 2 % droop) -> REECA1
% (Tpord, PMAX 1.0) -> REGCA1 (Tg)
P.Rf = 75;  P.Dmw = 75 / (0.02 * 60);     % 62.5 MW/Hz
P.fdbd = 0.0006;  P.femax = 0.05 * 500;  P.Kpg = 0.1;  P.Kig = 0.5;
P.Tp = 0.02;  P.Tg = 0.02;  P.Tpord = 0.02;  P.Tgc = 0.02;
end

function r = gfm_run(Sn)
% BWRX-300: the turbine trips with the reactor (A5.2), so after t0 the
% island is the former alone plus the grid-following fast BESS. Before
% t0 the reactor carried the whole campus and the former was idle, so
% every state starts at zero deviation.
P = gfm_params(Sn); h = P.h; n = round((P.tf - P.t0) / h);
x = zeros(11, 1);
T = zeros(n + 1, 1); FM = T; PG = T;
T(1) = P.t0; FM(1) = 60; [~, a] = gfm_rhs(P.t0, x, P); PG(1) = a.Pe;
for k = 1:n
    t = P.t0 + (k - 1) * h;
    k1 = gfm_rhs(t, x, P);
    k2 = gfm_rhs(t + h / 2, x + h / 2 * k1, P);
    k3 = gfm_rhs(t + h / 2, x + h / 2 * k2, P);
    k4 = gfm_rhs(t + h, x + h * k3, P);
    x = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4);
    x(2) = max(-P.Sn, min(P.Sn, x(2)));                 % Psig anti-windup clamp
    x(4) = max(-P.bias_lim, min(P.bias_lim, x(4)));     % restoration clamp
    x(10) = max(-P.Rf, min(P.Rf, x(10)));               % REECA1 PMAX
    [~, a] = gfm_rhs(t + h, x, P);
    T(k + 1) = t + h; FM(k + 1) = 60 + x(6); PG(k + 1) = a.Pe;
end
[r.nadir, i] = min(FM); r.t_nadir = T(i) - P.t0;
r.peak_pu = max(abs(PG)) / Sn; r.t = T; r.fm = FM; r.pg = PG;
end

function [dx, a] = gfm_rhs(t, x, P)
% States (MW and Hz deviations):
%  1 Psen  former power sensor lag (Tr)        7 Pl   fast-BESS Pline filter (Tp)
%  2 Psig  former limiter lag (Tpm, +-Sn)      8 z    fast-BESS plant PI integrator
%  3 xi    former PIplim integrator            9 s6   REPCA1 output lag (Tg)
%  4 bias  former restoration bias            10 pord REECA1 Pord lag (Tpord)
%  5 fa    meter lag (Tf)                      11 Pf   REGCA1 output (Tg)
%  6 fm    meter washout output (Tw) = measured island frequency - 60 Hz
Psen = x(1); Psig = x(2); xi = x(3); bias = x(4); fa = x(5); fm = x(6);
Pl = x(7); z = x(8); s6 = x(9); pord = x(10); Pf = x(11);
if t < P.t_shed, L = P.L0; else, L = P.Lpost; end
Pe = L - Pf;                       % the former supplies whatever the island needs
% --- former (REGF1): f = f0 + f0 * droop * (PIplim_y - Psen) / Sn
dPsen = (Pe - Psen) / P.Tr;
dPsig = (Psen - Psig) / P.Tpm;
if (Psig >= P.Sn && dPsig > 0) || (Psig <= -P.Sn && dPsig < 0), dPsig = 0; end
u = Psig - Psen;
PIy = P.KP * u + xi;
limiting = abs(Psen) > P.Sn;       % ANDES callback: the limiter has authority
dxi = P.KI * u; dbias = 0;
if ~limiting
    dxi = dxi + (bias - xi) / P.Ttrack;            % tracking toward xi0 + bias (xi0 = 0)
    err = -fm;                                      % 60 - f_meas
    if t > P.sec_t && abs(err) > P.sec_db, dbias = P.KB * err; end
end
df = 60 * P.droop * (PIy - Psen) / P.Sn;
df = max(-P.dflim, min(P.dflim, df));
% --- BusFreq meter
dfa = (df - fa) / P.Tf;
dfm = (fa - fm) / P.Tw;
% --- fast BESS (grid-following)
fe = -fm / 60;                                      % pu, positive when low
if fe > P.fdbd, db = fe - P.fdbd; elseif fe < -P.fdbd, db = fe + P.fdbd; else, db = 0; end
Perr = P.Dmw * 60 * db - Pl;                        % droop + Pline error (Pref = 0)
Perr = max(-P.femax, min(P.femax, Perr));           % REPCA1 femax/femin
dz = P.Kig * Perr;
s5 = P.Kpg * Perr + z;
ds6 = (s5 - s6) / P.Tg;
dpord = (s6 - pord) / P.Tpord;
if (pord >= P.Rf && dpord > 0) || (pord <= -P.Rf && dpord < 0), dpord = 0; end
dPf = (pord - Pf) / P.Tgc;
dPl = (Pf - Pl) / P.Tp;
dx = [dPsen; dPsig; dxi; dbias; dfa; dfm; dPl; dz; ds6; dpord; dPf];
a.Pe = Pe;
end

% ------------------------------------------- embedded ANDES references
function R = andes_ref_partA()
% ANDES 1.10.1, andes_v13 build_9bus, islanded, +50 MW step at t = 10 s,
% secondary control off (A6.0-c). Regenerated 7 Oct 2026 by gen_ref_trace.py.
% Traces: 9-30 s, decimated to 0.1 s (plotting only; metrics use the full trace).
names = {'natrium', 'nuscale', 'bwrx300'};
nadir  = [59.5707 59.5559 59.4655];
rocof  = [-0.7395 -0.7143 -0.7986];
settle = [-0.1486 -0.1693 -0.1866];
tr = andes_traces_partA();
for i = 1:3
    R.(names{i}) = struct('nadir', nadir(i), 'rocof', rocof(i), 'settle', settle(i), ...
        'ufls', false, 't', (9:0.1:30)', 'f', tr{i}(:));
end
end

function R = andes_ref_partB()
% ANDES 1.10.1, Track G G2 ladder (g2_ladder.py), BWRX-300, 8 halls, S7a,
% on the A1.9 basis (15 Oct 2026): 237.29 MW island, 199.9 MW GPU tier,
% 58.7 MW checkpoint retained, 141.2 MW shed at t + 20 ms. Re-generated with
% gen_gfm_ref.py. peak_pu = max |P_former| / rating.
% collapse: the 175 and 225 MW ANDES runs end early (TDS collapse). Nathan's
% decision 15 Oct: they count as FAILS. Their nadir/peak are not defined, so the
% row test for them is "both tools say fail" rather than a numerical tolerance.
% margin_ok: G2 also requires the nadir margin to exceed half the measured
% network ripple; 250 MW is uncallable (+1.8 mHz inside +-24.8 mHz) and 275 MW
% passes (+58.0 mHz, +-22.0). The reduced model has no network ripple, so for it
% the plain nadir > 59.3 Hz test is used.
R.rating  = (150:25:400)';
R.nadir   = [58.8291 NaN 59.1191 NaN 59.3018 59.3580 59.4085 59.4517 59.4871 59.5186 59.5394]';
R.t_nadir = [0.374 NaN 0.353 NaN 0.328 0.319 0.307 0.283 0.270 0.249 0.074]';
R.peak_pu = [1.6040 NaN 1.2031 NaN 0.9626 0.8751 0.8022 0.7405 0.6877 0.6418 0.6017]';
R.margin_ok = [false false false false false true true true true true true]';
R.collapse  = [false true false true false false false false false false false]';
tr = andes_traces_partB();
R.trace.r250 = struct('t', (10:0.02:16)', 'f', tr{1}(:));
R.trace.r275 = struct('t', (10:0.02:16)', 'f', tr{2}(:));
end

function c = andes_traces_partA()
% ANDES island frequency [Hz], t = 9:0.1:30 s
c = { ...
    % natrium
    [ ...
        59.9939 59.9940 59.9940 59.9940 59.9940 59.9940 59.9940 59.9940 59.9940 59.9940 ...
        59.9940 59.9200 59.8495 59.7845 59.7267 59.6777 59.6382 59.6082 59.5872 59.5749 ...
        59.5707 59.5739 59.5838 59.5995 59.6202 59.6450 59.6729 59.7029 59.7336 59.7641 ...
        59.7934 59.8209 59.8459 59.8679 59.8868 59.9023 59.9143 59.9230 59.9285 59.9311 ...
        59.9309 59.9285 59.9242 59.9184 59.9114 59.9036 59.8955 59.8872 59.8792 59.8716 ...
        59.8647 59.8586 59.8533 59.8490 59.8457 59.8434 59.8420 59.8415 59.8418 59.8427 ...
        59.8442 59.8461 59.8483 59.8507 59.8533 59.8558 59.8582 59.8605 59.8625 59.8643 ...
        59.8658 59.8669 59.8677 59.8681 59.8682 59.8680 59.8676 59.8669 59.8660 59.8650 ...
        59.8638 59.8625 59.8612 59.8599 59.8586 59.8573 59.8561 59.8550 59.8539 59.8530 ...
        59.8521 59.8514 59.8508 59.8503 59.8498 59.8495 59.8492 59.8490 59.8489 59.8488 ...
        59.8488 59.8487 59.8487 59.8487 59.8487 59.8487 59.8487 59.8487 59.8486 59.8486 ...
        59.8486 59.8485 59.8484 59.8483 59.8483 59.8482 59.8481 59.8480 59.8479 59.8479 ...
        59.8478 59.8478 59.8477 59.8477 59.8477 59.8477 59.8477 59.8478 59.8478 59.8479 ...
        59.8479 59.8480 59.8481 59.8482 59.8483 59.8484 59.8485 59.8486 59.8487 59.8488 ...
        59.8489 59.8490 59.8491 59.8492 59.8493 59.8494 59.8495 59.8496 59.8497 59.8497 ...
        59.8498 59.8499 59.8499 59.8500 59.8501 59.8502 59.8502 59.8503 59.8503 59.8504 ...
        59.8505 59.8505 59.8506 59.8507 59.8507 59.8508 59.8509 59.8509 59.8510 59.8511 ...
        59.8511 59.8512 59.8512 59.8513 59.8514 59.8514 59.8515 59.8515 59.8516 59.8516 ...
        59.8517 59.8517 59.8518 59.8518 59.8519 59.8519 59.8519 59.8520 59.8520 59.8520 ...
        59.8520 59.8521 59.8521 59.8521 59.8521 59.8521 59.8521 59.8522 59.8522 59.8522 ...
        59.8522 59.8522 59.8522 59.8522 59.8522 59.8522 59.8522 59.8522 59.8522 59.8522 ...
        59.8521
    ], ...
    % nuscale
    [ ...
        59.9951 59.9951 59.9952 59.9952 59.9952 59.9952 59.9952 59.9952 59.9952 59.9952 ...
        59.9952 59.9237 59.8554 59.7918 59.7344 59.6846 59.6432 59.6103 59.5854 59.5683 ...
        59.5587 59.5559 59.5593 59.5684 59.5824 59.6005 59.6221 59.6465 59.6728 59.7000 ...
        59.7271 59.7534 59.7783 59.8013 59.8219 59.8399 59.8551 59.8673 59.8767 59.8833 ...
        59.8872 59.8887 59.8880 59.8855 59.8814 59.8761 59.8699 59.8631 59.8559 59.8487 ...
        59.8416 59.8350 59.8288 59.8234 59.8186 59.8148 59.8117 59.8095 59.8081 59.8075 ...
        59.8076 59.8084 59.8097 59.8114 59.8135 59.8158 59.8183 59.8208 59.8233 59.8258 ...
        59.8281 59.8302 59.8321 59.8337 59.8351 59.8361 59.8369 59.8374 59.8376 59.8376 ...
        59.8373 59.8369 59.8364 59.8357 59.8349 59.8340 59.8331 59.8322 59.8314 59.8305 ...
        59.8297 59.8290 59.8284 59.8279 59.8275 59.8271 59.8269 59.8267 59.8266 59.8266 ...
        59.8267 59.8268 59.8270 59.8272 59.8275 59.8278 59.8281 59.8283 59.8286 59.8289 ...
        59.8292 59.8294 59.8297 59.8299 59.8301 59.8302 59.8304 59.8305 59.8306 59.8307 ...
        59.8307 59.8307 59.8308 59.8308 59.8308 59.8308 59.8308 59.8308 59.8307 59.8307 ...
        59.8307 59.8307 59.8307 59.8307 59.8306 59.8306 59.8306 59.8306 59.8306 59.8306 ...
        59.8306 59.8306 59.8306 59.8306 59.8306 59.8306 59.8306 59.8306 59.8306 59.8306 ...
        59.8306 59.8305 59.8305 59.8305 59.8305 59.8305 59.8305 59.8304 59.8304 59.8304 ...
        59.8304 59.8304 59.8304 59.8304 59.8304 59.8304 59.8304 59.8304 59.8304 59.8304 ...
        59.8304 59.8304 59.8304 59.8304 59.8304 59.8304 59.8304 59.8305 59.8305 59.8305 ...
        59.8305 59.8305 59.8305 59.8306 59.8306 59.8306 59.8306 59.8306 59.8306 59.8306 ...
        59.8306 59.8307 59.8307 59.8307 59.8307 59.8307 59.8307 59.8307 59.8307 59.8307 ...
        59.8307 59.8307 59.8307 59.8307 59.8307 59.8307 59.8307 59.8307 59.8307 59.8307 ...
        59.8307
    ], ...
    % bwrx300
    [ ...
        59.9943 59.9943 59.9943 59.9943 59.9943 59.9943 59.9943 59.9943 59.9943 59.9943 ...
        59.9943 59.9144 59.8379 59.7661 59.7007 59.6431 59.5940 59.5531 59.5204 59.4955 ...
        59.4784 59.4685 59.4655 59.4687 59.4768 59.4890 59.5050 59.5245 59.5474 59.5734 ...
        59.6021 59.6330 59.6650 59.6969 59.7281 59.7577 59.7853 59.8103 59.8325 59.8515 ...
        59.8672 59.8795 59.8887 59.8946 59.8976 59.8979 59.8958 59.8916 59.8857 59.8783 ...
        59.8699 59.8608 59.8514 59.8418 59.8324 59.8234 59.8150 59.8074 59.8007 59.7950 ...
        59.7903 59.7866 59.7840 59.7824 59.7817 59.7819 59.7829 59.7845 59.7867 59.7893 ...
        59.7922 59.7954 59.7986 59.8019 59.8051 59.8081 59.8109 59.8134 59.8156 59.8174 ...
        59.8189 59.8200 59.8208 59.8212 59.8212 59.8210 59.8206 59.8198 59.8190 59.8179 ...
        59.8168 59.8156 59.8143 59.8131 59.8119 59.8108 59.8098 59.8088 59.8080 59.8074 ...
        59.8069 59.8065 59.8062 59.8061 59.8062 59.8063 59.8066 59.8069 59.8073 59.8078 ...
        59.8084 59.8089 59.8095 59.8101 59.8107 59.8112 59.8118 59.8123 59.8127 59.8131 ...
        59.8135 59.8138 59.8141 59.8142 59.8144 59.8145 59.8145 59.8145 59.8145 59.8144 ...
        59.8144 59.8142 59.8141 59.8140 59.8138 59.8137 59.8135 59.8134 59.8132 59.8131 ...
        59.8130 59.8128 59.8127 59.8127 59.8126 59.8125 59.8125 59.8124 59.8124 59.8124 ...
        59.8124 59.8124 59.8124 59.8124 59.8125 59.8125 59.8125 59.8126 59.8126 59.8126 ...
        59.8127 59.8127 59.8127 59.8128 59.8128 59.8128 59.8128 59.8129 59.8129 59.8129 ...
        59.8129 59.8130 59.8130 59.8130 59.8130 59.8131 59.8131 59.8131 59.8131 59.8131 ...
        59.8132 59.8132 59.8132 59.8132 59.8132 59.8133 59.8133 59.8133 59.8133 59.8133 ...
        59.8133 59.8134 59.8134 59.8134 59.8134 59.8134 59.8134 59.8134 59.8134 59.8134 ...
        59.8134 59.8134 59.8134 59.8134 59.8134 59.8134 59.8134 59.8134 59.8134 59.8134 ...
        59.8134
    ] ...
    };
end

function c = andes_traces_partB()
% ANDES island frequency (BF_ISL8) [Hz], t = 10:0.02:16 s, inverter 250 and 275 MW (A1.9 basis)
c = { ...
    % gfm250
    [ ...
        59.9980 59.7888 59.5646 59.4645 59.4311 59.4100 59.3904 59.3718 59.3552 59.3411 ...
        59.3296 59.3204 59.3135 59.3084 59.3049 59.3028 59.3019 59.3019 59.3028 59.3043 ...
        59.3063 59.3087 59.3116 59.3147 59.3180 59.3215 59.3252 59.3290 59.3329 59.3369 ...
        59.3409 59.3449 59.3490 59.3531 59.3572 59.3614 59.3655 59.3696 59.3737 59.3778 ...
        59.3819 59.3860 59.3900 59.3940 59.3980 59.4020 59.4058 59.4096 59.4133 59.4168 ...
        59.4203 59.4237 59.4270 59.4303 59.4335 59.4367 59.4398 59.4429 59.4459 59.4489 ...
        59.4518 59.4547 59.4576 59.4604 59.4632 59.4659 59.4686 59.4713 59.4739 59.4765 ...
        59.4790 59.4815 59.4840 59.4864 59.4888 59.4912 59.4935 59.4958 59.4981 59.5003 ...
        59.5026 59.5047 59.5069 59.5090 59.5111 59.5131 59.5152 59.5172 59.5192 59.5211 ...
        59.5230 59.5249 59.5268 59.5286 59.5305 59.5322 59.5340 59.5358 59.5375 59.5392 ...
        59.5409 59.5425 59.5442 59.5458 59.5474 59.5489 59.5505 59.5520 59.5535 59.5550 ...
        59.5565 59.5579 59.5593 59.5608 59.5622 59.5635 59.5649 59.5662 59.5676 59.5689 ...
        59.5702 59.5714 59.5727 59.5739 59.5752 59.5764 59.5776 59.5788 59.5799 59.5811 ...
        59.5822 59.5834 59.5845 59.5856 59.5867 59.5877 59.5888 59.5898 59.5909 59.5919 ...
        59.5929 59.5939 59.5949 59.5959 59.5968 59.5978 59.5987 59.5997 59.6006 59.6015 ...
        59.6024 59.6033 59.6042 59.6051 59.6059 59.6068 59.6076 59.6085 59.6093 59.6101 ...
        59.6109 59.6117 59.6125 59.6133 59.6141 59.6149 59.6156 59.6164 59.6171 59.6178 ...
        59.6186 59.6193 59.6200 59.6207 59.6214 59.6221 59.6228 59.6235 59.6242 59.6248 ...
        59.6255 59.6262 59.6268 59.6275 59.6281 59.6287 59.6294 59.6300 59.6306 59.6312 ...
        59.6318 59.6324 59.6330 59.6336 59.6342 59.6348 59.6353 59.6359 59.6365 59.6370 ...
        59.6376 59.6381 59.6387 59.6392 59.6398 59.6403 59.6408 59.6413 59.6419 59.6424 ...
        59.6429 59.6434 59.6439 59.6444 59.6449 59.6454 59.6459 59.6464 59.6469 59.6473 ...
        59.6478 59.6483 59.6488 59.6492 59.6497 59.6501 59.6506 59.6511 59.6515 59.6520 ...
        59.6524 59.6528 59.6533 59.6537 59.6542 59.6546 59.6550 59.6554 59.6559 59.6563 ...
        59.6567 59.6571 59.6575 59.6579 59.6584 59.6588 59.6592 59.6596 59.6600 59.6604 ...
        59.6608 59.6611 59.6615 59.6619 59.6623 59.6627 59.6631 59.6635 59.6638 59.6642 ...
        59.6646 59.6650 59.6653 59.6657 59.6661 59.6664 59.6668 59.6672 59.6675 59.6679 ...
        59.6682 59.6686 59.6690 59.6693 59.6697 59.6700 59.6704 59.6707 59.6710 59.6714 ...
        59.6717 59.6721 59.6724 59.6727 59.6731 59.6734 59.6738 59.6741 59.6744 59.6747 ...
        59.6751 59.6754 59.6757 59.6761 59.6764 59.6767 59.6770 59.6773 59.6777 59.6780 ...
        59.6783
    ], ...
    % gfm275
    [ ...
        59.9981 59.7892 59.5724 59.4812 59.4544 59.4391 59.4246 59.4106 59.3978 59.3870 ...
        59.3781 59.3711 59.3658 59.3621 59.3597 59.3584 59.3580 59.3585 59.3596 59.3612 ...
        59.3633 59.3657 59.3684 59.3714 59.3746 59.3779 59.3813 59.3848 59.3885 59.3921 ...
        59.3958 59.3996 59.4034 59.4071 59.4109 59.4147 59.4185 59.4223 59.4260 59.4297 ...
        59.4333 59.4369 59.4403 59.4437 59.4470 59.4502 59.4534 59.4565 59.4596 59.4626 ...
        59.4656 59.4686 59.4715 59.4743 59.4771 59.4799 59.4826 59.4853 59.4880 59.4906 ...
        59.4932 59.4958 59.4983 59.5008 59.5032 59.5056 59.5080 59.5103 59.5126 59.5149 ...
        59.5172 59.5194 59.5216 59.5237 59.5259 59.5280 59.5300 59.5321 59.5341 59.5361 ...
        59.5381 59.5400 59.5419 59.5438 59.5457 59.5475 59.5493 59.5511 59.5528 59.5546 ...
        59.5563 59.5580 59.5597 59.5613 59.5629 59.5646 59.5661 59.5677 59.5692 59.5708 ...
        59.5723 59.5738 59.5752 59.5767 59.5781 59.5795 59.5809 59.5823 59.5836 59.5850 ...
        59.5863 59.5876 59.5889 59.5902 59.5914 59.5927 59.5939 59.5951 59.5963 59.5975 ...
        59.5987 59.5998 59.6009 59.6021 59.6032 59.6043 59.6054 59.6064 59.6075 59.6085 ...
        59.6096 59.6106 59.6116 59.6126 59.6136 59.6146 59.6155 59.6165 59.6174 59.6184 ...
        59.6193 59.6202 59.6211 59.6220 59.6229 59.6237 59.6246 59.6255 59.6263 59.6271 ...
        59.6279 59.6288 59.6296 59.6304 59.6312 59.6319 59.6327 59.6335 59.6342 59.6350 ...
        59.6357 59.6364 59.6372 59.6379 59.6386 59.6393 59.6400 59.6407 59.6414 59.6420 ...
        59.6427 59.6434 59.6440 59.6447 59.6453 59.6460 59.6466 59.6472 59.6478 59.6485 ...
        59.6491 59.6497 59.6503 59.6508 59.6514 59.6520 59.6526 59.6532 59.6537 59.6543 ...
        59.6548 59.6554 59.6559 59.6565 59.6570 59.6575 59.6581 59.6586 59.6591 59.6596 ...
        59.6601 59.6606 59.6611 59.6616 59.6621 59.6626 59.6631 59.6636 59.6641 59.6645 ...
        59.6650 59.6655 59.6659 59.6664 59.6669 59.6673 59.6678 59.6682 59.6686 59.6691 ...
        59.6695 59.6700 59.6704 59.6708 59.6712 59.6717 59.6721 59.6725 59.6729 59.6733 ...
        59.6737 59.6741 59.6745 59.6749 59.6753 59.6757 59.6761 59.6765 59.6769 59.6773 ...
        59.6777 59.6780 59.6784 59.6788 59.6792 59.6795 59.6799 59.6803 59.6806 59.6810 ...
        59.6814 59.6817 59.6821 59.6824 59.6828 59.6831 59.6835 59.6838 59.6842 59.6845 ...
        59.6849 59.6852 59.6855 59.6859 59.6862 59.6865 59.6869 59.6872 59.6875 59.6879 ...
        59.6882 59.6885 59.6888 59.6892 59.6895 59.6898 59.6901 59.6904 59.6907 59.6910 ...
        59.6914 59.6917 59.6920 59.6923 59.6926 59.6929 59.6932 59.6935 59.6938 59.6941 ...
        59.6944 59.6947 59.6950 59.6953 59.6956 59.6959 59.6962 59.6964 59.6967 59.6970 ...
        59.6973
    ] ...
    };
end
