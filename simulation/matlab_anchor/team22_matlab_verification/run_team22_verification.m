function res = run_team22_verification(varargin)
%RUN_TEAM22_VERIFICATION  Independent MATLAB check of the Team 22 ANDES results (v2).
%
%   Team 22 -- SMR + BESS microgrid for an AI data-center campus (Current V13).
%   Track E validation anchor, version 2 (Nov 2026).  Supersedes the single-file
%   team22_matlab_validation.m, whose embedded references pre-date the Final
%   Processes and Track R physics.
%
%   HOW TO RUN
%     In MATLAB, cd to this folder and type   run_team22_verification
%     Base MATLAB R2016b or newer, no toolboxes.  Also runs in GNU Octave 8.
%     Options (name/value):
%       'Ladders'   'all' (default) or a cell array such as {'bwrx300_8','nuscale_8'}
%       'Figures'   true (default) / false
%       'Step'      RK4 step, s (default 1e-3)
%       'ExpectedFingerprint'  physics fingerprint of the model you mean to
%                   verify.  Default: asked of Python if this folder sits in
%                   Current V13/matlab_anchor/ (v13_full_pipeline.physics_fingerprint);
%                   otherwise not checked, and the report says so.
%     Output: printed report, results/team22_verification_results.csv, and
%     three figures saved as PNG in results/.
%
%   WHAT IS CHECKED
%   0  STALENESS GUARD.  andes_reference.json carries the physics fingerprint
%      it was generated on and the ANDES model inputs.  The run compares the
%      fingerprint with the live model's and compares every value transcribed in
%      t22_params.m with the exported inputs.  A mismatch is reported by name and
%      the overall verdict becomes STALE -- the comparison is not trusted.
%   A  +50 MW constant-power load step on the islanded 8-hall campus, all three
%      reactors (inertia, governor with the R-3 headroom limit, storage droop).
%   B  The 18 inverter ladders of record (Track G fp_ladders): reactor trip
%      (S7a) at every reactor x 6-11 halls, grid-forming inverter stepped across
%      each ladder.  BWRX-300 and Natrium lose their only machine (A5.2, R-1);
%      NuScale loses one 77 MWe module and keeps a capped 3-module machine
%      sharing the island with the inverter (R-2, R-3, D1 loop).
%
%   WHY THIS IS INDEPENDENT
%   Different language, solver and model form: one island frequency, each
%   voltage source tied to the MV junction through its own reactance, constant
%   power loads, branch losses from the line resistances, written from the block
%   diagrams (GENROU swing, TGOV1N, REGF1 + c2_1_former controls, REPCA1 /
%   REECA1 / REGCA1, BusFreq).  No ANDES output is an input anywhere.
%
%   DELIBERATE SIMPLIFICATIONS (each is a reason the tools can differ)
%   - No voltage dynamics: V = 1 pu.  ANDES's rectifier loads fall away below
%     0.70 pu (FP-12) and its former is current-limited (REGF1L, FP-3); the
%     reduced model has neither, so it is pessimistic on badly undersized
%     rungs.  Those rungs (ANDES min voltage < 0.70 pu) are not scored on nadir.
%   - Classical machine (transient reactance) instead of GENROU's six states.
%   - No network ripple, so the reduced model cannot apply the G2 rule that a
%     nadir inside the measured ripple is uncallable.  See PASS CRITERIA.
%
%   PASS CRITERIA (declared 5 Nov 2026 after development runs on six rungs --
%   BWRX-300 8 halls 150/250/275/400, NuScale 8 halls 0/50/100/400 and one rung
%   each at 11 halls -- and BEFORE the full set of 18 ladders was run)
%   Part A (tolerances unchanged since Aug 2026): nadir +-0.100 Hz, ROCOF +-10 %,
%     settle +-0.050 Hz, identical UFLS stage-1 decision.  ROCOF is measured
%     the R-8 way (largest change over a sliding 500 ms window), on both traces.
%   Part B, gate:
%     1. the 59.3 Hz CROSSING rating is identical at all 18 points: the smallest
%        rung whose nadir is above 59.3 Hz with the former inside 1.2 pu, with
%        every rung above it also passing.  For ANDES a collapse or error is a
%        fail and the ripple rule is not applied (the reduced model has none);
%     2. the pass/fail verdict on that basis is identical on every rung.
%   Part B, reported (not a gate): nadir within +-25 mHz and peak inverter power
%     within +-5 % on every scored rung; rungs outside are listed by name.
%   The published minimum adds the ripple rule on top of the crossing.  Where the
%   two differ the report says so: that rung is a margin policy, not physics.

opt = struct('Ladders', 'all', 'Figures', true, 'Step', 1e-3, 'ExpectedFingerprint', '');
for k = 1:2:numel(varargin), opt.(varargin{k}) = varargin{k + 1}; end
here = fileparts(mfilename('fullpath'));
addpath(here);
outdir = fullfile(here, 'results');
if ~exist(outdir, 'dir'), mkdir(outdir); end
t_run = tic;

fprintf('\nTeam 22 MATLAB verification v2 -- %s on %s\n', datestr(now), version);
fprintf('==========================================================================\n');
ref = jsondecode(fileread(fullfile(here, 'andes_reference.json')));
P = t22_params();

%% ---------------- 0. staleness guard ----------------
fprintf('\n0  STALENESS GUARD\n');
fprintf('   reference: physics %s, ANDES %s, generated %s\n', ref.meta.physics_fp, ...
    ref.meta.andes, ref.meta.generated);
[live_fp, how] = t22_live_fingerprint(here, opt.ExpectedFingerprint);
if isempty(live_fp)
    fp_state = 'NOT CHECKED';
    fprintf('   live model fingerprint: unavailable (%s) -- staleness NOT checked\n', how);
elseif strcmp(live_fp, ref.meta.physics_fp)
    fp_state = 'CURRENT';
    fprintf('   live model fingerprint: %s (%s) -> reference is CURRENT\n', live_fp, how);
else
    fp_state = 'STALE';
    fprintf('   live model fingerprint: %s (%s) -> reference is STALE.\n', live_fp, how);
    fprintf('   Re-run gen_matlab_refs.py, then this script.  Results below are NOT a verification.\n');
end
[inputs_ok, irows] = t22_check_inputs(P, ref.inputs);
bad = irows(~cell2mat(irows(:, 4)), :);
fprintf('   model inputs: %d checked, %d differ from t22_params.m\n', size(irows, 1), size(bad, 1));
for i = 1:size(bad, 1)
    fprintf('     DIFFERS  %-28s MATLAB %-10.6g ANDES %-10.6g\n', bad{i, 1}, bad{i, 2}, bad{i, 3});
end

%% ---------------- A. load step ----------------
fprintf('\nA  ISLANDED +50 MW LOAD STEP (constant power)\n');
names = {'natrium', 'nuscale', 'bwrx300'};
CA = t22_case_partA(P, names);  CA.h = opt.Step;
RA = t22_simulate(CA, P);
resA = struct('case', {}, 'm', {}, 'a', {}, 'pass', {});
for i = 1:numel(names)
    a = ref.partA.(names{i});
    m = t22_metrics_A(RA.t, RA.f(:, i), 10.0, 38.0);
    ma = t22_metrics_A(a.t, a.f, 10.0, 38.0);  ufA = ma.ufls;   % same tests on the ANDES trace
    e_n = m.nadir - a.nadir;  e_r = 100 * (m.rocof - ma.rocof) / abs(ma.rocof);
    e_s = m.settle - a.settle;
    ok = abs(e_n) <= 0.100 && abs(e_r) <= 10 && abs(e_s) <= 0.050 && (m.ufls == ufA);
    fprintf('   %-8s nadir %8.4f vs %8.4f (%+6.1f mHz) | ROCOF %+7.4f vs %+7.4f (%+5.1f%%) | settle %+7.4f vs %+7.4f (%+5.1f mHz) | UFLS %d/%d -> %s\n', ...
        names{i}, m.nadir, a.nadir, 1000 * e_n, m.rocof, ma.rocof, e_r, m.settle, a.settle, ...
        1000 * e_s, m.ufls, ufA, pf(ok));
    fprintf('            (information: least-squares slope over the first 500 ms %+7.4f vs %+7.4f Hz/s)\n', m.rocof_fit, ma.rocof_fit);
    a.rocof_r8 = ma.rocof;
    resA(i) = struct('case', names{i}, 'm', m, 'a', a, 'pass', ok);
end
passA = all([resA.pass]);
fprintf('   PART A: %d of %d PASS\n', sum([resA.pass]), numel(resA));

%% ---------------- B. inverter ladders ----------------
fprintf('\nB  REACTOR TRIP (S7a), GRID-FORMING INVERTER LADDERS\n');
keys = fieldnames(ref.partB_ladders);
if ~ischar(opt.Ladders), keys = intersect(keys, opt.Ladders, 'stable'); end
order = {'bwrx300', 'natrium', 'nuscale'};
[~, ix] = sort(cellfun(@(k) find(strcmp(order, strtok(k, '_'))) * 100 + ...
    str2double(k(find(k == '_', 1, 'last') + 1:end)), keys));
keys = keys(ix);
rerun = struct();
if isfield(ref, 'partB_rerun'), rerun = ref.partB_rerun; end
resB = struct('key', {}, 'R', {}, 'nadM', {}, 'pkM', {}, 'okM', {}, 'A', {}, 'okA', {}, ...
    'crossM', {}, 'crossA', {}, 'pubA', {}, 'gate', {}, 'agree', {}, 'scored', {}, ...
    'en', {}, 'ep', {}, 'basis', {}, 'stored', {}, 'sim', {});
fprintf('   point        | crossing M / A | published | verdicts agree | nadir error, scored rungs (V >= 0.70 pu) | nadir error, every completed rung | peak err | gate\n');
for kk = 1:numel(keys)
    key = keys{kk};
    st = ref.partB_ladders.(key);
    A = st;  basis = 'stored';
    if isfield(rerun, key), A = rerun.(key); basis = 'rerun'; end
    R = A.mw(:)';
    C = t22_case_ladder(P, A.smr, A.halls, R);  C.h = opt.Step;
    S = t22_simulate(C, P);
    m = S.t >= 10.0;
    nadM = min(S.f(m, :), [], 1);
    pkM = max(abs(S.p_former(m, :)), [], 1) ./ max(R, 1e-9);  pkM(R == 0) = 0;
    okM = ~S.collapse & nadM > P.PICKUP & pkM <= P.GFM.Ilim;
    okM(isnan(nadM)) = false;
    out = cellstr(A.outcome(:))';
    done = ~ismember(out, {'collapse', 'error', 'power flow'}) & ~strncmp(out, 'stopped', 7);
    fo = cellstr(A.fails_on(:))';
    okA = done & (A.nadir(:)' > P.PICKUP) & ~contains_(fo, 'current');
    okA(isnan(A.nadir(:)')) = false;
    crossM = t22_min_rating(R, okM);  crossA = t22_min_rating(R, okA);
    pubA = A.minimum_mw;  if isempty(pubA), pubA = NaN; end
    agree = okM == okA;
    scored = done & ~isnan(A.nadir(:)') & (A.vmin(:)' >= 0.70);
    en = nadM - A.nadir(:)';
    ep = 100 * (pkM - A.peak_pu(:)') ./ A.peak_pu(:)';
    ep(~(R > 0 & scored & A.peak_pu(:)' > 0)) = NaN;
    gate = isequaln(crossM, crossA) && all(agree);
    ins = abs(en(scored)) <= 0.025;  inp = abs(ep(~isnan(ep))) <= 5;
    allc = done & ~isnan(A.nadir(:)') & ~isnan(nadM);
    fprintf('   %-12s | %5g / %-5g    | %5g     | %2d of %-2d      | %2d of %-2d within 25 mHz (max %5.1f) | all completed max %5.1f | %2d of %-2d | %s%s\n', ...
        key, crossM, crossA, pubA, sum(agree), numel(agree), sum(ins), numel(ins), ...
        1000 * max([0, abs(en(scored))]), 1000 * max([0, abs(en(allc))]), sum(inp), numel(inp), pf(gate), ...
        ternary(strcmp(basis, 'rerun'), '  (vs re-run)', ''));
    resB(kk) = struct('key', key, 'R', R, 'nadM', nadM, 'pkM', pkM, 'okM', okM, 'A', A, 'okA', okA, ...
        'crossM', crossM, 'crossA', crossA, 'pubA', pubA, 'gate', gate, 'agree', agree, ...
        'scored', scored, 'en', en, 'ep', ep, 'basis', basis, 'stored', st, 'sim', S);
end
passB = all([resB.gate]);

% details worth reading
fprintf('\n   Rungs outside +-25 mHz (scored):\n');
nout = 0;
for kk = 1:numel(resB)
    r = resB(kk);
    for j = find(r.scored & abs(r.en) > 0.025)
        fprintf('     %-12s %4g MW  MATLAB %.4f  ANDES %.4f  (%+.1f mHz)\n', r.key, r.R(j), ...
            r.nadM(j), r.A.nadir(j), 1000 * r.en(j));
        nout = nout + 1;
    end
end
if nout == 0, fprintf('     none\n'); end
fprintf('   Verdict disagreements:\n');
nd = 0;
for kk = 1:numel(resB)
    r = resB(kk);
    for j = find(~r.agree)
        fprintf('     %-12s %4g MW  MATLAB %s (%.4f Hz, %.3f pu)  ANDES %s (%s)\n', r.key, r.R(j), ...
            pf(r.okM(j)), r.nadM(j), r.pkM(j), pf(r.okA(j)), r.A.outcome{j});
        nd = nd + 1;
    end
end
if nd == 0, fprintf('     none\n'); end
fprintf('   Where the published minimum sits above the 59.3 Hz crossing (G2 ripple rule -- a margin policy):\n');
np = 0;
for kk = 1:numel(resB)
    r = resB(kk);
    if ~isequaln(r.pubA, r.crossA)
        fprintf('     %-12s crossing %g MW, published %g MW\n', r.key, r.crossA, r.pubA);
        np = np + 1;
    end
end
if np == 0, fprintf('     none\n'); end
fprintf('   Stored ladder of record vs re-run on the current code:\n');
nr = 0;
for kk = 1:numel(resB)
    r = resB(kk);
    if strcmp(r.basis, 'rerun')
        d = r.A.nadir(:)' - r.stored.nadir(:)';
        fprintf('     %-12s minimum stored %g / re-run %g MW; nadir drift up to %.1f mHz\n', r.key, ...
            r.stored.minimum_mw, r.A.minimum_mw, 1000 * max(abs(d(~isnan(d)))));
        nr = nr + 1;
    end
end
if nr == 0, fprintf('     none (no re-runs in the reference)\n'); end
fprintf('   PART B: %d of %d points pass the gate\n', sum([resB.gate]), numel(resB));

%% ---------------- summary ----------------
if strcmp(fp_state, 'STALE') || ~inputs_ok
    overall = 'STALE -- reference or transcription out of date; not a verification';
elseif passA && passB
    overall = 'PASS';
else
    overall = 'FAIL';
end
fprintf('\n==========================================================================\n');
fprintf(' OVERALL: %s   (Part A %s, Part B %s, reference %s, inputs %s)\n', overall, pf(passA), ...
    pf(passB), fp_state, ternary(inputs_ok, 'match', 'DIFFER'));
fprintf(' run time %.0f s\n', toc(t_run));
fprintf('==========================================================================\n');

t22_write_csv(fullfile(outdir, 'team22_verification_results.csv'), resA, resB, ref.meta, fp_state);
if opt.Figures
    try
        t22_figures(outdir, resA, RA, resB, ref);
    catch ME
        fprintf('Figures skipped: %s\n', ME.message);
    end
end
res = struct('overall', overall, 'A', resA, 'B', resB, 'fingerprint', fp_state, ...
    'inputs', {irows}, 'meta', ref.meta);
end

% ------------------------------------------------------------------------
function s = pf(ok)
if ok, s = 'PASS'; else, s = 'FAIL'; end
end
function s = ternary(c, a, b)
if c, s = a; else, s = b; end
end
function tf = contains_(c, pat)
tf = ~cellfun(@isempty, strfind(c, pat));
end
