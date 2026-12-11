function m = t22_machine(P, smr, s, share, gen_mw, N)
%T22_MACHINE  One reactor synchronous machine (GENROU + TGOV1N), SHARE of the plant.
%
%   Machine base Sn = rated * share / 0.9 (FIX 3).  Pre-event output gen_mw *
%   share.  R-3 headroom: the turbine's upper limit is the pre-event output plus
%   a fast-valving band, rising at the plant's ramp rate in 5 s steps, capped at
%   the rating (andes_v13._headroom_vmax), in MW here.
m.on = share > 0;
m.share = share;
m.Sn = max(s.rated_mw * share / P.MACHINE_PF, 1e-6);
m.M = 2 * s.H;  m.D = P.GENROU_D;
m.R = s.R;  m.T1 = s.T1;  m.T2 = s.T2;  m.T3 = s.T3;  m.Dt = P.TGOV_Dt;
m.P0 = gen_mw * share;
m.r_m = s.rated_mw * share;                         % MW
m.p0hr = min(gen_mw * share, m.r_m);
m.band = P.FAST_VALVE_BAND * P.HEADROOM_ON;
m.ramp = P.RAMP_PCT_MIN.(smr) / 100 / 60 * P.HEADROOM_ON;
m.vmin_mw = P.TGOV_VMIN * m.Sn;
% network: transient reactance + GSU + main transformer, to the MV junction
gsu = max(P.GSU_MVA_PER_MW * s.rated_mw, P.GSU_MVA_MIN);
x_smr = sqrt(P.GSU_VK^2 - P.GSU_VKR^2) / 100 * P.BASE / gsu;
x_mv = sqrt(P.MAIN_VK^2 - P.MAIN_VKR^2) / 100 * P.BASE / P.MAIN_MVA;
m.K = m.on * P.BASE / (P.xd1 * P.BASE / m.Sn + x_smr + x_mv);    % MW/rad
m.r = P.GSU_VKR / 100 * P.BASE / gsu + P.MAIN_VKR / 100 * P.BASE / P.MAIN_MVA;   % branch r, sys pu
fn = fieldnames(m);
for i = 1:numel(fn)                                  % one column per case
    if isscalar(m.(fn{i})), m.(fn{i}) = repmat(m.(fn{i}), 1, N); end
end
end
