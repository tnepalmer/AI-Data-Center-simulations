function R = t22_simulate(C, P)
%T22_SIMULATE  Single-island reduced model, fixed-step RK4, one column per case.
%
%   Sources on the island:
%     S  surviving reactor machine   (swing + TGOV1N, R-3 headroom limit, D1 loop)
%     T  tripping reactor machine    (leaves the bus at C.t_trip)
%     F  grid-forming inverter       (REGF1 droop + power-limit PI, c2_1_former
%                                     anti-windup tracking and restoration)
%     ST grid-following storage      (REPCA1 -> REECA1 -> REGCA1), droop on meter
%   Network: each voltage source (S, T, F) connects to the MV junction through its
%   own reactance (K = BASE / X, MW per rad); loads are constant power; the
%   frequency the relays and the storage see is a BusFreq meter (lag Tf, washout
%   Tw) on the GPU bus angle, which sits behind L_GPU.  Lossless, V = 1 pu.
%
%   Events (the trip, the shed or step, the restoration start, the headroom
%   staircase) are applied BETWEEN integration segments, never by a time test
%   inside the right-hand side, so the solver never steps across a discontinuity.

N = C.N;  h = C.h;
nst = size(C.ST.rated, 1);
nx = 16 + 5 * nst;

% ---- equilibrium at t0 ------------------------------------------------
x = zeros(nx, N);
x(3, :) = C.S.P0 ./ C.S.Sn;  x(4, :) = (1 - C.S.T2 ./ C.S.T3) .* x(3, :);
x(8, :) = C.T.P0 ./ C.T.Sn;  x(9, :) = (1 - C.T.T2 ./ C.T.T3) .* x(8, :);
x(2, :) = C.S.P0 ./ max(C.S.K, eps);
x(7, :) = C.T.P0 ./ max(C.T.K, eps);
x(10, :) = C.F.P0;  x(11, :) = C.F.P0;  x(12, :) = C.F.P0;
x(14, :) = C.F.P0 ./ max(C.F.K, eps);
theta8 = -C.X_GPU * C.gpu0 / P.BASE;
x(15, :) = theta8;  x(16, :) = theta8;
xi0 = C.F.P0;

% ---- segment boundaries -------------------------------------------------
stair = P.HEADROOM_STEP_S * (ceil(C.t0 / P.HEADROOM_STEP_S):floor(C.tf / P.HEADROOM_STEP_S));
bnd = unique(round([C.t0, C.t_island, C.ev_t, C.t_trip, C.F.t_restore, C.sec_t_start, stair, C.tf] / h) * h);
bnd = bnd(bnd >= C.t0 - 1e-9 & bnd <= C.tf + 1e-9);

seg = segparams(C, P, C.t0 - 1e-6, xi0);    % the instant before the first event
d0 = rhs(x, seg, C, P);
d0(:, ~seg.has_source) = 0;
if max(abs(d0(:))) > 1e-8
    error('t22_simulate:init', 'initial state is not an equilibrium (max |dx| = %g)', max(abs(d0(:))));
end

nT = round((C.tf - C.t0) / h) + 1;
T = C.t0 + (0:nT - 1)' * h;
F = nan(nT, N); PF = zeros(nT, N); PM = zeros(nT, N); PST = zeros(nT, N);
[F(1, :), PF(1, :), PM(1, :), PST(1, :)] = outputs(x, seg, C, P);
k = 1;
for b = 1:numel(bnd) - 1
    seg = segparams(C, P, bnd(b), xi0);
    ns = round((bnd(b + 1) - bnd(b)) / h);
    for j = 1:ns
        k1 = rhs(x, seg, C, P);
        k2 = rhs(x + h / 2 * k1, seg, C, P);
        k3 = rhs(x + h / 2 * k2, seg, C, P);
        k4 = rhs(x + h * k3, seg, C, P);
        x = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4);
        x = clamps(x, seg, C, P);
        k = k + 1;
        [F(k, :), PF(k, :), PM(k, :), PST(k, :)] = outputs(x, seg, C, P);
    end
end
F(:, ~seg.has_source) = NaN;
R.t = T; R.f = F; R.p_former = PF; R.pm_machine = PM; R.p_storage = PST;
R.collapse = ~seg.has_source;     % no voltage source left on the island
end

% =========================================================================
function seg = segparams(C, P, t, xi0)
seg.t = t;
seg.tripped = t >= C.t_trip - 1e-9;
on = t >= C.ev_t - 1e-9;
seg.L = C.L0 + sum(C.ev_dL(on, :), 1);
seg.gpu = C.gpu0 + sum(C.ev_dgpu(on, :), 1);
tk = P.HEADROOM_STEP_S * floor((t + 1e-9) / P.HEADROOM_STEP_S);
seg.vmaxS = min(C.S.r_m, C.S.p0hr * 1.005 + (C.S.band + C.S.ramp * tk) .* C.S.r_m) ./ C.S.Sn;
seg.vmaxT = min(C.T.r_m, C.T.p0hr * 1.005 + (C.T.band + C.T.ramp * tk) .* C.T.r_m) ./ C.T.Sn;
seg.onT = C.T.on & ~seg.tripped;
seg.sec = C.sec_on && t >= C.sec_t_start - 1e-9;
seg.restore = t > C.F.t_restore - 1e-9 + 0 * t;
seg.xi0 = xi0;
seg.has_source = (C.S.on | seg.onT | C.F.on) & ~C.F.infeasible;
seg.losses = t >= C.t_island - 1e-9;        % before the tie opens the grid supplies them
% load-side branch losses that do not depend on the sources (cooling, network, BOP)
rr = [P.R_LOAD_8H.cool, P.R_LOAD_8H.net, P.R_LOAD_8H.bop] / C.Kh;
qp = [P.LOAD_QP.cool, P.LOAD_QP.net, P.LOAD_QP.bop];
Pl = C.loads(2:4);
seg.loss_fixed = seg.losses * sum(rr .* Pl.^2 .* (1 + qp.^2)) / P.BASE;
seg.r_gpu = P.R_LOAD_8H.gpu / C.Kh;
end

% =========================================================================
function [dJ, PeS, PeT, PeF, Pfast, ymeas] = network(x, seg, C, P)
nst = size(C.ST.rated, 1);
Pf = x(16 + 5 * (1:nst), :);                    % storage outputs (rows)
Pst = sum(Pf, 1);
KS = C.S.K .* C.S.on;  KT = C.T.K .* seg.onT;  KF = C.F.K .* C.F.on;
Ks = max(KS + KT + KF, eps);
Pfast = Pf(end, :);                              % the fast battery is the last row (bus 8)
% demand at the MV junction: loads + load-side losses - storage (lossless if before islanding)
D = seg.L - Pst;
if seg.losses
    D = D + seg.loss_fixed + (seg.r_gpu * ((seg.gpu - Pfast).^2 + (P.LOAD_QP.gpu * C.gpu0).^2) ...
        + P.R_TIE * Pfast.^2) / P.BASE;
end
dJ = (KS .* x(2, :) + KT .* x(7, :) + KF .* x(14, :) - D) ./ Ks;
if seg.losses                                    % source-branch losses: one fixed-point pass
    PeS = KS .* (x(2, :) - dJ);  PeT = KT .* (x(7, :) - dJ);  PeF = KF .* (x(14, :) - dJ);
    D = D + (C.S.r .* PeS.^2 + C.T.r .* PeT.^2 + (P.R_ESS + P.R_TIE) * PeF.^2) / P.BASE;
    dJ = (KS .* x(2, :) + KT .* x(7, :) + KF .* x(14, :) - D) ./ Ks;
end
PeS = KS .* (x(2, :) - dJ);  PeT = KT .* (x(7, :) - dJ);  PeF = KF .* (x(14, :) - dJ);
ymeas = (x(15, :) - x(16, :)) / P.BF_Tw;         % washout output, rad/s
end

function dx = rhs(x, seg, C, P)
nst = size(C.ST.rated, 1);
dx = zeros(size(x));
[dJ, PeS, PeT, PeF, Pfast, y] = network(x, seg, C, P);
w0 = 2 * pi * P.FN;
fdev_hz = y / (2 * pi);                          % measured frequency - 60 Hz

% --- reactor machines (machine-base pu) ---
err = (x(1, :) .* C.S.on + x(6, :) .* seg.onT) ./ max(C.S.on + seg.onT, 1);
[dx(1:4, :), ~] = machine(x(1:4, :), x(5, :), PeS, C.S, seg.vmaxS, w0);
[dx(6:9, :), ~] = machine(x(6:9, :), x(5, :), PeT, C.T, seg.vmaxT, w0);
dx(6:9, ~seg.onT) = 0;
dx(1:4, ~C.S.on) = 0;
if seg.sec                                       % D1 secondary loop (per-step gain -> per s)
    db = P.SEC_DB_HZ / P.FN;
    dsec = -(P.SEC_KI_STEP / P.ANDES_H_LADDER) * err .* (abs(err) > db);
    dx(5, :) = dsec .* (C.S.on | seg.onT);
end

% --- grid-forming inverter (MW, Hz) ---
g = P.GFM;  Sn = C.F.Sn;
Psen = x(10, :); Psig = x(11, :); xi = x(12, :); bias = x(13, :);
dPsen = (PeF - Psen) / g.Tr;
dPsig = (Psen - Psig) / g.Tpm;
dPsig((Psig >= Sn & dPsig > 0) | (Psig <= -Sn & dPsig < 0)) = 0;
u = Psig - Psen;
PIy = g.KP * u + xi;
limiting = abs(Psen) > Sn;
dxi = g.KI * u + (~limiting) .* (seg.xi0 + bias - xi) / g.Ttrack;
dbias = zeros(1, C.N);
if seg.restore
    e = -fdev_hz;
    dbias = (~limiting) .* (abs(e) > g.sec_db) .* (g.sec_ki * P.BASE) .* e;
end
df = P.FN * g.droop * (PIy - Psen) ./ Sn;
df = max(-g.dflim, min(g.dflim, df));
on = C.F.on;
dx(10, :) = dPsen .* on; dx(11, :) = dPsig .* on; dx(12, :) = dxi .* on;
dx(13, :) = dbias .* on; dx(14, :) = 2 * pi * df .* on;

% --- BusFreq meter on the GPU bus angle ---
theta8 = dJ - C.X_GPU * (seg.gpu - Pfast) / P.BASE;
dx(15, :) = (theta8 - x(15, :)) / P.BF_Tf;
dx(16, :) = y;

% --- grid-following storage ---
fe = -fdev_hz / P.FN;                            % pu, positive when low
dbd = sign(fe) .* max(abs(fe) - P.FDBD, 0);
for j = 1:nst
    r = 16 + 5 * (j - 1);
    Pl = x(r + 1, :); z = x(r + 2, :); s6 = x(r + 3, :); pord = x(r + 4, :); Pf = x(r + 5, :);
    Perr = C.ST.ddn(j, :) .* dbd - Pl;
    Perr = max(-C.ST.femax(j, :), min(C.ST.femax(j, :), Perr));
    s5 = P.Kpg * Perr + z;
    dpord = (s6 - pord) / P.Tpord;
    pm = C.ST.pmax(j, :);
    dpord((pord >= pm & dpord > 0) | (pord <= -pm & dpord < 0)) = 0;
    dx(r + 1, :) = (Pf - Pl) / P.Tp;
    dx(r + 2, :) = P.Kig * Perr;
    dx(r + 3, :) = (s5 - s6) / P.Tg;
    dx(r + 4, :) = dpord;
    dx(r + 5, :) = (pord - Pf) / P.Tgc;
end
dx(:, ~seg.has_source) = 0;
end

function [d, Pm] = machine(xm, secI, PeMW, m, vmax, w0)
dw = xm(1, :); xg = xm(3, :); xll = xm(4, :);
k = m.T2 ./ m.T3;
wd = dw - secI;                                  % omega - wref
Pm = k .* xg + xll - m.Dt .* wd;
pref0 = m.P0 ./ m.Sn;
pd = pref0 - wd ./ m.R;
dxg = (pd - xg) ./ m.T1;
vmin = m.vmin_mw ./ m.Sn;
dxg((xg >= vmax & dxg > 0) | (xg <= vmin & dxg < 0)) = 0;
d = [(Pm - PeMW ./ m.Sn - m.D .* dw) ./ m.M; w0 * dw; dxg; ((1 - k) .* xg - xll) ./ m.T3];
end

function x = clamps(x, seg, C, P)
x(3, :) = min(max(x(3, :), C.S.vmin_mw ./ C.S.Sn), seg.vmaxS);
x(8, :) = min(max(x(8, :), C.T.vmin_mw ./ C.T.Sn), seg.vmaxT);
x(5, :) = max(-P.SEC_CLAMP, min(P.SEC_CLAMP, x(5, :)));
x(11, :) = max(-C.F.Sn, min(C.F.Sn, x(11, :)));
x(13, :) = max(-P.GFM.sec_clamp * P.BASE, min(P.GFM.sec_clamp * P.BASE, x(13, :)));
nst = size(C.ST.rated, 1);
for j = 1:nst
    r = 16 + 5 * (j - 1) + 4;
    x(r, :) = max(-C.ST.pmax(j, :), min(C.ST.pmax(j, :), x(r, :)));
end
end

function [f, pf, pm, pst] = outputs(x, seg, C, P)
[~, ~, ~, PeF, ~, y] = network(x, seg, C, P);
f = P.FN + y / (2 * pi);
pf = PeF .* C.F.on;
k = C.S.T2 ./ C.S.T3;
pm = (k .* x(3, :) + x(4, :) - C.S.Dt .* (x(1, :) - x(5, :))) .* C.S.Sn .* C.S.on;
nst = size(C.ST.rated, 1);
pst = sum(x(16 + 5 * (1:nst), :), 1);
end
