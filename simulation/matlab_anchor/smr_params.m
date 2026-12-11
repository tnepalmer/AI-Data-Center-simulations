function p = smr_params(name)
%SMR_PARAMS  Parameter set for the Team 22 islanded SMR microgrid, SFR form.
%
%   p = SMR_PARAMS('natrium' | 'nuscale' | 'bwrx300')
%
%   Returns a struct of machine, governor, storage and system parameters
%   for the system-frequency-response (SFR) model in SFR_RHS.
%
%   Every value below is transcribed from the ANDES v12 model so that the
%   two tools are solving the SAME declared system with INDEPENDENT code:
%       machine + governor : andes_v10.SMR_PARAMS, andes_v12.build_9bus
%       storage droop      : andes_v12 REPCA1 block (SLOW/FAST/TES)
%       load               : andes_v10.LOAD_S7  (160 + 61 + 23 + 6 = 250 MW)
%
%   UNITS.  Machine quantities are per-unit on the MACHINE MVA base
%   (Sn_m = rated_mw / 0.90).  This is the v12 "FIX 3" convention and is
%   the single most common place to get a frequency study wrong -- v11 of
%   this project used Sn = 500 MVA (the system base) and overstated the
%   island inertia by roughly 1.5x.  Storage quantities are per-unit on
%   each DEVICE's own MVA base.  Loads are in MW.
%
%   Team 22 -- Small Modular Reactor Utilization in AI Data Center
%   Microgrids.  MATLAB validation anchor (Track E).

    name = lower(name);

    % ---------------------------------------------------------------
    % Machine + governor catalogue  (andes_v10.SMR_PARAMS)
    % ---------------------------------------------------------------
    switch name
        case 'natrium'
            p.label    = 'TerraPower Natrium 345+155 MWe [SFR+TES]';
            p.rated_mw = 345.0;   % gross electrical rating, MW
            p.H        = 5.2;     % inertia constant, s, on machine base
            p.R        = 0.045;   % governor droop, pu (4.5%)
            p.T3       = 3.5;     % turbine lag, s ("improved" design)
            p.has_tes  = true;    % thermal storage participates in droop
        case 'nuscale'
            p.label    = 'NuScale VOYGR 4x77 MWe [PWR]';
            p.rated_mw = 308.0;
            p.H        = 6.0;
            p.R        = 0.040;
            p.T3       = 4.0;
            p.has_tes  = false;
        case 'bwrx300'
            p.label    = 'GE Vernova BWRX-300 [BWR]';
            p.rated_mw = 300.0;
            p.H        = 5.5;
            p.R        = 0.050;
            p.T3       = 5.0;
            p.has_tes  = false;
        otherwise
            error('smr_params:unknownSMR', ...
                  'Unknown SMR "%s" (use natrium, nuscale or bwrx300).', name);
    end

    % TGOV1 parameters common to all three units
    p.T1 = 0.5;      % valve/actuator lag, s
    p.T2 = 2.0;      % turbine lead, s
    p.Dt = 0.02;     % turbine damping, pu on machine base
    p.D  = 2.0;      % machine + load damping, pu on machine base (GENROU D)

    % Derived machine quantities
    p.MACHINE_PF = 0.90;
    p.Sn_m = p.rated_mw / p.MACHINE_PF;   % machine MVA base
    p.M    = 2 * p.H;                     % ANDES GENROU M = 2H
    p.VMAX = p.rated_mw / p.Sn_m;         % = PF = 0.90 pu, turbine ceiling
    p.VMIN = 0.02;

    % ---------------------------------------------------------------
    % System
    % ---------------------------------------------------------------
    p.f0        = 60.0;    % nominal frequency, Hz
    p.BASE_MVA  = 500.0;   % system base (bookkeeping only in this model)

    % LOAD_S7 campus load, MW, islanded from t = 1 s
    p.load_mw   = 160.0 + 61.0 + 23.0 + 6.0;   % = 250 MW
    p.step_mw   = 50.0;    % disturbance magnitude
    p.t_step    = 10.0;    % disturbance instant, s
    p.t_end     = 40.0;    % simulation horizon, s
    p.step_on   = false;   % set true by the driver for the post-step segment

    % ---------------------------------------------------------------
    % Storage droop resources  (andes_v12 REGCA1 + REECA1 + REPCA1)
    %   ddn = 1/droop on the device base:  ddn = 50 -> 2% droop
    %   fdbd = +-0.0006 pu = +-0.036 Hz    (IEEE 1547 Cat III deadband)
    %
    % IMPORTANT -- the plant-level PI loop.  The frequency droop command in
    % REPCA1 is not applied to the converter directly: it is summed with
    % the plant power-feedback error and passed through a PI regulator
    % (Kpg, Kig) before it ever reaches REECA1/REGCA1.  With the v12 gains
    % the closed-loop plant response is roughly first order with
    %       tau ~ (1 + Kpg) / Kig = 1.1 / 0.5 = 2.2 s
    % which is TWO ORDERS OF MAGNITUDE slower than the 20 ms converter
    % current loop.  Omitting it (modelling the BESS as a fast lag on the
    % droop command) makes the nadir ~0.2 Hz too shallow -- see the
    % "Finding" section of README_MATLAB_ANCHOR.md.  It is the single most
    % consequential parameter in this whole comparison.
    % ---------------------------------------------------------------
    p.fdbd = 0.0006;       % frequency deadband, pu
    p.Kpg  = 0.1;          % REPCA1 plant P-loop proportional gain
    p.Kig  = 0.5;          % REPCA1 plant P-loop integral gain

    % [rated_MW, ddn, T_conv_s, ramp_pu_per_s]
    %   T_conv lumps REECA1 Tpord and REGCA1 Tg;  ramp = Inf is unlimited
    p.sto = [ 150.0, 50.0, 0.04, Inf ;    % slow BESS  (150 MW / 150 MWh)
               75.0, 50.0, 0.04, Inf ];   % fast BESS  ( 75 MW / 7.5 MWh)
    if p.has_tes
        p.sto = [p.sto ; 155.0, 25.0, 3.02, 0.10];   % TES via steam path
    end
    p.n_sto = size(p.sto, 1);

    % Converter power ceiling, pu of device nameplate.  The v12 REECA1
    % blocks carry a CURRENT limit (imax 1.2 / 1.5); this model applies the
    % more conservative nameplate POWER limit, which is the binding
    % constraint for a sustained droop response.  Neither limit is reached
    % in the +50 MW case (verified in run_sfr_validation).
    p.p_sto_max = 1.0;
end
