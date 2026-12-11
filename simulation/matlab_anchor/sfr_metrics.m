function m = sfr_metrics(t, f, t_step, t_settle)
%SFR_METRICS  Frequency-response metrics from a time-domain trace.
%
%   M = SFR_METRICS(T, F, T_STEP, T_SETTLE) returns a struct with
%       nadir_hz     minimum frequency after the disturbance, Hz
%       t_nadir_s    time of the nadir measured from T_STEP, s
%       rocof_hz_s   initial rate of change of frequency, Hz/s, taken as
%                    the least-squares slope over the first 100 ms after
%                    the step (the same window andes v12 validate_sfr.py
%                    uses, so the two are measured identically)
%       settle_hz    frequency deviation from 60 Hz at T_SETTLE, Hz
%
%   The 100 ms ROCOF window is a measurement convention, not a physical
%   constant: it is short enough that the governor (T1 = 0.5 s) has barely
%   moved, but long enough to average out the solver's first few steps.

    if nargin < 4, t_settle = 38.0; end

    post = (t >= t_step);
    fp   = f(post);
    tp   = t(post);

    [nadir, k]   = min(fp);
    m.nadir_hz   = nadir;
    m.t_nadir_s  = tp(k) - t_step;

    w = (t >= t_step + 0.005) & (t <= t_step + 0.105);
    if sum(w) < 3
        m.rocof_hz_s = NaN;
    else
        c = polyfit(t(w), f(w), 1);
        m.rocof_hz_s = c(1);
    end

    idx = find(t >= t_settle, 1, 'first');
    if isempty(idx), idx = numel(t); end
    m.settle_hz = f(idx) - 60.0;
end
