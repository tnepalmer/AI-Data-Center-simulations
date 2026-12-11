function C = t22_case_ladder(P, smr, halls, ratings)
%T22_CASE_LADDER  The Track G S7a inverter-ladder case, one column per rating.
%
%   Mirrors g2_ladder.build: campus scaled by K = halls / 8; the largest unit
%   trips at t = 10 s; the direct transfer trip sheds at t + 20 ms; the
%   grid-forming inverter (rating = each entry of RATINGS, MW; 0 = none) and the
%   75 MW grid-following fast battery are the storage.  An above-rating campus
%   has the former carry the excess before the trip (decision G-7).

s = P.smr.(smr);
K = halls / P.HALLS_BASE;
ld = P.LOAD_S7;
L = K * (ld.gpu_mw + ld.cool_mw + ld.net_mw + ld.bop_mw);
gpu = K * ld.gpu_mw;
rated = s.rated_mw;
excess = max(0, L - rated);
gen = L - excess;

% the shed (g2_ladder._shed_mw)
if s.unit_trips
    shed = max(0, gpu - P.CKPT_8H * K);                       % checkpoint basis
else
    shed = min(max(L - s.post_scram_frac * rated, 0), gpu);   % A4-c-3 deficit
end

N = numel(ratings);
C = t22_case_blank(P, N);
C.label = sprintf('%s_%d', smr, halls);
C.smr = smr;  C.halls = halls;  C.ratings = ratings(:)';
C.L0 = L * ones(1, N);
C.gpu0 = gpu * ones(1, N);
C.X_GPU = P.L_GPU_X_8H / K;
C.t0 = P.T_ISLAND_B;  C.tf = P.T_END_B;  C.t_island = P.T_ISLAND_B;
C.loads = K * [ld.gpu_mw, ld.cool_mw, ld.net_mw, ld.bop_mw];   % tiers, MW
C.Kh = K;
C.ev_t = P.T_EVENT + P.T_SHED;                  % one load event: the shed
C.ev_dL = -shed * ones(1, N);
C.ev_dgpu = -shed * ones(1, N);
C.shed_mw = shed;  C.load_mw = L;  C.excess_mw = excess;

% reactor machines: survivor S (stays) and tripping T (leaves at t0)
trip_share = s.trip_share;
C.S = t22_machine(P, smr, s, 1 - trip_share, gen, N);
C.T = t22_machine(P, smr, s, trip_share, gen, N);
C.t_trip = P.T_EVENT;
C.sec_on = P.ANDES_H_LADDER > 0;                % D1 loop runs in the ladder (g2_ladder.run)
C.sec_t_start = P.SEC_T_START;

% grid-forming inverter
C.F.on = ratings(:)' > 0;
C.F.Sn = max(ratings(:)', 1e-6);
C.F.P0 = excess * C.F.on;
C.F.K = P.BASE ./ (P.GFM.xf * P.BASE ./ C.F.Sn + P.GFM.tie_x + P.L_ESS_X);
C.F.K(~C.F.on) = 0;
C.F.t_restore = P.T_EVENT + P.GFM.sec_tstart;
% above-rating campus with no inverter: nothing can carry the excess (g2_ladder raises)
C.F.infeasible = excess > 0 & ~C.F.on;

% grid-following storage: the fast battery only (bess_dynamic=False in G2)
C.ST = t22_storage(P, P.FAST, N);
end

% ------------------------------------------------------------------------
function C = t22_case_blank(P, N)
C.N = N;
C.h = 2.5e-4;
C.S = []; C.T = []; C.F = struct('on', false(1, N));
C.ST = [];
C.sec_on = false; C.sec_t_start = Inf; C.t_trip = Inf;
end
