function [dx, aux] = sfr_rhs(t, x, p)
%SFR_RHS  State derivatives for the islanded SMR system-frequency response.
%
%   dx = SFR_RHS(T, X, P) returns the derivative vector for the reduced
%   system-frequency-response model of the Team 22 islanded microgrid.
%   [dx, aux] = SFR_RHS(...) additionally returns a struct of algebraic
%   quantities (Pm, Pe, storage MW) for post-processing.
%
%   STATE VECTOR   (n = p.n_sto storage devices)
%       x(1)          dw       speed deviation, pu         (df = 60*dw)
%       x(2)          xg       TGOV1 valve state, pu machine base
%       x(3)          xll      TGOV1 lead-lag state
%       x(3+i)        q_i      REPCA1 plant PI integrator, device base
%       x(3+n+i)      p_i      storage output i, pu device base
%
%   MODEL
%     Swing (ANDES GENROU convention, machine base):
%         M * d(dw)/dt = Pm - Pe - D*dw,          M = 2H
%
%     Governor (TGOV1, PSS/E-lineage block diagram):
%         u   = pref0 - dw/R
%         xg  = LAG(u, T1)  limited to [VMIN, VMAX]   (windup-limited)
%         y   = (T2/T3)*xg + xll,   d(xll)/dt = ((1-T2/T3)*xg - xll)/T3
%         Pm  = y - Dt*dw
%
%     Storage plant (REPCA1 Fflag=1 PLflag=1 -> REECA1 -> REGCA1), per
%     device, all quantities pu on that device's own MVA base:
%         ferr    = -dw                        (positive when f is low)
%         ferr_db = sign*max(|ferr| - fdbd, 0)
%         e       = ddn*ferr_db - p            (droop cmd minus plant fbk)
%         d(q)/dt = Kig * e                    (with anti-windup)
%         Pext    = Kpg*e + q
%         d(p)/dt = (Pext - p)/T_conv,  |d(p)/dt| <= ramp,  |p| <= p_sto_max
%
%     The PI loop is what sets the storage response time (~2.2 s here),
%     NOT the 20 ms converter lag.  See smr_params.m.
%
%   DELIBERATE SIMPLIFICATIONS relative to the ANDES v12 model.  These are
%   the model's assumptions and they are what make it an INDEPENDENT check
%   rather than a re-implementation:
%     1. No network.  A single frequency represents the island (classic SFR
%        reduction).  ANDES solves the full 9-bus algebraic network.
%     2. No exciter / voltage dynamics.  ANDES carries SEXS and GENROU
%        flux states; its loads are constant-impedance and therefore
%        voltage sensitive.  Here loads are constant power.
%     3. REECA1 Tpord and REGCA1 Tg are lumped into one T_conv, and the
%        converter current limit is replaced by a nameplate power limit.
%     4. No REPCA1 frequency measurement filter (Tfltr = 20 ms, small
%        against the 2.2 s plant loop).

    % ---- unpack ----------------------------------------------------
    dw  = x(1);
    xg  = x(2);
    xll = x(3);
    n   = p.n_sto;
    q    = x(4     : 3 + n);
    psto = x(4 + n : 3 + 2*n);

    % ---- governor --------------------------------------------------
    u = p.pref0 - dw / p.R;

    dxg = (u - xg) / p.T1;
    % Windup-limited integrator: hold the state at the limit when the
    % derivative would push it further out of range.
    if (xg >= p.VMAX && dxg > 0) || (xg <= p.VMIN && dxg < 0)
        dxg = 0;
    end

    k    = p.T2 / p.T3;
    y    = k * xg + xll;
    dxll = ((1 - k) * xg - xll) / p.T3;

    Pm = y - p.Dt * dw;          % pu on machine base

    % ---- storage plants --------------------------------------------
    ferr = -dw;                                       % pu, +ve when f low
    ferr_db = sign(ferr) * max(abs(ferr) - p.fdbd, 0);

    dq    = zeros(n, 1);
    dpsto = zeros(n, 1);
    P_sto_mw = 0;
    at_plim  = false;

    for i = 1:n
        rated = p.sto(i, 1);
        ddn   = p.sto(i, 2);
        tcv   = p.sto(i, 3);
        ramp  = p.sto(i, 4);

        e = ddn * ferr_db - psto(i);       % plant P-loop error
        dqi = p.Kig * e;

        Pext = p.Kpg * e + q(i);
        d = (Pext - psto(i)) / tcv;

        if isfinite(ramp)
            d = max(min(d, ramp), -ramp);             % |dP/dt| limit
        end

        % Nameplate power limit with integrator anti-windup: once the
        % device is pinned at its rating, stop charging the integrator in
        % the direction that pushes it further.
        if psto(i) >= p.p_sto_max && d > 0
            d = 0;  at_plim = true;
            if dqi > 0, dqi = 0; end
        elseif psto(i) <= -p.p_sto_max && d < 0
            d = 0;  at_plim = true;
            if dqi < 0, dqi = 0; end
        end

        dq(i)    = dqi;
        dpsto(i) = d;
        P_sto_mw = P_sto_mw + psto(i) * rated;
    end

    % ---- electrical power ------------------------------------------
    % The disturbance is applied by the CALLER switching p.step_on between
    % integration segments -- never by a time comparison inside the RHS.
    % A "t >= t_step" test here would make the right-hand side
    % discontinuous at the segment boundary, and the stiff solver fails
    % the error test trying to resolve a jump of zero width.
    P_load_mw = p.load_mw;
    if p.step_on
        P_load_mw = P_load_mw + p.step_mw;
    end
    Pe = (P_load_mw - P_sto_mw) / p.Sn_m;             % pu on machine base

    % ---- swing ------------------------------------------------------
    ddw = (Pm - Pe - p.D * dw) / p.M;

    dx = [ddw; dxg; dxll; dq; dpsto];

    if nargout > 1
        aux.Pm_pu     = Pm;
        aux.Pe_pu     = Pe;
        aux.Pm_mw     = Pm * p.Sn_m;
        aux.P_sto_mw  = P_sto_mw;
        aux.P_load_mw = P_load_mw;
        aux.f_hz      = p.f0 * (1 + dw);
        aux.at_vmax   = (xg >= p.VMAX - 1e-9);
        aux.at_plim   = at_plim;
    end
end
