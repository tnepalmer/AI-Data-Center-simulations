function [ok, rows] = t22_check_inputs(P, inp)
%T22_CHECK_INPUTS  Compare the hand transcription (t22_params) with the model inputs
%   that gen_matlab_refs.py exported from the live ANDES model.
%   ROWS is a cell array {name, matlab value, ANDES value, match}.
c = inp.consts;
rows = cell(0, 4);
rows = add(rows, 'BASE_MVA', P.BASE, c.BASE_MVA);
rows = add(rows, 'FN', P.FN, c.FN);
rows = add(rows, 'MACHINE_PF', P.MACHINE_PF, c.MACHINE_PF);
rows = add(rows, 'GENROU D', P.GENROU_D, c.GENROU_D);
rows = add(rows, 'GENROU xd1', P.xd1, c.GENROU_xd1);
rows = add(rows, 'TGOV1N Dt', P.TGOV_Dt, c.TGOV_Dt);
rows = add(rows, 'TGOV1N VMIN', P.TGOV_VMIN, c.TGOV_VMIN);
rows = add(rows, 'FAST_BESS_RATED_MW', P.FAST.rated, c.FAST_BESS_RATED_MW);
rows = add(rows, 'FAST_BESS_DROOP', P.FAST.droop_ddn, c.FAST_BESS_DROOP);
rows = add(rows, 'SLOW_BESS_RATED_MW', P.SLOW.rated, c.SLOW_BESS_RATED_MW);
rows = add(rows, 'SLOW_BESS_DROOP', P.SLOW.droop_ddn, c.SLOW_BESS_DROOP);
rows = add(rows, 'BESS_IMAX_FAST', P.FAST.imax, c.BESS_IMAX_FAST);
rows = add(rows, 'BESS_IMAX_SLOW', P.SLOW.imax, c.BESS_IMAX_SLOW);
rows = add(rows, 'F_DEADBAND_PU', P.FDBD, c.F_DEADBAND_PU);
rows = add(rows, 'REPCA1 Kpg', P.Kpg, c.REPCA1_Kpg);
rows = add(rows, 'REPCA1 Kig', P.Kig, c.REPCA1_Kig);
rows = add(rows, 'REPCA1 femax', P.femax, c.REPCA1_femax);
rows = add(rows, 'REPCA1 Tp', P.Tp, c.REPCA1_Tp);
rows = add(rows, 'REPCA1 Tg', P.Tg, c.REPCA1_Tg);
rows = add(rows, 'REECA1 Tpord', P.Tpord, c.REECA1_Tpord);
rows = add(rows, 'REGCA1 Tg', P.Tgc, c.REGCA1_Tg);
rows = add(rows, 'BusFreq Tf', P.BF_Tf, c.BUSFREQ_Tf);
rows = add(rows, 'BusFreq Tw', P.BF_Tw, c.BUSFREQ_Tw);
rows = add(rows, 'R_REACTOR_HEADROOM', double(P.HEADROOM_ON), double(c.R_REACTOR_HEADROOM));
rows = add(rows, 'R_NO_PFR (must be off)', 0, double(c.R_NO_PFR));
rows = add(rows, 'FAST_VALVE_BAND_FRAC', P.FAST_VALVE_BAND, c.FAST_VALVE_BAND_FRAC);
rows = add(rows, 'HEADROOM_STEP_S', P.HEADROOM_STEP_S, c.HEADROOM_STEP_S);
for nm = {'nuscale', 'bwrx300', 'natrium'}
    rows = add(rows, ['REACTOR_RAMP_PCT_MIN ' nm{1}], P.RAMP_PCT_MIN.(nm{1}), c.REACTOR_RAMP_PCT_MIN.(nm{1}));
end
rows = add(rows, 'SEC_ENABLED (ladder)', 1, double(c.SEC_ENABLED));
rows = add(rows, 'SEC_KI_STEP', P.SEC_KI_STEP, c.SEC_KI_STEP);
rows = add(rows, 'SEC_DB_HZ', P.SEC_DB_HZ, c.SEC_DB_HZ);
rows = add(rows, 'SEC_CLAMP_PU', P.SEC_CLAMP, c.SEC_CLAMP_PU);
rows = add(rows, 'SEC_T_START_S', P.SEC_T_START, c.SEC_T_START_S);
rows = add(rows, 'ladder TSTEP', P.ANDES_H_LADDER, c.LADDER_TSTEP);
rows = add(rows, 'ladder TF', P.T_END_B, c.LADDER_TF);
g = P.GFM;
rows = add(rows, 'GFM xf', g.xf, c.GFM_XF);  rows = add(rows, 'GFM tie x', g.tie_x, c.GFM_TIE_X);
rows = add(rows, 'REGF1 Tr', g.Tr, c.GFM_TR);  rows = add(rows, 'REGF1 Tpm', g.Tpm, c.GFM_TPM);
rows = add(rows, 'REGF1 KPplim', g.KP, c.GFM_KP);  rows = add(rows, 'REGF1 KIplim', g.KI, c.GFM_KI);
rows = add(rows, 'DROOP_DEV', g.droop, c.GFM_DROOP_DEV);  rows = add(rows, 'DW_LIM_HZ', g.dflim, c.GFM_DW_LIM_HZ);
rows = add(rows, 'ILIM_PU', g.Ilim, c.GFM_ILIM_PU);  rows = add(rows, 'T_TRACK_S', g.Ttrack, c.GFM_T_TRACK_S);
rows = add(rows, 'former SEC_KI', g.sec_ki, c.GFM_SEC_KI);  rows = add(rows, 'former SEC_DB_HZ', g.sec_db, c.GFM_SEC_DB_HZ);
rows = add(rows, 'former SEC_T_START', g.sec_tstart, c.GFM_SEC_T_START);  rows = add(rows, 'former SEC_CLAMP', g.sec_clamp, c.GFM_SEC_CLAMP);
rows = add(rows, 'CKPT_8H', P.CKPT_8H, c.CKPT_8H);
rows = add(rows, 'T_SHED (s)', P.T_SHED, c.T_SHED_MS / 1000);
rows = add(rows, 'UFLS pickup', P.PICKUP, c.PICKUP);
for nm = {'gpu_mw', 'cool_mw', 'net_mw', 'bop_mw'}
    rows = add(rows, ['LOAD_S7 ' nm{1}], P.LOAD_S7.(nm{1}), c.LOAD_S7.(nm{1}));
end
rows = add(rows, 'L_ESS x', P.L_ESS_X, c.L_ESS_X);
rows = add(rows, 'L_GPU x (8 halls)', P.L_GPU_X_8H, c.L_GPU_X_8H);
for nm = {'nuscale', 'bwrx300', 'natrium'}
    a = inp.smr.(nm{1});  s = P.smr.(nm{1});
    rows = add(rows, [nm{1} ' rated_mw'], s.rated_mw, a.rated_mw);
    rows = add(rows, [nm{1} ' H'], s.H, a.H);  rows = add(rows, [nm{1} ' R'], s.R, a.R);
    rows = add(rows, [nm{1} ' T1'], s.T1, a.T1);  rows = add(rows, [nm{1} ' T2'], s.T2, a.T2);  rows = add(rows, [nm{1} ' T3'], s.T3, a.T3);
    rows = add(rows, [nm{1} ' post_scram_frac'], s.post_scram_frac, a.post_scram_frac);
    trips = ~a.turbine_survives_scram || ~a.scram_is_electrical_event;
    rows = add(rows, [nm{1} ' unit trips at S7a'], double(s.unit_trips), double(trips));
    m = a.machines;                      % {{'SMR', share}, {'M4', share}} as decoded
    if iscell(m), last = m{end}; else, last = m(end, :); end
    if iscell(last), share = last{2}; else, share = str2double(last{2}); end
    if numel(m) == 1, tshare = 1.0; else, tshare = share; end
    rows = add(rows, [nm{1} ' tripping share'], s.trip_share, tshare);
    gsu = max(P.GSU_MVA_PER_MW * s.rated_mw, P.GSU_MVA_MIN);
    rows = add(rows, [nm{1} ' L_SMR x'], sqrt(P.GSU_VK^2 - P.GSU_VKR^2) / 100 * P.BASE / gsu, a.upstream.L_SMR(2));
    rows = add(rows, [nm{1} ' L_MV x'], sqrt(P.MAIN_VK^2 - P.MAIN_VKR^2) / 100 * P.BASE / P.MAIN_MVA, a.upstream.L_MV(2));
end
ok = all(cell2mat(rows(:, 4)));
end

function rows = add(rows, name, mv, av)
mt = abs(mv - av) <= 1e-6 * max(1, abs(av));
rows(end + 1, :) = {name, mv, av, mt};
end
