% RUN_SFR_VALIDATION
%
% Team 22 -- Small Modular Reactor Utilization in AI Data Center Microgrids
% Track E validation anchor #3: independent MATLAB reproduction of the
% ANDES v12 islanded frequency response.
%
% CASE.  The islanded microgrid (grid opened at t = 1 s) carrying the
% LOAD_S7 campus load of 250 MW is hit with a +50 MW load step at
% t = 10 s.  Storage droop resources are in service.  No SCRAM, no
% relay action -- this is the cleanest case in which the machine
% inertia, the governor and the storage droop are the only actors, so
% any disagreement points at exactly one of those three.
%
% WHAT THIS ADDS OVER THE EXISTING ANCHORS.  The v12 closed-form (SFR)
% anchor predicts only two numbers: the initial ROCOF and the settling
% frequency.  It says nothing about the NADIR, because the nadir depends
% on the governor lag dynamics, not on steady-state droop.  The nadir is
% the quantity every S7 / UFLS conclusion in this project turns on.  This
% model computes the full trajectory, so it checks the dynamics the
% closed form cannot reach.
%
% PASS CRITERIA (declared BEFORE running -- see README):
%     nadir      within +-0.100 Hz of ANDES
%     ROCOF      within +-10 %  of ANDES
%     settle     within +-0.050 Hz of ANDES
%     UFLS S1    identical trip / no-trip decision (59.3 Hz, 100 ms)
%
% Runs unmodified in MATLAB (no toolboxes) and in GNU Octave.

clear; clc;

SMRS      = {'natrium', 'nuscale', 'bwrx300'};
REF_DIR   = 'andes_ref';
T_SETTLE  = 38.0;
UFLS_PICKUP = 59.3;      % Hz,  andes_v12.UFLS_STAGES stage S1
UFLS_DELAY  = 0.100;     % s

TOL_NADIR  = 0.100;      % Hz
TOL_ROCOF  = 10.0;       % percent
TOL_SETTLE = 0.050;      % Hz

fprintf('\n');
fprintf('================================================================\n');
fprintf(' MATLAB validation anchor -- islanded +50 MW step, LOAD_S7\n');
fprintf(' Reference: ANDES 1.10.1, andes_v12.py (9-bus, full network)\n');
fprintf('================================================================\n\n');

results = struct([]);
traces  = struct([]);

for iS = 1:numel(SMRS)
    name = SMRS{iS};

    % -------- build and initialise --------------------------------
    p = smr_params(name);
    [x0, p] = sfr_init(p);

    % -------- integrate in two segments ---------------------------
    % The load step at t_step is a discontinuity in the right-hand side.
    % Integrating straight through it lets the solver take a step that
    % straddles the jump and then silently accept an interpolated,
    % physically wrong slope.  Splitting the integration at t_step and
    % restarting from the final state is the correct treatment and is
    % what a reviewer will look for.
    % Octave's ode15s (IDA) is less forgiving than MATLAB's on the
    % non-smooth deadband/limiter terms; 1e-7 / 1e-9 with a bounded step
    % converges in both and is far tighter than the 1/240 s fixed step
    % ANDES uses, so solver error is not a candidate explanation for any
    % disagreement found below.
    opts = odeset('RelTol', 1e-7, 'AbsTol', 1e-9, 'MaxStep', 0.02);

    p_pre = p;  p_pre.step_on = false;
    p_post = p; p_post.step_on = true;

    [t1, X1] = ode15s(@(t, x) sfr_rhs(t, x, p_pre), [0, p.t_step], x0, opts);
    x_mid = X1(end, :)';
    [t2, X2] = ode15s(@(t, x) sfr_rhs(t, x, p_post), [p.t_step, p.t_end], ...
                      x_mid, opts);

    t = [t1(1:end-1); t2];
    X = [X1(1:end-1, :); X2];
    f = p.f0 * (1 + X(:, 1));

    % Pre-step segment must hold the equilibrium exactly.  If it drifts,
    % the initialisation is wrong and nothing downstream is trustworthy.
    drift_mhz = 1000 * max(abs(p.f0 * (1 + X1(:, 1)) - p.f0));
    if drift_mhz > 1e-6
        warning('run_sfr_validation:drift', ...
                '%s: pre-step frequency drift %.3g mHz (expected ~0).', ...
                name, drift_mhz);
    end

    % -------- storage / limit diagnostics -------------------------
    P_sto = zeros(size(t));
    at_vmax = false;
    for k = 1:numel(t)
        pk = p;  pk.step_on = (t(k) >= p.t_step);
        [~, a] = sfr_rhs(t(k), X(k, :)', pk);
        P_sto(k) = a.P_sto_mw;
        at_vmax = at_vmax || a.at_vmax;
    end

    % -------- metrics ---------------------------------------------
    mM = sfr_metrics(t, f, p.t_step, T_SETTLE);

    % -------- ANDES reference -------------------------------------
    ref_file = fullfile(REF_DIR, sprintf('andes_%s_sfr50.csv', name));
    A  = load_trace(ref_file);
    ta = A(:, 1);  fa = A(:, 2);
    mA = sfr_metrics(ta, fa, p.t_step, T_SETTLE);

    % -------- closed form (anchor #2, for context) ----------------
    dP_pu    = p.step_mw / p.Sn_m;
    rocof_cf = -dP_pu / p.M * p.f0;
    K = p.Sn_m / (p.R * p.f0) + p.D * p.Sn_m / p.f0 + p.Dt * p.Sn_m / p.f0;
    K_sto = 0;
    for i = 1:p.n_sto
        K_sto = K_sto + p.sto(i, 2) * p.sto(i, 1) / p.f0;
    end
    K = K + K_sto;
    settle_cf = -(p.step_mw + K_sto * p.fdbd * p.f0) / K;   % deadband-corrected

    % -------- UFLS decision ---------------------------------------
    ufls_M = ufls_trips(t,  f,  UFLS_PICKUP, UFLS_DELAY);
    ufls_A = ufls_trips(ta, fa, UFLS_PICKUP, UFLS_DELAY);

    % -------- errors and verdict ----------------------------------
    e_nadir  = mM.nadir_hz  - mA.nadir_hz;
    e_rocof  = 100 * (mM.rocof_hz_s - mA.rocof_hz_s) / abs(mA.rocof_hz_s);
    e_settle = mM.settle_hz - mA.settle_hz;

    pass = abs(e_nadir)  <= TOL_NADIR  && ...
           abs(e_rocof)  <= TOL_ROCOF  && ...
           abs(e_settle) <= TOL_SETTLE && ...
           (ufls_M == ufls_A);

    % -------- report ----------------------------------------------
    fprintf('%s\n', p.label);
    fprintf('  H = %.1f s,  Sn_m = %.1f MVA,  R = %.3f,  T3 = %.1f s\n', ...
            p.H, p.Sn_m, p.R, p.T3);
    fprintf('  %-14s %12s %12s %12s %10s\n', ...
            'metric', 'MATLAB', 'ANDES', 'closed form', 'error');
    fprintf('  %-14s %12.4f %12.4f %12s %9.4f\n', 'nadir [Hz]', ...
            mM.nadir_hz, mA.nadir_hz, '--', e_nadir);
    fprintf('  %-14s %12.4f %12.4f %12s %9s\n', 't_nadir [s]', ...
            mM.t_nadir_s, mA.t_nadir_s, '--', '--');
    fprintf('  %-14s %12.4f %12.4f %12.4f %8.1f%%\n', 'ROCOF [Hz/s]', ...
            mM.rocof_hz_s, mA.rocof_hz_s, rocof_cf, e_rocof);
    fprintf('  %-14s %12.4f %12.4f %12.4f %9.4f\n', 'settle [Hz]', ...
            mM.settle_hz, mA.settle_hz, settle_cf, e_settle);
    fprintf('  %-14s %12s %12s\n', 'UFLS S1', bool_str(ufls_M), bool_str(ufls_A));
    fprintf('  peak storage: %.1f MW   turbine at VMAX: %s\n', ...
            max(P_sto), bool_str(at_vmax));
    if pass
        fprintf('  VERDICT: PASS -- within all declared tolerances\n\n');
    else
        fprintf('  VERDICT: FAIL -- outside declared tolerance\n\n');
    end

    r.smr = name;  r.label = p.label;
    r.nadir_matlab = mM.nadir_hz;   r.nadir_andes = mA.nadir_hz;
    r.tnadir_matlab = mM.t_nadir_s; r.tnadir_andes = mA.t_nadir_s;
    r.rocof_matlab = mM.rocof_hz_s; r.rocof_andes = mA.rocof_hz_s;
    r.rocof_cf = rocof_cf;
    r.settle_matlab = mM.settle_hz; r.settle_andes = mA.settle_hz;
    r.settle_cf = settle_cf;
    r.err_nadir = e_nadir; r.err_rocof_pct = e_rocof; r.err_settle = e_settle;
    r.ufls_matlab = ufls_M; r.ufls_andes = ufls_A;
    r.peak_storage_mw = max(P_sto);
    r.pass = pass;
    if isempty(results), results = r; else, results(end+1) = r; end %#ok<SAGROW>

    tr.smr = name; tr.t = t; tr.f = f; tr.ta = ta; tr.fa = fa;
    tr.label = p.label;
    if isempty(traces), traces = tr; else, traces(end+1) = tr; end %#ok<SAGROW>
end

n_pass = sum([results.pass]);
fprintf('----------------------------------------------------------------\n');
fprintf(' %d of %d cases PASS\n', n_pass, numel(results));
fprintf('----------------------------------------------------------------\n\n');

write_results_csv('matlab_anchor_results.csv', results);
fprintf('wrote matlab_anchor_results.csv\n');

% Export the overlay on the ANDES time grid so the comparison figure can
% be rebuilt in any tool without re-running either simulator.
for i = 1:numel(traces)
    tr = traces(i);
    fi = interp1(tr.t, tr.f, tr.ta, 'linear');
    fn = sprintf('matlab_anchor_traces_%s.csv', tr.smr);
    fid = fopen(fn, 'w');
    fprintf(fid, 't_s,f_andes_hz,f_matlab_hz,residual_hz\n');
    for k = 1:numel(tr.ta)
        if isfinite(fi(k))
            fprintf(fid, '%.6f,%.6f,%.6f,%.6f\n', ...
                    tr.ta(k), tr.fa(k), fi(k), fi(k) - tr.fa(k));
        end
    end
    fclose(fid);
    fprintf('wrote %s\n', fn);
end

make_plot(traces, results);
