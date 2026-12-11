function C = t22_case_partA(P, names)
%T22_CASE_PARTA  Islanded +50 MW load step, one column per reactor in NAMES.
%
%   Mirrors gen_matlab_refs.part_a (the A6.0-c anchor case): 8-hall campus
%   (LOAD_S7, 237.29 MW) on the reactor alone, slow 150 MW + fast 75 MW
%   grid-following batteries, no grid-forming inverter, D1 secondary loop OFF,
%   +50 MW at the GPU bus at t = 10 s.  Each reactor is ONE machine here: NuScale's
%   two R-2 machines have identical per-unit parameters on one bus, so they move
%   together and are exactly one machine of the summed rating.
N = numel(names);
ld = P.LOAD_S7;
L = ld.gpu_mw + ld.cool_mw + ld.net_mw + ld.bop_mw;
C.N = N;  C.h = 2.5e-4;  C.label = 'partA';  C.names = names;
C.t0 = P.T_ISLAND_A;  C.tf = 40.0;  C.t_island = P.T_ISLAND_A;
C.loads = [ld.gpu_mw, ld.cool_mw, ld.net_mw, ld.bop_mw];  C.Kh = 1;
C.L0 = L * ones(1, N);  C.gpu0 = ld.gpu_mw * ones(1, N);
C.X_GPU = P.L_GPU_X_8H;
C.ev_t = 10.0;  C.ev_dL = 50 * ones(1, N);  C.ev_dgpu = 50 * ones(1, N);
flds = {};
for i = 1:N
    s = P.smr.(names{i});
    S(i) = t22_machine(P, names{i}, s, 1.0, L, 1);        %#ok<AGROW>
    Tm(i) = t22_machine(P, names{i}, s, 0.0, L, 1);       %#ok<AGROW>
end
C.S = catcols(S);  C.T = catcols(Tm);
C.t_trip = Inf;  C.sec_on = false;  C.sec_t_start = Inf;
C.F = struct('on', false(1, N), 'Sn', ones(1, N), 'P0', zeros(1, N), 'K', zeros(1, N), ...
    't_restore', Inf, 'infeasible', false(1, N));
a = t22_storage(P, P.SLOW, N);  b = t22_storage(P, P.FAST, N);
C.ST = struct('rated', [a.rated; b.rated], 'ddn', [a.ddn; b.ddn], ...
    'femax', [a.femax; b.femax], 'pmax', [a.pmax; b.pmax]);
end

function out = catcols(arr)
fn = fieldnames(arr(1));
for k = 1:numel(fn)
    out.(fn{k}) = [arr.(fn{k})];
end
end
