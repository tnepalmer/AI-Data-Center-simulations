function P = t22_params()
%T22_PARAMS  Every model input, transcribed by hand from the v13 Python code.
%
%   Nothing here is fitted to ANDES output.  Each value names the place it was
%   read from.  At run time t22_check_inputs compares this transcription with
%   the 'inputs' block that gen_matlab_refs.py exports from the live model, so
%   a parameter changed in andes_v13.py without this file being updated is
%   reported by name instead of silently producing a stale comparison.

% ---- system (andes_base_v13 / andes_v13) --------------------------------
P.BASE = 500;            % BASE_MVA
P.FN = 60;               % FN
P.MACHINE_PF = 0.90;     % andes_v13.MACHINE_PF: Sn = rated / 0.9
P.GENROU_D = 2.0;        % build_9bus GENROU D (machine base)
P.xd1 = 0.30;            % GENROU_DEFAULTS xd1, machine base (transient reactance)
P.TGOV_Dt = 0.02;        % build_9bus TGOV1N Dt
P.TGOV_VMIN = 0.02;      % build_9bus TGOV1N VMIN

% ---- reactors (andes_base_v13.SMR_PARAMS after the Track R switches) ----
%  unit_trips: the S7a sizing event leaves no machine of the plant on the bus
%  (g2_ladder._unit_trips).  BWRX-300: turbine trips with the reactor (A5.2).
%  Natrium: R-1, its worst single failure is the turbine-generator trip.
%  NuScale: R-2, one 77 MWe module machine trips, the 3-module machine stays.
P.smr.bwrx300 = struct('rated_mw', 300, 'H', 5.5, 'R', 0.050, 'T1', 0.5, 'T2', 2.0, ...
    'T3', 5.0, 'unit_trips', true,  'post_scram_frac', 0.00, 'trip_share', 1.0);
P.smr.natrium = struct('rated_mw', 500, 'H', 5.2, 'R', 0.045, 'T1', 0.5, 'T2', 2.0, ...
    'T3', 3.5, 'unit_trips', true,  'post_scram_frac', 1.00, 'trip_share', 1.0);
P.smr.nuscale = struct('rated_mw', 308, 'H', 6.0, 'R', 0.040, 'T1', 0.5, 'T2', 2.0, ...
    'T3', 4.0, 'unit_trips', false, 'post_scram_frac', 0.75, 'trip_share', 77 / 308);

% ---- R-3 reactor headroom inside the window (andes_base_v13) ------------
P.HEADROOM_ON = true;            % R_REACTOR_HEADROOM
P.FAST_VALVE_BAND = 0.10;        % FAST_VALVE_BAND_FRAC
P.RAMP_PCT_MIN = struct('nuscale', 5.0, 'bwrx300', 3.0, 'natrium', 10.0);
P.HEADROOM_STEP_S = 5.0;         % the ramp is a 5 s staircase of Alter events

% ---- upstream transformers (andes_v13 FP-1, upstream_z_pu) -------------
P.GSU_VK = 8.0;  P.GSU_VKR = 0.5;  P.GSU_MVA_PER_MW = 1.3;  P.GSU_MVA_MIN = 400;
P.MAIN_VK = 15.0; P.MAIN_VKR = 0.5; P.MAIN_MVA = 400;
P.L_ESS_X = 0.004;               % build_9bus LINES L_ESS
P.L_GPU_X_8H = 0.13307;          % build_9bus LINES L_GPU, divided by K (halls/8)
% branch resistances for the network losses (build_9bus LINES, system pu at 8 halls;
% the per-hall lines are divided by K) and the load reactive power (andes_v13.LOAD_QP)
P.R_LOAD_8H = struct('gpu', 0.01942, 'cool', 0.1961, 'net', 0.22891, 'bop', 9.197);
P.LOAD_QP = struct('gpu', 0.10, 'cool', 0.484, 'net', 0.143, 'bop', 0.292);
P.R_ESS = 0.001;  P.R_TIE = 0.0005;          % L_ESS; plant tie lines (former, fast battery)
P.T_ISLAND_B = 5.0;  P.T_ISLAND_A = 1.0;     % grid tie opens: the island picks up the losses

% ---- D1 secondary loop on the reactor governor (andes_v13) --------------
P.SEC_KI_STEP = 0.005;           % pu speed reference per pu error PER STEP
P.SEC_DB_HZ = 0.010;  P.SEC_CLAMP = 0.05;  P.SEC_T_START = 2.0;
P.ANDES_H_LADDER = 1 / 240;      % g2_ladder.TSTEP: converts the per-step gain to per second

% ---- grid-following storage (andes_v13 _add_storage_plant + ANDES defaults)
P.FAST = struct('rated', 75,  'droop_ddn', 50, 'imax', 1.5);   % FAST_BESS_*
P.SLOW = struct('rated', 150, 'droop_ddn', 50, 'imax', 1.2);   % SLOW_BESS_* (Part A only)
P.FDBD = 0.0006;                 % F_DEADBAND_PU
P.Kpg = 0.1;  P.Kig = 0.5;       % REPCA1 plant PI as set in _add_storage_plant
P.femax = 0.05;                  % REPCA1 default, system pu
P.Tp = 0.02;  P.Tg = 0.02;       % REPCA1 defaults (Pline filter, output lag)
P.Tpord = 0.02;                  % REECA1 Tpord
P.Tgc = 0.02;                    % REGCA1 Tg

% ---- BusFreq meter (ANDES defaults) -------------------------------------
P.BF_Tf = 0.02;  P.BF_Tw = 0.10;

% ---- grid-forming inverter (c1_regf1 + c2_1_former + g2_ladder.build) ---
P.GFM = struct( ...
    'xf', 0.20, ...        % c1_regf1.GFM_XF, device base
    'tie_x', 0.002, ...    % add_gfm_plant tie line
    'Tr', 0.005, 'Tpm', 0.025, 'KP', 5.0, 'KI', 30.0, ...  % ANDES REGF1 defaults
    'droop', 0.02, ...     % c2_1_former.DROOP_DEV
    'dflim', 3.0, ...      % DW_LIM_HZ
    'Ilim', 1.20, ...      % ILIM_PU (REGF1L current limit / verdict)
    'Ttrack', 2.0, ...     % T_TRACK_S
    'sec_ki', 0.02, 'sec_db', 0.036, 'sec_tstart', 1.0, 'sec_clamp', 1.0);

% ---- loads and the S7a ladder case (andes_base_v13.LOAD_S7, g2_ladder) --
P.LOAD_S7 = struct('gpu_mw', 199.9, 'cool_mw', 19.99, 'net_mw', 17.1, 'bop_mw', 0.3);
P.HALLS_BASE = 8;
P.CKPT_8H = 58.7;                % checkpoint floor retained, MW at 8 halls (A1.9)
P.T_SHED = 0.020;                % D-2 direct transfer trip, s after the trip
P.PICKUP = 59.3;                 % UFLS stage 1
P.T_EVENT = 10.0;  P.T_END_B = 25.0;
end
