function [x0, p] = sfr_init(p)
%SFR_INIT  Steady-state initial condition for the SFR model.
%
%   [X0, P] = SFR_INIT(P) returns the pre-disturbance equilibrium state
%   vector X0 and the parameter struct P with the governor reference
%   PREF0 filled in.
%
%   At equilibrium: dw = 0, all storage output = 0 (droop resources only
%   respond to deviation), so the machine carries the whole island load.
%
%       Pm0  = Pe0 = load_mw / Sn_m
%       The TGOV1 lead-lag has unity DC gain, so y = xg and therefore
%           xg0  = Pm0        (Dt*dw = 0 at equilibrium)
%           xll0 = (1 - T2/T3) * xg0
%           pref0 = xg0       (u = pref0 - 0 = xg0)
%
%   The routine errors out if the required mechanical power exceeds the
%   turbine ceiling VMAX -- i.e. if the island is infeasible before the
%   disturbance is even applied.

    Pe0 = p.load_mw / p.Sn_m;

    if Pe0 > p.VMAX
        error('sfr_init:infeasible', ...
            ['Pre-event load %.1f MW needs %.4f pu but VMAX = %.4f pu ' ...
             '(%.1f MW).  Island is infeasible before the disturbance.'], ...
            p.load_mw, Pe0, p.VMAX, p.VMAX * p.Sn_m);
    end

    Pm0   = Pe0;
    xg0   = Pm0;
    xll0  = (1 - p.T2 / p.T3) * xg0;
    p.pref0 = xg0;

    % [dw; xg; xll; q(1..n); p(1..n)] -- storage idle at equilibrium
    x0 = [0; xg0; xll0; zeros(2 * p.n_sto, 1)];

    % Consistency check: the derivative at the equilibrium must be zero.
    d0 = sfr_rhs(0, x0, p);
    if max(abs(d0)) > 1e-10
        error('sfr_init:notEquilibrium', ...
              'Initial condition is not an equilibrium (max|dx| = %.3e).', ...
              max(abs(d0)));
    end
end
