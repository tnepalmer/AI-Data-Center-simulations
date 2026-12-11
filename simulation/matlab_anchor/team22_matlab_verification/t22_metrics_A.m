function m = t22_metrics_A(t, f, t_step, t_settle)
%T22_METRICS_A  Nadir, time to nadir, ROCOF, settle and UFLS stage 1 for Part A.
%   ROCOF follows the project's R-8 definition: the largest frequency change
%   over any sliding 500 ms window after the event, per second (negative when
%   falling).  It is computed by this same function on the ANDES trace.  A
%   least-squares slope over the first 500 ms (rocof_fit) is reported for
%   information only: it straddles the electrical transient at the step and is
%   not a stable measure (in the 5 Nov run it differed by 11-22 %).
post = t >= t_step;
[m.nadir, k] = min(f(post));  tp = t(post);  m.t_nadir = tp(k) - t_step;
w = (t >= t_step + 0.005) & (t <= t_step + 0.505);
c = polyfit(t(w), f(w), 1);  m.rocof_fit = c(1);
tt = t(post);  ff = f(post);  best = 0;
for i = 1:numel(tt)
    j = find(tt >= tt(i) + 0.5 - 1e-9, 1);
    if isempty(j), break; end
    best = min(best, (ff(j) - ff(i)) / (tt(j) - tt(i)));
end
m.rocof = best;
m.settle = f(find(t >= t_settle, 1)) - 60;
m.ufls = ufls_trips(t, f, 59.3, 0.100);
end

function tripped = ufls_trips(t, f, pickup, delay)
% definite-time UFLS: below pickup continuously for at least DELAY
tripped = false;  below = f < pickup;  k = 1;  n = numel(t);
while k <= n
    if below(k)
        j = k;
        while j < n && below(j + 1), j = j + 1; end
        if t(j) - t(k) >= delay, tripped = true; return; end
        k = j + 1;
    else
        k = k + 1;
    end
end
end
